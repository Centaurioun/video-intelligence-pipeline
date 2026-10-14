"""Fake-only tests for the bounded VIP V2 A4 admission candidate."""

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone

import pytest

from vip_v2_portfolio import admission as admission_module
from vip_v2_portfolio.admission import (
    AdmissionStatus,
    AuthoritySnapshot,
    LeaseSnapshot,
    commit_admission,
    evaluate_admission,
)
from vip_v2_portfolio.contracts import AdmissionIntent, ControlContractError, PrepHandoff
from vip_v2_portfolio.grants import TrustedGrantBinding
from vip_v2_portfolio.attempt_registry import AttemptRegistry
from vip_v2_portfolio.git_source_binding import GitSourceExpectation, GitSourceMeasurement
from vip_v2_portfolio.journal import AppendOnlyJournal, RefSnapshot
from test_vip_v2_profile_a_grant_bridge import (
    RESOURCE as PROFILE_A_RESOURCE,
    SOURCE as PROFILE_A_SOURCE,
    TREE as PROFILE_A_TREE,
    CONTRACTS as PROFILE_A_CONTRACTS,
    intent as profile_a_intent,
    make_case as make_profile_a_case,
    verify as verify_profile_a,
)
import threading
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


class _MemoryStore:
    supports_atomic_expected_head = True

    def __init__(self):
        self.snapshot = RefSnapshot(None, b"")
        self.lock = threading.Lock()

    def read(self, _ref):
        return self.snapshot

    def publish(self, _ref, *, expected_head, new_head, content):
        with self.lock:
            if self.snapshot.head != expected_head:
                return False
            self.snapshot = RefSnapshot(new_head, content)
            return True


def _profile_a_admission_case(tmp_path, monkeypatch):
    case = make_profile_a_case(tmp_path, monkeypatch)
    bridge = verify_profile_a(case)
    store = _MemoryStore()
    journal = AppendOnlyJournal(store, "refs/test/a4-attempts")
    source_expectation = GitSourceExpectation(
        repository_root=str(tmp_path),
        head_commit=PROFILE_A_SOURCE,
        head_tree=PROFILE_A_TREE,
        branch="diag/a4-source",
        ref_target=PROFILE_A_SOURCE,
        expected_source_identity="caller-supplied/opaque",
    )
    measured = GitSourceMeasurement(
        status="MEASURED",
        repository_root=str(tmp_path.resolve()),
        git_dir=str(tmp_path / ".git"),
        worktree_identity=str(tmp_path / ".git"),
        head_commit=PROFILE_A_SOURCE,
        head_tree=PROFILE_A_TREE,
        branch="diag/a4-source",
        ref_target=PROFILE_A_SOURCE,
        clean=True,
        has_untracked=False,
        expected_source_identity="caller-supplied/opaque",
        evidence="MEASURED",
        native_evidence=None,
        grant_eligible=False,
    )
    monkeypatch.setattr(admission_module, "measure_git_source", lambda _expectation: measured, raising=False)
    return case, bridge, source_expectation, journal, AttemptRegistry(journal), measured


def _evaluate_profile_a(case, bridge, source_expectation, registry, **changes):
    fn = getattr(admission_module, "evaluate_profile_a_admission", None)
    assert callable(fn), "A4 Profile A composition entry point is not implemented"
    intent_value = changes.pop("intent", profile_a_intent())
    authority = changes.pop("authority", _authority(source_sha=PROFILE_A_SOURCE, contract_sha=PROFILE_A_CONTRACTS["task-packet"]))
    lease = changes.pop("lease", _lease(resource_keys=(PROFILE_A_RESOURCE,)))
    expected_head = changes.pop("expected_journal_head", None)
    now = changes.pop("now", bridge.binding.resolved_at)
    return fn(
        intent_value,
        bridge=bridge,
        source_expectation=source_expectation,
        authority=authority,
        lease=lease,
        attempt_registry=registry,
        expected_journal_head=expected_head,
        now=now,
        **changes,
    )


def test_profile_a_composition_measures_source_then_consumes_once_as_nonoperative_candidate(tmp_path, monkeypatch):
    _case, bridge, expectation, journal, registry, _measured = _profile_a_admission_case(tmp_path, monkeypatch)
    decision = _evaluate_profile_a(_case, bridge, expectation, registry)
    assert decision.status is AdmissionStatus.ADMISSION_CANDIDATE
    assert decision.status is not AdmissionStatus.READY
    assert decision.journal_head == journal._store.snapshot.head
    assert len(journal.entries()) == 1
    event = journal.entries()[0]["payload"]
    assert event["kind"] == "attempt_consumption"
    assert event["attempt_id"] == profile_a_intent().attempt_id
    assert event["trust_capability"] == "LOCAL_CONSISTENCY_ONLY"
    assert event["rollback_status"] == "WHOLE_STATE_ROLLBACK_NOT_CERTIFIED"
    assert event["time_assurance"] == "LOCAL_OS_CLOCK_ASSUMED"


