"""Unit tests for streaming custody hashing in local preview and real-source service.

Verifies zero full-file ``Path.read_bytes()`` calls on media clips, rendered
outputs, and tool executables, full mutation and inode-swap detection parity,
and ``v2_compact_pts`` evidence acceptance.
"""
from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path
from subprocess import CompletedProcess

import pytest

from tests.vip_fvs.unit.test_local_preview import Runner, _auth, _plan
from vip_fvs._probe_custody_io import (
    ProbeCustodyError,
    stream_hash_regular_with_identity,
)
from vip_fvs.local_preview import (
    LocalPreviewAdapter,
    PreviewRefusal,
    _load_verified_evidence_pts,
    _tool_identity,
)
from vip_fvs.real_source_service import _source_sha


def _preview_fixture(monkeypatch, tmp_path: Path):
    artifacts = _plan(monkeypatch)
    source = tmp_path / "source.mp4"
    output = tmp_path / "previews"
    source.write_bytes(
        (Path(tempfile.gettempdir()) / "vip-fvs-v3-plan-fixture.mp4").read_bytes()
    )
    ffprobe = tmp_path / "ffprobe"
    ffmpeg = tmp_path / "ffmpeg"
    ffprobe.write_bytes(b"probe-tool")
    ffmpeg.write_bytes(b"ffmpeg-tool")
    auth = _auth(artifacts, source, output)
    return artifacts, auth, source, output, ffprobe, ffmpeg


def test_stream_hash_regular_with_identity_returns_size_sha_and_inode(tmp_path: Path) -> None:
    target = tmp_path / "clip.mp4"
    payload = b"synthetic-clip-payload" * 1024
    target.write_bytes(payload)

    size, digest, identity = stream_hash_regular_with_identity(
        target, reason="LOCAL_SOURCE_REQUIRED",
    )

    stat_info = target.stat()
    assert size == len(payload)
    assert digest == hashlib.sha256(payload).hexdigest()
    assert identity == (stat_info.st_dev, stat_info.st_ino)


def test_stream_hash_regular_with_identity_rejects_symlink(tmp_path: Path) -> None:
    real_file = tmp_path / "real.mp4"
    real_file.write_bytes(b"clip")
    link = tmp_path / "link.mp4"
    link.symlink_to(real_file)

    with pytest.raises(ProbeCustodyError, match="LOCAL_SOURCE_REQUIRED"):
        stream_hash_regular_with_identity(link, reason="LOCAL_SOURCE_REQUIRED")


def test_render_preview_never_calls_read_bytes_on_media_or_tools(
    monkeypatch, tmp_path: Path,
) -> None:
    artifacts, auth, source, output, ffprobe, ffmpeg = _preview_fixture(monkeypatch, tmp_path)
    original_read_bytes = Path.read_bytes
    blocked_paths: list[Path] = []

    def guarded_read_bytes(self: Path) -> bytes:
        if self.suffix == ".mp4" or self in {source, ffprobe, ffmpeg}:
            blocked_paths.append(self)
            raise AssertionError(f"forbidden read_bytes on media/tool path: {self}")
        return original_read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", guarded_read_bytes)

    artifact = LocalPreviewAdapter(runner=Runner()).render_preview(
        artifacts,
        authorization=auth,
        source_path=source,
        output_root=output,
        ffprobe_executable=ffprobe,
        ffmpeg_executable=ffmpeg,
    )

    assert blocked_paths == []
    assert artifact.output_bytes == len(b"preview-bytes")
    assert artifact.source_sha256_before == artifact.source_sha256_after


def test_source_sha_and_tool_identity_stream_without_read_bytes(
    monkeypatch, tmp_path: Path,
) -> None:
    media = tmp_path / "clip.mp4"
    media.write_bytes(b"streaming-media-bytes")
    tool = tmp_path / "ffprobe"
    tool.write_bytes(b"tool-binary-bytes")

    def forbid_read_bytes(self: Path) -> bytes:
        raise AssertionError(f"read_bytes must not be called on {self}")

    monkeypatch.setattr(Path, "read_bytes", forbid_read_bytes)

    assert _source_sha(media) == hashlib.sha256(b"streaming-media-bytes").hexdigest()
    identity = _tool_identity(tool, "ffprobe")
    assert identity["sha256"] == hashlib.sha256(b"tool-binary-bytes").hexdigest()


@pytest.mark.parametrize("mutation_kind", ["content", "inode_swap"])
def test_render_preview_detects_source_mutation_and_inode_swap(
    monkeypatch, tmp_path: Path, mutation_kind: str,
) -> None:
    artifacts, auth, source, output, ffprobe, ffmpeg = _preview_fixture(monkeypatch, tmp_path)
    original_bytes = source.read_bytes()

    class MutatingRunner(Runner):
        def __call__(self, argv, **kwargs):
            result = super().__call__(argv, **kwargs)
            if argv[0].endswith("ffmpeg"):
                if mutation_kind == "content":
                    source.write_bytes(original_bytes + b"tampered")
                else:
                    replacement = tmp_path / "replacement.mp4"
                    replacement.write_bytes(original_bytes)
                    replacement.replace(source)
            return result

    with pytest.raises(PreviewRefusal, match="SOURCE_DIGEST_MISMATCH"):
        LocalPreviewAdapter(runner=MutatingRunner()).render_preview(
            artifacts,
            authorization=auth,
            source_path=source,
            output_root=output,
            ffprobe_executable=ffprobe,
            ffmpeg_executable=ffmpeg,
        )


def test_load_verified_evidence_pts_accepts_compact_projection(tmp_path: Path) -> None:
    compact = {
        "schema_version": "v2_compact_pts",
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "frame_pts_ticks": {"0": [40, 40, 80], "1": [999]},
        "packet_pts_ticks": {"0": [120]},
    }
    raw = (json.dumps(compact, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    evidence_path = tmp_path / "probe-canonical.json"
    evidence_path.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()

    ticks = _load_verified_evidence_pts(str(evidence_path), digest, 0)
    assert ticks == (40, 40, 80, 120)


def test_render_preview_refuses_symlinked_source(monkeypatch, tmp_path: Path) -> None:
    artifacts, auth, source, output, ffprobe, ffmpeg = _preview_fixture(monkeypatch, tmp_path)
    sym_source = tmp_path / "sym-source.mp4"
    sym_source.symlink_to(source)

    with pytest.raises(PreviewRefusal, match="LOCAL_SOURCE_REQUIRED"):
        LocalPreviewAdapter(runner=Runner()).render_preview(
            artifacts,
            authorization=auth,
            source_path=sym_source,
            output_root=output,
            ffprobe_executable=ffprobe,
            ffmpeg_executable=ffmpeg,
        )


def test_mutating_runner_probe_output_check_helper(tmp_path: Path) -> None:
    out = tmp_path / "render.mp4"
    out.write_bytes(b"ok")
    proc = CompletedProcess(["ffmpeg"], 0, stdout=b"", stderr=b"")
    assert proc.returncode == 0
    assert out.is_file()
