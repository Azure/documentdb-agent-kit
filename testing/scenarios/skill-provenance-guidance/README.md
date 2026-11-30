# Skill provenance guidance — offline static contracts

Run from the repository root with Python 3 (standard library only):

```bash
python3 -I -B testing/scenarios/skill-provenance-guidance/tests/test_guidance.py
```

No dependency installation, pytest fixture, installer execution, MCP launch,
database, cloud, or model call is required. The suite reads actual documentation,
installer source, and Git objects. `KIT_PROVENANCE_BASE` can explicitly override
the default reviewed baseline when auditing a later patch; it must identify a
locally available commit. Tests do not fetch it.

Checks dynamically enumerate current skill bodies and baseline skill metadata;
all existing frontmatter bytes must remain unchanged, and only the attribution
may change other existing skill bodies except MCP setup. Installer/plugin files
are byte-compared against baseline. Local Markdown link targets and the new anchor
are checked; external URLs are not fetched. This is not a general Markdown or
cross-client metadata validator.

The controlled evidence table in `docs/installation/verify.md` is the fixture
source. Tests parse its separate evidence slots, enforce unsafe-claim invariants,
and reject deliberate unsupported-version, install, and authority-conflation
mutations. Additional mutations remove actual prose safety gates and must fail.
These are static documentation contracts, **not** a runtime detector, client
compatibility test, authorization enforcement test, or proof of agent obedience.
Windows copying is checked against source and a controlled example, not executed.

A network-denied run should use an empty environment and owned HOME/TMPDIR; on
macOS, `sandbox-exec -p '(version 1)(allow default)(deny network*)'` can wrap the
Python command. Do not infer network isolation merely from these tests passing.
The parent repository's container fixture is not autouse and is not requested.
