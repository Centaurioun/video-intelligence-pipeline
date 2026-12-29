from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace

from PIL import Image
import pytest

from gate0.canonical_json import canonical_bytes
from test_media_presentation import _fixture
from test_ordinary_v2_build import _prepared_workload_mapping


def _make_png_bytes(size: tuple[int, int] = (8, 6)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=(42, 80, 120)).save(buf, format="PNG")
    return buf.getvalue()


def _make_jpeg_bytes(size: tuple[int, int] = (8, 6)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=(42, 80, 120)).save(buf, format="JPEG", quality=88)
    return buf.getvalue()


def _build_multi_frame_mapping(payload: bytes, frame_count: int) -> dict[str, object]:
    from persistent_local_index.video_persistence import temporal_binding_sha256
    from vip_fvs.eg2_runtime import (
        OrderedVideoFrame,
        OrderedVideoWindow,
        ordered_video_window_fingerprint,
    )

    mapping = _prepared_workload_mapping(window_start_pts=0, frame_artifact_bytes=payload)
    end_pts = frame_count * 10 + 10
    win_row = mapping["windows"][0]
    win_row["window"]["end_pts_exclusive"] = end_pts
    base_frame = win_row["frames"][0]
    frame_dicts = [
        dict(base_frame, frame_id=f"frame-{idx}", pts=idx * 10, artifact_locator="frames/frame-0.png")
        for idx in range(frame_count)
    ]
    win_row["frames"] = frame_dicts
    ordered_frames = tuple(
        OrderedVideoFrame(f["frame_id"], f["pts"], f["artifact_sha256"], payload)
        for f in frame_dicts
    )
    win_obj = OrderedVideoWindow(**win_row["window"], frames=ordered_frames)
    win_fp = ordered_video_window_fingerprint(win_obj)
    win_row["window_fingerprint"] = win_fp
    expected_cov = mapping["video_build_spec"]["expected_coverage"][0]
    expected_cov["end_pts_exclusive"] = end_pts
    expected_cov["window_fingerprint"] = win_fp
    binding = dict(expected_cov["occurrence_bindings"][0])
    binding["temporal_binding_sha256"] = temporal_binding_sha256(
        window_fingerprint=win_fp,
        occurrence_id=binding["occurrence_id"],
        source_revision_id=binding["source_revision_id"],
        source_sha256=expected_cov["source_sha256"],
        authorization_ref=binding["authorization_ref"],
        stream_index=expected_cov["stream_index"],
        start_pts=expected_cov["start_pts"],
        end_pts_exclusive=end_pts,
        timebase_num=expected_cov["timebase_num"],
        timebase_den=expected_cov["timebase_den"],
    )
    expected_cov["occurrence_bindings"] = [binding]
    mapping["occurrence_bindings"] = [binding]
    return mapping


def _build_catalog_manifest(tmp_path: Path, workload: object):
    from vip_fvs.reels_contracts import MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    from vip_fvs.source_adapter import (
        MultiSourceManifest,
        SourceManifestEntry,
        _canonical_manifest_bytes,
        _manifest_body,
    )

    inv = workload.manifest["declared_inventory"][0]
    src = workload.manifest["source_identity"]
    win = workload.manifest["windows"][0]["window"]
    entry = SourceManifestEntry(
        revision_id=src["source_revision_id"],
        content_id="synthetic-content",
        source_path=tmp_path / "synthetic-source.mp4",
        source_sha256=src["source_sha256"],
        selected_stream_index=win["stream_index"],
        selection_source="SYNTHETIC_FIXTURE",
        inventory_digest="a" * 64,
        policy_decision_ref="synthetic-policy",
        custody_state="SYNTHETIC",
        occurrence_id=inv["occurrence_id"],
        occurrence_identity_state="VERIFIED",
    )
    body = _manifest_body((entry,), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA)
    return MultiSourceManifest(
        (entry,),
        hashlib.sha256(_canonical_manifest_bytes(body)).hexdigest(),
        schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    )


