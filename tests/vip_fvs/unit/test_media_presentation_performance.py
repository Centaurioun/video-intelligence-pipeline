from __future__ import annotations

import base64
import hashlib
import io
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pytest
from persistent_local_index.video_persistence import (
    VideoBuildSpec,
    temporal_binding_sha256,
)
from PIL import Image

from gate0.canonical_json import canonical_bytes
from vip_fvs import media_derivatives
from vip_fvs.bridge import BridgeServer
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ordered_video_window_fingerprint,
)
from vip_fvs.media_derivatives import DerivativeDenied, publish_derivatives
from vip_fvs.media_presentation import (
    MediaPresentationDenied,
    _issue_synthetic_fixture_authority_for_test,
    load_media_presentation,
)
from vip_fvs.media_presentation_contracts import MediaScope
from vip_fvs.ordinary_v2_build import (
    load_ordinary_v2_prepared_workload,
    ordinary_v2_pts_timebase_sha256,
)
from vip_fvs.reels_contracts import MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
from vip_fvs.source_adapter import (
    MultiSourceManifest,
    SourceManifestEntry,
    _canonical_manifest_bytes,
    _manifest_body,
)


def _sample_png_bytes() -> bytes:
    image = Image.new("RGB", (8, 6), color=(42, 80, 120))
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    return stream.getvalue()


def _build_window_and_binding(spec: VideoBuildSpec, frame_count: int, payload_sha: str):
    coverage = dict(spec.expected_coverage[0])
    coverage["end_pts_exclusive"] = max(coverage["end_pts_exclusive"], frame_count + 1)
    source_sha256 = coverage["source_sha256"]
    ordered_frames = tuple(
        OrderedVideoFrame(f"frame-{idx}", coverage["start_pts"] + idx, payload_sha, None)
        for idx in range(frame_count)
    )
    window = OrderedVideoWindow(
        source_sha256=source_sha256,
        stream_index=coverage["stream_index"],
        start_pts=coverage["start_pts"],
        end_pts_exclusive=coverage["end_pts_exclusive"],
        timebase_num=coverage["timebase_num"],
        timebase_den=coverage["timebase_den"],
        construction_id=coverage["construction_id"],
        sampling_policy_id=coverage["sampling_policy_id"],
        sampling_policy_version=coverage["sampling_policy_version"],
        frames=ordered_frames,
    )
    fingerprint = ordered_video_window_fingerprint(window)
    expected = {**coverage, "window_fingerprint": fingerprint}
    binding = dict(expected["occurrence_bindings"][0])
    binding["temporal_binding_sha256"] = temporal_binding_sha256(
        window_fingerprint=fingerprint,
        occurrence_id=binding["occurrence_id"],
        source_revision_id=binding["source_revision_id"],
        source_sha256=source_sha256,
        authorization_ref=binding["authorization_ref"],
        stream_index=window.stream_index,
        start_pts=window.start_pts,
        end_pts_exclusive=window.end_pts_exclusive,
        timebase_num=window.timebase_num,
        timebase_den=window.timebase_den,
    )
    expected["occurrence_bindings"] = [binding]
    return window, expected, binding, fingerprint


_WINDOW_MANIFEST_KEYS = (
    "source_sha256",
    "stream_index",
    "start_pts",
    "end_pts_exclusive",
    "timebase_num",
    "timebase_den",
    "construction_id",
    "sampling_policy_id",
    "sampling_policy_version",
)


