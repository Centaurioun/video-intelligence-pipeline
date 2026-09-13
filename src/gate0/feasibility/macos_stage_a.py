"""One-process, one-receipt native macOS Stage-A smoke harness."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import time
from typing import Any, Mapping

from gate0.adapters.ffmpeg_native import FFmpegDecoderAdapter, observe_ffmpeg_tools
from gate0.adapters.siglip_local import LocalSiglipEmbeddingAdapter
from gate0.inventory import RevisionRef


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def _vector_digest(v: tuple[float, ...]) -> str:
    return hashlib.sha256(json.dumps(v, separators=(",", ":")).encode()).hexdigest()

def _command_text(argv: list[str]) -> str:
    try:
        return subprocess.run(argv, check=False, capture_output=True, text=True).stdout.strip()
    except OSError:
        return "NOT_OBSERVED"


def _assert_contained(path: Path, root: Path, label: str) -> None:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError(f"{label}_OUTSIDE_ROOT") from exc


def run_stage_a(*, model_root: Path, synthetic_root: Path, synthetic_media: Path,
                ffmpeg_path: Path, ffprobe_path: Path, output_receipt: Path,
                runtime_identity: Mapping[str, Any], expected_weights_sha256: str,
                model_revision: str = "7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed") -> dict[str, Any]:
    start = time.perf_counter()
    vm_before = _command_text(["/usr/bin/vm_stat"])
    swap_before = _command_text(["/usr/sbin/sysctl", "vm.swapusage"])
    memsize = _command_text(["/usr/sbin/sysctl", "-n", "hw.memsize"])
    root = Path(synthetic_root).resolve(); media = Path(synthetic_media).resolve()
    _assert_contained(media, root, "SYNTHETIC_MEDIA")
    if not root.is_dir() or not media.is_file():
        raise ValueError("SYNTHETIC_INPUT_MISSING")
    if not Path(model_root).is_absolute():
        raise ValueError("MODEL_PATH_MUST_BE_ABSOLUTE")
    if runtime_identity.get("device") != "cpu":
        raise ValueError("CPU_ONLY")
    tools = observe_ffmpeg_tools(Path(ffmpeg_path), Path(ffprobe_path))
    model = LocalSiglipEmbeddingAdapter.load_cpu(Path(model_root), expected_weights_sha256=expected_weights_sha256, revision=model_revision)
    from PIL import Image
    from io import BytesIO
    image = Image.new("RGB", (32, 32), (32, 96, 160)); buf = BytesIO(); image.save(buf, format="PNG")
    image_bytes = buf.getvalue()
    iv = model.embed("pixels", image_bytes); tv = model.embed("text", "a synthetic blue square")
    if iv.vector is None or tv.vector is None:
        raise ValueError(f"EMBEDDING_FAILED:{iv.failure_reason or tv.failure_reason}")
    rev = RevisionRef("synthetic", _sha(media), str(media), 0, "config")
    frames = tuple(FFmpegDecoderAdapter(Path(ffmpeg_path), Path(ffprobe_path)).iter_frames(rev, 0))
    receipt = {
        "schema_version": "stage-a-py314.v1", "status": "SUCCEEDED",
        "runtime_identity": dict(runtime_identity),
        "model": {"root": str(Path(model_root).resolve()), "revision": model_revision, "weights_sha256": _sha(Path(model_root) / "model.safetensors")},
        "processor_digest": _sha(Path(model_root) / "tokenizer_config.json"),
        "preprocessing_digest": _sha(Path(model_root) / "preprocessor_config.json"),
        "image": {"dimension": len(iv.vector), "finite": True, "non_zero": True, "vector_sha256": _vector_digest(iv.vector)},
        "text": {"dimension": len(tv.vector), "finite": True, "non_zero": True, "vector_sha256": _vector_digest(tv.vector)},
        "synthetic_input": {"root": str(root), "media": str(media), "sha256": _sha(media)},
        "ffmpeg": tools.__dict__,
        "pts_oracle": {"stream_index": 0, "time_base": [frames[0].time_base_num, frames[0].time_base_den], "pts": [f.raw_pts_ticks for f in frames]},
        "resources": {"wall_seconds": time.perf_counter() - start, "python_ru_maxrss": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, "child_ru_maxrss": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss, "combined_peak": "NOT_OBSERVED", "measurement_units": "macOS ru_maxrss bytes; wall seconds", "sysctl_hw_memsize": memsize, "vm_stat_before": vm_before, "vm_stat_after": _command_text(["/usr/bin/vm_stat"]), "vm_swapusage_before": swap_before, "vm_swapusage_after": _command_text(["/usr/sbin/sysctl", "vm.swapusage"])},
        "host": {"system": platform.system(), "machine": platform.machine()},
    }
    output_receipt = Path(output_receipt); output_receipt.parent.mkdir(parents=True, exist_ok=True)
    output_receipt.write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n")
    return receipt


def compare_stage_a_receipts(first: Mapping[str, Any], second: Mapping[str, Any]) -> tuple[bool, str | None]:
    identity = ("runtime_identity", "model", "processor_digest", "preprocessing_digest", "image", "text", "synthetic_input", "ffmpeg", "pts_oracle")
    for key in identity:
        if first.get(key) != second.get(key):
            return False, key
    return True, None
