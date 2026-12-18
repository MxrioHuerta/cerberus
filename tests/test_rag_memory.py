"""Smoke tests for the rag_memory provider.

Runs the provider standalone: Hermes is not importable from a plain checkout, so the two host
modules it depends on are stubbed. That keeps the provider honest about its own surface
(``MemoryProvider`` contract + ``tool_error``) instead of leaning on the host at test time.

Run: python3 tests/test_rag_memory.py
"""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _stub_host() -> None:
    """Inject the minimal host surface: agent.memory_provider + tools.registry."""
    if "agent.memory_provider" not in sys.modules:
        agent = types.ModuleType("agent")
        mp = types.ModuleType("agent.memory_provider")

        class MemoryProvider:  # noqa: D401 - host ABC
            def __init__(self) -> None:
                pass

        class RecallStatus:
            def __init__(self, count: int = 0) -> None:
                self.count = count

        def spawn_context_thread(target, *, name="", daemon=True):
            import threading
            return threading.Thread(target=target, name=name, daemon=daemon)

        mp.MemoryProvider = MemoryProvider
        mp.RecallStatus = RecallStatus
        mp.spawn_context_thread = spawn_context_thread
        agent.memory_provider = mp
        sys.modules["agent"] = agent
        sys.modules["agent.memory_provider"] = mp

    if "tools.registry" not in sys.modules:
        tools = types.ModuleType("tools")
        reg = types.ModuleType("tools.registry")
        reg.tool_error = lambda msg, **kw: json.dumps({"error": str(msg)})
        tools.registry = reg
        sys.modules["tools"] = tools
        sys.modules["tools.registry"] = reg


def load_provider(home: Path):
    _stub_host()
    spec = importlib.util.spec_from_file_location(
        "rag_memory_under_test", REPO / "plugins" / "memory" / "rag_memory" / "__init__.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    provider = module.RAGMemoryProvider(config={"capture_turns": "true", "top_k": 3})
    provider.initialize("sess-test", hermes_home=str(home))
    return provider


def main() -> int:
    failures: list[str] = []

    def check(name: str, cond: bool, detail: str = "") -> None:
        print(f"{'PASS' if cond else 'FAIL'}  {name}{(' — ' + detail) if detail and not cond else ''}")
        if not cond:
            failures.append(name)

    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        p = load_provider(home)

        check("name", p.name == "rag_memory")
        check("is_available", p.is_available() is True)
        check("config_schema keys", {f["key"] for f in p.get_config_schema()} == {"top_k", "embedding_model", "capture_turns"})
        check("tool schemas", len(p.get_tool_schemas()) == 3)
        check("store is profile-scoped", str(home / "rag_memory" / "records.jsonl") == str(p._store_path))

        # writes
        check("add stores a note", json.loads(p.handle_tool_call("rag_memory_add", {"content": "El corte de la tarjeta BBVA es el día 22."}))["result"] == "stored")
        check("short content ignored", json.loads(p.handle_tool_call("rag_memory_add", {"content": "ok"}))["result"].startswith("ignored"))
        p._append("note", "El portal PRETYRE usa Laravel y MySQL con miles de usuarios concurrentes.")
        p.on_memory_write("add", "user", "Mario juega Dead by Daylight (DBD) en PC.")

        # recall: exact token must win over unrelated text
        hits = json.loads(p.handle_tool_call("rag_memory_search", {"query": "¿qué día es el corte de la tarjeta BBVA?"}))["results"]
        check("search returns hits", len(hits) > 0)
        check("lexical precision — BBVA first", bool(hits) and "BBVA" in hits[0]["text"], f"got {hits[:1]}")

        other = json.loads(p.handle_tool_call("rag_memory_search", {"query": "PRETYRE usuarios concurrentes"}))["results"]
        check("lexical precision — PRETYRE first", bool(other) and "PRETYRE" in other[0]["text"], f"got {other[:1]}")

        # prefetch contract
        block = p.prefetch("¿qué día es el corte de la tarjeta BBVA?")
        check("prefetch formats context", block.startswith("## Recalled context") and "BBVA" in block)
        check("prefetch ignores short query", p.prefetch("hi") == "")
        check("recall_status reflects last recall", p.recall_status() is not None)

        # persistence across a fresh instance (same profile home)
        p2 = load_provider(home)
        # 3 stores landed: the BBVA note, the PRETYRE note and the mirrored memory write.
        check("persists across instances", len(p2._records) == 3, f"{len(p2._records)} records")

        # per-profile isolation: a different home must NOT see these records
        with tempfile.TemporaryDirectory() as tmp2:
            p3 = load_provider(Path(tmp2))
            check("profile isolation", len(p3._records) == 0, f"{len(p3._records)} records leaked")

        # unknown tool + missing arg must not raise
        check("unknown tool returns error", "error" in p.handle_tool_call("nope", {}))
        check("missing arg returns error", "error" in p.handle_tool_call("rag_memory_search", {}))

        p.shutdown()
        check("system_prompt_block present", "RAG memory" in p.system_prompt_block())

    print()
    if failures:
        print(f"{len(failures)} FAILED: {', '.join(failures)}")
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
