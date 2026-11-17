import json

import unittest

from scripts.vip_controller.protocol import ProtocolError, match_response, validate_request


def request(**overrides):
    payload = {
        "protocol": "VIP-CONTROL/1",
        "type": "DECISION_REQUEST",
        "request_id": "req-1",
        "controller_run_id": "run-1",
        "sequence": 1,
        "base_sha": "a" * 40,
        "question": "Choose A or B",
        "options": ["A", "B"],
        "recommended": "B",
        "sha_bound_evidence": ["docs/INDEX.md@" + "a" * 40],
        "risk": "LOW",
        "requires_owner": False,
        "reply_format": "DECISION | RATIONALE | CONDITIONS | AUTHORITY_LIMIT",
    }
    return payload | overrides


class ProtocolTests(unittest.TestCase):
 def test_valid_request_and_correlated_reply(self):
    payload = validate_request(request())
    self.assertEqual(payload["request_id"], "req-1")
    reply = {
        "protocol": "VIP-CONTROL/1",
        "type": "DECISION_REPLY",
        "request_id": "req-1",
        "controller_run_id": "run-1",
        "sequence": 1,
        "base_sha": "a" * 40,
        "decision": "B",
        "rationale": "It preserves identity.",
        "conditions": "None",
        "authority_limit": "No new authority",
    }
    self.assertEqual(match_response(reply, payload)["decision"], "B")


 def test_rejects_malformed_or_unbounded_request(self):
    for change in [{"protocol": "VIP-CONTROL/2"}, {"request_id": ""}, {"sequence": 0},
                   {"base_sha": "bad"}, {"unexpected": "field"}, {"options": []},
                   {"question": "x" * 5000}]:
        with self.subTest(change=change), self.assertRaises(ProtocolError):
            validate_request(request(**change))


 def test_rejects_duplicate_json_keys(self):
    with self.assertRaises(ProtocolError):
        validate_request('{"protocol":"VIP-CONTROL/1","protocol":"VIP-CONTROL/1"}')


 def test_rejects_wrong_request_run_sequence_or_base(self):
    req = validate_request(request())
    for field, value in [("request_id", "other"), ("controller_run_id", "other"),
                         ("sequence", 2), ("base_sha", "b" * 40)]:
        reply = {"protocol": "VIP-CONTROL/1", "type": "DECISION_REPLY",
                 "request_id": "req-1", "controller_run_id": "run-1", "sequence": 1,
                 "base_sha": "a" * 40, "decision": "B", "rationale": "ok",
                 "conditions": "none", "authority_limit": "none"}
        reply[field] = value
        with self.assertRaises(ProtocolError):
            match_response(reply, req)


 def test_rejects_incomplete_reply(self):
    req = validate_request(request())
    with self.assertRaises(ProtocolError):
        match_response({"request_id": "req-1"}, req)
