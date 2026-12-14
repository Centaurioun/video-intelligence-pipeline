import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import vip_c03_physical_read_admission as admission


def identity(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "checkout", "-qb", "candidate"], check=True)
    (root / "tracked").write_text("fixture\n")
    subprocess.run(["git", "-C", str(root), "add", "tracked"], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "candidate"], check=True)
    lock = tmp_path / "toolchain.lock"
    lock.write_text("pinned inert toolchain identity\n")
    return {
        "candidate_sha": subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip(),
        "candidate_tree": subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD^{tree}"], text=True).strip(),
        "branch": "candidate", "worktree": str(root), "toolchain_lock": str(lock),
        "toolchain_sha256": hashlib.sha256(lock.read_bytes()).hexdigest(),
    }


def test_reservation_is_durable_before_inert_invocation(tmp_path):
    spec = identity(tmp_path)
    receipt = tmp_path / "receipt.json"
    marker = tmp_path / "invoked"
    seen = []

    def runner(command, **kwargs):
        seen.append(json.loads(receipt.read_text()))
        return subprocess.Popen(command, **kwargs)

    code = admission.run_admitted(spec, receipt, 2,
        [sys.executable, "-c", f"from pathlib import Path; Path({str(marker)!r}).touch()"], runner=runner)
    assert code == 0
    assert marker.exists()
    assert [x["state"] for x in seen[0]["reserved_launches"]] == ["RESERVED_BEFORE_INVOKE"] * 2
    assert seen[0]["retries"] == 0
    assert seen[0]["max_concurrent_children"] == 1


def test_receipt_failure_never_invokes_inert_command(tmp_path):
    spec = identity(tmp_path)
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("x")
    marker = tmp_path / "must-not-exist"
    called = []
    with pytest.raises(OSError):
        admission.run_admitted(spec, blocker / "receipt.json", 1,
            [sys.executable, "-c", f"from pathlib import Path; Path({str(marker)!r}).touch()"],
            runner=lambda *a, **k: called.append(True))
    assert not called
    assert not marker.exists()


@pytest.mark.parametrize("launches", [-1, 3, True])
def test_over_budget_refused_before_invocation(tmp_path, launches):
    spec = identity(tmp_path)
    called = []
    with pytest.raises(admission.AdmissionError):
        admission.run_admitted(spec, tmp_path / "receipt.json", launches, ["inert"],
                               runner=lambda *a, **k: called.append(True))
    assert not called


def test_exactly_one_invocation_and_duplicate_receipt_refuses_second(tmp_path):
    spec = identity(tmp_path)
    receipt = tmp_path / "receipt.json"
    calls = []
    def runner(command, **kwargs):
        calls.append(command)
        return subprocess.Popen(command, **kwargs)
    command = [sys.executable, "-c", "pass"]
    admission.run_admitted(spec, receipt, 0, command, runner=runner)
    with pytest.raises(admission.AdmissionError):
        admission.run_admitted(spec, receipt, 0, command, runner=runner)
    assert len(calls) == 1


def test_identity_mismatch_and_bad_command_refuse_before_invocation(tmp_path):
    good = identity(tmp_path)
    spec = dict(good)
    spec["candidate_sha"] = "0" * 40
    called = []
    with pytest.raises(admission.AdmissionError):
        admission.run_admitted(spec, tmp_path / "r1", 0, ["inert"], runner=lambda *a, **k: called.append(True))
    with pytest.raises(admission.AdmissionError):
        admission.run_admitted(good, tmp_path / "r2", 0, [], runner=lambda *a, **k: called.append(True))
    assert not called


def test_dirty_worktree_and_toolchain_digest_refuse(tmp_path):
    good = identity(tmp_path)
    root = Path(good["worktree"])
    (root / "untracked").write_text("dirty")
    calls = []
    with pytest.raises(admission.AdmissionError, match="dirty"):
        admission.run_admitted(good, tmp_path / "dirty-receipt", 0, ["inert"], runner=lambda *a, **k: calls.append(1))
    (root / "untracked").unlink()
    good["toolchain_sha256"] = "0" * 64
    with pytest.raises(admission.AdmissionError, match="digest"):
        admission.run_admitted(good, tmp_path / "bad-toolchain-receipt", 0, ["inert"], runner=lambda *a, **k: calls.append(1))
    assert not calls


def test_body_deadline_uses_only_bounded_waits_and_does_not_retry(tmp_path):
    spec = identity(tmp_path)
    ticks = [0.0]
    waits = []
    class NeverEndingChild:
        def wait(self, timeout):
            waits.append(timeout)
            ticks[0] += timeout
            raise subprocess.TimeoutExpired("inert-surrogate", timeout)
    calls = []
    def runner(command, **kwargs):
        calls.append(command)
        return NeverEndingChild()
    with pytest.raises(admission.AdmissionError, match="body deadline"):
        admission.run_admitted(spec, tmp_path / "deadline-receipt", 0, ["inert"], runner=runner, clock=lambda: ticks[0])
    assert calls and len(calls) == 1
    assert waits and all(0 < wait <= admission.MAX_WAIT_S for wait in waits)
    assert ticks[0] == admission.DIAGNOSTIC_BODY_DEADLINE_S


def test_expired_reservation_never_starts_command(tmp_path):
    spec = identity(tmp_path)
    ticks = iter([0.0, float(admission.DIAGNOSTIC_BODY_DEADLINE_S)])
    calls = []
    with pytest.raises(admission.AdmissionError, match="expired before invocation"):
        admission.run_admitted(spec, tmp_path / "expired-receipt", 1, ["inert"],
                               runner=lambda *a, **k: calls.append(True), clock=lambda: next(ticks))
    assert not calls


def test_deadlines_wait_bound_and_exact_generation_cleanup_refusal():
    assert admission.FIXTURE_LIFETIME_S == 18
    assert admission.GENERATION_DEADLINE_S == 30
    assert admission.DIAGNOSTIC_BODY_DEADLINE_S == 60
    assert admission.INVOCATION_DEADLINE_S == 90
    assert admission.MAX_WAIT_S <= 5
    assert admission.cleanup_is_safe(expected_generation="g1", observed_generation="g1", retired=True)
    assert not admission.cleanup_is_safe(expected_generation="g1", observed_generation=None, retired=True)
    assert not admission.cleanup_is_safe(expected_generation="g1", observed_generation="unknown", retired=True)
    assert not admission.cleanup_is_safe(expected_generation="g1", observed_generation="g1", retired=False)
