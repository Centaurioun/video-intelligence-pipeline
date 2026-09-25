"""Durable in-repo negative controls for the ``gate3.runmanifest`` inventory protocol.

Finding S4-F20 recorded that the run-manifest / module-execution inventory guards had no
dedicated in-repo test module.  This module locks the FR-07/FR-08 fail-closed behaviour of
``gate3.runmanifest`` (the single producer) and of the ``gate3.receipt`` re-export that the
receipt suite axis consumes:

* ``module_execution_errors`` refuses a ``harness-local:`` chain step (the harness's own
  chain steps are named that way on purpose so they can never be mistaken for suite
  modules) and refuses a module name that is absent from the expected inventory;
* it accepts the EXACT inventory and stays silent about a correctly recorded module;
* ``receipt.suite_completeness_errors`` derives from the persisted per-module records and
  refuses the same forged collections;
* ``manifest_inventory_errors`` fails closed on a missing inventory key, a forged digest,
  and an undeclared load-bearing path -- and ``build_run_manifest`` records an
  unresolvable declared entry as a failure instead of silently dropping it.

Every fixture is local and synthetic.  The tests work inside a private synthetic
repository root because ``build_run_manifest``, ``manifest_inventory_errors`` and
``reconcile_output_artifact_digests`` all resolve against ``pathlib.Path.cwd()``: doing so
makes the expected executed-module inventory deterministic and independent of the test
modules the real repository happens to hold.
"""
from __future__ import annotations

import pathlib

import pytest

from gate3 import authority
from gate3 import receipt as receipt_module
from gate3 import runmanifest

ATTEMPT_ID = "attempt-w8-inventory-1"
RUN_ID = "run-w8-inventory-1"
IDEMPOTENCY_KEY = "w8-inventory-logical-run"
CANDIDATE_SHA = "c" * 40
REAL_MODULE = "test_w8_synthetic"


@pytest.fixture
def synthetic_root(tmp_path: pathlib.Path, monkeypatch) -> pathlib.Path:
    """An isolated repository root with exactly one load-bearing gate-3 test module."""
    root = tmp_path / "repo"
    for relative in ("tests/gate3", "src/gate3", "schemas/gate3", "scripts"):
        (root / relative).mkdir(parents=True)
    (root / "tests/gate3" / f"{REAL_MODULE}.py").write_text("# synthetic gate-3 module\n")
    (root / "src/gate3/w8_module.py").write_text("# synthetic module\n")
    (root / "schemas/gate3/w8_schema.json").write_text("{}\n")
    (root / "scripts/w8-run.sh").write_text("#!/bin/sh\n")
    monkeypatch.chdir(root)
    return root


def _execution_record(module: str) -> dict:
    return dict(module=module, phase="A", executed=True, returncode=0, outcome="PASS",
                stdout="", stderr="")


def _collection(modules) -> dict:
    return runmanifest.build_module_execution_records(
        run_id=RUN_ID,
        attempt_id=ATTEMPT_ID,
        idempotency_key=IDEMPOTENCY_KEY,
        candidate_revision=CANDIDATE_SHA,
        records=[_execution_record(module) for module in modules],
    )


def _manifest(collection: dict) -> dict:
    totals = runmanifest.derive_module_totals(collection)
    return runmanifest.build_run_manifest(
        run_id=RUN_ID,
        attempt_id=ATTEMPT_ID,
        idempotency_key=IDEMPOTENCY_KEY,
        input_revision_refs=[CANDIDATE_SHA],
        policy_decision_refs=["decision-w8-inventory-1"],
        profile_config_digests=[],
        tool_runtime_observations={
            "modules_executed": totals["modules_executed"],
            "tests_passed": totals["modules_passed"],
        },
        output_artifact_digests=[],
        failures=[],
        resource_evidence_ref="lease-evidence.json",
    )


