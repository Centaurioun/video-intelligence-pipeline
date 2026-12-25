"""Public facade for schema v3 content-addressed vector segments and Merkle provenance."""
from __future__ import annotations

from persistent_local_index.segment_io import (  # noqa: F401
    _assert_sealed_segment_stat,
    _hash_segment_file,
    _validate_stage_vectors,
    publish_staged_segments,
    stage_vector_segments,
    verify_segment_files,
)
from persistent_local_index.segment_manifest import (  # noqa: F401
    build_segment_manifest,
    load_segment_manifest,
    parse_segment_manifest,
    write_segment_manifest,
)
from persistent_local_index.segment_reader import SegmentedVectorMatrix  # noqa: F401
from persistent_local_index.segment_types import (  # noqa: F401
    DEFAULT_MAX_SEGMENT_BYTES,
    SEGMENT_PROVENANCE_CONTRACT_VERSION,
    SEGMENT_SCHEMA_VERSION,
    SegmentEntry,
    SegmentManifest,
    StagedSegment,
    compute_segments_merkle_root,
    is_valid_sha256 as _is_valid_sha256,
    segment_leaf_digest,
)
