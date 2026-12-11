---
name: documentdb-driver
description: MongoDB client lifecycle, application-boundary input validation, and restartable change-stream consumers for Azure DocumentDB (with MongoDB compatibility). Use when implementing process-wide singleton MongoClient reuse, removing per-request clients, caching clients across warm serverless invocations, validating scalar identifiers, positive counts or date-time inputs before database I/O, preserving safe Express JSON-parser 400/413 responses, or checkpointing collection change streams after durable replay-safe work with watch() and resumeAfter. Does not tune pool sizes, timeouts or retries or diagnose network/authentication failures; use documentdb-connection for those tasks, documentdb-local-deployment for local Gateway setup, and documentdb-data-modeling for stored schema and BSON representation choices.
license: MIT
---

# Driver Best Practices — Azure DocumentDB (with MongoDB compatibility)

For developers building or reviewing applications that use Azure DocumentDB, this skill covers three application-code changes: reuse one MongoDB client per process, reject invalid request values before database I/O, and checkpoint collection change streams after durable replay-safe work. The references illustrate these changes in JavaScript, with Express examples; they are not language-specific recipes for Python, Java, Go, or .NET.

Start with [client reuse](driver-singleton-client.md) for client lifecycle changes, or [API input validation](driver-validate-api-inputs.md) for identifiers, counts, timestamps, and safe client-error responses. Use [change-stream checkpoints](driver-change-stream-checkpoint.md) for a serial Node.js consumer that resumes from its durable token and tolerates replay. After applying the relevant rule, your application should share its client rather than recreate it per request, validate supplied values before invoking a database write, or save the complete change-event token only after replay-safe work succeeds. For in-depth pool-size / timeout / retry tuning, see the `documentdb-connection` skill.

## Rules

- [driver-singleton-client](driver-singleton-client.md) — Reuse `MongoClient` as a process-wide singleton; never create a new client per request.
- [driver-validate-api-inputs](driver-validate-api-inputs.md) — Reject invalid identifiers, counts and dates before database I/O; default only omitted fields and preserve safe parser 4xx responses.
- [driver-change-stream-checkpoint](driver-change-stream-checkpoint.md) — When consuming a collection change stream, make the handler replay-safe, save the event token after durable success, and use it on restart.
