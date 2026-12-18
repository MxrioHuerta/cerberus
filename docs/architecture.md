# rag-memory — design notes

## Why a memory provider and not a fork

Hermes already defines the extension point: a memory provider is a plugin implementing
`MemoryProvider` (upstream: `agent/memory_provider.py`), registered from the plugin module with
`ctx.register_memory_provider(...)` and selected through `memory.provider` in the profile
config. Building there instead of forking the runtime means:

* no divergence to rebase, and the work is a candidate upstream contribution;
* the host owns lifecycle, threading and profile multiplexing — the provider only has to respect
  its contract (bind storage from `initialize()`'s `hermes_home`, keep no module-level mutable
  state, one instance per profile).

## Retrieval

```
query ──┬─► BM25 over the record log  ──┐
        │                               ├─► Reciprocal Rank Fusion ─► top-k ─► prompt block
        └─► local embeddings (cosine) ──┘
```

Reciprocal Rank Fusion is used because the two scorers are not calibrated against each other:
BM25 returns unbounded positive scores, cosine similarity lives in [-1, 1]. RRF only looks at
rank, so no per-corpus normalisation is needed.

BM25 parameters are the standard `k1 = 1.5`, `b = 0.75`. Tokenisation is a light
lowercase/word regex — deliberately not a stemmer, because the corpus is mixed Spanish/English
and technical identifiers, where stemming costs more precision than it buys recall.

## Degradation ladder

| Condition | Behaviour |
|---|---|
| `sentence-transformers` present and a model configured | hybrid (lexical + vector) |
| model configured but not importable, or encoding fails | lexical only, warning logged |
| no model configured | lexical only, no import attempt |
| store file missing | empty index, first write creates it |
| corrupt JSONL line | line skipped, index still loads |

Embeddings are an optimisation, never a hard dependency: a provider that refuses to start
because a model is missing takes the whole assistant down with it.

## Threading

`initialize()` binds the profile home; every later call reads the binding from the instance.
Writes hold a re-entrant lock around the append **and** the rebuild, so a recall running on
another thread never observes a half-built index. `sync_turn()` hops to a background thread —
the contract is explicit that the turn must not block on the provider.

## Privacy

Indexed text includes personal financial and health data. Two consequences are designed in:
embeddings are computed locally (no third-party egress at write or query time), and the store
lives under the profile's own `$HERMES_HOME`, not a shared cache — profile isolation is covered
by a test.

## Known limits / next steps

* Reindexing is full, in memory, at startup. Fine at thousands of records; needs incremental
  indexing (or a persistent index) beyond that.
* No time decay yet — a stale record ranks the same as a fresh one. Weighting by `ts`, or
  filtering by window, is the obvious next lever.
* No dedupe: near-identical records both occupy top-k slots. MinHash or embedding-distance
  suppression would fix it.
* `RECALL_STATUS` reports the count injected by the last `prefetch` only.
