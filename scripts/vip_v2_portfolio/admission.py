"""Bounded VIP V2 A4 admission candidate.

Plan-to-source mapping:

* Planned ``VerifiedGrant`` maps to the accepted A2 ``TrustedGrantBinding``
  returned only by ``verify_owner_grant`` after its injected trusted-binding
  verifier accepts the supplied grant mapping.
* Planned ``AcceptedAuthoritySnapshot`` maps to this module's immutable,
  explicitly UNTRUSTED ``AuthoritySnapshot`` input. Its claims cannot prove
  source acceptance or current authority.
* Planned ``LeaseSnapshot`` maps to this module's immutable, explicitly
  UNTRUSTED ``LeaseSnapshot`` claims. They cannot reserve a global lease.
* Planned ``JournalReceipt`` has no synthetic receipt type. Commit calls
  ``AppendOnlyJournal.append`` and returns only its actual new-head string.

This module does not authenticate owners, reserve active leases, perform
production Git CAS, or transition work to READY. A passing evaluation is only
an ADMISSION_CANDIDATE; missing, inconsistent, or stale evidence is refused.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from .attempt_registry import AttemptRegistry, AttemptRegistryError
from .contracts import AdmissionIntent, ControlContractError
from .grants import TrustedGrantBinding, verify_owner_grant
from .git_source_binding import GitSourceExpectation, GitSourceMeasurement, measure_git_source
from .journal import AppendOnlyJournal
from .lease_registry import LeaseRegistryError
from .profile_a_grant_bridge import (
    ATTEMPT_STATUS,
    OPERATION_STATUS,
    SOURCE_BINDING_STATUS,
    ProfileAGrantBridgeResult,
)


class AdmissionStatus(str, Enum):
    """A4's non-operational admission outcome vocabulary."""

    ADMISSION_CANDIDATE = "ADMISSION_CANDIDATE"
    REFUSED = "REFUSED"
    READY = "READY"  # Reserved vocabulary only; evaluate_admission never emits it.


@dataclass(frozen=True, slots=True)
class AuthoritySnapshot:
    """Immutable A4 input claims; never evidence of trusted authority."""

    source_sha: str
    contract_sha: str
    source_accepted: bool
    observed_at: datetime
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class LeaseSnapshot:
    """Immutable A4 lease claims; never a global reservation or trusted lease."""

    resource_keys: tuple[str, ...]
    conflicts: tuple[str, ...]
    verified_claim: bool
    observed_at: datetime
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class AdmissionDecision:
    status: AdmissionStatus
    grant_binding: TrustedGrantBinding | None
    refusal: str | None
    journal_head: str | None = None


def _fresh_window(observed_at: object, expires_at: object, now: datetime) -> bool:
    if not isinstance(observed_at, datetime) or not isinstance(expires_at, datetime):
        return False
    if (
        observed_at.tzinfo is None
        or observed_at.utcoffset() is None
        or expires_at.tzinfo is None
        or expires_at.utcoffset() is None
    ):
        return False
    return observed_at <= now < expires_at


def _refused(reason: str) -> AdmissionDecision:
    return AdmissionDecision(AdmissionStatus.REFUSED, None, reason)


