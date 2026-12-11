"""Verify that the Car Thing gateway swallows client-disconnect errors.

Starts the handler on an ephemeral 127.0.0.1 port, opens a raw socket,
sends a GET and closes before reading, then asserts the server thread stays
alive and a subsequent GET returns 200.
"""

import http.client
import pathlib
import socket
import sys
import time
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "mirror-thing" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from carthing_bt_gateway import CarThingGateway  # noqa: E402


class BrokenPipeTest(unittest.TestCase):
    def test_server_survives_client_disconnect_mid_response(self):
        """Server stays alive and serves further requests after a client disconnects."""
        with CarThingGateway(host="127.0.0.1", port=0) as gw:
            # Send a request but close the socket before reading the response.
            raw = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            raw.connect(("127.0.0.1", gw.port))
            raw.sendall(b"GET /health HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
            raw.close()

            # Give the server time to process the disconnect.
            time.sleep(0.15)

            # Server thread must still be running.
            self.assertTrue(gw._thread.is_alive(), "gateway thread died after client disconnect")

            # A subsequent normal request must succeed.
            conn = http.client.HTTPConnection("127.0.0.1", gw.port, timeout=5)
            conn.request("GET", "/health")
            resp = conn.getresponse()
            self.assertEqual(200, resp.status)
            conn.close()

    def test_no_traceback_printed_to_stderr_on_disconnect(self):
        """No BrokenPipeError traceback appears on stderr when clients disconnect."""
        import subprocess

        result = subprocess.run(
            [
                sys.executable,
                "-c",
                f"""
import sys, socket, time
sys.path.insert(0, {str(SCRIPTS)!r})
from carthing_bt_gateway import CarThingGateway
with CarThingGateway('127.0.0.1', 0) as gw:
    for _ in range(3):
        s = socket.socket()
        s.connect(('127.0.0.1', gw.port))
        s.sendall(b'GET /health HTTP/1.0\\r\\nHost: 127.0.0.1\\r\\n\\r\\n')
        s.close()
    time.sleep(0.3)
""",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertNotIn("BrokenPipeError", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
