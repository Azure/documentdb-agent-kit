# Compound indexes for managed Azure DocumentDB (with MongoDB compatibility)

**Category:** Indexing · **Priority:** CRITICAL

## Start with the filter, not the sort specification

Start by identifying the **actual index** on the managed Azure DocumentDB (with MongoDB compatibility) cluster. The [general limitations](https://learn.microsoft.com/azure/documentdb/limitations#general-indexing-limitations) describe in-memory sorting; the [ordered-index guide](https://learn.microsoft.com/azure/documentdb/how-to-migrate-ordered-indexes#sort-pushdown-rules) documents when an ordered index can do some or all of that work. Neither “ESR always removes the sort” nor “Azure never supports index-backed sorting” is a safe answer.

1. Inspect `db.orders.getIndexes()`. Look for `storageEngine.enableOrderedIndexes: true` on the index in question. Newer clusters enable ordered indexes by default, but a cluster default is not evidence about an existing index.
2. **Traditional (non-ordered) index:** design for selective filters or a required constraint. Filtering can reduce the input to an in-memory sort, but the index does not supply the output order.
3. **Ordered compound index:** check the filter on the first indexed path, applicable prefix rules (including `$in` or ranges), and the requested sort fields and directions. A full direction match or its complete reverse can provide the full order; a partial match may leave sorting work. Confirm the chosen path with the actual `explain("executionStats")` on the target.

### Ordered-index example: same keys, different sort outcome

```javascript
// Existing ordered index: { tenantId: 1, total: -1 }, verified via getIndexes().
const filter = { tenantId: "t1", total: { $in: [100, 200] } };
db.orders.find(filter).sort({ tenantId: 1, total: -1 }); // eligible: prefix and directions match
db.orders.find(filter).sort({ total: -1 });              // skips prefix with $in; expect in-memory sorting
```

These are eligibility examples, not measured plans. A compound key pattern alone does not establish that the planner picked that index or eliminated sorting. An ordered compound index needs its first path filtered; the same first-path restriction is not a universal rule for traditional compound indexes.

## Filter-first example: traditional or unverified index

```javascript
db.orders.find({ tenantId: "t1", total: { $gt: 100 } }).sort({ createdAt: -1 });
// Candidate for the filter, to compare against the existing indexes:
db.orders.createIndex({ tenantId: 1, total: 1 });
```

Keep `.sort({ createdAt: -1 })` for correct output order. Here `createdAt` is not a predicate. Do not append it just to promise sort elimination. If an ordered index is proposed specifically for ordering, evaluate that purpose under the rules above. Choose compound keys and their order for actual query filters, including any prefix used by other frequent queries. Check the target plan rather than promising a scan type or a particular examined/returned ratio.

## When a sort field also filters rows

On a later page ordered by `createdAt` and `_id`, a continuation predicate might select documents older than the last timestamp, or documents at that timestamp with a smaller `_id`. Those fields now help define **which rows qualify**, not just their order. Evaluate the filtering benefit of a scoped compound candidate on both branches. Keep the explicit sort and use the same BSON types as the stored values; neither the compound candidate nor the existing `_id` index guarantees that the sort disappears.

## What counts as an improvement?

Compare the same query before and after on representative data: check returned rows and order, examined work, repeated latency and index write/storage cost. Record what the target's `explain("executionStats")` actually reports. If you have only a summary, don't infer the physical sort or scan from a timing or document count. Sorting remaining in the plan is not a failed filter optimization.

For another engine or deployment, verify its own documented behavior. See also [core indexing principles](../query-optimizer/references/core-indexing-principles.md).
