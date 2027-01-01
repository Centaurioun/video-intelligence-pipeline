"""Build an allowlisted VIP source release from committed Git objects only."""

from __future__ import annotations

import argparse
import os
import tempfile
import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath
from typing import Iterable

SCHEMA = "vip-runtime-release.v1"
ALLOWLIST_PREFIXES = (
    "src/vip_fvs/",
    "src/gate0/",
    "src/gate1/",
    "src/gate2/",
    "src/gate3/",
    "experiments/persistent_local_index/",
    "scripts/vip_runtime/",
)
LOCAL_V2_OBSERVER = "scripts/vip-eg2-direct-modality-qualification.py"
ALLOWLIST_EXACT = (
    LOCAL_V2_OBSERVER,
    "schemas/gate0/config.json", "config/runtime/eg2-mps-py313-darwin-arm64-v2.json",
    "requirements/vip04-mcp.in", "requirements/vip04-mcp.lock",
    "requirements/vip-eg2-mps-py313-darwin-arm64-v2.in",
    "requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock",
    "src/vip_fvs/data/ballet_terminology_v1.json",
    "LICENSE", "NOTICE",
)
ALLOWED_SUFFIXES = {".py", ".sh", ".md", ".txt", ".json", ".yaml", ".yml", ".toml"}
DENIED_PARTS = {"__pycache__", "tests", "test", "fixtures", "data", "models", "weights", "vectors", "indexes"}
_CREDENTIAL_PATTERNS = (
    re.compile(rb"\bsk-[A-Za-z0-9_-]{20,}\b"),
    re.compile(rb"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(rb"\bAKIA[0-9A-Z]{16}\b"),
)


class ReleaseBuildError(ValueError):
    """The requested source commit cannot form a safe, complete release."""


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args], check=False, capture_output=True, text=True,
    )
    if result.returncode:
        raise ReleaseBuildError(result.stderr.strip() or "git object lookup failed")
    return result.stdout.strip()


def _allowed(path: str) -> bool:
    item = PurePosixPath(path)
    if path in ALLOWLIST_EXACT:
        return True
    if not any(path.startswith(prefix) for prefix in ALLOWLIST_PREFIXES):
        return False
    if any(part in DENIED_PARTS or part.startswith(".") for part in item.parts):
        return False
    return item.suffix.lower() in ALLOWED_SUFFIXES


def _blob_paths(root: Path, commit: str) -> list[str]:
    raw = _git(root, "ls-tree", "-r", "-z", "--full-tree", commit)
    paths: list[str] = []
    for entry in raw.split("\0"):
        if not entry:
            continue
        metadata, path = entry.split("\t", 1)
        mode, kind, _oid = metadata.split(" ", 2)
        if kind != "blob" or mode == "120000":
            if any(path.startswith(prefix) for prefix in ALLOWLIST_PREFIXES):
                raise ReleaseBuildError(f"unsupported non-regular source entry: {path}")
            continue
        if _allowed(path):
            paths.append(path)
    if not paths:
        raise ReleaseBuildError("allowlist produced an empty release")
    return sorted(paths)


def build_release(repository: Path, commit: str, expected_tree: str, destination: Path) -> dict[str, object]:
    repository = repository.resolve(strict=True)
    resolved_commit = _git(repository, "rev-parse", "--verify", f"{commit}^{{commit}}")
    tree = _git(repository, "rev-parse", "--verify", f"{resolved_commit}^{{tree}}")
    if tree != expected_tree:
        raise ReleaseBuildError(f"source tree mismatch: expected {expected_tree}, found {tree}")
    return _assemble(repository, resolved_commit, tree, destination)


def build_generated_release(repository: Path, base_commit: str, expected_tree: str, checkpoint: Path,
                            inventory_sha256: str, destination: Path) -> dict[str, object]:
    """Explicit nonoperational assembly from a recoverable immutable tree."""
    from .runtime_release import _generated_destination

    _generated_destination(destination)
    if destination.exists() or not destination.name.startswith(".stage"):
        raise ReleaseBuildError("Fresh generated staging destination required")
    hashes = (checkpoint / "SHA256SUMS").read_bytes()
    if hashlib.sha256(hashes).hexdigest() != inventory_sha256:
        raise ReleaseBuildError("Preservation inventory digest mismatch")
    names = {"STATE.json", "baseline.diff", "overlay.diff"}
    payloads = {name: (checkpoint / name).read_bytes() for name in names}
    if sorted(hashes.decode().splitlines()) != sorted(
            hashlib.sha256(data).hexdigest() + "  " + name for name, data in payloads.items()):
        raise ReleaseBuildError("Preserved file digest mismatch")
    state = json.loads(payloads["STATE.json"])
    if (state.get("base") != base_commit or state.get("tree") != expected_tree
            or not all(re.fullmatch("[0-9a-f]{40}", x) for x in (base_commit, expected_tree))
            or _git(repository, "cat-file", "-t", base_commit) != "commit"
            or _git(repository, "cat-file", "-t", expected_tree) != "tree"):
        raise ReleaseBuildError("Generated source binding mismatch")
    with tempfile.TemporaryDirectory() as temp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(temp) / "index"))
        def run(*args, data=None):
            result = subprocess.run(["git", "-C", str(repository), *args], env=env, input=data,
                                    capture_output=True)
            if result.returncode:
                raise ReleaseBuildError("Cannot reconstruct preserved index")
            return result.stdout.decode().strip()
        run("read-tree", base_commit)
        for name, key in (("baseline.diff", "index"), ("overlay.diff", "tree")):
            if payloads[name]:
                run("apply", "--cached", "-", data=payloads[name])
            if run("write-tree") != state[key]:
                raise ReleaseBuildError("Reconstructed tree mismatch")
    return _assemble(repository, base_commit, expected_tree, destination, inventory_sha256)


