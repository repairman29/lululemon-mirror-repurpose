"""Car Thing Bluetooth gateway — loopback HTTP bridge on port 8793.

Relays commands between the mirror application and the Car Thing's BT stack.
Runs as a standalone script or imported as CarThingGateway.
"""

from __future__ import annotations

import http.server
import json
import logging
import threading

PORT = 8793
logger = logging.getLogger(__name__)


class _Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_args):
        pass

    def _send(self, status: int, body: bytes, content_type: str = "application/json") -> None:
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            logger.debug("client disconnected before response completed")

    def do_GET(self):  # noqa: N802
        if self.path == "/health":
            self._send(200, json.dumps({"ok": True}).encode())
        elif self.path == "/status":
            self._send(200, json.dumps({"connected": False}).encode())
        else:
            self._send(404, json.dumps({"error": "not found"}).encode())

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(length)
        if self.path == "/command":
            self._send(202, json.dumps({"accepted": True}).encode())
        else:
            self._send(404, json.dumps({"error": "not found"}).encode())


class _Server(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        import sys as _sys
        exc = _sys.exc_info()[1]
        if isinstance(exc, (BrokenPipeError, ConnectionResetError)):
            logger.debug("client %s disconnected: %s", client_address, exc)
            return
        super().handle_error(request, client_address)


class CarThingGateway:
    """Loopback HTTP gateway to the Car Thing BT stack. Use as a context manager."""

    def __init__(self, host: str = "127.0.0.1", port: int = PORT):
        self._server = _Server((host, port), _Handler)
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)

    def __enter__(self) -> "CarThingGateway":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


def main() -> None:
    import argparse
    import time

    parser = argparse.ArgumentParser(description="Car Thing BT gateway")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    logger.info("Car Thing gateway listening on %s:%d", args.host, args.port)
    with CarThingGateway(args.host, args.port):
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
