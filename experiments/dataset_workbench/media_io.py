"""Safe image decoding, pixel-cap enforcement, HEIC/sips routing, and metadata stripping."""
from __future__ import annotations

import os
from pathlib import Path
import struct
import subprocess
import tempfile
from typing import Any
import warnings

import numpy as np

try:
    from PIL import Image, ImageOps, UnidentifiedImageError
except ImportError:  # pragma: no cover - optional fallback when PIL is absent
    Image = None  # type: ignore[assignment]
    ImageOps = None  # type: ignore[assignment]
    UnidentifiedImageError = OSError  # type: ignore[assignment,misc]

DEFAULT_MAX_PIXELS = 100_000_000
SIPS_PATH = Path("/usr/bin/sips")
FFMPEG_PATH = Path("/opt/homebrew/bin/ffmpeg")
FFPROBE_PATH = Path("/opt/homebrew/bin/ffprobe")

SUPPORTED_IMAGE_EXTENSIONS: frozenset[str] = frozenset(
    {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".bmp"}
)
_HEIC_EXTENSIONS: frozenset[str] = frozenset({".heic", ".heif"})


class MediaDecodeError(ValueError):
    """Raised when an image is unreadable, malformed, or exceeds pixel caps."""


def _validate_non_flag_path(path: Path) -> Path:
    resolved = Path(path).resolve()
    if str(resolved).startswith("-"):
        raise MediaDecodeError(f"UNSAFE_PATH_PREFIX:{resolved}")
    return resolved


def _check_pixel_cap(width: int, height: int, max_pixels: int) -> None:
    if max_pixels <= 0:
        raise ValueError("max_pixels must be positive")
    if width <= 0 or height <= 0:
        raise MediaDecodeError(f"INVALID_IMAGE_DIMENSIONS:{width}x{height}")
    pixels = int(width) * int(height)
    if pixels > max_pixels:
        raise MediaDecodeError(
            f"IMAGE_PIXEL_CAP_EXCEEDED:{width}x{height}={pixels}>{max_pixels}"
        )


def _decode_with_pillow(path: Path, *, max_pixels: int) -> np.ndarray:
    assert Image is not None and ImageOps is not None
    bomb_error = getattr(Image, "DecompressionBombError", ValueError)
    bomb_warning = getattr(Image, "DecompressionBombWarning", UserWarning)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", bomb_warning)
            with Image.open(path) as img:
                w, h = img.size
                _check_pixel_cap(w, h, max_pixels)
                transposed = ImageOps.exif_transpose(img)
                tw, th = transposed.size
                _check_pixel_cap(tw, th, max_pixels)
                rgb_img = transposed.convert("RGB")
                arr = np.ascontiguousarray(np.asarray(rgb_img, dtype=np.uint8))
    except MediaDecodeError:
        raise
    except (UnidentifiedImageError, bomb_error, OSError, SyntaxError, ValueError, EOFError) as exc:
        if isinstance(exc, bomb_error):
            raise MediaDecodeError(f"IMAGE_PIXEL_CAP_EXCEEDED:{exc}") from exc
        raise MediaDecodeError(f"MALFORMED_IMAGE:{path.name}:{exc}") from exc

    if arr.ndim != 3 or arr.shape[2] != 3:
        raise MediaDecodeError(f"UNEXPECTED_CHANNEL_SHAPE:{arr.shape}")
    return arr


