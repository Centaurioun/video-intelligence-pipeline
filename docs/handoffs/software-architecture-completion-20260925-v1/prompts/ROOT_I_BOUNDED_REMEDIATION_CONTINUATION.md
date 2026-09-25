# ROOT I — BOUNDED GATE-0 REMEDIATION CONTINUATION
## Resume the existing Root-I DeepSeek session

YOU ARE CONTINUING ROOT I — GATE-0 RUNTIME SOFTWARE CLOSURE.

This is NOT a new Goal and NOT a broad redesign.

The owner explicitly authorizes a bounded continuation from the current durable Root-I head to close the load-bearing Gate-0 software defects identified by owner/coordinator review.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

Assigned execution branch:
`execution/software-architecture-completion-20260925-v1/root-i-gate0-runtime-closure`

AUTHORIZED_CONTINUATION_START_SHA:
`acd875a1b3a945885034d212fc88ff31fdd0332a`

Canonical main must still be:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Binding master design blob:
`bd82a8a878ff28771ff57f98ad617655869c1df7`

Binding master execution-plan blob:
`54a882314f2abcb3e9dacb18c0fd478837591373`

Read-only owner/coordinator adjudication:
`docs/handoffs/software-architecture-completion-20260925-v1/reviews/ROOT_I_OWNER_COORDINATOR_REVIEW_BOUNDED_REMEDIATION_REQUIRED.md`

Expected adjudication blob:
`ad90ffb6768a1c6a0825ae10f5b6640e02768ba0`

Read the adjudication in full before changing anything.

If the Root-I remote branch is not exactly at the authorized continuation SHA, or any binding blob differs, fail closed with:

`GOAL_BLOCKED_AUTHORIZATION`

Do not silently rebase, merge, or guess.

======================================================================
1. AUTHORITY
======================================================================

Existing Root-I write authority remains in force:

- `src/gate0/**`
- `schemas/gate0/**`
- `tests/gate0/**`
- `scripts/verify-gate0.py`
- `config/gate0/**` if genuinely required by the approved closure
- `.orchestration/software-architecture-completion-20260925-v1/goals/root-i/**`

Do NOT modify:

- `src/vip_fvs/**`
- `src/gate1/**`
- `src/gate2/**`
- `src/gate3/**`
- `scripts/verify-workspace.sh`
- canonical main
- sibling roots.

No provider/model activity.
No model download.
No protected/archive media.
No live signed Stage-B probe.
No Gate promotion.
No destructive Git.
No force push.
No package/download/install widening.

Normal non-force pushes to Root I are authorized.

======================================================================
2. IMPORTANT ARCHITECTURE RULING — SANDBOX FAMILY
======================================================================

The previous Root-I session correctly stopped after three failed repair generations for the SANDBOX_PATH_BINDING root-cause family.

That old repair family is now closed.

This continuation is authorized under a NEW explicit owner/coordinator architecture ruling derived from the already-frozen GAP-I-005 design:

```
PRODUCTION_PATH_BINDING=UNCONDITIONAL_CONFIG_PATH_IDENTITY
UNCHECKABLE_CONFIGURED_BINARY=BLOCKED_PREREQUISITE
HERMETIC_TEST_SUBSTITUTION=MUST_NOT_WEAKEN_PRODUCTION_PATH
```

This is therefore NOT permission to guess a fourth variant of the old conditional-bypass design.

The new architecture is:

1. production CLI/transport acceptance always binds declared sandbox binary paths to the configured paths;
2. if the configured binary path cannot be resolved/observed on the current host, the production path fails closed with a named BLOCKED_PREREQUISITE;
3. hermetic tests must supply a test-specific config or an explicit test-only injection seam;
4. no test affordance may create a production configuration knob that silently admits substitute executables;
5. a path under writable OUTPUT_ROOT/writable mounts must never become production launcher identity merely because it self-reports a matching version/digest.

Do not ask the owner to choose among the old three candidate directions.

The architecture is now frozen as above.

======================================================================
3. MANDATORY REMEDIATION SET
======================================================================

Close all five families below before another terminal claim.

-------------------------
I-R1 SANDBOX PATH BINDING
-------------------------

Reproduce V1-001 against the authorized continuation start.

Then enforce the architecture ruling above.

Required tests include:

- configured path absent + substitute /usr/bin/git -> BLOCKED;
- configured path absent + attacker-authored OUTPUT_ROOT executable -> BLOCKED;
- configured path present + wrong existing binary -> BLOCKED;
- configured path present + exact observed identity -> accepted only if every other contract term passes;
- hermetic fixture positive control using test-specific config/injection;
- no attestation persisted on the blocked production path.

-------------------------
I-R2 EVIDENCE CLASS DISCIPLINE
-------------------------

Fix `src/gate0/labels.py`.

Required contract:

