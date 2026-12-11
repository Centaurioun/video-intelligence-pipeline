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
        {"kind": "ready", "max_wall_clock_seconds": 1},
        {"kind": "error", "code": "LOCAL_V2_SESSION_EXPIRED"},
    ]
    assert connection.closed


def test_read_pinned_file_accepts_concrete_posix_path(tmp_path):
    from vip_fvs.local_v2_session import _read_pinned_file
    raw = b"verified fixture"
    path = tmp_path / "pinned.json"
    path.write_bytes(raw)
    assert type(path) is not __import__("pathlib").Path
    assert _read_pinned_file(path, hashlib.sha256(raw).hexdigest()) == raw


def test_resource_sampling_uses_resource_context_temp_root(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from vip_fvs import local_v2_session
    observed = []
    import vip_fvs.eg2_model_loader as loader
    monkeypatch.setattr(loader, "sample_local_mps_resources", lambda started, root: observed.append(root) or
                        SimpleNamespace(peak_rss_bytes=0, mps_driver_bytes=0, temp_bytes=0))
    local_v2_session._enforce_sampled_resources(
        local_v2_session._ResourceContext(tmp_path, {"max_rss_bytes": 1, "max_mps_driver_bytes": 1,
                                                    "max_temp_bytes": 1}), 0.0,
    )
    assert observed == [tmp_path]


def test_expired_search_closes_supervisor_without_reentrant_lock_deadlock():
    import threading
    import time
    from types import SimpleNamespace
    import pytest
    from vip_fvs import local_v2_session

    supervisor = object.__new__(local_v2_session.LocalV2ServingSupervisor)
    supervisor._lock = threading.Lock()
    supervisor._closed = False
    supervisor._shutdown_requested = threading.Event()
    supervisor._started = time.monotonic() - 61
    supervisor._signed_session_seconds = 60
    supervisor._process = SimpleNamespace(is_alive=lambda: False)
    supervisor._connection = SimpleNamespace(writable=False, close=lambda: None)
    closed = []
    supervisor._terminate = lambda: closed.append(True)
    failures = []
    worker = threading.Thread(target=lambda: _capture_error(
        failures, lambda: supervisor.search("late query"), local_v2_session.LocalV2SessionError,
    ), daemon=True)
    worker.start()
    worker.join(0.2)
    assert not worker.is_alive(), "search deadlocked while closing after expiry"
    assert failures and "SESSION_EXPIRED" in str(failures[0])
    assert closed == [True]


def test_parent_receive_uses_shorter_signed_session_deadline():
    import time
    from types import SimpleNamespace
    from vip_fvs import local_v2_session

    seen = []
    supervisor = object.__new__(local_v2_session.LocalV2ServingSupervisor)
    supervisor._signed_session_seconds = 0.02
    supervisor._started = time.monotonic()
    supervisor._connection = SimpleNamespace(
        poll=lambda timeout: seen.append(timeout) or True,
        recv=lambda: {"kind": "result"},
    )
    assert supervisor._receive()["kind"] == "result"
    assert len(seen) == 1 and 0 < seen[0] <= 0.02


def test_parent_refuses_result_received_after_signed_deadline(monkeypatch):
    from types import SimpleNamespace
    import pytest
    from vip_fvs import local_v2_session

    supervisor = object.__new__(local_v2_session.LocalV2ServingSupervisor)
    supervisor._signed_session_seconds = 0.02
    supervisor._started = 10.0
    ticks = iter((10.0, 10.03))
    monkeypatch.setattr(local_v2_session.time, "monotonic", lambda: next(ticks))
    terminated = []
    supervisor._terminate = lambda: terminated.append(True)
    supervisor._connection = SimpleNamespace(
        poll=lambda _timeout: True,
        recv=lambda: {"kind": "result", "result": {"hits": []}},
    )
    with pytest.raises(local_v2_session.LocalV2SessionError, match="SESSION_DEADLINE"):
        supervisor._receive()
    assert terminated == [True]


def test_timeout_marks_closed_and_closes_ipc_even_when_child_cannot_be_reaped():
    import time
    from types import SimpleNamespace
    import pytest
    from vip_fvs import local_v2_session

    class StuckProcess:
        def is_alive(self):
            return True

        def join(self, _timeout):
            pass

        def terminate(self):
            pass

        def kill(self):
            pass

    class Connection:
        closed = False

        def poll(self, _timeout):
            return False

        def close(self):
            self.closed = True

    supervisor = object.__new__(local_v2_session.LocalV2ServingSupervisor)
    supervisor._started = time.monotonic() - 61
    supervisor._signed_session_seconds = 60
    supervisor._closed = False
    supervisor._process = StuckProcess()
    supervisor._connection = Connection()
    with pytest.raises(local_v2_session.LocalV2SessionError, match="CHILD_REAP_FAILED"):
        supervisor._receive()
    assert supervisor._closed
    assert supervisor._connection.closed


def test_concurrent_query_returns_busy_without_waiting_for_active_query():
    import threading
    import time
    from types import SimpleNamespace
    import pytest
    from vip_fvs import local_v2_session

    entered = threading.Event()
    release = threading.Event()
    supervisor = object.__new__(local_v2_session.LocalV2ServingSupervisor)
    supervisor._lock = threading.Lock()
    supervisor._closed = False
    supervisor._shutdown_requested = threading.Event()
    supervisor._started = time.monotonic()
    supervisor._signed_session_seconds = 60
    supervisor._connection = SimpleNamespace(send=lambda _message: None)
    supervisor._receive = lambda: (entered.set(), release.wait(2), {"kind": "result", "result": {}})[2]
    failures = []
    first = threading.Thread(target=lambda: _capture_error(
        failures, lambda: supervisor.search("first"), RuntimeError,
    ), daemon=True)
    first.start()
    assert entered.wait(0.2)
    start = time.monotonic()
    with pytest.raises(local_v2_session.LocalV2SessionError, match="SESSION_BUSY"):
        supervisor.search("second")
    assert time.monotonic() - start < 0.2
    release.set()
    first.join(0.5)
    assert not first.is_alive()


def test_close_terminates_active_query_without_waiting_for_session_lock():
    import threading
    import time
    from types import SimpleNamespace
    import pytest
    from vip_fvs import local_v2_session

    entered = threading.Event()
    terminate_called = threading.Event()
    connection_closed = threading.Event()
    supervisor = object.__new__(local_v2_session.LocalV2ServingSupervisor)
    supervisor._lock = threading.Lock()
    supervisor._closed = False
    supervisor._shutdown_requested = threading.Event()
    supervisor._started = time.monotonic()
    supervisor._signed_session_seconds = 60
    supervisor._connection = SimpleNamespace(send=lambda _message: None, close=connection_closed.set)
    supervisor._process = SimpleNamespace(is_alive=lambda: False)

    def blocked_receive():
        entered.set()
        assert connection_closed.wait(1)
        return {"kind": "result", "result": {"must_not_publish": True}}

    def terminate():
        terminate_called.set()
        connection_closed.set()

    supervisor._receive = blocked_receive
    supervisor._terminate = terminate
    failures = []
    request = threading.Thread(target=lambda: _capture_error(
        failures, lambda: supervisor.search("active"), local_v2_session.LocalV2SessionError,
    ), daemon=True)
    request.start()
    assert entered.wait(0.2)
    shutdown = threading.Thread(target=supervisor.close, daemon=True)
    shutdown.start()
    shutdown.join(0.2)
    assert not shutdown.is_alive(), "shutdown waited for the query lock"
    request.join(0.5)
    assert not request.is_alive()
    assert terminate_called.is_set()
    assert supervisor._closed
    assert failures and "SESSION_CLOSED" in str(failures[0])


def test_supervisor_applies_signed_deadline_before_waiting_for_construction_ready(monkeypatch):
    import time
    from types import SimpleNamespace
    import pytest
    from vip_fvs import local_v2_session

    polls = []

    class Connection:
        def __init__(self, responses):
            self.responses = iter(responses)
            self.writable = False

        def poll(self, timeout):
            polls.append(timeout)
            return True

        def recv(self):
            return next(self.responses)

        def close(self):
            pass

    connection = Connection([
        {"kind": "constructing", "max_wall_clock_seconds": 4, "elapsed_seconds": 1,
         "authority_remaining_seconds": 2},
        {"kind": "ready", "max_wall_clock_seconds": 4},
    ])

    class Process:
        def __init__(self, *_args, **_kwargs):
            pass

        def start(self):
            pass

        def is_alive(self):
            return False

    context = SimpleNamespace(Pipe=lambda **_kwargs: (connection, SimpleNamespace(close=lambda: None)),
                              Process=Process)
    monkeypatch.setattr(local_v2_session.multiprocessing, "get_context", lambda _kind: context)
    before = time.monotonic()
    supervisor = local_v2_session.LocalV2ServingSupervisor(
        local_v2_session._ChildStartup(b"{}", "0" * 64, True),
    )
    assert supervisor._deadline_monotonic <= before + 2.05
    assert len(polls) == 2
    assert polls[1] <= 2.05


def test_query_result_is_refused_when_any_signed_authority_expires_during_work(monkeypatch):
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    from vip_fvs import local_v2_session

    now = [datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)]
    context = local_v2_session._ProductionContext(
        config=SimpleNamespace(reservation_root="unused"), commitment=None, point_runtime=None,
        video_runtime=None, paths=None, limits={"max_queries": 1, "max_encoded_inputs": 1,
                                               "max_wall_clock_seconds": 10, "max_rss_bytes": 1,
                                               "max_mps_driver_bytes": 1, "max_temp_bytes": 1},
        reservation=None, authority_expires_at=now[0] + timedelta(seconds=1),
            exact_query_commitment=SimpleNamespace(
                schema_id="vip07.local-v2-exact-query.v1", algorithm="SHA-256",
                digest=hashlib.sha256(b"VIP07:LOCAL-V2-EXACT-QUERY:v1\x00bounded").hexdigest(),
            ),
    )

    class FakeConnection:
        def __init__(self):
            self.messages = []
            self.polled = False

        def send(self, message):
            self.messages.append(message)

        def poll(self, _timeout):
            if not self.polled:
                self.polled = True
                return True
            return False

        def recv(self):
            return {"kind": "search", "query": "bounded", "top_k": 1}

        def close(self):
            pass

    connection = FakeConnection()
    from vip_fvs import local_v2_authority
    monkeypatch.setattr(local_v2_session, "datetime", SimpleNamespace(now=lambda *_a, **_k: now[0]))
    monkeypatch.setattr(local_v2_session, "_read_config", lambda *_a, **_k: b"{}")
    monkeypatch.setattr(local_v2_authority, "load_local_v2_startup_config", lambda *_a, **_k: object())
    monkeypatch.setattr(local_v2_session, "_open_production_context", lambda *_a, **_k: context)
    monkeypatch.setattr(local_v2_session, "_search_context", lambda *_a, **_k: (
        now.__setitem__(0, now[0] + timedelta(seconds=2)) or {"hits": ["synthetic"]}
    ))
    monkeypatch.setattr(local_v2_session, "_enforce_sampled_resources", lambda *_a, **_k: None)
    local_v2_session._serve_child(
        connection, local_v2_session._ChildStartup(b"{}", "0" * 64, True),
    )
    assert {"kind": "ready", "max_wall_clock_seconds": 10} in connection.messages
    assert not any(message.get("kind") == "result" for message in connection.messages)
    assert any(message.get("kind") == "error"
               and message.get("code") == "LOCAL_V2_AUTHORITY_EXPIRED_DURING_OPERATION"
               for message in connection.messages)


