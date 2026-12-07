"""Проверки всех конструкций и нескольких ошибок языка."""

import json
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
import unittest

from lark.exceptions import UnexpectedInput

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from parser import translate


class ParserTests(unittest.TestCase):
    def test_examples(self):
        cases = {
            "network": {"http": {"timeout": 2.5, "attempts": 3.0}},
            "warehouse": {"north": {"minimum": 10.0, "adjustment": -2.0},
                          "south": {"minimum": 15.0}},
            "climate": {"sensor": {"offset": -0.75, "target": 21.5},
                        "emergency": {}},
        }
        for name, expected in cases.items():
            source = (ROOT / f"examples/{name}.conf").read_text()
            with self.subTest(name=name):
                self.assertEqual(translate(source), expected)

    def test_top_level_number_and_comments(self):
        self.assertEqual(translate("=begin\n% ignore\n=cut\n+0.125 % ok"),
                         0.125)

    def test_syntax_errors(self):
        for source in ("42", "{a -> 1.0}", "{A -> 1.0.}", "=begin\n1.0"):
            with self.subTest(source=source), self.assertRaises(
                UnexpectedInput
            ):
                translate(source)

    def test_semantic_errors(self):
        cases = ["$unknown$", "{a -> 1.0. a -> 2.0.}",
                 "def k := 1.0 def k := 2.0 $k$"]
        for source in cases:
            with self.subTest(source=source), self.assertRaises(ValueError):
                translate(source)

    def test_cli_writes_json_and_reports_position(self):
        with TemporaryDirectory() as folder:
            output = Path(folder) / "result.json"
            command = [ROOT / "run.sh", "--output", output]
            run(command, input="{a -> 1.0.}", check=True, text=True)
            self.assertEqual(json.loads(output.read_text()), {"a": 1.0})
            failed = run(command, input="{a -> +.}", capture_output=True,
                         check=False, text=True)
            self.assertEqual(failed.returncode, 1)
            self.assertIn("1:7", failed.stderr)
            self.assertEqual(json.loads(output.read_text()), {"a": 1.0})
