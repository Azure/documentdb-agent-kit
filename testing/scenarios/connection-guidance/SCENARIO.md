# Connection selection and authentication guidance contracts

This infrastructure-free scenario guards service-returned URI selection by exact
endpoint name and intended authentication mode, refusing missing or duplicate
matches; native versus Entra/OIDC credentials; TLS verification; secret-safe
retrieval; and deployment/connection cross-links.

```bash
python3 -m unittest discover -s testing/scenarios/connection-guidance/tests -v
```

The contracts inspect the actual Markdown and mutate every required clause,
unsafe replacement, retry setting, and unsupported selection-paragraph claim.
They preserve current-main connection tuning and diagnosis, including the fourth
explicit false-valued setting in the added connection-verification snippet.
No database, cloud resource, credential, dependency installation or model call is
needed. These are static wording/snippet contracts, not actual authentication,
failover, driver retry behavior, service compatibility or agent-effectiveness
proof. Other legitimate retry discussion outside the URI-selection paragraph is
not prohibited by that paragraph's editorial guard.
