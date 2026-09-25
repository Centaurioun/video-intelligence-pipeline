"""Exact rational windowing and presentation-order target sampling."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from math import gcd
import re
from typing import Iterable, Sequence

from gate0.adapters.decoder import DecodedFrame
from gate0.identity import OPAQUE_ID_PATTERN, validate_opaque_id
from gate0.inventory import RevisionRef

# Frozen opaque-id contract shared by the validator and the artifact schema.
# The pattern is owned by `gate0.identity`; this module only compiles it.
_OPAQUE_ID = re.compile(OPAQUE_ID_PATTERN)


class IdentifierContractError(ValueError):
    """Raised when an identifier violates the frozen opaque-id contract.

    Identifier formation fails closed: a value that cannot truthfully satisfy
    `^[a-z0-9][a-z0-9_-]{0,127}$` is rejected by name instead of being encoded,
    or silently copied, into a schema-validated artifact.
    """


def _require_opaque_id(value: object, label: str) -> str:
    """Return `value` unchanged, or fail closed with the named contract error."""
    if not isinstance(value, str):
        raise IdentifierContractError(f"{label} violates the frozen opaque-id contract: {value!r}")
    try:
        validate_opaque_id(value)
    except ValueError as error:
        raise IdentifierContractError(f"{label} violates the frozen opaque-id contract: {value!r}") from error
    return value


def _mapping_ref(revision_id: str, frame_identity: str | None) -> str | None:
    """Reference the selected frame identity, or `None` when it has none.

    A missing identity must never be encoded as if it were real: stringifying
    `None` used to produce the conformant-but-false reference
    `...-_x00004eone`.  The frozen schema pairs `mapping_ref` with
    `normalized_pts` and requires it whenever EITHER `selected_frame_id` OR
    `source_frame_identity` is present, so the caller passes whichever identity
    the frame actually carries; an identity-less frame gets an absent reference
    rather than a fabricated one, while a present identity is still uniquely
    referenced.
    """
    if frame_identity is None:
        return None
    return _opaque_id(revision_id, frame_identity)


def _encode_component(value: str) -> str:
    """Encode one identifier component into the frozen opaque-id alphabet.

    `_` is doubled, `-` becomes `_d`, `:` becomes `_c` and any other
    out-of-alphabet character becomes `_x` plus a fixed-width code point.  The
    mapping is injective and never emits a bare `-`, so `-` remains usable as
    an unambiguous component separator.
    """
    encoded: list[str] = []
    for char in value:
        if char == "_":
            encoded.append("__")
        elif char == "-":
            encoded.append("_d")
        elif char == ":":
            encoded.append("_c")
        elif "a" <= char <= "z" or "0" <= char <= "9":
            encoded.append(char)
        else:
            encoded.append(f"_x{ord(char):06x}")
    return "".join(encoded)


def _opaque_id(*parts: object) -> str:
    """Build a deterministic, injective opaque identifier from ordered parts.

    Sample-target identifiers are consumed as artifacts: the frozen
    `gate0.contracts.validator._id` and the `window_sample_manifest.jsonl`
    schema accept only `[a-z0-9][a-z0-9_-]{0,127}`, so the earlier `":".join`
    form (`rev_1:0:0`) failed closed.  Components are escaped before joining so
    distinct (revision, window, tick) tuples stay distinct and the identifier is
    reproducible.  A tuple that cannot be represented within the 128 character
    bound falls back to a truncated SHA-256 of the same length-prefixed tuple,
    which is equally deterministic and collision-resistant.
    """
    text = [str(part) for part in parts]
    candidate = "-".join(_encode_component(item) for item in text)
    if _OPAQUE_ID.fullmatch(candidate):
        return candidate
    seed = "".join(f"{len(item)}:{item}" for item in text).encode()
    return f"id_{sha256(seed).hexdigest()[:32]}"


@dataclass(frozen=True, order=True)
class Rational:
    numerator: int
    denominator: int

    def __post_init__(self) -> None:
        if not isinstance(self.numerator, int) or not isinstance(self.denominator, int) or self.denominator <= 0:
            raise ValueError("rational denominator must be positive")
        divisor = gcd(abs(self.numerator), self.denominator)
        object.__setattr__(self, "numerator", self.numerator // divisor)
        object.__setattr__(self, "denominator", self.denominator // divisor)


@dataclass(frozen=True)
class Window:
    index: int
    start: int
    end: int


def build_windows(window_count: int, *, duration: int | float | None = None, window_seconds: int = 4) -> tuple[Window, ...]:
    if window_count < 0 or window_seconds <= 0:
        raise ValueError("invalid window count or duration")
    count = window_count
    if duration is not None:
        count = min(count, int(duration // window_seconds))
    return tuple(Window(i, i * window_seconds, (i + 1) * window_seconds) for i in range(count))


def normalized_pts(raw_pts_ticks: int, origin_pts_ticks: int, time_base_num: int, time_base_den: int) -> Rational:
    if time_base_num <= 0 or time_base_den <= 0:
        raise ValueError("time base must be positive")
    return Rational((raw_pts_ticks - origin_pts_ticks) * time_base_num, time_base_den)


def target_in_window(relative_pts: Rational, target_offset: Rational, window_index: int) -> bool:
    """Apply the literal half-open predicate in normalized window coordinates."""
    if window_index < 0:
        return False
    # Inputs are relative to this window; target is target_offset (typically t/2).
    return target_offset.numerator * relative_pts.denominator <= relative_pts.numerator * target_offset.denominator and relative_pts.numerator < 4 * relative_pts.denominator


def _wire_rational(value: Rational) -> dict[str, int]:
    return {"numerator": value.numerator, "denominator": value.denominator}


def _presentation_sequence_non_monotone(sequence: Sequence[DecodedFrame]) -> bool:
    """Return whether the WHOLE observed presentation sequence has a strict decrease.

    Design C2 section 9.2 (V2-004).  The per-target predicate inside
    :func:`sample_targets` only ever compares frames that satisfy ONE target
    interval, so an inversion whose two sides land in different windows is
    invisible to it: for a single declared time base, a frame in a later window
    can never be compared, by any one target, with a frame presented after it
    that falls back into an earlier window.

    This walks the sequence in presentation order over source-native
    presentation PTS only.  It is exact: each observation is
    ``Rational(raw_pts_ticks * time_base_num, time_base_den)`` and adjacent
    values are compared by cross-multiplication, so no float is ever formed and
    no seconds x nominal-FPS inference is used.  A uniform origin shift (as
    ``normalized_pts`` applies) preserves the comparison exactly, so the raw
    tick basis is the same exact-rational basis the module already uses.

    Frames with no observed PTS, and frames on a non-positive time base, are
    skipped rather than guessed at, so an absent-PTS frame can neither create nor
    erase a decrease that is independently observable among the frames that do
    carry PTS.  Equal PTS is NOT a decrease: a duplicate is a re-presentation of
    one instant, not a backwards step.  Decode/DTS order is not consulted at all.
    """
    previous: Rational | None = None
    for frame in sequence:
        if frame.raw_pts_ticks is None:
            continue
        if frame.time_base_num <= 0 or frame.time_base_den <= 0:
            continue
        current = Rational(frame.raw_pts_ticks * frame.time_base_num, frame.time_base_den)
        if previous is not None and previous.numerator * current.denominator > current.numerator * previous.denominator:
            return True
        previous = current
    return False


@dataclass(frozen=True)
class SampleTarget:
    target_id: str
    window_id: str
    interval_id: str
    tick: int
    target_offset: Rational
    raw_pts: dict[str, int] | None
    normalized_pts: Rational | None
    pts_status: str
    coverage_status: str
    selected_frame_id: str | None = None
    decoder_ordinal: int | None = None
    presentation_order: int | None = None
    duplicate_reason: str | None = None
    mapping_ref: str | None = None
    stream_index: int | None = None
    dts_ticks: int | None = None
    frame_index: int | None = None
    source_frame_identity: str | None = None

    def to_dict(self) -> dict[str, object]:
        out: dict[str, object] = {
            "target_id": self.target_id, "window_id": self.window_id, "interval_id": self.interval_id,
            "tick": self.tick, "target_offset": _wire_rational(self.target_offset), "pts_status": self.pts_status,
            "coverage_status": self.coverage_status,
        }
        if self.raw_pts is not None: out["raw_pts"] = self.raw_pts
        if self.normalized_pts is not None: out["normalized_pts"] = _wire_rational(self.normalized_pts)
        for key, value in (("selected_frame_id", self.selected_frame_id), ("decoder_ordinal", self.decoder_ordinal), ("presentation_order", self.presentation_order), ("duplicate_reason", self.duplicate_reason), ("mapping_ref", self.mapping_ref), ("stream_index", self.stream_index), ("dts_ticks", self.dts_ticks), ("frame_index", self.frame_index), ("source_frame_identity", self.source_frame_identity)):
            if value is not None: out[key] = value
        return out


def sample_targets(revision: RevisionRef, frames: Iterable[DecodedFrame], *, window_count: int = 1, duration: int | float | None = None, origin_pts_ticks: int | None = None, interval_id: str = "interval_0") -> tuple[SampleTarget, ...]:
    # Caller-supplied identifiers are validated at the boundary, before any row
    # is formed, so an invalid id can never reach the manifest artifact.
    interval_id = _require_opaque_id(interval_id, "interval_id")
    sequence = tuple(frames)
    valid = [f for f in sequence if f.raw_pts_ticks is not None and f.time_base_num > 0 and f.time_base_den > 0]
    time_bases = {(f.time_base_num, f.time_base_den) for f in sequence if f.raw_pts_ticks is not None and f.time_base_num > 0 and f.time_base_den > 0}
    mixed_time_base = len(time_bases) > 1
    # F-TEMPORAL-001: a frame that CARRIES a PTS but declares a non-positive time
    # base has an unresolvable presentation instant.  Such a frame is excluded
    # from `valid` (no comparison may be fabricated across it), but its presence
    # may not be silently dropped so that the affected rows report
    # OUT_OF_RANGE/FAILED -- "no source PTS in this interval" -- while sibling
    # rows still claim VALID/SELECTED.  The binding clause is "mixed/invalid
    # timebase stays honestly AMBIGUOUS/FAILED", so this fact is reported with
    # the SAME existing AMBIGUOUS/FAILED state as a mixed time base.
    unresolvable_time_base = any(
        f.raw_pts_ticks is not None and (f.time_base_num <= 0 or f.time_base_den <= 0)
        for f in sequence
    )
    if origin_pts_ticks is None and valid:
        origin_pts_ticks = valid[0].raw_pts_ticks
    origin_pts_ticks = origin_pts_ticks or 0
    missing_pts = any(frame.raw_pts_ticks is None for frame in sequence)
    # V2-004 / design 9.2: the whole-observed-sequence monotonicity fact is
    # computed exactly ONCE, before the window/target loops, over the one
    # observed presentation sequence.  A mixed time base is excluded here on
    # purpose: comparing ticks that are declared against different bases would
    # fabricate a global comparison, and the frozen contract already refuses that
    # sequence honestly as AMBIGUOUS/FAILED below (which also outranks this rule).
    global_non_monotone = not mixed_time_base and _presentation_sequence_non_monotone(sequence)
    windows = build_windows(window_count, duration=duration)
    rows: list[SampleTarget] = []
    for window in windows:
        # Frames on a single declared time base; a mixed time base is refused
        # below, so this list is the one observable presentation sequence.
        candidates = [
            (
                frame,
                normalized_pts(frame.raw_pts_ticks, origin_pts_ticks, frame.time_base_num, frame.time_base_den),
            )
            for frame in valid
        ]
        for tick in range(8):
            target = Rational(tick, 2)
            selected: tuple[DecodedFrame, Rational] | None = None
            bad_tie = False
            for frame, pts in candidates:
                relative = Rational(pts.numerator - window.start * pts.denominator, pts.denominator)
                if target_in_window(relative, target, window.index):
                    if frame.decoder_ordinal is None and not frame.source_frame_identity:
                        bad_tie = True
                        break
                    selected = (frame, pts)
                    break
            target_id = _opaque_id(revision.revision_id, window.index, tick)
            # FROZEN VOCABULARY (spec 9.2, "without widening it").  A target that
            # did not succeed keeps FAILED; only the mapping of a widened name to
            # its frozen projection differs.  A mixed time base is AMBIGUOUS
            # because the selected frame cannot be resolved against the declared
            # stream, and an INVALID (non-positive) declared time base is
            # AMBIGUOUS for exactly the same reason; a selection that cannot be
            # disambiguated is AMBIGUOUS for the same reason; absent PTS evidence
            # is MISSING; and a target with no source PTS inside its interval is
            # OUT_OF_RANGE.
            if mixed_time_base or unresolvable_time_base:
                rows.append(SampleTarget(target_id, f"window_{window.index}", interval_id, tick, target, None, None, "AMBIGUOUS", "FAILED", stream_index=revision.selected_stream_index))
                continue
            if bad_tie:
                rows.append(SampleTarget(target_id, f"window_{window.index}", interval_id, tick, target, None, None, "AMBIGUOUS", "FAILED", stream_index=revision.selected_stream_index))
                continue
            if selected is None:
                # Absent PTS evidence outranks "no frame landed in this interval".
                pts_status = "MISSING" if missing_pts else "OUT_OF_RANGE"
                rows.append(SampleTarget(target_id, f"window_{window.index}", interval_id, tick, target, None, None, pts_status, "FAILED", stream_index=revision.selected_stream_index))
                continue
            frame, pts = selected
            # Non-monotone presentation timing (FALSIFY-F2-005).  The frozen
            # vocabulary exposes NON_MONOTONE per target, and the producer's
            # substantive defect was that a covering sequence whose presentation
            # order runs backwards was still reported VALID/SELECTED.
            #
            # Definition (exact, and deliberately narrow so it does not become a
            # second selection rule): the observed presentation timing is
            # NON-MONOTONE *for a target* when its interval admits at least two
            # source frames whose exact rational `normalized_pts` DECREASE in
            # presentation order -- there are indices i < j with frame i and
            # frame j both satisfying the frozen half-open predicate and
            # normalized_pts(i) > normalized_pts(j).
            #
            # Duplicates are NOT non-monotone: equal PTS at i < j is
            # non-decreasing (a re-presentation of one instant, not a backwards
            # step), it cannot invert any ordering, and it is already surfaced
            # through `duplicate_reason` plus the tie-evidence rule.  DISCONTINUOUS
            # is deliberately not emitted: no field in this contract bounds the
            # expected frame spacing, so "a gap larger than the nominal interval"
            # is not evidence this producer can observe, and inventing a bound
            # would be a new semantic.
            #
            # An earlier satisfying frame is therefore still VALID/SELECTED even
            # when a later (shadowed) frame is out of order: its own observable
            # presentation prefix is non-decreasing and it never consumes the
            # inverted frame.
            satisfying_pts: list[Rational] = []
            for frame_pts in (candidate[1] for candidate in candidates):
                candidate_relative = Rational(
                    frame_pts.numerator - window.start * frame_pts.denominator,
                    frame_pts.denominator,
                )
                if target_in_window(candidate_relative, target, window.index):
                    satisfying_pts.append(frame_pts)
            non_monotone = any(
                previous.numerator * following.denominator > following.numerator * previous.denominator
                for position, previous in enumerate(satisfying_pts)
                for following in satisfying_pts[position + 1 :]
            )
            # V2-004 / design 9.2 global precedence: a target that would
            # otherwise become VALID/SELECTED may not do so while the whole
            # observed presentation sequence contains a strict decrease.
            # Stronger refusal states (mixed time base, missing tie evidence,
            # absent PTS, no coverage) already returned above, so they are
            # preserved as the actual reason no selection could be established.
            if non_monotone or global_non_monotone:
                rows.append(SampleTarget(target_id, f"window_{window.index}", interval_id, tick, target, None, None, "NON_MONOTONE", "FAILED", stream_index=revision.selected_stream_index))
                continue
            duplicate = "REPEATED_SOURCE_FRAME" if sum(1 for x in sequence if x.source_frame_identity == frame.source_frame_identity) > 1 else None
            raw = {"ticks": frame.raw_pts_ticks, "time_base_num": frame.time_base_num, "time_base_den": frame.time_base_den}
            # The frame reference is derived from the identity the frame actually
            # carries.  `DecodedFrame` copies `selected_frame_id` into
            # `source_frame_identity` but never the reverse, so a caller that
            # supplies only `source_frame_identity` still has an identity to
            # reference -- and the amended schema requires `mapping_ref` for that
            # row.  Only a genuinely identity-less frame yields `None`.
            mapping_ref = _mapping_ref(revision.revision_id,
                                       frame.selected_frame_id or frame.source_frame_identity)
            rows.append(SampleTarget(target_id, f"window_{window.index}", interval_id, tick, target, raw, pts, "VALID", "SELECTED", frame.selected_frame_id, frame.decoder_ordinal, frame.presentation_order, duplicate, mapping_ref, revision.selected_stream_index, frame.dts_ticks, frame.frame_index, frame.source_frame_identity))
    return tuple(rows)


def pool_target_slots(rows: Sequence[SampleTarget]) -> tuple[SampleTarget, ...]:
    return tuple(sorted(rows, key=lambda row: (row.window_id, row.tick)))


def target_conservation(rows: Sequence[SampleTarget], planned: int | None = None) -> bool:
    """Return whether every planned slot has one terminal disposition.

    The terminal set is the frozen spec 9.2 disposition namespace: a target is
    exactly one of SELECTED, FAILED, OMITTED or QUARANTINED.  `SUCCEEDED` is not
    a coverage_status in that namespace (it is the stage_status name), so it was
    removed here together with the producer's widened emission.
    """
    expected = 8 if planned is None else planned
    terminal = {"SELECTED", "FAILED", "OMITTED", "QUARANTINED"}
    return len(rows) == expected and all(row.coverage_status in terminal for row in rows)


def aggregate_target_slots(rows: Sequence[SampleTarget]) -> tuple[SampleTarget, ...]:
    """Canonical ascending target-tick pooling order (duplicates retained)."""
    return pool_target_slots(rows)
