"""Personal library production-only authority and frame preparation."""
from dataclasses import dataclass
import io
from pathlib import Path
import struct
import zlib

from PIL import Image

FRAME_PROFILE = "vip-rgb8-png-lanczos-fit512-no-upscale-level6-v1"
FRAME_LIMIT = 1 << 20
WINDOW_LIMIT = 4 * FRAME_LIMIT
STAGING_BUDGET_BYTES = 1 << 30
MAX_PRODUCTION_WINDOWS_PER_BATCH = 4


@dataclass(frozen=True)
class ProductionConfig:
    authority: str
    model_root: Path

    def __post_init__(self):
        if self.authority != "PERSONAL_LOCAL":
            raise ValueError("PERSONAL_LOCAL_REQUIRED")
        if not self.model_root.is_absolute() or not self.model_root.is_dir():
            raise ValueError("LOCAL_MODEL_DIRECTORY_REQUIRED")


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


def _validate_png_prefix(data: bytes) -> None:
    if type(data) is not bytes or not 57 <= len(data) <= FRAME_LIMIT:
        raise ValueError("INVALID_FRAME")
    if data[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
        raise ValueError("INVALID_FRAME")


def _validate_png_ihdr(data: bytes) -> tuple[int, int]:
    _validate_png_prefix(data)
    width, height = struct.unpack_from(">II", data, 16)
    if not 1 <= width <= 512:
        raise ValueError("INVALID_FRAME_PROFILE")
    if not 1 <= height <= 512:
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


def validate_window(frames):
    if type(frames) not in (tuple, list) or not 1 <= len(frames) <= 4:
        raise ValueError("INVALID_FRAME_COUNT")
    if any(type(p) is not bytes or len(p) > FRAME_LIMIT for p in frames):
        raise ValueError("INVALID_FRAME_BYTES")
    if sum(map(len, frames)) > WINDOW_LIMIT:
        raise ValueError("INVALID_WINDOW_BYTES")
    for payload in frames:
        parse_png(payload).close()
    return tuple(frames)


@dataclass(frozen=True)
class ReusedFrame:
    """Marker for a frame whose window vector is reused from a verified prior generation."""
    digest: str


@dataclass(frozen=True)
class StagedFrame:
    path: Path
    digest: str
    deferred: bool = False

    def read(self) -> bytes:
        import hashlib
        import os
        import stat

        fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid():
                raise ValueError("INVALID_STAGING_FILE")
            data = stream.read(FRAME_LIMIT + 1)
        if len(data) > FRAME_LIMIT or hashlib.sha256(data).hexdigest() != self.digest:
            raise ValueError("STAGING_DIGEST_MISMATCH")
        return data


def sample_budget(stage, *, budget_bytes: int = STAGING_BUDGET_BYTES):
    # Reserve a sentinel sample and one extra frame for re-encoding.
    remaining = budget_bytes - sum(item.stat().st_size for item in stage.iterdir() if item.is_file())
    limit = min(512, remaining // FRAME_LIMIT - 2)
    if limit < 1:
        raise ValueError("STAGING_EXHAUSTED")
    return limit


def check_sample_count(count, limit):
    if count > limit:
        raise ValueError("SAMPLE_LIMIT_EXCEEDED" if limit == 512 else "STAGING_EXHAUSTED")


def stream_timing(stream):
    from fractions import Fraction
    try:
        tb = Fraction(stream["time_base"])
        duration = int(stream["duration_ts"])
        start = int(stream["start_pts"])
        if tb <= 0 or duration <= 0:
            raise ValueError
        return tb, start, start + duration
    except (KeyError, ValueError, TypeError, ZeroDivisionError) as error:
        raise ValueError("UNSUPPORTED_STREAM_TIMING") from error


def _open_pinned_source(path: Path) -> tuple[int, tuple[int, int, int, int]]:
    import os
    import stat

    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("INVALID_SOURCE_FILE")
        return fd, (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
    except Exception:
        os.close(fd)
        raise


def _assert_source_stable(fd: int, expected: tuple[int, int, int, int]) -> None:
    import os
    import stat

    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode)
            or (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns) != expected):
        raise ValueError("SOURCE_REVISION_CHANGED")


def _stage_verified_copy(fd: int, stage: Path, expected_sha256: str):
    import hashlib
    import os
    import tempfile

    copy_dir = tempfile.TemporaryDirectory(dir=stage)
    try:
        os.chmod(copy_dir.name, 0o700)
        copy_path = Path(copy_dir.name) / "source"
        os.lseek(fd, 0, os.SEEK_SET)
        digest = hashlib.sha256()
        out_fd = os.open(copy_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            while True:
                chunk = os.read(fd, 1 << 20)
                if not chunk:
                    break
                digest.update(chunk)
                view = memoryview(chunk)
                while view:
                    written = os.write(out_fd, view)
                    view = view[written:]
        finally:
            os.close(out_fd)
        if digest.hexdigest() != expected_sha256:
            raise ValueError("SOURCE_REVISION_CHANGED")
        return copy_dir, copy_path
    except Exception:
        copy_dir.cleanup()
        raise


def decode_windows(root, entry, stage: Path, cancelled=lambda: False):
    """Sample every two seconds. Window ends use next sample or stream duration ticks."""
    import hashlib
    import json
    import os
    import subprocess
    import tempfile
    from fractions import Fraction
    from persistent_local_index.media import SHOWINFO_CONFIG_TIMEBASE, SHOWINFO_FRAME_TIMING
    from .eg2_runtime import OrderedVideoWindow, OrderedVideoFrame
    from .personal_library_inventory import verify_source_revision, InventoryError

    if cancelled():
        raise InterruptedError
    if stage.resolve() != stage or stage.stat().st_uid != os.getuid() or stage.stat().st_mode & 0o077:
        raise ValueError("PRIVATE_STAGE_REQUIRED")
    try:
        verify_source_revision(root, entry)
    except InventoryError as error:
        raise ValueError("SOURCE_REVISION_CHANGED") from error
    path = root.path / entry.relative_path
    if not path.is_relative_to(root.path) or ".." in path.parts or stage.is_relative_to(root.path):
        raise ValueError("INVALID_PATH")
    options = ["-protocol_whitelist", "file", "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts"]
    source_fd, stat_before = _open_pinned_source(path)
    stage_copy_dir = None
    try:
        use_fd = True
        input_target = f"/dev/fd/{source_fd}"

        def run_probe(target: str, pass_fd: bool):
            kwargs = {"pass_fds": (source_fd,)} if pass_fd else {}
            if pass_fd:
                os.lseek(source_fd, 0, os.SEEK_SET)
            return subprocess.run(
                [os.environ["VIP_FFPROBE"], "-v", "error", *options,
                 "-select_streams", "V:0", "-show_entries",
                 "stream=index,time_base,start_pts,duration_ts,width,height",
                 "-of", "json", target],
                capture_output=True, check=True, timeout=20, **kwargs,
            )

        try:
            probe = run_probe(input_target, True)
        except subprocess.CalledProcessError:
            stage_copy_dir, copy_path = _stage_verified_copy(source_fd, stage, entry.sha256)
            use_fd = False
            input_target = str(copy_path)
            probe = run_probe(input_target, False)

        stream, = json.loads(probe.stdout)["streams"]
        if stream["width"] * stream["height"] > 32_000_000:
            raise ValueError("SOURCE_TOO_LARGE")
        tb, start, end = stream_timing(stream)
        limit = sample_budget(stage)
        index = int(stream["index"])
        policy = SAMPLING
        frames = []

        def run_decode(tmp_dir: str, target: str, pass_fd: bool):
            vf = ("select='isnan(prev_selected_t)+gte(t-prev_selected_t,2)',showinfo,"
                  "scale=w='min(iw,512)':h='min(ih,512)':force_original_aspect_ratio=decrease:"
                  "flags=lanczos,format=rgb24")
            cmd = [os.environ["VIP_FFMPEG"], "-nostdin", "-hide_banner", "-nostats", "-copyts",
                   *options, "-i", target, "-map", f"0:{index}", "-vf", vf,
                   "-fps_mode", "passthrough", "-frames:v", str(limit + 1), "-threads", "1",
                   str(Path(tmp_dir) / "%06d.png")]
            kwargs = {"pass_fds": (source_fd,)} if pass_fd else {}
            if pass_fd:
                os.lseek(source_fd, 0, os.SEEK_SET)
            with subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, **kwargs) as process:
                try:
                    for _ in range(1200):
                        if cancelled():
                            raise InterruptedError
                        try:
                            _, log = process.communicate(timeout=.1)
                            break
                        except subprocess.TimeoutExpired:
                            continue
                    else:
                        raise TimeoutError("DECODE_TIMEOUT")
                finally:
                    if process.poll() is None:
                        process.kill()
                        process.wait()
            return process.returncode, log

        with tempfile.TemporaryDirectory(dir=stage) as tmp:
            returncode, log = run_decode(tmp, input_target, use_fd)
            if returncode and use_fd:
                for leftover in Path(tmp).glob("*.png"):
                    leftover.unlink()
                stage_copy_dir, copy_path = _stage_verified_copy(source_fd, stage, entry.sha256)
                use_fd = False
                input_target = str(copy_path)
                returncode, log = run_decode(tmp, input_target, False)
            if returncode:
                raise ValueError("DECODE_FAILED")
            lines = "\n".join(line for line in log.decode(errors="replace").splitlines()
                              if line.startswith("[Parsed_showinfo_"))
            bases = SHOWINFO_CONFIG_TIMEBASE.findall(lines)
            pts = [int(m.group("pts")) for m in SHOWINFO_FRAME_TIMING.finditer(lines)]
            images = sorted(Path(tmp).glob("*.png"))
            check_sample_count(len(images), limit)
            if (not bases or any(Fraction(b) != tb for b in bases) or not 0 < len(images) <= 512
                    or len(images) != len(pts) or pts != sorted(set(pts)) or pts[-1] >= end):
                raise ValueError("UNVERIFIED_NATIVE_TIMING")
            for tick, image in zip(pts, images):
                if cancelled():
                    raise InterruptedError
                data = prepare_png(image.read_bytes())
                image.unlink()
                parse_png(data).close()
                digest = hashlib.sha256(data).hexdigest()
                target = stage / digest
                if not target.exists():
                    with target.open("xb") as output:
                        output.write(data)
                staged = StagedFrame(target, digest)
                staged.read()
                frames.append(OrderedVideoFrame(f"{index}-{tick}", tick, digest, staged))
        _assert_source_stable(source_fd, stat_before)
        verify_source_revision(root, entry)
        return tuple(OrderedVideoWindow(entry.sha256, index, pts[i],
                                        pts[i+4] if i+4 < len(pts) else end,
                                        tb.numerator, tb.denominator, CONSTRUCTION,
                                        policy, 1, tuple(frames[i:i+4]))
                     for i in range(0, len(frames), 4))
    finally:
        if stage_copy_dir is not None:
            stage_copy_dir.cleanup()
        os.close(source_fd)


def guard_mps(mps, *, initialize=False):
    import os
    import sys
    import time
    limit = 6 << 30
    if initialize:
        mps.set_per_process_memory_fraction(min(1.0, limit / mps.recommended_max_memory()))
    allocated = mps.current_allocated_memory()
    if allocated > limit:
        raise MemoryError("MPS_BUDGET_EXCEEDED")
    print("MPS", os.getpid(), time.monotonic_ns(), allocated, mps.driver_allocated_memory(),
          "constructor" if initialize else "sample", file=sys.stderr, flush=True)


def open_encoder(config: ProductionConfig):
    """Use the EG2 direct-modality constructor contract inside the locked worker."""
    import hashlib
    import os

    if type(config) is not ProductionConfig or config.authority != "PERSONAL_LOCAL":
        raise ValueError("PERSONAL_LOCAL_REQUIRED")
    if any(os.getenv(key) != "1" for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE",
                                             "HF_HUB_DISABLE_TELEMETRY")):
        raise ValueError("OFFLINE_REQUIRED")
    from persistent_local_index.model_space import canonical_json
    from .eg2_candidate_identity import _PINNED_MODEL
    from .eg2_model_loader import verify_eg2_artifact_inventory

    inventory = verify_eg2_artifact_inventory(config.model_root)
    if hashlib.sha256(canonical_json(inventory).encode()).hexdigest() != _PINNED_MODEL["model_inventory_sha256"]:
        raise ValueError("UNVERIFIED_EG2_INVENTORY")
    import copy
    import torch
    from sentence_transformers import SentenceTransformer

    if not torch.backends.mps.is_available():
        raise RuntimeError("MPS_REQUIRED")
    guard_mps(torch.mps, initialize=True)
    model = SentenceTransformer(str(config.model_root), device="mps", local_files_only=True,
                                model_kwargs={"torch_dtype": torch.bfloat16})
    modalities = copy.deepcopy(model[0].modality_config)
    if "message" not in modalities or model.device.type != "mps":
        raise ValueError("INVALID_EG2_RUNTIME")
    del modalities["message"]
    model[0].modality_config = modalities
    return model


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


