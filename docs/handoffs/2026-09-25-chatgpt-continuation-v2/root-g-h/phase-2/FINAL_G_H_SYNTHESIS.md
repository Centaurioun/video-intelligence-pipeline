# Phase 2 — Final Root-G / Root-H Synthesis

**Date:** 2026-09-25  
**Branch:** `handoff/chatgpt-continuation-20260925-v2`  
**Phase-1 independent assessment:** `root-g-h/phase-1/INDEPENDENT_G_H_ASSESSMENT.md`  
**Method:** Superpowers brainstorming + comparative Improved Six-Cycle Builder → Critic/Falsifier → Refinement  
**Scope:** design/authority synthesis only; no G/H product implementation, no Gate promotion, no canonical-main integration

## 1. Final status

```
FINAL_G_H_SYNTHESIS=READY
NEW_PORTFOLIO_REQUIRED=NO
FRESH_REPLACEMENT_ROOT_G_REQUIRED=NO
FRESH_REPLACEMENT_ROOT_H_REQUIRED=NO

COMMON_ADMIN_AUTHORITY_NORMALIZATION_REQUIRED=YES

ROOT_G_NEXT_ACTION=CORRECT_EXISTING_ROOT_G_DESIGN_SESSION
ROOT_G_CORRECTION_CAN_RUN_IN_PARALLEL_WITH_ADMIN_NORMALIZATION=YES
ROOT_G_IMPLEMENTATION_AUTHORIZED=NO

ROOT_H_NEXT_ACTION=CORRECT_EXISTING_ROOT_H_DESIGN_SESSION_AFTER_ADMIN_NORMALIZATION
ROOT_H_IMPLEMENTATION_AUTHORIZED=NO

SPEC_WRITING_AUTHORIZED_BY_THIS_SYNTHESIS=NO
IMPLEMENTATION_PLAN_WRITING_AUTHORIZED_BY_THIS_SYNTHESIS=NO
PRODUCT_CODE_OR_TEST_WRITES_AUTHORIZED_BY_THIS_SYNTHESIS=NO
```

The smallest coherent path is **not another portfolio expansion**. G and H already exist as design-only roots on the correct base. Their first designs contain repairable load-bearing errors. The shared missing prerequisite is a narrow owner/admin authority normalization, not another execution root.

## 2. Evidence compared

Phase 2 compared four independent/partly independent evidence streams:

1. the fresh Phase-1 repository-first assessment written before bias-gated material was opened;
2. the original portfolio-expansion prompt/result that created G/H as candidates;
3. the prior ChatGPT partial falsification notes;
4. post-Phase-1 reconciliation-branch conclusions, especially the durable Root-G corrected-design hold.

The comparison materially increased confidence because the independent Phase-1 findings reproduce the most important prior falsifications without having seen them first.

### Converged findings

| Topic | Independent Phase 1 | Prior material / reconciliation | Final synthesis |
|---|---|---|---|
| G-Q1 revision semantics | original G internally contradictory | prior ChatGPT + reconciliation found same contradiction | fresh decision for revision N must target N; revision >1 requires immediate prior-plan lineage; older decisions survive only through that lineage |
| G D-PROV locator timebase | locator timebase is ignored before locator PTS use | original portfolio result identified locator↔probe defect | require exact rational locator↔probe equivalence before interpreting locator PTS |
| G byte-measured timebase | downstream REAL-plan path already compares authoritative Gate-3 timebase with probe summary | prior ChatGPT + reconciliation independently found second parser unnecessary | no duplicate container parser; compare the already produced authoritative refinement timebase before ReviewBundle publication |
| G frame/packet mixing | mixed set is a real evidence-role defect | original expansion + reconciliation agree | exact endpoint authority must come from frame/presentation evidence; packet PTS may corroborate only |
| G tests ownership | current owner record explicitly preserves conflict | prior ChatGPT + reconciliation agree | exact two test-path reservations must be normalized by higher owner/admin authority before any G test write |
| H stale verifier | hard-coded Gate-0 allowlist is false for current repo | all evidence agrees | replace with fail-closed authority-aware source-boundary model later, after corrected design approval |
| H historical vs current authority | must be distinct | prior ChatGPT independently found same | historical source-presence admission and current write authority are separate predicates |
| H old schema | absent later boolean cannot retroactively mean unauthorized | prior ChatGPT agrees | explicit positive historical authority remains valid; explicit false remains hard denial of current writes |
| H bootstrap ref freshness | local named ref cannot prove remote freshness offline | prior ChatGPT agrees | verifier reports exact locally resolved authority commit/digests; remote freshness is an external sync precondition / NOT_OBSERVED in offline run |
| H embedded grants | manual grant table would recreate stale allowlist | prior ChatGPT agrees | only parser/schema constants may be embedded; authorization facts must derive from authority preimage |
| H result shape | historical status can be provenance, not third overall verdict | prior ChatGPT agrees | overall verifier remains PASS/FAIL; per-path historical classification is informational only |

