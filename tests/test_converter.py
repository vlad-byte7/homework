"""Проверки грамматики, подстановки констант и консольного интерфейса."""

import subprocess
import sys
import unittest
from pathlib import Path

from src.converter import convert_to_yaml
from src.parser import ConfigError


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ConverterTests(unittest.TestCase):
    """Проверки всех конструкций варианта 19."""

    def test_signed_integers(self):
        for source, expected in [("+007", "7"), ("-12", "-12"), ("0", "0")]:
            with self.subTest(source=source):
                self.assertEqual(convert_to_yaml(source), expected + "\n")

    def test_nested_and_empty_dictionaries(self):
        source = "dict(_Outer2=dict(value=-9, true=+3), empty=dict(),)"
        expected = '"_Outer2":\n  "value": -9\n  "true": 3\n"empty": {}\n'
        self.assertEqual(convert_to_yaml(source), expected)
        self.assertEqual(convert_to_yaml("dict()"), "{}\n")

    def test_constant_references(self):
        source = """
            base <- -4;
            copy <- .{base}.;
            block <- dict(inner = dict(number = .{copy}.));
            dict(first = .{block}., second = .{block}.)
        """
        expected = (
            '"first":\n  "inner":\n    "number": -4\n'
            '"second":\n  "inner":\n    "number": -4\n'
        )
        self.assertEqual(convert_to_yaml(source), expected)
        self.assertEqual(convert_to_yaml("n <- +5; .{n}."), "5\n")

    def test_dict_keyword_can_also_be_an_identifier(self):
        source = "dict <- 5; dict(dict = .{dict}.)"
        self.assertEqual(convert_to_yaml(source), '"dict": 5\n')

    def test_syntax_errors(self):
        invalid_sources = [
            "",
            "x <- 1 dict()",
            "x <- 1;",
            "dict(a=1 b=2)",
            "dict(9a=1)",
            "dict(a=1,,)",
            "dict(a=1.5)",
            'dict(a="text")',
            "dict(a=.{x})",
            "dict(a=dict(b=3)",
            "dict() 1",
        ]
        for source in invalid_sources:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "Синтаксическая"):
                    convert_to_yaml(source)

    def test_undefined_constant_reports_position(self):
        expected = "Строка 2, столбец 7:.*missing"
        with self.assertRaisesRegex(ConfigError, expected):
            convert_to_yaml("dict(\nx = .{missing}.\n)")
        with self.assertRaisesRegex(ConfigError, "не объявлена"):
            convert_to_yaml("a <- .{b}.; b <- 5; .{a}.")

    def test_duplicate_names(self):
        with self.assertRaisesRegex(ConfigError, "уже объявлена"):
            convert_to_yaml("x <- 3; x <- 4; .{x}.")
        with self.assertRaisesRegex(ConfigError, "повторяется в словаре"):
            convert_to_yaml("dict(a=1, a=2)")
        self.assertEqual(
            convert_to_yaml("dict(a=dict(a=2))"), '"a":\n  "a": 2\n'
        )


class CliTests(unittest.TestCase):
    """Проверки stdin, stdout, stderr и кода завершения."""

    def run_cli(self, source):
        """Запустить приложение отдельным процессом и получить его вывод."""
        return subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "src"],
            cwd=PROJECT_ROOT,
            input=source,
            capture_output=True,
            encoding="utf-8",
            check=False,
        )

    def test_three_examples(self):
        examples = {
            "web-server.cfg": ('"port": 8080', '"processes": 4'),
            "game.cfg": ('"x": -12', '"enemies": 5'),
            "weather-station.cfg": ('"min_celsius": -25', '"wind_mps": 15'),
        }
        for filename, snippets in examples.items():
            with self.subTest(filename=filename):
                path = PROJECT_ROOT / "examples" / filename
                source = path.read_text(encoding="utf-8")
                result = self.run_cli(source)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                for snippet in snippets:
                    self.assertIn(snippet, result.stdout)

    def test_error_goes_to_stderr(self):
        result = self.run_cli("dict(port = 8080")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("Синтаксическая ошибка", result.stderr)


if __name__ == "__main__":
    unittest.main()
