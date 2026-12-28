"""Attestation digest validation and engine query dispatch helpers.

Signature inspection checks call compatibility only (an explicit
``expected_attestation_sha256`` keyword parameter or ``**kwargs``). Actual
cryptographic enforcement of canonical lowercase SHA-256 is performed by
``PersistentLocalSemanticIndexEngine`` via
``persistent_local_index.generation_provenance.verify_generation_attestation``
before encoding, scoring, or delivering candidates. Because ``engine`` is an
explicit injection boundary, an arbitrary injected engine that accepts the
keyword or ``**kwargs`` may ignore it; enforcing verification across untrusted
arbitrary engines requires a broader trust architecture outside this module.
"""
from __future__ import annotations

from dataclasses import dataclass
import inspect
from pathlib import Path
import re
from typing import Sequence

_SHA256_RE = re.compile(r"\A[0-9a-f]{64}\Z")


@dataclass(frozen=True)
class EngineQueryRequest:
    root_path: Path
    spec: object
    texts: Sequence[str]
    text_embedder: object
    top_k: int
    expected_attestation_sha256: str | None = None


@dataclass(frozen=True)
class EngineIndexRequest:
    input_path: Path
    index_root: Path
    spec: object
    image_embedder: object
    expected_source_sha256: str | None = None
    expected_stream_index: int | None = None


def _validate_optional_sha256(digest: object, error_code: str) -> None:
    if digest is None:
        return
    if not isinstance(digest, str) or _SHA256_RE.fullmatch(digest) is None:
        raise ValueError(error_code)


def validate_expected_attestation_sha256(expected_attestation_sha256: object) -> None:
    """Validate optional canonical 64-char lowercase hex attestation digest."""
    _validate_optional_sha256(expected_attestation_sha256, "ATTESTATION_DIGEST_INVALID")


def validate_expected_source_sha256(expected_source_sha256: object) -> None:
    """Validate optional canonical 64-char lowercase hex source digest."""
    _validate_optional_sha256(expected_source_sha256, "SOURCE_DIGEST_INVALID")


def verify_expected_source_sha256(
    observed_sha256: str, expected_source_sha256: str | None
) -> None:
    """Fail closed when a pinned expected source digest does not match."""
    if expected_source_sha256 is not None and observed_sha256 != expected_source_sha256:
        raise ValueError("SOURCE_DIGEST_MISMATCH")


def check_indexed_disposition(indexed: object) -> str:
    """Validate non-empty string disposition returned by an indexing engine."""
    disposition = getattr(indexed, "disposition", None)
    if not isinstance(disposition, str) or not disposition:
        raise ValueError("ENGINE_DISPOSITION_MISSING")
    return disposition


def check_indexed_digest_and_path(
    indexed: object,
    expected_sha256: str,
    expected_path: Path,
    *,
    opted_in: bool,
) -> str | None:
    """Verify post-index digest and path; return refusal error code on non-opt-in mismatch."""
    if getattr(indexed, "source_sha256", None) != expected_sha256:
        if opted_in:
            raise ValueError("SOURCE_DIGEST_MISMATCH_AFTER_INDEX")
        return "SOURCE_DIGEST_MISMATCH_AFTER_INDEX"
    source_path = getattr(indexed, "path", str(expected_path))
    if str(source_path) != str(expected_path):
        raise ValueError("ENGINE_SOURCE_PATH_MISMATCH")
    return None


def _is_keyword_parameter(param: inspect.Parameter | None) -> bool:
    if param is None:
        return False
    return param.kind in (
        inspect.Parameter.POSITIONAL_OR_KEYWORD,
        inspect.Parameter.KEYWORD_ONLY,
    )


def _supports_keyword_arg(fn: object, name: str) -> bool:
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return False
    if _is_keyword_parameter(sig.parameters.get(name)):
        return True
    return any(p.kind is inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())


def supports_expected_attestation_kwarg(fn: object) -> bool:
    """Return True iff ``fn`` accepts ``expected_attestation_sha256`` by keyword.

    Proves call compatibility only (explicit keyword or ``**kwargs``), not
    that an arbitrary injected engine enforces the digest.
    """
    return _supports_keyword_arg(fn, "expected_attestation_sha256")


def supports_expected_source_kwarg(fn: object) -> bool:
    """Return True iff ``fn`` accepts ``expected_source_sha256`` by keyword."""
    return _supports_keyword_arg(fn, "expected_source_sha256")


def invoke_engine_index_source(
    index_fn: object,
    request: EngineIndexRequest,
) -> object:
    """Invoke an engine index_source callable, failing closed when pinning is unsupported."""
    digest = request.expected_source_sha256
    if digest is None:
        return index_fn(  # type: ignore[operator]
            request.input_path,
            request.index_root,
            request.spec,
            request.image_embedder,
        )
    validate_expected_source_sha256(digest)
    if not supports_expected_source_kwarg(index_fn):
        raise ValueError("ENGINE_SOURCE_DIGEST_UNSUPPORTED")
    kwargs: dict[str, object] = {"expected_source_sha256": digest}
    if (
        request.expected_stream_index is not None
        and _supports_keyword_arg(index_fn, "expected_stream_index")
    ):
        kwargs["expected_stream_index"] = request.expected_stream_index
    return index_fn(  # type: ignore[operator]
        request.input_path,
        request.index_root,
        request.spec,
        request.image_embedder,
        **kwargs,
    )


def invoke_engine_query(
    query_fn: object,
    request: EngineQueryRequest,
) -> dict[str, Sequence[object]]:
    """Invoke an engine query callable, failing closed without digest-less retry."""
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
