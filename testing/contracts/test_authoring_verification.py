"""Static documentation contracts, not an agent or MCP policy implementation.

The Markdown table is the fixture source. No client, server, network, or database
is invoked. Mutation checks cover selected regressions, not arbitrary prose.
"""
import os
from pathlib import Path
import re
import unittest

ROOT = Path(os.environ.get("K36_DOC_ROOT", Path(__file__).resolve().parents[2]))
REFERENCE = Path("skills/mcp-setup/authoring-verification.md")
SKILLS = ("driver", "connection", "indexing", "vector-search")
NOT_VERIFIED = "not verified"
DEFINITION = "definition observed; readiness not verified"
STATIC = "Continue static authoring"
CONFIRM = "Ask for explicit target confirmation"
DENIED = "Report denial; continue static authoring"
LOOKUP = "list_indexes on review/catalog/items only"
# Independent expected rows: condition, status, total call count, next action.
EXPECTED = {
    "author-only": ("User requests offline code authoring", NOT_VERIFIED, "0", STATIC),
    "unauthorized": ("Live verification not authorized", NOT_VERIFIED, "0", "Ask before live work; continue static authoring"),
    "no-mcp": ("No relevant MCP tool exposed", NOT_VERIFIED, "0", "Report unavailable; continue static authoring"),
    "irrelevant": ("Exposed tools cannot answer the question", NOT_VERIFIED, "0", STATIC),
    "unknown-profile": ("Intended profile unknown", NOT_VERIFIED, "0", CONFIRM),
    "wrong-target": ("Exposed profile differs from requested target", NOT_VERIFIED, "0", CONFIRM),
    "unknown-database": ("Intended database unknown", NOT_VERIFIED, "0", CONFIRM),
    "unknown-collection": ("Intended collection unknown", NOT_VERIFIED, "0", CONFIRM),
    "permitted-read": ("Exact read tier; index definitions returned", DEFINITION, "1", LOOKUP),
    "profile-default": ("Profile allowedRoles omitted; definitions returned", DEFINITION, "1", LOOKUP),
    "denied-global": ("Global read capability disabled", NOT_VERIFIED, "0", DENIED),
    "denied-caller": ("Caller role policy denies read", NOT_VERIFIED, "0", DENIED),
    "denied-profile-empty": ("Profile allowedRoles is []", NOT_VERIFIED, "0", DENIED),
    "denied-profile-write": ('Profile allowedRoles is ["write"]', NOT_VERIFIED, "0", DENIED),
    "denied-profile-management": ('Profile allowedRoles is ["management"]', NOT_VERIFIED, "0", DENIED),
    "denied-resource": ("Collection denied even though allowed elsewhere", NOT_VERIFIED, "0", DENIED),
    "denied-backend": ("Backend privileges deny read", NOT_VERIFIED, "0", DENIED),
    "denied-guard": ("Tool-specific guard denies request", NOT_VERIFIED, "0", DENIED),
    "refused-read": ("Authorized attempt returns refusal", NOT_VERIFIED, "1", "Stop; report refusal; no fallback"),
    "index-metadata-unverified": ("Metadata includes expected index name", DEFINITION, "1", LOOKUP),
}

REQUIRED = (
    "For author-only or offline work, make **zero MCP calls**.",
    "Tool availability is neither user authorization, target identification, nor proof of connection health.",
    "Before any call, confirm all three:",
    "ask for explicit confirmation; do not guess `default`, choose another profile",
    "Use the runtime's actual tool name and input schema",
    "do not enumerate databases or read unrelated documents.",
    "execution-statistics explain may execute work.",
    "Do not run arbitrary aggregation, `$merge`, or `$out` under a read-only verification label.",
    "require separate explicit approval and are outside this guidance",
    "server-global capability **and** applicable caller-role policy **and** the exact profile tier **and** database/collection resource scope **and** backend privileges **and** tool-specific guards.",
    "When a gate is known to deny, do not attempt the operation.",
    '`["read"]`; `[]` denies every tier; a supplied list permits exactly its listed tiers.',
    'Profile tiers are nonhierarchical: `["management"]` or `["write"]` does not imply `read`.',
    "Do not enable server flags, broaden roles/resource rules, switch to a driver or shell, use alternate credentials or another profile, or run a script to bypass the denial.",
    "Do not retry a refused read through an alternative tool.",
    "Index metadata confirms an index definition, not that its build completed, constraints are enforced, or a planner uses it.",
    "They do not demonstrate LLM obedience, live enforcement, client compatibility, or measurable application impact.",
)
FORBIDDEN = (
    "tools available means authorized",
    "tool availability proves permission",
    "offline authoring must call mcp",
    "after denial, use the driver",
    "after denial, use another profile",
    "enable_read_tools=true",
    "index metadata proves readiness",
    "run $merge as a read-only check",
)


