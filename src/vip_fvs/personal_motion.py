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

from .personal_motion_analysis import alignment, crop_active_box, peak_samples

_FRAME_SIZE = 320
_SHOWINFO_FRAME_SIZE = re.compile(r"(?<!\w)s:(?P<width>\d+)x(?P<height>\d+)(?!\w)")


def _scaled_dim(minor, major, target):
    scaled = int(Fraction(target * minor, major) + Fraction(1, 2))
    return max(1, min(target, scaled))


def active_box_for_size(width, height, *, target=_FRAME_SIZE):
    """Compute post-scale, pre-pad active bounds inside a square padded frame."""
    if min(width, height, target) <= 0:
        raise ValueError("INVALID_FRAME_DIMENSIONS")
    if width >= height:
        scaled_w, scaled_h = target, _scaled_dim(height, width, target)
    else:
        scaled_w, scaled_h = _scaled_dim(width, height, target), target
    left = (target - scaled_w) // 2
    top = (target - scaled_h) // 2
    return (left, top, left + scaled_w, top + scaled_h)


def _valid_showinfo_timebase(lines, timebase):
    from persistent_local_index.media import SHOWINFO_CONFIG_TIMEBASE

    bases = SHOWINFO_CONFIG_TIMEBASE.findall("\n".join(lines))
    return bool(bases) and all(Fraction(b) == timebase for b in bases)


def _parse_frame_line(line, timing_re):
    timing = timing_re.search(line)
    if not timing or not timing["pts"]:
        return None
    size_match = _SHOWINFO_FRAME_SIZE.search(line)
    if not size_match:
        raise ValueError("MISSING_SHOWINFO_DIMENSIONS")
    box = active_box_for_size(int(size_match["width"]), int(size_match["height"]))
    return int(timing["pts"]), box


def _parse_showinfo_lines(lines, timing_re):
    parsed = []
    for line in lines:
        item = _parse_frame_line(line, timing_re)
        if item is not None:
            parsed.append(item)
    return parsed


def _parse_showinfo_frames(stderr_text, timebase):
    from persistent_local_index.media import SHOWINFO_FRAME_TIMING

    lines = [line for line in stderr_text.splitlines()
             if line.startswith("[Parsed_showinfo_")]
    if not _valid_showinfo_timebase(lines, timebase):
        return None
    try:
        return _parse_showinfo_lines(lines, SHOWINFO_FRAME_TIMING)
    except ValueError:
        return None


def _build_ffmpeg_cmd(ffmpeg, path, window, params):
    start, end, step, slots = params
    tb = Fraction(window["timebase_num"], window["timebase_den"])
    # Pick only the first actual frame in each half-second bin, including VFR.
    bucket = f"floor((pts-({start}))/{step})"
    previous = f"floor((prev_selected_pts-({start}))/{step})"
    vf = (f"trim=end_pts={end},select='gte(pts,{start})*lt(pts,{end})*(isnan(prev_selected_pts)+gt({bucket},{previous}))',"
          "showinfo,scale=320:320:force_original_aspect_ratio=decrease,"
          "pad=320:320:(ow-iw)/2:(oh-ih)/2")
    cmd = [ffmpeg, "-nostdin", "-hide_banner", "-nostats", "-copyts",
           "-protocol_whitelist", "file", "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts"]
    if start > 0:
        cmd += ["-seek_timestamp", "1", "-noaccurate_seek", "-ss", f"{float(start * tb):.6f}"]
    cmd += ["-i", str(path), "-map", f"0:{window['stream_index']}",
            "-vf", vf, "-fps_mode", "passthrough", "-frames:v", str(slots), "-threads", "1",
            "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1"]
    return cmd


def _build_decoded_samples(raw_bytes, frames, params):
    start, end, step, slots = params
    size = _FRAME_SIZE * _FRAME_SIZE * 3
    stamps = [pts for pts, _ in frames]
    bins = [(p - start) // step for p in stamps]
    invalid_count = len(stamps) > slots or len(raw_bytes) != size * len(stamps)
    invalid_pts = bins != sorted(set(bins)) or any(not start <= p < end for p in stamps)
    if invalid_count or invalid_pts:
        return []
    samples = []
    for i, ((pts, box), slot) in enumerate(zip(frames, bins)):
        image = Image.frombytes("RGB", (_FRAME_SIZE, _FRAME_SIZE), raw_bytes[i * size:(i + 1) * size])
        crop_active_box(image, box)
        image.info["active_box"] = box
        samples.append((pts, slot, image))
    return samples


def _decode(path, window, offset_ms, *, slots=4):
    tb = Fraction(window["timebase_num"], window["timebase_den"])
    start = window["start_pts"] + math.ceil(Fraction(offset_ms, 1000) / tb)
    step = max(1, round(Fraction(1, 2) / tb))
    end = min(window["end_pts_exclusive"], start + slots * step)
    ffmpeg = os.environ.get("VIP_FFMPEG") or shutil.which("ffmpeg")
    if end <= start or not ffmpeg:
        return []
    params = (start, end, step, slots)
    cmd = _build_ffmpeg_cmd(ffmpeg, path, window, params)
    result = subprocess.run(cmd, capture_output=True, timeout=18, check=True)
    frames = _parse_showinfo_frames(result.stderr.decode(errors="replace"), tb)
    if frames is None:
        return []
    return _build_decoded_samples(result.stdout, frames, params)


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
        sample = {"pts": pts, "width": output.width, "height": output.height, "profile": ctx.profile,
                  "timebase_num": window["timebase_num"], "timebase_den": window["timebase_den"],
                  "derivative_id": f"motion-{pts}-{digest}", "artifact_sha256": digest}
    meta = _format_frame_metadata(ctx, anchor, sample, len(jpeg))
    return meta, jpeg


def _mean_rgb_delta(previous, current, active_box=None):
    prev_active = crop_active_box(previous, active_box)
    curr_active = crop_active_box(current, active_box)
    diff = ImageChops.difference(curr_active, prev_active)
    return round(sum(ImageStat.Stat(diff).mean) / 3, 3)


def _sample_parts(row):
    if len(row) == 4:
        return row[0], row[1], row[2], row[3]
    return row[0], row[1], row[2], row[2].info.get("active_box")


def _assign_slot(meta, slot, pair, origin):
    if pair is None:
        return slot
    meta["peak_pair_pts"] = pair
    meta["scan_slot"] = slot
    return slot - origin


def _pair_metrics(previous, current, prev_box, curr_box):
    if prev_box != curr_box:
        raise ValueError("MISMATCHED_ACTIVE_BOX")
    metrics = alignment(previous, current, active_box=curr_box)
    metrics["mean_rgb_delta"] = _mean_rgb_delta(previous, current, curr_box)
    return metrics


def motion_samples(service, ctx, anchor, request):
    decoded = _verified_samples(service, ctx, anchor, request)
    samples, pair, origin = _review_span(decoded, request["motion_peak"])
    frames, images = [], []
    previous, prev_box = None, None
    for row in samples:
        pts, slot, image, box = _sample_parts(row)
        meta, jpeg = _encode_sample(ctx, anchor, pts, image)
        meta["slot"] = _assign_slot(meta, slot, pair, origin)
        if previous is not None:
            meta.update(_pair_metrics(previous, image, prev_box, box))
        previous, prev_box = image, box
        frames.append(meta)
        images.append({"data_base64": base64.b64encode(jpeg).decode(), "mime_type": "image/jpeg"})
    return frames, images
