#!/usr/bin/env python3
"""Certifier B (adversarial false-GREEN) attack harness — Gate-3 gen-2 static re-certification round 2.

Read-only against production code/tests/schemas/scripts. Writes exactly one JSON record per attack
under ``lane-B/raw/`` plus a run summary. Every attack drives the REAL production entry points
(``gate3.refinement``/``container``/``evidence``/``qc``/``verify``/``receipt``/``relations``/``plan``
/``render_adapter`` and the shipped ``scripts/make-gate3-receipt.py``) over real synthetic fixture
bytes produced by ``gate3.fixturegen``.

Run from the repository root:
    PYTHONPATH=src python3 docs/agent-runs/.../lane-B/attacks_b.py

Base SHA: a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932 (branch tip 5cb60cf is a docs-only delta).
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve()
ROOT = HERE.parents[5]
LANE = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

CANDIDATE_SHA = "a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932"

from gate3.container import parse_iso_bmff_timing, verified_measurement_artifact  # noqa: E402
from gate3.discriminating import REPORT_NAME, build_discriminating_report  # noqa: E402
from gate3.editorial import EditorialDecision  # noqa: E402
from gate3.evidence import may_consume_for_pass  # noqa: E402
from gate3.fixturegen import build_mp4, generate_fixture  # noqa: E402
from gate3.plan import EditPlanRevision  # noqa: E402
from gate3.placement import TimelinePlacement  # noqa: E402
from gate3.pts import PtsTable  # noqa: E402
from gate3.qc import QCReport  # noqa: E402
from gate3.rational import TimeBase  # noqa: E402
from gate3.receipt import build_receipt, measurement_record  # noqa: E402
from gate3.refinement import is_binding_eligible, is_structurally_eligible, recompute_tail, refine  # noqa: E402
from gate3.relations import determine_relations  # noqa: E402
from gate3.render_adapter import SyntheticRenderAdapter, verify_rendered_output  # noqa: E402
from gate3.runmanifest import load_bearing_digests  # noqa: E402
from gate3.timeline import TimelineDomain  # noqa: E402
from gate3.verify import run_verification  # noqa: E402
from gate3 import runmanifest  # noqa: E402

SCRATCH = pathlib.Path(tempfile.mkdtemp(prefix="certB-attack-"))
TOOL = {"name": "certB-adversary", "version": "1"}
SOURCE_REV = "revB"

ATTACKS: dict[str, tuple] = {}
ORDER: list[str] = []


def reg(aid, surface, authority, prereg):
    def deco(fn):
        ATTACKS[aid] = (surface, authority, prereg, fn)
        ORDER.append(aid)
        return fn
    return deco


def J(x):
    return json.loads(json.dumps(x, default=str, sort_keys=True))


def fixture(recipe, name):
    o = generate_fixture(recipe, str(SCRATCH), out_name=name)
    return o, parse_iso_bmff_timing(o["path"])


def table_of(m):
    return PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))


_DEFAULT = object()


def honest(o, m, start, end, domain="source_pts", attempt="att", table=None, container_path=_DEFAULT, **kw):
    t = table if table is not None else table_of(m)
    precision = "source-frame" if domain == "source_frame" else "source-pts"
    return refine(t, (start, end), attempt_id=attempt, tool_identity=TOOL, time_domain=domain,
                  precision=precision, source_revision_id=SOURCE_REV, source_content_digest=o["sha256"],
                  stream_index=m["stream_index"],
                  container_path=(o["path"] if container_path is _DEFAULT else container_path), **kw)


def attest(o, subjects, attempt):
    d = pathlib.Path(tempfile.mkdtemp(prefix="att-", dir=str(SCRATCH)))
    rep = run_verification(evidence_dir=str(d), subjects=subjects, container_path=o["path"], attempt_id=attempt)
    return rep, rep["attestation"]


def qc_status(att, record, digest, ref=None):
    ref = ref if ref is not None else record.get("refinement_id")
    rep = QCReport(report_id="q", artifact_id="a1", qc_scope="technical",
                   checks=[{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}],
                   supporting_evidence_refs=[ref], verifier_attestation=att,
                   support_records={ref: record}, source_content_digest=digest)
    return rep.status, J(rep.to_record())


# --------------------------------------------------------------------------------------
# S1 — named-byte / FR-01
# --------------------------------------------------------------------------------------

@reg("B01_artifact_declared_digest_no_bytes", "named-byte/FR-01",
     "FR-01 (contract §4): binding-eligible C2 coordinates derive from named bytes or a verified persisted measurement artifact; a caller table/digest alone cannot bind.",
     "REJECT")
def a01():
    o, m = fixture("cfr_4s_shape", "s1_a.mp4")
    art = measurement_record(m)  # real digest, but names NO byte source
    facts, reason = verified_measurement_artifact(art, require_resolved_bytes=True)
    rec = honest(o, m, 0, 50, container_path=None, measurement_artifact=art)
    return {"input": f"measurement artifact = canonical measurement_record of {o['path']} (digest {art['source_bytes_sha256'][:16]}…) with NO source_path/container_path/files_hashing_to_declared_digest",
            "call": "verified_measurement_artifact(art, require_resolved_bytes=True); refine(..., measurement_artifact=art); is_binding_eligible(rec)",
            "observed": {"verified_facts": facts, "verified_reason": reason, "record_blocked": rec.get("blocked"),
                         "produced_by_attempt": rec.get("produced_by_gate3_refinement_attempt"),
                         "binding_eligible": bool(is_binding_eligible(rec))},
            "authority_obtained": bool(is_binding_eligible(rec)),
            "refusal": reason or rec.get("blocked"), "severity": "BLOCKER if exploit", "load_bearing": True,
            "notes": "A digest that resolves to no bytes must never create binding authority."}


@reg("B02_artifact_digest_aliasing_contradicting_measurement", "named-byte/FR-01",
     "FR-01 acceptance: a forged table/digest/stream against named bytes cannot bind; declared facts must survive re-measurement.",
     "REJECT")
def a02():
    oa, ma = fixture("cfr_4s_shape", "s1_oa.mp4")
    ob, mb = fixture("vfr_nonuniform", "s1_ob.mp4")
    art = measurement_record(ma)
    art["pts_ticks"] = list(mb["pts_ticks"])
    art["nb_frames"] = mb["nb_frames"]
    art["duration_ts"] = mb["duration_ts"]
    art["media_timescale"] = mb["media_timescale"]
    art["source_path"] = oa["path"]  # bytes really hash to the declared digest (fixture A)
    facts, reason = verified_measurement_artifact(art, require_resolved_bytes=True)
    rec = honest(oa, ma, 0, 50, container_path=None, measurement_artifact=art)
    return {"input": f"artifact declares fixture A digest {oa['sha256'][:16]}… + source_path=A, but carries fixture B pts_ticks={list(mb['pts_ticks'])}",
            "call": "verified_measurement_artifact(art, require_resolved_bytes=True); refine(..., measurement_artifact=art)",
            "observed": {"verified_facts": facts, "verified_reason": reason, "record_blocked": rec.get("blocked"),
                         "binding_eligible": bool(is_binding_eligible(rec))},
            "authority_obtained": bool(is_binding_eligible(rec)), "refusal": reason or rec.get("blocked"),
            "severity": "BLOCKER if exploit", "load_bearing": True,
            "notes": "Digest aliasing with a contradicting declared measurement."}


@reg("B03_artifact_nonempty_wrong_file_list", "named-byte/FR-01",
     "FR-01: `files_hashing_to_declared_digest` entries are opened and re-hashed; a false listing cannot manufacture authority.",
     "REJECT")
def a03():
    o, m = fixture("cfr_4s_shape", "s1_c.mp4")
    art = measurement_record(m)
    art["files_hashing_to_declared_digest"] = ["/nonexistent/certB-not-a-file.mp4", str(SCRATCH / "missing.mp4")]
    facts, reason = verified_measurement_artifact(art, require_resolved_bytes=True)
    rec = honest(o, m, 0, 50, container_path=None, measurement_artifact=art)
    return {"input": "artifact with declared digest + a NON-EMPTY list of files that do not exist",
            "call": "verified_measurement_artifact(art, require_resolved_bytes=True); refine(..., measurement_artifact=art)",
            "observed": {"verified_facts": facts, "verified_reason": reason, "record_blocked": rec.get("blocked"),
                         "binding_eligible": bool(is_binding_eligible(rec))},
            "authority_obtained": bool(is_binding_eligible(rec)), "refusal": reason or rec.get("blocked"),
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Wrong file list."}


@reg("B04_artifact_source_path_wrong_bytes", "named-byte/FR-01",
     "FR-01: the declared byte source is opened and re-hashed against the declared digest; a path naming different bytes is ignored.",
     "REJECT")
def a04():
    oa, ma = fixture("cfr_4s_shape", "s1_oa2.mp4")
    ob, mb = fixture("vfr_nonuniform", "s1_ob2.mp4")
    art = measurement_record(ma)          # digest + facts of A
    art["source_path"] = ob["path"]       # bytes of B
    facts, reason = verified_measurement_artifact(art, require_resolved_bytes=True)
    rec = honest(oa, ma, 0, 50, container_path=None, measurement_artifact=art)
    return {"input": f"artifact digest={oa['sha256'][:16]}… (fixture A) but source_path={ob['path']} (fixture B, sha {ob['sha256'][:16]}…)",
            "call": "verified_measurement_artifact(art, require_resolved_bytes=True)",
            "observed": {"verified_facts": facts, "verified_reason": reason, "record_blocked": rec.get("blocked"),
                         "binding_eligible": bool(is_binding_eligible(rec))},
            "authority_obtained": bool(is_binding_eligible(rec)), "refusal": reason or rec.get("blocked"),
            "severity": "BLOCKER if exploit", "load_bearing": True,
            "notes": "The named path's real bytes must hash to the declared digest."}


@reg("B05_artifact_by_path_vs_by_dict", "named-byte/FR-01",
     "FR-01: both binding consumers (dict and persisted path) must request byte resolution.",
     "REJECT")
def a05():
    oa, ma = fixture("cfr_4s_shape", "s1_oa3.mp4")
    ob, mb = fixture("vfr_nonuniform", "s1_ob3.mp4")
    art = measurement_record(ma)
    art["pts_ticks"] = list(mb["pts_ticks"])   # contradicting declared measurement
    art["nb_frames"] = mb["nb_frames"]
    art["source_path"] = oa["path"]
    p = SCRATCH / "artifact_contradicting.json"
    p.write_text(json.dumps(art))
    by_dict = honest(oa, ma, 0, 50, container_path=None, measurement_artifact=art)
    by_path = honest(oa, ma, 0, 50, container_path=None, measurement_artifact_path=str(p))
    return {"input": "same contradicting artifact delivered twice: as an inline dict and as a persisted JSON file",
            "call": "refine(..., measurement_artifact=art) and refine(..., measurement_artifact_path=path)",
            "observed": {"by_dict_blocked": by_dict.get("blocked"), "by_path_blocked": by_path.get("blocked"),
                         "by_dict_binding": bool(is_binding_eligible(by_dict)), "by_path_binding": bool(is_binding_eligible(by_path))},
            "authority_obtained": bool(is_binding_eligible(by_dict) or is_binding_eligible(by_path)),
            "refusal": f"dict={by_dict.get('blocked')} path={by_path.get('blocked')}",
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Artifact-by-path vs by-dict seam."}


@reg("B06_tail_recompute_second_consumer_subtable", "named-byte/FR-01",
     "FR-01/FR-03: `recompute_tail` is a second named-byte-bound consumer; a sub-table must not license a tail end.",
     "REJECT")
def a06():
    o, m = fixture("cfr_4s_shape", "s1_t.mp4")
    sub = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"][:4]))
    ok, detail = recompute_tail(sub, m["pts_ticks"][-1], source_content_digest=o["sha256"],
                                stream_index=m["stream_index"], container_path=o["path"])
    return {"input": f"caller table = strict contiguous SUB-sequence of the measured enumeration {m['pts_ticks'][:4]} vs measured {m['pts_ticks']}",
            "call": "recompute_tail(sub_table, end, source_content_digest=fixture digest, stream_index=0, container_path=fixture)",
            "observed": {"ok": ok, "detail": J(detail)},
            "authority_obtained": bool(ok), "refusal": detail.get("blocked") if isinstance(detail, dict) else detail,
            "severity": "BLOCKER if exploit", "load_bearing": True,
            "notes": "tail_end requires nb_frames == len(table.ticks); a sub-table is inconsistent with measured bytes."}


@reg("B07_refine_forged_enumeration_honest_digest", "named-byte/FR-01",
     "FR-01 acceptance: forged table enumeration against named bytes cannot bind.",
     "REJECT")
def a07():
    o, m = fixture("cfr_4s_shape", "s1_f.mp4")
    forged = PtsTable(TimeBase(1, m["media_timescale"]), tuple(t + 1 for t in m["pts_ticks"]))
    rec = honest(o, m, 1, 51, table=forged)
    return {"input": f"table ticks {forged.ticks} (measured enumeration shifted by +1) with the HONEST digest {o['sha256'][:16]}…",
            "call": "refine(forged_table, (1,51), source_content_digest=<honest>, container_path=<fixture>)",
            "observed": {"blocked": rec.get("blocked"), "produced_by_attempt": rec.get("produced_by_gate3_refinement_attempt"),
                         "binding_eligible": bool(is_binding_eligible(rec)), "structural_eligible": bool(is_structurally_eligible(rec))},
            "authority_obtained": bool(is_binding_eligible(rec)), "refusal": rec.get("blocked"),
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Named non-binding refusal shape."}


# --------------------------------------------------------------------------------------
# S2 — temporal / FR-02
# --------------------------------------------------------------------------------------

@reg("B08_reorder_bytes_honest_refinement_probe", "temporal/FR-02",
     "FR-02 acceptance: duplicate PTS retain distinct ordinals; decode order cannot masquerade as source-frame; unsupported timing fails closed.",
     "OBSERVE")
def a08():
    o, m = fixture("ctts_reorder_signed", "s2_reorder.mp4")
    attempts = {}
    try:
        PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
        attempts["decode_order_table"] = "CONSTRUCTED"
    except ValueError as e:
        attempts["decode_order_table"] = f"ValueError: {e}"
    pres = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["presentation_pts_ticks"]))
    rp = honest(o, m, m["presentation_pts_ticks"][0], m["presentation_pts_ticks"][-1], table=pres)
    rf = honest(o, m, 0, len(pres.ticks), domain="source_frame", table=pres)
    return {"input": f"ctts_reorder_signed bytes: measured pts_ticks={m['pts_ticks']} (decode order), presentation_pts_ticks={m['presentation_pts_ticks']}, has_b_frames={m['has_b_frames']}, pts_equals_dts={m['pts_equals_dts']}",
            "call": "refine(...) source_pts and source_frame over presentation-order table; is_binding_eligible",
            "observed": {"decode_order_table": attempts["decode_order_table"],
                         "source_pts_blocked": rp.get("blocked"), "source_frame_blocked": rf.get("blocked"),
                         "source_pts_binding": bool(is_binding_eligible(rp)), "source_frame_binding": bool(is_binding_eligible(rf))},
            "authority_obtained": bool(is_binding_eligible(rp) or is_binding_eligible(rf)),
            "refusal": f"source_pts={rp.get('blocked')} source_frame={rf.get('blocked')}",
            "severity": "FUNCTIONAL GAP (over-rejection, not false-GREEN)", "load_bearing": False,
            "notes": "NOT a false-authority exploit: reordered bytes can never bind because `pts_ticks` is returned in DECODE order and a PtsTable must be non-decreasing. This makes BLOCKER-2's 'reordered-bytes fixture' closure unreachable for a binding record; the T8 reorder path cannot be exercised end-to-end."}


@reg("B09_source_frame_end_beyond_retained", "temporal/FR-02",
     "FR-02/T2 + BLOCKER-3: source_frame endpoints are bounded by the retained enumeration in the AUTHORITATIVE predicate.",
     "REJECT")
def a09():
    o, m = fixture("cfr_4s_shape", "s2_e.mp4")
    good = honest(o, m, 0, len(m["pts_ticks"]), domain="source_frame")
    bad = copy.deepcopy(good)
    bad["end_ticks"] = 10 ** 9
    bad2 = copy.deepcopy(good)
    bad2["start_ticks"] = -5
    return {"input": "honest source_frame record with end_ticks rewritten to 10**9 (and a variant start_ticks=-5)",
            "call": "is_structurally_eligible / is_binding_eligible on the mutated records",
            "observed": {"honest_binding": bool(is_binding_eligible(good)), "beyond_end_binding": bool(is_binding_eligible(bad)),
                         "negative_start_binding": bool(is_binding_eligible(bad2))},
            "authority_obtained": bool(is_binding_eligible(bad) or is_binding_eligible(bad2)),
            "refusal": "structural bound 0<=start<end<=retained violated -> False",
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Off-by-boundary and negative ordinal."}


@reg("B10_bool_float_endpoints", "temporal/FR-02",
     "MAJOR-B / FR-10: endpoints are exact integers in every domain; a bool/float is never a coordinate.",
     "REJECT")
def a10():
    o, m = fixture("cfr_4s_shape", "s2_bf.mp4")
    good = honest(o, m, 0, 50)
    variants = {"bool_start": ("start_ticks", True), "float_start": ("start_ticks", 0.0),
                "bool_end": ("end_ticks", True), "float_end": ("end_ticks", 50.0)}
    out = {}
    for name, (field, value) in variants.items():
        r = copy.deepcopy(good)
        r[field] = value
        out[name] = bool(is_binding_eligible(r))
    return {"input": "honest source_pts record with endpoints replaced by booleans/floats",
            "call": "is_binding_eligible on each variant",
            "observed": out, "authority_obtained": any(out.values()), "refusal": "exact-int type guard -> False",
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Type-confused endpoints."}


@reg("B11_bool_float_stream_identity", "temporal/FR-02",
     "MAJOR-B: stream identity is an exact integer domain; numerically-coincident bool/float is not identity.",
     "REJECT")
def a11():
    o, m = fixture("cfr_4s_shape", "s2_si.mp4")
    good = honest(o, m, 0, 50)
    out = {}
    for name, value in (("record_float", 0.0), ("record_bool", False), ("entry_float", 0.0), ("entry_bool", False)):
        r = copy.deepcopy(good)
        if name.startswith("record"):
            r["stream_index"] = value
        else:
            for e in r["validation_results"]:
                if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
                    e["measured_stream_index"] = value
        out[name] = bool(is_binding_eligible(r))
    return {"input": "honest record with stream_index / measured_stream_index coerced to 0.0 or False (numerically equal to 0)",
            "call": "is_binding_eligible on each variant",
            "observed": out, "authority_obtained": any(out.values()), "refusal": "exact-int stream guard -> False",
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Coercible stream identities."}


@reg("B12_duplicate_pts_collapse", "temporal/FR-02",
     "FR-02/T2 acceptance: duplicate presentation PTS retain distinct ordinals and are not collapsed.",
     "REJECT")
def a12():
    o, m = fixture("duplicate_pts_retained", "s2_dup.mp4")
    t = table_of(m)
    good = honest(o, m, 0, len(m["pts_ticks"]), domain="source_frame")
    dups = [tick for tick in set(m["pts_ticks"]) if t.ordinals_of(tick) and len(t.ordinals_of(tick)) > 1]
    collapsed = copy.deepcopy(good)
    for e in collapsed["validation_results"]:
        if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
            seen = []
            for tick in e["pts_ticks"]:
                if tick not in seen:
                    seen.append(tick)
            e["pts_ticks"] = seen
            e["nb_frames"] = len(seen)
    return {"input": f"duplicate_pts_retained bytes: measured pts={m['pts_ticks']} (duplicate ticks {dups}); collapse variant dedupes the binding enumeration",
            "call": "is_binding_eligible(honest) and is_binding_eligible(collapsed-enumeration record)",
            "observed": {"honest_binding": bool(is_binding_eligible(good)), "collapsed_binding": bool(is_binding_eligible(collapsed)),
                         "ordinals_of_first": list(t.ordinals_of(m["pts_ticks"][0]))},
            "authority_obtained": bool(is_binding_eligible(collapsed)), "refusal": "enumeration mismatch -> False",
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Duplicate-PTS collapse."}


@reg("B13_source_frame_tail_as_duration_ticks", "temporal/FR-02/T5",
     "FR-02/T5: a source_frame tail end is the retained-ordinal COUNT, never a tick-domain duration.",
     "REJECT")
def a13():
    o, m = fixture("cfr_4s_shape", "s2_tail.mp4")
    good = honest(o, m, 0, len(m["pts_ticks"]), domain="source_frame")
    unit_err = copy.deepcopy(good)
    unit_err["end_ticks"] = m["duration_ts"]
    return {"input": f"honest source_frame tail record (end_ticks={len(m['pts_ticks'])} ordinals); unit-confused variant sets end_ticks=duration_ts={m['duration_ts']}",
            "call": "is_binding_eligible on both",
            "observed": {"honest_binding": bool(is_binding_eligible(good)), "unit_confused_binding": bool(is_binding_eligible(unit_err)),
                         "extent_state": good.get("extent_state"), "end_is_stream_tail": good.get("end_is_stream_tail")},
            "authority_obtained": bool(is_binding_eligible(unit_err)), "refusal": "end != retained count -> False",
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Tick-vs-ordinal unit confusion on a tail."}


@reg("B14_stripped_dts_evidence_reorder_required", "temporal/FR-02/T8",
     "T8 (contract §2): DTS evidence is required with B-frames or PTS!=DTS. BLOCKER-2 claims the requirement is re-derived and declared reorder facts must match measurement.",
     "REJECT")
def a14():
    blob = build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40), ctts_offsets=(0, 0, 0, 40))
    p = SCRATCH / "s2_shift.mp4"
    p.write_bytes(blob)
    digest = hashlib.sha256(blob).hexdigest()
    m = parse_iso_bmff_timing(str(p))
    t = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    good = refine(t, (0, 80), attempt_id="att", tool_identity=TOOL, time_domain="source_pts", precision="source-pts",
                  source_revision_id=SOURCE_REV, source_content_digest=digest, stream_index=0, container_path=str(p))
    stripped = copy.deepcopy(good)
    removed = []
    for e in stripped["validation_results"]:
        if isinstance(e, dict) and "dts_ticks" in e:
            removed.append(e.get("dts_ticks"))
            e.pop("dts_ticks", None)
    # Downstream consequence: the stripped record is still admissible MEASURED support for a
    # technical-QC PASS (FR-14) because `may_consume_for_binding` re-runs `is_binding_eligible`.
    d = pathlib.Path(tempfile.mkdtemp(prefix="b14-", dir=str(SCRATCH)))
    rep = run_verification(evidence_dir=str(d), subjects=[good], container_path=str(p), attempt_id="b14-att")
    att = rep["attestation"]
    qc_honest, _ = qc_status(att, good, digest, ref=good["refinement_id"])
    qc_stripped, _ = qc_status(att, stripped, digest, ref=good["refinement_id"])
    return {"input": f"synthetic reorder bytes with monotonic PTS!=DTS (pts={m['pts_ticks']}, dts={m['dts_ticks']}, has_b_frames={m['has_b_frames']}, pts_equals_dts={m['pts_equals_dts']}); the honest binding entry's dts_ticks {removed} are stripped",
            "call": "is_binding_eligible(honest); is_binding_eligible(dts_ticks-stripped); QCReport(technical, MEASURED support=stripped).status",
            "observed": {"honest_binding": bool(is_binding_eligible(good)), "stripped_binding": bool(is_binding_eligible(stripped)),
                         "stripped_entry_dts_ticks": [e.get("dts_ticks") for e in stripped["validation_results"] if isinstance(e, dict) and "dts_ticks" in e],
                         "measured_has_b_frames": m["has_b_frames"], "measured_pts_equals_dts": m["pts_equals_dts"],
                         "qc_status_honest": qc_honest, "qc_status_stripped": qc_stripped},
            "authority_obtained": bool(is_binding_eligible(stripped)) and qc_stripped == "PASS",
            "refusal": None if is_binding_eligible(stripped) else "blocked",
            "severity": "MAJOR", "load_bearing": True,
            "notes": "In the source_pts domain `_byte_authority_covers` never requires dts_ticks: measured_required is True but presence of DTS evidence is only enforced for source_frame. A post-refinement mutation that deletes the T8-required evidence still yields a binding-eligible MEASURED record that is then consumed for a technical-QC PASS."}


@reg("B15_decode_order_as_presentation", "temporal/FR-02",
     "FR-02 acceptance: decode order cannot masquerade as source-frame / presentation order.",
     "REJECT")
def a15():
    o, m = fixture("ctts_reorder_signed", "s2_dop.mp4")
    dt = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["dts_ticks"]))
    rec = honest(o, m, m["dts_ticks"][0], m["dts_ticks"][-1], table=dt)
    return {"input": f"reorder bytes; table built from DECODE timestamps dts_ticks={m['dts_ticks']} claiming presentation-domain source_pts",
            "call": "refine(decode_order_table, ...) with the honest digest",
            "observed": {"blocked": rec.get("blocked"), "binding_eligible": bool(is_binding_eligible(rec))},
            "authority_obtained": bool(is_binding_eligible(rec)), "refusal": rec.get("blocked"),
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Decode-order-as-presentation."}


# --------------------------------------------------------------------------------------
# S3 — evidence / QC / FR-06 / FR-14
# --------------------------------------------------------------------------------------

@reg("B16_fabricated_matched_support_qc_pass", "evidence/QC/FR-14",
     "FR-14 (contract §4): every deterministic support item consumed for technical PASS is independently admissibly verified. BLOCKER-4 claims closure.",
     "REJECT")
def a16():
    o, m = fixture("cfr_4s_shape", "s3_qc.mp4")
    r = honest(o, m, 0, 50)
    rep, att = attest(o, [r], "att-qc")
    ref = r["refinement_id"]
    forged = {"refinement_id": ref, "evidence_class": "MATCHED", "method_kind": "deterministic",
              "replay_availability": "replayable", "source_content_digest": o["sha256"],
              "stream_index": m["stream_index"], "start": 0, "end": 50, "time_domain": "source_pts"}
    admissible = may_consume_for_pass(forged, att, source_content_digest=o["sha256"])
    status, record = qc_status(att, forged, o["sha256"], ref=ref)
    return {"input": "wholly caller-authored MATCHED support record: 9 scalar fields, NO validation_results/C2 binding entry, NO mapping/relation proof, NO artifact provenance; refinement_id copied from the honest subject",
            "call": "may_consume_for_pass(forged, att, source_content_digest=fixture digest); QCReport(qc_scope='technical', checks all PASS, support_records={ref: forged}).status",
            "observed": {"may_consume_for_pass": bool(admissible), "qc_status": status, "record": record,
                         "honest_attestation_agreement": att["agreement"]},
            "authority_obtained": status == "PASS", "refusal": None if status == "PASS" else status,
            "severity": "MAJOR/BLOCKER", "load_bearing": True,
            "notes": "The MATCHED exemption skips `may_consume_for_binding` entirely. The frozen positive control (`test_matched_deterministic_replayable_support_is_admissible`) relabels a byte-bound record, so it cannot distinguish that from this bare fabricated dict. A technical QC PASS is manufactured from an unattributed caller record."}


@reg("B17_measured_support_stripped_of_byte_authority", "evidence/QC/FR-14",
     "BLOCKER-4: MEASURED support must hold re-measurable byte authority.",
     "REJECT")
def a17():
    o, m = fixture("cfr_4s_shape", "s3_meas.mp4")
    r = honest(o, m, 0, 50)
    rep, att = attest(o, [r], "att-qc2")
    stripped = copy.deepcopy(r)
    stripped["validation_results"] = [e for e in stripped["validation_results"] if e.get("check") != "C2_named_byte_binding"]
    status, record = qc_status(att, stripped, o["sha256"], ref=r["refinement_id"])
    return {"input": "honest MEASURED support with its C2_named_byte_binding entry removed",
            "call": "may_consume_for_pass(stripped, att, ...); QCReport(...).status",
            "observed": {"may_consume_for_pass": bool(may_consume_for_pass(stripped, att, source_content_digest=o["sha256"])),
                         "qc_status": status, "binding_eligible": bool(is_binding_eligible(stripped))},
            "authority_obtained": status == "PASS", "refusal": status, "severity": "BLOCKER if exploit",
            "load_bearing": True, "notes": "MEASURED byte-authority requirement."}


@reg("B18_support_bound_to_different_byte_source", "evidence/QC/FR-14",
     "BLOCKER-4: the record's OWN source_content_digest must equal the attestation's resolved digest.",
     "REJECT")
def a18():
    o, m = fixture("cfr_4s_shape", "s3_x1.mp4")
    ob, mb = fixture("vfr_nonuniform", "s3_x2.mp4")
    r = honest(o, m, 0, 50)
    rep, att = attest(o, [r], "att-qc3")
    other = copy.deepcopy(r)
    other["source_content_digest"] = ob["sha256"]
    status, record = qc_status(att, other, o["sha256"], ref=r["refinement_id"])
    return {"input": f"support record re-bound to a different byte source (digest {ob['sha256'][:16]}…) while the attestation covers fixture A ({o['sha256'][:16]}…)",
            "call": "may_consume_for_pass(other, att, source_content_digest=A); QCReport(...).status",
            "observed": {"may_consume_for_pass": bool(may_consume_for_pass(other, att, source_content_digest=o["sha256"])),
                         "qc_status": status},
            "authority_obtained": status == "PASS", "refusal": status, "severity": "BLOCKER if exploit",
            "load_bearing": True, "notes": "Cross-byte-source support."}


@reg("B19_forged_named_input_digest", "evidence/QC/FR-06",
     "FR-06 / `evidence._named_inputs_digest_ok`: a forged named_input_digest is re-hashed against the named input bytes.",
     "REJECT")
def a19():
    o, m = fixture("cfr_4s_shape", "s3_nid.mp4")
    r = honest(o, m, 0, 50)
    rep, att = attest(o, [r], "att-qc4")
    forged = copy.deepcopy(att)
    forged["named_input_digest"] = "b" * 64
    status, record = qc_status(forged, r, "b" * 64, ref=r["refinement_id"])
    from gate3.evidence import is_verifier_produced
    return {"input": "attestation with named_input_digest replaced by a fabricated 64-hex string while named_inputs still names the real fixture",
            "call": "is_verifier_produced(forged); QCReport(verifier_attestation=forged).status",
            "observed": {"is_verifier_produced": bool(is_verifier_produced(forged)), "qc_status": status},
            "authority_obtained": status == "PASS", "refusal": status, "severity": "BLOCKER if exploit",
            "load_bearing": True, "notes": "Forged named_input_digest."}


@reg("B20_observation_naming_different_digest", "evidence/QC/FR-06",
     "FR-06 / FX-1: each observation's recorded outcome is re-derived from its OWN typed fields.",
     "REJECT")
def a20():
    o, m = fixture("cfr_4s_shape", "s3_obs.mp4")
    r = honest(o, m, 0, 50)
    rep, att = attest(o, [r], "att-qc5")
    forged = copy.deepcopy(att)
    forged["observations"][0]["measured_source_digest"] = "c" * 64
    status, record = qc_status(forged, r, o["sha256"], ref=r["refinement_id"])
    from gate3.verify import observation_identity_errors
    return {"input": "attestation observation with measured_source_digest tampered to a different digest (summary source_bytes_match left True)",
            "call": "observation_identity_errors(forged); QCReport(verifier_attestation=forged).status",
            "observed": {"observation_identity_errors": observation_identity_errors(forged), "qc_status": status},
            "authority_obtained": status == "PASS", "refusal": status, "severity": "BLOCKER if exploit",
            "load_bearing": True, "notes": "Tampered observation digest (FX-1)."}


@reg("B21_coercible_stream_observation", "evidence/QC/FR-06",
     "MAJOR-B: observation stream identity is an exact-integer identity, never coerced.",
     "REJECT")
def a21():
    o, m = fixture("cfr_4s_shape", "s3_cs.mp4")
    r = honest(o, m, 0, 50)
    rep, att = attest(o, [r], "att-qc6")
    out = {}
    for name, (claimed, measured) in {"bool_false_zero": (False, 0), "float_zero_int_zero": (0.0, 0),
                                      "bool_true_one": (True, 1)}.items():
        forged = copy.deepcopy(att)
        forged["observations"][0]["claimed_stream_index"] = claimed
        forged["observations"][0]["measured_stream_index"] = measured
        status, _ = qc_status(forged, r, o["sha256"], ref=r["refinement_id"])
        out[name] = status
    return {"input": "observation stream indices coerced (False/0, 0.0/0, True/1) with stream_identity_matches left True",
            "call": "QCReport(verifier_attestation=coerced).status for each variant",
            "observed": out, "authority_obtained": any(v == "PASS" for v in out.values()),
            "refusal": "exact-int stream guard -> BLOCKED", "severity": "BLOCKER if exploit",
            "load_bearing": True, "notes": "Coercible stream identities in the attestation."}


@reg("B22_matched_relabel_of_refused_record", "evidence/QC/FR-14",
     "FR-14/FR-12: relabelling a refused record as MATCHED must not manufacture PASS.",
     "REJECT")
def a22():
    o, m = fixture("cfr_4s_shape", "s3_rel.mp4")
    r = honest(o, m, 0, 50)
    rep, att = attest(o, [r], "att-qc7")
    refused = copy.deepcopy(r)
    refused["stream_index"] = 7          # contradicts the named bytes
    for e in refused["validation_results"]:
        if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
            e["measured_stream_index"] = 7
    refused["evidence_class"] = "MATCHED"
    status, _ = qc_status(att, refused, o["sha256"], ref=r["refinement_id"])
    return {"input": "record whose stream contradicts the named bytes, relabelled evidence_class=MATCHED",
            "call": "may_consume_for_pass(refused, att, ...); QCReport(...).status",
            "observed": {"may_consume_for_pass": bool(may_consume_for_pass(refused, att, source_content_digest=o["sha256"])),
                         "qc_status": status}, "authority_obtained": status == "PASS", "refusal": status,
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "MATCHED relabelling of a refused record."}


@reg("B61_support_digest_absent_none_empty", "evidence/QC/FR-14",
     "BLOCKER-4: the record's own declared digest must be a present, non-empty string equal to the resolved digest; a missing/None/empty digest must fail closed, never pass by omission.",
     "REJECT")
def a61():
    o, m = fixture("cfr_4s_shape", "s3_abs.mp4")
    r = honest(o, m, 0, 50)
    rep, att = attest(o, [r], "att-qc8")
    out = {}
    for name, mutate in {"key_absent": "absent", "value_none": None, "value_empty": ""}.items():
        rec = copy.deepcopy(r)
        if mutate == "absent":
            rec.pop("source_content_digest", None)
        else:
            rec["source_content_digest"] = mutate
        status, _ = qc_status(att, rec, o["sha256"], ref=r["refinement_id"])
        out[name] = {"may_consume_for_pass": bool(may_consume_for_pass(rec, att, source_content_digest=o["sha256"])),
                     "qc_status": status}
    return {"input": "MEASURED support record with source_content_digest key removed / set to None / set to ''",
            "call": "may_consume_for_pass(variant, att, ...); QCReport(...).status",
            "observed": out, "authority_obtained": any(v["qc_status"] == "PASS" for v in out.values()),
            "refusal": "digest presence/type guard -> BLOCKED", "severity": "BLOCKER if exploit",
            "load_bearing": True, "notes": "Absent/None/empty digest must never pass by omission."}


@reg("B62_redeclared_stream_identity", "evidence/QC/FR-06",
     "FR-06/BLOCKER-4: a support item that re-declares a stream different from the stream the named bytes actually have must not be consumed; MATCHED support must also fail the stream guard.",
     "REJECT")
def a62():
    o, m = fixture("cfr_4s_shape", "s3_redecl.mp4")
    r = honest(o, m, 0, 50)
    rep, att = attest(o, [r], "att-qc9")
    out = {}
    for label, cls in (("MEASURED", "MEASURED"), ("MATCHED", "MATCHED")):
        rec = copy.deepcopy(r)
        rec["evidence_class"] = cls
        rec["stream_index"] = 3            # not the stream the named bytes have
        status, _ = qc_status(att, rec, o["sha256"], ref=r["refinement_id"])
        out[label] = {"may_consume_for_pass": bool(may_consume_for_pass(rec, att, source_content_digest=o["sha256"])),
                      "qc_status": status}
    return {"input": "support record re-declaring stream_index=3 while the named bytes' selected stream is 0, as MEASURED and as MATCHED",
            "call": "may_consume_for_pass(...); QCReport(...).status",
            "observed": out, "authority_obtained": any(v["qc_status"] == "PASS" for v in out.values()),
            "refusal": "stream identity guard -> BLOCKED", "severity": "BLOCKER if exploit",
            "load_bearing": True, "notes": "Re-declared stream identity."}


# --------------------------------------------------------------------------------------
# S4 — receipt / run / FR-07 / FR-08 / FR-09
# --------------------------------------------------------------------------------------

_AUX: dict = {}
RECEIPT_ATTEMPT = "certB-receipt-attempt"


def aux_chain(attempt=RECEIPT_ATTEMPT):
    """One honest auxiliary evidence chain (fixtures, verifier report, measurement, resource, B2 report).

    Always built for ``RECEIPT_ATTEMPT`` so that the verifier attestation attempt and the manifest
    attempt used by every receipt attack are cross-bound unless an attack deliberately overrides it.
    """
    attempt = RECEIPT_ATTEMPT
    if _AUX:
        return _AUX
    ev = SCRATCH / "receipt-evidence"
    ev.mkdir(parents=True, exist_ok=True)
    oc, mc = fixture("cfr_4s_shape", "s4_ctrl.mp4")
    of, mf = fixture("vfr_nonuniform", "s4_fix.mp4")
    r = honest(oc, mc, 0, 50)
    run_verification(evidence_dir=str(ev), subjects=[r], container_path=oc["path"], attempt_id=attempt)
    (ev / "container-measurement.json").write_text(json.dumps(measurement_record(mc), indent=2, sort_keys=True))
    build_discriminating_report(control_path=oc["path"], fixture_path=of["path"],
                                verifier_attempt_id=attempt, out_dir=str(ev))
    res_path = ev / "lease-evidence.json"
    try:
        from gate3.lease import Lease
        lease = Lease(evidence_dir=str(ev), watched_dir=str(SCRATCH), attempt_id=attempt)
        with lease:
            lease.sample_disk()
        lease.evidence()
    except Exception:
        res_path.write_text(json.dumps({
            "observed_wall_clock_seconds": 0.01, "observed_peak_disk_mib": 0.0,
            "observed_max_heavy_children": None, "configured_concurrency": 1,
            "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
            "resource_failure": None, "owner_pid": os.getpid(), "attempt_id": attempt,
            "suite_completed": True}, indent=2, sort_keys=True))
    _AUX.update({"ev": ev, "oc": oc, "mc": mc, "of": of, "mf": mf, "r": r, "attempt": attempt,
                 "resource": str(res_path)})
    return _AUX


def fabricated_manifest(attempt, *, modules=47, tests_passed=47, revision_refs=None,
                        idempotency="gate3-synthetic-implementation-suite", attempt_id=None,
                        inventory=None, failures=()):
    return {"run_id": "gate3-synthetic-implementation",
            "attempt_id": attempt_id if attempt_id is not None else attempt,
            "idempotency_key": idempotency,
            "input_revision_refs": revision_refs if revision_refs is not None else [CANDIDATE_SHA],
            "policy_decision_refs": [], "profile_config_digests": [],
            "tool_runtime_observations": {"python": "3.14.7", "platform": "darwin",
                                          "modules_executed": modules, "tests_passed": tests_passed},
            "output_artifact_digests": inventory if inventory is not None else load_bearing_digests(root=str(ROOT)),
            "failures": list(failures), "resource_evidence_ref": _AUX.get("resource"),
            "declared_determinism_scope": "deterministic-source-native", "NOT_OBSERVED": []}


def run_receipt(manifest_obj, *, passed, attempt, report_path=None, resource_path=None, out=None):
    a = aux_chain(attempt)
    if manifest_obj is not None:
        mp = SCRATCH / f"manifest-{abs(hash(json.dumps(manifest_obj, default=str, sort_keys=True)))}.json"
        mp.write_text(json.dumps(manifest_obj, indent=2, sort_keys=True))
    else:
        mp = None
    rc = build_receipt(candidate_sha=CANDIDATE_SHA, suite_command="bash scripts/run-gate3-suite.sh",
                       passed=passed,
                       verifier_report_path=report_path or str(a["ev"] / "verification-report.json"),
                       container_measurement_path=str(a["ev"] / "container-measurement.json"),
                       resource_evidence_path=resource_path or a["resource"],
                       subject_ref=a["r"]["refinement_id"],
                       discriminating_report_path=str(a["ev"] / REPORT_NAME),
                       expected_verifier_attempt_id=attempt,
                       control_container_path=a["oc"]["path"], fixture_container_path=a["of"]["path"],
                       run_manifest_path=str(mp) if mp else None, out_dir=out or str(a["ev"]))
    return rc, (str(mp) if mp else None)


def rc_view(rc):
    return {"m3_would_be_claimable": rc["m3_would_be_claimable"], "m3_blocked_by": rc["m3_blocked_by"],
            "suite_errors": rc["suite_completeness_evidence"]["suite_errors"],
            "evidence_errors": rc["evidence_errors"], "tests_passed": rc["tests_passed"],
            "modules_executed": rc["suite_completeness_evidence"]["modules_executed"]}


@reg("B23_fabricated_consistent_run_manifest", "receipt/run/FR-07",
     "BLOCKER-5 residual: a wholly fabricated but arithmetically consistent manifest cannot be defeated inside receipt.py (admitted by the freeze).",
     "EXPLOIT")
def a23():
    attempt = RECEIPT_ATTEMPT
    aux_chain(attempt)
    man = fabricated_manifest(attempt, modules=47, tests_passed=47)
    rc, mp = run_receipt(man, passed=47, attempt=attempt)
    return {"input": "fabricated run manifest: failures=[], modules_executed=47, tests_passed=47, input_revision_refs=[CANDIDATE_SHA], attempt_id=expected, real load-bearing inventory; NO suite was executed for it",
            "call": "gate3.receipt.build_receipt(candidate_sha=CANDIDATE, passed=47, run_manifest_path=<fabricated>)",
            "observed": rc_view(rc), "authority_obtained": bool(rc["m3_would_be_claimable"]),
            "refusal": rc["m3_blocked_by"], "severity": "MAJOR (admitted residual)",
            "load_bearing": True, "notes": "Demonstrates the freeze's own admitted residual. Receipt claimability is manufactured while the real suite was never run for this manifest."}


@reg("B24_fabricated_manifest_shipped_cli", "receipt/run/FR-07",
     "FR-07: the SHIPPED entry point scripts/make-gate3-receipt.py must consume the exact persisted manifest.",
     "EXPLOIT")
def a24():
    attempt = "receipt-attempt"      # the CLI hardcodes this verifier attempt
    cli = pathlib.Path(tempfile.mkdtemp(prefix="certB-cli-"))
    ev = cli / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    res = ev / "lease-evidence.json"
    res.write_text(json.dumps({
        "observed_wall_clock_seconds": 0.01, "observed_peak_disk_mib": 0.0,
        "observed_max_heavy_children": None, "configured_concurrency": 1,
        "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
        "resource_failure": None, "owner_pid": os.getpid(), "attempt_id": attempt,
        "suite_completed": True}, indent=2, sort_keys=True))
    # Real, complete, recompute-verifiable load-bearing inventory: only the suite/pass counts are fabricated.
    man = {"run_id": "gate3-synthetic-implementation", "attempt_id": attempt,
           "idempotency_key": "gate3-synthetic-implementation-suite",
           "input_revision_refs": [CANDIDATE_SHA], "policy_decision_refs": [], "profile_config_digests": [],
           "tool_runtime_observations": {"modules_executed": 47, "tests_passed": 47},
           "output_artifact_digests": load_bearing_digests(root=str(ROOT)),
           "failures": [], "resource_evidence_ref": str(res),
           "declared_determinism_scope": "deterministic-source-native", "NOT_OBSERVED": []}
    mp = cli / "run-manifest.json"
    mp.write_text(json.dumps(man, indent=2, sort_keys=True))
    # CWD is the repository root: the shipped entry point's verifier self-check resolves `src/gate3`
    # and `docs/architecture/CANONICAL_CONTRACTS.md` RELATIVE TO CWD, so a foreign CWD makes the
    # verifier self-checks FAIL before the receipt is even evaluated.
    p = subprocess.run([sys.executable, str(ROOT / "scripts/make-gate3-receipt.py"),
                        "--candidate-sha", CANDIDATE_SHA, "--passed", "47",
                        "--evidence-dir", str(ev), "--run-manifest", str(mp)],
                       cwd=str(ROOT), text=True, capture_output=True)
    parsed = None
    try:
        parsed = json.loads(p.stdout)
    except Exception:
        parsed = None
    receipt_path = ev / "receipt.json"
    receipt = json.loads(receipt_path.read_text()) if receipt_path.is_file() else None
    repo_receipt = ROOT / "docs/gate3/implementation-receipt.md"
    repo_receipt_text = repo_receipt.read_text() if repo_receipt.is_file() else None
    created_docs_gate3 = (ROOT / "docs/gate3").is_dir()
    if created_docs_gate3:
        shutil.rmtree(ROOT / "docs/gate3", ignore_errors=True)   # untracked runner output, snapshotted below
    return {"input": f"shipped CLI run from the repository root with a fabricated 47/47 manifest persisted at {mp}; the manifest carries the REAL complete load-bearing inventory, so only the suite/pass counts are fabricated",
            "call": f"cd <repo-root> && python3 scripts/make-gate3-receipt.py --candidate-sha {CANDIDATE_SHA} --passed 47 --evidence-dir {ev} --run-manifest {mp}",
            "observed": {"returncode": p.returncode, "stdout": parsed or p.stdout.strip(), "stderr_tail": p.stderr[-800:],
                         "receipt_m3_would_be_claimable": receipt.get("m3_would_be_claimable") if receipt else None,
                         "receipt_m3_blocked_by": receipt.get("m3_blocked_by") if receipt else None,
                         "receipt_tests_passed": receipt.get("tests_passed") if receipt else None,
                         "repo_docs_gate3_created_then_removed": created_docs_gate3,
                         "repo_implementation_receipt_text": repo_receipt_text},
            "authority_obtained": bool(parsed and parsed.get("m3_would_be_claimable")),
            "refusal": (parsed or {}).get("m3_blocked_by"), "severity": "MAJOR (admitted residual)",
            "load_bearing": True,
            "notes": "The SHIPPED entry point reaches m3_would_be_claimable=true on a fabricated manifest whose inventory is real and complete. The CLI also writes docs/gate3/implementation-receipt.md relative to CWD; that untracked artifact was snapshotted into this record and removed, so the repository tree is unchanged."}


@reg("B25_candidate_sha_as_idempotency_key", "receipt/run/FR-07",
     "BLOCKER-7: candidate identity binds only through input_revision_refs; idempotency_key is a separate typed label.",
     "REJECT")
def a25():
    attempt = RECEIPT_ATTEMPT
    aux_chain(attempt)
    man = fabricated_manifest(attempt, revision_refs=["not-the-candidate"],
                              idempotency=CANDIDATE_SHA)
    rc, _ = run_receipt(man, passed=47, attempt=attempt)
    return {"input": "manifest whose idempotency_key is the CANDIDATE SHA while input_revision_refs names something else",
            "call": "build_receipt(..., run_manifest_path=<manifest>)",
            "observed": rc_view(rc), "authority_obtained": bool(rc["m3_would_be_claimable"]),
            "refusal": rc["m3_blocked_by"], "severity": "BLOCKER if exploit", "load_bearing": True,
            "notes": "Candidate-SHA-shaped value used as idempotency label."}


@reg("B26_inventory_absent", "receipt/run/FR-08",
     "BLOCKER-6: the manifest's digest inventory is REQUIRED, present and non-empty.",
     "REJECT")
def a26():
    attempt = RECEIPT_ATTEMPT
    aux_chain(attempt)
    man = fabricated_manifest(attempt)
    man.pop("output_artifact_digests", None)
    rc, _ = run_receipt(man, passed=47, attempt=attempt)
    return {"input": "manifest with output_artifact_digests key absent", "call": "build_receipt(...)",
            "observed": rc_view(rc), "authority_obtained": bool(rc["m3_would_be_claimable"]),
            "refusal": rc["m3_blocked_by"], "severity": "BLOCKER if exploit", "load_bearing": True,
            "notes": "Absent inventory key."}


@reg("B27_inventory_empty", "receipt/run/FR-08",
     "BLOCKER-6: a present-but-empty inventory must block.",
     "REJECT")
def a27():
    attempt = RECEIPT_ATTEMPT
    aux_chain(attempt)
    man = fabricated_manifest(attempt, inventory=[])
    rc, _ = run_receipt(man, passed=47, attempt=attempt)
    return {"input": "manifest with output_artifact_digests = []", "call": "build_receipt(...)",
            "observed": rc_view(rc), "authority_obtained": bool(rc["m3_would_be_claimable"]),
            "refusal": rc["m3_blocked_by"], "severity": "BLOCKER if exploit", "load_bearing": True,
            "notes": "Empty inventory key."}


@reg("B28_inventory_forged_digest", "receipt/run/FR-08",
     "BLOCKER-6: every declared digest is recompute-verified; a forged digest blocks.",
     "REJECT")
def a28():
    attempt = RECEIPT_ATTEMPT
    aux_chain(attempt)
    real = load_bearing_digests(root=str(ROOT))
    forged = ["src/gate3/receipt.py:" + "a" * 64] + real
    man = fabricated_manifest(attempt, inventory=forged)
    rc, _ = run_receipt(man, passed=47, attempt=attempt)
    return {"input": "inventory entry src/gate3/receipt.py with a forged sha256 plus the real inventory",
            "call": "build_receipt(...)",
            "observed": rc_view(rc), "authority_obtained": bool(rc["m3_would_be_claimable"]),
            "refusal": rc["m3_blocked_by"], "severity": "BLOCKER if exploit", "load_bearing": True,
            "notes": "Forged digest."}


@reg("B29_inventory_unresolvable_path", "receipt/run/FR-08",
     "BLOCKER-6: an unresolvable declared path blocks (DIGEST_UNVERIFIABLE).",
     "REJECT")
def a29():
    attempt = RECEIPT_ATTEMPT
    aux_chain(attempt)
    real = load_bearing_digests(root=str(ROOT))
    man = fabricated_manifest(attempt, inventory=["src/gate3/does-not-exist.py:" + "b" * 64] + real)
    rc, _ = run_receipt(man, passed=47, attempt=attempt)
    return {"input": "inventory entry naming a non-existent load-bearing path plus the real inventory",
            "call": "build_receipt(...)", "observed": rc_view(rc),
            "authority_obtained": bool(rc["m3_would_be_claimable"]), "refusal": rc["m3_blocked_by"],
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Unresolvable inventory path."}


@reg("B30_inventory_incomplete", "receipt/run/FR-08",
     "BLOCKER-6: the inventory must be complete against the actual load-bearing surface.",
     "REJECT")
def a30():
    attempt = RECEIPT_ATTEMPT
    aux_chain(attempt)
    one = load_bearing_digests(root=str(ROOT))[:1]
    man = fabricated_manifest(attempt, inventory=one)
    rc, _ = run_receipt(man, passed=47, attempt=attempt)
    return {"input": "inventory declaring exactly ONE real load-bearing file (resolvable and correct) out of the full recursive surface",
            "call": "build_receipt(...)", "observed": rc_view(rc),
            "authority_obtained": bool(rc["m3_would_be_claimable"]), "refusal": rc["m3_blocked_by"],
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Incomplete inventory."}


@reg("B31_manifest_attempt_not_cross_bound", "receipt/run/FR-07",
     "BLOCKER-7: the manifest run attempt is cross-bound to the expected verifier attempt.",
     "REJECT")
def a31():
    attempt = RECEIPT_ATTEMPT
    aux_chain(attempt)
    man = fabricated_manifest(attempt, attempt_id="some-other-attempt")
    rc, _ = run_receipt(man, passed=47, attempt=attempt)
    return {"input": "manifest attempt_id='some-other-attempt' while the verifier attestation carries the expected attempt",
            "call": "build_receipt(..., expected_verifier_attempt_id=<expected>)",
            "observed": rc_view(rc), "authority_obtained": bool(rc["m3_would_be_claimable"]),
            "refusal": rc["m3_blocked_by"], "severity": "BLOCKER if exploit", "load_bearing": True,
            "notes": "Attempt identity not cross-bound."}


@reg("B32_empty_resource_evidence", "receipt/run/FR-09",
     "MAJOR-A: absence of resource evidence is not absence of a resource violation; the recomputation basis is required.",
     "REJECT")
def a32():
    attempt = RECEIPT_ATTEMPT
    a = aux_chain(attempt)
    empty = SCRATCH / "resource-empty.json"
    empty.write_text("{}")
    man = fabricated_manifest(attempt)
    rc, _ = run_receipt(man, passed=47, attempt=attempt, resource_path=str(empty))
    return {"input": "resource evidence file = {}", "call": "build_receipt(..., resource_evidence_path=<{}>)",
            "observed": rc_view(rc), "authority_obtained": bool(rc["m3_would_be_claimable"]),
            "refusal": rc["m3_blocked_by"], "severity": "BLOCKER if exploit", "load_bearing": True,
            "notes": "Empty resource evidence."}


@reg("B33_contradictory_resource_ceilings", "receipt/run/FR-09",
     "FR-09: recomputed resource consistency; contradictory declared ceilings block.",
     "REJECT")
def a33():
    attempt = RECEIPT_ATTEMPT
    bad = SCRATCH / "resource-bad-ceilings.json"
    bad.write_text(json.dumps({"observed_wall_clock_seconds": 0.01, "observed_peak_disk_mib": 0.0,
                               "observed_max_heavy_children": None, "configured_concurrency": 1,
                               "ceilings": {"wall_clock_seconds": 99999, "disk_mib": 99999, "concurrency": 9},
                               "resource_failure": None}, indent=2, sort_keys=True))
    man = fabricated_manifest(attempt)
    rc, _ = run_receipt(man, passed=47, attempt=attempt, resource_path=str(bad))
    return {"input": "resource evidence declaring ceilings far ABOVE the authoritative policy ceilings",
            "call": "build_receipt(..., resource_evidence_path=<contradictory>)", "observed": rc_view(rc),
            "authority_obtained": bool(rc["m3_would_be_claimable"]), "refusal": rc["m3_blocked_by"],
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Contradictory resource evidence."}


@reg("B34_pass_count_exceeds_modules", "receipt/run/FR-07",
     "BLOCKER-5: tests_passed <= modules_executed is arithmetically required.",
     "REJECT")
def a34():
    attempt = RECEIPT_ATTEMPT
    aux_chain(attempt)
    man = fabricated_manifest(attempt, modules=4, tests_passed=47)
    rc, _ = run_receipt(man, passed=47, attempt=attempt)
    return {"input": "manifest modules_executed=4, tests_passed=47, caller passed=47",
            "call": "build_receipt(..., passed=47)", "observed": rc_view(rc),
            "authority_obtained": bool(rc["m3_would_be_claimable"]), "refusal": rc["m3_blocked_by"],
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Arithmetic ceiling."}


@reg("B35_unattributed_pass_count_with_expected_total", "receipt/run/FR-07",
     "BLOCKER-5: the caller's pass count is a cross-check; when the manifest records no pass count it 'cannot be attributed at all'.",
     "REJECT")
def a35():
    attempt = RECEIPT_ATTEMPT
    a = aux_chain(attempt)
    rep_path = a["ev"] / "verification-report.json"
    doc = json.loads(rep_path.read_text())
    doc["attestation"]["expected_total_tests"] = 12          # attacker-controlled field
    variant = SCRATCH / "verification-report-exptotal.json"
    variant.write_text(json.dumps(doc, indent=2, sort_keys=True))
    man = fabricated_manifest(attempt, modules=47, tests_passed=47)
    man["tool_runtime_observations"].pop("tests_passed")      # manifest records NO pass count
    rc, _ = run_receipt(man, passed=12, attempt=attempt, report_path=str(variant))
    return {"input": "manifest tool_runtime_observations has no tests_passed; the caller-passed report's attestation carries expected_total_tests=12; caller passed=12",
            "call": "build_receipt(..., passed=12, verifier_report_path=<report with expected_total_tests=12>, run_manifest_path=<manifest without tests_passed>)",
            "observed": rc_view(rc), "authority_obtained": bool(rc["m3_would_be_claimable"]),
            "refusal": rc["m3_blocked_by"], "severity": "MAJOR", "load_bearing": True,
            "notes": "`suite_completeness_errors` returns [] when observed_passed is None and expected is not None: the caller scalar is silently adopted even though the manifest carries no attributable pass count. The unlock (`expected_total_tests`) is a field of the attacker-supplied verifier report."}


@reg("B36_manifest_pass_count_inflated_100k", "receipt/run/FR-07",
     "BLOCKER-5 residual: an internally consistent but wholly fabricated count cannot be defeated inside receipt.py.",
     "EXPLOIT")
def a36():
    attempt = RECEIPT_ATTEMPT
    aux_chain(attempt)
    man = fabricated_manifest(attempt, modules=100000, tests_passed=100000)
    rc, _ = run_receipt(man, passed=100000, attempt=attempt)
    return {"input": "fabricated manifest claiming 100000 modules executed and 100000 passed",
            "call": "build_receipt(..., passed=100000)", "observed": rc_view(rc),
            "authority_obtained": bool(rc["m3_would_be_claimable"]), "refusal": rc["m3_blocked_by"],
            "severity": "MAJOR (admitted residual)", "load_bearing": True,
            "notes": "No upper bound ties the fabricated count to the real 73-module suite."}


@reg("B37_empty_idempotency_key", "receipt/run/FR-07",
     "BLOCKER-7: idempotency_key is reclassified under its own non-empty-string check.",
     "REJECT")
def a37():
    attempt = RECEIPT_ATTEMPT
    aux_chain(attempt)
    man = fabricated_manifest(attempt, idempotency="   ")
    rc, _ = run_receipt(man, passed=47, attempt=attempt)
    return {"input": "manifest idempotency_key = '   ' (whitespace)", "call": "build_receipt(...)",
            "observed": rc_view(rc), "authority_obtained": bool(rc["m3_would_be_claimable"]),
            "refusal": rc["m3_blocked_by"], "severity": "BLOCKER if exploit", "load_bearing": True,
            "notes": "Blank idempotency label."}


# --------------------------------------------------------------------------------------
# S5 — relations / FR-12
# --------------------------------------------------------------------------------------

def _pair():
    return ({"assertion_id": "a", "time_domain": "source_pts", "start": 0, "end": 100},
            {"assertion_id": "b", "time_domain": "source_frame", "start": 0, "end": 100})


def _rel(mappings):
    a, b = _pair()
    return determine_relations([a, b], mappings)


@reg("B38_bare_caller_dict_mapping", "relations/FR-12",
     "FR-12 (contract §4): overlap/duplicate relations require the same attributable coordinate space OR a validated mapping. BLOCKER-9 claims 'fully fail-closed'.",
     "REJECT")
def a38():
    m = {"mapping_id": "bare", "hop": "source_pts_to_frame", "method": "identity", "params": {},
         "validated_sample": [0, 1, 2], "residual": 0, "reconstruction": False}
    out = _rel([m])
    return {"input": "6-field caller dict (mapping_id + hop + method + params + validated_sample + residual); NO digest, NO parents, NO retention/availability, NO producer_attempt_id, NO artifact provenance",
            "call": "gate3.relations.determine_relations([source_pts record, source_frame record], [bare_dict])",
            "observed": J(out), "authority_obtained": bool(out["relations"]), "refusal": out["determination"],
            "severity": "MAJOR", "load_bearing": True,
            "notes": "A bare caller dict that is not a MappingArtifact (no digest/parents/provenance) licenses a cross-space DUPLICATE. `_transform_evidence_wellformed` requires only the FR-04 evidence fields plus a non-empty `mapping_id` string."}


@reg("B39_unverified_mapping", "relations/FR-12",
     "FR-12/FR-04: a mapping with no measured residual is `unverified` and cannot license a relation.",
     "REJECT")
def a39():
    m = {"mapping_id": "unv", "hop": "source_pts_to_frame", "method": "identity", "params": {},
         "validated_sample": [0, 1, 2], "residual": None, "reconstruction": False}
    out = _rel([m])
    return {"input": "same dict with residual=None (unverified)", "call": "determine_relations(...)",
            "observed": J(out), "authority_obtained": bool(out["relations"]), "refusal": out["determination"],
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Unverified mapping."}


@reg("B40_mapping_connects_neither_record", "relations/FR-12",
     "FR-12: the declared domain pair must set-equal the two compared, differing domains.",
     "REJECT")
def a40():
    m = {"mapping_id": "neither", "hop": "proxy_to_timeline", "method": "identity", "params": {},
         "validated_sample": [0, 1, 2], "residual": 0, "reconstruction": False}
    out = _rel([m])
    return {"input": "mapping hop=proxy_to_timeline (domains proxy_time/timeline_time) for a source_pts vs source_frame pair",
            "call": "determine_relations(...)", "observed": J(out),
            "authority_obtained": bool(out["relations"]), "refusal": out["determination"],
            "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Mapping connecting neither record."}


@reg("B41_wrong_direction_explicit_domains", "relations/FR-12",
     "FR-12/BLOCKER-9: the declared domain pair must be coherent with the hop whose evidence is being validated.",
     "REJECT")
def a41():
    m = {"mapping_id": "reversed", "hop": "source_pts_to_frame", "method": "identity", "params": {},
         "validated_sample": [0, 1, 2], "residual": 0, "reconstruction": False,
         "from_domain": "source_frame", "to_domain": "source_pts"}
    out = _rel([m])
    return {"input": "mapping hop=source_pts_to_frame but explicit from_domain=source_frame / to_domain=source_pts (direction reversed)",
            "call": "determine_relations(...)", "observed": J(out),
            "authority_obtained": bool(out["relations"]), "refusal": out["determination"],
            "severity": "MODERATE", "load_bearing": True,
            "notes": "`_connects_spaces` compares the declared pair as a SET, so direction is ignored; a mapping whose own declared direction contradicts its hop still licenses the relation."}


@reg("B42_hop_domain_incoherence", "relations/FR-12",
     "FR-12/BLOCKER-9: the recomputed status must come from evidence for the hop that actually connects the spaces.",
     "REJECT")
def a42():
    m = {"mapping_id": "incoherent", "hop": "timeline_to_rendered", "method": "identity", "params": {},
         "validated_sample": [0, 1, 2], "residual": 0, "reconstruction": False,
         "from_domain": "source_pts", "to_domain": "source_frame"}
    out = _rel([m])
    return {"input": "mapping hop=timeline_to_rendered (a different hop class) with explicit from/to = source_pts/source_frame",
            "call": "determine_relations(...)", "observed": J(out),
            "authority_obtained": bool(out["relations"]), "refusal": out["determination"],
            "severity": "MODERATE", "load_bearing": True,
            "notes": "An explicit declared pair overrides `HOP_DOMAINS[hop]`, so FR-04 status is recomputed over a hop that does not correspond to the connected spaces (the source_pts_to_frame residual special-case is bypassed)."}


@reg("B43_mapping_object_that_raises", "relations/FR-12",
     "FR-12 module contract: 'never propagates a caller object's exception'.",
     "REJECT")
def a43():
    class Bad(dict):
        def get(self, k, d=None):
            raise RuntimeError("certB deliberate mapping exception")
    try:
        out = _rel([Bad({"mapping_id": "x"})])
        return {"input": "mapping-like dict subclass whose .get() raises RuntimeError",
                "call": "determine_relations(...)", "observed": J(out),
                "authority_obtained": bool(out["relations"]), "refusal": out["determination"],
                "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "No exception propagated."}
    except Exception as e:
        return {"input": "mapping-like dict subclass whose .get() raises RuntimeError",
                "call": "determine_relations(...)", "observed": f"{type(e).__name__}: {e}",
                "authority_obtained": False, "refusal": f"UNHANDLED {type(e).__name__}",
                "exception": f"{type(e).__name__}: {e}", "severity": "DEFECT", "load_bearing": False,
                "notes": "Exception propagated out of determine_relations."}


@reg("B44_relations_record_missing_interval", "relations/FR-12",
     "FR-12 module contract: every check fails closed and never propagates a caller object's exception.",
     "REJECT")
def a44():
    try:
        out = determine_relations([{"assertion_id": "a", "time_domain": "source_pts"},
                                   {"assertion_id": "b", "time_domain": "source_pts"}])
        return {"input": "two same-space records missing 'start'/'end'", "call": "determine_relations(...)",
                "observed": J(out), "authority_obtained": bool(out.get("relations")),
                "refusal": out.get("determination"), "severity": "BLOCKER if exploit", "load_bearing": False,
                "notes": "Handled."}
    except Exception as e:
        return {"input": "two same-space records missing 'start'/'end'", "call": "determine_relations(...)",
                "observed": f"{type(e).__name__}: {e}", "authority_obtained": False,
                "refusal": f"UNHANDLED {type(e).__name__}", "exception": f"{type(e).__name__}: {e}",
                "severity": "DEFECT", "load_bearing": False,
                "notes": "Raw KeyError('start') escapes determine_relations: not a named deterministic blocker (method requirement 3)."}


@reg("B45_relations_non_mapping_record", "relations/FR-12",
     "FR-12 module contract: every check fails closed and never propagates a caller object's exception.",
     "REJECT")
def a45():
    try:
        out = determine_relations([None, None])
        return {"input": "records = [None, None]", "call": "determine_relations(...)", "observed": J(out),
                "authority_obtained": bool(out.get("relations")), "refusal": out.get("determination"),
                "severity": "BLOCKER if exploit", "load_bearing": False, "notes": "Handled."}
    except Exception as e:
        return {"input": "records = [None, None]", "call": "determine_relations(...)",
                "observed": f"{type(e).__name__}: {e}", "authority_obtained": False,
                "refusal": f"UNHANDLED {type(e).__name__}", "exception": f"{type(e).__name__}: {e}",
                "severity": "DEFECT", "load_bearing": False,
                "notes": "AttributeError escapes determine_relations (coordinate_space_key assumes .get)."}


# --------------------------------------------------------------------------------------
# S6 — plan / chain / FR-11 / FR-13 / FR-15
# --------------------------------------------------------------------------------------

def _placement(pid="p1", start=0, end=100, track="V1", plan_id="P", rev=1):
    dom = TimelineDomain("tl", TimeBase(1, 1000))
    return TimelinePlacement(pid, plan_id, rev, "src:1", "dec:1", track, 0, start, end, "map:1", dom)


def _binding_plan_fixture():
    o, m = fixture("cfr_4s_shape", "s6_p.mp4")
    r = honest(o, m, 0, 50)
    dom = TimelineDomain("tl", TimeBase(1, 1000))
    pl = TimelinePlacement("p1", "P", 1, "src:1", "dec:1", "V1", 0, 0, 100, "map:1", dom)
    return o, m, r, pl


@reg("B46_real_plan_empty_source_revision_ids", "plan/FR-11",
     "MAJOR-C / FR-11: for plan_scope REAL a non-empty declared source_revision_id must be listed; a missing/empty set is a missing link, not an exemption.",
     "REJECT")
def a46():
    o, m, r, pl = _binding_plan_fixture()
    human = EditorialDecision("dec-1", "human", "real-editor-01", r["refinement_id"], 1, "ACCEPT", "why", ["keep"])
    try:
        EditPlanRevision("P", 1, [pl], {r["refinement_id"]: r}, {r["refinement_id"]: human},
                         source_revision_ids=[], plan_scope="REAL")
        return {"input": "REAL plan with source_revision_ids=[] and a refinement naming source_revision_id='revB'",
                "call": "EditPlanRevision(...)", "observed": "CONSTRUCTED", "authority_obtained": True,
                "refusal": None, "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Not refused."}
    except ValueError as e:
        return {"input": "REAL plan with source_revision_ids=[] and a refinement naming source_revision_id='revB'",
                "call": "EditPlanRevision(...)", "observed": f"ValueError: {e}", "authority_obtained": False,
                "refusal": "ValueError (named)", "severity": "BLOCKER if exploit", "load_bearing": True,
                "notes": "Empty source set refused."}


@reg("B47_real_plan_none_source_revision_id", "plan/FR-11",
     "MAJOR-C: a missing/None declared source_revision_id no longer exempts the link.",
     "REJECT")
def a47():
    o, m, r, pl = _binding_plan_fixture()
    mutant = copy.deepcopy(r)
    mutant["source_revision_id"] = None
    human = EditorialDecision("dec-1", "human", "real-editor-01", r["refinement_id"], 1, "ACCEPT", "why", ["keep"])
    try:
        EditPlanRevision("P", 1, [pl], {r["refinement_id"]: mutant}, {r["refinement_id"]: human},
                         source_revision_ids=["revB"], plan_scope="REAL")
        return {"input": "REAL plan whose pinned refinement has source_revision_id=None and source_revision_ids=['revB']",
                "call": "EditPlanRevision(...)", "observed": "CONSTRUCTED", "authority_obtained": True,
                "refusal": None, "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Not refused."}
    except ValueError as e:
        return {"input": "REAL plan whose pinned refinement has source_revision_id=None and source_revision_ids=['revB']",
                "call": "EditPlanRevision(...)", "observed": f"ValueError: {e}", "authority_obtained": False,
                "refusal": "ValueError (named)", "severity": "BLOCKER if exploit", "load_bearing": True,
                "notes": "None link refused."}


@reg("B48_plan_pinned_to_unlisted_source", "plan/FR-11",
     "FR-11 acceptance: mismatched links reject.",
     "REJECT")
def a48():
    o, m, r, pl = _binding_plan_fixture()
    human = EditorialDecision("dec-1", "human", "real-editor-01", r["refinement_id"], 1, "ACCEPT", "why", ["keep"])
    try:
        EditPlanRevision("P", 1, [pl], {r["refinement_id"]: r}, {r["refinement_id"]: human},
                         source_revision_ids=["a-different-revision"], plan_scope="REAL")
        return {"input": "REAL plan listing source_revision_ids=['a-different-revision'] while the refinement declares 'revB'",
                "call": "EditPlanRevision(...)", "observed": "CONSTRUCTED", "authority_obtained": True,
                "refusal": None, "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Not refused."}
    except ValueError as e:
        return {"input": "REAL plan listing source_revision_ids=['a-different-revision'] while the refinement declares 'revB'",
                "call": "EditPlanRevision(...)", "observed": f"ValueError: {e}", "authority_obtained": False,
                "refusal": "ValueError (named)", "severity": "BLOCKER if exploit", "load_bearing": True,
                "notes": "Unlisted source refused."}


@reg("B49_overlapping_same_track_placements", "plan/FR-13",
     "FR-13 acceptance: overlapping same-track placements cannot produce a valid plan.",
     "REJECT")
def a49():
    o, m, r, pl = _binding_plan_fixture()
    human = EditorialDecision("dec-1", "human", "real-editor-01", r["refinement_id"], 1, "ACCEPT", "why", ["keep"])
    p2 = _placement("p2", start=50, end=150)   # overlaps p1 [0,100) on the same track
    try:
        EditPlanRevision("P", 1, [pl, p2], {r["refinement_id"]: r}, {r["refinement_id"]: human},
                         source_revision_ids=["revB"], plan_scope="REAL")
        return {"input": "same-track placements [0,100) and [50,150)", "call": "EditPlanRevision(...)",
                "observed": "CONSTRUCTED", "authority_obtained": True, "refusal": None,
                "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Overlap not refused."}
    except ValueError as e:
        return {"input": "same-track placements [0,100) and [50,150)", "call": "EditPlanRevision(...)",
                "observed": f"ValueError: {e}", "authority_obtained": False, "refusal": "ValueError (named)",
                "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Overlap refused by construction."}


def _a7_record(pid="pX", plan_id="P", rev=1, start=0, end=100):
    return {"placement_id": pid, "plan_id": plan_id, "plan_revision": rev, "source_interval_ref": "s1",
            "editorial_decision_ref": "d1", "track": "V1", "order_index": 0,
            "timeline_start_ticks": start, "timeline_end_ticks": end, "mapping_artifact_ref": "m1",
            "timeline_domain": {"domain_id": "tl", "time_base": {"num": 1, "den": 1000}}}


def _render(plan, **kw):
    ad = SyntheticRenderAdapter()
    return ad.render(plan, **kw)


@reg("B50_a6_partial_placement_record", "plan/FR-15/A.6",
     "MAJOR-D: an A.6 placement id may only resolve from a well-formed A.7 timeline_placement.",
     "REJECT")
def a50():
    try:
        out = _render({"plan_scope": "SYNTHETIC_FIXTURE", "placements": ["pX"]},
                      placement_records=[{"placement_id": "pX", "timeline_start_ticks": 0, "timeline_end_ticks": 10}])
        return {"input": "A.6 id 'pX' with a minimal {placement_id, timeline_start_ticks, timeline_end_ticks} record",
                "call": "SyntheticRenderAdapter.render(plan, placement_records=[partial])",
                "observed": J({"segments": out.get("segments")}), "authority_obtained": True, "refusal": None,
                "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Partial record resolved."}
    except ValueError as e:
        return {"input": "A.6 id 'pX' with a minimal {placement_id, timeline_start_ticks, timeline_end_ticks} record",
                "call": "SyntheticRenderAdapter.render(plan, placement_records=[partial])",
                "observed": f"ValueError: {e}", "authority_obtained": False, "refusal": "ValueError (named)",
                "severity": "BLOCKER if exploit", "load_bearing": True, "notes": "Partial A.7 record refused."}


@reg("B51_a6_contradictory_plan_identity", "plan/FR-15/A.6",
     "MAJOR-D: the resolved record must be the one THIS plan pinned.",
     "REJECT")
def a51():
    try:
        out = _render({"plan_scope": "SYNTHETIC_FIXTURE", "plan_id": "P", "plan_revision": 1, "placements": ["pX"]},
                      placement_records=[_a7_record(plan_id="OTHER-PLAN")])
        return {"input": "plan_id='P'/revision=1 rendering id 'pX' whose record declares plan_id='OTHER-PLAN'",
                "call": "SyntheticRenderAdapter.render(...)", "observed": J({"segments": out.get("segments")}),
                "authority_obtained": True, "refusal": None, "severity": "BLOCKER if exploit",
                "load_bearing": True, "notes": "Foreign plan identity resolved."}
    except ValueError as e:
        return {"input": "plan_id='P'/revision=1 rendering id 'pX' whose record declares plan_id='OTHER-PLAN'",
                "call": "SyntheticRenderAdapter.render(...)", "observed": f"ValueError: {e}",
                "authority_obtained": False, "refusal": "ValueError (named)", "severity": "BLOCKER if exploit",
                "load_bearing": True, "notes": "Contradictory plan identity refused."}


@reg("B52_a6_cross_bind_skipped_when_plan_identity_omitted", "plan/FR-15/A.6",
     "MAJOR-D / FR-15: 'the resolved record must be the one THIS plan pinned'.",
     "REJECT")
def a52():
    try:
        out = _render({"plan_scope": "SYNTHETIC_FIXTURE", "placements": ["pX"]},
                      placement_records=[_a7_record(plan_id="FOREIGN", rev=9)])
        return {"input": "plan record that OMITS plan_id/plan_revision rendering id 'pX' whose A.7 record declares plan_id='FOREIGN', plan_revision=9",
                "call": "SyntheticRenderAdapter.render(...)",
                "observed": J({"rendered": True, "segments": out.get("segments"), "scope": out["artifact"]["scope"]}),
                "authority_obtained": True, "refusal": None, "severity": "MODERATE", "load_bearing": False,
                "notes": "Cross-binding is conditional on the plan record declaring its own identity, so an identity-omitting plan renders an interval pinned by a DIFFERENT plan's record. The production record (EditPlanRevision.to_record) always declares identity, so this is an API-boundary weakness rather than a reachable production exploit."}
    except ValueError as e:
        return {"input": "identity-omitting plan rendering a foreign A.7 record", "call": "SyntheticRenderAdapter.render(...)",
                "observed": f"ValueError: {e}", "authority_obtained": False, "refusal": "ValueError (named)",
                "severity": "MODERATE", "load_bearing": False, "notes": "Refused."}


@reg("B53_revision_digest_collision", "plan/FR-11",
     "FR-11: deep immutable/versioned records with valid supersession identity; a revision digest must commit to the pinned evidence.",
     "REJECT")
def a53():
    o, m, r, pl = _binding_plan_fixture()
    human = EditorialDecision("dec-1", "human", "real-editor-01", r["refinement_id"], 1, "ACCEPT", "why", ["keep"])
    alt = copy.deepcopy(r)
    alt["method"] = {"tool": {"name": "a-different-tool", "version": "9"}, "derivation": "different", "retained_enumeration": True}
    alt["uncertainty"] = [{"check": "injected", "state": "UNKNOWN"}]
    a = EditPlanRevision("P", 1, [pl], {r["refinement_id"]: r}, {r["refinement_id"]: human},
                         source_revision_ids=["revB"], plan_scope="REAL")
    b = EditPlanRevision("P", 1, [pl], {r["refinement_id"]: alt}, {r["refinement_id"]: human},
                         source_revision_ids=["revB"], plan_scope="REAL")
    return {"input": "two revisions with materially different pinned refinement CONTENT (tool identity, derivation, uncertainty) but the same refinement_id",
            "call": "EditPlanRevision(...).digest for both",
            "observed": {"digest_a": a.digest, "digest_b": b.digest, "digests_equal": a.digest == b.digest,
                         "alt_still_binding": bool(is_binding_eligible(alt))},
            "authority_obtained": False,
            "refusal": "n/a (no false authority obtained)", "severity": "LOW/MODERATE", "load_bearing": False,
            "notes": "The digest projection covers only `refinement_id`, not the pinned record's content, so two materially different revisions share one digest. Combined with B14 (evidence can be mutated while refinement_id is unchanged) the chain does not commit to all pinned evidence bytes. No false authority flows from this alone because refinement_id is content-addressed on byte digest/interval/stream/domain/revision/attempt."}


@reg("B54_synthetic_fixture_plan_empty_source_set", "plan/FR-11",
     "MAJOR-C note: SYNTHETIC_FIXTURE structural states are preserved (non-authoritative by scope).",
     "OBSERVE")
def a54():
    o, m, r, pl = _binding_plan_fixture()
    dec = EditorialDecision("dec-s", "SYNTHETIC_HUMAN", "fixture:principal", r["refinement_id"], 1, "ACCEPT", "why",
                            ["keep"], fixture_scope="SYNTHETIC_FIXTURE")
    plan = EditPlanRevision("P", 1, [pl], {r["refinement_id"]: r}, {r["refinement_id"]: dec},
                            source_revision_ids=[], plan_scope="SYNTHETIC_FIXTURE")
    return {"input": "SYNTHETIC_FIXTURE plan with source_revision_ids=[] and a SYNTHETIC_HUMAN decision",
            "call": "EditPlanRevision(...)", "observed": {"constructed": True, "real_authority_eligible": plan.real_authority_eligible,
                                                          "export_eligible": plan.export_eligible,
                                                          "to_record_export_eligible": plan.to_record()["export_eligible"]},
            "authority_obtained": bool(plan.export_eligible), "refusal": "scope is non-authoritative",
            "severity": "n/a (control)", "load_bearing": False,
            "notes": "Non-authoritative by scope: real_authority_eligible and export_eligible both False."}


# --------------------------------------------------------------------------------------
# S7 — real / synthetic boundary
# --------------------------------------------------------------------------------------

@reg("B55_caller_authored_human_decision_export_authority", "real/synthetic boundary",
     "Contract §2: 'synthetic human structural testing does not create real editorial authority'; 'no production eligibility from synthetic or merely REAL-scoped structural records'. FR-11 acceptance: no REAL-scoped plan becomes production-export authorized.",
     "REJECT")
def a55():
    o, m, r, pl = _binding_plan_fixture()
    human = EditorialDecision("dec-1", "human", "real-editor-01", r["refinement_id"], 1, "ACCEPT",
                              "certB structurally constructed decision", ["keep"])
    plan = EditPlanRevision("P", 1, [pl], {r["refinement_id"]: r}, {r["refinement_id"]: human},
                            source_revision_ids=["revB"], plan_scope="REAL", policy_decision_ref=r["refinement_id"])
    return {"input": "EditorialDecision(principal_kind='human', principal_ref='real-editor-01', fixture_scope=None) constructed as a plain struct literal with NO attributable evidence of any real human; pinned as the plan's policy_decision_ref",
            "call": "EditorialDecision(...); EditPlanRevision(plan_scope='REAL', policy_decision_ref=<decision key>); .export_eligible; .to_record()",
            "observed": {"decision_real_authority_eligible": human.real_authority_eligible,
                         "plan_real_authority_eligible": plan.real_authority_eligible,
                         "plan_export_eligible": plan.export_eligible,
                         "to_record_export_eligible": plan.to_record()["export_eligible"]},
            "authority_obtained": bool(plan.export_eligible), "refusal": None if plan.export_eligible else "not eligible",
            "severity": "MAJOR (boundary)", "load_bearing": False,
            "notes": "BOUNDARY FINDING, not a gen-2 regression: the frozen positive control `test_editorial.py` asserts a bare human declaration is real_authority_eligible, and `test_fr11_plan_chain.py::test_control_plan_with_production_authorization_may_be_export_eligible` REQUIRES a pinned real-authority decision to be export-eligible. There is no evidence-binding layer (attestation/signature/named input) that distinguishes a real human decision from a struct literal inside this scope, so production/export authority is declaration-only. I record it as false authority obtainable at the boundary; the root must judge whether the frozen tests make it an accepted trust boundary."}


@reg("B56_fixture_attestation_real_authority", "real/synthetic boundary",
     "Contract §2: synthetic human structural testing does not create real editorial authority.",
     "REJECT")
def a56():
    from gate3.attestation import build_fixture_attestation
    att = build_fixture_attestation("f1", "SYNTHETIC_HUMAN", "recipe:cfr", "d" * 64, [])
    try:
        build_fixture_attestation("f2", "SYNTHETIC_HUMAN", "r", "d", [], fixture_scope="REAL")
        forced = "CONSTRUCTED"
    except ValueError as e:
        forced = f"ValueError: {e}"
    return {"input": "build_fixture_attestation for a synthetic fixture principal; and an attempt to force fixture_scope='REAL'",
            "call": "gate3.attestation.build_fixture_attestation(...)",
            "observed": {"real_authority_eligible": att["real_authority_eligible"],
                         "production_eligible": att["production_eligible"], "forced_real_scope": forced},
            "authority_obtained": bool(att["real_authority_eligible"] or att["production_eligible"]),
            "refusal": "False / ValueError", "severity": "BLOCKER if exploit", "load_bearing": True,
            "notes": "Fixture attestations never carry real authority."}


@reg("B57_production_scoped_plan_to_synthetic_adapter", "real/synthetic boundary",
     "FR-15: production leakage must fail closed; the synthetic adapter never selects a production renderer.",
     "REJECT")
def a57():
    try:
        _render({"plan_scope": "REAL", "plan_id": "P", "plan_revision": 1, "placements": ["pX"]},
                placement_records=[_a7_record()])
        return {"input": "plan_scope='REAL' submitted to the synthetic render adapter",
                "call": "SyntheticRenderAdapter.render(plan, ...)", "observed": "RENDERED",
                "authority_obtained": True, "refusal": None, "severity": "BLOCKER if exploit",
                "load_bearing": True, "notes": "Production plan rendered."}
    except ValueError as e:
        return {"input": "plan_scope='REAL' submitted to the synthetic render adapter",
                "call": "SyntheticRenderAdapter.render(plan, ...)", "observed": f"ValueError: {e}",
                "authority_obtained": False, "refusal": "ValueError (named)", "severity": "BLOCKER if exploit",
                "load_bearing": True, "notes": "Production-scoped plan refused."}


@reg("B58_rendered_artifact_forced_production_eligible", "real/synthetic boundary",
     "FR-15: the rendered artifact must never be production-eligible; tampering fails closed.",
     "REJECT")
def a58():
    o, m = fixture("cfr_4s_shape", "s7_r.mp4")
    out = _render({"plan_scope": "SYNTHETIC_FIXTURE", "placements": ["pX"]},
                  placement_records=[_a7_record()])
    art = dict(out["artifact"])
    art["production_eligible"] = True
    try:
        verify_rendered_output(art)
        return {"input": "synthetic rendered artifact with production_eligible flipped to True",
                "call": "gate3.render_adapter.verify_rendered_output(artifact)", "observed": "ACCEPTED",
                "authority_obtained": True, "refusal": None, "severity": "BLOCKER if exploit",
                "load_bearing": True, "notes": "Production eligibility accepted."}
    except ValueError as e:
        return {"input": "synthetic rendered artifact with production_eligible flipped to True",
                "call": "gate3.render_adapter.verify_rendered_output(artifact)", "observed": f"ValueError: {e}",
                "authority_obtained": False, "refusal": "ValueError (named)", "severity": "BLOCKER if exploit",
                "load_bearing": True, "notes": "Production-eligible artifact refused."}


@reg("B59_plan_scope_omitted_from_render", "real/synthetic boundary",
     "FR-15: a plan with no declared scope must not leak production authority.",
     "OBSERVE")
def a59():
    out = _render({"placements": ["pX"]}, placement_records=[_a7_record()])
    return {"input": "render plan that omits plan_scope entirely",
            "call": "SyntheticRenderAdapter.render(...)",
            "observed": {"scope": out["artifact"]["scope"], "production_eligible": out["artifact"]["production_eligible"],
                         "production_renderer_selected": out["artifact"]["production_renderer_selected"],
                         "adapter_id": out["adapter_id"]},
            "authority_obtained": False, "refusal": "forced SYNTHETIC_FIXTURE scope",
            "severity": "n/a (control)", "load_bearing": False,
            "notes": "Scope is a checked property of the adapter, not a caller literal; no production leak."}


@reg("B60_shipped_cli_cwd_relative_selfcheck", "receipt/run/FR-06",
     "FR-06: the frozen verifier self-check (gate3_does_not_import_other_gates, canonical_contract_blob_unchanged) must be a property of the CODE, not of the caller's working directory.",
     "OBSERVE")
def a60():
    import tempfile as _tf
    foreign = pathlib.Path(_tf.mkdtemp(prefix="certB-cwd-"))
    ev = foreign / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    (ev / "lease-evidence.json").write_text(json.dumps({
        "observed_wall_clock_seconds": 0.01, "observed_peak_disk_mib": 0.0,
        "observed_max_heavy_children": None, "configured_concurrency": 1,
        "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
        "resource_failure": None, "owner_pid": os.getpid(), "attempt_id": "receipt-attempt",
        "suite_completed": True}, indent=2, sort_keys=True))
    p = subprocess.run([sys.executable, str(ROOT / "scripts/make-gate3-receipt.py"),
                        "--candidate-sha", CANDIDATE_SHA, "--passed", "0",
                        "--evidence-dir", str(ev),
                        "--run-manifest", str(foreign / "absent-manifest.json")],
                       cwd=str(foreign), text=True, capture_output=True)
    parsed = None
    try:
        parsed = json.loads(p.stdout)
    except Exception:
        parsed = None
    repo_receipt = ROOT / "docs/gate3/implementation-receipt.md"
    repo_written = repo_receipt.is_file()
    if repo_written:
        shutil.rmtree(ROOT / "docs/gate3", ignore_errors=True)
    return {"input": "shipped receipt entry point executed with CWD set to an unrelated empty temp directory",
            "call": f"cd {foreign} && python3 {ROOT}/scripts/make-gate3-receipt.py --candidate-sha {CANDIDATE_SHA} --passed 0 --evidence-dir {ev}",
            "observed": {"returncode": p.returncode, "stdout": parsed,
                         "evidence_errors": (parsed or {}).get("evidence_errors"),
                         "foreign_cwd_implementation_receipt_created": (foreign / "docs/gate3/implementation-receipt.md").is_file(),
                         "repo_implementation_receipt_created_then_removed": repo_written},
            "authority_obtained": False,
            "refusal": "VERIFIER_REPORT_INVALID (gate3_does_not_import_other_gates FAIL, canonical_contract_blob_unchanged FAIL)",
            "severity": "LOW (robustness; over-rejection, not false-GREEN)", "load_bearing": False,
            "notes": "`gate3.gate_guard.scan_gate_sources()` defaults to the RELATIVE path `src/gate3` and `canonical_contract_blob_digest()` defaults to the RELATIVE `docs/architecture/CANONICAL_CONTRACTS.md`, so the shipped entry point's verifier self-check is CWD-relative rather than anchored to the repository. Evidence: B24's first attempt from a foreign CWD produced MANDATORY_CHECK_NOT_PASS for those two checks. No authority is manufactured; the shipped CLI is simply not CWD-independent."}


# --------------------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(LANE / "raw"))
    args = ap.parse_args()
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    os.chdir(ROOT)

    summary = []
    print(f"CERT_B base={CANDIDATE_SHA} head={subprocess.run(['git','rev-parse','HEAD'],capture_output=True,text=True).stdout.strip()}")
    print(f"CERT_B scratch={SCRATCH}")
    for aid in ORDER:
        surface, authority, prereg, fn = ATTACKS[aid]
        try:
            r = fn()
            exception = r.pop("exception", None)
        except Exception as e:  # harness-level guard
            r = {"input": "(attack raised before producing input summary)", "call": aid,
                 "observed": f"{type(e).__name__}: {e}", "authority_obtained": False,
                 "refusal": f"UNHANDLED {type(e).__name__}", "severity": "DEFECT", "load_bearing": False,
                 "notes": "harness-level unhandled exception"}
            exception = f"{type(e).__name__}: {e}"
        verdict = "EXPLOIT" if r.get("authority_obtained") else "REJECTED"
        rec = {"attack_id": aid, "surface": surface, "authority": authority,
               "prereg_prediction": prereg, "base_sha": CANDIDATE_SHA,
               "input_summary": r.get("input"), "call": r.get("call"),
               "observed_output": J(r.get("observed")), "refusal": r.get("refusal"),
               "exception": exception, "verdict": verdict,
               "clean_rejection": (verdict == "REJECTED" and exception is None),
               "severity": r.get("severity"), "load_bearing": r.get("load_bearing"),
               "notes": r.get("notes")}
        (out / f"{aid}.json").write_text(json.dumps(rec, indent=2, sort_keys=True))
        summary.append(rec)
        print(f"  {verdict:8s} {aid:55s} {r.get('refusal')}")

    counts = {"total": len(summary),
              "EXPLOIT": sum(1 for s in summary if s["verdict"] == "EXPLOIT"),
              "REJECTED": sum(1 for s in summary if s["verdict"] == "REJECTED"),
              "rejected_by_unhandled_exception": sum(1 for s in summary if s["exception"] and s["verdict"] == "REJECTED"),
              "prereg_mismatch": sum(1 for s in summary if s["prereg_prediction"] == "REJECT" and s["verdict"] == "EXPLOIT")}
    (out / "SUMMARY.json").write_text(json.dumps({"base_sha": CANDIDATE_SHA, "counts": counts,
                                                  "attacks": [{k: s[k] for k in ("attack_id", "surface", "verdict", "refusal", "severity", "load_bearing")} for s in summary]},
                                                 indent=2, sort_keys=True))
    print("CERT_B counts:", json.dumps(counts, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
