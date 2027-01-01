"""Fail-closed adapter to the separately deployed macOS authority helper."""
from __future__ import annotations

from dataclasses import dataclass
import base64
import re

from .macos_protocol import NativeAuthorityError, NativeErrorCode, decode_response, encode_request
from .macos_runtime import HelperIdentity, HelperRuntime, invoke_helper, resolve_helper, timeout_for_operation
from .signature_check import SignatureVerifier


MAX_MESSAGE_BYTES = 65_536
MAX_PUBLIC_KEY_BYTES = 65
MAX_SIGNATURE_BYTES = 72
_ALGORITHM = "ECDSA_P256_SHA256"
_GRANT_SIGNING_DOMAIN = b"VIP-SOURCE-AUTHORITY-GRANT/v1\x00"
_UNSAFE_TERMINAL_CODEPOINTS = frozenset({
    0x061C,
    0x200E,
    0x200F,
    0x2028,
    0x2029,
    *range(0x202A, 0x202F),
    *range(0x2066, 0x206A),
})


@dataclass(frozen=True)
class EnrolledPublicKey:
    key_reference: str
    public_key: bytes
    fingerprint: str


class MacOSSignatureVerifier:
    """P-256 verifier whose helper must satisfy its pinned deployment signer profile."""

    def __init__(self, runtime: HelperRuntime) -> None:
        self.runtime = runtime

    def verify(self, public_key: bytes, message: bytes, signature: bytes) -> bool:
        if not _valid_verification_input(public_key, message, signature):
            raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "native verification input is malformed or too large")
        response = self._call(
            "verify",
            {
                "algorithm": _ALGORITHM,
                "message": _b64(message),
                "public_key": _b64(public_key),
                "public_key_encoding": "X963",
                "signature": _b64(signature),
                "signature_encoding": "X962_DER",
            },
            {"version", "ok", "valid"},
        )
        if type(response["valid"]) is not bool:
            raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper response values are invalid")
        return response["valid"]

    def capabilities(self) -> dict[str, object]:
        response = self._call("capabilities", {}, {"version", "ok", "macos_supported", "secure_enclave_host_candidate", "user_presence_capability", "secure_enclave_signing"})
        if any(type(response[name]) is not bool for name in ("macos_supported", "secure_enclave_host_candidate", "user_presence_capability")) or response["secure_enclave_signing"] != "NOT_OBSERVED":
            raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native capability response is invalid")
        return response

    def public_key(self, key_reference: str) -> bytes:
        response = self._call("public-key", {"key_ref": _key_reference(key_reference)}, {"version", "ok", "algorithm", "key_ref", "public_key_encoding", "public_key", "fingerprint"})
        return _public_key_from_response(response, key_reference)

    def sign(self, message: bytes, displayed_grant_summary: dict[str, str], key_reference: str) -> bytes:
        if not _valid_message(message):
            raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "signing message is malformed or too large")
        if not _has_grant_summary_fields(displayed_grant_summary):
            raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "signing scope confirmation is incomplete")
        if not _summary_values_are_strings(displayed_grant_summary):
            raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "signing scope confirmation is malformed")
        _validate_signing_terminal_safety(message, displayed_grant_summary)
        response = self._call(
            "sign",
            _sign_fields(message, displayed_grant_summary, key_reference),
            {"version", "ok", "signature_encoding", "signature"},
        )
        return _signature_from_response(response)

    def enroll(self) -> EnrolledPublicKey:
        response = self._call("enroll", {}, {"version", "ok", "key_ref", "algorithm", "public_key_encoding", "public_key", "fingerprint"})
        key_reference = _key_reference(response["key_ref"])
        public_key = _public_key_from_response(response, key_reference)
        return EnrolledPublicKey(key_reference, public_key, response["fingerprint"])

    def _call(self, operation: str, fields: dict[str, object], response_fields: set[str]) -> dict[str, object]:
        executable = resolve_helper(self.runtime)
        request = encode_request(operation, fields)
        timeout = timeout_for_operation(self.runtime, operation)
        return decode_response(invoke_helper(self.runtime, executable, request, timeout=timeout), response_fields)

