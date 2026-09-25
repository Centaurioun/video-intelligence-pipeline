# ROOT I — FINAL TRUE-REPLAY / SANDBOX / TEMPORAL CLOSURE CONTINUATION
## Resume the existing Root-I DeepSeek session

YOU ARE CONTINUING ROOT I — GATE-0 RUNTIME SOFTWARE CLOSURE.

This is NOT a new Goal.
This is NOT a broad Gate-0 redesign.
This is NOT empirical Gate-0 execution.

The owner has approved the final Root-I architecture and implementation plan required to close the remaining load-bearing software defects.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

Assigned execution branch:
`execution/software-architecture-completion-20260925-v1/root-i-gate0-runtime-closure`

AUTHORIZED_CONTINUATION_START_SHA:
`ca1666b21614589ef8d50a07418489490bf201b2`

Canonical main must still be:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Binding master software-completion design blob:
`bd82a8a878ff28771ff57f98ad617655869c1df7`

Binding master software-completion execution-plan blob:
`54a882314f2abcb3e9dacb18c0fd478837591373`

OWNER-APPROVED FINAL ROOT-I DESIGN:
`docs/superpowers/specs/2026-09-25-root-i-repeatability-sandbox-temporal-final-closure-design.md`

Expected design blob:
`92302098a6dd2b7adce81fe7d278d1b0a89d1e40`

OWNER-APPROVED FINAL ROOT-I IMPLEMENTATION PLAN:
`docs/superpowers/plans/2026-09-25-root-i-final-repeatability-sandbox-temporal-closure-plan.md`

Expected plan blob:
`70716839297ee8ae368f20791c8112aa9cb5b7ac`

Read BOTH the design and implementation plan in full before changing product code.

If any of the following are false, STOP with:

`GOAL_BLOCKED_AUTHORIZATION`

- Root-I remote branch == authorized continuation start SHA;
- canonical main == frozen main SHA above;
- final Root-I design blob == expected blob;
- final Root-I plan blob == expected blob;
- master design/plan blobs remain the recorded binding blobs;
- no uncommitted local product changes are present.

Do not silently rebase, merge, reset, or guess.

======================================================================
1. AUTHORITY ORDER
======================================================================

For this continuation, authority is:

1. explicit owner authorization in this prompt;
2. owner-approved final Root-I design;
3. owner-approved final Root-I implementation plan;
4. master software-completion design and plan;
5. existing Root-I task/handoff records;
6. child/subagent implementation choices.

If the implementation plan and final Root-I design differ, the DESIGN wins.

If an existing Root-I handoff says a now-rejected limitation is non-blocking, the approved final Root-I design supersedes that old disposition.

The following four previous residuals are now explicitly inside Root-I closure:

- V3-002 single-record repeat / missing independent baseline;
- V2-002 caller-supplied config as sandbox identity authority;
- V2-003 production synthetic sandbox persistence when configured binaries are absent;
- V2-004 global/cross-window presentation-order regression.

Do not defer them to N/O.

======================================================================
2. APPROVED ARCHITECTURE — DO NOT RE-BRAINSTORM
======================================================================

The owner has explicitly approved:

```
APPROACH_A =
TRUE_TWO-SIDE_REPLAY_ATTEMPT
+
CANONICAL_PROJECTION_COMPARISON
```

Therefore:

- do NOT keep the same-record self-comparison model;
- do NOT downgrade true repeatability to generic self-consistency;
- do NOT replace replay semantics with arbitrary persisted-run comparison;
- do NOT ask the owner to choose another architecture;
- do NOT reopen the already-approved design unless implementation evidence proves it internally impossible.

A repeat result may be `MEASURED EQUAL` only when two provenance-distinct sides were genuinely observed:

1. immutable predecessor baseline authority; and
2. independently produced repeat-attempt observation.

Same file, same attempt, same observation identity, or the same bytes merely copied to another path do not constitute independent repeat provenance.

======================================================================
3. EXECUTION METHOD
======================================================================

Execute the approved plan task-by-task.

Use Superpowers trigger-based methodology:

- implementation requiring isolation -> preserve the existing Root-I worktree/branch isolation;
- every behavior change -> TDD;
- unexpected failure -> systematic debugging BEFORE proposing a fix;
- multiple genuinely independent READY tasks -> dependency-safe subagents;
- task implementation with separable subtasks -> subagent-driven development where useful;
- completion claim -> verification-before-completion;
- received review/falsification feedback -> evaluate it before applying;
- new architecture -> STOP rather than silently redesigning, because the architecture is already owner-approved.

