"""Root-H owner-witness validation and bundled RFC 8785 implementation.

The RFC 8785 canonicalization implementation below is copied from Trail of
Bits' ``rfc8785.py`` at commit
``7e2d42399207b8ea760242974c5f21bb6d3606fa`` (Apache-2.0; Copyright 2020
Trail of Bits, Inc.). This file contains local changes: the original
implementation is embedded for deterministic availability, and this module
adds strict parsing, trust-state checks, and Root-H witness validation. The
full Apache-2.0 license text is retained below. No upstream NOTICE file was
present at the pinned source revision.

This module is not a public API and is not considered stable.
"""

from __future__ import annotations

import math
import re
import typing
from io import BytesIO

_Scalar = typing.Union[bool, int, str, float, None]

_Value = typing.Union[
    _Scalar,
    typing.Sequence["_Value"],
    typing.Tuple["_Value"],
    typing.Mapping[str, "_Value"],
]

# The "safe integer" range, per RFC 8785 Appendix B, Note 1. This is slightly
# stricter than RFC 8785 3.1's JSON number data requirement, which states that
# numbers MUST be expressible as IEEE 754 double-precision values.
#
# For integers equal or greater than 2**53, only some are exactly representable
# by IEEE 754 double-precision values. Instead of allowing them (which is what
# section 3.1 implies), we follow Appendix B Note 1, which suggests supporting
# only the range of integers which is exactly representable.
_INT_MAX = 2**53 - 1
_INT_MIN = -(2**53) + 1

# These are adapted from Andrew Rundgren's reference implementation,
# which is licensed under the Apache License, version 2.0.
# See: <https://github.com/cyberphone/json-canonicalization/blob/ba74d44ecf5/python3/src/org/webpki/json/Canonicalize.py>
# See: <https://github.com/cyberphone/json-canonicalization/blob/ba74d44ecf5/python3/src/org/webpki/json/LICENSE>
_ESCAPE = re.compile(r'[\x00-\x1f\\"\b\f\n\r\t]')
_ESCAPE_DCT = {
    "\\": "\\\\",
    '"': '\\"',
    "\b": "\\b",
    "\f": "\\f",
    "\n": "\\n",
    "\r": "\\r",
    "\t": "\\t",
}
for i in range(0x20):
    _ESCAPE_DCT.setdefault(chr(i), f"\\u{i:04x}")


class CanonicalizationError(ValueError):
    """
    The base error for all errors during canonicalization.
    """

    pass


class IntegerDomainError(CanonicalizationError):
    """
    The given integer lies outside the "safe integer" range of an IEEE 754
    double-precision float, i.e. the range within which every integer and its
    neighbors are exactly representable.

    This is the interoperability range recommended by RFC 8785, Appendix B,
    Note 1, and is marginally stricter than the IEEE 754 double precision
    representability that RFC 8785 3.1 requires.
    """

    def __init__(self, n: int) -> None:
        """
        Initialize an `IntegerDomainError`.
        """
        super().__init__(f"{n} exceeds safe integer domain for JSON floats")


class FloatDomainError(CanonicalizationError):
    """
    The given float cannot be represented in JCS, typically because it's
    infinite, NaN, or an invalid representation.
    """

    def __init__(self, f: float) -> None:
        """
        Initialize an `FloatDomainError`.
        """

        super().__init__(f"{f} is not representable in JCS")


def _serialize_str(s: str, sink: typing.IO[bytes]) -> None:
    """
    Serialize a string as a JSON string, per RFC 8785 3.2.2.2.
    """

    def _replace(match: re.Match) -> str:
        return _ESCAPE_DCT[match.group(0)]

    sink.write(b'"')
    try:
        # Encoding to UTF-8 means that we'll reject surrogates and other
        # non-UTF-8-isms.
        sink.write(_ESCAPE.sub(_replace, s).encode("utf-8"))
    except UnicodeEncodeError as e:
        raise CanonicalizationError("input contains non-UTF-8 codepoints") from e
    sink.write(b'"')


def _serialize_float(f: float, sink: typing.IO[bytes]) -> None:
    """
    Serialize a floating point number to a stable string format, as
    defined in ECMA 262 7.1.12.1 and amended by RFC 8785 3.2.2.3.
    """

    # NaN and infinite forms are prohibited.
    if math.isnan(f) or math.isinf(f):
        raise FloatDomainError(f)

    # Python does not distinguish between +0 and -0.
    if f == 0:
        sink.write(b"0")
        return

    # Negatives get serialized by prepending the sign marker and serializing
    # the positive form.
    if f < 0:
        sink.write(b"-")
        _serialize_float(-f, sink)
        return

    # The remainder of this implementation is adapted from
    # Andrew Rundgren's reference implementation.

    # Now we should only have valid non-zero values
    stringified = str(f)

    exponent_str = ""
    exponent_value = 0
    q = stringified.find("e")
    if q > 0:
        # Grab the exponent and remove it from the number
        exponent_str = stringified[q:]
        if exponent_str[2:3] == "0":
            # Suppress leading zero on exponents
            exponent_str = exponent_str[:2] + exponent_str[3:]
        stringified = stringified[0:q]
        exponent_value = int(exponent_str[1:])

    # Split number in first + dot + last
    first = stringified
    dot = ""
    last = ""
    q = stringified.find(".")
    if q > 0:
        dot = "."
        first = stringified[:q]
        last = stringified[q + 1 :]

    # Now the string is split into: first + dot + last + exponent_str
    if last == "0":
        # Always remove trailing .0
        dot = ""
        last = ""

    if exponent_value > 0 and exponent_value < 21:
        # Integers are shown as is with up to 21 digits
        first += last
        last = ""
        dot = ""
        exponent_str = ""
        q = exponent_value - len(first)
        while q >= 0:
            q -= 1
            first += "0"
    elif exponent_value < 0 and exponent_value > -7:
        # Small numbers are shown as 0.etc with e-6 as lower limit
        last = first + last
        first = "0"
        dot = "."
        exponent_str = ""
        q = exponent_value
        while q < -1:
            q += 1
            last = "0" + last

    sink.write(f"{first}{dot}{last}{exponent_str}".encode())


