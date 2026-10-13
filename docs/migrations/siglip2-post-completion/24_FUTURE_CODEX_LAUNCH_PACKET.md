# Future Codex Launch Packet — SigLIP2 Migration

**Information state:** `STEP10_DOCUMENTS_CANONICALLY_ADOPTED` + `OWNER_APPROVED_FOR_PLANNING` + `TASK0_NO_GO_BLOCKED` + `NOT_AUTHORIZED_FOR_EXECUTION`

**2026-10-11 adoption state:** owner approval is recorded on PR #69 for exact originally reviewed implementation-plan blob `78127a9199a912531d5b2240eed66e93814d83f3`; PR #69 merged at `7f4a5ce1baf7de2aa580f1043502458336bf57fe`. The plan's current documentation version records `OWNER_APPROVED_FOR_PLANNING`. The accepted blob is provenance, not the current blob after this status correction. The Step 10 documents are canonical after PR #69. Task 0 remains `NO_GO_BLOCKED`; neither plan acceptance nor document adoption authorizes implementation.

## Use Condition

**This packet does not itself authorize implementation.** Task 1 is V2-related software implementation, not documentation-only work. Task 0 remains `NO_GO_BLOCKED` for Gate B/full migration, Tasks 2 onward, and runtime/model/media work. Task 1 may be considered despite a blocked full-migration receipt only after the exact ADR-0002 and coordinated subordinate amendment candidate is owner-accepted and canonically adopted, a fresh exact-main Task 1 scoped-readiness decision is independently accepted, and one separate explicit owner Task 1 execution authorization is issued. That decision must freshly evidence every Task 1-required A–D predicate and find it satisfied under its unchanged pass criteria; any required FAIL, BLOCKED, unresolved condition, or qualification that does not satisfy the existing criterion blocks Gate A. An explicitly permitted `NOT_APPLICABLE` remains only where the predicate already allows it. Literal checklist `PASS` and qualified overlay statuses such as `PASS_WITH_LIMITS` and `PASS_PLANNING_ONLY` retain their separate meanings and are never normalized or promoted. The authorization must bind the same decision and accepted plan, exact allowed files and operations, execution method, branch and base SHA, and expiry/supersession conditions. If any condition is missing, stale, or mismatched, stop with `TASK1_PREPARATORY_ENTRY_BLOCKED` and do not begin.

Gate A allows only the accepted plan's Task 1 closed, validated three-profile semantic-space contract: frozen profile validation, deterministic mapping to the existing `SemanticSpace` contract, synthetic identity fixtures, model-free tests, V1 identity-preservation regression, independent feature review, and bounded verification within the accepted Task 1 file scope. It does not include Task 2 or later, dependency/environment changes, real model or processor identity/acquisition/load, inference/MPS, archive/video/media input, provider/cloud/egress, benchmark, full-archive indexing, Gate promotion, or production integration. Gate A does not clear any Task 0 predicate or establish Gate B readiness.

Full migration, Gate B, remains subject to the unchanged Task 0 and all applicable model/runtime/media and later-stage gates. Any model, runtime, or media action requires its own exact current authorization.

Do not use this packet to start implementation until:

- V1 completion is verified and frozen;
- `19_POST_COMPLETION_REFRESH_PROTOCOL.md` has been completed;
- the full-migration checklist is satisfied for Gate B, or, for Gate A only, the separate scoped decision and authorization above are current;
- current migration design has passed Superpowers brainstorming approval;
- a current implementation plan exists;
- any model acquisition or real-media execution has its own explicit authorization.

## Fill Before Launch

Replace these placeholders from current repository evidence:

