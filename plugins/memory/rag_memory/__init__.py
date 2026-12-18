"""RAG memory plugin — MemoryProvider interface.

Hybrid recall over everything Cerberus has seen: BM25 (lexical) + optional local vector search,
fused with Reciprocal Rank Fusion. Storage is a per-profile JSONL append log under
``$HERMES_HOME/rag_memory/records.jsonl``; the index is rebuilt in memory at startup.

Design notes
------------
* Retrieval is **hybrid on purpose**: in this workload exact tokens (invoice ids, card cut-off
  days, file paths, ticket keys) beat pure vector similarity, so lexical recall carries the
  precision and vectors carry the paraphrase. RRF fuses both without score calibration.
* Embeddings are **local only**. Personal data — finances, health, fiscal identifiers — must not
  be shipped to a third-party embeddings API. If ``sentence-transformers`` is absent the provider
  degrades to lexical-only instead of failing.
* ``prefetch()`` must return fast, so the index is kept in memory and the query runs against it;
  ``sync_turn()`` appends in a background thread and never blocks the turn.
"""

from __future__ import annotations

import json
import logging
import math
import re
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from agent.memory_provider import MemoryProvider, spawn_context_thread
from tools.registry import tool_error

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[a-z0-9_áéíóúñü]+", re.IGNORECASE)
_K1, _B = 1.5, 0.75          # BM25 saturation / length-normalisation
_MIN_QUERY_LEN = 8
_MAX_RECORD_CHARS = 4000
_RRF_K = 60                  # Reciprocal Rank Fusion constant


def _tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall(text.lower())


def _load_plugin_config() -> Dict[str, Any]:
    try:
        from hermes_cli.config import load_config
        return dict(load_config().get("memory", {}).get("rag_memory", {}) or {})
    except Exception:
        return {}


def _default_home() -> Path:
    try:
        from hermes_constants import get_hermes_home
        return Path(get_hermes_home())
    except Exception:
        return Path.home() / ".hermes"


class _BM25:
    """Standalone BM25 index over an append-only record list."""

    def __init__(self, docs: List[Tuple[str, str]]) -> None:
        self.ids = [d[0] for d in docs]
        self.tokens = [_tokenize(d[1]) for d in docs]
        self.tf: List[Dict[str, int]] = []
        self.lengths: List[int] = []
        df: Dict[str, int] = {}
        for toks in self.tokens:
            counts: Dict[str, int] = {}
            for t in toks:
                counts[t] = counts.get(t, 0) + 1
            self.tf.append(counts)
            self.lengths.append(len(toks))
            for t in counts:
                df[t] = df.get(t, 0) + 1
        self.n = len(self.tokens)
        self.avg_len = (sum(self.lengths) / self.n) if self.n else 0.0
        self.df = df
        self.idf = {
            t: math.log(1 + (self.n - c + 0.5) / (c + 0.5)) for t, c in df.items()
        }

    def search(self, query: str, k: int) -> List[Tuple[str, float]]:
        q = _tokenize(query)
        if not q or not self.n:
            return []
        scores: Dict[int, float] = {}
        for term in q:
            idf = self.idf.get(term)
            if idf is None:
                continue
            for i, counts in enumerate(self.tf):
                f = counts.get(term)
                if not f:
                    continue
                denom = f + _K1 * (1 - _B + _B * (self.lengths[i] / (self.avg_len or 1)))
                scores[i] = scores.get(i, 0.0) + idf * (f * (_K1 + 1)) / denom
        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:k]
        return [(self.ids[i], s) for i, s in ranked]


