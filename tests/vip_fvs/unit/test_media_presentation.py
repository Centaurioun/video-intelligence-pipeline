from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path

import pytest

from gate0.canonical_json import canonical_bytes
from PIL import Image
from test_ordinary_v2_build import _prepared_workload_mapping


def _fixture(tmp_path: Path, *, expiry: float | None = None):
    from vip_fvs.media_presentation import _issue_synthetic_fixture_authority_for_test, load_media_presentation
    from vip_fvs.ordinary_v2_build import load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256

    image = Image.new("RGB", (8, 6), color=(42, 80, 120))
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    payload = stream.getvalue()
    mapping = _prepared_workload_mapping(frame_artifact_bytes=payload)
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
                         ("occurrence_id", "elsewhere")):
        with pytest.raises(MediaPresentationDenied):
            service.card_cover(MediaScope("WINDOW", hit=HitKey(**dict(hit_values, **{key: changed}))))
    assert row["window_fingerprint"] != ""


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
