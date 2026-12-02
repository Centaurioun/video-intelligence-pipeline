"""Bounded JSON Lines adapter for one retained shared-discovery context."""
from __future__ import annotations

import json
import argparse
import base64
import re
import sys
from typing import Any, BinaryIO
from pathlib import Path

from .mcp_tools import (
    build_candidate_detail_tool,
    build_search_tool,
    build_similarity_tool,
)

PROTOCOL_VERSION = 1
MAX_LINE_BYTES = 65_536
_REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z", re.ASCII)
_OPERATIONS = {"search", "candidate_detail", "source_playback", "cached_preview", "similarity"}
_SEARCH_FIELDS = {"query", "top_k", "metadata_filter"}
_DETAIL_FIELDS = {"candidate_ref"}
_CACHED_PREVIEW_FIELDS = {"candidate_ref", "preview_kind"}
_SIMILARITY_FIELDS = {"candidate_ref", "mode", "top_k"}


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("BRIDGE_REQUEST_INVALID")
        value[key] = item
    return value


class BridgeServer:
    """Serialize allowlisted operations through one live discovery context."""

    def __init__(self, context: object) -> None:
        self._search = build_search_tool(context)
        self._detail = build_candidate_detail_tool(context)
        self._similarity = build_similarity_tool(context)
        from .discovery_service import resolve_candidate_source_playback
        self._source_playback = lambda candidate_ref: _source_playback_response(
            resolve_candidate_source_playback, context, candidate_ref
        )
        from .discovery_service import resolve_candidate_cached_preview
        self._cached_preview = lambda candidate_ref, preview_kind: _cached_preview_response(
            resolve_candidate_cached_preview, context, candidate_ref, preview_kind
        )

    def handle_line(self, line: bytes) -> bytes:
        request_id: str | None = None
        try:
            if not isinstance(line, bytes) or len(line) > MAX_LINE_BYTES:
                raise ValueError("BRIDGE_REQUEST_TOO_LARGE")
            request = json.loads(line.decode("utf-8"), object_pairs_hook=_unique_object)
            if type(request) is not dict or set(request) != {
                "protocol_version", "request_id", "operation", "arguments"
            }:
                raise ValueError("BRIDGE_REQUEST_INVALID")
            raw_id = request["request_id"]
            if type(raw_id) is not str or _REQUEST_ID.fullmatch(raw_id) is None:
                raise ValueError("BRIDGE_REQUEST_ID_INVALID")
            request_id = raw_id
            if type(request["protocol_version"]) is not int or request["protocol_version"] != PROTOCOL_VERSION:
                raise ValueError("BRIDGE_PROTOCOL_VERSION_UNSUPPORTED")
            operation, arguments = request["operation"], request["arguments"]
            if type(operation) is not str or operation not in _OPERATIONS or type(arguments) is not dict:
                raise ValueError("BRIDGE_OPERATION_UNSUPPORTED")
            result = self._dispatch(operation, arguments)
            status = result.get("status")
            if status not in {"OK", "NO_MATCH", "ERROR", "UNAVAILABLE"}:
                raise ValueError("BRIDGE_HANDLER_RESPONSE_INVALID")
            response = {
                "protocol_version": PROTOCOL_VERSION,
                "request_id": request_id,
                "status": status,
                "result": result,
            }
        except (UnicodeDecodeError, json.JSONDecodeError):
            response = self._error(request_id, "BRIDGE_REQUEST_INVALID")
        except ValueError as exc:
            code = str(exc).partition(":")[0]
            if code not in {
                "BRIDGE_REQUEST_TOO_LARGE", "BRIDGE_REQUEST_INVALID",
                "BRIDGE_REQUEST_ID_INVALID", "BRIDGE_PROTOCOL_VERSION_UNSUPPORTED",
                "BRIDGE_OPERATION_UNSUPPORTED", "BRIDGE_ARGUMENTS_INVALID",
            }:
                code = "BRIDGE_REQUEST_INVALID"
            response = self._error(request_id, code)
        except Exception:
            response = self._error(request_id, "BRIDGE_INTERNAL_ERROR")
        return self._encode(response)

    def _dispatch(self, operation: str, arguments: dict[str, Any]) -> dict[str, Any]:
        fields = {
            "search": _SEARCH_FIELDS,
            "candidate_detail": _DETAIL_FIELDS,
            "source_playback": _DETAIL_FIELDS,
            "cached_preview": _CACHED_PREVIEW_FIELDS,
            "similarity": _SIMILARITY_FIELDS,
        }[operation]
        if set(arguments) - fields:
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        if operation == "search":
            if not {"query"} <= set(arguments):
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            return self._search(
                arguments["query"], arguments.get("top_k", 5),
                arguments.get("metadata_filter"),
            )
        if operation == "candidate_detail":
            if set(arguments) != _DETAIL_FIELDS:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            return self._detail(arguments["candidate_ref"])
        if operation == "source_playback":
            if set(arguments) != _DETAIL_FIELDS:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            return self._source_playback(arguments["candidate_ref"])
        if operation == "cached_preview":
            if set(arguments) != _CACHED_PREVIEW_FIELDS:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            return self._cached_preview(arguments["candidate_ref"], arguments["preview_kind"])
        if set(arguments) - _SIMILARITY_FIELDS or not {"candidate_ref", "mode"} <= set(arguments):
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        return self._similarity(
            arguments["candidate_ref"], arguments["mode"], arguments.get("top_k", 5)
        )


    @staticmethod
    def _error(request_id: str | None, code: str) -> dict[str, Any]:
        return {
            "protocol_version": PROTOCOL_VERSION,
            "request_id": request_id,
            "status": "ERROR",
            "error_code": code,
        }

    @staticmethod
    def _encode(response: dict[str, Any]) -> bytes:
        try:
            encoded = json.dumps(response, ensure_ascii=False, allow_nan=False,
                                 separators=(",", ":")).encode("utf-8")
        except (TypeError, ValueError):
            encoded = json.dumps(
                BridgeServer._error(response.get("request_id"), "BRIDGE_INTERNAL_ERROR"),
                separators=(",", ":"),
            ).encode("utf-8")
        if len(encoded) > MAX_LINE_BYTES:
            encoded = json.dumps(
                BridgeServer._error(response.get("request_id"), "BRIDGE_RESPONSE_TOO_LARGE"),
                separators=(",", ":"),
            ).encode("utf-8")
        return encoded + b"\n"


