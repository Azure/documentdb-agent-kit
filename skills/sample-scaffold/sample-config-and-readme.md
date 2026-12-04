# Sample configuration and README

## Why it matters

A sample is reproducible only when its configuration example, code, and README
agree. A plausible connection fallback can contact the wrong target; an unused
AI key or undocumented container key can send readers debugging the wrong layer.
Keep this a small sample-local contract, not a new application framework.

## Configuration inventory

- Every application-owned key read by code belongs in `.env.example` and the
  README, with a known consumer and required/optional/conditional status. Include
  keys read through defaults, bracket access, helpers, and feature branches.
- Every active example key needs an identified consumer. Container keys (for
  example, a Compose password) and MCP-client keys consumed elsewhere are not
  unused app keys: document their owning file/process separately. Do not copy
  them into the app environment unless the app actually consumes them.
- For optional keys, document the default and unset/blank behavior. For conditional
  keys, document the enabling condition and fail if required by that condition.
  Do not add unused model, provider, or MCP variables to a non-AI sample.
- Inspect the actual code and configuration wiring. A regex search is a review
  aid, not a complete language-aware environment-key linter.
- Preserve existing sample names such as `MONGODB_URI`. The two names below are
  **sample-local choices, not a kit-wide standard**.

### Minimal `.env.example`

Both values are required and intentionally blank. Commit `.env.example`, ignore
`.env`, and never commit credentials or log resolved secret values.

```dotenv
# Required: paste the URI issued for the selected target; no fallback endpoint.
DOCUMENTDB_URI=
# Required: database owned by this sample/run; sample-local key, not a global standard.
DATABASE_NAME=
```

The matching README configuration table is:

| Key | Status | Consumer | Meaning |
|---|---|---|---|
| `DOCUMENTDB_URI` | Required, no default | Python startup → `MongoClient(uri)` | URI issued for the explicitly selected target |
| `DATABASE_NAME` | Required, no default | Python startup → `client[database_name]` | This sample/run's database name; selection alone does not prove ownership |

### Explicit loading and early failure

**Incorrect:** `MongoClient(os.getenv("DOCUMENTDB_URI", "mongodb://localhost"))`
constructs a client without checking required configuration. Checking only
`if not uri` also accepts whitespace-only values. A `.env` filename does not load
itself, and checking after client construction can be too late for network work.

This **initialization excerpt**, not a complete runnable app, uses Python with
`python-dotenv` and PyMongo. If this wiring is chosen, declare those dependencies
in the sample's manifest/lockfile and document running from the sample directory.
`load_dotenv(".env", override=False)` explicitly loads that file without replacing
already exported values; missing/blank values are then rejected. Other runtimes
may use their own explicitly documented loader or exported environment instead.

```python
import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(".env", override=False)
uri = os.environ.get("DOCUMENTDB_URI")
database_name = os.environ.get("DATABASE_NAME")
if not uri or not uri.strip():
    raise ValueError("DOCUMENTDB_URI is required and must not be blank")
if not database_name or not database_name.strip():
    raise ValueError("DATABASE_NAME is required and must not be blank")

client = MongoClient(uri)
db = client[database_name]
```

Both checks precede the client factory and any network activity. Preserve valid
values unchanged; do not rewrite hosts, credentials, URI options, or TLS settings.
Use the service-issued URI for managed Azure, not a guessed hostname suffix.
Keep secure TLS validation; do not add an implicit certificate bypass. See
[connection guidance](../connection/SKILL.md). Retry behavior depends on the target
and operation: this example makes no universal retry/deduplication guarantee.

Integrate initialization with the sample's existing
[singleton/reuse pattern](../driver/driver-singleton-client.md) and its owned-client
shutdown path; this excerpt intentionally does not implement seed, indexes, or
lifecycle management. It opens no public listener, chooses no cloud resources,
and performs no seed or verification operation.

## README checklist

Use these headings in the generated sample README, filled with actual commands
and facts rather than generic claims:

- **Target:** managed Azure DocumentDB (with MongoDB compatibility) versus local/self-hosted DocumentDB;
  selected database/collection and ownership boundaries. Do not assume parity.
- **Prerequisites:** runtime and dependency requirements, existing target access,
  and only the permissions needed by the documented steps. Link the relevant
  [local deployment](../local-deployment/SKILL.md) or
  [Azure deployment](../azure-deployment/SKILL.md) guidance without automatically
  provisioning anything.
- **Setup and configuration:** install from the existing manifest/lockfile, copy
  `.env.example` to ignored `.env`, fill required values, and describe exact loader
  wiring/working directory and precedence. Include every key and consumer above;
  describe separate container/MCP configuration only when applicable.
- **Run:** exact command from the stated directory and expected non-secret
  output. No implicit public listeners or assumed open firewall access.
- **Explicit seed:** separate opt-in command, input source, expected owned records,
  and repeat-run behavior. Normal startup must not silently seed or wipe data.
  Build on [sample data management](../local-deployment/local-sample-data-management.md);
  specify input checks and required-index readiness without inventing new helpers.
- **Observed verification:** exact command, date, target, and actual result, or
  **not run** with reason. Distinguish static checks, mocked startup tests, live
  reads, index definitions, index readiness, and actual query behavior. Do not
  print credentials, connection strings, or private data as evidence.
- **Owned cleanup:** identify exact sample/run-owned resource names or record IDs
  and confirm explicit cleanup intent before mutation. Merely choosing a database
  or tagging a record `seeded: true` does not prove exclusive ownership. No generic
  `dropDatabase`, `deleteMany({seeded:true})`, or `--force` wipe recipe. If ownership
  is uncertain or shared, stop and ask; do not delete other users' data/resources.
- **Tested versions and choices:** date, runtime/driver versions actually tested,
  lockfile, target version if observed, reasons for dependencies and substitutions,
  and remaining untested combinations. Preserve existing choices; do not prescribe
  broad upgrades or native-build workarounds without a scoped observed failure.

## Optional AI section — only when the task needs it

Require explicitly chosen provider/model or deployment, API version when applicable,
and embedding dimensions through documented environment keys in `.env.example`
and the README. These keys become required when that AI path is enabled. Supply no
implicit provider/model/API-version defaults. Keep live provider calls out of ordinary tests.
A deterministic embedding stub is **nonsemantic**: useful for plumbing tests, not
proof of retrieval quality or compatibility with a real model.

Validate configured dimensions before DB/provider mutations; check every produced
embedding's finite numeric values and exact length before the first write. A
mismatch must fail before DB/provider mutations, not silently pad/truncate vectors
or recreate an index. A required provider read to obtain an embedding is not a
mutation, but still needs authorization. No executable embedding helper is supplied
here; use [vector-search guidance](../vector-search/SKILL.md) for that separate task.
