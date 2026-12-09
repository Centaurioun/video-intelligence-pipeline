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
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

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
    try:
        approved = json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Blocked("APPROVED_RUNTIME_PROFILE_UNAVAILABLE") from exc
    if cfg != approved:
        raise Blocked("UNAPPROVED_RUNTIME_PROFILE")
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


def _absolute(path: Path) -> Path:
    return Path(os.path.abspath(Path(path).expanduser()))


def ensure_no_symlink_components(path: Path, *, stop_at: Path | None = None) -> None:
    path = _absolute(path)
    stop = _absolute(stop_at) if stop_at is not None else Path(path.anchor)
    current = path
    while True:
        if current.is_symlink():
            raise Blocked(f"RUNTIME_PATH_SYMLINK:{current}")
        if current == stop or current.parent == current:
            break
        current = current.parent


def validate_runtime_root(root: Path, *, create: bool = False) -> Path:
    root = _absolute(root)
    if root.is_symlink():
        raise Blocked("RUNTIME_ROOT_SYMLINK")
    if create:
        root.mkdir(parents=True, exist_ok=True)
    if root.exists() and not root.is_dir():
        raise Blocked("RUNTIME_ROOT_NOT_DIRECTORY")
    # macOS temporary directories commonly traverse /var -> /private/var;
    # use the resolved root as the trust boundary and inspect descendants only.
    return root.resolve(strict=False)


def validate_registry_path(root: Path, registry_path: Path, *, create: bool = False) -> Path:
    root = validate_runtime_root(root, create=create)
    expected = root / "registry/resources.json"
    candidate = _absolute(registry_path)
    if candidate.resolve(strict=False) != expected:
        raise Blocked("REGISTRY_PATH_OUTSIDE_RUNTIME_ROOT")
    ensure_no_symlink_components(expected, stop_at=root)
    if create:
        expected.parent.mkdir(parents=True, exist_ok=True)
    return expected


def validate_runtime_subpath(root: Path, path: Path, allowed_parent: str, *, create: bool = False) -> Path:
    root = validate_runtime_root(root, create=create)
    allowed = root / allowed_parent
    lexical_target = _absolute(path)
    if lexical_target.is_symlink():
        raise Blocked("RUNTIME_PATH_SYMLINK")
    target = lexical_target.resolve(strict=False)
    if not target.is_relative_to(allowed):
        raise Blocked(f"RUNTIME_DESTINATION_OUTSIDE_{allowed_parent.upper()}")
    if create:
        target.mkdir(parents=True, exist_ok=True)
    return target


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
    runtime_root = validate_runtime_root(root)
    dest = _absolute(Path(entry.get("path", ""))).resolve(strict=False)
    if not dest.is_relative_to(runtime_root / "models"):
        raise Blocked("REGISTRY_DESTINATION_OUTSIDE_MODEL_ROOT")
    ensure_no_symlink_components(dest, stop_at=runtime_root)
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


def locked_package_versions(lock: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in Path(lock).read_text(encoding="utf-8").splitlines():
        match = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s\\]+)(?:\s+\\)?$", line)
        if not match:
            continue
        name = re.sub(r"[-_.]+", "-", match.group(1)).lower()
        if name in result:
            raise Blocked("LOCK_DUPLICATE_PACKAGE_IDENTITY")
        result[name] = match.group(2)
    if not result:
        raise Blocked("LOCK_PACKAGE_INVENTORY_EMPTY")
    return result


