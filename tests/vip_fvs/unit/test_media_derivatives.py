from __future__ import annotations

import hashlib
import io

import pytest
from PIL import Image

from test_media_presentation import _fixture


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


def test_catalog_publication_is_atomic_and_cached_read_revalidates_parent(tmp_path, monkeypatch):
    from vip_fvs import media_derivatives
    from vip_fvs.media_presentation import MediaPresentationDenied

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    first_catalog = service.catalog_bytes()
    first_seal = service.catalog_seal_bytes()
    assert service.image(service.default_scope, derivative_id)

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
        service.image(service.default_scope, derivative_id)


def test_cached_derivative_is_bound_to_authorized_source_occurrence(tmp_path):
    from vip_fvs.media_presentation_contracts import MediaScope, SourceKey
    from vip_fvs.media_presentation import MediaPresentationDenied

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    source = service.source_key
    other = SourceKey(source.catalog_sha256, "different-occurrence", source.source_revision_id,
                      source.source_sha256, source.stream_index)
    with pytest.raises(MediaPresentationDenied):
        service.image(MediaScope("SOURCE", source=other), derivative_id)


@pytest.mark.parametrize("field,value", [("mime", "image/png"), ("width", 777)])
def test_cached_derivative_rejects_tampered_mime_and_geometry(tmp_path, field, value):
    import json
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.media_derivatives import DerivativeDenied

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    catalog = json.loads(service.catalog_bytes())
    catalog["entries"][derivative_id][field] = value
    body = {"schema_id": catalog["schema_id"], "entries": catalog["entries"]}
    catalog["seal_sha256"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    (tmp_path / "derivatives" / "catalog.json").write_bytes(canonical_bytes(catalog))
    with pytest.raises(DerivativeDenied):
        service.image(service.default_scope, derivative_id)


def test_cached_derivative_rejects_symlink_and_digest_tampering(tmp_path):
    from vip_fvs.media_derivatives import DerivativeDenied

    service, _, _, _, payload, *_ = _fixture(tmp_path)
    derivative_id = service.publish_derivative("frame-0", "CARD", payload)
    catalog = __import__("json").loads(service.catalog_bytes())
    target = tmp_path / "derivatives" / catalog["entries"][derivative_id]["relative_path"]
    target.write_bytes(target.read_bytes() + b"tamper")
    with pytest.raises(DerivativeDenied):
        service.image(service.default_scope, derivative_id)
    target.unlink()
    outside = tmp_path / "outside.jpg"
    outside.write_bytes(payload)
    target.symlink_to(outside)
    with pytest.raises(DerivativeDenied):
        service.image(service.default_scope, derivative_id)
