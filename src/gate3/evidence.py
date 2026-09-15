"""Gate-3-local emission/consumption rules."""
METHOD_KINDS=("deterministic","model_scored","human_judged")
VERIFIER_PROVENANCE_FIELDS=("attestation_id","verifier_attempt_id","verifier_entry_point_id","producing_entry_point_ids","named_inputs","named_input_digest","method","configuration_digest","observations")
A10_REQUIRED_FIELDS=("subject_assertion_refs","observed_result","NOT_OBSERVED","agreement")
A10_REQUIRED_PRESENT=("independent_of_producer",)
def method_kind_of(r):return r.get("method_kind","model_scored")
def _named_inputs_digest_ok(a):
    """A forged named_input_digest must not be accepted: re-hash the named input bytes."""
    import hashlib,pathlib
    digest=a.get("named_input_digest");inputs=a.get("named_inputs")
    if not isinstance(inputs,list) or not inputs or not isinstance(digest,str) or not digest:return False
    for rel in inputs:
        if not isinstance(rel,str):return False
        p=pathlib.Path(rel)
        if not p.is_file():return False
        if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:return False
    return True

def is_verifier_produced(a):
    if not isinstance(a,dict):return False
    for f in (*VERIFIER_PROVENANCE_FIELDS,*A10_REQUIRED_FIELDS):
        if not a.get(f):return False
    for f in A10_REQUIRED_PRESENT:
        if f not in a:return False
    # A.10 normatively names a single tool_and_runtime_identity object (FR-06).
    tri=a.get("tool_and_runtime_identity")
    if not isinstance(tri,dict) or not tri:return False
    if a["verifier_entry_point_id"] in a["producing_entry_point_ids"]:return False
    if not _named_inputs_digest_ok(a):return False
    return isinstance(a["observations"],list) and bool(a["observations"])
def subject_identity(r):return r.get("refinement_id") or r.get("assertion_id")
def attestation_covers(a,r,source_content_digest):
    return bool(is_verifier_produced(a) and subject_identity(r) in a["subject_assertion_refs"] and source_content_digest and a["named_input_digest"]==source_content_digest)
def may_consume_for_binding(r):
    # FR-01 + the FX-2 owner ruling: consuming a record for binding requires the *authoritative*
    # predicate, which re-measures the named source bytes (or the persisted byte-bound measurement
    # artifact) the C2 entry names. A self-declared MEASURED/source_* shape — even one carrying a
    # self-consistent C2 entry — is not enough, and `is_structurally_eligible` must never be
    # substituted here.
    from gate3.refinement import is_binding_eligible
    return bool(is_binding_eligible(r))
def _observation_for(a,r):
    sid=subject_identity(r)
    for o in a.get("observations") or []:
        if isinstance(o,dict) and o.get("refinement_id")==sid:return o
    return None

def _stream_binding_ok(a,r):
    """A subject's stream must match the stream the verifier actually measured (FR-06)."""
    o=_observation_for(a,r)
    if o is None:return False
    if o.get("measured_stream_index")!=r.get("stream_index"):return False
    return True

def may_consume_for_pass(r,a,*,source_content_digest=None):
    return bool(r.get("evidence_class") in ("MEASURED","MATCHED") and method_kind_of(r)=="deterministic" and r.get("replay_availability")=="replayable" and attestation_covers(a,r,source_content_digest) and a["agreement"]=="AGREE" and a["independent_of_producer"] is True and _stream_binding_ok(a,r))
