from __future__ import annotations

import math
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

import remaining_work_contracts as contracts

sys.path.insert(0, str(Path(__file__).parent / "fixtures"))
from contract_transition_ledger import make_linear_contract_history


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


def test_valid_v1_v2_v3_history_has_one_ordered_tip(tmp_path: Path) -> None:
    fixture = make_linear_contract_history(tmp_path / "linear")

    assert contracts.validate_transition_ledger(
        fixture["root"],
        fixture["ledger"],
        fixture["registry_by_id"],
        fixture["atlas_by_id"],
    ) == []


def test_ledger_baseline_must_match_fixed_genesis(tmp_path: Path) -> None:
    fixture = make_linear_contract_history(tmp_path / "bad-baseline")
    ledger = copy.deepcopy(fixture["ledger"])
    ledger["baseline"]["fingerprint"] = "0" * 40

    assert "ledger_baseline_invalid" in contracts.validate_transition_ledger(
        fixture["root"], ledger, fixture["registry_by_id"], fixture["atlas_by_id"]
    )


def test_missing_v1_to_v2_edge_refuses_v3_edge(tmp_path: Path) -> None:
    fixture = make_linear_contract_history(tmp_path / "missing-edge")
    ledger = copy.deepcopy(fixture["ledger"])
    ledger["edges"] = ledger["edges"][1:]

    assert "ledger_edge_missing" in contracts.validate_transition_ledger(
        fixture["root"], ledger, fixture["registry_by_id"], fixture["atlas_by_id"]
    )


def test_edge_predecessor_must_equal_previous_result(tmp_path: Path) -> None:
    fixture = make_linear_contract_history(tmp_path / "bad-predecessor")
    ledger = copy.deepcopy(fixture["ledger"])
    ledger["edges"][1]["predecessor_fingerprint"] = fixture["v1_blob"]

    assert "ledger_predecessor_mismatch" in contracts.validate_transition_ledger(
        fixture["root"], ledger, fixture["registry_by_id"], fixture["atlas_by_id"]
    )


def test_ordinals_are_unique_and_increasing(tmp_path: Path) -> None:
    fixture = make_linear_contract_history(tmp_path / "bad-ordinals")
    ledger = copy.deepcopy(fixture["ledger"])
    ledger["edges"][1]["ordinal"] = 1

    assert "ledger_ordinal_invalid" in contracts.validate_transition_ledger(
        fixture["root"], ledger, fixture["registry_by_id"], fixture["atlas_by_id"]
    )


def test_later_ledger_snapshot_must_append_prior_committed_edges(tmp_path: Path) -> None:
    fixture = make_linear_contract_history(tmp_path / "history-rewrite")
    root = fixture["root"]
    first_snapshot = copy.deepcopy(fixture["ledger"])
    first_snapshot["edges"] = first_snapshot["edges"][:1]
    first_snapshot["digest"] = contracts.transition_ledger_digest(first_snapshot)
    path = root / ".orchestration/remaining-work/atlas/contract-transition-ledger.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(contracts.canonical_transition_ledger_bytes(first_snapshot) + b"\n")
    subprocess.run(["git", "-C", str(root), "add", str(path.relative_to(root))], check=True)
    subprocess.run(
        ["git", "-C", str(root), "commit", "--quiet", "-m", "ledger snapshot 1"], check=True
    )
    previous_commit = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip()

    later = copy.deepcopy(fixture["ledger"])
    later["sequence"] = 2
    later["previous_snapshot"] = {
        "commit_sha": previous_commit,
        "digest": first_snapshot["digest"],
    }
    later["digest"] = contracts.transition_ledger_digest(later)
    later["edges"][0]["result_fingerprint"] = fixture["v3_blob"]
    later["digest"] = contracts.transition_ledger_digest(later)

    assert "ledger_history_rewrite" in contracts.validate_transition_ledger(
        root, later, fixture["registry_by_id"], fixture["atlas_by_id"]
    )
