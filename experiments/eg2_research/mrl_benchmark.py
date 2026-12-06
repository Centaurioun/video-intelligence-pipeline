"""O18: Matryoshka Representation Learning (MRL) & Retrieval Efficiency Benchmark.

Implements Lane A (O18) from:
`docs/research/wp-nt-4-capability-frontier-2026-12-06/01_O18_MRL_EXPERIMENT_SPEC.md`

Design invariants:
- Pure Python / NumPy / SQLite at module import time (zero torch/transformers/
  sentence_transformers imports at top level).
- Post-slice float64 L2 re-normalization (`truncate_and_renormalize`) with
  fail-closed non-finite and zero-norm (`norm <= 1e-12`) guards.
- Additive two-stage shortlist + sparse 768-D rerank (`two_stage_shortlist_rerank`)
  reusing `persistent_local_index.search` (`_scores_for`, `_select_candidate_rows`,
  `_sort_key`, `pts_instant`) with tie-cohort preservation and deterministic
  inactive-row cohort expansion.
- Strictly decoupled `run_part_a_cpu_benchmark` (synthetic-vector infra only,
  mandatory non-claim flags) and `run_part_b_eg2_mrl_probe` (bounded LOCAL_MPS
  BF16 probe with `<= 80` inclusive inputs, `<= 120.0 s`, `<= 64 MiB` disk).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import resource
import shutil
import sqlite3
import sys
import tempfile
import time
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from eg2_research.provenance import (
    assert_query_candidate_compatible,
    repeatability_summary,
)
from persistent_local_index.model_space import (
    GenerationSpec,
    SemanticSpace,
    semantic_space_id,
)
from persistent_local_index.search import (
    SampleMeta,
    SearchHit,
    _scores_for,
    _select_candidate_rows,
    _sort_key,
    exact_top_k_indexed,
    fetch_sample_metadata,
    pts_instant,
)
from persistent_local_index.storage import (
    GenerationPaths,
    PersistedSample,
    append_source_segment,
    connect_db,
    open_or_create_generation,
    read_committed_counts,
)

SUPPORTED_MRL_DIMS: frozenset[int] = frozenset({768, 512, 256, 128})
DEFAULT_K_SHORTLISTS: tuple[int, ...] = (20, 50, 100, 200, 500)
DEFAULT_PART_A_SCALES: tuple[int, ...] = (10_000, 100_000, 320_000, 1_872_000)

PART_A_MAX_CPU_SECONDS: float = 600.0
PART_A_MAX_RSS_BYTES: int = 10 * 1024 * 1024 * 1024  # 10 GiB
PART_A_MAX_TEMP_DISK_BYTES: int = 8 * 1024 * 1024 * 1024  # 8 GiB

PART_B_MAX_INPUTS: int = 80
PART_B_MAX_MPS_SECONDS: float = 120.0
PART_B_MAX_DISK_BYTES: int = 64 * 1024 * 1024  # 64 MiB
PART_B_BF16_COSINE_TOL: float = 1e-4
PART_B_BF16_L2_TOL: float = 5e-3

_NORM_EPS: float = 1e-12


class CeilingExceededError(RuntimeError):
    """Raised fail-closed when a Part A or Part B resource ceiling is breached."""


def _process_rss_bytes() -> int:
    """Return peak process RSS in bytes (macOS ru_maxrss is bytes, Linux is KiB)."""
    ru = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        return int(ru)
    return int(ru) * 1024


def truncate_and_renormalize(vectors: np.ndarray, dim: int) -> np.ndarray:
    """Slice leading `dim` coordinates and L2 re-normalize in float64 -> float32.

    Supports 1D `(D,)` and 2D `(N, D)` arrays for `dim in {768, 512, 256, 128}`.
    Fails closed with `ValueError` on unsupported `dim`, non-finite values, or
    degenerate zero-norm prefixes (`norm <= 1e-12`).
    """
    if isinstance(dim, bool) or not isinstance(dim, int) or dim not in SUPPORTED_MRL_DIMS:
        raise ValueError(f"UNSUPPORTED_MRL_DIM:{dim!r}")
    arr = np.asarray(vectors)
    if arr.ndim not in (1, 2):
        raise ValueError(f"VECTOR_NDIM_UNSUPPORTED:{arr.ndim}")
    if arr.shape[-1] < dim:
        raise ValueError(f"VECTOR_DIM_TOO_SMALL:{arr.shape[-1]}<{dim}")

    sliced = np.asarray(arr[..., :dim], dtype=np.float64)
    if not np.isfinite(sliced).all():
        raise ValueError("VECTOR_NON_FINITE")

    if sliced.ndim == 1:
        norm = float(np.linalg.norm(sliced))
        if not math.isfinite(norm) or norm <= _NORM_EPS:
            raise ValueError("VECTOR_NOT_UNIT_NORM:zero_or_degenerate_norm")
        return (sliced / norm).astype(np.float32)

    norms = np.linalg.norm(sliced, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or bool(np.any(norms <= _NORM_EPS)):
        raise ValueError("VECTOR_NOT_UNIT_NORM:zero_or_degenerate_norm")
    return (sliced / norms).astype(np.float32)


@dataclass(frozen=True)
class TwoStageSearchResult:
    """Result of two-stage MRL shortlist + exact 768-D rerank."""

    hits: tuple[SearchHit, ...]
    shortlist_rows: tuple[int, ...]
    stage1_scan_bytes: int
    stage2_read_bytes: int
    expanded_cohorts: int


def two_stage_shortlist_rerank(
    matrix_d: np.ndarray,
    matrix_768: np.ndarray,
    query_d: np.ndarray,
    query_768: np.ndarray,
    active_mask: np.ndarray,
    fetch_metadata: Callable[[Sequence[int]], Mapping[int, SampleMeta]],
    top_k: int,
    k_shortlist: int,
    *,
    parent_768_generation_id: str | None = None,
    stage1_parent_768_generation_id: str | None = None,
    query_d_space_id: str | None = None,
    candidate_d_space_id: str | None = None,
    query_768_space_id: str | None = None,
    candidate_768_space_id: str | None = None,
) -> TwoStageSearchResult:
    """Two-stage MRL shortlist on `matrix_d` followed by sparse `768-D` rerank.

    Enforces:
    - `N_d == N_768` and `parent_768_generation_id` alignment (fail-closed).
    - `assert_query_candidate_compatible` when space IDs are provided.
    - Tie-cohort preservation at `k_shortlist` via `_select_candidate_rows`.
    - Deterministic inactive-row cohort expansion if Stage-2 metadata leaves
      fewer than `top_k` active returnable hits.
    - Sparse `matrix_768[shortlist_rows, :]` read only (never full `N x 768` scan).
    - Exact canonical `_sort_key` ordering from `persistent_local_index.search`.
    """
    if top_k <= 0:
        raise ValueError(f"INVALID_TOP_K:{top_k}")
    if k_shortlist <= 0:
        raise ValueError(f"INVALID_K_SHORTLIST:{k_shortlist}")
    if (
        parent_768_generation_id is not None
        or stage1_parent_768_generation_id is not None
    ) and parent_768_generation_id != stage1_parent_768_generation_id:
        raise ValueError(
            "PARENT_768_GENERATION_MISMATCH:"
            f"{stage1_parent_768_generation_id!r}!={parent_768_generation_id!r}"
        )
    if query_d_space_id is not None and candidate_d_space_id is not None:
        assert_query_candidate_compatible(query_d_space_id, candidate_d_space_id)
    if query_768_space_id is not None and candidate_768_space_id is not None:
        assert_query_candidate_compatible(query_768_space_id, candidate_768_space_id)

    mat_d = np.asarray(matrix_d)
    mat_768 = np.asarray(matrix_768)
    if mat_d.ndim != 2 or mat_768.ndim != 2:
        raise ValueError("MATRIX_NDIM_MUST_BE_2")
    if mat_d.shape[0] != mat_768.shape[0]:
        raise ValueError(f"ROW_COUNT_MISMATCH:{mat_d.shape[0]}!={mat_768.shape[0]}")

    row_count = mat_d.shape[0]
    active = np.asarray(active_mask, dtype=bool)
    if active.shape != (row_count,):
        raise ValueError(f"ACTIVE_MASK_SHAPE:{active.shape}!={(row_count,)}")
    if row_count == 0:
        return TwoStageSearchResult(
            hits=(),
            shortlist_rows=(),
            stage1_scan_bytes=0,
            stage2_read_bytes=0,
            expanded_cohorts=0,
        )

    q_d = np.asarray(query_d, dtype=np.float32)
    q_768 = np.asarray(query_768, dtype=np.float32)
    if q_d.shape != (mat_d.shape[1],):
        raise ValueError(f"QUERY_D_SHAPE_MISMATCH:{q_d.shape}!={(mat_d.shape[1],)}")
    if q_768.shape != (mat_768.shape[1],):
        raise ValueError(f"QUERY_768_SHAPE_MISMATCH:{q_768.shape}!={(mat_768.shape[1],)}")

    scores_d = _scores_for(mat_d, q_d)
    remaining = active.copy()
    shortlist_all: list[int] = []
    candidates: list[SearchHit] = []
    expanded_cohorts = 0
    target_shortlist = max(k_shortlist, top_k)

    while np.any(remaining):
        needed = target_shortlist if expanded_cohorts == 0 else (top_k - len(candidates))
        cohort_rows = _select_candidate_rows(scores_d, remaining, needed)
        if not cohort_rows:
            break
        expanded_cohorts += 1
        shortlist_all.extend(cohort_rows)
        for row_id in cohort_rows:
            remaining[row_id] = False

        # Sparse Stage-2 768-D read for this cohort only.
        sparse_768 = np.asarray(mat_768[cohort_rows, :], dtype=np.float32)
        scores_768_cohort = _scores_for(sparse_768, q_768)
        metadata = fetch_metadata(cohort_rows)

        for idx, row_id in enumerate(cohort_rows):
            meta = metadata.get(row_id)
            if meta is None or not meta.active:
                continue
            # Validate rational PTS instant early (exact Fraction, never float).
            _ = pts_instant(meta.pts, meta.timebase_num, meta.timebase_den)
            candidates.append(
                SearchHit(
                    query="",
                    rank=0,
                    score=float(scores_768_cohort[idx]),
                    row_id=row_id,
                    source_path=meta.source_path,
                    source_sha256=meta.source_sha256,
                    pts=meta.pts,
                    timebase_num=meta.timebase_num,
                    timebase_den=meta.timebase_den,
                    timestamp_human=meta.timestamp_human,
                    thumbnail_path=meta.thumbnail_path,
                    thumbnail_status=meta.thumbnail_status,
                    stream_index=meta.stream_index,
                )
            )
        if len(candidates) >= top_k:
            break

    candidates.sort(key=_sort_key)
    ordered = candidates[:top_k]
    hits = tuple(
        SearchHit(
            query=hit.query,
            rank=rank,
            score=hit.score,
            row_id=hit.row_id,
            source_path=hit.source_path,
            source_sha256=hit.source_sha256,
            pts=hit.pts,
            timebase_num=hit.timebase_num,
            timebase_den=hit.timebase_den,
            timestamp_human=hit.timestamp_human,
            thumbnail_path=hit.thumbnail_path,
            thumbnail_status=hit.thumbnail_status,
            stream_index=hit.stream_index,
        )
        for rank, hit in enumerate(ordered, start=1)
    )
    return TwoStageSearchResult(
        hits=hits,
        shortlist_rows=tuple(shortlist_all),
        stage1_scan_bytes=int(row_count * mat_d.shape[1] * 4),
        stage2_read_bytes=int(len(shortlist_all) * mat_768.shape[1] * 4),
        expanded_cohorts=expanded_cohorts,
    )


def _synthetic_space(dim: int) -> SemanticSpace:
    return SemanticSpace(
        model_identity="synthetic-o18-infra-only",
        frozen_revision="o18-v1",
        weights_sha256="0" * 64,
        processor_digest="1" * 64,
        image_preprocessing_digest="2" * 64,
        text_preprocessing_contract="padding=max_length",
        embedding_dim=dim,
        dtype="float32",
        normalization="l2",
    )


def _generate_synthetic_768(n_rows: int, seed: int = 20261206) -> np.ndarray:
    """Generate unit-normalized 768-D float32 vectors with decaying prefix variance."""
    rng = np.random.default_rng(seed)
    raw = rng.standard_normal((n_rows, 768), dtype=np.float32)
    # Concentrate variance in leading coordinates for realistic shortlist plumbing.
    weights = np.ones(768, dtype=np.float32)
    weights[128:256] = 0.6
    weights[256:512] = 0.35
    weights[512:] = 0.15
    raw *= weights
    return truncate_and_renormalize(raw, 768)


def _check_part_a_ceilings(start_time: float, temp_dir: Path | None) -> tuple[float, int, int]:
    elapsed = time.perf_counter() - start_time
    rss = _process_rss_bytes()
    disk = 0
    if temp_dir is not None and temp_dir.exists():
        for p in temp_dir.rglob("*"):
            if p.is_file():
                disk += p.stat().st_size
    if elapsed > PART_A_MAX_CPU_SECONDS:
        raise CeilingExceededError(f"PART_A_CPU_CEILING_EXCEEDED:{elapsed:.2f}s>{PART_A_MAX_CPU_SECONDS}s")
    if rss > PART_A_MAX_RSS_BYTES:
        raise CeilingExceededError(f"PART_A_RSS_CEILING_EXCEEDED:{rss}>{PART_A_MAX_RSS_BYTES}")
    if disk > PART_A_MAX_TEMP_DISK_BYTES:
        raise CeilingExceededError(f"PART_A_DISK_CEILING_EXCEEDED:{disk}>{PART_A_MAX_TEMP_DISK_BYTES}")
    return elapsed, rss, disk


def _build_storage_generation(
    index_root: Path,
    vectors: np.ndarray,
    dim: int,
    *,
    source_sha: str,
) -> tuple[GenerationPaths, np.ndarray]:
    space = _synthetic_space(dim)
    spec = GenerationSpec(
        schema_version=1,
        generation_id=f"o18-synth-{dim}-{vectors.shape[0]}",
        space=space,
        space_id=semantic_space_id(space),
        sampling_policy_id="coarse-pts-4.5s",
        sampling_policy_version=1,
        sampling_interval_seconds=4.5,
        selected_stream_policy="first-video-stream",
    )
    paths = open_or_create_generation(index_root, spec)
    conn = connect_db(paths)
    try:
        n = vectors.shape[0]
        samples = [
            PersistedSample(
                pts=i * 45,
                timebase_num=1,
                timebase_den=10,
                pts_time=i * 4.5,
                timestamp_human=f"{i * 4.5:.1f}s",
                thumbnail_stage_path=None,
            )
            for i in range(n)
        ]
        append_source_segment(
            paths,
            conn,
            source_sha256=source_sha,
            source_metadata={
                "source_path": f"synthetic://o18/{dim}",
                "duration_seconds": n * 4.5,
                "size_bytes": n * dim * 4,
                "mtime_ns": 0,
                "codec": "synthetic",
                "width": 640,
                "height": 360,
                "fps": 10.0,
                "timebase_num": 1,
                "timebase_den": 10,
            },
            samples=samples,
            normalized_vectors=vectors,
            expected_dim=dim,
            stream_index=0,
        )
        conn.execute(
            "INSERT OR IGNORE INTO source_locations "
            "(path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (f"synthetic://o18/{dim}", source_sha, n * dim * 4, 0, "2026-12-06T00:00:00Z"),
        )
        conn.commit()
    finally:
        conn.close()
    active_mask = np.ones(vectors.shape[0], dtype=bool)
    return paths, active_mask


def run_part_a_cpu_benchmark(
    *,
    scales: Sequence[int] = DEFAULT_PART_A_SCALES,
    k_shortlists: Sequence[int] = DEFAULT_K_SHORTLISTS,
    warm_queries: int = 20,
    cold_opens: int = 3,
    top_k: int = 10,
    seed: int = 20261206,
    work_dir: Path | None = None,
) -> dict[str, Any]:
    """Run Part A CPU/NumPy/SQLite infrastructure benchmark.

    Emits mandatory non-claim flags:
    - `representation_quality_evidence = False`
    - `synthetic_vector_infra_only = True`
    - `eg2_mrl_recall_status = "NOT_OBSERVED"`
    - `evidence_class = None`
    """
    t0 = time.perf_counter()
    owns_dir = work_dir is None
    root = Path(tempfile.mkdtemp(prefix="o18_part_a_")) if owns_dir else Path(work_dir)
    root.mkdir(parents=True, exist_ok=True)
    source_sha = "a" * 64
    results: dict[str, Any] = {
        "benchmark": "O18_PART_A_CPU_INFRA",
        "seed": seed,
        "representation_quality_evidence": False,
        "synthetic_vector_infra_only": True,
        "eg2_mrl_recall_status": "NOT_OBSERVED",
        "evidence_class": None,
        "scales": {},
    }

    try:
        for n_rows in scales:
            scale_dir = root / f"n_{n_rows}"
            scale_dir.mkdir(parents=True, exist_ok=True)
            is_memmap_only = n_rows >= 1_872_000
            vecs_768 = _generate_synthetic_768(n_rows, seed=seed)
            rng = np.random.default_rng(seed + 1)
            queries_768 = truncate_and_renormalize(
                rng.standard_normal((warm_queries, 768), dtype=np.float32), 768
            )

            scale_entry: dict[str, Any] = {
                "n_rows": n_rows,
                "mode": "raw_memmap_stub" if is_memmap_only else "full_storage_sqlite",
                "arms": {},
            }

            if is_memmap_only:
                # 1.872M scale: sequential raw np.memmap + lightweight stub (<= 8 GiB temp disk)
                f768 = scale_dir / "vectors_768.f32"
                f256 = scale_dir / "vectors_256.f32"
                m768 = np.memmap(f768, dtype="<f4", mode="w+", shape=(n_rows, 768))
                m768[:] = vecs_768
                m768.flush()
                del m768
                del vecs_768

                # Read back 768-D memmap, build 256-D memmap
                m768_ro = np.memmap(f768, dtype="<f4", mode="r", shape=(n_rows, 768))
                m256 = np.memmap(f256, dtype="<f4", mode="w+", shape=(n_rows, 256))
                chunk = 100_000
                for start in range(0, n_rows, chunk):
                    end = min(start + chunk, n_rows)
                    m256[start:end] = truncate_and_renormalize(m768_ro[start:end], 256)
                m256.flush()
                del m256
                m256_ro = np.memmap(f256, dtype="<f4", mode="r", shape=(n_rows, 256))

                active_mask = np.ones(n_rows, dtype=bool)
                def _stub_fetch(row_ids: Sequence[int]) -> Mapping[int, SampleMeta]:
                    return {
                        rid: SampleMeta(
                            row_id=rid,
                            source_sha256=source_sha,
                            source_path=None,
                            pts=rid * 45,
                            timebase_num=1,
                            timebase_den=10,
                            timestamp_human=f"{rid * 4.5:.1f}s",
                            thumbnail_path=None,
                            active=True,
                        )
                        for rid in row_ids
                    }

                # M0
                t_m0 = []
                for q in queries_768:
                    qs = time.perf_counter()
                    _ = exact_top_k_indexed(m768_ro, q, active_mask, _stub_fetch, top_k)
                    t_m0.append((time.perf_counter() - qs) * 1000.0)
                scale_entry["arms"]["M0"] = {
                    "warm_p50_ms": float(np.median(t_m0)),
                    "warm_p95_ms": float(np.percentile(t_m0, 95)),
                    "working_set_bytes": int(n_rows * 768 * 4),
                }

                # M1_256
                q256 = truncate_and_renormalize(queries_768, 256)
                t_m1 = []
                for q in q256:
                    qs = time.perf_counter()
                    _ = exact_top_k_indexed(m256_ro, q, active_mask, _stub_fetch, top_k)
                    t_m1.append((time.perf_counter() - qs) * 1000.0)
                scale_entry["arms"]["M1_256"] = {
                    "warm_p50_ms": float(np.median(t_m1)),
                    "warm_p95_ms": float(np.percentile(t_m1, 95)),
                    "working_set_bytes": int(n_rows * 256 * 4),
                }

                # M2_{256, 100}
                t_m2 = []
                for qd, q7 in zip(q256, queries_768):
                    qs = time.perf_counter()
                    _ = two_stage_shortlist_rerank(
                        m256_ro, m768_ro, qd, q7, active_mask, _stub_fetch, top_k, 100
                    )
                    t_m2.append((time.perf_counter() - qs) * 1000.0)
                scale_entry["arms"]["M2_256_100"] = {
                    "warm_p50_ms": float(np.median(t_m2)),
                    "warm_p95_ms": float(np.percentile(t_m2, 95)),
                    "working_set_bytes": int(n_rows * 256 * 4),
                }
                del m768_ro, m256_ro
            else:
                # Full storage.py + index.sqlite
                paths_768, active_768 = _build_storage_generation(
                    scale_dir / "idx_768", vecs_768, 768, source_sha=source_sha
                )
                m768_ro = np.memmap(paths_768.vectors, dtype="<f4", mode="r", shape=(n_rows, 768))
                conn_768 = connect_db(paths_768)

                def _fetch_768(row_ids: Sequence[int]) -> Mapping[int, SampleMeta]:
                    return fetch_sample_metadata(paths_768, n_rows, row_ids)

                t_m0 = []
                for q in queries_768:
                    qs = time.perf_counter()
                    _ = exact_top_k_indexed(m768_ro, q, active_768, _fetch_768, top_k)
                    t_m0.append((time.perf_counter() - qs) * 1000.0)
                scale_entry["arms"]["M0"] = {
                    "warm_p50_ms": float(np.median(t_m0)),
                    "warm_p95_ms": float(np.percentile(t_m0, 95)),
                    "working_set_bytes": int(n_rows * 768 * 4),
                }

                for dim in (512, 256, 128):
                    vecs_d = truncate_and_renormalize(vecs_768, dim)
                    paths_d, active_d = _build_storage_generation(
                        scale_dir / f"idx_{dim}", vecs_d, dim, source_sha=source_sha
                    )
                    md_ro = np.memmap(paths_d.vectors, dtype="<f4", mode="r", shape=(n_rows, dim))
                    conn_d = connect_db(paths_d)
                    qd_all = truncate_and_renormalize(queries_768, dim)

                    def _fetch_d(
                        row_ids: Sequence[int],
                        p: GenerationPaths = paths_d,
                    ) -> Mapping[int, SampleMeta]:
                        return fetch_sample_metadata(p, n_rows, row_ids)

                    t_m1 = []
                    for q in qd_all:
                        qs = time.perf_counter()
                        _ = exact_top_k_indexed(md_ro, q, active_d, _fetch_d, top_k)
                        t_m1.append((time.perf_counter() - qs) * 1000.0)
                    scale_entry["arms"][f"M1_{dim}"] = {
                        "warm_p50_ms": float(np.median(t_m1)),
                        "warm_p95_ms": float(np.percentile(t_m1, 95)),
                        "working_set_bytes": int(n_rows * dim * 4),
                    }

                    for k_sl in k_shortlists:
                        t_m2 = []
                        for qd, q7 in zip(qd_all, queries_768):
                            qs = time.perf_counter()
                            _ = two_stage_shortlist_rerank(
                                md_ro, m768_ro, qd, q7, active_d, _fetch_768, top_k, k_sl
                            )
                            t_m2.append((time.perf_counter() - qs) * 1000.0)
                        scale_entry["arms"][f"M2_{dim}_{k_sl}"] = {
                            "warm_p50_ms": float(np.median(t_m2)),
                            "warm_p95_ms": float(np.percentile(t_m2, 95)),
                            "working_set_bytes": int(n_rows * dim * 4),
                        }
                    conn_d.close()
                    del md_ro, vecs_d
                    import gc
                    gc.collect()
                conn_768.close()
                del m768_ro, vecs_768
                gc.collect()

            elapsed, rss, disk = _check_part_a_ceilings(t0, root)
            scale_entry["cpu_elapsed_s"] = elapsed
            scale_entry["peak_rss_bytes"] = rss
            scale_entry["temp_disk_bytes"] = disk
            results["scales"][str(n_rows)] = scale_entry

            # Clean up scale_dir immediately to keep temp disk <= 8 GiB
            shutil.rmtree(scale_dir, ignore_errors=True)

        return results
    finally:
        if owns_dir and root.exists():
            shutil.rmtree(root, ignore_errors=True)


def _rank_metrics_vs_oracle(
    oracle_rows: Sequence[int],
    arm_rows: Sequence[int],
    ks: Sequence[int] = (5, 10, 20),
) -> dict[str, float]:
    metrics: dict[str, float] = {}
    for k in ks:
        o_set = set(oracle_rows[:k])
        a_set = set(arm_rows[:k])
        if not o_set and not a_set:
            metrics[f"jaccard@{k}"] = 1.0
        elif not o_set or not a_set:
            metrics[f"jaccard@{k}"] = 0.0
        else:
            metrics[f"jaccard@{k}"] = len(o_set & a_set) / len(o_set | a_set)
    return metrics


def run_part_b_eg2_mrl_probe(
    *,
    client: Any,
    output_dir: Path,
    primary_items: Sequence[Mapping[str, Any]],
    parity_items: Sequence[Mapping[str, Any]],
    repeat_items: Sequence[Mapping[str, Any]] = (),
    k_shortlists: Sequence[int] = DEFAULT_K_SHORTLISTS,
    top_k: int = 10,
) -> dict[str, Any]:
    """Bounded LOCAL_MPS BF16 EG2 MRL probe (`<= 80` inclusive inputs, `<= 120s`, `<= 64 MiB`).

    `client` must implement:
      - `encode_768(item) -> np.ndarray`
      - `encode_truncate_bf16(item, dim: int) -> np.ndarray`
    (Allows clean mocking in offline unit tests without importing torch/MPS.)
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()

    total_inputs = len(primary_items) + len(parity_items) * 3 + len(repeat_items)
    if total_inputs > PART_B_MAX_INPUTS:
        raise CeilingExceededError(
            f"PART_B_INPUT_CEILING_EXCEEDED:{total_inputs}>{PART_B_MAX_INPUTS}"
        )

    # 1. Encode primary items once at 768-D and cache vectors_768.npy
    vecs_768_list: list[np.ndarray] = []
    for item in primary_items:
        v = truncate_and_renormalize(np.asarray(client.encode_768(item)), 768)
        vecs_768_list.append(v)
    vectors_768 = np.stack(vecs_768_list, axis=0) if vecs_768_list else np.zeros((0, 768), dtype=np.float32)
    npy_path = out / "vectors_768.npy"
    np.save(npy_path, vectors_768)

    # 2. Direct truncate_dim BF16 parity probes (<= 9 inputs)
    parity_reports: list[dict[str, Any]] = []
    for item in parity_items:
        v768 = truncate_and_renormalize(np.asarray(client.encode_768(item)), 768)
        for dim in (512, 256, 128):
            posthoc = truncate_and_renormalize(v768, dim)
            direct_bf16 = np.asarray(client.encode_truncate_bf16(item, dim), dtype=np.float32)
            summary = repeatability_summary([posthoc, direct_bf16])
            cos_dist = float(summary["max_cosine_distance"])
            l2_dist = float(summary["max_l2_distance"])
            if cos_dist > PART_B_BF16_COSINE_TOL or l2_dist > PART_B_BF16_L2_TOL:
                raise ValueError(
                    f"BF16_PARITY_BREACH:dim={dim}:cos={cos_dist:.6g}:l2={l2_dist:.6g}"
                )
            parity_reports.append(
                {
                    "dim": dim,
                    "cosine_distance": cos_dist,
                    "max_l2_distance": l2_dist,
                    "max_coordinate_delta": float(summary["max_coordinate_delta"]),
                }
            )

    # 3. Repeatability controls (<= 3 inputs)
    repeat_reports: list[dict[str, Any]] = []
    for item in repeat_items:
        v1 = truncate_and_renormalize(np.asarray(client.encode_768(item)), 768)
        v2 = truncate_and_renormalize(np.asarray(client.encode_768(item)), 768)
        rep = repeatability_summary([v1, v2])
        repeat_reports.append(rep)

    # 4. Offline M0 / M1_d / M2_{d,k} evaluation over cached vectors_768
    oracle_eval: dict[str, Any] = {}
    if vectors_768.shape[0] >= 2:
        q768 = vectors_768[0]
        corpus_768 = vectors_768[1:]
        n_c = corpus_768.shape[0]
        active = np.ones(n_c, dtype=bool)
        sha = "b" * 64

        def _fetch(rids: Sequence[int]) -> Mapping[int, SampleMeta]:
            return {
                rid: SampleMeta(
                    row_id=rid,
                    source_sha256=sha,
                    source_path=None,
                    pts=rid,
                    timebase_num=1,
                    timebase_den=10,
                    timestamp_human=f"{rid * 0.1:.1f}s",
                    thumbnail_path=None,
                    active=True,
                )
                for rid in rids
            }

        m0_hits = exact_top_k_indexed(corpus_768, q768, active, _fetch, min(top_k, n_c))
        m0_rows = [h.row_id for h in m0_hits]
        for dim in (512, 256, 128):
            corpus_d = truncate_and_renormalize(corpus_768, dim)
            qd = truncate_and_renormalize(q768, dim)
            m1_hits = exact_top_k_indexed(corpus_d, qd, active, _fetch, min(top_k, n_c))
            oracle_eval[f"M1_{dim}"] = _rank_metrics_vs_oracle(m0_rows, [h.row_id for h in m1_hits])
            for k_sl in k_shortlists:
                res = two_stage_shortlist_rerank(
                    corpus_d, corpus_768, qd, q768, active, _fetch, min(top_k, n_c), k_sl
                )
                sl_set = set(res.shortlist_rows)
                recall_10 = (
                    len(set(m0_rows[:10]) & sl_set) / len(m0_rows[:10])
                    if m0_rows[:10]
                    else 1.0
                )
                m2_metrics = _rank_metrics_vs_oracle(m0_rows, [h.row_id for h in res.hits])
                m2_metrics["recall@10_shortlist"] = recall_10
                oracle_eval[f"M2_{dim}_{k_sl}"] = m2_metrics

    elapsed = time.perf_counter() - t0
    if elapsed > PART_B_MAX_MPS_SECONDS:
        raise CeilingExceededError(f"PART_B_MPS_CEILING_EXCEEDED:{elapsed:.2f}s>{PART_B_MAX_MPS_SECONDS}s")

    disk_bytes = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    if disk_bytes > PART_B_MAX_DISK_BYTES:
        raise CeilingExceededError(f"PART_B_DISK_CEILING_EXCEEDED:{disk_bytes}>{PART_B_MAX_DISK_BYTES}")

    return {
        "benchmark": "O18_PART_B_EG2_MRL_PROBE",
        "total_inputs": total_inputs,
        "elapsed_s": elapsed,
        "disk_bytes": disk_bytes,
        "vectors_768_path": str(npy_path),
        "parity_probes": parity_reports,
        "repeatability_controls": repeat_reports,
        "oracle_eval": oracle_eval,
        "ballet_efficacy_claimed": False,
        "power_status": "UNDERPOWERED_EXPLORATORY",
    }
