"""Deterministic historical-time replay seam — dual-behaviour regression evidence.

Owner ruling, 2026-09-15: the frozen v1/v2 fixture bytes must not be refreshed,
and the 25 time-rot failures must not be waived as an accepted certification
deviation.  Instead the harness replays historical evidence at its original
evaluation instant through the verifier's already-supported explicit ``--now``
mechanism, supplied by a test-only seam in ``tests/gate0/conftest.py``.

This module is the evidence that the seam is both *sufficient* and *sound*:

* :func:`test_pinned_replay_restores_the_original_pass` — with the seam active the
  historical v2 pass candidate derives its original ``PASS``.
* :func:`test_wall_clock_evaluation_of_the_expired_artifact_is_stale` — with the
  seam bypassed, the **unchanged** production path evaluates the expired artifact
  against the real clock and still derives ``TARGET_SAFETY_STATE:STALE``.  The
  seam therefore does not hide the expiry, and production semantics are intact.
* :func:`test_seam_does_not_touch_non_verifier_subprocesses` — the seam is narrow:
  any subprocess that is not the Stage-B verifier CLI is passed through verbatim.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "verify-stage-b-sandbox.py"
HOSTNAME = "hostname_resolver_shaped"


def _write_case(tmp_path, v2_pass_candidate, v2_capture, target_safety_artifact):
    """Materialise a receipt whose C15 evidence is the (now expired) fixture artifact."""
    capture_path = tmp_path / "hostname-capture.json"
    capture_path.write_text(json.dumps(v2_capture()), encoding="utf-8")
    artifact_path = tmp_path / "target-safety.json"
    artifact_path.write_text(json.dumps(target_safety_artifact()), encoding="utf-8")
    receipt = v2_pass_candidate()
    receipt["network"]["probes"][HOSTNAME]["os_evidence_ref"] = str(capture_path)
    receipt["network"]["probes"][HOSTNAME]["target_safety_validation_ref"] = str(artifact_path)
    path = tmp_path / "v2-receipt.json"
    path.write_text(json.dumps(receipt), encoding="utf-8")
    return path


def _invoke(run, path, *extra):
    return run([sys.executable, str(SCRIPT), str(path), *extra],
               cwd=REPO, text=True, capture_output=True,
               env={**os.environ, "PYTHONPATH": "src"})


def test_pinned_replay_restores_the_original_pass(
        tmp_path, v2_pass_candidate, v2_capture, target_safety_artifact):
    """The seam supplies --now, so historical evidence replays as its original PASS."""
    path = _write_case(tmp_path, v2_pass_candidate, v2_capture, target_safety_artifact)
    result = _invoke(subprocess.run, path)          # patched by the autouse seam
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout)["verdict"] == "PASS"


def test_an_explicit_caller_now_is_never_overridden(
        tmp_path, v2_pass_candidate, v2_capture, target_safety_artifact):
    """A caller that chooses its own instant keeps it: the seam is additive only."""
    path = _write_case(tmp_path, v2_pass_candidate, v2_capture, target_safety_artifact)
    result = _invoke(subprocess.run, path, "--now", "2026-09-13T18:00:00+00:00")
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout)["verdict"] == "PASS"


def test_wall_clock_evaluation_of_the_expired_artifact_is_stale(
        tmp_path, wall_clock_subprocess_run,
        v2_pass_candidate, v2_capture, target_safety_artifact):
    """Bypassing the seam proves the production path still derives STALE today.

    This is the anti-masking guard: it fails if anyone ever "fixes" the rot by
    neutering the validity check instead of pinning the evaluation instant.
    """
    path = _write_case(tmp_path, v2_pass_candidate, v2_capture, target_safety_artifact)
    result = _invoke(wall_clock_subprocess_run, path)   # real wall clock, no --now
    payload = json.loads(result.stdout)
    assert result.returncode == 20, result.stdout + result.stderr
    assert payload["verdict"] == "NEEDS_WORK"
    assert payload["failing_predicate"] == "C15"
    assert payload["predicates"]["C15"]["detail"] == "TARGET_SAFETY_STATE:STALE"


def test_seam_does_not_touch_non_verifier_subprocesses():
    """Narrowness: a subprocess that is not the Stage-B verifier CLI is untouched."""
    result = subprocess.run([sys.executable, "-c", "print('UNTOUCHED')"],
                            cwd=REPO, text=True, capture_output=True)
    assert result.returncode == 0
    assert result.stdout.strip() == "UNTOUCHED"
