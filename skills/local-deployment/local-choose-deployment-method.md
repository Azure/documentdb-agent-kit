# local-choose-deployment-method

**Category:** Local Deployment · **Priority:** HIGH

## Why it matters

Choose the intended product and interface, not just a familiar port. The local
DocumentDB **Gateway** offers the MongoDB wire protocol on container port **10260**
and PostgreSQL on **9712**. It is neither the **Cosmos DB Emulator** nor stock
**MongoDB**. Those are different targets, not drop-in evidence of DocumentDB
behavior. A host port mapping of `127.0.0.1:27017:10260` is valid for the Gateway;
ports do not identify products or feature support.

| Need | Recommended option |
|---|---|
| Offline sample authoring or setup plan | Text guidance; no container required |
| Authorized local app test with drivers / mongosh | Prebuilt Gateway image |
| Authorized app + DB local stack | Compose on top of the Gateway image |
| Direct SQL inspection | Gateway's PostgreSQL endpoint; follow the guide's external-connection configuration and publish only to loopback |
| Modify engine / gateway code | Source build using the repository's developer instructions |

## Incorrect

Starting Docker because it is on PATH, substituting a MongoDB image or Cosmos DB
Emulator, or building the engine from source merely to author a sample. A database
URI in the environment is not permission to connect.

## Correct

After the user explicitly chooses local setup, follow the
[official local quick start](https://documentdb.io/docs/documentdb-local/).
The published example uses
`ghcr.io/documentdb/documentdb/documentdb-local:pg17-1.2.0`; a versioned tag avoids
silently following `latest`, but is not a verified immutable digest.

- Choose non-empty username/password values; do not hardcode or print passwords.
  Environment variables avoid embedding a secret in example text, but **docker
  inspect can expose credentials**. Do not paste full inspect/config output into logs.
- Publish `127.0.0.1:10260:10260` (or an explicitly chosen host port). Do not expose
  PostgreSQL unless required; publishing its port alone does not enable access.
- Use a distinct owned project/container and record its actual ID and volume.
  Do not replace a pre-existing container merely because its name is familiar.
- Follow [readiness and lifecycle guidance](local-docker-compose-setup.md), not
  just `docker ps` or an open TCP port. Apply a finite startup deadline rather
  than copying an unbounded polling loop.
- The image enables usage telemetry by default; see the public guide for the
  data reported and opt-out setting `DOCUMENTDB_USAGE_TELEMETRY=false`.

This guidance does not start anything automatically. Offline authoring remains
possible without Docker, credentials, or MCP setup.

## References

- [DocumentDB Local](https://documentdb.io/docs/documentdb-local/)
- [DocumentDB source](https://github.com/documentdb/documentdb)
