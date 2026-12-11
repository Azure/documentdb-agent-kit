"""Offline documentation contracts; no Docker, database, network, or Git required."""
from pathlib import Path
import re
import shlex
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[4]
LOCAL = ROOT / "skills/local-deployment"
FILES = (
    "SKILL.md", "local-choose-deployment-method.md", "local-connection-config.md",
    "local-docker-compose-setup.md", "local-prod-parity.md",
    "local-sample-data-management.md",
)


def fences(text, language):
    return re.findall(r"^```" + language + r"\n(.*?)^```", text, re.M | re.S)


def compose_errors(config):
    """Validate the actual DB-only example, not a live Compose implementation."""
    service = config["services"]["documentdb"]
    errors = []
    if not all(str(port).startswith("127.0.0.1:") for port in service["ports"]):
        errors.append("public-binding")
    image = service["image"]
    if not re.fullmatch(r"ghcr.io/documentdb/documentdb/documentdb-local:pg\d+-\d+\.\d+\.\d+", image):
        errors.append("unversioned-or-wrong-image")
    env = service["environment"]
    for key, variable in (("USERNAME", "DOCUMENTDB_USERNAME"), ("PASSWORD", "DOCUMENTDB_PASSWORD")):
        if not re.fullmatch(r"\$\{" + variable + r":\?[^}]+\}", str(env.get(key, ""))):
            errors.append("unguarded-" + key.lower())
    if env.get("INIT_DATA") != "false":
        errors.append("implicit-seed")
    if env.get("DOCUMENTDB_USAGE_TELEMETRY") != "false":
        errors.append("telemetry-not-disabled")
    if "container_name" in service:
        errors.append("fixed-container-name")
    mounts = service.get("volumes", [])
    if not any(m.endswith(":/data") for m in mounts):
        errors.append("missing-data-volume")
    for mount in mounts:
        name = mount.split(":")[0]
        declaration = config.get("volumes", {}).get(name)
        if name not in config.get("volumes", {}) or (declaration and declaration.get("name")):
            errors.append("unscoped-volume")
    return errors


def shell_errors(snippet):
    """Check argument structure only: never invoke mongosh."""
    args = shlex.split(snippet.replace("\\\n", " "))
    errors = []
    if args[:2] != ["mongosh", "localhost:10260"]:
        errors.append("wrong-local-example-target")
    if "-p" not in args or args.index("-p") == len(args) - 1 or not args[args.index("-p") + 1].startswith("--"):
        errors.append("password-not-prompted")
    for flag in ("--tls", "--tlsAllowInvalidCertificates", "--authenticationMechanism"):
        if flag not in args:
            errors.append("missing-" + flag)
    if "--authenticationMechanism" in args and args[args.index("--authenticationMechanism") + 1] != "SCRAM-SHA-256":
        errors.append("wrong-auth-mechanism")
    if "${DOCUMENTDB_USERNAME:?Set DOCUMENTDB_USERNAME first}" not in args:
        errors.append("unguarded-username")
    return errors


# Narrow prose regression checks. These cannot prove agent obedience or runtime
# product semantics; sources and human review remain necessary. Whitespace may vary.
CLAUSES = {
    "SKILL.md": {
        "no-auto-start": "Docker being installed is not permission to start a container",
        "explicit-intent": "only after an explicit user request or choice covering that action and target",
        "offline": "For offline authoring, continue without Docker or a database",
        "target-not-port": "ports do not identify products",
    },
    "local-connection-config.md": {
        "allow-tls": "`allowTLS` mode accepts both plain and TLS connections",
        "managed-no-bypass": "Never use certificate bypass for a managed Azure target",
        "encode-components": "percent-encode the username and password **individually**",
        "inspect-not-secret": "`docker inspect` can expose them",
    },
    "local-docker-compose-setup.md": {
        "finite-wait": "Use a finite deadline",
        "failure-states": "stop on **exited**, **dead**, or **unhealthy**",
        "timeout": "report a timeout if the deadline expires",
        "not-up": "Do not poll forever or accept **Up** / an open port as success",
        "ready-banner": "`=== DocumentDB is ready ===`",
        "current-startup": "an old banner does not prove a restarted container is ready",
        "owned-cleanup": "Cleanup requires explicit consent for the **exact owned target**",
        "data-survives": "Removing a container is not deleting its data volume",
    },
    "local-sample-data-management.md": {
        "default-off": "`INIT_DATA` | `false`; `true` loads built-in StoreData once per data volume",
        "legacy-false": "With `INIT_DATA` unset, `SKIP_INIT_DATA=false` **enables** built-in data",
        "custom-order": "custom scripts run first, then StoreData",
        "marker-attempt": "custom-script marker records the **attempt**",
        "failure-no-retry": "restart does not automatically retry the scripts",
        "no-code": "No executable seed implementation is provided here",
        "conflicts": "conflicting unique keys must not be suppressed as successful seeding",
    },
    "local-prod-parity.md": {
        "no-universal-parity": "not complete feature or operational parity",
        "separate-verification": "Managed-only verification is a separate, explicitly authorized activity",
    },
}


