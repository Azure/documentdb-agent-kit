---
name: documentdb-driver
description: MongoDB client lifecycle and application-boundary input validation for Azure DocumentDB (with MongoDB compatibility). Use when implementing process-wide singleton MongoClient reuse, removing per-request clients, caching clients across warm serverless invocations, validating scalar identifiers, positive counts or date-time inputs before database I/O, or preserving safe Express JSON-parser 400/413 responses. Does not tune pool sizes, timeouts or retries or diagnose network/authentication failures; use documentdb-connection for those tasks, documentdb-local-deployment for local Gateway setup, and documentdb-data-modeling for stored schema and BSON representation choices.
license: MIT
---

# Driver Best Practices — Azure DocumentDB (with MongoDB compatibility)

For developers building or reviewing applications that use Azure DocumentDB, this skill covers two application-code changes: reuse one MongoDB client per process, and reject invalid request values before database I/O. The references illustrate these changes in JavaScript, with Express examples; they are not language-specific recipes for Python, Java, Go, or .NET.

Start with [client reuse](driver-singleton-client.md) for client lifecycle changes, or [API input validation](driver-validate-api-inputs.md) for identifiers, counts, timestamps, and safe client-error responses. After applying the relevant rule, your application should share its client rather than recreate it per request, or validate supplied values before invoking a database write. For in-depth pool-size / timeout / retry tuning, see the `documentdb-connection` skill.

## Rules

- [driver-singleton-client](driver-singleton-client.md) — Reuse `MongoClient` as a process-wide singleton; never create a new client per request.
- [driver-validate-api-inputs](driver-validate-api-inputs.md) — Reject invalid identifiers, counts and dates before database I/O; default only omitted fields and preserve safe parser 4xx responses.

## Optional live verification

For separately authorized, relevant live checks on a confirmed target, follow
[permission-aware MCP verification](../mcp-setup/authoring-verification.md).
Author-only/offline work makes zero MCP calls; a denial is not permission to
switch tools or profiles.
