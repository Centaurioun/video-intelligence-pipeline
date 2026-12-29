"""Verification for R228 exploratory real-pilot authority envelopes."""
from __future__ import annotations

import base64
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
from typing import Any, Mapping

from vip_fvs.source_authority.contracts import ALGORITHM
from vip_fvs.source_authority.signature_check import resolve_anchor
from vip_fvs.source_authority.verification_policy import VerificationDenied

from ._pilot_authority_budget import BudgetRegistrationSpec, get_or_register_run_budget
from ._pilot_authority_common import (
    IssuerStatus, PilotAuthority, PilotAuthorityError, PilotAuthorityUnavailable, PilotTrustSnapshot,
    SCHEMA_VERSION, SIGNATURE_DOMAIN_PREFIX, _DomainSigningAdapter, _ENVELOPE_FIELDS, _FACADE_MODULE,
    _VERIFIED_AUTHORITY_SEAL, _canonical_bytes_hook, _digest, _facade_attr, _is_sha256_hex,
    _load_strict_json, _mapping, _parse_time_hook, _text, _verify_domain_signature,
)
from ._pilot_authority_release import _require

_PAYLOAD_FIELDS = frozenset({
    "schema_version", "authority_id", "issuer_ref", "issuer_fingerprint",
    "issued_at", "expires_at", "status_ref", "operation", "denied_operations",
    "corpus", "queries", "runtime", "index", "limits", "handling",
})
_REQUIRED_DENIALS = frozenset({"ORDINARY_ADMISSION", "PRODUCTION_USE", "EXPORT", "TRAINING"})
_SCOPE_SECTIONS = ("corpus", "queries", "runtime", "index")
_ALL_SECTIONS = ("corpus", "queries", "runtime", "index", "limits", "handling")
_SECTION_DIGEST_KEYS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("corpus", ("manifest_digest", "asset_scope_digest", "rights_evidence_digest", "group_split_digest")),
    ("queries", ("manifest_digest", "crosswalk_digest", "ordered_judgments_digest", "ordered_pool_digest", "query_sha256")),
    ("runtime", ("representation_pair_digest", "model_inventory_digest", "processor_digest", "tokenizer_inventory_digest", "lock_digest", "package_set_digest", "code_identity_digest")),
    ("index", ("point_generation_digest", "video_window_generation_digest", "schema_compatibility_digest", "video_window_generation_id", "video_space_id", "video_profile_fingerprint", "admission_receipt_sha256")),
)


@dataclass(frozen=True)
class _SigningPayload:
    values: Mapping[str, Any]

    def to_signing_bytes(self) -> bytes:
        return SIGNATURE_DOMAIN_PREFIX + _canonical_bytes_hook(dict(self.values))