def test_minimum_authority_deadline_includes_every_proof_and_status_expiry():
    from datetime import datetime, timezone
    from types import SimpleNamespace
    from vip_fvs.local_v2_session import _minimum_authority_expiry

    def expiry(day):
        return datetime(2026, 12, day, tzinfo=timezone.utc)

    grant = SimpleNamespace(
        payload=SimpleNamespace(expires_at="2026-12-19T00:00:00Z"),
        trust_valid_until=expiry(18),
    )
    serving_status = SimpleNamespace(valid_until=expiry(17))
    rights = SimpleNamespace(payload=SimpleNamespace(expires_at="2026-12-16T00:00:00Z"))
    output = SimpleNamespace(payload=SimpleNamespace(expires_at="2026-12-15T00:00:00Z"))
    rights_status = SimpleNamespace(valid_until=expiry(14))
    output_status = SimpleNamespace(valid_until=expiry(13))
    assert _minimum_authority_expiry(
        grant, serving_status, rights, output, rights_status, output_status,
    ) == expiry(13)


def test_supervisor_query_error_closes_and_reaps_without_reentrant_locking():
    import threading
    import time
    from types import SimpleNamespace
    import pytest
    from vip_fvs import local_v2_session

    supervisor = object.__new__(local_v2_session.LocalV2ServingSupervisor)
    supervisor._lock = threading.Lock()
    supervisor._closed = False
    supervisor._shutdown_requested = threading.Event()
    supervisor._started = time.monotonic()
    supervisor._signed_session_seconds = 60
    sent = []
    supervisor._connection = SimpleNamespace(
        writable=False, send=lambda message: sent.append(message), close=lambda: None,
    )
    terminated = []
    supervisor._terminate = lambda: terminated.append(True)
    supervisor._process = SimpleNamespace(is_alive=lambda: False)
    supervisor._receive = lambda: {"kind": "error", "code": "FIXTURE_ERROR"}
    failures = []
    worker = threading.Thread(target=lambda: _capture_error(
        failures, lambda: supervisor.search("query"), local_v2_session.LocalV2SessionError,
    ), daemon=True)
    worker.start()
    worker.join(0.2)
    assert not worker.is_alive(), "query error cleanup deadlocked"
    assert failures and "FIXTURE_ERROR" in str(failures[0])
    assert terminated == [True]
    assert supervisor._closed


