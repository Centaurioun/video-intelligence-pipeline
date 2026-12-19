"""Resolve and validate one immutable user-owned VIP runtime release."""

from __future__ import annotations

from contextlib import contextmanager
import errno
import fcntl
import tempfile
import hashlib
import json
import os
import re
import shutil
import socket
import stat
import subprocess
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Mapping

GENERATED_SCHEMA = "vip-runtime-generated-tree.v1"
MANIFEST_SCHEMA = "vip-runtime-release.v1"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_GIT_ID = re.compile(r"^[0-9a-f]{40}$")
_REQUIRED_FILES = (
    "application/src/vip_fvs/mcp_server.py",
    "application/src/vip_fvs/bridge.py",
    "application/src/gate0/canonical_json.py",
    "application/src/gate3/authority.py",
    "application/experiments/persistent_local_index/__init__.py",
    "application/config/runtime/eg2-mps-py313-darwin-arm64-v2.json",
    "application/requirements/vip04-mcp.in",
    "application/requirements/vip04-mcp.lock",
    "application/requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock",
    "launchers/vip_runtime/launch.py",
    "launchers/vip-runtime.sh",
)
_SANITIZED_VARIABLES = {
    "PYTHONPATH", "PYTHONHOME", "PYTHONUSERBASE", "PYTHONSTARTUP", "PYTHONEXECUTABLE",
    "PYTHONINSPECT", "VIRTUAL_ENV", "CONDA_PREFIX",
}


class RuntimeResolutionError(RuntimeError):
    """No compatible, integrity-checked active VIP runtime could be resolved."""


@dataclass(frozen=True)
class ResolvedRuntimeRelease:
    release_id: str
    release_path: Path
    application_path: Path
    python_executable: Path
    python_version: str
    python_architecture: str
    dependencies: tuple[dict[str, str], ...]
    model_references: tuple[dict[str, str], ...]
    ffmpeg_path: Path | None
    ffprobe_path: Path | None
    user_data_paths: Mapping[str, Path]
    child_environment: Mapping[str, str]


def _read_json(path: Path, purpose: str) -> dict[str, object]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise RuntimeResolutionError(f"Cannot read {purpose} at {path}: {error}") from error
    if not isinstance(value, dict):
        raise RuntimeResolutionError(f"{purpose} must contain a JSON object: {path}")
    return value


@contextmanager
def generated_workspace():
    """Only an isolated, privately created test workspace may receive generated trees."""
    with tempfile.TemporaryDirectory(prefix="vip-qualification-", dir=Path("/tmp").resolve()) as name:
        root = Path(name)
        (root / "runtime/releases").mkdir(parents=True)
        (root / "config").mkdir()
        (root / ".generated-only").write_text(root.name)
        yield root


def _generated_root(root: Path) -> Path:
    marker = root / ".generated-only"
    if (root.parent != Path("/tmp").resolve() or not re.fullmatch(r"vip-qualification-[a-z0-9_]{8}", root.name)
            or not root.is_dir() or root.resolve() != root or root.stat().st_uid != os.getuid()
            or root.stat().st_mode & 0o077 or not marker.is_file() or marker.is_symlink()
            or marker.read_text() != root.name or any(not child.is_dir() or child.is_symlink()
                for child in (root / "runtime", root / "runtime/releases", root / "config"))):
        raise RuntimeResolutionError("Generated qualification requires an isolated private workspace")
    return root


def _generated_destination(path: Path) -> Path:
    if len(path.parents) < 3:
        raise RuntimeResolutionError("Generated destination outside isolated release store")
    root = _generated_root(path.parents[2])
    if path.parent != root / "runtime/releases" or path.is_symlink() or path.name in ("", ".", ".."):
        raise RuntimeResolutionError("Generated release destination invalid")
    return root


