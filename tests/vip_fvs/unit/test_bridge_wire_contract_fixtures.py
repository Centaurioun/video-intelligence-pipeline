"""Cross-language bridge wire fixtures stay valid against the Python contract."""

import json
import unittest
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[2] / "contracts" / "bridge_wire"


class BridgeWireFixtureTests(unittest.TestCase):
    def fixture(self, name):
        raw = (FIXTURES / name).read_bytes()
        self.assertTrue(raw.endswith(b"\n"), f"{name} must be one LF-terminated JSONL record")
        self.assertEqual(raw.count(b"\n"), 1, f"{name} must contain exactly one record")
        return raw.rstrip(b"\n"), json.loads(raw)

    def test_legacy_playback_request_uses_supported_occurrence_only_shape(self):
        raw, request = self.fixture("legacy-playback-request.jsonl")
        self.assertEqual(request["protocol_version"], 1)
        self.assertEqual(request["request_id"], "vip-1")
        self.assertEqual(request["operation"], "source_identity_playback")
        self.assertEqual(request["arguments"], {"occurrence_id": "occ-1"})
        self.assertTrue(raw)

    def test_legacy_playback_response_keeps_envelope_and_result_status_aligned(self):
        _, response = self.fixture("legacy-playback-response.jsonl")
        self.assertEqual(response["protocol_version"], 1)
        self.assertEqual(response["request_id"], "vip-1")
        self.assertEqual(response["status"], response["result"]["status"])
        self.assertEqual(response["result"]["occurrence_id"], "occ-1")

    def test_contradictory_nominal_success_fixture_is_explicit(self):
        _, response = self.fixture("contradictory-ok-error-response.jsonl")
        self.assertEqual(response["status"], "OK")
        self.assertEqual(response["result"]["status"], "OK")
        self.assertIsNotNone(response["error_code"])


if __name__ == "__main__":
    unittest.main()
