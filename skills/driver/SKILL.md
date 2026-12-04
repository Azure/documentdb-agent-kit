---
name: documentdb-driver
description: MongoDB driver and SDK best practices for Azure DocumentDB (with MongoDB compatibility) — singleton `MongoClient`, connection reuse, connection pools, and restartable change-stream consumers (`watch()`, resume tokens, `resumeAfter`). Use when writing code that instantiates a MongoDB client, reviewing driver initialization, or diagnosing connection-related bugs. For full connection-pool tuning (serverless vs OLTP vs OLAP, timeouts, retries), see the `documentdb-connection` skill.
license: MIT
---

# Driver Best Practices — Azure DocumentDB (with MongoDB compatibility)

MongoDB driver usage patterns that apply across Node.js, Python, Java, Go, and .NET. For in-depth pool-size / timeout / retry tuning, see the `documentdb-connection` skill.

## Rules

- [driver-singleton-client](driver-singleton-client.md) — Reuse `MongoClient` as a process-wide singleton; never create a new client per request.
- [driver-change-stream-checkpoint](driver-change-stream-checkpoint.md) — When consuming a collection change stream, make the handler replay-safe, save the event token after durable success, and use it on restart.
