"""Shared helpers for lane-falsify-l2-concurrency probes (Root-L adversarial lane).

READ-ONLY with respect to the repository: every probe writes only under a
mkdtemp() root in /tmp.  The import path points at the repo's experiments/ tree
so the committed repair is exercised unmodified.

    PYTHONPATH=src:experiments .venv/bin/python <probe>

This lane did NOT author the R4/R5 repairs; it attacks them.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
for _p in (REPO / "src", REPO / "experiments"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

BASE_SHA = "bb764968763379effce65bf49019857e4c625a43"
LANE = (
    REPO
    / ".orchestration/software-architecture-completion-20260925-v1/goals/root-l"
    / "lanes/falsify-l2-concurrency"
)
ROW_WIDTH = 768 * 4


# --------------------------------------------------------------------------
# identity builders
# --------------------------------------------------------------------------


def make_space(**overrides):
    from persistent_local_index.model_space import SemanticSpace

    base = dict(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        processor_digest="proc",
        image_preprocessing_digest="image",
        text_preprocessing_contract="padding=max_length",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )
    base.update(overrides)
    return SemanticSpace(**base)


def make_spec(**overrides):
    from persistent_local_index.model_space import build_generation_spec

    return build_generation_spec(make_space(**overrides))


def make_spec_with_id(generation_id: str, space=None, **field_overrides):
    """A GenerationSpec with an operator-chosen id (bypasses the digest)."""
    from persistent_local_index.model_space import (
        SCHEMA_VERSION,
        SAMPLING_INTERVAL_SECONDS,
        SAMPLING_POLICY_ID,
        SAMPLING_POLICY_VERSION,
        SELECTED_STREAM_POLICY,
        GenerationSpec,
        semantic_space_id,
    )

    space = space if space is not None else make_space()
    fields = dict(
        schema_version=SCHEMA_VERSION,
        generation_id=generation_id,
        space=space,
        space_id=semantic_space_id(space),
        sampling_policy_id=SAMPLING_POLICY_ID,
        sampling_policy_version=SAMPLING_POLICY_VERSION,
        sampling_interval_seconds=SAMPLING_INTERVAL_SECONDS,
        selected_stream_policy=SELECTED_STREAM_POLICY,
    )
    fields.update(field_overrides)
    return GenerationSpec(**fields)


def spec_payload(spec) -> dict:
    from dataclasses import asdict

    return {
        "schema_version": spec.schema_version,
        "generation_id": spec.generation_id,
        "space": asdict(spec.space),
        "space_id": spec.space_id,
        "sampling_policy_id": spec.sampling_policy_id,
        "sampling_policy_version": spec.sampling_policy_version,
        "sampling_interval_seconds": spec.sampling_interval_seconds,
        "selected_stream_policy": spec.selected_stream_policy,
    }


def spec_from_payload(payload: dict):
    from persistent_local_index.model_space import GenerationSpec, SemanticSpace

    return GenerationSpec(
        schema_version=payload["schema_version"],
        generation_id=payload["generation_id"],
        space=SemanticSpace(**payload["space"]),
        space_id=payload["space_id"],
        sampling_policy_id=payload["sampling_policy_id"],
        sampling_policy_version=payload["sampling_policy_version"],
        sampling_interval_seconds=payload["sampling_interval_seconds"],
        selected_stream_policy=payload["selected_stream_policy"],
    )


# --------------------------------------------------------------------------
# tree / byte evidence
# --------------------------------------------------------------------------


def snapshot(root: Path) -> dict:
    """Recursive rel-path -> identity record (kind, size, mtime_ns, sha256)."""
    root = Path(root)
    out: dict[str, dict] = {}
    if not root.exists():
        return out
    st = root.lstat()
    out["."] = {"kind": "dir", "size": st.st_size, "mtime_ns": st.st_mtime_ns}
    for entry in sorted(root.rglob("*")):
        rel = str(entry.relative_to(root))
        try:
            st = entry.lstat()
        except FileNotFoundError:
            out[rel] = {"kind": "raced_away"}
            continue
        rec: dict = {"size": st.st_size}
        if entry.is_symlink():
            rec["kind"] = "symlink"
            rec["target"] = os.readlink(entry)
        elif entry.is_dir():
            rec["kind"] = "dir"
        else:
            rec["kind"] = "file"
            try:
                rec["sha256"] = hashlib.sha256(entry.read_bytes()).hexdigest()
            except FileNotFoundError:
                rec["kind"] = "raced_away"
        out[rel] = rec
    return out


def diff_snapshots(before: dict, after: dict) -> dict:
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    changed = sorted(k for k in (set(before) & set(after)) if before[k] != after[k])
    return {"added": added, "removed": removed, "changed": changed}


def tree_digest(root: Path) -> str:
    return hashlib.sha256(
        json.dumps(snapshot(root), sort_keys=True).encode("utf-8")
    ).hexdigest()


def db_logical_digest(db: Path) -> str | None:
    """Digest of the DB's authoritative LOGICAL state (ignores WAL sidecars).

    Covers generation_state (all columns), every table's schema and row content,
    so a byte-level btree reshuffle that preserves logic does not count as a
    mutation while any real identity/count change does.
    """
    db = Path(db)
    if not db.exists():
        return None
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        payload: dict = {}
        tables = [
            r[0]
            for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
        ]
        for table in tables:
            cur = con.execute(f"SELECT * FROM {table}")  # noqa: S608 - fixed names
            cols = [c[0] for c in cur.description]
            rows = [list(r) for r in cur.fetchall()]
            payload[table] = {"columns": cols, "rows": rows}
        schema = [
            list(r)
            for r in con.execute(
                "SELECT type, name, sql FROM sqlite_master ORDER BY type, name"
            )
        ]
        payload["__schema__"] = schema
        return hashlib.sha256(
            json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()
    finally:
        con.close()


def identity_report(root: Path) -> dict:
    """Full identity/authority evidence for one index root."""
    root = Path(root)
    gen_root = root / "generations"
    out: dict = {
        "root_exists": root.exists(),
        "generations_exists": gen_root.exists(),
        "generation_dirs": sorted(
            p.name for p in gen_root.iterdir() if p.is_dir()
        )
        if gen_root.exists()
        else [],
    }
    gens: dict = {}
    for d in sorted(gen_root.iterdir()) if gen_root.exists() else []:
        if not d.is_dir():
            continue
        entry: dict = {}
        manifest = d / "manifest.json"
        if manifest.is_file():
            try:
                entry["manifest"] = json.loads(manifest.read_text())
            except Exception as exc:  # noqa: BLE001
                entry["manifest_error"] = repr(exc)
        else:
            entry["manifest"] = None
        for name in ("index.sqlite", "vectors.f32", "writer.lock"):
            p = d / name
            entry[name] = (
                {"size": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                if p.is_file()
                else None
            )
        for name in ("thumbs", "staging"):
            p = d / name
            entry[name] = p.is_dir()
        entry["db_logical_digest"] = db_logical_digest(d / "index.sqlite")
        try:
            con = sqlite3.connect(f"file:{d / 'index.sqlite'}?mode=ro", uri=True)
            try:
                entry["generation_state"] = [
                    list(r) for r in con.execute("SELECT * FROM generation_state")
                ]
            except sqlite3.Error as exc:
                entry["generation_state_error"] = str(exc)
            finally:
                con.close()
        except sqlite3.Error as exc:
            entry["db_open_error"] = str(exc)
        gens[d.name] = entry
    out["generations"] = gens
    return out


def db_identity(db: Path) -> dict | None:
    db = Path(db)
    if not db.exists():
        return None
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        try:
            row = con.execute(
                "SELECT generation_id, schema_version, space_id, sampling_policy_id,"
                " sampling_policy_version, sampling_interval_seconds,"
                " committed_row_count, committed_vector_bytes"
                " FROM generation_state WHERE singleton=1"
            ).fetchone()
        except sqlite3.OperationalError:
            return {"no_generation_state": True}
        if row is None:
            return {"no_generation_state": True}
        return {
            "generation_id": row[0],
            "schema_version": row[1],
            "space_id": row[2],
            "sampling_policy_id": row[3],
            "sampling_policy_version": row[4],
            "sampling_interval_seconds": row[5],
            "committed_row_count": row[6],
            "committed_vector_bytes": row[7],
        }
    finally:
        con.close()


def sha256_file(path: Path) -> str | None:
    path = Path(path)
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --------------------------------------------------------------------------
# deterministic vectors (no model, no network)
# --------------------------------------------------------------------------


def deterministic_vector(seed: str):
    import numpy as np

    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
    vector = rng.standard_normal(768).astype(np.float32)
    return (vector / np.linalg.norm(vector)).astype(np.float32)


def seed_committed_generation(
    root: Path,
    spec,
    *,
    rows: int = 3,
    seed_prefix: str = "unit",
) -> dict:
    """Create a generation then write real committed rows + vectors + thumbs.

    Returns before/after identity evidence for the caller's assertions.  Uses
    only public storage/indexer APIs; no test seams.
    """
    import numpy as np

    from persistent_local_index import storage

    root = Path(root)
    paths = storage.open_or_create_generation(root, spec)
    conn = storage.connect_db(paths)
    try:
        vector_bytes = b""
        thumbs = paths.thumbs
        thumbs.mkdir(parents=True, exist_ok=True)
        for row_id in range(rows):
            vec = deterministic_vector(f"{seed_prefix}:{spec.generation_id}:{row_id}")
            thumb = thumbs / f"{row_id:06d}.jpg"
            thumb.write_bytes(b"\xff\xd8\xff" + bytes([row_id]) * 8)
            conn.execute(
                "INSERT INTO source_objects (source_sha256, source_revision, size_bytes,"
                " stream_index, codec, width, height, timebase_num, timebase_den,"
                " duration_seconds, state, row_start, row_end, indexed_at, active)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)",
                (
                    f"{seed_prefix}-sha-{row_id}",
                    "r1",
                    1000 + row_id,
                    0,
                    "h264",
                    64,
                    48,
                    1,
                    10,
                    4.0,
                    "COMPLETE",
                    row_id,
                    row_id + 1,
                    "2026-01-01T00:00:00Z",
                ),
            )
            conn.execute(
                "INSERT INTO samples (row_id, source_sha256, source_location_path,"
                " stream_index, pts, timebase_num, timebase_den, pts_time,"
                " timestamp_human, thumbnail_relpath, active)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,1)",
                (
                    row_id,
                    f"{seed_prefix}-sha-{row_id}",
                    f"/synthetic/{seed_prefix}-{row_id}.mp4",
                    0,
                    row_id * 10,
                    1,
                    10,
                    float(row_id),
                    f"00:00:0{row_id}",
                    f"thumbs/{row_id:06d}.jpg",
                ),
            )
            vector_bytes += vec.tobytes()
        with paths.vectors.open("r+b") as handle:
            handle.seek(0)
            handle.write(vector_bytes)
            handle.flush()
            os.fsync(handle.fileno())
        conn.execute(
            "UPDATE generation_state SET committed_row_count=?, committed_vector_bytes=?"
            " WHERE singleton=1",
            (rows, len(vector_bytes)),
        )
        conn.commit()
    finally:
        conn.close()
    storage.reconcile_vector_tail(paths, storage.connect_db(paths), ROW_WIDTH)
    # mirror the committed rows into the manifest exactly as the indexer does
    from persistent_local_index.model_space import write_manifest

    write_manifest(paths.manifest, spec, committed_rows=rows)
    return identity_report(root)


# --------------------------------------------------------------------------
# fresh-process race runner
# --------------------------------------------------------------------------


WORKER = LANE / "_worker.py"


def _env() -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{REPO / 'src'}:{REPO / 'experiments'}:{LANE}"
    env["PYTHONUNBUFFERED"] = "1"
    return env


def run_race(
    root: Path,
    specs: list,
    *,
    mode: str = "open",
    pause_seconds: float = 0.0,
    timeout: float = 60.0,
    tag: str = "race",
    extra_env: dict | None = None,
    pause_at: str = "sibling",
    prelock: bool = False,
    cwd: str | None = None,
) -> dict:
    """Spawn one fresh real OS process per spec and release them together.

    ``mode``: 'open'   -> storage.open_or_create_generation (no WriterLock)
              'inputs' -> indexer.index_inputs equivalent lock discipline
                          (WriterLock first, then open_or_create_generation)
    """
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    workdir = Path("/tmp/falsify-l2-concurrency") / f"{tag}-{os.getpid()}-{time.time_ns()}"
    workdir.mkdir(parents=True, exist_ok=True)
    barrier = workdir / "GO"
    procs = []
    for index, spec in enumerate(specs):
        spec_file = workdir / f"spec-{index}.json"
        spec_file.write_text(json.dumps(spec_payload(spec)))
        ready = workdir / f"ready-{index}"
        out = workdir / f"out-{index}.json"
        env = _env()
        if extra_env:
            env.update(extra_env)
        cmd = [
            sys.executable,
            str(WORKER),
            "--root",
            str(root),
            "--spec",
            str(spec_file),
            "--barrier",
            str(barrier),
            "--ready",
            str(ready),
            "--out",
            str(out),
            "--mode",
            mode,
            "--pause",
            str(pause_seconds),
            "--pause-at",
            pause_at,
        ]
        procs.append(
            {
                "index": index,
                "spec": spec,
                "ready": ready,
                "out": out,
                "proc": subprocess.Popen(
                    cmd,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    cwd=cwd,
                ),
            }
        )
    # wait for every child to be parked just before the guarded call
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if all(p["ready"].exists() for p in procs):
            break
        if all(p["proc"].poll() is not None for p in procs):
            break
        time.sleep(0.005)
    else:
        pass
    barrier.write_text("GO")
    prelock_engaged = False
    if prelock:
        # The rendezvous forces every writer that reaches the root-lock path to
        # park before its flock attempt.  Wait for the first arrival (the
        # winner), which by construction already means the window is forced,
        # then hold the release back long enough that a peer genuinely contends.
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if list(workdir.glob("prelock-arrived-*")):
                prelock_engaged = True
                break
            time.sleep(0.002)
        # keep the winner parked briefly so a peer reaches the flock attempt
        time.sleep(0.25)
        (workdir / "prelock-release").write_text("GO")
    results = []
    for p in procs:
        try:
            stdout, stderr = p["proc"].communicate(timeout=timeout)
            rc = p["proc"].returncode
            timed_out = False
        except subprocess.TimeoutExpired:
            p["proc"].kill()
            stdout, stderr = p["proc"].communicate()
            rc = None
            timed_out = True
        payload = None
        if p["out"].exists():
            try:
                payload = json.loads(p["out"].read_text())
            except Exception as exc:  # noqa: BLE001
                payload = {"parse_error": repr(exc)}
        results.append(
            {
                "index": p["index"],
                "generation_id": p["spec"].generation_id,
                "returncode": rc,
                "timed_out": timed_out,
                "result": payload,
                "stdout": stdout[-2000:],
                "stderr": stderr[-2000:],
            }
        )
    succeeded = [
        r for r in results
        if r["result"] and r["result"].get("ok") and not r["timed_out"]
    ]
    refused = [
        r for r in results
        if r["result"] and (not r["result"].get("ok")) and not r["timed_out"]
    ]
    return {
        "workdir": str(workdir),
        "prelock_engaged": prelock_engaged,
        "succeeded": [r["generation_id"] for r in succeeded],
        "refused": [
            {
                "generation_id": r["generation_id"],
                "type": r["result"].get("error_type"),
                "message": r["result"].get("error_message"),
                "during": r["result"].get("during"),
            }
            for r in refused
        ],
        "timeouts": [r["generation_id"] for r in results if r["timed_out"]],
        "results": results,
    }


def run_one(
    root: Path,
    spec,
    *,
    mode: str = "open",
    pause_seconds: float = 0.0,
    timeout: float = 60.0,
    extra_env: dict | None = None,
    tag: str = "one",
    cwd: str | None = None,
) -> dict:
    """Single fresh process; used for sequential comparisons."""
    out = run_race(
        root,
        [spec],
        mode=mode,
        pause_seconds=pause_seconds,
        timeout=timeout,
        tag=tag,
        extra_env=extra_env,
        cwd=cwd,
    )
    return out["results"][0]


def summary_line(name: str, runs: list[dict]) -> str:
    ok = sum(1 for r in runs if r.get("ok"))
    return f"{name}: {ok}/{len(runs)} ok; refused={[r.get('error_type') for r in runs if not r.get('ok')]}"


def result(ok: bool, error_type: str | None = None, error_message: str | None = None,
           during: str | None = None, extra: dict | None = None) -> dict:
    payload = {"ok": ok, "error_type": error_type, "error_message": error_message,
               "during": during}
    if extra:
        payload.update(extra)
    return payload
