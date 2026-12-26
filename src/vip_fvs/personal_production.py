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


def parse_png(data: bytes) -> Image.Image:
    """Accept only the non-interlaced, metadata-free RGB8 encoder profile."""
    if (type(data) is not bytes or not 57 <= len(data) <= FRAME_LIMIT
            or data[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"):
        raise ValueError("INVALID_FRAME")
    width, height = struct.unpack_from(">II", data, 16)
    if not (1 <= width <= 512 and 1 <= height <= 512 and data[24:29] == b"\x08\x02\0\0\0"):
        raise ValueError("INVALID_FRAME_PROFILE")
    pos = 8
    compressed = bytearray()
    while pos + 12 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, pos)
        end = pos + 8 + length
        if (end + 4 > len(data)
                or zlib.crc32(data[pos+4:end]) != struct.unpack_from(">I", data, end)[0]):
            raise ValueError("INVALID_CHUNK")
        if kind == b"IDAT":
            compressed.extend(data[pos+8:end])
        elif kind == b"IEND" and length == 0 and end + 4 == len(data):
            break
        elif pos != 8:
            raise ValueError("UNSUPPORTED_CHUNK")
        pos = end + 4
    else:
        raise ValueError("INCOMPLETE_FRAME")
    expected = height * (width * 3 + 1)
    decoder = zlib.decompressobj()
    try:
        raw = decoder.decompress(compressed, expected + 1)
        if len(raw) != expected or not decoder.eof or decoder.unused_data:
            raise ValueError("INVALID_FRAME_LENGTH")
        image = Image.open(io.BytesIO(data), formats=["PNG"])
        image.load()
        return image
    except (OSError, zlib.error) as error:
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


@dataclass(frozen=True)
class StagedFrame:
    path: Path
    digest: str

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


import threading as _threading

_STAGING_COUNTERS_LOCK = _threading.Lock()
_STAGING_COUNTERS: dict[str, int] = {
    "dev_fd_hits": 0,
    "fclonefileat_fallbacks": 0,
    "byte_copy_fallbacks": 0,
}


def _record_staging_metric(key: str) -> None:
    with _STAGING_COUNTERS_LOCK:
        _STAGING_COUNTERS[key] = _STAGING_COUNTERS.get(key, 0) + 1


def get_staging_counters() -> dict[str, int]:
    """Return a snapshot of pinned-FD, APFS clonefile, and byte-copy counters."""
    with _STAGING_COUNTERS_LOCK:
        return dict(_STAGING_COUNTERS)


def reset_staging_counters() -> None:
    """Reset staging telemetry counters (primarily for deterministic testing)."""
    with _STAGING_COUNTERS_LOCK:
        for key in _STAGING_COUNTERS:
            _STAGING_COUNTERS[key] = 0


def _verify_fd_sha256(fd: int, expected_sha256: str) -> None:
    """Stream-verify full SHA-256 of an open file descriptor and rewind to offset 0."""
    import hashlib
    import os

    os.lseek(fd, 0, os.SEEK_SET)
    digest = hashlib.sha256()
    while True:
        chunk = os.read(fd, 1 << 20)
        if not chunk:
            break
        digest.update(chunk)
    if digest.hexdigest() != expected_sha256:
        raise ValueError("SOURCE_REVISION_CHANGED")
    os.lseek(fd, 0, os.SEEK_SET)


def _fclonefileat_darwin(src_fd: int, dst_dir_fd: int, dst_name: bytes, flags: int = 0) -> None:
    """Invoke macOS APFS fclonefileat(2) on a pinned source FD into a private directory FD."""
    import ctypes
    import errno
    import os
    import sys

    if sys.platform != "darwin":
        raise OSError(errno.ENOTSUP, "fclonefileat is only supported on macOS")
    libc = ctypes.CDLL(None, use_errno=True)
    fn = getattr(libc, "fclonefileat", None)
    if fn is None:
        raise OSError(errno.ENOSYS, "fclonefileat unavailable in libc")
    fn.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint32]
    fn.restype = ctypes.c_int
    ctypes.set_errno(0)
    rc = fn(src_fd, dst_dir_fd, dst_name, flags)
    if rc != 0:
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err))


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


def _is_same_device(fd: int, stage: Path) -> bool:
    import os

    try:
        return os.fstat(fd).st_dev == os.stat(stage).st_dev
    except OSError:
        return False


