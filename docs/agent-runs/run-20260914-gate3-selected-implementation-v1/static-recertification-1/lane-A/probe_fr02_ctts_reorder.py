"""RC1-A probe: container measurement of the ctts reorder fixture (FR-02 / T2 / T8).

Read-only. Constructs objects from the frozen src/gate3/** only.
Run from the lane worktree root:
    /opt/homebrew/bin/python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/lane-A/probe_fr02_ctts_reorder.py
"""
import pathlib, sys, json, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "src"))
from gate3 import fixturegen, container

with tempfile.TemporaryDirectory() as d:
    info = fixturegen.generate_fixture("ctts_reorder_signed", d, out_name="ctts.mp4")
    print("fixture sha256 :", info["sha256"])
    facts = container.parse_iso_bmff_timing(info["path"])
    for k in ("media_timescale", "nb_frames", "pts_ticks", "presentation_pts_ticks",
              "dts_ticks", "composition_offsets", "has_b_frames", "pts_equals_dts",
              "duration_ts", "duration_consistency", "presentation_origin_ticks", "derivation"):
        print(f"  {k} = {facts.get(k)}")
    monotonic = all(a <= b for a, b in zip(facts["pts_ticks"], facts["pts_ticks"][1:]))
    print("  pts_ticks is monotonic (presentation order)?", monotonic)
    print("  pts_ticks == presentation_pts_ticks?", tuple(facts["pts_ticks"]) == tuple(facts["presentation_pts_ticks"]))
