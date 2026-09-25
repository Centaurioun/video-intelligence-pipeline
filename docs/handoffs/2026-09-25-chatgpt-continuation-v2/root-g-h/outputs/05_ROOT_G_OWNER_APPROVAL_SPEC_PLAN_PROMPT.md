# DeepSeek Prompt — Root G Owner Design Approval → Spec + Implementation Plan

## TARGET SESSION

Send this prompt to the **same existing DeepSeek Root-G design session**.

Root:
`root-real-source-editorial-contract-closure`

Branch:
`execution/execution-portfolio-20260924-v1/real-source-editorial-contract-closure`

**Important:** When the owner sends this prompt directly, that act is the explicit owner approval of the Root-G design described below and authorizes only the spec/plan/documentation work expressly listed here.

It does **not** authorize product implementation.

---

CONTINUE AS THE EXISTING DEEPSEEK ROOT-G CONTROLLER.

The owner now explicitly APPROVES the bounded Root-G design, incorporating the continuation coordinator's final adjudication.

This turn is:

OWNER DESIGN APPROVAL MATERIALIZATION
→ WRITE FROZEN ROOT-G SPEC
→ USE WRITING-PLANS METHODOLOGY
→ WRITE DETAILED TDD IMPLEMENTATION PLAN
→ PUSH DOCUMENTATION-ONLY RESULT
→ STOP

NO PRODUCT CODE.
NO PRODUCT TEST IMPLEMENTATION.
NO EDIT TO `src/vip_fvs/**`.
NO EDIT TO ANY `tests/vip_fvs/**`.
NO CLI EDIT.
NO GATE3 EDIT.
NO MAIN MUTATION.
NO MERGE.
NO PROVIDER/MODEL ACTIVITY.
NO PROTECTED/ARCHIVE MEDIA.
NO REAL-MEDIA RUN.
NO GATE PROMOTION.
NO DESTRUCTIVE GIT.
NO FORCE PUSH.

## 0. METHOD

DeepSeek does not have the ChatGPT Superpowers plugin.

If the local untracked `.agents/skills` mirror exists, use trigger-appropriate methodology as read-only guidance, especially:

- `using-superpowers`
- `writing-plans`
- `verification-before-completion`

Do not track or commit `.agents/**`.

The implementation plan must follow the spirit of Superpowers `writing-plans`:

- exact files;
- bite-sized TDD tasks;
- RED → minimal GREEN → verification;
- no placeholders/TODOs;
- explicit interfaces between tasks;
- frequent bounded commits;
- self-review against the spec;
- execution remains separately unauthorized.

## 1. RE-VERIFY CURRENT AUTHORITY

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Before any write, fetch and verify:

- canonical `main`;
- Root G branch/head;
- Root D branch/head;
- bootstrap/admin branch/head;
- continuation handoff branch/head.

Read current Root-G authority/task packet from bootstrap/admin.

Read:

`handoff/chatgpt-continuation-20260925-v2`:

- `docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_G_V2_FINAL_ADJUDICATION.md`
- `docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_G_CORRECTED_DESIGN_ADJUDICATION.md`
- `docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_G_ADMIN_POST_REVIEW_UPDATE.md`

Read current code directly:

- `src/vip_fvs/real_source_service.py`
- `src/vip_fvs/real_plan.py`
- `src/vip_fvs/real_source_probe.py`
- `src/vip_fvs/refinement_adapter.py`
- `src/vip_fvs/human_decision.py`
- `src/vip_fvs/review_bundle.py`
- `src/vip_fvs/cli.py`
- `src/gate3/plan.py`
- `src/gate3/pts.py`
- `src/gate3/refinement.py`
- Root-D accepted `src/vip_fvs/editorial_plan.py`

Read the five contemplated test paths if present; for the two new paths absence is expected before implementation.

If Root-G target product blobs changed materially since the final adjudication, return:

