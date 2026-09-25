"""Gate-3-local emission/consumption rules."""
METHOD_KINDS=("deterministic","model_scored","human_judged")
VERIFIER_PROVENANCE_FIELDS=("attestation_id","verifier_attempt_id","verifier_entry_point_id","producing_entry_point_ids","named_inputs","named_input_digest","method","configuration_digest","observations")
A10_REQUIRED_FIELDS=("subject_assertion_refs","observed_result","NOT_OBSERVED","agreement")
A10_REQUIRED_PRESENT=("independent_of_producer",)
MATCH_EVIDENCE_REQUIRED_FIELDS=("match_relation_ref","mapping_artifact_ref",
                                "mapping_evidence_digest","subjects","relation")

def _resolve(record,*,kind,ref,origin_resolver):
    """Resolve one declared origin through a PLAIN mapping. Never calls a caller method.

    ``origin_resolver`` must be an actual mapping (``dict`` user code, or any
    ``collections.abc.Mapping``).  The plan's ``hasattr(origin_resolver,"get")`` form would call a
    ``.get`` method on any caller-supplied OBJECT; the hard constraint is that this protocol never
    invokes a caller method, so an arbitrary object -- even one exposing ``get`` -- fails closed.
    """
    from collections.abc import Mapping
    if not isinstance(ref,str) or not ref.strip():return None
    if not isinstance(origin_resolver,Mapping):return None
    return origin_resolver.get((kind,ref))

def matched_support_authority(record,*,origin_resolver,admitted_mapping_digests):
    """R-9 / Spec §10: a MATCHED support item needs subject evidence AND a match artifact.

    A byte-bound MEASURED/C2 record does NOT become authoritative MATCHED evidence because its
    ``evidence_class`` says MATCHED.  The match itself must be attributable.
    """
    from gate3.authority import (Admission,ORIGIN_MATCH_RELATION,ORIGIN_NAMED_BYTES,
                                 R_EVIDENCE_NOT_OBSERVED,R_ORIGIN_NOT_PRESENT,
                                 R_ORIGIN_RESOLUTION_FAILED,refuse)
    for field in MATCH_EVIDENCE_REQUIRED_FIELDS:
        if not record.get(field):return Admission(False,None,None,refuse(R_ORIGIN_NOT_PRESENT,detail=field))
    subjects=record.get("subjects")
    if not isinstance(subjects,(list,tuple)) or len(subjects)<2:
        return Admission(False,None,None,refuse(R_EVIDENCE_NOT_OBSERVED,detail="subjects"))
    origins=record.get("subject_origins")
    if not isinstance(origins,(list,tuple)) or len(origins)<2:
        return Admission(False,None,None,refuse(R_EVIDENCE_NOT_OBSERVED,detail="subject_origins"))
    for declared in origins:
        if not isinstance(declared,dict):return Admission(False,None,None,refuse(R_ORIGIN_NOT_PRESENT,detail="subject_origin"))
        if declared.get("kind")!=ORIGIN_NAMED_BYTES:return Admission(False,None,None,refuse(R_ORIGIN_NOT_PRESENT,detail="subject_origin_kind"))
        if _resolve(record,kind=ORIGIN_NAMED_BYTES,ref=declared.get("ref"),origin_resolver=origin_resolver) is None:
            return Admission(False,None,None,refuse(R_ORIGIN_RESOLUTION_FAILED,detail=declared.get("ref")))
    declared_match=record.get("origin")
    if not isinstance(declared_match,dict) or declared_match.get("kind")!=ORIGIN_MATCH_RELATION:
        return Admission(False,None,None,refuse(R_ORIGIN_NOT_PRESENT,detail="match_relation"))
    match_digest=_resolve(record,kind=ORIGIN_MATCH_RELATION,ref=declared_match.get("ref"),origin_resolver=origin_resolver)
    if not isinstance(match_digest,str) or not match_digest:
        return Admission(False,None,None,refuse(R_ORIGIN_RESOLUTION_FAILED,detail=declared_match.get("ref")))
    mapping_digest=record.get("mapping_evidence_digest")
    if not isinstance(admitted_mapping_digests,(set,frozenset,dict,list,tuple)) or mapping_digest not in admitted_mapping_digests:
        return Admission(False,None,None,refuse(R_ORIGIN_RESOLUTION_FAILED,detail="mapping_evidence_digest"))
    from gate3.authority import Origin
    return Admission(True,Origin(kind=ORIGIN_MATCH_RELATION,ref=declared_match["ref"],resolved_digest=match_digest),mapping_digest,None)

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

