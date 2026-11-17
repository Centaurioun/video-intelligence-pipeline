"""Strict, side-effect-free VIP-CONTROL/1 envelope validation."""

import json
import re
from collections.abc import Mapping


class ProtocolError(ValueError):
    pass


_REQUEST_KEYS = {"protocol", "type", "request_id", "controller_run_id", "sequence", "base_sha",
                 "question", "options", "recommended", "sha_bound_evidence", "risk",
                 "requires_owner", "reply_format"}
_REPLY_KEYS = {"protocol", "type", "request_id", "controller_run_id", "sequence", "base_sha",
               "decision", "rationale", "conditions", "authority_limit"}
_SHA = re.compile(r"^[0-9a-f]{40}$")
_MAX_TEXT = 2000
_MAX_ITEMS = 20


def _object(value):
    if isinstance(value, str):
        if len(value) > 16000:
            raise ProtocolError("envelope exceeds size limit")
        try:
            def pairs(items):
                result = {}
                for key, item in items:
                    if key in result:
                        raise ProtocolError("duplicate JSON key")
                    result[key] = item
                return result
            value = json.loads(value, object_pairs_hook=pairs)
        except (json.JSONDecodeError, TypeError) as exc:
            raise ProtocolError("invalid JSON envelope") from exc
    if not isinstance(value, Mapping):
        raise ProtocolError("envelope must be an object")
    return dict(value)


def _fields(value, allowed):
    if set(value) != allowed:
        raise ProtocolError("missing or unknown envelope fields")


def _text(value, name, limit=_MAX_TEXT):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ProtocolError(f"invalid {name}")


def validate_request(payload):
    value = _object(payload)
    _fields(value, _REQUEST_KEYS)
    if value["protocol"] != "VIP-CONTROL/1" or value["type"] != "DECISION_REQUEST":
        raise ProtocolError("unsupported request protocol or type")
    for key in ("request_id", "controller_run_id"):
        _text(value[key], key, 128)
    if type(value["sequence"]) is not int or value["sequence"] < 1:
        raise ProtocolError("sequence must be a positive integer")
    if not isinstance(value["base_sha"], str) or not _SHA.fullmatch(value["base_sha"]):
        raise ProtocolError("base_sha must be a 40-character lowercase Git SHA")
    _text(value["question"], "question")
    if not isinstance(value["options"], list) or not 2 <= len(value["options"]) <= _MAX_ITEMS:
        raise ProtocolError("options must contain 2 to 20 choices")
    for option in value["options"]:
        _text(option, "option", 200)
    if len(set(value["options"])) != len(value["options"]):
        raise ProtocolError("options must be unique")
    if value["recommended"] not in value["options"]:
        raise ProtocolError("recommended must be one of the options")
    evidence = value["sha_bound_evidence"]
    if not isinstance(evidence, list) or len(evidence) > _MAX_ITEMS:
        raise ProtocolError("invalid sha_bound_evidence")
    for item in evidence:
        _text(item, "evidence reference", 512)
        path, separator, revision = item.rpartition("@")
        if (not separator or not _SHA.fullmatch(revision) or path.startswith("/")
                or "\\" in path or any(part in {"", ".", ".."} for part in path.split("/"))):
            raise ProtocolError("evidence references must end with @<40-character SHA>")
    _text(value["risk"], "risk", 80)
    if type(value["requires_owner"]) is not bool:
        raise ProtocolError("requires_owner must be boolean")
    _text(value["reply_format"], "reply_format", 200)
    return value


def match_response(payload, request):
    expected = validate_request(request)
    value = _object(payload)
    _fields(value, _REPLY_KEYS)
    if value["protocol"] != "VIP-CONTROL/1" or value["type"] != "DECISION_REPLY":
        raise ProtocolError("unsupported reply protocol or type")
    for key in ("request_id", "controller_run_id", "sequence", "base_sha"):
        if value[key] != expected[key]:
            raise ProtocolError(f"reply {key} does not match request")
    for key in ("decision", "rationale", "conditions", "authority_limit"):
        _text(value[key], key)
    if "OWNER_APPROVED" in value["decision"].upper() or "GRANT" in value["authority_limit"].upper():
        raise ProtocolError("reply cannot create owner authority")
    return value
