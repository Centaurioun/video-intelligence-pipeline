"""Capability-injected Desktop and read-only MCP operations for generated libraries."""
from __future__ import annotations

import os
import re
from fractions import Fraction
from pathlib import Path

from .personal_library_publication import (
    MissingSearchPublication, PublicationDigestMismatch, PublicationVerificationError,
    completed_generation, completed_generation_with_inventory, search, validate_library_query,
)
from .personal_library_registry import LibraryId
from .personal_mcp_search import McpSessionScope, mcp_list_libraries, mcp_search

_FIELDS = {
    "library_list": set(), "library_create": {"path"}, "library_relink": {"library_id", "path"},
    "library_status": {"library_id"}, "library_search": {"library_id", "query", "top_k"},
    "library_index": {"library_id"}, "library_cancel": {"library_id", "job_id"},
    "library_retry": {"library_id", "job_id"},
    "library_catalog": {"library_id", "limit", "offset", "occurrence_id", "source_revision_id"},
    "library_samples": {"library_id", "generation", "occurrence_id", "source_revision_id", "limit", "offset"},
    "library_reconcile": {"library_id", "job_id"},
    "library_playback": {"library_id", "occurrence_id", "window_fingerprint", "generation"},
}
_OPTIONAL_FIELDS = {
    "library_search": {"top_k", "expand_terms"},
    "library_catalog": {"limit", "offset", "occurrence_id", "source_revision_id"},
    "library_samples": {"limit", "offset"},
    "library_reconcile": {"execution_id"},
}
_PRE_UNIT_MASKED_STATES = frozenset({"FAILED", "CANCELLED", "INTERRUPTED_UNCERTAIN"})


def _allow_relative_path(scope) -> bool:
    return scope is None or getattr(scope, "allow_relative_path", False) is True


def _validate_catalog_arguments(args: dict, *, values: bool) -> None:
    if "source_revision_id" in args and "occurrence_id" not in args:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    if not values:
        return
    for key in ("occurrence_id", "source_revision_id"):
        if key in args and (type(args[key]) is not str or not args[key].strip()):
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")


