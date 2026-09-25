from dataclasses import dataclass,field
from gate3.evidence import _exact_int,is_verifier_produced,may_consume_for_pass,subject_identity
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

def _interval_identity_matches(observation,record):
    """The observation's ENDPOINT INTERVAL must BE the consumed record's interval.

    ``gate3.verify._re_derive`` records these four fields VERBATIM from the subject refinement, so
    in the honest producer the observation interval IS the consumed record's interval.  Nothing
    re-checked that equality after persistence, so a case-B forger could mutate the observation's
    interval to a DIFFERENT-BUT-VALID presentation PTS member and correctly recompute the
    attestation ``evidence_digest``: ``endpoints_are_pts_members`` stays ``True``, every other
    binding is untouched, and an attestation that observed evidence over ``(40,80)`` was accepted
    while the report consumed a record asserting ``(0,120)`` (ADJ-3 §5: a rehashed mutation that
    breaks endpoint identity must still fail).  The consumed record is ALREADY passed in
    ``support_records`` and the matched observation is ALREADY isolated by the caller, so its own
    interval is available here and no new input and no second observation lookup is required.

    Identity is compared EXACTLY as ``_re_derive`` derives it, with no coercion:

    * ``time_domain``: both sides must be EXACT ``str`` and equal (a ``str`` subclass whose ``__eq__``
      lies is not the record's domain);
    * ``start_ticks`` / ``end_ticks``: both sides must be EXACT ``int`` and equal (``False == 0``,
      ``120.0 == 120`` and an ``int`` subclass with a lying ``__eq__`` all coerce/match under a bare
      ``==``);
    * ``end_is_stream_tail``: the observation must carry a real ``bool`` equal to
      ``bool(record.get("end_is_stream_tail"))`` -- the exact expression ``_re_derive`` uses -- so an
      honest non-tail record that OMITS the key still matches an observation carrying ``False``.

    Applied to the REFINEMENT kind only: a MATCHED support record's authority comes from
    ``matched_support_authority`` and it carries no byte-bound interval, so requiring an interval
    equality there would be a FALSE REFUSAL of an honest MATCHED path.
    """
    domain=observation.get("time_domain");record_domain=record.get("time_domain")
    if type(domain) is not str or type(record_domain) is not str:return False
    if domain!=record_domain:return False
    start=observation.get("start_ticks");record_start=record.get("start_ticks")
    if type(start) is not int or type(record_start) is not int:return False
    if start!=record_start:return False
    end=observation.get("end_ticks");record_end=record.get("end_ticks")
    if type(end) is not int or type(record_end) is not int:return False
    if end!=record_end:return False
    tail=observation.get("end_is_stream_tail")
    if not isinstance(tail,bool):return False
    return tail==bool(record.get("end_is_stream_tail"))

_LOWER_HEX=set("0123456789abcdef")

def _is_evidence_ref(value):
    """M3-R2 shape AND type discipline for ``observed_evidence_ref``.

    The declared reference must be an exact ``str`` of exactly 64 LOWERCASE-hex characters.  Three
    separate fail-opens are closed here, each of which the shape-only ``isinstance``/``len`` filter
    admitted:

    * ``type(value) is str`` never consults a caller-supplied dunder, so a ``str`` SUBCLASS that
      overrides ``__len__`` (reporting 64 for a short string) cannot satisfy the length check and
      one that overrides ``__eq__``/``__ne__`` cannot lie its way past the equality in the caller;
    * the length is read from the EXACT type, not from a subclass's ``__len__``; and
    * the 64 characters must be the lowercase-hex alphabet, so ``"z"*64`` / ``"A"*64`` are not
      evidence identities -- an arbitrary 64-character value is not provenance.
    """
    return type(value) is str and len(value)==64 and set(value)<=_LOWER_HEX