def test_supervisor_send_failure_closes_and_reaps_child():
    import threading
    import time
    from types import SimpleNamespace
    import pytest
    from vip_fvs import local_v2_session

    supervisor = object.__new__(local_v2_session.LocalV2ServingSupervisor)
    supervisor._lock = threading.Lock()
    supervisor._closed = False
    supervisor._shutdown_requested = threading.Event()
    supervisor._started = time.monotonic()
    supervisor._signed_session_seconds = 60
    supervisor._connection = SimpleNamespace(send=lambda _message: (_ for _ in ()).throw(BrokenPipeError()))
    terminated = []
    supervisor._terminate = lambda: terminated.append(True)
    supervisor._process = SimpleNamespace(is_alive=lambda: False)
    with pytest.raises(local_v2_session.LocalV2SessionError, match="CHILD_TERMINATED"):
        supervisor.search("query")
    assert terminated == [True]
    assert supervisor._closed


def test_receive_reaps_child_after_eof_invalid_response_or_poll_failure():
    import time
    from types import SimpleNamespace
    import pytest
    from vip_fvs import local_v2_session

    for response, expected in ((EOFError(), "CHILD_TERMINATED"), ([], "RESPONSE_INVALID")):
        supervisor = object.__new__(local_v2_session.LocalV2ServingSupervisor)
        supervisor._started = time.monotonic()
        supervisor._signed_session_seconds = 60
        terminated = []
        supervisor._terminate = lambda: terminated.append(True)

        def receive(response=response):
            if isinstance(response, BaseException):
                raise response
            return response

        supervisor._connection = SimpleNamespace(poll=lambda _timeout: True, recv=receive)
        with pytest.raises(local_v2_session.LocalV2SessionError, match=expected):
            supervisor._receive()
        assert terminated == [True]
        assert supervisor._closed

    supervisor = object.__new__(local_v2_session.LocalV2ServingSupervisor)
    supervisor._started = time.monotonic()
    supervisor._signed_session_seconds = 60
    terminated = []
    supervisor._terminate = lambda: terminated.append(True)
    supervisor._connection = SimpleNamespace(
        poll=lambda _timeout: (_ for _ in ()).throw(OSError("IPC poll failed")),
    )
    with pytest.raises(local_v2_session.LocalV2SessionError, match="CHILD_TERMINATED"):
        supervisor._receive()
    assert terminated == [True]
    assert supervisor._closed


