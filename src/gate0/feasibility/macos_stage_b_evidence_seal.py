"""Explicit-handoff N4B seal and additive S9 tree production."""
from __future__ import annotations

import hashlib
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile

from gate0.feasibility.macos_stage_b_evidence_constants import (
    EvidenceDagError, EvidenceFailureCode, FrozenArtifact,
    N4ASealHandoff, N4BPublicationIndeterminateError,
    N4BPublicationRefusedError, S7AnchorCreateResult, SealResult,
)
from gate0.feasibility import macos_stage_b_evidence_anchor as anchor_mod
from gate0.feasibility import macos_stage_b_evidence_boundary as boundary_mod
from gate0.feasibility import macos_stage_b_evidence_git as git_mod
from gate0.feasibility import macos_stage_b_evidence_projection as projection_mod

_HEX40 = re.compile(r"[0-9a-f]{40}\Z")
_MEMBER_FIELDS = (
    ("executable-code-region.bin", "executable_code_region_bytes"),
    ("Info.plist", "info_plist_bytes"),
    ("CodeResources", "code_resources_bytes"),
    ("superblob-index.bin", "superblob_index_bytes"),
    ("CodeDirectory", "code_directory_bytes"),
    ("Entitlements.blob", "entitlements_blob_bytes"),
    ("DER-Entitlements.blob", "der_entitlements_blob_bytes"),
    ("identity.json", "canonical_identity_json_bytes"),
)
_FIXED_S9_PATHS = (
    "S9/executable-code-region.bin",
    "S9/Info.plist",
    "S9/CodeResources",
    "S9/superblob-index.bin",
    "S9/CodeDirectory",
    "S9/Entitlements.blob",
    "S9/DER-Entitlements.blob",
    "S9/identity.json",
)


def _fail(reason: str) -> None:
    raise EvidenceDagError(EvidenceFailureCode.EVIDENCE_REFERENCE_UNRESOLVED, reason)


