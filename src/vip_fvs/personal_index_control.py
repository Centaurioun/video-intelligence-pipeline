"""Serialize opt-in indexing requests through the installed desktop owner."""
from contextlib import closing
from dataclasses import dataclass
import json
import os
from pathlib import Path
import sqlite3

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
        return self._index(db, operation, args)

    def _index(self, db, operation, args):
        folders = folder_rules(self.path)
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


def desktop_call(state, operation, args):
    """One private request. The installed desktop bridge owns and joins index workers."""
    import selectors
    import subprocess
    import threading
    import uuid

    root = state.parent
    launcher = root / "runtime/current/launchers/vip-runtime.sh"
    request_id = uuid.uuid4().hex
    data = dict(protocol_version=1, request_id=request_id, operation=operation, arguments=args)
    proc = subprocess.Popen(["/bin/sh", str(launcher), "personal-desktop"],
                            env=dict(os.environ, VIP_WORKSPACE=str(root)), start_new_session=True,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        proc.stdin.write((json.dumps(data) + "\n").encode())
        proc.stdin.close()
        with selectors.DefaultSelector() as selector:
            selector.register(proc.stdout, selectors.EVENT_READ)
            if not selector.select(30):
                return error("BRIDGE_STATUS_UNKNOWN")
            raw = os.read(proc.stdout.fileno(), 16384)
        if not raw:
            return error("BRIDGE_UNAVAILABLE")
        reply = json.loads(raw)
        if reply.get("request_id") != request_id or reply.get("protocol_version") != 1:
            return error("BRIDGE_RESPONSE_INVALID")
        result = reply.get("result", {})
        if reply.get("status") != "OK" or result.get("status") != "OK":
            return error("LIBRARY_OPERATION_REFUSED")
        return {k: result[k] for k in ("status", "library_id", "job_id", "state") if k in result}
    finally:
        proc.stdin.close()
        proc.stdout.close()
        threading.Thread(target=proc.wait, daemon=True).start()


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
