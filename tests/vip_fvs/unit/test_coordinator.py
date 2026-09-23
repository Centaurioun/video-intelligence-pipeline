from __future__ import annotations

import json
from pathlib import Path

import pytest

from vip_fvs.coordinator import (CoordinatorNotConfigured, FunctionalVerticalSliceServices,
                                 STAGE_ORDER, configure_services, run_vertical_slice)


def _stages():
    return {name: (lambda context, name=name: {"stage": name, "source": context["source"],
                                                **({"export_eligible": False} if name == "render" else {})})
            for name in STAGE_ORDER}


def test_complete_chain_persists_manifest_and_receipt(tmp_path):
    source = tmp_path / "source.bin"; source.write_bytes(b"fixture")
    configure_services(FunctionalVerticalSliceServices(_stages()))
    result = run_vertical_slice(source, "find action", tmp_path / "index", run_dir=tmp_path / "run")
    assert result["all_checks_passed"] is True
    assert result["export_eligible"] is False
    manifest = json.loads(Path(result["manifest"]).read_text())
    receipt = json.loads(Path(result["receipt"]).read_text())
    assert manifest["stages"] == list(STAGE_ORDER)
    assert receipt["manifest_digest"] == result["manifest_digest"]
    assert receipt["export_eligible"] is False


def test_missing_stage_fails_closed_and_records_refusal(tmp_path):
    source = tmp_path / "source.bin"; source.write_bytes(b"fixture")
    configure_services(FunctionalVerticalSliceServices({"inventory": _stages()["inventory"]}))
    result = run_vertical_slice(source, "q", tmp_path / "index", run_dir=tmp_path / "run")
    assert result["all_checks_passed"] is False
    assert any(item.startswith("STAGE_NOT_CONFIGURED:retrieval") for item in result["failures"])


def test_render_cannot_claim_export_eligibility(tmp_path):
    source = tmp_path / "source.bin"; source.write_bytes(b"fixture")
    stages = _stages(); stages["render"] = lambda context: {"export_eligible": True}
    configure_services(FunctionalVerticalSliceServices(stages))
    result = run_vertical_slice(source, "q", tmp_path / "index", run_dir=tmp_path / "run")
    assert result["all_checks_passed"] is False
    assert "export-ineligible" in result["failures"][0]


def test_unconfigured_and_invalid_invocation_fail_closed(tmp_path):
    import vip_fvs.coordinator as coordinator
    coordinator._services = None
    source = tmp_path / "source.bin"; source.write_bytes(b"fixture")
    with pytest.raises(CoordinatorNotConfigured):
        run_vertical_slice(source, "q", tmp_path / "index")
    with pytest.raises(ValueError, match="query"):
        run_vertical_slice(source, " ", tmp_path / "index")
