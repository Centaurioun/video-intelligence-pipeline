import json

import pytest

from gate1.canonical import (
    canonical_json_bytes,
    canonical_json_loads,
    canonical_jsonl_bytes,
    parse_canonical_jsonl,
    sha256_hex,
)
from gate1.errors import ErrorCode, Gate1Error
from gate1.types import ByteIdentity, Disposition, EvidenceClass, StageStatus


def test_canonical_json_is_utf8_sorted_compact_and_stable():
    assert canonical_json_bytes({"b": 2, "a": "é"}) == b'{"a":"\xc3\xa9","b":2}'
    value = {"z": "café", "a": [1, True, None]}
    expected = '{"a":[1,true,null],"z":"café"}'.encode("utf-8")
    assert canonical_json_bytes(value) == expected
    assert canonical_json_bytes(value) == canonical_json_bytes({"a": [1, True, None], "z": "café"})


def test_canonical_rejects_nan_and_non_string_keys():
    for value in ({"x": float("nan")}, {1: "not a string key"}):
        with pytest.raises(Gate1Error) as caught:
            canonical_json_bytes(value)
        assert caught.value.code == ErrorCode.NON_CANONICAL_VALUE


def test_status_namespaces_do_not_alias_disposition_and_stage_status():
    assert Disposition.SUCCEEDED.value == "SUCCEEDED"
    assert StageStatus.SUCCEEDED.value == "SUCCEEDED"
    assert Disposition.SUCCEEDED is not StageStatus.SUCCEEDED
    assert {item.value for item in Disposition} == {"SUCCEEDED", "FAILED", "OMITTED", "QUARANTINED"}
    assert {item.value for item in StageStatus} == {
        "PLANNED", "RUNNING", "SUCCEEDED", "PARTIAL", "FAILED", "CANCELLED", "BLOCKED"
    }
    with pytest.raises(ValueError):
        EvidenceClass("NOT_OBSERVED")


def test_result_schema_keeps_three_statuses_independent():
    from pathlib import Path

    schema = json.loads(Path("schemas/gate1/result.v1.json").read_text())
    properties = schema["properties"]
    assert properties["execution_status"]["enum"] == ["SUCCEEDED", "FAILED", "NOT_RUN", "BLOCKED"]
    assert properties["validity"]["enum"] == ["VALID", "INVALID_PROTOCOL", "UNKNOWN"]
    assert properties["outcome"]["enum"] == ["PASS", "FAIL", "NO_CONCLUSION"]
    assert schema["additionalProperties"] is False
    # The three status fields are independent namespaces and remain part of the closed
    # projection, which also carries the synthetic mode and nonclaim every run must state.
    for field in ("execution_status", "validity", "outcome"):
        assert field in schema["required"]
    assert set(schema["required"]) == {
        "schema_version", "mode", "execution_status", "validity", "outcome", "synthetic_nonclaim",
    }
    # No status field aliases another: the three vocabularies are disjoint.
    vocabularies = [
        set(properties[name]["enum"]) for name in ("execution_status", "validity", "outcome")
    ]
    assert not (vocabularies[0] & vocabularies[1])
    assert not (vocabularies[0] & vocabularies[2])
    assert not (vocabularies[1] & vocabularies[2])


def test_parser_rejects_duplicate_keys_and_noncanonical_json():
    for data in (b'{"x":1,"x":2}', b'{ "x":1}', b'{"x":NaN}'):
        with pytest.raises(Gate1Error) as caught:
            canonical_json_loads(data)
        assert caught.value.code == ErrorCode.NON_CANONICAL_VALUE


def test_jsonl_requires_canonical_lf_rows_without_blank_or_trailing_rows():
    expected = b'{"a":1,"b":2}\n[3]\n'
    assert canonical_jsonl_bytes(({"b": 2, "a": 1}, [3])) == expected
    assert parse_canonical_jsonl(expected) == [{"a": 1, "b": 2}, [3]]
    for data in (b'{"a":1}\r\n', b'{"a":1}', b'{"a":1}\n\n', b'\n'):
        with pytest.raises(Gate1Error):
            parse_canonical_jsonl(data)


def test_sha256_hex_hashes_canonical_bytes():
    import hashlib

    value = {"x": 1}
    assert sha256_hex(value) == hashlib.sha256(b'{"x":1}').hexdigest()


@pytest.mark.parametrize("digest", [None, 7])
def test_byte_identity_rejects_non_string_digest(digest):
    with pytest.raises(Gate1Error) as caught:
        ByteIdentity("SHA-256", digest, 1)
    assert caught.value.code == ErrorCode.INVALID_DOMAIN_VALUE
