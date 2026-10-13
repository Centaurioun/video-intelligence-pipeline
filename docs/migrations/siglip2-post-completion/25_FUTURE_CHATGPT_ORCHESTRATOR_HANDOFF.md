# Future ChatGPT Orchestrator Handoff

**Information state:** `STEP10_DOCUMENTS_CANONICALLY_ADOPTED` + `OWNER_APPROVED_FOR_PLANNING` + `TASK0_NO_GO_BLOCKED` + `NOT_AUTHORIZED_FOR_EXECUTION`

## Mission

After V1 completion, coordinate the committed ADR-0002 sequence:

`freeze V1 -> migrate V2 Base -> verify -> extend So400m -> verify -> frozen three-way benchmark -> winner decision`

Do not implement by conversational memory.

Bootstrap from current repository authority.

**Current evidence state (2026-10-11):** preserved V1 source `3586eeaa904fc5a2e6a2745078611886f482f3de`; canonical-main observation `748818e867ce08ccc2367bad21df7d83eaf51d70`; artifact identity `989c1bc6923833a11cfd11b7b756ef1f4ffbe192`; bounded authentic synthetic V1 MPS runtime `634bfed47aec8464c8ca61b15c376f2950c21060`; 811 distinct model-free passes at `6396779e397dc9dba659f4887471de4c6d30aced`; separate historical G03 1,290 regressions at `988b8790cc45ad1c1093f0d1ebbae15ab0716f38`; current runtime inventory / F07 assessment `ce3f570016f3f13e9091fb6989f3a9d3ea783c7d`; final Task 0 gap assessment and E01–E10 refresh `229d08f564fb8c21a7a119fc900eaac82cb64cd0`. The token warning's configuration-level explanation is known, but actual token traces and semantic correctness remain `NOT_OBSERVED`. Task 0 is `NO_GO_BLOCKED`; plan acceptance, V2 Base identity/acquisition authorization, and media authorization remain separate gates.

This handoff remains an orchestration template. It authorizes no code, model acquisition, inference, or media operations. Never begin implementation because this handoff or launch packet exists.

**Post-adoption correction (2026-10-11):** PR #69 merged at `7f4a5ce1baf7de2aa580f1043502458336bf57fe`. The owner decision accepts original plan blob `78127a9199a912531d5b2240eed66e93814d83f3` for planning only; this later documentation version does not replace that reviewed blob. The five Step 10 documents were adopted on PR #69. The successor checklist overlay remains `NO_GO_BLOCKED` for full migration and may identify a candidate model-free Task 1 scope, but no implementation is authorized. V2 identity/acquisition and protected-media permissions remain separately blocked.

## First Session Procedure

1. Verify canonical `main`.
2. Read `AGENTS.md` and `docs/INDEX.md`.
3. Read the current project charter/handoff/orchestration/state-maintenance documents.
4. Read ADR-0002.
5. Read this preparation package entrypoint and manifest.
6. Reconcile the exact source receipts above and distinguish preserved V1 source SHA from the local-first product candidate.
7. Read the successor Task 0 overlay for disposition of all 13 numbered steps of `19_POST_COMPLETION_REFRESH_PROTOCOL.md`. The accepted plan cites all 13; preserve the earlier mismatch only as historical candidate evidence.
8. Treat the exact existing refresh receipt as `BLOCKED`, not readiness clearance; any successor receipt requires a separately authorized, governed refresh run.
9. Complete `26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md`; all required A–D predicates must be PASS before implementation entry.
10. The owner accepted `RETAIN_DESIGN` and the exact reviewed plan blob for planning via PR #69; do not treat this as implementation approval.
11. Before any future first task, use the independently reviewed successor overlay to assess all A–D predicates and the model-free Task 1-specific E–G applicability, then obtain separate exact-scope owner execution authorization and explicit execution-method selection.

## Orchestration State Labels

Use explicit status:

- `VERIFIED`
- `PENDING`
- `NOT_OBSERVED`
- `BLOCKED`
- `INFERRED`

Do not upgrade evidence silently.

## Design Flow

For V1→V2 Base:

1. inspect final repository state;
2. use Superpowers brainstorming;
3. compare at least the minimal profile design with any seam final V1 already provides;
4. preserve rejected alternatives/reconsideration triggers;
5. record a source-grounded `RETAIN_DESIGN` or bounded amendment recommendation; the existing spec remains `OWNER_APPROVED_FOR_PLANNING`, and this assessment adds no execution authority;
6. use writing-plans;
7. execute in isolation;
8. use TDD;
9. request review;
10. verification-before-completion;
11. freeze reproducible V2 Base candidate.

