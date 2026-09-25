"""I3/I-R3 producer-schema coherence regressions for the Gate-0 owner adjudication.

Every instance in this file is built from the *frozen producer* rather than a
hand-invented shape:

* representations come from ``gate0.arms.semantic.embed_windows`` (the real
  offline semantic arm), so the SUCCEEDED path and the legitimate FAILED path
  (``dimension=0``, ``failure_reason`` set) are exercised as produced;
* ledger ``payload_ref`` values come from ``gate0.contracts.types.ArtifactRef``,
  whose vocabulary is the 13 ``ARTIFACT_TYPES`` filenames owned by
  ``schemas/gate0/registry.json``.

The three confirmed defects closed here are:

* V1-006 - ``accumulation_order`` was an unconstrained optional string, so
  ``--schemas`` PASSED a representation that ``gate0.contracts.validator``
  REFUSES (it requires exactly ``target_tick_ascending_serial``);
* V1-007 - the schema rejected the producer's own FAILED representation because
  ``dimension`` was ``exclusiveMinimum: 0`` while the producer emits ``0`` for a
  representation that produced no vector;
* V1-003 - the ledger schema still resolved ``$defs.ref.artifact_type`` to the
  dot-rejecting ``$defs.id``, so a frozen ``ArtifactRef`` was refused in the
  ledger while ``run_manifest.json`` accepted the same value.

``jsonschema`` is deliberately not used: the verifier's stdlib subset validator
in ``scripts/verify-gate0.py`` is the code under test.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from gate0.contracts.validator import validate_artifact_set

ROOT = Path(__file__).resolve().parents[3]
VERIFIER_PATH = ROOT / "scripts" / "verify-gate0.py"
UNIT_ROOT = Path(__file__).resolve().parent
FIDELITY_PATH = UNIT_ROOT / "test_schema_validator_fidelity.py"
SCHEMA_ROOT = ROOT / "schemas" / "gate0"
REGISTRY = json.loads((SCHEMA_ROOT / "registry.json").read_text(encoding="utf-8"))
DIGEST = "a" * 64


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def verifier():
    return _load_module("i3_verifier_under_test", VERIFIER_PATH)


_FIDELITY: object | None = None


def _fidelity_module():
    """The R3 lane's frozen candidate-root builder (reused, never re-declared)."""
    global _FIDELITY
    if _FIDELITY is None:
        _FIDELITY = _load_module("i3_fidelity_lane", FIDELITY_PATH)
    return _FIDELITY


@pytest.fixture(scope="module")
def fidelity():
    return _fidelity_module()


def _schema(name: str) -> dict:
    return json.loads((SCHEMA_ROOT / REGISTRY["schemas"][name]).read_text(encoding="utf-8"))


def _run(*args: object) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(VERIFIER_PATH), *[str(item) for item in args]],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )


# ---------------------------------------------------------------------------
# The frozen producer's own representation shapes.
# ---------------------------------------------------------------------------

def _produce_representation(*, window_id: str, attempt_id: str, fail: bool) -> dict:
    """Return one producer representation record as the arm emits it."""
    from gate0.adapters.embedding import FakeEmbeddingAdapter
    from gate0.arms.semantic import embed_windows
    from gate0.temporal import Rational, SampleTarget

    rows = [
        SampleTarget(f"target_{tick}", window_id, "interval_1", tick, Rational(tick, 2), None, None,
                     "VALID", "SELECTED", f"{window_id}_frame_{tick}")
        for tick in range(4)
    ]
    pixels = {} if fail else {f"{window_id}_frame_{tick}": f"pixels-{tick}".encode() for tick in range(4)}
    adapter = FakeEmbeddingAdapter({value: (1.0, 0.0, 0.0, 1.0) for value in pixels.values()})
    produced = embed_windows(rows, adapter, pixels_by_frame=pixels, revision_id="rev_1",
                             sampling_manifest_digest=DIGEST, generation_attempt_id=attempt_id)
    assert len(produced) == 1
    return produced[0].to_dict()


@pytest.fixture(scope="module")
def success_representation() -> dict:
    return _produce_representation(window_id="window_1", attempt_id="attempt_1", fail=False)


