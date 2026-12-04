# Updating the kit

Kit skills and rule fixes come from the selected kit revision. Installed skills do **not** auto-update; the MCP server has a separate source and cache policy described below. Each kit install path has its own refresh command. Run these when you want to pull in new features or fixes:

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

The plugin manifests launch the MCP server with `npx -y git+https://github.com/microsoft/documentdb-mcp.git`. The Git URL selects [Microsoft's upstream repository](https://github.com/microsoft/documentdb-mcp) without a commit or tag. Its default branch is `main`. It requires Node.js 20+ and Git. On a cold install, `npx` fetches source, installs dependencies and builds the server. Review the source and build dependencies before allowing execution.

The server can change independently of the installed kit when the Git source is resolved again. `npx` may reuse cached content; restarting an agent does not guarantee a refresh. This is not a reproducible server installation. For the separate installer, `--mcp-ref <ref>` requests a source revision: verify that the checked-out `HEAD` matches your reviewed commit SHA before building or using it. See [installer options](requirements-and-flags.md).

To see what's changed between releases, check [`CHANGELOG.md`](../../CHANGELOG.md).
