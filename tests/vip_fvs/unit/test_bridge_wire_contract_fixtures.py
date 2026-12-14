"""Model-free cross-language wire contract fixture verification against vip_fvs.bridge."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from vip_fvs import bridge as bridge_mod

FIXTURE_PATH = Path(__file__).resolve().parents[2] / "contracts" / "bridge_wire" / "wire_contract_fixtures.json"


def _load_fixtures() -> dict:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def test_operation_inventory_matches_python_bridge_exactly() -> None:
    fixtures = _load_fixtures()
    python_ops = set(bridge_mod._OPERATIONS) | {"search_by_video"}
    assert set(fixtures["operations"]) == python_ops
    assert len(fixtures["operations"]) == 24


def test_protocol_constants_match_python_bridge() -> None:
    fixtures = _load_fixtures()
    assert fixtures["protocol_version"] == bridge_mod.PROTOCOL_VERSION
    assert fixtures["max_line_bytes_lf_inclusive"] == bridge_mod.MAX_LINE_BYTES


def test_valid_fixture_envelopes_parse_uniquely_and_preserve_exact_pts_and_digests() -> None:
    fixtures = _load_fixtures()
    for case in fixtures["valid_envelopes"]:
        raw = case["raw_json"]
        parsed = json.loads(raw, object_pairs_hook=bridge_mod._unique_object)
        assert parsed["protocol_version"] == bridge_mod.PROTOCOL_VERSION
        assert parsed["request_id"] == case["request_id"]
        assert bridge_mod._REQUEST_ID.fullmatch(parsed["request_id"]) is not None
        assert len(raw.encode("utf-8")) + 1 <= bridge_mod.MAX_LINE_BYTES
        if case["name"] == "personal_local_library_exact_signed_pts":
            expected_query_sha = hashlib.sha256(case["query"].encode("utf-8")).hexdigest()
            assert parsed["result"]["query_sha256"] == expected_query_sha
            hit = parsed["result"]["hits"][0]
            assert hit["start_pts"] == -1200
            assert hit["end_pts_exclusive"] == 9007199254740993
            assert isinstance(hit["start_pts"], int)
            assert isinstance(hit["end_pts_exclusive"], int)


def test_duplicate_key_fixtures_rejected_by_python_unique_object_hook() -> None:
    fixtures = _load_fixtures()
    dup_cases = [c for c in fixtures["invalid_envelopes"] if c["expected_reason"] == "duplicate_key"]
    assert len(dup_cases) >= 2
    for case in dup_cases:
        with pytest.raises(ValueError, match="BRIDGE_REQUEST_INVALID"):
            json.loads(case["raw_json"], object_pairs_hook=bridge_mod._unique_object)


def test_encode_respects_exact_lf_inclusive_65536_byte_limit() -> None:
    prefix = '{"protocol_version":1,"request_id":"vip-1","status":"OK","result":{"pad":"'
    suffix = '"}}'
    exact_pad_len = bridge_mod.MAX_LINE_BYTES - 1 - len(prefix) - len(suffix)
    exact_resp = {
        "protocol_version": 1,
        "request_id": "vip-1",
        "status": "OK",
        "result": {"pad": "a" * exact_pad_len},
    }
    encoded_exact = bridge_mod.BridgeServer._encode(exact_resp)
    assert len(encoded_exact) == bridge_mod.MAX_LINE_BYTES
    assert json.loads(encoded_exact)["status"] == "OK"

    over_resp = {
        "protocol_version": 1,
        "request_id": "vip-1",
        "status": "OK",
        "result": {"pad": "a" * (exact_pad_len + 1)},
    }
    encoded_over = bridge_mod.BridgeServer._encode(over_resp)
    assert json.loads(encoded_over)["status"] == "ERROR"
    assert json.loads(encoded_over)["error_code"] == "BRIDGE_RESPONSE_TOO_LARGE"
