# `data/` — the data pipeline stages

Data doesn't sit in one pile — it flows through **stages**, and each stage
gets its own folder. This keeps the pipeline **reproducible**: any later stage
can always be rebuilt from the raw source.

```
corpus/  ──►  processed/  ──►  (embeddings live in Qdrant,
 (raw)        (chunked)          not stored as files here)
   │             ▲
   └─ read by ───┘
      app/ingestion/

eval/  ──►  question / expected-answer test set, used to score quality
```

## Folders

| Folder       | Stage    | What's inside                                             | Rule |
|--------------|----------|-----------------------------------------------------------|------|
| `corpus/`    | Raw      | Original source documents, exactly as received (`.md`, `.txt`, …) | **Immutable** — never hand-edit. The source of truth. |
| `processed/` | Derived  | Cleaned + chunked text ready to embed (e.g. `chunks.jsonl`) | Safe to delete — regenerated from `corpus/` by `app/ingestion/`. |
| `eval/`      | Testing  | Evaluation set: questions + expected answers / sources    | Used to measure retrieval & answer quality. |

## The golden rule of raw data 🔒

**Raw data is sacred and immutable.** Every processing step *reads* from
`corpus/` and *writes* to a new folder — it never edits `corpus/` in place.

Why it matters: if a step has a bug, you just fix the code and **re-run from
raw**. You can always reproduce every later stage from scratch — no
"oops, I overwrote the original data" disasters.

> **Industry note:** the common convention names these stages `raw/`,
> `interim/`, `processed/`, and `external/`. We use `corpus/` for raw (it's a
> document collection) and skip `interim/` because our cleaning + chunking is a
> single step. Same idea, smaller scale.
