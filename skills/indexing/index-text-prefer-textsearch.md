# index-text-prefer-textsearch

**Category:** Indexing · **Priority:** HIGH

## Why it matters

Azure DocumentDB (with MongoDB compatibility) supports two distinct text-search paths. Classic
`{ field: "text" }` indexes and `$text` are **generally available**. Preview BM25
search uses separate indexes created with `createSearchIndexes` and queried with
`$search`; enabling the preview does not change existing `$text` workloads.

Choose preview search for its BM25, analyzers, fuzzy and structured-search
features, not because classic text indexes are invalid. BM25 and vector search
can share a collection without a separate Azure AI Search service.

## Incorrect

Treating a classic text index as a preview BM25 search index. This **mongosh**
example is a supported GA `$text` path, not a substitute for `$search`:

```javascript
db.products.createIndex({ name: "text", description: "text" });
db.products.find({ $text: { $search: "wireless headphones" } });
```

Also wrong — trying to create the search index via `createIndexes` with a `"textSearch"` key (a common confusion from older docs):

```javascript
// ❌ The DocumentDB search engine does not consume this shape
db.runCommand({
  createIndexes: "products",
  indexes: [{ key: { description: "textSearch" }, name: "description_textSearch" }]
});
```

## Correct

For preview BM25, use `createSearchIndexes` + `$search`. These are **mongosh**
examples, not an automatically executable migration. Follow
[preview authorization, activation and index readiness](../full-text-search/fts-create-search-index.md)
first; authoring is not permission to enable, create, drop, or verify anything.
Do not silently fall back to `$text`.

```javascript
db.runCommand({
  createSearchIndexes: "products",
  indexes: [
    {
      name: "idx_description_fts",
      definition: {
        mappings: {
          dynamic: false,
          fields: { description: { type: "string" } }
        }
      }
    }
  ]
});

// Separately authorized readiness inspection before the query.
const descriptionIndexes = db.products.aggregate([
  { $listSearchIndexes: { name: "idx_description_fts" } }
]).toArray();
if (!descriptionIndexes.some(index =>
  index.name === "idx_description_fts" &&
  index.status === "READY" && index.queryable === true
)) {
  throw new Error("Search index is not ready; do not query yet.");
}

db.products.aggregate([
  {
    $search: {
      index: "idx_description_fts",
      text: { query: "wireless headphones", path: "description" }
    }
  },
  { $limit: 10 },
  { $project: { _id: 0, name: 1, description: 1, score: { $meta: "searchScore" } } }
]);
```

For detailed operator coverage — `text`, `phrase` (with `slop`), `fuzzy` (with `maxEdits`), custom analyzers for prefix matching, and BM25 + vector hybrid retrieval via RRF — see the `full-text-search/` rules:

- [fts-create-search-index](../full-text-search/fts-create-search-index.md)
- [fts-basic-search](../full-text-search/fts-basic-search.md)
- [fts-fuzzy-search](../full-text-search/fts-fuzzy-search.md)
- [fts-phrase-search](../full-text-search/fts-phrase-search.md)
- [fts-custom-analyzers](../full-text-search/fts-custom-analyzers.md)
- [fts-path-hierarchy](../full-text-search/fts-path-hierarchy.md)
- [fts-multifield-index](../full-text-search/fts-multifield-index.md)
- [fts-hybrid-search](../full-text-search/fts-hybrid-search.md)

## References

- Azure DocumentDB full-text search (in this kit, `full-text-search/` rules)
- [`$search` aggregation stage on Azure DocumentDB (with MongoDB compatibility)](https://learn.microsoft.com/azure/documentdb/full-text-search-overview)

