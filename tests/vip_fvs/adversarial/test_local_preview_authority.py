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


def _sealed_receipt_bundle(tmp_path: Path, name: str = "out"):
    from tests.vip_fvs.integration.test_preview_evidence_durability import make_valid_succeeded_real_bundle
    from vip_fvs._preview_auth_io import seal_preview_evidence_pair
    from vip_fvs.real_preview_receipt import RealPreviewReceipt, save_real_preview_receipt

    output_root = (tmp_path / name).resolve()
    verifier, technical_qc, receipt_record, _ = make_valid_succeeded_real_bundle(output_root)
    seal_preview_evidence_pair(verifier, technical_qc, output_root=output_root)
    receipt = RealPreviewReceipt.create(receipt_record, authorized_output_root=output_root)
    receipt_path = save_real_preview_receipt(
        receipt, output_root / "preview-receipt.json", authorized_output_root=output_root,
    )
    return output_root, verifier, technical_qc, receipt_record, receipt, receipt_path


def test_receipt_rejects_attempt_mismatch_and_symlink_targets(tmp_path: Path):
    """Evidence pair attempt mismatch and symlink or dangling-symlink receipt targets fail closed."""
    from vip_fvs._preview_auth_io import seal_preview_evidence_pair
    from vip_fvs.real_preview_receipt import load_real_preview_receipt, save_real_preview_receipt

    output_root, verifier, technical_qc, _, receipt, receipt_path = _sealed_receipt_bundle(tmp_path)
    with pytest.raises(ValueError, match="attempt_id mismatch"):
        seal_preview_evidence_pair(
            verifier, {**technical_qc, "attempt_id": "different-attempt"}, output_root=output_root,
        )

    sym_receipt = output_root / "sym-receipt.json"
    sym_receipt.symlink_to(receipt_path)
    with pytest.raises(ValueError, match="symlink"):
        load_real_preview_receipt(sym_receipt, authorized_output_root=output_root)
    with pytest.raises(ValueError, match="symlink"):
        save_real_preview_receipt(receipt, sym_receipt, authorized_output_root=output_root)

    victim = tmp_path / "victim-receipt.json"
    dangling = output_root / "dangling-receipt.json"
    dangling.symlink_to(victim)
    with pytest.raises(ValueError, match="symlink"):
        save_real_preview_receipt(receipt, dangling, authorized_output_root=output_root)
    assert not victim.exists()


def test_receipt_rejects_non_regular_and_out_of_root_targets(tmp_path: Path):
    """Directories, FIFOs, and out-of-root receipt targets fail closed."""
    import os
    from vip_fvs.real_preview_receipt import load_real_preview_receipt, save_real_preview_receipt

    output_root, _, _, _, receipt, _ = _sealed_receipt_bundle(tmp_path)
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

    with pytest.raises(ValueError, match="outside authorized output root"):
        save_real_preview_receipt(receipt, tmp_path / "outside-receipt.json", authorized_output_root=output_root)


def test_receipt_rejects_symlinked_and_tampered_evidence_files(tmp_path: Path):
    """Symlinked or tampered verifier/QC evidence artifacts are rejected on receipt load."""
    from vip_fvs.real_preview_receipt import load_real_preview_receipt

    output_root, _, _, _, _, receipt_path = _sealed_receipt_bundle(tmp_path)
    real_verifier = output_root / "verifier-real.json"
    (output_root / "verifier.json").rename(real_verifier)
    (output_root / "verifier.json").symlink_to(real_verifier)
    with pytest.raises(ValueError, match="symlink"):
        load_real_preview_receipt(receipt_path, authorized_output_root=output_root)
    (output_root / "verifier.json").unlink()
    real_verifier.rename(output_root / "verifier.json")

    (output_root / "technical-qc.json").write_bytes(b'{"status":"PASS","attempt_id":"attempt-matrix-1","tampered":true}\n')
    with pytest.raises(ValueError, match="artifact digest"):
        load_real_preview_receipt(receipt_path, authorized_output_root=output_root)


def test_receipt_rejects_source_identity_mismatch_and_conflicting_overwrite(tmp_path: Path):
    """Source identity mismatch inside evidence and conflicting receipt overwrites fail closed."""
    import hashlib
    from tests.vip_fvs.integration.test_preview_evidence_durability import make_valid_succeeded_real_bundle
    from vip_fvs._preview_auth_io import seal_preview_evidence_pair
    from vip_fvs.real_preview_receipt import RealPreviewReceipt, save_real_preview_receipt

    output_root, _, _, receipt_record, receipt, receipt_path = _sealed_receipt_bundle(tmp_path)
    assert save_real_preview_receipt(receipt, receipt_path, authorized_output_root=output_root) == receipt_path
    differing = RealPreviewReceipt.create({**receipt_record, "run_id": "run-different"}, authorized_output_root=output_root)
    with pytest.raises(ValueError, match="sealed preview receipt differs"):
        save_real_preview_receipt(differing, receipt_path, authorized_output_root=output_root)

    mismatch_root = (tmp_path / "source-mismatch").resolve()
    v_bad, q_bad, r_bad, _ = make_valid_succeeded_real_bundle(mismatch_root)
    v_bad["source_sha256"] = "f" * 64
    seal_preview_evidence_pair(v_bad, q_bad, output_root=mismatch_root)
    r_bad["verifier"]["digest"] = hashlib.sha256((mismatch_root / "verifier.json").read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="source identity mismatch"):
        RealPreviewReceipt.create(r_bad, authorized_output_root=mismatch_root)

