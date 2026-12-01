# fts-multifield-index

**Category:** Full-Text Search · **Priority:** MEDIUM

## Why it matters

When queries span several fields, map every queried field in the **same named
search index**. Each field can keep its own analyzer pair; compound clauses do
not substitute for mapping the paths they reference.

## Incorrect

Assuming `compound` is unavailable and always issuing one query per field adds
unnecessary application-side merging. Conversely, copying Atlas options such as
`minimumShouldMatch` into a DocumentDB query is not supported.

## Correct

The following **mongosh** definition maps five identifier fields plus a Boolean
filter. Follow [authorized setup and readiness](fts-create-search-index.md) before
executing these examples. Query examples are alternatives, not a script that
creates or modifies a live cluster automatically.

```javascript
db.runCommand({
  createSearchIndexes: "products_10M",
  indexes: [
    {
      name: "idx_identifiers_multifield",
      definition: {
        analyzers: [
          {
            name: "kw_lc",
            tokenizer: { type: "keyword" },
            tokenFilters: [
              { type: "lowerCase" },
              { type: "asciiFolding" }
            ]
          },
          {
            name: "kw_lc_edge",
            tokenizer: { type: "keyword" },
            tokenFilters: [
              { type: "lowerCase" },
              { type: "asciiFolding" },
              { type: "edgeGram", minGram: 1, maxGram: 255 }
            ]
          }
        ],
        mappings: {
          dynamic: false,
          fields: {
            serialNumber: { type: "string", analyzer: "kw_lc_edge", searchAnalyzer: "kw_lc" },
            basicNumber:  { type: "string", analyzer: "kw_lc_edge", searchAnalyzer: "kw_lc" },
            customerCode: { type: "string", analyzer: "kw_lc_edge", searchAnalyzer: "kw_lc" },
            partNumber:   { type: "string", analyzer: "kw_lc_edge", searchAnalyzer: "kw_lc" },
            lineNumber:   { type: "string", analyzer: "kw_lc_edge", searchAnalyzer: "kw_lc" },
            inStock: { type: "boolean" }
          }
        }
      }
    }
  ]
});
```

Search any of the explicitly mapped identifier paths with one `text` operator:

```javascript
db.products_10M.aggregate([
  { $search: {
      index: "idx_identifiers_multifield",
      text: {
        query: "Crm",
        path: ["serialNumber", "basicNumber", "customerCode", "partNumber", "lineNumber"]
      }
  } },
  { $limit: 20 },
  { $project: { _id: 1, customerCode: 1, basicNumber: 1, score: { $meta: "searchScore" } } }
]);
```

Alternatively, combine required text and structured conditions with `compound`:

```javascript
db.products_10M.aggregate([
  { $search: {
      index: "idx_identifiers_multifield",
      compound: {
        must: [{ text: { query: "Crm", path: ["customerCode", "partNumber"] } }],
        filter: [{ equals: { path: "inStock", value: true } }]
      }
  } },
  { $limit: 20 },
  { $project: { _id: 1, customerCode: 1, partNumber: 1, score: { $meta: "searchScore" } } }
]);
```

- `must` requires every condition; `mustNot` excludes matches. `should` can improve
  relevance and need not match when the query has required conditions.
- `filter` requires every condition and **can affect relevance**. Do not import a
  non-scoring-filter assumption from Atlas. `minimumShouldMatch` is unsupported.
- Reuse analyzer definitions by name; mix mapping types as needed. Every query
  path must appear in the selected index; wildcard paths are not supported.
- If using a downstream `$match`, place it before the final `$limit`.

## References

- [Structured and multi-field search](https://learn.microsoft.com/azure/documentdb/full-text-search-structured)
- [Custom identifier analysis](https://learn.microsoft.com/azure/documentdb/full-text-search-custom-analyzers#search-multiple-identifier-fields)