def _exact_int(v):
    """An EXACT Python integer, never a ``bool`` (``bool`` is an ``int`` subclass).

    MAJOR-B (gen-2 G-C): stream identity is a typed domain, so a declared identity must be the
    same *kind* of thing on both sides before it is compared.  The in-repo normative pattern is
    ``container.py:93-94`` and ``ordinal.py:14``; ``True``/``False``/``0.0``/``"0"``/``None`` are
    not stream indices.
    """
    return isinstance(v,int) and not isinstance(v,bool)

def _stream_binding_ok(a,r):
    """A subject's stream must match the stream the verifier actually measured (FR-06).

    MAJOR-B: the previous bare ``!=`` let Python coercion admit a foreign identity --
    ``False != 0.0`` is ``False`` (i.e. "equal"), so ``stream_index=0.0``/``False`` and
    ``measured_stream_index=0`` were treated as the same stream.  Both sides must now be EXACT
    integers; anything else (bool, float, str, None, missing) fails closed.
    """
    o=_observation_for(a,r)
    if o is None:return False
    measured=o.get("measured_stream_index");declared=r.get("stream_index")
    if not _exact_int(measured) or not _exact_int(declared):return False
    return measured==declared

def may_consume_for_pass(r,a,*,source_content_digest=None):
    # FR-14 / FR-06 (BLOCKER-4, gen-2 G-C): a technical PASS may consume a support item only when
    # the item is (1) the right class/method/replay shape, (2) covered by the attestation for THIS
    # subject, and (3) bound to the SAME bytes the attestation was resolved against.
    #
    # The pre-repair predicate stopped after (2): it never compared the record's own
    # `source_content_digest` with the resolved report digest and never consulted the record's own
    # byte authority, so a record bound to a different byte source (or stripped of byte authority)
    # could ride a shared `refinement_id` to PASS. Identity equality is not evidence equivalence:
    # a matching coverage key is NOT a substitute for matching, re-measurable bytes.
    if not (r.get("evidence_class") in ("MEASURED","MATCHED")
            and method_kind_of(r)=="deterministic"
            and r.get("replay_availability")=="replayable"
            and attestation_covers(a,r,source_content_digest)
            and a["agreement"]=="AGREE"
            and a["independent_of_producer"] is True
            and _stream_binding_ok(a,r)):return False
    # Fail-closed byte-source identity: the record's own declared digest must be present and
    # EQUAL to the digest resolved for the report. A missing/None/empty/non-string digest is
    # blocking, never "pass by omission"; a mismatching digest is the cross-byte-source case.
    declared=r.get("source_content_digest")
    if not isinstance(declared,str) or not declared or declared!=source_content_digest:return False
    # Authoritative byte authority for MEASURED support: the record's C2 declaration must survive
    # re-measurement of the bytes it names (FR-01). This is deliberately NOT applied to MATCHED
    # support, because `is_binding_eligible`/`is_structurally_eligible` are MEASURED-only shapes
    # and `is_structurally_eligible` must never be substituted here.
    if r.get("evidence_class")=="MEASURED":
        if not may_consume_for_binding(r):return False
        return True
    # R-9 / Spec §10: MATCHED support is admitted only when the MATCH ITSELF is attributable.
    # The previous unconditional exemption is REPLACED (never kept as a fallback): a relabelled
    # byte-bound MEASURED record is not authoritative MATCHED evidence, and a fabricated
    # nine-scalar record was the exact GEN2-BLK-1 exploit.
    resolver=r.get("_origin_resolver") or {}
    admitted=r.get("_admitted_mapping_digests") or set()
    return bool(matched_support_authority(r,origin_resolver=resolver,
                                          admitted_mapping_digests=admitted).admitted)


