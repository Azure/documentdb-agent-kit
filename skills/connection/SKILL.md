---
name: documentdb-connection
description: >-
  Tune MongoDB client connection pools, idle behavior, timeouts and retry
  policies for Azure DocumentDB (with MongoDB compatibility), using measured
  workload concurrency, latency and server utilization. Use for pool exhaustion,
  connection churn, serverless pool sizing, OLTP/OLAP connection tuning, and
  connection-performance regressions. Do not load merely because code
  instantiates MongoClient, calls connect(), or creates an API endpoint: use
  documentdb-driver for basic initialization and singleton reuse without tuning.
  Use documentdb-local-deployment for local Gateway/container connection setup,
  documentdb-security for authentication or network-policy provisioning,
  documentdb-azure-deployment for cluster provisioning, and documentdb-monitoring
  for alert/diagnostic setup.
---

# Azure DocumentDB Connection Optimizer

Use this skill when you maintain a MongoDB-compatible application on Azure
DocumentDB (with MongoDB compatibility) and need to tune connection pools, idle
behavior, timeouts, or retry policies. It is for developers investigating
connection exhaustion, churn, or connection-related latency—not a
cluster-provisioning tutorial.

At the end, you should have a workload-specific client configuration, a recorded
reason for each changed parameter, and a before-and-after verification plan.
The JavaScript examples illustrate Node.js patterns; for another driver language,
check that driver's option names and behavior before translating them.

