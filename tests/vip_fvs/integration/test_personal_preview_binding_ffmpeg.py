"""Real-FFmpeg integration tests for preview generation binding and fallback showinfo PTS probing."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace

import pytest

from vip_fvs.media_presentation_contracts import MediaScope
from vip_fvs.personal_delivery import DeliveryService
from vip_fvs.personal_library_inventory import InventoryRoot
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_publication import completed_generation_with_inventory
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_preview_adapter import PersonalPreviewService
from vip_fvs.personal_production import production_release


def _require_ffmpeg(monkeypatch: pytest.MonkeyPatch) -> str:
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if ffmpeg is None or ffprobe is None:
        pytest.skip("ffmpeg/ffprobe not available")
    monkeypatch.setenv("VIP_FFMPEG", ffmpeg)
    monkeypatch.setenv("VIP_FFPROBE", ffprobe)
    return ffmpeg


def _run_stub_owner(state: Path, service: DeliveryService, source: InventoryRoot, job) -> None:
    class _StubWorker:
        def request(self, _request, *, timeout):
            return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767]}}

    sock_base = "/private/tmp" if Path("/private/tmp").is_dir() else "/tmp"
    with tempfile.TemporaryDirectory(dir=sock_base) as sock_dir:
        sock_path = Path(sock_dir) / "o.sock"
        controller = PersonalModelController(sock_path, _StubWorker(), production_release())
        (state / "owner.sock").symlink_to(sock_path)
        try:
            service.process(source, job)
        finally:
            controller.close()


def _publish_clip_library(tmp_path: Path, clip_builder) -> SimpleNamespace:
    state = tmp_path / "state"
    for sub in (state, state / "index", state / "stage"):
        sub.mkdir(parents=True, exist_ok=True, mode=0o700)
    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    clip_builder(lib_dir)

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, client=None, allowed=None, desktop=True)
    preview_service = PersonalPreviewService(state, service=service)
    service.preview_service = preview_service
    library_id = service.desktop("library_create", {"path": str(lib_dir)})["library_id"]
    source = InventoryRoot.create(lib_dir, library_id)
    _run_stub_owner(state, service, source, jobs.begin_preparation(library_id))

    manifest, identity, _ = completed_generation_with_inventory(state / "index", library_id, jobs)
    window = identity.expected_coverage[0]
    binding = window["occurrence_bindings"][0]
    scope = MediaScope(
        kind="RETAINED_WINDOW",
        selection_id=(
            f"personal:{library_id}:{manifest.sha256}"
            f":{binding['occurrence_id']}:{window['window_fingerprint']}"
        ),
    )
    return SimpleNamespace(
        state=state, registry=registry, jobs=jobs,
        preview_service=preview_service, window=window, scope=scope,
    )


def _synthesize_vfr_nonzero_clip(ffmpeg: str, lib_dir: Path) -> None:
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y",
            "-f", "lavfi", "-i", "testsrc2=s=64x64:d=3:r=5",
            "-vf", "setpts='if(eq(N,0),0,if(eq(N,1),0.3/TB,if(eq(N,2),1.1/TB,PTS)))'",
            "-fps_mode", "vfr", "-output_ts_offset", "1.5",
            "-c:v", "mpeg4", "-pix_fmt", "yuv420p",
            str(lib_dir / "nonzero_vfr.mp4"),
        ],
        check=True,
        timeout=30,
    )


def test_published_library_first_view_hits_preview_cache_without_on_demand_extract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ffmpeg = _require_ffmpeg(monkeypatch)

    def _make_clip(lib_dir: Path) -> None:
        subprocess.run(
            [
                ffmpeg, "-v", "error", "-y",
                "-f", "lavfi", "-i", "color=c=blue:s=64x64:d=2:r=2",
                "-c:v", "mpeg4", "-pix_fmt", "yuv420p",
                str(lib_dir / "clip.mp4"),
            ],
            check=True,
            timeout=30,
        )

    env = _publish_clip_library(tmp_path, _make_clip)
    try:
        monkeypatch.setattr(
            env.preview_service,
            "_extract_on_demand",
            lambda *_a, **_kw: (_ for _ in ()).throw(AssertionError("unexpected extract")),
        )
        res = env.preview_service.personal_manifest(env.scope, limit=8, offset=0)
        assert res["status"] == "OK" and len(res["samples"]) == 2
        for sample in res["samples"]:
            assert sample["media_state"] == "READY"
            assert sample["timing_basis"] == "SOURCE_NATIVE_PTS"
            assert sample["requested_position"] is None
    finally:
        env.jobs.close()
        env.registry.close()


def test_on_demand_preview_probes_showinfo_pts_on_nonzero_start_vfr_and_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.personal_preview_adapter as preview_adapter

    ffmpeg = _require_ffmpeg(monkeypatch)
    env = _publish_clip_library(tmp_path, lambda d: _synthesize_vfr_nonzero_clip(ffmpeg, d))
    try:
        assert env.window["start_pts"] > 0
        shutil.rmtree(env.state / "preview-cache", ignore_errors=True)
        res = env.preview_service.personal_manifest(env.scope, limit=8, offset=0)
        assert res["status"] == "OK"
        for sample in res["samples"]:
            assert sample["media_state"] == "READY"
            assert env.window["start_pts"] <= sample["pts"] < env.window["end_pts_exclusive"]

        shutil.rmtree(env.state / "preview-cache", ignore_errors=True)
        real_run = preview_adapter.subprocess.run
        bad_err = (
            b"[Parsed_showinfo_1 @ 0x1] config in time_base: 1/999999\n"
            b"[Parsed_showinfo_1 @ 0x1] n: 0 pts: 0 pts_time:0\n"
        )
        monkeypatch.setattr(
            preview_adapter.subprocess,
            "run",
            lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, real_run(cmd, **kw).stdout, bad_err),
        )
        unavail = env.preview_service.personal_manifest(env.scope, limit=8, offset=0)
        assert all(s["media_state"] == "UNAVAILABLE" for s in unavail["samples"])
    finally:
        env.jobs.close()
        env.registry.close()
