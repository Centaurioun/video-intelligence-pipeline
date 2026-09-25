"""Independent adversarial probe helpers for L2-R2 / L2-R3.

Deliberately does NOT reuse the authors' test helpers (tests/test_storage.py
``_install_short_write`` / tests/gate2 ``_partial_append_seam``) so a shared
blind spot cannot hide a defect.  No FFmpeg, no model runtime, no network: the
media seam is injected in-process.

Run:  PYTHONPATH=src:experiments .venv/bin/python probe_common.py   (self-test)
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

from persistent_local_index import indexer, storage
from persistent_local_index.media import SampledFrame, StreamInfo
from persistent_local_index.model_space import SemanticSpace, build_generation_spec

ROW_WIDTH = 768 * 4

# ---------------------------------------------------------------------------
# generation construction
# ---------------------------------------------------------------------------


def _space(**over) -> SemanticSpace:
    base = dict(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        processor_digest="proc",
        image_preprocessing_digest="image",
        text_preprocessing_contract="padding=max_length",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )
    base.update(over)
    return SemanticSpace(**base)


def make_spec(**over):
    return build_generation_spec(_space(**over))


def unit_vector(seed: str) -> np.ndarray:
    digest = hashlib.sha256(seed.encode()).digest()
    rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
    vec = rng.standard_normal(768).astype(np.float32)
    return (vec / np.linalg.norm(vec)).astype(np.float32)


def unit_vectors(n: int, seed: str = "v") -> np.ndarray:
    return np.stack([unit_vector(f"{seed}:{i}") for i in range(n)]).astype(np.float32)


def persisted_samples(n: int, step: int = 225000):
    out = []
    for i in range(n):
        pts = i * step
        pts_time = pts / 90000
        out.append(
            storage.PersistedSample(
                pts=pts,
                timebase_num=1,
                timebase_den=90000,
                pts_time=pts_time,
                timestamp_human=f"00:00:{pts_time:06.3f}",
                thumbnail_stage_path=Path(f"stage_{i}.jpg"),
            )
        )
    return out


def meta(size: int = 4096) -> dict:
    return {
        "size_bytes": size,
        "stream_index": 0,
        "codec": "h264",
        "width": 64,
        "height": 48,
        "timebase_num": 1,
        "timebase_den": 90000,
        "duration_seconds": 10.0,
        "source_revision": None,
    }


def fresh_generation(root: Path):
    spec = make_spec()
    paths = storage.open_or_create_generation(Path(root), spec)
    return spec, paths


def counts(paths) -> tuple[int, int]:
    conn = storage.connect_db(paths)
    try:
        return storage.read_committed_counts(conn)
    finally:
        conn.close()


def mirror_rows(paths) -> int:
    from persistent_local_index.model_space import (
        load_manifest,
        read_manifest_committed_rows,
    )

    return read_manifest_committed_rows(load_manifest(paths.manifest))


def db_scalar(paths, sql: str, params=()):
    conn = storage.connect_db(paths)
    try:
        return conn.execute(sql, params).fetchone()[0]
    finally:
        conn.close()


def db_one(paths, sql: str, params=()):
    """Like db_scalar but None when the query matches no row."""
    conn = storage.connect_db(paths)
    try:
        row = conn.execute(sql, params).fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# fault-injecting open() shim (independent of the authors' helper)
# ---------------------------------------------------------------------------


class _Proxy:
    """Base proxy: forwards everything to the real buffered file object."""

    def __init__(self, handle):
        self._h = handle

    def __enter__(self):
        self._h.__enter__()
        return self

    def __exit__(self, *exc):
        return self._h.__exit__(*exc)

    def __getattr__(self, name):
        return getattr(self._h, name)


class ShortWrite(_Proxy):
    """Silently persists only ``limit`` bytes but reports the FULL length."""

    def __init__(self, handle, limit: int):
        super().__init__(handle)
        self._limit = limit

    def write(self, data: bytes) -> int:
        self._h.write(bytes(data)[: self._limit])
        return len(data)  # LIE: claim full success


class ShortWriteRaise(_Proxy):
    """Persists a prefix, flush+fsync, then raises (partial-write-then-exception)."""

    def __init__(self, handle, limit: int, *, raise_from_exit: bool = False):
        super().__init__(handle)
        self._limit = limit
        self._raise_from_exit = raise_from_exit

    def write(self, data: bytes) -> int:
        self._h.write(bytes(data)[: self._limit])
        self._h.flush()
        os.fsync(self._h.fileno())
        if not self._raise_from_exit:
            raise OSError("PROBE_PARTIAL_WRITE_THEN_EXCEPTION")
        return len(data)

    def __exit__(self, *exc):
        self._h.flush()
        os.fsync(self._h.fileno())
        self._h.__exit__(*exc)
        if self._raise_from_exit:
            raise OSError("PROBE_PARTIAL_WRITE_ON_EXIT")
        return False


class OverWrite(_Proxy):
    """Persists the payload PLUS an unexpected extra tail."""

    def __init__(self, handle, extra: int):
        super().__init__(handle)
        self._extra = extra

    def write(self, data: bytes) -> int:
        self._h.write(bytes(data) + b"\xff" * self._extra)
        return len(data)


class ZeroFill(_Proxy):
    """Reports a full write without persisting payload bytes.

    Persists a file of the INTENDED total size by extending with zeros
    (``truncate`` -> sparse/seek-past-end equivalent: right size, wrong bytes).
    """

    def __init__(self, handle, intended_total: int):
        super().__init__(handle)
        self._intended_total = intended_total

    def write(self, data: bytes) -> int:
        self._h.truncate(self._intended_total)
        return len(data)


class ConcurrentTruncate(_Proxy):
    """Another process truncates the file between our write and the product stat."""

    def __init__(self, handle, new_size: int):
        super().__init__(handle)
        self._new_size = new_size

    def write(self, data: bytes) -> int:
        written = self._h.write(data)
        self._h.flush()
        os.fsync(self._h.fileno())
        os.truncate(self._h.name, self._new_size)
        return written


class ConcurrentTruncateRealProcess(_Proxy):
    """A REAL second OS process truncates the file after our flushed write.

    Deterministic (no timing race): the child runs to completion inside the
    product's own append window, i.e. strictly between the product's write and
    the product's ``stat``.
    """

    def __init__(self, handle, new_size: int):
        super().__init__(handle)
        self._new_size = new_size
        self.children: list[int] = []

    def write(self, data: bytes) -> int:
        import subprocess

        written = self._h.write(data)
        self._h.flush()
        os.fsync(self._h.fileno())
        name = self._h.name
        completed = subprocess.run(
            [
                sys.executable,
                "-c",
                "import os,sys; os.truncate(sys.argv[1], int(sys.argv[2]))",
                name,
                str(self._new_size),
            ],
            capture_output=True,
            text=True,
        )
        self.children.append(completed.returncode)
        return written


@contextlib.contextmanager
def instrument_append(target: Path, factory):
    """Route only ``target``'s append-mode ``Path.open`` through ``factory``."""
    real_open = Path.open

    def patched(self, *args, **kwargs):
        handle = real_open(self, *args, **kwargs)
        mode = str(args[0]) if args else str(kwargs.get("mode", ""))
        if Path(self) == Path(target) and "a" in mode:
            return factory(handle)
        return handle

    Path.open = patched
    try:
        yield
    finally:
        Path.open = real_open


