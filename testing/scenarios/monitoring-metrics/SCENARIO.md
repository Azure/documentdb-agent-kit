# CPU alert metric documentation contract

Read `skills/monitoring/monitoring-metrics-alerts.md` directly and check that its
Bicep sketch uses the Azure Monitor REST metric name `CpuPercent` and links to the
supported metrics for `Microsoft.DocumentDB/mongoClusters`. Preserve the explicit
sketch warning, placeholder API version, and existing illustrative alert settings.

Negative cases mutate the loaded Markdown in memory: restore `cpu_percent`, change
its case, replace the reference with the generic landing page, remove the sketch
warning, fill in the API version, or change the threshold/window. Each must fail
the corresponding contract. No source file is modified by the tests.

From the repository root, using the existing test dependencies:

```bash
python -m pytest testing/scenarios/monitoring-metrics/tests -v
```

These are offline static checks, not Bicep compilation, deployment, live Azure
Monitor validation, threshold certification, or agent-efficacy evidence. They
need no database, cloud credentials, network, model calls, or new dependencies.
