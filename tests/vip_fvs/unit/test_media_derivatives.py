from __future__ import annotations

import hashlib
import io
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from PIL import Image
from gate0.canonical_json import canonical_bytes

from test_media_presentation import _fixture, _publish_committed_jpeg


def _image(service, scope=None, sample_id="frame-0", profile="CARD"):
    from vip_fvs.media_presentation_contracts import MediaScope
    scope = scope or MediaScope("SOURCE", source=service.source_key)
    manifest = service.manifest(scope, 8, 0)
    return service.image(scope, sample_id, profile, manifest["manifest_commitment_sha256"])


def test_concurrent_distinct_publications_keep_both_catalog_entries(tmp_path, monkeypatch):
    from vip_fvs import media_derivatives

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    from vip_fvs.media_presentation import MediaPresentationService
    other_instance = MediaPresentationService(service.authority)
    original_catalog = media_derivatives._catalog
    both_read_old_catalog = threading.Barrier(2)

    def synchronized_catalog(authority):
        result = original_catalog(authority)
        try:
            both_read_old_catalog.wait(timeout=0.1)
        except threading.BrokenBarrierError:
            pass
        return result

    monkeypatch.setattr(media_derivatives, "_catalog", synchronized_catalog)
    with ThreadPoolExecutor(max_workers=2) as pool:
        card = pool.submit(service.publish_derivative, "frame-0", "CARD", payload)
        selected = pool.submit(other_instance.publish_derivative, "frame-0", "SELECTED", payload)
        assert card.result(timeout=10) != selected.result(timeout=10)

    monkeypatch.setattr(media_derivatives, "_catalog", original_catalog)
    import json
    entries = json.loads(service.catalog_bytes())["entries"]
    assert len(entries) == 2


def test_concurrent_same_identity_publication_is_deterministic_and_intact(tmp_path):
    import json
    from vip_fvs import media_derivatives

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(service.publish_derivative, "frame-0", "CARD", payload)
        second = pool.submit(service.publish_derivative, "frame-0", "CARD", payload)
        first_id, second_id = first.result(timeout=10), second.result(timeout=10)
    assert first_id == second_id
    assert list(json.loads(service.catalog_bytes())["entries"]) == [first_id]
    assert _image(service)["image_bytes"]


def test_authority_is_revalidated_after_waiting_for_catalog_writer_lock(tmp_path, monkeypatch):
    import fcntl
    import os
    from vip_fvs import media_derivatives, media_presentation

    service, authority, _, _, payload, *_ = _fixture(tmp_path)
    before = service.catalog_bytes()
    parent = service.parent_commitment("frame-0")
    lock_path = tmp_path / "derivatives" / ".media-catalog.lock"
    lock_fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o600)
    real_flock = fcntl.flock
    real_validate = media_presentation._validate_authority
    waiting = threading.Event()
    calls = 0

    def observe_flock(fd, operation):
        if operation == fcntl.LOCK_EX:
            waiting.set()
        return real_flock(fd, operation)

    def expire_after_wait(candidate, *, purpose):
        nonlocal calls
        calls += 1
        if calls > 2:
            raise media_presentation.MediaPresentationDenied("MEDIA_AUTHORITY_EXPIRED")
        return real_validate(candidate, purpose=purpose)

    try:
        real_flock(lock_fd, fcntl.LOCK_EX)
        monkeypatch.setattr(media_derivatives.fcntl, "flock", observe_flock)
        monkeypatch.setattr(media_presentation, "_validate_authority", expire_after_wait)
        with ThreadPoolExecutor(max_workers=1) as pool:
            publication = pool.submit(media_derivatives.publish_derivative, authority, "frame-0", "CARD",
                                      payload, parent)
            assert waiting.wait(timeout=5)
            assert not publication.done()
            real_flock(lock_fd, fcntl.LOCK_UN)
            with pytest.raises(media_derivatives.DerivativeDenied, match="PUBLICATION_FAILED"):
                publication.result(timeout=5)
    finally:
        real_flock(lock_fd, fcntl.LOCK_UN)
        os.close(lock_fd)
    monkeypatch.setattr(media_presentation, "_validate_authority", real_validate)
    assert service.catalog_bytes() == before


def test_reader_observes_complete_old_or_new_catalog_during_publish(tmp_path, monkeypatch):
    from vip_fvs import media_derivatives

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    service.publish_derivative("frame-0", "CARD", payload)
    old = service.catalog_bytes()
    original_rename = media_derivatives.os.rename
    at_catalog_publish = threading.Event()
    resume_publish = threading.Event()

    def pause_catalog_rename(source, target, *, src_dir_fd, dst_dir_fd):
        if target == "catalog.json":
            at_catalog_publish.set()
            assert resume_publish.wait(timeout=5)
        return original_rename(source, target, src_dir_fd=src_dir_fd, dst_dir_fd=dst_dir_fd)

    monkeypatch.setattr(media_derivatives.os, "rename", pause_catalog_rename)
    with ThreadPoolExecutor(max_workers=1) as pool:
        publish = pool.submit(service.publish_derivative, "frame-0", "SELECTED", payload)
        assert at_catalog_publish.wait(timeout=5)
        during = service.catalog_bytes()
        resume_publish.set()
        publish.result(timeout=5)
    new = service.catalog_bytes()
    assert during == old
    assert new != old
    assert media_derivatives._catalog(service.authority)[1]["entries"]


