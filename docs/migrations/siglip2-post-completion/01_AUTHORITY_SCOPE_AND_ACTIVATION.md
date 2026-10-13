# Authority, Scope, and Activation

**Information state:** `FROZEN_DECISION` + `NOT_AUTHORIZED_FOR_EXECUTION`  
**Authority parent:** `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md`

## Role

This document prevents preparation work from being mistaken for execution authority.

The accepted post-completion direction is binding, but the actual SigLIP2 migration is intentionally deferred until the current V1 SigLIP1 Base implementation is complete and separately verified.

## Allowed During Preparation

The following work is within this documentation-only preparation project:

- read current repository files, tests, history, and existing evidence;
- inspect public official documentation and primary research sources;
- create new Markdown/YAML/JSON/CSV preparation artifacts;
- record current repository facts as dated/SHA-bound snapshots;
- record official external model facts as external evidence;
- design future runbooks, checklists, manifests, result schemas, and launch packets;
- specify a future synthetic fake-vector rehearsal without implementing it;
- identify facts that must be reverified at V1 completion.

This permission does not alter the current V1 product implementation.

## Explicitly Deferred

The following are **not authorized by this preparation package**:

- modifying current production implementation for SigLIP2, except the exact Task 1 scope only if the separate Gate A amendment and every activation precondition below are canonically adopted and the owner issues the required exact-scope execution authorization;
- modifying current tests for SigLIP2, except the exact model-free Task 1 tests under that same Gate A authorization;
- downloading or acquiring SigLIP2 checkpoints or model assets;
- provider/cloud model calls or unrelated network egress;
- real or protected archive-media execution;
- SigLIP2 MPS/CPU inference;
- full-archive indexing or re-indexing;
- production promotion;
- Gate promotion;
- destructive cleanup or deletion of V1 evidence;
- real-media editing, rendering, export, or QC;
- declaring V2 Base or V2 So400m the winner before the planned project benchmark.

Separate, current authorization remains required wherever repository policy requires it.

## Gate B Activation Preconditions — Full Migration

Full migration implementation, including Task 2 onward and all runtime/model/media work, may begin only after all of the following are true:

1. **V1 completion is verified.** The current SigLIP1 Base project has reached its separately defined finish line.
2. **V1 is preserved.** An immutable completion SHA/tag or equivalent reproducible identity exists.
3. **Preparation snapshots are refreshed.** The future `19_POST_COMPLETION_REFRESH_PROTOCOL.md` has been run against the completed V1 state.
4. **Readiness is checked.** The future `26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md` is satisfied.
5. **Design authority is current.** The actual migration design is revalidated through the applicable Superpowers brainstorming/design flow.
6. **Required execution authorization exists.** Model acquisition, protected-media use, and other gated actions are separately authorized when needed.

A failure of any prerequisite is a stop condition for migration execution, not permission to infer a missing value.

## Gate A — Task 1 Preparatory Implementation Exception

Task 1 is software implementation associated with the V2 migration program; its model-free scope does not make it documentation-only work. The owner may authorize only the accepted plan's Task 1, “Closed, validated three-profile semantic-space contract,” after verified V1 completion and preservation. Gate A is a separate, narrow exception and does not activate the V2 runtime migration.

Gate A may be considered despite a blocked full-migration receipt only after an exact owner-accepted amendment to ADR-0002 and the coordinated subordinate contracts is canonically adopted. It then requires:

1. a fresh exact-main Task 1 scoped-readiness decision with current evidence for the 56 predicates and all 13 refresh steps, explicit A–D disposition, and E–G applicability. Every Task 1-required A–D predicate must be freshly evidenced and satisfied under its unchanged pass criteria; any required FAIL, BLOCKED, unresolved condition, or qualification that does not meet the existing criterion blocks Gate A. An explicitly permitted `NOT_APPLICABLE` remains only where the predicate already allows it. Literal checklist `PASS` and qualified overlay statuses (including `PASS_WITH_LIMITS` and `PASS_PLANNING_ONLY`) retain their distinct existing meanings and are not normalized or promoted;
2. independent review accepting that exact scoped decision; and
3. one separate explicit owner Task 1 execution authorization that binds the exact decision, accepted-plan provenance, allowed files and operations, execution method, branch/base SHA, and expiry/supersession rules.

No second task-start approval is implied: the single owner execution authorization must contain the required start binding. A mismatch, stale main or contract, missing field, or unresolved contradiction blocks entry.

