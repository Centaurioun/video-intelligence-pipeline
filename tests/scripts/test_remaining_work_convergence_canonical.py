import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.remaining_work_convergence_canonical import (
    canonical_json_bytes,
    compute_matrix_digest,
)


def test_canonical_json_bytes_sorts_object_keys_recursively_and_uses_compact_separators():
    value = {"z": {"b": 2, "a": 1}, "a": 0}

    assert canonical_json_bytes(value) == b'{"a":0,"z":{"a":1,"b":2}}'


def test_canonical_json_bytes_encodes_utf8_and_preserves_non_ascii_characters():
    assert canonical_json_bytes({"label": "café"}) == b'{"label":"caf\xc3\xa9"}'


def test_canonical_json_bytes_has_stable_nested_object_bytes():
    value = {"z": 0, "nested": {"z": 1, "a": "é"}}

    assert canonical_json_bytes(value) == b'{"nested":{"a":"\xc3\xa9","z":1},"z":0}'


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_canonical_json_bytes_refuses_non_finite_numbers(value):
    with pytest.raises(ValueError):
        canonical_json_bytes({"value": value})


def test_canonical_json_bytes_does_not_mutate_caller_data():
    value = {"z": {"b": 2, "a": 1}, "a": 0}
    original = {"z": {"b": 2, "a": 1}, "a": 0}

    canonical_json_bytes(value)

    assert value == original


def test_canonical_json_bytes_matches_known_byte_vector():
    assert canonical_json_bytes({"b": 2, "a": 1}) == b'{"a":1,"b":2}'


def test_canonical_json_bytes_preserves_semantically_ordered_arrays():
    ordered = {"root_task_ids": ["H3-A07", "H3-B05"]}
    reversed_order = {"root_task_ids": ["H3-B05", "H3-A07"]}

    assert canonical_json_bytes(ordered) == b'{"root_task_ids":["H3-A07","H3-B05"]}'
    assert canonical_json_bytes(ordered) != canonical_json_bytes(reversed_order)


def test_compute_matrix_digest_removes_only_the_top_level_digest_without_mutation():
    document = {"matrix_digest": "old", "nested": {"matrix_digest": "keep"}, "version": 1}
    original = {"matrix_digest": "old", "nested": {"matrix_digest": "keep"}, "version": 1}
    expected_bytes = b'{"nested":{"matrix_digest":"keep"},"version":1}'

    assert compute_matrix_digest(document) == hashlib.sha256(expected_bytes).hexdigest()
    assert document == original


def test_compute_matrix_digest_returns_lowercase_sha256():
    result = compute_matrix_digest({"version": 1})

    assert len(result) == 64
    assert result == result.lower()
    assert all(character in "0123456789abcdef" for character in result)


def test_compute_matrix_digest_changes_when_a_non_digest_field_changes():
    assert compute_matrix_digest({"version": 1}) != compute_matrix_digest({"version": 2})


def test_compute_matrix_digest_does_not_strip_nested_matrix_digest():
    first = {"payload": {"matrix_digest": "one"}}
    second = {"payload": {"matrix_digest": "two"}}

    assert compute_matrix_digest(first) != compute_matrix_digest(second)


def test_compute_matrix_digest_matches_known_digest_vector():
    document = {"b": 2, "a": 1, "matrix_digest": "ignored"}

    assert compute_matrix_digest(document) == "43258cff783fe7036d8a43033f830adfc60ec037382473548ac742b888292777"
