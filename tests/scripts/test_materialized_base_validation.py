from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "remaining_work_materialized_base.py"
RECORD = ROOT / "tests/scripts/fixtures/h3-e02-dependency-materialization-reconciliation.json"
OVERLAY_REF = ".orchestration/remaining-work/prompts/H3-E02/overlay-successor-004.json"
_DEFAULT_GENERATION = object()


def load_module():
    spec = importlib.util.spec_from_file_location("remaining_work_materialized_base_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fixture(tmp_path: Path):
    module = load_module()
    record_path = tmp_path / module.RECONCILIATION_REF
    record_path.parent.mkdir(parents=True)
    shutil.copyfile(RECORD, record_path)
    record = json.loads(record_path.read_text())
    overlay = {
        "base_sha": module.EXECUTION_BASE,
        "candidate_sha": module.DEPENDENCY_SHA,
        "candidate_tree": record["dependency_tree"],
        "dependency_heads": {"H3-E01": module.DEPENDENCY_SHA},
        "dependency_materialization_reconciliation_ref": {
            "disposition": "KEEP_CURRENT_CONTROLLER_WHOLE_FILE",
            "overrides": record["controller_winning_blobs"],
            "path": module.RECONCILIATION_REF,
            "sha256": module.RECONCILIATION_SHA256,
        },
        "reconciled_at_head": module.EXECUTION_BASE,
    }
    node = {
        "dependencies": [{"node_id": "H3-E01", "kind": "HARD_BUILD_DEPENDENCY"}],
    }
    return module, record_path, record, overlay, node


def validate(module, root, overlay, node, *, task_id="H3-E02", generation=_DEFAULT_GENERATION):
    if generation is _DEFAULT_GENERATION:
        generation = module.GENERATION_HEAD
    return module.validate_materialized_base(
        root, task_id, node, overlay,
        current_controller_sha=module.CONTROLLER_BASE,
        generated_at_head=generation,
        overlay_ref=OVERLAY_REF,
    )


@pytest.mark.parametrize(
    ("tamper", "expected"),
    [
        ("extra_conflict", "materialized_base_reconciliation_digest_mismatch"),
        ("missing_conflict", "materialized_base_reconciliation_digest_mismatch"),
        ("wrong_controller_blob", "materialized_base_reconciliation_digest_mismatch"),
        ("wrong_product_blob", "materialized_base_reconciliation_digest_mismatch"),
        ("wrong_merge_tree", "materialized_base_reconciliation_digest_mismatch"),
    ],
)
def test_reconciliation_mutations_are_rejected_by_exact_digest(tmp_path, tamper, expected):
    module, record_path, record, overlay, node = fixture(tmp_path)
    if tamper == "extra_conflict":
        record["conflict_paths"].append("src/extra.py")
    elif tamper == "missing_conflict":
        record["conflict_paths"].pop()
    elif tamper == "wrong_controller_blob":
        first = next(iter(record["controller_winning_blobs"]))
        record["controller_winning_blobs"][first] = "0" * 40
    elif tamper == "wrong_product_blob":
        first = next(iter(record["source_test_merge_blobs"]))
        record["source_test_merge_blobs"][first] = "0" * 40
    elif tamper == "wrong_merge_tree":
        record["materialization_merge_tree"] = "0" * 40
    record_path.write_text(json.dumps(record), encoding="utf-8")
    assert validate(module, tmp_path, overlay, node) == expected


@pytest.mark.parametrize(
    ("tamper", "expected"),
    [
        ("wrong_dependency", "materialized_base_dependency_mismatch"),
        ("wrong_execution_base", "materialized_base_execution_base_mismatch"),
        ("wrong_reconciliation_digest", "materialized_base_reconciliation_binding_mismatch"),
    ],
)
def test_overlay_binding_mutations_are_rejected(tmp_path, tamper, expected):
    module, _record_path, _record, overlay, node = fixture(tmp_path)
    if tamper == "wrong_dependency":
        overlay["dependency_heads"]["H3-E01"] = "0" * 40
    elif tamper == "wrong_execution_base":
        overlay["base_sha"] = "0" * 40
    elif tamper == "wrong_reconciliation_digest":
        overlay["dependency_materialization_reconciliation_ref"]["sha256"] = "0" * 64
    assert validate(module, tmp_path, overlay, node) == expected


def test_wrong_generated_at_head_is_rejected(tmp_path):
    module, _record_path, _record, overlay, node = fixture(tmp_path)
    assert validate(module, tmp_path, overlay, node, generation="1" * 40) == \
        "materialized_base_generated_at_head_mismatch"


def test_missing_generated_at_head_is_rejected(tmp_path):
    module, _record_path, _record, overlay, node = fixture(tmp_path)
    assert validate(module, tmp_path, overlay, node, generation=None) == \
        "materialized_base_generated_at_head_mismatch"


def test_unrelated_task_and_nonmaterialized_task_metadata_are_rejected(tmp_path):
    module, _record_path, _record, overlay, node = fixture(tmp_path)
    assert validate(module, tmp_path, overlay, node, task_id="H3-X01") == \
        "materialized_base_metadata_on_nonmaterialized_task"


def test_legacy_reconciliation_on_other_task_is_not_the_e02_exception(tmp_path):
    module, _record_path, _record, overlay, node = fixture(tmp_path)
    overlay["base_sha"] = "d6309b247a4336c65484d00c3c5a530aa7c3fe64"
    overlay["dependency_materialization_reconciliation_ref"] = {
        "disposition": "USE_WHOLE_FILE_CURRENT_CONTROLLER_RUN_RECORDS",
        "overrides": {},
        "path": ".orchestration/remaining-work/runs/H3-A03/dependency-materialization-reconciliation.json",
        "sha256": "a" * 64,
    }
    assert module.is_materialized_base_candidate("H3-A03", overlay) is False
    assert validate(module, tmp_path, overlay, node, task_id="H3-A03") is None


def test_h3_e02_without_materialized_evidence_is_rejected(tmp_path):
    module, _record_path, _record, overlay, node = fixture(tmp_path)
    overlay.pop("dependency_materialization_reconciliation_ref")
    assert validate(module, tmp_path, overlay, node) == "materialized_base_metadata_missing"


def test_reconciliation_file_must_match_the_pinned_sha256(tmp_path):
    module, record_path, _record, overlay, node = fixture(tmp_path)
    record_path.write_bytes(b"{}\n")
    assert validate(module, tmp_path, overlay, node) == "materialized_base_reconciliation_digest_mismatch"