class RAGMemoryProvider(MemoryProvider):
    """Hybrid RAG memory, local-first."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self._config = dict(config) if config is not None else _load_plugin_config()
        self._home: Optional[Path] = None
        self._session_id = ""
        self._lock = threading.RLock()
        self._records: List[Dict[str, Any]] = []
        self._bm25: Optional[_BM25] = None
        self._vectors: Optional[Any] = None      # numpy matrix when embeddings are available
        self._embedder: Optional[Any] = None
        self._last_recall: List[Dict[str, Any]] = []
        self._sync_thread: Optional[threading.Thread] = None
        try:
            self._top_k = max(1, int(self._config.get("top_k", 6)))
        except (TypeError, ValueError):
            self._top_k = 6

    # -- identity -----------------------------------------------------------
    @property
    def name(self) -> str:
        return "rag_memory"

    def is_available(self) -> bool:
        """Config/deps only — never raises, never touches the network."""
        return True

    def get_config_schema(self) -> List[Dict[str, Any]]:
        return [
            {"key": "top_k", "description": "Records injected per turn", "default": "6", "type": "integer", "minimum": 1, "maximum": 50},
            {"key": "embedding_model", "description": "Local sentence-transformers model (blank = lexical only)",
             "default": "", "type": "text"},
            {"key": "capture_turns", "description": "Index completed turns in the background",
             "default": "true", "choices": ["true", "false"]},
        ]

    # -- lifecycle ----------------------------------------------------------
    def initialize(self, session_id: str, **kwargs) -> None:
        # Bind to the profile the manager names — never the ambient one (multiplexing contract).
        home = kwargs.get("hermes_home")
        self._home = Path(home) if home else _default_home()
        self._session_id = session_id
        (self._home / "rag_memory").mkdir(parents=True, exist_ok=True)
        self._load()
        self._init_embedder()

    @property
    def _store_path(self) -> Path:
        return (self._home or _default_home()) / "rag_memory" / "records.jsonl"

    def _load(self) -> None:
        records: List[Dict[str, Any]] = []
        try:
            with self._store_path.open("r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        records.append(json.loads(line))
                    except json.JSONDecodeError:
                        logger.debug("rag-memory: skipping corrupt line")
        except FileNotFoundError:
            pass
        with self._lock:
            self._records = records
            self._rebuild()

    def _rebuild(self) -> None:
        with self._lock:
            self._bm25 = _BM25([(r["id"], r.get("text", "")) for r in self._records])
            self._vectors = None
            if self._embedder is not None and self._records:
                try:
                    self._vectors = self._embedder.encode([r.get("text", "") for r in self._records], normalize=True)
                except Exception as exc:      # embeddings are an optimisation, never a hard dep
                    logger.warning("rag-memory: embedding index failed (%s); lexical only", exc)
                    self._vectors = None

    def _init_embedder(self) -> None:
        model = str(self._config.get("embedding_model") or "").strip()
        if not model:
            self._embedder = None
            return
        try:
            from sentence_transformers import SentenceTransformer  # local, no network egress at query time
            self._embedder = SentenceTransformer(model)
        except Exception as exc:
            logger.warning("rag-memory: local embedder unavailable (%s); lexical only", exc)
            self._embedder = None

    def system_prompt_block(self) -> str:
        mode = "hybrid (BM25 + local vectors)" if self._embedder is not None else "lexical (BM25)"
        return (
            "# RAG memory\n"
            f"Active — {mode} recall over past turns and notes.\n"
            "Use rag_memory_search to look things up, rag_memory_add to store, rag_memory_status for state."
        )

    # -- writes -------------------------------------------------------------
    def _append(self, kind: str, text: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        text = (text or "").strip()[:_MAX_RECORD_CHARS]
        if len(text) < _MIN_QUERY_LEN:
            return False
        record = {
            "id": uuid.uuid4().hex[:16],
            "ts": time.time(),
            "kind": kind,
            "session_id": self._session_id,
            "text": text,
        }
        if metadata:
            record["meta"] = metadata
        path = self._store_path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            self._records.append(record)
            self._rebuild()
        return True

    def sync_turn(self, user_content: str, assistant_content: str, *, session_id: str = "",
                  messages: Optional[List[Dict[str, Any]]] = None,
                  turn_author: Optional[Dict[str, Any]] = None) -> None:
        """Index the turn in the background; never block the conversation."""
        if not self._truthy("capture_turns", True):
            return
        text = f"User: {user_content}\nAssistant: {assistant_content}"
        if len(text.strip()) < _MIN_QUERY_LEN:
            return
        if self._sync_thread and self._sync_thread.is_alive():
            self._sync_thread.join(timeout=5.0)

        def _work() -> None:
            try:
                self._append("turn", text)
            except Exception as exc:
                logger.debug("rag-memory: sync_turn failed: %s", exc)

        self._sync_thread = spawn_context_thread(_work, name="rag-memory-sync")
        self._sync_thread.start()

    def on_memory_write(self, action: str, target: str, content: str,
                        metadata: Optional[Dict[str, Any]] = None) -> None:
        """Mirror built-in memory-tool writes so the fact store and the RAG index agree."""
        if action == "remove" or not content:
            return
        label = "User profile" if target == "user" else "Agent memory"
        try:
            self._append("memory", f"[{label}] {content}", metadata)
        except Exception as exc:
            logger.debug("rag-memory: memory mirror failed: %s", exc)

    def on_pre_compress(self, messages: List[Dict[str, Any]]) -> str:
        """Persist what compression is about to discard."""
        if not messages:
            return ""
        parts = [
            f"{m.get('role', '')}: {str(m.get('content', ''))[:500]}"
            for m in messages[-10:]
            if m.get("role") in {"user", "assistant"} and str(m.get("content", "")).strip()
        ]
        if parts:
            try:
                self._append("pre_compress", "\n".join(parts))
            except Exception as exc:
                logger.debug("rag-memory: pre-compress flush failed: %s", exc)
        return ""

    # -- retrieval ----------------------------------------------------------
    def _fuse(self, query: str, k: int) -> List[Dict[str, Any]]:
        with self._lock:
            by_id = {r["id"]: r for r in self._records}
            lex = self._bm25.search(query, k * 4) if self._bm25 else []
            vec: List[Tuple[str, float]] = []
            if self._vectors is not None and self._embedder is not None:
                try:
                    qv = self._embedder.encode([query], normalize=True)[0]
                    sims = self._vectors @ qv          # cosine, vectors are normalised
                    order = sims.argsort()[::-1][: k * 4]
                    vec = [(self._records[int(i)]["id"], float(sims[int(i)])) for i in order]
                except Exception as exc:
                    logger.debug("rag-memory: vector probe failed: %s", exc)

        fused: Dict[str, float] = {}
        for rank, (rid, _score) in enumerate(lex):
            fused[rid] = fused.get(rid, 0.0) + 1.0 / (_RRF_K + rank + 1)
        for rank, (rid, _score) in enumerate(vec):
            fused[rid] = fused.get(rid, 0.0) + 1.0 / (_RRF_K + rank + 1)
        top = sorted(fused.items(), key=lambda kv: kv[1], reverse=True)[:k]
        return [by_id[rid] for rid, _ in top if rid in by_id]

    def prefetch(self, query: str, *, session_id: str = "") -> str:
        """Recall context for the upcoming turn. Synchronous and index-only, so it stays fast."""
        if not query or len(query.strip()) < _MIN_QUERY_LEN:
            return ""
        try:
            hits = self._fuse(query.strip(), self._top_k)
        except Exception as exc:
            logger.warning("rag-memory: prefetch failed: %s", exc)
            return ""
        self._last_recall = hits
        if not hits:
            return ""
        lines = [f"- [{r.get('kind', 'note')}] {r.get('text', '')[:400]}" for r in hits]
        return "## Recalled context\n" + "\n".join(lines)

    def queue_prefetch(self, query: str, *, session_id: str = "") -> None:
        """No-op: the in-memory index answers synchronously at turn start."""

    def recall_status(self):
        from agent.memory_provider import RecallStatus
        return RecallStatus(count=len(self._last_recall)) if self._last_recall else None

    # -- tools --------------------------------------------------------------
    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        def schema(n: str, d: str, arg: str = "", desc: str = "") -> Dict[str, Any]:
            props = {arg: {"type": "string", "description": desc}} if arg else {}
            return {"name": n, "description": d,
                    "parameters": {"type": "object", "properties": props, "required": [arg] if arg else []}}
        return [
            schema("rag_memory_search", "Search long-term memory (hybrid lexical + vector) for past turns, notes and facts.", "query", "What to look for."),
            schema("rag_memory_add", "Store a note, decision or fact in long-term memory.", "content", "The text to remember."),
            schema("rag_memory_status", "Report index state: record count, retrieval mode, store path."),
        ]

    def handle_tool_call(self, tool_name: str, args: Dict[str, Any], **kwargs) -> str:
        if tool_name == "rag_memory_search":
            query = str(args.get("query", "")).strip()
            if not query:
                return tool_error("query is required")
            hits = self._fuse(query, self._top_k)
            return json.dumps({"results": [{"kind": r.get("kind"), "text": r.get("text", "")[:800]} for r in hits]},
                              ensure_ascii=False)
        if tool_name == "rag_memory_add":
            content = str(args.get("content", "")).strip()
            if not content:
                return tool_error("content is required")
            return json.dumps({"result": "stored" if self._append("note", content) else "ignored (too short)"})
        if tool_name == "rag_memory_status":
            with self._lock:
                return json.dumps({
                    "records": len(self._records),
                    "mode": "hybrid" if self._vectors is not None else "lexical",
                    "store": str(self._store_path),
                })
        return tool_error(f"Unknown tool: {tool_name}")

    def shutdown(self) -> None:
        if self._sync_thread and self._sync_thread.is_alive():
            self._sync_thread.join(timeout=10.0)

    # -- helpers ------------------------------------------------------------
    def _truthy(self, key: str, default: bool) -> bool:
        value = self._config.get(key, default)
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in {"1", "true", "yes", "on"}


def register(ctx) -> None:
    """Register the RAG memory provider."""
    ctx.register_memory_provider(RAGMemoryProvider())
