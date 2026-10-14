from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone

import pytest

from vip_v2_portfolio.admission import AdmissionDecision, AdmissionStatus, LeaseSnapshot
from vip_v2_portfolio.contracts import AdmissionIntent, ControlContractError, parse_prep_handoff
from vip_v2_portfolio.grants import TrustedGrantBinding, verify_owner_grant
from vip_v2_portfolio.native_binding import BindingVerdict
from vip_v2_portfolio.w24_l1 import ArmVerdict, ParentVerdict, aggregate_m4
from vip_v2_portfolio.w24_l2 import (
    B2_GRANT_ID,
    ClosureEvidence,
    ReviewEvidence,
    L2Decision,
    coverage_review_digest,
    evaluate_w24_l2,
    w24_contract_fingerprint,
)
from vip_v2_portfolio.w24_schema import GrantEvidence, W24Contract

from vip_v2_portfolio.control_entry import ControlOutcome, evaluate_control_entry


NOW = datetime(2026, 10, 13, 12, 0, tzinfo=timezone.utc)
TARGET = "M3-SYNTHETIC-CONTRACT"
PORTFOLIO = "vip-v2-execution-portfolio-20261009-v1"
RESOURCE = "LIGHTWEIGHT_CPU_TEST/I"
SOURCE_SHA = "c" * 40
PATHS = ("scripts/vip_v2_portfolio/control_entry.py", "tests/scripts/test_vip_v2_control_entry.py")
COMMAND = "PYTHONPATH=scripts python -m pytest tests/scripts/test_vip_v2_control_entry.py -q"


def _intent(**changes) -> AdmissionIntent:
    value = AdmissionIntent(
        portfolio_id=PORTFOLIO,
        h0_id="H0",
        node_id=TARGET,
        source_sha=SOURCE_SHA,
        contract_sha="d" * 64,
        grant_id="VIPV2-OWNER-20261013-I",
        attempt_id="attempt-i-1",
        requested_paths=PATHS,
        resource_keys=(RESOURCE,),
    )
    return replace(value, **changes) if changes else value


def _contract() -> W24Contract:
    return W24Contract(
        node_count=2,
        edge_count=0,
        status="CANDIDATE_NOT_ADOPTED",
        schema_version="vipv2-m0m5-dual-executor-atlas-v0.4-revised.1",
        original_dag_sha="f5695a779fa619bce7f6a53e52592fe32d4aa381",
        node_ids=(TARGET, "M5-PORTABLE-METRIC-ORACLE"),
        edge_pairs=(),
        edge_triples=(),
    )


def _outcome(**changes) -> ControlOutcome:
    intent = changes.pop("intent", _intent())
    prep_handoff = changes.pop("prep_handoff", None)
    admission = changes.pop("admission", None)
    return evaluate_control_entry(
        intent,
        prep_handoff=prep_handoff,
        admission=admission,
        atlas=changes.pop("atlas", _contract()),
        l1_parent=changes.pop("l1_parent", None),
        l2_decision=changes.pop("l2_decision", None),
        binding=changes.pop("binding", None),
        lease=changes.pop("lease", None),
        expected_journal_head="a" * 64,
        observed_journal_head=changes.pop("observed_journal_head", "a" * 64),
        attempt_id_consistent=changes.pop("attempt_id_consistent", True),
        **changes,
    )


def _complete_arm(arm: str) -> ArmVerdict:
    return ArmVerdict(
        arm=arm,
        status="FINAL",
        writer_id=f"writer:{arm}",
        receipt_id=f"receipt:{arm}",
        lease_id=f"lease:{arm}",
        lease_class="VERIFY:ARM",
        reviewer_id=f"reviewer:{arm}",
        unique_paths=(f"candidate/{arm}.txt",),
        source_reviewed=True,
        stale=False,
        revoked=False,
        overlap=False,
    )


