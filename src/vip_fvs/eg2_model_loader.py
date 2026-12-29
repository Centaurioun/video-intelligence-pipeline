"""Controlled offline local EmbeddingGemma 2 loader for Stage B qualification.

Never imported or invoked for weight loading during Stage A preparation.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
import errno
import hashlib
import json
import math
import os
import resource
import stat
import sys
import tempfile
import time
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Callable, Mapping, Sequence

if TYPE_CHECKING:
    from .eg2_candidate_identity import B12SyntheticQualificationPrecallBinding

import numpy as np

from persistent_local_index.model_space import SemanticSpace, canonical_json

from .eg2_runtime import (
    EG2ResourceSnapshot,
    OrderedVideoWindow,
    ProcessorReceipt,
    VideoEmbeddingBatch,
    ordered_video_window_fingerprint,
)
from .local_semantic import (
    CheckedLocalSemanticRuntime,
    CheckedRealEG2Runtime,
    RealEG2Profile,
    DirectModalityEG2Identity,
    _bind_controlled_real_eg2_runtime,
    real_eg2_point_local_runtime,
    semantic_space_for_real_eg2_profile,
)
from .representation_admission import (
    AdmissionDecision,
    AdmissionDisposition,
    RealEG2RepresentationEvidence,
    decide_real_eg2_representation_admission,
)


EG2_REQUIRED_ARTIFACTS: tuple[tuple[str, str | None], ...] = (
    ("config.json", None),
    ("config_sentence_transformers.json", None),
    (
        "model.safetensors",
        "197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79",
    ),
    ("modules.json", None),
    ("preprocessor_config.json", None),
    (
        "processor_config.json",
        "168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c",
    ),
    ("sentence_bert_config.json", None),
    ("tokenizer.json", None),
    ("tokenizer.model", None),
    ("tokenizer_config.json", None),
    ("1_Pooling/config.json", None),
    ("2_Normalize/config.json", None),
)


_EG2_MODEL_BUNDLE_SEAL = object()


@dataclass(frozen=True, slots=True)
class VerifiedEG2ModelBundle:
    """Module-sealed capability proving EG2 local artifacts were verified on disk."""

    model_root: Path
    weights_sha256: str
    processor_digest: str
    artifact_inventory_sha256: str
    artifact_inventory: tuple[Mapping[str, object], ...]
    artifact_stats: Mapping[str, tuple[int, int, int, int]]
    pinned_digests_verified: bool = True
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if type(self) is not VerifiedEG2ModelBundle or self._seal is not _EG2_MODEL_BUNDLE_SEAL:
            raise TypeError("VerifiedEG2ModelBundle is verifier-issued")

    def inventory_records(self) -> list[dict[str, object]]:
        return [dict(entry) for entry in self.artifact_inventory]


def _reject_symlink_ancestors(
    path: Path, *, error_code: str, not_found_code: str | None = None,
) -> Path:
    """Walk every prefix from filesystem anchor and reject parent traversal or symlinks."""
    if ".." in path.parts:
        raise ValueError(f"{error_code}:PARENT_TRAVERSAL")
    candidate = path if path.is_absolute() else Path.cwd() / path
    if ".." in candidate.parts:
        raise ValueError(f"{error_code}:PARENT_TRAVERSAL")
    current = Path(candidate.anchor)
    for part in candidate.parts[1:]:
        current = current / part
        try:
            info = os.lstat(current)
        except FileNotFoundError as exc:
            code = not_found_code or error_code
            raise FileNotFoundError(f"{code}:{path}") from exc
        if stat.S_ISLNK(info.st_mode):
            raise ValueError(f"{error_code}:SYMLINK:{current}")
    return candidate


def _verify_model_root_dir(model_root: str | Path) -> Path:
    """Verify model_root has no symlink ancestors/leaf and is a real directory."""
    canonical = _reject_symlink_ancestors(
        Path(model_root),
        error_code="EG2_MODEL_ROOT_INVALID",
        not_found_code="EG2_MODEL_ROOT_NOT_FOUND",
    )
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_DIRECTORY", 0)
    )
    try:
        fd = os.open(canonical, flags)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"EG2_MODEL_ROOT_NOT_FOUND:{model_root}") from exc
    except OSError as exc:
        raise ValueError(f"EG2_MODEL_ROOT_INVALID:{model_root}") from exc
    try:
        info = os.fstat(fd)
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"EG2_MODEL_ROOT_INVALID:{model_root}")
    finally:
        os.close(fd)
    return canonical


def _open_regular_file_nofollow(path: Path, *, error_code: str) -> tuple[int, os.stat_result]:
    """Open a regular file without following symlinks and without blocking on FIFOs."""
    canonical = _reject_symlink_ancestors(path, error_code=error_code)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(canonical, flags)
    except OSError as exc:
        if exc.errno == errno.ENOENT:
            raise FileNotFoundError(f"{error_code}:{path}") from exc
        raise ValueError(f"{error_code}:OPEN_FAILED:{path}") from exc
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError(f"{error_code}:NON_REGULAR_FILE:{path}")
    except BaseException:
        os.close(fd)
        raise
    return fd, info


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


def _sha256_file_with_stat(
    path: Path, *, error_code: str = "EG2_ARTIFACT_INVALID",
) -> tuple[str, tuple[int, int, int, int]]:
    fd, info = _open_regular_file_nofollow(path, error_code=error_code)
    h = hashlib.sha256()
    with os.fdopen(fd, "rb") as handle:
        while chunk := handle.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest(), _stat_identity(info)


def _read_regular_bytes_nofollow(path: Path, *, error_code: str) -> bytes:
    fd, _info = _open_regular_file_nofollow(path, error_code=error_code)
    with os.fdopen(fd, "rb") as handle:
        return handle.read()


def _sha256_file(path: Path) -> str:
    digest, _stat_id = _sha256_file_with_stat(path)
    return digest


def verify_eg2_model_bundle(
    model_root: str | Path,
    *,
    _allow_unpinned_digests_for_test: bool = False,
) -> VerifiedEG2ModelBundle:
    """Verify all required EG2 artifacts read-only and mint a sealed VerifiedEG2ModelBundle."""
    canonical_root = _verify_model_root_dir(model_root)
    inventory_records: list[dict[str, object]] = []
    artifact_stats: dict[str, tuple[int, int, int, int]] = {}
    all_pinned_matched = True
    weights_sha256 = ""
    processor_digest = ""

    for rel_path, expected_sha in EG2_REQUIRED_ARTIFACTS:
        target = canonical_root / rel_path
        try:
            observed_sha, stat_id = _sha256_file_with_stat(
                target, error_code=f"EG2_ARTIFACT_INVALID:{rel_path}",
            )
        except FileNotFoundError as exc:
            raise FileNotFoundError(f"EG2_ARTIFACT_MISSING:{rel_path}") from exc
        matched = expected_sha is not None and observed_sha == expected_sha
        if expected_sha is not None and not matched:
            if not _allow_unpinned_digests_for_test:
                raise ValueError(f"EG2_ARTIFACT_DIGEST_MISMATCH:{rel_path}")
            all_pinned_matched = False
        if rel_path == "model.safetensors":
            weights_sha256 = observed_sha
        elif rel_path == "processor_config.json":
            processor_digest = observed_sha
        artifact_stats[rel_path] = stat_id
        inventory_records.append(
            {
                "path": rel_path,
                "expected_sha256": expected_sha,
                "observed_sha256": observed_sha,
                "matched_prior_commitment": matched,
                "upstream_authenticity_established": False,
            }
        )

    inventory_sha256 = hashlib.sha256(
        canonical_json(inventory_records).encode("utf-8")
    ).hexdigest()
    return VerifiedEG2ModelBundle(
        model_root=canonical_root,
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        artifact_inventory_sha256=inventory_sha256,
        artifact_inventory=tuple(MappingProxyType(entry) for entry in inventory_records),
        artifact_stats=MappingProxyType(artifact_stats),
        pinned_digests_verified=all_pinned_matched,
        _seal=_EG2_MODEL_BUNDLE_SEAL,
    )


def verify_eg2_artifact_inventory(model_root: str | Path) -> list[dict[str, object]]:
    """Read-only SHA-256 inventory over all explicitly enumerated EG2 local artifacts."""
    return verify_eg2_model_bundle(model_root).inventory_records()


def _require_sealed_model_bundle(bundle: object) -> VerifiedEG2ModelBundle:
    if type(bundle) is not VerifiedEG2ModelBundle or bundle._seal is not _EG2_MODEL_BUNDLE_SEAL:
        raise ValueError("EG2_VERIFIED_MODEL_BUNDLE_INVALID")
    return bundle


def _matches_pinned_eg2_digests(
    weights_sha256: str,
    processor_digest: str,
    artifact_inventory_sha256: str | None,
) -> bool:
    from .eg2_candidate_identity import _PINNED_MODEL

    return (
        weights_sha256 == _PINNED_MODEL["weights_sha256"]
        and processor_digest == _PINNED_MODEL["processor_digest"]
        and artifact_inventory_sha256 == _PINNED_MODEL["model_inventory_sha256"]
    )


def _validate_verified_model_bundle(
    bundle: object,
    *,
    model_root: str | Path,
    weights_sha256: str,
    processor_digest: str,
    artifact_inventory_sha256: str | None,
    allow_unpinned_for_test: bool,
) -> Path:
    """Validate module seal, canonical root, and digest commitments of a VerifiedEG2ModelBundle."""
    verified = _require_sealed_model_bundle(bundle)
    if not verified.pinned_digests_verified and not allow_unpinned_for_test:
        raise ValueError("EG2_MODEL_BUNDLE_PINNED_DIGESTS_REQUIRED")
    canonical_root = _verify_model_root_dir(model_root)
    if canonical_root != verified.model_root:
        raise ValueError("EG2_MODEL_BUNDLE_ROOT_MISMATCH")
    if (
        allow_unpinned_for_test
        and not verified.pinned_digests_verified
        and _matches_pinned_eg2_digests(weights_sha256, processor_digest, artifact_inventory_sha256)
    ):
        return canonical_root
    if weights_sha256 != verified.weights_sha256:
        raise ValueError("EG2_MODEL_BUNDLE_WEIGHTS_MISMATCH")
    if processor_digest != verified.processor_digest:
        raise ValueError("EG2_MODEL_BUNDLE_PROCESSOR_MISMATCH")
    if artifact_inventory_sha256 is not None and artifact_inventory_sha256 != verified.artifact_inventory_sha256:
        raise ValueError("EG2_MODEL_BUNDLE_INVENTORY_MISMATCH")
    return canonical_root


def _reverify_model_bundle_after_load(bundle: VerifiedEG2ModelBundle) -> None:
    """Re-verify all required artifact stat identities and digests after SentenceTransformer construction."""
    canonical_root = _verify_model_root_dir(bundle.model_root)
    if canonical_root != bundle.model_root:
        raise ValueError("EG2_POSTLOAD_MODEL_ROOT_CHANGED")
    expected_by_path = {
        str(entry["path"]): str(entry["observed_sha256"])
        for entry in bundle.artifact_inventory
    }
    for rel_path, _ in EG2_REQUIRED_ARTIFACTS:
        target = canonical_root / rel_path
        observed_sha, observed_stat = _sha256_file_with_stat(
            target, error_code=f"EG2_POSTLOAD_ARTIFACT_INVALID:{rel_path}",
        )
        if observed_stat != bundle.artifact_stats.get(rel_path):
            raise ValueError(f"EG2_POSTLOAD_ARTIFACT_STAT_CHANGED:{rel_path}")
        if observed_sha != expected_by_path.get(rel_path):
            raise ValueError(f"EG2_POSTLOAD_ARTIFACT_DIGEST_CHANGED:{rel_path}")


def _verify_direct_modality_disk_configs(
    canonical_root: Path, direct_modality_identity: DirectModalityEG2Identity,
) -> None:
    """Read and verify direct-modality config, prompt, and tokenizer files without following symlinks."""
    config_raw = _read_regular_bytes_nofollow(
        canonical_root / "sentence_bert_config.json",
        error_code="EG2_DIRECT_MODALITY_CONFIG_INVALID",
    )
    sentence_config = json.loads(config_raw.decode("utf-8"))
    modality_config = sentence_config.get("modality_config")
    if not isinstance(modality_config, dict) or "message" not in modality_config:
        raise ValueError("EG2_DIRECT_MODALITY_CONFIG_INVALID")
    effective_config = {key: value for key, value in modality_config.items() if key != "message"}
    effective_digest = hashlib.sha256(json.dumps(
        effective_config, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")).hexdigest()
    if effective_digest != direct_modality_identity.effective_modality_config_sha256:
        raise ValueError("EG2_DIRECT_MODALITY_CONFIG_DIGEST_MISMATCH")

    st_config_raw = _read_regular_bytes_nofollow(
        canonical_root / "config_sentence_transformers.json",
        error_code="EG2_DIRECT_MODALITY_PROMPT_CONFIG_INVALID",
    )
    st_config = json.loads(st_config_raw.decode("utf-8"))
    prompts = st_config.get("prompts")
    if (not isinstance(prompts, dict)
            or prompts.get(direct_modality_identity.prompt_name) != direct_modality_identity.prompt_text):
        raise ValueError("EG2_DIRECT_MODALITY_PROMPT_MISMATCH")

    tokenizer_names = {
        "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json",
        "spiece.model", "tokenizer.model", "added_tokens.json",
    }
    tokenizer_entries: list[dict[str, str]] = []
    for dirpath, dirnames, filenames in os.walk(canonical_root, followlinks=False):
        dir_root = Path(dirpath)
        for dirname in dirnames:
            if stat.S_ISLNK(os.lstat(dir_root / dirname).st_mode):
                raise ValueError("EG2_DIRECT_MODALITY_TOKENIZER_INVALID")
        dirnames.sort()
        for filename in sorted(filenames):
            if filename not in tokenizer_names:
                continue
            target = dir_root / filename
            raw = _read_regular_bytes_nofollow(
                target, error_code="EG2_DIRECT_MODALITY_TOKENIZER_INVALID",
            )
            tokenizer_entries.append({
                "path": target.relative_to(canonical_root).as_posix(),
                "sha256": hashlib.sha256(raw).hexdigest(),
            })
    tokenizer_entries.sort(key=lambda item: item["path"])
    if not tokenizer_entries:
        raise ValueError("EG2_DIRECT_MODALITY_TOKENIZER_INVENTORY_MISSING")
    tokenizer_digest = hashlib.sha256(json.dumps(
        tokenizer_entries, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("utf-8")).hexdigest()
    if tokenizer_digest != direct_modality_identity.tokenizer_inventory_sha256:
        raise ValueError("EG2_DIRECT_MODALITY_TOKENIZER_DIGEST_MISMATCH")


def sample_local_mps_resources(
    start_monotonic: float, temp_root: Path, *, torch_module: object | None = None,
) -> EG2ResourceSnapshot:
    """Sample process RSS (bytes), MPS allocated/driver bytes, and temp disk bytes."""
    import time
    if torch_module is None:
        import torch
    else:
        torch = torch_module

    ru = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    peak_rss_bytes = int(ru) if os.uname().sysname == "Darwin" else int(ru) * 1024
    mps_alloc = int(torch.mps.current_allocated_memory()) if torch.backends.mps.is_available() else None
    mps_driver = int(torch.mps.driver_allocated_memory()) if torch.backends.mps.is_available() else None
    temp_bytes = sum(p.stat().st_size for p in temp_root.rglob("*") if p.is_file()) if temp_root.exists() else 0
    return EG2ResourceSnapshot(
        elapsed_seconds=max(0.0, float(time.monotonic() - start_monotonic)),
        peak_rss_bytes=peak_rss_bytes,
        mps_allocated_bytes=mps_alloc,
        mps_driver_bytes=mps_driver,
        temp_bytes=int(temp_bytes),
    )


@dataclass(frozen=True, slots=True)
class _AuthorizedInitialResourceGuard:
    """Closed limits captured from the validated library-search construction gate."""
    authority_sha256: str
    max_rss_bytes: int
    max_mps_driver_bytes: int
    max_temp_bytes: int

    def enforce(self, snapshot: EG2ResourceSnapshot, authority_sha256: str) -> None:
        if authority_sha256 != self.authority_sha256:
            raise ValueError("EG2_INITIAL_RESOURCE_AUTHORITY_MISMATCH")
        if type(snapshot) is not EG2ResourceSnapshot:
            raise ValueError("EG2_INITIAL_RESOURCE_LIMIT_EXCEEDED")
        elapsed = snapshot.elapsed_seconds
        if (type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < 0):
            raise ValueError("EG2_INITIAL_RESOURCE_LIMIT_EXCEEDED")
        allocated = snapshot.mps_allocated_bytes
        if allocated is not None and (type(allocated) is not int or allocated < 0):
            raise ValueError("EG2_INITIAL_RESOURCE_LIMIT_EXCEEDED")
        values = (snapshot.peak_rss_bytes, snapshot.mps_driver_bytes, snapshot.temp_bytes)
        limits = (self.max_rss_bytes, self.max_mps_driver_bytes, self.max_temp_bytes)
        if any(type(value) is not int or value < 0 or value > limit
               for value, limit in zip(values, limits, strict=True)):
            raise ValueError("EG2_INITIAL_RESOURCE_LIMIT_EXCEEDED")


def _validate_retention_count(num_frames_seq: object, expected_frames: int) -> int:
    """Validate integer-typed processor retention count across torch/numpy/sequence outputs."""
    from collections.abc import Sequence as Seq

    if num_frames_seq is None or isinstance(num_frames_seq, (str, bytes, bool)):
        raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
    if isinstance(num_frames_seq, np.ndarray):
        if (
            num_frames_seq.ndim != 1
            or num_frames_seq.shape != (1,)
            or not np.issubdtype(num_frames_seq.dtype, np.integer)
        ):
            raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
        val = int(num_frames_seq[0])
    elif hasattr(num_frames_seq, "detach") and hasattr(num_frames_seq, "ndim") and hasattr(num_frames_seq, "dtype"):
        if (
            num_frames_seq.ndim != 1
            or tuple(num_frames_seq.shape) != (1,)
            or num_frames_seq.is_floating_point()
            or num_frames_seq.is_complex()
            or str(num_frames_seq.dtype) == "torch.bool"
        ):
            raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
        val = int(num_frames_seq.reshape(-1)[0].item())
    elif isinstance(num_frames_seq, Seq):
        if len(num_frames_seq) != 1:
            raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
        elem = num_frames_seq[0]
        if isinstance(elem, bool) or not isinstance(elem, (int, np.integer)):
            raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
        val = int(elem)
    else:
        raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
    if val != expected_frames:
        raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
    return val


def _snapshot_expected_video_tensors(processor_output: Mapping[str, object], torch: object) -> dict[str, object]:
    """Detach expected processor tensors before model.encode can mutate them."""
    required = ("num_frames_per_video", "pixel_values_videos", "video_position_ids")
    snapshot: dict[str, object] = {}
    for name in required:
        value = processor_output.get(name)
        if not isinstance(value, torch.Tensor):
            raise ValueError("EG2_VIDEO_ENTRY_EXPECTED_TENSOR_MISSING:" + name)
        snapshot[name] = value.detach().clone()
    return snapshot


def _call_with_model_entry_capture(
    model: object, call: Callable[[], object], observations: list[dict[str, object]] | None,
    *, video_context: Mapping[str, object] | None = None,
) -> object:
    """Capture immutable tensor commitments immediately at the backbone boundary."""
    if observations is None:
        return call()
    import torch

    backbone = model[0].auto_model
    original_forward = backbone.forward

    def tensor_bytes(value: torch.Tensor) -> bytes:
        cpu_value = value.detach().to("cpu").contiguous().clone()
        return cpu_value.reshape(-1).view(torch.uint8).numpy().tobytes()

    def summarize(value: object) -> object:
        if isinstance(value, torch.Tensor):
            cpu = value.detach().to("cpu").contiguous().clone()
            raw = tensor_bytes(cpu)
            return {
                "shape": list(cpu.shape), "dtype": str(value.dtype),
                "device_at_entry": str(value.device), "sha256": hashlib.sha256(raw).hexdigest(),
                "row_sha256": [hashlib.sha256(tensor_bytes(cpu[i])).hexdigest()
                               for i in range(cpu.shape[0])] if cpu.ndim else [],
            }
        if isinstance(value, dict):
            return {str(key): summarize(item) for key, item in value.items()}
        if isinstance(value, (tuple, list)):
            return [summarize(item) for item in value]
        return {"type": type(value).__name__}

    def video_correspondence(args: tuple[object, ...], kwargs: dict[str, object]) -> dict[str, object]:
        if video_context is None:
            return {}
        import inspect

        try:
            bound = dict(inspect.signature(original_forward).bind_partial(*args, **kwargs).arguments)
        except (TypeError, ValueError) as exc:
            raise ValueError("EG2_VIDEO_ENTRY_ARGUMENT_BINDING_INVALID") from exc
        for name, value in tuple(bound.items()):
            if isinstance(value, Mapping):
                bound.update(value)
        expected = video_context.get("tensors")
        if not isinstance(expected, Mapping):
            raise ValueError("EG2_VIDEO_ENTRY_EXPECTED_TENSORS_MISSING")
        summaries: dict[str, object] = {}
        for name in ("num_frames_per_video", "pixel_values_videos", "video_position_ids"):
            expected_tensor = expected.get(name)
            observed_tensor = bound.get(name)
            if not isinstance(expected_tensor, torch.Tensor) or not isinstance(observed_tensor, torch.Tensor):
                raise ValueError("EG2_VIDEO_ENTRY_REQUIRED_TENSOR_MISSING:" + name)
            if tuple(expected_tensor.shape) != tuple(observed_tensor.shape):
                raise ValueError("EG2_VIDEO_ENTRY_SHAPE_MISMATCH:" + name)
            conversion: dict[str, str] | None = None
            if expected_tensor.dtype != observed_tensor.dtype:
                if (name == "pixel_values_videos" and expected_tensor.is_floating_point()
                        and observed_tensor.dtype in (torch.float16, torch.bfloat16, torch.float32)):
                    conversion = {"from": str(expected_tensor.dtype), "to": str(observed_tensor.dtype)}
                else:
                    raise ValueError("EG2_VIDEO_ENTRY_DTYPE_MISMATCH:" + name)
            expected_at_entry = expected_tensor.detach().to(device="cpu", dtype=observed_tensor.dtype).contiguous()
            observed_at_entry = observed_tensor.detach().to(device="cpu").contiguous()
            if not torch.equal(expected_at_entry, observed_at_entry):
                raise ValueError("EG2_VIDEO_ENTRY_ORDER_OR_VALUE_MISMATCH:" + name)
            summaries[name] = {
                "shape": list(observed_at_entry.shape),
                "expected_row_sha256": [hashlib.sha256(tensor_bytes(expected_at_entry[i])).hexdigest()
                                         for i in range(expected_at_entry.shape[0])] if expected_at_entry.ndim else [],
                "observed_row_sha256": [hashlib.sha256(tensor_bytes(observed_at_entry[i])).hexdigest()
                                         for i in range(observed_at_entry.shape[0])] if observed_at_entry.ndim else [],
                "dtype_conversion": conversion,
            }
        expected_counts = expected["num_frames_per_video"].detach().to("cpu").reshape(-1).tolist()
        observed_counts = bound["num_frames_per_video"].detach().to("cpu").reshape(-1).tolist()
        if expected_counts != observed_counts or observed_counts != [video_context.get("expected_frame_count")]:
            raise ValueError("EG2_VIDEO_ENTRY_FRAME_COUNT_MISMATCH")
        return {
            "window_fingerprint": video_context.get("window_fingerprint"),
            "expected_frame_count": video_context.get("expected_frame_count"),
            "observed_frame_counts": observed_counts,
            "tensors": summaries,
            "matched": True,
        }

    def observed_forward(*args: object, **kwargs: object) -> object:
        # Preserve positional and keyword channels independently: framework
        # versions may pass model inputs positionally, and omitting those would
        # make the entry-time commitment incomplete.
        captured = {"positional": summarize(args), "keyword": summarize(kwargs)}
        entry = {
            "scope": "model_entry_arguments",
            "argument_names": sorted(kwargs),
            "positional_argument_count": len(args),
            "arguments": captured,
        }
        if video_context is not None:
            try:
                entry["video_correspondence"] = video_correspondence(args, kwargs)
            except ValueError as exc:
                entry["video_correspondence"] = {
                    "window_fingerprint": video_context.get("window_fingerprint"),
                    "expected_frame_count": video_context.get("expected_frame_count"),
                    "matched": False,
                    "failure": str(exc),
                }
                observations.append(entry)
                raise
        observations.append(entry)
        return original_forward(*args, **kwargs)

    backbone.forward = observed_forward
    try:
        return call()
    finally:
        backbone.forward = original_forward


def load_controlled_local_eg2_runtime(
    *,
    model_root: str | Path,
    model_revision: str,
    weights_sha256: str,
    processor_digest: str,
    processor_observations_out: list[dict[str, object]],
    verified_model_bundle: VerifiedEG2ModelBundle,
    artifact_inventory_sha256: str | None = None,
    representation_version: str = "p13-v1",
    direct_modality_identity: DirectModalityEG2Identity | None = None,
    expected_profile_fingerprints: tuple[str, str] | None = None,
    precall_binding: object | None = None,
    expected_binding_digest: str | None = None,
    expected_binding_values: Mapping[str, object] | None = None,
    personal_local_gate: object | None = None,
    personal_local_search_gate: object | None = None,
    personal_local_library_search_gate: object | None = None,
    personal_local_application_identity: str | None = None,
    personal_local_application_version: str | None = None,
    personal_local_application_implementation_sha256: str | None = None,
    b12_qualification_binding: B12SyntheticQualificationPrecallBinding | None = None,
    model_entry_observations_out: list[dict[str, object]] | None = None,
    _sentence_transformer_cls: object | None = None,
    _torch_module: object | None = None,
    _offline_override_for_test: bool = False,
    _before_physical_load: Callable[[], object] | None = None,
    _after_physical_load: Callable[[], object] | None = None,
) -> tuple[CheckedRealEG2Runtime, CheckedRealEG2Runtime]:
    """Load ONE physical SentenceTransformer on MPS (bf16) and bind POINT + VIDEO_WINDOW runtimes."""
    _require_sealed_model_bundle(verified_model_bundle)
    if representation_version not in {"p13-v1", "direct-modality-v2"}:
        raise ValueError("REAL_EG2_REPRESENTATION_VERSION_INVALID")
    if b12_qualification_binding is not None:
        from .eg2_candidate_identity import B12SyntheticQualificationPrecallBinding
        if type(b12_qualification_binding) is not B12SyntheticQualificationPrecallBinding:
            raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:TYPE")
        if representation_version != "direct-modality-v2":
            raise ValueError("EG2_B12_QUALIFICATION_REQUIRES_DIRECT_MODALITY_V2")
        if (precall_binding is not None
                or personal_local_gate is not None
                or personal_local_search_gate is not None
                or personal_local_library_search_gate is not None):
            raise ValueError("EG2_B12_QUALIFICATION_AUTHORITY_COMBINATION_REFUSED")
    if personal_local_library_search_gate is not None:
        from .personal_local_library_session import PersonalLocalLibrarySearchConstructionGate
        if type(personal_local_library_search_gate) is not PersonalLocalLibrarySearchConstructionGate:
            raise ValueError("LIBRARY_SEARCH_GATE_INVALID")
        if representation_version != "direct-modality-v2":
            raise ValueError("LIBRARY_SEARCH_REQUIRES_DIRECT_MODALITY_V2")
        if (personal_local_gate is not None or personal_local_search_gate is not None
                or precall_binding is not None or b12_qualification_binding is not None):
            raise ValueError("EG2_LIBRARY_SEARCH_AUTHORITY_COMBINATION_REFUSED")
        if (_before_physical_load is not None or _after_physical_load is not None
                or expected_binding_digest is not None or expected_binding_values is not None):
            raise ValueError("EG2_LIBRARY_SEARCH_CALLBACK_OR_BINDING_OVERRIDE_REFUSED")
    if personal_local_search_gate is not None and representation_version != "direct-modality-v2":
        raise ValueError("EG2_PERSONAL_LOCAL_SEARCH_REQUIRES_DIRECT_MODALITY_V2")
    if personal_local_gate is not None and representation_version != "direct-modality-v2":
        raise ValueError("EG2_PERSONAL_LOCAL_REQUIRES_DIRECT_MODALITY_V2")
    if representation_version == "direct-modality-v2" and precall_binding is not None:
        from .eg2_candidate_identity import (
            OrdinaryV2BuildPrecallBinding, _current_ordinary_v2_build_loader_authority,
        )
        if type(precall_binding) is OrdinaryV2BuildPrecallBinding:
            loader_authority = _current_ordinary_v2_build_loader_authority()
            if loader_authority is None:
                raise ValueError("EG2_ORDINARY_BUILD_AUTHORITY_UNAVAILABLE")
            if loader_authority[2] and (
                not _offline_override_for_test or _sentence_transformer_cls is None or _torch_module is None
            ):
                raise ValueError("EG2_TEST_ONLY_BUILD_REQUIRES_EXPLICIT_CONSTRUCTOR_DOUBLES")
    if representation_version == "direct-modality-v2" and model_entry_observations_out is None:
        raise ValueError("EG2_MODEL_ENTRY_OBSERVER_REQUIRED")
    if personal_local_gate is not None and precall_binding is not None:
        raise ValueError("EG2_PERSONAL_LOCAL_STRICT_BINDING_COMBINATION_REFUSED")
    if personal_local_search_gate is not None and (personal_local_gate is not None or precall_binding is not None):
        raise ValueError("EG2_PERSONAL_LOCAL_SEARCH_STRICT_BINDING_COMBINATION_REFUSED")
    if not _offline_override_for_test and (
        os.environ.get("HF_HUB_OFFLINE") != "1" or os.environ.get("TRANSFORMERS_OFFLINE") != "1"
    ):
        raise RuntimeError("EG2_OFFLINE_ENV_REQUIRED")
    canonical_model_root = _validate_verified_model_bundle(
        verified_model_bundle,
        model_root=model_root,
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        artifact_inventory_sha256=artifact_inventory_sha256,
        allow_unpinned_for_test=bool(_offline_override_for_test and _sentence_transformer_cls is not None),
    )
    if _torch_module is None:
        import torch
    else:
        torch = _torch_module
    if _sentence_transformer_cls is None:
        from sentence_transformers import SentenceTransformer
    else:
        SentenceTransformer = _sentence_transformer_cls

    if representation_version == "direct-modality-v2":
        if type(direct_modality_identity) is not DirectModalityEG2Identity:
            raise ValueError("EG2_DIRECT_MODALITY_IDENTITY_REQUIRED")
        _verify_direct_modality_disk_configs(canonical_model_root, direct_modality_identity)
        profiles = _build_direct_modality_eg2_profiles(direct_modality_identity)
        if expected_profile_fingerprints != tuple(p.profile_fingerprint for p in profiles):
            raise ValueError("EG2_DIRECT_MODALITY_PROFILE_BINDING_MISMATCH")
        if personal_local_gate is not None:
            from .personal_local_video import PersonalLocalConstructionGate
            if type(personal_local_gate) is not PersonalLocalConstructionGate:
                raise ValueError("EG2_PERSONAL_LOCAL_GATE_INVALID")
            personal_local_gate.validate_loader_request(
                model_root=model_root, model_revision=model_revision, weights_sha256=weights_sha256,
                processor_digest=processor_digest, artifact_inventory_sha256=artifact_inventory_sha256,
                direct_modality_identity=direct_modality_identity,
                expected_profile_fingerprints=expected_profile_fingerprints,
                application_identity=personal_local_application_identity,
                application_version=personal_local_application_version,
                application_implementation_sha256=personal_local_application_implementation_sha256,
                runtime_implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                precall_binding=precall_binding,
            )
            previous_before_load = _before_physical_load

            def claim_personal_local_constructor() -> None:
                personal_local_gate.claim_constructor()
                if previous_before_load is not None:
                    previous_before_load()

            _before_physical_load = claim_personal_local_constructor
        if personal_local_search_gate is not None:
            from .personal_local_search import PersonalLocalSearchConstructionGate
            if type(personal_local_search_gate) is not PersonalLocalSearchConstructionGate:
                raise ValueError("EG2_PERSONAL_LOCAL_SEARCH_GATE_INVALID")
            personal_local_search_gate.validate_loader_request(
                direct_modality_identity=direct_modality_identity,
                expected_profile_fingerprints=expected_profile_fingerprints,
            )
            previous_before_load = _before_physical_load
            previous_after_load = _after_physical_load

            def claim_personal_local_search_constructor() -> None:
                personal_local_search_gate.claim_constructor()
                if previous_before_load is not None:
                    previous_before_load()

            def observe_personal_local_search_constructor() -> None:
                personal_local_search_gate.constructor_completed()
                if previous_after_load is not None:
                    previous_after_load()

            _before_physical_load = claim_personal_local_search_constructor
            _after_physical_load = observe_personal_local_search_constructor
        if personal_local_library_search_gate is not None:
            gate = personal_local_library_search_gate
            if gate.runtime_identity != direct_modality_identity.runtime_identity:
                raise ValueError("EG2_LIBRARY_SEARCH_RUNTIME_BINDING_MISMATCH")
            from .personal_local_library_search import (
                current_personal_local_library_implementation_sha256,
                current_personal_local_library_search_implementation_sha256,
            )
            if (gate.query_implementation_sha256
                    != current_personal_local_library_search_implementation_sha256()
                    or gate.library_implementation_sha256
                    != current_personal_local_library_implementation_sha256()):
                raise ValueError("EG2_LIBRARY_SEARCH_IMPLEMENTATION_MISMATCH")
            previous_before_load = _before_physical_load
            previous_after_load = _after_physical_load

            def claim_library_search_constructor() -> None:
                gate.claim_constructor()
                if previous_before_load is not None:
                    previous_before_load()

            def observe_library_search_constructor() -> None:
                gate.record_constructor_completion()
                if previous_after_load is not None:
                    previous_after_load()

            _before_physical_load = claim_library_search_constructor
            _after_physical_load = observe_library_search_constructor
        from .eg2_candidate_identity import (
            B12SyntheticQualificationPrecallBinding,
            EG2CandidatePrecallBinding,
            LocalV2ServingPrecallBinding,
            OrdinaryV2BuildPrecallBinding,
            _current_ordinary_v2_build_loader_authority,
            _validate_ordinary_v2_build_binding_for_test,
            consume_b12_synthetic_qualification_claim,
            validate_b12_synthetic_qualification_claim_ready,
            validate_local_v2_serving_binding,
            validate_ordinary_v2_build_binding,
            validate_trusted_precall_binding,
        )

        required_expected = dict(expected_binding_values or {})
        required_expected.update({
            "model_revision": model_revision,
            "weights_sha256": weights_sha256,
            "processor_digest": processor_digest,
            "model_inventory_sha256": artifact_inventory_sha256,
            "point_profile_fingerprint": profiles[0].profile_fingerprint,
            "video_profile_fingerprint": profiles[1].profile_fingerprint,
        })
        if type(precall_binding) is LocalV2ServingPrecallBinding:
            # The product-serving binding is a distinct closed commitment; it
            # cannot be reinterpreted as historical or pilot qualification.
            local_expected = dict(precall_binding.canonical_record())
            for name, value in required_expected.items():
                if local_expected.get(name) != value:
                    raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_MISMATCH")
            validate_local_v2_serving_binding(
                precall_binding,
                expected_digest=str(expected_binding_digest or ""),
                expected_values=local_expected,
            )
        elif type(precall_binding) is EG2CandidatePrecallBinding:
            validate_trusted_precall_binding(
                precall_binding,
                expected_digest=str(expected_binding_digest or ""),
                expected_values=required_expected,
                before_load=None,
            )
        elif type(precall_binding) is OrdinaryV2BuildPrecallBinding:
            authority = _current_ordinary_v2_build_loader_authority()
            if authority is None:
                raise ValueError("EG2_ORDINARY_BUILD_AUTHORITY_UNAVAILABLE")
            release, reservation, test_fixture = authority

            def validate_build_boundary() -> None:
                validate = (_validate_ordinary_v2_build_binding_for_test if test_fixture
                            else validate_ordinary_v2_build_binding)
                validate(
                    precall_binding,
                    expected_digest=str(expected_binding_digest or ""),
                    expected_values=required_expected,
                    release=release,
                    reservation=reservation,
                    now_utc=datetime.now(timezone.utc),
                )

            validate_build_boundary()
            before_physical_load_callback = _before_physical_load

            def validate_immediately_before_constructor() -> None:
                validate_build_boundary()
                from .ordinary_v2_build_authority import (
                    _claim_ordinary_v2_build_constructor_for_test,
                    claim_ordinary_v2_build_constructor,
                )
                claim = (_claim_ordinary_v2_build_constructor_for_test if test_fixture
                         else claim_ordinary_v2_build_constructor)
                claim(release, reservation, binding_sha256=precall_binding.sha256,
                      now_utc=datetime.now(timezone.utc))
                if before_physical_load_callback is not None:
                    before_physical_load_callback()

            _before_physical_load = validate_immediately_before_constructor
        elif type(b12_qualification_binding) is B12SyntheticQualificationPrecallBinding:
            def validate_b12_boundary() -> None:
                validate_b12_synthetic_qualification_claim_ready(
                    b12_qualification_binding,
                    expected_model_revision=model_revision,
                    expected_weights_sha256=weights_sha256,
                    expected_processor_digest=processor_digest,
                    expected_inventory_sha256=artifact_inventory_sha256,
                    expected_point_fingerprint=profiles[0].profile_fingerprint,
                    expected_video_fingerprint=profiles[1].profile_fingerprint,
                )

            validate_b12_boundary()
            before_physical_load_callback = _before_physical_load

            def consume_b12_immediately_before_constructor() -> None:
                validate_b12_boundary()
                if before_physical_load_callback is not None:
                    before_physical_load_callback()
                consume_b12_synthetic_qualification_claim(
                    b12_qualification_binding,
                    expected_model_revision=model_revision,
                    expected_weights_sha256=weights_sha256,
                    expected_processor_digest=processor_digest,
                    expected_inventory_sha256=artifact_inventory_sha256,
                    expected_point_fingerprint=profiles[0].profile_fingerprint,
                    expected_video_fingerprint=profiles[1].profile_fingerprint,
                )

            _before_physical_load = consume_b12_immediately_before_constructor
        elif (personal_local_gate is None and personal_local_search_gate is None
              and personal_local_library_search_gate is None):
            raise ValueError("EG2_PRECALL_BINDING_REQUIRED")
    elif direct_modality_identity is not None or expected_profile_fingerprints is not None:
        raise ValueError("EG2_LEGACY_PROFILE_OVERRIDE_REFUSED")

    controlled_resource_path = (
        personal_local_library_search_gate is not None
        or (representation_version == "direct-modality-v2" and precall_binding is not None
            and type(precall_binding).__name__ == "OrdinaryV2BuildPrecallBinding")
    )
    if controlled_resource_path:
        if not torch.backends.mps.is_available():
            raise RuntimeError("EG2_MPS_UNAVAILABLE")
        synchronize = getattr(getattr(torch, "mps", None), "synchronize", None)
        if not callable(synchronize):
            raise RuntimeError("EG2_MPS_SYNCHRONIZATION_UNAVAILABLE")
        synchronize()

    if personal_local_library_search_gate is not None:
        authorization = personal_local_library_search_gate._session.authorization.to_dict()
        resource_guard = _AuthorizedInitialResourceGuard(
            authority_sha256=personal_local_library_search_gate.authorization_sha256,
            max_rss_bytes=authorization["max_rss_bytes"],
            max_mps_driver_bytes=authorization["max_mps_driver_bytes"],
            max_temp_bytes=authorization["max_temp_bytes"],
        )
        sampler = sample_local_mps_resources
        snapshot = sampler(time.monotonic(), Path(tempfile.gettempdir()), torch_module=torch)
        resource_guard.enforce(snapshot, personal_local_library_search_gate.authorization_sha256)
    elif controlled_resource_path and precall_binding is not None:
        limits = expected_binding_values or {}
        resource_guard = _AuthorizedInitialResourceGuard(
            authority_sha256=str(expected_binding_digest),
            max_rss_bytes=int(limits["max_rss_bytes"]),
            max_mps_driver_bytes=int(limits["max_mps_driver_bytes"]),
            max_temp_bytes=int(limits["max_temp_bytes"]),
        )
        snapshot = sample_local_mps_resources(time.monotonic(), Path(tempfile.gettempdir()), torch_module=torch)
        resource_guard.enforce(snapshot, str(expected_binding_digest))

    if representation_version == "direct-modality-v2" and _before_physical_load is not None:
        _before_physical_load()
    model = SentenceTransformer(
        str(canonical_model_root),
        device="mps",
        local_files_only=True,
        model_kwargs={"torch_dtype": torch.bfloat16},
    )
    _reverify_model_bundle_after_load(verified_model_bundle)
    if representation_version == "direct-modality-v2" and _after_physical_load is not None:
        _after_physical_load()
    if representation_version == "direct-modality-v2":
        import copy

        module = model[0]
        modality_config = getattr(module, "modality_config", None)
        if not isinstance(modality_config, dict) or "message" not in modality_config:
            raise ValueError("EG2_DIRECT_MODALITY_CONFIG_INVALID")
        original_config = copy.deepcopy(modality_config)
        effective_config = {key: copy.deepcopy(value) for key, value in modality_config.items()
                            if key != "message"}
        module.modality_config = effective_config
        if modality_config != original_config or "message" in module.modality_config:
            raise ValueError("EG2_DIRECT_MODALITY_CONFIG_MUTATED")
    processor = model[0].processor

    def _l2_f32(arr: np.ndarray) -> np.ndarray:
        f32 = np.asarray(arr, dtype=np.float32)
        norms = np.linalg.norm(f32.astype(np.float64), axis=1, keepdims=True)
        norms = np.where(norms == 0.0, 1.0, norms)
        return (f32 / norms).astype(np.float32)

    def embed_texts(queries: Sequence[str]) -> np.ndarray:
        vecs = _call_with_model_entry_capture(model, lambda: model.encode_query(
            list(queries), prompt_name="Retrieval-query", convert_to_numpy=True,
            normalize_embeddings=False, show_progress_bar=False,
        ), model_entry_observations_out)
        return _l2_f32(vecs)

    def embed_images(images: Sequence[object]) -> np.ndarray:
        inputs = [{"image": img} for img in images]
        proc_out = processor(images=list(images), text=["<|image|>"] * len(images), return_tensors="pt")
        processor_observations_out.append(
            {
                "modality": "image",
                "configured_max_soft_tokens": 280,
                "observed_input_tokens": int(proc_out["input_ids"].shape[1]),
                "evidence_scope": "preflight",
            }
        )
        vecs = _call_with_model_entry_capture(model, lambda: model.encode(
            inputs, prompt_name=None, convert_to_numpy=True,
            normalize_embeddings=False, show_progress_bar=False,
        ), model_entry_observations_out)
        return _l2_f32(vecs)

    def encode_video_windows(windows: Sequence[OrderedVideoWindow]) -> VideoEmbeddingBatch:
        from collections.abc import Mapping

        vectors_out: list[np.ndarray] = []
        receipts: list[ProcessorReceipt] = []
        for w in windows:
            frames = [f.payload for f in w.frames]
            options = {
                "do_sample_frames": False,
                "max_frames": len(frames),
                "max_soft_tokens": 140,
                "add_timestamps": False,
            }
            proc_out = processor(
                videos=[frames],
                text=["<|video|>"],
                do_sample_frames=False,
                add_timestamps=False,
                max_frames=len(frames),
                max_soft_tokens=140,
                return_tensors="pt",
            )
            if not isinstance(proc_out, Mapping):
                raise ValueError("EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID")
            measured_retained = _validate_retention_count(
                proc_out.get("num_frames_per_video"),
                len(frames),
            )
            expected_video_tensors = (
                _snapshot_expected_video_tensors(proc_out, torch)
                if representation_version == "direct-modality-v2" else None
            )
            processor_observations_out.append(
                {
                    "modality": "video",
                    "window_fingerprint": ordered_video_window_fingerprint(w),
                    "configured_soft_tokens": 140,
                    "configured_max_frames": len(frames),
                    "input_frames": len(frames),
                    "measured_num_frames_per_video": measured_retained,
                    "observed_input_tokens": int(proc_out["input_ids"].shape[1]),
                    "evidence_scope": "preflight",
                }
            )
            receipts.append(
                ProcessorReceipt(
                    window_fingerprint=ordered_video_window_fingerprint(w),
                    frame_ids=tuple(f.frame_id for f in w.frames),
                    decoded_input_sha256s=tuple(f.decoded_input_sha256 for f in w.frames),
                    retained_frame_count=measured_retained,
                    output_frame_ids=None,
                    evidence_scope="preflight",
                    processor_tensor_sha256=None,
                    model_consumed_tensor_sha256=None,
                )
            )
            obs_start = len(model_entry_observations_out) if model_entry_observations_out is not None else 0
            raw_vec = _call_with_model_entry_capture(model, lambda: model.encode(
                [{"video": frames}], processing_kwargs={"video": options},
                prompt_name=None, convert_to_numpy=True,
                normalize_embeddings=False, show_progress_bar=False,
            ), model_entry_observations_out, video_context=({
                "window_fingerprint": ordered_video_window_fingerprint(w),
                "expected_frame_count": len(frames),
                "tensors": expected_video_tensors,
            } if expected_video_tensors is not None else None))
            if expected_video_tensors is not None and model_entry_observations_out is not None:
                video_entries = [entry for entry in model_entry_observations_out[obs_start:]
                                 if "video_correspondence" in entry]
                if len(video_entries) != 1 or video_entries[0]["video_correspondence"].get("matched") is not True:
                    raise ValueError("EG2_VIDEO_ENTRY_OBSERVATION_AMBIGUOUS")
            vectors_out.append(_l2_f32(raw_vec)[0])
        return VideoEmbeddingBatch(vectors=np.stack(vectors_out, axis=0), receipts=tuple(receipts))

    if representation_version == "direct-modality-v2":
        point_profile, video_profile = _build_direct_modality_eg2_profiles(direct_modality_identity)
    else:
        point_profile, video_profile = _build_real_eg2_profiles(
            model_revision=model_revision,
            weights_sha256=weights_sha256,
            processor_digest=processor_digest,
            artifact_inventory_sha256=artifact_inventory_sha256,
        )
    is_test = bool(_sentence_transformer_cls is not None or _torch_module is not None or _offline_override_for_test)
    point_rt = _bind_controlled_real_eg2_runtime(
        profile=point_profile,
        text_encoder=embed_texts,
        video_encoder=encode_video_windows,
        image_encoder=embed_images,
        is_test_double=is_test,
    )
    video_rt = _bind_controlled_real_eg2_runtime(
        profile=video_profile,
        text_encoder=embed_texts,
        video_encoder=encode_video_windows,
        image_encoder=None,
        is_test_double=is_test,
    )
    return point_rt, video_rt


def load_controlled_local_eg2_v2_runtime(
    *,
    startup_config: object,
    technical_identity: object,
    grant: object,
    precall_binding: object,
    reservation: object,
    _sentence_transformer_cls: object | None = None,
    _torch_module: object | None = None,
    _offline_override_for_test: bool = False,
) -> tuple[CheckedRealEG2Runtime, CheckedRealEG2Runtime]:
    """Construct the pinned direct-modality V2 runtime through serving authority."""
    import json
    import stat
    from datetime import datetime, timezone
    from . import local_v2_authority as authority
    from .eg2_candidate_identity import LocalV2ServingPrecallBinding, _PINNED_MODEL, _canonical_json
    from .pilot_runtime import VerifiedEG2TechnicalIdentity, _EG2_TECHNICAL_IDENTITY_SEAL

    if type(startup_config) is not authority.LocalV2StartupConfig or startup_config._seal is not authority._TRUST_SEAL:
        raise ValueError("EG2_LOCAL_V2_STARTUP_CONFIG_UNVERIFIED")
    if (type(technical_identity) is not VerifiedEG2TechnicalIdentity
            or technical_identity._seal is not _EG2_TECHNICAL_IDENTITY_SEAL):
        raise ValueError("EG2_LOCAL_V2_TECHNICAL_IDENTITY_UNVERIFIED")
    authority.require_production_local_v2_grant(grant)
    if datetime.now(timezone.utc) >= grant.trust_valid_until:
        raise ValueError("EG2_LOCAL_V2_TRUST_STATUS_EXPIRED")
    if (type(precall_binding) is not LocalV2ServingPrecallBinding
            or type(reservation) is not authority.LocalV2ConstructionReservation
            or reservation._seal is not authority._GRANT_SEAL):
        raise ValueError("EG2_LOCAL_V2_CONSTRUCTION_AUTHORITY_INVALID")

    record = precall_binding.canonical_record()
    scope = grant.payload.scope
    profiles = technical_identity.profiles
    if (len(profiles) != 2 or any(not isinstance(p, RealEG2Profile) for p in profiles)
            or profiles[0].representation_kind != "POINT"
            or profiles[1].representation_kind != "VIDEO_WINDOW"):
        raise ValueError("EG2_LOCAL_V2_TECHNICAL_PROFILES_INVALID")
    identity = profiles[0].representation_identity
    if type(identity) is not DirectModalityEG2Identity or profiles[1].representation_identity != identity:
        raise ValueError("EG2_LOCAL_V2_DIRECT_MODALITY_IDENTITY_REQUIRED")
    point_profile, video_profile = _build_direct_modality_eg2_profiles(identity)
    profile_fingerprints = (point_profile.profile_fingerprint, video_profile.profile_fingerprint)
    if profile_fingerprints != (record["point_profile_fingerprint"], record["video_profile_fingerprint"]):
        raise ValueError("EG2_LOCAL_V2_PROFILE_BINDING_MISMATCH")

    runtime_values = {
        "model_root": str(startup_config.model_root),
        "runtime_identity": identity.runtime_identity,
        "model_revision": identity.model_revision,
        "model_inventory_sha256": startup_config.model_inventory_sha256,
        "weights_sha256": identity.weights_sha256,
        "processor_digest": identity.processor_digest,
        "runtime_lock_sha256": identity.runtime_lock_sha256,
        "package_set_sha256": identity.package_set_sha256,
        "effective_modality_config_sha256": identity.effective_modality_config_sha256,
    }
    pinned_identity_fields = (
        "model_root", "runtime_identity", "model_revision", "model_inventory_sha256",
        "weights_sha256", "processor_digest", "runtime_lock_sha256", "package_set_sha256",
    )
    if (any(record.get(name) != value for name, value in runtime_values.items())
            or any(name not in _PINNED_MODEL or runtime_values[name] != _PINNED_MODEL[name]
                   for name in pinned_identity_fields)
            or startup_config.runtime_identity_sha256 != identity.runtime_identity):
        raise ValueError("EG2_LOCAL_V2_RUNTIME_COMMITMENT_MISMATCH")
    if (record["application_commit"] != scope.application_commit
            or record["application_tree"] != scope.application_tree
            or record["application_implementation_digests"] != dict(scope.implementation_digests)
            or record["model_revision"] != scope.model_revision
            or record["model_inventory_sha256"] != scope.model_inventory_sha256
            or record["weights_sha256"] != scope.weights_sha256
            or record["processor_digest"] != scope.processor_digest
            or record["runtime_lock_sha256"] != scope.runtime_lock_sha256
            or record["package_set_sha256"] != scope.package_set_sha256
            or record["effective_modality_config_sha256"] != scope.effective_modality_config_sha256
            or record["point_profile_fingerprint"] != scope.point_profile_fingerprint
            or record["video_profile_fingerprint"] != scope.video_profile_fingerprint
            or str(startup_config.reservation_root) != record["reservation_root"]
            or startup_config.reservation_root_sha256 != record["reservation_root_sha256"]):
        raise ValueError("EG2_LOCAL_V2_GRANT_BINDING_MISMATCH")
    if (reservation.grant_sha256 != grant.grant_sha256
            or reservation.session_namespace != scope.session_namespace):
        raise ValueError("EG2_LOCAL_V2_RESERVATION_MISMATCH")
    if (startup_config.serving_binding_sha256 != precall_binding.sha256
            or startup_config.grant_sha256 != grant.grant_sha256
            or startup_config.trust_config_sha256 != grant.trust_config_sha256
            or startup_config.trust_status_sha256 != grant.status_sha256
            or startup_config.qualification_receipt_sha256 != record["qualification_receipt_sha256"]
            or startup_config.historical_binding_sha256 != record["historical_binding_sha256"]):
        raise ValueError("EG2_LOCAL_V2_STARTUP_BINDING_MISMATCH")

    verified_bundle = verify_eg2_model_bundle(startup_config.model_root)
    if verified_bundle.artifact_inventory_sha256 != startup_config.model_inventory_sha256:
        raise ValueError("EG2_LOCAL_V2_MODEL_INVENTORY_MISMATCH")

    reservation_path = startup_config.reservation_root / f"{reservation.reservation_id}.json"
    try:
        fd = os.open(reservation_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise ValueError("EG2_LOCAL_V2_RESERVATION_RECORD_UNAVAILABLE") from exc
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("EG2_LOCAL_V2_RESERVATION_RECORD_INVALID")
        reservation_record = json.loads(stream.read().decode("utf-8", "strict"))
    if (reservation_record.get("reservation_id") != reservation.reservation_id
            or reservation_record.get("grant_sha256") != grant.grant_sha256
            or reservation_record.get("session_namespace") != scope.session_namespace
            or reservation_record.get("application_commit") != scope.application_commit
            or reservation_record.get("application_tree") != scope.application_tree):
        raise ValueError("EG2_LOCAL_V2_RESERVATION_RECORD_MISMATCH")

    def claim_constructor_boundary() -> None:
        payload = _canonical_json({
            "schema_id": "vip07.local_v2_constructor_claim.v1",
            "reservation_id": reservation.reservation_id,
            "grant_sha256": grant.grant_sha256,
            "binding_sha256": precall_binding.sha256,
        }).encode("utf-8")
        claim_path = startup_config.reservation_root / f"{reservation.reservation_id}.constructing"
        try:
            claim_fd = os.open(
                claim_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600,
            )
        except FileExistsError as exc:
            raise ValueError("EG2_LOCAL_V2_CONSTRUCTOR_ALREADY_CLAIMED") from exc
        with os.fdopen(claim_fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())

    processor_observations: list[dict[str, object]] = []
    model_entry_observations: list[dict[str, object]] = []
    return load_controlled_local_eg2_runtime(
        model_root=startup_config.model_root,
        model_revision=identity.model_revision,
        weights_sha256=identity.weights_sha256,
        processor_digest=identity.processor_digest,
        processor_observations_out=processor_observations,
        verified_model_bundle=verified_bundle,
        artifact_inventory_sha256=startup_config.model_inventory_sha256,
        representation_version="direct-modality-v2",
        direct_modality_identity=identity,
        expected_profile_fingerprints=profile_fingerprints,
        precall_binding=precall_binding,
        expected_binding_digest=startup_config.serving_binding_sha256,
        expected_binding_values=record,
        model_entry_observations_out=model_entry_observations,
        _sentence_transformer_cls=_sentence_transformer_cls,
        _torch_module=_torch_module,
        _offline_override_for_test=_offline_override_for_test,
        _before_physical_load=claim_constructor_boundary,
    )


def _build_direct_modality_eg2_profiles(
    identity: DirectModalityEG2Identity,
) -> tuple[RealEG2Profile, RealEG2Profile]:
    """Construct the explicit direct-modality v2 POINT and VIDEO_WINDOW pair."""
    if type(identity) is not DirectModalityEG2Identity:
        raise ValueError("EG2_DIRECT_MODALITY_IDENTITY_REQUIRED")
    base = identity.canonical_record()
    point_id = DirectModalityEG2Identity(**{
        **base,
        "representation_id": "vip07-real-eg2-point-direct-modality-v2",
        "representation_version": 2,
        "capability_kind": "POINT",
        "encoder_contract_id": "vip07-real-eg2-point-direct-modality-contract-v2",
        "preprocessing_policy_id": "vip07-real-eg2-point-direct-modality-preprocessing-v2",
    })
    video_id = DirectModalityEG2Identity(**{
        **base,
        "representation_id": "vip07-real-eg2-video-direct-modality-v2",
        "representation_version": 2,
        "capability_kind": "VIDEO_WINDOW",
        "encoder_contract_id": "vip07-real-eg2-video-direct-modality-contract-v2",
        "preprocessing_policy_id": "vip07-real-eg2-video-direct-modality-preprocessing-v2",
    })
    common = {
        "model_identity": "google/embeddinggemma-2",
        "model_revision": identity.model_revision,
        "weights_sha256": identity.weights_sha256,
        "processor_digest": identity.processor_digest,
        "processor_identity": identity.processor_identity,
        "prompt_name": identity.prompt_name,
        "document_prompt_name": None,
        "artifact_inventory_sha256": identity.model_inventory_sha256,
        "runtime_identity": identity.runtime_identity,
    }
    point = RealEG2Profile(
        **common,
        profile_id=point_id.representation_id,
        encoder_contract_id=point_id.encoder_contract_id,
        preprocessing_id=point_id.preprocessing_policy_id,
        representation_kind="POINT",
        representation_identity=point_id,
        sampling_policy_id="real-eg2-direct-sampling-v2",
        sampling_policy_version=2,
        window_construction_id="real-eg2-direct-window-v2",
        stream_selection_policy_id="real-eg2-direct-stream-v2",
    )
    video = RealEG2Profile(
        **common,
        profile_id=video_id.representation_id,
        encoder_contract_id=video_id.encoder_contract_id,
        preprocessing_id=video_id.preprocessing_policy_id,
        representation_kind="VIDEO_WINDOW",
        representation_identity=video_id,
        sampling_policy_id="real-eg2-direct-sampling-v2",
        sampling_policy_version=2,
        window_construction_id="real-eg2-direct-window-v2",
        stream_selection_policy_id="real-eg2-direct-stream-v2",
    )
    return point, video


PINNED_EG2_MODEL_REVISION = "f9972ac22e696a105c482202646979e33e4b5a1e"


def _build_real_eg2_profiles(
    *,
    model_revision: str,
    weights_sha256: str,
    processor_digest: str,
    artifact_inventory_sha256: str | None,
) -> tuple[RealEG2Profile, RealEG2Profile]:
    """Construct the canonical POINT and VIDEO_WINDOW RealEG2Profile pair."""
    point_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-point-v1",
        model_identity="google/embeddinggemma-2",
        model_revision=model_revision,
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-point-contract-v1",
        preprocessing_id="vip07-real-eg2-image-224-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256=artifact_inventory_sha256,
        representation_kind="POINT",
    )
    video_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-video-v1",
        model_identity="google/embeddinggemma-2",
        model_revision=model_revision,
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-video-contract-v1",
        preprocessing_id="vip07-real-eg2-video-140t-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256=artifact_inventory_sha256,
        representation_kind="VIDEO_WINDOW",
    )
    return point_profile, video_profile


@dataclass(frozen=True)
class RealEG2SessionBundle:
    """Process-local EG2 runtime bundle binding ONE model load to POINT + VIDEO_WINDOW."""

    model_root: Path
    receipt_path: Path
    expected_receipt_sha256: str
    campaign_id: str
    artifact_inventory_sha256: str
    point_runtime: CheckedRealEG2Runtime
    video_runtime: CheckedRealEG2Runtime
    point_admission: AdmissionDecision
    video_admission: AdmissionDecision
    processor_observations: tuple[dict[str, object], ...]
    model_load_count: int = 1
    is_test_double: bool = True

    @property
    def point_semantic_space(self) -> SemanticSpace:
        return semantic_space_for_real_eg2_profile(self.point_runtime.profile)

    def point_local_runtime(self) -> CheckedLocalSemanticRuntime:
        return real_eg2_point_local_runtime(self.point_runtime)


def load_real_eg2_session_bundle(
    *,
    model_root: str | Path,
    receipt_path: str | Path,
    expected_receipt_sha256: str,
    model_revision: str = PINNED_EG2_MODEL_REVISION,
    _sentence_transformer_cls: object | None = None,
    _torch_module: object | None = None,
    _offline_override_for_test: bool = False,
) -> RealEG2SessionBundle:
    """Validate receipt & artifact inventory, load ONE EG2 model, and bind both representations."""
    if (
        not isinstance(expected_receipt_sha256, str)
        or len(expected_receipt_sha256) != 64
        or any(ch not in "0123456789abcdef" for ch in expected_receipt_sha256)
    ):
        raise ValueError("REAL_EG2_EXPECTED_RECEIPT_SHA256_INVALID")

    root = Path(model_root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("REAL_EG2_MODEL_ROOT_INVALID")
    resolved_root = root.resolve()

    rpath = Path(receipt_path)
    if rpath.is_symlink() or not rpath.is_file():
        raise ValueError("REAL_EG2_RECEIPT_PATH_INVALID")
    resolved_receipt = rpath.resolve()
    receipt = json.loads(resolved_receipt.read_text(encoding="utf-8"))
    if not isinstance(receipt, dict):
        raise ValueError("REAL_EG2_RECEIPT_INVALID")
    observed_receipt_sha256 = hashlib.sha256(canonical_json(receipt).encode("utf-8")).hexdigest()
    if observed_receipt_sha256 != expected_receipt_sha256:
        raise ValueError("REAL_EG2_RECEIPT_DIGEST_MISMATCH")

    campaign_id = receipt.get("campaign_id")
    if not isinstance(campaign_id, str) or not campaign_id.strip():
        raise ValueError("REAL_EG2_RECEIPT_CAMPAIGN_ID_INVALID")

    is_double_hint = bool(
        _sentence_transformer_cls is not None or _torch_module is not None or _offline_override_for_test
    )
    verified_bundle = verify_eg2_model_bundle(
        resolved_root, _allow_unpinned_digests_for_test=is_double_hint,
    )
    inventory_sha256 = verified_bundle.artifact_inventory_sha256
    weights_sha256 = verified_bundle.weights_sha256
    processor_digest = verified_bundle.processor_digest
    if len(weights_sha256) != 64 or len(processor_digest) != 64:
        raise ValueError("REAL_EG2_ARTIFACT_INVENTORY_INVALID")

    # PA-F03: Reconstruct expected profiles and verify both commitments BEFORE loading weights.
    expected_point_profile, expected_video_profile = _build_real_eg2_profiles(
        model_revision=model_revision,
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        artifact_inventory_sha256=inventory_sha256,
    )
    point_admission = decide_real_eg2_representation_admission(
        RealEG2RepresentationEvidence(
            profile=expected_point_profile,
            expected_profile_fingerprint=expected_point_profile.profile_fingerprint,
            expected_campaign_id=campaign_id,
            expected_receipt_sha256=expected_receipt_sha256,
            qualification_receipt=receipt,
            is_test_double=False,
        )
    )
    video_admission = decide_real_eg2_representation_admission(
        RealEG2RepresentationEvidence(
            profile=expected_video_profile,
            expected_profile_fingerprint=expected_video_profile.profile_fingerprint,
            expected_campaign_id=campaign_id,
            expected_receipt_sha256=expected_receipt_sha256,
            qualification_receipt=receipt,
            is_test_double=False,
        )
    )
    if (
        point_admission.disposition != AdmissionDisposition.VERIFIED_REUSE
        or video_admission.disposition != AdmissionDisposition.VERIFIED_REUSE
    ):
        raise RuntimeError(
            f"REAL_EG2_PRELOAD_ADMISSION_REFUSED:{point_admission.reason}:{video_admission.reason}"
        )

    tracker = _create_stage_c_child_tracker(is_double=is_double_hint, torch_module=_torch_module)
    if tracker is not None:
        tracker.record_and_enforce("pre_load", 1, set_model_load=True)

    observations: list[dict[str, object]] = []
    try:
        point_rt, video_rt = load_controlled_local_eg2_runtime(
            model_root=resolved_root,
            model_revision=model_revision,
            weights_sha256=weights_sha256,
            processor_digest=processor_digest,
            processor_observations_out=observations,
            verified_model_bundle=verified_bundle,
            artifact_inventory_sha256=inventory_sha256,
            _sentence_transformer_cls=_sentence_transformer_cls,
            _torch_module=_torch_module,
            _offline_override_for_test=_offline_override_for_test,
        )
    except Exception as exc:
        if tracker is not None:
            tracker.latch_failure(str(exc))
        raise
    is_double = bool(point_rt.is_test_double or video_rt.is_test_double)
    if is_double:
        point_admission = decide_real_eg2_representation_admission(
            RealEG2RepresentationEvidence(
                profile=point_rt.profile,
                expected_profile_fingerprint=point_rt.profile.profile_fingerprint,
                expected_campaign_id=campaign_id,
                expected_receipt_sha256=expected_receipt_sha256,
                qualification_receipt=receipt,
                is_test_double=True,
            )
        )
        video_admission = decide_real_eg2_representation_admission(
            RealEG2RepresentationEvidence(
                profile=video_rt.profile,
                expected_profile_fingerprint=video_rt.profile.profile_fingerprint,
                expected_campaign_id=campaign_id,
                expected_receipt_sha256=expected_receipt_sha256,
                qualification_receipt=receipt,
                is_test_double=True,
            )
        )
    if tracker is not None:
        tracker.record_and_enforce("post_load", 0)
        wrapped_point_rt, wrapped_video_rt = tracker.wrap_runtimes(point_rt, video_rt)
    else:
        wrapped_point_rt, wrapped_video_rt = point_rt, video_rt
    return RealEG2SessionBundle(
        model_root=resolved_root,
        receipt_path=resolved_receipt,
        expected_receipt_sha256=expected_receipt_sha256,
        campaign_id=campaign_id,
        artifact_inventory_sha256=inventory_sha256,
        point_runtime=wrapped_point_rt,
        video_runtime=wrapped_video_rt,
        point_admission=point_admission,
        video_admission=video_admission,
        processor_observations=tuple(observations),
        model_load_count=1,
        is_test_double=is_double,
    )


def _sample_child_resource_snapshot(
    *, started_monotonic: float, torch_module: object | None, temp_root: Path | None
) -> EG2ResourceSnapshot:
    usage = resource.getrusage(resource.RUSAGE_SELF)
    rss_bytes = int(usage.ru_maxrss if sys.platform == "darwin" else usage.ru_maxrss * 1024)
    mps_alloc = None
    mps_driver = None
    if torch_module is not None and hasattr(torch_module, "mps"):
        if hasattr(torch_module.mps, "current_allocated_memory"):
            mps_alloc = int(torch_module.mps.current_allocated_memory())
        if hasattr(torch_module.mps, "driver_allocated_memory"):
            mps_driver = int(torch_module.mps.driver_allocated_memory())
    temp_bytes = 0
    if temp_root is not None and temp_root.exists():
        temp_bytes = sum(p.stat().st_size for p in temp_root.rglob("*") if p.is_file())
    return EG2ResourceSnapshot(
        elapsed_seconds=max(time.monotonic() - started_monotonic, 1e-6),
        peak_rss_bytes=rss_bytes,
        mps_allocated_bytes=mps_alloc,
        mps_driver_bytes=mps_driver,
        temp_bytes=temp_bytes,
    )


class _StageCChildTracker:
    """Preventive child-process resource & operation tracker with immediate threshold stop."""

    def __init__(self, *, telemetry_out: Path, limits: dict[str, object], is_double: bool, torch_module: object | None) -> None:
        self.telemetry_out = telemetry_out
        self.is_double = is_double
        if torch_module is None and not is_double:
            import torch as torch_module
        self.torch_module = torch_module
        self.max_text = int(limits.get("max_text_inputs", 16))
        self.max_image = int(limits.get("max_image_inputs", 2))
        self.max_video = int(limits.get("max_video_inputs", 2))
        self.max_rss = int(limits.get("max_rss_bytes", 6 * 1024**3))
        self.max_mps = int(limits.get("max_mps_driver_bytes", 8 * 1024**3))
        self.max_disk = int(limits.get("max_temp_disk_bytes", 64 * 1024**2))
        temp_root_env = limits.get("temp_root")
        self.temp_root = Path(str(temp_root_env)) if temp_root_env else None
        self.t0 = time.monotonic()
        self.state: dict[str, object] = {
            "model_loads": 0,
            "image_inputs": 0,
            "video_inputs": 0,
            "text_inputs": 0,
            "is_test_double": bool(is_double),
            "terminal_stopped": False,
            "stop_reason": None,
            "operations": [],
            "resource_snapshots": [],
            "peak_rss_bytes": 0,
            "peak_mps_driver_bytes": None if not is_double else 0,
        }

    def _flush(self) -> None:
        self.telemetry_out.parent.mkdir(parents=True, exist_ok=True)
        self.telemetry_out.write_text(json.dumps(self.state, sort_keys=True), encoding="utf-8")

    def latch_failure(self, reason: str) -> None:
        self.state["terminal_stopped"] = True
        self.state["stop_reason"] = reason
        self._flush()

    def record_and_enforce(self, op: str, count: int, *, set_model_load: bool = False) -> None:
        if self.state["terminal_stopped"]:
            raise RuntimeError(f"STAGE_C_CHILD_TERMINATED:{self.state['stop_reason']}")
        if set_model_load:
            self.state["model_loads"] = 1
        snap = _sample_child_resource_snapshot(
            started_monotonic=self.t0, torch_module=self.torch_module, temp_root=self.temp_root
        )
        if not self.is_double and (snap.mps_driver_bytes is None or snap.mps_driver_bytes < 0):
            self.latch_failure("STAGE_C_MPS_OBSERVATION_MISSING")
            raise RuntimeError("STAGE_C_MPS_OBSERVATION_MISSING")
        self.state["peak_rss_bytes"] = max(int(self.state["peak_rss_bytes"]), snap.peak_rss_bytes)
        if snap.mps_driver_bytes is not None:
            prev = self.state["peak_mps_driver_bytes"]
            self.state["peak_mps_driver_bytes"] = (
                snap.mps_driver_bytes if prev is None else max(int(prev), snap.mps_driver_bytes)
            )
        self.state["operations"].append({"operation": op, "unit_count": count})
        self.state["resource_snapshots"].append(
            {
                "elapsed_seconds": snap.elapsed_seconds,
                "peak_rss_bytes": snap.peak_rss_bytes,
                "mps_allocated_bytes": snap.mps_allocated_bytes,
                "mps_driver_bytes": snap.mps_driver_bytes if snap.mps_driver_bytes is not None else 0,
                "temp_bytes": snap.temp_bytes,
            }
        )
        if snap.peak_rss_bytes > self.max_rss:
            self.latch_failure(f"STAGE_C_RSS_LIMIT_EXCEEDED:{snap.peak_rss_bytes}")
            raise RuntimeError(str(self.state["stop_reason"]))
        if snap.mps_driver_bytes is not None and snap.mps_driver_bytes > self.max_mps:
            self.latch_failure(f"STAGE_C_MPS_DRIVER_LIMIT_EXCEEDED:{snap.mps_driver_bytes}")
            raise RuntimeError(str(self.state["stop_reason"]))
        if snap.temp_bytes > self.max_disk:
            self.latch_failure(f"STAGE_C_TEMP_DISK_LIMIT_EXCEEDED:{snap.temp_bytes}")
            raise RuntimeError(str(self.state["stop_reason"]))
        self._flush()

    def wrap_runtimes(
        self, point_rt: CheckedRealEG2Runtime, video_rt: CheckedRealEG2Runtime
    ) -> tuple[CheckedRealEG2Runtime, CheckedRealEG2Runtime]:
        orig_text = point_rt.text_encoder
        orig_image = point_rt.image_encoder
        orig_video = video_rt.video_encoder

        def _tracked_text(queries: Sequence[str]) -> np.ndarray:
            items = list(queries)
            if int(self.state["text_inputs"]) + len(items) > self.max_text:
                self.latch_failure("STAGE_C_CHILD_TEXT_ALLOWANCE_EXCEEDED")
                raise RuntimeError("STAGE_C_CHILD_TEXT_ALLOWANCE_EXCEEDED")
            self.state["text_inputs"] = int(self.state["text_inputs"]) + len(items)
            self.record_and_enforce("pre_text", len(items))
            try:
                out = orig_text(items)
            except Exception as exc:
                self.latch_failure(str(exc))
                raise
            self.record_and_enforce("text", len(items))
            return out

        def _tracked_image(images: Sequence[object]) -> np.ndarray:
            items = list(images)
            if int(self.state["image_inputs"]) + len(items) > self.max_image:
                self.latch_failure("STAGE_C_CHILD_IMAGE_ALLOWANCE_EXCEEDED")
                raise RuntimeError("STAGE_C_CHILD_IMAGE_ALLOWANCE_EXCEEDED")
            self.state["image_inputs"] = int(self.state["image_inputs"]) + len(items)
            self.record_and_enforce("pre_image", len(items))
            assert orig_image is not None
            try:
                out = orig_image(items)
            except Exception as exc:
                self.latch_failure(str(exc))
                raise
            self.record_and_enforce("image", len(items))
            return out

        def _tracked_video(windows: Sequence[OrderedVideoWindow]) -> VideoEmbeddingBatch:
            items = list(windows)
            if int(self.state["video_inputs"]) + len(items) > self.max_video:
                self.latch_failure("STAGE_C_CHILD_VIDEO_ALLOWANCE_EXCEEDED")
                raise RuntimeError("STAGE_C_CHILD_VIDEO_ALLOWANCE_EXCEEDED")
            self.state["video_inputs"] = int(self.state["video_inputs"]) + len(items)
            self.record_and_enforce("pre_video", len(items))
            try:
                out = orig_video(items)
            except Exception as exc:
                self.latch_failure(str(exc))
                raise
            self.record_and_enforce("video", len(items))
            return out

        return (
            replace(point_rt, text_encoder=_tracked_text, image_encoder=_tracked_image, video_encoder=_tracked_video),
            replace(video_rt, text_encoder=_tracked_text, video_encoder=_tracked_video),
        )


def _create_stage_c_child_tracker(*, is_double: bool, torch_module: object | None) -> _StageCChildTracker | None:
    telemetry_out = os.environ.get("VIP_FVS_STAGE_C_TELEMETRY_OUT")
    if not telemetry_out:
        return None
    limits_raw = os.environ.get("VIP_FVS_STAGE_C_LIMITS_JSON")
    limits = json.loads(limits_raw) if limits_raw else {}
    return _StageCChildTracker(
        telemetry_out=Path(telemetry_out),
        limits=limits,
        is_double=is_double,
        torch_module=torch_module,
    )
