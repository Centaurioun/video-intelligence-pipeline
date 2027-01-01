"""One request per process from the local desktop. Never exposed as MCP tools."""
import base64
import errno
import json
import os
import plistlib
import shutil
import stat
import subprocess
import sys
import tempfile
import uuid
from contextlib import closing
from fractions import Fraction
from pathlib import Path

from . import portable_backup as backup, portable_catalog as catalog, portable_snapshot as ps
from .personal_library_registry import PersonalLibraryRegistry


_TOKEN_ERROR_CODES = {
    "STORAGE_RELEASE_MISMATCH": "STORAGE_RELEASE_MISMATCH",
    "STORAGE_INTERPRETER_MISMATCH": "STORAGE_INTERPRETER_MISMATCH",
    "INVALID_AGENT": "INVALID_AGENT",
    "STALE_LIBRARY_GENERATION": "STALE_LIBRARY_GENERATION",
    "SOURCE_NOT_FOUND": "SOURCE_NOT_FOUND",
    "NO_PREVIEW": "NO_PREVIEW",
    "INVALID_VAULT": "INVALID_VAULT",
    "UNKNOWN_LIBRARY": "UNKNOWN_LIBRARY",
    "INVALID_ACTION": "INVALID_ACTION",
    "WRONG_PUBLISHER": "WRONG_PUBLISHER",
    "INVALID_NAME": "INVALID_NAME",
    "ROLLBACK_OR_FORK": "ROLLBACK_OR_FORK",
    "UNORDERED_EXPORT": "UNORDERED_EXPORT",
    "DAMAGED_BACKUP_OBJECT": "DAMAGED_BACKUP_OBJECT",
    "DAMAGED_BACKUP_REFERENCES": "DAMAGED_BACKUP_OBJECT",
    "BACKUP_BINDING": "DAMAGED_BACKUP_OBJECT",
    "SNAPSHOT_DIGEST_MISMATCH": "DAMAGED_BACKUP_OBJECT",
    "WRONG_SNAPSHOT": "DAMAGED_BACKUP_OBJECT",
    "WRONG_LIBRARY": "DAMAGED_BACKUP_OBJECT",
    "NO_VALID_VERSION": "DAMAGED_BACKUP_OBJECT",
    "UNKNOWN_BACKUP": "DAMAGED_BACKUP_OBJECT",
    "UNKNOWN_VERSION": "DAMAGED_BACKUP_OBJECT",
    "LIBRARY_SCOPE_DENIED": "LIBRARY_SCOPE_DENIED",
    "INVALID_PUBLIC_KEY": "INVALID_PUBLIC_KEY",
    "LAUNCH_AGENT_FAILED": "LAUNCH_AGENT_FAILED",
    "BACKUP_LAUNCHER_UNAVAILABLE": "BACKUP_LAUNCHER_UNAVAILABLE",
}

_EXCEPTION_TYPE_CODES = (
    (ps.InvalidSignature, "WRONG_PUBLISHER"),
    (FileExistsError, "DESTINATION_EXISTS"),
    (PermissionError, "PERMISSION_DENIED"),
    (FileNotFoundError, "FILE_NOT_FOUND"),
    (subprocess.SubprocessError, "LAUNCH_AGENT_FAILED"),
)

ALLOWED_ERROR_CODES = frozenset(
    (*_TOKEN_ERROR_CODES.values(), *(code for _, code in _EXCEPTION_TYPE_CODES),
     "DISK_FULL", "STORAGE_UNAVAILABLE")
)


def _token_error_code(exc):
    if not isinstance(exc, (ValueError, RuntimeError)):
        return None
    return _TOKEN_ERROR_CODES.get(str(exc).strip())


def _os_error_code(exc):
    if isinstance(exc, OSError) and exc.errno == errno.ENOSPC:
        return "DISK_FULL"
    return None


def classify_storage_error(exc):
    token_code = _token_error_code(exc)
    if token_code is not None:
        return token_code
    for exc_type, code in _EXCEPTION_TYPE_CODES:
        if isinstance(exc, exc_type):
            return code
    return _os_error_code(exc) or "STORAGE_UNAVAILABLE"


def emit_storage_error(exc, stream=None):
    target = sys.stderr if stream is None else stream
    target.write(json.dumps({"error_code": classify_storage_error(exc)}, allow_nan=False) + "\n")
    target.flush()


def _parse_public_key(raw_hex):
    try:
        return ps.Ed25519PublicKey.from_public_bytes(bytes.fromhex(raw_hex))
    except (TypeError, ValueError) as exc:
        raise ValueError("INVALID_PUBLIC_KEY") from exc


