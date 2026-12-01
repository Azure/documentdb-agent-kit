# fts-hybrid-search

**Category:** Full-Text Search · **Priority:** MEDIUM

## Why it matters

Keyword retrieval can miss paraphrases; vector retrieval can miss exact identifiers.
Reciprocal Rank Fusion (RRF) combines **ranks**, not incomparable BM25 and vector
scores. Both index types can live on the same collection without a separate Azure
AI Search service. Evaluate quality on your workload rather than assuming fusion
always improves recall or precision.

## Incorrect

Adding raw BM25 and vector scores, claiming `compound` is unavailable, or using
`$rankFusion` (not currently supported) as the fusion stage. `compound` can combine
conditions in the keyword arm; it is not itself keyword/vector rank fusion.

## Correct

### Prerequisites and example scope

Follow [preview setup and authorization](SKILL.md#preview-setup-and-execution-boundary).
Authoring this pipeline is not permission to enable a cluster, create/drop indexes,
generate embeddings, or execute verification reads. Confirm the exact target and
explicit authorization before any such operation; otherwise continue offline.

These examples assume an existing `products` collection with:

- A search index named `idx_description_fts`, statically mapping `description` as
  `string`, reporting both `READY` and `queryable: true` through
  [`$listSearchIndexes`](fts-create-search-index.md).
- A suitable `cosmosSearch` vector index on `embedding`; see
  [vector index guidance](../vector-search/SKILL.md). Choose its kind and dimensions
  for the target and embedding model rather than copying an arbitrary setup.
- A caller-supplied numeric query vector from the same embedding model/dimensions
  as the stored vectors. Embedding generation and database execution are **not**
  implemented by this example.

### Server-side RRF pipeline shape (JavaScript, no database call)

This complete function only **constructs** a pipeline. It does not connect, embed,
create indexes, or run an aggregation. `queryVector` and `userQuery` are explicit
caller inputs. Use positive bounded candidate depths appropriate to the workload;
this example fixes both depths at 50 and the final depth at 10.

```javascript
function buildHybridPipeline(userQuery, queryVector) {
  const rrfK = 60;
  const vectorDepth = 50;
  const keywordDepth = 50;
  const topN = 10;
  return [
    // Vector arm: input is already ranked by vector similarity.
    { $search: { cosmosSearch: { path: "embedding", vector: queryVector, k: vectorDepth } } },
    { $project: { _id: 1, title: 1 } },
    { $group: { _id: null, hits: { $push: "$$ROOT" } } },
    { $unwind: { path: "$hits", includeArrayIndex: "rank" } },
    { $project: {
        _id: "$hits._id",
        title: "$hits.title",
        rrf: { $divide: [1, { $add: ["$rank", rrfK, 1] }] }
    } },
    // Keyword arm: $search is first in this subpipeline too.
    { $unionWith: {
        coll: "products",
        pipeline: [
          { $search: {
              index: "idx_description_fts",
              text: { query: userQuery, path: "description" }
          } },
          { $limit: keywordDepth },
          { $project: { _id: 1, title: 1 } },
          { $group: { _id: null, hits: { $push: "$$ROOT" } } },
          { $unwind: { path: "$hits", includeArrayIndex: "rank" } },
          { $project: {
              _id: "$hits._id",
              title: "$hits.title",
              rrf: { $divide: [1, { $add: ["$rank", rrfK, 1] }] }
          } }
        ]
    } },
    { $group: { _id: "$_id", title: { $first: "$title" }, score: { $sum: "$rrf" } } },
    { $sort: { score: -1 } },
    { $limit: topN }
  ];
}
```

For separately authorized execution, a **Node driver** `Db` uses
`db.collection("products").aggregate(pipeline)`, whereas **mongosh** uses
`db.products.aggregate(pipeline)`. Supply the builder's returned pipeline to the
chosen interface; these are interface descriptions, not connection/setup scripts.
A single aggregation avoids application-side fusion, but does not guarantee one
network round trip: embedding requests and cursor `getMore` traffic are separate.

The projections before `$push` avoid collecting entire documents/embeddings.
Candidate depths bound the number of collected hits, not their byte size or total
query resource use. If adding eligibility filters, apply them before each arm's
candidate cutoff; do not filter only after the final result limit.

### Rank arithmetic and tuning

`includeArrayIndex` is zero-based, so each contribution is
`1 / (rrfK + rank + 1)`. With a weight `w`, use `w / (rrfK + rank + 1)`;
retain the `+1`. Sum contributions by `_id`, then sort descending and limit.
For already-ranked application-side lists, the same arithmetic is an alternative;
see the public client-side example below rather than assuming raw scores match.

- Smaller `rrfK` makes the relative penalty for lower ranks stronger. Tune it and
  any weights using workload evidence, not a universal quality claim.
- Tied scores have no specified order here. Do not claim identical ordering to a
  client implementation, especially one serializing `_id` values to strings.
- This is a documentation pipeline shape, not a production retrieval helper with
  input validation, timeouts, authentication, retries, or cleanup. Offline tests
  check syntax, structure and rank arithmetic only, not service execution or
  relevance quality.

## References

- [Hybrid search and server-side RRF](https://learn.microsoft.com/azure/documentdb/full-text-search-hybrid#server-side-rrf-with-unionwith)
- [Client-side RRF alternative](https://learn.microsoft.com/azure/documentdb/full-text-search-hybrid#step-3-reciprocal-rank-fusion-rrf)
- [Structured keyword conditions](https://learn.microsoft.com/azure/documentdb/full-text-search-structured)
- [Current preview limitations](https://learn.microsoft.com/azure/documentdb/limitations#full-text-search-limitations-preview)
