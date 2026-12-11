# fts-create-search-index

**Category:** Full-Text Search · **Priority:** HIGH

## Why it matters

Azure DocumentDB full-text search is driven by a **search index** created with the `createSearchIndexes` database command — **not** `createIndexes` with a `"text"` or `"textSearch"` key type. The search index is separate from regular MQL indexes (it does **not** show up the same way in `getIndexes()`) and defines:

1. **Mappings** — which fields are searchable, their types, and optional per-field analyzers.
2. **Analyzers** (optional) — custom tokenizers and token filters.

These are **mongosh examples**, not a setup script. Follow the
[preview setup and execution boundary](SKILL.md#preview-setup-and-execution-boundary)
first: authoring is not permission to enable a cluster, create/drop an index, or
perform a verification read. The preview activation wait and index build are
separate prerequisites.

## Incorrect

Using a classic text index as though it supplied the preview BM25 search index:

```javascript
// Supported for GA $text, but not a preview BM25 search index
db.products.createIndex({ title: "text" });

// ❌ Also wrong — the DocumentDB search engine does not consume this form
db.runCommand({
  createIndexes: "products",
  indexes: [{ key: { title: "textSearch" }, name: "title_fts" }]
});
```

## Correct

Use `createSearchIndexes` with a `definition.mappings` block. Use static mappings: set `dynamic: false` or omit `dynamic`, and explicitly enumerate all searchable fields:

```javascript
db.runCommand({
  createSearchIndexes: "products_10M",
  indexes: [
    {
      name: "idx_title_standard",
      definition: {
        mappings: {
          dynamic: false,
          fields: {
            title: { type: "string" }
          }
        }
      }
    }
  ]
});

// Separately authorized, one-shot inspection; this is not activation polling.
const searchIndexes = db.products_10M.aggregate([
  { $listSearchIndexes: { name: "idx_title_standard" } }
]).toArray();
const searchReady = searchIndexes.some(index =>
  index.name === "idx_title_standard" &&
  index.status === "READY" && index.queryable === true
);
if (!searchReady) {
  throw new Error("Search index is not ready; do not issue the search query yet.");
}
```

Guidelines:

- **Name the index descriptively** (`idx_<field>_<intent>`). You reference it in `$search` via `index: "<name>"`, so names matter.
- **Static mappings + explicit `fields`** — `dynamic: true` is unsupported, not just a size recommendation. Missing or empty `mappings.fields` is invalid.
- **One field → one mapping entry.** For multiple searchable fields, use a single index with multiple entries (see `fts-multifield-index`), not multiple indexes per field.
- **Add custom analyzers only when needed** — prefix matching, hierarchical IDs, language-specific folding. See `fts-custom-analyzers` and `fts-path-hierarchy`.
- **Inspect search indexes with `$listSearchIndexes`, not `getIndexes()`**, which lists ordinary indexes. Creation can return before the search index is ready. Require `READY` **and** `queryable: true` on the intended named index.
- **Mapping/analyzer changes** need a new named index and an explicit query cutover after readiness. Current management supports creation/listing and `dropIndexes` for deletion, not dedicated search-index update APIs. Deletion requires separate authorization and an exact owned target; do not drop an existing index merely to run an example.

## References

- [Search-index creation and readiness](https://learn.microsoft.com/azure/documentdb/full-text-search-keyword#listing-and-inspecting-search-indexes)
- [Preview limitations and lifecycle](https://learn.microsoft.com/azure/documentdb/limitations#full-text-search-limitations-preview)
