# query-explain-plan

**Category:** Query & Aggregation Optimization · **Priority:** HIGH

## Why it matters

For a sorted query on managed Azure DocumentDB, ask two questions: which index,
if any, narrows the filter, and how are the remaining documents ordered? A plan
can use an index and still sort in memory.

## Incorrect

```javascript
// An index exists on { customerId: 1, createdAt: -1 }, so assume no sort work.
const results = await db.orders.find({ customerId }).sort({ createdAt: -1 }).toArray();
```

The index definition isn't an execution plan. The same applies to a local
open-source DocumentDB plan or community MongoDB's equality–sort–range advice:
neither proves how this managed query runs.

## Correct

In a summary-only review, identify `customerId` as a filter and `createdAt` as
an ordering requirement. A selective customer filter may reduce sort input;
without runtime evidence, do not report an index used, a `SORT` removed, or a
latency improvement.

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

- [Azure DocumentDB indexing limitations](https://learn.microsoft.com/azure/documentdb/limitations#general-indexing-limitations)
- [Sort pushdown rules for ordered indexes](https://learn.microsoft.com/azure/documentdb/how-to-migrate-ordered-indexes#sort-pushdown-rules)
