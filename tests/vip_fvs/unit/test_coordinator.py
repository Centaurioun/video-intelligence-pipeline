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


def test_direct_run_rejects_forged_synthetic_preflight_before_source_read(tmp_path, monkeypatch):
    from vip_fvs.corpus_admission import CorpusAdmissionError

    source = tmp_path / "source.bin"
    source.write_bytes(b"controlled")
    monkeypatch.setattr(Path, "read_bytes", lambda _path: pytest.fail("source read before preflight"))
    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION_"):
        run_vertical_slice(source, "q", tmp_path / "index", fake_embedder=True,
                           synthetic_preflight=object(), admission_bindings=())


def test_direct_index_local_rejects_forged_synthetic_preflight_before_engine(tmp_path):
    from vip_fvs import coordinator
    from vip_fvs.corpus_admission import CorpusAdmissionError
    from vip_fvs.retrieval_adapter import fake_semantic_space
    from vip_fvs.local_semantic import checked_runtime

    source = tmp_path / "source.bin"
    source.write_bytes(b"controlled")
    runtime = checked_runtime(image_embedder=lambda paths: [], text_embedder=lambda texts: [],
                              semantic_space=fake_semantic_space(), fake=True,
                              runtime_identity="test-fake")

    class Engine:
        def build_generation_spec(self, _space):
            pytest.fail("engine reached before preflight")

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION_"):
        coordinator.index_local_source(source, tmp_path / "index", runtime=runtime,
            semantic_space=runtime.semantic_space, engine=Engine(), synthetic_preflight=object(),
            admission_bindings=())


def test_direct_run_rechecks_source_digest_after_preflight_before_output(tmp_path, monkeypatch):
    import sys
    unit_dir = str(Path(__file__).resolve().parent)
    sys.path.insert(0, unit_dir)
    try:
        from test_corpus_admission import _valid_synthetic_attestation
        attestation, authorization = _valid_synthetic_attestation()
    finally:
        sys.path.remove(unit_dir)
    from vip_fvs.corpus_admission import AdmissionBinding, CorpusAdmissionError, check_synthetic_preflight
    from vip_fvs import coordinator

    source = tmp_path / "source.bin"
    source.write_bytes(b"controlled bytes")
    run_dir = tmp_path / "run"
    binding = AdmissionBinding("candidate-c", "d" * 64, authorization, str(source))
    preflight = check_synthetic_preflight((attestation,), bindings=(binding,), operation="run",
                                          output_root=run_dir)
    monkeypatch.setattr(coordinator, "configure_services", lambda *_a, **_k: pytest.fail("service configured before digest check"))
    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION_CANDIDATE_DIGEST_MISMATCH"):
        run_vertical_slice(source, "q", tmp_path / "index", fake_embedder=True, run_dir=run_dir,
                           synthetic_preflight=preflight, admission_bindings=(binding,))
    assert not run_dir.exists()


@pytest.mark.parametrize("runtime_fake", [True, False])
def test_synthetic_vertical_slice_forwards_local_semantic_runtime_provenance(
    tmp_path, monkeypatch, runtime_fake
):
    from tests.vip_fvs.fixtures.materialize import materialize_fixture
    from vip_fvs import retrieval_adapter as adapter
    from vip_fvs.coordinator import SyntheticVerticalSliceServices
    from vip_fvs.local_semantic import checked_runtime, fake_runtime
    from vip_fvs.semantic_index import SemanticSpace

    input_dir = tmp_path / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    source = materialize_fixture("cfr_4s_shape", input_dir)
    if runtime_fake:
        runtime = fake_runtime()
    else:
        space = SemanticSpace(
            model_identity="local-test-model",
            frozen_revision="test-revision",
            weights_sha256="1" * 64,
            processor_digest="2" * 64,
            image_preprocessing_digest="3" * 64,
            text_preprocessing_contract="padding=max_length",
            embedding_dim=768,
            dtype="float32",
            normalization="l2",
        )
        runtime = checked_runtime(
            image_embedder=lambda paths: adapter.fake_image_embedder(paths),
            text_embedder=lambda texts: adapter.fake_text_embedder(texts),
            semantic_space=space,
            fake=False,
            runtime_identity="test-real-runtime",
        )

    observed = {}
    original_retrieve = adapter.retrieve

    def spy_retrieve(*args, **kwargs):
        observed["kwargs"] = dict(kwargs)
        return original_retrieve(*args, **kwargs)

    monkeypatch.setattr(adapter, "retrieve", spy_retrieve)
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "index_source", lambda *_args: None)
    monkeypatch.setattr(
        adapter.PersistentLocalSemanticIndexEngine,
        "query",
        lambda _self, _root, _spec, texts, _text_embedder, *, top_k: {texts[0]: ()},
    )

    result = SyntheticVerticalSliceServices().run(
        source,
        "target phrase",
        tmp_path / "index",
        fake_embedder=False,
        scenario="cfr_4s_shape",
        run_dir=tmp_path / "run",
        local_semantic_runtime=runtime,
    )

    assert observed["kwargs"]["fake_embedder"] is runtime_fake
    assert observed["kwargs"]["image_embedder"] is runtime.image_embedder
    assert observed["kwargs"]["text_embedder"] is runtime.text_embedder
    assert observed["kwargs"]["semantic_space"] == runtime.semantic_space
    assert result["retrieval"]["fake_embedder_used"] is runtime_fake


