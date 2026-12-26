"""Private strict RGB8 PNG validation and multi-window video batch decoding."""
from __future__ import annotations

import base64
import io
import struct
import zlib

from PIL import Image

from ._personal_production_staging import FRAME_LIMIT, WINDOW_LIMIT

MAX_PRODUCTION_WINDOWS_PER_BATCH = 4
_VALID_PNG_DIM = range(1, 513)
_VALID_FRAME_RANGE = range(57, FRAME_LIMIT + 1)
_VALID_BATCH_RANGE = range(1, MAX_PRODUCTION_WINDOWS_PER_BATCH + 1)
_VALID_WINDOW_FRAMES = range(1, 5)


def _validate_png_prefix(data: bytes) -> None:
    if type(data) is not bytes or len(data) not in _VALID_FRAME_RANGE:
        raise ValueError("INVALID_FRAME")
    if data[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
        raise ValueError("INVALID_FRAME")


def _validate_png_ihdr(data: bytes) -> tuple[int, int]:
    _validate_png_prefix(data)
    width, height = struct.unpack_from(">II", data, 16)
    if width not in _VALID_PNG_DIM or height not in _VALID_PNG_DIM:
        raise ValueError("INVALID_FRAME_PROFILE")
    if data[24:29] != b"\x08\x02\0\0\0":
        raise ValueError("INVALID_FRAME_PROFILE")
    return width, height


def _read_png_chunk(data: bytes, pos: int) -> tuple[bytes, int, int]:
    length, kind = struct.unpack_from(">I4s", data, pos)
    end = pos + 8 + length
    if end + 4 > len(data):
        raise ValueError("INVALID_CHUNK")
    if zlib.crc32(data[pos + 4:end]) != struct.unpack_from(">I", data, end)[0]:
        raise ValueError("INVALID_CHUNK")
    return kind, length, end + 4


def _finish_png_iend(length: int, next_pos: int, total_len: int, has_idat: bool) -> None:
    if length != 0 or next_pos != total_len:
        raise ValueError("UNSUPPORTED_CHUNK")
    if not has_idat:
        raise ValueError("INVALID_FRAME_LENGTH")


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
            pos = next_pos
            continue
        if pos != 8:
            raise ValueError("UNSUPPORTED_CHUNK")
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
    if image.mode != "RGB" or image.size != (width, height):
        image.close()
        raise ValueError("INVALID_FRAME_LENGTH")
    return image


def _decode_single_video_frame(value, max_b64: int):
    if type(value) is not str or len(value) > max_b64:
        raise ValueError("INVALID_FRAME")
    raw = base64.b64decode(value, validate=True)
    return parse_png(raw), len(raw)


def _decode_single_video(video, max_b64: int, opened: list) -> tuple[list, int]:
    if type(video) is not list or len(video) not in _VALID_WINDOW_FRAMES:
        raise ValueError("INVALID_VIDEO")
    win_frames = []
    win_bytes = 0
    for value in video:
        img, raw_len = _decode_single_video_frame(value, max_b64)
        opened.append(img)
        win_frames.append(img)
        win_bytes += raw_len
        if win_bytes > WINDOW_LIMIT:
            raise ValueError("INVALID_VIDEO")
    return win_frames, win_bytes


def _close_images(images: list) -> None:
    for img in images:
        img.close()


def _validate_video_batch_shape(videos) -> None:
    if type(videos) is not list or len(videos) not in _VALID_BATCH_RANGE:
        raise ValueError("INVALID_VIDEO")


def _decode_batch_loop(videos, max_b64: int, opened: list):
    batch_limit = MAX_PRODUCTION_WINDOWS_PER_BATCH * WINDOW_LIMIT
    decoded_videos = []
    total_bytes = 0
    for video in videos:
        win_frames, win_bytes = _decode_single_video(video, max_b64, opened)
        total_bytes += win_bytes
        if total_bytes > batch_limit:
            raise ValueError("INVALID_VIDEO")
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
