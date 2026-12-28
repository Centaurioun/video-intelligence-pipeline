"""Versioned, content-addressed operational provenance for generation v2."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import stat
import subprocess
import tempfile
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path

from persistent_local_index.model_space import (
    GenerationSpec,
    canonical_json,
    generation_spec_from_manifest,
    load_manifest,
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

PRODUCER_SOURCE_FILES: tuple[str, ...] = (
    "__init__.py",
    "cli.py",
    "embedding.py",
    "generation_provenance.py",
    "indexer.py",
    "local_model.py",
    "media.py",
    "model_profile.py",
    "model_space.py",
    "search.py",
    "siglip2_native.py",
    "storage.py",
)
_PRODUCER_SOURCE_DIR = Path(__file__).parent
_HEX_LOWERCASE_CHARS = frozenset("0123456789abcdef")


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
    if not path.is_file():
        raise ValueError(f"PROVENANCE_ARTIFACT_MISSING:{path.name}")
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            size += len(block)
            digest.update(block)
    return {"sha256": digest.hexdigest(), "size_bytes": size}


def artifact_set(paths: GenerationPaths, spec: GenerationSpec) -> tuple[dict[str, object], int, int]:
    validate_manifest_compatibility(load_manifest(paths.manifest), spec)
    if Path(str(paths.database) + "-wal").exists() or Path(str(paths.database) + "-shm").exists():
        raise ValueError("PROVENANCE_SQLITE_WAL_AMBIGUOUS")
    conn = sqlite3.connect(f"file:{paths.database}?mode=ro&immutable=1", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        rows, vector_bytes = read_committed_counts(conn)
        state = read_generation_state(conn)
        require_committed_geometry(rows, vector_bytes, spec.space.embedding_dim * 4)
        expected_state = {
            "generation_id": spec.generation_id,
            "schema_version": spec.schema_version,
            "space_id": spec.space_id,
            "sampling_policy_id": spec.sampling_policy_id,
            "sampling_policy_version": spec.sampling_policy_version,
            "sampling_interval_seconds": spec.sampling_interval_seconds,
            "provenance_contract_version": spec.provenance_contract_version,
        }
        if any(state.get(key) != value for key, value in expected_state.items()):
            raise ValueError("PROVENANCE_DATABASE_IDENTITY_MISMATCH")
    finally:
        conn.close()
    vector_size = paths.vectors.stat().st_size if paths.vectors.exists() else 0
    if vector_size != vector_bytes:
        raise ValueError(f"PROVENANCE_VECTOR_PREFIX_MISMATCH:{vector_size}!={vector_bytes}")
    return ({"manifest": _artifact(paths.manifest), "database": _artifact(paths.database),
             "vectors": _artifact(paths.vectors)}, rows, vector_bytes)


def _complete_source_hashes(paths: GenerationPaths) -> tuple[str, ...]:
    conn = sqlite3.connect(f"file:{paths.database}?mode=ro&immutable=1", uri=True)
    try:
        return tuple(row[0] for row in conn.execute(
            "SELECT DISTINCT source_sha256 FROM source_objects WHERE state='COMPLETE' ORDER BY source_sha256"
        ))
    finally:
        conn.close()


def _is_lowercase_hex(value: object, expected_lengths: tuple[int, ...] = (64,)) -> bool:
    return (
        isinstance(value, str)
        and len(value) in expected_lengths
        and all(ch in _HEX_LOWERCASE_CHARS for ch in value)
    )


def _open_producer_source_fd(path: Path) -> int:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise ValueError(f"PRODUCER_SOURCE_FILE_INVALID:{path.name}") from exc
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise ValueError(f"PRODUCER_SOURCE_FILE_INVALID:{path.name}")
    return fd


def _read_regular_producer_file(path: Path) -> bytes:
    with os.fdopen(_open_producer_source_fd(path), "rb") as stream:
        return stream.read()


def _compute_producer_source_tree_sha256(source_dir: Path | None = None) -> str:
    base_dir = _PRODUCER_SOURCE_DIR if source_dir is None else source_dir
    source_hasher = hashlib.sha256()
    for name in PRODUCER_SOURCE_FILES:
        source_hasher.update(name.encode("utf-8") + b"\0")
        source_hasher.update(_read_regular_producer_file(base_dir / name))
    return source_hasher.hexdigest()


def _validate_finalize_inputs(
    spec: GenerationSpec, session: object, revision: int, execution_authorization_ref: str,
) -> None:
    checks = (
        (spec.schema_version != 2 or spec.provenance_contract_version != 1, "PROVENANCE_REQUIRES_SCHEMA_V2_CONTRACT_V1"),
        (not authentic_session_matches_space(session, spec.space), "AUTHENTIC_SESSION_NOT_LOADER_ISSUED"),
        (revision < 1, "PROVENANCE_REVISION_INVALID"),
        (not execution_authorization_ref.strip(), "EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED"),
    )
    for failed, error_code in checks:
        if failed:
            raise ValueError(error_code)


def _read_git_head_sha(repo_root: Path) -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=repo_root,
            check=True, capture_output=True, text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError("PRODUCER_SOURCE_REVISION_UNAVAILABLE") from exc


def finalize_generation_receipt(
    paths: GenerationPaths, spec: GenerationSpec, session: object, *, revision: int,
    base_receipt_sha256: str | None = None, base_attestation_sha256: str | None = None,
    execution_authorization_ref: str,
) -> GenerationArtifactReceipt:
    _validate_finalize_inputs(spec, session, revision, execution_authorization_ref)
    artifacts, rows, vector_bytes = artifact_set(paths, spec)
    profile = session.profile
    source_sha256s = _complete_source_hashes(paths)
    producer_source_sha = _read_git_head_sha(Path(__file__).resolve().parents[2])
    producer_source_tree_sha256 = _compute_producer_source_tree_sha256(_PRODUCER_SOURCE_DIR)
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


def _read_canonical_receipt(paths: GenerationPaths, receipt_sha256: str) -> object:
    receipt_path = paths.root / "provenance" / "receipts" / f"{receipt_sha256}.json"
    try:
        raw = receipt_path.read_bytes()
        receipt = json.loads(raw)
    except (OSError, ValueError) as exc:
        raise ValueError("RECEIPT_NOT_FOUND_OR_INVALID") from exc
    canonical_receipt = canonical_json(receipt).encode("utf-8")
    if raw != canonical_receipt or hashlib.sha256(canonical_receipt).hexdigest() != receipt_sha256:
        raise ValueError("RECEIPT_DIGEST_MISMATCH")
    return receipt


def _expected_receipt_fields(
    spec: GenerationSpec, rows: int, vector_bytes: int,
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


def _has_valid_receipt_metadata(
    receipt: Mapping[str, object], current_source_shas: tuple[str, ...],
) -> bool:
    revision = receipt.get("artifact_revision")
    source_shas = receipt.get("source_sha256s")
    return (
        isinstance(revision, int)
        and not isinstance(revision, bool)
        and revision >= 1
        and bool(receipt.get("runtime_identity"))
        and bool(receipt.get("execution_authorization_ref"))
        and _is_lowercase_hex(receipt.get("producer_source_sha"), (40, 64))
        and _is_lowercase_hex(receipt.get("producer_source_tree_sha256"))
        and isinstance(source_shas, list)
        and all(_is_lowercase_hex(value) for value in source_shas)
        and tuple(source_shas) == current_source_shas
    )


def _validate_receipt_contents(paths: GenerationPaths, receipt: Mapping[str, object]) -> None:
    spec = generation_spec_from_manifest(load_manifest(paths.manifest))
    current_artifacts, rows, vector_bytes = artifact_set(paths, spec)
    current_source_shas = _complete_source_hashes(paths)
    expected_fields = _expected_receipt_fields(spec, rows, vector_bytes)
    if (
        any(receipt.get(key) != value for key, value in expected_fields.items())
        or not _has_valid_receipt_metadata(receipt, current_source_shas)
        or receipt.get("artifacts") != current_artifacts
    ):
        raise ValueError("PROVENANCE_ARTIFACT_DIGEST_MISMATCH")


def _verify_generation_receipt(
    paths: GenerationPaths, receipt_sha256: str,
) -> VerifiedGenerationReceipt:
    if not _is_lowercase_hex(receipt_sha256):
        raise ValueError("RECEIPT_DIGEST_INVALID")
    receipt = _read_canonical_receipt(paths, receipt_sha256)
    if not isinstance(receipt, dict) or receipt.get("generation_id") != paths.root.name:
        raise ValueError("RECEIPT_GENERATION_MISMATCH")
    _validate_receipt_contents(paths, receipt)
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
    root_lock_path = paths.root.parent / ".creation.lock"
    with WriterLock.existing_shared(root_lock_path), WriterLock.existing_shared(paths.lock):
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


def verify_generation_attestation(
    paths: GenerationPaths, expected_attestation_sha256: str,
) -> VerifiedGenerationAttestation:
    if len(expected_attestation_sha256) != 64 or any(c not in "0123456789abcdef" for c in expected_attestation_sha256):
        raise ValueError("ATTESTATION_DIGEST_INVALID")
    att_path = paths.root / "provenance" / "attestations" / f"{expected_attestation_sha256}.json"
    try:
        att_raw = att_path.read_bytes()
        att = json.loads(att_raw)
    except (OSError, ValueError) as exc:
        raise ValueError("ATTESTATION_NOT_FOUND_OR_INVALID") from exc
    canonical_att = canonical_json(att).encode("utf-8")
    if att_raw != canonical_att or hashlib.sha256(canonical_att).hexdigest() != expected_attestation_sha256:
        raise ValueError("ATTESTATION_DIGEST_MISMATCH")
    required_fields = {
        "attestation_contract_version", "generation_id", "artifact_revision",
        "receipt_sha256", "artifacts", "reviewer_identity", "finding",
    }
    if not isinstance(att, dict) or not required_fields <= set(att):
        raise ValueError("ATTESTATION_SHAPE_INVALID")
    if (att["attestation_contract_version"] != 1
            or not isinstance(att["reviewer_identity"], str)
            or not att["reviewer_identity"].strip()
            or not isinstance(att["finding"], str)
            or not att["finding"].strip()):
        raise ValueError("ATTESTATION_REVIEW_EVIDENCE_INVALID")
    if att["generation_id"] != paths.root.name:
        raise ValueError("ATTESTATION_GENERATION_MISMATCH")
    receipt_sha = str(att["receipt_sha256"])
    verified_receipt = _verify_generation_receipt(paths, receipt_sha)
    receipt = verified_receipt.receipt
    if (att.get("artifact_revision") != receipt.get("artifact_revision")
            or receipt.get("artifacts") != att.get("artifacts")):
        raise ValueError("PROVENANCE_ARTIFACT_DIGEST_MISMATCH")
    return VerifiedGenerationAttestation(expected_attestation_sha256, paths.root.name, receipt_sha, receipt)
