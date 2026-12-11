"""Model-free tests for the local direct-modality V2 constructor boundary."""
from __future__ import annotations

import hashlib
import json


def test_idle_child_exits_when_session_deadline_expires(monkeypatch, tmp_path):
    import time
    from types import SimpleNamespace
    import pytest
    from vip_fvs import local_v2_session

    observed = []

    class IdleConnection:
        def __init__(self):
            self.closed = False

        def send(self, message):
            observed.append(message)

        def poll(self, timeout):
            assert timeout > 0
            time.sleep(timeout)
            return False

        def close(self):
            self.closed = True

    connection = IdleConnection()
    monkeypatch.setattr(local_v2_session, "_MAX_SESSION_SECONDS", 0.02)
    monkeypatch.setattr(local_v2_session, "_open_private_model_free_fixture_context", lambda: SimpleNamespace(
        limits={"max_wall_clock_seconds": 1, "max_queries": 1, "max_encoded_inputs": 1}
    ))

    local_v2_session._serve_child(
        connection,
        local_v2_session._ChildStartup(b"", "0" * 64, True, test_fixture=True),
    )

    assert observed == [
        {"kind": "ready"},
        {"kind": "error", "code": "LOCAL_V2_SESSION_EXPIRED"},
    ]
    assert connection.closed


