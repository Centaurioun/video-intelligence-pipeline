"""Direct unit tests for shared ordered-video serving and public projection."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from vip_fvs.local_semantic import (
    SyntheticEG2Profile,
    resolve_synthetic_eg2_runtime,
)
from vip_fvs.public_projection import json_safe_value
from vip_fvs.video_serving import search_admitted_video


_VALID_SHA256 = "a" * 64
_VALID_UUID4 = "12345678-1234-4123-8123-123456789abc"
_PROFILE = SyntheticEG2Profile(
    profile_id="vip07-query-video-synthetic-v1",
    model_identity="vip07-query-video-model-synthetic-v1",
    processor_identity="vip07-query-video-processor-synthetic-v1",
    encoder_contract_id="vip07-query-video-encoder-contract-v1",
    preprocessing_id="vip07-query-video-preprocessing-v1",
    dimension=768,
    normalization_tolerance=1e-6,
    runtime_identity="vip07-query-video-runtime-v1",
)


def _make_runtime(*, text_encoder=None):
    return resolve_synthetic_eg2_runtime(
        profile=_PROFILE,
        text_encoder=text_encoder or (lambda texts: [[1.0, 0.0] for _ in texts]),
        video_encoder=lambda windows: [[1.0, 0.0] for _ in windows],
    )


def test_w1_r01_shared_serving_imports_independently_of_cli():
    repo_root = Path(__file__).resolve().parents[3]
    env = dict(os.environ, PYTHONPATH=f"{repo_root / 'src'}:{repo_root / 'experiments'}:{repo_root / 'scripts'}")
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys, vip_fvs.video_serving, vip_fvs.public_projection; "
                "assert 'vip_fvs.cli' not in sys.modules, 'vip_fvs.cli must not be imported'"
            ),
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout


def test_w1_f01_cli_json_safe_value_uses_single_shared_implementation():
    import vip_fvs.cli as cli

    assert cli._json_safe_value is json_safe_value


def test_w1_r02_direct_shared_service_refuses_non_directory_index_root(tmp_path):
    file_root = tmp_path / "not_a_dir"
    file_root.write_text("file", encoding="utf-8")
    runtime = _make_runtime()

    with pytest.raises(ValueError, match="INDEX_ROOT_NOT_DIRECTORY"):
        search_admitted_video(
            index_root=file_root,
            generation_id=_VALID_SHA256,
            revision_id=_VALID_UUID4,
            admission_receipt_sha256=_VALID_SHA256,
            runtime=runtime,
            query="a dancer turns",
        )


def test_w1_r02_direct_shared_service_refuses_nul_byte_index_root():
    runtime = _make_runtime()

    with pytest.raises(ValueError, match="INDEX_ROOT_PATH_NUL_REFUSED"):
        search_admitted_video(
            index_root=Path("/tmp/bad\x00root"),
            generation_id=_VALID_SHA256,
            revision_id=_VALID_UUID4,
            admission_receipt_sha256=_VALID_SHA256,
            runtime=runtime,
            query="a dancer turns",
        )


def test_w1_r03_direct_shared_service_refuses_symlink_index_root(tmp_path):
    real_dir = tmp_path / "real_dir"
    real_dir.mkdir()
    symlink_root = tmp_path / "symlink_root"
    symlink_root.symlink_to(real_dir)
    runtime = _make_runtime()

    with pytest.raises(ValueError, match="INDEX_ROOT_SYMLINK_REFUSED"):
        search_admitted_video(
            index_root=symlink_root,
            generation_id=_VALID_SHA256,
            revision_id=_VALID_UUID4,
            admission_receipt_sha256=_VALID_SHA256,
            runtime=runtime,
            query="a dancer turns",
        )


def test_w1_r04_invalid_root_refused_before_ranking_or_embedding(monkeypatch, tmp_path):
    import vip_fvs.video_retrieval as video_retrieval

    file_root = tmp_path / "not_a_dir"
    file_root.write_text("file", encoding="utf-8")

    embed_calls = []
    runtime = _make_runtime(
        text_encoder=lambda texts: (
            embed_calls.append(tuple(texts))
            or (_ for _ in ()).throw(AssertionError("embedding must not run"))
        )
    )
    monkeypatch.setattr(
        video_retrieval,
        "rank_admitted_video_windows",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("ranking must not run")
        ),
    )

    with pytest.raises(ValueError, match="INDEX_ROOT_NOT_DIRECTORY"):
        search_admitted_video(
            index_root=file_root,
            generation_id=_VALID_SHA256,
            revision_id=_VALID_UUID4,
            admission_receipt_sha256=_VALID_SHA256,
            runtime=runtime,
            query="a dancer turns",
        )
    assert embed_calls == []


def test_w1_r05_shared_public_projection_preserves_refusal_behavior():
    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"source_time_policy_id": "relative\\private-policy.txt"})

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"unexpected_field": "ok"})

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"source_sha256": "not-a-sha256"})

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"authorization_ref": "real-authorization-1"})

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"schema_id": "unknown.schema.v1"})

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"evidence_scope": "unbounded"})

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"pts": "100"})

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"occurrence_id": None})

    assert json_safe_value({
        "occurrence_id": "occ-1",
        "source_sha256": _VALID_SHA256,
        "decoded_input_sha256": None,
        "pts": 1200,
        "authorization_ref": "synthetic-authorization-001",
        "schema_id": "vip07.video-policy.v1",
        "evidence_scope": "forward_bound",
    }) == {
        "occurrence_id": "occ-1",
        "source_sha256": _VALID_SHA256,
        "decoded_input_sha256": None,
        "pts": 1200,
        "authorization_ref": "synthetic-authorization-001",
        "schema_id": "vip07.video-policy.v1",
        "evidence_scope": "forward_bound",
    }
