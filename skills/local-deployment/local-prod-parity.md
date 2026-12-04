# local-prod-parity

**Category:** Local Deployment · **Priority:** MEDIUM

## Why it matters

Local DocumentDB Gateway testing is useful, but MongoDB wire-protocol compatibility
is not complete feature or operational parity with managed Azure DocumentDB (with MongoDB compatibility).
Changing only the URI and a TLS flag is not a universal migration procedure.
Authentication, supported operations, feature enablement, service configuration,
and workload behavior must be checked for the intended target and version.

## Incorrect

Assuming a passing local test proves managed behavior, applying all local init
scripts to production, or requiring a local container just to author offline code.
A mock can test application control flow but cannot certify database compatibility.

## Correct

- Share a connection abstraction, **not** an unconditional configuration. Keep
  local certificate exceptions out of managed settings; preserve service-returned
  options and authentication. See [local connection](local-connection-config.md)
  and the [connection skill](../connection/SKILL.md).
- Version index/schema definitions separately from local-only sample data. Review
  definitions against the target's supported features before applying them;
  source control is not authorization to create or drop indexes.
- Pin the local image for repeatable development. Record the tested target and
  image version alongside results. Local success remains local evidence.
- Use mocks for offline logic checks; when explicitly requested, use the Gateway
  for local integration tests with [readiness checks](local-docker-compose-setup.md).
  Do not substitute stock MongoDB or the Cosmos DB Emulator as parity evidence.
- Consult current [managed limitations](https://learn.microsoft.com/en-us/azure/documentdb/limitations)
  and [local release notes](https://documentdb.io/docs/getting-started/release-notes-1.2)
  instead of maintaining a permanent feature matrix from one image run. In
  particular, gateway availability alone does not establish managed search support.
- Managed-only verification is a separate, explicitly authorized activity against
  a confirmed target. If it was not run, report **not verified**, not implied parity.

Custom `INIT_DATA_PATH` scripts run once per data volume, not on every restart;
see [initialization defaults](local-sample-data-management.md). They are not a
managed migration framework. Follow the [indexing skill](../indexing/SKILL.md)
for index guidance rather than using an open port as index readiness.

## References

- [DocumentDB Local](https://documentdb.io/docs/documentdb-local/)
- [Azure DocumentDB (with MongoDB compatibility) documentation](https://learn.microsoft.com/en-us/azure/documentdb/)
- [Twelve-Factor App — Dev/prod parity](https://12factor.net/dev-prod-parity)
