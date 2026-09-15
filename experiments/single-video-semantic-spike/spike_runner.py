#!/usr/bin/env python3
"""THROWAWAY_SPIKE_PROTOTYPE — single-video visual semantic retrieval spike.

Not production Gate-0 implementation. No network, no downloads.
"""
from __future__ import annotations
import argparse, hashlib, json, re, subprocess, sys, time
import torch
from PIL import Image
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gate0.adapters.siglip_local import LocalSiglipEmbeddingAdapter  # noqa: E402


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_stream(video: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=time_base,r_frame_rate,avg_frame_rate,width,height,codec_name",
         "-of", "json", str(video)], capture_output=True, text=True, check=True).stdout
    st = json.loads(out)["streams"][0]
    num, den = str(st.get("time_base", "1/1")).split("/")
    st["timebase_num"], st["timebase_den"] = int(num), int(den)
    return st


def enumerate_frames(video: Path) -> list[dict]:
    """Source-native PTS enumeration. Never seconds x nominal FPS."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "frame=pts,best_effort_timestamp", "-of", "json", str(video)],
        capture_output=True, text=True, check=True).stdout
    frames = []
    for i, f in enumerate(json.loads(out).get("frames", [])):
        pts = f.get("pts")
        if pts is None:
            pts = f.get("best_effort_timestamp")
        if pts is None:
            continue
        frames.append({"frame_ordinal": i, "pts": int(pts)})
    return frames


def readable(pts: int, num: int, den: int) -> str:
    total = pts * num / den
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}"


def select_coarse(frames: list[dict], num: int, den: int, every_s: float) -> list[dict]:
    """Pick the measured frame nearest each bounded temporal target."""
    if not frames:
        return []
    span = frames[-1]["pts"] * num / den
    chosen, targets, t = [], 0.0, 0.0
    while t <= span:
        best = min(frames, key=lambda f: abs(f["pts"] * num / den - t))
        if not chosen or best["frame_ordinal"] != chosen[-1]["frame_ordinal"]:
            row = dict(best)
            row["target_seconds"] = round(t, 3)
            row["timestamp"] = readable(best["pts"], num, den)
            row["timebase"] = f"{num}/{den}"
            chosen.append(row)
        t += every_s
    return chosen


def extract_frame(video: Path, ordinal: int, out_png: Path) -> None:
    """Bind pixels to the ENUMERATED ordinal (select filter), not an approximate seek."""
    subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-vf",
         f"select='eq(n\\,{ordinal})'", "-fps_mode", "passthrough", "-frames:v", "1", "-y", str(out_png)],
        check=True)


def extract_frames_batch(video: Path, ordinals: list[int], out_dir: Path) -> dict[int, Path]:
    """ONE decode pass for all sampled ordinals.

    Per-ordinal `select=eq(n,N)` re-decodes from frame 0 every time, which is
    O(samples x frames) and pathological on a long HEVC source.  A single pass
    with a summed select expression preserves the SAME ordinal binding while
    decoding the source once.  Outputs are written in ascending selected order.
    """
    ordered = sorted(ordinals)
    expr = "+".join(f"eq(n\\,{n})" for n in ordered)
    out_dir.mkdir(parents=True, exist_ok=True)
    pattern = out_dir / "batch_%06d.png"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"select='{expr}'",
         "-fps_mode", "passthrough", "-y", str(pattern)],
        check=True)
    produced = sorted(out_dir.glob("batch_*.png"))
    if len(produced) != len(ordered):
        raise RuntimeError(f"BATCH_EXTRACTION_COUNT_MISMATCH:{len(produced)}!={len(ordered)}")
    mapping = {}
    for ordinal, produced_png in zip(ordered, produced):
        final = out_dir / f"frame_{ordinal:06d}.png"
        produced_png.replace(final)
        mapping[ordinal] = final
    return mapping


SHOWINFO_PTS_TIME = re.compile(r"pts_time:([0-9]+(?:\.[0-9]+)?)")


def sample_one_pass(video: Path, every_s: float, out_dir: Path) -> list[dict]:
    """ONE sequential decode: select ~one real frame per slot and capture its MEASURED PTS.

    Replaces full per-frame ffprobe enumeration.  Selection uses the filter's
    source-native presentation time ``t`` (never N/nominal_fps), and the actual
    decoded frame's PTS is read back from the filter chain via showinfo, so the
    emitted pixels and the emitted PTS come from the SAME decoded frame.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in out_dir.glob("s_*.png"):
        stale.unlink()
    expr = ("select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,%s)',showinfo" % every_s)
    proc = subprocess.run(
        ["ffmpeg", "-v", "info", "-i", str(video), "-vf", expr,
         "-fps_mode", "passthrough", "-y", str(out_dir / "s_%06d.png")],
        capture_output=True, text=True, check=True)
    times = [float(m) for m in SHOWINFO_PTS_TIME.findall(proc.stderr)]
    files = sorted(out_dir.glob("s_*.png"))
    if len(times) != len(files) or not files:
        raise RuntimeError(f"SAMPLE_PTS_MISMATCH:{len(files)}!={len(times)}")
    st = probe_stream(video)
    num, den = st["timebase_num"], st["timebase_den"]
    rows = []
    for i, (pts_time, path) in enumerate(zip(times, files)):
        pts = int(round(pts_time * den))
        rows.append({"index": i, "pts": pts, "pts_time": pts_time,
                     "timebase": f"{num}/{den}", "timestamp": readable(pts, num, den),
                     "file": path.name})
    return rows