def verify_source_binding(executable: Path, repo: Path, *, import_package: bool = False) -> Path:
    repo = Path(repo).resolve()
    env = {"PATH": os.defpath, "HOME": str(Path.home()), "PYTHONPATH": os.pathsep.join((str(repo / "src"), str(repo / "experiments"))), "PYTHONDONTWRITEBYTECODE": "1"}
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
    if re.fullmatch(re.escape(allowed_runtime_id) + r"(?:-recovered-[0-9]+)?", logical_id) is None:
        raise Blocked("RUNTIME_IDENTITY_MISMATCH")
    if entry.get("lock_sha256") != cfg["runtime"]["lock_sha256"]:
        raise Blocked("RUNTIME_LOCK_IDENTITY_MISMATCH")
    root = validate_runtime_root(root)
    environments = root / "environments"
    ensure_no_symlink_components(environments, stop_at=root)
    logical_path = environments / logical_id
    declared_env = _absolute(Path(entry.get("path", ""))).resolve(strict=False)
    if declared_env != logical_path:
        if not declared_env.is_relative_to(environments):
            raise Blocked("RUNTIME_PATH_OUTSIDE_ROOT")
        raise Blocked("RUNTIME_PATH_IDENTITY_MISMATCH")
    ensure_no_symlink_components(declared_env, stop_at=root)
    exe = _absolute(Path(entry.get("python", "")))
    if exe != declared_env / "bin/python":
        raise Blocked("RUNTIME_INTERPRETER_PATH_MISMATCH")
    ensure_no_symlink_components(exe.parent, stop_at=root)
    if exe.is_symlink():
        managed_root = _absolute(Path.home() / ".local/share/uv/python")
        target = exe.resolve(strict=False)
        if not target.is_relative_to(managed_root):
            raise Blocked("RUNTIME_INTERPRETER_TARGET_OUTSIDE_MANAGED_ROOT")
    if not exe.is_file():
        raise Blocked("RUNTIME_INTERPRETER_MISSING")
    lock = Path(cfg["runtime"]["lock_path"])
    if not lock.is_absolute():
        lock = REPO / lock
    verify_lock(lock, cfg["runtime"]["lock_sha256"])
    locked = locked_package_versions(lock)
    probe = "import importlib.metadata as m, json, platform, torch; import PIL; print(json.dumps({'python':platform.python_version(),'os':platform.system(),'architecture':platform.machine(),'packages':{k:m.version(k) for k in %r},'mps_built':torch.backends.mps.is_built(),'mps_available':torch.backends.mps.is_available()}))" % list(locked)
    verify_env = {"PATH": os.defpath, "HOME": str(Path.home()), "PYTHONDONTWRITEBYTECODE": "1"}
    cp = subprocess.run([str(exe), "-c", probe], env=verify_env, check=False, capture_output=True, text=True)
    if cp.returncode:
        raise Blocked("RUNTIME_IMPORT_OR_METADATA_FAILURE:" + cp.stderr[-500:])
    observed = json.loads(cp.stdout)
    if (observed["python"], observed["os"], observed["architecture"]) != (cfg["runtime"]["python_version"], cfg["runtime"]["os"], cfg["runtime"]["architecture"]):
        raise Blocked("RUNTIME_PLATFORM_MISMATCH")
    actual_locked = {re.sub(r"[-_.]+", "-", k).lower(): v for k, v in observed["packages"].items()}
    expected_locked = {re.sub(r"[-_.]+", "-", k).lower(): v for k, v in locked.items()}
    if actual_locked != expected_locked:
        raise Blocked("RUNTIME_LOCK_PACKAGE_MISMATCH")
    if not observed["mps_built"] or not observed["mps_available"]:
        raise Blocked("MPS_BACKEND_UNAVAILABLE")
    uv = shutil.which("uv")
    if uv:
        check = subprocess.run([uv, "pip", "check", "--python", str(exe)], env=verify_env, capture_output=True, text=True)
        if check.returncode:
            raise Blocked("DEPENDENCY_CONSISTENCY_FAILURE:" + check.stdout[-400:] + check.stderr[-400:])
    else:
        raise Blocked("UV_UNAVAILABLE_FOR_DEPENDENCY_CHECK")
    verify_source_binding(exe, REPO, import_package=True)
    return {"status": "ENV_READY_MODEL_FREE", "python": str(exe), "packages": observed["packages"], "lock_sha256": cfg["runtime"]["lock_sha256"]}


@contextlib.contextmanager
def exclusive_lock(path: Path):
    path = Path(path)
    # Callers validate the runtime root and lock directory before acquiring.
    if path.is_symlink():
        raise Blocked("RECOVERY_LOCK_SYMLINK")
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
    ensure_no_symlink_components(path.parent)
    if path.is_symlink():
        raise Blocked("REGISTRY_FILE_SYMLINK")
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
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://huggingface.co/{MODEL_ID}/resolve/{MODEL_REVISION}/{artifact['path']}"
    fetch(url, dest)
    if dest.stat().st_size != artifact["size_bytes"] or sha256(dest) != artifact["sha256"]:
        raise Blocked(f"ARTIFACT_DIGEST_MISMATCH:{artifact['path']}")


class ApprovedRedirectHandler(urllib.request.HTTPRedirectHandler):
    approved_hosts = {"huggingface.co", "cdn-lfs.huggingface.co", "cdn-lfs-us-1.hf.co", "cas-bridge.xethub.hf.co"}

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urlparse(newurl)
        if parsed.scheme != "https" or parsed.hostname not in self.approved_hosts or parsed.username or parsed.password or parsed.port not in (None, 443):
            raise Blocked("UNAPPROVED_MODEL_REDIRECT")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_official(url: str, dest: Path) -> None:
    if not url.startswith(f"https://huggingface.co/{MODEL_ID}/resolve/{MODEL_REVISION}/"):
        raise Blocked("MODEL_SOURCE_NOT_APPROVED")
    req = urllib.request.Request(url, headers={"User-Agent": "VIP-persistent-runtime-bootstrap/1"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), ApprovedRedirectHandler())
    with opener.open(req, timeout=60) as response, Path(dest).open("wb") as out:
        shutil.copyfileobj(response, out)


