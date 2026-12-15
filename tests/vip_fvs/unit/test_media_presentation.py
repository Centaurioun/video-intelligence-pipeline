from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path

import pytest

from gate0.canonical_json import canonical_bytes
from PIL import Image
from test_ordinary_v2_build import _prepared_workload_mapping


def _image(service, scope, sample_id, profile="CARD"):
    manifest = service.manifest(scope, 8, 0)
    return service.image(scope, sample_id, profile, manifest["manifest_commitment_sha256"])


def _publish_committed_jpeg(service, tmp_path, profile, size):
    """Replace a rendition with valid JPEG bytes and recompute every catalog commitment."""
    service.publish_derivative("frame-0", profile,
                               Path(service.prepared_artifact_root, "frames/frame-0.png").read_bytes())
    catalog = json.loads(service.catalog_bytes())
    old_id, entry = next((key, value) for key, value in catalog["entries"].items()
                         if value["profile"] == profile)
    stream = io.BytesIO()
    Image.new("RGB", size, (20, 80, 120)).save(stream, format="JPEG")
    raw = stream.getvalue()
    render = {"mime": "image/jpeg", "width": size[0], "height": size[1],
              "artifact_sha256": hashlib.sha256(raw).hexdigest()}
    identity = {"source": entry["source"], "window": entry["window"], "sample_id": entry["sample_id"],
                "parent_commitment_sha256": entry["parent_commitment_sha256"], "profile": profile,
                "render": render}
    derivative_id = hashlib.sha256(canonical_bytes(identity)).hexdigest()
    entry.update(identity)
    entry.update({"mime": "image/jpeg", "width": size[0], "height": size[1], "byte_length": len(raw),
                  "artifact_sha256": render["artifact_sha256"], "relative_path": f"{derivative_id}.jpg"})
    del catalog["entries"][old_id]
    catalog["entries"][derivative_id] = entry
    body = {"schema_id": catalog["schema_id"], "entries": catalog["entries"]}
    catalog["seal_sha256"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    (tmp_path / "derivatives" / f"{derivative_id}.jpg").write_bytes(raw)
    (tmp_path / "derivatives" / "catalog.json").write_bytes(canonical_bytes(catalog))
    return derivative_id


def test_manifest_is_scope_bound_canonical_and_pages_complete_renditions(tmp_path):
    from vip_fvs.media_presentation import MediaPresentationDenied

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    before = service.manifest(service.default_scope, 1, 0)
    assert before["physical_sample_count"] == 1
    assert before["rendition_count"] == 2
    assert before["next_offset"] == 1
    assert before["samples"][0]["profile"] == "CARD"
    assert before["samples"][0]["media_state"] == "MISSING"
    second = service.manifest(service.default_scope, 1, before["next_offset"])
    assert second["samples"][0]["profile"] == "SELECTED"
    assert second["manifest_commitment_sha256"] == before["manifest_commitment_sha256"]
    service.publish_derivative("frame-0", "CARD", payload)
    after = service.manifest(service.default_scope, 8, 0)
    card = next(row for row in after["samples"] if row["profile"] == "CARD")
    assert card["media_state"] == "READY"
    assert all(card[field] is not None for field in (
        "derivative_id", "artifact_sha256", "mime", "byte_length", "width", "height",
        "parent_commitment_sha256"))
    assert after["manifest_commitment_sha256"] != before["manifest_commitment_sha256"]
    with pytest.raises(MediaPresentationDenied, match="PAGE_INVALID"):
        service.manifest(service.default_scope, 9, 0)


@pytest.mark.parametrize("profile,size,expected", [
    ("CARD", (320, 180), "READY"), ("CARD", (321, 180), "MISSING"),
    ("CARD", (180, 321), "MISSING"), ("SELECTED", (960, 540), "READY"),
    ("SELECTED", (961, 540), "MISSING"), ("SELECTED", (540, 961), "MISSING"),
])
def test_manifest_ready_requires_profile_long_edge_bound(tmp_path, profile, size, expected):
    service, *_ = _fixture(tmp_path)
    _publish_committed_jpeg(service, tmp_path, profile, size)
    row = next(row for row in service.manifest(service.default_scope, 8, 0)["samples"]
               if row["profile"] == profile)
    assert row["media_state"] == expected
    frame = service.authority.workload.manifest["windows"][0]["frames"][0]
    window = service.authority.workload.manifest["windows"][0]["window"]
    assert (row["sample_id"], row["pts"], row["timebase_num"], row["timebase_den"]) == (
        frame["frame_id"], frame["pts"], window["timebase_num"], window["timebase_den"])


def test_image_delivery_requires_current_scope_sample_and_manifest_commitment(tmp_path):
    from vip_fvs.media_presentation import MediaPresentationDenied

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    service.publish_derivative("frame-0", "CARD", payload)
    manifest = service.manifest(service.default_scope, 8, 0)
    result = service.image(service.default_scope, "frame-0", "CARD", manifest["manifest_commitment_sha256"])
    assert result["scope"] == service.default_scope.to_dict()
    assert result["manifest_commitment_sha256"] == manifest["manifest_commitment_sha256"]
    assert result["artifact_sha256"] == hashlib.sha256(result["image_bytes"]).hexdigest()
    with pytest.raises(MediaPresentationDenied, match="COMMITMENT_MISMATCH"):
        service.image(service.default_scope, "frame-0", "CARD", "0" * 64)
    with pytest.raises(MediaPresentationDenied, match="RENDITION_UNAVAILABLE"):
        service.image(service.default_scope, "unknown-sample", "CARD", manifest["manifest_commitment_sha256"])


@pytest.mark.parametrize("scope", [None, {}, object()])
def test_manifest_and_image_refuse_missing_or_malformed_scope(tmp_path, scope):
    from vip_fvs.media_presentation import MediaPresentationDenied

    service, *_ = _fixture(tmp_path)
    with pytest.raises(MediaPresentationDenied, match="SCOPE_MISMATCH"):
        service.manifest(scope, 8, 0)
    with pytest.raises(MediaPresentationDenied, match="SCOPE_MISMATCH"):
        service.image(scope, "frame-0", "CARD", "0" * 64)


def test_cover_selects_from_ordered_card_renditions_once_per_physical_sample(tmp_path, monkeypatch):
    from vip_fvs.media_presentation_contracts import MediaSample, MediaState

    service, _, _, *_ = _fixture(tmp_path)
    rows = []
    for sample_id, pts, profile in (("a", 0, "CARD"), ("a", 0, "SELECTED"),
                                    ("b", 10, "CARD"), ("c", 20, "CARD")):
        rows.append(MediaSample(
            sample_id=sample_id, pts=pts, timebase_num=1, timebase_den=30,
            timing_basis="SOURCE_NATIVE_PTS", requested_position=None, media_state=MediaState.READY,
            derivative_id=(sample_id + profile), profile=profile, artifact_sha256="a" * 64,
            mime="image/jpeg", byte_length=100, width=8, height=6,
            parent_commitment_sha256="b" * 64,
        ).to_dict())
    monkeypatch.setattr(type(service), "_manifest_projection", lambda _self, _scope: (rows, "c" * 64))
    chosen = {}
    monkeypatch.setattr(type(service), "image", lambda _self, _scope, sample_id, profile, commitment:
                        chosen.update(sample_id=sample_id, profile=profile, commitment=commitment) or chosen)

    service.card_cover(service.default_scope)

    assert chosen == {"sample_id": "b", "profile": "CARD", "commitment": "c" * 64}


def _fixture(tmp_path: Path, *, expiry: float | None = None, window_start_pts: int = 0,
             occurrence_id: str | None = None):
    from vip_fvs.media_presentation import _issue_synthetic_fixture_authority_for_test, load_media_presentation
    from vip_fvs.ordinary_v2_build import load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256

    image = Image.new("RGB", (8, 6), color=(42, 80, 120))
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    payload = stream.getvalue()
    mapping = _prepared_workload_mapping(window_start_pts=window_start_pts, frame_artifact_bytes=payload)
    if occurrence_id is not None:
        from persistent_local_index.video_persistence import temporal_binding_sha256

        inventory = mapping["declared_inventory"]
        inventory[0]["occurrence_id"] = occurrence_id
        mapping["video_build_spec"]["declared_inventory"] = inventory
        expected = mapping["video_build_spec"]["expected_coverage"][0]
        expected_binding = dict(expected["occurrence_bindings"][0], occurrence_id=occurrence_id)
        expected_binding["temporal_binding_sha256"] = temporal_binding_sha256(
            window_fingerprint=expected["window_fingerprint"], occurrence_id=occurrence_id,
            source_revision_id=expected_binding["source_revision_id"], source_sha256=expected["source_sha256"],
            authorization_ref=expected_binding["authorization_ref"], stream_index=expected["stream_index"],
            start_pts=expected["start_pts"], end_pts_exclusive=expected["end_pts_exclusive"],
            timebase_num=expected["timebase_num"], timebase_den=expected["timebase_den"],
        )
        expected["occurrence_bindings"] = [expected_binding]
        mapping["occurrence_bindings"] = [expected_binding]
    raw = canonical_bytes(mapping)
    pts_digest = ordinary_v2_pts_timebase_sha256(mapping)
    workload = load_ordinary_v2_prepared_workload(
        raw, expected_workload_sha256=hashlib.sha256(raw).hexdigest(),
        expected_pts_timebase_evidence_sha256=pts_digest,
    )
    from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry, _canonical_manifest_bytes, _manifest_body
    from vip_fvs.reels_contracts import MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    from types import SimpleNamespace

    inventory_entry = workload.manifest["declared_inventory"][0]
    source_identity = workload.manifest["source_identity"]
    window_identity = workload.manifest["windows"][0]["window"]
    source_entry = SourceManifestEntry(
        revision_id=source_identity["source_revision_id"], content_id="synthetic-content",
        source_path=tmp_path / "synthetic-source.mp4", source_sha256=source_identity["source_sha256"],
        selected_stream_index=window_identity["stream_index"], selection_source="SYNTHETIC_FIXTURE",
        inventory_digest="a" * 64, policy_decision_ref="synthetic-policy", custody_state="SYNTHETIC",
        occurrence_id=inventory_entry["occurrence_id"], occurrence_identity_state="VERIFIED",
    )
    manifest_body = _manifest_body((source_entry,), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA)
    catalog_manifest = MultiSourceManifest(
        (source_entry,), hashlib.sha256(_canonical_manifest_bytes(manifest_body)).hexdigest(),
        schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    )
    try:
        from vip_fvs.media_catalog_projection import project_media_catalog
    except ImportError:
        # T3 is an independently accepted immutable candidate not present on this T2 base.
        # Exercise that exact producer object without adding its source to the T2 lease.
        import subprocess
        import sys
        import types

        projection_commit = "1d37c193c09eec75e0b6260c7f9b26757ee6ab06"
        projection_source = subprocess.run(
            ["git", "show", f"{projection_commit}:src/vip_fvs/media_catalog_projection.py"],
            check=True, capture_output=True, text=True,
        ).stdout
        module = types.ModuleType("vip_fvs.media_catalog_projection")
        module.__package__ = "vip_fvs"
        sys.modules[module.__name__] = module
        exec(compile(projection_source, f"{projection_commit}:media_catalog_projection.py", "exec"), module.__dict__)
        project_media_catalog = module.project_media_catalog
    catalog_projection = project_media_catalog(
        SimpleNamespace(manifest=catalog_manifest), metadata_lookup=lambda *_: None,
        preview_summary=lambda *_: {}, filter={}, limit=1, offset=0,
    )
    projected_source_key = catalog_projection["items"][0]["source_key"]
    prepared_root = tmp_path / "prepared"
    (prepared_root / "frames").mkdir(parents=True)
    (prepared_root / "frames/frame-0.png").write_bytes(payload)
    cache_root = tmp_path / "derivatives"
    cache_root.mkdir()
    authority = _issue_synthetic_fixture_authority_for_test(
        workload=workload, catalog_manifest=catalog_manifest,
        prepared_artifact_root=prepared_root, derivative_cache_root=cache_root,
        expires_at=expiry,
    )
    assert authority.source_key.to_dict() == projected_source_key
    config = {
        "schema_id": "vip-ui04-media-presentation-config.v1",
        "prepared_artifact_root": str(prepared_root),
        "derivative_cache_root": str(cache_root),
        "workload_raw_b64": __import__("base64").b64encode(raw).decode("ascii"),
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
        config_raw, expected_sha256=hashlib.sha256(config_raw).hexdigest(), authority=authority,
    )
    return service, authority, config_raw, mapping, payload, prepared_root, cache_root


def test_synthetic_authority_binds_real_catalog_projection_and_verified_workload(tmp_path):
    service, authority, _, mapping, *_ = _fixture(tmp_path)

    assert service.source_key.catalog_sha256 != authority.workload.sha256
    assert service.source_key.catalog_sha256 == authority.source_key.catalog_sha256
    assert authority.workload.sha256 == hashlib.sha256(canonical_bytes(mapping)).hexdigest()
    from vip_fvs.ordinary_v2_build import ordinary_v2_pts_timebase_sha256
    assert authority.workload.pts_timebase_evidence_sha256 == ordinary_v2_pts_timebase_sha256(mapping)


@pytest.mark.parametrize("mismatch", ["occurrence", "revision", "source_digest", "stream", "digest"])
def test_synthetic_authority_rejects_catalog_identity_mismatch_before_issue(tmp_path, mismatch):
    from vip_fvs.media_presentation import MediaPresentationDenied, _issue_synthetic_fixture_authority_for_test
    from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry, _canonical_manifest_bytes, _manifest_body

    _, authority, _, mapping, *_ = _fixture(tmp_path)
    workload = authority.workload
    original = authority.source_key
    # Rebuild a validly committed manifest whose identity no longer matches the verified workload.
    source_entry = SourceManifestEntry(
        revision_id=original.source_revision_id if mismatch != "revision" else "other-revision",
        content_id="synthetic-content", source_path=tmp_path / "synthetic-source.mp4",
        source_sha256=original.source_sha256 if mismatch != "source_digest" else "f" * 64,
        selected_stream_index=original.stream_index if mismatch != "stream" else original.stream_index + 1,
        selection_source="SYNTHETIC_FIXTURE", inventory_digest="a" * 64,
        policy_decision_ref="synthetic-policy", custody_state="SYNTHETIC",
        occurrence_id=original.occurrence_id if mismatch != "occurrence" else "other-occurrence",
        occurrence_identity_state="VERIFIED",
    )
    from vip_fvs.reels_contracts import MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    body = _manifest_body((source_entry,), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA)
    digest = hashlib.sha256(_canonical_manifest_bytes(body)).hexdigest()
    if mismatch == "digest":
        digest = "f" * 64 if digest != "f" * 64 else "e" * 64
    manifest = MultiSourceManifest((source_entry,), digest, schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA)
    with pytest.raises(MediaPresentationDenied):
        _issue_synthetic_fixture_authority_for_test(
            workload=workload, catalog_manifest=manifest,
            prepared_artifact_root=Path(authority.prepared_root), derivative_cache_root=Path(authority.cache_root),
        )


def test_config_digest_and_typed_authority_are_required_before_artifact_open(tmp_path, monkeypatch):
    from dataclasses import replace
    from vip_fvs import media_presentation

    service, authority, config, *_ = _fixture(tmp_path)
    monkeypatch.setattr(media_presentation, "read_verified_prepared_sample", lambda *a, **k: pytest.fail("opened"))
    with pytest.raises(media_presentation.MediaPresentationDenied):
        media_presentation.load_media_presentation(config, expected_sha256="0" * 64, authority=authority)
    with pytest.raises(media_presentation.MediaPresentationDenied):
        media_presentation.load_media_presentation(config, expected_sha256=hashlib.sha256(config).hexdigest(), authority={})
    with pytest.raises(media_presentation.MediaPresentationDenied, match="AUTHORITY_UNVERIFIED"):
        media_presentation.load_media_presentation(config, expected_sha256=hashlib.sha256(config).hexdigest(),
            authority=replace(authority, evidence_domain="REAL"))
    decoded = json.loads(config)
    decoded["completion_sha256"] = "f" * 64
    altered = canonical_bytes(decoded)
    with pytest.raises(media_presentation.MediaPresentationDenied, match="AUTHORITY_CONFIG_MISMATCH"):
        media_presentation.load_media_presentation(altered, expected_sha256=hashlib.sha256(altered).hexdigest(), authority=authority)
    assert service is not None


def test_image_is_bound_to_exact_occurrence_window_stream_and_sample(tmp_path):
    from vip_fvs.media_presentation import MediaPresentationDenied
    from vip_fvs.media_presentation_contracts import HitKey, MediaScope
    from vip_fvs.media_derivatives import DerivativeDenied

    service, _, _, manifest, payload, *_ = _fixture(tmp_path)
    row = manifest["windows"][0]
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    image = _image(service, MediaScope("SOURCE", source=service.source_key), "frame-0")
    assert image["image_bytes"][:2] == b"\xff\xd8"
    wrong = service.source_key.__class__(service.source_key.catalog_sha256, "other-occurrence",
                                         service.source_key.source_revision_id, service.source_key.source_sha256,
                                         service.source_key.stream_index)
    with pytest.raises(MediaPresentationDenied):
        service.image(MediaScope("SOURCE", source=wrong), "frame-0", "CARD", image["manifest_commitment_sha256"])
    w = row["window"]
    hit_values = dict(query_id="q1", query_sha256="a" * 64, snapshot_sha256="b" * 64,
        compatibility_sha256="c" * 64, generation_id="g1", revision_id="r1", row_id=0,
        expected_ordinal=0, window_fingerprint=row["window_fingerprint"],
        occurrence_id=service.source_key.occurrence_id,
        source_revision_id=service.source_key.source_revision_id, source_sha256=service.source_key.source_sha256,
        stream_index=w["stream_index"], start_pts=w["start_pts"], end_pts_exclusive=w["end_pts_exclusive"],
        timebase_num=w["timebase_num"], timebase_den=w["timebase_den"])
    window_scope = MediaScope("WINDOW", hit=HitKey(**hit_values))
    assert service.card_cover(window_scope)["scope"] == window_scope.to_dict()
    for key, changed in (("window_fingerprint", "d" * 64), ("stream_index", w["stream_index"] + 1),
                         ("occurrence_id", "elsewhere"), ("source_revision_id", "other-revision"),
                         ("source_sha256", "d" * 64), ("start_pts", w["start_pts"] + 1),
                         ("end_pts_exclusive", w["end_pts_exclusive"] - 1),
                         ("timebase_num", w["timebase_num"] + 1),
                         ("timebase_den", w["timebase_den"] + 1)):
        with pytest.raises(MediaPresentationDenied):
            service.card_cover(MediaScope("WINDOW", hit=HitKey(**dict(hit_values, **{key: changed}))))
    assert row["window_fingerprint"] != ""


def test_overlapping_windows_and_identical_bytes_remain_bound_to_exact_occurrence(tmp_path):
    from vip_fvs.media_presentation import MediaPresentationDenied
    from vip_fvs.media_presentation_contracts import HitKey, MediaScope
    from vip_fvs.media_derivatives import DerivativeDenied

    first, _, _, first_manifest, payload, *_ = _fixture(
        tmp_path / "first", window_start_pts=0, occurrence_id="occurrence-a")
    second, _, _, second_manifest, second_payload, *_ = _fixture(
        tmp_path / "second", window_start_pts=1, occurrence_id="occurrence-b")
    first_window = first_manifest["windows"][0]
    second_window = second_manifest["windows"][0]
    assert payload == second_payload
    assert first.source_key.source_sha256 == second.source_key.source_sha256
    assert first.source_key.occurrence_id != second.source_key.occurrence_id
    assert max(first_window["window"]["start_pts"], second_window["window"]["start_pts"]) < min(
        first_window["window"]["end_pts_exclusive"], second_window["window"]["end_pts_exclusive"])
    first_id = first.publish_derivative("frame-0", "CARD", payload)
    second_id = second.publish_derivative("frame-0", "CARD", second_payload)

    def scope_for(service, row):
        window = row["window"]
        return MediaScope("WINDOW", hit=HitKey(
            query_id="query", query_sha256="a" * 64, snapshot_sha256="b" * 64,
            compatibility_sha256="c" * 64, generation_id="generation", revision_id="revision",
            row_id=0, expected_ordinal=0, window_fingerprint=row["window_fingerprint"],
            occurrence_id=service.source_key.occurrence_id,
            source_revision_id=service.source_key.source_revision_id,
            source_sha256=service.source_key.source_sha256, stream_index=window["stream_index"],
            start_pts=window["start_pts"], end_pts_exclusive=window["end_pts_exclusive"],
            timebase_num=window["timebase_num"], timebase_den=window["timebase_den"]))

    first_scope = scope_for(first, first_window)
    second_scope = scope_for(second, second_window)
    first_result = _image(first, first_scope, "frame-0")
    second_result = _image(second, second_scope, "frame-0")
    assert first_result["image_bytes"] == second_result["image_bytes"]
    assert first_result["scope"] != second_result["scope"]
    for service, admitted, other_scope in ((first, first_scope, second_scope),
                                           (second, second_scope, first_scope)):
        other_service = second if service is first else first
        other_commitment = other_service.manifest(other_scope, 8, 0)["manifest_commitment_sha256"]
        with pytest.raises((MediaPresentationDenied, DerivativeDenied)):
            service.image(admitted, "frame-0", "CARD", other_commitment)
    from dataclasses import replace
    wrong_window = MediaScope("WINDOW", hit=replace(first_scope.hit,
        window_fingerprint=second_window["window_fingerprint"]))
    with pytest.raises(MediaPresentationDenied):
        first.card_cover(wrong_window)


def test_expired_authority_and_root_identity_fail_closed(tmp_path):
    from vip_fvs.media_presentation import MediaPresentationDenied

    with pytest.raises(MediaPresentationDenied):
        _fixture(tmp_path / "expired", expiry=0)
    service, _, _, *_rest = _fixture(tmp_path / "root")
    root = Path(service.prepared_artifact_root)
    moved = root.with_name("prepared-old")
    root.rename(moved)
    root.mkdir()
    with pytest.raises(MediaPresentationDenied):
        _image(service, service.default_scope, "frame-0")


def test_derivative_bytes_and_metadata_are_bounded_and_parent_bound(tmp_path):
    from vip_fvs.media_derivatives import DerivativeDenied, render_derivative

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    result = render_derivative(payload, "CARD", service.parent_commitment("frame-0"))
    assert result.raw and result.metadata["width"] <= 320
    with pytest.raises(DerivativeDenied):
        render_derivative(payload, "CARD", "not-a-parent")


def test_failed_derivative_publication_preserves_previous_catalog_and_seal(tmp_path, monkeypatch):
    from vip_fvs import media_derivatives

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    service.publish_derivative("frame-0", "CARD", payload)
    before = service.catalog_bytes()
    seal = service.catalog_seal_bytes()
    original_rename = media_derivatives.os.rename

    def fail_catalog(source, target, *, src_dir_fd, dst_dir_fd):
        if target == "catalog.json":
            raise OSError("injected catalog publication failure")
        return original_rename(source, target, src_dir_fd=src_dir_fd, dst_dir_fd=dst_dir_fd)

    monkeypatch.setattr(media_derivatives.os, "rename", fail_catalog)
    with pytest.raises(media_derivatives.DerivativeDenied):
        service.publish_derivative("frame-0", "CARD", payload)
    assert service.catalog_bytes() == before
    assert service.catalog_seal_bytes() == seal


def test_card_cover_reads_only_bounded_selected_frame_without_model(tmp_path, monkeypatch):
    from vip_fvs import media_presentation
    from vip_fvs import eg2_model_loader

    service, _, _, _, _, *_ = _fixture(tmp_path)
    service.publish_derivative("frame-0", "CARD", Path(service.prepared_artifact_root, "frames/frame-0.png").read_bytes())
    monkeypatch.setattr(eg2_model_loader, "load_controlled_local_eg2_runtime",
                        lambda *_a, **_k: pytest.fail("model runtime invoked"))
    opened = []
    original = media_presentation.read_verified_prepared_sample

    def read_one(workload, root, frame_id, scope):
        opened.append(frame_id)
        return original(workload, root, frame_id, scope)

    monkeypatch.setattr(media_presentation, "read_verified_prepared_sample", read_one)
    result = service.card_cover(service.default_scope)
    assert result["image_bytes"][:2] == b"\xff\xd8"
    assert result["sample"]["profile"] == "CARD"
    assert opened == []


def test_cached_read_does_not_open_prepared_artifact(tmp_path, monkeypatch):
    from vip_fvs import media_presentation

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    monkeypatch.setattr(media_presentation, "read_verified_prepared_sample", lambda *_a, **_k: pytest.fail("prepared bytes reopened"))
    assert _image(service, service.default_scope, "frame-0")["artifact_sha256"]


def test_cached_delivery_does_not_infer_prepared_artifact_state(tmp_path):
    service, _, _, _, payload, prepared_root, *_ = _fixture(tmp_path)
    service.publish_derivative("frame-0", "CARD", payload)
    target = prepared_root / "frames/frame-0.png"
    target.write_bytes(payload + b"tamper")
    assert service.card_cover(service.default_scope)["image_bytes"]
    target.unlink()
    external = tmp_path / "external.png"
    external.write_bytes(payload)
    target.symlink_to(external)
    assert service.card_cover(service.default_scope)["image_bytes"]