`STATUS=ROOT_G_SPEC_PLAN_BLOCKED_STALE_TARGET`

and STOP without writing.

## 2. DESIGN APPROVED BY THIS OWNER PROMPT

The following is now owner-approved design authority for the Root-G spec.

### 2.1 Decision / plan revision binding

- A newly supplied HumanDecisionArtifact for revision N must project to `decided_on_revision == N`.
- Revision 1 must have no prior revision.
- Revision N>1 requires the immediate same-plan N-1 predecessor.
- N>1 construction routes through existing `gate3.plan.new_revision`.
- Older decisions survive only through verified prior-plan lineage; an older-target decision cannot be newly supplied for N.
- REAL lineage `supersedes` + `derived_from_refs` must survive save/load.
- Unsupported current CLI N>1 requests fail closed; Root G does not edit CLI.

### 2.2 Exact prior input type

Freeze the public extension as:

```python
build_real_edit_plan(
    bundle: ReviewBundle,
    decision: HumanDecisionArtifact,
    *,
    plan_id: str,
    plan_revision: int,
    pinned_evidence_digests: Mapping[str, str] | None = None,
    policy_decision_ref: str | None = None,
    prior_revision: EditPlanRevision | None = None,
) -> RealPlanArtifacts
```

Do not accept `RealPlanArtifacts` directly as `prior_revision`.

Caller rule:

- in-memory prior artifacts → pass `artifacts.plan`;
- sealed prior file → pass `load_real_plan(path).plan`.

A loaded revision N is sufficient as the immediate predecessor for N+1. Do not require the predecessor-of-predecessor object.

### 2.3 Temporal authority

- Locator `pts` cannot be interpreted as an exact source tick until locator `timebase_num/timebase_den` is valid and exactly rationally equivalent to measured probe timebase.
- Use integer exact arithmetic only.
- No float timebase comparison, nominal FPS, or seconds×FPS.
- Exact endpoints come only from selected-stream frame presentation evidence.
- Packet PTS cannot independently establish an exact endpoint.
- Top-level injected `pts_ticks` never confers REAL exact-boundary authority.
- Frame alias order: `best_effort_timestamp -> pts -> pkt_pts`.
- Use the first valid exact non-boolean integer or lossless integer string; malformed earlier aliases do not mask later valid aliases.
- Exactly one authoritative tick per frame.
- Preserve duplicate frame observations in evidence.
- If no selected-stream frame yields presentation PTS, fail closed.
- Compare the already-produced authoritative Gate-3 refinement `time_base` to probe timebase before ReviewBundle publication.
- Do not call a second container parser.

### 2.4 Accepted public interface delta

Record in both spec and plan:

```
id=G-REALPLAN-LINEAGE-INPUT-1
type=BACKWARD_COMPATIBLE_PUBLIC_INTERFACE_EXTENSION
surface=vip_fvs.real_plan.build_real_edit_plan
change=optional keyword-only prior_revision: EditPlanRevision | None plus N>1 lineage semantics
existing_revision1_callers=SOURCE_COMPATIBLE
cli=UNCHANGED_AND_FAILS_CLOSED_FOR_N_GT_1
```

### 2.5 Exact contemplated implementation paths

Product:

- `src/vip_fvs/real_source_service.py`
- `src/vip_fvs/real_plan.py`

Tests:

- `tests/vip_fvs/unit/test_real_source_temporal_authority.py` — NEW
- `tests/vip_fvs/unit/test_real_plan_revision_binding.py` — NEW
- `tests/vip_fvs/integration/test_real_source_prepare.py` — existing, purpose-limited fixture alignment
- `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py` — existing, purpose-limited fixture alignment
- `tests/vip_fvs/integration/test_real_preview_cli.py` — existing, purpose-limited fixture alignment

No other `tests/vip_fvs/**` path is part of the approved design.

`tests/vip_fvs/unit/test_real_source_service.py` remains read-only and outside Root-G write scope.

