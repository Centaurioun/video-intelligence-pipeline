"""Authoritative exact-rational editable timeline interchange & bounded OTIO representation for W5 / M4.

Implements a fail-closed two-tier timeline interchange layer:
- Tier 1: ``EditableTimelineInterchange`` (``vip_fvs.editable_timeline_interchange.v1``) preserving
  exact integer source PTS + rational timebase independently of destination timeline montage
  placement ticks (Binding Clarification A & Erratum A), plus lossless round-trip to
  ``ReelsProposalVariant``.
- Tier 2: OpenTimelineIO-compatible JSON / dictionary adapter (``Timeline.1``, ``Stack.1``,
  ``Track.1``, ``Clip.1``, ``Gap.1``, ``TimeRange.1``, ``RationalTime.1``, ``ExternalReference.1``)
  with authoritative ``clip.metadata["vip_fvs"]`` SHA-256 provenance digest verification and
  IEEE-754 float64 exact-integer rational checks without ``int()`` truncation (Binding Clarification B).
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import errno
from fractions import Fraction
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from typing import Any, Literal

from gate3.rational import Rational
from vip_fvs.reels_contracts import (
    EDITABLE_TIMELINE_INTERCHANGE_SCHEMA,
    MAX_FLOAT64_EXACT_INT,
    OTIO_CLIP_PROVENANCE_SCHEMA,
    OTIO_FLOAT64_CAPACITY_EXCEEDED,
    OTIO_PROVENANCE_METADATA_MISSING,
    OTIO_PROVENANCE_METADATA_TAMPERED,
    TIMEBASE_MISMATCH,
    EditableTimelineInterchange,
    ProposalClipPlacement,
    ReelsContractError,
    ReelsProposalVariant,
    build_otio_clip_vip_fvs_metadata,
    canonical_json_bytes_for,
    canonical_json_digest,
    check_float64_exact_rational,
    load_canonical_json_bytes,
    otio_rational_time_components,
    shared_timeline_rate,
    source_duration_to_timeline_ticks,
    source_time_rational,
    thaw_value,
    verify_otio_clip_vip_fvs_metadata,
)


INTERCHANGE_SYMLINK_REFUSED = "INTERCHANGE_SYMLINK_REFUSED"
INTERCHANGE_HARDLINK_REFUSED = "INTERCHANGE_HARDLINK_REFUSED"
INTERCHANGE_NOT_REGULAR = "INTERCHANGE_NOT_REGULAR"
INTERCHANGE_PATH_CONTAINMENT_VIOLATION = "INTERCHANGE_PATH_CONTAINMENT_VIOLATION"
INTERCHANGE_DIGEST_MISMATCH = "INTERCHANGE_DIGEST_MISMATCH"
INVALID_INTERCHANGE_JSON = "INVALID_INTERCHANGE_JSON"
INVALID_OTIO_TIMELINE_STRUCTURE = "INVALID_OTIO_TIMELINE_STRUCTURE"

_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_DARWIN_SYSTEM_SYMLINK_ROOTS = ("var", "tmp", "etc")

_ISOLATED_OTIO_VENV_PYTHON = Path(
    "/Users/yusuf/Repos/vip-antigravity-20261122-workspace/.worktrees/teamwork-20261122/venvs/w5-m4/bin/python"
)


class TimelineInterchangeRefusal(ReelsContractError):
    """Fail-closed refusal during editable timeline interchange or OTIO import/export."""

    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        self.reason = code
        message = code if not detail else f"{code}: {detail}"
        super().__init__(message)


def _require_exact_int(value: Any, name: str, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an exact int (never bool/float)")
    if minimum is not None and value < minimum:
        raise TimelineInterchangeRefusal(
            "INVALID_INTERCHANGE_PARAMETER",
            f"{name} must be >= {minimum}, got {value}",
        )
    return value


def _require_non_empty_str(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise TimelineInterchangeRefusal(
            "INVALID_INTERCHANGE_PARAMETER",
            f"{name} must be a non-empty string",
        )
    return value


def is_opentimelineio_available() -> bool:
    """Return True if the actual ``opentimelineio`` Python library is importable."""
    try:
        import opentimelineio as _otio  # type: ignore[import-not-found]  # noqa: F401

        return True
    except Exception:
        pass
    if _ISOLATED_OTIO_VENV_PYTHON.is_file():
        try:
            proc = subprocess.run(
                [str(_ISOLATED_OTIO_VENV_PYTHON), "-c", "import opentimelineio"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            return proc.returncode == 0
        except Exception:
            return False
    return False


def _verify_otio_json_with_library(otio_json_text: str) -> bool:
    """Verify OTIO JSON round-trip with actual ``opentimelineio`` library if available."""
    try:
        import opentimelineio as otio  # type: ignore[import-not-found]

        tl = otio.adapters.read_from_string(otio_json_text, "otio_json")
        reserialized = otio.adapters.write_to_string(tl, "otio_json")
        return isinstance(reserialized, str) and '"OTIO_SCHEMA"' in reserialized
    except Exception:
        pass
    if _ISOLATED_OTIO_VENV_PYTHON.is_file():
        script = (
            "import sys, opentimelineio as otio\n"
            "raw = sys.stdin.read()\n"
            "tl = otio.adapters.read_from_string(raw, 'otio_json')\n"
            "out = otio.adapters.write_to_string(tl, 'otio_json')\n"
            "assert 'Timeline.1' in out\n"
        )
        try:
            proc = subprocess.run(
                [str(_ISOLATED_OTIO_VENV_PYTHON), "-c", script],
                input=otio_json_text,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            return proc.returncode == 0
        except Exception:
            return False
    return False


def _placement_is_float64_exact(placement: ProposalClipPlacement) -> bool:
    for pts in (
        placement.source_handle_start_pts,
        placement.source_core_start_pts,
        placement.source_core_end_pts,
        placement.source_handle_end_pts,
        placement.active_source_start_pts,
        placement.active_source_end_pts,
        placement.active_source_end_pts - placement.active_source_start_pts,
        placement.source_handle_end_pts - placement.source_handle_start_pts,
    ):
        _, _, ok = otio_rational_time_components(
            pts,
            placement.source_timebase_num,
            placement.source_timebase_den,
            strict=False,
        )
        if not ok:
            return False
    for ticks in (
        placement.timeline_start_ticks,
        placement.timeline_end_ticks,
        placement.timeline_end_ticks - placement.timeline_start_ticks,
    ):
        _, _, ok = otio_rational_time_components(
            ticks,
            placement.timeline_timebase_num,
            placement.timeline_timebase_den,
            strict=False,
        )
        if not ok:
            return False
    return True


def _make_rational_time_dict(
    ticks: int,
    timebase_num: int,
    timebase_den: int,
    *,
    strict: bool,
) -> tuple[dict[str, Any], bool]:
    try:
        val_f, rate_f, exact = otio_rational_time_components(
            ticks,
            timebase_num,
            timebase_den,
            strict=strict,
        )
    except ReelsContractError as exc:
        if OTIO_FLOAT64_CAPACITY_EXCEEDED in str(exc):
            raise TimelineInterchangeRefusal(
                OTIO_FLOAT64_CAPACITY_EXCEEDED,
                f"ticks={ticks} at {timebase_num}/{timebase_den} exceeds IEEE-754 float64 exact integer capacity",
            ) from exc
        raise
    return {
        "OTIO_SCHEMA": "RationalTime.1",
        "value": val_f,
        "rate": rate_f,
    }, exact


def _make_time_range_dict(
    start_ticks: int,
    duration_ticks: int,
    timebase_num: int,
    timebase_den: int,
    *,
    strict: bool,
) -> tuple[dict[str, Any], bool]:
    start_rt, exact_start = _make_rational_time_dict(
        start_ticks, timebase_num, timebase_den, strict=strict
    )
    dur_rt, exact_dur = _make_rational_time_dict(
        duration_ticks, timebase_num, timebase_den, strict=strict
    )
    return {
        "OTIO_SCHEMA": "TimeRange.1",
        "start_time": start_rt,
        "duration": dur_rt,
    }, (exact_start and exact_dur)


# ---------------------------------------------------------------------------
# Tier 1 — Authoritative Exact-Rational EditableTimelineInterchange
# ---------------------------------------------------------------------------


def build_editable_timeline_interchange(
    variant_or_placements: ReelsProposalVariant | Sequence[ProposalClipPlacement],
    *,
    interchange_id: str | None = None,
    timeline_domain_id: str = "reels-montage-v1",
    proposal_set_digest: str | None = None,
    synthetic_plan_digest: str | None = None,
    strict_float64: bool = False,
    verify_with_otio_library: bool = True,
) -> EditableTimelineInterchange:
    """Build a fail-closed ``EditableTimelineInterchange`` from a variant or sequence of placements."""
    if not isinstance(strict_float64, bool):
        raise TypeError("strict_float64 must be bool")
    if not isinstance(verify_with_otio_library, bool):
        raise TypeError("verify_with_otio_library must be bool")

    if isinstance(variant_or_placements, ReelsProposalVariant):
        variant = variant_or_placements
        placements = variant.placements
        resolved_domain_id = variant.timeline_domain_id
        tl_num = variant.timeline_timebase_num
        tl_den = variant.timeline_timebase_den
        variant_id: str | None = variant.variant_id
        variant_digest: str | None = variant.variant_digest
        default_ichg_id = f"ichg_{variant.variant_id}_{variant.variant_digest[:12]}"
    elif isinstance(variant_or_placements, Sequence) and not isinstance(
        variant_or_placements, (str, bytes, bytearray)
    ):
        placements = tuple(variant_or_placements)
        if not placements:
            raise TimelineInterchangeRefusal(
                "EMPTY_INTERCHANGE_PLACEMENTS",
                "at least one ProposalClipPlacement is required",
            )
        if any(not isinstance(p, ProposalClipPlacement) for p in placements):
            raise TypeError("all placements must be ProposalClipPlacement")
        resolved_domain_id = _require_non_empty_str(timeline_domain_id, "timeline_domain_id")
        r_tl = shared_timeline_rate(
            [(p.source_timebase_num, p.source_timebase_den) for p in placements]
        )
        tl_num = 1
        tl_den = r_tl
        variant_id = None
        variant_digest = None
        seed_digest = canonical_json_digest([p.to_record() for p in placements])
        default_ichg_id = f"ichg_{seed_digest[:16]}"
    else:
        raise TypeError(
            "variant_or_placements must be ReelsProposalVariant or a sequence of ProposalClipPlacement"
        )

    resolved_interchange_id = (
        _require_non_empty_str(interchange_id, "interchange_id")
        if interchange_id is not None
        else default_ichg_id
    )

    all_exact = all(_placement_is_float64_exact(p) for p in placements)
    if strict_float64 and not all_exact:
        raise TimelineInterchangeRefusal(
            OTIO_FLOAT64_CAPACITY_EXCEEDED,
            "one or more placement PTS or timeline coordinates exceed IEEE-754 float64 exact integer capacity",
        )

    otio_mode: Literal["OPENTIMELINEIO", "EXPERIMENTAL_OTIO_LIKE"] = "EXPERIMENTAL_OTIO_LIKE"
    otio_lib_state: Literal["VERIFIED", "NOT_OBSERVED"] = "NOT_OBSERVED"

    provisional = EditableTimelineInterchange(
        interchange_id=resolved_interchange_id,
        timeline_domain_id=resolved_domain_id,
        timeline_timebase_num=tl_num,
        timeline_timebase_den=tl_den,
        placements=placements,
        variant_id=variant_id,
        variant_digest=variant_digest,
        proposal_set_digest=proposal_set_digest,
        synthetic_plan_digest=synthetic_plan_digest,
        otio_schema_mode=otio_mode,
        otio_float64_exact=all_exact,
        otio_library_verification=otio_lib_state,
        external_nle_import="NOT_OBSERVED",
    )

    if verify_with_otio_library and is_opentimelineio_available():
        otio_payload = _build_otio_timeline_dict_internal(
            provisional,
            strict_float64=strict_float64,
        )
        otio_json_str = canonical_json_bytes_for(otio_payload).decode("utf-8")
        if _verify_otio_json_with_library(otio_json_str):
            return EditableTimelineInterchange(
                interchange_id=resolved_interchange_id,
                timeline_domain_id=resolved_domain_id,
                timeline_timebase_num=tl_num,
                timeline_timebase_den=tl_den,
                placements=placements,
                variant_id=variant_id,
                variant_digest=variant_digest,
                proposal_set_digest=proposal_set_digest,
                synthetic_plan_digest=synthetic_plan_digest,
                otio_schema_mode="OPENTIMELINEIO",
                otio_float64_exact=all_exact,
                otio_library_verification="VERIFIED",
                external_nle_import="NOT_OBSERVED",
            )

    return provisional


def interchange_to_variant(
    interchange: EditableTimelineInterchange,
    *,
    variant_id: str | None = None,
    strategy_name: str = "INTERCHANGE_ROUNDTRIP",
    target_duration_seconds: int | Rational = 30,
    seed: int = 0,
    variant_index: int = 0,
    diversity_metadata: Mapping[str, Any] | None = None,
    pinned_clip_digests: Sequence[str] | None = None,
) -> ReelsProposalVariant:
    """Reconstruct a ``ReelsProposalVariant`` from an ``EditableTimelineInterchange``."""
    if not isinstance(interchange, EditableTimelineInterchange):
        raise TypeError("interchange must be EditableTimelineInterchange")

    resolved_variant_id = (
        _require_non_empty_str(variant_id, "variant_id")
        if variant_id is not None
        else (interchange.variant_id or f"var_{interchange.interchange_id}")
    )

    total_duration_frac = sum(
        (p.timeline_duration_rational() for p in interchange.placements),
        Fraction(0, 1),
    )
    actual_duration = Rational(total_duration_frac.numerator, total_duration_frac.denominator)
    distinct_occ_count = len({p.occurrence_id for p in interchange.placements})

    if pinned_clip_digests is not None:
        resolved_pinned = tuple(str(d) for d in pinned_clip_digests)
    else:
        resolved_pinned = tuple(
            dict.fromkeys(p.core_evidence_digest for p in interchange.placements)
        )

    if diversity_metadata is not None:
        resolved_diversity: Mapping[str, Any] = thaw_value(diversity_metadata)
    else:
        ordered = sorted(
            interchange.placements,
            key=lambda p: (
                p.track,
                p.timeline_start_ticks,
                p.order_index,
                p.timeline_end_ticks,
                p.occurrence_id,
                p.core_refinement_id,
            ),
        )
        sig = [
            [
                p.occurrence_id,
                p.core_refinement_id,
                p.active_source_start_pts,
                p.active_source_end_pts,
                p.track,
                p.order_index,
                p.timeline_start_ticks,
                p.timeline_end_ticks,
            ]
            for p in ordered
        ]
        resolved_diversity = {
            "strategy_name": strategy_name,
            "structural_signature": sig,
            "roundtrip_interchange_id": interchange.interchange_id,
        }

    return ReelsProposalVariant(
        variant_id=resolved_variant_id,
        variant_index=variant_index,
        strategy_name=strategy_name,
        target_duration_seconds=target_duration_seconds,
        actual_duration=actual_duration,
        timeline_domain_id=interchange.timeline_domain_id,
        timeline_timebase_num=interchange.timeline_timebase_num,
        timeline_timebase_den=interchange.timeline_timebase_den,
        placements=interchange.placements,
        seed=seed,
        diversity_metadata=resolved_diversity,
        pinned_clip_digests=resolved_pinned,
        distinct_occurrence_count=distinct_occ_count,
    )


# ---------------------------------------------------------------------------
# Tier 2 — OTIO Dictionary / JSON Adapter Export & Fail-Closed Import
# ---------------------------------------------------------------------------


def _build_otio_timeline_dict_internal(
    interchange: EditableTimelineInterchange,
    *,
    strict_float64: bool,
) -> dict[str, Any]:
    if strict_float64 and not interchange.otio_float64_exact:
        raise TimelineInterchangeRefusal(
            OTIO_FLOAT64_CAPACITY_EXCEEDED,
            "interchange has otio_float64_exact=False while strict_float64=True",
        )

    tl_num = interchange.timeline_timebase_num
    tl_den = interchange.timeline_timebase_den
    global_start_rt, _ = _make_rational_time_dict(0, tl_num, tl_den, strict=strict_float64)

    by_track: dict[str, list[ProposalClipPlacement]] = {}
    for p in interchange.placements:
        by_track.setdefault(p.track, []).append(p)

    track_dicts: list[dict[str, Any]] = []
    for track_name in sorted(by_track.keys()):
        ordered_placements = sorted(
            by_track[track_name],
            key=lambda p: (p.timeline_start_ticks, p.order_index),
        )
        children: list[dict[str, Any]] = []
        cursor_ticks = 0

        for p in ordered_placements:
            if p.timeline_start_ticks < cursor_ticks:
                raise TimelineInterchangeRefusal(
                    INVALID_OTIO_TIMELINE_STRUCTURE,
                    f"overlapping placement {p.placement_id!r} on track {track_name!r}",
                )
            gap_ticks = p.timeline_start_ticks - cursor_ticks
            if gap_ticks > 0:
                gap_range, _ = _make_time_range_dict(
                    0,
                    gap_ticks,
                    tl_num,
                    tl_den,
                    strict=strict_float64,
                )
                children.append(
                    {
                        "OTIO_SCHEMA": "Gap.1",
                        "name": f"gap_{track_name}_{cursor_ticks}_{p.timeline_start_ticks}",
                        "source_range": gap_range,
                        "effects": [],
                        "markers": [],
                        "enabled": True,
                        "metadata": {
                            "vip_fvs_gap": {
                                "track": track_name,
                                "timeline_start_ticks": cursor_ticks,
                                "timeline_end_ticks": p.timeline_start_ticks,
                                "timeline_timebase_num": tl_num,
                                "timeline_timebase_den": tl_den,
                            }
                        },
                    }
                )

            active_dur_pts = p.active_source_end_pts - p.active_source_start_pts
            source_range, exact_src = _make_time_range_dict(
                p.active_source_start_pts,
                active_dur_pts,
                p.source_timebase_num,
                p.source_timebase_den,
                strict=strict_float64,
            )

            handle_dur_pts = p.source_handle_end_pts - p.source_handle_start_pts
            available_range, exact_avail = _make_time_range_dict(
                p.source_handle_start_pts,
                handle_dur_pts,
                p.source_timebase_num,
                p.source_timebase_den,
                strict=strict_float64,
            )

            clip_exact = exact_src and exact_avail and _placement_is_float64_exact(p)
            if strict_float64 and not clip_exact:
                raise TimelineInterchangeRefusal(
                    OTIO_FLOAT64_CAPACITY_EXCEEDED,
                    f"clip {p.placement_id!r} exceeds IEEE-754 float64 exact integer capacity",
                )

            vip_meta = build_otio_clip_vip_fvs_metadata(
                p,
                otio_float64_exact=clip_exact,
            )

            media_ref = {
                "OTIO_SCHEMA": "ExternalReference.1",
                "name": f"{p.occurrence_id}:{p.selected_stream_index}",
                "target_url": p.source_path,
                "available_range": available_range,
                "metadata": {
                    "vip_fvs_media": {
                        "occurrence_id": p.occurrence_id,
                        "revision_id": p.revision_id,
                        "source_sha256": p.source_sha256,
                        "selected_stream_index": p.selected_stream_index,
                    }
                },
            }

            children.append(
                {
                    "OTIO_SCHEMA": "Clip.1",
                    "name": p.placement_id,
                    "source_range": source_range,
                    "available_range": available_range,
                    "media_reference": media_ref,
                    "effects": [],
                    "markers": [],
                    "enabled": True,
                    "metadata": {
                        "vip_fvs": vip_meta,
                    },
                }
            )
            cursor_ticks = p.timeline_end_ticks

        track_dicts.append(
            {
                "OTIO_SCHEMA": "Track.1",
                "name": track_name,
                "kind": "Video",
                "source_range": None,
                "effects": [],
                "markers": [],
                "enabled": True,
                "metadata": {"vip_fvs_track": {"track": track_name}},
                "children": children,
            }
        )

    return {
        "OTIO_SCHEMA": "Timeline.1",
        "name": interchange.interchange_id,
        "global_start_time": global_start_rt,
        "tracks": {
            "OTIO_SCHEMA": "Stack.1",
            "name": "tracks",
            "source_range": None,
            "effects": [],
            "markers": [],
            "enabled": True,
            "metadata": {},
            "children": track_dicts,
        },
        "metadata": {
            "vip_fvs_interchange": {
                "schema_version": EDITABLE_TIMELINE_INTERCHANGE_SCHEMA,
                "interchange_id": interchange.interchange_id,
                "timeline_domain_id": interchange.timeline_domain_id,
                "timeline_timebase_num": interchange.timeline_timebase_num,
                "timeline_timebase_den": interchange.timeline_timebase_den,
                "variant_id": interchange.variant_id,
                "variant_digest": interchange.variant_digest,
                "proposal_set_digest": interchange.proposal_set_digest,
                "synthetic_plan_digest": interchange.synthetic_plan_digest,
                "otio_schema_mode": interchange.otio_schema_mode,
                "otio_float64_exact": interchange.otio_float64_exact,
                "otio_library_verification": interchange.otio_library_verification,
                "external_nle_import": interchange.external_nle_import,
                "evidence_class": interchange.evidence_class,
                "binding_eligible": interchange.binding_eligible,
                "export_eligible": interchange.export_eligible,
                "interchange_digest": interchange.interchange_digest,
            }
        },
    }


def export_otio_timeline_dict(
    interchange: EditableTimelineInterchange,
    *,
    strict_float64: bool = True,
) -> dict[str, Any]:
    """Export an ``EditableTimelineInterchange`` to an OTIO-compatible ``Timeline.1`` dictionary."""
    if not isinstance(interchange, EditableTimelineInterchange):
        raise TypeError("interchange must be EditableTimelineInterchange")
    if not isinstance(strict_float64, bool):
        raise TypeError("strict_float64 must be bool")
    return _build_otio_timeline_dict_internal(interchange, strict_float64=strict_float64)


def _extract_rational_time_pair(rt_obj: Any, context: str) -> tuple[float | int, float | int]:
    if not isinstance(rt_obj, Mapping) or rt_obj.get("OTIO_SCHEMA") != "RationalTime.1":
        raise TimelineInterchangeRefusal(
            OTIO_PROVENANCE_METADATA_TAMPERED,
            f"{context} must be a RationalTime.1 mapping",
        )
    if "value" not in rt_obj or "rate" not in rt_obj:
        raise TimelineInterchangeRefusal(
            OTIO_PROVENANCE_METADATA_TAMPERED,
            f"{context} is missing value or rate",
        )
    val = rt_obj["value"]
    rate = rt_obj["rate"]
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise TimelineInterchangeRefusal(
            OTIO_PROVENANCE_METADATA_TAMPERED,
            f"{context}.value must be int or float (never bool)",
        )
    if isinstance(rate, bool) or not isinstance(rate, (int, float)):
        raise TimelineInterchangeRefusal(
            OTIO_PROVENANCE_METADATA_TAMPERED,
            f"{context}.rate must be int or float (never bool)",
        )
    return val, rate


def _verify_time_range_matches_authoritative(
    tr_obj: Any,
    *,
    expected_start_ticks: int,
    expected_duration_ticks: int,
    timebase_num: int,
    timebase_den: int,
    check_exact: bool,
    context: str,
) -> None:
    if not isinstance(tr_obj, Mapping) or tr_obj.get("OTIO_SCHEMA") != "TimeRange.1":
        raise TimelineInterchangeRefusal(
            OTIO_PROVENANCE_METADATA_TAMPERED,
            f"{context} must be a TimeRange.1 mapping",
        )
    start_val, start_rate = _extract_rational_time_pair(
        tr_obj.get("start_time"), f"{context}.start_time"
    )
    dur_val, dur_rate = _extract_rational_time_pair(
        tr_obj.get("duration"), f"{context}.duration"
    )
    if check_exact:
        expected_start_frac = source_time_rational(
            expected_start_ticks, timebase_num, timebase_den
        )
        expected_dur_frac = source_time_rational(
            expected_duration_ticks, timebase_num, timebase_den
        )
        if not check_float64_exact_rational(start_val, start_rate, expected_start_frac):
            raise TimelineInterchangeRefusal(
                OTIO_PROVENANCE_METADATA_TAMPERED,
                f"{context}.start_time ({start_val}/{start_rate}) does not exactly equal {expected_start_frac}",
            )
        if not check_float64_exact_rational(dur_val, dur_rate, expected_dur_frac):
            raise TimelineInterchangeRefusal(
                OTIO_PROVENANCE_METADATA_TAMPERED,
                f"{context}.duration ({dur_val}/{dur_rate}) does not exactly equal {expected_dur_frac}",
            )


def import_otio_timeline_dict(
    otio_dict: Mapping[str, Any],
    *,
    require_exact_float64: bool = True,
) -> EditableTimelineInterchange:
    """Parse and validate an OTIO ``Timeline.1`` dictionary into an ``EditableTimelineInterchange``."""
    if not isinstance(otio_dict, Mapping):
        raise TypeError("otio_dict must be a Mapping")
    if not isinstance(require_exact_float64, bool):
        raise TypeError("require_exact_float64 must be bool")

    if otio_dict.get("OTIO_SCHEMA") != "Timeline.1":
        raise TimelineInterchangeRefusal(
            INVALID_OTIO_TIMELINE_STRUCTURE,
            f"expected OTIO_SCHEMA='Timeline.1', got {otio_dict.get('OTIO_SCHEMA')!r}",
        )

    top_meta = otio_dict.get("metadata")
    if not isinstance(top_meta, Mapping) or "vip_fvs_interchange" not in top_meta:
        raise TimelineInterchangeRefusal(
            OTIO_PROVENANCE_METADATA_MISSING,
            "missing top-level metadata['vip_fvs_interchange']",
        )
    ichg_meta = top_meta["vip_fvs_interchange"]
    if not isinstance(ichg_meta, Mapping):
        raise TimelineInterchangeRefusal(
            OTIO_PROVENANCE_METADATA_MISSING,
            "metadata['vip_fvs_interchange'] must be a Mapping",
        )
    if ichg_meta.get("schema_version") != EDITABLE_TIMELINE_INTERCHANGE_SCHEMA:
        raise TimelineInterchangeRefusal(
            OTIO_PROVENANCE_METADATA_TAMPERED,
            "invalid vip_fvs_interchange schema_version",
        )

    declared_exact = ichg_meta.get("otio_float64_exact")
    if not isinstance(declared_exact, bool):
        raise TimelineInterchangeRefusal(
            OTIO_PROVENANCE_METADATA_TAMPERED,
            "vip_fvs_interchange.otio_float64_exact must be bool",
        )
    if require_exact_float64 and not declared_exact:
        raise TimelineInterchangeRefusal(
            OTIO_FLOAT64_CAPACITY_EXCEEDED,
            "OTIO timeline declared otio_float64_exact=False while require_exact_float64=True",
        )

    try:
        tl_num = _require_exact_int(
            ichg_meta.get("timeline_timebase_num"), "timeline_timebase_num", minimum=1
        )
        tl_den = _require_exact_int(
            ichg_meta.get("timeline_timebase_den"), "timeline_timebase_den", minimum=1
        )
    except (TypeError, TimelineInterchangeRefusal) as exc:
        raise TimelineInterchangeRefusal(
            OTIO_PROVENANCE_METADATA_TAMPERED,
            "invalid timeline_timebase_num/den in vip_fvs_interchange",
        ) from exc

    # Verify global_start_time
    global_start = otio_dict.get("global_start_time")
    if global_start is not None:
        gs_val, gs_rate = _extract_rational_time_pair(global_start, "global_start_time")
        if not check_float64_exact_rational(gs_val, gs_rate, Fraction(0, 1)) or Fraction(
            gs_rate
        ) != Fraction(tl_den, tl_num):
            raise TimelineInterchangeRefusal(
                OTIO_PROVENANCE_METADATA_TAMPERED,
                "global_start_time does not match timeline timebase at 0.0",
            )

    tracks_stack = otio_dict.get("tracks")
    if not isinstance(tracks_stack, Mapping) or tracks_stack.get("OTIO_SCHEMA") != "Stack.1":
        raise TimelineInterchangeRefusal(
            INVALID_OTIO_TIMELINE_STRUCTURE,
            "tracks must be a Stack.1 mapping",
        )
    track_list = tracks_stack.get("children")
    if not isinstance(track_list, (list, tuple)) or not track_list:
        raise TimelineInterchangeRefusal(
            INVALID_OTIO_TIMELINE_STRUCTURE,
            "tracks.children must be a non-empty sequence",
        )

    recovered_placements: list[ProposalClipPlacement] = []

    for track_obj in track_list:
        if not isinstance(track_obj, Mapping) or track_obj.get("OTIO_SCHEMA") != "Track.1":
            raise TimelineInterchangeRefusal(
                INVALID_OTIO_TIMELINE_STRUCTURE,
                "every child of Stack.1 must be a Track.1 mapping",
            )
        track_name = track_obj.get("name")
        if not isinstance(track_name, str) or not track_name.strip():
            raise TimelineInterchangeRefusal(
                INVALID_OTIO_TIMELINE_STRUCTURE,
                "Track.1 must have a non-empty name",
            )
        items = track_obj.get("children")
        if not isinstance(items, (list, tuple)):
            raise TimelineInterchangeRefusal(
                INVALID_OTIO_TIMELINE_STRUCTURE,
                f"Track.1 {track_name!r} children must be a sequence",
            )

        cursor_ticks = 0
        for item in items:
            if not isinstance(item, Mapping):
                raise TimelineInterchangeRefusal(
                    INVALID_OTIO_TIMELINE_STRUCTURE,
                    "track item must be a Mapping",
                )
            schema = item.get("OTIO_SCHEMA")
            if schema == "Gap.1":
                gap_meta = (
                    item.get("metadata", {}).get("vip_fvs_gap")
                    if isinstance(item.get("metadata"), Mapping)
                    else None
                )
                if not isinstance(gap_meta, Mapping):
                    raise TimelineInterchangeRefusal(
                        OTIO_PROVENANCE_METADATA_MISSING,
                        "Gap.1 item is missing metadata['vip_fvs_gap']",
                    )
                try:
                    gap_start = _require_exact_int(
                        gap_meta.get("timeline_start_ticks"), "gap.timeline_start_ticks", minimum=0
                    )
                    gap_end = _require_exact_int(
                        gap_meta.get("timeline_end_ticks"), "gap.timeline_end_ticks", minimum=1
                    )
                    gap_tb_num = _require_exact_int(
                        gap_meta.get("timeline_timebase_num"),
                        "gap.timeline_timebase_num",
                        minimum=1,
                    )
                    gap_tb_den = _require_exact_int(
                        gap_meta.get("timeline_timebase_den"),
                        "gap.timeline_timebase_den",
                        minimum=1,
                    )
                except (TypeError, TimelineInterchangeRefusal) as exc:
                    raise TimelineInterchangeRefusal(
                        OTIO_PROVENANCE_METADATA_TAMPERED,
                        "invalid gap metadata integer fields",
                    ) from exc
                if (
                    gap_meta.get("track") != track_name
                    or gap_start != cursor_ticks
                    or gap_end <= gap_start
                    or (gap_tb_num, gap_tb_den) != (tl_num, tl_den)
                ):
                    raise TimelineInterchangeRefusal(
                        OTIO_PROVENANCE_METADATA_TAMPERED,
                        f"Gap.1 metadata on track {track_name!r} mismatches track cursor {cursor_ticks}",
                    )
                _verify_time_range_matches_authoritative(
                    item.get("source_range"),
                    expected_start_ticks=0,
                    expected_duration_ticks=gap_end - gap_start,
                    timebase_num=tl_num,
                    timebase_den=tl_den,
                    check_exact=(declared_exact or require_exact_float64),
                    context=f"Gap.1({track_name}:{gap_start}..{gap_end}).source_range",
                )
                cursor_ticks = gap_end

            elif schema == "Clip.1":
                try:
                    verified_meta = verify_otio_clip_vip_fvs_metadata(item.get("metadata"))
                except ReelsContractError as exc:
                    msg = str(exc)
                    if OTIO_PROVENANCE_METADATA_MISSING in msg:
                        raise TimelineInterchangeRefusal(
                            OTIO_PROVENANCE_METADATA_MISSING, msg
                        ) from exc
                    raise TimelineInterchangeRefusal(
                        OTIO_PROVENANCE_METADATA_TAMPERED, msg
                    ) from exc

                clip_exact = verified_meta["otio_float64_exact"]
                if not isinstance(clip_exact, bool):
                    raise TimelineInterchangeRefusal(
                        OTIO_PROVENANCE_METADATA_TAMPERED,
                        "vip_fvs.otio_float64_exact must be bool",
                    )
                if require_exact_float64 and not clip_exact:
                    raise TimelineInterchangeRefusal(
                        OTIO_FLOAT64_CAPACITY_EXCEEDED,
                        f"clip {verified_meta.get('placement_id')!r} has otio_float64_exact=False",
                    )

                if verified_meta["track"] != track_name:
                    raise TimelineInterchangeRefusal(
                        OTIO_PROVENANCE_METADATA_TAMPERED,
                        f"clip track {verified_meta['track']!r} != parent track {track_name!r}",
                    )
                if (
                    verified_meta["timeline_timebase_num"],
                    verified_meta["timeline_timebase_den"],
                ) != (tl_num, tl_den):
                    raise TimelineInterchangeRefusal(
                        OTIO_PROVENANCE_METADATA_TAMPERED,
                        "clip timeline_timebase mismatches interchange timeline_timebase",
                    )
                if verified_meta["timeline_start_ticks"] != cursor_ticks:
                    raise TimelineInterchangeRefusal(
                        OTIO_PROVENANCE_METADATA_TAMPERED,
                        f"clip {verified_meta['placement_id']!r} timeline_start_ticks "
                        f"({verified_meta['timeline_start_ticks']}) != cumulative track cursor ({cursor_ticks})",
                    )

                check_clip_exact = clip_exact or require_exact_float64
                src_start_pts = verified_meta["active_source_start_pts"]
                src_end_pts = verified_meta["active_source_end_pts"]
                src_dur_pts = src_end_pts - src_start_pts
                _verify_time_range_matches_authoritative(
                    item.get("source_range"),
                    expected_start_ticks=src_start_pts,
                    expected_duration_ticks=src_dur_pts,
                    timebase_num=verified_meta["source_timebase_num"],
                    timebase_den=verified_meta["source_timebase_den"],
                    check_exact=check_clip_exact,
                    context=f"Clip.1({verified_meta['placement_id']}).source_range",
                )

                h_start_pts = verified_meta["source_handle_start_pts"]
                h_end_pts = verified_meta["source_handle_end_pts"]
                h_dur_pts = h_end_pts - h_start_pts
                if item.get("available_range") is not None:
                    _verify_time_range_matches_authoritative(
                        item.get("available_range"),
                        expected_start_ticks=h_start_pts,
                        expected_duration_ticks=h_dur_pts,
                        timebase_num=verified_meta["source_timebase_num"],
                        timebase_den=verified_meta["source_timebase_den"],
                        check_exact=check_clip_exact,
                        context=f"Clip.1({verified_meta['placement_id']}).available_range",
                    )

                media_ref = item.get("media_reference")
                if not isinstance(media_ref, Mapping) or media_ref.get(
                    "target_url"
                ) != verified_meta["source_path"]:
                    raise TimelineInterchangeRefusal(
                        OTIO_PROVENANCE_METADATA_TAMPERED,
                        f"Clip.1({verified_meta['placement_id']}) media_reference.target_url mismatch",
                    )
                if media_ref.get("available_range") is not None:
                    _verify_time_range_matches_authoritative(
                        media_ref.get("available_range"),
                        expected_start_ticks=h_start_pts,
                        expected_duration_ticks=h_dur_pts,
                        timebase_num=verified_meta["source_timebase_num"],
                        timebase_den=verified_meta["source_timebase_den"],
                        check_exact=check_clip_exact,
                        context=f"Clip.1({verified_meta['placement_id']}).media_reference.available_range",
                    )

                try:
                    placement = ProposalClipPlacement(
                        placement_id=verified_meta["placement_id"],
                        clip_id=verified_meta["clip_id"],
                        occurrence_id=verified_meta["occurrence_id"],
                        revision_id=verified_meta["revision_id"],
                        source_path=verified_meta["source_path"],
                        source_sha256=verified_meta["source_sha256"],
                        selected_stream_index=verified_meta["selected_stream_index"],
                        core_refinement_id=verified_meta["core_refinement_id"],
                        core_evidence_digest=verified_meta["core_evidence_digest"],
                        handle_refinement_id=verified_meta["handle_refinement_id"],
                        handle_evidence_digest=verified_meta["handle_evidence_digest"],
                        source_timebase_num=verified_meta["source_timebase_num"],
                        source_timebase_den=verified_meta["source_timebase_den"],
                        source_core_start_pts=verified_meta["source_core_start_pts"],
                        source_core_end_pts=verified_meta["source_core_end_pts"],
                        source_handle_start_pts=verified_meta["source_handle_start_pts"],
                        source_handle_end_pts=verified_meta["source_handle_end_pts"],
                        active_source_start_pts=verified_meta["active_source_start_pts"],
                        active_source_end_pts=verified_meta["active_source_end_pts"],
                        track=verified_meta["track"],
                        order_index=verified_meta["order_index"],
                        timeline_start_ticks=verified_meta["timeline_start_ticks"],
                        timeline_end_ticks=verified_meta["timeline_end_ticks"],
                        timeline_timebase_num=verified_meta["timeline_timebase_num"],
                        timeline_timebase_den=verified_meta["timeline_timebase_den"],
                    )
                except (TypeError, ValueError, ReelsContractError) as exc:
                    raise TimelineInterchangeRefusal(
                        OTIO_PROVENANCE_METADATA_TAMPERED,
                        f"failed to reconstruct ProposalClipPlacement: {exc}",
                    ) from exc

                recovered_placements.append(placement)
                cursor_ticks = placement.timeline_end_ticks
            else:
                raise TimelineInterchangeRefusal(
                    INVALID_OTIO_TIMELINE_STRUCTURE,
                    f"unsupported track child OTIO_SCHEMA: {schema!r}",
                )

    if not recovered_placements:
        raise TimelineInterchangeRefusal(
            INVALID_OTIO_TIMELINE_STRUCTURE,
            "OTIO timeline contains no Clip.1 placements",
        )

    # Sort placements by order_index if single-track or preserve order
    recovered_placements.sort(key=lambda p: (p.order_index, p.track, p.timeline_start_ticks))

    declared_digest = ichg_meta.get("interchange_digest")
    if not isinstance(declared_digest, str) or not declared_digest:
        raise TimelineInterchangeRefusal(
            OTIO_PROVENANCE_METADATA_TAMPERED,
            "missing or invalid vip_fvs_interchange.interchange_digest",
        )

    try:
        reconstructed = EditableTimelineInterchange(
            interchange_id=ichg_meta["interchange_id"],
            timeline_domain_id=ichg_meta["timeline_domain_id"],
            timeline_timebase_num=tl_num,
            timeline_timebase_den=tl_den,
            placements=tuple(recovered_placements),
            variant_id=ichg_meta.get("variant_id"),
            variant_digest=ichg_meta.get("variant_digest"),
            proposal_set_digest=ichg_meta.get("proposal_set_digest"),
            synthetic_plan_digest=ichg_meta.get("synthetic_plan_digest"),
            otio_schema_mode=ichg_meta["otio_schema_mode"],
            otio_float64_exact=declared_exact,
            otio_library_verification=ichg_meta["otio_library_verification"],
            external_nle_import=ichg_meta["external_nle_import"],
            evidence_class=ichg_meta.get("evidence_class", "EDITORIAL_INFERENCE"),
            binding_eligible=ichg_meta.get("binding_eligible", False),
            export_eligible=ichg_meta.get("export_eligible", False),
            schema_version=ichg_meta["schema_version"],
            interchange_digest=declared_digest,
        )
    except (KeyError, TypeError, ValueError, ReelsContractError) as exc:
        if OTIO_FLOAT64_CAPACITY_EXCEEDED in str(exc):
            raise TimelineInterchangeRefusal(OTIO_FLOAT64_CAPACITY_EXCEEDED, str(exc)) from exc
        raise TimelineInterchangeRefusal(
            OTIO_PROVENANCE_METADATA_TAMPERED,
            f"EditableTimelineInterchange reconstruction or digest verification failed: {exc}",
        ) from exc

    return reconstructed


# ---------------------------------------------------------------------------
# Link-Safe File Persistence Helpers (O_NOFOLLOW, no-symlink, no-hardlink)
# ---------------------------------------------------------------------------


def _is_darwin_system_root_alias(top_name: str) -> bool:
    if sys.platform != "darwin" or top_name not in _DARWIN_SYSTEM_SYMLINK_ROOTS:
        return False
    alias_path = Path(os.sep, top_name)
    try:
        info = alias_path.lstat()
    except OSError:
        return False
    if not stat.S_ISLNK(info.st_mode):
        return False
    try:
        target = os.readlink(alias_path)
    except OSError:
        return False
    return target in (f"private/{top_name}", f"/private/{top_name}")


def _strip_darwin_system_alias(path: Path) -> Path:
    parts = path.parts
    if (
        sys.platform == "darwin"
        and len(parts) >= 2
        and parts[0] == os.sep
        and _is_darwin_system_root_alias(parts[1])
    ):
        return Path(os.sep, "private", *parts[1:])
    return path


def _check_ancestors_no_symlink(dir_path: Path) -> None:
    parts = dir_path.parts
    if len(parts) <= 1:
        return
    start_idx = 1
    cur = Path(os.sep)
    if (
        sys.platform == "darwin"
        and len(parts) >= 3
        and parts[1] == "private"
        and parts[2] in _DARWIN_SYSTEM_SYMLINK_ROOTS
    ):
        cur = Path(os.sep, "private", parts[2])
        start_idx = 3
    for comp in parts[start_idx:]:
        cur = cur / comp
        try:
            info = os.lstat(cur)
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise TimelineInterchangeRefusal(
                INTERCHANGE_NOT_REGULAR, f"cannot stat directory component {cur}: {exc.strerror}"
            ) from exc
        if stat.S_ISLNK(info.st_mode):
            raise TimelineInterchangeRefusal(
                INTERCHANGE_SYMLINK_REFUSED, f"ancestor directory is a symlink: {cur}"
            )


def _resolve_contained_path(
    path: str | Path,
    *,
    allowed_root: str | Path | None,
) -> Path:
    if not isinstance(path, (str, Path)):
        raise TypeError("path must be str or Path")
    path_text = os.fspath(path)
    if not isinstance(path_text, str) or not path_text.strip() or "\x00" in path_text:
        raise TimelineInterchangeRefusal(
            INTERCHANGE_PATH_CONTAINMENT_VIOLATION,
            "path must be a non-empty string without NUL",
        )
    raw = Path(path_text)
    if any(part == ".." for part in raw.parts):
        raise TimelineInterchangeRefusal(
            INTERCHANGE_PATH_CONTAINMENT_VIOLATION,
            f"path traversal '..' is not allowed: {path_text!r}",
        )

    if allowed_root is not None:
        root_text = os.fspath(allowed_root)
        if not isinstance(root_text, str) or not root_text.strip() or "\x00" in root_text:
            raise TimelineInterchangeRefusal(
                INTERCHANGE_PATH_CONTAINMENT_VIOLATION, "allowed_root must be a valid path"
            )
        root_path = Path(root_text)
        if not root_path.is_absolute() or any(part == ".." for part in root_path.parts):
            raise TimelineInterchangeRefusal(
                INTERCHANGE_PATH_CONTAINMENT_VIOLATION,
                f"allowed_root must be an absolute path without '..': {root_text!r}",
            )
        canonical_root = _strip_darwin_system_alias(root_path)
        _check_ancestors_no_symlink(canonical_root)
        if raw.is_absolute():
            canonical_target = _strip_darwin_system_alias(raw)
            if not canonical_target.is_relative_to(canonical_root):
                raise TimelineInterchangeRefusal(
                    INTERCHANGE_PATH_CONTAINMENT_VIOLATION,
                    f"path {path_text!r} escapes allowed_root {root_text!r}",
                )
            rel = canonical_target.relative_to(canonical_root)
        else:
            rel = raw
        if not rel.parts:
            raise TimelineInterchangeRefusal(
                INTERCHANGE_PATH_CONTAINMENT_VIOLATION,
                f"path {path_text!r} cannot name allowed_root directory itself",
            )
        target = canonical_root / rel
    else:
        if not raw.is_absolute():
            raise TimelineInterchangeRefusal(
                INTERCHANGE_PATH_CONTAINMENT_VIOLATION,
                f"path must be absolute when allowed_root is omitted: {path_text!r}",
            )
        target = _strip_darwin_system_alias(raw)

    _check_ancestors_no_symlink(target.parent)
    return target


def _write_bytes_safely(
    payload: bytes,
    path: str | Path,
    *,
    allowed_root: str | Path | None,
) -> Path:
    target = _resolve_contained_path(path, allowed_root=allowed_root)
    target.parent.mkdir(parents=True, exist_ok=True)
    _check_ancestors_no_symlink(target.parent)

    try:
        leaf_info = os.lstat(target)
    except FileNotFoundError:
        leaf_info = None
    if leaf_info is not None:
        if stat.S_ISLNK(leaf_info.st_mode):
            raise TimelineInterchangeRefusal(
                INTERCHANGE_SYMLINK_REFUSED, f"refusing to overwrite symlink: {target}"
            )
        if not stat.S_ISREG(leaf_info.st_mode):
            raise TimelineInterchangeRefusal(
                INTERCHANGE_NOT_REGULAR, f"destination is not a regular file: {target}"
            )
        if leaf_info.st_nlink != 1:
            raise TimelineInterchangeRefusal(
                INTERCHANGE_HARDLINK_REFUSED, f"destination has multiple hardlinks: {target}"
            )

    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _O_NOFOLLOW | _O_CLOEXEC
    try:
        fd = os.open(str(target), flags, 0o644)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)):
            raise TimelineInterchangeRefusal(
                INTERCHANGE_SYMLINK_REFUSED, f"symlink refused on open: {target}"
            ) from exc
        raise TimelineInterchangeRefusal(
            INTERCHANGE_NOT_REGULAR, f"cannot open {target} for writing: {exc.strerror}"
        ) from exc

    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise TimelineInterchangeRefusal(
                INTERCHANGE_NOT_REGULAR, f"not a regular file: {target}"
            )
        if info.st_nlink != 1:
            raise TimelineInterchangeRefusal(
                INTERCHANGE_HARDLINK_REFUSED, f"hardlinked destination refused: {target}"
            )
        view = memoryview(payload)
        written = 0
        while written < len(payload):
            n = os.write(fd, view[written:])
            if n <= 0:
                raise TimelineInterchangeRefusal(
                    INTERCHANGE_NOT_REGULAR, f"short write to {target}"
                )
            written += n
    finally:
        os.close(fd)

    return target


def _read_bytes_safely(
    path: str | Path,
    *,
    allowed_root: str | Path | None,
) -> bytes:
    target = _resolve_contained_path(path, allowed_root=allowed_root)
    try:
        lstat_info = os.lstat(target)
    except OSError as exc:
        raise TimelineInterchangeRefusal(
            INTERCHANGE_NOT_REGULAR, f"cannot stat {target}: {exc.strerror}"
        ) from exc
    if stat.S_ISLNK(lstat_info.st_mode):
        raise TimelineInterchangeRefusal(
            INTERCHANGE_SYMLINK_REFUSED, f"symlink refused: {target}"
        )
    if not stat.S_ISREG(lstat_info.st_mode):
        raise TimelineInterchangeRefusal(
            INTERCHANGE_NOT_REGULAR, f"not a regular file: {target}"
        )
    if lstat_info.st_nlink != 1:
        raise TimelineInterchangeRefusal(
            INTERCHANGE_HARDLINK_REFUSED,
            f"hardlink refused (st_nlink={lstat_info.st_nlink}): {target}",
        )

    flags = os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC
    try:
        fd = os.open(str(target), flags)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)):
            raise TimelineInterchangeRefusal(
                INTERCHANGE_SYMLINK_REFUSED, f"symlink refused on open: {target}"
            ) from exc
        raise TimelineInterchangeRefusal(
            INTERCHANGE_NOT_REGULAR, f"cannot open {target}: {exc.strerror}"
        ) from exc

    try:
        fstat_info = os.fstat(fd)
        if (fstat_info.st_dev, fstat_info.st_ino) != (lstat_info.st_dev, lstat_info.st_ino):
            raise TimelineInterchangeRefusal(
                INTERCHANGE_NOT_REGULAR, f"file identity changed: {target}"
            )
        if not stat.S_ISREG(fstat_info.st_mode):
            raise TimelineInterchangeRefusal(
                INTERCHANGE_NOT_REGULAR, f"not a regular file: {target}"
            )
        if fstat_info.st_nlink != 1:
            raise TimelineInterchangeRefusal(
                INTERCHANGE_HARDLINK_REFUSED, f"hardlink refused: {target}"
            )
        chunks: list[bytes] = []
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
    finally:
        os.close(fd)

    return b"".join(chunks)


def save_editable_timeline_interchange(
    interchange: EditableTimelineInterchange,
    path: str | Path,
    *,
    allowed_root: str | Path | None = None,
) -> Path:
    """Persist ``EditableTimelineInterchange`` to canonical UTF-8 JSON with ``O_NOFOLLOW`` checks."""
    if not isinstance(interchange, EditableTimelineInterchange):
        raise TypeError("interchange must be EditableTimelineInterchange")
    payload = canonical_json_bytes_for(interchange.to_record()) + b"\n"
    return _write_bytes_safely(payload, path, allowed_root=allowed_root)


def load_editable_timeline_interchange(
    path: str | Path,
    *,
    allowed_root: str | Path | None = None,
    expected_digest: str | None = None,
) -> EditableTimelineInterchange:
    """Load and digest-verify an ``EditableTimelineInterchange`` from disk."""
    raw_bytes = _read_bytes_safely(path, allowed_root=allowed_root)
    try:
        parsed = load_canonical_json_bytes(raw_bytes)
    except (TypeError, ValueError) as exc:
        raise TimelineInterchangeRefusal(INVALID_INTERCHANGE_JSON, str(exc)) from exc

    try:
        interchange = EditableTimelineInterchange.from_record(parsed)
    except (TypeError, ValueError, ReelsContractError) as exc:
        raise TimelineInterchangeRefusal(INVALID_INTERCHANGE_JSON, str(exc)) from exc

    if expected_digest is not None and interchange.interchange_digest != expected_digest:
        raise TimelineInterchangeRefusal(
            INTERCHANGE_DIGEST_MISMATCH,
            f"expected interchange_digest {expected_digest!r}, got {interchange.interchange_digest!r}",
        )
    return interchange


def save_otio_timeline_json(
    interchange_or_dict: EditableTimelineInterchange | Mapping[str, Any],
    path: str | Path,
    *,
    allowed_root: str | Path | None = None,
    strict_float64: bool = True,
) -> Path:
    """Persist an ``EditableTimelineInterchange`` (or OTIO timeline dict) as canonical UTF-8 OTIO JSON."""
    if isinstance(interchange_or_dict, EditableTimelineInterchange):
        otio_dict = export_otio_timeline_dict(
            interchange_or_dict,
            strict_float64=strict_float64,
        )
    elif isinstance(interchange_or_dict, Mapping):
        # Validate fail-closed before writing
        import_otio_timeline_dict(interchange_or_dict, require_exact_float64=strict_float64)
        otio_dict = dict(interchange_or_dict)
    else:
        raise TypeError("interchange_or_dict must be EditableTimelineInterchange or Mapping")

    payload = (
        json.dumps(otio_dict, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
            "utf-8"
        )
        + b"\n"
    )
    return _write_bytes_safely(payload, path, allowed_root=allowed_root)


def load_otio_timeline_json(
    path: str | Path,
    *,
    allowed_root: str | Path | None = None,
    expected_digest: str | None = None,
    require_exact_float64: bool = True,
) -> EditableTimelineInterchange:
    """Load an OTIO JSON file from disk and fail-closed reconstruct ``EditableTimelineInterchange``."""
    raw_bytes = _read_bytes_safely(path, allowed_root=allowed_root)
    try:
        parsed = load_canonical_json_bytes(raw_bytes)
    except (TypeError, ValueError) as exc:
        raise TimelineInterchangeRefusal(INVALID_INTERCHANGE_JSON, str(exc)) from exc

    if not isinstance(parsed, Mapping):
        raise TimelineInterchangeRefusal(
            INVALID_INTERCHANGE_JSON, "OTIO JSON root must be a JSON object"
        )
    interchange = import_otio_timeline_dict(
        parsed,
        require_exact_float64=require_exact_float64,
    )
    if expected_digest is not None and interchange.interchange_digest != expected_digest:
        raise TimelineInterchangeRefusal(
            INTERCHANGE_DIGEST_MISMATCH,
            f"expected interchange_digest {expected_digest!r}, got {interchange.interchange_digest!r}",
        )
    return interchange


__all__ = [
    "INTERCHANGE_DIGEST_MISMATCH",
    "INTERCHANGE_HARDLINK_REFUSED",
    "INTERCHANGE_NOT_REGULAR",
    "INTERCHANGE_PATH_CONTAINMENT_VIOLATION",
    "INTERCHANGE_SYMLINK_REFUSED",
    "INVALID_INTERCHANGE_JSON",
    "INVALID_OTIO_TIMELINE_STRUCTURE",
    "TimelineInterchangeRefusal",
    "build_editable_timeline_interchange",
    "export_otio_timeline_dict",
    "import_otio_timeline_dict",
    "interchange_to_variant",
    "is_opentimelineio_available",
    "load_editable_timeline_interchange",
    "load_otio_timeline_json",
    "save_editable_timeline_interchange",
    "save_otio_timeline_json",
]