_CLONEFILE_FALLBACK_ERRNOS = frozenset({
    "EXDEV",
    "ENOTSUP",
    "EOPNOTSUPP",
    "EINVAL",
    "ENOSYS",
    "EPERM",
    "EACCES",
})


def _validate_and_verify_clone(copy_path: Path, expected_sha256: str) -> None:
    import os
    import stat

    clone_fd = os.open(copy_path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(clone_fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("INVALID_STAGING_FILE")
        os.fchmod(clone_fd, 0o600)
        _verify_fd_sha256(clone_fd, expected_sha256)
    finally:
        os.close(clone_fd)


def _try_stage_fclonefileat(fd: int, stage: Path, expected_sha256: str):
    import errno
    import os
    import tempfile

    fallback_codes = {getattr(errno, name) for name in _CLONEFILE_FALLBACK_ERRNOS if hasattr(errno, name)}
    copy_dir = tempfile.TemporaryDirectory(dir=stage)
    try:
        os.chmod(copy_dir.name, 0o700)
        copy_path = Path(copy_dir.name) / "source"
        dir_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
        dst_dir_fd = os.open(copy_dir.name, dir_flags)
        try:
            _fclonefileat_darwin(fd, dst_dir_fd, b"source", 0)
        finally:
            os.close(dst_dir_fd)
        _validate_and_verify_clone(copy_path, expected_sha256)
        return copy_dir, copy_path
    except OSError as exc:
        copy_dir.cleanup()
        if exc.errno in fallback_codes:
            return None
        raise
    except Exception:
        copy_dir.cleanup()
        raise


def _stage_verified_clone_or_copy(fd: int, stage: Path, expected_sha256: str):
    """Stage a private 0o600 SHA-256-verified file via APFS fclonefileat, falling back to byte copy.

    Returns ``(copy_dir, copy_path, method)`` where ``method`` is ``"fclonefileat"``
    or ``"byte_copy"``.
    """
    import sys

    if sys.platform == "darwin" and _is_same_device(fd, stage):
        cloned = _try_stage_fclonefileat(fd, stage, expected_sha256)
        if cloned is not None:
            copy_dir, copy_path = cloned
            return copy_dir, copy_path, "fclonefileat"

    copy_dir, copy_path = _stage_verified_copy(fd, stage, expected_sha256)
    return copy_dir, copy_path, "byte_copy"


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


def infer(model, request):
    import base64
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
        videos = request.get("video_payloads")
        if (texts != [] or type(videos) is not list or len(videos) != 1
                or type(videos[0]) is not list or not 1 <= len(videos[0]) <= 4):
            raise ValueError("INVALID_VIDEO")
        count = 1
        frames = []
        try:
            for value in videos[0]:
                if type(value) is not str or len(value) > ((FRAME_LIMIT + 2) // 3) * 4:
                    raise ValueError("INVALID_FRAME")
                frames.append(parse_png(base64.b64decode(value, validate=True)))
            options = dict(do_sample_frames=False, max_frames=len(frames),
                           max_soft_tokens=140, add_timestamps=False)
            result = model.encode([{"video": frames}], processing_kwargs={"video": options},
                                  prompt_name=None, **opts)
        finally:
            for frame in frames:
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
        except ValueError as error:
            code = str(error)
            if code in _DETERMINISTIC_INPUT_ERRORS:
                connection.send({"kind": "error", "seq": request.get("seq"), "code": code})
                continue
            connection.send({"kind": "error", "code": "PRODUCTION_INFERENCE_FAILED"})
            return
        except Exception:
            connection.send({"kind": "error", "code": "PRODUCTION_INFERENCE_FAILED"})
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


def prepare_library(root, inventory, stage, cancelled=lambda: False, *, preview_sink=None):
    from persistent_local_index.video_persistence import VideoBuildSpec, temporal_binding_sha256
    from .personal_library_indexing import VideoWindowUnit
    from .eg2_runtime import ordered_video_window_fingerprint
    from .personal_library_inventory import verify_source_revision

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
    for members in groups.values():
        first = members[0]
        for member in members[1:]:
            verify_source_revision(root, member)
        for window in decode_windows(root, first, stage, cancelled):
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
            if preview_sink is not None and window.frames:
                frame = window.frames[0]
                raw = frame.payload.read() if hasattr(frame.payload, "read") else frame.payload
                preview_sink(entry=first, window=window, frame=frame, raw_bytes=raw)
    return VideoBuildSpec(*production_profile(), tuple(declared), tuple(expected),
                          qualification_mode="PERSONAL_LOCAL"), tuple(units)
