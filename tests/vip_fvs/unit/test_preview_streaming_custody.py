"""Unit and adversarial tests for streaming local-preview custody.

All tests are strictly synthetic: no real media, model downloads, or Gate-3
execution occur here.
"""
from __future__ import annotations

import copy
import hashlib
import inspect
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import NamedTuple

import pytest

from gate3.authority import RECORD_KIND_REFINEMENT
from gate3.authority import evidence_digest as refinement_evidence_digest
from gate3.fixturegen import build_mp4
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from tests.vip_fvs.unit.test_local_preview import Runner, _auth, _plan
from tests.vip_fvs.unit.test_real_plan import _accept
from tests.vip_fvs.unit.test_real_source_temporal_authority import (
    _identity_for_measured_request,
)
from tests.vip_fvs.unit.test_review_bundle import payload as _review_bundle_payload
from vip_fvs.human_decision import create_human_decision
from vip_fvs.local_preview import (
    LocalPreviewAdapter,
    PreviewAuthorization,
    PreviewRefusal,
    PreviewSourcePin,
    canonical_digest,
    composition_digest,
    placement_set_digest,
    source_set_digest,
    tool_configuration_digest,
)
from vip_fvs.real_plan import (
    RealPlanSelection,
    build_real_edit_plan_from_selections,
    build_real_edit_plan_from_selections_with_lineage,
    rebind_real_plan_selections,
)
from vip_fvs.real_source_service import _source_sha
from vip_fvs.review_bundle import ReviewBundle


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _make_single_preview_fixture(monkeypatch, tmp_path: Path):
    artifacts = _plan(monkeypatch)
    source = tmp_path / "source.mp4"
    output = tmp_path / "previews"
    fixture_path = Path(tempfile.gettempdir()) / "vip-fvs-v3-plan-fixture.mp4"
    source.write_bytes(fixture_path.read_bytes())
    ffprobe = tmp_path / "ffprobe"
    ffmpeg = tmp_path / "ffmpeg"
    ffprobe.write_bytes(b"probe-tool")
    ffmpeg.write_bytes(b"ffmpeg-tool")
    authorization = _auth(artifacts, source, output)
    return artifacts, source, output, ffprobe, ffmpeg, authorization


class _ClipFixture(NamedTuple):
    source: Path
    source_bytes: bytes
    source_sha: str
    probe_path: Path
    probe_digest: str


