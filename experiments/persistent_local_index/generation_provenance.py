"""Versioned, content-addressed operational provenance for generation v2."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import stat
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Mapping

from persistent_local_index.model_space import (
    GenerationSpec, canonical_json, generation_spec_from_manifest, load_manifest,
    validate_manifest_compatibility,
)
from persistent_local_index.storage import (
    GenerationPaths, WriterLock, read_committed_counts, read_generation_state,
    require_committed_geometry,
)
from persistent_local_index.siglip2_native import authentic_session_matches_space

VERIFICATION_MODES = ("full", "sealed_header")
_WRITE_MODE_BITS = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
_ARTIFACT_NAMES = ("manifest", "database", "vectors")


def _validate_verification_mode(verification_mode: str) -> str:
    if verification_mode not in VERIFICATION_MODES:
        raise ValueError(f"PROVENANCE_VERIFICATION_MODE_INVALID:{verification_mode!r}")
    return verification_mode


def _is_hex_sha256(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(c in "0123456789abcdef" for c in value)
    )


def _sealed_artifact_paths(paths: GenerationPaths) -> tuple[Path, Path, Path]:
    return (paths.manifest, paths.database, paths.vectors)


def seal_generation_artifacts(paths: GenerationPaths) -> None:
    """Clear write permission bits on sealed generation artifacts."""
    for artifact_path in _sealed_artifact_paths(paths):
        if not artifact_path.is_file():
            raise ValueError(f"PROVENANCE_ARTIFACT_MISSING:{artifact_path.name}")
        current_mode = stat.S_IMODE(artifact_path.stat().st_mode)
        readonly_mode = current_mode & ~_WRITE_MODE_BITS
        if readonly_mode != current_mode:
            os.chmod(artifact_path, readonly_mode)


def unseal_generation_artifacts_for_write(paths: GenerationPaths) -> None:
    """Restore owner write permission on sealed artifacts under an exclusive commit lock."""
    for artifact_path in _sealed_artifact_paths(paths):
        if not artifact_path.is_file():
            continue
        current_mode = stat.S_IMODE(artifact_path.stat().st_mode)
        writable_mode = current_mode | stat.S_IWUSR
        if writable_mode != current_mode:
            os.chmod(artifact_path, writable_mode)


def is_generation_sealed_readonly(paths: GenerationPaths) -> bool:
    """Return True iff sealed generation files exist, are read-only, and have no WAL/SHM."""
    if Path(str(paths.database) + "-wal").exists() or Path(str(paths.database) + "-shm").exists():
        return False
    for artifact_path in _sealed_artifact_paths(paths):
        try:
            info = artifact_path.stat()
        except OSError:
            return False
        if not stat.S_ISREG(info.st_mode) or (stat.S_IMODE(info.st_mode) & _WRITE_MODE_BITS) != 0:
            return False
    return True


def _assert_sealed_files_read_only(
    paths: GenerationPaths,
    *,
    receipt_path: Path | None = None,
    attestation_path: Path | None = None,
) -> None:
    targets: list[Path] = list(_sealed_artifact_paths(paths))
    if receipt_path is not None:
        targets.append(receipt_path)
    if attestation_path is not None:
        targets.append(attestation_path)
    for target in targets:
        if not target.is_file():
            raise ValueError(f"PROVENANCE_ARTIFACT_MISSING:{target.name}")
        if (stat.S_IMODE(target.stat().st_mode) & _WRITE_MODE_BITS) != 0:
            raise ValueError(f"PROVENANCE_ARTIFACT_WRITABLE:{target.name}")


def _validate_artifact_map(artifacts: object) -> dict[str, dict[str, object]]:
    if not isinstance(artifacts, Mapping) or set(artifacts.keys()) != set(_ARTIFACT_NAMES):
        raise ValueError("PROVENANCE_ARTIFACT_DIGEST_MISMATCH")
    validated: dict[str, dict[str, object]] = {}
    for name in _ARTIFACT_NAMES:
        entry = artifacts.get(name)
        if not isinstance(entry, Mapping):
            raise ValueError("PROVENANCE_ARTIFACT_DIGEST_MISMATCH")
        digest = entry.get("sha256")
        size = entry.get("size_bytes")
        if not _is_hex_sha256(digest) or type(size) is not int or size < 0:
            raise ValueError("PROVENANCE_ARTIFACT_DIGEST_MISMATCH")
        validated[name] = {"sha256": digest, "size_bytes": size}
    return validated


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


def _validate_committed_header(
    paths: GenerationPaths, spec: GenerationSpec
) -> tuple[int, int, tuple[str, ...]]:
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
        source_shas = tuple(
            row[0]
            for row in conn.execute(
                "SELECT DISTINCT source_sha256 FROM source_objects WHERE state='COMPLETE' ORDER BY source_sha256"
            )
        )
    finally:
        conn.close()
    vector_size = paths.vectors.stat().st_size if paths.vectors.exists() else 0
    if vector_size != vector_bytes:
        raise ValueError(f"PROVENANCE_VECTOR_PREFIX_MISMATCH:{vector_size}!={vector_bytes}")
    return rows, vector_bytes, source_shas


def artifact_set(paths: GenerationPaths, spec: GenerationSpec) -> tuple[dict[str, object], int, int]:
    rows, vector_bytes, _ = _validate_committed_header(paths, spec)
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


def finalize_generation_receipt(
    paths: GenerationPaths, spec: GenerationSpec, session: object, *, revision: int,
    base_receipt_sha256: str | None = None, base_attestation_sha256: str | None = None,
    execution_authorization_ref: str,
    precomputed_artifact_set: tuple[Mapping[str, Mapping[str, object]], int, int] | None = None,
) -> GenerationArtifactReceipt:
    if spec.schema_version != 2 or spec.provenance_contract_version != 1:
        raise ValueError("PROVENANCE_REQUIRES_SCHEMA_V2_CONTRACT_V1")
    if not authentic_session_matches_space(session, spec.space):
        raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
    if revision < 1:
        raise ValueError("PROVENANCE_REVISION_INVALID")
    if not execution_authorization_ref.strip():
        raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")
    if precomputed_artifact_set is None:
        artifacts, rows, vector_bytes = artifact_set(paths, spec)
    else:
        raw_artifacts, rows, vector_bytes = precomputed_artifact_set
        artifacts = _validate_artifact_map(raw_artifacts)
        require_committed_geometry(rows, vector_bytes, spec.space.embedding_dim * 4)
    profile = session.profile
    source_sha256s = _complete_source_hashes(paths)
    try:
        producer_source_sha = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parents[2],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError("PRODUCER_SOURCE_REVISION_UNAVAILABLE") from exc
    source_files = (
        "cli.py", "generation_provenance.py", "indexer.py", "model_space.py",
        "search.py", "siglip2_native.py", "storage.py",
    )
    source_hasher = hashlib.sha256()
    for name in source_files:
        source_hasher.update(name.encode("utf-8") + b"\0")
        source_hasher.update((Path(__file__).parent / name).read_bytes())
    producer_source_tree_sha256 = source_hasher.hexdigest()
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
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
    except FileExistsError as exc:
        raise ValueError("PROVENANCE_RECEIPT_ALREADY_EXISTS") from exc
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    seal_generation_artifacts(paths)
    return receipt


def _verify_generation_receipt(
    paths: GenerationPaths, receipt_sha256: str, *, verification_mode: str = "full",
) -> VerifiedGenerationReceipt:
    mode = _validate_verification_mode(verification_mode)
    if not _is_hex_sha256(receipt_sha256):
        raise ValueError("RECEIPT_DIGEST_INVALID")
    receipt_path = paths.root / "provenance" / "receipts" / f"{receipt_sha256}.json"
    try:
        raw = receipt_path.read_bytes()
        receipt = json.loads(raw)
    except (OSError, ValueError) as exc:
        raise ValueError("RECEIPT_NOT_FOUND_OR_INVALID") from exc
    canonical_receipt = canonical_json(receipt).encode("utf-8")
    if raw != canonical_receipt or hashlib.sha256(canonical_receipt).hexdigest() != receipt_sha256:
        raise ValueError("RECEIPT_DIGEST_MISMATCH")
    if not isinstance(receipt, dict) or receipt.get("generation_id") != paths.root.name:
        raise ValueError("RECEIPT_GENERATION_MISMATCH")
    spec = generation_spec_from_manifest(load_manifest(paths.manifest))
    _assert_sealed_files_read_only(paths, receipt_path=receipt_path)
    if mode == "full":
        current_artifacts, rows, vector_bytes = artifact_set(paths, spec)
        current_source_shas = _complete_source_hashes(paths)
        artifacts_match = receipt.get("artifacts") == current_artifacts
    else:
        rows, vector_bytes, current_source_shas = _validate_committed_header(paths, spec)
        receipt_artifacts = _validate_artifact_map(receipt.get("artifacts"))
        actual_sizes = {
            "manifest": paths.manifest.stat().st_size,
            "database": paths.database.stat().st_size,
            "vectors": paths.vectors.stat().st_size,
        }
        artifacts_match = all(
            receipt_artifacts[name]["size_bytes"] == actual_sizes[name]
            for name in _ARTIFACT_NAMES
        )
    producer_sha = receipt.get("producer_source_sha")
    source_shas = receipt.get("source_sha256s")
    expected_receipt_fields = {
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
    if (any(receipt.get(key) != value for key, value in expected_receipt_fields.items())
            or not isinstance(receipt.get("artifact_revision"), int)
            or receipt["artifact_revision"] < 1
            or not receipt.get("runtime_identity")
            or not receipt.get("execution_authorization_ref")
            or not isinstance(producer_sha, str) or len(producer_sha) not in (40, 64)
            or any(c not in "0123456789abcdef" for c in producer_sha)
            or not isinstance(receipt.get("producer_source_tree_sha256"), str)
            or len(receipt["producer_source_tree_sha256"]) != 64
            or not isinstance(source_shas, list)
            or any(not _is_hex_sha256(value) for value in source_shas)
            or tuple(source_shas) != current_source_shas
            or not artifacts_match):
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
    root_lock_path = paths.root.parent / ".creation.lock"
    with WriterLock.existing_shared(root_lock_path):
        with WriterLock.existing_shared(paths.lock):
            verified = _verify_generation_receipt(
                paths, receipt_sha256, verification_mode="full"
            )
            attestation = GenerationReviewAttestation(
                1, verified.generation_id,
                int(verified.receipt["artifact_revision"]), receipt_sha256,
                verified.receipt["artifacts"], identity, review_finding,
            )
            raw, digest = _canonical_digest(asdict(attestation))
            destination = paths.root / "provenance" / "attestations" / f"{digest}.json"
            destination.parent.mkdir(parents=True, exist_ok=True)
            try:
                fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
            except FileExistsError as exc:
                raise ValueError("PROVENANCE_ATTESTATION_ALREADY_EXISTS") from exc
            with os.fdopen(fd, "wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
    return digest


def verify_generation_attestation(
    paths: GenerationPaths, expected_attestation_sha256: str, *, verification_mode: str = "full",
) -> VerifiedGenerationAttestation:
    mode = _validate_verification_mode(verification_mode)
    if not _is_hex_sha256(expected_attestation_sha256):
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
    _assert_sealed_files_read_only(paths, attestation_path=att_path)
    receipt_sha = str(att["receipt_sha256"])
    verified_receipt = _verify_generation_receipt(paths, receipt_sha, verification_mode=mode)
    receipt = verified_receipt.receipt
    if (att.get("artifact_revision") != receipt.get("artifact_revision")
            or receipt.get("artifacts") != att.get("artifacts")):
        raise ValueError("PROVENANCE_ARTIFACT_DIGEST_MISMATCH")
    return VerifiedGenerationAttestation(expected_attestation_sha256, paths.root.name, receipt_sha, receipt)
