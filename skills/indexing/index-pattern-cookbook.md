# index-pattern-cookbook

**Category:** Indexing · **Priority:** HIGH

## Why it matters

These are alternatives for **Azure DocumentDB (with MongoDB compatibility)**, not a list of indexes to create. Unless ordered options are shown, the ordinary query examples propose keys for filtering, not a claim about sort pushdown. An omitted creation option does not establish the index type: cluster defaults can create an ordered index. Where order matters, compare an explicitly ordered candidate against the [compound index rules](index-compound-esr.md); inspect the actual index options and plan.

## Pattern → index cookbook

### 1. Equality + Sort

```javascript
db.orders.find({ status: "shipped" }).sort({ createdAt: -1 });
db.orders.createIndex({ status: 1 });  // filter-only candidate if status is selective
// Alternative for ordering within one status:
db.orders.createIndex({ status: 1, createdAt: -1 }, { storageEngine: { enableOrderedIndex: true } });
```

### 2. Multi-equality

```javascript
db.orders.find({ status: "shipped", region: "US" }).sort({ createdAt: -1 });
db.orders.createIndex({ status: 1, region: 1 });
```

Choose key order with other frequent filter prefixes in mind. Check the actual plan and data distribution; cardinalities alone do not tell you how many entries the engine examined.

### 3. Mixed equality — `$eq` and `$in`

```javascript
db.orders.find({ customerId: "cust123", status: { $in: ["pending", "processing"] } })
         .sort({ createdAt: -1 });
db.orders.createIndex({ customerId: 1, status: 1 });
```

### 4. Equality + Range

```javascript
db.orders.find({ status: "open", total: { $gt: 100 } });
db.orders.createIndex({ status: 1, total: 1 });
```

### 5. Range + Sort on the same field

```javascript
db.orders.find({ createdAt: { $gte: ISODate("2024-01-01") } }).sort({ createdAt: -1 });
db.orders.createIndex({ createdAt: 1 });  // for the date bound, not ordered output
```

### 6. Range + Sort on different fields

```javascript
db.orders.find({ total: { $gt: 100 } }).sort({ createdAt: -1 });
db.orders.createIndex({ total: 1 });
```

Do not add another filter just to make an index fit: it changes which orders qualify.

### 7. Equality + Sort + Range

```javascript
db.orders.find({ status: "shipped", region: "US", total: { $gt: 100 } })
         .sort({ createdAt: -1 });
// ESR: prioritize reading matches in date order within the two fixed equality keys.
db.orders.createIndex({ status: 1, region: 1, createdAt: -1, total: 1 },
                      { storageEngine: { enableOrderedIndex: true } });
// ERS: prioritize a selective total range; dates restart at each different total.
db.orders.createIndex({ status: 1, region: 1, total: 1, createdAt: -1 },
                      { storageEngine: { enableOrderedIndex: true } });
```

Compare these alternatives on the **same query**. ESR is a sort-priority candidate, not proof the suffix-only sort is pushed down. With ERS, compare the narrower filter-only key without `createdAt` if a separate sort is acceptable.

### 8. Array containment

```javascript
db.products.find({ tags: "wireless" });
db.products.createIndex({ tags: 1 });

db.products.find({ category: "Electronics", tags: "wireless" }).sort({ price: 1 });
db.products.createIndex({ category: 1, tags: 1 });  // one array field
```

**Partial indexes on array fields.** When an array field can grow large, two distinct patterns use a `partialFilterExpression` for different reasons:

*Multikey reduction* — restrict the multikey index on the array itself to the subset of documents you actually query, so writes to documents outside the subset don't pay the per-element indexing cost.

```javascript
// orders.items can have 100+ elements — only multikey-index open orders.
db.orders.createIndex(
  { items: 1 },
  {
    partialFilterExpression: { status: "open" },
    name: "idx_items_open"
  }
);
// ✅ Served — query filter includes status:"open" (matches the partial expression)
db.orders.find({ status: "open", items: "SKU-123" });
// ❌ Not served — without status:"open", planner can't use the partial index (COLLSCAN)
db.orders.find({ items: "SKU-123" });
```

