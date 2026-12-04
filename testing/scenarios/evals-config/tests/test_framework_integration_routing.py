"""Offline documentation contracts, not framework runtime or agent-efficacy tests.

Lives in evals-config so the existing hosted infrastructure-free job collects
it. Reads only repository text; no framework imports, installs, network,
credentials, model calls, or container fixtures.
"""

import re
from urllib.parse import urlparse

import pytest
import yaml

import kit

pytestmark = pytest.mark.evalsconfig

SKILL = kit.REPO_DIR / "skills" / "framework-integrations" / "SKILL.md"
HUB = "https://learn.microsoft.com/en-us/azure/documentdb/ai-frameworks"
ROUTES = [
    (
        "LangChain — Python",
        "langchain-azure-cosmosdb",
        "AzureDocumentDBVectorSearch",
        [
            "https://learn.microsoft.com/en-us/azure/documentdb/build-rag-applications",
            "https://reference.langchain.com/python/langchain-azure-cosmosdb/"
            "_vectorstore_documentdb/AzureDocumentDBVectorSearch",
        ],
    ),
    (
        "LangChain — JavaScript / TypeScript",
        "@langchain/azure-cosmosdb",
        "AzureDocumentDBVectorStore",
        [
            "https://docs.langchain.com/oss/javascript/integrations/vectorstores/azure_documentdb",
            "https://learn.microsoft.com/en-us/azure/documentdb/quickstart-agent-nodejs",
        ],
    ),
    (
        "LlamaIndex — Python",
        "llama-index-vector-stores-azurecosmosmongo",
        "AzureCosmosDBMongoDBVectorSearch",
        ["https://learn.microsoft.com/en-us/azure/documentdb/query-knowledge-base"],
    ),
    (
        "LlamaIndex — TypeScript",
        "@llamaindex/azure",
        "AzureCosmosDBMongoDBVectorStore",
        ["https://github.com/run-llama/LlamaIndexTS/tree/main/packages/providers/storage/azure"],
    ),
]


def _text():
    return SKILL.read_text(encoding="utf-8")


def _prose():
    # Ignore wrapping/emphasis so harmless formatting edits do not break guards.
    return " ".join(_text().replace("**", "").split())


def _links(text):
    return re.findall(r"\[[^\]]+\]\(([^)]+)\)", text)


def test_skill_preserves_kit_attribution_without_tool_grants():
    attribution = "Part of Azure/documentdb-agent-kit: https://github.com/Azure/documentdb-agent-kit."
    text = _text()
    assert text.count(attribution) == 1
    assert f"# Framework integration routing — Azure DocumentDB (with MongoDB compatibility)\n\n{attribution}" in text
    frontmatter = yaml.safe_load(text.split("---", 2)[1])
    assert set(frontmatter) == {"name", "description", "license"}


def test_discoverable_frontmatter_names_only_explicit_framework_triggers():
    frontmatter = yaml.safe_load(_text().split("---", 2)[1])
    assert frontmatter["name"] == "documentdb-framework-integrations"
    description = frontmatter["description"]
    for term in ("explicitly names", "LangChain", "LlamaIndex", "Python",
                 "JavaScript/TypeScript", "managed Azure DocumentDB (with MongoDB compatibility)"):
        assert term in description
    assert "Not a generic RAG, agent, or MCP setup skill" in description
    for other in (kit.REPO_DIR / "skills").glob("*/SKILL.md"):
        if other != SKILL:
            match = re.search(r"(?m)^name:\s*(.+)$", other.read_text(encoding="utf-8"))
            assert match and match.group(1).strip() != frontmatter["name"]


@pytest.mark.parametrize("label,package,symbol,urls", ROUTES, ids=[r[0] for r in ROUTES])
def test_each_framework_language_row_has_its_own_official_sources(label, package, symbol, urls):
    rows = [line for line in _text().splitlines() if line.startswith(f"| {label} |")]
    assert len(rows) == 1, f"missing or duplicate route: {label}"
    assert f"`{package}`" in rows[0]
    assert f"`{symbol}`" in rows[0]
    assert _links(rows[0]) == urls


def test_exact_route_set_and_managed_documentdb_sources():
    rows = re.findall(r"^\| ((?:LangChain|LlamaIndex) — [^|]+) \|", _text(), re.MULTILINE)
    assert rows == [r[0] for r in ROUTES]
    links = _links(_text())
    assert HUB in links
    for link in links:
        parsed = urlparse(link)
        if parsed.netloc == "learn.microsoft.com":
            assert parsed.path.startswith("/en-us/azure/documentdb/")
    ts_row = next(line for line in _text().splitlines() if line.startswith("| LlamaIndex — TypeScript |"))
    assert "framework-owned" in ts_row and "not a Microsoft TypeScript walkthrough" in ts_row


