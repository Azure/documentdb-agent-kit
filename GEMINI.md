# Azure DocumentDB Gemini Extension

This extension provides tools for managing and optimizing Azure DocumentDB (with MongoDB compatibility) deployments using the [DocumentDB MCP server from Microsoft's upstream repository](https://github.com/microsoft/documentdb-mcp). Its manifest launches `npx -y git+https://github.com/microsoft/documentdb-mcp.git#99e93f4a9e12fed70c89fc72e6e253fdef36a728`; see [source, prerequisites, and update behavior](docs/installation/updating.md).

## Configuration

The extension requires a connection profile to be configured server-side. Set the `DOCUMENTDB_CONNECTION_PROFILES` environment variable before launching Gemini CLI.

### Recommended: Microsoft Entra / OIDC backend authentication

```bash
export DOCUMENTDB_CONNECTION_PROFILES='{"sandbox":{"authMode":"entra","endpoint":"<cluster>.mongocluster.cosmos.azure.com","tokenScope":"https://ossrdbms-aad.database.windows.net/.default","allowedHosts":["*.mongocluster.cosmos.azure.com"]}}'
```

Sign in with Azure CLI for local development:

```bash
az login --tenant <tenant-id>
```

In Azure hosting, use managed identity or workload identity and grant that identity access to the backend database.

### Local / sandbox: SCRAM connection string

```bash
export DOCUMENTDB_CONNECTION_PROFILES='{"local":{"uriEnv":"DOCUMENTDB_LOCAL_URI"}}'
export DOCUMENTDB_LOCAL_URI='mongodb://localhost:27017'
```

### Tool capability gates

By default only **read** tools are enabled. To enable higher-impact tools, override in your shell before launching Gemini:

```bash
export ENABLE_WRITE_TOOLS=true        # insert / update / delete / find_and_modify
export ENABLE_MANAGEMENT_TOOLS=true   # drop_database, drop_collection, create_index, ...
```

If the user needs help configuring the MCP server, use the `mcp-setup` skill to guide them through the process. For the full list of options, see the [DocumentDB MCP Server documentation](https://github.com/microsoft/documentdb-mcp).
