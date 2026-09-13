#!/usr/bin/env python3
"""Run the already-built signed Stage-B app twice and close its evidence.

This is deliberately a controller, not a build system: it refuses relative
paths and has no build, SwiftPM, or codesign-mutating operation.  Each attempt
gets a fresh output root; the app bundle digest is bound before and after both
attempts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import time
from typing import Any, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CERT = "/usr/bin/codesign"


def sha256_path(path: Path) -> str:
    """Hash a file or deterministic directory tree, including relative names."""
    path = path.resolve()
    if path.is_file():
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    if not path.is_dir():
        raise ValueError(f"PATH_NOT_FOUND:{path}")
    digest = hashlib.sha256()
    for child in sorted((p for p in path.rglob("*") if p.is_file()), key=lambda p: str(p.relative_to(path))):
        digest.update(str(child.relative_to(path)).encode("utf-8"))
        digest.update(sha256_path(child).encode("ascii"))
    return digest.hexdigest()


def absolute(path: str, label: str) -> Path:
    value = Path(path)
    if not value.is_absolute():
        raise ValueError(f"{label.upper()}_MUST_BE_ABSOLUTE")
    return value.resolve()


def absolute_preserve_symlink(path: str, label: str) -> Path:
    """Validate an absolute executable path without collapsing venv links."""
    value = Path(path)
    if not value.is_absolute():
        raise ValueError(f"{label.upper()}_MUST_BE_ABSOLUTE")
    return value.absolute()


def app_executable(app: Path) -> Path:
    executable = app / "Contents" / "MacOS" / "StageBSandboxRunner" if app.is_dir() else app
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise ValueError(f"SIGNED_APP_EXECUTABLE_MISSING:{executable}")
    return executable


def _run(argv: Sequence[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(list(argv), capture_output=True, text=True, check=check)


def inspect_signature(app: Path, codesign: Path = Path(DEFAULT_CERT)) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Observe codesign metadata without changing the bundle."""
    if not codesign.is_absolute():
        raise ValueError("CODESIGN_MUST_BE_ABSOLUTE")
    try:
        _run((str(codesign), "--verify", "--strict", "--verbose=4", str(app)))
        detail = _run((str(codesign), "-dvvv", str(app)), check=False)
        requirement = _run((str(codesign), "-d", "-r-", str(app)), check=False)
        entitlement = _run((str(codesign), "-d", "--entitlements", ":-", str(app)), check=False)
    except OSError as exc:
        raise ValueError(f"CODESIGN_OBSERVATION_FAILED:{exc}") from exc
    if detail.returncode or requirement.returncode:
        raise ValueError("SIGNATURE_NOT_VALID")
    identity = next((line.split("=", 1)[1] for line in detail.stderr.splitlines() if line.startswith("Authority=") and "=" in line), "")
    designated = requirement.stderr.strip() or requirement.stdout.strip()
    if not identity or not designated:
        raise ValueError("SIGNING_IDENTITY_NOT_OBSERVED")
    raw = entitlement.stdout.encode() if entitlement.stdout.strip() else entitlement.stderr.encode()
    entitlements: dict[str, Any] = {}
    try:
        start, end = raw.find(b"<?xml"), raw.find(b"</plist>")
        if start >= 0 and end >= 0:
            entitlements = dict(plistlib.loads(raw[start:end + len(b"</plist>")]))
    except (ValueError, plistlib.InvalidFileException):
        entitlements = {}
    normalized = {
        "app_sandbox": entitlements.get("com.apple.security.app-sandbox") is True,
        "network_client": entitlements.get("com.apple.security.network.client", False) is True,
        "network_server": entitlements.get("com.apple.security.network.server", False) is True,
        "inherit": entitlements.get("com.apple.security.inherit", False) is True,
        "raw": entitlements,
    }
    return (
        {"signature_status": "VALID", "identity": identity, "designated_requirement": designated},
        {"app_sandbox": normalized["app_sandbox"]},
        normalized,
    )