def _validate_release(release_path: Path, *, generated: bool = False) -> tuple[dict[str, object], Path]:
    manifest = _read_json(release_path / "release-manifest.json", "release manifest")
    if generated:
        _generated_destination(release_path)
        if (manifest.get("schema") != GENERATED_SCHEMA or "source_commit" in manifest
                or not _SHA256.fullmatch(str(manifest.get("inventory_sha256", "")))
                or manifest.get("release_id") != "generated-" + str(manifest.get("source_tree"))):
            raise RuntimeResolutionError("Invalid generated release schema or binding")
    elif manifest.get("schema") != MANIFEST_SCHEMA:
        raise RuntimeResolutionError("Unsupported VIP release manifest schema")
    release_id = manifest.get("release_id")
    commit = manifest.get("base_commit" if generated else "source_commit")
    tree = manifest.get("source_tree")
    files = manifest.get("files")
    if (not isinstance(release_id, str) or not release_id
            or not isinstance(commit, str) or not _GIT_ID.fullmatch(commit)
            or not isinstance(tree, str) or not _GIT_ID.fullmatch(tree)
            or not isinstance(files, dict) or not files):
        raise RuntimeResolutionError("Release manifest identity or file inventory is invalid")
    application = release_path / "application"
    if not application.is_dir() or application.is_symlink():
        raise RuntimeResolutionError("Release is incomplete: application directory is missing")
    if manifest.get("application_roots") != ["application/src", "application/experiments"]:
        raise RuntimeResolutionError("Release application roots do not match the supported source layout")
    declared: set[str] = set()
    for relative, expected_digest in files.items():
        if not isinstance(relative, str) or not isinstance(expected_digest, str) or not _SHA256.fullmatch(expected_digest):
            raise RuntimeResolutionError("Release manifest contains an invalid file entry")
        rel = PurePosixPath(relative)
        if rel.is_absolute() or not rel.parts or any(part in {".", ".."} for part in rel.parts):
            raise RuntimeResolutionError(f"Release manifest path escapes application: {relative!r}")
        target = release_path.joinpath(*rel.parts)
        try:
            target.resolve(strict=True).relative_to(release_path.resolve(strict=True))
        except (OSError, ValueError) as error:
            raise RuntimeResolutionError(f"Release manifest path escapes application: {relative!r}") from error
        cursor = release_path
        for component in rel.parts:
            cursor = cursor / component
            if cursor.is_symlink():
                raise RuntimeResolutionError(f"Release path contains a symbolic link: {relative!r}")
        try:
            file_stat = target.lstat()
        except OSError as error:
            raise RuntimeResolutionError(f"Release file is missing: {relative}") from error
        if target.is_symlink() or not stat.S_ISREG(file_stat.st_mode):
            raise RuntimeResolutionError(f"Release file is not a regular file: {relative}")
        if file_stat.st_uid != os.getuid():
            raise RuntimeResolutionError(f"Release file is not owned by the current user: {relative}")
        if file_stat.st_mode & 0o022:
            raise RuntimeResolutionError(f"Release file is group/world writable: {relative}")
        if file_stat.st_nlink != 1:
            raise RuntimeResolutionError(f"Release file has unexpected hard link count: {relative}")
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        if digest != expected_digest:
            raise RuntimeResolutionError(f"Release hash mismatch: {relative}")
        declared.add(relative)
    missing = sorted(set(_REQUIRED_FILES) - declared)
    if missing:
        raise RuntimeResolutionError(f"Release omits required runtime entrypoints: {', '.join(missing)}")
    root_manifest = release_path / "release-manifest.json"
    actual: set[str] = set()
    for path in release_path.rglob("*"):
        if path.is_symlink():
            raise RuntimeResolutionError(f"Release contains an unexpected symbolic link: {path.relative_to(release_path)}")
        if path.name == "release-manifest.json":
            if path != root_manifest:
                raise RuntimeResolutionError(f"Release contains nested release-manifest.json: {path.relative_to(release_path)}")
            continue
        if path.is_file():
            file_stat = path.lstat()
            if file_stat.st_uid != os.getuid():
                raise RuntimeResolutionError(f"Release file is not owned by the current user: {path.relative_to(release_path)}")
            if file_stat.st_mode & 0o022:
                raise RuntimeResolutionError(f"Release file is group/world writable: {path.relative_to(release_path)}")
            if file_stat.st_nlink != 1:
                raise RuntimeResolutionError(f"Release file has unexpected hard link count: {path.relative_to(release_path)}")
            actual.add(path.relative_to(release_path).as_posix())
    if actual != declared:
        extra = sorted(actual - declared)
        omitted = sorted(declared - actual)
        raise RuntimeResolutionError(f"Release inventory is incomplete (unlisted={extra[:3]}, missing={omitted[:3]})")
    return manifest, application.resolve(strict=True)