def uv_recovery_environment(root: Path, *, offline: bool) -> dict[str, str]:
    root = validate_runtime_root(root, create=True)
    stage = validate_runtime_subpath(root, root / "staging", "staging", create=True)
    cache = validate_runtime_subpath(root, root / "cache/uv", "cache", create=True)
    env = {
        "PATH": os.defpath,
        "HOME": str(Path.home()),
        "TMPDIR": str(stage),
        "UV_NO_CONFIG": "1",
        "UV_PYTHON_DOWNLOADS": "never",
        "UV_INDEX_URL": "https://pypi.org/simple",
        "UV_CACHE_DIR": str(cache),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    if offline:
        env["UV_OFFLINE"] = "1"
    return env


def recover_model(cfg: dict, published: Path, staging: Path, registry_path: Path, *, root=DEFAULT_ROOT, source_dirs=(), fetch=fetch_official, inventory_verifier=None, offline=False) -> dict:
    validate_config(cfg)
    root = validate_runtime_root(root)
    registry_path = validate_registry_path(root, registry_path)
    published = validate_runtime_subpath(root, published, "models")
    staging = validate_runtime_subpath(root, staging, "staging", create=True)
    registry = json.loads(Path(registry_path).read_text())
    if registry_model_path(cfg, registry, root) != _absolute(published):
        raise Blocked("REGISTRY_DESTINATION_MISMATCH")
    # Any present wrong file is a tamper/mismatch signal, never a repair trigger.
    published = Path(published)
    for artifact in cfg["model"]["artifacts"]:
        p = published / artifact["path"]
        if p.is_symlink():
            raise Blocked(f"ARTIFACT_SYMLINK_NOT_ALLOWED:{artifact['path']}")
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
        verify_model(cfg, attempt)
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
    root = validate_runtime_root(root, create=True)
    parent = validate_runtime_subpath(root, root / "environments", "environments", create=True)
    candidate = parent / (cfg["runtime"]["id"] + "-recovered-" + str(time.time_ns()))
    stage_root = validate_runtime_subpath(root, root / "staging", "staging", create=True)
    stage = stage_root / candidate.name
    stage.mkdir(parents=True, exist_ok=False)
    py = candidate / "bin/python"
    try:
        env = uv_recovery_environment(root, offline=offline)
        cp = subprocess.run([uv, "venv", "--python", str(base_interpreter), str(candidate)], env=env, capture_output=True, text=True)
        if cp.returncode:
            raise Blocked("VENV_CREATE_FAILED:" + cp.stderr[-500:])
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


def _discovered_registry(cfg: dict, root: Path) -> dict:
    model = cfg["model"]
    logical_id = f"{model['id']}@{model['revision']}:safetensors:inventory-{model['canonical_inventory_sha256'][:8]}"
    model_path = root / "models" / "embeddinggemma-2" / model["revision"] / "safetensors"
    runtime_path = root / "environments" / cfg["runtime"]["id"]
    return {"schema_version": 1, "resources": {
        "eg2_native": {"logical_id": logical_id, "model_id": model["id"], "revision": model["revision"], "path": str(model_path), "status": "DISCOVERED"},
        "eg2_runtime": {"logical_id": cfg["runtime"]["id"], "lock_sha256": cfg["runtime"]["lock_sha256"], "path": str(runtime_path), "python": str(runtime_path / "bin/python"), "status": "DISCOVERED"},
    }}


def run(cfg: dict | None, registry: dict | None, *, recover=False, root=DEFAULT_ROOT, registry_path=REGISTRY, offline=False) -> dict:
    if cfg is None:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    validate_config(cfg)
    root = validate_runtime_root(root, create=recover)
    registry_path = validate_registry_path(root, registry_path, create=recover)
    reconstructed = registry is None
    if reconstructed:
        registry = _discovered_registry(cfg, root)
    model_path = registry_model_path(cfg, registry, root)
    env_entry = _runtime_entry(registry)
    try:
        model_result = verify_model(cfg, model_path)
        env_result = verify_environment(cfg, env_entry, root=Path(root))
        if reconstructed and recover:
            atomic_json(registry_path, registry)
        return {"status": "READY_MODEL_FREE", "model": model_result, "environment": env_result, "model_load": "NOT_PERFORMED", "inference": "NOT_PERFORMED"}
    except Blocked as first:
        if not recover:
            raise
        if "DIGEST_MISMATCH" in str(first) or "IDENTITY_MISMATCH" in str(first):
            raise
    lock_dir = validate_runtime_subpath(root, root / "locks", "locks", create=True)
    with exclusive_lock(lock_dir / "env_admin.lock"):
        if reconstructed and not Path(registry_path).is_file():
            atomic_json(registry_path, registry)
        fresh = json.loads(Path(registry_path).read_text()) if Path(registry_path).is_file() else registry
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
    parser.add_argument("--recover", action="store_true", help="authorize exact-scope local recovery")
    parser.add_argument("--offline", action="store_true", help="prohibit network recovery")
    args = parser.parse_args(argv)
    try:
        registry = json.loads(REGISTRY.read_text(encoding="utf-8")) if REGISTRY.is_file() else None
        result = run(json.loads(CONFIG.read_text(encoding="utf-8")), registry, recover=args.recover, offline=args.offline)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (Blocked, OSError, ValueError, KeyError) as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc), "model_load": "NOT_PERFORMED", "inference": "NOT_PERFORMED"}, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
