"""Regression tests for Gate-0 D-2 digest-bound artifacts, manifest containment, and fatal refusal."""
from __future__ import annotations

import contextlib
from dataclasses import dataclass
import importlib.util
import io
import json
from pathlib import Path
from unittest import mock

import pytest
from gate0 import d2_intake


def _load_d2_test_helpers():
    helper_path = Path(__file__).resolve().with_name("test_verify_gate0_d2_inputs.py")
    spec = importlib.util.spec_from_file_location("_gate0_d2_test_helpers", helper_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_HELPERS = _load_d2_test_helpers()
ARTIFACTS = _HELPERS.ARTIFACTS
_write_package = _HELPERS._write_package
_record = _HELPERS._record
_complete_records = _HELPERS._complete_records
_load_cli = _HELPERS._load_cli


def test_required_artifacts_declared_for_all_evidence_rows():
    expected = {
        "G0-D2-01": ("corpus-designation.json",),
        "G0-D2-10": ("editor-queries.json",),
        "G0-D2-11": ("editor-queries.json",),
        "G0-D2-12": ("editor-queries.json",),
        "G0-D2-14": ("reviewers.json",),
        "G0-D2-17": ("blinding.json",),
        "G0-D2-26": ("owner-binding.json",),
    }
    for spec in d2_intake.D2_FIELDS:
        if spec.state_rule == d2_intake.RULE_EVIDENCE:
            assert spec.required_artifacts == expected[spec.field_id], spec.field_id
        else:
            assert spec.required_artifacts == (), spec.field_id


@pytest.mark.parametrize("field_id", [
    "G0-D2-01",
    "G0-D2-10",
    "G0-D2-11",
    "G0-D2-12",
    "G0-D2-14",
    "G0-D2-17",
    "G0-D2-26",
])
def test_decoy_evidence_cannot_pass_via_unreferenced_sidecar(field_id, tmp_path):
    """A decoy evidence artifact must not pass a row using an unreferenced sidecar."""

    artifacts = dict(ARTIFACTS)
    artifacts["decoy.json"] = {"note": "harmless decoy"}
    package_dir = _write_package(
        tmp_path,
        records={field_id: _record("decoy.json")},
        artifacts=artifacts,
        fixture=False,
    )
    report = d2_intake.evaluate_d2_package(package_dir)
    row = {r.field_id: r for r in report.results}[field_id]
    assert row.state == "PENDING"
    assert row.validator_check == "INVALID"
    assert d2_intake.D2_REASON_ARTIFACT_MISSING in row.reasons


def test_unreferenced_sidecar_files_remain_tolerated_in_partial_package(tmp_path):
    """Partial-package compatibility: extra unreferenced files do not break evaluation."""

    artifacts = dict(ARTIFACTS)
    artifacts["extra-draft-notes.json"] = {"draft": "wip"}
    package_dir = _write_package(
        tmp_path,
        records={"G0-D2-26": _record("owner-binding.json")},
        artifacts=artifacts,
        fixture=True,
    )
    report = d2_intake.evaluate_d2_package(package_dir)
    by_id = {row.field_id: row for row in report.results}
    assert by_id["G0-D2-26"].state == "PENDING"
    assert by_id["G0-D2-26"].validator_check == "VALID"
    assert report.exit_code == 1


def test_symlinked_manifest_escaping_package_is_refused(tmp_path, capsys):
    """Symlinked d2-package.json pointing outside package_dir fails closed (exit 2)."""

    package_dir = _write_package(tmp_path, records=_complete_records())
    outside_manifest = tmp_path / "outside-d2-package.json"
    manifest = package_dir / d2_intake.D2_PACKAGE_FILE
    outside_manifest.write_text(manifest.read_text(encoding="utf-8"), encoding="utf-8")
    manifest.unlink()
    manifest.symlink_to(outside_manifest)

    with pytest.raises(d2_intake.D2IntakeError) as excinfo:
        d2_intake.load_d2_package(package_dir)
    assert excinfo.value.reason == "D2_PACKAGE_PATH_ESCAPE"

    cli = _load_cli()
    assert cli.main(["--package", str(package_dir), "--format", "json"]) == 2
    payload = json.loads(capsys.readouterr().out)
    assert payload["state"] == "REFUSED"
    assert payload["exit_code"] == 2
    assert payload["error"]["reason"] == "D2_PACKAGE_PATH_ESCAPE"


_FATAL_REASONS = (
    "D2_AUTHORIZATION_CLAIMED",
    "D2_PACKAGE_PATH_ESCAPE",
    "D2_MEDIA_PATH_DECLARED",
    "D2_ARTIFACT_INVALID",
)

_EVIDENCE_FIELD_ARTIFACTS = (
    ("G0-D2-01", "corpus-designation.json"),
    ("G0-D2-10", "editor-queries.json"),
    ("G0-D2-11", "editor-queries.json"),
    ("G0-D2-12", "editor-queries.json"),
    ("G0-D2-14", "reviewers.json"),
    ("G0-D2-17", "blinding.json"),
    ("G0-D2-26", "owner-binding.json"),
)


@dataclass(frozen=True)
class _FatalValidatorCase:
    field_id: str
    artifact_name: str
    reason: str


_FATAL_VALIDATOR_CASES = [
    pytest.param(
        _FatalValidatorCase(field_id=field_id, artifact_name=artifact_name, reason=reason),
        id=f"{field_id}-{reason}",
    )
    for field_id, artifact_name in _EVIDENCE_FIELD_ARTIFACTS
    for reason in _FATAL_REASONS
]


@pytest.mark.parametrize("reason", _FATAL_REASONS)
def test_evidence_binding_propagates_fatal_intake_errors(reason, tmp_path, monkeypatch):
    package_dir = _write_package(tmp_path, records={"G0-D2-26": _record("owner-binding.json")})
    package = d2_intake.load_d2_package(package_dir)

    def raise_fatal(_self, _name):
        raise d2_intake.D2IntakeError(reason, "injected fatal error")

    monkeypatch.setattr(d2_intake.D2Package, "artifact_digest", raise_fatal)
    with pytest.raises(d2_intake.D2IntakeError) as excinfo:
        d2_intake._evidence_binding(package, package.field_records["G0-D2-26"]["evidence"])
    assert excinfo.value.reason == reason


@pytest.mark.parametrize("case", _FATAL_VALIDATOR_CASES)
def test_field_validators_propagate_fatal_intake_errors(tmp_path, case):
    """Fatal D2IntakeError during field validation propagates to CLI exit code 2."""

    package_dir = _write_package(tmp_path, records={case.field_id: _record(case.artifact_name)})
    real_artifact_json = d2_intake.D2Package.artifact_json
    call_count = {"n": 0}

    def fail_on_validator_read(self, name):
        # Allow load_d2_package pre-scan and _evidence_binding digest check,
        # then raise fatal error when the deterministic validator reads the artifact.
        call_count["n"] += 1
        if name == case.artifact_name and call_count["n"] >= 3:
            raise d2_intake.D2IntakeError(case.reason, f"{name}: injected fatal refusal")
        return real_artifact_json(self, name)

    with mock.patch.object(d2_intake.D2Package, "artifact_json", fail_on_validator_read):
        with pytest.raises(d2_intake.D2IntakeError) as excinfo:
            d2_intake.evaluate_d2_package(package_dir)
        assert excinfo.value.reason == case.reason

        call_count["n"] = 0
        cli = _load_cli()
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            assert cli.main(["--package", str(package_dir), "--format", "json"]) == 2
        payload = json.loads(stdout.getvalue())
        assert payload["state"] == "REFUSED"
        assert payload["exit_code"] == 2
        assert payload["error"]["reason"] == case.reason


def test_missing_referenced_artifact_stays_pending_not_exit_2(tmp_path):
    """D2_REASON_ARTIFACT_MISSING remains a per-row PENDING condition, not exit 2."""

    package_dir = _write_package(tmp_path, records={"G0-D2-26": _record("owner-binding.json")})
    (package_dir / "owner-binding.json").unlink()
    report = d2_intake.evaluate_d2_package(package_dir)
    row = {r.field_id: r for r in report.results}["G0-D2-26"]
    assert row.state == "PENDING"
    assert row.validator_check == "INVALID"
    assert d2_intake.D2_REASON_ARTIFACT_MISSING in row.reasons
    assert report.exit_code == 1
