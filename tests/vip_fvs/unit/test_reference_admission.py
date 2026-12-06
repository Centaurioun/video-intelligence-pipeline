"""TDD unit tests for NT5-P1 server-owned reference admission & media validation (F69-02)."""
from __future__ import annotations

import hashlib
import io
import os
from pathlib import Path

from PIL import Image
import pytest
from vip_fvs.reference_admission import compute_registry_snapshot_sha256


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
    admitted = admit_reference_image(req, registry=registry, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(registry), limits=ReferenceAdmissionLimits())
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
        r_unreg = _reg()
        admit_reference_image(
            ReferenceQuery(reference_id="missing", provenance_ref="prov-1", source_revision_ref="src-rev-1"),
            registry=r_unreg,
            expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(r_unreg),
        )

    # Revoked / stale
    with pytest.raises(ValueError, match="REFERENCE_NOT_ACTIVE"):
        r_rev = _reg(state="REVOKED")
        admit_reference_image(req, registry=r_rev, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(r_rev))

    # Mismatched source_revision_ref
    with pytest.raises(ValueError, match="REFERENCE_PROVENANCE_MISMATCH"):
        admit_reference_image(
            ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="wrong-rev"),
            registry=_reg(),
            expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(_reg()),
        )

    # Root escape / traversal
    with pytest.raises(ValueError, match="REFERENCE_PATH_ESCAPE_REFUSED|VISUAL_EVIDENCE_PATH_ESCAPE"):
        r_esc = _reg(rel="../outside.png")
        admit_reference_image(req, registry=r_esc, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(r_esc))

    # Symlink refused
    outside = tmp_path / "outside.png"
    outside.write_bytes(raw)
    sym = ref_root / "sym.png"
    os.symlink(outside, sym)
    with pytest.raises(ValueError, match="VISUAL_EVIDENCE_SYMLINK_REFUSED|REFERENCE_SYMLINK_REFUSED"):
        r_sym = _reg(rel="sym.png")
        admit_reference_image(req, registry=r_sym, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(r_sym))

    # Digest mismatch (also covers content substitution between registration and read)
    with pytest.raises(ValueError, match="REFERENCE_DIGEST_MISMATCH"):
        r_dig = _reg(exp_sha="0" * 64)
        admit_reference_image(req, registry=r_dig, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(r_dig))

    # Compressed limit
    with pytest.raises(ValueError, match="REFERENCE_LIMIT_EXCEEDED"):
        r_lim = _reg()
        admit_reference_image(req, registry=r_lim, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(r_lim), limits=ReferenceAdmissionLimits(max_image_compressed_bytes=10))

    # Decoded pixel limit
    with pytest.raises(ValueError, match="REFERENCE_LIMIT_EXCEEDED"):
        r_pix = _reg()
        admit_reference_image(req, registry=r_pix, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(r_pix), limits=ReferenceAdmissionLimits(max_image_pixels=100))

    # Animated / multi-frame & malformed image refused
    (ref_root / "anim.gif").write_bytes(_animated_gif_bytes())
    anim_sha = hashlib.sha256((ref_root / "anim.gif").read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="REFERENCE_IMAGE_MULTIFRAME_REFUSED"):
        r_anim = _reg(rel="anim.gif", exp_sha=anim_sha)
        admit_reference_image(req, registry=r_anim, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(r_anim))

    (ref_root / "bad.png").write_bytes(b"not-an-image")
    bad_sha = hashlib.sha256(b"not-an-image").hexdigest()
    with pytest.raises(ValueError, match="REFERENCE_IMAGE_MALFORMED"):
        r_bad = _reg(rel="bad.png", exp_sha=bad_sha)
        admit_reference_image(req, registry=r_bad, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(r_bad))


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

    entry, _ = _make_video_entry_and_manifest(ref_root, s0=s0, s1=s1)
    registry = ServerReferenceRegistry(
        allowed_roots={"root_0": ref_root},
        entries={"ref-vid-1": entry},
    )
    req = ReferenceQuery(
        reference_id="ref-vid-1",
        provenance_ref="prov-1",
        source_revision_ref="src-rev-1",
        interval=CoarseReferenceInterval(0.0, 2.0, "seconds"),
    )
    admitted = admit_reference_video_window(req, registry=registry, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(registry))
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
        r_bad_pts = ServerReferenceRegistry(allowed_roots=(ref_root,), entries={"ref-vid-1": bad_pts_entry})
        admit_reference_video_window(
            req,
            registry=r_bad_pts,
            expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(r_bad_pts),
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
        admit_reference_image(req, registry=non_synth_reg, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(non_synth_reg))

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
    admitted = admit_reference_image(req, registry=ok_reg, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(ok_reg))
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
        admit_reference_image(bad_req, registry=bad_rev_reg, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(bad_rev_reg))


def _make_video_entry_and_manifest(
    ref_root: Path,
    *,
    s0: str,
    s1: str,
    source_sha256: str = "d" * 64,
    occurrence_id: str = "occ-1",
    source_revision_id: str = "src-rev-1",
    stream_index: int = 0,
    pts0: int = 0,
    pts1: int = 1000,
    tb_num: int = 1,
    tb_den: int = 1000,
    start_pts: int = 0,
    end_pts_exclusive: int = 2000,
    construction_id: str = "ordered-window-v1",
    sampling_policy_id: str = "ordered-2frame-v1",
    sampling_policy_version: int = 1,
    frame_ids: tuple[str, str] = ("f0", "f1"),
    root_id: str = "root_0",
):
    from vip_fvs.query_modality import QueryModality
    from vip_fvs.reference_admission import (
        ReferenceFrameSpec,
        RegisteredReferenceEntry,
        compute_video_reference_manifest_sha256,
    )
    from vip_fvs.visual_rag_contracts import RationalTimebase

    tb = RationalTimebase(tb_num, tb_den)
    frames = (
        ReferenceFrameSpec(frame_id=frame_ids[0], relative_path="f0.png", expected_sha256=s0, pts=pts0),
        ReferenceFrameSpec(frame_id=frame_ids[1], relative_path="f1.png", expected_sha256=s1, pts=pts1),
    )
    manifest_sha = compute_video_reference_manifest_sha256(
        source_sha256=source_sha256,
        source_revision_id=source_revision_id,
        occurrence_id=occurrence_id,
        stream_index=stream_index,
        timebase=tb,
        start_pts=start_pts,
        end_pts_exclusive=end_pts_exclusive,
        construction_id=construction_id,
        sampling_policy_id=sampling_policy_id,
        sampling_policy_version=sampling_policy_version,
        frames=frames,
    )
    entry = RegisteredReferenceEntry(
        reference_id="ref-vid-1",
        modality=QueryModality.VIDEO_REFERENCE,
        relative_path="f0.png",
        expected_sha256=s0,
        expected_manifest_sha256=manifest_sha,
        source_revision_id=source_revision_id,
        source_sha256=source_sha256,
        occurrence_id=occurrence_id,
        provenance_ref="prov-1",
        authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
        lifecycle_state="ACTIVE",
        synthetic_only=True,
        root_id=root_id,
        stream_index=stream_index,
        timebase=tb,
        start_pts=start_pts,
        end_pts_exclusive=end_pts_exclusive,
        construction_id=construction_id,
        sampling_policy_id=sampling_policy_id,
        sampling_policy_version=sampling_policy_version,
        frames=frames,
    )
    return entry, manifest_sha


def test_video_manifest_expected_commitment_required(tmp_path: Path) -> None:
    from vip_fvs.query_modality import QueryModality, ReferenceQuery
    from vip_fvs.reference_admission import ServerReferenceRegistry, admit_reference_video_window

    ref_root = tmp_path / "vrefs"
    ref_root.mkdir()
    r0 = _png_bytes((200, 10, 10), (16, 16))
    s0 = hashlib.sha256(r0).hexdigest()
    (ref_root / "f0.png").write_bytes(r0)
    (ref_root / "f1.png").write_bytes(r0)
    entry, _ = _make_video_entry_and_manifest(ref_root, s0=s0, s1=s0)
    no_commit = type(entry)(**{**entry.__dict__, "expected_manifest_sha256": None})
    reg = ServerReferenceRegistry(allowed_roots={"root_0": ref_root}, entries={"ref-vid-1": no_commit})
    req = ReferenceQuery(reference_id="ref-vid-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    with pytest.raises(ValueError, match="REFERENCE_MANIFEST_COMMITMENT_REQUIRED"):
        admit_reference_video_window(req, registry=reg, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(reg))


def test_video_manifest_valid_commitment_admitted(tmp_path: Path) -> None:
    from vip_fvs.query_modality import ReferenceQuery
    from vip_fvs.reference_admission import ServerReferenceRegistry, admit_reference_video_window

    ref_root = tmp_path / "vrefs"
    ref_root.mkdir()
    r0 = _png_bytes((200, 10, 10), (16, 16))
    s0 = hashlib.sha256(r0).hexdigest()
    (ref_root / "f0.png").write_bytes(r0)
    (ref_root / "f1.png").write_bytes(r0)
    entry, manifest_sha = _make_video_entry_and_manifest(ref_root, s0=s0, s1=s0)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": ref_root}, entries={"ref-vid-1": entry})
    req = ReferenceQuery(reference_id="ref-vid-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    admitted = admit_reference_video_window(req, registry=reg, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(reg))
    assert admitted.manifest_sha256 == manifest_sha


@pytest.mark.parametrize("tamper_field", ["source_sha256", "stream_index", "pts1", "sampling_policy_version"])
def test_video_manifest_stale_commitment_rejects_metadata_tampering(tmp_path: Path, tamper_field: str) -> None:
    from vip_fvs.query_modality import ReferenceQuery
    from vip_fvs.reference_admission import ServerReferenceRegistry, admit_reference_video_window

    ref_root = tmp_path / "vrefs"
    ref_root.mkdir()
    r0 = _png_bytes((200, 10, 10), (16, 16))
    s0 = hashlib.sha256(r0).hexdigest()
    (ref_root / "f0.png").write_bytes(r0)
    (ref_root / "f1.png").write_bytes(r0)
    entry, orig_sha = _make_video_entry_and_manifest(ref_root, s0=s0, s1=s0)
    kwargs = {**entry.__dict__}
    if tamper_field == "source_sha256":
        kwargs["source_sha256"] = "e" * 64
    elif tamper_field == "stream_index":
        kwargs["stream_index"] = 1
    elif tamper_field == "pts1":
        kwargs["frames"] = (entry.frames[0], type(entry.frames[1])(**{**entry.frames[1].__dict__, "pts": 1500}))
    elif tamper_field == "sampling_policy_version":
        kwargs["sampling_policy_version"] = 2
    kwargs["expected_manifest_sha256"] = orig_sha
    tampered = type(entry)(**kwargs)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": ref_root}, entries={"ref-vid-1": tampered})
    req = ReferenceQuery(reference_id="ref-vid-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    with pytest.raises(ValueError, match="REFERENCE_MANIFEST_DIGEST_MISMATCH"):
        admit_reference_video_window(req, registry=reg, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(reg))


def test_video_missing_source_identity_refused(tmp_path: Path) -> None:
    from vip_fvs.query_modality import ReferenceQuery
    from vip_fvs.reference_admission import ServerReferenceRegistry, admit_reference_video_window

    ref_root = tmp_path / "vrefs"
    ref_root.mkdir()
    r0 = _png_bytes((200, 10, 10), (16, 16))
    s0 = hashlib.sha256(r0).hexdigest()
    (ref_root / "f0.png").write_bytes(r0)
    (ref_root / "f1.png").write_bytes(r0)
    entry, _ = _make_video_entry_and_manifest(ref_root, s0=s0, s1=s0)
    bad = type(entry)(**{**entry.__dict__, "source_sha256": None})
    reg = ServerReferenceRegistry(allowed_roots={"root_0": ref_root}, entries={"ref-vid-1": bad})
    req = ReferenceQuery(reference_id="ref-vid-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    with pytest.raises(ValueError, match="REFERENCE_VIDEO_METADATA_INVALID"):
        admit_reference_video_window(req, registry=reg, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(reg))


def test_registered_root_does_not_fallback(tmp_path: Path) -> None:
    from vip_fvs.query_modality import QueryModality, ReferenceQuery
    from vip_fvs.reference_admission import RegisteredReferenceEntry, ServerReferenceRegistry, admit_reference_image

    root_a = tmp_path / "root_a"
    root_b = tmp_path / "root_b"
    root_a.mkdir()
    root_b.mkdir()
    raw = _png_bytes((10, 10, 200), (16, 16))
    sha = hashlib.sha256(raw).hexdigest()
    # Place file ONLY in root_b while entry is bound to root_a
    (root_b / "img.png").write_bytes(raw)
    reg = ServerReferenceRegistry(
        allowed_roots={"root_a": root_a, "root_b": root_b},
        entries={
            "ref-1": RegisteredReferenceEntry(
                reference_id="ref-1",
                modality=QueryModality.IMAGE_REFERENCE,
                relative_path="img.png",
                expected_sha256=sha,
                source_revision_id="src-rev-1",
                provenance_ref="prov-1",
                authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
                synthetic_only=True,
                root_id="root_a",
            )
        },
    )
    req = ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    with pytest.raises(ValueError, match="REFERENCE_UNREADABLE"):
        admit_reference_image(req, registry=reg, expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(reg))


def test_registry_snapshot_commitment_mismatch_refused(tmp_path: Path) -> None:
    from vip_fvs.query_modality import QueryModality
    from vip_fvs.reference_admission import RegisteredReferenceEntry, ServerReferenceRegistry, verify_registry_snapshot

    root_a = tmp_path / "root_a"
    root_a.mkdir()
    reg = ServerReferenceRegistry(
        allowed_roots={"root_a": root_a},
        entries={
            "ref-1": RegisteredReferenceEntry(
                reference_id="ref-1",
                modality=QueryModality.IMAGE_REFERENCE,
                relative_path="img.png",
                expected_sha256="a" * 64,
                source_revision_id="src-rev-1",
                provenance_ref="prov-1",
                authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
                synthetic_only=True,
                root_id="root_a",
            )
        },
    )
    with pytest.raises(ValueError, match="REFERENCE_REGISTRY_DIGEST_MISMATCH"):
        verify_registry_snapshot(reg, expected_snapshot_sha256="0" * 64)


def test_public_error_projection_does_not_leak_paths(tmp_path: Path) -> None:
    from vip_fvs.reference_admission import project_public_reference_error

    err = project_public_reference_error(ValueError(f"failed at {tmp_path}/secret.png"))
    assert err["status"] == "ERROR"
    assert str(tmp_path) not in err["error_code"]
    assert err["error_code"] == "REFERENCE_ADMISSION_FAILED"


def test_image_admission_requires_trusted_registry_commitment(tmp_path: Path) -> None:
    from vip_fvs.query_modality import QueryModality, ReferenceQuery
    from vip_fvs.reference_admission import RegisteredReferenceEntry, ServerReferenceRegistry, admit_reference_image

    ref_root = tmp_path / "refs"
    ref_root.mkdir()
    raw = _png_bytes((10, 20, 30), (16, 16))
    sha = hashlib.sha256(raw).hexdigest()
    (ref_root / "img.png").write_bytes(raw)
    reg = ServerReferenceRegistry(
        allowed_roots={"root_0": ref_root},
        entries={
            "ref-1": RegisteredReferenceEntry(
                reference_id="ref-1", modality=QueryModality.IMAGE_REFERENCE, relative_path="img.png",
                expected_sha256=sha, source_revision_id="src-rev-1", provenance_ref="prov-1",
                authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT", synthetic_only=True,
            )
        },
    )
    req = ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    with pytest.raises(TypeError):
        admit_reference_image(req, registry=reg)  # type: ignore[call-arg]


def test_video_admission_requires_trusted_registry_commitment(tmp_path: Path) -> None:
    from vip_fvs.query_modality import ReferenceQuery
    from vip_fvs.reference_admission import ServerReferenceRegistry, admit_reference_video_window

    ref_root = tmp_path / "vrefs"
    ref_root.mkdir()
    r0 = _png_bytes((10, 20, 30), (16, 16))
    s0 = hashlib.sha256(r0).hexdigest()
    (ref_root / "f0.png").write_bytes(r0)
    (ref_root / "f1.png").write_bytes(r0)
    entry, _ = _make_video_entry_and_manifest(ref_root, s0=s0, s1=s0)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": ref_root}, entries={"ref-vid-1": entry})
    req = ReferenceQuery(reference_id="ref-vid-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    with pytest.raises(TypeError):
        admit_reference_video_window(req, registry=reg)  # type: ignore[call-arg]


def test_image_admission_rejects_wrong_registry_commitment_before_io(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import vip_fvs.reference_admission as ra
    from vip_fvs.query_modality import QueryModality, ReferenceQuery

    ref_root = tmp_path / "refs"
    ref_root.mkdir()
    raw = _png_bytes((10, 20, 30), (16, 16))
    sha = hashlib.sha256(raw).hexdigest()
    (ref_root / "img.png").write_bytes(raw)
    reg = ra.ServerReferenceRegistry(
        allowed_roots={"root_0": ref_root},
        entries={
            "ref-1": ra.RegisteredReferenceEntry(
                reference_id="ref-1", modality=QueryModality.IMAGE_REFERENCE, relative_path="img.png",
                expected_sha256=sha, source_revision_id="src-rev-1", provenance_ref="prov-1",
                authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT", synthetic_only=True,
            )
        },
    )
    calls = 0
    orig = ra._read_from_bound_root
    def _spy(*a, **kw):
        nonlocal calls
        calls += 1
        return orig(*a, **kw)
    monkeypatch.setattr(ra, "_read_from_bound_root", _spy)
    req = ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    with pytest.raises(ValueError, match="REFERENCE_REGISTRY_DIGEST_MISMATCH"):
        ra.admit_reference_image(req, registry=reg, expected_registry_snapshot_sha256="0" * 64)
    assert calls == 0


def test_video_admission_rejects_wrong_registry_commitment_before_io(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import vip_fvs.reference_admission as ra
    from vip_fvs.query_modality import ReferenceQuery

    ref_root = tmp_path / "vrefs"
    ref_root.mkdir()
    r0 = _png_bytes((10, 20, 30), (16, 16))
    s0 = hashlib.sha256(r0).hexdigest()
    (ref_root / "f0.png").write_bytes(r0)
    (ref_root / "f1.png").write_bytes(r0)
    entry, _ = _make_video_entry_and_manifest(ref_root, s0=s0, s1=s0)
    reg = ra.ServerReferenceRegistry(allowed_roots={"root_0": ref_root}, entries={"ref-vid-1": entry})
    calls = 0
    orig = ra._read_from_bound_root
    def _spy(*a, **kw):
        nonlocal calls
        calls += 1
        return orig(*a, **kw)
    monkeypatch.setattr(ra, "_read_from_bound_root", _spy)
    req = ReferenceQuery(reference_id="ref-vid-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    with pytest.raises(ValueError, match="REFERENCE_REGISTRY_DIGEST_MISMATCH"):
        ra.admit_reference_video_window(req, registry=reg, expected_registry_snapshot_sha256="0" * 64)
    assert calls == 0


def test_image_admission_accepts_valid_trusted_registry_commitment(tmp_path: Path) -> None:
    from vip_fvs.query_modality import QueryModality, ReferenceQuery
    from vip_fvs.reference_admission import (
        RegisteredReferenceEntry, ServerReferenceRegistry, admit_reference_image, compute_registry_snapshot_sha256
    )

    ref_root = tmp_path / "refs"
    ref_root.mkdir()
    raw = _png_bytes((10, 20, 30), (16, 16))
    sha = hashlib.sha256(raw).hexdigest()
    (ref_root / "img.png").write_bytes(raw)
    reg = ServerReferenceRegistry(
        allowed_roots={"root_0": ref_root},
        entries={
            "ref-1": RegisteredReferenceEntry(
                reference_id="ref-1", modality=QueryModality.IMAGE_REFERENCE, relative_path="img.png",
                expected_sha256=sha, source_revision_id="src-rev-1", provenance_ref="prov-1",
                authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT", synthetic_only=True,
            )
        },
    )
    snap_sha = compute_registry_snapshot_sha256(reg)
    req = ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    admitted = admit_reference_image(req, registry=reg, expected_registry_snapshot_sha256=snap_sha)
    assert admitted.media_sha256 == sha


def test_video_admission_accepts_valid_trusted_registry_commitment(tmp_path: Path) -> None:
    from vip_fvs.query_modality import ReferenceQuery
    from vip_fvs.reference_admission import (
        ServerReferenceRegistry, admit_reference_video_window, compute_registry_snapshot_sha256
    )

    ref_root = tmp_path / "vrefs"
    ref_root.mkdir()
    r0 = _png_bytes((10, 20, 30), (16, 16))
    s0 = hashlib.sha256(r0).hexdigest()
    (ref_root / "f0.png").write_bytes(r0)
    (ref_root / "f1.png").write_bytes(r0)
    entry, _ = _make_video_entry_and_manifest(ref_root, s0=s0, s1=s0)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": ref_root}, entries={"ref-vid-1": entry})
    snap_sha = compute_registry_snapshot_sha256(reg)
    req = ReferenceQuery(reference_id="ref-vid-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    admitted = admit_reference_video_window(req, registry=reg, expected_registry_snapshot_sha256=snap_sha)
    assert len(admitted.ordered_frames) == 2


def test_admitted_video_satisfies_existing_ordered_window_contract(tmp_path: Path) -> None:
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, _validate_window
    from vip_fvs.query_modality import ReferenceQuery
    from vip_fvs.reference_admission import (
        ServerReferenceRegistry, admit_reference_video_window, compute_registry_snapshot_sha256
    )

    ref_root = tmp_path / "vrefs"
    ref_root.mkdir()
    r0 = _png_bytes((10, 20, 30), (16, 16))
    s0 = hashlib.sha256(r0).hexdigest()
    (ref_root / "f0.png").write_bytes(r0)
    (ref_root / "f1.png").write_bytes(r0)
    entry, _ = _make_video_entry_and_manifest(ref_root, s0=s0, s1=s0)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": ref_root}, entries={"ref-vid-1": entry})
    snap_sha = compute_registry_snapshot_sha256(reg)
    req = ReferenceQuery(reference_id="ref-vid-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    admitted = admit_reference_video_window(req, registry=reg, expected_registry_snapshot_sha256=snap_sha)
    win = OrderedVideoWindow(
        source_sha256=admitted.source_sha256,
        stream_index=admitted.stream_index,
        start_pts=admitted.start_pts,
        end_pts_exclusive=admitted.end_pts_exclusive,
        timebase_num=admitted.timebase.num,
        timebase_den=admitted.timebase.den,
        construction_id=admitted.construction_id,
        sampling_policy_id=admitted.sampling_policy_id,
        sampling_policy_version=admitted.sampling_policy_version,
        frames=tuple(
            OrderedVideoFrame(f.frame_id, f.pts, f.decoded_input_sha256, Image.open(io.BytesIO(f.verified_image_bytes)).convert("RGB"))
            for f in admitted.ordered_frames
        ),
    )
    assert len(_validate_window(win)) == 64


def test_video_admission_rejects_whitespace_only_policy_or_frame_id(tmp_path: Path) -> None:
    from vip_fvs.query_modality import ReferenceQuery
    from vip_fvs.reference_admission import (
        ServerReferenceRegistry, admit_reference_video_window, compute_registry_snapshot_sha256
    )

    ref_root = tmp_path / "vrefs"
    ref_root.mkdir()
    r0 = _png_bytes((10, 20, 30), (16, 16))
    s0 = hashlib.sha256(r0).hexdigest()
    (ref_root / "f0.png").write_bytes(r0)
    (ref_root / "f1.png").write_bytes(r0)
    entry, _ = _make_video_entry_and_manifest(ref_root, s0=s0, s1=s0, frame_ids=("   ", "f1"))
    reg = ServerReferenceRegistry(allowed_roots={"root_0": ref_root}, entries={"ref-vid-1": entry})
    snap_sha = compute_registry_snapshot_sha256(reg)
    req = ReferenceQuery(reference_id="ref-vid-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    with pytest.raises(ValueError, match="REFERENCE_VIDEO_METADATA_INVALID"):
        admit_reference_video_window(req, registry=reg, expected_registry_snapshot_sha256=snap_sha)


def test_registry_frame_declarations_are_immutable(tmp_path: Path) -> None:
    from vip_fvs.query_modality import QueryModality
    from vip_fvs.reference_admission import RegisteredReferenceEntry

    with pytest.raises(ValueError, match="REFERENCE_FRAMES_MUST_BE_TUPLE"):
        RegisteredReferenceEntry(
            reference_id="ref-1", modality=QueryModality.VIDEO_REFERENCE, relative_path="f0.png",
            expected_sha256="a" * 64, source_revision_id="src-rev-1", provenance_ref="prov-1",
            authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT", frames=[],  # type: ignore[arg-type]
        )


def test_aggregate_decoded_budget_refused_before_conversion(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from vip_fvs.query_modality import ReferenceQuery
    from vip_fvs.reference_admission import (
        ReferenceAdmissionLimits, ServerReferenceRegistry, admit_reference_video_window, compute_registry_snapshot_sha256
    )

    ref_root = tmp_path / "vrefs"
    ref_root.mkdir()
    r0 = _png_bytes((10, 20, 30), (16, 16))  # 16*16*3 = 768 decoded bytes each
    s0 = hashlib.sha256(r0).hexdigest()
    (ref_root / "f0.png").write_bytes(r0)
    (ref_root / "f1.png").write_bytes(r0)
    entry, _ = _make_video_entry_and_manifest(ref_root, s0=s0, s1=s0)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": ref_root}, entries={"ref-vid-1": entry})
    snap_sha = compute_registry_snapshot_sha256(reg)
    limits = ReferenceAdmissionLimits(max_image_decoded_bytes=800, max_video_aggregate_decoded_bytes=1000)

    convert_calls = 0
    orig_convert = Image.Image.convert
    def _spy_convert(self, mode=None, *a, **kw):
        nonlocal convert_calls
        convert_calls += 1
        return orig_convert(self, mode, *a, **kw)
    monkeypatch.setattr(Image.Image, "convert", _spy_convert)

    req = ReferenceQuery(reference_id="ref-vid-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    with pytest.raises(ValueError, match="REFERENCE_LIMIT_EXCEEDED"):
        admit_reference_video_window(req, registry=reg, expected_registry_snapshot_sha256=snap_sha, limits=limits)
    # Frame 0 converts (768 <= 1000), Frame 1 (768+768=1536 > 1000) is refused BEFORE convert()!
    assert convert_calls == 1


def test_admitted_content_independent_of_later_file_mutation(tmp_path: Path) -> None:
    from vip_fvs.query_modality import QueryModality, ReferenceQuery
    from vip_fvs.reference_admission import (
        RegisteredReferenceEntry, ServerReferenceRegistry, admit_reference_image, compute_registry_snapshot_sha256
    )

    ref_root = tmp_path / "refs"
    ref_root.mkdir()
    raw = _png_bytes((10, 20, 30), (16, 16))
    sha = hashlib.sha256(raw).hexdigest()
    p = ref_root / "img.png"
    p.write_bytes(raw)
    reg = ServerReferenceRegistry(
        allowed_roots={"root_0": ref_root},
        entries={
            "ref-1": RegisteredReferenceEntry(
                reference_id="ref-1", modality=QueryModality.IMAGE_REFERENCE, relative_path="img.png",
                expected_sha256=sha, source_revision_id="src-rev-1", provenance_ref="prov-1",
                authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT", synthetic_only=True,
            )
        },
    )
    snap_sha = compute_registry_snapshot_sha256(reg)
    req = ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    admitted = admit_reference_image(req, registry=reg, expected_registry_snapshot_sha256=snap_sha)
    p.write_bytes(b"mutated-after-admission")
    assert hashlib.sha256(admitted.verified_image_bytes).hexdigest() == sha


def test_public_error_projection_rejects_unknown_error_tokens() -> None:
    from vip_fvs.reference_admission import project_public_reference_error

    err = project_public_reference_error(ValueError("ARBITRARY_INTERNAL_SECRET_TOKEN"))
    assert err == {"status": "ERROR", "error_code": "REFERENCE_ADMISSION_FAILED"}


def test_public_reference_projection_rejects_malformed_digest() -> None:
    from vip_fvs.reference_admission import AdmittedReferenceImage, project_public_reference_result

    bad = AdmittedReferenceImage(
        reference_id="ref-1", media_sha256="not-a-sha256", decoded_input_sha256="a" * 64,
        source_revision_id="src-rev-1", width=16, height=16, verified_image_bytes=b"x",
        evidence_classification="SYNTHETIC_FIXTURE",
    )
    with pytest.raises(ValueError, match="REFERENCE_DIGEST_MISMATCH"):
        project_public_reference_result(bad)


def test_nonregular_reference_media_refused(tmp_path: Path) -> None:
    from vip_fvs.query_modality import QueryModality, ReferenceQuery
    from vip_fvs.reference_admission import (
        RegisteredReferenceEntry, ServerReferenceRegistry, admit_reference_image, compute_registry_snapshot_sha256
    )

    ref_root = tmp_path / "refs"
    ref_root.mkdir()
    (ref_root / "subdir").mkdir()
    reg = ServerReferenceRegistry(
        allowed_roots={"root_0": ref_root},
        entries={
            "ref-1": RegisteredReferenceEntry(
                reference_id="ref-1", modality=QueryModality.IMAGE_REFERENCE, relative_path="subdir",
                expected_sha256="a" * 64, source_revision_id="src-rev-1", provenance_ref="prov-1",
                authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT", synthetic_only=True,
            )
        },
    )
    snap_sha = compute_registry_snapshot_sha256(reg)
    req = ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="src-rev-1")
    with pytest.raises(ValueError, match="REFERENCE_UNREADABLE|VISUAL_EVIDENCE"):
        admit_reference_image(req, registry=reg, expected_registry_snapshot_sha256=snap_sha)