def _source_playback_response(resolver: Any, context: object, candidate_ref: str) -> dict[str, Any]:
    try:
        path = resolver(context, candidate_ref)
        return {"status": "OK", "availability": "AVAILABLE", "source_verification_state": "VERIFIED_AT_ADMISSION",
                "playback_identity_continuity": "NOT_ESTABLISHED", "error_code": None,
                "source_locator": str(path)}
    except ValueError as exc:
        code = str(exc).partition(":")[0]
        if code not in {"DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED",
                        "DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION",
                        "SOURCE_PLAYBACK_UNAVAILABLE"}:
            code = "SOURCE_PLAYBACK_UNAVAILABLE"
        return {"status": "ERROR" if code.startswith("DISCOVERY_") else "UNAVAILABLE",
                "availability": "UNAVAILABLE", "source_verification_state": "UNAVAILABLE",
                "playback_identity_continuity": "NOT_ESTABLISHED", "error_code": code,
                "source_locator": None}
    except Exception:
        return {"status": "UNAVAILABLE", "availability": "UNAVAILABLE",
                "source_verification_state": "UNAVAILABLE",
                "playback_identity_continuity": "NOT_ESTABLISHED",
                "error_code": "SOURCE_PLAYBACK_UNAVAILABLE", "source_locator": None}


def _cached_preview_response(resolver: Any, context: object, candidate_ref: str,
                             preview_kind: str) -> dict[str, Any]:
    try:
        metadata, artifact = resolver(context, candidate_ref, preview_kind)
        encoded = base64.b64encode(artifact).decode("ascii")
        return {"status": "OK", "availability": "AVAILABLE", **metadata,
                "preview_bytes_base64": encoded, "error_code": None}
    except Exception:
        return {"status": "UNAVAILABLE", "availability": "UNAVAILABLE",
                "preview_bytes_base64": None, "preview_kind": preview_kind,
                "error_code": "CACHED_PREVIEW_UNAVAILABLE"}



def run_stdio(server: BridgeServer, *, stdin: BinaryIO | None = None,
              stdout: BinaryIO | None = None) -> None:
    """Serve bounded newline-terminated requests without writing diagnostics to stdout."""
    source, sink = stdin or sys.stdin.buffer, stdout or sys.stdout.buffer
    while True:
        line = source.readline(MAX_LINE_BYTES + 2)
        if not line:
            return
        if not line.endswith(b"\n"):
            overlong = len(line) > MAX_LINE_BYTES
            if overlong:
                while line and not line.endswith(b"\n"):
                    line = source.readline(MAX_LINE_BYTES + 2)
            response = server._error(None, "BRIDGE_REQUEST_TOO_LARGE" if overlong
                                     else "BRIDGE_REQUEST_INVALID")
            sink.write(server._encode(response))
            sink.flush()
            if not line:
                return
            continue
        request = line[:-1]
        if request.endswith(b"\r"):
            request = request[:-1]
        sink.write(server.handle_line(request))
        sink.flush()