def _run_launchctl(subcommand, domain, path):
    try:
        # stdin and both output streams belong to the desktop JSON protocol.
        subprocess.run(
            ["/bin/launchctl", subcommand, domain, str(path)], check=True, timeout=20,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    except (subprocess.SubprocessError, OSError) as exc:
        raise RuntimeError("LAUNCH_AGENT_FAILED") from exc


def _agent(base):
    return Path.home() / "Library/LaunchAgents" / f"local.vip.backup.{base.name}.plist"


def _backup_launcher_path(workspace):
    return workspace / "storage/backup_start.py"


def _verify_backup_launcher(launcher):
    try:
        fd = os.open(launcher, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError as exc:
        raise ValueError("BACKUP_LAUNCHER_UNAVAILABLE") from exc
    try:
        info = os.fstat(fd)
    finally:
        os.close(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or (info.st_mode & 0o077) != 0:
        raise ValueError("BACKUP_LAUNCHER_UNAVAILABLE")


def _expected_agent_config(workspace, base, state, label):
    launcher = _backup_launcher_path(workspace)
    return {
        "Label": label,
        "RunAtLoad": True,
        "KeepAlive": True,
        "ThrottleInterval": 60,
        "WorkingDirectory": str(workspace),
        "ProcessType": "Background",
        "Umask": 0o077,
        "ProgramArguments": [
            sys.executable, "-I", "-B", "-u", str(launcher),
            "--vault", str(base), "watch", "--state", str(state),
            "--key", str(base.parent / "publisher.key"),
        ],
        "EnvironmentVariables": {},
    }


def _read_verified_agent(path):
    try:
        dir_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError as exc:
        raise ValueError("INVALID_AGENT") from exc
    os.close(dir_fd)
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ValueError("INVALID_AGENT") from exc
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or (info.st_mode & 0o077) != 0:
            raise ValueError("INVALID_AGENT")
        with os.fdopen(fd, "rb") as stream:
            fd = -1
            raw = stream.read()
    finally:
        if fd >= 0:
            os.close(fd)
    try:
        return plistlib.loads(raw)
    except (plistlib.InvalidFileException, ValueError, TypeError) as exc:
        raise ValueError("INVALID_AGENT") from exc


def _validate_agent_config(config, expected):
    env = config.get("EnvironmentVariables") if isinstance(config, dict) else None
    if (
        not isinstance(config, dict)
        or config.get("Label") != expected["Label"]
        or config.get("ProgramArguments") != expected["ProgramArguments"]
        or not isinstance(env, dict)
        or "PYTHONPATH" in env
        or env != expected["EnvironmentVariables"]
    ):
        raise ValueError("INVALID_AGENT")


def _write_plist_atomic(path, config):
    payload = plistlib.dumps(config)
    tmp_path = path.parent / f".{path.name}.{os.getpid()}.{uuid.uuid4().hex}.tmp"
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW
    fd = os.open(tmp_path, flags, 0o600)
    try:
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "wb") as stream:
                fd = -1
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
        finally:
            if fd >= 0:
                os.close(fd)
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def _automatic(base, state, enabled):
    workspace = base.parents[1]
    path = _agent(base)
    domain = f"gui/{os.getuid()}"
    path.parent.mkdir(exist_ok=True, parents=True)
    expected = _expected_agent_config(workspace, base, state, path.stem)
    existing = _read_verified_agent(path)
    if existing is not None:
        _validate_agent_config(existing, expected)
        if not enabled:
            _run_launchctl("bootout", domain, path)
            path.unlink()
            return
        _verify_backup_launcher(_backup_launcher_path(workspace))
        return
    if not enabled:
        return
    _verify_backup_launcher(_backup_launcher_path(workspace))
    _write_plist_atomic(path, expected)
    try:
        _run_launchctl("bootstrap", domain, path)
    except Exception:
        path.unlink(missing_ok=True)
        raise


def _status(base, public):
    result = dict(versions=[], payload_bytes=0)
    if base.exists():
        result.update(backup.status(base, public))
        if (base / "watch.json").exists():
            report = json.loads(ps.read(base, "watch.json"))
            result.update(saved=report.get("saved"), retry=report.get("retry"))
    return dict(result, library_id=base.name, automatic=_agent(base).is_file())


def _sample(root, key, args):
    manifest, identity, _ = catalog.inspect(root)
    if manifest.sha256 != args["generation"]:
        raise ValueError("STALE_LIBRARY_GENERATION")
    occurrence, revision = args["occurrence_id"], args["source_revision_id"]
    samples = [w for w in identity.expected_coverage if any(
        b["occurrence_id"] == occurrence and b["source_revision_id"] == revision
        for b in w["occurrence_bindings"])]
    if not samples:
        raise ValueError("SOURCE_NOT_FOUND")
    if args["action"] == "preview":
        fingerprint = args["window_fingerprint"]
        library = json.loads(ps.read(root, "snapshot.json"))["library"]
        for _, entry, data in ps.preview_entries(root, library, manifest, identity):
            if (entry["profile"] == "CARD" and entry["source_revision_id"] == revision
                    and entry["window_fingerprint"] == fingerprint
                    and any(w["window_fingerprint"] == fingerprint for w in samples)):
                return dict(image=base64.b64encode(data).decode("ascii"))
        raise ValueError("NO_PREVIEW")
    samples.sort(key=lambda w: (Fraction(w["start_pts"] * w["timebase_num"], w["timebase_den"]),
                                Fraction(w["end_pts_exclusive"] * w["timebase_num"], w["timebase_den"]),
                                w["expected_ordinal"]))
    offset, limit = int(args["offset"]), int(args["limit"])
    fields = ("window_fingerprint", "expected_ordinal", "stream_index", "start_pts",
              "end_pts_exclusive", "timebase_num", "timebase_den")
    return dict(status="OK", library_id=key, generation=manifest.sha256, occurrence_id=occurrence,
                source_revision_id=revision, total=len(samples), offset=offset,
                samples=[{k: w[k] for k in fields} for w in samples[offset:offset + limit]])


def _query(workspace, key, args):
    root = catalog.open_reader(workspace, key)
    if args["action"] == "search":
        from .personal_model_client import PersonalModelExecutionClient
        from .personal_production import production_release
        with closing(PersonalModelExecutionClient(workspace / "personal/owner.sock", production_release(),
                                                  client_id="reader-" + uuid.uuid4().hex)) as client:
            result = dict(catalog.search(
                root, key, client, args["query"], top_k=10, include_relative_path=True,
                **({"expand_terms": True} if args.get("expand_terms") else {}),
            ), status="OK")
    else:
        result = _sample(root, key, args)
    if catalog.open_reader(workspace, key) != root:
        raise ValueError("STALE_LIBRARY_GENERATION")
    return result


def request(workspace, args):
    action, key = args["action"], args.get("library_id")
    if "expand_terms" in args and (action != "search" or type(args["expand_terms"]) is not bool):
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    state, backups = workspace / "personal", workspace / "backups"
    search, visual = args.get("search") == "true", args.get("visual") == "true"
    if action == "import":
        public = _parse_public_key(args["public"])
        return dict(library_id=catalog.register(workspace, Path(args["source"]), public, args["name"], search, visual))
    if action in ("permissions", "remove"):
        catalog.set_permissions(workspace, key, search, visual, remove=action == "remove",
                                expected_revision=args.get("expected_revision"))
        return {}
    if action in ("search", "preview", "samples"):
        return _query(workspace, key, args)
    if backups.is_symlink():
        raise ValueError("INVALID_VAULT")
    with closing(PersonalLibraryRegistry(state / "registry")) as registry:
        libraries = {item.library_id: item.name for item in registry.libraries()}
    key_path = backups / "publisher.key"
    private = ps.Ed25519PrivateKey.from_private_bytes(ps.read(backups, "publisher.key")) if key_path.exists() else None
    if action == "status":
        return dict(backups=[_status(backups / k, private.public_key() if private else None) for k in libraries],
                    readers=[dict(vars(item), revision=item.revision)
                             for item in catalog.listing(workspace).values()],
                    publisher_public=private.public_key().public_bytes_raw().hex() if private else None,
                    free_bytes=shutil.disk_usage(workspace).free)
    if key not in libraries:
        raise ValueError("UNKNOWN_LIBRARY")
    base = backups / key
    if action in ("save", "automatic"):
        backups.mkdir(mode=0o700, exist_ok=True)
        if not private:
            private = ps.new_key(key_path)
            with (backups / "public").open("x") as output:
                output.write(private.public_key().public_bytes_raw().hex())
        if not base.exists():
            backup.create(base, key, private.public_key())
        if action == "save":
            return dict(saved=backup.save(base, state, private))
        _automatic(base, state, args["enabled"] == "true")
        return {}
    public = private.public_key()
    if action == "export":
        backup.extract(base, public, int(args["sequence"]), Path(args["destination"]))
        return {}
    with tempfile.TemporaryDirectory(dir=backups) as tmp:
        dest = Path(tmp) / "restore"
        if action == "verify":
            backup.extract(base, public, backup.status(base, public)["versions"][0], dest)
            return {}
        if action == "restore":
            seq = int(args["sequence"])
            backup.extract(base, public, seq, dest)
            return dict(library_id=catalog.register(workspace, dest, public,
                                                    f"Backup {seq} · {libraries[key][:70]}", restore=True))
    raise ValueError("INVALID_ACTION")


def main(workspace):
    os.umask(0o077)
    try:
        payload = request(workspace, json.load(sys.stdin))
    except Exception as exc:
        emit_storage_error(exc)
        raise SystemExit(1) from None
    print(json.dumps(payload, allow_nan=False))
