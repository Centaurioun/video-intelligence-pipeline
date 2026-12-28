"""Opt-in local management. Only server-resolved library and search identities."""
from contextlib import closing, contextmanager
import json
from functools import partial
from dataclasses import dataclass
import os
import re
from pathlib import Path
import sqlite3


def error(code):
    return {"status": "ERROR", "error_code": code}


def settings(path):
    try:
        info = path.lstat()
        if path.is_symlink():
            return {}
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            return {}
        value = json.loads(path.read_text())
        return value if isinstance(value, dict) else {}
    except (ValueError, OSError):
        return {}


@contextmanager
def workspace(service, policy):
    from .collections import CollectionStore
    from .personal_delivery import DeliveryService, DeliveryWindowReferenceVerifier, PersonalCollectionWorkspace
    from .personal_library_registry import PersonalLibraryRegistry
    from .personal_library_jobs import JobStore

    state = service.state
    with closing(PersonalLibraryRegistry(state / "registry")) as db, closing(JobStore(state / "jobs")) as jobs:
        view = DeliveryService(state, db, jobs, service.client, allowed=service.allowed,
                               desktop=False, session_policy=policy)
        verifier = DeliveryWindowReferenceVerifier(view)
        with closing(CollectionStore(state / "collections.sqlite3", window_reference_verifier=verifier)) as store:
            yield PersonalCollectionWorkspace(store, view, verifier), {
                item.library_id for item in db.libraries()
                if policy.allows_library(item.library_id) and view.is_authorized(item)}


def _visible(store, col, allowed):
    refs = store.list_window_references(col.collection_id, limit=100)
    if not refs or store.list_window_references(col.collection_id, limit=1, offset=100):
        return None
    hits = []
    for ref in refs:
        key = ref.hit_key
        library = key.query_id.removeprefix("personal:")
        if not key.query_id.startswith("personal:") or library not in allowed:
            return None
        hits.append(dict(library_id=library, generation=key.generation_id,
                         occurrence_id=key.occurrence_id, window_fingerprint=key.window_fingerprint,
                         start_pts=key.start_pts, end_pts_exclusive=key.end_pts_exclusive,
                         timebase_num=key.timebase_num, timebase_den=key.timebase_den))
    return dict(collection_id=col.collection_id, title=col.title, hits=hits, count=len(hits))


def _collections(store):
    offset = 0
    while page := store.list_collections(limit=100, offset=offset):
        yield from page
        offset += len(page)


def _key(hit):
    return tuple(hit[k] for k in ("library_id", "generation", "occurrence_id", "window_fingerprint"))


def existing_collection(store, matches, allowed, hits):
    if len(matches) != 1:
        return error("COLLECTION_NAME_IN_USE")
    prior = _visible(store, matches[0], allowed)
    if not prior or list(map(_key, prior["hits"])) != list(map(_key, hits)):
        return error("COLLECTION_NAME_IN_USE")
    return dict(status="OK", collection_id=matches[0].collection_id, count=len(hits), created=False)


def save(workspace_scope, title, query, hits):
    ws, allowed = workspace_scope
    if not hits or any(h["library_id"] not in allowed for h in hits):
        return error("LIBRARY_SCOPE_DENIED")
    with ws.store.atomic_batch():
        existing = [c for c in _collections(ws.store) if c.title == title.strip()]
        if existing:
            return existing_collection(ws.store, existing, allowed, hits)
        col = ws.store.create(title)
        for hit in hits:
            ws.add_window_reference(col.collection_id, dict(hit, query=query))
        return dict(status="OK", collection_id=col.collection_id, count=len(hits), created=True)


def collection_page(store, allowed, offset):
    items = []
    for col in _collections(store):
        summary = _visible(store, col, allowed)
        if summary:
            summary.pop("hits")
            items.append(summary)
        if len(items) > offset + 50:
            break
    return dict(status="OK", collections=items[offset:offset+50], has_more=len(items)>offset+50)


@dataclass(frozen=True)
class Management:
    service: object
    policy: object
    path: Path

    def permitted(self, grant):
        return settings(self.path).get(grant) is True

    def write(self, search, title, **args):
        from .personal_shortlist import shortlist
        if not self.permitted("collection_write"):
            return error("COLLECTION_ACCESS_DENIED")
        result = shortlist(search, **args)
        if result["status"] != "OK":
            return result
        if not self.permitted("collection_write"):
            return error("COLLECTION_ACCESS_DENIED")
        with workspace(self.service, self.policy) as scope:
            return save(scope, title, args["english_query"], result["hits"])

    def read(self, collection_id=None, offset=0):
        if not self.permitted("collection_read"):
            return error("COLLECTION_ACCESS_DENIED")
        with workspace(self.service, self.policy) as (ws, allowed):
            if collection_id is None:
                return collection_page(ws.store, allowed, offset)
            item = _visible(ws.store, ws.store.get(collection_id), allowed)
            return dict(status="OK", **item) if item else error("COLLECTION_NOT_FOUND")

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


def collection_call(handler, **args):
    try:
        return handler(**args)
    except (ValueError, KeyError, OSError, sqlite3.Error):
        return error("COLLECTION_NOT_FOUND" if "collection_id" in args else "COLLECTION_UNAVAILABLE")


def attach_management(handlers, service, policy, path):
    manager = Management(service, policy, path)
    if folder_rules(path):
        for name in ("library_folders", "library_register", "library_index", "library_cancel", "library_retry"):
            handlers[name] = partial(folder_operation, manager, name)
    if manager.permitted("collection_read"):
        handlers["collection_list"] = partial(collection_call, manager.read)
        handlers["collection_detail"] = partial(collection_call, manager.read)
    if manager.permitted("collection_write"):
        handlers["collection_save"] = partial(collection_call, partial(manager.write, handlers["library_search"]))


def _check_location(path, state, allowed):
    if allowed is not None and path != allowed:
        raise ValueError("LIBRARY_SCOPE_DENIED")
    if path.is_relative_to(state) or state.is_relative_to(path):
        raise ValueError("LIBRARY_SCOPE_DENIED")


def pinned_folder(rule, state, allowed):
    path = Path(rule["path"])
    _check_location(path, state, allowed)
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError("LIBRARY_SCOPE_DENIED")
    if not path.is_dir():
        raise ValueError("LIBRARY_OFFLINE")
    info = path.lstat()
    if (info.st_dev, info.st_ino) != (rule["device"], rule["inode"]):
        raise ValueError("LIBRARY_OFFLINE")
    return path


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


def folder_rules(path):
    folders = settings(path).get("folders", {})
    if not isinstance(folders, dict):
        return {}
    valid = all(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", alias) and isinstance(rule, dict)
                for alias, rule in folders.items())
    return folders if valid else {}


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


def discover_registered(state, config, allowed):
    """Private launcher opt-in. Never expand a running MCP session."""
    from .personal_library_registry import PersonalLibraryRegistry

    roots = {_discovery_root(rule, state, allowed) for rule in folder_rules(config).values()}
    roots.discard(None)
    if not roots:
        return set()
    with closing(PersonalLibraryRegistry(state / "registry")) as db:
        return {item.library_id for item in db.libraries() if Path(item.root_path) in roots}


def _discovery_root(rule, state, allowed):
    if rule.get("discover") is not True:
        return None
    try:
        return pinned_folder(rule, state, allowed)
    except (KeyError, ValueError, OSError, TypeError):
        return None
