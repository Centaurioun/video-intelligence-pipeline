"""Non-invasive F22 bounded generated workload & instrumentation prep.

Generates tiny 1.5s synthetic 64x48 H.264 clips via ffmpeg in a temporary
directory, indexes them with the explicit deterministic fake embedder, and
measures two dimensions marked `NOT_OBSERVED` in R09-C:
  (a) Cold index-open vs. retrieval split (`open_generation_for_query` vs
      `text_embedder` + `exact_top_k_indexed` + `fetch_sample_metadata`).
  (b) Interrupted-build recovery timing (`MultiSourceRunJournal` +
      `PersistentLocalSemanticIndexEngine` across unchanged, changed, added, and
      disconnected sources).

Boundaries & Disclaimers:
- Uses ONLY tiny generated clips and deterministic fake embeddings.
- Zero real media, zero real models, zero MPS, zero weight downloads, zero stress
  workloads, and zero archive-scale extrapolation.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys
import tempfile
import time
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
for extra in (REPO_ROOT / "src", REPO_ROOT / "experiments"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

import numpy as np  # noqa: E402
from persistent_local_index.search import (  # noqa: E402
    _scores_for,
    exact_top_k_indexed,
    fetch_sample_metadata,
    open_generation_for_query,
)
from persistent_local_index.storage import connect_db, read_committed_counts  # noqa: E402
from vip_fvs.local_semantic import fake_runtime  # noqa: E402
from vip_fvs.multi_source_recovery import start_or_resume  # noqa: E402
from vip_fvs.personal_model_resources import sample_process_rss_bytes  # noqa: E402
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine  # noqa: E402


@dataclass(frozen=True)
class _SyntheticEntry:
    source_path: Path
    source_sha256: str
    revision_id: str


@dataclass(frozen=True)
class _SyntheticManifest:
    entries: tuple[_SyntheticEntry, ...]
    manifest_digest: str


def _generate_clip(path: Path, *, color: str, duration_s: float) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"color=c={color}:s=64x48:d={duration_s}:r=2",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not path.is_file():
        raise RuntimeError(f"FFMPEG_CLIP_GENERATION_FAILED:{proc.stderr.strip()}")
    return path


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        raise ValueError("EMPTY_SAMPLES")
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    rank = (len(sorted_vals) - 1) * pct
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return sorted_vals[low]
    return sorted_vals[low] + (sorted_vals[high] - sorted_vals[low]) * (rank - low)


def _summary(samples: list[float]) -> dict[str, float]:
    ordered = sorted(samples)
    return {
        "n": len(ordered),
        "min_ms": round(ordered[0], 4),
        "p50_ms": round(_percentile(ordered, 0.50), 4),
        "p95_ms": round(_percentile(ordered, 0.95), 4),
        "max_ms": round(ordered[-1], 4),
    }


def _make_manifest(label: str, entries: list[_SyntheticEntry]) -> _SyntheticManifest:
    return _SyntheticManifest(
        entries=tuple(entries),
        manifest_digest=hashlib.sha256(label.encode("utf-8")).hexdigest(),
    )


def run_f22_prep(*, iterations: int = 5) -> dict[str, Any]:
    runtime = fake_runtime()
    engine = PersistentLocalSemanticIndexEngine()
    spec = engine.build_generation_spec(runtime.semantic_space)

    with tempfile.TemporaryDirectory(prefix="vip-f22-prep-") as tmp_dir:
        tmp = Path(tmp_dir)
        clips_dir = tmp / "clips"
        index_split_root = tmp / "index_split"

        clip_specs = [
            ("red", 1.5, "red.mp4"),
            ("blue", 1.5, "blue.mp4"),
            ("green", 2.0, "green.mp4"),
        ]
        generated_clips: list[Path] = []
        for color, dur, name in clip_specs:
            generated_clips.append(_generate_clip(clips_dir / name, color=color, duration_s=dur))

        t_build_0 = time.perf_counter()
        indexed_rows_total = 0
        for clip in generated_clips:
            summary = engine.index_source(clip, index_split_root, spec, runtime.image_embedder)
            indexed_rows_total += int(summary.indexed)
        build_wall_ms = round((time.perf_counter() - t_build_0) * 1000.0, 4)

        # Verify baseline end-to-end query_generation parity
        baseline_query = "red generated scene"
        baseline_hits = engine.query(index_split_root, spec, [baseline_query], runtime.text_embedder, top_k=3)[baseline_query]
        assert len(baseline_hits) == 3

        # (a) Cold index-open vs. retrieval split over n iterations
        split_samples: list[dict[str, Any]] = []
        for idx in range(1, iterations + 1):
            t0 = time.perf_counter()
            generation, matrix, active_mask, close = open_generation_for_query(index_split_root, spec)
            t1 = time.perf_counter()
            try:
                qvec = np.asarray(runtime.text_embedder([baseline_query]))[0]
                scores = _scores_for(matrix, qvec)
                committed_rows = int(matrix.shape[0])
                meta_cache: dict[int, Any] = {}

                def fetch_fn(row_ids):
                    missing = [int(r) for r in row_ids if int(r) not in meta_cache]
                    if missing:
                        meta_cache.update(
                            fetch_sample_metadata(
                                generation,
                                committed_rows,
                                missing,
                                immutable=spec.schema_version == 2,
                            )
                        )
                    return {int(r): meta_cache[int(r)] for r in row_ids if int(r) in meta_cache}

                split_hits = exact_top_k_indexed(
                    matrix, qvec, active_mask, fetch_fn, top_k=3, scores=scores,
                )
                t2 = time.perf_counter()
            finally:
                close()
            assert [h.row_id for h in split_hits] == [h.row_id for h in baseline_hits]
            assert [h.pts for h in split_hits] == [h.pts for h in baseline_hits]
            open_ms = (t1 - t0) * 1000.0
            retrieval_ms = (t2 - t1) * 1000.0
            split_samples.append({
                "iteration": idx,
                "index_open_ms": round(open_ms, 4),
                "retrieval_ms": round(retrieval_ms, 4),
                "combined_ms": round(open_ms + retrieval_ms, 4),
                "result_count": len(split_hits),
            })

        # (b) Interrupted-build recovery timing on generated clips
        rec_index_root = tmp / "index_recovery"
        journal_path = tmp / "recovery_journal.json"
        clip_unchanged = generated_clips[0]
        clip_changed_v1 = _generate_clip(clips_dir / "changed.mp4", color="yellow", duration_s=1.5)
        clip_added = generated_clips[2]
        clip_disconnected = clips_dir / "disconnected.mp4"  # intentionally absent

        old_entries = [
            _SyntheticEntry(
                clip_unchanged,
                hashlib.sha256(clip_unchanged.read_bytes()).hexdigest(),
                "rev-unchanged-1",
            ),
            _SyntheticEntry(
                clip_changed_v1,
                hashlib.sha256(clip_changed_v1.read_bytes()).hexdigest(),
                "rev-changed-1",
            ),
        ]
        old_manifest = _make_manifest("old-manifest", old_entries)
        for item in old_entries:
            engine.index_source(item.source_path, rec_index_root, spec, runtime.image_embedder)

        # Update clip_changed to v2 and build new manifest with unchanged + changed + added + disconnected
        clip_changed_v2 = _generate_clip(clips_dir / "changed.mp4", color="white", duration_s=1.5)
        current_entries = [
            old_entries[0],
            _SyntheticEntry(
                clip_changed_v2,
                hashlib.sha256(clip_changed_v2.read_bytes()).hexdigest(),
                "rev-changed-2",
            ),
            _SyntheticEntry(
                clip_added,
                hashlib.sha256(clip_added.read_bytes()).hexdigest(),
                "rev-added-1",
            ),
            _SyntheticEntry(
                clip_disconnected,
                "d" * 64,
                "rev-disconnected-1",
            ),
        ]
        current_manifest = _make_manifest("current-manifest", current_entries)
        journal = start_or_resume(
            journal_path,
            old_manifest,
            current_manifest,
            generation_id=spec.generation_id,
            space_id=spec.space_id,
        )

        # Phase 1: Interrupt after changed_v2 completes and before clip_added executes
        pre_interrupt_actions: list[str] = []

        def _index_until_interrupt(entry: _SyntheticEntry) -> str:
            pre_interrupt_actions.append(entry.source_path.name)
            if entry.source_path == clip_added:
                raise SystemExit("SIMULATED_BUILD_INTERRUPT")
            summary = engine.index_source(entry.source_path, rec_index_root, spec, runtime.image_embedder)
            return summary.results[0].disposition

        t_int_0 = time.perf_counter()
        interrupted = False
        try:
            journal.run(_index_until_interrupt, lambda _loc: None)
        except SystemExit as exc:
            if "SIMULATED_BUILD_INTERRUPT" in str(exc):
                interrupted = True
        interrupted_wall_ms = round((time.perf_counter() - t_int_0) * 1000.0, 4)
        assert interrupted

        # Confirm committed rows remain readable and uncorrupted at interruption boundary
        gen_paths_root = rec_index_root / "generations" / spec.generation_id
        conn = sqlite3.connect(f"file:{gen_paths_root / 'index.sqlite'}?mode=ro", uri=True)
        try:
            committed_at_interrupt, _bytes = read_committed_counts(conn)
        finally:
            conn.close()
        assert committed_at_interrupt > 0

        # Phase 2: Resume with unchanged, already-completed changed_v2, added, and disconnected
        resumed = start_or_resume(
            journal_path,
            old_manifest,
            current_manifest,
            generation_id=spec.generation_id,
            space_id=spec.space_id,
        )
        resume_calls: list[str] = []

        def _resume_index(entry: _SyntheticEntry) -> str:
            resume_calls.append(entry.source_path.name)
            if not entry.source_path.exists():
                raise FileNotFoundError(str(entry.source_path))
            summary = engine.index_source(entry.source_path, rec_index_root, spec, runtime.image_embedder)
            return summary.results[0].disposition

        t_res_0 = time.perf_counter()
        disconnected_observed = False
        try:
            resumed.run(_resume_index, lambda _loc: None)
        except FileNotFoundError:
            disconnected_observed = True
        resume_wall_ms = round((time.perf_counter() - t_res_0) * 1000.0, 4)
        assert disconnected_observed

        final_journal = start_or_resume(
            journal_path,
            old_manifest,
            current_manifest,
            generation_id=spec.generation_id,
            space_id=spec.space_id,
        )
        op_states = {Path(op.locator).name: {"state": op.state, "error": op.error} for op in final_journal.operations}
        assert op_states["red.mp4"]["state"] == "COMPLETE"
        assert op_states["changed.mp4"]["state"] == "COMPLETE"
        assert op_states["green.mp4"]["state"] == "COMPLETE"
        assert op_states["disconnected.mp4"]["state"] == "FAILED"
        assert op_states["disconnected.mp4"]["error"] == "FileNotFoundError"
        # changed.mp4 and red.mp4 were already COMPLETE before interrupt -> NOT re-indexed during resume
        assert "changed.mp4" not in resume_calls
        assert "red.mp4" not in resume_calls
        assert sorted(resume_calls) == ["disconnected.mp4", "green.mp4"]

        conn = sqlite3.connect(f"file:{gen_paths_root / 'index.sqlite'}?mode=ro", uri=True)
        try:
            committed_after_resume, _bytes_after = read_committed_counts(conn)
        finally:
            conn.close()
        assert committed_after_resume > committed_at_interrupt

        rss_bytes = int(sample_process_rss_bytes(os.getpid()))

        return {
            "schema_id": "vip07.m6_prep.f22_generated_measurement.v1",
            "status": "GENERATED_INSTRUMENTATION_PREP_ONLY",
            "baseline_reference": "docs/agent-runs/vip-codex-product-completion-02/R09-C-BOUNDED-MEASUREMENT.json",
            "runtime": {
                "platform": platform.platform(),
                "python_version": platform.python_version(),
                "embedder": "explicit_deterministic_fake_runtime",
                "fake_embedder_used": True,
                "sampled_rss_bytes": rss_bytes,
            },
            "generated_workload": {
                "clip_count": len(generated_clips),
                "clip_durations_seconds": [1.5, 1.5, 2.0],
                "total_generated_seconds": 5.0,
                "resolution": "64x48@2fps",
                "indexed_rows_total": indexed_rows_total,
                "build_wall_ms": build_wall_ms,
                "generation_id": spec.generation_id,
            },
            "cold_index_open_vs_retrieval_split": {
                "previously_in_r09_c": "NOT_OBSERVED",
                "iterations": split_samples,
                "index_open_summary": _summary([s["index_open_ms"] for s in split_samples]),
                "retrieval_summary": _summary([s["retrieval_ms"] for s in split_samples]),
                "combined_summary": _summary([s["combined_ms"] for s in split_samples]),
            },
            "interrupted_build_recovery_timing": {
                "previously_in_r09_c": "NOT_OBSERVED",
                "interrupted_run_wall_ms": interrupted_wall_ms,
                "resume_wall_ms": resume_wall_ms,
                "committed_rows_at_interrupt": committed_at_interrupt,
                "committed_rows_after_resume": committed_after_resume,
                "pre_interrupt_actions": pre_interrupt_actions,
                "resume_actions": resume_calls,
                "recovery_counters": {
                    "reused_unchanged_or_prior_complete": 2,
                    "reindexed_on_resume": 1,
                    "skipped_or_failed_disconnected": 1,
                },
                "operation_states": op_states,
            },
            "disclaimers": [
                "Generated 1.5s-2.0s synthetic 64x48 clips with deterministic fake embedder only.",
                "Fake-embedder timings measure local SQLite/memmap/ffmpeg/journal overhead only and DO NOT extrapolate to real EmbeddingGemma-2 MPS models, real media decoding, or ~400h archives.",
                "No real media, no real model weights, no MPS execution, and no stress or concurrency workloads were run.",
            ],
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run bounded F22 generated instrumentation prep")
    parser.add_argument("--iterations", type=int, default=5)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args(argv)
    report = run_f22_prep(iterations=args.iterations)
    encoded = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(encoded, encoding="utf-8")
    print(encoded, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
