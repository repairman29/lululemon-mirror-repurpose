import pathlib
import sys
import unittest
from unittest import mock

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "mirror-thing" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from carthing_bt_gateway import CarThingGatewayHandler


class BrokenPipeTest(unittest.TestCase):
    def test_do_get_swallows_broken_pipe(self):
        """do_GET must silently catch BrokenPipeError when the client disconnects."""
        handler = CarThingGatewayHandler.__new__(CarThingGatewayHandler)
        with mock.patch.object(handler, "_dispatch", side_effect=BrokenPipeError(32, "Broken pipe")):
            handler.do_GET()

    def test_do_get_swallows_connection_reset(self):
        """do_GET must silently catch ConnectionResetError when the client disconnects."""
        handler = CarThingGatewayHandler.__new__(CarThingGatewayHandler)
        with mock.patch.object(handler, "_dispatch", side_effect=ConnectionResetError(104, "Connection reset by peer")):
            handler.do_GET()

    def test_do_post_swallows_broken_pipe(self):
        """do_POST must silently catch BrokenPipeError when the client disconnects."""
        handler = CarThingGatewayHandler.__new__(CarThingGatewayHandler)
        with mock.patch.object(handler, "_dispatch", side_effect=BrokenPipeError(32, "Broken pipe")):
            handler.do_POST()

    def test_do_post_swallows_connection_reset(self):
        """do_POST must silently catch ConnectionResetError when the client disconnects."""
        handler = CarThingGatewayHandler.__new__(CarThingGatewayHandler)
        with mock.patch.object(handler, "_dispatch", side_effect=ConnectionResetError(104, "Connection reset by peer")):
            handler.do_POST()

    def test_do_get_calls_dispatch_normally(self):
        """do_GET must call _dispatch when no pipe error occurs."""
        handler = CarThingGatewayHandler.__new__(CarThingGatewayHandler)
        called = []
        with mock.patch.object(handler, "_dispatch", side_effect=lambda: called.append(True)):
            handler.do_GET()
        self.assertEqual([True], called)

    def test_do_post_calls_dispatch_normally(self):
        """do_POST must call _dispatch when no pipe error occurs."""
        handler = CarThingGatewayHandler.__new__(CarThingGatewayHandler)
        called = []
        with mock.patch.object(handler, "_dispatch", side_effect=lambda: called.append(True)):
            handler.do_POST()
        self.assertEqual([True], called)


if __name__ == "__main__":
    unittest.main()
