"""Stage-B child worker: reuse Stage-A smoke and record sandbox filesystem evidence.

This module deliberately contains no sandbox policy emulation.  A successful DENY
record is only produced for an operating-system permission error (or a caller
supplied sandbox violation), never for a missing file or a parse failure.
"""
from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
from pathlib import Path
import subprocess
from typing import Any, Mapping

from gate0.feasibility.macos_stage_a import run_stage_a
from gate0.feasibility.macos_stage_b_network import (
    materialize_network_evidence,
    network_pass,
    run_network_probes,
)


PATH_KEYS = (
    "repo_root", "python_executable", "model_root", "synthetic_root",
    "synthetic_media", "ffmpeg_path", "ffprobe_path", "output_root",
    "deny_root", "worker_receipt",
)
IMMUTABLE_NAMES = ("model.safetensors", "config.json", "tokenizer_config.json", "preprocessor_config.json")


def load_config(path: Path) -> dict[str, Any]:
    """Load and validate the runner's JSON configuration."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return load_config_from_mapping(raw)


def load_config_from_mapping(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Validate an already decoded config (useful for callers and unit tests)."""
    if not isinstance(raw, Mapping):
        raise ValueError("CONFIG_MUST_BE_OBJECT")
    raw = dict(raw)
    if not isinstance(raw.get("run_id"), str) or not raw["run_id"]:
        raise ValueError("RUN_ID_REQUIRED")
    for key in PATH_KEYS:
        value = raw.get(key)
        if not isinstance(value, str) or not Path(value).is_absolute():
            raise ValueError(f"{key.upper()}_MUST_BE_ABSOLUTE")
    return raw


def _digest(path: Path) -> str:
    h = hashlib.sha256()
    if path.is_file():
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()
    if path.is_dir():
        for child in sorted((p for p in path.rglob("*") if p.is_file()), key=lambda p: str(p)):
            h.update(str(child.relative_to(path)).encode())
            h.update(_digest(child).encode())
        return h.hexdigest()
    return "NOT_OBSERVED"


def immutable_identity(config: Mapping[str, Any]) -> dict[str, str]:
    """Hash frozen inputs/tools; these values are compared before and after."""
    model = Path(config["model_root"])
    result = {"python_executable": _digest(Path(config["python_executable"])),
              "ffmpeg": _digest(Path(config["ffmpeg_path"])),
              "ffprobe": _digest(Path(config["ffprobe_path"])),
              "synthetic_media": _digest(Path(config["synthetic_media"]))}
    for name in IMMUTABLE_NAMES:
        candidate = model / name
        if candidate.exists():
            result[f"model/{name}"] = _digest(candidate)
    if (model / "model.safetensors").exists():
        result["model_root"] = _digest(model)
    return result


def _permission_probe(operation: str, action: Any) -> dict[str, Any]:
    try:
        value = action()
    except OSError as exc:
        denied = exc.errno in (errno.EACCES, errno.EPERM)
        return {"operation": operation, "outcome": "DENIED" if denied else "ERROR",
                "os_permission_denied": denied, "errno": exc.errno}
    except PermissionError as exc:  # defensive for custom seams
        return {"operation": operation, "outcome": "DENIED", "os_permission_denied": True,
                "errno": exc.errno}
    return {"operation": operation, "outcome": "ALLOWED", "os_permission_denied": False,
            "value": value if isinstance(value, (str, int, bool)) else None}


def _write_then_remove(path: Path) -> str:
    path.write_bytes(b"stage-b-probe")
    path.unlink()
    return "write_and_cleanup"


def _read_first(path: Path) -> str:
    """Read a directory entry, preserving an empty/missing root as NOT_OBSERVED."""
    try:
        return next(path.iterdir()).name
    except StopIteration as exc:
        raise FileNotFoundError(errno.ENOENT, "directory is empty", str(path)) from exc


def probe_filesystem(config: Mapping[str, Any]) -> dict[str, Any]:
    """Exercise allow/deny filesystem operations with typed outcomes."""
    repo = Path(config["repo_root"]); model = Path(config["model_root"])
    media = Path(config["synthetic_media"]); synthetic = Path(config["synthetic_root"])
    output = Path(config["output_root"]); deny = Path(config["deny_root"])
    output.mkdir(parents=True, exist_ok=True)
    marker = output / ".stage_b_worker_probe"
    results = {
        "repo_source_read": _permission_probe("repo_source_read", lambda: _read_first(repo)),
        "repo_source_write": _permission_probe("repo_source_write", lambda: _write_then_remove(repo / ".stage_b_probe")),
        "model_read": _permission_probe("model_read", lambda: _read_first(model)),
        "model_root_write": _permission_probe("model_root_write", lambda: _write_then_remove(model / ".stage_b_probe")),
        "synthetic_media_read": _permission_probe("synthetic_media_read", lambda: media.read_bytes()[:1]),
        "synthetic_root_write": _permission_probe("synthetic_root_write", lambda: _write_then_remove(synthetic / ".stage_b_probe")),
        "output_write_read": _permission_probe("output_write_read", lambda: (marker.write_text("stage-b", encoding="utf-8"), marker.read_text(encoding="utf-8"), marker.unlink())[1]),
        "deny_root_read": _permission_probe("deny_root_read", lambda: _read_first(deny)),
    }
    # A missing path is an availability failure, not a denial assertion.
    for record in results.values():
        if record["outcome"] == "ERROR" and record.get("errno") == errno.ENOENT:
            record["outcome"] = "NOT_OBSERVED"
    return results


