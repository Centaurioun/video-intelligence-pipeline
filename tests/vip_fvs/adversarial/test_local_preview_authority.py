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


def _sha256_bytes(data: bytes) -> str:
    import hashlib

    return hashlib.sha256(data).hexdigest()


def _receipt_record_template(
    output_root: Path, preview_path: Path, meta: dict, evidence: tuple[dict, dict],
) -> dict:
    from vip_fvs._preview_auth_io import canonical_json_bytes

    verifier, technical_qc = evidence
    attempt_id, run_id, source_revision_id = meta["attempt_id"], meta["run_id"], meta["source_revision_id"]
    out_sha, out_len = meta["out_sha"], meta["out_len"]
    src_sha, d = "a" * 64, "b" * 64
    return {
        "schema": "vip_fvs.real_preview_receipt.v1", "receipt_id": f"preview-receipt:{attempt_id}",
        "run_id": run_id, "attempt_id": attempt_id, "status": "SUCCEEDED",
        "scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW",
        "source": {"source_revision_id": source_revision_id, "source_sha256": src_sha,
                   "source_byte_count": 100, "selected_stream_index": 0, "timebase": {"num": 1, "den": 25}},
        "lifecycle": {"review_bundle_ref": str(output_root / "review-bundle.json"), "review_bundle_digest": d,
                      "review_bundle_dependency_digest": d, "decision_ref": str(output_root / "decision.json"),
                      "decision_digest": d, "plan_ref": str(output_root / "plan.json"),
                      "plan_digest": d, "placement_digest": d, "mapping_digest": d},
        "authorization": {"authorization_id": "auth-matrix-1", "authorization_digest": d,
                          "policy_identity": "policy:preview", "scope": "NON_PRODUCTION_PREVIEW"},
        "preview": {"output_ref": str(preview_path), "output_sha256": out_sha, "output_byte_count": out_len,
                    "source_sha256_before": src_sha, "source_sha256_after": src_sha,
                    "source_byte_count_before": 100, "source_byte_count_after": 100,
                    "source_start_pts": 0, "source_end_pts": 25, "preview_digest": d},
        "verifier": {"status": "PASS", "attempt_id": attempt_id,
                     "digest": _sha256_bytes(canonical_json_bytes(verifier) + b"\n"),
                     "artifact_ref": str(output_root / "verifier.json"), "evidence_class": "MEASURED"},
        "technical_qc": {"status": "PASS", "attempt_id": attempt_id,
                         "digest": _sha256_bytes(canonical_json_bytes(technical_qc) + b"\n"),
                         "artifact_ref": str(output_root / "technical-qc.json"), "evidence_class": "MEASURED"},
        "tooling": {"ffprobe_digest": d, "ffmpeg_digest": d, "configuration_digest": d},
        "production_eligible": False, "export_eligible": False,
        "NOT_OBSERVED": ["VISUALLY_OBSERVED", "AUDIO_OBSERVED"],
    }


def _make_valid_succeeded_real_bundle(
    output_root: Path,
    *,
    attempt_id: str = "attempt-matrix-1",
    run_id: str = "run-matrix-1",
    source_revision_id: str = "rev-matrix-1",
) -> tuple[dict, dict, dict, Path]:
    """Create a valid preview.mp4 plus matching verifier, technical_qc, and receipt records."""
    output_root.mkdir(parents=True, exist_ok=True)
    preview_path = output_root / "plan-matrix.preview.mp4"
    preview_bytes = b"synthetic-preview-payload"
    preview_path.write_bytes(preview_bytes)
    out_sha = _sha256_bytes(preview_bytes)
    verifier = {
        "status": "PASS", "attempt_id": attempt_id, "source_revision_id": source_revision_id,
        "source_sha256": "a" * 64, "output_sha256": out_sha,
        "artifact_id": f"verify:{attempt_id}", "independent_of_producer": True,
    }
    technical_qc = {
        "status": "PASS", "attempt_id": attempt_id, "verification_artifact_id": f"verify:{attempt_id}",
    }
    meta = {
        "attempt_id": attempt_id, "run_id": run_id, "source_revision_id": source_revision_id,
        "out_sha": out_sha, "out_len": len(preview_bytes),
    }
    record = _receipt_record_template(output_root, preview_path, meta, (verifier, technical_qc))
    return verifier, technical_qc, record, preview_path


