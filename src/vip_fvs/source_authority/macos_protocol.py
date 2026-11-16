"""Bounded, versioned wire encoding and refusal parsing for the native helper."""
from __future__ import annotations

import json
import subprocess
from enum import Enum


MAX_REQUEST_BYTES = 100_000
MAX_RESPONSE_BYTES = 4_096


class NativeErrorCode(str, Enum):
    HELPER_UNAVAILABLE = "HELPER_UNAVAILABLE"
    HELPER_IDENTITY_UNCONFIGURED = "HELPER_IDENTITY_UNCONFIGURED"
    HELPER_IDENTITY_INVALID = "HELPER_IDENTITY_INVALID"
    UNSUPPORTED_HOST = "UNSUPPORTED_HOST"
    UNSUPPORTED_SECURE_ENCLAVE = "UNSUPPORTED_SECURE_ENCLAVE"
    MISSING_KEY = "MISSING_KEY"
    CANCELLED = "CANCELLED"
    INVALID_INPUT = "INVALID_INPUT"
    INVALID_SIGNATURE = "INVALID_SIGNATURE"
    NATIVE_FAILURE = "NATIVE_FAILURE"
    MALFORMED_RESPONSE = "MALFORMED_RESPONSE"
    UNSUPPORTED_ENCODING_OR_ALGORITHM = "UNSUPPORTED_ENCODING_OR_ALGORITHM"
    INVALID_PUBLIC_KEY = "INVALID_PUBLIC_KEY"
    INVALID_SIGNATURE_ENCODING = "INVALID_SIGNATURE_ENCODING"
    KEYCHAIN_FAILURE = "KEYCHAIN_FAILURE"
    INTERACTION_REQUIRED = "INTERACTION_REQUIRED"
    UNSUPPORTED_OPERATION = "UNSUPPORTED_OPERATION"


class NativeAuthorityError(RuntimeError):
    def __init__(self, code: NativeErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code


def encode_request(operation: str, fields: dict[str, object]) -> bytes:
    try:
        request = json.dumps(
            {"version": 1, "operation": operation, **fields},
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
    except (TypeError, UnicodeEncodeError) as exc:
        raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "native helper request is malformed") from exc
    if len(request) > MAX_REQUEST_BYTES:
        raise NativeAuthorityError(NativeErrorCode.INVALID_INPUT, "native helper request exceeded the bound")
    return request


def decode_response(completed: subprocess.CompletedProcess[bytes], response_fields: set[str]) -> dict[str, object]:
    if completed.returncode != 0:
        raise_refusal(completed.stdout)
    stdout = completed.stdout
    if not isinstance(stdout, bytes) or len(stdout) > MAX_RESPONSE_BYTES:
        raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper response exceeded the bound")
    response = _read_json(stdout)
    if not _is_success(response, response_fields):
        raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper response values are invalid")
    return response


def raise_refusal(stdout: bytes) -> None:
    try:
        response = _read_json(stdout)
    except NativeAuthorityError:
        raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper refused the operation") from None
    if not _is_refusal(response):
        raise NativeAuthorityError(NativeErrorCode.NATIVE_FAILURE, "native helper refused the operation")
    try:
        code = NativeErrorCode(response["code"])
    except ValueError:
        code = NativeErrorCode.NATIVE_FAILURE
    raise NativeAuthorityError(code, "native helper refused the operation")


def _read_json(stdout: bytes) -> object:
    if not isinstance(stdout, bytes) or len(stdout) > MAX_RESPONSE_BYTES:
        raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper response exceeded the bound")
    try:
        return json.loads(stdout, object_pairs_hook=_object_without_duplicates)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise NativeAuthorityError(NativeErrorCode.MALFORMED_RESPONSE, "native helper returned invalid JSON") from exc


def _object_without_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def _is_refusal(response: object) -> bool:
    return (
        isinstance(response, dict)
        and set(response) == {"version", "ok", "code"}
        and type(response.get("version")) is int
        and response["version"] == 1
        and response.get("ok") is False
        and isinstance(response.get("code"), str)
    )


def _is_success(response: object, response_fields: set[str]) -> bool:
    return (
        isinstance(response, dict)
        and set(response) == response_fields
        and type(response.get("version")) is int
        and response["version"] == 1
        and response.get("ok") is True
    )