## 3. Root G final design ruling

```
ROOT_G_DESIGN_DISPOSITION=CORRECTION_REQUIRED_IN_EXISTING_SESSION
ROOT_G_ARCHITECTURE_CLASSIFICATION=BOUNDED
ROOT_G_IMPLEMENTATION_AUTHORIZED=NO
```

### G-Q1 — revision binding

The Root-D bridge is the clearest already-implemented semantic precedent:

- the newly supplied decision must bind the selected refinement;
- `decision.decided_on_revision == plan_revision`;
- revision 1 must not have a prior revision;
- revision N>1 requires the immediate prior revision with the same `plan_id` and revision N-1;
- the prior plan is advanced through `gate3.plan.new_revision`.

The REAL path must be designed to preserve the same version-chain semantics unless a higher architecture decision explicitly narrows REAL planning to revision 1 only.

Therefore:

1. A decision object newly supplied to construct revision N must target N exactly.
2. Revision N>1 cannot be emitted as an orphan.
3. Older decisions may remain present only because they are inherited through the verified prior-plan lineage; an older-target decision must not be passed as the new authority for N.
4. REAL-plan serialization/readback must preserve whatever lineage fields become authoritative; a design that validates a prior object during construction but silently drops the lineage on save/load is incomplete.
5. The current CLI has no prior-plan input. Until separately designed/authorized, a request to create `plan_revision > 1` through a surface that cannot supply the immediate prior plan must fail closed rather than fabricate lineage. Root G has no authority to widen `src/vip_fvs/cli.py`.

### G-Q2 — temporal authority

D-PROV-1 has three bounded closure requirements:

1. **Locator coordinate check:** before locator `pts` is interpreted as a source tick, `SearchHit.timebase_num/timebase_den` must be present/valid and exactly rationally equivalent to the measured probe timebase. Use integer rational equality; no floats, nominal FPS, or seconds conversion.
2. **Endpoint evidence role:** exact half-open source-PTS endpoints must be selected from measured frame/presentation evidence. Packet PTS may be retained as corroboration/diagnostic provenance but cannot independently create presentation-boundary authority.
3. **Early cross-measurement consistency:** after Root G receives the already byte-measured Gate-3 authoritative refinement record, its measured `time_base` must be checked against the probe timebase before publishing the ReviewBundle. Do not call a second independent container parser merely to recreate information already produced by the authoritative refinement path.

The downstream `real_plan.py::_load_authoritative_refinement` comparison remains useful defense-in-depth; the corrected service design prevents an internally inconsistent review bundle from being published in the first place.

### G ownership gate

The higher current owner record explicitly records the Root-D broad `tests/vip_fvs/**` vs Root-G exact-test reservation conflict. Historical narrower lane behavior does not override that current owner record.

The common admin normalization must allocate only:

- `tests/vip_fvs/unit/test_real_source_temporal_authority.py`
- `tests/vip_fvs/unit/test_real_plan_revision_binding.py`

to Root G as exact-path ownership/reservations **without changing `implementation_authorized=false`**. No other `tests/vip_fvs/**` path is transferred.

### Root G sequencing

The existing Root-G design session should be corrected, not replaced. That correction is design-only and can run **in parallel** with the admin authority normalization because the semantic corrections do not depend on the normalization record's byte shape. Root-G implementation remains blocked until both:

