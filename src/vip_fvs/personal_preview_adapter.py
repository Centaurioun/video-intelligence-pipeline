"""Bounded, content-addressed preview derivative cache for personal libraries (UIR-R01)."""
from __future__ import annotations

import base64
import contextlib
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import io
import json
import re
import os
from pathlib import Path
import shutil
import stat
import subprocess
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
                # Only operate on the derivative file owned by this cache key.
                return {
                    key: entry for key, entry in raw.items()
                    if re.fullmatch(r"[0-9a-f]{64}", key)
                    and isinstance(entry, dict)
                    and entry.get("library_id") == self.library_id
                    and entry.get("derivative_id") == key
                    and entry.get("rel_path") == f"{key}.jpg"
                    and not (self.root / f"{key}.jpg").is_symlink()
                }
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
                    "source_revision_id": str(source_revision_id),
                    "source_sha256": str(source_sha256),
                    "stream_index": int(stream_index),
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
                self._prune_locked(manifest, current_generation=generation_id)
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
                self._save_manifest(manifest)
                return None
            data = target.read_bytes()
            if len(data) > PREVIEW_MAX_BYTES:
                return None
            entry["last_access_ns"] = time.monotonic_ns()
            self._save_manifest(manifest)
            return data

    def _rekey_entry_locked(
        self,
        entry: dict,
        target_generation_id: str,
    ) -> tuple[str, dict] | None:
        old_rel = entry.get("rel_path")
        old_path = self.root / old_rel if isinstance(old_rel, str) and old_rel else None
        profile = entry.get("profile")
        has_meta = (
            old_path is not None
            and old_path.is_file()
            and profile in PREVIEW_PROFILE_MAX_DIM
            and "source_revision_id" in entry
            and "source_sha256" in entry
            and "stream_index" in entry
        )
        if not has_meta:
            if old_path is not None:
                with contextlib.suppress(OSError):
                    old_path.unlink(missing_ok=True)
            return None
        new_derivative_id = compute_derivative_id(
            library_id=self.library_id,
            generation_id=target_generation_id,
            source_revision_id=str(entry["source_revision_id"]),
            source_sha256=str(entry["source_sha256"]),
            stream_index=int(entry["stream_index"]),
            window_fingerprint=str(entry.get("window_fingerprint", "")),
            sample_id=str(entry.get("sample_id", "")),
            pts=int(entry.get("pts", 0)),
            timebase_num=int(entry.get("timebase_num", 1)),
            timebase_den=int(entry.get("timebase_den", 1)),
            profile=str(profile),
            render_sha256=str(entry["render_sha256"]),
        )
        new_rel_path = f"{new_derivative_id}.jpg"
        new_path = self.root / new_rel_path
        if old_path != new_path:
            os.replace(old_path, new_path)
        updated = dict(entry)
        updated["derivative_id"] = new_derivative_id
        updated["generation_id"] = target_generation_id
        updated["rel_path"] = new_rel_path
        updated["last_access_ns"] = time.monotonic_ns()
        return new_derivative_id, updated

    def rekey_generation(self, source_generation_id: str, target_generation_id: str) -> int:
        """Atomically rekey cached derivatives from a staging generation to a sealed generation."""
        if (not isinstance(source_generation_id, str) or not source_generation_id
                or not isinstance(target_generation_id, str) or not target_generation_id):
            raise ValueError("INVALID_PREVIEW_GENERATION")
        if source_generation_id == target_generation_id:
            return 0
        with self._lock:
            manifest = self._load_manifest()
            matching = [
                (key, entry)
                for key, entry in list(manifest.items())
                if entry.get("generation_id") == source_generation_id
            ]
            if not matching:
                if source_generation_id in self._generation_order:
                    self._generation_order.remove(source_generation_id)
                return 0
            rekeyed = 0
            for old_key, entry in matching:
                manifest.pop(old_key, None)
                result = self._rekey_entry_locked(entry, target_generation_id)
                if result is not None:
                    new_derivative_id, updated = result
                    manifest[new_derivative_id] = updated
                    rekeyed += 1
            if source_generation_id in self._generation_order:
                self._generation_order.remove(source_generation_id)
            if rekeyed > 0 and target_generation_id not in self._generation_order:
                self._generation_order.append(target_generation_id)
            self._prune_locked(manifest, current_generation=target_generation_id)
            self._save_manifest(manifest)
            return rekeyed

    def discard_generation(self, generation_id: str) -> int:
        """Remove all cached derivatives belonging to generation_id."""
        if not isinstance(generation_id, str) or not generation_id:
            raise ValueError("INVALID_PREVIEW_GENERATION")
        with self._lock:
            manifest = self._load_manifest()
            matching = [
                (key, entry)
                for key, entry in list(manifest.items())
                if entry.get("generation_id") == generation_id
            ]
            if generation_id in self._generation_order:
                self._generation_order.remove(generation_id)
            if not matching:
                return 0
            for key, entry in matching:
                rel_path = entry.get("rel_path")
                if isinstance(rel_path, str) and rel_path:
                    with contextlib.suppress(OSError):
                        (self.root / rel_path).unlink(missing_ok=True)
                manifest.pop(key, None)
            self._save_manifest(manifest)
            return len(matching)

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

    def make_sink(self, library_id: str, generation_id: str | None = None):
        """Return an optional preview_sink callback for prepare_library."""
        resolved_generation = f"pending:{uuid.uuid4().hex}" if generation_id is None else generation_id
        if not isinstance(resolved_generation, str) or not resolved_generation:
            raise ValueError("INVALID_PREVIEW_GENERATION")
        cache = self.cache_for(library_id)

        def sink(*, entry, window, frame, raw_bytes: bytes) -> None:
            window_fp = getattr(window, "window_fingerprint", "") or ""
            if not window_fp:
                from .eg2_runtime import ordered_video_window_fingerprint

                window_fp = ordered_video_window_fingerprint(window)
            sample_id = getattr(frame, "sample_id", None) or getattr(frame, "frame_id", None)
            for profile in ("CARD", "SELECTED"):
                cache.put_derivative(
                    generation_id=resolved_generation,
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

    def bind_generation(
        self,
        library_id: str,
        source_generation_id: str,
        target_generation_id: str,
    ) -> int:
        """Bind staged indexing previews for library_id to a published manifest generation."""
        return self.cache_for(library_id).rekey_generation(
            source_generation_id,
            target_generation_id,
        )

    def discard_generation(self, library_id: str, generation_id: str) -> int:
        """Discard staged previews for library_id without creating an empty cache directory."""
        with self._lock:
            existing = self._caches.get(library_id)
        if existing is None:
            manifest_path = self.state / "preview-cache" / library_id / "manifest.json"
            if not manifest_path.is_file():
                return 0
        return self.cache_for(library_id).discard_generation(generation_id)

    @staticmethod
    def _parse_personal_selection_id(selection_id: str) -> tuple[str, str, str, str]:
        if type(selection_id) is not str or len(selection_id) > 256:
            raise ValueError("MEDIA_SCOPE_SHAPE_INVALID")
        parts = selection_id.split(":")
        if len(parts) != 5 or parts[0] != "personal" or any(not p for p in parts[1:]):
            raise ValueError("MEDIA_SCOPE_SHAPE_INVALID")
        return parts[1], parts[2], parts[3], parts[4]

    @staticmethod
    def _find_window_binding(identity, snapshot, occurrence_id: str, window_fingerprint: str):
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
                    return window, binding, entry
        raise ValueError("PREVIEW_WINDOW_NOT_FOUND")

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
        request_scope = getattr(service, "_request_scope", None)
        if request_scope is not None:
            from ._personal_request_scope import WindowLookupKey

            return request_scope.resolve_preview_window(
                WindowLookupKey(library_id, generation_id, occurrence_id, window_fingerprint)
            )
        try:
            item = service.registry.get(library_id)
        except KeyError as exc:
            raise ValueError("LIBRARY_NOT_FOUND") from exc
        if not service.restore(item):
            raise ValueError("LIBRARY_OFFLINE")
        manifest, identity, snapshot = completed_generation_with_inventory(
            service.index, library_id, service.jobs
        )
        generation = getattr(identity, "generation", None)
        if not (isinstance(generation, dict) and generation.get("qualification_mode") == "SYNTHETIC"):
            validate_identity(identity)
        if manifest.sha256 != generation_id:
            raise ValueError("STALE_PREVIEW_GENERATION")
        root = InventoryRoot.create(Path(item.root_path), item.library_id)
        if not os.path.samestat(root._selected, service._roots[root.path]):
            raise ValueError("LIBRARY_OFFLINE")
        window, binding, entry = self._find_window_binding(
            identity, snapshot, occurrence_id, window_fingerprint,
        )
        return root, manifest, identity, window, binding, entry

    @staticmethod
    def _parse_single_frame_showinfo(
        stderr_bytes: bytes,
        *,
        expected_tb: Fraction,
        start_pts: int,
        end_pts_exclusive: int,
    ) -> int | None:
        from persistent_local_index.media import SHOWINFO_CONFIG_TIMEBASE, SHOWINFO_FRAME_TIMING

        lines = "\n".join(
            line
            for line in stderr_bytes.decode("utf-8", errors="replace").splitlines()
            if line.startswith("[Parsed_showinfo_")
        )
        if not lines:
            return None
        bases = SHOWINFO_CONFIG_TIMEBASE.findall(lines)
        if not bases:
            return None
        for raw_tb in bases:
            try:
                if Fraction(raw_tb) != expected_tb:
                    return None
            except (ValueError, ZeroDivisionError):
                return None
        decoded_pts_list: list[int] = []
        for match in SHOWINFO_FRAME_TIMING.finditer(lines):
            raw_pts = match.group("pts")
            if raw_pts is None:
                return None
            try:
                decoded_pts_list.append(int(raw_pts))
            except ValueError:
                return None
        if len(decoded_pts_list) != 1:
            return None
        decoded_pts = decoded_pts_list[0]
        if not (start_pts <= decoded_pts < end_pts_exclusive):
            return None
        return decoded_pts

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
            _stage_verified_copy,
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
        start_pts = int(window["start_pts"])
        end_pts_exclusive = int(window["end_pts_exclusive"])
        tb_num = int(window["timebase_num"])
        tb_den = int(window["timebase_den"])
        if tb_num <= 0 or tb_den <= 0 or end_pts_exclusive <= start_pts:
            return None
        expected_tb = Fraction(tb_num, tb_den)
        stream_idx = int(window["stream_index"])
        stage_dir = self.state / "stage"
        stage_dir.mkdir(exist_ok=True, mode=0o700)

        raw_png: bytes | None = None
        decoded_pts: int | None = None
        try:
            with cache._semaphore:
                fd, before = _open_pinned_source(path)
                copy_dir = None
                try:
                    copy_dir, copy_path = _stage_verified_copy(fd, stage_dir, entry.sha256)
                    staged_stat = os.lstat(copy_path)
                    if not stat.S_ISREG(staged_stat.st_mode) or staged_stat.st_nlink != 1:
                        return None
                    vf = (
                        f"select='gte(pts,{start_pts})*lt(pts,{end_pts_exclusive})"
                        f"*isnan(prev_selected_t)',showinfo"
                    )
                    cmd = [
                        ffmpeg,
                        "-nostdin",
                        "-hide_banner",
                        "-nostats",
                        "-copyts",
                        "-protocol_whitelist", "file",
                        "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts",
                        "-i", str(copy_path),
                    ]
                    if start_pts >= 0:
                        seek_sec = ((start_pts * tb_num * 1_000_000) // tb_den) / 1_000_000.0
                        cmd.extend(["-ss", f"{seek_sec:.6f}"])
                    cmd.extend([
                        "-map", f"0:{stream_idx}",
                        "-vf", vf,
                        "-fps_mode", "passthrough",
                        "-frames:v", "1",
                        "-threads", "1",
                        "-f", "image2pipe",
                        "-vcodec", "png",
                        "pipe:1",
                    ])
                    proc = subprocess.run(cmd, check=False, capture_output=True, timeout=15)
                    if proc.returncode == 0 and proc.stdout:
                        decoded_pts = self._parse_single_frame_showinfo(
                            proc.stderr,
                            expected_tb=expected_tb,
                            start_pts=start_pts,
                            end_pts_exclusive=end_pts_exclusive,
                        )
                        if decoded_pts is not None:
                            raw_png = proc.stdout
                    _assert_source_stable(fd, before)
                finally:
                    if copy_dir is not None:
                        copy_dir.cleanup()
                    os.close(fd)
        except (OSError, ValueError, subprocess.SubprocessError):
            return None

        if not raw_png or decoded_pts is None:
            return None

        sample_id = f"w-{window['window_fingerprint'][:16]}-p{decoded_pts}"
        records: list[PreviewRecord] = []
        try:
            for profile in ("CARD", "SELECTED"):
                rec = cache.put_derivative(
                    generation_id=manifest.sha256,
                    source_revision_id=entry.source_revision_id,
                    source_sha256=entry.sha256,
                    stream_index=stream_idx,
                    window_fingerprint=window["window_fingerprint"],
                    sample_id=sample_id,
                    pts=decoded_pts,
                    timebase_num=tb_num,
                    timebase_den=tb_den,
                    profile=profile,
                    raw_frame_bytes=raw_png,
                )
                records.append(rec)
        except (OSError, ValueError):
            return None
        return records

    @staticmethod
    def _commitment_sha256(payload: object) -> str:
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def _build_manifest_payload(
        self,
        scope,
        parsed: tuple[str, str, str, str],
        resolved: tuple,
        *,
        limit: int = 8,
        offset: int = 0,
    ) -> dict:
        library_id, generation_id, occurrence_id, window_fingerprint = parsed
        root, manifest, _identity, window, _binding, entry = resolved
        parent_commitment = self._commitment_sha256(
            [library_id, generation_id, occurrence_id, window_fingerprint]
        )
        cache = self.cache_for(library_id)
        cached = cache.find_derivatives(
            generation_id=generation_id,
            window_fingerprint=window_fingerprint,
        )
        win_start = int(window["start_pts"])
        win_end = int(window["end_pts_exclusive"])
        win_tb = (int(window["timebase_num"]), int(window["timebase_den"]))

        def _is_verified_record(r: PreviewRecord) -> bool:
            return (
                r.width > 0
                and r.height > 0
                and r.width * r.height <= PREVIEW_MAX_DECODED_PIXELS
                and bool(r.sample_id)
                and (int(r.timebase_num), int(r.timebase_den)) == win_tb
                and win_start <= int(r.pts) < win_end
            )

        by_profile = {r.profile: r for r in cached if _is_verified_record(r)}
        if "CARD" not in by_profile or "SELECTED" not in by_profile:
            extracted = self._extract_on_demand(cache, root, manifest, window, entry)
            if extracted:
                for r in extracted:
                    if _is_verified_record(r):
                        by_profile[r.profile] = r

        default_sample_id = f"w-{window_fingerprint[:16]}-p{win_start}"
        all_samples: list[dict] = []
        for profile in ("CARD", "SELECTED"):
            rec = by_profile.get(profile)
            if rec is not None:
                all_samples.append({
                    "sample_id": rec.sample_id,
                    "pts": int(rec.pts),
                    "timebase_num": int(rec.timebase_num),
                    "timebase_den": int(rec.timebase_den),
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

    def personal_manifest(self, scope, *, limit: int = 8, offset: int = 0) -> dict:
        if type(limit) is not int or not 1 <= limit <= 8 or type(offset) is not int or offset < 0:
            raise ValueError("MEDIA_PAGE_INVALID")
        if getattr(scope, "kind", None) != "RETAINED_WINDOW":
            raise ValueError("MEDIA_SCOPE_SHAPE_INVALID")
        parsed = self._parse_personal_selection_id(scope.selection_id)
        resolved = self._resolve_verified_window(*parsed)
        return self._build_manifest_payload(scope, parsed, resolved, limit=limit, offset=offset)

    def _read_verified_image(self, library_id: str, scope, manifest_res: dict, match: dict) -> dict:
        raw = self.cache_for(library_id).get_derivative(match["derivative_id"])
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

    def personal_frame_image(self, scope, *, profile: str) -> tuple[dict, dict] | None:
        """Resolve manifest and image bytes in a single verified pass."""
        if getattr(scope, "kind", None) != "RETAINED_WINDOW":
            raise ValueError("MEDIA_SCOPE_SHAPE_INVALID")
        parsed = self._parse_personal_selection_id(scope.selection_id)
        resolved = self._resolve_verified_window(*parsed)
        manifest_res = self._build_manifest_payload(scope, parsed, resolved, limit=8, offset=0)
        sample = next(
            (
                s for s in manifest_res["samples"]
                if s.get("profile") == profile
                and s.get("media_state") == "READY"
                and s.get("mime") == "image/jpeg"
            ),
            None,
        )
        if sample is None:
            return None
        return sample, self._read_verified_image(parsed[0], scope, manifest_res, sample)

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
        library_id, _gen, _occ, _fp = self._parse_personal_selection_id(scope.selection_id)
        return self._read_verified_image(library_id, scope, manifest_res, matches[0])
