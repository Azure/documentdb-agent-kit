# vector-knn-query

**Category:** Vector Search · **Priority:** HIGH

## Why it matters

In Azure DocumentDB (with MongoDB compatibility), kNN searches use the `$search` aggregation stage with the `cosmosSearch` operator. The query vector must match the index's dimensions and use embeddings compatible with its similarity metric. Tune `lSearch` and `k` for the recall/latency tradeoff, and use the optional `filter` field (inside `cosmosSearch`) to apply predicates during vector search rather than discarding top-k results in a later `$match` stage. Prefilter fields need standard indexes in addition to the vector index.

## Incorrect

Using Atlas Vector Search syntax (`$vectorSearch`) — not supported in DocumentDB:

```javascript
db.products.aggregate([
  { $vectorSearch: { index: "vec", path: "embedding", queryVector: qv, numCandidates: 100, limit: 5 } }
]);
```

Or post-filtering that drops 90% of your top-k before the user sees anything:

```javascript
db.products.aggregate([
  { $search: { cosmosSearch: { path: "embedding", vector: qv, k: 10 } } },
  { $match: { inStock: true, price: { $lte: 100 } } } // may leave 1-2 results
]);
```

## Correct

Prerequisites for this Node.js example (run the snippets in an async function or an ES module):

- `db` is a connected MongoDB Node.js driver `Db` for your Azure DocumentDB (with MongoDB compatibility) database; use `db.collection("products")`, not the mongosh-only `db.products` shorthand.
- `products.embedding` already has a vector index. This example keeps the DiskANN `lSearch` option; see [vector-create-diskann-index](vector-create-diskann-index.md) for vector-index setup.
- `userQuery` is the application's input text. `embed(text)` is your application's async embedding function, returning the vector array (not the provider's response envelope). Use the same embedding model and output-dimension configuration as the stored vectors, with preprocessing compatible with the index's similarity metric.
- `expectedDimensions` is a positive integer from your application's verified vector-index configuration (`cosmosSearchOptions.dimensions`), also matching the embedding model's configured output. Do not derive it from the incoming vector's length.

### 1. Prepare the prefilter indexes

[Filtered vector search requires a standard index on each filter property](https://learn.microsoft.com/azure/documentdb/vector-search#filtered-vector-search). For this query, ensure both `inStock` and `price` have indexes, in addition to the existing vector index on `embedding`. If missing, an authorized operator can create them during setup:

```javascript
await db.collection("products").createIndex({ inStock: 1 });
await db.collection("products").createIndex({ price: 1 });
```

Check existing indexes before applying this setup; do not create indexes automatically for each application query. Run queries only after the required indexes are ready.

### 2. Validate the embedding and query

Use `cosmosSearch` with pre-filters and return the score. This application guard accepts only a JavaScript array of finite numbers of the configured length; it is not a statement about every BSON representation the service accepts. It checks shape and values, not whether the embedding came from the correct model or has the right semantic meaning.

```javascript
if (!Number.isInteger(expectedDimensions) || expectedDimensions <= 0) {
  throw new RangeError("expectedDimensions must be a positive integer from the vector-index configuration");
}

const queryVector = await embed(userQuery);
if (!Array.isArray(queryVector) || queryVector.length !== expectedDimensions) {
  throw new TypeError(`Expected an embedding array with ${expectedDimensions} dimensions`);
}
for (const value of queryVector) {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new TypeError("Embedding values must be finite numbers");
  }
}

const hits = await db.collection("products").aggregate([
  {
    $search: {
      cosmosSearch: {
        path: "embedding",
        vector: queryVector,
        k: 10,
        lSearch: 100, // higher than k, boosts recall
        filter: {
          $and: [
            { inStock: { $eq: true } },
            { price: { $lte: 100 } }
          ]
        }
      }
    }
  },
  {
    $project: {
      _id: 1, title: 1, price: 1,
      score: { $meta: "searchScore" }
    }
  }
]).toArray();
```

Tips:
- Keep `lSearch >= k`; raise `lSearch` when recall is low.
- Use the `filter` field for geospatial (`$geoWithin`), range, and equality predicates.
- Always project `searchScore` if you plan to rerank or threshold.

## References

- [Vector search queries and index definitions](https://learn.microsoft.com/azure/documentdb/vector-search)
- [Filtered vector search prerequisites](https://learn.microsoft.com/azure/documentdb/vector-search#filtered-vector-search)
- [Generate embeddings with Azure OpenAI](https://learn.microsoft.com/azure/foundry/openai/how-to/embeddings)
