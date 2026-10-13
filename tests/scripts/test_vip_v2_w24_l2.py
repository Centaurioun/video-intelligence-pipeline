from __future__ import annotations

from dataclasses import dataclass

import pytest

from vip_v2_portfolio.w24_l2 import (
    B2_GRANT_ID,
    ClosureEvidence,
    ReviewEvidence,
    coverage_review_digest,
    evaluate_w24_l2,
)
from vip_v2_portfolio.w24_schema import GrantEvidence, W24Contract


TARGET = "M3-SYNTHETIC-CONTRACT"
OTHER = "M5-PORTABLE-METRIC-ORACLE"


def _contract() -> W24Contract:
    return W24Contract(
        node_count=2,
        edge_count=0,
        status="CANDIDATE_NOT_ADOPTED",
        schema_version="fixture-v1",
        original_dag_sha="a" * 40,
        node_ids=(TARGET, OTHER),
        edge_pairs=(),
        edge_triples=(),
    )


def _coverage(contract: W24Contract, node_id: str = TARGET) -> ClosureEvidence:
    return ClosureEvidence(
        contract_sha=contract.original_dag_sha,
        schema_version=contract.schema_version,
        covered_node_ids=(node_id,),
    )


@dataclass
class _FakeReviewVerifier:
    reviewer_id: str
    accepted_digest: str

    def verify(self, evidence: ReviewEvidence) -> bool:
        return (
            evidence.reviewer_id == self.reviewer_id
            and evidence.disposition == "ACCEPTED"
            and evidence.coverage_digest == self.accepted_digest
            and evidence.evidence_ref == "fixture:independent-review"
        )


def _review(contract: W24Contract, coverage: ClosureEvidence, *, node_id: str = TARGET) -> ReviewEvidence:
    return ReviewEvidence(
        reviewer_id="reviewer:independent-1",
        disposition="ACCEPTED",
        coverage_digest=coverage_review_digest(contract, node_id, coverage),
        evidence_ref="fixture:independent-review",
    )


def _verifier(contract: W24Contract, coverage: ClosureEvidence) -> _FakeReviewVerifier:
    return _FakeReviewVerifier(
        reviewer_id="reviewer:independent-1",
        accepted_digest=coverage_review_digest(contract, TARGET, coverage),
    )


def test_evidence_only_closes_only_with_exact_reviewed_coverage_and_no_grant() -> None:
    contract = _contract()
    coverage = _coverage(contract)
    result = evaluate_w24_l2(
        contract,
        mode="EXISTING_EVIDENCE_ONLY",
        node_id=TARGET,
        coverage=coverage,
        review_evidence=_review(contract, coverage),
        review_verifier=_verifier(contract, coverage),
    )

    assert result.status == "EXISTING_EVIDENCE_ONLY"
    assert result.coverage_accepted is True
    assert result.code_build_allowed is False


def test_evidence_only_never_reports_closure_without_review_evidence() -> None:
    contract = _contract()
    result = evaluate_w24_l2(
        contract,
        mode="EXISTING_EVIDENCE_ONLY",
        node_id=TARGET,
        coverage=_coverage(contract),
    )

    assert result.status == "EVIDENCE_ONLY_NOT_CLOSED"
    assert result.coverage_accepted is False
    assert result.code_build_allowed is False


@pytest.mark.parametrize(
    "reviewer_id,disposition",
    [("reviewer:forged", "ACCEPTED"), ("reviewer:independent-1", "REVISE")],
)
def test_forged_reviewer_identity_or_disposition_is_rejected_by_injected_verifier(
    reviewer_id: str, disposition: str
) -> None:
    contract = _contract()
    coverage = _coverage(contract)
    review = _review(contract, coverage)
    verifier = _verifier(contract, coverage)
    forged = ReviewEvidence(
        reviewer_id=reviewer_id,
        disposition=disposition,
        coverage_digest=review.coverage_digest,
        evidence_ref=review.evidence_ref,
    )

    result = evaluate_w24_l2(
        contract,
        mode="EXISTING_EVIDENCE_ONLY",
        node_id=TARGET,
        coverage=coverage,
        review_evidence=forged,
        review_verifier=verifier,
    )

    assert result.status == "EVIDENCE_ONLY_NOT_CLOSED"
    assert result.reason == "REVIEW_NOT_VERIFIED"


