from dataclasses import dataclass,field
from gate3.evidence import _exact_int,is_verifier_produced,may_consume_for_pass,subject_identity
# A-prime unification (M3-OPEN-2): the exact-type evidence-reference discipline and the exact
# interval-identity predicate are imported from their single owner (`gate3.evidence`), and the
# module-level names are deliberately kept and resolved at CALL time by the wrapper below, because
# the accepted QC efficacy locks neutralize them through THIS module.
from gate3.evidence import interval_identity_matches as _interval_identity_matches
from gate3.evidence import is_evidence_ref as _is_evidence_ref
from gate3.evidence import observed_support_origin
from gate3.verify import observation_identity_errors

def _named_bytes_stream_index(att):
    """Re-measure the attestation's named container bytes.

    FX-4: `measured_stream_index`/`claimed_stream_index` are claims made by the same attestation
    that is being consumed, so a forger can make them agree with each other and with the support
    record while contradicting the named bytes (probe4 case vii). The named bytes decide the
    selected stream; an unmeasurable named input fails closed.
    """
    inputs=att.get("named_inputs")
    if not isinstance(inputs,list) or not inputs or not isinstance(inputs[0],str) or not inputs[0]:
        return None,"QC_NAMED_INPUTS_MISSING"
    from gate3.container import parse_iso_bmff_timing
    try:measured=parse_iso_bmff_timing(inputs[0])
    except (OSError,ValueError):return None,"QC_NAMED_BYTES_UNMEASURABLE"
    stream=measured.get("stream_index")
    if not _exact_int(stream):return None,"QC_NAMED_BYTES_STREAM_UNMEASURED"
    return stream,None

def _consumed_subject_identity_ok(att,record,*,digest,named_stream):
    """The consumed subject's OWN observation must record identity against the named bytes.

    MAJOR-B: stream identity is compared TYPE-AWARE. A bare ``==``/``!=`` coerces, so ``0 == 0.0``
    and ``0 == False`` are ``True`` and a record/observation carrying a float or boolean "stream"
    would be accepted as identical to the named stream. Both sides must be EXACT integers.

    W-C: the consumed subject's ENDPOINT INTERVAL is bound one step earlier, in
    ``may_consume_for_binding_origin`` (the seam that already isolated the matched single
    observation), so an observation interval that is not the consumed record's interval never
    yields an identity here in the first place.
    """
    sid=subject_identity(record)
    if not sid:return False
    matching=[o for o in (att.get("observations") or []) if isinstance(o,dict) and o.get("refinement_id")==sid]
    if len(matching)!=1:return False
    observation=matching[0]
    if observation.get("measured_source_digest")!=digest:return False
    observed_stream=observation.get("measured_stream_index");record_stream=record.get("stream_index")
    if not _exact_int(observed_stream) or not _exact_int(record_stream):return False
    if not _exact_int(named_stream):return False
    if observed_stream!=named_stream:return False
    if record_stream!=named_stream:return False
    return True

# M3-OPEN-2 / A-prime: the interval and evidence-reference disciplines are now owned by ONE
# implementation in `gate3.evidence` and are imported above.  The module-level names stay bound
# HERE because the accepted QC efficacy locks neutralize them through THIS module to prove the
# consuming seam is load-bearing; `may_consume_for_binding_origin` resolves them at call time.