Repeat the appropriate design/plan/review/verification gates for So400m.

ADR-0002 commits the direction, not the exact implementation details.

## Parallelism Guidance

Use parallel work only for genuinely independent tasks.

Good candidates may include:

- independent documentation/source refresh;
- test-surface audit separate from dependency/runtime audit;
- benchmark template preparation independent of model implementation.

Avoid parallel writers on:

- shared model-profile contract;
- semantic-space schema;
- shared test fixtures;
- migration plan authority.

Prefer one owner for shared contracts.

## V1 Preservation

Before any V2 integration:

- record V1 completion SHA/tag;
- verify V1 model/runtime identity;
- preserve reproducibility evidence;
- verify branch ancestry;
- prevent destructive cleanup.

If V1 cannot be reproduced, migration readiness is `BLOCKED`.

## Model Acquisition Boundary

Do not infer permission to download model weights.

When authorized:

- freeze exact upstream revision;
- acquire into approved local immutable location;
- hash exact bytes;
- inventory processor assets;
- record runtime/dependency identity.

A Hugging Face URL in this package is research evidence, not acquisition authorization.

## Migration Completion Discipline

For each candidate, do not accept “it works” as evidence.

Require:

- current code SHA;
- exact model identity;
- exact processor/preprocessing identity;
- targeted tests;
- regression tests;
- authorization-bound smoke evidence where permitted;
- review outcome;
- verification receipt;
- unresolved findings.

Use `27_POST_MIGRATION_VERIFICATION_CHECKLIST.md`.

## Benchmark Activation

Do not begin the comparative benchmark until all three candidates are independently reproducible and benchmark-eligible.

Before seeing final comparative results, freeze:

- corpus;
- source/sample manifest;
- query set;
- relevance/annotation rules;
- metrics/aggregation;
- performance protocol;
- winner decision rules.

Then execute the same benchmark envelope for every candidate.

## Decision Discipline

Possible outcomes remain:

- V2 Base selected;
- V2 So400m selected;
- V1 remains adequate.

Do not force a migration result because ADR-0002 planned SigLIP2 evaluation.

The benchmark is allowed to show that the additional cost is not justified.

## Full Archive Boundary

A benchmark winner does not itself authorize the full ~400-hour index.

After the winner decision:

1. record the decision and evidence;
2. update handoff/state;
3. request/confirm applicable authorization;
4. plan full-archive indexing separately.

## Handoff to Codex

Use `24_FUTURE_CODEX_LAUNCH_PACKET.md` only after replacing every placeholder with current evidence or explicit `BLOCKED`.

Never hand Codex a prompt that contains stale completion SHA/model identity as if current. The launch packet must point to the completed post-completion refresh receipt.
An owner-accepted plan is still not implementation authorization. Require a separate exact-scope implementation authorization; model acquisition/inference and protected-media access each need explicit current authorization.

## Failure Handling

Unexpected implementation/test/integration failure:

`systematic-debugging before fix proposal`

Review feedback:

`receiving-code-review before applying changes`

Completion claim:

`verification-before-completion`

If the project state conflicts with this preparation package, current verified repository evidence wins.

## Proposed pre-Gate-B synthetic execution handoff — not active

**Status:** `PROPOSED_FOR_EXACT_OWNER_REVIEW — NOT APPROVED — NOT ADOPTED — NOT AUTHORIZED_FOR_EXECUTION`. The existing Task 0/Gate B blocked status and stop conditions remain binding until the exact coordinated amendment is accepted and canonically adopted. If adopted, only separately granted T2-SYN/T3-SYN/T4-SYN model-free slices may be scheduled concurrently after exact post-adoption base/interface checks and disjoint path ownership. T5-SYN is serial after the three exact interfaces are independently verified and accepted together and requires a separate later grant. Its test grant must include and side-effect-screen `tests/vip_fvs/unit/test_real_source_service.py`, plus negative no-model-open/no-asset/no-cache/no-network guards; otherwise narrow its source-authorization claim or defer it. Bind every grant to paths, operations, tests, environment, method, isolated branch/base, expiry and supersession. Adoption alone is not execution authority or READY status.

