# Authoring verification documentation contracts

Run the entire suite, including metadata checks, with only Python's stdlib:

```bash
python3 -I -B testing/contracts/test_authoring_verification.py
```

Git, repository history, dependencies and live services are not required. Source
exports and shallow checkouts are supported. Twenty actual Markdown decision
rows and 35 deliberate unsafe mutations cover permission, target, denial,
offline authoring and index-readiness boundaries. Current frontmatter discovery
shape and permission checks allow description revisions while preventing new
wildcard/MCP grants (two pre-existing grants are grandfathered, not required).
This is a narrow stdlib shape check, not a complete YAML/schema validator.

Entry links must occur once inside the appropriate verification/routing section;
additional later sections and routing hints are allowed. Exact baseline-byte
and patch-scope audits belong to review-only artifacts with an explicit base,
not recurring CI. No test executes installers or opens a database/network
connection. Static prose/example contracts do not demonstrate agent obedience,
runtime authorization enforcement or client compatibility.
