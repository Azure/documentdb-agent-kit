# Updating the kit

New skills, rule fixes, and MCP-server updates are released on `main`. Installs do **not** auto-update — each install path has its own refresh command. Run these when you want to pull in new features or fixes:

| Install path | Update command |
|---|---|
| One-liner installer (recommended) | re-run the `install.sh` / `install.ps1` curl one-liner with the same connection string (idempotent: refreshes the kit clone, rebuilds the MCP server, and re-merges the `DocumentDB` entry into every detected client config). Pin a specific ref with `--kit-ref <ref>` and/or `--mcp-ref <ref>`. |
| Claude Code repository marketplace | Follow the [local-scope update instructions](plugin-marketplaces.md#claude-code-azure-repository-marketplace); start a new session. |
| Skills only (skills.sh CLI) | re-run `npx skills add Azure/documentdb-agent-kit` |

<!--
Per-agent update commands (will be uncommented once plugin install paths are published):

| Install path | Update command |
|---|---|
| Cursor | re-run `/add-plugin azure/documentdb-agent-kit` |
| Codex | `codex plugin update documentdb` |
| Gemini CLI | `gemini extensions update documentdb-agent-kit` |
| GitHub Copilot CLI | `/plugin update https://github.com/Azure/documentdb-agent-kit.git` (or uninstall + reinstall) |
-->

> **Skills CLI note:** `npx skills update` exists but is unreliable for GitHub-sourced skills on the current `skills` CLI release. **Re-running `npx skills add Azure/documentdb-agent-kit` is the recommended refresh path** — it re-fetches the latest `main` and overlays the updated rule files. Add `--all` if you originally installed with `--all`.

The plugin manifests launch the MCP server with `npx -y git+https://github.com/microsoft/documentdb-mcp.git#99e93f4a9e12fed70c89fc72e6e253fdef36a728`. The Git URL selects [Microsoft's upstream source](https://github.com/microsoft/documentdb-mcp/tree/99e93f4a9e12fed70c89fc72e6e253fdef36a728) at an exact commit instead of relying on an unqualified npm package name or a moving branch. It requires Node.js 20+ and Git. On a cold install, `npx` fetches source, installs dependencies and builds the server. Review the source and build dependencies before execution. Pinning the server source does not establish an immutable dependency set.

To update the bundled MCP, review the new upstream commit, update the Git spec in the launch manifests and manual setup template together, and test startup with the revised version before release. Restarting Claude Code does not advance this pin. For the separate installer, `--mcp-ref <ref>` requests a source revision: verify that the checked-out `HEAD` matches your reviewed commit SHA before building or using it. See [installer options](requirements-and-flags.md).

To see what's changed between releases, check [`CHANGELOG.md`](../../CHANGELOG.md).