def dumps(obj: _Value) -> bytes:
    """
    Perform JCS serialization of `obj`, returning the canonical serialization
    as `bytes`.
    """
    # TODO: Optimize this?
    sink = BytesIO()
    dump(obj, sink)
    return sink.getvalue()


def dump(obj: _Value, sink: typing.IO[bytes]) -> None:
    """
    Perform JCS serialization of `obj` into `sink`.
    """

    if obj is None:
        sink.write(b"null")
    elif isinstance(obj, bool):
        obj = bool(obj)
        if obj is True:
            sink.write(b"true")
        else:
            sink.write(b"false")
    elif isinstance(obj, int):
        obj = int(obj)
        if obj < _INT_MIN or obj > _INT_MAX:
            raise IntegerDomainError(obj)
        sink.write(str(obj).encode("utf-8"))
    elif isinstance(obj, str):
        # NOTE: We don't coerce with `str(...)`` here, since that will do
        # the wrong thing for `(str, Enum)` subtypes where `__str__` is
        # `Enum.__str__`.
        _serialize_str(obj, sink)
    elif isinstance(obj, float):
        obj = float(obj)
        _serialize_float(obj, sink)
    elif isinstance(obj, (list, tuple)):
        obj = list(obj)
        if not obj:
            # Optimization for empty lists.
            sink.write(b"[]")
            return

        sink.write(b"[")
        for idx, elem in enumerate(obj):
            if idx > 0:
                sink.write(b",")
            dump(elem, sink)
        sink.write(b"]")
    elif isinstance(obj, dict):
        obj = dict(obj)
        if not obj:
            # Optimization for empty dicts.
            sink.write(b"{}")
            return

        # RFC 8785 3.2.3: Objects are sorted by key; keys are ordered
        # by their UTF-16 encoding. The spec isn't clear about which endianness,
        # but the examples imply that the big endian encoding is used.
        try:
            obj_sorted = sorted(obj.items(), key=lambda kv: kv[0].encode("utf-16be"))
        except AttributeError:
            # Failing to call `encode()` indicates that a key isn't a string.
            raise CanonicalizationError("object keys must be strings")

        sink.write(b"{")
        for idx, (key, value) in enumerate(obj_sorted):
            if idx > 0:
                sink.write(b",")

            _serialize_str(key, sink)
            sink.write(b":")
            dump(value, sink)

        sink.write(b"}")
    else:
        raise CanonicalizationError(f"unsupported type: {type(obj)}")


# SPDX-License-Identifier: Apache-2.0
# Copyright 2020 Trail of Bits, Inc.
# Adapted from trailofbits/rfc8785.py at commit
# 7e2d42399207b8ea760242974c5f21bb6d3606fa. This file has been changed to add
# strict JSON parsing, closed Root-H schemas, and synthetic decision validation.

import base64
import binascii
import datetime as _datetime
import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Mapping
from types import MappingProxyType


class WitnessError(ValueError):
    """Fail-closed Root-H witness validation error."""


_MAX_JSON_BYTES = 1_048_576
_SAFE_INT_MAX = 2**53 - 1
_SAFE_INT_MIN = -_SAFE_INT_MAX
_SHA_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,255}$")
_BRANCH_FORBIDDEN_RE = re.compile(r"[\\\\~^:?*\[\]\x00-\x20\x7f]")
_UTC_RE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
_DECISION_DOMAIN = b"VIP-ROOT-H\x00ACCEPTED-AS-MUTATION-BASE\x00v1\x00"
_CHECKPOINT_DOMAIN = b"VIP-ROOT-H\x00TRUST-CHECKPOINT\x00v1\x00"


def _normalize_unicode(value: str) -> str:
    out = []
    i = 0
    while i < len(value):
        code = ord(value[i])
        if 0xD800 <= code <= 0xDBFF:
            if i + 1 >= len(value):
                raise WitnessError("unpaired high surrogate")
            low = ord(value[i + 1])
            if not 0xDC00 <= low <= 0xDFFF:
                raise WitnessError("unpaired high surrogate")
            out.append(chr(0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00)))
            i += 2
            continue
        if 0xDC00 <= code <= 0xDFFF:
            raise WitnessError("unpaired low surrogate")
        out.append(value[i])
        i += 1
    return "".join(out)


