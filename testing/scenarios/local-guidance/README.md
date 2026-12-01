# Local guidance — offline documentation contracts

From the repository root (using the existing `testing/requirements.txt` environment):

```bash
python -B -m pytest -o addopts= testing/scenarios/local-guidance/tests -q
```

Or run directly with Python and PyYAML:

```bash
python -B testing/scenarios/local-guidance/tests/test_local_guidance.py
```

These tests parse the actual Compose YAML and mongosh argument example, check
narrow safety clauses and local links, and reject mutations removing credential
guards, loopback binding, version pinning, opt-in data, TLS, and target boundaries.
Prose checks are **static documentation contracts**, not executable enforcement or
proof of agent behavior. Shell parsing is not shell/client execution. No seed
implementation is included or simulated. YAML parsing is not `docker compose`
validation, and no startup/readiness runtime is exercised.

No Git history, Docker, database, cloud, model, or network access is required.
The tests work in source exports without `.git`, allow evolving metadata, and do
not freeze unrelated files. Exact base/head and full metadata hashes belong in
external review evidence, not permanent tests. The CI scenario job runs pytest from
`testing/`; its default collection discovers this directory. You can check that
without running any scenario using `cd testing && python -m pytest --collect-only`.
No CI workflow or image change is included.

For a network-denied macOS run, wrap Python in
`sandbox-exec -p '(version 1)(allow default)(deny network*)'` with an empty
environment and task-owned HOME/TMPDIR. Test success alone is not evidence that
network isolation was enabled. Runtime compatibility, credential authentication,
container readiness, data initialization and managed parity remain **not verified**.
