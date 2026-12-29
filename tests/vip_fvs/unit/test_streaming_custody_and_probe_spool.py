"""Unit and adversarial tests for streaming preview custody and FFprobe JSON spooling.

All tests are strictly synthetic: no real media, model downloads, or Gate-3
execution occur here.
"""
from __future__ import annotations

import copy
import errno
import hashlib
import inspect
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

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
from vip_fvs._probe_custody_io import (
    ProbeCustodyError,
    seal_probe_artifact_from_file,
    stream_hash_regular_with_identity,
)
from vip_fvs._probe_json_stream import (
    extract_selected_stream_pts_streaming,
    write_canonical_json_and_digest,
)
from vip_fvs.ffprobe_frame_rows import FfprobePayloadShapeError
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
from vip_fvs.real_source_probe import MeasuredProbeRefusal, probe_real_source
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


def _make_synthetic_selection(
    tmp_path: Path, label: str, revision_id: str, *, target_revision: int,
) -> tuple[RealPlanSelection, Path]:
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
    probe_bytes = (json.dumps(probe_payload, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    probe_path = tmp_path / f"{label}-probe.json"
    probe_path.write_bytes(probe_bytes)
    probe_digest = _sha256_bytes(probe_bytes)

    request_identity = _identity_for_measured_request(
        {},
        source_revision_id=revision_id,
        source_locator=str(source.resolve()),
        source_digest=source_sha,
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
        source_content_digest=source_sha,
        stream_index=0,
        container_path=str(source),
        request_identity=request_identity,
    )
    refinement["source_probe_artifact_ref"] = str(probe_path)
    refinement["source_probe_digest"] = probe_digest
    refinement["evidence_digest"] = refinement_evidence_digest(RECORD_KIND_REFINEMENT, refinement)
    evidence_path = tmp_path / f"{label}-refinement.json"
    evidence_path.write_text(
        json.dumps(refinement, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8",
    )

    raw = copy.deepcopy(_review_bundle_payload())
    raw["source"].update({
        "source_sha256": source_sha,
        "source_byte_count": len(source_bytes),
        "source_revision_id": revision_id,
        "probe_artifact_ref": str(probe_path),
        "probe_digest": probe_digest,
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
        raw,
        run_id=f"{label}-run",
        bundle_id=f"{label}-bundle",
        created_at="2026-10-06T12:00:00Z",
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
    return RealPlanSelection(bundle, decision), source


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
        selections,
        plan_id="multi-stream-plan",
        plan_revision=2,
        prior_revision=prior.plan,
    )
    source_paths = {"rev-clip-a": source_a, "rev-clip-b": source_b}
    output_root = (tmp_path / "multi-previews").resolve()
    ffprobe = tmp_path / "ffprobe"
    ffmpeg = tmp_path / "ffmpeg"
    ffprobe.write_bytes(b"probe-tool")
    ffmpeg.write_bytes(b"ffmpeg-tool")

    checked = rebind_real_plan_selections(artifacts, selections)
    placements, mappings = artifacts.placements, artifacts.mappings
    placement_records = tuple(
        {
            "order_index": i,
            "placement_digest": canonical_digest(p.to_record()),
            "mapping_digest": m.record_digest,
        }
        for i, (p, m) in enumerate(zip(placements, mappings))
    )
    pins = tuple(
        PreviewSourcePin(
            s.bundle.payload["source"]["source_revision_id"],
            _sha256_bytes(source_paths[s.bundle.payload["source"]["source_revision_id"]].read_bytes()),
            source_paths[s.bundle.payload["source"]["source_revision_id"]].stat().st_size,
        )
        for s in checked
    )
    composition = []
    for i, (_sel, placement, mapping, pin) in enumerate(zip(checked, placements, mappings, pins)):
        ref = artifacts.plan.pinned_refinements[mapping.source_refinement_id]
        interval = ref["source_pts_interval"]
        composition.append({
            "order_index": i,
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
    probe_id = {"sha256": _sha256_bytes(b"probe-tool")}
    ffmpeg_id = {"sha256": _sha256_bytes(b"ffmpeg-tool")}
    domain = {
        "domain_id": placements[0].timeline_domain.domain_id,
        "time_base": {
            "num": placements[0].timeline_domain.time_base.num,
            "den": placements[0].timeline_domain.time_base.den,
        },
    }
    authorization = PreviewAuthorization.create(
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
        composition_digest=composition_digest(artifacts.plan.digest, domain, composition),
        review_bundle_record_digests=tuple(s.bundle.record_digest for s in checked),
        review_bundle_dependency_digests=tuple(s.bundle.dependency_digest for s in checked),
        human_decision_digests=tuple(s.decision.record_digest for s in checked),
    )
    return artifacts, selections, source_paths, output_root, ffprobe, ffmpeg, authorization


class _MultiPreviewRunner:
    def __init__(self, *, on_ffmpeg_concat=None) -> None:
        self.calls: list[list[str]] = []
        self._on_ffmpeg_concat = on_ffmpeg_concat

    def __call__(self, argv, **kwargs):
        self.calls.append(list(argv))
        if argv[0].endswith("ffprobe"):
            is_output = argv[-1].endswith("render.mp4")
            duration = 80 if is_output else 120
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


def test_render_preview_never_calls_read_bytes(monkeypatch, tmp_path: Path):
    artifacts, source, output, ffprobe, ffmpeg, authorization = _make_single_preview_fixture(
        monkeypatch, tmp_path,
    )
    runner = Runner()

    def forbidden_read_bytes(self):
        raise AssertionError(f"Path.read_bytes() must not be called during preview render: {self}")

    monkeypatch.setattr(Path, "read_bytes", forbidden_read_bytes)

    artifact = LocalPreviewAdapter(runner=runner).render_preview(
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
    runner = _MultiPreviewRunner()

    real_read_bytes = Path.read_bytes

    def guarded_read_bytes(self):
        caller = inspect.currentframe().f_back
        if caller is not None and Path(caller.f_code.co_filename).name == "local_preview.py":
            raise AssertionError(
                f"local_preview.py must not call Path.read_bytes() during multi preview: {self}",
            )
        return real_read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", guarded_read_bytes)

    artifact = LocalPreviewAdapter(runner=runner).render_plan_preview(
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

    class MutatingRunner(Runner):
        def __call__(self, argv, **kwargs):
            result = super().__call__(argv, **kwargs)
            if argv[0].endswith("ffmpeg"):
                if mutation == "same_size_flip":
                    flipped = bytearray(original_bytes)
                    flipped[0] ^= 0xFF
                    source.write_bytes(bytes(flipped))
                elif mutation == "truncate":
                    source.write_bytes(original_bytes[:-1])
                elif mutation == "inode_swap":
                    replacement = tmp_path / "replacement-inode.mp4"
                    replacement.write_bytes(original_bytes)
                    os.replace(replacement, source)
                elif mutation == "symlink_swap":
                    source.unlink()
                    source.symlink_to(decoy)
            return result

    with pytest.raises(PreviewRefusal, match="SOURCE_DIGEST_MISMATCH"):
        LocalPreviewAdapter(runner=MutatingRunner()).render_preview(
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

    def mutate_source() -> None:
        if mutation == "same_size_flip":
            flipped = bytearray(original_bytes)
            flipped[0] ^= 0xFF
            target_source.write_bytes(bytes(flipped))
        elif mutation == "truncate":
            target_source.write_bytes(original_bytes[:-1])
        elif mutation == "inode_swap":
            replacement = tmp_path / "replacement-clip-b.mp4"
            replacement.write_bytes(original_bytes)
            os.replace(replacement, target_source)
        elif mutation == "symlink_swap":
            target_source.unlink()
            target_source.symlink_to(decoy)

    with pytest.raises(PreviewRefusal, match="SOURCE_DIGEST_MISMATCH"):
        LocalPreviewAdapter(runner=_MultiPreviewRunner(on_ffmpeg_concat=mutate_source)).render_plan_preview(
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
    flipped = bytearray(source.read_bytes())
    flipped[0] ^= 0xFF
    source.write_bytes(bytes(flipped))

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


def test_stream_hash_regular_with_identity_returns_size_digest_and_dev_ino(tmp_path: Path):
    target = tmp_path / "clip.mp4"
    data = b"0123456789abcdef" * 1024
    target.write_bytes(data)
    st = target.stat()

    size, digest, identity = stream_hash_regular_with_identity(target, reason="LOCAL_SOURCE_REQUIRED")
    assert size == len(data)
    assert digest == _sha256_bytes(data)
    assert identity == (st.st_dev, st.st_ino)


@pytest.mark.skipif(os.name != "posix", reason="POSIX mode and fd-stat verification required")
def test_probe_real_source_spools_stdout_to_0600_file_and_cleans_temp_files(tmp_path: Path):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "clip.mp4"
    source.write_bytes(b"synthetic-probe-media")
    run_dir = tmp_path / "run"
    meta_file = tmp_path / "stdout-meta.json"

    fake_ffprobe = tmp_path / "fake-ffprobe"
    fake_ffprobe.write_text(
        f"#!{sys.executable}\n"
        "import json, os, stat, sys\n"
        "st = os.fstat(1)\n"
        "meta = {'is_reg': stat.S_ISREG(st.st_mode), 'mode': stat.S_IMODE(st.st_mode)}\n"
        f"open({str(meta_file)!r}, 'w', encoding='utf-8').write(json.dumps(meta))\n"
        "payload = {\n"
        "    'streams': [{'index': 0, 'codec_type': 'video', 'time_base': '1/1000'}],\n"
        "    'frames': [{'stream_index': 0, 'best_effort_timestamp': 40}],\n"
        "}\n"
        "sys.stdout.write(json.dumps(payload))\n",
        encoding="utf-8",
    )
    fake_ffprobe.chmod(0o700)

    binding = probe_real_source(
        source,
        executable=fake_ffprobe,
        timeout_seconds=10.0,
        source_revision_id="rev-spool-0600",
        policy_identity="policy-spool-0600",
        run_dir=run_dir,
    )

    meta = json.loads(meta_file.read_text(encoding="utf-8"))
    assert meta["is_reg"] is True
    assert meta["mode"] == 0o600
    assert Path(binding.raw_probe_artifact_ref).is_file()
    assert Path(binding.canonical_probe_artifact_ref).is_file()
    expected_canonical = (
        json.dumps(binding.ffprobe_json, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("utf-8")
    assert Path(binding.canonical_probe_artifact_ref).read_bytes() == expected_canonical
    assert binding.probe_digest == _sha256_bytes(expected_canonical)
    # No leftover .tmp files in run_dir.
    assert not list(run_dir.rglob("*.tmp"))


@pytest.mark.skipif(os.name != "posix", reason="POSIX temp cleanup verification required")
@pytest.mark.parametrize("mode", ["timeout", "malformed_json", "nonzero_exit"])
def test_probe_real_source_cleans_spool_root_on_failure(tmp_path: Path, monkeypatch, mode: str):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "clip.mp4"
    source.write_bytes(b"synthetic-probe-media")

    isolated_tmp = tmp_path / "isolated-tmp"
    isolated_tmp.mkdir()
    monkeypatch.setattr("tempfile.tempdir", str(isolated_tmp))

    fake_ffprobe = tmp_path / f"fake-ffprobe-{mode}"
    if mode == "timeout":
        body = "import time; time.sleep(5)\n"
        expected_reason = "PROBE_NONZERO_EXIT"
        timeout = 0.1
    elif mode == "malformed_json":
        body = "import sys; sys.stdout.write('{not-valid-json')\n"
        expected_reason = "PROBE_INVALID_JSON"
        timeout = 5.0
    else:
        body = "import sys; sys.stderr.write('ffprobe failed'); sys.exit(2)\n"
        expected_reason = "PROBE_NONZERO_EXIT"
        timeout = 5.0

    fake_ffprobe.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    fake_ffprobe.chmod(0o700)

    with pytest.raises(MeasuredProbeRefusal, match=expected_reason):
        probe_real_source(
            source,
            executable=fake_ffprobe,
            timeout_seconds=timeout,
            source_revision_id=f"rev-{mode}",
            policy_identity=f"policy-{mode}",
        )
    assert list(isolated_tmp.iterdir()) == []


def test_seal_probe_artifact_from_file_conflict_and_exdev_fallback(tmp_path: Path, monkeypatch):
    staged = tmp_path / "staged.json"
    staged.write_bytes(b'{"streams":[]}\n')
    target = tmp_path / "probe-canonical.json"

    seal_probe_artifact_from_file(target, staged)
    assert target.read_bytes() == b'{"streams":[]}\n'

    # Identical content is idempotent.
    seal_probe_artifact_from_file(target, staged)

    # Differing content refuses with PROBE_ARTIFACT_CONFLICT without overwriting.
    other_staged = tmp_path / "staged-other.json"
    other_staged.write_bytes(b'{"streams":[{"index":0}]}\n')
    with pytest.raises(ProbeCustodyError, match="PROBE_ARTIFACT_CONFLICT"):
        seal_probe_artifact_from_file(target, other_staged)
    assert target.read_bytes() == b'{"streams":[]}\n'

    # Simulate EXDEV on first os.link so streaming copy fallback is exercised.
    exdev_target = tmp_path / "probe-exdev.json"
    real_link = os.link
    calls = {"count": 0}

    def flaky_link(src, dst):
        calls["count"] += 1
        if calls["count"] == 1:
            raise OSError(errno.EXDEV, "Invalid cross-device link")
        return real_link(src, dst)

    monkeypatch.setattr(os, "link", flaky_link)
    seal_probe_artifact_from_file(exdev_target, staged)
    assert exdev_target.read_bytes() == b'{"streams":[]}\n'
    assert not list(tmp_path.glob("*.tmp"))


def test_write_canonical_json_and_digest_matches_json_dumps(tmp_path: Path):
    payload = {
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "frames": [{"stream_index": 0, "best_effort_timestamp": i * 40} for i in range(50)],
    }
    expected = (json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    out = tmp_path / "canonical.json"
    fd = os.open(os.fspath(out), os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        digest = write_canonical_json_and_digest(payload, fd)
    finally:
        os.close(fd)
    assert out.read_bytes() == expected
    assert digest == _sha256_bytes(expected)


def test_streaming_pts_extraction_supports_legacy_merged_multiplicity_and_large_chunks(tmp_path: Path):
    # Multi-chunk (> 64 KiB) FFprobe 9 packets_and_frames with duplicate PTS ticks (Root G §3.2(7)).
    rows = []
    for i in range(600):
        rows.append({
            "type": "frame",
            "stream_index": 0,
            "best_effort_timestamp": str(40 if i < 2 else i * 40),
            "padding": "x" * 120,
        })
    rows.append({"type": "packet", "stream_index": 0, "pts": 999999})
    rows.append({"type": "frame", "stream_index": 1, "best_effort_timestamp": 12345})
    merged_file = tmp_path / "merged.json"
    merged_file.write_text(json.dumps({"packets_and_frames": rows}), encoding="utf-8")
    assert merged_file.stat().st_size > 64 * 1024

    ticks = extract_selected_stream_pts_streaming(merged_file, 0, first_frame_alias_only=True)
    assert ticks.count(40) == 2
    assert 999999 in ticks
    assert 12345 not in ticks

    # Conflicting legacy + merged layouts must fail closed.
    conflict_file = tmp_path / "conflict.json"
    conflict_file.write_text(
        json.dumps({
            "frames": [{"stream_index": 0, "best_effort_timestamp": 40}],
            "packets_and_frames": [{"type": "frame", "stream_index": 0, "best_effort_timestamp": 80}],
        }),
        encoding="utf-8",
    )
    with pytest.raises(FfprobePayloadShapeError, match="FFPROBE_PAYLOAD_FRAMES_LAYOUT_CONFLICT"):
        extract_selected_stream_pts_streaming(conflict_file, 0, first_frame_alias_only=True)
