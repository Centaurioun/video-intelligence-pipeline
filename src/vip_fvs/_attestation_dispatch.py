"""Attestation digest validation and engine query dispatch helpers."""
from __future__ import annotations

from dataclasses import dataclass
import inspect
from pathlib import Path
import re
from typing import Sequence

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class EngineQueryRequest:
    root_path: Path
    spec: object
    texts: Sequence[str]
    text_embedder: object
    top_k: int
    expected_attestation_sha256: str | None = None


def validate_expected_attestation_sha256(expected_attestation_sha256: object) -> None:
    """Validate optional 64-char lowercase hex attestation digest."""
    if expected_attestation_sha256 is None:
        return
    if not isinstance(expected_attestation_sha256, str):
        raise ValueError("ATTESTATION_DIGEST_INVALID")
    if _SHA256_RE.fullmatch(expected_attestation_sha256) is None:
        raise ValueError("ATTESTATION_DIGEST_INVALID")


def _is_keyword_parameter(param: inspect.Parameter | None) -> bool:
    if param is None:
        return False
    return param.kind in (
        inspect.Parameter.POSITIONAL_OR_KEYWORD,
        inspect.Parameter.KEYWORD_ONLY,
    )


def supports_expected_attestation_kwarg(fn: object) -> bool:
    """Return True iff ``fn`` accepts ``expected_attestation_sha256`` by keyword."""
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return False
    if _is_keyword_parameter(sig.parameters.get("expected_attestation_sha256")):
        return True
    return any(p.kind is inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())


def invoke_engine_query(
    query_fn: object,
    request: EngineQueryRequest,
) -> dict[str, Sequence[object]]:
    """Invoke an engine query callable, failing closed on unsupported attestation."""
    digest = request.expected_attestation_sha256
    if digest is None:
        return query_fn(  # type: ignore[operator]
            request.root_path,
            request.spec,
            request.texts,
            request.text_embedder,
            top_k=request.top_k,
        )
    if not supports_expected_attestation_kwarg(query_fn):
        raise ValueError("ENGINE_ATTESTATION_UNSUPPORTED")
    return query_fn(  # type: ignore[operator]
        request.root_path,
        request.spec,
        request.texts,
        request.text_embedder,
        top_k=request.top_k,
        expected_attestation_sha256=digest,
    )


def invoke_multi_location_query(
    engine: object,
    request: EngineQueryRequest,
) -> dict[str, Sequence[object]]:
    """Dispatch to ``engine.query_multi_locations`` when present, else ``engine.query``."""
    query_multi = getattr(engine, "query_multi_locations", None)
    target_query = query_multi if callable(query_multi) else engine.query  # type: ignore[attr-defined]
    return invoke_engine_query(target_query, request)