def test_profile_a_snapshots_expired_at_admission_refuse_before_attempt_consumption(tmp_path, monkeypatch):
    _case, bridge, expectation, journal, registry, _measured = _profile_a_admission_case(tmp_path, monkeypatch)
    initial_head = journal._store.snapshot.head
    admission_now = NOW + timedelta(minutes=11)

    decision = _evaluate_profile_a(
        _case,
        bridge,
        expectation,
        registry,
        authority=_authority(
            source_sha=PROFILE_A_SOURCE,
            contract_sha=PROFILE_A_CONTRACTS["task-packet"],
            expires_at=NOW + timedelta(minutes=10),
        ),
        lease=_lease(resource_keys=(PROFILE_A_RESOURCE,), expires_at=NOW + timedelta(minutes=10)),
        now=admission_now,
    )

    assert decision.status is AdmissionStatus.REFUSED
    assert decision.journal_head is None
    assert journal._store.snapshot.head == initial_head
    assert journal.entries() == ()


def test_profile_a_snapshots_fresh_at_admission_remain_candidate(tmp_path, monkeypatch):
    _case, bridge, expectation, journal, registry, _measured = _profile_a_admission_case(tmp_path, monkeypatch)
    decision = _evaluate_profile_a(
        _case,
        bridge,
        expectation,
        registry,
        authority=_authority(
            source_sha=PROFILE_A_SOURCE,
            contract_sha=PROFILE_A_CONTRACTS["task-packet"],
            expires_at=NOW + timedelta(minutes=10),
        ),
        lease=_lease(resource_keys=(PROFILE_A_RESOURCE,), expires_at=NOW + timedelta(minutes=10)),
        now=NOW + timedelta(minutes=5),
    )

    assert decision.status is AdmissionStatus.ADMISSION_CANDIDATE
    assert decision.journal_head == journal._store.snapshot.head
    assert len(journal.entries()) == 1


@pytest.mark.parametrize("admission_now", [None, datetime(2026, 10, 13, 12, 0)])
def test_profile_a_missing_or_naive_admission_time_refuses_before_source_measurement(
    tmp_path, monkeypatch, admission_now
):
    _case, bridge, expectation, journal, registry, _measured = _profile_a_admission_case(tmp_path, monkeypatch)
    monkeypatch.setattr(
        admission_module,
        "measure_git_source",
        lambda _expectation: pytest.fail("source measurement must not run without valid admission time"),
    )

    decision = _evaluate_profile_a(
        _case,
        bridge,
        expectation,
        registry,
        now=admission_now,
    )

    assert decision.status is AdmissionStatus.REFUSED
    assert journal._store.snapshot.head is None
    assert journal.entries() == ()


@pytest.mark.parametrize("measurement_changes", [
    {"status": "REFUSED_DIRTY_WORKTREE"},
    {"head_commit": "c" * 40},
    {"head_tree": "d" * 40},
    {"branch": "other-branch"},
    {"clean": False},
    {"has_untracked": True},
    {"grant_eligible": True},
])
def test_profile_a_source_mismatch_refuses_before_consumption(tmp_path, monkeypatch, measurement_changes):
    _case, bridge, expectation, journal, registry, measured = _profile_a_admission_case(tmp_path, monkeypatch)
    monkeypatch.setattr(admission_module, "measure_git_source", lambda _expectation: __import__("dataclasses").replace(measured, **measurement_changes))
    decision = _evaluate_profile_a(_case, bridge, expectation, registry)
    assert decision.status is AdmissionStatus.REFUSED
    assert decision.journal_head is None
    assert journal.entries() == ()


def test_profile_a_forged_bridge_refuses_before_consumption(tmp_path, monkeypatch):
    from vip_v2_portfolio.profile_a_grant_bridge import ProfileAGrantBridgeResult
    _case, bridge, expectation, journal, registry, _measured = _profile_a_admission_case(tmp_path, monkeypatch)
    forged = ProfileAGrantBridgeResult(bridge.profile_a_grant, bridge.binding)
    decision = _evaluate_profile_a(_case, forged, expectation, registry)
    assert decision.status is AdmissionStatus.REFUSED
    assert journal.entries() == ()


