"""Bounded, content-addressed preview derivative cache for personal libraries (UIR-R01)."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import io
import json
import os
from pathlib import Path
import threading
import time
import uuid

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

    def _load_manifest(self) -> dict[str, dict]:
        if not self._manifest_path.exists():
            return {}
        try:
            raw = json.loads(self._manifest_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return raw
        except (OSError, ValueError):
            pass
        return {}

    def _save_manifest(self, manifest: dict[str, dict]) -> None:
        data = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
        _atomic_write_0600(self._manifest_path, data)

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
                }
                manifest[derivative_id] = entry
                if generation_id not in self._generation_order:
                    self._generation_order.append(generation_id)
                self._prune_locked(manifest, current_generation=generation_id)
                self._save_manifest(manifest)
            return PreviewRecord(**entry)

    def get_derivative(self, derivative_id: str) -> bytes | None:
        with self._lock:
            manifest = self._load_manifest()
            entry = manifest.get(derivative_id)
            if not entry:
                return None
            target = self.root / entry["rel_path"]
            if not target.is_file():
                manifest.pop(derivative_id, None)
                self._save_manifest(manifest)
                return None
            data = target.read_bytes()
            if len(data) > PREVIEW_MAX_BYTES:
                return None
            entry["last_access_ns"] = time.monotonic_ns()
            self._save_manifest(manifest)
            return data

    def _prune_locked(self, manifest: dict[str, dict], *, current_generation: str) -> None:
        total = sum(int(e["size_bytes"]) for e in manifest.values())
        if total <= self.max_bytes:
            return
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


class PersonalPreviewService:
    """Facade managing PersonalPreviewCache instances for DeliveryService/BridgeServer."""

    def __init__(self, state: Path, *, max_bytes: int = PREVIEW_CACHE_MAX_BYTES) -> None:
        self.state = Path(state)
        self.max_bytes = max_bytes
        self._lock = threading.Lock()
        self._caches: dict[str, PersonalPreviewCache] = {}

    def cache_for(self, library_id: str) -> PersonalPreviewCache:
        with self._lock:
            cache = self._caches.get(library_id)
            if cache is None:
                cache = PersonalPreviewCache(self.state, library_id, max_bytes=self.max_bytes)
                self._caches[library_id] = cache
            return cache

    def make_sink(self, library_id: str, generation_id: str = "pending"):
        """Return an optional preview_sink callback for prepare_library."""
        cache = self.cache_for(library_id)

        def sink(*, entry, window, frame, raw_bytes: bytes) -> None:
            for profile in ("CARD", "SELECTED"):
                cache.put_derivative(
                    generation_id=generation_id,
                    source_revision_id=entry.source_revision_id,
                    source_sha256=entry.sha256,
                    stream_index=window.stream_index,
                    window_fingerprint="",
                    sample_id=frame.sample_id,
                    pts=frame.pts,
                    timebase_num=window.timebase_num,
                    timebase_den=window.timebase_den,
                    profile=profile,
                    raw_frame_bytes=raw_bytes,
                )

        return sink
