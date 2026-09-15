"""Attack 2: manufacture a binding-eligible C2 refinement with no named bytes, or
with a declared digest/stream/enumeration the named bytes contradict.

`is_binding_eligible` / `may_consume_for_binding` never re-measure any bytes:
they only read the record's own self-declared `validation_results` entry.
"""
import hashlib, json, pathlib, tempfile
from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import generate_fixture
from gate3.refinement import is_binding_eligible
from gate3.evidence import may_consume_for_binding
from gate3.editorial import EditorialDecision
from gate3.plan import EditPlanRevision

work = tempfile.mkdtemp(prefix="certb-p2-")
real = generate_fixture("cfr_4s_shape", work, out_name="real.mp4")
m = parse_iso_bmff_timing(real["path"])
real_pts = tuple(m["pts_ticks"])
real_sha = real["sha256"]

def forged(refid, digest, pts_ticks, stream=0, start=0, end=20, nb=None):
    return {
        "refinement_id": refid, "attempt_id": "forged-attempt",
        "source_revision_id": "rev-forged", "source_content_digest": digest,
        "stream_index": stream, "evidence_class": "MEASURED",
        "time_domain": "source_pts", "precision": "source-pts",
        "start_ticks": start, "end_ticks": end, "endpoint_semantics": "half_open",
        "end_is_stream_tail": False,
        "method": {"tool": {"name": "attacker"}, "derivation": "pts_start_tick->pts_end_tick",
                   "retained_enumeration": True},
        "method_kind": "deterministic", "replay_availability": "replayable",
        "validation_results": [{
            "check": "C2_named_byte_binding", "derivation": "named_bytes_remeasured",
            "source_bytes_sha256": digest, "measured_stream_index": stream,
            "media_timescale": 25, "nb_frames": nb if nb is not None else len(pts_ticks),
            "pts_ticks": list(pts_ticks),
        }],
        "uncertainty": [], "produced_by_gate3_refinement_attempt": True,
    }

results = {}

# (1) No such bytes exist at all: digest is fabricated.
r_nobytes = forged("ref_nobytes", "a" * 64, [0, 10, 20])
results["no_named_bytes_exist"] = {
    "declared_digest": "a" * 64,
    "is_binding_eligible": is_binding_eligible(r_nobytes),
    "may_consume_for_binding": may_consume_for_binding(r_nobytes),
}

# (2) Digest names REAL bytes (real fixture), but the declared enumeration/stream/nb_frames
#     contradict what those bytes actually enumerate.
r_contra = forged("ref_contra", real_sha, [0, 10, 20], nb=3)
results["named_bytes_contradicted"] = {
    "named_bytes": real["path"],
    "declared_pts_ticks": [0, 10, 20],
    "actually_measured_pts_ticks": list(real_pts),
    "declared_stream_index": 0,
    "actual_stream_index": m["stream_index"],
    "is_binding_eligible": is_binding_eligible(r_contra),
    "may_consume_for_binding": may_consume_for_binding(r_contra),
}

# (3) Bind the fabricated record into a plan object.
decision = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor", "ref_nobytes", 1,
                             "ACCEPT", "forged", ["keep"], fixture_scope="SYNTHETIC_FIXTURE")
plan = EditPlanRevision(
    "PLAN_ATTACK", 1, placements=["p1"],
    pinned_refinements={"ref_nobytes": r_nobytes},
    pinned_decisions={"ref_nobytes": decision},
    source_revision_ids=["rev-forged"], plan_scope="SYNTHETIC_FIXTURE")
results["plan_pins_fabricated_refinement"] = {
    "plan_constructed": True,
    "pinned_refinement_digest": r_nobytes["source_content_digest"],
    "digest_file_exists": pathlib.Path("/nonexistent").exists(),
    "plan_export_eligible": plan.export_eligible,
}
print(json.dumps(results, indent=2))