def evaluate_profile_a_admission(
    intent: AdmissionIntent,
    *,
    bridge: ProfileAGrantBridgeResult | None,
    source_expectation: GitSourceExpectation | None,
    authority: AuthoritySnapshot | None,
    lease: LeaseSnapshot | None,
    attempt_registry: AttemptRegistry | None,
    expected_journal_head: str | None,
    now: datetime | None,
) -> AdmissionDecision:
    """Compose Profile A, measured Git identity and one local attempt append.

    The result is an advisory synthetic A4 candidate only. Authority and lease
    snapshots remain caller claims; the journal is local synthetic state.
    """
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        return _refused("current admission time must be timezone-aware")
    if type(intent) is not AdmissionIntent:
        return _refused("Profile A admission intent is missing or invalid")
    if type(bridge) is not ProfileAGrantBridgeResult or not bridge._has_verified_provenance():
        return _refused("Profile A bridge verification provenance is required")
    if (
        bridge.attempt_status != ATTEMPT_STATUS
        or bridge.operation_status != OPERATION_STATUS
        or bridge.source_binding_status != SOURCE_BINDING_STATUS
    ):
        return _refused("Profile A bridge labels are invalid")
    binding = bridge.binding
    profile = bridge.profile_a_grant
    if (
        type(binding) is not TrustedGrantBinding
        or binding.portfolio_id != intent.portfolio_id
        or binding.h0_id != intent.h0_id
        or binding.node_id != intent.node_id
        or binding.grant_id != intent.grant_id
        or binding.attempt_id != intent.attempt_id
        or binding.source_sha != intent.source_sha
        or binding.source_tree is None
        or binding.intent_contract_name is None
        or binding.consumed_contracts is None
        or binding.operation is None
        or not binding.paths
        or not binding.command_argv
        or binding.resource not in intent.resource_keys
        or binding.issuer_id is None
        or binding.signature_namespace != "vip-v2-owner-grant-v1"
        or binding.time_assurance != "LOCAL_OS_CLOCK_ASSUMED"
        or binding.trust_capability != "LOCAL_CONSISTENCY_ONLY"
        or binding.rollback_status != "WHOLE_STATE_ROLLBACK_NOT_CERTIFIED"
        or binding.revoked is not False
        or binding.resolved_at is None
    ):
        return _refused("Profile A binding does not match the exact intent or assurance contract")
    contracts = dict(binding.consumed_contracts)
    if (
        contracts.get(binding.intent_contract_name) != intent.contract_sha
        or tuple(binding.paths) != tuple(intent.requested_paths)
        or tuple(intent.resource_keys) != (binding.resource,)
        or profile.grant_id != intent.grant_id
        or profile.attempt_id != intent.attempt_id
        or profile.source_commit != intent.source_sha
        or profile.source_tree != binding.source_tree
        or profile.issuer_id != binding.issuer_id
        or profile.revocation_sequence != binding.revocation_sequence
        or profile.revocation_snapshot_digest != binding.revocation_snapshot_digest
    ):
        return _refused("Profile A signed scope differs from the intent")
    if not isinstance(binding.resolved_at, datetime) or binding.resolved_at.tzinfo is None or binding.resolved_at.utcoffset() is None:
        return _refused("Profile A local OS clock evidence is unavailable")

    if type(source_expectation) is not GitSourceExpectation:
        return _refused("explicit Git source expectation is required")
    if (
        source_expectation.head_commit != intent.source_sha
        or source_expectation.head_tree != binding.source_tree
    ):
        return _refused("expected Git commit/tree differs from the signed Profile A scope")
    try:
        measurement = measure_git_source(source_expectation)
    except Exception as exc:
        return _refused(f"local Git source measurement failed: {exc}")
    if (
        type(measurement) is not GitSourceMeasurement
        or measurement.status != "MEASURED"
        or measurement.evidence != "MEASURED"
        or measurement.clean is not True
        or measurement.has_untracked is not False
        or measurement.head_commit != intent.source_sha
        or measurement.head_tree != binding.source_tree
        or measurement.branch != source_expectation.branch
        or measurement.ref_target != source_expectation.ref_target
        or measurement.repository_root is None
        or measurement.git_dir is None
        or measurement.worktree_identity is None
        or measurement.native_evidence is not None
        or measurement.grant_eligible is not False
    ):
        return _refused("measured Git source/worktree identity is stale, dirty or mismatched")

    if not isinstance(authority, AuthoritySnapshot) or (
        authority.source_sha != intent.source_sha
        or authority.contract_sha != intent.contract_sha
        or authority.source_accepted is not True
        or not _fresh_window(authority.observed_at, authority.expires_at, now)
    ):
        return _refused("untrusted authority snapshot is missing, stale or mismatched")
    if not isinstance(lease, LeaseSnapshot) or (
        lease.resource_keys != (binding.resource,)
        or lease.conflicts
        or lease.verified_claim is not True
        or not _fresh_window(lease.observed_at, lease.expires_at, now)
    ):
        return _refused("untrusted lease snapshot is missing, stale or mismatched")
    if type(attempt_registry) is not AttemptRegistry:
        return _refused("local synthetic AttemptRegistry is required")
    try:
        new_head = attempt_registry.consume(intent, bridge, expected_head=expected_journal_head)
    except (AttemptRegistryError, LeaseRegistryError, ControlContractError) as exc:
        return _refused(f"synthetic attempt/lease transition refused: {exc}")
    except Exception as exc:
        return _refused(f"synthetic journal transition refused: {exc}")
    if not isinstance(new_head, str) or not new_head:
        return _refused("synthetic attempt transition returned no journal head")
    return AdmissionDecision(
        AdmissionStatus.ADMISSION_CANDIDATE,
        binding,
        None,
        journal_head=new_head,
    )


def evaluate_admission(
    intent: AdmissionIntent,
    *,
    authority: AuthoritySnapshot | None,
    lease: LeaseSnapshot | None,
    grant: Mapping[str, object] | None,
    operation: str,
    paths: tuple[str, ...],
    command: str,
    resource: str,
    now: datetime,
    trusted_binding_verifier,
) -> AdmissionDecision:
    """Return only an advisory candidate or a refusal; never ``READY``."""
    if not isinstance(intent, AdmissionIntent):
        return _refused("admission intent is missing or invalid")
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        return _refused("current time must be timezone-aware")

    if not isinstance(authority, AuthoritySnapshot):
        return _refused("untrusted authority snapshot is missing")
    if (
        authority.source_sha != intent.source_sha
        or authority.contract_sha != intent.contract_sha
        or authority.source_accepted is not True
    ):
        return _refused("untrusted authority claims do not match the intent")
    if not _fresh_window(authority.observed_at, authority.expires_at, now):
        return _refused("untrusted authority claims are stale or invalid")

    if not isinstance(lease, LeaseSnapshot):
        return _refused("untrusted lease snapshot is missing")
    if (
        lease.resource_keys != (resource,)
        or tuple(intent.resource_keys) != (resource,)
        or lease.conflicts
        or lease.verified_claim is not True
    ):
        return _refused("untrusted lease claims are conflicting, unverified, or mismatched")
    if not _fresh_window(lease.observed_at, lease.expires_at, now):
        return _refused("untrusted lease claims are stale or invalid")

    try:
        binding = verify_owner_grant(
            intent,
            grant,
            operation=operation,
            paths=paths,
            command=command,
            resource=resource,
            now=now,
            trusted_binding_verifier=trusted_binding_verifier,
        )
    except ControlContractError as exc:
        return _refused(str(exc))

    return AdmissionDecision(
        status=AdmissionStatus.ADMISSION_CANDIDATE,
        grant_binding=binding,
        refusal=None,
    )


def commit_admission(
    journal: AppendOnlyJournal,
    payload: Mapping[str, object],
    *,
    expected_head: str | None,
) -> str:
    """Append through A3 and return exactly the journal's actual new head."""
    return journal.append(payload, expected_head=expected_head)
