"""Bounded in-window evidence. No playback, cache mutation or source path in results."""
import base64
from fractions import Fraction
import hashlib
import io
import math
import os
from pathlib import Path
import shutil
import stat
import subprocess

from PIL import Image, ImageChops, ImageStat

from .personal_motion_analysis import alignment, peak_samples


def _decode(path, window, offset_ms, *, slots=4):
    from persistent_local_index.media import SHOWINFO_CONFIG_TIMEBASE, SHOWINFO_FRAME_TIMING

    tb = Fraction(window["timebase_num"], window["timebase_den"])
    start = window["start_pts"] + math.ceil(Fraction(offset_ms, 1000) / tb)
    step = max(1, round(Fraction(1, 2) / tb))
    end = min(window["end_pts_exclusive"], start + slots * step)
    if end <= start:
        return []
    # Pick only the first actual frame in each half-second bin, including VFR.
    bucket = f"floor((pts-({start}))/{step})"
    previous = f"floor((prev_selected_pts-({start}))/{step})"
    vf = (f"trim=end_pts={end},select='gte(pts,{start})*lt(pts,{end})*(isnan(prev_selected_pts)+gt({bucket},{previous}))',"
          "showinfo,scale=320:320:force_original_aspect_ratio=decrease,"
          "pad=320:320:(ow-iw)/2:(oh-ih)/2")
    ffmpeg = os.environ.get("VIP_FFMPEG") or shutil.which("ffmpeg")
    if not ffmpeg:
        return []
    cmd = [ffmpeg, "-nostdin", "-hide_banner", "-nostats", "-copyts",
           "-protocol_whitelist", "file", "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts"]
    if start > 0:
        cmd += ["-seek_timestamp", "1", "-noaccurate_seek", "-ss", f"{float(start * tb):.6f}"]
    cmd += ["-i", str(path), "-map", f"0:{window['stream_index']}",
            "-vf", vf, "-fps_mode", "passthrough", "-frames:v", str(slots), "-threads", "1",
            "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1"]
    result = subprocess.run(cmd, capture_output=True, timeout=18, check=True)
    lines = "\n".join(line for line in result.stderr.decode(errors="replace").splitlines()
                      if line.startswith("[Parsed_showinfo_"))
    bases = SHOWINFO_CONFIG_TIMEBASE.findall(lines)
    if not bases or any(Fraction(b) != tb for b in bases):
        return []
    stamps = [int(m["pts"]) for m in SHOWINFO_FRAME_TIMING.finditer(lines) if m["pts"]]
    size = 320 * 320 * 3
    bins = [(p - start) // step for p in stamps]
    if (len(stamps) > slots or len(result.stdout) != size * len(stamps)
            or bins != sorted(set(bins)) or any(not start <= p < end for p in stamps)):
        return []
    return [(p, slot, Image.frombytes("RGB", (320, 320), result.stdout[i*size:(i+1)*size]))
            for i, (p, slot) in enumerate(zip(stamps, bins))]


def _verified_samples(service, ctx, anchor, request):
    from .personal_production import _assert_source_stable, _open_pinned_source, _stage_verified_copy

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
        sample = dict(pts=pts, width=output.width, height=output.height, profile=ctx.profile,
                      timebase_num=window["timebase_num"], timebase_den=window["timebase_den"],
                      derivative_id=f"motion-{pts}-{digest}", artifact_sha256=digest)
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
        images.append(dict(data_base64=base64.b64encode(jpeg).decode(), mime_type="image/jpeg"))
    return frames, images
