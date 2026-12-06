"""TDD unit tests for NT5-P1 server-owned reference admission & media validation (F69-02)."""
from __future__ import annotations

import hashlib
import io
import os
from pathlib import Path

from PIL import Image
import pytest


def _png_bytes(color: tuple[int, int, int], size: tuple[int, int] = (16, 16)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="PNG")
    return buf.getvalue()


def _animated_gif_bytes() -> bytes:
    buf = io.BytesIO()
    f0 = Image.new("RGB", (8, 8), (200, 10, 10))
    f1 = Image.new("RGB", (8, 8), (10, 200, 10))
    f0.save(buf, format="GIF", save_all=True, append_images=[f1], duration=100, loop=0)
    return buf.getvalue()


def test_f69_02_image_admission_success_and_path_free_public_projection(tmp_path: Path) -> None:
    from vip_fvs.query_modality import QueryModality, ReferenceQuery
    from vip_fvs.reference_admission import (
        ReferenceAdmissionLimits,
        RegisteredReferenceEntry,
        ServerReferenceRegistry,
        admit_reference_image,
        project_public_reference_result,
    )

    ref_root = tmp_path / "refs"
    ref_root.mkdir()
    raw = _png_bytes((220, 20, 20), (16, 16))
    sha = hashlib.sha256(raw).hexdigest()
    img_path = ref_root / "ref_img.png"
    img_path.write_bytes(raw)

    registry = ServerReferenceRegistry(
        allowed_roots=(ref_root,),
        entries={
            "ref-img-1": RegisteredReferenceEntry(
                reference_id="ref-img-1",
                modality=QueryModality.IMAGE_REFERENCE,
                relative_path="ref_img.png",
                expected_sha256=sha,
                source_revision_id="src-rev-1",
                provenance_ref="prov-1",
                authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
                lifecycle_state="ACTIVE",
                synthetic_only=True,
            )
        },
    )
    req = ReferenceQuery(reference_id="ref-img-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    admitted = admit_reference_image(req, registry=registry, limits=ReferenceAdmissionLimits())
    assert admitted.media_sha256 == sha
    assert admitted.width == 16 and admitted.height == 16
    assert admitted.evidence_classification == "SYNTHETIC_FIXTURE"

    pub = project_public_reference_result(admitted)
    assert str(tmp_path) not in str(pub)
    assert "ref_img.png" not in str(pub)
    assert pub["reference_id"] == "ref-img-1"
    assert pub["media_sha256"] == sha


def test_f69_02_registry_lifecycle_traversal_symlinks_and_digest_refusals(tmp_path: Path) -> None:
    from vip_fvs.query_modality import QueryModality, ReferenceQuery
    from vip_fvs.reference_admission import (
        ReferenceAdmissionLimits,
        RegisteredReferenceEntry,
        ServerReferenceRegistry,
        admit_reference_image,
    )

    ref_root = tmp_path / "refs"
    ref_root.mkdir()
    raw = _png_bytes((10, 20, 200), (16, 16))
    sha = hashlib.sha256(raw).hexdigest()
    (ref_root / "ok.png").write_bytes(raw)

    def _reg(rel: str = "ok.png", exp_sha: str = sha, state: str = "ACTIVE", rev: str = "src-rev-1"):
        return ServerReferenceRegistry(
            allowed_roots=(ref_root,),
            entries={
                "ref-1": RegisteredReferenceEntry(
                    reference_id="ref-1",
                    modality=QueryModality.IMAGE_REFERENCE,
                    relative_path=rel,
                    expected_sha256=exp_sha,
                    source_revision_id=rev,
                    provenance_ref="prov-1",
                    authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
                    lifecycle_state=state,
                    synthetic_only=True,
                )
            },
        )

    req = ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")

    # Unregistered
    with pytest.raises(ValueError, match="REFERENCE_NOT_REGISTERED"):
        admit_reference_image(
            ReferenceQuery(reference_id="missing", provenance_ref="prov-1", source_revision_ref="src-rev-1"),
            registry=_reg(),
        )

    # Revoked / stale
    with pytest.raises(ValueError, match="REFERENCE_NOT_ACTIVE"):
        admit_reference_image(req, registry=_reg(state="REVOKED"))

    # Mismatched source_revision_ref
    with pytest.raises(ValueError, match="REFERENCE_PROVENANCE_MISMATCH"):
        admit_reference_image(
            ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="wrong-rev"),
            registry=_reg(),
        )

    # Root escape / traversal
    with pytest.raises(ValueError, match="REFERENCE_PATH_ESCAPE_REFUSED|VISUAL_EVIDENCE_PATH_ESCAPE"):
        admit_reference_image(req, registry=_reg(rel="../outside.png"))

    # Symlink refused
    outside = tmp_path / "outside.png"
    outside.write_bytes(raw)
    sym = ref_root / "sym.png"
    os.symlink(outside, sym)
    with pytest.raises(ValueError, match="VISUAL_EVIDENCE_SYMLINK_REFUSED|REFERENCE_SYMLINK_REFUSED"):
        admit_reference_image(req, registry=_reg(rel="sym.png"))

    # Digest mismatch (also covers content substitution between registration and read)
    with pytest.raises(ValueError, match="REFERENCE_DIGEST_MISMATCH"):
        admit_reference_image(req, registry=_reg(exp_sha="0" * 64))

    # Compressed limit
    with pytest.raises(ValueError, match="REFERENCE_LIMIT_EXCEEDED"):
        admit_reference_image(req, registry=_reg(), limits=ReferenceAdmissionLimits(max_image_compressed_bytes=10))

    # Decoded pixel limit
    with pytest.raises(ValueError, match="REFERENCE_LIMIT_EXCEEDED"):
        admit_reference_image(req, registry=_reg(), limits=ReferenceAdmissionLimits(max_image_pixels=100))

    # Animated / multi-frame & malformed image refused
    (ref_root / "anim.gif").write_bytes(_animated_gif_bytes())
    anim_sha = hashlib.sha256((ref_root / "anim.gif").read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="REFERENCE_IMAGE_MULTIFRAME_REFUSED"):
        admit_reference_image(req, registry=_reg(rel="anim.gif", exp_sha=anim_sha))

    (ref_root / "bad.png").write_bytes(b"not-an-image")
    bad_sha = hashlib.sha256(b"not-an-image").hexdigest()
    with pytest.raises(ValueError, match="REFERENCE_IMAGE_MALFORMED"):
        admit_reference_image(req, registry=_reg(rel="bad.png", exp_sha=bad_sha))