# ============================================================================================
# Root-M final A-prime closure (M3-OPEN-2): the neutral authoritative observation/evidence binding
# ============================================================================================
_LOWER_HEX=frozenset("0123456789abcdef")

def is_evidence_ref(value)->bool:
    """M3-R2 shape AND type discipline for ``observed_evidence_ref`` (single implementation).

    The declared reference must be an exact ``str`` of exactly 64 LOWERCASE-hex characters.  Three
    separate fail-opens are closed, each of which a shape-only ``isinstance``/``len`` filter admits:

    * ``type(value) is str`` never consults a caller-supplied dunder, so a ``str`` SUBCLASS that
      overrides ``__len__`` (reporting 64 for a short string) cannot satisfy the length check and one
      that overrides ``__eq__``/``__ne__`` cannot lie its way past the identity equality;
    * the length is read from the EXACT type, not from a subclass's ``__len__``; and
    * the 64 characters must be the lowercase-hex alphabet, so ``"z"*64`` / ``"A"*64`` are not
      evidence identities -- an arbitrary 64-character value is not provenance.

    Owned here (moved verbatim from ``gate3.qc``) so the QC seam and the A-prime authority primitive
    share ONE implementation; ``gate3.qc._is_evidence_ref`` remains importable for compatibility.
    """
    return type(value) is str and len(value)==64 and set(value)<=_LOWER_HEX

