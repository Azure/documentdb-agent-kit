# index-support-queries

**Category:** Indexing · **Priority:** HIGH

## Why it matters

An index can narrow the rows that need sorting without supplying the order.
On Azure DocumentDB (with MongoDB compatibility), ask which cost matters here:
locating the matches or sorting them. The same index may help one or both.

## Incorrect

```javascript
db.orders.find({ customerId, status: "open" }).sort({ createdAt: -1 });

// Assume a createdAt index would fix this query because it sorts on createdAt.
```

`createdAt` doesn't filter these orders. The query text tells us neither which
index was used nor how much time the sort took.

## Correct

Consider `{ customerId: 1, status: 1 }` **for filtering** if that combination
is selective and no existing index already serves it. If sorting is costly,
compare an ordered `{ customerId: 1, status: 1, createdAt: -1 }`: the two
single-value equality filters fix the prefix before the date. Keep the requested sort.
For offline advice, stop at the candidate and state what remains unverified.
For authorized live verification, inspect index definitions and compare the
same query before and after an approved change:

```javascript
db.orders.getIndexes();
db.orders.find({ customerId, status: "open" })
  .sort({ createdAt: -1 })
  .explain("executionStats");
```

Did the chosen index reduce the candidates examined? Did the plan still sort?
Answer separately. The service limits document in-memory sorting; eligible
ordered indexes have specific pushdown rules. An `IXSCAN` alone is not proof
of index-backed ordering.

## References

- [Indexing in Azure DocumentDB (with MongoDB compatibility)](https://learn.microsoft.com/azure/documentdb/indexing)
- [General indexing limitations](https://learn.microsoft.com/azure/documentdb/limitations#general-indexing-limitations)
- [Ordered-index sort pushdown rules](https://learn.microsoft.com/azure/documentdb/how-to-migrate-ordered-indexes#sort-pushdown-rules)
