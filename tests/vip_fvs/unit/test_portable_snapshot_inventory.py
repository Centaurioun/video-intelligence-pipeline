"""Synthetic unit tests for signed snapshot inventory checks and preview byte reuse."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image
import pytest

from vip_fvs import (
    personal_library_publication as pub,
    personal_model_client,
    portable_previews,
    portable_reader,
    portable_snapshot as ps,
)
from vip_fvs.personal_preview_adapter import compute_derivative_id

_LIBRARY = "lib_" + "a" * 32
_GENERATION = "g" * 64
_SOURCE_SHA = "s" * 64
_WINDOW_FP = "w" * 64
_OCCURRENCE = "occ_" + "1" * 32
_REVISION = "rev_" + "1" * 32


def _make_jpeg(rgb: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (16, 10), rgb).save(buf, "JPEG")
    return buf.getvalue()


def _build_fixture_objects(jpeg_bytes: bytes) -> tuple[object, object, dict]:
    render_sha = hashlib.sha256(jpeg_bytes).hexdigest()
    fields = {
        "library_id": _LIBRARY,
        "generation_id": _GENERATION,
        "source_revision_id": _REVISION,
        "source_sha256": _SOURCE_SHA,
        "stream_index": 0,
        "window_fingerprint": _WINDOW_FP,
        "sample_id": "sample-0",
        "pts": 1001,
        "timebase_num": 1,
        "timebase_den": 30000,
        "profile": "CARD",
        "render_sha256": render_sha,
    }
    derivative_id = compute_derivative_id(**fields)
    entry = {
        **fields,
        "derivative_id": derivative_id,
        "rel_path": f"{derivative_id}.jpg",
    }
    artifact = SimpleNamespace(relative_path=f"{_LIBRARY}/vectors.bin")
    manifest = SimpleNamespace(
        sha256=_GENERATION,
        coverage_state="COMPLETE",
        artifacts=(artifact,),
    )
    window = {
        "window_fingerprint": _WINDOW_FP,
        "source_sha256": _SOURCE_SHA,
        "stream_index": 0,
        "timebase_num": 1,
        "timebase_den": 30000,
        "occurrence_bindings": [
            {"occurrence_id": _OCCURRENCE, "source_revision_id": _REVISION},
        ],
    }
    identity = SimpleNamespace(
        expected_coverage=[window],
        declared_inventory=[{"source_revision_id": _REVISION}],
    )
    return manifest, identity, entry


def _write_member(root: Path, rel_path: str, payload: bytes) -> None:
    target = root / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)


def _create_signed_snapshot(tmp_path: Path, *, omit: str | None = None) -> dict:
    root = tmp_path / "snapshot"
    root.mkdir()
    jpeg_bytes = _make_jpeg((40, 120, 200))
    manifest, identity, entry = _build_fixture_objects(jpeg_bytes)
    preview_dir = f"preview-cache/{_LIBRARY}"
    manifest_rel = f"{preview_dir}/manifest.json"
    image_rel = f"{preview_dir}/{entry['rel_path']}"
    index_current = f"index/{_LIBRARY}/current"
    index_record = f"index/{_LIBRARY}/rec-1"
    index_artifact = f"index/{_LIBRARY}/vectors.bin"

    _write_member(root, index_current, b"rec-1")
    _write_member(root, index_record, b"{}")
    _write_member(root, index_artifact, b"\x00\x01\x02\x03")
    _write_member(
        root,
        manifest_rel,
        json.dumps({entry["derivative_id"]: entry}, sort_keys=True).encode(),
    )
    _write_member(root, image_rel, jpeg_bytes)

    all_members = {
        "index_artifact": index_artifact,
        "preview_manifest": manifest_rel,
        "preview_image": image_rel,
    }
    signed = [index_current, index_record, index_artifact, manifest_rel, image_rel]
    if omit is not None:
        signed.remove(all_members[omit])

    key = ps.new_key(tmp_path / "publisher.key")
    ps.seal(root, key, _LIBRARY, signed)
    return {
        "root": root,
        "public": key.public_key(),
        "manifest": manifest,
        "identity": identity,
        "entry": entry,
        "jpeg_bytes": jpeg_bytes,
        "manifest_rel": manifest_rel,
        "image_rel": image_rel,
    }


def _stub_search_runtime(monkeypatch: pytest.MonkeyPatch, snap: dict) -> list[str]:
    client_calls: list[str] = []

    class _FakeClient:
        def __init__(self, *_args, **_kwargs) -> None:
            client_calls.append("opened")

        def close(self) -> None:
            return None

    monkeypatch.setattr(
        ps, "inspect", lambda _r, _lib: (snap["manifest"], snap["identity"], [[1.0]]),
    )
    monkeypatch.setattr(
        personal_model_client, "PersonalModelExecutionClient", _FakeClient,
    )
    monkeypatch.setattr(pub, "_validate_search_profile", lambda _id, _c: None)
    monkeypatch.setattr(pub, "_similarities", lambda _m, _c, _q: [0.95])
    monkeypatch.setattr(pub, "_ranked_windows", lambda _id, _s: [])
    hit = {
        "window_fingerprint": _WINDOW_FP,
        "occurrence_id": _OCCURRENCE,
        "score": 0.95,
    }
    monkeypatch.setattr(pub, "_select_hits", lambda _r, _k, _m: ([dict(hit)], 1))
    return client_calls


def test_preview_entries_rejects_unsigned_manifest_before_disk_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    snap = _create_signed_snapshot(tmp_path, omit="preview_manifest")
    read_calls: list[str] = []
    real_read = ps.read

    def spy_read(root, name, limit=ps.LIMIT):
        read_calls.append(name)
        return real_read(root, name, limit)

    monkeypatch.setattr(ps, "read", spy_read)
    with pytest.raises(ValueError, match="UNEXPECTED_PAYLOAD"):
        list(
            ps.preview_entries(
                snap["root"],
                _LIBRARY,
                snap["manifest"],
                snap["identity"],
                signed_files={snap["image_rel"]},
            )
        )
    assert snap["manifest_rel"] not in read_calls


def test_preview_entries_rejects_unsigned_jpeg_before_disk_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    snap = _create_signed_snapshot(tmp_path, omit="preview_image")
    read_calls: list[str] = []
    real_read = ps.read

    def spy_read(root, name, limit=ps.LIMIT):
        read_calls.append(name)
        return real_read(root, name, limit)

    monkeypatch.setattr(ps, "read", spy_read)
    with pytest.raises(ValueError, match="UNEXPECTED_PAYLOAD"):
        list(
            ps.preview_entries(
                snap["root"],
                _LIBRARY,
                snap["manifest"],
                snap["identity"],
                signed_files={snap["manifest_rel"]},
            )
        )
    assert snap["manifest_rel"] in read_calls
    assert snap["image_rel"] not in read_calls


def test_preview_entries_exporting_preserves_unsigned_local_state(
    tmp_path: Path,
) -> None:
    snap = _create_signed_snapshot(tmp_path)
    exported = list(
        ps.preview_entries(
            snap["root"],
            _LIBRARY,
            snap["manifest"],
            snap["identity"],
            exporting=True,
            signed_files=set(),
        )
    )
    assert len(exported) == 1
    assert exported[0][2] == snap["jpeg_bytes"]

    empty_root = tmp_path / "empty_state"
    empty_root.mkdir()
    assert (
        list(
            ps.preview_entries(
                empty_root,
                _LIBRARY,
                snap["manifest"],
                snap["identity"],
                exporting=True,
                signed_files=set(),
            )
        )
        == []
    )


def test_portable_reader_search_accepts_fully_signed_snapshot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    snap = _create_signed_snapshot(tmp_path)
    client_calls = _stub_search_runtime(monkeypatch, snap)
    result = portable_reader.search(
        snap["root"], snap["public"], "sunset", tmp_path / "model.sock",
    )
    assert client_calls == ["opened"]
    assert result["library"] == _LIBRARY
    assert result["hits"][0]["previews"] == [
        {"pts": 1001, "profile": "CARD", "image": snap["image_rel"]},
    ]


@pytest.mark.parametrize(
    "omit",
    ["index_artifact", "preview_manifest", "preview_image"],
)
def test_portable_reader_search_fails_closed_on_unsigned_member(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, omit: str,
) -> None:
    snap = _create_signed_snapshot(tmp_path, omit=omit)
    client_calls = _stub_search_runtime(monkeypatch, snap)
    with pytest.raises(ValueError, match="UNEXPECTED_PAYLOAD"):
        portable_reader.search(
            snap["root"], snap["public"], "sunset", tmp_path / "model.sock",
        )
    assert client_calls == []


@pytest.mark.parametrize(
    "omit",
    ["index_artifact", "preview_manifest", "preview_image"],
)
def test_portable_previews_render_fails_closed_on_unsigned_member(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, omit: str,
) -> None:
    snap = _create_signed_snapshot(tmp_path, omit=omit)
    monkeypatch.setattr(
        ps, "inspect", lambda _r, _lib: (snap["manifest"], snap["identity"], [[1.0]]),
    )
    dest = tmp_path / "sheet"
    with pytest.raises(ValueError, match="UNEXPECTED_PAYLOAD"):
        portable_previews.render(
            snap["root"], snap["public"], _OCCURRENCE, 0, dest, limit=12,
        )
    assert not dest.exists()


def _mutate_disk_image(path: Path, mutation: str) -> None:
    if mutation == "overwrite":
        path.write_bytes(_make_jpeg((255, 0, 0)))
        return
    path.unlink()


@pytest.mark.parametrize("mutation", ["overwrite", "delete"])
def test_portable_previews_render_reuses_verified_bytes_without_reread(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mutation: str,
) -> None:
    snap = _create_signed_snapshot(tmp_path)
    monkeypatch.setattr(
        ps, "inspect", lambda _r, _lib: (snap["manifest"], snap["identity"], [[1.0]]),
    )
    real_samples = portable_previews._samples
    real_read = ps.read
    post_sample_reads: list[str] = []

    def spy_read(root, name, limit=ps.LIMIT):
        post_sample_reads.append(name)
        return real_read(root, name, limit)

    def mutating_samples(root, public, occurrence, stream):
        result = real_samples(root, public, occurrence, stream)
        _mutate_disk_image(root / snap["image_rel"], mutation)
        monkeypatch.setattr(ps, "read", spy_read)
        return result

    monkeypatch.setattr(portable_previews, "_samples", mutating_samples)
    dest = tmp_path / f"sheet_{mutation}"
    count = portable_previews.render(
        snap["root"], snap["public"], _OCCURRENCE, 0, dest, limit=12,
    )
    assert count == 1
    assert post_sample_reads == []
    assert (dest / "01.jpg").read_bytes() == snap["jpeg_bytes"]
    frames = json.loads((dest / "frames.json").read_text())
    assert frames["library"] == _LIBRARY
    assert frames["frames"][0]["image"] == "01.jpg"
