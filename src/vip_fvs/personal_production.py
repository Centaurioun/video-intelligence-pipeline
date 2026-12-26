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


def _validate_png_ihdr_profile(data: bytes) -> tuple[int, int]:
    width, height = struct.unpack_from(">II", data, 16)
    if not (1 <= width <= 512 and 1 <= height <= 512):
        raise ValueError("INVALID_FRAME_PROFILE")
    if data[24:29] != b"\x08\x02\0\0\0":
        raise ValueError("INVALID_FRAME_PROFILE")
    return width, height


def _validate_png_header(data: bytes) -> tuple[int, int]:
    if type(data) is not bytes or not 57 <= len(data) <= FRAME_LIMIT:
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


def _open_staged_fd(path: Path) -> int:
    import errno
    import os

    try:
        return os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise ValueError("INVALID_STAGING_FILE") from exc
        raise


@dataclass(frozen=True)
class StagedFrame:
    path: Path
    digest: str

    def read(self) -> bytes:
        import hashlib
        import os
        import stat

        fd = _open_staged_fd(self.path)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid():
                raise ValueError("INVALID_STAGING_FILE")
            data = stream.read(FRAME_LIMIT + 1)
        if len(data) > FRAME_LIMIT or hashlib.sha256(data).hexdigest() != self.digest:
            raise ValueError("STAGING_DIGEST_MISMATCH")
        return data


def sample_budget(stage):
    # Reserve a sentinel sample and one extra frame for re-encoding.
    remaining = (1 << 30) - sum(item.stat().st_size for item in stage.iterdir())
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


def _resolve_decode_scratch_stage(stage: Path, frame_cache) -> Path:
    import os

    scratch_stage = frame_cache.tmp_dir if frame_cache is not None else stage
    if (scratch_stage.resolve() != scratch_stage
            or scratch_stage.stat().st_uid != os.getuid()
            or scratch_stage.stat().st_mode & 0o077):
        raise ValueError("PRIVATE_STAGE_REQUIRED")
    return scratch_stage


