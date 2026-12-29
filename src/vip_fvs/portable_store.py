"""Private local pairing and activation state, outside the synced inbox."""
import contextlib
import fcntl
import json
import os
import tempfile
from pathlib import Path

from . import portable_snapshot as ps


def _save(base, state):
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        path = Path(tmp) / "control"
        with path.open("x") as stream:
            json.dump(state, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(path, base / "control")


def pair(base, public, library):
    with ps.publish(base) as root:
        root.mkdir(mode=0o700)
        _save(root, dict(public=public.public_bytes_raw().hex(), library=library,
                         highest=0, active=None, history=[]))


def _load(base):
    state = json.loads(ps.read(base, "control", 16384))
    public = ps.Ed25519PublicKey.from_public_bytes(bytes.fromhex(state["public"]))
    return state, public


@contextlib.contextmanager
def _writer(base):
    fd = os.open(base, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield _load(base)
    finally:
        os.close(fd)


def _check(root, public, state, digest):
    doc = ps.verify(root, public)
    if doc["library"] != state["library"] or ps.transfer(root, "snapshot.json") != digest:
        raise ValueError("WRONG_SNAPSHOT")
    ps.validate_reader(root, state["library"])
    return doc


def _version(base, digest):
    import re
    if not digest or not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("NO_VALID_VERSION")
    return base / digest


def current(base):
    state, public = _load(base)
    root = _version(base, state["active"])
    _check(root, public, state, root.name)
    return root, public


def activate(base, source):
    with _writer(base) as (state, public):
        return _activate(base, source, state, public)


def checkpoint(base, personal, key):
    """Create a signed update from a completed publication in a publisher-only store."""
    with _writer(base) as (state, public), tempfile.TemporaryDirectory(dir=base) as tmp:
        if key.public_key().public_bytes_raw() != public.public_bytes_raw():
            raise ValueError("WRONG_PUBLISHER")
        source = Path(tmp) / "export"
        ps.export_snapshot(personal, state["library"], source, key, sequence=state["highest"] + 1)
        if state["active"]:
            root = _version(base, state["active"])
            previous = _check(root, public, state, root.name)
            if (previous["sequence"] == state["highest"]
                    and previous["files"] == ps.verify(source, public)["files"]):
                return root
        return _activate(base, source, state, public)


def _activate(base, source, state, public):
    digest = ps.transfer(source, "snapshot.json")
    target = _version(base, digest)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        stage = Path(tmp) / "reader"
        ps.stage(source, stage, public)
        doc = _check(stage, public, state, digest)
        sequence = doc.get("sequence")
        if type(sequence) is not int or sequence < 1:
            raise ValueError("UNORDERED_EXPORT")
        if state["active"] == digest:
            _check(target, public, state, digest)
            return target
        if sequence <= state["highest"]:
            raise ValueError("ROLLBACK_OR_FORK")
        if os.path.lexists(target):
            _check(target, public, state, digest)
        else:
            ps._rename_new(stage, target)
        state.update(active=digest, highest=sequence,
                     history=[digest, *recoverable(base)[:2]])
        _save(base, state)
        return target


def recoverable(base):
    state, public = _load(base)
    valid = []
    for digest in state["history"]:
        try:
            _check(_version(base, digest), public, state, digest)
        except (ValueError, OSError, KeyError, ps.InvalidSignature):
            continue
        valid.append(digest)
    return valid


def restore(base, digest):
    with _writer(base) as (state, public):
        if digest not in state["history"]:
            raise ValueError("UNKNOWN_VERSION")
        root = _version(base, digest)
        _check(root, public, state, digest)
        state["active"] = digest
        _save(base, state)
        return root