def _validate_python(executable: object, environment: Mapping[str, str], dependencies: object) -> tuple[Path, str, str, tuple[dict[str, str], ...]]:
    if not isinstance(executable, str) or not executable:
        raise RuntimeResolutionError("Set python_executable to the existing compatible VIP Python environment in config/runtime.json")
    python = Path(executable).expanduser()
    if not python.is_file() or not os.access(python, os.X_OK):
        raise RuntimeResolutionError(f"Configured Python executable is unavailable or not executable: {python}")
    # Preserve the venv's lexical executable path. Resolving a venv's python
    # symlink would bypass its prefix and validate the base interpreter instead.
    python = python.absolute()
    if not isinstance(dependencies, list):
        raise RuntimeResolutionError("Runtime dependencies must be a list in config/runtime.json")
    requested: list[tuple[str | None, str | None, str | None]] = []
    for item in dependencies:
        if not isinstance(item, dict):
            raise RuntimeResolutionError("Each runtime dependency must be an object")
        module = item.get("module")
        if module is not None and (not isinstance(module, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", module)):
            raise RuntimeResolutionError("Runtime dependency module name is invalid")
        distribution = item.get("distribution")
        version = item.get("version")
        if distribution is not None and (not isinstance(distribution, str) or not distribution):
            raise RuntimeResolutionError(f"Invalid distribution name for dependency {module or 'unknown module'}")
        if version is not None and (not isinstance(version, str) or not version):
            raise RuntimeResolutionError(f"Invalid required version for dependency {module or distribution or 'unknown module'}")
        if module is None and distribution is None:
            raise RuntimeResolutionError("Runtime dependency needs a module or distribution name")
        requested.append((module, distribution, version))
    probe = """
import importlib.metadata as metadata
import importlib.util
import json
import platform
import sys
requested = json.loads(sys.argv[1])
checked = []
for item in requested:
    spec = importlib.util.find_spec(item[0]) if item[0] else None
    if item[0] and spec is None:
        raise ModuleNotFoundError(item[0])
    version = metadata.version(item[1]) if item[1] else None
    if item[2] and version != item[2]:
        raise RuntimeError(f"{item[0]} requires version {item[2]}, found {version}")
    checked.append({"module": item[0] or "", "version": version or "stdlib",
                    "origin": (spec.origin or "namespace") if spec else "distribution"})
print(json.dumps({"version": platform.python_version(), "architecture": platform.machine(), "dependencies": checked}))
"""
    probe_env = {key: value for key, value in environment.items() if key not in _SANITIZED_VARIABLES}
    try:
        result = subprocess.run(
            [str(python), "-I", "-c", probe, json.dumps(requested)],
            check=False, capture_output=True, text=True, timeout=20, env=probe_env,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeResolutionError(f"Cannot validate configured Python {python}: {error}") from error
    if result.returncode:
        detail = result.stderr.strip().splitlines()
        explanation = detail[-1] if detail else "unknown interpreter validation error"
        raise RuntimeResolutionError(
            f"Python {python} is missing or incompatible with required VIP dependencies ({explanation}); "
            "select the existing compatible local environment or repair it using the documented setup."
        )
    try:
        metadata = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeResolutionError("Configured Python returned invalid compatibility data") from error
    return python, metadata["version"], metadata["architecture"], tuple(metadata["dependencies"])


def _resolve_media_tool(config: dict[str, object], key: str, binary: str, env: Mapping[str, str]) -> str | None:
    configured = config.get(key)
    if isinstance(configured, str) and configured:
        candidate = Path(configured).expanduser()
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate.resolve())
        return None
    return shutil.which(binary, path=env.get("PATH")) if env.get("PATH") else shutil.which(binary)


def resolve_current(
    workspace: Path,
    *,
    environment: Mapping[str, str] | None = None,
    require_media_tools: bool = True,
    _pinned_release: Path | None = None,
    generated: bool = False,
) -> ResolvedRuntimeRelease:
    """Resolve active release exactly once and return process-stable settings."""
    env = dict(os.environ if environment is None else environment)
    root = _generated_root(workspace) if generated else workspace.expanduser().resolve(strict=False)
    release_store = root / "runtime" / "releases"
    current = root / "runtime" / "current"
    try:
        selected = (_pinned_release if _pinned_release is not None else current).resolve(strict=True)
        selected.relative_to(release_store.resolve(strict=True))
    except (OSError, ValueError) as error:
        raise RuntimeResolutionError(f"Active VIP release is unavailable or outside the managed release store: {current}") from error
    if not selected.is_dir():
        raise RuntimeResolutionError(f"Active VIP release is not a directory: {selected}")
    manifest, application = _validate_release(selected, generated=generated)
    config = _read_json(root / "config" / "runtime.json", "runtime configuration")
    dependencies = _locked_dependencies(application)
    configured = config.get("dependencies", [])
    if not isinstance(configured, list):
        raise RuntimeResolutionError("Runtime dependencies must be a list in config/runtime.json")
    dependencies.extend(configured)
    python, version, architecture, checked_dependencies = _validate_python(
        config.get("python_executable"), env, dependencies,
    )
    model_items = config.get("models", [])
    if not isinstance(model_items, list):
        raise RuntimeResolutionError("Model references must be a list in config/runtime.json")
    model_references: list[dict[str, str]] = []
    for item in model_items:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not isinstance(item.get("path"), str):
            raise RuntimeResolutionError("Each local model reference requires a name and path")
        model_path = Path(item["path"]).expanduser()
        try:
            canonical_model = model_path.resolve(strict=True)
        except OSError as error:
            raise RuntimeResolutionError(f"Configured local model asset is unavailable: {model_path}") from error
        if application == canonical_model or application in canonical_model.parents:
            raise RuntimeResolutionError("Model assets must remain outside immutable code releases")
        if not isinstance(item.get("revision", ""), str):
            raise RuntimeResolutionError(f"Invalid model revision reference for {item['name']}")
        model_references.append({"name": item["name"], "path": str(canonical_model), "revision": item.get("revision", "")})
    ffmpeg = _resolve_media_tool(config, "ffmpeg_path", "ffmpeg", env)
    ffprobe = _resolve_media_tool(config, "ffprobe_path", "ffprobe", env)
    if require_media_tools and (not ffmpeg or not ffprobe):
        absent = ", ".join(name for name, found in (("FFmpeg", ffmpeg), ("FFprobe", ffprobe)) if not found)
        raise RuntimeResolutionError(f"{absent} is unavailable on PATH; install or configure the existing local tools, then relaunch VIP.")
    user_data = {name: root / name for name in ("libraries", "config", "logs")}
    child_env = {key: value for key, value in env.items() if key not in _SANITIZED_VARIABLES}
    roots = [str(application / "src"), str(application / "experiments")]
    inherited_path = child_env.get("PYTHONPATH")
    # PYTHONPATH was removed above; release roots are the only source roots.
    del inherited_path
    child_env["PYTHONPATH"] = os.pathsep.join(roots)
    child_env["PYTHONNOUSERSITE"] = "1"
    child_env["PYTHONDONTWRITEBYTECODE"] = "1"
    child_env["VIP_RUNTIME_RELEASE_ID"] = str(manifest["release_id"])
    child_env["VIP_RUNTIME_RELEASE_PATH"] = str(selected)
    child_env["VIP_RUNTIME_PYTHON"] = str(python)
    if ffmpeg:
        child_env["VIP_FFMPEG"] = str(Path(ffmpeg).resolve())
    if ffprobe:
        child_env["VIP_FFPROBE"] = str(Path(ffprobe).resolve())
    return ResolvedRuntimeRelease(
        release_id=str(manifest["release_id"]), release_path=selected, application_path=application,
        python_executable=python, python_version=version, python_architecture=architecture,
        dependencies=checked_dependencies, model_references=tuple(model_references),
        ffmpeg_path=Path(ffmpeg).resolve() if ffmpeg else None,
        ffprobe_path=Path(ffprobe).resolve() if ffprobe else None,
        user_data_paths=user_data, child_environment=child_env,
    )


def _locked_dependencies(application: Path) -> list[dict[str, str]]:
    """Read the existing runtime profile without inventing a merged lock.

    The qualified EG2 lock is exact. The MCP lock is retained as provenance
    and requires its distributions to exist, while direct MCP pins are exact.
    Their separately resolved transitive locks disagree on three versions.
    """
    exact: dict[str, str] = {}
    required: set[str] = set()
    files = (("vip-eg2-mps-py313-darwin-arm64-v2.lock", True),
             ("vip04-mcp.lock", False), ("vip04-mcp.in", True))
    for lock_name, enforce_version in files:
        path = application / "requirements" / lock_name
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as error:
            raise RuntimeResolutionError(f"Runtime dependency lockfile is missing or unreadable: {path}") from error
        for line in lines:
            match = re.match(r"^\s*([A-Za-z0-9_.-]+)==([^\\\s;]+)", line)
            if not match:
                continue
            name = re.sub(r"[-_.]+", "-", match.group(1)).lower()
            version = match.group(2)
            required.add(name)
            if enforce_version or (lock_name == "vip04-mcp.lock" and name in {"mcp", "mcp-types"}):
                previous = exact.get(name)
                if previous is not None and previous != version:
                    raise RuntimeResolutionError(f"Runtime profile has conflicting exact versions for {name}")
                exact[name] = version
    return [{"distribution": name, "version": exact.get(name)} for name in sorted(required)]


def resolve_release(workspace: Path, release_path: Path, *, environment: Mapping[str, str] | None = None,
                    require_media_tools: bool = True, generated: bool = False) -> ResolvedRuntimeRelease:
    """Validate the exact release selected by a launcher without following current again."""
    return resolve_current(workspace, environment=environment, require_media_tools=require_media_tools,
                           _pinned_release=release_path, generated=generated)


def verify_release_startup(release_path: Path, python_executable: Path, *, environment: Mapping[str, str] | None = None,
                           generated: bool = False) -> None:
    """Run installed module-origin probes without loading configured model assets."""
    manifest, application = _validate_release(release_path.resolve(strict=True), generated=generated)
    del manifest
    # Preserve a virtual environment's lexical executable path; resolving its
    # symlink can bypass the venv prefix and lose its installed distributions.
    python = python_executable.expanduser()
    if not python.is_file() or not os.access(python, os.X_OK):
        raise RuntimeResolutionError(f"Configured Python executable is unavailable or not executable: {python}")
    python = python.absolute()
    probe = """
import importlib, json, pathlib, sys
sys.path[:0] = sys.argv[1:]
names = ('vip_fvs', 'vip_fvs.bridge', 'vip_fvs.mcp_server', 'vip_fvs.personal_local_model_worker',
         'vip_fvs.source_adapter', 'gate0.canonical_json', 'gate3.authority',
         'persistent_local_index')
origins = {}
for name in names:
    module = importlib.import_module(name)
    origin = getattr(module, '__file__', None)
    if origin is None:
        locations = getattr(module, '__path__', ())
        origin = next(iter(locations), None)
    origins[name] = str(pathlib.Path(origin).resolve()) if origin else None
print(json.dumps(origins, sort_keys=True))
"""
    env = {key: value for key, value in dict(os.environ if environment is None else environment).items()
           if key not in _SANITIZED_VARIABLES}
    env["PYTHONPATH"] = os.pathsep.join((str(application / "src"), str(application / "experiments")))
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        result = subprocess.run(
            [str(python), "-I", "-B", "-c", probe, str(application / "src"), str(application / "experiments")],
            check=False, capture_output=True, text=True, timeout=45, env=env,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeResolutionError(f"Installed runtime model-free startup probe failed: {error}") from error
    if result.returncode:
        detail = result.stderr.strip().splitlines()
        raise RuntimeResolutionError("Installed runtime entrypoint imports failed: " + (detail[-1] if detail else "unknown error"))
    try:
        origins = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeResolutionError("Installed runtime import probe returned invalid output") from error
    required_roots = {"vip_fvs": application / "src" / "vip_fvs",
                      "vip_fvs.bridge": application / "src" / "vip_fvs",
                      "vip_fvs.mcp_server": application / "src" / "vip_fvs",
                      "vip_fvs.personal_local_model_worker": application / "src" / "vip_fvs",
                     "vip_fvs.source_adapter": application / "src" / "vip_fvs",
                      "gate0.canonical_json": application / "src" / "gate0",
                     "gate3.authority": application / "src" / "gate3",
                      "persistent_local_index": application / "experiments" / "persistent_local_index"}
    for module_name, expected_root in required_roots.items():
        origin = origins.get(module_name)
        if not isinstance(origin, str):
            raise RuntimeResolutionError(f"Installed runtime module has no source origin: {module_name}")
        try:
            Path(origin).resolve(strict=True).relative_to(expected_root.resolve(strict=True))
        except (OSError, ValueError) as error:
            raise RuntimeResolutionError(f"Installed runtime imports {module_name} outside the release: {origin}") from error


def _fsync_dir(path: Path) -> None:
    dir_fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
        except Exception:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            raise
        os.replace(temporary, path)
        _fsync_dir(path.parent)
    except OSError as error:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise RuntimeResolutionError(f"Could not atomically write {path}: {error}") from error


def _require_inactive_owner_and_lock(root: Path, mps_lock_path: Path | None) -> None:
    owner_sock = root / "personal" / "owner.sock"
    if owner_sock.is_symlink():
        raise RuntimeResolutionError("ACTIVE_OWNER_OR_LOCK_BUSY")
    if owner_sock.exists():
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(0.5)
        try:
            sock.connect(str(owner_sock))
        except (FileNotFoundError, ConnectionRefusedError):
            pass
        except OSError as error:
            raise RuntimeResolutionError("ACTIVE_OWNER_OR_LOCK_BUSY") from error
        else:
            raise RuntimeResolutionError("ACTIVE_OWNER_OR_LOCK_BUSY")
        finally:
            sock.close()

    effective_lock = mps_lock_path
    if effective_lock is None and (root / "personal").is_dir():
        from vip_fvs.actual_pilot_search_transport import resolve_trusted_global_mps_lock_path
        effective_lock = resolve_trusted_global_mps_lock_path()
    if effective_lock is None:
        return
    try:
        fd = os.open(effective_lock, os.O_RDONLY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise RuntimeResolutionError("ACTIVE_OWNER_OR_LOCK_BUSY") from error
        raise RuntimeResolutionError(f"Cannot inspect MPS lock {effective_lock}: {error}") from error
    try:
        lock_stat = os.fstat(fd)
        if not stat.S_ISREG(lock_stat.st_mode) or lock_stat.st_uid != os.getuid():
            raise RuntimeResolutionError("ACTIVE_OWNER_OR_LOCK_BUSY")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            if error.errno in (errno.EAGAIN, errno.EACCES, errno.EWOULDBLOCK):
                raise RuntimeResolutionError("ACTIVE_OWNER_OR_LOCK_BUSY") from error
            raise RuntimeResolutionError("ACTIVE_OWNER_OR_LOCK_BUSY") from error
        fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def _apply_release_selection(root: Path, target: Path, config_path: Path, config: dict[str, object]) -> None:
    backup_data = config_path.read_bytes()
    _atomic_write_bytes(config_path.with_name("runtime.json.bak"), backup_data)
    _replace_current(root, target)
    pins = config.get("delivery_pins")
    if isinstance(pins, dict):
        updated = dict(config)
        updated_pins = dict(pins)
        updated_pins["manifest"] = hashlib.sha256((target / "release-manifest.json").read_bytes()).hexdigest()
        updated["delivery_pins"] = updated_pins
        _atomic_write_bytes(config_path, (json.dumps(updated, indent=2) + "\n").encode("utf-8"))


def _replace_current(workspace: Path, target: Path) -> None:
    runtime = workspace / "runtime"
    current = runtime / "current"
    temporary = runtime / f".current-{uuid.uuid4().hex}"
    relative_target = os.path.relpath(target, runtime)
    try:
        temporary.symlink_to(relative_target, target_is_directory=True)
        os.replace(temporary, current)
        _fsync_dir(runtime)
    except OSError as error:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise RuntimeResolutionError(f"Could not atomically select VIP runtime release {target}: {error}") from error


def activate_release(workspace: Path, stage: Path, *, python_executable: Path,
                     environment: Mapping[str, str] | None = None, generated: bool = False,
                     mps_lock_path: Path | None = None) -> Path:
    """Publish a validated sibling stage and atomically select it; old releases remain."""
    root = _generated_root(workspace) if generated else workspace.expanduser().resolve(strict=True)
    _require_inactive_owner_and_lock(root, mps_lock_path)
    store = root / "runtime" / "releases"
    if generated and (_generated_destination(stage) != root or not stage.name.startswith(".stage")):
        raise RuntimeResolutionError("Generated stage outside isolated workspace")
    candidate = stage.expanduser().resolve(strict=True)
    if candidate.parent != store.resolve(strict=True):
        raise RuntimeResolutionError("Release staging directory must be a sibling inside runtime/releases")
    manifest, _application = _validate_release(candidate, generated=generated)
    release_id = str(manifest["release_id"])
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,96}", release_id):
        raise RuntimeResolutionError("Release identity cannot be used as a safe directory name")
    final = store / release_id
    if final.exists() or final.is_symlink():
        raise RuntimeResolutionError(f"Immutable release already exists and will not be overwritten: {final}")
    config_path = root / "config" / "runtime.json"
    config = _read_json(config_path, "runtime configuration")
    required_dependencies = _locked_dependencies(candidate / "application")
    additional_dependencies = config.get("dependencies", [])
    if not isinstance(additional_dependencies, list):
        raise RuntimeResolutionError("Runtime dependencies must be a list in config/runtime.json")
    _validate_python(str(python_executable), environment or os.environ,
                     required_dependencies + additional_dependencies)
    verify_release_startup(candidate, python_executable, environment=environment, generated=generated)
    try:
        os.rename(candidate, final)
    except OSError as error:
        raise RuntimeResolutionError(f"Could not publish staged VIP release {candidate}: {error}") from error
    # Revalidate the exact published path before changing current.
    _validate_release(final, generated=generated)
    _apply_release_selection(root, final, config_path, config)
    return final


def rollback_release(workspace: Path, release_id: str, *, generated: bool = False,
                     mps_lock_path: Path | None = None) -> Path:
    """Explicitly select a previously retained, integrity-checked release."""
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,96}", release_id):
        raise RuntimeResolutionError("Invalid rollback release identity")
    root = _generated_root(workspace) if generated else workspace.expanduser().resolve(strict=True)
    _require_inactive_owner_and_lock(root, mps_lock_path)
    target = (root / "runtime" / "releases" / release_id).resolve(strict=True)
    try:
        target.relative_to((root / "runtime" / "releases").resolve(strict=True))
    except ValueError as error:
        raise RuntimeResolutionError("Rollback target is outside the managed release store") from error
    manifest, application = _validate_release(target, generated=generated)
    if manifest.get("release_id") != release_id:
        raise RuntimeResolutionError("Rollback release identity does not match its manifest")
    config_path = root / "config" / "runtime.json"
    config = _read_json(config_path, "runtime configuration")
    required_dependencies = _locked_dependencies(application)
    additional_dependencies = config.get("dependencies", [])
    if not isinstance(additional_dependencies, list):
        raise RuntimeResolutionError("Runtime dependencies must be a list in config/runtime.json")
    python_executable = config.get("python_executable")
    python, _version, _arch, _checked = _validate_python(
        python_executable, os.environ, required_dependencies + additional_dependencies
    )
    verify_release_startup(target, python, environment=os.environ, generated=generated)
    _apply_release_selection(root, target, config_path, config)
    return target
