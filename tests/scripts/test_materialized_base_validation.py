from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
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
    record_path.parent.mkdir(parents=True, exist_ok=True)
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
    overlay.update({
        "base_sha": "d6309b247a4336c65484d00c3c5a530aa7c3fe64",
        "candidate_sha": "1" * 40,
        "candidate_tree": "2" * 40,
        "dependency_heads": {"H3-E01": "1" * 40},
        "reconciled_at_head": "3" * 40,
    })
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


def test_fresh_deferred_e02_overlay_is_not_a_historical_materialized_base():
    module = load_module()
    fresh = json.loads(
        (ROOT / ".orchestration/remaining-work/prompts/H3-E02/overlay-after-final-e01-timebase-001.json")
        .read_text(encoding="utf-8")
    )
    assert fresh["dependency_materialization"] == "DEFERRED_TO_FUTURE_BUILD_WORKTREE"
    assert "dependency_materialization_reconciliation_ref" not in fresh
    assert module.is_materialized_base_candidate(
        "H3-E02",
        fresh,
        overlay_ref=".orchestration/remaining-work/prompts/H3-E02/overlay-after-final-e01-timebase-001.json",
    ) is False


def test_future_e02_materialization_ref_is_not_a_pinned_legacy_marker():
    module = load_module()
    future = {
        "task_id": "H3-E02",
        "base_sha": "0f5b2c22965870578a4f57bd5fdcf84569c07a89",
        "candidate_sha": "1" * 40,
        "candidate_tree": "2" * 40,
        "dependency_heads": {"H3-E01": "1" * 40},
        "dependency_materialization_reconciliation_ref": {
            "path": ".orchestration/remaining-work/runs/H3-E02/future-materialization.json",
            "sha256": "3" * 64,
        },
    }
    assert module.is_materialized_base_candidate(
        "H3-E02",
        future,
        overlay_ref=".orchestration/remaining-work/prompts/H3-E02/overlay-future.json",
    ) is False


