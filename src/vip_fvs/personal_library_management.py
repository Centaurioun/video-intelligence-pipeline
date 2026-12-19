"""Capability-injected Desktop and read-only MCP operations for generated libraries."""
from __future__ import annotations

import os
from pathlib import Path

from .personal_library_publication import completed_generation, search
from .personal_library_registry import LibraryId

_FIELDS = {
    "library_list": set(), "library_create": {"path"}, "library_relink": {"library_id", "path"},
    "library_status": {"library_id"}, "library_search": {"library_id", "query", "top_k"},
    "library_index": {"library_id"}, "library_cancel": {"library_id", "job_id"},
    "library_retry": {"library_id", "job_id"},
    "library_catalog": {"library_id", "limit", "offset"},
    "library_reconcile": {"library_id", "job_id"},
}
_OPTIONAL_FIELDS = {
    "library_catalog": {"limit", "offset"},
    "library_reconcile": {"execution_id"},
}


class LibraryManagement:
    operations = frozenset(_FIELDS)

    def __init__(self, registry, jobs, index, generated_roots, *, client=None, enqueue=None):
        self.registry, self.jobs, self.index = registry, jobs, index
        self.client, self.enqueue = client, enqueue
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

    def desktop(self, operation, arguments):
        return self._dispatch(operation, arguments, None)

    def mcp_handlers(self, authorized_ids):
        scope = frozenset(authorized_ids)
        for key in scope:
            LibraryId(key)
        def handler(operation):
            return lambda **args: self._dispatch(operation, args, scope)
        return {op: handler(op) for op in ("library_list", "library_status", "library_search")}

    def _dispatch(self, op, args, scope):
        if op not in _FIELDS:
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        optional = _OPTIONAL_FIELDS.get(op, set())
        required = _FIELDS[op] - optional
        allowed = _FIELDS[op] | optional
        if not required <= set(args) <= allowed:
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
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
        LibraryId(key)
        if scope is not None and key not in scope:
            raise ValueError("LIBRARY_SCOPE_DENIED")
        library = self.registry.get(key)
        if op == "library_search":
            if self.client is None:
                return dict(status="UNAVAILABLE")
            return dict(status="OK", **search(self.index, key, self.jobs, self.client,
                                              args["query"], top_k=args["top_k"]))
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
            result = dict(status="OK", library_id=key,
                          availability="AVAILABLE" if available else "OFFLINE",
                          state=job.state if job else "IDLE", job_id=job.job_id if job else None,
                          completed=job.completed_units if job else 0, total=job.total_units if job and job.state != "PREPARING" else 0,
                          can_index=available and self.enqueue is not None)
            try:
                manifest, _ = completed_generation(self.index, key, self.jobs)
            except FileNotFoundError:
                pointer = self.index / key / "current"
                result["coverage"] = "INVALID" if os.path.lexists(pointer) else "UNPUBLISHED"
            except (ValueError, OSError, TypeError, KeyError):
                result["coverage"] = "INVALID"
            else:
                result.update(generation=manifest.sha256, coverage=manifest.coverage_state,
                              included=len(manifest.included_occurrence_ids),
                              excluded=len(manifest.excluded_occurrences))
            return result
        if op == "library_catalog":
            limit = args.get("limit", 50)
            offset = args.get("offset", 0)
            if type(limit) is not int or not 1 <= limit <= 100 or type(offset) is not int or offset < 0:
                raise ValueError("BRIDGE_ARGUMENTS_INVALID")
            items = []
            try:
                manifest, identity = completed_generation(self.index, key, self.jobs)
            except (FileNotFoundError, ValueError, OSError, TypeError, KeyError):
                manifest, identity = None, None
            if identity is not None:
                for entry in identity.declared_inventory:
                    items.append(dict(
                        occurrence_id=entry["occurrence_id"],
                        source_revision_id=entry["source_revision_id"],
                        relative_path=entry.get("relative_path", ""),
                        source_sha256=entry.get("source_sha256", ""),
                        index_state="INDEXED",
                    ))
            total = len(items)
            return dict(status="OK", library_id=key, items=items[offset:offset + limit],
                        total=total, offset=offset)
        if op == "library_reconcile":
            if scope is not None:
                raise ValueError("LIBRARY_SCOPE_DENIED")
            if not job or job.job_id != args["job_id"]:
                raise ValueError("LIBRARY_RECONCILE_DENIED")
            exec_id = args.get("execution_id")
            if exec_id is not None and (type(exec_id) is not str or not exec_id.strip()):
                raise ValueError("LIBRARY_RECONCILE_DENIED")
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