@pytest.fixture(scope="module")
def failed_representation() -> dict:
    return _produce_representation(window_id="window_2", attempt_id="attempt_2", fail=True)


def _manifest(representations: list) -> dict:
    documents = _fidelity_module()._valid_run_manifest()
    documents["representations"] = representations
    return documents


def _ledger(events: list) -> dict:
    return {"schema_version": "gate0.runtime_and_failure_ledger.v1", "events": events}


def _failure_event(**overrides: object) -> dict:
    event = {
        "event_id": "event_1", "event_type": "FAILURE", "attempt_id": "attempt_1",
        "affected_refs": [], "reason": "synthetic", "occurred_at": "1970-01-01T00:00:00Z",
    }
    event.update(overrides)
    return event


def _artifact_ref_dict(**overrides: object) -> dict:
    from gate0.contracts.types import ArtifactRef

    ref = ArtifactRef("artifact_source_1", DIGEST, "source_manifest.json")
    value = ref.to_dict()
    value.update(overrides)
    return value


# ---------------------------------------------------------------------------
# V1-006 - accumulation_order is pinned to the frozen validator's requirement.
# ---------------------------------------------------------------------------

def test_producer_success_shape_carries_the_frozen_accumulation_order(success_representation):
    """Guard: the SUCCEEDED fixture is the real arm output, not an invented shape."""
    assert success_representation["representation_status"] == "SUCCEEDED"
    assert success_representation["accumulation_order"] == "target_tick_ascending_serial"
    assert success_representation["pooling"] == "MEAN_TARGET_SLOTS"
    assert success_representation["dimension"] == 4


def test_success_representation_without_accumulation_order_is_rejected(verifier, success_representation):
    """The frozen validator requires the field; an optional schema PASSES what it REFUSES."""
    without = {key: value for key, value in success_representation.items() if key != "accumulation_order"}
    errors = verifier.validate_instance(_manifest([without]), _schema("run_manifest.json"),
                                       schema_name="run_manifest.json")
    assert errors, "omitting accumulation_order satisfied the schema (V1-006 false PASS)"


def test_success_representation_with_a_wrong_accumulation_order_is_rejected(verifier, success_representation):
    mutated = {**success_representation, "accumulation_order": "bogus_order"}
    errors = verifier.validate_instance(_manifest([mutated]), _schema("run_manifest.json"),
                                       schema_name="run_manifest.json")
    assert errors, "an unconstrained accumulation_order satisfied the schema (V1-006 false PASS)"


def test_frozen_producer_success_representation_is_accepted(verifier, success_representation):
    errors = verifier.validate_instance(_manifest([success_representation]), _schema("run_manifest.json"),
                                       schema_name="run_manifest.json")
    assert errors == [], errors


# ---------------------------------------------------------------------------
# V1-007 - the producer's legitimate FAILED representation (dimension 0).
# ---------------------------------------------------------------------------

def test_producer_failed_shape_is_the_honest_zero_dimension_row(failed_representation):
    """Guard: the FAILED fixture is the real arm output, not an invented shape."""
    assert failed_representation["representation_status"] == "FAILED"
    assert failed_representation["dimension"] == 0
    assert failed_representation["failure_reason"]
    assert "accumulation_order" not in failed_representation
    assert "vector_digest" not in failed_representation


def test_failed_representation_with_dimension_zero_is_accepted(verifier, failed_representation):
    errors = verifier.validate_instance(_manifest([failed_representation]), _schema("run_manifest.json"),
                                       schema_name="run_manifest.json")
    assert errors == [], errors


def test_negative_dimension_is_still_rejected(verifier, failed_representation):
    mutated = {**failed_representation, "dimension": -1}
    errors = verifier.validate_instance(_manifest([mutated]), _schema("run_manifest.json"),
                                       schema_name="run_manifest.json")
    assert errors, "a negative dimension satisfied the schema"


def test_schema_vocabulary_for_dimension_is_the_non_negative_matrix_type():
    """Section 9.2 types ``dimension`` as I (non-negative integer), not I>0."""
    dimension = _schema("run_manifest.json")["$defs"]["representation"]["properties"]["dimension"]
    assert dimension["type"] == "integer"
    assert dimension.get("minimum") == 0
    assert "exclusiveMinimum" not in dimension


