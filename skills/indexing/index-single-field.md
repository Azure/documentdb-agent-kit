# index-single-field

**Category:** Indexing · **Priority:** HIGH

## Why it matters

A single-field index is the simplest useful index — one field, indexed so the engine can jump directly to matching documents instead of scanning the whole collection. Get this right first: most "slow query" problems are a single missing single-field index, not an exotic index type. For single-field indexes, direction (`1` vs `-1`) is largely cosmetic — Azure DocumentDB can traverse a single-field index in either direction, so `createIndex({ price: 1 })` serves both `.sort({ price: 1 })` and `.sort({ price: -1 })`.

Azure DocumentDB allows up to **64 single-field indexes per collection** by default (extendable to 300 on request). Only `_id` is created automatically.

> **`_id` vs regular indexes:** The `_id` index is a **B-tree**, created automatically, and cannot be dropped. For sharded collections the `_id` key is composite — it includes a hash of the shard key. All other indexes created via `createIndex` are **RUM** indexes; the exception is geospatial indexes (`2dsphere`, `2d`), which are **GiST** indexes.

## When to reach for a single-field index

- The query filters or sorts by exactly one field.
- The field has **high cardinality** (many unique values) — an index on a boolean or a handful of statuses rarely pays off on its own.
- You need `unique`, `sparse`, or `partialFilterExpression` on that field.
- The field is a natural key (email, username, SKU) — add `{ unique: true }`.

For anything else (multi-field filters, filter + sort, filter + range), jump straight to a compound index — see [index-compound-esr](index-compound-esr.md).

## Incorrect

Creating many overlapping single-field indexes when compound indexes would serve the real query patterns:

```javascript
db.products.createIndex({ category: 1 });
db.products.createIndex({ price: 1 });
db.products.createIndex({ rating: 1 });
db.products.createIndex({ brand: 1 });
// Query that actually runs:
db.products.find({ category: "Electronics", brand: "Acme" })
           .sort({ price: -1 });
// None of these indexes fully supports this query — engine either
// intersects indexes (rarely optimal) or falls back to COLLSCAN.
```

Indexing a low-cardinality boolean on its own:

```javascript
db.products.createIndex({ inStock: 1 });   // only 2 values; half the collection matches
```

## Correct

Add `unique` / `sparse` / `partial` where they apply. In asynchronous application
code, a declaration is not a completed build. Gate dependent traffic on
[required-index readiness](index-required-readiness.md), especially when using
Mongoose's `unique` schema option.

```javascript
// Natural unique key
db.users.createIndex({ email: 1 }, { unique: true });

// Optional unique field — only enforce uniqueness on documents that have it
db.users.createIndex({ phone: 1 }, { unique: true, sparse: true });

// Partial index: only index "published" rows the app actually queries - reduces index size and write overhead
db.products.createIndex(
  { name: 1 },
  { partialFilterExpression: { published: true } }
);
// ✅ Served by the partial index — query filter includes published:true
db.products.find({ name: "Widget Pro", published: true });
db.products.find({ name: "Widget Pro", published: true }).sort({ name: 1 });
// ❌ Not served — omitting published:true forces a COLLSCAN (index cannot be used)
db.products.find({ name: "Widget Pro" });
```

Index nested fields with dot notation:

```javascript
db.users.createIndex({ "address.city": 1 });
db.users.find({ "address.city": "Seattle" }).explain("executionStats");
// Expect: IXSCAN on address.city_1
```

Match the query's collation at index-creation time, or the index won't be used:

```javascript
db.users.createIndex(
  { username: 1 },
  { collation: { locale: "en", strength: 2 } }   // case-insensitive
);

db.users.find({ username: "ALICE" })
        .collation({ locale: "en", strength: 2 });
```

On open-source DocumentDB, including the `documentdb-local` image, collation is off by default and both calls fail with code 115 (`CommandNotSupported`). A PostgreSQL superuser can turn it on (in the local image, `psql -h localhost -p 9712 -U documentdb -d postgres`); the second setting is only needed for collated indexes:

```sql
ALTER SYSTEM SET documentdb_core.enableCollation = on;
ALTER SYSTEM SET documentdb.enableCollationWithNonUniqueOrderedIndexes = on;
SELECT pg_reload_conf();
```

## References

- [Azure DocumentDB — MQL compatibility](https://learn.microsoft.com/azure/documentdb/compatibility-query-language)
- [Single field indexes](https://learn.microsoft.com/azure/documentdb/indexing#single-field-indexes), [partial indexes](https://learn.microsoft.com/azure/documentdb/indexing#partial-indexes)