def test_derivative_limits_mime_geometry_and_parent_binding(tmp_path):
    from vip_fvs.media_derivatives import DerivativeDenied, render_derivative

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    valid = render_derivative(payload, "CARD", service.parent_commitment("frame-0"))
    assert valid.metadata["width"] <= 320 and valid.metadata["height"] <= 320
    assert len(valid.raw) <= 40_960
    selected = render_derivative(payload, "SELECTED", service.parent_commitment("frame-0"))
    assert valid.metadata["profile"] != selected.metadata["profile"]
    assert service.publish_derivative("frame-0", "CARD", payload) != service.publish_derivative("frame-0", "SELECTED", payload)
    with pytest.raises(DerivativeDenied):
        render_derivative(payload, "CARD", "bad")
    with pytest.raises(DerivativeDenied):
        render_derivative(b"not an image", "CARD", service.parent_commitment("frame-0"))
    huge = io.BytesIO()
    Image.new("RGB", (1001, 1000)).save(huge, format="PNG")
    with pytest.raises(DerivativeDenied):
        render_derivative(huge.getvalue(), "CARD", service.parent_commitment("frame-0"))

    noisy = Image.effect_noise((960, 960), 100).convert("RGB")
    noisy_raw = io.BytesIO()
    noisy.save(noisy_raw, format="PNG")
    with pytest.raises(DerivativeDenied, match="LIMIT_EXCEEDED"):
        render_derivative(noisy_raw.getvalue(), "SELECTED", service.parent_commitment("frame-0"))


def test_granted_decode_task_ceiling_is_enforced_across_concurrent_publications(tmp_path, monkeypatch):
    import time
    from concurrent.futures import ThreadPoolExecutor

    from test_media_presentation import _signed_media_presentation_grant
    from vip_fvs import media_derivatives
    from vip_fvs.media_presentation import _load_synthetic_media_presentation_grant_for_test

    _, authority, _, _, payload, *_ = _fixture(tmp_path, expiry=int(time.time()) + 120)
    grant, trust, now = _signed_media_presentation_grant(
        authority, ("MEDIA_DERIVATIVE_PUBLISH", "MEDIA_PRESENTATION_READ"),
        limits={"profiles": ("CARD",), "max_encoded_bytes": 40_960,
                "max_decoded_pixels": 1_000_000, "max_parent_bytes": 20 * 1024 * 1024,
                "max_decode_tasks": 1},
    )
    service = _load_synthetic_media_presentation_grant_for_test(
        authority=authority, grant_envelope_bytes=grant, trust_store=trust, now=now)
    entered = threading.Event()
    release = threading.Event()
    original_render = media_derivatives.render_derivative
    calls = 0

    def blocked_render(*args, **kwargs):
        nonlocal calls
        calls += 1
        entered.set()
        assert release.wait(timeout=5)
        return original_render(*args, **kwargs)

    monkeypatch.setattr(media_derivatives, "render_derivative", blocked_render)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(service.publish_derivative, "frame-0", "CARD", payload)
        assert entered.wait(timeout=5)
        second = pool.submit(service.publish_derivative, "frame-0", "CARD", payload)
        with pytest.raises(media_derivatives.DerivativeDenied, match="CONCURRENCY_LIMIT"):
            second.result(timeout=5)
        release.set()
        assert first.result(timeout=5)
    assert calls == 1


