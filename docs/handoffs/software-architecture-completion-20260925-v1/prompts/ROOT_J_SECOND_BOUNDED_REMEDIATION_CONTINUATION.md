# ROOT J — SECOND BOUNDED REMEDIATION CONTINUATION
## Resume the existing Root-J DeepSeek session

YOU ARE CONTINUING ROOT J — GATE-1 FRAMEWORK MAINLINE CLOSURE.

This is NOT a new Goal and NOT a broad redesign.

The owner explicitly authorizes a second bounded continuation from the current durable Root-J head to close two remaining load-bearing Gate-1 framework defects identified by owner/coordinator review.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

Assigned branch:
`execution/software-architecture-completion-20260925-v1/root-j-gate1-framework-closure`

AUTHORIZED_CONTINUATION_START_SHA:
`5585fed27cc1343074bffb62005d9ffa011222ef`

Canonical main must still be:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Binding master design blob:
`bd82a8a878ff28771ff57f98ad617655869c1df7`

Binding master execution-plan blob:
`54a882314f2abcb3e9dacb18c0fd478837591373`

Read-only owner/coordinator adjudication:
`docs/handoffs/software-architecture-completion-20260925-v1/reviews/ROOT_J_SECOND_OWNER_COORDINATOR_REVIEW_REMEDIATION_REQUIRED.md`

Expected adjudication blob:
`ce04202c30d164ee587971cb6ce610d809392eac`

Read that adjudication in full before changing anything.

If the Root-J remote branch is not exactly at the authorized continuation SHA, or any binding blob differs, fail closed with:

`GOAL_BLOCKED_AUTHORIZATION`

Do not silently rebase, merge, or guess.

======================================================================
1. AUTHORITY
======================================================================

Existing Root-J write authority remains in force:

- `src/gate1/**`
- `schemas/gate1/**`
- `tests/gate1/**`
- `config/gate1/**` only if genuinely justified
- `.orchestration/software-architecture-completion-20260925-v1/goals/root-j/**`

Everything else is read-only.

Do NOT edit:

- `scripts/verify-workspace.sh`
- Gate-0/Gate-2/Gate-3 product surfaces
- `src/vip_fvs/**`
- canonical main
- sibling roots.

No provider/model activity.
No model download.
No real benchmark.
No winner declaration.
No Gate promotion.
No protected media.
No force push.
No destructive Git.

Normal non-force pushes to Root J are authorized.

======================================================================
2. DO NOT REOPEN ALREADY-CLOSED J-R2..J-R7
======================================================================

Preserve the existing repairs unless a regression proves otherwise:

- schema/runtime coherence;
- payload closure;
- registry confinement;
- synthetic treatment-axis representability;
- verifier state matrix;
- producer independence;
- exact synthetic nonclaim;
- descriptor claim-class binding;
- arm/treatment index binding.

This continuation exists to close exactly two remaining load-bearing software families:

```
J2-R1 EVALUATION_ENVELOPE_CLAIM_CLASS_AND_REFERENCE_BINDING
J2-R2 PREREGISTERED_QUERY_UNIVERSE
```

Do not turn this into a broad Gate-1 rewrite.

======================================================================
3. J2-R1 — EVALUATION ENVELOPE CLAIM CLASS / REFERENCE CLOSURE
======================================================================

Current defect:

A sealed `synthetic-v1` run can verify even when `evaluation_envelope.json` structurally asserts real provider execution or carries typed refs that are not bound to the closed run.

Examples already reproduced:

- `provider_status=SUCCESS`;
- `provider_status=ESCALATED`;
- foreign/dangling `gold_label_refs`;
- foreign/dangling `reviewer_refs`;
- foreign/dangling `judgment_refs`;
- foreign/dangling `adjudication_refs`;
- non-resolving capability/query/coverage/failure refs.

Required closure:

For `synthetic-v1`:

1. bind evaluation-envelope semantics to the run's claim class;
2. no field may structurally assert an observed real provider/model/reviewer/corpus execution;
3. provider execution status must fail closed when it implies a real invocation under the synthetic run shape;
4. evaluation-only refs may be present only if they resolve to identities/artifacts declared by the same closed synthetic run;
5. every typed reference must resolve against the run's closed artifact / descriptor / query / unit universe as appropriate;
6. unresolved or foreign refs must fail with deterministic typed errors;
7. legitimate downstream synthetic evaluation must remain usable;
8. do not fake NOT_OBSERVED using a provider-success enum;
9. do not remove evaluation fields wholesale merely to obtain GREEN if the approved historical contract allows valid synthetic evaluation references.

Use the historical Gate-1 Task-2 envelope contract as authority.

TDD the closure.

