"""Unit tests for fail-closed L2 unit-norm validation of search query vectors."""
from __future__ import annotations

import numpy as np
import pytest

import persistent_local_index.search as search
from persistent_local_index.search import (
    SampleMeta,
    exact_top_k,
    exact_top_k_indexed,
)


def _meta(row_id: int) -> SampleMeta:
    return SampleMeta(
        row_id=row_id,
        source_sha256="a" * 64,
        source_path="/media/aaaa.mp4",
        pts=0,
        timebase_num=1,
        timebase_den=1000,
        timestamp_human="00:00:00.000",
        thumbnail_path=f"thumbs/{row_id}.jpg",
        active=True,
        stream_index=None,
    )


def _matrix(*vectors: np.ndarray) -> np.ndarray:
    return np.stack([np.asarray(v, dtype=np.float32) for v in vectors]).astype(np.float32)


def _axis(index: int, value: float = 1.0) -> np.ndarray:
    vector = np.zeros(768, dtype=np.float32)
    vector[index] = value
    return vector


@pytest.mark.parametrize(
    "query",
    [
        np.zeros(768, dtype=np.float32),
        _axis(0, 2.0),
        _axis(0, 0.5),
        _axis(0, 1.0 + 2e-4),
        _axis(0, 1.0 - 2e-4),
        np.full(768, 1e38, dtype=np.float32),
    ],
)
def test_exact_search_rejects_unnormalized_or_zero_query_vectors(query):
    vectors = _matrix(_axis(0))
    metadata = {0: _meta(0)}
    with pytest.raises(ValueError, match="^QUERY_NOT_NORMALIZED$"):
        search._scores_for(vectors, query)
    with pytest.raises(ValueError, match="^QUERY_NOT_NORMALIZED$"):
        exact_top_k(vectors, query, metadata, 1)
    with pytest.raises(ValueError, match="^QUERY_NOT_NORMALIZED$"):
        exact_top_k_indexed(
            vectors, query, np.ones(1, dtype=bool), lambda ids: {i: metadata[i] for i in ids}, 1
        )


def test_exact_search_accepts_float32_l2_normalized_query_vectors():
    rng = np.random.default_rng(42)
    raw = rng.normal(size=768).astype(np.float32)
    query = (raw / np.linalg.norm(raw)).astype(np.float32)
    assert abs(float(np.linalg.norm(query.astype(np.float64))) - 1.0) <= 1e-4

    vectors = _matrix(query, -query)
    metadata = {0: _meta(0), 1: _meta(1)}
    scores = search._scores_for(vectors, query)
    assert scores[0] == pytest.approx(1.0, abs=1e-5)
    assert scores[1] == pytest.approx(-1.0, abs=1e-5)

    hits = exact_top_k(vectors, query, metadata, 2)
    assert [hit.row_id for hit in hits] == [0, 1]

    indexed_hits = exact_top_k_indexed(
        vectors, query, np.ones(2, dtype=bool), lambda ids: {i: metadata[i] for i in ids}, 2
    )
    assert indexed_hits == hits
