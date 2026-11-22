"""Multi-variant nonbinding Reels rough-cut proposal engine for W4 / M3.

Assembles materially distinct, source-attributed, nonbinding Reels rough-cut
proposal variants (``ReelsProposalSet`` / ``ReelsProposalVariant``) from a pool
of byte-bound ``MeasuredClipWithHandles`` across multiple distinct source
occurrences, while keeping source-native integer PTS independent of destination
timeline montage ticks (Binding Clarification A & Erratum A).
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import errno
from fractions import Fraction
import hashlib
import itertools
import math
import os
from pathlib import Path
import stat
import sys
from typing import Any, Literal

from gate3.authority import RECORD_KIND_REFINEMENT, assert_evidence_digest, is_refusal
from gate3.editorial import EditorialDecision
from gate3.plan import EditPlanRevision
from gate3.rational import Rational
from gate3.refinement import is_binding_eligible
from vip_fvs.editorial_plan import editorial_decision
from vip_fvs.reels_contracts import (
    CANDIDATE_STREAM_IDENTITY_UNESTABLISHED,
    INSUFFICIENT_DIVERSITY,
    OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
    STREAM_IDENTITY_MISMATCH,
    TIMEBASE_MISMATCH,
    MeasuredClipWithHandles,
    ProposalClipPlacement,
    ReelsContractError,
    ReelsProposalSet,
    ReelsProposalVariant,
    build_synthetic_edit_plan_from_variant,
    canonical_json_bytes_for,
    canonical_json_digest,
    load_canonical_json_bytes,
    shared_timeline_rate,
    source_duration_to_timeline_ticks,
    source_time_rational,
    thaw_value,
)


PROPOSAL_Strategies: tuple[str, ...] = (
    "HOOK_FIRST_PEAK_OPEN",
    "CHRONOLOGICAL_ARC",
    "SOURCE_ALTERNATING_MONTAGE",
    "FAST_PACE_DENSE_CUT",
    "EXTENDED_CONTEXT_BREATH",
    "CONTRAST_DURATION_RHYTHM",
    "REVERSE_CLIMAX_BUILD",
    "BALANCED_OCCURRENCE_ROTATION",
    "HANDLE_RICH_OPENING",
    "COMPACT_HIGHLIGHT_SPRINT",
)
PROPOSAL_STRATEGIES = PROPOSAL_Strategies

PROPOSAL_SYMLINK_REFUSED = "PROPOSAL_SYMLINK_REFUSED"
PROPOSAL_HARDLINK_REFUSED = "PROPOSAL_HARDLINK_REFUSED"
PROPOSAL_NOT_REGULAR = "PROPOSAL_NOT_REGULAR"
PROPOSAL_PATH_CONTAINMENT_VIOLATION = "PROPOSAL_PATH_CONTAINMENT_VIOLATION"
UNMEASURED_CANDIDATE_REFUSED = "UNMEASURED_CANDIDATE_REFUSED"
DUPLICATE_CLIP_ID_CONFLICT = "DUPLICATE_CLIP_ID_CONFLICT"

_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_DARWIN_SYSTEM_SYMLINK_ROOTS = ("var", "tmp", "etc")


class ReelsProposalRefusal(ReelsContractError):
    """Fail-closed refusal during Reels proposal assembly or persistence."""

    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        self.reason = code
        message = code if not detail else f"{code}: {detail}"
        super().__init__(message)


def _require_exact_int(value: Any, name: str, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an exact int (never bool/float)")
    if minimum is not None and value < minimum:
        raise ReelsProposalRefusal(
            "INVALID_PROPOSAL_PARAMETER",
            f"{name} must be >= {minimum}, got {value}",
        )
    return value


def _target_duration_fraction(target: int | Rational) -> Fraction:
    if isinstance(target, bool):
        raise TypeError("target_duration_seconds must not be bool")
    if isinstance(target, int):
        if target <= 0:
            raise ReelsProposalRefusal(
                "INVALID_TARGET_DURATION", "target_duration_seconds must be positive"
            )
        return Fraction(target, 1)
    if isinstance(target, Rational):
        if target.numerator <= 0:
            raise ReelsProposalRefusal(
                "INVALID_TARGET_DURATION", "target_duration_seconds must be positive"
            )
        return Fraction(target.numerator, target.denominator)
    raise TypeError("target_duration_seconds must be int or gate3.rational.Rational")


@dataclass(frozen=True)
class _ValidatedClipEntry:
    clip: MeasuredClipWithHandles
    occurrence_id: str
    stream_index: int
    score: float
    core_duration: Fraction
    handle_duration: Fraction
    core_start_seconds: Fraction


def _resolve_clip_score(
    clip: MeasuredClipWithHandles,
    *,
    clip_scores: Mapping[str, float | int] | None,
    retrieval_candidates: Sequence[Any] | None,
) -> float:
    if clip_scores is not None:
        if not isinstance(clip_scores, Mapping):
            raise TypeError("clip_scores must be a Mapping or None")
        if clip.clip_id in clip_scores:
            raw = clip_scores[clip.clip_id]
            if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not math.isfinite(float(raw)):
                raise ReelsProposalRefusal("INVALID_CLIP_SCORE", f"invalid score for {clip.clip_id!r}")
            return float(raw)

    if retrieval_candidates:
        occ_b = clip.occurrence_binding
        best: float | None = None
        for cand in retrieval_candidates:
            c_occ = getattr(cand, "occurrence_id", None)
            c_rev = getattr(cand, "revision_id", None)
            c_sha = getattr(cand, "source_sha256", None)
            c_row = getattr(cand, "row_id", None)
            c_score = getattr(cand, "score", None)
            if (
                isinstance(c_score, (int, float))
                and not isinstance(c_score, bool)
                and math.isfinite(float(c_score))
                and c_rev == occ_b.revision_id
                and c_sha == occ_b.source_sha256
                and (c_occ is None or c_occ == occ_b.occurrence_id)
                and (c_row is None or c_row == occ_b.row_id)
            ):
                val = float(c_score)
                if best is None or val > best:
                    best = val
        if best is not None:
            return best
    return 0.0


def _validate_and_canonicalize_pool(
    measured_clips: Sequence[MeasuredClipWithHandles],
    *,
    clip_scores: Mapping[str, float | int] | None,
    retrieval_candidates: Sequence[Any] | None,
) -> tuple[_ValidatedClipEntry, ...]:
    if isinstance(measured_clips, (str, bytes)) or not isinstance(measured_clips, Sequence):
        raise TypeError("measured_clips must be a sequence of MeasuredClipWithHandles")

    seen_by_id: dict[str, str] = {}
    unique_clips: dict[str, MeasuredClipWithHandles] = {}

    for item in measured_clips:
        if not isinstance(item, MeasuredClipWithHandles):
            raise ReelsProposalRefusal(
                UNMEASURED_CANDIDATE_REFUSED,
                f"Reels proposal engine requires MeasuredClipWithHandles, got {type(item).__name__}",
            )
        if item.evidence_class != "MEASURED" or item.binding_eligible is not True:
            raise ReelsProposalRefusal(
                UNMEASURED_CANDIDATE_REFUSED,
                f"clip {item.clip_id!r} is not MEASURED and binding_eligible",
            )
        occ_id, stream_idx = item.occurrence_binding.require_verified_attribution()
        core_dict = thaw_value(item.core_refinement)
        handle_dict = thaw_value(item.handle_refinement)
        for label, ref_dict in (("core_refinement", core_dict), ("handle_refinement", handle_dict)):
            digest_res = assert_evidence_digest(RECORD_KIND_REFINEMENT, ref_dict)
            if is_refusal(digest_res) or not isinstance(digest_res, str):
                raise ReelsProposalRefusal(
                    STREAM_IDENTITY_MISMATCH, f"{label} failed Gate-3 authority digest check"
                )
            if is_binding_eligible(ref_dict) is not True:
                raise ReelsProposalRefusal(
                    STREAM_IDENTITY_MISMATCH, f"{label} failed Gate-3 is_binding_eligible check"
                )

        prev_digest = seen_by_id.get(item.clip_id)
        if prev_digest is not None:
            if prev_digest != item.clip_digest:
                raise ReelsProposalRefusal(
                    DUPLICATE_CLIP_ID_CONFLICT,
                    f"duplicate clip_id {item.clip_id!r} with conflicting clip_digest",
                )
            continue
        seen_by_id[item.clip_id] = item.clip_digest
        unique_clips[item.clip_id] = item

    entries: list[_ValidatedClipEntry] = []
    for clip in unique_clips.values():
        occ_id, stream_idx = clip.occurrence_binding.require_verified_attribution()
        score = _resolve_clip_score(
            clip,
            clip_scores=clip_scores,
            retrieval_candidates=retrieval_candidates,
        )
        core_dur = source_time_rational(
            clip.core_end_pts - clip.core_start_pts,
            clip.source_timebase_num,
            clip.source_timebase_den,
        )
        handle_dur = source_time_rational(
            clip.handle_end_pts - clip.handle_start_pts,
            clip.source_timebase_num,
            clip.source_timebase_den,
        )
        core_start_s = source_time_rational(
            clip.core_start_pts,
            clip.source_timebase_num,
            clip.source_timebase_den,
        )
        entries.append(
            _ValidatedClipEntry(
                clip=clip,
                occurrence_id=occ_id,
                stream_index=stream_idx,
                score=score,
                core_duration=core_dur,
                handle_duration=handle_dur,
                core_start_seconds=core_start_s,
            )
        )

    # Canonical deterministic ordering independent of caller input permutation
    entries.sort(
        key=lambda e: (
            -e.score,
            e.occurrence_id,
            e.clip.occurrence_binding.revision_id,
            e.core_start_seconds,
            e.clip.clip_id,
            e.clip.clip_digest,
        )
    )
    return tuple(entries)


def _active_span_for_mode(
    entry: _ValidatedClipEntry,
    mode: Literal["CORE", "HEAD_EXTENDED", "TAIL_EXTENDED", "FULL_HANDLE"],
    *,
    allow_handle_extension: bool,
) -> tuple[int, int]:
    c = entry.clip
    if not allow_handle_extension or mode == "CORE":
        return (c.core_start_pts, c.core_end_pts)
    if mode == "HEAD_EXTENDED":
        return (c.handle_start_pts, c.core_end_pts)
    if mode == "TAIL_EXTENDED":
        return (c.core_start_pts, c.handle_end_pts)
    return (c.handle_start_pts, c.handle_end_pts)


def _active_duration(clip: MeasuredClipWithHandles, span: tuple[int, int]) -> Fraction:
    return source_time_rational(
        span[1] - span[0],
        clip.source_timebase_num,
        clip.source_timebase_den,
    )


def _seeded_order(
    entries: Sequence[_ValidatedClipEntry],
    *,
    seed: int,
    salt: str,
) -> list[_ValidatedClipEntry]:
    def _key(item: _ValidatedClipEntry) -> str:
        raw = f"{seed}:{salt}:{item.clip.clip_id}:{item.clip.clip_digest}".encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    return sorted(entries, key=_key)


def _interleave_by_occurrence(
    ordered: Sequence[_ValidatedClipEntry],
) -> list[_ValidatedClipEntry]:
    buckets: dict[str, list[_ValidatedClipEntry]] = {}
    occ_order: list[str] = []
    for item in ordered:
        if item.occurrence_id not in buckets:
            buckets[item.occurrence_id] = []
            occ_order.append(item.occurrence_id)
        buckets[item.occurrence_id].append(item)

    result: list[_ValidatedClipEntry] = []
    idx = 0
    while True:
        added = False
        for occ in occ_order:
            b = buckets[occ]
            if idx < len(b):
                result.append(b[idx])
                added = True
        if not added:
            break
        idx += 1
    return result


def _select_soft_target_subset(
    ordered: Sequence[_ValidatedClipEntry],
    *,
    target_seconds: Fraction,
    min_distinct_occurrences: int,
    max_clips: int | None = None,
    prefer_longer: bool = False,
) -> list[_ValidatedClipEntry]:
    if not ordered:
        return []
    selected: list[_ValidatedClipEntry] = []
    seen_ids: set[str] = set()
    seen_occs: set[str] = set()
    cum = Fraction(0, 1)

    # First ensure we pick at least min_distinct_occurrences distinct occurrences in priority order
    for item in ordered:
        if item.occurrence_id not in seen_occs:
            selected.append(item)
            seen_ids.add(item.clip.clip_id)
            seen_occs.add(item.occurrence_id)
            cum += item.core_duration
            if len(seen_occs) >= min_distinct_occurrences and cum >= target_seconds:
                break
            if max_clips is not None and len(selected) >= max_clips and len(seen_occs) >= min_distinct_occurrences:
                return selected

    for item in ordered:
        if item.clip.clip_id in seen_ids:
            continue
        if max_clips is not None and len(selected) >= max_clips:
            break
        next_cum = cum + item.core_duration
        if cum < target_seconds:
            # Check if adding item gets closer to target_seconds, or if prefer_longer is set
            if prefer_longer or abs(target_seconds - next_cum) <= abs(target_seconds - cum) or len(selected) < 2:
                selected.append(item)
                seen_ids.add(item.clip.clip_id)
                seen_occs.add(item.occurrence_id)
                cum = next_cum
        else:
            break

    return selected


def _generate_candidate_specifications(
    pool: tuple[_ValidatedClipEntry, ...],
    *,
    seed: int,
    requested_variant_count: int,
    target_seconds: Fraction,
    min_distinct_occurrences: int,
    allow_handle_extension: bool,
) -> list[tuple[str, tuple[tuple[_ValidatedClipEntry, tuple[int, int]], ...]]]:
    """Generate an ordered list of materially distinct candidate specifications."""
    candidates: list[tuple[str, tuple[tuple[_ValidatedClipEntry, tuple[int, int]], ...]]] = []
    seen_material_signatures: set[tuple[tuple[str, str, int, int], ...]] = set()

    def _try_register(
        strategy_name: str,
        items: Sequence[tuple[_ValidatedClipEntry, tuple[int, int]]],
    ) -> bool:
        if not items:
            return False
        occ_count = len({entry.occurrence_id for entry, _ in items})
        if occ_count < min_distinct_occurrences:
            return False
        # Prevent duplicate clip_id within the same single variant
        if len({entry.clip.clip_id for entry, _ in items}) != len(items):
            return False
        mat_sig = tuple(
            (entry.occurrence_id, entry.clip.core_refinement["refinement_id"], span[0], span[1])
            for entry, span in items
        )
        if mat_sig in seen_material_signatures:
            return False
        seen_material_signatures.add(mat_sig)
        candidates.append((strategy_name, tuple(items)))
        return True

    by_score = list(pool)
    by_chrono = sorted(
        pool,
        key=lambda e: (e.core_start_seconds, e.occurrence_id, e.clip.clip_id),
    )
    by_short = sorted(
        pool,
        key=lambda e: (e.core_duration, -e.score, e.occurrence_id, e.clip.clip_id),
    )
    by_long = sorted(
        pool,
        key=lambda e: (-e.core_duration, -e.score, e.occurrence_id, e.clip.clip_id),
    )
    by_seeded = _seeded_order(pool, seed=seed, salt="primary")

    # 1. HOOK_FIRST_PEAK_OPEN
    s1_entries = _select_soft_target_subset(
        by_score,
        target_seconds=target_seconds,
        min_distinct_occurrences=min_distinct_occurrences,
    )
    _try_register(
        "HOOK_FIRST_PEAK_OPEN",
        [(e, _active_span_for_mode(e, "CORE", allow_handle_extension=allow_handle_extension)) for e in s1_entries],
    )

    # 2. CHRONOLOGICAL_ARC
    s2_entries = _select_soft_target_subset(
        by_chrono,
        target_seconds=target_seconds,
        min_distinct_occurrences=min_distinct_occurrences,
    )
    _try_register(
        "CHRONOLOGICAL_ARC",
        [(e, _active_span_for_mode(e, "CORE", allow_handle_extension=allow_handle_extension)) for e in s2_entries],
    )

    # 3. SOURCE_ALTERNATING_MONTAGE
    s3_order = _interleave_by_occurrence(by_seeded)
    s3_entries = _select_soft_target_subset(
        s3_order,
        target_seconds=target_seconds,
        min_distinct_occurrences=min_distinct_occurrences,
    )
    _try_register(
        "SOURCE_ALTERNATING_MONTAGE",
        [(e, _active_span_for_mode(e, "CORE", allow_handle_extension=allow_handle_extension)) for e in s3_entries],
    )

    # 4. FAST_PACE_DENSE_CUT
    s4_entries = _select_soft_target_subset(
        by_short,
        target_seconds=target_seconds,
        min_distinct_occurrences=min_distinct_occurrences,
        prefer_longer=True,
    )
    _try_register(
        "FAST_PACE_DENSE_CUT",
        [(e, _active_span_for_mode(e, "CORE", allow_handle_extension=allow_handle_extension)) for e in s4_entries],
    )

    # 5. EXTENDED_CONTEXT_BREATH
    s5_entries = _select_soft_target_subset(
        by_long,
        target_seconds=target_seconds,
        min_distinct_occurrences=min_distinct_occurrences,
    )
    _try_register(
        "EXTENDED_CONTEXT_BREATH",
        [
            (
                e,
                _active_span_for_mode(
                    e,
                    "FULL_HANDLE" if i == 0 else "TAIL_EXTENDED",
                    allow_handle_extension=allow_handle_extension,
                ),
            )
            for i, e in enumerate(s5_entries)
        ],
    )

    # 6. CONTRAST_DURATION_RHYTHM (alternate long and short)
    contrast_order: list[_ValidatedClipEntry] = []
    lo_idx, hi_idx = 0, len(by_short) - 1
    toggle = True
    while lo_idx <= hi_idx:
        if toggle:
            contrast_order.append(by_short[hi_idx])
            hi_idx -= 1
        else:
            contrast_order.append(by_short[lo_idx])
            lo_idx += 1
        toggle = not toggle
    s6_entries = _select_soft_target_subset(
        contrast_order,
        target_seconds=target_seconds,
        min_distinct_occurrences=min_distinct_occurrences,
    )
    _try_register(
        "CONTRAST_DURATION_RHYTHM",
        [(e, _active_span_for_mode(e, "CORE", allow_handle_extension=allow_handle_extension)) for e in s6_entries],
    )

    # 7. REVERSE_CLIMAX_BUILD
    s7_entries = list(reversed(s1_entries)) if len(s1_entries) >= 2 else list(reversed(by_chrono))
    _try_register(
        "REVERSE_CLIMAX_BUILD",
        [(e, _active_span_for_mode(e, "CORE", allow_handle_extension=allow_handle_extension)) for e in s7_entries],
    )

    # 8. BALANCED_OCCURRENCE_ROTATION (rotated occurrence priority)
    s8_base = _interleave_by_occurrence(list(reversed(by_chrono)))
    s8_entries = _select_soft_target_subset(
        s8_base,
        target_seconds=target_seconds,
        min_distinct_occurrences=min_distinct_occurrences,
    )
    _try_register(
        "BALANCED_OCCURRENCE_ROTATION",
        [(e, _active_span_for_mode(e, "CORE", allow_handle_extension=allow_handle_extension)) for e in s8_entries],
    )

    # 9. HANDLE_RICH_OPENING
    s9_order = _seeded_order(pool, seed=seed, salt="handle_rich")
    s9_entries = _select_soft_target_subset(
        s9_order,
        target_seconds=target_seconds,
        min_distinct_occurrences=min_distinct_occurrences,
    )
    _try_register(
        "HANDLE_RICH_OPENING",
        [
            (
                e,
                _active_span_for_mode(
                    e,
                    "HEAD_EXTENDED" if i == 0 else "CORE",
                    allow_handle_extension=allow_handle_extension,
                ),
            )
            for i, e in enumerate(s9_entries)
        ],
    )

    # 10. COMPACT_HIGHLIGHT_SPRINT (2-clip or compact multi-occurrence cut)
    s10_entries = _select_soft_target_subset(
        _seeded_order(pool, seed=seed, salt="compact_sprint"),
        target_seconds=target_seconds,
        min_distinct_occurrences=min_distinct_occurrences,
        max_clips=max(2, min_distinct_occurrences),
    )
    _try_register(
        "COMPACT_HIGHLIGHT_SPRINT",
        [(e, _active_span_for_mode(e, "CORE", allow_handle_extension=allow_handle_extension)) for e in s10_entries],
    )

    # Deterministic seeded subset & permutation expansion when more variants are needed
    if len(candidates) < requested_variant_count and len(pool) >= max(2, min_distinct_occurrences):
        seeded_pool = _seeded_order(pool, seed=seed, salt="combinatorial_search")
        max_k = min(len(seeded_pool), 5)
        min_k = max(1, min_distinct_occurrences)
        span_modes: tuple[Literal["CORE", "HEAD_EXTENDED", "TAIL_EXTENDED", "FULL_HANDLE"], ...] = (
            ("CORE", "HEAD_EXTENDED", "TAIL_EXTENDED", "FULL_HANDLE")
            if allow_handle_extension
            else ("CORE",)
        )
        for mode in span_modes:
            for k in range(min_k, max_k + 1):
                for combo in itertools.combinations(seeded_pool, k):
                    if len({e.occurrence_id for e in combo}) < min_distinct_occurrences:
                        continue
                    for perm in itertools.permutations(combo):
                        strat_idx = len(candidates)
                        strat_name = (
                            PROPOSAL_STRATEGIES[strat_idx]
                            if strat_idx < len(PROPOSAL_STRATEGIES)
                            else f"SEEDED_DIVERSE_CUT_{strat_idx + 1:02d}"
                        )
                        items = [
                            (
                                e,
                                _active_span_for_mode(
                                    e,
                                    mode if idx == 0 else "CORE",
                                    allow_handle_extension=allow_handle_extension,
                                ),
                            )
                            for idx, e in enumerate(perm)
                        ]
                        _try_register(strat_name, items)
                        if len(candidates) >= requested_variant_count:
                            return candidates
    return candidates


def _assemble_variant(
    *,
    proposal_set_id: str,
    variant_index: int,
    strategy_name: str,
    spec_items: tuple[tuple[_ValidatedClipEntry, tuple[int, int]], ...],
    target_duration_seconds: int | Rational,
    seed: int,
    track: str,
    gap_ticks: int,
) -> ReelsProposalVariant:
    r_tl = shared_timeline_rate(
        [(e.clip.source_timebase_num, e.clip.source_timebase_den) for e, _ in spec_items]
    )
    placements: list[ProposalClipPlacement] = []
    cursor_ticks = 0
    for order_idx, (entry, (act_start, act_end)) in enumerate(spec_items):
        placement_id = f"{proposal_set_id}_v{variant_index:02d}_p{order_idx:02d}"
        pl = ProposalClipPlacement.from_measured_clip(
            entry.clip,
            placement_id=placement_id,
            track=track,
            order_index=order_idx,
            timeline_start_ticks=cursor_ticks,
            timeline_timebase_num=1,
            timeline_timebase_den=r_tl,
            active_source_start_pts=act_start,
            active_source_end_pts=act_end,
        )
        placements.append(pl)
        cursor_ticks = pl.timeline_end_ticks + gap_ticks

    total_frac = sum((p.timeline_duration_rational() for p in placements), Fraction(0, 1))
    actual_dur = Rational(total_frac.numerator, total_frac.denominator)
    mean_frac = total_frac / len(placements)
    distinct_occs = len({p.occurrence_id for p in placements})
    pinned_digests = tuple(dict.fromkeys(e.clip.clip_digest for e, _ in spec_items))

    # Build a temporary signature representation for diversity_metadata
    sig_tuple = tuple(
        {
            "occurrence_id": p.occurrence_id,
            "core_refinement_id": p.core_refinement_id,
            "active_source_start_pts": p.active_source_start_pts,
            "active_source_end_pts": p.active_source_end_pts,
            "track": p.track,
            "order_index": p.order_index,
            "timeline_start_ticks": p.timeline_start_ticks,
            "timeline_end_ticks": p.timeline_end_ticks,
        }
        for p in placements
    )
    sig_digest = canonical_json_digest(sig_tuple)

    diversity_meta: dict[str, Any] = {
        "strategy_name": strategy_name,
        "clip_count": len(placements),
        "distinct_occurrence_count": distinct_occs,
        "clip_id_sequence": [p.clip_id for p in placements],
        "occurrence_sequence": [p.occurrence_id for p in placements],
        "active_spans_pts": [[p.active_source_start_pts, p.active_source_end_pts] for p in placements],
        "gap_ticks": gap_ticks,
        "mean_clip_duration_seconds": {
            "numerator": mean_frac.numerator,
            "denominator": mean_frac.denominator,
        },
        "structural_signature": list(sig_tuple),
        "structural_signature_digest": sig_digest,
    }

    return ReelsProposalVariant(
        variant_id=f"{proposal_set_id}_var_{variant_index:02d}",
        variant_index=variant_index,
        strategy_name=strategy_name,
        target_duration_seconds=target_duration_seconds,
        actual_duration=actual_dur,
        timeline_domain_id=f"tl_{proposal_set_id}_v{variant_index:02d}",
        timeline_timebase_num=1,
        timeline_timebase_den=r_tl,
        placements=tuple(placements),
        seed=seed,
        diversity_metadata=diversity_meta,
        pinned_clip_digests=pinned_digests,
        distinct_occurrence_count=distinct_occs,
    )


def build_reels_proposal_set(
    measured_clips: Sequence[MeasuredClipWithHandles],
    *,
    query: str,
    seed: int = 0,
    requested_variant_count: int = 5,
    target_duration_seconds: int | Rational = 30,
    min_distinct_occurrences: int = 2,
    proposal_set_id: str | None = None,
    track: str = "V1",
    gap_ticks: int = 0,
    allow_handle_extension: bool = True,
    clip_scores: Mapping[str, float | int] | None = None,
    retrieval_candidates: Sequence[Any] | None = None,
    fail_on_insufficient_diversity: bool = False,
) -> ReelsProposalSet:
    """Assemble a nonbinding ``ReelsProposalSet`` of materially distinct Reels rough-cut variants."""
    if not isinstance(query, str) or not query.strip():
        raise ReelsProposalRefusal("INVALID_QUERY", "query must be a non-empty string")
    _require_exact_int(seed, "seed")
    _require_exact_int(requested_variant_count, "requested_variant_count", minimum=1)
    _require_exact_int(min_distinct_occurrences, "min_distinct_occurrences", minimum=1)
    _require_exact_int(gap_ticks, "gap_ticks", minimum=0)
    if not isinstance(track, str) or not track.strip():
        raise ReelsProposalRefusal("INVALID_TRACK", "track must be a non-empty string")
    if not isinstance(allow_handle_extension, bool):
        raise TypeError("allow_handle_extension must be bool")
    if not isinstance(fail_on_insufficient_diversity, bool):
        raise TypeError("fail_on_insufficient_diversity must be bool")

    target_frac = _target_duration_fraction(target_duration_seconds)
    pool = _validate_and_canonicalize_pool(
        measured_clips,
        clip_scores=clip_scores,
        retrieval_candidates=retrieval_candidates,
    )
    pinned_input_digests = tuple(e.clip.clip_digest for e in pool)

    resolved_pset_id = (
        proposal_set_id
        if isinstance(proposal_set_id, str) and proposal_set_id.strip()
        else "pset_"
        + hashlib.sha256(
            f"{query}:{seed}:{requested_variant_count}:{target_frac.numerator}/{target_frac.denominator}:{','.join(pinned_input_digests)}".encode(
                "utf-8"
            )
        ).hexdigest()[:16]
    )

    pool_occurrences = {e.occurrence_id for e in pool}
    if len(pool_occurrences) < min_distinct_occurrences:
        if fail_on_insufficient_diversity:
            raise ReelsProposalRefusal(
                INSUFFICIENT_DIVERSITY,
                f"eligible pool has {len(pool_occurrences)} distinct occurrences (< {min_distinct_occurrences})",
            )
        return ReelsProposalSet(
            proposal_set_id=resolved_pset_id,
            query=query,
            seed=seed,
            requested_variant_count=requested_variant_count,
            status="INSUFFICIENT_DIVERSITY",
            variants=(),
            refusal_reason=INSUFFICIENT_DIVERSITY,
            pinned_input_clip_digests=pinned_input_digests,
        )

    specs = _generate_candidate_specifications(
        pool,
        seed=seed,
        requested_variant_count=requested_variant_count,
        target_seconds=target_frac,
        min_distinct_occurrences=min_distinct_occurrences,
        allow_handle_extension=allow_handle_extension,
    )

    if len(specs) < requested_variant_count:
        if fail_on_insufficient_diversity:
            raise ReelsProposalRefusal(
                INSUFFICIENT_DIVERSITY,
                f"could only assemble {len(specs)} distinct variants (< {requested_variant_count})",
            )
        partial_variants = tuple(
            _assemble_variant(
                proposal_set_id=resolved_pset_id,
                variant_index=idx,
                strategy_name=strat_name,
                spec_items=spec_items,
                target_duration_seconds=target_duration_seconds,
                seed=seed,
                track=track,
                gap_ticks=gap_ticks,
            )
            for idx, (strat_name, spec_items) in enumerate(specs)
        )
        return ReelsProposalSet(
            proposal_set_id=resolved_pset_id,
            query=query,
            seed=seed,
            requested_variant_count=requested_variant_count,
            status="INSUFFICIENT_DIVERSITY",
            variants=partial_variants,
            refusal_reason=INSUFFICIENT_DIVERSITY,
            pinned_input_clip_digests=pinned_input_digests,
        )

    selected_specs = specs[:requested_variant_count]
    variants = tuple(
        _assemble_variant(
            proposal_set_id=resolved_pset_id,
            variant_index=idx,
            strategy_name=strat_name,
            spec_items=spec_items,
            target_duration_seconds=target_duration_seconds,
            seed=seed,
            track=track,
            gap_ticks=gap_ticks,
        )
        for idx, (strat_name, spec_items) in enumerate(selected_specs)
    )

    return ReelsProposalSet(
        proposal_set_id=resolved_pset_id,
        query=query,
        seed=seed,
        requested_variant_count=requested_variant_count,
        status="PROPOSAL",
        variants=variants,
        refusal_reason=None,
        pinned_input_clip_digests=pinned_input_digests,
    )


# ---------------------------------------------------------------------------
# Gate-3 SYNTHETIC_HUMAN EditPlanRevision Bridge Helpers
# ---------------------------------------------------------------------------


def build_synthetic_human_decisions_for_variant(
    variant: ReelsProposalVariant,
    *,
    plan_revision: int = 1,
    principal_ref: str = "fixture:synthetic_editor",
    rationale: str = "Synthetic human fixture acceptance for nonbinding Reels variant",
    decision_id_prefix: str | None = None,
) -> dict[str, EditorialDecision]:
    """Create explicit ``SYNTHETIC_HUMAN`` ``EditorialDecision`` records for a variant's refinements."""
    if not isinstance(variant, ReelsProposalVariant):
        raise TypeError("variant must be ReelsProposalVariant")
    _require_exact_int(plan_revision, "plan_revision", minimum=1)
    prefix = (
        decision_id_prefix
        if isinstance(decision_id_prefix, str) and decision_id_prefix.strip()
        else f"dec_{variant.variant_id}_r{plan_revision}"
    )
    decisions: dict[str, EditorialDecision] = {}
    unique_rids = list(dict.fromkeys(p.core_refinement_id for p in variant.placements))
    for idx, rid in enumerate(unique_rids):
        decisions[rid] = editorial_decision(
            decision_id=f"{prefix}_{idx:02d}",
            principal_kind="SYNTHETIC_HUMAN",
            principal_ref=principal_ref,
            refinement_id=rid,
            plan_revision=plan_revision,
            decision_class="ACCEPT",
            rationale=rationale,
            options_considered=(variant.variant_id, variant.strategy_name),
            fixture_scope="SYNTHETIC_FIXTURE",
        )
    return decisions


