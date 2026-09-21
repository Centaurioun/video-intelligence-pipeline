"""Local-only tests for the authorization-gated preview adapter.

The runner is an in-memory subprocess double: no ffmpeg, ffprobe, source media,
provider, network, or model is used by this test.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from tests.vip_fvs.unit.test_review_bundle import payload
from vip_fvs.human_decision import create_human_decision
from vip_fvs.local_preview import (LocalPreviewAdapter, PreviewAuthorization, PreviewRefusal,
                                    tool_configuration_digest)
from vip_fvs.real_plan import build_real_edit_plan
from vip_fvs.review_bundle import ReviewBundle


def _plan(monkeypatch):
    monkeypatch.setattr("gate3.refinement.is_binding_eligible", lambda record: True)
    bundle = ReviewBundle.create(payload(), run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")
    decision = create_human_decision(
        bundle=bundle, decision_id="decision-1", principal_kind="human", principal_ref="human:editor-1",
        decision_class="ACCEPT", rationale="Reviewed measured source interval.", target_plan_revision=1,
    )
    return build_real_edit_plan(bundle, decision, plan_id="plan-preview", plan_revision=1)


def _auth(artifacts, source: Path, output: Path) -> PreviewAuthorization:
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    probe_id = {"sha256": hashlib.sha256(b"probe-tool").hexdigest()}
    ffmpeg_id = {"sha256": hashlib.sha256(b"ffmpeg-tool").hexdigest()}
    return PreviewAuthorization(
        authorization_id="preview-auth-1", policy_identity="policy-preview-1",
        scope="NON_PRODUCTION_PREVIEW", plan_digest=artifacts.plan.digest,
        source_revision_id="rev-1", source_sha256=digest,
        placement_digest=hashlib.sha256(json.dumps(artifacts.placement.to_record(), sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        mapping_digest=artifacts.mapping.record_digest, output_root=output,
        ffprobe_tool_digest=probe_id["sha256"], ffmpeg_tool_digest=ffmpeg_id["sha256"],
        tool_config_digest=tool_configuration_digest(probe_id, ffmpeg_id),
        expires_at="2099-01-01T00:00:00Z",
    )


class Runner:
    def __init__(self):
        self.calls: list[list[str]] = []

    def __call__(self, argv, **kwargs):
        self.calls.append(list(argv))
        from subprocess import CompletedProcess
        if argv[0].endswith("ffprobe"):
            return CompletedProcess(argv, 0, stdout=json.dumps({"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}]}).encode(), stderr=b"")
        Path(argv[-1]).write_bytes(b"preview-bytes")
        return CompletedProcess(argv, 0, stdout=b"", stderr=b"")


def test_preview_uses_source_pts_and_publishes_hash_bound_nonproduction_artifact(monkeypatch, tmp_path: Path):
    artifacts = _plan(monkeypatch)
    source, output = tmp_path / "source.mp4", tmp_path / "previews"
    source.write_bytes(b"synthetic-source")
    ffprobe, ffmpeg = tmp_path / "ffprobe", tmp_path / "ffmpeg"
    ffprobe.write_bytes(b"probe-tool"); ffmpeg.write_bytes(b"ffmpeg-tool")
    runner = Runner()
    artifact = LocalPreviewAdapter(runner=runner).render_preview(
        artifacts, authorization=_auth(artifacts, source, output), source_path=source,
        output_root=output, ffprobe_executable=ffprobe, ffmpeg_executable=ffmpeg,
    )
    assert artifact.output_path.is_file()
    assert artifact.output_bytes == len(b"preview-bytes")
    assert artifact.source_sha256_before == artifact.source_sha256_after
    assert artifact.source_start_pts == 40 and artifact.source_end_pts == 80
    assert artifact.production_eligible is False and artifact.export_eligible is False
    assert artifact.mapping_state == "NOT_OBSERVED"
    assert len(runner.calls) == 3
    ffmpeg_call = runner.calls[1]
    assert "-ss" in ffmpeg_call and "40/1000" in ffmpeg_call
    assert "-to" in ffmpeg_call and "80/1000" in ffmpeg_call
    assert "-filter_complex" not in ffmpeg_call


def test_missing_or_stale_authorization_refuses_before_subprocess(monkeypatch, tmp_path: Path):
    artifacts = _plan(monkeypatch)
    source, output = tmp_path / "source.mp4", tmp_path / "previews"
    source.write_bytes(b"synthetic-source")
    ffprobe, ffmpeg = tmp_path / "ffprobe", tmp_path / "ffmpeg"
    ffprobe.write_bytes(b"probe-tool"); ffmpeg.write_bytes(b"ffmpeg-tool")
    runner = Runner()
    with pytest.raises(PreviewRefusal, match="STALE"):
        LocalPreviewAdapter(runner=runner).render_preview(
            artifacts, authorization=PreviewAuthorization(
                authorization_id="preview-auth-1", policy_identity="policy-preview-1",
                scope="NON_PRODUCTION_PREVIEW", plan_digest="0" * 64,
                source_revision_id="rev-1", source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                placement_digest="0" * 64, mapping_digest="0" * 64, output_root=output,
                ffprobe_tool_digest="0" * 64, ffmpeg_tool_digest="0" * 64, tool_config_digest="0" * 64,
                expires_at="2099-01-01T00:00:00Z",
            ), source_path=source, output_root=output, ffprobe_executable=ffprobe,
            ffmpeg_executable=ffmpeg,
        )
    assert runner.calls == []


def test_expired_authorization_refuses_before_source_probe(monkeypatch, tmp_path: Path):
    artifacts = _plan(monkeypatch)
    source, output = tmp_path / "source.mp4", tmp_path / "previews"
    source.write_bytes(b"synthetic-source")
    ffprobe, ffmpeg = tmp_path / "ffprobe", tmp_path / "ffmpeg"
    ffprobe.write_bytes(b"probe-tool"); ffmpeg.write_bytes(b"ffmpeg-tool")
    runner = Runner()
    auth = _auth(artifacts, source, output)
    expired = PreviewAuthorization(**{**auth.__dict__, "expires_at": "2000-01-01T00:00:00Z", "record_digest": ""})
    with pytest.raises(PreviewRefusal, match="STALE"):
        LocalPreviewAdapter(runner=runner).render_preview(
            artifacts, authorization=expired, source_path=source, output_root=output,
            ffprobe_executable=ffprobe, ffmpeg_executable=ffmpeg,
        )
    assert runner.calls == []
