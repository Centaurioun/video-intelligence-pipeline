"""Private strict RGB8 PNG validation and multi-window video batch decoding."""
from __future__ import annotations

import base64
import io
import struct
import zlib

from PIL import Image

from ._personal_production_staging import FRAME_LIMIT, WINDOW_LIMIT

MAX_PRODUCTION_WINDOWS_PER_BATCH = 4
_PNG_IHDR_PREFIX = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
_PNG_RGB8_PROFILE = b"\x08\x02\0\0\0"
_VALID_PNG_DIM = range(1, 513)
_VALID_FRAME_RANGE = range(57, FRAME_LIMIT + 1)
_VALID_BATCH_RANGE = range(1, MAX_PRODUCTION_WINDOWS_PER_BATCH + 1)
_VALID_WINDOW_FRAMES = range(1, 5)


def _require(condition: bool, code: str) -> None:
    if not condition:
        raise ValueError(code)


def _validate_png_prefix(data: bytes) -> None:
    _require(type(data) is bytes, "INVALID_FRAME")
    _require(len(data) in _VALID_FRAME_RANGE, "INVALID_FRAME")
    _require(data[:16] == _PNG_IHDR_PREFIX, "INVALID_FRAME")


def _validate_png_ihdr(data: bytes) -> tuple[int, int]:
    _validate_png_prefix(data)
    width, height = struct.unpack_from(">II", data, 16)
    _require(width in _VALID_PNG_DIM, "INVALID_FRAME_PROFILE")
    _require(height in _VALID_PNG_DIM, "INVALID_FRAME_PROFILE")
    _require(data[24:29] == _PNG_RGB8_PROFILE, "INVALID_FRAME_PROFILE")
    return width, height


def _read_png_chunk(data: bytes, pos: int) -> tuple[bytes, int, int]:
    length, kind = struct.unpack_from(">I4s", data, pos)
    end = pos + 8 + length
    _require(end + 4 <= len(data), "INVALID_CHUNK")
    expected_crc = struct.unpack_from(">I", data, end)[0]
    _require(zlib.crc32(data[pos + 4:end]) == expected_crc, "INVALID_CHUNK")
    return kind, length, end + 4


def _finish_png_iend(length: int, next_pos: int, total_len: int, has_idat: bool) -> None:
    _require(length == 0, "UNSUPPORTED_CHUNK")
    _require(next_pos == total_len, "UNSUPPORTED_CHUNK")
    _require(has_idat, "INVALID_FRAME_LENGTH")


def _validate_png_chunks(data: bytes) -> tuple[int, int]:
    """Validate non-interlaced, metadata-free RGB8 PNG framing and chunk CRCs."""
    width, height = _validate_png_ihdr(data)
    pos = 8
    has_idat = False
    while pos + 12 <= len(data):
        kind, length, next_pos = _read_png_chunk(data, pos)
        if kind == b"IEND":
            _finish_png_iend(length, next_pos, len(data), has_idat)
            return width, height
        if kind == b"IDAT":
            has_idat = True
        else:
            _require(pos == 8, "UNSUPPORTED_CHUNK")
        pos = next_pos
    raise ValueError("INCOMPLETE_FRAME")


def parse_png(data: bytes) -> Image.Image:
    """Accept only the non-interlaced, metadata-free RGB8 encoder profile in one decode pass."""
    width, height = _validate_png_chunks(data)
    try:
        image = Image.open(io.BytesIO(data), formats=["PNG"])
        image.load()
    except (OSError, SyntaxError, ValueError, zlib.error) as error:
        raise ValueError("INVALID_PIXELS") from error
    if (image.mode, image.size) != ("RGB", (width, height)):
        image.close()
        raise ValueError("INVALID_FRAME_LENGTH")
    return image


def _decode_single_video_frame(value, max_b64: int):
    _require(type(value) is str, "INVALID_FRAME")
    _require(len(value) <= max_b64, "INVALID_FRAME")
    raw = base64.b64decode(value, validate=True)
    return parse_png(raw), len(raw)


def _decode_single_video(video, max_b64: int, opened: list) -> tuple[list, int]:
    _require(type(video) is list, "INVALID_VIDEO")
    _require(len(video) in _VALID_WINDOW_FRAMES, "INVALID_VIDEO")
    win_frames = []
    win_bytes = 0
    for value in video:
        img, raw_len = _decode_single_video_frame(value, max_b64)
        opened.append(img)
        win_frames.append(img)
        win_bytes += raw_len
        _require(win_bytes <= WINDOW_LIMIT, "INVALID_VIDEO")
    return win_frames, win_bytes


def _close_images(images: list) -> None:
    for img in images:
        img.close()


def _validate_video_batch_shape(videos) -> None:
    _require(type(videos) is list, "INVALID_VIDEO")
    _require(len(videos) in _VALID_BATCH_RANGE, "INVALID_VIDEO")


def _decode_batch_loop(videos, max_b64: int, opened: list):
    batch_limit = MAX_PRODUCTION_WINDOWS_PER_BATCH * WINDOW_LIMIT
    decoded_videos = []
    total_bytes = 0
    for video in videos:
        win_frames, win_bytes = _decode_single_video(video, max_b64, opened)
        total_bytes += win_bytes
        _require(total_bytes <= batch_limit, "INVALID_VIDEO")
        decoded_videos.append(win_frames)
    return decoded_videos


def _decode_video_batch(videos):
    _validate_video_batch_shape(videos)
    max_b64 = ((FRAME_LIMIT + 2) // 3) * 4
    opened = []
    try:
        return _decode_batch_loop(videos, max_b64, opened), opened
    except Exception:
        _close_images(opened)
        raise
