"""Serialize opt-in indexing requests through the installed desktop owner."""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import sqlite3

from .personal_job_admission import check_job, writer_busy
from .personal_desktop_request import desktop_call
from .personal_folder_access import error, folder_rules, pinned_folder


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

    def _is_authorized_item(self, item):
        if not self.policy.allows_library(item.library_id):
            return False
        is_authorized = getattr(self.service, "is_authorized", None)
        return not callable(is_authorized) or bool(is_authorized(item))

    def _authorized_roots(self, db):
        return {item.root_path for item in db.libraries() if self._is_authorized_item(item)}

    def _visible_folders(self, db, folders):
        if self.policy is None:
            return error("LIBRARY_SCOPE_DENIED")
        if getattr(self.policy, "allow_all_registered", False) is True:
            return {"status": "OK", "folders": sorted(folders)}
        allowed_roots = self._authorized_roots(db)
        visible = [
            alias for alias, rule in folders.items()
            if isinstance(rule.get("path"), str) and rule["path"] in allowed_roots
        ]
        return {"status": "OK", "folders": sorted(visible)}

    def _dispatch_management(self, db, operation, args):
        folders = folder_rules(self.path)
        if operation == "library_folders":
            return self._visible_folders(db, folders)
        if operation == "library_register":
            return self.register(db, folders[args["folder"]])
        return self._index(db, operation, args, folders)

    def manage(self, db, operation, args):
        if self.policy is not None and getattr(self.policy, "allow_library_management", False) is not True:
            return error("LIBRARY_SCOPE_DENIED")
        return self._dispatch_management(db, operation, args)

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
    except (KeyError, ValueError, TypeError, OSError, sqlite3.Error):
        return error("LIBRARY_SCOPE_DENIED")
