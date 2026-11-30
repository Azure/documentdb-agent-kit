# Skill provenance guidance — offline static contracts

Run from the repository root with Python 3 (standard library only):

```bash
python3 -I -B testing/scenarios/skill-provenance-guidance/tests/test_guidance.py
```

No dependency installation, Git executable/history, pytest fixture, installer
execution, MCP launch, database, cloud, or model call is required. The full suite
also runs from a source export without `.git` and in a shallow checkout.

Tests dynamically enumerate current skill bodies: exactly one attribution below
H1, delimited frontmatter with discovery name/description, and no new wildcard or
MCP permission grant. The two existing MCP wildcard grants are explicitly
grandfathered, not required; removing them is allowed. This stdlib shape check
is not a general YAML parser or cross-client schema validator. Descriptions,
other skill guidance, and installer/manifests are not byte-frozen. Exact patch
scope and baseline-byte comparisons belong in separate review-only artifacts
with an explicit base, not permanent CI tests. Installer layout claims are still
checked against current source; installers are never executed.

The actual controlled evidence table supplies 13 fixtures; six deliberate
unsafe table/prose mutations must fail. Additional metadata mutations cover
invalid shape and new permission grants. Required helper routing and its narrow
offline exception are retained without forbidding additional author-only routing
or future guidance. Local links resolve; external URLs are not fetched.

These are static documentation contracts, **not** a runtime detector, client
compatibility test, authorization enforcement test, or proof of agent obedience.
Windows copying is checked against source and a controlled example, not executed.

For a network-denied run use an empty environment and owned HOME/TMPDIR; on macOS,
`sandbox-exec -p '(version 1)(allow default)(deny network*)'` can wrap the Python
command. Passing alone does not prove isolation. No container fixture is used.
