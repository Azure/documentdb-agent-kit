# Authoring verification documentation contracts

Run the entire suite, including metadata checks, with only Python's stdlib:

```bash
python3 -I -B testing/scenarios/authoring-verification/tests/test_authoring_verification.py
```

Git, repository history, dependencies and live services are not required. Source
exports and shallow checkouts are supported. The suite compares all 20 situations
in the shipped index-lookup table with independent expected statuses, call counts
and actions. Its 35 unsafe mutations cover permission, target, denial, offline
authoring and index-readiness boundaries. Current frontmatter discovery
shape and permission checks allow description revisions while preventing new
wildcard/MCP grants (two pre-existing grants are grandfathered, not required).
This is a narrow stdlib shape check, not a complete YAML/schema validator.

Entry links must occur once inside the appropriate verification/routing section;
additional later sections and routing hints are allowed. Exact baseline-byte
and patch-scope audits belong to review-only artifacts with an explicit base,
not recurring CI. No test executes installers or opens a database/network
connection. Static prose/example contracts do not demonstrate agent obedience,
runtime authorization enforcement or client compatibility.

CI discovers this suite through the existing `testing/pytest.ini` scenario path.
With the repository test dependencies installed, run `python -m pytest -ra
scenarios/authoring-verification` from `testing/`; no container fixture is requested.
