# fts-basic-search

**Category:** Full-Text Search · **Priority:** HIGH

## Why it matters

The `$search` aggregation stage with the `text` operator runs a BM25-scored keyword search against a field covered by a search index created with `createSearchIndexes`. Use it instead of `$regex` for keyword lookup on large collections — regex is unranked and its performance depends on the pattern and available indexes.

Always:

- Put `$search` **first** in the pipeline so it uses the index and narrows early.
- Pass `index: "<name>"` explicitly — omission targets `default`, not an arbitrary index.
- Use a downstream **`{ $limit: N }`** stage to cap results (there is no `count` / `limit` field inside `$search` in the Azure DocumentDB syntax).
- Project `score: { $meta: "searchScore" }` so callers can rank, threshold, or rerank.

Examples use **mongosh**, after [authorized setup and readiness](fts-create-search-index.md).

## Incorrect

Substring `$regex` as a keyword search — unranked and without analyzed keyword semantics:

```javascript
db.products_10M.find({ title: { $regex: "bracket", $options: "i" } });
```

`$search` without targeting an index, or trying to limit via a non-existent `count` field:

```javascript
db.products_10M.aggregate([
  { $search: { text: { query: "bracket", path: "title" }, count: 20 } }
  // ❌ `count` is not a valid $search field in DocumentDB; use a $limit stage
]);
```

## Correct

```javascript
db.products_10M.aggregate([
  {
    $search: {
      index: "idx_title_standard",
      text: {
        query: "bracket",
        path: "title"
      }
    }
  },
  { $limit: 20 },
  {
    $project: {
      _id: 0,
      title: 1,
      score: { $meta: "searchScore" }
    }
  }
]);
```

Tips:

- **Preserve relevance order.** `$limit` caps results; it does not sort. `$search` returns results sorted by BM25 score descending — projection of `searchScore` lets the caller see the scores; add `{ $sort: { score: -1 } }` only when a later stage disturbs order.
- **Use explicit mapped paths.** `text.path` accepts a field name or an array of paths; every path must be in the selected index. See [multi-field search](fts-multifield-index.md).
- **Combine mapped conditions with `compound`.** Its `filter` clauses can affect relevance; do not assume scores stay unchanged. For a downstream `$match`, put it before the final `$limit`, as below.
- **Pick the right analyzer at index time.** A plain `text` search against an `edgeGram`-indexed field is how prefix matching works (see `fts-custom-analyzers`); against a standard mapping it's BM25 on tokenized terms.

For a condition outside the search mapping, filter eligible results before capping:

```javascript
db.products_10M.aggregate([
  { $search: { index: "idx_title_standard", text: { query: "bracket", path: "title" } } },
  { $match: { inStock: true } },
  { $limit: 20 },
  { $project: { _id: 0, title: 1, score: { $meta: "searchScore" } } }
]);
```

## References

- [Azure DocumentDB (with MongoDB compatibility) — full-text search](https://learn.microsoft.com/azure/documentdb/full-text-search-keyword)