def bridge_variant_to_synthetic_edit_plan(
    variant: ReelsProposalVariant,
    *,
    measured_clips: Sequence[MeasuredClipWithHandles],
    decisions: Sequence[EditorialDecision] | Mapping[str, EditorialDecision],
    plan_id: str,
    plan_revision: int = 1,
    prior_revision: EditPlanRevision | None = None,
) -> EditPlanRevision:
    """Bridge a selected ``ReelsProposalVariant`` + ``SYNTHETIC_HUMAN`` decisions into a Gate-3 ``EditPlanRevision``."""
    return build_synthetic_edit_plan_from_variant(
        variant,
        measured_clips=measured_clips,
        decisions=decisions,
        plan_id=plan_id,
        plan_revision=plan_revision,
        prior_revision=prior_revision,
    )


# ---------------------------------------------------------------------------
# Link-Safe Persistence Helpers (save_reels_proposal_set / load_reels_proposal_set)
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
            raise ReelsProposalRefusal(
                PROPOSAL_NOT_REGULAR, f"cannot stat directory component {cur}: {exc.strerror}"
            ) from exc
        if stat.S_ISLNK(info.st_mode):
            raise ReelsProposalRefusal(
                PROPOSAL_SYMLINK_REFUSED, f"ancestor directory is a symlink: {cur}"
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
        raise ReelsProposalRefusal(
            PROPOSAL_PATH_CONTAINMENT_VIOLATION, "path must be a non-empty string without NUL"
        )
    raw = Path(path_text)
    if any(part == ".." for part in raw.parts):
        raise ReelsProposalRefusal(
            PROPOSAL_PATH_CONTAINMENT_VIOLATION,
            f"path traversal '..' is not allowed: {path_text!r}",
        )

    if allowed_root is not None:
        root_text = os.fspath(allowed_root)
        if not isinstance(root_text, str) or not root_text.strip() or "\x00" in root_text:
            raise ReelsProposalRefusal(
                PROPOSAL_PATH_CONTAINMENT_VIOLATION, "allowed_root must be a valid path"
            )
        root_path = Path(root_text)
        if not root_path.is_absolute() or any(part == ".." for part in root_path.parts):
            raise ReelsProposalRefusal(
                PROPOSAL_PATH_CONTAINMENT_VIOLATION,
                f"allowed_root must be an absolute path without '..': {root_text!r}",
            )
        canonical_root = _strip_darwin_system_alias(root_path)
        _check_ancestors_no_symlink(canonical_root)
        if raw.is_absolute():
            canonical_target = _strip_darwin_system_alias(raw)
            if not canonical_target.is_relative_to(canonical_root):
                raise ReelsProposalRefusal(
                    PROPOSAL_PATH_CONTAINMENT_VIOLATION,
                    f"path {path_text!r} escapes allowed_root {root_text!r}",
                )
            rel = canonical_target.relative_to(canonical_root)
        else:
            rel = raw
        if not rel.parts:
            raise ReelsProposalRefusal(
                PROPOSAL_PATH_CONTAINMENT_VIOLATION,
                f"path {path_text!r} cannot name allowed_root directory itself",
            )
        target = canonical_root / rel
    else:
        if not raw.is_absolute():
            raise ReelsProposalRefusal(
                PROPOSAL_PATH_CONTAINMENT_VIOLATION,
                f"path must be absolute when allowed_root is omitted: {path_text!r}",
            )
        target = _strip_darwin_system_alias(raw)

    _check_ancestors_no_symlink(target.parent)
    return target


def save_reels_proposal_set(
    proposal_set: ReelsProposalSet,
    path: str | Path,
    *,
    allowed_root: str | Path | None = None,
) -> Path:
    """Persist ``ReelsProposalSet`` to canonical UTF-8 JSON with ``O_NOFOLLOW`` and no-symlink checks."""
    if not isinstance(proposal_set, ReelsProposalSet):
        raise TypeError("proposal_set must be ReelsProposalSet")
    target = _resolve_contained_path(path, allowed_root=allowed_root)

    # Create missing parent directories while verifying no component is a symlink
    target.parent.mkdir(parents=True, exist_ok=True)
    _check_ancestors_no_symlink(target.parent)

    try:
        leaf_info = os.lstat(target)
    except FileNotFoundError:
        leaf_info = None
    if leaf_info is not None:
        if stat.S_ISLNK(leaf_info.st_mode):
            raise ReelsProposalRefusal(
                PROPOSAL_SYMLINK_REFUSED, f"refusing to overwrite symlink: {target}"
            )
        if not stat.S_ISREG(leaf_info.st_mode):
            raise ReelsProposalRefusal(
                PROPOSAL_NOT_REGULAR, f"destination is not a regular file: {target}"
            )
        if leaf_info.st_nlink != 1:
            raise ReelsProposalRefusal(
                PROPOSAL_HARDLINK_REFUSED, f"destination has multiple hardlinks: {target}"
            )

    payload = canonical_json_bytes_for(proposal_set.to_record()) + b"\n"
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _O_NOFOLLOW | _O_CLOEXEC
    try:
        fd = os.open(str(target), flags, 0o644)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)):
            raise ReelsProposalRefusal(
                PROPOSAL_SYMLINK_REFUSED, f"symlink refused on open: {target}"
            ) from exc
        raise ReelsProposalRefusal(
            PROPOSAL_NOT_REGULAR, f"cannot open {target} for writing: {exc.strerror}"
        ) from exc

    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ReelsProposalRefusal(PROPOSAL_NOT_REGULAR, f"not a regular file: {target}")
        if info.st_nlink != 1:
            raise ReelsProposalRefusal(
                PROPOSAL_HARDLINK_REFUSED, f"hardlinked destination refused: {target}"
            )
        view = memoryview(payload)
        written = 0
        while written < len(payload):
            n = os.write(fd, view[written:])
            if n <= 0:
                raise ReelsProposalRefusal(PROPOSAL_NOT_REGULAR, f"short write to {target}")
            written += n
    finally:
        os.close(fd)

    return target