- no missing evidence_class may default to VISUALLY_OBSERVED;
- NOT_OBSERVED is never admitted as assertion-level evidence_class;
- only:
  MEASURED
  MATCHED
  VISUALLY_OBSERVED
  AUDIO_OBSERVED
  EDITORIAL_INFERENCE
  are admitted;
- missing/invalid class fails closed with a deterministic error;
- no synthetic/test helper silently upgrades evidence.

Add mutation-resistant tests.

-------------------------
I-R3 PRODUCER / SCHEMA COHERENCE
-------------------------

Close V1-002, V1-003, V1-006 and V1-007.

Use the frozen implementation contract as authority.

Do NOT simply widen schemas to current producer output.

Specifically inspect:

- sample-target mapping_ref pairing;
- dotted ArtifactRef vocabulary in runtime/failure ledger;
- representation accumulation_order;
- FAILED representation dimension=0.

Every real producer-driven SUCCESS and FAILED shape must be either:

A. valid under the frozen contract and accepted by `--schemas`; or
B. explicitly refused/converted by the producer before it becomes an artifact.

No producer may emit an artifact its own verifier necessarily rejects.

No schema may admit a state the frozen semantic validator necessarily rejects.

-------------------------
I-R4 FROZEN TEMPORAL STATUS CONTRACT
-------------------------

Close FALSIFY-F2-005.

`docs/implementation-spec-v1.1.md §9.2` is binding:

coverage_status namespace:
PLANNED / SELECTED / FAILED / OMITTED / QUARANTINED / EMPTY

pts_status namespace:
VALID / MISSING / NON_MONOTONE / DISCONTINUOUS / OUT_OF_RANGE / WRONG_STREAM / AMBIGUOUS

Machine-readable validators must encode this without widening.

Therefore:

- remove unauthorized enum widening introduced by Root I;
- make producer behavior conform to the frozen vocabulary;
- detect/classify non-monotone presentation timing when observable;
- a non-monotone-but-covering sequence may not silently become VALID/SELECTED;
- mixed/missing/tie conditions must map honestly into the frozen namespace or fail closed if the frozen design provides no legal projection.

Do not invent new status names.

If a current code condition truly cannot be represented under the frozen namespace without changing semantics, return `GOAL_BLOCKED_ARCHITECTURE_DECISION` with exact evidence rather than widening the contract.

-------------------------
I-R5 MEASURED REPEATABILITY
-------------------------

Close FALSIFY-F2-004 / GAP-I-007 / FALSIFY-F4-012.

The current CLI may not:

- write `equal: true` as a literal;
- echo expected input digest into the observed field;
- manufacture EQUAL without an actual comparison.

Wire the already-added tri-state comparison primitive into the production Root-I repeat path.

Required semantics:

- actual compared artifact/input identities are re-derived from persisted bytes/records;
- EQUAL only when the measured projections are equal;
- DIFFERENT when measured projections differ;
- COMPARISON_NOT_PERFORMED / NOT_RUN when the comparison cannot be made;
- caller assertion alone can never create EQUAL;
- Gate decision cannot reach PASS through an unmeasured repeatability assertion.

If `decide_gate` remains a pure reducer accepting a status value, its production caller boundary must prove that the value came from the measured comparison object/record.

======================================================================
4. ITEMS THAT MAY REMAIN DEFERRED
======================================================================

Do not broaden this continuation merely to clear every note.

The following may remain explicit N/O or empirical residuals unless they become causally required by I-R1..I-R5:

- PROB-ROOT-I-001 Root-H/new-root source-authority resolver normalization;
- V1-004 latent Python/ECMA regex constructs unused by shipped schemas;
- V1-005 ECMA \s fidelity;
- V1-008 duplicate test-only preflight path;
- V1-009 record-claim cleanup;
- V1-010 / V1-011 defense-in-depth static-analysis scope;
- signed/live Stage-B execution;
- real archive/media/model/provider work;
- Gate-0 empirical outcome;
- Gate-2 crash-safe scheduler/recovery work.

Do not call a MATERIAL current producer/schema/evidence/repeatability defect “deferred” merely because another future root exists.

======================================================================
5. EXECUTION METHOD
======================================================================

Keep the Root-I parent context clean.

Use dependency-safe subagents aggressively.

Recommended fronts:

- sandbox architecture implementation + hermetic fixture separation;
- evidence-class discipline;
- producer/schema closure;
- temporal frozen-vocabulary repair;
- measured repeatability wiring;
- independent falsification.

Writers must have exclusive paths or be serialized when they touch:

- `src/gate0/cli.py`;
- `src/gate0/temporal.py`;
- shared schemas.

Use:

- TDD for every behavior change;
- systematic-debugging for unexpected failures;
- bounded remediation;
- fresh independent falsification after repairs;
- verification-before-completion before terminal claim.

The old 3-generation exhaustion applies to the OLD sandbox design family only.

For the new owner/coordinator architecture ruling, start a new bounded remediation record and do not conflate its generations with the superseded conditional-bypass family.

======================================================================
6. REQUIRED FRESH FALSIFICATION
======================================================================

