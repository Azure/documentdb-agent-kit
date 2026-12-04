---
name: documentdb-query-optimizer
description: >-
  Help with query optimization and indexing on Azure DocumentDB (with MongoDB compatibility).
  Use only when the user asks for optimization or
  performance: "How do I optimize this query?", "How do I index this?", "Why is
  this query slow?", "Can you fix my slow queries?", etc. Do not invoke for
  general query writing unless user asks for performance or index help. Compare
  indexes for selective filters and for ordering. Use DocumentDB MCP only for authorized live diagnostics.
allowed-tools: mcp__documentdb__*
---

# DocumentDB Query Optimizer

## When This Skill Is Invoked

Invoke **only** when the user wants:

- Query/index **optimization** or **performance** help
- **Why** a query is slow or **how to speed it up**
- **Slow queries** on their cluster and/or **how to optimize them**
- Index recommendations or index review

Do **not** invoke for routine query authoring unless the user has requested help
with optimization, slow queries, or indexing.

## High Level Workflow

### Help with a Specific Query

For a summary-only or offline review, work from the query and any supplied evidence.
Separate candidate indexes from observed plan behavior. Do not connect to MCP or
mongosh, or invent plan stages, counters, or improvements.

For an authorized live diagnosis:

1. Use `list_indexes` (MCP) or `db.<coll>.getIndexes()` (mongosh) to get existing indexes on the collection
2. Use `explain_operation` (MCP) or `.explain("executionStats")` (mongosh)
   to get explain output with execution stats
3. Use `find_documents` (MCP) or `db.<coll>.findOne()` (mongosh) to fetch a sample document to understand the
   schema

First ask which predicates narrow the result set; then ask how those results are
sorted. An index used for the first job is not evidence that it performs the second.

### General Performance Help

For an authorized live investigation not tied to a particular query:

1. Use `list_databases` (MCP) or `show dbs` (mongosh) to understand the database structure
2. Use `get_statistics` with scope "collection" (MCP) or `db.collection.stats()` (mongosh) to identify large collections
3. Use `get_statistics` with scope "index" (MCP) or `db.collection.aggregate([{$indexStats:{}}])` (mongosh) to check existing index usage
4. Use `current_ops` (MCP) or `db.currentOp()` (mongosh) to see currently running operations
5. Suggest reviewing the most-used collections for missing indexes

## MCP Tools Available

When DocumentDB MCP server is connected, these tools are available:

| Tool name (exact) | Description |
| :--- | :--- |
| `list_indexes` | List all indexes on a collection — check if the query can use an existing index |
| `explain_operation` | Run explain with executionStats for any operation (find, aggregate, count) |
| `find_documents` | Fetch sample documents to understand schema — use with limit=1 |
| `get_statistics` | Get collection or index statistics (use scope: "collection" or "index") |
| `current_ops` | Get currently running database operations |
| `create_index` | Create a new index (only after user approval) |
| `drop_index` | Drop an existing index (only after user approval) |
| `sample_documents` | Sample random documents from a collection |

## Local mongosh Commands (No MCP Required)

For authorized live diagnostics when MCP is unavailable:

```javascript
// Explain a find query
db.collection.find({filter}).explain("executionStats")

// Explain an aggregation pipeline
db.collection.aggregate([{$match:...}, {$group:...}]).explain("executionStats")

// Explain a count
db.runCommand({explain: {count: "collection", query: {filter}}, verbosity: "executionStats"})

// Collection statistics
db.collection.stats()

// List indexes
db.collection.getIndexes()

// Index usage statistics
db.collection.aggregate([{$indexStats: {}}])

// Sample documents
db.collection.aggregate([{$sample: {size: 3}}])

// Currently running operations
db.currentOp()
```

## Load References

Before beginning diagnosis and recommendation, load reference files.

Always load:

- [Core indexing principles](references/core-indexing-principles.md)

For a worked filter-plus-sort example, see [Indexes for query filters](references/index-support-queries.md).

## Diagnostic Workflow

### Step 1: Gather Information

For live diagnosis, use the actual query shape, including its projection and limit:

**Via MCP (when connected):**

```text
list_indexes({ db_name: "<db>", collection_name: "<coll>" })
```

```text
explain_operation({
  db_name: "<db>",
  collection_name: "<coll>",
  operation: {
    find: "<coll>",
    filter: <filter>,
    sort: <sort>,
    projection: <projection>,
    limit: <n>
  }
})
```

For aggregation pipelines:

```text
explain_operation({
  db_name: "<db>",
  collection_name: "<coll>",
  operation: {
    aggregate: "<coll>",
    pipeline: <pipeline_array>,
    cursor: {}
  }
})
```

