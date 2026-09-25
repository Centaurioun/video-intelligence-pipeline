"""Gate-3 implementation receipt consuming persisted evidence; no maturity promotion."""
from __future__ import annotations
import hashlib,json,pathlib
from gate3.discriminating import load_discriminating_report,verify_discriminating_report
from gate3 import runmanifest
# Task 20 / FR-07 (Spec §17.2 item 7): the receipt is the consumption surface for the per-module
# execution evidence, so `suite_completeness_errors` and the two record helpers it derives from are
# re-exported here from their single producer (`runmanifest`, Task 19).  T18's frozen N36-N41
# negative controls import `module_execution_errors` from this module by design; re-exporting is
# explicitly reserved to this task by the T19 lane memo.  No derivation logic is duplicated.
from gate3.runmanifest import derive_module_totals,module_execution_errors  # noqa: F401
from gate3 import authority
from gate3.evidence import is_verifier_produced
from gate3.lease import resource_consistency_errors
def _is_number(value):return isinstance(value,(int,float)) and not isinstance(value,bool)
# FM-F2: an endpoint/stream/timescale coordinate is an EXACT plain-integer identity.  The previous
# `isinstance(value,int) and not isinstance(value,bool)` still admitted an `int` SUBCLASS whose own
# `__eq__`/`__ne__` lie, which let an in-process caller bypass the M-R2 membership rederivation
# (FM.json FM-F2).  `type(value) is int` mirrors the hardening already applied in
# `src/gate3/render_adapter.py`.  This helper is used ONLY by the M-R1/M-R2 receipt code below; the
# six pre-existing FX-1 axes keep their own inline `isinstance` checks inside
# `verifier_observation_errors` and are unaffected.
def _exact_int(value):return type(value) is int
NON_CLAIMS=["no real-media execution","no editorial PASS","no production renderer selection","no AI/model QC claim","no archive-scale readiness"]
NOT_OBSERVED=["protected-media processing","provider/cloud inference","model download/change","real human editorial decisions","real-media frame accuracy","OTIO/Premiere round-trip precision"]
def load_persisted_json(path,*,kind):
    if not path:return None,[f"{kind}_PATH_MISSING"]
    p=pathlib.Path(path)
    if not p.is_file():return None,[f"{kind}_FILE_ABSENT"]
    try:return json.loads(p.read_text()),[]
    except Exception as e:return None,[f"{kind}_UNPARSEABLE:{type(e).__name__}"]
def measurement_record(m):return {"source_bytes_sha256":m["source_bytes_sha256"],"media_timescale":m["media_timescale"],"nb_frames":m["nb_frames"],"duration_ts":m["duration_ts"],"duration_consistency":m["duration_consistency"],"pts_ticks":list(m["pts_ticks"]),"stream_index":m["stream_index"],"stream_count":m["stream_count"]}
# FX-1 residual (lane R6): an authority-required typed provenance field that is ABSENT must never be
# treated as agreement -- `None == None` is not a match.  Absence gets its own distinct axis per
# field so it is diagnosable as absence, rather than being reported as a generic mismatch or (worse)
# silently passing the derivation term.  A key present with a `None` value counts as absent.
ABSENT_TYPED_FIELD_AXES={
    "source_bytes_match":"ATTESTATION_OBSERVATION_SOURCE_BYTES_MATCH_ABSENT",
    "stream_identity_matches":"ATTESTATION_OBSERVATION_STREAM_IDENTITY_MATCHES_ABSENT",
    "declared_source_digest":"ATTESTATION_OBSERVATION_DECLARED_SOURCE_DIGEST_ABSENT",
    "measured_source_digest":"ATTESTATION_OBSERVATION_MEASURED_SOURCE_DIGEST_ABSENT",
    "claimed_stream_index":"ATTESTATION_OBSERVATION_CLAIMED_STREAM_INDEX_ABSENT",
    "measured_stream_index":"ATTESTATION_OBSERVATION_MEASURED_STREAM_INDEX_ABSENT",
}
# M-R2: the observation must carry the SUBJECT ENDPOINT IDENTITY it measured, not only the
# `endpoints_are_pts_members` summary boolean.  Absence of any of these is its own diagnosable
# axis (the existing six axes and their strings are untouched).  This map is the SINGLE source of
# the four M-R2 axes and is consumed ONLY by `endpoint_membership_errors`; `absent_typed_field_names`
# deliberately iterates the six FX-1 fields alone, so no M-R2 axis is ever reported twice per
# observation (once by the FX-1 family and once by the endpoint rederivation).
ENDPOINT_TYPED_FIELD_AXES={
    "time_domain":"ATTESTATION_OBSERVATION_ENDPOINT_TIME_DOMAIN_ABSENT",
    "start_ticks":"ATTESTATION_OBSERVATION_ENDPOINT_START_TICKS_ABSENT",
    "end_ticks":"ATTESTATION_OBSERVATION_ENDPOINT_END_TICKS_ABSENT",
    "end_is_stream_tail":"ATTESTATION_OBSERVATION_ENDPOINT_END_IS_STREAM_TAIL_ABSENT",
}
def absent_typed_field_names(o):
    """Authority-required typed provenance fields the observation does not actually carry.

    Scoped to the six FX-1 fields on purpose: the four M-R2 endpoint fields have their own single
    reporting owner (`endpoint_membership_errors`), so merging them here duplicated every axis.
    """
    return [f for f in ABSENT_TYPED_FIELD_AXES if o.get(f) is None]
def verifier_observation_errors(att,*,subject_ref,stream_index=None):
    """FX-1: `agreement == "AGREE"` is a label, not evidence.

    Every observation's recorded outcome is re-derived from the observation's OWN typed fields
    before it is believed, and the observation is then required to agree with the persisted
    measurement:

    * `source_bytes_match` must be true AND must equal `declared_source_digest == measured_source_digest`;
    * `stream_identity_matches` must be true AND must equal `claimed_stream_index == measured_stream_index`
      (a forger that tampers `measured_stream_index` to a stream the named bytes do not have would
      otherwise ride on an unchanged summary boolean -- reproduced as `FX-1` attack D);
    * `endpoints_are_pts_members` must be true;
    * `tail_matches_measured_tail`, where the producer recorded one, must not be false;
    * every observation's `measured_stream_index` must equal the persisted measurement's stream.

    FX-1 residual (lane R6): each authority-required typed field has exactly three states --
    present-and-equal (accepted), present-and-unequal (fails the derivation term), and ABSENT
    (fails closed under its own `..._ABSENT` axis, and can never satisfy the derivation term via
    `None == None`).

    Each finding carries the stable `ATTESTATION_OBSERVATION_INCONSISTENT` axis (with a per-finding
    detail suffix), a per-field `ABSENT_TYPED_FIELD_AXES` axis, or the pre-existing
    `MEASUREMENT_STREAM_INDEX_MISMATCH` axis.  The M-R2 endpoint-absent axes are NOT reported here:
    `endpoint_membership_errors` is their single owner, so each axis is emitted exactly once.
    """
    errors=[];obs=[o for o in (att.get("observations") or []) if isinstance(o,dict)]
    if not obs:errors.append("ATTESTATION_OBSERVATION_INCONSISTENT:NO_OBSERVATIONS")
    for o in obs:
        ref=o.get("refinement_id")
        for field in absent_typed_field_names(o):
            errors.append(f"{ABSENT_TYPED_FIELD_AXES[field]}:{ref}")
        declared,measured=o.get("declared_source_digest"),o.get("measured_source_digest")
        if o.get("source_bytes_match") is not True or declared is None or measured is None or declared!=measured:
            errors.append(f"ATTESTATION_OBSERVATION_INCONSISTENT:SOURCE_BYTES_NOT_VERIFIED:{ref}")
        claimed,observed_stream=o.get("claimed_stream_index"),o.get("measured_stream_index")
        # FR-10/FR-02 (gen-2 MAJOR-B): stream identity is an EXACT INTEGER identity. A bare `!=`
        # admits Python coercion (`False == 0`, `True == 1`, `1.0 == 1`), so both indices must be
        # genuine integers before the observation may agree.
        if (o.get("stream_identity_matches") is not True
                or not (isinstance(claimed,int) and not isinstance(claimed,bool))
                or not (isinstance(observed_stream,int) and not isinstance(observed_stream,bool))
                or claimed!=observed_stream):
            errors.append(f"ATTESTATION_OBSERVATION_INCONSISTENT:STREAM_IDENTITY_NOT_VERIFIED:{ref}")
        if o.get("endpoints_are_pts_members") is not True:
            errors.append(f"ATTESTATION_OBSERVATION_INCONSISTENT:ENDPOINTS_NOT_PTS_MEMBERS:{ref}")
        if o.get("tail_matches_measured_tail") is False:
            errors.append(f"ATTESTATION_OBSERVATION_INCONSISTENT:TAIL_NOT_MATCHED:{ref}")
        # FR-10/FR-02 (gen-2 MAJOR-B): the persisted measurement's stream is compared as an exact
        # integer too, so a coerced bool/float observation cannot satisfy it.
        if stream_index is not None and (
                not (isinstance(stream_index,int) and not isinstance(stream_index,bool))
                or not (isinstance(observed_stream,int) and not isinstance(observed_stream,bool))
                or observed_stream!=stream_index):
            errors.append(f"MEASUREMENT_STREAM_INDEX_MISMATCH:{ref}")
    if stream_index is not None and subject_ref not in [o.get("refinement_id") for o in obs]:
        errors.append("MEASUREMENT_STREAM_INDEX_MISMATCH:SUBJECT_NOT_OBSERVED")
    return errors
