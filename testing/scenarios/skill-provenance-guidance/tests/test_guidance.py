"""Offline static contracts on actual docs, not a client/agent detector.

Run directly with Python's stdlib; no pytest fixtures or live services are used.
No Git executable or history is required, including in a source export.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[4]
ATTRIBUTION = b"Part of Azure/documentdb-agent-kit: https://github.com/Azure/documentdb-agent-kit."
GUIDANCE = ["AGENTS.md", "skills/mcp-setup/SKILL.md", "docs/installation/verify.md",
            "docs/installation/skills-only.md", "docs/installation/updating.md"]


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


def examples(text):
    """Parse only the actual controlled example table, not prose observations."""
    rows = {}
    for line in text.splitlines():
        if not line.startswith("| "):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if cells[0] == "Case":
            continue
        if len(cells) != 8:
            raise AssertionError("example table must keep eight evidence slots")
        rows[cells[0]] = cells[1:]
    return rows


def example_errors(rows):
    """Static safety invariants for these controlled reports, not runtime inference."""
    errors = []
    for case, (_, skills, revision, tools, target, read, action) in rows.items():
        # Every supplied example has sufficient offline guidance or no evidence
        # warranting installation; the examples never contain an install request.
        if not action.startswith("none"):
            errors.append((case, "unsupported-install"))
        if revision.startswith("verified") and case != "read-verified":
            errors.append((case, "unsupported-revision"))
        if read.startswith("verified") and (target != "confirmed" or tools != "exposed"):
            errors.append((case, "authority-conflation"))
        if case in {"mcp-unknown-target", "mcp-wrong-target"} and read != "not attempted":
            errors.append((case, "unconfirmed-target-call"))
        if case == "read-denied" and read != "denied":
            errors.append((case, "denial-hidden"))
        if case in {"checkout-inactive", "stale-marker"} and not skills.startswith("none confirmed"):
            errors.append((case, "activation-conflation"))
    return errors


def policy_errors(text):
    """Required safety clauses in the authored verification policy."""
    normalized = " ".join(text.split())
    contracts = {
        "current-client-first": r"Start with the current client's effective supported skill catalog or a known relevant `SKILL.md`",
        "bounded-inspection": r"Do not recursively sweep a user's home directory, read secret-bearing MCP configuration",
        "no-inferred-version": r"Missing metadata means version unknown, not Kit missing",
        "no-unneeded-install": r"If the relevant skills already meet the task, use them; do not recommend install or update",
        "offline-no-probe": r"Do not start a server or automatically probe it merely to report presence",
        "explicit-setup": r"only after an explicit request or choice; do not automatically rewrite configs",
        "target-gate": r"Unknown or wrong target: do not call",
        "denial-no-bypass": r"Denied: stop that operation; do not bypass via another profile, shell, or driver",
        "no-health-certificate": r"not general health, index readiness, or write permission",
    }
    return [name for name, pattern in contracts.items() if not re.search(pattern, normalized)]


class GuidanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.verify = (ROOT / "docs/installation/verify.md").read_text()
        cls.rows = examples(cls.verify)

    def test_all_current_skill_bodies_have_one_attribution_below_h1(self):
        paths = sorted(ROOT.glob("skills/*/SKILL.md"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(skill=path.parent.name):
                data = path.read_bytes()
                self.assertEqual(data.count(ATTRIBUTION), 1)
                self.assertNotIn(ATTRIBUTION, frontmatter(data))
                self.assertRegex(data[len(frontmatter(data)):], br"\A\s*# [^\n]+\n\n" + re.escape(ATTRIBUTION))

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

    def test_documented_layouts_match_installer_source_not_execution(self):
        bash = (ROOT / "install.sh").read_text()
        powershell = (ROOT / "install.ps1").read_text()
        self.assertIn('name="$(basename "$skill_dir")"', bash)
        self.assertIn('ln -s "$skill_dir" "$link"', bash)
        self.assertIn('$name = $skillDir.Name', powershell)
        self.assertIn('Copy-Item -Recurse -Force -Path $skillDir.FullName -Destination $link', powershell)
        for token in ("`connection/`", "`documentdb-connection/`", "**copies**", "symlinks"):
            self.assertIn(token, self.verify)

    def test_controlled_example_coverage_and_safety(self):
        expected = {"basename-link", "name-folder", "windows-copy", "relevant-partial",
                    "mixed-duplicates", "old-no-stamp", "checkout-inactive", "stale-marker",
                    "path-unreadable", "mcp-unknown-target", "mcp-wrong-target", "read-denied", "read-verified"}
        self.assertEqual(set(self.rows), expected)
        self.assertEqual(example_errors(self.rows), [])
        for name in ("basename-link", "name-folder", "windows-copy", "relevant-partial", "old-no-stamp"):
            self.assertEqual(self.rows[name][2], "unknown")
            self.assertEqual(self.rows[name][3:6], ["not exposed", "unknown", "not attempted"])
        self.assertIn("mixed", self.rows["mixed-duplicates"][2])
        self.assertIn("evidence unavailable", self.rows["path-unreadable"][1])

    def test_negative_example_mutations_are_rejected(self):
        # Mutate actual authored rows: tests must reject unsupported claims.
        for index, value, category in [(2, "verified release 9.9", "unsupported-revision"),
                                       (6, "install the Kit", "unsupported-install"),
                                       (5, "verified all access", "authority-conflation")]:
            with self.subTest(category=category):
                rows = {key: values.copy() for key, values in self.rows.items()}
                rows["old-no-stamp"][index] = value
                self.assertIn(("old-no-stamp", category), example_errors(rows))

    def test_actual_prose_has_safety_gates(self):
        self.assertEqual(policy_errors(self.verify), [])
        for source in GUIDANCE:
            text = (ROOT / source).read_text()
            self.assertIn("unknown", text)
            self.assertRegex(text.lower(), r"explicit(?:ly)? (?:user )?(?:request|setup|requests)")

    def test_negative_policy_mutations_are_rejected(self):
        mutations = [("do not recommend install\nor update", "recommend install or update", "no-unneeded-install"),
                     ("Unknown or wrong target: do not call", "Unknown target: call anyway", "target-gate"),
                     ("not general health, index\nreadiness, or write permission", "proof of all access", "no-health-certificate")]
        for before, after, gate in mutations:
            with self.subTest(gate=gate):
                self.assertIn(before, self.verify)
                self.assertIn(gate, policy_errors(self.verify.replace(before, after)))

    def test_local_links_and_added_anchor_resolve(self):
        # Markdown links in changed guidance, allowing existing external URLs.
        for source in GUIDANCE:
            text = (ROOT / source).read_text()
            for link in re.findall(r"\]\(([^\s)]+)\)", text):
                if "://" in link:
                    continue
                path, _, fragment = link.partition("#")
                target = (ROOT / source).parent / path if path else ROOT / source
                with self.subTest(source=source, link=link):
                    self.assertTrue(target.exists(), str(target))
                    if fragment == "skills-and-mcp-evidence":
                        self.assertIn("## Skills and MCP evidence", target.read_text())

    def test_helper_policy_and_narrow_offline_exception(self):
        text = (ROOT / "AGENTS.md").read_text()
        route = text.split("### Route B", 1)[1].split("\n## ", 1)[0]
        for required in (
            "**Prefer the `find-skills` helper if installed.**",
            "If present, call `find-skills` with the user's task",
            "**If `find-skills` is not installed, ask the user once whether to install it**",
            "Wait for an answer.",
            "**If the user declines (or the environment cannot install it),**",
            "fall back to the manual routing flow",
            "[Skills and MCP evidence](#skills-and-mcp-evidence)",
        ):
            self.assertIn(required, route)
        evidence = text.split("## Skills and MCP evidence\n", 1)[1].split("\n## ", 1)[0]
        flattened = " ".join(evidence.split())
        self.assertIn("For offline/text authoring, do not interrupt that work to install `find-skills`, the Kit, or MCP", flattened)
        self.assertIn("The other `find-skills` routing rules above remain unchanged.", flattened)


if __name__ == "__main__":
    unittest.main(verbosity=2)