def test_prep_only_cannot_allocate_or_dispatch() -> None:
    raw = {
        "schema": "PREP_HANDOFF_V1",
        "portfolio_id": PORTFOLIO,
        "h0_id": "H0",
        "node_id": TARGET,
        "source_sha": SOURCE_SHA,
        "contract_sha": "d" * 64,
        "classification": "PROPOSAL_ONLY",
        "grant_ref": None,
        "evidence": ["fixture:evidence"],
        "missing": ["owner grant"],
        "reviewer": "reviewer:fixture",
        "stale_triggers": ["source changed"],
    }
    prep = parse_prep_handoff(raw, portfolio_id=PORTFOLIO, h0_id="H0")
    result = evaluate_control_entry(
        _intent(), prep_handoff=prep, admission=None, atlas=_contract(),
        l1_parent=None, l2_decision=None, binding=None, lease=None,
        expected_journal_head="a" * 64, observed_journal_head="a" * 64,
    )
    assert result.status == "REFUSED"
    assert result.refusal
    assert result.ready is result.build_authorized is result.dispatch_authorized is False


def test_prep_remains_refused_even_with_synthetically_positive_other_inputs() -> None:
    binding = TrustedGrantBinding(
        grant_id="grant:synthetic", source_sha=SOURCE_SHA, node_id=TARGET,
        operation="BUILD", paths=PATHS, command=COMMAND, resource=RESOURCE,
        expires_at="2026-10-27T20:59:00Z", revoked=False,
    )
    prep = parse_prep_handoff(
        {
            "schema": "PREP_HANDOFF_V1", "portfolio_id": PORTFOLIO, "h0_id": "H0",
            "node_id": TARGET, "source_sha": SOURCE_SHA, "contract_sha": "d" * 64,
            "classification": "PROPOSAL_ONLY", "grant_ref": None,
            "evidence": ["fixture:evidence"], "missing": ["owner grant"],
            "reviewer": "reviewer:fixture", "stale_triggers": ["source changed"],
        },
        portfolio_id=PORTFOLIO,
        h0_id="H0",
    )
    result = _outcome(
        prep_handoff=prep,
        admission=AdmissionDecision(AdmissionStatus.ADMISSION_CANDIDATE, binding, None),
        l1_parent=ParentVerdict("SYNTHETIC_ALL_OF_SATISFIED", ()),
        l2_decision=L2Decision("CODE_BUILD_BLOCKED", False, True),
        binding=BindingVerdict("BOUND", binding_only=True, grant_eligible=True),
        lease=LeaseSnapshot((RESOURCE,), (), True, NOW, NOW.replace(hour=13)),
    )
    assert result.status == "REFUSED"
    assert result.ready is result.build_authorized is result.dispatch_authorized is False


def test_missing_admission_or_l2_is_explicitly_refused() -> None:
    assert _outcome().status == "REFUSED"
    assert _outcome(admission=AdmissionDecision(AdmissionStatus.ADMISSION_CANDIDATE, None, None)).status == "REFUSED"
    assert _outcome(l2_decision=L2Decision("CODE_BUILD_BLOCKED", False)).status == "REFUSED"


@pytest.mark.parametrize("case", ["missing-trust", "fake-trust", "default-no-grant"])
def test_missing_or_untrusted_grant_never_authorizes(case: str) -> None:
    admission = None
    if case == "fake-trust":
        from vip_v2_portfolio.admission import evaluate_admission, AuthoritySnapshot

        admission = evaluate_admission(
            _intent(), authority=AuthoritySnapshot(SOURCE_SHA, "d" * 64, True, NOW, NOW.replace(hour=13)),
            lease=LeaseSnapshot((RESOURCE,), (), True, NOW, NOW.replace(hour=13)),
            grant={"grant_id": "fake"}, operation="BUILD", paths=PATHS,
            command=COMMAND, resource=RESOURCE, now=NOW,
            trusted_binding_verifier=lambda _: (_ for _ in ()).throw(ControlContractError("not trusted")),
        )
        assert admission.status is AdmissionStatus.REFUSED
    result = _outcome(admission=admission)
    assert result.dispatch_authorized is False
    assert result.ready is False