# M-R1: an accepted stream identity must be MEASURED from the attestation's own named bytes.  The
# `gate3.evidence.is_verifier_produced` -> `_named_inputs_digest_ok` check already re-hashes those
# bytes, so the DIGEST binding exists; the STREAM IDENTITY of those bytes was never measured, and
# agreement among caller-authored scalars is not measurement authority.
def _measure_named_bytes(att):
    """Re-measure the attestation's named bytes -> `(measurement, None)` or `(None, reason)`.

    Deliberately mirrors the `gate3.qc._named_bytes_stream_index` pattern (same byte-bound
    primitive, same fail-closed reasons) by calling the container primitive DIRECTLY, so this
    module never depends on that private qc symbol.  `parse_iso_bmff_timing` is called with NO
    `selected_stream_index`, so the container module's own selection rule decides the actual
    stream the named bytes carry.
    """
    inputs=att.get("named_inputs")
    if not isinstance(inputs,list) or not inputs or not isinstance(inputs[0],str) or not inputs[0]:
        return None,"NAMED_INPUTS_MISSING"
    from gate3.container import parse_iso_bmff_timing
    # FM-F1: the contract is "fails closed by APPENDING errors -- never raising".  ANY parser fault
    # means the named bytes are NOT independently measurable, so the receipt must REFUSE CLOSED
    # instead of propagating a traceback out of `verify_verifier_report`/`build_receipt`.  A broad
    # catch is intentional here: `parse_iso_bmff_timing` is a multi-stage box walker whose fault
    # vocabulary is open-ended (`ValueError` for a bad shape, `OSError` for unreadable bytes,
    # `struct.error` for a byte-consistent but internally truncated `stts` table,
    # `IndexError` for a truncated `ctts` table, ...).  The exception TYPE NAME is kept in the
    # reason so the fault stays diagnosable; the two legacy types keep their exact pre-existing
    # reason string (dozens of locked negative controls assert it verbatim).
    try:measured=parse_iso_bmff_timing(inputs[0])
    except Exception as exc:
        suffix="" if isinstance(exc,(OSError,ValueError)) else f":{type(exc).__name__}"
        return None,f"NAMED_BYTES_UNMEASURABLE{suffix}"
    return measured,None
def named_byte_stream_binding_errors(att,*,source_content_digest,stream_index,measurement,reason=None):
    """M-R1: bind the accepted stream identity to the attestation's own named bytes.

    `claimed_stream_index`, `measured_stream_index` and the caller's `stream_index` are ALL
    caller-authored scalars, so internal agreement among them is not evidence.  The named bytes
    decide: the measured `source_bytes_sha256` must be BOTH the caller-declared input identity and
    the attestation's own declared input identity, and every claimed/measured stream index must be
    an EXACT integer equal to the stream the named bytes actually carry.  An unmeasurable named
    input fails closed.

    Each finding carries its own stable axis; `measurement` may be `None`.  `verify_verifier_report`
    measures the named bytes EXACTLY ONCE and passes the resulting fail-closed `reason` through
    (FM-F4): an already-supplied `reason` is reused and the bytes are NOT re-parsed.  When this
    helper is called directly with `measurement=None` and no `reason` (the locked helper-level
    negative controls do exactly that), it measures once here and preserves the reason in the axis
    detail.
    """
    errors=[]
    if measurement is None:
        if reason is None:
            measurement,reason=_measure_named_bytes(att)
        if measurement is None:
            return [f"NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED:{reason}"]
    measured_digest=measurement.get("source_bytes_sha256")
    if not isinstance(measured_digest,str) or measured_digest!=source_content_digest:
        errors.append("NAMED_BYTE_DIGEST_NOT_THE_DECLARED_INPUT_IDENTITY")
    if not isinstance(measured_digest,str) or measured_digest!=att.get("named_input_digest"):
        errors.append("NAMED_BYTE_DIGEST_NOT_THE_ATTESTATION_INPUT_IDENTITY")
    measured_stream=measurement.get("stream_index")
    if not _exact_int(measured_stream):
        errors.append("NAMED_BYTE_STREAM_IDENTITY_UNMEASURED");return errors
    if stream_index is not None and (not _exact_int(stream_index) or stream_index!=measured_stream):
        errors.append("MEASUREMENT_STREAM_INDEX_NOT_THE_NAMED_BYTE_STREAM")
    for o in (att.get("observations") or []):
        if not isinstance(o,dict):continue
        ref=o.get("refinement_id")
        for field in ("claimed_stream_index","measured_stream_index"):
            value=o.get(field)
            if not _exact_int(value) or value!=measured_stream:
                errors.append(f"NAMED_BYTE_STREAM_IDENTITY_MISMATCH:{field}:{ref}")
    return errors
def _tail_end_rederived(measurement,pts,end_ticks):
    """Re-run the EXISTING byte-bound stream-tail primitive over the measured named bytes."""
    from gate3.pts import PtsTable
    from gate3.rational import TimeBase
    from gate3.temporal import tail_end
    timescale=measurement.get("media_timescale")
    if not _exact_int(timescale) or timescale<1:return False
    facts={k:measurement.get(k) for k in ("nb_frames","duration_ts","duration_consistency")}
    try:derived=tail_end(PtsTable(TimeBase(1,timescale),tuple(pts)),container_facts=facts)
    except (ValueError,TypeError):return False
    return bool(derived.binding_eligible) and derived.end_ticks==end_ticks
def endpoint_membership_errors(att,*,measurement):
    """M-R2: rederive endpoint membership from the measured named bytes, never from a boolean.

    `endpoints_are_pts_members` is a producer summary claim and cannot create this authority.
    Membership is rederived from the PRESENTATION-order PTS the named bytes actually measured and
    the subject endpoints the observation records, mirroring the authoritative binding predicate at
    `refinement.py:175-188` / `verify.py:55-60`: the START is always a member, and the END is a
    member unless the record declares a stream tail, in which case the tail is recomputed through
    the EXISTING `temporal.tail_end` primitive and must be `binding_eligible` and equal the
    recorded end.  Exact endpoints are NEVER inferred from seconds, nominal FPS, frame counts or
    decode-order DTS -- presentation PTS only.

    A `source_frame` endpoint is a 0-based RETAINED presentation ORDINAL, not a tick, so this
    receipt -- which holds only the named bytes' tick domain -- genuinely CANNOT rederive tick
    membership for it.  That domain is therefore refused closed under its own axis (with the
    domain named) rather than being compared against tick values.
    """
    if not isinstance(measurement,dict):
        return ["ENDPOINT_MEMBERSHIP_NAMED_BYTES_PTS_UNMEASURED"]
    pts=measurement.get("pts_ticks")
    if not isinstance(pts,(list,tuple)) or not pts or any(not _exact_int(t) for t in pts):
        return ["ENDPOINT_MEMBERSHIP_NAMED_BYTES_PTS_UNMEASURED"]
    errors=[]
    for o in (att.get("observations") or []):
        if not isinstance(o,dict):continue
        ref=o.get("refinement_id")
        absent=[f for f in ENDPOINT_TYPED_FIELD_AXES if o.get(f) is None]
        if absent:
            errors.extend(f"{ENDPOINT_TYPED_FIELD_AXES[f]}:{ref}" for f in absent);continue
        domain=o.get("time_domain")
        # FM-F3: only the EXACT plain `str` literal `source_pts` carries endpoint authority.  The
        # previous value-only comparison (`domain != "source_pts"`) admitted a `str` SUBCLASS whose
        # own `__ne__` lies, which let a non-admitted domain through.  `type(domain) is not str`
        # mirrors the hardening already applied in `src/gate3/render_adapter.py`.
        if type(domain) is not str or domain!="source_pts":
            errors.append(f"ENDPOINT_MEMBERSHIP_DOMAIN_NOT_ADMITTED:{ref}:{domain}");continue
        start,end,tail=o.get("start_ticks"),o.get("end_ticks"),o.get("end_is_stream_tail")
        if not _exact_int(start) or not _exact_int(end) or not isinstance(tail,bool):
            errors.append(f"ENDPOINT_MEMBERSHIP_IDENTITY_INVALID:{ref}");continue
        if start not in pts:
            errors.append(f"ENDPOINT_MEMBERSHIP_START_NOT_A_PTS_MEMBER:{ref}")
        if tail:
            if not _tail_end_rederived(measurement,pts,end):
                errors.append(f"ENDPOINT_MEMBERSHIP_TAIL_END_NOT_REDERIVED:{ref}")
        elif end not in pts:
            errors.append(f"ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER:{ref}")
    return errors
