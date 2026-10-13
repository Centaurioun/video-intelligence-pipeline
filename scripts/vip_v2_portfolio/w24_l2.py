from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .w24_schema import GrantEvidence, W24Contract


B2_GRANT_ID = "VIPV2-OWNER-20261013-B2"
Mode = Literal["EXISTING_EVIDENCE_ONLY", "CODE_BUILD"]


@dataclass(frozen=True)
class ClosureEvidence:
    """Review-shaped coverage evidence; it does not authenticate the reviewer."""

    contract_sha: str
    schema_version: str
    covered_node_ids: tuple[str, ...]
    review_status: str
    evidence_ref: str


@dataclass(frozen=True)
class L2Decision:
    status: str
    code_build_allowed: bool
    coverage_accepted: bool = False
    reason: str | None = None


def evaluate_w24_l2(
    contract: W24Contract,
    *,
    mode: Mode,
    node_id: str | None = None,
    coverage: ClosureEvidence | None = None,
    grant_evidence: GrantEvidence | None = None,
    trusted_adapter: object | None = None,
) -> L2Decision:
    """Evaluate a W24 evidence-only or conditional build request.

    Evidence-only evaluation is intentionally independent of owner-grant trust.
    CODE_BUILD is a fail-closed decision surface until the separately accepted
    A2 adapter and its exact ABI are available; this module never authenticates
    grant-shaped records or treats an arbitrary adapter object as trusted.
    """

    if not isinstance(contract, W24Contract):
        raise TypeError("W24 L2 requires an accepted B0 W24Contract")
    if mode not in {"EXISTING_EVIDENCE_ONLY", "CODE_BUILD"}:
        raise ValueError("unsupported W24 L2 mode")
    if node_id is not None and node_id not in contract.node_ids:
        raise ValueError("unknown W24 node")

    if mode == "EXISTING_EVIDENCE_ONLY":
        return L2Decision(
            status="EXISTING_EVIDENCE_ONLY",
            code_build_allowed=False,
        )

    if grant_evidence is None or grant_evidence.grant_id != B2_GRANT_ID:
        return L2Decision(
            status="CODE_BUILD_REFUSED",
            code_build_allowed=False,
            coverage_accepted=False,
            reason="EXACT_GRANT_REQUIRED",
        )

    expected_nodes = _dependency_closure(contract, node_id)
    if not _coverage_matches(contract, coverage, expected_nodes):
        return L2Decision(
            status="CODE_BUILD_REFUSED",
            code_build_allowed=False,
            coverage_accepted=False,
            reason="COVERAGE_NOT_ACCEPTED",
        )

    # B2 is authorized to establish evidence-only closure. An A2-shaped object
    # is not proof of independent acceptance or of the exact trust ABI.
    del trusted_adapter
    return L2Decision(
        status="CODE_BUILD_BLOCKED",
        code_build_allowed=False,
        coverage_accepted=True,
        reason="A2_ADAPTER_UNAVAILABLE",
    )


def _dependency_closure(contract: W24Contract, node_id: str | None) -> tuple[str, ...]:
    if node_id is None:
        return tuple(sorted(contract.node_ids))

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
    coverage: ClosureEvidence | None,
    expected_nodes: tuple[str, ...],
) -> bool:
    return bool(
        isinstance(coverage, ClosureEvidence)
        and coverage.contract_sha == contract.original_dag_sha
        and coverage.schema_version == contract.schema_version
        and coverage.review_status == "ACCEPTED"
        and coverage.evidence_ref.strip()
        and tuple(sorted(set(coverage.covered_node_ids))) == expected_nodes
        and len(coverage.covered_node_ids) == len(set(coverage.covered_node_ids))
    )
