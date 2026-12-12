from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import dashboard_scripts  # noqa: E402


def reasons(source: str) -> list[str]:
    return [finding.reason for finding in dashboard_scripts.check_source(source)]


class DashboardScriptsTest(unittest.TestCase):
    def test_the_bundled_dashboard_scripts_run_in_chromium_44(self) -> None:
        paths = [dashboard_scripts.DASHBOARD / name for name in dashboard_scripts.SCRIPTS]
        for path in paths:
            self.assertTrue(path.is_file(), path)
        self.assertEqual([], dashboard_scripts.check_files(paths))

    def test_each_newer_syntax_is_named_on_its_line(self) -> None:
        source = "\n".join([
            "var a = function () {};",
            "var b = items.map(x => x * 2);",
            "let c = 1;",
            "const d = 2;",
            "class E {}",
            "var f = [...items];",
            "var g = Object.assign({}, a);",
        ])
        findings = dashboard_scripts.check_source(source, "page.js")
        self.assertEqual([2, 3, 4, 5, 6, 7], [finding.line for finding in findings])
        self.assertIn("arrow", findings[0].reason)
        self.assertEqual("page.js:7: Object.assign (Chromium 45)", str(findings[-1]))

    def test_words_in_strings_comments_and_regexes_are_not_code(self) -> None:
        source = "\n".join([
            "// let a = () => 1; const b",
            "/* class C { ...d } Object.assign */",
            "var html = '<span class=\"mr-fill\">' + \"const => ...\";",
            "var re = /=>|\\.\\.\\.|[/]let/g;",
            "var t = `let ${x} => const`;",
            "var ratio = width / height / 2;",
            "node.className = 'a'; node.classList.add('b'); var letter = 1, constant = 2;",
        ])
        self.assertEqual([], reasons(source))

    def test_lines_stay_where_they_were_after_a_comment_spanning_lines(self) -> None:
        source = "/*\n one\n two\n*/\nvar a = 1;\nlet b = 2;\n"
        self.assertEqual([6], [finding.line for finding in dashboard_scripts.check_source(source)])

    def test_the_command_fails_on_a_finding_and_passes_without(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            good = pathlib.Path(directory, "good.js")
            bad = pathlib.Path(directory, "bad.js")
            good.write_text("var a = function () { return 1; };\n", encoding="utf-8")
            bad.write_text("var a = () => 1;\n", encoding="utf-8")
            self.assertEqual(0, dashboard_scripts.main([str(good)]))
            self.assertEqual(1, dashboard_scripts.main([str(good), str(bad)]))


if __name__ == "__main__":
    unittest.main()
