# ROOT L — FINAL L2-R6b SYMLINK / FILESYSTEM-INDIRECTION CONFINEMENT CONTINUATION

RESUME THE EXISTING ROOT-L DEEPSEEK SESSION.

This is NOT a new Goal.
This is NOT a new architecture.
This is a bounded continuation of the already-approved L2-R6 path-confinement requirement.

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Execution branch:
execution/software-architecture-completion-20260925-v1/root-l-gate2-reliability-completion

AUTHORIZED_CONTINUATION_START_SHA:
07f0f16b4bf66c55135c21ddfbb2e2c7789d2368

Canonical main must remain:
72c71b7474968fa2dc88ecf9145489226a4cc986

Binding owner/coordinator review:
docs/handoffs/software-architecture-completion-20260925-v1/reviews/ROOT_L_OWNER_COORDINATOR_REVIEW_SYMLINK_CONFINEMENT_REMEDIATION_REQUIRED.md

Expected review blob:
604ee31ace78e71a33aa0369fa327ea6ed79eea1

Binding previous Root-L remediation review remains:
docs/handoffs/software-architecture-completion-20260925-v1/reviews/ROOT_L_OWNER_COORDINATOR_REVIEW_BOUNDED_SUBSTRATE_REMEDIATION_REQUIRED.md

Read the new owner/coordinator review in full before changing product code.

If Root-L remote != authorized start, main changed, or the review blob differs:
STOP with GOAL_BLOCKED_AUTHORIZATION.

Do not rebase, merge, reset, force push, or infer wider authority.

======================================================================
1. CURRENT ADJUDICATION
======================================================================

The previous bounded remediation is substantially accepted.

Accepted unless regressed:
- L2-R0 machine-readable state;
- L2-R1 stale DEF-4 xfail removal;
- L2-R2 short append fail-closed;
- L2-R3 post-commit mirror classification;
- L2-R4 cross-generation serialization;
- L2-R5 late-refusal identity preservation;
- lexical/token L2-R6 confinement including FL2-D1/FL2-D2;
- Tasks 6–11;
- unchanged K public-interface digest.

Root L is NOT terminal because one load-bearing L2-R6 dimension remains:

L2-R6b FILESYSTEM INDIRECTION / SYMLINK CONFINEMENT.

Also correct the previous terminal bookkeeping:
the actual product commit before this continuation is
7255e14cbc31b45d1eece7081fa2329f2d0ebaa6

The previously reported
7255e14c763379effce65bf49019857e4c625a43
does not exist.

======================================================================
2. ROOT CAUSE — DO NOT GUESS
======================================================================

The current shared validate_joined_generation_root() is intentionally filesystem-free.

It proves:
- generation_id is one portable lexical path component;
- direct textual traversal/absolute/drive/UNC forms are refused.

It does NOT prove the managed filesystem path is not redirected by an already-existing symlink.

Concrete vulnerable state:

index_root/
  generations/
    <valid-generation-id> -> /outside

Current index_inputs path:
1. lexical validator accepts valid id;
2. generation_paths(...).lock becomes symlinked-child/writer.lock;
3. WriterLock parent.mkdir(..., exist_ok=True) accepts the directory symlink;
4. os.open(..., O_CREAT) follows the parent;
5. /outside/writer.lock is created.

The same generation paths can subsequently redirect manifest/database/vector/thumb/staging writes.

A minimal Python reproduction of the same mkdir+O_CREAT semantics confirmed the outside file creation.

The frozen L2-R6 owner contract requires:
- any managed generation join that resolves outside index_root/generations/<one component> must refuse;
- refusal creates no out-of-root artifact.

Therefore the current state is not terminal.

======================================================================
3. REQUIRED BEHAVIOR
======================================================================

Preserve all current lexical rules.

Add the missing filesystem-indirection dimension:

SAFE_GENERATION_JOIN =
LEXICAL_SINGLE_COMPONENT
AND
FILESYSTEM_INDIRECTION_CONFINED

Before deriving or acquiring the generation writer lock:
- reject a pre-existing managed generations directory symlink that redirects the managed subtree;
- reject a pre-existing selected generation child symlink;
- reject a selected generation child symlink even when it aliases another sibling inside generations.

open_or_create_generation must independently reassert the same rule before identity-bearing generation writes.

Refusal must:
- be typed/deterministic;
- create no new artifact outside the explicit operator index root;
- leave the external symlink target byte/tree snapshot unchanged;
- not adopt another generation through an alias.

Do NOT redefine the explicit operator-supplied index_root itself in this task.

