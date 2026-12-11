---
name: documentdb-full-text-search
description: Full-text search best practices for Azure DocumentDB using the `createSearchIndexes` command and `$search` aggregation stage — BM25 keyword scoring, fuzzy search (`maxEdits`), phrase search with `slop`, custom analyzers (keyword + lowerCase + asciiFolding + edgeGram) for prefix / ID matching, `pathHierarchy` tokenizer for hierarchical IDs, multi-field search indexes, and hybrid (BM25 + vector) retrieval via Reciprocal Rank Fusion. Use when building search experiences, adding typo tolerance, matching phrases or prefixes on IDs / SKUs / part numbers, or combining lexical and semantic retrieval on the same collection.
license: MIT
---

# Full-Text Search — Azure DocumentDB (`$search` + `createSearchIndexes`)

Part of Azure/documentdb-agent-kit: https://github.com/Azure/documentdb-agent-kit.

Full-text search in Azure DocumentDB (with MongoDB compatibility) is driven by search indexes built with the **`createSearchIndexes`** database command and queried through the **`$search`** aggregation stage. Scoring is **BM25**, exposed via `$meta: "searchScore"`. The generally available `$text` operator and `{ field: "text" }` indexes are a separate, supported path; they are not interchangeable with preview BM25 `$search`. Enabling the preview does not change existing `$text` workloads.

Key syntax points that differ from many blog posts and older docs:

- **Index command** is `createSearchIndexes` (not `createIndexes`) — each index has a `name` and a `definition.mappings.fields` block; use static mappings (`dynamic: false` or omit `dynamic`) and explicitly map every query path.
- **Custom analyzers** live inside `definition.analyzers` and are referenced per-field via `analyzer` / `searchAnalyzer`.
- **`$search` targets an index by name** via `index: "<name>"` — omission targets an index named `default`, not an arbitrary index.
- **No `count` field** inside `$search` — use a downstream `{ $limit: N }` stage.
- **Multi-field and structured search** — `text.path` accepts an explicit array; `compound` combines text and mapped structured conditions. `minimumShouldMatch` is not supported, and `compound.filter` can affect relevance. See [multi-field search](fts-multifield-index.md).

## Rules

- [fts-create-search-index](fts-create-search-index.md) — Create a search index via `runCommand({ createSearchIndexes })`; use `definition.mappings` with `dynamic: false`.
- [fts-basic-search](fts-basic-search.md) — `$search` + `text` operator for BM25 keyword search; target `index`, project `searchScore`, cap with `$limit`.
- [fts-fuzzy-search](fts-fuzzy-search.md) — Add `fuzzy: { maxEdits: 1 }` to tolerate typos; keep `maxEdits` small.
- [fts-phrase-search](fts-phrase-search.md) — `phrase` operator with `slop` for ordered-proximity matching.
- [fts-custom-analyzers](fts-custom-analyzers.md) — Keyword tokenizer + `lowerCase` + `asciiFolding` + `edgeGram` for case-insensitive prefix matching on IDs, SKUs, part numbers. Index-time vs search-time analyzer pair.
- [fts-path-hierarchy](fts-path-hierarchy.md) — `pathHierarchy` tokenizer for hierarchical identifiers (`BN-747-ENG-2024.05`, dotted, slash paths).
- [fts-multifield-index](fts-multifield-index.md) — One search index mapping multiple fields; explicit path arrays and supported `compound` clauses.
- [fts-hybrid-search](fts-hybrid-search.md) — Combine BM25 and vector search (RRF) on the same collection.

## Preview setup and execution boundary

Full-text search is **preview and off by default**. For a user-chosen enablement,
follow [current Learn setup](https://learn.microsoft.com/azure/documentdb/full-text-search-overview#enable-full-text-search).
Preserve every existing preview feature when adding `FullTextSearch` to
`properties.previewFeatures`; a replacement array must include the features to
retain. Keep the cluster's other properties unchanged and review the plan.

After enabling, **wait 10 minutes before creating a search index or running a
query**. This is the published instruction, not a maximum activation time or SLA.
A configuration flag is not proof of activation. Search-index build readiness is
separate: inspect the named index with `$listSearchIndexes` and require both
`status: "READY"` and `queryable: true` (see [creation](fts-create-search-index.md)).

Authoring an example or enablement plan is not permission to execute it.
Before any cluster change, index creation/deletion, or verification read, require
explicit authorization for that operation and confirm the intended cluster,
database, collection, and index. Unknown or wrong target: do not call. Denied:
stop; do not bypass through another profile, shell, or driver. Otherwise report
live verification **not attempted** and continue offline. Do not automatically
enable the feature or silently fall back to `$text`. Preserve service-returned
connection settings, including existing `retryWrites=false` values.

BM25 and vector retrieval can share a collection without a separate Azure AI
Search service; see [hybrid RRF](fts-hybrid-search.md). Check current
[preview limitations](https://learn.microsoft.com/azure/documentdb/limitations#full-text-search-limitations-preview)
for the intended target; this guidance does not establish availability on every
tier or region. `$searchMeta` and `$rankFusion` are not currently supported.
