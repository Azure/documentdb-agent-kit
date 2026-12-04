# local-connection-config

**Category:** Local Deployment · **Priority:** HIGH

## Why it matters

The local Gateway provides a self-signed TLS certificate and SCRAM-SHA-256
authentication. Its default `allowTLS` mode accepts both plain and TLS connections;
`requireTLS` rejects plain connections. Recommend TLS even though `allowTLS` does
not require it. Certificate verification and transport encryption are separate.

Use the chosen host mapping (normally `localhost:10260`), not a port-based product
or trust guess. Confirm the intended local container and authorization before
connecting. A localhost endpoint could be a tunnel to a managed service.

## Incorrect

Claiming every non-TLS connection fails in `allowTLS` mode, hardcoding passwords,
or putting `tlsAllowInvalidCertificates=true` in shared library defaults. A global
TLS-relaxation environment flag alone is not enough to identify a safe target.

## Correct

For an **explicitly selected local Gateway with its self-signed certificate**, use
TLS and a narrowly scoped certificate exception at the connection point. Never
use certificate bypass for a managed Azure target. With a trusted local certificate,
keep verification enabled instead. Keep managed service-returned connection
settings and authentication separate; see the [connection skill](../connection/SKILL.md).

After confirming the local target, this `mongosh` example prompts for the password
(`-p` with no value), rather than putting it in shell history or command arguments:

```bash
mongosh localhost:10260 \
  -u "${DOCUMENTDB_USERNAME:?Set DOCUMENTDB_USERNAME first}" \
  -p \
  --authenticationMechanism SCRAM-SHA-256 \
  --tls --tlsAllowInvalidCertificates
```

The username/password must match the user initialized on the data volume. Changing
container environment values does not rotate the existing volume's password.
Do not print credentials or connection strings containing them. Docker environment
variables are not a secret store: `docker inspect` can expose them.

When constructing a URI, percent-encode the username and password **individually**
(including reserved characters such as `@`, `:`, `/`, `?`, `#`, and `%`); do not
interpolate a raw password or encode the entire URI. Alternatively, pass credentials
through the driver's authentication options, separate from the URI. This avoids
URI parsing ambiguity; it does not conceal secrets from process memory or logs.

## References

- [DocumentDB Local: TLS modes and connection examples](https://documentdb.io/docs/documentdb-local/)
- [Connect to local DocumentDB with `mongosh`](https://documentdb.io/docs/getting-started/mongo-shell-quickstart/)
