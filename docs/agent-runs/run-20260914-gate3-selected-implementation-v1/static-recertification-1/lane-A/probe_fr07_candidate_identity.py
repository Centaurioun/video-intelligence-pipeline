"""RC1-A probe: FR-07 candidate identity -- receipt accepts a non-candidate SHA as the candidate.

Read-only. Constructs objects from the frozen src/gate3/** only. Builds a fully honest
synthetic evidence chain, then varies only the CLAIMED candidate_sha.

  A honest selected SHA                          -> claimable
  B attacker-invented SHA (not in the manifest)  -> blocked (correct)
  C attacker SHA == manifest `idempotency_key`   -> claimable  <-- the weakening
"""
import pathlib, sys, json, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "src"))
from gate3.fixturegen import generate_fixture
from gate3.container import parse_iso_bmff_timing
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.verify import run_verification
from gate3.receipt import build_receipt, measurement_record
from gate3.discriminating import build_discriminating_report, REPORT_NAME

SELECTED = "1ef3d1c81d42cb9a1600b5b77bac6c758be12331"
ATTACKER = "1" * 40
ATTEMPT = "rc1a-attempt"
RESOURCE = {"resource_failure": None, "observed_max_heavy_children": 1,
            "observed_wall_clock_seconds": 1.0, "observed_transient_disk_bytes": 1,
            "ceilings": {"wall_clock_seconds": 300, "transient_disk_bytes": 256 * 1024 * 1024,
                         "heavy_concurrency": 1}}

with tempfile.TemporaryDirectory() as d:
    work = pathlib.Path(d) / "evidence"; work.mkdir(parents=True)
    sel = generate_fixture("cfr_4s_shape", str(work), out_name="sel.mp4")
    meas = parse_iso_bmff_timing(sel["path"])
    t = PtsTable(TimeBase(1, meas["media_timescale"]), meas["pts_ticks"])
    r = refine(t, (0, 50), attempt_id=ATTEMPT,
               tool_identity={"name": "gate3-deterministic", "version": "0.1.0"},
               time_domain="source_pts", precision="source-pts", source_revision_id="rev",
               source_content_digest=sel["sha256"], stream_index=0, container_path=sel["path"])
    run_verification(evidence_dir=str(work), subjects=[r], container_path=sel["path"], attempt_id=ATTEMPT)
    (work / "container-measurement.json").write_text(json.dumps(measurement_record(meas)))
    (work / "resource-evidence.json").write_text(json.dumps(RESOURCE))
    fx = generate_fixture("vfr_nonuniform", str(work), out_name="fx.mp4")
    build_discriminating_report(control_path=sel["path"], fixture_path=fx["path"],
                                verifier_attempt_id=ATTEMPT, out_dir=str(work))

    # Honest manifest in the shape the authoritative runner writes: the candidate revision lives in
    # `input_revision_refs`; `idempotency_key` is a logical run name.
    manifest = {"run_id": "gate3-synthetic-implementation", "attempt_id": ATTEMPT,
                "idempotency_key": "gate3-synthetic-implementation-suite",
                "input_revision_refs": [SELECTED], "failures": [],
                "tool_runtime_observations": {"modules_executed": 7, "tests_passed": 1}}
    (work / "run-manifest.json").write_text(json.dumps(manifest))

    base = dict(suite_command="bash scripts/run-gate3-suite.sh", passed=1,
                verifier_report_path=str(work / "verification-report.json"),
                container_measurement_path=str(work / "container-measurement.json"),
                resource_evidence_path=str(work / "resource-evidence.json"),
                subject_ref=r["refinement_id"], discriminating_report_path=str(work / REPORT_NAME),
                expected_verifier_attempt_id=ATTEMPT, control_container_path=sel["path"],
                fixture_container_path=fx["path"], run_manifest_path=str(work / "run-manifest.json"))

    def run(sha, label):
        rc = build_receipt(candidate_sha=sha, **base)
        print(f"{label}\n   candidate_sha={sha!r}")
        print(f"   m3_would_be_claimable={rc['m3_would_be_claimable']}  m3_blocked_by={rc['m3_blocked_by']}")
        print(f"   identity errors={[e for e in rc['evidence_errors'] if 'SHA' in e or 'MANIFEST' in e]}")
        return rc

    run(SELECTED, "A honest selected SHA")
    run(ATTACKER, "B attacker SHA not named anywhere in the manifest")
    manifest["idempotency_key"] = ATTACKER
    (work / "run-manifest.json").write_text(json.dumps(manifest))
    run(ATTACKER, "C attacker SHA recorded as the manifest idempotency_key (input_revision_refs still honest)")