def _run_synthetic_slice_for_timeout_test(tmp_path: Path, monkeypatch):
    from tests.vip_fvs.fixtures.materialize import materialize_fixture
    from vip_fvs import retrieval_adapter as adapter
    from vip_fvs.coordinator import SyntheticVerticalSliceServices

    input_dir = tmp_path / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    source = materialize_fixture("cfr_4s_shape", input_dir)
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "index_source", lambda *_args: None)
    monkeypatch.setattr(
        adapter.PersistentLocalSemanticIndexEngine,
        "query",
        lambda _self, _root, _spec, texts, _text_embedder, *, top_k: {texts[0]: ()},
    )
    return SyntheticVerticalSliceServices().run(
        source,
        "target phrase",
        tmp_path / "index",
        fake_embedder=True,
        scenario="cfr_4s_shape",
        run_dir=tmp_path / "run",
    )


def test_synthetic_slice_bounds_gate3_module_subprocess_and_allows_slow_valid_work(
    tmp_path: Path, monkeypatch
):
    import subprocess
    import sys
    from vip_fvs import coordinator

    seen_timeouts: list[object] = []
    real_run = subprocess.run

    def spy_run(cmd, *args, **kwargs):
        seen_timeouts.append(kwargs.get("timeout"))
        if len(seen_timeouts) == 1:
            return real_run(
                [sys.executable, "-c", "import time; time.sleep(0.03); print('ok')"],
                cwd=kwargs.get("cwd"),
                capture_output=True,
                text=True,
                check=False,
                timeout=kwargs.get("timeout"),
            )
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(coordinator, "_GATE3_MODULE_TIMEOUT_SECONDS", 0.5)
    monkeypatch.setattr(coordinator.subprocess, "run", spy_run)
    result = _run_synthetic_slice_for_timeout_test(tmp_path, monkeypatch)
    assert result["all_checks_passed"] is True
    assert seen_timeouts and all(t == 0.5 for t in seen_timeouts)


def test_synthetic_slice_records_bounded_timeout_failure_for_hung_gate3_module(
    tmp_path: Path, monkeypatch
):
    import subprocess
    import sys
    import time
    from vip_fvs import coordinator

    seen_timeouts: list[object] = []
    real_run = subprocess.run

    def hung_first_module(cmd, *args, **kwargs):
        seen_timeouts.append(kwargs.get("timeout"))
        if len(seen_timeouts) == 1:
            return real_run(
                [sys.executable, "-c", "import time; print('partial', flush=True); time.sleep(2)"],
                cwd=kwargs.get("cwd"),
                capture_output=True,
                text=True,
                check=False,
                timeout=kwargs.get("timeout"),
            )
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(coordinator, "_GATE3_MODULE_TIMEOUT_SECONDS", 0.05)
    monkeypatch.setattr(coordinator.subprocess, "run", hung_first_module)
    started = time.monotonic()
    result = _run_synthetic_slice_for_timeout_test(tmp_path, monkeypatch)
    elapsed = time.monotonic() - started

    assert elapsed < 1.5
    assert seen_timeouts and all(t == 0.05 for t in seen_timeouts)
    assert result["all_checks_passed"] is False
    assert result["receipt"]["receipt_status"] == "FAIL"
    assert result["receipt"]["gate3_claimability_status"] == "NOT_CLAIMABLE"
    records_doc = json.loads(
        (tmp_path / "run" / "receipt-evidence" / "module-execution-records.json").read_text(encoding="utf-8")
    )
    first_record = records_doc["records"][0]
    assert first_record["executed"] is True
    assert first_record["outcome"] == "TIMEOUT"
    assert isinstance(first_record["returncode"], int) and first_record["returncode"] != 0


def test_synthetic_slice_handles_bytes_partial_output_on_timeout_expired(
    tmp_path: Path, monkeypatch
):
    import hashlib
    import subprocess
    from vip_fvs import coordinator

    real_run = subprocess.run
    seen_timeouts: list[object] = []

    def timeout_with_bytes(cmd, *args, **kwargs):
        seen_timeouts.append(kwargs.get("timeout"))
        if len(seen_timeouts) == 1:
            raise subprocess.TimeoutExpired(
                cmd, kwargs.get("timeout", 120.0), output=b"partial-out\n", stderr=b"partial-err\n",
            )
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(coordinator.subprocess, "run", timeout_with_bytes)
    result = _run_synthetic_slice_for_timeout_test(tmp_path, monkeypatch)
    assert result["all_checks_passed"] is False
    assert seen_timeouts and all(t == 120.0 for t in seen_timeouts)
    records_doc = json.loads(
        (tmp_path / "run" / "receipt-evidence" / "module-execution-records.json").read_text(encoding="utf-8")
    )
    assert records_doc["records"][0]["outcome"] == "TIMEOUT"
    assert records_doc["records"][0]["stdout_sha256"] == hashlib.sha256(b"partial-out\n").hexdigest()
    assert records_doc["records"][0]["stderr_sha256"] == hashlib.sha256(b"partial-err\n").hexdigest()