def test_supervisor_start_failure_closes_both_pipe_endpoints(monkeypatch):
    from types import SimpleNamespace
    import pytest
    from vip_fvs import local_v2_session

    endpoints = [SimpleNamespace(closed=False, close=lambda: None) for _ in range(2)]
    for endpoint in endpoints:
        endpoint.close = lambda endpoint=endpoint: setattr(endpoint, "closed", True)

    class Process:
        def __init__(self, *_args, **_kwargs):
            pass

        def start(self):
            raise RuntimeError("spawn unavailable")

    context = SimpleNamespace(Pipe=lambda **_kwargs: tuple(endpoints),
                              Process=Process)
    monkeypatch.setattr(local_v2_session.multiprocessing, "get_context", lambda _name: context)
    with pytest.raises(RuntimeError, match="spawn unavailable"):
        local_v2_session.LocalV2ServingSupervisor(
            local_v2_session._ChildStartup(b"", "0" * 64, True),
        )
    assert all(endpoint.closed for endpoint in endpoints)


def test_ordinary_admission_reader_preserves_the_verified_eight_part_contract(monkeypatch):
    from datetime import datetime, timezone
    from vip_fvs import local_v2_session
    values = tuple(object() for _ in range(8))
    monkeypatch.setattr(local_v2_session, "_read_ordinary_snapshot", lambda *_args: values, raising=False)
    snapshot, capability = local_v2_session._ordinary_admission_snapshot(
        object(), object(), datetime.now(timezone.utc),
    )
    assert (snapshot, capability) == values[:2]


def _capture_error(destination, call, error_type):
    try:
        call()
    except error_type as exc:
        destination.append(exc)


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


def test_exact_query_commitment_uses_exact_utf8_bytes_and_rejects_mutations_before_use():
    import pytest
    from types import SimpleNamespace
    from vip_fvs.local_v2_session import LocalV2SessionError, _require_exact_query_commitment

    query = "Bale barında egzersiz yapan dansçıyı bul."
    digest = hashlib.sha256(b"VIP07:LOCAL-V2-EXACT-QUERY:v1\x00" + query.encode("utf-8")).hexdigest()
    context = SimpleNamespace(exact_query_commitment=SimpleNamespace(
        schema_id="vip07.local-v2-exact-query.v1", algorithm="SHA-256", digest=digest,
    ))
    _require_exact_query_commitment(context, query)
    for changed in (query + " ", query.lower(), query.replace("ı", "i")):
        with pytest.raises(LocalV2SessionError, match="EXACT_QUERY_COMMITMENT_MISMATCH"):
            _require_exact_query_commitment(context, changed)
    with pytest.raises(LocalV2SessionError, match="EXACT_QUERY_ENCODING_INVALID"):
        _require_exact_query_commitment(context, "bad surrogate \ud800")