Keep the Root-I parent as scheduler/integrator.

IMPORTANT PROCESS CORRECTION:

The previous continuation recorded an accidental violation of:
`same_branch_writer_roots=1`.

For this continuation:

```
ONE_ACTIVE_WRITER_PER_SHARED_BRANCH_PATH_SET=MANDATORY
```

Especially serialize writers touching:

- `src/gate0/cli.py`;
- `src/gate0/repeat.py`;
- `src/gate0/stages/report.py`;
- `src/gate0/temporal.py`;
- shared Gate-0 schemas;
- shared verifier scripts.

Read-only survey/falsification lanes may run in parallel.

Do not manufacture duplicate work to occupy seats.

======================================================================
4. WRITE AUTHORITY
======================================================================

Existing Root-I write authority remains in force.

For this continuation, writes are authorized only as needed to implement the approved design/plan, including:

- `src/gate0/cli.py`
- `src/gate0/repeat.py`
- `src/gate0/stages/report.py`
- `src/gate0/config.py` only if required for canonical config-boundary reuse
- `src/gate0/temporal.py`
- other existing `src/gate0/**` files only if directly required by the approved plan
- `schemas/gate0/**` only when required by the approved persisted repeat-observation shape and without unauthorized semantic widening
- `tests/gate0/**`
- `scripts/verify-gate0.py`
- `.orchestration/software-architecture-completion-20260925-v1/goals/root-i/**`

Do NOT edit:

- `src/gate1/**`
- `src/gate2/**`
- `src/gate3/**`
- `src/vip_fvs/**`
- `experiments/persistent_local_index/**`
- `scripts/verify-workspace.sh`
- canonical main
- sibling root branches.

If a load-bearing fix genuinely requires an out-of-authority shared surface, STOP with:

`GOAL_BLOCKED_AUTHORITY_EXTENSION_REQUIRED`

and name the exact surface and reason.

======================================================================
5. HARD SAFETY / SCOPE BOUNDARIES
======================================================================

NO:

- provider/API/model calls;
- provider-shaped network activity;
- model download;
- dependency download;
- package-manager install widening;
- protected/archive media;
- real archive workload;
- signed/live Stage-B probe;
- production render/export;
- real Gate-0 diagnostic experiment;
- Gate promotion;
- infrastructure adoption;
- destructive Git;
- force push;
- canonical main mutation.

Synthetic/generated fixtures and fake/local test adapters are authorized only for software verification.

No test-only mechanism may create a production bypass.

======================================================================
6. EXECUTE THE APPROVED PLAN EXACTLY
======================================================================

The binding plan has eight tasks.

Execute in this dependency order:

```
Task 1 — Pin true-repeat RED contract
Task 2 — Independent RepeatObservation provenance
Task 3 — Mode-specific repeat executor + CLI
Task 4 — Sandbox config / host-observation closure
Task 5 — Global presentation monotonicity
Task 6 — Decision/report convergence + stale path deletion
Task 7 — Fresh independent adversarial falsification
Task 8 — Final verification + durable handoff
```

Task 5 may use an isolated child writer only if it has a genuinely exclusive path lease and does not overlap with current shared-path work.

Do NOT skip RED evidence.

Do NOT weaken existing assertions to manufacture GREEN.

Commit in small causal units as the plan instructs.

======================================================================
7. TRUE REPEATABILITY — NON-NEGOTIABLE PROPERTIES
======================================================================

The final implementation must satisfy all of the following.

### 7.1 Distinct provenance

```
MEASURED_EQUAL
REQUIRES
DISTINCT_PREDECESSOR_AUTHORITY
AND
DISTINCT_REPEAT_ATTEMPT_OBSERVATION
```

The comparison boundary must have explicit provenance identities.

### 7.2 Same-record self-comparison is forbidden

The current architecture where:

- expected side is derived from `manifest`; and
- observed side is a fresh read of the same `run_manifest.json`

must no longer be a production measured-repeat route.

A “fresh read” of the same bytes is not an independent replay.

### 7.3 Repeat executor boundary

Production repeat execution must cross an explicit mode-specific execution boundary.

An executor may produce a repeat record/observation.

An executor must NOT produce:

- `equal`;
- comparison status;
- trusted projection digest;
- a caller-authored verdict.

The measured layer re-derives projection identity itself.

### 7.4 Production no-executor behavior

At this Root-I software stage, the ordinary production CLI is not authorized to run real model/archive work.

Therefore when no authorized real repeat executor exists:

