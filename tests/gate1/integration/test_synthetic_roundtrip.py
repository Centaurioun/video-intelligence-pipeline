import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from gate1.comparison import material_projection
from gate1.control import run_synthetic
from gate1.descriptors import MATERIAL_DESCRIPTOR_FIELDS, validate_descriptor
from gate1.errors import Gate1Error
from gate1.verify import VerifiedRun, verify_run


def spec(**overrides):
    values = {
        "mode": "SYNTHETIC",
        "comparison_id": "cmp-1",
        "protocol_id": "proto-1",
        "arm_ids": ["arm-a", "arm-b"],
        "query_ids": ["q1", "q2"],
        "candidate_ids": ["c1", "c2", "c3"],
        "scores": {
            "arm-a": {"q1": {"c1": 0.5, "c2": 0.9, "c3": 0.1}, "q2": {"c1": 0.2, "c2": 0.2, "c3": 0.7}},
            "arm-b": {"q1": {"c1": 0.9, "c2": 0.1, "c3": 0.4}, "q2": {"c1": 0.3, "c2": 0.8, "c3": 0.3}},
        },
        "labels": {"u1": 0.9, "u2": 0.9},
        "label_version": "labels-v1",
        "metric_name": "mean_label",
        "threshold": 0.5,
        "comparison": ">=",
        "execution_status": "SUCCEEDED",
    }
    values.update(overrides)
    return values


def test_valid_synthetic_run_is_repeatable_and_verifiable(tmp_path):
    left = run_synthetic(spec(), tmp_path / "left")
    right = run_synthetic(spec(), tmp_path / "right")
    assert isinstance(left, VerifiedRun)
    assert set(left.artifact_bytes) == set(right.artifact_bytes)
    for path, blob in left.artifact_bytes.items():
        assert blob == right.artifact_bytes[path], path
    assert left.report == right.report
    assert left.report["outcome"] in {"PASS", "FAIL", "NO_CONCLUSION"}
    # No winner, promotion, or real-performance language anywhere in the verified report.
    rendered = json.dumps(left.report).lower()
    for term in ("winner", "promot", "superior", "real_"):
        assert term not in rendered


_XPROC_DETERMINISM_PROBE = '''
import hashlib, json, os, pathlib, sys, tempfile
from gate1.control import run_synthetic

spec = json.loads(sys.argv[1])
with tempfile.TemporaryDirectory() as destination:
    verified = run_synthetic(spec, pathlib.Path(destination))
    digest = hashlib.sha256()
    for name in sorted(verified.artifact_bytes):
        digest.update(name.encode("utf-8"))
        digest.update(verified.artifact_bytes[name])
    sys.stdout.write(digest.hexdigest())
'''


def test_run_root_bytes_are_identical_across_separate_interpreter_processes(tmp_path):
    """The sealed-run identity must not depend on in-process state or hash ordering.

    ``test_valid_synthetic_run_is_repeatable_and_verifiable`` only proves repeatability
    inside one interpreter, where the same ``PYTHONHASHSEED`` and import state apply.
    A framework whose sealed artifact identity changed across processes would not be a
    reproducible benchmark substrate, so the round trip is repeated in fresh
    interpreters under different ``PYTHONHASHSEED`` values and the complete run-root
    byte digest must agree exactly.
    """
    script = tmp_path / "xproc_probe.py"
    script.write_text(_XPROC_DETERMINISM_PROBE, encoding="utf-8")
    payload = json.dumps(spec())

    env_base = dict(os.environ)
    env_base["PYTHONPATH"] = os.pathsep.join(
        [entry for entry in sys.path if entry] + [str(Path(__file__).resolve().parents[3] / "src")]
    )

    digests = {}
    for seed in ("0", "1", "2", "3"):
        env = dict(env_base)
        env["PYTHONHASHSEED"] = seed
        completed = subprocess.run(
            [sys.executable, str(script), payload],
            env=env, capture_output=True, text=True, timeout=120, check=False,
        )
        assert completed.returncode == 0, (seed, completed.stderr)
        digests[seed] = completed.stdout.strip()

    assert len(set(digests.values())) == 1, digests

    # The out-of-process digest must equal the in-process run-root digest.
    verified = run_synthetic(spec(), tmp_path / "inproc")
    in_process = hashlib.sha256()
    for name in sorted(verified.artifact_bytes):
        in_process.update(name.encode("utf-8"))
        in_process.update(verified.artifact_bytes[name])
    assert digests["0"] == in_process.hexdigest()


