import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import check_docs  # noqa: E402


class SlugTests(unittest.TestCase):
    def test_matches_github_heading_anchors(self):
        self.assertEqual(check_docs.slugify("1. Confirm scope and prepare the computer"),
                         "1-confirm-scope-and-prepare-the-computer")
        self.assertEqual(check_docs.slugify("Wi-Fi and pairing recovery"), "wi-fi-and-pairing-recovery")
        self.assertEqual(check_docs.slugify("EDL/QFIL"), "edlqfil")
        self.assertEqual(check_docs.slugify("The `restore-helper` step"), "the-restore-helper-step")


class SubcommandTests(unittest.TestCase):
    def test_skips_leading_options_and_their_values(self):
        self.assertEqual(check_docs.documented_subcommand(" --host MIRROR_IP recover-token --serial X"),
                         "recover-token")
        self.assertEqual(check_docs.documented_subcommand(" --serial=X status"), "status")
        self.assertIsNone(check_docs.documented_subcommand(" --serial DEVICE_SERIAL ..."))
        self.assertIsNone(check_docs.documented_subcommand(""))

    def test_reads_every_cli_subcommand_including_looped_ones(self):
        ota = check_docs.subcommands(check_docs.REPO / "tools" / "otactl.py")
        self.assertIn("recover-token", ota)
        self.assertIn("grant-permission", ota)
        self.assertIn("revoke-permission", ota)
        mirror = check_docs.subcommands(check_docs.REPO / "tools" / "mirrorctl.py")
        self.assertTrue({"status", "backup", "install-home", "restore-helper", "forward"} <= mirror)


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.directory.name)
        (self.root / "docs").mkdir()
        (self.root / "docs" / "target.md").write_text("# Target\n\n## Safe stop\n\n## Safe stop\n", encoding="utf-8")
        (self.root / "tools").mkdir()
        cli = 'subparsers.add_parser("status")\nsubparsers.add_parser("backup")\n'
        for name in set(check_docs.WRAPPERS.values()):
            (self.root / "tools" / name).write_text(cli, encoding="utf-8")

    def tearDown(self):
        self.directory.cleanup()

    def problems(self, text):
        page = self.root / "docs" / "page.md"
        page.write_text(text, encoding="utf-8")
        return [problem.message for problem in check_docs.check([page], self.root)]

    def test_accepts_valid_links_anchors_and_commands(self):
        self.assertEqual(self.problems(
            "[a](target.md) [b](target.md#safe-stop) [c](target.md#safe-stop-1) [d](#top)\n"
            "<a id=\"top\"></a>\n"
            "[e](https://example.com/x.md) [f](mailto:someone@example.com)\n"
            "Run `.\\tools\\mirror.ps1 --serial DEVICE_SERIAL status`.\n"
        ), [])

    def test_reports_missing_files_anchors_and_subcommands(self):
        found = self.problems(
            "[a](missing.md) [b](target.md#nowhere)\n"
            "```powershell\n.\\tools\\mirror.ps1 frobnicate\n```\n"
        )
        self.assertEqual(len(found), 3, found)
        self.assertIn("broken link: missing.md (no such file)", found[0])
        self.assertIn("broken anchor: target.md#nowhere", found[1])
        self.assertIn("stale command: tools/mirror.ps1 frobnicate", found[2])

    def test_ignores_links_inside_code(self):
        self.assertEqual(self.problems(
            "`[a](missing.md)`\n\n```text\n[b](missing.md)\n```\n"
        ), [])


class RepositoryDocsTests(unittest.TestCase):
    def test_repository_markdown_has_no_broken_links_or_stale_commands(self):
        problems = check_docs.check(check_docs.markdown_files())
        self.assertEqual([str(problem) for problem in problems], [])


if __name__ == "__main__":
    unittest.main()