def test_f69_02_video_ordered_frame_admission_and_native_pts_validation(tmp_path: Path) -> None:
    from vip_fvs.query_modality import CoarseReferenceInterval, QueryModality, ReferenceQuery
    from vip_fvs.reference_admission import (
        ReferenceFrameSpec,
        RegisteredReferenceEntry,
        ServerReferenceRegistry,
        admit_reference_video_window,
    )
    from vip_fvs.visual_rag_contracts import RationalTimebase

    ref_root = tmp_path / "vrefs"
    ref_root.mkdir()
    r0 = _png_bytes((200, 10, 10), (16, 16))
    r1 = _png_bytes((10, 200, 10), (16, 16))
    s0 = hashlib.sha256(r0).hexdigest()
    s1 = hashlib.sha256(r1).hexdigest()
    (ref_root / "f0.png").write_bytes(r0)
    (ref_root / "f1.png").write_bytes(r1)

    tb = RationalTimebase(1, 1000)
    frames = (
        ReferenceFrameSpec(frame_id="f0", relative_path="f0.png", expected_sha256=s0, pts=0),
        ReferenceFrameSpec(frame_id="f1", relative_path="f1.png", expected_sha256=s1, pts=1000),
    )
    registry = ServerReferenceRegistry(
        allowed_roots=(ref_root,),
        entries={
            "ref-vid-1": RegisteredReferenceEntry(
                reference_id="ref-vid-1",
                modality=QueryModality.VIDEO_REFERENCE,
                relative_path="f0.png",
                expected_sha256=s0,
                source_revision_id="src-rev-1",
                provenance_ref="prov-1",
                authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
                lifecycle_state="ACTIVE",
                synthetic_only=True,
                stream_index=0,
                timebase=tb,
                start_pts=0,
                end_pts_exclusive=2000,
                sampling_policy_id="ordered-2frame-v1",
                sampling_policy_version=1,
                frames=frames,
            )
        },
    )
    req = ReferenceQuery(
        reference_id="ref-vid-1",
        provenance_ref="prov-1",
        source_revision_ref="src-rev-1",
        interval=CoarseReferenceInterval(0.0, 2.0, "seconds"),
    )
    admitted = admit_reference_video_window(req, registry=registry)
    assert len(admitted.ordered_frames) == 2
    assert admitted.coarse_interval_is_native_pts is False
    assert admitted.evidence_classification == "SYNTHETIC_FIXTURE"

    # Non-increasing PTS refused
    bad_pts_entry = RegisteredReferenceEntry(
        **{
            **registry.entries["ref-vid-1"].__dict__,
            "frames": (
                ReferenceFrameSpec(frame_id="f0", relative_path="f0.png", expected_sha256=s0, pts=1000),
                ReferenceFrameSpec(frame_id="f1", relative_path="f1.png", expected_sha256=s1, pts=1000),
            ),
        }
    )
    with pytest.raises(ValueError, match="REFERENCE_VIDEO_PTS_INVALID"):
        admit_reference_video_window(
            req,
            registry=ServerReferenceRegistry(allowed_roots=(ref_root,), entries={"ref-vid-1": bad_pts_entry}),
        )


