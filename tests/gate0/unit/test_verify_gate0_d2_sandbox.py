"""Manifest-closed D-2 package sandbox regression tests."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import test_verify_gate0_d2_inputs as _d2_inputs
from gate0 import d2_intake


def test_symlink_manifest_escaping_package_is_refused(tmp_path, capsys):
    outside_dir = tmp_path / "outside"
    outside_dir.mkdir()
    donor_dir = _d2_inputs._write_package(tmp_path / "donor")
    outside_manifest = outside_dir / d2_intake.D2_PACKAGE_FILE
    outside_manifest.write_text(
        (donor_dir / d2_intake.D2_PACKAGE_FILE).read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    package_dir = tmp_path / "pkg"
    package_dir.mkdir()
    (package_dir / d2_intake.D2_PACKAGE_FILE).symlink_to(outside_manifest)

    assert _d2_inputs._refused_reason(package_dir) == "D2_PACKAGE_PATH_ESCAPE"
    cli = _d2_inputs._load_cli()
    assert cli.main(["--package", str(package_dir), "--format", "json"]) == 2
    payload = json.loads(capsys.readouterr().out)
    assert payload["error"]["reason"] == "D2_PACKAGE_PATH_ESCAPE"


def test_decoy_evidence_cannot_pass_row_missing_required_artifact(tmp_path):
    records = {
        "G0-D2-01": _d2_inputs._record("corpus-designation.json"),
        "G0-D2-02": _d2_inputs._record("owner-binding.json"),
        "G0-D2-26": _d2_inputs._record("corpus-designation.json"),
    }
    package_dir = _d2_inputs._write_package(tmp_path, records=records, fixture=False)
    report = d2_intake.evaluate_d2_package(package_dir)
    by_id = {row.field_id: row for row in report.results}
    assert by_id["G0-D2-01"].validator_check == "VALID"
    assert by_id["G0-D2-26"].state == "PENDING"
    assert by_id["G0-D2-26"].validator_check == "INVALID"
    assert d2_intake.D2_REASON_ARTIFACT_MISSING in by_id["G0-D2-26"].reasons


@pytest.mark.parametrize("rel_path", ["extra.json", "nested/stray.json"])
def test_extra_unreferenced_json_file_in_package_is_refused(rel_path, tmp_path, capsys):
    package_dir = _d2_inputs._write_package(tmp_path)
    extra_file = package_dir / rel_path
    extra_file.parent.mkdir(parents=True, exist_ok=True)
    extra_file.write_text('{"stray": true}\n', encoding="utf-8")

    with pytest.raises(d2_intake.D2IntakeError) as excinfo:
        d2_intake.load_d2_package(package_dir)
    assert excinfo.value.reason == "D2_PACKAGE_UNEXPECTED_FILE"
    assert excinfo.value.detail == rel_path

    cli = _d2_inputs._load_cli()
    assert cli.main(["--package", str(package_dir), "--format", "json"]) == 2
    payload = json.loads(capsys.readouterr().out)
    assert payload["error"]["reason"] == "D2_PACKAGE_UNEXPECTED_FILE"


def test_unexpected_json_scan_does_not_follow_symlink_dir_outside_package(tmp_path):
    outside_dir = tmp_path / "outside"
    outside_dir.mkdir()
    (outside_dir / "secret.json").write_text('{"outside": true}\n', encoding="utf-8")

    package_dir = _d2_inputs._write_package(tmp_path)
    (package_dir / "linked-dir").symlink_to(outside_dir, target_is_directory=True)
    package = d2_intake.load_d2_package(package_dir)
    assert package.artifact_names == ()


def test_unregistered_artifact_json_refuses_without_opening_disk(tmp_path, monkeypatch):
    package_dir = _d2_inputs._write_package(tmp_path)
    package = d2_intake.load_d2_package(package_dir)
    stray = package_dir / "owner-binding.json"
    stray.write_text(json.dumps(_d2_inputs._owner_binding()), encoding="utf-8")

    def forbid_read(*args, **kwargs):
        raise AssertionError("unregistered artifact must not be opened on disk")

    monkeypatch.setattr(Path, "read_text", forbid_read)
    with pytest.raises(d2_intake.D2IntakeError) as excinfo:
        package.artifact_json("owner-binding.json")
    assert excinfo.value.reason == d2_intake.D2_REASON_ARTIFACT_MISSING
    with pytest.raises(d2_intake.D2IntakeError) as excinfo_path:
        package.artifact_path("owner-binding.json")
    assert excinfo_path.value.reason == d2_intake.D2_REASON_ARTIFACT_MISSING


@pytest.mark.parametrize(
    "case",
    [
        ("G0-D2-01", "D2_AUTHORIZATION_CLAIMED"),
        ("G0-D2-10", "D2_PACKAGE_PATH_ESCAPE"),
        ("G0-D2-14", "D2_MEDIA_PATH_DECLARED"),
        ("G0-D2-17", "D2_ARTIFACT_INVALID"),
        ("G0-D2-26", "D2_AUTHORIZATION_CLAIMED"),
    ],
)
def test_fatal_d2_intake_error_propagates_from_field_evaluation(case, tmp_path, monkeypatch):
    field_id, reason = case
    package_dir = _d2_inputs._write_package(tmp_path, records=_d2_inputs._complete_records(), fixture=False)
    package = d2_intake.load_d2_package(package_dir)
    spec = d2_intake.D2_FIELD_BY_ID[field_id]

    def raise_fatal(self, name):
        raise d2_intake.D2IntakeError(reason, name)

    monkeypatch.setattr(d2_intake.D2Package, "artifact_json", raise_fatal)
    with pytest.raises(d2_intake.D2IntakeError) as excinfo:
        d2_intake._evaluate_field(package, spec)
    assert excinfo.value.reason == reason


def test_fatal_d2_intake_error_in_validator_propagates_past_evidence_binding(tmp_path, monkeypatch):
    package_dir = _d2_inputs._write_package(tmp_path, records=_d2_inputs._complete_records(), fixture=False)
    package = d2_intake.load_d2_package(package_dir)
    spec = d2_intake.D2_FIELD_BY_ID["G0-D2-26"]
    real_artifact_json = d2_intake.D2Package.artifact_json
    calls = {"count": 0}

    def fail_on_validator_call(self, name):
        calls["count"] += 1
        if calls["count"] == 1:
            return real_artifact_json(self, name)
        raise d2_intake.D2IntakeError("D2_AUTHORIZATION_CLAIMED", name)

    monkeypatch.setattr(d2_intake.D2Package, "artifact_json", fail_on_validator_call)
    with pytest.raises(d2_intake.D2IntakeError) as excinfo:
        d2_intake._evaluate_field(package, spec)
    assert excinfo.value.reason == "D2_AUTHORIZATION_CLAIMED"