def _write_clip_and_probe(tmp_path: Path, label: str) -> _ClipFixture:
    source = tmp_path / f"{label}.mp4"
    deltas = (40, 40, 40) if label == "clip-a" else (40, 40, 40, 40)
    source_bytes = build_mp4(media_timescale=1000, sample_deltas=deltas)
    source.write_bytes(source_bytes)
    source_sha = _sha256_bytes(source_bytes)
    probe_payload = {
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "frames": [
            {"stream_index": 0, "best_effort_timestamp": "0"},
            {"stream_index": 0, "best_effort_timestamp": "40"},
            {"stream_index": 0, "best_effort_timestamp": "80"},
        ],
    }
    probe_bytes = (
        json.dumps(probe_payload, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("utf-8")
    probe_path = tmp_path / f"{label}-probe.json"
    probe_path.write_bytes(probe_bytes)
    return _ClipFixture(source, source_bytes, source_sha, probe_path, _sha256_bytes(probe_bytes))


def _write_refinement_evidence(
    tmp_path: Path, label: str, revision_id: str, clip: _ClipFixture,
) -> tuple[dict, Path]:
    request_identity = _identity_for_measured_request(
        {},
        source_revision_id=revision_id,
        source_locator=str(clip.source.resolve()),
        source_digest=clip.source_sha,
        stream_index=0,
        start_pts=40,
        end_pts=80,
    )
    refinement = refine(
        PtsTable(TimeBase(1, 1000), (0, 40, 80)),
        (40, 80),
        attempt_id=request_identity["producer_attempt_id"],
        tool_identity={"tool": "synthetic-stream-fixture"},
        time_domain="source_pts",
        precision="source-pts",
        source_revision_id=revision_id,
        source_content_digest=clip.source_sha,
        stream_index=0,
        container_path=str(clip.source),
        request_identity=request_identity,
    )
    refinement["source_probe_artifact_ref"] = str(clip.probe_path)
    refinement["source_probe_digest"] = clip.probe_digest
    refinement["evidence_digest"] = refinement_evidence_digest(RECORD_KIND_REFINEMENT, refinement)
    evidence_path = tmp_path / f"{label}-refinement.json"
    evidence_path.write_text(
        json.dumps(refinement, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8",
    )
    return refinement, evidence_path


def _make_synthetic_selection(
    tmp_path: Path, label: str, revision_id: str, *, target_revision: int,
) -> tuple[RealPlanSelection, Path]:
    clip = _write_clip_and_probe(tmp_path, label)
    refinement, evidence_path = _write_refinement_evidence(tmp_path, label, revision_id, clip)
    raw = copy.deepcopy(_review_bundle_payload())
    raw["source"].update({
        "source_sha256": clip.source_sha,
        "source_byte_count": len(clip.source_bytes),
        "source_revision_id": revision_id,
        "probe_artifact_ref": str(clip.probe_path),
        "probe_digest": clip.probe_digest,
        "timebase": {"num": 1, "den": 1000},
    })
    raw["generation"]["attempt_id"] = refinement["attempt_id"]
    raw["refinement"].update({
        "refinement_id": refinement["refinement_id"],
        "source_revision_id": revision_id,
        "selected_stream_index": 0,
        "source_pts_interval": {
            "start": 40,
            "end": 80,
            "time_domain": "source_pts",
            "endpoint_semantics": "half_open",
        },
        "timebase": {"num": 1, "den": 1000},
        "attempt_id": refinement["attempt_id"],
        "evidence_artifact_ref": str(evidence_path),
        "evidence_digest": refinement["evidence_digest"],
    })
    bundle = ReviewBundle.create(
        raw, run_id=f"{label}-run", bundle_id=f"{label}-bundle", created_at="2026-10-06T12:00:00Z",
    )
    decision = create_human_decision(
        bundle=bundle,
        decision_id=f"{label}-decision",
        principal_kind="human",
        principal_ref="human:test",
        decision_class="ACCEPT",
        rationale="Synthetic multi-clip preview test.",
        target_plan_revision=target_revision,
    )
    return RealPlanSelection(bundle, decision), clip.source


def _build_multi_composition(artifacts, checked, pins) -> list[dict]:
    composition = []
    for idx, (placement, mapping, pin) in enumerate(zip(artifacts.placements, artifacts.mappings, pins)):
        ref = artifacts.plan.pinned_refinements[mapping.source_refinement_id]
        interval = ref["source_pts_interval"]
        composition.append({
            "order_index": idx,
            "placement_id": placement.placement_id,
            "placement_digest": canonical_digest(placement.to_record()),
            "mapping_digest": mapping.record_digest,
            "source_revision_id": pin.source_revision_id,
            "source_sha256": pin.source_sha256,
            "stream_index": ref["selected_stream_index"],
            "source_timebase": dict(ref["timebase"]),
            "source_pts_start": interval["start"],
            "source_pts_end_exclusive": interval["end"],
            "timeline_start_ticks": placement.timeline_start_ticks,
            "timeline_end_ticks": placement.timeline_end_ticks,
        })
    return composition


def _build_multi_authorization(artifacts, checked, source_paths, output_root: Path) -> PreviewAuthorization:
    placement_records = tuple(
        {
            "order_index": i,
            "placement_digest": canonical_digest(p.to_record()),
            "mapping_digest": m.record_digest,
        }
        for i, (p, m) in enumerate(zip(artifacts.placements, artifacts.mappings))
    )
    pins = tuple(
        PreviewSourcePin(
            s.bundle.payload["source"]["source_revision_id"],
            _sha256_bytes(source_paths[s.bundle.payload["source"]["source_revision_id"]].read_bytes()),
            source_paths[s.bundle.payload["source"]["source_revision_id"]].stat().st_size,
        )
        for s in checked
    )
    probe_id = {"sha256": _sha256_bytes(b"probe-tool")}
    ffmpeg_id = {"sha256": _sha256_bytes(b"ffmpeg-tool")}
    first_domain = artifacts.placements[0].timeline_domain
    domain = {
        "domain_id": first_domain.domain_id,
        "time_base": {"num": first_domain.time_base.num, "den": first_domain.time_base.den},
    }
    return PreviewAuthorization.create(
        authorization_id="multi-auth-stream-test",
        policy_identity="policy-multi-stream",
        scope="NON_PRODUCTION_PREVIEW",
        plan_digest=artifacts.plan.digest,
        source_revision_id="",
        source_sha256="",
        placement_digest="",
        mapping_digest="",
        output_root=output_root,
        ffprobe_tool_digest=probe_id["sha256"],
        ffmpeg_tool_digest=ffmpeg_id["sha256"],
        tool_config_digest=tool_configuration_digest(probe_id, ffmpeg_id, multi_placement=True),
        expires_at="2099-01-01T00:00:00Z",
        schema_version="v2",
        placement_set_digest=placement_set_digest(artifacts.plan.digest, placement_records),
        source_set_digest=source_set_digest(pins),
        ordered_source_pins=pins,
        composition_digest=composition_digest(
            artifacts.plan.digest, domain, _build_multi_composition(artifacts, checked, pins),
        ),
        review_bundle_record_digests=tuple(s.bundle.record_digest for s in checked),
        review_bundle_dependency_digests=tuple(s.bundle.dependency_digest for s in checked),
        human_decision_digests=tuple(s.decision.record_digest for s in checked),
    )


def _make_multi_preview_fixture(tmp_path: Path):
    first, source_a = _make_synthetic_selection(tmp_path, "clip-a", "rev-clip-a", target_revision=2)
    second, source_b = _make_synthetic_selection(tmp_path, "clip-b", "rev-clip-b", target_revision=2)
    prior = build_real_edit_plan_from_selections(
        [RealPlanSelection(first.bundle, _accept(first.bundle, decision_id="prior-dec"))],
        plan_id="multi-stream-plan",
        plan_revision=1,
    )
    selections = (
        RealPlanSelection(first.bundle, first.decision, timeline_start_ticks=0),
        RealPlanSelection(second.bundle, second.decision, timeline_start_ticks=40),
    )
    artifacts = build_real_edit_plan_from_selections_with_lineage(
        selections, plan_id="multi-stream-plan", plan_revision=2, prior_revision=prior.plan,
    )
    source_paths = {"rev-clip-a": source_a, "rev-clip-b": source_b}
    output_root = (tmp_path / "multi-previews").resolve()
    ffprobe = tmp_path / "ffprobe"
    ffmpeg = tmp_path / "ffmpeg"
    ffprobe.write_bytes(b"probe-tool")
    ffmpeg.write_bytes(b"ffmpeg-tool")
    checked = rebind_real_plan_selections(artifacts, selections)
    authorization = _build_multi_authorization(artifacts, checked, source_paths, output_root)
    return artifacts, selections, source_paths, output_root, ffprobe, ffmpeg, authorization


def _mutate_same_size_flip(target: Path, original: bytes, _decoy: Path, _tmp: Path) -> None:
    flipped = bytearray(original)
    flipped[0] ^= 0xFF
    target.write_bytes(bytes(flipped))


def _mutate_truncate(target: Path, original: bytes, _decoy: Path, _tmp: Path) -> None:
    target.write_bytes(original[:-1])


def _mutate_inode_swap(target: Path, original: bytes, _decoy: Path, tmp_path: Path) -> None:
    replacement = tmp_path / f"replacement-{target.name}"
    replacement.write_bytes(original)
    os.replace(replacement, target)


def _mutate_symlink_swap(target: Path, _original: bytes, decoy: Path, _tmp: Path) -> None:
    target.unlink()
    target.symlink_to(decoy)


_MUTATORS = {
    "same_size_flip": _mutate_same_size_flip,
    "truncate": _mutate_truncate,
    "inode_swap": _mutate_inode_swap,
    "symlink_swap": _mutate_symlink_swap,
}


class _MultiPreviewRunner:
    def __init__(self, *, on_ffmpeg_concat=None) -> None:
        self.calls: list[list[str]] = []
        self._on_ffmpeg_concat = on_ffmpeg_concat

    def __call__(self, argv, **kwargs):
        self.calls.append(list(argv))
        if argv[0].endswith("ffprobe"):
            duration = 80 if argv[-1].endswith("render.mp4") else 120
            payload = {
                "streams": [
                    {"index": 0, "codec_type": "video", "time_base": "1/1000", "duration_ts": duration},
                ],
            }
            return subprocess.CompletedProcess(argv, 0, stdout=json.dumps(payload).encode(), stderr=b"")
        Path(argv[-1]).write_bytes(b"multi-preview-segment-or-output")
        if argv[-1].endswith("render.mp4") and self._on_ffmpeg_concat is not None:
            self._on_ffmpeg_concat()
        return subprocess.CompletedProcess(argv, 0, stdout=b"", stderr=b"")


class _MutatingSingleRunner(Runner):
    def __init__(self, on_ffmpeg) -> None:
        super().__init__()
        self._on_ffmpeg = on_ffmpeg

    def __call__(self, argv, **kwargs):
        result = super().__call__(argv, **kwargs)
        if argv[0].endswith("ffmpeg"):
            self._on_ffmpeg()
        return result


def test_render_preview_never_calls_read_bytes(monkeypatch, tmp_path: Path):
    artifacts, source, output, ffprobe, ffmpeg, authorization = _make_single_preview_fixture(
        monkeypatch, tmp_path,
    )

    def forbidden_read_bytes(self):
        raise AssertionError(f"Path.read_bytes() must not be called during preview render: {self}")

    monkeypatch.setattr(Path, "read_bytes", forbidden_read_bytes)
    artifact = LocalPreviewAdapter(runner=Runner()).render_preview(
        artifacts,
        authorization=authorization,
        source_path=source,
        output_root=output,
        ffprobe_executable=ffprobe,
        ffmpeg_executable=ffmpeg,
    )
    assert artifact.output_path.is_file()
    assert artifact.output_sha256 == _sha256_bytes(b"preview-bytes")


def test_multi_placement_preview_never_calls_read_bytes(monkeypatch, tmp_path: Path):
    artifacts, selections, source_paths, output_root, ffprobe, ffmpeg, authorization = (
        _make_multi_preview_fixture(tmp_path)
    )
    real_read_bytes = Path.read_bytes

    def guarded_read_bytes(self):
        caller = inspect.currentframe().f_back
        if caller is not None and Path(caller.f_code.co_filename).name == "local_preview.py":
            raise AssertionError(
                f"local_preview.py must not call Path.read_bytes() during multi preview: {self}",
            )
        return real_read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", guarded_read_bytes)
    artifact = LocalPreviewAdapter(runner=_MultiPreviewRunner()).render_plan_preview(
        artifacts,
        authorization=authorization,
        source_paths=source_paths,
        selections=selections,
        output_root=output_root,
        ffprobe_executable=ffprobe,
        ffmpeg_executable=ffmpeg,
    )
    assert artifact.output_path.is_file()
    assert artifact.schema_version == "v2"
    assert artifact.output_sha256 == _sha256_bytes(b"multi-preview-segment-or-output")


@pytest.mark.parametrize("mutation", ["same_size_flip", "truncate", "inode_swap", "symlink_swap"])
def test_render_preview_post_render_mutation_fails_closed_without_publishing(
    monkeypatch, tmp_path: Path, mutation: str,
):
    artifacts, source, output, ffprobe, ffmpeg, authorization = _make_single_preview_fixture(
        monkeypatch, tmp_path,
    )
    original_bytes = source.read_bytes()
    decoy = tmp_path / "decoy-identical.mp4"
    decoy.write_bytes(original_bytes)
    runner = _MutatingSingleRunner(
        lambda: _MUTATORS[mutation](source, original_bytes, decoy, tmp_path),
    )

    with pytest.raises(PreviewRefusal, match="SOURCE_DIGEST_MISMATCH"):
        LocalPreviewAdapter(runner=runner).render_preview(
            artifacts,
            authorization=authorization,
            source_path=source,
            output_root=output,
            ffprobe_executable=ffprobe,
            ffmpeg_executable=ffmpeg,
        )
    assert not any(output.glob("*.preview.mp4"))


@pytest.mark.parametrize("mutation", ["same_size_flip", "truncate", "inode_swap", "symlink_swap"])
def test_multi_preview_post_render_mutation_fails_closed_without_publishing(
    tmp_path: Path, mutation: str,
):
    artifacts, selections, source_paths, output_root, ffprobe, ffmpeg, authorization = (
        _make_multi_preview_fixture(tmp_path)
    )
    target_source = source_paths["rev-clip-b"]
    original_bytes = target_source.read_bytes()
    decoy = tmp_path / "decoy-clip-b.mp4"
    decoy.write_bytes(original_bytes)
    runner = _MultiPreviewRunner(
        on_ffmpeg_concat=lambda: _MUTATORS[mutation](target_source, original_bytes, decoy, tmp_path),
    )

    with pytest.raises(PreviewRefusal, match="SOURCE_DIGEST_MISMATCH"):
        LocalPreviewAdapter(runner=runner).render_plan_preview(
            artifacts,
            authorization=authorization,
            source_paths=source_paths,
            selections=selections,
            output_root=output_root,
            ffprobe_executable=ffprobe,
            ffmpeg_executable=ffmpeg,
        )
    assert not any(output_root.glob("*.preview.mp4"))


def test_render_preview_pre_render_same_size_flip_fails_closed(monkeypatch, tmp_path: Path):
    artifacts, source, output, ffprobe, ffmpeg, authorization = _make_single_preview_fixture(
        monkeypatch, tmp_path,
    )
    _mutate_same_size_flip(source, source.read_bytes(), source, tmp_path)

    runner = Runner()
    with pytest.raises(PreviewRefusal, match="SOURCE_DIGEST_MISMATCH"):
        LocalPreviewAdapter(runner=runner).render_preview(
            artifacts,
            authorization=authorization,
            source_path=source,
            output_root=output,
            ffprobe_executable=ffprobe,
            ffmpeg_executable=ffmpeg,
        )
    assert runner.calls == []
    assert not any(output.glob("*.preview.mp4"))


def test_source_sha_helper_streams_without_read_bytes(monkeypatch, tmp_path: Path):
    target = tmp_path / "media.mp4"
    content = b"streamed-source-payload" * 100
    target.write_bytes(content)

    def forbidden_read_bytes(self):
        raise AssertionError("Path.read_bytes() must not be called by _source_sha")

    monkeypatch.setattr(Path, "read_bytes", forbidden_read_bytes)
    assert _source_sha(target) == _sha256_bytes(content)