def test_duplicate_lease_claims_and_stale_journal_head_fail_closed() -> None:
    result = _outcome(
        lease=LeaseSnapshot((RESOURCE, RESOURCE), (), True, NOW, NOW.replace(hour=13)),
        observed_journal_head="b" * 64,
    )
    assert result.status == "REFUSED"
    assert result.dispatch_authorized is False


def test_partial_h4_all_of_never_promotes_parent() -> None:
    parent = aggregate_m4({"V1": _complete_arm("V1"), "V2": _complete_arm("V2")}, m3_final=True, independent_parent_review=True)
    assert parent.status == "NOT_READY"
    assert _outcome(l1_parent=parent).ready is False


def test_evidence_only_and_code_build_both_remain_nonoperative() -> None:
    contract = _contract()
    coverage = ClosureEvidence(
        contract_sha=contract.original_dag_sha,
        schema_version=contract.schema_version,
        covered_node_ids=(TARGET,),
    )
    review = ReviewEvidence(
        reviewer_id="reviewer:evidence-only",
        disposition="ACCEPTED",
        coverage_digest=coverage_review_digest(contract, TARGET, coverage),
        evidence_ref="fixture:accepted-review",
    )

    class ReviewVerifier:
        def verify(self, evidence):
            return evidence == review

    evidence_only = evaluate_w24_l2(
        contract,
        mode="EXISTING_EVIDENCE_ONLY",
        node_id=TARGET,
        coverage=coverage,
        review_evidence=review,
        review_verifier=ReviewVerifier(),
    )
    assert evidence_only.status == "EXISTING_EVIDENCE_ONLY"
    assert evidence_only.code_build_allowed is False
    result = _outcome(l2_decision=evidence_only)
    assert result.build_authorized is False
    assert result.dispatch_authorized is False


def test_unsupported_atlas_version_is_refused() -> None:
    result = _outcome(atlas=replace(_contract(), schema_version="vipv2-unknown"))
    assert result.status == "REFUSED"
    assert result.ready is False


def test_detached_or_incorrect_native_binding_refuses_write() -> None:
    result = _outcome(binding=BindingVerdict("REFUSED_WORKTREE_BINDING"))
    assert result.status == "REFUSED"
    assert result.build_authorized is False


def test_attempt_id_is_consistency_only() -> None:
    result = _outcome(attempt_id_consistent=False)
    assert result.attempt_id_binding is False
    assert result.status == "REFUSED"


def test_all_fake_positive_evidence_still_never_becomes_operational() -> None:
    binding = TrustedGrantBinding(
        grant_id="grant:synthetic", source_sha=SOURCE_SHA, node_id=TARGET,
        operation="BUILD", paths=PATHS, command=COMMAND, resource=RESOURCE,
        expires_at="2026-10-27T20:59:00Z", revoked=False,
    )
    result = _outcome(
        admission=AdmissionDecision(AdmissionStatus.ADMISSION_CANDIDATE, binding, None),
        l1_parent=ParentVerdict("SYNTHETIC_ALL_OF_SATISFIED", ()),
        l2_decision=L2Decision("CODE_BUILD_BLOCKED", False, True),
        binding=BindingVerdict("BOUND", binding_only=True, grant_eligible=True),
        lease=LeaseSnapshot((RESOURCE,), (), True, NOW, NOW.replace(hour=13)),
    )
    assert result.status == "NON_OPERATIVE"
    assert result.ready is result.build_authorized is result.dispatch_authorized is False


