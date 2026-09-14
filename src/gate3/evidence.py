"""Gate-3-local emission/consumption rules."""
METHOD_KINDS=("deterministic","model_scored","human_judged")
VERIFIER_PROVENANCE_FIELDS=("attestation_id","verifier_attempt_id","verifier_entry_point_id","producing_entry_point_ids","named_inputs","named_input_digest","method","configuration_digest","observations")
A10_REQUIRED_FIELDS=("subject_assertion_refs","observed_result","NOT_OBSERVED","agreement")
A10_REQUIRED_PRESENT=("independent_of_producer",)
def method_kind_of(r):return r.get("method_kind","model_scored")
def is_verifier_produced(a):
    if not isinstance(a,dict):return False
    for f in (*VERIFIER_PROVENANCE_FIELDS,*A10_REQUIRED_FIELDS):
        if not a.get(f):return False
    for f in A10_REQUIRED_PRESENT:
        if f not in a:return False
    if a["verifier_entry_point_id"] in a["producing_entry_point_ids"]:return False
    return isinstance(a["observations"],list) and bool(a["observations"])
def subject_identity(r):return r.get("refinement_id") or r.get("assertion_id")
def attestation_covers(a,r,source_content_digest):
    return bool(is_verifier_produced(a) and subject_identity(r) in a["subject_assertion_refs"] and source_content_digest and a["named_input_digest"]==source_content_digest)
def may_consume_for_binding(r):
    # FR-01: consuming a record for binding requires the same named-byte-bound authority
    # that made it binding-eligible; a self-declared MEASURED/source_* shape is not enough.
    from gate3.refinement import is_binding_eligible
    return bool(is_binding_eligible(r))
def may_consume_for_pass(r,a,*,source_content_digest=None):
    return bool(r.get("evidence_class") in ("MEASURED","MATCHED") and method_kind_of(r)=="deterministic" and r.get("replay_availability")=="replayable" and attestation_covers(a,r,source_content_digest) and a["agreement"]=="AGREE" and a["independent_of_producer"] is True)
