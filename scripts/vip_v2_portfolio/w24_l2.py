from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol

from .w24_schema import GrantEvidence, W24Contract


B2_GRANT_ID = "VIPV2-OWNER-20261013-B2"
PORTFOLIO_ID = "vip-v2-execution-portfolio-20261009-v1"
H0_ID = "H0"
EVIDENCE_ONLY_NODES = frozenset({"M3-SYNTHETIC-CONTRACT", "M5-PORTABLE-METRIC-ORACLE"})
B2_OWNED_PATHS = (
    "scripts/vip_v2_portfolio/w24_l2.py",
    "tests/scripts/test_vip_v2_w24_l2.py",
)
B2_TEST_COMMAND = (
    "PYTHONPATH=scripts "
    "/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python "
    "-m pytest tests/scripts/test_vip_v2_w24_l2.py -q"
)
B2_RESOURCE = "LIGHTWEIGHT_CPU_TEST/B2"
Mode = Literal["EXISTING_EVIDENCE_ONLY", "CODE_BUILD"]


@dataclass(frozen=True)
class ClosureEvidence:
    """Coverage facts whose review must be checked by an injected verifier."""

    contract_sha: str
    schema_version: str
    covered_node_ids: tuple[str, ...]


@dataclass(frozen=True)
class ReviewEvidence:
    """Immutable review claims; these fields do not authenticate themselves."""

    reviewer_id: str
    disposition: str
    coverage_digest: str
    evidence_ref: str


class ReviewEvidenceVerifier(Protocol):
    """Injected boundary for checking reviewer and review-evidence authenticity."""

    def verify(self, evidence: ReviewEvidence) -> bool: ...


class AdmissionIntentLike(Protocol):
    portfolio_id: str
    h0_id: str
    grant_id: str
    node_id: str
    contract_sha: str
    source_sha: str
    attempt_id: str
    requested_paths: tuple[str, ...]
    resource_keys: tuple[str, ...]


class A2OwnerGrantVerifier(Protocol):
    def __call__(
        self,
        intent: AdmissionIntentLike,
        grant: Mapping[str, object],
        *,
        operation: str,
        paths: tuple[str, ...],
        command: str,
        resource: str,
        now: datetime,
        trusted_binding_verifier: Callable[[Mapping[str, object]], object] | None = None,
    ) -> object: ...


@dataclass(frozen=True)
class L2Decision:
    status: str
    code_build_allowed: bool
    coverage_accepted: bool = False
    reason: str | None = None


