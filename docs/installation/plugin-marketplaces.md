# Native plugin installation

## Claude Code: Azure repository marketplace

This installs the existing `documentdb` plugin (the kit's skills **and** its DocumentDB MCP server), not a second plugin or an Anthropic directory listing. Use Node.js 20+ and Git on your local machine. Choose this route **or** the shell installer for Claude Code; configuring both can register the same MCP server twice.

From a shell in the project where you want the plugin, use local scope for both steps:

```sh
claude plugin marketplace add https://github.com/Azure/documentdb-agent-kit.git --scope local
claude plugin install documentdb@azure-documentdb --scope local
claude plugin list --json
```

Before starting a new session, check that the entry is enabled for this project and has version **0.1.1 or later**. In the installed folder from `installPath`, inspect `mcp.json`: the launch argument for this release selects `git+https://github.com/microsoft/documentdb-mcp.git` at a full Git commit. **If your catalog still serves 0.1.0 with the bare registry name, do not launch that configuration.** Review the selected release and dependencies before allowing startup on a trusted machine. A cold MCP start fetches and builds the Microsoft server; the commit fixes its source, not every dependency.

The skills can be used without database credentials. For live database work, configure `DOCUMENTDB_CONNECTION_PROFILES` in the environment seen by Claude Code before starting it; use an administrator-defined read-only profile and the normal TLS/network settings for your target. See [DocumentDB MCP connection profiles](https://github.com/microsoft/documentdb-mcp#connection-profiles). Never paste a connection URI into chat or put secrets in a tracked project file.

In the new session, open the skill picker and look for the `documentdb` skills. Check the MCP connection separately in `/mcp`. A skill in the picker does not prove a server connection; listing MCP tools does not prove database access or permission to write. The shipped defaults enable reads and disable write and management execution.

To refresh, or to remove this installation from the same project:

```sh
# Update
claude plugin marketplace update azure-documentdb
claude plugin update documentdb@azure-documentdb --scope local

# Or uninstall; unregister this catalog only if you no longer use it here
claude plugin uninstall documentdb@azure-documentdb --scope local
claude plugin marketplace remove azure-documentdb --scope local
```

Start a fresh session after changing installed plugins. Neither uninstall command deletes a database.

## Other clients

The remaining native marketplace routes are not announced here; see the [platform installation guides](README.md) for supported alternatives.

<!--
### Cursor

```text
/add-plugin azure/documentdb-agent-kit
```

### Codex

```bash
codex plugin marketplace add azure/documentdb-agent-kit
codex plugin install documentdb
```

### Gemini CLI

```bash
gemini extensions install https://github.com/Azure/documentdb-agent-kit
```

### GitHub Copilot CLI

```bash
/plugin install https://github.com/Azure/documentdb-agent-kit.git
```

Then restart Copilot CLI to activate the MCP server. For Copilot in the IDE, [`AGENTS.md`](../../AGENTS.md) at the repo root is read automatically — no extra wiring.
-->