def test_catalog_publication_is_atomic_and_cached_read_revalidates_parent(tmp_path, monkeypatch):
    from vip_fvs import media_derivatives
    from vip_fvs.media_presentation import MediaPresentationDenied

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    first_catalog = service.catalog_bytes()
    first_seal = service.catalog_seal_bytes()
    assert _image(service)["image_bytes"]

    original_rename = media_derivatives.os.rename

    def fail_catalog(source, target, *, src_dir_fd, dst_dir_fd):
        if target == "catalog.json":
            raise OSError("injected catalog publication failure")
        return original_rename(source, target, src_dir_fd=src_dir_fd, dst_dir_fd=dst_dir_fd)

    monkeypatch.setattr(media_derivatives.os, "rename", fail_catalog)
    with pytest.raises(media_derivatives.DerivativeDenied):
        media_derivatives.publish_derivative(service.authority, "frame-0", "CARD", payload,
                                             service.parent_commitment("frame-0"))
    assert service.catalog_bytes() == first_catalog
    assert service.catalog_seal_bytes() == first_seal

    import json
    catalog = json.loads(first_catalog)
    catalog["entries"][derivative_id]["parent_commitment_sha256"] = "f" * 64
    from gate0.canonical_json import canonical_bytes
    body = {"schema_id": catalog["schema_id"], "entries": catalog["entries"]}
    catalog["seal_sha256"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    (tmp_path / "derivatives" / "catalog.json").write_bytes(canonical_bytes(catalog))
    with pytest.raises((MediaPresentationDenied, media_derivatives.DerivativeDenied)):
        _image(service)


def test_cached_derivative_is_bound_to_authorized_source_occurrence(tmp_path):
    from vip_fvs.media_presentation_contracts import MediaScope, SourceKey
    from vip_fvs.media_presentation import MediaPresentationDenied

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    source = service.source_key
    other = SourceKey(source.catalog_sha256, "different-occurrence", source.source_revision_id,
                      source.source_sha256, source.stream_index)
    with pytest.raises(MediaPresentationDenied):
        service.image(MediaScope("SOURCE", source=other), "frame-0", "CARD", "0" * 64)


@pytest.mark.parametrize("field,value", [("mime", "image/png"), ("width", 777)])
def test_cached_derivative_rejects_tampered_mime_and_geometry(tmp_path, field, value):
    import json
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.media_derivatives import DerivativeDenied
    from vip_fvs.media_presentation import MediaPresentationDenied

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    catalog = json.loads(service.catalog_bytes())
    catalog["entries"][derivative_id][field] = value
    body = {"schema_id": catalog["schema_id"], "entries": catalog["entries"]}
    catalog["seal_sha256"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    (tmp_path / "derivatives" / "catalog.json").write_bytes(canonical_bytes(catalog))
    with pytest.raises((DerivativeDenied, MediaPresentationDenied)):
        _image(service)


def test_cached_derivative_rejects_symlink_and_digest_tampering(tmp_path):
    from vip_fvs.media_derivatives import DerivativeDenied

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    catalog = __import__("json").loads(service.catalog_bytes())
    target = tmp_path / "derivatives" / catalog["entries"][derivative_id]["relative_path"]
    target.write_bytes(target.read_bytes() + b"tamper")
    with pytest.raises(DerivativeDenied):
        _image(service)
    target.unlink()
    outside = tmp_path / "outside.jpg"
    outside.write_bytes(payload)
    target.symlink_to(outside)
    with pytest.raises(DerivativeDenied):
        _image(service)


@pytest.mark.parametrize("profile,size,allowed", [
    ("CARD", (320, 180), True), ("CARD", (321, 180), False),
    ("CARD", (180, 321), False), ("SELECTED", (960, 540), True),
    ("SELECTED", (961, 540), False), ("SELECTED", (540, 961), False),
])
def test_actual_derivative_read_enforces_profile_long_edge_bound(tmp_path, profile, size, allowed):
    from vip_fvs.media_derivatives import DerivativeDenied, read_derivative

    service, _, *_ = _fixture(tmp_path)
    derivative_id = _publish_committed_jpeg(service, tmp_path, profile, size)
    if allowed:
        assert read_derivative(service.authority, derivative_id, service.default_scope)
    else:
        with pytest.raises(DerivativeDenied):
            read_derivative(service.authority, derivative_id, service.default_scope)


def test_actual_derivative_read_refuses_unknown_profile(tmp_path):
    from vip_fvs.media_derivatives import DerivativeDenied, read_derivative

    service, *_ = _fixture(tmp_path)
    derivative_id = _publish_committed_jpeg(service, tmp_path, "CARD", (320, 180))
    catalog = __import__("json").loads(service.catalog_bytes())
    entry = catalog["entries"].pop(derivative_id)
    entry["profile"] = "UNKNOWN"
    render = {key: entry[key] for key in ("mime", "width", "height", "artifact_sha256")}
    identity = {"source": entry["source"], "window": entry["window"], "sample_id": entry["sample_id"],
                "parent_commitment_sha256": entry["parent_commitment_sha256"], "profile": "UNKNOWN",
                "render": render}
    unknown_id = hashlib.sha256(canonical_bytes(identity)).hexdigest()
    entry["render"] = render
    entry["relative_path"] = f"{unknown_id}.jpg"
    catalog["entries"][unknown_id] = entry
    body = {"schema_id": catalog["schema_id"], "entries": catalog["entries"]}
    catalog["seal_sha256"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    root = __import__("pathlib").Path(tmp_path) / "derivatives"
    (root / f"{unknown_id}.jpg").write_bytes((root / f"{derivative_id}.jpg").read_bytes())
    (root / "catalog.json").write_bytes(canonical_bytes(catalog))
    with pytest.raises(DerivativeDenied):
        read_derivative(service.authority, unknown_id, service.default_scope)