def to_vector(result) -> list[float]:
    for attr in ("vector", "embedding", "values", "data"):
        v = getattr(result, attr, None)
        if v is not None:
            return [float(x) for x in v]
    if isinstance(result, dict):
        for attr in ("vector", "embedding", "values"):
            if attr in result:
                return [float(x) for x in result[attr]]
    raise RuntimeError("NO_VECTOR_ON_EMBEDDING_RESULT")


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    return dot / (na * nb) if na and nb else 0.0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--model-root", required=True)
    ap.add_argument("--weights-sha256", required=True)
    ap.add_argument("--query", action="append", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--every-seconds", type=float, default=4.5)
    ap.add_argument("--top-k", type=int, default=5)
    ap.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    ap.add_argument("--batch-size", type=int, default=8)
    a = ap.parse_args(argv)

    t_start = time.perf_counter()
    timing = {}
    video, out = Path(a.video).resolve(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    thumbs = out / "thumbnails"
    thumbs.mkdir(exist_ok=True)

    src_sha = sha256_file(video)

    t0 = time.perf_counter()
    stream = probe_stream(video)
    timing["metadata_probe_seconds"] = round(time.perf_counter() - t0, 3)
    num, den = stream["timebase_num"], stream["timebase_den"]

    t0 = time.perf_counter()
    rows = sample_one_pass(video, a.every_seconds, thumbs)
    timing["sample_extraction_seconds"] = round(time.perf_counter() - t0, 3)
    pngs = [thumbs / r["file"] for r in rows]

    if a.device == "mps" and not (torch.backends.mps.is_built()
                                  and torch.backends.mps.is_available()):
        raise SystemExit("MPS_REQUESTED_BUT_UNAVAILABLE")
    t0 = time.perf_counter()
    adapter = LocalSiglipEmbeddingAdapter.load_cpu(
        Path(a.model_root), expected_weights_sha256=a.weights_sha256)
    timing["model_cold_load_seconds"] = round(time.perf_counter() - t0, 3)
    dev = torch.device(a.device)
    adapter.model.to(dev).eval()

    t0 = time.perf_counter()
    image_vectors = []
    with torch.inference_mode():
        for i in range(0, len(pngs), a.batch_size):
            chunk = pngs[i:i + a.batch_size]
            ims = [Image.open(p).convert("RGB") for p in chunk]
            inp = adapter.processor(images=ims, return_tensors="pt")
            inp = {k: (v.to(dev) if hasattr(v, "to") else v) for k, v in inp.items()}
            feats = adapter.model.get_image_features(**inp).pooler_output.detach().to("cpu")
            if a.device == "mps":
                torch.mps.synchronize()
            for row, png, f in zip(rows[i:i + a.batch_size], chunk, feats):
                image_vectors.append({"row": row, "png": png.name,
                                      "vector": [float(x) for x in f]})
    timing["image_embed_seconds"] = round(time.perf_counter() - t0, 3)

    t0 = time.perf_counter()
    text_vecs = {}
    with torch.inference_mode():
        ti = adapter.processor(text=list(a.query), padding="max_length", return_tensors="pt")
        ti = {k: (v.to(dev) if hasattr(v, "to") else v) for k, v in ti.items()}
        tf = adapter.model.get_text_features(**ti).pooler_output.detach().to("cpu")
        if a.device == "mps":
            torch.mps.synchronize()
        for q, f in zip(a.query, tf):
            text_vecs[q] = [float(x) for x in f]
    timing["text_embed_seconds"] = round(time.perf_counter() - t0, 3)

    t0 = time.perf_counter()
    results = {"source_video": str(video), "source_sha256": src_sha, "stream": stream,
               "device": a.device, "batch_size": a.batch_size,
               "sampled_frame_count": len(rows), "every_seconds": a.every_seconds,
               "sampled_pts": [r["pts"] for r in rows], "queries": []}
    report = [f"# Single-video semantic spike (one-pass sampler)", "",
              f"- source: `{video}`", f"- sha256: `{src_sha}`",
              f"- timebase: `{num}/{den}`", f"- sampled frames: {len(rows)}", ""]
    for q in a.query:
        qv = text_vecs[q]
        ranked = sorted(
            ({"rank": 0, "score": cosine(qv, e["vector"]),
              "frame_ordinal": e["row"]["index"], "pts": e["row"]["pts"],
              "pts_time": e["row"]["pts_time"], "timebase": e["row"]["timebase"],
              "timestamp": e["row"]["timestamp"], "thumbnail": e["png"]}
             for e in image_vectors), key=lambda r: -r["score"])[:a.top_k]
        for i, r in enumerate(ranked, 1):
            r["rank"] = i
        results["queries"].append({"query": q, "top_matches": ranked})
        report += [f"## Query: `{q}`", "", "| rank | score | timestamp | pts | timebase | thumb |",
                   "|---|---|---|---|---|---|"]
        for r in ranked:
            report.append(f"| {r['rank']} | {r['score']:.4f} | {r['timestamp']} | "
                          f"{r['pts']} | {r['timebase']} | `{r['thumbnail']}` |")
        report.append("")
    timing["rank_report_seconds"] = round(time.perf_counter() - t0, 3)
    timing["total_wall_seconds"] = round(time.perf_counter() - t_start, 3)

    results["timing"] = timing
    (out / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    (out / "report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "sampled": len(rows), "queries": len(a.query),
                      "device": a.device, "out": str(out), "timing": timing}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
