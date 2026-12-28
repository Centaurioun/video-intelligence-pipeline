"""Authorized MCP views of the shared desktop collection database."""
from contextlib import closing, contextmanager
from functools import partial
from dataclasses import dataclass
from pathlib import Path
import sqlite3

from .personal_folder_access import discover_registered as discover_registered
from .personal_folder_access import error, folder_rules, settings
from .personal_index_control import FolderManager, folder_operation


@contextmanager
def workspace_for_view(view, allowed):
    from .collections import CollectionStore
    from .personal_delivery import DeliveryWindowReferenceVerifier, PersonalCollectionWorkspace

    verifier = DeliveryWindowReferenceVerifier(view)
    with closing(CollectionStore(view.state / "collections.sqlite3", window_reference_verifier=verifier)) as store:
        yield PersonalCollectionWorkspace(store, view, verifier), allowed


@contextmanager
def workspace(service, policy):
    from .personal_delivery import DeliveryService
    from .personal_library_registry import PersonalLibraryRegistry
    from .personal_library_jobs import JobStore
    from ._personal_request_context import PersonalRequestContext

    state = service.state
    with closing(PersonalLibraryRegistry(state / "registry")) as db, closing(JobStore(state / "jobs")) as jobs:
        view = DeliveryService(
            state, db, jobs, service.client, allowed=service.allowed,
            desktop=False, session_policy=policy, request_context=PersonalRequestContext(),
        )
        allowed = {
            item.library_id for item in db.libraries()
            if policy.allows_library(item.library_id) and view.is_authorized(item)
        }
        with workspace_for_view(view, allowed) as scope:
            yield scope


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
    verified = ws.prepare_verified_window_references(hits, query)
    with ws.store.atomic_batch():
        existing = [c for c in _collections(ws.store) if c.title == title.strip()]
        if existing:
            return existing_collection(ws.store, existing, allowed, hits)
        col = ws.store.create(title)
        ws.store.add_verified_window_references(col.collection_id, verified)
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

    def _write_composite(self, title, **args):
        from .personal_delivery import _invoke_personal_mcp_on_view, _open_personal_mcp_view
        from .personal_shortlist import shortlist
        from ._personal_request_context import PersonalRequestContext

        with _open_personal_mcp_view(
            self.service.state, self.service.client, self.service.allowed, self.policy,
            request_context=PersonalRequestContext(),
        ) as (view, ids):
            search_fn = lambda **kw: _invoke_personal_mcp_on_view(
                view, ids, "library_search", kw, session_policy=self.policy,
            )
            result = shortlist(search_fn, **args)
            if result["status"] != "OK":
                return result
            if not self.permitted("collection_write"):
                return error("COLLECTION_ACCESS_DENIED")
            with workspace_for_view(view, set(ids)) as scope:
                return save(scope, title, args["english_query"], result["hits"])

    def write(self, search, title, **args):
        from .personal_shortlist import shortlist
        if not self.permitted("collection_write"):
            return error("COLLECTION_ACCESS_DENIED")
        if search is None:
            return self._write_composite(title, **args)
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

def collection_call(handler, **args):
    try:
        return handler(**args)
    except (ValueError, KeyError, OSError, sqlite3.Error):
        return error("COLLECTION_NOT_FOUND" if "collection_id" in args else "COLLECTION_UNAVAILABLE")


def attach_management(handlers, service, policy, path):
    manager = Management(service, policy, path)
    if folder_rules(path):
        folders = FolderManager(service, policy, path)
        for name in ("library_folders", "library_register", "library_index", "library_cancel", "library_retry"):
            handlers[name] = partial(folder_operation, folders, name)
    if manager.permitted("collection_read"):
        handlers["collection_list"] = partial(collection_call, manager.read)
        handlers["collection_detail"] = partial(collection_call, manager.read)
    if manager.permitted("collection_write"):
        handlers["collection_save"] = partial(collection_call, partial(manager.write, None))