# ENFORCED (owner D1(c)): the attestation's `verifier_attempt_id` must equal the expected run
# attempt. `gate3.verify.build_verifier_attestation_from_re_derivation` now records a
# caller/run-supplied `attempt_id` verbatim, so every honest caller supplies the run manifest's
# `attempt_id`; a producer that minted its own identity instead can no longer be presented as if
# it verified the expected attempt.
# M3-R1 / M-OPEN-12: the producer DECLARES the attestation's evidence identity
# (`verify.py`: `att["evidence_digest"]=authority.evidence_digest(RECORD_KIND_ATTESTATION,att)`),
# but the CONSUMER never recomputed it, so a missing, malformed or forged declaration -- and an
# attestation whose evidence-bearing projection was mutated after persistence without a rehash --
# still reached `accepted == att` and a claimable receipt.  A declared digest is a CHECK, never
# authority: exact same rule already enforced for refinement evidence.  Each cause gets its own
# diagnosable axis, and correctness of the declaration does NOT substitute for the named-byte
# digest, the measured stream identity, the presentation-PTS endpoint membership, the
# verifier-attempt binding, subject coverage or the observation self-checks.
ATTESTATION_EVIDENCE_DIGEST_ABSENT="ATTESTATION_EVIDENCE_DIGEST_ABSENT"
ATTESTATION_EVIDENCE_DIGEST_MALFORMED="ATTESTATION_EVIDENCE_DIGEST_MALFORMED"
ATTESTATION_EVIDENCE_DIGEST_MISMATCH="ATTESTATION_EVIDENCE_DIGEST_MISMATCH"
_ATTESTATION_EVIDENCE_DIGEST_HEX=set("0123456789abcdef")
def _is_exact_lowercase_hex64(value):
    """EXACT plain ``str`` of 64 lowercase-hex characters, or nothing.

    ``type(value) is str`` mirrors the exact-type hardening already applied in this module
    (``_exact_int``, `type(domain) is str`) and in `render_adapter.py`: a `str` SUBCLASS whose own
    `__eq__`/`__ne__` lie must never be admitted as a declared identity, even when the characters it
    carries are correct.  Uppercase hex is refused too -- the producer's own digest is lowercase.
    """
    return type(value) is str and len(value)==64 and set(value)<=_ATTESTATION_EVIDENCE_DIGEST_HEX
def attestation_evidence_digest_errors(att):
    """M3-R1: consume the attestation's DECLARED evidence identity as a CHECK on recomputation.

    The persisted declaration must be present, an EXACT 64-character lowercase-hex string, and
    equal the SANCTIONED primitive's recomputation of `authority.verifier_attestation_evidence_projection`
    (`subject_assertion_refs`, `named_inputs`/`named_input_digest`, `method`, `configuration_digest`,
    `observed_result`, `agreement`, `independent_of_producer`, `tool_and_runtime_identity` and every
    observation over its sorted keys).  The projection and the hash are deliberately NOT
    re-implemented here: the authoritative verdict is
    `gate3.authority.assert_evidence_digest(authority.RECORD_KIND_ATTESTATION, att)`, imported
    function-locally to match this module's style.

    A declared digest is a CHECK, never authority -- the rule already enforced for refinement
    evidence.  Digest correctness does NOT substitute for the named-byte/stream/PTS-endpoint/
    attempt/subject/reference bindings, and it is NOT a signature or a tamper-proof authenticity
    claim: the same record that carries the declaration carries the material it is computed over, so
    a mutator that can rewrite the record can also rewrite the declaration.  The evidence property
    is the COMPOSITION of the independent bindings, which is why every one of them still runs.
    """
    value=att.get("evidence_digest") if isinstance(att,dict) else None
    if value is None:return [ATTESTATION_EVIDENCE_DIGEST_ABSENT]
    if not _is_exact_lowercase_hex64(value):return [ATTESTATION_EVIDENCE_DIGEST_MALFORMED]
    from gate3.authority import RECORD_KIND_ATTESTATION,assert_evidence_digest,is_refusal
    # FM-F1 discipline (the same rule the M-R1 named-byte measurement had to obey): the frozen
    # contract is "fails closed by APPENDING errors -- never raising".  `authority.canonical_json`
    # refuses NaN/Infinity (`ValueError`) and `json.dumps` raises `TypeError` for values it cannot
    # serialize (e.g. `bytes`), so a projection that is not canonicalizable has an identity that
    # genuinely CANNOT be confirmed.  That is refused on the mismatch axis with the fault type named
    # (a declaration whose own SHAPE is wrong is already reported as MALFORMED above).
    try:verdict=assert_evidence_digest(RECORD_KIND_ATTESTATION,att)
    except Exception as exc:
        return [f"{ATTESTATION_EVIDENCE_DIGEST_MISMATCH}:UNCOMPUTABLE:{type(exc).__name__}"]
    if is_refusal(verdict):
        return [ATTESTATION_EVIDENCE_DIGEST_MISMATCH+(f":{verdict.detail}" if verdict.detail else "")]
    return []
# W-C: the DECLARED verification-coverage subject set must be EXACTLY the OBSERVED subject set.
# `verify_verifier_report` only ever tested membership of the caller-selected subject
# (`SUBJECT_NOT_COVERED`), never the converse, so a case-B forgery that APPENDED a ghost subject and
# recomputed the attestation digest was accepted with `errors == []` and the receipt persisted the
# inflated declaration verbatim as `verifier_subject_refs` (a coverage CLAIM).  The observation set
# lives inside the SAME attestation, so this equality is self-contained: it needs no new external
# input.  Coverage is a SET claim, so the comparison is order-insensitive AND rejects a repeated
# declared entry (which would inflate the persisted coverage list without adding a subject).
ATTESTATION_SUBJECT_SET_NOT_OBSERVED="ATTESTATION_SUBJECT_SET_NOT_OBSERVED"
def attestation_subject_set_errors(att):
    """Appended axis: declared ``subject_assertion_refs`` must BE the observed subject set.

    Exact SET equality (order-insensitive) over the declared list and the observations'
    ``refinement_id`` values, with a repeated declared entry refused as well.  Unhashable or
    non-``dict`` entries fail closed rather than raising, matching this module's
    "refuse by APPENDING errors -- never raising" contract.  This is an ADDITIONAL check: the
    pre-existing `SUBJECT_NOT_COVERED` membership test keeps its own meaning and placement, so a
    dropped subject still reports that axis alongside this one.
    """
    if not isinstance(att,dict):return [ATTESTATION_SUBJECT_SET_NOT_OBSERVED]
    declared=att.get("subject_assertion_refs");observations=att.get("observations")
    if not isinstance(declared,list) or not isinstance(observations,list):
        return [ATTESTATION_SUBJECT_SET_NOT_OBSERVED]
    try:declared_set=set(declared)
    except TypeError:return [ATTESTATION_SUBJECT_SET_NOT_OBSERVED]
    if len(declared_set)!=len(declared):return [ATTESTATION_SUBJECT_SET_NOT_OBSERVED]
    observed_set=set()
    for observation in observations:
        if not isinstance(observation,dict):return [ATTESTATION_SUBJECT_SET_NOT_OBSERVED]
        try:observed_set.add(observation.get("refinement_id"))
        except TypeError:return [ATTESTATION_SUBJECT_SET_NOT_OBSERVED]
    if len(observed_set)!=len(observations):return [ATTESTATION_SUBJECT_SET_NOT_OBSERVED]
    if declared_set!=observed_set:return [ATTESTATION_SUBJECT_SET_NOT_OBSERVED]
    return []