Do NOT widen into a hostile-concurrent-filesystem / dirfd / openat redesign unless the bounded fix cannot satisfy the existing contract. If race-free defense against another process replacing directories between check and use becomes necessary, STOP with:
GOAL_BLOCKED_ARCHITECTURE_DECISION

======================================================================
4. TDD — REQUIRED RED TESTS FIRST
======================================================================

NO production change before observing the new tests fail for the expected reason.

Add focused tests under the already-authorized persistent_local_index test surfaces.

Required RED cases:

A. index_inputs generation-child symlink escape
- create index_root/generations/<valid-id> as symlink to an external temporary directory;
- snapshot external target;
- call index_inputs with the honest valid GenerationSpec;
- current code must demonstrate the vulnerability / fail the desired assertion;
- final expected behavior: typed refusal, external target unchanged, no external writer.lock/manifest/db/vector/thumb/staging artifact.

B. direct open_or_create_generation generation-child symlink escape
- same setup;
- expected final behavior: typed refusal, external target unchanged.

C. managed generations-directory symlink escape
- create index_root/generations -> external directory;
- exercise index_inputs and direct open as appropriate;
- expected: typed refusal before any managed generation artifact is created in external target.

D. sibling alias
- create a real sibling generation directory;
- create selected <valid-id> as symlink to that sibling;
- expected: refusal, no adoption/mutation of sibling identity.

E. positive controls
- absent generation child with honest derived 64-hex id still initializes;
- honest existing real generation directory still resumes;
- existing lexical escape cases remain refused;
- original FL2-D1/FL2-D2 tests remain green.

The tests must exercise real filesystem symlinks on the current host where supported.
If a platform cannot create symlinks, report NOT_OBSERVED for that platform rather than fabricating evidence.

======================================================================
5. IMPLEMENTATION CONSTRAINTS
======================================================================

Use systematic-debugging and fix the root cause, not just WriterLock symptoms.

Prefer one shared decision primitive so indexer and storage cannot drift.

Allowed product files remain only those already granted for L2-R6:
- experiments/persistent_local_index/model_space.py
- experiments/persistent_local_index/storage.py
- experiments/persistent_local_index/indexer.py
- directly relevant persistent_local_index tests
- directly relevant tests/gate2 only if necessary
- Root-L durable state

tests/vip_fvs/adversarial/test_k_resume_determinism.py remains purpose-limited to the prior L2-R1 xfail conversion; do not edit it for this bug.

