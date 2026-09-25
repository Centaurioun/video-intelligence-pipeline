# ROOT M — FINAL A-PRIME AUTHORITATIVE SUBJECT-BINDING CONTINUATION

RESUME THE EXISTING ROOT-M DEEPSEEK SESSION.

This is not a new Goal, not Root N, and not empirical/protected-media execution.

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Execution branch:
execution/software-architecture-completion-20260925-v1/root-m-editorial-render-qc-closure

AUTHORIZED_CONTINUATION_START_SHA:
32a587a0e1e00ecedc213a4b51afb6a9629efb42

Canonical main must remain:
72c71b7474968fa2dc88ecf9145489226a4cc986

Binding master software-completion design blob:
bd82a8a878ff28771ff57f98ad617655869c1df7

Binding master software-completion plan blob:
54a882314f2abcb3e9dacb18c0fd478837591373

OWNER-APPROVED FINAL ROOT-M DESIGN:
docs/superpowers/specs/2026-09-25-root-m-authoritative-subject-binding-final-closure-design.md

Expected design blob:
1b09a5361ca4efc18654d4a22e3045d64a01177c

OWNER-APPROVED FINAL ROOT-M IMPLEMENTATION PLAN:
docs/superpowers/plans/2026-09-25-root-m-authoritative-subject-binding-final-closure-plan.md

Expected plan blob:
829dce4682cf2eb4abf92ae96057f1556a305068

Read the approved design and approved plan in full before changing product code.

If the Root-M head, main SHA, design blob, plan blob, or binding master blobs differ, or local product changes are already present, STOP with:
GOAL_BLOCKED_AUTHORIZATION

Do not silently rebase, merge, reset, or guess.

======================================================================
1. AUTHORITY AND APPROVED ARCHITECTURE
======================================================================

Authority order:
1. this explicit owner continuation authorization;
2. approved Root-M A-prime design;
3. approved Root-M implementation plan;
4. master software-completion design/plan;
5. prior Root-M records;
6. implementation choices.

M3-OPEN-2 is inside Root-M final closure and may not be deferred.

M3-OPEN-3 remains separate shared identity-contract debt for N/O cold review unless fresh evidence proves it load-bearing.

The owner-approved architecture is final:

A_PRIME =
CANONICALLY_REVALIDATED
BYTE_BOUND
AUTHORITATIVE_REFINEMENT
CROSS_BOUND_TO_ATTESTATION

Positive receipt claimability requires all of:
- valid attestation;
- named bytes remeasured;
- endpoint membership rederived;
- authoritative refinement present;
- refinement evidence identity recomputed and valid;
- refinement subject ID canonically rederived;
- byte binding revalidated;
- caller subject, record subject and attestation subject identical;
- attestation interval identical to authoritative refinement interval;
- source and stream identity identical.

Do not re-brainstorm this architecture.

Do not replace it with:
- generic resolver;
- persisted-path readback architecture;
- receipt claimability derived from QC verdict;
- deprecation of m3_would_be_claimable;
- attestation evidence-digest projection migration.

======================================================================
2. EXECUTION METHOD
======================================================================

Execute the approved seven-task implementation plan exactly, task by task.

Use:
- TDD for every behavior change;
- systematic-debugging for unexpected failures;
- dependency-safe subagent-driven development where useful;
- fresh non-author falsification after candidate freeze;
- verification-before-completion before any terminal claim.

One active writer at a time on overlapping Gate-3 product paths.

Read-only falsification lanes may run in parallel.

Do not duplicate work merely to occupy seats.

======================================================================
3. WRITE AUTHORITY
======================================================================

