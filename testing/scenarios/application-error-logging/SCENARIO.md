# Generated application error logging

Run the Python examples from `skills/security/security-redact-logs.md` without a driver, database, network or credentials:

```bash
python3 -m unittest discover -s testing/scenarios/application-error-logging/tests -v
```

Synthetic failures exercise the startup and write handlers. The test checks the two distinct log events, the startup exit code and the generic HTTP error response. An unsafe control verifies that the same capture sees the synthetic URI, token and personal-data markers when a document and chained traceback are logged. This covers the shown application code with standard Python logging, not an instrumented deployment or agent behavior.
