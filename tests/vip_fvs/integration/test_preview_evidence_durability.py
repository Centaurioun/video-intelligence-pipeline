"""Integration tests for atomic preview evidence sealing and receipt-last durability."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import stat
from types import SimpleNamespace
from typing import Any

import pytest

from vip_fvs import (
    cli,
    local_preview,
    real_plan,
    real_preview_qc,
    real_preview_receipt,
    real_preview_verifier,
)
from vip_fvs._preview_auth_io import (
    canonical_json_bytes,
    seal_preview_evidence_file,
    seal_preview_evidence_pair,
)
from vip_fvs.real_preview_receipt import (
    RealPreviewReceipt,
    ReceiptDurabilityError,
    load_real_preview_receipt,
    save_real_preview_receipt,
)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _bundle_evidence_records(
    *,
    attempt_id: str,
    source_revision_id: str,
    src_sha: str,
    output_sha: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    verifier = {
        "status": "PASS",
        "attempt_id": attempt_id,
        "source_revision_id": source_revision_id,
        "source_sha256": src_sha,
        "output_sha256": output_sha,
        "artifact_id": f"verify:{attempt_id}",
        "independent_of_producer": True,
    }
    technical_qc = {
        "status": "PASS",
        "attempt_id": attempt_id,
        "verification_artifact_id": f"verify:{attempt_id}",
    }
    return verifier, technical_qc


def _build_receipt_record(
    output_root: Path,
    preview_path: Path,
    *,
    attempt_id: str,
    run_id: str,
    source_revision_id: str,
    src_sha: str,
    output_sha: str,
    output_byte_count: int,
    verifier_digest: str,
    qc_digest: str,
) -> dict[str, Any]:
    d = "b" * 64
    return {
        "schema": "vip_fvs.real_preview_receipt.v1",
        "receipt_id": f"preview-receipt:{attempt_id}",
        "run_id": run_id,
        "attempt_id": attempt_id,
        "status": "SUCCEEDED",
        "scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW",
        "source": {
            "source_revision_id": source_revision_id, "source_sha256": src_sha,
            "source_byte_count": 100, "selected_stream_index": 0, "timebase": {"num": 1, "den": 25},
        },
        "lifecycle": {
            "review_bundle_ref": str(output_root / "review-bundle.json"), "review_bundle_digest": d,
            "review_bundle_dependency_digest": d, "decision_ref": str(output_root / "decision.json"),
            "decision_digest": d, "plan_ref": str(output_root / "plan.json"),
            "plan_digest": d, "placement_digest": d, "mapping_digest": d,
        },
        "authorization": {
            "authorization_id": "auth-matrix-1", "authorization_digest": d,
            "policy_identity": "policy:preview", "scope": "NON_PRODUCTION_PREVIEW",
        },
        "preview": {
            "output_ref": str(preview_path), "output_sha256": output_sha,
            "output_byte_count": output_byte_count, "source_sha256_before": src_sha,
            "source_sha256_after": src_sha, "source_byte_count_before": 100,
            "source_byte_count_after": 100, "source_start_pts": 0, "source_end_pts": 25,
            "preview_digest": d,
        },
        "verifier": {
            "status": "PASS", "attempt_id": attempt_id, "digest": verifier_digest,
            "artifact_ref": str(output_root / "verifier.json"), "evidence_class": "MEASURED",
        },
        "technical_qc": {
            "status": "PASS", "attempt_id": attempt_id, "digest": qc_digest,
            "artifact_ref": str(output_root / "technical-qc.json"), "evidence_class": "MEASURED",
        },
        "tooling": {"ffprobe_digest": d, "ffmpeg_digest": d, "configuration_digest": d},
        "production_eligible": False,
        "export_eligible": False,
        "NOT_OBSERVED": ["VISUALLY_OBSERVED", "AUDIO_OBSERVED"],
    }


def make_valid_succeeded_real_bundle(
    output_root: Path,
    *,
    attempt_id: str = "attempt-matrix-1",
    run_id: str = "run-matrix-1",
    source_revision_id: str = "rev-matrix-1",
    source_sha256: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], Path]:
    """Create a valid preview.mp4 plus matching verifier, technical_qc, and receipt records."""
    output_root.mkdir(parents=True, exist_ok=True)
    preview_path = output_root / "plan-matrix.preview.mp4"
    preview_bytes = b"synthetic-preview-payload"
    preview_path.write_bytes(preview_bytes)
    output_sha = _sha256_bytes(preview_bytes)
    src_sha = source_sha256 or ("a" * 64)
    verifier, technical_qc = _bundle_evidence_records(
        attempt_id=attempt_id,
        source_revision_id=source_revision_id,
        src_sha=src_sha,
        output_sha=output_sha,
    )
    receipt_record = _build_receipt_record(
        output_root,
        preview_path,
        attempt_id=attempt_id,
        run_id=run_id,
        source_revision_id=source_revision_id,
        src_sha=src_sha,
        output_sha=output_sha,
        output_byte_count=len(preview_bytes),
        verifier_digest=_sha256_bytes(canonical_json_bytes(verifier) + b"\n"),
        qc_digest=_sha256_bytes(canonical_json_bytes(technical_qc) + b"\n"),
    )
    return verifier, technical_qc, receipt_record, preview_path


def _make_cli_auth_fixture(monkeypatch, tmp_path: Path) -> tuple[Path, Path, dict[str, Any], SimpleNamespace]:
    output_root = (tmp_path / "out").resolve()
    output_root.mkdir()
    artifacts = SimpleNamespace(plan=SimpleNamespace(plan_scope="REAL", digest="a" * 64))
    monkeypatch.setattr(real_plan, "load_real_plan", lambda _path: artifacts)
    auth = local_preview.PreviewAuthorization.create(
        authorization_id="cli-auth", policy_identity="policy", scope="NON_PRODUCTION_PREVIEW",
        plan_digest="a" * 64, source_revision_id="rev-1", source_sha256="b" * 64,
        placement_digest="c" * 64, mapping_digest="d" * 64, output_root=output_root,
        ffprobe_tool_digest="e" * 64, ffmpeg_tool_digest="f" * 64, tool_config_digest="0" * 64,
    )
    record = {**auth.__dict__, "output_root": str(output_root)}
    valid_auth_path = tmp_path / "valid-auth.json"
    valid_auth_path.write_text(json.dumps(record, sort_keys=True) + "\n", encoding="utf-8")
    base_args = SimpleNamespace(
        plan=str(tmp_path / "plan.json"), source=str(tmp_path / "source.mp4"),
        output_root=str(output_root), authorization=str(valid_auth_path),
        ffprobe_executable="ffprobe", ffmpeg_executable="ffmpeg",
        attempt_id="attempt-1", run_id="run-1", receipt_path=None,
    )
    return output_root, valid_auth_path, record, base_args


def test_seal_preview_evidence_file_atomic_canonical_and_idempotent(tmp_path: Path):
    output_root = tmp_path / "out"
    output_root.mkdir()
    target = output_root / "verifier.json"
    record = {"b": 2, "a": 1, "status": "PASS"}

    assert seal_preview_evidence_file(record, target, authorized_output_root=output_root) == target
    expected_bytes = canonical_json_bytes(record) + b"\n"
    assert target.read_bytes() == expected_bytes
    assert [p.name for p in output_root.iterdir()] == ["verifier.json"]
    assert seal_preview_evidence_file(record, target, authorized_output_root=output_root) == target

    with pytest.raises(ValueError, match="sealed preview evidence differs"):
        seal_preview_evidence_file({"a": 1, "b": 999}, target, authorized_output_root=output_root)
    assert target.read_bytes() == expected_bytes
    assert [p.name for p in output_root.iterdir()] == ["verifier.json"]


def test_seal_preview_evidence_file_rejects_symlinks_non_regular_escape_and_cleans_temp(monkeypatch, tmp_path: Path):
    output_root = tmp_path / "out"
    output_root.mkdir()
    record = {"b": 2, "a": 1, "status": "PASS"}

    victim = tmp_path / "victim.json"
    victim.write_text("do-not-overwrite\n", encoding="utf-8")
    sym_target = output_root / "technical-qc.json"
    sym_target.symlink_to(victim)
    with pytest.raises(ValueError, match="symlink"):
        seal_preview_evidence_file(record, sym_target, authorized_output_root=output_root)
    assert victim.read_text(encoding="utf-8") == "do-not-overwrite\n"

    sym_dir = tmp_path / "link-out"
    sym_dir.symlink_to(output_root)
    with pytest.raises(ValueError, match="symlink"):
        seal_preview_evidence_file(record, sym_dir / "nested.json")

    dir_target = output_root / "not-a-file.json"
    dir_target.mkdir()
    with pytest.raises(ValueError, match="regular file"):
        seal_preview_evidence_file(record, dir_target, authorized_output_root=output_root)
    with pytest.raises(ValueError, match="outside authorized output root"):
        seal_preview_evidence_file(record, tmp_path / "escape.json", authorized_output_root=output_root)

    fail_target = output_root / "link-fail.json"
    monkeypatch.setattr(os, "link", lambda _src, _dst: (_ for _ in ()).throw(OSError("simulated link error")))
    with pytest.raises(OSError, match="simulated link error"):
        seal_preview_evidence_file(record, fail_target, authorized_output_root=output_root)
    assert not any(p.name.startswith(".link-fail.json.") for p in output_root.iterdir())


def test_preview_real_rejects_stripped_and_symlink_auth(monkeypatch, tmp_path: Path):
    _, valid_auth_path, record, base_args = _make_cli_auth_fixture(monkeypatch, tmp_path)

    stripped_auth_path = tmp_path / "stripped-auth.json"
    stripped_auth_path.write_text(
        json.dumps({k: v for k, v in record.items() if k != "record_digest"}) + "\n", encoding="utf-8"
    )
    args_stripped = SimpleNamespace(**{**vars(base_args), "authorization": str(stripped_auth_path)})
    with pytest.raises(ValueError, match="record_digest"):
        cli._preview_real(args_stripped)

    symlink_auth_path = tmp_path / "symlink-auth.json"
    symlink_auth_path.symlink_to(valid_auth_path)
    args_symlink = SimpleNamespace(**{**vars(base_args), "authorization": str(symlink_auth_path)})
    with pytest.raises(ValueError, match="symlink"):
        cli._preview_real(args_symlink)


def test_preview_real_rejects_existing_differing_evidence_before_receipt(monkeypatch, tmp_path: Path):
    output_root, _, _, args_valid = _make_cli_auth_fixture(monkeypatch, tmp_path)
    existing_verifier = output_root / "verifier.json"
    existing_verifier.write_text('{"status":"PRIOR"}\n', encoding="utf-8")
    receipt_saved: list[Any] = []

    class PreviewAdapterDouble:
        def render_preview(self, _rendered, **_kwargs):
            return SimpleNamespace(output_path=output_root / "preview.mp4")

    monkeypatch.setattr(local_preview, "LocalPreviewAdapter", PreviewAdapterDouble)
    monkeypatch.setattr(
        real_preview_verifier, "verify_preview",
        lambda *_a, **_k: SimpleNamespace(status="PASS", to_record=lambda: {"status": "PASS"}),
    )
    monkeypatch.setattr(
        real_preview_qc, "TechnicalQC",
        SimpleNamespace(evaluate=staticmethod(lambda _v: SimpleNamespace(status="PASS", to_record=lambda: {"status": "PASS"}))),
    )
    monkeypatch.setattr(real_preview_receipt, "save_real_preview_receipt", lambda *a, **k: receipt_saved.append((a, k)))

    with pytest.raises(ValueError, match="sealed preview evidence differs"):
        cli._preview_real(args_valid)
    assert existing_verifier.read_text(encoding="utf-8") == '{"status":"PRIOR"}\n'
    assert receipt_saved == []


def test_receipt_last_rejects_orphan_evidence_before_receipt(tmp_path: Path):
    """Orphan evidence files without a committed receipt must fail closed on load."""
    output_root = (tmp_path / "out").resolve()
    verifier, technical_qc, _, _ = make_valid_succeeded_real_bundle(output_root)
    receipt_path = output_root / "preview-receipt.json"

    seal_preview_evidence_file(verifier, output_root / "verifier.json", authorized_output_root=output_root)
    with pytest.raises(ValueError):
        load_real_preview_receipt(receipt_path, authorized_output_root=output_root)

    seal_preview_evidence_pair(verifier, technical_qc, output_root=output_root)
    with pytest.raises(ValueError):
        load_real_preview_receipt(receipt_path, authorized_output_root=output_root)


def test_receipt_durability_error_preserves_visible_receipt_and_allows_retry(monkeypatch, tmp_path: Path):
    """Parent-dir fsync failure after receipt visibility preserves the receipt and supports idempotent retry."""
    output_root = (tmp_path / "out").resolve()
    verifier, technical_qc, receipt_record, _ = make_valid_succeeded_real_bundle(output_root)
    seal_preview_evidence_pair(verifier, technical_qc, output_root=output_root)
    receipt = RealPreviewReceipt.create(receipt_record, authorized_output_root=output_root)
    receipt_path = output_root / "preview-receipt.json"
    real_fsync = os.fsync

    def fail_on_dir_fsync(fd: int) -> None:
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            raise OSError("simulated dir fsync failure")
        real_fsync(fd)

    monkeypatch.setattr(os, "fsync", fail_on_dir_fsync)
    with pytest.raises(ReceiptDurabilityError, match="RECEIPT_VISIBLE_DURABILITY_UNCONFIRMED") as exc_info:
        save_real_preview_receipt(receipt, receipt_path, authorized_output_root=output_root)
    assert exc_info.value.receipt_visible is True
    assert exc_info.value.durability_confirmed is False
    assert exc_info.value.receipt_path == receipt_path
    assert load_real_preview_receipt(receipt_path, authorized_output_root=output_root).record_digest == receipt.record_digest

    dir_fsyncs: list[int] = []

    def record_fsync(fd: int) -> None:
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            dir_fsyncs.append(fd)
        real_fsync(fd)

    monkeypatch.setattr(os, "fsync", record_fsync)
    assert seal_preview_evidence_pair(verifier, technical_qc, output_root=output_root) == (
        output_root / "verifier.json", output_root / "technical-qc.json",
    )
    assert save_real_preview_receipt(receipt, receipt_path, authorized_output_root=output_root) == receipt_path
    assert len(dir_fsyncs) >= 3
    assert load_real_preview_receipt(receipt_path, authorized_output_root=output_root).record_digest == receipt.record_digest


def test_evidence_dir_fsync_failure_is_not_swallowed_and_blocks_receipt(monkeypatch, tmp_path: Path):
    """Evidence parent-directory fsync failures must propagate rather than being swallowed."""
    output_root = (tmp_path / "out").resolve()
    verifier, technical_qc, _, _ = make_valid_succeeded_real_bundle(output_root)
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
    output_root = (tmp_path / "concurrent-identical").resolve()
    verifier, technical_qc, receipt_record, _ = make_valid_succeeded_real_bundle(output_root)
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
    conflict_root = (tmp_path / "concurrent-conflict").resolve()
    v1, q1, r1, _ = make_valid_succeeded_real_bundle(conflict_root, attempt_id="attempt-a", run_id="run-a")
    v2, q2, _, _ = make_valid_succeeded_real_bundle(conflict_root, attempt_id="attempt-b", run_id="run-b")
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
    assert len(ok_runs) == 1
    assert any(item.startswith("err:") for item in outcomes)
    with pytest.raises(ValueError, match="sealed preview evidence differs"):
        seal_preview_evidence_pair(v2, q2, output_root=conflict_root)
    assert load_real_preview_receipt(receipt_path, authorized_output_root=conflict_root).record["run_id"] in ok_runs


def test_preexisting_minimal_valid_receipt_remains_compatible(tmp_path: Path):
    """Pre-existing valid receipts with minimal PASS/attempt_id evidence files remain accepted."""
    output_root = (tmp_path / "legacy-compat").resolve()
    _, _, record, _ = make_valid_succeeded_real_bundle(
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
