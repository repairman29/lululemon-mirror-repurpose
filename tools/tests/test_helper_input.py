"""Malformed input, lost connections and odd paths in the setup and OTA helpers."""

import http.client
import io
import json
import os
import pathlib
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

TOOLS = pathlib.Path(__file__).resolve().parents[1]
REPO = TOOLS.parent
sys.path.insert(0, str(TOOLS))

import journal  # noqa: E402
import mirrorctl  # noqa: E402
import otactl  # noqa: E402
from otactl import OtaClient, OtaClientError  # noqa: E402


class Reply(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def http_error(code: int, body: bytes) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("http://10.0.0.2", code, "Refused", {}, io.BytesIO(body))


class OtaTokenFileTest(unittest.TestCase):
    def setUp(self):
        self.directory = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)
        self.path = self.directory / "mirror-ota.json"

    def load(self, content: str):
        self.path.write_text(content, encoding="utf-8")
        return otactl.load_config(self.path, None)

    def test_a_token_file_that_is_not_an_object_is_refused_cleanly(self):
        for content in ("[]", '"10.0.0.2"', "null", "7"):
            with self.subTest(content=content), self.assertRaisesRegex(OtaClientError, "JSON object"):
                self.load(content)

    def test_a_host_name_is_refused_cleanly(self):
        with self.assertRaisesRegex(OtaClientError, "mirror.local"):
            self.load(json.dumps({"host": "mirror.local", "token": "t" * 43}))

    def test_a_port_that_is_not_a_port_is_refused_cleanly(self):
        for port in ("abc", None, [], 0, 70000, True):
            with self.subTest(port=port), self.assertRaisesRegex(OtaClientError, "port"):
                self.load(json.dumps({"host": "10.0.0.2", "token": "t" * 43, "port": port}))

    def test_a_good_token_file_still_loads(self):
        client, _ = self.load(json.dumps({"host": "10.0.0.2", "token": "t" * 43, "port": "8791"}))
        self.assertEqual("http://10.0.0.2:8791", client.base_url)

    def test_secret_files_are_never_readable_by_others(self):
        if os.name == "nt":
            self.skipTest("POSIX permissions")
        created = []
        real_open = os.open

        def watch(path, flags, mode=0o777, *args, **kwargs):
            created.append(mode)
            return real_open(path, flags, mode, *args, **kwargs)

        previous = os.umask(0)
        try:
            with mock.patch("otactl.os.open", side_effect=watch):
                otactl.write_secret_file(self.path, "secret\n")
                otactl.write_secret_file(self.path, "again\n")
        finally:
            os.umask(previous)
        self.assertEqual([0o600, 0o600], created)
        self.assertEqual(0o600, stat.S_IMODE(self.path.stat().st_mode))
        self.assertEqual("again\n", self.path.read_text(encoding="utf-8"))


class OtaRepliesTest(unittest.TestCase):
    def setUp(self):
        self.client = OtaClient("10.0.0.2", "t" * 43)

    def test_a_refusal_whose_body_is_not_an_object_keeps_its_text(self):
        with mock.patch("otactl.urllib.request.urlopen", side_effect=http_error(403, b'["nope"]')):
            with self.assertRaisesRegex(OtaClientError, r'403.*\["nope"\]'):
                self.client.status()

    def test_a_reply_that_is_not_an_object_is_refused_cleanly(self):
        with mock.patch("otactl.urllib.request.urlopen", return_value=Reply(b"[1]")):
            with self.assertRaisesRegex(OtaClientError, "not an object"):
                self.client.wait("abc", 5)

    def test_provisioning_reports_a_read_that_timed_out_or_was_reset(self):
        for error in (TimeoutError("timed out"), ConnectionResetError("reset"), http.client.IncompleteRead(b"")):
            with self.subTest(error=type(error).__name__), mock.patch(
                "otactl.urllib.request.urlopen", side_effect=error
            ), self.assertRaisesRegex(OtaClientError, "Lost the connection"):
                otactl.raw_request("http://127.0.0.1:1", "GET", "/api/v1/bootstrap")

    def test_provisioning_refuses_a_reply_that_is_not_an_object(self):
        for body in (b"<html>", b"[]"):
            with self.subTest(body=body), mock.patch(
                "otactl.urllib.request.urlopen", return_value=Reply(body)
            ), self.assertRaises(OtaClientError):
                otactl.raw_request("http://127.0.0.1:1", "GET", "/api/v1/bootstrap")


class AdbLookupTest(unittest.TestCase):
    def test_adb_is_found_in_the_sdk_by_its_own_name(self):
        directory = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, directory)
        tools = directory / "platform-tools"
        tools.mkdir()
        name = "adb.exe" if os.name == "nt" else "adb"
        (tools / name).write_text("", encoding="utf-8")
        with mock.patch("mirrorctl.shutil.which", return_value=None), mock.patch.dict(
            os.environ, {"ANDROID_SDK_ROOT": str(directory)}, clear=False
        ):
            self.assertEqual(tools / name, mirrorctl.executable("adb"))


class HomeHealthTest(unittest.TestCase):
    def check(self, replies):
        device = mock.Mock()
        device.shell.return_value = "dev.mirror.repurpose/.MainActivity"
        with mock.patch("mirrorctl.free_tcp_port", return_value=40000), mock.patch(
            "mirrorctl.urllib.request.urlopen", side_effect=replies
        ), mock.patch("mirrorctl.time.sleep"):
            mirrorctl.wait_home_health(device, "2.3.0", timeout_seconds=60)

    def test_a_reply_cut_short_while_starting_is_retried(self):
        good = Reply(json.dumps({"apiVersion": 1, "appVersion": "2.3.0"}).encode())
        self.check([http.client.IncompleteRead(b"{"), good])

    def test_a_reply_that_is_not_an_object_is_retried(self):
        good = Reply(json.dumps({"apiVersion": 1, "appVersion": "2.3.0"}).encode())
        self.check([Reply(b"[]"), good])


class JournalSaveTest(unittest.TestCase):
    def test_a_copy_named_outside_the_directory_is_refused(self):
        directory = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, directory)
        api = mock.Mock()
        api.call.return_value = mock.Mock(status=200, body=b"log")
        for name in ("../escaped.txt", "/tmp/escaped.txt", "..", "", "a\\b.txt", "C:x.txt", None):
            with self.subTest(name=name), self.assertRaises(SystemExit):
                journal.save(api, {"events": [], "logs": [{"name": name}]}, directory / "out")
        self.assertFalse((directory / "escaped.txt").exists())

    def test_plain_names_are_saved(self):
        directory = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, directory)
        api = mock.Mock()
        api.call.return_value = mock.Mock(status=200, body=b"log")
        written = journal.save(api, {"events": [], "logs": [{"name": "log-1.txt"}]}, directory)
        self.assertEqual(b"log", (directory / "log-1.txt").read_bytes())
        self.assertIn(directory / "log-1.txt", written)


@unittest.skipUnless(shutil.which("bash"), "needs bash")
class CompanionInstallerTest(unittest.TestCase):
    def test_an_option_without_its_value_stops_at_once(self):
        script = REPO / "companion" / "deploy" / "install.sh"
        for option in ("--state", "--model"):
            with self.subTest(option=option):
                completed = subprocess.run(
                    ["bash", str(script), option],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                self.assertEqual(2, completed.returncode)
                self.assertIn(f"{option} needs a value", completed.stderr)


if __name__ == "__main__":
    unittest.main()
