"""Verify the image-reference CLI startup boundary without opening a model."""

import json

import pytest

from vip_fvs.cli_inputs import load_image_startup


@pytest.fixture
def startup(tmp_path, monkeypatch):
    path = tmp_path / "startup.json"
    monkeypatch.setenv("VIP_FVS_IMAGE_REFERENCE_STARTUP_JSON", str(path))
    config = {
        "schema_id": "vip07.image-reference-cli-startup.v1",
        "enabled": True,
        "operational_domain": "SYNTHETIC_ONLY",
        "manifest_path": str(tmp_path / "manifest"),
        "index_root": str(tmp_path),
        "hybrid_config_path": str(tmp_path / "hybrid"),
        "image_reference_config_path": str(tmp_path / "reference"),
        "model_profile_path": None,
        "expected_attestation_sha256": "a" * 64,
    }
    path.write_text(json.dumps(config))
    return path, config


def test_startup_preserves_paths_and_attestation(startup):
    path, _ = startup
    inputs = load_image_startup()
    assert inputs.manifest == path.parent / "manifest"
    assert inputs.index_root == path.parent
    assert inputs.hybrid_config == path.parent / "hybrid"
    assert inputs.reference_config == path.parent / "reference"
    assert inputs.attestation == "a" * 64


@pytest.mark.parametrize("field,value", [
    ("enabled", 1), ("expected_attestation_sha256", "a" * 63),
    ("operational_domain", "REAL"), ("manifest_path", ""), ("unknown", None),
])
def test_invalid_startup_fields(startup, field, value):
    path, config = startup
    path.write_text(json.dumps({**config, field: value}))
    with pytest.raises(ValueError, match="^IMAGE_REFERENCE_STARTUP_CONFIG_INVALID$"):
        load_image_startup()


def test_duplicate_keys_are_rejected_before_schema_validation(startup):
    path, _ = startup
    path.write_text('{"enabled":false,"enabled":true}')
    with pytest.raises(ValueError, match="^IMAGE_REFERENCE_STARTUP_CONFIG_DUPLICATE_KEY$"):
        load_image_startup()


def test_startup_link_refused(startup, monkeypatch):
    path, _ = startup
    link = path.with_suffix(".link")
    link.symlink_to(path)
    monkeypatch.setenv("VIP_FVS_IMAGE_REFERENCE_STARTUP_JSON", str(link))
    with pytest.raises(ValueError, match="^IMAGE_REFERENCE_STARTUP_CONFIG_SYMLINK_REFUSED$"):
        load_image_startup()


def test_model_profile_override_refused(startup):
    path, config = startup
    config["model_profile_path"] = str(path.parent / "profile")
    path.write_text(json.dumps(config))
    with pytest.raises(ValueError, match="^IMAGE_REFERENCE_PROFILE_OVERRIDE_UNSUPPORTED$"):
        load_image_startup()
