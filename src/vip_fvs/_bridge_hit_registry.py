"""Staged and acknowledged media hit registry for Bridge search responses."""
from __future__ import annotations

import hashlib
import json
from typing import Any

from ._bridge_protocol import (
    MAX_LINE_BYTES,
    PROTOCOL_VERSION,
    _MEDIA_SNAPSHOT_FIELDS,
    _PERSONAL_LIBRARY_RESULT_KEYS,
    _RESPONSE_KEYS,
    _are_hex64_digests,
    _are_nonempty_strings,
    _is_finite_score,
    _is_hex64,
    _is_nonempty_str,
    _is_positive_int,
)

_STANDARD_HIT_EXTRA_FIELDS = frozenset({
    "rank", "score", "processor_receipt", "policy", "evidence_class", "binding_eligible",
})


def _actual_pilot_media_accept_snapshot(result: dict[str, Any]) -> dict[str, str] | None:
    """Derive the canonical 4-field media_accept_snapshot envelope for an actual-pilot result."""
    if result.get("status") != "OK" or result.get("runtime_mode") != "REAL_EG2":
        return None
    receipt = result.get("authority_receipt")
    if type(receipt) is not dict:
        return None
    query_id = receipt.get("authority_id")
    query_sha = receipt.get("query_sha256")
    snapshot_sha = receipt.get("admission_receipt_sha256")
    compatibility_sha = result.get("profile_fingerprint")
    if not _is_nonempty_str(query_id):
        return None
    if not _are_hex64_digests((query_sha, snapshot_sha, compatibility_sha)):
        return None
    return {
        "query_id": query_id,
        "query_sha256": query_sha,
        "snapshot_sha256": snapshot_sha,
        "compatibility_sha256": compatibility_sha,
    }


def _is_valid_encoded_response_line(
    encoded: object, query: object, max_line_bytes: int,
) -> bool:
    if type(encoded) is not bytes or type(query) is not str:
        return False
    return len(encoded) <= max_line_bytes and encoded.endswith(b"\n")


def _is_valid_staged_response_dict(response: object) -> bool:
    if type(response) is not dict or response.get("status") != "OK":
        return False
    if set(response) != _RESPONSE_KEYS or response["protocol_version"] != PROTOCOL_VERSION:
        return False
    return _is_nonempty_str(response["request_id"])


def _verify_staged_response_envelope(
    response: object,
    encoded: object,
    query: object,
    *,
    max_line_bytes: int = MAX_LINE_BYTES,
) -> dict[str, Any] | None:
    if not _is_valid_encoded_response_line(encoded, query, max_line_bytes):
        return None
    if not _is_valid_staged_response_dict(response):
        return None
    assert isinstance(encoded, bytes) and isinstance(response, dict)
    if json.loads(encoded[:-1].decode("utf-8")) != response:
        return None
    result = response.get("result")
    return result if type(result) is dict else None


def _canonical_hit_identity_json(identity_dict: dict[str, Any]) -> str:
    return json.dumps(identity_dict, sort_keys=True, separators=(",", ":"))


def _insert_unique_staged_hit(
    staged_hits: dict[str, dict[str, Any]],
    identity_obj: Any,
    provenance: dict[str, Any],
) -> bool:
    identity_dict = identity_obj.to_dict()
    canonical_identity = _canonical_hit_identity_json(identity_dict)
    if canonical_identity in staged_hits:
        return False
    staged_hits[canonical_identity] = {"identity": identity_dict, "provenance": dict(provenance)}
    return True


def _is_valid_standard_hit_metadata(hit: dict[str, Any]) -> bool:
    if not _is_positive_int(hit.get("rank")) or not _is_finite_score(hit.get("score")):
        return False
    if type(hit.get("processor_receipt")) is not dict or type(hit.get("policy")) is not dict:
        return False
    return type(hit.get("evidence_class")) is str and type(hit.get("binding_eligible")) is bool


def _stage_one_standard_hit(
    hit: object,
    envelope: dict[str, str],
    staged_hits: dict[str, dict[str, Any]],
) -> bool:
    from .media_presentation_contracts import HitKey

    if type(hit) is not dict:
        return False
    key_fields = HitKey.FIELDS - envelope.keys()
    if set(hit) != (key_fields | _STANDARD_HIT_EXTRA_FIELDS):
        return False
    identity = HitKey.from_dict({**envelope, **{name: hit[name] for name in key_fields}})
    if not _is_valid_standard_hit_metadata(hit):
        return False
    return _insert_unique_staged_hit(staged_hits, identity, hit)


def _is_valid_pilot_hit_summary(hit: object) -> bool:
    if type(hit) is not dict:
        return False
    if not _is_positive_int(hit.get("rank")) or not _is_finite_score(hit.get("score")):
        return False
    return _is_nonempty_str(hit.get("evidence_class")) and type(hit.get("occurrence_bindings")) is list


