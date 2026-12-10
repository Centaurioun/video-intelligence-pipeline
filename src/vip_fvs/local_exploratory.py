"""One-shot, local-only exploratory retrieval over an exact frozen workload.

This route is intentionally separate from ACTUAL_PILOT. It produces ephemeral
rankings and non-admitted evidence only; it cannot activate operational trust,
persist a searchable index, or promote a result into production.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time
from typing import Callable, Mapping, Sequence

import numpy as np

from .eg2_candidate_identity import (
    EG2CandidatePrecallBinding,
    _canonical_json,
    load_trusted_precall_binding,
    VerifiedLocalExploratoryGrant,
    local_exploratory_scope,
    verify_local_exploratory_grant,
)
from .eg2_runtime import (
    EG2QualificationSession,
    EG2ResourceLimits,
    EG2ResourceSnapshot,
    OrderedVideoFrame,
    OrderedVideoWindow,
    ordered_video_window_fingerprint,
)


DEFAULT_LOCAL_EXPLORATORY_LIMITS = {
    "max_model_loads": 1,
    "max_encoded_inputs": 4,
    "max_wall_clock_seconds": 180,
    "max_rss_bytes": 8 * 1024**3,
    "max_mps_driver_bytes": 12 * 1024**3,
    "max_temp_bytes": 32 * 1024**2,
}


@dataclass(frozen=True)
class LocalExploratoryHit:
    rank: int
    score: float
    source_id: str
    source_revision_id: str
    source_sha256: str
    window_fingerprint: str
    stream_index: int
    start_pts: int
    end_pts_exclusive: int
    timebase_num: int
    timebase_den: int
    representation_identity: str
    score_evidence_class: str = "MEASURED"
    semantic_relevance: str = "NOT_OBSERVED"


@dataclass(frozen=True)
class LocalExploratorySearchResult:
    query: str
    query_sha256: str
    workload_sha256: str
    classification: str
    operational_admission: str
    production_qualified: bool
    ground_truth: str
    hits: tuple[LocalExploratoryHit, ...]

    def as_record(self) -> dict[str, object]:
        return {
            "schema_id": "vip07.local-exploratory-search-result.v1",
            "query": self.query,
            "query_sha256": self.query_sha256,
            "workload_sha256": self.workload_sha256,
            "classification": self.classification,
            "operational_admission": self.operational_admission,
            "production_qualified": self.production_qualified,
            "ground_truth": self.ground_truth,
            "hits": [hit.__dict__ for hit in self.hits],
        }


def _local_binding_expected_values(record: Mapping[str, object]) -> dict[str, object]:
    if set(record) != set(EG2CandidatePrecallBinding.from_mapping(dict(record)).canonical_record()):
        raise ValueError("LOCAL_EXPLORATORY_BINDING_INVALID")
    result = {key: value for key, value in record.items() if key != "exploratory_execution"}
    sections = record.get("exploratory_execution")
    if not isinstance(sections, Mapping):
        raise ValueError("LOCAL_EXPLORATORY_BINDING_INVALID")
    for section, values in sections.items():
        if not isinstance(values, Mapping):
            raise ValueError("LOCAL_EXPLORATORY_BINDING_INVALID")
        result.update({f"exploratory_execution.{section}.{key}": value for key, value in values.items()})
    return result


def _manifest_bytes(path: str | Path, *, expected_sha256: str) -> tuple[bytes, dict[str, object]]:
    manifest_path = Path(path)
    try:
        info = manifest_path.lstat()
    except OSError as exc:
        raise ValueError("LOCAL_EXPLORATORY_MANIFEST_UNAVAILABLE") from exc
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("LOCAL_EXPLORATORY_MANIFEST_IDENTITY_INVALID")
    raw = manifest_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("LOCAL_EXPLORATORY_MANIFEST_DIGEST_MISMATCH")
    try:
        value = json.loads(raw.decode("utf-8", "strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("LOCAL_EXPLORATORY_MANIFEST_INVALID") from exc
    if type(value) is not dict:
        raise ValueError("LOCAL_EXPLORATORY_MANIFEST_INVALID")
    return raw, value


def _verify_execution_checkout(cwd: str | Path, record: Mapping[str, object]) -> Path:
    """Require the clean source checkout named by the immutable exploratory binding."""
    expected_commit = record.get("source_commit")
    expected_tree = record.get("source_tree")
    if (type(expected_commit) is not str or len(expected_commit) != 40
            or any(char not in "0123456789abcdef" for char in expected_commit)
            or type(expected_tree) is not str or len(expected_tree) != 40
            or any(char not in "0123456789abcdef" for char in expected_tree)):
        raise ValueError("LOCAL_EXPLORATORY_SOURCE_IDENTITY_INVALID")
    root = Path(cwd).resolve(strict=True)
    try:
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"], cwd=root,
            check=True, capture_output=True, text=True, timeout=5,
        ).stdout.strip()
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=root,
            check=True, capture_output=True, text=True, timeout=5,
        ).stdout.strip()
        tree = subprocess.run(
            ["git", "rev-parse", "HEAD^{tree}"], cwd=root,
            check=True, capture_output=True, text=True, timeout=5,
        ).stdout.strip()
        status = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all"], cwd=root,
            check=True, capture_output=True, text=True, timeout=5,
        ).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("LOCAL_EXPLORATORY_SOURCE_IDENTITY_UNAVAILABLE") from exc
    if Path(top).resolve(strict=True) != root:
        raise ValueError("LOCAL_EXPLORATORY_SOURCE_CHECKOUT_ROOT_MISMATCH")
    if commit != expected_commit or tree != expected_tree:
        raise ValueError("LOCAL_EXPLORATORY_SOURCE_IDENTITY_MISMATCH")
    if status:
        raise ValueError("LOCAL_EXPLORATORY_SOURCE_CHECKOUT_DIRTY")
    return root


def _validate_workload_manifest(
    manifest: Mapping[str, object], binding_record: Mapping[str, object], profile: object,
) -> tuple[OrderedVideoWindow, ...]:
    execution = binding_record["exploratory_execution"]
    source, workload = execution["source"], execution["workload"]
    if (manifest.get("schema_id") != "vip07.r250.s07-exploratory-workload.v1"
            or manifest.get("source_id") != source["source_id"]
            or manifest.get("source_revision_id") != source["source_revision_id"]
            or manifest.get("source_sha256") != source["source_sha256"]
            or manifest.get("workload_sha256") != workload["workload_sha256"]
            or manifest.get("query") != workload["query"]
            or hashlib.sha256(str(manifest.get("query", "")).encode("utf-8")).hexdigest()
            != workload["query_sha256"]):
        raise ValueError("LOCAL_EXPLORATORY_WORKLOAD_MISMATCH")
    rows = manifest.get("windows")
    if type(rows) is not list or len(rows) != 3:
        raise ValueError("LOCAL_EXPLORATORY_WINDOWS_INVALID")
    windows: list[OrderedVideoWindow] = []
    canonical_rows = json.dumps(rows, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                                allow_nan=False).encode("ascii")
    if hashlib.sha256(canonical_rows).hexdigest() != workload["windows_sha256"]:
        raise ValueError("LOCAL_EXPLORATORY_WINDOWS_DIGEST_MISMATCH")
    for ordinal, row in enumerate(rows):
        if type(row) is not dict or set(row) != {
            "expected_ordinal", "stream_index", "start_pts", "end_pts_exclusive",
            "timebase_num", "timebase_den", "frames",
        }:
            raise ValueError("LOCAL_EXPLORATORY_WINDOW_INVALID")
        frames = row.get("frames")
        if type(frames) is not list or len(frames) != 8:
            raise ValueError("LOCAL_EXPLORATORY_WINDOW_FRAME_COUNT_INVALID")
        if (row.get("expected_ordinal") != ordinal or type(row.get("stream_index")) is not int
                or type(row.get("start_pts")) is not int or type(row.get("end_pts_exclusive")) is not int
                or type(row.get("timebase_num")) is not int or type(row.get("timebase_den")) is not int
                or row["stream_index"] != 0 or row["timebase_num"] != 1 or row["timebase_den"] != 30000
                or row["end_pts_exclusive"] - row["start_pts"] != 45000):
            raise ValueError("LOCAL_EXPLORATORY_WINDOW_TIMEBASE_INVALID")
        built_frames: list[OrderedVideoFrame] = []
        prior_pts: int | None = None
        for frame in frames:
            if type(frame) is not dict or set(frame) != {"frame_id", "pts", "sha256", "path"}:
                raise ValueError("LOCAL_EXPLORATORY_FRAME_INVALID")
            frame_id, pts, digest, path = (frame.get("frame_id"), frame.get("pts"),
                                           frame.get("sha256"), frame.get("path"))
            if (type(frame_id) is not str or not frame_id or type(pts) is not int
                    or type(digest) is not str or len(digest) != 64
                    or any(char not in "0123456789abcdef" for char in digest)
                    or type(path) is not str or not Path(path).is_absolute()
                    or str(Path(path)) != path or not row["start_pts"] <= pts < row["end_pts_exclusive"]
                    or (prior_pts is not None and pts <= prior_pts)):
                raise ValueError("LOCAL_EXPLORATORY_FRAME_IDENTITY_INVALID")
            prior_pts = pts
            try:
                file_info = Path(path).lstat()
            except OSError as exc:
                raise ValueError("LOCAL_EXPLORATORY_FRAME_UNAVAILABLE") from exc
            if stat.S_ISLNK(file_info.st_mode) or not stat.S_ISREG(file_info.st_mode) or file_info.st_nlink != 1:
                raise ValueError("LOCAL_EXPLORATORY_FRAME_IDENTITY_INVALID")
            frame_bytes = Path(path).read_bytes()
            if hashlib.sha256(frame_bytes).hexdigest() != digest:
                raise ValueError("LOCAL_EXPLORATORY_FRAME_DIGEST_MISMATCH")
            try:
                from PIL import Image
                import io
                with Image.open(io.BytesIO(frame_bytes)) as image:
                    image.load()
                    payload = image.copy()
            except Exception as exc:
                raise ValueError("LOCAL_EXPLORATORY_FRAME_DECODE_FAILED") from exc
            built_frames.append(OrderedVideoFrame(frame_id, pts, digest, payload))
        windows.append(OrderedVideoWindow(
            source_sha256=source["source_sha256"], stream_index=row["stream_index"],
            start_pts=row["start_pts"], end_pts_exclusive=row["end_pts_exclusive"],
            timebase_num=row["timebase_num"], timebase_den=row["timebase_den"],
            construction_id=profile.window_construction_id,
            sampling_policy_id=profile.sampling_policy_id,
            sampling_policy_version=profile.sampling_policy_version,
            frames=tuple(built_frames),
        ))
    return tuple(windows)


def rank_local_exploratory_windows(
    *, query: str, query_vector: np.ndarray, video_vectors: np.ndarray,
    windows: Sequence[OrderedVideoWindow], profile: object, binding_record: Mapping[str, object],
) -> LocalExploratorySearchResult:
    """Rank ephemeral vectors without creating or pretending to read an admitted index."""
    from .video_retrieval import score_video_window_vectors

    scope = binding_record.get("exploratory_execution")
    if not isinstance(scope, Mapping) or not isinstance(scope.get("workload"), Mapping):
        raise ValueError("LOCAL_EXPLORATORY_BINDING_INVALID")
    source, workload = scope["source"], scope["workload"]
    if (query != workload.get("query") or hashlib.sha256(query.encode("utf-8")).hexdigest()
            != workload.get("query_sha256") or len(windows) != 3):
        raise ValueError("LOCAL_EXPLORATORY_WORKLOAD_MISMATCH")
    prior_start: int | None = None
    for window in windows:
        if (type(window) is not OrderedVideoWindow
                or window.source_sha256 != source.get("source_sha256")
                or window.stream_index != 0 or window.timebase_num != 1 or window.timebase_den != 30_000
                or type(window.start_pts) is not int or type(window.end_pts_exclusive) is not int
                or window.end_pts_exclusive - window.start_pts != 45_000
                or len(window.frames) != 8
                or window.construction_id != profile.window_construction_id
                or window.sampling_policy_id != profile.sampling_policy_id
                or window.sampling_policy_version != profile.sampling_policy_version
                or (prior_start is not None and window.start_pts <= prior_start)):
            raise ValueError("LOCAL_EXPLORATORY_WINDOW_IDENTITY_INVALID")
        prior_start = window.start_pts
        prior_pts: int | None = None
        for frame in window.frames:
            if (type(frame.pts) is not int or not window.start_pts <= frame.pts < window.end_pts_exclusive
                    or type(frame.decoded_input_sha256) is not str
                    or len(frame.decoded_input_sha256) != 64
                    or any(char not in "0123456789abcdef" for char in frame.decoded_input_sha256)
                    or (prior_pts is not None and frame.pts <= prior_pts)):
                raise ValueError("LOCAL_EXPLORATORY_WINDOW_IDENTITY_INVALID")
            prior_pts = frame.pts
    scored = tuple(sorted(
        score_video_window_vectors(query_vector, video_vectors, profile),
        key=lambda item: (-item[0], item[1]),
    ))
    if len(scored) != len(windows):
        raise ValueError("LOCAL_EXPLORATORY_WINDOW_VECTOR_COUNT_MISMATCH")
    hits = tuple(LocalExploratoryHit(
        rank=rank, score=score, source_id=source["source_id"],
        source_revision_id=source["source_revision_id"], source_sha256=source["source_sha256"],
        window_fingerprint=ordered_video_window_fingerprint(windows[ordinal]),
        stream_index=windows[ordinal].stream_index,
        start_pts=windows[ordinal].start_pts, end_pts_exclusive=windows[ordinal].end_pts_exclusive,
        timebase_num=windows[ordinal].timebase_num, timebase_den=windows[ordinal].timebase_den,
        representation_identity=profile.profile_fingerprint,
    ) for rank, (score, ordinal) in enumerate(scored, start=1))
    return LocalExploratorySearchResult(
        query=query, query_sha256=workload["query_sha256"], workload_sha256=workload["workload_sha256"],
        classification="LOCAL_EXPLORATORY", operational_admission="NONE", production_qualified=False,
        ground_truth="NOT_ESTABLISHED", hits=hits,
    )


def _budgeted_local_encodings(
    *, session: EG2QualificationSession, point_runtime: object, video_runtime: object,
    windows: Sequence[OrderedVideoWindow], query: str,
    resource_sampler: Callable[[], EG2ResourceSnapshot],
) -> tuple[np.ndarray, np.ndarray]:
    session.check_resources(resource_sampler())
    video_batch = session.execute_operation(
        "video", len(windows), lambda: video_runtime.encode_video_windows(windows),
        retained_frame_count=sum(len(window.frames) for window in windows), evidence_scope="forward_bound",
    )
    session.check_resources(resource_sampler())
    query_batch = session.execute_operation(
        "text", 1, lambda: point_runtime.embed_texts((query,)), evidence_scope="forward_bound",
    )
    session.check_resources(resource_sampler())
    videos = getattr(video_batch, "vectors", None)
    texts = query_batch
    if (not isinstance(videos, np.ndarray) or videos.ndim != 2 or videos.shape[0] != len(windows)
            or videos.dtype != np.dtype("float32") or not np.isfinite(videos).all()
            or not isinstance(texts, np.ndarray) or texts.shape != (1, videos.shape[1])
            or texts.dtype != np.dtype("float32") or not np.isfinite(texts).all()):
        session._trip_stop("LOCAL_EXPLORATORY_EMBEDDING_OUTPUT_INVALID")
        raise ValueError("LOCAL_EXPLORATORY_EMBEDDING_OUTPUT_INVALID")
    return texts[0], videos


def run_local_exploratory_attempt(
    *, runner: object, binding_path: str | Path, expected_binding_sha256: str,
    grant_path: str | Path, expected_grant_sha256: str, manifest_path: str | Path,
    cwd: str | Path, env: Mapping[str, str] | None = None,
) -> object:
    """Verify exact artifacts and launch one child under PilotAttemptRunner supervision."""
    from .pilot_execution import PilotAttemptRunner

    if type(runner) is not PilotAttemptRunner:
        raise ValueError("LOCAL_EXPLORATORY_SUPERVISOR_REQUIRED")
    binding = load_trusted_precall_binding(binding_path, expected_digest=expected_binding_sha256)
    record = binding.canonical_record()
    if record.get("schema_id") != "vip07.eg2-local-exploratory-binding.v1":
        raise ValueError("LOCAL_EXPLORATORY_BINDING_REQUIRED")
    source_root = _verify_execution_checkout(cwd, record)
    grant_file = Path(grant_path)
    if grant_file.is_symlink() or not grant_file.is_file() or grant_file.stat().st_nlink != 1:
        raise ValueError("LOCAL_EXPLORATORY_GRANT_UNAVAILABLE")
    raw_grant = grant_file.read_bytes()
    grant = verify_local_exploratory_grant(
        raw_grant, expected_sha256=expected_grant_sha256, binding=binding,
    )
    workload = record["exploratory_execution"]["workload"]
    execution = record["exploratory_execution"]["execution"]
    namespace = Path(record["exploratory_execution"]["handling"]["evidence_namespace"])
    if str(namespace) != str(runner.reservation_dir):
        raise ValueError("LOCAL_EXPLORATORY_EVIDENCE_NAMESPACE_MISMATCH")
    _, _manifest = _manifest_bytes(
        manifest_path, expected_sha256=workload["manifest_sha256"],
    )
    command = list(execution["command"])
    bound_arguments = dict(zip(command[3::2], command[4::2], strict=True))
    if any(bound_arguments.get(flag) != str(Path(path)) for flag, path in (
            ("--manifest", manifest_path), ("--binding", binding_path), ("--grant", grant_path))):
        raise ValueError("LOCAL_EXPLORATORY_COMMAND_ARTIFACT_PATH_MISMATCH")
    if hashlib.sha256(_canonical_json(command).encode("ascii")).hexdigest() != grant.canonical_record()["command_sha256"]:
        raise ValueError("LOCAL_EXPLORATORY_COMMAND_MISMATCH")
    child_env = dict(env or {})
    pythonpath = os.pathsep.join((str(source_root / "src"), str(source_root / "experiments")))
    reserved_env = {
        "VIP_LOCAL_EXPLORATORY_EXPECTED_BINDING_SHA256": binding.sha256,
        "VIP_LOCAL_EXPLORATORY_EXPECTED_GRANT_SHA256": expected_grant_sha256,
        "VIP_LOCAL_EXPLORATORY_PARENT_SUPERVISED": "1",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPATH": pythonpath,
    }
    if any(key in child_env and child_env[key] != value for key, value in reserved_env.items()):
        raise ValueError("LOCAL_EXPLORATORY_ENVIRONMENT_OVERRIDE_REFUSED")
    child_env.update(reserved_env)
    namespace.mkdir(parents=True, exist_ok=True, mode=0o700)
    namespace_info = namespace.lstat()
    if (stat.S_ISLNK(namespace_info.st_mode) or not stat.S_ISDIR(namespace_info.st_mode)
            or namespace_info.st_mode & 0o077):
        raise ValueError("LOCAL_EXPLORATORY_EVIDENCE_DIRECTORY_NOT_PRIVATE")
    return runner.run(
        attempt_id=record["attempt_id"], command=command,
        input_sha256=workload["workload_sha256"],
        config_sha256=execution["configuration_sha256"],
        policy_sha256=expected_grant_sha256,
        timeout_seconds=record["resource_ceilings"]["max_wall_clock_seconds"],
        cwd=cwd, env=child_env,
    )


def _write_once(path: Path, record: Mapping[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    info = path.parent.lstat()
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode) or info.st_mode & 0o077:
        raise ValueError("LOCAL_EXPLORATORY_EVIDENCE_DIRECTORY_NOT_PRIVATE")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, 0o600)
    except OSError as exc:
        raise ValueError("LOCAL_EXPLORATORY_EVIDENCE_ALREADY_EXISTS_OR_INVALID") from exc
    try:
        with os.fdopen(fd, "wb", closefd=True) as stream:
            stream.write(json.dumps(record, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=True, allow_nan=False).encode("ascii"))
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        try:
            path.unlink()
        except OSError:
            pass
        raise


def _run_child(args: argparse.Namespace) -> int:
    if os.environ.get("VIP_LOCAL_EXPLORATORY_PARENT_SUPERVISED") != "1":
        raise ValueError("LOCAL_EXPLORATORY_SUPERVISED_PARENT_REQUIRED")
    if (os.environ.get("HF_HUB_OFFLINE") != "1" or os.environ.get("TRANSFORMERS_OFFLINE") != "1"
            or os.environ.get("PYTHONDONTWRITEBYTECODE") != "1"):
        raise ValueError("LOCAL_EXPLORATORY_OFFLINE_ENVIRONMENT_REQUIRED")
    binding = load_trusted_precall_binding(
        args.binding, expected_digest=os.environ["VIP_LOCAL_EXPLORATORY_EXPECTED_BINDING_SHA256"],
    )
    record = binding.canonical_record()
    if (record["schema_id"] != "vip07.eg2-local-exploratory-binding.v1"
            or list(sys.orig_argv) != record["command"]):
        raise ValueError("LOCAL_EXPLORATORY_EXECUTION_IDENTITY_MISMATCH")
    raw_grant = Path(args.grant).read_bytes()
    grant = verify_local_exploratory_grant(
        raw_grant, expected_sha256=os.environ["VIP_LOCAL_EXPLORATORY_EXPECTED_GRANT_SHA256"],
        binding=binding,
    )
    scope = record["exploratory_execution"]
    expected_values = _local_binding_expected_values(record)
    started = time.monotonic()
    work_root = Path(scope["handling"]["evidence_namespace"])
    temp_root = work_root / "tmp"
    temp_root.mkdir(mode=0o700, exist_ok=False)
    temp_info = temp_root.lstat()
    if stat.S_ISLNK(temp_info.st_mode) or temp_info.st_mode & 0o077:
        raise ValueError("LOCAL_EXPLORATORY_TEMP_DIRECTORY_NOT_PRIVATE")
    from .eg2_model_loader import (
        PINNED_EG2_MODEL_REVISION,
        _build_direct_modality_eg2_profiles,
        load_controlled_local_eg2_runtime,
        sample_local_mps_resources,
    )
    from .pilot_runtime import verify_qualified_technical_identity

    binding_record = binding.canonical_record()
    technical = verify_qualified_technical_identity(
        preflight_path=args.preflight,
        expected_preflight_sha256=scope["execution"]["preflight_sha256"],
        receipt_path=args.receipt,
        binding_path=args.qualification_binding,
    )
    identity = technical.profiles[0].representation_identity
    profiles = _build_direct_modality_eg2_profiles(identity)
    fingerprints = tuple(profile.profile_fingerprint for profile in profiles)
    if (fingerprints != (binding_record["point_profile_fingerprint"],
                         binding_record["video_profile_fingerprint"])
            or binding_record["model_revision"] != PINNED_EG2_MODEL_REVISION):
        raise ValueError("LOCAL_EXPLORATORY_TECHNICAL_IDENTITY_MISMATCH")
    _, manifest = _manifest_bytes(args.manifest, expected_sha256=scope["workload"]["manifest_sha256"])
    windows = _validate_workload_manifest(manifest, binding_record, profiles[1])
    session = EG2QualificationSession(
        EG2ResourceLimits(
            max_model_loads=binding_record["resource_ceilings"]["max_model_loads"],
            max_encoded_inputs=binding_record["resource_ceilings"]["max_encoded_inputs"],
            max_wall_clock_seconds=binding_record["resource_ceilings"]["max_wall_clock_seconds"],
            max_rss_bytes=binding_record["resource_ceilings"]["max_rss_bytes"],
            max_mps_driver_bytes=binding_record["resource_ceilings"]["max_mps_driver_bytes"],
            max_temp_bytes=binding_record["resource_ceilings"]["max_temp_bytes"],
        ), campaign_id=binding_record["campaign_id"],
    )
    resource_sampler = lambda: sample_local_mps_resources(started, temp_root)
    session.check_resources(resource_sampler())
    processor_observations: list[dict[str, object]] = []
    model_entry_observations: list[dict[str, object]] = []
    with local_exploratory_scope(
        binding, grant, now_utc=lambda: datetime.now(timezone.utc),
    ):
        point_runtime, video_runtime = session.execute_model_load(lambda: load_controlled_local_eg2_runtime(
            model_root=binding_record["model_root"],
            model_revision=binding_record["model_revision"],
            weights_sha256=binding_record["weights_sha256"],
            processor_digest=binding_record["processor_digest"],
            artifact_inventory_sha256=binding_record["model_inventory_sha256"],
            representation_version="direct-modality-v2",
            direct_modality_identity=identity,
            expected_profile_fingerprints=fingerprints,
            precall_binding=binding,
            expected_binding_digest=binding.sha256,
            expected_binding_values=expected_values,
            processor_observations_out=processor_observations,
            model_entry_observations_out=model_entry_observations,
        ))
    session.check_resources(resource_sampler())
    query_vector, video_vectors = _budgeted_local_encodings(
        session=session, point_runtime=point_runtime, video_runtime=video_runtime,
        windows=windows, query=scope["workload"]["query"], resource_sampler=resource_sampler,
    )
    result = rank_local_exploratory_windows(
        query=scope["workload"]["query"], query_vector=query_vector,
        video_vectors=video_vectors, windows=windows, profile=video_runtime.profile,
        binding_record=binding_record,
    )
    session.check_resources(resource_sampler())
    output = {
        **result.as_record(),
        "attempt_id": binding_record["attempt_id"],
        "binding_sha256": binding.sha256,
        "grant_sha256": os.environ["VIP_LOCAL_EXPLORATORY_EXPECTED_GRANT_SHA256"],
        "model_loads": session.model_loads,
        "encoded_inputs": session.encoded_inputs,
        "resource_snapshots": [snap.__dict__ for snap in session.resource_snapshots],
        "input_ledger": [entry.__dict__ for entry in session.ledger],
        "processor_observations": processor_observations,
        "model_entry_observations": model_entry_observations,
        "internal_model_consumption": "NOT_OBSERVED",
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    _write_once(work_root / "local-exploratory-result.json", output)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--binding", required=True)
    parser.add_argument("--grant", required=True)
    parser.add_argument("--preflight", required=True)
    parser.add_argument("--receipt", required=True)
    parser.add_argument("--qualification-binding", required=True)
    args = parser.parse_args(argv)
    return _run_child(args)


__all__ = [
    "DEFAULT_LOCAL_EXPLORATORY_LIMITS",
    "LocalExploratoryHit",
    "LocalExploratorySearchResult",
    "VerifiedLocalExploratoryGrant",
    "local_exploratory_scope",
    "main",
    "rank_local_exploratory_windows",
    "run_local_exploratory_attempt",
    "verify_local_exploratory_grant",
]


if __name__ == "__main__":
    raise SystemExit(main())
