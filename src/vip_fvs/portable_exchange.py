"""Single-writer, immutable local handoff. The transport is external to VIP."""
import argparse
import json
import os
from pathlib import Path
import shutil
import tempfile
import zipfile

from . import portable_backup as vault, portable_snapshot as ps
from .personal_library_registry import LibraryId


def unpack(archive, public, destination):
    """Authenticate the inventory before copying any payload, then validate the reader."""
    with ps.member(archive.parent, archive.name) as stream, zipfile.ZipFile(stream) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or any(
                i.compress_type != zipfile.ZIP_STORED or i.file_size != i.compress_size
                for i in z.infolist()):
            raise ValueError("INVALID_PACKAGE")
        if z.getinfo("snapshot.json").file_size > ps.LIMIT or z.getinfo("signature").file_size != 64:
            raise ValueError("INVALID_MANIFEST")
        raw = z.read("snapshot.json")
        public.verify(z.read("signature"), ps.DOMAIN + raw)
        doc = json.loads(raw)
        if set(names) != {"signature", "snapshot.json", *doc["files"]}:
            raise ValueError("INVALID_INVENTORY")
        with ps.publish(destination) as root:
            root.mkdir(mode=0o700)
            for name in names:
                target = root.joinpath(*ps.parts(name))
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(name) as src, target.open("xb") as out:
                    shutil.copyfileobj(src, out)
            ps.verify(root, public)
            return ps.validate_reader(root, doc["library"])


def pack(root, public, outbox):
    doc = ps.verify(root, public)
    LibraryId(doc["library"])
    ps.validate_reader(root, doc["library"])
    digest = ps.transfer(root, "snapshot.json")
    target = outbox / f'VIP-{doc["library"]}-v{doc["sequence"]:020d}-{digest}.zip'
    if outbox.is_symlink():
        raise ValueError("INVALID_OUTBOX")
    with tempfile.TemporaryDirectory(dir=outbox) as tmp:
        staged = Path(tmp) / "pending"
        if not os.path.lexists(target):
            with zipfile.ZipFile(staged, "x", allowZip64=True) as z:
                for name in sorted(doc["files"]) + ["signature", "snapshot.json"]:
                    with ps.member(root, name) as src, z.open(name, "w", force_zip64=True) as out:
                        shutil.copyfileobj(src, out)
        with tempfile.TemporaryDirectory() as check:
            copy = Path(check) / "check"
            unpack(staged if staged.exists() else target, public, copy)
            if ps.transfer(copy, "snapshot.json") != digest:
                raise ValueError("PACKAGE_CONFLICT")
        if staged.exists():
            ps._rename_new(staged, target)
    return target


def publish_latest(backups, library, outbox):
    LibraryId(library)
    public = ps.Ed25519PublicKey.from_public_bytes(bytes.fromhex(ps.read(backups, "public").decode().strip()))
    base = backups / library
    version = vault.status(base, public)["versions"][0]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "snapshot"
        if vault.extract(base, public, version, root)["library"] != library:
            raise ValueError("LIBRARY_MISMATCH")
        return pack(root, public, outbox)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    publish = commands.add_parser("publish")
    publish.add_argument("backups", type=Path)
    publish.add_argument("outbox", type=Path)
    publish.add_argument("libraries", nargs="+")
    receive = commands.add_parser("receive")
    receive.add_argument("archive", type=Path)
    receive.add_argument("destination", type=Path)
    receive.add_argument("--public", required=True)
    args = parser.parse_args()
    if args.action == "publish":
        for library in args.libraries:
            print(publish_latest(args.backups, library, args.outbox))
    else:
        key = ps.Ed25519PublicKey.from_public_bytes(bytes.fromhex(args.public))
        print(json.dumps(unpack(args.archive, key, args.destination)))


if __name__ == "__main__":
    main()