def may_consume_for_binding_origin(record,attestation,*,source_content_digest):
    """The consumed item's own RECOMPUTED evidence identity, or None when it is not identified.

    THIN DELEGATION (owner-approved A-prime plan, Task 3 Step 3).  The single binding implementation
    lives in :func:`gate3.evidence.observed_support_origin`; this public QC seam keeps its name,
    signature and semantics, and passes the two module-level seam predicates through so the accepted
    QC efficacy locks (which neutralize ``gate3.qc._is_evidence_ref`` /
    ``gate3.qc._interval_identity_matches`` to prove this seam is load-bearing) still govern it.

    Every accepted property is unchanged: the record must be bound to the same resolved bytes this
    report consumes; the identity returned is RECOMPUTED from the record's own evidence projection
    (a self-declared ``evidence_digest`` is a *check*, never an assertion, Spec §15.5/§15.6); the
    declared reference must **BE** that identity, not merely look like a 64-character digest (M3-R2);
    the matched observation's endpoint interval must **BE** the consumed REFINEMENT record's interval
    (W-C, ADJ-3 §5); and the record's subject key, evidence-class admission and byte-authority
    predicate are applied by the shared implementation.  There is no second divergent copy of the
    interval or evidence-reference logic in this module.
    """
    return observed_support_origin(record,attestation,source_content_digest=source_content_digest,
                                   is_evidence_reference=_is_evidence_ref,
                                   interval_identity=_interval_identity_matches)

