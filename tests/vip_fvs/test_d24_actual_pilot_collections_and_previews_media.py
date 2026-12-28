"""FFmpeg-dependent D24 Check 4 tests for render_admitted_preview in preview_catalog.py."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import stat
import subprocess

import pytest

from tests.vip_fvs.tool_paths import require_media_tools
from vip_fvs import preview_catalog
from vip_fvs.preview_cache import PreviewDisposition

_SHA_A = "a" * 64
_SHA_B = "b" * 64
_SHA_C = "c" * 64


def _generate_test_mp4(path: Path, *, size: str = "640x360", duration: int = 6) -> None:
    ffmpeg = require_media_tools(("ffmpeg", "ffprobe"), reason="ffmpeg not installed")["ffmpeg"]
    subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-nostdin",
            "-f",
            "lavfi",
            "-i",
            f"testsrc2=size={size}:rate=10:duration={duration}",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-y",
            str(path),
        ],
        check=True,
        capture_output=True,
        timeout=30,
    )
    os.chmod(path, 0o444)


def test_render_admitted_preview_contact_sheet_and_filmstrip_without_synthetic_opt_in(
    tmp_path: Path,
) -> None:
    source = tmp_path / "admitted_sample.mp4"
    _generate_test_mp4(source)
    before_bytes = source.read_bytes()
    before_sha = hashlib.sha256(before_bytes).hexdigest()
    before_mtime = source.stat().st_mtime_ns

    cache_root = tmp_path / "preview-cache"
    revision_id = f"sha256:{before_sha}"

    row_sheet = preview_catalog.render_admitted_preview(
        source,
        cache_root,
        source_revision_id=revision_id,
        stream_index=0,
        kind="CONTACT_SHEET",
    )
    row_strip = preview_catalog.render_admitted_preview(
        source,
        cache_root,
        source_revision_id=revision_id,
        stream_index=0,
        kind="FILMSTRIP",
    )

    assert row_sheet["preview_kind"] == "CONTACT_SHEET"
    assert row_strip["preview_kind"] == "FILMSTRIP"
    assert stat.S_IMODE(cache_root.stat().st_mode) == 0o700
    assert stat.S_IMODE((cache_root / "catalog.json").stat().st_mode) == 0o600
    assert stat.S_IMODE((cache_root / row_sheet["preview_ref"]).stat().st_mode) == 0o600
    assert stat.S_IMODE((cache_root / row_strip["preview_ref"]).stat().st_mode) == 0o600

    for kind, expected_layout in (("CONTACT_SHEET", "3x2"), ("FILMSTRIP", "6x1")):
        disposition, metadata, artifact = preview_catalog.resolve_cached_preview(
            cache_root,
            source_revision_id=revision_id,
            stream_index=0,
            kind=kind,
        )
        assert disposition is PreviewDisposition.ADMITTED
        assert metadata is not None
        assert metadata["layout"] == expected_layout
        assert metadata["frame_count"] == 6
        assert artifact is not None
        assert artifact.startswith(b"\xff\xd8")
        assert len(artifact) <= preview_catalog.MAX_PREVIEW_BYTES

    # Zero mutation of read-only source video.
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before_sha
    assert source.stat().st_mtime_ns == before_mtime


def test_render_admitted_preview_enforces_40kib_cap_and_portrait_compression(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 1) Hard 40 KiB cap enforced even if ffmpeg produces >40 KiB.
    source = tmp_path / "dummy.mp4"
    source.write_bytes(b"not-used-by-mock-ffmpeg")
    os.chmod(source, 0o444)
    cache_root = tmp_path / "cache-oversized"

    def fake_run(cmd, **kwargs):
        out_path = Path(cmd[-1])
        out_path.write_bytes(b"\xff\xd8" + b"\x00" * (preview_catalog.MAX_PREVIEW_BYTES + 1))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(preview_catalog.subprocess, "run", fake_run)
    with pytest.raises(ValueError, match="CACHED_PREVIEW_UNAVAILABLE"):
        preview_catalog.render_admitted_preview(
            source,
            cache_root,
            source_revision_id=f"sha256:{_SHA_A}",
            stream_index=0,
            kind="CONTACT_SHEET",
        )
    assert not (cache_root / "catalog.json").exists()

    # 2) Real portrait 1080x1920 high-detail video stays <= 40 KiB.
    monkeypatch.undo()
    portrait = tmp_path / "portrait.mp4"
    _generate_test_mp4(portrait, size="1080x1920", duration=6)
    portrait_cache = tmp_path / "cache-portrait"
    row = preview_catalog.render_admitted_preview(
        portrait,
        portrait_cache,
        source_revision_id=f"sha256:{_SHA_B}",
        stream_index=0,
        kind="CONTACT_SHEET",
    )
    disp, _, artifact = preview_catalog.resolve_cached_preview(
        portrait_cache,
        source_revision_id=f"sha256:{_SHA_B}",
        stream_index=0,
        kind="CONTACT_SHEET",
    )
    assert disp is PreviewDisposition.ADMITTED
    assert artifact is not None
    assert artifact.startswith(b"\xff\xd8")
    assert len(artifact) <= preview_catalog.MAX_PREVIEW_BYTES
    assert row["preview_ref"]


def test_render_admitted_preview_refuses_symlinks_and_relative_paths(tmp_path: Path) -> None:
    real_dir = tmp_path / "real"
    real_dir.mkdir()
    real_source = real_dir / "video.mp4"
    _generate_test_mp4(real_source, duration=2)

    link_source = tmp_path / "link.mp4"
    link_source.symlink_to(real_source)

    link_dir = tmp_path / "link-dir"
    link_dir.symlink_to(real_dir, target_is_directory=True)

    real_cache = tmp_path / "real-cache"
    real_cache.mkdir(mode=0o700)
    link_cache = tmp_path / "link-cache"
    link_cache.symlink_to(real_cache, target_is_directory=True)

    rev = f"sha256:{_SHA_C}"

    # Symlinked source file
    with pytest.raises(ValueError):
        preview_catalog.render_admitted_preview(
            link_source, real_cache, source_revision_id=rev, stream_index=0
        )

    # Symlinked source ancestor directory
    with pytest.raises(ValueError):
        preview_catalog.render_admitted_preview(
            link_dir / "video.mp4", real_cache, source_revision_id=rev, stream_index=0
        )

    # Symlinked cache root
    with pytest.raises(ValueError, match="PREVIEW_CACHE_ROOT_SYMLINK_REFUSED"):
        preview_catalog.render_admitted_preview(
            real_source, link_cache, source_revision_id=rev, stream_index=0
        )

    # Symlinked cache root ancestor
    with pytest.raises(ValueError, match="PREVIEW_CACHE_ROOT_SYMLINK_REFUSED"):
        preview_catalog.render_admitted_preview(
            real_source, link_dir / "nested-cache", source_revision_id=rev, stream_index=0
        )

    # Relative path refused
    with pytest.raises(ValueError):
        preview_catalog.render_admitted_preview(
            Path("relative.mp4"), real_cache, source_revision_id=rev, stream_index=0
        )


def test_render_admitted_preview_revision_binding_and_synthetic_opt_in_preserved(
    tmp_path: Path,
) -> None:
    source = tmp_path / "sample.mp4"
    _generate_test_mp4(source, duration=2)
    cache_root = tmp_path / "cache"

    # Raw 64-hex digest (missing sha256: prefix) is refused by PreviewCacheIdentity.
    with pytest.raises(ValueError):
        preview_catalog.render_admitted_preview(
            source, cache_root, source_revision_id=_SHA_A, stream_index=0
        )

    # render_synthetic_preview still requires synthetic_opt_in=True.
    with pytest.raises(ValueError, match="SYNTHETIC_PREVIEW_OPT_IN_REQUIRED"):
        preview_catalog.render_synthetic_preview(
            source, cache_root, source_revision_id=f"sha256:{_SHA_A}", stream_index=0
        )

    # Admitted preview bound to revision A is MISSING for revision B.
    preview_catalog.render_admitted_preview(
        source, cache_root, source_revision_id=f"sha256:{_SHA_A}", stream_index=0
    )
    disp_b, _, _ = preview_catalog.resolve_cached_preview(
        cache_root, source_revision_id=f"sha256:{_SHA_B}", stream_index=0, kind="CONTACT_SHEET"
    )
    assert disp_b is PreviewDisposition.MISSING
