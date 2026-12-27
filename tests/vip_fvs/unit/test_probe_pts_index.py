"""Unit tests for 1 MiB streaming SHA-256 and versioned compact PTS index."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from vip_fvs._real_source_temporal import _frame_presentation_pts, _observed_pts
from vip_fvs._streaming_hash import STREAM_SHA256_CHUNK_SIZE, stream_file_sha256
from vip_fvs.ffprobe_frame_rows import (
    FfprobePayloadShapeError,
    normalized_frame_rows,
    normalized_packet_rows,
)
from vip_fvs.probe_pts_index import (
    PROBE_PTS_INDEX_SCHEMA,
    ProbeEvidenceDigestMismatch,
    ProbeEvidenceInvalid,
    build_compact_pts_index,
    canonical_pts_index_bytes,
    load_verified_probe_evidence,
    stream_parse_raw_probe,
)
from vip_fvs.real_preview_verifier import _evidence_facts, verify_preview
from vip_fvs.real_source_probe import (
    MeasuredProbeRefusal,
    RealSourceProbeBinding,
    assert_source_unchanged,
    probe_real_source,
)


def _as_tick(val: object) -> int | None:
    if isinstance(val, int) and not isinstance(val, bool):
        return val
    if isinstance(val, str) and val.strip().lstrip("-").isdigit():
        return int(val.strip())
    return None


def _first_row_tick(row: dict, aliases: tuple[str, ...]) -> int | None:
    for field in aliases:
        tick = _as_tick(row.get(field))
        if tick is not None:
            return tick
    return None


def _collect_stream_ticks(
    rows: tuple[dict, ...],
    stream_index: int,
    aliases: tuple[str, ...],
) -> tuple[int, ...]:
    ticks: list[int] = []
    for row in rows:
        if _as_tick(row.get("stream_index")) != stream_index:
            continue
        tick = _first_row_tick(row, aliases)
        if tick is not None:
            ticks.append(tick)
    return tuple(sorted(ticks))


def _legacy_expected_multisets(payload: dict, stream_index: int) -> tuple[tuple[int, ...], tuple[int, ...]]:
    frame_ticks = _collect_stream_ticks(
        normalized_frame_rows(payload), stream_index, ("best_effort_timestamp", "pts", "pkt_pts"),
    )
    packet_ticks = _collect_stream_ticks(
        normalized_packet_rows(payload), stream_index, ("pts",),
    )
    return frame_ticks, packet_ticks


def test_zero_read_bytes_calls_in_target_modules() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    targets = (
        repo_root / "src/vip_fvs/real_source_probe.py",
        repo_root / "src/vip_fvs/real_source_service.py",
        repo_root / "src/vip_fvs/local_preview.py",
        repo_root / "src/vip_fvs/real_preview_verifier.py",
    )
    for target in targets:
        text = target.read_text(encoding="utf-8")
        assert ".read_bytes(" not in text, f"Unexpected .read_bytes() in {target}"


def test_stream_file_sha256_multi_chunk_and_empty(tmp_path: Path) -> None:
    empty = tmp_path / "empty.bin"
    empty.write_bytes(b"")
    assert stream_file_sha256(empty) == (0, hashlib.sha256(b"").hexdigest())

    # 2.5 MiB spans 3 chunks of 1 MiB.
    payload = os.urandom(STREAM_SHA256_CHUNK_SIZE * 2 + 512 * 1024)
    large = tmp_path / "large.bin"
    large.write_bytes(payload)
    byte_count, digest = stream_file_sha256(large)
    assert byte_count == len(payload)
    assert digest == hashlib.sha256(payload).hexdigest()


def test_compact_pts_index_parity_legacy_and_ffprobe9_merged(tmp_path: Path) -> None:
    legacy_payload = {
        "streams": [
            {"index": 0, "codec_type": "video", "time_base": "1/1000"},
            {"index": 1, "codec_type": "audio", "time_base": "1/48000"},
        ],
        "format": {"format_name": "mp4"},
        "frames": [
            {"stream_index": 0, "best_effort_timestamp": "0"},
            {"stream_index": 0, "best_effort_timestamp": 3000},
            {"stream_index": 0, "best_effort_timestamp": "40.5", "pts": "1000"},
            {"stream_index": 0, "best_effort_timestamp": None, "pts": None, "pkt_pts": 1000},
            {"stream_index": 0, "pts": 2000},
            {"stream_index": 1, "best_effort_timestamp": 9999},
            {"best_effort_timestamp": 5555},  # missing stream_index -> excluded
        ],
        "packets": [
            {"stream_index": 0, "pts": 0},
            {"stream_index": 0, "pts": "1000"},
            {"stream_index": 0, "pts": 1000},
            {"stream_index": 1, "pts": 8888},
        ],
    }
    legacy_path = tmp_path / "legacy-raw.json"
    legacy_path.write_text(json.dumps(legacy_payload), encoding="utf-8")

    parsed_legacy = stream_parse_raw_probe(legacy_path)
    expected_frames_0, expected_packets_0 = _legacy_expected_multisets(legacy_payload, 0)
    expected_frames_1, expected_packets_1 = _legacy_expected_multisets(legacy_payload, 1)

    assert parsed_legacy.frame_pts_by_stream[0] == expected_frames_0 == (0, 1000, 1000, 2000, 3000)
    assert parsed_legacy.packet_pts_by_stream[0] == expected_packets_0 == (0, 1000, 1000)
    assert parsed_legacy.frame_pts_by_stream[1] == expected_frames_1 == (9999,)
    assert parsed_legacy.packet_pts_by_stream[1] == expected_packets_1 == (8888,)

    # Now build an FFprobe 9 merged payload spanning > 300 KiB (multiple reader chunks).
    merged_rows = []
    for idx in range(2500):
        # Interleave unsorted B-frame pattern with duplicates and padding fields.
        tick = (idx // 2) * 1000 if idx % 5 == 0 else idx * 1000
        merged_rows.append({
            "type": "packet",
            "stream_index": 0,
            "pts": tick,
            "padding": "x" * 80,
        })
        merged_rows.append({
            "type": "frame",
            "stream_index": 0,
            "best_effort_timestamp": str(tick),
            "padding": "y" * 80,
        })
    merged_payload = {
        "streams": legacy_payload["streams"],
        "format": legacy_payload["format"],
        "packets_and_frames": merged_rows,
    }
    merged_path = tmp_path / "merged-raw.json"
    merged_text = json.dumps(merged_payload)
    assert len(merged_text) > 300 * 1024
    merged_path.write_text(merged_text, encoding="utf-8")

    parsed_merged = stream_parse_raw_probe(merged_path)
    exp_m_frames, exp_m_packets = _legacy_expected_multisets(merged_payload, 0)
    assert parsed_merged.frame_pts_by_stream[0] == exp_m_frames
    assert parsed_merged.packet_pts_by_stream[0] == exp_m_packets
    assert len(parsed_merged.frame_pts_by_stream[0]) == 2500
    assert len(parsed_merged.packet_pts_by_stream[0]) == 2500


def test_agreeing_legacy_and_merged_layouts_are_not_double_counted(tmp_path: Path) -> None:
    frames = [{"stream_index": 0, "best_effort_timestamp": 40}, {"stream_index": 0, "best_effort_timestamp": 80}]
    packets = [{"stream_index": 0, "pts": 40}, {"stream_index": 0, "pts": 80}]
    payload = {
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "frames": frames,
        "packets": packets,
        "packets_and_frames": [
            {**frames[0], "type": "frame"},
            {**packets[0], "type": "packet"},
            {**frames[1], "type": "frame"},
            {**packets[1], "type": "packet"},
        ],
    }
    path = tmp_path / "both-agree.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    parsed = stream_parse_raw_probe(path)
    assert parsed.frame_pts_by_stream[0] == (40, 80)
    assert parsed.packet_pts_by_stream[0] == (40, 80)


@pytest.mark.parametrize(
    "raw_text",
    [
        "",
        "{",
        '{"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}]} trailing',
        '{"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],}',
        '{"streams": [{"index": 0}], "frames": [{"stream_index": 0, "pts": NaN}]}',
        "[]",
        '{"frames": "not-an-array"}',
        '{"frames": ["not-an-object"]}',
        '{"packets": {"stream_index": 0}}',
        '{"packets": [123]}',
        '{"packets_and_frames": "not-an-array"}',
        '{"packets_and_frames": ["not-an-object"]}',
        '{"packets_and_frames": [{"stream_index": 0, "best_effort_timestamp": 40}]}',
        '{"packets_and_frames": [{"type": "subtitle", "stream_index": 0, "pts": 40}]}',
        json.dumps({
            "frames": [{"stream_index": 0, "best_effort_timestamp": 40}],
            "packets_and_frames": [{"type": "frame", "stream_index": 0, "best_effort_timestamp": 41}],
        }),
        json.dumps({
            "packets": [{"stream_index": 0, "pts": 40}],
            "packets_and_frames": [{"type": "packet", "stream_index": 0, "pts": 41}],
        }),
    ],
)
def test_malformed_and_conflicting_raw_probe_streams_refuse(tmp_path: Path, raw_text: str) -> None:
    path = tmp_path / "malformed.json"
    path.write_text(raw_text, encoding="utf-8")
    with pytest.raises((json.JSONDecodeError, ValueError, FfprobePayloadShapeError)):
        stream_parse_raw_probe(path)

    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic video bytes")
    completed = SimpleNamespace(returncode=0, stdout=raw_text.encode("utf-8"), stderr=b"")
    with pytest.raises(MeasuredProbeRefusal, match="PROBE_INVALID_JSON"):
        probe_real_source(
            source,
            executable=tmp_path / "ffprobe",
            source_revision_id="rev-malformed",
            policy_identity="policy-malformed",
            run_dir=tmp_path / "run",
            runner=lambda *args, **kwargs: completed,
        )


def test_real_subprocess_spools_stdout_to_disk_and_writes_sealed_compact_index(tmp_path: Path) -> None:
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic video container bytes for spooling")

    fake_ffprobe = tmp_path / "fake-ffprobe"
    fake_ffprobe.write_text(
        f"#!{sys.executable}\n"
        "import json, sys\n"
        "rows = []\n"
        "for i in range(400):\n"
        "    rows.append({'type': 'packet', 'stream_index': 0, 'pts': i * 40, 'pad': 'p' * 200})\n"
        "    rows.append({'type': 'frame', 'stream_index': 0, 'best_effort_timestamp': str(i * 40), 'pad': 'f' * 200})\n"
        "rows.append({'type': 'frame', 'stream_index': 0, 'best_effort_timestamp': '40', 'pad': 'dup'})\n"
        "payload = {\n"
        "    'streams': [{'index': 0, 'codec_type': 'video', 'time_base': '1/1000'}],\n"
        "    'format': {'format_name': 'mp4'},\n"
        "    'packets_and_frames': rows,\n"
        "}\n"
        "sys.stdout.write(json.dumps(payload))\n",
        encoding="utf-8",
    )
    fake_ffprobe.chmod(0o700)

    binding = probe_real_source(
        source,
        executable=fake_ffprobe,
        timeout_seconds=10,
        source_revision_id="rev-spool",
        policy_identity="policy-spool",
        run_dir=tmp_path / "run",
    )

    raw_path = Path(binding.raw_probe_artifact_ref)
    index_path = Path(binding.pts_index_artifact_ref or "")
    assert raw_path.name == "probe-raw.json" and raw_path.is_file()
    assert index_path.name == "probe-pts-index.json" and index_path.is_file()
    assert binding.probe_artifact_ref == str(index_path)
    assert binding.canonical_probe_artifact_ref == str(index_path)
    assert binding.pts_index_digest == binding.probe_digest

    raw_size, raw_sha = stream_file_sha256(raw_path)
    assert raw_sha == binding.raw_probe_digest
    index_size, index_sha = stream_file_sha256(index_path)
    assert index_sha == binding.probe_digest
    assert index_size < raw_size  # compact index is dramatically smaller than raw ffprobe JSON

    # Compact binding retains stream/format metadata only in ffprobe_json.
    assert "frames" not in binding.ffprobe_json
    assert "packets" not in binding.ffprobe_json
    assert "packets_and_frames" not in binding.ffprobe_json

    # Duplicate multiplicity preserved in _frame_presentation_pts and _evidence_facts.
    frame_pts = _frame_presentation_pts(binding)
    assert len(frame_pts) == 401
    assert frame_pts.count(40) == 2
    assert _observed_pts(binding) == tuple(i * 40 for i in range(400))

    meta, verifier_pts = _evidence_facts(index_path, binding.probe_digest, selected_stream=0)
    assert meta["schema"] == PROBE_PTS_INDEX_SCHEMA
    assert meta["raw_probe_sha256"] == raw_sha
    assert meta["raw_probe_byte_count"] == raw_size
    assert len(verifier_pts) == 801
    assert verifier_pts.count(40) == 3  # 2 frames + 1 packet


def test_compact_pts_index_version_and_schema_validation_fail_closed(tmp_path: Path) -> None:
    valid_index = {
        "schema": PROBE_PTS_INDEX_SCHEMA,
        "raw_probe_sha256": "a" * 64,
        "raw_probe_byte_count": 128,
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "frame_pts_by_stream": {"0": [0, 40, 40, 80]},
        "packet_pts_by_stream": {"0": [0, 40, 80]},
    }
    valid_path = tmp_path / "probe-pts-index.json"
    valid_bytes = canonical_pts_index_bytes(valid_index)
    valid_path.write_bytes(valid_bytes)
    valid_digest = hashlib.sha256(valid_bytes).hexdigest()

    loaded = load_verified_probe_evidence(valid_path, expected_digest=valid_digest)
    assert loaded.schema == PROBE_PTS_INDEX_SCHEMA
    assert loaded.frame_pts_for_stream(0) == (0, 40, 40, 80)
    assert loaded.packet_pts_for_stream(0) == (0, 40, 80)

    # Wrong digest fails closed.
    with pytest.raises(ProbeEvidenceDigestMismatch):
        load_verified_probe_evidence(valid_path, expected_digest="0" * 64)
    with pytest.raises(ValueError, match="EVIDENCE_DIGEST_MISMATCH"):
        _evidence_facts(valid_path, "0" * 64, selected_stream=0)

    # Invalid schema variants fail closed.
    bad_variants = [
        {**valid_index, "schema": "vip_fvs.probe_pts_index.v99"},
        {**valid_index, "raw_probe_sha256": "not-a-sha"},
        {**valid_index, "raw_probe_byte_count": True},
        {**valid_index, "frame_pts_by_stream": {"0": [True, 40]}},
        {**valid_index, "frame_pts_by_stream": {"0": [80, 40]}},  # out of order
        {**valid_index, "frame_pts_by_stream": {"abc": [40]}},
        {**valid_index, "frames": []},  # mixing legacy rows into versioned index
    ]
    for i, variant in enumerate(bad_variants):
        bad_path = tmp_path / f"bad-{i}.json"
        raw = (json.dumps(variant) + "\n").encode("utf-8")
        bad_path.write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        with pytest.raises(ProbeEvidenceInvalid):
            load_verified_probe_evidence(bad_path, expected_digest=digest)
        with pytest.raises(ValueError, match="SOURCE_PTS_EVIDENCE_INVALID"):
            _evidence_facts(bad_path, digest, selected_stream=0)


def test_legacy_probe_canonical_fallback_verified_in_verifier(tmp_path: Path) -> None:
    legacy_canonical = {
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "frames": [
            {"stream_index": 0, "best_effort_timestamp": "0"},
            {"stream_index": 0, "best_effort_timestamp": "40"},
            {"stream_index": 0, "best_effort_timestamp": "40"},
            {"stream_index": 0, "best_effort_timestamp": "80"},
        ],
        "packets": [{"stream_index": 0, "pts": "40"}],
    }
    legacy_path = tmp_path / "probe-canonical.json"
    raw = (json.dumps(legacy_canonical, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    legacy_path.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()

    meta, pts = _evidence_facts(legacy_path, digest, selected_stream=0)
    assert "schema" not in meta
    assert pts == (0, 40, 40, 40, 80)


def test_sealed_probe_artifacts_are_never_mutated_in_place(tmp_path: Path) -> None:
    source = tmp_path / "source.mp4"
    source.write_bytes(b"immutable sealed source bytes")
    payload = json.dumps({
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "frames": [{"stream_index": 0, "best_effort_timestamp": 40}],
    }).encode("utf-8")
    runner = lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout=payload, stderr=b"")

    first = probe_real_source(
        source,
        executable=tmp_path / "ffprobe",
        source_revision_id="rev-seal",
        policy_identity="policy-seal",
        run_dir=tmp_path / "run",
        runner=runner,
    )
    index_path = Path(first.pts_index_artifact_ref or "")
    raw_path = Path(first.raw_probe_artifact_ref)
    index_ino = index_path.stat().st_ino
    raw_ino = raw_path.stat().st_ino

    # Re-probing identical input preserves existing sealed files in place.
    second = probe_real_source(
        source,
        executable=tmp_path / "ffprobe",
        source_revision_id="rev-seal",
        policy_identity="policy-seal",
        run_dir=tmp_path / "run",
        runner=runner,
    )
    assert second.probe_digest == first.probe_digest
    assert index_path.stat().st_ino == index_ino
    assert raw_path.stat().st_ino == raw_ino

    # Tampering with an existing sealed file fails closed with PROBE_ARTIFACT_CONFLICT.
    index_path.write_bytes(b"tampered sealed index")
    with pytest.raises(MeasuredProbeRefusal, match="PROBE_ARTIFACT_CONFLICT"):
        probe_real_source(
            source,
            executable=tmp_path / "ffprobe",
            source_revision_id="rev-seal",
            policy_identity="policy-seal",
            run_dir=tmp_path / "run",
            runner=runner,
        )


def test_toctou_same_size_single_byte_mutation_fails_closed_at_every_probe_checkpoint(tmp_path: Path, monkeypatch) -> None:
    original = bytearray(b"A" * 4096)
    mutated = bytearray(original)
    mutated[2048] ^= 0x01  # single-byte flip, identical file size!

    payload = json.dumps({
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "frames": [{"stream_index": 0, "best_effort_timestamp": 40}],
    }).encode("utf-8")

    # Checkpoint 1: single-byte mutation during ffprobe execution.
    src1 = tmp_path / "src1.mp4"
    src1.write_bytes(bytes(original))

    def mutating_runner(*args, **kwargs):
        src1.write_bytes(bytes(mutated))
        return SimpleNamespace(returncode=0, stdout=payload, stderr=b"")

    with pytest.raises(MeasuredProbeRefusal, match="SOURCE_DIGEST_MISMATCH"):
        probe_real_source(
            src1,
            executable=tmp_path / "ffprobe",
            source_revision_id="rev-toctou-1",
            policy_identity="policy-toctou",
            run_dir=tmp_path / "run1",
            runner=mutating_runner,
        )

    # Checkpoint 2: single-byte mutation during probe-pts-index.json publication.
    src2 = tmp_path / "src2.mp4"
    src2.write_bytes(bytes(original))
    orig_write_bytes = Path.write_bytes

    def write_and_flip(self: Path, data: bytes):
        res = orig_write_bytes(self, data)
        if self.name == "probe-pts-index.json":
            orig_write_bytes(src2, bytes(mutated))
        return res

    monkeypatch.setattr(Path, "write_bytes", write_and_flip)
    with pytest.raises(MeasuredProbeRefusal, match="SOURCE_DIGEST_MISMATCH"):
        probe_real_source(
            src2,
            executable=tmp_path / "ffprobe",
            source_revision_id="rev-toctou-2",
            policy_identity="policy-toctou",
            run_dir=tmp_path / "run2",
            runner=lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout=payload, stderr=b""),
        )
    monkeypatch.undo()

    # Checkpoint 3: single-byte mutation after probe -> assert_source_unchanged fails closed.
    src3 = tmp_path / "src3.mp4"
    src3.write_bytes(bytes(original))
    binding = probe_real_source(
        src3,
        executable=tmp_path / "ffprobe",
        source_revision_id="rev-toctou-3",
        policy_identity="policy-toctou",
        run_dir=tmp_path / "run3",
        runner=lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout=payload, stderr=b""),
    )
    src3.write_bytes(bytes(mutated))
    assert src3.stat().st_size == binding.source_byte_count  # same size!
    with pytest.raises(MeasuredProbeRefusal, match="SOURCE_DIGEST_MISMATCH"):
        assert_source_unchanged(binding)


def _preview_plan_with_evidence(tmp_path: Path, evidence_path: Path, evidence_digest: str):
    from tests.vip_fvs.unit.test_real_plan import _bundle
    from vip_fvs.human_decision import create_human_decision
    from vip_fvs.real_plan import build_real_edit_plan
    from vip_fvs.review_bundle import ReviewBundle

    base_bundle = _bundle()
    payload = json.loads(json.dumps(base_bundle.payload))
    ref_path = Path(payload["refinement"]["evidence_artifact_ref"])
    ref_record = json.loads(ref_path.read_text(encoding="utf-8"))
    ref_record["source_probe_artifact_ref"] = str(evidence_path)
    ref_record["source_probe_digest"] = evidence_digest
    new_ref_path = tmp_path / "refinement.json"
    new_ref_path.write_text(
        json.dumps(ref_record, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    payload["refinement"]["evidence_artifact_ref"] = str(new_ref_path)
    payload["source"]["probe_artifact_ref"] = str(evidence_path)
    payload["source"]["probe_digest"] = evidence_digest
    payload["dependency_digest"] = "0" * 64
    bundle = ReviewBundle.create(
        payload,
        run_id=payload["run_id"],
        bundle_id=payload["bundle_id"],
        created_at=payload["created_at"],
    )
    decision = create_human_decision(
        bundle=bundle,
        decision_id="decision-pts-index",
        principal_kind="human",
        principal_ref="human:editor-1",
        decision_class="ACCEPT",
        rationale="Reviewed measured source interval.",
        target_plan_revision=1,
    )
    return build_real_edit_plan(bundle, decision, plan_id="plan-pts-index", plan_revision=1)


@pytest.mark.parametrize("artifact_mode", ["compact_index", "legacy_canonical"])
def test_local_preview_and_verifier_accept_compact_index_and_legacy_canonical_and_reject_toctou(
    tmp_path: Path, artifact_mode: str,
) -> None:
    from subprocess import CompletedProcess
    from tests.vip_fvs.unit.test_local_preview import _auth
    from vip_fvs.local_preview import LocalPreviewAdapter, PreviewRefusal

    source = tmp_path / "source.mp4"
    original_bytes = b"V" * 4096
    source.write_bytes(original_bytes)
    ffprobe = tmp_path / "ffprobe"
    ffmpeg = tmp_path / "ffmpeg"
    ffprobe.write_bytes(b"probe-tool")
    ffmpeg.write_bytes(b"ffmpeg-tool")

    if artifact_mode == "compact_index":
        index_doc = {
            "schema": PROBE_PTS_INDEX_SCHEMA,
            "raw_probe_sha256": "b" * 64,
            "raw_probe_byte_count": 256,
            "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
            "frame_pts_by_stream": {"0": [0, 40, 80]},
            "packet_pts_by_stream": {"0": []},
        }
        evidence_path = tmp_path / "probe-pts-index.json"
        evidence_bytes = canonical_pts_index_bytes(index_doc)
    else:
        legacy_doc = {
            "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
            "frames": [
                {"stream_index": 0, "best_effort_timestamp": "0"},
                {"stream_index": 0, "best_effort_timestamp": "40"},
                {"stream_index": 0, "best_effort_timestamp": "80"},
            ],
            "packets": [],
        }
        evidence_path = tmp_path / "probe-canonical.json"
        evidence_bytes = (json.dumps(legacy_doc, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")

    evidence_path.write_bytes(evidence_bytes)
    evidence_digest = hashlib.sha256(evidence_bytes).hexdigest()

    artifacts = _preview_plan_with_evidence(tmp_path, evidence_path, evidence_digest)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    auth = _auth(artifacts, source, out_dir)

    def runner(argv, **kwargs):
        if argv[0].endswith("ffprobe"):
            return CompletedProcess(
                argv, 0,
                stdout=json.dumps({"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000", "duration_ts": 40}]}).encode(),
                stderr=b"",
            )
        Path(argv[-1]).write_bytes(b"rendered-preview-bytes")
        return CompletedProcess(argv, 0, stdout=b"", stderr=b"")

    adapter = LocalPreviewAdapter(runner=runner)
    preview = adapter.render_preview(
        artifacts,
        authorization=auth,
        source_path=source,
        output_root=out_dir,
        ffprobe_executable=ffprobe,
        ffmpeg_executable=ffmpeg,
        producer_attempt_id="prod-1",
    )
    assert preview.measured_source_pts == (0, 40, 80)

    verification = verify_preview(
        preview,
        source_path=source,
        attempt_id="verify-1",
        probe_runner=runner,
        plan_artifacts=artifacts,
        authorization=auth,
    )
    assert verification.status == "PASS"

    # Same-size single-byte mutation before verifier fails closed with SOURCE_DIGEST_MISMATCH.
    mutated = bytearray(original_bytes)
    mutated[100] ^= 0x01
    source.write_bytes(bytes(mutated))
    with pytest.raises(ValueError, match="SOURCE_DIGEST_MISMATCH"):
        verify_preview(
            preview,
            source_path=source,
            attempt_id="verify-2",
            probe_runner=runner,
            plan_artifacts=artifacts,
            authorization=auth,
        )

    # Restore source and test same-size single-byte TOCTOU mutation during render_preview.
    source.write_bytes(original_bytes)
    out_dir2 = tmp_path / "out2"
    out_dir2.mkdir()
    auth2 = _auth(artifacts, source, out_dir2)

    def toctou_runner(argv, **kwargs):
        if argv[0].endswith("ffprobe"):
            return CompletedProcess(
                argv, 0,
                stdout=json.dumps({"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000", "duration_ts": 40}]}).encode(),
                stderr=b"",
            )
        Path(argv[-1]).write_bytes(b"rendered-preview-bytes")
        source.write_bytes(bytes(mutated))
        return CompletedProcess(argv, 0, stdout=b"", stderr=b"")

    with pytest.raises(PreviewRefusal, match="SOURCE_DIGEST_MISMATCH"):
        LocalPreviewAdapter(runner=toctou_runner).render_preview(
            artifacts,
            authorization=auth2,
            source_path=source,
            output_root=out_dir2,
            ffprobe_executable=ffprobe,
            ffmpeg_executable=ffmpeg,
            producer_attempt_id="prod-2",
        )