The permitted operations are limited to the accepted Task 1 frozen profile validation, deterministic mapping to the existing `SemanticSpace` contract, synthetic identity fixtures, model-free tests, V1 identity-preservation regression, independent feature review, and bounded verification, within the accepted Task 1 file scope. Task 2 or later, dependency/environment changes, real model or processor identity/acquisition/load, inference/MPS, media, provider/cloud/egress, benchmarking, full-archive indexing, Gate promotion, and production integration remain excluded.

Gate A does not satisfy or change any checklist predicate, replace the full Task 0 `NO_GO_BLOCKED` decision, rewrite a blocked receipt, or grant Gate B readiness. Absent every condition above, Task 1 remains blocked.

## Proposed separate synthetic Task 2–5 entry — not active

**Status:** `PROPOSED_FOR_EXACT_OWNER_REVIEW — NOT APPROVED — NOT ADOPTED — NOT AUTHORIZED_FOR_EXECUTION`. This section takes effect only with exact owner acceptance and canonical adoption of the complete coordinated amendment. If adopted, it supersedes only the Task 2–5 implementation-entry wording in “Gate B Activation Preconditions”; all Gate B/full-migration predicates and operations remain unchanged. Adoption is not a worker grant or READY signal.

After adoption, the owner may issue separate exact execution grants for T2-SYN (storage/indexer), T3-SYN (search/fake seam), and T4-SYN (mocked adapter). Their exact exclusive path lists are in the plan's Proposed pre-Gate-B synthetic exception. Each requires accepted Task 1 interfaces at the exact authorized base, an exact path/operation/test/environment/method/branch/base/expiry/supersession binding, and explicit synthetic-only side-effect boundaries. These three may run concurrently only with disjoint paths. T5-SYN is serial after all three exact interfaces are independently verified and accepted together and requires its own later grant. That grant must side-effect-screen `tests/vip_fvs/unit/test_real_source_service.py` and prove no model open, asset read, cache access, or network call; otherwise narrow the authorization-order claim to what the safe granted tests establish or defer T5.

All four slices exclude dependencies/config mutation, model/processor/checkpoint/cache access or acquisition, network/provider/cloud, model load/inference/MPS/hardware checks, real/protected media, benchmark, full archive, production integration, Gate promotion, and canonical-main writes. Unsafe tests are not run. No slice changes Task 0/Gate B `NO_GO_BLOCKED`, H, any of the 56 predicate identities/statuses, protocol Steps 1–13, Gate A's Task 1-only scope, or evidence classifications. Tasks 6 onward and every authentic model/runtime/media gate remain under Gate B. Fresh exact-base and contract checks plus applicable independent verification are required before any slice is called READY.

## Required Post-Completion Sequence

Once activated, the intended order remains:

1. preserve completed V1 Base;
2. migrate V1 Base to V2 Base;
3. independently verify V2 Base;
4. extend the validated SigLIP2 path to V2 So400m;
5. independently verify V2 So400m;
6. freeze the small benchmark corpus, queries, relevance rules, metrics, and winner rules;
7. run V1 Base vs V2 Base vs V2 So400m under the same comparison envelope;
8. record the comparative evidence;
9. select the preferred representation;
10. only then consider separately authorized full-archive indexing.

## Fail-Closed Rules

When authority is ambiguous:

- do not download a model;
- do not process archive media;
- do not widen network access;
- do not infer Gate promotion;
- do not replace current V1 implementation state;
- record `BLOCKED` or `NOT_OBSERVED` as appropriate and seek current authorization.

When a preparation fact conflicts with current repository evidence:

- current verified repository evidence wins;
- mark the preparation fact stale;
- refresh dependent artifacts before continuing.

When an external source conflicts with local measured evidence:

- preserve both with their evidence classes;
- do not silently upgrade or erase either;
- investigate the mismatch before relying on it operationally.

## Invariants That Migration Cannot Override

The model migration does not change these project rules:

- source media remains immutable unless a separately approved policy says otherwise;
- semantic/model timestamps remain candidate evidence only;
- exact temporal work requires source-native PTS/timebase evidence;
- VFR frame positions are never inferred as seconds multiplied by nominal FPS;
- evidence classes remain `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`;
- `NOT_OBSERVED` remains an availability/state marker, not an evidence class;
- incompatible semantic spaces are never silently mixed;
- stronger model capability does not silently upgrade evidence strength.

## Dormant State

Before V1 completion, the correct state of this package is:

`PREPARED / DORMANT / NOT_AUTHORIZED_FOR_EXECUTION`

That state is intentional.

## Proposed native-Base Task 4/5 exception — not active

**Status:** `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION`. This proposal concerns only fake-injected, model-free native Base Task 4 source and checked CLI Task 5 source on the exact exclusive paths below. It does not activate the plan's runtime-oriented Task 4/5 steps, T4-SYN/T5-SYN, or other dormant work.