```
status=COMPARISON_NOT_PERFORMED
evidence_state=NOT_OBSERVED
reason=REPEAT_EXECUTOR_UNAVAILABLE
exit=20
```

and:

- no successful repeat comparison is appended;
- no SUCCEEDED repeat attempt/transition is appended.

Do not fake a successful replay from predecessor bytes.

### 7.5 Test-only executor injection

A synthetic executor may be injected only through a direct keyword-only test seam that:

- defaults to `None`;
- is never passed by `main()`;
- is not selectable through CLI arguments;
- is not selectable through config;
- is not selectable through environment variables.

### 7.6 Frozen-index mode

Frozen-index repeat may reuse the upstream artifacts the governing design freezes for this mode, but it must independently execute the downstream repeat computation represented by the repeat contract and create a new observation.

It may not simply copy predecessor result projection and call that replay.

### 7.7 Full-pipeline mode

Full-pipeline repeat uses the approved synthetic/fake software environment during Root-I verification.

Future real prerequisites that are not present remain `BLOCKED_PREREQUISITE` / NOT_OBSERVED until separately authorized.

### 7.8 Mutation detection

At minimum, independent comparison must detect:

- `ranked_candidates` identity changes;
- candidate order changes;
- exact score changes;
- relevant representation identity changes;
- source/window/target identity changes;
- metrics/config identity changes;
- tool/runtime identity changes.

Observation-only host/RSS/timing/thermal differences remain excluded.

### 7.9 Idempotency

An exact already-sealed repeat request may return the existing sealed repeat result without creating duplicate attempts.

But idempotency may not be implemented as same-record self-comparison.

A stored `equal: true` literal is not authority.

======================================================================
8. SANDBOX CLOSURE — NON-NEGOTIABLE PROPERTIES
======================================================================

Production sandbox identity authority is:

```
SCHEMA_VALIDATED_CONFIG
+
HOST_OBSERVATION_OF_CONFIGURED_BINARY
```

The production preflight path must use the canonical Gate-0 config loader or an exactly equivalent schema-bound validation path.

### V2-002

A caller-supplied config cannot become sandbox identity authority if it is invalid under the canonical Gate-0 config contract.

Refuse before persistence for:

- unknown sandbox fields;
- invalid enum/version values;
- malformed sandbox shape;
- malformed config object.

Use a deterministic named refusal, e.g.:

`SANDBOX_CONFIG`

Do not catch-and-continue.

### V2-003

If the configured launcher/interpreter binary cannot actually be observed on the host:

`SANDBOX_CONFIGURED_BINARY_UNAVAILABLE`

must win.

A production attestation saying `version="synthetic"` cannot bypass binary existence/observation.

Persist:

- no sandbox block;
- no false launcher identity;
- no successful sandbox evidence.

The existing hermetic probe remains test-only.

======================================================================
9. TEMPORAL CLOSURE — NON-NEGOTIABLE PROPERTIES
======================================================================

V2-004 must close.

A strict decrease in observable source-native presentation timing across the whole relevant observed sequence may not silently yield all:

`VALID/SELECTED`

even when the decrease crosses window boundaries.

Do NOT add a new status name.

Use the frozen existing projection:

```
pts_status=NON_MONOTONE
coverage_status=FAILED
```

Rules:

- exact rational source-native presentation PTS/timebase is authority;
- duplicates/equal PTS are not a strict decrease;
- decode/DTS inversion alone does not imply presentation non-monotonicity;
- no seconds × nominal FPS inference;
- mixed/invalid timebase remains honestly ambiguous/failed according to the existing frozen contract;
- missing PTS must not erase an independently observable strict decrease.

======================================================================
10. PRESERVE PRIOR ROOT-I CLOSURES
======================================================================

Do not regress:

- canonical five evidence classes;
- NOT_OBSERVED state separation;
- producer/schema coherence;
- mapping_ref closure;
- frozen temporal enum namespace;
- measured decision boundary;
- fail-closed schema validator behavior;
- no-provider/no-network controls;
- sandbox path equality;
- no successful persistence on blocked sandbox path;
- Gate-0 verifier exit matrix;
- secret/redaction checks.

If an old test encodes the rejected single-record repeat behavior, replace it with the approved architecture and explain the supersession in the commit/durable record.

Do not preserve obsolete behavior merely to keep an old test green.

======================================================================
11. FRESH FALSIFICATION REQUIREMENT
======================================================================

After integrated product repair, freeze the product candidate and use fresh read-only lanes that did NOT author the fixes.

