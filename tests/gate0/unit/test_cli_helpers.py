"""Unit characterization tests for gate0.cli exit-code precedence, repeat, and atomic writes."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from gate0 import cli, execution
from gate0.repeat import frozen_input_digest


def _reported_run(tmp_path: Path, run_id: str = "run-1", **overrides) -> tuple[Path, dict]:
    run = tmp_path / run_id
    run.mkdir(parents=True, exist_ok=True)
    manifest = {
        "run_id": run_id,
        "status": "REPORTED",
        "source_revision_ids": ["rev-1"],
        "sample_manifest_digest": "b" * 64,
        "representation_digests": ["c" * 64],
        "ranking_digest": "d" * 64,
        "metrics_digest": "e" * 64,
        "config_digest": "f" * 64,
        "ranked_candidates": [{"candidate_id": "cand-1", "score": 1.0}],
        "runtime": {"python_version": "3.11.9", "timing_ms": 1},
    }
    manifest["frozen_input"] = {
        key: manifest[key]
        for key in (
            "source_revision_ids",
            "sample_manifest_digest",
            "representation_digests",
            "ranking_digest",
            "metrics_digest",
            "config_digest",
        )
    }
    manifest["frozen_input_digests"] = {
        mode: frozen_input_digest(mode, manifest)
        for mode in ("frozen-index", "full-pipeline")
    }
    manifest["frozen_input_digest"] = manifest["frozen_input_digests"]["frozen-index"]
    manifest.update(overrides)
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return run, manifest


def _stage_argv(stage: str, tmp_path: Path, run_id: str = "run-1", extra: list[str] | None = None) -> list[str]:
    argv = [
        stage,
        "--run", str(tmp_path / run_id),
        "--config", "config/gate0/default.json",
        "--input-root", str(tmp_path),
        "--output-root", str(tmp_path),
        "--run-id", run_id,
    ]
    if extra:
        argv.extend(extra)
    return argv


def _repeat_argv(tmp_path: Path, digest: str, *, mode: str = "frozen-index", run_id: str = "run-1") -> list[str]:
    return [
        "repeat",
        "--run", str(tmp_path / run_id),
        "--config", "config/gate0/default.json",
        "--input-root", str(tmp_path),
        "--output-root", str(tmp_path),
        "--run-id", run_id,
        "--mode", mode,
        "--predecessor-run-id", run_id,
        "--frozen-input-digest", digest,
    ]


# ---------------------------------------------------------------------------
# Exit-code precedence (0, 20, 30, 40)
# ---------------------------------------------------------------------------

def test_main_returns_40_for_empty_or_unknown_command():
    assert cli.main([]) == 40
    assert cli.main(["not-a-stage"]) == 40


@pytest.mark.parametrize("forbidden", ["--stage", "--repeat", "--mode"])
def test_evaluate_forbidden_flags_return_40_before_review_input_30(tmp_path, forbidden):
    # Even with --review-input missing, forbidden flags must take precedence (40 over 30).
    argv = _stage_argv("evaluate", tmp_path, extra=[forbidden, "ignored"])
    assert cli.main(argv) == 40


def test_evaluate_missing_repeated_or_extra_review_input_returns_30(tmp_path):
    assert cli.main(_stage_argv("evaluate", tmp_path)) == 30
    assert cli.main(
        _stage_argv("evaluate", tmp_path, extra=["--review-input", "a.json", "--review-input", "b.json"])
    ) == 30
    assert cli.main(
        _stage_argv("evaluate", tmp_path, extra=["--review-input", "a.json", "--unexpected", "1"])
    ) == 30


def test_non_evaluate_stage_invalid_flags_return_40(tmp_path):
    assert cli.main(["prepare", "--run", str(tmp_path / "run-1")]) == 40
    assert cli.main(_stage_argv("prepare", tmp_path, extra=["--unknown", "1"])) == 40


def test_stage_mismatched_run_path_returns_20(tmp_path):
    argv = [
        "prepare",
        "--run", str(tmp_path / "wrong-run-dir"),
        "--config", "config/gate0/default.json",
        "--input-root", str(tmp_path),
        "--output-root", str(tmp_path),
        "--run-id", "run-1",
    ]
    assert cli.main(argv) == 20


def test_repeat_duplicate_or_invalid_flags_return_40(tmp_path):
    run, manifest = _reported_run(tmp_path)
    digest = manifest["frozen_input_digest"]
    # Duplicate flag
    argv = _repeat_argv(tmp_path, digest) + ["--mode", "frozen-index"]
    assert cli.main(argv) == 40
    # Invalid mode choice
    assert cli.main(_repeat_argv(tmp_path, digest, mode="bogus-mode")) == 40
    # Missing required flag
    assert cli.main(["repeat", "--run", str(run)]) == 40


def test_repeat_non_hex_digest_and_predecessor_mismatch_return_20(tmp_path):
    _reported_run(tmp_path)
    assert cli.main(_repeat_argv(tmp_path, "Z" * 64)) == 20
    argv = _repeat_argv(tmp_path, "a" * 64)
    idx = argv.index("--predecessor-run-id") + 1
    argv[idx] = "other-run"
    assert cli.main(argv) == 20


# ---------------------------------------------------------------------------
# Idempotent repeat matches
# ---------------------------------------------------------------------------

def test_repeat_idempotent_match_returns_0_without_rewriting_manifest(tmp_path, capsys):
    run, manifest = _reported_run(tmp_path)
    digest = manifest["frozen_input_digest"]
    argv = _repeat_argv(tmp_path, digest)

    # First replay records comparison, attempt, and transitions.
    assert cli.main(argv) == 0
    first_out = json.loads(capsys.readouterr().out)
    assert first_out == {
        "command": "repeat",
        "evidence_state": "MEASURED",
        "mode": "frozen-index",
        "run_id": "run-1",
        "status": "EQUAL",
    }
    manifest_after_first = (run / "run_manifest.json").read_bytes()

    # Second replay hits the existing comparison idempotently and does not rewrite.
    assert cli.main(argv) == 0
    second_out = json.loads(capsys.readouterr().out)
    assert second_out == first_out
    assert (run / "run_manifest.json").read_bytes() == manifest_after_first
    parsed = json.loads(manifest_after_first.decode("utf-8"))
    assert len(parsed["repeat_comparisons"]) == 1
    assert len(parsed["attempts"]) == 1
    assert len(parsed["stage_transitions"]) == 2


# ---------------------------------------------------------------------------
# Atomic write cleanup on OSError
# ---------------------------------------------------------------------------

def test_repeat_atomic_write_unlinks_temp_file_on_oserror(tmp_path, monkeypatch):
    run, manifest = _reported_run(tmp_path)
    manifest_path = run / "run_manifest.json"
    original_bytes = manifest_path.read_bytes()
    digest = manifest["frozen_input_digest"]

    seen_temp_paths: list[Path] = []

    def _failing_replace(src, dst):
        seen_temp_paths.append(Path(src))
        raise OSError("simulated replace failure")

    monkeypatch.setattr(os, "replace", _failing_replace)

    assert cli.main(_repeat_argv(tmp_path, digest)) == 40
    assert len(seen_temp_paths) == 1
    assert not seen_temp_paths[0].exists()
    assert list(run.glob(".repeat-*.tmp")) == []
    assert manifest_path.read_bytes() == original_bytes


# ---------------------------------------------------------------------------
# FileNotFoundError fallthrough during execute_stage
# ---------------------------------------------------------------------------

def test_stage_execute_stage_file_not_found_falls_through_to_not_observed(tmp_path, monkeypatch, capsys):
    run = tmp_path / "run-1"
    run.mkdir()
    monkeypatch.setattr(execution, "has_authorized_local_input", lambda _root: False)
    monkeypatch.setattr(execution, "has_synthetic_input", lambda _root: True)
    monkeypatch.setattr(execution, "has_media_input", lambda _root: False)

    def _missing(*_args, **_kwargs):
        raise FileNotFoundError("missing fixture")

    monkeypatch.setattr(execution, "execute_stage", _missing)

    code = cli.main(_stage_argv("prepare", tmp_path))
    assert code == 20
    assert json.loads(capsys.readouterr().out) == {
        "command": "prepare",
        "evidence_state": "NOT_OBSERVED",
        "status": "NOT_OBSERVED",
    }