def _decode_single_video_frame(value, max_b64: int):
    import base64

    if type(value) is not str or len(value) > max_b64:
        raise ValueError("INVALID_FRAME")
    raw = base64.b64decode(value, validate=True)
    return parse_png(raw), len(raw)


def _decode_single_video(video, max_b64: int, opened: list) -> tuple[list, int]:
    if type(video) is not list or not 1 <= len(video) <= 4:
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


def _decode_video_batch(videos):
    if type(videos) is not list or not 1 <= len(videos) <= MAX_PRODUCTION_WINDOWS_PER_BATCH:
        raise ValueError("INVALID_VIDEO")
    max_b64 = ((FRAME_LIMIT + 2) // 3) * 4
    batch_limit = MAX_PRODUCTION_WINDOWS_PER_BATCH * WINDOW_LIMIT
    decoded_videos = []
    opened = []
    total_bytes = 0
    try:
        for video in videos:
            win_frames, win_bytes = _decode_single_video(video, max_b64, opened)
            total_bytes += win_bytes
            if total_bytes > batch_limit:
                raise ValueError("INVALID_VIDEO")
            decoded_videos.append(win_frames)
        return decoded_videos, opened
    except Exception:
        _close_images(opened)
        raise


def infer(model, request):
    import numpy as np
    from .personal_model_ipc import MAX_TEXT_BYTES

    if type(request) is not dict or request.get("protocol_version") != 1:
        raise ValueError("INVALID_PROTOCOL")
    opts = dict(convert_to_numpy=True, normalize_embeddings=False, show_progress_bar=False)
    texts = request.get("texts")
    if request.get("operation") == "EMBED_TEXTS":
        if type(texts) is not list or not 1 <= len(texts) <= 128 or "video_payloads" in request:
            raise ValueError("INVALID_TEXT")
        for t in texts:
            if type(t) is not str or not t:
                raise ValueError("INVALID_TEXT")
            try:
                encoded_len = len(t.encode("utf-8", "strict"))
            except UnicodeError as error:
                raise ValueError("INVALID_TEXT") from error
            if encoded_len > MAX_TEXT_BYTES:
                raise ValueError("PERSONAL_MODEL_TEXT_TOO_LONG")
        count = len(texts)
        result = model.encode_query(texts, prompt_name="Retrieval-query", batch_size=1, **opts)
    elif request.get("operation") == "EMBED_VIDEOS":
        if texts != []:
            raise ValueError("INVALID_VIDEO")
        decoded_videos, opened = _decode_video_batch(request.get("video_payloads"))
        count = len(decoded_videos)
        try:
            options = dict(do_sample_frames=False, max_frames=max(len(vf) for vf in decoded_videos),
                           max_soft_tokens=140, add_timestamps=False)
            result = model.encode([{"video": vf} for vf in decoded_videos],
                                  processing_kwargs={"video": options}, prompt_name=None, **opts)
        finally:
            for frame in opened:
                frame.close()
    else:
        raise ValueError("UNSUPPORTED_OPERATION")
    vectors = np.asarray(result, dtype=np.float32)
    if vectors.shape != (count, 768) or not np.isfinite(vectors).all():
        raise ValueError("INVALID_EG2_VECTOR")
    norms = np.linalg.norm(vectors.astype(np.float64), axis=1, keepdims=True)
    if np.any(norms <= 0):
        raise ValueError("INVALID_EG2_NORM")
    return (vectors / norms).astype(np.float32).tolist()


def _handle_worker_error(connection, request, error: Exception, torch) -> bool:
    if isinstance(error, MemoryError) and str(error) == "MPS_BUDGET_EXCEEDED":
        if hasattr(torch.mps, "empty_cache"):
            torch.mps.empty_cache()
        connection.send({"kind": "error", "seq": request.get("seq"), "code": "MPS_BUDGET_EXCEEDED"})
        return True
    if isinstance(error, ValueError) and str(error) in _DETERMINISTIC_INPUT_ERRORS:
        connection.send({"kind": "error", "seq": request.get("seq"), "code": str(error)})
        return True
    connection.send({"kind": "error", "code": "PRODUCTION_INFERENCE_FAILED"})
    return False


def production_worker(connection, config: ProductionConfig):
    """WorkerGuardian invokes this target after acquiring its worker lock."""
    model = open_encoder(config)
    import torch
    guard_mps(torch.mps)
    connection.send({"kind": "ready"})
    while True:
        request = connection.recv()
        if request.get("kind") == "close":
            return
        try:
            vectors = infer(model, request)
            torch.mps.synchronize()
            guard_mps(torch.mps)
        except Exception as error:
            if _handle_worker_error(connection, request, error, torch):
                continue
            return
        connection.send({"kind": "result", "result": {"vectors": vectors}})
        del request


CONSTRUCTION = "four-ordered-samples-or-tail-v1"
SAMPLING = "native-2s-four-v1-ffmpeg-rgb24-fit512-" + FRAME_PROFILE


def production_profile():
    from .eg2_candidate_identity import _PINNED_MODEL as pin
    space = dict(schema_id="vip07.video-space.v1", model_identity=pin["model_inventory_sha256"],
                 processor_identity=pin["processor_digest"], representation_kind="VIDEO_WINDOW",
                 encoder_contract_id="eg2-direct-v2-personal-rgb-140-v1",
                 d01_fingerprint="4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
                 dimension=768, dtype="<f4", normalization_tolerance=1e-6)
    policy = dict(schema_id="vip07.video-policy.v1", window_construction_id=CONSTRUCTION,
                  sampling_policy_id=SAMPLING, sampling_policy_version=1,
                  preprocessing_id=FRAME_PROFILE, stream_selection_policy_id="ffprobe-V0",
                  source_time_policy_id="copyts-showinfo-native-ticks-v1")
    return space, policy, pin["runtime_identity"] + ":" + pin["model_revision"]


def production_release():
    import hashlib
    import json
    from .personal_model_ipc import ReleaseIdentity
    from .eg2_candidate_identity import _PINNED_MODEL
    raw = json.dumps(production_profile(), sort_keys=True, separators=(",", ":")).encode()
    return ReleaseIdentity("personal-rgb-v1-eg2", _PINNED_MODEL["model_revision"],
                           hashlib.sha256(raw).hexdigest())


def validate_identity(identity):
    if (identity.generation["qualification_mode"] != "PERSONAL_LOCAL" or
            (identity.space, identity.policy, identity.runtime_identity) != production_profile()):
        raise ValueError("INVALID_PERSONAL_PROFILE")


def _rebind_frame(frame, stage: Path, move_to_stage: bool, seen_targets: set[Path]):
    from dataclasses import replace
    import os

    payload = frame.payload
    if type(payload) is not StagedFrame:
        return frame, 0
    target = stage / payload.digest
    moved = 0
    if not move_to_stage:
        return replace(frame, payload=StagedFrame(target, payload.digest, deferred=True)), 0
    if not target.exists() and payload.path.exists():
        os.replace(payload.path, target)
        if target not in seen_targets:
            moved = target.stat().st_size
            seen_targets.add(target)
    return replace(frame, payload=StagedFrame(target, payload.digest, deferred=False)), moved


def _rebind_staged_windows(windows, stage: Path, *, move_to_stage: bool):
    from dataclasses import replace

    rebound = []
    moved_bytes = 0
    seen_targets: set[Path] = set()
    for window in windows:
        new_frames = []
        for frame in window.frames:
            rebound_frame, moved = _rebind_frame(frame, stage, move_to_stage, seen_targets)
            moved_bytes += moved
            new_frames.append(rebound_frame)
        rebound.append(replace(window, frames=tuple(new_frames)))
    return tuple(rebound), moved_bytes


def _evict_frame(frame, protected: set[Path]):
    from dataclasses import replace

    payload = frame.payload
    if type(payload) is not StagedFrame or payload.deferred:
        return frame, 0
    freed = 0
    if payload.path not in protected and payload.path.exists():
        freed = payload.path.stat().st_size
        payload.path.unlink(missing_ok=True)
    return replace(frame, payload=StagedFrame(payload.path, payload.digest, deferred=True)), freed


def _evict_unit_group(units, indices, protected: set[Path]) -> int:
    from dataclasses import replace

    freed = 0
    for idx in indices:
        unit = units[idx]
        new_frames = []
        for frame in unit.window.frames:
            evicted_frame, delta = _evict_frame(frame, protected)
            freed += delta
            new_frames.append(evicted_frame)
        units[idx] = replace(unit, window=replace(unit.window, frames=tuple(new_frames)))
    return freed


def _staged_dir_bytes(directory: Path) -> int:
    return sum(item.stat().st_size for item in directory.iterdir() if item.is_file())


def _emit_preview(preview_sink, first, window) -> None:
    if preview_sink is None or not window.frames:
        return
    frame = window.frames[0]
    if type(frame.payload) is ReusedFrame:
        return
    raw = frame.payload.read() if hasattr(frame.payload, "read") else frame.payload
    preview_sink(entry=first, window=window, frame=frame, raw_bytes=raw)


def _decode_source_group(root, first, staging_state: dict):
    import os
    import tempfile

    stage = staging_state["stage"]
    with tempfile.TemporaryDirectory(dir=stage) as src_tmp_name:
        src_tmp = Path(src_tmp_name)
        os.chmod(src_tmp, 0o700)
        windows = decode_windows(root, first, src_tmp, staging_state["cancelled"])
        for window in windows:
            _emit_preview(staging_state["preview_sink"], first, window)
        src_bytes = _staged_dir_bytes(src_tmp)
        keep_on_disk = staging_state["retained_bytes"] + src_bytes <= staging_state["budget_bytes"]
        return _rebind_staged_windows(windows, stage, move_to_stage=keep_on_disk), keep_on_disk


def _unit_staged_paths(unit) -> list[Path]:
    return [frame.payload.path for frame in unit.window.frames if type(frame.payload) is StagedFrame]


def _protected_staged_paths(units, retained_groups: list[list[int]]) -> set[Path]:
    paths: set[Path] = set()
    for grp in retained_groups:
        for idx in grp:
            paths.update(_unit_staged_paths(units[idx]))
    return paths


def _evict_for_budget(units, staging_state: dict) -> None:
    retained_groups = staging_state["retained_groups"]
    threshold = staging_state["budget_bytes"] // 2
    while retained_groups and staging_state["retained_bytes"] > threshold:
        evict_indices = retained_groups.pop(0)
        protected = _protected_staged_paths(units, retained_groups)
        freed = _evict_unit_group(units, evict_indices, protected)
        staging_state["retained_bytes"] = max(0, staging_state["retained_bytes"] - freed)


def _load_reused_group(root, members, windows, metrics):
    from .personal_library_inventory import verify_source_revision

    for member in members:
        verify_source_revision(root, member)
    if metrics is not None:
        metrics["reused_windows"] = metrics.get("reused_windows", 0) + len(windows)
    return windows


def _load_or_decode_group(root, source_sha256, members, staging_state: dict):
    from .personal_library_inventory import verify_source_revision

    prior_map = staging_state["prior_map"]
    metrics = staging_state["metrics"]
    if source_sha256 in prior_map:
        return _load_reused_group(root, members, prior_map[source_sha256], metrics)
    for member in members[1:]:
        verify_source_revision(root, member)
    _evict_for_budget(staging_state["units"], staging_state)
    (windows, moved_bytes), kept = _decode_source_group(root, members[0], staging_state)
    staging_state["retained_bytes"] += moved_bytes
    if metrics is not None:
        metrics["fresh_windows"] = metrics.get("fresh_windows", 0) + len(windows)
    if kept:
        start = len(staging_state["units"])
        staging_state["retained_groups"].append(list(range(start, start + len(windows))))
    return windows


def prepare_library(root, inventory, stage, cancelled=lambda: False, *, preview_sink=None,
                    prior_source_windows=None, staging_budget_bytes: int = STAGING_BUDGET_BYTES,
                    metrics: dict[str, int] | None = None):
    from persistent_local_index.video_persistence import VideoBuildSpec, temporal_binding_sha256
    from .personal_library_indexing import VideoWindowUnit
    from .eg2_runtime import ordered_video_window_fingerprint

    if not inventory.entries or inventory.library_id != root.library_id:
        raise ValueError("INVALID_SOURCE_INVENTORY")
    declared, expected, units = [], [], []
    groups = {}
    reference = "personal-selected-root-" + root.library_id
    for ordinal, entry in enumerate(inventory.entries):
        groups.setdefault(entry.sha256, []).append(entry)
        declared.append(dict(inventory_ordinal=ordinal, occurrence_id=entry.occurrence_id,
                              source_revision_id=entry.source_revision_id,
                              source_sha256=entry.sha256, authorization_ref=reference))
    staging_state = dict(
        stage=stage, cancelled=cancelled, preview_sink=preview_sink,
        prior_map=prior_source_windows or {}, budget_bytes=staging_budget_bytes,
        metrics=metrics, retained_bytes=_staged_dir_bytes(stage),
        retained_groups=[], units=units,
    )
    for source_sha256, members in groups.items():
        first = members[0]
        windows = _load_or_decode_group(root, source_sha256, members, staging_state)
        for window in windows:
            temporal = {k: getattr(window, k) for k in ("stream_index", "start_pts",
                        "end_pts_exclusive", "timebase_num", "timebase_den")}
            fingerprint = ordered_video_window_fingerprint(window)
            bindings = []
            for member in members:
                binding = dict(occurrence_id=member.occurrence_id,
                               source_revision_id=member.source_revision_id,
                               authorization_ref=reference)
                binding["temporal_binding_sha256"] = temporal_binding_sha256(
                    window_fingerprint=fingerprint, source_sha256=member.sha256,
                    **binding, **temporal)
                bindings.append(binding)
            expected.append(dict(expected_ordinal=len(expected), window_fingerprint=fingerprint,
                                 source_sha256=first.sha256, construction_id=CONSTRUCTION,
                                 sampling_policy_id=SAMPLING, sampling_policy_version=1,
                                 occurrence_bindings=tuple(bindings), **temporal))
            units.append(VideoWindowUnit(first, window, tuple(bindings)))
    return VideoBuildSpec(*production_profile(), tuple(declared), tuple(expected),
                          qualification_mode="PERSONAL_LOCAL"), tuple(units)
