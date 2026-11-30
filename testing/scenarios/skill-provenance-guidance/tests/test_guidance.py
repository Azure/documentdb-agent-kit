"""Offline static contracts on actual docs, not a client/agent detector.

Run directly with Python's stdlib; no pytest fixtures or live services are used.
Set KIT_PROVENANCE_BASE to compare against another explicitly selected baseline.
"""
import os
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[4]
BASE = os.environ.get("KIT_PROVENANCE_BASE", "b19c56b6ef516226d6c66b00782b552a2c4ab1fb")
ATTRIBUTION = b"Part of Azure/documentdb-agent-kit: https://github.com/Azure/documentdb-agent-kit."
GUIDANCE = ["AGENTS.md", "skills/mcp-setup/SKILL.md", "docs/installation/verify.md",
            "docs/installation/skills-only.md", "docs/installation/updating.md"]


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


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

    def test_existing_frontmatter_bytes_and_other_bodies_unchanged(self):
        names = git("ls-tree", "-r", "--name-only", BASE, "skills").decode().splitlines()
        paths = [name for name in names if re.fullmatch(r"skills/[^/]+/SKILL.md", name)]
        self.assertTrue(paths)
        for name in paths:
            with self.subTest(skill=name):
                original = git("show", f"{BASE}:{name}")
                current = (ROOT / name).read_bytes()
                self.assertEqual(frontmatter(current), frontmatter(original))
                if name != "skills/mcp-setup/SKILL.md":
                    self.assertEqual(current.replace(b"\n\n" + ATTRIBUTION, b"", 1), original)

    def test_installers_and_manifests_are_byte_unchanged(self):
        names = git("ls-tree", "-r", "--name-only", BASE).decode().splitlines()
        protected = [name for name in names if name in {"install.sh", "install.ps1", "mcp.json", "gemini-extension.json"}
                     or name.startswith((".claude-plugin/", ".cursor-plugin/", ".codex-plugin/", ".agents/plugins/"))]
        self.assertTrue(protected)
        for name in protected:
            with self.subTest(path=name):
                self.assertEqual((ROOT / name).read_bytes(), git("show", f"{BASE}:{name}"))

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

    def test_helper_rule_change_is_only_narrow_exception(self):
        before = git("show", f"{BASE}:AGENTS.md").decode()
        now = (ROOT / "AGENTS.md").read_text()
        for text in (before, now):
            self.assertIn("1. **Prefer the `find-skills` helper if installed.**", text)
            self.assertIn("3. **If the user declines (or the environment cannot install it),**", text)
        old_route = before.split("### Route B", 1)[1].split("## Skills in this kit", 1)[0]
        new_route = now.split("### Route B", 1)[1].split("## Skills in this kit", 1)[0]
        exception = " (except the narrow already-discoverable/offline case in [Skills and MCP evidence](#skills-and-mcp-evidence))"
        self.assertEqual(new_route.replace(exception, ""), old_route)


if __name__ == "__main__":
    unittest.main(verbosity=2)
