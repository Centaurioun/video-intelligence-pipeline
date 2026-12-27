"""Focused tests for preview authorization loading and atomic sealed evidence I/O."""

from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs import cli
from vip_fvs import cli_admission
from vip_fvs import local_preview
from vip_fvs import real_plan
from vip_fvs import real_preview_qc
from vip_fvs import real_preview_receipt
from vip_fvs import real_preview_verifier
from vip_fvs._preview_auth_io import seal_preview_evidence_file


def _make_valid_preview_auth_record(output_root: Path) -> tuple[dict[str, object], str]:
    auth = local_preview.PreviewAuthorization.create(
        authorization_id="auth-hardening-test",
        policy_identity="preview-policy",
        scope="NON_PRODUCTION_PREVIEW",
        plan_digest="1" * 64,
        source_revision_id="rev-1",
        source_sha256="2" * 64,
        placement_digest="3" * 64,
        mapping_digest="4" * 64,
        output_root=output_root,
        ffprobe_tool_digest="5" * 64,
        ffmpeg_tool_digest="6" * 64,
        tool_config_digest="7" * 64,
    )
    record = {**auth.__dict__, "output_root": str(output_root)}
    return record, auth.record_digest


def test_load_preview_authorization_accepts_valid_unwrapped_and_wrapped(tmp_path: Path):
    output_root = (tmp_path / "out").resolve()
    record, expected_digest = _make_valid_preview_auth_record(output_root)

    unwrapped_path = tmp_path / "auth.json"
    unwrapped_path.write_text(json.dumps(record), encoding="utf-8")
    loaded = cli._load_preview_authorization(unwrapped_path, output_root=output_root)
    assert loaded.record_digest == expected_digest
    assert loaded.output_root == output_root

    wrapped_path = tmp_path / "auth-wrapped.json"
    wrapped_path.write_text(json.dumps({"authorization": record}), encoding="utf-8")
    loaded_wrapped = cli._load_preview_authorization(wrapped_path, output_root=output_root)
    assert loaded_wrapped.record_digest == expected_digest
    assert loaded_wrapped.output_root == output_root


@pytest.mark.parametrize(
    "bad_digest",
    [
        "__MISSING__",
        "",
        "   ",
        None,
        12345,
        "A" * 64,
        "a" * 63,
        "a" * 65,
        "g" * 64,
        "0" * 64,
    ],
)
def test_load_preview_authorization_rejects_missing_malformed_or_mismatched_digest(
    tmp_path: Path, bad_digest
):
    output_root = (tmp_path / "out").resolve()
    record, _ = _make_valid_preview_auth_record(output_root)
    if bad_digest == "__MISSING__":
        record.pop("record_digest", None)
    else:
        record["record_digest"] = bad_digest
    auth_path = tmp_path / "tampered-auth.json"
    auth_path.write_text(json.dumps(record), encoding="utf-8")

    with pytest.raises(ValueError):
        cli._load_preview_authorization(auth_path, output_root=output_root)


def test_load_preview_authorization_rejects_tampered_field_with_original_digest(tmp_path: Path):
    output_root = (tmp_path / "out").resolve()
    record, _ = _make_valid_preview_auth_record(output_root)
    record["timeout_seconds"] = 999.0
    auth_path = tmp_path / "tampered-field-auth.json"
    auth_path.write_text(json.dumps(record), encoding="utf-8")

    with pytest.raises(ValueError, match="digest mismatch"):
        cli._load_preview_authorization(auth_path, output_root=output_root)


