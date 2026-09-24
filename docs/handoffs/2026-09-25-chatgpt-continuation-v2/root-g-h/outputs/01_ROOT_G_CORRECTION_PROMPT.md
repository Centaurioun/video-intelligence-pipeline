# DeepSeek Prompt — Root G Corrected Design

## TARGET SESSION

**Send this prompt to the EXISTING DeepSeek Root-G design chat/session** that produced:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/02_ROOT_G_DESIGN_RESULT.md`

Root:
`root-real-source-editorial-contract-closure`

Branch:
`execution/execution-portfolio-20260924-v1/real-source-editorial-contract-closure`

This prompt is **design-correction only**.

It may be sent immediately, in parallel with the separate admin-authority normalization task.

---

CONTINUE AS THE EXISTING DEEPSEEK ROOT-G DESIGN CONTROLLER.

Your first design was useful but was not approved. It contains two load-bearing corrections and one ownership prerequisite.

This turn is strictly:

REPOSITORY RE-VERIFICATION  
→ CORRECTIVE BRAINSTORMING  
→ IMPROVED SIX-CYCLE DESIGN REFINEMENT  
→ CORRECTED OWNER-REVIEWABLE ROOT-G DESIGN

NO IMPLEMENTATION.
NO PRODUCT CODE.
NO TEST FILE CREATION.
NO SPEC.
NO IMPLEMENTATION PLAN.
NO BRANCH/WORKTREE CREATION.
NO MAIN MUTATION.
NO MERGE.
NO PROVIDER/MODEL ACTIVITY.
NO PROTECTED/ARCHIVE MEDIA.
NO REAL-MEDIA RUN.
NO GATE PROMOTION.
NO DEPENDENCY/MODEL DOWNLOAD.
NO DESTRUCTIVE GIT.
NO FORCE PUSH.

## 0. METHOD

DeepSeek does not have the ChatGPT Superpowers plugin.

If the local untracked `.agents/skills` mirror exists, use trigger-appropriate methodology as **read-only guidance**, especially:

- `using-superpowers`
- `brainstorming`

Do not commit `.agents/**`.

Repository authority outranks methodology.

## 1. RE-VERIFY CURRENT REPOSITORY STATE

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Before reasoning, independently fetch/verify:

- canonical `main`;
- this Root-G branch/head;
- bootstrap/admin branch/head;
- frozen Root-D branch/head;
- current Root-G task packet and owner authority;
- current Root-D state/handoff carrying D-PROV-1 and D-REALPLAN-1.

Read current canonical authority:

- `AGENTS.md`
- `docs/INDEX.md`
- `docs/project/00_PROJECT_CHARTER.md`
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
- `docs/project/STATE_MAINTENANCE_PROTOCOL.md`
- `docs/architecture/CANONICAL_CONTRACTS.md`
- `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`

Read the fresh continuation-coordinator results from:

branch:
`handoff/chatgpt-continuation-20260925-v2`

files:

- `docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-1/INDEPENDENT_G_H_ASSESSMENT.md`
- `docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/FINAL_G_H_SYNTHESIS.md`

You may also read the reconciliation branch's current Root-G ruling now; the earlier bias gate has already been satisfied by the continuation coordinator.

Read current source directly, especially:

- `src/vip_fvs/real_source_service.py`
- `src/vip_fvs/real_source_probe.py`
- `src/vip_fvs/real_plan.py`
- `src/vip_fvs/refinement_adapter.py`
- `src/vip_fvs/human_decision.py`
- `src/vip_fvs/review_bundle.py`
- `src/vip_fvs/cli.py`
- `src/gate3/pts.py`
- `src/gate3/container.py`
- `src/gate3/refinement.py`
- `src/gate3/plan.py`
- Root-D's accepted `src/vip_fvs/editorial_plan.py`
- `experiments/persistent_local_index/search.py`

Do not rely on your prior answer where it conflicts with current repository evidence.

If the target G product blobs have materially changed from the evidence used by the final synthesis, report
`STATUS=ROOT_G_CORRECTION_BLOCKED_STALE_TARGET`
with exact SHAs and STOP.

## 2. CURRENT AUTHORITY BOUNDARY

Root G remains design-only.

Expected governing state, to verify:

`implementation_authorized=false`

Root G has contemplated/reserved product surfaces:

- `src/vip_fvs/real_source_service.py`
- `src/vip_fvs/real_plan.py`

and contemplated exact future tests:

- `tests/vip_fvs/unit/test_real_source_temporal_authority.py`
- `tests/vip_fvs/unit/test_real_plan_revision_binding.py`

The two test paths currently have/had a higher-recorded ownership conflict with Root D's broad `tests/vip_fvs/**` claim.

A separate fresh admin session may be materializing an additive owner normalization.

For THIS design turn:

- if that normalization already exists remotely, read and cite it;
- if it does not yet exist, continue the design correction but mark implementation blocked on it;
- do not create or modify the authority record yourself.

## 3. REQUIRED CORRECTION G-Q1 — REAL PLAN REVISION AUTHORITY

Your prior answer was internally inconsistent because it said both:

- exact `decision.target_plan_revision == plan_revision` is always required; and
- a decision targeted at revision 1 may itself authorize revision 2.

Correct this.

The accepted Root-D bridge provides the current strongest implementation precedent and must be explicitly evaluated:

`src/vip_fvs/editorial_plan.py::build_edit_plan`

It requires:

1. the newly supplied decision binds the selected refinement;
2. `decision.decided_on_revision == plan_revision`;
3. revision 1 has no prior revision;
4. revision N>1 requires the immediate prior revision;
5. prior revision has the same `plan_id` and revision N-1;
6. the prior plan is advanced through `gate3.plan.new_revision`.

Unless a higher authority clearly contradicts this, the corrected Root-G design should mirror these semantics for the REAL path.

### Required semantic ruling

The corrected design must state clearly:

- A **newly supplied** HumanDecisionArtifact used to construct REAL revision N must target N exactly.
- Revision N>1 must not be emitted as an orphan.
- An older decision may survive in revision N only through the verified prior-plan lineage; it is not acceptable as the newly supplied authority for N.
- Revision 1 must refuse a supplied prior revision.
- Revision N>1 must require the immediate same-plan N-1 predecessor.
- The REAL serialization/readback contract must preserve the authoritative lineage rather than validate it during build and silently drop it on save/load.
- Any caller surface that requests N>1 but cannot supply the immediate prior plan must fail closed until a separately authorized interface change exists.

The current Root-G write scope does NOT include `src/vip_fvs/cli.py`.

Therefore do not solve missing prior-plan CLI input by widening Root G.

Explicitly determine whether the two reserved Root-G modules are sufficient to:
- enforce the constructor predicate;
- preserve lineage in the current REAL plan envelope/readback;
- fail closed for unsupported N>1 call paths.

If not sufficient, record a precise produced contract delta / authority need rather than reaching into an unauthorized file.

### Do not use equality-only as a complete fix

A bare check:

`decision.target_plan_revision == plan_revision`

does not by itself close the version-chain defect if `plan_revision > 1` can still be constructed without a prior revision.

## 4. REQUIRED CORRECTION G-Q2 — D-PROV-1

Your prior answer overstated the absence of a probe-vs-byte-measured timebase comparison.

Current data flow must be traced precisely.

The continuation review found:

- `real_source_probe.py` independently measures selected-stream probe timebase;
- `refinement_adapter.py` calls `parse_iso_bmff_timing` and builds the authoritative Gate-3 `PtsTable` from measured media timescale/presentation PTS;
- Gate-3 refinement records that measured `time_base`;
- `real_plan.py::_load_authoritative_refinement` already compares the sealed authoritative record `time_base` with the ReviewBundle refinement summary/probe-derived timebase and refuses mismatch.

So:

**Do not propose a second independent `parse_iso_bmff_timing` call inside Root G merely to recreate a measurement that the authoritative refinement path already produced.**

The corrected design must close these three actual seams.

### G-Q2.A — locator timebase vs probe timebase

`SearchHit` carries:

- `pts`
- `timebase_num`
- `timebase_den`

Before a locator `pts` can be interpreted as a source tick for exact refinement candidacy, its declared timebase must be valid and exactly rationally equivalent to the measured probe timebase.

Use exact integer rational equivalence, e.g. cross multiplication with positive validated integers.

Do not use float comparison.

Do not use nominal FPS.

Do not use seconds conversion.

Missing/malformed/non-positive locator timebase must fail closed when the locator PTS is being used for exact source-tick selection.

Define the exact refusal vocabulary in the design; do not silently recycle an unrelated failure code if that would hide the cause.

### G-Q2.B — frame/presentation vs packet evidence

Current `_observed_pts` merges frame presentation aliases and packet PTS, then collapses them through a sorted set.

That must not be the authority source for exact presentation endpoints.

The corrected design must distinguish:

- authoritative endpoint-candidate PTS derived from **frame/presentation evidence** for the selected stream;
- packet PTS as corroborative/diagnostic evidence only.

A packet-only tick must not independently establish an exact edit/refinement endpoint.

If an identical numeric tick is independently present in frame/presentation evidence, it is eligible because of the frame/presentation observation, not because packet evidence was promoted.

You may retain a broad helper for compatibility/diagnostics if it is no longer used to confer endpoint authority.

Do not remove duplicate source observations merely for convenience if doing so would affect later exact temporal semantics; distinguish candidate-set membership from ordered measured presentation evidence.

### G-Q2.C — earlier probe vs authoritative-refinement consistency

After Root G receives the already produced authoritative Gate-3 refinement record, compare its measured `time_base` against the probe timebase **before ReviewBundle publication**.

This is earlier fail-closed validation and defense-in-depth.

It is not evidence that the downstream REAL-plan comparison was absent.

Use the already produced authoritative refinement output/evidence; no duplicate parser.

Specify whether the comparison should use exact rational equivalence rather than raw unreduced tuple equality, and justify it mechanically.

## 5. EVIDENCE-DISCIPLINE CASES TO FALSIFY

Your corrected design must actively test itself against at least these cases:

### Revision cases

1. revision 1 + decision target 1 + no prior → potentially valid;
2. revision 1 + prior supplied → refuse;
3. revision 2 + decision target 2 + no prior → refuse;
4. revision 2 + immediate prior revision 1 + new decision target 2 → potentially valid;
5. revision 2 + immediate prior revision 1 + newly supplied decision target 1 → refuse;
6. revision 3 + prior revision 1 → refuse;
7. prior different `plan_id` → refuse;
8. save/load of revision >1 → lineage must remain verifiable;
9. CLI/current caller requests revision >1 without prior-plan input → fail closed, not orphan.

### Temporal cases

10. locator timebase exactly equals probe → eligible for further checks;
11. locator timebase rationally equivalent but unreduced → define correct exact behavior;
12. locator/probe mismatch with same numeric PTS value → refuse before reinterpretation;
13. locator timebase missing/malformed → refuse exact-selection use;
14. packet-only PTS → cannot establish authoritative endpoint;
15. same tick present in frame + packet → frame observation supplies authority;
16. probe vs already byte-measured authoritative refinement timebase mismatch → refuse before ReviewBundle publication;
17. semantic timestamp → candidate context only, never exact cut authority;
18. VFR → never `seconds × nominal FPS`.

## 6. WRITE-DOMAIN / OWNERSHIP CASE

Do not minimize the test-path conflict by citing older narrower lane behavior.

Current authority ordering controls.

The corrected design must say:

- Root G may not write either proposed test until the higher owner/admin normalization is remotely durable **and** later implementation authority is explicit;
- only the two exact future test paths may be normalized to G;
- no other `tests/vip_fvs/**` path is implied;
- no Root-D product file becomes writable by G.

## 7. IMPROVED SIX-CYCLE CORRECTION

Run six explicit Builder → Critic/Falsifier → Refinement cycles:

### Cycle 1 — authority and code re-verification
rebuild current facts; falsify stale assumptions.

### Cycle 2 — revision-model alternatives
compare:
- equality-only;
- lineage-only;
- exact new-decision + immediate lineage;
- revision-1-only REAL scope.

Reject any option that cannot satisfy current authority/invariants without hidden scope widening.

### Cycle 3 — temporal-authority alternatives
compare:
- locator↔probe only;
- frame-only endpoint authority only;
- early authoritative-refinement↔probe check only;
- combined bounded closure.

Attempt to falsify each against the 18 cases above.

### Cycle 4 — serialization/caller surface
trace build → save → load and CLI/caller semantics; prove lineage is not silently lost and unsupported revision paths fail closed.

### Cycle 5 — ownership / safety / dependency
test exact Root-G write domain, admin normalization dependency, provider/media/Gate prohibitions and downstream compatibility.

### Cycle 6 — corrected final design
produce the minimum bounded design that closes both D-PROV-1 and D-REALPLAN-1 without duplicate measurement or authority widening.

Preserve rejected alternatives and reconsideration triggers.

## 8. REQUIRED OUTPUT

Return an owner-reviewable corrected design in this exact top-level shape:

```
STATUS=ROOT_G_CORRECTED_DESIGN_READY_FOR_OWNER_REVIEW

CURRENT_MAIN_SHA=
CURRENT_ROOT_G_SHA=
CURRENT_ROOT_D_SHA=
CURRENT_ADMIN_SHA=

CURRENT_G_TASK_PACKET_BLOB_SHA=
CURRENT_G_AUTHORITY_BLOB_SHA=
ADMIN_NORMALIZATION_STATUS=
ADMIN_NORMALIZATION_REF=
IMPLEMENTATION_AUTHORIZED=false

SIX_CYCLE_SUMMARY=

G_Q1_FINAL_RULE=
G_Q1_PRIOR_REVISION_RULE=
G_Q1_SERIALIZATION_RULE=
G_Q1_UNSUPPORTED_CALLER_RULE=

G_Q2_LOCATOR_PROBE_RULE=
G_Q2_FRAME_PACKET_RULE=
G_Q2_AUTHORITATIVE_REFINEMENT_PROBE_RULE=
G_Q2_RATIONAL_TIMEBASE_RULE=

EXACT_REFUSAL_CASES=
REQUIRED_FUTURE_TESTS=
FUTURE_WRITE_DOMAIN=
UNAUTHORIZED_SURFACES=
PRODUCED_CONTRACT_DELTAS=
OPEN_PROBLEMS=
REJECTED_ALTERNATIVES=
RECONSIDERATION_TRIGGERS=

ARCHITECTURE_CLASSIFICATION=BOUNDED | ARCHITECTURAL
OWNER_APPROVAL_REQUIRED=YES
SPEC_WRITING_AUTHORIZED=false
IMPLEMENTATION_PLAN_AUTHORIZED=false
IMPLEMENTATION_AUTHORIZED=false
```

Do not write the design into the repository in this turn.
Do not implement it.
Do not write a spec or plan.
STOP after the corrected design response.