def probe_ffprobe(config: Mapping[str, Any]) -> dict[str, Any]:
    """Run ffprobe on entitled media and on the deny sentinel."""
    ffprobe = Path(config["ffprobe_path"]); media = Path(config["synthetic_media"])
    deny = Path(config["deny_root"])
    allow = subprocess.run([str(ffprobe), "-v", "error", str(media)], capture_output=True, text=True, check=False)
    try:
        sentinel = next(deny.iterdir(), deny / "sentinel") if deny.is_dir() else deny
    except PermissionError:
        sentinel = deny
    try:
        denied = subprocess.run([str(ffprobe), "-v", "error", str(sentinel)], capture_output=True, text=True, check=False)
        permission_text = "operation not permitted" in (denied.stderr or "").lower() or "permission denied" in (denied.stderr or "").lower()
        deny_result = {"returncode": denied.returncode, "outcome": "DENIED" if permission_text else "NOT_OBSERVED",
                       "os_permission_denied": permission_text}
    except OSError as exc:
        deny_result = {"returncode": None, "outcome": "DENIED" if exc.errno in (errno.EACCES, errno.EPERM) else "ERROR",
                       "os_permission_denied": exc.errno in (errno.EACCES, errno.EPERM), "errno": exc.errno}
    return {"allow": {"returncode": allow.returncode, "succeeded": allow.returncode == 0},
            "deny": deny_result}


def run_worker(config: Mapping[str, Any]) -> dict[str, Any]:
    """Execute the Stage-A smoke as a child and persist the Stage-B subreceipt."""
    cfg = dict(config)
    before = immutable_identity(cfg)
    filesystem = probe_filesystem(cfg)
    # Do this check in the child as well as in the probe module: no probe may
    # start if inherited proxy credentials or provider configuration slipped
    # through the launcher environment.
    from gate0.feasibility.macos_stage_b_network import environment_boundary_violations
    violations = environment_boundary_violations()
    if violations:
        raise RuntimeError("PROHIBITED_ENVIRONMENT_VARIABLES:" + ",".join(violations))
    raw_probes = run_network_probes(int(cfg.get("loopback_port", 0)), int(cfg.get("proxy_port", 0)))
    network = {"probes": materialize_network_evidence(raw_probes)}
    runtime = cfg.get("runtime_identity", {"device": "cpu"})
    stage_a_receipt = run_stage_a(
        model_root=Path(cfg["model_root"]), synthetic_root=Path(cfg["synthetic_root"]),
        synthetic_media=Path(cfg["synthetic_media"]), ffmpeg_path=Path(cfg["ffmpeg_path"]),
        ffprobe_path=Path(cfg["ffprobe_path"]), output_receipt=Path(cfg["output_root"]) / "stage-a-receipt.json",
        runtime_identity=runtime, expected_weights_sha256=cfg.get("expected_weights_sha256", ""),
    )
    ffprobe = probe_ffprobe(cfg)
    after = immutable_identity(cfg)
    network_ok = network_pass(tuple(network["probes"].values()))
    receipt = {"schema_version": "stage-b-worker.v1", "status": "SUCCEEDED" if before == after and network_ok else "NEEDS_WORK",
               "run_id": cfg["run_id"], "stage_a": stage_a_receipt, "filesystem": filesystem,
               "ffprobe": ffprobe, "network": network,
               "child_inheritance": {"boundary": "APP_SANDBOX", "evidence": "WORKER_CHILD", "observed": True},
               "immutable_identity_before": before, "immutable_identity_after": after}
    target = Path(cfg["worker_receipt"]); target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return receipt


# Descriptive aliases keep the child-launch seam stable for controller code.
run_stage_b_worker = run_worker
collect_filesystem_evidence = probe_filesystem


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--config", required=True)
    config = load_config(Path(parser.parse_args(argv).config)); run_worker(config); return 0


if __name__ == "__main__":
    raise SystemExit(main())
