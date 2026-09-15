"""RC1-A probe: a reordered (ctts) source cannot be refined from its measured enumeration.

Read-only. Constructs objects from the frozen src/gate3/** only.
"""
import pathlib, sys, json, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "src"))
from gate3 import fixturegen
from gate3.container import parse_iso_bmff_timing
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine, is_binding_eligible

TOOL = {"name": "rc1a-probe", "version": "1"}
with tempfile.TemporaryDirectory() as d:
    info = fixturegen.generate_fixture("ctts_reorder_signed", d, out_name="ctts.mp4")
    p, digest = info["path"], info["sha256"]
    m = parse_iso_bmff_timing(p)
    print("container pts_ticks (decode order):", m["pts_ticks"])
    print("container presentation_pts_ticks  :", m["presentation_pts_ticks"])
    for label, ticks in (("decode-order PTS (container pts_ticks)", tuple(m["pts_ticks"])),
                         ("sorted presentation PTS", tuple(sorted(m["pts_ticks"])))):
        print(f"\n--- PtsTable built from {label}: {ticks}")
        try:
            t = PtsTable(TimeBase(1, m["media_timescale"]), ticks)
        except Exception as e:
            print("    PtsTable REFUSED:", type(e).__name__, e)
            continue
        r = refine(t, (0, 4), attempt_id="rc1a", tool_identity=TOOL, time_domain="source_frame",
                   precision="source-frame", source_revision_id="rev",
                   source_content_digest=digest, stream_index=0, container_path=p)
        print("    blocked            :", r.get("blocked"))
        print("    is_binding_eligible:", is_binding_eligible(r))
