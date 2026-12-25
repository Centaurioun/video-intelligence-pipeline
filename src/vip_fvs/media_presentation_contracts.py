"""Closed source-native identity and prepared media wire contracts for UI-04."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import math
import re
from decimal import Decimal
from typing import Any

_SHA = re.compile(r"[0-9a-f]{64}\Z")
_INT64_MIN = -(1 << 63)
_INT64_MAX = (1 << 63) - 1


def _mapping(value: object, fields: set[str], code: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or set(value) != fields:
        raise ValueError(code)
    return value


def _text(value: object, name: str, maximum: int = 256) -> str:
    if type(value) is not str or not value.strip() or len(value) > maximum or "\x00" in value:
        raise ValueError(f"MEDIA_{name.upper()}_INVALID")
    return value


def _sha(value: object, name: str) -> str:
    if type(value) is not str or not _SHA.fullmatch(value):
        raise ValueError(f"MEDIA_{name.upper()}_INVALID")
    return value


def _integer(value: object, name: str, minimum: int | None = None) -> int:
    if (type(value) is not int or value < _INT64_MIN or value > _INT64_MAX
            or (minimum is not None and value < minimum)):
        raise ValueError(f"MEDIA_{name.upper()}_INVALID")
    return value


def _canonical_requested_position(value: object) -> object:
    """Normalize metadata; the Bridge boundary must supply decimal tokens losslessly.

    An integral Python float cannot reveal whether the original JSON token was
    1.0 or a fractional value rounded to 1.0, so reject it. T5/T6 transport
    parsing owns lossless numeric-token and duplicate-key validation; this
    contract deliberately does not add a second raw JSON parser.
    """
    if type(value) is int:
        return _integer(value, "requested_position")
    if type(value) is float:
        if not math.isfinite(value) or abs(value) >= (1 << 53) or value.is_integer():
            raise ValueError("MEDIA_REQUESTED_POSITION_INVALID")
        return value
    if type(value) is Decimal:
        if not value.is_finite():
            raise ValueError("MEDIA_REQUESTED_POSITION_INVALID")
        integral = value.to_integral_value()
        if value == integral:
            if integral < Decimal(_INT64_MIN) or integral > Decimal(_INT64_MAX):
                raise ValueError("MEDIA_REQUESTED_POSITION_INVALID")
            return _integer(int(integral), "requested_position")
        number = float(value)
        if not math.isfinite(number) or number.is_integer():
            raise ValueError("MEDIA_REQUESTED_POSITION_INVALID")
        # Accept only fractional Decimals whose value survives the existing
        # float-to-JSON-number projection. T5/T6 remain responsible for raw
        # tokens that were already rounded by transport decoding.
        try:
            projected = Decimal(json.dumps(number, allow_nan=False))
        except (TypeError, ValueError, ArithmeticError) as exc:
            raise ValueError("MEDIA_REQUESTED_POSITION_INVALID") from exc
        if projected != value:
            raise ValueError("MEDIA_REQUESTED_POSITION_INVALID")
        return number
    if value is None or type(value) in (bool, str):
        return value
    if type(value) is dict:
        if any(type(key) is not str for key in value):
            raise ValueError("MEDIA_REQUESTED_POSITION_INVALID")
        return {key: _canonical_requested_position(item) for key, item in value.items()}
    if type(value) is list:
        return [_canonical_requested_position(item) for item in value]
    raise ValueError("MEDIA_REQUESTED_POSITION_INVALID")


@dataclass(frozen=True)
class SourceKey:
    catalog_sha256: str
    occurrence_id: str
    source_revision_id: str
    source_sha256: str
    stream_index: int

    FIELDS = frozenset({"catalog_sha256", "occurrence_id", "source_revision_id", "source_sha256", "stream_index"})

    def __post_init__(self) -> None:
        _sha(self.catalog_sha256, "catalog_digest")
        _text(self.occurrence_id, "occurrence_id")
        _text(self.source_revision_id, "source_revision_id")
        _sha(self.source_sha256, "source_digest")
        _integer(self.stream_index, "stream_index", 0)

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> SourceKey:
        v = _mapping(value, cls.FIELDS, "MEDIA_SOURCE_SHAPE_INVALID")
        return cls(_sha(v["catalog_sha256"], "catalog_digest"), _text(v["occurrence_id"], "occurrence_id"),
                   _text(v["source_revision_id"], "source_revision_id"), _sha(v["source_sha256"], "source_digest"),
                   _integer(v["stream_index"], "stream_index", 0))

    def to_dict(self) -> dict[str, Any]:
        return {"catalog_sha256": self.catalog_sha256, "occurrence_id": self.occurrence_id,
                "source_revision_id": self.source_revision_id, "source_sha256": self.source_sha256,
                "stream_index": self.stream_index}


@dataclass(frozen=True)
class HitKey:
    query_id: str
    query_sha256: str
    snapshot_sha256: str
    compatibility_sha256: str
    generation_id: str
    revision_id: str
    row_id: int
    expected_ordinal: int
    window_fingerprint: str
    occurrence_id: str
    source_revision_id: str
    source_sha256: str
    stream_index: int
    start_pts: int
    end_pts_exclusive: int
    timebase_num: int
    timebase_den: int

    FIELDS = frozenset({"query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256", "generation_id", "revision_id", "row_id", "expected_ordinal", "window_fingerprint", "occurrence_id", "source_revision_id", "source_sha256", "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den"})

    def __post_init__(self) -> None:
        for name in ("query_sha256", "snapshot_sha256", "compatibility_sha256", "window_fingerprint", "source_sha256"):
            _sha(getattr(self, name), name)
        for name in ("query_id", "generation_id", "revision_id", "occurrence_id", "source_revision_id"):
            _text(getattr(self, name), name)
        _integer(self.row_id, "row_id", 0)
        _integer(self.expected_ordinal, "expected_ordinal", 0)
        _integer(self.stream_index, "stream_index", 0)
        _integer(self.start_pts, "start_pts")
        _integer(self.end_pts_exclusive, "end_pts_exclusive")
        _integer(self.timebase_num, "timebase_num", 1)
        _integer(self.timebase_den, "timebase_den", 1)
        if self.end_pts_exclusive <= self.start_pts:
            raise ValueError("MEDIA_WINDOW_RANGE_INVALID")

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> HitKey:
        v = _mapping(value, cls.FIELDS, "MEDIA_HIT_SHAPE_INVALID")
        for name in ("query_sha256", "snapshot_sha256", "compatibility_sha256", "window_fingerprint", "source_sha256"):
            _sha(v[name], name)
        for name in ("query_id", "generation_id", "revision_id", "occurrence_id", "source_revision_id"):
            _text(v[name], name)
        row_id = _integer(v["row_id"], "row_id", 0)
        ordinal = _integer(v["expected_ordinal"], "expected_ordinal", 0)
        stream = _integer(v["stream_index"], "stream_index", 0)
        start, end = _integer(v["start_pts"], "start_pts"), _integer(v["end_pts_exclusive"], "end_pts_exclusive")
        num, den = _integer(v["timebase_num"], "timebase_num", 1), _integer(v["timebase_den"], "timebase_den", 1)
        if end <= start:
            raise ValueError("MEDIA_WINDOW_RANGE_INVALID")
        return cls(v["query_id"], v["query_sha256"], v["snapshot_sha256"], v["compatibility_sha256"], v["generation_id"], v["revision_id"], row_id, ordinal, v["window_fingerprint"], v["occurrence_id"], v["source_revision_id"], v["source_sha256"], stream, start, end, num, den)

    def to_dict(self) -> dict[str, Any]:
        return {name: getattr(self, name) for name in self.FIELDS_ORDER}

    FIELDS_ORDER = ("query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256", "generation_id", "revision_id", "row_id", "expected_ordinal", "window_fingerprint", "occurrence_id", "source_revision_id", "source_sha256", "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den")


@dataclass(frozen=True)
class MediaScope:
    kind: str
    source: SourceKey | None = None
    hit: HitKey | None = None
    selection_id: str | None = None

    def __post_init__(self) -> None:
        if self.kind == "SOURCE" and type(self.source) is SourceKey and self.hit is None and self.selection_id is None:
            return
        if self.kind == "WINDOW" and type(self.hit) is HitKey and self.source is None and self.selection_id is None:
            return
        if self.kind == "RETAINED_WINDOW" and self.source is None and self.hit is None:
            _text(self.selection_id, "selection_id")
            return
        raise ValueError("MEDIA_SCOPE_SHAPE_INVALID")

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> MediaScope:
        if not isinstance(value, Mapping):
            raise ValueError("MEDIA_SCOPE_SHAPE_INVALID")
        kind = value.get("kind")
        if kind == "SOURCE" and set(value) == {"kind", "source"}:
            return cls(kind, source=SourceKey.from_dict(value["source"]))
        if kind == "WINDOW" and set(value) == {"kind", "hit"}:
            return cls(kind, hit=HitKey.from_dict(value["hit"]))
        if kind == "RETAINED_WINDOW" and set(value) == {"kind", "selection_id"}:
            return cls(kind, selection_id=_text(value["selection_id"], "selection_id"))
        raise ValueError("MEDIA_SCOPE_SHAPE_INVALID")

    def to_dict(self) -> dict[str, Any]:
        if self.kind == "SOURCE" and self.source:
            return {"kind": self.kind, "source": self.source.to_dict()}
        if self.kind == "WINDOW" and self.hit:
            return {"kind": self.kind, "hit": self.hit.to_dict()}
        if self.kind == "RETAINED_WINDOW" and self.selection_id:
            return {"kind": self.kind, "selection_id": self.selection_id}
        raise ValueError("MEDIA_SCOPE_SHAPE_INVALID")

    @property
    def fingerprint(self) -> str:
        raw = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
        return hashlib.sha256(raw).hexdigest()


class MediaState(str, Enum):
    READY = "READY"
    PENDING = "PENDING"
    MISSING = "MISSING"
    EVICTED = "EVICTED"
    STALE = "STALE"
    CORRUPT = "CORRUPT"
    WITHHELD = "WITHHELD"
    UNAVAILABLE = "UNAVAILABLE"


@dataclass(frozen=True)
class MediaSample:
    sample_id: str
    pts: int
    timebase_num: int
    timebase_den: int
    timing_basis: str
    requested_position: dict[str, Any] | None
    media_state: MediaState
    derivative_id: str | None
    profile: str
    artifact_sha256: str | None
    mime: str | None
    byte_length: int | None
    width: int | None
    height: int | None
    parent_commitment_sha256: str

    FIELDS = frozenset({"sample_id", "pts", "timebase_num", "timebase_den", "timing_basis", "requested_position", "media_state", "derivative_id", "profile", "artifact_sha256", "mime", "byte_length", "width", "height", "parent_commitment_sha256"})

    @classmethod
    def from_dict(cls, value: dict[str, Any], *, scope: MediaScope | None = None) -> MediaSample:
        v = _mapping(value, cls.FIELDS, "MEDIA_SAMPLE_SHAPE_INVALID")
        try:
            state = MediaState(v["media_state"])
        except (ValueError, TypeError) as exc:
            raise ValueError("MEDIA_STATE_INVALID") from exc
        ready = state is MediaState.READY
        metadata = (v["derivative_id"], v["artifact_sha256"], v["mime"], v["byte_length"], v["width"], v["height"])
        if (ready and not all(item is not None for item in metadata)) or (not ready and any(item is not None for item in metadata)):
            raise ValueError("MEDIA_READY_METADATA_INVALID")
        requested = v["requested_position"]
        if requested is not None:
            if type(requested) is not dict:
                raise ValueError("MEDIA_REQUESTED_POSITION_INVALID")
            requested = _canonical_requested_position(requested)
            try:
                requested_bytes = json.dumps(requested, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
            except (TypeError, ValueError) as exc:
                raise ValueError("MEDIA_REQUESTED_POSITION_INVALID") from exc
            if len(requested_bytes) > 1024:
                raise ValueError("MEDIA_REQUESTED_POSITION_INVALID")
        n = _integer(v["timebase_num"], "timebase_num", 1); d = _integer(v["timebase_den"], "timebase_den", 1)
        pts = _integer(v["pts"], "pts")
        byte_length = _integer(v["byte_length"], "byte_length", 1) if ready else None
        width = _integer(v["width"], "width", 1) if ready else None
        height = _integer(v["height"], "height", 1) if ready else None
        if ready and (byte_length > 40960 or width * height > 1_000_000):
            raise ValueError("MEDIA_SAMPLE_LIMIT_EXCEEDED")
        if ready and v["mime"] not in {"image/png", "image/jpeg"}:
            raise ValueError("MEDIA_MIME_INVALID")
        if v["profile"] not in {"CARD", "SELECTED"}:
            raise ValueError("MEDIA_PROFILE_INVALID")
        timing_basis = v["timing_basis"]
        if timing_basis == "SOURCE_NATIVE_PTS":
            pass
        elif timing_basis == "REQUESTED_OFFSETS_NOT_NATIVE_PTS":
            if requested is None or (scope is not None and scope.kind != "RETAINED_WINDOW"):
                raise ValueError("MEDIA_TIMING_BASIS_INVALID")
        else:
            raise ValueError("MEDIA_TIMING_BASIS_INVALID")
        return cls(_text(v["sample_id"], "sample_id"), pts, n, d, timing_basis, requested, state,
                   _text(v["derivative_id"], "derivative_id") if ready else None,
                   _text(v["profile"], "profile"), _sha(v["artifact_sha256"], "artifact_digest") if ready else None,
                   _text(v["mime"], "mime") if ready else None, byte_length, width, height,
                   _sha(v["parent_commitment_sha256"], "parent_commitment_digest"))

    def to_dict(self) -> dict[str, Any]:
        return {"sample_id": self.sample_id, "pts": self.pts, "timebase_num": self.timebase_num,
                "timebase_den": self.timebase_den, "timing_basis": self.timing_basis,
                "requested_position": self.requested_position, "media_state": self.media_state.value,
                "derivative_id": self.derivative_id, "profile": self.profile,
                "artifact_sha256": self.artifact_sha256, "mime": self.mime, "byte_length": self.byte_length,
                "width": self.width, "height": self.height,
                "parent_commitment_sha256": self.parent_commitment_sha256}

    def validate_for_scope(self, scope: MediaScope) -> None:
        if scope.kind == "RETAINED_WINDOW":
            raise ValueError("MEDIA_RETAINED_WINDOW_T9_REQUIRED")
        if self.timing_basis != "SOURCE_NATIVE_PTS":
            raise ValueError("MEDIA_TIMING_BASIS_INVALID")
        if scope.kind == "WINDOW" and scope.hit is not None:
            if (self.timebase_num, self.timebase_den) != (scope.hit.timebase_num, scope.hit.timebase_den):
                raise ValueError("MEDIA_SAMPLE_TIMEBASE_MISMATCH")
            if not (scope.hit.start_pts <= self.pts < scope.hit.end_pts_exclusive):
                raise ValueError("MEDIA_SAMPLE_OUTSIDE_WINDOW")


def choose_cover(samples: tuple[MediaSample, ...]) -> MediaSample | None:
    eligible = tuple(sample for sample in samples if sample.media_state is MediaState.READY)
    return eligible[(len(eligible) - 1) // 2] if eligible else None
