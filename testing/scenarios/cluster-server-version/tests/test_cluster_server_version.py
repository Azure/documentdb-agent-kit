"""Exercise the connection guide's Bash example with a fixture-only az on PATH.

Run: python3 -m unittest discover -s testing/scenarios/cluster-server-version/tests -v
"""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[4] / "skills"
GUIDE = SKILLS / "connection" / "SKILL.md"
HEADING = "Check the server version of an existing cluster"
TABLE = "https://learn.microsoft.com/azure/documentdb/compatibility-query-language#operators"
TARGET = {"SUBSCRIPTION_ID": "11111111-2222-3333-4444-555555555555",
          "RESOURCE_GROUP": "rg-example", "CLUSTER_NAME": "cluster-example"}

# Only implement the documented read, a dotted property lookup and scalar TSV.
AZ_STUB = '''
import argparse, json, os, sys
if sys.argv[1:4] != ["documentdb", "mongocluster", "show"]:
    sys.exit("unexpected operation")
p = argparse.ArgumentParser(allow_abbrev=False)
for arg in ("subscription", "resource-group", "name", "query"):
    p.add_argument("--" + arg, required=True)
p.add_argument("--output", required=True, choices=["tsv"])
a = p.parse_args(sys.argv[4:])
resource = json.loads(os.environ["FIXTURE"]).get(f"{a.subscription}/{a.resource_group}/{a.name}")
if resource is None:
    sys.exit("ResourceNotFound")
if resource == "denied":
    sys.exit("AuthorizationFailed")
value = resource
for key in a.query.split("."):
    value = value.get(key) if isinstance(value, dict) else None
if value is not None:
    print(value)
'''


class TestServerVersionGuide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = GUIDE.read_text(encoding="utf-8")
        cls.section = re.split(r"\n#{1,3} ", text.split(f"\n### {HEADING}\n", 1)[1])[0]
        cls.command, = re.findall(r"^```bash\n(.*?)\n```$", cls.section, re.M | re.S)
        cls.bash = shutil.which("bash")
        if not cls.bash:
            raise RuntimeError("The documented example requires Bash")

    def run_example(self, resource, **overrides):
        fixture = {"{SUBSCRIPTION_ID}/{RESOURCE_GROUP}/{CLUSTER_NAME}".format(**TARGET): resource}
        with tempfile.TemporaryDirectory() as path:
            az = Path(path) / "az"
            az.write_text(f"#!{sys.executable}\n{AZ_STUB}", encoding="utf-8")
            az.chmod(0o700)
            return subprocess.run([self.bash, "--noprofile", "--norc", "-c", self.command],
                                  env={"PATH": path, "HOME": path, "FIXTURE": json.dumps(fixture),
                                       **TARGET, **overrides}, capture_output=True, text=True, timeout=5)

    def test_scoped_projection(self):
        result = self.run_example({"serverVersion": "wrong-level", "properties": {
            "serverVersion": "7.0", "engineVersion": "wrong-property"}})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "7.0")

    def test_missing_and_empty_property_do_not_yield_a_version(self):
        for properties in ({}, {"serverVersion": ""}, {"serverVersion": None}):
            with self.subTest(properties=properties):
                result = self.run_example({"serverVersion": "wrong-level", "properties": properties})
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "")

    def test_denial_and_wrong_target_remain_errors(self):
        cases = [("denied", {}, "AuthorizationFailed"),
                 ({}, {"CLUSTER_NAME": "other"}, "ResourceNotFound")]
        for resource, overrides, error in cases:
            with self.subTest(error=error):
                result = self.run_example(resource, **overrides)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(error, result.stderr)
                self.assertEqual(result.stdout.strip(), "")

    def test_empty_target_stops_before_lookup(self):
        for variable in TARGET:
            with self.subTest(variable=variable):
                result = self.run_example({}, **{variable: ""})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(variable, result.stderr)
                self.assertEqual(result.stdout.strip(), "")

    def test_skill_routes_lead_to_the_operator_table(self):
        for skill in ("azure-deployment", "driver"):
            page = SKILLS / skill / "SKILL.md"
            links = re.findall(r"\]\(([^)#]+)#([^)]*)\)", page.read_text(encoding="utf-8"))
            self.assertTrue(any((page.parent / path).resolve() == GUIDE and
                                anchor == HEADING.lower().replace(" ", "-") for path, anchor in links), skill)
        self.assertIn(f"]({TABLE})", self.section)


if __name__ == "__main__":
    unittest.main()