- corrected design is separately owner-approved; and
- the exact test-path ownership normalization is remotely durable.

No spec or implementation plan should be written yet.

## 4. Root H final design ruling

```
ROOT_H_DESIGN_DISPOSITION=CORRECTION_REQUIRED_IN_EXISTING_SESSION_AFTER_ADMIN_NORMALIZATION
ROOT_H_ARCHITECTURE_CLASSIFICATION=BOUNDED_AFTER_ADMIN_NORMALIZATION
ROOT_H_IMPLEMENTATION_AUTHORIZED=NO
```

H's first design correctly identifies a stale verifier but needs a better authority model. The corrected design should consume a higher, additive owner/admin normalization instead of inventing historical legitimacy inside `scripts/verify-workspace.sh`.

### H authority model

The corrected design must distinguish:

#### A. Historical source-presence authority

This answers:

> Is this already-tracked source path legitimately present because an explicit owner/admin authority admits a frozen historical source state or accepted root output?

It is not a write grant.

The cleanest baseline mechanism is an **explicit owner-authorized exact source snapshot** anchored to a specific trusted commit/tree. Exact path membership in that frozen tree may count as historical presence only because the new owner record explicitly says it does. The rule is not "whatever exists on main is authorized".

For post-baseline accepted root outputs, the normalization may cite exact frozen heads/task packets/handoffs as historical authority preimages. Schema evolution must not turn the absence of a later boolean into a retroactive denial.

#### B. Current implementation write authority

This answers:

> May this root create/modify this source path now?

This requires current positive authority from the applicable owner/task-packet chain. Explicit `implementation_authorized=false` is a hard denial. Reservations alone are not write authority.

A historical path that is valid to exist is therefore not automatically valid for a new root to modify.

### H authority source and freshness semantics

The verifier should derive authority from repository/admin authority artefacts, not maintain a second hand-edited source allowlist.

For branches without local portfolio metadata:

1. resolve the configured/local admin authority ref/commit using Git data already present locally;
2. validate the required authority artefacts and their internal anchors;
3. report the exact resolved admin commit plus consumed authority digests;
4. fail closed if the ref/artifact/schema is absent, malformed, internally inconsistent, or does not authorize the path;
5. do **not** claim that the locally resolved named ref is current with the remote unless an external synchronization step has supplied that evidence.

Thus remote freshness is outside the offline verifier and remains `NOT_OBSERVED` when no fetch/sync evidence exists.

### H source enumeration

The corrected H design should replace `find ... -print -quit` source discovery with complete deterministic enumeration. It must cover tracked and relevant untracked source files, normalize path segments safely, evaluate every source path, and produce deterministic diagnostics.

Existing branch/main, reference-pack, prototype-env, secret/network and other verifier checks remain independent. H's objective is source-authorization truth, **not EXIT 0**.

### H reporting

Overall workspace result remains PASS/FAIL. A path may carry an informational provenance classification such as historical/current-authorized, but no third path classification may grant future writes and no third overall verifier verdict is required.

### H README drift

README drift is real but is not required to solve the source-authorization predicate unless the corrected H design proves a direct machine dependency. Default disposition: separate reconciliation/ENABLE concern, not Root-H product scope.

### Root H sequencing

Unlike G, H's corrected design should wait for the additive admin normalization to become remotely durable, because H's parser/authority contract should be designed against the **actual higher-authority artefact**, not an imagined future schema.

Then the existing Root-H design session should be corrected. No replacement Root H is justified.

## 5. Common admin authority normalization

```
COMMON_ADMIN_ACTION=ADDITIVE_AUTHORITY_NORMALIZATION
TARGET=EXISTING_EXECUTION_PORTFOLIO_V1_BOOTSTRAP_ADMIN_BRANCH
NEW_PORTFOLIO=NO
PRODUCT_IMPLEMENTATION=NO
```

This is the only shared predecessor that requires a fresh administrative DeepSeek session.

The admin task should create the smallest additive owner-authority record necessary to close the governance ambiguity while preserving history. It must not rewrite `root-expansion-authorization-20260924-v1.json` or `root-expansion-authorization-20260925-v2.json`.