# ---------------------------------------------------------------------------
# V1-003 - the ledger speaks the same dotted artifact-type vocabulary.
# ---------------------------------------------------------------------------

def test_ledger_defines_the_frozen_registry_artifact_type_vocabulary():
    ledger = _schema("runtime_and_failure_ledger.json")
    assert sorted(ledger["$defs"]["artifact_type"]["enum"]) == sorted(REGISTRY["artifacts"])
    assert ledger["$defs"]["ref"]["properties"]["artifact_type"] == {"$ref": "#/$defs/artifact_type"}
    # $defs.id keeps rejecting dots for genuine opaque ids.
    assert ledger["$defs"]["id"]["pattern"] == "^[a-z0-9][a-z0-9_-]{0,127}$"


def test_ledger_payload_ref_with_a_dotted_registered_artifact_type_is_accepted(verifier):
    event = _failure_event(payload_ref=_artifact_ref_dict())
    errors = verifier.validate_instance(_ledger([event]), _schema("runtime_and_failure_ledger.json"),
                                       schema_name="runtime_and_failure_ledger.json")
    assert errors == [], errors


def test_ledger_payload_ref_rejects_the_dotless_legacy_artifact_type(verifier):
    """The frozen ArtifactRef vocabulary is the registry filename, dots included."""
    event = _failure_event(payload_ref=_artifact_ref_dict(artifact_type="source_manifest"))
    errors = verifier.validate_instance(_ledger([event]), _schema("runtime_and_failure_ledger.json"),
                                       schema_name="runtime_and_failure_ledger.json")
    assert errors, "the dotless pre-repair vocabulary still satisfied the ledger schema"


def test_ledger_payload_ref_rejects_an_unregistered_artifact_type(verifier):
    event = _failure_event(payload_ref=_artifact_ref_dict(artifact_type="not_a_registered_artifact.json"))
    errors = verifier.validate_instance(_ledger([event]), _schema("runtime_and_failure_ledger.json"),
                                       schema_name="runtime_and_failure_ledger.json")
    assert errors, "an unregistered artifact type satisfied the ledger schema"


def test_ledger_payload_ref_still_rejects_a_malformed_opaque_artifact_id(verifier):
    event = _failure_event(payload_ref=_artifact_ref_dict(artifact_id="artifact.1"))
    errors = verifier.validate_instance(_ledger([event]), _schema("runtime_and_failure_ledger.json"),
                                       schema_name="runtime_and_failure_ledger.json")
    assert errors, "a dotted opaque artifact id satisfied $defs.id"


def test_ledger_payload_ref_still_accepts_a_plain_string(verifier):
    """``gate0.failure.FailureEvent.payload_ref`` is typed ``str | None``."""
    errors = verifier.validate_instance(_ledger([_failure_event(payload_ref="ledger/payload/event_1.json")]),
                                       _schema("runtime_and_failure_ledger.json"),
                                       schema_name="runtime_and_failure_ledger.json")
    assert errors == [], errors


# ---------------------------------------------------------------------------
# End-to-end: the success and failure producer paths through `--schemas`.
# ---------------------------------------------------------------------------

def _coherent_documents(fidelity) -> dict:
    documents = fidelity._valid_candidate_documents()
    documents["run_manifest.json"]["representations"] = [
        _produce_representation(window_id="window_1", attempt_id="attempt_1", fail=False),
        _produce_representation(window_id="window_2", attempt_id="attempt_2", fail=True),
    ]
    documents["runtime_and_failure_ledger.json"]["events"] = [
        _failure_event(payload_ref=_artifact_ref_dict())
    ]
    return documents


def test_producer_success_and_failed_paths_are_schema_valid_end_to_end(tmp_path, fidelity):
    documents = _coherent_documents(fidelity)
    representations = documents["run_manifest.json"]["representations"]
    assert [row["representation_status"] for row in representations] == ["SUCCEEDED", "FAILED"]
    assert representations[1]["dimension"] == 0
    root = fidelity._write_valid_candidate_root(tmp_path, documents)
    result = _run("--schemas", "--candidate-root", root)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "schemas=PASS" in result.stdout
    assert "SCHEMA_INVALID" not in result.stderr


def _drop_accumulation_order(documents: dict) -> dict:
    documents["run_manifest.json"]["representations"][0].pop("accumulation_order")
    return documents