def _decode_non_empty_signature(sig: Any) -> bytes:
    _require(type(sig) is str, "signature must be base64 text")
    try:
        signature = base64.b64decode(sig, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise PilotAuthorityError("invalid signature encoding") from exc
    _require(bool(signature), "signature must be non-empty")
    _require(
        base64.b64encode(signature).decode("ascii") == sig,
        "non-canonical signature encoding",
    )
    return signature


def _load_exploratory_json(raw: bytes) -> Any:
    _require(type(raw) is bytes, "authority envelope must be bytes")
    try:
        return _load_strict_json(raw)
    except PilotAuthorityError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise PilotAuthorityError("invalid UTF-8 JSON authority envelope") from exc


def _parse(raw: bytes) -> tuple[dict[str, Any], bytes]:
    doc = _load_exploratory_json(raw)
    _require(type(doc) is dict, "invalid authority envelope fields")
    _require(set(doc) == _ENVELOPE_FIELDS, "invalid authority envelope fields")
    _require(doc["algorithm"] == ALGORITHM, "unsupported signature algorithm")
    payload = doc["payload"]
    _require(type(payload) is dict, "invalid authority payload fields")
    _require(set(payload) == _PAYLOAD_FIELDS, "invalid authority payload fields")
    signature = _decode_non_empty_signature(doc["signature"])
    _require(_canonical_bytes_hook(doc) == raw, "authority envelope is not canonical JSON")
    return payload, signature


def _is_valid_denied_operations(denied: Any) -> bool:
    if type(denied) is not list:
        return False
    if any(type(item) is not str for item in denied):
        return False
    return _REQUIRED_DENIALS.issubset(denied) and len(set(denied)) == len(denied)


def _is_non_empty_str_list(items: Any) -> bool:
    if type(items) is not list or not items:
        return False
    return all(type(item) is str and bool(item) for item in items)


def _is_unique_digest_list(items: Any) -> bool:
    if type(items) is not list or not items:
        return False
    if not all(_is_sha256_hex(item) for item in items):
        return False
    return len(items) == len(set(items))


def _validate_header_and_denials(payload: dict[str, Any]) -> None:
    _require(payload["schema_version"] == SCHEMA_VERSION, "unsupported pilot authority schema")
    for name in ("authority_id", "issuer_ref", "status_ref"):
        _text(payload[name], name)
    _digest(payload["issuer_fingerprint"], "issuer_fingerprint")
    for name in ("issued_at", "expires_at", "operation"):
        _text(payload[name], name)
    _require(payload["operation"] == "EXPLORATORY_REAL_PILOT", "operation is not an exploratory real pilot")
    _require(
        _is_valid_denied_operations(payload["denied_operations"]),
        "denied_operations must include all prohibited uses",
    )


def _validate_section_digests(payload: dict[str, Any]) -> None:
    for name in _ALL_SECTIONS:
        _mapping(payload[name], name)
    for section, keys in _SECTION_DIGEST_KEYS:
        for key in keys:
            _digest(payload[section].get(key), f"{section}.{key}")


def _validate_positive_limits(limits: Mapping[str, Any]) -> None:
    for key in ("max_queries", "max_assets", "max_runtime_seconds"):
        value = limits.get(key)
        _require(type(value) is int and value > 0, f"limits.{key} must be a positive integer")


def _validate_retention_timestamp(retention_until: Any) -> None:
    _text(retention_until, "handling.retention_until")
    try:
        _parse_time_hook(retention_until)
    except (VerificationDenied, KeyError) as exc:
        raise PilotAuthorityError("handling.retention_until must be canonical UTC seconds") from exc


def _validate_handling_and_allowlists(payload: dict[str, Any]) -> None:
    _validate_retention_timestamp(payload["handling"].get("retention_until"))
    _require(
        _is_non_empty_str_list(payload["handling"].get("recipients")),
        "handling.recipients must be a non-empty list of names",
    )
    sources = payload["corpus"].get("source_sha256s")
    _require(_is_unique_digest_list(sources), "corpus.source_sha256s must be a unique digest allowlist")
    _require(
        len(sources) <= payload["limits"]["max_assets"],
        "corpus source allowlist exceeds limits.max_assets",
    )
    _require(
        _is_unique_digest_list(payload["index"].get("window_fingerprints")),
        "index.window_fingerprints must be an ordered unique digest list",
    )


def _validate_exploratory_use_time(payload: Mapping[str, Any], now: str | datetime) -> None:
    current_time = _parse_time_hook(now)
    _require(current_time >= _parse_time_hook(payload["issued_at"]), "authority is not yet valid")
    _require(current_time < _parse_time_hook(payload["expires_at"]), "authority expired")


def _validate_index_and_timestamps(payload: dict[str, Any], now: str | datetime) -> None:
    query_population = (payload["queries"]["query_sha256"],)
    _require(
        len(query_population) <= payload["limits"]["max_queries"],
        "frozen query population exceeds limits.max_queries",
    )
    _text(payload["index"].get("video_window_revision_id"), "index.video_window_revision_id")
    _require(
        _parse_time_hook(payload["expires_at"]) > _parse_time_hook(payload["issued_at"]),
        "expires_at must follow issued_at",
    )
    try:
        _validate_exploratory_use_time(payload, now)
    except VerificationDenied as exc:
        raise PilotAuthorityError(str(exc)) from exc


def _validate_payload(payload: dict[str, Any], now: str | datetime) -> None:
    _validate_header_and_denials(payload)
    _validate_section_digests(payload)
    _validate_positive_limits(payload["limits"])
    _validate_handling_and_allowlists(payload)
    _validate_index_and_timestamps(payload, now)


def _validate_expected_scope(
    payload: dict[str, Any], expected_scope: Mapping[str, Mapping[str, Any]]
) -> None:
    _require(
        isinstance(expected_scope, Mapping),
        "expected_scope must pin corpus, queries, runtime, and index exactly",
    )
    _require(
        set(expected_scope) == set(_SCOPE_SECTIONS),
        "expected_scope must pin corpus, queries, runtime, and index exactly",
    )
    for section in _SCOPE_SECTIONS:
        expected = expected_scope.get(section)
        _require(type(expected) is dict, f"{section} scope mismatch")
        _require(dict(payload[section]) == expected, f"{section} scope mismatch")


def _status_matches_exploratory_issuer(status: IssuerStatus, payload: Mapping[str, Any]) -> bool:
    if status.issuer_ref != payload["issuer_ref"]:
        return False
    if status.fingerprint != payload["issuer_fingerprint"]:
        return False
    return status.status_ref == payload["status_ref"] and status.status == "ACTIVE"


def _verify_exploratory_status_checked_at(checked_at: str, now: str | datetime) -> None:
    try:
        _require(
            _parse_time_hook(checked_at) <= _parse_time_hook(now),
            "issuer status snapshot is from the future",
        )
    except VerificationDenied as exc:
        raise PilotAuthorityError(str(exc)) from exc


def _verify_exploratory_issuer_and_signature(
    payload: dict[str, Any],
    signature: bytes,
    trust_snapshot: PilotTrustSnapshot,
    now: str | datetime,
) -> None:
    trust_store = trust_snapshot.trust_store
    _require(trust_store.anchors.get(payload["issuer_ref"]) is not None, "unknown issuer")
    adapter = _DomainSigningAdapter(
        issuer_ref=payload["issuer_ref"],
        issuer_fingerprint=payload["issuer_fingerprint"],
        domain_prefix=SIGNATURE_DOMAIN_PREFIX,
        payload=payload,
    )
    _facade_attr("resolve_anchor", resolve_anchor)(adapter, trust_store)
    status = trust_snapshot.issuer_status.get(payload["issuer_ref"])
    _require(
        isinstance(status, IssuerStatus),
        "current issuer status is unavailable",
        PilotAuthorityUnavailable,
    )
    _require(
        _status_matches_exploratory_issuer(status, payload),
        "issuer is not currently active for this authority",
    )
    _verify_exploratory_status_checked_at(status.checked_at, now)
    _verify_domain_signature(trust_store, payload, SIGNATURE_DOMAIN_PREFIX, signature)


def _build_pilot_authority(payload: dict[str, Any], digest: str, run_budget: Any) -> PilotAuthority:
    return PilotAuthority(
        authority_id=payload["authority_id"],
        issuer_ref=payload["issuer_ref"],
        issuer_fingerprint=payload["issuer_fingerprint"],
        issued_at=payload["issued_at"],
        expires_at=payload["expires_at"],
        status_ref=payload["status_ref"],
        operation=payload["operation"],
        denied_operations=tuple(payload["denied_operations"]),
        corpus=_mapping(payload["corpus"], "corpus"),
        queries=_mapping(payload["queries"], "queries"),
        runtime=_mapping(payload["runtime"], "runtime"),
        index=_mapping(payload["index"], "index"),
        limits=_mapping(payload["limits"], "limits"),
        handling=_mapping(payload["handling"], "handling"),
        digest=digest,
        run_budget=run_budget,
        _seal=_VERIFIED_AUTHORITY_SEAL,
    )


def verify_pilot_authority(
    envelope_bytes: bytes,
    *,
    expected_digest: str,
    trust_snapshot: PilotTrustSnapshot,
    now: str | datetime,
    expected_scope: Mapping[str, Mapping[str, Any]],
) -> PilotAuthority:
    """Verify the signed authority against independent digest, trust, status and scope."""
    try:
        _digest(expected_digest, "expected_digest")
        _require(
            isinstance(trust_snapshot, PilotTrustSnapshot),
            "explicit issuer trust snapshot is required",
            PilotAuthorityUnavailable,
        )
        _require(
            trust_snapshot.trust_store.verifier is not None,
            "production signature verifier is unavailable",
            PilotAuthorityUnavailable,
        )
        payload, signature = _facade_attr("_parse", _parse)(envelope_bytes)
        _facade_attr("_validate_payload", _validate_payload)(payload, now)
        digest = hashlib.sha256(_canonical_bytes_hook(payload)).hexdigest()
        _require(digest == expected_digest, "authority digest does not match independent expected digest")
        _validate_expected_scope(payload, expected_scope)
        _verify_exploratory_issuer_and_signature(payload, signature, trust_snapshot, now)
        run_budget = get_or_register_run_budget(
            BudgetRegistrationSpec(
                run_key=digest,
                authority_id=payload["authority_id"],
                authority_digest=digest,
                limits=payload["limits"],
                query_sha256=payload["queries"]["query_sha256"],
                source_sha256s=tuple(payload["corpus"]["source_sha256s"]),
                mismatch_message="existing run budget does not match verified authority",
            )
        )
        return _build_pilot_authority(payload, digest, run_budget)
    except (PilotAuthorityUnavailable, PilotAuthorityError):
        raise
    except (VerificationDenied, KeyError, TypeError, ValueError) as exc:
        raise PilotAuthorityError("pilot authority verification failed closed") from exc


_SigningPayload.__module__ = _FACADE_MODULE
for _exported_fn in (_parse, _validate_payload, verify_pilot_authority):
    _exported_fn.__module__ = _FACADE_MODULE