@pytest.mark.parametrize(
    "bad_output_root",
    [
        "__MISSING__",
        "",
        "   ",
        None,
        123,
        "__OTHER__",
    ],
)
def test_load_preview_authorization_rejects_missing_or_mismatched_output_root(
    tmp_path: Path, bad_output_root
):
    output_root = (tmp_path / "out").resolve()
    record, _ = _make_valid_preview_auth_record(output_root)
    if bad_output_root == "__MISSING__":
        record.pop("output_root", None)
    elif bad_output_root == "__OTHER__":
        other_root = (tmp_path / "other-out").resolve()
        record, _ = _make_valid_preview_auth_record(other_root)
    else:
        record["output_root"] = bad_output_root
    auth_path = tmp_path / "bad-root-auth.json"
    auth_path.write_text(json.dumps(record), encoding="utf-8")

    with pytest.raises(ValueError, match="output_root|output root"):
        cli._load_preview_authorization(auth_path, output_root=output_root)


def test_load_preview_authorization_rejects_symlinks_and_non_regular_files(tmp_path: Path):
    output_root = (tmp_path / "out").resolve()
    record, _ = _make_valid_preview_auth_record(output_root)
    real_dir = tmp_path / "real-dir"
    real_dir.mkdir()
    real_auth = real_dir / "auth.json"
    real_auth.write_text(json.dumps(record), encoding="utf-8")

    direct_symlink = tmp_path / "auth-link.json"
    direct_symlink.symlink_to(real_auth)
    with pytest.raises(ValueError, match="symlink"):
        cli._load_preview_authorization(direct_symlink, output_root=output_root)

    dangling_symlink = tmp_path / "dangling-auth-link.json"
    dangling_symlink.symlink_to(tmp_path / "does-not-exist.json")
    with pytest.raises(ValueError, match="symlink"):
        cli._load_preview_authorization(dangling_symlink, output_root=output_root)

    parent_symlink = tmp_path / "link-dir"
    parent_symlink.symlink_to(real_dir)
    with pytest.raises(ValueError, match="symlink"):
        cli._load_preview_authorization(parent_symlink / "auth.json", output_root=output_root)

    with pytest.raises(ValueError, match="regular file"):
        cli._load_preview_authorization(real_dir, output_root=output_root)

    fifo_path = tmp_path / "auth.fifo"
    os.mkfifo(fifo_path)
    with pytest.raises(ValueError, match="regular file"):
        cli._load_preview_authorization(fifo_path, output_root=output_root)


def test_preview_real_and_admission_reject_symlinked_authorization_before_adapter_or_preflight(
    monkeypatch, tmp_path: Path
):
    output_root = (tmp_path / "out").resolve()
    output_root.mkdir()
    record, _ = _make_valid_preview_auth_record(output_root)
    real_auth = tmp_path / "real-auth.json"
    real_auth.write_text(json.dumps(record), encoding="utf-8")
    auth_symlink = tmp_path / "auth-symlink.json"
    auth_symlink.symlink_to(real_auth)

    artifacts = SimpleNamespace(plan=SimpleNamespace(plan_scope="REAL", digest="1" * 64))
    monkeypatch.setattr(real_plan, "load_real_plan", lambda _path: artifacts)

    class FailIfCalledAdapter:
        def render_preview(self, *_args, **_kwargs):
            pytest.fail("LocalPreviewAdapter.render_preview must not execute for symlinked authorization")

    monkeypatch.setattr(local_preview, "LocalPreviewAdapter", FailIfCalledAdapter)

    args = SimpleNamespace(
        plan=str(tmp_path / "plan.json"),
        source=str(tmp_path / "source.mp4"),
        output_root=str(output_root),
        authorization=str(auth_symlink),
        ffprobe_executable="ffprobe",
        ffmpeg_executable="ffmpeg",
        attempt_id="attempt-1",
        run_id="run-1",
        receipt_path=None,
    )

    with pytest.raises(ValueError, match="symlink"):
        cli._preview_real(args)

    with pytest.raises(ValueError, match="symlink"):
        cli_admission._load_cli_preview_plan_authorization(args, cli._load_preview_authorization)


