"""FFmpeg-dependent Gate 2 Challenger regression tests for Stage A & Stage B."""
from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import uuid

import pytest

from persistent_local_index.video_persistence import (
    build_video_identity,
    open_video_revision,
    video_revision_paths,
)
from tests.vip_fvs.tool_paths import require_media_tools
from vip_fvs.bridge import BridgeServer
from vip_fvs.collections import CollectionStore
from vip_fvs.eg2_runtime import ordered_video_window_fingerprint
from vip_fvs.media_presentation_contracts import MediaSample, MediaScope
import vip_fvs.personal_delivery as delivery_mod
from vip_fvs.personal_delivery import (
    DeliveryService,
    DeliveryWindowReferenceVerifier,
    PersonalCollectionWorkspace,
)
from vip_fvs.personal_library_indexing import (
    execute_video_index_job,
    finish_video_index_job,
    live_index_execution,
)
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_publication import (
    completed_generation_with_inventory,
    publish,
)
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_model_client import (
    PersonalModelExecutionClient,
    PersonalModelExecutionError,
)
from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_preview_adapter import PersonalPreviewService
from vip_fvs.personal_production import prepare_library, production_release

_VALID_ERROR_CODE_RE = re.compile(r"^[A-Z0-9_]{1,64}$")


class _StubVectorWorker:
    def request(self, request, *, timeout):
        count = max(len(request.get("video_payloads", ())), 1)
        vec = [1.0] + [0.0] * 767
        return {"kind": "result", "result": {"vectors": [vec] * count}}


class _DummyConn:
    def shutdown(self, _how: int) -> None:
        pass

    def close(self) -> None:
        pass


class _CancelHookController:
    def __init__(self, service: DeliveryService, cancel_error_code: str) -> None:
        self.service = service
        self.cancel_error_code = cancel_error_code
        self.embed_entered = threading.Event()
        self.cancel_triggered = threading.Event()
        self.embed_exited = threading.Event()

    def embed_videos(self, client, _videos, *, timeout):
        req_id = "req_a6_in_flight"
        with client._lock:
            client._active[req_id] = (_DummyConn(), "0" * 64)
        self.embed_entered.set()
        try:
            assert self.cancel_triggered.wait(timeout=10.0), "Timed out waiting for library_cancel"
            raise PersonalModelExecutionError(self.cancel_error_code)
        finally:
            with client._lock:
                client._active.pop(req_id, None)
            self.embed_exited.set()

    def cancel(self, client, request_id: str, *, timeout: float) -> bool:
        with client._lock:
            if request_id not in client._active:
                return False
        self.cancel_triggered.set()
        self.embed_exited.wait(timeout=5.0)
        _join_service_threads(self.service, timeout=5.0)
        return True

    def install(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(
            PersonalModelExecutionClient,
            "embed_videos",
            lambda client, videos, *, timeout: self.embed_videos(client, videos, timeout=timeout),
        )
        monkeypatch.setattr(
            PersonalModelExecutionClient,
            "cancel",
            lambda client, request_id, *, timeout: self.cancel(
                client, request_id, timeout=timeout
            ),
        )


def _sock_parent() -> str | None:
    if Path("/private/tmp").is_dir():
        return "/private/tmp"
    return None


def _configure_media_tools(monkeypatch: pytest.MonkeyPatch) -> tuple[str, str]:
    tools = require_media_tools(reason="ffmpeg/ffprobe not available")
    ffmpeg = tools["ffmpeg"]
    ffprobe = tools["ffprobe"]
    monkeypatch.setenv("VIP_FFMPEG", ffmpeg)
    monkeypatch.setenv("VIP_FFPROBE", ffprobe)
    return ffmpeg, ffprobe


def _create_color_clip(ffmpeg: str, clip_path: Path, color: str = "blue") -> Path:
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y",
            "-f", "lavfi", "-i", f"color=c={color}:s=64x64:d=2:r=2",
            "-c:v", "mpeg4", "-pix_fmt", "yuv420p",
            str(clip_path),
        ],
        check=True,
        timeout=30,
    )
    return clip_path