Required semantics:

1. **Frozen historical source baseline:** explicitly admit an exact source-tree/path snapshot at a trusted commit as historical source presence. Membership must be evaluated against that frozen preimage, not current worktree existence and not a wildcard future grant.
2. **Historical root authority normalization:** record/cite the positive preimages that make accepted pre/current-portfolio root source outputs legitimate historical presence despite schema evolution. Do not infer authorization from a missing/new boolean.
3. **Current-write distinction:** state mechanically that historical presence does not confer current write authority; explicit false remains false; reservations are not writes.
4. **Root-G exact test ownership:** resolve only the two exact new G test-path reservations against Root D's older broad test glob, with no transfer of the remainder and no implementation authorization.
5. **H consumption anchor:** provide a canonical authority-record reference from the existing admin authority namespace/manifest so H can consume it without inventing a new product-side governance manifest.
6. **Offline freshness limitation:** specify that a verifier can attest only to the exact locally resolved admin commit/artifacts; remote freshness requires separate synchronization evidence.
7. **No scope widening:** no source wildcard authorization, no main mutation, no product paths, no branch cleanup, no Gate promotion.

The admin normalization may update the bootstrap manifest additively to reference the new record. Existing G/H task packets need not be rewritten merely to erase historical text; a higher owner record may explicitly supersede only the conflicting ownership/authority interpretation while preserving those packets as historical design inputs.

## 6. Why no new portfolio / fresh G/H roots

A new portfolio would add anchor, manifest, worktree and convergence ceremony without solving a technical dependency. G and H are already materialized on the intended base and have stable target blobs.

Fresh replacement design roots would discard useful context without removing the defects. The first G/H reports are not irrecoverably confused; they contain correct reconnaissance plus a small number of load-bearing interpretation errors. Targeted correction is lower-risk and faster.

Reconsider fresh replacement only if a correction session:

- refuses the higher ruling and repeats the same contradiction;
- cannot bind to current repository authority;
- proposes unauthorized path/scope widening;
- or its branch/session provenance is no longer recoverable.

## 7. Comparative Improved Six-Cycle synthesis

### Cycle 1 — Independent/prior evidence reconciliation

**Builder:** Compared Phase-1 claims with the original expansion design, prior ChatGPT falsification notes and reconciliation branch.  
**Critic/Falsifier:** Searched specifically for confirmation bias: whether prior notes merely repeated the same mistaken interpretation. The Root-D bridge code independently supplies exact revision semantics; `real_plan.py` independently supplies the existing downstream timebase cross-check.  
**Refinement:** Retained only claims supported by repository code/authority. Prior materials increase confidence but are not the authority basis.

### Cycle 2 — Next-action option generation

**Builder:** Considered: new portfolio; fresh G/H roots; direct implementation; specs/plans now; common admin amendment; corrections to existing G/H sessions; H-only governance redesign.  
**Critic/Falsifier:** New portfolio/fresh roots add ceremony; direct implementation violates `implementation_authorized=false`; specs/plans would jump the required design-approval gate; H cannot self-authorize history.  
**Refinement:** One admin normalization + targeted existing-session corrections is the minimum sufficient set.

### Cycle 3 — Dependency and sequencing falsification

**Builder:** Treated the admin normalization as a common predecessor for implementation.  
**Critic/Falsifier:** Asked whether it must also serialize all design work. G's semantic corrections do not depend on the final normalization schema; H's authority-parser design does.  
**Refinement:** Run **admin normalization and G design correction in parallel**. Start H correction only after the admin record is durable. This shortens wall-clock time without speculative product work.

### Cycle 4 — Contract/adversarial falsification

**Builder:** Re-tested G revision lineage, locator/probe coordinates, byte-measured timebase, packet/frame roles, and H baseline/history/current-write/freshness cases.  
**Critic/Falsifier:** Tested orphan revision N>1, stale decision reused as new authority, equivalent rational timebases with unreduced tuples, packet-only tick, malformed/missing locator timebase, locally stale admin ref, old packet schema without boolean, explicit false G/H reservations, and new untracked source path.  
**Refinement:** G needs exact fresh-decision + immediate lineage semantics and rational timebase checks; H needs frozen-preimage historical admission plus separate positive current-write proof.