def test_exact_historical_e02_materialization_still_authenticates_all_pinned_checks(tmp_path):
    module, _record_path, record, overlay, node = fixture(tmp_path)
    assert module.is_materialized_base_candidate("H3-E02", overlay) is True
    assert module.EXPECTED_OVERLAY == ".orchestration/remaining-work/prompts/H3-E02/overlay-successor-004.json"
    assert module.EXECUTION_BASE == "435050190ed520704d8b4d1cdd83718a0623b54c"
    assert module.DEPENDENCY_SHA == "5a092cd27f7eebfa61c6e2736e537aa0f2899d24"
    assert record["dependency_tree"] == "994030816eca9db050a3ba53945baeb31b6c11a3"

    # The validator reads the pinned reconciliation record and Git graph from root.
    # Reuse the current repository's Git database through a temporary worktree marker.
    git_dir = subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-parse", "--absolute-git-dir"], text=True
    ).strip()
    (tmp_path / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    assert validate(module, tmp_path, overlay, node) is None


@pytest.mark.parametrize(
    ("strip", "expected"),
    [
        ("reconciliation_ref", "materialized_base_metadata_missing"),
        ("candidate_sha", "materialized_base_dependency_tree_mismatch"),
    ],
)
def test_partially_stripped_historical_metadata_fails_closed(tmp_path, strip, expected):
    module, _record_path, _record, overlay, node = fixture(tmp_path)
    if strip == "reconciliation_ref":
        overlay.pop("dependency_materialization_reconciliation_ref")
    else:
        overlay.pop("candidate_sha")
    assert module.is_materialized_base_candidate("H3-E02", overlay) is True
    assert validate(module, tmp_path, overlay, node) == expected


def test_historical_overlay_identity_refuses_when_all_content_markers_are_stripped(tmp_path):
    module, _record_path, _record, overlay, node = fixture(tmp_path)
    overlay.update({
        "base_sha": "0f5b2c22965870578a4f57bd5fdcf84569c07a89",
        "candidate_sha": None,
        "candidate_tree": None,
        "dependency_heads": {"H3-E01": "fe8bb575866522939d93a535ff1dab132bd25c4f"},
        "reconciled_at_head": "86db9937312135cdc9c6eed760814d60368077c5",
    })
    overlay.pop("dependency_materialization_reconciliation_ref")
    assert module.is_materialized_base_candidate(
        "H3-E02", overlay, overlay_ref=module.EXPECTED_OVERLAY
    ) is True
    assert validate(module, tmp_path, overlay, node) == "materialized_base_metadata_missing"


def test_non_e02_task_with_exact_e02_materialization_markers_is_refused(tmp_path):
    module, _record_path, _record, overlay, node = fixture(tmp_path)
    assert module.is_materialized_base_candidate("H3-A03", overlay) is True
    assert validate(module, tmp_path, overlay, node, task_id="H3-A03") == \
        "materialized_base_metadata_on_nonmaterialized_task"


def test_c03_profile_marker_is_explicit_and_missing_record_fails_closed(tmp_path):
    module = load_module()
    overlay = {"task_id": "H3-C03", "base_sha": "1" * 40,
               "dependency_heads": {
                   "H3-C02": "44a7d4d931d5219efc781f8da54fab850ba8bcc1",
                   "H3-B02": "f7f415648e4e7521502efe8da7fd0f352d8fc7bc"},
               "dependency_materialization_reconciliation_ref": {
                   "path": ".orchestration/remaining-work/runs/H3-C03/dependency-closure-reconciliation-20261006.json",
                   "sha256": "2" * 64}}
    node = {"dependencies": [
        {"node_id": "H3-C02", "kind": "HARD_BUILD_DEPENDENCY"},
        {"node_id": "H3-B02", "kind": "HARD_BUILD_DEPENDENCY"}]}
    assert module.is_materialized_base_candidate("H3-C03", overlay, overlay_ref=".orchestration/remaining-work/prompts/H3-C03/overlay-after-dependency-closure-reconciliation-001.json")
    assert module.validate_materialized_base(
        tmp_path, "H3-C03", node, overlay, current_controller_sha="3" * 40,
        generated_at_head=None, overlay_ref=".orchestration/remaining-work/prompts/H3-C03/overlay-after-dependency-closure-reconciliation-001.json",
    ) == "materialized_base_execution_base_mismatch"


def _c03_projection_repo(tmp_path):
    module = load_module()
    root = tmp_path / "c03-repo"
    root.mkdir()
    source_root = ROOT
    def git(*args, input=None):
        return subprocess.run(["git", "-C", str(root), *args], input=input,
                              capture_output=True, check=True)
    git("init", "--quiet", "--initial-branch=main")
    git("config", "user.name", "C03 fixture")
    git("config", "user.email", "c03@example.invalid")
    subprocess.run(["git", "-C", str(root), "fetch", "--quiet", str(source_root), module.C03_DCM1], check=True)
    subprocess.run(["git", "-C", str(root), "fetch", "--quiet", str(source_root), module.C03_MANIFEST_COMMIT], check=True)
    git("checkout", "--quiet", "--detach", module.C03_DCM1)
    raw = subprocess.run(["git", "-C", str(source_root), "show", f"{module.C03_MANIFEST_COMMIT}:{module.C03_MANIFEST_PATH}"], capture_output=True, check=True).stdout
    manifest = json.loads(raw)
    targets = {entry["path"]: entry["target_blob"] for entry in manifest["entries"]}
    record = {"task_id": "H3-C03", "dcm1_sha": module.C03_DCM1, "dcm1_tree": module.C03_DCM1_TREE,
              "manifest_sha256": module.C03_MANIFEST_SHA256, "execution_base_sha": module.C03_DCM1,
              "dependency_heads": module.C03_DEPENDENCIES, "canonical_main_at_activation": "9f95b25f93cf6e5011b966209d882bc0fb2e60e6",
              "target_blobs": targets, "overlay_ref": module.C03_OVERLAY}
    record_raw = (json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n").encode()
    record_path = root / module.C03_RECORD
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_bytes(record_raw)
    overlay = {"task_id": "H3-C03", "version": "h3-c03-overlay-after-dependency-closure-reconciliation-v1.0.0",
               "base_sha": module.C03_DCM1, "dependency_heads": module.C03_DEPENDENCIES,
               "prompt_core_version": "h3-c03-core-v1.0.3",
               "dependency_materialization_reconciliation_ref": {"path": module.C03_RECORD, "sha256": __import__("hashlib").sha256(record_raw).hexdigest()}}
    overlay_path = root / module.C03_OVERLAY
    overlay_path.parent.mkdir(parents=True, exist_ok=True)
    overlay_path.write_text(json.dumps(overlay, sort_keys=True) + "\n")
    git("add", module.C03_RECORD, module.C03_OVERLAY)
    git("commit", "--quiet", "-m", "synthetic C03 activation fixture")
    head = git("rev-parse", "HEAD").stdout.decode().strip()
    node = {"dependencies": [{"node_id": "H3-C02", "kind": "HARD_BUILD_DEPENDENCY"},
                             {"node_id": "H3-B02", "kind": "HARD_BUILD_DEPENDENCY"}]}
    return module, root, node, overlay, head


def test_c03_profile_authenticates_exact_projection_and_generated_head(tmp_path):
    module, root, node, overlay, head = _c03_projection_repo(tmp_path)
    assert module.validate_materialized_base(
        root, "H3-C03", node, overlay, current_controller_sha="9f95b25f93cf6e5011b966209d882bc0fb2e60e6",
        generated_at_head=head, overlay_ref=module.C03_OVERLAY,
    ) is None

    overlay["dependency_heads"]["H3-B02"] = "0" * 40
    assert module.validate_materialized_base(
        root, "H3-C03", node, overlay, current_controller_sha="9f95b25f93cf6e5011b966209d882bc0fb2e60e6",
        generated_at_head=head, overlay_ref=module.C03_OVERLAY,
    ) == "materialized_base_reconciliation_evidence_mismatch"


def test_c03_exact_profile_authenticates_when_overlay_ref_is_omitted(tmp_path):
    module, root, node, overlay, head = _c03_projection_repo(tmp_path)
    assert module.validate_materialized_base(
        root, "H3-C03", node, overlay,
        current_controller_sha="9f95b25f93cf6e5011b966209d882bc0fb2e60e6",
        generated_at_head=head,
    ) is None


def test_c03_tampered_profile_fails_closed_when_overlay_ref_is_omitted(tmp_path):
    module, root, node, overlay, head = _c03_projection_repo(tmp_path)
    overlay["dependency_materialization_reconciliation_ref"]["sha256"] = "0" * 64
    assert module.validate_materialized_base(
        root, "H3-C03", node, overlay,
        current_controller_sha="9f95b25f93cf6e5011b966209d882bc0fb2e60e6",
        generated_at_head=head,
    ) == "materialized_base_manifest_binding_mismatch"


def test_c03_exact_profile_is_candidate_without_overlay_ref():
    module = load_module()
    overlay = {
        "task_id": "H3-C03",
        "version": "h3-c03-overlay-after-dependency-closure-reconciliation-v1.0.0",
        "base_sha": module.C03_DCM1,
        "dependency_heads": module.C03_DEPENDENCIES,
        "dependency_materialization_reconciliation_ref": {
            "path": module.C03_RECORD,
            "sha256": "a" * 64,
        },
    }
    assert module.is_materialized_base_candidate("H3-C03", overlay) is True


@pytest.mark.parametrize("field,value", [
    ("task_id", "H3-C04"),
    ("version", "h3-c03-overlay-after-dependency-closure-reconciliation-v1.0.1"),
    ("base_sha", "0" * 40),
    ("dependency_heads", {"H3-C02": "0" * 40, "H3-B02": "f7f415648e4e7521502efe8da7fd0f352d8fc7bc"}),
    ("dependency_materialization_reconciliation_ref", {"path": "untrusted.json", "sha256": "a" * 64}),
])
def test_c03_malformed_or_near_miss_profile_is_not_candidate(field, value):
    module = load_module()
    overlay = {
        "task_id": "H3-C03",
        "version": "h3-c03-overlay-after-dependency-closure-reconciliation-v1.0.0",
        "base_sha": module.C03_DCM1,
        "dependency_heads": module.C03_DEPENDENCIES,
        "dependency_materialization_reconciliation_ref": {
            "path": module.C03_RECORD,
            "sha256": "a" * 64,
        },
    }
    overlay[field] = value
    assert module.is_materialized_base_candidate("H3-C03", overlay) is False


def test_c03_exact_overlay_ref_still_selects_deep_authentication_for_malformed_profile():
    module = load_module()
    overlay = {"task_id": "H3-C03"}
    assert module.is_materialized_base_candidate(
        "H3-C03", overlay, overlay_ref=module.C03_OVERLAY
    ) is True


@pytest.mark.parametrize("field", ["path", "sha256"])
def test_wrong_historical_reconciliation_refuses(tmp_path, field):
    module, _record_path, _record, overlay, node = fixture(tmp_path)
    overlay["dependency_materialization_reconciliation_ref"][field] = (
        "untrusted.json" if field == "path" else "0" * 64
    )
    assert validate(module, tmp_path, overlay, node) == \
        "materialized_base_reconciliation_binding_mismatch"
