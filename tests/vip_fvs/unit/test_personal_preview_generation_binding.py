"""Unit tests for preview generation binding and verified fallback PTS probing."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace

from PIL import Image
import pytest

from persistent_local_index.video_persistence import VideoBuildSpec, temporal_binding_sha256
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ordered_video_window_fingerprint,
)
from vip_fvs.media_presentation_contracts import MediaSample, MediaScope
from vip_fvs.personal_delivery import DeliveryService
from vip_fvs.personal_library_indexing import VideoWindowUnit
from vip_fvs.personal_library_inventory import InventoryRoot
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_publication import completed_generation_with_inventory
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_preview_adapter import (
    PersonalPreviewCache,
    PersonalPreviewService,
    compute_derivative_id,
)
from vip_fvs.personal_production import CONSTRUCTION, SAMPLING, production_profile, production_release


def _png_bytes(color: tuple[int, int, int] = (40, 120, 200)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 48), color=color).save(buf, format="PNG")
    return buf.getvalue()


def _make_state(tmp_path: Path) -> Path:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    return state


def _put_sample(cache: PersonalPreviewCache, generation_id: str, profile: str, raw_png: bytes):
    return cache.put_derivative(
        generation_id=generation_id,
        source_revision_id="rev_1",
        source_sha256="b" * 64,
        stream_index=0,
        window_fingerprint="fp_window_1",
        sample_id="0-93600",
        pts=93_600,
        timebase_num=1,
        timebase_den=90_000,
        profile=profile,
        raw_frame_bytes=raw_png,
    )


def _build_stub_window(entry, raw_png: bytes, timing: dict) -> tuple[OrderedVideoFrame, OrderedVideoWindow]:
    frame = OrderedVideoFrame(
        frame_id=f"0-{timing['frame_pts']}",
        pts=timing["frame_pts"],
        decoded_input_sha256=hashlib.sha256(raw_png).hexdigest(),
        payload=raw_png,
    )
    window = OrderedVideoWindow(
        source_sha256=entry.sha256,
        stream_index=0,
        start_pts=timing["start_pts"],
        end_pts_exclusive=timing["end_pts_exclusive"],
        timebase_num=1,
        timebase_den=90_000,
        construction_id=CONSTRUCTION,
        sampling_policy_id=SAMPLING,
        sampling_policy_version=1,
        frames=(frame,),
    )
    return frame, window


def _build_stub_spec(root, entry, window: OrderedVideoWindow) -> tuple[VideoBuildSpec, tuple]:
    fingerprint = ordered_video_window_fingerprint(window)
    reference = "personal-selected-root-" + root.library_id
    temporal = dict(
        stream_index=0,
        start_pts=window.start_pts,
        end_pts_exclusive=window.end_pts_exclusive,
        timebase_num=window.timebase_num,
        timebase_den=window.timebase_den,
    )
    binding = dict(
        occurrence_id=entry.occurrence_id,
        source_revision_id=entry.source_revision_id,
        authorization_ref=reference,
    )
    binding["temporal_binding_sha256"] = temporal_binding_sha256(
        window_fingerprint=fingerprint, source_sha256=entry.sha256, **binding, **temporal
    )
    declared = (dict(inventory_ordinal=0, occurrence_id=entry.occurrence_id,
                     source_revision_id=entry.source_revision_id,
                     source_sha256=entry.sha256, authorization_ref=reference),)
    expected = (dict(expected_ordinal=0, window_fingerprint=fingerprint,
                     source_sha256=entry.sha256, construction_id=CONSTRUCTION,
                     sampling_policy_id=SAMPLING, sampling_policy_version=1,
                     occurrence_bindings=(binding,), **temporal),)
    spec = VideoBuildSpec(*production_profile(), declared, expected, qualification_mode="PERSONAL_LOCAL")
    return spec, (VideoWindowUnit(entry, window, (binding,)),)


class _StubPrepareLibrary:
    def __init__(self, raw_png: bytes, timing: dict | None = None) -> None:
        self._raw_png = raw_png
        self._cfg = timing or {"start_pts": 90_000, "frame_pts": 93_600, "end_pts_exclusive": 270_000}

    def __call__(self, *args, **kwargs):
        root, inventory = args[0], args[1]
        preview_sink = kwargs.get("preview_sink")
        entry = inventory.entries[0]
        frame, window = _build_stub_window(entry, self._raw_png, self._cfg)
        spec, units = _build_stub_spec(root, entry, window)
        if preview_sink is not None:
            preview_sink(entry=entry, window=window, frame=frame, raw_bytes=self._raw_png)
        return spec, units


def _make_stub_prepare_library(raw_png: bytes, timing: dict | None = None):
    return _StubPrepareLibrary(raw_png, timing)


def _create_delivery_env(tmp_path: Path):
    state = _make_state(tmp_path)
    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    (lib_dir / "clip.mp4").write_bytes(b"synthetic-mp4-bytes-for-delivery-test")
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, client=None, allowed=None, desktop=True)
    preview_service = PersonalPreviewService(state, service=service)
    service.preview_service = preview_service
    library_id = service.desktop("library_create", {"path": str(lib_dir)})["library_id"]
    source = InventoryRoot.create(lib_dir, library_id)
    return SimpleNamespace(
        state=state,
        registry=registry,
        jobs=jobs,
        service=service,
        preview_service=preview_service,
        library_id=library_id,
        source=source,
    )


def _run_process_with_stub_owner(env, job) -> None:
    class _StubWorker:
        def request(self, _request, *, timeout):
            return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767]}}

    with tempfile.TemporaryDirectory(dir="/tmp") as sock_dir:
        sock_path = Path(sock_dir) / "owner.sock"
        controller = PersonalModelController(sock_path, _StubWorker(), production_release())
        (env.state / "owner.sock").symlink_to(sock_path)
        try:
            env.service.process(env.source, job)
        finally:
            controller.close()


def test_rekey_generation_atomically_updates_ids_files_and_manifest(tmp_path: Path) -> None:
    state = _make_state(tmp_path)
    library_id = "lib_" + "1" * 32
    raw_png = _png_bytes()
    cache = PersonalPreviewCache(state, library_id)
    staged_card = _put_sample(cache, "pending:job_1234", "CARD", raw_png)
    staged_sel = _put_sample(cache, "pending:job_1234", "SELECTED", raw_png)
    old_paths = [cache.root / staged_card.rel_path, cache.root / staged_sel.rel_path]

    sealed_gen = "a" * 64
    assert cache.rekey_generation("pending:job_1234", sealed_gen) == 2
    assert all(not p.exists() for p in old_paths)
    assert cache.find_derivatives(generation_id="pending:job_1234", window_fingerprint="fp_window_1") == []

    rekeyed = {
        r.profile: r
        for r in cache.find_derivatives(generation_id=sealed_gen, window_fingerprint="fp_window_1")
    }
    expected_card_id = compute_derivative_id(
        library_id=library_id, generation_id=sealed_gen, source_revision_id="rev_1",
        source_sha256="b" * 64, stream_index=0, window_fingerprint="fp_window_1",
        sample_id="0-93600", pts=93_600, timebase_num=1, timebase_den=90_000,
        profile="CARD", render_sha256=staged_card.render_sha256,
    )
    assert rekeyed["CARD"].derivative_id == expected_card_id
    assert (cache.root / f"{expected_card_id}.jpg").is_file()
    assert cache.get_derivative(expected_card_id) is not None
    disk_manifest = json.loads(cache._manifest_path.read_text(encoding="utf-8"))
    assert all(e["generation_id"] == sealed_gen for e in disk_manifest.values())


def test_rekey_generation_prunes_older_generations_first_under_budget(tmp_path: Path) -> None:
    state = _make_state(tmp_path)
    raw_png = _png_bytes(color=(10, 200, 30))
    probe = _put_sample(PersonalPreviewCache(state, "lib_" + "9" * 32), "probe", "CARD", raw_png)
    budget = probe.size_bytes + 50
    cache = PersonalPreviewCache(state, "lib_" + "2" * 32, max_bytes=budget)

    old_rec = _put_sample(cache, "old_gen", "CARD", raw_png)
    cache.max_bytes = budget * 10
    _put_sample(cache, "pending:job_new", "CARD", raw_png)
    cache.max_bytes = budget

    assert cache.rekey_generation("pending:job_new", "new_gen") == 1
    assert cache.get_derivative(old_rec.derivative_id) is None
    assert len(cache.find_derivatives(generation_id="new_gen", window_fingerprint="fp_window_1")) == 1


def test_discard_generation_removes_only_target_staging_files(tmp_path: Path) -> None:
    state = _make_state(tmp_path)
    raw_png = _png_bytes()
    cache = PersonalPreviewCache(state, "lib_" + "3" * 32)
    kept = _put_sample(cache, "sealed_gen", "CARD", raw_png)
    staged = _put_sample(cache, "pending:aborted_job", "CARD", raw_png)
    staged_path = cache.root / staged.rel_path

    assert cache.discard_generation("pending:aborted_job") == 1
    assert not staged_path.exists()
    assert cache.find_derivatives(generation_id="pending:aborted_job", window_fingerprint="fp_window_1") == []
    assert cache.get_derivative(kept.derivative_id) is not None


def test_make_sink_uses_unique_staging_keys_when_generation_omitted(tmp_path: Path) -> None:
    state = _make_state(tmp_path)
    library_id = "lib_" + "4" * 32
    raw_png = _png_bytes()
    svc = PersonalPreviewService(state)
    entry = SimpleNamespace(source_revision_id="rev_1", sha256="e" * 64)
    frame, window = _build_stub_window(
        entry, raw_png, {"start_pts": 0, "frame_pts": 0, "end_pts_exclusive": 100}
    )

    svc.make_sink(library_id)(entry=entry, window=window, frame=frame, raw_bytes=raw_png)
    svc.make_sink(library_id)(entry=entry, window=window, frame=frame, raw_bytes=raw_png)

    manifest = json.loads(svc.cache_for(library_id)._manifest_path.read_text(encoding="utf-8"))
    generations = {e["generation_id"] for e in manifest.values()}
    assert "pending" not in generations
    assert len(generations) == 2
    assert all(g.startswith("pending:") for g in generations)


def _assert_ready_manifest_samples(res: dict, expected_pts: int) -> None:
    assert res["status"] == "OK" and len(res["samples"]) == 2
    for sample_dict in res["samples"]:
        parsed = MediaSample.from_dict(sample_dict)
        assert parsed.media_state.value == "READY"
        assert parsed.timing_basis == "SOURCE_NATIVE_PTS"
        assert parsed.requested_position is None
        assert parsed.pts == expected_pts


def test_delivery_process_binds_previews_and_hits_cache_on_first_view(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.personal_delivery as personal_delivery

    env = _create_delivery_env(tmp_path)
    monkeypatch.setattr(
        personal_delivery, "prepare_library", _make_stub_prepare_library(_png_bytes((90, 40, 180)))
    )
    try:
        _run_process_with_stub_owner(env, env.jobs.begin_preparation(env.library_id))
        manifest, identity, _ = completed_generation_with_inventory(
            env.state / "index", env.library_id, env.jobs
        )
        window = identity.expected_coverage[0]
        binding = window["occurrence_bindings"][0]
        raw_manifest = json.loads(
            env.preview_service.cache_for(env.library_id)._manifest_path.read_text(encoding="utf-8")
        )
        assert len(raw_manifest) == 2
        assert all(e["generation_id"] == manifest.sha256 for e in raw_manifest.values())

        monkeypatch.setattr(
            env.preview_service,
            "_extract_on_demand",
            lambda *_a, **_kw: (_ for _ in ()).throw(AssertionError("unexpected extract")),
        )
        scope = MediaScope(
            kind="RETAINED_WINDOW",
            selection_id=(
                f"personal:{env.library_id}:{manifest.sha256}"
                f":{binding['occurrence_id']}:{window['window_fingerprint']}"
            ),
        )
        _assert_ready_manifest_samples(env.preview_service.personal_manifest(scope), 93_600)
    finally:
        env.jobs.close()
        env.registry.close()


def test_delivery_process_discards_staged_previews_on_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.personal_delivery as personal_delivery

    env = _create_delivery_env(tmp_path)
    stub_prepare = _make_stub_prepare_library(_png_bytes())

    def _prepare_then_fail(*args, **kwargs):
        stub_prepare(*args, **kwargs)
        raise ValueError("DECODE_FAILED")

    monkeypatch.setattr(personal_delivery, "prepare_library", _prepare_then_fail)
    try:
        job = env.jobs.begin_preparation(env.library_id)
        env.service.process(env.source, job)
        assert env.jobs.get(job.job_id).state == "FAILED"
        cache = env.preview_service.cache_for(env.library_id)
        assert json.loads(cache._manifest_path.read_text(encoding="utf-8")) == {}
        assert list(cache.root.glob("*.jpg")) == []
    finally:
        env.jobs.close()
        env.registry.close()


def test_delivery_process_discards_staged_previews_on_cancellation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.personal_delivery as personal_delivery

    env = _create_delivery_env(tmp_path)
    stub_prepare = _make_stub_prepare_library(_png_bytes())
    job = env.jobs.begin_preparation(env.library_id)

    def _prepare_then_cancel(*args, **kwargs):
        spec, units = stub_prepare(*args, **kwargs)
        env.jobs.transition(job.job_id, "CANCELLING")
        return spec, units

    monkeypatch.setattr(personal_delivery, "prepare_library", _prepare_then_cancel)
    try:
        env.service.process(env.source, job)
        cache = env.preview_service.cache_for(env.library_id)
        assert json.loads(cache._manifest_path.read_text(encoding="utf-8")) == {}
        assert list(cache.root.glob("*.jpg")) == []
    finally:
        env.jobs.close()
        env.registry.close()


def _make_on_demand_context(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    state = _make_state(tmp_path)
    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    clip_bytes = b"synthetic-vfr-clip-content"
    (lib_dir / "vfr_clip.mp4").write_bytes(clip_bytes)
    monkeypatch.setenv("VIP_FFMPEG", "/usr/bin/fake-ffmpeg")
    svc = PersonalPreviewService(state)
    library_id = "lib_" + "5" * 32
    return SimpleNamespace(
        svc=svc,
        cache=svc.cache_for(library_id),
        root=SimpleNamespace(path=lib_dir, library_id=library_id),
        manifest=SimpleNamespace(sha256="f" * 64),
        entry=SimpleNamespace(
            relative_path="vfr_clip.mp4",
            sha256=hashlib.sha256(clip_bytes).hexdigest(),
            source_revision_id="rev_vfr",
        ),
        window={
            "window_fingerprint": "abcdef0123456789" * 4,
            "stream_index": 0,
            "start_pts": 90_000,
            "end_pts_exclusive": 270_000,
            "timebase_num": 1,
            "timebase_den": 90_000,
        },
        raw_png=_png_bytes(color=(200, 100, 30)),
    )


def test_extract_on_demand_verifies_showinfo_pts_and_flags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.personal_preview_adapter as adapter

    ctx = _make_on_demand_context(tmp_path, monkeypatch)
    observed: list[list[str]] = []
    good_stderr = (
        b"[Parsed_showinfo_1 @ 0x1] config in time_base: 1/90000, frame_rate: 30000/1001\n"
        b"[Parsed_showinfo_1 @ 0x1] n:   0 pts:  94500 pts_time:1.05    fmt:rgb24\n"
    )

    def _run_verified(cmd, **_kw):
        observed.append(list(cmd))
        return subprocess.CompletedProcess(cmd, 0, ctx.raw_png, good_stderr)

    monkeypatch.setattr(adapter.subprocess, "run", _run_verified)
    records = ctx.svc._extract_on_demand(ctx.cache, ctx.root, ctx.manifest, ctx.window, ctx.entry)
    assert records is not None and {r.profile for r in records} == {"CARD", "SELECTED"}
    assert all(r.pts == 94_500 for r in records)

    cmd = observed[0]
    assert "-copyts" in cmd and "-v" not in cmd
    assert cmd[cmd.index("-protocol_whitelist") + 1] == "file"
    assert "-format_whitelist" in cmd
    assert cmd.index("-ss") > cmd.index("-i")
    assert "showinfo" in cmd[cmd.index("-vf") + 1]


@pytest.mark.parametrize(
    "bad_stderr",
    [
        b"",
        b"[Parsed_showinfo_1 @ 0x1] config in time_base: 1/1000\n"
        b"[Parsed_showinfo_1 @ 0x1] n:   0 pts:  94500 pts_time:94.5\n",
        b"[Parsed_showinfo_1 @ 0x1] config in time_base: 1/90000\n"
        b"[Parsed_showinfo_1 @ 0x1] n:   0 pts:  89999 pts_time:0.999989\n",
        b"[Parsed_showinfo_1 @ 0x1] config in time_base: 1/90000\n"
        b"[Parsed_showinfo_1 @ 0x1] n:   0 pts: 270000 pts_time:3.0\n",
        b"[Parsed_showinfo_1 @ 0x1] config in time_base: 1/90000\n"
        b"[Parsed_showinfo_1 @ 0x1] n:   0 pts: NOPTS pts_time:NOPTS\n",
        b"[Parsed_showinfo_1 @ 0x1] config in time_base: 1/90000\n"
        b"[Parsed_showinfo_1 @ 0x1] n:   0 pts:  94500 pts_time:1.05\n"
        b"[Parsed_showinfo_1 @ 0x1] n:   1 pts:  99000 pts_time:1.10\n",
    ],
)
def test_extract_on_demand_fails_closed_on_invalid_showinfo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad_stderr: bytes
) -> None:
    import vip_fvs.personal_preview_adapter as adapter

    ctx = _make_on_demand_context(tmp_path, monkeypatch)
    monkeypatch.setattr(
        adapter.subprocess,
        "run",
        lambda cmd, **_kw: subprocess.CompletedProcess(cmd, 0, ctx.raw_png, bad_stderr),
    )
    assert ctx.svc._extract_on_demand(ctx.cache, ctx.root, ctx.manifest, ctx.window, ctx.entry) is None