def _build_server(args: argparse.Namespace) -> BridgeServer:
    """Construct an explicitly synthetic bridge without loading any model."""
    from .cli import (
        _product_runtime,
        _validate_cli_dir_nofollow,
        _validate_cli_input_file_nofollow,
    )
    from .trusted_discovery_context import build_trusted_discovery_context
    from .semantic_index import PersistentLocalSemanticIndexEngine
    from .source_adapter import _read_regular_file_bytes, load_multi_source_manifest

    manifest_path = Path(args.manifest)
    index_root = Path(args.index_root)
    _validate_cli_input_file_nofollow(manifest_path, "MANIFEST")
    _validate_cli_dir_nofollow(index_root, "INDEX_ROOT")
    source_paths = tuple(Path(path) for path in args.source_manifest_json)
    for path in source_paths:
        _validate_cli_input_file_nofollow(path, "SOURCE_MANIFEST")
    if args.allowed_inventory_root:
        _validate_cli_dir_nofollow(args.allowed_inventory_root, "INVENTORY_ROOT")
    policy_resolver = None
    policy_egress_digest = None
    if args.source_playback_policy:
        policy_path = Path(args.source_playback_policy)
        if policy_path.exists() or policy_path.is_symlink():
            _validate_cli_input_file_nofollow(policy_path, "SOURCE_PLAYBACK_POLICY")
            policy_document = json.loads(
                _read_regular_file_bytes(policy_path, code_prefix="SOURCE_PLAYBACK_POLICY").decode("utf-8"),
                object_pairs_hook=_unique_object,
            )
            if (type(policy_document) is not dict
                    or set(policy_document) != {"expected_egress_manifest_digest", "decisions"}
                    or type(policy_document["expected_egress_manifest_digest"]) is not str
                    or type(policy_document["decisions"]) is not list):
                raise ValueError("SOURCE_PLAYBACK_POLICY_INVALID")
            policy_egress_digest = policy_document["expected_egress_manifest_digest"]

            def resolve_playback_policy(revision_id: str):
                from .source_playback_policy import SourcePlaybackAuthorization
                from .source_adapter import _read_regular_file_bytes
                raw = json.loads(
                    _read_regular_file_bytes(policy_path, code_prefix="SOURCE_PLAYBACK_POLICY").decode("utf-8"),
                    object_pairs_hook=_unique_object,
                )
                if type(raw) is not dict or type(raw.get("decisions")) is not list:
                    return None
                matches = [row for row in raw["decisions"]
                           if type(row) is dict and type(row.get("revision_scope")) is list
                           and revision_id in row["revision_scope"]]
                if len(matches) != 1:
                    return None
                row = dict(matches[0])
                row["revision_scope"] = tuple(row.get("revision_scope", ()))
                row["allowed_artifact_types"] = tuple(row.get("allowed_artifact_types", ()))
                try:
                    return SourcePlaybackAuthorization(**row)
                except (TypeError, ValueError):
                    return None

            policy_resolver = resolve_playback_policy
    runtime, _ = _product_runtime(
        argparse.Namespace(
            fake_embedder=True,
            model_profile_json=None,
            model_root=None,
            model_identity=None,
            model_revision=None,
            weights_sha256=None,
            pilot_authorization=None,
            output_root=None,
        ),
        index_operation=False,
    )
    context = build_trusted_discovery_context(
        index_root=index_root,
        manifest=load_multi_source_manifest(manifest_path),
        runtime=runtime,
        semantic_space=runtime.semantic_space,
        engine=PersistentLocalSemanticIndexEngine(),
        expected_attestation_sha256=args.expected_attestation_sha256,
        allow_verified_multi_occurrence_attribution=args.attribute_verified_occurrences,
        source_manifest_paths=source_paths,
        allowed_inventory_root=(Path(args.allowed_inventory_root)
                                if args.allowed_inventory_root else None),
        source_playback_policy_resolver=policy_resolver,
        source_playback_egress_manifest_digest=policy_egress_digest,
        preview_cache_root=(Path(args.preview_cache_root) if args.preview_cache_root else None),
    )
    return BridgeServer(context)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--index-root", required=True)
    parser.add_argument("--fake-embedder", action="store_true", required=True,
                        help="require the deterministic synthetic runtime; models are never loaded")
    parser.add_argument("--source-manifest-json", action="append", default=[])
    parser.add_argument("--source-playback-policy",
                        help="current local source-use decision artifact; re-read for each playback request")
    parser.add_argument("--preview-cache-root", help="local cache of revision-bound visual artifacts")
    parser.add_argument("--allowed-inventory-root")
    parser.add_argument("--expected-attestation-sha256")
    parser.add_argument("--attribute-verified-occurrences", action="store_true")
    args = parser.parse_args(argv)
    try:
        run_stdio(_build_server(args))
        return 0
    except Exception:
        sys.stderr.write("BRIDGE_STARTUP_FAILED\n")
        sys.stderr.flush()
        return 2


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["BridgeServer", "MAX_LINE_BYTES", "PROTOCOL_VERSION", "main", "run_stdio"]
