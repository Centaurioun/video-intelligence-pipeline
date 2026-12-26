"""Bounded, content-addressed preview derivative cache for personal libraries (UIR-R01)."""
from __future__ import annotations

import atexit
import base64
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import threading
import time
import uuid
import weakref

from PIL import Image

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


def _flush_cache_ref(cache_ref: weakref.ReferenceType[PersonalPreviewCache]) -> None:
    cache = cache_ref()
    if cache is None:
        return
    try:
        cache.flush()
    except OSError:
        pass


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
        self._manifest_path = self.root / "manifest.json"
        self._generation_order: list[str] = []
        self._manifest: dict[str, dict] | None = None
        self._manifest_stat: tuple[int, int, int, int] | None = None
        self._manifest_dirty: bool = False
        self._batch_depth: int = 0
        atexit.register(_flush_cache_ref, weakref.ref(self))

    def _stat_manifest_locked(self) -> tuple[int, int, int, int] | None:
        try:
            st = os.stat(self._manifest_path)
        except OSError:
            return None
        return (st.st_dev, st.st_ino, st.st_mtime_ns, st.st_size)

    def _load_manifest(self) -> dict[str, dict]:
        current_stat = self._stat_manifest_locked()
        if self._manifest is not None and current_stat == self._manifest_stat:
            return self._manifest
        loaded: dict[str, dict] = {}
        if current_stat is not None:
            try:
                raw = json.loads(self._manifest_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    loaded = raw
            except (OSError, ValueError):
                loaded = {}
        self._manifest = loaded
        self._manifest_stat = current_stat
        self._manifest_dirty = False
        return self._manifest

    def _save_manifest(self, manifest: dict[str, dict]) -> None:
        data = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
        _atomic_write_0600(self._manifest_path, data)
        self._manifest = manifest
        self._manifest_stat = self._stat_manifest_locked()
        self._manifest_dirty = False

    def flush(self) -> bool:
        """Persist any deferred in-memory manifest updates atomically."""
        with self._lock:
            if not self._manifest_dirty or self._manifest is None:
                return False
            self._save_manifest(self._manifest)
            return True

    @contextmanager
    def batch_write(self):
        """Coalesce manifest.json writes across multiple put_derivative calls."""
        with self._lock:
            self._batch_depth += 1
        try:
            yield self
        finally:
            with self._lock:
                self._batch_depth -= 1
                if self._batch_depth == 0 and self._manifest_dirty and self._manifest is not None:
                    self._save_manifest(self._manifest)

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
        defer_manifest_flush: bool = False,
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
            rel_path = f"{derivative_id}.jpg"
            target = self.root / rel_path
            with self._lock:
                _atomic_write_0600(target, encoded)
                manifest = self._load_manifest()
                now_ns = time.monotonic_ns()
                entry = {
                    "derivative_id": derivative_id,
                    "library_id": self.library_id,
                    "generation_id": generation_id,
                    "profile": profile,
                    "render_sha256": render_sha256,
                    "size_bytes": len(encoded),
                    "rel_path": rel_path,
                    "last_access_ns": now_ns,
                    "width": width,
                    "height": height,
                    "pts": int(pts),
                    "timebase_num": int(timebase_num),
                    "timebase_den": int(timebase_den),
                    "window_fingerprint": str(window_fingerprint),
                    "sample_id": str(sample_id),
                }
                manifest[derivative_id] = entry
                if generation_id not in self._generation_order:
                    self._generation_order.append(generation_id)
                evicted = self._prune_locked(manifest, current_generation=generation_id)
                self._manifest_dirty = True
                if self._batch_depth == 0 and (not defer_manifest_flush or evicted):
                    self._save_manifest(manifest)
            return _record_from_entry(entry)

    def find_derivatives(self, *, generation_id: str, window_fingerprint: str) -> list[PreviewRecord]:
        with self._lock:
            manifest = self._load_manifest()
            records: list[PreviewRecord] = []
            for entry in manifest.values():
                if (entry.get("generation_id") == generation_id
                        and entry.get("window_fingerprint") == window_fingerprint):
                    target = self.root / entry["rel_path"]
                    if target.is_file() and 0 < int(entry.get("size_bytes", 0)) <= PREVIEW_MAX_BYTES:
                        records.append(_record_from_entry(entry))
            return records

    def get_derivative(self, derivative_id: str) -> bytes | None:
        with self._lock:
            manifest = self._load_manifest()
            entry = manifest.get(derivative_id)
            if not entry:
                return None
            target = self.root / entry["rel_path"]
            if not target.is_file():
                manifest.pop(derivative_id, None)
                self._manifest_dirty = True
                if self._batch_depth == 0:
                    self._save_manifest(manifest)
                return None
            data = target.read_bytes()
            if len(data) > PREVIEW_MAX_BYTES:
                return None
            entry["last_access_ns"] = time.monotonic_ns()
            self._manifest_dirty = True
            return data

    def _prune_locked(self, manifest: dict[str, dict], *, current_generation: str) -> bool:
        total = sum(int(e["size_bytes"]) for e in manifest.values())
        if total <= self.max_bytes:
            return False
        # Deterministic eviction order:
        # 1. Older generations first (oldest generation first, then oldest access)
        # 2. Current generation SELECTED (LRU)
        # 3. Current generation CARD (LRU)
        def sort_key(item: tuple[str, dict]) -> tuple[int, int, str]:
            key, e = item
            gen = e.get("generation_id", "")
            profile = e.get("profile", "CARD")
            if gen != current_generation:
                tier = 0
            elif profile == "SELECTED":
                tier = 1
            else:
                tier = 2
            return (tier, int(e.get("last_access_ns", 0)), key)

        evicted = False
        for key, entry in sorted(manifest.items(), key=sort_key):
            if total <= self.max_bytes:
                break
            target = self.root / entry["rel_path"]
            try:
                target.unlink(missing_ok=True)
            except OSError:
                pass
            total -= int(entry["size_bytes"])
            manifest.pop(key, None)
            evicted = True
        return evicted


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

    def flush(self) -> None:
        with self._lock:
            caches = list(self._caches.values())
        for cache in caches:
            cache.flush()

    def make_sink(self, library_id: str, generation_id: str = "pending"):
        """Return an optional preview_sink callback for prepare_library."""
        cache = self.cache_for(library_id)

        def sink(*, entry, window, frame, raw_bytes: bytes) -> None:
            window_fp = getattr(window, "window_fingerprint", "") or ""
            if not window_fp:
                from .eg2_runtime import ordered_video_window_fingerprint

                window_fp = ordered_video_window_fingerprint(window)
            sample_id = getattr(frame, "sample_id", None) or getattr(frame, "frame_id", None)
            with cache.batch_write():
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

        sink.batch_write = cache.batch_write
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

    def _extract_on_demand(
        self,
        cache: PersonalPreviewCache,
        root,
        manifest,
        window: dict,
        entry,
    ) -> list[PreviewRecord] | None:
        from .personal_production import (
            _assert_source_stable,
            _open_pinned_source,
            _record_dev_fd_fallback,
            _stage_verified_copy,
            _verify_fd_sha256,
        )

        rel = entry.relative_path
        if not isinstance(rel, str) or not rel:
            return None
        rel_path = Path(rel)
        if rel_path.is_absolute() or ".." in rel_path.parts:
            return None
        path = root.path / rel_path
        ffmpeg = os.environ.get("VIP_FFMPEG") or shutil.which("ffmpeg")
        if not ffmpeg:
            return None
        stage_dir = self.state / "stage"

        raw_png: bytes | None = None
        try:
            with cache._semaphore:
                fd, before = _open_pinned_source(path)
                copy_dir = None
                try:
                    _verify_fd_sha256(fd, entry.sha256)
                    start_pts = int(window["start_pts"])
                    tb_num = int(window["timebase_num"])
                    tb_den = int(window["timebase_den"])
                    seek_sec = max(0.0, (start_pts * tb_num) / float(tb_den))
                    stream_idx = int(window["stream_index"])
                    base_opts = [
                        ffmpeg, "-v", "error",
                        "-protocol_whitelist", "file",
                        "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts",
                    ]

                    def run_ffmpeg(target: str, pass_fd: bool) -> subprocess.CompletedProcess:
                        cmd = [
                            *base_opts,
                            "-ss", f"{seek_sec:.6f}",
                            "-i", target,
                            "-map", f"0:{stream_idx}",
                            "-frames:v", "1",
                            "-f", "image2pipe",
                            "-vcodec", "png",
                            "pipe:1",
                        ]
                        kwargs = {"pass_fds": (fd,)} if pass_fd else {}
                        if pass_fd:
                            os.lseek(fd, 0, os.SEEK_SET)
                        return subprocess.run(cmd, capture_output=True, timeout=15, **kwargs)

                    proc = run_ffmpeg(f"/dev/fd/{fd}", True)
                    if proc.returncode == 0 and proc.stdout:
                        raw_png = proc.stdout
                    else:
                        _record_dev_fd_fallback("_extract_on_demand")
                        stage_dir.mkdir(exist_ok=True, mode=0o700)
                        copy_dir, copy_path = _stage_verified_copy(fd, stage_dir, entry.sha256)
                        staged_stat = os.lstat(copy_path)
                        if not stat.S_ISREG(staged_stat.st_mode) or staged_stat.st_nlink != 1:
                            return None
                        proc = run_ffmpeg(str(copy_path), False)
                        if proc.returncode == 0 and proc.stdout:
                            raw_png = proc.stdout
                    _assert_source_stable(fd, before)
                finally:
                    if copy_dir is not None:
                        copy_dir.cleanup()
                    os.close(fd)
        except Exception:
            return None

        if not raw_png:
            return None

        sample_id = f"w-{window['window_fingerprint'][:16]}-p{int(window['start_pts'])}"
        records: list[PreviewRecord] = []
        try:
            with cache.batch_write():
                for profile in ("CARD", "SELECTED"):
                    rec = cache.put_derivative(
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
                    records.append(rec)
        except Exception:
            return None
        return records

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
