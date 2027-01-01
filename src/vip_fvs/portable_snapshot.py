"""Signed, immutable personal snapshots. The recipient pins the public key separately."""
import contextlib
from dataclasses import dataclass
import functools
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import tempfile
from types import MappingProxyType

from cryptography.exceptions import InvalidSignature as InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

DOMAIN = b"vip.personal.snapshot.v1\0"
LIMIT = 64 << 20


def new_key(path):
    key = Ed25519PrivateKey.generate()
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as out:
        out.write(key.private_bytes_raw())
    return key


def parts(name):
    items = name.split("/")
    if any(x in ("", ".", "..") or "\\" in x for x in items):
        raise ValueError("UNSAFE_MEMBER")
    return items


@contextlib.contextmanager
def member(root, name):
    *dirs, leaf = parts(name)
    flags = os.O_RDONLY | os.O_NOFOLLOW
    with contextlib.ExitStack() as stack:
        fd = os.open(root, flags | os.O_DIRECTORY)
        stack.callback(os.close, fd)
        for directory in dirs:
            fd = os.open(directory, flags | os.O_DIRECTORY, dir_fd=fd)
            stack.callback(os.close, fd)
        stream = stack.enter_context(os.fdopen(os.open(
            leaf, flags | os.O_NONBLOCK, dir_fd=fd), "rb"))
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("UNSAFE_MEMBER")
        yield stream


def read(root, name, limit=LIMIT):
    with member(root, name) as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("MEMBER_LIMIT")
    return data


def transfer(root, name, target=None):
    digest = hashlib.sha256()
    with member(root, name) as stream, contextlib.ExitStack() as stack:
        if target:
            path = target.joinpath(*parts(name))
            path.parent.mkdir(parents=True, exist_ok=True)
            out = stack.enter_context(path.open("xb"))
        while block := stream.read(1 << 20):
            digest.update(block)
            if target:
                out.write(block)
    return digest.hexdigest()


def seal(root, key, library, names, *, sequence=1):
    names = sorted(names)
    if any(n.casefold() in ("snapshot.json", "signature") for n in names):
        raise ValueError("RESERVED_MEMBER")
    files = {n: transfer(root, n) for n in names}
    if type(sequence) is not int or sequence < 1:
        raise ValueError("INVALID_SEQUENCE")
    raw = json.dumps({"sequence": sequence, "library": library, "files": files}, sort_keys=True).encode()
    if len(raw) > LIMIT:
        raise ValueError("MANIFEST_LIMIT")
    (root / "signature").write_bytes(key.sign(DOMAIN + raw))
    (root / "snapshot.json").write_bytes(raw)


def stage(root, dest, public):
    raw = read(root, "snapshot.json")
    signature = read(root, "signature", 64)
    public.verify(signature, DOMAIN + raw)
    doc = json.loads(raw)
    dest.mkdir(mode=0o700)
    for name, expected in doc["files"].items():
        if transfer(root, name, dest) != expected:
            raise ValueError("SNAPSHOT_DIGEST_MISMATCH")
    for name, data in (("signature", signature), ("snapshot.json", raw)):
        with (dest / name).open("xb") as out:
            out.write(data)
    return doc["library"]


@contextlib.contextmanager
def publish(destination):
    """Publish only a new directory. Never replace a previously imported library."""
    if os.path.lexists(destination):
        raise FileExistsError(destination)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        staging = Path(tmp) / "snapshot"
        yield staging
        _rename_new(staging, destination)


def _rename_new(source, destination):
    """POSIX rename alone can overwrite a concurrently created empty directory."""
    import ctypes
    import sys
    libc = ctypes.CDLL(None, use_errno=True)
    src, dst = os.fsencode(source), os.fsencode(destination)
    if sys.platform == "darwin":
        rc = libc.renamex_np(src, dst, 0x4)  # RENAME_EXCL
    elif sys.platform == "linux" and hasattr(libc, "renameat2"):
        rc = libc.renameat2(-100, src, -100, dst, 1)  # AT_FDCWD, RENAME_NOREPLACE
    else:
        raise NotImplementedError("Atomic exclusive publication unavailable")
    if rc:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), destination)


def payloads(library, token, manifest):
    return {f"index/{library}/current", f"index/{library}/{token}",
            *("index/" + a.relative_path for a in manifest.artifacts)}


def validate_image(data, entry):
    from PIL import Image
    if hashlib.sha256(data).hexdigest() != entry["render_sha256"]:
        raise ValueError("PREVIEW_DIGEST")
    with Image.open(io.BytesIO(data), formats=["JPEG"]) as image:
        if image.width * image.height > 4096 * 4096:
            raise ValueError("PREVIEW_SIZE")
        image.load()


_PREVIEW_ID_FIELDS = (
    "library_id", "generation_id", "source_revision_id", "source_sha256",
    "stream_index", "window_fingerprint", "sample_id", "pts", "timebase_num",
    "timebase_den", "profile", "render_sha256",
)


@dataclass(frozen=True)
class _PreviewSpec:
    library: str
    manifest: object
    identity: object
    exporting: bool = False


