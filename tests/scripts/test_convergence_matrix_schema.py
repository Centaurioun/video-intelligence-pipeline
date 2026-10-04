from __future__ import annotations

import json
from itertools import combinations
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "schemas" / "orchestration" / "convergence-matrix.v1.schema.json"
ROOT_TASK_IDS = [
    "H3-A07",
    "H3-B05",
    "H3-C05",
    "H3-D05",
    "H3-E05",
    "H3-F03",
]
def evidence_ref(label: str) -> dict:
    return {
        "locator": {
            "type": "GIT_BLOB",
            "object_id": "a" * 40,
            "path": f"evidence/{label}.json",
        },
        "source_identity": f"fixture:{label}",
        "source_revision": "b" * 40,
        "sha256": "c" * 64,
    }


def candidate(task_id: str) -> dict:
    return {
        "task_id": task_id,
        "candidate_sha": "1" * 40,
        "tree_sha": "2" * 40,
        "candidate_generation": f"generation-{task_id}",
        "base_sha": "3" * 40,
        "feature_review": {
            "status": "NOT_OBSERVED",
            "ref": evidence_ref("review"),
            "sha256": "d" * 64,
        },
        "changed_paths": ["src/example.py"],
        "consumed_contracts": [
            {"contract_id": "contract-a", "fingerprint": "e" * 64}
        ],
        "produced_contracts": [],
        "stale_base": {
            "status": "CURRENT",
            "compared_integration_head_sha": "4" * 40,
            "evidence_ref": evidence_ref("stale-base"),
        },
        "compared_integration_head_sha": "4" * 40,
        "problems": [],
        "deltas": [],
        "evidence_refs": [evidence_ref("receipt")],
        "owner": "owner-fixture",
        "allowed_mechanical_action": "NONE",
    }


def pair(task_id_a: str, task_id_b: str, index: int) -> dict:
    return {
        "task_id_a": task_id_a,
        "task_id_b": task_id_b,
        "path_overlap": [],
        "shared_contract_overlap": [],
        "git_ancestry_relation": "UNRELATED",
        "dependency_generation_relationship": "INDEPENDENT",
        "git_conflict_status": {"status": "NOT_OBSERVED", "reason": "fixture"},
        "semantic_contract_conflict_status": {
            "status": "NOT_OBSERVED",
            "reason": "fixture",
        },
        "supporting_evidence_refs": [evidence_ref(f"pair-{index}")],
        "adjudication_id": f"adjudication-{index:02d}",
    }


def adjudication(task_id_a: str, task_id_b: str, index: int) -> dict:
    return {
        "adjudication_id": f"adjudication-{index:02d}",
        "subject_task_ids": [task_id_a, task_id_b],
        "disposition": "NO_OVERLAP",
        "owner_id": "owner-fixture",
        "allowed_mechanical_action": "NONE",
        "problem_ids": [],
        "delta_ids": [],
        "evidence_refs": [evidence_ref(f"adjudication-{index}")],
    }


def valid_document() -> dict:
    pairs = list(combinations(ROOT_TASK_IDS, 2))
    pairwise = [pair(a, b, i) for i, (a, b) in enumerate(pairs)]
    adjudications = [adjudication(a, b, i) for i, (a, b) in enumerate(pairs)]
    return {
        "schema_version": "convergence-matrix.v1",
        "artifact_kind": "G01_CONVERGENCE_MATRIX",
        "frozen_core": {
            "ref": evidence_ref("frozen-core"),
            "sha256": "f" * 64,
        },
        "root_task_ids": ROOT_TASK_IDS.copy(),
        "candidates": [candidate(task_id) for task_id in ROOT_TASK_IDS],
        "pairwise": pairwise,
        "adjudications": adjudications,
        "integration_order": {
            "constraints": [
                {
                    "constraint_id": "order-01",
                    "before_task_id": "H3-A07",
                    "after_task_id": "H3-B05",
                    "reason": "fixture ordering evidence",
                    "related_pair_id": "adjudication-00",
                    "evidence_refs": [evidence_ref("order")],
                }
            ]
        },
        "matrix_digest": "0" * 64,
    }


def errors(document: dict) -> list:
    validator = Draft202012Validator(json.loads(SCHEMA_PATH.read_text(encoding="utf-8")))
    return list(validator.iter_errors(document))


def test_complete_structural_document_is_accepted():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    assert errors(valid_document()) == []


def test_unknown_top_level_property_is_rejected():
    document = valid_document()
    document["surprise"] = True
    assert errors(document)


def test_unknown_nested_property_is_rejected():
    document = valid_document()
    document["candidates"][0]["surprise"] = True
    assert errors(document)


def test_wrong_constant_and_type_are_rejected():
    wrong_constant = valid_document()
    wrong_constant["artifact_kind"] = "OTHER"
    wrong_type = valid_document()
    wrong_type["root_task_ids"] = "H3-A07"
    assert errors(wrong_constant)
    assert errors(wrong_type)


def test_malformed_digest_is_rejected():
    document = valid_document()
    document["matrix_digest"] = "A" * 64
    assert errors(document)


def test_malformed_git_identity_is_rejected():
    document = valid_document()
    document["candidates"][0]["candidate_sha"] = "not-a-git-object"
    assert errors(document)


def test_unsupported_disposition_is_rejected():
    document = valid_document()
    document["adjudications"][0]["disposition"] = "AUTO_MERGE"
    assert errors(document)


def test_required_omission_is_rejected():
    document = valid_document()
    del document["candidates"][0]["candidate_generation"]
    assert errors(document)


def test_wrong_array_cardinality_is_rejected():
    too_few_candidates = valid_document()
    too_few_candidates["candidates"].pop()
    too_few_pairs = valid_document()
    too_few_pairs["pairwise"].pop()
    assert errors(too_few_candidates)
    assert errors(too_few_pairs)


def test_additional_properties_are_rejected_at_nested_depth():
    document = valid_document()
    document["candidates"][0]["feature_review"]["extra"] = "no"
    assert errors(document)
