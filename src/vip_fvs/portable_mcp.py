"""Compose read capabilities without extending the writable library registry."""
from copy import copy

from . import portable_catalog as catalog
from ._personal_mcp_errors import PersonalMcpDomainError
from .personal_library_publication import PublicationDigestMismatch, completed_generation, search
from .personal_mcp_search import McpSessionScope, mcp_list_libraries, mcp_search
from .personal_overview import overview

_VISUAL = ("library_filmstrip", "library_contact_sheet")


class _ReadRegistry:
    def __init__(self, live, readers):
        self.live, self.readers = live, readers

    def libraries(self):
        return [*self.live.libraries(), *self.readers.values()]

    def get(self, key):
        return self.readers.get(key) or self.live.get(key)


def _live_visual(view, ids, ctx):
    op, args = ctx.operation, ctx.args
    key = args["library_id"]
    result = overview(view, ids, op, args, policy=getattr(ctx, "effective_policy", None))
    generation = completed_generation(view.index, key, view.jobs)[0].sha256
    if not view.is_authorized(view.registry.get(key)):
        raise ValueError("LIBRARY_SCOPE_DENIED")
    if generation != args["generation"]:
        raise PersonalMcpDomainError("STALE_GENERATION")
    return result


def _reader_detail(view, readers, ctx):
    op, args = ctx.operation, ctx.args
    key = args["library_id"]
    root = catalog.open_reader(view.state.parent, key, mcp=True, visual=op in _VISUAL)
    if op in _VISUAL:
        result = overview(view, readers, op, args, snapshot=root, policy=getattr(ctx, "effective_policy", None))
    else:
        manifest, identity, _ = catalog.inspect(root)
        result = dict(status="OK", library_id=key, state="COMPLETE", can_index=False,
                      generation=manifest.sha256, portable=True, total=len(identity.expected_coverage))
    return result


def _combined_search(workspace, readers, policy):
    def combined(index, alias, jobs, client, query, **options):
        if alias in readers:
            try:
                root = catalog.open_reader(workspace, alias, mcp=True)
            except (OSError, ValueError, catalog.ps.InvalidSignature, KeyError) as exc:
                raise PublicationDigestMismatch("LIBRARY_INDEX_VERIFICATION_FAILED") from exc
            return catalog.search(root, alias, client, query, **options)
        return search(index, alias, jobs, client, query, include_relative_path=policy.allow_relative_path, **options)

    return combined


def _single_reader(workspace, key, policy):
    if not isinstance(key, str) or not policy.allows_portable_library(key):
        return {}
    item = catalog.get_reader(workspace, key)
    if item is not None and item.search:
        return {key: item}
    return {}


def _authorized_readers(workspace, key, policy):
    if key is not None:
        return _single_reader(workspace, key, policy)
    return {k: v for k, v in catalog.listing(workspace).items()
            if v.search and policy.allows_portable_library(k)}


def _run_reader_dispatch(view, ids, readers, ctx):
    op, args, policy = ctx.operation, ctx.args, ctx.session_policy
    workspace = view.state.parent

    def authorized(item):
        if isinstance(item, catalog.Reader):
            return catalog.get_reader(workspace, item.library_id) == item
        return view.is_authorized(item)

    service = copy(view)
    service.registry = _ReadRegistry(view.registry, readers)
    service.is_authorized = authorized
    scope = McpSessionScope(frozenset(ids).union(readers), policy.session_id, policy.allow_relative_path)
    if op == "library_list":
        result = mcp_list_libraries(service, scope, args)
    elif op == "library_search":
        result = mcp_search(service, scope, _combined_search(workspace, readers, policy), args)
    else:
        result = _reader_detail(view, readers, ctx)
    if not all(authorized(item) for item in readers.values()):
        raise ValueError("LIBRARY_SCOPE_DENIED")
    return result


def dispatch(view, ids, ctx):
    op, args, policy = ctx.operation, ctx.args, ctx.session_policy
    if op not in (*_VISUAL, "library_list", "library_status", "library_search"):
        return None
    key = args.get("library_id")
    if isinstance(key, str) and key in ids:
        return _live_visual(view, ids, ctx) if op in _VISUAL else None
    # A root-scoped client must not enumerate or route through imported readers.
    if getattr(view, "allowed", None) is not None:
        if key is not None or op in _VISUAL:
            raise ValueError("LIBRARY_SCOPE_DENIED")
        return None
    readers = _authorized_readers(view.state.parent, key, policy)
    if not readers:
        if op in _VISUAL:
            raise ValueError("LIBRARY_SCOPE_DENIED")
        return None
    return _run_reader_dispatch(view, ids, readers, ctx)
