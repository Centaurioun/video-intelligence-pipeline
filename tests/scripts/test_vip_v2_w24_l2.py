from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import pytest

from vip_v2_portfolio.w24_l2 import (
    B2_GRANT_ID,
    ClosureEvidence,
    w24_contract_fingerprint,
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
    _, _, _, _, kwargs = _build_context(
        contract,
        coverage=coverage,
        review_evidence=review,
        review_verifier=_verifier(contract, coverage),
    )
    result = evaluate_w24_l2(contract, mode="CODE_BUILD", node_id=TARGET, **kwargs)

    assert result.coverage_accepted is True
    assert result.status == "CODE_BUILD_BLOCKED"
    assert result.reason == "A2_VERIFIED_OPERATIONAL_BUILD_NOT_AUTHORIZED"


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


@dataclass(frozen=True)
class _AdmissionIntent:
    portfolio_id: str
    h0_id: str
    node_id: str
    source_sha: str
    contract_sha: str
    grant_id: str
    attempt_id: str
    requested_paths: tuple[str, ...]
    resource_keys: tuple[str, ...]


@dataclass(frozen=True)
class _TrustedBinding:
    grant_id: str
    source_sha: str
    node_id: str
    operation: str
    paths: tuple[str, ...]
    command: str
    resource: str
    expires_at: str
    revoked: bool


class _FakeA2Verifier:
    def __init__(self, *, expires_at="2026-10-27T20:59:00Z", revoked=False, reject=False):
        self.expires_at = expires_at
        self.revoked = revoked
        self.reject = reject
        self.call = None

    def __call__(
        self,
        intent,
        grant,
        *,
        operation,
        paths,
        command,
        resource,
        now,
        trusted_binding_verifier,
    ):
        self.call = {
            "intent": intent,
            "grant": grant,
            "operation": operation,
            "paths": paths,
            "command": command,
            "resource": resource,
            "now": now,
            "trusted_binding_verifier": trusted_binding_verifier,
        }
        if self.reject:
            raise ValueError("A2 rejected grant")
        return _TrustedBinding(
            grant_id=grant["grant_id"],
            source_sha=grant["source_sha"],
            node_id=grant["node_id"],
            operation=operation,
            paths=paths,
            command=command,
            resource=resource,
            expires_at=self.expires_at,
            revoked=self.revoked,
        )


_B2_PATHS = (
    "scripts/vip_v2_portfolio/w24_l2.py",
    "tests/scripts/test_vip_v2_w24_l2.py",
)
_B2_COMMAND = (
    "PYTHONPATH=scripts "
    "/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python "
    "-m pytest tests/scripts/test_vip_v2_w24_l2.py -q"
)
_B2_RESOURCE = "LIGHTWEIGHT_CPU_TEST/B2"
_NOW = datetime(2026, 10, 13, 12, 0, tzinfo=timezone.utc)


def _build_context(contract, **changes):
    grant_id = "VIPV2-OWNER-20261013-B2"
    source_sha = "c" * 40
    source_ref = "branch:vipv2-b2-reviewed-source"
    evidence_ref = "receipt:vipv2-b2-grant"
    grant = {
        "grant_id": grant_id,
        "portfolio_id": "vip-v2-execution-portfolio-20261009-v1",
        "h0_id": "H0",
        "attempt_id": "attempt-b2-1",
        "source_sha": source_sha,
        "source_ref": source_ref,
        "evidence_ref": evidence_ref,
        "contract_sha": w24_contract_fingerprint(contract),
        "node_id": TARGET,
        "operation": "CODE_BUILD",
        "paths": list(_B2_PATHS),
        "command": _B2_COMMAND,
        "resource": _B2_RESOURCE,
        "expires_at": "2026-10-27T20:59:00Z",
        "revoked": False,
    }
    grant.update(changes.pop("grant_changes", {}))
    intent = _AdmissionIntent(
        portfolio_id="vip-v2-execution-portfolio-20261009-v1",
        h0_id="H0",
        node_id=TARGET,
        source_sha=source_sha,
        contract_sha=w24_contract_fingerprint(contract),
        grant_id=grant_id,
        attempt_id="attempt-b2-1",
        requested_paths=_B2_PATHS,
        resource_keys=(_B2_RESOURCE,),
    )
    intent_changes = changes.pop("intent_changes", {})
    if intent_changes:
        from dataclasses import replace

        intent = replace(intent, **intent_changes)
    evidence = GrantEvidence(grant_id, source_ref, evidence_ref)
    verifier = changes.pop("a2_verifier", _FakeA2Verifier())
    trusted_verifier = changes.pop("trusted_binding_verifier", lambda _: object())
    kwargs = {
        "intent": intent,
        "grant": grant,
        "operation": "CODE_BUILD",
        "paths": _B2_PATHS,
        "command": _B2_COMMAND,
        "resource": _B2_RESOURCE,
        "now": _NOW,
        "trusted_binding_verifier": trusted_verifier,
        "a2_verifier": verifier,
        "grant_evidence": changes.pop("grant_evidence", evidence),
    }
    kwargs.update(changes)
    return intent, grant, evidence, verifier, kwargs


def _evaluate_build(contract, **changes):
    coverage = changes.pop("coverage", _coverage(contract))
    review_evidence = changes.pop("review_evidence", _review(contract, coverage))
    review_verifier = changes.pop("review_verifier", _verifier(contract, coverage))
    _, _, _, _, kwargs = _build_context(contract, **changes)
    kwargs.update(
        coverage=coverage,
        review_evidence=review_evidence,
        review_verifier=review_verifier,
    )
    return evaluate_w24_l2(
        contract,
        mode="CODE_BUILD",
        node_id=TARGET,
        **kwargs,
    )


def test_a2_abi_bridge_forwards_complete_context_and_still_blocks_build() -> None:
    contract = _contract()
    coverage = _coverage(contract)
    verifier = _FakeA2Verifier()
    _, grant, _, _, kwargs = _build_context(
        contract,
        coverage=coverage,
        review_evidence=_review(contract, coverage),
        review_verifier=_verifier(contract, coverage),
        a2_verifier=verifier,
    )

    result = evaluate_w24_l2(contract, mode="CODE_BUILD", node_id=TARGET, **kwargs)

    assert verifier.call == {
        "intent": kwargs["intent"],
        "grant": grant,
        "operation": "CODE_BUILD",
        "paths": _B2_PATHS,
        "command": _B2_COMMAND,
        "resource": _B2_RESOURCE,
        "now": _NOW,
        "trusted_binding_verifier": kwargs["trusted_binding_verifier"],
    }
    assert result.status == "CODE_BUILD_BLOCKED"
    assert result.code_build_allowed is False
    assert result.reason == "A2_VERIFIED_OPERATIONAL_BUILD_NOT_AUTHORIZED"


@pytest.mark.parametrize(
    "changes",
    [
        {"a2_verifier": None},
        {"trusted_binding_verifier": None},
        {"grant": None},
        {"intent": None},
    ],
)
def test_a2_bridge_missing_verifier_or_context_fails_closed(changes) -> None:
    result = _evaluate_build(_contract(), **changes)
    assert result.status == "CODE_BUILD_REFUSED"
    assert result.code_build_allowed is False


@pytest.mark.parametrize(
    "grant_changes",
    [
        {"grant_id": "OTHER"},
        {"source_ref": "branch:changed"},
        {"evidence_ref": "receipt:changed"},
        {"source_sha": "d" * 40},
        {"contract_sha": "e" * 64},
        {"node_id": OTHER},
    ],
)
def test_a2_bridge_reconciles_evidence_intent_and_full_grant_context(grant_changes) -> None:
    result = _evaluate_build(_contract(), grant_changes=grant_changes)
    assert result.status == "CODE_BUILD_REFUSED"
    assert result.code_build_allowed is False


@pytest.mark.parametrize(
    "intent_changes",
    [
        {"grant_id": "OTHER"},
        {"source_sha": "d" * 40},
        {"contract_sha": "e" * 64},
        {"node_id": OTHER},
        {"requested_paths": ("other.py",)},
        {"resource_keys": ("MODEL_MPS",)},
    ],
)
def test_a2_bridge_rejects_intent_drift(intent_changes) -> None:
    result = _evaluate_build(_contract(), intent_changes=intent_changes)
    assert result.status == "CODE_BUILD_REFUSED"


@pytest.mark.parametrize(
    "changes",
    [
        {"operation": "write-and-test"},
        {"paths": ("other.py",)},
        {"command": "pytest"},
        {"resource": "MODEL_MPS"},
        {"now": datetime(2026, 10, 13, 12, 0)},
    ],
)
def test_a2_bridge_rejects_unsupported_or_mismatched_scope(changes) -> None:
    result = _evaluate_build(_contract(), **changes)
    assert result.status == "CODE_BUILD_REFUSED"


@pytest.mark.parametrize(
    "a2_verifier",
    [
        _FakeA2Verifier(reject=True),
        _FakeA2Verifier(expires_at="2026-10-13T11:59:59Z"),
        _FakeA2Verifier(revoked=True),
        lambda *args, **kwargs: None,
    ],
)
def test_a2_rejection_expiry_revocation_or_invalid_abi_result_fails_closed(a2_verifier) -> None:
    result = _evaluate_build(_contract(), a2_verifier=a2_verifier)
    assert result.status == "CODE_BUILD_REFUSED"
    assert result.code_build_allowed is False


def test_a2_callable_exception_fails_closed() -> None:
    def broken(*args, **kwargs):
        raise RuntimeError("ABI failure")

    result = _evaluate_build(_contract(), a2_verifier=broken)
    assert result.status == "CODE_BUILD_REFUSED"
    assert result.reason == "A2_VERIFICATION_FAILED"


@pytest.mark.parametrize(
    "intent_changes",
    [
        {"portfolio_id": "other-portfolio"},
        {"h0_id": "other-h0"},
        {"attempt_id": ""},
        {"attempt_id": "other-attempt"},
    ],
)
def test_a2_bridge_refuses_wrong_portfolio_h0_or_empty_attempt(intent_changes) -> None:
    result = _evaluate_build(_contract(), intent_changes=intent_changes)
    assert result.status == "CODE_BUILD_REFUSED"
    assert result.reason == "A2_CONTEXT_MISMATCH"


@pytest.mark.parametrize(
    "grant_changes",
    [
        {"portfolio_id": "other-portfolio"},
        {"h0_id": "other-h0"},
        {"attempt_id": "other-attempt"},
        {"portfolio_id": None},
        {"h0_id": None},
        {"attempt_id": ""},
    ],
)
def test_a2_bridge_requires_grant_portfolio_h0_and_attempt_context(grant_changes) -> None:
    result = _evaluate_build(_contract(), grant_changes=grant_changes)
    assert result.status == "CODE_BUILD_REFUSED"
    assert result.reason == "A2_CONTEXT_MISMATCH"


@pytest.mark.parametrize(
    "grant_evidence,reason",
    [
        (GrantEvidence("OTHER", "branch:vipv2-b2-reviewed-source", "receipt:vipv2-b2-grant"), "EXACT_GRANT_REQUIRED"),
        (GrantEvidence(B2_GRANT_ID, "branch:changed", "receipt:vipv2-b2-grant"), "A2_CONTEXT_MISMATCH"),
        (GrantEvidence(B2_GRANT_ID, "branch:vipv2-b2-reviewed-source", "receipt:changed"), "A2_CONTEXT_MISMATCH"),
        (None, "EXACT_GRANT_REQUIRED"),
    ],
)
def test_b0_grant_evidence_must_match_full_grant_mapping(grant_evidence, reason) -> None:
    result = _evaluate_build(_contract(), grant_evidence=grant_evidence)
    assert result.status == "CODE_BUILD_REFUSED"
    assert result.reason == reason