def _build_pilot_binding_hit_key(
    hit: dict[str, Any], binding: object, header: dict[str, str],
) -> Any | None:
    from .media_presentation_contracts import HitKey

    if type(binding) is not dict:
        return None
    occ_id = binding.get("occurrence_id")
    src_rev_id = binding.get("source_revision_id")
    auth_ref = binding.get("authorization_ref")
    if not _are_nonempty_strings((occ_id, src_rev_id, auth_ref)):
        return None
    if not _is_hex64(binding.get("temporal_binding_sha256")):
        return None
    return HitKey.from_dict({
        **header,
        "row_id": 0,
        "expected_ordinal": 0,
        "window_fingerprint": hit["window_fingerprint"],
        "occurrence_id": occ_id,
        "source_revision_id": src_rev_id,
        "source_sha256": hit["source_sha256"],
        "stream_index": hit["stream_index"],
        "start_pts": hit["start_pts"],
        "end_pts_exclusive": hit["end_pts_exclusive"],
        "timebase_num": hit["timebase_num"],
        "timebase_den": hit["timebase_den"],
    })


def _stage_one_pilot_hit(
    hit: object,
    header: dict[str, str],
    staged_hits: dict[str, dict[str, Any]],
) -> bool:
    if not _is_valid_pilot_hit_summary(hit):
        return False
    assert isinstance(hit, dict)
    for binding in hit["occurrence_bindings"]:
        identity = _build_pilot_binding_hit_key(hit, binding, header)
        if identity is None or not _insert_unique_staged_hit(staged_hits, identity, hit):
            return False
    return True


def _is_bounded_hit_list_for_query(hits: object, query: object, query_sha: str) -> bool:
    if type(hits) is not list or len(hits) > 100:
        return False
    if type(query) is not str:
        return False
    return hashlib.sha256(query.encode("utf-8")).hexdigest() == query_sha


def _extract_standard_stage_inputs(
    result: dict[str, Any], query: object,
) -> tuple[dict[str, str], list[Any]] | None:
    if set(result) != _PERSONAL_LIBRARY_RESULT_KEYS:
        return None
    query_id = result.get("query_id")
    query_sha = result.get("query_sha256")
    snapshot = result.get("snapshot_sha256")
    compatibility = result.get("compatibility_sha256")
    if not _is_nonempty_str(query_id) or not _are_hex64_digests((query_sha, snapshot, compatibility)):
        return None
    hits = result.get("hits")
    if not _is_bounded_hit_list_for_query(hits, query, query_sha):
        return None
    envelope = {
        "query_id": query_id,
        "query_sha256": query_sha,
        "snapshot_sha256": snapshot,
        "compatibility_sha256": compatibility,
    }
    return envelope, hits


def _extract_pilot_stage_inputs(
    result: dict[str, Any], query: object,
) -> tuple[dict[str, str], list[Any]] | None:
    if result.get("status") != "OK" or result.get("runtime_mode") != "REAL_EG2":
        return None
    receipt = result.get("authority_receipt")
    if type(receipt) is not dict:
        return None
    query_id = receipt.get("authority_id")
    generation_id = result.get("generation_id")
    revision_id = result.get("revision_id")
    query_sha = receipt.get("query_sha256")
    snapshot = receipt.get("admission_receipt_sha256")
    compatibility = result.get("profile_fingerprint")
    if not _are_nonempty_strings((query_id, generation_id, revision_id)):
        return None
    if not _are_hex64_digests((query_sha, snapshot, compatibility)):
        return None
    hits = result.get("hits")
    if not _is_bounded_hit_list_for_query(hits, query, query_sha):
        return None
    header = {
        "query_id": query_id,
        "query_sha256": query_sha,
        "snapshot_sha256": snapshot,
        "compatibility_sha256": compatibility,
        "generation_id": generation_id,
        "revision_id": revision_id,
    }
    return header, hits