class LibraryManagement:
    operations = frozenset(_FIELDS) - {"library_playback"}

    @staticmethod
    def validate_arguments(op, args, *, values=False):
        if op not in _FIELDS or type(args) is not dict:
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        optional = _OPTIONAL_FIELDS.get(op, set())
        required = _FIELDS[op] - optional
        allowed = _FIELDS[op] | optional
        if not required <= set(args) <= allowed:
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        if op == "library_search" and type(args.get("expand_terms", False)) is not bool:
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        if op == "library_catalog":
            _validate_catalog_arguments(args, values=values)
        if not values:
            return
        if "path" in args and type(args["path"]) is not str:
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        if op == "library_search":
            validate_library_query(args["query"], args.get("top_k", 10))
        if op in ("library_catalog", "library_samples"):
            limit, offset = args.get("limit", 8 if op == "library_samples" else 50), args.get("offset", 0)
            maximum = 32 if op == "library_samples" else 100
            if type(limit) is not int or not 1 <= limit <= maximum or type(offset) is not int or offset < 0:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        if op in ("library_samples", "library_playback"):
            fields = ("generation", "occurrence_id", "source_revision_id") if op == "library_samples" else (
                "generation", "occurrence_id", "window_fingerprint")
            if any(type(args[key]) is not str or not args[key].strip() for key in fields):
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        if op in ("library_cancel", "library_retry", "library_reconcile"):
            if type(args["job_id"]) is not str or not args["job_id"].strip():
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        if op == "library_reconcile":
            execution = args.get("execution_id")
            if execution is not None and (type(execution) is not str or not execution.strip()):
                raise ValueError("LIBRARY_RECONCILE_DENIED")

    def __init__(self, registry, jobs, index, generated_roots, *, client=None, enqueue=None, reconcile=None):
        self.registry, self.jobs, self.index = registry, jobs, index
        self.client, self.enqueue, self._reconcile = client, enqueue, reconcile
        self._roots = {}
        for path in generated_roots:
            if path.is_symlink() or not path.is_dir():
                raise ValueError("LIBRARY_ROOT_INVALID")
            self._roots[path.resolve()] = path.stat()

    def _available(self, path):
        try:
            return (path in self._roots and not path.is_symlink() and path.resolve() == path
                    and os.path.samestat(path.stat(), self._roots[path])
                    and os.access(path, os.R_OK | os.X_OK))
        except OSError:
            return False

    def _status_total(self, job) -> int:
        if not job or job.state == "PREPARING":
            return 0
        if job.state in _PRE_UNIT_MASKED_STATES and not self.jobs.declared_unit_ids(job.job_id):
            return 0
        return job.total_units

    def desktop(self, operation, arguments):
        return self._dispatch(operation, arguments, None)

    def mcp_handlers(self, authorized_ids, *, client_id: str | None = None, allow_relative_path=False):
        scope = frozenset(authorized_ids)
        for key in scope:
            LibraryId(key)
        allow_path = allow_relative_path is True
        session = McpSessionScope(scope, client_id, allow_path)
        search_fn = (
            (lambda *a, **kw: search(*a, **kw, include_relative_path=True))
            if allow_path
            else (lambda *a, **kw: search(*a, **kw))
        )
        return {
            "library_list": lambda **args: mcp_list_libraries(self, session, args),
            "library_status": lambda **args: self._dispatch("library_status", args, scope),
            "library_search": lambda **args: mcp_search(self, session, search_fn, args),
        }

    def _scoped_library(self, key, scope):
        LibraryId(key)
        if scope is not None and key not in scope:
            raise ValueError("LIBRARY_SCOPE_DENIED")
        return self.registry.get(key)

    def _library_status(self, key, job, available):
        result = dict(status="OK", library_id=key,
                      availability="AVAILABLE" if available else "OFFLINE",
                      state=job.state if job else "IDLE", job_id=job.job_id if job else None,
                      completed=job.completed_units if job else 0,
                      total=self._status_total(job),
                      can_index=available and self.enqueue is not None)
        if job and job.error_code:
            code = job.error_code
            result["error_code"] = (
                code if isinstance(code, str) and re.fullmatch(r"[A-Z][A-Z0-9_]{1,63}", code)
                else "INDEXING_FAILED"
            )
        self._describe_publication(key, result)
        return result

    def _describe_publication(self, key, result):
        try:
            manifest, _ = completed_generation(self.index, key, self.jobs)
        except PublicationDigestMismatch:
            result["coverage"] = "INVALID"
            result.setdefault("error_code", "LIBRARY_INDEX_VERIFICATION_FAILED")
        except FileNotFoundError:
            pointer = self.index / key / "current"
            result["coverage"] = "INVALID" if os.path.lexists(pointer) else "UNPUBLISHED"
        except (ValueError, OSError, TypeError, KeyError):
            result["coverage"] = "INVALID"
        else:
            result.update(generation=manifest.sha256, coverage=manifest.coverage_state,
                          included=len(manifest.included_occurrence_ids),
                          excluded=len(manifest.excluded_occurrences))

    def _library_catalog(self, key: str, args: dict) -> dict:
        self.validate_arguments("library_catalog", args, values=True)
        limit = args.get("limit", 50)
        offset = args.get("offset", 0)
        occurrence_id = args.get("occurrence_id")
        source_revision_id = args.get("source_revision_id")
        items = []
        generation = None
        try:
            manifest, _, inventory = completed_generation_with_inventory(
                self.index, key, self.jobs
            )
        except (FileNotFoundError, ValueError, OSError, TypeError, KeyError):
            pass
        else:
            generation = manifest.sha256
            included = set(manifest.included_occurrence_ids)
            for entry in inventory.entries:
                if occurrence_id is not None and entry.occurrence_id != occurrence_id:
                    continue
                if (
                    source_revision_id is not None
                    and entry.source_revision_id != source_revision_id
                ):
                    continue
                items.append({
                    "occurrence_id": entry.occurrence_id,
                    "source_revision_id": entry.source_revision_id,
                    "relative_path": entry.relative_path,
                    "source_sha256": entry.sha256,
                    "index_state": (
                        "INDEXED" if entry.occurrence_id in included else "EXCLUDED"
                    ),
                })
        total = len(items)
        return {
            "status": "OK",
            "library_id": key,
            "generation": generation,
            "items": items[offset:offset + limit],
            "total": total,
            "offset": offset,
        }

    def _dispatch(self, op, args, scope):
        self.validate_arguments(op, args)
        if op == "library_list":
            return dict(status="OK", libraries=[
                dict(library_id=item.library_id, name=item.name) for item in self.registry.libraries()
                if scope is None or item.library_id in scope])
        if "path" in args:
            if scope is not None or type(args["path"]) is not str:
                raise ValueError("LIBRARY_SCOPE_DENIED")
            path = Path(args["path"])
            if not self._available(path):
                raise ValueError("LIBRARY_SCOPE_DENIED")
            if op == "library_create":
                library = self.registry.create(path.name, str(path))
                return dict(status="OK", library_id=library.library_id)
        key = args["library_id"]
        library = self._scoped_library(key, scope)
        if op == "library_search":
            if self.client is None:
                return dict(status="UNAVAILABLE")
            assisted = args.get("expand_terms", False)
            try:
                return dict(status="OK", **search(
                    self.index, key, self.jobs, self.client, args["query"],
                    top_k=args.get("top_k", 10),
                    include_relative_path=_allow_relative_path(scope),
                    **({"expand_terms": True} if assisted else {}),
                ))
            except MissingSearchPublication as exc:
                if not assisted:
                    raise
                pointer = self.index / key / "current"
                code = "LIBRARY_GENERATION_INVALID" if os.path.lexists(pointer) else "LIBRARY_NOT_INDEXED"
                raise ValueError(code) from exc
            except PublicationVerificationError as exc:
                if not assisted:
                    raise
                raise ValueError("LIBRARY_INDEX_VERIFICATION_FAILED") from exc
        if op == "library_relink":
            with self.jobs.publication_guard(key):
                latest = self.jobs.latest(key)
                if latest and latest.state == "QUEUED":
                    raise ValueError("LIBRARY_JOB_PENDING")
                self.registry.update_metadata(key, name=library.name, root_path=str(path))
            return dict(status="OK", library_id=key)
        job = self.jobs.latest(key)
        available = self._available(Path(library.root_path))
        if op == "library_status":
            return self._library_status(key, job, available)
        if op == "library_catalog":
            return self._library_catalog(key, args)
        if op == "library_samples":
            self.validate_arguments(op, args, values=True)
            limit, offset = args.get("limit", 8), args.get("offset", 0)
            generation = args["generation"]
            occurrence_id, source_revision_id = args["occurrence_id"], args["source_revision_id"]
            try:
                manifest, identity = completed_generation(self.index, key, self.jobs)
            except FileNotFoundError as exc:
                raise ValueError("LIBRARY_GENERATION_UNAVAILABLE") from exc
            except (OSError, TypeError, KeyError, ValueError) as exc:
                raise ValueError("LIBRARY_GENERATION_INVALID") from exc
            if manifest.sha256 != generation:
                raise ValueError("STALE_LIBRARY_GENERATION")
            declared = any(item["occurrence_id"] == occurrence_id
                           and item["source_revision_id"] == source_revision_id
                           for item in identity.declared_inventory)
            if not declared:
                raise ValueError("LIBRARY_SOURCE_IDENTITY_MISMATCH")
            samples = []
            for window in identity.expected_coverage:
                if not any(binding["occurrence_id"] == occurrence_id
                           and binding["source_revision_id"] == source_revision_id
                           for binding in window["occurrence_bindings"]):
                    continue
                samples.append({key: window[key] for key in (
                    "window_fingerprint", "expected_ordinal", "stream_index", "start_pts",
                    "end_pts_exclusive", "timebase_num", "timebase_den")})
            samples.sort(key=lambda item: (
                Fraction(item["start_pts"] * item["timebase_num"], item["timebase_den"]),
                Fraction(item["end_pts_exclusive"] * item["timebase_num"], item["timebase_den"]),
                item["expected_ordinal"]))
            return dict(status="OK", library_id=key, generation=generation,
                        occurrence_id=occurrence_id, source_revision_id=source_revision_id,
                        samples=samples[offset:offset + limit], total=len(samples), offset=offset)
        if op == "library_reconcile":
            if scope is not None:
                raise ValueError("LIBRARY_SCOPE_DENIED")
            if not job or job.job_id != args["job_id"]:
                raise ValueError("LIBRARY_RECONCILE_DENIED")
            exec_id = args.get("execution_id")
            if exec_id is not None and (type(exec_id) is not str or not exec_id.strip()):
                raise ValueError("LIBRARY_RECONCILE_DENIED")
            if exec_id is not None and exec_id != job.execution_id:
                raise ValueError("LIBRARY_RECONCILE_DENIED")
            if job.state == "INTERRUPTED_UNCERTAIN":
                if self._reconcile is None:
                    raise ValueError("LIBRARY_RECONCILE_DENIED")
                effective_exec_id = exec_id if exec_id is not None else job.execution_id
                if not isinstance(effective_exec_id, str) or not effective_exec_id:
                    raise ValueError("LIBRARY_RECONCILE_DENIED")
                try:
                    job = self._reconcile(key, job.job_id, effective_exec_id)
                except ValueError:
                    raise
                except Exception as exc:
                    code = str(exc).partition(":")[0].strip()
                    if re.fullmatch(r"[A-Z][A-Z0-9_]{1,63}", code) is None:
                        code = "LIBRARY_RECONCILE_DENIED"
                    raise ValueError(code) from exc
            return dict(status="OK", library_id=key, job_id=job.job_id, state=job.state)
        if scope is not None or ("job_id" in args and (not job or job.job_id != args["job_id"])):
            raise ValueError("LIBRARY_SCOPE_DENIED")
        if op == "library_cancel":
            if job.state in ("PREPARING", "QUEUED", "RUNNING"):
                state = "CANCELLED" if job.state in ("PREPARING", "QUEUED") else "CANCELLING"
                job = self.jobs.transition(job.job_id, state)
            return dict(status="OK", state=job.state, job_id=job.job_id)
        if not available or self.enqueue is None:
            raise ValueError("LIBRARY_INDEX_UNAVAILABLE")
        self.jobs.require_resolved(key)
        if op == "library_retry" and job.state not in ("FAILED", "CANCELLED"):
            raise ValueError("LIBRARY_RETRY_DENIED")
        if not job or job.state != "QUEUED":
            job = self.enqueue(library)
        if job.library_id != key:
            raise ValueError("LIBRARY_JOB_MISMATCH")
        return dict(status="OK", job_id=job.job_id, state=job.state)
