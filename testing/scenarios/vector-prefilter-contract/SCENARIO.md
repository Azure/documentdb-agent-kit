# Vector prefilter snippet contract (offline)

Fixed contract: do not weaken assertions to make a failing rule edit pass.

This scenario extracts the two JavaScript fences under `## Correct` in
`skills/vector-search/vector-knn-query.md` and executes them, unchanged except
for an async wrapper and returning `hits`, in a Node.js VM with mock `db` and
`embed` boundaries. No copy of the documented implementation is maintained in
the test. Python orchestrates Node.js using only the standard library and
pytest. There is no MongoDB/embedding SDK dependency.

## Run

With Node.js on PATH and the repository's `testing/requirements.txt` already
installed in your Python environment, from the repository root:

```bash
python -m pytest testing/scenarios/vector-prefilter-contract -v
```

If using an existing pytest environment without `pytest-timeout`, add
`-o addopts=` to override the repository's `--timeout=600` default. Each Node
subprocess still has its own 10-second timeout. No package install is needed
when pytest and PyYAML are already available.

The local `conftest.py` overrides `require_container`, including inherited
autouse versions. The harness does not connect to a database, run Docker,
make network/model calls, or pass credentials to its Node subprocess. No
service, deployment, or index is actually created.

## Contract

- Authorized setup targets `products` and creates separate `{ inStock: 1 }`
  and `{ price: 1 }` standard indexes; it does not embed or query.
- Query execution calls `embed(userQuery)`, uses the MongoDB driver's
  `db.collection("products")`, forwards the exact vector object, preserves
  `path`, `k`, `lSearch`, both prefilter predicates and the score projection,
  then awaits the cursor's `toArray()` result. No index creation occurs in
  the application-query snippet.
- Two different valid configured dimensions pass. Wrong-length arrays,
  strings, NaN, both infinities, nonnumbers, sparse arrays, nonarrays,
  provider-response envelopes and typed arrays are rejected before reaching
  `db`. This is the example's JavaScript input contract, not a claim about
  the service's acceptance of every BSON type.
- Invalid dimension configuration fails before embedding generation.
- Embedding, index setup, aggregate and cursor failures propagate as the
  original error without fallback success or further boundary calls.
- Negative controls mutate only in-memory snippet strings: missing/wrong
  indexes and query payload regressions must fail the same contract; removing
  dimension or finite-number guards demonstrably lets bad inputs reach the
  mock database. The source rule is not modified by these controls.

## Limits

These tests prove example syntax, local input validation and boundary payloads,
not service execution, index readiness, filtering results, performance, recall,
embedding-model identity/semantics, installed-client behavior or managed
retrieval. Matching dimensions alone does not establish model compatibility.
The existing static CI job uses an explicit scenario list that does not include
this scenario; it is discoverable by the full pytest suite, provided Node.js is
available. CI workflow changes are outside this focused rule/test change.