@pytest.mark.parametrize("target", [
    "open-source/local DocumentDB", "Azure Cosmos DB for MongoDB (RU-based)",
    "Azure Cosmos DB for NoSQL", "MongoDB Atlas", "Amazon DocumentDB",
])
def test_other_products_are_excluded_not_silently_equated(target):
    scope = _prose().split("Do not treat", 1)[1].split("If the product", 1)[0]
    assert target in scope
    assert "as equivalent targets" in scope


def test_ambiguity_conflict_and_no_silent_fallback_contracts():
    prose = _prose()
    for contract in (
        "If the product or language is ambiguous, ask before choosing a route",
        "Preserve the user's requested framework and language",
        "LangChain Python how-to describes its Python package as Python-only",
        "separately documented LangChain JS/TS integration",
        "LlamaIndex Python how-to says its vector store integration is Python-only",
        "Microsoft's hub lists the TypeScript Mongo store",
        "Do not infer that the requested integration is unsupported from a Python walkthrough's scope",
        "Never silently substitute a driver, framework, or language",
        "ask before proposing a substitution as the implementation path",
        "LangGraph checkpoint/state persistence is not vector retrieval",
        "Mongo store is distinct from the NoSQL vector store in the same package",
    ):
        assert contract in prose


def test_llamaindex_ts_discloses_archived_deprecated_source_in_route_and_handoff():
    row = next(line for line in _text().splitlines() if line.startswith("| LlamaIndex — TypeScript |"))
    assert "historical, archived framework-owned" in row
    assert "deprecated and no longer maintained" in row
    for contract in (
        "LlamaIndex TypeScript source status observed 2026-12-02",
        "LlamaIndexTS repository was archived on April 30, 2026 and is read-only",
        'explicitly says the package is "deprecated and no longer maintained."',
        "do not present it as an actively maintained integration",
        "This status does not establish that all LlamaIndex TypeScript integrations are unsupported",
        "ask before proposing an alternative",
        "For LlamaIndex TypeScript, include the archived repository and "
        "deprecated/no-longer-maintained package status in the handoff",
    ):
        assert contract in _prose()
    assert (
        "https://github.com/run-llama/LlamaIndexTS/blob/"
        "ba24377def1b056f7eae066247e9ae1230509164/packages/providers/storage/azure/package.json"
    ) in _links(_text())


def test_identification_does_not_claim_install_runtime_or_live_verification():
    prose = _prose()
    for contract in (
        "identification only",
        "not installation instructions, version pins, or a tested support matrix",
        "A documented route does not establish package availability, installation success, "
        "runtime compatibility, authentication, service feature support, or retrieval quality",
        "Keep unverified combinations explicitly unverified",
        "Do not install packages, configure MCP, provision resources, run diagnostics, "
        "or call a database, embedding provider, or LLM as part of this routing skill",
        "Discovery of a skill or reference does not authorize those actions",
        "Documentation checks alone do not measure agent routing efficacy",
        "not to an MCP observation",
    ):
        assert contract in prose
    assert "```" not in _text(), "routing-only skill must not grow executable recipes"
    assert not re.search(r"\b(?:pip|npm|pnpm|yarn|uv) (?:install|add)\b", _text())
    assert sorted(p.name for p in SKILL.parent.iterdir()) == ["SKILL.md"]


def test_local_handoffs_resolve_without_replacing_native_semantics():
    links = _links(_text())
    for relative in ("../driver/SKILL.md", "../connection/SKILL.md", "../vector-search/SKILL.md"):
        assert relative in links
    for link in links:
        if not urlparse(link).scheme:
            assert (SKILL.parent / link).resolve().is_file(), link
    assert "Do not infer framework index lifecycle, authentication, or feature parity" in _prose()


def test_catalogs_link_skill_and_prioritize_named_framework_over_generic_rag():
    agents = (kit.REPO_DIR / "AGENTS.md").read_text(encoding="utf-8")
    catalog = (kit.REPO_DIR / "docs" / "SKILLS.md").read_text(encoding="utf-8")
    assert "(skills/framework-integrations/SKILL.md)" in agents
    assert "(../skills/framework-integrations/SKILL.md)" in catalog
    hints = agents.split("## Routing hints for agents", 1)[1].split("## Cross-tool", 1)[0]
    named = "Explicit LangChain / LlamaIndex integration request"
    assert hints.index(named) < hints.index("Adding vector search to a RAG app")
    assert "select its framework route first" in hints
    assert "`documentdb-framework-integrations`" in hints
    assert "`documentdb-vector-search`" in hints