def test_changed_coverage_does_not_match_immutable_review_digest() -> None:
    contract = _contract()
    reviewed = _coverage(contract)
    review = _review(contract, reviewed)
    changed = ClosureEvidence(
        contract_sha=contract.original_dag_sha,
        schema_version=contract.schema_version,
        covered_node_ids=(OTHER,),
    )

    result = evaluate_w24_l2(
        contract,
        mode="EXISTING_EVIDENCE_ONLY",
        node_id=TARGET,
        coverage=changed,
        review_evidence=review,
        review_verifier=_verifier(contract, reviewed),
    )

    assert result.status == "EVIDENCE_ONLY_NOT_CLOSED"
    assert result.reason == "COVERAGE_NOT_ACCEPTED"


@pytest.mark.parametrize(
    "coverage,review_node",
    [
        (lambda c: ClosureEvidence("b" * 40, c.schema_version, (TARGET,)), TARGET),
        (lambda c: ClosureEvidence(c.original_dag_sha, "stale-v0", (TARGET,)), TARGET),
        (lambda c: ClosureEvidence(c.original_dag_sha, c.schema_version, (OTHER,)), TARGET),
        (lambda c: ClosureEvidence(c.original_dag_sha, c.schema_version, (TARGET, TARGET)), TARGET),
        (lambda c: _coverage(c), OTHER),
    ],
)
def test_stale_incomplete_or_other_node_coverage_never_closes(coverage, review_node) -> None:
    contract = _contract()
    evidence = coverage(contract)
    review = _review(contract, evidence, node_id=review_node)
    result = evaluate_w24_l2(
        contract,
        mode="EXISTING_EVIDENCE_ONLY",
        node_id=TARGET,
        coverage=evidence,
        review_evidence=review,
        review_verifier=_verifier(contract, evidence),
    )

    assert result.status == "EVIDENCE_ONLY_NOT_CLOSED"
    assert result.coverage_accepted is False


def test_code_build_requires_exact_grant_and_verified_coverage_but_waits_for_a2() -> None:
    contract = _contract()
    coverage = _coverage(contract)
    review = _review(contract, coverage)
    result = evaluate_w24_l2(
        contract,
        mode="CODE_BUILD",
        node_id=TARGET,
        coverage=coverage,
        review_evidence=review,
        review_verifier=_verifier(contract, coverage),
        grant_evidence=GrantEvidence(B2_GRANT_ID, "fixture", "fixture"),
    )

    assert result.coverage_accepted is True
    assert result.status == "CODE_BUILD_BLOCKED"
    assert result.reason == "A2_ADAPTER_UNAVAILABLE"


def test_ungranted_build_is_refused() -> None:
    contract = _contract()
    coverage = _coverage(contract)
    result = evaluate_w24_l2(
        contract,
        mode="CODE_BUILD",
        node_id=TARGET,
        coverage=coverage,
        review_evidence=_review(contract, coverage),
        review_verifier=_verifier(contract, coverage),
        grant_evidence=GrantEvidence("OTHER-GRANT", "fixture", "fixture"),
    )

    assert result.status == "CODE_BUILD_REFUSED"
    assert result.reason == "EXACT_GRANT_REQUIRED"


def test_code_build_without_review_verifier_fails_closed() -> None:
    contract = _contract()
    coverage = _coverage(contract)
    result = evaluate_w24_l2(
        contract,
        mode="CODE_BUILD",
        node_id=TARGET,
        coverage=coverage,
        review_evidence=_review(contract, coverage),
        grant_evidence=GrantEvidence(B2_GRANT_ID, "fixture", "fixture"),
    )

    assert result.status == "CODE_BUILD_REFUSED"
    assert result.reason == "REVIEW_NOT_VERIFIED"


def test_unknown_or_unsupported_node_is_refused() -> None:
    contract = _contract()
    with pytest.raises(ValueError, match="unknown W24 node"):
        evaluate_w24_l2(contract, mode="EXISTING_EVIDENCE_ONLY", node_id="unknown")

    unsupported = W24Contract(
        node_count=1,
        edge_count=0,
        status=contract.status,
        schema_version=contract.schema_version,
        original_dag_sha=contract.original_dag_sha,
        node_ids=("M0-GATE-ROUTE",),
        edge_pairs=(),
        edge_triples=(),
    )
    with pytest.raises(ValueError, match="unsupported W24 L2 node"):
        evaluate_w24_l2(unsupported, mode="EXISTING_EVIDENCE_ONLY", node_id="M0-GATE-ROUTE")
