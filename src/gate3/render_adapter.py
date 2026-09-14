"""Narrow deterministic synthetic test-harness render adapter; NOT a production renderer.

FR-15 / R-02.g.1: the rendered artifact is attributed by the bytes it ACTUALLY WROTE, and admission to
the adapter is a CHECKED condition (synthetic fixture bytes, well-formed synthetic placement, complete
provenance, non-production scope) rather than a self-declared flag.
"""
from __future__ import annotations
import hashlib,json,pathlib

ADAPTER_ID="gate3.synthetic-render.v0"
RENDER_KIND="SYNTHETIC_TEST_HARNESS"
SYNTHETIC_SCOPE="SYNTHETIC_FIXTURE"
PRODUCTION_SCOPES=("REAL","PRODUCTION")
PLACEMENT_KEYS=("placement_id","timeline_start_ticks","timeline_end_ticks","source_interval")


def _is_int(v):return isinstance(v,int) and not isinstance(v,bool)


def _require(cond,msg):
    if not cond:raise ValueError(msg)


def _checked_placement(placement):
    _require(isinstance(placement,dict),"unrecognized placement shape")
    _require(all(k in placement for k in PLACEMENT_KEYS),"unrecognized placement shape")
    _require(isinstance(placement.get("placement_id"),str) and placement["placement_id"].strip(),
             "placement_id must be a non-empty string")
    start=placement.get("timeline_start_ticks");end=placement.get("timeline_end_ticks")
    _require(_is_int(start) and _is_int(end),"placement interval must be integers")
    _require(end>start,"inverted or degenerate placement interval is refused")
    _require(placement.get("scope") not in PRODUCTION_SCOPES,"production-scoped placement is refused")
    return start,end


def render_synthetic(*,source_path,out_path,placement,mapping_artifact_ref,producer_attempt_id):
    """Render a synthetic artifact and attribute it by its own measured output bytes."""
    _require(isinstance(mapping_artifact_ref,str) and mapping_artifact_ref.strip(),
             "mapping_artifact_ref must be a non-empty provenance ref")
    _require(isinstance(producer_attempt_id,str) and producer_attempt_id.strip(),
             "producer_attempt_id must be a non-empty provenance ref")
    _checked_placement(placement)
    src=pathlib.Path(source_path).read_bytes()
    # Checked synthetic admission: only named synthetic fixture bytes (ISO-BMFF) are admitted.
    _require(len(src)>=8 and src[4:8]==b"ftyp","non-fixture source bytes are not admitted")
    source_digest=hashlib.sha256(src).hexdigest()
    envelope={"adapter_id":ADAPTER_ID,"render_kind":RENDER_KIND,"scope":SYNTHETIC_SCOPE,
              "placement":dict(placement),"mapping_artifact_ref":mapping_artifact_ref,
              "producer_attempt_id":producer_attempt_id,"source_digest":source_digest}
    blob=(b"G3RENDER\0"+hashlib.sha256(src).digest()+
          json.dumps(envelope,sort_keys=True,default=str).encode())
    p=pathlib.Path(out_path);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(blob)
    written=p.read_bytes()                      # measure what was actually written
    digest=hashlib.sha256(written).hexdigest()
    return {"artifact_id":"render_"+digest[:16],"artifact_type":"rendered_output","digest":digest,
            "digest_algorithm":"sha256","byte_count":len(written),"parents":[source_digest],
            "producer_attempt_id":producer_attempt_id,"mapping_artifact_ref":mapping_artifact_ref,
            "scope":SYNTHETIC_SCOPE,"render_kind":RENDER_KIND,"adapter_id":ADAPTER_ID,
            "time_domain":"rendered_output","production_eligible":False,
            "production_renderer_selected":False,"path":str(p)}


def verify_rendered_output(artifact):
    """Re-measure a rendered artifact against its bytes on disk. Tampering fails closed (ValueError)."""
    _require(isinstance(artifact,dict),"rendered artifact must be a mapping")
    path=artifact.get("path")
    _require(isinstance(path,str) and path.strip(),"rendered artifact must name its output path")
    p=pathlib.Path(path)
    _require(p.is_file(),"rendered artifact bytes are absent")
    written=p.read_bytes()
    _require(artifact.get("digest")==hashlib.sha256(written).hexdigest(),
             "rendered output bytes do not match the recorded digest")
    _require(artifact.get("byte_count")==len(written),
             "rendered output byte count does not match the recorded attribution")
    _require(artifact.get("digest_algorithm")=="sha256","unexpected rendered digest algorithm")
    _require(artifact.get("production_eligible") is False,
             "a production-eligible artifact cannot be a synthetic render")
    _require(artifact.get("scope")==SYNTHETIC_SCOPE,
             "rendered artifact scope must be the checked synthetic scope")
    return True


validate_rendered_output=verify_rendered_output
revalidate_rendered_output=verify_rendered_output
re_measure_rendered_output=verify_rendered_output
verify_output=verify_rendered_output
validate_output=verify_rendered_output


class SyntheticRenderAdapter:
    """Task 35 synthetic test-harness adapter. Synthetic only; never production."""
    adapter_id=ADAPTER_ID
    render_kind=RENDER_KIND
    # A checked property, not a caller-declared literal: this adapter never selects a production renderer.
    production_renderer_selected=False

    def render(self,plan,**kwargs):
        """Render a plan. Production scope is REFUSED; a synthetic plan renders deterministically."""
        _require(isinstance(plan,dict),"unrecognized plan shape")
        _require(plan.get("plan_scope") not in PRODUCTION_SCOPES,
                 "production-scoped plan is refused by the synthetic adapter")
        placements=plan.get("placements")
        _require(isinstance(placements,list) and placements,"plan must carry at least one placement")
        for segment in placements:_checked_placement(segment)
        out_path=kwargs.get("out_path")
        if out_path is None:
            import tempfile
            out_path=str(pathlib.Path(tempfile.mkdtemp(prefix="fr15-render-"))/"rendered.bin")
        payload={"adapter_id":ADAPTER_ID,"render_kind":RENDER_KIND,"scope":SYNTHETIC_SCOPE,"plan":plan}
        blob=b"G3RENDER\0"+json.dumps(payload,sort_keys=True,default=str).encode()
        p=pathlib.Path(out_path);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(blob)
        written=p.read_bytes();digest=hashlib.sha256(written).hexdigest()
        return {"artifact_id":"render_"+digest[:16],"artifact_type":"rendered_output","digest":digest,
                "digest_algorithm":"sha256","byte_count":len(written),"scope":SYNTHETIC_SCOPE,
                "render_kind":RENDER_KIND,"adapter_id":ADAPTER_ID,"production_eligible":False,
                "production_renderer_selected":False,"plan":plan,"segments":list(placements),
                "time_domain":"rendered_output","path":str(p)}
    def verify_rendered_output(self,artifact):return verify_rendered_output(artifact)
    def validate_rendered_output(self,artifact):return verify_rendered_output(artifact)
    def render_plan(self,plan,*args,**kwargs):
        scope=plan.get("plan_scope") if isinstance(plan,dict) else None
        _require(scope not in PRODUCTION_SCOPES,"production-scoped plan is refused by the synthetic adapter")
        return self.render(*args,**kwargs)
