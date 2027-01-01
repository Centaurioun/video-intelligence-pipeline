"""Local CLI for paired snapshot transfer and media-independent discovery."""
import argparse
import contextlib
import json
from pathlib import Path
import uuid

from . import personal_library_publication as pub
from . import portable_snapshot as ps


def search(root, public, query, socket_path, mode="MOMENT", top_k=10):
    from .personal_model_client import PersonalModelExecutionClient
    from .personal_production import production_release
    pub.validate_library_query(query, top_k)
    pub._validate_search_mode(mode)
    doc = ps.verify(root, public)
    library = doc["library"]
    ps.validate_reader(root, library)
    manifest, identity, matrix = ps.inspect(root, library)
    with contextlib.closing(PersonalModelExecutionClient(
        socket_path, production_release(), client_id="reader-" + uuid.uuid4().hex
    )) as client:
        pub._validate_search_profile(identity, client)
        scores = pub._similarities(matrix, client, query)
    hits, total = pub._select_hits(pub._ranked_windows(identity, scores), top_k, mode)
    images = {}
    for _, entry, _ in ps.preview_entries(
        root, library, manifest, identity, signed_files=doc["files"]
    ):
        images.setdefault(entry["window_fingerprint"], []).append({
            "pts": entry["pts"], "profile": entry["profile"], "image": f'preview-cache/{library}/{entry["rel_path"]}'})
    for hit in hits:
        hit["previews"] = sorted(images.get(hit["window_fingerprint"], []), key=lambda x: x["pts"])
    return dict(library=library, generation=manifest.sha256, coverage=manifest.coverage_state,
                total=total, hits=hits)


def combine(groups, limit):
    """Each reader already enforced the same production embedding and window profile."""
    libraries = {}
    hits = []
    for group in groups:
        library = group["library"]
        if library in libraries:
            raise ValueError("DUPLICATE_LIBRARY")
        libraries[library] = {k: group[k] for k in ("generation", "coverage", "total")}
        hits.extend(dict(hit, library=library) for hit in group["hits"])
    hits.sort(key=lambda h: (-h["score"], h["library"], h["window_fingerprint"], h["occurrence_id"]))
    return dict(libraries=libraries, total=sum(item["total"] for item in libraries.values()),
                hits=[dict(hit, rank=i) for i, hit in enumerate(hits[:limit], 1)])


def query_all(readers, query, socket, mode, limit):
    """Search explicitly paired readers only. Report offline inputs by position."""
    from . import portable_store as store
    groups = []
    unavailable = []
    for position, base in enumerate(readers, 1):
        try:
            root, public = store.current(base)
        except FileNotFoundError:
            unavailable.append(position)
            continue
        groups.append(search(root, public, query, socket, mode, limit))
    if not groups:
        raise ValueError("NO_AVAILABLE_READERS")
    return dict(combine(groups, limit), unavailable_readers=unavailable)


def _managed(args):
    from . import portable_store as store
    base = args.reader
    if args.action == "pair":
        public = ps.Ed25519PublicKey.from_public_bytes(bytes.fromhex(args.public))
        store.pair(base, public, args.library)
        return {"paired": args.library}
    if args.action == "checkpoint":
        key = ps.Ed25519PrivateKey.from_private_bytes(ps.read(args.key.parent, args.key.name, 32))
        return str(store.checkpoint(base, args.state, key))
    if args.action == "activate":
        return str(store.activate(base, args.snapshot))
    if args.action == "versions":
        return store.recoverable(base)
    if args.action == "restore":
        return str(store.restore(base, args.digest))
    if len(base) > 1:
        return query_all(base, args.query, args.socket, args.mode, args.limit)
    root, public = store.current(base[0])
    return search(root, public, args.query, args.socket, args.mode, args.limit)


def _query_options(p):
    p.add_argument("--socket", type=Path, required=True)
    p.add_argument("--query", required=True)
    p.add_argument("--mode", choices=("VIDEO", "MOMENT"), default="MOMENT")
    p.add_argument("--limit", default=10, type=int)


def _reader_commands(commands):
    for name in ("pair", "checkpoint", "activate", "versions", "restore", "query"):
        parser = commands.add_parser(name)
        parser.add_argument("--reader", type=Path, required=True,
                            action="append" if name == "query" else "store")
        if name == "pair":
            parser.add_argument("--public", required=True)
            parser.add_argument("--library", required=True)
        if name == "checkpoint":
            parser.add_argument("--state", type=Path, required=True)
            parser.add_argument("--key", type=Path, required=True)
        if name == "activate":
            parser.add_argument("--snapshot", type=Path, required=True)
        if name == "restore":
            parser.add_argument("--digest", required=True)
        if name == "query":
            _query_options(parser)


def _snapshot_commands(commands):
    for action in ("keygen", "export", "import", "search", "backup", "history"):
        p = commands.add_parser(action)
        if action in ("keygen", "export"):
            p.add_argument("--key", type=Path, required=True)
        else:
            p.add_argument("--public", required=True, help="Independently paired public key hex")
        if action not in ("keygen", "history"):
            p.add_argument("--snapshot", type=Path, required=True,
                           action="append" if action == "search" else "store")
        if action in ("history", "backup"):
            p.add_argument("--store", required=True, type=Path)
        if action in ("export", "import", "history", "backup"):
            p.add_argument("--library", required=True)
        if action == "export":
            p.add_argument("--sequence", type=int, default=1)
            p.add_argument("--state", required=True, type=Path)
            p.add_argument("--no-previews", action="store_true")
        if action == "import":
            p.add_argument("--destination", required=True, type=Path)
        if action == "search":
            _query_options(p)


def _read_snapshot(args):
    public = ps.Ed25519PublicKey.from_public_bytes(bytes.fromhex(args.public))
    if args.action == "backup":
        result = str(ps.backup(args.snapshot, args.store, public, args.library))
    elif args.action == "history":
        result = [str(p) for p in ps.history(args.store, public, args.library)]
    elif args.action == "import":
        result = ps.import_snapshot(args.snapshot, args.destination, public, args.library)
    else:
        groups = [search(root, public, args.query, args.socket, args.mode, args.limit)
                  for root in args.snapshot]
        result = groups[0] if len(groups) == 1 else combine(groups, args.limit)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    _reader_commands(commands)
    _snapshot_commands(commands)
    args = cli.parse_args()
    if hasattr(args, "reader"):
        print(json.dumps(_managed(args)))
        return
    if args.action == "keygen":
        print(ps.new_key(args.key).public_key().public_bytes_raw().hex())
        return
    if args.action == "export":
        key = ps.Ed25519PrivateKey.from_private_bytes(ps.read(args.key.parent, args.key.name, 32))
        result = dict(previews=ps.export_snapshot(
            args.state, args.library, args.snapshot, key, previews=not args.no_previews, sequence=args.sequence))
    else:
        result = _read_snapshot(args)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