Do NOT edit:
- search.py;
- K coordinator/adapters;
- src/gate0/**;
- src/gate1/**;
- Root-G product;
- Root-H/shared workspace verifier;
- sibling roots;
- main.

No dependency additions.

Do not change scientific identities, dataclass public fields, wire identifiers, or public signatures unless the existing L2-R6 contract is otherwise impossible. If the K public-interface digest changes, stop and surface the exact reason rather than hiding it.

======================================================================
6. IMPORTANT NON-GOALS
======================================================================

Do not:
- build a general sandbox;
- harden arbitrary user-owned filesystem paths unrelated to managed generation descendants;
- add destructive cleanup of attacker/pre-existing symlinks;
- unlink or rewrite the external symlink target;
- invent automatic recovery/migration;
- broaden the declared power-loss envelope;
- fix RES-L2-1/2/3/4 unless directly required;
- fix DELTA-L-3, DELTA-L-4, or DEF-8 here.

Refusal, not cleanup, is the default.

======================================================================
7. FRESH FALSIFICATION AFTER FIX
======================================================================

Use at least one fresh read-only/non-author lane that did not author the fix.

Attack:
1. child symlink -> external absolute target;
2. child symlink -> sibling inside generations;
3. generations dir symlink -> external target;
4. dangling child symlink;
5. honest real child directory;
6. honest absent child;
7. lexical ../ absolute slash backslash drive UNC NUL forms;
8. direct open_or_create_generation;
9. index_inputs pre-lock path.

Check:
- no outside artifacts;
- no external-target mutation;
- no alias adoption;
- no regression in L2-R4 locking;
- no regression in L2-R5 identity preflight;
- no regression in same-generation DEF-4;
- no regression in normal K substrate behavior.

If the fresh lane finds a new load-bearing defect:
parent reproduces -> systematic debugging -> RED -> minimal fix -> GREEN -> independent re-attack.

No architecture improvisation.

======================================================================
8. VERIFICATION
======================================================================

At exact final product state run:

- focused new symlink-confinement tests;
- experiments/persistent_local_index/tests;
- tests/gate2;
- tests/vip_fvs;
- frozen Root-K interface digest tool at least three consecutive times;
- whole repository tests;
- Root-L JSON parse audit;
- scope audit;
- secret/prohibited-artifact checks;
- workspace verifier as applicability evidence.

All unexplained failures are blockers.

The workspace verifier's known historical Root-H subtree-grant mismatch may remain routed to Root N only if it is unchanged and no new unauthorized path appears.

======================================================================
9. REQUIRED TERMINAL STATE
======================================================================

Do not claim terminal unless all previous accepted conditions still pass and:

GENERATION_ID_LEXICAL_CONFINEMENT=PASS
GENERATION_FILESYSTEM_INDIRECTION_CONFINEMENT=PASS
PRELOCK_SYMLINK_ESCAPE=REFUSED
DIRECT_OPEN_SYMLINK_ESCAPE=REFUSED
GENERATIONS_DIR_SYMLINK_ESCAPE=REFUSED
GENERATION_SIBLING_ALIAS=REFUSED
OUT_OF_ROOT_ARTIFACTS_ON_REFUSAL=NONE

K_PUBLIC_INTERFACE_DIGEST_BEFORE=
K_PUBLIC_INTERFACE_DIGEST_AFTER=
K_DIGEST_UNCHANGED=true

OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE

INFRASTRUCTURE_ADOPTION=NONE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
PROTECTED_MEDIA_ACTIVITY=NONE
REAL_WORKLOAD_RUN=NO
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO

======================================================================
10. SHA / HANDOFF CORRECTION
======================================================================

Correct the historical bookkeeping in the durable handoff.

Do not reuse the nonexistent SHA.

For this continuation:
- SYMLINK_CONTINUATION_START_SHA=07f0f16b4bf66c55135c21ddfbb2e2c7789d2368
- PRE_SYMLINK_PRODUCT_TERMINAL_SHA=7255e14cbc31b45d1eece7081fa2329f2d0ebaa6
- PRODUCT_TERMINAL_SHA=<new last source/test-changing commit>
- FINAL_REMOTE_ROOT_L_SHA=<externally observed after non-force push/fetch>

Do not attempt a self-referential SHA inside its own commit.

======================================================================
11. PUSH / TERMINAL RESPONSE
======================================================================

Non-force push only.
Fetch/read back after push.
Prove main unchanged.

Return:

STATUS=
PROGRAM_ID=software-architecture-completion-20260925-v1
ROOT_ID=root-l-gate2-reliability-software-completion

SYMLINK_CONTINUATION_START_SHA=07f0f16b4bf66c55135c21ddfbb2e2c7789d2368
PRE_SYMLINK_PRODUCT_TERMINAL_SHA=7255e14cbc31b45d1eece7081fa2329f2d0ebaa6
PRODUCT_TERMINAL_SHA=
FINAL_REMOTE_ROOT_L_SHA=
REMOTE_DURABILITY=

GENERATION_ID_LEXICAL_CONFINEMENT=
GENERATION_FILESYSTEM_INDIRECTION_CONFINEMENT=
PRELOCK_SYMLINK_ESCAPE=
DIRECT_OPEN_SYMLINK_ESCAPE=
GENERATIONS_DIR_SYMLINK_ESCAPE=
GENERATION_SIBLING_ALIAS=
OUT_OF_ROOT_ARTIFACTS_ON_REFUSAL=

L2_R0_MACHINE_READABLE_STATE=
L2_R1_STALE_XFAIL=
L2_R2_SHORT_VECTOR_APPEND=
L2_R3_POST_COMMIT_MIRROR=
L2_R4_CROSS_GENERATION_SERIALIZATION=
L2_R5_LATE_REFUSAL=
L2_R6_GENERATION_ID_CONFINEMENT=

DEF4_SINGLE_WRITER_INIT=
TASK_6_FAULT_RECOVERY=
TASK_7_DECISION_REDUCER=
TASK_8_EVIDENCE_BUNDLE=
TASK_9_INDEPENDENT_VERIFIER=
TASK_10_SYNTHETIC_PROTOCOL=
TASK_11_FINAL_PROOF=

K_PUBLIC_INTERFACE_DIGEST_BEFORE=
K_PUBLIC_INTERFACE_DIGEST_AFTER=

TEST_SUMMARY=
WORKSPACE_VERIFIER=
FRESH_FALSIFICATION_RESULT=

OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS=
REMAINING_N_O_RESIDUALS=

INFRASTRUCTURE_ADOPTION=NONE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
PROTECTED_MEDIA_ACTIVITY=NONE
REAL_WORKLOAD_RUN=NO
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO

HANDOFF_PATH=.orchestration/software-architecture-completion-20260925-v1/goals/root-l/handoff.json

For clean terminal:
NEXT_SAFE_ACTION=OWNER_COORDINATOR_REVIEW_FINAL_ROOT_L; DO NOT_MERGE_MAIN

STOP.
