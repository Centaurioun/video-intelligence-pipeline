from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image
import pytest

from gate0.canonical_json import canonical_bytes
from test_media_presentation import _fixture as _single_frame_fixture


def _png_bytes(size: tuple[int, int] = (8, 6)) -> bytes:
    stream = io.BytesIO()
    Image.new("RGB", size, color=(42, 80, 120)).save(stream, format="PNG")
    return stream.getvalue()


def _multi_frame_workload_mapping(frame_count: int, payload: bytes) -> tuple[dict[str, object], dict[str, object]]:
    from persistent_local_index.video_persistence import VideoBuildSpec, temporal_binding_sha256
    from vip_fvs.eg2_runtime import (
        OrderedVideoFrame, OrderedVideoWindow, ordered_video_window_fingerprint,
    )

    digest = hashlib.sha256(payload).hexdigest()
    spec = VideoBuildSpec.synthetic_fixture(window_start_pts=0)
    coverage = {**dict(spec.expected_coverage[0]), "start_pts": 0, "end_pts_exclusive": frame_count}
    ordered_frames = tuple(
        OrderedVideoFrame(f"frame-{idx:04d}", idx, digest, None) for idx in range(frame_count)
    )
    window = OrderedVideoWindow(
        source_sha256=coverage["source_sha256"], stream_index=coverage["stream_index"],
        start_pts=0, end_pts_exclusive=frame_count,
        timebase_num=coverage["timebase_num"], timebase_den=coverage["timebase_den"],
        construction_id=coverage["construction_id"],
        sampling_policy_id=coverage["sampling_policy_id"],
        sampling_policy_version=coverage["sampling_policy_version"],
        frames=ordered_frames,
    )
    fingerprint = ordered_video_window_fingerprint(window)
    binding = dict(coverage["occurrence_bindings"][0])
    binding["temporal_binding_sha256"] = temporal_binding_sha256(
        window_fingerprint=fingerprint, occurrence_id=binding["occurrence_id"],
        source_revision_id=binding["source_revision_id"], source_sha256=coverage["source_sha256"],
        authorization_ref=binding["authorization_ref"], stream_index=window.stream_index,
        start_pts=window.start_pts, end_pts_exclusive=window.end_pts_exclusive,
        timebase_num=window.timebase_num, timebase_den=window.timebase_den,
    )
    expected = {**coverage, "window_fingerprint": fingerprint, "occurrence_bindings": [binding]}
    inventory = dict(spec.declared_inventory[0])
    frame_rows = [{
        "frame_id": f"frame-{idx:04d}", "pts": idx, "decoded_input_sha256": digest,
        "artifact_locator": "frames/frame-0.png", "artifact_sha256": digest,
        "media_type": "image/png", "width": 8, "height": 6, "byte_length": len(payload),
    } for idx in range(frame_count)]
    window_keys = (
        "source_sha256", "stream_index", "start_pts", "end_pts_exclusive",
        "timebase_num", "timebase_den", "construction_id",
        "sampling_policy_id", "sampling_policy_version",
    )
    mapping = {
        "schema_id": "vip07.ordinary-v2-prepared-workload.v1",
        "source_identity": {
            "source_id": "source-1", "source_revision_id": inventory["source_revision_id"],
            "source_sha256": coverage["source_sha256"],
        },
        "declared_inventory": [inventory],
        "video_build_spec": {
            "space": dict(spec.space), "policy": dict(spec.policy),
            "runtime_identity": spec.runtime_identity, "declared_inventory": [inventory],
            "expected_coverage": [expected], "revision_id": spec.revision_id,
            "qualification_mode": spec.qualification_mode,
            "video_storage_schema_version": spec.video_storage_schema_version,
            "processor_receipt_schema_id": spec.processor_receipt_schema_id,
            "seal_receipt_schema_id": spec.seal_receipt_schema_id,
            "admission_receipt_schema_id": spec.admission_receipt_schema_id,
        },
        "occurrence_bindings": [binding],
        "windows": [{
            "window": {key: expected[key] for key in window_keys},
            "window_fingerprint": fingerprint, "frames": frame_rows,
        }],
    }
    return mapping, coverage


