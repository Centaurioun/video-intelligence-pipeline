"""Deterministic source-native refinement. Only Gate-3 C2 outputs can bind."""
from __future__ import annotations
import hashlib
from gate3.pts import PtsTable
from gate3.temporal import PRECISION_TOKENS, classify_vfr, detect_discontinuity

BINDING_DOMAINS=("source_pts","source_frame")
A3_PRECISION_FOR_DOMAIN={"source_pts":"source-pts","source_frame":"source-frame"}
TAIL_DERIVATION="pts_start_tick->duration_ts_tail_end"
PTS_DERIVATION="pts_start_tick->pts_end_tick"

def recompute_tail(table:PtsTable,end:int,*,source_content_digest:str|None,stream_index:int,container_path:str|None):
    if not container_path:
        return False,{"blocked":"TAIL_REQUIRES_MEASURED_CONTAINER"}
    from gate3.container import parse_iso_bmff_timing
    from gate3.temporal import tail_end
    try: measured=parse_iso_bmff_timing(container_path)
    except (OSError,ValueError) as exc:
        return False,{"blocked":"TAIL_CONTAINER_UNMEASURABLE","detail":str(exc)}
    md=measured.get("source_bytes_sha256")
    if not source_content_digest or md!=source_content_digest:
        return False,{"blocked":"TAIL_MEASUREMENT_SOURCE_DIGEST_MISMATCH","declared":source_content_digest,"measured":md}
    if measured.get("stream_index")!=stream_index:
        return False,{"blocked":"TAIL_STREAM_INDEX_MISMATCH","declared":stream_index,"measured":measured.get("stream_index")}
    facts={k:measured.get(k) for k in ("nb_frames","duration_ts","duration_consistency")}
    if facts["nb_frames"] is None or facts["duration_ts"] is None:
        return False,{"blocked":"TAIL_MEASUREMENT_MISSING_CONTAINER_FACTS"}
    try: computed=tail_end(table,container_facts=facts)
    except ValueError as exc: return False,{"blocked":"TAIL_FACTS_INCONSISTENT","detail":str(exc)}
    if not computed.binding_eligible:
        return False,{"blocked":"TAIL_NOT_BINDING_ELIGIBLE","extent_state":computed.extent_state}
    if computed.end_ticks!=end:
        return False,{"blocked":"TAIL_RECOMPUTED_END_DIFFERS","requested":end,"recomputed":computed.end_ticks}
    return True,{"derivation":computed.derivation,"extent_state":computed.extent_state,"measured_source_digest":md}

def refine(table:PtsTable,requested:tuple[int,int],*,attempt_id:str,tool_identity:dict,time_domain:str,precision:str,
           retain_enumeration:bool=True,source_revision_id:str,source_content_digest:str,stream_index:int,
           declared_rate=None,container_path:str|None=None)->dict:
    start,end=requested
    if time_domain not in BINDING_DOMAINS:return {"blocked":"UNSUPPORTED_BINDING_DOMAIN","time_domain":time_domain}
    if not isinstance(stream_index,int) or isinstance(stream_index,bool) or stream_index<0:return {"blocked":"STREAM_INDEX_NOT_A_NON_NEGATIVE_INTEGER"}
    if not isinstance(tool_identity,dict) or not tool_identity:return {"blocked":"TOOL_IDENTITY_REQUIRED"}
    if precision not in PRECISION_TOKENS:return {"blocked":"UNRECOGNISED_PRECISION"}
    if precision!=A3_PRECISION_FOR_DOMAIN[time_domain]:return {"blocked":"PRECISION_NOT_ADMITTED_FOR_DOMAIN"}
    if end<=start:return {"blocked":"DEGENERATE_INTERVAL"}
    if not table.is_boundary_member(start):return {"blocked":"ENDPOINT_NOT_A_PTS_MEMBER"}
    end_tail=False
    if not table.is_boundary_member(end):
        ok,detail=recompute_tail(table,end,source_content_digest=source_content_digest,stream_index=stream_index,container_path=container_path)
        if not ok:return detail
        end_tail=True
    if detect_discontinuity(table,start,end):return {"blocked":"DISCONTINUITY_SPANNED"}
    vfr,p,basis,deviation=classify_vfr(table,declared_rate)
    digest=hashlib.sha256(f"{attempt_id}:{source_revision_id}:{stream_index}:{start}:{end}:{time_domain}".encode()).hexdigest()
    return {"refinement_id":f"ref_{digest[:16]}","attempt_id":attempt_id,"source_revision_id":source_revision_id,
            "source_content_digest":source_content_digest,"stream_index":stream_index,"evidence_class":"MEASURED",
            "time_domain":time_domain,"precision":precision,"start_ticks":start,"end_ticks":end,"endpoint_semantics":"half_open",
            "end_is_stream_tail":end_tail,"time_base":{"num":table.time_base.num,"den":table.time_base.den},
            "method":{"tool":tool_identity,"derivation":TAIL_DERIVATION if end_tail else PTS_DERIVATION,"retained_enumeration":bool(retain_enumeration)},
            "validation_results":[{"check":"T7_vfr_classification","vfr":vfr,"measured_reference_period":f"{p.numerator}/{p.denominator}" if p else None,"governing_basis":basis,"declared_rate_deviation":deviation}],
            "method_kind":"deterministic","replay_availability":"replayable",
            "frame_ordinal_basis":{"ordering":"presentation","dedupe_policy":"RETENTION"} if time_domain=="source_frame" else None,
            "produced_by_gate3_refinement_attempt":True}

def is_binding_eligible(record:dict)->bool:
    if not record.get("produced_by_gate3_refinement_attempt") or record.get("evidence_class")!="MEASURED" or record.get("time_domain") not in BINDING_DOMAINS:return False
    if record.get("end_is_stream_tail") and record.get("method",{}).get("derivation")!=TAIL_DERIVATION:return False
    if record.get("time_domain")=="source_frame" and not record.get("method",{}).get("retained_enumeration"):return False
    return True
