#!/usr/bin/env python3
"""Verify or recover the pinned, model-free VIP EG2 runtime foundation.

The tracked configuration is the authority for identities and commitments.
The user-local registry is discovery data only. This program never loads model
weights or performs inference.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parents[1]
CONFIG = REPO / "config/runtime/eg2-mps-py313-darwin-arm64.json"
DEFAULT_ROOT = Path.home() / "VIP-Workspace/runtime"
REGISTRY = DEFAULT_ROOT / "registry/resources.json"
MODEL_ID = "google/embeddinggemma-2"
MODEL_REVISION = "f9972ac22e696a105c482202646979e33e4b5a1e"
LOCK_DIGEST = "e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000"
LOCK_PATH = "requirements/vip-eg2-mps-py313-darwin-arm64.lock"
DIRECT_INPUT = "requirements/vip-eg2-mps-py313-darwin-arm64.in"


class Blocked(RuntimeError):
    """A closed, explicit refusal to mutate or use an unqualified resource."""


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_config(cfg: dict) -> None:
    runtime, model = cfg.get("runtime", {}), cfg.get("model", {})
    if cfg.get("schema_version") != 1:
        raise Blocked("UNSUPPORTED_CONFIG_SCHEMA")
    if model.get("id") != MODEL_ID or model.get("revision") != MODEL_REVISION:
        raise Blocked("UNAPPROVED_MODEL_REVISION")
    if runtime.get("lock_sha256") != LOCK_DIGEST:
        raise Blocked("UNAPPROVED_DEPENDENCY_LOCK")
    if runtime.get("lock_path") != LOCK_PATH or runtime.get("direct_requirements") != DIRECT_INPUT:
        raise Blocked("UNAPPROVED_DEPENDENCY_PATH")
    paths = [x.get("path") for x in model.get("artifacts", [])]
    if len(paths) != 12 or len(set(paths)) != 12:
        raise Blocked("ARTIFACT_ALLOWLIST_INVALID")
    for name in paths:
        pp = PurePosixPath(name)
        if pp.is_absolute() or ".." in pp.parts or "\\" in name:
            raise Blocked("ARTIFACT_PATH_INVALID")
    if cfg.get("authorization", {}).get("official_model_host") != "huggingface.co":
        raise Blocked("MODEL_SOURCE_NOT_APPROVED")


def check_platform(cfg: dict, os_name: str, architecture: str, python_version: str) -> None:
    runtime = cfg["runtime"]
    if (os_name, architecture, python_version) != (
        runtime["os"], runtime["architecture"], runtime["python_version"]
    ):
        raise Blocked("ARCHITECTURE_OR_PYTHON_MISMATCH")


def _model_entry(registry: dict) -> dict:
    return registry.get("resources", {}).get("eg2_native", {})


def _runtime_entry(registry: dict) -> dict:
    return registry.get("resources", {}).get("eg2_runtime", {})


def registry_model_path(cfg: dict, registry: dict, root: Path) -> Path:
    entry = _model_entry(registry)
    model = cfg["model"]
    expected_id = f"{model['id']}@{model['revision']}:safetensors:inventory-{model['canonical_inventory_sha256'][:8]}"
    if entry.get("logical_id") != expected_id or entry.get("model_id") != model["id"] or entry.get("revision") != model["revision"]:
        raise Blocked("REGISTRY_IDENTITY_MISMATCH")
    dest = Path(entry.get("path", "")).expanduser().resolve()
    runtime_root = Path(root).expanduser().resolve()
    if not dest.is_relative_to(runtime_root / "models"):
        raise Blocked("REGISTRY_DESTINATION_OUTSIDE_MODEL_ROOT")
    return dest


def verify_model(cfg: dict, model_path: Path) -> dict:
    allowed = {x["path"] for x in cfg["model"]["artifacts"]}
    observed_files = {p.relative_to(model_path).as_posix() for p in Path(model_path).rglob("*") if p.is_file()}
    if observed_files - allowed:
        raise Blocked("UNEXPECTED_MODEL_ARTIFACTS")
    inventory = []
    model_root = Path(model_path).resolve()
    for entry in cfg["model"]["artifacts"]:
        path = model_root / entry["path"]
        cursor = path
        while cursor != model_root:
            if cursor.is_symlink():
                raise Blocked(f"ARTIFACT_SYMLINK_NOT_ALLOWED:{entry['path']}")
            cursor = cursor.parent
        if path.is_symlink():
            raise Blocked(f"ARTIFACT_SYMLINK_NOT_ALLOWED:{entry['path']}")
        if not path.is_file():
            raise Blocked(f"ARTIFACT_MISSING:{entry['path']}")
        observed = sha256(path)
        if observed != entry["sha256"] or path.stat().st_size != entry["size_bytes"]:
            raise Blocked(f"ARTIFACT_DIGEST_MISMATCH:{entry['path']}")
        inventory.append({
            "expected_sha256": entry["expected_sha256"],
            "matched_prior_commitment": entry["matched_prior_commitment"],
            "observed_sha256": observed,
            "path": entry["path"],
            "upstream_authenticity_established": entry["upstream_authenticity_established"],
        })
    if len(inventory) != 12:
        raise Blocked("CANONICAL_INVENTORY_INVALID")
    canonical = json.dumps(inventory, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    if digest != cfg["model"]["canonical_inventory_sha256"]:
        raise Blocked("CANONICAL_INVENTORY_MISMATCH")
    return {"status": "MODEL_ARTIFACT_VERIFIED", "inventory_sha256": digest}


def verify_lock(lock: Path, expected: str) -> None:
    if not Path(lock).is_file() or sha256(Path(lock)) != expected:
        raise Blocked("LOCK_DIGEST_MISMATCH")


def verify_source_binding(executable: Path, repo: Path, *, import_package: bool = False) -> Path:
    repo = Path(repo).resolve()
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(repo / "src"), str(repo / "experiments")))
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    expression = (
        "import pathlib,vip_fvs; print(pathlib.Path(vip_fvs.__file__).resolve())"
        if import_package else
        "import importlib.util,pathlib; s=importlib.util.find_spec('vip_fvs'); print(pathlib.Path(s.origin).resolve() if s and s.origin else '')"
    )
    cp = subprocess.run(
        [str(executable), "-c", expression],
        cwd=repo, env=env, capture_output=True, text=True,
    )
    expected = (repo / "src/vip_fvs/__init__.py").resolve()
    if cp.returncode or not cp.stdout.strip() or Path(cp.stdout.strip()).resolve() != expected:
        raise Blocked("WORKTREE_SOURCE_BINDING_MISMATCH")
    return expected


def verify_environment(cfg: dict, entry: dict, *, root: Path = DEFAULT_ROOT) -> dict:
    logical_id = entry.get("logical_id", "")
    allowed_runtime_id = cfg["runtime"]["id"]
    if logical_id != allowed_runtime_id and not logical_id.startswith(allowed_runtime_id + "-recovered-"):
        raise Blocked("RUNTIME_IDENTITY_MISMATCH")
    if entry.get("lock_sha256") != cfg["runtime"]["lock_sha256"]:
        raise Blocked("RUNTIME_LOCK_IDENTITY_MISMATCH")
    exe = Path(entry.get("python", "")).expanduser()
    declared_env = Path(entry.get("path", "")).expanduser()
    if os.path.abspath(exe) != os.path.abspath(declared_env / "bin/python"):
        raise Blocked("RUNTIME_INTERPRETER_PATH_MISMATCH")
    if not exe.is_file():
        raise Blocked("RUNTIME_INTERPRETER_MISSING")
    root = Path(root).expanduser().resolve()
    lock = Path(cfg["runtime"]["lock_path"])
    if not lock.is_absolute():
        lock = REPO / lock
    verify_lock(lock, cfg["runtime"]["lock_sha256"])
    probe = "import importlib.metadata as m, json, platform, torch; import PIL; print(json.dumps({'python':platform.python_version(),'os':platform.system(),'architecture':platform.machine(),'packages':{k:m.version(k) for k in %r},'mps_built':torch.backends.mps.is_built(),'mps_available':torch.backends.mps.is_available()}))" % list(cfg["runtime"]["packages"])
    verify_env = os.environ.copy()
    verify_env["PYTHONDONTWRITEBYTECODE"] = "1"
    cp = subprocess.run([str(exe), "-c", probe], env=verify_env, check=False, capture_output=True, text=True)
    if cp.returncode:
        raise Blocked("RUNTIME_IMPORT_OR_METADATA_FAILURE:" + cp.stderr[-500:])
    observed = json.loads(cp.stdout)
    if (observed["python"], observed["os"], observed["architecture"]) != (cfg["runtime"]["python_version"], cfg["runtime"]["os"], cfg["runtime"]["architecture"]):
        raise Blocked("RUNTIME_PLATFORM_MISMATCH")
    if observed["packages"] != cfg["runtime"]["packages"]:
        raise Blocked("RUNTIME_PACKAGE_IDENTITY_MISMATCH")
    if not observed["mps_built"] or not observed["mps_available"]:
        raise Blocked("MPS_BACKEND_UNAVAILABLE")
    if not Path(entry.get("path", "")).expanduser().resolve().is_relative_to(root / "environments"):
        raise Blocked("RUNTIME_PATH_OUTSIDE_ROOT")
    uv = shutil.which("uv")
    if uv:
        check = subprocess.run([uv, "pip", "check", "--python", str(exe)], capture_output=True, text=True)
        if check.returncode:
            raise Blocked("DEPENDENCY_CONSISTENCY_FAILURE:" + check.stdout[-400:] + check.stderr[-400:])
    else:
        raise Blocked("UV_UNAVAILABLE_FOR_DEPENDENCY_CHECK")
    verify_source_binding(exe, REPO, import_package=True)
    return {"status": "ENV_READY_MODEL_FREE", "python": str(exe), "packages": observed["packages"], "lock_sha256": cfg["runtime"]["lock_sha256"]}


@contextlib.contextmanager
def exclusive_lock(path: Path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.mkdir()
    except FileExistsError as exc:
        raise Blocked("RECOVERY_ALREADY_LOCKED") from exc
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            path.rmdir()


def atomic_json(path: Path, value: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
        directory_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(tmp)
        raise


def obtain_artifact(cfg: dict, artifact: dict, dest: Path, source_dirs: list[Path], *, offline: bool, fetch) -> None:
    for source in source_dirs:
        candidate = Path(source) / artifact["path"]
        if candidate.is_file() and candidate.stat().st_size == artifact["size_bytes"] and sha256(candidate) == artifact["sha256"]:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(candidate, dest)
            return
    if offline:
        raise Blocked(f"OFFLINE_ARTIFACT_UNAVAILABLE:{artifact['path']}")
    url = f"https://huggingface.co/{MODEL_ID}/resolve/{MODEL_REVISION}/{artifact['path']}"
    fetch(url, dest)
    if dest.stat().st_size != artifact["size_bytes"] or sha256(dest) != artifact["sha256"]:
        raise Blocked(f"ARTIFACT_DIGEST_MISMATCH:{artifact['path']}")


def fetch_official(url: str, dest: Path) -> None:
    if not url.startswith(f"https://huggingface.co/{MODEL_ID}/resolve/{MODEL_REVISION}/"):
        raise Blocked("MODEL_SOURCE_NOT_APPROVED")
    req = urllib.request.Request(url, headers={"User-Agent": "VIP-persistent-runtime-bootstrap/1"})
    with urllib.request.urlopen(req, timeout=60) as response, Path(dest).open("wb") as out:
        shutil.copyfileobj(response, out)


def recover_model(cfg: dict, published: Path, staging: Path, registry_path: Path, *, root=DEFAULT_ROOT, source_dirs=(), fetch=fetch_official, inventory_verifier=None, offline=False) -> dict:
    registry = json.loads(Path(registry_path).read_text())
    if registry_model_path(cfg, registry, root) != Path(published).resolve():
        raise Blocked("REGISTRY_DESTINATION_MISMATCH")
    # Any present wrong file is a tamper/mismatch signal, never a repair trigger.
    published = Path(published)
    for artifact in cfg["model"]["artifacts"]:
        p = published / artifact["path"]
        if p.exists() and (not p.is_file() or p.stat().st_size != artifact["size_bytes"] or sha256(p) != artifact["sha256"]):
            raise Blocked(f"ARTIFACT_DIGEST_MISMATCH:{artifact['path']}")
    attempt = Path(staging) / ("model-" + str(time.time_ns()))
    attempt.mkdir(parents=True, exist_ok=False)
    try:
        for artifact in cfg["model"]["artifacts"]:
            target = attempt / artifact["path"]
            current = published / artifact["path"]
            if current.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(current, target)
            else:
                obtain_artifact(cfg, artifact, target, list(source_dirs), offline=offline, fetch=fetch)
        if inventory_verifier is not None and not inventory_verifier(attempt):
            raise Blocked("CANONICAL_INVENTORY_MISMATCH")
        if len(cfg["model"]["artifacts"]) != 12:
            raise Blocked("CANONICAL_INVENTORY_MISMATCH")
        inventory = [{"expected_sha256": x["expected_sha256"], "matched_prior_commitment": x["matched_prior_commitment"], "observed_sha256": sha256(attempt / x["path"]), "path": x["path"], "upstream_authenticity_established": x["upstream_authenticity_established"]} for x in cfg["model"]["artifacts"]]
        digest = hashlib.sha256(json.dumps(inventory, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
        if digest != cfg["model"]["canonical_inventory_sha256"]:
            raise Blocked("CANONICAL_INVENTORY_MISMATCH")
        final = published.with_name(published.name + ".recovered-" + str(time.time_ns()))
        os.replace(attempt, final)
        updated = json.loads(Path(registry_path).read_text())
        updated_entry = _model_entry(updated)
        updated_entry["path"] = str(final)
        updated_entry["status"] = "ARTIFACT_VERIFIED"
        atomic_json(registry_path, updated)
        return {"status": "MODEL_ARTIFACT_VERIFIED", "path": str(final)}
    except Exception as exc:
        with contextlib.suppress(Exception):
            (attempt / "INCOMPLETE.json").write_text(json.dumps({"state": "INCOMPLETE", "reason": str(exc)}, indent=2) + "\n")
        if isinstance(exc, Blocked):
            raise
        raise Blocked("MODEL_RECOVERY_INCOMPLETE:" + str(exc)) from exc


def recover_environment(cfg: dict, entry: dict, root: Path, uv: str, offline=False) -> dict:
    verify_lock(REPO / cfg["runtime"]["lock_path"], cfg["runtime"]["lock_sha256"])
    base_interpreter = Path(entry.get("base_interpreter", "")).expanduser().resolve()
    if not base_interpreter.is_file():
        raise Blocked("BASE_INTERPRETER_UNAVAILABLE")
    managed_python_root = (Path.home() / ".local/share/uv/python").resolve()
    if not base_interpreter.is_relative_to(managed_python_root):
        raise Blocked("BASE_INTERPRETER_OUTSIDE_APPROVED_MANAGED_ROOT")
    try:
        identity = json.loads(subprocess.check_output([str(base_interpreter), "-c", "import json,platform;print(json.dumps({'python':platform.python_version(),'os':platform.system(),'architecture':platform.machine()}))"], text=True))
        check_platform(cfg, identity["os"], identity["architecture"], identity["python"])
    except (OSError, subprocess.CalledProcessError) as exc:
        raise Blocked("BASE_INTERPRETER_UNVERIFIABLE") from exc
    parent = Path(root) / "environments"
    parent.mkdir(parents=True, exist_ok=True)
    candidate = parent / (cfg["runtime"]["id"] + "-recovered-" + str(time.time_ns()))
    stage = Path(root) / "staging" / candidate.name
    stage.mkdir(parents=True, exist_ok=False)
    py = candidate / "bin/python"
    try:
        cp = subprocess.run([uv, "venv", "--python", str(base_interpreter), str(candidate)], capture_output=True, text=True)
        if cp.returncode:
            raise Blocked("VENV_CREATE_FAILED:" + cp.stderr[-500:])
        env = os.environ.copy()
        env["UV_INDEX_URL"] = "https://pypi.org/simple"
        env["UV_CACHE_DIR"] = str(Path(root) / "cache/uv")
        if offline:
            env["UV_OFFLINE"] = "1"
        cp = subprocess.run([uv, "pip", "sync", "--python", str(py), "--require-hashes", str(REPO / cfg["runtime"]["lock_path"])], env=env, capture_output=True, text=True)
        if cp.returncode:
            raise Blocked("LOCK_SYNC_FAILED:" + cp.stderr[-500:])
        new = dict(entry, logical_id=candidate.name, path=str(candidate), python=str(py))
        verify_environment(cfg, new, root=root)
        return {"status": "ENV_READY_MODEL_FREE", "entry": new}
    except Exception as exc:
        (stage / "INCOMPLETE.json").write_text(json.dumps({"state": "INCOMPLETE", "reason": str(exc)}, indent=2) + "\n")
        if isinstance(exc, Blocked):
            raise
        raise Blocked("ENVIRONMENT_RECOVERY_INCOMPLETE:" + str(exc)) from exc


def run(cfg: dict, registry: dict, *, recover=False, root=DEFAULT_ROOT, registry_path=REGISTRY, offline=False) -> dict:
    validate_config(cfg)
    model_path = registry_model_path(cfg, registry, root)
    env_entry = _runtime_entry(registry)
    try:
        model_result = verify_model(cfg, model_path)
        env_result = verify_environment(cfg, env_entry, root=Path(root))
        return {"status": "READY_MODEL_FREE", "model": model_result, "environment": env_result, "model_load": "NOT_PERFORMED", "inference": "NOT_PERFORMED"}
    except Blocked as first:
        if not recover:
            raise
        if "DIGEST_MISMATCH" in str(first) or "IDENTITY_MISMATCH" in str(first):
            raise
    root = Path(root)
    with exclusive_lock(root / "locks/env_admin.lock"):
        fresh = json.loads(Path(registry_path).read_text())
        model_path = registry_model_path(cfg, fresh, root)
        try:
            model_result = verify_model(cfg, model_path)
        except Blocked as missing:
            if "ARTIFACT_MISSING:" not in str(missing):
                raise
            model_result = recover_model(
                cfg, model_path, root / "staging", registry_path, root=root,
                source_dirs=[Path.home() / "embeddinggemma-2-onnx", root / "cache/models"],
                offline=offline,
            )
            fresh = json.loads(Path(registry_path).read_text())
        env_entry = _runtime_entry(fresh)
        try:
            env_result = verify_environment(cfg, env_entry, root=root)
        except Blocked:
            uv = shutil.which("uv")
            if not uv:
                raise Blocked("UV_NOT_REGISTERED")
            env_result = recover_environment(cfg, env_entry, root, uv, offline=offline)
            fresh["resources"]["eg2_runtime"] = env_result["entry"]
        atomic_json(registry_path, fresh)
        return {"status": "READY_MODEL_FREE", "model": model_result, "environment": env_result, "model_load": "NOT_PERFORMED", "inference": "NOT_PERFORMED"}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--registry", type=Path, default=REGISTRY)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--recover", action="store_true", help="authorize exact-scope local recovery")
    parser.add_argument("--offline", action="store_true", help="prohibit network recovery")
    args = parser.parse_args(argv)
    try:
        result = run(json.loads(args.config.read_text()), json.loads(args.registry.read_text()), recover=args.recover, root=args.root, registry_path=args.registry, offline=args.offline)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (Blocked, OSError, ValueError, KeyError) as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc), "model_load": "NOT_PERFORMED", "inference": "NOT_PERFORMED"}, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
