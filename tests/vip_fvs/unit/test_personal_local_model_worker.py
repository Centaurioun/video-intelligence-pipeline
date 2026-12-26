from __future__ import annotations

from multiprocessing.connection import Connection
import time
from types import SimpleNamespace

import pytest
import numpy as np

from vip_fvs.actual_pilot_search_transport import _terminate_worker_fail_closed
from vip_fvs.personal_local_model_worker import PersonalLocalModelWorker


class _Session:
    def __init__(self):
        self.workers = []

    def register_worker(self, worker):
        self.workers.append(worker)


def _generated_worker(connection: Connection, config_path: str, config_sha256: str) -> None:
    import time
    from pathlib import Path

    if config_path in {"blocked-construction", "blocked-inference"} and config_path == "blocked-construction":
        Path(config_sha256).write_text("construction", encoding="utf-8")
        time.sleep(60)
        return
    connection.send({"kind": "ready", "profile_fingerprint": "generated",
                     "telemetry": {"peak_rss_bytes": 1024, "mps_driver_bytes": 0}})
    while True:
        message = connection.recv()
        if message["kind"] == "close":
            return
        if config_path == "blocked-inference":
            Path(config_sha256).write_text("inference", encoding="utf-8")
            time.sleep(60)
            return
        if config_path == "crash":
            raise SystemExit(17)
        if config_path == "production-double":
            connection.send({
                "kind": "vectors",
                "vectors": np.full((len(message["queries"]), 768), 768 ** -0.5, dtype=np.float32),
                "telemetry": {"peak_rss_bytes": 1024, "mps_driver_bytes": 0},
            })
            continue
        telemetry = "malformed" if config_path == "malformed" else {
            "peak_rss_bytes": 1024, "mps_driver_bytes": 0,
        }
        connection.send({"kind": "vectors", "vectors": message["queries"], "telemetry": telemetry})


def _construct(errors, session, mode, marker):
    try:
        PersonalLocalModelWorker(session, SimpleNamespace(config_path=mode, config_sha256=str(marker)),
                                 _test_worker_target=_generated_worker)
    except BaseException as exc:
        errors.append(exc)


def _embed(errors, worker):
    try:
        worker.embed_texts(("blocked",))
    except BaseException as exc:
        errors.append(exc)


@pytest.mark.parametrize("mode", ["blocked-construction", "blocked-inference"])
def test_supervised_worker_can_be_terminated_during_construction_and_inference(tmp_path, mode):
    import threading

    marker = tmp_path / "entered"
    session = _Session()
    started = time.monotonic()
    errors = []
    if mode == "blocked-construction":
        thread = threading.Thread(target=_construct, args=(errors, session, mode, marker))
    else:
        worker = PersonalLocalModelWorker(session, SimpleNamespace(config_path=mode, config_sha256=str(marker)),
                                         _test_worker_target=_generated_worker)
        thread = threading.Thread(target=_embed, args=(errors, worker))
    thread.start()
    deadline = time.monotonic() + 3
    while not marker.exists() and time.monotonic() < deadline:
        time.sleep(0.01)
    assert marker.exists()
    assert _terminate_worker_fail_closed(session.workers[0], grace_seconds=0.5)
    thread.join(timeout=2)
    assert not thread.is_alive()
    assert time.monotonic() - started < 4


def test_supervised_worker_reuses_resident_process_and_crash_fails_closed():
    session = _Session()
    worker = PersonalLocalModelWorker(session, SimpleNamespace(config_path="normal", config_sha256="unused"),
                                      _test_worker_target=_generated_worker)
    assert worker.embed_texts(("one",)) == ("one",)
    assert worker.embed_texts(("two",)) == ("two",)
    assert len(session.workers) == 1
    assert _terminate_worker_fail_closed(session.workers[0], grace_seconds=0.5)
    crashed = PersonalLocalModelWorker(_Session(), SimpleNamespace(config_path="crash", config_sha256="unused"),
                                       _test_worker_target=_generated_worker)
    with pytest.raises(RuntimeError):
        crashed.embed_texts(("crash",))

    malformed = PersonalLocalModelWorker(
        _Session(), SimpleNamespace(config_path="malformed", config_sha256="unused"),
        _test_worker_target=_generated_worker,
    )
    with pytest.raises(RuntimeError, match="TELEMETRY_INVALID"):
        malformed.embed_texts(("bad",))


