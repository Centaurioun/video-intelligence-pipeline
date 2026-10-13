"""Fake-only tests for the bounded VIP V2 A4 admission candidate."""

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone

import pytest

from vip_v2_portfolio.admission import (
    AdmissionStatus,
    AuthoritySnapshot,
    LeaseSnapshot,
    commit_admission,
    evaluate_admission,
)
from vip_v2_portfolio.contracts import AdmissionIntent, ControlContractError, PrepHandoff
from vip_v2_portfolio.grants import TrustedGrantBinding
from vip_v2_portfolio.journal import JournalConflict


NOW = datetime(2026, 10, 13, 12, 0, tzinfo=timezone.utc)
PATHS = (
    "scripts/vip_v2_portfolio/admission.py",
    "tests/scripts/test_vip_v2_admission.py",
)
COMMAND = (
    "PYTHONPATH=scripts "
    "/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python "
    "-m pytest tests/scripts/test_vip_v2_admission.py -q"
)
RESOURCE = "LIGHTWEIGHT_CPU_TEST/A4"
_UNSET = object()


def _intent(**changes):
    values = dict(
        portfolio_id="vip-v2-execution-portfolio-20261009-v1",
        h0_id="H0",
        node_id="A4",
        source_sha="a" * 40,
        contract_sha="b" * 64,
        grant_id="VIPV2-OWNER-20261013-CONTROL-A-SOURCE-TEST",
        attempt_id="attempt-a4-1",
        requested_paths=PATHS,
        resource_keys=(RESOURCE,),
    )
    values.update(changes)
    return AdmissionIntent(**values)


def _authority(**changes):
    values = dict(
        source_sha="a" * 40,
        contract_sha="b" * 64,
        source_accepted=True,
        observed_at=NOW - timedelta(minutes=1),
        expires_at=NOW + timedelta(minutes=10),
    )
    values.update(changes)
    return AuthoritySnapshot(**values)


def _lease(**changes):
    values = dict(
        resource_keys=(RESOURCE,),
        conflicts=(),
        verified_claim=True,
        observed_at=NOW - timedelta(minutes=1),
        expires_at=NOW + timedelta(minutes=10),
    )
    values.update(changes)
    return LeaseSnapshot(**values)


def _grant_binding(**changes):
    values = dict(
        grant_id="VIPV2-OWNER-20261013-CONTROL-A-SOURCE-TEST",
        source_sha="a" * 40,
        node_id="A4",
        operation="write-and-test",
        paths=PATHS,
        command=COMMAND,
        resource=RESOURCE,
        expires_at="2026-10-27T20:59:00Z",
        revoked=False,
    )
    values.update(changes)
    return TrustedGrantBinding(**values)


def _trusted_verifier(_raw):
    return _grant_binding()


def _evaluate(*, intent=None, authority=None, lease=None, grant=_UNSET, verifier=_trusted_verifier):
    return evaluate_admission(
        intent or _intent(),
        authority=authority,
        lease=lease,
        grant={"owner": "fake"} if grant is _UNSET else grant,
        operation="write-and-test",
        paths=PATHS,
        command=COMMAND,
        resource=RESOURCE,
        now=NOW,
        trusted_binding_verifier=verifier,
    )


def test_plan_to_source_mapping_is_explicit_and_candidate_cannot_be_ready():
    """VerifiedGrant maps to accepted A2 binding; authority and lease snapshots
    are A4-owned immutable UNTRUSTED claims; JournalReceipt maps to the actual
    append return head. No source provides these planned types or trust.
    """
    decision = _evaluate(authority=_authority(), lease=_lease())
    assert decision.status is AdmissionStatus.ADMISSION_CANDIDATE
    assert decision.status is not AdmissionStatus.READY
    assert decision.grant_binding == _grant_binding()
    with pytest.raises(FrozenInstanceError):
        _authority().source_sha = "c" * 40
    with pytest.raises(FrozenInstanceError):
        _lease().resource_keys = ()


@pytest.mark.parametrize("authority", [None, _authority(source_sha="c" * 40), _authority(source_accepted=False)])
def test_absent_mismatched_or_unaccepted_authority_refuses(authority):
    decision = _evaluate(authority=authority, lease=_lease())
    assert decision.status is AdmissionStatus.REFUSED


def test_stale_authority_refuses():
    decision = _evaluate(
        authority=_authority(expires_at=NOW - timedelta(seconds=1)), lease=_lease()
    )
    assert decision.status is AdmissionStatus.REFUSED


def test_missing_grant_refuses_even_with_fake_trusted_verifier():
    decision = _evaluate(authority=_authority(), lease=_lease(), grant=None)
    assert decision.status is AdmissionStatus.REFUSED


def test_missing_trusted_binding_verifier_refuses():
    decision = _evaluate(authority=_authority(), lease=_lease(), verifier=None)
    assert decision.status is AdmissionStatus.REFUSED


@pytest.mark.parametrize(
    "binding",
    [
        _grant_binding(expires_at="2026-10-13T11:59:59Z"),
        _grant_binding(revoked=True),
        _grant_binding(source_sha="c" * 40),
        _grant_binding(paths=("other.py",)),
    ],
)
def test_expired_revoked_or_mismatched_trusted_grant_refuses(binding):
    decision = _evaluate(
        authority=_authority(),
        lease=_lease(),
        verifier=lambda _raw: binding,
    )
    assert decision.status is AdmissionStatus.REFUSED


@pytest.mark.parametrize(
    "lease",
    [
        _lease(conflicts=(RESOURCE,)),
        _lease(resource_keys=("LIGHTWEIGHT_CPU_TEST/OTHER",)),
        _lease(expires_at=NOW - timedelta(seconds=1)),
        _lease(verified_claim=False),
    ],
)
def test_conflicting_stale_mismatched_or_unverified_lease_claims_refuse(lease):
    decision = _evaluate(authority=_authority(), lease=lease)
    assert decision.status is AdmissionStatus.REFUSED


def test_prep_handoff_is_advisory_and_cannot_admit():
    handoff = PrepHandoff(
        classification="PROPOSAL_ONLY",
        grant_ref=None,
        portfolio_id="vip-v2-execution-portfolio-20261009-v1",
        h0_id="H0",
        node_id="A4",
        source_sha="a" * 40,
        contract_sha="b" * 64,
        evidence=("all claimed",),
        missing=("accepted authority source", "global lease source"),
        reviewer="independent-review",
        stale_triggers=("source change",),
    )
    decision = _evaluate(authority=handoff, lease=_lease())
    assert decision.status is AdmissionStatus.REFUSED
    assert decision.status is not AdmissionStatus.READY


class FakeJournal:
    def __init__(self, result="actual-head"):
        self.result = result
        self.calls = []

    def append(self, payload, *, expected_head):
        self.calls.append((payload, expected_head))
        if expected_head == "stale-head":
            raise JournalConflict("head changed")
        return self.result


def test_commit_returns_only_real_journal_head_and_preserves_expected_head():
    journal = FakeJournal()
    result = commit_admission(journal, {"event": "candidate"}, expected_head="old-head")
    assert result == "actual-head"
    assert journal.calls == [({"event": "candidate"}, "old-head")]


def test_commit_propagates_journal_head_conflict_without_synthetic_receipt():
    journal = FakeJournal()
    with pytest.raises(JournalConflict):
        commit_admission(journal, {"event": "candidate"}, expected_head="stale-head")