- `3586eeaa904fc5a2e6a2745078611886f482f3de` (preserved V1 source; local-first completion candidate `e956722a0fc2109eb4651ce728e919e691162511`)
- `NONE`
- `748818e867ce08ccc2367bad21df7d83eaf51d70` (refresh authority observation; refetch and verify before any future task)
- `docs/superpowers/specs/2026-10-09-vip-v2-siglip2-integration-design.md` (`OWNER_APPROVED_FOR_PLANNING`)
- `docs/superpowers/plans/2026-10-09-vip-v2-siglip2-migration-implementation-plan.md` (`OWNER_APPROVED_FOR_PLANNING`; original accepted blob `78127a9199a912531d5b2240eed66e93814d83f3`; merged PR #69 at `7f4a5ce1baf7de2aa580f1043502458336bf57fe`)
- `BLOCKED`
- `BLOCKED`
- `BLOCKED`
- `docs/agent-runs/run-20261011-vip-v2-task0-final-gap-reconciliation/refresh-receipt.yaml` at `229d08f564fb8c21a7a119fc900eaac82cb64cd0` (`BLOCKED`, complete blocked-outcome receipt)
- Current runtime inventory: `docs/agent-runs/run-20261011-vip-v1-runtime-baseline-freeze/runtime-inventory.json` at `ce3f570016f3f13e9091fb6989f3a9d3ea783c7d` (`F07=PASS_CURRENT_RUNTIME_RECEIPT_ONLY`)

Do not invent a missing value.

## Codex Prompt Template

```text
You are implementing the post-completion SigLIP2 migration for
Centaurioun/video-intelligence-pipeline.

AUTHORITATIVE START:
- V1 preserved source SHA: `3586eeaa904fc5a2e6a2745078611886f482f3de`
- V1 local-first completion candidate: `e956722a0fc2109eb4651ce728e919e691162511`; release tag: `NONE`
- canonical-main evidence snapshot: `748818e867ce08ccc2367bad21df7d83eaf51d70` (must be freshly verified)
- accepted plan provenance: blob `78127a9199a912531d5b2240eed66e93814d83f3`; durable owner decision on PR #69; adoption merge `7f4a5ce1baf7de2aa580f1043502458336bf57fe`
- readiness: `NO_GO_BLOCKED`; design: `OWNER_APPROVED_FOR_PLANNING`

READ FIRST, IN ORDER:
1. AGENTS.md
2. docs/INDEX.md
3. current docs/project/00_PROJECT_CHARTER.md
4. current docs/project/01_CURRENT_STATE_AND_HANDOFF.md
5. current docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md
6. docs/project/STATE_MAINTENANCE_PROTOCOL.md
7. docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md
8. docs/migrations/siglip2-post-completion/00_README_AND_ENTRYPOINT.md
9. docs/migrations/siglip2-post-completion/01_AUTHORITY_SCOPE_AND_ACTIVATION.md
10. docs/migrations/siglip2-post-completion/19_POST_COMPLETION_REFRESH_PROTOCOL.md
11. `docs/agent-runs/run-20261011-vip-v2-task0-final-gap-reconciliation/refresh-receipt.yaml` (`BLOCKED`; not implementation-entry clearance)
12. docs/migrations/siglip2-post-completion/07_MIGRATION_SURFACE_SNAPSHOT.md
13. docs/migrations/siglip2-post-completion/08_HARDCODE_AND_ASSUMPTION_REGISTER.md
14. docs/migrations/siglip2-post-completion/09_PRESERVE_BOUNDARIES.md
15. docs/migrations/siglip2-post-completion/10_TARGET_MODEL_PROFILE_DESIGN.md
16. docs/migrations/siglip2-post-completion/11_V1_TO_V2_BASE_RUNBOOK.md
17. docs/migrations/siglip2-post-completion/14_TEST_AND_ACCEPTANCE_MATRIX.md
18. `docs/superpowers/specs/2026-10-09-vip-v2-siglip2-integration-design.md` (`OWNER_APPROVED_FOR_PLANNING` only)
19. `docs/superpowers/plans/2026-10-09-vip-v2-siglip2-migration-implementation-plan.md` (exact accepted SHA must be supplied after owner decision)

Treat preserved V1 `3586eeaa904fc5a2e6a2745078611886f482f3de`, freshly verified canonical main, and the exact post-completion receipt as authority over preparation snapshots. If the receipt is missing or `BLOCKED`, Gate B/full migration remains blocked. The receipt's blocked status does not by itself bar Gate A once, and only once, every adopted-amendment, independent scoped-readiness, and separate owner execution-authorization condition above is met.

TASK:
Do not start implementation unless the explicit Use Condition above is proven. Planning documents do not authorize implementation. If and only if all Gate A conditions are proven, implement ONLY the accepted-plan Task 1 file and operation scope named in the matching owner execution authorization. Do not infer Gate B permission or proceed to Task 2 or later.

MANDATORY:
- use isolated branch/worktree;
- use test-driven-development for every behavior change;
- preserve V1 reproducibility;
- keep semantic spaces isolated;
- preserve source-native PTS/timebase and evidence rules;
- preserve authorization-before-real-runtime behavior;
- do not broaden into editing/render/QC refactors;
- do not implement So400m behavior beyond already-approved dimension/profile
  preparation needed by the V2 Base design;
- request code review before integration;
- run verification-before-completion before any DONE claim.

MODEL ACQUISITION:
V2 Base frozen revision: BLOCKED
V2 Base weights SHA256: BLOCKED
authorized local model root: BLOCKED

If any required model identity/authorization value is BLOCKED, do not
download, infer, or substitute it. Complete all dependency-safe code/test
work that remains authorized, then report BLOCKED precisely.

DO NOT:
- modify protected/archive media;
- run the 400-hour archive;
- claim benchmark superiority;
- mix V1 and V2 vectors;
- infer VFR frame positions from seconds × nominal FPS;
- force push, hard reset, git clean, or destructively rewrite history.

Return exact branch/worktree, base SHA, final SHA, files changed, tests run,
verification evidence, unresolved blockers, and whether the candidate is
ready for independent review.
```

## After V2 Base Completion

Do not reuse the same prompt unchanged for So400m.

Create a second launch from:

- the verified V2 Base candidate SHA;
- refreshed `12_V2_BASE_TO_SO400M_RUNBOOK.md`;
- exact frozen So400m model contract;
- current plan and authorization.

## Why This Packet Is a Template

Pre-completion paths and runtime facts may change.

The packet intentionally contains placeholders so a future agent cannot mistake today's snapshot for the final V1 migration base.

## Proposed pre-Gate-B synthetic launch path — not active

**Status:** `PROPOSED_FOR_EXACT_OWNER_REVIEW — NOT APPROVED — NOT ADOPTED — NOT AUTHORIZED_FOR_EXECUTION`. The Gate B stop condition above remains operative unless the exact coordinated amendment is owner-accepted and canonically adopted. If adopted, it supersedes only the blanket Tasks 2–5 entry rule for the separately defined T2-SYN/T3-SYN/T4-SYN slices; T5-SYN requires later serial interface acceptance and a separate exact grant. Before any dispatch, re-read the adopted contracts, verify exact base and Task 1/interface fingerprints, and obtain a per-worker owner grant binding the exact plan paths, operations, side-effect-screened commands, environment, method, isolated branch/base, expiry, and supersession. Require disjoint ownership for concurrent T2/T3/T4. T5's selected tests must include and side-effect-screen `tests/vip_fvs/unit/test_real_source_service.py`, and explicitly assert no model open, asset read, cache access, or network call; if unavailable, narrow the authorization-order claim or defer T5. Unsafe tests are `NOT_RUN`.

Every synthetic slice remains model/processor/checkpoint/cache blind, network/provider/cloud offline, and restricted to generated inputs and test-managed temporary files. Exclude dependency/config changes, real model loading/inference/MPS or hardware probes, real/protected media, benchmark/full archive, production integration, Gate promotion, and canonical-main writes. No result satisfies a checklist predicate or changes full Task 0/Gate B `NO_GO_BLOCKED`, H, the 56 IDs/statuses, protocol Steps 1–13, Gate A Task 1 scope, or authentic model/runtime/media gates. No worker is READY without the exact adoption, fresh check, and applicable grant.

## Proposed native-Base Task 4/5 launch condition — not active

**Status:** `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION`. No launch is permitted from this proposal. Future owner actions are separate: adopt the exact independently reviewed exception documents; decide separately whether to adopt/revise the Portfolio DAG; issue exact Task 4 source/test authority; and issue a distinct Task 5 grant only after prerequisites. Accepted applicable Gate B may satisfy the relevant gate condition but never replaces the per-task grant. No READY status or dispatch follows.

**Task 2/3 evidence status:** NOT_ESTABLISHED. The historical root-ledger ACCEPT/76/50 is a historical report, not a named independent Task 2/3 feature review or accepted interface-fingerprint receipt. W07 is an audit, not that receipt. Before any Task 5 grant or BUILD, an independent reviewer must accept an immutable Task 2/3 source snapshot identified by exact commit and tree, record the interface digests and review receipt, and verify both digests against Task 5's exact consuming base. Until then Task 5 is blocked.

For Task 4, entry requires EXACT_PER_TASK_GRANT AND (ACCEPTED_APPLICABLE_GATE_B OR EXACT_INDEPENDENTLY_REVIEWED_OWNER_ACCEPTED_AND_CANONICALLY_ADOPTED_TASK_SPECIFIC_SOURCE_ONLY_EXCEPTION), plus its Task 1 interface prerequisite below. For Task 5, entry separately requires EXACT_PER_TASK_GRANT AND (ACCEPTED_APPLICABLE_GATE_B OR EXACT_INDEPENDENTLY_REVIEWED_OWNER_ACCEPTED_AND_CANONICALLY_ADOPTED_TASK_SPECIFIC_SOURCE_ONLY_EXCEPTION), plus its Task 2/3 and Task 4 interface prerequisites below. For both tasks, Gate B does not replace the separate exact grant.

Task 5 BUILD interface freeze has two permitted routes. In the normal sequential route, an independently accepted Task 4 interface fingerprint must have an acceptance receipt binding it to Task 4's exact source SHA, and that same fingerprint must be bound to Task 5's exact consuming base. Only when Task 4 and Task 5 BUILD overlap may Task 5 instead consume the exact frozen Task 4 interface fingerprint `5901fc075f400a199042488f35070b890b25a6b1`, independently reviewed and bound to both Task 4's exact source base and Task 5's exact consuming base; its `ACCEPT_WITH_LIMITS` disposition is for the documentary interface only. This overlap route does not satisfy Task 4 final-source acceptance. Task 5 final VERIFY always requires independent acceptance of Task 4's final source SHA, with the acceptance receipt binding that final source to the frozen interface and accepted Task 1 fingerprint. Any consumed interface or contract change marks affected Task 5 descendants stale and requires stop, rebind, and review before continuation.

This exception concerns only fake-injected, model-free native Base Task 4 and checked CLI Task 5 source on the exact paths below. It does not authorize the existing runtime-oriented Task 4/5 plan steps or convert T4-SYN/T5-SYN. Task 4 requires an independently accepted Task 1 `ModelProfile` fingerprint bound to its exact base. The frozen Task 4 interface contract blob `5901fc075f400a199042488f35070b890b25a6b1` is `ACCEPT_WITH_LIMITS` for documentary interface only, not implementation or final-source acceptance. Task 5 BUILD binds accepted Task 2/3 fingerprints and the frozen Task 4 interface fingerprint to its exact base. Task 5 final VERIFY requires independent acceptance of Task 4's final source SHA, with receipt bindings to the frozen Task 4 interface and Task 1 fingerprint.

Task 4 paths: `experiments/persistent_local_index/siglip2_native.py`, `experiments/persistent_local_index/tests/test_siglip2_native.py`. Task 5 paths: `experiments/persistent_local_index/embedding.py`, `src/vip_fvs/cli.py`, `tests/vip_fvs/integration/test_native_base_cli_contract.py`. Fake-injected tests and static checks only. No model/processor/assets/cache/device/network/media access, inference, benchmark, production integration, Gate promotion, or Task 6+ work. Stop on any missing, stale, or mismatched binding. Task 0/Gate B remain `NO_GO_BLOCKED`.
