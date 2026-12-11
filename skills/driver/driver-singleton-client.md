# driver-singleton-client

**Category:** Driver Best Practices · **Priority:** HIGH

## Why it matters

`MongoClient` is thread-safe and owns the connection pool, SDAM topology monitor, and TLS handshakes. Creating a new client per request floods the cluster with handshakes, exhausts ephemeral ports, and increases tail latency. Use **one client per process**, shared across the app.

## Incorrect

```javascript
// Express handler — new client every request
app.get("/users/:id", async (req, res) => {
  const client = new MongoClient(uri); // 🔥
  await client.connect();
  const user = await client.db().collection("users").findOne({ _id: req.params.id });
  await client.close();
  res.json(user);
});
```

## Correct

This is an integration fragment for an existing Express 5 application: `app` is that application's Express instance. Import `MongoClient` from the application's `mongodb` dependency. Supply `DOCUMENTDB_URI` through the tool's secret environment and `DOCUMENTDB_DATABASE` as the intended database name. Do not paste or print credentials. If either variable is missing, stop and ask the user to configure it. Use an existing reachable Azure DocumentDB cluster and a database identity with read permission on the target collection; this fragment provisions nothing.

```javascript
const { MongoClient } = require("mongodb");
const uri = process.env.DOCUMENTDB_URI;
const dbName = process.env.DOCUMENTDB_DATABASE;
if (!uri || /[<>]/.test(uri) || !dbName || /[<>]/.test(dbName)) {
  throw new Error("Set DOCUMENTDB_URI and DOCUMENTDB_DATABASE without placeholders.");
}

// One client for this application's process. Register routes only after readiness.
const client = new MongoClient(uri, { retryWrites: false });
async function initializeDatabaseRoutes() {
  try {
    await client.connect();
    const result = await client.db(dbName).command({ ping: 1 });
    if (result.ok !== 1) throw new Error("Database ping did not succeed.");
    app.get("/users/:id", async (req, res) => {
      const user = await client.db(dbName).collection("users")
        .findOne({ _id: req.params.id });
      res.json(user);
    });
    console.log("DOCUMENTDB_READY");
  } catch (error) {
    console.error("DOCUMENTDB_STARTUP_FAILED", error.name);
    process.exitCode = 1;
    try {
      await client.close();
    } catch (closeError) {
      console.error("DOCUMENTDB_CLOSE_FAILED", closeError.name);
    }
    throw new Error("Database initialization failed; HTTP server was not started.");
  }
}
```

Pool sizing is deliberately omitted here. Preserve an existing workload-justified configuration; use the `documentdb-connection` skill to select pool sizes and timeouts rather than treating a singleton example's number as a service requirement.

The application's startup function must `await initializeDatabaseRoutes()` inside a try/catch before calling `app.listen()`. On failure, keep exit code 1 and do not start the HTTP server. `DOCUMENTDB_READY` means the selected database answered a ping; it does not prove collection read permission. Verify the users route against a known string identifier in the selected database and compare its returned document. Keep the client open across requests; close it only after stopping HTTP acceptance and draining requests during application shutdown.

This example assumes application-defined string `_id` values. If the existing collection uses ObjectId keys, validate and convert identifiers to that BSON type before querying; do not change the stored key type merely to fit this snippet.

Serverless (Azure Functions, Lambda): cache the client on the global/module scope so it survives warm invocations; create it lazily on first use.

One-off seed/import scripts have a different lifetime: close their owned client
in an awaited `finally`, including on failure. See
[driver-connection-lifecycle](driver-connection-lifecycle.md); do not apply that
cleanup per request to the shared client above.

## References

- [Reuse client instances in Azure Functions](https://learn.microsoft.com/azure/azure-functions/manage-connections#reuse-client-instances)
- [Azure DocumentDB retry configuration and safe application retries](https://learn.microsoft.com/azure/documentdb/tutorial-nodejs-mongoose#why-keep-retrywritesfalse) — explains the sample's `retryWrites: false`; it disables automatic retries of eligible writes, not pooling or all read retries. Application retries of operations with unknown outcomes require replay-safe design.
