"""Wave 0 contract tests for src/vip_fvs/reels_contracts.py."""
from __future__ import annotations

from fractions import Fraction
import hashlib
import importlib
import json
import math
from pathlib import Path
from types import MappingProxyType

import pytest

from gate0.canonical_json import canonical_json_bytes
from gate0.identity import digest_bytes
from gate3.authority import RECORD_KIND_REFINEMENT, assert_evidence_digest
from gate3.container import parse_iso_bmff_timing
from gate3.editorial import EditorialDecision, ModelToolPrincipalError
from gate3.fixturegen import build_mp4
from gate3.pts import PtsTable
from gate3.rational import Rational, TimeBase
from gate3.refinement import is_binding_eligible, is_structurally_eligible, refine

import vip_fvs
import gate0
import gate3
from vip_fvs import reels_contracts as rc


WORKTREE_ROOT = Path(__file__).resolve().parents[2]
EXPECTED_GATE0_FILE_COUNT = 59
EXPECTED_GATE0_TREE_HASH = "0151e98a179e35ab5908f3c6d63cbded6157d45aa2b6b7b42bde77f4eae4a611"
EXPECTED_GATE3_FILE_COUNT = 33
EXPECTED_GATE3_TREE_HASH = "a25978c99d86ac0d86efd30c38bc832b4f649d6676fa1cd4a0a2b74e4fe17e0d"


def _sha256_tree(root: Path) -> tuple[int, str]:
    files = sorted(
        p for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    )
    outer = hashlib.sha256()
    for path in files:
        file_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        rel = path.relative_to(WORKTREE_ROOT).as_posix()
        outer.update(f"{file_hash}  {rel}\n".encode("utf-8"))
    return len(files), outer.hexdigest()