def _join_service_threads(service: DeliveryService, timeout: float = 5.0) -> None:
    for thread in list(service.threads):
        thread.join(timeout=timeout)


def _extract_error_code(resp: dict) -> object:
    if resp.get("error_code"):
        return resp["error_code"]
    result = resp.get("result")
    if isinstance(result, dict):
        return result.get("error_code")
    return None


def _assert_valid_error_code(resp: dict, context: str) -> str:
    assert resp["status"] == "ERROR", f"{context} should fail with ERROR, got {resp}"
    error_code = _extract_error_code(resp)
    assert isinstance(error_code, str), f"{context} returned non-contract error_code: {error_code!r}"
    assert _VALID_ERROR_CODE_RE.fullmatch(error_code), (
        f"{context} returned non-contract error_code: {error_code!r}"
    )
    return error_code


def _bridge_call(server: BridgeServer, operation: str, arguments: dict) -> dict:
    payload = json.dumps(
        {
            "protocol_version": 1,
            "request_id": f"req_{uuid.uuid4().hex[:12]}",
            "operation": operation,
            "arguments": arguments,
        }
    ).encode("utf-8")
    return json.loads(server.handle_line(payload).decode("utf-8"))


def _index_and_publish_library(
    state: Path,
    root: InventoryRoot,
    jobs: JobStore,
    prep_stage: Path,
) -> None:
    snapshot = scan_inventory(root)
    spec, units = prepare_library(root, snapshot, prep_stage)
    identity = build_video_identity(spec)
    paths = video_revision_paths(
        state / "index", identity.video_generation_id, identity.video_revision_id
    )
    job = jobs.create_job(root.library_id, unit_ids=tuple(u.fingerprint for u in units))
    release = production_release()

    with tempfile.TemporaryDirectory(dir=_sock_parent()) as sock_dir:
        sock_path = Path(sock_dir) / "o.sock"
        controller = PersonalModelController(sock_path, _StubVectorWorker(), release)
        try:
            with live_index_execution(jobs, job.job_id, sock_path, release) as live:
                with open_video_revision(paths, identity, create=True) as video_store:
                    execute_video_index_job(
                        inventory_root=root,
                        inventory=snapshot,
                        job_store=jobs,
                        job_id=job.job_id,
                        execution_owner=live,
                        video_store=video_store,
                        units=units,
                        client=live.client,
                    )
                finish_video_index_job(paths, identity, root, snapshot, jobs, job.job_id, live)
            publish(
                state / "index", root, snapshot, jobs, job.job_id, identity, expected_current=None
            )
        finally:
            controller.close()


def _build_sealed_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    ffmpeg, _ffprobe = _configure_media_tools(monkeypatch)
    state = tmp_path / "state"
    state.mkdir(parents=True, mode=0o700)
    (state / "index").mkdir(mode=0o700)
    (state / "stage").mkdir(mode=0o700)

    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    _create_color_clip(ffmpeg, lib_dir / "clip.mp4", color="blue")

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, client=None, allowed=None, desktop=True)
    library_id = service.desktop("library_create", {"path": str(lib_dir)})["library_id"]
    root = InventoryRoot.create(lib_dir, library_id)

    prep_stage = tmp_path / "prep_stage"
    prep_stage.mkdir(mode=0o700)
    _index_and_publish_library(state, root, jobs, prep_stage)

    manifest, loaded_identity, _snapshot = completed_generation_with_inventory(
        state / "index", library_id, jobs
    )
    preview_service = PersonalPreviewService(state, service=service)
    service.preview_service = preview_service
    verifier = DeliveryWindowReferenceVerifier(service)
    store = CollectionStore(state / "collections.sqlite3", window_reference_verifier=verifier)
    workspace = PersonalCollectionWorkspace(store, service, verifier)
    server = BridgeServer(
        object(),
        library_management=service,
        personal_workspace=workspace,
        personal_preview_service=preview_service,
    )
    return {
        "server": server,
        "service": service,
        "state": state,
        "lib_dir": lib_dir,
        "ffmpeg": ffmpeg,
        "registry": registry,
        "jobs": jobs,
        "library_id": library_id,
        "manifest": manifest,
        "window": loaded_identity.expected_coverage[0],
    }


