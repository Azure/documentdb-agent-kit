---
name: documentdb-sample-scaffold
description: >-
  Create or review a DocumentDB sample application's configuration and README.
  Use when scaffolding a sample, reconciling environment keys with their consumers,
  or documenting setup, explicit seed, verification, and owned cleanup. Not a
  deployment, live database inspection, or general application generator.
---

# DocumentDB Sample Scaffold

Part of Azure/documentdb-agent-kit: https://github.com/Azure/documentdb-agent-kit.

1. Establish the sample's target: managed Azure DocumentDB (with MongoDB compatibility) or local/self-hosted
   DocumentDB, language/runtime, and existing configuration conventions. Preserve
   working demos and their key names (including `MONGODB_URI`); do not perform a
   kit-wide rename. **Done:** target and sample boundaries are explicit.
2. Read [Sample configuration and README](sample-config-and-readme.md). Reconcile
   application-owned keys with `.env.example`, README, and actual consumers;
   distinguish container/MCP configuration and optional/conditional keys.
   **Done:** no unexplained keys, missing documentation, or secret defaults.
3. Make required missing/blank configuration fail before client construction or
   network activity. Wire environment loading explicitly. Follow the existing
   [driver reuse guidance](../driver/driver-singleton-client.md) and
   [connection guidance](../connection/SKILL.md) rather than adding a new lifecycle
   framework. **Done:** offline tests cover missing, blank, and valid values.
4. Write the README checklist from the reference, including explicit seed and
   ownership-scoped cleanup intent. Add AI configuration only if the task needs
   it. Authoring a command does not authorize executing it or provisioning
   resources. **Done:** another developer can identify prerequisites, choices,
   commands, and which verification has actually run.
5. Check links, example/consumer consistency, and offline negative cases. Report
   static/mocked checks separately from any authorized live observations; never
   label unrun database or semantic retrieval behavior as verified.
   **Done:** deliver the changed files, test results, and remaining limitations.
