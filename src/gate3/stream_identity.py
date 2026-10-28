"""Pure structural ISO-BMFF track and probe-stream identity predicate."""
from __future__ import annotations

import hashlib
import re
import struct
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import gate3.container as container


POSITIONAL_IDENTITY_DERIVATION = "positional_tkhd_track_id_equals_probe_stream_id"

REASON_BOUND_EVIDENCE_UNAVAILABLE = "BOUND-EVIDENCE-UNAVAILABLE"
REASON_NO_TKHD = "NO-TKHD"
REASON_TKHD_HEADER_UNSUPPORTED = "TKHD-HEADER-UNSUPPORTED"
REASON_TRACK_ID_UNUSABLE = "TRACK-ID-UNUSABLE"
REASON_TRACK_ID_DUPLICATE = "TRACK-ID-DUPLICATE"
REASON_COUNT_MISMATCH = "COUNT-MISMATCH"
REASON_PROBE_ID_UNUSABLE = "PROBE-ID-UNUSABLE"
REASON_POSITIONAL_MISMATCH = "POSITIONAL-MISMATCH"
REASON_SELECTED_NOT_VIDEO = "SELECTED-NOT-VIDEO"
REASON_SELECTION_AMBIGUOUS = "SELECTION-AMBIGUOUS"

_PROBE_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_PROBE_ID = re.compile(r"0x[0-9a-f]+\Z")
_TRACK_ID_LIMIT = 0xFFFFFFFF
_TKHD_TRACK_ID_OFFSETS = {0: 12, 1: 20}
_TKHD_MIN_SIZES = {0: 92, 1: 104}


@dataclass(frozen=True)
class StreamIdentityEvidence:
    state: str
    reason: str | None
    derivation: str | None
    selected_position: int | None
    track_ids: tuple[int, ...] | None
    probe_ids: tuple[int, ...] | None
    container_sha256: str
    probe_digest: str
    probe_provenance: str
    probe_source_binding: str
    demuxer_build_state: str


class StreamIdentityUnproven(ValueError):
    """Raised when the available structural evidence cannot prove identity."""

    def __init__(self, reason: str, evidence: StreamIdentityEvidence):
        super().__init__(reason)
        self.reason = reason
        self.evidence = evidence


def _record(state: str, reason: str | None, *, container_sha256, probe_digest,
            probe_provenance, selected_position=None, track_ids=None,
            probe_ids=None) -> StreamIdentityEvidence:
    return StreamIdentityEvidence(
        state=state,
        reason=reason,
        derivation=POSITIONAL_IDENTITY_DERIVATION if state == "PROVEN" else None,
        selected_position=selected_position,
        track_ids=track_ids,
        probe_ids=probe_ids,
        container_sha256=container_sha256 if isinstance(container_sha256, str) else "",
        probe_digest=probe_digest if isinstance(probe_digest, str) else "",
        probe_provenance=probe_provenance if isinstance(probe_provenance, str) else "",
        probe_source_binding="PRODUCER_SEALED",
        demuxer_build_state="NOT_OBSERVED",
    )


def _refuse(reason: str, *, container_sha256, probe_digest, probe_provenance,
            selected_position=None, track_ids=None, probe_ids=None):
    return _record(
        "REFUSED", reason, container_sha256=container_sha256,
        probe_digest=probe_digest, probe_provenance=probe_provenance,
        selected_position=selected_position, track_ids=track_ids,
        probe_ids=probe_ids,
    )


def _track_children(raw, moov_box):
    moov_payload, moov_end = moov_box[1], moov_box[2]
    return [box for box in container._boxes(raw, moov_payload, moov_end)
            if box[0] == b"trak"]


