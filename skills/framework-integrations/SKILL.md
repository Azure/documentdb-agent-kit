---
name: documentdb-framework-integrations
description: Use when a task explicitly names LangChain (Python or JavaScript/TypeScript) or LlamaIndex (Python or TypeScript) for managed Azure DocumentDB (with MongoDB compatibility) vector retrieval. Routes to official integration guides and references while preserving the requested framework and language. Not a generic RAG, agent, or MCP setup skill.
license: MIT
---

# Framework integration routing — Azure DocumentDB (with MongoDB compatibility)

Part of Azure/documentdb-agent-kit: https://github.com/Azure/documentdb-agent-kit.

## 1. Confirm the target and requested stack

Establish that the target is **managed Azure DocumentDB (with MongoDB compatibility)**.
Do not treat open-source/local DocumentDB, Azure Cosmos DB for MongoDB (RU-based), Azure Cosmos DB for NoSQL, MongoDB Atlas, or Amazon
DocumentDB as equivalent targets for these routes. If the product or language
is ambiguous, ask before choosing a route.

Preserve the user's requested framework and language. Generic RAG, agent, or
tool requests without a named framework do not trigger this skill; use the
existing kit routing instead. LangGraph checkpoint/state persistence is not
vector retrieval and is outside this skill's four routes.

**Check:** the managed service, named framework, and language are explicit.

## 2. Select the language-specific documentation

Start with Microsoft's [AI frameworks hub](https://learn.microsoft.com/en-us/azure/documentdb/ai-frameworks),
then select the matching row. Package and class names below are **identification
only**, not installation instructions, version pins, or a tested support matrix.

| Requested framework / language | Official guide or reference | Package / class identification |
|---|---|---|
| LangChain — Python | Microsoft [Build RAG applications](https://learn.microsoft.com/en-us/azure/documentdb/build-rag-applications); framework [API reference](https://reference.langchain.com/python/langchain-azure-cosmosdb/_vectorstore_documentdb/AzureDocumentDBVectorSearch) | `langchain-azure-cosmosdb` / `AzureDocumentDBVectorSearch` |
| LangChain — JavaScript / TypeScript | Framework [Azure DocumentDB (with MongoDB compatibility) integration](https://docs.langchain.com/oss/javascript/integrations/vectorstores/azure_documentdb); Microsoft [TypeScript agent quickstart](https://learn.microsoft.com/en-us/azure/documentdb/quickstart-agent-nodejs) | `@langchain/azure-cosmosdb` / `AzureDocumentDBVectorStore` |
| LlamaIndex — Python | Microsoft [Query a knowledge base](https://learn.microsoft.com/en-us/azure/documentdb/query-knowledge-base) | `llama-index-vector-stores-azurecosmosmongo` / `AzureCosmosDBMongoDBVectorSearch` |
| LlamaIndex — TypeScript | Microsoft's hub links the historical, archived framework-owned [Azure provider source](https://github.com/run-llama/LlamaIndexTS/tree/main/packages/providers/storage/azure), not a Microsoft TypeScript walkthrough; package manifest marks it deprecated and no longer maintained (see below) | `@llamaindex/azure` / `AzureCosmosDBMongoDBVectorStore` |

Use the exact identifiers from the selected reference, even when they retain
historical Cosmos/Mongo names. In particular, the LlamaIndex TypeScript Mongo
store is distinct from the **NoSQL** vector store in the same package; the
package name alone does not identify the target service. The current LangChain
Python guide names `langchain-azure-cosmosdb`; do not replace it with an older
`langchain-azure-ai` example.

**Check:** cite the matching row's source and identify whether it is a Microsoft
guide, framework API reference, or framework-owned source implementation.

## 3. Disclose source conflicts and gaps

**Source conflict observed 2026-12-02:** the LangChain Python how-to describes
its Python package as Python-only and suggests a driver fallback for
TypeScript, despite the separately documented LangChain JS/TS integration.
The LlamaIndex Python how-to says its vector store integration is Python-only
and also suggests a TypeScript driver fallback, while Microsoft's hub lists
the TypeScript Mongo store and links its framework-owned implementation.

**LlamaIndex TypeScript source status observed 2026-12-02:** the linked
LlamaIndexTS repository was archived on April 30, 2026 and is read-only. Its
[Azure provider package manifest](https://github.com/run-llama/LlamaIndexTS/blob/ba24377def1b056f7eae066247e9ae1230509164/packages/providers/storage/azure/package.json)
explicitly says the package is "deprecated and no longer maintained."
Retain this historical source route, but do not present it as an actively
maintained integration. This status does not establish that all LlamaIndex
TypeScript integrations are unsupported; ask before proposing an alternative.

For a JS/TS request, explain this documentation mismatch and use the
language-specific row above. Do not infer that the requested integration is
unsupported from a Python walkthrough's scope. Recheck the linked sources
when using them; if they change or disagree about the user's requirement,
report the exact gap rather than resolving it by assumption. Never silently
substitute a driver, framework, or language; ask before proposing a
substitution as the implementation path.

**Check:** preserve the requested stack and disclose any unresolved conflict;
a source implementation is not proof of a working released package/runtime.

## 4. Return a bounded, attributed handoff

Return the requested framework/language, the managed-service target, the
selected official link(s), the package/class identification, and any source
conflict or remaining gap. For LlamaIndex TypeScript, include the archived
repository and deprecated/no-longer-maintained package status in the handoff.
Attribute kit routing to
`documentdb-framework-integrations` and integration details to their linked
Microsoft or framework-owned source, not to an MCP observation.

A documented route does **not** establish package availability, installation
success, runtime compatibility, authentication, service feature support, or
retrieval quality. Keep unverified combinations explicitly unverified.
Do not install packages, configure MCP, provision resources, run diagnostics,
or call a database, embedding provider, or LLM as part of this routing skill.
Discovery of a skill or reference does not authorize those actions.

For separate concerns, link existing [driver guidance](../driver/SKILL.md) for
client reuse, [connection guidance](../connection/SKILL.md) for connection
tuning, and [vector-search guidance](../vector-search/SKILL.md) for native
vector concepts. Do not infer framework index lifecycle, authentication, or
feature parity from those native guides. This skill adds no scaffold,
verification workflow, or executable recipe; follow the existing kit and
user-authorized workflow if implementation or live verification is requested.

**Check:** the response supplies a source-backed route, not a runtime-support
promise. Documentation checks alone do not measure agent routing efficacy or
validate a functioning integration.