def _multi_frame_service(tmp_path: Path, frame_count: int):
    from vip_fvs.media_presentation import (
        MediaPresentationService, _issue_synthetic_fixture_authority_for_test,
    )
    from vip_fvs.ordinary_v2_build import (
        load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256,
    )
    from vip_fvs.reels_contracts import MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    from vip_fvs.source_adapter import (
        MultiSourceManifest, SourceManifestEntry, _canonical_manifest_bytes, _manifest_body,
    )

    payload = _png_bytes()
    mapping, coverage = _multi_frame_workload_mapping(frame_count, payload)
    inventory = mapping["declared_inventory"][0]
    raw = canonical_bytes(mapping)
    workload = load_ordinary_v2_prepared_workload(
        raw, expected_workload_sha256=hashlib.sha256(raw).hexdigest(),
        expected_pts_timebase_evidence_sha256=ordinary_v2_pts_timebase_sha256(mapping),
    )
    source_entry = SourceManifestEntry(
        revision_id=inventory["source_revision_id"], content_id="synthetic-content",
        source_path=tmp_path / "synthetic-source.mp4", source_sha256=coverage["source_sha256"],
        selected_stream_index=coverage["stream_index"], selection_source="SYNTHETIC_FIXTURE",
        inventory_digest="a" * 64, policy_decision_ref="synthetic-policy",
        custody_state="SYNTHETIC", occurrence_id=inventory["occurrence_id"],
        occurrence_identity_state="VERIFIED",
    )
    manifest_body = _manifest_body((source_entry,), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA)
    catalog_manifest = MultiSourceManifest(
        (source_entry,), hashlib.sha256(_canonical_manifest_bytes(manifest_body)).hexdigest(),
        schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    )
    prepared_root = tmp_path / "prepared"
    (prepared_root / "frames").mkdir(parents=True)
    (prepared_root / "frames/frame-0.png").write_bytes(payload)
    cache_root = tmp_path / "derivatives"
    cache_root.mkdir()
    authority = _issue_synthetic_fixture_authority_for_test(
        workload=workload, catalog_manifest=catalog_manifest,
        prepared_artifact_root=prepared_root, derivative_cache_root=cache_root,
    )
    return MediaPresentationService(authority), payload, cache_root


def _bridge_for_service(tmp_path: Path, service):
    from vip_fvs.bridge import BridgeServer

    index_root = tmp_path / "index"
    index_root.mkdir(exist_ok=True)
    context = SimpleNamespace(
        manifest=SimpleNamespace(entries=(), manifest_digest=service.source_key.catalog_sha256),
        index_root=index_root, preview_cache_root=None,
    )
    return BridgeServer(context, media_presentation_service=service)


def test_500_frame_media_image_uses_single_projection_and_linear_wal_publish(tmp_path, monkeypatch):
    from vip_fvs import media_derivatives
    from vip_fvs._bridge_dispatch import dispatch_media_operation
    from vip_fvs.media_presentation import MediaPresentationService

    service, payload, cache_root = _multi_frame_service(tmp_path, frame_count=500)
    batch = [(f"frame-{idx:04d}", profile, payload)
             for idx in range(500) for profile in ("CARD", "SELECTED")]
    wal_writes: list[int] = []
    original_append = media_derivatives._append_catalog_journal

    def record_append(authority, data, *, replace_wal=False):
        wal_writes.append(len(data))
        return original_append(authority, data, replace_wal=replace_wal)

    monkeypatch.setattr(media_derivatives, "_append_catalog_journal", record_append)
    derivative_ids = service.publish_derivatives(batch)

    assert len(derivative_ids) == 1000
    assert len(wal_writes) == 1
    assert not (cache_root / "catalog.json").exists()
    wal_size = (cache_root / "catalog.wal.ndjson").stat().st_size
    assert wal_size == wal_writes[0]
    assert wal_size < 1_200_000

    projection_calls = 0
    original_projection = MediaPresentationService._manifest_projection

    def count_projection(self, scope):
        nonlocal projection_calls
        projection_calls += 1
        return original_projection(self, scope)

    monkeypatch.setattr(MediaPresentationService, "_manifest_projection", count_projection)
    server = _bridge_for_service(tmp_path, service)
    try:
        target_id = derivative_ids[-1]
        response = dispatch_media_operation(server, "media_image", {
            "scope": service.default_scope.to_dict(), "derivative_id": target_id,
        })
        assert projection_calls == 1
        assert set(response) == {
            "status", "scope", "sample", "manifest_commitment_sha256",
            "image_bytes_base64", "image_byte_length",
        }
        assert response["status"] == "OK"
        assert response["sample"]["sample_id"] == "frame-0499"
        assert response["sample"]["profile"] == "SELECTED"
        raw = base64.b64decode(response["image_bytes_base64"])
        assert raw.startswith(b"\xff\xd8") and raw.endswith(b"\xff\xd9")
        assert len(raw) == response["image_byte_length"]

        missing = dispatch_media_operation(server, "media_image", {
            "scope": service.default_scope.to_dict(), "derivative_id": "0" * 64,
        })
        assert missing == {"status": "ERROR", "error_code": "MEDIA_RENDITION_UNAVAILABLE"}
    finally:
        server.close()


