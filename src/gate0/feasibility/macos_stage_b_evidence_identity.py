"""Shared leaf module for Gate-0 Stage-B AuthorityTuple and generation identity."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
import struct
from typing import NoReturn


@dataclass(frozen=True)
class AuthorityTuple:
    """Frozen authority inputs governing one Stage-B Evidence DAG generation."""

    base_controller_commit: str
    applicable_spec_blob: str
    applicable_plan_blob: str
    design_record_blob: str
    generation_ordinal: int


# Imported after AuthorityTuple so constants.py can re-export AuthorityTuple
# without circular import failure regardless of import order.
from gate0.feasibility.macos_stage_b_evidence_constants import (  # noqa: E402
    EvidenceDagError,
    EvidenceFailureCode,
)

_HEX40 = re.compile(r"[0-9a-f]{40}\Z")
_GENERATION_IDENTITY_DOMAIN_V1 = b"G0_GENERATION_IDENTITY_V1\0"
_MAX_U16 = 0xFFFF
_MAX_U64 = 0xFFFFFFFFFFFFFFFF


def _fail(detail: str) -> NoReturn:
    raise EvidenceDagError(EvidenceFailureCode.GENERATION_IDENTITY_COLLISION, detail)


def _sha256_generation_identity_payload(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _encode_object_id(value: object) -> bytes:
    if not isinstance(value, str) or not _HEX40.fullmatch(value):
        _fail("invalid generation authority object id")
    raw = value.encode("ascii")
    if len(raw) > _MAX_U16:
        _fail("generation authority identity exceeds u16 length")
    return raw


def _validate_ordinal(ordinal: object) -> int:
    if type(ordinal) is not int or not 1 <= ordinal <= _MAX_U64:
        _fail("invalid generation ordinal")
    return ordinal


def derive_generation_identity(authority: AuthorityTuple) -> str:
    """Derive the Rev-18 §8.1 G0_GENERATION_IDENTITY_V1 binary SHA-256 digest."""
    if type(authority) is not AuthorityTuple:
        _fail("invalid generation authority")
    encoded_ids = (
        _encode_object_id(authority.base_controller_commit),
        _encode_object_id(authority.applicable_spec_blob),
        _encode_object_id(authority.applicable_plan_blob),
    )
    ordinal = _validate_ordinal(authority.generation_ordinal)
    payload = bytearray(_GENERATION_IDENTITY_DOMAIN_V1)
    for raw in encoded_ids:
        payload.extend(struct.pack(">H", len(raw)))
        payload.extend(raw)
    payload.extend(struct.pack(">Q", ordinal))
    return _sha256_generation_identity_payload(bytes(payload))
