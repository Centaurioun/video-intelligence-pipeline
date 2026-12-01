import io
import json
import unittest
from unittest.mock import patch

from vip_fvs.bridge import BridgeServer, MAX_LINE_BYTES, run_stdio


def request(operation="search", arguments=None, **changes):
    value = {
        "protocol_version": 1, "request_id": "req-1", "operation": operation,
        "arguments": {} if arguments is None else arguments,
    }
    value.update(changes)
    return json.dumps(value, separators=(",", ":")).encode()


class BridgeProtocolTests(unittest.TestCase):
    def make_server(self, search=None, detail=None, similarity=None):
        patches = [
            patch("vip_fvs.bridge.build_search_tool", return_value=search or (lambda *_: {"status": "OK", "candidates": []})),
            patch("vip_fvs.bridge.build_candidate_detail_tool", return_value=detail or (lambda *_: {"status": "OK", "candidate": {}})),
            patch("vip_fvs.bridge.build_similarity_tool", return_value=similarity or (lambda *_: {"status": "NO_MATCH", "candidates": []})),
        ]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)
        return BridgeServer(object())

    def test_valid_search_preserves_request_id_and_handler_result(self):
        calls = []
        server = self.make_server(search=lambda *args: calls.append(args) or {"status": "OK", "candidates": []})

        response = json.loads(server.handle_line(request(arguments={"query": "plié"})))

        self.assertEqual(calls, [("plié", 5, None)])
        self.assertEqual(response["request_id"], "req-1")
        self.assertEqual(response["status"], "OK")

    def test_unknown_fields_and_operations_are_refused_before_dispatch(self):
        called = []
        server = self.make_server(search=lambda *_: called.append(True) or {"status": "OK"})
        bad_args = json.loads(request(arguments={"query": "plié", "source_path": "/private"}))

        response = json.loads(server.handle_line(json.dumps(bad_args).encode()))
        unknown = json.loads(server.handle_line(request("shell", {})))

        self.assertEqual(called, [])
        self.assertEqual(response["error_code"], "BRIDGE_ARGUMENTS_INVALID")
        self.assertEqual(unknown["error_code"], "BRIDGE_OPERATION_UNSUPPORTED")
        self.assertNotIn("source_path", json.dumps(response))

    def test_invalid_envelope_id_version_and_oversized_line_are_bounded(self):
        server = self.make_server()
        invalid_id = json.loads(server.handle_line(request(request_id="bad id")))
        bad_version = json.loads(server.handle_line(request(protocol_version=True)))
        too_large = json.loads(server.handle_line(b" " * (MAX_LINE_BYTES + 1)))

        self.assertEqual(invalid_id["error_code"], "BRIDGE_REQUEST_ID_INVALID")
        self.assertEqual(bad_version["error_code"], "BRIDGE_PROTOCOL_VERSION_UNSUPPORTED")
        self.assertEqual(too_large["error_code"], "BRIDGE_REQUEST_TOO_LARGE")
        self.assertLessEqual(len(server.handle_line(b" " * (MAX_LINE_BYTES + 1))), MAX_LINE_BYTES + 1)

    def test_duplicate_json_keys_are_rejected(self):
        server = self.make_server()
        response = json.loads(server.handle_line(
            b'{"protocol_version":1,"request_id":"req-1","operation":"search",'
            b'"arguments":{"query":"first","query":"second"}}'
        ))
        self.assertEqual(response["error_code"], "BRIDGE_REQUEST_INVALID")

    def test_run_stdio_serializes_lines_and_rejects_unterminated_input(self):
        server = self.make_server()
        source = io.BytesIO(request(arguments={"query": "plié"}) + b"\n{" )
        sink = io.BytesIO()

        run_stdio(server, stdin=source, stdout=sink)

        responses = sink.getvalue().splitlines()
        self.assertEqual(len(responses), 2)
        self.assertEqual(json.loads(responses[0])["request_id"], "req-1")
        self.assertEqual(json.loads(responses[1])["error_code"], "BRIDGE_REQUEST_INVALID")


if __name__ == "__main__":
    unittest.main()
