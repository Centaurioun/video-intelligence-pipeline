import os
from concurrent.futures import ThreadPoolExecutor
import multiprocessing
from pathlib import Path
import stat
import tempfile
import threading
import time

import pytest

from vip_fvs.personal_model_client import (
    PersonalModelExecutionClient,
    PersonalModelExecutionError,
    PersonalModelReleaseMismatch,
)
from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_model_guardian import WorkerGuardian
from vip_fvs.personal_model_ipc import ReleaseIdentity


RELEASE = ReleaseIdentity("vip07-real-eg2-video-direct-modality-v2", "r1", "a" * 64)


def _fake_vectors(texts):
    values = []
    for text in texts:
        if text == "slow":
            time.sleep(0.3)
        values.append([1.0, 0.0])
    return values


def _fake_embed_worker(connection, pid_path: str):
    Path(pid_path).write_text(str(os.getpid()))
    connection.send({"kind": "ready"})
    while True:
        message = connection.recv()
        if message.get("kind") == "close":
            return
        values = _fake_vectors(message.get("texts", []))
        connection.send({"kind": "result", "result": {"vectors": values}})


def _fake_video_embed_worker(connection, pid_path: str):
    Path(pid_path).write_text(str(os.getpid()))
    connection.send({"kind": "ready"})
    while True:
        message = connection.recv()
        if message.get("kind") == "close":
            return
        videos = message.get("video_payloads", [])
        connection.send({"kind": "result", "result": {"vectors": [[0.6, 0.8] for _ in videos]}})


def _slow_video_embed_worker(connection, pid_path: str, active_path: str):
    Path(pid_path).write_text(str(os.getpid()))
    connection.send({"kind": "ready"})
    while True:
        message = connection.recv()
        if message.get("kind") == "close":
            return
        if message.get("operation") == "EMBED_VIDEOS":
            Path(active_path).touch()
            time.sleep(0.25)
            videos = message.get("video_payloads", [])
            connection.send({"kind": "result", "result": {"vectors": [[0.6, 0.8] for _ in videos]}})
        else:
            connection.send({"kind": "result", "result": {"vectors": [[0.6, 0.8]]}})


@pytest.fixture
def short_socket_dir(tmp_path: Path):
    if len(str(tmp_path / "video-owner.sock").encode("utf-8")) <= 95:
        yield tmp_path
        return
    base = Path("/private/tmp") if Path("/private/tmp").is_dir() else Path(tempfile.gettempdir())
    with tempfile.TemporaryDirectory(dir=str(base), prefix="vip-sock-") as td:
        sock_dir = Path(td)
        os.chmod(sock_dir, 0o700)
        info = sock_dir.lstat()
        assert stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode)
        assert info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700
        yield sock_dir


def _owner(tmp_path, sock_dir, release=RELEASE):
    guardian = WorkerGuardian(tmp_path / "model.lock", _fake_embed_worker, (str(tmp_path / "worker.pid"),))
    try:
        controller = PersonalModelController(sock_dir / "owner.sock", guardian, release)
    except BaseException:
        guardian.close()
        raise
    return guardian, controller


def test_two_client_instances_share_one_owner_and_closing_one_does_not_stop_other(tmp_path, short_socket_dir):
    guardian, controller = _owner(tmp_path, short_socket_dir)
    desktop_client = PersonalModelExecutionClient(short_socket_dir / "owner.sock", RELEASE, client_id="desktop")
    mcp_client = PersonalModelExecutionClient(short_socket_dir / "owner.sock", RELEASE, client_id="mcp")
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            desktop = pool.submit(desktop_client.embed_texts, ("desktop-query",), timeout=2)
            mcp = pool.submit(mcp_client.embed_texts, ("mcp-query",), timeout=2)
            assert desktop.result(timeout=3) == [[1.0, 0.0]]
            assert mcp.result(timeout=3) == [[1.0, 0.0]]
        worker_pid = int((tmp_path / "worker.pid").read_text())
        desktop_client.close()
        assert mcp_client.embed_texts(("still-open",), timeout=2) == [[1.0, 0.0]]
        assert int((tmp_path / "worker.pid").read_text()) == worker_pid
        assert guardian.lifecycle == "READY"
    finally:
        desktop_client.close()
        mcp_client.close()
        controller.close()
        guardian.close()


