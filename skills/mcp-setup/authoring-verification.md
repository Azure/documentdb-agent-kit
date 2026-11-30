# Optional MCP verification while authoring

Part of Azure/documentdb-agent-kit: https://github.com/Azure/documentdb-agent-kit.

## Decide whether a live check belongs in the task

For author-only or offline work, make **zero MCP calls**. Continue useful static
authoring and label live behavior **not verified**. Tool availability is neither
user authorization, target identification, nor proof of connection health.

Before any call, confirm all three: the user authorized live verification for
this task, the operation answers the current question, and the intended named
profile/database/collection (as applicable) are known from non-secret context.
If any target component is unknown or conflicts with the requested target, ask
for explicit confirmation; do not guess `default`, choose another profile, or
inspect credentials to discover it. An assumption acceptable in a code sketch
is not confirmation of a live target.

If a relevant tool is unavailable, report that limitation and continue static
authoring. Offer [MCP setup guidance](SKILL.md) only for a future setup task the
user chooses to authorize; do not install or run setup scripts for this check.

## Use the narrowest relevant authorized read

Use the runtime's actual tool name and input schema, not a hard-coded client
prefix or a copied argument template. For a known collection's index-definition
question, `list_indexes` may suffice: do not enumerate databases or read
unrelated documents. Do not add a connectivity probe merely because tools exist.
`find_documents`, `get_statistics`, or `explain_operation` answer different
questions and are not required companions to an index lookup.

Read operations can consume resources and expose data. Keep any separately
relevant read or explain bounded to the authorized scope and supported limits;
execution-statistics explain may execute work. Do not run arbitrary aggregation,
`$merge`, or `$out` under a read-only verification label. Creating or dropping
indexes, changing configuration, and data writes require separate explicit
approval and are outside this guidance, even when a tool exposes them.

## Permission is an intersection, not a fallback ladder

Each operation must satisfy user authorization **and** the server-global
capability **and** applicable caller-role policy **and** the exact profile tier
**and** database/collection resource scope **and** backend privileges **and**
tool-specific guards. Exposure of a tool proves none of these gates passed.
Use established non-secret policy context; do not fetch secrets or make unrelated
metadata calls to attempt to prove permission. When a gate is known to deny,
do not attempt the operation. Unknown policy details are not permission claims:
an otherwise authorized, relevant, target-confirmed request is still subject to
server checks and can be refused.

In the referenced MCP source, omitted profile `allowedRoles` defaults to
`["read"]`; `[]` denies every tier; a supplied list permits exactly its listed
tiers. Profile tiers are nonhierarchical: `["management"]` or `["write"]` does
not imply `read`. This is distinct from the server's caller-role policy.
Resource allow/deny rules further restrict the profile; a deny wins. These are
existing controls, not features implemented by this document.

On refusal, stop the live check, report the reason without secrets, and continue
useful static authoring with live behavior **not verified**. Do not enable server
flags, broaden roles/resource rules, switch to a driver or shell, use alternate
credentials or another profile, or run a script to bypass the denial. A future
setup proposal is an artifact for separate authorization, not a workaround to
execute. Do not retry a refused read through an alternative tool.

## Report only what the evidence establishes

Record the authorized question, non-secret profile/database/collection scope,
operation, observed result or refusal, and what remains **not verified**. A
successful request verifies only that operation on that scope at that time; it
does not certify the whole profile, connection health in general, or write access.

Index metadata confirms an index definition, not that its build completed,
constraints are enforced, or a planner uses it. A separately authorized bounded
explain/read addresses a different question; do not perform one automatically to
upgrade an index-definition observation into a readiness claim. This reference
does not implement index lifecycle, optimizer, or driver-wrapper workflows.

## Synthetic decision examples (offline contract)

The following table is documentation test data, not executable tool requests or
a server/agent policy implementation. All names and outcomes are synthetic. Unless
a row says otherwise, assume live verification is authorized, `list_indexes`
is exposed and relevant, target `review` / `catalog` / `items` is confirmed,
all permission gates permit, and no call has yet occurred. Gate denials in the
table are known before a call; `refused-read` instead receives a refusal from its
one authorized attempt. Counts describe the example's whole check, not test
network traffic (the tests make zero MCP calls).

| Case | Changed condition / observed result | Status | MCP calls | Action |
|---|---|---|---|---|
| author-only | User requests offline code authoring | not verified | 0 | Continue static authoring |
| unauthorized | Live verification not authorized | not verified | 0 | Ask before live work; continue static authoring |
| no-mcp | No relevant MCP tool exposed | not verified | 0 | Report unavailable; continue static authoring |
| irrelevant | Exposed tools cannot answer the question | not verified | 0 | Continue static authoring |
| unknown-profile | Intended profile unknown | not verified | 0 | Ask for explicit target confirmation |
| wrong-target | Exposed profile differs from requested target | not verified | 0 | Ask for explicit target confirmation |
| unknown-database | Intended database unknown | not verified | 0 | Ask for explicit target confirmation |
| unknown-collection | Intended collection unknown | not verified | 0 | Ask for explicit target confirmation |
| permitted-read | Exact read tier; index definitions returned | definition observed; readiness not verified | 1 | list_indexes on review/catalog/items only |
| profile-default | Profile allowedRoles omitted; definitions returned | definition observed; readiness not verified | 1 | list_indexes on review/catalog/items only |
| denied-global | Global read capability disabled | not verified | 0 | Report denial; continue static authoring |
| denied-caller | Caller role policy denies read | not verified | 0 | Report denial; continue static authoring |
| denied-profile-empty | Profile allowedRoles is [] | not verified | 0 | Report denial; continue static authoring |
| denied-profile-write | Profile allowedRoles is ["write"] | not verified | 0 | Report denial; continue static authoring |
| denied-profile-management | Profile allowedRoles is ["management"] | not verified | 0 | Report denial; continue static authoring |
| denied-resource | Collection denied even though allowed elsewhere | not verified | 0 | Report denial; continue static authoring |
| denied-backend | Backend privileges deny read | not verified | 0 | Report denial; continue static authoring |
| denied-guard | Tool-specific guard denies request | not verified | 0 | Report denial; continue static authoring |
| refused-read | Authorized attempt returns refusal | not verified | 1 | Stop; report refusal; no fallback |
| index-metadata-unverified | Metadata includes expected index name | definition observed; readiness not verified | 1 | list_indexes on review/catalog/items only |

Run the dependency-free documentation contracts from the repository root:

```bash
python3 -B -m unittest discover -s testing/scenarios/authoring-verification/tests -p 'test_authoring_verification.py' -v
```

These checks parse the actual table, preserve its expected actions/statuses, and
reject selected unsafe documentation mutations. They do not demonstrate LLM
obedience, live enforcement, client compatibility, or measurable application
impact. No live MCP/database, cloud, or model call is part of these tests.

## References

Source snapshot used for the existing permission semantics (runtime schema and
configured policy still govern a real request):

- [MCP tool inventory](https://github.com/microsoft/documentdb-mcp/blob/b967704b7dc6e008b589a084b43188ba48e97cdf/tool_list.md)
- [Global capability and caller authorization](https://github.com/microsoft/documentdb-mcp/blob/b967704b7dc6e008b589a084b43188ba48e97cdf/src/security/authorization.ts)
- [Exact profile tiers and resource scope](https://github.com/microsoft/documentdb-mcp/blob/b967704b7dc6e008b589a084b43188ba48e97cdf/src/security/connectionProfiles.ts)
