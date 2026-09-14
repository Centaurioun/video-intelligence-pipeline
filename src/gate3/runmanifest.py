"""Gate-3 Appendix A.12 run-manifest producer."""
from __future__ import annotations
import json,pathlib
def build_run_manifest(*,run_id,attempt_id,idempotency_key,input_revision_refs,policy_decision_refs,profile_config_digests,tool_runtime_observations,output_artifact_digests,failures,resource_evidence_ref,out_dir=None,declared_determinism_scope="deterministic-source-native",not_observed=("real-media execution","provider inference","model execution","protected-media processing","real editorial decisions")):
    m={"run_id":run_id,"attempt_id":attempt_id,"idempotency_key":idempotency_key,"input_revision_refs":list(input_revision_refs),"policy_decision_refs":list(policy_decision_refs),"profile_config_digests":list(profile_config_digests),"tool_runtime_observations":dict(tool_runtime_observations),"output_artifact_digests":list(output_artifact_digests),"failures":list(failures),"resource_evidence_ref":resource_evidence_ref,"declared_determinism_scope":declared_determinism_scope,"NOT_OBSERVED":list(not_observed)}
    if out_dir:
        d=pathlib.Path(out_dir);d.mkdir(parents=True,exist_ok=True);(d/"run-manifest.json").write_text(json.dumps(m,indent=2,sort_keys=True))
    return m
