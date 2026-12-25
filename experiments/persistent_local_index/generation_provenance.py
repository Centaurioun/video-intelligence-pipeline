"""Versioned, content-addressed operational provenance for generation v2."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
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


def artifact_set(
    paths: GenerationPaths,
    spec: GenerationSpec,
    *,
    verify_segment_bytes: bool = True,
) -> tuple[dict[str, object], int, int]:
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
    if spec.schema_version == 3 and spec.provenance_contract_version == 2:
        from persistent_local_index.segments import load_segment_manifest, verify_segment_files

        seg_manifest = load_segment_manifest(paths.segment_manifest, spec)
        if seg_manifest.committed_rows != rows or seg_manifest.committed_vector_bytes != vector_bytes:
            raise ValueError(
                f"PROVENANCE_SEGMENT_COMMITTED_COUNTS_MISMATCH:"
                f"manifest=({seg_manifest.committed_rows},{seg_manifest.committed_vector_bytes}):"
                f"sqlite=({rows},{vector_bytes})"
            )
        merkle_root = verify_segment_files(
            paths.segments, seg_manifest, verify_bytes=verify_segment_bytes
        )
        return (
            {
                "manifest": _artifact(paths.manifest),
                "database": _artifact(paths.database),
                "segment_manifest": _artifact(paths.segment_manifest),
                "vectors_merkle": {
                    "merkle_root": merkle_root,
                    "segment_count": len(seg_manifest.segments),
                    "committed_rows": rows,
                    "committed_vector_bytes": vector_bytes,
                },
            },
            rows,
            vector_bytes,
        )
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


def finalize_generation_receipt(
    paths: GenerationPaths, spec: GenerationSpec, session: object, *, revision: int,
    base_receipt_sha256: str | None = None, base_attestation_sha256: str | None = None,
    execution_authorization_ref: str,
) -> GenerationArtifactReceipt:
    is_v2 = spec.schema_version == 2 and spec.provenance_contract_version == 1
    is_v3 = spec.schema_version == 3 and spec.provenance_contract_version == 2
    if not (is_v2 or is_v3):
        raise ValueError("PROVENANCE_REQUIRES_SCHEMA_V2_CONTRACT_V1")
    if not authentic_session_matches_space(session, spec.space):
        raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
    if revision < 1:
        raise ValueError("PROVENANCE_REVISION_INVALID")
    if not execution_authorization_ref.strip():
        raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")
    # For schema v3, newly staged segments were hashed once during streaming write and
    # prior sealed segments are verified by presence/size/read-only immutability (O(delta)).
    artifacts, rows, vector_bytes = artifact_set(
        paths, spec, verify_segment_bytes=not is_v3
    )
    profile = session.profile
    source_sha256s = _complete_source_hashes(paths)
    try:
        producer_source_sha = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parents[2],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError("PRODUCER_SOURCE_REVISION_UNAVAILABLE") from exc
    source_files: tuple[str, ...] = (
        "cli.py", "generation_provenance.py", "indexer.py", "model_space.py",
        "search.py", "siglip2_native.py", "storage.py",
    )
    if is_v3:
        source_files = (
            "cli.py", "generation_provenance.py", "indexer.py", "model_space.py",
            "search.py", "segments.py", "siglip2_native.py", "storage.py",
        )
    source_hasher = hashlib.sha256()
    for name in source_files:
        source_hasher.update(name.encode("utf-8") + b"\0")
        source_hasher.update((Path(__file__).parent / name).read_bytes())
    producer_source_tree_sha256 = source_hasher.hexdigest()
    receipt = GenerationArtifactReceipt(
        spec.schema_version, int(spec.provenance_contract_version), revision,
        base_receipt_sha256, base_attestation_sha256,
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
    return receipt


def _verify_generation_receipt(
    paths: GenerationPaths,
    receipt_sha256: str,
    *,
    verify_segment_bytes: bool = True,
) -> VerifiedGenerationReceipt:
    if len(receipt_sha256) != 64 or any(c not in "0123456789abcdef" for c in receipt_sha256):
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
    current_artifacts, rows, vector_bytes = artifact_set(
        paths, spec, verify_segment_bytes=verify_segment_bytes
    )
    current_source_shas = _complete_source_hashes(paths)
    producer_sha = receipt.get("producer_source_sha")
    source_shas = receipt.get("source_sha256s")
    expected_contract = 2 if spec.schema_version == 3 else 1
    expected_receipt_fields = {
        "schema_version": spec.schema_version,
        "provenance_contract_version": expected_contract,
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
            or any(not isinstance(value, str) or len(value) != 64
                   or any(c not in "0123456789abcdef" for c in value) for value in source_shas)
            or tuple(source_shas) != current_source_shas
            or receipt.get("artifacts") != current_artifacts):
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
            verified = _verify_generation_receipt(paths, receipt_sha256, verify_segment_bytes=True)
            att_contract = 2 if int(verified.receipt["schema_version"]) == 3 else 1
            attestation = GenerationReviewAttestation(
                att_contract, verified.generation_id,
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
    paths: GenerationPaths,
    expected_attestation_sha256: str,
    *,
    verify_segment_bytes: bool = True,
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
    if (att["attestation_contract_version"] not in (1, 2)
            or not isinstance(att["reviewer_identity"], str)
            or not att["reviewer_identity"].strip()
            or not isinstance(att["finding"], str)
            or not att["finding"].strip()):
        raise ValueError("ATTESTATION_REVIEW_EVIDENCE_INVALID")
    if att["generation_id"] != paths.root.name:
        raise ValueError("ATTESTATION_GENERATION_MISMATCH")
    receipt_sha = str(att["receipt_sha256"])
    verified_receipt = _verify_generation_receipt(
        paths, receipt_sha, verify_segment_bytes=verify_segment_bytes
    )
    receipt = verified_receipt.receipt
    expected_att_contract = 2 if int(receipt.get("schema_version", 2)) == 3 else 1
    if att["attestation_contract_version"] != expected_att_contract:
        raise ValueError("ATTESTATION_CONTRACT_VERSION_MISMATCH")
    if (att.get("artifact_revision") != receipt.get("artifact_revision")
            or receipt.get("artifacts") != att.get("artifacts")):
        raise ValueError("PROVENANCE_ARTIFACT_DIGEST_MISMATCH")
    return VerifiedGenerationAttestation(expected_attestation_sha256, paths.root.name, receipt_sha, receipt)


def audit_generation_segments(
    paths: GenerationPaths,
    expected_attestation_sha256: str,
) -> VerifiedGenerationAttestation:
    """Perform a full cryptographic audit of all sealed segment bytes against the attested Merkle root."""
    return verify_generation_attestation(
        paths, expected_attestation_sha256, verify_segment_bytes=True
    )
