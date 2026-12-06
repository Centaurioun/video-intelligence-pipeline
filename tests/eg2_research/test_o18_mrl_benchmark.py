"""Offline unit tests for O18 Part A & core MRL primitives (zero torch/MPS)."""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pytest

_EXPERIMENTS_DIR = Path(__file__).resolve().parents[2] / "experiments"
if str(_EXPERIMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(_EXPERIMENTS_DIR))

from eg2_research.mrl_benchmark import (
    run_part_a_cpu_benchmark,
    truncate_and_renormalize,
    two_stage_shortlist_rerank,
)
from persistent_local_index.search import SampleMeta, exact_top_k_indexed


def test_mrl_benchmark_has_zero_torch_imports_at_import_time() -> None:
    assert "torch" not in sys.modules
    assert "transformers" not in sys.modules
    assert "sentence_transformers" not in sys.modules


@pytest.mark.parametrize("dim", [768, 512, 256, 128])
def test_truncate_and_renormalize_valid_1d_and_2d(dim: int) -> None:
    rng = np.random.default_rng(42)
    v1 = rng.standard_normal(768).astype(np.float32)
    out1 = truncate_and_renormalize(v1, dim)
    assert out1.shape == (dim,)
    assert out1.dtype == np.float32
    assert abs(float(np.linalg.norm(out1)) - 1.0) <= 1e-6

    v2 = rng.standard_normal((5, 768)).astype(np.float32)
    out2 = truncate_and_renormalize(v2, dim)
    assert out2.shape == (5, dim)
    assert out2.dtype == np.float32
    norms = np.linalg.norm(out2, axis=1)
    assert np.all(np.abs(norms - 1.0) <= 1e-6)


def test_truncate_and_renormalize_fail_closed_on_invalid_inputs() -> None:
    v = np.ones(768, dtype=np.float32)
    with pytest.raises(ValueError, match="UNSUPPORTED_MRL_DIM"):
        truncate_and_renormalize(v, 64)

    v_nan = v.copy()
    v_nan[0] = np.nan
    with pytest.raises(ValueError, match="VECTOR_NON_FINITE"):
        truncate_and_renormalize(v_nan, 256)

    v_inf = v.copy()
    v_inf[10] = np.inf
    with pytest.raises(ValueError, match="VECTOR_NON_FINITE"):
        truncate_and_renormalize(v_inf, 128)

    v_zero = np.zeros(768, dtype=np.float32)
    v_zero[600:] = 1.0  # leading 256 coords are all zero
    with pytest.raises(ValueError, match="VECTOR_NOT_UNIT_NORM"):
        truncate_and_renormalize(v_zero, 256)


def test_two_stage_shortlist_tie_cohort_inactive_expansion_and_pts_parity() -> None:
    # 6 rows:
    # - rows 0, 1, 2, 3 have identical Stage-1 256-D vectors (tie cohort at k_shortlist=2)
    # - row 0 is INACTIVE (active=False)
    # - rows 1 and 2 have equal 768-D scores and rational PTS 1/3 s == 2/6 s -> tie-break by row_id
    n = 6
    mat_768 = np.zeros((n, 768), dtype=np.float32)
    for i in range(4):
        mat_768[i, 0] = 1.0
    mat_768[1, 300] = 0.5
    mat_768[2, 300] = 0.5
    mat_768[3, 300] = 0.1
    mat_768[4, 1] = 1.0
    mat_768[5, 2] = 1.0
    mat_768 = truncate_and_renormalize(mat_768, 768)
    mat_256 = truncate_and_renormalize(mat_768, 256)

    q_768 = np.zeros(768, dtype=np.float32)
    q_768[0] = 1.0
    q_768[300] = 0.5
    q_768 = truncate_and_renormalize(q_768, 768)
    q_256 = truncate_and_renormalize(q_768, 256)

    active_mask = np.array([False, True, True, True, True, True], dtype=bool)
    sha = "c" * 64
    meta_map = {
        0: SampleMeta(0, sha, None, 10, 1, 10, "1.0s", None, active=False),
        1: SampleMeta(1, sha, None, 1, 1, 3, "0.333s", None, active=True),   # 1/3 s
        2: SampleMeta(2, sha, None, 2, 1, 6, "0.333s", None, active=True),   # 2/6 s == 1/3 s
        3: SampleMeta(3, sha, None, 5, 1, 10, "0.5s", None, active=True),
        4: SampleMeta(4, sha, None, 6, 1, 10, "0.6s", None, active=True),
        5: SampleMeta(5, sha, None, 7, 1, 10, "0.7s", None, active=True),
    }

    oracle = exact_top_k_indexed(mat_768, q_768, active_mask, lambda rids: {r: meta_map[r] for r in rids}, top_k=3)
    res = two_stage_shortlist_rerank(
        mat_256,
        mat_768,
        q_256,
        q_768,
        active_mask,
        lambda rids: {r: meta_map[r] for r in rids},
        top_k=3,
        k_shortlist=2,
        parent_768_generation_id="gen-768",
        stage1_parent_768_generation_id="gen-768",
    )
    assert [h.row_id for h in res.hits] == [h.row_id for h in oracle]
    assert [h.row_id for h in res.hits] == [1, 2, 3]
    # Tie cohort at Stage-1 included rows 1, 2, 3 (all tied on mat_256[:, 0] == 1.0)
    assert set(res.shortlist_rows) == {1, 2, 3}


def test_two_stage_shortlist_fail_closed_on_generation_or_row_mismatch() -> None:
    mat_256 = truncate_and_renormalize(np.ones((4, 768), dtype=np.float32), 256)
    mat_768 = truncate_and_renormalize(np.ones((4, 768), dtype=np.float32), 768)
    q256 = mat_256[0]
    q768 = mat_768[0]
    active = np.ones(4, dtype=bool)

    with pytest.raises(ValueError, match="PARENT_768_GENERATION_MISMATCH"):
        two_stage_shortlist_rerank(
            mat_256,
            mat_768,
            q256,
            q768,
            active,
            lambda rids: {},
            top_k=2,
            k_shortlist=2,
            parent_768_generation_id="gen-a",
            stage1_parent_768_generation_id="gen-b",
        )

    with pytest.raises(ValueError, match="ROW_COUNT_MISMATCH"):
        two_stage_shortlist_rerank(
            mat_256[:3],
            mat_768,
            q256,
            q768,
            active,
            lambda rids: {},
            top_k=2,
            k_shortlist=2,
        )


def test_part_a_small_scale_smoke_and_non_claim_flags(tmp_path: Path) -> None:
    report = run_part_a_cpu_benchmark(
        scales=(100,),
        k_shortlists=(20, 50),
        warm_queries=3,
        cold_opens=1,
        top_k=5,
        work_dir=tmp_path,
    )
    assert report["representation_quality_evidence"] is False
    assert report["synthetic_vector_infra_only"] is True
    assert report["eg2_mrl_recall_status"] == "NOT_OBSERVED"
    assert report["evidence_class"] is None
    assert "100" in report["scales"]
    arms = report["scales"]["100"]["arms"]
    assert "M0" in arms
    assert "M1_256" in arms
    assert "M2_256_20" in arms