def verify_verifier_report(report,*,subject_ref,source_content_digest,stream_index=None,expected_verifier_attempt_id=None):
    errors=[]
    if not isinstance(report,dict):return None,["VERIFIER_REPORT_NOT_OBJECT"]
    from gate3.verify import mandatory_checks_passed
    ok,fail=mandatory_checks_passed(report)
    if not ok:errors.extend("MANDATORY_CHECK_NOT_PASS:"+x for x in fail)
    att=report.get("attestation")
    if not is_verifier_produced(att):return None,errors+["ATTESTATION_INVALID"]
    if subject_ref not in att["subject_assertion_refs"]:errors.append("SUBJECT_NOT_COVERED")
    if att.get("named_input_digest")!=source_content_digest:errors.append("NAMED_INPUT_DIGEST_MISMATCH")
    if att.get("agreement")!="AGREE" or att.get("independent_of_producer") is not True:errors.append("VERIFIER_DID_NOT_AGREE")
    if expected_verifier_attempt_id is None:
        errors.append("VERIFIER_ATTEMPT_ID_UNBOUND")
    elif att.get("verifier_attempt_id")!=expected_verifier_attempt_id:
        errors.append("VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT")
    errors.extend(verifier_observation_errors(att,subject_ref=subject_ref,stream_index=stream_index))
    # M-R1/M-R2: the observation's own typed fields are re-derived above, but agreement among
    # caller-authored scalars is not measurement authority.  The named bytes are measured EXACTLY
    # ONCE here, with NO `selected_stream_index`, and that SINGLE measurement is the authority for
    # BOTH the stream identity and the presentation-PTS endpoint evidence -- never re-parse with
    # the caller-supplied or claimed stream index, or a container whose real stream differs would
    # make the endpoint rederivation inherit M-R1's fail-open.  Both bindings are APPENDED to the
    # accumulated error list (never an early return and never a reordering), so every pre-existing
    # axis still reports alongside the new ones.
    # FM-F4: the fail-closed reason is THREADED into the binding check so the named bytes are not
    # read and parsed a second time on the refusal path (the reason used to be discarded, and
    # `named_byte_stream_binding_errors` re-measured).  `endpoint_membership_errors` deliberately
    # receives `measurement=None` on that path and reports its own
    # `ENDPOINT_MEMBERSHIP_NAMED_BYTES_PTS_UNMEASURED` axis WITHOUT re-parsing.
    named_measurement,named_reason=_measure_named_bytes(att)
    errors.extend(named_byte_stream_binding_errors(att,source_content_digest=source_content_digest,
                                                   stream_index=stream_index,
                                                   measurement=named_measurement,reason=named_reason))
    errors.extend(endpoint_membership_errors(att,measurement=named_measurement))
    # M3-R1 (M-OPEN-12): the attestation's own DECLARED evidence identity is consumed LAST and is
    # APPENDED, so every pre-existing axis and both M-R1/M-R2 families keep co-reporting; nothing
    # early-returns and no existing check is reordered.  The declaration is a check on the
    # recomputation, never a substitute for the bindings above.
    errors.extend(attestation_evidence_digest_errors(att))
    # W-C: the declared coverage set is APPENDED LAST, so every pre-existing axis -- the
    # `SUBJECT_NOT_COVERED` membership test above, the observation self-checks, both M-R1/M-R2
    # families and the M3-R1 digest axis -- keeps its exact meaning, placement and co-reporting.
    # Nothing early-returns and no existing check is reordered; a declaration that drops the
    # selected subject reports BOTH axes.
    errors.extend(attestation_subject_set_errors(att))
    return (att if not errors else None),errors
def suite_completeness_errors(manifest,att,passed,*,module_execution=None,expected_modules=None):
    """FR-07: suite completeness/success must be DERIVED from attributable evidence.

    The caller's `passed` scalar is never sufficient on its own. The persisted run manifest is the
    attributable suite record: its `failures` must be an EMPTY list and its
    `tool_runtime_observations.modules_executed` must be recorded. The verifier attestation's
    `expected_total_tests`, when present, bounds what the caller may claim.

    Task 20 / FR-07 (Spec §17.2 item 5, §18.2): the manifest's own aggregates are CROSS-CHECKS
    only. Completeness and success are DERIVED from the persisted per-module execution records, so
    a caller-authored (or self-reported, internally consistent) aggregate scalar can no longer
    manufacture claimability. Absent the record collection the suite axis fails closed. The checks
    below the derivation remain and now run as ADDITIONAL cross-checks.
    """
    # FR-07 / Spec §17.2 item 5, §18.2: completeness and success are DERIVED from the persisted
    # per-module execution records.  The manifest's aggregates are CROSS-CHECKS only; a
    # caller-authored aggregate scalar can no longer manufacture claimability (MAJOR-A2).
    if module_execution is None:
        return ["SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT"]
    record_errors=module_execution_errors(module_execution,manifest,
                                          expected_modules=expected_modules if expected_modules is not None else ())
    if record_errors:
        return list(record_errors)
    totals=derive_module_totals(module_execution)
    if totals["modules_executed"]<1:
        return ["SUITE_COMPLETENESS_NOT_DERIVED:MODULES_EXECUTED_NOT_RECORDED"]
    if totals["failures"]:
        return ["SUITE_COMPLETENESS_NOT_DERIVED:RUN_MANIFEST_RECORDS_FAILURES"]
    if isinstance(passed,int) and not isinstance(passed,bool) and passed!=totals["modules_passed"]:
        return [f"SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE:{passed}!={totals['modules_passed']}"]
    if not isinstance(manifest,dict):return ["SUITE_COMPLETENESS_NOT_DERIVED:NO_ATTRIBUTABLE_RUN_MANIFEST"]
    if not isinstance(manifest.get("failures"),list) or manifest["failures"]:
        return ["SUITE_COMPLETENESS_NOT_DERIVED:RUN_MANIFEST_RECORDS_FAILURES"]
    observations=manifest.get("tool_runtime_observations")
    if not isinstance(observations,dict):observations={}
    # BLOCKER-5 (FR-07): the runner's own invariant (`scripts/run-gate3-suite.sh:49`) is
    # `tests_passed <= modules_executed` over an integer module inventory the runner just executed.
    # A self-reported pass count may not be adopted when that arithmetic cannot hold: a truthy
    # non-integer, a bool, or zero modules executed is not an attributable module inventory, and
    # `tests_passed > modules_executed` is arithmetically impossible for any real execution.
    modules_executed=observations.get("modules_executed")
    if not isinstance(modules_executed,int) or isinstance(modules_executed,bool) or modules_executed<1:
        return ["SUITE_COMPLETENESS_NOT_DERIVED:MODULES_EXECUTED_NOT_RECORDED"]
    observed_passed=observations.get("tests_passed")
    if not isinstance(observed_passed,int) or isinstance(observed_passed,bool):
        observed_passed=None
    elif observed_passed>modules_executed:
        return [f"SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_EXCEEDS_MODULES_EXECUTED:{observed_passed}>{modules_executed}"]
    expected=(att or {}).get("expected_total_tests")
    if expected is not None:
        if not isinstance(expected,int) or isinstance(expected,bool) or expected<0:
            return ["SUITE_COMPLETENESS_NOT_DERIVED:EXPECTED_TOTAL_TESTS_INVALID"]
        if not isinstance(passed,int) or isinstance(passed,bool) or passed>expected:
            return [f"SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_EXCEEDS_EXPECTED_TOTAL_TESTS:{passed}>{expected}"]
    # FR-07: the caller's pass count is a CROSS-CHECK, never the authority. It must be attributable to
    # the persisted manifest; if the manifest records no pass count and no expected total is available,
    # the claim cannot be attributed at all.
    if observed_passed is not None:
        if passed!=observed_passed:
            return [f"SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE:{passed}!={observed_passed}"]
    elif expected is None:
        return ["SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE"]
    return []