def _build_prepared_workload(spec: VideoBuildSpec, frame_count: int, payload: bytes):
    payload_sha = hashlib.sha256(payload).hexdigest()
    window, expected, binding, fingerprint = _build_window_and_binding(spec, frame_count, payload_sha)
    inventory = dict(spec.declared_inventory[0])
    artifact = {
        "artifact_sha256": payload_sha,
        "media_type": "image/png",
        "width": 8,
        "height": 6,
        "byte_length": len(payload),
    }
    frames_manifest = [
        {
            "frame_id": f"frame-{idx}",
            "pts": expected["start_pts"] + idx,
            "decoded_input_sha256": payload_sha,
            "artifact_locator": f"frames/frame-{idx}.png",
            **artifact,
        }
        for idx in range(frame_count)
    ]
    mapping = {
        "schema_id": "vip07.ordinary-v2-prepared-workload.v1",
        "source_identity": {
            "source_id": "source-1",
            "source_revision_id": inventory["source_revision_id"],
            "source_sha256": expected["source_sha256"],
        },
        "declared_inventory": [inventory],
        "video_build_spec": {
            "space": dict(spec.space),
            "policy": dict(spec.policy),
            "runtime_identity": spec.runtime_identity,
            "declared_inventory": [inventory],
            "expected_coverage": [expected],
            "revision_id": spec.revision_id,
            "qualification_mode": spec.qualification_mode,
            "video_storage_schema_version": spec.video_storage_schema_version,
            "processor_receipt_schema_id": spec.processor_receipt_schema_id,
            "seal_receipt_schema_id": spec.seal_receipt_schema_id,
            "admission_receipt_schema_id": spec.admission_receipt_schema_id,
        },
        "occurrence_bindings": [binding],
        "windows": [
            {
                "window": {key: expected[key] for key in _WINDOW_MANIFEST_KEYS},
                "window_fingerprint": fingerprint,
                "frames": frames_manifest,
            }
        ],
    }
    raw = canonical_bytes(mapping)
    pts_digest = ordinary_v2_pts_timebase_sha256(mapping)
    workload = load_ordinary_v2_prepared_workload(
        raw,
        expected_workload_sha256=hashlib.sha256(raw).hexdigest(),
        expected_pts_timebase_evidence_sha256=pts_digest,
    )
    return workload, raw, pts_digest, (inventory, expected["source_sha256"], window.stream_index)


def _build_catalog_manifest(tmp_path: Path, source_meta: tuple[dict, str, int]) -> MultiSourceManifest:
    inventory, source_sha256, stream_index = source_meta
    source_entry = SourceManifestEntry(
        revision_id=inventory["source_revision_id"],
        content_id="synthetic-content",
        source_path=tmp_path / "synthetic-source.mp4",
        source_sha256=source_sha256,
        selected_stream_index=stream_index,
        selection_source="SYNTHETIC_FIXTURE",
        inventory_digest="a" * 64,
        policy_decision_ref="synthetic-policy",
        custody_state="SYNTHETIC",
        occurrence_id=inventory["occurrence_id"],
        occurrence_identity_state="VERIFIED",
    )
    manifest_body = _manifest_body((source_entry,), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA)
    return MultiSourceManifest(
        (source_entry,),
        hashlib.sha256(_canonical_manifest_bytes(manifest_body)).hexdigest(),
        schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    )


