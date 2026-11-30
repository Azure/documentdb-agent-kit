"""Static connection guidance contracts, not live driver/agent behavior.

Run without dependencies: python3 <this-file>. Also discovered by pytest.
"""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[4]
CONNECTION = "skills/connection/SKILL.md"
DEPLOYMENT = "skills/azure-deployment/SKILL.md"

# Keep endpoint/auth/secret guidance together rather than matching unrelated
# words elsewhere in this long skill. Each clause has a removal mutation below.
REQUIRED = (
    "Select the returned entry by its exact `name`, not its array position.",
    "`Self` targets the individual cluster",
    "`GlobalReadWrite` follows the writable cluster after replica promotion",
    "Both endpoint forms are valid, including `.global.`",
    "does not promise uninterrupted connections during failover",
    "Require exactly one matching entry for the intended endpoint/authentication mode",
    "If it is missing or duplicated, stop and ask",
    "do not fall back to the first entry, another auth mode, or a synthesized hostname",
    "Preserve the returned URI's TLS and retry settings as the starting baseline",
    "Confirm current support for the target deployment before changing retry behavior",
    "A successful connection does not establish retry eligibility or safe replay",
    "false-valued sample is not a platform requirement to disable retries",
    "does not establish managed deduplication guarantees",
    "Pool/timeout tuning below still depends on the workload",
    "Keep certificate and hostname verification enabled; do not bypass validation",
    "**Native authentication (`SCRAM-SHA-256`):**",
    "an approved local secret source",
    "Percent-encode username and password components locally",
    "do not encode the whole URI or double-encode credentials",
    "**Microsoft Entra ID (`MONGODB-OIDC`):** use the URI returned for Entra",
    "documented driver OIDC options",
    "Do not pass a SCRAM password-placeholder URI unchanged to an OIDC client",
    "or substitute a token for that password",
    "Never print completed URIs, passwords, or tokens to stdout, shell traces, logs, or chat",
    "do not save completed URIs in files or commit them",
)
RETRIEVAL = (
    "Select by the returned entry's `name`",
    "not array order",
    "../connection/SKILL.md#select-a-service-returned-uri",
    "captures the response without printing it to a shared terminal or log; disable shell tracing",
    "Microsoft.DocumentDB/mongoClusters/listConnectionStrings/action",
    "Native-auth strings can contain a `<password>` placeholder",
    "percent-encode credential components locally",
    "Entra uses its own returned URI and driver OIDC options",
    "Keep completed URIs, passwords, and tokens out of stdout, shell traces, logs, and chat",
    "<cluster>.global.mongocluster.cosmos.azure.com/",
    "retrywrites=false&maxIdleTimeMS=120000",
)


def normalize(text):
    return " ".join(text.split())


def contract_errors(connection, deployment):
    section = connection.partition("### Select a Service-Returned URI")[2].partition("## Configuration Design")[0]
    retrieval = deployment.partition("## Step 8 — retrieve the connection string")[2].partition("## Step 9")[0]
    errors = [clause for clause in REQUIRED if clause not in normalize(section)]
    errors += [clause for clause in RETRIEVAL if clause not in normalize(retrieval)]
    return errors


class TestConnectionGuidance(unittest.TestCase):
    def setUp(self):
        self.connection = (ROOT / CONNECTION).read_text()
        self.deployment = (ROOT / DEPLOYMENT).read_text()

    def test_current_guidance(self):
        self.assertEqual(contract_errors(self.connection, self.deployment), [])

    def test_each_safety_clause_is_required(self):
        for clause in REQUIRED:
            with self.subTest(clause=clause):
                modified = normalize(self.connection).replace(clause, "REMOVED", 1)
                self.assertNotEqual(modified, normalize(self.connection))
                self.assertIn(clause, contract_errors(modified, self.deployment))
        for clause in RETRIEVAL:
            with self.subTest(retrieval=clause):
                modified = normalize(self.deployment).replace(clause, "REMOVED", 1)
                self.assertNotEqual(modified, normalize(self.deployment))
                self.assertIn(clause, contract_errors(self.connection, modified))

    def test_unsafe_replacements_fail(self):
        mutations = (
            ("not its array position", "using its array position"),
            ("stop and ask", "choose the first entry"),
            ("do not bypass validation", "disable certificate validation"),
            ("does not establish retry eligibility", "establishes retry eligibility"),
            ("Never print completed URIs", "Print completed URIs"),
            ("Do not pass a SCRAM", "Pass a SCRAM"),
        )
        for old, new in mutations:
            with self.subTest(mutation=old):
                self.assertIn(old, self.connection)
                self.assertTrue(contract_errors(self.connection.replace(old, new), self.deployment))

    def test_canonical_local_links_resolve(self):
        self.assertIn("### Select a Service-Returned URI", self.connection)
        self.assertTrue((ROOT / "skills/connection" / "../azure-deployment/SKILL.md").is_file())
        self.assertIn("## Step 8 — retrieve the connection string", self.deployment)


if __name__ == "__main__":
    unittest.main()