def prose_errors(name, text):
    normalized = " ".join(text.split())
    return [label for label, clause in CLAUSES.get(name, {}).items() if clause not in normalized]


class LocalGuidanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {name: (LOCAL / name).read_text() for name in FILES}

    def test_compose_example_parses_and_is_narrow(self):
        snippets = fences(self.docs["local-docker-compose-setup.md"], "yaml")
        self.assertEqual(len(snippets), 1)
        self.assertEqual(compose_errors(yaml.safe_load(snippets[0])), [])

    def test_compose_negative_mutations(self):
        source = fences(self.docs["local-docker-compose-setup.md"], "yaml")[0]
        for before, after, expected in (
            ("127.0.0.1:10260:10260", "10260:10260", "public-binding"),
            ("${DOCUMENTDB_PASSWORD:?DOCUMENTDB_PASSWORD is required}", "hardcoded", "unguarded-password"),
            ("${DOCUMENTDB_USERNAME:?DOCUMENTDB_USERNAME is required}", "user", "unguarded-username"),
            ('INIT_DATA: "false"', 'INIT_DATA: "true"', "implicit-seed"),
            ("- documentdb-data:/data", "- documentdb-data:/elsewhere", "missing-data-volume"),
        ):
            with self.subTest(expected=expected):
                self.assertIn(before, source)
                self.assertIn(expected, compose_errors(yaml.safe_load(source.replace(before, after))))
        # Do not freeze the documented version: future published pins may change.
        changed = yaml.safe_load(source)
        changed["services"]["documentdb"]["image"] = "ghcr.io/documentdb/documentdb/documentdb-local:latest"
        self.assertIn("unversioned-or-wrong-image", compose_errors(changed))
        changed = yaml.safe_load(source)
        changed["services"]["documentdb"]["container_name"] = "shared-db"
        self.assertIn("fixed-container-name", compose_errors(changed))
        changed = yaml.safe_load(source)
        changed["volumes"]["documentdb-data"] = {"name": "shared-data"}
        self.assertIn("unscoped-volume", compose_errors(changed))

    def test_actual_shell_arguments_and_password_prompt(self):
        snippets = fences(self.docs["local-connection-config.md"], "bash")
        self.assertEqual(len(snippets), 1)
        self.assertEqual(shell_errors(snippets[0]), [])
        for before, after, expected in (
            ("-p ", "-p exposed-password ", "password-not-prompted"),
            ("--tls --tlsAllowInvalidCertificates", "--tlsAllowInvalidCertificates", "missing---tls"),
            ("SCRAM-SHA-256", "SCRAM-SHA-1", "wrong-auth-mechanism"),
            ("localhost:10260", "managed.example:10260", "wrong-local-example-target"),
        ):
            with self.subTest(expected=expected):
                self.assertIn(before, snippets[0])
                self.assertIn(expected, shell_errors(snippets[0].replace(before, after)))

    def test_prose_contracts_and_removed_safeguard_mutations(self):
        for name, clauses in CLAUSES.items():
            text = " ".join(self.docs[name].split())
            self.assertEqual(prose_errors(name, text), [], name)
            for label, clause in clauses.items():
                with self.subTest(file=name, safeguard=label):
                    self.assertIn(label, prose_errors(name, text.replace(clause, "UNSAFE MUTATION")))

    def test_discovery_metadata_and_links(self):
        # Full YAML parse; allow future metadata fields and changed descriptions.
        text = self.docs["SKILL.md"]
        metadata = yaml.safe_load(text.split("---", 2)[1])
        self.assertEqual(metadata["name"], "documentdb-local-deployment")
        self.assertTrue(metadata["description"])
        for name, doc in self.docs.items():
            self.assertIn("https://documentdb.io/docs/documentdb-local/", doc)
            for link in re.findall(r"\]\(([^\s)]+)\)", doc):
                if "://" not in link:
                    self.assertTrue((LOCAL / link.split("#")[0]).exists(), (name, link))

    def test_no_executable_seed_or_broad_lifecycle_recipe(self):
        self.assertFalse(fences(self.docs["local-sample-data-management.md"], "javascript"))
        for doc in self.docs.values():
            for code in fences(doc, "bash"):
                self.assertNotRegex(code, r"docker\s+(?:system\s+prune|volume\s+prune|rm)|down\s+-v|while|until")
            self.assertNotIn("Admin100", doc)
            self.assertNotIn("wait-for-port.sh", doc)


if __name__ == "__main__":
    unittest.main(verbosity=2)