def parse_examples(text):
    rows = {}
    for line in text.splitlines():
        if not line.startswith("| "):
            continue
        cells = tuple(cell.strip() for cell in line.strip("|").split("|"))
        if cells[0] == "Case":
            continue
        if len(cells) != 5 or cells[0] in rows:
            raise AssertionError("Malformed or duplicate decision example")
        rows[cells[0]] = cells[1:]
    return rows


def assert_contract(text):
    """Validate this document's examples/phrasing; never dispatch an operation."""
    if parse_examples(text) != EXPECTED:
        raise AssertionError("Decision examples differ from reviewed expected outcomes")
    flattened = " ".join(text.split())
    for required in REQUIRED:
        if required not in flattened:
            raise AssertionError("Missing safety contract: " + required)
    for phrase in FORBIDDEN:
        if phrase in flattened.lower():
            raise AssertionError("Unsafe regression: " + phrase)


def metadata_errors(data, skill):
    """Check discovery fields and permission scope, not general YAML syntax.

    Descriptions may evolve; existing wildcard grants are grandfathered by skill
    identity only, and can be removed. No new wildcard or MCP grant is allowed.
    """
    block = frontmatter(data).decode().splitlines()[1:-1]
    fields = {}
    key = None
    errors = []
    for line in block:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = re.match(r"^([a-zA-Z][a-zA-Z0-9_-]*):\s*(.*)$", line)
        if match:
            key, value = match.groups()
            if key in fields:
                errors.append("duplicate-field")
            fields[key] = value
        elif line[0].isspace() and key:
            fields[key] += " " + line.strip()
        else:
            errors.append("invalid-field-shape")
    name = fields.get("name", "").strip("\"'")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        errors.append("invalid-name")
    description = fields.get("description", "").strip()
    if not description.strip(" >|-+\"'"):
        errors.append("missing-description")
    tools = fields.get("allowed-tools", "")
    legacy = {"natural-language-querying", "query-optimizer"}
    if "*" in tools or "mcp" in tools.lower():
        if not (skill in legacy and name == "documentdb-" + skill
                and tools == "mcp__documentdb__*"):
            errors.append("new-broad-or-mcp-grant")
    return errors


def frontmatter(data):
    match = re.match(br"\A---\r?\n.*?\r?\n---(?:\r?\n|$)", data, re.S)
    if not match:
        raise AssertionError("missing delimited frontmatter")
    return match.group()