At minimum:

### REPEAT lane

Attack:

- same manifest as both sides;
- same attempt identity;
- byte-identical copied data with no independent attempt provenance;
- forged caller frozen-input digest;
- mutate `ranked_candidates`;
- mutate candidate order;
- mutate score;
- mutate tool/runtime identity;
- missing observed side;
- no executor;
- exact idempotent rerun;
- honest frozen-index test executor;
- honest full-pipeline test executor.

### SANDBOX lane

Attack:

- non-object config;
- unknown sandbox key;
- invalid sandbox enum/version;
- attacker-authored executable;
- configured binary absent;
- production `synthetic` marker;
- env/config attempt to activate hermetic probe;
- substitute path;
- exact observed configured identity positive control where available.

### TEMPORAL lane

Attack:

- cross-window strict decrease;
- within-window strict decrease;
- duplicate PTS;
- missing PTS;
- mixed timebase;
- monotone VFR rational PTS;
- DTS/decode inversion while PTS remains monotone.

Fresh falsification reports go into Root-I durable state.

If fresh falsification finds a load-bearing defect:

1. parent reproduces it;
2. systematic-debugging;
3. RED regression;
4. smallest repair;
5. focused GREEN;
6. independent re-attack.

If closure requires a NEW architecture decision not contained in the approved spec:

STOP with:

`GOAL_BLOCKED_ARCHITECTURE_DECISION`

Do not improvise.

======================================================================
12. FINAL VERIFICATION
======================================================================

At the exact final product state:

1. run complete `tests/gate0` twice consecutively;
2. run the complete Gate-0 verifier battery;
3. run targeted repeat provenance/mutation locks;
4. run V2-002/V2-003 sandbox attacks;
5. run V2-004 cross-window temporal attack;
6. rerun evidence-class discipline;
7. rerun producer/schema coherence;
8. run secret/redaction/prohibited-artifact checks;
9. run exact changed-path/scope audit;
10. parse every Root-I tracked `*.json` durable-state artifact using stdlib JSON;
11. observe workspace verifier but distinguish branch/environment applicability failures from product regressions;
12. verification-before-completion.

No completion claim may rely only on child/subagent reports.

The parent/integrator must inspect the exact final code/state and verification evidence.

======================================================================
13. SHA / HANDOFF SEMANTICS
======================================================================

Do NOT repeat the old self-referential branch-head bookkeeping mistake.

Report:

- `PRODUCT_TERMINAL_SHA` = last source/schema/test-changing commit;
- `DURABLE_HANDOFF_PARENT_SHA` = commit immediately before the final handoff/state-only commit, if a final handoff commit is created;
- `FINAL_REMOTE_ROOT_I_SHA` = externally observed after final non-force push + fetch read-back.

The final handoff JSON may use:

```json
{
  "PRODUCT_TERMINAL_SHA": "<exact>",
  "DURABLE_HANDOFF_PARENT_SHA": "<exact>",
  "FINAL_REMOTE_ROOT_I_SHA": "EXTERNALLY_OBSERVED_AFTER_PUSH"
}
```

The terminal response then supplies the real remote branch head.

Do not attempt to embed a commit's own hash inside its own content and call it exact.

======================================================================
14. REQUIRED DURABLE HANDOFF CONTENT
======================================================================

Update:

`.orchestration/software-architecture-completion-20260925-v1/goals/root-i/handoff.json`

Preserve historical findings.

Add/update at least:

- `FINAL_CLOSURE_START_SHA`;
- `PRODUCT_TERMINAL_SHA`;
- `DURABLE_HANDOFF_PARENT_SHA`;
- `TRUE_REPEAT_ATTEMPT_SEPARATION`;
- `INDEPENDENT_REPEAT_PROJECTION_COMPARISON`;
- `SAME_RECORD_SELF_COMPARISON_CANNOT_MEASURE_EQUAL`;
- `REPEAT_IDENTITY_MUTATION_DETECTED`;
- `PRODUCTION_CONFIG_SCHEMA_BINDING`;
- `ABSENT_CONFIGURED_BINARY_FAIL_CLOSED`;
- `PRODUCTION_SYNTHETIC_BYPASS`;
- `GLOBAL_PRESENTATION_MONOTONICITY`;
- `FROZEN_TEMPORAL_STATUS_NAMESPACE`;
- `FRESH_FALSIFICATION_RESULT`;
- `OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS`;
- `REMAINING_N_O_RESIDUALS`.