### Cycle 5 — Authority/safety/wall-clock

**Builder:** Mapped each required write to its authority owner.  
**Critic/Falsifier:** Root G cannot resolve its own test ownership; Root H cannot create historical authority; neither can mutate main or self-upgrade implementation authority.  
**Refinement:** Fresh admin session owns only additive admin metadata. Existing G/H sessions remain design-only. No product writer is launched.

### Cycle 6 — Final composition and handoff

**Builder:** Composed three actionable prompts: admin normalization, Root-G correction, Root-H correction.  
**Critic/Falsifier:** Checked each prompt for hidden implementation, Gate promotion, protected media/provider activity, main merge, destructive Git, stale-SHA assumptions, and duplicate work.  
**Refinement:** Final order:
1. start fresh admin authority-normalization session;
2. concurrently send correction prompt to existing Root-G design session;
3. after admin record is remotely durable, send correction prompt to existing Root-H design session;
4. return the three DeepSeek results for independent owner/coordinator review;
5. only after explicit approval write specs/plans and later authorize TDD implementation.

## 8. Rejected alternatives and reconsideration triggers

### Rejected

- **Direct Root-G implementation now:** prohibited by current task packet/owner authority.
- **Direct Root-H implementation now:** prohibited and would require H to invent missing historical authority.
- **New portfolio:** no separate anchor/resource/convergence need.
- **Fresh replacement G/H roots now:** no evidence existing sessions are unrecoverable.
- **Second independent container parser in G:** redundant and risks dual measurement semantics.
- **Equality-only G revision fix:** leaves orphan revision >1 possible.
- **Lineage-only G revision fix:** permits a newly supplied stale-target decision to authorize a later revision.
- **Packet PTS as exact presentation authority:** violates evidence-role separation.
- **H current-write predicate as universal historical predicate:** retroactively breaks older legitimate roots.
- **H "whatever exists" historical allowlist:** self-authorizing and fail-open.
- **H fixed full-manifest digest + moving named ref as permanent freshness scheme:** legitimate owner amendments would look stale; offline remote freshness still unproven.
- **Manual embedded authorization table:** recreates hard-coded allowlist drift.
- **README repair folded into H by default:** unnecessary scope expansion.

### Reconsider if

- owner explicitly freezes REAL plans to revision 1 only;
- a higher Gate-3 architecture decision changes the Root-D immediate-prior semantics;
- a governing spec requires an independent second temporal measurement before bundle publication;
- owner requires cryptographically authenticated external authority rather than trusted local Git/admin refs;
- the admin normalization cannot represent historical source admission without a genuinely new shared governance surface;
- G/H target blobs materially change before correction;
- existing G/H sessions cannot follow the corrected authority.

## 9. Actionable prompt files

The final prompts are stored under:

- `root-g-h/outputs/00_ADMIN_AUTHORITY_NORMALIZATION_PROMPT.md`
- `root-g-h/outputs/01_ROOT_G_CORRECTION_PROMPT.md`
- `root-g-h/outputs/02_ROOT_H_CORRECTION_PROMPT.md`

They deliberately do not authorize G/H product implementation.

## 10. Terminal coordinator conclusion

```
VERIFIED:
  Phase-1 independent result remotely durable before bias-gated reads.
  G/H target blobs stable at current main/G/H/D evidence used here.
  Root-G first design has two load-bearing corrections.
  Root-H first design requires historical/current authority separation.
  Existing G/H implementation remains unauthorized.

PENDING:
  additive admin authority normalization;
  corrected Root-G design;
  corrected Root-H design;
  owner approval of corrected designs;
  later specs/plans and implementation authorization.

NOT_OBSERVED:
  any G/H implementation result;
  any protected/real-media validation;
  provider/model activity;
  Gate promotion;
  canonical-main integration.

BLOCKED:
  Root-G product/test writes until design approval + exact test ownership + separate implementation authority.
  Root-H product/test writes until admin normalization + corrected design approval + separate implementation authority.
```
