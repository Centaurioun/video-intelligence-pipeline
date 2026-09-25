from __future__ import annotations

import json
from pathlib import Path

import pytest

from vip_fvs.coordinator import (CoordinatorNotConfigured, FunctionalVerticalSliceServices,
                                 MultiSourceRequest, STAGE_ORDER, configure_services,
                                 run_multi_source, run_vertical_slice)
from vip_fvs.local_semantic import fake_runtime


@pytest.fixture(autouse=True)
def _restore_configured_services():
    """Undo module-global service configuration so tests cannot leak into each other.

    ``configure_services`` writes the module global ``coordinator._services``.
    Without a restore, a test that sets it (or clears it) silently changes the
    starting state of every test that runs afterwards.
    """
    import vip_fvs.coordinator as coordinator

    original = coordinator._services
    yield
    coordinator._services = original


def _multi_source_request(**overrides):
    kwargs = dict(
        sources=(),
        query="a synthetic query",
        index_root=Path("/tmp/root-k-unit-index"),
        invocation_ref="unit/attempt-1",
        runtime=fake_runtime(),
        top_k=5,
    )
    kwargs.update(overrides)
    return MultiSourceRequest(**kwargs)


def test_multi_source_request_validation_fails_closed():
    """The multi-source entry point validates its request, not just its sources."""
    with pytest.raises(ValueError, match="INVALID_MULTISOURCE_REQUEST"):
        run_multi_source("not-a-request")
    with pytest.raises(ValueError, match="INVALID_MULTISOURCE_QUERY"):
        run_multi_source(_multi_source_request(query="   "))
    with pytest.raises(ValueError, match="INVALID_MULTISOURCE_QUERY"):
        run_multi_source(_multi_source_request(query=7))
    with pytest.raises(ValueError, match="INVALID_INVOCATION_REF"):
        run_multi_source(_multi_source_request(invocation_ref=""))
    with pytest.raises(ValueError, match="CHECKED_LOCAL_RUNTIME_REQUIRED"):
        run_multi_source(_multi_source_request(runtime=object()))


@pytest.mark.parametrize("bad_top_k", [0, -1, -25, True, False, 1.5, "5", None])
def test_multi_source_rejects_invalid_top_k(bad_top_k):
    """top_k must be a positive int; a bool is an int in Python but is not a count."""
    with pytest.raises(ValueError, match="INVALID_TOP_K"):
        run_multi_source(_multi_source_request(top_k=bad_top_k))


def test_multi_source_rejects_an_empty_binding_set():
    """An empty request cannot be "complete": it must be refused, not silently succeed."""
    with pytest.raises(ValueError, match="INVALID_SOURCE_BINDINGS"):
        run_multi_source(_multi_source_request(sources=()))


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