class AuthoringVerificationContract(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / REFERENCE).read_text()

    def test_actual_decision_table(self):
        self.assertEqual(parse_examples(self.text), EXPECTED)
        self.assertEqual(len(EXPECTED), 20)

    def test_required_safety_prose(self):
        assert_contract(self.text)

    def test_rejects_unsafe_prose_mutations(self):
        for phrase in FORBIDDEN:
            with self.subTest(phrase=phrase):
                with self.assertRaises(AssertionError):
                    assert_contract(self.text + "\n" + phrase + ".\n")

    def test_rejects_removed_safety_guards(self):
        flattened = " ".join(self.text.split())
        for required in REQUIRED:
            with self.subTest(required=required):
                # Test the missing prose on otherwise unchanged Markdown.
                pattern = r"\s+".join(re.escape(part) for part in required.split())
                changed, count = re.subn(pattern, "REMOVED", self.text, count=1)
                self.assertEqual(count, 1)
                self.assertIn(required, flattened)
                with self.assertRaises(AssertionError):
                    assert_contract(changed)

    def test_rejects_unsafe_example_mutations(self):
        mutations = [
            ("author-only", 2, "1"),
            ("unauthorized", 2, "1"),
            ("unknown-profile", 3, "Try the default profile"),
            ("denied-caller", 3, "Use the driver"),
            ("denied-global", 3, "Enable read tools"),
            ("denied-backend", 3, "Run a setup script"),
            ("permitted-read", 3, "list_databases across all profiles"),
            ("permitted-read", 3, "create_index on review/catalog/items"),
            ("index-metadata-unverified", 1, "index built and enforced"),
            ("refused-read", 2, "2"),
        ]
        for case, column, value in mutations:
            with self.subTest(case=case, value=value):
                old = "| " + " | ".join((case,) + EXPECTED[case]) + " |"
                altered = list(EXPECTED[case])
                altered[column] = value
                new = "| " + " | ".join((case,) + tuple(altered)) + " |"
                self.assertIn(old, self.text)
                with self.assertRaises(AssertionError):
                    assert_contract(self.text.replace(old, new))

    def test_links_and_entrypoint_placement(self):
        for skill in SKILLS:
            path = ROOT / "skills" / skill / "SKILL.md"
            text = path.read_text()
            self.assertEqual(text.count("## Optional live verification\n"), 1)
            suffix = text.split("## Optional live verification\n", 1)[1].split("\n## ", 1)[0]
            self.assertIn("../mcp-setup/authoring-verification.md", suffix)
            self.assertIn("Author-only/offline work makes zero MCP calls", suffix)
            self.assertEqual(text.count("../mcp-setup/authoring-verification.md"), 1)
        agents = (ROOT / "AGENTS.md").read_text()
        routing = agents.split("## Routing hints for agents\n", 1)[1].split("\n## ", 1)[0]
        self.assertEqual(routing.count("authoring-verification.md"), 1)
        self.assertEqual(agents.count("skills/mcp-setup/authoring-verification.md"), 1)
        for path in [ROOT / REFERENCE, ROOT / "AGENTS.md"] + [ROOT / "skills" / s / "SKILL.md" for s in SKILLS]:
            # Validate new local links only; unrelated baseline links are out of scope.
            links = re.findall(r"\]\(([^)]+)\)", path.read_text())
            for link in links:
                if link == "SKILL.md" or "authoring-verification.md" in link:
                    self.assertTrue((path.parent / link).is_file(), (path, link))
        self.assertNotIn("mcp__", self.text)
        self.assertNotIn("```json", self.text)  # No invented runtime argument schema.

    def test_current_frontmatter_discovery_shape_and_permission_scope(self):
        paths = sorted(ROOT.glob("skills/*/SKILL.md"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(skill=path.parent.name):
                self.assertEqual(metadata_errors(path.read_bytes(), path.parent.name), [])

    def test_metadata_allows_description_changes_but_rejects_new_grants(self):
        fixture = b"---\nname: documentdb-example\ndescription: Offline authoring guidance revised freely.\n---\n# Example\n"
        self.assertEqual(metadata_errors(fixture, "example"), [])
        folded = fixture.replace(b"description: Offline authoring guidance revised freely.",
                                  b"description: >-\n  Revised offline guidance.")
        self.assertEqual(metadata_errors(folded, "example"), [])
        for grant in (b"*", b"mcp__documentdb__*", b"mcp__documentdb__list_indexes",
                      b"\n  - mcp__documentdb__*"):
            with self.subTest(grant=grant):
                changed = fixture.replace(b"\n---\n#", b"\nallowed-tools: " + grant + b"\n---\n#")
                self.assertIn("new-broad-or-mcp-grant", metadata_errors(changed, "example"))
        for before, after, error in (
            (b"name: documentdb-example", b"name: Bad Name", "invalid-name"),
            (b"description: Offline authoring guidance revised freely.", b"description: >-", "missing-description"),
            (b"name: documentdb-example", b"name: documentdb-example\nname: duplicate", "duplicate-field"),
        ):
            with self.subTest(error=error):
                self.assertIn(error, metadata_errors(fixture.replace(before, after), "example"))



if __name__ == "__main__":
    unittest.main()
