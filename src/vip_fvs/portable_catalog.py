"""Local, read-only library registrations. Grants never travel in an export."""
import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from . import portable_snapshot as ps
from . import portable_store as store
from ._personal_mcp_errors import PersonalMcpDomainError
from .personal_library_registry import LibraryId


@dataclass(frozen=True)
class Reader:
    library_id: str
    name: str
    search: bool
    visual: bool
    active: str

    @property
    def revision(self) -> str:
        """Identity of the displayed reader and grants, never an access token."""
        snapshot = (self.library_id, self.active, self.name, self.search, self.visual)
        return hashlib.sha256(json.dumps(snapshot, separators=(",", ":")).encode()).hexdigest()


def _directory(workspace):
    path = workspace / "readers"
    if path.is_symlink():
        raise ValueError("UNSAFE_STORE")
    return path


def _base(workspace, alias):
    LibraryId(alias)
    return _directory(workspace) / alias


def _alias(public, library, recovery=""):
    LibraryId(library)
    return "lib_" + hashlib.sha256(public.public_bytes_raw() + library.encode() + recovery.encode()).hexdigest()[:32]


def _reader_from_state(alias, state, public):
    if not isinstance(state, dict) or state.get("registered") is not True:
        return None
    recovery = state.get("recovery", "")
    name, active = state["name"], state["active"]
    if not all(isinstance(value, str) for value in (recovery, name, active)):
        return None
    if not name.strip() or not name.isprintable() or len(name) > 100:
        return None
    if not re.fullmatch("[0-9a-f]{64}", active):
        return None
    if type(state["search"]) is not bool or type(state["visual"]) is not bool:
        return None
    if state["visual"] and not state["search"]:
        return None
    if alias != _alias(public, state["library"], recovery):
        return None
    return Reader(alias, name, state["search"] is True, state["visual"] is True, active)


def _load_reader(base):
    if base.is_symlink() or not base.is_dir():
        return None
    try:
        state, public = store._load(base)
        return _reader_from_state(base.name, state, public)
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return None


def get_reader(workspace, alias):
    _directory(workspace)
    try:
        base = _base(workspace, alias)
    except ValueError:
        return None
    return _load_reader(base)


def listing(workspace):
    directory = _directory(workspace)
    if not directory.exists():
        return {}
    result = {}
    for base in directory.glob("lib_*"):
        entry = _load_reader(base)
        if entry is not None:
            result[entry.library_id] = entry
    return result


def grants(workspace):
    return frozenset(k for k, item in listing(workspace).items() if item.search)


def register(workspace, source, public, name, search=False, visual=False, *, restore=False):
    if not name.strip() or not name.isprintable() or len(name) > 100:
        raise ValueError("INVALID_NAME")
    library = ps.verify(source, public)["library"]
    recovery = ps.transfer(source, "snapshot.json") if restore else ""
    alias = _alias(public, library, recovery)
    base = _base(workspace, alias)
    base.parent.mkdir(mode=0o700, exist_ok=True)
    if not os.path.lexists(base):
        store.pair(base, public, library)
    with store._writer(base) as (state, pinned):
        if pinned.public_bytes_raw() != public.public_bytes_raw() or state["library"] != library:
            raise ValueError("WRONG_PUBLISHER")
        state.update(recovery=recovery, registered=True, name=name.strip(), search=search is True,
                     visual=search is True and visual is True)
        store._activate(base, source, state, pinned)
        store._save(base, state)
    return alias


def set_permissions(workspace, alias, search, visual, *, expected_revision, remove=False):
    base = _base(workspace, alias)
    with store._writer(base) as (state, public):
        reader = _reader_from_state(alias, state, public)
        if reader is None:
            raise ValueError("LIBRARY_SCOPE_DENIED")
        if type(expected_revision) is not str or expected_revision != reader.revision:
            raise ValueError("STALE_LIBRARY_GENERATION")
        state.update(registered=not remove, search=not remove and search is True,
                     visual=not remove and search is True and visual is True)
        store._save(base, state)


def open_reader(workspace, alias, *, mcp=False, visual=False):
    entry = get_reader(workspace, alias)
    if not entry or (mcp and (not entry.search or (visual and not entry.visual))):
        raise ValueError("LIBRARY_SCOPE_DENIED")
    root, _ = store.current(_base(workspace, alias))
    if root.name != entry.active:
        raise PersonalMcpDomainError("STALE_LIBRARY_GENERATION")
    return root


def inspect(root):
    library = json.loads(ps.read(root, "snapshot.json"))["library"]
    return ps.inspect(root, library)


def search(root, alias, client, query, *, top_k, mode="MOMENT", offset=0, _prefix=0,
           include_relative_path=False, expand_terms=False):
    from . import personal_library_publication as pub
    plan = pub._query_plan(query, top_k, expand_terms)
    pub._validate_search_options(mode, offset, include_relative_path)
    with pub._publication_read():
        manifest, identity, matrix = inspect(root)
    pub._validate_search_profile(identity, client)
    return pub._rank_query(alias, query, manifest, identity, matrix, client, plan,
                           top_k + _prefix, mode, offset, include_relative_path)
