"""Private authorization, candidate, and refinement validation helpers for real-source preparation."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any, Mapping

from persistent_local_index.model_space import semantic_space_id

from ._real_source_temporal import _locator_timebase, _refuse, _value
from .corpus_admission import CorpusAdmissionError, require_synthetic_preflight
from .real_source_probe import RealSourceProbeBinding

_HEX64_RE = re.compile(r"[0-9a-f]{64}")
_REQUIRED_AUTH_STAGES = frozenset({"decode", "embed", "index", "probe", "retrieve", "refine"})
_PATH_AUTH_KEYS = frozenset({"index_root", "source_path", "output_root"})


def _sha(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()
    return hashlib.sha256(raw).hexdigest()


def _is_hex64(value: Any) -> bool:
    return isinstance(value, str) and _HEX64_RE.fullmatch(value) is not None


def _exact_str_eq(value: Any, expected: str) -> bool:
    return type(value) is str and value == expected


def _exact_int_eq(value: Any, expected: int) -> bool:
    return type(value) is int and value == expected


def _is_non_negative_int(value: Any) -> bool:
    return type(value) is int and value >= 0


def _is_positive_exact_int(value: Any) -> bool:
    return type(value) is int and value > 0


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_finite_score(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(value)


def _loaded_authorization_record_digest(auth: Any) -> str:
    """Reconstruct canonical SHA-256 record digest over PilotAuthorization fields."""
    body: dict[str, Any] = {
        "source_path": str(auth.source_path),
        "source_sha256": auth.source_sha256,
        "purpose": auth.purpose,
        "model_root": str(auth.model_root),
        "model_revision": auth.model_revision,
        "weights_sha256": auth.weights_sha256,
        "runtime_root": str(auth.runtime_root),
        "index_root": str(auth.index_root),
        "output_root": str(auth.output_root),
        "allowed_stages": list(auth.allowed_stages),
        "authorization_id": auth.authorization_id,
        "source_revision_id": auth.source_revision_id,
        "query_digest": auth.query_digest,
        "semantic_space_id": auth.semantic_space_id,
        "model_identity": auth.model_identity,
        "index_digest": auth.index_digest,
        "local_only": auth.local_only,
        "expires_at": auth.expires_at,
        "revoked": auth.revoked,
        "selected_stream_index": auth.selected_stream_index,
        "policy_digest": auth.policy_digest,
        "scope_digest": auth.scope_digest,
    }
    sep_ref = getattr(auth, "corpus_separation_ref", None)
    schema_version = getattr(auth, "schema_version", None)
    if sep_ref is not None or schema_version is not None:
        body["corpus_separation_ref"] = auth.corpus_separation_ref
        body["schema_version"] = auth.schema_version
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _synthetic_binding_auth_matches(binding: Any, revision_id: str) -> bool:
    if not isinstance(binding.authorization, Mapping):
        return False
    expected = (revision_id, binding.source_sha256)
    actual = (binding.authorization.get("source_revision_id"), binding.authorization.get("source_sha256"))
    return actual == expected


def _synthetic_binding_matches(request: Any, binding: Any, authorized_digest: Any) -> bool:
    expected_locator = str(Path(request.source_path).expanduser().absolute())
    expected_tuple = (expected_locator, request.source_revision_id, authorized_digest)
    actual_tuple = (binding.locator, binding.revision_id, binding.source_sha256)
    if actual_tuple != expected_tuple:
        return False
    return _synthetic_binding_auth_matches(binding, request.source_revision_id)


def _has_synthetic_preflight_fields(request: Any) -> bool:
    return request.synthetic_preflight is not None or request.admission_bindings is not None


def _has_valid_single_binding(request: Any) -> bool:
    if len(request.admission_bindings) != 1:
        return False
    authorized_digest = _value(request.authorization, "source_sha256", None)
    return _synthetic_binding_matches(request, request.admission_bindings[0], authorized_digest)


def _enforce_synthetic_preflight_refusal(request: Any) -> None:
    if not _has_synthetic_preflight_fields(request):
        return
    if request.synthetic_preflight is None or not request.admission_bindings:
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    require_synthetic_preflight(
        request.synthetic_preflight,
        bindings=request.admission_bindings,
        operation="prepare-real",
        output_root=request.output_root,
    )
    if not _has_valid_single_binding(request):
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    raise CorpusAdmissionError("CORPUS_SEPARATION_REAL_ADMISSION_FORBIDDEN")


def _require_pilot_envelope(auth: Any, pilot_cls: type) -> None:
    if not isinstance(auth, pilot_cls):
        raise _refuse("PREPARE_AUTHORIZATION_EXACT_ENVELOPE_REQUIRED")
    # Structural PilotAuthorization type and SHA-256 record_digest verification
    # is a local structural integrity guard, NOT cryptographic proof of external
    # Owner origin (DECLARED_NOT_AUTHENTICATED).
    if auth.record_digest != _loaded_authorization_record_digest(auth):
        raise _refuse("PREPARE_AUTHORIZATION_RECORD_DIGEST_MISMATCH")
    if type(auth.revoked) is not bool:
        raise _refuse("PREPARE_AUTHORIZATION_EXACT_ENVELOPE_INVALID")


def _invoke_prepare_authorization(auth: Any, request: Any, source: Path) -> None:
    from .pilot_authorization import PilotAuthorizationError, require_prepare_authorization

    if request.model_root is None:
        raise _refuse("PREPARE_AUTHORIZATION_MODEL_ROOT_REQUIRED")
    space = request.runtime.semantic_space
    try:
        require_prepare_authorization(
            auth,
            source_path=source,
            source_revision_id=request.source_revision_id,
            query=request.query,
            model_root=request.model_root,
            model_identity=str(getattr(space, "model_identity", "unknown")),
            model_revision=str(getattr(space, "frozen_revision", "")),
            weights_sha256=str(getattr(space, "weights_sha256", "")),
            semantic_space_id=semantic_space_id(space),
            index_root=request.index_root,
            output_root=request.output_root,
            selected_stream_index=request.selected_stream_index,
            verify_source_digest=False,
        )
    except PilotAuthorizationError as exc:
        raise _refuse(str(exc)) from exc


def _resolve_auth_field(key: str, actual: Any) -> Any:
    if key not in _PATH_AUTH_KEYS:
        return actual
    return str(Path(str(actual)).resolve()) if actual is not None else None


def _check_expected_auth_fields(auth: Any, request: Any, source: Path) -> None:
    expected = {
        "source_path": str(source.resolve()),
        "source_revision_id": request.source_revision_id,
        "source_sha256": _value(auth, "source_sha256", None),
        "query_digest": _sha(request.query),
        "index_root": str(request.index_root.resolve()),
        "index_digest": _sha(str(request.index_root)),
        "output_root": str(request.output_root.resolve()),
        "local_only": True,
    }
    for key, value in expected.items():
        actual = _resolve_auth_field(key, _value(auth, key, None))
        if actual != value:
            raise _refuse(f"PREPARE_AUTHORIZATION_{key.upper()}_MISMATCH")


def _check_auth_stream_scope(authorized_stream: Any, selected_stream_index: int | None) -> None:
    if authorized_stream is None or selected_stream_index is None:
        return
    if authorized_stream != selected_stream_index:
        raise _refuse("PREPARE_AUTHORIZATION_STREAM_SCOPE_MISMATCH")


def _check_auth_digest_and_stream(auth: Any, selected_stream_index: int | None) -> None:
    if not _is_hex64(_value(auth, "source_sha256", None)):
        raise _refuse("PREPARE_AUTHORIZATION_SOURCE_DIGEST_INVALID")
    _check_auth_stream_scope(_value(auth, "selected_stream_index", None), selected_stream_index)


def _check_auth_runtime_scope(auth: Any, semantic_space: Any) -> None:
    runtime_values = {
        "model_identity": str(getattr(semantic_space, "model_identity", "unknown")),
        "model_revision": str(getattr(semantic_space, "frozen_revision", "")),
        "weights_sha256": str(getattr(semantic_space, "weights_sha256", "")),
        "semantic_space_id": semantic_space_id(semantic_space),
    }
    for key, value in runtime_values.items():
        if _value(auth, key, None) != value:
            raise _refuse(f"PREPARE_AUTHORIZATION_{key.upper()}_MISMATCH")


def _parse_auth_expiry(expiry: Any) -> datetime:
    try:
        return datetime.fromisoformat(str(expiry).replace("Z", "+00:00"))
    except ValueError as exc:
        raise _refuse("PREPARE_AUTHORIZATION_EXPIRY_INVALID") from exc


def _check_auth_expiry(expiry: Any) -> None:
    if expiry is None:
        return
    expires = _parse_auth_expiry(expiry)
    if expires.tzinfo is None or expires <= datetime.now(timezone.utc):
        raise _refuse("PREPARE_AUTHORIZATION_EXPIRED")


def _check_auth_stages_and_status(auth: Any) -> None:
    stages = _value(auth, "allowed_stages", ())
    if not isinstance(stages, (tuple, list, set)):
        raise _refuse("PREPARE_AUTHORIZATION_OPERATION_SCOPE_MISMATCH")
    if not _REQUIRED_AUTH_STAGES.issubset(stages):
        raise _refuse("PREPARE_AUTHORIZATION_OPERATION_SCOPE_MISMATCH")
    _check_auth_expiry(_value(auth, "expires_at", None))
    if _value(auth, "revoked", False) is True:
        raise _refuse("PREPARE_AUTHORIZATION_REVOKED")


def _validate_prepare_authorization(request: Any, source: Path) -> None:
    from .pilot_authorization import PilotAuthorization

    auth = request.authorization
    _require_pilot_envelope(auth, PilotAuthorization)
    _invoke_prepare_authorization(auth, request, source)
    _check_expected_auth_fields(auth, request, source)
    _check_auth_digest_and_stream(auth, request.selected_stream_index)
    _check_auth_runtime_scope(auth, request.runtime.semantic_space)
    _check_auth_stages_and_status(auth)


def _source_path_matches(source_path: str, probe_source_path: Path) -> bool:
    try:
        return Path(source_path).resolve() == probe_source_path.resolve()
    except (OSError, RuntimeError, ValueError):
        return False


def _extract_hit_identity(hit: Any) -> tuple[str, str, int]:
    source_sha = _value(hit, "source_sha256", None)
    source_path = _value(hit, "source_path", None)
    stream_index = _value(hit, "stream_index", None)
    fields_ok = _is_hex64(source_sha) and _is_non_empty_str(source_path)
    if not fields_ok or not _is_non_negative_int(stream_index):
        raise _refuse("RETRIEVAL_SOURCE_IDENTITY_MISSING")
    return source_sha, source_path, stream_index


def _validated_hit_identity(hit: Any, probe: RealSourceProbeBinding) -> str:
    source_sha, source_path, stream_index = _extract_hit_identity(hit)
    if (source_sha, stream_index) != (probe.source_sha256, probe.selected_stream_index):
        raise _refuse("RETRIEVAL_SOURCE_IDENTITY_MISMATCH")
    if not _source_path_matches(source_path, probe.source_path):
        raise _refuse("RETRIEVAL_SOURCE_IDENTITY_MISMATCH")
    return source_sha


def _validated_hit_metrics(hit: Any) -> tuple[int, int, float]:
    pts = _value(hit, "pts", None)
    if not _is_non_negative_int(pts):
        raise _refuse("SOURCE_PTS_NOT_OBSERVED")
    rank = _value(hit, "rank", 1)
    if not _is_positive_exact_int(rank):
        raise _refuse("CANDIDATE_RANK_INVALID")
    score = _value(hit, "score", 0.0)
    if not _is_finite_score(score):
        raise _refuse("CANDIDATE_SCORE_INVALID")
    return pts, rank, float(score)


def _candidate_from_hit(hit: Any, probe: RealSourceProbeBinding, attempt_id: str) -> dict[str, Any]:
    source_sha = _validated_hit_identity(hit, probe)
    _locator_timebase(hit, probe)
    pts, rank, score = _validated_hit_metrics(hit)
    # Legacy review-bundle schema requires a semantic interval.  Its width
    # semantics are unresolved; Task 3 audit therefore preserves this legacy
    # field unchanged and reports BLOCKED_BY_CONTRACT instead of adapting it.
    raw_ts = _value(hit, "timestamp_human", 0.0)
    start = 0.0 if isinstance(raw_ts, str) else float(raw_ts or 0.0)
    interval = {"start": start, "end": start + 1.0, "time_domain": "semantic_seconds", "endpoint_semantics": "half_open"}
    return {
        "candidate_id": f"candidate:{attempt_id}", "rank": rank, "score": score,
        "evidence_class": "MATCHED", "binding_eligible": False,
        "assertion_digest": _sha({"source": source_sha, "rank": rank, "score": _value(hit, "score", 0.0), "pts": pts}),
        "semantic_interval": interval,
    }


def _normalize_measured_mapping(measured: Any) -> dict[Any, Any]:
    if not isinstance(measured, Mapping):
        raise _refuse("AUTHORITATIVE_REFINEMENT_TIMEBASE_NOT_MEASURED")
    try:
        return dict(measured)
    except Exception as exc:
        raise _refuse(f"AUTHORITATIVE_REFINEMENT_TIMEBASE_NOT_MEASURED:{type(exc).__name__}") from exc


def _measured_timebase(authoritative: Mapping[str, Any]) -> dict[str, int]:
    """Return the validated measured timebase from the authoritative refinement."""
    normalized = _normalize_measured_mapping(authoritative.get("time_base"))
    if set(normalized) != {"num", "den"}:
        raise _refuse("AUTHORITATIVE_REFINEMENT_TIMEBASE_NOT_MEASURED")
    num, den = normalized["num"], normalized["den"]
    if not _is_positive_exact_int(num) or not _is_positive_exact_int(den):
        raise _refuse("AUTHORITATIVE_REFINEMENT_TIMEBASE_NOT_MEASURED")
    return {"num": num, "den": den}


def _check_refinement_identity(authoritative: Mapping[str, Any], probe: RealSourceProbeBinding) -> None:
    rev_ok = _exact_str_eq(authoritative.get("source_revision_id"), probe.source_revision_id)
    stream_ok = _exact_int_eq(authoritative.get("stream_index"), probe.selected_stream_index)
    if not rev_ok or not stream_ok:
        raise _refuse("AUTHORITATIVE_REFINEMENT_SOURCE_SCOPE_MISMATCH")
    if not _exact_str_eq(authoritative.get("source_content_digest"), probe.source_sha256):
        raise _refuse("AUTHORITATIVE_REFINEMENT_SOURCE_DIGEST_MISMATCH")


def _check_refinement_interval(authoritative: Mapping[str, Any], source_pts: Mapping[str, Any]) -> None:
    start_ok = _exact_int_eq(authoritative.get("start_ticks"), source_pts["start"])
    end_ok = _exact_int_eq(authoritative.get("end_ticks"), source_pts["end"])
    if not start_ok or not end_ok:
        raise _refuse("AUTHORITATIVE_REFINEMENT_INTERVAL_MISMATCH")


def _verified_authoritative_refinement_scope(
    authoritative: Mapping[str, Any],
    probe: RealSourceProbeBinding,
    source_pts: Mapping[str, Any],
) -> tuple[str, dict[str, int]]:
    """Validate exact measured evidence, source scope, PTS and rational timebase."""
    evidence_class = authoritative.get("evidence_class")
    if not _exact_str_eq(evidence_class, "MEASURED"):
        raise _refuse("AUTHORITATIVE_REFINEMENT_EVIDENCE_CLASS_MISMATCH")
    _check_refinement_identity(authoritative, probe)
    _check_refinement_interval(authoritative, source_pts)
    measured_tb = _measured_timebase(authoritative)
    if (measured_tb["num"], measured_tb["den"]) != (probe.timebase_num, probe.timebase_den):
        raise _refuse("AUTHORITATIVE_REFINEMENT_TIMEBASE_MISMATCH")
    return evidence_class, {"num": measured_tb["num"], "den": measured_tb["den"]}
