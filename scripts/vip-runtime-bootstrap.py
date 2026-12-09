#!/usr/bin/env python3
"""Verify or recover the pinned, model-free VIP EG2 runtime foundation.

The tracked configuration is the authority for identities and commitments.
The user-local registry is discovery data only. This program never loads model
weights or performs inference. The v2 profile additionally constructs only the
local processor and exercises synthetic image/video preprocessing.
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
CONFIG_V2 = REPO / "config/runtime/eg2-mps-py313-darwin-arm64-v2.json"
PROFILE_CONFIGS = {"v1": CONFIG, "v2": CONFIG_V2}
PROFILE_LOCKS = {
    "requirements/vip-eg2-mps-py313-darwin-arm64.lock": {
        "config": CONFIG,
        "direct": "requirements/vip-eg2-mps-py313-darwin-arm64.in",
        "registry_key": "eg2_runtime",
    },
    "requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock": {
        "config": CONFIG_V2,
        "direct": "requirements/vip-eg2-mps-py313-darwin-arm64-v2.in",
        "registry_key": "eg2_runtime_v2",
    },
}
DEFAULT_ROOT = Path.home() / "VIP-Workspace/runtime"
REGISTRY = DEFAULT_ROOT / "registry/resources.json"
MODEL_ID = "google/embeddinggemma-2"
MODEL_REVISION = "f9972ac22e696a105c482202646979e33e4b5a1e"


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
    profile = PROFILE_LOCKS.get(runtime.get("lock_path"))
    if profile is None or runtime.get("direct_requirements") != profile["direct"]:
        raise Blocked("UNAPPROVED_DEPENDENCY_PATH")
    if runtime.get("registry_key", "eg2_runtime") != profile["registry_key"]:
        raise Blocked("UNAPPROVED_RUNTIME_REGISTRY_KEY")
    lock = REPO / runtime["lock_path"]
    if runtime.get("lock_sha256") != sha256(lock):
        raise Blocked("UNAPPROVED_DEPENDENCY_LOCK")
    try:
        approved = json.loads(profile["config"].read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Blocked("APPROVED_RUNTIME_PROFILE_UNAVAILABLE") from exc
    if cfg != approved:
        raise Blocked("UNAPPROVED_RUNTIME_PROFILE")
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
    home = _absolute(Path.home())
    if root.is_relative_to(home):
        ensure_no_symlink_components(root, stop_at=home)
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
    lexical_root = _absolute(root)
    root = validate_runtime_root(root, create=create)
    allowed = root / allowed_parent
    lexical_target = _absolute(path)
    if lexical_target.is_relative_to(lexical_root):
        ensure_no_symlink_components(lexical_target, stop_at=lexical_root)
    elif lexical_target.is_symlink():
        raise Blocked("RUNTIME_PATH_SYMLINK")
    target = lexical_target.resolve(strict=False)
    if not target.is_relative_to(allowed):
        raise Blocked(f"RUNTIME_DESTINATION_OUTSIDE_{allowed_parent.upper()}")
    if create:
        target.mkdir(parents=True, exist_ok=True)
    return target


def _model_entry(registry: dict) -> dict:
    return registry.get("resources", {}).get("eg2_native", {})


def _runtime_registry_key(cfg: dict | None = None) -> str:
    key = cfg.get("runtime", {}).get("registry_key", "eg2_runtime") if cfg else "eg2_runtime"
    if key not in {"eg2_runtime", "eg2_runtime_v2"}:
        raise Blocked("UNAPPROVED_RUNTIME_REGISTRY_KEY")
    return key


def _runtime_entry(registry: dict, cfg: dict | None = None) -> dict:
    return registry.get("resources", {}).get(_runtime_registry_key(cfg), {})


def registry_model_path(cfg: dict, registry: dict, root: Path) -> Path:
    entry = _model_entry(registry)
    model = cfg["model"]
    expected_id = f"{model['id']}@{model['revision']}:safetensors:inventory-{model['canonical_inventory_sha256'][:8]}"
    if entry.get("logical_id") != expected_id or entry.get("model_id") != model["id"] or entry.get("revision") != model["revision"]:
        raise Blocked("REGISTRY_IDENTITY_MISMATCH")
    runtime_root = validate_runtime_root(root)
    lexical_root = _absolute(root)
    lexical_dest = _absolute(Path(entry.get("path", "")))
    if lexical_dest.is_relative_to(lexical_root):
        ensure_no_symlink_components(lexical_dest, stop_at=lexical_root)
    dest = lexical_dest.resolve(strict=False)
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
    lexical_root = _absolute(root)
    root = validate_runtime_root(root)
    environments = root / "environments"
    ensure_no_symlink_components(environments, stop_at=root)
    logical_path = environments / logical_id
    lexical_env = _absolute(Path(entry.get("path", "")))
    if lexical_env.is_relative_to(lexical_root):
        ensure_no_symlink_components(lexical_env, stop_at=lexical_root)
    declared_env = lexical_env.resolve(strict=False)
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
    extra = ""
    if _runtime_registry_key(cfg) == "eg2_runtime_v2":
        extra = "; import torchvision, transformers, sentence_transformers; from torchvision.transforms.v2 import functional as tvf"
    probe = "import importlib.metadata as m, json, platform, torch; import PIL%s; print(json.dumps({'python':platform.python_version(),'os':platform.system(),'architecture':platform.machine(),'packages':{k:m.version(k) for k in %r},'mps_built':torch.backends.mps.is_built(),'mps_available':torch.backends.mps.is_available(), 'torchvision_native_ops':torchvision.extension._has_ops() if 'torchvision' in globals() else None}))" % (extra, list(locked))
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
    if _runtime_registry_key(cfg) == "eg2_runtime_v2" and not observed["torchvision_native_ops"]:
        raise Blocked("TORCHVISION_NATIVE_EXTENSION_UNAVAILABLE")
    uv = shutil.which("uv")
    if uv:
        check = subprocess.run([uv, "pip", "check", "--python", str(exe)], env=verify_env, capture_output=True, text=True)
        if check.returncode:
            raise Blocked("DEPENDENCY_CONSISTENCY_FAILURE:" + check.stdout[-400:] + check.stderr[-400:])
    else:
        raise Blocked("UV_UNAVAILABLE_FOR_DEPENDENCY_CHECK")
    verify_source_binding(exe, REPO, import_package=True)
    return {"status": "ENV_READY_MODEL_FREE", "python": str(exe), "packages": observed["packages"], "lock_sha256": cfg["runtime"]["lock_sha256"]}


def verify_processor_runtime(executable: Path, model_path: Path) -> dict:
    """Construct only the local EG2 processor and preprocess synthetic pixels."""
    expression = r'''import json, sys, torch, torchvision
from PIL import Image
from transformers import AutoProcessor
assert torchvision.extension._has_ops(), "TORCHVISION_NATIVE_EXTENSION_UNAVAILABLE"
processor = AutoProcessor.from_pretrained(sys.argv[1], local_files_only=True)
image = Image.new("RGB", (224, 224), (128, 64, 32))
image_values = processor.image_processor(images=[image], return_tensors="pt")["pixel_values"]
frames = [Image.new("RGB", (224, 224), (i * 20, 40, 80)) for i in range(4)]
video_values = processor.video_processor(videos=[frames], return_tensors="pt")["pixel_values_videos"]
assert torch.isfinite(image_values).all(), "NONFINITE_IMAGE_PREPROCESSING"
assert torch.isfinite(video_values).all(), "NONFINITE_VIDEO_PREPROCESSING"
print(json.dumps({"status": "PROCESSOR_READY_MODEL_FREE", "image_shape": list(image_values.shape), "image_dtype": str(image_values.dtype), "video_shape": list(video_values.shape), "video_dtype": str(video_values.dtype), "synthetic_frame_count": len(frames), "model_load": "NOT_PERFORMED", "inference": "NOT_PERFORMED"}))'''
    env = {
        "PATH": os.defpath,
        "HOME": str(Path.home()),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    try:
        cp = subprocess.run(
            [str(executable), "-c", expression, str(Path(model_path))],
            env=env, check=False, capture_output=True, text=True, timeout=60,
        )
    except subprocess.TimeoutExpired as exc:
        raise Blocked("PROCESSOR_PREFLIGHT_TIMEOUT") from exc
    if cp.returncode:
        raise Blocked("PROCESSOR_PREFLIGHT_FAILED:" + cp.stderr[-1000:])
    try:
        result = json.loads(cp.stdout)
    except json.JSONDecodeError as exc:
        raise Blocked("PROCESSOR_PREFLIGHT_INVALID_OUTPUT") from exc
    if result.get("status") != "PROCESSOR_READY_MODEL_FREE":
        raise Blocked("PROCESSOR_PREFLIGHT_NOT_READY")
    return result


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


def obtain_artifact(cfg: dict, artifact: dict, dest: Path, source_dirs: list[Path], *, offline: bool, fetch, root: Path = DEFAULT_ROOT) -> None:
    lexical_root = _absolute(root)
    for source in source_dirs:
        source = _absolute(Path(source))
        root = validate_runtime_root(root)
        expected_cache = (root / "cache/models").resolve(strict=False)
        expected_onnx = (Path.home() / "embeddinggemma-2-onnx").resolve(strict=False)
        resolved_source = source.resolve(strict=False)
        if resolved_source == expected_cache:
            boundary = lexical_root
        elif resolved_source == expected_onnx:
            boundary = _absolute(Path.home())
        else:
            raise Blocked("UNAPPROVED_MODEL_SOURCE_PATH")
        candidate = source / artifact["path"]
        ensure_no_symlink_components(candidate, stop_at=boundary)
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


def uv_recovery_environment(root: Path, *, offline: bool, cfg: dict | None = None) -> dict[str, str]:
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
    deployment_target = cfg.get("runtime", {}).get("macosx_deployment_target") if cfg else None
    if deployment_target is not None:
        if deployment_target != "14.0":
            raise Blocked("UNAPPROVED_MACOS_DEPLOYMENT_TARGET")
        env["MACOSX_DEPLOYMENT_TARGET"] = deployment_target
    return env


def recover_model(cfg: dict, published: Path, staging: Path, registry_path: Path, *, root=DEFAULT_ROOT, source_dirs=(), fetch=fetch_official, inventory_verifier=None, offline=False) -> dict:
    validate_config(cfg)
    root_input = Path(root)
    root = validate_runtime_root(root)
    registry_path = validate_registry_path(root, registry_path)
    published = validate_runtime_subpath(root_input, published, "models")
    staging = validate_runtime_subpath(root_input, staging, "staging", create=True)
    published.parent.mkdir(parents=True, exist_ok=True)
    ensure_no_symlink_components(published.parent, stop_at=root / "models")
    registry = json.loads(Path(registry_path).read_text())
    if registry_model_path(cfg, registry, root) != _absolute(published):
        raise Blocked("REGISTRY_DESTINATION_MISMATCH")
    # Any present wrong file is a tamper/mismatch signal, never a repair trigger.
    published = Path(published)
    for artifact in cfg["model"]["artifacts"]:
        p = published / artifact["path"]
        ensure_no_symlink_components(p, stop_at=_absolute(published))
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
                obtain_artifact(cfg, artifact, target, list(source_dirs), offline=offline, fetch=fetch, root=root)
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
    managed_python_root = (Path.home() / ".local/share/uv/python").resolve()
    declared_base = entry.get("base_interpreter")
    if declared_base:
        lexical_base = _absolute(Path(declared_base))
        if lexical_base.is_symlink():
            raise Blocked("BASE_INTERPRETER_SYMLINK")
        base_interpreter = lexical_base.resolve(strict=False)
        if not base_interpreter.is_relative_to(managed_python_root):
            raise Blocked("BASE_INTERPRETER_OUTSIDE_APPROVED_MANAGED_ROOT")
    else:
        base_interpreter = find_managed_interpreter(cfg, uv, root)
    if not base_interpreter.is_file():
        raise Blocked("BASE_INTERPRETER_UNAVAILABLE")
    try:
        identity_env = uv_recovery_environment(root, offline=offline, cfg=cfg)
        identity_cp = subprocess.run([str(base_interpreter), "-c", "import json,platform;print(json.dumps({'python':platform.python_version(),'os':platform.system(),'architecture':platform.machine()}))"], env=identity_env, capture_output=True, text=True)
        if identity_cp.returncode:
            raise OSError("base interpreter identity probe failed")
        identity = json.loads(identity_cp.stdout)
        check_platform(cfg, identity["os"], identity["architecture"], identity["python"])
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        raise Blocked("BASE_INTERPRETER_UNVERIFIABLE") from exc
    root = validate_runtime_root(root, create=True)
    parent = validate_runtime_subpath(root, root / "environments", "environments", create=True)
    candidate = parent / (cfg["runtime"]["id"] + "-recovered-" + str(time.time_ns()))
    stage_root = validate_runtime_subpath(root, root / "staging", "staging", create=True)
    stage = stage_root / candidate.name
    stage.mkdir(parents=True, exist_ok=False)
    py = candidate / "bin/python"
    try:
        env = uv_recovery_environment(root, offline=offline, cfg=cfg)
        cp = subprocess.run([uv, "venv", "--python", str(base_interpreter), str(candidate)], env=env, capture_output=True, text=True)
        if cp.returncode:
            raise Blocked("VENV_CREATE_FAILED:" + cp.stderr[-500:])
        cp = subprocess.run([uv, "pip", "sync", "--python", str(py), "--require-hashes", str(REPO / cfg["runtime"]["lock_path"])], env=env, capture_output=True, text=True)
        if cp.returncode:
            raise Blocked("LOCK_SYNC_FAILED:" + cp.stderr[-500:])
        new = dict(entry, logical_id=candidate.name, path=str(candidate), python=str(py))
        verify_environment(cfg, new, root=root)
        return {"status": "ENV_READY_MODEL_FREE", "entry": new, "python": str(py)}
    except Exception as exc:
        (stage / "INCOMPLETE.json").write_text(json.dumps({"state": "INCOMPLETE", "reason": str(exc)}, indent=2) + "\n")
        if isinstance(exc, Blocked):
            raise
        raise Blocked("ENVIRONMENT_RECOVERY_INCOMPLETE:" + str(exc)) from exc


def _discovered_registry(cfg: dict, root: Path) -> dict:
    model = cfg["model"]
    logical_id = f"{model['id']}@{model['revision']}:safetensors:inventory-{model['canonical_inventory_sha256'][:8]}"
    model_parent = root / "models" / "embeddinggemma-2" / model["revision"]
    model_candidates = [model_parent / "safetensors"]
    if model_parent.is_dir():
        model_candidates += sorted(model_parent.glob("safetensors.recovered-[0-9]*"), reverse=True)
    model_path = model_candidates[0]
    for candidate in model_candidates:
        if candidate.is_dir():
            try:
                candidate = validate_runtime_subpath(root, candidate, "models")
                verify_model(cfg, candidate)
                model_path = candidate
                break
            except Blocked:
                continue
    runtime_id = cfg["runtime"]["id"]
    runtime_parent = root / "environments"
    runtime_candidates = [runtime_parent / runtime_id]
    if runtime_parent.is_dir():
        runtime_candidates += sorted(runtime_parent.glob(runtime_id + "-recovered-[0-9]*"), reverse=True)
    runtime_path = runtime_candidates[0]
    for candidate in runtime_candidates:
        if candidate.is_dir():
            entry = {"logical_id": candidate.name, "lock_sha256": cfg["runtime"]["lock_sha256"], "path": str(candidate), "python": str(candidate / "bin/python")}
            try:
                verify_environment(cfg, entry, root=root)
                runtime_path = candidate
                break
            except Blocked:
                continue
    registry_key = _runtime_registry_key(cfg)
    return {"schema_version": 1, "resources": {
        "eg2_native": {"logical_id": logical_id, "model_id": model["id"], "revision": model["revision"], "path": str(model_path), "status": "DISCOVERED"},
        registry_key: {"logical_id": runtime_path.name, "lock_sha256": cfg["runtime"]["lock_sha256"], "path": str(runtime_path), "python": str(runtime_path / "bin/python"), "status": "DISCOVERED"},
    }}


def find_managed_interpreter(cfg: dict, uv: str, root: Path) -> Path:
    env = uv_recovery_environment(root, offline=True, cfg=cfg)
    try:
        cp = subprocess.run([uv, "python", "find", "--no-project", "--managed-python", "--no-python-downloads", cfg["runtime"]["python_version"]], env=env, capture_output=True, text=True)
    except OSError as exc:
        raise Blocked("BASE_INTERPRETER_UNAVAILABLE") from exc
    if cp.returncode or not cp.stdout.strip():
        raise Blocked("BASE_INTERPRETER_UNAVAILABLE")
    path = _absolute(Path(cp.stdout.strip())).resolve(strict=False)
    managed_root = (Path.home() / ".local/share/uv/python").resolve()
    if not path.is_relative_to(managed_root) or not path.is_file():
        raise Blocked("BASE_INTERPRETER_OUTSIDE_APPROVED_MANAGED_ROOT")
    identity = subprocess.run([str(path), "-c", "import json,platform;print(json.dumps({'python':platform.python_version(),'os':platform.system(),'architecture':platform.machine()}))"], env=env, capture_output=True, text=True)
    if identity.returncode:
        raise Blocked("BASE_INTERPRETER_UNVERIFIABLE")
    try:
        observed = json.loads(identity.stdout)
    except (OSError, json.JSONDecodeError) as exc:
        raise Blocked("BASE_INTERPRETER_UNVERIFIABLE") from exc
    check_platform(cfg, observed["os"], observed["architecture"], observed["python"])
    return path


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
    runtime_key = _runtime_registry_key(cfg)
    env_entry = _runtime_entry(registry, cfg)
    try:
        model_result = verify_model(cfg, model_path)
        env_result = verify_environment(cfg, env_entry, root=Path(root))
        processor_result = None
        if (reconstructed or runtime_key == "eg2_runtime_v2") and recover:
            lock_dir = validate_runtime_subpath(root, root / "locks", "locks", create=True)
            with exclusive_lock(lock_dir / "env_admin.lock"):
                registry_path = validate_registry_path(root, registry_path, create=True)
                if Path(registry_path).is_file():
                    current = json.loads(Path(registry_path).read_text(encoding="utf-8"))
                    current_model = verify_model(cfg, registry_model_path(cfg, current, root))
                    current_env = verify_environment(cfg, _runtime_entry(current, cfg), root=root)
                    registry, model_result, env_result = current, current_model, current_env
                if runtime_key == "eg2_runtime_v2":
                    processor_result = verify_processor_runtime(Path(env_result["python"]), model_path)
                    registry["resources"][runtime_key] = dict(_runtime_entry(registry, cfg), status=env_result["status"])
                    atomic_json(registry_path, registry)
                elif not Path(registry_path).is_file():
                    atomic_json(registry_path, registry)
        elif runtime_key == "eg2_runtime_v2":
            processor_result = verify_processor_runtime(Path(env_result["python"]), model_path)
        result = {"status": "READY_MODEL_FREE", "model": model_result, "environment": env_result, "model_load": "NOT_PERFORMED", "inference": "NOT_PERFORMED"}
        if processor_result is not None:
            result["processor"] = processor_result
        return result
    except Blocked as first:
        if not recover:
            raise
        if "DIGEST_MISMATCH" in str(first) or (
            "IDENTITY_MISMATCH" in str(first)
            and not (str(first) == "RUNTIME_IDENTITY_MISMATCH" and not env_entry.get("logical_id"))
        ):
            raise
    lock_dir = validate_runtime_subpath(root, root / "locks", "locks", create=True)
    with exclusive_lock(lock_dir / "env_admin.lock"):
        registry_exists = Path(registry_path).is_file()
        fresh = json.loads(Path(registry_path).read_text()) if registry_exists else registry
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
        env_entry = _runtime_entry(fresh, cfg)
        if not env_entry.get("logical_id"):
            # Reuse an exact, already verified successor left by an
            # interrupted model-free preflight before reconstructing it.
            discovered_entry = _runtime_entry(_discovered_registry(cfg, root), cfg)
            if Path(discovered_entry.get("python", "")).is_file():
                env_entry = discovered_entry
                fresh["resources"][runtime_key] = env_entry
            else:
                # A new approved profile may share an existing registry with
                # no entry yet. Seed only its lock identity; recovery discovers
                # the managed interpreter and assigns a fresh versioned path.
                env_entry = {"lock_sha256": cfg["runtime"]["lock_sha256"]}
        try:
            env_result = verify_environment(cfg, env_entry, root=root)
        except Blocked:
            uv = shutil.which("uv")
            if not uv:
                raise Blocked("UV_NOT_REGISTERED")
            env_result = recover_environment(cfg, env_entry, root, uv, offline=offline)
            fresh["resources"][runtime_key] = env_result["entry"]
        result = {"status": "READY_MODEL_FREE", "model": model_result, "environment": env_result, "model_load": "NOT_PERFORMED", "inference": "NOT_PERFORMED"}
        if runtime_key == "eg2_runtime_v2":
            result["processor"] = verify_processor_runtime(Path(env_result["python"]), model_path)
            published_entry = dict(env_result.get("entry", env_entry))
            published_entry["status"] = env_result["status"]
            fresh["resources"][runtime_key] = published_entry
        atomic_json(registry_path, fresh)
        return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=tuple(PROFILE_CONFIGS), default="v1", help="select the approved EG2 runtime profile")
    parser.add_argument("--recover", action="store_true", help="authorize exact-scope local recovery")
    parser.add_argument("--offline", action="store_true", help="prohibit network recovery")
    args = parser.parse_args(argv)
    try:
        registry_path = validate_registry_path(DEFAULT_ROOT, REGISTRY)
        registry = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.is_file() else None
        selected_config = PROFILE_CONFIGS[args.profile]
        result = run(json.loads(selected_config.read_text(encoding="utf-8")), registry, recover=args.recover, offline=args.offline)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (Blocked, OSError, ValueError, KeyError) as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc), "model_load": "NOT_PERFORMED", "inference": "NOT_PERFORMED"}, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