@pytest.mark.parametrize("binding_changes", [
    {"source_tree": "e" * 40},
    {"time_assurance": "AUTHENTICATED_UTC"},
    {"trust_capability": "HARDWARE_MONOTONIC"},
    {"rollback_status": "ROLLBACK_PROTECTED"},
])
def test_profile_a_source_tree_and_assurance_drift_refuse_before_consumption(tmp_path, monkeypatch, binding_changes):
    from dataclasses import replace
    _case, bridge, expectation, journal, registry, _measured = _profile_a_admission_case(tmp_path, monkeypatch)
    altered = replace(bridge, binding=replace(bridge.binding, **binding_changes))
    decision = _evaluate_profile_a(_case, altered, expectation, registry)
    assert decision.status is AdmissionStatus.REFUSED
    assert journal.entries() == ()


@pytest.mark.parametrize("field", ["portfolio_id", "h0_id", "node_id", "source_sha", "contract_sha", "grant_id", "attempt_id", "requested_paths", "resource_keys"])
def test_profile_a_intent_drift_refuses_before_consumption(tmp_path, monkeypatch, field):
    _case, bridge, expectation, journal, registry, _measured = _profile_a_admission_case(tmp_path, monkeypatch)
    values = {field: "mismatch" if field not in {"requested_paths", "resource_keys"} else ("wrong.py",)}
    if field == "source_sha":
        values[field] = "c" * 40
    if field == "contract_sha":
        values[field] = "c" * 64
    decision = _evaluate_profile_a(_case, bridge, expectation, registry, intent=profile_a_intent(**values))
    assert decision.status is AdmissionStatus.REFUSED
    assert journal.entries() == ()


@pytest.mark.parametrize("snapshot", [
    _authority(source_sha="c" * 40),
    _authority(source_accepted=False),
    _authority(expires_at=NOW - timedelta(seconds=1)),
])
def test_profile_a_untrusted_authority_claims_refuse_before_consumption(tmp_path, monkeypatch, snapshot):
    _case, bridge, expectation, journal, registry, _measured = _profile_a_admission_case(tmp_path, monkeypatch)
    decision = _evaluate_profile_a(_case, bridge, expectation, registry, authority=snapshot)
    assert decision.status is AdmissionStatus.REFUSED
    assert journal.entries() == ()


@pytest.mark.parametrize("snapshot", [
    _lease(conflicts=(RESOURCE,)),
    _lease(resource_keys=("LIGHTWEIGHT_CPU_TEST/OTHER",)),
    _lease(verified_claim=False),
    _lease(expires_at=NOW - timedelta(seconds=1)),
])
def test_profile_a_untrusted_lease_claims_refuse_before_consumption(tmp_path, monkeypatch, snapshot):
    _case, bridge, expectation, journal, registry, _measured = _profile_a_admission_case(tmp_path, monkeypatch)
    decision = _evaluate_profile_a(_case, bridge, expectation, registry, lease=snapshot)
    assert decision.status is AdmissionStatus.REFUSED
    assert journal.entries() == ()


def test_profile_a_stale_expected_journal_head_refuses_without_new_transition(tmp_path, monkeypatch):
    _case, bridge, expectation, journal, registry, _measured = _profile_a_admission_case(tmp_path, monkeypatch)
    journal.append({"kind": "fixture_seed"}, expected_head=None)
    previous = journal._store.snapshot
    decision = _evaluate_profile_a(_case, bridge, expectation, registry, expected_journal_head=None)
    assert decision.status is AdmissionStatus.REFUSED
    assert journal._store.snapshot == previous
    assert len(journal.entries()) == 1


def test_profile_a_measurement_exception_refuses_without_consumption(tmp_path, monkeypatch):
    _case, bridge, expectation, journal, registry, _measured = _profile_a_admission_case(tmp_path, monkeypatch)
    monkeypatch.setattr(admission_module, "measure_git_source", lambda _expectation: (_ for _ in ()).throw(OSError("root changed")))
    decision = _evaluate_profile_a(_case, bridge, expectation, registry)
    assert decision.status is AdmissionStatus.REFUSED
    assert decision.journal_head is None
    assert journal.entries() == ()


@pytest.mark.parametrize("field,value", [
    ("head_commit", "e" * 40),
    ("head_tree", "e" * 40),
])
def test_profile_a_expected_source_identity_must_match_signed_scope_before_measurement(tmp_path, monkeypatch, field, value):
    from dataclasses import replace
    _case, bridge, expectation, journal, registry, _measured = _profile_a_admission_case(tmp_path, monkeypatch)
    altered = replace(expectation, **{field: value})
    decision = _evaluate_profile_a(_case, bridge, altered, registry)
    assert decision.status is AdmissionStatus.REFUSED
    assert decision.journal_head is None
    assert journal.entries() == ()