Do not list V3-002, V2-002, V2-003 or V2-004 as deferred if this Goal claims success.

======================================================================
15. SUCCESS CONDITIONS
======================================================================

Do NOT claim terminal completion unless:

```
ROOT_I_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE

TRUE_REPEAT_ATTEMPT_SEPARATION=PASS
INDEPENDENT_REPEAT_PROJECTION_COMPARISON=PASS
SAME_RECORD_SELF_COMPARISON_CANNOT_MEASURE_EQUAL=PASS
REPEAT_IDENTITY_MUTATION_DETECTED=PASS

PRODUCTION_CONFIG_SCHEMA_BINDING=PASS
ABSENT_CONFIGURED_BINARY_FAIL_CLOSED=PASS
PRODUCTION_SYNTHETIC_BYPASS=REFUSED

GLOBAL_PRESENTATION_MONOTONICITY=PASS
FROZEN_TEMPORAL_STATUS_NAMESPACE=PRESERVED

GATE0_SUITE=PASS
GATE0_VERIFIER_FULL_BATTERY=PASS
ROOT_I_MACHINE_READABLE_STATE=PASS

PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
PROTECTED_MEDIA_ACTIVITY=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO
```

If the real production repeat executor remains intentionally unavailable at this software stage, that is acceptable only if:

- production returns `COMPARISON_NOT_PERFORMED / REPEAT_EXECUTOR_UNAVAILABLE`;
- synthetic/fake test injection proves both execution modes and independent comparison;
- no result claims a real replay occurred.

======================================================================
16. REMAINING ITEMS ALLOWED OUTSIDE ROOT I
======================================================================

These may remain explicit residuals if they do not become causally load-bearing during implementation:

- signed/live Stage-B probe;
- real archive/media/model/provider work;
- real Gate-0 diagnostic retrieval outcome;
- Root-H/current-root source-authority resolver mismatch -> Root N;
- Gate-2 crash/recovery concerns -> Root L;
- latent validator-hardening debt that no shipped schema reaches;
- cwd/harness hygiene that does not change the declared production entrypoint;
- policy revalidation for currently NOT_OBSERVED stage bodies, subject to later Chapter-2/runtime binding;
- empirical Gate promotion.

Do not re-add any of the four final-closure defect families to this list.

======================================================================
17. FINAL PUSH / DURABILITY
======================================================================

On a clean terminal candidate:

1. fetch origin;
2. verify no unexpected remote advancement;
3. non-force push Root I;
4. fetch/read back;
5. prove local Root-I HEAD == remote Root-I HEAD;
6. separately prove canonical main unchanged;
7. run or read back exact final handoff state;
8. return terminal report.

No force push.

======================================================================
18. TERMINAL RESPONSE
======================================================================

Return compactly:

```
STATUS=
PROGRAM_ID=software-architecture-completion-20260925-v1
ROOT_ID=root-i-gate0-runtime-software-closure

FINAL_CLOSURE_START_SHA=ca1666b21614589ef8d50a07418489490bf201b2
PRODUCT_TERMINAL_SHA=
DURABLE_HANDOFF_PARENT_SHA=
FINAL_REMOTE_ROOT_I_SHA=
REMOTE_DURABILITY=

TRUE_REPEAT_ATTEMPT_SEPARATION=
INDEPENDENT_REPEAT_PROJECTION_COMPARISON=
SAME_RECORD_SELF_COMPARISON_CANNOT_MEASURE_EQUAL=
REPEAT_IDENTITY_MUTATION_DETECTED=

PRODUCTION_CONFIG_SCHEMA_BINDING=
ABSENT_CONFIGURED_BINARY_FAIL_CLOSED=
PRODUCTION_SYNTHETIC_BYPASS=

GLOBAL_PRESENTATION_MONOTONICITY=
FROZEN_TEMPORAL_STATUS_NAMESPACE=

TEST_SUMMARY=
GATE0_VERIFIER=
ROOT_I_MACHINE_READABLE_STATE=
WORKSPACE_VERIFIER=
FRESH_FALSIFICATION_RESULT=

OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS=
REMAINING_N_O_RESIDUALS=

PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
PROTECTED_MEDIA_ACTIVITY=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO

HANDOFF_PATH=.orchestration/software-architecture-completion-20260925-v1/goals/root-i/handoff.json

NEXT_SAFE_ACTION=
```

For a clean terminal:

`NEXT_SAFE_ACTION=OWNER_COORDINATOR_REVIEW_FINAL_ROOT_I; DO_NOT_MERGE_MAIN`

STOP.
