"""Serialize opt-in indexing requests through the installed desktop owner."""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import sqlite3

from .personal_job_admission import check_job, writer_busy
from ._personal_folder_visibility import check_folder_request
from .personal_desktop_request import desktop_call
from .personal_folder_access import error, pinned_folder
from .personal_mcp_cursor import cursor_error_code


def _is_offline_pin_error(exc):
    if isinstance(exc, FileNotFoundError):
        return True
    return (type(exc), exc.args) == (ValueError, ("LIBRARY_OFFLINE",))


def _try_pin_folder(service, rule):
    try:
        return pinned_folder(rule, service.state, service.allowed)
    except (FileNotFoundError, ValueError) as exc:
        if _is_offline_pin_error(exc):
            return None
        raise


def _pin_authorized_root(service, item, rule):
    if not service.restore(item):
        return None
    return _try_pin_folder(service, rule)


def _find_library_by_path(db, target):
    for item in db.libraries():
        if Path(item.root_path) == target:
            return item
    return None


def _find_rule_for_path(folders, root_path):
    for rule in folders.values():
        if rule.get("path") == root_path:
            return rule
    return {}


@dataclass(frozen=True)
class FolderManager:
    service: object
    policy: object
    path: Path

    def _is_authorized_library(self, item):
        if not self.policy.allows_library(item.library_id):
            return False
        return bool(self.service.is_authorized(item))

    def _register_existing(self, item, rule):
        if not self._is_authorized_library(item):
            return error("LIBRARY_SCOPE_DENIED")
        if _pin_authorized_root(self.service, item, rule) is None:
            return error("LIBRARY_OFFLINE")
        return dict(status="OK", library_id=item.library_id, created=False)

    def _create_library(self, rule):
        if self.policy is not None and getattr(self.policy, "allow_all_registered", False) is not True:
            return error("LIBRARY_SCOPE_DENIED")
        root = _try_pin_folder(self.service, rule)
        if root is None:
            return error("LIBRARY_OFFLINE")
        result = desktop_call(self.service.state, "library_create", {"path": str(root)})
        if result["status"] == "OK":
            result.update(created=True, requires_session_refresh=True)
        return result

    def register(self, db, rule):
        if rule.get("register") is not True:
            return error("LIBRARY_SCOPE_DENIED")
        item = _find_library_by_path(db, Path(rule["path"]))
        if item is not None:
            return self._register_existing(item, rule)
        return self._create_library(rule)

    def manage(self, db, operation, args):
        handled, folders = check_folder_request(self, db, operation, args)
        if handled is not None:
            return handled
        if operation == "library_register":
            folder = args.get("folder")
            if not isinstance(folder, str) or folder not in folders:
                return error("LIBRARY_SCOPE_DENIED")
            return self.register(db, folders[folder])
        return self._index(db, (operation, args), folders)

    def _can_index_item(self, item, rule):
        if rule.get("index") is not True:
            return False
        return bool(self.service.is_authorized(item))

    def _offline_for_operation(self, operation, item, rule):
        if operation == "library_cancel":
            return False
        return _pin_authorized_root(self.service, item, rule) is None

    def _dispatch_if_reachable(self, request, item, rule):
        operation, args = request
        if self._offline_for_operation(operation, item, rule):
            return error("LIBRARY_OFFLINE")
        return dispatch_job(self.service.state, operation, args)

    def _index(self, db, request, folders):
        _operation, args = request
        key = args["library_id"]
        if not self.policy.allows_library(key):
            return error("LIBRARY_SCOPE_DENIED")
        item = db.get(key)
        rule = _find_rule_for_path(folders, item.root_path)
        if not self._can_index_item(item, rule):
            return error("LIBRARY_SCOPE_DENIED")
        return self._dispatch_if_reachable(request, item, rule)


def _blocks_on_busy_writer(state, operation):
    if operation == "library_cancel":
        return False
    return bool(writer_busy(state))


def dispatch_job(state, operation, args):
    from .personal_library_jobs import JobStore
    with closing(JobStore(state / "jobs")) as jobs:
        result = check_job(jobs.latest(args["library_id"]), operation, args)
    if result:
        return result
    if _blocks_on_busy_writer(state, operation):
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
