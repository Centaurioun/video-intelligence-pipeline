"""Versioned, content-addressed operational provenance for generation v2."""
from __future__ import annotations

import hashlib
import os
import re
import stat
import subprocess
import tempfile
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import NoReturn

from persistent_local_index._link_guards import (
    _assert_no_symlink_dir,
    _assert_no_wal_sidecars,
    _assert_optional_no_symlink_dir,
    _assert_optional_regular_single_link,
    _assert_regular_single_link,
    _connect_db_ro_guarded,
    _guarded_vector_size,
    _load_manifest_nofollow,
    _open_readonly_binary_nofollow,
    _read_provenance_record,
    _validate_generation_tree_links,
    _validate_provenance_dir_links,
    _validate_review_write_links,
)
from persistent_local_index.model_space import (
    GenerationSpec,
    canonical_json,
    generation_spec_from_manifest,
    validate_manifest_compatibility,
)
from persistent_local_index.siglip2_native import authentic_session_matches_space
from persistent_local_index.storage import (
    GenerationPaths,
    WriterLock,
    read_committed_counts,
    read_generation_state,
    require_committed_geometry,
)

_HEX_DIGITS = frozenset("0123456789abcdef")
_EXCLUDED_SOURCE_DIRS = frozenset({"tests", "__pycache__"})


_APPROVED_FINDING_RE = re.compile(r"^approved(?:$|[\s\-:])", re.IGNORECASE)


def _is_approved_finding(finding: str) -> bool:
    """Return True only when a review finding begins with a canonical approved prefix."""
    return _APPROVED_FINDING_RE.match(finding.strip()) is not None


@dataclass(frozen=True)
class GenerationArtifactReceipt:
    schema_version: int
    provenance_contract_version: int
    artifact_revision: int
    base_receipt_sha256: str | None
    base_attestation_sha256: str | None
    generation_id: str
    space_id: str
    sampling_policy_id: str
    sampling_policy_version: int
    sampling_interval_seconds: float
    selected_stream_policy: str
    model_identity: str
    model_revision: str
    weights_sha256: str
    processor_digest: str
    image_preprocessing_digest: str
    runtime_identity: str
    device: str
    execution_authorization_ref: str
    producer_source_sha: str
    producer_source_tree_sha256: str
    source_sha256s: tuple[str, ...]
    committed_rows: int
    committed_vector_bytes: int
    artifacts: Mapping[str, Mapping[str, object]]


@dataclass(frozen=True)
class VerifiedGenerationAttestation:
    attestation_sha256: str
    generation_id: str
    receipt_sha256: str
    receipt: Mapping[str, object]
    reviewer_identity: str


@dataclass(frozen=True)
class VerifiedGenerationReceipt:
    receipt_sha256: str
    generation_id: str
    receipt: Mapping[str, object]


@dataclass(frozen=True)
class GenerationReviewAttestation:
    attestation_contract_version: int
    generation_id: str
    artifact_revision: int
    receipt_sha256: str
    artifacts: Mapping[str, Mapping[str, object]]
    reviewer_identity: str
    finding: str


def _canonical_digest(payload: Mapping[str, object]) -> tuple[bytes, str]:
    raw = canonical_json(payload).encode("utf-8")
    return raw, hashlib.sha256(raw).hexdigest()


def _fsync_directory(directory: Path) -> None:
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    dir_fd = os.open(directory, flags)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)


