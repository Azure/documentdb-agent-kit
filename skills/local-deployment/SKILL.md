---
name: documentdb-local-deployment
description: Best practices for local DocumentDB development — choosing the Gateway image, Compose, explicit setup intent, readiness, local TLS and credentials, opt-in sample data (INIT_DATA / INIT_DATA_PATH), volume lifecycle, and target-specific compatibility with Azure DocumentDB (with MongoDB compatibility). Use when planning a local environment, authoring samples or integration tests, or diagnosing local connections; offline authoring does not require a running container.
license: MIT
---

# Local Deployment & Developer Workflow — Azure DocumentDB

Image choices:

- **Gateway** (`ghcr.io/documentdb/documentdb/documentdb-local:pg17-1.2.0`) — MongoDB wire protocol on container port **10260**. Use this for local DocumentDB app development, not the **Cosmos DB Emulator** or stock **MongoDB** as a substitute.
- **PostgreSQL** — the Gateway image also runs PostgreSQL on **9712**. Direct SQL inspection requires additional configuration; expose it only when needed (see the official local guide).

## Before setup

For offline authoring, continue without Docker or a database. Docker being installed
is not permission to start a container. Run setup, probes, seed scripts, or cleanup
only after an explicit user request or choice covering that action and target.
Confirm the owned project/container and data volume before changing anything.

Use the [official local quick start](https://documentdb.io/docs/documentdb-local/)
for installation and startup, with the safeguards in the rules below. Choose
credentials, bind to loopback, and wait for readiness before an authorized test.
A host mapping such as `127.0.0.1:27017:10260` still targets the Gateway;
**ports do not identify products**. Local success does not certify managed Azure
DocumentDB feature availability or production compatibility.

## Rules

- [local-choose-deployment-method](local-choose-deployment-method.md) — Choose the interface and target before setup; prefer the official quick start.
- [local-docker-compose-setup](local-docker-compose-setup.md) — Pinned image, guarded credentials, loopback binding, readiness and owned-resource lifecycle.
- [local-connection-config](local-connection-config.md) — TLS modes, prompted credentials, and local-only self-signed certificate handling.
- [local-env-driven-config](local-env-driven-config.md) — Environment-driven configuration; never enable certificate bypass for a managed target.
- [local-sample-data-management](local-sample-data-management.md) — Opt-in StoreData, custom initialization and one-shot per-volume markers.
- [local-ports-and-bindings](local-ports-and-bindings.md) — Publish only needed ports on loopback.
- [local-prod-parity](local-prod-parity.md) — Versioned definitions and target-specific verification, not universal local/managed parity.