def _assert_cached_unit_previews(cache, generation_id: str, unit) -> None:
    expected_fp = ordered_video_window_fingerprint(unit.window)
    assert expected_fp
    records = cache.find_derivatives(generation_id=generation_id, window_fingerprint=expected_fp)
    assert {r.profile for r in records} == {"CARD", "SELECTED"}
    for record in records:
        assert record.sample_id == unit.window.frames[0].frame_id
        assert record.sample_id != ""
        assert record.window_fingerprint == expected_fp
        assert record.window_fingerprint != ""


def _fail_on_demand(*_args, **_kwargs) -> None:
    raise AssertionError("_extract_on_demand must not be called on first view")


def _raise_embed_failure(*_args, **_kwargs) -> None:
    raise RuntimeError("SYNTHETIC_EMBED_FAILURE")


def _assert_bound_preview_manifest(cache, expected_generation: str) -> None:
    manifest_entries = json.loads(cache._manifest_path.read_text(encoding="utf-8"))
    assert manifest_entries
    generations = {e["generation_id"] for e in manifest_entries.values()}
    assert generations == {expected_generation}


def _assert_first_view_uses_cache(
    preview_service: PersonalPreviewService,
    scope: MediaScope,
    window: dict,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # First desktop view must hit indexing cache with ZERO calls to _extract_on_demand.
    monkeypatch.setattr(preview_service, "_extract_on_demand", _fail_on_demand)
    res = preview_service.personal_manifest(scope, limit=8, offset=0)
    assert {s["profile"] for s in res["samples"]} == {"CARD", "SELECTED"}
    for sample_dict in res["samples"]:
        parsed = MediaSample.from_dict(sample_dict)
        assert parsed.media_state.value == "READY"
        assert parsed.timing_basis == "SOURCE_NATIVE_PTS"
        assert parsed.requested_position is None
        assert window["start_pts"] <= parsed.pts < window["end_pts_exclusive"]


def _assert_failed_job_discards_pending_previews(
    ctx: dict,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Second job that fails during indexing must discard its staged pending:<job_id> entries.
    _create_color_clip(ctx["ffmpeg"], ctx["lib_dir"] / "clip2.mp4", color="red")
    monkeypatch.setattr(delivery_mod, "execute_video_index_job", _raise_embed_failure)
    failed_job = ctx["jobs"].begin_preparation(ctx["library_id"])
    ctx["service"].process(ctx["source"], failed_job)
    assert ctx["jobs"].get(failed_job.job_id).state == "FAILED"

    cache = ctx["cache"]
    post_fail_manifest = json.loads(cache._manifest_path.read_text(encoding="utf-8"))
    generations = {e["generation_id"] for e in post_fail_manifest.values()}
    assert f"pending:{failed_job.job_id}" not in generations
    assert generations == {ctx["expected_generation"]}
    # No orphaned .jpg files on disk outside manifest.json.
    disk_jpgs = {p.name for p in cache.root.glob("*.jpg")}
    manifest_jpgs = {e["rel_path"] for e in post_fail_manifest.values()}
    assert disk_jpgs == manifest_jpgs


@pytest.mark.parametrize(
    "label,override",
    [
        ("bool_start_pts", {"start_pts": False}),
        ("bool_score", {"score": True}),
        ("string_start_pts", {"start_pts": "0"}),
        ("float_start_pts", {"start_pts": 0.5}),
        ("string_score", {"score": "not-a-float"}),
    ],
)
def test_a2_collection_add_window_rejects_malformed_types_with_valid_error_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, label: str, override: dict
) -> None:
    """A2: collection_add_window must reject bool/str/float timing & invalid score with valid error_code."""
    env = _build_sealed_env(tmp_path, monkeypatch)
    server = env["server"]
    try:
        col = _bridge_call(server, "collection_create", {"title": f"col-{label}"})
        assert col["status"] == "OK"
        col_id = col["result"]["collection"]["collection_id"]
        window = env["window"]
        binding = window["occurrence_bindings"][0]
        hit = {
            "library_id": env["library_id"],
            "generation": env["manifest"].sha256,
            "occurrence_id": binding["occurrence_id"],
            "window_fingerprint": window["window_fingerprint"],
            "score": 0.75,
            "start_pts": window["start_pts"],
            "end_pts_exclusive": window["end_pts_exclusive"],
            "timebase_num": window["timebase_num"],
            "timebase_den": window["timebase_den"],
            **override,
        }
        resp = _bridge_call(server, "collection_add_window", {"collection_id": col_id, "hit": hit})
        _assert_valid_error_code(resp, label)
    finally:
        server.close()
        env["jobs"].close()
        env["registry"].close()


def test_a3_media_manifest_unknown_valid_library_id_returns_unquoted_error_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A3: unknown valid-format library_id in media_manifest must return valid unquoted error_code."""
    env = _build_sealed_env(tmp_path, monkeypatch)
    server = env["server"]
    try:
        window = env["window"]
        binding = window["occurrence_bindings"][0]
        unknown_lib = "lib_" + "0" * 32
        selection_id = (
            f"personal:{unknown_lib}:{env['manifest'].sha256}"
            f":{binding['occurrence_id']}:{window['window_fingerprint']}"
        )
        resp = _bridge_call(
            server,
            "media_manifest",
            {
                "scope": {"kind": "RETAINED_WINDOW", "selection_id": selection_id},
                "limit": 8,
                "offset": 0,
            },
        )
        error_code = _assert_valid_error_code(resp, "unknown library_id")
        assert error_code == "LIBRARY_NOT_FOUND"
    finally:
        server.close()
        env["jobs"].close()
        env["registry"].close()


def test_a5_prepare_library_with_preview_sink_populates_preview_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A5: prepare_library(..., preview_sink=service.make_sink(...)) must succeed and cache PreviewRecords."""
    ffmpeg, _ffprobe = _configure_media_tools(monkeypatch)
    state = tmp_path / "state"
    state.mkdir(parents=True, mode=0o700)
    (state / "index").mkdir(mode=0o700)

    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    _create_color_clip(ffmpeg, lib_dir / "clip.mp4", color="green")

    library_id = "lib_" + "b" * 32
    generation_id = "gen_a5_live"
    root = InventoryRoot.create(lib_dir, library_id)
    snapshot = scan_inventory(root)
    prep_stage = tmp_path / "prep_stage"
    prep_stage.mkdir(mode=0o700)

    preview_service = PersonalPreviewService(state)
    sink = preview_service.make_sink(library_id, generation_id=generation_id)
    _spec, units = prepare_library(root, snapshot, prep_stage, preview_sink=sink)
    assert len(units) >= 1

    cache = preview_service.cache_for(library_id)
    for unit in units:
        _assert_cached_unit_previews(cache, generation_id, unit)


@pytest.mark.parametrize("cancel_error_code", ["WORKER_REQUEST_CANCELED", "CANCELED"])
def test_a6_library_cancel_transitions_to_cancelling_before_aborting_in_flight_embed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cancel_error_code: str
) -> None:
    """A6/A6-bis: library_cancel transitions RUNNING -> CANCELLING -> CANCELLED for worker/controller cancel codes."""
    env = _build_sealed_env(tmp_path, monkeypatch)
    service: DeliveryService = env["service"]
    jobs: JobStore = env["jobs"]
    library_id: str = env["library_id"]
    prior_generation: str = env["manifest"].sha256

    # Add a second clip so a new library_index job must embed fresh windows rather than reusing current.
    _create_color_clip(env["ffmpeg"], env["lib_dir"] / "clip2.mp4", color="red")
    hooks = _CancelHookController(service, cancel_error_code)
    hooks.install(monkeypatch)

    try:
        started = service.desktop("library_index", {"library_id": library_id})
        assert started["status"] == "OK"
        job_id = started["job_id"]

        assert hooks.embed_entered.wait(timeout=15.0), "EMBED_VIDEOS never became active"
        assert jobs.get(job_id).state == "RUNNING"

        cancel_resp = service.desktop(
            "library_cancel", {"library_id": library_id, "job_id": job_id}
        )
        _join_service_threads(service, timeout=10.0)

        assert cancel_resp["status"] == "OK"
        assert cancel_resp["job_id"] == job_id
        assert cancel_resp["state"] in {"CANCELLING", "CANCELLED"}, (
            f"Expected CANCELLING/CANCELLED from library_cancel, got {cancel_resp}"
        )
        assert jobs.get(job_id).state == "CANCELLED"

        status = service.desktop("library_status", {"library_id": library_id})
        assert status["status"] == "OK"
        assert status["state"] == "CANCELLED"
        assert status["generation"] == prior_generation
        assert status["coverage"] == "COMPLETE"

        manifest, _identity, _snapshot = completed_generation_with_inventory(
            env["state"] / "index", library_id, jobs
        )
        assert manifest.sha256 == prior_generation
    finally:
        hooks.cancel_triggered.set()
        _join_service_threads(service, timeout=5.0)
        env["server"].close()
        jobs.close()
        env["registry"].close()


