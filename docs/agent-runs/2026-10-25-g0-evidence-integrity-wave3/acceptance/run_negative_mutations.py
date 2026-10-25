#!/usr/bin/env python3
"""Lead acceptance negative-mutation harness for Gate-0 wave-3 (F2/F3/F4).

Mutates the complete 13-artifact synthetic candidate at
``tests/gate0/fixtures/semantic-closure`` in a throwaway temp copy and asserts:

F2: unknown ranked/judgment ``window_id`` is rejected; a candidate whose
    sampling evidence no longer represents a referenced window is rejected;
    valid FAILED/OMITTED sampling evidence is still accepted (a valid window
    need not contain a successfully decoded sample).
F3: a declared arm kind with no ranked rows is rejected (both directions);
    pre-ranking artifacts (empty ranked_candidates) stay exempt.
F4: stand-alone ``--manifest-closure`` validates and fails closed without
    ``--candidate-root``; tampered closure references fail nonzero.

The fixture itself must validate clean first (positive control).
Exit 0 only if every case matches its expected disposition.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[4]
FIXTURE = ROOT / "tests/gate0/fixtures/semantic-closure"
VERIFIER = ROOT / "scripts/verify-gate0.py"

sys.path.insert(0, str(ROOT / "src"))
from gate0.contracts.validator import ContractError, validate_artifact_set  # noqa: E402

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("verify_gate0", VERIFIER)
assert _spec is not None and _spec.loader is not None
_verifier_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_verifier_module)
load_candidate_root = _verifier_module.load_candidate_root
validate_manifest_closure = _verifier_module.validate_manifest_closure

RESULTS: list[dict[str, object]] = []


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")


def mutate(name: str, expected_ok: bool, needle: str | None, fn) -> None:
    def duplicate_artifact_id(candidate: Path) -> None:
        path = candidate / "run_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["artifact_envelopes"][1]["artifact_id"] = manifest["artifact_envelopes"][0]["artifact_id"]
        path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def malformed_payload_digest(candidate: Path) -> None:
        path = candidate / "run_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["artifact_envelopes"][0]["payload_digest"] = "NOTHEX"
        path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    work = Path(tempfile.mkdtemp(prefix="g0-wave3-mut-"))
    candidate = work / "candidate"
    shutil.copytree(FIXTURE, candidate)
    fn(candidate)
    outcome = "ACCEPTED"
    message = ""
    try:
        validate_artifact_set(load_candidate_root(candidate))
    except ContractError as exc:  # structured rejection
        outcome = "REJECTED"
        message = str(exc)
    except Exception as exc:  # unexpected failure mode is itself a finding
        outcome = "ERROR"
        message = f"{type(exc).__name__}: {exc}"
    ok = (outcome == "ACCEPTED") if expected_ok else (outcome == "REJECTED")
    if ok and needle is not None:
        ok = needle in message
    RESULTS.append({"case": name, "expected": "ACCEPT" if expected_ok else f"REJECT[{needle}]", "outcome": outcome, "detail": message[:300], "ok": ok})
    shutil.rmtree(work, ignore_errors=True)


def row_payload(row: dict) -> dict:
    payload = row.get("payload")
    return payload if isinstance(payload, dict) else row


def set_window_id(filename: str, window_id: str, arm: str | None = None):
    def apply(candidate: Path) -> None:
        path = candidate / filename
        rows = load_jsonl(path)
        for row in rows:
            payload = row_payload(row)
            if arm is not None and payload.get("arm_id") != arm:
                continue
            payload["window_id"] = window_id
            break
        else:  # pragma: no cover - fixture drift guard
            raise AssertionError(f"no row to mutate in {filename} (arm={arm})")
        write_jsonl(path, rows)

    return apply


def set_sampling_state(state: tuple[str, str]):
    def apply(candidate: Path) -> None:
        path = candidate / "window_sample_manifest.jsonl"
        rows = load_jsonl(path)
        touched = 0
        for row in rows:
            payload = row_payload(row)
            if payload.get("window_id") != "window_1" or "target_id" not in payload:
                continue
            payload["coverage_status"], payload["pts_status"] = state
            touched += 1
        assert touched, "no window_1 sample_target rows"
        write_jsonl(path, rows)

    return apply


def drop_ranked_arm(arm: str):
    def apply(candidate: Path) -> None:
        path = candidate / "ranked_candidates.jsonl"
        rows = [row for row in load_jsonl(path) if row_payload(row).get("arm_id") != arm]
        assert rows and len(rows) < len(load_jsonl(path)), "no rows dropped"
        write_jsonl(path, rows)

    return apply


def empty_ranked():
    def apply(candidate: Path) -> None:
        write_jsonl(candidate / "ranked_candidates.jsonl", [])

    return apply


def run_verifier(*flags: str, candidate: Path | None = None) -> subprocess.CompletedProcess[str]:
    cmd = [sys.executable, str(VERIFIER), *flags]
    if candidate is not None:
        cmd += ["--candidate-root", str(candidate)]
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False, env={"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin:/usr/sbin:/sbin"})


def verifier_case(name: str, expected_rc_zero: bool, needle: str | None, *flags: str, candidate: Path | None = None) -> None:
    proc = run_verifier(*flags, candidate=candidate)
    output = (proc.stdout + proc.stderr).strip()
    ok = (proc.returncode == 0) if expected_rc_zero else (proc.returncode != 0)
    if ok and needle is not None:
        ok = needle in output
    RESULTS.append({"case": name, "expected": "rc0" if expected_rc_zero else f"nonzero[{needle}]", "outcome": f"rc{proc.returncode}", "detail": output[-400:], "ok": ok})


def main() -> int:
    # Positive control: the unmutated fixture is semantically closed.
    try:
        validate_artifact_set(load_candidate_root(FIXTURE))
        RESULTS.append({"case": "positive_control_fixture", "expected": "ACCEPT", "outcome": "ACCEPTED", "detail": "", "ok": True})
    except Exception as exc:  # pragma: no cover
        RESULTS.append({"case": "positive_control_fixture", "expected": "ACCEPT", "outcome": "REJECTED", "detail": str(exc), "ok": False})

    # --- F2 -------------------------------------------------------------
    mutate("F2_ranked_unknown_window_id", False, "window_id", set_window_id("ranked_candidates.jsonl", "window_nonexistent_999"))
    mutate("F2_judgment_unknown_window_id", False, "window_id", set_window_id("window_judgments.jsonl", "window_nonexistent_999"))
    mutate("F2_missing_sampling_evidence_for_referenced_window", False, "window_id", lambda c: write_jsonl(c / "window_sample_manifest.jsonl", [r for r in load_jsonl(c / "window_sample_manifest.jsonl") if row_payload(r).get("window_id") != "window_1"]))
    mutate("F2_valid_failed_sampling_state_accepted", True, None, set_sampling_state(("FAILED", "MISSING")))
    mutate("F2_valid_omitted_sampling_state_accepted", True, None, set_sampling_state(("OMITTED", "NO_COVERAGE")))

    # --- F3 -------------------------------------------------------------
    mutate("F3_embedding_arm_rows_absent", False, "offline-development-arm", drop_ranked_arm("offline-development-arm"))
    mutate("F3_metadata_arm_rows_absent", False, "metadata-floor", drop_ranked_arm("metadata-floor"))
    mutate("F3_preranking_no_ranked_rows_exempt", True, None, empty_ranked())

    def zero_vector_status_row(candidate: Path) -> None:
        path = candidate / "ranked_candidates.jsonl"
        rows = load_jsonl(path)
        for row in rows:
            payload = row_payload(row)
            if payload.get("arm_id") == "offline-development-arm":
                payload["score_status"] = "ZERO_VECTOR"
                payload.pop("score", None)
                payload.pop("rank", None)
                break
        write_jsonl(path, rows)

    mutate("F3_zero_vector_status_row_counts_and_accepted", True, None, zero_vector_status_row)

    # --- F4 -------------------------------------------------------------
    verifier_case("F4_standalone_manifest_closure_on_fixture", True, "manifest_closure=PASS", "--manifest-closure", candidate=FIXTURE)
    verifier_case("F4_manifest_closure_requires_candidate_root", False, "candidate-root", "--manifest-closure")
    verifier_case("F4_foreign_keys_still_semantic", True, "foreign_keys=PASS", "--foreign-keys", candidate=FIXTURE)

    def broken_closure(candidate: Path) -> None:
        path = candidate / "run_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["artifact_envelopes"][0]["producer_attempt_id"] = "attempt_does_not_exist"
        path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def duplicate_artifact_id(candidate: Path) -> None:
        path = candidate / "run_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["artifact_envelopes"][1]["artifact_id"] = manifest["artifact_envelopes"][0]["artifact_id"]
        path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def malformed_payload_digest(candidate: Path) -> None:
        path = candidate / "run_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["artifact_envelopes"][0]["payload_digest"] = "NOTHEX"
        path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    work = Path(tempfile.mkdtemp(prefix="g0-wave3-mut-"))
    candidate = work / "candidate"
    shutil.copytree(FIXTURE, candidate)
    broken_closure(candidate)
    verifier_case("F4_manifest_closure_unknown_producer_attempt", False, "producer attempt", "--manifest-closure", candidate=candidate)
    work2 = Path(tempfile.mkdtemp(prefix="g0-wave3-mut-"))
    cand2 = work2 / "candidate"
    shutil.copytree(FIXTURE, cand2)
    duplicate_artifact_id(cand2)
    verifier_case("F4_manifest_closure_duplicate_artifact_id", False, "duplicate", "--manifest-closure", candidate=cand2)
    work3 = Path(tempfile.mkdtemp(prefix="g0-wave3-mut-"))
    cand3 = work3 / "candidate"
    shutil.copytree(FIXTURE, cand3)
    malformed_payload_digest(cand3)
    verifier_case("F4_manifest_closure_malformed_payload_digest", False, "payload digest", "--manifest-closure", candidate=cand3)
    shutil.rmtree(work2, ignore_errors=True)
    shutil.rmtree(work3, ignore_errors=True)

    try:
        validate_manifest_closure(load_candidate_root(candidate))
        closure = "ACCEPTED"
    except ValueError as exc:
        closure = f"REJECTED: {exc}"
    RESULTS.append({"case": "F4_manifest_closure_unknown_producer_attempt_inproc", "expected": "REJECT", "outcome": closure[:60], "detail": closure[:300], "ok": closure.startswith("REJECTED")})
    shutil.rmtree(work, ignore_errors=True)

    failures = [row for row in RESULTS if not row["ok"]]
    print(json.dumps({"results": RESULTS, "failures": failures, "ok": not failures}, indent=2, sort_keys=True))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
