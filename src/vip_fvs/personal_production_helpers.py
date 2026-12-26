"""PNG validation/parsing and worker inference helpers for personal production."""
from __future__ import annotations

import base64
import io
import struct
import zlib

import numpy as np
from PIL import Image

FRAME_PROFILE = "vip-rgb8-png-lanczos-fit512-no-upscale-level6-v1"
FRAME_LIMIT = 1 << 20
WINDOW_LIMIT = 4 * FRAME_LIMIT

_DETERMINISTIC_INPUT_ERRORS = frozenset({
    "INVALID_PROTOCOL",
    "INVALID_TEXT",
    "PERSONAL_MODEL_TEXT_TOO_LONG",
    "INVALID_VIDEO",
    "INVALID_FRAME",
    "INVALID_FRAME_PROFILE",
    "INVALID_CHUNK",
    "UNSUPPORTED_CHUNK",
    "INCOMPLETE_FRAME",
    "INVALID_FRAME_LENGTH",
    "INVALID_PIXELS",
    "UNSUPPORTED_OPERATION",
})


def prepare_png(data: bytes) -> bytes:
    """Convert one private decoder output without carrying PNG metadata."""
    with Image.open(io.BytesIO(data), formats=["PNG"]) as source:
        if source.width * source.height > 32_000_000 or source.is_animated:
            raise ValueError("INVALID_SOURCE_DIMENSIONS")
        rgb = source.convert("RGB")
        rgb.info.clear()
        rgb.thumbnail((512, 512), Image.Resampling.LANCZOS, reducing_gap=None)
        out = io.BytesIO()
        rgb.save(out, format="PNG", compress_level=6)
        return out.getvalue()


def _in_range(value: int, low: int, high: int) -> bool:
    return low <= value <= high


def _validate_png_ihdr_profile(data: bytes) -> tuple[int, int]:
    width, height = struct.unpack_from(">II", data, 16)
    if not _in_range(width, 1, 512) or not _in_range(height, 1, 512):
        raise ValueError("INVALID_FRAME_PROFILE")
    if data[24:29] != b"\x08\x02\0\0\0":
        raise ValueError("INVALID_FRAME_PROFILE")
    return width, height


