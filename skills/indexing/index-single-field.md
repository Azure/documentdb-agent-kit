# index-single-field

**Category:** Indexing · **Priority:** HIGH

## Why it matters

A single-field index is the simplest useful index — one field, indexed so the engine can jump directly to matching documents instead of scanning the whole collection. Get this right first: most "slow query" problems are a single missing single-field index, not an exotic index type. A traditional index on `price` can help a `price` predicate but does not push sorting into the index. For an ordered index, verify the index options, query shape and plan; do not infer an ordered scan just from `1` or `-1`. See the [ordered-index guide](https://learn.microsoft.com/azure/documentdb/how-to-migrate-ordered-indexes#match-the-sort-order).

Azure DocumentDB allows up to **64 single-field indexes per collection** by default (extendable to 300 on request). Only `_id` is created automatically.

> Use `getIndexes()` to inspect the index type and options. A matching field name does not tell you whether an ordered scan is eligible or was used.

## When to reach for a single-field index

- The query has a selective predicate on one field. A sort-only field is not a filter.
- The field has **high cardinality** (many unique values) — an index on a boolean or a handful of statuses rarely pays off on its own.
- You need `unique`, `sparse`, or `partialFilterExpression` on that field.
- The field is a natural key (email, username, SKU) — add `{ unique: true }`.

For multi-field predicates, compare single-field and compound candidates against the actual workload — see [index-compound-esr](index-compound-esr.md).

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
// Compare an index on the actual filters (category, brand).
// price is only the display order here; any ordering benefit needs separate evidence.
```

Indexing a low-cardinality boolean on its own:

```javascript
db.products.createIndex({ inStock: 1 });   // only 2 values; half the collection matches
```

## Correct

Add `unique` / `sparse` / `partial` where they apply:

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
// Omitting published:true means this partial index cannot answer the whole query.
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
