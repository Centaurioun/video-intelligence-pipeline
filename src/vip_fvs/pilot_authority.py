"""Canonical, separately trusted authorization for bounded real pilots.

This module validates authority only. It performs no filesystem, media, model,
provider, or index access. Callers must supply an out-of-band digest and an
explicit trust/status snapshot.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping

from gate0.canonical_json import canonical_bytes
from vip_fvs.source_authority.contracts import ALGORITHM
from vip_fvs.source_authority.signature_check import TrustStore, resolve_anchor, verify_signature
from vip_fvs.source_authority.verification_policy import VerificationDenied, _parse_time

from ._pilot_authority_attestation import (
    _PILOT_OUTPUT_ATTESTATION_FIELDS, issue_local_policy_verified_output_attestation,
    resolve_pilot_authority_mode, revalidate_pinned_pilot_output_attestation,
    verify_actual_pilot_operational_authority, verify_pinned_pilot_output_attestation,
)
from ._pilot_authority_budget import (PilotRunBudget, _RUN_BUDGETS, _RUN_BUDGETS_LOCK)
from ._pilot_authority_common import (
    IssuerStatus, PILOT_OPERATIONAL_RELEASE_DOMAIN, PILOT_OPERATIONAL_RELEASE_SCHEMA,
    PILOT_OUTPUT_ATTESTATION_DOMAIN, PILOT_OUTPUT_ATTESTATION_SCHEMA, PILOT_PHASE_SCHEMA_VERSION,
    PILOT_PHASE_SIGNATURE_DOMAIN, PilotAuthority, PilotAuthorityError, PilotAuthorityUnavailable,
    PilotBudgetSnapshot, PilotBuildAuthority, PilotRetrievalAuthority, PilotTrustSnapshot,
    SCHEMA_VERSION, SIGNATURE_DOMAIN_PREFIX, VerifiedPilotOperationalRelease,
    VerifiedPilotOutputAttestation, _DIGEST, _VERIFIED_AUTHORITY_SEAL,
    _VERIFIED_OPERATIONAL_RELEASE_SEAL, _VERIFIED_OUTPUT_ATTESTATION_SEAL, _deep_freeze, _deep_thaw,
    _digest, _mapping, _object, _plain_authority_value, _reject_constant, _text, _trust_is_test_only,
)
from ._pilot_authority_exploratory import (
    _PAYLOAD_FIELDS, _SigningPayload, _parse, _validate_payload, verify_pilot_authority,
)
from ._pilot_authority_phase import (
    _phase_payload, revalidate_pinned_pilot_build_authority,
    revalidate_pinned_pilot_retrieval_authority, verify_pilot_build_authority,
    verify_pilot_retrieval_authority, verify_pinned_pilot_build_authority,
    verify_pinned_pilot_retrieval_authority,
)
from ._pilot_authority_release import (
    _OPERATIONAL_RELEASE_FIELDS, _OPERATIONAL_RELEASE_RESOURCE_FIELDS,
    _OPERATIONAL_RELEASE_STATUS_PROJECTION_FIELDS, _operational_release_status_snapshot,
    _pilot_issuer_status_from_operational_status, _validate_operational_release_payload,
    _verify_operational_release_signature, consume_operational_reservation,
    revalidate_operational_release_status, revalidate_pilot_operational_release,
    verify_operational_release_snapshot, verify_pilot_operational_release,
    verify_pinned_pilot_operational_release,
)

__all__ = [
    "IssuerStatus",
    "PILOT_OPERATIONAL_RELEASE_DOMAIN",
    "PILOT_OPERATIONAL_RELEASE_SCHEMA",
    "PILOT_OUTPUT_ATTESTATION_DOMAIN",
    "PILOT_OUTPUT_ATTESTATION_SCHEMA",
    "PILOT_PHASE_SCHEMA_VERSION",
    "PILOT_PHASE_SIGNATURE_DOMAIN",
    "PilotAuthority",
    "PilotAuthorityError",
    "PilotAuthorityUnavailable",
    "PilotBudgetSnapshot",
    "PilotBuildAuthority",
    "PilotRetrievalAuthority",
    "PilotRunBudget",
    "PilotTrustSnapshot",
    "SCHEMA_VERSION",
    "SIGNATURE_DOMAIN_PREFIX",
    "VerifiedPilotOperationalRelease",
    "VerifiedPilotOutputAttestation",
    "consume_operational_reservation",
    "issue_local_policy_verified_output_attestation",
    "resolve_pilot_authority_mode",
    "revalidate_operational_release_status",
    "revalidate_pinned_pilot_build_authority",
    "revalidate_pinned_pilot_output_attestation",
    "revalidate_pinned_pilot_retrieval_authority",
    "revalidate_pilot_operational_release",
    "verify_actual_pilot_operational_authority",
    "verify_operational_release_snapshot",
    "verify_pilot_authority",
    "verify_pilot_build_authority",
    "verify_pilot_operational_release",
    "verify_pilot_retrieval_authority",
    "verify_pinned_pilot_build_authority",
    "verify_pinned_pilot_operational_release",
    "verify_pinned_pilot_output_attestation",
    "verify_pinned_pilot_retrieval_authority",
]
