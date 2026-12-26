"""Bounded, content-addressed preview derivative cache for personal libraries (UIR-R01)."""
from __future__ import annotations

import base64
from dataclasses import dataclass
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import stat
import subprocess
import threading
import time
import uuid

from PIL import Image

from .personal_preview_store import (
    INSERT_DERIVATIVE_SQL,
    UPDATE_ACCESS_NS_SQL,
    chmod_db_files_0600,
    migrate_legacy_manifest,
    open_or_rebuild_db,
)

PREVIEW_CACHE_MAX_BYTES = 256 << 20  # 256 MiB
PREVIEW_MAX_BYTES = 40_960
PREVIEW_MAX_DECODED_PIXELS = 1_000_000
PREVIEW_PROFILE_MAX_DIM = {
    "CARD": 320,
    "SELECTED": 960,
}


def compute_derivative_id(
    *,
    library_id: str,
    generation_id: str,
    source_revision_id: str,
    source_sha256: str,
    stream_index: int,
    window_fingerprint: str,
    sample_id: str,
    pts: int,
    timebase_num: int,
    timebase_den: int,
    profile: str,
    render_sha256: str,
) -> str:
    """Return a deterministic content-addressed derivative_id."""
    if profile not in PREVIEW_PROFILE_MAX_DIM:
        raise ValueError("INVALID_PREVIEW_PROFILE")
    payload = (
        library_id,
        generation_id,
        source_revision_id,
        source_sha256,
        stream_index,
        window_fingerprint,
        sample_id,
        pts,
        timebase_num,
        timebase_den,
        profile,
        render_sha256,
    )
    canonical = json.dumps(payload, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return hashlib.sha256(canonical).hexdigest()


def encode_bounded_preview(raw_bytes: bytes, profile: str = "CARD") -> bytes:
    """Downscale and encode one frame into a bounded derivative (<= 40,960 B)."""
    if profile not in PREVIEW_PROFILE_MAX_DIM:
        raise ValueError("INVALID_PREVIEW_PROFILE")
    max_dim = PREVIEW_PROFILE_MAX_DIM[profile]
    with Image.open(io.BytesIO(raw_bytes)) as img:
        if img.width * img.height > 32_000_000:
            raise ValueError("INVALID_PREVIEW_DIMENSIONS")
        rgb = img.convert("RGB")
        rgb.info.clear()
        rgb.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS, reducing_gap=None)
        if rgb.width * rgb.height > PREVIEW_MAX_DECODED_PIXELS:
            scale = (PREVIEW_MAX_DECODED_PIXELS / float(rgb.width * rgb.height)) ** 0.5
            new_w = max(1, int(rgb.width * scale))
            new_h = max(1, int(rgb.height * scale))
            rgb = rgb.resize((new_w, new_h), Image.Resampling.LANCZOS)
        for quality in (82, 72, 60, 48, 36, 24):
            buf = io.BytesIO()
            rgb.save(buf, format="JPEG", quality=quality, optimize=True)
            data = buf.getvalue()
            if len(data) <= PREVIEW_MAX_BYTES:
                return data
        # Final fallback: shrink dimensions slightly if still over budget.
        rgb.thumbnail((max(64, max_dim // 2), max(64, max_dim // 2)), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=24, optimize=True)
        data = buf.getvalue()
        if len(data) > PREVIEW_MAX_BYTES:
            raise ValueError("PREVIEW_SIZE_EXCEEDED")
        return data


@dataclass(frozen=True)
class PreviewRecord:
    derivative_id: str
    library_id: str
    generation_id: str
    profile: str
    render_sha256: str
    size_bytes: int
    rel_path: str
    last_access_ns: int
    width: int = 0
    height: int = 0
    pts: int = 0
    timebase_num: int = 1
    timebase_den: int = 1
    window_fingerprint: str = ""
    sample_id: str = ""


def _record_from_entry(entry: dict) -> PreviewRecord:
    return PreviewRecord(
        derivative_id=str(entry["derivative_id"]),
        library_id=str(entry["library_id"]),
        generation_id=str(entry["generation_id"]),
        profile=str(entry["profile"]),
        render_sha256=str(entry["render_sha256"]),
        size_bytes=int(entry["size_bytes"]),
        rel_path=str(entry["rel_path"]),
        last_access_ns=int(entry.get("last_access_ns", 0)),
        width=int(entry.get("width", 0)),
        height=int(entry.get("height", 0)),
        pts=int(entry.get("pts", 0)),
        timebase_num=int(entry.get("timebase_num", 1)),
        timebase_den=int(entry.get("timebase_den", 1)),
        window_fingerprint=str(entry.get("window_fingerprint", "")),
        sample_id=str(entry.get("sample_id", "")),
    )


def _atomic_write_0600(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = target.parent / f".tmp-{uuid.uuid4().hex}"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        view = memoryview(data)
        while view:
            written = os.write(fd, view)
            view = view[written:]
        os.fsync(fd)
    except Exception:
        os.close(fd)
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    else:
        os.close(fd)
    os.replace(tmp, target)


def _record_from_row(row: sqlite3.Row, *, last_access_override: int | None = None) -> PreviewRecord:
    return PreviewRecord(
        derivative_id=str(row["derivative_id"]),
        library_id=str(row["library_id"]),
        generation_id=str(row["generation_id"]),
        profile=str(row["profile"]),
        render_sha256=str(row["render_sha256"]),
        size_bytes=int(row["size_bytes"]),
        rel_path=str(row["rel_path"]),
        last_access_ns=int(last_access_override if last_access_override is not None else row["last_access_ns"]),
        width=int(row["width"]),
        height=int(row["height"]),
        pts=int(row["pts"]),
        timebase_num=int(row["timebase_num"]),
        timebase_den=int(row["timebase_den"]),
        window_fingerprint=str(row["window_fingerprint"]),
        sample_id=str(row["sample_id"]),
    )


def _record_to_db_tuple(rec: PreviewRecord) -> tuple:
    return (
        rec.derivative_id,
        rec.library_id,
        rec.generation_id,
        rec.profile,
        rec.render_sha256,
        rec.size_bytes,
        rec.rel_path,
        rec.last_access_ns,
        rec.width,
        rec.height,
        rec.pts,
        rec.timebase_num,
        rec.timebase_den,
        rec.window_fingerprint,
        rec.sample_id,
    )


class PersonalPreviewCache:
    """Private per-library preview cache stored strictly outside sealed index/."""

    def __init__(
        self,
        state: Path,
        library_id: str,
        *,
        max_bytes: int = PREVIEW_CACHE_MAX_BYTES,
        max_concurrency: int = 2,
    ) -> None:
        self.state = Path(state)
        self.library_id = library_id
        self.max_bytes = max_bytes
        self._semaphore = threading.BoundedSemaphore(max(1, max_concurrency))
        self._lock = threading.Lock()
        self.root = self.state / "preview-cache" / library_id
        index_dir = self.state / "index"
        if self.root.resolve().is_relative_to(index_dir.resolve()):
            raise ValueError("PREVIEW_CACHE_INSIDE_INDEX")
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._db_path = self.root / "preview_manifest.sqlite3"
        self._pending_access_ns: dict[str, int] = {}
        self._generation_order: list[str] = []
        self._conn: sqlite3.Connection | None = None
        self._closed = False
        limits = (frozenset(PREVIEW_PROFILE_MAX_DIM), PREVIEW_MAX_BYTES)
        with self._lock:
            self._conn = open_or_rebuild_db(self.root, self._db_path)
            migrate_legacy_manifest(self._conn, self.root, self._db_path, limits)

    def _ensure_conn_locked(self) -> sqlite3.Connection:
        if self._closed or self._conn is None:
            raise ValueError("PREVIEW_CACHE_CLOSED")
        return self._conn

    def _flush_pending_access_locked(self) -> None:
        if not self._pending_access_ns:
            return
        conn = self._ensure_conn_locked()
        updates = [(ts, dev_id) for dev_id, ts in self._pending_access_ns.items()]
        with conn:
            conn.executemany(UPDATE_ACCESS_NS_SQL, updates)
        self._pending_access_ns.clear()
        chmod_db_files_0600(self._db_path)

    def flush(self) -> None:
        """Flush deferred read-hit last_access_ns updates in a single SQLite transaction."""
        with self._lock:
            if not self._closed and self._conn is not None:
                self._flush_pending_access_locked()

    def close(self) -> None:
        """Flush pending LRU updates and close the SQLite connection (idempotent)."""
        with self._lock:
            if self._closed:
                return
            try:
                if self._conn is not None:
                    try:
                        self._flush_pending_access_locked()
                    finally:
                        self._conn.close()
                        self._conn = None
            finally:
                self._closed = True

    def _persist_derivative_locked(self, rec: PreviewRecord, encoded: bytes) -> None:
        conn = self._ensure_conn_locked()
        _atomic_write_0600(self.root / rec.rel_path, encoded)
        self._pending_access_ns.pop(rec.derivative_id, None)
        pending_updates = [(ts, dev_id) for dev_id, ts in self._pending_access_ns.items()]
        with conn:
            if pending_updates:
                conn.executemany(UPDATE_ACCESS_NS_SQL, pending_updates)
                self._pending_access_ns.clear()
            conn.execute(INSERT_DERIVATIVE_SQL, _record_to_db_tuple(rec))
            if rec.generation_id not in self._generation_order:
                self._generation_order.append(rec.generation_id)
            self._prune_locked(conn, current_generation=rec.generation_id)
        chmod_db_files_0600(self._db_path)

    def put_derivative(
        self,
        *,
        generation_id: str,
        source_revision_id: str,
        source_sha256: str,
        stream_index: int,
        window_fingerprint: str,
        sample_id: str,
        pts: int,
        timebase_num: int,
        timebase_den: int,
        profile: str,
        raw_frame_bytes: bytes,
    ) -> PreviewRecord:
        """Encode, atomically publish (0o600), and prune deterministically."""
        with self._semaphore:
            encoded = encode_bounded_preview(raw_frame_bytes, profile=profile)
            with Image.open(io.BytesIO(encoded)) as out_img:
                width, height = int(out_img.width), int(out_img.height)
            render_sha256 = hashlib.sha256(encoded).hexdigest()
            derivative_id = compute_derivative_id(
                library_id=self.library_id,
                generation_id=generation_id,
                source_revision_id=source_revision_id,
                source_sha256=source_sha256,
                stream_index=stream_index,
                window_fingerprint=window_fingerprint,
                sample_id=sample_id,
                pts=pts,
                timebase_num=timebase_num,
                timebase_den=timebase_den,
                profile=profile,
                render_sha256=render_sha256,
            )
            rec = PreviewRecord(
                derivative_id=derivative_id,
                library_id=self.library_id,
                generation_id=generation_id,
                profile=profile,
                render_sha256=render_sha256,
                size_bytes=len(encoded),
                rel_path=f"{derivative_id}.jpg",
                last_access_ns=time.monotonic_ns(),
                width=width,
                height=height,
                pts=int(pts),
                timebase_num=int(timebase_num),
                timebase_den=int(timebase_den),
                window_fingerprint=str(window_fingerprint),
                sample_id=str(sample_id),
            )
            with self._lock:
                self._persist_derivative_locked(rec, encoded)
            return rec

    def find_derivatives(self, *, generation_id: str, window_fingerprint: str) -> list[PreviewRecord]:
        with self._lock:
            conn = self._ensure_conn_locked()
            rows = conn.execute(
                """
                SELECT * FROM derivatives
                WHERE generation_id = ? AND window_fingerprint = ?
                """,
                (generation_id, window_fingerprint),
            ).fetchall()
            records: list[PreviewRecord] = []
            for row in rows:
                target = self.root / str(row["rel_path"])
                size_bytes = int(row["size_bytes"])
                if target.is_file() and 0 < size_bytes <= PREVIEW_MAX_BYTES:
                    dev_id = str(row["derivative_id"])
                    records.append(
                        _record_from_row(row, last_access_override=self._pending_access_ns.get(dev_id))
                    )
            return records

    def get_derivative(self, derivative_id: str) -> bytes | None:
        with self._lock:
            conn = self._ensure_conn_locked()
            row = conn.execute(
                "SELECT rel_path FROM derivatives WHERE derivative_id = ?",
                (derivative_id,),
            ).fetchone()
            if row is None:
                return None
            target = self.root / str(row["rel_path"])
            if not target.is_file():
                self._pending_access_ns.pop(derivative_id, None)
                with conn:
                    conn.execute(
                        "DELETE FROM derivatives WHERE derivative_id = ?",
                        (derivative_id,),
                    )
                return None
            data = target.read_bytes()
            if len(data) > PREVIEW_MAX_BYTES:
                return None
            # Deferred LRU update: zero SQLite writes / fsyncs on cache hits.
            self._pending_access_ns[derivative_id] = time.monotonic_ns()
            return data

    def _prune_locked(self, conn: sqlite3.Connection, *, current_generation: str) -> None:
        total = int(conn.execute("SELECT COALESCE(SUM(size_bytes), 0) FROM derivatives").fetchone()[0])
        if total <= self.max_bytes:
            return
        # Deterministic eviction order:
        # 1. Older generations first (oldest access first)
        # 2. Current generation SELECTED (LRU)
        # 3. Current generation CARD (LRU)
        rows = conn.execute(
            """
            SELECT derivative_id, rel_path, size_bytes
            FROM derivatives
            ORDER BY
                CASE
                    WHEN generation_id != ? THEN 0
                    WHEN profile = 'SELECTED' THEN 1
                    ELSE 2
                END ASC,
                last_access_ns ASC,
                derivative_id ASC
            """,
            (current_generation,),
        ).fetchall()
        evict_ids: list[tuple[str]] = []
        for row in rows:
            if total <= self.max_bytes:
                break
            dev_id = str(row["derivative_id"])
            target = self.root / str(row["rel_path"])
            try:
                target.unlink(missing_ok=True)
            except OSError:
                pass
            total -= int(row["size_bytes"])
            self._pending_access_ns.pop(dev_id, None)
            evict_ids.append((dev_id,))
        if evict_ids:
            conn.executemany(
                "DELETE FROM derivatives WHERE derivative_id = ?",
                evict_ids,
            )


class PersonalPreviewService:
    """Facade managing PersonalPreviewCache instances for DeliveryService/BridgeServer."""

    def __init__(
        self,
        state: Path,
        *,
        max_bytes: int = PREVIEW_CACHE_MAX_BYTES,
        service: object | None = None,
    ) -> None:
        self.state = Path(state)
        self.max_bytes = max_bytes
        self._service = service
        self._lock = threading.Lock()
        self._caches: dict[str, PersonalPreviewCache] = {}

    def bind_service(self, service: object) -> None:
        self._service = service

    def cache_for(self, library_id: str) -> PersonalPreviewCache:
        with self._lock:
            cache = self._caches.get(library_id)
            if cache is None:
                cache = PersonalPreviewCache(self.state, library_id, max_bytes=self.max_bytes)
                self._caches[library_id] = cache
            return cache

    def close(self) -> None:
        """Close all managed PersonalPreviewCache instances (idempotent)."""
        with self._lock:
            caches = list(self._caches.values())
            self._caches.clear()
        for cache in caches:
            cache.close()

    def make_sink(self, library_id: str, generation_id: str = "pending"):
        """Return an optional preview_sink callback for prepare_library."""
        cache = self.cache_for(library_id)

        def sink(*, entry, window, frame, raw_bytes: bytes) -> None:
            window_fp = getattr(window, "window_fingerprint", "") or ""
            if not window_fp:
                from .eg2_runtime import ordered_video_window_fingerprint

                window_fp = ordered_video_window_fingerprint(window)
            sample_id = getattr(frame, "sample_id", None) or getattr(frame, "frame_id", None)
            for profile in ("CARD", "SELECTED"):
                cache.put_derivative(
                    generation_id=generation_id,
                    source_revision_id=entry.source_revision_id,
                    source_sha256=entry.sha256,
                    stream_index=window.stream_index,
                    window_fingerprint=window_fp,
                    sample_id=sample_id,
                    pts=frame.pts,
                    timebase_num=window.timebase_num,
                    timebase_den=window.timebase_den,
                    profile=profile,
                    raw_frame_bytes=raw_bytes,
                )

        return sink

    @staticmethod
    def _parse_personal_selection_id(selection_id: str) -> tuple[str, str, str, str]:
        if type(selection_id) is not str or len(selection_id) > 256:
            raise ValueError("MEDIA_SCOPE_SHAPE_INVALID")
        parts = selection_id.split(":")
        if len(parts) != 5 or parts[0] != "personal" or any(not p for p in parts[1:]):
            raise ValueError("MEDIA_SCOPE_SHAPE_INVALID")
        return parts[1], parts[2], parts[3], parts[4]

    def _resolve_verified_window(
        self,
        library_id: str,
        generation_id: str,
        occurrence_id: str,
        window_fingerprint: str,
    ):
        from .personal_library_inventory import InventoryRoot
        from .personal_library_publication import completed_generation_with_inventory
        from .personal_production import validate_identity

        service = self._service
        if service is None:
            raise ValueError("MEDIA_PRESENTATION_UNCONFIGURED")
        try:
            item = service.registry.get(library_id)
        except KeyError as exc:
            raise ValueError("LIBRARY_NOT_FOUND") from exc
        if not service.restore(item):
            raise ValueError("LIBRARY_OFFLINE")
        manifest, identity, snapshot = completed_generation_with_inventory(
            service.index, library_id, service.jobs
        )
        validate_identity(identity)
        if manifest.sha256 != generation_id:
            raise ValueError("STALE_PREVIEW_GENERATION")
        root = InventoryRoot.create(Path(item.root_path), item.library_id)
        if not os.path.samestat(root._selected, service._roots[root.path]):
            raise ValueError("LIBRARY_OFFLINE")
        entries_by_key = {
            (e.occurrence_id, e.source_revision_id): e for e in snapshot.entries
        }
        for window in identity.expected_coverage:
            if window["window_fingerprint"] != window_fingerprint:
                continue
            for binding in window["occurrence_bindings"]:
                if binding["occurrence_id"] == occurrence_id:
                    entry = entries_by_key.get(
                        (binding["occurrence_id"], binding["source_revision_id"])
                    )
                    if entry is None:
                        raise ValueError("PREVIEW_SOURCE_UNAVAILABLE")
                    return root, manifest, identity, window, binding, entry
        raise ValueError("PREVIEW_WINDOW_NOT_FOUND")

    @staticmethod
    def _resolve_extract_source(root, entry) -> tuple[Path, str] | None:
        rel = entry.relative_path
        if not isinstance(rel, str) or not rel:
            return None
        rel_path = Path(rel)
        if rel_path.is_absolute() or ".." in rel_path.parts:
            return None
        ffmpeg = os.environ.get("VIP_FFMPEG") or shutil.which("ffmpeg")
        if not ffmpeg:
            return None
        return root.path / rel_path, ffmpeg

    @staticmethod
    def _build_ffmpeg_frame_cmd(ffmpeg: str, window: dict, target: str) -> list[str]:
        start_pts = int(window["start_pts"])
        tb_num = int(window["timebase_num"])
        tb_den = int(window["timebase_den"])
        seek_sec = max(0.0, (start_pts * tb_num) / float(tb_den))
        stream_idx = int(window["stream_index"])
        return [
            ffmpeg, "-v", "error",
            "-protocol_whitelist", "file",
            "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts",
            "-ss", f"{seek_sec:.6f}",
            "-i", target,
            "-map", f"0:{stream_idx}",
            "-frames:v", "1",
            "-f", "image2pipe",
            "-vcodec", "png",
            "pipe:1",
        ]

    @staticmethod
    def _extract_via_staged_fallback(
        fd: int,
        stage_dir: Path,
        expected_sha256: str,
        build_cmd,
    ) -> bytes | None:
        from .personal_production import (
            _record_staging_metric,
            _stage_verified_clone_or_copy,
        )

        copy_dir, copy_path, method = _stage_verified_clone_or_copy(fd, stage_dir, expected_sha256)
        try:
            staged_stat = os.lstat(copy_path)
            if not stat.S_ISREG(staged_stat.st_mode) or staged_stat.st_nlink != 1:
                return None
            metric = "fclonefileat_fallbacks" if method == "fclonefileat" else "byte_copy_fallbacks"
            _record_staging_metric(metric)
            proc = subprocess.run(build_cmd(str(copy_path)), capture_output=True, timeout=15)
            return proc.stdout if proc.returncode == 0 and proc.stdout else None
        finally:
            copy_dir.cleanup()

    def _extract_raw_png(
        self,
        path: Path,
        ffmpeg: str,
        window: dict,
        expected_sha256: str,
    ) -> bytes | None:
        from .personal_production import (
            _assert_source_stable,
            _open_pinned_source,
            _record_staging_metric,
            _verify_fd_sha256,
        )

        stage_dir = self.state / "stage"
        stage_dir.mkdir(exist_ok=True, mode=0o700)
        build_cmd = lambda target: self._build_ffmpeg_frame_cmd(ffmpeg, window, target)
        fd, before = _open_pinned_source(path)
        try:
            _verify_fd_sha256(fd, expected_sha256)
            os.lseek(fd, 0, os.SEEK_SET)
            proc = subprocess.run(
                build_cmd(f"/dev/fd/{fd}"),
                capture_output=True,
                timeout=15,
                pass_fds=(fd,),
            )
            if proc.returncode == 0 and proc.stdout:
                raw_png = proc.stdout
                _record_staging_metric("dev_fd_hits")
            else:
                raw_png = self._extract_via_staged_fallback(fd, stage_dir, expected_sha256, build_cmd)
            _assert_source_stable(fd, before)
            return raw_png
        finally:
            os.close(fd)

    @staticmethod
    def _store_extracted_profiles(
        cache: PersonalPreviewCache,
        spec: tuple,
        raw_png: bytes,
    ) -> list[PreviewRecord] | None:
        manifest, window, entry = spec
        sample_id = f"w-{window['window_fingerprint'][:16]}-p{int(window['start_pts'])}"
        records: list[PreviewRecord] = []
        try:
            for profile in ("CARD", "SELECTED"):
                records.append(
                    cache.put_derivative(
                        generation_id=manifest.sha256,
                        source_revision_id=entry.source_revision_id,
                        source_sha256=entry.sha256,
                        stream_index=int(window["stream_index"]),
                        window_fingerprint=window["window_fingerprint"],
                        sample_id=sample_id,
                        pts=int(window["start_pts"]),
                        timebase_num=int(window["timebase_num"]),
                        timebase_den=int(window["timebase_den"]),
                        profile=profile,
                        raw_frame_bytes=raw_png,
                    )
                )
        except Exception:
            return None
        return records

    def _extract_on_demand(
        self,
        cache: PersonalPreviewCache,
        root,
        manifest,
        window: dict,
        entry,
    ) -> list[PreviewRecord] | None:
        resolved = self._resolve_extract_source(root, entry)
        if resolved is None:
            return None
        path, ffmpeg = resolved
        try:
            with cache._semaphore:
                raw_png = self._extract_raw_png(path, ffmpeg, window, entry.sha256)
        except Exception:
            return None
        if not raw_png:
            return None
        return self._store_extracted_profiles(cache, (manifest, window, entry), raw_png)

    @staticmethod
    def _commitment_sha256(payload: object) -> str:
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def personal_manifest(self, scope, *, limit: int = 8, offset: int = 0) -> dict:
        if type(limit) is not int or not 1 <= limit <= 8 or type(offset) is not int or offset < 0:
            raise ValueError("MEDIA_PAGE_INVALID")
        if getattr(scope, "kind", None) != "RETAINED_WINDOW":
            raise ValueError("MEDIA_SCOPE_SHAPE_INVALID")
        library_id, generation_id, occurrence_id, window_fingerprint = (
            self._parse_personal_selection_id(scope.selection_id)
        )
        root, manifest, _identity, window, _binding, entry = self._resolve_verified_window(
            library_id, generation_id, occurrence_id, window_fingerprint
        )
        parent_commitment = self._commitment_sha256(
            [library_id, generation_id, occurrence_id, window_fingerprint]
        )
        cache = self.cache_for(library_id)
        cached = cache.find_derivatives(
            generation_id=generation_id,
            window_fingerprint=window_fingerprint,
        )
        by_profile = {
            r.profile: r
            for r in cached
            if r.width > 0 and r.height > 0 and r.width * r.height <= PREVIEW_MAX_DECODED_PIXELS
        }
        if "CARD" not in by_profile or "SELECTED" not in by_profile:
            extracted = self._extract_on_demand(cache, root, manifest, window, entry)
            if extracted:
                for r in extracted:
                    if r.width > 0 and r.height > 0 and r.width * r.height <= PREVIEW_MAX_DECODED_PIXELS:
                        by_profile[r.profile] = r

        default_sample_id = f"w-{window_fingerprint[:16]}-p{int(window['start_pts'])}"
        all_samples: list[dict] = []
        for profile in ("CARD", "SELECTED"):
            rec = by_profile.get(profile)
            if rec is not None:
                all_samples.append({
                    "sample_id": rec.sample_id or default_sample_id,
                    "pts": int(rec.pts if rec.sample_id else window["start_pts"]),
                    "timebase_num": int(rec.timebase_num if rec.sample_id else window["timebase_num"]),
                    "timebase_den": int(rec.timebase_den if rec.sample_id else window["timebase_den"]),
                    "timing_basis": "SOURCE_NATIVE_PTS",
                    "requested_position": None,
                    "media_state": "READY",
                    "derivative_id": rec.derivative_id,
                    "profile": profile,
                    "artifact_sha256": rec.render_sha256,
                    "mime": "image/jpeg",
                    "byte_length": int(rec.size_bytes),
                    "width": int(rec.width),
                    "height": int(rec.height),
                    "parent_commitment_sha256": parent_commitment,
                })
            else:
                all_samples.append({
                    "sample_id": default_sample_id,
                    "pts": int(window["start_pts"]),
                    "timebase_num": int(window["timebase_num"]),
                    "timebase_den": int(window["timebase_den"]),
                    "timing_basis": "SOURCE_NATIVE_PTS",
                    "requested_position": None,
                    "media_state": "UNAVAILABLE",
                    "derivative_id": None,
                    "profile": profile,
                    "artifact_sha256": None,
                    "mime": None,
                    "byte_length": None,
                    "width": None,
                    "height": None,
                    "parent_commitment_sha256": parent_commitment,
                })

        scope_dict = scope.to_dict()
        manifest_commitment = self._commitment_sha256({"scope": scope_dict, "samples": all_samples})
        page = all_samples[offset : offset + limit]
        next_offset = offset + len(page) if offset + len(page) < len(all_samples) else None
        return {
            "status": "OK",
            "scope": scope_dict,
            "samples": page,
            "manifest_commitment_sha256": manifest_commitment,
            "physical_sample_count": 1,
            "rendition_count": len(all_samples),
            "limit": limit,
            "offset": offset,
            "next_offset": next_offset,
        }

    def personal_image(self, scope, derivative_id: str) -> dict:
        if type(derivative_id) is not str or not derivative_id:
            raise ValueError("MEDIA_DERIVATIVE_ID_INVALID")
        manifest_res = self.personal_manifest(scope, limit=8, offset=0)
        matches = [
            s for s in manifest_res["samples"]
            if s["derivative_id"] == derivative_id and s["media_state"] == "READY"
        ]
        if len(matches) != 1:
            raise ValueError("MEDIA_RENDITION_UNAVAILABLE")
        match = matches[0]
        library_id, _gen, _occ, _fp = self._parse_personal_selection_id(scope.selection_id)
        raw = self.cache_for(library_id).get_derivative(derivative_id)
        if (type(raw) is not bytes or not 0 < len(raw) <= PREVIEW_MAX_BYTES
                or hashlib.sha256(raw).hexdigest() != match["artifact_sha256"]):
            raise ValueError("MEDIA_RENDITION_UNAVAILABLE")
        return {
            "status": "OK",
            "scope": scope.to_dict(),
            "sample": match,
            "manifest_commitment_sha256": manifest_res["manifest_commitment_sha256"],
            "image_bytes_base64": base64.b64encode(raw).decode("ascii"),
            "image_byte_length": len(raw),
        }
