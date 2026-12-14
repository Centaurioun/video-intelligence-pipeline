import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts.vip_c03_physical_read_admission import (
    AdmissionError,
    Candidate,
    TEST_IDENTITY,
    admission_permit_matches,
    joined_retirement,
    matching_release,
    reserve_once,
    run_admission,
    sha256_file,
    write_admission_permit,
)


class FakeProcess:
    def __init__(self, env, receipt):
        self.env = env
        self.receipt = Path(receipt)
        self.returncode = None
        self.polls = 0

    def poll(self):
        self.polls += 1
        if self.polls == 1:
            return None
        request = json.loads(Path(self.env["VIP_C03_CANCEL_REQUEST_PATH"]).read_text())
        scoped = {"run_token": request["run_token"],
                  "generation_uuid": request["expected_generation_uuid"],
                  "request_uuid": request["request_uuid"]}
        events = [
            {**scoped, "event": "cancellation_received"},
            {**scoped, "event": "bridge_stop_invoked"},
            # drainTimedOut is a disposition, not the retirement verdict.
            {**scoped, "event": "bridge_stop_returned", "disposition": "drainTimedOut"},
            {**scoped, "event": "matching_generation_retirement_observed", "detail": "retired"},
        ]
        with self.receipt.open("a", encoding="utf-8") as stream:
            for event in events:
                stream.write(json.dumps(event) + "\n")
        self.returncode = 0
        return self.returncode


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.python = self.root / "python"
        self.python.touch()
        self.python.chmod(0o700)
        self.binary = self.root / "VIPDesktopTests.xctest"
        self.binary.write_bytes(b"synthetic compiled test identity")
        self.binary.chmod(0o700)
        self.candidate = Candidate(self.repo, "a" * 40, self.python, "3.13.1",
                                   self.binary, sha256_file(self.binary),
                                   ("/usr/bin/xcrun", "xctest", str(self.binary),
                                    f"-only-testing:{TEST_IDENTITY}"))
        self.permit = self.root / "permit.json"

    def tearDown(self):
        self.temp.cleanup()

    def verifier_runner(self, *, head="a" * 40, dirty=""):
        def run(command, **kwargs):
            if command[:3] == ["git", "-C", str(self.repo)]:
                if command[-2:] == ["rev-parse", "HEAD"]:
                    return subprocess.CompletedProcess(command, 0, head + "\n", "")
                if command[-1] == "--porcelain":
                    return subprocess.CompletedProcess(command, 0, dirty, "")
            if command == [str(self.python), "--version"]:
                return subprocess.CompletedProcess(command, 0, "Python 3.13.1\n", "")
            raise AssertionError(f"unexpected subprocess request: {command}")
        return run

    def write_release(self, path):
        path.write_text(json.dumps({
            "candidate_sha": self.candidate.candidate_sha,
            "test_binary_sha256": self.candidate.test_binary_sha256,
            "command": list(self.candidate.command),
            "max_invocations": 1,
            "max_generations": 1,
            "retries": 0,
        }), encoding="utf-8")

    def test_candidate_verifies_exact_repository_interpreter_binary_and_command(self):
        self.candidate.verify(self.verifier_runner(), effective_python=self.python)

    def test_candidate_rejects_mismatched_commit_or_dirty_checkout(self):
        with self.assertRaisesRegex(AdmissionError, "exact candidate"):
            self.candidate.verify(self.verifier_runner(head="other"), effective_python=self.python)
        with self.assertRaisesRegex(AdmissionError, "dirty"):
            self.candidate.verify(self.verifier_runner(dirty=" M file.py\n"), effective_python=self.python)

    def test_reservation_is_single_use_and_records_exact_command(self):
        path = self.root / "reservation.json"
        result = reserve_once(path, "run-token", self.candidate, now_ns=123)
        self.assertEqual(result["command"], list(self.candidate.command))
        self.assertEqual(result["launches_reserved"], 1)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        with self.assertRaisesRegex(AdmissionError, "already exists"):
            reserve_once(path, "another-run", self.candidate)

    def test_permit_binds_run_test_candidate_binary_reservation_deadline_and_cancel_state(self):
        reservation_path = self.root / "reservation.json"
        reservation = reserve_once(reservation_path, "run-token", self.candidate, now_ns=100)
        permit = write_admission_permit(self.permit, "run-token", self.candidate, reservation,
                                        reservation_path, self.root / "cancel.json", self.root / "gate", now_ns=100)
        durable = json.loads(reservation_path.read_text())
        self.assertEqual(self.permit.stat().st_mode & 0o777, 0o600)
        self.assertTrue(admission_permit_matches(permit, run_token="run-token", candidate=self.candidate,
                                                 test_identity=TEST_IDENTITY,
                                                 cancellation_path=self.root / "cancel.json",
                                                 launch_gate_path=self.root / "gate",
                                                 reservation_path=reservation_path, reservation=durable, now_ns=101))
        for change in (
            {"schema": "malformed"},
            {"run_token": "other-run"}, {"test_identity": "OtherTests/testOther"},
            {"candidate_sha": "b" * 40}, {"test_binary_sha256": "0" * 64},
            {"fixture_launches_reserved": 2}, {"deadline_monotonic_ns": 100},
            {"cancelled": True},
        ):
            altered = {**permit, **change}
            self.assertFalse(admission_permit_matches(
                altered, run_token="run-token", candidate=self.candidate, test_identity=TEST_IDENTITY,
                cancellation_path=self.root / "cancel.json", launch_gate_path=self.root / "gate",
                reservation_path=reservation_path, reservation=durable, now_ns=101), msg=str(change))

    def test_direct_diagnostic_invocation_requires_permit_before_fixture_start(self):
        source = (Path(__file__).resolve().parents[1]
                  / "apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeProcessQualificationTests.swift").read_text()
        start = source.index("func testPhysicalReadDiagnosticUsesRunScopedSingleGenerationCancellation() throws {")
        body = source[start:source.rindex("\n}")]
        self.assertIn('let admissionContext = try PhysicalReadDiagnosticAdmission.context(environment: environment)', source)
        self.assertLess(body.index("PhysicalReadDiagnosticAdmission.admit("),
                        body.index("bridge.start(configuration:"))
        self.assertIn("Darwin.lockf(fd, F_LOCK, 0)", source)
        controller = (Path(__file__).resolve().parents[1]
                      / "scripts/vip_c03_physical_read_admission.py").read_text()
        cancellation = controller[controller.index("def request_cancellation("):controller.index("\ndef joined_retirement(")]
        self.assertLess(cancellation.index("fcntl.lockf(gate_fd, fcntl.LOCK_EX)"),
                        cancellation.index("os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL"))

    def test_release_requires_exact_candidate_command_and_single_generation(self):
        release = self.root / "release.json"
        self.write_release(release)
        self.assertTrue(matching_release(release, self.candidate))
        value = json.loads(release.read_text())
        value["retries"] = 1
        release.write_text(json.dumps(value))
        self.assertFalse(matching_release(release, self.candidate))

    def test_no_release_proves_test_process_is_never_launched(self):
        def never_launch(command, **kwargs):
            if command and command[0] == str(self.binary):
                self.fail("compiled test launch must remain unreachable without release")
            return self.verifier_runner()(command, **kwargs)

        with self.assertRaisesRegex(AdmissionError, "launch is withheld"):
            run_admission(self.candidate, self.root / "absent-release.json",
                          self.root / "reservation.json", self.permit, self.root / "cancel.json",
                          self.root / "receipt.jsonl", runner=never_launch,
                          effective_python=self.python)
        self.assertFalse((self.root / "reservation.json").exists())

    def test_invalid_or_consumed_permit_never_launches_compiled_test(self):
        controls = (
            ("mismatched-run", {"run_token": "other-run"}, False),
            ("mismatched-test", {"test_identity": "OtherTests/testOther"}, False),
            ("mismatched-reservation", {"reservation_id": "wrong-reservation"}, False),
            ("expired", {"deadline_monotonic_ns": 0}, False),
            ("cancelled", {"cancelled": True}, False),
            ("consumed", {}, True),
        )
        for label, changes, consumed in controls:
            with self.subTest(control=label):
                paths = {key: self.root / f"{label}-{key}" for key in
                         ("release", "reservation", "permit", "cancel", "receipt")}
                self.write_release(paths["release"])
                launched = []

                def launcher(command, **kwargs):
                    launched.append(command)
                    self.fail("compiled XCTest launch must be unreachable for a rejected permit")

                def mutate(permit):
                    permit = {**permit, **changes}
                    if consumed:
                        Path(str(paths["permit"]) + ".consumed").touch(mode=0o600)
                    return permit

                with self.assertRaisesRegex(AdmissionError, "permit|consumed"):
                    run_admission(self.candidate, paths["release"], paths["reservation"],
                                  paths["permit"], paths["cancel"], paths["receipt"],
                                  runner=self.verifier_runner(), launcher=launcher,
                                  effective_python=self.python, permit_mutator=mutate)
                self.assertEqual(launched, [])

    def test_receipt_join_requires_exact_token_generation_request_and_retirement(self):
        records = [
            {"run_token": "token", "generation_uuid": "generation", "request_uuid": "request",
             "event": "cancellation_received"},
            {"run_token": "token", "generation_uuid": "generation", "request_uuid": "request",
             "event": "bridge_stop_invoked"},
            {"run_token": "token", "generation_uuid": "generation", "request_uuid": "request",
             "event": "bridge_stop_returned", "disposition": "drainTimedOut"},
            {"run_token": "token", "generation_uuid": "generation", "request_uuid": "request",
             "event": "matching_generation_retirement_observed", "detail": "retired"},
        ]
        self.assertTrue(joined_retirement(records, "token", "generation", "request"))
        self.assertFalse(joined_retirement(records[:-1], "token", "generation", "request"))
        self.assertFalse(joined_retirement(records, "token", "other-generation", "request"))

    def test_process_launcher_is_mocked_and_drain_timeout_alone_does_not_complete(self):
        release = self.root / "release.json"
        self.write_release(release)
        receipt = self.root / "receipt.jsonl"
        calls = []

        def mocked_runner(command, **kwargs):
            calls.append(command)
            if command[:3] == ["git", "-C", str(self.repo)] or command == [str(self.python), "--version"]:
                return self.verifier_runner()(command, **kwargs)
            raise AssertionError(f"unexpected verification subprocess request: {command}")

        def mocked_launcher(command, **kwargs):
            calls.append(command)
            if command == list(self.candidate.command):
                env = kwargs["env"]
                token = env["VIP_C03_RUN_TOKEN"]
                generation = "00000000-0000-4000-8000-000000000001"
                with Path(env["VIP_C03_RECEIPT_PATH"]).open("w", encoding="utf-8") as stream:
                    stream.write(json.dumps({"event": "generation_started", "run_token": token,
                                             "generation_uuid": generation}) + "\n")
                    stream.write(json.dumps({"event": "alarm_fired", "run_token": token,
                                             "generation_uuid": generation}) + "\n")
                return FakeProcess(env, env["VIP_C03_RECEIPT_PATH"])
            raise AssertionError(f"unexpected launch request: {command}")

        result = run_admission(self.candidate, release, self.root / "reservation.json", self.permit,
                               self.root / "cancel.json", receipt, runner=mocked_runner,
                               launcher=mocked_launcher,
                               effective_python=self.python,
                               monotonic=lambda: 1.0, sleep=lambda _: None)
        self.assertEqual(result, 0)
        self.assertEqual(calls.count(list(self.candidate.command)), 1)
        self.assertEqual(json.loads((self.root / "reservation.json").read_text())["launches_reserved"], 1)
        permit = json.loads(self.permit.read_text())
        self.assertEqual(permit["run_token"], json.loads((self.root / "reservation.json").read_text())["run_token"])
        self.assertEqual(permit["test_identity"], TEST_IDENTITY)
        self.assertEqual(permit["fixture_launches_reserved"], 1)


if __name__ == "__main__":
    unittest.main()
