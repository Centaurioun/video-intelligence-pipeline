"""Gate-1 deterministic canonical serialization contracts.

RED-first: these tests describe the behavioural contract before implementation.
"""
from __future__ import annotations

import pytest

from gate1.canonical_json import canonical_bytes, canonical_jsonl, sha256_digest


def test_canonical_bytes_sorts_object_keys_and_emits_compact_utf8():
    value = {"b": 1, "a": {"d": 2, "c": [3, 4]}}
    assert canonical_bytes(value) == b'{"a":{"c":[3,4],"d":2},"b":1}'


def test_canonical_bytes_preserves_non_ascii_as_utf8():
    assert canonical_bytes({"k": "\u015feker"}) == '{"k":"\u015feker"}'.encode("utf-8")


def test_canonical_bytes_is_stable_across_insertion_order():
    assert canonical_bytes({"x": 1, "y": 2}) == canonical_bytes({"y": 2, "x": 1})


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_canonical_bytes_rejects_non_finite_numbers(bad):
    with pytest.raises(ValueError):
        canonical_bytes({"x": bad})


def test_canonical_bytes_rejects_non_string_object_keys():
    with pytest.raises(ValueError):
        canonical_bytes({1: "a"})


def test_canonical_jsonl_requires_string_record_id():
    with pytest.raises(ValueError):
        canonical_jsonl([{"v": 1}])


def test_canonical_jsonl_requires_sorted_unique_record_ids():
    with pytest.raises(ValueError):
        canonical_jsonl([{"record_id": "b"}, {"record_id": "a"}])
    with pytest.raises(ValueError):
        canonical_jsonl([{"record_id": "a"}, {"record_id": "a"}])


def test_canonical_jsonl_emits_one_lf_terminated_line_per_record():
    rows = [{"record_id": "a", "v": 1}, {"record_id": "b", "v": 2}]
    assert canonical_jsonl(rows) == '{"record_id":"a","v":1}\n{"record_id":"b","v":2}\n'


def test_canonical_jsonl_resolves_record_id_from_operation_envelope():
    rows = [
        {"envelope": {"record_id": "rec-a"}, "payload": {"kind": "embedding"}},
        {"envelope": {"record_id": "rec-b"}, "payload": {"kind": "embedding"}},
    ]
    assert canonical_jsonl(rows).count("\n") == 2
    with pytest.raises(ValueError):
        canonical_jsonl(list(reversed(rows)))


def test_canonical_jsonl_rejects_missing_envelope_record_id():
    with pytest.raises(ValueError):
        canonical_jsonl([{"envelope": {}, "payload": {}}])


def test_sha256_digest_is_64_lowercase_hex_and_content_bound():
    digest = sha256_digest({"a": 1})
    assert len(digest) == 64
    assert digest == digest.lower()
    assert all(char in "0123456789abcdef" for char in digest)
    assert digest == sha256_digest({"a": 1})
    assert digest != sha256_digest({"a": 2})