Authorized product/test surfaces:
- src/gate3/refinement.py
- src/gate3/evidence.py
- src/gate3/qc.py
- src/gate3/receipt.py
- focused tests/gate3/**
- .orchestration/software-architecture-completion-20260925-v1/goals/root-m/**

Do NOT edit:
- src/vip_fvs/coordinator.py
- src/vip_fvs/cli.py
- src/vip_fvs/real_source_service.py
- src/vip_fvs/real_plan.py
- any other Root-G protected product surface
- src/gate0/**
- src/gate1/**
- src/gate2/**
- scripts/verify-workspace.sh
- canonical main
- sibling root branches

Schemas are not expected to change.

If A-prime genuinely requires an out-of-authority shared surface, STOP with:
GOAL_BLOCKED_AUTHORITY_EXTENSION_REQUIRED

======================================================================
4. HARD SAFETY BOUNDARIES
======================================================================

NO:
- protected/archive media;
- real archive execution;
- production render/export;
- provider/API/model calls;
- provider-shaped network activity;
- model download;
- dependency download/install widening;
- Gate promotion;
- destructive Git;
- force push;
- canonical main mutation.

Generated local synthetic fixtures are authorized only for software verification.

======================================================================
5. PRESERVE ACCEPTED CLOSURES
======================================================================

Do not regress:
M3_R1_ATTESTATION_EVIDENCE_DIGEST=PASS
M3_R2_OBSERVED_EVIDENCE_REF=PASS
M_R1_RECEIPT_NAMED_BYTE_STREAM_BINDING=PASS
M_R2_RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION=PASS
ROOT_G_COMPATIBILITY=PASS

Also preserve subject-set equality, verifier-attempt binding, named-input digest binding, exact stream identity, stream-tail rederivation, suite-completeness derivation, resource-evidence substance, discriminating-VFR evidence, run-manifest identity/inventory checks, evidence vocabulary, fail-closed malformed-input behavior, and source-native PTS/timebase authority.

Do not weaken old negative tests to make A-prime green.

======================================================================
6. REQUIRED TASK ORDER
======================================================================

Task 1 — Pin A-prime RED threat contract
Task 2 — Expose canonical refinement subject-ID primitive
Task 3 — Factor neutral authoritative observation-binding primitive
Task 4 — Gate receipt claimability on authoritative subject authority
Task 5 — Freeze exact Root-N caller convergence delta
Task 6 — Fresh non-author threat-cycle falsification
Task 7 — Final Root-M verification + durable handoff

Do not skip observed RED failures before production changes.

======================================================================
7. CANONICAL REFINEMENT SUBJECT ID
======================================================================

Implement the approved helper in src/gate3/refinement.py:

canonical_refinement_id(
    *,
    attempt_id: str,
    source_revision_id: str,
    stream_index: int,
    start_ticks: int,
    end_ticks: int,
    time_domain: str,
    source_content_digest: str,
) -> str | None

It must reproduce the existing producer identity formula exactly:
attempt_id + source_revision_id + stream_index + start_ticks + end_ticks + time_domain + resolved source_content_digest

It must preserve the existing persisted ref_<16 hex> identity.

Do not add new preimage fields.
Do not migrate refinement identity.
Do not duplicate this hashing formula inside receipt.py.

Use exact-type discipline and fail closed on malformed inputs.

======================================================================
8. NEUTRAL AUTHORITATIVE OBSERVATION BINDING
======================================================================

Implement the approved neutral primitive in src/gate3/evidence.py:

authoritative_observation_binding(
    record,
    attestation,
    *,
    source_content_digest: str,
    expected_subject_ref: str | None = None,
) -> str | None

Success returns the independently recomputed refinement evidence identity.
Any refusal returns None.
Malformed adversarial inputs must not raise.

It must prove:
1. record is a MEASURED refinement-like support record;
2. canonical refinement ID equals stored refinement_id;
3. expected subject, when supplied, equals canonical/stored subject;
4. refinement evidence_digest independently recomputes;
5. sanctioned is_binding_eligible / byte-authority predicate passes;
6. record source digest equals resolved source digest;
7. exactly one matching attestation observation exists;
8. exact time_domain/start/end/end_is_stream_tail identity matches;
9. exact observed_evidence_ref equals recomputed refinement evidence identity.

MATCHED support is not refinement interval authority under A-prime.

No generic resolver or caller callback.

======================================================================
9. QC SEMANTIC UNIFICATION
======================================================================

Keep public compatibility for:
gate3.qc.may_consume_for_binding_origin(...)

Make it a thin wrapper over the neutral primitive where possible.

Do not retain a divergent second implementation of interval/evidence-ref binding.

All accepted QC positive and negative semantics must remain unchanged.

======================================================================
10. RECEIPT AUTHORITY INPUT
======================================================================

Extend build_receipt with exactly one new semantic authority input:

authoritative_subject_record=None

No resolver.
No path lookup.
No persistence service.

If absent:
- include SUBJECT_AUTHORITY_NOT_BOUND;
- return diagnostic receipt;
- set m3_would_be_claimable=False;
- do not raise solely because the old caller omitted the new input.

A positive claimability path requires the supplied record to survive the full A-prime primitive.

======================================================================
11. RECEIPT CROSS-BINDING
======================================================================

Require exact agreement among:
- caller subject_ref;
- canonical rederived refinement ID;
- stored authoritative refinement_id;
- matching attestation observation refinement_id.

Require:
authoritative source_content_digest == receipt measured source digest

Require exact stream identity.

Require exact interval identity:
observation.time_domain == authoritative.time_domain
observation.start_ticks == authoritative.start_ticks
observation.end_ticks == authoritative.end_ticks
observation.end_is_stream_tail == bool(authoritative end_is_stream_tail)

Exact types only.
No numeric coercion.
No floats.
No nominal FPS.
No seconds-based boundary equivalence.

Endpoint membership and subject endpoint identity are separate mandatory predicates.

======================================================================
12. REQUIRED THREAT FAILURES
======================================================================

Fresh tests/falsification must refuse:

A. Attestation interval changed to other valid PTS members and attestation digest rehashed.

B. Authoritative refinement interval changed and refinement evidence digest rehashed while old refinement_id remains.

C. Authoritative refinement interval changed, canonical ID and digest both recomputed, but original caller/attestation subject remains selected.

D. Fully valid refinement over another byte source.

E. Fully valid refinement over another stream.

F. Missing authoritative subject record.

G. MATCHED/arbitrary record substituted for refinement authority.

H. Named byte authority deleted, changed, or no longer revalidates.

I. bool/float/subclass/coercion attacks on ticks, stream, IDs or evidence refs.

======================================================================
13. REQUIRED HONEST POSITIVE CONTROLS
======================================================================

Preserve honest A-prime success for:
- ordinary CFR source-PTS;
- VFR case where all other M3 axes permit claimability;
- audio-first container with selected video stream ordinal 1;
- stream-tail refinement;
- B-frame/composition-offset case;
- duplicate presentation PTS allowed by existing semantics;
- rational 30000/1001 timing;
- multi-subject attestation with one exact selected authoritative subject.

Use in-repo producers, not hand-authored evidence identities, wherever possible.

======================================================================
14. ROOT-N CALLER WIRING — RECORD, DO NOT IMPLEMENT
======================================================================

Root M must not edit src/vip_fvs/coordinator.py.

The coordinator already possesses the intended record as local variable:
authoritative

and already passes it into QCReport.support_records.

Freeze the exact Root-N integration delta:

caller: src/vip_fvs/coordinator.py
call: gate3.receipt.build_receipt(...)
add: authoritative_subject_record=authoritative
new resolver: NONE

Record this durably.

Root M may be terminal with this N wiring pending ONLY if omission is fail-closed:
- old caller cannot obtain m3_would_be_claimable=True;
- old caller cannot surface a false receipt-side CLAIMABLE state;
- direct Gate-3 call with honest authoritative record proves positive path;
- no unrelated regression is concealed as N wiring.

======================================================================
15. M3-OPEN-3
======================================================================

Do not enlarge authority._ATTESTATION_EVIDENCE_FIELDS.
Do not migrate all attestation digests.

Keep:
M3_OPEN_3=NON_LOAD_BEARING_SHARED_IDENTITY_CONTRACT_DEBT
ROUTE=N/O_COLD_REVIEW

If fresh falsification demonstrates a concrete load-bearing forgery surviving all independent gates, STOP with:
GOAL_BLOCKED_ARCHITECTURE_DECISION

Do not widen silently.

======================================================================
16. FRESH FALSIFICATION
======================================================================

After freezing the candidate product state, use fresh read-only lanes that did not author the repairs.

Identity-forgery lane:
- attestation interval rewrite + rehash;
- refinement interval rewrite + rehash + stale ID;
- fully recomputed alternate refinement;
- source revision rewrite;
- attempt ID rewrite;
- time-domain rewrite;
- stream rewrite.

Byte-authority lane:
- alternate bytes;
- same-shaped alternate bytes;
- alternate stream;
- deleted/changed named source;
- malformed persisted measurement authority;
- stream-tail authority mismatch.

Composition-regression lane:
- M3-R1 attacks;
- M3-R2 attacks;
- M-R1 attacks;
- M-R2 attacks;
- subject-set laundering;
- verifier-attempt mismatch;
- QC matrix;
- Root-G compatibility subset.

Honest-path lane:
all positive controls listed above.

For a confirmed load-bearing finding:
1. parent reproduces;
2. systematic-debugging;
3. RED regression;
4. minimal repair;
5. focused GREEN;
6. independent re-attack.

New architecture requirement => GOAL_BLOCKED_ARCHITECTURE_DECISION.

======================================================================
17. TEST INTERPRETATION
======================================================================

At final candidate run:
- focused A-prime tests;
- full tests/gate3;
- full tests/vip_fvs;
- frozen Root-G compatibility subset;
- whole repository tests.

If tests/vip_fvs fails only because the read-only coordinator has not supplied authoritative_subject_record:
- prove exact causal path;
- show omission is fail-closed;
- record exact test names;
- record exact N wiring;
- do not weaken A-prime.

Any unrelated failure is a Root-M blocker.

======================================================================
18. FINAL DURABLE STATE
======================================================================

Update:
.orchestration/software-architecture-completion-20260925-v1/goals/root-m/handoff.json

Preserve historical findings.

Final handoff must record:

RECEIPT_AUTHORITATIVE_SUBJECT_INPUT
AUTHORITATIVE_REFINEMENT_EVIDENCE_IDENTITY
AUTHORITATIVE_REFINEMENT_CANONICAL_SUBJECT_ID
AUTHORITATIVE_REFINEMENT_BYTE_BINDING
RECEIPT_SUBJECT_IDENTITY_CROSS_BINDING
RECEIPT_INTERVAL_IDENTITY_CROSS_BINDING
RECEIPT_SOURCE_STREAM_CROSS_BINDING
MISSING_SUBJECT_AUTHORITY_FAIL_CLOSED

M3_R1_ATTESTATION_EVIDENCE_DIGEST
M3_R2_OBSERVED_EVIDENCE_REF
M_R1_RECEIPT_NAMED_BYTE_STREAM_BINDING
M_R2_RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION
ROOT_G_COMPATIBILITY

ROOT_N_M_RECEIPT_AUTHORITY_WIRING
OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS
REMAINING_N_O_RESIDUALS

M3-OPEN-2 may not remain deferred if success is claimed.

======================================================================
19. FINAL VERIFICATION
======================================================================

At exact final product state:
1. run focused A-prime threat/positive tests;
2. run complete tests/gate3;
3. run complete tests/vip_fvs;
4. run frozen Root-G compatibility subset;
5. run whole repository tests;
6. run fresh falsification lanes;
7. parse every Root-M tracked JSON with stdlib JSON;
8. audit changed paths;
9. run secret/prohibited-artifact checks;
10. observe workspace verifier and classify branch/environment findings honestly;
11. confirm no provider/model/protected-media/production-render activity;
12. apply verification-before-completion.

No success claim based only on child reports.

======================================================================
20. SUCCESS CONDITIONS
======================================================================

Do not claim GOAL_COMPLETE unless:

ROOT_M_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE

M3_R1_ATTESTATION_EVIDENCE_DIGEST=PASS
M3_R2_OBSERVED_EVIDENCE_REF=PASS

RECEIPT_AUTHORITATIVE_SUBJECT_INPUT=PASS
AUTHORITATIVE_REFINEMENT_EVIDENCE_IDENTITY=PASS
AUTHORITATIVE_REFINEMENT_CANONICAL_SUBJECT_ID=PASS
AUTHORITATIVE_REFINEMENT_BYTE_BINDING=PASS
RECEIPT_SUBJECT_IDENTITY_CROSS_BINDING=PASS
RECEIPT_INTERVAL_IDENTITY_CROSS_BINDING=PASS
RECEIPT_SOURCE_STREAM_CROSS_BINDING=PASS
MISSING_SUBJECT_AUTHORITY_FAIL_CLOSED=PASS

PRIOR_M_R1_STREAM_BINDING=PASS
PRIOR_M_R2_ENDPOINT_MEMBERSHIP=PASS
ROOT_G_COMPATIBILITY=PASS

ROOT_N_M_RECEIPT_AUTHORITY_WIRING=PENDING_EXACT_K_CALLER_PATCH

PROTECTED_MEDIA_ACTIVITY=NONE
PRODUCTION_RENDER_ACTIVITY=NONE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO

Pending Root-N wiring is compatible with Root-M success only because the unwired caller must fail closed.

======================================================================
21. PUSH / SHA SEMANTICS
======================================================================

PRODUCT_TERMINAL_SHA = last source/test-changing commit.

FINAL_REMOTE_ROOT_M_SHA = externally observed after final non-force push and fetch read-back.

Do not use self-referential SHA bookkeeping.

On clean candidate:
- fetch origin;
- verify no unexpected remote advancement;
- non-force push;
- fetch/read back;
- prove local Root-M HEAD == remote Root-M HEAD;
- prove main unchanged.

======================================================================
22. TERMINAL RESPONSE
======================================================================

Return compactly:

STATUS=
PROGRAM_ID=software-architecture-completion-20260925-v1
ROOT_ID=root-m-editorial-render-qc-software-closure

FINAL_A_PRIME_START_SHA=32a587a0e1e00ecedc213a4b51afb6a9629efb42
PRODUCT_TERMINAL_SHA=
FINAL_REMOTE_ROOT_M_SHA=
REMOTE_DURABILITY=

RECEIPT_AUTHORITATIVE_SUBJECT_INPUT=
AUTHORITATIVE_REFINEMENT_EVIDENCE_IDENTITY=
AUTHORITATIVE_REFINEMENT_CANONICAL_SUBJECT_ID=
AUTHORITATIVE_REFINEMENT_BYTE_BINDING=
RECEIPT_SUBJECT_IDENTITY_CROSS_BINDING=
RECEIPT_INTERVAL_IDENTITY_CROSS_BINDING=
RECEIPT_SOURCE_STREAM_CROSS_BINDING=
MISSING_SUBJECT_AUTHORITY_FAIL_CLOSED=

M3_R1_ATTESTATION_EVIDENCE_DIGEST=
M3_R2_OBSERVED_EVIDENCE_REF=
M_R1_RECEIPT_NAMED_BYTE_STREAM_BINDING=
M_R2_RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION=
ROOT_G_COMPATIBILITY=

TEST_SUMMARY=
WORKSPACE_VERIFIER=
FRESH_FALSIFICATION_RESULT=

OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS=
ROOT_N_M_RECEIPT_AUTHORITY_WIRING=
REMAINING_N_O_RESIDUALS=

PROTECTED_MEDIA_ACTIVITY=NONE
PRODUCTION_RENDER_ACTIVITY=NONE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO

HANDOFF_PATH=.orchestration/software-architecture-completion-20260925-v1/goals/root-m/handoff.json

For clean terminal:
NEXT_SAFE_ACTION=OWNER_COORDINATOR_REVIEW_FINAL_ROOT_M; DO NOT_MERGE_MAIN

STOP.