def _b64(value: bytes) -> str:
    return base64.b64encode(value).decode("ascii")


def _decode_b64(value: object, maximum: int) -> bytes:
    if not isinstance(value, str):
        raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper returned invalid base64")
    try:
        decoded = base64.b64decode(value, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper returned invalid base64") from exc
    if len(decoded) > maximum or base64.b64encode(decoded).decode("ascii") != value:
        raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper returned invalid base64")
    return decoded


def _key_reference(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"vip\.source-authority\.owner\.[a-z0-9-]{36}", value):
        raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "invalid source-authority key reference")
    return value


def _valid_message(value: object) -> bool:
    return isinstance(value, bytes) and bool(value) and len(value) <= MAX_MESSAGE_BYTES


def _valid_verification_input(public_key: object, message: object, signature: object) -> bool:
    return (
        isinstance(public_key, bytes)
        and len(public_key) == MAX_PUBLIC_KEY_BYTES
        and public_key[0] == 0x04
        and _valid_message(message)
        and isinstance(signature, bytes)
        and 8 <= len(signature) <= MAX_SIGNATURE_BYTES
    )


def _has_grant_summary_fields(value: object) -> bool:
    return isinstance(value, dict) and set(value) == {"grant_id", "purpose", "scope_summary"}


def _summary_values_are_strings(value: dict[str, str]) -> bool:
    return all(isinstance(item, str) for item in value.values())


def _is_unsafe_terminal_char(char: str) -> bool:
    codepoint = ord(char)
    return (
        codepoint <= 0x001F
        or (0x007F <= codepoint <= 0x009F)
        or (codepoint in _UNSAFE_TERMINAL_CODEPOINTS)
    )


def _contains_unsafe_terminal_control(text: str) -> bool:
    return any(_is_unsafe_terminal_char(char) for char in text)


def _validate_signing_terminal_safety(message: bytes, summary: dict[str, str]) -> None:
    payload_bytes = message.removeprefix(_GRANT_SIGNING_DOMAIN)
    try:
        decoded_payload = payload_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "signing message is not valid UTF-8") from exc
    if _contains_unsafe_terminal_control(decoded_payload):
        raise NativeAuthorityError(
            NativeErrorCode.INVALID_INPUT,
            "signing message contains unsafe terminal control characters",
        )
    if any(_contains_unsafe_terminal_control(value) for value in summary.values()):
        raise NativeAuthorityError(
            NativeErrorCode.INVALID_INPUT,
            "signing scope confirmation contains unsafe terminal control characters",
        )


def _sign_fields(message: bytes, summary: dict[str, str], key_reference: str) -> dict[str, object]:
    return {"key_ref": _key_reference(key_reference), "message": _b64(message), **summary}


def _signature_from_response(response: dict[str, object]) -> bytes:
    signature = _decode_b64(response["signature"], MAX_SIGNATURE_BYTES)
    if response["signature_encoding"] != "X962_DER" or not 8 <= len(signature) <= MAX_SIGNATURE_BYTES:
        raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native signature response encoding is invalid")
    return signature


def _public_key_from_response(response: dict[str, object], expected_key_reference: str | None = None) -> bytes:
    public_key = _decode_b64(response["public_key"], MAX_PUBLIC_KEY_BYTES)
    expected = {"algorithm": _ALGORITHM, "public_key_encoding": "X963"}
    if expected_key_reference is not None:
        expected["key_ref"] = expected_key_reference
    if not _key_metadata_matches(response, expected):
        raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native public-key response is inconsistent")
    if not _x963_key_matches(response, public_key):
        raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native public-key response is inconsistent")
    return public_key


def _key_metadata_matches(response: dict[str, object], expected: dict[str, str]) -> bool:
    return all(response[name] == value for name, value in expected.items())


def _x963_key_matches(response: dict[str, object], public_key: bytes) -> bool:
    from .contracts import fingerprint_public_key

    return (
        len(public_key) == MAX_PUBLIC_KEY_BYTES
        and public_key[0] == 0x04
        and response["fingerprint"] == fingerprint_public_key(public_key)
    )