def manifest_identity_errors(manifest,*,candidate_sha,expected_verifier_attempt_id):
    """FR-07 / BLOCKER-7: typed, distinct, correctly CROSS-BOUND run identities.

    The accepted candidate identity is the manifest's REVISION identity
    (``input_revision_refs``) and nothing else. ``idempotency_key`` is a stable logical-run label
    (``runmanifest.build_run_manifest`` / ``scripts/run-gate3-suite.sh:49`` set it to the constant
    ``gate3-synthetic-implementation-suite``) and ``attempt_id`` is a per-execution unique id
    (``runmanifest.py`` ``generate_attempt_id``); neither is a candidate revision SHA, so neither
    may be adopted as one. They are not deleted -- they are reclassified under their own distinct
    typed checks: the idempotency label must be a non-empty string, and the manifest's run
    ``attempt_id`` must equal the verifier run attempt the receipt expects.
    """
    errors=[]
    if candidate_sha=="UNBOUND":errors.append("CANDIDATE_SHA_UNBOUND")
    if not isinstance(manifest,dict):
        errors.append("RUN_MANIFEST_FILE_ABSENT");return errors
    revision_refs=manifest.get("input_revision_refs")
    if not isinstance(revision_refs,list) or not revision_refs or not all(isinstance(r,str) and r.strip() for r in revision_refs):
        errors.append("CANDIDATE_REVISION_IDENTITY_UNBOUND")
    elif not isinstance(candidate_sha,str) or candidate_sha not in revision_refs:
        errors.append("CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA")
    idempotency_key=manifest.get("idempotency_key")
    if not isinstance(idempotency_key,str) or not idempotency_key.strip():
        errors.append("RUN_MANIFEST_IDEMPOTENCY_KEY_IDENTITY_INVALID")
    # FR-07 / BLOCKER-7 (repair of T18 node N44, which was red at the T19 integration base): the
    # per-run revision identity and the stable logical-run label are DISTINCT typed domains, so a
    # manifest can never admit its own logical-run label as the candidate revision.  Without this,
    # a manifest that self-consistently lists its label inside `input_revision_refs` satisfied the
    # exact-membership test above and the run was admitted with no revision identity at all.
    # No string-shape heuristic: this is a pure domain-distinctness refusal.  An honest caller
    # records a real revision in `input_revision_refs` and the runner's constant label (or another
    # logical-run label) in `idempotency_key`; a genuine revision that IS also used as the label is
    # indistinguishable from a label used as a revision without an explicit distinct
    # revision-identity field on the manifest schema, so it refuses closed (tested in N44).
    elif candidate_sha==idempotency_key:
        errors.append("RUN_MANIFEST_IDEMPOTENCY_KEY_NOT_A_CANDIDATE_REVISION")
    attempt_id=manifest.get("attempt_id")
    if not isinstance(attempt_id,str) or not attempt_id.strip():
        errors.append("RUN_MANIFEST_ATTEMPT_IDENTITY_ABSENT")
    elif expected_verifier_attempt_id is None:
        errors.append("RUN_MANIFEST_ATTEMPT_ID_NOT_BOUND_TO_VERIFIER_ATTEMPT")
    elif attempt_id!=expected_verifier_attempt_id:
        errors.append("RUN_MANIFEST_ATTEMPT_ID_NOT_BOUND_TO_EXPECTED_VERIFIER_ATTEMPT")
    return errors
def manifest_inventory_errors(manifest,root="."):
    """FR-08 / BLOCKER-6: present, complete and recompute-verified load-bearing inventory.

    ``run_manifest.json`` makes ``output_artifact_digests`` a REQUIRED property, and the
    authoritative producer ``runmanifest.build_run_manifest`` always completes the inventory via
    ``reconcile_output_artifact_digests``, which recomputes every caller-declared digest and fails
    closed on an unresolvable entry. The receipt re-derives that inventory from the persisted
    artifacts before it may claim the run: a forged digest, an unresolvable/malformed entry, an
    absent key and a present-but-empty key all block. ``root`` is the same repository root the
    producer inventories against (the authoritative runner uses ``pathlib.Path.cwd()``).
    """
    declared=manifest.get("output_artifact_digests")
    if not isinstance(declared,list) or not declared:
        return ["RUN_MANIFEST_INVENTORY_ABSENT"]
    _entries,failures=runmanifest.reconcile_output_artifact_digests(declared,root=root)
    if failures:
        kinds=sorted({str(f.get("kind")) for f in failures if isinstance(f,dict)}) or ["UNVERIFIABLE"]
        return ["RUN_MANIFEST_INVENTORY_INCONSISTENT:"+",".join(kinds)]
    declared_paths={entry.rsplit(":",1)[0] for entry in declared if isinstance(entry,str) and ":" in entry}
    missing=sorted(set(runmanifest.load_bearing_files(root))-declared_paths)
    if missing:
        return [f"RUN_MANIFEST_INVENTORY_INCOMPLETE:{len(missing)}_LOAD_BEARING_PATH(S)_UNDECLARED"]
    return []
def resource_evidence_substance_errors(record):
    """FR-09 / MAJOR-A: absence of resource evidence is not absence of a resource violation.

    ``lease.resource_consistency_errors`` deliberately treats an unobserved field as NOT_OBSERVED
    and skips it, so a record that observes NOTHING was admitted vacuously. Before the resource
    axis may be acceptable the record must carry the ceilings-vs-observed recomputation basis: the
    declared policy limits AND the observed magnitudes the recomputation checks them against.
    ``observed_max_heavy_children`` is deliberately NOT required -- the authoritative
    ``Lease.evidence()`` records ``None`` there when no heavy child ran, which is a genuine
    NOT_OBSERVED value rather than an omission.
    """
    if not isinstance(record,dict):return ["RESOURCE_EVIDENCE_NOT_SUBSTANTIVE:NOT_OBJECT"]
    errors=[]
    limits=record.get("ceilings")
    if not isinstance(limits,dict):
        errors.append("RESOURCE_EVIDENCE_NOT_SUBSTANTIVE:DECLARED_LIMITS_ABSENT")
    else:
        for key in ("wall_clock_seconds","disk_mib","concurrency"):
            if not _is_number(limits.get(key)):
                errors.append(f"RESOURCE_EVIDENCE_NOT_SUBSTANTIVE:DECLARED_LIMIT_ABSENT:{key}")
    for key in ("observed_wall_clock_seconds","observed_peak_disk_mib","configured_concurrency"):
        if not _is_number(record.get(key)):
            errors.append(f"RESOURCE_EVIDENCE_NOT_SUBSTANTIVE:OBSERVATION_ABSENT:{key}")
    return errors
def expected_module_inventory(manifest):
    """The load-bearing executed-module inventory the runner persisted, or `None` if unresolvable.

    Task 20 / FR-07: the authoritative runner (`scripts/run-gate3-suite.sh:8`) executes exactly
    ``p.stem for p in tests/gate3/test_*.py`` and persists its complete recursive load-bearing
    inventory into ``output_artifact_digests`` (FR-08).  The executed-module set is therefore
    recoverable from that persisted inventory as the ``tests/gate3/test_<stem>.py`` entries.

    Returns `None` when the inventory key is absent/malformed/empty, or when it carries no
    executed-module entry at all.  Callers must then let `module_execution_errors` skip ONLY the
    inventory cross-check -- never the record checks (Task 20 Step 3).
    """
    entries=manifest.get("output_artifact_digests") if isinstance(manifest,dict) else None
    if not isinstance(entries,list):
        return None
    names=set()
    for entry in entries:
        if not isinstance(entry,str) or ":" not in entry:
            continue
        rel=entry.rsplit(":",1)[0]
        parts=rel.split("/")
        if len(parts)==3 and parts[0]=="tests" and parts[1]=="gate3" and parts[2].startswith("test_") and parts[2].endswith(".py"):
            names.add(parts[2][:-len(".py")])
    return names or None