def _read_track_header(raw, tkhd_box):
    _kind, payload_start, box_end, box_start = tkhd_box
    raw_size = struct.unpack_from(">I", raw, box_start)[0]
    box_size = box_end - box_start
    if raw_size in (0, 1):
        raise ValueError("unsupported tkhd size form")
    if raw_size != box_size or payload_start > box_end:
        raise ValueError("tkhd size does not match its bounds")
    if payload_start + 4 > box_end:
        raise ValueError("tkhd full-box header is truncated")
    version = raw[payload_start]
    if version not in _TKHD_TRACK_ID_OFFSETS:
        raise ValueError("unsupported tkhd version")
    if box_size < _TKHD_MIN_SIZES[version]:
        raise ValueError("tkhd is shorter than the supported header")
    track_id_at = payload_start + _TKHD_TRACK_ID_OFFSETS[version]
    if track_id_at + 4 > box_end:
        raise ValueError("tkhd track_ID field is outside its box")
    return struct.unpack_from(">I", raw, track_id_at)[0]


def _track_handler(raw, trak_box):
    trak_payload, trak_end = trak_box[1], trak_box[2]
    mdias = [box for box in container._boxes(raw, trak_payload, trak_end)
             if box[0] == b"mdia"]
    if len(mdias) != 1:
        return None
    _kind, mdia_payload, mdia_end, _mdia_start = mdias[0]
    handlers = [box for box in container._boxes(raw, mdia_payload, mdia_end)
                if box[0] == b"hdlr"]
    if len(handlers) != 1:
        return None
    try:
        return container._parse_hdlr(raw, handlers[0][1])
    except (IndexError, struct.error, ValueError):
        return None


