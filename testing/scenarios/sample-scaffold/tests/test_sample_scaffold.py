"""Offline snippet execution and static contract fixtures, not agent efficacy tests."""
import ast
import contextlib
import io
from pathlib import Path
import re
import types
import unittest

ROOT = Path(__file__).resolve().parents[4]
SKILL = ROOT / "skills/sample-scaffold/SKILL.md"
REFERENCE = SKILL.with_name("sample-config-and-readme.md")
TEXT = REFERENCE.read_text()


def fence(language):
    blocks = re.findall(rf"^```{language}\n(.*?)^```", TEXT, re.M | re.S)
    assert len(blocks) == 1
    return blocks[0]


def parse_example(text):
    """Only the example's simple KEY=value subset, not a dotenv implementation."""
    result = {}
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        key, value = line.split("=", 1)
        assert re.fullmatch(r"[A-Z][A-Z0-9_]*", key) and key not in result
        result[key] = value
    return result


def env_reads(source):
    """Fixture-only AST inspection: literal os.getenv/environ.get/subscript reads.

    Not a general env linter: aliases, computed keys and helpers need manual review.
    """
    keys = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and ast.unparse(node.func) in (
            "os.getenv", "os.environ.get"
        ):
            assert isinstance(node.args[0], ast.Constant)
            keys.add(node.args[0].value)
        elif isinstance(node, ast.Subscript) and ast.unparse(node.value) == "os.environ":
            assert isinstance(node.slice, ast.Constant)
            keys.add(node.slice.value)
    return keys


def inventory_errors(app_keys, example_keys, readme_keys, consumers):
    """Static set contract on supplied inventories; does not discover real consumers."""
    return (app_keys - example_keys) | (example_keys - readme_keys) | {
        key for key in example_keys if not consumers.get(key)
    }


def execute_excerpt(source, values, file_values=None):
    """Execute the actual fenced excerpt with an AST gate and no real imports/I/O."""
    tree = ast.parse(source)
    allowed = (
        ast.Module, ast.Import, ast.ImportFrom, ast.alias, ast.Expr, ast.Call,
        ast.Name, ast.Constant, ast.keyword, ast.Attribute, ast.Assign, ast.Store,
        ast.Load, ast.If, ast.UnaryOp, ast.Not, ast.BoolOp, ast.Or, ast.Raise,
        ast.Subscript,
    )
    calls = {"load_dotenv", "os.environ.get", "os.getenv", "uri.strip",
             "database_name.strip", "ValueError", "MongoClient"}
    for node in ast.walk(tree):
        assert isinstance(node, allowed), type(node).__name__
        if isinstance(node, ast.Call):
            assert ast.unparse(node.func) in calls
        if isinstance(node, ast.Attribute):
            assert not node.attr.startswith("_")
    environment = dict(values)
    events = []

    def load_dotenv(path, override):
        events.append(("load", path, override))
        assert path == ".env" and override is False
        for key, value in (file_values or {}).items():
            environment.setdefault(key, value)

    def factory(uri):
        events.append(("client", uri))
        return {environment.get("DATABASE_NAME"): "mock-db"}

    modules = {
        "os": types.SimpleNamespace(environ=environment, getenv=environment.get),
        "dotenv": types.SimpleNamespace(load_dotenv=load_dotenv),
        "pymongo": types.SimpleNamespace(MongoClient=factory),
    }

    def mock_import(name, *args):
        assert name in modules
        return modules[name]

    namespace = {"__builtins__": {"__import__": mock_import, "ValueError": ValueError}}
    output, error = io.StringIO(), None
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        try:
            exec(compile(tree, str(REFERENCE), "exec"), namespace)
        except ValueError as exc:
            error = str(exc)
    return events, output.getvalue(), error