def test_evaluation_revision_does_not_change_sealed_ranking(tmp_path):
    first = run_synthetic(spec(label_version="labels-v1", labels={"u1": 0.9, "u2": 0.9}), tmp_path / "v1")
    second = run_synthetic(spec(label_version="labels-v2", labels={"u1": 0.1, "u2": 0.1}), tmp_path / "v2")
    # The sealed ranking is byte-identical across label revisions.
    assert first.artifact_bytes["ranked_outputs.jsonl"] == second.artifact_bytes["ranked_outputs.jsonl"]
    # Only the downstream evaluation result changes.
    assert (first.report["outcome"], second.report["outcome"]) == ("PASS", "FAIL")
    assert first.report["label_version"] == "labels-v1"
    assert second.report["label_version"] == "labels-v2"
    # Both roots were independently verified by run_synthetic without rewriting rankings.
    assert first.report["metric_value"] == 0.9
    assert second.report["metric_value"] == 0.1


@pytest.mark.parametrize("mode", ["REAL", "UNKNOWN", "FUTURE", ""])
@pytest.mark.parametrize("gate0_sha", [
    "0" * 40,
    "f" * 40,
    "d3b477db97541d7cd2775e7c42381eb4875de519",
    "0150c8396ba39a2fa254edb7ff01c54ed5fb8a34",
    "9a32a0d79cb81edfe767f2a1667428b775078e50",
])
def test_real_or_unknown_mode_with_any_gate0_sha_is_rejected_before_path_access(tmp_path, mode, gate0_sha):
    destination = tmp_path / f"out-{mode or 'empty'}-{gate0_sha[:6]}"
    with pytest.raises(Gate1Error, match="MODE_OUT_OF_SCOPE"):
        run_synthetic(spec(mode=mode, gate0_sha=gate0_sha), destination)
    # Nothing was created, read, or resolved.
    assert not destination.exists()


def test_no_historical_real_eligibility_symbol_is_exposed():
    import gate1.control as control

    names = {name.lower() for name in dir(control)}
    for forbidden in ("eligibility", "real_mode", "real_eligibility", "allow_real", "gate0_sha"):
        assert not any(forbidden in name for name in names), forbidden


def test_synthetic_run_destination_is_created_only_after_the_mode_guard(tmp_path):
    destination = tmp_path / "guard-first"
    with pytest.raises(Gate1Error, match="MODE_OUT_OF_SCOPE"):
        run_synthetic(spec(mode="REAL"), destination)
    assert not destination.exists()
    run_synthetic(spec(), destination)
    assert destination.is_dir()


def test_duplicate_arm_ids_are_rejected(tmp_path):
    """T12-1: the round trip must compose the producer's closed-spec validation."""
    with pytest.raises(Gate1Error, match="INVALID_SYNTHETIC_SPEC"):
        run_synthetic(spec(arm_ids=["arm-a", "arm-a"]), tmp_path / "dup")


def test_undeclared_extra_arm_in_scores_is_rejected(tmp_path):
    values = spec()
    values["scores"] = {**values["scores"], "arm-ghost": values["scores"]["arm-a"]}
    with pytest.raises(Gate1Error, match="INVALID_SYNTHETIC_SPEC"):
        run_synthetic(values, tmp_path / "extra")


# ---------------------------------------------------------------------------
# Root-J adjudication J-R5: end-to-end round trips for the legally synthetic
# treatment axes (`config_digest`, `canonical_representation_ref`, `requested_model`).
# ---------------------------------------------------------------------------