def evaluate_stream_identity(*, container_bytes, container_sha256, probe_streams,
                             probe_digest, probe_provenance,
                             selected_stream_index) -> StreamIdentityEvidence:
    """Evaluate the approved ordered, structural identity predicate."""
    try:
        actual_container_sha256 = hashlib.sha256(container_bytes).hexdigest()
    except (TypeError, ValueError, BufferError):
        return _refuse(
            REASON_BOUND_EVIDENCE_UNAVAILABLE, container_sha256=container_sha256,
            probe_digest=probe_digest, probe_provenance=probe_provenance,
        )
    if container_sha256 != actual_container_sha256:
        return _refuse(
            REASON_BOUND_EVIDENCE_UNAVAILABLE, container_sha256=container_sha256,
            probe_digest=probe_digest, probe_provenance=probe_provenance,
        )

    if (not isinstance(probe_digest, str) or _PROBE_DIGEST.fullmatch(probe_digest) is None
            or not isinstance(probe_streams, Sequence)
            or isinstance(probe_streams, (str, bytes, bytearray, memoryview))
            or not probe_streams
            or not all(isinstance(row, Mapping) for row in probe_streams)
            or not isinstance(probe_provenance, str) or not probe_provenance):
        return _refuse(
            REASON_BOUND_EVIDENCE_UNAVAILABLE, container_sha256=container_sha256,
            probe_digest=probe_digest, probe_provenance=probe_provenance,
        )

    try:
        top_level = list(container._boxes(container_bytes))
        moovs = [box for box in top_level if box[0] == b"moov"]
        if len(moovs) != 1:
            raise ValueError("missing or ambiguous moov")
        traks = _track_children(container_bytes, moovs[0])
        if not traks:
            raise ValueError("no direct trak children")
        tkhd_by_trak = []
        for trak in traks:
            _kind, trak_payload, trak_end, _trak_start = trak
            tkhds = [box for box in container._boxes(container_bytes, trak_payload, trak_end)
                     if box[0] == b"tkhd"]
            if len(tkhds) != 1:
                raise LookupError("trak must contain exactly one direct tkhd")
            tkhd_by_trak.append(tkhds[0])
    except (LookupError, ValueError, IndexError, struct.error, TypeError, BufferError):
        return _refuse(
            REASON_NO_TKHD, container_sha256=container_sha256,
            probe_digest=probe_digest, probe_provenance=probe_provenance,
        )

    try:
        track_ids = tuple(_read_track_header(container_bytes, box) for box in tkhd_by_trak)
    except (IndexError, struct.error, ValueError, TypeError, BufferError):
        return _refuse(
            REASON_TKHD_HEADER_UNSUPPORTED, container_sha256=container_sha256,
            probe_digest=probe_digest, probe_provenance=probe_provenance,
        )

    if any(track_id <= 0 or track_id >= _TRACK_ID_LIMIT for track_id in track_ids):
        return _refuse(
            REASON_TRACK_ID_UNUSABLE, container_sha256=container_sha256,
            probe_digest=probe_digest, probe_provenance=probe_provenance,
            track_ids=track_ids,
        )
    if len(set(track_ids)) != len(track_ids):
        return _refuse(
            REASON_TRACK_ID_DUPLICATE, container_sha256=container_sha256,
            probe_digest=probe_digest, probe_provenance=probe_provenance,
            track_ids=track_ids,
        )

    if len(probe_streams) != len(traks):
        return _refuse(
            REASON_COUNT_MISMATCH, container_sha256=container_sha256,
            probe_digest=probe_digest, probe_provenance=probe_provenance,
            track_ids=track_ids,
        )

    probe_ids = []
    for position, row in enumerate(probe_streams):
        stream_id = row.get("id")
        if ("index" not in row or "codec_type" not in row or "id" not in row
                or row["index"] != position
                or type(row["index"]) is not int
                or not isinstance(stream_id, str)
                or _PROBE_ID.fullmatch(stream_id) is None):
            return _refuse(
                REASON_PROBE_ID_UNUSABLE, container_sha256=container_sha256,
                probe_digest=probe_digest, probe_provenance=probe_provenance,
                track_ids=track_ids,
            )
        parsed_id = int(stream_id[2:], 16)
        if (parsed_id <= 0 or parsed_id >= _TRACK_ID_LIMIT
                or stream_id != f"0x{parsed_id:x}"):
            return _refuse(
                REASON_PROBE_ID_UNUSABLE, container_sha256=container_sha256,
                probe_digest=probe_digest, probe_provenance=probe_provenance,
                track_ids=track_ids,
            )
        probe_ids.append(parsed_id)
    probe_ids = tuple(probe_ids)

    if any(track_id != probe_id for track_id, probe_id in zip(track_ids, probe_ids)):
        return _refuse(
            REASON_POSITIONAL_MISMATCH, container_sha256=container_sha256,
            probe_digest=probe_digest, probe_provenance=probe_provenance,
            track_ids=track_ids, probe_ids=probe_ids,
        )

    if type(selected_stream_index) is not int or not 0 <= selected_stream_index < len(traks):
        return _refuse(
            REASON_SELECTION_AMBIGUOUS, container_sha256=container_sha256,
            probe_digest=probe_digest, probe_provenance=probe_provenance,
            track_ids=track_ids, probe_ids=probe_ids,
        )
    try:
        selected_handler = _track_handler(container_bytes, traks[selected_stream_index])
    except (IndexError, struct.error, TypeError, ValueError, BufferError):
        selected_handler = None
    if (selected_handler != b"vide"
            or probe_streams[selected_stream_index]["codec_type"] != "video"
            or probe_streams[selected_stream_index]["index"] != selected_stream_index):
        return _refuse(
            REASON_SELECTED_NOT_VIDEO, container_sha256=container_sha256,
            probe_digest=probe_digest, probe_provenance=probe_provenance,
            selected_position=selected_stream_index, track_ids=track_ids,
            probe_ids=probe_ids,
        )

    return _record(
        "PROVEN", None, container_sha256=container_sha256,
        probe_digest=probe_digest, probe_provenance=probe_provenance,
        selected_position=selected_stream_index, track_ids=track_ids,
        probe_ids=probe_ids,
    )


def require_stream_identity(**kwargs) -> StreamIdentityEvidence:
    """Return proven evidence or raise a typed refusal carrying the evidence."""
    evidence = evaluate_stream_identity(**kwargs)
    if evidence.state != "PROVEN":
        raise StreamIdentityUnproven(evidence.reason, evidence)
    return evidence