# ---------------------------------------------------------------------------
# indexer media-seam injection (no ffmpeg)
# ---------------------------------------------------------------------------


def fake_stream() -> StreamInfo:
    return StreamInfo(
        stream_index=0,
        codec="h264",
        width=64,
        height=48,
        timebase_num=1,
        timebase_den=90000,
        duration_seconds=10.0,
    )


@contextlib.contextmanager
def fake_media(n_samples: int, *, thumbnail_error: Exception | None = None):
    """Replace probe/sample/thumbnail seams so index_one_source runs offline."""
    saved = (indexer.probe_stream, indexer.sample_one_pass, indexer.make_thumbnail)

    def _probe(video):
        return fake_stream()

    def _sample(video, every_seconds, staging_dir):
        staging_dir = Path(staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)
        frames = []
        for i in range(n_samples):
            image = staging_dir / f"s_{i:06d}.png"
            image.write_bytes(f"frame-{i}".encode())
            pts = i * 225000
            frames.append(
                SampledFrame(
                    pts=pts,
                    pts_time=pts / 90000,
                    timebase_num=1,
                    timebase_den=90000,
                    timestamp_human=f"00:00:{pts / 90000:06.3f}",
                    image_path=image,
                )
            )
        return frames

    def _thumb(src_png, dst_jpg, **kwargs):
        if thumbnail_error is not None:
            raise thumbnail_error
        Path(dst_jpg).parent.mkdir(parents=True, exist_ok=True)
        Path(dst_jpg).write_bytes(b"jpeg")

    indexer.probe_stream = _probe
    indexer.sample_one_pass = _sample
    indexer.make_thumbnail = _thumb
    try:
        yield
    finally:
        indexer.probe_stream, indexer.sample_one_pass, indexer.make_thumbnail = saved