def _sealed_receipt_bundle(tmp_path: Path, name: str = "out"):
    from vip_fvs._preview_auth_io import seal_preview_evidence_pair
    from vip_fvs.real_preview_receipt import RealPreviewReceipt, save_real_preview_receipt

    output_root = (tmp_path / name).resolve()
    verifier, technical_qc, receipt_record, _ = _make_valid_succeeded_real_bundle(output_root)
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
    from vip_fvs._preview_auth_io import seal_preview_evidence_pair
    from vip_fvs.real_preview_receipt import RealPreviewReceipt, save_real_preview_receipt

    output_root, _, _, receipt_record, receipt, receipt_path = _sealed_receipt_bundle(tmp_path)
    assert save_real_preview_receipt(receipt, receipt_path, authorized_output_root=output_root) == receipt_path
    differing = RealPreviewReceipt.create({**receipt_record, "run_id": "run-different"}, authorized_output_root=output_root)
    with pytest.raises(ValueError, match="sealed preview receipt differs"):
        save_real_preview_receipt(differing, receipt_path, authorized_output_root=output_root)

    mismatch_root = (tmp_path / "source-mismatch").resolve()
    v_bad, q_bad, r_bad, _ = _make_valid_succeeded_real_bundle(mismatch_root)
    v_bad["source_sha256"] = "f" * 64
    seal_preview_evidence_pair(v_bad, q_bad, output_root=mismatch_root)
    r_bad["verifier"]["digest"] = _sha256_bytes((mismatch_root / "verifier.json").read_bytes())
    with pytest.raises(ValueError, match="source identity mismatch"):
        RealPreviewReceipt.create(r_bad, authorized_output_root=mismatch_root)


def test_receipt_last_rejects_orphan_evidence_before_receipt(tmp_path: Path):
    """Orphan evidence files without a committed receipt must fail closed on load."""
    from vip_fvs._preview_auth_io import seal_preview_evidence_file, seal_preview_evidence_pair
    from vip_fvs.real_preview_receipt import load_real_preview_receipt

    output_root = (tmp_path / "out").resolve()
    verifier, technical_qc, _, _ = _make_valid_succeeded_real_bundle(output_root)
    receipt_path = output_root / "preview-receipt.json"

    seal_preview_evidence_file(verifier, output_root / "verifier.json", authorized_output_root=output_root)
    with pytest.raises(ValueError):
        load_real_preview_receipt(receipt_path, authorized_output_root=output_root)
    seal_preview_evidence_pair(verifier, technical_qc, output_root=output_root)
    with pytest.raises(ValueError):
        load_real_preview_receipt(receipt_path, authorized_output_root=output_root)


def test_receipt_durability_error_preserves_visible_receipt_and_allows_retry(monkeypatch, tmp_path: Path):
    """Parent-dir fsync failure after receipt visibility preserves the receipt and supports retry."""
    import os
    import stat
    from vip_fvs._preview_auth_io import seal_preview_evidence_pair
    from vip_fvs.real_preview_receipt import (
        RealPreviewReceipt, ReceiptDurabilityError, load_real_preview_receipt, save_real_preview_receipt,
    )

    output_root = (tmp_path / "out").resolve()
    verifier, technical_qc, receipt_record, _ = _make_valid_succeeded_real_bundle(output_root)
    seal_preview_evidence_pair(verifier, technical_qc, output_root=output_root)
    receipt = RealPreviewReceipt.create(receipt_record, authorized_output_root=output_root)
    receipt_path, real_fsync = output_root / "preview-receipt.json", os.fsync

    def fail_on_dir_fsync(fd: int) -> None:
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            raise OSError("simulated dir fsync failure")
        real_fsync(fd)

    monkeypatch.setattr(os, "fsync", fail_on_dir_fsync)
    with pytest.raises(ReceiptDurabilityError, match="RECEIPT_VISIBLE_DURABILITY_UNCONFIRMED") as exc_info:
        save_real_preview_receipt(receipt, receipt_path, authorized_output_root=output_root)
    assert exc_info.value.receipt_visible is True and exc_info.value.durability_confirmed is False
    assert exc_info.value.receipt_path == receipt_path
    assert load_real_preview_receipt(receipt_path, authorized_output_root=output_root).record_digest == receipt.record_digest

    dir_fsyncs: list[int] = []
    monkeypatch.setattr(os, "fsync", lambda fd: (dir_fsyncs.append(fd) if stat.S_ISDIR(os.fstat(fd).st_mode) else None, real_fsync(fd)))
    assert seal_preview_evidence_pair(verifier, technical_qc, output_root=output_root) == (
        output_root / "verifier.json", output_root / "technical-qc.json",
    )
    assert save_real_preview_receipt(receipt, receipt_path, authorized_output_root=output_root) == receipt_path
    assert len(dir_fsyncs) >= 3


def test_evidence_dir_fsync_failure_is_not_swallowed_and_blocks_receipt(monkeypatch, tmp_path: Path):
    """Evidence parent-directory fsync failures must propagate rather than being swallowed."""
    import os
    from vip_fvs._preview_auth_io import seal_preview_evidence_pair

    output_root = (tmp_path / "out").resolve()
    verifier, technical_qc, _, _ = _make_valid_succeeded_real_bundle(output_root)
    real_open = os.open

    def fail_dir_open(path, flags, *args, **kwargs):
        if Path(path) == output_root:
            raise OSError("simulated dir open failure")
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", fail_dir_open)
    with pytest.raises(OSError, match="simulated dir open failure"):
        seal_preview_evidence_pair(verifier, technical_qc, output_root=output_root)
    assert not (output_root / "preview-receipt.json").exists()