def _make_request_identity(
    *,
    request_id: str,
    candidate_ref: str,
    revision_id: str,
    container_path: Path,
    source_sha256: str,
    stream_index: int,
    start_pts: int,
    end_pts: int,
    attempt_id: str,
    idempotency_key: str,
    time_base: tuple[int, int],
) -> dict[str, object]:
    request = {
        "request_id": request_id,
        "candidate_assertion_ref": candidate_ref,
        "source_revision_id": revision_id,
        "source_locator": str(container_path),
        "expected_source_sha256": source_sha256,
        "selected_stream_index": stream_index,
        "requested_start_pts": start_pts,
        "requested_end_pts": end_pts,
        "producer_attempt_id": attempt_id,
        "idempotency_key": idempotency_key,
        "expected_timebase": list(time_base),
    }
    request_digest = hashlib.sha256(
        json.dumps(request, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return {
        "request_id": request_id,
        "candidate_assertion_ref": candidate_ref,
        "producer_attempt_id": attempt_id,
        "idempotency_key": idempotency_key,
        "request_digest": request_digest,
        "request": request,
    }


def _make_synthetic_refinement(
    mp4_path: Path,
    *,
    revision_id: str,
    start_pts: int,
    end_pts: int,
    request_id: str,
    attempt_id: str = "attempt_w0_1",
) -> dict[str, object]:
    facts = parse_iso_bmff_timing(str(mp4_path), selected_stream_index=0)
    tb = TimeBase(1, facts["media_timescale"])
    table = PtsTable(tb, tuple(facts["pts_ticks"]))
    req_id_env = _make_request_identity(
        request_id=request_id,
        candidate_ref=f"cand_{request_id}",
        revision_id=revision_id,
        container_path=mp4_path,
        source_sha256=facts["source_bytes_sha256"],
        stream_index=facts["stream_index"],
        start_pts=start_pts,
        end_pts=end_pts,
        attempt_id=attempt_id,
        idempotency_key=f"idem_{request_id}",
        time_base=(tb.num, tb.den),
    )
    record = refine(
        table,
        (start_pts, end_pts),
        attempt_id=attempt_id,
        tool_identity={"name": "synthetic_test_refiner", "version": "1.0"},
        time_domain="source_pts",
        precision="source-pts",
        source_revision_id=revision_id,
        source_content_digest=facts["source_bytes_sha256"],
        stream_index=facts["stream_index"],
        container_path=str(mp4_path),
        selected_stream_index=facts["stream_index"],
        request_identity=req_id_env,
    )
    assert "blocked" not in record, f"unexpected blocked refinement: {record}"
    assert is_binding_eligible(record) is True
    return record


def _make_verified_binding(
    *,
    source_sha256: str,
    occurrence_id: str = "occ_alpha_01",
    revision_id: str = "rev_alpha_01",
    source_path: str = "/synthetic/clip_a.mp4",
    selected_stream_index: int = 0,
    row_id: int = 7,
) -> rc.OccurrenceStreamBinding:
    return rc.OccurrenceStreamBinding(
        occurrence_id=occurrence_id,
        revision_id=revision_id,
        content_id="content_alpha_01",
        source_path=source_path,
        source_sha256=source_sha256,
        selected_stream_index=selected_stream_index,
        stream_attribution_state="VERIFIED",
        occurrence_identity_state="VERIFIED",
        inventory_digest="1" * 64,
        manifest_digest="2" * 64,
        row_id=row_id,
        generation_id="gen_001",
        space_id="space_001",
    )


def _make_measured_clip(
    tmp_path: Path,
    *,
    name: str,
    media_timescale: int,
    sample_deltas: tuple[int, ...],
    core_span: tuple[int, int],
    handle_span: tuple[int, int],
    end_is_stream_tail: bool = False,
) -> rc.MeasuredClipWithHandles:
    mp4_path = tmp_path / f"{name}.mp4"
    mp4_bytes = build_mp4(media_timescale=media_timescale, sample_deltas=sample_deltas)
    mp4_path.write_bytes(mp4_bytes)
    source_sha = hashlib.sha256(mp4_bytes).hexdigest()
    revision_id = f"rev_{name}"
    occurrence_id = f"occ_{name}"

    core_ref = _make_synthetic_refinement(
        mp4_path,
        revision_id=revision_id,
        start_pts=core_span[0],
        end_pts=core_span[1],
        request_id=f"req_core_{name}",
    )
    handle_ref = _make_synthetic_refinement(
        mp4_path,
        revision_id=revision_id,
        start_pts=handle_span[0],
        end_pts=handle_span[1],
        request_id=f"req_handle_{name}",
    )
    binding = _make_verified_binding(
        source_sha256=source_sha,
        occurrence_id=occurrence_id,
        revision_id=revision_id,
        source_path=str(mp4_path),
        selected_stream_index=0,
    )
    if end_is_stream_tail:
        return rc.MeasuredClipWithHandles(
            clip_id=f"clip_{name}",
            occurrence_binding=binding,
            core_refinement=core_ref,
            handle_refinement=handle_ref,
            end_is_stream_tail=True,
            end_boundary_evidence="DERIVED_STREAM_TAIL",
            interval_end_state="DERIVED_NOT_OBSERVED",
            last_frame_extent_state="UNCERTAIN",
            tail_derivation="duration_ts - last_pts",
            tail_handle_clipped_reason=None,
            uncertainty=tuple(handle_ref["uncertainty"]),
        )
    return rc.MeasuredClipWithHandles(
        clip_id=f"clip_{name}",
        occurrence_binding=binding,
        core_refinement=core_ref,
        handle_refinement=handle_ref,
        end_is_stream_tail=False,
        end_boundary_evidence="OBSERVED_NEXT_FRAME_PTS",
        interval_end_state="OBSERVED",
        last_frame_extent_state="OBSERVED",
    )


# ---------------------------------------------------------------------------
# 1. Erratum C runtime import-origin & frozen Gate-0/Gate-3 tree immutability
# ---------------------------------------------------------------------------


def test_erratum_c_runtime_import_origins_under_worktree() -> None:
    import gate0.canonical_json  # noqa: PLC0415
    import gate0.identity  # noqa: PLC0415
    import persistent_local_index  # noqa: PLC0415

    for mod in (
        vip_fvs,
        rc,
        gate0.canonical_json,
        gate0.identity,
        gate3,
        persistent_local_index,
    ):
        mod_file = getattr(mod, "__file__", None)
        assert mod_file is not None, f"{mod.__name__} missing __file__"
        resolved = Path(mod_file).resolve()
        assert resolved.is_relative_to(WORKTREE_ROOT), (
            f"Erratum C violation: {mod.__name__} imported from {resolved}, "
            f"expected inside {WORKTREE_ROOT}"
        )

    # Namespace package gate0.__path__ entries must also resolve strictly under WORKTREE_ROOT
    for path_entry in getattr(gate0, "__path__", ()):
        assert Path(path_entry).resolve().is_relative_to(WORKTREE_ROOT)


def test_frozen_gate0_and_gate3_trees_unmodified() -> None:
    g0_count, g0_hash = _sha256_tree(WORKTREE_ROOT / "src" / "gate0")
    g3_count, g3_hash = _sha256_tree(WORKTREE_ROOT / "src" / "gate3")
    assert g0_count == EXPECTED_GATE0_FILE_COUNT
    assert g0_hash == EXPECTED_GATE0_TREE_HASH
    assert g3_count == EXPECTED_GATE3_FILE_COUNT
    assert g3_hash == EXPECTED_GATE3_TREE_HASH


# ---------------------------------------------------------------------------
# 2. Canonical JSON, freeze/thaw, and schema constants
# ---------------------------------------------------------------------------


def test_canonical_json_freeze_thaw_and_rejections() -> None:
    payload = MappingProxyType(
        {
            "fraction": Fraction(1001, 30000),
            "rational": Rational(30, 25),
            "time_base": TimeBase(1, 1000),
            "path": Path("/synthetic/media/clip.mp4"),
            "nested": ({"a": 1, "b": [2, 3]},),
        }
    )
    frozen = rc.freeze_value(payload)
    assert isinstance(frozen, MappingProxyType)
    assert isinstance(frozen["nested"], tuple)
    assert isinstance(frozen["nested"][0], MappingProxyType)
    assert isinstance(frozen["nested"][0]["b"], tuple)

    raw = rc.canonical_json_bytes_for(frozen)
    assert raw == canonical_json_bytes(rc.canonicalize_for_json(rc.thaw_value(frozen)))
    assert rc.canonical_json_digest(frozen) == digest_bytes(raw)
    decoded = rc.load_canonical_json_bytes(raw)
    assert decoded["fraction"] == {"numerator": 1001, "denominator": 30000}
    assert decoded["rational"] == {"numerator": 6, "denominator": 5}
    assert decoded["time_base"] == {"num": 1, "den": 1000}
    assert decoded["path"] == "/synthetic/media/clip.mp4"

    with pytest.raises(ValueError):
        rc.canonical_json_bytes_for({"x": float("nan")})
    with pytest.raises(ValueError):
        rc.canonical_json_bytes_for({"x": float("inf")})
    with pytest.raises(ValueError):
        rc.canonical_json_bytes_for({1: "non_string_key"})
    with pytest.raises(TypeError):
        rc.canonical_json_bytes_for({"s": {1, 2}})
    with pytest.raises(TypeError):
        rc.canonical_json_bytes_for({"b": b"bytes"})
    with pytest.raises(ValueError):
        rc.load_canonical_json_bytes(b'{"a":1,"a":2}')
    with pytest.raises(ValueError):
        rc.load_canonical_json_bytes(b'{"a":NaN}')


def test_schema_constants_and_error_tokens() -> None:
    assert rc.OCCURRENCE_STREAM_BINDING_SCHEMA == "vip_fvs.source_occurrence_attribution.v1"
    assert rc.MEASURED_CLIP_WITH_HANDLES_SCHEMA == "vip_fvs.measured_clip_with_handles.v1"
    assert rc.PROPOSAL_CLIP_PLACEMENT_SCHEMA == "vip_fvs.proposal_clip_placement.v1"
    assert rc.REELS_PROPOSAL_VARIANT_SCHEMA == "vip_fvs.reels_proposal_variant.v1"
    assert rc.REELS_PROPOSAL_SET_SCHEMA == "vip_fvs.reels_proposal_set.v1"
    assert rc.EDITABLE_TIMELINE_INTERCHANGE_SCHEMA == "vip_fvs.editable_timeline_interchange.v1"
    assert rc.OTIO_CLIP_PROVENANCE_SCHEMA == "vip_fvs.otio_clip_provenance.v1"
    assert rc.MULTI_SOURCE_MANIFEST_V1_SCHEMA == "vip_fvs.multi_source_manifest.v1"
    assert rc.MULTI_SOURCE_MANIFEST_V1_1_SCHEMA == "vip_fvs.multi_source_manifest.v1.1"
    assert rc.MAX_FLOAT64_EXACT_INT == 2**53
    assert rc.TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL == (
        "TERMINAL_FRAME_EXTENT_UNCERTAIN_CLIPPED_TO_LAST_OBSERVED_PTS"
    )


# ---------------------------------------------------------------------------
# 3. OccurrenceStreamBinding & Erratum B fail-closed invariants
# ---------------------------------------------------------------------------


def test_occurrence_stream_binding_valid_and_roundtrip() -> None:
    binding = _make_verified_binding(source_sha256="a" * 64)
    assert binding.require_verified_stream() == 0
    assert binding.require_verified_occurrence() == "occ_alpha_01"
    assert binding.require_verified_attribution() == ("occ_alpha_01", 0)

    record = binding.to_record()
    assert record["schema_version"] == rc.OCCURRENCE_STREAM_BINDING_SCHEMA
    reloaded = rc.OccurrenceStreamBinding.from_record(record)
    assert reloaded == binding
    assert reloaded.digest() == binding.digest()


def test_occurrence_stream_binding_erratum_b_fail_closed() -> None:
    # UNESTABLISHED with None is constructible, but fails closed downstream
    unestablished = rc.OccurrenceStreamBinding(
        occurrence_id="occ_01",
        revision_id="rev_01",
        content_id="content_01",
        source_path="/synthetic/a.mp4",
        source_sha256="a" * 64,
        selected_stream_index=None,
        stream_attribution_state="UNESTABLISHED",
        occurrence_identity_state="VERIFIED",
        inventory_digest="b" * 64,
        manifest_digest="c" * 64,
        row_id=0,
        generation_id="gen_1",
        space_id="space_1",
    )
    with pytest.raises(ValueError, match=rc.CANDIDATE_STREAM_IDENTITY_UNESTABLISHED):
        unestablished.require_verified_stream()

    # Never default selected_stream_index=0 when UNESTABLISHED
    with pytest.raises(ValueError):
        rc.OccurrenceStreamBinding(
            occurrence_id="occ_01",
            revision_id="rev_01",
            content_id="content_01",
            source_path="/synthetic/a.mp4",
            source_sha256="a" * 64,
            selected_stream_index=0,
            stream_attribution_state="UNESTABLISHED",
            occurrence_identity_state="VERIFIED",
            inventory_digest="b" * 64,
            manifest_digest="c" * 64,
            row_id=0,
            generation_id="gen_1",
            space_id="space_1",
        )

    # Never mark VERIFIED with selected_stream_index=None
    with pytest.raises(ValueError, match=rc.CANDIDATE_STREAM_IDENTITY_UNESTABLISHED):
        rc.OccurrenceStreamBinding(
            occurrence_id="occ_01",
            revision_id="rev_01",
            content_id="content_01",
            source_path="/synthetic/a.mp4",
            source_sha256="a" * 64,
            selected_stream_index=None,
            stream_attribution_state="VERIFIED",
            occurrence_identity_state="VERIFIED",
            inventory_digest="b" * 64,
            manifest_digest="c" * 64,
            row_id=0,
            generation_id="gen_1",
            space_id="space_1",
        )

    # Never synthesize occurrence_id from revision_id or use 64-hex digest
    with pytest.raises(ValueError):
        _make_verified_binding(source_sha256="a" * 64, occurrence_id="rev_same", revision_id="rev_same")
    with pytest.raises(ValueError):
        _make_verified_binding(source_sha256="a" * 64, occurrence_id="f" * 64, revision_id="rev_1")
    with pytest.raises(ValueError):
        _make_verified_binding(source_sha256="a" * 64, occurrence_id="occ_1", revision_id="f" * 64)

    # Reject bool masquerading as int
    with pytest.raises((TypeError, ValueError)):
        _make_verified_binding(source_sha256="a" * 64, selected_stream_index=True)  # type: ignore[arg-type]
    with pytest.raises((TypeError, ValueError)):
        _make_verified_binding(source_sha256="a" * 64, row_id=False)  # type: ignore[arg-type]

    # v1 manifest entry: occurrence_id=None + NOT_RECORDED_IN_V1_MANIFEST fails closed on occurrence check
    v1_binding = rc.OccurrenceStreamBinding(
        occurrence_id=None,
        revision_id="rev_v1",
        content_id="content_v1",
        source_path="/synthetic/v1.mp4",
        source_sha256="a" * 64,
        selected_stream_index=0,
        stream_attribution_state="VERIFIED",
        occurrence_identity_state="NOT_RECORDED_IN_V1_MANIFEST",
        inventory_digest="b" * 64,
        manifest_digest="c" * 64,
        row_id=1,
        generation_id="gen_1",
        space_id="space_1",
    )
    assert v1_binding.require_verified_stream() == 0
    with pytest.raises(ValueError, match=rc.OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        v1_binding.require_verified_occurrence()

    # from_candidate never defaults stream_index=0 when missing/None
    cand_unestablished = {
        "revision_id": "rev_cand",
        "content_id": "content_cand",
        "source_path": "/synthetic/cand.mp4",
        "source_sha256": "a" * 64,
        "row_id": 2,
        "generation_id": "gen_1",
        "space_id": "space_1",
        "selected_stream_index": None,
    }
    from_cand = rc.OccurrenceStreamBinding.from_candidate(
        cand_unestablished,
        manifest_digest="b" * 64,
        inventory_digest="c" * 64,
    )
    assert from_cand.selected_stream_index is None
    assert from_cand.stream_attribution_state == "UNESTABLISHED"
    assert from_cand.occurrence_identity_state == "NOT_RECORDED_IN_V1_MANIFEST"


# ---------------------------------------------------------------------------
# 4. MeasuredClipWithHandles (deep-thaw Gate-3 authority & 5-way tail semantics)
# ---------------------------------------------------------------------------


def test_measured_clip_with_handles_interior_and_tail_plus_deep_freeze(tmp_path: Path) -> None:
    # Interior clip
    interior = _make_measured_clip(
        tmp_path,
        name="interior",
        media_timescale=1000,
        sample_deltas=(40, 40, 40, 40, 40),  # pts: 0, 40, 80, 120, 160; dur: 200
        core_span=(40, 120),
        handle_span=(0, 160),
        end_is_stream_tail=False,
    )
    assert interior.evidence_class == "MEASURED"
    assert interior.binding_eligible is True
    assert interior.end_is_stream_tail is False
    assert interior.interval_end_state == "OBSERVED"
    assert interior.last_frame_extent_state == "OBSERVED"
    assert isinstance(interior.core_refinement, MappingProxyType)
    assert isinstance(interior.core_refinement["method"], MappingProxyType)
    # Deep-thawed copies must pass Gate-3 authority & binding checks
    assert isinstance(assert_evidence_digest(RECORD_KIND_REFINEMENT, interior.core_refinement_dict()), str)
    assert is_binding_eligible(interior.core_refinement_dict()) is True
    assert is_binding_eligible(interior.handle_refinement_dict()) is True

    # Verify constructing directly from deep-frozen MappingProxyType inputs also succeeds
    frozen_again = rc.MeasuredClipWithHandles(
        clip_id="clip_interior_frozen",
        occurrence_binding=interior.occurrence_binding,
        core_refinement=rc.freeze_value(interior.core_refinement_dict()),
        handle_refinement=rc.freeze_value(interior.handle_refinement_dict()),
        end_is_stream_tail=False,
        end_boundary_evidence="OBSERVED_NEXT_FRAME_PTS",
        interval_end_state="OBSERVED",
        last_frame_extent_state="OBSERVED",
    )
    assert frozen_again.core_start_pts == 40
    assert frozen_again.handle_end_pts == 160

    # Stream-tail clip
    tail = _make_measured_clip(
        tmp_path,
        name="tail",
        media_timescale=1000,
        sample_deltas=(40, 40, 40, 40),  # pts: 0, 40, 80, 120; dur: 160
        core_span=(40, 160),
        handle_span=(0, 160),
        end_is_stream_tail=True,
    )
    assert tail.end_is_stream_tail is True
    assert tail.interval_end_state == "DERIVED_NOT_OBSERVED"
    assert tail.last_frame_extent_state == "UNCERTAIN"
    assert tail.tail_derivation == "duration_ts - last_pts"
    assert len(tail.uncertainty) == 2
    assert tail.uncertainty[0]["state"] == "DERIVED_NOT_OBSERVED"
    assert tail.uncertainty[1]["state"] == "UNCERTAIN"

    # Interior clip clipped at last observed PTS carries TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL
    clipped = rc.MeasuredClipWithHandles(
        clip_id="clip_interior_clipped",
        occurrence_binding=interior.occurrence_binding,
        core_refinement=interior.core_refinement_dict(),
        handle_refinement=interior.handle_refinement_dict(),
        end_is_stream_tail=False,
        end_boundary_evidence="OBSERVED_NEXT_FRAME_PTS",
        interval_end_state="OBSERVED",
        last_frame_extent_state="OBSERVED",
        tail_handle_clipped_reason=rc.TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL,
    )
    assert clipped.tail_handle_clipped_reason == rc.TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL
    assert clipped.to_record()["clip_digest"] == clipped.digest()


def test_measured_clip_with_handles_refusals(tmp_path: Path) -> None:
    interior = _make_measured_clip(
        tmp_path,
        name="neg",
        media_timescale=1000,
        sample_deltas=(40, 40, 40, 40, 40),
        core_span=(40, 120),
        handle_span=(0, 160),
    )

    # 1. UNESTABLISHED stream fails closed
    unestablished = rc.OccurrenceStreamBinding(
        occurrence_id=interior.occurrence_binding.occurrence_id,
        revision_id=interior.occurrence_binding.revision_id,
        content_id=interior.occurrence_binding.content_id,
        source_path=interior.occurrence_binding.source_path,
        source_sha256=interior.occurrence_binding.source_sha256,
        selected_stream_index=None,
        stream_attribution_state="UNESTABLISHED",
        occurrence_identity_state="VERIFIED",
        inventory_digest=interior.occurrence_binding.inventory_digest,
        manifest_digest=interior.occurrence_binding.manifest_digest,
        row_id=0,
        generation_id="gen",
        space_id="space",
    )
    with pytest.raises(ValueError, match=rc.CANDIDATE_STREAM_IDENTITY_UNESTABLISHED):
        rc.MeasuredClipWithHandles(
            clip_id="bad_stream",
            occurrence_binding=unestablished,
            core_refinement=interior.core_refinement_dict(),
            handle_refinement=interior.handle_refinement_dict(),
            end_is_stream_tail=False,
            end_boundary_evidence="OBSERVED_NEXT_FRAME_PTS",
            interval_end_state="OBSERVED",
            last_frame_extent_state="OBSERVED",
        )

    # 2. Structural-only forged dict (points to missing MP4, passes is_structurally_eligible, fails is_binding_eligible)
    forged_core = interior.core_refinement_dict()
    for entry in forged_core["validation_results"]:
        if entry.get("check") == "C2_named_byte_binding":
            entry["byte_authority"]["container_path"] = str(tmp_path / "missing_nonexistent.mp4")
            entry["request_identity"]["request"]["source_locator"] = str(tmp_path / "missing_nonexistent.mp4")
            req_bytes = json.dumps(
                entry["request_identity"]["request"],
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
            entry["request_identity"]["request_digest"] = hashlib.sha256(req_bytes).hexdigest()
    from gate3.authority import evidence_digest

    forged_core["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, forged_core)
    assert is_structurally_eligible(forged_core) is True
    assert is_binding_eligible(forged_core) is False

    with pytest.raises(ValueError):
        rc.MeasuredClipWithHandles(
            clip_id="bad_forged",
            occurrence_binding=interior.occurrence_binding,
            core_refinement=forged_core,
            handle_refinement=interior.handle_refinement_dict(),
            end_is_stream_tail=False,
            end_boundary_evidence="OBSERVED_NEXT_FRAME_PTS",
            interval_end_state="OBSERVED",
            last_frame_extent_state="OBSERVED",
        )

    # 3. Non-MEASURED / binding_eligible=False rejected
    with pytest.raises(ValueError):
        rc.MeasuredClipWithHandles(
            clip_id="bad_class",
            occurrence_binding=interior.occurrence_binding,
            core_refinement=interior.core_refinement_dict(),
            handle_refinement=interior.handle_refinement_dict(),
            end_is_stream_tail=False,
            end_boundary_evidence="OBSERVED_NEXT_FRAME_PTS",
            interval_end_state="OBSERVED",
            last_frame_extent_state="OBSERVED",
            evidence_class="MATCHED",  # type: ignore[arg-type]
        )
    with pytest.raises(ValueError):
        rc.MeasuredClipWithHandles(
            clip_id="bad_eligible",
            occurrence_binding=interior.occurrence_binding,
            core_refinement=interior.core_refinement_dict(),
            handle_refinement=interior.handle_refinement_dict(),
            end_is_stream_tail=False,
            end_boundary_evidence="OBSERVED_NEXT_FRAME_PTS",
            interval_end_state="OBSERVED",
            last_frame_extent_state="OBSERVED",
            binding_eligible=False,
        )

    # 4. Handle narrower than core rejected (swap core and handle)
    with pytest.raises(ValueError):
        rc.MeasuredClipWithHandles(
            clip_id="bad_span",
            occurrence_binding=interior.occurrence_binding,
            core_refinement=interior.handle_refinement_dict(),
            handle_refinement=interior.core_refinement_dict(),
            end_is_stream_tail=False,
            end_boundary_evidence="OBSERVED_NEXT_FRAME_PTS",
            interval_end_state="OBSERVED",
            last_frame_extent_state="OBSERVED",
        )


# ---------------------------------------------------------------------------
# 5. ProposalClipPlacement, ReelsProposalVariant, ReelsProposalSet & Gate-3 bridge
# ---------------------------------------------------------------------------


def test_proposals_source_vs_timeline_independence_diversity_and_bridge(tmp_path: Path) -> None:
    # Clip A: 25 fps (1/25), nonzero core start PTS = 25 -> 50 (1s)
    clip_a = _make_measured_clip(
        tmp_path,
        name="clip_25",
        media_timescale=25,
        sample_deltas=(25, 25, 25, 25),  # 0, 25, 50, 75; dur=100
        core_span=(25, 50),
        handle_span=(0, 75),
    )
    # Clip B: 30000/1001 fps (1001/30000), nonzero core start PTS = 30 -> 60 (duration 30*1001/30000 = 1.001s)
    clip_b = _make_measured_clip(
        tmp_path,
        name="clip_ntsc",
        media_timescale=30000,
        sample_deltas=(1001, 1001, 1001, 1001),  # 0, 1001, 2002, 3003
        core_span=(1001, 2002),
        handle_span=(0, 3003),
    )

    r_tl = rc.shared_timeline_rate([(1, 25), (1001, 30000)])
    assert r_tl == 30000

    # Nonzero source PTS (25) placed at timeline_start_ticks=0; second clip after intentional gap
    p_a1 = rc.ProposalClipPlacement.from_measured_clip(
        clip_a,
        placement_id="pl_v1_0",
        track="V1",
        order_index=0,
        timeline_start_ticks=0,
        timeline_timebase_num=1,
        timeline_timebase_den=r_tl,
    )
    assert p_a1.timeline_start_ticks == 0
    assert p_a1.timeline_end_ticks == 30000  # 1s at 1/30000
    assert p_a1.active_source_start_pts == 25  # nonzero source PTS preserved independently
    assert p_a1.binding_eligible is False
    assert p_a1.export_eligible is False

    # Intentional gap: start at 45000 (> 30000)
    p_b1 = rc.ProposalClipPlacement.from_measured_clip(
        clip_b,
        placement_id="pl_v1_1",
        track="V1",
        order_index=1,
        timeline_start_ticks=45000,
        timeline_timebase_num=1,
        timeline_timebase_den=r_tl,
    )
    assert p_b1.timeline_end_ticks == 45000 + 1001  # 1001/30000 s

    v1 = rc.ReelsProposalVariant(
        variant_id="var_1",
        variant_index=0,
        strategy_name="chronological_opener",
        target_duration_seconds=Rational(2001, 1000),
        actual_duration=Rational(30000 + 1001, 30000),
        timeline_domain_id="tl_reels_0",
        timeline_timebase_num=1,
        timeline_timebase_den=r_tl,
        placements=(p_a1, p_b1),
        seed=42,
        diversity_metadata={"pacing": "steady"},
        pinned_clip_digests=(clip_a.clip_digest, clip_b.clip_digest),
        distinct_occurrence_count=2,
    )
    assert v1.binding_eligible is False
    assert v1.export_eligible is False

    # Second distinct variant (reversed order)
    p_b2 = rc.ProposalClipPlacement.from_measured_clip(
        clip_b,
        placement_id="pl_v2_0",
        track="V1",
        order_index=0,
        timeline_start_ticks=0,
        timeline_timebase_num=1,
        timeline_timebase_den=r_tl,
    )
    p_a2 = rc.ProposalClipPlacement.from_measured_clip(
        clip_a,
        placement_id="pl_v2_1",
        track="V1",
        order_index=1,
        timeline_start_ticks=1001,
        timeline_timebase_num=1,
        timeline_timebase_den=r_tl,
    )
    v2 = rc.ReelsProposalVariant(
        variant_id="var_2",
        variant_index=1,
        strategy_name="hook_first",
        target_duration_seconds=Rational(2001, 1000),
        actual_duration=Rational(30000 + 1001, 30000),
        timeline_domain_id="tl_reels_1",
        timeline_timebase_num=1,
        timeline_timebase_den=r_tl,
        placements=(p_b2, p_a2),
        seed=42,
        diversity_metadata={"pacing": "hook"},
        pinned_clip_digests=(clip_b.clip_digest, clip_a.clip_digest),
        distinct_occurrence_count=2,
    )

    proposal_set = rc.ReelsProposalSet(
        proposal_set_id="pset_001",
        query="highlight reel",
        seed=42,
        requested_variant_count=2,
        status="PROPOSAL",
        variants=(v1, v2),
        pinned_input_clip_digests=(clip_a.clip_digest, clip_b.clip_digest),
    )
    assert proposal_set.export_eligible is False
    assert proposal_set.binding_eligible is False

    # Label-only clone must be rejected with INSUFFICIENT_DIVERSITY
    v1_clone = rc.ReelsProposalVariant(
        variant_id="var_1_clone",
        variant_index=1,
        strategy_name="different_label_same_cuts",
        target_duration_seconds=Rational(2001, 1000),
        actual_duration=Rational(30000 + 1001, 30000),
        timeline_domain_id="tl_reels_clone",
        timeline_timebase_num=1,
        timeline_timebase_den=r_tl,
        placements=(p_a1, p_b1),
        seed=42,
        diversity_metadata={"pacing": "clone"},
        pinned_clip_digests=(clip_a.clip_digest, clip_b.clip_digest),
        distinct_occurrence_count=2,
    )
    with pytest.raises(ValueError, match=rc.INSUFFICIENT_DIVERSITY):
        rc.ReelsProposalSet(
            proposal_set_id="pset_clone",
            query="highlight reel",
            seed=42,
            requested_variant_count=2,
            status="PROPOSAL",
            variants=(v1, v1_clone),
            pinned_input_clip_digests=(clip_a.clip_digest, clip_b.clip_digest),
        )

    # Overlapping placements on same track must fail
    p_overlap = rc.ProposalClipPlacement.from_measured_clip(
        clip_b,
        placement_id="pl_overlap",
        track="V1",
        order_index=1,
        timeline_start_ticks=15000,  # overlaps [0, 30000)
        timeline_timebase_num=1,
        timeline_timebase_den=r_tl,
    )
    with pytest.raises(ValueError, match="overlap"):
        rc.ReelsProposalVariant(
            variant_id="var_overlap",
            variant_index=0,
            strategy_name="bad",
            target_duration_seconds=2,
            actual_duration=Rational(30000 + 1001, 30000),
            timeline_domain_id="tl_bad",
            timeline_timebase_num=1,
            timeline_timebase_den=r_tl,
            placements=(p_a1, p_overlap),
            seed=1,
            diversity_metadata={},
            pinned_clip_digests=(clip_a.clip_digest, clip_b.clip_digest),
            distinct_occurrence_count=2,
        )

    # Bridge to Gate-3 EditPlanRevision(plan_scope="SYNTHETIC_FIXTURE")
    decisions = {
        clip_a.core_refinement["refinement_id"]: EditorialDecision(
            decision_id="dec_a",
            principal_kind="SYNTHETIC_HUMAN",
            principal_ref="fixture:synthetic_editor",
            decided_on_refinement=clip_a.core_refinement["refinement_id"],
            decided_on_revision=1,
            decision_class="ACCEPT",
            rationale="Synthetic Reels opener selection",
            fixture_scope="SYNTHETIC_FIXTURE",
        ),
        clip_b.core_refinement["refinement_id"]: EditorialDecision(
            decision_id="dec_b",
            principal_kind="SYNTHETIC_HUMAN",
            principal_ref="fixture:synthetic_editor",
            decided_on_refinement=clip_b.core_refinement["refinement_id"],
            decided_on_revision=1,
            decision_class="ACCEPT",
            rationale="Synthetic Reels follow-up selection",
            fixture_scope="SYNTHETIC_FIXTURE",
        ),
    }
    plan = rc.build_synthetic_edit_plan_from_variant(
        v1,
        measured_clips=(clip_a, clip_b),
        decisions=decisions,
        plan_id="plan_synth_1",
        plan_revision=1,
    )
    assert plan.plan_scope == "SYNTHETIC_FIXTURE"
    assert plan.export_plan_structurally_valid is True
    assert plan.export_eligible is False
    assert plan.real_authority_eligible is False

    # Model principal must be refused
    with pytest.raises(ModelToolPrincipalError):
        EditorialDecision(
            decision_id="dec_bad",
            principal_kind="model",
            principal_ref="model:gpt",
            decided_on_refinement=clip_a.core_refinement["refinement_id"],
            decided_on_revision=1,
            decision_class="ACCEPT",
            rationale="Should fail",
        )

    # Human principal without SYNTHETIC_FIXTURE must be refused on synthetic plan bridge
    human_decision = EditorialDecision(
        decision_id="dec_human",
        principal_kind="human",
        principal_ref="editor:real",
        decided_on_refinement=clip_a.core_refinement["refinement_id"],
        decided_on_revision=1,
        decision_class="ACCEPT",
        rationale="Not synthetic fixture",
    )
    with pytest.raises(ValueError):
        rc.build_synthetic_edit_plan_from_variant(
            v1,
            measured_clips=(clip_a, clip_b),
            decisions={**decisions, clip_a.core_refinement["refinement_id"]: human_decision},
            plan_id="plan_synth_bad",
            plan_revision=1,
        )

    # Revision 2 via prior_revision bridge + EditableTimelineInterchange.from_variant
    decisions_r2 = {
        rid: EditorialDecision(
            decision_id=f"{dec.decision_id}_r2",
            principal_kind="SYNTHETIC_HUMAN",
            principal_ref="fixture:synthetic_editor",
            decided_on_refinement=rid,
            decided_on_revision=2,
            decision_class="ACCEPT",
            rationale="Revision 2 acceptance",
            fixture_scope="SYNTHETIC_FIXTURE",
        )
        for rid, dec in decisions.items()
    }
    plan_r2 = rc.build_synthetic_edit_plan_from_variant(
        v1,
        measured_clips=(clip_a, clip_b),
        decisions=decisions_r2,
        plan_id="plan_synth_1",
        plan_revision=2,
        prior_revision=plan,
    )
    assert plan_r2.supersedes == plan.digest
    assert plan_r2.export_eligible is False

    # Honest INSUFFICIENT_DIVERSITY proposal set + from_variant interchange
    refused_set = rc.ReelsProposalSet(
        proposal_set_id="pset_insufficient",
        query="highlight reel",
        seed=42,
        requested_variant_count=5,
        status="INSUFFICIENT_DIVERSITY",
        variants=(),
        refusal_reason=rc.INSUFFICIENT_DIVERSITY,
        pinned_input_clip_digests=(clip_a.clip_digest,),
    )
    assert refused_set.status == "INSUFFICIENT_DIVERSITY"
    assert refused_set.refusal_reason == rc.INSUFFICIENT_DIVERSITY

    from_var_ic = rc.EditableTimelineInterchange.from_variant(
        v1,
        interchange_id="ic_from_v1",
        proposal_set_digest=proposal_set.digest(),
        synthetic_plan_digest=plan.digest,
    )
    assert from_var_ic.otio_float64_exact is True
    assert from_var_ic.external_nle_import == "NOT_OBSERVED"


# ---------------------------------------------------------------------------
# 6. EditableTimelineInterchange, Erratum A rational math & metadata digest
# ---------------------------------------------------------------------------


def test_erratum_a_rational_math_and_float64_bounds() -> None:
    assert rc.source_time_rational(30, 1001, 30000) == Fraction(1001, 1000)
    assert rc.shared_timeline_rate([(1, 25), (1, 1000), (1001, 30000)]) == 30000
    assert rc.shared_timeline_timebase([(1, 25), (1, 1000), (1001, 30000)]) == Fraction(1, 30000)

    assert rc.source_pts_to_timeline_ticks(25, 1, 25, 30000) == 30000
    assert rc.source_pts_to_timeline_ticks(500, 1, 1000, 30000) == 15000
    assert rc.source_pts_to_timeline_ticks(30, 1001, 30000, 30000) == 30030

    # Exact 2**53 boundary
    val_ok, rate_ok, exact_ok = rc.otio_rational_time_components(2**53, 1, 1000, strict=True)
    assert exact_ok is True
    assert val_ok == float(2**53)
    assert rate_ok == 1000.0
    assert rc.check_float64_exact_rational(val_ok, rate_ok, Fraction(2**53, 1000)) is True

    # 2**53 + 1 exceeds exact integer float64 capacity
    with pytest.raises(ValueError, match=rc.OTIO_FLOAT64_CAPACITY_EXCEEDED):
        rc.otio_rational_time_components(2**53 + 1, 1, 1000, strict=True)

    val_over, rate_over, exact_over = rc.otio_rational_time_components(2**53 + 1, 1, 1000, strict=False)
    assert exact_over is False
    assert rc.check_float64_exact_rational(val_over, rate_over, Fraction(2**53 + 1, 1000)) is False

    # Nonintegral float must never truncate via int()
    assert rc.check_float64_exact_rational(10.75, 1.0, Fraction(10, 1)) is False
    with pytest.raises((TypeError, ValueError)):
        rc.source_time_rational(10.75, 1, 1000)  # type: ignore[arg-type]
    with pytest.raises((TypeError, ValueError)):
        rc.source_pts_to_timeline_ticks(10.75, 1, 1000, 1000)  # type: ignore[arg-type]


def test_editable_timeline_interchange_and_otio_metadata_verification(tmp_path: Path) -> None:
    clip = _make_measured_clip(
        tmp_path,
        name="interchange_clip",
        media_timescale=30000,
        sample_deltas=(1001, 1001, 1001),
        core_span=(1001, 2002),
        handle_span=(0, 2002),
    )
    placement = rc.ProposalClipPlacement.from_measured_clip(
        clip,
        placement_id="pl_ic_0",
        track="V1",
        order_index=0,
        timeline_start_ticks=0,
        timeline_timebase_num=1,
        timeline_timebase_den=30000,
    )

    interchange = rc.EditableTimelineInterchange(
        interchange_id="ic_001",
        timeline_domain_id="tl_ic_0",
        timeline_timebase_num=1,
        timeline_timebase_den=30000,
        placements=(placement,),
        otio_schema_mode="EXPERIMENTAL_OTIO_LIKE",
        otio_float64_exact=True,
        otio_library_verification="NOT_OBSERVED",
        external_nle_import="NOT_OBSERVED",
    )
    assert interchange.external_nle_import == "NOT_OBSERVED"
    assert interchange.binding_eligible is False
    assert interchange.export_eligible is False
    reloaded = rc.EditableTimelineInterchange.from_record(interchange.to_record())
    assert reloaded == interchange
    assert interchange.digest() == interchange.interchange_digest
    assert len(interchange.digest()) == 64

    # EXPERIMENTAL_OTIO_LIKE cannot claim otio_library_verification == "VERIFIED"
    with pytest.raises(ValueError):
        rc.EditableTimelineInterchange(
            interchange_id="ic_bad_otio_mode",
            timeline_domain_id="tl_ic_0",
            timeline_timebase_num=1,
            timeline_timebase_den=30000,
            placements=(placement,),
            otio_schema_mode="EXPERIMENTAL_OTIO_LIKE",
            otio_library_verification="VERIFIED",
        )

    # > 2**53 coordinate must refuse otio_float64_exact=True and accept otio_float64_exact=False
    huge_placement = rc.ProposalClipPlacement(
        placement_id="pl_huge",
        clip_id=clip.clip_id,
        occurrence_id=placement.occurrence_id,
        revision_id=placement.revision_id,
        source_path=placement.source_path,
        source_sha256=placement.source_sha256,
        selected_stream_index=placement.selected_stream_index,
        core_refinement_id=placement.core_refinement_id,
        core_evidence_digest=placement.core_evidence_digest,
        handle_refinement_id=placement.handle_refinement_id,
        handle_evidence_digest=placement.handle_evidence_digest,
        source_timebase_num=1,
        source_timebase_den=1000,
        source_core_start_pts=0,
        source_core_end_pts=1000,
        source_handle_start_pts=0,
        source_handle_end_pts=1000,
        active_source_start_pts=0,
        active_source_end_pts=1000,
        track="V1",
        order_index=0,
        timeline_start_ticks=2**53 + 1,
        timeline_end_ticks=2**53 + 1001,
        timeline_timebase_num=1,
        timeline_timebase_den=1000,
    )
    with pytest.raises(ValueError, match=rc.OTIO_FLOAT64_CAPACITY_EXCEEDED):
        rc.EditableTimelineInterchange(
            interchange_id="ic_huge_strict",
            timeline_domain_id="tl_huge",
            timeline_timebase_num=1,
            timeline_timebase_den=1000,
            placements=(huge_placement,),
            otio_float64_exact=True,
        )
    ic_non_exact = rc.EditableTimelineInterchange(
        interchange_id="ic_huge_approx",
        timeline_domain_id="tl_huge",
        timeline_timebase_num=1,
        timeline_timebase_den=1000,
        placements=(huge_placement,),
        otio_float64_exact=False,
    )
    assert ic_non_exact.otio_float64_exact is False

    # Cannot claim external NLE import is verified
    with pytest.raises(ValueError):
        rc.EditableTimelineInterchange(
            interchange_id="ic_bad_nle",
            timeline_domain_id="tl_ic_0",
            timeline_timebase_num=1,
            timeline_timebase_den=30000,
            placements=(placement,),
            external_nle_import="VERIFIED",  # type: ignore[arg-type]
        )

    # clip.metadata["vip_fvs"] provenance & tamper checks
    vip_meta = rc.build_otio_clip_vip_fvs_metadata(placement, otio_float64_exact=True)
    clip_metadata = {"vip_fvs": vip_meta}
    verified = rc.verify_otio_clip_vip_fvs_metadata(clip_metadata)
    assert verified["provenance_digest"] == vip_meta["provenance_digest"]

    with pytest.raises(ValueError, match=rc.OTIO_PROVENANCE_METADATA_MISSING):
        rc.verify_otio_clip_vip_fvs_metadata({})
    with pytest.raises(ValueError, match=rc.OTIO_PROVENANCE_METADATA_MISSING):
        rc.verify_otio_clip_vip_fvs_metadata(None)

    tampered_meta = {"vip_fvs": {**vip_meta, "active_source_start_pts": 999999}}
    with pytest.raises(ValueError, match=rc.OTIO_PROVENANCE_METADATA_TAMPERED):
        rc.verify_otio_clip_vip_fvs_metadata(tampered_meta)


# ---------------------------------------------------------------------------
# 7. Iteration 2 Remediation Regression Tests (Fail-Closed & Defensive Guards)
# ---------------------------------------------------------------------------


def test_interchange_and_placement_from_record_fail_closed(tmp_path: Path) -> None:
    clip = _make_measured_clip(
        tmp_path,
        name="from_rec_clip",
        media_timescale=25,
        sample_deltas=(25, 25, 25, 25),
        core_span=(25, 50),
        handle_span=(0, 75),
    )
    placement = rc.ProposalClipPlacement.from_measured_clip(
        clip,
        placement_id="pl_fr_0",
        track="V1",
        order_index=0,
        timeline_start_ticks=0,
        timeline_timebase_num=1,
        timeline_timebase_den=25,
    )
    variant = rc.ReelsProposalVariant(
        variant_id="var_fr_0",
        variant_index=0,
        strategy_name="opener",
        target_duration_seconds=Rational(1, 1),
        actual_duration=Rational(1, 1),
        timeline_domain_id="tl_fr_0",
        timeline_timebase_num=1,
        timeline_timebase_den=25,
        placements=(placement,),
        seed=7,
        diversity_metadata={"tags": ["a"]},
        pinned_clip_digests=(clip.clip_digest,),
        distinct_occurrence_count=1,
    )
    proposal_set = rc.ReelsProposalSet(
        proposal_set_id="pset_fr_0",
        query="test",
        seed=7,
        requested_variant_count=1,
        status="PROPOSAL",
        variants=(variant,),
        pinned_input_clip_digests=(clip.clip_digest,),
    )
    interchange = rc.EditableTimelineInterchange.from_variant(
        variant,
        interchange_id="ic_fr_0",
        proposal_set_digest=proposal_set.digest(),
    )

    # EditableTimelineInterchange.from_record fail-closed checks
    base_ic_rec = interchange.to_record()
    stripped_ic = dict(base_ic_rec)
    del stripped_ic["interchange_digest"]
    stripped_ic["variant_id"] = "TAMPERED_VARIANT_ID"
    with pytest.raises(rc.ReelsContractError):
        rc.EditableTimelineInterchange.from_record(stripped_ic)

    for bad_digest in (None, "", "0" * 64, "not-hex"):
        bad_ic = dict(base_ic_rec)
        bad_ic["interchange_digest"] = bad_digest
        with pytest.raises(rc.ReelsContractError):
            rc.EditableTimelineInterchange.from_record(bad_ic)

    for required_key in (
        "binding_eligible",
        "export_eligible",
        "external_nle_import",
        "evidence_class",
        "schema_version",
        "otio_schema_mode",
        "otio_library_verification",
    ):
        missing_ic = dict(base_ic_rec)
        del missing_ic[required_key]
        with pytest.raises(rc.ReelsContractError):
            rc.EditableTimelineInterchange.from_record(missing_ic)

    extra_ic = dict(base_ic_rec)
    extra_ic["extra_junk"] = "ignored"
    with pytest.raises(rc.ReelsContractError):
        rc.EditableTimelineInterchange.from_record(extra_ic)

    # ProposalClipPlacement.from_record fail-closed checks
    base_pl_rec = placement.to_record()
    assert rc.ProposalClipPlacement.from_record(base_pl_rec) == placement
    for required_key in (
        "playback_speed",
        "transition",
        "endpoint_semantics",
        "evidence_class",
        "binding_eligible",
        "export_eligible",
        "schema_version",
    ):
        missing_pl = dict(base_pl_rec)
        del missing_pl[required_key]
        with pytest.raises(rc.ReelsContractError):
            rc.ProposalClipPlacement.from_record(missing_pl)

    extra_pl = dict(base_pl_rec)
    extra_pl["extra_junk"] = 123
    with pytest.raises(rc.ReelsContractError):
        rc.ProposalClipPlacement.from_record(extra_pl)

    # Roundtrip & fail-closed checks for MeasuredClipWithHandles, ReelsProposalVariant, ReelsProposalSet
    clip_rec = clip.to_record()
    assert rc.MeasuredClipWithHandles.from_record(clip_rec) == clip
    for bad_digest in (None, "", "f" * 64):
        bad_clip_rec = dict(clip_rec)
        bad_clip_rec["clip_digest"] = bad_digest
        with pytest.raises(rc.ReelsContractError):
            rc.MeasuredClipWithHandles.from_record(bad_clip_rec)
    missing_clip_rec = dict(clip_rec)
    del missing_clip_rec["binding_eligible"]
    with pytest.raises(rc.ReelsContractError):
        rc.MeasuredClipWithHandles.from_record(missing_clip_rec)

    var_rec = variant.to_record()
    assert rc.ReelsProposalVariant.from_record(var_rec) == variant
    for bad_digest in (None, "", "f" * 64):
        bad_var_rec = dict(var_rec)
        bad_var_rec["variant_digest"] = bad_digest
        with pytest.raises(rc.ReelsContractError):
            rc.ReelsProposalVariant.from_record(bad_var_rec)
    extra_var_rec = dict(var_rec)
    extra_var_rec["unexpected"] = True
    with pytest.raises(rc.ReelsContractError):
        rc.ReelsProposalVariant.from_record(extra_var_rec)

    pset_rec = proposal_set.to_record()
    assert rc.ReelsProposalSet.from_record(pset_rec) == proposal_set
    for bad_digest in (None, "", "f" * 64):
        bad_pset_rec = dict(pset_rec)
        bad_pset_rec["proposal_set_digest"] = bad_digest
        with pytest.raises(rc.ReelsContractError):
            rc.ReelsProposalSet.from_record(bad_pset_rec)
    missing_pset_rec = dict(pset_rec)
    del missing_pset_rec["export_eligible"]
    with pytest.raises(rc.ReelsContractError):
        rc.ReelsProposalSet.from_record(missing_pset_rec)

    # Also test int target_duration_seconds and INSUFFICIENT_DIVERSITY ReelsProposalSet roundtrip
    variant_int_dur = rc.ReelsProposalVariant(
        variant_id="var_fr_int",
        variant_index=0,
        strategy_name="opener_int",
        target_duration_seconds=1,
        actual_duration=Rational(1, 1),
        timeline_domain_id="tl_fr_int",
        timeline_timebase_num=1,
        timeline_timebase_den=25,
        placements=(placement,),
        seed=7,
        diversity_metadata={},
        pinned_clip_digests=(clip.clip_digest,),
        distinct_occurrence_count=1,
    )
    assert rc.ReelsProposalVariant.from_record(variant_int_dur.to_record()) == variant_int_dur
    refused_set = rc.ReelsProposalSet(
        proposal_set_id="pset_fr_insuff",
        query="test",
        seed=7,
        requested_variant_count=5,
        status="INSUFFICIENT_DIVERSITY",
        variants=(),
        refusal_reason=rc.INSUFFICIENT_DIVERSITY,
        pinned_input_clip_digests=(clip.clip_digest,),
    )
    assert rc.ReelsProposalSet.from_record(refused_set.to_record()) == refused_set


def test_proposal_variant_structural_signature_canonical_ordering(tmp_path: Path) -> None:
    clip_a = _make_measured_clip(
        tmp_path,
        name="ord_a",
        media_timescale=25,
        sample_deltas=(25, 25, 25),
        core_span=(0, 25),
        handle_span=(0, 50),
    )
    clip_b = _make_measured_clip(
        tmp_path,
        name="ord_b",
        media_timescale=25,
        sample_deltas=(25, 25, 25),
        core_span=(25, 50),
        handle_span=(0, 50),
    )
    p1 = rc.ProposalClipPlacement.from_measured_clip(
        clip_a,
        placement_id="pl_ord_1",
        track="V1",
        order_index=0,
        timeline_start_ticks=0,
        timeline_timebase_num=1,
        timeline_timebase_den=25,
    )
    p2 = rc.ProposalClipPlacement.from_measured_clip(
        clip_b,
        placement_id="pl_ord_2",
        track="V1",
        order_index=1,
        timeline_start_ticks=25,
        timeline_timebase_num=1,
        timeline_timebase_den=25,
    )
    v1 = rc.ReelsProposalVariant(
        variant_id="v_ord_1",
        variant_index=0,
        strategy_name="first",
        target_duration_seconds=2,
        actual_duration=Rational(2, 1),
        timeline_domain_id="tl_ord",
        timeline_timebase_num=1,
        timeline_timebase_den=25,
        placements=(p1, p2),
        seed=1,
        diversity_metadata={"order": "p1,p2"},
        pinned_clip_digests=(clip_a.clip_digest, clip_b.clip_digest),
        distinct_occurrence_count=2,
    )
    v2_reordered = rc.ReelsProposalVariant(
        variant_id="v_ord_2",
        variant_index=1,
        strategy_name="second_reordered_tuple",
        target_duration_seconds=2,
        actual_duration=Rational(2, 1),
        timeline_domain_id="tl_ord",
        timeline_timebase_num=1,
        timeline_timebase_den=25,
        placements=(p2, p1),
        seed=1,
        diversity_metadata={"order": "p2,p1"},
        pinned_clip_digests=(clip_a.clip_digest, clip_b.clip_digest),
        distinct_occurrence_count=2,
    )
    assert v1.structural_signature() == v2_reordered.structural_signature()
    with pytest.raises(rc.ReelsContractError, match=rc.INSUFFICIENT_DIVERSITY):
        rc.ReelsProposalSet(
            proposal_set_id="pset_reordered_clone",
            query="test",
            seed=1,
            requested_variant_count=2,
            status="PROPOSAL",
            variants=(v1, v2_reordered),
            pinned_input_clip_digests=(clip_a.clip_digest, clip_b.clip_digest),
        )


def test_synthetic_edit_plan_bridge_cross_checks_all_source_fields(tmp_path: Path) -> None:
    clip = _make_measured_clip(
        tmp_path,
        name="bridge_chk",
        media_timescale=25,
        sample_deltas=(25, 25, 25, 25),  # 0, 25, 50, 75
        core_span=(25, 50),
        handle_span=(0, 75),
    )
    valid_p = rc.ProposalClipPlacement.from_measured_clip(
        clip,
        placement_id="pl_bridge_0",
        track="V1",
        order_index=0,
        timeline_start_ticks=0,
        timeline_timebase_num=1,
        timeline_timebase_den=25,
    )
    decision = EditorialDecision(
        decision_id="dec_bridge_0",
        principal_kind="SYNTHETIC_HUMAN",
        principal_ref="fixture:editor",
        decided_on_refinement=clip.core_refinement["refinement_id"],
        decided_on_revision=1,
        decision_class="ACCEPT",
        rationale="test",
        fixture_scope="SYNTHETIC_FIXTURE",
    )

    def _build_with_tampered_placement(overrides: dict[str, object], *, r_tl: int = 25) -> None:
        rec = valid_p.to_record()
        rec.update(overrides)
        bad_p = rc.ProposalClipPlacement.from_record(rec)
        dur = bad_p.timeline_duration_rational()
        bad_var = rc.ReelsProposalVariant(
            variant_id="var_bad_bridge",
            variant_index=0,
            strategy_name="bad",
            target_duration_seconds=1,
            actual_duration=Rational(dur.numerator, dur.denominator),
            timeline_domain_id="tl_bad_bridge",
            timeline_timebase_num=1,
            timeline_timebase_den=r_tl,
            placements=(bad_p,),
            seed=1,
            diversity_metadata={},
            pinned_clip_digests=(clip.clip_digest,),
            distinct_occurrence_count=1,
        )
        rc.build_synthetic_edit_plan_from_variant(
            bad_var,
            measured_clips=(clip,),
            decisions={clip.core_refinement["refinement_id"]: decision},
            plan_id="plan_bad_bridge",
            plan_revision=1,
        )

    with pytest.raises(rc.ReelsContractError):
        _build_with_tampered_placement({"source_path": "/synthetic/other_path.mp4"})
    with pytest.raises(rc.ReelsContractError):
        _build_with_tampered_placement(
            {"source_timebase_num": 2, "timeline_end_ticks": 50}
        )
    with pytest.raises(rc.ReelsContractError):
        _build_with_tampered_placement(
            {"source_timebase_den": 100, "timeline_timebase_den": 100, "timeline_end_ticks": 25},
            r_tl=100,
        )
    with pytest.raises(rc.ReelsContractError):
        _build_with_tampered_placement({"source_core_start_pts": 10})
    with pytest.raises(rc.ReelsContractError):
        _build_with_tampered_placement({"source_core_end_pts": 60})
    with pytest.raises(rc.ReelsContractError):
        _build_with_tampered_placement({"source_handle_start_pts": 5})
    with pytest.raises(rc.ReelsContractError):
        _build_with_tampered_placement({"source_handle_end_pts": 70})


def test_measured_clip_tail_derivation_must_match_handle_uncertainty(tmp_path: Path) -> None:
    tail = _make_measured_clip(
        tmp_path,
        name="tail_deriv_chk",
        media_timescale=1000,
        sample_deltas=(40, 40, 40, 40),
        core_span=(40, 160),
        handle_span=(0, 160),
        end_is_stream_tail=True,
    )
    with pytest.raises(rc.ReelsContractError):
        rc.MeasuredClipWithHandles(
            clip_id="bad_tail_deriv",
            occurrence_binding=tail.occurrence_binding,
            core_refinement=tail.core_refinement_dict(),
            handle_refinement=tail.handle_refinement_dict(),
            end_is_stream_tail=True,
            end_boundary_evidence="DERIVED_STREAM_TAIL",
            interval_end_state="DERIVED_NOT_OBSERVED",
            last_frame_extent_state="UNCERTAIN",
            tail_derivation="WRONG_FABRICATED_DERIVATION",
            tail_handle_clipped_reason=None,
            uncertainty=tuple(tail.handle_refinement_dict()["uncertainty"]),
        )


def test_occurrence_stream_binding_from_candidate_strict_validation() -> None:
    base_cand = {
        "occurrence_id": "occ_strict_1",
        "revision_id": "rev_strict_1",
        "content_id": "content_strict_1",
        "source_path": "/synthetic/strict.mp4",
        "source_sha256": "a" * 64,
        "row_id": 0,
        "generation_id": "gen_1",
        "space_id": "space_1",
        "occurrence_identity_state": "VERIFIED",
    }
    with pytest.raises((TypeError, rc.ReelsContractError)):
        rc.OccurrenceStreamBinding.from_candidate(
            {**base_cand, "selected_stream_index": True},
            manifest_digest="b" * 64,
            inventory_digest="c" * 64,
        )
    with pytest.raises((TypeError, rc.ReelsContractError)):
        rc.OccurrenceStreamBinding.from_candidate(
            {**base_cand, "selected_stream_index": False},
            manifest_digest="b" * 64,
            inventory_digest="c" * 64,
        )
    with pytest.raises(rc.ReelsContractError):
        rc.OccurrenceStreamBinding.from_candidate(
            {**base_cand, "selected_stream_index": -1},
            manifest_digest="b" * 64,
            inventory_digest="c" * 64,
        )
    with pytest.raises(TypeError):
        rc.OccurrenceStreamBinding.from_candidate(
            {**base_cand, "selected_stream_index": 1.0},
            manifest_digest="b" * 64,
            inventory_digest="c" * 64,
        )
    with pytest.raises(rc.ReelsContractError):
        rc.OccurrenceStreamBinding.from_candidate(
            {**base_cand, "selected_stream_index": 0},
            manifest_digest="b" * 64,
            inventory_digest="c" * 64,
            occurrence_identity_state="",  # type: ignore[arg-type]
        )


def test_defensive_hardening_huge_int_overflow_metadata_and_nul_byte(tmp_path: Path) -> None:
    # 1. Huge integer (> 10**308) must never raise OverflowError
    assert rc.check_float64_exact_rational(10**400, 1, Fraction(10**400, 1)) is False
    assert rc.check_float64_exact_rational(1, 10**400, Fraction(1, 10**400)) is False
    with pytest.raises(rc.ReelsContractError, match=rc.OTIO_FLOAT64_CAPACITY_EXCEEDED):
        rc.otio_rational_time_components(10**400, 1, 1, strict=True)
    val_inf, rate_inf, exact_inf = rc.otio_rational_time_components(10**400, 1, 1, strict=False)
    assert exact_inf is False
    assert math.isinf(val_inf) and val_inf > 0
    assert rate_inf == 1.0
    val_ninf, _, exact_ninf = rc.otio_rational_time_components(-(10**400), 1, 1, strict=False)
    assert exact_ninf is False
    assert math.isinf(val_ninf) and val_ninf < 0

    # 2. OTIO metadata non-JSON and zero-duration guards
    clip = _make_measured_clip(
        tmp_path,
        name="otio_hardening",
        media_timescale=25,
        sample_deltas=(25, 25, 25),
        core_span=(0, 25),
        handle_span=(0, 50),
    )
    placement = rc.ProposalClipPlacement.from_measured_clip(
        clip,
        placement_id="pl_otio_h",
        track="V1",
        order_index=0,
        timeline_start_ticks=0,
        timeline_timebase_num=1,
        timeline_timebase_den=25,
    )
    vip_meta = rc.build_otio_clip_vip_fvs_metadata(placement, otio_float64_exact=True)
    non_json_meta = {"vip_fvs": {**vip_meta, "extra": {1, 2}}}
    with pytest.raises(rc.ReelsContractError, match=rc.OTIO_PROVENANCE_METADATA_TAMPERED):
        rc.verify_otio_clip_vip_fvs_metadata(non_json_meta)
    nan_meta = {"vip_fvs": {**vip_meta, "extra": float("nan")}}
    with pytest.raises(rc.ReelsContractError, match=rc.OTIO_PROVENANCE_METADATA_TAMPERED):
        rc.verify_otio_clip_vip_fvs_metadata(nan_meta)

    zero_dur_payload = dict(vip_meta)
    zero_dur_payload["active_source_end_pts"] = zero_dur_payload["active_source_start_pts"]
    zero_dur_payload["timeline_end_ticks"] = zero_dur_payload["timeline_start_ticks"]
    zero_dur_payload["provenance_digest"] = rc.compute_vip_fvs_metadata_digest(zero_dur_payload)
    with pytest.raises(rc.ReelsContractError, match=rc.OTIO_PROVENANCE_METADATA_TAMPERED):
        rc.verify_otio_clip_vip_fvs_metadata({"vip_fvs": zero_dur_payload})

    # 3. NUL byte in ProposalClipPlacement.source_path must fail
    bad_pl_rec = placement.to_record()
    bad_pl_rec["source_path"] = "/synthetic/bad\x00path.mp4"
    with pytest.raises(rc.ReelsContractError):
        rc.ProposalClipPlacement.from_record(bad_pl_rec)

