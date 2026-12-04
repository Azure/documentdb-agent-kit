"""Offline guard for vendor documentation links in the kit's tracked text."""
import html
import os
from pathlib import Path
import re
import subprocess
import unittest
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[4]
# Match destinations, including bare domains in Markdown/reference definitions.
# Intentionally not a blanket substring ban on a driver, protocol or product name.
VENDOR_DOC = re.compile(r'''(?ix)
    (?<![\w.-])(?:
        (?:www\.)?mongodb\.com/(?:docs|developer|manual)(?=[/?\#\s)"'<>]|$)
      | (?:docs|dochub|api|manual|learn|university)\.mongodb\.(?:com|org)\b
      | (?:www\.)?mongodb\.org/(?:display|docs|manual)(?=[/?\#\s)"'<>]|$)
      | (?:mongodb|mongodb-js|10gen)\.github\.io\b
      | (?:pymongo|motor)\.readthedocs\.(?:io|org)\b
      | (?:www\.)?bsonspec\.org\b
      | (?:www\.)?github\.com/(?:mongodb|mongodb-js|10gen)/(?:docs(?:[-/\#?]|\b)|specifications\b|[^/\s]+/(?:wiki\b|(?:blob|tree)/[^/\s]+/(?:docs?\b|readme\b)))
      | raw\.githubusercontent\.com/(?:mongodb|mongodb-js|10gen)/(?:docs(?:[-/]|\b)|specifications\b|[^/\s]+/[^/\s]+/(?:docs?\b|readme\b))
    )''')


def violations(text):
    decoded = unquote(html.unescape(text)).replace(r'\/', '/')
    return [n for n, line in enumerate(decoded.splitlines(), 1) if VENDOR_DOC.search(line)]


class DocumentationLinks(unittest.TestCase):
    def test_tracked_text(self):
        names = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).split(b'\0')
        self.assertIn(b'CONTRIBUTING.md', names)
        hits = []
        for name in filter(None, names):
            path = ROOT / os.fsdecode(name)
            if path.is_symlink() or not path.is_file():
                continue
            data = path.read_bytes()
            if b'\0' not in data:
                hits.extend(f'{os.fsdecode(name)}:{n}' for n in violations(data.decode('utf-8', 'replace')))
        self.assertFalse(hits, 'Prefer a verified first-party source, or omit the citation:\n' + '\n'.join(hits))

    def test_format_and_host_controls(self):
        vendor = 'mongodb'
        for link in (f'[guide](https://WWW.{vendor}.com/docs/manual/)', f'//docs.{vendor}.org/manual/',
                     f'[ref]: https%3A%2F%2F{vendor}.github.io%2Fdriver', 'pymongo' + '.readthedocs.io/en/',
                     f'https://github.com/{vendor}/docs-database-tools', f'{vendor}.com/docs?tab=code',
                     f'https://raw.githubusercontent.com/{vendor}/mongo-python-driver/master/doc/index.rst',
                     'bsonspec' + '.org/spec.html'):
            with self.subTest(link=link):
                self.assertEqual(violations(link), [1])
        for allowed in ('https://learn.microsoft.com/azure/documentdb/', f'{vendor}+srv://cluster.example/',
                        f'https://downloads.{vendor}.com/compass/mongosh-VERSION.tgz',
                        f'https://github.com/{vendor}/mongo-python-driver', 'https://documentdb.io/docs/'):
            with self.subTest(allowed=allowed):
                self.assertFalse(violations(allowed))
