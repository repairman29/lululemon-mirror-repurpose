"""HTTP gateway that bridges Bluetooth serial commands from a Car Thing to the mirror."""

from __future__ import annotations

import http.server
import json
import threading


class CarThingGatewayHandler(http.server.BaseHTTPRequestHandler):
    """Handles HTTP requests bridged from the Car Thing via Bluetooth serial."""

    protocol_version = "HTTP/1.1"

    def log_message(self, *_args):
        pass

    def _dispatch(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        self._respond(200, {"ok": True, "path": self.path})

    def _respond(self, status: int, body: dict) -> None:
        raw = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):  # noqa: N802
        try:
            self._dispatch()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self):  # noqa: N802
        try:
            self._dispatch()
        except (BrokenPipeError, ConnectionResetError):
            pass


class CarThingGateway:
    """Runs until closed; use as a context manager."""

    def __init__(self, host: str = "127.0.0.1", port: int = 0):
        self._server = http.server.ThreadingHTTPServer((host, port), CarThingGatewayHandler)
        self._server.daemon_threads = True
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)

    def __enter__(self) -> "CarThingGateway":
        return self

    def __exit__(self, *_) -> None:
        self.close()
