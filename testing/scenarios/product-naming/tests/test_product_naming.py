"""Offline documentation contracts; run with unittest or the scenario pytest suite.

These check product identity and link destinations, not live service behavior.
No Git history, network, database, or third-party imports are needed here.
"""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[4]
ENGINE = "https://github.com/documentdb/documentdb"
DOCS = "https://learn.microsoft.com/azure/documentdb/"


def links(text):
    return dict(re.findall(r"\[([^\]]+)\]\(([^)]+)\)", text))


def naming_section(agents):
    return agents.split("## Product naming and capacity\n", 1)[1].split("\n## ", 1)[0]


def check_identity(case, agents):
    intro = agents.split("\n\n", 2)[1]
    case.assertIn("Azure DocumentDB (with MongoDB compatibility)", intro)
    case.assertIn("managed Azure service", intro)
    case.assertEqual(links(intro).get("DocumentDB"), ENGINE)
    section = naming_section(agents)
    plain = section.replace("**", "")
    case.assertIn("Azure DocumentDB (with MongoDB compatibility) is the managed Azure service", plain)
    case.assertIn("Azure DocumentDB (2014–2017)", plain)
    case.assertRegex(plain, r"formerly named\s+vCore-based Azure Cosmos DB for MongoDB")
    case.assertRegex(plain, r"distinct from\s+Azure Cosmos DB for MongoDB \(RU\)")
    case.assertRegex(plain, r"Amazon DocumentDB.*AWS")
    case.assertRegex(plain, r"original.*2014[–-]2017.*became Azure Cosmos DB")
    case.assertRegex(plain, r"open-source.*DocumentDB.*not the managed Azure service")
    case.assertIn(DOCS + "overview#naming-and-history", links(section).values())


def check_capacity(case, agents):
    section = naming_section(agents).replace("**", "")
    case.assertRegex(section, r"managed service.*compute.*vCores.*memory.*provisioned storage")
    case.assertRegex(section, r"scal\w* independently")
    case.assertRegex(section, r"no request units \(RUs\)")
    case.assertIn(DOCS + "pricing-explained", links(section).values())


def check_pointer(case, readme, agents):
    targets = [url for url in links(readme).values() if url.startswith("AGENTS.md#")]
    case.assertIn("AGENTS.md#product-naming-and-capacity", targets)
    case.assertIn("## Product naming and capacity\n", agents)


class TestProductNaming(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_managed_service_identity(self):
        check_identity(self, self.agents)

    def test_qualified_current_service_name_in_readme_and_naming_guidance(self):
        canonical = "Azure DocumentDB (with MongoDB compatibility)"
        self.assertIn(canonical, self.readme)
        shortened = self.agents.replace(canonical, "Azure DocumentDB")
        with self.assertRaises(AssertionError):
            check_identity(self, shortened)

    def test_managed_capacity_not_request_units(self):
        check_capacity(self, self.agents)

    def test_readme_routes_to_product_guidance(self):
        check_pointer(self, self.readme, self.agents)

    def test_model_rules_use_current_names_and_reference_destinations(self):
        for name, target in (
            ("model-embed-vs-reference", DOCS),
            ("model-16mb-limit", DOCS + "limitations"),
            ("model-denormalize-reads", DOCS),
        ):
            with self.subTest(rule=name):
                text = (ROOT / "skills" / "data-modeling" / (name + ".md")).read_text(encoding="utf-8")
                why = text.split("## Why it matters", 1)[1].split("\n## ", 1)[0]
                self.assertIn("Azure DocumentDB (with MongoDB compatibility)", why)
                self.assertNotRegex(why, r"Cosmos DB for MongoDB vCore|\bin vCore\b")
                references = links(text.split("## References", 1)[1])
                self.assertIn(target, references.values())
                if target == DOCS:
                    self.assertEqual(references.get("Azure DocumentDB (with MongoDB compatibility) documentation"), DOCS)

    def test_rejects_ru_identity_conflation(self):
        mutated = self.agents.replace("It is distinct from", "It is the same service as", 1)
        self.assertNotEqual(mutated, self.agents)
        with self.assertRaises(AssertionError):
            check_identity(self, mutated)

    def test_rejects_request_unit_capacity(self):
        mutated = self.agents.replace("no request units (RUs)", "provisioned request units (RUs)", 1)
        self.assertNotEqual(mutated, self.agents)
        with self.assertRaises(AssertionError):
            check_capacity(self, mutated)

    def test_rejects_wrong_readme_route(self):
        mutated = self.readme.replace("AGENTS.md#product-naming-and-capacity", "AGENTS.md#routing-hints-for-agents", 1)
        self.assertNotEqual(mutated, self.readme)
        with self.assertRaises(AssertionError):
            check_pointer(self, mutated, self.agents)

    def test_rejects_wrong_canonical_engine(self):
        mutated = self.agents.replace(ENGINE, "https://github.com/microsoft/documentdb", 1)
        self.assertNotEqual(mutated, self.agents)
        with self.assertRaises(AssertionError):
            check_identity(self, mutated)


if __name__ == "__main__":
    unittest.main()