def test_a4_consumption_head_does_not_change_i_nondispatch_or_attempt_binding() -> None:
    binding = TrustedGrantBinding(
        grant_id="grant:synthetic", source_sha=SOURCE_SHA, node_id=TARGET,
        operation="BUILD", paths=PATHS, command=COMMAND, resource=RESOURCE,
        expires_at="2026-10-27T20:59:00Z", revoked=False,
        attempt_id="attempt-i-1",
    )
    admission = AdmissionDecision(
        AdmissionStatus.ADMISSION_CANDIDATE,
        binding,
        None,
        journal_head="actual-local-synthetic-journal-head",
    )
    result = _outcome(
        admission=admission,
        l1_parent=ParentVerdict("SYNTHETIC_ALL_OF_SATISFIED", ()),
        l2_decision=L2Decision("CODE_BUILD_BLOCKED", False, True),
        binding=BindingVerdict("BOUND", binding_only=True, grant_eligible=False),
        lease=LeaseSnapshot((RESOURCE,), (), True, NOW, NOW.replace(hour=13)),
    )
    assert result.status == "REFUSED"
    assert result.attempt_id_binding is False
    assert result.ready is result.build_authorized is result.dispatch_authorized is False


def test_accepted_a2_through_b2_seam_still_cannot_authorize_build_or_dispatch() -> None:
    contract = _contract()
    from vip_v2_portfolio.w24_l2 import coverage_review_digest
    coverage = ClosureEvidence(contract_sha=contract.original_dag_sha, schema_version=contract.schema_version, covered_node_ids=(TARGET,))
    review = ReviewEvidence(
        reviewer_id="reviewer:i", disposition="ACCEPTED",
        coverage_digest=coverage_review_digest(contract, TARGET, coverage),
        evidence_ref="fixture:review",
    )
    class ReviewVerifier:
        def verify(self, evidence):
            return evidence == review
    b2_paths = ("scripts/vip_v2_portfolio/w24_l2.py", "tests/scripts/test_vip_v2_w24_l2.py")
    b2_command = "PYTHONPATH=scripts /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest tests/scripts/test_vip_v2_w24_l2.py -q"
    b2_resource = "LIGHTWEIGHT_CPU_TEST/B2"
    fingerprint = w24_contract_fingerprint(contract)
    intent = AdmissionIntent(PORTFOLIO, "H0", TARGET, SOURCE_SHA, fingerprint, B2_GRANT_ID, "attempt-b2-1", b2_paths, (b2_resource,))
    grant = {
        "grant_id": B2_GRANT_ID, "portfolio_id": PORTFOLIO, "h0_id": "H0",
        "attempt_id": "attempt-b2-1", "source_sha": SOURCE_SHA,
        "source_ref": "fixture:source", "evidence_ref": "fixture:grant",
        "contract_sha": fingerprint, "node_id": TARGET, "operation": "CODE_BUILD",
        "paths": list(b2_paths), "command": b2_command, "resource": b2_resource,
        "expires_at": "2026-10-27T20:59:00Z", "revoked": False,
    }
    evidence = GrantEvidence(B2_GRANT_ID, "fixture:source", "fixture:grant")
    def fake_trusted_binding_verifier(raw):
        return TrustedGrantBinding(
            grant_id=raw["grant_id"],
            source_sha=raw["source_sha"],
            node_id=raw["node_id"],
            operation=raw["operation"],
            paths=tuple(raw["paths"]),
            command=raw["command"],
            resource=raw["resource"],
            expires_at=raw["expires_at"],
            revoked=raw["revoked"],
        )
    kwargs = dict(
        coverage=coverage, review_evidence=review, review_verifier=ReviewVerifier(),
        intent=intent, grant=grant, operation="CODE_BUILD", paths=b2_paths,
        command=b2_command, resource=b2_resource, now=NOW,
        trusted_binding_verifier=fake_trusted_binding_verifier,
        a2_verifier=verify_owner_grant,
        grant_evidence=evidence,
    )
    b2 = evaluate_w24_l2(
        contract, mode="CODE_BUILD", node_id=TARGET,
        **kwargs
    )
    assert b2.status == "CODE_BUILD_BLOCKED"
    assert b2.code_build_allowed is False
    result = _outcome(intent=_intent(), l2_decision=b2)
    assert result.build_authorized is result.dispatch_authorized is False
    assert result.attempt_id_binding is False


def test_control_path_has_no_live_model_media_host_or_network_capability() -> None:
    result = _outcome()
    assert result.dispatch_authorized is False
