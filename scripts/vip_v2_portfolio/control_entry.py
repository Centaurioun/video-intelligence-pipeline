"""Pure, fail-closed control evaluation; this module never admits or dispatches work."""

from dataclasses import dataclass

from .admission import AdmissionDecision, AdmissionStatus, LeaseSnapshot
from .contracts import AdmissionIntent, PrepHandoff
from .native_binding import BindingVerdict
from .w24_l1 import ParentVerdict
from .w24_l2 import L2Decision
from .w24_schema import SCHEMA_VERSION, W24Contract


@dataclass(frozen=True, slots=True)
class ControlOutcome:
    status: str
    refusal: str
    ready: bool = False
    build_authorized: bool = False
    dispatch_authorized: bool = False
    # This legacy diagnostic flag is always false: I has no independently
    # verified durable-consumption receipt input.
    attempt_id_binding: bool = False


def evaluate_control_entry(
    intent: AdmissionIntent,
    *,
    prep_handoff: PrepHandoff | None,
    admission: AdmissionDecision | None,
    atlas: W24Contract | None,
    l1_parent: ParentVerdict | None,
    l2_decision: L2Decision | None,
    binding: BindingVerdict | None,
    lease: LeaseSnapshot | None,
    expected_journal_head: str | None,
    observed_journal_head: str | None,
    attempt_id_consistent: bool = True,
) -> ControlOutcome:
    """Report refusal/diagnostic state only; positive evidence is never authority.

    ``attempt_id_consistent`` is a caller-supplied consistency hint, not
    authentication or proof of one-time consumption. This function never sets
    ``attempt_id_binding`` to true.
    """
    reasons: list[str] = []
    if type(intent) is not AdmissionIntent:
        reasons.append("INVALID_INTENT")
    if prep_handoff is not None:
        # PREP_HANDOFF is proposal-only and carries no grant authority.
        reasons.append("PREP_NOT_READY")
    if type(atlas) is not W24Contract or atlas.schema_version != SCHEMA_VERSION:
        reasons.append("UNSUPPORTED_ATLAS")
    if admission is None or type(admission) is not AdmissionDecision:
        reasons.append("GRANT_OR_ADMISSION_MISSING")
    elif admission.status is not AdmissionStatus.ADMISSION_CANDIDATE:
        reasons.append("ADMISSION_REFUSED")
    else:
        # A4 candidate status is explicitly not READY and does not reserve a lease.
        reasons.append("ADMISSION_CANDIDATE_NON_OPERATIVE")
    if lease is None or type(lease) is not LeaseSnapshot:
        reasons.append("LEASE_UNVERIFIED")
    elif (
        len(set(lease.resource_keys)) != len(lease.resource_keys)
        or bool(lease.conflicts)
        or lease.verified_claim is not True
    ):
        reasons.append("LEASE_CONFLICT_OR_UNTRUSTED")
    if expected_journal_head is None or observed_journal_head != expected_journal_head:
        reasons.append("JOURNAL_HEAD_STALE_OR_UNVERIFIED")
    if l1_parent is not None and l1_parent.status != "SYNTHETIC_ALL_OF_SATISFIED":
        reasons.append("L1_ALL_OF_INCOMPLETE")
    if l2_decision is None:
        reasons.append("L2_EVIDENCE_MISSING")
    elif l2_decision.code_build_allowed:
        reasons.append("L2_BUILD_CLAIM_NOT_OPERATIONAL_AUTHORITY")
    else:
        reasons.append("L2_NOT_OPERATIONAL")
    if binding is None or binding.status != "BOUND" or binding.grant_eligible is not True:
        reasons.append("NATIVE_BINDING_NOT_GRANT_ELIGIBLE")
    if not attempt_id_consistent:
        reasons.append("ATTEMPT_ID_CONSISTENCY_MISMATCH")

    # Profile A/A2 can bind attempt_id to the signed envelope, while this I
    # entrypoint still has no durable one-time-consumption receipt verifier.
    # Consistency is not consumption, and this evaluator never authenticates
    # attempt use or authorizes dispatch.
    hard_refusal = any(
        reason in {
            "INVALID_INTENT", "PREP_NOT_READY", "UNSUPPORTED_ATLAS",
            "GRANT_OR_ADMISSION_MISSING", "ADMISSION_REFUSED", "L2_EVIDENCE_MISSING",
            "LEASE_CONFLICT_OR_UNTRUSTED", "JOURNAL_HEAD_STALE_OR_UNVERIFIED",
            "L1_ALL_OF_INCOMPLETE", "NATIVE_BINDING_NOT_GRANT_ELIGIBLE",
            "ATTEMPT_ID_CONSISTENCY_MISMATCH",
        }
        for reason in reasons
    )
    return ControlOutcome(
        status="REFUSED" if hard_refusal else "NON_OPERATIVE",
        refusal=";".join(reasons) if reasons else "NO_ACTIVATION_OR_DISPATCH_CAPABILITY",
        attempt_id_binding=False,
    )
