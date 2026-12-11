# Full-text guidance — offline documentation contracts

From the repository root, with Python 3 and Node.js on PATH:

```bash
python3 -I -B testing/scenarios/full-text-guidance/tests/test_full_text_guidance.py
```

The tests use Python's standard library and Node's JavaScript compiler/runtime,
without npm packages. Node-dependent tests are reported skipped if Node is absent;
a skip is not syntax/arithmetic verification. No Git history or `.git` is needed,
so the same tests work in a source export. Under the existing testing environment:

```bash
python3 -m pytest -c testing/pytest.ini testing/scenarios/full-text-guidance/tests
```

The latter loads the root harness (and its existing pytest/PyYAML dependencies),
but these tests do not request the live-container fixture. Do not select the
entire container suite as a substitute for this focused path.

Checks compile actual JavaScript Markdown fences without executing database
snippets, and execute only the pure documented hybrid pipeline builder with
synthetic inputs. A small arithmetic interpreter evaluates the extracted MQL RRF
expressions for overlapping, disjoint, empty, tied and depth-limited ranked-ID
fixtures, including a weighted expression. It is not a database/search emulator.
A fake supplies readiness observations to the actual documented readiness guard.
Negative controls remove the rank offset, keyword index selection, keyword limit,
readiness conjunction, and authorization gate. Local links are checked; external
links are not fetched by tests. No unrelated repository bytes are frozen.

These are static documentation and deterministic arithmetic checks, **not** managed
service execution, relevance/latency benchmarks, activation timing validation,
agent obedience, authorization enforcement, or proof of client/server tie-order
equivalence. No embedding, model, database, Docker or cloud call is made.

For a network-denied run, use an empty environment and task-owned HOME/TMPDIR.
On macOS, wrap the command with
`sandbox-exec -p '(version 1)(allow default)(deny network*)'`.
A passing test by itself does not establish that the environment was isolated.
