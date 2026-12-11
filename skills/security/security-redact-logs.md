# security-redact-logs

**Category:** Security · **Priority:** HIGH

## Why it matters

A connection error can contain a `mongodb://` or `mongodb+srv://` URI with a password; a nested cause can contain a bearer token. A failed write can include the rejected document, including names, email addresses or other personal data. This rule is for **logs emitted by the generated application**, not for redacting an agent transcript.

## Incorrect

```python
# Inside an exception handler: writes the document AND the chained traceback.
logger.exception("Database write failed: %r", document)
```

Masking URI and token patterns in `str(err)` still leaves arbitrary personal data. Do not pass the error object, name, code, message, stack or nested cause to the logger, even as structured metadata such as `logger.error({ err })` in Node.js. Do not attach request bodies, headers, queries or documents.

## Correct

Choose the event at the call site, for example `db.connect.failed` or `db.write.failed`. These are application-defined constants, not values copied from the exception or request. Operators can count failures by operation without collecting their contents.

```python
import logging

logger = logging.getLogger("app.database")


def connect_or_exit(open_and_ping):
    try:
        return open_and_ping()  # Open the client and verify connectivity at startup.
    except Exception:
        logger.error("db.connect.failed")
        raise SystemExit(1) from None


def save_document(collection, document):
    try:
        collection.insert_one(document)
    except Exception:
        logger.error("db.write.failed")
        return {"error": "internal server error"}, 500
    return {"status": "created"}, 201
```

### Node.js

For Node.js applications using Azure DocumentDB (with MongoDB compatibility), catch both client construction and asynchronous connection errors inside the startup boundary. A failed startup returns `null` and sets a nonzero exit code: the caller must **not start the HTTP listener or any workers**. After successful startup, the application owns the client until shutdown; do not close it per request.

```javascript
async function connectForStartup(createClient) {
  let client;
  try {
    client = createClient(); // e.g. () => new MongoClient(configuredUri)
    await client.connect();
    return client;
  } catch {
    console.error("db.connect.failed");
    process.exitCode = 1;
    if (client) {
      try { await client.close(); }
      catch { console.error("db.close.failed"); }
    }
    return null;
  }
}

async function saveDocument(collection, document) {
  try {
    await collection.insertOne(document);
    return { status: 201, body: { status: "created" } };
  } catch {
    console.error("db.write.failed");
    return { status: 500, body: { error: "internal server error" } };
  }
}
```

The returned `status` and `body` are what the HTTP adapter should send. Do not pass an error or the rejected document as an extra logger argument or to error middleware that logs it automatically.

The write handler assumes the caller has already authorized and validated the write. Keep automatic exception capture and request enrichment off this logging path. In the generated app, trigger both failures with synthetic data and inspect the **formatted output at each configured sink**, not just the call to `logger.error`. The HTTP error body should contain no debugging details either.

## References

- [OWASP Logging Cheat Sheet: Data to exclude](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#data-to-exclude)
- [OpenTelemetry exception attributes](https://opentelemetry.io/docs/specs/semconv/registry/attributes/exception/) — `exception.message` may contain sensitive information.