# ============================================================================================
# Root-M final A-prime closure (M3-OPEN-2, Task 4): receipt-side AUTHORITATIVE SUBJECT AUTHORITY
# ============================================================================================
# A_PRIME = CANONICALLY_REVALIDATED . BYTE_BOUND . AUTHORITATIVE_REFINEMENT
#           . CROSS_BOUND_TO_ATTESTATION
#
# The M3-OPEN-2 defect this block closes: `verify_verifier_report` independently rederives the
# observation's endpoint MEMBERSHIP (M-R2) but never bound the observation INTERVAL to the record
# the subject is actually authoritative for, so a case-B forger that rewrote the observation's
# interval to a DIFFERENT-BUT-VALID pair of presentation-PTS members and correctly recomputed the
# attestation `evidence_digest` still reached `m3_would_be_claimable=True` with
# `evidence_errors == []`.  Endpoint membership answers "are these endpoints real PTS members?";
# A-prime additionally answers "is this interval the AUTHORITATIVE refinement's interval for this
# subject?" -- and neither substitutes for the other.
#
# The new semantic input is EXACTLY ONE caller-supplied record
# (`authoritative_subject_record`).  There is deliberately NO resolver, NO path lookup and NO
# persistence service: a caller-supplied dictionary is not authority merely because the caller
# names it authoritative, and this module never reconstructs the record from disk.  The supplied
# record must survive the EXISTING neutral A-prime primitive
# `gate3.evidence.authoritative_observation_binding` (Task 3), which independently recomputes the
# record's evidence identity, rederives its canonical refinement subject id, revalidates its byte
# authority, requires exactly one matching attestation observation, requires exact interval
# identity and requires the observation's `observed_evidence_ref` to be that recomputed identity.
# This module adds its own CROSS-BINDING checks on top (caller subject, canonical id, source
# digest, stream, interval, reference) so a refusal stays DIAGNOSABLE by cause.
#
# FROZEN error vocabulary (owner-approved plan Task 4 Step 3 / prompt §10; the two axes marked
# ALWAYS-GATING are the frozen pair -- absence and interval identity -- and remain claimability-
# gating under every flag):
SUBJECT_AUTHORITY_NOT_BOUND="SUBJECT_AUTHORITY_NOT_BOUND"
SUBJECT_AUTHORITY_INVALID="SUBJECT_AUTHORITY_INVALID"
SUBJECT_AUTHORITY_KIND_NOT_ADMITTED="SUBJECT_AUTHORITY_KIND_NOT_ADMITTED"
SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH="SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH"
SUBJECT_AUTHORITY_EVIDENCE_IDENTITY_INVALID="SUBJECT_AUTHORITY_EVIDENCE_IDENTITY_INVALID"
SUBJECT_AUTHORITY_NOT_BYTE_BOUND="SUBJECT_AUTHORITY_NOT_BYTE_BOUND"
SUBJECT_AUTHORITY_SOURCE_DIGEST_MISMATCH="SUBJECT_AUTHORITY_SOURCE_DIGEST_MISMATCH"
SUBJECT_AUTHORITY_STREAM_MISMATCH="SUBJECT_AUTHORITY_STREAM_MISMATCH"
SUBJECT_AUTHORITY_SUBJECT_MISMATCH="SUBJECT_AUTHORITY_SUBJECT_MISMATCH"
SUBJECT_AUTHORITY_OBSERVATION_MISSING="SUBJECT_AUTHORITY_OBSERVATION_MISSING"
SUBJECT_AUTHORITY_OBSERVATION_AMBIGUOUS="SUBJECT_AUTHORITY_OBSERVATION_AMBIGUOUS"
SUBJECT_AUTHORITY_INTERVAL_MISMATCH="SUBJECT_AUTHORITY_INTERVAL_MISMATCH"
SUBJECT_AUTHORITY_EVIDENCE_REF_MISMATCH="SUBJECT_AUTHORITY_EVIDENCE_REF_MISMATCH"
#: The COMPLETE admitted per-cause vocabulary.  `authoritative_subject_errors` may name no axis
#: outside this tuple; anything else would be an out-of-contract diagnosis.
SUBJECT_AUTHORITY_AXES=(SUBJECT_AUTHORITY_NOT_BOUND,SUBJECT_AUTHORITY_KIND_NOT_ADMITTED,
                        SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH,
                        SUBJECT_AUTHORITY_EVIDENCE_IDENTITY_INVALID,
                        SUBJECT_AUTHORITY_NOT_BYTE_BOUND,
                        SUBJECT_AUTHORITY_SOURCE_DIGEST_MISMATCH,
                        SUBJECT_AUTHORITY_STREAM_MISMATCH,
                        SUBJECT_AUTHORITY_SUBJECT_MISMATCH,
                        SUBJECT_AUTHORITY_OBSERVATION_MISSING,
                        SUBJECT_AUTHORITY_OBSERVATION_AMBIGUOUS,
                        SUBJECT_AUTHORITY_INTERVAL_MISMATCH,
                        SUBJECT_AUTHORITY_EVIDENCE_REF_MISMATCH)
#: The two FROZEN axes: ABSENCE and INTERVAL IDENTITY.  These are ALWAYS claimability-gating, in
#: default mode AND in `subject_authority_advisory=True` mode; every other per-cause axis gates by
#: default and becomes a diagnostic (`subject_authority_advisory_errors`) only when the caller
#: explicitly opts into advisory mode.  The default is NOT advisory.
SUBJECT_AUTHORITY_FROZEN_AXES=(SUBJECT_AUTHORITY_NOT_BOUND,SUBJECT_AUTHORITY_INTERVAL_MISMATCH)
def _subject_authority_diagnosis(record,attestation,*,subject_ref,source_content_digest,
                                 measured_stream_index,authoritative_subject_ref=None):
    """Per-cause diagnosis of the supplied authoritative subject record; NEVER raises.

    Consumes the EXISTING A-prime primitive and adds this module's own cross-binding checks.  The
    primitive's single fail-closed ``None`` is the AUTHORITATIVE verdict (so a refusal the
    per-cause derivation failed to name still refuses, via ``primitive_bound=False``); the derived
    axes exist so the refusal is diagnosable by cause rather than being an opaque ``None``.

    Nothing is reimplemented here: the canonical refinement subject id comes from
    ``gate3.refinement.canonical_refinement_id``, the interval identity from
    ``gate3.evidence.interval_identity_matches``, the evidence-reference shape from
    ``gate3.evidence.is_evidence_ref``, the byte-authority predicate from
    ``gate3.evidence.may_consume_for_binding`` and the record's subject identity from
    ``gate3.evidence.subject_identity``.  Every one of those is imported FUNCTION-LOCALLY so this
    module keeps its existing import shape.
    """
    if record is None:
        return {"present":False,"axes":[],"primitive_bound":False}
    try:
        # KIND ADMISSION.  `type(...) is str` (not a value comparison alone) so a lying `str`
        # SUBCLASS cannot be presented as the MEASURED class.  A MATCHED support record is refused
        # here on purpose: MATCHED carries no byte-bound interval, so it is NOT refinement interval
        # authority under A-prime (prompt §12 G / design §18.6).
        if not isinstance(record,dict):
            return {"present":True,"axes":[SUBJECT_AUTHORITY_KIND_NOT_ADMITTED],
                    "primitive_bound":False}
        evidence_class=record.get("evidence_class")
        if type(evidence_class) is not str or evidence_class!="MEASURED":
            return {"present":True,"axes":[SUBJECT_AUTHORITY_KIND_NOT_ADMITTED],
                    "primitive_bound":False}
        from gate3.authority import (RECORD_KIND_REFINEMENT,assert_evidence_digest,evidence_digest,
                                     is_refusal)
        from gate3.evidence import (authoritative_observation_binding,interval_identity_matches,
                                    is_evidence_ref,may_consume_for_binding,subject_identity)
        from gate3.refinement import canonical_refinement_id
        axes=[]
        # (1) CALLER SUBJECT == RECORD SUBJECT (and the attestation actually covers it).
        subject=subject_identity(record)
        caller_subject_ok=type(subject_ref) is str and bool(subject_ref)
        if not caller_subject_ok or type(subject) is not str or not subject or subject!=subject_ref:
            axes.append(SUBJECT_AUTHORITY_SUBJECT_MISMATCH)
        declared_subjects=attestation.get("subject_assertion_refs") if isinstance(attestation,dict) else None
        if (not caller_subject_ok or not isinstance(declared_subjects,list)
                or subject_ref not in declared_subjects):
            axes.append(SUBJECT_AUTHORITY_SUBJECT_MISMATCH)
        # (2) CANONICAL rederivation == STORED subject, and == the caller-declared canonical id.
        try:
            canonical=canonical_refinement_id(attempt_id=record.get("attempt_id"),
                                              source_revision_id=record.get("source_revision_id"),
                                              stream_index=record.get("stream_index"),
                                              start_ticks=record.get("start_ticks"),
                                              end_ticks=record.get("end_ticks"),
                                              time_domain=record.get("time_domain"),
                                              source_content_digest=record.get("source_content_digest"))
        except Exception:
            canonical=None
        if canonical is None or canonical!=subject:
            axes.append(SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH)
        if authoritative_subject_ref is not None and (
                type(authoritative_subject_ref) is not str
                or authoritative_subject_ref!=subject
                or authoritative_subject_ref!=canonical):
            axes.append(SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH)
        # (3) EVIDENCE IDENTITY: independently RECOMPUTED, and -- on THIS receipt-AUTHORITY path
        # only -- the DECLARED refinement evidence identity is a REQUIRED authoritative assertion.
        # Owner-approved design §10 mandates that the authoritative subject record independently pass
        # the sanctioned front door
        # ``authority.assert_evidence_digest(authority.RECORD_KIND_REFINEMENT, record)`` ("must not
        # refuse").  A MISSING / ``None`` / malformed / wrong declaration is therefore a refusal BY
        # CAUSE here, and the honest producer always declares it
        # (``gate3.refinement.refine`` sets ``record["evidence_digest"]``), so no honest path
        # regresses.
        #
        # THE QC CONSUMING SEAM DELIBERATELY KEEPS THE ACCEPTED M3-R2 SEMANTICS: there, a
        # self-declared digest is a CHECK when present and never a required assertion (the identity
        # is independently recomputed and the matching observation must carry it).  This presence
        # requirement is the RECEIPT AUTHORITY proof ONLY, not the consuming-seam check; it is
        # implemented here and NOT in ``gate3.evidence._observation_binding_identity`` so the
        # accepted M3-R2 locks and the MATCHED residual lock cannot break.
        try:
            identity=evidence_digest(RECORD_KIND_REFINEMENT,record)
        except Exception:
            identity=None
        if not identity:
            axes.append(SUBJECT_AUTHORITY_EVIDENCE_IDENTITY_INVALID)
        # The declaration must be an EXACT ``str`` BEFORE the sanctioned check consults it, because
        # the front door's own ``_is_hex64`` reads ``len()``/``set()`` from the attacker-controlled
        # value: a ``str`` SUBCLASS whose ``__len__`` raises makes the sanctioned check FAULT, and a
        # ``str`` SUBCLASS whose ``__ne__`` returns False is ACCEPTED by it -- which would admit even
        # a WRONG 64-character declaration past a bare ``declared != identity`` comparison.  The
        # exact-type discipline closes both, and the sanctioned check is then the DELEGATED authority
        # for presence / exact-64-lowercase-hex / equality.  It is never allowed to raise: any fault
        # is the same refusal.
        declared_identity=record.get("evidence_digest")
        if type(declared_identity) is not str:
            axes.append(SUBJECT_AUTHORITY_EVIDENCE_IDENTITY_INVALID)
        else:
            try:
                declared_verdict=assert_evidence_digest(RECORD_KIND_REFINEMENT,record)
            except Exception:
                declared_verdict=None
            if is_refusal(declared_verdict) or declared_verdict!=identity:
                axes.append(SUBJECT_AUTHORITY_EVIDENCE_IDENTITY_INVALID)
        # (4) SOURCE identity: the record's own byte source must be the receipt's measured source.
        declared_source=record.get("source_content_digest")
        if (type(declared_source) is not str or type(source_content_digest) is not str
                or declared_source!=source_content_digest):
            axes.append(SUBJECT_AUTHORITY_SOURCE_DIGEST_MISMATCH)
        # (5) STREAM identity: exact integers only, no coercion.
        declared_stream=record.get("stream_index")
        if (not _exact_int(declared_stream) or not _exact_int(measured_stream_index)
                or declared_stream!=measured_stream_index):
            axes.append(SUBJECT_AUTHORITY_STREAM_MISMATCH)
        # (6) BYTE AUTHORITY: the sanctioned re-measuring predicate, never a self-declared shape.
        try:
            byte_bound=bool(may_consume_for_binding(record))
        except Exception:
            byte_bound=False
        if not byte_bound:
            axes.append(SUBJECT_AUTHORITY_NOT_BYTE_BOUND)
        # (7) EXACTLY ONE matching attestation observation, then exact interval identity.
        observations=attestation.get("observations") if isinstance(attestation,dict) else None
        matching=[]
        if not isinstance(observations,list):
            axes.append(SUBJECT_AUTHORITY_OBSERVATION_MISSING)
        else:
            if type(subject) is str and subject:
                matching=[o for o in observations
                          if isinstance(o,dict) and o.get("refinement_id")==subject]
            if not matching:
                axes.append(SUBJECT_AUTHORITY_OBSERVATION_MISSING)
            elif len(matching)>1:
                axes.append(SUBJECT_AUTHORITY_OBSERVATION_AMBIGUOUS)
        if len(matching)==1:
            observation=matching[0]
            # FROZEN axis: the observation interval must BE the authoritative refinement interval.
            try:
                interval_ok=bool(interval_identity_matches(observation,record))
            except Exception:
                interval_ok=False
            if not interval_ok:
                axes.append(SUBJECT_AUTHORITY_INTERVAL_MISMATCH)
            reference=observation.get("observed_evidence_ref")
            if not is_evidence_ref(reference) or reference!=identity:
                axes.append(SUBJECT_AUTHORITY_EVIDENCE_REF_MISMATCH)
        # (8) The AUTHORITATIVE verdict: the neutral A-prime primitive, which must independently
        # recompute and return the evidence identity.  `None` is a refusal, full stop.
        try:
            binding=authoritative_observation_binding(record,attestation,
                                                       source_content_digest=source_content_digest,
                                                       expected_subject_ref=subject_ref)
        except Exception:
            binding=None
        ordered=[a for a in dict.fromkeys(axes) if a in SUBJECT_AUTHORITY_AXES]
        return {"present":True,"axes":ordered,"primitive_bound":bool(binding)}
    except Exception:
        # Defensive: a lying `dict` SUBCLASS whose own `.get` raises must still refuse CLOSED
        # rather than propagating a traceback out of `build_receipt`.  No speculative per-cause axis
        # is invented; the gate itself stays the diagnosis and the primitive verdict stays refused.
        return {"present":True,"axes":[],"primitive_bound":False}
