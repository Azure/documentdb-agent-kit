"""Run the Node.js example as written and inspect the actual process output."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import unittest


RULE = Path(__file__).resolve().parents[4] / "skills/security/security-redact-logs.md"
COMPLETED = "TEST_SCENARIO_COMPLETED\n"
FIXTURE = '''
import assert from "node:assert/strict";
const uri = "mongodb+srv://fixture:SYN_PASSWORD@cluster.invalid/";
const nested = new Error("Bearer SYN_TOKEN");
const failure = Object.assign(new Error(uri, { cause: nested }), {
  name: "SYN_ERROR_NAME", code: "SYN_ERROR_CODE", details: { marker: "SYN_DETAIL" }
});
const doc = { email: "SYN_CUSTOMER@example.invalid" };
'''


class TestNodeApplicationErrorLogging(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.node = shutil.which("node")
        if cls.node is None:
            raise RuntimeError("Node.js is required to exercise the documented JavaScript")
        section = RULE.read_text(encoding="utf-8").split("### Node.js\n", 1)[1].split("\n## ", 1)[0]
        cls.example, = re.findall(r"^```javascript\n(.*?)^```$", section, re.M | re.S)

    def run_example(self, scenario):
        return subprocess.run([self.node, "--input-type=module", "-"],
                              input=FIXTURE + self.example + "\n" + scenario +
                              '\nprocess.stdout.write("TEST_SCENARIO_COMPLETED\\n");\n',
                              text=True, capture_output=True, timeout=8,
                              env={k: v for k, v in os.environ.items() if k in ("PATH", "SystemRoot")})

    def assert_output(self, scenario, code, events):
        result = self.run_example(scenario)
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertEqual(result.stderr.splitlines(), events)
        self.assertEqual(result.stdout, COMPLETED)  # No application stdout; all child assertions ran.

    def test_client_constructor_failure(self):
        self.assert_output('assert.equal(await connectForStartup(() => { throw failure; }), null);',
                           1, ["db.connect.failed"])

    def test_connect_failure_closes_owned_client(self):
        self.assert_output('''
let closes = 0;
const client = { connect: async () => { throw failure; }, close: async () => { closes++; } };
assert.equal(await connectForStartup(() => client), null);
assert.equal(closes, 1);
''', 1, ["db.connect.failed"])

    def test_cleanup_rejection_is_also_safe(self):
        self.assert_output('''
const reject = async () => { throw failure; };
assert.equal(await connectForStartup(() => ({ connect: reject, close: reject })), null);
''', 1, ["db.connect.failed", "db.close.failed"])

    def test_rejected_write_has_generic_http_output(self):
        self.assert_output('''
const result = await saveDocument({ insertOne: async () => { throw failure; } }, doc);
assert.deepEqual(result, { status: 500, body: { error: "internal server error" } });
''', 0, ["db.write.failed"])

    def test_success_is_quiet_and_does_not_close_shared_client(self):
        self.assert_output('''
let connects = 0, writes = 0;
const client = { connect: async () => { connects++; }, close: assert.fail };
assert.equal(await connectForStartup(() => client), client);
const collection = { insertOne: async item => { assert.equal(item, doc); writes++; } };
assert.deepEqual(await saveDocument(collection, doc), { status: 201, body: { status: "created" } });
assert.equal(connects, 1); assert.equal(writes, 1);
''', 0, [])

    def test_capture_detects_synthetic_markers(self):
        result = self.run_example('console.error(failure, doc);')  # Test-only unsafe control.
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, COMPLETED)
        for marker in ("SYN_PASSWORD", "SYN_TOKEN", "SYN_CUSTOMER", "SYN_ERROR_NAME", "SYN_ERROR_CODE", "SYN_DETAIL"):
            self.assertIn(marker, result.stderr)
