from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Protocol


SCHEMA_VERSION = "vipv2-m0m5-dual-executor-atlas-v0.4-revised.1"
ORIGINAL_DAG_SHA = "f5695a779fa619bce7f6a53e52592fe32d4aa381"
ORIGINAL_SOURCE_REF = "docs/vipv2-dual-executor-portfolio-owner-intent-20261012"
ORIGINAL_SOURCE_REF_HEAD = "2ea14e17ca9795ab3dcf703d3652f20814afc98e"
ORIGINAL_DAG_PATH = (
    "docs/superpowers/specs/2026-10-12-vip-v2-m0-m5-unified-execution-atlas-dag-v0.4.json"
)

NODE_IDS = (
    "M0-GATE-ROUTE",
    "M0-RUNTIME-PLAN",
    "M0-ISOLATED-ENV",
    "M0-BASE-DIAGNOSTIC",
    "M0-GATE-DECISION",
    "M1-BASE-INTERFACE",
    "M1-BASE-LOADER",
    "M1-BASE-CLI",
    "M1-BASE-ACCEPT",
    "M1-BASE-FREEZE",
    "M2-SO-IDENTITY-DELTA",
    "M2-SO-NATIVE",
    "M2-SO-MPS-ACCEPT",
    "M3-COVERAGE-DELTA",
    "M3-SYNTHETIC-CONTRACT",
    "M3-FINAL-ELIGIBILITY",
    "M4-BASELINE-ROLLBACK-DELTA",
    "M4-CANDIDATE-CERTIFICATION",
    "M4-INTEGRATE-HANDOFF",
    "M5-BENCHMARK-PROTOCOL-DELTA",
    "M5-BENCHMARK-PLAN-HARNESS",
    "M5-PORTABLE-METRIC-ORACLE",
    "M5-B16-FREEZE-DECISION",
    "M5-THREE-ARM-EXECUTION",
    "M5-BLINDED-JUDGMENTS",
    "M5-PAIRED-ANALYSIS",
    "M5-POSTRUN-AUDIT",
    "M5-WINNER-DECISION",
)

EDGE_TRIPLES = (
    ("M0-ISOLATED-ENV", "M0-RUNTIME-PLAN", "HARD_VERIFY"),
    ("M0-BASE-DIAGNOSTIC", "M0-GATE-ROUTE", "HARD_GOVERNANCE"),
    ("M0-BASE-DIAGNOSTIC", "M0-ISOLATED-ENV", "HARD_VERIFY"),
    ("M0-GATE-DECISION", "M0-GATE-ROUTE", "HARD_GOVERNANCE"),
    ("M1-BASE-LOADER", "M1-BASE-INTERFACE", "HARD_VERIFY"),
    ("M1-BASE-CLI", "M1-BASE-INTERFACE", "HARD_VERIFY"),
    ("M1-BASE-CLI", "M1-BASE-LOADER", "SOFT_BUILD"),
    ("M1-BASE-ACCEPT", "M0-GATE-DECISION", "HARD_GOVERNANCE"),
    ("M1-BASE-ACCEPT", "M0-ISOLATED-ENV", "HARD_VERIFY"),
    ("M1-BASE-ACCEPT", "M1-BASE-LOADER", "HARD_VERIFY"),
    ("M1-BASE-ACCEPT", "M1-BASE-CLI", "HARD_VERIFY"),
    ("M1-BASE-FREEZE", "M1-BASE-ACCEPT", "HARD_VERIFY"),
    ("M2-SO-NATIVE", "M1-BASE-FREEZE", "HARD_VERIFY"),
    ("M2-SO-NATIVE", "M2-SO-IDENTITY-DELTA", "HARD_VERIFY"),
    ("M2-SO-MPS-ACCEPT", "M2-SO-NATIVE", "HARD_VERIFY"),
    ("M2-SO-MPS-ACCEPT", "M0-GATE-DECISION", "HARD_GOVERNANCE"),
    ("M3-SYNTHETIC-CONTRACT", "M3-COVERAGE-DELTA", "SOFT_BUILD"),
    ("M3-FINAL-ELIGIBILITY", "M3-SYNTHETIC-CONTRACT", "HARD_VERIFY"),
    ("M3-FINAL-ELIGIBILITY", "M1-BASE-FREEZE", "HARD_VERIFY"),
    ("M3-FINAL-ELIGIBILITY", "M2-SO-MPS-ACCEPT", "HARD_VERIFY"),
    ("M4-CANDIDATE-CERTIFICATION", "M1-BASE-FREEZE", "HARD_VERIFY"),
    ("M4-CANDIDATE-CERTIFICATION", "M2-SO-MPS-ACCEPT", "HARD_VERIFY"),
    ("M4-CANDIDATE-CERTIFICATION", "M3-FINAL-ELIGIBILITY", "HARD_VERIFY"),
    ("M4-INTEGRATE-HANDOFF", "M4-BASELINE-ROLLBACK-DELTA", "HARD_VERIFY"),
    ("M4-INTEGRATE-HANDOFF", "M4-CANDIDATE-CERTIFICATION", "HARD_VERIFY"),
    ("M5-BENCHMARK-PLAN-HARNESS", "M5-BENCHMARK-PROTOCOL-DELTA", "HARD_VERIFY"),
    ("M5-PORTABLE-METRIC-ORACLE", "M5-BENCHMARK-PROTOCOL-DELTA", "SOFT_BUILD"),
    ("M5-B16-FREEZE-DECISION", "M4-INTEGRATE-HANDOFF", "HARD_VERIFY"),
    ("M5-B16-FREEZE-DECISION", "M5-BENCHMARK-PROTOCOL-DELTA", "HARD_VERIFY"),
    ("M5-B16-FREEZE-DECISION", "M5-BENCHMARK-PLAN-HARNESS", "HARD_GOVERNANCE"),
    ("M5-THREE-ARM-EXECUTION", "M5-B16-FREEZE-DECISION", "HARD_GOVERNANCE"),
    ("M5-BLINDED-JUDGMENTS", "M5-THREE-ARM-EXECUTION", "HARD_VERIFY"),
    ("M5-PAIRED-ANALYSIS", "M5-BLINDED-JUDGMENTS", "HARD_VERIFY"),
    ("M5-POSTRUN-AUDIT", "M5-PAIRED-ANALYSIS", "HARD_VERIFY"),
    ("M5-WINNER-DECISION", "M5-POSTRUN-AUDIT", "HARD_GOVERNANCE"),
)