def _pairs_no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        key = _normalize_unicode(key)
        if key in result:
            raise WitnessError("duplicate JSON property")
        result[key] = value
    return result


def _validate_plain_json(value: Any, depth: int = 0) -> None:
    if depth > 64:
        raise WitnessError("JSON nesting limit exceeded")
    kind = type(value)
    if value is None or kind is bool:
        return
    if kind is int:
        if value < _SAFE_INT_MIN or value > _SAFE_INT_MAX:
            raise WitnessError("integer is outside the JCS safe-integer range")
        return
    if kind is float:
        if value != value or value in (float("inf"), float("-inf")):
            raise WitnessError("non-finite JSON number")
        return
    if kind is str:
        _normalize_unicode(value)
        return
    if kind is list:
        for child in value:
            _validate_plain_json(child, depth + 1)
        return
    if kind is dict:
        for key, child in value.items():
            if type(key) is not str:
                raise WitnessError("JSON object property names must be strings")
            _normalize_unicode(key)
            _validate_plain_json(child, depth + 1)
        return
    raise WitnessError("value is not a plain JSON type")


def parse_strict_json(raw: bytes) -> Mapping[str, Any]:
    """Parse bounded JSON and require its original bytes to be canonical JCS."""
    if type(raw) is not bytes or len(raw) > _MAX_JSON_BYTES:
        raise WitnessError("JSON input must be bytes within the size limit")
    try:
        value = json.loads(
            raw.decode("utf-8", "strict"),
            object_pairs_hook=_pairs_no_duplicates,
            parse_constant=lambda token: (_ for _ in ()).throw(
                WitnessError("invalid JSON number token: " + token)),
        )
    except WitnessError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise WitnessError("invalid strict UTF-8 JSON") from exc
    value = _normalize_parsed(value)
    if type(value) is not dict:
        raise WitnessError("JSON root must be an object")
    _validate_plain_json(value)
    if canonical_jcs(value) != raw:
        raise WitnessError("JSON input is not canonical RFC 8785 JCS")
    return value


def _normalize_parsed(value):
    if type(value) is str:
        return _normalize_unicode(value)
    if type(value) is list:
        return [_normalize_parsed(child) for child in value]
    if type(value) is dict:
        return {_normalize_unicode(k): _normalize_parsed(v) for k, v in value.items()}
    return value


def canonical_jcs(value: Mapping[str, Any]) -> bytes:
    """Serialize a plain JSON mapping using RFC 8785 JCS."""
    if type(value) is not dict:
        raise WitnessError("JCS root must be a plain object")
    _validate_plain_json(value)
    try:
        return dumps(value)
    except (CanonicalizationError, UnicodeError, OverflowError, ValueError) as exc:
        raise WitnessError("JCS canonicalization failed") from exc


def _closed_object(value, required, optional=()):
    if type(value) is not dict:
        raise WitnessError("schema object must be a plain JSON object")
    keys = set(value)
    if keys - set(required) - set(optional):
        raise WitnessError("schema object has unknown fields")
    if set(required) - keys:
        raise WitnessError("schema object is missing required fields")


def _identifier(value, label):
    if type(value) is not str or not _ID_RE.fullmatch(value):
        raise WitnessError(label + " is not a valid identifier")
    return value


def _branch(value, label):
    _identifier(value, label)
    if (value.startswith("/") or value.endswith(("/", ".")) or "//" in value
            or ".." in value or "@{" in value or _BRANCH_FORBIDDEN_RE.search(value)
            or any(part.startswith(".") or part.endswith(".lock")
                   for part in value.split("/"))):
        raise WitnessError(label + " is not a canonical Git branch name")
    return value


def _git_sha(value, label):
    if type(value) is not str or not _SHA_RE.fullmatch(value):
        raise WitnessError(label + " is not a canonical Git object SHA")
    return value


def _timestamp(value, label):
    if type(value) is not str or not _UTC_RE.fullmatch(value):
        raise WitnessError(label + " must be an RFC3339 UTC second timestamp")
    try:
        return _datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=_datetime.timezone.utc)
    except ValueError as exc:
        raise WitnessError(label + " is not a valid timestamp") from exc


def _canonical_paths(paths):
    if type(paths) is not list or not paths:
        raise WitnessError("source paths must be a nonempty list")
    if any(type(path) is not str for path in paths):
        raise WitnessError("source paths must be strings")
    for path in paths:
        if (not path or path.startswith("/") or path.endswith("/")
                or "\\" in path or unicodedata.normalize("NFC", path) != path
                or any(ord(char) < 32 or ord(char) == 127 for char in path)
                or any(char in path for char in "*?[]")
                or any(part in ("", ".", "..") for part in path.split("/"))):
            raise WitnessError("source path is noncanonical or wildcarded")
    if paths != sorted(set(paths)):
        raise WitnessError("source paths must be sorted and unique")
    return tuple(paths)


