# Owned connection and required-index lifecycle contracts

Run `node --test testing/lifecycle/lifecycle.test.mjs` from the repository root.
The existing [README](README.md) documents all fixtures and evidence limits.
Tests extract and execute the three marked driver/indexing documentation snippets
with mocked APIs. Deferred operations check awaited connect, work and cleanup;
index creation gates listener startup, build failure fails closed, and shared
server clients remain open across requests. Bounded child processes verify exit,
with a deliberately leaked referenced timer as a negative control.

No dependency installation, network, Docker, credentials, database or model is
required. Mock duplicate-data failures do not prove managed unique enforcement;
mock close errors release their timer and do not prove cleanup after a real
failed close. Preserve the required-index example alongside owned-client cleanup.