@dataclass(frozen=True)
class W24Contract:
    node_count: int
    edge_count: int
    status: str
    schema_version: str
    original_dag_sha: str
    node_ids: tuple[str, ...]
    edge_pairs: tuple[tuple[str, str], ...]
    edge_triples: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class GrantEvidence:
    """Immutable grant-shaped evidence; this record does not authenticate grants."""

    grant_id: str
    source_ref: str
    evidence_ref: str


class TrustedGrantEvidenceAdapter(Protocol):
    """Structural adapter boundary; implementing this protocol proves no trust claim."""

    def adapt(self, evidence: GrantEvidence) -> object | None: ...


def parse_w24_contract(
    raw: Mapping[str, object], *, original_dag_sha: str
) -> W24Contract:
    if not isinstance(raw, Mapping):
        raise TypeError("W24 candidate must be a mapping")

    _require_exact(raw.get("schema_version"), "schema_version", SCHEMA_VERSION)
    _require_exact(raw.get("source_ref"), "source_ref", ORIGINAL_SOURCE_REF)
    _require_exact(raw.get("source_ref_head"), "source_ref_head", ORIGINAL_SOURCE_REF_HEAD)
    _require_exact(raw.get("dag_path"), "dag_path", ORIGINAL_DAG_PATH)
    _require_exact(raw.get("dag_git_blob"), "dag_git_blob", ORIGINAL_DAG_SHA)
    _require_exact(original_dag_sha, "original_dag_sha", ORIGINAL_DAG_SHA)

    allowed = {"schema_version", "source_ref", "source_ref_head", "dag_path", "dag_git_blob", "nodes"}
    if set(raw) != allowed:
        raise ValueError("W24 candidate has missing or undocumented top-level fields")

    raw_nodes = raw.get("nodes")
    if not isinstance(raw_nodes, (list, tuple)) or len(raw_nodes) != len(NODE_IDS):
        raise ValueError("W24 candidate must contain the exact 28-node set")

    node_ids: list[str] = []
    edge_pairs: list[tuple[str, str]] = []
    edge_triples: list[tuple[str, str, str]] = []
    for node in raw_nodes:
        if not isinstance(node, Mapping) or set(node) != {"id", "dependencies"}:
            raise ValueError("W24 node has missing or undocumented fields")
        node_id = node.get("id")
        dependencies = node.get("dependencies")
        if not isinstance(node_id, str):
            raise ValueError("W24 node id must be a string")
        if not isinstance(dependencies, (list, tuple)):
            raise ValueError("W24 node dependencies must be a sequence")
        node_ids.append(node_id)
        for dependency in dependencies:
            if not isinstance(dependency, Mapping) or set(dependency) != {"node", "edge", "criterion"}:
                raise ValueError("W24 dependency has missing or undocumented fields")
            prerequisite = dependency.get("node")
            edge_type = dependency.get("edge")
            criterion = dependency.get("criterion")
            if not isinstance(prerequisite, str) or not isinstance(edge_type, str):
                raise ValueError("W24 dependency node and edge type must be strings")
            if edge_type not in {"HARD_GOVERNANCE", "HARD_VERIFY", "SOFT_BUILD"}:
                raise ValueError("W24 dependency has an unsupported edge type")
            if not isinstance(criterion, str) or not criterion.strip():
                raise ValueError("W24 dependency criterion must be nonempty")
            edge_pairs.append((node_id, prerequisite))
            edge_triples.append((node_id, prerequisite, edge_type))

    if len(set(node_ids)) != len(NODE_IDS) or set(node_ids) != set(NODE_IDS):
        raise ValueError("W24 candidate node identities differ from frozen v0.4")
    if len(edge_triples) != len(EDGE_TRIPLES) or len(set(edge_triples)) != len(EDGE_TRIPLES):
        raise ValueError("W24 candidate edge identities differ from frozen v0.4")
    if set(edge_triples) != set(EDGE_TRIPLES):
        raise ValueError("W24 candidate typed edges differ from frozen v0.4")

    return W24Contract(
        node_count=len(node_ids),
        edge_count=len(edge_pairs),
        status="CANDIDATE_NOT_ADOPTED",
        schema_version=SCHEMA_VERSION,
        original_dag_sha=ORIGINAL_DAG_SHA,
        node_ids=tuple(node_ids),
        edge_pairs=tuple(edge_pairs),
        edge_triples=tuple(edge_triples),
    )


def _require_exact(actual: object, field: str, expected: str) -> None:
    if actual != expected:
        raise ValueError(f"unsupported or mismatched W24 {field}")