def _setup_delivery_preview_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    ffmpeg, _ffprobe = _configure_media_tools(monkeypatch)
    state = tmp_path / "state"
    state.mkdir(parents=True, mode=0o700)
    (state / "index").mkdir(mode=0o700)
    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    _create_color_clip(ffmpeg, lib_dir / "clip.mp4", color="blue")

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, object(), allowed=lib_dir, desktop=True)
    preview_service = PersonalPreviewService(state, service=service)
    service.preview_service = preview_service
    library_id = service.desktop("library_create", {"path": str(lib_dir)})["library_id"]
    return {
        "ffmpeg": ffmpeg,
        "state": state,
        "lib_dir": lib_dir,
        "registry": registry,
        "jobs": jobs,
        "service": service,
        "preview_service": preview_service,
        "library_id": library_id,
    }


def test_delivery_process_binds_previews_and_discards_on_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DeliveryService.process binds indexing previews to manifest.sha256 and purges on failure."""
    env = _setup_delivery_preview_env(tmp_path, monkeypatch)
    jobs = env["jobs"]
    service = env["service"]
    preview_service = env["preview_service"]
    library_id = env["library_id"]
    release = production_release()

    with tempfile.TemporaryDirectory(dir=_sock_parent()) as sock_dir:
        sock_path = Path(sock_dir) / "owner.sock"
        controller = PersonalModelController(sock_path, _StubVectorWorker(), release)
        real_live_exec = delivery_mod.live_index_execution
        monkeypatch.setattr(
            delivery_mod,
            "live_index_execution",
            lambda job_store, job_id, _socket_path, rel: real_live_exec(
                job_store, job_id, sock_path, rel
            ),
        )
        try:
            source = InventoryRoot.create(env["lib_dir"], library_id)
            service.process(source, jobs.begin_preparation(library_id))

            manifest, identity, _snap = completed_generation_with_inventory(
                env["state"] / "index", library_id, jobs
            )
            cache = preview_service.cache_for(library_id)
            _assert_bound_preview_manifest(cache, manifest.sha256)

            window = identity.expected_coverage[0]
            binding = window["occurrence_bindings"][0]
            scope = MediaScope(
                kind="RETAINED_WINDOW",
                selection_id=(
                    f"personal:{library_id}:{manifest.sha256}"
                    f":{binding['occurrence_id']}:{window['window_fingerprint']}"
                ),
            )
            _assert_first_view_uses_cache(preview_service, scope, window, monkeypatch)
            _assert_failed_job_discards_pending_previews(
                {
                    **env,
                    "source": source,
                    "cache": cache,
                    "expected_generation": manifest.sha256,
                },
                monkeypatch,
            )
        finally:
            controller.close()
            jobs.close()
            env["registry"].close()