_INTENT_FIELDS = (
    "intent_schema", "intent_id", "portfolio_id", "root_id", "goal_id",
    "branch", "implementation_base_sha", "writer_id", "worktree",
    "candidate_root_id", "candidate_goal_id", "candidate_branch",
    "candidate_commit_sha", "candidate_tree_sha", "source_write_paths",
    "task_scope", "authority_ids", "created_at",
)


def _validate_intent(intent):
    _closed_object(intent, _INTENT_FIELDS)
    if intent["intent_schema"] != "root-h-consumer-intent.v1":
        raise WitnessError("unsupported Consumer Intent schema")
    for field in ("intent_id", "portfolio_id", "root_id", "goal_id", "branch",
                  "writer_id", "candidate_root_id", "candidate_goal_id",
                  "task_scope"):
        _identifier(intent[field], field)
    _branch(intent["branch"], "branch")
    _branch(intent["candidate_branch"], "candidate_branch")
    if type(intent["worktree"]) is not str or not intent["worktree"]:
        raise WitnessError("worktree must be a nonempty exact path")
    for field in ("implementation_base_sha", "candidate_commit_sha", "candidate_tree_sha"):
        _git_sha(intent[field], field)
    _canonical_paths(intent["source_write_paths"])
    authorities = intent["authority_ids"]
    if (type(authorities) is not list or not authorities
            or any(type(item) is not str for item in authorities)
            or authorities != sorted(set(authorities))):
        raise WitnessError("authority_ids must be sorted, unique identifiers")
    for item in authorities:
        _identifier(item, "authority_id")
    _timestamp(intent["created_at"], "created_at")
    return intent


def consumer_intent_digest(intent: Mapping[str, Any]) -> str:
    """Return SHA-256 over the canonical, closed, non-circular Consumer Intent."""
    _validate_intent(intent)
    return hashlib.sha256(canonical_jcs(intent)).hexdigest()


_DECISION_FIELDS = (
    "decision_schema", "decision_id", "decision_sequence", "action", "purpose",
    "consumer_intent_id", "consumer_intent_sha256", "candidate_root_id",
    "candidate_goal_id", "candidate_branch", "candidate_commit_sha",
    "candidate_tree_sha", "consumer_root_id", "consumer_goal_id",
    "consumer_branch", "implementation_base_sha", "writer_id",
    "source_write_paths", "issued_at", "not_before", "expires_at", "key_id",
)
_DECISION_OPTIONAL_FIELDS = ("supersedes_decision_id",)


def _validate_decision(decision):
    _closed_object(decision, _DECISION_FIELDS, _DECISION_OPTIONAL_FIELDS)
    if decision["decision_schema"] != "root-h-owner-decision.v1":
        raise WitnessError("unsupported Owner decision schema")
    if decision["action"] != "ACCEPT" or decision["purpose"] != "ACCEPTED_AS_MUTATION_BASE":
        raise WitnessError("Owner decision does not authorize this purpose")
    if type(decision["decision_sequence"]) is not int or decision["decision_sequence"] < 1:
        raise WitnessError("decision_sequence must be a positive integer")
    for field in ("decision_id", "consumer_intent_id", "candidate_root_id",
                  "candidate_goal_id", "consumer_root_id", "consumer_goal_id",
                  "writer_id", "key_id"):
        _identifier(decision[field], field)
    _branch(decision["candidate_branch"], "candidate_branch")
    _branch(decision["consumer_branch"], "consumer_branch")
    if (type(decision["consumer_intent_sha256"]) is not str
            or not _HEX64_RE.fullmatch(decision["consumer_intent_sha256"])):
        raise WitnessError("consumer_intent_sha256 must be lowercase SHA-256 hex")
    for field in ("candidate_commit_sha", "candidate_tree_sha", "implementation_base_sha"):
        _git_sha(decision[field], field)
    _canonical_paths(decision["source_write_paths"])
    for field in ("issued_at", "not_before", "expires_at"):
        _timestamp(decision[field], field)
    if "supersedes_decision_id" in decision:
        _identifier(decision["supersedes_decision_id"], "supersedes_decision_id")
    return decision


def signed_decision_bytes(decision: Mapping[str, Any]) -> bytes:
    """Build the exact domain-separated Owner signature input."""
    _validate_decision(decision)
    return _DECISION_DOMAIN + canonical_jcs(decision)


def _b64decode(value, label, expected_length=None):
    if type(value) is not str:
        raise WitnessError(label + " must be base64 text")
    try:
        raw = base64.b64decode(value.encode("ascii"), validate=True)
    except (UnicodeEncodeError, binascii.Error, ValueError) as exc:
        raise WitnessError(label + " is invalid base64") from exc
    if base64.b64encode(raw).decode("ascii") != value:
        raise WitnessError(label + " is not canonical base64")
    if expected_length is not None and len(raw) != expected_length:
        raise WitnessError(label + " has incorrect decoded length")
    return raw


def _public_key_id(raw):
    return hashlib.sha256(raw).hexdigest()


def _load_crypto():
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError as exc:
        raise WitnessError("validated Ed25519 backend is unavailable") from exc
    return Ed25519PublicKey, InvalidSignature


