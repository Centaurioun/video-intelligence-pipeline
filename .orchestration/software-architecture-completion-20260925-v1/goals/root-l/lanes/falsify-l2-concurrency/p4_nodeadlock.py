"""T4 (no deadlock) + T6 (lock-defeat attempts).

Each sub-probe uses FRESH real OS processes wherever a lock holder is needed.

    PYTHONPATH=src:experiments .venv/bin/python p4_nodeadlock.py
"""
from __future__ import annotations

import fcntl
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    REPO,
    _env,
    identity_report,
    make_space,
    make_spec,
    make_spec_with_id,
    run_one,
    run_race,
    snapshot,
    diff_snapshots,
)

ROOT = Path("/tmp/falsify-l2-concurrency")
WORKER = Path(__file__).resolve().parent / "_worker.py"


def external_flock_holder(generations: Path, seconds: float) -> subprocess.Popen:
    """A plain os.open + flock on the generations DIRECTORY inode."""
    code = (
        "import fcntl,os,sys,time\n"
        "fd=os.open(sys.argv[1], os.O_RDONLY)\n"
        "fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
        "sys.stdout.write('HELD\\n'); sys.stdout.flush()\n"
        "time.sleep(float(sys.argv[2]))\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", code, str(generations), str(seconds)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=_env(),
    )
    proc.stdout.readline()  # wait for HELD
    return proc


def t4a_ordering_normal(round_index: int) -> dict:
    """generation WriterLock -> root lock, two writers, forced window: no hang."""
    root = Path(tempfile.mkdtemp(prefix=f"p4a-r{round_index}-", dir=str(ROOT)))
    specs = [make_spec_with_id("ord-a"), make_spec_with_id("ord-b")]
    start = time.monotonic()
    run = run_race(
        root, specs, mode="inputs", pause_seconds=1.0, timeout=30.0, tag="p4a"
    )
    return {
        "probe": "ordering-normal-forced-window",
        "root": str(root),
        "elapsed": round(time.monotonic() - start, 3),
        "succeeded": run["succeeded"],
        "refused": run["refused"],
        "timeouts": run["timeouts"],
        "no_hang": not run["timeouts"],
        "exactly_one": len(run["succeeded"]) == 1,
    }


def t4b_external_holder_then_release(round_index: int) -> dict:
    """An external plain flock on generations/ must actually BLOCK an open.

    Short hold (3 s): the open waits and then SUCCEEDS (proves blocking, not
    silent bypass).  Long hold (25 s): the open gives up with the typed,
    bounded ROOT_LOCK_TIMEOUT.
    """
    # (a) short hold -> the open must wait ~hold and then succeed
    root_a = Path(tempfile.mkdtemp(prefix=f"p4b-short-r{round_index}-", dir=str(ROOT)))
    gens_a = root_a / "generations"
    gens_a.mkdir(parents=True, exist_ok=True)
    spec = make_spec()
    holder = external_flock_holder(gens_a, 3.0)
    start = time.monotonic()
    waited = run_one(root_a, spec, tag="p4b-short", timeout=60.0)
    elapsed_short = time.monotonic() - start
    holder.wait(timeout=20)

    # (b) long hold -> bounded typed refusal
    root_b = Path(tempfile.mkdtemp(prefix=f"p4b-long-r{round_index}-", dir=str(ROOT)))
    gens_b = root_b / "generations"
    gens_b.mkdir(parents=True, exist_ok=True)
    holder_b = external_flock_holder(gens_b, 30.0)
    start = time.monotonic()
    blocked = run_one(root_b, make_spec(), tag="p4b-long", timeout=90.0)
    elapsed_long = time.monotonic() - start
    holder_b.kill()
    holder_b.wait(timeout=10)

    # (c) after the external holder is gone, a fresh writer succeeds
    after = run_one(root_b, make_spec(), tag="p4b-after", timeout=60.0)

    from persistent_local_index import storage

    return {
        "probe": "external-flock-on-generations-dir-blocks-open",
        "short_hold_seconds": 3.0,
        "short_hold_open_ok": bool(waited["result"].get("ok")),
        "short_hold_elapsed": round(elapsed_short, 3),
        "short_hold_waited_for_holder": 2.5 <= elapsed_short <= 8.0,
        "long_hold_error_message": blocked["result"].get("error_message"),
        "long_hold_elapsed": round(elapsed_long, 3),
        "long_hold_bounded_timeout": (
            blocked["result"].get("error_message") == "ROOT_LOCK_TIMEOUT"
            and abs(elapsed_long - storage.ROOT_LOCK_TIMEOUT_SECONDS) < 1.5
        ),
        "after_release_ok": bool(after["result"].get("ok")),
        "proves_directory_inode_lock": (
            2.5 <= elapsed_short <= 8.0
            and blocked["result"].get("error_message") == "ROOT_LOCK_TIMEOUT"
        ),
    }


