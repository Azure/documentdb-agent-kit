# Updating the kit

New skills, rule fixes, and MCP-server updates are released on `main`. Installs do **not** auto-update — each install path has its own refresh command. Run these when you want to pull in new features or fixes:

| Install path | Update command |
|---|---|
| One-liner installer (recommended) | re-run the `install.sh` / `install.ps1` curl one-liner with the same connection string (idempotent: refreshes the kit clone, rebuilds the MCP server, and re-merges the `DocumentDB` entry into every detected client config). Pin a specific ref with `--kit-ref <ref>` and/or `--mcp-ref <ref>`. |
| Skills only (skills.sh CLI) | re-run `npx skills add Azure/documentdb-agent-kit` |

<!--
Per-agent update commands (will be uncommented once plugin install paths are published):

| Install path | Update command |
|---|---|
| Claude Code | `/plugin update documentdb@azure-documentdb` |
| Cursor | re-run `/add-plugin azure/documentdb-agent-kit` |
| Codex | `codex plugin update documentdb` |
| Gemini CLI | `gemini extensions update documentdb-agent-kit` |
| GitHub Copilot CLI | `/plugin update https://github.com/Azure/documentdb-agent-kit.git` (or uninstall + reinstall) |
-->

> **Skills CLI note:** `npx skills update` exists but is unreliable for GitHub-sourced skills on the current `skills` CLI release. **Re-running `npx skills add Azure/documentdb-agent-kit` is the recommended refresh path** — it re-fetches the latest `main` and overlays the updated rule files. Add `--all` if you originally installed with `--all`.

The plugin manifests launch the MCP server with `npx -y github:microsoft/documentdb-mcp`, matching the [upstream GitHub installation instructions](https://github.com/microsoft/documentdb-mcp#run-with-npx-from-github). This explicitly selects Microsoft's source repository rather than a bare npm package name. It requires Node.js 20+ and Git; fetching the source also installs dependencies and builds the server, so a first launch needs network access. Review the source and build dependencies before execution.

The unpinned GitHub target follows the repository's mutable default branch; it is **not an immutable release**. `npx` may reuse cached code, so restarting an agent does **not guarantee an update**. For a reviewed source revision, the existing [installer options](requirements-and-flags.md) include `--mcp-ref <ref>`: use a reviewed commit SHA rather than a moving branch. This requests the server source revision. Verify that the checked-out `HEAD` matches the reviewed commit SHA before building or using it; a requested ref alone is not verification. It is not an immutable dependency set. This source-build option is separate from the plugin manifests; it does not pin their `npx` target. Skill files remain snapshotted at install time and only refresh when you run one of the commands above.

To see what's changed between releases, check [`CHANGELOG.md`](../../CHANGELOG.md).
