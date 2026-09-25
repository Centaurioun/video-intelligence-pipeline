# DeepSeek Prompt — Root H Corrected Design

## TARGET SESSION

**Send this prompt to the EXISTING DeepSeek Root-H design chat/session** that produced:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/04_ROOT_H_DESIGN_RESULT.md`

Root:
`root-workspace-verifier-authorization`

Branch:
`execution/execution-portfolio-20260924-v1/workspace-verifier-authorization`

**Do not send this prompt until the separate admin-authority normalization task has completed and its commit is remotely durable.**

This prompt is **design-correction only**.

---

CONTINUE AS THE EXISTING DEEPSEEK ROOT-H DESIGN CONTROLLER.

Your first design correctly falsified the stale Gate-0-only source allowlist, but its authority model needs correction.

This turn is strictly:

REPOSITORY RE-VERIFICATION  
→ READ THE NEW HIGHER ADMIN NORMALIZATION  
→ CORRECTIVE BRAINSTORMING  
→ IMPROVED SIX-CYCLE DESIGN REFINEMENT  
→ CORRECTED OWNER-REVIEWABLE ROOT-H DESIGN

NO IMPLEMENTATION.
NO `scripts/verify-workspace.sh` EDIT.
NO TEST FILE CREATION.
NO README EDIT.
NO NEW GOVERNANCE MANIFEST.
NO SPEC.
NO IMPLEMENTATION PLAN.
NO BRANCH/WORKTREE CREATION.
NO MAIN MUTATION.
NO MERGE.
NO PROVIDER/MODEL ACTIVITY.
NO PROTECTED/ARCHIVE MEDIA.
NO GATE PROMOTION.
NO DESTRUCTIVE GIT.
NO FORCE PUSH.

## 0. METHOD

DeepSeek does not have the ChatGPT Superpowers plugin.

If the local untracked `.agents/skills` mirror exists, use trigger-appropriate methodology as **read-only guidance**, especially:

- `using-superpowers`
- `brainstorming`

Do not track or commit `.agents/**`.

Repository authority outranks methodology.

## 1. REQUIRED PRECONDITION — ADMIN NORMALIZATION

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Bootstrap/admin branch:
`execution/execution-portfolio-20260924-v1/bootstrap`

Before doing any Root-H design work, fetch the live admin branch and locate the additive authority record produced by the common normalization task.

Expected filename candidate:

`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/source-presence-and-g-test-ownership-normalization-20260925-v1.json`

Do not assume the filename if the live manifest points to a different owner-authorized normalization record.

Verify:

- the bootstrap/admin manifest references the record;
- the record is remotely durable;
- it distinguishes historical source presence from current write authority;
- it defines an exact frozen source-baseline preimage rather than a future wildcard;
- it preserves explicit `implementation_authorized=false` for G/H;
- it states reservations are not write authority;
- it states offline/local-ref freshness limits.

If no such valid higher owner/admin normalization is remotely durable:

```
STATUS=ROOT_H_CORRECTION_BLOCKED_ADMIN_NORMALIZATION
IMPLEMENTATION_AUTHORIZED=false
```

Return the exact missing/conflicting refs and STOP.

Root H must not invent the missing authority itself.

## 2. RE-VERIFY CURRENT REPOSITORY STATE

After the admin precondition passes, independently verify:

- canonical `main`;
- Root-H branch/head;
- bootstrap/admin branch/head;
- Root-H task packet and owner authority;
- the exact new normalization record + blob SHA;
- current `scripts/verify-workspace.sh` blob.

Read canonical authority:

- `AGENTS.md`
- `docs/INDEX.md`
- `docs/project/00_PROJECT_CHARTER.md`
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
- `docs/project/STATE_MAINTENANCE_PROTOCOL.md`
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`
- `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`

Read the continuation coordinator's independent/final results from:

branch:
`handoff/chatgpt-continuation-20260925-v2`

files:

- `docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-1/INDEPENDENT_G_H_ASSESSMENT.md`
- `docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/FINAL_G_H_SYNTHESIS.md`

Read current verifier source directly:

- `scripts/verify-workspace.sh`

Read the historical/current task packets, owner records, frozen handoffs/accepted heads that the new normalization cites.

Do not infer authority from file existence.

If `scripts/verify-workspace.sh` has materially changed from the reviewed hard-coded Gate-0-only source-boundary behavior, return
`STATUS=ROOT_H_CORRECTION_BLOCKED_STALE_TARGET`
with exact SHAs and STOP.

## 3. CORRECT THE CORE AUTHORITY MODEL

Your prior design treated a later `implementation_authorized` marker too much like a universal historical truth predicate.

That is incorrect.

The corrected design must model **two different questions**.

### A. HISTORICAL_SOURCE_PRESENCE_AUTHORIZED

Question:

> Is this already-present/tracked source path legitimately present because higher authority admits an exact frozen source preimage or accepted historical root output?

Properties:

- historical presence is positive provenance;
- it must come from the new higher admin normalization and the exact preimages that record cites;
- current worktree existence is never enough;
- a later schema field being absent from an older positive authority record is not by itself a revocation;
- historical presence grants no new write permission.

### B. CURRENT_IMPLEMENTATION_WRITE_AUTHORIZED

Question:

> Is this root currently allowed to create/modify this source path?

Properties:

- requires current positive authority from the applicable owner/task-packet chain;
- explicit `implementation_authorized=false` is a hard denial;
- reservation alone is a denial of actual write authority;
- historical presence does not imply current write authority;
- an accepted terminal root's frozen historical output does not imply that root may continue writing.

Do not collapse A and B into one boolean.

## 4. FROZEN BASELINE SEMANTICS

The admin normalization is expected to owner-admit an exact frozen `src` preimage at a trusted commit/tree.

The corrected verifier design must use that record exactly as authorized.

A baseline path is historically authorized only if its normalized Git path is an exact member of the owner-authorized frozen source tree/preimage.

This is not equivalent to:

- `src/**`;
- "the path exists on main";
- "the directory already exists";
- "the file is tracked somewhere";
- "the current worktree contains it".

The authority is the explicit owner normalization + exact frozen Git preimage.

Define how Root H would mechanically enumerate/query that preimage using local Git data without network dependence.

Do not require the baseline source bytes to be copied into Root H.

## 5. POST-BASELINE ROOT OUTPUTS

The normalization may cite older task packets, accepted handoffs/heads and explicit owner records for source paths added after the baseline.

Design a fail-closed projection that can distinguish:

1. frozen historical accepted output;
2. current authorized root write;
3. current design-only/reservation state;
4. unauthorized source path.

Do not require every historical record to contain fields that did not exist in its schema generation.

Do require positive proof from the schema that actually governed that root.

An old record with no later boolean is not automatically authorized; it is only authorized if its actual old authority semantics positively establish the relevant action/scope.

An explicit later false is always a current-write denial.

## 6. AUTHORITY PREIMAGE — NO SECOND HAND-EDITED ALLOWLIST

The corrected Root-H design must **not** replace the old hard-coded Gate-0 allowlist with a new manually maintained table of source prefixes in `verify-workspace.sh`.

Safe embedded content may include:

- parser/schema constants;
- record-type identifiers;
- expected stable field names;
- exact portfolio/admin ref naming rules if higher authority freezes them.

Authority facts — which roots/paths are authorized — must derive mechanically from the higher owner/admin authority preimage.

If you propose a derived in-memory table, it must be reconstructed each run from the authority records and frozen Git preimages. It must not contain independently maintained path grants.

## 7. ADMIN REF / DIGEST / FRESHNESS SEMANTICS

Correct the named-ref + pinned-full-manifest tension from your first design.

Required design semantics:

1. Root H may resolve a configured/local bootstrap/admin Git ref or exact commit that exists locally.
2. It must record/report the exact resolved commit SHA.
3. It must validate the required authority records and record/report their blob digests.
4. If the ref/record/schema is missing, malformed, internally inconsistent or unsupported → fail closed.
5. A local named ref does **not** prove it equals the current remote ref when no fetch/sync evidence exists.
6. An offline verifier must not claim remote freshness.
7. Remote freshness is an external synchronization precondition and is `NOT_OBSERVED` inside an offline run unless supplied by separate evidence.
8. Do not pin the entire mutable authority snapshot in a way that makes every legitimate owner amendment require a source-code edit merely to avoid `AUTHORITY_DIGEST_MISMATCH`.
9. If immutable schema/record-type identities require pins, distinguish those stable pins from mutable owner-state digests.

Design the exact authority-source interface accordingly.

Do not add network access to `verify-workspace.sh`.

Do not weaken or modify its existing `gh`/network-related check in this design.

## 8. SOURCE ENUMERATION — COMPLETE AND DETERMINISTIC

The current source-boundary check uses first-match behavior:

`find ... -print -quit`

The corrected design must specify complete deterministic source discovery.

It must account for:

- tracked source files;
- relevant untracked source files that would otherwise bypass a tracked-only check;
- deterministic ordering;
- path normalization;
- exact segment matching;
- symlink/path-alias considerations if material to the shell implementation;
- paths with spaces/newlines or other shell-hostile names;
- zero silent first-match truncation.

The verifier must evaluate **every** relevant source path and emit deterministic diagnostics.

Do not solve this by authorizing the entire `src` tree.

## 9. RESULT SEMANTICS

The workspace verifier remains an overall conventional:

PASS / FAIL

gate.

It may report per-path provenance such as:

- historical-authorized presence;
- current-authorized write/source;
- unauthorized.

But `AUTHORIZED_HISTORICAL` is not a third overall success state and never grants writes.

Do not alter canonical evidence classes. These are authorization/provenance states, not new assertion-level evidence classes.

## 10. PRESERVE ALL UNRELATED VERIFIER CHECKS

Root H's objective is:

**make the source-authorization check truthful and fail-closed.**

It is **not**:

"make `verify-workspace.sh` exit 0 on every execution branch".

Do not weaken, delete, bypass or reinterpret unrelated checks, including:

- branch/main check;
- reference-pack integrity/materialization;
- prototype env check;
- secret handling/scans;
- `gh`/network/auth check;
- other existing safety checks.

If another check still fails after a future H implementation, that is an independent result.

## 11. README DRIFT

The repository has/had stale README language associated with the old Phase-0 assumption.

Do not automatically include README edits in Root H.

Default corrected disposition:

`README_DRIFT=SEPARATE_RECONCILIATION_OR_ENABLE_CONCERN`

Only bring README into H if you can prove the machine source-authorization predicate cannot be made correct without it **and** higher write authority includes those exact files.

The current Root-H write reservation is `scripts/verify-workspace.sh`, not README scope.

## 12. REQUIRED ADVERSARIAL CASES

The corrected design must falsify itself against at least:

1. exact path in owner-authorized frozen source baseline → historical presence accepted;
2. path absent from baseline but merely present now → not authorized from existence;
3. older root with positive old-schema task-packet/authority but no later boolean → evaluate positive old preimage, not automatic denial;
4. old record with no positive scope proof → deny;
5. G/H `implementation_authorized=false` → current write denied;
6. reservation-only path → current write denied;
7. terminal accepted root path → historical presence may be valid, future write not implied;
8. active root path inside positively authorized current domain → current authorization may be valid;
9. path outside that domain → deny;
10. missing normalization record → fail closed;
11. malformed record → fail closed;
12. unknown schema/record type → fail closed;
13. local admin ref resolves but no remote sync evidence → run may report local anchor; remote freshness NOT_OBSERVED;
14. named ref legitimately advances to a new valid owner normalization → verifier can consume new state without source-code path-grant edit;
15. unauthorized extra source path alongside many authorized paths → deterministic full scan must find it;
16. two unauthorized paths → deterministic diagnostics cover both or a documented deterministic complete policy; no inode-order first-hit behavior;
17. tricky shell filename/path → no word-splitting authorization bypass;
18. no portfolio metadata on the current product branch → read through the explicit local admin ref/commit contract, not branch-local invention.

## 13. IMPROVED SIX-CYCLE CORRECTION

Run six explicit Builder → Critic/Falsifier → Refinement cycles.

### Cycle 1 — authority reconstruction
reconstruct current new admin normalization, H packet, historical preimages; challenge stale assumptions.

### Cycle 2 — authorization-model alternatives
compare:
- current-write-only;
- historical-path wildcard;
- exact frozen baseline + historical accepted outputs + separate current write;
- manually embedded declaration.

Reject fail-open or retroactive models.

### Cycle 3 — authority-source/freshness alternatives
compare:
- mutable named ref + fixed full snapshot pin;
- unpinned named ref with false remote-freshness claim;
- exact local resolved ref/commit + validated authority record digests + external freshness precondition;
- product-side duplicated manifest.

Choose the smallest fail-closed model.

### Cycle 4 — enumeration/adversarial shell behavior
design complete deterministic tracked+untracked discovery and challenge path parsing/ordering/alias cases.

### Cycle 5 — contract/safety/write-domain
prove unrelated verifier checks stay unchanged; H does not self-authorize; no README/product/governance scope leak.

### Cycle 6 — corrected final design
compose the minimum bounded implementation design that consumes the actual new admin authority record and requires no new architecture decision.

Preserve rejected alternatives and reconsideration triggers.

## 14. REQUIRED OUTPUT

Return an owner-reviewable corrected design in this exact top-level shape:

```
STATUS=ROOT_H_CORRECTED_DESIGN_READY_FOR_OWNER_REVIEW

CURRENT_MAIN_SHA=
CURRENT_ROOT_H_SHA=
CURRENT_ADMIN_SHA=
CURRENT_H_TASK_PACKET_BLOB_SHA=
CURRENT_H_AUTHORITY_BLOB_SHA=
ADMIN_NORMALIZATION_REF=
ADMIN_NORMALIZATION_BLOB_SHA=
IMPLEMENTATION_AUTHORIZED=false

SIX_CYCLE_SUMMARY=

HISTORICAL_SOURCE_PRESENCE_RULE=
CURRENT_IMPLEMENTATION_WRITE_RULE=
FROZEN_BASELINE_MEMBERSHIP_RULE=
POST_BASELINE_HISTORICAL_RULE=
EXPLICIT_FALSE_RULE=
RESERVATION_RULE=

AUTHORITY_REF_RESOLUTION_RULE=
AUTHORITY_DIGEST_RULE=
REMOTE_FRESHNESS_RULE=

SOURCE_ENUMERATION_RULE=
PATH_MATCHING_RULE=
UNTRACKED_SOURCE_RULE=
DIAGNOSTIC_ORDER_RULE=

OVERALL_VERDICT_MODEL=PASS_FAIL
PER_PATH_PROVENANCE_MODEL=

UNCHANGED_VERIFIER_CHECKS=
README_DRIFT_DISPOSITION=

ADVERSARIAL_CASE_RESULTS=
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

If the new admin record is insufficient to support a truthful fail-closed design without inventing authority:

```
STATUS=ROOT_H_BLOCKED_ADMIN_AUTHORITY_INSUFFICIENT
```

and identify the exact missing predicate. Do not repair admin authority from Root H.

Do not write the corrected design into the repository in this turn.
Do not implement it.
Do not write a spec or plan.
STOP after the corrected design response.