**Via mongosh (no MCP):**

```javascript
use <db>
db.<coll>.getIndexes()
db.<coll>.find(<filter>, <projection>).sort(<sort>).limit(<n>).explain("executionStats")
db.<coll>.aggregate(<pipeline>).explain("executionStats")
```

### Step 2: Analyze Explain Output

Read the full winning plan, including nested stages. Record the chosen index,
which predicates it serves, and any separate `SORT`. Where reported, compare
`totalKeysExamined`, `totalDocsExamined`, `nReturned`, and `executionTimeMillis`.
Index inventory and usage statistics come from separate commands, not from an
assumed explain response.

### Step 3: Diagnose

- **Collection scan or many documents examined:** check filter selectivity and
  existing indexes. A scan on a small collection or broad predicate need not be a defect.
- **Many keys examined for few results:** check which conditions the index actually
  narrows and which are applied later. Account for the query's limit.
- **Separate sort:** the chosen plan still sorts; this is not proof of a missing
  sort-field index. An `IXSCAN` can serve the filter and feed a `SORT`.

### Step 4: Recommend

For an ordered compound candidate, start with single-value equality keys. If avoiding
sort work is the priority, try **Equality–Sort–Range (ESR)**. If a tight range
can eliminate most candidates, compare **Equality–Range–Sort (ERS)** or a narrower
filter-only index and budget for sorting. Keep the query's sort and tie-breaker.

[Azure DocumentDB (with MongoDB compatibility) service limits](https://learn.microsoft.com/azure/documentdb/limitations#general-indexing-limitations)
describe in-memory sorting without index pushdown. The more specific
[ordered-index guide](https://learn.microsoft.com/azure/documentdb/how-to-migrate-ordered-indexes#sort-pushdown-rules)
documents pushdown for eligible ordered indexes and query shapes. Do not apply
community MongoDB's equality–sort–range (ESR) rule as a managed-service guarantee,
or infer managed behavior from a local open-source DocumentDB plan. Verify the
index type and the exact managed plan before attributing ordering to an index.

### Step 5: Verify the recommendation

With user approval for any index creation, compare the same query before and
after the build on representative data. Report whether fewer keys or documents
were examined and whether the plan still sorts; those are separate findings.
Without that evidence, leave the recommendation unverified.

## Example Workflow

**User:** “Why is this query slow?”

```javascript
db.orders.find({ status: "shipped", region: "US" }).sort({ date: -1 })
```

**Summary-only:** `status` and `region` filter orders; `date` only orders the
matches. If the combination is selective and existing indexes do not already
serve it, consider `{ status: 1, region: 1 }` to find the matching orders with
less scanning. If order matters, compare an ordered `{ status: 1, region: 1, date: -1 }`:
the two equality keys fix one group whose entries are sorted by date. Keep the query's
`.sort({ date: -1 })`; only the target plan shows whether this path supplied the order.

**Live verification, when requested:** inspect the index definitions and run
`explain_operation` on that find, or use mongosh:

```javascript
use store
db.orders.getIndexes()
db.orders.find({ status: "shipped", region: "US" }).sort({ date: -1 }).explain("executionStats")
```

Compare the observed scan work and sorting with the baseline. Do not report a
sort as eliminated just because the filter became cheaper.

## Azure DocumentDB Specifics

- **Index types supported**: Single field, compound, text, geospatial
  (2dsphere), wildcard, unique
- **Default _id index**: Every collection has an automatic `_id` index
- **Compound index limit**: Check current Azure documentation for maximum
  number of fields in a compound index
- **Index builds**: Index creation on Azure DocumentDB may take time for large collections;
  plan for build load and check the build mode (unique builds can block writes)
- **Covered queries**: Eligible ordered indexes can support index-only reads.
  Verify document fetches in the plan; a matching field list is not proof
- **Vector search**: Azure DocumentDB supports vector indexes (IVF, HNSW) for similarity
  search. If IVF recall is poor, recommend switching to HNSW.

## Output Format

- Keep answers short and clear: a few sentences on index and optimization
  suggestions, and reasoning behind them
- Focus on highest-impact optimizations first
- Do not use strong language like "You should definitely create these indexes"
  — explain they are suggestions with reasoning
- Consider how many indexes already exist — there shouldn't generally be
  more than 20
- Do not create or drop indexes directly via MCP unless the user gives approval
- Present before/after metrics when possible

## Safety Rules

- **NEVER create or drop indexes without explicit user approval**
- Always explain the expected benefit and cost of the change before asking for
  approval
- If the collection has many existing indexes (>15), warn about the overhead of
  adding more
- For drop recommendations, explain the impact on other queries that may use
  the index
