"""EmbeddingGemma 2 multimodal research package (M1/M2 offline synthetic & contract foundation)."""
from __future__ import annotations

RESEARCH_PACKAGE_VERSION = "0.1.0-m1"
OFFLINE_SYNTHETIC_AND_CONTRACT_FOUNDATION = "OFFLINE_SYNTHETIC_AND_CONTRACT_FOUNDATION"
RESEARCH_PACKAGE_STATUS = OFFLINE_SYNTHETIC_AND_CONTRACT_FOUNDATION

from eg2_research.contracts import (
    ConceptSpec,
    DatasetBundle,
    DatasetValidationReport,
    EVIDENCE_CLASSES,
    EVIDENCE_STATUSES,
    JudgmentRecord,
    QuerySpec,
    RELEVANCE_STATES,
    RightsRecord,
    SPLIT_NAMES,
    SampleRecord,
    SplitLeakageError,
    TripletRecord,
    validate_dataset_bundle,
    validate_group_disjoint_splits,
)
from eg2_research.mediapipe_boundary import CropTransform, PoseObservation
from eg2_research.provenance import (
    DEFAULT_EG2_PROFILES,
    EG2Profile,
    ExperimentManifest,
    SpaceBinding,
    SpaceIsolationError,
    TemporalCoordinate,
    assert_query_candidate_compatible,
    assert_space_isolated,
    build_eg2_space,
    factorial_cells,
    hash_ordered_frames,
    repeatability_summary,
    select_parent_moments,
    select_pts_grid,
    validate_pts_manifest,
)

__all__ = [
    "RESEARCH_PACKAGE_VERSION",
    "OFFLINE_SYNTHETIC_AND_CONTRACT_FOUNDATION",
    "RESEARCH_PACKAGE_STATUS",
    # provenance
    "TemporalCoordinate",
    "EG2Profile",
    "DEFAULT_EG2_PROFILES",
    "SpaceBinding",
    "SpaceIsolationError",
    "build_eg2_space",
    "assert_space_isolated",
    "assert_query_candidate_compatible",
    "ExperimentManifest",
    "validate_pts_manifest",
    "hash_ordered_frames",
    "repeatability_summary",
    "select_pts_grid",
    "select_parent_moments",
    "factorial_cells",
    # contracts
    "SPLIT_NAMES",
    "RELEVANCE_STATES",
    "EVIDENCE_CLASSES",
    "EVIDENCE_STATUSES",
    "SplitLeakageError",
    "RightsRecord",
    "SampleRecord",
    "ConceptSpec",
    "QuerySpec",
    "JudgmentRecord",
    "TripletRecord",
    "validate_group_disjoint_splits",
    "DatasetBundle",
    "DatasetValidationReport",
    "validate_dataset_bundle",
    # mediapipe_boundary
    "CropTransform",
    "PoseObservation",
]
