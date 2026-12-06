"""Lane B resource guard, preflight checks, and thin offline EG2 inference wrapper.

Module-level imports are strictly Python stdlib + NumPy + local eg2_research/gate1
modules. PIL, cv2, torch, transformers, sentence_transformers, and vip_embed_spike
are lazily imported inside functions ONLY AFTER offline env vars are set.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import gc
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import platform
import resource
import shutil
import sys
import tempfile
import threading
import time
from typing import Any, Mapping, Sequence

import numpy as np

from eg2_research.ft0_local_runner import LOCAL_EG2_SNAPSHOT_FINGERPRINTS
from eg2_research.provenance import (
    SpaceBinding,
    TemporalCoordinate,
    build_eg2_space,
)
from gate1.canonical_json import sha256_digest

MAX_SYNTHETIC_ASSETS: int = 24
MAX_ENCODED_INPUTS: int = 200
MAX_MPS_SECONDS: float = 1800.0
MAX_ARTIFACT_BYTES: int = 2 * 1024 * 1024 * 1024  # 2 GiB


class CeilingExceededError(RuntimeError):
    """Fail-closed exception raised when any Lane B cumulative ceiling is exceeded."""


class PreflightError(RuntimeError):
    """Fail-closed exception raised when Lane B preflight or integrity checks fail."""


def enforce_offline_env() -> dict[str, str]:
    """Force HuggingFace/Transformers strictly offline before heavy imports."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    return {
        "HF_HUB_OFFLINE": os.environ["HF_HUB_OFFLINE"],
        "TRANSFORMERS_OFFLINE": os.environ["TRANSFORMERS_OFFLINE"],
    }


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def _process_rss_bytes() -> int:
    rss = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    # macOS reports ru_maxrss in bytes; Linux reports KiB
    if sys.platform.startswith("linux"):
        return rss * 1024
    return rss


def _mps_memory_stats() -> tuple[int | None, int | None]:
    torch_mod = sys.modules.get("torch")
    if torch_mod is None:
        return None, None
    try:
        if torch_mod.backends.mps.is_available():
            return (
                int(torch_mod.mps.current_allocated_memory()),
                int(torch_mod.mps.driver_allocated_memory()),
            )
    except Exception:
        return None, None
    return None, None


def _release_mps_memory() -> None:
    gc.collect()
    torch_mod = sys.modules.get("torch")
    if torch_mod is not None:
        try:
            if torch_mod.backends.mps.is_available():
                torch_mod.mps.empty_cache()
        except Exception:
            pass


