"""Explicit-handoff N4B seal and additive S9 tree production."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from gate0.feasibility.macos_stage_b_evidence_constants import (
    EvidenceDagError, EvidenceFailureCode, FrozenArtifact, N4ASealHandoff,
    S7AnchorCreateResult, SealResult,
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


def _fail(reason: str) -> None:
    raise EvidenceDagError(EvidenceFailureCode.EVIDENCE_REFERENCE_UNRESOLVED, reason)


def _git_input(
    argv: tuple[str, ...], cwd: Path, input_bytes: bytes,
    *, index_file: Path | None = None,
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


def _tree_entries(treeish: str, root: Path) -> dict[str, tuple[str, str, str]]:
    raw = git_mod._run_git(("ls-tree", "-rz", "--full-tree", treeish), root).stdout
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
) -> dict[str, tuple[str, str, str]]:
    before = _tree_entries(s7.commit_sha, root)
    staged = _tree_entries(tree_sha, root)
    expected_paths = {path for path, _value in members}
    if (set(staged) - set(before) != expected_paths
            or set(before) - set(staged)
            or {path: staged[path] for path in before} != before):
        _fail("N4B tree differs from S7 by more than its fixed additive projection")
    for path, expected_bytes in members:
        entry = staged.get(path)
        if entry is None or entry[:2] != ("100644", "blob"):
            _fail("N4B projection path is not a regular blob")
        object_id = entry[2]
        if git_mod.object_type(object_id) != "blob":
            _fail("N4B projection entry does not reference a blob")
        actual_bytes = git_mod._run_git(("cat-file", "blob", object_id), root).stdout
        if actual_bytes != expected_bytes:
            _fail("N4B Git object bytes differ from the exact handoff projection")
    identity = dict(members)["S9/identity.json"]
    if tree_sha.encode("ascii") in identity:
        _fail("N4B identity embeds its own tree object id")
    return staged


def _write_b(s7: S7AnchorCreateResult, members: tuple[tuple[str, bytes], ...]) -> SealResult:
    root = git_mod._root()
    with tempfile.TemporaryDirectory(prefix="gate0-n4b-") as temporary:
        index_file = Path(temporary) / "index"
        _git_input(("read-tree", s7.commit_sha), root, b"", index_file=index_file)
        for path, value in members:
            oid = _git_input(("hash-object", "-w", "--stdin"), root, value).decode("ascii", "strict").strip()
            if not _HEX40.fullmatch(oid):
                _fail("N4B projection blob returned a malformed object id")
            _git_input(
                ("update-index", "--add", "--cacheinfo", "100644", oid, path),
                root, b"", index_file=index_file,
            )
        tree_sha = _git_input(("write-tree",), root, b"", index_file=index_file).decode("ascii", "strict").strip()
        if not _HEX40.fullmatch(tree_sha):
            _fail("N4B tree returned a malformed object id")
        staged_entries = _validate_staged_tree(s7, tree_sha, members, root)
        commit_sha = _git_input(
            ("-c", "user.name=Gate0 N4B", "-c", "user.email=gate0-n4b@example.invalid",
             "commit-tree", tree_sha, "-p", s7.commit_sha),
            root, b"N4B evidence seal\n",
        ).decode("ascii", "strict").strip()
        if not _HEX40.fullmatch(commit_sha):
            _fail("N4B commit returned a malformed object id")
        if (git_mod.commit_parent(commit_sha) != s7.commit_sha
                or git_mod.commit_tree(commit_sha) != tree_sha):
            _fail("N4B commit parent or tree differs from the validated candidate")
        for path, value in members:
            if git_mod.read_blob_at(commit_sha, path) != value:
                _fail("N4B committed blob reread differs from the handoff bytes")
    identity = dict(members)["S9/identity.json"]
    result_members = tuple((path, staged_entries[path][2]) for path, _value in members)
    return SealResult(
        commit_sha, tree_sha, s7.commit_sha,
        result_members, hashlib.sha256(identity).hexdigest(),
    )


def seal_n4b(s7: S7AnchorCreateResult, handoff: N4ASealHandoff) -> SealResult:
    """Seal the exact live N4A handoff beneath its exact S7 anchor."""
    context = boundary_mod._claim_n4a_handoff(handoff)
    _read_and_verify_s7(s7, context)
    members = _validate_handoff_content(handoff)
    return _write_b(s7, members)