@dataclass(frozen=True)
class QCReport:
    report_id:str;artifact_id:str;qc_scope:str;checks:list=field(default_factory=list);supporting_evidence_refs:list=field(default_factory=list);verifier_attestation:dict|None=None;verifier_attestation_ref:str|None=None;support_records:dict=field(default_factory=dict);source_content_digest:str|None=None
    def __post_init__(self):
        if self.qc_scope not in ("technical","editorial"):raise ValueError("bad qc_scope")
        for c in self.checks:
            if c.get("result") not in ("PASS","FAIL","NOT_RUN"):raise ValueError("bad result")
            if c.get("evidence_class") not in ("MEASURED","MATCHED","VISUALLY_OBSERVED","AUDIO_OBSERVED","EDITORIAL_INFERENCE"):raise ValueError("bad evidence class")
            if self.qc_scope=="technical" and c.get("evidence_class")!="MEASURED":raise ValueError("technical qc must measured")
        if is_verifier_produced(self.verifier_attestation):object.__setattr__(self,"verifier_attestation_ref",self.verifier_attestation["attestation_id"])
    def _consumed_digest(self):
        """The digest every consumed support item must be admissible under.

        R-02.b: the explicit source_content_digest wins, else the attestation's named_input_digest;
        an explicit digest that CONTRADICTS the attestation is itself blocking.
        """
        att=self.verifier_attestation
        named=att.get("named_input_digest") if isinstance(att,dict) else None
        if self.source_content_digest is not None and named is not None and self.source_content_digest!=named:
            return None,"QC_SOURCE_DIGEST_CONTRADICTS_ATTESTATION"
        if self.source_content_digest is not None:return self.source_content_digest,None
        return named,None
    @property
    def status(self):
        if self.qc_scope=="editorial":return "BLOCKED"
        if not self.checks:return "DRAFT"
        if not all(c.get("result")=="PASS" for c in self.checks):return "REVISE"
        if not is_verifier_produced(self.verifier_attestation):return "BLOCKED"
        if self.verifier_attestation["agreement"]!="AGREE" or self.verifier_attestation["independent_of_producer"] is not True:return "BLOCKED"
        # FR-14: EVERY deterministic support item consumed for a technical PASS must be independently
        # admissibly verified. The previous set-intersection test let one covered subject carry
        # unlimited unverified supports, so it is REPLACED (never kept as a fallback).
        # FX-4: the attestation is load-bearing evidence for the WHOLE report, so a summary
        # `agreement == "AGREE"` label may not ride on any observation that records its own identity
        # failure -- consumed or not -- and the named bytes (not the attestation's own claim) decide
        # the selected stream. The per-item loop then re-measures each consumed subject against
        # those bytes.
        refs=list(self.supporting_evidence_refs)
        if not refs:return "BLOCKED"
        digest,err=self._consumed_digest()
        if err is not None or digest is None:return "BLOCKED"
        if observation_identity_errors(self.verifier_attestation):return "BLOCKED"
        named_stream,stream_err=_named_bytes_stream_index(self.verifier_attestation)
        if stream_err is not None:return "BLOCKED"
        # FR-14 / Spec §13.2: the consumed set is CLOSED and ENUMERATED, and EVERY load-bearing
        # item is admitted under its own domain-specific protocol.  Coverage is per-subject AND
        # per-evidence: a shared subject key is not shared coverage (the ADJ-1 laundering vector).
        admitted_evidence=set()
        for ref in refs:
            record=self.support_records.get(ref)
            if not isinstance(record,dict):return "BLOCKED"
            origin=may_consume_for_binding_origin(record,self.verifier_attestation,
                                                 source_content_digest=digest)
            if origin is None:return "BLOCKED"
            # BLOCKER-4/G-C: the per-item predicate also enforces the record's OWN
            # `source_content_digest` against this resolved `digest` and, for MEASURED support,
            # the record's own re-measurable byte authority (FR-01). Neither the origin identity
            # above nor the observation-side identity check below is a substitute: they validate
            # the record's identity and the attestation's claim about the subject, never the byte
            # source the consumed record itself was derived from.
            if not may_consume_for_pass(record,self.verifier_attestation,source_content_digest=digest):return "BLOCKED"
            if not _consumed_subject_identity_ok(self.verifier_attestation,record,digest=digest,named_stream=named_stream):return "BLOCKED"
            identity=origin
            if identity in admitted_evidence:return "BLOCKED"
            admitted_evidence.add(identity)
        # M3-R1: the verifier attestation is load-bearing evidence for the WHOLE report, so its own
        # declared evidence identity must survive an INDEPENDENT recomputation through the
        # sanctioned primitive.  A self-consistent shape (or a forged '0'*64 value) is not
        # evidence identity: missing/malformed/mismatched -> fail closed (ADJ-3 §M3-R1).
        #
        # PLACEMENT IS LOAD-BEARING.  This gate sits on the PASS path only -- after every existing
        # gate above -- so DRAFT / REVISE / BLOCKED outcomes reached earlier are unchanged and a
        # non-PASS report is never relabelled BLOCKED by the digest check.
        #
        # EXCEPTION-SAFE, FAIL CLOSED.  A record whose evidence identity cannot be INDEPENDENTLY
        # RECOMPUTED is not evidence, so it is REFUSED CLOSED here rather than raising: the
        # recomputation runs over an ATTACKER-CONTROLLED projection, and
        # `authority.assert_evidence_digest` is not total on adversarial input (it reaches
        # `authority.canonical_json`, which refuses NaN/Infinity with ValueError and cannot
        # serialize bytes/sets/arbitrary objects with TypeError).  `status` is a property whose
        # contract is a status string, so an uncomputable identity must normalize to BLOCKED
        # exactly as the named-byte measurement path already does (FM-F1).  This is the same
        # contract, not a weakening: a raising gate would leak a traceback in place of a named
        # refusal, and an uncaught raise is not a fail-closed refusal.
        from gate3 import authority
        try:
            verdict=authority.assert_evidence_digest(authority.RECORD_KIND_ATTESTATION,
                                                     self.verifier_attestation)
        except Exception:
            return "BLOCKED"
        # `type(verdict) is str` (not `isinstance`) is deliberate: a `str` subclass could otherwise
        # be handed back by the primitive's declared value and lie its way past `!=`.
        if authority.is_refusal(verdict) or type(verdict) is not str or not verdict:return "BLOCKED"
        return "PASS"
    def to_record(self):
        # A.9 does not declare support_records/source_content_digest (R-09.a): they are status
        # derivation inputs only and must NOT be persisted into the record.
        r={"report_id":self.report_id,"artifact_id":self.artifact_id,"qc_scope":self.qc_scope,"edit_qc_status":self.status,"checks":[dict(c) for c in self.checks],"supporting_evidence_refs":list(self.supporting_evidence_refs)}
        if self.verifier_attestation_ref:r["verifier_attestation_ref"]=self.verifier_attestation_ref
        return r
def bare_pass_is_insufficient(r):return r.get("edit_qc_status")=="PASS" and not (r.get("qc_scope") and r.get("supporting_evidence_refs"))