def coverage_review_digest(
    contract: W24Contract,
    node_id: str,
    coverage: ClosureEvidence,
) -> str:
    """Return a deterministic digest binding coverage to this contract and node."""

    payload = {
        "contract_sha": contract.original_dag_sha,
        "coverage_contract_sha": coverage.contract_sha,
        "schema_version": contract.schema_version,
        "coverage_schema_version": coverage.schema_version,
        "node_id": node_id,
        "covered_node_ids": list(coverage.covered_node_ids),
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def w24_contract_fingerprint(contract: W24Contract) -> str:
    """Fingerprint the frozen B0 contract contents for A2 intent binding."""

    payload = {
        "node_count": contract.node_count,
        "edge_count": contract.edge_count,
        "status": contract.status,
        "schema_version": contract.schema_version,
        "original_dag_sha": contract.original_dag_sha,
        "node_ids": list(contract.node_ids),
        "edge_pairs": [list(edge) for edge in contract.edge_pairs],
        "edge_triples": [list(edge) for edge in contract.edge_triples],
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def evaluate_w24_l2(
    contract: W24Contract,
    *,
    mode: Mode,
    node_id: str,
    coverage: ClosureEvidence | None = None,
    review_evidence: ReviewEvidence | None = None,
    review_verifier: ReviewEvidenceVerifier | None = None,
    grant_evidence: GrantEvidence | None = None,
    intent: AdmissionIntentLike | None = None,
    grant: Mapping[str, object] | None = None,
    operation: str | None = None,
    paths: tuple[str, ...] | None = None,
    command: str | None = None,
    resource: str | None = None,
    now: datetime | None = None,
    trusted_binding_verifier: Callable[[Mapping[str, object]], object] | None = None,
    a2_verifier: A2OwnerGrantVerifier | None = None,
) -> L2Decision:
    """Evaluate one supported W24 L2 node, failing closed on unverified evidence.

    The injected review verifier is the only review-trust boundary. A successful
    decision says that this supplied verifier accepted the exact review record;
    this module does not independently authenticate the reviewer. CODE_BUILD
    remains blocked even when the injected A2 ABI bridge accepts; this API is
    not usable for operational admission, dispatch, or build execution.

    Portfolio and H0 are locally pinned and checked against the task identity.
    ``attempt_id`` is compared only for consistency between the supplied intent
    and grant mapping. A2's returned TrustedGrantBinding omits these identity
    fields, so this bridge does not independently authenticate or bind
    ``attempt_id`` through A2.
    """

    if not isinstance(contract, W24Contract):
        raise TypeError("W24 L2 requires a B0 W24Contract")
    if mode not in {"EXISTING_EVIDENCE_ONLY", "CODE_BUILD"}:
        raise ValueError("unsupported W24 L2 mode")
    if node_id not in contract.node_ids:
        raise ValueError("unknown W24 node")
    if node_id not in EVIDENCE_ONLY_NODES:
        raise ValueError("unsupported W24 L2 node")

    exact_coverage = _coverage_matches(contract, node_id, coverage)
    review_verified = exact_coverage and _review_is_verified(
        contract, node_id, coverage, review_evidence, review_verifier
    )
    coverage_accepted = exact_coverage and review_verified

    if mode == "EXISTING_EVIDENCE_ONLY":
        if grant_evidence is not None:
            return L2Decision(
                status="EVIDENCE_ONLY_NOT_CLOSED",
                code_build_allowed=False,
                coverage_accepted=coverage_accepted,
                reason="MODE_GRANT_CONFLICT",
            )
        if not coverage_accepted:
            return L2Decision(
                status="EVIDENCE_ONLY_NOT_CLOSED",
                code_build_allowed=False,
                reason="REVIEW_NOT_VERIFIED" if exact_coverage else "COVERAGE_NOT_ACCEPTED",
            )
        return L2Decision(
            status="EXISTING_EVIDENCE_ONLY",
            code_build_allowed=False,
            coverage_accepted=True,
        )

    if grant_evidence is None or grant_evidence.grant_id != B2_GRANT_ID:
        return L2Decision(
            status="CODE_BUILD_REFUSED",
            code_build_allowed=False,
            coverage_accepted=coverage_accepted,
            reason="EXACT_GRANT_REQUIRED",
        )
    if not coverage_accepted:
        return L2Decision(
            status="CODE_BUILD_REFUSED",
            code_build_allowed=False,
            reason="REVIEW_NOT_VERIFIED" if exact_coverage else "COVERAGE_NOT_ACCEPTED",
        )

    reason = _validate_a2_context(
        contract,
        node_id,
        intent,
        grant,
        grant_evidence,
        operation,
        paths,
        command,
        resource,
        now,
        trusted_binding_verifier,
        a2_verifier,
    )
    if reason is not None:
        return L2Decision(
            status="CODE_BUILD_REFUSED",
            code_build_allowed=False,
            coverage_accepted=True,
            reason=reason,
        )

    assert intent is not None
    assert grant is not None
    assert paths is not None
    assert command is not None
    assert resource is not None
    assert now is not None
    assert a2_verifier is not None
    try:
        binding = a2_verifier(
            intent,
            grant,
            operation=operation or "",
            paths=paths,
            command=command,
            resource=resource,
            now=now,
            trusted_binding_verifier=trusted_binding_verifier,
        )
    except Exception:
        return L2Decision(
            status="CODE_BUILD_REFUSED",
            code_build_allowed=False,
            coverage_accepted=True,
            reason="A2_VERIFICATION_FAILED",
        )
    if not _a2_binding_matches(
        binding,
        intent,
        grant,
        operation or "",
        paths,
        command,
        resource,
        now,
    ):
        return L2Decision(
            status="CODE_BUILD_REFUSED",
            code_build_allowed=False,
            coverage_accepted=True,
            reason="A2_BINDING_INVALID",
        )

    return L2Decision(
        status="CODE_BUILD_BLOCKED",
        code_build_allowed=False,
        coverage_accepted=True,
        reason="A2_VERIFIED_OPERATIONAL_BUILD_NOT_AUTHORIZED",
    )


def _validate_a2_context(
    contract: W24Contract,
    node_id: str,
    intent: AdmissionIntentLike | None,
    grant: Mapping[str, object] | None,
    grant_evidence: GrantEvidence | None,
    operation: str | None,
    paths: tuple[str, ...] | None,
    command: str | None,
    resource: str | None,
    now: datetime | None,
    trusted_binding_verifier: Callable[[Mapping[str, object]], object] | None,
    a2_verifier: A2OwnerGrantVerifier | None,
) -> str | None:
    if (
        intent is None
        or grant is None
        or grant_evidence is None
        or not isinstance(grant, Mapping)
        or a2_verifier is None
        or not callable(a2_verifier)
        or trusted_binding_verifier is None
        or not callable(trusted_binding_verifier)
        or operation != "CODE_BUILD"
        or paths != B2_OWNED_PATHS
        or command != B2_TEST_COMMAND
        or resource != B2_RESOURCE
        or not isinstance(now, datetime)
        or now.tzinfo is None
        or now.utcoffset() is None
    ):
        return "A2_CONTEXT_INCOMPLETE_OR_UNSUPPORTED"

    try:
        expected_contract_sha = w24_contract_fingerprint(contract)
        context_values = {
            "grant_id": grant.get("grant_id"),
            "portfolio_id": grant.get("portfolio_id"),
            "h0_id": grant.get("h0_id"),
            "attempt_id": grant.get("attempt_id"),
            "source_sha": grant.get("source_sha"),
            "source_ref": grant.get("source_ref"),
            "evidence_ref": grant.get("evidence_ref"),
            "contract_sha": grant.get("contract_sha"),
            "node_id": grant.get("node_id"),
            "operation": grant.get("operation"),
            "paths": tuple(grant.get("paths", ())),
            "command": grant.get("command"),
            "resource": grant.get("resource"),
        }
        intent_values = {
            "portfolio_id": intent.portfolio_id,
            "h0_id": intent.h0_id,
            "grant_id": intent.grant_id,
            "source_sha": intent.source_sha,
            "contract_sha": intent.contract_sha,
            "node_id": intent.node_id,
            "attempt_id": intent.attempt_id,
            "requested_paths": tuple(intent.requested_paths),
            "resource_keys": tuple(intent.resource_keys),
        }
    except (AttributeError, TypeError):
        return "A2_CONTEXT_INCOMPLETE_OR_UNSUPPORTED"

    source_ref = context_values["source_ref"]
    evidence_ref = context_values["evidence_ref"]
    if (
        not isinstance(source_ref, str)
        or not source_ref.strip()
        or not isinstance(evidence_ref, str)
        or not evidence_ref.strip()
        or context_values["portfolio_id"] != PORTFOLIO_ID
        or intent_values["portfolio_id"] != PORTFOLIO_ID
        or context_values["portfolio_id"] != intent_values["portfolio_id"]
        or context_values["h0_id"] != H0_ID
        or intent_values["h0_id"] != H0_ID
        or context_values["h0_id"] != intent_values["h0_id"]
        or not isinstance(context_values["attempt_id"], str)
        or not context_values["attempt_id"].strip()
        or not isinstance(intent_values["attempt_id"], str)
        or not intent_values["attempt_id"].strip()
        or context_values["attempt_id"] != intent_values["attempt_id"]
        or context_values["grant_id"] != B2_GRANT_ID
        or context_values["source_sha"] != intent_values["source_sha"]
        or context_values["contract_sha"] != expected_contract_sha
        or intent_values["contract_sha"] != expected_contract_sha
        or context_values["node_id"] != node_id
        or intent_values["node_id"] != node_id
        or intent_values["grant_id"] != context_values["grant_id"]
        or intent_values["requested_paths"] != paths
        or intent_values["resource_keys"] != (resource,)
        or context_values["operation"] != operation
        or context_values["paths"] != paths
        or context_values["command"] != command
        or context_values["resource"] != resource
        or grant_evidence.grant_id != context_values["grant_id"]
        or grant_evidence.source_ref != source_ref
        or grant_evidence.evidence_ref != evidence_ref
    ):
        return "A2_CONTEXT_MISMATCH"
    return None


def _a2_binding_matches(
    binding: object,
    intent: AdmissionIntentLike,
    grant: Mapping[str, object],
    operation: str,
    paths: tuple[str, ...],
    command: str,
    resource: str,
    now: datetime,
) -> bool:
    try:
        expires_at = getattr(binding, "expires_at")
        if not isinstance(expires_at, str):
            return False
        normalized = expires_at[:-1] + "+00:00" if expires_at.endswith("Z") else expires_at
        expires = datetime.fromisoformat(normalized)
        if expires.tzinfo is None or expires.utcoffset() is None or expires <= now:
            return False
        return (
            getattr(binding, "grant_id") == intent.grant_id == grant.get("grant_id")
            and getattr(binding, "source_sha") == intent.source_sha == grant.get("source_sha")
            and getattr(binding, "node_id") == intent.node_id == grant.get("node_id")
            and getattr(binding, "operation") == operation
            and tuple(getattr(binding, "paths")) == paths
            and getattr(binding, "command") == command
            and getattr(binding, "resource") == resource
            and expires_at == grant.get("expires_at")
            and getattr(binding, "revoked") == grant.get("revoked")
            and getattr(binding, "revoked") is False
        )
    except (AttributeError, TypeError, ValueError):
        return False


def _dependency_closure(contract: W24Contract, node_id: str) -> tuple[str, ...]:
    dependencies: dict[str, set[str]] = {item: set() for item in contract.node_ids}
    for dependent, prerequisite in contract.edge_pairs:
        if dependent in dependencies and prerequisite in dependencies:
            dependencies[dependent].add(prerequisite)

    closure: set[str] = set()
    pending = [node_id]
    while pending:
        current = pending.pop()
        if current in closure:
            continue
        closure.add(current)
        pending.extend(dependencies[current] - closure)
    return tuple(sorted(closure))


def _coverage_matches(
    contract: W24Contract,
    node_id: str,
    coverage: ClosureEvidence | None,
) -> bool:
    if not isinstance(coverage, ClosureEvidence):
        return False
    expected_nodes = _dependency_closure(contract, node_id)
    if (
        coverage.contract_sha != contract.original_dag_sha
        or coverage.schema_version != contract.schema_version
        or coverage.covered_node_ids != expected_nodes
    ):
        return False

    return True


def _review_is_verified(
    contract: W24Contract,
    node_id: str,
    coverage: ClosureEvidence | None,
    review_evidence: ReviewEvidence | None,
    review_verifier: ReviewEvidenceVerifier | None,
) -> bool:
    if not isinstance(coverage, ClosureEvidence):
        return False
    if (
        not isinstance(review_evidence, ReviewEvidence)
        or review_verifier is None
        or not review_evidence.reviewer_id.strip()
        or review_evidence.disposition != "ACCEPTED"
        or not review_evidence.evidence_ref.strip()
        or review_evidence.coverage_digest != coverage_review_digest(contract, node_id, coverage)
    ):
        return False
    try:
        return review_verifier.verify(review_evidence) is True
    except Exception:
        return False