def test_new_loader_constructs_direct_modality_v2_once_at_physical_boundary(tmp_path):
    from vip_fvs.eg2_candidate_identity import LocalV2ServingPrecallBinding, _PINNED_MODEL
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles, load_controlled_local_eg2_runtime
    from vip_fvs.local_semantic import DirectModalityEG2Identity

    modality = {"text": {"enabled": True}, "message": {"enabled": True}}
    prompt = "task: search result | query: "
    (tmp_path / "sentence_bert_config.json").write_text(json.dumps({"modality_config": modality}))
    (tmp_path / "config_sentence_transformers.json").write_text(
        json.dumps({"prompts": {"Retrieval-query": prompt}})
    )
    tokenizer = tmp_path / "tokenizer.json"
    tokenizer.write_bytes(b"model-free V2 tokenizer fixture")
    tokenizer_digest = hashlib.sha256(json.dumps(
        [{"path": "tokenizer.json", "sha256": hashlib.sha256(tokenizer.read_bytes()).hexdigest()}],
        sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()).hexdigest()
    effective_digest = hashlib.sha256(json.dumps(
        {"text": modality["text"]}, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()).hexdigest()
    identity = DirectModalityEG2Identity(
        "vip07-real-eg2-point-direct-modality-v2", 2, _PINNED_MODEL["model_revision"],
        _PINNED_MODEL["model_inventory_sha256"], _PINNED_MODEL["weights_sha256"],
        "EmbeddingGemma2Processor", _PINNED_MODEL["processor_digest"], tokenizer_digest,
        effective_digest, _PINNED_MODEL["runtime_lock_sha256"], _PINNED_MODEL["runtime_identity"],
        _PINNED_MODEL["package_set_sha256"], _PINNED_MODEL["lexical_interpreter_sha256"],
        "point-contract-v2", "a" * 64, "Retrieval-query", "search result", prompt,
        "route-v2", "preprocess-v2", "POINT",
    )
    profiles = _build_direct_modality_eg2_profiles(identity)
    record = {
        "schema_id": "vip07.eg2-local-v2-serving-binding.v1",
        "task_id": "VIP07-R261-LOCAL-V2-PRODUCT-SERVING-IMPLEMENTATION",
        "operational_scope": "LOCAL_V2_SERVING",
        "application_commit": "a" * 40, "application_tree": "b" * 40,
        "application_implementation_digests": {
            name: hashlib.sha256(("fixture:" + name).encode()).hexdigest()
            for name in ("local_semantic", "model_loader", "qualification", "observer")
        },
        "model_root": _PINNED_MODEL["model_root"],
        "runtime_identity": identity.runtime_identity,
        "model_revision": identity.model_revision,
        "model_inventory_sha256": identity.model_inventory_sha256,
        "weights_sha256": identity.weights_sha256,
        "processor_digest": identity.processor_digest,
        "runtime_lock_sha256": identity.runtime_lock_sha256,
        "package_set_sha256": identity.package_set_sha256,
        "qualification_preflight_sha256": "1" * 64,
        "qualification_receipt_sha256": "2" * 64,
        "historical_binding_sha256": "3" * 64,
        "representation_version": "direct-modality-v2",
        "effective_modality_config_sha256": effective_digest,
        "point_profile_fingerprint": profiles[0].profile_fingerprint,
        "video_profile_fingerprint": profiles[1].profile_fingerprint,
        "reservation_root": "/Users/test/LocalV2Reservations",
        "reservation_root_sha256": "7" * 64,
    }
    binding = LocalV2ServingPrecallBinding.from_mapping(record)
    order = []

    class Processor:
        pass

    class Module:
        def __init__(self):
            self.modality_config = dict(modality)
            self.processor = Processor()

    class SentenceTransformer:
        def __init__(self, *_args, **_kwargs):
            order.append("constructor")
            self.module = Module()

        def __getitem__(self, index):
            assert index == 0
            return self.module

    class Torch:
        bfloat16 = object()

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    point, video = load_controlled_local_eg2_runtime(
        model_root=tmp_path, model_revision=identity.model_revision,
        weights_sha256=identity.weights_sha256, processor_digest=identity.processor_digest,
        processor_observations_out=[], artifact_inventory_sha256=identity.model_inventory_sha256,
        representation_version="direct-modality-v2", direct_modality_identity=identity,
        expected_profile_fingerprints=tuple(p.profile_fingerprint for p in profiles),
        precall_binding=binding, expected_binding_digest=binding.sha256,
        expected_binding_values=record, model_entry_observations_out=[],
        _sentence_transformer_cls=SentenceTransformer, _torch_module=Torch(),
        _offline_override_for_test=True,
        _before_physical_load=lambda: order.append("authorized-boundary"),
    )

    assert order == ["authorized-boundary", "constructor"]
    assert point.profile.representation_identity.capability_kind == "POINT"
    assert video.profile.representation_identity.capability_kind == "VIDEO_WINDOW"
    assert point.profile.representation_identity.representation_version == 2
    assert video.profile.representation_identity.representation_version == 2


def test_local_v2_loader_rejects_unverified_startup_intent_before_constructor():
    import pytest
    from vip_fvs.eg2_model_loader import load_controlled_local_eg2_v2_runtime

    called = []

    class Constructor:
        def __init__(self, *_args, **_kwargs):
            called.append(True)

    with pytest.raises(ValueError, match="EG2_LOCAL_V2_STARTUP_CONFIG_UNVERIFIED"):
        load_controlled_local_eg2_v2_runtime(
            startup_config={"local_v2_selected": True}, technical_identity=object(), grant=object(),
            precall_binding=object(), reservation=object(),
            _sentence_transformer_cls=Constructor,
        )
    assert called == []


def test_public_session_opener_is_closed_and_requires_explicit_operator_selection():
    import argparse
    import inspect
    import pytest
    from vip_fvs.local_v2_session import (
        LocalV2SessionError, add_local_v2_startup_arguments,
        open_local_v2_from_transport_args, open_local_v2_serving_session,
    )

    assert tuple(inspect.signature(open_local_v2_serving_session).parameters) == (
        "selection", "startup_config",
    )
    with pytest.raises(LocalV2SessionError, match="LOCAL_V2_OPERATOR_SELECTION_REQUIRED"):
        open_local_v2_serving_session(selection=False, startup_config=object())
    with pytest.raises(LocalV2SessionError, match="LOCAL_V2_STARTUP_CONFIG_UNVERIFIED"):
        open_local_v2_serving_session(selection=True, startup_config=object())
    parser = argparse.ArgumentParser()
    add_local_v2_startup_arguments(parser)
    args = parser.parse_args([
        "--local-v2-selected", "--local-v2-config", "/tmp/v2.json",
        "--expected-local-v2-config-sha256", "a" * 64,
    ])
    assert (args.local_v2_selected, args.local_v2_config, args.expected_local_v2_config_sha256) == (
        True, "/tmp/v2.json", "a" * 64,
    )
    with pytest.raises(LocalV2SessionError, match="LOCAL_V2_STARTUP_FLAGS_INCOMPLETE"):
        open_local_v2_from_transport_args(argparse.Namespace(
            local_v2_selected=True, local_v2_config=None, expected_local_v2_config_sha256=None,
        ))


def test_spawned_child_reverifies_canonical_config_and_fails_closed():
    import hashlib
    import pytest
    from vip_fvs.local_v2_session import (
        LocalV2SessionError, LocalV2ServingSupervisor, _ChildStartup,
    )

    raw = b"{}"
    with pytest.raises(LocalV2SessionError, match="LOCAL_V2"):
        LocalV2ServingSupervisor(_ChildStartup(raw, hashlib.sha256(raw).hexdigest(), True))


def test_shared_supervisor_serves_repeated_nonqualifying_spawned_fixture_queries():
    import pytest
    from vip_fvs.local_v2_session import (
        LocalV2SessionError, LocalV2ServingSession, LocalV2ServingSupervisor,
    )

    session = LocalV2ServingSession(LocalV2ServingSupervisor._for_model_free_fixture_test())
    try:
        first = session.search("fixture query one", top_k=2)
        second = session.search("fixture query two", top_k=3)
        assert first["status"] == second["status"] == "NO_MATCH"
        assert first["qualification"] == second["qualification"] == "TEST_ONLY_NONQUALIFYING"
        assert first["physical_constructor_calls"] == second["physical_constructor_calls"] == 1
        assert first["encoded_fixture_inputs"] == second["encoded_fixture_inputs"] == 1
        assert first["query"] == "fixture query one" and first["top_k"] == 2
        assert second["query"] == "fixture query two" and second["top_k"] == 3
    finally:
        session.close()
    with pytest.raises(LocalV2SessionError, match="LOCAL_V2_SESSION_CLOSED"):
        session.search("after close")