def _wrong_accumulation_order(documents: dict) -> dict:
    documents["run_manifest.json"]["representations"][0]["accumulation_order"] = "bogus_order"
    return documents


def _negative_dimension(documents: dict) -> dict:
    documents["run_manifest.json"]["representations"][1]["dimension"] = -1
    return documents


def _dotless_ledger_artifact_type(documents: dict) -> dict:
    documents["runtime_and_failure_ledger.json"]["events"][0]["payload_ref"]["artifact_type"] = "source_manifest"
    return documents


@pytest.mark.parametrize(
    "mutate",
    [_drop_accumulation_order, _wrong_accumulation_order, _negative_dimension, _dotless_ledger_artifact_type],
    ids=["missing-accumulation-order", "wrong-accumulation-order", "negative-dimension", "dotless-ledger-artifact-type"],
)
def test_mutated_candidate_root_is_refused_end_to_end(tmp_path, fidelity, mutate):
    root = fidelity._write_valid_candidate_root(tmp_path, mutate(_coherent_documents(fidelity)))
    result = _run("--schemas", "--candidate-root", root)
    assert result.returncode == 30, result.stdout + result.stderr
    assert "SCHEMA_INVALID" in result.stderr, result.stderr


# ---------------------------------------------------------------------------
# V3-001 - the sampler's source-identity-only row must satisfy BOTH halves of
# the verifier: the schema mode and `validate_artifact_set`.
# ---------------------------------------------------------------------------

CLOSURE_FIXTURE = ROOT / "tests" / "gate0" / "fixtures" / "semantic-closure"


def _produced_source_identity_row() -> dict:
    """One real `gate0.temporal.sample_targets` row whose only identity is `source_frame_identity`."""
    from gate0.adapters.decoder import DecodedFrame
    from gate0.inventory import RevisionRef
    from gate0.temporal import sample_targets

    revision = RevisionRef("rev_1", "content_1", "synthetic://archive/one", 0, "config")
    frame = DecodedFrame(0, 1, 25, 7, 3, None, None, source_frame_identity="frame_alpha")
    selected = [row for row in sample_targets(revision, (frame,), window_count=1)
                if row.coverage_status == "SELECTED"]
    assert len(selected) == 1
    return selected[0].to_dict()


def _source_identity_documents(fidelity) -> dict:
    documents = _coherent_documents(fidelity)
    documents["window_sample_manifest.jsonl"] = fidelity._envelope(
        "sample_target_1", "sample_target", _produced_source_identity_row())
    return documents


def test_produced_source_identity_row_declares_the_required_mapping_ref():
    """Guard: this is the real producer output, not an invented shape."""
    row = _produced_source_identity_row()
    assert (row["pts_status"], row["coverage_status"]) == ("VALID", "SELECTED")
    assert "selected_frame_id" not in row
    assert row["source_frame_identity"] == "frame_alpha"
    assert row.get("mapping_ref"), row


def test_produced_source_identity_row_passes_both_verifier_halves(tmp_path, fidelity, verifier):
    """`--schemas` and `validate_artifact_set` must agree on the same produced record."""
    root = fidelity._write_valid_candidate_root(tmp_path, _source_identity_documents(fidelity))
    result = _run("--schemas", "--candidate-root", root)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "schemas=PASS" in result.stdout

    candidate = verifier.load_candidate_root(CLOSURE_FIXTURE)
    candidate["window_sample_manifest.jsonl"] = [_produced_source_identity_row()]
    assert validate_artifact_set(candidate) is True


def test_produced_source_identity_row_without_mapping_ref_is_refused_after_repair_of_the_row(tmp_path, fidelity):
    """The schema half still refuses the pre-repair row shape."""
    documents = _source_identity_documents(fidelity)
    row = documents["window_sample_manifest.jsonl"]["payload"]
    row.pop("mapping_ref")
    root = fidelity._write_valid_candidate_root(tmp_path, documents)
    result = _run("--schemas", "--candidate-root", root)
    assert result.returncode == 30, result.stdout + result.stderr
    assert "SCHEMA_INVALID" in result.stderr, result.stderr
    assert "mapping_ref" in result.stderr, result.stderr
