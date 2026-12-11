"""Run the documented snippets, using only in-memory synthetic data."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import logging
from pathlib import Path
import re
import unittest
from unittest.mock import Mock


RULE = Path(__file__).resolve().parents[4] / "skills/security/security-redact-logs.md"
DIRECT_URI = "mongodb://fixture:SYN_DIRECT_PASSWORD@fixture.invalid/"
SRV_URI = "mongodb+srv://fixture:SYN_SRV_PASSWORD@fixture.invalid/"
TOKEN = "Bearer SYN_TOKEN_ONLY"
DOCUMENT = {"email": "SYN_PERSON@example.invalid"}
MARKERS = (
    "SYN_DIRECT_PASSWORD", "SYN_SRV_PASSWORD", "SYN_TOKEN_ONLY", "SYN_PERSON",
    "SYN_ERROR_NAME", "SYN_ERROR_CODE", "SYN_NESTED_DETAIL",
)


def snippet(section):
    text = RULE.read_text(encoding="utf-8")
    body = text.split(f"## {section}\n", 1)[1].split("\n## ", 1)[0]
    source, = re.findall(r"^```python\n(.*?)^```$", body, re.MULTILINE | re.DOTALL)
    return compile(source, str(RULE), "exec")


def fail(*_args):
    try:
        raise ValueError(f"{SRV_URI} {TOKEN}")
    except ValueError as cause:
        error = RuntimeError(DIRECT_URI)
        error.name = "SYN_ERROR_NAME"
        error.code = "SYN_ERROR_CODE"
        error.details = {"reason": "SYN_NESTED_DETAIL"}
        raise error from cause


class TestApplicationErrorLogging(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = {}
        exec(snippet("Correct"), cls.app)

    def test_correct_handlers_emit_only_fixed_events(self):
        console = StringIO()
        with redirect_stdout(console), redirect_stderr(console), self.assertLogs(level="DEBUG") as logs:
            with self.assertRaises(SystemExit) as stopped:
                self.app["connect_or_exit"](fail)
            response = self.app["save_document"](Mock(insert_one=fail), DOCUMENT)

        self.assertEqual(stopped.exception.code, 1)
        self.assertEqual(response, ({"error": "internal server error"}, 500))
        self.assertEqual(console.getvalue(), "")
        self.assertEqual(logs.output, [
            "ERROR:app.database:db.connect.failed", "ERROR:app.database:db.write.failed",
        ])
        for record in logs.records:
            self.assertFalse(record.args)
            self.assertIsNone(record.exc_info)
            self.assertIsNone(record.stack_info)
            for marker in MARKERS:  # Also check structured fields a formatter might omit.
                self.assertNotIn(marker, repr(vars(record)))

    def test_unsafe_control_exposes_synthetic_data(self):
        with self.assertLogs(level="ERROR") as logs:
            try:
                fail()
            except RuntimeError:
                scope = {"logger": logging.getLogger("app.database"), "document": DOCUMENT}
                exec(snippet("Incorrect"), scope)
        for value in (DIRECT_URI, SRV_URI, TOKEN, DOCUMENT["email"]):
            self.assertIn(value, logs.output[0])

    def test_success_is_not_reported_as_failure(self):
        client, collection = object(), Mock()
        with self.assertNoLogs(level="DEBUG"):
            self.assertIs(self.app["connect_or_exit"](lambda: client), client)
            result = self.app["save_document"](collection, DOCUMENT)
            self.assertEqual(result, ({"status": "created"}, 201))
        collection.insert_one.assert_called_once_with(DOCUMENT)
