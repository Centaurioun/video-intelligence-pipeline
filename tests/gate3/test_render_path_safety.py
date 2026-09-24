import pathlib

import pytest

from gate3 import functional_prototype, render_adapter


def _fixture(path: pathlib.Path) -> pathlib.Path:
    path.write_bytes(b"\x00\x00\x00\x08ftypisom")
    return path


def test_render_synthetic_refuses_output_aliasing_source_before_write(tmp_path):
    source = _fixture(tmp_path / "source.mp4")
    before = source.read_bytes()

    with pytest.raises(ValueError, match="source media cannot be the render output"):
        render_adapter.render_synthetic(
            source_path=source,
            out_path=source,
            placement={"start": 0, "end": 1},
            mapping_artifact_ref="mapping-1",
            producer_attempt_id="attempt-1",
        )

    assert source.read_bytes() == before


def test_synthetic_adapter_refuses_source_path_output_alias(tmp_path):
    source = _fixture(tmp_path / "source.mp4")
    before = source.read_bytes()

    with pytest.raises(ValueError, match="source media cannot be the render output"):
        render_adapter.SyntheticRenderAdapter().render(
            {"plan_scope": "SYNTHETIC_FIXTURE", "placements": [
                {"timeline_start_ticks": 0, "timeline_end_ticks": 1}]},
            source_path=source,
            out_path=source,
        )

    assert source.read_bytes() == before


def test_render_media_ffmpeg_refuses_hardlink_alias_before_runner(tmp_path, monkeypatch):
    source = _fixture(tmp_path / "source.mp4")
    output = tmp_path / "output.mp4"
    output.hardlink_to(source)
    invoked = []

    with pytest.raises(ValueError, match="source media cannot be the render output"):
        functional_prototype.render_media_ffmpeg(
            source, output, [(0, 1)], timescale=1,
            runner=lambda *args, **kwargs: invoked.append((args, kwargs)),
        )

    assert not invoked
    assert source.read_bytes() == b"\x00\x00\x00\x08ftypisom"


def test_render_media_ffmpeg_refuses_symlink_alias_before_runner(tmp_path):
    source = _fixture(tmp_path / "source.mp4")
    output = tmp_path / "output.mp4"
    output.symlink_to(source)
    invoked = []

    with pytest.raises(ValueError, match="source media cannot be the render output"):
        functional_prototype.render_media_ffmpeg(
            source, output, [(0, 1)], timescale=1,
            runner=lambda *args, **kwargs: invoked.append((args, kwargs)),
        )

    assert not invoked
    assert source.read_bytes() == b"\x00\x00\x00\x08ftypisom"
