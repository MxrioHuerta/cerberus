# Cerberus

Cerberus is the personal AI assistant I run on my own machine. It answers on WhatsApp and
Telegram, listens for a wake word, keeps persistent memory, runs scheduled jobs and talks to
my own databases — finances, health, appointments.

This repository publishes **the parts I built**. It is not a copy of the framework: the agent
runtime is [Hermes Agent](https://github.com/NousResearch/hermes-agent), an MIT-licensed
open-source project by Nous Research. I installed it, and everything under `skills/`,
`scripts/` and `plugins/` here is mine — written for my own use, then exported with the tool in
`tools/`.

## What is mine and what is not

| Component | Where it comes from |
|---|---|
| Agent runtime, tool loop, gateways (WhatsApp/Telegram), provider plumbing | **Hermes Agent** (upstream) |
| `plugins/memory/rag_memory/` — hybrid RAG memory provider | **mine** — implements the upstream `MemoryProvider` contract |
| `skills/` — the procedures the assistant follows | **mine** (exported: only skills absent from upstream) |
| `scripts/` — cron jobs, nightly backups, schedulers, panels | **mine** |
| `tools/export_public.py`, `tools/pii_scan.py` | **mine** — the export boundary |

## Architecture

```
        WhatsApp / Telegram / voice
                    │
                    ▼
        ┌───────────────────────┐
        │     Hermes Agent      │   ← upstream runtime (MIT)
        │  tool loop · cron     │
        └───────────┬───────────┘
                    │  memory provider contract
                    ▼
        ┌───────────────────────┐
        │  rag_memory (mine)    │
        │  hybrid recall:       │
        │   BM25  +  vectors    │   ← local embeddings, no data egress
        │   fused with RRF      │
        └───────────┬───────────┘
                    ▼
        $HERMES_HOME/rag_memory/records.jsonl   (per profile)

   side systems: Postgres (finance/health) · Google Calendar · cloud VPS · local scripts
```

## The memory plugin

Long-term recall is a hybrid of lexical and vector search, fused with Reciprocal Rank Fusion:

* **Lexical (BM25)** carries precision. In real use the queries that matter are exact tokens —
  a card cut-off day, an invoice id, a file path, a ticket key. Pure vector search blurs those.
* **Vectors** carry the paraphrase. A local `sentence-transformers` model is used when present;
  when it is not, the provider degrades to lexical-only instead of failing.
* **Local-first by design.** The indexed text includes finances, health notes and fiscal
  identifiers, so embeddings are computed locally and nothing is shipped to a third-party API.
* Storage is an append-only JSONL log per profile, reindexed in memory at startup; `prefetch()`
  answers from the in-memory index so it stays inside the turn's latency budget, and
  `sync_turn()` appends off the critical path.

Design and trade-offs: [`docs/architecture.md`](docs/architecture.md).

## The export boundary

The profile directory mixes publishable work with credentials, the fiscal/labour notes and the
finance and health databases. `tools/export_public.py` is the only path out:

* an allow-list of subtrees, pruned by an explicit deny-list;
* skills are diffed against the upstream checkout, so only genuinely new ones ship;
* every candidate file is scanned (`tools/pii_scan.py`) with pattern rules **and** exact-match
  against the literal secret values read from `.env` / `auth.json` — an opaque key that no regex
  recognises is still caught;
* any hit blocks the copy and the run exits non-zero, so a hook or CI job cannot publish quietly.

## Run it

```sh
python3 tests/test_rag_memory.py     # provider smoke tests, no Hermes install needed
python3 tools/export_public.py       # dry run: report what would be published
```

Install the provider inside a Hermes profile by dropping the plugin directory into
`$HERMES_HOME/plugins/` and selecting it with `memory.provider: rag_memory`.

## License

MIT — see [LICENSE](LICENSE). Hermes Agent is MIT, Copyright (c) 2025 Nous Research.