def test_concurrent_identical_writers_succeed_cleanly(tmp_path: Path):
    """Concurrent identical writers converge cleanly on the same sealed receipt."""
    from concurrent.futures import ThreadPoolExecutor
    from vip_fvs._preview_auth_io import seal_preview_evidence_pair
    from vip_fvs.real_preview_receipt import RealPreviewReceipt, load_real_preview_receipt, save_real_preview_receipt

    output_root = (tmp_path / "concurrent-identical").resolve()
    verifier, technical_qc, receipt_record, _ = _make_valid_succeeded_real_bundle(output_root)
    receipt_path = output_root / "preview-receipt.json"

    def publish_identical(_idx: int) -> str:
        seal_preview_evidence_pair(verifier, technical_qc, output_root=output_root)
        receipt = RealPreviewReceipt.create(receipt_record, authorized_output_root=output_root)
        save_real_preview_receipt(receipt, receipt_path, authorized_output_root=output_root)
        return receipt.record_digest

    with ThreadPoolExecutor(max_workers=6) as pool:
        digests = list(pool.map(publish_identical, range(6)))
    assert len(set(digests)) == 1
    assert load_real_preview_receipt(receipt_path, authorized_output_root=output_root).record_digest == digests[0]


def test_concurrent_conflicting_writers_fail_closed(tmp_path: Path):
    """Conflicting concurrent writers allow one winner and fail closed for conflicting writes."""
    from concurrent.futures import ThreadPoolExecutor
    from vip_fvs._preview_auth_io import seal_preview_evidence_pair
    from vip_fvs.real_preview_receipt import RealPreviewReceipt, load_real_preview_receipt, save_real_preview_receipt

    conflict_root = (tmp_path / "concurrent-conflict").resolve()
    v1, q1, r1, _ = _make_valid_succeeded_real_bundle(conflict_root, attempt_id="attempt-a", run_id="run-a")
    v2, q2, _, _ = _make_valid_succeeded_real_bundle(conflict_root, attempt_id="attempt-b", run_id="run-b")
    seal_preview_evidence_pair(v1, q1, output_root=conflict_root)
    receipt_path = conflict_root / "preview-receipt.json"
    rec1 = RealPreviewReceipt.create(r1, authorized_output_root=conflict_root)
    rec1_alt = RealPreviewReceipt.create({**r1, "run_id": "run-conflict"}, authorized_output_root=conflict_root)

    def race_receipt(rec: RealPreviewReceipt) -> str:
        try:
            save_real_preview_receipt(rec, receipt_path, authorized_output_root=conflict_root)
            return f"ok:{rec.record['run_id']}"
        except ValueError as exc:
            return f"err:{exc}"

    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(race_receipt, [rec1, rec1_alt, rec1, rec1_alt]))
    ok_runs = {item.split(":", 1)[1] for item in outcomes if item.startswith("ok:")}
    assert len(ok_runs) == 1 and any(item.startswith("err:") for item in outcomes)
    with pytest.raises(ValueError, match="sealed preview evidence differs"):
        seal_preview_evidence_pair(v2, q2, output_root=conflict_root)
    assert load_real_preview_receipt(receipt_path, authorized_output_root=conflict_root).record["run_id"] in ok_runs


def test_preexisting_minimal_valid_receipt_remains_compatible(tmp_path: Path):
    """Pre-existing valid receipts with minimal PASS/attempt_id evidence files remain accepted."""
    from vip_fvs.real_preview_receipt import RealPreviewReceipt, load_real_preview_receipt, save_real_preview_receipt

    output_root = (tmp_path / "legacy-compat").resolve()
    _, _, record, _ = _make_valid_succeeded_real_bundle(
        output_root, attempt_id="legacy-attempt-1", run_id="legacy-run-1", source_revision_id="legacy-rev",
    )
    minimal_bytes = b'{"status":"PASS","attempt_id":"legacy-attempt-1"}\n'
    (output_root / "verifier.json").write_bytes(minimal_bytes)
    (output_root / "technical-qc.json").write_bytes(minimal_bytes)
    record["verifier"]["digest"] = _sha256_bytes(minimal_bytes)
    record["technical_qc"]["digest"] = _sha256_bytes(minimal_bytes)

    receipt = RealPreviewReceipt.create(record, authorized_output_root=output_root)
    receipt_path = save_real_preview_receipt(receipt, output_root / "preview-receipt.json", authorized_output_root=output_root)
    assert load_real_preview_receipt(receipt_path, authorized_output_root=output_root).record_digest == receipt.record_digest

