"""Authorized MCP views of the shared desktop collection database."""
from contextlib import closing, contextmanager
from functools import partial
from dataclasses import dataclass
from pathlib import Path
import sqlite3

from .personal_folder_access import discover_registered as discover_registered
from .personal_folder_access import error, folder_rules, settings
from .personal_index_control import FolderManager, folder_operation
from .personal_mcp_cursor import (
    CURSOR_ERROR_CODES,
    DEFAULT_LIST_LIMIT,
    CursorContext,
    CursorPageRequest,
    collection_list_generation,
    paginate_cursor_items,
    resolve_client_id,
)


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


@dataclass(frozen=True)
class CollectionPageQuery:
    limit: int = DEFAULT_LIST_LIMIT
    cursor: object = None
    client_id: str = "anonymous"


def _is_visible_summary(row, allowed):
    if not 1 <= row.window_count <= 100:
        return False
    return all(
        qid.startswith("personal:") and qid.removeprefix("personal:") in allowed
        for qid in row.query_ids
    )


def _visible_summaries(store, allowed):
    rows = [row for row in store.list_collection_window_summaries() if _is_visible_summary(row, allowed)]
    items = [
        dict(collection_id=row.collection.collection_id, title=row.collection.title, count=row.window_count)
        for row in rows
    ]
    gen_rows = [
        (row.collection.collection_id, row.collection.title, row.collection.updated_at, row.window_count)
        for row in rows
    ]
    return items, collection_list_generation(gen_rows)


def collection_page(store, allowed, query=CollectionPageQuery()):
    items, generation = _visible_summaries(store, allowed)
    context = CursorContext(
        operation="collection_list",
        client_id=query.client_id,
        scope=tuple(sorted(allowed)),
    )
    request = CursorPageRequest(
        limit=query.limit, cursor=query.cursor, context=context, generation=generation,
    )
    try:
        page, next_cursor, has_more, total = paginate_cursor_items(items, request)
    except ValueError as exc:
        return error(str(exc))
    return dict(status="OK", collections=page, next_cursor=next_cursor, has_more=has_more, total=total)


@dataclass(frozen=True)
class Management:
    service: object
    policy: object
    path: Path

    def permitted(self, grant):
        return settings(self.path).get(grant) is True

    def _client_id(self):
        return resolve_client_id(
            getattr(self.service, "client", None),
            getattr(self.policy, "session_id", None),
        )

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

    def list_collections(self, limit=DEFAULT_LIST_LIMIT, cursor=None):
        if not self.permitted("collection_read"):
            return error("COLLECTION_ACCESS_DENIED")
        with workspace(self.service, self.policy) as (ws, allowed):
            query = CollectionPageQuery(limit=limit, cursor=cursor, client_id=self._client_id())
            return collection_page(ws.store, allowed, query)

    def detail(self, collection_id):
        if not self.permitted("collection_read"):
            return error("COLLECTION_ACCESS_DENIED")
        with workspace(self.service, self.policy) as (ws, allowed):
            item = _visible(ws.store, ws.store.get(collection_id), allowed)
            return dict(status="OK", **item) if item else error("COLLECTION_NOT_FOUND")

    def read(self, collection_id=None, limit=DEFAULT_LIST_LIMIT, cursor=None):
        if collection_id is None:
            return self.list_collections(limit=limit, cursor=cursor)
        return self.detail(collection_id)


def _collection_error_code(exc: Exception, args: dict[str, object]) -> str:
    if isinstance(exc, ValueError) and str(exc) in CURSOR_ERROR_CODES:
        return str(exc)
    return "COLLECTION_NOT_FOUND" if "collection_id" in args else "COLLECTION_UNAVAILABLE"


def collection_call(handler, **args):
    try:
        return handler(**args)
    except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
        return error(_collection_error_code(exc, args))


def attach_management(handlers, service, policy, path):
    manager = Management(service, policy, path)
    if folder_rules(path):
        folders = FolderManager(service, policy, path)
        for name in ("library_folders", "library_register", "library_index", "library_cancel", "library_retry"):
            handlers[name] = partial(folder_operation, folders, name)
    if manager.permitted("collection_read"):
        handlers["collection_list"] = partial(collection_call, manager.list_collections)
        handlers["collection_detail"] = partial(collection_call, manager.detail)
    if manager.permitted("collection_write"):
        handlers["collection_save"] = partial(collection_call, partial(manager.write, handlers["library_search"]))
