# Compound indexes for managed Azure DocumentDB (with MongoDB compatibility)

**Category:** Indexing · **Priority:** CRITICAL

## Which index are you designing?

The [general indexing limits](https://learn.microsoft.com/azure/documentdb/limitations#general-indexing-limitations) describe in-memory sorting; the [ordered-index guide](https://learn.microsoft.com/azure/documentdb/how-to-migrate-ordered-indexes#sort-pushdown-rules) documents sort pushdown for particular index and query shapes. Inspect the **specific** `db.orders.getIndexes()` entry. `storageEngine.enableOrderedIndexes: true` means ordered; false or absent **in the complete entry** means traditional. A ticket that omits the options, a key pattern alone, or a cluster default does not identify an existing index.

- **Traditional:** index selective filters or a constraint. Its compound paths have independent index trees. Filtering may leave fewer rows to sort, but this index does not supply their order.
- **Ordered compound:** the query must filter on the first indexed path. For ordering, compare the requested paths in sequence and their directions (forward or complete reverse). A missing or varying intervening key can break the order; a partial direction match can leave a residual sort.

## Equality–Sort–Range (ESR) or Equality–Range–Sort (ERS)?

```javascript
db.orders.find({ tenantId: "t1", total: { $gt: 100 } }).sort({ createdAt: -1 });
```

For this query, compare two **ordered** key patterns:

- **ESR — prioritize sorting:** `{ tenantId: 1, createdAt: -1, total: 1 }`. Within one tenant, entries are ordered by date across different totals. That order can matter even though `createdAt` isn't a predicate. A trailing `total` may require examining more entries to find matches.
- **ERS — prioritize a selective range:** `{ tenantId: 1, total: 1, createdAt: -1 }`. This groups qualifying totals together, but dates are ordered *within each total*, not across all qualifying totals. Compare the cost of a separate sort; if `createdAt` serves no other purpose, also compare the narrower `{ tenantId: 1, total: 1 }`.

[MongoDB's ESR guideline](https://www.mongodb.com/docs/manual/tutorial/equality-sort-range-guideline/) is a way to choose candidates, not a promise of managed pushdown. One scalar equality fixes a prefix value; a range or multi-value `$in` does not. Learn requires a prefix match for `$in` or non-equality shapes. It does not show the three-key `createdAt`-only sort above: logical order within a tenant is not proof of managed suffix-only pushdown. Keep the requested sort and compare the exact plans.

### Ordered-index example: same keys, different eligibility

```javascript
// Learn's prefix example, with renamed keys and a descending second key:
// ordered { tenantId: 1, total: -1 }
const filter = { tenantId: "t1", total: { $in: [100, 200] } };
db.orders.find(filter).sort({ tenantId: 1, total: -1 }); // Eligible: matches the prefix and directions.
db.orders.find(filter).sort({ total: -1 });              // In-memory sort per the guide: omits the prefix in this $in shape.
```

Here `$in` is on **total**, not `tenantId`. When `$in` is on the **leading** path, skipping that path would also cross multiple distinct groups; see the [forward/reverse eligibility example](../query-optimization/query-explain-plan.md). Eligibility concerns this index, not which plan the optimizer selects.

## When a sort field also filters rows

On a later page ordered by `createdAt` and `_id`, a continuation predicate might select documents older than the last timestamp, or documents at that timestamp with a smaller `_id`. Those fields now help define **which rows qualify**, not just their order. Evaluate the filtering benefit of a scoped compound candidate on both branches. Keep the explicit sort and use the same BSON types as the stored values; neither the compound candidate nor the existing `_id` index guarantees that the sort disappears.

## What counts as an improvement?

Compare the same query before and after on representative data: check returned rows and order, examined work, repeated latency and index write/storage cost. Record what the target's `explain("executionStats")` actually reports. If you have only a summary, don't infer the physical sort or scan from a timing or document count. Sorting remaining in the plan is not a failed filter optimization.

For another engine or deployment, verify its own documented behavior. See also [core indexing principles](../query-optimizer/references/core-indexing-principles.md).
