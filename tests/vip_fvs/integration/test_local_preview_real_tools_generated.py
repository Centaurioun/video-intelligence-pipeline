"""Adapter-bound lifecycle coverage with generated media and real local tools."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import copy
import subprocess

import pytest

from tests.vip_fvs.unit.test_review_bundle import payload
from vip_fvs.human_decision import create_human_decision
from vip_fvs.real_plan import build_real_edit_plan
from vip_fvs.review_bundle import ReviewBundle
from vip_fvs.local_preview import LocalPreviewAdapter, PreviewAuthorization, PreviewRefusal, tool_configuration_digest


FFMPEG = Path("/opt/homebrew/bin/ffmpeg")
FFPROBE = Path("/opt/homebrew/bin/ffprobe")


def _authorization(artifacts, source: Path, output_root: Path) -> PreviewAuthorization:
    source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    probe = {"sha256": hashlib.sha256(FFPROBE.read_bytes()).hexdigest()}
    ffmpeg = {"sha256": hashlib.sha256(FFMPEG.read_bytes()).hexdigest()}
    refinement = artifacts.plan.pinned_refinements[artifacts.mapping.source_refinement_id]
    return PreviewAuthorization(
        authorization_id="generated-adapter-real-tools-v1",
        policy_identity="local-generated-integration",
        scope="NON_PRODUCTION_PREVIEW",
        plan_digest=artifacts.plan.digest,
        source_revision_id=refinement["source_revision_id"],
        source_sha256=source_sha,
        placement_digest=hashlib.sha256(json.dumps(
            artifacts.placement.to_record(), sort_keys=True, separators=(",", ":")
        ).encode()).hexdigest(),
        mapping_digest=artifacts.mapping.record_digest,
        output_root=output_root,
        ffprobe_tool_digest=probe["sha256"],
        ffmpeg_tool_digest=ffmpeg["sha256"],
        tool_config_digest=tool_configuration_digest(probe, ffmpeg),
        expires_at="2099-01-01T00:00:00Z",
    )


@pytest.mark.skipif(not FFMPEG.is_file() or not FFPROBE.is_file(), reason="local ffmpeg/ffprobe unavailable")
def test_adapter_real_tools_generated_media_lifecycle(tmp_path: Path):
    """Exercise source probe, exact PTS cut, publication, cleanup, and rerun refusal."""
    source = tmp_path / "generated-decodable.mp4"
    subprocess.run(
        [str(FFMPEG), "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=160x90:rate=25",
         "-frames:v", "3", "-c:v", "mpeg4", "-g", "3", "-pix_fmt", "yuv420p",
         "-video_track_timescale", "1000", str(source)], check=True, capture_output=True,
    )
    source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    probe = tmp_path / "source-probe.json"
    probe.write_text(json.dumps({"source_bytes_sha256": source_sha, "stream_index": 0,
                                 "media_timescale": 1000, "pts_ticks": [0, 40, 80],
                                 "frames": [{"stream_index": 0, "best_effort_timestamp": str(v)}
                                            for v in (0, 40, 80)]},
                                sort_keys=True, separators=(",", ":")) + "\n")
    probe_digest = hashlib.sha256(probe.read_bytes()).hexdigest()
    refinement = json.loads((Path(tempfile.gettempdir()) / "vip-fvs-v3-plan-refinement.json").read_text())
    refinement.update({"refinement_id": "generated-real-tools-refinement",
                       "source_revision_id": "generated-real-tools-rev",
                       "source_content_digest": source_sha,
                       "source_probe_artifact_ref": str(probe), "source_probe_digest": probe_digest,
                       "stream_index": 0, "start_ticks": 40, "end_ticks": 80})
    refinement["validation_results"][-1].update({"source_bytes_sha256": source_sha,
                                                   "container_path": str(source),
                                                   "origin": {"kind": "named_bytes", "ref": str(source)},
                                                   "byte_authority": {"container_path": str(source),
                                                                       "measurement_artifact_path": None,
                                                                       "selected_stream_index": 0}})
    from gate3 import authority as gate3_authority
    refinement["evidence_digest"] = gate3_authority.evidence_digest(gate3_authority.RECORD_KIND_REFINEMENT, refinement)
    evidence = tmp_path / "source-refinement.json"
    evidence.write_text(json.dumps(refinement, sort_keys=True, separators=(",", ":")) + "\n")
    evidence_digest = refinement["evidence_digest"]
    raw = copy.deepcopy(payload())
    raw["source"].update({"source_sha256": source_sha, "source_byte_count": source.stat().st_size,
                           "source_revision_id": "generated-real-tools-rev", "probe_artifact_ref": str(probe),
                           "probe_digest": probe_digest, "timebase": {"num": 1, "den": 1000}})
    raw["refinement"].update({"refinement_id": "generated-real-tools-refinement",
                               "source_revision_id": "generated-real-tools-rev",
                               "evidence_artifact_ref": str(evidence), "evidence_digest": evidence_digest})
    bundle = ReviewBundle.create(raw, run_id="generated-real-tools-run", bundle_id="generated-real-tools-bundle",
                                 created_at="2026-09-21T12:00:00Z")
    decision = create_human_decision(bundle=bundle, decision_id="generated-real-tools-decision",
                                     principal_kind="human", principal_ref="human:test",
                                     decision_class="ACCEPT", rationale="Generated adapter lifecycle.", target_plan_revision=1)
    artifacts = build_real_edit_plan(bundle, decision, plan_id="generated-real-tools-plan", plan_revision=1)
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    output_root = tmp_path / "preview-output"
    authorization = _authorization(artifacts, source, output_root)

    preview = LocalPreviewAdapter().render_preview(
        artifacts, authorization=authorization, source_path=source,
        output_root=output_root, ffprobe_executable=FFPROBE,
        ffmpeg_executable=FFMPEG, producer_attempt_id="generated-real-tools-producer",
    )
    assert preview.output_path.is_file()
    assert preview.source_sha256_before == preview.source_sha256_after == before
    assert preview.source_start_pts == 40 and preview.source_end_pts == 80
    assert preview.output_bytes == preview.output_path.stat().st_size
    assert not list(output_root.glob(".*")), "private staging directory must be cleaned"

    probe = subprocess.run(
        [str(FFPROBE), "-v", "error", "-of", "json", "-show_streams", "-show_format", str(preview.output_path)],
        check=True, capture_output=True, text=True,
    )
    probe_payload = json.loads(probe.stdout)
    videos = [stream for stream in probe_payload["streams"] if stream.get("codec_type") == "video"]
    assert len(videos) == 1
    assert videos[0]["time_base"] == "1/1000"
    assert int(videos[0]["duration_ts"]) == 40

    with pytest.raises(PreviewRefusal, match="OUTPUT_EXISTS"):
        LocalPreviewAdapter().render_preview(
            artifacts, authorization=authorization, source_path=source,
            output_root=output_root, ffprobe_executable=FFPROBE,
            ffmpeg_executable=FFMPEG, producer_attempt_id="generated-real-tools-rerun",
        )
    assert preview.output_path.is_file()
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before