def _resolve_tool(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    hb = Path("/opt/homebrew/bin") / name
    if hb.is_file() and os.access(hb, os.X_OK):
        return str(hb)
    return None


def _validate_non_negative_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be a non-negative integer, got {value!r}")
    if value < 0:
        raise ValueError(f"{name} must be non-negative, got {value!r}")
    return value


def _validate_non_negative_float(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite non-negative float, got {value!r}")
    num = float(value)
    if not math.isfinite(num) or num < 0.0:
        raise ValueError(f"{name} must be a finite non-negative float, got {value!r}")
    return num


class LaneBResourceGuard:
    """Durable fail-closed resource ledger persisted across restarts in output_dir."""

    def __init__(
        self,
        output_dir: Path | str,
        *,
        max_assets: int = MAX_SYNTHETIC_ASSETS,
        max_encoded_inputs: int = MAX_ENCODED_INPUTS,
        max_mps_seconds: float = MAX_MPS_SECONDS,
        max_artifact_bytes: int = MAX_ARTIFACT_BYTES,
        phase_input_caps: Mapping[str, int] | None = None,
        phase_mps_caps: Mapping[str, float] | None = None,
    ) -> None:
        self._lock = threading.RLock()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.ledger_path = self.output_dir / "resource_ledger.json"

        self.max_assets = _validate_non_negative_int(max_assets, "max_assets")
        self.max_encoded_inputs = _validate_non_negative_int(max_encoded_inputs, "max_encoded_inputs")
        self.max_mps_seconds = _validate_non_negative_float(max_mps_seconds, "max_mps_seconds")
        self.max_artifact_bytes = _validate_non_negative_int(max_artifact_bytes, "max_artifact_bytes")

        self.phase_input_caps: dict[str, int] = {}
        for k, v in (phase_input_caps or {}).items():
            if not isinstance(k, str) or not k.strip():
                raise ValueError(f"phase_input_caps keys must be non-empty strings, got {k!r}")
            self.phase_input_caps[k] = _validate_non_negative_int(v, f"phase_input_caps[{k!r}]")

        self.phase_mps_caps: dict[str, float] = {}
        for k, v in (phase_mps_caps or {}).items():
            if not isinstance(k, str) or not k.strip():
                raise ValueError(f"phase_mps_caps keys must be non-empty strings, got {k!r}")
            self.phase_mps_caps[k] = _validate_non_negative_float(v, f"phase_mps_caps[{k!r}]")

        self._registered_asset_ids: list[str] = []
        self.encoded_inputs_used: int = 0
        self.per_experiment_input_counts: dict[str, int] = {}
        self.per_phase_input_counts: dict[str, int] = {}
        self.cumulative_mps_seconds: float = 0.0
        self.per_phase_mps_seconds: dict[str, float] = {}
        self.artifact_bytes_used: int = 0

        with self._lock:
            if self.ledger_path.is_file():
                self._load_existing()
            else:
                self.artifact_bytes_used = _dir_size_bytes(self.output_dir)
                self.flush()

    @property
    def assets_created(self) -> int:
        with self._lock:
            return len(self._registered_asset_ids)

    @property
    def registered_asset_ids(self) -> tuple[str, ...]:
        with self._lock:
            return tuple(self._registered_asset_ids)

    def _load_existing(self) -> None:
        with self._lock:
            raw = json.loads(self.ledger_path.read_text(encoding="utf-8"))
            if not isinstance(raw, Mapping):
                raise CeilingExceededError("CORRUPT_RESOURCE_LEDGER: not a JSON object")

            optimizer_steps = _validate_non_negative_int(raw.get("optimizer_steps", 0), "optimizer_steps")
            checkpoints_created = _validate_non_negative_int(raw.get("checkpoints_created", 0), "checkpoints_created")
            if optimizer_steps != 0 or checkpoints_created != 0:
                raise CeilingExceededError("LEDGER_PROHIBITION_VIOLATED: training/checkpoints forbidden")

            colab_cu = _validate_non_negative_float(raw.get("colab_cu", 0.0), "colab_cu")
            network_egress = raw.get("network_egress", False)
            if not isinstance(network_egress, bool):
                raise CeilingExceededError("CORRUPT_RESOURCE_LEDGER: network_egress must be a bool")
            if colab_cu != 0.0 or network_egress:
                raise CeilingExceededError("LEDGER_PROHIBITION_VIOLATED: cloud/network forbidden")

            raw_asset_ids = raw.get("registered_asset_ids", [])
            if not isinstance(raw_asset_ids, list) or any(not isinstance(a, str) for a in raw_asset_ids):
                raise CeilingExceededError("CORRUPT_RESOURCE_LEDGER: registered_asset_ids must be a list of strings")
            raw_assets_created = _validate_non_negative_int(raw.get("assets_created", 0), "assets_created")
            if not raw_asset_ids and raw_assets_created > 0:
                loaded_assets = [f"loaded_asset_{i:02d}" for i in range(raw_assets_created)]
            else:
                loaded_assets = list(raw_asset_ids)
            self._registered_asset_ids = sorted(set(loaded_assets))
            if raw_assets_created > self.max_assets:
                raise CeilingExceededError(
                    f"ASSET_CEILING_EXCEEDED: {raw_assets_created} > {self.max_assets}"
                )

            self.encoded_inputs_used = _validate_non_negative_int(
                raw.get("encoded_inputs_used", 0), "encoded_inputs_used"
            )
            raw_per_exp = raw.get("per_experiment_input_counts", {})
            if not isinstance(raw_per_exp, Mapping):
                raise CeilingExceededError(
                    "CORRUPT_RESOURCE_LEDGER: per_experiment_input_counts must be an object"
                )
            validated_per_exp: dict[str, int] = {}
            for k, v in raw_per_exp.items():
                if not isinstance(k, str) or not k.strip():
                    raise CeilingExceededError(
                        "CORRUPT_RESOURCE_LEDGER: per_experiment_input_counts keys must be non-empty strings"
                    )
                validated_per_exp[k] = _validate_non_negative_int(
                    v, f"per_experiment_input_counts[{k!r}]"
                )
            self.per_experiment_input_counts = validated_per_exp

            self.cumulative_mps_seconds = _validate_non_negative_float(
                raw.get("cumulative_mps_seconds", 0.0), "cumulative_mps_seconds"
            )

            raw_per_phase_inputs = raw.get("per_phase_input_counts", {})
            if not isinstance(raw_per_phase_inputs, Mapping):
                raise CeilingExceededError(
                    "CORRUPT_RESOURCE_LEDGER: per_phase_input_counts must be an object"
                )
            validated_phase_inputs: dict[str, int] = {}
            for k, v in raw_per_phase_inputs.items():
                if not isinstance(k, str) or not k.strip():
                    raise CeilingExceededError(
                        "CORRUPT_RESOURCE_LEDGER: per_phase_input_counts keys must be non-empty strings"
                    )
                validated_phase_inputs[k] = _validate_non_negative_int(
                    v, f"per_phase_input_counts[{k!r}]"
                )
            self.per_phase_input_counts = validated_phase_inputs

            raw_per_phase_mps = raw.get("per_phase_mps_seconds", {})
            if not isinstance(raw_per_phase_mps, Mapping):
                raise CeilingExceededError(
                    "CORRUPT_RESOURCE_LEDGER: per_phase_mps_seconds must be an object"
                )
            validated_phase_mps: dict[str, float] = {}
            for k, v in raw_per_phase_mps.items():
                if not isinstance(k, str) or not k.strip():
                    raise CeilingExceededError(
                        "CORRUPT_RESOURCE_LEDGER: per_phase_mps_seconds keys must be non-empty strings"
                    )
                validated_phase_mps[k] = _validate_non_negative_float(
                    v, f"per_phase_mps_seconds[{k!r}]"
                )
            self.per_phase_mps_seconds = validated_phase_mps

            raw_phase_in_caps = raw.get("phase_input_caps", {})
            if not isinstance(raw_phase_in_caps, Mapping):
                raise CeilingExceededError(
                    "CORRUPT_RESOURCE_LEDGER: phase_input_caps must be an object"
                )
            for k, v in raw_phase_in_caps.items():
                if not isinstance(k, str) or not k.strip():
                    raise CeilingExceededError(
                        "CORRUPT_RESOURCE_LEDGER: phase_input_caps keys must be non-empty strings"
                    )
                persisted_cap = _validate_non_negative_int(v, f"phase_input_caps[{k!r}]")
                if k in self.phase_input_caps:
                    self.phase_input_caps[k] = min(self.phase_input_caps[k], persisted_cap)
                else:
                    self.phase_input_caps[k] = persisted_cap

            raw_phase_mps_caps = raw.get("phase_mps_caps", {})
            if not isinstance(raw_phase_mps_caps, Mapping):
                raise CeilingExceededError(
                    "CORRUPT_RESOURCE_LEDGER: phase_mps_caps must be an object"
                )
            for k, v in raw_phase_mps_caps.items():
                if not isinstance(k, str) or not k.strip():
                    raise CeilingExceededError(
                        "CORRUPT_RESOURCE_LEDGER: phase_mps_caps keys must be non-empty strings"
                    )
                persisted_cap_f = _validate_non_negative_float(v, f"phase_mps_caps[{k!r}]")
                if k in self.phase_mps_caps:
                    self.phase_mps_caps[k] = min(self.phase_mps_caps[k], persisted_cap_f)
                else:
                    self.phase_mps_caps[k] = persisted_cap_f

            persisted_artifact_bytes = _validate_non_negative_int(
                raw.get("artifact_bytes_used", 0), "artifact_bytes_used"
            )
            self.artifact_bytes_used = max(
                persisted_artifact_bytes,
                _dir_size_bytes(self.output_dir),
            )
            self._assert_within_limits()

    def _assert_within_limits(self) -> None:
        with self._lock:
            assets_created = _validate_non_negative_int(self.assets_created, "assets_created")
            encoded_inputs_used = _validate_non_negative_int(
                self.encoded_inputs_used, "encoded_inputs_used"
            )
            cumulative_mps_seconds = _validate_non_negative_float(
                self.cumulative_mps_seconds, "cumulative_mps_seconds"
            )
            artifact_bytes_used = _validate_non_negative_int(
                self.artifact_bytes_used, "artifact_bytes_used"
            )
            for k, v in self.per_experiment_input_counts.items():
                if not isinstance(k, str) or not k.strip():
                    raise ValueError(f"experiment_id key must be a non-empty string, got {k!r}")
                _validate_non_negative_int(v, f"per_experiment_input_counts[{k!r}]")
            for k, v in self.per_phase_input_counts.items():
                if not isinstance(k, str) or not k.strip():
                    raise ValueError(f"phase_id key must be a non-empty string, got {k!r}")
                cnt = _validate_non_negative_int(v, f"per_phase_input_counts[{k!r}]")
                if k in self.phase_input_caps and cnt > self.phase_input_caps[k]:
                    raise CeilingExceededError(
                        f"PHASE_INPUT_CEILING_EXCEEDED:{k}:{cnt} > {self.phase_input_caps[k]}"
                    )
            for k, v in self.per_phase_mps_seconds.items():
                if not isinstance(k, str) or not k.strip():
                    raise ValueError(f"phase_id key must be a non-empty string, got {k!r}")
                sec = _validate_non_negative_float(v, f"per_phase_mps_seconds[{k!r}]")
                if k in self.phase_mps_caps and sec > self.phase_mps_caps[k]:
                    raise CeilingExceededError(
                        f"PHASE_MPS_TIME_CEILING_EXCEEDED:{k}:{sec:.3f}s > {self.phase_mps_caps[k]:.3f}s"
                    )

            if assets_created > self.max_assets:
                raise CeilingExceededError(
                    f"ASSET_CEILING_EXCEEDED: {assets_created} > {self.max_assets}"
                )
            if encoded_inputs_used > self.max_encoded_inputs:
                raise CeilingExceededError(
                    f"INPUT_CEILING_EXCEEDED: {encoded_inputs_used} > {self.max_encoded_inputs}"
                )
            if cumulative_mps_seconds > self.max_mps_seconds:
                raise CeilingExceededError(
                    f"MPS_TIME_CEILING_EXCEEDED: {cumulative_mps_seconds:.3f}s > {self.max_mps_seconds:.3f}s"
                )
            if artifact_bytes_used > self.max_artifact_bytes:
                raise CeilingExceededError(
                    f"ARTIFACT_DISK_CEILING_EXCEEDED: {artifact_bytes_used} > {self.max_artifact_bytes}"
                )

    def to_dict(self) -> dict[str, Any]:
        with self._lock:
            return {
                "max_assets": self.max_assets,
                "assets_created": self.assets_created,
                "registered_asset_ids": list(self._registered_asset_ids),
                "max_encoded_inputs": self.max_encoded_inputs,
                "encoded_inputs_used": self.encoded_inputs_used,
                "per_experiment_input_counts": dict(sorted(self.per_experiment_input_counts.items())),
                "per_phase_input_counts": dict(sorted(self.per_phase_input_counts.items())),
                "phase_input_caps": dict(sorted(self.phase_input_caps.items())),
                "max_mps_seconds": self.max_mps_seconds,
                "cumulative_mps_seconds": round(self.cumulative_mps_seconds, 6),
                "per_phase_mps_seconds": {
                    k: round(v, 6) for k, v in sorted(self.per_phase_mps_seconds.items())
                },
                "phase_mps_caps": {
                    k: round(v, 6) for k, v in sorted(self.phase_mps_caps.items())
                },
                "max_artifact_bytes": self.max_artifact_bytes,
                "artifact_bytes_used": self.artifact_bytes_used,
                "optimizer_steps": 0,
                "checkpoints_created": 0,
                "colab_cu": 0.0,
                "network_egress": False,
            }

    def flush(self) -> dict[str, Any]:
        with self._lock:
            payload = self.to_dict()
            serialized = json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n"
            tmp_path: str | None = None
            try:
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    dir=self.output_dir,
                    prefix=".resource_ledger.",
                    suffix=".tmp",
                    delete=False,
                ) as fh:
                    tmp_path = fh.name
                    fh.write(serialized)
                    fh.flush()
                os.replace(tmp_path, self.ledger_path)
                tmp_path = None
            finally:
                if tmp_path is not None:
                    try:
                        os.unlink(tmp_path)
                    except OSError:
                        pass
            return payload

    def check_artifact_footprint(self) -> int:
        with self._lock:
            self.artifact_bytes_used = _dir_size_bytes(self.output_dir)
            self.flush()
            if self.artifact_bytes_used > self.max_artifact_bytes:
                raise CeilingExceededError(
                    f"ARTIFACT_DISK_CEILING_EXCEEDED: {self.artifact_bytes_used} > {self.max_artifact_bytes}"
                )
            return self.artifact_bytes_used

    def register_assets(self, asset_ids: Sequence[str]) -> int:
        with self._lock:
            merged = sorted(set(self._registered_asset_ids) | {str(a) for a in asset_ids})
            if len(merged) > self.max_assets:
                raise CeilingExceededError(
                    f"ASSET_CEILING_EXCEEDED: {len(merged)} > {self.max_assets}"
                )
            self._registered_asset_ids = merged
            self.check_artifact_footprint()
            return self.assets_created

    def reserve_inputs(
        self,
        delta: int,
        *,
        experiment_id: str,
        phase_id: str | None = None,
    ) -> dict[str, Any]:
        """Reserve `delta` individual encoded inputs and flush ledger BEFORE encode."""
        if isinstance(delta, bool) or not isinstance(delta, int) or delta < 1:
            raise ValueError(f"delta must be a positive integer, got {delta!r}")
        if not isinstance(experiment_id, str) or not experiment_id.strip():
            raise ValueError("experiment_id must be a non-empty string")
        if phase_id is not None and (not isinstance(phase_id, str) or not phase_id.strip()):
            raise ValueError("phase_id must be a non-empty string or None")

        with self._lock:
            self.artifact_bytes_used = _dir_size_bytes(self.output_dir)
            self._assert_within_limits()
            if self.encoded_inputs_used + delta > self.max_encoded_inputs:
                raise CeilingExceededError(
                    f"INPUT_CEILING_EXCEEDED: {self.encoded_inputs_used} + {delta} > {self.max_encoded_inputs}"
                )
            if phase_id is not None and phase_id in self.phase_input_caps:
                cur_phase_inputs = self.per_phase_input_counts.get(phase_id, 0)
                if cur_phase_inputs + delta > self.phase_input_caps[phase_id]:
                    raise CeilingExceededError(
                        f"PHASE_INPUT_CEILING_EXCEEDED:{phase_id}:{cur_phase_inputs} + {delta} > {self.phase_input_caps[phase_id]}"
                    )

            self.encoded_inputs_used += delta
            self.per_experiment_input_counts[experiment_id] = (
                self.per_experiment_input_counts.get(experiment_id, 0) + delta
            )
            if phase_id is not None:
                self.per_phase_input_counts[phase_id] = (
                    self.per_phase_input_counts.get(phase_id, 0) + delta
                )
            return self.flush()

    def record_mps_elapsed(
        self,
        elapsed_seconds: float,
        *,
        experiment_id: str | None = None,
        phase_id: str | None = None,
    ) -> dict[str, Any]:
        elapsed = _validate_non_negative_float(elapsed_seconds, "elapsed_seconds")
        if phase_id is not None and (not isinstance(phase_id, str) or not phase_id.strip()):
            raise ValueError("phase_id must be a non-empty string or None")
        with self._lock:
            self.cumulative_mps_seconds += elapsed
            if phase_id is not None:
                self.per_phase_mps_seconds[phase_id] = (
                    self.per_phase_mps_seconds.get(phase_id, 0.0) + elapsed
                )
            self.artifact_bytes_used = _dir_size_bytes(self.output_dir)
            payload = self.flush()
            self._assert_within_limits()
            return payload


def verify_model_snapshot_fingerprints(model_dir: Path | str) -> dict[str, Any]:
    """Verify all 8 files in LOCAL_EG2_SNAPSHOT_FINGERPRINTS plus apache-2.0 README."""
    m_dir = Path(model_dir)
    if not m_dir.is_dir():
        raise PreflightError(f"PREFLIGHT_MODEL_DIR_MISSING:{m_dir}")

    verified_files: dict[str, str] = {}
    for fname, expected in LOCAL_EG2_SNAPSHOT_FINGERPRINTS.items():
        if fname in ("model_id", "license", "revision", "revision_status"):
            continue
        fpath = m_dir / fname
        if not fpath.is_file():
            raise PreflightError(f"PREFLIGHT_MISSING_FILE:{fname}")
        actual_sha = _sha256_file(fpath)
        exp_sha = expected["sha256"] if isinstance(expected, dict) else str(expected)
        if actual_sha != exp_sha:
            raise PreflightError(
                f"PREFLIGHT_SHA256_MISMATCH:{fname}:{actual_sha}!={exp_sha}"
            )
        if isinstance(expected, dict) and "size_bytes" in expected:
            actual_size = fpath.stat().st_size
            if actual_size != int(expected["size_bytes"]):
                raise PreflightError(
                    f"PREFLIGHT_SIZE_MISMATCH:{fname}:{actual_size}!={expected['size_bytes']}"
                )
        verified_files[fname] = actual_sha

    readme_path = m_dir / "README.md"
    if not readme_path.is_file() or "license: apache-2.0" not in readme_path.read_text(encoding="utf-8")[:512]:
        raise PreflightError("PREFLIGHT_LICENSE_EVIDENCE_MISSING")

    return {
        "model_id": LOCAL_EG2_SNAPSHOT_FINGERPRINTS["model_id"],
        "revision": LOCAL_EG2_SNAPSHOT_FINGERPRINTS["revision"],
        "license": LOCAL_EG2_SNAPSHOT_FINGERPRINTS["license"],
        "verified_files": verified_files,
        "weights_sha256": verified_files["model.safetensors"],
    }


def _parse_version_tuple(raw: str) -> tuple[int, ...]:
    parts: list[int] = []
    for tok in raw.split(".")[:3]:
        digits = "".join(ch for ch in tok if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def run_preflight_checks(
    *,
    model_dir: Path | str,
    output_dir: Path | str,
    spike_src: Path | str | None = None,
    require_mps: bool = True,
    require_packages: bool = True,
) -> dict[str, Any]:
    """Run fail-closed Lane B preflight checks and persist preflight_receipt.json."""
    offline_env = enforce_offline_env()
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    snapshot = verify_model_snapshot_fingerprints(model_dir)
    ffmpeg_bin = _resolve_tool("ffmpeg")
    ffprobe_bin = _resolve_tool("ffprobe")
    if not ffmpeg_bin or not ffprobe_bin:
        raise PreflightError(
            f"PREFLIGHT_MEDIA_TOOLS_MISSING:ffmpeg={bool(ffmpeg_bin)}:ffprobe={bool(ffprobe_bin)}"
        )

    versions: dict[str, Any] = {
        "python": platform.python_version(),
        "numpy": np.__version__,
    }
    mps_available: bool | None = None

    if require_packages:
        for pkg_name in ("PIL", "cv2", "torch", "transformers", "sentence_transformers"):
            try:
                mod = importlib.import_module(pkg_name)
                versions[pkg_name] = getattr(mod, "__version__", "installed")
            except Exception as exc:
                raise PreflightError(f"PREFLIGHT_PACKAGE_MISSING:{pkg_name}:{exc}") from exc

        st_ver = _parse_version_tuple(str(versions["sentence_transformers"]))
        if st_ver < (6, 1, 0):
            raise PreflightError(
                f"PREFLIGHT_UNSUPPORTED_SENTENCE_TRANSFORMERS:{versions['sentence_transformers']}"
            )

        torch_mod = sys.modules["torch"]
        mps_available = bool(torch_mod.backends.mps.is_available())
        if require_mps and not mps_available:
            raise PreflightError("STOP_MPS_UNAVAILABLE_NO_CPU_FALLBACK")

        if spike_src is not None:
            spike_path = str(Path(spike_src).resolve())
            if spike_path not in sys.path:
                sys.path.insert(0, spike_path)
            try:
                importlib.import_module("vip_embed_spike.model")
                versions["vip_embed_spike"] = "imported_readonly"
            except Exception as exc:
                raise PreflightError(f"PREFLIGHT_SPIKE_IMPORT_FAILED:{exc}") from exc

    receipt = {
        "status": "PREFLIGHT_PASS",
        "offline_env": offline_env,
        "versions": versions,
        "mps_available": mps_available,
        "require_mps": require_mps,
        "media_tools": {"ffmpeg_present": True, "ffprobe_present": True},
        "snapshot_preflight": snapshot,
        "snapshot_post_run": None,
    }
    (out_dir / "preflight_receipt.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return receipt


def verify_post_run_model_integrity(
    *,
    model_dir: Path | str,
    preflight_receipt_path: Path | str | None = None,
) -> dict[str, Any]:
    """Re-verify baseline model.safetensors SHA-256 after Lane B execution."""
    snapshot = verify_model_snapshot_fingerprints(model_dir)
    expected = LOCAL_EG2_SNAPSHOT_FINGERPRINTS["model.safetensors"]["sha256"]
    actual = snapshot["weights_sha256"]
    if actual != expected:
        raise PreflightError(f"POST_RUN_BASELINE_MUTATED:{actual}!={expected}")

    post_info = {
        "weights_sha256": actual,
        "baseline_unchanged": True,
    }
    if preflight_receipt_path is not None:
        rpath = Path(preflight_receipt_path)
        if rpath.is_file():
            data = json.loads(rpath.read_text(encoding="utf-8"))
            data["snapshot_post_run"] = post_info
            rpath.write_text(
                json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
    return post_info


def build_lane_b_space_binding(
    *,
    arm_id: str = "B0",
    dtype: str = "bfloat16",
    vision_tokens_per_frame: int = 140,
    add_timestamps: bool = False,
    embedding_dim: int = 768,
) -> SpaceBinding:
    """Build deterministic SpaceBinding for a Lane B frozen EG2 processor/dtype setting."""
    return build_eg2_space(
        model_identity=str(LOCAL_EG2_SNAPSHOT_FINGERPRINTS["model_id"]),
        frozen_revision=str(LOCAL_EG2_SNAPSHOT_FINGERPRINTS["revision"]),
        weights_sha256=str(LOCAL_EG2_SNAPSHOT_FINGERPRINTS["model.safetensors"]["sha256"]),
        processor_digest=sha256_digest(
            {
                "processor_config": LOCAL_EG2_SNAPSHOT_FINGERPRINTS["processor_config.json"],
                "vision_tokens_per_frame": int(vision_tokens_per_frame),
                "add_timestamps": bool(add_timestamps),
            }
        ),
        image_preprocessing_digest=sha256_digest(
            {
                "preprocessor_config": LOCAL_EG2_SNAPSHOT_FINGERPRINTS["preprocessor_config.json"],
                "vision_tokens_per_frame": int(vision_tokens_per_frame),
            }
        ),
        text_preprocessing_contract="prompt=Retrieval-query",
        embedding_dim=int(embedding_dim),
        dtype=dtype,
        normalization="l2",
        arm_id=arm_id,
        space_role="baseline_frozen",
    )


@dataclass(frozen=True)
class InferenceResult:
    """Single inference vector plus complete Lane B receipt telemetry."""

    experiment_id: str
    asset_id: str
    modality: str
    source_revision_sha256: str
    temporal_coordinate: dict[str, Any] | None
    frame_order_mode: str | None
    ordered_frames_sha256: str | None
    processor_options: dict[str, Any]
    processor_retained_frame_count: int | None
    actual_input_token_count: int | None
    input_tensor_shapes: dict[str, list[int]] | None
    embedding_dim: int
    pre_norm_l2: float
    space_id: str
    wall_clock_seconds: float
    process_rss_bytes: int
    mps_allocated_bytes: int | None
    mps_driver_bytes: int | None
    vector: np.ndarray
    input_ids: list[int] | None = None
    input_ids_sha256: str | None = None
    image_soft_token_count: int | None = None
    text_token_count: int | None = None
    non_special_text_token_count: int | None = None
    resolved_prompt_text: str | None = None

    def to_receipt_dict(self) -> dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "asset_id": self.asset_id,
            "modality": self.modality,
            "source_revision_sha256": self.source_revision_sha256,
            "temporal_coordinate": self.temporal_coordinate,
            "frame_order_mode": self.frame_order_mode,
            "ordered_frames_sha256": self.ordered_frames_sha256,
            "processor_options": self.processor_options,
            "processor_retained_frame_count": self.processor_retained_frame_count,
            "actual_input_token_count": self.actual_input_token_count,
            "input_tensor_shapes": self.input_tensor_shapes,
            "embedding_dim": self.embedding_dim,
            "pre_norm_l2": self.pre_norm_l2,
            "space_id": self.space_id,
            "wall_clock_seconds": self.wall_clock_seconds,
            "process_rss_bytes": self.process_rss_bytes,
            "mps_allocated_bytes": self.mps_allocated_bytes,
            "mps_driver_bytes": self.mps_driver_bytes,
            "input_ids": self.input_ids,
            "input_ids_sha256": self.input_ids_sha256,
            "image_soft_token_count": self.image_soft_token_count,
            "text_token_count": self.text_token_count,
            "non_special_text_token_count": self.non_special_text_token_count,
            "resolved_prompt_text": self.resolved_prompt_text,
        }


def _resolve_special_token_ids(model: Any) -> tuple[int, set[int]]:
    """Resolve image_token_id and all special token IDs from model config & tokenizer."""
    image_token_id = 258880
    special_ids: set[int] = set()
    mod0 = None
    try:
        mod0 = model[0]
    except Exception:
        mod0 = None

    if mod0 is not None:
        tokenizer = getattr(mod0, "tokenizer", None)
        if tokenizer is not None:
            raw_special = getattr(tokenizer, "all_special_ids", None)
            if raw_special is not None:
                for tok in raw_special:
                    if isinstance(tok, int) and not isinstance(tok, bool):
                        special_ids.add(int(tok))
            for attr in ("bos_token_id", "eos_token_id", "pad_token_id"):
                val = getattr(tokenizer, attr, None)
                if isinstance(val, int) and not isinstance(val, bool):
                    special_ids.add(int(val))

        auto_cfg = getattr(getattr(mod0, "auto_model", None), "config", None)
        if auto_cfg is not None:
            raw_img_id = getattr(auto_cfg, "image_token_id", None)
            if isinstance(raw_img_id, int) and not isinstance(raw_img_id, bool):
                image_token_id = int(raw_img_id)
            for attr in (
                "image_token_id",
                "boi_token_id",
                "eoi_token_id",
                "video_token_id",
                "audio_token_id",
                "bos_token_id",
                "eos_token_id",
                "pad_token_id",
            ):
                val = getattr(auto_cfg, attr, None)
                if isinstance(val, int) and not isinstance(val, bool):
                    special_ids.add(int(val))
            text_cfg = getattr(auto_cfg, "text_config", None)
            if text_cfg is not None:
                for attr in ("bos_token_id", "eos_token_id", "pad_token_id"):
                    val = getattr(text_cfg, attr, None)
                    if isinstance(val, int) and not isinstance(val, bool):
                        special_ids.add(int(val))

    special_ids.add(image_token_id)
    return image_token_id, special_ids


def _collect_preprocess_receipt(
    model: Any,
    inputs: Sequence[Any],
    prompt_name: str | None,
    *,
    task: str | None = None,
    processing_kwargs: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Run model.preprocess and extract exact token IDs, SHA-256, and soft/text token counts."""
    if prompt_name is not None:
        prompts = getattr(model, "prompts", None)
        if not isinstance(prompts, Mapping) or prompt_name not in prompts:
            raise ValueError(f"MISSING_PROMPT_NAME:{prompt_name!r}")
        prompt_str: str | None = str(prompts[prompt_name])
    else:
        prompt_str = None

    prep_kwargs: dict[str, Any] = {"prompt": prompt_str}
    if task is not None:
        prep_kwargs["task"] = task
    if processing_kwargs is not None:
        prep_kwargs["processing_kwargs"] = processing_kwargs

    batch = model.preprocess(list(inputs), **prep_kwargs)
    if not isinstance(batch, Mapping) or "input_ids" not in batch:
        raise RuntimeError("PREPROCESS_RECEIPT_MISSING_INPUT_IDS")

    raw_ids = batch["input_ids"]
    if hasattr(raw_ids, "detach"):
        raw_ids = raw_ids.detach()
    if hasattr(raw_ids, "cpu"):
        raw_ids = raw_ids.cpu()
    if hasattr(raw_ids, "tolist"):
        raw_ids = raw_ids.tolist()
    else:
        raw_ids = np.asarray(raw_ids).tolist()

    if isinstance(raw_ids, list) and raw_ids and isinstance(raw_ids[0], list):
        if len(raw_ids) == 1:
            flat_ids = [int(x) for x in raw_ids[0]]
        else:
            flat_ids = [int(x) for row in raw_ids for x in row]
    else:
        flat_ids = [int(x) for x in raw_ids]

    input_ids_sha256 = hashlib.sha256(
        json.dumps(flat_ids, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    actual_input_token_count = len(flat_ids)
    image_token_id, special_ids = _resolve_special_token_ids(model)
    image_soft_token_count = sum(1 for tid in flat_ids if tid == image_token_id)
    text_token_count = actual_input_token_count - image_soft_token_count
    non_special_text_token_count = sum(1 for tid in flat_ids if tid not in special_ids)
    input_tensor_shapes = {
        str(k): [int(d) for d in v.shape]
        for k, v in batch.items()
        if hasattr(v, "shape")
    }
    return {
        "resolved_prompt_text": prompt_str,
        "input_ids": flat_ids,
        "input_ids_sha256": input_ids_sha256,
        "actual_input_token_count": actual_input_token_count,
        "image_soft_token_count": image_soft_token_count,
        "text_token_count": text_token_count,
        "non_special_text_token_count": non_special_text_token_count,
        "input_tensor_shapes": input_tensor_shapes,
    }


def _to_pil_if_available(image_array_or_pil: Any) -> Any:
    if not isinstance(image_array_or_pil, np.ndarray):
        return image_array_or_pil
    try:
        from PIL import Image

        return Image.fromarray(np.ascontiguousarray(image_array_or_pil, dtype=np.uint8))
    except ImportError:
        return image_array_or_pil


def _temporal_to_dict(coord: TemporalCoordinate | None) -> dict[str, Any] | None:
    if coord is None:
        return None
    d = asdict(coord)
    d["selected_frame_pts"] = list(coord.selected_frame_pts)
    return d


class EG2LocalInferenceClient:
    """Thin offline wrapper around vip_embed_spike.model with strict resource gating."""

    def __init__(
        self,
        *,
        model_dir: Path | str,
        guard: LaneBResourceGuard,
        spike_src: Path | str | None = None,
        device: str = "mps",
        dtype: str = "bfloat16",
        receipts_path: Path | str | None = None,
        model_override: Any = None,
        spike_module_override: Any = None,
        active_phase_id: str | None = None,
    ) -> None:
        if dtype == "float16":
            raise ValueError("FP16 is forbidden for EmbeddingGemma 2")
        if dtype not in ("bfloat16", "float32"):
            raise ValueError(f"Unsupported dtype: {dtype!r}")
        self.model_dir = Path(model_dir)
        self.guard = guard
        self.spike_src = Path(spike_src) if spike_src is not None else None
        self.device = device
        self.dtype = dtype
        self.receipts_path = Path(receipts_path) if receipts_path is not None else None
        self.model: Any = model_override
        self._spike_module: Any = spike_module_override
        self.active_phase_id: str | None = active_phase_id

    def _get_spike_module(self) -> Any:
        if self._spike_module is not None:
            return self._spike_module
        enforce_offline_env()
        if self.spike_src is not None:
            spike_str = str(self.spike_src.resolve())
            if spike_str not in sys.path:
                sys.path.insert(0, spike_str)
        self._spike_module = importlib.import_module("vip_embed_spike.model")
        return self._spike_module

    def load(
        self,
        *,
        dtype: str | None = None,
        phase_id: str | None = None,
    ) -> Any:
        enforce_offline_env()
        if dtype is not None:
            if dtype == "float16":
                raise ValueError("FP16 is forbidden for EmbeddingGemma 2")
            self.dtype = dtype
        effective_phase = phase_id if phase_id is not None else self.active_phase_id
        spike_mod = self._get_spike_module()
        if self.model is not None:
            return self.model
        t0 = time.monotonic()
        self.model = spike_mod.load_model(self.model_dir, device=self.device, dtype=self.dtype)
        # Freeze all parameters (0 optimizer steps / inference only)
        if hasattr(self.model, "parameters"):
            for param in self.model.parameters():
                param.requires_grad_(False)
        if hasattr(self.model, "eval"):
            self.model.eval()
        self.guard.record_mps_elapsed(
            time.monotonic() - t0,
            experiment_id="model_load",
            phase_id=effective_phase,
        )
        return self.model

    def release_model(self) -> None:
        if self.model is not None:
            del self.model
            self.model = None
        _release_mps_memory()

    def _ensure_loaded(self, *, phase_id: str | None = None) -> tuple[Any, Any]:
        spike_mod = self._get_spike_module()
        if self.model is None:
            self.load(phase_id=phase_id)
        return self.model, spike_mod

    def _no_grad_ctx(self):
        torch_mod = sys.modules.get("torch")
        if torch_mod is not None and hasattr(torch_mod, "no_grad"):
            return torch_mod.no_grad()
        from contextlib import nullcontext

        return nullcontext()

    def _append_receipts(self, results: Sequence[InferenceResult]) -> None:
        if self.receipts_path is None:
            return
        self.receipts_path.parent.mkdir(parents=True, exist_ok=True)
        with self.receipts_path.open("a", encoding="utf-8") as fh:
            for res in results:
                fh.write(json.dumps(res.to_receipt_dict(), sort_keys=True) + "\n")

    def encode_text_queries(
        self,
        texts: Sequence[str],
        *,
        asset_ids: Sequence[str],
        experiment_id: str,
        space_id: str,
        prompt_name: str | None = "Retrieval-query",
        capture_processor_receipt: bool = False,
        phase_id: str | None = None,
        truncate_dim: int | None = None,
    ) -> list[InferenceResult]:
        if len(texts) != len(asset_ids):
            raise ValueError("texts and asset_ids must have equal length")
        if not texts:
            return []

        effective_phase = phase_id if phase_id is not None else self.active_phase_id
        model, spike_mod = self._ensure_loaded(phase_id=effective_phase)
        self.guard.reserve_inputs(
            len(texts), experiment_id=experiment_id, phase_id=effective_phase
        )

        results: list[InferenceResult] = []
        t_start = time.monotonic()
        with self._no_grad_ctx():
            for text, asset_id in zip(texts, asset_ids):
                t0 = time.monotonic()
                receipt_info: dict[str, Any] = {}
                if capture_processor_receipt:
                    receipt_task = "query" if prompt_name is not None else None
                    receipt_info = _collect_preprocess_receipt(
                        model, [text], prompt_name, task=receipt_task
                    )
                if prompt_name == "Retrieval-query":
                    vec, pre_norm = spike_mod.embed_query(model, text)
                elif prompt_name is None:
                    raw = model.encode(
                        [text],
                        prompt_name=None,
                        convert_to_numpy=True,
                        normalize_embeddings=False,
                        show_progress_bar=False,
                    )[0]
                    vec, pre_norm = spike_mod.normalize_embedding(raw)
                else:
                    prev_trunc = getattr(model, "truncate_dim", None)
                    if truncate_dim is not None:
                        model.truncate_dim = truncate_dim
                    try:
                        raw = model.encode_query(
                            text,
                            prompt_name=prompt_name,
                            convert_to_numpy=True,
                            normalize_embeddings=False,
                            show_progress_bar=False,
                        )
                    finally:
                        if truncate_dim is not None:
                            model.truncate_dim = prev_trunc
                    arr = np.asarray(raw, dtype=np.float64)
                    pre_norm = float(np.linalg.norm(arr))
                    if not np.isfinite(arr).all() or pre_norm <= 1e-12:
                        raise ValueError("VECTOR_NON_FINITE_OR_ZERO_NORM")
                    vec = np.asarray(arr / pre_norm, dtype=np.float32)
                dt = time.monotonic() - t0
                mps_alloc, mps_drv = _mps_memory_stats()
                results.append(
                    InferenceResult(
                        experiment_id=experiment_id,
                        asset_id=asset_id,
                        modality="text",
                        source_revision_sha256=sha256_digest({"text": text, "prompt_name": prompt_name}),
                        temporal_coordinate=None,
                        frame_order_mode=None,
                        ordered_frames_sha256=None,
                        processor_options={"prompt_name": prompt_name, "dtype": self.dtype},
                        processor_retained_frame_count=None,
                        actual_input_token_count=receipt_info.get("actual_input_token_count"),
                        input_tensor_shapes=receipt_info.get("input_tensor_shapes"),
                        embedding_dim=int(vec.shape[0]),
                        pre_norm_l2=float(pre_norm),
                        space_id=space_id,
                        wall_clock_seconds=round(dt, 6),
                        process_rss_bytes=_process_rss_bytes(),
                        mps_allocated_bytes=mps_alloc,
                        mps_driver_bytes=mps_drv,
                        vector=np.asarray(vec, dtype=np.float32),
                        input_ids=receipt_info.get("input_ids"),
                        input_ids_sha256=receipt_info.get("input_ids_sha256"),
                        image_soft_token_count=receipt_info.get("image_soft_token_count"),
                        text_token_count=receipt_info.get("text_token_count"),
                        non_special_text_token_count=receipt_info.get("non_special_text_token_count"),
                        resolved_prompt_text=receipt_info.get("resolved_prompt_text"),
                    )
                )
        self.guard.record_mps_elapsed(
            time.monotonic() - t_start,
            experiment_id=experiment_id,
            phase_id=effective_phase,
        )
        self._append_receipts(results)
        return results

    def encode_images(
        self,
        images: Sequence[Any],
        *,
        asset_ids: Sequence[str],
        source_sha256s: Sequence[str],
        experiment_id: str,
        space_id: str,
        prompt_name: str | None = None,
        capture_processor_receipt: bool = False,
        phase_id: str | None = None,
    ) -> list[InferenceResult]:
        if not (len(images) == len(asset_ids) == len(source_sha256s)):
            raise ValueError("images, asset_ids, and source_sha256s must have equal length")
        if not images:
            return []

        effective_phase = phase_id if phase_id is not None else self.active_phase_id
        model, spike_mod = self._ensure_loaded(phase_id=effective_phase)
        self.guard.reserve_inputs(
            len(images), experiment_id=experiment_id, phase_id=effective_phase
        )

        results: list[InferenceResult] = []
        t_start = time.monotonic()
        with self._no_grad_ctx():
            for img, asset_id, src_sha in zip(images, asset_ids, source_sha256s):
                t0 = time.monotonic()
                prepared = _to_pil_if_available(img)
                payload = {"image": prepared}
                receipt_info: dict[str, Any] = {}
                if capture_processor_receipt:
                    receipt_info = _collect_preprocess_receipt(
                        model, [payload], prompt_name
                    )
                encode_kwargs: dict[str, Any] = {
                    "convert_to_numpy": True,
                    "normalize_embeddings": False,
                    "show_progress_bar": False,
                }
                if prompt_name is not None:
                    encode_kwargs["prompt_name"] = prompt_name
                raw = model.encode([payload], **encode_kwargs)[0]
                vec, pre_norm = spike_mod.normalize_embedding(raw)
                dt = time.monotonic() - t0
                mps_alloc, mps_drv = _mps_memory_stats()
                results.append(
                    InferenceResult(
                        experiment_id=experiment_id,
                        asset_id=asset_id,
                        modality="image",
                        source_revision_sha256=src_sha,
                        temporal_coordinate=None,
                        frame_order_mode=None,
                        ordered_frames_sha256=None,
                        processor_options={
                            "modality": "image",
                            "prompt_name": prompt_name,
                            "dtype": self.dtype,
                        },
                        processor_retained_frame_count=None,
                        actual_input_token_count=receipt_info.get("actual_input_token_count"),
                        input_tensor_shapes=receipt_info.get("input_tensor_shapes"),
                        embedding_dim=int(vec.shape[0]),
                        pre_norm_l2=float(pre_norm),
                        space_id=space_id,
                        wall_clock_seconds=round(dt, 6),
                        process_rss_bytes=_process_rss_bytes(),
                        mps_allocated_bytes=mps_alloc,
                        mps_driver_bytes=mps_drv,
                        vector=np.asarray(vec, dtype=np.float32),
                        input_ids=receipt_info.get("input_ids"),
                        input_ids_sha256=receipt_info.get("input_ids_sha256"),
                        image_soft_token_count=receipt_info.get("image_soft_token_count"),
                        text_token_count=receipt_info.get("text_token_count"),
                        non_special_text_token_count=receipt_info.get("non_special_text_token_count"),
                        resolved_prompt_text=receipt_info.get("resolved_prompt_text"),
                    )
                )
        self.guard.record_mps_elapsed(
            time.monotonic() - t_start,
            experiment_id=experiment_id,
            phase_id=effective_phase,
        )
        self._append_receipts(results)
        return results

    def encode_video(
        self,
        frames: Sequence[np.ndarray],
        *,
        asset_id: str,
        source_sha256: str,
        temporal_coordinate: TemporalCoordinate,
        frame_order_mode: str,
        ordered_frames_sha256: str,
        experiment_id: str,
        space_id: str,
        token_budget: int = 140,
        add_timestamps: bool = False,
        capture_processor_receipt: bool = False,
        phase_id: str | None = None,
    ) -> InferenceResult:
        frame_list = [np.ascontiguousarray(f, dtype=np.uint8) for f in frames]
        if not frame_list:
            raise ValueError("frames must be non-empty")

        effective_phase = phase_id if phase_id is not None else self.active_phase_id
        model, spike_mod = self._ensure_loaded(phase_id=effective_phase)
        self.guard.reserve_inputs(
            1, experiment_id=experiment_id, phase_id=effective_phase
        )

        options = {
            "do_sample_frames": False,
            "max_frames": len(frame_list),
            "max_soft_tokens": int(token_budget),
            "add_timestamps": bool(add_timestamps),
        }
        t0 = time.monotonic()
        receipt_info: dict[str, Any] = {}
        with self._no_grad_ctx():
            if capture_processor_receipt:
                receipt_info = _collect_preprocess_receipt(
                    model,
                    [{"video": frame_list}],
                    None,
                    processing_kwargs={"video": options},
                )
            if not add_timestamps:
                vec, pre_norm, proc_receipt = spike_mod.embed_video(
                    model, frame_list, int(token_budget)
                )
            else:
                batch = model[0].processor(
                    videos=[frame_list],
                    text=None,
                    return_tensors="pt",
                    **options,
                )
                retained = (
                    int(batch["num_frames_per_video"].sum().item())
                    if "num_frames_per_video" in batch
                    else None
                )
                if retained != len(frame_list):
                    raise RuntimeError(
                        f"Processor retained {retained} frames; input had {len(frame_list)}"
                    )
                proc_receipt = {
                    "processor_retained_frame_count": retained,
                    "actual_input_token_count": int(batch["input_ids"].shape[-1]),
                    "input_tensor_shapes": {
                        k: list(v.shape) for k, v in batch.items() if hasattr(v, "shape")
                    },
                }
                raw = model.encode(
                    [{"video": frame_list}],
                    processing_kwargs={"video": options},
                    convert_to_numpy=True,
                    normalize_embeddings=False,
                    show_progress_bar=False,
                )[0]
                vec, pre_norm = spike_mod.normalize_embedding(raw)

        dt = time.monotonic() - t0
        self.guard.record_mps_elapsed(
            dt, experiment_id=experiment_id, phase_id=effective_phase
        )
        mps_alloc, mps_drv = _mps_memory_stats()
        res = InferenceResult(
            experiment_id=experiment_id,
            asset_id=asset_id,
            modality="video",
            source_revision_sha256=source_sha256,
            temporal_coordinate=_temporal_to_dict(temporal_coordinate),
            frame_order_mode=frame_order_mode,
            ordered_frames_sha256=ordered_frames_sha256,
            processor_options={**options, "dtype": self.dtype},
            processor_retained_frame_count=proc_receipt.get("processor_retained_frame_count"),
            actual_input_token_count=proc_receipt.get("actual_input_token_count")
            or receipt_info.get("actual_input_token_count"),
            input_tensor_shapes=proc_receipt.get("input_tensor_shapes")
            or receipt_info.get("input_tensor_shapes"),
            embedding_dim=int(vec.shape[0]),
            pre_norm_l2=float(pre_norm),
            space_id=space_id,
            wall_clock_seconds=round(dt, 6),
            process_rss_bytes=_process_rss_bytes(),
            mps_allocated_bytes=mps_alloc,
            mps_driver_bytes=mps_drv,
            vector=np.asarray(vec, dtype=np.float32),
            input_ids=receipt_info.get("input_ids"),
            input_ids_sha256=receipt_info.get("input_ids_sha256"),
            image_soft_token_count=receipt_info.get("image_soft_token_count"),
            text_token_count=receipt_info.get("text_token_count"),
            non_special_text_token_count=receipt_info.get("non_special_text_token_count"),
            resolved_prompt_text=receipt_info.get("resolved_prompt_text"),
        )
        self._append_receipts([res])
        return res

    def encode_audio(
        self,
        audio_input: np.ndarray | str | Path,
        *,
        asset_id: str,
        experiment_id: str,
        space_id: str,
        sample_rate_hz: int = 16000,
        prompt_name: str | None = None,
        truncate_dim: int | None = None,
        phase_id: str | None = None,
    ) -> InferenceResult:
        """Encode 16 kHz mono float32 audio (ndarray or WAV via soundfile) offline."""
        if sample_rate_hz != 16000:
            raise ValueError(f"Expected 16000 Hz audio, got {sample_rate_hz}")
        if isinstance(audio_input, (str, Path)):
            import soundfile as sf

            data, sr = sf.read(str(audio_input), dtype="float32", always_2d=False)
            if sr != 16000:
                raise ValueError(f"Expected 16000 Hz WAV, got {sr}")
            arr = np.asarray(data, dtype=np.float32)
        else:
            arr = np.asarray(audio_input, dtype=np.float32)
        if arr.ndim != 1:
            raise ValueError(f"Expected 1-D mono audio array, got shape {arr.shape}")
        if not np.isfinite(arr).all():
            raise ValueError("Audio array contains non-finite values")

        effective_phase = phase_id if phase_id is not None else self.active_phase_id
        model, _spike_mod = self._ensure_loaded(phase_id=effective_phase)
        self.guard.reserve_inputs(1, experiment_id=experiment_id, phase_id=effective_phase)
        t_start = time.monotonic()
        with _quiet_st_encode():
            raw = model.encode(
                [{"audio": {"array": arr, "sampling_rate": 16000}}],
                prompt_name=prompt_name,
                normalize_embeddings=False,
                show_progress_bar=False,
                **({"truncate_dim": truncate_dim} if truncate_dim is not None else {}),
            )[0]
        dt = time.monotonic() - t_start
        vec64 = np.asarray(raw, dtype=np.float64)
        pre_norm = float(np.linalg.norm(vec64))
        if not np.isfinite(vec64).all() or pre_norm <= 1e-12:
            raise ValueError("VECTOR_NON_FINITE_OR_ZERO_NORM")
        vec = np.asarray(vec64 / pre_norm, dtype=np.float32)
        mps_alloc, mps_drv = _mps_memory_stats()
        self.guard.record_mps_elapsed(dt, experiment_id=experiment_id, phase_id=effective_phase)
        res = InferenceResult(
            experiment_id=experiment_id,
            asset_id=asset_id,
            modality="audio",
            source_revision_sha256=hashlib.sha256(arr.tobytes()).hexdigest(),
            temporal_coordinate=None,
            frame_order_mode=None,
            ordered_frames_sha256=None,
            processor_options={"prompt_name": prompt_name, "dtype": self.dtype, "sample_rate_hz": 16000},
            processor_retained_frame_count=None,
            actual_input_token_count=None,
            input_tensor_shapes={"audio_samples": [int(arr.shape[0])]},
            embedding_dim=int(vec.shape[0]),
            pre_norm_l2=float(pre_norm),
            space_id=space_id,
            wall_clock_seconds=round(dt, 6),
            process_rss_bytes=_process_rss_bytes(),
            mps_allocated_bytes=mps_alloc,
            mps_driver_bytes=mps_drv,
            vector=vec,
        )
        self._append_receipts([res])
        return res

    def encode_interleaved(
        self,
        items: Sequence[Mapping[str, Any]],
        *,
        asset_ids: Sequence[str],
        source_sha256s: Sequence[str],
        experiment_id: str,
        space_id: str,
        prompt_name: str | None = None,
        capture_processor_receipt: bool = False,
        phase_id: str | None = None,
    ) -> list[InferenceResult]:
        if not (len(items) == len(asset_ids) == len(source_sha256s)):
            raise ValueError("items, asset_ids, and source_sha256s must have equal length")
        if not items:
            return []

        effective_phase = phase_id if phase_id is not None else self.active_phase_id
        model, spike_mod = self._ensure_loaded(phase_id=effective_phase)
        self.guard.reserve_inputs(
            len(items), experiment_id=experiment_id, phase_id=effective_phase
        )

        results: list[InferenceResult] = []
        t_start = time.monotonic()
        with self._no_grad_ctx():
            for item, asset_id, src_sha in zip(items, asset_ids, source_sha256s):
                if "text" not in item or "image" not in item:
                    raise ValueError("Interleaved item must contain both 'text' and 'image'")
                payload = {
                    "text": str(item["text"]),
                    "image": _to_pil_if_available(item["image"]),
                }
                receipt_info: dict[str, Any] = {}
                if capture_processor_receipt:
                    receipt_info = _collect_preprocess_receipt(
                        model, [payload], prompt_name
                    )
                encode_kwargs: dict[str, Any] = {
                    "convert_to_numpy": True,
                    "normalize_embeddings": False,
                    "show_progress_bar": False,
                }
                if prompt_name is not None:
                    encode_kwargs["prompt_name"] = prompt_name

                t0 = time.monotonic()
                raw = model.encode([payload], **encode_kwargs)[0]
                vec, pre_norm = spike_mod.normalize_embedding(raw)
                dt = time.monotonic() - t0
                mps_alloc, mps_drv = _mps_memory_stats()
                results.append(
                    InferenceResult(
                        experiment_id=experiment_id,
                        asset_id=asset_id,
                        modality="interleaved_text_image",
                        source_revision_sha256=src_sha,
                        temporal_coordinate=None,
                        frame_order_mode=None,
                        ordered_frames_sha256=None,
                        processor_options={
                            "modality": "interleaved_text_image",
                            "prompt_name": prompt_name,
                            "text": str(item["text"]),
                            "dtype": self.dtype,
                        },
                        processor_retained_frame_count=None,
                        actual_input_token_count=receipt_info.get("actual_input_token_count"),
                        input_tensor_shapes=receipt_info.get("input_tensor_shapes"),
                        embedding_dim=int(vec.shape[0]),
                        pre_norm_l2=float(pre_norm),
                        space_id=space_id,
                        wall_clock_seconds=round(dt, 6),
                        process_rss_bytes=_process_rss_bytes(),
                        mps_allocated_bytes=mps_alloc,
                        mps_driver_bytes=mps_drv,
                        vector=np.asarray(vec, dtype=np.float32),
                        input_ids=receipt_info.get("input_ids"),
                        input_ids_sha256=receipt_info.get("input_ids_sha256"),
                        image_soft_token_count=receipt_info.get("image_soft_token_count"),
                        text_token_count=receipt_info.get("text_token_count"),
                        non_special_text_token_count=receipt_info.get("non_special_text_token_count"),
                        resolved_prompt_text=receipt_info.get("resolved_prompt_text"),
                    )
                )
        self.guard.record_mps_elapsed(
            time.monotonic() - t_start,
            experiment_id=experiment_id,
            phase_id=effective_phase,
        )
        self._append_receipts(results)
        return results


__all__ = [
    "CeilingExceededError",
    "EG2LocalInferenceClient",
    "InferenceResult",
    "LaneBResourceGuard",
    "MAX_ARTIFACT_BYTES",
    "MAX_ENCODED_INPUTS",
    "MAX_MPS_SECONDS",
    "MAX_SYNTHETIC_ASSETS",
    "PreflightError",
    "build_lane_b_space_binding",
    "enforce_offline_env",
    "run_preflight_checks",
    "verify_model_snapshot_fingerprints",
    "verify_post_run_model_integrity",
]