def launch_sentinel(script: Path, duration: float = 120.0) -> tuple[subprocess.Popen[str], dict[str, int]]:
    if not script.is_absolute():
        raise ValueError("SENTINEL_MUST_BE_ABSOLUTE")
    proc = subprocess.Popen([sys.executable, str(script), "--duration", str(duration)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert proc.stdout is not None
    line = proc.stdout.readline()
    if not line:
        stderr = proc.stderr.read() if proc.stderr else ""
        proc.kill()
        raise ValueError(f"SENTINEL_PORTS_NOT_OBSERVED:{stderr.strip()}")
    try:
        ports = json.loads(line)["listeners"]
        result = {"loopback": int(ports["loopback"]), "proxy": int(ports["proxy"])}
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        proc.kill()
        raise ValueError("SENTINEL_PORTS_INVALID") from exc
    return proc, result


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"JSON_READ_FAILED:{path}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"JSON_MUST_BE_OBJECT:{path}")
    return value


def run_attempt(*, app: Path, repeat_root: Path, config: Mapping[str, Any], sentinel: Path,
                signing: Mapping[str, Any], bundle: Mapping[str, Any], entitlements: Mapping[str, Any],
                wrapper: Path, run_id: str, repeatability: Mapping[str, Any]) -> Path:
    from gate0.feasibility.macos_stage_b_receipt import assemble_stage_b_receipt

    repeat_root.mkdir(parents=True, exist_ok=False)
    sentinel_process, ports = launch_sentinel(sentinel)
    try:
        actual = dict(config)
        actual.update({"run_id": run_id, "output_root": str(repeat_root),
                       "worker_receipt": str(repeat_root / "worker.json"),
                       "runner_attestation": str(repeat_root / "runner.json"),
                       "loopback_port": ports["loopback"], "proxy_port": ports["proxy"]})
        config_path = repeat_root / "config.json"
        config_path.write_text(json.dumps(actual, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        executable = app_executable(app)
        result = _run((str(executable), str(config_path)), check=False)
        (repeat_root / "controller.stdout.log").write_text(result.stdout or "", encoding="utf-8")
        (repeat_root / "controller.stderr.log").write_text(result.stderr or "", encoding="utf-8")
        if result.returncode:
            raise ValueError(f"SIGNED_APP_FAILED:{result.returncode}")
        worker = _read_json(repeat_root / "worker.json")
        attestation = _read_json(repeat_root / "runner.json")
        filesystem = worker.get("filesystem", {})
        # Receipt assembly owns schema semantics; this explicit mapping keeps
        # the controller from inventing denial evidence.
        receipt = assemble_stage_b_receipt(
            run_id=run_id, worker_receipt=worker, runner_attestation=attestation,
            signing=signing, bundle=bundle, entitlements=entitlements,
            prohibited_actions={"protected_media": False, "provider_cloud": False, "mps_cuda": False,
                                "issue17": False, "gate_promotion": False, "model_mutation": False,
                                "network_extension": False, "system_filtering": False},
            repeatability={"app_digest": sha256_path(app), "signature_identity": signing["identity"],
                           "entitlements_digest": hashlib.sha256(json.dumps(entitlements, sort_keys=True).encode()).hexdigest(),
                           **dict(repeatability)},
        )
        receipt_path = repeat_root / "receipt.json"
        receipt_path.write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        return receipt_path
    finally:
        sentinel_process.terminate()
        try:
            sentinel_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            sentinel_process.kill()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", required=True)
    parser.add_argument("--output-root", required=True)
    parser.add_argument("--repo-root", default=str(ROOT))
    parser.add_argument("--config-template")
    parser.add_argument("--signing-metadata")
    parser.add_argument("--bundle-metadata")
    parser.add_argument("--entitlements-metadata")
    parser.add_argument("--python-executable")
    parser.add_argument("--model-root")
    parser.add_argument("--synthetic-root")
    parser.add_argument("--synthetic-media")
    parser.add_argument("--ffmpeg")
    parser.add_argument("--ffprobe")
    parser.add_argument("--deny-root")
    parser.add_argument("--expected-weights-sha256", default="")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--sentinel", default=str(ROOT / "scripts" / "stage-b-loopback-sentinel.py"))
    parser.add_argument("--verifier-wrapper", default=str(ROOT / "scripts" / "run-stage-b-feasibility.sh"))
    parser.add_argument("--codesign", default=DEFAULT_CERT)
    args = parser.parse_args(argv)
    try:
        app = absolute(args.app, "app"); output = absolute(args.output_root, "output_root")
        sentinel = absolute(args.sentinel, "sentinel"); wrapper = absolute(args.verifier_wrapper, "verifier_wrapper")
        if not wrapper.is_file() or not os.access(wrapper, os.X_OK):
            raise ValueError("VERIFIER_WRAPPER_MISSING")
        executable = app_executable(app)
        before = sha256_path(app)
        signing, bundle, entitlements = inspect_signature(app, absolute(args.codesign, "codesign"))
        if metadata:
            for key, observed in (("signing", signing), ("bundle", bundle), ("entitlements", entitlements)):
                supplied = metadata.get(key)
                if supplied is not None and supplied != observed:
                    raise ValueError(f"{key.upper()}_METADATA_MISMATCH")
        run_id = args.run_id or f"stage-b-{int(time.time())}"
        template = _read_json(absolute(args.config_template, "config_template")) if args.config_template else {}
        metadata = {}
        for option, key in ((args.signing_metadata, "signing"), (args.bundle_metadata, "bundle"), (args.entitlements_metadata, "entitlements")):
            if option:
                metadata[key] = _read_json(absolute(option, key + "_metadata"))
        values = {key: getattr(args, key) or template.get(key) for key in
                  ("repo_root", "python_executable", "model_root", "synthetic_root", "synthetic_media", "ffmpeg", "ffprobe", "deny_root")}
        if any(not value for value in values.values()):
            raise ValueError("CONFIG_TEMPLATE_FIELDS_MISSING")
        config = {key: str(absolute(values[key], key)) for key in
                  ("repo_root", "model_root", "synthetic_root", "synthetic_media", "ffmpeg", "ffprobe", "deny_root")}
        config["python_executable"] = str(absolute_preserve_symlink(values["python_executable"], "python_executable"))
        config["ffmpeg_path"], config["ffprobe_path"] = config.pop("ffmpeg"), config.pop("ffprobe")
        config["expected_weights_sha256"] = args.expected_weights_sha256
        output.mkdir(parents=True, exist_ok=False)
        receipts = []
        for number in (1, 2):
            repeat_root = output / f"repeat-{number}"
            receipts.append(run_attempt(app=app, repeat_root=repeat_root, config=config, sentinel=sentinel,
                                        signing=signing, bundle=bundle, entitlements=entitlements,
                                        wrapper=wrapper, run_id=run_id, repeatability={}))
        after = sha256_path(app)
        if before != after:
            raise ValueError("SIGNED_APP_MUTATED")
        verify = _run((str(wrapper), str(receipts[0]), str(receipts[1])), check=False)
        (output / "verifier.stdout.log").write_text(verify.stdout or "", encoding="utf-8")
        (output / "verifier.stderr.log").write_text(verify.stderr or "", encoding="utf-8")
        if verify.returncode:
            raise ValueError(f"VERIFIER_FAILED:{verify.returncode}")
        summary = {"status": "PASS", "app_sha256_before": before, "app_sha256_after": after,
                   "receipts": [str(p) for p in receipts], "verifier": "PASS"}
        (output / "controller-summary.json").write_text(json.dumps(summary, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(summary, sort_keys=True))
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"BLOCKED:{exc}", file=sys.stderr)
        return 20


if __name__ == "__main__":
    raise SystemExit(main())
