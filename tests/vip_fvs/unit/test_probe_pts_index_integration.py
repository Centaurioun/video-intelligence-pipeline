"""Integration-style unit tests for compact PTS index across probe, preview, and verifier."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from subprocess import CompletedProcess
from types import SimpleNamespace

import pytest

from tests.vip_fvs.unit.test_local_preview import _auth
from tests.vip_fvs.unit.test_real_plan import _bundle
from vip_fvs import real_source_probe
from vip_fvs._real_source_temporal import _frame_presentation_pts, _observed_pts
from vip_fvs._streaming_hash import stream_file_sha256
from vip_fvs.human_decision import create_human_decision
from vip_fvs.local_preview import LocalPreviewAdapter, PreviewRefusal
from vip_fvs.probe_pts_index import PROBE_PTS_INDEX_SCHEMA, canonical_pts_index_bytes
from vip_fvs.real_plan import build_real_edit_plan
from vip_fvs.real_preview_verifier import _evidence_facts, verify_preview
from vip_fvs.real_source_probe import (
    MeasuredProbeRefusal,
    assert_source_unchanged,
    probe_real_source,
)
from vip_fvs.review_bundle import ReviewBundle


def _write_source(tmp_path: Path, data: bytes, name: str = "source.mp4") -> Path:
    source_dir = tmp_path / "source"
    source_dir.mkdir(parents=True, exist_ok=True)
    source = source_dir / name
    source.write_bytes(data)
    return source


def _simple_probe_payload() -> bytes:
    return json.dumps({
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "frames": [{"stream_index": 0, "best_effort_timestamp": 40}],
    }).encode("utf-8")


def _write_fake_ffprobe_script(path: Path) -> None:
    path.write_text(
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
    path.chmod(0o700)


def _preview_plan_with_evidence(tmp_path: Path, evidence_path: Path, evidence_digest: str):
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


def _write_preview_evidence(tmp_path: Path, artifact_mode: str) -> tuple[Path, str]:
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
    return evidence_path, hashlib.sha256(evidence_bytes).hexdigest()


def _apply_optional_mutation(mutate_source: Path | None, mutated_bytes: bytes | None) -> None:
    if mutate_source is None:
        return
    if mutated_bytes is None:
        return
    mutate_source.write_bytes(mutated_bytes)


def _make_preview_runner(mutate_source: Path | None = None, mutated_bytes: bytes | None = None):
    def runner(argv, **kwargs):
        if argv[0].endswith("ffprobe"):
            stdout = json.dumps({
                "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000", "duration_ts": 40}],
            }).encode()
            return CompletedProcess(argv, 0, stdout=stdout, stderr=b"")
        Path(argv[-1]).write_bytes(b"rendered-preview-bytes")
        _apply_optional_mutation(mutate_source, mutated_bytes)
        return CompletedProcess(argv, 0, stdout=b"", stderr=b"")

    return runner


def _setup_preview_case(tmp_path: Path, artifact_mode: str) -> SimpleNamespace:
    source = tmp_path / "source.mp4"
    original_bytes = b"V" * 4096
    source.write_bytes(original_bytes)
    ffprobe = tmp_path / "ffprobe"
    ffmpeg = tmp_path / "ffmpeg"
    ffprobe.write_bytes(b"probe-tool")
    ffmpeg.write_bytes(b"ffmpeg-tool")
    evidence_path, evidence_digest = _write_preview_evidence(tmp_path, artifact_mode)
    artifacts = _preview_plan_with_evidence(tmp_path, evidence_path, evidence_digest)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    auth = _auth(artifacts, source, out_dir)
    return SimpleNamespace(
        source=source,
        original_bytes=original_bytes,
        ffprobe=ffprobe,
        ffmpeg=ffmpeg,
        artifacts=artifacts,
        out_dir=out_dir,
        auth=auth,
    )


@pytest.mark.parametrize(
    "raw_text",
    [
        "",
        "{",
        '{"streams": [{"index": 0}], "frames": [{"stream_index": 0, "pts": NaN}]}',
        '{"packets_and_frames": [{"type": "subtitle", "stream_index": 0, "pts": 40}]}',
        json.dumps({
            "frames": [{"stream_index": 0, "best_effort_timestamp": 40}],
            "packets_and_frames": [{"type": "frame", "stream_index": 0, "best_effort_timestamp": 41}],
        }),
    ],
)
def test_probe_real_source_refuses_malformed_raw_probe_streams(tmp_path: Path, raw_text: str) -> None:
    source = _write_source(tmp_path, b"synthetic video bytes")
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


def _assert_spooled_pts_tables(binding, index_path: Path, raw_sha: str) -> None:
    frame_pts = _frame_presentation_pts(binding)
    assert len(frame_pts) == 401
    assert frame_pts.count(40) == 2
    assert _observed_pts(binding) == tuple(range(0, 400 * 40, 40))

    meta, verifier_pts = _evidence_facts(index_path, binding.probe_digest, selected_stream=0)
    assert meta["schema"] == PROBE_PTS_INDEX_SCHEMA
    assert meta["raw_probe_sha256"] == raw_sha
    assert len(verifier_pts) == 801
    assert verifier_pts.count(40) == 3


def test_real_subprocess_spools_stdout_to_disk_and_writes_sealed_compact_index(tmp_path: Path) -> None:
    source = _write_source(tmp_path, b"synthetic video container bytes for spooling")
    fake_ffprobe = tmp_path / "fake-ffprobe"
    _write_fake_ffprobe_script(fake_ffprobe)

    binding = probe_real_source(
        source,
        executable=fake_ffprobe,
        timeout_seconds=10,
        source_revision_id="rev-spool",
        policy_identity="policy-spool",
        run_dir=tmp_path / "run",
    )
    assert binding.pts_index_artifact_ref is not None
    raw_path = Path(binding.raw_probe_artifact_ref)
    index_path = Path(binding.pts_index_artifact_ref)
    raw_size, raw_sha = stream_file_sha256(raw_path)
    index_size, index_sha = stream_file_sha256(index_path)

    assert raw_path.name == "probe-raw.json"
    assert index_path.name == "probe-pts-index.json"
    assert binding.pts_index_digest == binding.probe_digest
    assert binding.probe_digest == index_sha
    assert raw_sha == binding.raw_probe_digest
    assert index_size < raw_size
    assert "frames" not in binding.ffprobe_json
    assert "packets_and_frames" not in binding.ffprobe_json
    _assert_spooled_pts_tables(binding, index_path, raw_sha)


def test_verifier_rejects_digest_mismatch_and_invalid_compact_index(tmp_path: Path) -> None:
    valid_index = {
        "schema": PROBE_PTS_INDEX_SCHEMA,
        "raw_probe_sha256": "a" * 64,
        "raw_probe_byte_count": 128,
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "frame_pts_by_stream": {"0": [0, 40, 80]},
        "packet_pts_by_stream": {"0": [0, 40]},
    }
    valid_path = tmp_path / "probe-pts-index.json"
    valid_path.write_bytes(canonical_pts_index_bytes(valid_index))
    with pytest.raises(ValueError, match="EVIDENCE_DIGEST_MISMATCH"):
        _evidence_facts(valid_path, "0" * 64, selected_stream=0)

    bad_path = tmp_path / "bad-schema.json"
    bad_bytes = (json.dumps({**valid_index, "schema": "vip_fvs.probe_pts_index.v99"}) + "\n").encode("utf-8")
    bad_path.write_bytes(bad_bytes)
    with pytest.raises(ValueError, match="SOURCE_PTS_EVIDENCE_INVALID"):
        _evidence_facts(bad_path, hashlib.sha256(bad_bytes).hexdigest(), selected_stream=0)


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
    source = _write_source(tmp_path, b"immutable sealed source bytes")
    payload = _simple_probe_payload()
    runner = lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout=payload, stderr=b"")
    kwargs = {
        "executable": tmp_path / "ffprobe",
        "source_revision_id": "rev-seal",
        "policy_identity": "policy-seal",
        "run_dir": tmp_path / "run",
        "runner": runner,
    }

    first = probe_real_source(source, **kwargs)
    assert first.pts_index_artifact_ref is not None
    index_path = Path(first.pts_index_artifact_ref)
    raw_path = Path(first.raw_probe_artifact_ref)
    index_ino, raw_ino = index_path.stat().st_ino, raw_path.stat().st_ino

    second = probe_real_source(source, **kwargs)
    assert second.probe_digest == first.probe_digest
    assert index_path.stat().st_ino == index_ino
    assert raw_path.stat().st_ino == raw_ino

    index_path.write_bytes(b"tampered sealed index")
    with pytest.raises(MeasuredProbeRefusal, match="PROBE_ARTIFACT_CONFLICT"):
        probe_real_source(source, **kwargs)


def test_toctou_single_byte_mutation_during_ffprobe_refuses(tmp_path: Path) -> None:
    original = bytearray(b"A" * 4096)
    mutated = bytearray(original)
    mutated[2048] ^= 0x01
    src = _write_source(tmp_path, bytes(original), "src.mp4")
    payload = _simple_probe_payload()

    def mutating_runner(*args, **kwargs):
        src.write_bytes(bytes(mutated))
        return SimpleNamespace(returncode=0, stdout=payload, stderr=b"")

    with pytest.raises(MeasuredProbeRefusal, match="SOURCE_DIGEST_MISMATCH"):
        probe_real_source(
            src,
            executable=tmp_path / "ffprobe",
            source_revision_id="rev-toctou-1",
            policy_identity="policy-toctou",
            run_dir=tmp_path / "run",
            runner=mutating_runner,
        )


def test_toctou_single_byte_mutation_during_publication_refuses(tmp_path: Path, monkeypatch) -> None:
    original = bytearray(b"A" * 4096)
    mutated = bytearray(original)
    mutated[2048] ^= 0x01
    src = _write_source(tmp_path, bytes(original), "src.mp4")
    payload = _simple_probe_payload()
    orig_seal = real_source_probe._seal_probe_artifact

    def seal_and_flip(path: Path, data: bytes) -> None:
        orig_seal(path, data)
        if path.name == "probe-pts-index.json":
            src.write_bytes(bytes(mutated))

    monkeypatch.setattr(real_source_probe, "_seal_probe_artifact", seal_and_flip)
    with pytest.raises(MeasuredProbeRefusal, match="SOURCE_DIGEST_MISMATCH"):
        probe_real_source(
            src,
            executable=tmp_path / "ffprobe",
            source_revision_id="rev-toctou-2",
            policy_identity="policy-toctou",
            run_dir=tmp_path / "run",
            runner=lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout=payload, stderr=b""),
        )


def test_toctou_single_byte_mutation_after_probe_refuses_assert_source_unchanged(tmp_path: Path) -> None:
    original = bytearray(b"A" * 4096)
    mutated = bytearray(original)
    mutated[2048] ^= 0x01
    src = _write_source(tmp_path, bytes(original), "src.mp4")
    payload = _simple_probe_payload()

    binding = probe_real_source(
        src,
        executable=tmp_path / "ffprobe",
        source_revision_id="rev-toctou-3",
        policy_identity="policy-toctou",
        run_dir=tmp_path / "run",
        runner=lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout=payload, stderr=b""),
    )
    src.write_bytes(bytes(mutated))
    assert src.stat().st_size == binding.source_byte_count
    with pytest.raises(MeasuredProbeRefusal, match="SOURCE_DIGEST_MISMATCH"):
        assert_source_unchanged(binding)


@pytest.mark.parametrize("artifact_mode", ["compact_index", "legacy_canonical"])
def test_local_preview_and_verifier_accept_compact_index_and_legacy_canonical(
    tmp_path: Path, artifact_mode: str,
) -> None:
    case = _setup_preview_case(tmp_path, artifact_mode)
    runner = _make_preview_runner()
    preview = LocalPreviewAdapter(runner=runner).render_preview(
        case.artifacts,
        authorization=case.auth,
        source_path=case.source,
        output_root=case.out_dir,
        ffprobe_executable=case.ffprobe,
        ffmpeg_executable=case.ffmpeg,
        producer_attempt_id="prod-1",
    )
    assert preview.measured_source_pts == (0, 40, 80)

    verification = verify_preview(
        preview,
        source_path=case.source,
        attempt_id="verify-1",
        probe_runner=runner,
        plan_artifacts=case.artifacts,
        authorization=case.auth,
    )
    assert verification.status == "PASS"


@pytest.mark.parametrize("artifact_mode", ["compact_index", "legacy_canonical"])
def test_verifier_rejects_same_size_single_byte_toctou_mutation(
    tmp_path: Path, artifact_mode: str,
) -> None:
    case = _setup_preview_case(tmp_path, artifact_mode)
    runner = _make_preview_runner()
    preview = LocalPreviewAdapter(runner=runner).render_preview(
        case.artifacts,
        authorization=case.auth,
        source_path=case.source,
        output_root=case.out_dir,
        ffprobe_executable=case.ffprobe,
        ffmpeg_executable=case.ffmpeg,
        producer_attempt_id="prod-1",
    )
    mutated = bytearray(case.original_bytes)
    mutated[100] ^= 0x01
    case.source.write_bytes(bytes(mutated))

    with pytest.raises(ValueError, match="SOURCE_DIGEST_MISMATCH"):
        verify_preview(
            preview,
            source_path=case.source,
            attempt_id="verify-2",
            probe_runner=runner,
            plan_artifacts=case.artifacts,
            authorization=case.auth,
        )


@pytest.mark.parametrize("artifact_mode", ["compact_index", "legacy_canonical"])
def test_local_preview_rejects_same_size_single_byte_toctou_during_render(
    tmp_path: Path, artifact_mode: str,
) -> None:
    case = _setup_preview_case(tmp_path, artifact_mode)
    mutated = bytearray(case.original_bytes)
    mutated[100] ^= 0x01
    toctou_runner = _make_preview_runner(mutate_source=case.source, mutated_bytes=bytes(mutated))

    with pytest.raises(PreviewRefusal, match="SOURCE_DIGEST_MISMATCH"):
        LocalPreviewAdapter(runner=toctou_runner).render_preview(
            case.artifacts,
            authorization=case.auth,
            source_path=case.source,
            output_root=case.out_dir,
            ffprobe_executable=case.ffprobe,
            ffmpeg_executable=case.ffmpeg,
            producer_attempt_id="prod-2",
        )
