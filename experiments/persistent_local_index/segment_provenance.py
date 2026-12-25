"""Schema v3 / contract v2 Merkle provenance helpers."""
from __future__ import annotations

from typing import Callable, Mapping

from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.segment_io import verify_segment_files
from persistent_local_index.segment_manifest import load_segment_manifest

_V2_SOURCE_FILES: tuple[str, ...] = (
    "cli.py", "generation_provenance.py", "indexer.py", "model_space.py",
    "search.py", "siglip2_native.py", "storage.py",
)

_V3_SOURCE_FILES: tuple[str, ...] = (
    "cli.py", "generation_provenance.py", "indexer.py", "model_space.py",
    "search.py", "segment_commit.py", "segment_indexer.py", "segment_io.py",
    "segment_layout.py", "segment_manifest.py", "segment_provenance.py",
    "segment_reader.py", "segment_search.py", "segment_staging.py",
    "segment_storage.py", "segment_types.py", "segment_verify.py",
    "segments.py", "siglip2_native.py", "storage.py",
)


def is_v3_provenance(spec: GenerationSpec) -> bool:
    return spec.schema_version == 3 and spec.provenance_contract_version == 2


def require_provenance_schema(spec: GenerationSpec) -> bool:
    """Validate that spec uses a supported provenance contract; return True if v3."""
    if spec.schema_version == 2 and spec.provenance_contract_version == 1:
        return False
    if is_v3_provenance(spec):
        return True
    raise ValueError("PROVENANCE_REQUIRES_SCHEMA_V2_CONTRACT_V1")


def provenance_source_files(spec: GenerationSpec) -> tuple[str, ...]:
    return _V3_SOURCE_FILES if is_v3_provenance(spec) else _V2_SOURCE_FILES


def expected_provenance_contract(schema_version: int) -> int:
    return 2 if schema_version == 3 else 1


def validate_attestation_contract(
    att: Mapping[str, object],
    receipt: Mapping[str, object],
) -> None:
    expected = expected_provenance_contract(int(receipt.get("schema_version", 2)))
    if att.get("attestation_contract_version") != expected:
        raise ValueError("ATTESTATION_CONTRACT_VERSION_MISMATCH")


def artifact_set_v3(
    paths,
    spec: GenerationSpec,
    counts: tuple[int, int],
    artifact_fn: Callable,
    *,
    verify_segment_bytes: bool,
) -> tuple[dict[str, object], int, int]:
    """Compute schema v3 artifact set binding manifest, DB, segment_manifest, and Merkle root."""
    rows, vector_bytes = counts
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
    artifacts = {
        "manifest": artifact_fn(paths.manifest),
        "database": artifact_fn(paths.database),
        "segment_manifest": artifact_fn(paths.segment_manifest),
        "vectors_merkle": {
            "merkle_root": merkle_root,
            "segment_count": len(seg_manifest.segments),
            "committed_rows": rows,
            "committed_vector_bytes": vector_bytes,
        },
    }
    return artifacts, rows, vector_bytes


def artifact_set_for_spec(
    paths,
    spec: GenerationSpec,
    counts: tuple[int, int],
    artifact_fn: Callable,
    *,
    verify_segment_bytes: bool,
) -> tuple[dict[str, object], int, int]:
    """Dispatch v3 Merkle artifact set vs v2 monolithic vectors artifact set."""
    if spec.schema_version == 3:
        return artifact_set_v3(
            paths, spec, counts, artifact_fn, verify_segment_bytes=verify_segment_bytes
        )
    rows, vector_bytes = counts
    vector_size = paths.vectors.stat().st_size if paths.vectors.exists() else 0
    if vector_size != vector_bytes:
        raise ValueError(f"PROVENANCE_VECTOR_PREFIX_MISMATCH:{vector_size}!={vector_bytes}")
    artifacts = {
        "manifest": artifact_fn(paths.manifest),
        "database": artifact_fn(paths.database),
        "vectors": artifact_fn(paths.vectors),
    }
    return artifacts, rows, vector_bytes


def audit_generation_segments(paths, expected_attestation_sha256: str):
    """Perform a full cryptographic audit of all sealed segment bytes against the attested Merkle root."""
    from persistent_local_index.generation_provenance import verify_generation_attestation

    return verify_generation_attestation(
        paths, expected_attestation_sha256, verify_segment_bytes=True
    )