def _subject_authority_verdict(record,attestation,*,subject_ref,source_content_digest,
                               measured_stream_index,authoritative_subject_ref=None,
                               advisory=False):
    """The gating/advisory split of the diagnosed axes; NEVER raises.

    Frozen axes (absence, interval identity) always gate.  Every other per-cause axis gates by
    DEFAULT and moves to the advisory list only when the caller explicitly passes
    ``advisory=True``.  An unexplained primitive refusal (no derived axis at all) always gates, so
    advisory mode can never turn an undiagnosed refusal into a claim.
    """
    diagnosis=_subject_authority_diagnosis(record,attestation,subject_ref=subject_ref,
                                           source_content_digest=source_content_digest,
                                           measured_stream_index=measured_stream_index,
                                           authoritative_subject_ref=authoritative_subject_ref)
    if not diagnosis["present"]:
        return {"absent":True,"present_invalid":False,"gating":[SUBJECT_AUTHORITY_NOT_BOUND],
                "advisory":[],"axes":[]}
    axes=list(diagnosis["axes"])
    primitive_bound=bool(diagnosis["primitive_bound"])
    unexplained=not primitive_bound and not axes
    frozen=[a for a in axes if a in SUBJECT_AUTHORITY_FROZEN_AXES]
    others=[a for a in axes if a not in SUBJECT_AUTHORITY_FROZEN_AXES]
    if advisory and not unexplained:
        gating_axes,advisory_axes=frozen,others
    else:
        gating_axes,advisory_axes=frozen+others,[]
    invalid=bool(axes) or not primitive_bound
    gating=[]
    advisory_errors=[]
    if invalid:
        if gating_axes or unexplained or not advisory:
            gating.append(SUBJECT_AUTHORITY_INVALID)
        else:
            advisory_errors.append(SUBJECT_AUTHORITY_INVALID)
    gating.extend(gating_axes)
    advisory_errors.extend(advisory_axes)
    return {"absent":False,"present_invalid":bool(gating),"gating":gating,
            "advisory":advisory_errors,"axes":axes}
def authoritative_subject_errors(record,attestation,*,subject_ref,source_content_digest,
                                 measured_stream_index,authoritative_subject_ref=None,
                                 advisory=False):
    """The CLAIMABILITY-GATING subject-authority errors for one receipt; NEVER raises.

    Returns `[]` only when the supplied record survives the complete A-prime primitive and every
    cross-binding check.  Otherwise the first element names the FROZEN gate
    (`SUBJECT_AUTHORITY_NOT_BOUND` when the record is absent, `SUBJECT_AUTHORITY_INVALID` when it is
    present but refused) followed by the deterministically derived per-cause axes.  When
    ``advisory=True`` the non-frozen per-cause axes are NOT returned here; they are exposed
    separately as diagnostics (see `_subject_authority_verdict`).  Malformed/adversarial input
    returns errors; it never raises.
    """
    return list(_subject_authority_verdict(record,attestation,subject_ref=subject_ref,
                                           source_content_digest=source_content_digest,
                                           measured_stream_index=measured_stream_index,
                                           authoritative_subject_ref=authoritative_subject_ref,
                                           advisory=advisory)["gating"])