def _check_preview_binding(library, generation_id, key, entry):
    if (entry["library_id"] != library or entry["generation_id"] != generation_id
            or entry["derivative_id"] != key or entry["rel_path"] != key + ".jpg"
            or len(parts(key)) != 1):
        raise ValueError("PREVIEW_BINDING")


def _check_preview_window(windows, key, entry):
    from .personal_preview_adapter import compute_derivative_id
    window = windows[entry["window_fingerprint"]]
    if any(entry[field] != window[field] for field in
           ("source_sha256", "stream_index", "timebase_num", "timebase_den")):
        raise ValueError("PREVIEW_SOURCE")
    if compute_derivative_id(**{f: entry[f] for f in _PREVIEW_ID_FIELDS}) != key:
        raise ValueError("PREVIEW_ID")
    revisions = {b["source_revision_id"] for b in window["occurrence_bindings"]}
    if entry["source_revision_id"] not in revisions:
        raise ValueError("PREVIEW_REVISION")


def _load_preview_manifest(reader, directory, exporting):
    try:
        return json.loads(reader(directory + "/manifest.json"))
    except FileNotFoundError:
        if exporting:
            return None
        raise


def _yield_preview_entries(reader, spec):
    from .personal_preview_adapter import PREVIEW_MAX_BYTES
    directory = f"preview-cache/{spec.library}"
    entries = _load_preview_manifest(reader, directory, spec.exporting)
    if entries is None:
        return
    windows = {w["window_fingerprint"]: w for w in spec.identity.expected_coverage}
    for key, entry in entries.items():
        if spec.exporting and entry["generation_id"] != spec.manifest.sha256:
            continue
        _check_preview_binding(spec.library, spec.manifest.sha256, key, entry)
        _check_preview_window(windows, key, entry)
        data = reader(directory + "/" + entry["rel_path"], PREVIEW_MAX_BYTES)
        validate_image(data, entry)
        yield key, entry, data


def preview_entries(root, library, manifest, identity, *, exporting=False):
    spec = _PreviewSpec(library, manifest, identity, exporting=exporting)
    return _yield_preview_entries(functools.partial(read, root), spec)


def export_snapshot(state, library, destination, key, *, previews=True, sequence=1):
    from . import personal_library_publication as pub
    from .personal_library_jobs import JobStore
    from .personal_production import validate_identity
    pub.LibraryId(library)
    if not (state / "jobs").is_file():
        raise ValueError("MISSING_JOBS")
    with contextlib.closing(JobStore(state / "jobs")) as jobs:
        manifest, identity = pub.completed_generation(state / "index", library, jobs)
    validate_identity(identity)
    token = read(state, f"index/{library}/current", 128).decode().strip()
    with publish(destination) as root:
        root.mkdir(mode=0o700)
        names = payloads(library, token, manifest)
        for name in names:
            transfer(state, name, root)
        directory = f"preview-cache/{library}"
        (root / directory).mkdir(parents=True)
        entries = {}
        if previews:
            for k, e, data in preview_entries(state, library, manifest, identity, exporting=True):
                name = directory + "/" + e["rel_path"]
                (root / name).write_bytes(data)
                names.add(name)
                entries[k] = {field: value for field, value in e.items() if field != "last_access_ns"}
        name = directory + "/manifest.json"
        (root / name).write_text(json.dumps(entries, sort_keys=True))
        names.add(name)
        copied, _, _ = pub._load(root / "index", library)
        if copied.sha256 != manifest.sha256:
            raise ValueError("GENERATION_CHANGED")
        seal(root, key, library, names, sequence=sequence)
        return len(entries)


def inspect(root, library):
    from . import personal_library_publication as pub
    from .personal_production import validate_identity
    pub.LibraryId(library)
    manifest, identity, _ = pub._load(root / "index", library)
    validate_identity(identity)
    matrix = pub._matrix(root / "index", manifest, identity)
    if not len(matrix):
        raise ValueError("EMPTY_INDEX")
    pub._select_hits(pub._ranked_windows(identity, matrix @ matrix[0]), 1, "MOMENT")
    return manifest, identity, matrix


def import_snapshot(source, destination, public, library):
    with publish(destination) as root:
        if stage(source, root, public) != library:
            raise ValueError("WRONG_LIBRARY")
        return validate_reader(root, library)


def validate_reader(root, library):
    manifest, identity, matrix = inspect(root, library)
    token = read(root, f"index/{library}/current", 128).decode().strip()
    expected = payloads(library, token, manifest)
    expected.add(f"preview-cache/{library}/manifest.json")
    count = 0
    for _, entry, _ in preview_entries(root, library, manifest, identity):
        expected.add(f"preview-cache/{library}/" + entry["rel_path"])
        count += 1
    if expected != set(json.loads(read(root, "snapshot.json"))["files"]):
        raise ValueError("UNEXPECTED_PAYLOAD")
    return dict(library=library, generation=manifest.sha256, windows=len(matrix),
                previews=count, sources=len(identity.declared_inventory))