def interval_identity_matches(observation,record)->bool:
    """The observation's ENDPOINT INTERVAL must BE the REFINEMENT record's interval (single copy).

    ``gate3.verify._re_derive`` records these four fields VERBATIM from the subject refinement, so in
    the honest producer the observation interval IS the consumed record's interval.  Nothing
    re-checked that equality after persistence, so a case-B forger could mutate the observation's
    interval to a DIFFERENT-BUT-VALID presentation PTS member and correctly recompute the attestation
    ``evidence_digest``: every other binding is untouched (W-C / ADJ-3 §5).

    Identity is compared EXACTLY as ``_re_derive`` derives it, with no coercion:

    * ``time_domain``: both sides must be EXACT ``str`` and equal (a ``str`` subclass whose ``__eq__``
      lies is not the record's domain);
    * ``start_ticks`` / ``end_ticks``: both sides must be EXACT ``int`` and equal (``False == 0``,
      ``120.0 == 120`` and an ``int`` subclass with a lying ``__eq__`` all coerce/match under ``==``);
    * ``end_is_stream_tail``: the observation must carry a real ``bool`` equal to
      ``bool(record.get("end_is_stream_tail"))`` -- the exact expression ``_re_derive`` uses -- so an
      honest non-tail record that OMITS the key still matches an observation carrying ``False``.

    Applied to the REFINEMENT kind only: a MATCHED support record carries no byte-bound interval.
    Owned here (moved verbatim from ``gate3.qc``) so there is no second divergent implementation;
    ``gate3.qc._interval_identity_matches`` remains importable for compatibility.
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

def _observation_binding_identity(record,attestation,*,source_content_digest,expected_subject_ref,
                                  is_evidence_reference,interval_identity,require_canonical_subject):
    """The SINGLE implementation behind both public binding surfaces below.

    Fail-closed order (any refusal -> ``None``); it NEVER raises on malformed/adversarial input and
    NEVER calls a caller-supplied method or resolver:

    1. ``record`` must be a ``dict`` whose ``evidence_class`` is EXACTLY ``"MEASURED"`` or
       ``"MATCHED"``; ``MEASURED`` is refinement-authority kind, everything else is not admitted;
    2. the record's own declared ``source_content_digest`` must be an EXACT ``str`` equal to the
       resolved digest this consumer is bound to;
    3. the record's evidence identity is INDEPENDENTLY recomputed (never adopted from the record's
       declaration) and a declared ``evidence_digest``, when present, is a CHECK on it;
    4. the record's subject identity must be an exact non-empty ``str``, and ``expected_subject_ref``
       (when supplied) must be an exact ``str`` equal to it;
    5. REFINEMENT-kind byte authority: the canonical refinement subject id must be rederived from the
       record's own identity fields and equal its stored ``refinement_id`` (when the caller requires
       canonical authority), and the sanctioned ``may_consume_for_binding`` /
       ``is_binding_eligible`` byte-authority predicate must pass;
    6. EXACTLY ONE attestation observation may carry that subject identity;
    7. REFINEMENT-kind interval identity must match the record exactly;
    8. the matching observation's ``observed_evidence_ref`` must be an evidence reference AND equal
       the recomputed identity.
    """
    # TOTALITY BOUNDARY (owner-approved prompt section 8; findings TF1-F1 / F-TF3-01).
    # The primitive's contract is "refuse closed, never raise": ANY fault raised while this
    # implementation inspects the record or the attestation -- including a ``dict`` SUBCLASS
    # whose own ``.get``/``__getitem__``/``__contains__``/``__eq__``/``__len__`` misbehaves, or
    # a hostile object smuggled into an observation field -- is the documented refusal ``None``
    # and never a traceback.  This is the SINGLE implementation behind both public binding
    # entry points, so ``authoritative_observation_binding``, ``observed_support_origin`` and
    # therefore ``gate3.qc.may_consume_for_binding_origin`` all inherit totality from here.
    # The existing accepted refusal CONDITIONS above are untouched: none of them is relaxed,
    # reordered or renamed, and every ``return None`` keeps its exact predicate.
    try:
        from gate3 import authority
        if not isinstance(record,dict):return None
        evidence_class=record.get("evidence_class")
        if type(evidence_class) is not str or evidence_class not in ("MEASURED","MATCHED"):return None
        refinement_kind=evidence_class=="MEASURED"
        kind=authority.RECORD_KIND_REFINEMENT if refinement_kind else authority.RECORD_KIND_MATCHED
        declared_source=record.get("source_content_digest")
        # `type(source_content_digest) is str` is deliberate on BOTH sides: a lying `str` SUBCLASS on the
        # right of `==` gets its reflected `__eq__` tried first, so a value-only comparison is not a
        # byte-source identity proof.
        if type(declared_source) is not str or type(source_content_digest) is not str:return None
        if declared_source!=source_content_digest:return None
        # An identity that cannot be INDEPENDENTLY recomputed is not evidence: `authority.evidence_digest`
        # reaches `canonical_json`, which refuses NaN/Infinity (ValueError) and cannot serialize
        # bytes/sets/arbitrary objects (TypeError).  The consumer contract is "refuse closed, never
        # raise", so ANY recomputation fault is a refusal and never a traceback.
        try:identity=authority.evidence_digest(kind,record)
        except Exception:return None
        if not identity:return None
        declared_identity=record.get("evidence_digest")
        if declared_identity is not None:
            # A declared identity is a CHECK on the recomputation, and it must be an EXACT ``str``: a
            # ``str`` SUBCLASS that lies in ``__ne__`` would otherwise be admitted as the record's own
            # identity without ever being that identity.
            if type(declared_identity) is not str or declared_identity!=identity:return None
        subject=subject_identity(record)
        if type(subject) is not str or not subject:return None
        if expected_subject_ref is not None:
            # Type-check BEFORE the equality: a `str` SUBCLASS that lies in `__eq__` must not be able to
            # claim it is the expected subject.
            if type(expected_subject_ref) is not str or expected_subject_ref!=subject:return None
        if refinement_kind:
            if require_canonical_subject:
                # A CONSUMER must not trust the record's stored subject id: it is rederived from the
                # record's own identity-bearing material through the SINGLE producer helper, so a
                # rewritten interval with a rehashed evidence digest cannot keep the old subject identity.
                from gate3.refinement import canonical_refinement_id
                canonical=canonical_refinement_id(attempt_id=record.get("attempt_id"),
                                                  source_revision_id=record.get("source_revision_id"),
                                                  stream_index=record.get("stream_index"),
                                                  start_ticks=record.get("start_ticks"),
                                                  end_ticks=record.get("end_ticks"),
                                                  time_domain=record.get("time_domain"),
                                                  source_content_digest=record.get("source_content_digest"))
                if canonical is None or canonical!=subject:return None
            # The sanctioned byte-authority predicate re-measures the bytes the C2 entry names.  A
            # self-declared MEASURED/source_* shape is not authority, and `is_binding_eligible` is not
            # total on adversarial input (the container walker's fault vocabulary is open-ended), so its
            # own faults are refusals too.
            try:
                if not may_consume_for_binding(record):return None
            except Exception:return None
        observations=attestation.get("observations") if isinstance(attestation,dict) else None
        if not isinstance(observations,list):return None
        matching=[o for o in observations if isinstance(o,dict) and o.get("refinement_id")==subject]
        if len(matching)!=1:return None
        observation=matching[0]
        if refinement_kind and not interval_identity(observation,record):return None
        reference=observation.get("observed_evidence_ref")
        if not is_evidence_reference(reference):return None
        if reference!=identity:return None
        return identity
    except Exception:
        return None

def authoritative_observation_binding(record,attestation,*,source_content_digest,
                                     expected_subject_ref:str|None=None)->str|None:
    """A-prime: the independently recomputed evidence identity of the record the matching
    observation identifies, or ``None`` on ANY refusal (owner-approved design §16, prompt §8).

    This is the authoritative SUBJECT-AUTHORITY primitive: it is the ONLY entry point that requires
    the canonical refinement subject identity to be rederived from the record's own identity fields
    and to equal its stored ``refinement_id``.  A caller-provided dictionary is therefore not
    authority merely because the caller names it authoritative, and MATCHED support can never satisfy
    the refinement proofs (see ``observed_support_origin`` for the kind-specific QC contract).

    The record's own ``_origin_resolver`` / ``_admitted_mapping_digests`` keys are NOT authority here
    and are never consulted: no caller-supplied method, callback or resolver is called.
    """
    return _observation_binding_identity(record,attestation,
                                         source_content_digest=source_content_digest,
                                         expected_subject_ref=expected_subject_ref,
                                         is_evidence_reference=is_evidence_ref,
                                         interval_identity=interval_identity_matches,
                                         require_canonical_subject=True)

def observed_support_origin(record,attestation,*,source_content_digest,
                            is_evidence_reference=is_evidence_ref,
                            interval_identity=interval_identity_matches)->str|None:
    """The QC CONSUMING SEAM: the same single binding implementation, with QC's accepted semantics.

    Parent adjudication A-prime-1 settles the kind-specific part: ``MEASURED`` support must satisfy
    every refinement proof, while ``MATCHED`` keeps today's semantics exactly (kind admission, source
    digest, evidence identity + declared cross-check, exactly-one observation, evidence-reference
    shape/equality) because a MATCHED record carries no byte-bound interval.

    The two seam predicates are INJECTED so the accepted QC efficacy locks, which neutralise
    ``gate3.qc._interval_identity_matches`` / ``gate3.qc._is_evidence_ref`` to prove the seam is
    load-bearing, still govern this path.  ``gate3.qc.may_consume_for_binding_origin`` passes its own
    module-level names here, so there is exactly ONE implementation of both predicates
    and no second divergent copy.

    CANONICAL SUBJECT IDENTITY IS DELIBERATELY NOT REQUIRED HERE.  QC's accepted semantics treat a
    support record's stored subject key as a LOOKUP KEY, not as a canonical identity assertion:
    ``tests/gate3/test_third_continuation_falsification.py::test_f3_qc_duplicate_evidence_two_subjects_one_identity_is_blocked``
    (an accepted M3-R2/ADJ-1 lock, zero edits allowed) requires a record whose stored subject id is a
    NON-canonical alias to remain consumable so that two subject keys over ONE evidence identity are
    caught by the per-evidence duplicate set.  Requiring canonical rederivation here would break that
    accepted lock, and the owner's A-prime brief requires accepted QC positive/negative semantics to
    remain unchanged.  Receipt-side subject authority therefore uses
    ``authoritative_observation_binding``, which DOES require it.
    """
    return _observation_binding_identity(record,attestation,
                                         source_content_digest=source_content_digest,
                                         expected_subject_ref=None,
                                         is_evidence_reference=is_evidence_reference,
                                         interval_identity=interval_identity,
                                         require_canonical_subject=False)
