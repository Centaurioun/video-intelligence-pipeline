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

from .contracts import AdmissionIntent, ControlContractError
from .grants import TrustedGrantBinding, verify_owner_grant
from .journal import AppendOnlyJournal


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