def _validate_png_header(data: bytes) -> tuple[int, int]:
    if type(data) is not bytes or not _in_range(len(data), 57, FRAME_LIMIT):
        raise ValueError("INVALID_FRAME")
    if data[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
        raise ValueError("INVALID_FRAME")
    return _validate_png_ihdr_profile(data)


def _validate_png_chunk(data: bytes, pos: int) -> tuple[bytes, int, int]:
    length, kind = struct.unpack_from(">I4s", data, pos)
    end = pos + 8 + length
    if end + 4 > len(data):
        raise ValueError("INVALID_CHUNK")
    if zlib.crc32(data[pos + 4:end]) != struct.unpack_from(">I", data, end)[0]:
        raise ValueError("INVALID_CHUNK")
    return kind, length, end + 4


def _assert_valid_iend(length: int, next_pos: int, total: int) -> None:
    if length != 0 or next_pos != total:
        raise ValueError("UNSUPPORTED_CHUNK")


def _step_png_chunk(data: bytes, pos: int) -> tuple[bool, bool, int]:
    kind, length, next_pos = _validate_png_chunk(data, pos)
    if kind == b"IEND":
        _assert_valid_iend(length, next_pos, len(data))
        return True, False, next_pos
    if kind == b"IDAT":
        return False, True, next_pos
    if pos != 8:
        raise ValueError("UNSUPPORTED_CHUNK")
    return False, False, next_pos


def validate_png_structure(data: bytes) -> tuple[int, int]:
    """Validate non-interlaced, metadata-free RGB8 PNG chunks without pixel decompression."""
    width, height = _validate_png_header(data)
    pos = 8
    has_idat = False
    while pos + 12 <= len(data):
        done, is_idat, pos = _step_png_chunk(data, pos)
        has_idat = has_idat or is_idat
        if done:
            break
    else:
        raise ValueError("INCOMPLETE_FRAME")
    if not has_idat:
        raise ValueError("INVALID_FRAME")
    return width, height


def parse_png(data: bytes) -> Image.Image:
    """Accept only the non-interlaced, metadata-free RGB8 encoder profile in a single decode pass."""
    width, height = validate_png_structure(data)
    try:
        image = Image.open(io.BytesIO(data), formats=["PNG"])
        if image.mode != "RGB" or image.size != (width, height):
            image.close()
            raise ValueError("INVALID_FRAME_PROFILE")
        image.load()
        return image
    except ValueError:
        raise
    except (OSError, SyntaxError, zlib.error) as error:
        raise ValueError("INVALID_PIXELS") from error


def _validate_window_frame_count(frames) -> None:
    if type(frames) not in (tuple, list) or not _in_range(len(frames), 1, 4):
        raise ValueError("INVALID_FRAME_COUNT")


def _assert_frame_bytes(payload: object) -> int:
    if type(payload) is not bytes or len(payload) > FRAME_LIMIT:
        raise ValueError("INVALID_FRAME_BYTES")
    return len(payload)


def _validate_window_frame_bytes(frames) -> None:
    total = sum(_assert_frame_bytes(payload) for payload in frames)
    if total > WINDOW_LIMIT:
        raise ValueError("INVALID_WINDOW_BYTES")


def validate_window(frames):
    _validate_window_frame_count(frames)
    _validate_window_frame_bytes(frames)
    for payload in frames:
        parse_png(payload).close()
    return tuple(frames)


def _validate_single_text(item: object, max_bytes: int) -> None:
    if type(item) is not str or not item:
        raise ValueError("INVALID_TEXT")
    try:
        encoded_len = len(item.encode("utf-8", "strict"))
    except UnicodeError as error:
        raise ValueError("INVALID_TEXT") from error
    if encoded_len > max_bytes:
        raise ValueError("PERSONAL_MODEL_TEXT_TOO_LONG")


def _assert_text_list_shape(texts: object, request: dict) -> list[str]:
    if type(texts) is not list or "video_payloads" in request:
        raise ValueError("INVALID_TEXT")
    if not _in_range(len(texts), 1, 128):
        raise ValueError("INVALID_TEXT")
    return texts


def _validate_text_items(texts: object, request: dict) -> list[str]:
    from .personal_model_ipc import MAX_TEXT_BYTES

    validated = _assert_text_list_shape(texts, request)
    for item in validated:
        _validate_single_text(item, MAX_TEXT_BYTES)
    return validated


def _decode_video_window_frames(video: list, all_frames: list) -> list:
    max_b64_len = ((FRAME_LIMIT + 2) // 3) * 4
    window_frames = []
    for value in video:
        if type(value) is not str or len(value) > max_b64_len:
            raise ValueError("INVALID_FRAME")
        img = parse_png(base64.b64decode(value, validate=True))
        all_frames.append(img)
        window_frames.append(img)
    return window_frames


def _validate_video_entry(video: object) -> None:
    if type(video) is not list or not _in_range(len(video), 1, 4):
        raise ValueError("INVALID_VIDEO")


def _assert_video_batch_shape(request: dict) -> list:
    videos = request.get("video_payloads")
    if request.get("texts") != [] or type(videos) is not list:
        raise ValueError("INVALID_VIDEO")
    if not _in_range(len(videos), 1, 4):
        raise ValueError("INVALID_VIDEO")
    return videos


def _validate_video_batch(request: dict) -> list:
    videos = _assert_video_batch_shape(request)
    for video in videos:
        _validate_video_entry(video)
    return videos


def _close_frames(frames: list) -> None:
    for frame in frames:
        frame.close()


def _encode_video_batch(model, videos: list, opts: dict):
    all_frames = []
    batch_inputs = []
    try:
        max_frames = 0
        for video in videos:
            window_frames = _decode_video_window_frames(video, all_frames)
            max_frames = max(max_frames, len(window_frames))
            batch_inputs.append({"video": window_frames})
        options = dict(do_sample_frames=False, max_frames=max_frames,
                       max_soft_tokens=140, add_timestamps=False)
        return model.encode(batch_inputs, processing_kwargs={"video": options},
                            prompt_name=None, **opts)
    finally:
        _close_frames(all_frames)


def _infer_videos(model, request: dict, opts: dict):
    videos = _validate_video_batch(request)
    return len(videos), _encode_video_batch(model, videos, opts)


def _normalize_vectors(result, count: int) -> list[list[float]]:
    vectors = np.asarray(result, dtype=np.float32)
    if vectors.shape != (count, 768) or not np.isfinite(vectors).all():
        raise ValueError("INVALID_EG2_VECTOR")
    norms = np.linalg.norm(vectors.astype(np.float64), axis=1, keepdims=True)
    if np.any(norms <= 0):
        raise ValueError("INVALID_EG2_NORM")
    return (vectors / norms).astype(np.float32).tolist()


def _dispatch_infer_operation(model, request: dict, opts: dict):
    operation = request.get("operation")
    if operation == "EMBED_TEXTS":
        texts = _validate_text_items(request.get("texts"), request)
        return len(texts), model.encode_query(texts, prompt_name="Retrieval-query", batch_size=1, **opts)
    if operation == "EMBED_VIDEOS":
        return _infer_videos(model, request, opts)
    raise ValueError("UNSUPPORTED_OPERATION")


def infer(model, request):
    if type(request) is not dict or request.get("protocol_version") != 1:
        raise ValueError("INVALID_PROTOCOL")
    opts = dict(convert_to_numpy=True, normalize_embeddings=False, show_progress_bar=False)
    count, result = _dispatch_infer_operation(model, request, opts)
    return _normalize_vectors(result, count)


def _clear_mps_cache(mps) -> None:
    if not hasattr(mps, "empty_cache"):
        return
    try:
        mps.empty_cache()
    except Exception:
        pass


def _handle_worker_exception(connection, request: dict, error: Exception, mps) -> bool:
    if isinstance(error, MemoryError) and str(error) == "MPS_BUDGET_EXCEEDED":
        _clear_mps_cache(mps)
        connection.send({"kind": "error", "seq": request.get("seq"), "code": "MPS_BUDGET_EXCEEDED"})
        return True
    if isinstance(error, ValueError) and str(error) in _DETERMINISTIC_INPUT_ERRORS:
        connection.send({"kind": "error", "seq": request.get("seq"), "code": str(error)})
        return True
    connection.send({"kind": "error", "code": "PRODUCTION_INFERENCE_FAILED"})
    return False