def _verify_signature(public_key, signature, message, label):
    public_cls, invalid_signature = _load_crypto()
    try:
        public_cls.from_public_bytes(public_key).verify(signature, message)
    except (invalid_signature, ValueError) as exc:
        raise WitnessError(label + " signature verification failed") from exc


@dataclass(frozen=True)
class TrustedAnchor:
    """Test/API input only; caller construction does not establish trust.

    NOT_PRODUCTION_SAFE: this API accepts an ordinary Python value and its
    ``provisioning_verified`` flag from the caller. Production use requires an
    independently verified OS/provisioning source and verifier integrity
    measurement outside Admin and mutable worktree control.
    """
    root_key_id: str
    root_public_key_b64: str
    max_offline_seconds: int = 86400
    provisioning_verified: bool = False


@dataclass(frozen=True)
class CheckpointFloor:
    """Protected monotonic checkpoint floor supplied by the trusted caller."""
    highest_seen_version: int = 0
    checkpoint_sha256: str | None = None


@dataclass(frozen=True)
class VerifiedTrustState:
    root_key_id: str
    checkpoint_version: int
    checkpoint_sha256: str
    issued_at: _datetime.datetime
    expires_at: _datetime.datetime
    now: _datetime.datetime
    active_keys: Mapping[str, Mapping[str, Any]]
    revoked_key_ids: frozenset[str]
    revoked_decision_ids: frozenset[str]
    authorized_decisions: Mapping[str, str]
    _seal: object = field(default=None, repr=False, compare=False)


@dataclass(frozen=True)
class VerifiedOwnerAcceptance:
    decision_id: str
    decision_sequence: int
    consumer_intent_sha256: str
    candidate_commit_sha: str
    candidate_tree_sha: str
    source_write_paths: tuple[str, ...]
    checkpoint_sha256: str


_TRUST_STATE_SEAL = object()


_CHECKPOINT_FIELDS = (
    "checkpoint_schema", "checkpoint_version", "previous_checkpoint_sha256",
    "issued_at", "expires_at", "active_keys", "revoked_key_ids",
    "revoked_decision_ids", "authorized_decisions",
)
_CHECKPOINT_ENVELOPE_FIELDS = ("format", "root_key_id", "checkpoint", "signature_b64")
_KEY_FIELDS = ("key_id", "public_key_b64", "not_before", "expires_at", "roles")


def _utc_now(now):
    if not isinstance(now, _datetime.datetime) or now.tzinfo is None:
        raise WitnessError("trusted UTC time is required")
    if now.utcoffset() != _datetime.timedelta(0):
        raise WitnessError("trusted time must be UTC")
    return now