class VerifiedPortableSnapshot:
    """Validated handle for reading signed members of a verified portable snapshot."""

    def __init__(self, root, doc, verified_members=None):
        self.root = Path(root)
        self.library = doc["library"]
        self.sequence = doc.get("sequence")
        self.files = MappingProxyType(dict(doc["files"]))
        fields = {"library": self.library, "files": self.files}
        if "sequence" in doc:
            fields["sequence"] = doc["sequence"]
        self._doc = MappingProxyType(fields)
        self._members = dict(verified_members or {})
        self._inspected = None

    def __getitem__(self, key):
        return self._doc[key]

    def __contains__(self, key):
        return key in self._doc

    def get(self, key, default=None):
        return self._doc.get(key, default)

    def keys(self):
        return self._doc.keys()

    def _read_uncached(self, name, limit):
        data = read(self.root, name, limit)
        if hashlib.sha256(data).hexdigest() != self.files[name]:
            raise ValueError("SNAPSHOT_DIGEST_MISMATCH")
        return data

    def read_member(self, name, limit=LIMIT):
        if name not in self.files:
            raise ValueError("UNEXPECTED_PAYLOAD")
        data = self._members.get(name)
        if data is None:
            return self._read_uncached(name, limit)
        if len(data) > limit:
            raise ValueError("MEMBER_LIMIT")
        return data

    def inspect(self):
        if self._inspected is not None:
            return self._inspected
        token = self.read_member(f"index/{self.library}/current", 128).decode().strip()
        if f"index/{self.library}/{token}" not in self.files:
            raise ValueError("UNEXPECTED_PAYLOAD")
        manifest, identity, matrix = inspect(self.root, self.library)
        if not payloads(self.library, token, manifest) <= set(self.files):
            raise ValueError("UNEXPECTED_PAYLOAD")
        self._inspected = (manifest, identity, matrix)
        return self._inspected

    def preview_entries(self, manifest, identity):
        spec = _PreviewSpec(self.library, manifest, identity)
        return _yield_preview_entries(self.read_member, spec)


def _member_capture_cap(name, remaining, preview_limit):
    if name.startswith("preview-cache/") and name.endswith(".jpg"):
        return min(preview_limit, remaining)
    return remaining


def _verify_and_capture(root, name, expected, cap):
    digest = hashlib.sha256()
    buf = bytearray()
    within_cap = True
    with member(root, name) as stream:
        while block := stream.read(1 << 20):
            digest.update(block)
            if within_cap and len(buf) + len(block) <= cap:
                buf.extend(block)
            else:
                within_cap = False
                buf.clear()
    if digest.hexdigest() != expected:
        raise ValueError("SNAPSHOT_DIGEST_MISMATCH")
    return bytes(buf) if within_cap else None


def _capture_verified_members(root, files):
    from .personal_preview_adapter import PREVIEW_MAX_BYTES
    ordered = sorted(
        files.items(),
        key=lambda item: (not item[0].startswith("preview-cache/"), item[0]),
    )
    verified, total = {}, 0
    for name, digest in ordered:
        cap = _member_capture_cap(name, LIMIT - total, PREVIEW_MAX_BYTES)
        data = _verify_and_capture(root, name, digest, cap)
        if data is not None:
            verified[name] = data
            total += len(data)
    return verified


def _verify_envelope(root, public, *, capture=False):
    raw = read(root, "snapshot.json")
    public.verify(read(root, "signature", 64), DOMAIN + raw)
    doc = json.loads(raw)
    if not capture:
        for name, digest in doc["files"].items():
            if transfer(root, name) != digest:
                raise ValueError("SNAPSHOT_DIGEST_MISMATCH")
        return doc, {}
    return doc, _capture_verified_members(root, doc["files"])


def verify(root, public):
    doc, verified_members = _verify_envelope(root, public, capture=True)
    validate_reader(root, doc["library"])
    return VerifiedPortableSnapshot(Path(root), doc, verified_members)


def history(store, public, library):
    import re
    if store.is_symlink():
        raise ValueError("UNSAFE_STORE")
    valid = []
    for root in sorted(store.iterdir(), reverse=True):
        if not re.fullmatch(r"vip-[0-9]{20}-[a-f0-9]{64}", root.name):
            continue
        try:
            doc, _ = _verify_envelope(root, public)
            if doc["library"] == library:
                valid.append(root)
        except (OSError, ValueError, InvalidSignature, KeyError):
            continue
    return valid[:3]


def backup(source, store, public, library):
    import fcntl
    import time
    store.mkdir(mode=0o700, exist_ok=True)
    with contextlib.ExitStack() as stack:
        fd = os.open(store, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
        stack.callback(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX)
        previous = history(store, public, library)
        digest = transfer(source, "snapshot.json")
        if previous and transfer(previous[0], "snapshot.json") == digest:
            _verify_envelope(source, public)
            return previous[0]
        stamp = max(time.time_ns(), int(previous[0].name.split("-")[1])+1 if previous else 0)
        target = store / f"vip-{stamp:020d}-{digest}"
        with publish(target) as staging:
            if stage(source, staging, public) != library:
                raise ValueError("WRONG_LIBRARY")
            if transfer(staging, "snapshot.json") != digest:
                raise ValueError("GENERATION_CHANGED")
        return target
