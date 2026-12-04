"""Static mode/routing contracts, not a model obedience or IaC execution test.

Run without dependencies: python3 <this-file>. Also discovered by pytest.
"""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[4]
DEPLOYMENT = "skills/azure-deployment/SKILL.md"
REQUIRED = (
    "Choose **author-only** or **deploy** from the user's request before any preflight",
    "A request for IaC/files/a plan is **author-only**, not permission to deploy",
    "execution intent is unclear, ask; meanwhile stay author-only",
    "Skip Step 0 and all execution steps",
    "write placeholder infrastructure/parameter files and a README, then stop",
    "Missing tools, login, subscription, or network access must not block file authoring",
    "Do not run Azure login, subscription selection/switching, provider registration, resource/firewall/role writes, credential retrieval, deploy scripts, or any other cloud calls",
    "Do not run what-if, Terraform init/plan/apply, tool installation/upgrade, or azd",
    "Do not silently fix the environment or prompt to install routing helpers",
    "Leave subscription, resource group, region, and secrets as required placeholders",
    "Generating a deploy script does not authorize running it",
    "resources are billable if the user later chooses to deploy",
    "Choose Bicep, Azure CLI, Terraform, or portal using the Step 5 table **before** checking tools",
    "Confirm the intended subscription, resource group, region, resource changes, and costs before executing writes",
    "does not waive the later input, secret-handling, firewall, or teardown confirmations",
    "What-if is a cloud operation, not offline validation: obtain separate approval",
    "An existing login or resource group is not approval for what-if",
)
PREFLIGHT = (
    "local versions (read-only); do not require every tool for every path",
    "`az version`; `az bicep version`",
    "`az extension show --name documentdb`",
    "Azure CLI 2.75.0 or later",
    "`terraform -version`; `az version` only if using Azure CLI authentication",
    "Portal | No local CLI prerequisites",
    "Report missing tools or incompatible versions and ask before any installation or upgrade",
    "Never use `check || install`, auto-upgrade, or silently fix it in place",
    "not a blanket requirement for Bicep-only or portal authoring",
    "Do not run Terraform init/plan/apply as a version check",
    "obtain approval before doing it; do not automatically repair failures",
    "Missing permissions mean stop and ask the authorized operator, not grant roles",
    "obtain explicit approval before running them; never run them in author-only mode",
)
ROUTING = (
    "**Author-only exception:**",
    "choose author-only before any preflight",
    "If `find-skills` is absent, bypass it without an installation prompt",
    "does not change the helper installation policy for other requests",
    "If `find-skills` is not installed, ask the user once whether to install it",
)


def normalize(text):
    return " ".join(text.split())


def contract_errors(deployment, agents, catalog):
    mode = deployment.partition("## Choose mode before Step 0")[2].partition("## Step 0 —")[0]
    preflight = deployment.partition("## Step 0 — deploy-mode prerequisites only")[2].partition("## Step 0.5")[0]
    errors = [clause for clause in REQUIRED if clause not in normalize(mode)]
    errors += [clause for clause in PREFLIGHT if clause not in normalize(preflight)]
    errors += [clause for clause in ROUTING if clause not in normalize(agents)]
    if "Author-only IaC/placeholder files without preflight or cloud calls" not in catalog:
        errors.append("catalog author-only route")
    if "do not execute Steps 6–10" not in deployment:
        errors.append("Step 5 author-only gate")
    return errors


class TestAuthorOnlyGuidance(unittest.TestCase):
    def setUp(self):
        self.docs = [(ROOT / path).read_text() for path in (DEPLOYMENT, "AGENTS.md", "docs/SKILLS.md")]

    def test_current_guidance(self):
        self.assertEqual(contract_errors(*self.docs), [])
        deployment = self.docs[0]
        self.assertLess(deployment.index("## Choose mode"), deployment.index("## Step 0 —"))
        self.assertNotIn("fix it in place and re-run", deployment)
        self.assertNotIn("preflight checks (run before anything else)", deployment)

    def test_each_safety_clause_is_required(self):
        for index, clauses in ((0, REQUIRED + PREFLIGHT), (1, ROUTING)):
            for clause in clauses:
                with self.subTest(clause=clause):
                    modified = [normalize(doc) for doc in self.docs]
                    self.assertIn(clause, modified[index])
                    modified[index] = modified[index].replace(clause, "REMOVED", 1)
                    self.assertIn(clause, contract_errors(*modified))

    def test_unsafe_replacements_fail(self):
        for old, new in (
            ("Skip Step 0", "Run Step 0"),
            ("Do not run what-if", "Run what-if"),
            ("obtain separate approval", "use the existing login"),
            ("ask before any installation", "proceed with any installation"),
            ("not grant roles", "grant roles automatically"),
        ):
            with self.subTest(mutation=old):
                self.assertIn(old, self.docs[0])
                self.assertTrue(contract_errors(self.docs[0].replace(old, new), *self.docs[1:]))

    def test_write_and_teardown_gates_remain(self):
        for text in (
            "Always list and confirm",
            "user has explicitly picked (a) or (b)",
            "Never hardcode `adminPassword`",
            "Confirm with the user before running",
            "Only after explicit approval to install or upgrade the extension",
        ):
            self.assertIn(text, self.docs[0])

    def test_routing_links_resolve(self):
        for doc in self.docs[1:]:
            self.assertIn("SKILL.md#choose-mode-before-step-0", doc)
        self.assertTrue((ROOT / DEPLOYMENT).is_file())


if __name__ == "__main__":
    unittest.main()