_TREATMENT_AXES = ("config_digest", "canonical_representation_ref", "requested_model")


def _descriptor_rows(destination):
    return [
        json.loads(line)
        for line in (destination / "capability_descriptors.jsonl").read_text().splitlines()
    ]


@pytest.mark.parametrize("axis", _TREATMENT_AXES)
def test_synthetic_treatment_axis_round_trips_and_verifies(tmp_path, axis):
    destination = tmp_path / f"axis-{axis}"
    verified = run_synthetic(spec(treatment_axis=axis), destination)
    assert isinstance(verified, VerifiedRun)
    # The sealed root is independently re-verifiable, not merely self-consistent.
    assert verify_run(destination).report == verified.report

    document = json.loads((destination / "comparison.json").read_text())
    assert document["treatment"]["field"] == axis
    assert len(document["treatment"]["values"]) == len(spec()["arm_ids"])
    # Exactly one material field varies: the declared axis; every other one is pinned.
    assert set(document["pinned_controls"]) == MATERIAL_DESCRIPTOR_FIELDS - {axis}

    projections = [material_projection(validate_descriptor(row))
                   for row in _descriptor_rows(destination)]
    changed = {
        field
        for field in MATERIAL_DESCRIPTOR_FIELDS
        if len({json.dumps(projection[field], sort_keys=True) for projection in projections}) > 1
    }
    assert changed == {axis}
    assert {
        json.dumps(projection[axis]["value"], sort_keys=True) for projection in projections
    } == {
        json.dumps(value, sort_keys=True) for value in document["treatment"]["values"]
    }


def test_config_digest_treatment_axis_remains_the_default(tmp_path):
    implicit = run_synthetic(spec(), tmp_path / "implicit")
    explicit = run_synthetic(spec(treatment_axis="config_digest"), tmp_path / "explicit")
    # Omitting the new key preserves the existing default byte for byte.
    assert dict(implicit.artifact_bytes) == dict(explicit.artifact_bytes)
    document = json.loads((tmp_path / "implicit" / "comparison.json").read_text())
    assert document["treatment"]["field"] == "config_digest"


def test_sealed_ranking_is_identical_across_treatment_axes(tmp_path):
    ranked = {}
    inputs = {}
    for axis in _TREATMENT_AXES:
        verified = run_synthetic(spec(treatment_axis=axis), tmp_path / axis)
        ranked[axis] = verified.artifact_bytes["ranked_outputs.jsonl"]
        inputs[axis] = verified.artifact_bytes["ranking_inputs.jsonl"]
    # Only the treatment declaration varies; the sealed ranking is fixed across axes.
    assert len(set(ranked.values())) == 1
    # The arms' ranking inputs are fixed too, so the axis cannot have moved the ranking.
    assert len(set(inputs.values())) == 1


@pytest.mark.parametrize("axis", [
    "resolved_model", "model_status", "provider_status", "runtime_status", "validation_status"])
def test_synthetic_run_refuses_observed_state_treatment_axis(tmp_path, axis):
    destination = tmp_path / f"refused-{axis}"
    with pytest.raises(Gate1Error, match="SYNTHETIC_RESOLUTION_FORBIDDEN"):
        run_synthetic(spec(treatment_axis=axis), destination)
    assert not destination.exists()


@pytest.mark.parametrize("axis", _TREATMENT_AXES)
def test_synthetic_treatment_axis_never_asserts_observed_state(tmp_path, axis):
    destination = tmp_path / axis
    run_synthetic(spec(treatment_axis=axis), destination)
    rows = _descriptor_rows(destination)
    assert rows
    status_fields = (
        "model_status", "provider_status", "runtime_status", "api_status",
        "timing_status", "backend_status", "validation_status",
    )
    for row in rows:
        assert row["fixture_kind"] == "SYNTHETIC"
        assert "resolved_model" not in row
        assert "provider_family" not in row
        for field in status_fields:
            assert row.get(field) in (None, "NOT_OBSERVED", "REQUESTED")
