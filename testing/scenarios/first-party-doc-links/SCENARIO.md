# Scenario: documentation source policy (offline)

> **Fixed scenario.** Do not remove assertions or hide a prohibited citation merely
> to make a failure pass. Investigate the source and deliberately correct the
> documentation or contract.

## What the tests check

The two unittest methods scan tracked text for known vendor-documentation hosts
and paths and exercise positive/negative URL fixtures, including encoded links.
Driver package/protocol names, official project source URLs and required binary
downloads are not prohibited documentation citations. The check runs in the
infrastructure-free CI job.

## Run

From the repository root with the test dependencies installed:

```bash
python -m pytest testing/scenarios/first-party-doc-links
```

Git is needed to enumerate tracked files. No database, Docker, credentials,
network request or model invocation is used by these tests.

## Limits and review

This is an offline known-pattern check, not a crawler or proof that arbitrary
mirrors, redirects, screenshots or binary assets are clean. Review the complete
changed-file and PR-description inventory separately. Search approved sources
before replacing a citation, verify claim coverage, and disclose partial or
missing equivalents; removing a link does not validate the underlying claim.
