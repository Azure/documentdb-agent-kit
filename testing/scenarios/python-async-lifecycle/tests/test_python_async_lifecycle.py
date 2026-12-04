"""Offline documentation contracts; no driver import, database, Docker or network."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[4]
SKILL = ROOT / "skills" / "connection" / "SKILL.md"


def async_note(text):
    start = text.index("> **Python async note:**")
    end = text.index("\n\n", start)
    return text[start:end]


def violations(note):
    """Guard the dated upstream guidance, not a managed-service support matrix."""
    flat = re.sub(r"\s+", " ", note.replace("\n> ", " "))
    rules = {
        "public_import": "`from pymongo import AsyncMongoClient`" in flat,
        "beta_distinction": "beta in PyMongo 4.9" in flat,
        "stable_release": "became stable in" in flat and "[PyMongo 4.13]" in flat,
        "release_source": "changelog.html#changes-in-version-4-13-0-2025-05-14" in flat,
        "supported_release": "supported PyMongo release, 4.13 or later" in flat,
        "runtime_requirement": "Python runtime requirements" in flat,
        "not_service_certification": "not an Azure DocumentDB-tested driver-version matrix" in flat,
        "motor_deprecation": "Motor was deprecated on May 14, 2026" in flat,
        "critical_fix_window": "critical bug fixes available until May 14, 2027" in flat,
        "motor_source": "https://motor.readthedocs.io/en/stable/" in flat,
        "migration_route": "https://www.mongodb.com/docs/languages/python/pymongo-driver/current/reference/migration/" in flat,
    }
    return {name for name, valid in rules.items() if not valid}


class TestPythonAsyncLifecycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = SKILL.read_text(encoding="utf-8")
        cls.note = async_note(cls.text)

    def test_upstream_lifecycle_contract(self):
        self.assertEqual(violations(self.note), set())

    def test_note_stays_bounded(self):
        self.assertEqual(self.text.count("> **Python async note:**"), 1)
        self.assertTrue(all(line.startswith("> ") for line in self.note.splitlines()))
        self.assertNotIn("```", self.note)
        self.assertNotIn("mongodb+srv", self.note)
        self.assertNotIn("maxPoolSize", self.note)
        self.assertNotIn("retryWrites", self.note)

    def test_stale_and_overclaim_mutations_are_rejected(self):
        cases = [
            ("beta in PyMongo 4.9", "stable in PyMongo 4.9", "beta_distinction"),
            ("[PyMongo 4.13]", "[PyMongo 4.9]", "stable_release"),
            ("changelog.html#changes-in-version-4-13-0-2025-05-14", "changelog.html#missing", "release_source"),
            ("supported PyMongo release, 4.13 or later", "any PyMongo release", "supported_release"),
            ("Python runtime requirements", "defaults", "runtime_requirement"),
            ("not an Azure DocumentDB-tested driver-version matrix", "an Azure DocumentDB-tested driver-version matrix", "not_service_certification"),
            ("May 14, 2026", "May 14, 2024", "motor_deprecation"),
            ("May 14, 2027", "May 14, 2026", "critical_fix_window"),
            ("https://motor.readthedocs.io/en/stable/", "https://example.invalid/", "motor_source"),
            ("https://www.mongodb.com/docs/languages/python/pymongo-driver/current/reference/migration/", "https://example.invalid/", "migration_route"),
            ("from pymongo import AsyncMongoClient", "from motor.motor_asyncio import AsyncIOMotorClient", "public_import"),
        ]
        for old, new, expected in cases:
            with self.subTest(expected=expected):
                self.assertIn(old, self.note)
                self.assertIn(expected, violations(self.note.replace(old, new)))


if __name__ == "__main__":
    unittest.main()
