"""Bounded in-window evidence. No playback, cache mutation or source path in results."""
import base64
import hashlib
import io
import math
import os
import re
import shutil
import stat
import subprocess
from fractions import Fraction
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

from .personal_motion_analysis import alignment, peak_samples

_MAX_DECODED_SIDE = 320
_SHOWINFO_FRAME_SIZE = re.compile(r"(?<!\w)s:\s*(?P<width>\d+)x(?P<height>\d+)(?!\w)")


def _decode_bounds(window, offset_ms, slots):
    tb = Fraction(window["timebase_num"], window["timebase_den"])
    start = window["start_pts"] + math.ceil(Fraction(offset_ms, 1000) / tb)
    step = max(1, round(Fraction(1, 2) / tb))
    end = min(window["end_pts_exclusive"], start + slots * step)
    return tb, start, step, end


def _build_vf(start, step, end):
    # Pick only the first actual frame in each half-second bin, including VFR.
    bucket = f"floor((pts-({start}))/{step})"
    previous = f"floor((prev_selected_pts-({start}))/{step})"
    return (
        f"trim=end_pts={end},"
        f"select='gte(pts,{start})*lt(pts,{end})*(isnan(prev_selected_pts)+gt({bucket},{previous}))',"
        f"scale={_MAX_DECODED_SIDE}:{_MAX_DECODED_SIDE}:force_original_aspect_ratio=decrease,"
        "showinfo"
    )


def _build_decode_cmd(ffmpeg, path, window, spec):
    tb, start, step, end, slots = spec
    vf = _build_vf(start, step, end)
    cmd = [
        ffmpeg, "-nostdin", "-hide_banner", "-nostats", "-copyts",
        "-protocol_whitelist", "file",
        "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts",
    ]
    if start > 0:
        cmd += ["-seek_timestamp", "1", "-noaccurate_seek", "-ss", f"{float(start * tb):.6f}"]
    cmd += [
        "-i", str(path), "-map", f"0:{window['stream_index']}",
        "-vf", vf, "-fps_mode", "passthrough", "-frames:v", str(slots), "-threads", "1",
        "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1",
    ]
    return cmd


def _parse_fraction(text):
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError):
        return None


def _valid_timebase(lines, tb):
    from persistent_local_index.media import SHOWINFO_CONFIG_TIMEBASE

    bases = SHOWINFO_CONFIG_TIMEBASE.findall(lines)
    return bool(bases) and all(_parse_fraction(base) == tb for base in bases)


def _valid_frame_size(line):
    match = _SHOWINFO_FRAME_SIZE.search(line)
    if match is None:
        return None
    width, height = int(match["width"]), int(match["height"])
    if 1 <= width <= _MAX_DECODED_SIDE and 1 <= height <= _MAX_DECODED_SIDE:
        return width, height
    return None


def _parse_frame_entry(line, timing):
    raw_pts = timing["pts"]
    dims = _valid_frame_size(line)
    if not raw_pts or dims is None:
        return None
    try:
        return int(raw_pts), dims[0], dims[1]
    except ValueError:
        return None


def _timing_lines(showinfo_lines):
    from persistent_local_index.media import SHOWINFO_FRAME_TIMING

    pairs = []
    for line in showinfo_lines:
        timing = SHOWINFO_FRAME_TIMING.search(line)
        if timing is not None:
            pairs.append((line, timing))
    return pairs


def _parse_showinfo_frames(showinfo_lines):
    entries = [_parse_frame_entry(line, timing) for line, timing in _timing_lines(showinfo_lines)]
    if None in entries:
        return None
    return entries


def _expected_byte_count(entries):
    return sum(width * height * 3 for _, width, height in entries)


def _all_in_window(entries, start, end):
    return all(start <= pts < end for pts, _, _ in entries)


