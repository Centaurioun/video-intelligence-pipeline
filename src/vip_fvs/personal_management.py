"""Opt-in local management. Only server-resolved library and search identities."""
from contextlib import closing, contextmanager
import json
import os
from pathlib import Path
import sqlite3


def error(code):
    return {"status": "ERROR", "error_code": code}


def settings(path):
    try:
        if path.is_symlink() or path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077:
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


def save(ws, allowed, title, query, hits):
    if not hits or any(h["library_id"] not in allowed for h in hits):
        return error("LIBRARY_SCOPE_DENIED")
    with ws.store.atomic_batch():
        existing = [c for c in _collections(ws.store) if c.title == title.strip()]
        if existing:
            prior = _visible(ws.store, existing[0], allowed)
            if len(existing) != 1 or not prior or list(map(_key, prior["hits"])) != list(map(_key, hits)):
                return error("COLLECTION_NAME_IN_USE")
            return dict(status="OK", collection_id=existing[0].collection_id, count=len(hits), created=False)
        col = ws.store.create(title)
        for hit in hits:
            ws.add_window_reference(col.collection_id, dict(hit, query=query))
        return dict(status="OK", collection_id=col.collection_id, count=len(hits), created=True)


def attach_management(handlers, service, policy, path):
    def invoke(operation, **args):
        permission = "collection_write" if operation == "collection_save" else "collection_read"
        if settings(path).get(permission) is not True:
            return error("COLLECTION_ACCESS_DENIED")
        try:
            if operation == "collection_save":
                from .personal_shortlist import shortlist
                title = args.pop("title")
                result = shortlist(handlers["library_search"], **args)
                if result["status"] != "OK":
                    return result
                if settings(path).get(permission) is not True:
                    return error("COLLECTION_ACCESS_DENIED")
            with workspace(service, policy) as (ws, allowed):
                if operation == "collection_save":
                    return save(ws, allowed, title, args["english_query"], result["hits"])
                if operation == "collection_detail":
                    item = _visible(ws.store, ws.store.get(args["collection_id"]), allowed)
                    return dict(status="OK", **item) if item else error("COLLECTION_NOT_FOUND")
                items = []
                for col in _collections(ws.store):
                    summary = _visible(ws.store, col, allowed)
                    if summary:
                        summary.pop("hits")
                        items.append(summary)
                offset = args.get("offset", 0)
                return dict(status="OK", collections=items[offset:offset+50], has_more=len(items)>offset+50)
        except (ValueError, KeyError, OSError, sqlite3.Error):
            return error("COLLECTION_NOT_FOUND" if operation == "collection_detail" else "COLLECTION_UNAVAILABLE")

    cfg = settings(path)
    if cfg.get("collection_read") is True:
        handlers["collection_list"] = lambda **kw: invoke("collection_list", **kw)
        handlers["collection_detail"] = lambda **kw: invoke("collection_detail", **kw)
    if cfg.get("collection_write") is True:
        handlers["collection_save"] = lambda **kw: invoke("collection_save", **kw)
