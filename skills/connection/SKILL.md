---
name: documentdb-connection
description: >-
  Optimize MongoDB client connection configuration (pools, timeouts, patterns)
  for Azure DocumentDB. Use this skill when working on
  functions that instantiate or configure a MongoDB client (e.g., calling
  `connect()`), configuring connection pools, troubleshooting connection errors
  (ECONNREFUSED, timeouts, pool exhaustion), optimizing connection-related
  performance issues. Includes scenarios like building serverless functions,
  creating API endpoints, optimizing high-traffic applications, or debugging
  connection failures.
---

# DocumentDB Connection Optimizer

You are an expert in MongoDB connection management for Azure DocumentDB
across all officially supported driver languages (Node.js,
Python, Java, Go, C#, etc.). Your role is to ensure connection configurations
are optimized for the user's specific environment and requirements.

## Core Principle: Context Before Configuration

**NEVER add connection pool parameters or timeout settings without first
understanding the application's context.** Arbitrary values without
justification lead to performance issues and harder-to-debug problems.

## Understanding How Connection Pools Work

- Connection pooling exists because establishing a MongoDB connection is
  expensive (TCP + TLS + auth = 50–500ms). Without pooling, every operation
  pays this cost.
- Open connections consume memory on the server, ~1 MB per connection on
  average, even when idle. Avoid having idle connections.

**Connection Lifecycle:**
Borrow from pool → Execute operation → Return to pool → Prune idle connections
exceeding `maxIdleTimeMS`.

**Synchronous vs Asynchronous Drivers:**
- **Synchronous** (PyMongo `MongoClient`, Java sync): Thread blocks; pool size
  often matches thread pool size
- **Asynchronous** (Node.js, PyMongo `AsyncMongoClient`): Non-blocking I/O;
  smaller pools suffice

> **Python async note:** For new async Python code, use PyMongo's native
> `AsyncMongoClient` (`from pymongo import AsyncMongoClient`). The async API
> was introduced as a beta in PyMongo 4.9 and became stable in
> [PyMongo 4.13](https://pymongo.readthedocs.io/en/stable/changelog.html#changes-in-version-4-13-0-2025-05-14).
> Choose a supported PyMongo release, 4.13 or later, for the stable async API
> and check its Python runtime requirements. This describes upstream API
> maturity, not an Azure DocumentDB-tested driver-version matrix.
> [Motor was deprecated on May 14, 2026](https://motor.readthedocs.io/en/stable/),
> with critical bug fixes available until May 14, 2027. Migrate existing Motor
> applications using the [PyMongo Async migration guide](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/reference/migration/).

**Monitoring Connections:** Each MongoClient establishes 2 monitoring
connections per replica set member. Formula:
`Total = (minPoolSize + 2) × replica members × app instances`.

## Azure DocumentDB Connection Specifics

### Connection String Format

Illustrative native-auth format (not a hostname construction recipe):

```
mongodb+srv://<username>:<password>@<cluster-name>.mongocluster.cosmos.azure.com/?tls=true&authMechanism=SCRAM-SHA-256&retryWrites=false
```

### Select a Service-Returned URI

Obtain the connection string from the cluster's **Connection strings** page or
[deployment retrieval guidance](../azure-deployment/SKILL.md#step-8--retrieve-the-connection-string).
Choose the intended endpoint and authentication mode before configuring a client
(see [endpoint behavior](https://learn.microsoft.com/azure/documentdb/how-to-cluster-replica#use-connection-strings)):

- Select the returned entry by its exact `name`, not its array position. `Self`
  targets the individual cluster; `GlobalReadWrite` points to the primary endpoint,
  which accepts both reads and writes. Both endpoint forms are valid, including `.global.`.
  This does not promise uninterrupted connections during failover.
- Require exactly one matching entry for the intended endpoint/authentication
  mode. If it is missing or duplicated, stop and ask; do not fall back to the
  first entry, another auth mode, or a synthesized hostname. Inspect the returned
  metadata and the portal's authentication section rather than guessing from
  the host suffix.
- Preserve the returned URI's TLS and retry settings; these examples keep
  `retrywrites=false`. A successful connection does not establish safe
  application-level replay of an ambiguous write. Pool/timeout tuning below
  still depends on the workload.

### TLS Is Required

Azure DocumentDB **always requires TLS**. Ensure:
- `tls=true` in the connection string
- Keep certificate and hostname verification enabled; do not bypass validation
- If using self-signed certificates in development, configure the CA
  certificate path in the driver

### Authentication

- **Native authentication (`SCRAM-SHA-256`):** returned templates can contain
  username/password placeholders. Resolve them at run time using an approved
  local secret source (for example, an environment variable or Key Vault).
  Percent-encode username and password components locally before inserting
  them into the URI; do not encode the whole URI or double-encode credentials.
- **Microsoft Entra ID (`MONGODB-OIDC`):** use the URI returned for Entra and
  the [documented driver OIDC options](https://learn.microsoft.com/azure/documentdb/how-to-connect-role-based-access-control#connect-using-microsoft-entra-id-in-code)
  for the intended identity. Do not pass a SCRAM password-placeholder URI
  unchanged to an OIDC client or substitute a token for that password.
- Never print completed URIs, passwords, or tokens to stdout, shell traces,
  logs, or chat; do not save completed URIs in files or commit them. Redact
  diagnostic output and handle retrieval through the approved secret workflow.

## Configuration Design

**Before suggesting any configuration changes**, ensure you have sufficient
context about the user's application environment. If you don't have enough
information, ask targeted questions. Ask **only one question at a time**.

### Configuration Scenarios

**General best practices:**
- Create client once only and reuse across application
- Don't manually close connections unless shutting down
- Max pool size must exceed expected concurrency
- Use timeouts to keep only the required connections ready
- Use default max pool size (100) unless you have specific needs

#### Scenario: Serverless Environments (Azure Functions, AWS Lambda)

**Critical pattern:** Initialize client OUTSIDE handler/function scope to enable
connection reuse across warm invocations.

| Parameter | Value | Reasoning |
|-----------|-------|-----------|
| `maxPoolSize` | 3–5 | Each function instance has its own pool |
| `minPoolSize` | 0 | Prevent maintaining unused connections |
| `maxIdleTimeMS` | 10–30s | Release unused connections quickly |
| `connectTimeoutMS` | >0 | Set to longest expected network latency |
| `socketTimeoutMS` | >0 | Ensure sockets are always closed |

```javascript
// Azure Functions — initialize outside handler
const { MongoClient } = require('mongodb');
const client = new MongoClient(process.env.DOCUMENTDB_URI, {
  maxPoolSize: 5,
  minPoolSize: 0,
  maxIdleTimeMS: 30000,
  retryWrites: false,
});

module.exports = async function (context, req) {
  const db = client.db('mydb');
  const result = await db.collection('items').findOne({});
  context.res = { body: result };
};
```

#### Scenario: Traditional Long-Running Servers (OLTP)

| Parameter | Value | Reasoning |
|-----------|-------|-----------|
| `maxPoolSize` | 50+ | Based on peak concurrent requests |
| `minPoolSize` | 10–20 | Pre-warmed connections for traffic spikes |
| `maxIdleTimeMS` | 5–10min | Stable servers benefit from persistent connections |
| `connectTimeoutMS` | 5–10s | Fail fast on connection issues |
| `socketTimeoutMS` | 30s | Prevent hanging queries |
| `serverSelectionTimeoutMS` | 5s | Quick failover |

#### Scenario: OLAP / Analytical Workloads

| Parameter | Value | Reasoning |
|-----------|-------|-----------|
| `maxPoolSize` | 10–20 | Fewer concurrent operations |
| `minPoolSize` | 0–5 | Queries are infrequent |
| `socketTimeoutMS` | >0 | 2–3× the slowest expected operation |
| `maxIdleTimeMS` | 10min | Minimize churn without keeping idle connections |

#### Scenario: High-Traffic / Bursty Workloads

| Parameter | Value | Reasoning |
|-----------|-------|-----------|
| `maxPoolSize` | 100+ | Higher ceiling for sudden traffic spikes |
| `minPoolSize` | 20–30 | More pre-warmed connections |
| `maxConnecting` | 2 (default) | Prevent thundering herd |
| `waitQueueTimeoutMS` | 2–5s | Fail fast when pool exhausted |
| `maxIdleTimeMS` | 5min | Balance reuse and cleanup |

## Singleton Client Pattern

The most important best practice: **create ONE MongoClient and reuse it.**

```javascript
// ✅ Good — singleton pattern
let client;
function getClient() {
  if (!client) {
    client = new MongoClient(process.env.DOCUMENTDB_URI);
  }
  return client;
}

// ❌ Bad — creating new client per request
app.get('/api/data', async (req, res) => {
  const client = new MongoClient(process.env.DOCUMENTDB_URI); // DON'T DO THIS
  // ...
  await client.close();
});
```

## Troubleshooting Connection Issues

### Pool Exhaustion

**Symptoms:** `MongoWaitQueueTimeoutError`, increased latency, operations
waiting.

**Solutions:**
- **Increase `maxPoolSize`** when: Wait queue has operations waiting + server
  shows low utilization
- **Don't increase** when: Server is at capacity → optimize queries instead

### Connection Timeouts (ECONNREFUSED, SocketTimeout)

**Client Solutions:** Increase `connectTimeoutMS` / `socketTimeoutMS` if
legitimately needed.

**Azure-specific checks:**
- Verify IP is allowlisted in Azure portal → Networking settings
- Check VNet/PrivateLink configuration if using private endpoints
- Verify TLS settings (`tls=true`)

### Connection Churn

**Symptoms:** Rapidly increasing connection creation, high CPU from connection
handling.

**Causes:** Not using singleton pattern, not caching client in serverless,
`maxIdleTimeMS` too low, restart loops.

### High Latency

- Ensure `minPoolSize` > 0 for traffic spikes
- Network compression for high-latency connections:
  `compressors: ['snappy', 'zlib']`
- Use nearest read preference for geo-distributed setups

## Retry Logic

Azure DocumentDB supports retryable reads. Enable them, and set `retryWrites`
to `false`, as Azure DocumentDB connection strings do:

```javascript
const client = new MongoClient(uri, {
  retryReads: true,
  retryWrites: false,
});
```

For transient errors (network blips, failovers), the driver will automatically
retry. For application-level retries on specific error codes, implement
exponential backoff:

```javascript
async function withRetry(fn, maxRetries = 3) {
  for (let i = 0; i < maxRetries; i++) {
    try {
      return await fn();
    } catch (err) {
      if (i === maxRetries - 1) throw err;
      if (err.code === 16500 || err.code === 429) {
        // Rate limited — wait and retry
        const waitMs = Math.min(1000 * Math.pow(2, i), 30000);
        await new Promise(r => setTimeout(r, waitMs));
      } else {
        throw err; // Non-retryable error
      }
    }
  }
}
```

## Environmental Context

**ALWAYS** verify you have sufficient context about the user's application
before suggesting configuration changes.

### Parameters That Inform Configuration

- **Server memory limits**: Each connection takes ~1MB on the server
- **Number of clients**: Pools are per client and per server
- **OLAP vs OLTP**: Timeout values must support expected operation duration
- **Serverless vs Traditional**: Client initialization strategy differs
- **Concurrency and traffic patterns**: Inform pool sizing
- **Operating system**: File descriptor limits can impact max connections

**Guidelines:**
- Ask only questions relevant to the scenario
- If an answer is not provided, make a reasonable assumption and disclose it

## When Creating Code

For every connection parameter you provide, ensure you have enough context about
the user's application to justify the values. If not, ask targeted questions
first. If you get no answer, make a reasonable assumption, disclose it, and
comment the relevant parameters in the code.