def _build_multi_frame_service(tmp_path: Path, frame_count: int):
    from vip_fvs.media_presentation import (
        _issue_synthetic_fixture_authority_for_test,
        load_media_presentation,
    )
    from vip_fvs.ordinary_v2_build import (
        load_ordinary_v2_prepared_workload,
        ordinary_v2_pts_timebase_sha256,
    )

    payload = _make_png_bytes()
    mapping = _build_multi_frame_mapping(payload, frame_count)
    raw = canonical_bytes(mapping)
    pts_digest = ordinary_v2_pts_timebase_sha256(mapping)
    workload = load_ordinary_v2_prepared_workload(
        raw,
        expected_workload_sha256=hashlib.sha256(raw).hexdigest(),
        expected_pts_timebase_evidence_sha256=pts_digest,
    )
    manifest = _build_catalog_manifest(tmp_path, workload)
    prepared_root = tmp_path / "prepared"
    (prepared_root / "frames").mkdir(parents=True)
    (prepared_root / "frames/frame-0.png").write_bytes(payload)
    cache_root = tmp_path / "derivatives"
    cache_root.mkdir()
    authority = _issue_synthetic_fixture_authority_for_test(
        workload=workload,
        catalog_manifest=manifest,
        prepared_artifact_root=prepared_root,
        derivative_cache_root=cache_root,
    )
    config = {
        "schema_id": "vip-ui04-media-presentation-config.v1",
        "prepared_artifact_root": str(prepared_root),
        "derivative_cache_root": str(cache_root),
        "workload_raw_b64": base64.b64encode(raw).decode("ascii"),
        "expected_workload_sha256": workload.sha256,
        "expected_pts_timebase_evidence_sha256": pts_digest,
        "startup_identity_sha256": authority.startup_identity_sha256,
        "completion_sha256": authority.completion_sha256,
        "terminal_record_sha256": authority.terminal_record_sha256,
        "evidence_domain": authority.evidence_domain,
        "allowed_profiles": list(authority.profiles),
        "expires_at": authority.expires_at,
    }
    config_raw = canonical_bytes(config)
    service = load_media_presentation(
        config_raw,
        expected_sha256=hashlib.sha256(config_raw).hexdigest(),
        authority=authority,
    )
    return service, payload, cache_root


def _build_bulk_row(
    authority: object,
    frame_info: tuple[str, str, str],
    profile: str,
    jpeg_info: tuple[bytes, str],
) -> tuple[tuple[object, ...], str, str]:
    from vip_fvs._media_catalog_sqlite import compute_row_seal

    window_fp, frame_id, parent = frame_info
    jpeg_raw, jpeg_sha = jpeg_info
    render = {"mime": "image/jpeg", "width": 8, "height": 6, "artifact_sha256": jpeg_sha}
    identity = {
        "source": authority.source_key.to_dict(),
        "window": window_fp,
        "sample_id": frame_id,
        "parent_commitment_sha256": parent,
        "profile": profile,
        "render": render,
    }
    derivative_id = hashlib.sha256(canonical_bytes(identity)).hexdigest()
    entry = {
        **identity,
        "mime": "image/jpeg",
        "width": 8,
        "height": 6,
        "byte_length": len(jpeg_raw),
        "artifact_sha256": jpeg_sha,
        "relative_path": f"{derivative_id}.jpg",
        "evidence_domain": authority.evidence_domain,
        "expires_at": authority.expires_at,
    }
    seal = compute_row_seal(derivative_id, entry)
    row = (
        derivative_id, window_fp, frame_id, parent, profile,
        sqlite3.Binary(canonical_bytes(entry)), seal,
    )
    return row, derivative_id, seal