def test_simultaneous_client_startup_and_requests_share_one_resident_owner(tmp_path, short_socket_dir):
    guardian, controller = _owner(tmp_path, short_socket_dir)
    barrier = threading.Barrier(3)

    def open_and_query(client_id):
        barrier.wait(timeout=2)
        client = PersonalModelExecutionClient(short_socket_dir / "owner.sock", RELEASE, client_id=client_id)
        try:
            return client.embed_texts((f"{client_id}-query",), timeout=2)
        finally:
            client.close()

    try:
        worker_pid = int((tmp_path / "worker.pid").read_text())
        with ThreadPoolExecutor(max_workers=2) as pool:
            desktop = pool.submit(open_and_query, "desktop")
            mcp = pool.submit(open_and_query, "mcp")
            barrier.wait(timeout=2)
            assert desktop.result(timeout=3) == [[1.0, 0.0]]
            assert mcp.result(timeout=3) == [[1.0, 0.0]]
        assert int((tmp_path / "worker.pid").read_text()) == worker_pid
        assert guardian.lifecycle == "READY"
    finally:
        controller.close()
        guardian.close()


def test_generated_video_batches_use_the_shared_client_and_validate_vectors(tmp_path, short_socket_dir):
    from vip_fvs.personal_model_ipc import Operation

    sock_path = short_socket_dir / "video-owner.sock"
    guardian = WorkerGuardian(tmp_path / "video-owner.lock", _fake_video_embed_worker,
                              (str(tmp_path / "video-worker.pid"),))
    controller = None
    client = None
    try:
        controller = PersonalModelController(sock_path, guardian, RELEASE)
        client = PersonalModelExecutionClient(sock_path, RELEASE, client_id="library-index")
        assert any(item.value == "EMBED_VIDEOS" for item in Operation), "shared owner video operation is missing"
        assert client.embed_videos(((b"generated-frame-1", b"generated-frame-2"),), timeout=2) == [[0.6, 0.8]]
        assert int((tmp_path / "video-worker.pid").read_text()) > 0
        with pytest.raises(ValueError, match="BATCH"):
            client.embed_videos(((b"generated-frame",),) * 5, timeout=2)
        assert guardian.lifecycle == "READY"
    finally:
        if client is not None:
            client.close()
        if controller is not None:
            controller.close()
        guardian.close()


def test_request_capability_cancels_active_video_batch_without_stopping_shared_owner(tmp_path, short_socket_dir):
    from vip_fvs.personal_model_ipc import Operation

    active_path = tmp_path / "video-active"
    sock_path = short_socket_dir / "video-owner.sock"
    guardian = WorkerGuardian(tmp_path / "video-owner.lock", _slow_video_embed_worker,
                              (str(tmp_path / "video-worker.pid"), str(active_path)))
    controller = None
    client = None
    try:
        controller = PersonalModelController(sock_path, guardian, RELEASE)
        client = PersonalModelExecutionClient(sock_path, RELEASE, client_id="library-index")
        worker_pid = int((tmp_path / "video-worker.pid").read_text())
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(client.embed_videos, ((b"generated-frame",),), timeout=3)
            deadline = time.monotonic() + 2
            while not active_path.exists() and time.monotonic() < deadline:
                time.sleep(0.005)
            assert active_path.exists()
            request_id = client.active_request_id
            assert request_id is not None
            assert client.cancel(request_id, timeout=1)
            with pytest.raises(PersonalModelExecutionError, match="CANCELED"):
                future.result(timeout=2)
        assert client.embed_texts(("interactive-search",), timeout=2) == [[0.6, 0.8]]
        assert guardian.lifecycle == "READY"
        assert int((tmp_path / "video-worker.pid").read_text()) == worker_pid
        assert Operation.EMBED_VIDEOS.value == "EMBED_VIDEOS"
    finally:
        if client is not None:
            client.close()
        if controller is not None:
            controller.close()
        guardian.close()


def test_client_release_mismatch_fails_closed(tmp_path, short_socket_dir):
    wrong = ReleaseIdentity("vip07-real-eg2-video-direct-modality-v2", "old", "b" * 64)
    guardian, controller = _owner(tmp_path, short_socket_dir)
    client = PersonalModelExecutionClient(short_socket_dir / "owner.sock", wrong, client_id="stale")
    try:
        with pytest.raises(PersonalModelReleaseMismatch):
            client.embed_texts(("must-not-run",), timeout=1)
        assert guardian.lifecycle == "READY"
    finally:
        client.close()
        controller.close()
        guardian.close()


def test_cancel_targets_exact_request_and_disconnect_does_not_replay(tmp_path, short_socket_dir):
    guardian, controller = _owner(tmp_path, short_socket_dir)
    client = PersonalModelExecutionClient(short_socket_dir / "owner.sock", RELEASE, client_id="desktop")
    started = threading.Event()
    outcome = []

    def slow_request():
        started.set()
        try:
            outcome.append(client.embed_texts(("slow",), timeout=2))
        except Exception as exc:  # The cancellation produces a typed transport result.
            outcome.append(exc)

    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(slow_request)
            assert started.wait(1)
            time.sleep(0.05)
            # The low-level request handle is exposed so a caller can cancel a
            # specific in-flight request without shutting down the shared owner.
            target = client.active_request_id
            assert target is not None
            assert client.cancel(target, timeout=1)
            future.result(timeout=3)
        assert isinstance(outcome[0], PersonalModelExecutionError)
        assert client.embed_texts(("after-cancel",), timeout=2) == [[1.0, 0.0]]
        assert guardian.lifecycle == "READY"
    finally:
        client.close()
        controller.close()
        guardian.close()