def _validated_bins(entries, raw_bytes, spec):
    start, step, end, slots = spec
    bins = [(pts - start) // step for pts, _, _ in entries]
    valid = (
        len(entries) <= slots
        and len(raw_bytes) == _expected_byte_count(entries)
        and bins == sorted(set(bins))
        and _all_in_window(entries, start, end)
    )
    return bins if valid else None


def _slice_rgb_images(entries, bins, raw_bytes):
    samples = []
    offset = 0
    for (pts, width, height), slot in zip(entries, bins, strict=True):
        byte_len = width * height * 3
        frame = Image.frombytes("RGB", (width, height), raw_bytes[offset:offset + byte_len])
        samples.append((pts, slot, frame))
        offset += byte_len
    return samples


def _decode_output(result, spec):
    tb, start, step, end, slots = spec
    showinfo_lines = [
        line for line in result.stderr.decode(errors="replace").splitlines()
        if line.startswith("[Parsed_showinfo_")
    ]
    if not _valid_timebase("\n".join(showinfo_lines), tb):
        return []
    entries = _parse_showinfo_frames(showinfo_lines)
    bins = _validated_bins(entries, result.stdout, (start, step, end, slots)) if entries is not None else None
    return _slice_rgb_images(entries, bins, result.stdout) if bins is not None else []


def _decode(path, window, offset_ms, *, slots=4):
    tb, start, step, end = _decode_bounds(window, offset_ms, slots)
    ffmpeg = os.environ.get("VIP_FFMPEG") or shutil.which("ffmpeg")
    if end <= start or not ffmpeg:
        return []
    cmd = _build_decode_cmd(ffmpeg, path, window, (tb, start, step, end, slots))
    result = subprocess.run(cmd, capture_output=True, timeout=18, check=True)
    return _decode_output(result, (tb, start, step, end, slots))


def _verified_samples(service, ctx, anchor, request):
    from .personal_production import (
        _assert_source_stable,
        _open_pinned_source,
        _stage_verified_copy,
    )

    root, _, _, window, _, entry = service._resolve_verified_window(
        ctx.library_id, ctx.generation_sha, anchor.binding["occurrence_id"],
        anchor.window["window_fingerprint"])
    rel = Path(entry.relative_path)
    if rel.is_absolute() or ".." in rel.parts:
        return []
    if entry.sha256 != anchor.entry.sha256 or entry.source_revision_id != anchor.binding["source_revision_id"]:
        return []
    stage = service.state / "stage"
    stage.mkdir(exist_ok=True, mode=0o700)
    with service.cache_for(ctx.library_id)._semaphore:
        fd, before = _open_pinned_source(root.path / rel)
        try:
            folder, path = _stage_verified_copy(fd, stage, entry.sha256)
            with folder:
                info = os.lstat(path)
                if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                    return []
                samples = _decode(path, window, request["motion_offset_ms"],
                                  slots=16 if request["motion_peak"] else 4)
                _assert_source_stable(fd, before)
        finally:
            os.close(fd)
    return samples


def _review_span(samples, peak):
    if not peak:
        return samples, None, 0
    if not samples:
        return [], None, 0
    last = samples[-1][1]
    chosen, pair = peak_samples(samples)
    if not chosen:
        return [], None, 0
    first_peak = next(x[1] for x in chosen if x[0] == pair[0])
    return chosen, pair, max(0, min(first_peak - 1, last - 3))


def _encode_sample(ctx, anchor, pts, image):
    from .personal_frame_evidence import _format_frame_metadata
    from .personal_preview_adapter import encode_bounded_preview

    window = anchor.window
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    jpeg = encode_bounded_preview(buffer.getvalue(), ctx.profile)
    digest = hashlib.sha256(jpeg).hexdigest()
    with Image.open(io.BytesIO(jpeg)) as output:
        sample = {
            "pts": pts,
            "width": output.width,
            "height": output.height,
            "profile": ctx.profile,
            "timebase_num": window["timebase_num"],
            "timebase_den": window["timebase_den"],
            "derivative_id": f"motion-{pts}-{digest}",
            "artifact_sha256": digest,
        }
    meta = _format_frame_metadata(ctx, anchor, sample, len(jpeg))
    return meta, jpeg


def motion_samples(service, ctx, anchor, request):
    decoded = _verified_samples(service, ctx, anchor, request)
    samples, pair, origin = _review_span(decoded, request["motion_peak"])
    frames, images = [], []
    previous = None
    for pts, slot, image in samples:
        meta, jpeg = _encode_sample(ctx, anchor, pts, image)
        if pair is not None:
            meta["peak_pair_pts"] = pair
            meta["scan_slot"] = slot
            slot -= origin
        meta["slot"] = slot
        if previous is not None:
            meta.update(alignment(previous, image))
            diff = ImageChops.difference(image, previous)
            meta["mean_rgb_delta"] = round(sum(ImageStat.Stat(diff).mean) / 3, 3)
        previous = image
        frames.append(meta)
        images.append({"data_base64": base64.b64encode(jpeg).decode(), "mime_type": "image/jpeg"})
    return frames, images