**Task 2/3 evidence status:** NOT_ESTABLISHED. The historical root-ledger ACCEPT/76/50 is a historical report, not a named independent Task 2/3 feature review or accepted interface-fingerprint receipt. W07 is an audit, not that receipt. Before any Task 5 grant or BUILD, an independent reviewer must accept an immutable Task 2/3 source snapshot identified by exact commit and tree, record the interface digests and review receipt, and verify both digests against Task 5's exact consuming base. Until then Task 5 is blocked.

For Task 4, entry requires EXACT_PER_TASK_GRANT AND (ACCEPTED_APPLICABLE_GATE_B OR EXACT_INDEPENDENTLY_REVIEWED_OWNER_ACCEPTED_AND_CANONICALLY_ADOPTED_TASK_SPECIFIC_SOURCE_ONLY_EXCEPTION), plus its Task 1 interface prerequisite below. For Task 5, entry separately requires EXACT_PER_TASK_GRANT AND (ACCEPTED_APPLICABLE_GATE_B OR EXACT_INDEPENDENTLY_REVIEWED_OWNER_ACCEPTED_AND_CANONICALLY_ADOPTED_TASK_SPECIFIC_SOURCE_ONLY_EXCEPTION), plus its Task 2/3 and Task 4 interface prerequisites below. For both tasks, Gate B does not replace the separate exact grant.

Task 5 BUILD interface freeze has two permitted routes. In the normal sequential route, an independently accepted Task 4 interface fingerprint must have an acceptance receipt binding it to Task 4's exact source SHA, and that same fingerprint must be bound to Task 5's exact consuming base. Only when Task 4 and Task 5 BUILD overlap may Task 5 instead consume the exact frozen Task 4 interface fingerprint `5901fc075f400a199042488f35070b890b25a6b1`, independently reviewed and bound to both Task 4's exact source base and Task 5's exact consuming base; its `ACCEPT_WITH_LIMITS` disposition is for the documentary interface only. This overlap route does not satisfy Task 4 final-source acceptance. Task 5 final VERIFY always requires independent acceptance of Task 4's final source SHA, with the acceptance receipt binding that final source to the frozen interface and accepted Task 1 fingerprint. Any consumed interface or contract change marks affected Task 5 descendants stale and requires stop, rebind, and review before continuation.

Any future owner decision must separately: (1) accept the exact independently reviewed coordinated exception documents and canonically adopt them; (2) decide separately whether to adopt or revise the Portfolio DAG; (3) issue an exact Task 4 source/test/operations/environment/branch/base grant; and (4) only after its prerequisites are evidenced, issue a distinct Task 5 grant. These decisions do not imply one another. Accepted applicable Gate B may satisfy the relevant gate condition but never replaces the exact per-task grant. Nothing here sets READY or dispatches a worker.

Task 4 requires an independently accepted Task 1 `ModelProfile` interface fingerprint bound to its exact source base. The frozen Task 4 interface contract blob `5901fc075f400a199042488f35070b890b25a6b1` is `ACCEPT_WITH_LIMITS` for the documentary interface only; it is neither implementation acceptance nor Task 4 final-source acceptance. Task 5 BUILD requires accepted Task 2 and Task 3 interface fingerprints and the frozen Task 4 interface fingerprint bound to its exact consuming base. Task 5 final VERIFY additionally requires independent acceptance of Task 4's final source candidate SHA, with its receipt binding the frozen Task 4 interface and Task 1 interface fingerprints. Documentary interface acceptance cannot substitute for final-source acceptance. Missing, stale, or mismatched bindings block the relevant step.

Task 4 owns only `experiments/persistent_local_index/siglip2_native.py` and `experiments/persistent_local_index/tests/test_siglip2_native.py`. Task 5 owns only `experiments/persistent_local_index/embedding.py`, `src/vip_fvs/cli.py`, and `tests/vip_fvs/integration/test_native_base_cli_contract.py`. The claim is limited to fake-injected model-free source guards and checked CLI wiring. Preserve V1 no-flag behavior, source authorization before factory construction, distinct V1/V2 Base semantic-space and generation identities, and source PTS/timebase requirements. No authentic tokenizer, preprocessing, mask/pooling, runtime/device, retrieval-quality, inference, benchmark, production, or Gate-promotion claim follows. No model/processor/assets/cache, network/provider, real/protected media, or Task 6+ work is included. Task 0/Gate B remain `NO_GO_BLOCKED`; H, predicate identities/statuses, 13 refresh steps, Gate A's Task 1-only scope, and historical evidence remain unchanged.