def test_sequential_publish_writes_constant_wal_bytes_per_entry(tmp_path, monkeypatch):
    from vip_fvs import media_derivatives

    service, payload, _ = _multi_frame_service(tmp_path, frame_count=20)
    appended_sizes: list[int] = []
    original_append = media_derivatives._append_catalog_journal

    def record_append(authority, data, *, replace_wal=False):
        appended_sizes.append(len(data))
        return original_append(authority, data, replace_wal=replace_wal)

    monkeypatch.setattr(media_derivatives, "_append_catalog_journal", record_append)
    for idx in range(20):
        service.publish_derivative(f"frame-{idx:04d}", "CARD", payload)

    assert len(appended_sizes) == 20
    assert max(appended_sizes) - min(appended_sizes) < 32
    assert sum(appended_sizes) < 25_000


def test_concurrent_media_image_reads_do_not_consume_decode_semaphore(tmp_path):
    from vip_fvs.media_derivatives import DerivativeDenied

    service, _, _, _, payload, *_ = _single_frame_fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    semaphore = service.authority.decode_semaphore
    assert semaphore.acquire(blocking=False)
    assert semaphore.acquire(blocking=False)
    try:
        with pytest.raises(DerivativeDenied, match="MEDIA_DECODE_CONCURRENCY_LIMIT"):
            service.publish_derivative("frame-0", "SELECTED", payload)

        with ThreadPoolExecutor(max_workers=6) as pool:
            futures = [
                pool.submit(service.image_by_derivative_id, service.default_scope, derivative_id)
                for _ in range(12)
            ]
            results = [future.result() for future in futures]
        assert len(results) == 12
        assert all(item["image_bytes"].startswith(b"\xff\xd8") for item in results)
    finally:
        semaphore.release()
        semaphore.release()


def test_header_validation_rejects_tampered_bytes_wrong_dims_and_bad_framing(tmp_path):
    from vip_fvs.media_derivatives import DerivativeDenied, ReadDerivativeContext, read_derivative

    service, authority, _, _, payload, _, cache_root = _single_frame_fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    jpg_path = cache_root / f"{derivative_id}.jpg"
    original_bytes = jpg_path.read_bytes()

    jpg_path.write_bytes(original_bytes[:-2] + b"\x00\x00")
    with pytest.raises(DerivativeDenied, match="MEDIA_DERIVATIVE_DIGEST_MISMATCH"):
        service.image_by_derivative_id(service.default_scope, derivative_id)

    jpg_path.write_bytes(original_bytes)
    entry = json.loads(service.catalog_bytes())["entries"][derivative_id]

    wrong_dims = {**entry, "width": entry["width"] + 1}
    wrong_dims["render"] = {**entry["render"], "width": wrong_dims["width"]}
    bad_dim_id = hashlib.sha256(canonical_bytes({
        key: wrong_dims[key] for key in (
            "source", "window", "sample_id", "parent_commitment_sha256", "profile", "render",
        )
    })).hexdigest()
    wrong_dims["relative_path"] = f"{bad_dim_id}.jpg"
    (cache_root / f"{bad_dim_id}.jpg").write_bytes(original_bytes)
    with pytest.raises(DerivativeDenied, match="MEDIA_DERIVATIVE_METADATA_MISMATCH"):
        read_derivative(authority, bad_dim_id, service.default_scope, ReadDerivativeContext(wrong_dims))

    trailing_bytes = original_bytes + b"\x00"
    bad_eoi_sha = hashlib.sha256(trailing_bytes).hexdigest()
    bad_eoi = {**entry, "byte_length": len(trailing_bytes), "artifact_sha256": bad_eoi_sha}
    bad_eoi["render"] = {**entry["render"], "artifact_sha256": bad_eoi_sha}
    bad_eoi_id = hashlib.sha256(canonical_bytes({
        key: bad_eoi[key] for key in (
            "source", "window", "sample_id", "parent_commitment_sha256", "profile", "render",
        )
    })).hexdigest()
    bad_eoi["relative_path"] = f"{bad_eoi_id}.jpg"
    (cache_root / f"{bad_eoi_id}.jpg").write_bytes(trailing_bytes)
    with pytest.raises(DerivativeDenied, match="MEDIA_DERIVATIVE_METADATA_MISMATCH"):
        read_derivative(authority, bad_eoi_id, service.default_scope, ReadDerivativeContext(bad_eoi))