def load_reels_proposal_set(
    path: str | Path,
    *,
    allowed_root: str | Path | None = None,
    expected_digest: str | None = None,
) -> ReelsProposalSet:
    """Load and digest-verify a ``ReelsProposalSet`` from disk with ``O_NOFOLLOW`` and no-link checks."""
    target = _resolve_contained_path(path, allowed_root=allowed_root)
    try:
        lstat_info = os.lstat(target)
    except OSError as exc:
        raise ReelsProposalRefusal(
            PROPOSAL_NOT_REGULAR, f"cannot stat {target}: {exc.strerror}"
        ) from exc
    if stat.S_ISLNK(lstat_info.st_mode):
        raise ReelsProposalRefusal(PROPOSAL_SYMLINK_REFUSED, f"symlink refused: {target}")
    if not stat.S_ISREG(lstat_info.st_mode):
        raise ReelsProposalRefusal(PROPOSAL_NOT_REGULAR, f"not a regular file: {target}")
    if lstat_info.st_nlink != 1:
        raise ReelsProposalRefusal(
            PROPOSAL_HARDLINK_REFUSED, f"hardlink refused (st_nlink={lstat_info.st_nlink}): {target}"
        )

    flags = os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC
    try:
        fd = os.open(str(target), flags)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)):
            raise ReelsProposalRefusal(
                PROPOSAL_SYMLINK_REFUSED, f"symlink refused on open: {target}"
            ) from exc
        raise ReelsProposalRefusal(
            PROPOSAL_NOT_REGULAR, f"cannot open {target}: {exc.strerror}"
        ) from exc

    try:
        fstat_info = os.fstat(fd)
        if (fstat_info.st_dev, fstat_info.st_ino) != (lstat_info.st_dev, lstat_info.st_ino):
            raise ReelsProposalRefusal(PROPOSAL_NOT_REGULAR, f"file identity changed: {target}")
        if not stat.S_ISREG(fstat_info.st_mode):
            raise ReelsProposalRefusal(PROPOSAL_NOT_REGULAR, f"not a regular file: {target}")
        if fstat_info.st_nlink != 1:
            raise ReelsProposalRefusal(PROPOSAL_HARDLINK_REFUSED, f"hardlink refused: {target}")
        chunks: list[bytes] = []
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
    finally:
        os.close(fd)

    raw_bytes = b"".join(chunks)
    try:
        parsed = load_canonical_json_bytes(raw_bytes)
    except (TypeError, ValueError) as exc:
        raise ReelsProposalRefusal("INVALID_PROPOSAL_JSON", str(exc)) from exc

    proposal_set = ReelsProposalSet.from_record(parsed)
    if expected_digest is not None and proposal_set.proposal_set_digest != expected_digest:
        raise ReelsProposalRefusal(
            "PROPOSAL_SET_DIGEST_MISMATCH",
            f"expected proposal_set_digest {expected_digest!r}, got {proposal_set.proposal_set_digest!r}",
        )
    return proposal_set


__all__ = [
    "DUPLICATE_CLIP_ID_CONFLICT",
    "PROPOSAL_HARDLINK_REFUSED",
    "PROPOSAL_NOT_REGULAR",
    "PROPOSAL_PATH_CONTAINMENT_VIOLATION",
    "PROPOSAL_STRATEGIES",
    "PROPOSAL_SYMLINK_REFUSED",
    "ReelsProposalRefusal",
    "UNMEASURED_CANDIDATE_REFUSED",
    "bridge_variant_to_synthetic_edit_plan",
    "build_reels_proposal_set",
    "build_synthetic_human_decisions_for_variant",
    "load_reels_proposal_set",
    "save_reels_proposal_set",
]
