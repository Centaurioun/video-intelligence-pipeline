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
    finally:
        cancel_triggered.set()
        for thread in list(service.threads):
            thread.join(timeout=5.0)
        env["server"].close()
        jobs.close()
        env["registry"].close()


def _build_mocked_personal_collection_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    """Create a synthetic sealed personal library + BridgeServer without requiring ffmpeg."""
    import numpy as np
    from vip_fvs import personal_library_publication as pub
    from vip_fvs import personal_production as prod

    state = tmp_path / "state"
    state.mkdir(parents=True, mode=0o700)
    (state / "index").mkdir(mode=0o700)
    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)

    class _UnitTextClient:
        def embed_texts(self, texts, timeout=10):
            return [[1.0, 0.0]]

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, client=_UnitTextClient(), allowed=None, desktop=True)
    library_id = service.desktop("library_create", {"path": str(lib_dir)})["library_id"]

    source_sha = "3" * 64
    manifest = SimpleNamespace(
        sha256="a" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
        included_occurrence_ids=("occ_001",),
    )
    window = {
        "window_fingerprint": "b" * 64,
        "expected_ordinal": 0,
        "stream_index": 0,
        "start_pts": 0,
        "end_pts_exclusive": 9000,
        "timebase_num": 1,
        "timebase_den": 9000,
        "occurrence_bindings": (
            {"occurrence_id": "occ_001", "source_revision_id": "srev_001"},
        ),
    }
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="c" * 64,
        video_revision_id="rev_001",
        video_space_id="space_v1",
        video_policy_id="policy_v1",
        runtime_identity="runtime_v1",
        declared_inventory=(
            {
                "occurrence_id": "occ_001",
                "source_revision_id": "srev_001",
                "relative_path": "clip.mp4",
                "source_sha256": source_sha,
            },
        ),
        expected_coverage=(window,),
    )
    snapshot = SimpleNamespace(
        entries=(
            SimpleNamespace(
                occurrence_id="occ_001",
                source_revision_id="srev_001",
                relative_path="clip.mp4",
                sha256=source_sha,
            ),
        ),
    )
    matrix = np.array([[1.0, 0.0]], dtype="<f4")
    matrix.setflags(write=False)

    monkeypatch.setattr(pub, "completed_generation", lambda _idx, _lid, _jobs: (manifest, identity))
    monkeypatch.setattr(
        pub,
        "completed_generation_with_inventory",
        lambda _idx, _lid, _jobs: (manifest, identity, snapshot),
    )
    monkeypatch.setattr(pub, "_matrix", lambda _idx, _manifest, _identity: matrix)
    monkeypatch.setattr(prod, "validate_identity", lambda _identity: None)

    verifier = DeliveryWindowReferenceVerifier(service)
    store = CollectionStore(state / "collections.sqlite3", window_reference_verifier=verifier)
    workspace = PersonalCollectionWorkspace(store, service, verifier)
    server = BridgeServer(
        object(),
        library_management=service,
        personal_workspace=workspace,
    )
    return {
        "server": server,
        "service": service,
        "workspace": workspace,
        "store": store,
        "registry": registry,
        "jobs": jobs,
        "state": state,
        "lib_dir": lib_dir,
        "library_id": library_id,
        "manifest": manifest,
        "identity": identity,
        "window": window,
    }


