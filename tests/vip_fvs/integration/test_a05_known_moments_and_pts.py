"""Milestone 5 (Task A05) Integration Test Suite: Known Moments, Temporal Identity,
Attributable Source PTS, Vector Storage Geometry, and Fail-Closed Refusals.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

COMMITTED_INDEX_ROOT = Path(
    "/Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/index"
)
COMMITTED_GEN_ID = "83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee"
COMMITTED_GEN_DIR = COMMITTED_INDEX_ROOT / "generations" / COMMITTED_GEN_ID
PILOT_AUTH_PATH = Path("docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json")


def test_committed_index_geometric_and_temporal_consistency() -> None:
    """Verify that committed generation satisfies geometric invariants, exact vector byte count,
    unit L2 normalization, non-negative non-decreasing integer PTS, and exact pts_time == pts / 600.
    """
    db_path = COMMITTED_GEN_DIR / "index.sqlite"
    vec_path = COMMITTED_GEN_DIR / "vectors.f32"

    assert db_path.is_file(), f"Database not found at {db_path}"
    assert vec_path.is_file(), f"Vector file not found at {vec_path}"

    conn = sqlite3.connect(str(db_path))
    try:
        row = conn.execute(
            "SELECT singleton, generation_id, schema_version, space_id, "
            "sampling_policy_id, committed_row_count, committed_vector_bytes "
            "FROM generation_state WHERE singleton=1"
        ).fetchone()
        assert row is not None, "Missing generation_state record"
        (
            singleton,
            generation_id,
            schema_version,
            space_id,
            sampling_policy_id,
            committed_row_count,
            committed_vector_bytes,
        ) = row

        assert singleton == 1
        assert generation_id == COMMITTED_GEN_ID
        assert schema_version == 1
        assert space_id == "30d4979b100c6aca2251b37bca9e535bb854a1ab1cc586586f73b44f12e81cf3"
        assert sampling_policy_id == "coarse-pts-4.5s"
        assert committed_row_count == 59
        assert committed_vector_bytes == 181248 == 59 * 768 * 4

        actual_vec_bytes = os.path.getsize(vec_path)
        assert actual_vec_bytes == 181248
        assert actual_vec_bytes == committed_vector_bytes

        # Verify samples table
        samples = conn.execute(
            "SELECT row_id, pts, pts_time, timebase_num, timebase_den, timestamp_human, active "
            "FROM samples ORDER BY row_id ASC"
        ).fetchall()
        assert len(samples) == 59

        prev_pts = -1
        for sample in samples:
            row_id, pts, pts_time, timebase_num, timebase_den, timestamp_human, active = sample
            assert active == 1
            assert timebase_num == 1
            assert timebase_den == 600
            assert isinstance(pts, int)
            assert pts >= 0
            assert pts >= prev_pts, f"PTS not non-decreasing at row {row_id}: {pts} < {prev_pts}"
            prev_pts = pts
            assert (
                abs(pts_time - (pts / 600.0)) < 1e-5
            ), f"pts_time mismatch at row {row_id}: {pts_time} vs {pts / 600.0}"

            # Verify timestamp_human format and calculation
            expected_total_ms = round((pts / 600.0) * 1000)
            exp_s, exp_ms = divmod(expected_total_ms, 1000)
            exp_m, exp_s = divmod(exp_s, 60)
            exp_h, exp_m = divmod(exp_m, 60)
            expected_human = f"{exp_h:02d}:{exp_m:02d}:{exp_s:02d}.{exp_ms:03d}"
            assert timestamp_human == expected_human, (
                f"Human timestamp mismatch at row {row_id}: {timestamp_human} != {expected_human}"
            )

        # Verify vector binary matrix
        vecs = np.fromfile(str(vec_path), dtype=np.float32).reshape(-1, 768)
        assert vecs.shape == (59, 768)
        assert not np.isnan(vecs).any(), "NaN found in vectors"
        assert not np.isinf(vecs).any(), "Inf found in vectors"
        norms = np.linalg.norm(vecs, axis=1)
        assert np.allclose(
            norms, 1.0, atol=1e-5
        ), f"Vector L2 norms not within 1.0 +- 1e-5: min={norms.min()}, max={norms.max()}"
    finally:
        conn.close()


def test_query_local_predeclared_queries_point_predictions() -> None:
    """Execute query-local for predeclared queries Q1 and Q2 against the committed index.
    Validate that returned hits contain exact integer PTS, timebase 1/600, human timestamp matching
    pts / 600, and confirm instantaneous POINT semantics (no interval or range cut fields).
    """
    assert COMMITTED_INDEX_ROOT.is_dir(), f"Index root missing: {COMMITTED_INDEX_ROOT}"
    assert PILOT_AUTH_PATH.is_file(), f"Pilot auth file missing: {PILOT_AUTH_PATH}"

    queries = [
        "a line of ballet students standing in a dance studio",
        "close up of classical dancers practicing at the barre",
    ]

    for query in queries:
        cmd = [
            sys.executable,
            "-m",
            "vip_fvs.cli",
            "query-local",
            "--index-root",
            str(COMMITTED_INDEX_ROOT),
            "--pilot-authorization",
            str(PILOT_AUTH_PATH),
            "--device",
            "mps",
            "--query",
            query,
            "--top-k",
            "5",
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 0, f"query-local failed for query '{query}': {result.stderr}"

        # Parse JSON output from stdout
        lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
        json_line = next((line for line in lines if line.startswith("{") and line.endswith("}")), None)
        assert json_line is not None, f"No JSON output found in stdout: {result.stdout}"
        payload = json.loads(json_line)

        assert payload["generation_id"] == COMMITTED_GEN_ID
        assert payload["space_id"] == "30d4979b100c6aca2251b37bca9e535bb854a1ab1cc586586f73b44f12e81cf3"
        hits = payload["hits"]
        assert len(hits) == 5

        for hit in hits:
            # Confirm required point prediction fields
            assert "pts" in hit
            assert isinstance(hit["pts"], int)
            assert hit["pts"] >= 0
            assert hit["timebase_num"] == 1
            assert hit["timebase_den"] == 600

            # Derive and check human timestamp
            pts_time = hit["pts"] / 600.0
            expected_total_ms = round(pts_time * 1000)
            exp_s, exp_ms = divmod(expected_total_ms, 1000)
            exp_m, exp_s = divmod(exp_s, 60)
            exp_h, exp_m = divmod(exp_m, 60)
            expected_human = f"{exp_h:02d}:{exp_m:02d}:{exp_s:02d}.{exp_ms:03d}"
            assert hit["timestamp_human"] == expected_human

            # Confirm true instantaneous POINT semantics (no interval / duration / cut range fields)
            assert "interval_start_seconds" not in hit
            assert "interval_end_seconds" not in hit
            assert "start_pts" not in hit
            assert "end_pts" not in hit
            assert "duration_seconds" not in hit

            # Thumbnail status check
            assert hit["thumbnail_status"] == "PRESENT"
            assert (COMMITTED_GEN_DIR / hit["thumbnail_path"]).is_file()


def test_query_local_refusals_fail_closed(tmp_path: Path) -> None:
    """Test that query-local refuses and fails closed on revoked authorization, expired
    authorization, missing stage, and mismatched index root (all exit code 1 with structured JSON error).
    """
    base_auth = json.loads(PILOT_AUTH_PATH.read_text(encoding="utf-8"))

    def write_auth_variant(mutator: Any) -> Path:
        data = dict(base_auth)
        mutator(data)
        body = dict(data)
        body.pop("record_digest", None)
        data["record_digest"] = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        ).hexdigest()
        auth_file = tmp_path / f"auth_{len(list(tmp_path.glob('*.json')))}.json"
        auth_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return auth_file

    def run_query(auth_file: Path, index_root: Path = COMMITTED_INDEX_ROOT) -> subprocess.CompletedProcess[str]:
        cmd = [
            sys.executable,
            "-m",
            "vip_fvs.cli",
            "query-local",
            "--index-root",
            str(index_root),
            "--pilot-authorization",
            str(auth_file),
            "--device",
            "mps",
            "--query",
            "ballet dancers",
            "--top-k",
            "5",
        ]
        return subprocess.run(cmd, capture_output=True, text=True)

    # 1. Revoked authorization
    revoked_auth = write_auth_variant(lambda d: d.update({"revoked": True}))
    res_revoked = run_query(revoked_auth)
    assert res_revoked.returncode == 1
    err_revoked = json.loads(res_revoked.stdout.strip())
    assert err_revoked["command"] == "query-local"
    assert err_revoked["error_code"] == "PRODUCT_COMMAND_FAILED"
    assert "PILOT_AUTHORIZATION_REVOKED" in err_revoked["error"]

    # 2. Expired authorization
    expired_auth = write_auth_variant(lambda d: d.update({"expires_at": "2020-01-01T00:00:00Z"}))
    res_expired = run_query(expired_auth)
    assert res_expired.returncode == 1
    err_expired = json.loads(res_expired.stdout.strip())
    assert err_expired["command"] == "query-local"
    assert err_expired["error_code"] == "PRODUCT_COMMAND_FAILED"
    assert "PILOT_AUTHORIZATION_EXPIRED" in err_expired["error"]

    # 3. Missing stage (missing 'query' stage)
    missing_stage_auth = write_auth_variant(lambda d: d.update({"allowed_stages": ["decode", "embed", "index"]}))
    res_missing_stage = run_query(missing_stage_auth)
    assert res_missing_stage.returncode == 1
    err_missing_stage = json.loads(res_missing_stage.stdout.strip())
    assert err_missing_stage["command"] == "query-local"
    assert err_missing_stage["error_code"] == "PRODUCT_COMMAND_FAILED"
    assert "PILOT_AUTHORIZATION_OPERATION_SCOPE_MISMATCH" in err_missing_stage["error"]

    # 4. Mismatched index root
    valid_auth = PILOT_AUTH_PATH
    mismatched_index = tmp_path / "mismatched_index_root"
    mismatched_index.mkdir(parents=True, exist_ok=True)
    res_mismatch = run_query(valid_auth, index_root=mismatched_index)
    assert res_mismatch.returncode == 1
    err_mismatch = json.loads(res_mismatch.stdout.strip())
    assert err_mismatch["command"] == "query-local"
    assert err_mismatch["error_code"] == "PRODUCT_COMMAND_FAILED"
    assert "PILOT_AUTHORIZATION_INDEX_ROOT_MISMATCH" in err_mismatch["error"]