def _decode_with_ffmpeg(path: Path, *, max_pixels: int) -> np.ndarray:  # pragma: no cover
    if not FFMPEG_PATH.exists() or not FFPROBE_PATH.exists():
        raise MediaDecodeError("NO_IMAGE_DECODER_AVAILABLE")
    resolved = _validate_non_flag_path(path)
    probe = subprocess.run(
        [
            str(FFPROBE_PATH),
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "csv=p=0:s=x",
            str(resolved),
        ],
        check=False,
        capture_output=True,
        text=True,
        shell=False,
    )
    if probe.returncode != 0 or "x" not in probe.stdout:
        raise MediaDecodeError(f"MALFORMED_IMAGE:{path.name}")
    w_str, h_str = probe.stdout.strip().splitlines()[0].split("x", 1)
    width, height = int(w_str), int(h_str)
    _check_pixel_cap(width, height, max_pixels)

    proc = subprocess.run(
        [
            str(FFMPEG_PATH),
            "-v",
            "error",
            "-i",
            str(resolved),
            "-map_metadata",
            "-1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ],
        check=False,
        capture_output=True,
        shell=False,
    )
    expected = width * height * 3
    if proc.returncode != 0 or len(proc.stdout) != expected:
        raise MediaDecodeError(f"MALFORMED_IMAGE:{path.name}")
    return np.frombuffer(proc.stdout, dtype=np.uint8).reshape((height, width, 3)).copy()


def _convert_heic_via_sips(src_path: Path, out_png: Path) -> None:
    resolved_src = _validate_non_flag_path(src_path)
    resolved_out = _validate_non_flag_path(out_png)
    cmd = [
        str(SIPS_PATH),
        "-s",
        "format",
        "png",
        str(resolved_src),
        "--out",
        str(resolved_out),
    ]
    proc = subprocess.run(
        cmd,
        check=False,
        capture_output=True,
        text=True,
        shell=False,
    )
    if proc.returncode != 0 or not out_png.exists():
        detail = proc.stderr.strip() or proc.stdout.strip() or f"rc={proc.returncode}"
        raise MediaDecodeError(f"HEIC_DECODE_FAILED:{src_path.name}:{detail}")


def load_rgb_image(path: Path, *, max_pixels: int = DEFAULT_MAX_PIXELS) -> np.ndarray:
    """Load an image into a contiguous uint8 (H, W, 3) RGB numpy array."""
    src = Path(path)
    if not src.exists() or not src.is_file():
        raise MediaDecodeError(f"IMAGE_NOT_FOUND:{src}")
    if max_pixels <= 0:
        raise ValueError("max_pixels must be positive")

    ext = src.suffix.lower()
    if ext in _HEIC_EXTENSIONS:
        with tempfile.TemporaryDirectory(prefix="wb_heic_") as tmp_dir:
            converted = Path(tmp_dir) / "converted.png"
            _convert_heic_via_sips(src, converted)
            if Image is not None:
                return _decode_with_pillow(converted, max_pixels=max_pixels)
            return _decode_with_ffmpeg(converted, max_pixels=max_pixels)

    if Image is not None:
        return _decode_with_pillow(src, max_pixels=max_pixels)
    return _decode_with_ffmpeg(src, max_pixels=max_pixels)


def _to_rgb_array(rgb: Any) -> np.ndarray:
    if Image is not None and isinstance(rgb, Image.Image):
        rgb_img = rgb.convert("RGB")
        return np.ascontiguousarray(np.asarray(rgb_img, dtype=np.uint8))
    arr = np.asarray(rgb, dtype=np.uint8)
    if arr.ndim != 3 or arr.shape[2] != 3:
        raise ValueError(f"rgb must have shape (H, W, 3), got {arr.shape}")
    return np.ascontiguousarray(arr)


def make_thumbnail_rgb(rgb: np.ndarray, *, max_dim: int = 384) -> np.ndarray:
    """Create an aspect-preserving RGB thumbnail without upscaling small images."""
    if max_dim <= 0:
        raise ValueError("max_dim must be positive")
    arr = _to_rgb_array(rgb)
    h, w = arr.shape[:2]
    if max(h, w) <= max_dim:
        return arr.copy()
    if h >= w:
        new_h = max_dim
        new_w = max(1, round(w * (max_dim / h)))
    else:
        new_w = max_dim
        new_h = max(1, round(h * (max_dim / w)))

    if Image is not None:
        img = Image.frombytes("RGB", (w, h), arr.tobytes())
        resampling = getattr(Image, "Resampling", Image).LANCZOS
        resized = img.resize((new_w, new_h), resample=resampling)
        return np.ascontiguousarray(np.asarray(resized, dtype=np.uint8))

    # Nearest-neighbor fallback if PIL is absent
    y_idx = np.linspace(0, h - 1, new_h).astype(int)
    x_idx = np.linspace(0, w - 1, new_w).astype(int)
    return np.ascontiguousarray(arr[np.ix_(y_idx, x_idx)])


def _encode_png_stdlib(arr: np.ndarray) -> bytes:  # pragma: no cover
    import zlib

    h, w = arr.shape[:2]

    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw_rows = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    idat = zlib.compress(raw_rows, level=6)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


def save_stripped_image(
    rgb: Any,
    dest_path: Path,
    *,
    fmt: str = "PNG",
    quality: int = 92,
) -> Path:
    """Save an RGB image with all EXIF/IPTC/XMP/ICC/PNG metadata chunks stripped."""
    dest = Path(dest_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    arr = _to_rgb_array(rgb)
    h, w = arr.shape[:2]
    fmt_upper = fmt.upper()

    fd, tmp_name = tempfile.mkstemp(prefix=".wb_img_", dir=str(dest.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        if Image is not None:
            clean_img = Image.frombytes("RGB", (w, h), arr.tobytes())
            if fmt_upper == "PNG":
                clean_img.save(tmp_path, format="PNG", pnginfo=None)
            elif fmt_upper in {"JPEG", "JPG"}:
                clean_img.save(tmp_path, format="JPEG", quality=int(quality))
            elif fmt_upper == "WEBP":
                clean_img.save(tmp_path, format="WEBP", quality=int(quality))
            else:
                clean_img.save(tmp_path, format=fmt_upper)
        else:  # pragma: no cover
            if fmt_upper != "PNG":
                raise MediaDecodeError(f"FALLBACK_ONLY_SUPPORTS_PNG:{fmt_upper}")
            tmp_path.write_bytes(_encode_png_stdlib(arr))
        os.replace(tmp_path, dest)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise
    return dest


def extract_safe_local_metadata(path: Path) -> dict[str, Any]:
    """Extract JSON-safe local metadata without failing on malformed EXIF."""
    src = Path(path)
    meta: dict[str, Any] = {
        "extension": src.suffix.lower(),
        "size_bytes": src.stat().st_size,
    }
    if Image is None or src.suffix.lower() in _HEIC_EXTENSIONS:
        return meta
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with Image.open(src) as img:
                meta["format"] = img.format
                meta["mode"] = img.mode
                exif = img.getexif()
                if exif:
                    exif_summary: dict[str, Any] = {}
                    for tag_id, val in exif.items():
                        key = str(tag_id)
                        if isinstance(val, (str, int, float, bool)):
                            exif_summary[key] = val
                        elif isinstance(val, bytes):
                            exif_summary[key] = f"bytes:{len(val)}"
                        else:
                            exif_summary[key] = str(val)
                    if exif_summary:
                        meta["exif"] = exif_summary
    except Exception:
        pass
    return meta


__all__ = [
    "DEFAULT_MAX_PIXELS",
    "FFMPEG_PATH",
    "FFPROBE_PATH",
    "MediaDecodeError",
    "SIPS_PATH",
    "SUPPORTED_IMAGE_EXTENSIONS",
    "extract_safe_local_metadata",
    "load_rgb_image",
    "make_thumbnail_rgb",
    "save_stripped_image",
]
