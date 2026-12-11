---
name: documentdb-query-optimization
description: Query and aggregation-pipeline optimization rules for Azure DocumentDB (with MongoDB compatibility) — using `explain("executionStats")` to distinguish index use for filtering from sorting. Use when reviewing a specific query, diagnosing a slow query, or validating that an index is actually being used. For full index-design workflow, see the `documentdb-query-optimizer` skill.
license: MIT
---

# Query & Aggregation Optimization — Azure DocumentDB

An index that narrows a filter need not provide the requested sort order.
For predicate-based index design and full plan diagnosis, see the
`documentdb-query-optimizer` skill. In a summary-only review, decide whether the stated index **can** supply the order when the inputs settle it. Separately say what evidence would show it **did**; do not run tools or invent results.

## Rules

- [query-explain-plan](query-explain-plan.md) — Inspect scan work and sorting independently in the actual plan.
