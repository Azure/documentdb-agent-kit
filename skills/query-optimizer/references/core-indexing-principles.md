# Core Indexing Principles for Azure DocumentDB

> Reference doc for the `documentdb-query-optimizer` skill. Load this before
> diagnosing slow queries or recommending new indexes.
>
> Source: [Indexing in Azure DocumentDB (with MongoDB compatibility)](https://learn.microsoft.com/azure/documentdb/indexing).

## Why Indexes Matter

A selective filter index can reduce how much data the engine scans to find the
matching documents, even when it still sorts those matches in memory.

But indexes aren't free:

- Every write updates every relevant index (write amplification).
- Each index takes disk and memory (working-set pressure).
- Too many indexes can make the planner pick a worse plan.

**Rule of thumb:** keep the index count per collection well under 20. Drop
unused indexes (check with `$indexStats` aggregation stage or MCP `get_statistics` with scope "index").

## Supported Index Types

Common index types and uses on managed Azure DocumentDB (with MongoDB compatibility):

| Type | When to use |
|---|---|
| **Single field** | Basic filters on one field |
| **Compound** | Filters on multiple paths; sort support depends on index type and query shape |
| **Multikey** | Arrays (created implicitly when a field is an array) |
| **Text** (`createSearchIndexes`) | Full-text search via the `$search` aggregation stage (separate from `createIndex`) |
| **Geospatial** (`2dsphere`) | `$near`, `$geoWithin`, `$geoIntersects` |
| **Wildcard** | Unknown / dynamic field names |
| **Unique** | Enforce uniqueness |
| **TTL** | Auto-expire documents after N seconds |
| **Vector** (`cosmosSearch`) | Similarity search with DiskANN / HNSW / IVF |

Every collection automatically has an `_id` index.

## Choose key order for filtering or sorting

[Azure DocumentDB (with MongoDB compatibility) service limits](https://learn.microsoft.com/azure/documentdb/limitations#general-indexing-limitations)
describe in-memory sorting without index pushdown. The managed service also has
[ordered indexes](https://learn.microsoft.com/azure/documentdb/how-to-migrate-ordered-indexes),
which support sort pushdown for particular index and query shapes. Inspect the
index options (`getIndexes()`, including `storageEngine.enableOrderedIndexes`)
and the exact plan before claiming a sort is index-backed. Community MongoDB's
equality–sort–range (ESR) guideline and a local open-source DocumentDB plan do
not establish that behavior on a managed cluster.

### Filter plus sort example

```javascript
db.orders.find({ status: "shipped", region: "US", total: { $gt: 100 } })
         .sort({ createdAt: -1 });
```

`status` and `region` each fix one value. On an ordered index, try `createdAt` next,
then `total` (ESR) when sorting is the priority. Put `total` next instead (ERS)
when the range is selective: dates then restart at each distinct total. A narrower
`{ status: 1, region: 1, total: 1 }` is also a filter-only candidate. Compare the
[worked alternatives](../../indexing/index-pattern-cookbook.md#7-equality--sort--range)
on the same query; key order doesn't establish the winning plan.

A pagination bound is different. In the following next-page query, `createdAt`
and `_id` occur in **predicates** as well as in the stable sort:

```javascript
db.orders.find({
  customerId,
  $or: [
    { createdAt: { $lt: lastDate } },
    { createdAt: lastDate, _id: { $lt: lastId } }
  ]
}).sort({ createdAt: -1, _id: -1 }).limit(50);
```

Keep both branches so rows sharing a timestamp are neither skipped nor repeated
at the page boundary on unchanged data. For example, test a filter index on
`{ customerId: 1, createdAt: 1 }` for the customer and time bounds. Consider the
`_id` bound if ties are common; measure both branches. These are predicate
benefits, not evidence that the index serves the sort.

## Reading `explain("executionStats")`

Use the actual plan from the target deployment. For summary-only reviews,
identify the measurements needed; do not supply stages or numbers as though
an explain ran. When a plan is available:

| Evidence | How to use it |
|---|---|
| `stage`, `inputStage`, `indexName` | Follow the chosen plan to identify scans, filters and fetches; record the actual index used. |
| `totalKeysExamined`, `totalDocsExamined`, `nReturned` | Compare work with output. A high ratio is a prompt to inspect residual filters and limits, not proof of a missing index. Don't divide by zero. |
| `executionTimeMillis` | Compare like-for-like runs on representative data. |
| Separate `SORT` | Sorting work remains. An index scan elsewhere in the plan may only serve filtering. |

### Covered queries

An eligible ordered index may allow the engine to return the requested fields
without fetching documents. This is separate from index-backed sorting. Report
coverage only when the observed plan and document-read statistics support it;
don't widen a filter index just because a field appears in a projection.

## Common diagnoses

| Symptom in explain | What to check |
|---|---|
| `COLLSCAN` | Is the filter selective enough to justify an index? Does an existing index support it? |
| Separate `SORT` after filtering | Can a selective index reduce scan work before sorting? Are the index and query eligible for ordered-index pushdown? |
| Many keys or documents examined for few results | Which predicates are applied by the scan, and which only after fetching documents? |
| `IXSCAN` but high latency | Inspect downstream stages and representative execution times rather than assuming index use is sufficient. |

## Indexing Anti-Patterns

- **Indexing every field "just in case"** — write amplification; planner
  confusion. Justify keys by their filter, constraint, or verified ordering benefit.
- **Overlapping compound indexes** — `{a:1}` is redundant if `{a:1, b:1}`
  already exists and is used for your `a`-only queries.
- **Indexing low-cardinality booleans alone** — `{active: 1}` where half the
  collection matches isn't selective enough to help. Combine with a more
  selective field.
- **`$where` / JavaScript expressions** — cannot use indexes.
- **Confusing text and search indexes** — `$text` uses a text index, not the
  separate search index used by the `$search` stage.
- **Ignoring `$indexStats`** — indexes with zero hits in weeks are candidates
  for removal.

## Index Build Behaviour

- Check the build mode before scheduling a large index build. Unique index
  builds run in the foreground and block writes.
- Progress can be monitored with `current_ops` (MCP) or
  `db.currentOp({ "command.createIndexes": { $exists: true } })` (mongosh).
- Keep an eye on disk headroom — a large compound index can be tens of GB.

## Special Index Categories

### Text (`createSearchIndexes`)

Full-text search uses a dedicated search index created with the
`createSearchIndexes` database command and queried through the
`$search` aggregation stage — **not** `createIndex({ field: "text" })`
and **not** the community `$text` operator. See the
`full-text-search/` rules for syntax, custom analyzers (edgeGram,
pathHierarchy), scoring, fuzzy, and phrase operators.

### Vector (`cosmosSearch`)

Vector indexes are declared with the `cosmosSearch` key type. Choose by scale:

| Index type | Scale sweet spot |
|---|---|
| `vector-diskann` (recommended) | Up to 500k+ vectors, M30+ tier |
| `vector-hnsw` | Up to ~50k vectors |
| `vector-ivf` | Under ~10k vectors |

If IVF recall is poor, switch to HNSW or DiskANN. See `vector-search/` rules
for index creation, query syntax, product quantization, and half-precision
indexing.

### TTL

TTL indexes auto-expire documents after a configured age. Useful for session
data, audit logs, feature flags.

```javascript
db.sessions.createIndex({ createdAt: 1 }, { expireAfterSeconds: 3600 });
```

## Verification Workflow

1. **Before:** record the actual plan and available scan, sort, and timing metrics.
2. **Propose** an index, naming which predicates it could serve and the write cost.
3. **Get user approval** before creating it; wait for the build to complete.
4. **After:** compare the same query, including sort, projection and limit. Report
   measured changes in filtering and sorting separately, including no improvement.
5. **Monitor** usage across the workload before considering an index for removal.

## References

- [Indexing in Azure DocumentDB (with MongoDB compatibility)](https://learn.microsoft.com/azure/documentdb/indexing)
- [General indexing limitations](https://learn.microsoft.com/azure/documentdb/limitations#general-indexing-limitations)
- [Sort pushdown rules for ordered indexes](https://learn.microsoft.com/azure/documentdb/how-to-migrate-ordered-indexes#sort-pushdown-rules)