## 3. ADMIN AMENDMENT IS AN EXECUTION PRECONDITION, NOT A SPEC BLOCKER

The first admin normalization at:

`execution/execution-portfolio-20260924-v1/bootstrap@5e638ae816293a49891810af8d49246c92a95545`

is valid and must remain preserved.

It allocates the two new test paths only.

A separate additive admin amendment covering the three existing fixture paths may be in progress.

For this documentation turn:

- if the additive amendment is already remotely durable, cite its exact commit/path/blob in the spec and plan;
- if not yet durable, still write the spec and plan, but add a **hard execution precondition**:
  `IMPLEMENTATION_MUST_NOT_START until a higher owner/admin exact-path amendment authorizes purpose-limited Root-G edits to the three existing fixture files.`

Do not create or modify that admin record from Root G.

## 4. AUTHORIZED DOCUMENT WRITES

This owner prompt authorizes Root G to create exactly:

1. frozen design/spec:

`docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md`

2. implementation plan:

`docs/superpowers/plans/2026-09-25-root-g-real-source-temporal-revision-closure-implementation-plan.md`

Optionally, if repository convention clearly requires a durable owner-approval mirror, you may create exactly one documentation-only approval record under:

`docs/agent-runs/run-20260925-root-g-design-approval-v1/owner-design-approval.md`

Only do so if current repository convention supports it; otherwise omit it.

No other path is authorized in this turn.

## 5. SPEC REQUIREMENTS

The spec must be implementation-independent enough to remain governing authority, but mechanically precise.

It must include at least:

- authority and non-authority;
- problem statements D-PROV-1 and D-REALPLAN-1;
- exact approved temporal predicates;
- exact revision predicates;
- `prior_revision: EditPlanRevision | None`;
- load-then-extend rule;
- exact refusal taxonomy intended by design;
- exact five-test-path scope;
- fixture-contract alignment;
- public interface delta;
- serialization/readback invariants;
- no second parser;
- no packet/top-level-pts exact endpoint authority;
- evidence-class discipline;
- VFR rule;
- source immutability;
- CLI limitation;
- admin amendment execution precondition if still pending;
- explicitly rejected alternatives and reconsideration triggers;
- no export/Gate promotion authority.

Do not turn implementation details such as helper function names into normative requirements unless the behavior depends on them.

## 6. IMPLEMENTATION PLAN REQUIREMENTS

Use the writing-plans methodology.

Start the plan with the required style:

```
# Root G Real-Source Temporal + Revision Closure Implementation Plan

> For agentic workers: REQUIRED SUB-SKILL: use subagent-driven development or executing-plans; all behavior changes use TDD.

Goal:
Architecture:
Tech Stack:
Spec:
Global Constraints:
Review Focus:
```

Then define bite-sized tasks.

The plan must be executable by an engineer with no hidden context.

### Required task decomposition

At minimum separate these independently reviewable tasks:

1. **Temporal locator contract tests**
   - new temporal-authority test file;
   - RED cases for missing/malformed/mismatched/equivalent locator timebase;
   - packet-only/top-level-pts rejection;
   - frame alias fallback and duplicate evidence cases.

2. **Temporal production implementation**
   - minimal `real_source_service.py` changes;
   - no duplicate parser;
   - early authoritative-refinement/probe check;
   - authoritative published timebase.

3. **Generated fixture alignment**
   - exact three existing fixture files only;
   - add real SearchHit temporal fields;
   - #1/#2 explicit frame presentation records;
   - #3 locator 1/25 fields;
   - no unrelated cleanup.

4. **Revision-binding RED tests**
   - new revision-binding test file;
   - rev1/no-prior;
   - rev1/prior refuses;
   - rev2/no-prior refuses;
   - rev2 immediate prior + target2 succeeds;
   - rev2 + target1 refuses;
   - skipped revision/different plan/scope mismatch refuses;
   - save/load lineage;
   - load revision then build next revision.