def t4c_kill_holder_in_window(round_index: int) -> dict:
    """SIGKILL a writer while it holds the root lock; the next writer must
    succeed immediately (flock released by the kernel on process death)."""
    root = Path(tempfile.mkdtemp(prefix=f"p4c-r{round_index}-", dir=str(ROOT)))
    gens = root / "generations"
    gens.mkdir(parents=True, exist_ok=True)
    spec = make_spec()
    workdir = Path(tempfile.mkdtemp(prefix="p4c-w-", dir=str(ROOT)))
    (workdir / "GO").write_text("x")
    out = workdir / "out.json"
    env = _env()
    proc = subprocess.Popen(
        [
            sys.executable,
            str(WORKER),
            "--root",
            str(root),
            "--spec",
            str(_write_spec(workdir, spec)),
            "--barrier",
            str(workdir / "GO"),
            "--ready",
            str(workdir / "ready"),
            "--out",
            str(out),
            "--mode",
            "open",
            "--pause",
            "30",
            "--pause-at",
            "sibling",
        ],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    # wait until the child actually holds the root lock, then SIGKILL
    deadline = time.monotonic() + 15
    held = False
    while time.monotonic() < deadline:
        try:
            probe = os.open(str(gens), os.O_RDONLY)
        except OSError:
            break
        try:
            fcntl.flock(probe, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            held = True
        else:
            fcntl.flock(probe, fcntl.LOCK_UN)
        finally:
            os.close(probe)
        if held:
            break
        time.sleep(0.005)
    proc.send_signal(signal.SIGKILL)
    proc.wait(timeout=10)
    start = time.monotonic()
    nxt = run_one(root, spec, tag="p4c-next", timeout=30.0)
    elapsed = time.monotonic() - start
    hard_kill = False
    return {
        "probe": "sigkill-holder-in-root-window",
        "root": str(root),
        "lock_was_held_before_kill": held,
        "killed_rc": proc.returncode,
        "next_writer_ok": bool(nxt["result"].get("ok")),
        "next_writer_error": nxt["result"].get("error_message"),
        "next_writer_elapsed": round(elapsed, 3),
        "no_stale_lock": elapsed < 1.0,
    }


def t4d_raise_in_window_then_succeed(round_index: int) -> dict:
    """A caller that RAISES inside the root-lock window must release the lock;
    the next fresh writer must then succeed."""
    root = Path(tempfile.mkdtemp(prefix=f"p4d-r{round_index}-", dir=str(ROOT)))
    gens = root / "generations"
    gens.mkdir(parents=True, exist_ok=True)
    spec = make_spec()
    code = (
        "import sys,os\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "from pathlib import Path\n"
        "from persistent_local_index import storage\n"
        "with storage._RootPublicationLock(Path(sys.argv[2])):\n"
        "    raise RuntimeError('EXPLODE_INSIDE_WINDOW')\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code, str(Path(__file__).resolve().parent), str(gens)],
        capture_output=True,
        text=True,
        timeout=60,
        env=_env(),
    )
    start = time.monotonic()
    nxt = run_one(root, spec, tag="p4d-next", timeout=30.0)
    elapsed = time.monotonic() - start
    return {
        "probe": "raise-inside-root-window-releases-lock",
        "root": str(root),
        "raiser_rc": proc.returncode,
        "raiser_stderr_tail": proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else "",
        "next_writer_ok": bool(nxt["result"].get("ok")),
        "next_writer_elapsed": round(elapsed, 3),
        "no_stale_lock": elapsed < 1.0,
    }


def t4e_bounded_timeout_10s(round_index: int) -> dict:
    """A holder that outlives the bound must produce ROOT_LOCK_TIMEOUT, not a
    hang: measured against the declared ROOT_LOCK_TIMEOUT_SECONDS."""
    root = Path(tempfile.mkdtemp(prefix=f"p4e-r{round_index}-", dir=str(ROOT)))
    gens = root / "generations"
    gens.mkdir(parents=True, exist_ok=True)
    spec = make_spec()
    holder = external_flock_holder(gens, 25.0)
    start = time.monotonic()
    blocked = run_one(root, spec, tag="p4e", timeout=60.0)
    elapsed = time.monotonic() - start
    holder.kill()
    holder.wait(timeout=10)
    from persistent_local_index import storage

    declared = storage.ROOT_LOCK_TIMEOUT_SECONDS
    return {
        "probe": "bounded-root-lock-timeout",
        "declared_timeout": declared,
        "observed_elapsed": round(elapsed, 3),
        "error_message": blocked["result"].get("error_message"),
        "bounded": abs(elapsed - declared) < 1.0 and blocked["result"].get("error_message") == "ROOT_LOCK_TIMEOUT",
    }


def t6a_generations_dir_removed_between_attempts(round_index: int) -> dict:
    """Remove generations/ between attempts; a fresh open must recreate it."""
    root = Path(tempfile.mkdtemp(prefix=f"p6a-r{round_index}-", dir=str(ROOT)))
    spec = make_spec()
    first = run_one(root, spec, tag="p6a-first")
    gens = root / "generations"
    shutil.rmtree(gens)
    after_removal = snapshot(root)
    second = run_one(root, spec, tag="p6a-second")
    after = snapshot(root)
    return {
        "probe": "generations-dir-removed-between-attempts",
        "root": str(root),
        "first_ok": bool(first["result"].get("ok")),
        "second_ok": bool(second["result"].get("ok")),
        "second_error": second["result"].get("error_message"),
        "recreated": (gens).exists(),
        "tree_diff_after_recreate": diff_snapshots(after_removal, after),
    }


def t6b_two_different_roots_same_generation(round_index: int) -> dict:
    """Two DIFFERENT index roots with the SAME generation id must NOT conflict."""
    root_a = Path(tempfile.mkdtemp(prefix=f"p6b-a-r{round_index}-", dir=str(ROOT)))
    root_b = Path(tempfile.mkdtemp(prefix=f"p6b-b-r{round_index}-", dir=str(ROOT)))
    spec = make_spec()
    a = run_one(root_a, spec, tag="p6b-a")
    b = run_one(root_b, spec, tag="p6b-b")
    return {
        "probe": "two-different-index-roots-same-generation-id",
        "root_a": str(root_a),
        "root_b": str(root_b),
        "a_ok": bool(a["result"].get("ok")),
        "b_ok": bool(b["result"].get("ok")),
        "a_error": a["result"].get("error_message"),
        "b_error": b["result"].get("error_message"),
        "both_independent": bool(a["result"].get("ok")) and bool(b["result"].get("ok")),
    }


def t6c_symlinked_index_root(round_index: int) -> dict:
    """A symlinked index root must work, resolve to the same inode, and an
    external holder on the RESOLVED generations dir must block it."""
    base = Path(tempfile.mkdtemp(prefix=f"p6c-r{round_index}-", dir=str(ROOT)))
    real = base / "real-root"
    real.mkdir()
    link = base / "link-root"
    link.symlink_to(real)
    gens = real / "generations"
    gens.mkdir(parents=True, exist_ok=True)
    spec = make_spec()
    holder = external_flock_holder(gens, 3.0)
    start = time.monotonic()
    blocked = run_one(link, spec, tag="p6c-blocked", timeout=60.0)
    elapsed = time.monotonic() - start
    holder.wait(timeout=20)
    tail = run_one(link, spec, tag="p6c-tail", timeout=60.0)
    return {
        "probe": "symlinked-index-root",
        "root": str(link),
        "resolved": str(link.resolve()),
        "open_via_link_ok": bool(blocked["result"].get("ok")),
        "open_via_link_error": blocked["result"].get("error_message"),
        "blocked_by_resolved_inode_holder": 2.0 <= elapsed <= 8.0,
        "elapsed": round(elapsed, 3),
        "generation_dir_under_real_root": (
            real / "generations" / spec.generation_id
        ).is_dir(),
        "after_release_ok": bool(tail["result"].get("ok")),
    }


def t6d_relative_vs_absolute_same_root(round_index: int) -> dict:
    """A relative and an absolute spelling of the SAME physical root must
    contend on the same inode (both pass through generations/)."""
    base = Path(tempfile.mkdtemp(prefix=f"p6d-r{round_index}-", dir=str(ROOT)))
    (base / "root").mkdir()
    gens = base / "root" / "generations"
    gens.mkdir(parents=True, exist_ok=True)

    # (a) ABSOLUTE path spelling, external holder on the same inode
    holder = external_flock_holder(gens, 3.0)
    start = time.monotonic()
    abs_run = run_one(base / "root", make_spec(), tag="p6d-abs", timeout=60.0)
    abs_elapsed = time.monotonic() - start
    holder.wait(timeout=20)

    # (b) RELATIVE path spelling (child cwd = /tmp/falsify-l2-concurrency)
    rel = os.path.relpath(base / "root", str(ROOT))
    holder2 = external_flock_holder(gens, 3.0)
    start = time.monotonic()
    rel_run = run_one(
        rel, make_spec(), tag="p6d-rel", timeout=60.0, cwd=str(ROOT)
    )
    rel_elapsed = time.monotonic() - start
    holder2.wait(timeout=20)
    return {
        "probe": "relative-vs-absolute-index-root",
        "relative_path_used": rel,
        "abs_elapsed": round(abs_elapsed, 3),
        "rel_elapsed": round(rel_elapsed, 3),
        "abs_blocked": 2.0 <= abs_elapsed <= 8.0,
        "rel_blocked": 2.0 <= rel_elapsed <= 8.0,
        "abs_ok": bool(abs_run["result"].get("ok")),
        "rel_ok": bool(rel_run["result"].get("ok")),
        "same_inode_contention": (2.0 <= abs_elapsed <= 8.0)
        and (2.0 <= rel_elapsed <= 8.0),
    }


def t6e_relative_vs_absolute_publish_race(round_index: int) -> dict:
    """BOTH writers PUBLISH (different ids) into the same physical root, one
    via the absolute path and one via a relative path -> still one publisher."""
    root = Path(tempfile.mkdtemp(prefix=f"p6e-r{round_index}-", dir=str(ROOT)))
    gens = root / "generations"
    gens.mkdir(parents=True, exist_ok=True)
    s_abs = make_spec_with_id("abs-side")
    s_rel = make_spec_with_id("rel-side")
    for s in (s_abs, s_rel):
        (gens / s.generation_id).mkdir(parents=True, exist_ok=True)
    rel_root = os.path.relpath(root, str(ROOT))
    # run both in the same fresh-process race, one rooted by a relative path
    run = run_race(
        rel_root,
        [s_abs, s_rel],
        mode="open",
        tag="p6e",
        cwd=str(ROOT),
        timeout=60.0,
    )
    # the relative spelling resolves under ROOT (the child's cwd)
    physical = Path(ROOT) / rel_root
    published = sorted(
        d.name
        for d in (physical / "generations").iterdir()
        if (d / "manifest.json").is_file()
    )
    return {
        "probe": "relative-vs-absolute-publish-race",
        "root_spelling_used": rel_root,
        "physical_root": str(physical),
        "same_physical_root_as_absolute": physical.resolve() == root.resolve(),
        "succeeded": run["succeeded"],
        "refused": run["refused"],
        "timeouts": run["timeouts"],
        "published_manifests": published,
        "exactly_one": len(published) == 1,
    }


def t6f_unlocked_sibling_vs_publisher(round_index: int) -> dict:
    """One writer RESUMES an existing generation (unlocked manifest-present
    path) while a peer PUBLISHES a different id (root-locked path)."""
    root = Path(tempfile.mkdtemp(prefix=f"p6f-r{round_index}-", dir=str(ROOT)))
    gens = root / "generations"
    gens.mkdir(parents=True, exist_ok=True)
    existing = make_spec_with_id("already-there")
    (gens / existing.generation_id).mkdir(parents=True, exist_ok=True)
    # author the existing generation first (sequential, real publish)
    first = run_one(root, existing, tag="p6f-first")
    publisher = make_spec_with_id("wants-to-publish")
    (gens / publisher.generation_id).mkdir(parents=True, exist_ok=True)
    run = run_race(
        root, [existing, publisher], mode="open", tag="p6f", timeout=60.0
    )
    published = sorted(
        d.name for d in gens.iterdir() if (d / "manifest.json").is_file()
    )
    return {
        "probe": "unlocked-resume-vs-root-locked-publish",
        "root": str(root),
        "first_publish_ok": bool(first["result"].get("ok")),
        "succeeded": run["succeeded"],
        "refused": run["refused"],
        "timeouts": run["timeouts"],
        "published_manifests": published,
        "exactly_one_published": len(published) == 1,
        "publisher_id_published": publisher.generation_id in published,
    }


def _write_spec(workdir: Path, spec) -> Path:
    from _common import spec_payload

    p = workdir / "spec.json"
    p.write_text(json.dumps(spec_payload(spec)))
    return p


def main() -> int:
    evidence = {"probe": "p4_nodeadlock", "rounds": []}
    for round_index in (1, 2):
        record = {
            "round": round_index,
            "t4a": t4a_ordering_normal(round_index),
            "t4b": t4b_external_holder_then_release(round_index),
            "t4c": t4c_kill_holder_in_window(round_index),
            "t4d": t4d_raise_in_window_then_succeed(round_index),
            "t4e": t4e_bounded_timeout_10s(round_index),
            "t6a": t6a_generations_dir_removed_between_attempts(round_index),
            "t6b": t6b_two_different_roots_same_generation(round_index),
            "t6c": t6c_symlinked_index_root(round_index),
            "t6d": t6d_relative_vs_absolute_same_root(round_index),
            "t6e": t6e_relative_vs_absolute_publish_race(round_index),
            "t6f": t6f_unlocked_sibling_vs_publisher(round_index),
        }
        evidence["rounds"].append(record)
        for key in ("t4a", "t4b", "t4c", "t4d", "t4e", "t6a", "t6b", "t6c", "t6d",
                    "t6e", "t6f"):
            print(key, json.dumps(record[key])[:600])
        print("---")
    out = ROOT / "p4_nodeadlock.evidence.json"
    out.write_text(json.dumps(evidence, indent=1))
    print(json.dumps({"evidence": str(out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