def test_search_runtime_loader_binds_existing_profile_to_owner_without_local_fallback(tmp_path, monkeypatch):
    import numpy as np
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    from vip_fvs.local_semantic import DirectModalityEG2Identity
    from vip_fvs.personal_local_library_session import PersonalLocalLibrarySearchConstructionGate
    from vip_fvs.personal_model_client import controller_backed_library_runtime_loader

    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2", representation_version=2,
        model_revision="synthetic-revision", model_inventory_sha256="a" * 64,
        weights_sha256="b" * 64, processor_identity="SyntheticProcessor", processor_digest="c" * 64,
        tokenizer_inventory_sha256="d" * 64, effective_modality_config_sha256="e" * 64,
        runtime_lock_sha256="f" * 64, runtime_identity="synthetic-runtime", package_set_sha256="1" * 64,
        lexical_interpreter_sha256="2" * 64, encoder_contract_id="synthetic-encoder",
        encoder_implementation_sha256="3" * 64, prompt_name="Retrieval-query", prompt_task="search result",
        prompt_text="task: search result | query: ", route_contract_id="route-v2",
        preprocessing_policy_id="preprocess-v2", capability_kind="POINT",
    )
    profiles = _build_direct_modality_eg2_profiles(identity)
    release = ReleaseIdentity(profiles[1].profile_id, identity.model_revision, profiles[1].profile_fingerprint)
    client = PersonalModelExecutionClient(tmp_path / "unused.sock", release, client_id="fixture")
    monkeypatch.setattr(client, "embed_texts", lambda texts, *, timeout: [[1.0] + [0.0] * 767])
    monkeypatch.setattr(PersonalLocalLibrarySearchConstructionGate, "claim_constructor", lambda self: None)
    monkeypatch.setattr(PersonalLocalLibrarySearchConstructionGate, "record_constructor_completion", lambda self: None)
    gate = object.__new__(PersonalLocalLibrarySearchConstructionGate)
    object.__setattr__(gate, "runtime_identity", identity.runtime_identity)
    object.__setattr__(gate, "monotonic_deadline", time.monotonic() + 5)
    runtime_loader = controller_backed_library_runtime_loader(client)

    _, runtime = runtime_loader(
        direct_modality_identity=identity,
        personal_local_library_search_gate=gate,
        expected_profile_fingerprints=tuple(profile.profile_fingerprint for profile in profiles),
        artifact_inventory_sha256=identity.model_inventory_sha256,
        representation_version="direct-modality-v2",
    )
    result = runtime.embed_texts(("generated query",))
    assert runtime.profile == profiles[1]
    assert result.shape == (1, 768)
    assert np.linalg.norm(result[0]) == pytest.approx(1.0)

    stale = PersonalModelExecutionClient(
        tmp_path / "unused.sock",
        ReleaseIdentity(profiles[1].profile_id, "stale-revision", profiles[1].profile_fingerprint),
        client_id="stale",
    )
    with pytest.raises(PersonalModelReleaseMismatch, match="RELEASE_MISMATCH"):
        controller_backed_library_runtime_loader(stale)(
            direct_modality_identity=identity,
            personal_local_library_search_gate=gate,
            expected_profile_fingerprints=tuple(profile.profile_fingerprint for profile in profiles),
            artifact_inventory_sha256=identity.model_inventory_sha256,
            representation_version="direct-modality-v2",
        )


def test_oversized_turkish_utf8_query_maps_to_typed_error(tmp_path, short_socket_dir):
    guardian, controller = _owner(tmp_path, short_socket_dir)
    client = PersonalModelExecutionClient(short_socket_dir / "owner.sock", RELEASE, client_id="desktop")
    try:
        turkish_1200b = "ğ" * 600
        assert len(turkish_1200b) == 600
        assert len(turkish_1200b.encode("utf-8")) == 1200
        with pytest.raises(PersonalModelExecutionError, match="PERSONAL_MODEL_TEXT_TOO_LONG") as exc_info:
            client.embed_texts((turkish_1200b,), timeout=2)
        assert exc_info.value.code == "PERSONAL_MODEL_TEXT_TOO_LONG"
        assert client.embed_texts(("a" * 1024,), timeout=2) == [[1.0, 0.0]]
        with pytest.raises(PersonalModelExecutionError, match="PERSONAL_MODEL_TEXT_TOO_LONG"):
            client.embed_texts(("a" * 1025,), timeout=2)
        assert guardian.lifecycle == "READY"
    finally:
        client.close()
        controller.close()
        guardian.close()
