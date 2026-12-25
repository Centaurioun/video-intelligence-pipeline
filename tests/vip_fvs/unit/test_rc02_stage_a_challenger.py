"""Gate 2 Challenger regression tests for Stage A & Stage B (Defects A2, A3, A5, A6, A6-bis)."""
from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
from types import SimpleNamespace
import uuid

from PIL import Image
import pytest

from persistent_local_index.video_persistence import (
    build_video_identity,
    open_video_revision,
    video_revision_paths,
)
from vip_fvs.bridge import BridgeServer
from vip_fvs.collections import CollectionStore
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ordered_video_window_fingerprint,
)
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


def _build_sealed_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if ffmpeg is None or ffprobe is None:
        pytest.skip("ffmpeg/ffprobe not available")
    monkeypatch.setenv("VIP_FFMPEG", ffmpeg)
    monkeypatch.setenv("VIP_FFPROBE", ffprobe)

    state = tmp_path / "state"
    state.mkdir(parents=True, mode=0o700)
    (state / "index").mkdir(mode=0o700)
    (state / "stage").mkdir(mode=0o700)

    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    clip = lib_dir / "clip.mp4"
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y",
            "-f", "lavfi", "-i", "color=c=blue:s=64x64:d=2:r=2",
            "-c:v", "mpeg4", "-pix_fmt", "yuv420p",
            str(clip),
        ],
        check=True,
        timeout=30,
    )

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, client=None, allowed=None, desktop=True)
    created = service.desktop("library_create", {"path": str(lib_dir)})
    library_id = created["library_id"]
    root = InventoryRoot.create(lib_dir, library_id)
    snapshot = scan_inventory(root)

    prep_stage = tmp_path / "prep_stage"
    prep_stage.mkdir(mode=0o700)
    spec, units = prepare_library(root, snapshot, prep_stage)
    identity = build_video_identity(spec)
    paths = video_revision_paths(state / "index", identity.video_generation_id, identity.video_revision_id)
    job = jobs.create_job(library_id, unit_ids=tuple(u.fingerprint for u in units))
    release = production_release()

    class _StubWorker:
        def request(self, _request, *, timeout):
            return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767]}}

    with tempfile.TemporaryDirectory(dir="/private/tmp") as sock_dir:
        sock_path = Path(sock_dir) / "o.sock"
        controller = PersonalModelController(sock_path, _StubWorker(), release)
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
            publish(state / "index", root, snapshot, jobs, job.job_id, identity, expected_current=None)
        finally:
            controller.close()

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
        assert resp["status"] == "ERROR", f"{label} should fail with ERROR, got {resp}"
        error_code = resp.get("error_code") or (resp.get("result") or {}).get("error_code")
        assert isinstance(error_code, str) and _VALID_ERROR_CODE_RE.fullmatch(error_code), (
            f"{label} returned non-contract error_code: {error_code!r}"
        )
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
        assert resp["status"] == "ERROR"
        error_code = resp.get("error_code") or (resp.get("result") or {}).get("error_code")
        assert isinstance(error_code, str) and _VALID_ERROR_CODE_RE.fullmatch(error_code), (
            f"Invalid error_code for unknown library_id: {error_code!r}"
        )
        assert error_code == "LIBRARY_NOT_FOUND"
    finally:
        server.close()
        env["jobs"].close()
        env["registry"].close()


def test_a5_preview_make_sink_accepts_ordered_video_window_and_frame(tmp_path: Path) -> None:
    """A5: PersonalPreviewService.make_sink must read OrderedVideoFrame.frame_id and compute window_fingerprint."""
    state = tmp_path / "state"
    state.mkdir(parents=True, mode=0o700)
    (state / "index").mkdir(mode=0o700)

    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(20, 80, 160)).save(buf, format="PNG")
    raw_png = buf.getvalue()
    frame_sha = hashlib.sha256(raw_png).hexdigest()
    source_sha = hashlib.sha256(b"synthetic-source-a5").hexdigest()

    frame = OrderedVideoFrame(
        frame_id="frame_0000",
        pts=0,
        decoded_input_sha256=frame_sha,
        payload=raw_png,
    )
    window = OrderedVideoWindow(
        source_sha256=source_sha,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=1000,
        timebase_num=1,
        timebase_den=1000,
        construction_id="personal-window-v1",
        sampling_policy_id="personal-sampling-v1",
        sampling_policy_version=1,
        frames=(frame,),
    )
    expected_fp = ordered_video_window_fingerprint(window)
    assert expected_fp

    entry = SimpleNamespace(source_revision_id="rev_a5_0001", sha256=source_sha)
    library_id = "lib_" + "a" * 32
    generation_id = "gen_a5_direct"
    preview_service = PersonalPreviewService(state)
    sink = preview_service.make_sink(library_id, generation_id=generation_id)

    sink(entry=entry, window=window, frame=frame, raw_bytes=raw_png)

    cache = preview_service.cache_for(library_id)
    records = cache.find_derivatives(generation_id=generation_id, window_fingerprint=expected_fp)
    assert {r.profile for r in records} == {"CARD", "SELECTED"}
    for record in records:
        assert record.sample_id == frame.frame_id
        assert record.sample_id != ""
        assert record.window_fingerprint == expected_fp
        assert record.window_fingerprint != ""


