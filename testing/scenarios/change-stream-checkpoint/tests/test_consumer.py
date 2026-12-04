"""Include the offline Node.js documentation example in the scenario suite."""
from pathlib import Path
import shutil
import subprocess
import unittest


class TestDocumentedConsumer(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is required to exercise the driver example")
    def test_change_stream_checkpoint(self):
        test = Path(__file__).with_name('checkpoint.test.mjs')
        subprocess.run(['node', '--test', str(test)], check=True, timeout=30)