Keep generated inputs and temporary outputs synthetic/test-managed. Do not access assets/caches, use network/provider/cloud, load or infer with a model, probe MPS/hardware, process real/protected media, benchmark, index the archive, promote a Gate, mutate canonical main, or alter Task 0 evidence. Preserve Task 0/Gate B `NO_GO_BLOCKED`, H, all 56 predicate identities/statuses, all 13 refresh steps, Gate A's Task 1-only scope, and all authentic model/runtime/media gates. The integration design spec was compared and no amendment is needed: it specifies design/interfaces, not an incompatible execution authorization rule.

## Proposed native-Base Task 4/5 execution handoff — not active

**Status:** `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION`. This handoff is not a dispatch packet. Future owner actions must separately adopt the exact reviewed exception documents, decide whether to adopt/revise the Portfolio DAG, issue a Task 4 exact grant, and issue a distinct conditional Task 5 grant. None implies another. Gate B acceptance never replaces the exact grant, and no lane is READY from this proposal.

**Task 2/3 evidence status:** NOT_ESTABLISHED. The historical root-ledger ACCEPT/76/50 is a historical report, not a named independent Task 2/3 feature review or accepted interface-fingerprint receipt. W07 is an audit, not that receipt. Before any Task 5 grant or BUILD, an independent reviewer must accept an immutable Task 2/3 source snapshot identified by exact commit and tree, record the interface digests and review receipt, and verify both digests against Task 5's exact consuming base. Until then Task 5 is blocked.

For Task 4, entry requires EXACT_PER_TASK_GRANT AND (ACCEPTED_APPLICABLE_GATE_B OR EXACT_INDEPENDENTLY_REVIEWED_OWNER_ACCEPTED_AND_CANONICALLY_ADOPTED_TASK_SPECIFIC_SOURCE_ONLY_EXCEPTION), plus its Task 1 interface prerequisite below. For Task 5, entry separately requires EXACT_PER_TASK_GRANT AND (ACCEPTED_APPLICABLE_GATE_B OR EXACT_INDEPENDENTLY_REVIEWED_OWNER_ACCEPTED_AND_CANONICALLY_ADOPTED_TASK_SPECIFIC_SOURCE_ONLY_EXCEPTION), plus its Task 2/3 and Task 4 interface prerequisites below. For both tasks, Gate B does not replace the separate exact grant.

Task 5 BUILD interface freeze has two permitted routes. In the normal sequential route, an independently accepted Task 4 interface fingerprint must have an acceptance receipt binding it to Task 4's exact source SHA, and that same fingerprint must be bound to Task 5's exact consuming base. Only when Task 4 and Task 5 BUILD overlap may Task 5 instead consume the exact frozen Task 4 interface fingerprint `5901fc075f400a199042488f35070b890b25a6b1`, independently reviewed and bound to both Task 4's exact source base and Task 5's exact consuming base; its `ACCEPT_WITH_LIMITS` disposition is for the documentary interface only. This overlap route does not satisfy Task 4 final-source acceptance. Task 5 final VERIFY always requires independent acceptance of Task 4's final source SHA, with the acceptance receipt binding that final source to the frozen interface and accepted Task 1 fingerprint. Any consumed interface or contract change marks affected Task 5 descendants stale and requires stop, rebind, and review before continuation.

Only fake-injected, model-free native Base Task 4 source guards and checked CLI Task 5 wiring on the exact exclusive paths are contemplated. Existing runtime-oriented plan steps and T4-SYN/T5-SYN remain separate. Task 4 requires accepted Task 1 `ModelProfile` interface identity at its exact base. Frozen Task 4 interface contract blob `5901fc075f400a199042488f35070b890b25a6b1` is `ACCEPT_WITH_LIMITS` for documentary interface only, not implementation or final-source acceptance. Task 5 BUILD binds accepted Task 2/3 fingerprints and that frozen interface to its exact base. Task 5 final VERIFY requires independently accepted Task 4 final source SHA, with the acceptance receipt binding that source to the frozen Task 4 interface and Task 1 fingerprint. Stop on any missing, stale, or mismatched binding.

Task 4 owns only `experiments/persistent_local_index/siglip2_native.py` and `experiments/persistent_local_index/tests/test_siglip2_native.py`. Task 5 owns only `experiments/persistent_local_index/embedding.py`, `src/vip_fvs/cli.py`, and `tests/vip_fvs/integration/test_native_base_cli_contract.py`. Preserve V1 no-flag behavior, authorization before factory construction, distinct semantic-space/generation identities, and native source PTS/timebase. No model/asset/cache/device/network/media, inference, benchmark, production, Gate promotion, or Task 6+ scope. Task 0/Gate B remain `NO_GO_BLOCKED`; no implementation authority or source grant is created.
