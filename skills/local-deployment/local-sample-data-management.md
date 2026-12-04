# local-sample-data-management

**Category:** Local Deployment · **Priority:** MEDIUM

## Why it matters

The published local image's built-in dataset is **StoreData**, and loading it is
**opt-in**. It does not create a default `sampledb` on every startup. Custom scripts
and built-in data have separate initialization markers in the data volume.

## Environment contract

The [official local guide](https://documentdb.io/docs/documentdb-local/) documents:

| Variable | Default / behavior |
|---|---|
| `INIT_DATA` | `false`; `true` loads built-in StoreData once per data volume |
| `INIT_DATA_PATH` | `/init_doc_db.d`; `.js` files run alphabetically through `mongosh`, once per data volume |
| `SKIP_INIT_DATA` | Legacy alias; `true` disables built-in data. With `INIT_DATA` unset, `SKIP_INIT_DATA=false` **enables** built-in data |

Prefer explicit `INIT_DATA` over mixing legacy switches. The no-value
`--skip-init-data` flag disables built-in loading; it is not equivalent to the
environment assignment `SKIP_INIT_DATA=false`. Neither form disables custom
`INIT_DATA_PATH` scripts. If both custom scripts and built-in data are requested,
custom scripts run first, then StoreData.

## Incorrect

Assuming sample data is on by default, assuming `INIT_DATA=false` disables a mounted
script, or expecting scripts to rerun after editing them and restarting a container.
Do not treat deleting a container as deleting its data or resetting init markers.

## Correct

Use [the Compose example](local-docker-compose-setup.md) with `INIT_DATA: "false"`
unless the user explicitly chooses built-in demo data. For a StoreData demo, change
that setting to `"true"` on a confirmed owned local target; this is a data mutation,
not a harmless connectivity check. Do not seed shared or managed targets implicitly.

For custom initialization, review the actual `.js` scripts and mount their directory
read-only at the selected `INIT_DATA_PATH`. Keep scripts versioned, use numeric
prefixes for order, and distinguish schema changes from local-only fixtures.
No executable seed implementation is provided here.

- Both initialization paths can run on an existing volume that lacks the relevant
  marker; existing data alone does not mean initialization will be skipped.
- The custom-script marker records the **attempt**. A syntax/runtime failure stops
  the container, and restart does not automatically retry the scripts. Diagnose
  the failure, fix the scripts, and use a new owned volume for a fresh attempt;
  do not silently erase an existing volume or its markers.
- Design intentional manual reruns to be repeat-safe. For a unique `email` index,
  retain an email on each fixture and use that stable key for an upsert. Missing
  email values or conflicting unique keys must not be suppressed as successful
  seeding. Stable keys alone do not establish concurrent or exactly-once safety.
- Verify only the owned fixture records and their expected contents, not the count
  of an entire pre-existing collection. This is design guidance, not runtime proof.
- The `/data` volume holds the database and markers. Container removal does not
  delete the volume. Cleanup needs separate explicit consent for the exact owned
  resources; preserve shared/pre-existing data. See [lifecycle](local-docker-compose-setup.md).

## References

- [DocumentDB Local: built-in data and initialization](https://documentdb.io/docs/documentdb-local/)
- [Versioned sample-data guide](https://github.com/documentdb/documentdb/tree/v1.2-0/documentdb-local/sample-data)