def _git_input(
    argv: tuple[str, ...], cwd: Path, input_bytes: bytes,
    *, index_file: Path | None = None,
    object_directory: Path | None = None,
    alternate_object_directory: Path | None = None,
) -> bytes:
    """Run a bounded local Git plumbing command with a sanitized environment."""
    if (type(argv) is not tuple or not argv
            or any(type(value) is not str or not value or "\x00" in value for value in argv)
            or type(input_bytes) is not bytes):
        _fail("invalid N4B Git plumbing request")
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(Path.home()),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
        "LC_ALL": "C",
    }
    if index_file is not None:
        env["GIT_INDEX_FILE"] = str(index_file)
    if object_directory is not None:
        env["GIT_OBJECT_DIRECTORY"] = str(object_directory)
    if alternate_object_directory is not None:
        env["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = str(alternate_object_directory)
    try:
        result = subprocess.run(
            ("git", *argv), cwd=cwd, env=env, input=input_bytes,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=10, check=False, shell=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        _fail(f"N4B Git plumbing failed: {type(exc).__name__}")
    if result.returncode != 0 or len(result.stdout) > 16 * 1024 * 1024:
        _fail("N4B Git plumbing failed or exceeded output bound")
    return result.stdout


def _validate_handoff_content(handoff: N4ASealHandoff) -> tuple[tuple[str, bytes], ...]:
    primitive = handoff.measured_primitive
    projection = handoff.projection
    if type(primitive) is not boundary_mod.N4ABoundaryPrimitive:
        _fail("N4B handoff primitive has invalid type")
    if type(projection) is not projection_mod.SignedImageProjection:
        _fail("N4B handoff projection has invalid type")
    document_bytes = projection.canonical_identity_json_bytes
    if type(document_bytes) is not bytes:
        _fail("N4B identity document is not immutable bytes")
    try:
        document = json.loads(document_bytes.decode("utf-8", "strict"))
        validated = projection_mod._validate_canonical_identity_document(document)
        canonical = projection_mod._serialize_canonical_identity_json(validated)
    except (EvidenceDagError, UnicodeError, ValueError, TypeError) as exc:
        _fail(f"N4B handoff identity is malformed: {type(exc).__name__}")
    primitive_document = validated["n4a_boundary_primitive"]
    expected_primitive = {
        "format": primitive.format,
        "renderer_input_sha256": primitive.renderer_input_sha256,
        "renderer_input_octets": primitive.renderer_input_octets,
        "signer_entitlements_sha256": primitive.signer_entitlements_sha256,
        "signer_entitlements_octets": primitive.signer_entitlements_octets,
    }
    if canonical != document_bytes or primitive_document != expected_primitive:
        _fail("N4B identity is not canonical or does not bind the handoff primitive")
    members = []
    for name, field_name in _MEMBER_FIELDS:
        value = getattr(projection, field_name)
        if type(value) is not bytes:
            _fail(f"N4B projection member {name} is not immutable bytes")
        members.append((f"S9/{name}", value))
    if {path for path, _value in members} != set(_FIXED_S9_PATHS):
        _fail("N4B handoff member mapping differs from the fixed S9 path set")
    return tuple(members)


def _read_and_verify_s7(s7: S7AnchorCreateResult, context):
    if type(s7) is not S7AnchorCreateResult:
        _fail("N4B parent must be the exact S7 anchor result")
    if (s7.commit_sha != context.evaluation_commit
            or not isinstance(s7.commit_sha, str) or not _HEX40.fullmatch(s7.commit_sha)):
        _fail("N4B S7 anchor differs from the handoff repository context")
    roles = ("S1", "S2", "S3", "S4")
    paths = ("S1.json", "S2.plist", "S3.json", "S4.json")
    artifacts = tuple(
        FrozenArtifact(role, path, git_mod.read_blob_at(s7.commit_sha, path), "", 0)
        for role, path in zip(roles, paths)
    )
    artifacts = tuple(
        FrozenArtifact(item.role, item.repository_path, item.data,
                       hashlib.sha256(item.data).hexdigest(), len(item.data))
        for item in artifacts
    )
    if not anchor_mod.verify_s7_anchor(s7, artifacts).passed:
        _fail("N4B S7 anchor failed exact Git-object verification")
    return artifacts


def _tree_entries(
    treeish: str, root: Path, *, object_directory: Path | None = None,
    alternate_object_directory: Path | None = None,
) -> dict[str, tuple[str, str, str]]:
    raw = _git_input(
        ("ls-tree", "-rz", "--full-tree", treeish), root, b"",
        object_directory=object_directory,
        alternate_object_directory=alternate_object_directory,
    )
    entries: dict[str, tuple[str, str, str]] = {}
    try:
        for row in raw.split(b"\0"):
            if not row:
                continue
            metadata, path = row.split(b"\t", 1)
            mode, kind, oid = metadata.split(b" ", 2)
            decoded_path = path.decode("utf-8", "strict")
            if decoded_path in entries:
                _fail("N4B Git tree contains a duplicate path")
            entries[decoded_path] = (
                mode.decode("ascii", "strict"),
                kind.decode("ascii", "strict"),
                oid.decode("ascii", "strict"),
            )
    except (ValueError, UnicodeError) as exc:
        _fail(f"N4B Git tree listing is malformed: {type(exc).__name__}")
    return entries


def _validate_staged_tree(
    s7: S7AnchorCreateResult,
    tree_sha: str,
    members: tuple[tuple[str, bytes], ...],
    root: Path,
    *, object_directory: Path, alternate_object_directory: Path,
) -> dict[str, tuple[str, str, str]]:
    before = _tree_entries(s7.commit_sha, root)
    staged = _tree_entries(
        tree_sha, root, object_directory=object_directory,
        alternate_object_directory=alternate_object_directory,
    )
    if (set(staged) - set(before) != set(_FIXED_S9_PATHS)
            or set(before) - set(staged)
            or {path: staged[path] for path in before} != before):
        _fail("N4B tree differs from S7 by more than its fixed additive projection")
    for path, expected_bytes in members:
        entry = staged.get(path)
        if entry is None or entry[:2] != ("100644", "blob"):
            _fail("N4B projection path is not a regular blob")
        object_id = entry[2]
        object_type = _git_input(
            ("cat-file", "-t", object_id), root, b"",
            object_directory=object_directory,
            alternate_object_directory=alternate_object_directory,
        ).decode("ascii", "strict").strip()
        if object_type != "blob":
            _fail("N4B projection entry does not reference a blob")
        actual_bytes = _git_input(
            ("cat-file", "blob", object_id), root, b"",
            object_directory=object_directory,
            alternate_object_directory=alternate_object_directory,
        )
        if actual_bytes != expected_bytes:
            _fail("N4B Git object bytes differ from the exact handoff projection")
    identity = dict(members)["S9/identity.json"]
    if tree_sha.encode("ascii") in identity:
        _fail("N4B identity embeds its own tree object id")
    return staged


def _pack_payload(
    commit_sha: str, parent_sha: str, root: Path, *,
    object_directory: Path, alternate_object_directory: Path,
) -> tuple[str, bytes, bytes]:
    packed = _git_input(
        ("pack-objects", "--stdout", "--revs"), root,
        f"{commit_sha}\n^{parent_sha}\n".encode("ascii"),
        object_directory=object_directory,
        alternate_object_directory=alternate_object_directory,
    )
    pack_id_output = _git_input(
        ("index-pack", "--stdin", "--strict"), root, packed,
        object_directory=object_directory,
        alternate_object_directory=alternate_object_directory,
    ).decode("ascii", "strict").split()
    pack_ids = [value for value in pack_id_output if _HEX40.fullmatch(value)]
    if len(pack_ids) != 1:
        _fail("N4B temporary pack returned a malformed object id")
    pack_sha = pack_ids[0]
    pack_directory = object_directory / "pack"
    pack_path = pack_directory / f"pack-{pack_sha}.pack"
    index_path = pack_directory / f"pack-{pack_sha}.idx"
    if (not pack_path.is_file() or pack_path.is_symlink()
            or not index_path.is_file() or index_path.is_symlink()):
        _fail("N4B temporary pack or index is unavailable")
    return pack_sha, pack_path.read_bytes(), index_path.read_bytes()


def _verify_published_candidate(
    commit_sha: str, tree_sha: str, parent_sha: str, pack_sha: str,
    members: tuple[tuple[str, bytes], ...], root: Path,
) -> dict[str, tuple[str, str, str]]:
    """Reread every seal invariant using only the repository's real ODB."""
    expected_bytes = dict(members)
    stage = "real_odb_commit_type"

    def run(argv: tuple[str, ...]) -> bytes:
        return _git_input(argv, root, b"")

    try:
        if run(("cat-file", "-t", commit_sha)).decode("ascii", "strict").strip() != "commit":
            _fail("published N4B object is not a commit")

        stage = "real_odb_commit_parent"
        parents = run(("rev-list", "--parents", "-n", "1", commit_sha))
        if parents.decode("ascii", "strict").split() != [commit_sha, parent_sha]:
            _fail("published N4B commit does not have the exact sole S7 parent")

        stage = "real_odb_commit_tree"
        actual_tree = run(("rev-parse", "--verify", f"{commit_sha}^{{tree}}"))
        if actual_tree.decode("ascii", "strict").strip() != tree_sha:
            _fail("published N4B commit tree differs from the validated tree")

        stage = "real_odb_tree_entries"
        before = _tree_entries(parent_sha, root)
        published = _tree_entries(commit_sha, root)
        if (set(published) - set(before) != set(_FIXED_S9_PATHS)
                or set(before) - set(published)
                or {path: published[path] for path in before} != before):
            _fail("published N4B tree differs from the fixed additive S9 projection")

        for path in _FIXED_S9_PATHS:
            stage = f"real_odb_blob_type:{path}"
            entry = published.get(path)
            if entry is None or entry[:2] != ("100644", "blob"):
                _fail("published N4B projection member is not a regular blob")
            object_type = run(("cat-file", "-t", entry[2]))
            if object_type.decode("ascii", "strict").strip() != "blob":
                _fail("published N4B projection object is not a blob")

            stage = f"real_odb_blob_bytes:{path}"
            if run(("cat-file", "blob", entry[2])) != expected_bytes[path]:
                _fail("published N4B blob bytes differ from the handoff projection")

        stage = "real_odb_no_self_reference"
        identity = expected_bytes["S9/identity.json"]
        if any(value.encode("ascii") in identity for value in (commit_sha, tree_sha, parent_sha)):
            _fail("published N4B identity contains a prohibited self-reference")
        return published
    except N4BPublicationIndeterminateError:
        raise
    except Exception as exc:
        raise N4BPublicationIndeterminateError(
            EvidenceFailureCode.EVIDENCE_REFERENCE_UNRESOLVED,
            f"N4B publication became visible but {stage} failed: {type(exc).__name__}",
            commit_sha, tree_sha, pack_sha, stage,
        ) from exc


class _PublicationLock:
    """Stable POSIX lock object kept through real-ODB verification.

    This deliberately avoids a generator-based context manager: the project
    error base freezes diagnostic fields, while generator context managers
    attempt to reassign ``__traceback__`` during exception propagation.
    """

    def __init__(self, root: Path):
        if os.name != "posix" or not hasattr(fcntl, "flock"):
            _fail("N4B publication requires POSIX advisory locks")
        common_git_dir = Path(
            _git_input(("rev-parse", "--git-common-dir"), root, b"")
            .decode("utf-8", "strict").strip()
        )
        if not common_git_dir.is_absolute():
            common_git_dir = root / common_git_dir
        common_git_dir = common_git_dir.resolve(strict=True)
        self.lock_path = common_git_dir / "gate0-n4b-pack-publication.lock"
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        self.descriptor = os.open(self.lock_path, flags, 0o600)
        self.locked = False
        if not stat.S_ISREG(os.fstat(self.descriptor).st_mode):
            os.close(self.descriptor)
            self.descriptor = -1
            _fail("N4B publication lock is not a regular file")

    def __enter__(self):
        fcntl.flock(self.descriptor, fcntl.LOCK_EX)
        self.locked = True
        return self

    def __exit__(self, exception_type, exception, traceback):
        if self.locked:
            fcntl.flock(self.descriptor, fcntl.LOCK_UN)
            self.locked = False
        os.close(self.descriptor)
        self.descriptor = -1
        return False


def _publication_lock(root: Path) -> _PublicationLock:
    """Serialize cooperating publishers; intentionally retain the lock file."""
    return _PublicationLock(root)


def _fsync_directory(path: Path) -> None:
    """Persist directory-entry changes on supported POSIX filesystems."""
    if os.name != "posix":
        raise OSError("directory fsync requires a supported POSIX filesystem")
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    descriptor = os.open(path, flags)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _publish_object_pack(
    object_directory: Path, pack_sha: str, pack_bytes: bytes, index_bytes: bytes,
    commit_sha: str, tree_sha: str,
) -> None:
    """Publish the index first and the pack last as the visibility point."""
    pack_directory = object_directory / "pack"
    try:
        pack_directory_existed = pack_directory.is_dir()
        pack_directory.mkdir(parents=True, exist_ok=True)
        if not pack_directory_existed:
            _fsync_directory(pack_directory.parent)
        pack_path = pack_directory / f"pack-{pack_sha}.pack"
        index_path = pack_directory / f"pack-{pack_sha}.idx"
        if os.path.lexists(pack_path) or os.path.lexists(index_path):
            _fail("N4B validated pack path already exists in the repository")
        staged_pack: Path | None = None
        staged_index: Path | None = None
        try:
            def stage(payload: bytes) -> Path:
                descriptor, name = tempfile.mkstemp(
                    prefix=".gate0-n4b-", suffix=".tmp", dir=pack_directory,
                )
                path = Path(name)
                with os.fdopen(descriptor, "wb") as staged_file:
                    staged_file.write(payload)
                    staged_file.flush()
                    os.fsync(staged_file.fileno())
                return path

            staged_pack = stage(pack_bytes)
            staged_index = stage(index_bytes)
            os.link(staged_index, index_path)
            try:
                _fsync_directory(pack_directory)
            except OSError as exc:
                _fail(
                    "N4B index was linked but its directory sync failed; "
                    f"orphan index residue preserved at {index_path.name}: {type(exc).__name__}"
                )
            try:
                os.link(staged_pack, pack_path)
            except OSError as exc:
                if not os.path.lexists(pack_path):
                    _fail(
                        "N4B validated pack could not be published; "
                        f"orphan index residue preserved at {index_path.name}: {type(exc).__name__}"
                    )
            try:
                _fsync_directory(pack_directory)
            except OSError as exc:
                raise N4BPublicationIndeterminateError(
                    EvidenceFailureCode.EVIDENCE_REFERENCE_UNRESOLVED,
                    f"N4B pack is visible but its directory sync failed: {type(exc).__name__}",
                    commit_sha, tree_sha, pack_sha, "pack_directory_sync",
                ) from exc
        finally:
            for staged_path in (staged_pack, staged_index):
                if staged_path is None:
                    continue
                try:
                    staged_path.unlink()
                except OSError:
                    pass
    except EvidenceDagError:
        raise
    except OSError as exc:
        _fail(f"N4B validated pack publication failed: {type(exc).__name__}")


def _write_b(s7: S7AnchorCreateResult, members: tuple[tuple[str, bytes], ...]) -> SealResult:
    root = git_mod._root()
    with tempfile.TemporaryDirectory(prefix="gate0-n4b-") as temporary:
        temporary_path = Path(temporary)
        object_directory = temporary_path / "objects"
        object_directory.mkdir()
        index_file = temporary_path / "index"
        alternate_object_directory = Path(
            _git_input(("rev-parse", "--git-path", "objects"), root, b"")
            .decode("utf-8", "strict").strip()
        )
        if not alternate_object_directory.is_absolute():
            alternate_object_directory = root / alternate_object_directory
        alternate_object_directory = alternate_object_directory.resolve(strict=True)
        real_object_directory = alternate_object_directory
        git_options = {
            "object_directory": object_directory,
            "alternate_object_directory": alternate_object_directory,
        }
        _git_input(("read-tree", s7.commit_sha), root, b"", index_file=index_file,
                   **git_options)
        for path, value in members:
            oid = _git_input(("hash-object", "-w", "--stdin"), root, value,
                             **git_options).decode("ascii", "strict").strip()
            if not _HEX40.fullmatch(oid):
                _fail("N4B projection blob returned a malformed object id")
            _git_input(
                ("update-index", "--add", "--cacheinfo", "100644", oid, path),
                root, b"", index_file=index_file, **git_options,
            )
        tree_sha = _git_input(("write-tree",), root, b"", index_file=index_file,
                              **git_options).decode("ascii", "strict").strip()
        if not _HEX40.fullmatch(tree_sha):
            _fail("N4B tree returned a malformed object id")
        staged_entries = _validate_staged_tree(
            s7, tree_sha, members, root,
            object_directory=object_directory,
            alternate_object_directory=alternate_object_directory,
        )
        commit_sha = _git_input(
            ("-c", "user.name=Gate0 N4B", "-c", "user.email=gate0-n4b@example.invalid",
             "commit-tree", tree_sha, "-p", s7.commit_sha),
            root, b"N4B evidence seal\n", **git_options,
        ).decode("ascii", "strict").strip()
        if not _HEX40.fullmatch(commit_sha):
            _fail("N4B commit returned a malformed object id")
        if (_git_input(("rev-list", "--parents", "-n", "1", commit_sha), root, b"",
                       **git_options).decode("ascii", "strict").split()
                != [commit_sha, s7.commit_sha]
                or _git_input(("rev-parse", "--verify", f"{commit_sha}^{{tree}}"),
                              root, b"", **git_options).decode("ascii", "strict").strip()
                != tree_sha):
            _fail("N4B commit parent or tree differs from the validated candidate")
        for path, value in members:
            oid = _git_input(("rev-parse", "--verify", f"{commit_sha}:{path}"),
                             root, b"", **git_options).decode("ascii", "strict").strip()
            if _git_input(("cat-file", "blob", oid), root, b"", **git_options) != value:
                _fail("N4B committed blob reread differs from the handoff bytes")
        pack_sha, pack_bytes, index_bytes = _pack_payload(
            commit_sha, s7.commit_sha, root,
            object_directory=object_directory,
            alternate_object_directory=alternate_object_directory,
        )
    with _publication_lock(root):
        _publish_object_pack(
            real_object_directory, pack_sha, pack_bytes, index_bytes,
            commit_sha, tree_sha,
        )
        published_entries = _verify_published_candidate(
            commit_sha, tree_sha, s7.commit_sha, pack_sha, members, root,
        )
    identity = dict(members)["S9/identity.json"]
    result_members = tuple(
        (path, published_entries[path][2]) for path in _FIXED_S9_PATHS
    )
    return SealResult(
        commit_sha, tree_sha, s7.commit_sha,
        result_members, hashlib.sha256(identity).hexdigest(),
    )


def seal_n4b(s7: S7AnchorCreateResult, handoff: N4ASealHandoff) -> SealResult:
    """Seal the exact live N4A handoff beneath its exact S7 anchor."""
    try:
        context = boundary_mod._claim_n4a_handoff(handoff)
        _read_and_verify_s7(s7, context)
        members = _validate_handoff_content(handoff)
        return _write_b(s7, members)
    except N4BPublicationIndeterminateError:
        raise
    except EvidenceDagError as exc:
        raise N4BPublicationRefusedError(exc.code, exc.reason) from exc
