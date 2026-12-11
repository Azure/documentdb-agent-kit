# Generated application error logging

Run the Python and Node.js examples from `skills/security/security-redact-logs.md` with Python and Node.js on PATH. No database driver, database, network or credentials are needed:

```bash
python3 -m unittest discover -s testing/scenarios/application-error-logging/tests -v
```

Synthetic failures exercise the startup and write handlers. The test checks the two distinct log events, the startup exit code and the generic HTTP error response. An unsafe control verifies that the same capture sees the synthetic URI, token and personal-data markers when a document and chained traceback are logged. This covers the shown application code with standard Python logging, not an instrumented deployment or agent behavior.

The Node.js cases run the documented JavaScript in child processes. They check exact stdout, stderr and exit status on success, client-construction failure, rejected connection, failed cleanup, and rejected write. A test-only control confirms the capture can see the synthetic markers. These tests do not audit separately configured telemetry sinks.