def _resolve_decode_limit(stage: Path, frame_cache) -> int:
    if frame_cache is not None:
        return min(512, max(1, frame_cache.max_bytes // FRAME_LIMIT))
    return sample_budget(stage)


def _stage_frame_to_dir(stage: Path, data: bytes, digest: str) -> StagedFrame:
    target = stage / digest
    if not target.exists():
        with target.open("xb") as output:
            output.write(data)
    staged = StagedFrame(target, digest)
    staged.read()
    return staged


def _stage_decoded_frame(data: bytes, digest: str, stage: Path, cache_ctx: tuple) -> tuple[StagedFrame, bool]:
    frame_cache, cancelled = cache_ctx
    if frame_cache is not None:
        return frame_cache.stage_frame_bytes(data, digest, pin=True, cancelled=cancelled), True
    return _stage_frame_to_dir(stage, data, digest), False


def _cleanup_decode_resources(source_fd: int, stage_copy_dir, frame_cache, pinned_digests: list[str]) -> None:
    import os

    if frame_cache is not None and pinned_digests:
        frame_cache.unpin_frames(pinned_digests)
    if stage_copy_dir is not None:
        stage_copy_dir.cleanup()
    os.close(source_fd)


def decode_windows(root, entry, stage: Path, cancelled=lambda: False, *, frame_cache=None):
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
    scratch_stage = _resolve_decode_scratch_stage(stage, frame_cache)
    try:
        verify_source_revision(root, entry)
    except InventoryError as error:
        raise ValueError("SOURCE_REVISION_CHANGED") from error
    path = root.path / entry.relative_path
    if not path.is_relative_to(root.path) or ".." in path.parts or scratch_stage.is_relative_to(root.path):
        raise ValueError("INVALID_PATH")
    options = ["-protocol_whitelist", "file", "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts"]
    source_fd, stat_before = _open_pinned_source(path)
    stage_copy_dir = None
    pinned_digests: list[str] = []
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
            stage_copy_dir, copy_path = _stage_verified_copy(source_fd, scratch_stage, entry.sha256)
            use_fd = False
            input_target = str(copy_path)
            probe = run_probe(input_target, False)

        stream, = json.loads(probe.stdout)["streams"]
        if stream["width"] * stream["height"] > 32_000_000:
            raise ValueError("SOURCE_TOO_LARGE")
        tb, start, end = stream_timing(stream)
        limit = _resolve_decode_limit(stage, frame_cache)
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

        with tempfile.TemporaryDirectory(dir=scratch_stage) as tmp:
            returncode, log = run_decode(tmp, input_target, use_fd)
            if returncode and use_fd:
                for leftover in Path(tmp).glob("*.png"):
                    leftover.unlink()
                stage_copy_dir, copy_path = _stage_verified_copy(source_fd, scratch_stage, entry.sha256)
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
                staged, was_pinned = _stage_decoded_frame(data, digest, stage, (frame_cache, cancelled))
                if was_pinned:
                    pinned_digests.append(digest)
                frames.append(OrderedVideoFrame(f"{index}-{tick}", tick, digest, staged))
        _assert_source_stable(source_fd, stat_before)
        verify_source_revision(root, entry)
        return tuple(OrderedVideoWindow(entry.sha256, index, pts[i],
                                        pts[i+4] if i+4 < len(pts) else end,
                                        tb.numerator, tb.denominator, CONSTRUCTION,
                                        policy, 1, tuple(frames[i:i+4]))
                     for i in range(0, len(frames), 4))
    finally:
        _cleanup_decode_resources(source_fd, stage_copy_dir, frame_cache, pinned_digests)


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


def _validate_single_text(item: object, max_bytes: int) -> None:
    if type(item) is not str or not item:
        raise ValueError("INVALID_TEXT")
    try:
        encoded_len = len(item.encode("utf-8", "strict"))
    except UnicodeError as error:
        raise ValueError("INVALID_TEXT") from error
    if encoded_len > max_bytes:
        raise ValueError("PERSONAL_MODEL_TEXT_TOO_LONG")


def _validate_text_items(texts: object, request: dict) -> list[str]:
    from .personal_model_ipc import MAX_TEXT_BYTES

    if type(texts) is not list or not 1 <= len(texts) <= 128 or "video_payloads" in request:
        raise ValueError("INVALID_TEXT")
    for item in texts:
        _validate_single_text(item, MAX_TEXT_BYTES)
    return texts


def _decode_video_window_frames(video: list, all_frames: list) -> list:
    import base64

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
    if type(video) is not list or not 1 <= len(video) <= 4:
        raise ValueError("INVALID_VIDEO")


def _validate_video_batch(request: dict) -> list:
    videos = request.get("video_payloads")
    if request.get("texts") != [] or type(videos) is not list or not 1 <= len(videos) <= 4:
        raise ValueError("INVALID_VIDEO")
    for video in videos:
        _validate_video_entry(video)
    return videos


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
        for frame in all_frames:
            frame.close()


def _infer_videos(model, request: dict, opts: dict):
    videos = _validate_video_batch(request)
    return len(videos), _encode_video_batch(model, videos, opts)


def infer(model, request):
    import numpy as np

    if type(request) is not dict or request.get("protocol_version") != 1:
        raise ValueError("INVALID_PROTOCOL")
    opts = dict(convert_to_numpy=True, normalize_embeddings=False, show_progress_bar=False)
    operation = request.get("operation")
    if operation == "EMBED_TEXTS":
        texts = _validate_text_items(request.get("texts"), request)
        count = len(texts)
        result = model.encode_query(texts, prompt_name="Retrieval-query", batch_size=1, **opts)
    elif operation == "EMBED_VIDEOS":
        count, result = _infer_videos(model, request, opts)
    else:
        raise ValueError("UNSUPPORTED_OPERATION")
    vectors = np.asarray(result, dtype=np.float32)
    if vectors.shape != (count, 768) or not np.isfinite(vectors).all():
        raise ValueError("INVALID_EG2_VECTOR")
    norms = np.linalg.norm(vectors.astype(np.float64), axis=1, keepdims=True)
    if np.any(norms <= 0):
        raise ValueError("INVALID_EG2_NORM")
    return (vectors / norms).astype(np.float32).tolist()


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
            if _handle_worker_exception(connection, request, error, torch.mps):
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


def _try_load_cached_bundle(frame_cache, source_sha256: str):
    if frame_cache is None:
        return None
    from .personal_frame_cache import FrameBundleSpec

    spec = FrameBundleSpec(source_sha256, SAMPLING, FRAME_PROFILE)
    try:
        return frame_cache.load_bundle(spec, verify_frames=True)
    except ValueError as error:
        if str(error) != "STAGING_DIGEST_MISMATCH":
            raise
        frame_cache.invalidate_corrupt_bundle(source_sha256, SAMPLING, FRAME_PROFILE)
        return None


def _load_or_decode_cached_windows(root, first, stage, cache_ctx: tuple):
    cancelled, frame_cache = cache_ctx
    decoded = _try_load_cached_bundle(frame_cache, first.sha256)
    if decoded is not None:
        return decoded
    decoded = decode_windows(root, first, stage, cancelled, frame_cache=frame_cache)
    if frame_cache is not None:
        from .personal_frame_cache import BundleStoreOptions, FrameBundleSpec

        spec = FrameBundleSpec(first.sha256, SAMPLING, FRAME_PROFILE)
        frame_cache.store_bundle(spec, decoded, BundleStoreOptions(cancelled=cancelled))
    return decoded


def _group_inventory_entries(inventory, reference: str) -> tuple[list[dict], dict]:
    declared = []
    groups = {}
    for ordinal, entry in enumerate(inventory.entries):
        groups.setdefault(entry.sha256, []).append(entry)
        declared.append(dict(inventory_ordinal=ordinal, occurrence_id=entry.occurrence_id,
                             source_revision_id=entry.source_revision_id,
                             source_sha256=entry.sha256, authorization_ref=reference))
    return declared, groups


def _verify_group_revisions(root, members) -> None:
    from .personal_library_inventory import InventoryError, verify_source_revision

    try:
        for member in members:
            verify_source_revision(root, member)
    except InventoryError as error:
        raise ValueError("SOURCE_REVISION_CHANGED") from error


def _build_window_bindings(members, fingerprint: str, reference: str, temporal: dict) -> tuple[dict, ...]:
    from persistent_local_index.video_persistence import temporal_binding_sha256

    bindings = []
    for member in members:
        binding = dict(occurrence_id=member.occurrence_id,
                       source_revision_id=member.source_revision_id,
                       authorization_ref=reference)
        binding["temporal_binding_sha256"] = temporal_binding_sha256(
            window_fingerprint=fingerprint, source_sha256=member.sha256,
            **binding, **temporal)
        bindings.append(binding)
    return tuple(bindings)


def _emit_window_preview(preview_sink, first, window) -> None:
    if preview_sink is None or not window.frames:
        return
    frame = window.frames[0]
    raw = frame.payload.read() if hasattr(frame.payload, "read") else frame.payload
    preview_sink(entry=first, window=window, frame=frame, raw_bytes=raw)


def _append_group_windows(members, decoded, reference: str, sinks: tuple) -> None:
    from .eg2_runtime import ordered_video_window_fingerprint
    from .personal_library_indexing import VideoWindowUnit

    expected, units, preview_sink = sinks
    first = members[0]
    for window in decoded:
        temporal = {k: getattr(window, k) for k in ("stream_index", "start_pts",
                    "end_pts_exclusive", "timebase_num", "timebase_den")}
        fingerprint = ordered_video_window_fingerprint(window)
        bindings = _build_window_bindings(members, fingerprint, reference, temporal)
        expected.append(dict(expected_ordinal=len(expected), window_fingerprint=fingerprint,
                             source_sha256=first.sha256, construction_id=CONSTRUCTION,
                             sampling_policy_id=SAMPLING, sampling_policy_version=1,
                             occurrence_bindings=bindings, **temporal))
        units.append(VideoWindowUnit(first, window, bindings))
        _emit_window_preview(preview_sink, first, window)


def prepare_library(root, inventory, stage, cancelled=lambda: False, *, preview_sink=None, frame_cache=None):
    from persistent_local_index.video_persistence import VideoBuildSpec

    if not inventory.entries or inventory.library_id != root.library_id:
        raise ValueError("INVALID_SOURCE_INVENTORY")
    reference = "personal-selected-root-" + root.library_id
    declared, groups = _group_inventory_entries(inventory, reference)
    expected, units = [], []
    sinks = (expected, units, preview_sink)
    for members in groups.values():
        if cancelled():
            raise InterruptedError
        _verify_group_revisions(root, members)
        decoded = _load_or_decode_cached_windows(root, members[0], stage, (cancelled, frame_cache))
        _append_group_windows(members, decoded, reference, sinks)
    return VideoBuildSpec(*production_profile(), tuple(declared), tuple(expected),
                          qualification_mode="PERSONAL_LOCAL"), tuple(units)
