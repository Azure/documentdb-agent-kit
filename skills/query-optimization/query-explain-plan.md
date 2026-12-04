# query-explain-plan

**Category:** Query & Aggregation Optimization · **Priority:** HIGH

## Why it matters

Give the developer two separate answers:

1. **Can this index supply the full requested order?** Decide from the index type, key pattern, filter and sort. Say **yes** or **no** when those facts settle eligibility; do not defer that decision just because no execution plan was supplied.
2. **Did this query use the index for ordering?** That is a runtime question. Request the exact query's winning plan; do not turn an eligibility judgment into a claim about what ran.

## Same ordered index and filter, opposite answers

Suppose `getIndexes()` confirms an ordered compound index `{ zone: 1, priority: -1 }` (`storageEngine.enableOrderedIndexes: true`). Both queries below filter on the first index path. The leading `$in` selects two distinct zones, not one equality value.

```javascript
const filter = { zone: { $in: ["east", "west"] } };
db.jobs.find(filter).sort({ zone: -1, priority: 1 }); // Eligible: complete reverse of the index.
db.jobs.find(filter).sort({ priority: 1 });           // Ineligible for the full order: skips zone.
```

In the first query the leading path remains in the sort, and reversing the scan reverses **both** directions. The two-value `$in` is not by itself a reason to reject the index. In the second query, priority is ordered **within** a zone; walking the two zones in sequence does not give global priority order. The index may still help filter. Combining ordered streams into global order would itself be additional work. Without a plan, do not claim that a particular scan, merge or `SORT` stage ran in either case.

## When the index options or plan are missing

Ask for the actual `getIndexes()` entry. A ticket that omits its options is not evidence that the index is traditional. State the branches: a traditional index may narrow the filter but cannot supply the sort order; for an ordered index, use the supplied keys and query to say whether it would be eligible. If key fields, directions or the filter are missing too, identify precisely what prevents that decision.

Report timing as timing. A lower median alone does not establish that fewer documents were scanned, that the planner picked a particular index, or that the sort disappeared. Ask for examined counts before describing a reduction in scan work.

## Verify what executed

When live verification is authorized, run the **exact production query shape**
(including its projection and limit, if any) against representative data:

```javascript
const plan = await db.orders.find({ customerId }).sort({ createdAt: -1 }).explain("executionStats");
```

- Inspect the whole winning plan: what index and predicates does the scan use?
  A separate `SORT` means sorting work remains; `IXSCAN` alone doesn't answer that question.
- Compare keys and documents examined, rows returned and elapsed time where
  available. For an approved change, compare before and after with the same inputs.
- On a sharded collection, inspect the shards actually reached, if reported.
  Do not assume a filter was targeted from the index name.
- Managed service limits describe in-memory sorting without index pushdown.
  Eligible ordered indexes have their own pushdown rules. Verify the index type
  and observed ordering rather than promising a sort-free plan from the key pattern.

For repeatable CI comparisons use a representative fixture and a workload-specific
budget, not a universal scan ratio or a required stage name.

## References

- [Azure DocumentDB (with MongoDB compatibility) indexing limitations](https://learn.microsoft.com/azure/documentdb/limitations#general-indexing-limitations)
- [Sort pushdown rules for ordered indexes](https://learn.microsoft.com/azure/documentdb/how-to-migrate-ordered-indexes#sort-pushdown-rules)