def build_receipt(*,candidate_sha,suite_command,passed,verifier_report_path=None,container_measurement_path=None,resource_evidence_path=None,subject_ref=None,discriminating_report_path=None,expected_verifier_attempt_id=None,control_container_path=None,fixture_container_path=None,out_dir=None,gate0_suite_executed=False,run_manifest_path=None,module_execution_path=None,authoritative_subject_record=None,subject_authority_advisory=False):
    report,re=load_persisted_json(verifier_report_path,kind="VERIFIER_REPORT");meas,me=load_persisted_json(container_measurement_path,kind="CONTAINER_MEASUREMENT");res,rr=load_persisted_json(resource_evidence_path,kind="RESOURCE_EVIDENCE");disc,de=load_discriminating_report(discriminating_report_path)
    measured_sha=meas.get("source_bytes_sha256") if isinstance(meas,dict) else None;stream=meas.get("stream_index") if isinstance(meas,dict) else None
    att,ae=verify_verifier_report(report,subject_ref=subject_ref,source_content_digest=measured_sha,stream_index=stream,expected_verifier_attempt_id=expected_verifier_attempt_id) if isinstance(report,dict) and measured_sha and subject_ref else (None,["VERIFIER_REPORT_INVALID"])
    if isinstance(meas,dict) and meas.get("duration_consistency")!="MATCH":me.append("DURATION_CONSISTENCY_NOT_MATCH")
    disc_ok,disc_errors=(False,["NO_DISCRIMINATING_VFR"])
    if isinstance(disc,dict):disc_ok,disc_errors=verify_discriminating_report(disc,expected_run_attempt=expected_verifier_attempt_id,control_path=control_container_path,fixture_path=fixture_container_path)
    res_errors=resource_consistency_errors(res) if isinstance(res,dict) else []
    # FR-09 / MAJOR-A: recompute the substance of the resource record, not merely its parseability.
    res_substance_errors=resource_evidence_substance_errors(res) if isinstance(res,dict) else []
    # FR-07: candidate identity and suite completeness derive from the EXACT persisted run manifest
    # for the exact selected candidate/attempt; a caller scalar alone can never establish identity.
    manifest=None
    if run_manifest_path and pathlib.Path(run_manifest_path).is_file():
        try:manifest=json.loads(pathlib.Path(run_manifest_path).read_text())
        except Exception:manifest=None
    cid_errors=manifest_identity_errors(manifest,candidate_sha=candidate_sha,expected_verifier_attempt_id=expected_verifier_attempt_id)
    # FR-08 / BLOCKER-6: the manifest's own load-bearing digest inventory is re-derived, not trusted.
    inventory_errors=manifest_inventory_errors(manifest) if isinstance(manifest,dict) else []
    cid_errors.extend(inventory_errors)
    # FR-07 D2: attributable suite completeness (a caller scalar is never sufficient on its own).
    # Reported as ERRORS so the suite axis survives another gate firing first.
    # Task 20: the persisted per-module execution collection is the DERIVATION source; the expected
    # module inventory is resolved from the runner's own persisted FR-08 inventory, and when it
    # cannot be resolved `module_execution_errors` skips ONLY the inventory cross-check.
    # Task 21: the load errors are surfaced too, so an unreadable/absent collection NAMES its
    # failure on the receipt rather than being silently indistinguishable from "no path given".
    module_execution,module_load_errors=load_persisted_json(module_execution_path,kind="module-execution-records") if module_execution_path else (None,[])
    suite_errors=suite_completeness_errors(manifest,att,passed,module_execution=module_execution,
                                           expected_modules=expected_module_inventory(manifest))
    cid_errors.extend(suite_errors)
    # Reported as ERRORS (not only as gates) so they survive another gate firing first.
    if expected_verifier_attempt_id is None:
        cid_errors.append("B2_EVIDENCE_ATTEMPT_UNBOUND")
    if isinstance(disc,dict) and measured_sha and disc.get("control_source_sha256")!=measured_sha:
        cid_errors.append("DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE")
    # The resource-consistency vocabulary is also reported under its FR-07 axis name (the FR-09
    # names stay authoritative and must not be renamed).
    if res_errors:
        cid_errors.append("RESOURCE_EVIDENCE_SELF_INCONSISTENT")
    # M3-OPEN-2 / A-prime (Task 4): the CALLER-supplied authoritative refinement is validated
    # through the neutral A-prime primitive plus this module's cross-binding checks.  It is
    # computed AFTER every pre-existing axis so those axes keep their exact values, placement and
    # co-reporting, and it is reported as ERRORS so the subject-authority refusal survives another
    # gate firing first.  Absence is DIAGNOSTIC-BUT-NONCLAIMABLE: the complete diagnostic receipt
    # is returned, `m3_would_be_claimable` is False, and nothing raises merely because an older
    # caller omitted the new input.
    #
    # The cross-binding is evaluated against the PRESENTED attestation (`report["attestation"]`),
    # not against the verifier seam's accepted value: "is this record the authority for that
    # observation?" is a property of the presented pair, so an authority refusal stays
    # attributable to its own cause even when the verifier seam refused first for an unrelated
    # reason.  This is not a fail-open -- the `VERIFIER_REPORT_INVALID` gate is independent and
    # fires first -- it only keeps the diagnosis causally precise.
    presented_attestation=report.get("attestation") if isinstance(report,dict) else None
    authority_verdict=_subject_authority_verdict(
        authoritative_subject_record,presented_attestation,
        subject_ref=subject_ref,source_content_digest=measured_sha,
        measured_stream_index=stream,authoritative_subject_ref=subject_ref,
        advisory=subject_authority_advisory)
    subject_authority_errors=list(authority_verdict["gating"])
    subject_authority_advisory_errors=list(authority_verdict["advisory"])
    errors=re+me+rr+ae+de+disc_errors+res_errors+res_substance_errors+module_load_errors+cid_errors+subject_authority_errors
    # The subject-authority gates are APPENDED LAST so every pre-existing blocker still names
    # `m3_blocked_by` first and no existing negative test changes its `m3_blocked_by` value.  Two
    # named gates keep the frozen vocabulary exact: absence -> SUBJECT_AUTHORITY_NOT_BOUND;
    # present-but-refused -> SUBJECT_AUTHORITY_INVALID.
    gates=[("NO_VERIFIER_REPORT",isinstance(report,dict) and not re),("NO_CONTAINER_MEASUREMENT",isinstance(meas,dict) and not me),("NO_RESOURCE_EVIDENCE",isinstance(res,dict) and not rr),("RESOURCE_FAILURE",isinstance(res,dict) and not rr and not res_errors and res.get("resource_failure") is None),("RESOURCE_EVIDENCE_NOT_SUBSTANTIVE",not res_substance_errors),("SUITE_COMPLETENESS_NOT_DERIVED",not suite_errors),("CANDIDATE_IDENTITY_UNBOUND",not cid_errors),("NO_TESTS_PASSED",isinstance(passed,int) and not isinstance(passed,bool) and passed>0),("VERIFIER_REPORT_INVALID",att is not None),("NO_DISCRIMINATING_VFR",disc_ok),("SUBJECT_AUTHORITY_NOT_BOUND",not authority_verdict["absent"]),("SUBJECT_AUTHORITY_INVALID",not authority_verdict["present_invalid"])]
    blocked=next((n for n,ok in gates if not ok),None)
    def dig(path):
        p=pathlib.Path(path) if path else None
        return hashlib.sha256(p.read_bytes()).hexdigest() if p and p.is_file() else None
    # Task 21: surface the module-execution evidence (path, load errors and the DERIVATION
    # errors) so a blocked receipt NAMES the module-evidence failure, and never reports
    # claimable while any module-evidence error is present.  `suite_errors` is the
    # SUITE_COMPLETENESS_NOT_DERIVED gate, so `blocked is None` already implies `module_errs`
    # is empty; the explicit term makes the invariant local, independent of gate ordering.
    module_errs=list(module_load_errors)+list(suite_errors)
    # M3-OPEN-2 / A-prime: the explicit `and not subject_authority_errors` conjunct makes the
    # invariant LOCAL rather than a side effect of gate ordering, exactly as `not module_errs` does.
    r={"candidate_sha":candidate_sha,"suite_command":suite_command,"tests_passed":passed,"suite_completeness_evidence":{"derived_from":"persisted_run_manifest","manifest_failures":(manifest.get("failures") if isinstance(manifest,dict) else None),"modules_executed":((manifest.get("tool_runtime_observations") or {}).get("modules_executed") if isinstance(manifest,dict) else None),"expected_total_tests":(att or {}).get("expected_total_tests"),"suite_errors":suite_errors},"verifier_report_ref":verifier_report_path,"verifier_report_digest":dig(verifier_report_path),"container_measurement_ref":container_measurement_path,"container_measurement_digest":dig(container_measurement_path),"container_source_sha256":measured_sha,"resource_evidence_ref":resource_evidence_path,"resource_evidence_digest":dig(resource_evidence_path),"verifier_attestation_id":att.get("attestation_id") if att else None,"verifier_entry_point_id":att.get("verifier_entry_point_id") if att else None,"named_input_digest":att.get("named_input_digest") if att else None,"verifier_agreement":att.get("agreement") if att else None,"verifier_independent":att.get("independent_of_producer") if att else None,"verifier_subject_refs":list(att.get("subject_assertion_refs",[])) if att else [],"claimed_subject_ref":subject_ref,"discriminating_report_ref":discriminating_report_path,"discriminating_report_digest":dig(discriminating_report_path),"discriminating_vfr_verified":disc_ok,"module_execution_ref":module_execution_path,"module_execution_digest":dig(module_execution_path),"module_execution_evidence":{"path":str(module_execution_path) if module_execution_path else None,"errors":list(module_errs)},"subject_authority_errors":subject_authority_errors,"subject_authority_advisory_errors":subject_authority_advisory_errors,"maturity_claimed":"M1_CONTRACTED","m3_would_be_claimable":blocked is None and not module_errs and not subject_authority_errors,"m3_blocked_by":blocked,"evidence_errors":errors,"provenance_scope":"structural-content-addressed (NOT cryptographic non-forgeability)","promotion_requires":"explicit owner promotion record referencing this run","non_claims":NON_CLAIMS,"NOT_OBSERVED":NOT_OBSERVED,"gate0_suite_executed":gate0_suite_executed}
    if out_dir:
        d=pathlib.Path(out_dir);d.mkdir(parents=True,exist_ok=True);(d/"receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    return r