class MediaAcceptedHitRegistry:
    """One staged and one acknowledged aggregate result, with exact media identities."""

    def __init__(self) -> None:
        self._acknowledged: dict[tuple[str, str], dict[str, Any]] = {}
        self._staged: dict[tuple[str, str], dict[str, Any]] = {}

    @staticmethod
    def _stage_standard_hit(
        hit: object,
        envelope: dict[str, str],
        staged_hits: dict[str, dict[str, Any]],
    ) -> bool:
        return _stage_one_standard_hit(hit, envelope, staged_hits)

    @staticmethod
    def _stage_pilot_hit_bindings(
        hit: object,
        header: dict[str, str],
        staged_hits: dict[str, dict[str, Any]],
    ) -> bool:
        return _stage_one_pilot_hit(hit, header, staged_hits)

    def stage_response(
        self,
        response: dict[str, Any],
        encoded: bytes,
        *,
        query: object,
        max_line_bytes: int = MAX_LINE_BYTES,
    ) -> None:
        try:
            result = _verify_staged_response_envelope(
                response, encoded, query, max_line_bytes=max_line_bytes,
            )
            extracted = _extract_standard_stage_inputs(result, query) if result is not None else None
            if extracted is None:
                return
            envelope, hits = extracted
            staged_hits: dict[str, dict[str, Any]] = {}
            if not all(self._stage_standard_hit(hit, envelope, staged_hits) for hit in hits):
                return
            key = (envelope["query_id"], envelope["query_sha256"])
            self._staged = {key: {**envelope, "query": query, "status": response["status"], "hits": staged_hits}}
        except (ValueError, TypeError, KeyError):
            return

    def stage_actual_pilot_response(
        self,
        response: dict[str, Any],
        encoded: bytes,
        *,
        query: object,
        max_line_bytes: int = MAX_LINE_BYTES,
    ) -> None:
        try:
            result = _verify_staged_response_envelope(
                response, encoded, query, max_line_bytes=max_line_bytes,
            )
            extracted = _extract_pilot_stage_inputs(result, query) if result is not None else None
            if extracted is None:
                return
            header, hits = extracted
            staged_hits: dict[str, dict[str, Any]] = {}
            if not all(self._stage_pilot_hit_bindings(hit, header, staged_hits) for hit in hits):
                return
            key = (header["query_id"], header["query_sha256"])
            envelope = {field: header[field] for field in _MEDIA_SNAPSHOT_FIELDS}
            self._staged = {key: {**envelope, "query": query, "status": response["status"], "hits": staged_hits}}
        except (ValueError, TypeError, KeyError):
            return

    def acknowledge(
        self,
        query_id: object,
        query_sha: object,
        snapshot: object,
        compatibility: object,
    ) -> dict[str, Any]:
        if not _is_nonempty_str(query_id) or not _are_hex64_digests((query_sha, snapshot, compatibility)):
            raise ValueError("MEDIA_ACK_INVALID")
        assert isinstance(query_id, str) and isinstance(query_sha, str)
        key = (query_id, query_sha)
        staged = self._staged.get(key)
        if staged is None:
            raise ValueError("MEDIA_ACK_NOT_STAGED")
        if staged["snapshot_sha256"] != snapshot or staged["compatibility_sha256"] != compatibility:
            raise ValueError("MEDIA_ACK_NOT_STAGED")
        self._acknowledged = {key: staged}
        self._staged = {}
        return {"query_id": query_id, "accepted_hit_count": len(staged["hits"])}

    def _lookup_acknowledged_entry(
        self, value: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any]] | None:
        record = self._acknowledged.get((value["query_id"], value["query_sha256"]))
        if record is None:
            return None
        hit = record["hits"].get(_canonical_hit_identity_json(value))
        if hit is None or hit["identity"] != value:
            return None
        return record, hit

    def resolve_hit(self, identity: object) -> bool:
        try:
            return self._lookup_acknowledged_entry(identity.to_dict()) is not None
        except (AttributeError, KeyError, TypeError):
            return False

    def resolve_window_reference(self, identity: object) -> object:
        """Project an exact current acknowledged hit into a typed storage candidate."""
        from .collections import WindowReferenceCandidate
        from .media_presentation_contracts import HitKey

        try:
            hit_key = identity if type(identity) is HitKey else HitKey.from_dict(identity)
            matched = self._lookup_acknowledged_entry(hit_key.to_dict())
            if matched is None:
                raise ValueError("COLLECTION_WINDOW_HIT_UNACKNOWLEDGED")
            record, hit = matched
            provenance = hit["provenance"]
            return WindowReferenceCandidate(
                hit_key,
                record["query"],
                provenance["rank"],
                provenance["score"],
                provenance["evidence_class"],
            )
        except (ValueError, TypeError, KeyError, AttributeError):
            raise ValueError("COLLECTION_WINDOW_HIT_UNACKNOWLEDGED") from None

    def verify(self, candidate: object) -> object:
        """Verify retention against the exact current acknowledged B22 hit."""
        from .collections import VerifiedWindowReference, WindowReferenceCandidate

        if type(candidate) is not WindowReferenceCandidate:
            raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")
        accepted = self.resolve_window_reference(candidate.hit_key)
        if candidate != accepted:
            raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")
        return VerifiedWindowReference(
            accepted.hit_key,
            accepted.original_query,
            accepted.original_rank,
            accepted.score,
            accepted.evidence_class,
        )