def validate_checkpoint(anchor: TrustedAnchor, checkpoint: Mapping[str, Any],
                        rollback_state: CheckpointFloor, now: _datetime.datetime) -> VerifiedTrustState:
    """Verify a checkpoint against caller-provided test/offline inputs.

    NOT_PRODUCTION_SAFE until anchor provenance, clock, and floor are sourced
    from protected independent interfaces. Synthetic trust is not Owner
    authorization.
    """
    if type(anchor) is not TrustedAnchor or not anchor.provisioning_verified:
        raise WitnessError("independent Owner trust anchor is not verified")
    if type(rollback_state) is not CheckpointFloor:
        raise WitnessError("protected checkpoint floor is unavailable")
    now = _utc_now(now)
    _closed_object(checkpoint, _CHECKPOINT_ENVELOPE_FIELDS)
    if checkpoint["format"] != "root-h-signed-checkpoint.v1":
        raise WitnessError("unsupported checkpoint envelope")
    if checkpoint["root_key_id"] != anchor.root_key_id:
        raise WitnessError("checkpoint root key does not match trusted anchor")
    root_public = _b64decode(anchor.root_public_key_b64, "trusted root public key", 32)
    if _public_key_id(root_public) != anchor.root_key_id:
        raise WitnessError("trusted root key fingerprint mismatch")
    body = checkpoint["checkpoint"]
    _closed_object(body, _CHECKPOINT_FIELDS)
    if body["checkpoint_schema"] != "root-h-checkpoint.v1":
        raise WitnessError("unsupported checkpoint schema")
    version = body["checkpoint_version"]
    if type(version) is not int or version < 1:
        raise WitnessError("invalid checkpoint version")
    floor_version = rollback_state.highest_seen_version
    floor_digest = rollback_state.checkpoint_sha256
    if type(floor_version) is not int or floor_version < 0:
        raise WitnessError("invalid protected checkpoint floor")
    if floor_version == 0:
        if floor_digest is not None or version != 1 or body["previous_checkpoint_sha256"] is not None:
            raise WitnessError("initial checkpoint does not match empty floor")
    else:
        if (not _HEX64_RE.fullmatch(floor_digest or "") or version != floor_version + 1
                or body["previous_checkpoint_sha256"] != floor_digest):
            raise WitnessError("checkpoint rollback, gap, or chain mismatch")
    issued = _timestamp(body["issued_at"], "checkpoint issued_at")
    expires = _timestamp(body["expires_at"], "checkpoint expires_at")
    if not issued <= now < expires:
        raise WitnessError("checkpoint is not currently valid")
    if (type(anchor.max_offline_seconds) is not int or anchor.max_offline_seconds <= 0
            or (expires - issued).total_seconds() > anchor.max_offline_seconds):
        raise WitnessError("checkpoint exceeds trusted offline freshness policy")
    signature = _b64decode(checkpoint["signature_b64"], "checkpoint signature", 64)
    _verify_signature(root_public, signature, _CHECKPOINT_DOMAIN + canonical_jcs(body), "checkpoint")
    keys = body["active_keys"]
    if type(keys) is not list:
        raise WitnessError("active_keys must be a list")
    active = {}
    for entry in keys:
        _closed_object(entry, _KEY_FIELDS)
        key_id = _identifier(entry["key_id"], "key_id")
        public = _b64decode(entry["public_key_b64"], "Owner public key", 32)
        if _public_key_id(public) != key_id or key_id in active:
            raise WitnessError("Owner public key identity is invalid or duplicated")
        not_before = _timestamp(entry["not_before"], "key not_before")
        key_expires = _timestamp(entry["expires_at"], "key expires_at")
        roles = entry["roles"]
        if (type(roles) is not list or not roles or any(type(role) is not str for role in roles)
                or roles != sorted(set(roles)) or not_before >= key_expires):
            raise WitnessError("Owner key roles or validity interval are invalid")
        active[key_id] = {"public_key": public, "not_before": not_before,
                          "expires_at": key_expires, "roles": tuple(roles)}
    revoked_keys = body["revoked_key_ids"]
    revoked_decisions = body["revoked_decision_ids"]
    if (type(revoked_keys) is not list or any(type(x) is not str for x in revoked_keys)
            or revoked_keys != sorted(set(revoked_keys))):
        raise WitnessError("revoked_key_ids must be sorted and unique")
    if (type(revoked_decisions) is not list or any(type(x) is not str for x in revoked_decisions)
            or revoked_decisions != sorted(set(revoked_decisions))):
        raise WitnessError("revoked_decision_ids must be sorted and unique")
    authorized = body["authorized_decisions"]
    if type(authorized) is not dict:
        raise WitnessError("authorized_decisions must be an object")
    for decision_id, digest in authorized.items():
        _identifier(decision_id, "authorized decision id")
        if type(digest) is not str or not _HEX64_RE.fullmatch(digest):
            raise WitnessError("authorized decision digest must be lowercase SHA-256")
    digest = hashlib.sha256(canonical_jcs(checkpoint)).hexdigest()
    immutable_active = MappingProxyType({
        key_id: MappingProxyType(dict(entry)) for key_id, entry in active.items()
    })
    return VerifiedTrustState(anchor.root_key_id, version, digest, issued, expires, now,
                              immutable_active, frozenset(revoked_keys),
                              frozenset(revoked_decisions), MappingProxyType(dict(authorized)),
                              _TRUST_STATE_SEAL)


def _decision_record_digest(decision, signature):
    return hashlib.sha256(_DECISION_DOMAIN + canonical_jcs(decision) + signature).hexdigest()


def verify_owner_decision(trust_state: VerifiedTrustState,
                          consumer_intent: Mapping[str, Any],
                          decision_envelope: Mapping[str, Any],
                          requested: Mapping[str, Any]) -> VerifiedOwnerAcceptance:
    """Verify signed Owner acceptance against a previously trusted checkpoint."""
    if (type(trust_state) is not VerifiedTrustState
            or trust_state._seal is not _TRUST_STATE_SEAL):
        raise WitnessError("verified trust state is required")
    _validate_intent(consumer_intent)
    _closed_object(decision_envelope, ("format", "key_id", "decision", "signature_b64"))
    if decision_envelope["format"] != "vip-owner-ed25519-v1":
        raise WitnessError("unsupported Owner decision envelope")
    decision = decision_envelope["decision"]
    _validate_decision(decision)
    key_id = decision_envelope["key_id"]
    if key_id != decision["key_id"] or key_id in trust_state.revoked_key_ids:
        raise WitnessError("Owner key is mismatched or revoked")
    key = trust_state.active_keys.get(key_id)
    if key is None or "ACCEPTED_AS_MUTATION_BASE" not in key["roles"]:
        raise WitnessError("Owner key is not active for this role")
    signature = _b64decode(decision_envelope["signature_b64"], "Owner signature", 64)
    payload = signed_decision_bytes(decision)
    _verify_signature(key["public_key"], signature, payload, "Owner decision")
    if _decision_record_digest(decision, signature) != trust_state.authorized_decisions.get(
            decision["decision_id"]):
        raise WitnessError("Owner decision is absent from or differs from trusted checkpoint")
    now = trust_state.now
    issued = _timestamp(decision["issued_at"], "decision issued_at")
    not_before = _timestamp(decision["not_before"], "decision not_before")
    expires = _timestamp(decision["expires_at"], "decision expires_at")
    if (decision["decision_id"] in trust_state.revoked_decision_ids
            or not issued <= not_before < expires or not issued <= now < expires
            or not_before > now or issued > now
            or issued < key["not_before"] or expires > key["expires_at"]
            or expires > trust_state.expires_at):
        raise WitnessError("Owner decision is revoked or outside its validity interval")
    intent_digest = consumer_intent_digest(consumer_intent)
    if (decision["consumer_intent_id"] != consumer_intent["intent_id"]
            or decision["consumer_intent_sha256"] != intent_digest):
        raise WitnessError("Owner decision does not bind this Consumer Intent")
    bindings = {
        "candidate_root_id": consumer_intent["candidate_root_id"],
        "candidate_goal_id": consumer_intent["candidate_goal_id"],
        "candidate_branch": consumer_intent["candidate_branch"],
        "candidate_commit_sha": consumer_intent["candidate_commit_sha"],
        "candidate_tree_sha": consumer_intent["candidate_tree_sha"],
        "consumer_root_id": consumer_intent["root_id"],
        "consumer_goal_id": consumer_intent["goal_id"],
        "consumer_branch": consumer_intent["branch"],
        "implementation_base_sha": consumer_intent["implementation_base_sha"],
        "writer_id": consumer_intent["writer_id"],
        "source_write_paths": consumer_intent["source_write_paths"],
    }
    if any(decision[field] != value for field, value in bindings.items()):
        raise WitnessError("Owner decision scope differs from Consumer Intent")
    _closed_object(requested, tuple(bindings))
    if any(requested[field] != value for field, value in bindings.items()):
        raise WitnessError("requested consumer scope differs from signed decision")
    return VerifiedOwnerAcceptance(decision["decision_id"], decision["decision_sequence"],
                                   intent_digest, decision["candidate_commit_sha"],
                                   decision["candidate_tree_sha"],
                                   tuple(decision["source_write_paths"]),
                                   trust_state.checkpoint_sha256)