After fixes, use fresh read-only lanes that did not author the repairs.

At minimum attack:

SANDBOX
- absent configured binary;
- substitute existing binary;
- writable-output self-authored executable;
- exact positive control;
- hermetic-test seam leaking into production.

EVIDENCE
- missing evidence_class;
- NOT_OBSERVED as evidence_class;
- unknown evidence class;
- honest canonical classes.

SCHEMA
- real producer SUCCESS artifacts;
- real producer FAILED artifacts;
- dotted ArtifactRef ledger ref;
- mapping-ref identity-less and identity-bearing cases;
- accumulation_order/dimension failure paths.

TEMPORAL
- monotone PTS;
- duplicate PTS;
- non-monotone PTS;
- missing PTS;
- wrong/mixed stream/timebase conditions;
- no unauthorized status string.

REPEATABILITY
- identical measured replay;
- differing replay;
- tampered frozen input;
- missing comparison evidence;
- caller-forged EQUAL;
- attempt to reach PASS from unmeasured repeat status.

======================================================================
7. VERIFICATION
======================================================================

At exact final product state rerun:

- complete `tests/gate0`;
- Gate-0 verifier full battery;
- producer-driven schema fixtures for both success and failure paths;
- targeted sandbox attacks;
- targeted repeatability attacks;
- targeted evidence-class attacks;
- temporal status tests;
- workspace verifier / secret audit to the extent meaningful on an execution branch;
- exact changed-path audit;
- no-provider/no-network static checks;
- verification-before-completion.

Then:

1. fetch origin;
2. non-force push Root I;
3. fetch/read back;
4. prove local Root-I head == remote Root-I head;
5. separately prove canonical main unchanged.

No test weakening to obtain GREEN.

======================================================================
8. TERMINAL SHA SEMANTICS
======================================================================

Report separately:

- `PRODUCT_TERMINAL_SHA` — last source/schema/test-changing commit;
- `FINAL_REMOTE_ROOT_I_SHA` — branch tip after durable state/handoff commits.

Do not call a later docs/orchestration-only commit the product terminal.

======================================================================
9. SUCCESS CONDITIONS
======================================================================

Do NOT claim completion unless:

```
ROOT_I_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE

SANDBOX_CONFIG_PATH_BINDING=PASS
UNCHECKABLE_SANDBOX_BINARY_FAIL_CLOSED=PASS
HERMETIC_TEST_SEAM_ISOLATED=PASS

EVIDENCE_CLASS_DISCIPLINE=PASS

PRODUCER_SCHEMA_COHERENCE=PASS
FROZEN_TEMPORAL_STATUS_CONTRACT=PASS

MEASURED_REPEATABILITY_PATH=PASS
UNMEASURED_REPEAT_CANNOT_PASS=PASS

GATE0_SUITE=PASS
GATE0_VERIFIER_FULL_BATTERY=PASS

PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
PROTECTED_MEDIA_ACTIVITY=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO
```

======================================================================
10. DURABLE HANDOFF
======================================================================

Update:

`.orchestration/software-architecture-completion-20260925-v1/goals/root-i/handoff.json`

Preserve historical evidence and add:

- CONTINUATION_START_SHA
- PRODUCT_TERMINAL_SHA
- FINAL_REMOTE_ROOT_I_SHA
- I_R1_SANDBOX_BINDING
- I_R2_EVIDENCE_CLASS
- I_R3_PRODUCER_SCHEMA
- I_R4_TEMPORAL_STATUS
- I_R5_MEASURED_REPEATABILITY
- OLD_SANDBOX_FAMILY_DISPOSITION
- NEW_SANDBOX_ARCHITECTURE_RULING
- FRESH_FALSIFICATION_RESULT
- OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS
- REMAINING_N_O_RESIDUALS

======================================================================
11. TERMINAL RESPONSE
======================================================================

Return compactly:

```
STATUS=
PROGRAM_ID=software-architecture-completion-20260925-v1
ROOT_ID=root-i-gate0-runtime-software-closure

CONTINUATION_START_SHA=acd875a1b3a945885034d212fc88ff31fdd0332a
PRODUCT_TERMINAL_SHA=
FINAL_REMOTE_ROOT_I_SHA=
REMOTE_DURABILITY=

I_R1_SANDBOX_BINDING=
I_R2_EVIDENCE_CLASS=
I_R3_PRODUCER_SCHEMA=
I_R4_TEMPORAL_STATUS=
I_R5_MEASURED_REPEATABILITY=

OLD_SANDBOX_FAMILY_DISPOSITION=SUPERSEDED_BY_OWNER_COORDINATOR_ARCHITECTURE_RULING

TEST_SUMMARY=
GATE0_VERIFIER=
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

`NEXT_SAFE_ACTION=OWNER_COORDINATOR_REVIEW_REMEDIATED_ROOT_I; DO_NOT_MERGE_MAIN`

STOP.
