"""Synthetic unit tests for VerifiedPortableSnapshot and migrated readers."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image
import pytest

from vip_fvs import (
    personal_library_publication as pub,
    portable_backup as vault,
    portable_catalog as catalog,
    portable_exchange as exchange,
    portable_previews as previews,
    portable_reader as reader,
    portable_snapshot as ps,
    portable_store as store,
)
from vip_fvs.personal_preview_adapter import compute_derivative_id

LIB_ID = "lib_" + "a" * 32
GEN_ID = "g" * 64
TOKEN = "1" * 64
SRC_SHA = "2" * 64
WIN_FP = "w" * 64


def _jpeg_bytes(color: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (16, 10), color).save(buf, "JPEG")
    return buf.getvalue()


def _preview_entry(jpeg: bytes, *, pts: int = 1001, sample_id: str = "s0") -> tuple[str, dict]:
    render_sha = hashlib.sha256(jpeg).hexdigest()
    fields = dict(
        library_id=LIB_ID,
        generation_id=GEN_ID,
        source_revision_id="rev-1",
        source_sha256=SRC_SHA,
        stream_index=0,
        window_fingerprint=WIN_FP,
        sample_id=sample_id,
        pts=pts,
        timebase_num=1,
        timebase_den=30000,
        profile="CARD",
        render_sha256=render_sha,
    )
    deriv_id = compute_derivative_id(**fields)
    entry = dict(fields, derivative_id=deriv_id, rel_path=f"{deriv_id}.jpg")
    return deriv_id, entry


def _fake_index_objects() -> tuple[SimpleNamespace, SimpleNamespace, np.ndarray]:
    window = dict(
        window_fingerprint=WIN_FP,
        source_sha256=SRC_SHA,
        stream_index=0,
        timebase_num=1,
        timebase_den=30000,
        start_pts=0,
        end_pts_exclusive=30000,
        occurrence_bindings=[dict(occurrence_id="occ-1", source_revision_id="rev-1")],
    )
    manifest = SimpleNamespace(
        sha256=GEN_ID,
        coverage_state="COMPLETE",
        artifacts=[SimpleNamespace(relative_path=f"{LIB_ID}/artifact.bin")],
    )
    identity = SimpleNamespace(
        expected_coverage=[window],
        declared_inventory=[dict(occurrence_id="occ-1")],
        video_generation_id="vg-1",
        video_revision_id="vr-1",
        video_space_id="vs-1",
    )
    matrix = np.array([[1.0, 0.0]], dtype=np.float32)
    return manifest, identity, matrix


@dataclass(frozen=True)
class _SnapshotOptions:
    omit_from_seal: str | None = None
    extra_signed: str | None = None
    sequence: int = 2


def _write_snapshot(
    root: Path,
    key,
    options: _SnapshotOptions = _SnapshotOptions(),
) -> dict[str, object]:
    root.mkdir(parents=True, exist_ok=True)
    jpeg = _jpeg_bytes((20, 120, 210))
    deriv_id, entry = _preview_entry(jpeg)
    preview_rel = f"preview-cache/{LIB_ID}/{deriv_id}.jpg"
    manifest_rel = f"preview-cache/{LIB_ID}/manifest.json"
    files_to_write = {
        f"index/{LIB_ID}/current": TOKEN.encode("ascii"),
        f"index/{LIB_ID}/{TOKEN}": b'{"record":1}',
        f"index/{LIB_ID}/artifact.bin": b"artifact-payload",
        manifest_rel: json.dumps({deriv_id: entry}, sort_keys=True).encode("utf-8"),
        preview_rel: jpeg,
    }
    if options.extra_signed:
        files_to_write[options.extra_signed] = b"extra-payload"
    for rel, content in files_to_write.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    sealed_names = [n for n in files_to_write if n != options.omit_from_seal]
    ps.seal(root, key, LIB_ID, sealed_names, sequence=options.sequence)
    return dict(
        root=root,
        jpeg=jpeg,
        deriv_id=deriv_id,
        preview_rel=preview_rel,
        manifest_rel=manifest_rel,
    )


def _patch_inspect(monkeypatch) -> tuple[SimpleNamespace, SimpleNamespace, np.ndarray]:
    objects = _fake_index_objects()
    monkeypatch.setattr(ps, "inspect", lambda _root, _lib: objects)
    return objects


def test_verify_returns_handle_with_mapping_access(tmp_path, monkeypatch):
    _patch_inspect(monkeypatch)
    key = ps.new_key(tmp_path / "key")
    info = _write_snapshot(tmp_path / "snap", key)

    handle = ps.verify(info["root"], key.public_key())

    assert isinstance(handle, ps.VerifiedPortableSnapshot)
    assert handle.root == info["root"]
    assert handle.library == LIB_ID
    assert handle.sequence == 2
    assert handle["library"] == LIB_ID
    assert handle["sequence"] == 2
    assert handle.get("sequence") == 2
    assert handle.get("absent", "fallback") == "fallback"
    assert set(handle.keys()) == {"library", "sequence", "files"}
    assert "library" in handle
    assert info["preview_rel"] in handle["files"]


@pytest.mark.parametrize(
    "case",
    [
        {"omit_from_seal": f"preview-cache/{LIB_ID}/manifest.json"},
        {"omit_from_seal": "preview"},
        {"extra_signed": "unsigned/extra.bin"},
    ],
)
def test_verify_enforces_validate_reader_upfront(tmp_path, monkeypatch, case):
    _patch_inspect(monkeypatch)
    key = ps.new_key(tmp_path / "key")
    omit = case.get("omit_from_seal")
    if omit == "preview":
        deriv_id, _ = _preview_entry(_jpeg_bytes((20, 120, 210)))
        omit = f"preview-cache/{LIB_ID}/{deriv_id}.jpg"
    info = _write_snapshot(
        tmp_path / "snap",
        key,
        _SnapshotOptions(omit_from_seal=omit, extra_signed=case.get("extra_signed")),
    )
    with pytest.raises(ValueError, match="UNEXPECTED_PAYLOAD"):
        ps.verify(info["root"], key.public_key())


def test_read_member_rejects_unsigned_and_serves_cached_bytes(tmp_path, monkeypatch):
    _patch_inspect(monkeypatch)
    key = ps.new_key(tmp_path / "key")
    info = _write_snapshot(tmp_path / "snap", key)
    (info["root"] / "unsigned.txt").write_bytes(b"rogue")

    handle = ps.verify(info["root"], key.public_key())

    with pytest.raises(ValueError, match="UNEXPECTED_PAYLOAD"):
        handle.read_member("unsigned.txt")
    with pytest.raises(ValueError, match="MEMBER_LIMIT"):
        handle.read_member(info["preview_rel"], limit=4)

    preview_file = info["root"] / info["preview_rel"]
    preview_file.write_bytes(b"corrupted-after-verify")
    assert handle.read_member(info["preview_rel"]) == info["jpeg"]
    preview_file.unlink()
    assert handle.read_member(info["preview_rel"]) == info["jpeg"]


def test_uncached_member_fallback_verifies_digest_fail_closed(tmp_path, monkeypatch):
    _patch_inspect(monkeypatch)
    key = ps.new_key(tmp_path / "key")
    info = _write_snapshot(tmp_path / "snap", key)
    handle = ps.verify(info["root"], key.public_key())
    artifact_rel = f"index/{LIB_ID}/artifact.bin"
    handle._members.pop(artifact_rel, None)

    assert handle.read_member(artifact_rel) == b"artifact-payload"

    (info["root"] / artifact_rel).write_bytes(b"tampered-payload")
    with pytest.raises(ValueError, match="SNAPSHOT_DIGEST_MISMATCH"):
        handle.read_member(artifact_rel)


def test_portable_reader_search_reads_exclusively_through_handle(tmp_path, monkeypatch):
    _patch_inspect(monkeypatch)
    key = ps.new_key(tmp_path / "key")
    info = _write_snapshot(tmp_path / "snap", key)
    real_verify = ps.verify

    class _FakeClient:
        def __init__(self, *_a, **_kw):
            pass

        def close(self):
            pass

    monkeypatch.setattr("vip_fvs.personal_model_client.PersonalModelExecutionClient", _FakeClient)
    monkeypatch.setattr("vip_fvs.personal_production.production_release", lambda: SimpleNamespace())
    monkeypatch.setattr(pub, "_validate_search_profile", lambda _id, _c: None)
    monkeypatch.setattr(pub, "_similarities", lambda _m, _c, _q: np.array([0.9], dtype=np.float32))
    monkeypatch.setattr(
        pub,
        "_select_hits",
        lambda _r, _k, _m: ([dict(window_fingerprint=WIN_FP, occurrence_id="occ-1", score=0.9)], 1),
    )

    def _verify_then_forbid_raw_reads(root, public):
        handle = real_verify(root, public)
        monkeypatch.setattr(ps, "read", lambda *_a, **_kw: pytest.fail("raw ps.read called"))
        monkeypatch.setattr(
            ps, "preview_entries", lambda *_a, **_kw: pytest.fail("raw ps.preview_entries called")
        )
        return handle

    monkeypatch.setattr(ps, "verify", _verify_then_forbid_raw_reads)
    result = reader.search(info["root"], key.public_key(), "sunset", tmp_path / "model.sock")

    assert result["library"] == LIB_ID
    assert result["generation"] == GEN_ID
    assert result["hits"][0]["previews"] == [
        dict(pts=1001, profile="CARD", image=info["preview_rel"])
    ]


@pytest.mark.parametrize("mutation", ["overwrite", "delete"])
def test_portable_previews_render_immune_to_post_verify_toctou(tmp_path, monkeypatch, mutation):
    _patch_inspect(monkeypatch)
    key = ps.new_key(tmp_path / "key")
    info = _write_snapshot(tmp_path / "snap", key)
    real_verify = ps.verify

    def _verify_then_mutate(root, public):
        handle = real_verify(root, public)
        target = root / info["preview_rel"]
        if mutation == "overwrite":
            target.write_bytes(_jpeg_bytes((240, 10, 10)))
        else:
            target.unlink()
        monkeypatch.setattr(ps, "read", lambda *_a, **_kw: pytest.fail("second disk read"))
        monkeypatch.setattr(
            ps, "preview_entries", lambda *_a, **_kw: pytest.fail("raw preview_entries called")
        )
        return handle

    monkeypatch.setattr(ps, "verify", _verify_then_mutate)
    dest = tmp_path / f"rendered-{mutation}"
    count = previews.render(info["root"], key.public_key(), "occ-1", 0, dest)

    assert count == 1
    assert (dest / "01.jpg").read_bytes() == info["jpeg"]


def test_portable_callers_compatible_with_verified_handle(tmp_path, monkeypatch):
    _patch_inspect(monkeypatch)
    key = ps.new_key(tmp_path / "key")
    public = key.public_key()
    info = _write_snapshot(tmp_path / "snap", key)

    reader_dir = tmp_path / "store"
    store.pair(reader_dir, public, LIB_ID)
    active = store.activate(reader_dir, info["root"])
    assert store.current(reader_dir)[0] == active

    archive = exchange.pack(info["root"], public, tmp_path)
    unpacked = tmp_path / "unpacked"
    summary = exchange.unpack(archive, public, unpacked)
    assert summary["library"] == LIB_ID

    vault_dir = tmp_path / "vault"
    vault.create(vault_dir, LIB_ID, public)
    monkeypatch.setattr(
        ps,
        "export_snapshot",
        lambda _s, _l, dst, k, *, sequence: _write_snapshot(
            dst, k, _SnapshotOptions(sequence=sequence)
        ),
    )
    seq = vault.save(vault_dir, tmp_path / "state", key)
    extracted = vault.extract(vault_dir, public, seq, tmp_path / "extracted")
    assert extracted["library"] == LIB_ID

    workspace = tmp_path / "workspace"
    workspace.mkdir()
    alias = catalog.register(workspace, info["root"], public, "Portable Demo", search=True)
    opened = catalog.open_reader(workspace, alias, mcp=True)
    assert (opened / info["preview_rel"]).read_bytes() == info["jpeg"]


def test_search_and_render_reject_unsigned_preview_fail_closed(tmp_path, monkeypatch):
    _patch_inspect(monkeypatch)
    key = ps.new_key(tmp_path / "key")
    deriv_id, _ = _preview_entry(_jpeg_bytes((20, 120, 210)))
    omit = f"preview-cache/{LIB_ID}/{deriv_id}.jpg"
    info = _write_snapshot(tmp_path / "snap", key, _SnapshotOptions(omit_from_seal=omit))

    with pytest.raises(ValueError, match="UNEXPECTED_PAYLOAD"):
        reader.search(info["root"], key.public_key(), "sunset", tmp_path / "model.sock")
    with pytest.raises(ValueError, match="UNEXPECTED_PAYLOAD"):
        previews.render(info["root"], key.public_key(), "occ-1", 0, tmp_path / "out")
