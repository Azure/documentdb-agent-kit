# model-schema-versioning

**Category:** Data Modeling · **Priority:** MEDIUM

## Why it matters

Document schemas evolve. Without a version marker, application code must handle every historical shape implicitly via `if` chains, and migrations become risky all-or-nothing operations. A `schemaVersion` field enables **lazy per-document migration** and safe forward evolution.

## Incorrect

```javascript
// No version; code silently handles both shapes
if (Array.isArray(doc.addresses)) { /* new */ } else { /* old */ }
```

## Correct

This is a Node.js driver fragment, not a standalone script. Pass an authenticated `users` collection and an existing document from an unsharded collection. Call it with `await normalize(users, doc)`. Writers changing the legacy address must participate in the same migration/concurrency policy. Do not migrate a sharded collection until its exact write-routing filter is defined.

```javascript
async function normalize(users, doc) {
  if (doc.schemaVersion === 2) return doc;
  if (doc.schemaVersion !== 1 || !doc.address || typeof doc.address !== "object" || Array.isArray(doc.address)) {
    throw new Error("Unsupported schema version or invalid legacy address; migration stopped");
  }
  const result = await users.updateOne(
    { _id: doc._id, schemaVersion: 1, address: doc.address },
    {
      $set: { addresses: [doc.address], schemaVersion: 2 },
      $unset: { address: "" }
    }
  );
  if (!result.acknowledged) throw new Error("Schema migration was not acknowledged");
  const stored = await users.findOne({ _id: doc._id });
  if (!stored || stored.schemaVersion !== 2 || !Array.isArray(stored.addresses) || Object.prototype.hasOwnProperty.call(stored, "address")) {
    throw new Error("Schema migration readback failed or concurrent legacy write detected; stop and inspect");
  }
  return stored;
}
```

A zero matched count requires fresh readback, not an unconditional rewrite: another writer may already have migrated or changed the document. Missing or newer schema versions are explicit stop conditions, not implicitly version 1.

## References

- MongoDB Schema Versioning pattern
