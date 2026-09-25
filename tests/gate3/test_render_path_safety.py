"""Gate-3 render path safety: the render output may never be the immutable source.

The repository contract says SOURCE MEDIA IS IMMUTABLE. ``render_adapter`` owns two write paths that
take a caller-supplied output path, and both can be pointed at the source file itself -- directly, or
through a symlink / hard link / relative-vs-absolute alias -- which destroys the source bytes. A
symlink is the sharpest case: ``Path.write_bytes`` follows it, so a guard that only compares resolved
names is not enough on its own; the guard must refuse BEFORE the first write.

These tests are synthetic-only: every fixture is a minimal in-tmp-path ISO-BMFF byte string. No real,
protected, or archive media is read or written.
"""
import hashlib
import os
import pathlib

import pytest

from gate3 import render_adapter

FIXTURE_BYTES = b"\x00\x00\x00\x08ftypisom"


def _fixture(path):
    """The smallest source the adapter's checked synthetic admission accepts (ISO-BMFF ``ftyp``)."""
    path.write_bytes(FIXTURE_BYTES)
    return path


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _placement():
    # `placement_id` is part of the segment contract the adapter reads downstream, so the fixture
    # carries it: a RED result must be attributable to the missing alias guard, not to a malformed
    # placement that would fail for an unrelated reason.
    return {"placement_id": "PL-1", "timeline_start_ticks": 0, "timeline_end_ticks": 100}


def _plan():
    return {"plan_scope": render_adapter.SYNTHETIC_SCOPE, "placements": [_placement()]}


def _render_synthetic(source, out):
    return render_adapter.render_synthetic(
        source_path=source,
        out_path=out,
        placement=_placement(),
        mapping_artifact_ref="mapping-1",
        producer_attempt_id="attempt-1",
    )


def _link_or_skip(kind, target, link):
    """Create a symlink/hard link, skipping only when this filesystem refuses the operation."""
    try:
        if kind == "symlink":
            os.symlink(target, link)
        else:
            os.link(target, link)
    except (OSError, NotImplementedError) as exc:          # pragma: no cover - fs dependent
        pytest.skip(f"filesystem refuses {kind}: {exc}")


def test_render_synthetic_refuses_output_equal_to_source(tmp_path):
    source = _fixture(tmp_path / "source.bin")
    before = _digest(source)

    with pytest.raises(ValueError):
        _render_synthetic(source, source)

    assert _digest(source) == before, "source bytes changed: immutable-source contract violated"


def test_render_synthetic_refuses_symlink_alias_of_source(tmp_path):
    source = _fixture(tmp_path / "source.bin")
    link = tmp_path / "aliased-out.bin"
    _link_or_skip("symlink", source, link)
    before = _digest(source)

    with pytest.raises(ValueError):
        _render_synthetic(source, link)

    assert link.is_symlink(), "the guard must not have replaced the symlink with a regular file"
    assert _digest(source) == before, "source bytes changed through the symlink"


def test_render_synthetic_refuses_hardlink_alias_of_source(tmp_path):
    source = _fixture(tmp_path / "source.bin")
    hard = tmp_path / "hardlinked-out.bin"
    _link_or_skip("hardlink", source, hard)
    before = _digest(source)

    with pytest.raises(ValueError):
        _render_synthetic(source, hard)

    assert _digest(source) == before, "source bytes changed through the hard link"
    assert _digest(hard) == before


def test_synthetic_render_adapter_refuses_source_path_output_alias(tmp_path):
    source = _fixture(tmp_path / "source.bin")
    before = _digest(source)

    with pytest.raises(ValueError):
        render_adapter.SyntheticRenderAdapter().render(
            _plan(), source_path=source, out_path=source)

    assert _digest(source) == before, "source bytes changed: immutable-source contract violated"


def test_render_synthetic_still_renders_to_a_distinct_output(tmp_path):
    source = _fixture(tmp_path / "source.bin")
    out = tmp_path / "out" / "rendered.bin"
    before = _digest(source)

    artifact = _render_synthetic(source, out)

    assert artifact["artifact_id"], "a successful render must be attributable by artifact_id"
    assert artifact["artifact_type"] == "rendered_output"
    assert artifact["parents"] == [before]
    assert pathlib.Path(artifact["path"]).read_bytes().startswith(b"G3RENDER\0")
    assert render_adapter.verify_rendered_output(artifact) is True
    assert _digest(source) == before, "rendering to a distinct path must not touch the source"


def test_render_synthetic_refuses_relative_alias_of_absolute_source(tmp_path, monkeypatch):
    source_dir = tmp_path / "x"
    source_dir.mkdir()
    source = _fixture(source_dir / "source.bin")
    before = _digest(source)
    monkeypatch.chdir(source_dir)

    with pytest.raises(ValueError):
        _render_synthetic(source, "./source.bin")

    assert _digest(source) == before, "source bytes changed through the relative alias"
