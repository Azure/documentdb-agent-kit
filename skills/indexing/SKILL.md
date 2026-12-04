---
name: documentdb-indexing
description: Index-type selection and shape guidance for Azure DocumentDB (with MongoDB compatibility) — when to use single-field, compound, multikey, wildcard, hashed, 2dsphere, TTL, and vector indexes; query-pattern → index-shape cookbook; per-collection index budget; DocumentDB-specific preference for `textSearch` over community `$text`. Use when designing or reviewing indexes, choosing an index type for a query pattern, or deciding whether an additional index is worth the write cost.
license: MIT
---

# Indexing Strategies — Azure DocumentDB

Companion skill to `documentdb-query-optimizer`. That skill answers *"why is this query slow?"*; this one answers *"which index should I create, and what shape should it take?"*.

Azure DocumentDB supports the standard MongoDB index types. Only `_id` is created automatically — every other index must be created explicitly. Default limit: **64 single-field indexes per collection** (extendable to 300 on request).

For sorted queries, distinguish traditional indexes (in-memory sort) from ordered indexes (`storageEngine.enableOrderedIndexes`), which can supply eligible sort orders. Check `getIndexes()`, the query shape and its execution plan before claiming a sort is eliminated. A sort field is not automatically a filter. See the [compound index examples](index-compound-esr.md) and the [ordered-index guide](https://learn.microsoft.com/azure/documentdb/how-to-migrate-ordered-indexes#sort-pushdown-rules).

### Index engine types

> The index key pattern and the `_id` index alone do not identify the index implementation used for a particular query. See [ordered versus non-ordered indexes](https://learn.microsoft.com/azure/documentdb/how-to-migrate-ordered-indexes#identify-ordered-versus-non-ordered-indexes) for the service-reported options.

## Rules

- [index-single-field](index-single-field.md) — When a single-field index is enough; direction, options (`unique`, `sparse`, `partial`, collation).
- [index-compound-esr](index-compound-esr.md) — Equality–Sort–Range for sort priority versus Equality–Range–Sort for a selective range; check ordered-index eligibility.
- [index-multikey-arrays](index-multikey-arrays.md) — Indexing array fields; the one-array-per-compound (parallel-array) restriction; multikey can't cover queries.
- [index-text-prefer-textsearch](index-text-prefer-textsearch.md) — On Azure DocumentDB, prefer the `textSearch` index + `$search` over community `$text` indexes.
- [index-wildcard-dynamic-schemas](index-wildcard-dynamic-schemas.md) — Wildcard indexes for truly dynamic schemas; cost vs benefit; scope the prefix.
- [index-hashed-shard-keys](index-hashed-shard-keys.md) — Hashed indexes for even distribution; when sharding becomes necessary; shard-key alignment; range-query caveats.
- [index-2dsphere-geospatial](index-2dsphere-geospatial.md) — GeoJSON types, `[longitude, latitude]` order, `$near` / `$geoWithin` / `$geoIntersects`.
- [index-ttl-expiry](index-ttl-expiry.md) — TTL indexes: `expireAfterSeconds` semantics, date-field requirement, monitoring.
- [index-count-budget](index-count-budget.md) — Keep 5–15 indexes per collection; review `$indexStats`; drop unused.
- [index-lifecycle-drop-hide](index-lifecycle-drop-hide.md) — Safe lifecycle: inventory → detect redundancy → `hideIndex` → `dropIndex`. The `_id` index cannot be dropped.
- [index-pattern-cookbook](index-pattern-cookbook.md) — Query-pattern → index-shape cookbook
  (equality+sort, multi-equality, selectivity ordering, $eq + $in mix, range+sort,
  equality+range, hybrid, partial index for large arrays).