*Empty-array enumeration* — find documents whose array is empty without paying the cost of `$size: 0` (which can't use a regular multikey index and forces a scan). A partial index keyed on `_id` and filtered to the empty-array predicate gives you a cheap, direct enumeration.

```javascript
// Fast lookup for "orders with no items" without scanning the collection.
db.orders.createIndex(
  { _id: 1 },
  {
    partialFilterExpression: { items: { $eq: [] } },
    name: "idx_empty_orders"
  }
);
// ✅ Served — query filter matches the partial expression exactly
db.orders.find({ items: { $eq: [] } });
```

### 9. Nested-field filter

```javascript
db.users.find({ "address.city": "Seattle" });
db.users.createIndex({ "address.city": 1 });
```

### 10. Uniqueness constraint + lookup

```javascript
db.users.createIndex({ email: 1 }, { unique: true });  // lookup + enforcement
```

### 11. Optional-field uniqueness

```javascript
// Only enforce uniqueness on documents that actually have phone
db.users.createIndex({ phone: 1 }, { unique: true, sparse: true });
```

### 12. Filtered subset ("only active / published rows")

```javascript
db.products.createIndex(
  { name: 1 },
  { partialFilterExpression: { published: true } }
);
// Queries must include the filter condition to hit the index:
db.products.find({ name: "Laptop Pro", published: true });
```

### 13. Case-insensitive lookup

```javascript
db.users.createIndex(
  { username: 1 },
  { collation: { locale: "en", strength: 2 } }   // case-insensitive
);
db.users.find({ username: "ALICE" })
        .collation({ locale: "en", strength: 2 });  // must match index collation
```
Open-source DocumentDB rejects collation with code 115 until it is turned on; see [index-single-field](index-single-field.md) for the settings.

### 14. Geospatial

```javascript
db.stores.createIndex({ location: "2dsphere" });
db.stores.find({
  location: { $near: { $geometry: { type: "Point", coordinates: [lng, lat] }, $maxDistance: 5000 } }
});
```
This example is geospatial-only: [managed-service limitations](https://learn.microsoft.com/azure/documentdb/limitations#geospatial-indexing-limitations) do not support compound regular-field + geospatial indexes. Do not remove a required business filter from a real query just to fit an index; preserve its result semantics and evaluate that filter separately. See [index-2dsphere-geospatial](index-2dsphere-geospatial.md).

### 15. Full-text (keyword) search

Prefer Azure DocumentDB's dedicated search index (`createSearchIndexes` + `$search`) — see [index-text-prefer-textsearch](index-text-prefer-textsearch.md) and the `full-text-search/` rules.

```javascript
db.runCommand({
  createSearchIndexes: "products",
  indexes: [{
    name: "idx_description_fts",
    definition: {
      mappings: {
        dynamic: false,
        fields: { description: { type: "string" } }
      }
    }
  }]
});

db.products.aggregate([
  { $search: {
      index: "idx_description_fts",
      text: { query: "wireless headphones", path: "description" }
  }},
  { $limit: 10 },
  { $project: { name: 1, score: { $meta: "searchScore" } } }
]);
```

### 16. TTL / self-expiring documents

```javascript
db.sessions.createIndex({ expiresAt: 1 }, { expireAfterSeconds: 0 });
// Documents removed ~60s after expiresAt passes (see index-ttl-expiry).
```

### 17. Vector (similarity) search

See the `vector-search/` rules:
- [vector-choose-index-type](../vector-search/vector-choose-index-type.md)
- [vector-create-diskann-index](../vector-search/vector-create-diskann-index.md)
- [vector-knn-query](../vector-search/vector-knn-query.md)

## Always verify

Compare `explain("executionStats")` and repeated timings on the target workload. Check result correctness and ordering, filter selectivity, examined work and write/storage cost. For a traditional index, expect sorting to remain in memory. For an ordered index, inspect how much of the requested ordering the selected path supplies. The absence of one stage label alone does not establish an index-ordered result.

## References

- [Core indexing principles](../query-optimizer/references/core-indexing-principles.md)
- [Compound indexes](https://learn.microsoft.com/azure/documentdb/indexing#compound-indexes)