def _assemble(repository, resolved_commit, tree, destination, inventory_sha256=None):
    source = tree if inventory_sha256 is not None else resolved_commit
    if destination.exists() and any(destination.iterdir()):
        raise ReleaseBuildError("destination must not exist or must be empty")
    destination.mkdir(parents=True, exist_ok=True)
    application = destination / "application"
    application.mkdir()
    files: dict[str, str] = {}
    try:
        for path in _blob_paths(repository, source):
            payload = subprocess.run(
                ["git", "-C", str(repository), "show", f"{source}:{path}"],
                check=False, capture_output=True,
            )
            if payload.returncode:
                raise ReleaseBuildError(f"cannot read committed blob: {path}")
            if any(pattern.search(payload.stdout) for pattern in _CREDENTIAL_PATTERNS):
                raise ReleaseBuildError(f"credential-like material is prohibited in a runtime release: {path}")
            if path.startswith("src/"):
                relative = f"application/{path}"
            elif path.startswith("experiments/"):
                relative = f"application/{path}"
            elif path.startswith("scripts/vip_runtime/launchers/"):
                relative = path.replace("scripts/vip_runtime/launchers/", "launchers/", 1)
            elif path.startswith("scripts/vip_runtime/"):
                relative = path.replace("scripts/vip_runtime/", "launchers/vip_runtime/", 1)
            else:
                relative = f"application/{path}"
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(payload.stdout)
            if relative == "launchers/vip-runtime.sh":
                target.chmod(0o700)
            files[relative] = hashlib.sha256(payload.stdout).hexdigest()
        required = {
            "application/src/vip_fvs/mcp_server.py", "application/src/vip_fvs/bridge.py",
            "application/src/gate0/canonical_json.py", "application/src/gate3/authority.py",
            "application/experiments/persistent_local_index/__init__.py",
            "application/config/runtime/eg2-mps-py313-darwin-arm64-v2.json",
            "application/schemas/gate0/config.json", "application/requirements/vip04-mcp.in",
            "application/requirements/vip04-mcp.lock",
            "application/requirements/vip-eg2-mps-py313-darwin-arm64-v2.in",
            "application/requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock",
            "launchers/vip_runtime/runtime_release.py", "launchers/vip_runtime/launch.py", "launchers/vip-runtime.sh",
        }
        if "application/src/vip_fvs/terminology_catalog.py" in files:
            required.add("application/src/vip_fvs/data/ballet_terminology_v1.json")
        if "application/src/vip_fvs/local_v2_session.py" in files:
            required.add(f"application/{LOCAL_V2_OBSERVER}")
        if "application/src/vip_fvs/eg2_model_loader.py" in files:
            required.update({
                "application/src/vip_fvs/_eg2_artifact_io.py",
                "application/src/vip_fvs/_preview_auth_io.py",
            })
        missing = sorted(required - files.keys())
        if missing:
            raise ReleaseBuildError(f"runtime entrypoints absent from source allowlist: {missing}")
        manifest: dict[str, object] = {
            "schema": SCHEMA,
            "release_id": f"{resolved_commit[:12]}-{tree[:12]}",
            "source_commit": resolved_commit,
            "source_tree": tree,
            "application_roots": ["application/src", "application/experiments"],
            "files": dict(sorted(files.items())),
        }
        if inventory_sha256 is not None:
            from .runtime_release import GENERATED_SCHEMA
            del manifest["source_commit"]
            manifest.update(schema=GENERATED_SCHEMA, base_commit=resolved_commit,
                            inventory_sha256=inventory_sha256, release_id="generated-" + tree)
        manifest_path = destination / "release-manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8",
        )
        os.chmod(manifest_path, 0o600)
        os.chmod(destination, 0o700)
        return manifest
    except BaseException:
        # Do not recursively remove caller-owned staging state. Preserve partial
        # output for diagnosis; callers stage in unique, disposable directories.
        raise


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--tree", required=True)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = build_release(args.repository, args.commit, args.tree, args.destination)
    except (OSError, ReleaseBuildError) as error:
        parser.error(str(error))
    print(json.dumps({key: result[key] for key in ("release_id", "source_commit", "source_tree")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
