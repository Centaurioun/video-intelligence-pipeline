"""Lane B probe: (a) full receipt claimable while the mandatory ownership self-check is defeated
by a Gate-3 SUBPACKAGE import of another gate; (b) receipt claimable from a persisted measurement
that itself carries the fabricated tail."""
from __future__ import annotations

import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path("/tmp/certB/tree")
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record
from gate3.refinement import refine
from gate3.verify import run_verification

OUT: dict = {}
TOOL = {"name": "laneB"}

sub = ROOT / "src" / "gate3" / "sub"
sub.mkdir(exist_ok=True)
(sub / "__init__.py").write_text("")
(sub / "evil.py").write_text("import gate1\n")
(ROOT / "src" / "gate3" / "leaky.py").write_text("from gate3.sub import evil\n")
try:
    with scratch_dir("byp") as d:
        d = pathlib.Path(d)
        out = generate_fixture("cfr_4s_shape", d, out_name="b.mp4")
        m = parse_iso_bmff_timing(out["path"])
        t = PtsTable(TimeBase(m["media_timescale"], 1), m["pts_ticks"])
        forg_end = m["duration_ts"] + 900
        forged_meas = {"source_bytes_sha256": out["sha256"], "nb_frames": m["nb_frames"],
                       "duration_ts": forg_end, "duration_consistency": "MATCH"}
        ref = refine(t, (0, forg_end), attempt_id="byp", tool_identity=TOOL,
                     time_domain="source_pts", precision="source-pts",
                     source_revision_id="rev", source_content_digest=out["sha256"],
                     stream_index=0, container_measurement=forged_meas)
        rep = run_verification(evidence_dir=str(d), subjects=[ref], container_path=out["path"])
        OUT["checks"] = {c["check"]: c.get("result") for c in rep["checks"]}
        OUT["mandatory_passed"] = rep["mandatory_checks_passed"]

        # (b) persist the FABRICATED measurement itself (duration_ts = forged end)
        cm = d / "cm-forged.json"
        cm.write_text(json.dumps(dict(measurement_record(m), duration_ts=forg_end,
                                      declared_duration_ticks=forg_end), sort_keys=True))
        le = d / "lease.json"
        le.write_text(json.dumps({"resource_failure": None}))
        rc = build_receipt(candidate_sha="LaneB", suite_command="c", passed=1,
                           verifier_report_path=str(d / "verification-report.json"),
                           container_measurement_path=str(cm), resource_evidence_path=str(le),
                           subject_ref=ref["refinement_id"], discriminating_vfr_passed=True)
        OUT["forged_persisted_measurement_claimable"] = rc["m3_would_be_claimable"]
        OUT["forged_persisted_measurement_blocked_by"] = rc["m3_blocked_by"]
        OUT["forged_persisted_measurement_errors"] = rc["evidence_errors"]
        OUT["claimed_end"] = ref["end_ticks"]
        OUT["real_tail"] = m["duration_ts"]
        OUT["gate3_really_imports_gate1"] = (sub / "evil.py").read_text().strip()
finally:
    shutil.rmtree(sub, ignore_errors=True)
    (ROOT / "src" / "gate3" / "leaky.py").unlink(missing_ok=True)

print(json.dumps(OUT, indent=2, sort_keys=True))
pathlib.Path("/tmp/certB/combined-out.json").write_text(json.dumps(OUT, indent=2, sort_keys=True))