class TestSampleScaffold(unittest.TestCase):
    def test_blank_example_matches_reads_and_readme(self):
        example = parse_example(fence("dotenv"))
        self.assertEqual(example, {"DOCUMENTDB_URI": "", "DATABASE_NAME": ""})
        self.assertEqual(env_reads(fence("python")), set(example))
        rows = re.findall(r"^\| `([A-Z_]+)` \| Required, no default \| (.+?) \|", TEXT, re.M)
        self.assertEqual(set(dict(rows)), set(example))
        self.assertFalse(inventory_errors(set(example), set(example), set(dict(rows)), dict(rows)))

    def test_missing_and_blank_fail_before_factory(self):
        for key in ("DOCUMENTDB_URI", "DATABASE_NAME"):
            for value in (None, "", " ", "\t\n"):
                with self.subTest(key=key, value=value):
                    values = {"DOCUMENTDB_URI": "synthetic-secret-uri", "DATABASE_NAME": "sample-run"}
                    if value is None:
                        del values[key]
                    else:
                        values[key] = value
                    events, output, error = execute_excerpt(fence("python"), values)
                    self.assertEqual(events, [("load", ".env", False)])
                    self.assertEqual(error, f"{key} is required and must not be blank")
                    self.assertEqual(output, "")

    def test_valid_unchanged_and_no_secret_output(self):
        uri = "mongodb://synthetic-user:synthetic-secret@example.invalid/?tls=true"
        events, output, error = execute_excerpt(fence("python"), {
            "DOCUMENTDB_URI": uri, "DATABASE_NAME": "sample-run"})
        self.assertEqual(events, [("load", ".env", False), ("client", uri)])
        self.assertEqual(output, "")
        self.assertIsNone(error)

    def test_explicit_loader_wiring_and_precedence_with_mock(self):
        file_values = {"DOCUMENTDB_URI": "synthetic-file-value", "DATABASE_NAME": "run"}
        events, _, error = execute_excerpt(fence("python"), {}, file_values)
        self.assertEqual(events[-1], ("client", "synthetic-file-value"))
        self.assertIsNone(error)
        events, _, error = execute_excerpt(fence("python"), {"DOCUMENTDB_URI": ""}, file_values)
        self.assertEqual(events, [("load", ".env", False)])
        self.assertIsNotNone(error)

    def test_unsafe_documented_baseline_and_mutations_are_detectable(self):
        baseline = re.search(r'\*\*Incorrect:\*\* `([^`]+)`', TEXT).group(1)
        events, _, error = execute_excerpt("import os\nfrom pymongo import MongoClient\n" + baseline, {})
        self.assertEqual(events, [("client", "mongodb://localhost")])
        self.assertIsNone(error)  # Unsafe: absent config still constructs a client.
        source = fence("python")
        early = source.replace('client = MongoClient(uri)\n', '').replace(
            'if not uri or not uri.strip():', 'client = MongoClient(uri)\nif not uri or not uri.strip():')
        events, _, error = execute_excerpt(early, {})
        self.assertTrue(any(event[0] == "client" for event in events))
        self.assertIsNotNone(error)  # Too late, even though it raises.
        weak = source.replace("not uri.strip()", "False")
        events, _, error = execute_excerpt(weak, {"DOCUMENTDB_URI": " ", "DATABASE_NAME": "run"})
        self.assertTrue(any(event[0] == "client" for event in events))
        self.assertIsNone(error)

    def test_synthetic_optional_conditional_and_external_consumers(self):
        source = '''
uri = os.environ["MONGODB_URI"]
level = os.getenv("LOG_LEVEL", "info")
if os.environ.get("AI_ENABLED"):
    model = os.environ["MODEL_CHOICE"]
'''
        app = env_reads(source)
        self.assertEqual(app, {"MONGODB_URI", "LOG_LEVEL", "AI_ENABLED", "MODEL_CHOICE"})
        external = {"CONTAINER_PASSWORD": "Compose service", "CONNECTION_PROFILES": "MCP server"}
        examples = app | set(external)
        consumers = dict.fromkeys(app, "synthetic application") | external
        self.assertFalse(inventory_errors(app, examples, examples, consumers))
        self.assertTrue(inventory_errors(app, examples - {"LOG_LEVEL"}, examples, consumers))
        self.assertTrue(inventory_errors(app, examples, examples - {"MODEL_CHOICE"}, consumers))
        self.assertTrue(inventory_errors(app, examples | {"UNUSED"}, examples | {"UNUSED"}, consumers))
        self.assertTrue(inventory_errors(app, examples, examples, dict.fromkeys(app, "app")))

    def test_static_safety_and_readme_clauses(self):
        for clause in (
            "sample-local choices, not a kit-wide standard", "service-issued URI",
            "no universal retry/deduplication guarantee", "No implicit public listeners",
            "**Target:**", "**Prerequisites:**", "**Setup and configuration:**",
            "**Run:**", "**Explicit seed:**", "**Observed verification:**",
            "**Owned cleanup:**", "**Tested versions and choices:**", "**not run**",
            "confirm explicit cleanup intent", "No generic", "`dropDatabase`",
            "`deleteMany({seeded:true})`", "`--force`", "**nonsemantic**",
            "before DB/provider mutations", "only when the task needs it",
        ):
            self.assertIn(clause, TEXT)
        self.assertIn(".env", (ROOT / ".gitignore").read_text().splitlines())
        self.assertNotIn(".env.example", (ROOT / ".gitignore").read_text().splitlines())

    def test_new_links_and_navigation(self):
        for path in (SKILL, REFERENCE):
            for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", path.read_text()):
                if "://" not in target:
                    self.assertTrue((path.parent / target).exists(), target)
        self.assertIn("documentdb-sample-scaffold", (ROOT / "AGENTS.md").read_text())
        self.assertIn("../skills/sample-scaffold/", (ROOT / "docs/SKILLS.md").read_text())
        self.assertIn("../sample-scaffold/sample-config-and-readme.md",
                      (ROOT / "skills/local-deployment/local-env-driven-config.md").read_text())
        self.assertIn("Part of Azure/documentdb-agent-kit: https://github.com/Azure/documentdb-agent-kit.", SKILL.read_text())


if __name__ == "__main__":
    unittest.main()
