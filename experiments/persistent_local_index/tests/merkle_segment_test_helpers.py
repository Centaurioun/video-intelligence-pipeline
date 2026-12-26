"""Shared synthetic fixtures and helpers for schema v3 Merkle segment tests."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import numpy as np

import persistent_local_index.generation_provenance as provenance
import persistent_local_index.indexer as indexer
from persistent_local_index.media import SampledFrame, StreamInfo
from persistent_local_index.model_space import (
    GenerationSpec,
    SemanticSpace,
    build_generation_spec,
)


@dataclass(frozen=True)
class SyntheticProfile:
    model_id: str
    frozen_revision: str
    weights_sha256: str
    processor_digest: str
    image_preprocessing_digest: str
    embedding_dim: int


class SyntheticTrustedSession:
    """Test-only stand-in for an authentic session (real model weights unavailable in Linux sandbox)."""

    def __init__(self, space: SemanticSpace, embed_fn, *, on_embed=None):
        self.profile = SyntheticProfile(
            model_id=space.model_identity,
            frozen_revision=space.frozen_revision,
            weights_sha256=space.weights_sha256,
            processor_digest=space.processor_digest,
            image_preprocessing_digest=space.image_preprocessing_digest,
            embedding_dim=space.embedding_dim,
        )
        self.runtime_identity = "synthetic-linux-test-runtime"
        self.device = "cpu"
        self._embed_fn = embed_fn
        self._on_embed = on_embed

    def embed_images(self, paths: Sequence[Path]) -> np.ndarray:
        if self._on_embed is not None:
            self._on_embed(paths)
        return self._embed_fn(paths)


def make_space(dim: int = 16) -> SemanticSpace:
    return SemanticSpace(
        model_identity="google/siglip2-base-patch16-224",
        frozen_revision="synthetic-rev-1",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="padding=max_length",
        embedding_dim=dim,
        dtype="float32",
        normalization="l2",
    )


def make_v3_spec(dim: int = 16) -> GenerationSpec:
    return build_generation_spec(
        make_space(dim=dim),
        schema_version=3,
        provenance_contract_version=2,
    )


def make_v2_spec(dim: int = 16) -> GenerationSpec:
    return build_generation_spec(
        make_space(dim=dim),
        schema_version=2,
        provenance_contract_version=1,
    )


def deterministic_embed(paths: Sequence[Path], *, dim: int = 16) -> np.ndarray:
    rows = []
    for path in paths:
        digest = hashlib.sha256(Path(path).read_bytes()).digest()
        rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
        vec = rng.standard_normal(dim).astype(np.float32)
        vec /= np.linalg.norm(vec)
        rows.append(vec)
    return np.stack(rows).astype(np.float32)


def _synthetic_frames(path: Path, staging_dir: Path, count: int) -> list[SampledFrame]:
    staging_dir.mkdir(parents=True, exist_ok=True)
    payload = path.read_bytes()
    frames = []
    for idx in range(count):
        frame = staging_dir / f"frame_{idx:03d}.png"
        frame.write_bytes(payload + f":frame:{idx}".encode("utf-8"))
        frames.append(
            SampledFrame(
                pts=idx * 1000,
                pts_time=float(idx),
                timebase_num=1,
                timebase_den=1000,
                timestamp_human=f"00:00:{idx:02d}",
                image_path=frame,
            )
        )
    return frames


def patch_synthetic_media_and_session(monkeypatch, *, frames_per_video: int = 3) -> None:
    def probe(_path):
        return StreamInfo(0, "synthetic", 32, 32, 1, 1000, float(frames_per_video))

    def sample(path, _interval, staging_dir):
        return _synthetic_frames(Path(path), Path(staging_dir), frames_per_video)

    def thumbnail(src, dst):
        Path(dst).parent.mkdir(parents=True, exist_ok=True)
        Path(dst).write_bytes(Path(src).read_bytes())

    def matches_space(obj, space):
        return (
            isinstance(obj, SyntheticTrustedSession)
            and obj.profile.embedding_dim == space.embedding_dim
        )

    monkeypatch.setattr(indexer, "probe_stream", probe)
    monkeypatch.setattr(indexer, "sample_one_pass", sample)
    monkeypatch.setattr(indexer, "make_thumbnail", thumbnail)
    monkeypatch.setattr(
        indexer, "is_loader_issued_authentic_session", lambda obj: isinstance(obj, SyntheticTrustedSession)
    )
    monkeypatch.setattr(indexer, "authentic_session_matches_space", matches_space)
    monkeypatch.setattr(provenance, "authentic_session_matches_space", matches_space)


def latest_receipt_sha(paths) -> str:
    receipts_dir = paths.root / "provenance" / "receipts"
    receipts = sorted(receipts_dir.glob("*.json"), key=lambda p: p.stat().st_mtime_ns)
    assert receipts, "no receipt written"
    best = max(
        receipts,
        key=lambda p: int(json.loads(p.read_text(encoding="utf-8"))["artifact_revision"]),
    )
    return best.stem


def attest_latest(paths) -> tuple[str, str]:
    receipt_sha = latest_receipt_sha(paths)
    att_sha = provenance.write_generation_review_attestation(
        paths,
        receipt_sha,
        reviewer_identity="synthetic-reviewer",
        finding="verified in synthetic test",
    )
    return receipt_sha, att_sha