def _populate_bulk_derivatives(service, cache_root: Path, frame_count: int) -> str:
    from vip_fvs._media_catalog_sqlite import (
        _open_rw_connection,
        _xor_hex_digests,
        compute_head_seal,
    )
    from vip_fvs.media_presentation import _frame_index_for_authority

    authority = service.authority
    jpeg_raw = _make_jpeg_bytes()
    jpeg_info = (jpeg_raw, hashlib.sha256(jpeg_raw).hexdigest())
    frame_index = _frame_index_for_authority(authority)
    rows: list[tuple[object, ...]] = []
    running_xor = "00" * 32
    target_id = ""
    for idx in range(frame_count):
        frame_id = f"frame-{idx}"
        win_row, _frame, parent = frame_index[frame_id]
        frame_info = (win_row["window_fingerprint"], frame_id, parent)
        for profile in ("CARD", "SELECTED"):
            row, derivative_id, seal = _build_bulk_row(authority, frame_info, profile, jpeg_info)
            running_xor = _xor_hex_digests(running_xor, seal)
            rows.append(row)
            target_id = derivative_id
    (cache_root / f"{target_id}.jpg").write_bytes(jpeg_raw)
    conn = _open_rw_connection(authority)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.executemany(
            """INSERT INTO derivatives (
                derivative_id, window, sample_id, parent_commitment_sha256,
                profile, entry_json, row_seal_sha256
            ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
            rows,
        )
        head_seal = compute_head_seal(len(rows), running_xor)
        conn.executemany(
            "UPDATE catalog_meta SET value = ? WHERE key = ?",
            (
                (str(len(rows)), "entry_count"),
                (running_xor, "row_seals_xor_sha256"),
                (head_seal, "catalog_head_seal_sha256"),
            ),
        )
        conn.execute("COMMIT")
    finally:
        conn.close()
    return target_id


def _bridge_media_image(server, scope: dict[str, object], derivative_id: str) -> dict[str, object]:
    payload = json.dumps({
        "protocol_version": 1,
        "request_id": "img-1",
        "operation": "media_image",
        "arguments": {"scope": scope, "derivative_id": derivative_id},
    }, separators=(",", ":")).encode()
    return json.loads(server.handle_line(payload))


def test_scale_4000_derivatives_uses_indexed_point_lookup_without_full_scan(tmp_path, monkeypatch):
    from vip_fvs import _media_catalog_sqlite
    from vip_fvs.bridge import BridgeServer

    service, _payload, cache_root = _build_multi_frame_service(tmp_path, frame_count=2_000)
    target_id = _populate_bulk_derivatives(service, cache_root, frame_count=2_000)
    with sqlite3.connect(cache_root / "catalog.sqlite3") as conn:
        assert conn.execute("SELECT COUNT(*) FROM derivatives").fetchone()[0] == 4_000
        plan = conn.execute(
            "EXPLAIN QUERY PLAN SELECT entry_json FROM derivatives WHERE derivative_id = ?",
            (target_id,),
        ).fetchall()
        assert any("INDEX" in str(step) for step in plan)
    monkeypatch.setattr(
        _media_catalog_sqlite,
        "load_all_catalog_entries",
        lambda *_a, **_k: pytest.fail("full catalog scan invoked during media_image"),
    )
    server = BridgeServer(SimpleNamespace(), media_presentation_service=service)
    try:
        response = _bridge_media_image(server, service.default_scope.to_dict(), target_id)
        assert response["status"] == "OK"
        result = response["result"]
        assert result["sample"]["derivative_id"] == target_id
        assert base64.b64decode(result["image_bytes_base64"])[:2] == b"\xff\xd8"
    finally:
        server.close()
    assert _media_catalog_sqlite._RO_POOL.open_connection_count(id(service.authority)) == 0


def _read_loop(service, derivative_id: str, count: int) -> int:
    for _ in range(count):
        delivered = service.image_by_derivative_id(service.default_scope, derivative_id)
        assert delivered["image_bytes"][:2] == b"\xff\xd8"
    return count


def _write_loop(service, payload: bytes, count: int) -> int:
    for idx in range(1, count):
        service.publish_derivative(f"frame-{idx}", "CARD", payload)
    return count - 1


def test_wal_concurrent_readers_and_writer_with_clean_pool_close(tmp_path):
    from vip_fvs._media_catalog_sqlite import _RO_POOL

    service, payload, _cache_root = _build_multi_frame_service(tmp_path, frame_count=12)
    initial_id = service.publish_derivative("frame-0", "CARD", payload)
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = [pool.submit(_read_loop, service, initial_id, 25) for _ in range(4)]
        futures.append(pool.submit(_write_loop, service, payload, 12))
        results = [fut.result() for fut in futures]
    assert results == [25, 25, 25, 25, 11]
    assert _RO_POOL.open_connection_count(id(service.authority)) >= 1
    service.close()
    assert _RO_POOL.open_connection_count(id(service.authority)) == 0


def test_read_derivative_skips_decode_slot_and_full_pixel_decode(tmp_path, monkeypatch):
    from vip_fvs.media_derivatives import read_derivative

    service, authority, _, _, payload, *_ = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    acquired = 0
    while authority.decode_semaphore.acquire(blocking=False):
        acquired += 1
    monkeypatch.setattr(
        Image.Image,
        "load",
        lambda *_a, **_k: pytest.fail("full pixel decode invoked during read_derivative"),
    )
    try:
        raw = read_derivative(authority, derivative_id, service.default_scope)
        assert raw[:2] == b"\xff\xd8" and raw[-2:] == b"\xff\xd9"
    finally:
        for _ in range(acquired):
            authority.decode_semaphore.release()
        service.close()


@pytest.mark.parametrize("tamper_sql", [
    "UPDATE derivatives SET row_seal_sha256 = '0000000000000000000000000000000000000000000000000000000000000000'",
    "UPDATE derivatives SET entry_json = X'7b7d'",
    "UPDATE catalog_meta SET value = '999' WHERE key = 'entry_count'",
    "UPDATE catalog_meta SET value = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' WHERE key = 'catalog_head_seal_sha256'",
    "ALTER TABLE derivatives ADD COLUMN extra_col TEXT DEFAULT ''",
])
def test_sqlite_tamper_and_schema_drift_fail_closed(tmp_path, tamper_sql):
    from vip_fvs.media_derivatives import DerivativeDenied

    service, _, _, _, payload, _, cache_root = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    with sqlite3.connect(cache_root / "catalog.sqlite3") as conn:
        conn.execute(tamper_sql)
        conn.commit()
    with pytest.raises(DerivativeDenied, match="MEDIA_CATALOG_INVALID"):
        service.image_by_derivative_id(service.default_scope, derivative_id)
    service.close()


@pytest.mark.parametrize("sidecar_name", ["catalog.sqlite3", "catalog.sqlite3-wal", "catalog.sqlite3-shm"])
def test_symlinked_sqlite_files_rejected_fail_closed(tmp_path, sidecar_name):
    from vip_fvs.media_derivatives import DerivativeDenied

    service, _, _, _, payload, _, cache_root = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    service.close()
    target = tmp_path / "external-file"
    target.write_bytes(b"external")
    sidecar = cache_root / sidecar_name
    if sidecar.exists() or sidecar.is_symlink():
        sidecar.unlink()
    sidecar.symlink_to(target)
    with pytest.raises(DerivativeDenied, match="MEDIA_CATALOG_INVALID"):
        service.image_by_derivative_id(service.default_scope, derivative_id)


def test_tampered_jpeg_bytes_and_headers_fail_closed(tmp_path):
    from vip_fvs.media_derivatives import DerivativeDenied, _verify_jpeg_header, read_derivative

    service, authority, _, _, payload, _, cache_root = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    jpg_path = cache_root / f"{derivative_id}.jpg"
    original = jpg_path.read_bytes()
    jpg_path.write_bytes(original[:-2] + b"\x00\x00")
    with pytest.raises(DerivativeDenied, match="MEDIA_DERIVATIVE_DIGEST_MISMATCH"):
        read_derivative(authority, derivative_id, service.default_scope)
    fake_entry = {"mime": "image/jpeg", "width": 8, "height": 6, "profile": "CARD"}
    with pytest.raises(DerivativeDenied, match="MEDIA_DERIVATIVE_METADATA_MISMATCH"):
        _verify_jpeg_header(original[:-2] + b"\x00\x00", fake_entry, authority)
    with pytest.raises(DerivativeDenied, match="MEDIA_DERIVATIVE_METADATA_MISMATCH"):
        _verify_jpeg_header(b"\x00\x00" + original[2:], fake_entry, authority)
    service.close()


def test_unique_rendition_index_enforces_ambiguity_structurally(tmp_path):
    from vip_fvs._media_catalog_sqlite import upsert_catalog_entry

    service, authority, _, _, payload, _, _ = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    catalog = json.loads(service.catalog_bytes())
    entry = dict(catalog["entries"][derivative_id])
    other_id = "f" * 64 if derivative_id != "f" * 64 else "e" * 64
    with pytest.raises(sqlite3.IntegrityError):
        upsert_catalog_entry(authority, other_id, entry)
    service.close()


def test_expired_authority_evicts_pooled_read_connections(tmp_path, monkeypatch):
    from vip_fvs import media_presentation
    from vip_fvs._media_catalog_sqlite import _RO_POOL

    service, authority, _, _, payload, *_ = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    service.image_by_derivative_id(service.default_scope, derivative_id)
    assert _RO_POOL.open_connection_count(id(authority)) >= 1
    monkeypatch.setattr(media_presentation.time, "time", lambda: authority.expires_at + 1.0)
    with pytest.raises(media_presentation.MediaPresentationDenied, match="MEDIA_AUTHORITY_EXPIRED"):
        service.image_by_derivative_id(service.default_scope, derivative_id)
    assert _RO_POOL.open_connection_count(id(authority)) == 0
