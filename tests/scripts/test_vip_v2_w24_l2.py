from __future__ import annotations

import pytest

from vip_v2_portfolio.w24_l2 import (
    B2_GRANT_ID,
    ClosureEvidence,
    evaluate_w24_l2,
)
from vip_v2_portfolio.w24_schema import GrantEvidence, W24Contract


def _contract() -> W24Contract:
    return W24Contract(
        node_count=2,
        edge_count=1,
        status="CANDIDATE_NOT_ADOPTED",
        schema_version="fixture-v1",
        original_dag_sha="a" * 40,
        node_ids=("A", "B"),
        edge_pairs=(("B", "A"),),
        edge_triples=(("B", "A", "HARD_VERIFY"),),
    )


def _coverage(contract: W24Contract, **changes: object) -> ClosureEvidence:
    values: dict[str, object] = {
        "contract_sha": contract.original_dag_sha,
        "schema_version": contract.schema_version,
        "covered_node_ids": contract.node_ids,
        "review_status": "ACCEPTED",
        "evidence_ref": "fixture:coverage",
    }
    values.update(changes)
    return ClosureEvidence(**values)  # type: ignore[arg-type]


def test_evidence_only_mode_does_not_require_a_grant_or_a2_adapter() -> None:
    result = evaluate_w24_l2(_contract(), mode="EXISTING_EVIDENCE_ONLY")

    assert result.status == "EXISTING_EVIDENCE_ONLY"
    assert result.code_build_allowed is False


def test_code_build_mode_is_refused_without_an_exact_grant() -> None:
    result = evaluate_w24_l2(
        _contract(),
        mode="CODE_BUILD",
        coverage=_coverage(_contract()),
        grant_evidence=GrantEvidence("OTHER-GRANT", "fixture", "fixture"),
    )

    assert result.status == "CODE_BUILD_REFUSED"
    assert result.reason == "EXACT_GRANT_REQUIRED"


def test_exact_coverage_is_recognized_but_code_build_waits_for_a2_adapter() -> None:
    contract = _contract()
    result = evaluate_w24_l2(
        contract,
        mode="CODE_BUILD",
        coverage=_coverage(contract),
        grant_evidence=GrantEvidence(B2_GRANT_ID, "fixture", "fixture"),
    )

    assert result.coverage_accepted is True
    assert result.status == "CODE_BUILD_BLOCKED"
    assert result.reason == "A2_ADAPTER_UNAVAILABLE"


@pytest.mark.parametrize(
    "coverage",
    [
        lambda contract: _coverage(contract, contract_sha="b" * 40),
        lambda contract: _coverage(contract, schema_version="stale-v0"),
        lambda contract: _coverage(contract, review_status="PENDING"),
        lambda contract: _coverage(contract, covered_node_ids=("A",)),
    ],
)
def test_stale_unreviewed_or_incomplete_coverage_is_refused(coverage) -> None:
    contract = _contract()
    result = evaluate_w24_l2(
        contract,
        mode="CODE_BUILD",
        coverage=coverage(contract),
        grant_evidence=GrantEvidence(B2_GRANT_ID, "fixture", "fixture"),
    )

    assert result.coverage_accepted is False
    assert result.status == "CODE_BUILD_REFUSED"
    assert result.reason == "COVERAGE_NOT_ACCEPTED"


def test_other_node_coverage_cannot_be_used_for_requested_node() -> None:
    contract = _contract()
    result = evaluate_w24_l2(
        contract,
        mode="CODE_BUILD",
        node_id="A",
        coverage=_coverage(contract, covered_node_ids=("B",)),
        grant_evidence=GrantEvidence(B2_GRANT_ID, "fixture", "fixture"),
    )

    assert result.status == "CODE_BUILD_REFUSED"
    assert result.reason == "COVERAGE_NOT_ACCEPTED"


def test_unknown_node_is_refused() -> None:
    with pytest.raises(ValueError, match="unknown W24 node"):
        evaluate_w24_l2(_contract(), mode="EXISTING_EVIDENCE_ONLY", node_id="C")


def test_code_build_does_not_accept_an_unreviewed_adapter_object() -> None:
    contract = _contract()
    result = evaluate_w24_l2(
        contract,
        mode="CODE_BUILD",
        coverage=_coverage(contract),
        grant_evidence=GrantEvidence(B2_GRANT_ID, "fixture", "fixture"),
        trusted_adapter=object(),
    )

    assert result.status == "CODE_BUILD_BLOCKED"
    assert result.reason == "A2_ADAPTER_UNAVAILABLE"