def _setup_preview_real_doubles(monkeypatch, tmp_path: Path, output_root: Path):
    artifacts = SimpleNamespace(plan=SimpleNamespace(plan_scope="REAL", digest="1" * 64))
    authorization = SimpleNamespace(output_root=output_root)
    preview_artifact = SimpleNamespace(output_path=output_root / "preview.mp4")
    verifier_record = {"status": "PASS", "attempt_id": "attempt-1"}
    qc_record = {"status": "PASS", "attempt_id": "attempt-1"}
    verification = SimpleNamespace(status="PASS", to_record=lambda: verifier_record)
    qc_report = SimpleNamespace(status="PASS", to_record=lambda: qc_record)
    receipt = SimpleNamespace(
        record={"scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW", "status": "SUCCEEDED"},
        record_digest="d" * 64,
    )

    class PreviewAdapterDouble:
        def render_preview(self, _artifacts, **_kwargs):
            return preview_artifact

    class TechnicalQCDouble:
        @staticmethod
        def evaluate(_result):
            return qc_report

    monkeypatch.setattr(real_plan, "load_real_plan", lambda _path: artifacts)
    monkeypatch.setattr(cli, "_load_preview_authorization", lambda _path, *, output_root: authorization)
    monkeypatch.setattr(local_preview, "LocalPreviewAdapter", PreviewAdapterDouble)
    monkeypatch.setattr(real_preview_verifier, "verify_preview", lambda *_a, **_k: verification)
    monkeypatch.setattr(real_preview_qc, "TechnicalQC", TechnicalQCDouble)
    monkeypatch.setattr(real_preview_receipt, "build_real_preview_receipt", lambda **_kwargs: receipt)
    monkeypatch.setattr(
        real_preview_receipt,
        "save_real_preview_receipt",
        lambda _saved, path, *, authorized_output_root: path,
    )
    args = SimpleNamespace(
        plan=str(tmp_path / "plan.json"),
        source=str(tmp_path / "source.mp4"),
        output_root=str(output_root),
        authorization=str(tmp_path / "authorization.json"),
        ffprobe_executable="ffprobe",
        ffmpeg_executable="ffmpeg",
        attempt_id="attempt-1",
        run_id="run-1",
        receipt_path=None,
    )
    return args, verifier_record, qc_record


def _has_dot_temp_files(directory: Path) -> bool:
    return any(p.name.startswith(".") for p in directory.iterdir())


@pytest.mark.parametrize("target_name", ["verifier.json", "technical-qc.json"])
def test_preview_real_evidence_writer_rejects_symlinks_non_regular_and_differing_files(
    monkeypatch, tmp_path: Path, target_name: str
):
    # 1. Live symlink target must fail closed without mutating destination or leaving stray temp files.
    out_symlink = (tmp_path / "out-symlink").resolve()
    out_symlink.mkdir()
    outside_secret = tmp_path / "outside.json"
    outside_secret.write_text('{"preserved":true}\n', encoding="utf-8")
    (out_symlink / target_name).symlink_to(outside_secret)
    args, _, _ = _setup_preview_real_doubles(monkeypatch, tmp_path, out_symlink)
    with pytest.raises(ValueError, match="symlink"):
        cli._preview_real(args)
    assert outside_secret.read_text(encoding="utf-8") == '{"preserved":true}\n'
    assert not _has_dot_temp_files(out_symlink)

    # 2. Dangling symlink target must fail closed and leave no stray temp files.
    out_dangling = (tmp_path / "out-dangling").resolve()
    out_dangling.mkdir()
    (out_dangling / target_name).symlink_to(tmp_path / "nonexistent-target.json")
    args, _, _ = _setup_preview_real_doubles(monkeypatch, tmp_path, out_dangling)
    with pytest.raises(ValueError, match="symlink"):
        cli._preview_real(args)
    assert not (tmp_path / "nonexistent-target.json").exists()
    assert not _has_dot_temp_files(out_dangling)

    # 3. Non-regular target (directory) must fail closed and leave no stray temp files.
    out_dir = (tmp_path / "out-dir").resolve()
    out_dir.mkdir()
    (out_dir / target_name).mkdir()
    args, _, _ = _setup_preview_real_doubles(monkeypatch, tmp_path, out_dir)
    with pytest.raises(ValueError, match="regular file"):
        cli._preview_real(args)
    assert not _has_dot_temp_files(out_dir)

    # 4. Pre-existing regular file with differing bytes must fail closed without clobbering bytes.
    out_diff = (tmp_path / "out-diff").resolve()
    out_diff.mkdir()
    (out_diff / target_name).write_text('{"status":"PRIOR_SEALED"}\n', encoding="utf-8")
    args, _, _ = _setup_preview_real_doubles(monkeypatch, tmp_path, out_diff)
    with pytest.raises(ValueError, match="differs"):
        cli._preview_real(args)
    assert (out_diff / target_name).read_text(encoding="utf-8") == '{"status":"PRIOR_SEALED"}\n'
    assert not _has_dot_temp_files(out_diff)