5. **Revision production implementation**
   - exact `prior_revision: EditPlanRevision | None`;
   - Root-D-equivalent guards;
   - use `new_revision`;
   - preserve/restore `supersedes` and `derived_from_refs`;
   - validate loaded lineage;
   - no envelope-key expansion;
   - CLI unchanged.

6. **Focused regression + full authorized suite**
   - exact commands;
   - expected pass/fail states;
   - no network/model/provider/real media;
   - workspace verifier result treated independently, not engineered to EXIT 0.

7. **Review and completion gates**
   - requesting-code-review before integration;
   - verification-before-completion;
   - remote durability;
   - no main merge or Gate promotion.

Each task must contain:

- exact files;
- exact interface consumed/produced;
- failing test code or exact test body skeleton sufficient to implement;
- exact pytest command;
- expected RED reason;
- minimal GREEN change;
- exact verification command;
- commit command/message.

No placeholders.
No "write tests for the above".
No broad refactor.

## 7. TDD / EXECUTION AUTHORITY WARNING INSIDE THE PLAN

The plan itself must state clearly:

```
PLAN_APPROVAL_DOES_NOT_AUTHORIZE_IMPLEMENTATION.
A separate explicit owner implementation authorization is mandatory.
The five-path test authority must be remotely durable before any test write.
```

If the three existing fixture-path admin amendment remains pending, Task 0 / Global Constraints must make it a hard preflight.

## 8. SELF-REVIEW BEFORE COMMIT

Before committing docs:

- compare every spec requirement to a plan task;
- scan for TBD/TODO/placeholders;
- verify all function/type names against current code;
- verify no unauthorized path appears in any task;
- verify `prior_revision` is consistently `EditPlanRevision | None`;
- verify the plan includes load→`.plan`→next-revision;
- verify no plan task edits CLI/Gate3/human-decision/schema/Root-D product files;
- verify no task grants implementation authority;
- `git diff --check`;
- verify changed-path scope.

## 9. COMMIT / PUSH

If checks pass:

- commit only the authorized documentation paths on the Root-G branch;
- push normally;
- never force push;
- independently fetch/read the remote branch and docs back;
- report exact commit and blob SHAs.

Do not merge to main.

## 10. REQUIRED TERMINAL OUTPUT

Return:

```
STATUS=ROOT_G_SPEC_PLAN_READY_FOR_OWNER_REVIEW

OWNER_DESIGN_APPROVAL_SOURCE=THIS_OWNER_PROMPT
CURRENT_MAIN_SHA=
START_ROOT_G_SHA=
FINAL_REMOTE_ROOT_G_SHA=
CURRENT_ADMIN_SHA=

SPEC_PATH=
SPEC_BLOB_SHA=
PLAN_PATH=
PLAN_BLOB_SHA=
OWNER_APPROVAL_RECORD_PATH=
OWNER_APPROVAL_RECORD_BLOB_SHA=

ADMIN_THREE_FIXTURE_AMENDMENT_STATUS=
IMPLEMENTATION_PRECONDITION=

DESIGN_STATUS=APPROVED
PLAN_STATUS=READY_FOR_OWNER_REVIEW
IMPLEMENTATION_AUTHORIZED=false

CHANGED_PATHS=
FOCUSED_READ_ONLY_VERIFICATION=
REMOTE_DURABILITY_VERIFIED=YES/NO
MAIN_MUTATED=NO
PRODUCT_OR_TEST_PATHS_MUTATED=NO
FORCE_PUSH_USED=NO
GATE_PROMOTION=NONE

OPEN_PROBLEMS=
NEXT_SAFE_ACTION=
```

Expected next safe action:

- owner reviews the written implementation plan;
- admin exact-path amendment must be durable before execution if still pending;
- only then may a separate explicit owner prompt authorize TDD implementation.

STOP after documentation-only spec/plan work.
