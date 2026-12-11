"""Static connection guidance contracts, not live driver/agent behavior.

Run without dependencies: python3 <this-file>. Also discovered by pytest.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[4]
CONNECTION = "skills/connection/SKILL.md"
DEPLOYMENT = "skills/azure-deployment/SKILL.md"

# Keep endpoint/auth/secret guidance together rather than matching unrelated
# words elsewhere in this long skill. Each clause has a removal mutation below.
REQUIRED = (
    "Select the returned entry by its exact `name`, not its array position.",
    "`Self` targets the individual cluster",
    "`GlobalReadWrite` points to the primary endpoint, which accepts both reads and writes",
    "Both endpoint forms are valid, including `.global.`",
    "does not promise uninterrupted connections during failover",
    "Require exactly one matching entry for the intended endpoint/authentication mode",
    "If it is missing or duplicated, stop and ask",
    "do not fall back to the first entry, another auth mode, or a synthesized hostname",
    "Preserve the returned URI's TLS and retry settings; these examples keep `retrywrites=false`",
    "A successful connection does not establish safe application-level replay of an ambiguous write",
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


# Scope these editorial guards to the URI-selection paragraph. TLS requirements
# and unrelated retry guidance elsewhere in the skill are not this contract.
UNSUPPORTED_CLAIMS = (
    r"\b(?:requires?|required|mandatory|must|unsupported|not supported)\b",
    r"\b(?:optional|optionality|not a (?:platform|service) requirement)\b",
    r"\b(?:harmless|ignored|ignores?|safe to enable)\b",
    r"\b(?:causes?|fails?|errors?|rejects?)\b",
    r"\b(?:retry eligibility|deduplication)\b",
    r"tutorial-nodejs-mongoose|why-keep-retrywritesfalse",
)


def fenced_examples(text):
    return re.findall(r"```[^\n]*\n(.*?)```", text, flags=re.DOTALL)


def normalize(text):
    return " ".join(text.split())


def contract_errors(connection, deployment):
    section = connection.partition("### Select a Service-Returned URI")[2].partition("## Configuration Design")[0]
    retrieval = deployment.partition("## Step 8 — retrieve the connection string")[2].partition("## Step 9")[0]
    errors = [clause for clause in REQUIRED if clause not in normalize(section)]
    errors += [clause for clause in RETRIEVAL if clause not in normalize(retrieval)]
    sample_paragraph = normalize(section.partition("- Preserve the returned URI's")[2].partition("### TLS Is Required")[0])
    errors += [f"unsupported retry claim: {pattern}" for pattern in UNSUPPORTED_CLAIMS
               if re.search(pattern, sample_paragraph, flags=re.IGNORECASE)]
    # Independently guard the executable examples: keeping a prose mention of
    # false must not mask a deleted option or a false-to-true code regression.
    for label, text, expected in (("connection", connection, 4), ("deployment", retrieval, 1)):
        settings = re.findall(r"\bretrywrites\s*[:=]\s*(true|false)\b",
                              "\n".join(fenced_examples(text)), flags=re.IGNORECASE)
        if settings != ["false"] * expected:
            errors.append(f"{label}: preserve {expected} explicit false-valued example settings")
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
            ("does not establish safe", "establishes safe"),
            ("Never print completed URIs", "Print completed URIs"),
            ("Do not pass a SCRAM", "Pass a SCRAM"),
        )
        for old, new in mutations:
            with self.subTest(mutation=old):
                self.assertIn(old, self.connection)
                self.assertTrue(contract_errors(self.connection.replace(old, new), self.deployment))

    def test_false_example_settings_cannot_be_removed_or_enabled(self):
        for label, source in (("connection", self.connection), ("deployment", self.deployment)):
            count = 0
            for fence in re.finditer(r"```[^\n]*\n(.*?)```", source, flags=re.DOTALL):
                for setting in re.finditer(r"\bretrywrites\s*[:=]\s*false\b", fence[1], flags=re.IGNORECASE):
                    count += 1
                    start, end = fence.start(1) + setting.start(), fence.start(1) + setting.end()
                    for replacement in ("", setting[0].replace("false", "true")):
                        with self.subTest(source=label, setting=count, replacement=replacement):
                            changed = source[:start] + replacement + source[end:]
                            connection, deployment = ((changed, self.deployment) if label == "connection"
                                                      else (self.connection, changed))
                            self.assertTrue(contract_errors(connection, deployment))
            self.assertEqual(count, 4 if label == "connection" else 1)

    def test_added_service_claims_fail_even_with_required_guidance_intact(self):
        claims = (
            "Azure DocumentDB requires retryWrites=false.",
            "retryWrites=false is mandatory for every connection.",
            "Retryable writes are unsupported by the service.",
            "The false-valued sample is not a platform requirement to disable retries.",
            "retryWrites=false is not a service requirement.",
            "The setting is optional for Azure DocumentDB.",
            "retryWrites=true is harmless.",
            "The service ignores retryWrites=true.",
            "retryWrites=true causes a connection error.",
            "A successful connection proves retry eligibility and deduplication.",
            "See https://learn.microsoft.com/azure/documentdb/tutorial-nodejs-mongoose#why-keep-retrywritesfalse.",
        )
        for claim in claims:
            with self.subTest(claim=claim):
                modified = self.connection.replace("### TLS Is Required", claim + "\n\n### TLS Is Required", 1)
                self.assertTrue(any(error.startswith("unsupported retry claim:")
                                    for error in contract_errors(modified, self.deployment)))

    def test_current_main_tuning_and_verification_survive(self):
        # These clauses were added by the merged connection review, not by this
        # older branch. Its reconciliation must not erase the diagnostic path.
        for clause in (
            "**Illustrative values, not presets:**",
            "up to two monitoring connections per server",
            "at most 106 sockets, versus 306",
            "inactivity with `minPoolSize=0` in 6.18.0",
            "Use an existing, authorized Azure CLI session",
            "don't initiate interactive sign-in or extension installation",
            "These management permissions do not grant database access",
            "don't enable public access to bypass failures",
            "don't blindly replay increments, inserts, or other non-idempotent work",
            "Replica data is asynchronously replicated and can be stale",
            "## Verify before and after tuning",
            "constructing `MongoClient` alone does not prove connectivity",
        ):
            with self.subTest(clause=clause):
                self.assertIn(clause, normalize(self.connection))
        self.assertIn('CLUSTER_JSON="$(az documentdb mongocluster show', self.connection)
        self.assertIn('CONNECTION_STRINGS_JSON="$(az documentdb mongocluster list-connection-strings',
                      self.connection)
        self.assertIn("await client.db('admin').command({ connectionStatus: 1 })", self.connection)
        self.assertIn("console.log('DOCUMENTDB_CONNECTION_OK')", self.connection)
        self.assertIn("await client.close();", self.connection)

    def test_canonical_local_links_resolve(self):
        self.assertIn("### Select a Service-Returned URI", self.connection)
        self.assertTrue((ROOT / "skills/connection" / "../azure-deployment/SKILL.md").is_file())
        self.assertIn("## Step 8 — retrieve the connection string", self.deployment)


if __name__ == "__main__":
    unittest.main()