Read the context principle first, then connection requirements and the scenario
matching your workload. Use troubleshooting to diagnose symptoms before changing
settings.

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
> PyMongo 4.13.
> Choose a supported PyMongo release, 4.13 or later, for the stable async API
> and check its Python runtime requirements. This describes upstream API
> maturity, not a tested driver-version matrix for Azure DocumentDB (with MongoDB compatibility).
> Motor was deprecated on May 14, 2026, with critical bug fixes available until May 14, 2027.
> Migrate existing Motor applications to PyMongo's native `AsyncMongoClient`.
> The [Azure DocumentDB Beanie quickstart](https://learn.microsoft.com/azure/documentdb/quickstart-python-beanie)
> demonstrates `AsyncMongoClient` use; it does not establish these upstream
> release or deprecation dates.

**Connection accounting (MongoDB Node.js driver):** Each `MongoClient` has a
pool per server in the discovered topology and opens up to two monitoring
connections per server. `minPoolSize` is a minimum, not the current or maximum
connection count. For homogeneous instances with one client each, estimate an
upper bound as app instances × (sum of `maxPoolSize` across pools that can serve
application operations + monitoring connections across discovered servers).
Account for additional clients separately. Measure actual pool usage; don't infer
Azure's topology from a community replica-set diagram.

For a three-node MongoDB replica set with `maxPoolSize=100` and primary-only
application reads, the upstream example has at most 106 sockets, versus 306 when
all three application pools grow. These are upstream topology illustrations,
not Azure DocumentDB connection quotas. Other languages require their own
driver-specific accounting. These upstream accounting details are not covered by
the Azure connection references below; verify them against the application's
resolved driver and observed connections before using the estimate.

## Azure DocumentDB Connection Specifics

### Connection String Format

This is an illustrative native-authentication **self endpoint**, not a
hostname-construction recipe. Use the full service-returned URI and preserve its
options. Choose the global read-write connection string for applications that
must follow the writable primary after promotion; choose the self connection
string to deliberately target one cluster, including a read replica. Record the
intended endpoint purpose in task configuration. In a single-cluster
configuration either endpoint can be used. See
[connection-string selection](https://learn.microsoft.com/en-us/azure/documentdb/how-to-connect-mongo-shell#get-cluster-credentials).
Percent-encode URI-reserved characters in username and password when assembling
credentials in memory; never encode the entire URI.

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

Source for required SRV/TLS and recommended connection options:
[Azure DocumentDB connection requirements](https://learn.microsoft.com/en-us/azure/documentdb/how-to-connect-role-based-access-control#get-cluster-credentials).
The OIDC examples on that page are a separate authentication path; this skill's
SCRAM example uses native authentication.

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

- Use an existing, authorized Azure CLI session with the `documentdb` extension
  already available. If either prerequisite is missing, stop and request an
  authorized CLI environment; don't initiate interactive sign-in or extension
  installation in an unattended task.
- Supply `SUBSCRIPTION_ID`, `RESOURCE_GROUP`, and `CLUSTER_NAME` through task
  configuration. Run the following as one Bash block; it reads existing
  resources only. Disable shell tracing and do not enable CLI debug logging.

```bash
set +x
set -euo pipefail
: "${SUBSCRIPTION_ID:?Set SUBSCRIPTION_ID}"
: "${RESOURCE_GROUP:?Set RESOURCE_GROUP}"
: "${CLUSTER_NAME:?Set CLUSTER_NAME}"
CLUSTER_JSON="$(az documentdb mongocluster show --subscription "$SUBSCRIPTION_ID" --resource-group "$RESOURCE_GROUP" --name "$CLUSTER_NAME" --output json)"
CONNECTION_STRINGS_JSON="$(az documentdb mongocluster list-connection-strings --subscription "$SUBSCRIPTION_ID" --resource-group "$RESOURCE_GROUP" --cluster-name "$CLUSTER_NAME" --output json)"
az documentdb mongocluster firewall-rule list --subscription "$SUBSCRIPTION_ID" --resource-group "$RESOURCE_GROUP" --cluster-name "$CLUSTER_NAME" --output table
```

- Require `Microsoft.DocumentDB/mongoClusters/read`,
  `Microsoft.DocumentDB/mongoClusters/listConnectionStrings/action`, and
  `Microsoft.DocumentDB/mongoClusters/firewallRules/read` on this cluster. On
  `403 Forbidden`, stop and request the missing action from the administrator;
  don't widen access. These management permissions do not grant database access.
- Inspect the cluster configuration held in `CLUSTER_JSON` without dumping
  connection strings into logs. Treat `CONNECTION_STRINGS_JSON` as sensitive;
  don't print it or enable shell tracing. Select the returned URI by its endpoint
  purpose, not array position. Supply the completed `DOCUMENTDB_URI` through the
  execution environment's secret settings; never request the password in chat
  or reset it as a connection test.
- Verify public firewall rules cover the application's actual egress IP. For
  private access, run diagnosis from the application's network; don't enable
  public access to bypass failures.
- See [Azure CLI connection-string retrieval](https://learn.microsoft.com/en-us/azure/documentdb/quickstart-cli#get-connection-strings),
  [firewall verification](https://learn.microsoft.com/en-us/azure/documentdb/how-to-configure-firewall#manage-firewall-rules-by-using-azure-cli),
  and [required management actions](https://learn.microsoft.com/en-us/azure/documentdb/how-to-connect-role-based-access-control#manage-azure-role-based-access-control).

## Configuration Design

**Before suggesting any configuration changes**, ensure you have sufficient
context about the user's application environment. If you don't have enough
information, ask targeted questions. Ask **only one question at a time**.

### Configuration Scenarios

> **Illustrative values, not presets:** The tables and sample below illustrate
> candidate settings; a scenario label alone does not justify applying them.
> First record the existing configuration, measured peak concurrent database
> operations per application instance, application instance count, operation
> durations, and server utilization. Choose and justify each changed parameter
> against those measurements; leave other settings unchanged. Compare behavior
> before and after tuning under representative load. If measurements are
> unavailable, collect them before applying these ranges.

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

Node.js idle-cleanup prerequisite: check the application's resolved `mongodb`
version with `npm ls mongodb`. The upstream driver fixed cleanup during
inactivity with `minPoolSize=0` in 6.18.0. Use a project-supported release that
includes this fix if inactive-period cleanup is required; don't silently upgrade
or downgrade an existing application. Record the exact resolved version and
lockfile, then verify idle cleanup on the target runtime.
This is an upstream driver requirement, not an Azure-certified version matrix.
The Azure connection references below do not document this version-specific
fix; validate the inactive-period behavior with the resolved driver.

```javascript
// Azure Functions — initialize outside handler
const { MongoClient } = require('mongodb');
const uri = process.env.DOCUMENTDB_URI;
if (!uri || /[<>]/.test(uri)) {
  throw new Error('Set DOCUMENTDB_URI through secret environment settings; resolve all URI placeholders. Do not print the URI.');
}
const dbName = process.env.DOCUMENTDB_DATABASE;
const collectionName = process.env.DOCUMENTDB_COLLECTION;
if (!dbName || !collectionName || /[<>]/.test(dbName + collectionName)) {
  throw new Error('Set DOCUMENTDB_DATABASE and DOCUMENTDB_COLLECTION to the intended existing read target.');
}
const client = new MongoClient(uri, {
  maxPoolSize: 5,
  minPoolSize: 0,
  maxIdleTimeMS: 30000,
  retryWrites: false,
});

module.exports = async function (context, req) {
  const db = client.db(dbName);
  const result = await db.collection(collectionName).findOne({});
  context.res = { body: result };
};
```

Returning `null` is a valid empty-collection read, not proof of the intended
namespace. Confirm the configured database and collection against task
configuration before treating the read as application verification.

**Workload terms:** OLTP (online transaction processing) means request-oriented
transactional work, typically many short operations. OLAP (online analytical
processing) means analysis-oriented work, often fewer, longer-running queries.
One application can contain both; classify the operations being tuned rather
than assuming the deployment has only one workload type.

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
const { MongoClient } = require('mongodb');
const uri = process.env.DOCUMENTDB_URI;
if (!uri || /[<>]/.test(uri)) {
  throw new Error('Set DOCUMENTDB_URI through secret environment settings; resolve all URI placeholders. Do not print the URI.');
}

// ✅ Good — singleton pattern
let client;
function getClient() {
  if (!client) {
    client = new MongoClient(uri);
  }
  return client;
}

// ❌ Bad — creating new client per request (app is the existing HTTP app)
app.get('/api/data', async (req, res) => {
  const client = new MongoClient(uri); // DON'T DO THIS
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
- Verify the application's egress IP against the CLI firewall-rule listing
  above; for private access, verify DNS and routing from the application host.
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
- For regional read locality, explicitly configure a separate client with the
  selected read-replica cluster's service-returned self URI. Keep write traffic
  on the global read-write endpoint. Replica data is asynchronously replicated
  and can be stale; don't send read-after-write-sensitive operations to that
  client without an application consistency strategy. Verify the replica's
  network access independently. Do not assume `nearest` read preference
  discovers separate Azure clusters. See
  [cross-region read and connection behavior](https://learn.microsoft.com/en-us/azure/reliability/reliability-documentdb#behavior-when-all-regions-are-healthy).

## Retry Logic

Azure DocumentDB supports retryable reads. Enable them, and set `retryWrites`
to `false`, as Azure DocumentDB connection strings do:

```javascript
const { MongoClient } = require('mongodb');
const uri = process.env.DOCUMENTDB_URI;
if (!uri || /[<>]/.test(uri)) {
  throw new Error('Set DOCUMENTDB_URI through secret environment settings; resolve all URI placeholders. Do not print the URI.');
}
const client = new MongoClient(uri, {
  retryReads: true,
  retryWrites: false,
});
```

Sources:
[Azure DocumentDB native connection URI](https://learn.microsoft.com/en-us/azure/documentdb/how-to-connect-mongo-shell#connect-with-interactive-password-authentication)
for SCRAM and `retryWrites=false`, and
[retryWrites versus read retries](https://learn.microsoft.com/en-us/azure/documentdb/tutorial-nodejs-mongoose#why-keep-retrywritesfalse)
for the distinction between driver-managed retries and application replay.
Driver-specific eligible-read behavior still needs its own driver reference and
target verification.

Driver-managed retryable reads apply only to eligible operations and errors;
they are not a guarantee that every failed command is retried. Do not import
Azure Cosmos DB RU throttling codes (such as 16500 or HTTP 429) into an Azure
DocumentDB MongoDB-driver retry classifier without captured, redacted evidence
from the target service. Diagnose the returned driver error against
[Azure DocumentDB troubleshooting and error codes](https://learn.microsoft.com/en-us/azure/documentdb/troubleshoot-common-issues#error-codes).
For application-level retries, first establish whether the operation is a read
or has a persisted deduplication/idempotency mechanism. A timed-out write can
already have committed: don't blindly replay increments, inserts, or other
non-idempotent work. Use a bounded attempt count and exponential backoff only
after identifying a retryable failure and proving replay safety. See
[transient fault guidance](https://learn.microsoft.com/en-us/azure/reliability/reliability-documentdb#resilience-to-transient-faults)
and [write replay risks](https://learn.microsoft.com/en-us/azure/documentdb/tutorial-nodejs-mongoose#why-keep-retrywritesfalse).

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
- If workload measurements are unavailable, collect them before changing pool
  or timeout settings; do not substitute assumptions for tuning evidence.

## Verify before and after tuning

From the application's project directory, run `node --version` and
`npm ls mongodb --depth=0`. Expect a Node version and an installed `mongodb`
version; if the application uses a wrapper, inspect its resolved driver with
`npm ls mongodb` instead. Retain the existing lockfile and runtime constraints.
Don't silently install or upgrade dependencies. Set `DOCUMENTDB_URI` through
secret environment settings. Save the following credential-free code as
`verify-connection.cjs` and run `node verify-connection.cjs` from that directory:

```javascript
const { MongoClient } = require('mongodb');
async function main() {
  const uri = process.env.DOCUMENTDB_URI;
  if (!uri || /[<>]/.test(uri)) {
    throw new Error('Set DOCUMENTDB_URI through secret environment settings; resolve all URI placeholders. Do not print the URI.');
  }
  const client = new MongoClient(uri, {
    retryWrites: false,
    serverSelectionTimeoutMS: 30000,
  });
  try {
    await client.connect();
    const result = await client.db('admin').command({ connectionStatus: 1 });
    if (result.ok !== 1) throw new Error('connectionStatus did not return ok: 1');
  } finally {
    await client.close();
  }
  console.log('DOCUMENTDB_CONNECTION_OK');
}
main().catch(() => {
  console.error('DOCUMENTDB_CONNECTION_FAILED: check DOCUMENTDB_URI setup, DNS, TCP, TLS, authentication and permissions without logging credentials');
  process.exitCode = 1;
});
```

Expect `DOCUMENTDB_CONNECTION_OK` and exit code 0; otherwise stop. In Bash read
`echo $?` immediately after the command; in PowerShell read `$LASTEXITCODE`.
Then verify a read against the explicitly configured application database and
collection. Repeat the same representative workload before and after tuning and
compare checkout latency, errors and server utilization; constructing
`MongoClient` alone does not prove connectivity. See
[connectionStatus verification](https://learn.microsoft.com/en-us/azure/documentdb/how-to-connect-mongo-shell#perform-test-queries).

## When Creating Code

For every connection parameter you provide, ensure you have enough context about
the user's application to justify the values. If not, collect the missing
workload measurements first; do not apply illustrative ranges based only on
assumptions. Record the justification and comment the relevant parameters in
the code.