@pytest.mark.parametrize("corruption", [
    "truncate_newline", "corrupt_seal", "break_chain", "non_canonical", "tamper_entry",
])
def test_corrupted_or_truncated_wal_is_rejected_fail_closed(tmp_path, corruption):
    from vip_fvs.media_derivatives import DerivativeDenied

    service, _, _, _, payload, _, cache_root = _single_frame_fixture(tmp_path)
    service.publish_derivative("frame-0", "CARD", payload)
    service.publish_derivative("frame-0", "SELECTED", payload)
    wal_path = cache_root / "catalog.wal.ndjson"
    lines = wal_path.read_bytes().splitlines()
    second = json.loads(lines[1])

    if corruption == "truncate_newline":
        wal_path.write_bytes(b"\n".join(lines))
    elif corruption == "corrupt_seal":
        second["seal_sha256"] = "0" * 64
        wal_path.write_bytes(lines[0] + b"\n" + canonical_bytes(second) + b"\n")
    elif corruption == "break_chain":
        body = {**second, "prev_seal_sha256": "f" * 64}
        body.pop("seal_sha256")
        body["seal_sha256"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
        wal_path.write_bytes(lines[0] + b"\n" + canonical_bytes(body) + b"\n")
    elif corruption == "non_canonical":
        wal_path.write_bytes(lines[0] + b"\n" + json.dumps(second, indent=None).encode("utf-8") + b"\n")
    else:
        second["entry"]["byte_length"] += 1
        wal_path.write_bytes(lines[0] + b"\n" + canonical_bytes(second) + b"\n")

    with pytest.raises(DerivativeDenied, match="MEDIA_CATALOG_INVALID"):
        service.manifest(service.default_scope, 8, 0)


def test_legacy_catalog_json_compatibility_and_wal_chaining(tmp_path):
    service, _, _, _, payload, _, cache_root = _single_frame_fixture(tmp_path)
    card_id = service.publish_derivative("frame-0", "CARD", payload)
    snapshot_bytes = service.catalog_bytes()
    snapshot_seal = service.catalog_seal_bytes()
    (cache_root / "catalog.wal.ndjson").unlink()
    (cache_root / "catalog.json").write_bytes(snapshot_bytes)

    assert service.catalog_bytes() == snapshot_bytes
    assert service.catalog_seal_bytes() == snapshot_seal
    assert service.image_by_derivative_id(service.default_scope, card_id)["sample"]["profile"] == "CARD"

    selected_id = service.publish_derivative("frame-0", "SELECTED", payload)
    wal_record = json.loads((cache_root / "catalog.wal.ndjson").read_bytes().splitlines()[0])
    assert wal_record["prev_seal_sha256"] == snapshot_seal.decode("ascii")
    assert service.image_by_derivative_id(service.default_scope, card_id)["sample"]["profile"] == "CARD"
    assert service.image_by_derivative_id(service.default_scope, selected_id)["sample"]["profile"] == "SELECTED"


def test_indexed_manifest_projection_rejects_ambiguous_duplicate_renditions(tmp_path):
    from vip_fvs.media_presentation import MediaPresentationDenied

    service, _, _, _, payload, _, cache_root = _single_frame_fixture(tmp_path)
    card_id = service.publish_derivative("frame-0", "CARD", payload)
    catalog = json.loads(service.catalog_bytes())
    dup_entry = dict(catalog["entries"][card_id])
    catalog["entries"]["f" * 64] = dup_entry
    body = {"schema_id": catalog["schema_id"], "entries": catalog["entries"]}
    catalog["seal_sha256"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    (cache_root / "catalog.wal.ndjson").unlink()
    (cache_root / "catalog.json").write_bytes(canonical_bytes(catalog))

    with pytest.raises(MediaPresentationDenied, match="MEDIA_CATALOG_RENDITION_AMBIGUOUS"):
        service.manifest(service.default_scope, 8, 0)