def fake_embedder(n_samples: int | None = None):
    def _embed(paths):
        rows = [unit_vector(Path(p).read_bytes().decode("utf-8", "replace")) for p in paths]
        return np.stack(rows).astype(np.float32)

    return _embed


def plain_source(dirpath: Path, name: str, payload: bytes) -> Path:
    dirpath = Path(dirpath)
    dirpath.mkdir(parents=True, exist_ok=True)
    path = dirpath / name
    path.write_bytes(payload)
    return path


# ---------------------------------------------------------------------------
# patch helpers
# ---------------------------------------------------------------------------


@contextlib.contextmanager
def patch(obj, name, value):
    old = getattr(obj, name)
    setattr(obj, name, value)
    try:
        yield
    finally:
        setattr(obj, name, old)


@contextlib.contextmanager
def expect_raises(exc_types, match: str | None = None):
    """Capture the exception raised inside; record type + str for the report."""
    box: dict = {}
    try:
        yield box
    except BaseException as exc:  # noqa: BLE001
        box["type"] = type(exc).__name__
        box["str"] = str(exc)
        box["exc"] = exc
        if not isinstance(exc, exc_types):
            raise AssertionError(
                f"expected {exc_types} but got {type(exc).__name__}: {exc}"
            ) from exc
        if match is not None and match not in str(exc):
            raise AssertionError(f"expected {match!r} in {exc!r}") from exc
        return
    raise AssertionError("expected an exception, none was raised")


# ---------------------------------------------------------------------------
# probe result collection
# ---------------------------------------------------------------------------


class Probe:
    def __init__(self, name: str):
        self.name = name
        self.checks: list[tuple[str, bool, str]] = []
        self.notes: list[str] = []
        self.forced_verdict: str | None = None

    def check(self, label: str, condition: bool, detail: str = "") -> bool:
        self.checks.append((label, bool(condition), detail))
        return bool(condition)

    def note(self, text: str) -> None:
        self.notes.append(text)

    def as_dict(self) -> dict:
        failures = [c for c in self.checks if not c[1]]
        return {
            "probe": self.name,
            "verdict": self.forced_verdict
            or ("HOLDS" if not failures else "FAILED"),
            "checks": [
                {"label": l, "ok": ok, "detail": d} for l, ok, d in self.checks
            ],
            "failures": [f"{l}: {d}" for l, ok, d in failures],
            "notes": self.notes,
        }


@contextlib.contextmanager
def workspace(prefix: str):
    root = Path(tempfile.mkdtemp(prefix=f"falsify-l2-{prefix}-"))
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


def emit(results: list) -> int:
    payload = {"probes": results}
    print(json.dumps(payload, indent=2, sort_keys=True))
    failed = [r for r in results if r.get("verdict") not in ("HOLDS",)]
    return 1 if failed else 0


if __name__ == "__main__":  # self-test of the harness
    with workspace("selftest") as root:
        spec, paths = fresh_generation(root / "index")
        conn = storage.connect_db(paths)
        storage.append_source_segment(
            paths, conn, source_sha256="a" * 64, source_metadata=meta(),
            samples=persisted_samples(1), normalized_vectors=unit_vectors(1),
        )
        conn.close()
        assert counts(paths) == (1, ROW_WIDTH), counts(paths)
        print("harness self-test OK", counts(paths))
