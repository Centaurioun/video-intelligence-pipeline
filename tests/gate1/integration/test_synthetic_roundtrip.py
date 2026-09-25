import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from gate1.control import run_synthetic
from gate1.errors import Gate1Error
from gate1.verify import VerifiedRun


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