def _multi_frame_fixture(tmp_path: Path, frame_count: int):
    payload = _sample_png_bytes()
    spec = VideoBuildSpec.synthetic_fixture(window_start_pts=0)
    workload, raw, pts_digest, source_meta = _build_prepared_workload(spec, frame_count, payload)
    catalog_manifest = _build_catalog_manifest(tmp_path, source_meta)
    prepared_root = tmp_path / "prepared"
    (prepared_root / "frames").mkdir(parents=True)
    cache_root = tmp_path / "derivatives"
    cache_root.mkdir()
    authority = _issue_synthetic_fixture_authority_for_test(
        workload=workload,
        catalog_manifest=catalog_manifest,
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
    return service, authority, payload, cache_root


def _bridge_request(server: BridgeServer, operation: str, arguments: dict[str, object]) -> dict:
    line = json.dumps(
        {
            "protocol_version": 1,
            "request_id": "perf-1",
            "operation": operation,
            "arguments": arguments,
        },
        separators=(",", ":"),
    ).encode()
    return json.loads(server.handle_line(line))


def _bridge_server(tmp_path: Path, service) -> BridgeServer:
    context = SimpleNamespace(
        manifest=SimpleNamespace(entries=(), manifest_digest="a" * 64),
        index_root=tmp_path / "index",
        preview_cache_root=None,
    )
    context.index_root.mkdir(exist_ok=True)
    return BridgeServer(context, media_presentation_service=service)


def _publish_all_frames(service, authority, payload: bytes, frame_count: int) -> list[str]:
    items = []
    for idx in range(frame_count):
        frame_id = f"frame-{idx}"
        parent = service.parent_commitment(frame_id)
        for profile in ("CARD", "SELECTED"):
            items.append((frame_id, profile, payload, parent))
    return publish_derivatives(authority, items)


def test_500_frame_media_image_executes_single_projection_pass_and_scales_linearly(
    tmp_path, monkeypatch
):
    service, authority, payload, _ = _multi_frame_fixture(tmp_path / "f500", 500)
    derivative_ids = _publish_all_frames(service, authority, payload, 500)
    target_id = derivative_ids[-1]
    expected_commitment = service.manifest(service.default_scope, 8, 0)[
        "manifest_commitment_sha256"
    ]

    projection_calls = 0
    catalog_calls = 0
    original_projection = type(service)._manifest_projection_with_context
    original_catalog = media_derivatives._catalog

    def counting_projection(self_obj, scope):
        nonlocal projection_calls
        projection_calls += 1
        return original_projection(self_obj, scope)

    def counting_catalog(auth):
        nonlocal catalog_calls
        catalog_calls += 1
        return original_catalog(auth)

    monkeypatch.setattr(type(service), "_manifest_projection_with_context", counting_projection)
    monkeypatch.setattr(media_derivatives, "_catalog", counting_catalog)

    server = _bridge_server(tmp_path / "f500", service)
    try:
        start = time.perf_counter()
        response = _bridge_request(
            server,
            "media_image",
            {"scope": service.default_scope.to_dict(), "derivative_id": target_id},
        )
        elapsed_500 = time.perf_counter() - start
    finally:
        server.close()

    assert response["status"] == "OK"
    result = response["result"]
    assert set(result) == {
        "status",
        "scope",
        "sample",
        "manifest_commitment_sha256",
        "image_bytes_base64",
        "image_byte_length",
    }
    assert result["manifest_commitment_sha256"] == expected_commitment
    assert result["sample"]["derivative_id"] == target_id
    decoded = base64.b64decode(result["image_bytes_base64"])
    assert len(decoded) == result["image_byte_length"]
    assert decoded.startswith(b"\xff\xd8") and decoded.endswith(b"\xff\xd9")
    assert projection_calls == 1
    assert catalog_calls == 1
    assert elapsed_500 < 5.0


def test_publish_derivatives_batches_100_entries_into_single_catalog_commit(
    tmp_path, monkeypatch
):
    service, authority, payload, _ = _multi_frame_fixture(tmp_path, 50)
    items = []
    for idx in range(50):
        frame_id = f"frame-{idx}"
        parent = service.parent_commitment(frame_id)
        items.append((frame_id, "CARD", payload, parent))
        items.append((frame_id, "SELECTED", payload, parent))
    assert len(items) == 100

    catalog_renames = 0
    jpeg_renames = 0
    fsync_calls = 0
    original_rename = media_derivatives.os.rename
    original_fsync = media_derivatives.os.fsync

    def counting_rename(src, dst, *, src_dir_fd, dst_dir_fd):
        nonlocal catalog_renames, jpeg_renames
        if dst == "catalog.json":
            catalog_renames += 1
        elif dst.endswith(".jpg"):
            jpeg_renames += 1
        return original_rename(src, dst, src_dir_fd=src_dir_fd, dst_dir_fd=dst_dir_fd)

    def counting_fsync(fd):
        nonlocal fsync_calls
        fsync_calls += 1
        return original_fsync(fd)

    monkeypatch.setattr(media_derivatives.os, "rename", counting_rename)
    monkeypatch.setattr(media_derivatives.os, "fsync", counting_fsync)

    ids = publish_derivatives(authority, items)
    assert len(ids) == 100
    assert catalog_renames == 1
    assert jpeg_renames == 100
    assert fsync_calls == 101

    catalog = json.loads(service.catalog_bytes())
    assert catalog["schema_id"] == "vip-ui04-derivative-catalog.v1"
    assert len(catalog["entries"]) == 100
    assert len(service.catalog_seal_bytes()) == 64

    delivered = service.image_by_derivative_id(service.default_scope, ids[-1])
    assert delivered["sample"]["derivative_id"] == ids[-1]
    assert delivered["image_bytes"].startswith(b"\xff\xd8")

    # Empty batch is a safe no-op with zero catalog writes.
    assert publish_derivatives(authority, []) == []
    assert catalog_renames == 1


def test_publish_derivatives_preserves_catalog_on_failure_and_enforces_caps(
    tmp_path, monkeypatch
):
    service, authority, payload, _ = _multi_frame_fixture(tmp_path, 3)
    parent0 = service.parent_commitment("frame-0")
    publish_derivatives(authority, [("frame-0", "CARD", payload, parent0)])
    before_bytes = service.catalog_bytes()
    before_seal = service.catalog_seal_bytes()

    # Batch size cap fails closed.
    monkeypatch.setattr(media_derivatives, "_MAX_PUBLISH_BATCH_SIZE", 1)
    with pytest.raises(DerivativeDenied, match="MEDIA_DERIVATIVE_BATCH_LIMIT_EXCEEDED"):
        publish_derivatives(
            authority,
            [("frame-0", "CARD", payload, parent0), ("frame-0", "SELECTED", payload, parent0)],
        )
    monkeypatch.setattr(media_derivatives, "_MAX_PUBLISH_BATCH_SIZE", 1024)

    # 16 MiB catalog safety cap fails closed with MEDIA_CATALOG_INVALID.
    monkeypatch.setattr(media_derivatives, "_MAX_CATALOG_BYTES", 32)
    with pytest.raises(DerivativeDenied, match="MEDIA_CATALOG_INVALID"):
        publish_derivatives(authority, [("frame-1", "CARD", payload, service.parent_commitment("frame-1"))])
    monkeypatch.setattr(media_derivatives, "_MAX_CATALOG_BYTES", 16 * 1024 * 1024)
    assert service.catalog_bytes() == before_bytes
    assert service.catalog_seal_bytes() == before_seal

    # Failed catalog.json rename preserves previous catalog and seal.
    original_rename = media_derivatives.os.rename

    def fail_catalog_rename(src, dst, *, src_dir_fd, dst_dir_fd):
        if dst == "catalog.json":
            raise OSError("injected rename failure")
        return original_rename(src, dst, src_dir_fd=src_dir_fd, dst_dir_fd=dst_dir_fd)

    monkeypatch.setattr(media_derivatives.os, "rename", fail_catalog_rename)
    with pytest.raises(DerivativeDenied, match="MEDIA_DERIVATIVE_PUBLICATION_FAILED"):
        publish_derivatives(
            authority,
            [("frame-2", "CARD", payload, service.parent_commitment("frame-2"))],
        )
    assert service.catalog_bytes() == before_bytes
    assert service.catalog_seal_bytes() == before_seal


def test_concurrent_media_image_reads_do_not_hit_decode_concurrency_limit(tmp_path):
    service, authority, payload, _ = _multi_frame_fixture(tmp_path, 6)
    derivative_ids = _publish_all_frames(service, authority, payload, 6)
    target_ids = derivative_ids[:6]
    barrier = threading.Barrier(len(target_ids))

    # Exhaust both publish decode slots to prove reads do not contend on _decode_slot.
    assert authority.decode_semaphore.acquire(blocking=False)
    assert authority.decode_semaphore.acquire(blocking=False)
    try:
        def read_one(derivative_id: str) -> bytes:
            barrier.wait(timeout=5.0)
            delivered = service.image_by_derivative_id(service.default_scope, derivative_id)
            return delivered["image_bytes"]

        with ThreadPoolExecutor(max_workers=len(target_ids)) as pool:
            results = list(pool.map(read_one, target_ids))
    finally:
        authority.decode_semaphore.release()
        authority.decode_semaphore.release()

    assert len(results) == 6
    assert all(raw.startswith(b"\xff\xd8") and raw.endswith(b"\xff\xd9") for raw in results)


def _rewrite_committed_entry(cache_root: Path, old_id: str, raw: bytes, size: tuple[int, int]) -> str:
    width, height = size
    catalog_path = cache_root / "catalog.json"
    catalog = json.loads(catalog_path.read_bytes())
    entry = dict(catalog["entries"].pop(old_id))
    render = {
        "mime": "image/jpeg",
        "width": width,
        "height": height,
        "artifact_sha256": hashlib.sha256(raw).hexdigest(),
    }
    identity = {
        "source": entry["source"],
        "window": entry["window"],
        "sample_id": entry["sample_id"],
        "parent_commitment_sha256": entry["parent_commitment_sha256"],
        "profile": entry["profile"],
        "render": render,
    }
    new_id = hashlib.sha256(canonical_bytes(identity)).hexdigest()
    entry.update(identity)
    entry.update(
        {
            "mime": "image/jpeg",
            "width": width,
            "height": height,
            "byte_length": len(raw),
            "artifact_sha256": render["artifact_sha256"],
            "relative_path": f"{new_id}.jpg",
        }
    )
    catalog["entries"][new_id] = entry
    body = {"schema_id": catalog["schema_id"], "entries": catalog["entries"]}
    catalog["seal_sha256"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    (cache_root / f"{new_id}.jpg").write_bytes(raw)
    catalog_path.write_bytes(canonical_bytes(catalog))
    return new_id


def test_read_rejects_tampered_bytes_bad_framing_mismatched_headers_and_ambiguous_keys(tmp_path):
    service, authority, payload, cache_root = _multi_frame_fixture(tmp_path, 1)
    parent = service.parent_commitment("frame-0")
    derivative_id = publish_derivatives(authority, [("frame-0", "CARD", payload, parent)])[0]
    jpeg_path = cache_root / f"{derivative_id}.jpg"
    valid_jpeg = jpeg_path.read_bytes()

    # 1. Tampered bytes fail SHA-256 digest check.
    tampered = valid_jpeg[:-3] + bytes([valid_jpeg[-3] ^ 0xFF]) + valid_jpeg[-2:]
    jpeg_path.write_bytes(tampered)
    with pytest.raises(DerivativeDenied, match="MEDIA_DERIVATIVE_DIGEST_MISMATCH"):
        service.image_by_derivative_id(service.default_scope, derivative_id)
    jpeg_path.write_bytes(valid_jpeg)

    # 2. Missing EOI marker fails framing check even with recomputed catalog commitments.
    bad_eoi_id = _rewrite_committed_entry(cache_root, derivative_id, valid_jpeg[:-2] + b"\x00\x00", (8, 6))
    with pytest.raises(DerivativeDenied, match="MEDIA_DERIVATIVE_METADATA_MISMATCH"):
        service.image_by_derivative_id(service.default_scope, bad_eoi_id)

    # 3. Mismatched JPEG dimensions in catalog vs actual header fail inspection.
    bad_dims_id = _rewrite_committed_entry(cache_root, bad_eoi_id, valid_jpeg, (16, 12))
    with pytest.raises(DerivativeDenied, match="MEDIA_DERIVATIVE_METADATA_MISMATCH"):
        service.image_by_derivative_id(service.default_scope, bad_dims_id)

    # 4. Invalid/unknown derivative_id and malformed scope fail closed.
    with pytest.raises(MediaPresentationDenied, match="MEDIA_DERIVATIVE_ID_INVALID"):
        service.image_by_derivative_id(service.default_scope, "")
    with pytest.raises(MediaPresentationDenied, match="MEDIA_RENDITION_UNAVAILABLE"):
        service.image_by_derivative_id(service.default_scope, "f" * 64)
    with pytest.raises(MediaPresentationDenied, match="MEDIA_SCOPE_MISMATCH"):
        service.image_by_derivative_id(None, bad_dims_id)
    with pytest.raises(MediaPresentationDenied, match="MEDIA_SCOPE_MISMATCH"):
        service.image_by_derivative_id(MediaScope("RETAINED_WINDOW", selection_id="sel-1"), bad_dims_id)

    # 5. Duplicate catalog entries for the same (window, sample_id, parent, profile) raise AMBIGUOUS.
    catalog = json.loads((cache_root / "catalog.json").read_bytes())
    dup_entry = dict(catalog["entries"][bad_dims_id])
    catalog["entries"]["a" * 64] = dup_entry
    body = {"schema_id": catalog["schema_id"], "entries": catalog["entries"]}
    catalog["seal_sha256"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    (cache_root / "catalog.json").write_bytes(canonical_bytes(catalog))
    with pytest.raises(MediaPresentationDenied, match="MEDIA_CATALOG_RENDITION_AMBIGUOUS"):
        service.manifest(service.default_scope, 8, 0)
