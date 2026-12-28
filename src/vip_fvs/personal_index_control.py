"""Serialize opt-in indexing requests through the installed desktop owner."""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import sqlite3

from .personal_job_admission import check_job, writer_busy
from .personal_desktop_request import desktop_call
from .personal_folder_access import error, folder_rules, pinned_folder
from .personal_mcp_cursor import (
    DEFAULT_LIST_LIMIT,
    CursorContext,
    cursor_error_code,
    folder_list_generation,
    paginate_items,
    parse_page_request,
    resolve_client_id,
)

_FOLDER_LIST_KEYS = frozenset({"limit", "cursor"})


def _all_registered_scope(db) -> tuple[str, ...]:
    if not hasattr(db, "libraries"):
        return ("*",)
    return ("*", *sorted(item.library_id for item in db.libraries()))


def _folder_scope(policy, db) -> tuple[str, ...]:
    if policy is None:
        return ()
    if getattr(policy, "allow_all_registered", False):
        return _all_registered_scope(db)
    return tuple(sorted(getattr(policy, "allowed_library_ids", ())))


@dataclass(frozen=True)
class FolderManager:
    service: object
    policy: object
    path: Path

    def register(self, db, rule):
        if rule.get("register") is not True:
            return error("LIBRARY_SCOPE_DENIED")
        root = pinned_folder(rule, self.service.state, self.service.allowed)
        item = next((i for i in db.libraries() if Path(i.root_path) == root), None)
        if item is not None:
            if not self.policy.allows_library(item.library_id) or not self.service.restore(item):
                return error("LIBRARY_SCOPE_DENIED")
            return dict(status="OK", library_id=item.library_id, created=False)
        result = desktop_call(self.service.state, "library_create", {"path": str(root)})
        if result["status"] == "OK":
            result.update(created=True, requires_session_refresh=True)
        return result

    def _list_folders(self, db, folders, args):
        if set(args) - _FOLDER_LIST_KEYS:
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        request = parse_page_request(args.get("limit", DEFAULT_LIST_LIMIT), args.get("cursor"))
        names = sorted(folders)
        context = CursorContext(
            operation="library_folders",
            client_id=resolve_client_id(
                getattr(self.service, "client", None),
                getattr(self.policy, "session_id", None),
            ),
            scope=_folder_scope(self.policy, db),
        )
        page = paginate_items(names, context, folder_list_generation(names), request)
        return {
            "status": "OK",
            "folders": page["items"],
            "next_cursor": page["next_cursor"],
            "has_more": page["has_more"],
            "total": page["total"],
        }

    def manage(self, db, operation, args):
        folders = folder_rules(self.path)
        if operation == "library_folders":
            return self._list_folders(db, folders, args)
        if operation == "library_register":
            return self.register(db, folders[args["folder"]])
        return self._index(db, operation, args, folders)

    def _index(self, db, operation, args, folders):
        key = args["library_id"]
        if not self.policy.allows_library(key):
            return error("LIBRARY_SCOPE_DENIED")
        item = db.get(key)
        rule = next((r for r in folders.values() if r.get("path") == item.root_path), {})
        if rule.get("index") is not True or not self.service.is_authorized(item):
            return error("LIBRARY_SCOPE_DENIED")
        if operation != "library_cancel":
            pinned_folder(rule, self.service.state, self.service.allowed)
            if not self.service.restore(item):
                return error("LIBRARY_OFFLINE")
        return dispatch_job(self.service.state, operation, args)


def dispatch_job(state, operation, args):
    from .personal_library_jobs import JobStore
    with closing(JobStore(state / "jobs")) as jobs:
        result = check_job(jobs.latest(args["library_id"]), operation, args)
    if result:
        return result
    if operation != "library_cancel" and writer_busy(state):
        return error("LIBRARY_BUSY")
    return desktop_call(state, operation, args)


def folder_operation(manager, operation, **args):
    import fcntl
    from .personal_library_registry import PersonalLibraryRegistry

    state = manager.service.state
    try:
        with (state / "mcp-management.lock").open("a") as lock, closing(
                PersonalLibraryRegistry(state / "registry")) as db:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return manager.manage(db, operation, args)
    except BlockingIOError:
        return error("LIBRARY_BUSY")
    except (KeyError, ValueError, TypeError, OSError, sqlite3.Error) as exc:
        return error(cursor_error_code(exc) or "LIBRARY_SCOPE_DENIED")