======================================================================
4. J2-R2 — PREREGISTERED FROZEN QUERY UNIVERSE
======================================================================

Current defect:

The verifier derives the query universe from `ranking_inputs.jsonl`, so a consistently rewritten ranking input/output can redefine its own query population and still verify.

The historical approved Gate-1 Task-7 plan explicitly requires a:

`declared candidate/query universe`

and the comparison artifact is the preregistration authority.

Architecture is now frozen:

```
QUERY_UNIVERSE_AUTHORITY=PREREGISTERED_COMPARISON_CONTRACT
```

Implement a closed frozen query declaration in `ComparisonSpec` / `comparison.json`.

Preferred explicit field:

`query_ids`

unless the current implementation already has a semantically identical canonical preregistration field that can be reused without ambiguity.

Required binding:

```
comparison.query_ids
==
ranking_inputs query ids
==
ranked_outputs query ids
==
evaluation_envelope query_refs, when present
```

Use exact canonical identity/cardinality semantics.

The producer must freeze the query universe before ranking/evaluation.

The verifier must not derive its authority population from the artifact being checked.

Required attacks:

- q2 -> q9 consistent relabel;
- drop one query;
- add one query;
- duplicate query;
- ranking input/output query mismatch;
- comparison/query-order or set mismatch;
- envelope query_refs mismatch.

If the candidate universe is found to suffer the same self-declaration defect, close the isomorphic defect under the same preregistration principle rather than leaving it for N.

Do not invent a scientific query selection protocol here. This task freezes identities supplied by the synthetic spec; Chapter 2 later defines the real benchmark query population.

======================================================================
5. CLAIM-PROSE FINDING — DO NOT IMPLEMENT GLOBAL STRING CENSORSHIP
======================================================================

`OPEN-CLAIM-PROSE-1` remains non-load-bearing for this continuation.

Do NOT implement a global scan that rejects words such as "winner", "superior", "real", or provider names from every string leaf.

Opaque IDs, requested model strings, protocol IDs and version IDs are identities/data, not automatically evidence claims.

Preserve structural nonclaim enforcement:

- run mode;
- exact synthetic nonclaim;
- provider/resolution status;
- typed provenance;
- result/outcome state;
- declared treatment/population.

If a specific field is structurally claim-bearing, validate it structurally.

Do not turn arbitrary IDs into natural-language censorship surfaces.

======================================================================
6. J-DELTA-2 — DO NOT EDIT SHARED WORKSPACE VERIFIER
======================================================================

The current workspace verifier reports the new mandated:

`src/gate1/schema_validator.py`

as unauthorized because Root-H's resolver only admits historically observed Root-E paths despite the current owner-authorized domain `src/gate1/**`.

This is a shared authority-resolver delta.

Root J must:

- preserve it as `J-DELTA-2`;
- not edit `scripts/verify-workspace.sh`;
- route it to Root N convergence.

It is not a Root-J product blocker because explicit current owner authority grants the path.

======================================================================
7. EXECUTION METHOD
======================================================================

Keep the parent context clean.

Use dependency-safe subagents.

Suggested bounded fronts:

- envelope claim-class semantics;
- typed reference closure;
- query-universe preregistration/schema;
- producer binding;
- verifier binding;
- fresh adversarial falsification.

Writers must have exclusive paths or be serialized when touching:

- `src/gate1/verify.py`;
- `src/gate1/control.py`;
- `src/gate1/comparison.py`;
- `schemas/gate1/comparison.v1.json`;
- `schemas/gate1/evaluation_envelope.v1.json`.

Use TDD for every behavior change.
Use systematic-debugging for unexpected failures.
Use fresh falsification after repair.
Use verification-before-completion before another terminal claim.

======================================================================
8. REQUIRED FRESH FALSIFICATION
======================================================================

Fresh lanes that did not author the repair must attack:

ENVELOPE CLAIM CLASS
- provider_status SUCCESS;
- PARTIAL;
- FAILED;
- ESCALATED;
- foreign reviewer/gold/judgment/adjudication refs;
- foreign capability/query/coverage/failure refs;
- legitimate synthetic evaluation positive controls.

QUERY UNIVERSE
- q2->q9 relabel;
- subset/drop;
- addition;
- duplicate;
- ranking input/output mismatch;
- comparison declaration mismatch;
- envelope query_refs mismatch.

REGRESSION
- J-R2 schema/runtime;
- J-R3 payload closure;
- J-R4 confinement;
- J-R5 three synthetic axes;
- J-R6 five state matrix;
- J-R7 verifier independence;
- exact synthetic nonclaim;
- descriptor synthetic-resolution refusal;
- arm/treatment index binding.

======================================================================
9. VERIFICATION
======================================================================