def test_a5_prepare_library_with_preview_sink_populates_preview_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A5: prepare_library(..., preview_sink=service.make_sink(...)) must succeed and cache PreviewRecords."""
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if ffmpeg is None or ffprobe is None:
        pytest.skip("ffmpeg/ffprobe not available")
    monkeypatch.setenv("VIP_FFMPEG", ffmpeg)
    monkeypatch.setenv("VIP_FFPROBE", ffprobe)

    state = tmp_path / "state"
    state.mkdir(parents=True, mode=0o700)
    (state / "index").mkdir(mode=0o700)

    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    clip = lib_dir / "clip.mp4"
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y",
            "-f", "lavfi", "-i", "color=c=green:s=64x64:d=2:r=2",
            "-c:v", "mpeg4", "-pix_fmt", "yuv420p",
            str(clip),
        ],
        check=True,
        timeout=30,
    )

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
        expected_fp = ordered_video_window_fingerprint(unit.window)
        assert expected_fp
        records = cache.find_derivatives(generation_id=generation_id, window_fingerprint=expected_fp)
        assert {r.profile for r in records} == {"CARD", "SELECTED"}
        for record in records:
            assert record.sample_id == unit.window.frames[0].frame_id
            assert record.sample_id != ""
            assert record.window_fingerprint == expected_fp
            assert record.window_fingerprint != ""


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
    clip2 = env["lib_dir"] / "clip2.mp4"
    subprocess.run(
        [
            env["ffmpeg"], "-v", "error", "-y",
            "-f", "lavfi", "-i", "color=c=red:s=64x64:d=2:r=2",
            "-c:v", "mpeg4", "-pix_fmt", "yuv420p",
            str(clip2),
        ],
        check=True,
        timeout=30,
    )

    embed_entered = threading.Event()
    cancel_triggered = threading.Event()
    embed_exited = threading.Event()

    class _DummyConn:
        def shutdown(self, _how: int) -> None:
            pass

        def close(self) -> None:
            pass

    def _blocking_embed_videos(self, videos, *, timeout):
        req_id = "req_a6_in_flight"
        with self._lock:
            self._active[req_id] = (_DummyConn(), "0" * 64)
        embed_entered.set()
        try:
            assert cancel_triggered.wait(timeout=10.0), "Timed out waiting for library_cancel"
            raise PersonalModelExecutionError(cancel_error_code)
        finally:
            with self._lock:
                self._active.pop(req_id, None)
            embed_exited.set()

    def _synchronized_cancel(self, request_id: str, *, timeout: float) -> bool:
        with self._lock:
            if request_id not in self._active:
                return False
        cancel_triggered.set()
        embed_exited.wait(timeout=5.0)
        for thread in list(service.threads):
            thread.join(timeout=5.0)
        return True

    monkeypatch.setattr(PersonalModelExecutionClient, "embed_videos", _blocking_embed_videos)
    monkeypatch.setattr(PersonalModelExecutionClient, "cancel", _synchronized_cancel)

    try:
        started = service.desktop("library_index", {"library_id": library_id})
        assert started["status"] == "OK"
        job_id = started["job_id"]

        assert embed_entered.wait(timeout=15.0), "EMBED_VIDEOS never became active"
        assert jobs.get(job_id).state == "RUNNING"

        cancel_resp = service.desktop(
            "library_cancel", {"library_id": library_id, "job_id": job_id}
        )
        for thread in list(service.threads):
            thread.join(timeout=10.0)

        assert cancel_resp["status"] == "OK"
        assert cancel_resp["job_id"] == job_id
        assert cancel_resp["state"] in {"CANCELLING", "CANCELLED"}, (
            f"Expected CANCELLING/CANCELLED from library_cancel, got {cancel_resp}"
        )

        final_job = jobs.get(job_id)
        assert final_job.state == "CANCELLED", (
            f"Expected clean CANCELLED state after aborting in-flight embed, got {final_job.state}"
        )

        status = service.desktop("library_status", {"library_id": library_id})
        assert status["status"] == "OK"
        assert status["state"] == "CANCELLED"
        assert status["generation"] == prior_generation
        assert status["coverage"] == "COMPLETE"

        manifest, _identity, _snapshot = completed_generation_with_inventory(
            env["state"] / "index", library_id, jobs
        )
        assert manifest.sha256 == prior_generation
        # Cancelled job must leave zero orphaned staging entries in PersonalPreviewCache.
        cache = env["service"].preview_service.cache_for(library_id)
        if cache._manifest_path.exists():
            entries = json.loads(cache._manifest_path.read_text(encoding="utf-8"))
            assert all(not e.get("generation_id", "").startswith("pending:") for e in entries.values())
    finally:
        cancel_triggered.set()
        for thread in list(service.threads):
            thread.join(timeout=5.0)
        env["server"].close()
        jobs.close()
        env["registry"].close()


def test_a5_published_library_first_view_hits_preview_cache_without_on_demand_extract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Published library via DeliveryService.process binds indexing previews to manifest.sha256
    so first desktop personal_manifest hits cache with zero _extract_on_demand calls."""
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if ffmpeg is None or ffprobe is None:
        pytest.skip("ffmpeg/ffprobe not available")
    monkeypatch.setenv("VIP_FFMPEG", ffmpeg)
    monkeypatch.setenv("VIP_FFPROBE", ffprobe)

    state = tmp_path / "state"
    state.mkdir(parents=True, mode=0o700)
    (state / "index").mkdir(mode=0o700)
    (state / "stage").mkdir(mode=0o700)

    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    clip = lib_dir / "clip.mp4"
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y",
            "-f", "lavfi", "-i", "color=c=blue:s=64x64:d=2:r=2",
            "-c:v", "mpeg4", "-pix_fmt", "yuv420p",
            str(clip),
        ],
        check=True,
        timeout=30,
    )

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, client=None, allowed=None, desktop=True)
    preview_service = PersonalPreviewService(state, service=service)
    service.preview_service = preview_service
    created = service.desktop("library_create", {"path": str(lib_dir)})
    library_id = created["library_id"]
    source = InventoryRoot.create(lib_dir, library_id)
    job = jobs.begin_preparation(library_id)

    class _StubWorker:
        def request(self, _request, *, timeout):
            return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767]}}

    sock_dir_base = "/private/tmp" if Path("/private/tmp").is_dir() else "/tmp"
    with tempfile.TemporaryDirectory(dir=sock_dir_base) as sock_dir:
        sock_path = Path(sock_dir) / "o.sock"
        controller = PersonalModelController(sock_path, _StubWorker(), production_release())
        (state / "owner.sock").symlink_to(sock_path)
        try:
            service.process(source, job)
        finally:
            controller.close()

    try:
        manifest, identity, _snapshot = completed_generation_with_inventory(
            state / "index", library_id, jobs
        )
        window = identity.expected_coverage[0]
        binding = window["occurrence_bindings"][0]

        def _forbid_extract(*args, **kwargs):
            raise AssertionError("_extract_on_demand called despite indexing preview cache")

        monkeypatch.setattr(preview_service, "_extract_on_demand", _forbid_extract)
        from vip_fvs.media_presentation_contracts import MediaScope

        scope = MediaScope(
            kind="RETAINED_WINDOW",
            selection_id=(
                f"personal:{library_id}:{manifest.sha256}"
                f":{binding['occurrence_id']}:{window['window_fingerprint']}"
            ),
        )
        res = preview_service.personal_manifest(scope, limit=8, offset=0)
        assert res["status"] == "OK"
        assert {s["profile"] for s in res["samples"]} == {"CARD", "SELECTED"}
        assert all(s["media_state"] == "READY" for s in res["samples"])
        assert all(s["timing_basis"] == "SOURCE_NATIVE_PTS" for s in res["samples"])
        assert all(
            window["start_pts"] <= s["pts"] < window["end_pts_exclusive"]
            for s in res["samples"]
        )
    finally:
        jobs.close()
        registry.close()

