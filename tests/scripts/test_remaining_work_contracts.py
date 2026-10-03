from __future__ import annotations

import math

import pytest

import remaining_work_contracts as contracts


def test_canonical_ledger_bytes_ignore_mapping_insertion_order() -> None:
    assert contracts.canonical_transition_ledger_bytes({"b": 1, "a": "ü"}) == (
        b'{"a":"\xc3\xbc","b":1}'
    )
    assert contracts.canonical_transition_ledger_bytes({"a": "ü", "b": 1}) == (
        b'{"a":"\xc3\xbc","b":1}'
    )


def test_canonical_ledger_bytes_preserve_edge_ordinal_order() -> None:
    ledger = {"edges": [{"ordinal": 1}, {"ordinal": 2}]}
    reversed_ledger = {"edges": list(reversed(ledger["edges"]))}

    assert contracts.canonical_transition_ledger_bytes(ledger) != (
        contracts.canonical_transition_ledger_bytes(reversed_ledger)
    )


def test_ledger_digest_excludes_only_digest_field() -> None:
    ledger = {"schema_version": "v1", "edges": [{"ordinal": 1}]}
    digest = contracts.transition_ledger_digest(ledger)

    assert contracts.transition_ledger_digest({**ledger, "digest": digest}) == digest
    assert contracts.transition_ledger_digest({**ledger, "extra": True}) != digest


def test_ledger_digest_rejects_nonfinite_json_values() -> None:
    for nonfinite in (math.nan, math.inf, -math.inf):
        with pytest.raises(ValueError):
            contracts.transition_ledger_digest({"value": nonfinite})


def test_canonical_ledger_golden_digest_is_pinned() -> None:
    payload = {"b": 1, "a": "ü"}
    assert contracts.canonical_transition_ledger_bytes(payload) == b'{"a":"\xc3\xbc","b":1}'
    assert contracts.transition_ledger_digest(payload) == (
        "4e7ff4080b1a00acdaf71eb0cdf2d504aa8068bbb375c002eac2df3f064047a7"
    )