def validate_live_owner_decision_witness(trust_state, consumer_intent,
                                         decision_envelope, requested):
    """Production resolver boundary; deny until external trust is provisioned.

    The helper API can construct a sealed state from caller-provided synthetic
    anchor, clock and checkpoint-floor values. Those values are useful for
    cryptographic tests, but cannot establish operational Owner authority.
    This boundary therefore remains closed until independently provisioned
    anchor, protected time/floor and verifier-integrity interfaces exist.
    """
    raise WitnessError(
        "independent Owner trust anchor and verifier integrity unavailable; "
        "independent Owner issuer authentication is unavailable")


_APACHE_2_LICENSE = '\n                                 Apache License\n                           Version 2.0, January 2004\n                        http://www.apache.org/licenses/\n\n   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION\n\n   1. Definitions.\n\n      "License" shall mean the terms and conditions for use, reproduction,\n      and distribution as defined by Sections 1 through 9 of this document.\n\n      "Licensor" shall mean the copyright owner or entity authorized by\n      the copyright owner that is granting the License.\n\n      "Legal Entity" shall mean the union of the acting entity and all\n      other entities that control, are controlled by, or are under common\n      control with that entity. For the purposes of this definition,\n      "control" means (i) the power, direct or indirect, to cause the\n      direction or management of such entity, whether by contract or\n      otherwise, or (ii) ownership of fifty percent (50%) or more of the\n      outstanding shares, or (iii) beneficial ownership of such entity.\n\n      "You" (or "Your") shall mean an individual or Legal Entity\n      exercising permissions granted by this License.\n\n      "Source" form shall mean the preferred form for making modifications,\n      including but not limited to software source code, documentation\n      source, and configuration files.\n\n      "Object" form shall mean any form resulting from mechanical\n      transformation or translation of a Source form, including but\n      not limited to compiled object code, generated documentation,\n      and conversions to other media types.\n\n      "Work" shall mean the work of authorship, whether in Source or\n      Object form, made available under the License, as indicated by a\n      copyright notice that is included in or attached to the work\n      (an example is provided in the Appendix below).\n\n      "Derivative Works" shall mean any work, whether in Source or Object\n      form, that is based on (or derived from) the Work and for which the\n      editorial revisions, annotations, elaborations, or other modifications\n      represent, as a whole, an original work of authorship. For the purposes\n      of this License, Derivative Works shall not include works that remain\n      separable from, or merely link (or bind by name) to the interfaces of,\n      the Work and Derivative Works thereof.\n\n      "Contribution" shall mean any work of authorship, including\n      the original version of the Work and any modifications or additions\n      to that Work or Derivative Works thereof, that is intentionally\n      submitted to Licensor for inclusion in the Work by the copyright owner\n      or by an individual or Legal Entity authorized to submit on behalf of\n      the copyright owner. For the purposes of this definition, "submitted"\n      means any form of electronic, verbal, or written communication sent\n      to the Licensor or its representatives, including but not limited to\n      communication on electronic mailing lists, source code control systems,\n      and issue tracking systems that are managed by, or on behalf of, the\n      Licensor for the purpose of discussing and improving the Work, but\n      excluding communication that is conspicuously marked or otherwise\n      designated in writing by the copyright owner as "Not a Contribution."\n\n      "Contributor" shall mean Licensor and any individual or Legal Entity\n      on behalf of whom a Contribution has been received by Licensor and\n      subsequently incorporated within the Work.\n\n   2. Grant of Copyright License. Subject to the terms and conditions of\n      this License, each Contributor hereby grants to You a perpetual,\n      worldwide, non-exclusive, no-charge, royalty-free, irrevocable\n      copyright license to reproduce, prepare Derivative Works of,\n      publicly display, publicly perform, sublicense, and distribute the\n      Work and such Derivative Works in Source or Object form.\n\n   3. Grant of Patent License. Subject to the terms and conditions of\n      this License, each Contributor hereby grants to You a perpetual,\n      worldwide, non-exclusive, no-charge, royalty-free, irrevocable\n      (except as stated in this section) patent license to make, have made,\n      use, offer to sell, sell, import, and otherwise transfer the Work,\n      where such license applies only to those patent claims licensable\n      by such Contributor that are necessarily infringed by their\n      Contribution(s) alone or by combination of their Contribution(s)\n      with the Work to which such Contribution(s) was submitted. If You\n      institute patent litigation against any entity (including a\n      cross-claim or counterclaim in a lawsuit) alleging that the Work\n      or a Contribution incorporated within the Work constitutes direct\n      or contributory patent infringement, then any patent licenses\n      granted to You under this License for that Work shall terminate\n      as of the date such litigation is filed.\n\n   4. Redistribution. You may reproduce and distribute copies of the\n      Work or Derivative Works thereof in any medium, with or without\n      modifications, and in Source or Object form, provided that You\n      meet the following conditions:\n\n      (a) You must give any other recipients of the Work or\n          Derivative Works a copy of this License; and\n\n      (b) You must cause any modified files to carry prominent notices\n          stating that You changed the files; and\n\n      (c) You must retain, in the Source form of any Derivative Works\n          that You distribute, all copyright, patent, trademark, and\n          attribution notices from the Source form of the Work,\n          excluding those notices that do not pertain to any part of\n          the Derivative Works; and\n\n      (d) If the Work includes a "NOTICE" text file as part of its\n          distribution, then any Derivative Works that You distribute must\n          include a readable copy of the attribution notices contained\n          within such NOTICE file, excluding those notices that do not\n          pertain to any part of the Derivative Works, in at least one\n          of the following places: within a NOTICE text file distributed\n          as part of the Derivative Works; within the Source form or\n          documentation, if provided along with the Derivative Works; or,\n          within a display generated by the Derivative Works, if and\n          wherever such third-party notices normally appear. The contents\n          of the NOTICE file are for informational purposes only and\n          do not modify the License. You may add Your own attribution\n          notices within Derivative Works that You distribute, alongside\n          or as an addendum to the NOTICE text from the Work, provided\n          that such additional attribution notices cannot be construed\n          as modifying the License.\n\n      You may add Your own copyright statement to Your modifications and\n      may provide additional or different license terms and conditions\n      for use, reproduction, or distribution of Your modifications, or\n      for any such Derivative Works as a whole, provided Your use,\n      reproduction, and distribution of the Work otherwise complies with\n      the conditions stated in this License.\n\n   5. Submission of Contributions. Unless You explicitly state otherwise,\n      any Contribution intentionally submitted for inclusion in the Work\n      by You to the Licensor shall be under the terms and conditions of\n      this License, without any additional terms or conditions.\n      Notwithstanding the above, nothing herein shall supersede or modify\n      the terms of any separate license agreement you may have executed\n      with Licensor regarding such Contributions.\n\n   6. Trademarks. This License does not grant permission to use the trade\n      names, trademarks, service marks, or product names of the Licensor,\n      except as required for reasonable and customary use in describing the\n      origin of the Work and reproducing the content of the NOTICE file.\n\n   7. Disclaimer of Warranty. Unless required by applicable law or\n      agreed to in writing, Licensor provides the Work (and each\n      Contributor provides its Contributions) on an "AS IS" BASIS,\n      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or\n      implied, including, without limitation, any warranties or conditions\n      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A\n      PARTICULAR PURPOSE. You are solely responsible for determining the\n      appropriateness of using or redistributing the Work and assume any\n      risks associated with Your exercise of permissions under this License.\n\n   8. Limitation of Liability. In no event and under no legal theory,\n      whether in tort (including negligence), contract, or otherwise,\n      unless required by applicable law (such as deliberate and grossly\n      negligent acts) or agreed to in writing, shall any Contributor be\n      liable to You for damages, including any direct, indirect, special,\n      incidental, or consequential damages of any character arising as a\n      result of this License or out of the use or inability to use the\n      Work (including but not limited to damages for loss of goodwill,\n      work stoppage, computer failure or malfunction, or any and all\n      other commercial damages or losses), even if such Contributor\n      has been advised of the possibility of such damages.\n\n   9. Accepting Warranty or Additional Liability. While redistributing\n      the Work or Derivative Works thereof, You may choose to offer,\n      and charge a fee for, acceptance of support, warranty, indemnity,\n      or other liability obligations and/or rights consistent with this\n      License. However, in accepting such obligations, You may act only\n      on Your own behalf and on Your sole responsibility, not on behalf\n      of any other Contributor, and only if You agree to indemnify,\n      defend, and hold each Contributor harmless for any liability\n      incurred by, or claims asserted against, such Contributor by reason\n      of your accepting any such warranty or additional liability.\n\n   END OF TERMS AND CONDITIONS\n'
