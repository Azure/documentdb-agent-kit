"""Offline source/config contracts, also runnable with stdlib unittest."""

import copy
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[4]
TARGET = "git+https://github.com/microsoft/documentdb-mcp.git"
MANIFESTS = ("mcp.json", "gemini-extension.json")
EXPECTED_ENV = json.loads(
    Path(__file__).with_name("expected-env.json").read_text(encoding="utf-8")
)


def load_server(path):
    return json.loads(path.read_text(encoding="utf-8"))["mcpServers"]["documentdb"]


def check_server(server):
    # Do not freeze extension metadata or unrelated manifest fields.
    assert server["command"] == "npx", "launcher must be npx"
    assert server["args"] == ["-y", TARGET], "launch must select upstream GitHub source"
    assert server["env"] == EXPECTED_ENV, "transport/auth/profile/capability contract changed"


def check_source_description(text):
    assert f"npx -y {TARGET}" in text, "document the actual source command"
    assert "https://github.com/microsoft/documentdb-mcp" in text, "link upstream source"
    assert "npx -y documentdb-mcp-server" not in text, "do not recommend bare npm launch"
    assert not re.search(r"documentdb-mcp-server`? on npm", text), "not an npm distribution claim"
    assert not re.search(
        r"refreshes on every agent restart|updates land automatically on the next agent restart",
        text,
    ), "do not promise a restart update"


class TestMcpLaunchSource(unittest.TestCase):
    def test_claude_marketplace_loads_existing_combined_plugin(self):
        catalog = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        manifest = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
        entry, = [e for e in catalog["plugins"] if e["name"] == "documentdb"]
        self.assertEqual((ROOT / entry["source"]).resolve(), ROOT.resolve())
        self.assertEqual(manifest["name"], entry["name"])
        self.assertGreater(len(list((ROOT / manifest["skills"]).glob("*/SKILL.md"))), 0)
        check_server(load_server(ROOT / manifest["mcpServers"]))

    def test_codex_installs_from_selected_marketplace_revision(self):
        catalog = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
        entry, = [e for e in catalog["plugins"] if e["name"] == "documentdb"]
        # A second URL fetch of `main` silently overrides the ref chosen at marketplace add.
        source = entry["source"]
        self.assertEqual(source["source"], "local")
        self.assertEqual(Path(source["path"]), Path("."))
        manifest = json.loads((ROOT / ".codex-plugin/plugin.json").read_text())
        self.assertEqual(manifest["name"], entry["name"])
        check_server(load_server(ROOT / manifest["mcpServers"]))

    def test_root_manifest(self):
        check_server(load_server(ROOT / "mcp.json"))

    def test_gemini_manifest(self):
        check_server(load_server(ROOT / "gemini-extension.json"))

    def test_manual_setup_launch_agrees(self):
        text = (ROOT / "skills/mcp-setup/SKILL.md").read_text(encoding="utf-8")
        templates = [json.loads(block) for block in re.findall(r"```jsonc\n(.*?)\n```", text, re.S)]
        server = next(template["DocumentDB"] for template in templates if "DocumentDB" in template)
        self.assertEqual(server["command"], "npx")
        self.assertEqual(server["args"], ["-y", TARGET])

    def test_current_source_descriptions(self):
        for path in ("AGENTS.md", "GEMINI.md", "docs/installation/updating.md"):
            with self.subTest(path=path):
                check_source_description((ROOT / path).read_text(encoding="utf-8"))

    def test_bundled_mcp_docs_never_add_a_commit_or_tag_to_the_server_url(self):
        # Only the bundled MCP source is moving. A user-selected kit revision and
        # the separate installer’s optional --mcp-ref are not affected.
        for path in ("AGENTS.md", "GEMINI.md", "docs/installation/updating.md",
                     "docs/installation/plugin-marketplaces.md", "skills/mcp-setup/SKILL.md"):
            with self.subTest(path=path):
                text = (ROOT / path).read_text(encoding="utf-8")
                self.assertIn(TARGET, text)
                self.assertNotIn(TARGET + "#", text)

    def test_update_policy_distinguishes_default_branch_cache_and_optional_installer_pin(self):
        text = (ROOT / "docs/installation/updating.md").read_text(encoding="utf-8")
        for phrase in ("Node.js 20+", "Git", "installs dependencies", "builds the server",
                       "default branch is `main`", "may reuse cached content", "does not guarantee a refresh",
                       "--mcp-ref <ref>", "reviewed commit SHA", "checked-out `HEAD`"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_rejects_bare_package_and_alternate_owner(self):
        for path in MANIFESTS:
            for target in ("documentdb-mcp-server", "github:other-owner/documentdb-mcp",
                           "github:microsoft/documentdb-mcp", TARGET + "#" + "a" * 40,
                           TARGET + "#v0.1.0"):
                with self.subTest(path=path, target=target):
                    server = copy.deepcopy(load_server(ROOT / path))
                    server["args"][1] = target
                    with self.assertRaisesRegex(AssertionError, "upstream GitHub source"):
                        check_server(server)

    def test_rejects_accidental_security_contract_changes(self):
        mutations = {
            "TRANSPORT": "streamable-http",
            "AUTH_REQUIRED": "true",
            "TRUST_LOCAL_STDIO": "false",
            "CONNECTION_PROFILES": "${OTHER_PROFILES}",
            "ENABLE_READ_TOOLS": "false",
            "ENABLE_WRITE_TOOLS": "true",
            "ENABLE_MANAGEMENT_TOOLS": "true",
        }
        for path in MANIFESTS:
            for key, value in mutations.items():
                with self.subTest(path=path, key=key):
                    server = copy.deepcopy(load_server(ROOT / path))
                    server["env"][key] = value
                    with self.assertRaisesRegex(AssertionError, "contract changed"):
                        check_server(server)
            with self.subTest(path=path, key="unexpected permission flag"):
                server = copy.deepcopy(load_server(ROOT / path))
                server["env"]["ALLOW_AGGREGATE_WRITE_STAGES"] = "true"
                with self.assertRaisesRegex(AssertionError, "contract changed"):
                    check_server(server)

    def test_rejects_old_distribution_and_update_claims(self):
        text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        for claim in ("`documentdb-mcp-server` on npm",
                      "refreshes on every agent restart",
                      "updates land automatically on the next agent restart"):
            with self.subTest(claim=claim):
                with self.assertRaises(AssertionError):
                    check_source_description(text + "\n" + claim)


if __name__ == "__main__":
    unittest.main()