def may_consume_for_binding_origin(record,attestation,*,source_content_digest):
    """The consumed item's own RECOMPUTED evidence identity, or None when it is not identified.

    A support item that cannot name its own evidence cannot be consumed for a technical PASS: the
    subject key is not an evidence identity (Spec §13.2 item 3).  This is the CONSUMING SEAM for
    Task 10's ``observed_evidence_ref`` interface, so five properties are required beyond the
    item's shape:

    * the record must be bound to the same resolved bytes this report consumes
      (``source_content_digest``), so the identity returned is an identity OF that byte source;
    * the attestation must actually RECORD the evidence it observed for this item's subject -- an
      observation bound to the subject whose ``observed_evidence_ref`` is a 64-character
      LOWERCASE-HEX evidence identity of EXACT type ``str``.  An observation that names no
      evidence never supports consuming the item;
    * the identity returned is RECOMPUTED from the record's own evidence projection.  A
      self-declared ``evidence_digest`` is a *check*, never an assertion (Spec §15.5): if it is
      present it must equal the recomputation, otherwise the record is not evidence-identified
      (§15.6).  Trusting the declaration would let a forger hand two copies of ONE evidence two
      different identities and defeat the per-evidence coverage set outright; and
    * M3-R2: that declared reference must **BE** the consumed evidence identity -- it must EQUAL
      the recomputation, not merely look like a digest.  Without this equality an attestation may
      claim it observed evidence A while the report consumes evidence B for the same subject.  An
      arbitrary 64-character value is not evidence provenance (owner/coordinator ADJ-3, M3-R2); and
    * W-C: the matched observation's ENDPOINT INTERVAL must **BE** the consumed record's interval.
      ``verify._re_derive`` records ``time_domain``/``start_ticks``/``end_ticks``/
      ``end_is_stream_tail`` VERBATIM from the subject, but nothing re-checked that equality after
      persistence, so a case-B forger could record a DIFFERENT-BUT-VALID PTS member interval,
      recompute the attestation digest, and still have the report consume this record (ADJ-3 §5).
      The record's own interval is already available here, so no new input is needed.  The check is
      REFINEMENT-only: a MATCHED support record carries no byte-bound interval and is exempt.
    """
    if not isinstance(record,dict):return None
    from gate3 import authority
    from gate3.evidence import subject_identity
    if record.get("source_content_digest")!=source_content_digest:return None
    sid=subject_identity(record)
    if not sid:return None
    observations=attestation.get("observations") if isinstance(attestation,dict) else None
    if not isinstance(observations,list):return None
    observed=[o for o in observations
              if isinstance(o,dict) and o.get("refinement_id")==sid
              and _is_evidence_ref(o.get("observed_evidence_ref"))]
    if len(observed)!=1:return None
    kind=(authority.RECORD_KIND_MATCHED
          if record.get("evidence_class")=="MATCHED"
          else authority.RECORD_KIND_REFINEMENT)
    # W-C: reuse the SINGLE observation match isolated above -- no second lookup.  An observation
    # whose endpoint interval is not the consumed record's interval is not identified with the
    # evidence this report consumes, so it takes the existing not-identified contract (None).
    if record.get("evidence_class")!="MATCHED":
        if not _interval_identity_matches(observed[0],record):return None
    try:identity=authority.evidence_digest(kind,record)
    except Exception:return None
    if not identity:return None
    # M3-R2: the declared reference must BE the identity of the record this report CONSUMES, not
    # merely a 64-character string.  The kind-specific identity is the ONLY accepted one: no
    # "either kind" fallback, which would re-open the binding.  (Residual: a MATCHED support record
    # that declares no `evidence_digest` is refused, because `verify._evidence_ref` then falls back
    # to the REFINEMENT-kind digest; no in-repo producer emits MATCHED support into QC today.)
    if observed[0]["observed_evidence_ref"]!=identity:return None
    declared=record.get("evidence_digest")
    if declared is not None and declared!=identity:return None
    return identity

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
