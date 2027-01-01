"""Synthetic score equivalence and memory regressions for exact search."""
from concurrent.futures import ThreadPoolExecutor
import tracemalloc
from types import SimpleNamespace

import numpy as np
import pytest

from persistent_local_index import search


def _unit(vector: np.ndarray) -> np.ndarray:
    arr = np.asarray(vector, dtype=np.float32)
    return (arr / np.linalg.norm(arr.astype(np.float64))).astype(np.float32)


def test_sm01_native_float32_mmap_avoids_matrix_copy(tmp_path):
    path = tmp_path / "vectors.f32"
    values = np.memmap(path, mode="w+", dtype="<f4", shape=(8192, 256))
    values[:] = 0.25
    values.flush()
    del values
    matrix = np.memmap(path, mode="r", dtype="<f4", shape=(8192, 256))
    query = np.full(256, 1.0 / 16.0, dtype=np.float32)
    tracemalloc.start()
    try:
        scores = search._scores_for(matrix, query)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert peak < matrix.nbytes // 2
    np.testing.assert_array_equal(scores, np.full(8192, 4.0))


@pytest.mark.parametrize("dtype", [">f4", "<f8"])
def test_sm02_non_native_and_wide_inputs_match_float32_reference(dtype):
    rng = np.random.default_rng(120)
    matrix = rng.uniform(0.25, 1.0, size=(20001, 24)).astype(dtype)
    matrix.flags.writeable = False
    query = _unit(rng.uniform(0.25, 1.0, size=24))
    expected = (matrix.astype(np.float32) @ query).astype(np.float64)
    actual = search._scores_for(matrix, query)
    assert actual.dtype == np.float64
    np.testing.assert_array_max_ulp(
        actual.astype(np.float32), expected.astype(np.float32), maxulp=1
    )
    assert not matrix.flags.writeable


def test_sm03_scores_match_independent_float32_calculation():
    rng = np.random.default_rng(22)
    matrix = rng.normal(size=(97, 35)).astype(np.float32)
    query = _unit(rng.normal(size=35))
    expected = (matrix.copy() @ query.copy()).astype(np.float64)
    np.testing.assert_array_equal(search._scores_for(matrix, query), expected)


@pytest.mark.parametrize("dtype", ["<f4", ">f4", "<f8"])
def test_scores_match_independent_elementwise_dyadic_oracle(dtype):
    # Small powers of two make each product and sum exactly representable
    # in float32, independent of BLAS accumulation order (norm^2 = (25+9+4+25+1)/64 = 1).
    matrix = (
        np.array([[1, -2, 3, -1, 2], [4, 0, -1, 2, -3], [-3, 2, 1, 0, 4]]) / 4
    ).astype(dtype)
    query = np.array([5, -3, 2, -5, 1], dtype=np.float32) / 8
    expected = [
        sum(float(row[column]) * float(query[column]) for column in range(5))
        for row in matrix
    ]
    np.testing.assert_array_equal(search._scores_for(matrix, query), expected)


def test_sm04_top_k_ties_use_source_time_and_row_order():
    matrix = np.array([[1, 0], [1, 0], [1, 0], [0, 1]], dtype=np.float32)
    metadata = {
        i: search.SampleMeta(i, digest, None, pts, 1, 3, "", None, True)
        for i, (digest, pts) in enumerate([("b", 0), ("a", 2), ("a", 1), ("c", 0)])
    }
    query = np.array([1, 0], dtype=np.float32)
    hits = search.exact_top_k_indexed(
        matrix, query, np.ones(4, dtype=bool), lambda ids: {i: metadata[i] for i in ids}, 2,
    )
    assert [hit.row_id for hit in hits] == [2, 1]


@pytest.mark.parametrize("matrix,query", [
    (np.zeros((2, 3)), np.zeros(2)),
    (np.zeros(3), np.zeros(3)),
    (np.array([[np.nan, 1]], dtype=np.float32), np.array([1.0, 0.0], dtype=np.float32)),
    (np.ones((2, 2), dtype=np.float32), np.array([np.inf, 1], dtype=np.float32)),
])
def test_sm05_malformed_or_nonfinite_scores_are_rejected(matrix, query):
    with pytest.raises(ValueError):
        search._scores_for(matrix, query)


def test_sm06_empty_matrix_returns_empty_scores():
    scores = search._scores_for(
        np.empty((0, 3), dtype=np.float32), np.array([1.0, 0.0, 0.0], dtype=np.float32)
    )
    assert scores.shape == (0,)
    assert scores.dtype == np.float64


def test_sm07_concurrent_readers_share_readonly_mapping_until_join(tmp_path):
    path = tmp_path / "vectors.f32"
    original = np.arange(128 * 16, dtype=np.float32).reshape(128, 16)
    original.tofile(path)
    matrix = np.memmap(path, mode="r", dtype="<f4", shape=original.shape)
    queries = [_unit(np.arange(1, 17, dtype=np.float32) + i) for i in range(1, 9)]
    expected = [(original.copy() @ query).astype(np.float64) for query in queries]
    with ThreadPoolExecutor(max_workers=4) as pool:
        actual = list(pool.map(lambda query: search._scores_for(matrix, query), queries))
    for result, reference in zip(actual, expected):
        np.testing.assert_array_equal(result, reference)
    assert not matrix.flags.writeable
    matrix._mmap.close()


def test_sm07_query_releases_generation_when_embedding_fails(monkeypatch, tmp_path):
    closed = []
    matrix = np.zeros((2, 3), dtype=np.float32)
    monkeypatch.setattr(
        search, "open_generation_for_query",
        lambda *_: (tmp_path, matrix, np.ones(2, dtype=bool), lambda: closed.append(True)),
    )
    def fail_embedding(_queries):
        raise ValueError("synthetic failure")
    spec = SimpleNamespace(space=SimpleNamespace(embedding_dim=3))
    with pytest.raises(ValueError, match="synthetic failure"):
        search._query_generation_locked(tmp_path, spec, ["query"], fail_embedding, top_k=1)
    assert closed == [True]


def test_sm08_wide_input_conversion_is_bounded(tmp_path):
    path = tmp_path / "vectors.f64"
    matrix = np.memmap(path, mode="w+", dtype="<f8", shape=(32768, 128))
    matrix[:] = 0.5
    matrix.flush()
    del matrix
    matrix = np.memmap(path, mode="r", dtype="<f8", shape=(32768, 128))
    query = np.zeros(128, dtype=np.float32)
    query[:64] = 1.0 / 8.0
    tracemalloc.start()
    try:
        scores = search._scores_for(matrix, query)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert peak < matrix.size * np.dtype(np.float32).itemsize
    np.testing.assert_array_equal(scores, np.full(32768, 4.0))
