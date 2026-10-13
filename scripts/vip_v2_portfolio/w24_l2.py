from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Literal, Protocol

from .w24_schema import GrantEvidence, W24Contract


B2_GRANT_ID = "VIPV2-OWNER-20261013-B2"
EVIDENCE_ONLY_NODES = frozenset({"M3-SYNTHETIC-CONTRACT", "M5-PORTABLE-METRIC-ORACLE"})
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


def evaluate_w24_l2(
    contract: W24Contract,
    *,
    mode: Mode,
    node_id: str,
    coverage: ClosureEvidence | None = None,
    review_evidence: ReviewEvidence | None = None,
    review_verifier: ReviewEvidenceVerifier | None = None,
    grant_evidence: GrantEvidence | None = None,
) -> L2Decision:
    """Evaluate one supported W24 L2 node, failing closed on unverified evidence.

    The injected review verifier is the only review-trust boundary. A successful
    decision says that this supplied verifier accepted the exact review record;
    this module does not independently authenticate the reviewer. CODE_BUILD
    remains blocked until a separately accepted A2 adapter and exact ABI exist.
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

    return L2Decision(
        status="CODE_BUILD_BLOCKED",
        code_build_allowed=False,
        coverage_accepted=True,
        reason="A2_ADAPTER_UNAVAILABLE",
    )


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
