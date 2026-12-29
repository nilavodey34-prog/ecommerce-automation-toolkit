import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CLITests(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run([sys.executable, "-m", "commerce_toolkit", *args],
                              cwd=ROOT, text=True, capture_output=True)

    def test_examples(self):
        scenarios = [
            (("profit", "examples/profit.csv"), lambda data: data[0]["contribution"] == "70.00"),
            (("inventory", "examples/products.csv", "examples/movements.csv"), lambda data: data[0]["on_hand"] == 2),
            (("ads", "examples/ads.csv"), lambda data: data["overall"]["roas"] == "3.04"),
        ]
        for args, check in scenarios:
            with self.subTest(args=args):
                response = self.invoke(*args)
                self.assertEqual(response.returncode, 0, response.stderr)
                self.assertTrue(check(json.loads(response.stdout)))

    def test_bad_csv(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "bad.csv"
            file.write_text("sku,wrong\nA,foo\n", encoding="utf8")
            response = self.invoke("profit", str(file))
            self.assertEqual(response.returncode, 2)
            self.assertEqual(response.stdout, "")
            self.assertIn("missing required columns", response.stderr)
