from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path

import pytest

from gate0.canonical_json import canonical_bytes
from PIL import Image
from test_ordinary_v2_build import _prepared_workload_mapping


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
    prepared_root = tmp_path / "prepared"
    (prepared_root / "frames").mkdir(parents=True)
    (prepared_root / "frames/frame-0.png").write_bytes(payload)
    cache_root = tmp_path / "derivatives"
    cache_root.mkdir()
    authority = _issue_synthetic_fixture_authority_for_test(
        workload=workload, prepared_artifact_root=prepared_root, derivative_cache_root=cache_root,
        expires_at=expiry,
    )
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
    image = service.image(MediaScope("SOURCE", source=service.source_key), derivative_id)
    assert image[:2] == b"\xff\xd8"
    wrong = service.source_key.__class__(service.source_key.catalog_sha256, "other-occurrence",
                                         service.source_key.source_revision_id, service.source_key.source_sha256,
                                         service.source_key.stream_index)
    with pytest.raises(MediaPresentationDenied):
        service.image(MediaScope("SOURCE", source=wrong), derivative_id)
    w = row["window"]
    hit_values = dict(query_id="q1", query_sha256="a" * 64, snapshot_sha256="b" * 64,
        compatibility_sha256="c" * 64, generation_id="g1", revision_id="r1", row_id=0,
        expected_ordinal=0, window_fingerprint=row["window_fingerprint"],
        occurrence_id=service.source_key.occurrence_id,
        source_revision_id=service.source_key.source_revision_id, source_sha256=service.source_key.source_sha256,
        stream_index=w["stream_index"], start_pts=w["start_pts"], end_pts_exclusive=w["end_pts_exclusive"],
        timebase_num=w["timebase_num"], timebase_den=w["timebase_den"])
    window_scope = MediaScope("WINDOW", hit=HitKey(**hit_values))
    assert service.card_cover(window_scope)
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
    assert first.image(first_scope, first_id) == second.image(second_scope, second_id)
    for service, admitted, wrong_derivative in ((first, first_scope, second_id),
                                                 (second, second_scope, first_id)):
        with pytest.raises((MediaPresentationDenied, DerivativeDenied)):
            service.image(admitted, wrong_derivative)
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
        service.image(service.default_scope, "frame-0")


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
    monkeypatch.setattr(eg2_model_loader, "load_controlled_local_eg2_runtime",
                        lambda *_a, **_k: pytest.fail("model runtime invoked"))
    opened = []
    original = media_presentation.read_verified_prepared_sample

    def read_one(workload, root, frame_id, scope):
        opened.append(frame_id)
        return original(workload, root, frame_id, scope)

    monkeypatch.setattr(media_presentation, "read_verified_prepared_sample", read_one)
    result = service.card_cover(service.default_scope)
    assert result[:2] == b"\xff\xd8"
    assert opened == ["frame-0"]


def test_cached_read_does_not_open_prepared_artifact(tmp_path, monkeypatch):
    from vip_fvs import media_presentation

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    monkeypatch.setattr(media_presentation, "read_verified_prepared_sample", lambda *_a, **_k: pytest.fail("prepared bytes reopened"))
    assert service.image(service.default_scope, derivative_id)


def test_prepared_artifact_tampering_and_symlink_are_rejected(tmp_path):
    from vip_fvs.media_presentation import MediaPresentationDenied

    service, _, _, _, payload, prepared_root, *_ = _fixture(tmp_path)
    target = prepared_root / "frames/frame-0.png"
    target.write_bytes(payload + b"tamper")
    with pytest.raises(MediaPresentationDenied):
        service.card_cover(service.default_scope)
    target.unlink()
    external = tmp_path / "external.png"
    external.write_bytes(payload)
    target.symlink_to(external)
    with pytest.raises(MediaPresentationDenied):
        service.card_cover(service.default_scope)