def test_preview_real_evidence_writer_is_idempotent_on_identical_canonical_bytes(
    monkeypatch, tmp_path: Path
):
    output_root = (tmp_path / "out-idempotent").resolve()
    output_root.mkdir()
    args, verifier_record, qc_record = _setup_preview_real_doubles(monkeypatch, tmp_path, output_root)

    first = cli._preview_real(args)
    assert first["status"] == "PASS"
    verifier_bytes = (output_root / "verifier.json").read_bytes()
    qc_bytes = (output_root / "technical-qc.json").read_bytes()
    assert verifier_bytes == cli._canonical_json_bytes(verifier_record) + b"\n"
    assert qc_bytes == cli._canonical_json_bytes(qc_record) + b"\n"

    # Re-running with identical canonical evidence succeeds idempotently and leaves no stray temp files.
    second = cli._preview_real(args)
    assert second["status"] == "PASS"
    assert (output_root / "verifier.json").read_bytes() == verifier_bytes
    assert (output_root / "technical-qc.json").read_bytes() == qc_bytes
    assert not _has_dot_temp_files(output_root)


def test_write_sealed_evidence_json_handles_link_race_and_cleans_temp_file(
    monkeypatch, tmp_path: Path
):
    payload = {"status": "PASS", "attempt_id": "attempt-race"}
    canonical = cli._canonical_json_bytes(payload) + b"\n"

    # Race with differing regular file
    diff_dir = tmp_path / "race-diff"
    diff_dir.mkdir()
    diff_target = diff_dir / "verifier.json"

    def race_diff(_src, dst):
        Path(dst).write_bytes(b'{"status":"DIFFERENT"}\n')
        raise FileExistsError(dst)

    monkeypatch.setattr(os, "link", race_diff)
    with pytest.raises(ValueError, match="differs"):
        seal_preview_evidence_file(payload, diff_target)
    assert diff_target.read_bytes() == b'{"status":"DIFFERENT"}\n'
    assert [p.name for p in diff_dir.iterdir()] == ["verifier.json"]

    # Race with symlink target
    sym_dir = tmp_path / "race-sym"
    sym_dir.mkdir()
    sym_target = sym_dir / "verifier.json"
    outside = tmp_path / "outside-race.json"
    outside.write_bytes(canonical)

    def race_symlink(_src, dst):
        Path(dst).symlink_to(outside)
        raise FileExistsError(dst)

    monkeypatch.setattr(os, "link", race_symlink)
    with pytest.raises(ValueError, match="symlink"):
        seal_preview_evidence_file(payload, sym_target)
    assert [p.name for p in sym_dir.iterdir()] == ["verifier.json"]

    # Race with identical regular file succeeds idempotently and cleans up temp file
    same_dir = tmp_path / "race-same"
    same_dir.mkdir()
    same_target = same_dir / "verifier.json"

    def race_identical(_src, dst):
        Path(dst).write_bytes(canonical)
        raise FileExistsError(dst)

    monkeypatch.setattr(os, "link", race_identical)
    assert seal_preview_evidence_file(payload, same_target) == same_target
    assert same_target.read_bytes() == canonical
    assert [p.name for p in same_dir.iterdir()] == ["verifier.json"]
