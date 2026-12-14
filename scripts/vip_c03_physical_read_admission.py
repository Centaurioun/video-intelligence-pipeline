#!/usr/bin/env python3
"""Single generation, receipt joined admission controller for VIP C03.

Execution is fail closed: a matching release document is required in addition
to locally verified candidate, interpreter, test binary, and exact command.
The controller requests cooperative cancellation through the run scoped file;
it never signals or cleans up the physical child itself.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass
from typing import Callable, Sequence


FIXTURE_ALARM_SECONDS = 18
GENERATION_SECONDS = 30
DIAGNOSTIC_BODY_SECONDS = 60
INVOCATION_SECONDS = 90
POLL_SECONDS = 0.1
TEST_IDENTITY = "BridgeProcessQualificationTests/testPhysicalReadDiagnosticUsesRunScopedSingleGenerationCancellation"
PERMIT_SCHEMA = "vip-c03-diagnostic-admission-permit-v1"


class AdmissionError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AdmissionError(f"cannot read JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise AdmissionError(f"expected JSON object: {path}")
    return value


def read_jsonl(path: Path) -> list[dict]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    except OSError as exc:
        raise AdmissionError(f"cannot read receipt {path}: {exc}") from exc
    records = []
    for number, line in enumerate(lines, 1):
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise AdmissionError(f"invalid receipt line {number}") from exc
        if not isinstance(record, dict):
            raise AdmissionError(f"receipt line {number} is not an object")
        records.append(record)
    return records


@dataclass(frozen=True)
class Candidate:
    repository: Path
    candidate_sha: str
    python: Path
    python_version: str
    test_binary: Path
    test_binary_sha256: str
    command: tuple[str, ...]

    @classmethod
    def from_manifest(cls, path: Path) -> "Candidate":
        data = read_json(path)
        required = ("repository", "candidate_sha", "python", "python_version",
                    "test_binary", "test_binary_sha256", "command")
        if any(key not in data for key in required):
            raise AdmissionError("candidate manifest is incomplete")
        command = data["command"]
        if not isinstance(command, list) or not command or not all(isinstance(x, str) and x for x in command):
            raise AdmissionError("exact test command must be a nonempty string array")
        return cls(Path(data["repository"]).resolve(), str(data["candidate_sha"]),
                   Path(data["python"]).resolve(), str(data["python_version"]),
                   Path(data["test_binary"]).resolve(), str(data["test_binary_sha256"]), tuple(command))

    def verify(self, runner: Callable = subprocess.run,
               effective_python: Path | None = None) -> None:
        def git(*args: str) -> str:
            result = runner(["git", "-C", str(self.repository), *args], check=True,
                            capture_output=True, text=True)
            return result.stdout.strip()

        if git("rev-parse", "HEAD") != self.candidate_sha:
            raise AdmissionError("repository HEAD does not match the exact candidate")
        if git("status", "--porcelain"):
            raise AdmissionError("candidate worktree is dirty")
        if not self.python.is_file() or not os.access(self.python, os.X_OK):
            raise AdmissionError("effective Python executable is missing or not executable")
        if (effective_python or Path(sys.executable)).resolve() != self.python.resolve():
            raise AdmissionError("controller is not running under the verified effective Python")
        version = runner([str(self.python), "--version"], check=True, capture_output=True, text=True)
        observed_version = (version.stdout or version.stderr).strip().removeprefix("Python ")
        if observed_version != self.python_version:
            raise AdmissionError("effective Python version mismatch")
        if not self.test_binary.is_file() or not os.access(self.test_binary, os.X_OK):
            raise AdmissionError("compiled XCTest executable is missing or not executable")
        if sha256_file(self.test_binary) != self.test_binary_sha256:
            raise AdmissionError("compiled XCTest executable digest mismatch")
        if str(self.test_binary) not in self.command:
            raise AdmissionError("exact command does not name the verified compiled XCTest executable")
        if f"-only-testing:{TEST_IDENTITY}" not in self.command:
            raise AdmissionError("exact command does not select the authorized diagnostic test")


def reserve_once(path: Path, run_token: str, candidate: Candidate, now_ns: int | None = None) -> dict:
    if path.exists():
        raise AdmissionError("launch reservation already exists; no second launch is permitted")
    path.parent.mkdir(parents=True, exist_ok=True)
    reservation = {
        "schema": "vip-c03-launch-reservation-v1", "run_token": run_token,
        "reservation_id": str(uuid.uuid4()),
        "candidate_sha": candidate.candidate_sha,
        "test_binary_sha256": candidate.test_binary_sha256,
        "command": list(candidate.command), "launches_reserved": 1,
        "launches_started": 0,
        "created_monotonic_ns": time.monotonic_ns() if now_ns is None else now_ns,
    }
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(reservation, stream, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    return reservation


def write_admission_permit(path: Path, run_token: str, candidate: Candidate,
                           reservation: dict, reservation_path: Path,
                           cancellation_path: Path, launch_gate_path: Path,
                           now_ns: int | None = None) -> dict:
    issued = time.monotonic_ns() if now_ns is None else now_ns
    permit = {
        "schema": PERMIT_SCHEMA,
        "run_token": run_token,
        "test_identity": TEST_IDENTITY,
        "candidate_sha": candidate.candidate_sha,
        "test_binary_sha256": candidate.test_binary_sha256,
        "reservation_id": reservation["reservation_id"],
        "reservation_path": str(reservation_path.resolve()),
        "fixture_launches_reserved": 1,
        "issued_monotonic_ns": issued,
        "deadline_monotonic_ns": issued + INVOCATION_SECONDS * 1_000_000_000,
        "cancelled": False,
        "cancellation_request_path": str(cancellation_path.resolve()),
        "launch_gate_path": str(launch_gate_path.resolve()),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(permit, stream, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    return permit


def admission_permit_matches(permit: dict, *, run_token: str, candidate: Candidate,
                             test_identity: str, cancellation_path: Path,
                             launch_gate_path: Path, reservation_path: Path, reservation: dict,
                             now_ns: int | None = None) -> bool:
    now = time.monotonic_ns() if now_ns is None else now_ns
    return (permit.get("schema") == PERMIT_SCHEMA
            and permit.get("run_token") == run_token
            and permit.get("test_identity") == test_identity == TEST_IDENTITY
            and permit.get("candidate_sha") == candidate.candidate_sha
            and permit.get("test_binary_sha256") == candidate.test_binary_sha256
            and permit.get("reservation_id") == reservation.get("reservation_id")
            and reservation.get("run_token") == run_token
            and reservation.get("candidate_sha") == candidate.candidate_sha
            and reservation.get("test_binary_sha256") == candidate.test_binary_sha256
            and reservation.get("launches_reserved") == 1
            and reservation.get("launches_started") == 0
            and isinstance(reservation.get("command"), list)
            and f"-only-testing:{test_identity}" in reservation["command"]
            and permit.get("reservation_path") == str(reservation_path.resolve())
            and permit.get("fixture_launches_reserved") == 1
            and isinstance(permit.get("issued_monotonic_ns"), int)
            and isinstance(permit.get("deadline_monotonic_ns"), int)
            and permit["issued_monotonic_ns"] <= now < permit["deadline_monotonic_ns"]
            and permit.get("cancelled") is False
            and permit.get("cancellation_request_path") == str(cancellation_path.resolve())
            and permit.get("launch_gate_path") == str(launch_gate_path.resolve()))


def matching_release(path: Path, candidate: Candidate) -> bool:
    if not path.is_file():
        return False
    release = read_json(path)
    return (release.get("candidate_sha") == candidate.candidate_sha
            and release.get("test_binary_sha256") == candidate.test_binary_sha256
            and release.get("command") == list(candidate.command)
            and release.get("max_invocations") == 1
            and release.get("max_generations") == 1
            and release.get("retries") == 0)


def request_cancellation(path: Path, run_token: str, generation: str | None,
                         launch_gate_path: Path) -> dict:
    gate_fd = os.open(launch_gate_path, os.O_RDWR)
    try:
        fcntl.lockf(gate_fd, fcntl.LOCK_EX)
        if path.exists():
            raise AdmissionError("cancellation request already exists")
        request = {"run_token": run_token,
                   "expected_generation_uuid": generation,
                   "request_uuid": str(uuid.uuid4())}
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(request, stream, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        return request
    finally:
        fcntl.lockf(gate_fd, fcntl.LOCK_UN)
        os.close(gate_fd)


def joined_retirement(records: Sequence[dict], token: str, generation: str, request: str) -> bool:
    scoped = [r for r in records if r.get("run_token") == token
              and r.get("generation_uuid") == generation
              and r.get("request_uuid") == request]
    received = any(r.get("event") == "cancellation_received" for r in scoped)
    invoked = any(r.get("event") == "bridge_stop_invoked" for r in scoped)
    returned = any(r.get("event") == "bridge_stop_returned"
                   and isinstance(r.get("disposition"), str) for r in scoped)
    retired = any(r.get("event") == "matching_generation_retirement_observed"
                  and r.get("detail") == "retired" for r in scoped)
    return received and invoked and returned and retired


def run_admission(candidate: Candidate, release_path: Path, reservation_path: Path,
                  permit_path: Path, request_path: Path, receipt_path: Path, *, runner=subprocess.run,
                  launcher=subprocess.Popen,
                  effective_python: Path | None = None,
                  monotonic: Callable[[], float] = time.monotonic,
                  sleep: Callable[[float], None] = time.sleep,
                  permit_mutator: Callable[[dict], dict] | None = None) -> int:
    candidate.verify(runner=runner, effective_python=effective_python)
    if not matching_release(release_path, candidate):
        raise AdmissionError("no exact-candidate admission release; process launch is withheld")
    token_value = os.environ.get("VIP_C03_RUN_TOKEN")
    try:
        token = str(uuid.UUID(token_value)) if token_value else str(uuid.uuid4())
    except ValueError as exc:
        raise AdmissionError("configured run token is not a UUID") from exc
    reservation = reserve_once(reservation_path, token, candidate)
    launch_gate_path = Path(str(permit_path) + ".launch-gate")
    gate_fd = os.open(launch_gate_path, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
    os.close(gate_fd)
    permit = write_admission_permit(permit_path, token, candidate, reservation, reservation_path,
                                   request_path, launch_gate_path)
    if permit_mutator is not None:
        permit = permit_mutator(permit)
        permit_path.write_text(json.dumps(permit, sort_keys=True) + "\n", encoding="utf-8")
    if Path(str(permit_path) + ".consumed").exists():
        raise AdmissionError("diagnostic admission permit was already consumed; test launch is withheld")
    durable_reservation = read_json(reservation_path)
    if not admission_permit_matches(permit, run_token=token, candidate=candidate,
                                    test_identity=TEST_IDENTITY, cancellation_path=request_path,
                                    launch_gate_path=launch_gate_path,
                                    reservation_path=reservation_path,
                                    reservation=durable_reservation):
        raise AdmissionError("run-specific diagnostic admission permit is invalid; test launch is withheld")
    env = os.environ.copy()
    env.update({"VIP_C03_RUN_TOKEN": token,
                "VIP_C03_CANDIDATE_SHA": candidate.candidate_sha,
                "VIP_C03_TEST_IDENTITY": TEST_IDENTITY,
                "VIP_C03_RESERVATION_PATH": str(reservation_path.resolve()),
                "VIP_C03_ADMISSION_PERMIT_PATH": str(permit_path.resolve()),
                "VIP_C03_LAUNCH_GATE_PATH": str(launch_gate_path.resolve()),
                "VIP_C03_CANCEL_REQUEST_PATH": str(request_path.resolve()),
                "VIP_C03_RECEIPT_PATH": str(receipt_path.resolve())})
    started = monotonic()
    process = launcher(list(candidate.command), cwd=candidate.repository, env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       start_new_session=True)
    generation: str | None = None
    generation_seen_at: float | None = None
    cancel_requested = False
    while True:
        elapsed = monotonic() - started
        records = read_jsonl(receipt_path)
        launches = [r for r in records if r.get("event") == "generation_started"
                    and r.get("run_token") == token]
        if len(launches) > 1:
            raise AdmissionError("more than one physical generation reported")
        if launches:
            generation = launches[0].get("generation_uuid")
            if generation_seen_at is None:
                generation_seen_at = monotonic()
            if not isinstance(generation, str):
                raise AdmissionError("generation receipt lacks a UUID")
        limit = min(INVOCATION_SECONDS, DIAGNOSTIC_BODY_SECONDS)
        if generation:
            generation_records = [r for r in records if r.get("run_token") == token
                                  and r.get("generation_uuid") == generation]
            start_record = next((r for r in generation_records if r.get("event") == "generation_started"), None)
            if start_record is None:
                raise AdmissionError("generation start receipt is missing")
            generation_elapsed = monotonic() - generation_seen_at
            alarm_seen = any(r.get("event") == "alarm_fired" for r in generation_records)
            if not cancel_requested and (alarm_seen or generation_elapsed >= FIXTURE_ALARM_SECONDS):
                request = request_cancellation(request_path, token, generation, launch_gate_path)
                cancel_requested = True
            if generation_elapsed >= GENERATION_SECONDS and not cancel_requested:
                request = request_cancellation(request_path, token, generation, launch_gate_path)
                cancel_requested = True
            if generation_elapsed >= GENERATION_SECONDS and cancel_requested and not joined_retirement(
                    generation_records, token, generation, request["request_uuid"]):
                raise AdmissionError("matching generation did not retire within its 30s bound")
        if not cancel_requested and elapsed >= limit:
            request = request_cancellation(request_path, token, generation, launch_gate_path)
            cancel_requested = True
        if process.poll() is not None:
            records = read_jsonl(receipt_path)
            if generation is None:
                prelaunch = any(r.get("event") == "prelaunch_cancellation_received"
                                and r.get("run_token") == token for r in records)
                if prelaunch:
                    return int(process.returncode)
                raise AdmissionError("invocation exited without a generation or prelaunch cancellation receipt")
            request_id = request.get("request_uuid") if cancel_requested else None
            if not request_id or not joined_retirement(records, token, generation, request_id):
                raise AdmissionError("process exited without joined matching-generation cancellation and retirement")
            return int(process.returncode)
        if elapsed >= DIAGNOSTIC_BODY_SECONDS:
            raise AdmissionError("diagnostic body exceeded its 60s bound")
        if elapsed >= INVOCATION_SECONDS and not cancel_requested:
            request = request_cancellation(request_path, token, generation, launch_gate_path)
            cancel_requested = True
        if elapsed >= INVOCATION_SECONDS:
            raise AdmissionError("invocation exceeded its 90s bound")
        sleep(POLL_SECONDS)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--release", required=True, type=Path)
    parser.add_argument("--reservation", required=True, type=Path)
    parser.add_argument("--permit", required=True, type=Path)
    parser.add_argument("--cancel-request", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        candidate = Candidate.from_manifest(args.candidate)
        return run_admission(candidate, args.release, args.reservation, args.permit,
                             args.cancel_request, args.receipt)
    except AdmissionError as exc:
        print(f"ADMISSION_REFUSED: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
