"""Shared types, constants, and synthetic fixture helpers for EG2 qualification."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path

import numpy as np

from .eg2_runtime import (
    EG2QualificationSession,
    EG2ResourceSnapshot,
    OrderedVideoWindow,
)


_HEX_DIGITS = frozenset("0123456789abcdef")
_EG2_GIT_TIMEOUT_SECONDS = 15.0
_DIRECT_MODALITY_QUERY = "Sahnenin ortasında piruet yapan balerini bul."
_TOKENIZER_FILENAMES = frozenset({
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "spiece.model",
    "tokenizer.model",
    "added_tokens.json",
})
_EXECUTION_RELEASE_KEYS = frozenset({
    "schema_id",
    "execution_mode",
    "binding_sha256",
    "candidate_commit",
    "candidate_tree",
    "command",
    "expected_binding_values",
})
_VALID_EXECUTION_MODES = frozenset({"preflight-only", "actual-qualification"})
_V2_ALLOWED_CAMPAIGNS = frozenset({
    "vip07-r223-eg2-shared-retrieval-007",
    "vip-op06-b12",
})
_REQUIRED_V2_NEGATIVE_PROBES: dict[str, dict[str, object]] = {
    "invalid_outer_profile_id": {
        "boundary": "profile_constructor",
        "expected_refusal_codes": ["REAL_EG2_PROFILE_INCOMPATIBLE"],
    },
    "valid_alternative_video_profile": {
        "boundary": "video_retrieval_compatibility",
        "expected_refusal_codes": ["VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"],
    },
    "point_runtime_against_video_generation": {
        "boundary": "video_retrieval_compatibility",
        "expected_refusal_codes": ["VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"],
    },
    "correct_profile_against_wrong_generation": {
        "boundary": "video_retrieval_compatibility",
        "expected_refusal_codes": ["VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"],
    },
    "historical_p13_profile_against_v2_generation": {
        "boundary": "video_retrieval_compatibility",
        "expected_refusal_codes": ["VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"],
    },
    "provisional_generation_against_normal_admission": {
        "boundary": "normal_video_admission",
        "expected_refusal_codes": [
            "VIDEO_SEAL_RECEIPT_INVALID",
            "VIDEO_PROVISIONAL_QUALIFICATION_NOT_ADMITTED",
        ],
    },
}


@dataclass(frozen=True)
class EG2ArtifactInventoryItem:
    path: str
    expected_sha256: str | None
    observed_sha256: str
    matched_prior_commitment: bool
    upstream_authenticity_established: bool = False


@dataclass(frozen=True)
class _PersistenceContext:
    session: EG2QualificationSession
    resource_sampler: Callable[[], EG2ResourceSnapshot]
    work_root: Path
    point_runtime: object
    video_runtime: object
    windows: Sequence[OrderedVideoWindow]
    image_bytes: bytes
    image_vectors: np.ndarray
    video_batch: object
    query: str
    allow_nonqualifying_test_double: bool
    point_generation_id: str | None
    video_revision_id: str | None
    point_spec_override: object | None
    video_spec_override: object | None
    expected_video_generation_id: str | None
    expected_video_space_id: str | None
    evidence_accumulator: dict[str, object]
    persistence_ev: dict[str, object]
    retrieval_ev: dict[str, object]


@dataclass(frozen=True)
class _VideoStageState:
    vid_identity: object
    vid_paths: object
    prov_digest: str
    prov_trust: object
    vid_query_vec: np.ndarray


@dataclass(frozen=True)
class _VerifiedRuntimeEnv:
    runtime: Mapping[str, object]
    package_sha: str
    interpreter: Path
    interpreter_sha: str
    prefix: str
    observed_platform: str


@dataclass(frozen=True)
class _VerifiedModelArtifacts:
    artifact_inventory: list[dict[str, object]]
    inventory_sha: str
    prompt_text: str
    effective_sha: str
    tokenizer_sha: str
    weights_sha: str
    processor_sha: str
    verified_bundle: object = None


@dataclass(frozen=True)
class _SyntheticMediaFixture:
    image: object
    image_bytes: bytes
    window: OrderedVideoWindow
    frame_digests: list[str]
    video_source_sha: str


def _is_hex_sha256(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(char in _HEX_DIGITS for char in value)
    )


def _canonical_json_sha256(payload: object, *, sort_keys: bool = True, ensure_ascii: bool = True) -> str:
    encoded = json.dumps(
        payload,
        sort_keys=sort_keys,
        separators=(",", ":"),
        ensure_ascii=ensure_ascii,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _vector_commitment(vectors: np.ndarray) -> dict[str, object]:
    array = np.ascontiguousarray(vectors)
    return {
        "shape": list(array.shape),
        "dtype": str(array.dtype),
        "sha256": hashlib.sha256(array.view(np.uint8).tobytes()).hexdigest(),
    }


def _png_bytes(image: object) -> bytes:
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def _build_synthetic_qualification_media(
    frame_prefix: str,
    construction_id: str,
    sampling_policy_id: str,
    sampling_policy_version: int,
) -> _SyntheticMediaFixture:
    from PIL import Image
    from .eg2_runtime import OrderedVideoFrame

    image = Image.new("RGB", (224, 224), color=(128, 64, 32))
    image_bytes = _png_bytes(image)
    frame_list: list[OrderedVideoFrame] = []
    frame_digests: list[str] = []
    for i in range(4):
        frame = Image.new("RGB", (224, 224), color=(i * 20, 40, 80))
        frame_sha = hashlib.sha256(_png_bytes(frame)).hexdigest()
        frame_digests.append(frame_sha)
        frame_list.append(OrderedVideoFrame(f"{frame_prefix}{i}", i * 1000, frame_sha, frame))
    video_source_sha = hashlib.sha256(
        json.dumps(frame_digests, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    window = OrderedVideoWindow(
        source_sha256=video_source_sha,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=4000,
        timebase_num=1,
        timebase_den=1000,
        construction_id=construction_id,
        sampling_policy_id=sampling_policy_id,
        sampling_policy_version=sampling_policy_version,
        frames=tuple(frame_list),
    )
    return _SyntheticMediaFixture(
        image=image,
        image_bytes=image_bytes,
        window=window,
        frame_digests=frame_digests,
        video_source_sha=video_source_sha,
    )
