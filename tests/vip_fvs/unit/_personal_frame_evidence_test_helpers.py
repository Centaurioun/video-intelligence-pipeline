"""Shared synthetic fixture helpers for Personal MCP frame-evidence unit tests."""
from __future__ import annotations

import base64
from dataclasses import dataclass
import io
import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

from vip_fvs import personal_delivery
from vip_fvs.personal_library_jobs import JobStore
import vip_fvs.personal_library_publication as pub_mod
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_preview_adapter import PREVIEW_MAX_BYTES, PersonalPreviewService


@dataclass(frozen=True)
class SyntheticFrameFixture:
    state: Path
    media: Path
    lib_id: str
    gen_sha: str
    source_sha: str
    occ_id: str
    rev_id: str
    wf_early: str
    wf_late: str


def synthetic_png_bytes(color: tuple[int, int, int] = (40, 120, 200)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 48), color=color).save(buf, format="PNG")
    return buf.getvalue()


def make_fake_frame_generation(fixture: SyntheticFrameFixture):
    binding = [{"occurrence_id": fixture.occ_id, "source_revision_id": fixture.rev_id}]
    fake_manifest = SimpleNamespace(sha256=fixture.gen_sha)
    fake_identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        expected_coverage=[
            {
                "window_fingerprint": fixture.wf_early,
                "stream_index": 0,
                "start_pts": 0,
                "end_pts_exclusive": 30,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": binding,
            },
            {
                "window_fingerprint": fixture.wf_late,
                "stream_index": 0,
                "start_pts": 150,
                "end_pts_exclusive": 180,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": binding,
            },
        ],
    )
    fake_entry = SimpleNamespace(
        occurrence_id=fixture.occ_id,
        source_revision_id=fixture.rev_id,
        sha256=fixture.source_sha,
        relative_path="secret_family_clip.mp4",
    )
    return fake_manifest, fake_identity, SimpleNamespace(entries=(fake_entry,))


def populate_synthetic_preview_cache(fixture: SyntheticFrameFixture) -> None:
    cache = PersonalPreviewService(fixture.state).cache_for(fixture.lib_id)
    windows = (
        (fixture.wf_early, 0, (10, 80, 200)),
        (fixture.wf_late, 150, (200, 80, 10)),
    )
    for wf, pts, color in windows:
        for profile in ("CARD", "SELECTED"):
            cache.put_derivative(
                generation_id=fixture.gen_sha,
                source_revision_id=fixture.rev_id,
                source_sha256=fixture.source_sha,
                stream_index=0,
                window_fingerprint=wf,
                sample_id=f"s-{wf[-4:]}-{pts}",
                pts=pts,
                timebase_num=1,
                timebase_den=30,
                profile=profile,
                raw_frame_bytes=synthetic_png_bytes(color),
            )


def setup_synthetic_frame_library(tmp_path: Path, monkeypatch) -> SyntheticFrameFixture:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    media = tmp_path / "private_media_vault"
    media.mkdir()

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        service = personal_delivery.DeliveryService(state, registry, jobs, None, allowed=media, desktop=True)
        lib_id = service.desktop("library_create", {"path": str(media)})["library_id"]
    finally:
        jobs.close()
        registry.close()

    fixture = SyntheticFrameFixture(
        state=state,
        media=media,
        lib_id=lib_id,
        gen_sha="e" * 64,
        source_sha="b" * 64,
        occ_id="occ-opaque-001",
        rev_id="rev-opaque-001",
        wf_early="w" * 63 + "1",
        wf_late="w" * 63 + "2",
    )
    fake_bundle = make_fake_frame_generation(fixture)
    monkeypatch.setattr(pub_mod, "completed_generation_with_inventory", lambda *_a, **_kw: fake_bundle)
    populate_synthetic_preview_cache(fixture)
    return fixture


def assert_frame_refusal_no_leak(res, expected_code: str, tmp_path: Path) -> None:
    assert res.is_error is True
    assert len(res.content) == 1
    raw = res.content[0].text
    assert json.loads(raw) == {"status": "ERROR", "error_code": expected_code}
    assert "private_media_vault" not in raw
    assert "secret_family_clip" not in raw
    assert str(tmp_path) not in raw


def assert_bounded_jpeg_content(image_item, expected_byte_length: int) -> None:
    assert image_item.type == "image"
    assert image_item.mime_type == "image/jpeg"
    raw_jpeg = base64.b64decode(image_item.data)
    assert raw_jpeg.startswith(b"\xff\xd8")
    assert 0 < len(raw_jpeg) <= PREVIEW_MAX_BYTES
    assert expected_byte_length == len(raw_jpeg)
