"""Narrow deterministic synthetic test-harness render adapter; not a production renderer."""
import hashlib,pathlib,json
def render_synthetic(*,source_path,out_path,placement,mapping_artifact_ref,producer_attempt_id):
    src=pathlib.Path(source_path).read_bytes();meta=json.dumps({"placement":placement,"mapping_artifact_ref":mapping_artifact_ref,"producer_attempt_id":producer_attempt_id},sort_keys=True,default=str).encode();blob=b"G3RENDER\0"+hashlib.sha256(src).digest()+meta
    p=pathlib.Path(out_path);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(blob)
    return {"artifact_id":"render_"+hashlib.sha256(blob).hexdigest()[:16],"artifact_type":"synthetic_render","digest":hashlib.sha256(blob).hexdigest(),"parents":[hashlib.sha256(src).hexdigest()],"producer_attempt_id":producer_attempt_id,"mapping_artifact_ref":mapping_artifact_ref,"time_domain":"rendered_output","production_eligible":False,"path":str(p)}
