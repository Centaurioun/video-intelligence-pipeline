"""Serialize opt-in indexing requests through the installed desktop owner."""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import sqlite3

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

    def manage(self, db, operation, args):
        folders = folder_rules(self.path)
        if operation == "library_folders":
            return dict(status="OK", folders=sorted(folders))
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


def writer_busy(state):
    """A cancelled preparation may still hold the desktop writer lock."""
    import fcntl
    try:
        with (state / "preparation.lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except FileNotFoundError:
        return False
    except BlockingIOError:
        return True
    return False


def check_job(latest, operation, args):
    if operation == "library_index":
        if latest and latest.state in ("PREPARING", "QUEUED", "RUNNING", "CANCELLING"):
            return dict(status="OK", state=latest.state, job_id=latest.job_id, existing=True)
        return None
    if not latest or latest.job_id != args["job_id"]:
        return error("STALE_JOB")
    if operation == "library_retry" and latest.state not in ("CANCELLED", "FAILED"):
        return error("LIBRARY_RETRY_DENIED")
    return None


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