At exact final product state rerun:

- complete `tests/gate1`;
- `tests/gate0`;
- combined `tests`;
- targeted envelope-reference adversaries;
- targeted query-universe adversaries;
- schema validation;
- verifier-independence tests;
- workspace verifier for observation only;
- changed-path/scope audit;
- secret audit;
- verification-before-completion.

Then:

1. fetch origin;
2. non-force push Root J;
3. fetch/read back;
4. prove local Root-J HEAD == remote Root-J HEAD;
5. separately prove canonical main unchanged.

No test weakening.

======================================================================
10. PRODUCT SHA SEMANTICS
======================================================================

The previous handoff incorrectly called a docs-only verification-memo commit the product terminal.

This time report:

- `PRODUCT_TERMINAL_SHA` = last source/schema/test-changing commit;
- `FINAL_REMOTE_ROOT_J_SHA` = final branch head after durable handoff/state commits.

If post-product verification memos exist, report them separately but do not relabel them as the product terminal.

======================================================================
11. SUCCESS CONDITIONS
======================================================================

Do NOT claim completion unless all are true:

```
ROOT_J_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE

EVALUATION_ENVELOPE_CLAIM_CLASS_BINDING=PASS
EVALUATION_ENVELOPE_REFERENCE_CLOSURE=PASS

PREREGISTERED_QUERY_UNIVERSE=PASS
RANKING_QUERY_UNIVERSE_BINDING=PASS

J_R2_SCHEMA_RUNTIME=PASS
J_R3_PAYLOAD_CLOSURE=PASS
J_R4_REGISTRY_CONFINEMENT=PASS
J_R5_SYNTHETIC_AXIS_REPRESENTABILITY=PASS
J_R6_STATE_MATRIX_ORACLE=PASS
J_R7_PRODUCER_INDEPENDENCE=PASS

REAL_BENCHMARK_RUN=NO
WINNER_DECLARED=NO
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO
```

======================================================================
12. DURABLE HANDOFF
======================================================================

Update:

`.orchestration/software-architecture-completion-20260925-v1/goals/root-j/handoff.json`

Preserve historical evidence and add/update:

- SECOND_CONTINUATION_START_SHA
- PRODUCT_TERMINAL_SHA
- FINAL_REMOTE_ROOT_J_SHA
- J2_R1_ENVELOPE_CLAIM_CLASS
- J2_R1_REFERENCE_CLOSURE
- J2_R2_QUERY_UNIVERSE
- QUERY_UNIVERSE_AUTHORITY
- J_DELTA_2_DISPOSITION
- OPEN_CLAIM_PROSE_DISPOSITION
- FRESH_FALSIFICATION_RESULT
- OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS
- REMAINING_N_O_RESIDUALS

======================================================================
13. TERMINAL RESPONSE
======================================================================

Return compactly:

```
STATUS=
PROGRAM_ID=software-architecture-completion-20260925-v1
ROOT_ID=root-j-gate1-framework-mainline-closure

SECOND_CONTINUATION_START_SHA=5585fed27cc1343074bffb62005d9ffa011222ef
PRODUCT_TERMINAL_SHA=
FINAL_REMOTE_ROOT_J_SHA=
REMOTE_DURABILITY=

J2_R1_ENVELOPE_CLAIM_CLASS=
J2_R1_REFERENCE_CLOSURE=
J2_R2_QUERY_UNIVERSE=
QUERY_UNIVERSE_AUTHORITY=PREREGISTERED_COMPARISON_CONTRACT

J_R2_SCHEMA_RUNTIME=
J_R3_PAYLOAD_CLOSURE=
J_R4_REGISTRY_CONFINEMENT=
J_R5_SYNTHETIC_AXIS_REPRESENTABILITY=
J_R6_STATE_MATRIX_ORACLE=
J_R7_PRODUCER_INDEPENDENCE=

OPEN_CLAIM_PROSE_DISPOSITION=NON_LOAD_BEARING_N_O_PROTOCOL_DEBT
J_DELTA_2_DISPOSITION=ROOT_N_CONVERGENCE

TEST_SUMMARY=
WORKSPACE_VERIFIER=
FRESH_FALSIFICATION_RESULT=

OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS=
REMAINING_N_O_RESIDUALS=

REAL_BENCHMARK_RUN=NO
WINNER_DECLARED=NO
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO

HANDOFF_PATH=.orchestration/software-architecture-completion-20260925-v1/goals/root-j/handoff.json

NEXT_SAFE_ACTION=
```

For a clean terminal:

`NEXT_SAFE_ACTION=OWNER_COORDINATOR_REVIEW_SECOND_REMEDIATED_ROOT_J; DO_NOT_MERGE_MAIN`

STOP.
