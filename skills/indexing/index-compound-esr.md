# Compound indexes for managed Azure DocumentDB (with MongoDB compatibility)

**Category:** Indexing · **Priority:** CRITICAL

## Which index are you designing?

Traditional indexes can narrow filters but do not supply sort order. The [ordered-index guide](https://learn.microsoft.com/azure/documentdb/how-to-migrate-ordered-indexes#match-the-sort-order) documents index-based sorting for eligible index and query shapes. Inspect the **specific** `db.orders.getIndexes()` entry. `storageEngine.enableOrderedIndex: true` means ordered; false or absent **in the complete entry** means traditional. A ticket that omits the options, a key pattern alone, or a cluster default does not identify an existing index.

- **Traditional:** index selective filters or a constraint. Its compound paths have independent index trees. Filtering may leave fewer rows to sort, but this index does not supply their order.
- **Ordered compound:** filtering requires the first indexed field. Sorting must follow the index field order and directions, or their complete reverse. Earlier fields can be skipped if fixed by single-value equality filters; a range or multi-value `$in` on a skipped field does not fix it to one value. Sort-only queries can use a matching leading sort prefix without a filter. Confirm with `explain` whether an additional sort is needed.

## Equality–Sort–Range (ESR) or Equality–Range–Sort (ERS)?

```javascript
db.orders.find({ tenantId: "t1", total: { $gt: 100 } }).sort({ createdAt: -1 });
```

For this query, compare two **ordered** key patterns:

- **ESR — prioritize sorting:** `{ tenantId: 1, createdAt: -1, total: 1 }`. Within one tenant, entries are ordered by date across different totals. That order can matter even though `createdAt` isn't a predicate. A trailing `total` may require examining more entries to find matches.
- **ERS — prioritize a selective range:** `{ tenantId: 1, total: 1, createdAt: -1 }`. This groups qualifying totals together, but dates are ordered *within each total*, not across all qualifying totals. Compare the cost of a separate sort; if `createdAt` serves no other purpose, also compare the narrower `{ tenantId: 1, total: 1 }`.

Use ESR and ERS to choose candidates to test, not to promise the planner selects them. One scalar equality fixes a preceding key; a range or multi-value `$in` on that preceding key does not. A predicate on a later key does not undo the fixed earlier key. Keep the requested sort and compare the exact plans, including any additional sort work.

### Ordered-index example: equality-fixed prefix

```javascript
// Example of the documented equality-prefix rule:
// ordered { tenantId: 1, total: -1 }
const filter = { tenantId: "t1", total: { $in: [100, 200] } };
db.orders.find(filter).sort({ tenantId: 1, total: -1 }); // Eligible: matches the prefix and directions.
db.orders.find(filter).sort({ total: -1 });              // Can use index ordering because tenantId is fixed by equality; verify with explain.
```

Here `$in` is on **total**, not the skipped preceding key `tenantId`; both sorts are ordering candidates. When multi-value `$in` is on the **leading** path, skipping that path would cross multiple distinct groups; see the [forward/reverse eligibility example](../query-optimization/query-explain-plan.md). These are eligibility examples, not observed service plans: use the exact query's `explain` to verify index selection and any additional sort.

## When a sort field also filters rows

On a later page ordered by `createdAt` and `_id`, a continuation predicate might select documents older than the last timestamp, or documents at that timestamp with a smaller `_id`. Those fields now help define **which rows qualify**, not just their order. Evaluate the filtering benefit of a scoped compound candidate on both branches. Keep the explicit sort and use the same BSON types as the stored values; neither the compound candidate nor the existing `_id` index guarantees that the sort disappears.

## What counts as an improvement?

Compare the same query before and after on representative data: check returned rows and order, examined work, repeated latency and index write/storage cost. Record what the target's `explain("executionStats")` actually reports. If you have only a summary, don't infer the physical sort or scan from a timing or document count. Sorting remaining in the plan is not a failed filter optimization.

For another engine or deployment, verify its own documented behavior. See also [core indexing principles](../query-optimizer/references/core-indexing-principles.md).
