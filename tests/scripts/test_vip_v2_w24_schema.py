from __future__ import annotations

import json
from typing import Any
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from vip_v2_portfolio.w24_schema import W24Contract, parse_w24_contract


ORIGINAL_DAG_SHA = "f5695a779fa619bce7f6a53e52592fe32d4aa381"
SCHEMA_VERSION = "vipv2-m0m5-dual-executor-atlas-v0.4-revised.1"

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

# Each tuple is (dependent node, prerequisite node, edge type), from frozen v0.4.
EDGES = (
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


def _candidate() -> dict[str, Any]:
    dependencies: dict[str, list[dict[str, str]]] = {node_id: [] for node_id in NODE_IDS}
    for dependent, prerequisite, edge_type in EDGES:
        dependencies[dependent].append(
            {"node": prerequisite, "edge": edge_type, "criterion": "synthetic fixture edge"}
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "source_ref": "docs/vipv2-dual-executor-portfolio-owner-intent-20261012",
        "source_ref_head": "2ea14e17ca9795ab3dcf703d3652f20814afc98e",
        "dag_path": "docs/superpowers/specs/2026-10-12-vip-v2-m0-m5-unified-execution-atlas-dag-v0.4.json",
        "dag_git_blob": ORIGINAL_DAG_SHA,
        "nodes": [{"id": node_id, "dependencies": dependencies[node_id]} for node_id in NODE_IDS],
    }


def test_v04_claiming_revised_arm_refused() -> None:
    raw = _candidate()
    raw["schema_version"] = "vipv2-m0m5-dual-executor-atlas-v0.4"
    raw["nodes"][23]["provisional_arm_state"] = "READY"

    with pytest.raises((TypeError, ValueError)):
        parse_w24_contract(raw, original_dag_sha=ORIGINAL_DAG_SHA)


def test_unknown_version_refused() -> None:
    raw = _candidate()
    raw["schema_version"] = "vipv2-m0m5-dual-executor-atlas-v99"

    with pytest.raises((TypeError, ValueError)):
        parse_w24_contract(raw, original_dag_sha=ORIGINAL_DAG_SHA)


def test_changed_node_id_with_original_dag_refused() -> None:
    raw = _candidate()
    raw["nodes"][0]["id"] = "M0-ALTERED"

    with pytest.raises((TypeError, ValueError)):
        parse_w24_contract(raw, original_dag_sha=ORIGINAL_DAG_SHA)


def test_changed_edge_type_with_original_dag_refused() -> None:
    raw = _candidate()
    raw["nodes"][2]["dependencies"][0]["edge"] = "SOFT_BUILD"

    with pytest.raises((TypeError, ValueError)):
        parse_w24_contract(raw, original_dag_sha=ORIGINAL_DAG_SHA)


def test_candidate_matches_closed_json_schema() -> None:
    schema_path = (
        Path(__file__).resolve().parents[2]
        / "schemas/orchestration/vip-v2-atlas-conditional.v0.4-revised.1.schema.json"
    )
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)

    assert Draft202012Validator(schema).is_valid(_candidate())


def test_valid_separately_versioned_candidate_only() -> None:
    contract = parse_w24_contract(_candidate(), original_dag_sha=ORIGINAL_DAG_SHA)

    assert isinstance(contract, W24Contract)
    assert contract.node_count == 28
    assert contract.edge_count == 35
    assert contract.status == "CANDIDATE_NOT_ADOPTED"
    assert not getattr(contract, "ready", False)