# --------------------------------------------------------------- the honest direction
def test_module_execution_errors_accepts_the_exact_manifest_inventory(synthetic_root):
    collection = _collection([REAL_MODULE])
    manifest = _manifest(collection)
    expected = receipt_module.expected_module_inventory(manifest)

    assert expected == {REAL_MODULE}
    assert runmanifest.module_execution_errors(collection, manifest, expected_modules=expected) == []
    assert receipt_module.module_execution_errors is runmanifest.module_execution_errors
    assert receipt_module.suite_completeness_errors(
        manifest, None, 1, module_execution=collection, expected_modules=expected) == []


# --------------------------------------------- harness-local names are never suite modules
def test_module_execution_errors_refuses_harness_local_module_names(synthetic_root):
    collection = _collection(["harness-local:source_identity"])
    manifest = _manifest(collection)
    expected = receipt_module.expected_module_inventory(manifest)

    errors = runmanifest.module_execution_errors(collection, manifest, expected_modules=expected)

    assert "MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY:harness-local:source_identity" in errors
    assert f"MODULE_EXECUTION_RECORD_MISSING:{REAL_MODULE}" in errors
    # The receipt's suite axis is the consuming seam and refuses the same collection.
    suite = receipt_module.suite_completeness_errors(
        manifest, None, 1, module_execution=collection, expected_modules=expected)
    assert "MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY:harness-local:source_identity" in suite


def test_harness_local_chain_evidence_is_not_admitted_as_a_suite_run(synthetic_root, tmp_path):
    """The chain's real ``harness-local:`` shape (functional_prototype steps) is refused."""
    chain_steps = ["source_identity", "temporal_measurement", "refinement", "editorial_decision",
                   "edit_plan", "placement", "render", "rendered_mapping", "reverse_resolution",
                   "verifier", "technical_qc"]
    collection = _collection([f"harness-local:{step}" for step in chain_steps])
    manifest = _manifest(collection)
    expected = receipt_module.expected_module_inventory(manifest)
    collection_path = tmp_path / "module-execution-records.json"
    runmanifest.persist_run_manifest(collection, collection_path)

    errors = runmanifest.module_execution_errors(collection, manifest, expected_modules=expected)

    assert sorted(errors) == sorted(
        [f"MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY:harness-local:{step}" for step in chain_steps]
        + [f"MODULE_EXECUTION_RECORD_MISSING:{REAL_MODULE}"]
    )
    assert all(error.startswith("MODULE_EXECUTION_RECORD_") for error in errors)


# ------------------------------------------- a name absent from the inventory is refused
def test_module_execution_errors_refuses_a_module_absent_from_the_inventory(synthetic_root):
    collection = _collection([REAL_MODULE, "test_absent_from_inventory"])
    manifest = _manifest(collection)
    expected = receipt_module.expected_module_inventory(manifest)

    errors = runmanifest.module_execution_errors(collection, manifest, expected_modules=expected)

    # Only the foreign module is refused: the recorded inventory module stays admissible and
    # the manifest's own aggregates still agree with the derived records.
    assert errors == ["MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY:test_absent_from_inventory"]
    assert not any(REAL_MODULE in error for error in errors)


def test_module_execution_errors_refuses_every_record_when_the_inventory_is_unresolvable(
        synthetic_root):
    collection = _collection([REAL_MODULE])
    manifest = _manifest(collection)
    manifest = {k: v for k, v in manifest.items() if k != "output_artifact_digests"}

    errors = runmanifest.module_execution_errors(collection, manifest, expected_modules=())

    # Fail-closed: an unresolvable expected inventory refuses every recorded module
    # (``receipt.suite_completeness_errors`` passes an empty tuple in exactly that case).
    assert errors == [f"MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY:{REAL_MODULE}"]


