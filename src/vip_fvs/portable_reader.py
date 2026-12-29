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
    library = ps.verify(root, public)["library"]
    manifest, identity, matrix = ps.inspect(root, library)
    with contextlib.closing(PersonalModelExecutionClient(
        socket_path, production_release(), client_id="reader-" + uuid.uuid4().hex
    )) as client:
        pub._validate_search_profile(identity, client)
        scores = pub._similarities(matrix, client, query)
    hits, total = pub._select_hits(pub._ranked_windows(identity, scores), top_k, mode)
    images = {}
    for _, entry, _ in ps.preview_entries(root, library, manifest, identity):
        images.setdefault(entry["window_fingerprint"], []).append({
            "pts": entry["pts"], "profile": entry["profile"], "image": f'preview-cache/{library}/{entry["rel_path"]}'})
    for hit in hits:
        hit["previews"] = sorted(images.get(hit["window_fingerprint"], []), key=lambda x: x["pts"])
    return dict(library=library, generation=manifest.sha256, coverage=manifest.coverage_state,
                total=total, hits=hits)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    for action in ("keygen", "export", "import", "search", "backup", "history"):
        p = commands.add_parser(action)
        if action in ("keygen", "export"):
            p.add_argument("--key", type=Path, required=True)
        else:
            p.add_argument("--public", required=True, help="Independently paired public key hex")
        if action not in ("keygen", "history"):
            p.add_argument("--snapshot", type=Path, required=True)
        if action in ("history", "backup"):
            p.add_argument("--store", required=True, type=Path)
        if action in ("export", "import", "history", "backup"):
            p.add_argument("--library", required=True)
        if action == "export":
            p.add_argument("--state", required=True, type=Path)
            p.add_argument("--no-previews", action="store_true")
        if action == "import":
            p.add_argument("--destination", required=True, type=Path)
        if action == "search":
            p.add_argument("--socket", type=Path, required=True)
            p.add_argument("--query", required=True)
            p.add_argument("--mode", choices=("VIDEO", "MOMENT"), default="MOMENT")
            p.add_argument("--limit", default=10, type=int)
    args = cli.parse_args()
    if args.action == "keygen":
        print(ps.new_key(args.key).public_key().public_bytes_raw().hex())
        return
    if args.action == "export":
        key = ps.Ed25519PrivateKey.from_private_bytes(ps.read(args.key.parent, args.key.name, 32))
        result = dict(previews=ps.export_snapshot(
            args.state, args.library, args.snapshot, key, previews=not args.no_previews))
    else:
        public = ps.Ed25519PublicKey.from_public_bytes(bytes.fromhex(args.public))
        if args.action == "backup":
            result = str(ps.backup(args.snapshot, args.store, public, args.library))
        elif args.action == "history":
            result = [str(p) for p in ps.history(args.store, public, args.library)]
        elif args.action == "import":
            result = ps.import_snapshot(args.snapshot, args.destination, public, args.library)
        else:
            result = search(args.snapshot, public, args.query, args.socket, args.mode, args.limit)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