@pytest.mark.parametrize("vectors", [
    np.zeros((1, 767), dtype=np.float32),
    np.zeros((1, 768), dtype=np.float64),
    np.full((1, 768), np.nan, dtype=np.float32),
])
def test_parent_checked_runtime_rejects_malformed_worker_embeddings(vectors):
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    from vip_fvs.local_semantic import CheckedRealEG2Runtime, DirectModalityEG2Identity

    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2", representation_version=2,
        model_revision="synthetic-revision", model_inventory_sha256="a" * 64,
        weights_sha256="b" * 64, processor_identity="SyntheticProcessor",
        processor_digest="c" * 64, tokenizer_inventory_sha256="d" * 64,
        effective_modality_config_sha256="e" * 64, runtime_lock_sha256="f" * 64,
        runtime_identity="synthetic-runtime", package_set_sha256="1" * 64,
        lexical_interpreter_sha256="2" * 64, encoder_contract_id="synthetic-encoder",
        encoder_implementation_sha256="3" * 64, prompt_name="Retrieval-query",
        prompt_task="search result", prompt_text="task: search result | query: ",
        route_contract_id="route-v2", preprocessing_policy_id="preprocess-v2", capability_kind="POINT",
    )
    profile = _build_direct_modality_eg2_profiles(identity)[1]
    runtime = CheckedRealEG2Runtime(
        profile=profile, text_encoder=lambda _queries: vectors,
        video_encoder=lambda _windows: None, is_test_double=False,
    )
    with pytest.raises(ValueError, match="REAL_EG2_QUERY_EMBEDDINGS_INVALID"):
        runtime.embed_texts(("query",))


def test_production_personal_opener_constructs_supervised_runtime_adapter(monkeypatch, tmp_path):
    import hashlib
    import json
    from vip_fvs import actual_pilot_search_transport as transport
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    from vip_fvs.local_semantic import DirectModalityEG2Identity
    from vip_fvs.personal_local_model_worker import PersonalLocalModelWorker

    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2", representation_version=2,
        model_revision="synthetic-revision", model_inventory_sha256="a" * 64,
        weights_sha256="b" * 64, processor_identity="SyntheticProcessor",
        processor_digest="c" * 64, tokenizer_inventory_sha256="d" * 64,
        effective_modality_config_sha256="e" * 64, runtime_lock_sha256="f" * 64,
        runtime_identity="synthetic-runtime", package_set_sha256="1" * 64,
        lexical_interpreter_sha256="2" * 64, encoder_contract_id="synthetic-encoder",
        encoder_implementation_sha256="3" * 64, prompt_name="Retrieval-query",
        prompt_task="search result", prompt_text="task: search result | query: ",
        route_contract_id="route-v2", preprocessing_policy_id="preprocess-v2", capability_kind="POINT",
    )
    identity_path = tmp_path / "identity.json"
    identity_raw = json.dumps(identity.canonical_record(), sort_keys=True, separators=(",", ":")).encode()
    identity_path.write_bytes(identity_raw)
    profile = _build_direct_modality_eg2_profiles(identity)[1]
    doc = {
        "schema_id": "vip07.personal-local-retrieval-config.v1", "index_root": str(tmp_path / "index"),
        "generation_id": "g", "revision_id": "r", "video_space_id": "space",
        "profile_fingerprint": profile.profile_fingerprint, "runtime_identity": profile.runtime_identity,
        "admission_receipt_sha256": "b" * 64,
        "artifact_commitments": {k: c * 64 for k, c in zip(("manifest", "database", "vectors", "seal"), "cdef")},
        "model_root": str(tmp_path / "model"), "model_revision": identity.model_revision,
        "weights_sha256": identity.weights_sha256, "processor_digest": identity.processor_digest,
        "model_inventory_sha256": identity.model_inventory_sha256, "representation_version": "direct-modality-v2",
        "direct_modality_identity_path": str(identity_path),
        "expected_direct_modality_identity_sha256": hashlib.sha256(identity_raw).hexdigest(),
        "precall_binding_path": str(tmp_path / "binding.json"), "expected_precall_binding_sha256": "4" * 64,
    }
    config_path = tmp_path / "personal.json"
    config_path.write_text(json.dumps(doc))
    monkeypatch.setattr(transport, "_require_offline_containment", lambda *_a, **_k: None)

    def generated_worker_factory(session, config):
        return PersonalLocalModelWorker(
            session,
            SimpleNamespace(config_path="production-double", config_sha256="generated"),
            _test_worker_target=_generated_worker,
        )

    monkeypatch.setattr(
        "vip_fvs.personal_local_model_worker.PersonalLocalModelWorker", generated_worker_factory,
    )
    args = SimpleNamespace(
        personal_local_retrieval_config=str(config_path), actual_pilot_retrieval_config=None,
        expected_actual_pilot_retrieval_config_sha256=None,
    )
    session = transport.open_actual_pilot_retrieval_from_transport_args(args)
    assert session._runtime is None
    runtime = session._text_runtime_loader()
    assert isinstance(runtime, __import__("vip_fvs.local_semantic", fromlist=["CheckedRealEG2Runtime"]).CheckedRealEG2Runtime)
    assert runtime.embed_texts(("generated",)).shape == (1, 768)

    # Exercise the production opener's real process adapter and verify that the
    # registered worker is confirmed dead before the resident MPS lane is released.
    assert len(session._workers) == 1
    worker_handle = session._workers[0]
    assert worker_handle.is_alive()
    release_observations = []

    def record_release(fd):
        release_observations.append((fd, worker_handle.is_alive()))

    monkeypatch.setattr(transport.GlobalMPSConcurrencyLock, "release_fd", staticmethod(record_release))
    session._resident_mps_lock_fd = 12345
    session.close()
    assert not worker_handle.is_alive()
    assert release_observations == [(12345, False)]
