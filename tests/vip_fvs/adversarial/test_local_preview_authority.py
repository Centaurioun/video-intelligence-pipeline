"""Adversarial authority checks for the local-only preview seam."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
from subprocess import CompletedProcess

import pytest

from vip_fvs.local_preview import LocalPreviewAdapter, PreviewRefusal
from tests.vip_fvs.unit.test_local_preview import _auth, _plan


class RecordingRunner:
    def __init__(self, *, duplicate_stream: bool = False):
        self.calls: list[list[str]] = []
        self.duplicate_stream = duplicate_stream

    def __call__(self, argv, **kwargs):
        self.calls.append(list(argv))
        if argv[0].endswith("ffprobe"):
            streams = [{"index": 0, "codec_type": "video", "time_base": "1/1000"}]
            if self.duplicate_stream:
                streams.append(dict(streams[0]))
            return CompletedProcess(argv, 0, stdout=json.dumps({"streams": streams}).encode(), stderr=b"")
        Path(argv[-1]).write_bytes(b"preview-bytes")
        return CompletedProcess(argv, 0, stdout=b"", stderr=b"")


def _paths(tmp_path: Path):
    source, output = tmp_path / "source.mp4", tmp_path / "previews"
    source.write_bytes((Path(tempfile.gettempdir()) / "vip-fvs-v3-plan-fixture.mp4").read_bytes())
    ffprobe, ffmpeg = tmp_path / "ffprobe", tmp_path / "ffmpeg"
    ffprobe.write_bytes(b"probe-tool")
    ffmpeg.write_bytes(b"ffmpeg-tool")
    return source, output, ffprobe, ffmpeg


def test_authorization_pins_tool_identity_and_config_before_subprocess(monkeypatch, tmp_path: Path):
    artifacts = _plan(monkeypatch)
    source, output, ffprobe, ffmpeg = _paths(tmp_path)
    auth = _auth(artifacts, source, output)
    tampered = auth.__class__.create(
        **{**{k: v for k, v in auth.__dict__.items() if k != "record_digest"}, "ffmpeg_tool_digest": "0" * 64}
    )
    runner = RecordingRunner()
    with pytest.raises(PreviewRefusal, match="TOOL_IDENTITY_MISMATCH"):
        LocalPreviewAdapter(runner=runner).render_preview(
            artifacts, authorization=tampered, source_path=source, output_root=output,
            ffprobe_executable=ffprobe, ffmpeg_executable=ffmpeg,
        )
    assert runner.calls == []


def test_authorization_rejects_configuration_digest_drift_before_subprocess(monkeypatch, tmp_path: Path):
    artifacts = _plan(monkeypatch)
    source, output, ffprobe, ffmpeg = _paths(tmp_path)
    auth = _auth(artifacts, source, output)
    tampered = auth.__class__.create(
        **{**{k: v for k, v in auth.__dict__.items() if k != "record_digest"}, "tool_config_digest": "0" * 64}
    )
    runner = RecordingRunner()
    with pytest.raises(PreviewRefusal, match="TOOL_CONFIG_MISMATCH"):
        LocalPreviewAdapter(runner=runner).render_preview(
            artifacts, authorization=tampered, source_path=source, output_root=output,
            ffprobe_executable=ffprobe, ffmpeg_executable=ffmpeg,
        )
    assert runner.calls == []


def test_duplicate_selected_stream_records_fail_closed(monkeypatch, tmp_path: Path):
    artifacts = _plan(monkeypatch)
    source, output, ffprobe, ffmpeg = _paths(tmp_path)
    runner = RecordingRunner(duplicate_stream=True)
    with pytest.raises(PreviewRefusal, match="PROBE_MISMATCH"):
        LocalPreviewAdapter(runner=runner).render_preview(
            artifacts, authorization=_auth(artifacts, source, output), source_path=source,
            output_root=output, ffprobe_executable=ffprobe, ffmpeg_executable=ffmpeg,
        )
    assert len(runner.calls) == 1
    assert not output.exists() or not any(output.iterdir())


def test_receipt_rejects_symlinks_non_regular_out_of_root_and_source_mismatch(tmp_path: Path):
    """Public receipt entry points reject symlinks, FIFOs/dirs, out-of-root, and source mismatches."""
    import hashlib
    import os

    from tests.vip_fvs.integration.test_real_preview_cli import _make_valid_succeeded_real_bundle
    from vip_fvs._preview_auth_io import seal_preview_evidence_pair
    from vip_fvs.real_preview_receipt import (
        RealPreviewReceipt,
        load_real_preview_receipt,
        save_real_preview_receipt,
    )

    output_root = (tmp_path / "out").resolve()
    verifier, technical_qc, receipt_record, _ = _make_valid_succeeded_real_bundle(output_root)
    with pytest.raises(ValueError, match="attempt_id mismatch"):
        seal_preview_evidence_pair(
            verifier,
            {**technical_qc, "attempt_id": "different-attempt"},
            output_root=output_root,
        )
    seal_preview_evidence_pair(verifier, technical_qc, output_root=output_root)
    receipt = RealPreviewReceipt.create(receipt_record, authorized_output_root=output_root)
    receipt_path = save_real_preview_receipt(
        receipt, output_root / "preview-receipt.json", authorized_output_root=output_root,
    )

    # 1. Symlink receipt path is rejected on load and save.
    sym_receipt = output_root / "sym-receipt.json"
    sym_receipt.symlink_to(receipt_path)
    with pytest.raises(ValueError, match="symlink"):
        load_real_preview_receipt(sym_receipt, authorized_output_root=output_root)
    with pytest.raises(ValueError, match="symlink"):
        save_real_preview_receipt(receipt, sym_receipt, authorized_output_root=output_root)

    # 2. Dangling symlink target is rejected on save without creating victim file.
    victim = tmp_path / "victim-receipt.json"
    dangling = output_root / "dangling-receipt.json"
    dangling.symlink_to(victim)
    with pytest.raises(ValueError, match="symlink"):
        save_real_preview_receipt(receipt, dangling, authorized_output_root=output_root)
    assert not victim.exists()

    # 3. Non-regular receipt target (directory and FIFO) is rejected.
    dir_receipt = output_root / "dir-receipt.json"
    dir_receipt.mkdir()
    with pytest.raises(ValueError, match="regular file"):
        save_real_preview_receipt(receipt, dir_receipt, authorized_output_root=output_root)
    with pytest.raises(ValueError, match="regular file"):
        load_real_preview_receipt(dir_receipt, authorized_output_root=output_root)

    fifo_receipt = output_root / "fifo-receipt.json"
    os.mkfifo(fifo_receipt)
    with pytest.raises(ValueError, match="regular file"):
        load_real_preview_receipt(fifo_receipt, authorized_output_root=output_root)

    # 4. Out-of-root receipt target is rejected when authorized_output_root is enforced.
    outside_receipt = tmp_path / "outside-receipt.json"
    with pytest.raises(ValueError, match="outside authorized output root"):
        save_real_preview_receipt(receipt, outside_receipt, authorized_output_root=output_root)

    # 5. Symlinked evidence artifact inside output_root is rejected on load/create.
    real_verifier = output_root / "verifier-real.json"
    (output_root / "verifier.json").rename(real_verifier)
    (output_root / "verifier.json").symlink_to(real_verifier)
    with pytest.raises(ValueError, match="symlink"):
        load_real_preview_receipt(receipt_path, authorized_output_root=output_root)
    (output_root / "verifier.json").unlink()
    real_verifier.rename(output_root / "verifier.json")

    # 6. Tampered evidence file is rejected on load.
    original_qc_bytes = (output_root / "technical-qc.json").read_bytes()
    (output_root / "technical-qc.json").write_bytes(b'{"status":"PASS","attempt_id":"attempt-matrix-1","tampered":true}\n')
    with pytest.raises(ValueError, match="artifact digest"):
        load_real_preview_receipt(receipt_path, authorized_output_root=output_root)
    (output_root / "technical-qc.json").write_bytes(original_qc_bytes)

    # 7. Source identity mismatch inside verifier.json is rejected even when digest matches.
    mismatch_root = (tmp_path / "source-mismatch").resolve()
    v_bad, q_bad, r_bad, _ = _make_valid_succeeded_real_bundle(mismatch_root)
    v_bad["source_sha256"] = "f" * 64
    seal_preview_evidence_pair(v_bad, q_bad, output_root=mismatch_root)
    r_bad["verifier"]["digest"] = hashlib.sha256((mismatch_root / "verifier.json").read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="source identity mismatch"):
        RealPreviewReceipt.create(r_bad, authorized_output_root=mismatch_root)

    # 8. Receipt collision: identical retry succeeds, differing receipt fails closed.
    assert save_real_preview_receipt(receipt, receipt_path, authorized_output_root=output_root) == receipt_path
    differing = RealPreviewReceipt.create({**receipt_record, "run_id": "run-different"}, authorized_output_root=output_root)
    with pytest.raises(ValueError, match="sealed preview receipt differs"):
        save_real_preview_receipt(differing, receipt_path, authorized_output_root=output_root)

