"""Unit and MCP integration tests for the bounded, session-isolated query-vector LRU."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace

import anyio
import pytest
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage
from persistent_local_index.video_persistence import (
    build_video_identity,
    open_video_revision,
    video_revision_paths,
)
from personal_library_examples import RELEASE, _generated_video_spec

from vip_fvs import personal_delivery
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
from vip_fvs._query_vector_lru import (
    QueryVectorLRU,
    SessionQueryVectorClient,
    _entry_payload_bytes,
    _pack_float64,
    resolve_session_query_client,
    unwrap_query_vector_client,
)
from vip_fvs.personal_library_indexing import (
    VideoWindowUnit,
    execute_video_index_job,
    finish_video_index_job,
)
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import ExecutionObservation, JobStore
from vip_fvs.personal_library_publication import _validate_search_profile, publish
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_model_client import PersonalModelExecutionClient
from vip_fvs.personal_model_ipc import ReleaseIdentity
from vip_fvs.personal_production import production_release


def _unit_vec(values: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in values))
    return [v / norm for v in values]


class _CountingTextClient:
    """Deterministic unit-norm text embedder that counts encoder calls."""

    def __init__(self, release: ReleaseIdentity = RELEASE) -> None:
        self._release = release
        self.config_digest = "cfg-v1"
        self.calls: list[tuple[str, ...]] = []

    def embed_texts(self, texts, *, timeout: float = 10) -> list[list[float]]:
        self.calls.append(tuple(texts))
        result: list[list[float]] = []
        for text in texts:
            digest = hashlib.sha256(
                f"{self._release.revision}:{self.config_digest}:{text}".encode(),
            ).digest()
            raw = [1.0 + (digest[idx] / 255.0) for idx in range(2)]
            result.append(_unit_vec(raw))
        return result


class _StaticIndexOwner:
    """Minimal execution owner and video embedder for synthetic indexing."""

    def __init__(self, vector: list[float]) -> None:
        self._vector = _unit_vec(vector)

    def inspect(self, job_id: str, execution_id: str) -> ExecutionObservation:
        return ExecutionObservation(True, job_id, execution_id, running=True)

    def embed_videos(self, videos, *, timeout: float = 10) -> list[list[float]]:
        return [list(self._vector) for _ in videos]


def _publish_synthetic_library(
    state: Path,
    folder: Path,
    video_name: str,
    vector: list[float],
) -> tuple[str, str]:
    folder.mkdir(parents=True, exist_ok=True)
    video_file = folder / video_name
    video_file.write_bytes(f"synthetic-{video_name}".encode())

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        desktop = personal_delivery.DeliveryService(
            state, registry, jobs, client=None, allowed=None, desktop=True,
        )
        lib_id = desktop.desktop("library_create", {"path": str(folder)})["library_id"]
        root = InventoryRoot.create(folder, lib_id)
        inventory = scan_inventory(root)
        entry = inventory.entries[0]
        spec, window, bindings = _generated_video_spec(entry, b"frame-bytes")
        identity = build_video_identity(spec)
        paths = video_revision_paths(
            state / "index", identity.video_generation_id, identity.video_revision_id,
        )
        unit = VideoWindowUnit(entry, window, bindings)
        job = jobs.create_job(lib_id, unit_ids=(unit.fingerprint,))
        jobs.transition(job.job_id, "RUNNING", execution_id="exec-1")
        owner = _StaticIndexOwner(vector)
        with open_video_revision(paths, identity, create=True) as store:
            execute_video_index_job(
                inventory_root=root,
                inventory=inventory,
                job_store=jobs,
                job_id=job.job_id,
                execution_owner=owner,
                video_store=store,
                units=(unit,),
                client=owner,
                batch_size=1,
            )
        finish_video_index_job(
            paths, identity, root, inventory, jobs, job.job_id, owner,
        )
        manifest = publish(
            state / "index",
            root,
            inventory,
            jobs,
            job.job_id,
            identity,
            expected_current=None,
        )
        return lib_id, manifest.sha256
    finally:
        jobs.close()
        registry.close()


def _make_delivery_service(
    state: Path,
    client: object,
) -> personal_delivery.DeliveryService:
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    return personal_delivery.DeliveryService(
        state, registry, jobs, client, allowed=None, desktop=False,
    )


def _close_service(service: personal_delivery.DeliveryService) -> None:
    service.jobs.close()
    service.registry.close()


def _run_mcp_calls(server, calls: list[tuple[str, dict[str, object]]]) -> list[object]:
    async def _run():
        c_send, s_recv = anyio.create_memory_object_stream[SessionMessage](0)
        s_send, c_recv = anyio.create_memory_object_stream[SessionMessage](0)
        outputs: list[object] = []
        async with anyio.create_task_group() as group:
            group.start_soon(
                server.run,
                s_recv,
                s_send,
                server.create_initialization_options(),
            )
            async with ClientSession(c_recv, c_send) as session:
                await session.initialize()
                for name, arguments in calls:
                    outputs.append(await session.call_tool(name, arguments))
            await c_send.aclose()
            await c_recv.aclose()
            group.cancel_scope.cancel()
        return outputs

    return anyio.run(_run)


def _decode_tool_result(result) -> dict[str, object]:
    return json.loads(result.content[0].text)


def test_lru_enforces_entry_and_byte_bounds_and_copy_immutability() -> None:
    vec_a = _unit_vec([math.sqrt(0.3), -math.sqrt(0.7), 0.123456789, -0.987654321])
    vec_b = _unit_vec([0.0, 1.0, 0.0, 0.0])
    vec_c = _unit_vec([0.0, 0.0, 1.0, 0.0])
    key_a = ("s1", "cfg", "a" * 64)
    key_b = ("s1", "cfg", "b" * 64)
    key_c = ("s1", "cfg", "c" * 64)

    cache = QueryVectorLRU(max_entries=2, max_bytes=4096)
    assert cache.put(key_a, vec_a) is True
    stored_entry = cache._entries[key_a]
    assert type(stored_entry.vector_bytes) is bytes
    assert len(stored_entry.vector_bytes) == len(vec_a) * 8
    expected_bytes = _entry_payload_bytes(key_a, stored_entry.vector_bytes)
    assert stored_entry.payload_bytes == expected_bytes
    assert cache.current_payload_bytes == cache.current_bytes == expected_bytes
    assert cache.put(key_b, vec_b) is True
    hit_a = cache.get(key_a)
    assert hit_a == vec_a
    hit_a[0] = 999.0
    assert cache.get(key_a) == vec_a
    assert cache.put(key_c, vec_c) is True
    assert len(cache) == 2
    assert cache.evictions == 1
    assert cache.get(key_b) is None
    assert cache.get(key_a) == vec_a
    assert cache.get(key_c) == vec_c

    single_entry_bytes = _entry_payload_bytes(key_a, _pack_float64(vec_a))
    byte_cache = QueryVectorLRU(max_entries=10, max_bytes=single_entry_bytes)
    assert byte_cache.max_payload_bytes == byte_cache.max_bytes == single_entry_bytes
    assert byte_cache.put(key_a, vec_a) is True
    assert byte_cache.current_payload_bytes == single_entry_bytes
    assert byte_cache.put(key_b, vec_b) is True
    assert len(byte_cache) == 1
    assert byte_cache.evictions == 1
    assert byte_cache.current_bytes <= byte_cache.max_bytes

    oversized_vec = _unit_vec([1.0] * 16)
    assert byte_cache.put(key_c, oversized_vec) is False
    assert byte_cache.oversized_rejections == 1
    assert len(byte_cache) == 1
    assert byte_cache.get(key_b) == vec_b


def test_lru_rejects_invalid_vectors_and_bounds() -> None:
    with pytest.raises(ValueError, match="QUERY_CACHE_MAX_ENTRIES_INVALID"):
        QueryVectorLRU(max_entries=0)
    with pytest.raises(ValueError, match="QUERY_CACHE_MAX_BYTES_INVALID"):
        QueryVectorLRU(max_bytes=0)

    cache = QueryVectorLRU(max_entries=4, max_bytes=4096)
    key = ("s1", "cfg", "d" * 64)
    assert cache.put(key, []) is False
    assert cache.put(key, [float("nan"), 1.0]) is False
    assert cache.put(key, [float("inf"), 0.0]) is False
    assert cache.put(key, [2.0, 0.0]) is False
    assert cache.put(key, [True, False]) is False
    assert cache.put(key, [1.0], expected_dim=2) is False
    with pytest.raises(ValueError, match="QUERY_CACHE_EXPECTED_DIM_INVALID"):
        cache.put(key, [1.0], expected_dim=0)
    assert len(cache) == 0
    assert cache.current_bytes == 0


def test_mcp_search_and_shortlist_reduce_encoder_calls_with_identical_rankings(
    tmp_path: Path,
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    lib1, _ = _publish_synthetic_library(
        state, tmp_path / "lib1", "a.mp4", [1.0, 0.2],
    )
    lib2, _ = _publish_synthetic_library(
        state, tmp_path / "lib2", "b.mp4", [0.2, 1.0],
    )

    baseline_client = _CountingTextClient()
    policy = PersonalMcpSessionPolicy("session-rank", allow_all_registered=True)
    uncached_1 = personal_delivery._invoke_personal_mcp_operation(
        state,
        baseline_client,
        None,
        "library_search",
        {"library_id": lib1, "query": "sunset beach", "top_k": 5},
        session_policy=policy,
    )
    uncached_2 = personal_delivery._invoke_personal_mcp_operation(
        state,
        baseline_client,
        None,
        "library_search",
        {"library_id": lib2, "query": "sunset beach", "top_k": 5},
        session_policy=policy,
    )
    assert len(baseline_client.calls) == 2

    cached_client = _CountingTextClient()
    service = _make_delivery_service(state, cached_client)
    try:
        server, session_wrapper = personal_delivery._build_personal_mcp_server(
            service, session_policy=policy,
        )
        q_sunset = {"library_id": lib1, "query": "sunset beach", "top_k": 5}
        q_sunset_2 = {"library_id": lib2, "query": "sunset beach", "top_k": 5}
        shortlist_1 = {
            "library_ids": [lib1, lib2],
            "english_query": "sunset beach",
        }
        shortlist_2 = {
            "library_ids": [lib1, lib2],
            "english_query": "mountain hike",
        }
        results = _run_mcp_calls(server, [
            ("library_search", q_sunset),
            ("library_search", q_sunset_2),
            ("library_search", q_sunset),
            ("library_shortlist", shortlist_1),
            ("library_shortlist", shortlist_2),
        ])
    finally:
        _close_service(service)

    payloads = [_decode_tool_result(item) for item in results]
    assert payloads[0]["hits"] == uncached_1["hits"]
    assert payloads[1]["hits"] == uncached_2["hits"]
    assert payloads[2]["hits"] == uncached_1["hits"]
    assert payloads[3]["status"] == "OK"
    assert payloads[4]["status"] == "OK"
    assert len(payloads[3]["hits"]) == 2
    assert len(cached_client.calls) == 2
    assert session_wrapper.query_cache.hits >= 4
    assert len(session_wrapper.query_cache) == 0
    assert session_wrapper.query_cache.current_bytes == 0


def test_session_isolation_and_cross_session_wrapper_rejection(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    lib1, _ = _publish_synthetic_library(
        state, tmp_path / "lib1", "a.mp4", [1.0, 0.0],
    )

    shared_client = _CountingTextClient()
    service = _make_delivery_service(state, shared_client)
    try:
        policy_a = PersonalMcpSessionPolicy("session-a", allow_all_registered=True)
        policy_b = PersonalMcpSessionPolicy("session-b", allow_all_registered=True)
        server_a, wrapper_a = personal_delivery._build_personal_mcp_server(
            service, session_policy=policy_a,
        )
        server_b, wrapper_b = personal_delivery._build_personal_mcp_server(
            service, session_policy=policy_b,
        )
        assert wrapper_a.query_cache is not wrapper_b.query_cache

        args = {"library_id": lib1, "query": "ocean waves", "top_k": 5}
        _run_mcp_calls(server_a, [
            ("library_search", args),
            ("library_search", args),
        ])
        assert len(shared_client.calls) == 1
        assert len(wrapper_a.query_cache) == 0

        _run_mcp_calls(server_b, [("library_search", args)])
        assert len(shared_client.calls) == 2

        direct_wrapper_a = SessionQueryVectorClient(shared_client, "session-a")
        personal_delivery._invoke_personal_mcp_operation(
            state,
            direct_wrapper_a,
            None,
            "library_search",
            {"library_id": lib1, "query": "private query", "top_k": 5},
            session_policy=policy_a,
        )
        assert len(shared_client.calls) == 3
        assert len(direct_wrapper_a.query_cache) == 1
        assert resolve_session_query_client(direct_wrapper_a, policy_b) is shared_client

        personal_delivery._invoke_personal_mcp_operation(
            state,
            direct_wrapper_a,
            None,
            "library_search",
            {"library_id": lib1, "query": "private query", "top_k": 5},
            session_policy=policy_b,
        )
        assert len(shared_client.calls) == 4
    finally:
        _close_service(service)


def test_model_and_config_changes_invalidate_cache_and_preserve_profile_verification(
    tmp_path: Path,
) -> None:
    client = _CountingTextClient(RELEASE)
    wrapper = SessionQueryVectorClient(client, "session-cfg")
    v1 = wrapper.embed_texts(["city lights"])
    assert len(client.calls) == 1
    assert wrapper.embed_texts(["city lights"]) == v1
    assert len(client.calls) == 1

    client._release = ReleaseIdentity("generated-video-profile", "r2", "b" * 64)
    v2 = wrapper.embed_texts(["city lights"])
    assert len(client.calls) == 2
    assert v2 != v1
    assert len(wrapper.query_cache) == 1

    client.config_digest = "cfg-v2"
    v3 = wrapper.embed_texts(["city lights"])
    assert len(client.calls) == 3
    assert v3 != v2
    assert len(wrapper.query_cache) == 1

    prod_identity = SimpleNamespace(generation={"qualification_mode": "PERSONAL_LOCAL"})
    synth_identity = SimpleNamespace(generation={"qualification_mode": "SYNTHETIC"})
    real_client = PersonalModelExecutionClient(
        tmp_path / "owner.sock", production_release(), client_id="mcp-test",
    )
    wrapped_real = SessionQueryVectorClient(real_client, "session-prod")
    assert unwrap_query_vector_client(wrapped_real) is real_client
    _validate_search_profile(prod_identity, wrapped_real)

    with pytest.raises(ValueError, match="LIBRARY_INDEX_PROFILE_MISMATCH"):
        _validate_search_profile(synth_identity, wrapped_real)

    class _ForgedWrapper(SessionQueryVectorClient):
        pass

    forged = _ForgedWrapper(real_client, "session-forged")
    with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
        _validate_search_profile(prod_identity, forged)

    with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
        _validate_search_profile(prod_identity, wrapper)


def test_fresh_auth_revocation_offline_and_digest_checks_remain_enforced(
    tmp_path: Path,
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    folder = tmp_path / "lib1"
    lib1, _ = _publish_synthetic_library(state, folder, "a.mp4", [1.0, 0.0])

    client = _CountingTextClient()
    wrapper = SessionQueryVectorClient(client, "session-fresh")
    policy = PersonalMcpSessionPolicy("session-fresh", allow_all_registered=True)

    ok_result = personal_delivery._invoke_personal_mcp_operation(
        state,
        wrapper,
        None,
        "library_search",
        {"library_id": lib1, "query": "forest trail", "top_k": 5},
        session_policy=policy,
    )
    assert ok_result["status"] == "OK"
    assert len(wrapper.query_cache) == 1

    current_pointer = state / "index" / lib1 / "current"
    original_token = current_pointer.read_text(encoding="ascii")
    current_pointer.write_text("0" * 64, encoding="ascii")
    corrupt_result = personal_delivery._invoke_personal_mcp_operation(
        state,
        wrapper,
        None,
        "library_search",
        {"library_id": lib1, "query": "forest trail", "top_k": 5},
        session_policy=policy,
    )
    assert corrupt_result["status"] == "ERROR"
    assert corrupt_result["error_code"] == "LIBRARY_GENERATION_INVALID"
    current_pointer.write_text(original_token, encoding="ascii")

    folder.rename(tmp_path / "lib1_offline")
    status_offline = personal_delivery._invoke_personal_mcp_operation(
        state,
        wrapper,
        None,
        "library_status",
        {"library_id": lib1},
        session_policy=policy,
    )
    assert status_offline["status"] == "OK"
    assert status_offline["availability"] == "OFFLINE"

    (state / lib1).unlink()
    revoked_result = personal_delivery._invoke_personal_mcp_operation(
        state,
        wrapper,
        None,
        "library_search",
        {"library_id": lib1, "query": "forest trail", "top_k": 5},
        session_policy=policy,
    )
    assert revoked_result == {
        "status": "ERROR",
        "error_code": "LIBRARY_SCOPE_DENIED",
        "hits": [],
    }


class _ScriptedTextClient:
    """Text embedder returning scripted responses per call."""

    def __init__(self, responses: list[list[list[float]]]) -> None:
        self._release = RELEASE
        self._responses = list(responses)
        self.calls: list[tuple[str, ...]] = []

    def embed_texts(self, texts, *, timeout: float = 10) -> list[list[float]]:
        self.calls.append(tuple(texts))
        return self._responses.pop(0)


def test_wrong_dimension_vector_does_not_poison_cache_and_allows_valid_retry(
    tmp_path: Path,
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    lib1, _ = _publish_synthetic_library(state, tmp_path / "lib1", "a.mp4", [1.0, 0.0])
    valid_vec = _unit_vec([0.6, 0.8])
    scripted = _ScriptedTextClient([[[1.0]], [valid_vec], [[1.0]], [valid_vec]])
    wrapper = SessionQueryVectorClient(scripted, "session-dim")
    policy = PersonalMcpSessionPolicy("session-dim", allow_all_registered=True)
    args = {"library_id": lib1, "query": "sunset cliff", "top_k": 5}

    first = personal_delivery._invoke_personal_mcp_operation(
        state, wrapper, None, "library_search", args, session_policy=policy,
    )
    assert first["status"] == "ERROR"
    assert first["error_code"] == "DISCOVERY_FAILED"
    assert len(wrapper.query_cache) == 0
    assert wrapper.query_cache.current_payload_bytes == 0

    retry = personal_delivery._invoke_personal_mcp_operation(
        state, wrapper, None, "library_search", args, session_policy=policy,
    )
    assert retry["status"] == "OK"
    assert len(retry["hits"]) == 1
    assert len(scripted.calls) == 2
    assert len(wrapper.query_cache) == 1

    cached_hit = personal_delivery._invoke_personal_mcp_operation(
        state, wrapper, None, "library_search", args, session_policy=policy,
    )
    assert cached_hit["hits"] == retry["hits"]
    assert len(scripted.calls) == 2
    assert wrapper.query_cache.hits == 1

    assert wrapper.embed_texts(["pre-poisoned"]) == [[1.0]]
    assert len(wrapper.query_cache) == 2
    recovered = personal_delivery._invoke_personal_mcp_operation(
        state,
        wrapper,
        None,
        "library_search",
        {"library_id": lib1, "query": "pre-poisoned", "top_k": 5},
        session_policy=policy,
    )
    assert recovered["status"] == "OK"
    assert len(scripted.calls) == 4
    assert len(wrapper.query_cache) == 2


def test_desktop_query_cache_lives_only_for_one_bridge_session(tmp_path, monkeypatch):
    from vip_fvs import bridge

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    lib, _ = _publish_synthetic_library(state, tmp_path / "clips", "clip.mp4", [1.0, 0.0])
    client = _CountingTextClient()
    service = personal_delivery.DeliveryService(
        state, PersonalLibraryRegistry(state / "registry"), JobStore(state / "jobs"),
        client, allowed=None,
    )
    sessions = []

    def query_twice(server):
        sessions.append(service.client)
        args = {"library_id": lib, "query": "turn", "top_k": 1}
        first = service.desktop("library_search", args)
        assert first["hits"]
        assert service.desktop("library_search", args) == first
        if len(sessions) == 2:
            raise EOFError

    monkeypatch.setattr(bridge, "run_stdio", query_twice)
    try:
        personal_delivery._run_personal_desktop_surface(state, service)
        assert len(client.calls) == 1
        with pytest.raises(EOFError):
            personal_delivery._run_personal_desktop_surface(state, service)
        assert len(client.calls) == 2
        assert service.client is client
        assert sessions[0] is not sessions[1]
        assert all(len(session.query_cache) == 0 for session in sessions)
    finally:
        _close_service(service)


@pytest.mark.parametrize(
    "generation",
    [
        {"qualification_mode": "STAGING"},
        {"qualification_mode": "REAL"},
        {"qualification_mode": ""},
        {"qualification_mode": None},
        {},
    ],
)
def test_validate_search_profile_rejects_unsupported_qualification_modes(
    generation: dict[str, object],
) -> None:
    identity = SimpleNamespace(generation=generation)
    client = _CountingTextClient()
    with pytest.raises(ValueError, match="LIBRARY_INDEX_PROFILE_MISMATCH"):
        _validate_search_profile(identity, client)


@pytest.mark.parametrize(
    "override",
    [
        {"video_space_id": "space-other"},
        {"video_policy_id": "policy-other"},
        {"runtime_identity": "runtime-other"},
        {"compatibility_sha256": "0" * 64},
    ],
)
def test_validate_search_profile_rejects_synthetic_client_compatibility_mismatch(
    override: dict[str, str],
) -> None:
    from vip_fvs.personal_library_publication import identity_compatibility_sha256

    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_space_id="space-synth",
        video_policy_id="policy-synth",
        runtime_identity="runtime-synth",
    )
    expected_compat = identity_compatibility_sha256(identity)
    matching = SimpleNamespace(
        video_space_id="space-synth",
        video_policy_id="policy-synth",
        runtime_identity="runtime-synth",
        compatibility_sha256=expected_compat,
    )
    _validate_search_profile(identity, SessionQueryVectorClient(matching, "session-ok"))

    mismatched = SimpleNamespace(**override)
    with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
        _validate_search_profile(identity, SessionQueryVectorClient(mismatched, "session-bad"))