def test_f70_02_03_05_06_scope_immutability_predecode_budget_and_safe_projection(tmp_path: Path) -> None:
    from vip_fvs.query_modality import QueryModality, ReferenceQuery
    from vip_fvs.reference_admission import (
        ReferenceAdmissionLimits,
        RegisteredReferenceEntry,
        ServerReferenceRegistry,
        admit_reference_image,
        project_public_reference_result,
    )

    ref_root = tmp_path / "refs"
    ref_root.mkdir()
    raw = _png_bytes((220, 20, 20), (16, 16))
    sha = hashlib.sha256(raw).hexdigest()
    (ref_root / "ok.png").write_bytes(raw)

    # F70-02: non-synthetic or unauthorized scope refused BEFORE any file I/O
    non_synth_reg = ServerReferenceRegistry(
        allowed_roots=(ref_root,),
        entries={
            "ref-1": RegisteredReferenceEntry(
                reference_id="ref-1",
                modality=QueryModality.IMAGE_REFERENCE,
                relative_path="nonexistent.png",
                expected_sha256=sha,
                source_revision_id="src-rev-1",
                provenance_ref="prov-1",
                authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
                synthetic_only=False,
            )
        },
    )
    req = ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    with pytest.raises(PermissionError, match="REFERENCE_SCOPE_NOT_AUTHORIZED"):
        admit_reference_image(req, registry=non_synth_reg)

    # F70-03: admitted image exposes immutable verified_image_bytes (no mutable PIL.Image.Image)
    ok_reg = ServerReferenceRegistry(
        allowed_roots=(ref_root,),
        entries={
            "ref-1": RegisteredReferenceEntry(
                reference_id="ref-1",
                modality=QueryModality.IMAGE_REFERENCE,
                relative_path="ok.png",
                expected_sha256=sha,
                source_revision_id="src-rev-1",
                provenance_ref="prov-1",
                authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
                synthetic_only=True,
            )
        },
    )
    admitted = admit_reference_image(req, registry=ok_reg)
    assert isinstance(admitted.verified_image_bytes, bytes)
    assert not hasattr(admitted, "image")

    # F70-05: invalid ReferenceAdmissionLimits rejected
    with pytest.raises(ValueError, match="REFERENCE_LIMITS_INVALID"):
        ReferenceAdmissionLimits(max_image_compressed_bytes=0)
    with pytest.raises(ValueError, match="REFERENCE_LIMITS_INVALID"):
        ReferenceAdmissionLimits(max_video_duration_seconds=float("nan"))

    # F70-06: malformed public identifier with path separator refused in project_public_reference_result
    bad_rev_reg = ServerReferenceRegistry(
        allowed_roots=(ref_root,),
        entries={
            "ref-1": RegisteredReferenceEntry(
                reference_id="ref-1",
                modality=QueryModality.IMAGE_REFERENCE,
                relative_path="ok.png",
                expected_sha256=sha,
                source_revision_id="/etc/passwd",
                provenance_ref="prov-1",
                authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
                synthetic_only=True,
            )
        },
    )
    bad_req = ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="/etc/passwd")
    with pytest.raises(ValueError, match="REFERENCE_IDENTITY_INVALID"):
        admit_reference_image(bad_req, registry=bad_rev_reg)
