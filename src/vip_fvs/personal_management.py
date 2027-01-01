"""Authorized MCP views of the shared desktop collection database."""
from contextlib import closing, contextmanager
from functools import partial
from dataclasses import dataclass
from pathlib import Path
import sqlite3

from ._personal_mcp_session import PersonalMcpSessionPolicy
from .personal_folder_access import discover_registered as discover_registered
from .personal_folder_access import error, folder_rules, settings
from .personal_index_control import FolderManager, folder_operation
from .personal_mcp_cursor import (
    DEFAULT_LIST_LIMIT,
    CursorContext,
    collection_list_generation,
    cursor_error_code,
    paginate_items,
    parse_page_request,
    resolve_client_id,
)

_GRANT_CAPABILITY = {
    "collection_read": "allow_collection_read",
    "collection_write": "allow_collection_write",
}


def _policy_allows(policy, attr: str) -> bool:
    return isinstance(policy, PersonalMcpSessionPolicy) and getattr(policy, attr, False) is True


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

        def live_ids(requested=None):
            return {
                item.library_id for item in db.libraries()
                if (requested is None or item.library_id in requested)
                and policy.allows_library(item.library_id) and view.is_authorized(item)
            }

        with closing(CollectionStore(state / "collections.sqlite3", window_reference_verifier=verifier)) as store:
            yield PersonalCollectionWorkspace(store, view, verifier), live_ids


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
        hits.append(dict(library_id=library, generation=key.snapshot_sha256,
                         occurrence_id=key.occurrence_id, window_fingerprint=key.window_fingerprint,
                         stream_index=key.stream_index,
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


def existing_collection(visible_matches, hits):
    if len(visible_matches) != 1:
        return error("COLLECTION_NAME_IN_USE")
    prior = visible_matches[0]
    if list(map(_key, prior["hits"])) != list(map(_key, hits)):
        return error("COLLECTION_NAME_IN_USE")
    return {
        "status": "OK",
        "collection_id": prior["collection_id"],
        "count": len(hits),
        "created": False,
    }


class _SaveDenied(Exception):
    """Escape the atomic batch so a late revocation rolls back every reference."""


def _create_collection(ws, title, query, hits):
    from .collections import owner_scope_for_libraries

    owner_scope = owner_scope_for_libraries(hit["library_id"] for hit in hits)
    col = ws.store.create(title, owner_scope=owner_scope)
    for hit in hits:
        ws.add_window_reference(col.collection_id, dict(hit, query=query))
    return {
        "status": "OK",
        "collection_id": col.collection_id,
        "count": len(hits),
        "created": True,
    }


def _visible_matches(store, title_matches, allowed):
    return [
        summary
        for col in title_matches
        if (summary := _visible(store, col, allowed))
    ]


def save(workspace_scope, title, query, hits, *, can_write=None):
    ws, live_ids = workspace_scope
    requested = {hit["library_id"] for hit in hits}

    def check_access():
        if can_write is not None and not can_write():
            raise _SaveDenied("COLLECTION_ACCESS_DENIED")
        if not requested or requested != live_ids(requested):
            raise _SaveDenied("LIBRARY_SCOPE_DENIED")

    try:
        check_access()
        with ws.store.atomic_batch():
            title_matches = [c for c in _collections(ws.store) if c.title == title.strip()]
            check_access()
            visible_matches = _visible_matches(ws.store, title_matches, live_ids()) if title_matches else []
            if visible_matches:
                result = existing_collection(visible_matches, hits)
            else:
                check_access()
                result = _create_collection(ws, title, query, hits)
            check_access()
            return result
    except _SaveDenied as exc:
        return error(exc.args[0])


def _visible_collections(store, allowed):
    return [summary for col in _collections(store) if (summary := _visible(store, col, allowed))]


def _collection_context(service, policy, allowed) -> CursorContext:
    return CursorContext(
        operation="collection_list",
        client_id=resolve_client_id(
            getattr(service, "client", None),
            getattr(policy, "session_id", None),
        ),
        scope=tuple(sorted(allowed)),
    )


def collection_page(store, allowed, request, context):
    visible = _visible_collections(store, allowed)
    generation = collection_list_generation(visible)
    summaries = [{k: item[k] for k in ("collection_id", "title", "count")} for item in visible]
    page = paginate_items(summaries, context, generation, request)
    return {
        "status": "OK",
        "collections": page["items"],
        "next_cursor": page["next_cursor"],
        "has_more": page["has_more"],
        "total": page["total"],
    }


def _collection_detail(store, collection_id, allowed):
    item = _visible(store, store.get(collection_id), allowed)
    return dict(status="OK", **item) if item else error("COLLECTION_NOT_FOUND")


def _checked_detail(result, readers, root):
    from . import portable_catalog as pc
    snapshots = {}
    for hit in result.get("hits", []):
        alias = hit["library_id"]
        if alias in readers:
            if alias not in snapshots:
                path = pc.open_reader(root.parent, alias, mcp=True)
                snapshots[alias] = pc.inspect(path)[0].sha256
            if snapshots[alias] != hit["generation"]:
                return error("STALE_LIBRARY_GENERATION")
    return result


def _permitted_readers(service, policy):
    root = getattr(service, "state", None)
    if not isinstance(root, Path):
        return {}
    if getattr(service, "allowed", None) is not None:
        return {}
    from . import portable_catalog as pc
    return {
        k: v.active for k, v in pc.listing(root.parent).items()
        if v.search and policy.allows_library(k)
    }


@dataclass(frozen=True)
class Management:
    service: object
    policy: object
    path: Path

    def permitted(self, grant):
        capability = _GRANT_CAPABILITY.get(grant)
        if capability is None or not _policy_allows(self.policy, capability):
            return False
        return settings(self.path).get(grant) is True

    def write(self, search, title, **args):
        from .personal_shortlist import shortlist
        if not self.permitted("collection_write"):
            return error("COLLECTION_ACCESS_DENIED")
        result = shortlist(search, **args)
        if not self.permitted("collection_write"):
            return error("COLLECTION_ACCESS_DENIED")
        if result["status"] != "OK":
            return result
        with workspace(self.service, self.policy) as scope:
            return save(scope, title, args["english_query"], result["hits"],
                        can_write=partial(self.permitted, "collection_write"))

    def read(self, collection_id=None, limit=DEFAULT_LIST_LIMIT, cursor=None):
        if not self.permitted("collection_read"):
            return error("COLLECTION_ACCESS_DENIED")
        with workspace(self.service, self.policy) as (ws, live_ids):
            root = getattr(self.service, "state", None)
            live = live_ids()
            readers = _permitted_readers(self.service, self.policy)
            allowed = live.union(readers)
            if collection_id is None:
                request = parse_page_request(limit, cursor)
                context = _collection_context(self.service, self.policy, allowed)
                result = collection_page(ws.store, allowed, request, context)
            else:
                result = _collection_detail(ws.store, collection_id, allowed)
                result = _checked_detail(result, readers, root)
            if (readers != _permitted_readers(self.service, self.policy)
                    or live != live_ids() or not self.permitted("collection_read")):
                return error("COLLECTION_ACCESS_DENIED")
            return result

_COLLECTION_SAVE_DOMAIN_ERRORS = frozenset({
    "LIBRARY_OFFLINE",
    "STALE_GENERATION",
    "WINDOW_TIMING_MISMATCH",
})


def _domain_save_error(exc):
    if type(exc) is not ValueError or len(exc.args) != 1:
        return None
    code = exc.args[0]
    if type(code) is not str:
        return None
    return code if code in _COLLECTION_SAVE_DOMAIN_ERRORS else None


def _is_collection_not_found(exc):
    if type(exc) is not ValueError or len(exc.args) != 1:
        return False
    return type(exc.args[0]) is str and exc.args[0] == "COLLECTION_NOT_FOUND"


def _collection_error_code(exc):
    return cursor_error_code(exc) or _domain_save_error(exc) or "COLLECTION_UNAVAILABLE"


def collection_call(handler, **args):
    try:
        return handler(**args)
    except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
        if args.get("collection_id") is not None:
            return error("COLLECTION_NOT_FOUND" if _is_collection_not_found(exc) else "COLLECTION_UNAVAILABLE")
        return error(_collection_error_code(exc))


_FOLDER_MANAGEMENT_OPS = (
    "library_folders",
    "library_register",
    "library_index",
    "library_cancel",
    "library_retry",
)


def _attach_folder_handlers(handlers, service, policy, path):
    if not _policy_allows(policy, "allow_library_management") or not folder_rules(path):
        return
    folders = FolderManager(service, policy, path)
    for name in _FOLDER_MANAGEMENT_OPS:
        handlers[name] = partial(folder_operation, folders, name)


def attach_management(handlers, service, policy, path):
    manager = Management(service, policy, path)
    _attach_folder_handlers(handlers, service, policy, path)
    if manager.permitted("collection_read"):
        handlers["collection_list"] = partial(collection_call, manager.read)
        handlers["collection_detail"] = partial(collection_call, manager.read)
    if manager.permitted("collection_write") and "library_search" in handlers:
        handlers["collection_save"] = partial(collection_call, partial(manager.write, handlers["library_search"]))