def _write_immutable_exclusive(
    destination: Path, raw: bytes, *, exists_error: str
) -> None:
    """Stage immutable bytes in a hidden temp file and publish via hard link.

    Using ``os.link`` rather than ``os.replace`` preserves exclusive-create
    immutability (existing records raise ``FileExistsError`` and are never
    overwritten), while staging prevents truncated ``0o444`` files on crash or
    ``ENOSPC``.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(destination.parent),
        prefix=f".{destination.stem}-",
        suffix=".tmp",
    )
    tmp_path = Path(tmp_name)
    published = False
    try:
        try:
            stream = os.fdopen(fd, "wb")
        except BaseException:
            os.close(fd)
            raise
        with stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(tmp_path, 0o444)
        try:
            os.link(tmp_path, destination)
        except FileExistsError as exc:
            raise ValueError(exists_error) from exc
        published = True
    finally:
        tmp_path.unlink(missing_ok=True)
    if published:
        _fsync_directory(destination.parent)


def _artifact(path: Path) -> dict[str, object]:
    try:
        path.lstat()
    except FileNotFoundError as exc:
        raise ValueError(f"PROVENANCE_ARTIFACT_MISSING:{path.name}") from exc
    digest = hashlib.sha256()
    size = 0
    with _open_readonly_binary_nofollow(path, f"PROVENANCE_ARTIFACT:{path.name}") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            size += len(block)
            digest.update(block)
    return {"sha256": digest.hexdigest(), "size_bytes": size}


def _verified_db_geometry(paths: GenerationPaths, spec: GenerationSpec) -> tuple[int, int]:
    conn = _connect_db_ro_guarded(paths, immutable=True)
    try:
        rows, vector_bytes = read_committed_counts(conn)
        state = read_generation_state(conn)
        require_committed_geometry(rows, vector_bytes, spec.space.embedding_dim * 4)
        expected = {
            "generation_id": spec.generation_id, "schema_version": spec.schema_version,
            "space_id": spec.space_id, "sampling_policy_id": spec.sampling_policy_id,
            "sampling_policy_version": spec.sampling_policy_version,
            "sampling_interval_seconds": spec.sampling_interval_seconds,
            "provenance_contract_version": spec.provenance_contract_version,
        }
        if any(state.get(key) != value for key, value in expected.items()):
            raise ValueError("PROVENANCE_DATABASE_IDENTITY_MISMATCH")
        return rows, vector_bytes
    finally:
        conn.close()


def artifact_set(paths: GenerationPaths, spec: GenerationSpec) -> tuple[dict[str, object], int, int]:
    _assert_no_symlink_dir(paths.root, "GENERATION_ROOT")
    validate_manifest_compatibility(_load_manifest_nofollow(paths.manifest), spec)
    _assert_no_wal_sidecars(paths.database)
    rows, vector_bytes = _verified_db_geometry(paths, spec)
    vector_size = _guarded_vector_size(paths.vectors)
    if vector_size != vector_bytes:
        raise ValueError(f"PROVENANCE_VECTOR_PREFIX_MISMATCH:{vector_size}!={vector_bytes}")
    return ({"manifest": _artifact(paths.manifest), "database": _artifact(paths.database),
             "vectors": _artifact(paths.vectors)}, rows, vector_bytes)


def _complete_source_hashes(paths: GenerationPaths) -> tuple[str, ...]:
    conn = _connect_db_ro_guarded(paths, immutable=True)
    try:
        return tuple(row[0] for row in conn.execute(
            "SELECT DISTINCT source_sha256 FROM source_objects WHERE state='COMPLETE' ORDER BY source_sha256"
        ))
    finally:
        conn.close()


def _is_lowercase_hex(value: object, length: int) -> bool:
    return (
        isinstance(value, str)
        and len(value) == length
        and set(value) <= _HEX_DIGITS
    )


def _producer_source_root() -> Path:
    return Path(__file__).resolve().parent


def _producer_source_sha() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=Path(__file__).resolve().parents[2],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError("PRODUCER_SOURCE_REVISION_UNAVAILABLE") from exc


def _is_excluded_source_entry(name: str) -> bool:
    return name.startswith(".") or name in _EXCLUDED_SOURCE_DIRS


def _prune_source_dirnames(dirnames: list[str]) -> list[str]:
    return sorted(name for name in dirnames if not _is_excluded_source_entry(name))


def _relative_source_error_target(package_root: Path, filename: object) -> str:
    if not isinstance(filename, (str, os.PathLike)):
        return "."
    target = Path(filename)
    if target.is_relative_to(package_root):
        return target.relative_to(package_root).as_posix()
    return target.name or "."


def _raise_source_tree_traversal_error(
    package_root: Path, exc: OSError
) -> NoReturn:
    rel_target = _relative_source_error_target(package_root, exc.filename)
    raise ValueError(f"PRODUCER_SOURCE_TREE_TRAVERSAL_FAILED:{rel_target}") from exc


def _lstat_source_mode(path: Path, rel_posix: str) -> int:
    try:
        return os.lstat(path).st_mode
    except OSError as exc:
        raise ValueError(
            f"PRODUCER_SOURCE_TREE_TRAVERSAL_FAILED:{rel_posix}"
        ) from exc


def _require_regular_source_file(path: Path, rel_posix: str) -> None:
    mode = _lstat_source_mode(path, rel_posix)
    if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
        raise ValueError(f"PRODUCER_SOURCE_TREE_NON_REGULAR_FILE:{rel_posix}")


def _require_regular_source_dir(path: Path, rel_posix: str) -> None:
    mode = _lstat_source_mode(path, rel_posix)
    if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
        raise ValueError(f"PRODUCER_SOURCE_TREE_SYMLINK_DIR:{rel_posix}")


def _validate_source_directories(
    package_root: Path, directory: Path, dirnames: list[str]
) -> None:
    for name in dirnames:
        full_path = directory / name
        rel_posix = full_path.relative_to(package_root).as_posix()
        _require_regular_source_dir(full_path, rel_posix)


def _directory_python_entries(
    package_root: Path, directory: Path, names: list[str]
) -> list[tuple[str, Path]]:
    entries: list[tuple[str, Path]] = []
    for name in names:
        if name.startswith(".") or not name.endswith(".py"):
            continue
        full_path = directory / name
        rel_posix = full_path.relative_to(package_root).as_posix()
        _require_regular_source_file(full_path, rel_posix)
        entries.append((rel_posix, full_path))
    return entries


def _collect_producer_source_files(package_root: Path) -> list[tuple[str, Path]]:
    discovered: list[tuple[str, Path]] = []
    for current_dir, dirnames, filenames in os.walk(
        package_root,
        followlinks=False,
        onerror=lambda exc: _raise_source_tree_traversal_error(package_root, exc),
    ):
        dirnames[:] = _prune_source_dirnames(dirnames)
        current_path = Path(current_dir)
        _validate_source_directories(package_root, current_path, dirnames)
        discovered.extend(
            _directory_python_entries(
                package_root, current_path, filenames + dirnames
            )
        )
    if not discovered:
        raise ValueError("PRODUCER_SOURCE_TREE_EMPTY")
    return sorted(discovered, key=lambda item: item[0])


def _producer_source_tree_sha256(package_root: Path) -> str:
    hasher = hashlib.sha256()
    for rel_posix, full_path in _collect_producer_source_files(package_root):
        content = full_path.read_bytes()
        header = f"{rel_posix}\0{len(content)}\0".encode()
        hasher.update(header)
        hasher.update(content)
    return hasher.hexdigest()


def _validate_finalize_session(spec: GenerationSpec, session: object) -> None:
    if spec.schema_version != 2 or spec.provenance_contract_version != 1:
        raise ValueError("PROVENANCE_REQUIRES_SCHEMA_V2_CONTRACT_V1")
    if not authentic_session_matches_space(session, spec.space):
        raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")


def _validate_finalize_metadata(
    revision: int, execution_authorization_ref: str
) -> None:
    if revision < 1:
        raise ValueError("PROVENANCE_REVISION_INVALID")
    if not execution_authorization_ref.strip():
        raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")


def finalize_generation_receipt(
    paths: GenerationPaths, spec: GenerationSpec, session: object, *, revision: int,
    base_receipt_sha256: str | None = None, base_attestation_sha256: str | None = None,
    execution_authorization_ref: str,
) -> GenerationArtifactReceipt:
    _validate_finalize_session(spec, session)
    _validate_finalize_metadata(revision, execution_authorization_ref)
    artifacts, rows, vector_bytes = artifact_set(paths, spec)
    profile = session.profile
    source_sha256s = _complete_source_hashes(paths)
    producer_source_sha = _producer_source_sha()
    producer_source_tree_sha256 = _producer_source_tree_sha256(_producer_source_root())
    receipt = GenerationArtifactReceipt(
        spec.schema_version, 1, revision, base_receipt_sha256, base_attestation_sha256,
        spec.generation_id, spec.space_id, spec.sampling_policy_id,
        spec.sampling_policy_version, spec.sampling_interval_seconds,
        spec.selected_stream_policy, profile.model_id, profile.frozen_revision,
        profile.weights_sha256, profile.processor_digest, profile.image_preprocessing_digest,
        session.runtime_identity, session.device, execution_authorization_ref,
        producer_source_sha, producer_source_tree_sha256, source_sha256s,
        rows, vector_bytes, artifacts,
    )
    payload = asdict(receipt)
    raw, digest = _canonical_digest(payload)
    destination = paths.root / "provenance" / "receipts" / f"{digest}.json"
    _write_immutable_exclusive(
        destination, raw, exists_error="PROVENANCE_RECEIPT_ALREADY_EXISTS"
    )
    return receipt


def _read_receipt_bytes(
    paths: GenerationPaths, receipt_sha256: str
) -> tuple[bytes, object]:
    if not _is_lowercase_hex(receipt_sha256, 64):
        raise ValueError("RECEIPT_DIGEST_INVALID")
    receipt_path = paths.root / "provenance" / "receipts" / f"{receipt_sha256}.json"
    return _read_provenance_record(paths, receipt_path, "RECEIPT", "RECEIPT_NOT_FOUND_OR_INVALID")


def _assert_canonical_record_digest(
    raw: bytes, record: object, expected_sha256: str, mismatch_error: str
) -> None:
    canonical_bytes = canonical_json(record).encode("utf-8")
    if raw != canonical_bytes:
        raise ValueError(mismatch_error)
    if hashlib.sha256(canonical_bytes).hexdigest() != expected_sha256:
        raise ValueError(mismatch_error)


def _load_verified_receipt_json(
    paths: GenerationPaths, receipt_sha256: str
) -> dict[str, object]:
    raw, receipt = _read_receipt_bytes(paths, receipt_sha256)
    _assert_canonical_record_digest(
        raw, receipt, receipt_sha256, "RECEIPT_DIGEST_MISMATCH"
    )
    if not isinstance(receipt, dict):
        raise ValueError("RECEIPT_GENERATION_MISMATCH")
    if receipt.get("generation_id") != paths.root.name:
        raise ValueError("RECEIPT_GENERATION_MISMATCH")
    return receipt


def _expected_receipt_fields(
    spec: GenerationSpec, rows: int, vector_bytes: int
) -> dict[str, object]:
    return {
        "schema_version": spec.schema_version,
        "provenance_contract_version": 1,
        "space_id": spec.space_id,
        "generation_id": spec.generation_id,
        "sampling_policy_id": spec.sampling_policy_id,
        "sampling_policy_version": spec.sampling_policy_version,
        "sampling_interval_seconds": spec.sampling_interval_seconds,
        "selected_stream_policy": spec.selected_stream_policy,
        "model_identity": spec.space.model_identity,
        "model_revision": spec.space.frozen_revision,
        "weights_sha256": spec.space.weights_sha256,
        "processor_digest": spec.space.processor_digest,
        "image_preprocessing_digest": spec.space.image_preprocessing_digest,
        "committed_rows": rows,
        "committed_vector_bytes": vector_bytes,
    }


def _receipt_metadata_valid(
    receipt: Mapping[str, object],
    expected_fields: Mapping[str, object],
    current_artifacts: Mapping[str, object],
) -> bool:
    revision = receipt.get("artifact_revision")
    return (
        all(receipt.get(key) == value for key, value in expected_fields.items())
        and isinstance(revision, int)
        and not isinstance(revision, bool)
        and revision >= 1
        and bool(receipt.get("runtime_identity"))
        and bool(receipt.get("execution_authorization_ref"))
        and receipt.get("artifacts") == current_artifacts
    )


def _receipt_digests_valid(
    receipt: Mapping[str, object], current_source_shas: tuple[str, ...]
) -> bool:
    producer_sha = receipt.get("producer_source_sha")
    tree_sha = receipt.get("producer_source_tree_sha256")
    source_shas = receipt.get("source_sha256s")
    valid_producer = _is_lowercase_hex(producer_sha, 40) or _is_lowercase_hex(
        producer_sha, 64
    )
    valid_sources = (
        isinstance(source_shas, list)
        and all(_is_lowercase_hex(value, 64) for value in source_shas)
        and tuple(source_shas) == current_source_shas
    )
    return valid_producer and _is_lowercase_hex(tree_sha, 64) and valid_sources


def _verify_generation_receipt(
    paths: GenerationPaths, receipt_sha256: str,
) -> VerifiedGenerationReceipt:
    receipt = _load_verified_receipt_json(paths, receipt_sha256)
    spec = generation_spec_from_manifest(_load_manifest_nofollow(paths.manifest))
    current_artifacts, rows, vector_bytes = artifact_set(paths, spec)
    current_source_shas = _complete_source_hashes(paths)
    expected_fields = _expected_receipt_fields(spec, rows, vector_bytes)
    if not (
        _receipt_metadata_valid(receipt, expected_fields, current_artifacts)
        and _receipt_digests_valid(receipt, current_source_shas)
    ):
        raise ValueError("PROVENANCE_ARTIFACT_DIGEST_MISMATCH")
    return VerifiedGenerationReceipt(receipt_sha256, paths.root.name, receipt)


def write_generation_review_attestation(
    paths: GenerationPaths, receipt_sha256: str, *, reviewer_identity: str, finding: str,
) -> str:
    """Persist a separate review record after verifying the provisional receipt bytes.

    Reviewer identity and finding are supplied evidence; this API does not
    authenticate the reviewer. The Owner-approved digest remains the trust input.
    """
    identity = reviewer_identity.strip()
    review_finding = finding.strip()
    if not identity or not review_finding:
        raise ValueError("ATTESTATION_REVIEW_EVIDENCE_INVALID")
    root_lock_path = _validate_review_write_links(paths)
    with WriterLock.existing_shared(root_lock_path):
        with WriterLock.existing_shared(paths.lock):
            verified = _verify_generation_receipt(paths, receipt_sha256)
            attestation = GenerationReviewAttestation(
                1, verified.generation_id,
                int(verified.receipt["artifact_revision"]), receipt_sha256,
                verified.receipt["artifacts"], identity, review_finding,
            )
            raw, digest = _canonical_digest(asdict(attestation))
            destination = paths.root / "provenance" / "attestations" / f"{digest}.json"
            _write_immutable_exclusive(
                destination, raw, exists_error="PROVENANCE_ATTESTATION_ALREADY_EXISTS"
            )
    return digest


_REQUIRED_ATTESTATION_FIELDS = frozenset({
    "attestation_contract_version", "generation_id", "artifact_revision",
    "receipt_sha256", "artifacts", "reviewer_identity", "finding",
})


def _assert_attestation_shape(att: object) -> dict[str, object]:
    if not isinstance(att, dict):
        raise ValueError("ATTESTATION_SHAPE_INVALID")
    if not _REQUIRED_ATTESTATION_FIELDS <= set(att):
        raise ValueError("ATTESTATION_SHAPE_INVALID")
    return att


def _load_verified_attestation_json(
    paths: GenerationPaths, expected_attestation_sha256: str
) -> dict[str, object]:
    if not _is_lowercase_hex(expected_attestation_sha256, 64):
        raise ValueError("ATTESTATION_DIGEST_INVALID")
    att_path = paths.root / "provenance" / "attestations" / f"{expected_attestation_sha256}.json"
    att_raw, att = _read_provenance_record(
        paths, att_path, "ATTESTATION", "ATTESTATION_NOT_FOUND_OR_INVALID"
    )
    _assert_canonical_record_digest(
        att_raw, att, expected_attestation_sha256, "ATTESTATION_DIGEST_MISMATCH"
    )
    return _assert_attestation_shape(att)


def _require_nonempty_str(value: object, error_code: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(error_code)
    return value


def _validate_attestation_evidence(att: Mapping[str, object], generation_id: str) -> None:
    if att["attestation_contract_version"] != 1:
        raise ValueError("ATTESTATION_REVIEW_EVIDENCE_INVALID")
    _require_nonempty_str(att["reviewer_identity"], "ATTESTATION_REVIEW_EVIDENCE_INVALID")
    finding = _require_nonempty_str(att["finding"], "ATTESTATION_REVIEW_EVIDENCE_INVALID")
    if not _is_approved_finding(finding):
        raise ValueError("ATTESTATION_FINDING_NOT_APPROVED")
    if att["generation_id"] != generation_id:
        raise ValueError("ATTESTATION_GENERATION_MISMATCH")


def verify_generation_attestation(
    paths: GenerationPaths, expected_attestation_sha256: str,
) -> VerifiedGenerationAttestation:
    att = _load_verified_attestation_json(paths, expected_attestation_sha256)
    _validate_attestation_evidence(att, paths.root.name)
    receipt_sha = str(att["receipt_sha256"])
    receipt = _verify_generation_receipt(paths, receipt_sha).receipt
    if (att.get("artifact_revision") != receipt.get("artifact_revision")
            or receipt.get("artifacts") != att.get("artifacts")):
        raise ValueError("PROVENANCE_ARTIFACT_DIGEST_MISMATCH")
    return VerifiedGenerationAttestation(
        expected_attestation_sha256, paths.root.name, receipt_sha, receipt,
        att["reviewer_identity"],
    )
