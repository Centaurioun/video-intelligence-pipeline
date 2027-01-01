"""One request per process from the local desktop. Never exposed as MCP tools."""
import base64
import json
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
import uuid
from contextlib import closing
from fractions import Fraction
from pathlib import Path

from . import portable_backup as backup, portable_catalog as catalog, portable_snapshot as ps
from .personal_library_registry import PersonalLibraryRegistry


def _agent(base):
    return Path.home() / "Library/LaunchAgents" / f"local.vip.backup.{base.name}.plist"


def _automatic(base, state, enabled):
    path = _agent(base)
    domain = f"gui/{os.getuid()}"
    path.parent.mkdir(exist_ok=True, parents=True)
    if path.is_symlink():
        raise ValueError("INVALID_AGENT")
    if path.exists():
        config = plistlib.loads(path.read_bytes())
        if config["Label"] != path.stem or str(base) not in config["ProgramArguments"]:
            raise ValueError("INVALID_AGENT")
        if not enabled:
            subprocess.run(["/bin/launchctl", "bootout", domain, str(path)], check=True, timeout=20)
            path.unlink()
        return
    if not enabled:
        return
    root = Path(__file__).resolve().parents[2]
    config = dict(Label=path.stem, RunAtLoad=True, KeepAlive=True, ThrottleInterval=60,
                  WorkingDirectory=str(root), ProcessType="Background", Umask=0o077,
                  ProgramArguments=[sys.executable, "-B", "-s", "-u", "-m", "vip_fvs.portable_backup",
                                    "--vault", str(base), "watch", "--state", str(state),
                                    "--key", str(base.parent / "publisher.key")],
                  EnvironmentVariables={"PYTHONPATH": os.pathsep.join(str(root / f)
                                                                     for f in ("src", "experiments", "scripts"))})
    with path.open("xb") as stream:
        plistlib.dump(config, stream)
    try:
        subprocess.run(["/bin/launchctl", "bootstrap", domain, str(path)], check=True, timeout=20)
    except Exception:
        path.unlink()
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
        public = ps.Ed25519PublicKey.from_public_bytes(bytes.fromhex(args["public"]))
        return dict(library_id=catalog.register(workspace, Path(args["source"]), public, args["name"], search, visual))
    if action in ("permissions", "remove"):
        catalog.set_permissions(workspace, key, search, visual, remove=action == "remove")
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
                    readers=[vars(item) for item in catalog.listing(workspace).values()],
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
    print(json.dumps(request(workspace, json.load(sys.stdin)), allow_nan=False))
