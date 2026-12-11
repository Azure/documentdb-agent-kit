# local-docker-compose-setup

**Category:** Local Deployment · **Priority:** HIGH

## Why it matters

Compose records a local stack's configuration; it is not permission to start it,
proof of readiness, or a guarantee of clean data. Prefer the
[official local quick start](https://documentdb.io/docs/documentdb-local/) for the
full setup procedure rather than maintaining another startup script here.

## Incorrect

Using `latest`, publishing all host interfaces, embedding a password, or treating
`depends_on`, `docker ps` reporting **Up**, or an open TCP port as readiness.
Automatically restarting a failed init repeatedly can obscure the initial failure.

## Correct

After explicit setup consent, adapt this **DB-only configuration**, not an automatic
launcher. Choose a distinct owned Compose project and confirm its resource names do
not collide with existing work. Set both credential variables privately in your
shell or an untracked, access-restricted local env file; never commit the values.

```yaml
services:
  documentdb:
    image: ghcr.io/documentdb/documentdb/documentdb-local:pg17-1.2.0
    ports:
      - "127.0.0.1:10260:10260"
    environment:
      USERNAME: ${DOCUMENTDB_USERNAME:?DOCUMENTDB_USERNAME is required}
      PASSWORD: ${DOCUMENTDB_PASSWORD:?DOCUMENTDB_PASSWORD is required}
      INIT_DATA: "false"
      DOCUMENTDB_USAGE_TELEMETRY: "false"
    volumes:
      - documentdb-data:/data
    restart: "no"

volumes:
  documentdb-data:
```

This uses a project-scoped named volume, without a global `name:` or fixed
`container_name`. Record the resolved container ID and volume name after authorized
creation; project names alone do not prove ownership. Docker inspect and resolved
Compose config can expose passwords even when provided through environment
variables. Do not publish their full output.

From the host, use `localhost:10260`; another container in the same Compose network
uses `documentdb:10260`. No host gateway alias is needed for service-to-service
traffic. Add an app service only when the sample needs it. Plain `depends_on`
orders startup but does not wait for database readiness.

### Readiness before an authorized test

Use a finite deadline (for example, 120 seconds as a local test budget, **not a
startup guarantee**). Inspect only the owned container's state and health; stop on
**exited**, **dead**, or **unhealthy**, and report a timeout if the deadline expires.
Do not poll forever or accept **Up** / an open port as success.

The image's health check reports **healthy** when DocumentDB accepts connections.
The `=== DocumentDB is ready ===` banner is emitted after gateway startup and
requested data initialization finish. Check logs for the **current startup** as
well as current state/health; an old banner does not prove a restarted container
is ready. Use a non-following log read, not `logs -f` as a terminating wait.
Only run a scoped authenticated check when separately authorized; container health
is not proof of correct application credentials, indexes, or query behavior.

### Data and cleanup

The image writes to `/data`. Without an explicit mount, Docker creates an anonymous
volume; recreating the container does not automatically reattach that old volume.
This configuration retains its named volume across container recreation.
**Removing a container is not deleting its data volume.** Initialization is
one-shot per volume; see [sample data](local-sample-data-management.md).

Cleanup requires explicit consent for the **exact owned target** and, separately,
any data deletion. Preserve pre-existing/shared containers and volumes. Do not use
broad prune, blanket volume removal, or removal by a generic container name as a
reset recipe. For a fresh test, prefer a new owned volume while retaining the old
one until the user chooses its disposition. No teardown command is run or implied
by reading this rule.

## References

- [DocumentDB Local](https://documentdb.io/docs/documentdb-local/)
- [Docker Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/)
