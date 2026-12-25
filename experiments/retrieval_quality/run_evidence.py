"""PRE/IN/POST evidence recorder for retrieval-quality runs.

This deliberately small recorder handles local synthetic and future authorized
runs without launching work itself. Remote publication is represented only as a
state transition and requires external signed-push/readback evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any, Mapping

_SCHEMA = "vip.retrieval_quality.run_evidence.v1"
_CONTROL = {"preregistration.json", "events.jsonl", "receipt.json"}


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _write_atomic(path: Path, data: bytes) -> None:
    """Create immutable control file bytes atomically; refuse replacement."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    try:
        with temp.open("xb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.link(temp, path)
        temp.unlink()
        dir_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    finally:
        if temp.exists():
            temp.unlink()


def _git(checkout: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_CONFIG_")}
    result = subprocess.run(["git", "-C", str(checkout), *args], check=True, capture_output=True, text=True, env=env)
    return result.stdout.strip()


def _file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _event_chain(path: Path) -> tuple[bool, str, int]:
    if not path.exists():
        return True, "0" * 64, 0
    previous = "0" * 64
    count = 0
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line:
                continue
            record = json.loads(line)
            if not isinstance(record, dict):
                return False, previous, count
            digest = record.pop("event_sha256", None)
            if record.get("previous_event_sha256") != previous:
                return False, previous, count
            expected = hashlib.sha256(_canonical(record)).hexdigest()
            if digest != expected:
                return False, previous, count
            previous = digest
            count += 1
    except (OSError, ValueError, TypeError, AttributeError, json.JSONDecodeError):
        return False, previous, count
    return True, previous, count


def _contained(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=True))
        return True
    except (ValueError, FileNotFoundError):
        return False


def _lexical_path(path) -> Path:
    """Normalize an interpreter path without collapsing venv symlinks."""
    return Path(os.path.abspath(os.fspath(path)))


def _execution_state(events):
    """Return auditable completion state and reasons from stage lifecycle events."""
    if not events:
        return "INCOMPLETE", ["NO_EXECUTION_EVENTS"], []
    started, terminal, failed, reasons = _stage_lifecycle(events)
    if not started:
        reasons.append("NO_STARTED_STAGE")
    if started - terminal.keys():
        reasons.append("UNTERMINATED_STAGE")
    if failed:
        reasons.append("FAILED_OR_INTERRUPTED_EVENT")
    return ("COMPLETE" if not reasons else "INCOMPLETE"), list(dict.fromkeys(reasons)), failed


def _stage_lifecycle(events):
    started, terminal, failed, reasons = set(), {}, [], []
    for event in events:
        _apply_stage_event(event, started, terminal, failed, reasons)
    return started, terminal, failed, reasons


def _apply_stage_event(event, started, terminal, failed, reasons):
    stage, status = event.get("stage_id"), event.get("status")
    if not isinstance(stage, str) or not stage:
        reasons.append("EVENT_STAGE_ID_MISSING")
        return
    if status == "started":
        _record_stage_start(stage, started, reasons)
    elif status in {"completed", "failed", "interrupted"}:
        _record_stage_terminal(event, stage, status, started, terminal, failed, reasons)
    elif status != "warning":
        reasons.append("UNKNOWN_EVENT_STATUS")
    if _failed_exit(event.get("exit_code")):
        failed.append(event.get("event_id"))


def _record_stage_start(stage, started, reasons):
    if stage in started:
        reasons.append("DUPLICATE_STAGE_START")
    started.add(stage)


def _record_stage_terminal(event, stage, status, started, terminal, failed, reasons):
    if stage not in started:
        reasons.append("TERMINAL_WITHOUT_START")
    if stage in terminal:
        reasons.append("MULTIPLE_STAGE_TERMINALS")
    terminal[stage] = status
    if status in {"failed", "interrupted"}:
        failed.append(event.get("event_id"))


def _failed_exit(value):
    return isinstance(value, int) and not isinstance(value, bool) and value != 0


def _role_artifacts(run_root: Path, roles):
    artifacts, missing, known = [], [], set()
    for role, declaration in roles.items():
        paths = _declared_role_paths(declaration)
        records = [_existing_artifact(run_root, role, relative) for relative in paths]
        found = [record for record in records if record is not None]
        artifacts.extend(found)
        known.update(record["path"] for record in found)
        if not paths or len(found) != len(paths):
            missing.append(role)
    return artifacts, missing, known


def _declared_role_paths(declaration):
    return [declaration] if isinstance(declaration, str) else list(declaration)


def _existing_artifact(run_root, role, relative):
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError("artifact path escapes run root")
    path = run_root / rel
    if not path.is_file() or not _contained(path, run_root):
        return None
    return {"role": role, "path": rel.as_posix(), "size_bytes": path.stat().st_size,
            "sha256": _file_digest(path)}


def _extra_artifacts(run_root: Path, known):
    extras = []
    for path in sorted(run_root.rglob("*")):
        relative = path.relative_to(run_root).as_posix()
        if path.is_file() and relative not in _CONTROL and relative not in known:
            extras.append({"path": relative, "size_bytes": path.stat().st_size, "sha256": _file_digest(path)})
    return extras


def _load_event_records(path: Path):
    if not path.exists():
        return []
    try:
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
        return records if all(isinstance(record, dict) for record in records) else []
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return []


def _event_resource_status(events):
    measured_keys = {"peak_memory_bytes", "disk_peak_bytes", "throughput"}
    return "MEASURED" if any(measured_keys.intersection(event) for event in events) else "NOT_OBSERVED"


def _validate_source_provenance(sources):
    if not isinstance(sources, list):
        raise ValueError("source_provenance must be an array")
    aliases = set()
    for source in sources:
        alias = _validate_source_row(source)
        if alias in aliases:
            raise ValueError("source aliases must be unique")
        aliases.add(alias)


def _validate_source_row(source):
    required = {"source_alias", "source_revision", "source_sha256", "stream_index", "timebase"}
    if not isinstance(source, Mapping) or not required <= set(source):
        raise ValueError("source provenance identity is incomplete")
    alias = source["source_alias"]
    revision = source["source_revision"]
    if not isinstance(alias, str) or not alias or not isinstance(revision, str) or not revision:
        raise ValueError("source provenance aliases/revisions must be non-empty")
    _require_digest(source["source_sha256"], "source provenance SHA-256")
    stream = source["stream_index"]
    if not isinstance(stream, int) or isinstance(stream, bool) or stream < 0:
        raise ValueError("source stream index must be non-negative")
    _validate_timebase(source["timebase"], "source timebase must be a positive rational")
    return alias


def _validate_timebase(timebase, message):
    if not isinstance(timebase, Mapping) or set(timebase) != {"num", "den"}:
        raise ValueError(message)
    if any(not isinstance(timebase[key], int) or isinstance(timebase[key], bool) or timebase[key] <= 0
           for key in ("num", "den")):
        raise ValueError(message)


def _require_digest(value, description):
    if not isinstance(value, str) or len(value) != 64 or any(char not in "0123456789abcdef" for char in value):
        raise ValueError(f"{description} must be a SHA-256 digest")


def _validate_model_identity(model):
    required = {"model_id", "revision", "weights_sha256"}
    if not isinstance(model, Mapping) or not required <= set(model):
        raise ValueError("model identity requires model_id, revision, and weight digest")
    if not all(isinstance(model[key], str) and model[key] for key in ("model_id", "revision")):
        raise ValueError("model ID and revision must be non-empty")
    _require_digest(model["weights_sha256"], "model weights")


def _validate_preregistration_roles(roles):
    if not isinstance(roles, list) or any(not isinstance(role, str) or not role for role in roles):
        raise ValueError("expected artifact roles must be a list of names")
    if not roles:
        raise ValueError("at least one expected artifact role is required")
    if len(set(roles)) != len(roles):
        raise ValueError("duplicate expected artifact role")


def _validate_preregistration_fields(data):
    required = {"schema_version", "run_id", "attempt_id", "source_identity", "source_provenance", "model_identity",
                "environment", "config_digest", "permissions", "scope", "expected_artifact_roles", "safe_output_root",
                "expected_checkout", "expected_git_sha", "expected_git_dirty", "expected_python", "import_modules"}
    if not isinstance(data, Mapping) or not required <= set(data):
        raise ValueError("preregistration identity/scope fields are incomplete")
    if data["schema_version"] != _SCHEMA:
        raise ValueError("unsupported evidence schema version")
    if any(not isinstance(data[key], str) or not data[key].strip()
           for key in ("run_id", "attempt_id", "source_identity", "scope")):
        raise ValueError("run identity and scope fields must be non-empty")
    if not isinstance(data["permissions"], list) or not data["permissions"] or any(
        not isinstance(item, str) or not item for item in data["permissions"]
    ):
        raise ValueError("permissions must be explicitly declared")
    if not isinstance(data["environment"], Mapping):
        raise ValueError("environment identity must be an object")
    _validate_model_identity(data["model_identity"])
    _validate_source_provenance(data["source_provenance"])
    _require_digest(data["config_digest"], "config_digest")
    _validate_preregistration_roles(data["expected_artifact_roles"])
    if not isinstance(data["expected_git_dirty"], bool):
        raise ValueError("expected_git_dirty must be boolean")


def _verify_checkout_identity(data):
    checkout = Path(data["expected_checkout"]).resolve(strict=True)
    if _git(checkout, "rev-parse", "--show-toplevel") != str(checkout):
        raise ValueError("expected checkout is not the Git root")
    if _git(checkout, "rev-parse", "HEAD") != data["expected_git_sha"]:
        raise ValueError("Git SHA mismatch")
    dirty = bool(_git(checkout, "status", "--porcelain"))
    if dirty != data["expected_git_dirty"]:
        raise ValueError("Git dirty-state mismatch")
    return checkout, dirty


def _verify_interpreter_identity(data):
    python = _lexical_path(data["expected_python"])
    if _lexical_path(sys.executable) != python:
        raise ValueError("sys.executable mismatch")
    canonical = _lexical_path("/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python")
    if python != canonical:
        raise ValueError("selected interpreter is not the canonical repository .venv Python")
    return python


def _verify_import_origins(data, checkout):
    modules = data["import_modules"]
    if not isinstance(modules, list) or not modules:
        raise ValueError("import_modules must be declared")
    origins = {}
    for name in modules:
        spec = importlib.util.find_spec(name)
        origin = getattr(spec, "origin", None) if spec else None
        loaded = sys.modules.get(name)
        loaded_path = getattr(loaded, "__file__", None) if loaded else None
        if not origin or not _contained(Path(origin), checkout) or not loaded_path or not _contained(Path(loaded_path), checkout):
            raise ValueError(f"import origin outside expected checkout: {name}")
        origins[name] = str(Path(loaded_path).resolve())
    return origins


def _verify_runtime_identity(data):
    checkout, dirty = _verify_checkout_identity(data)
    python = _verify_interpreter_identity(data)
    origins = _verify_import_origins(data, checkout)
    return checkout, dirty, python, origins


def _validate_event_provenance(record, preregistration):
    provenance_keys = {"source_alias", "stream_index", "pts", "timebase"}
    if not provenance_keys.intersection(record):
        return
    if not provenance_keys <= set(record):
        raise ValueError("source PTS provenance requires alias, stream, PTS, and rational timebase")
    _validate_event_source_fields(record)
    tb = record["timebase"]
    source = next((item for item in preregistration["source_provenance"]
                   if item["source_alias"] == record["source_alias"]), None)
    if source is None or source["stream_index"] != record["stream_index"] or dict(source["timebase"]) != dict(tb):
        raise ValueError("source PTS event does not match preregistered source stream/timebase")


def _validate_event_source_fields(record):
    if not isinstance(record["source_alias"], str) or not record["source_alias"]:
        raise ValueError("source alias must be non-empty")
    stream = record["stream_index"]
    if not isinstance(stream, int) or isinstance(stream, bool) or stream < 0:
        raise ValueError("source stream index must be non-negative")
    if not isinstance(record["pts"], int) or isinstance(record["pts"], bool):
        raise ValueError("source PTS must be an integer")
    _validate_timebase(record["timebase"], "source PTS timebase must be a positive rational")


def _validated_event(event, preregistration, event_ids):
    if not isinstance(event, Mapping) or not isinstance(event.get("event_id"), str) or not event["event_id"]:
        raise ValueError("event_id is required")
    if event["event_id"] in event_ids:
        raise ValueError("duplicate event_id")
    record = dict(event)
    if {"event_sha256", "previous_event_sha256"}.intersection(record):
        raise ValueError("reserved event field is recorder-controlled")
    _validate_event_provenance(record, preregistration)
    return record


def _append_event(path, record):
    with path.open("ab") as handle:
        handle.write(_canonical(record) + b"\n")
        handle.flush()
        os.fsync(handle.fileno())


class RunEvidenceRecorder:
    def __init__(self):
        self.run_root: Path | None = None
        self.preregistration: dict[str, Any] | None = None
        self._event_ids: set[str] = set()
        self._prepared_ns: int | None = None
        self._preregistration_sha256: str | None = None
        self._finalized = False

    def prepare(self, run_root, preregistration):
        if self.run_root is not None:
            raise ValueError("recorder instance is already bound to a run")
        _validate_preregistration_fields(preregistration)
        data = dict(preregistration)
        checkout, dirty, python, origins = _verify_runtime_identity(data)
        raw_safe_root = Path(data["safe_output_root"])
        if raw_safe_root.is_symlink():
            raise ValueError("safe output root cannot be a symlink")
        safe_root = raw_safe_root.resolve(strict=True)
        target = Path(run_root).resolve(strict=False)
        if target.exists() or target.is_symlink():
            raise ValueError("run root must be a new path")
        if target.parent != safe_root:
            raise ValueError("run root must be a direct child of the safe output root")
        if _contained(safe_root, checkout):
            raise ValueError("safe output root must be outside source checkout")
        prepared = {"schema": _SCHEMA, "status": "PREPARED", "prepared_at_utc": datetime.now(timezone.utc).isoformat(),
                    "run_id": data["run_id"], "attempt_id": data["attempt_id"], "scope": data["scope"],
                    "source_identity": data["source_identity"], "source_provenance": data["source_provenance"],
                    "model_identity": data["model_identity"], "environment": data["environment"],
                    "config_digest": data["config_digest"], "permissions": data["permissions"],
                    "expected_artifact_roles": {role: {"status": "PENDING", "sha256": None} for role in data["expected_artifact_roles"]},
                    "safe_output_root": str(safe_root), "expected_checkout": str(checkout), "git_sha": data["expected_git_sha"],
                    "git_dirty": dirty, "sys_executable": str(python), "python_version": sys.version,
                    "platform": sys.platform, "runtime_versions": data.get("runtime_versions", {}),
                    "sys_path": list(sys.path), "import_origins": origins,
                    "resource_metrics_status": "NOT_OBSERVED_UNLESS_EXPLICITLY_MEASURED"}
        prepared_bytes = _canonical(prepared) + b"\n"
        target.mkdir(mode=0o700)
        _write_atomic(target / "preregistration.json", prepared_bytes)
        self.run_root, self.preregistration, self._prepared_ns = target, data, time.monotonic_ns()
        self._preregistration_sha256 = _file_digest(target / "preregistration.json")
        return prepared

    def record_event(self, event):
        if self._finalized:
            raise ValueError("run is finalized; events are immutable")
        if self.run_root is None:
            raise ValueError("PRE-RUN prepare is required")
        record = _validated_event(event, self.preregistration, self._event_ids)
        expected_sequence = len(self._event_ids) + 1
        if "sequence" in record and record["sequence"] != expected_sequence:
            raise ValueError("event sequence must be strictly append-only")
        record["sequence"] = expected_sequence
        record["recorded_at_utc"] = datetime.now(timezone.utc).isoformat()
        record["elapsed_ns"] = max(0, time.monotonic_ns() - self._prepared_ns)
        valid, previous, count = _event_chain(self.run_root / "events.jsonl")
        if not valid or count != len(self._event_ids):
            raise ValueError("event log integrity/append-only check failed")
        record["previous_event_sha256"] = previous
        record["event_sha256"] = hashlib.sha256(_canonical(record)).hexdigest()
        _append_event(self.run_root / "events.jsonl", record)
        self._event_ids.add(record["event_id"])
        return record

    def finalize(self, expected_roles=None):
        if self._finalized:
            raise ValueError("run is already finalized")
        if self.run_root is None or self.preregistration is None:
            raise ValueError("PRE-RUN prepare is required")
        roles = expected_roles or {role: [] for role in self.preregistration["expected_artifact_roles"]}
        if set(roles) != set(self.preregistration["expected_artifact_roles"]):
            raise ValueError("final roles do not match PRE-RUN declaration")
        artifacts, missing_roles, known = _role_artifacts(self.run_root, roles)
        extras = _extra_artifacts(self.run_root, known)
        event_path = self.run_root / "events.jsonl"
        chain_valid, chain_digest, chained_count = _event_chain(event_path)
        events = _load_event_records(event_path)
        prereg_path = self.run_root / "preregistration.json"
        prereg_matches = prereg_path.is_file() and _file_digest(prereg_path) == self._preregistration_sha256
        execution_status, execution_reasons, failed_events = _execution_state(events)
        failed_events.extend(e.get("event_id") for e in events
                             if isinstance(e.get("exit_code"), int) and not isinstance(e.get("exit_code"), bool)
                             and e["exit_code"] != 0 and e.get("event_id") not in failed_events)
        reasons = []
        if missing_roles: reasons.append("MISSING_REQUIRED_ARTIFACT_ROLE")
        if extras: reasons.append("UNDECLARED_EXTRA_FILES")
        reasons.extend(execution_reasons)
        if failed_events and "FAILED_OR_INTERRUPTED_EVENT" not in reasons:
            reasons.append("FAILED_OR_INTERRUPTED_EVENT")
        if not chain_valid or chained_count != len(self._event_ids): reasons.append("EVENT_LOG_INTEGRITY_FAILURE")
        if not prereg_matches: reasons.append("PREREGISTRATION_INTEGRITY_FAILURE")
        receipt = {"schema": _SCHEMA, "run_id": self.preregistration["run_id"], "attempt_id": self.preregistration["attempt_id"],
                   "status": "COMPLETE" if not reasons and execution_status == "COMPLETE" else "INCOMPLETE",
                   "execution_state": execution_status, "finished_at_utc": datetime.now(timezone.utc).isoformat(),
                   "elapsed_ns": max(0, time.monotonic_ns() - self._prepared_ns), "artifacts": artifacts,
                   "missing_roles": missing_roles, "extra_files": extras, "failed_events": failed_events,
                   "event_log_sha256": chain_digest, "event_log_valid": chain_valid,
                   "preregistration_sha256": self._preregistration_sha256,
                   "preregistration_valid": prereg_matches,
                   "incomplete_reasons": reasons, "event_count": chained_count,
                   "resource_metrics_status": _event_resource_status(events)}
        _write_atomic(self.run_root / "receipt.json", _canonical(receipt) + b"\n")
        self._finalized = True
        return receipt


@dataclass(frozen=True)
class PublicationEvidence:
    allowlist_reviewed: bool = False
    allowlist_review_digest: str | None = None
    pushed: bool = False
    signed_commit_sha: str | None = None
    signature_verified: bool = False
    readback_commit_sha: str | None = None
    readback_files_match: bool = False


def _sha256_digest(value):
    return isinstance(value, str) and len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def _git_commit_sha(value):
    return isinstance(value, str) and len(value) == 40 and all(char in "0123456789abcdef" for char in value)


def _review_ready(evidence):
    return evidence.allowlist_reviewed and _sha256_digest(evidence.allowlist_review_digest)


def _publication_proof_complete(evidence):
    valid_commits = _git_commit_sha(evidence.signed_commit_sha) and _git_commit_sha(evidence.readback_commit_sha)
    return (evidence.pushed and evidence.signature_verified and valid_commits
            and evidence.readback_files_match
            and evidence.signed_commit_sha == evidence.readback_commit_sha)


def publication_transition(current, evidence=PublicationEvidence()):
    """Validate publication states from explicit auditable evidence fields."""
    transitions = {"LOCAL_ONLY", "READY_FOR_REVIEW", "PUBLISHED", "BLOCKED"}
    if current not in transitions:
        raise ValueError("unknown publication state")
    if current == "PUBLISHED":
        raise ValueError("PUBLISHED is terminal")
    if current == "BLOCKED":
        return "BLOCKED"
    if current == "LOCAL_ONLY":
        return "READY_FOR_REVIEW" if _review_ready(evidence) else "LOCAL_ONLY"
    if not evidence.pushed and evidence.signed_commit_sha is None and evidence.readback_commit_sha is None:
        return "READY_FOR_REVIEW"
    return "PUBLISHED" if _publication_proof_complete(evidence) else "BLOCKED"
