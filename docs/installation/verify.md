# Verify skills and MCP separately

## Inspect current-client evidence before recommending installation

Start with the current client's effective supported skill catalog or a known
relevant `SKILL.md` selected by that client. If necessary, inspect only accessible,
known client skill locations. Do not recursively sweep a user's home directory,
read secret-bearing MCP configuration, or bypass an unreadable location. An
inaccessible path means evidence unavailable, not Kit missing.

Check only skills relevant to the task. A source checkout on disk is not necessarily
activated in the current client; a catalog entry plus its selected skill content is
stronger evidence than a folder name. The Bash installer links source folder
basenames (for example `connection/`, not necessarily `documentdb-connection/`).
The PowerShell installer uses the same basenames and falls back to **copies** when
symlinks cannot be created. Other skill managers may use skill-name folders such
as `documentdb-connection/`. See the actual [Bash](../../install.sh) and
[PowerShell](../../install.ps1) installers; do not run them merely to detect presence.

Current skill bodies identify their source with this human-readable line:

> Part of Azure/documentdb-agent-kit: https://github.com/Azure/documentdb-agent-kit.

This is attribution, **not a trust signature, activation certificate, or version
stamp**. Older skills can lack it. Missing metadata means version unknown, not
Kit missing. A stale marker cannot establish current-client discovery or health.
Do not derive a release number from a directory name, attribution, or a plugin
manifest for a different component. Record a verified revision only when available
non-secret provenance/lock evidence ties the selected content to that revision;
a checkout's HEAD alone does not verify an independently copied skill.

## Report independent evidence slots

- **Relevant discoverable skills / provenance:** identify the selected skills and
  source evidence, or state unknown. Note partial sets, duplicate candidates, and
  mixed revisions; do not generalize one skill's revision to the whole Kit.
- **Revision:** verified (with evidence and scope) or unknown. Discovery does not
  require a fixed count of skills or new metadata fields.
- **MCP tools:** exposed or not exposed in the current session; exposure is not
  connectivity, permission, or successful execution.
- **Target:** confirmed intended named profile/database/collection, or unknown.
  An exposed profile for the wrong target does not confirm the intended target.
- **Authorized read:** verified (which scoped operation and observation), denied,
  or not attempted. If an attempted read fails for another reason, describe that
  failure explicitly as not verified rather than claiming success or denial.

If the relevant skills already meet the task, use them; do not recommend install
or update. If MCP is unnecessary, continue offline/text authoring. Do not start a
server or automatically probe it merely to report presence. When required tools
are unavailable, explain the gap and offer [setup](../../skills/mcp-setup/SKILL.md)
only after an explicit request or choice; do not automatically rewrite configs.
A user choosing MCP setup when skills already exist can use `--mcp-only` /
`-McpOnly`; see [flags](requirements-and-flags.md). A user choosing a skills-only
refresh should follow [updating](updating.md), not install MCP.

## Optional authorized live verification

After user-chosen setup, fully quit and reopen the configured client if needed.
Inspect the tool catalog without calling a database operation. For an authorized
live task, confirm the intended named profile and scoped database/collection from
non-secret context before calling a relevant least-privilege read using the actual
runtime schema. Do not assume `default` is correct. Do not enumerate unrelated
databases merely as a health check. Unknown or wrong target: do not call. Denied:
stop that operation; do not bypass via another profile, shell, or driver. A verified
read proves only that scoped operation at that time, not general health, index
readiness, or write permission. Without authorization, report not attempted and
continue with static guidance.

## Controlled evidence examples (not a runtime detector)

These are illustrative reports for supplied observations, not client compatibility
or live-service tests. `none` below means no install/update action is warranted by
that evidence alone. Revision labels `rev-A` and `rev-B` are synthetic, not releases.

| Case | Observations supplied | Relevant skills / provenance | Revision | MCP tools | Intended target | Authorized read | Install/update action |
|---|---|---|---|---|---|---|---|
| basename-link | Client selected `connection/SKILL.md`, a symlink to Kit content; attribution visible | connection / attributed | unknown | not exposed | unknown | not attempted | none |
| name-folder | Client selected `documentdb-connection/SKILL.md` from a skills-only install | connection / source recorded by manager | unknown | not exposed | unknown | not attempted | none |
| windows-copy | Client selected copied `connection/SKILL.md`; attribution visible; no lock evidence for copy | connection / attributed | unknown | not exposed | unknown | not attempted | none |
| relevant-partial | Only connection is discoverable and connection guidance is all this task needs | connection / attributed; partial set | unknown | not exposed | unknown | not attempted | none |
| mixed-duplicates | Client reports duplicate connection candidates with different locked revisions; selection unresolved | connection / mixed duplicates | mixed rev-A/rev-B; selection unknown | not exposed | unknown | not attempted | none; resolve selection before version claim |
| old-no-stamp | Client selected older connection skill with no attribution/version stamp; source recorded by manager | connection / manager evidence | unknown | not exposed | unknown | not attempted | none |
| checkout-inactive | Kit checkout exists but is absent from effective catalog; no selected relevant skill | none confirmed / checkout only | unknown | not exposed | unknown | not attempted | none; offline authoring can continue |
| stale-marker | Old install marker exists, but no relevant skill is exposed | none confirmed / marker only | unknown | not exposed | unknown | not attempted | none; marker does not prove activation |
| path-unreadable | Known relevant skill path cannot be read and effective catalog is unavailable | unknown / evidence unavailable | unknown | not exposed | unknown | not attempted | none; report access limitation |
| mcp-unknown-target | Connection skill discoverable; read tool exposed; intended profile not confirmed | connection / attributed | unknown | exposed | unknown | not attempted | none; confirm target before any call |
| mcp-wrong-target | Read tool exposed for a different profile than the requested target | connection / attributed | unknown | exposed | unknown (wrong profile) | not attempted | none; do not call wrong profile |
| read-denied | Intended profile confirmed; authorized scoped read refused by policy | connection / attributed | unknown | exposed | confirmed | denied | none; no bypass |
| read-verified | Intended profile confirmed; authorized scoped read returned the requested observation; lock verifies selected skill | connection / locked source | verified rev-A for selected skill | exposed | confirmed | verified scoped read only | none |

These examples do not implement detection, start servers, invoke installers, or
establish cross-client compatibility. Report uncertainty instead of inventing a
kit-wide health certificate.