# ------------------------------------------------ forged per-record / attempt identity
def test_module_execution_errors_refuses_a_forged_record_digest(synthetic_root):
    collection = _collection([REAL_MODULE])
    manifest = _manifest(collection)
    expected = receipt_module.expected_module_inventory(manifest)
    collection["records"][0]["record_digest"] = "0" * 64
    # Re-seal the collection digest so ONLY the per-record digest is contradicted.
    collection["evidence_digest"] = authority.evidence_digest(
        authority.RECORD_KIND_RUN_EVIDENCE, collection)

    errors = runmanifest.module_execution_errors(collection, manifest, expected_modules=expected)

    assert errors == [f"MODULE_EXECUTION_RECORD_DIGEST_MISMATCH:{REAL_MODULE}"]


def test_module_execution_errors_refuses_a_tampered_collection_digest(synthetic_root):
    collection = _collection([REAL_MODULE])
    manifest = _manifest(collection)
    expected = receipt_module.expected_module_inventory(manifest)
    collection["evidence_digest"] = "0" * 64

    errors = runmanifest.module_execution_errors(collection, manifest, expected_modules=expected)

    assert errors == ["MODULE_EXECUTION_EVIDENCE_DIGEST_MISMATCH"]


def test_module_execution_errors_refuses_evidence_not_bound_to_the_run_attempt(synthetic_root):
    collection = _collection([REAL_MODULE])
    manifest = _manifest(collection)
    expected = receipt_module.expected_module_inventory(manifest)
    collection["attempt_id"] = "attempt-some-other-run"

    errors = runmanifest.module_execution_errors(collection, manifest, expected_modules=expected)

    assert "MODULE_EXECUTION_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT" in errors


# ------------------------------------------------ persisted inventory reconciliation
def test_manifest_inventory_absent_key_is_refused(synthetic_root):
    manifest = _manifest(_collection([REAL_MODULE]))
    manifest.pop("output_artifact_digests")

    assert receipt_module.manifest_inventory_errors(manifest) == ["RUN_MANIFEST_INVENTORY_ABSENT"]
    assert receipt_module.manifest_inventory_errors({"output_artifact_digests": []}) == [
        "RUN_MANIFEST_INVENTORY_ABSENT"]


def test_manifest_inventory_refuses_a_forged_digest(synthetic_root):
    manifest = _manifest(_collection([REAL_MODULE]))
    manifest["output_artifact_digests"] = [
        f"src/gate3/w8_module.py:{'0' * 64}" if entry.startswith("src/gate3/w8_module.py:")
        else entry
        for entry in manifest["output_artifact_digests"]
    ]

    errors = receipt_module.manifest_inventory_errors(manifest)

    assert errors and errors[0].startswith("RUN_MANIFEST_INVENTORY_INCONSISTENT:DIGEST_MISMATCH")


def test_manifest_inventory_refuses_an_undeclared_load_bearing_path(synthetic_root):
    manifest = _manifest(_collection([REAL_MODULE]))
    manifest["output_artifact_digests"] = [
        entry for entry in manifest["output_artifact_digests"]
        if not entry.startswith("scripts/w8-run.sh:")
    ]

    errors = receipt_module.manifest_inventory_errors(manifest)

    assert errors == ["RUN_MANIFEST_INVENTORY_INCOMPLETE:1_LOAD_BEARING_PATH(S)_UNDECLARED"]


def test_unresolvable_declared_digest_is_recorded_and_dropped(synthetic_root):
    manifest = runmanifest.build_run_manifest(
        run_id=RUN_ID,
        attempt_id=ATTEMPT_ID,
        idempotency_key=IDEMPOTENCY_KEY,
        input_revision_refs=[CANDIDATE_SHA],
        policy_decision_refs=[],
        profile_config_digests=[],
        tool_runtime_observations={},
        output_artifact_digests=[f"src/gate3/absent_module.py:{'0' * 64}"],
        failures=[],
        resource_evidence_ref="lease-evidence.json",
    )

    assert [failure["kind"] for failure in manifest["failures"]] == ["DIGEST_UNVERIFIABLE"]
    declared_paths = {entry.rsplit(":", 1)[0] for entry in manifest["output_artifact_digests"]}
    assert "src/gate3/absent_module.py" not in declared_paths
    assert f"tests/gate3/{REAL_MODULE}.py" in declared_paths