def test_rc03_staged_search_binds_canonical_hitkey_without_query_in_payload(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """library_search followed by collection_add_window without 'query' preserves canonical HitKey parity."""
    from vip_fvs.personal_library_publication import compatibility_digest

    env = _build_mocked_personal_collection_env(tmp_path, monkeypatch)
    server = env["server"]
    try:
        col_id = _bridge_call(server, "collection_create", {"title": "Staged Parity"})["result"]["collection"][
            "collection_id"
        ]
        search_resp = _bridge_call(
            server,
            "library_search",
            {"library_id": env["library_id"], "query": "blue ocean wave", "top_k": 5},
        )
        assert search_resp["status"] == "OK", search_resp
        search_res = search_resp["result"]
        assert len(search_res["hits"]) == 1
        hit_item = search_res["hits"][0]

        swift_hit = {
            "library_id": env["library_id"],
            "generation": search_res["generation"],
            "occurrence_id": hit_item["occurrence_id"],
            "window_fingerprint": hit_item["window_fingerprint"],
            "score": hit_item["score"],
            "start_pts": hit_item["start_pts"],
            "end_pts_exclusive": hit_item["end_pts_exclusive"],
            "timebase_num": hit_item["timebase_num"],
            "timebase_den": hit_item["timebase_den"],
        }
        added = _bridge_call(server, "collection_add_window", {"collection_id": col_id, "hit": swift_hit})
        assert added["status"] == "OK", added
        ref = added["result"]["reference"]
        hk = ref["hit_key"]
        expected_query_sha = hashlib.sha256(b"blue ocean wave").hexdigest()
        expected_compat = compatibility_digest(env["identity"])

        assert ref["original_query"] == "blue ocean wave"
        assert ref["evidence_class"] == "VISUALLY_OBSERVED"
        assert hk["query_sha256"] == expected_query_sha == search_res["query_sha256"]
        assert hk["query_id"] == f"q-{expected_query_sha[:16]}" == search_res["query_id"]
        assert hk["snapshot_sha256"] == env["manifest"].sha256 == search_res["snapshot_sha256"]
        assert hk["generation_id"] == env["identity"].video_generation_id == search_res["generation_id"]
        assert hk["compatibility_sha256"] == expected_compat == search_res["compatibility_sha256"]
        assert hk["compatibility_sha256"] != hk["generation_id"]
        assert hk["generation_id"] != hk["snapshot_sha256"]
    finally:
        server.close()
        env["jobs"].close()
        env["registry"].close()


@pytest.mark.parametrize("query_override", [{}, {"query": ""}, {"query": "   "}])
def test_rc03_collection_add_window_fails_closed_when_unstaged_and_query_missing_or_blank(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, query_override: dict
) -> None:
    """Unstaged collection_add_window without a non-empty query must fail closed without fabricating a query."""
    env = _build_mocked_personal_collection_env(tmp_path, monkeypatch)
    server = env["server"]
    try:
        col_id = _bridge_call(server, "collection_create", {"title": "Unstaged"})["result"]["collection"][
            "collection_id"
        ]
        window = env["window"]
        binding = window["occurrence_bindings"][0]
        hit = {
            "library_id": env["library_id"],
            "generation": env["manifest"].sha256,
            "occurrence_id": binding["occurrence_id"],
            "window_fingerprint": window["window_fingerprint"],
            "score": 0.88,
            "start_pts": window["start_pts"],
            "end_pts_exclusive": window["end_pts_exclusive"],
            "timebase_num": window["timebase_num"],
            "timebase_den": window["timebase_den"],
            **query_override,
        }
        resp = _bridge_call(server, "collection_add_window", {"collection_id": col_id, "hit": hit})
        assert resp["status"] == "ERROR", resp
        error_code = resp.get("error_code") or (resp.get("result") or {}).get("error_code")
        assert error_code == "COLLECTION_WINDOW_REFERENCE_UNVERIFIED", resp
    finally:
        server.close()
        env["jobs"].close()
        env["registry"].close()


def test_rc03_staged_search_updates_to_latest_query_and_clears_on_republish_or_offline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Staged provenance tracks the latest query for a window and clears on republish or library offline."""
    env = _build_mocked_personal_collection_env(tmp_path, monkeypatch)
    server = env["server"]
    service: DeliveryService = env["service"]
    try:
        col_id = _bridge_call(server, "collection_create", {"title": "Lifecycle"})["result"]["collection"][
            "collection_id"
        ]
        _bridge_call(server, "library_search", {"library_id": env["library_id"], "query": "first query", "top_k": 5})
        search2 = _bridge_call(
            server, "library_search", {"library_id": env["library_id"], "query": "second query", "top_k": 5}
        )["result"]
        hit_item = search2["hits"][0]
        swift_hit = {
            "library_id": env["library_id"],
            "generation": search2["generation"],
            "occurrence_id": hit_item["occurrence_id"],
            "window_fingerprint": hit_item["window_fingerprint"],
            "score": hit_item["score"],
            "start_pts": hit_item["start_pts"],
            "end_pts_exclusive": hit_item["end_pts_exclusive"],
            "timebase_num": hit_item["timebase_num"],
            "timebase_den": hit_item["timebase_den"],
        }
        added = _bridge_call(server, "collection_add_window", {"collection_id": col_id, "hit": swift_hit})
        assert added["status"] == "OK", added
        assert added["result"]["reference"]["original_query"] == "second query"

        # Republish invalidation clears staged entries for the library
        service.clear_staged_search_hits(env["library_id"])
        assert (
            service.get_staged_search_provenance(
                env["library_id"],
                search2["generation"],
                hit_item["occurrence_id"],
                hit_item["window_fingerprint"],
            )
            is None
        )

        # Re-stage then take library offline -> restore() fails and clears staged entries
        _bridge_call(server, "library_search", {"library_id": env["library_id"], "query": "third query", "top_k": 5})
        assert (
            service.get_staged_search_provenance(
                env["library_id"],
                search2["generation"],
                hit_item["occurrence_id"],
                hit_item["window_fingerprint"],
            )
            is not None
        )
        (env["state"] / env["library_id"]).unlink()
        item = env["registry"].get(env["library_id"])
        assert service.restore(item) is False
        assert (
            service.get_staged_search_provenance(
                env["library_id"],
                search2["generation"],
                hit_item["occurrence_id"],
                hit_item["window_fingerprint"],
            )
            is None
        )
    finally:
        server.close()
        env["jobs"].close()
        env["registry"].close()


def test_rc03_resolve_personal_library_id_canonical_legacy_and_cross_generation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """_resolve_personal_library_id supports legacy personal:, canonical HitKey, and unambiguous cross-gen fallback."""
    from vip_fvs import personal_library_publication as pub
    from vip_fvs.media_presentation_contracts import HitKey
    from vip_fvs.personal_delivery import _resolve_personal_library_id

    def _make_hit_key(*, query_id: str, snapshot_sha: str, generation_id: str) -> HitKey:
        q = "ballet"
        q_sha = hashlib.sha256(q.encode("utf-8")).hexdigest()
        return HitKey(
            query_id=query_id,
            query_sha256=q_sha,
            snapshot_sha256=snapshot_sha,
            compatibility_sha256="d" * 64,
            generation_id=generation_id,
            revision_id="rev_1",
            row_id=0,
            expected_ordinal=0,
            window_fingerprint="e" * 64,
            occurrence_id="occ_1",
            source_revision_id="srev_1",
            source_sha256="f" * 64,
            stream_index=0,
            start_pts=0,
            end_pts_exclusive=100,
            timebase_num=1,
            timebase_den=30,
        )

    lib_a = SimpleNamespace(library_id="lib_" + "1" * 32)
    lib_b = SimpleNamespace(library_id="lib_" + "2" * 32)
    service = SimpleNamespace(
        registry=SimpleNamespace(libraries=lambda: [lib_a, lib_b]),
        index=Path("/unused"),
        jobs=None,
    )

    # 1. Legacy personal: prefix
    legacy_hk = _make_hit_key(
        query_id=f"personal:{lib_a.library_id}",
        snapshot_sha="1" * 64,
        generation_id="2" * 64,
    )
    assert _resolve_personal_library_id(service, legacy_hk) == lib_a.library_id

    # 2. Canonical HitKey matching snapshot_sha256 or video_generation_id
    gen_map = {
        lib_a.library_id: (
            SimpleNamespace(sha256="1" * 64),
            SimpleNamespace(video_generation_id="2" * 64, expected_coverage=()),
        ),
        lib_b.library_id: (
            SimpleNamespace(sha256="3" * 64),
            SimpleNamespace(video_generation_id="4" * 64, expected_coverage=()),
        ),
    }
    monkeypatch.setattr(pub, "completed_generation", lambda _idx, lid, _jobs: gen_map[lid])
    canonical_by_snap = _make_hit_key(query_id="q-abcdef1234567890", snapshot_sha="1" * 64, generation_id="9" * 64)
    canonical_by_gen = _make_hit_key(query_id="q-abcdef1234567890", snapshot_sha="9" * 64, generation_id="4" * 64)
    assert _resolve_personal_library_id(service, canonical_by_snap) == lib_a.library_id
    assert _resolve_personal_library_id(service, canonical_by_gen) == lib_b.library_id

    # 3. Cross-generation unambiguous fallback by (window_fingerprint, occurrence_id, source_revision_id)
    shared_window = {
        "window_fingerprint": "e" * 64,
        "occurrence_bindings": ({"occurrence_id": "occ_1", "source_revision_id": "srev_1"},),
    }
    gen_map_reindexed = {
        lib_a.library_id: (
            SimpleNamespace(sha256="7" * 64),
            SimpleNamespace(video_generation_id="8" * 64, expected_coverage=(shared_window,)),
        ),
        lib_b.library_id: (
            SimpleNamespace(sha256="5" * 64),
            SimpleNamespace(video_generation_id="6" * 64, expected_coverage=()),
        ),
    }
    monkeypatch.setattr(pub, "completed_generation", lambda _idx, lid, _jobs: gen_map_reindexed[lid])
    cross_gen_hk = _make_hit_key(query_id="q-abcdef1234567890", snapshot_sha="1" * 64, generation_id="2" * 64)
    assert _resolve_personal_library_id(service, cross_gen_hk) == lib_a.library_id

    # 4. Cross-generation ambiguity returns None (fail closed)
    gen_map_ambiguous = {
        lib_a.library_id: (
            SimpleNamespace(sha256="7" * 64),
            SimpleNamespace(video_generation_id="8" * 64, expected_coverage=(shared_window,)),
        ),
        lib_b.library_id: (
            SimpleNamespace(sha256="5" * 64),
            SimpleNamespace(video_generation_id="6" * 64, expected_coverage=(shared_window,)),
        ),
    }
    monkeypatch.setattr(pub, "completed_generation", lambda _idx, lid, _jobs: gen_map_ambiguous[lid])
    assert _resolve_personal_library_id(service, cross_gen_hk) is None
