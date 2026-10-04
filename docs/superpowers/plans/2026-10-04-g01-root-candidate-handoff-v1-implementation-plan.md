# G01 Root Candidate Handoff v1 Implementation Plan

> **For agentic workers:** Use the repository-native Execution Portfolio with `superpowers:dispatching-parallel-agents` only for independent files after exact path ownership is assigned. Use `superpowers:test-driven-development` for behavior changes, `superpowers:systematic-debugging` for unexpected failures, and `superpowers:verification-before-completion` before any completion claim. Every milestone in this plan requires separate owner authorization; this document authorizes planning only.

**Goal:** Implement immutable per-root G01 closure records and an explicit six-root selection boundary that supply the existing G01 convergence matrix writer and verifier without changing matrix v1, generic terminal receipts, or Atlas.

**Architecture:** Add a closed handoff schema and a closed selection-manifest schema, backed by canonical JSON/digest utilities, complete-history validation, and a serialized append-only publisher. The selector pins exactly six root histories, their publication checkpoints, and their sole eligible handoff leaves; G01 copies only those records into the existing matrix fields. G02 preflight validates the same frozen selection and current target/supersession state before mutation. No handoff is fabricated until that exact root has completed verified closure.

**Tech Stack:** Python 3; pytest; JSON Schema Draft 2020-12 using the repository's existing validation dependency; Git CLI object/ref inspection; UTF-8 canonical JSON; SHA-256.

**Spec:** `docs/agent-runs/run-20261004-g01-candidate-evidence-contract-reconciliation-design/proposal.md` at design head `de3b14b7a960595900216f35f309b6670b88e848`; matrix consumer contract `docs/superpowers/specs/2026-10-03-g01-convergence-matrix-v1.md`.

## Global Constraints

- The frozen root order is exactly `H3-A07`, `H3-B05`, `H3-C05`, `H3-D05`, `H3-E05`, `H3-F03`.
- Use explicit `generation_id = g01-root-generation/<TASK_ID>/<8-digit-ordinal>`; never infer identity from branch, SHA, tree, run name, or time.
- A handoff describes an exact candidate SHA/tree/base and verified sorted changed paths; its own publication commit does not alter the candidate identity it describes.
- Per-root ordinals advance from complete immutable history under serialized publication; exact retries are idempotent; history rollback, replacement, or missing checkpoint blocks publication and never resets/reuses an ordinal.
- Preserve `convergence-matrix.v1`, the generic terminal receipt, Atlas schemas/data, Frozen Cores, and the six root task definitions.
- `CURRENT` stale-base status is allowed only when candidate `base_sha` exactly equals the resolved head of the approved integration-target identity at closure. Every other relation is `STALE`; G01 preserves the historical result and G02 independently rechecks before integration.
- Problem/delta IDs bind immutable locators and SHA-256 of exact bytes, with a complete inventory that proves empty sets. Changed bytes require a new ref/digest and superseding closure.
- Consumed/produced contract arrays must equal immutable snapshots byte-for-byte at normalized value level; explicit empty snapshots are required for empty sets.
- Feature review is bound to exact candidate SHA/tree/generation. Pending/not-observed is accepted only where the approved G01 core permits and must have explicit immutable state evidence; absence never means approval.
- The selection manifest explicitly binds one root history head, one publication checkpoint, and one eligible handoff for each root. No glob, branch-tip shortcut, latest mutable Atlas field, or implicit default selects a root.
- The committed selection manifest is the G01 matrix attempt's history snapshot/linearization point. G01 must consume its exact selected handoffs; G02 checks the same selected evidence against pinned history plus current target and supersession state and never swaps in a newer selection.
- Do not create handoffs or placeholder candidates for A07, B05, C05, D05, E05, or F03 until each exact root closure exists.
- Future implementation, real G01 execution, G02 integration, push to canonical main, Gate promotion, archive/provider/model/cloud activity, and production/export actions are outside this planning authorization.

## Review Focus

- Two concurrent publishers racing for one root ordinal must serialize; identical evidence returns the same accepted record, while different evidence/dispositions cannot both publish that ordinal. Test duplicate and competing publication attempts in Milestone B/C.
- A rollback, remote branch replacement, or hidden shorter history must not permit ordinal reuse. Test checkpoint mismatch, missing history, non-fast-forward, and remote-behind/diverged states in Milestone B/C.
- Reclosing the same candidate SHA/tree can represent a new governed closure only with changed evidence/disposition and a new ordinal; exact tuple retry remains idempotent. Test this distinction in Milestone B/C.
- Replacing Problem/delta bytes under a stable ID or substituting stale-base comparison evidence must fail digest/scope/target checks. Test same-ID changed blob and substituted comparison head in Milestones B/F.
- Selection must fail on missing, extra, duplicate, superseded, wrong-task, or ambiguous roots and must never choose a mutable “latest” record. Test complete 6-root input and each selection ambiguity in Milestones D/F.
- A post-selection repair or target movement must leave the old selection/matrix immutable and make G02 preflight stop without substituting evidence. Test in Milestones E/F.

---

## Repository File Map

Implementation paths below are prospective and may be adjusted only within a separately authorized milestone if repository inspection proves a concrete conflict. No such implementation paths are edited by this plan-writing task.

| Path | Future responsibility |
|---|---|
| `schemas/orchestration/g01-root-candidate-handoff.v1.schema.json` | Closed Draft 2020-12 handoff envelope and nested field shapes. |
| `schemas/orchestration/g01-root-selection-manifest.v1.schema.json` | Closed manifest with exactly six explicitly ordered root selections and pinned history/checkpoint identities. |
| `scripts/g01_root_candidate_handoff.py` | Canonical bytes/digests, ref resolution, history-chain validation, generation sequence/idempotency, stale-base and evidence checks, publication helper. |
| `scripts/g01_root_selection.py` | Validate complete six-root histories and construct/validate immutable selection manifest. |
| `scripts/create-g01-root-candidate-handoff.py` | Narrow publisher CLI; receives exact verified candidate/disposition/evidence inputs and refuses unpinned history or unsafe publication. |
| `scripts/create-g01-root-selection-manifest.py` | Narrow six-root selector CLI; requires six explicit records/checkpoints/ledger heads. |
| `scripts/create-remaining-work-convergence.py` | Existing G01 writer integration: consume manifest only and map selected handoffs into existing matrix-v1 candidate fields. |
| `scripts/verify-remaining-work-convergence.py` | Existing matrix verifier integration for manifest/handoff binding and source digests without changing matrix schema. |
| `scripts/preflight-remaining-work-launch.py` | Existing G02 preflight integration: verify selected handoffs, full histories/checkpoints, current approved target head, and no selected-record supersession before any mutation. |
| `tests/scripts/test_g01_root_candidate_handoff_schema.py` | Closed-schema positive/negative cases. |
| `tests/scripts/test_g01_root_selection_manifest_schema.py` | Closed selection-manifest structural cases. |
| `tests/scripts/test_g01_root_candidate_handoff.py` | Canonicalization, history, digest, publication, race, rollback, and stale-base tests. |
| `tests/scripts/test_g01_root_selection.py` | Exact six-root order, complete history, leaf uniqueness, checkpoint, and selection tests. |
| Existing convergence test modules under `tests/scripts/` | Regression and consumer tests for the unchanged matrix writer/verifier/G02 preflight. |
| `.orchestration/remaining-work/convergence/H3-G01/root-selection-manifest.json` | Runtime selection attempt input only after all six exact root closures exist; never a fabricated fixture in this plan. |
| `.orchestration/remaining-work/convergence/H3-G01/convergence-matrix.json` | Existing runtime G01 output only after selection and all required matrix evidence validate. |
| `.orchestration/goals/<authorized-goal-id>/publication-checkpoints/<root-task-id>/<ordinal>.json` | Append-only parent-controller durability checkpoint outside the mutable root branch; exact path is frozen by Milestone C before implementation. |

Shared integration files (`create-remaining-work-convergence.py`, `verify-remaining-work-convergence.py`, and `preflight-remaining-work-launch.py`) have one serial owner at the milestones that touch them. Schema, core validator, and selection modules/tests have disjoint owners. Do not have concurrent writers on shared interfaces.

## Canonical Serialization and Digest Rules

Both artifact kinds are UTF-8 JSON with recursively sorted object keys, compact separators `(',', ':')`, no trailing newline, and rejection of NaN/Infinity. The verifier rejects noncanonical source bytes even when JSON parses. Every set-like array has its schema-defined stable key order and rejects duplicates. A handoff digest is SHA-256 over its complete canonical bytes. A selection-manifest digest follows the same rule. A source-byte ref always gives an immutable Git object/artifact locator, source identity/revision, and lowercase SHA-256 of the exact referenced bytes. The matrix retains its existing canonicalization and `matrix_digest` rule; its candidate `evidence_refs` include the selected manifest and handoff blobs.

## Generation and History Model

For root task `R`, generation `n` is exactly `g01-root-generation/R/NNNNNNNN`, with positive 1-based ordinal `n`. The authoritative history is the complete handoff ledger at the explicitly pinned root-ledger-head commit, validated from its first record through each `prior_ledger_head_sha`/`supersedes` link. The parent controller's append-only checkpoint independently pins the latest accepted resulting handoff commit, generation ID, candidate SHA/tree, and resulting root-ledger head, outside that mutable root branch. Before allocation, the publisher must prove that checkpoint matches the supplied prior record/head (or the pinned empty-history checkpoint for generation 1), that the prior handoff is in candidate ancestry, and that the designated local candidate tip is the exact candidate being closed. Publication is serialized per root. The complete history must establish the next ordinal; missing, truncated, replaced, behind, diverged, or checkpoint-disagreeing history blocks. Exact idempotency tuple: `(task_id, candidate_sha, tree_sha, base_sha, disposition_ref, closure_evidence_set_digest)`. An identical accepted tuple returns its prior handoff; a new closure/evidence/disposition gets the next ordinal and names the prior closure in immutable `supersedes` evidence. Candidate SHA equality alone never collapses two closure events.

## Immutable Publication Model

Publication proceeds only after candidate identity, changed paths, contracts, review state, stale-base result, complete Problem/delta inventory, terminal receipt, and controller disposition validate. The serialized publisher takes an exclusive per-root lock at `<git-common-dir>/g01-handoff-locks/<TASK_ID>.lock`, created atomically with exclusive directory creation so worktrees sharing one Git common directory cannot allocate the same ordinal concurrently. The lock record names the run/lane, expected prior ledger head, idempotency tuple digest, and creation time. Do not auto-delete a lock based on age; an abandoned lock requires an explicit controller recovery disposition after process/owner state is checked. Across separate clones, the expected prior remote tip plus Git's non-force fast-forward update is the compare-and-swap boundary: only one competing child can publish, and a rejected push must refetch and reconcile rather than retrying with a new ordinal.

While holding the lock, resolve the approved integration target and record its exact observed head; re-resolve it immediately before publication and restart closure verification if it moved. Commit the handoff as an append-only artifact without modifying candidate files or changing the candidate SHA/tree. Before publication, fetch the designated root remote when that branch's authority permits it and require the exact expected prior head and fast-forward-safe ancestry relation. When push authority exists, push non-force and fetch-verify the exact resulting ledger tip. Without push authority, report local-only durability and require the independent controller checkpoint; never claim remote durability. The parent controller writes the checkpoint only after accepting the exact publication commit.

Crash recovery is explicit: after acquiring the lock, first compare the current ledger to the last controller checkpoint. If exactly one new handoff exists and its canonical bytes recompute to the pending idempotency tuple, it links to the checkpoint's exact prior head, all source evidence and candidate/target checks still validate, and the remote tip is consistent with the permitted durability mode, recovery may append the missing checkpoint for that exact already-published commit and return its existing generation ID. It must not create another handoff or advance the ordinal first. If any condition differs, multiple successors exist, or the tuple cannot be proven, leave both artifacts untouched, release only the current lock, record a blocker, and require controller disposition. Concurrent conflicting publishers fail closed; they do not rewrite a record or race the ordinal.

## Stale-Base Model

The handoff stores the approved integration-target identity, `base_sha`, `compared_integration_head_sha`, comparison procedure/result, and immutable evidence ref/digest. `CURRENT` iff the two full commit IDs are exactly equal; all other cases are `STALE`, including ancestor/descendant and divergent relations. A root closure must re-resolve the named target at the publication boundary; movement invalidates that in-progress comparison and requires re-verification. Matrix generation copies this historical status/head exactly. G02 preflight resolves the same approved target identity again and blocks mutation if its current exact head no longer matches the selected candidate base or if the selected handoff is superseded; it never updates the selected manifest in place.

## Problem/Delta and Contract-Snapshot Model

Problem and delta entries are sorted unique stable IDs paired with immutable typed locators and SHA-256 of exact bytes; validator reads those bytes and confirms embedded identity, root/generation scope, and digest. A separate complete inventory names all entries and proves an empty list when empty. Same stable ID with different bytes requires a new immutable ref/digest plus a superseding handoff. `consumed_contracts` and `produced_contracts` are sorted unique `(contract_id, fingerprint)` arrays equal to dedicated immutable snapshots. Consumed snapshots bind launch/terminal inputs; produced snapshots bind the exact candidate tree. Empty sets require immutable explicit-empty snapshots. Matrix writer copies these normalized arrays and Problem/delta refs byte-for-byte from selected handoff records; it does not consult current Atlas or registry state to refresh them.

## Selection Manifest and Writer/Verifier Impact

The manifest has a closed envelope and exactly six selections in Frozen Core order. Every selection names `task_id`, immutable handoff blob locator/digest, exact root-ledger-head SHA, immutable checkpoint locator/digest, and repository/artifact revision. The selector enumerates every handoff in each pinned history, validates complete ordinal/prior-head/checkpoint continuity and the `supersedes` graph, and requires exactly one unsuperseded leaf per root. It rejects unknown/duplicate/missing/extra roots, task mismatch, incomplete history, checkpoint mismatch, duplicate IDs, non-common target identity, invalid stale-base evidence, review mismatch, or any digest failure. The committed manifest is the matrix attempt snapshot boundary. G01 receives the manifest as its only candidate source; it maps the six explicit selections to current matrix-v1 fields and records the manifest plus six direct handoff blobs in matrix `evidence_refs`. No `convergence-matrix.v1` schema/property or generic receipt/Atlas change is allowed. G01 verifier checks mapping and exact referenced bytes. G02 preflight checks all pinned evidence plus current target freshness and whether any selected leaf has since been superseded; on change it stops and requires a new selection/matrix attempt, never silently selecting a replacement.

## Migration and Compatibility

This is additive and does not rewrite historical receipts, Atlas values, root ledgers, task packets, or convergence matrix v1. No valid six-root selection or matrix can be produced until all six exact root closures exist and each has a valid handoff and complete pinned history. A missing root cannot be omitted or represented by a placeholder, synthetic “empty” closure, partial selection, or accepted matrix. Roots with no exact verified closure therefore block selection. First publication for a root requires a pinned empty-history snapshot and ordinal 1. Existing partial evidence for a root is input evidence only and cannot be promoted into a handoff until every closure field is verified and controller disposition is explicit. Existing matrix consumers continue to receive the same v1 shape. New G01 writer/verifier must reject legacy candidate inputs lacking an explicit selection manifest; compatibility is via preserving old artifacts and making the new path additive, not by inferring handoffs from old receipt/Atlas/branch data.

---

## Milestones and Authorization Gates

Each milestone is a separate future authorization boundary. A milestone may not start solely because this plan lists it. The main agent must assign an exact base SHA, run/lane identity, immutable contract fingerprint, exclusive write domains, model/reasoning (Codex Luna medium), verification command, and durable state path before execution. Root completion records a candidate handoff only after the corresponding authorized root closure exists; this plan itself creates none.

### Milestone A — Closed Schemas and Structural Unit Tests

**Separate authorization required.**

**Write domain:** create the two schema files and their two schema test modules only. No scripts, existing writer/verifier, root evidence, manifest instance, Atlas, matrix, or product files.

Define every top-level and nested property from the approved proposal with `additionalProperties: false`; constants for schema version and artifact kind; typed Git IDs/digests; exact root enum/order constraints; explicit nullability only where design permits (first-generation prior head/checkpoint); typed immutable refs; closed stale-base/review/action statuses; and `supersedes`/history fields. Tests use fully synthetic schema-valid values, never pretend they are real root evidence. Verify unknown keys, missing keys, invalid constants, root IDs/order cardinality, malformed locators/digests, illegal nulls, duplicate IDs, and wrong field types are rejected. Run both focused pytest modules and JSON Schema meta-validation.

**Dependency:** none; freeze field names before Milestone B.

### Milestone B — Canonical Serialization and Per-Root History Validator

**Separate authorization required.**

**Write domain:** `scripts/g01_root_candidate_handoff.py` core serialization/ref/history validation plus `tests/scripts/test_g01_root_candidate_handoff.py`. Do not implement publication CLI or modify shared consumers.

Implement canonical byte serialization/digest calculation; typed immutable object ref resolution; candidate commit/tree/base/path checks; contract snapshot equality; review binding; stale-base exact-equality calculation; Problem/delta ID/scope/digest/inventory checks; complete ledger enumeration; prior-head and supersession graph validation; ordinal sequence/no reuse; append-only controller checkpoint validation; and exact-tuple idempotency. Use temporary Git repositories and synthetic blobs/commits to test success/failure. Include parallel-race simulation at the state-lock boundary, rollback/ref replacement, same-SHA same-evidence retry, same-SHA changed-evidence reclosure, Problem/delta substitution, stale-base substitution, and missing/truncated checkpoint/history. A path/ref that cannot resolve fails closed.

**Dependency:** Milestone A schema interface frozen.

### Milestone C — Root-Handoff Publication Helper

**Separate authorization required.**

**Write domain:** publisher-specific functions/CLI and tests only; avoid schema/core edits unless the milestone is explicitly amended.

Accept exact verified closure inputs and serialized per-root ledger ownership; validate the complete pinned history and expected controller checkpoint; assign or reuse ordinal per the exact idempotency tuple; create one immutable canonical handoff; commit it as an append-only artifact while preserving candidate SHA/tree; re-resolve target immediately before publication; check local and designated remote ancestry; non-force fast-forward publish only when assigned-branch push authority exists; fetch-verify remote tip when pushed; then append controller checkpoint outside root branch. Tests exercise competing publishers, identical retry, different disposition race, remote advancement, branch rollback/replacement, unsafe push refusal, local-only durability labeling, and crash windows before/after record/checkpoint. Never write any of the six handoff artifacts in this implementation milestone unless that exact root's closure exists under its own authorization.

**Dependency:** Milestone B accepted.

### Milestone D — Six-Root Selection Manifest and Validator

**Separate authorization required.**

**Write domain:** selection schema test refinement, `scripts/g01_root_selection.py`, selection CLI, and `tests/scripts/test_g01_root_selection.py`; no matrix writer or G02 edits.

Require exactly six explicit entries in Frozen Core order, each with exact handoff locator/digest, ledger head, checkpoint locator/digest, and artifact revision. Validate the entire six-root snapshot, all histories and checkpoint continuity, one unsuperseded leaf per root, global generation-ID uniqueness, common approved target identity, and evidence digests. CLI requires six explicit selections; disallow globbing, branch names as history boundaries, “latest” flags, and mutable Atlas discovery as authority. Synthetic fixtures prove behavior but are marked fixtures and never serialized to runtime output paths. Test each missing/extra/duplicate/wrong-root/superseded/ambiguous/checkpoint mismatch case and post-selection later history advancement.

**Dependency:** Milestones A–C accepted.

### Milestone E — G01 Writer/Verifier and Task8/G02 Preflight Integration

**Separate authorization required.**

**Write domain:** serial edits to existing convergence matrix writer/verifier and Task8/G02 preflight, plus their existing test modules. No changes to the matrix schema, generic terminal receipt, Atlas, Frozen Cores, product roots, or six root task definitions.

Change G01 writer API to accept one committed selection manifest and resolve candidate rows only through its six explicit handoffs. Map generation ID, SHA/tree/base, changed paths, contract snapshots, review state, stale-base/head, Problems/deltas, owner/action, and immutable evidence refs into the unchanged v1 matrix fields. Matrix verifier proves each mapped field matches exact selected handoff bytes and validates manifest/handoff digests. Preserve Task8 G02 preflight authority: before any mutation, validate matrix+manifest+all six pinned ledgers/checkpoints/supporting refs, re-resolve the approved target, and detect post-selection supersession. Stop on movement/supersession, never replace a selected root, and preserve existing Task8 checks. Do not run any product integration.

**Dependency:** Milestone D accepted; writer and preflight shared files edited serially by one designated integrator.

### Milestone F — Adversarial Tests

**Separate authorization required.**

**Write domain:** adversarial tests/fixtures only, in tests and fixture paths explicitly assigned; do not edit implementation or real evidence. Any newly discovered required behavior change returns to a separately authorized repair milestone.

Prove fail-closed cases for generation race, controller checkpoint rollback, remote branch replacement, ordinal reuse, same-SHA reclosure/idempotency, Problem/delta substitution, stale-base head substitution or movement, contract snapshot substitution, feature-review mismatch, handoff supersession, incomplete/mixed six-root histories, manifest substitution, manifest/matrix digest mismatch, and G02 attempt to silently choose a newer leaf. Preserve positive tests for explicit pending review and honest stale matrix analysis where the approved G01 contract allows it. Run focused adversarial tests and existing convergence/Task8 regression modules.

**Dependency:** Milestone E accepted.

### Milestone G — Exact Task10 Rerun

**Separate authorization required.**

**Write domain:** read-only verification and an authorized compact receipt path only. No source/schema/test edits during this milestone; failures route to a separately authorized bounded repair milestone, after which Task10 restarts against the new exact head.

Run the following from the repository root, retaining each exit code and full output. Extend only the named convergence test command with the new handoff/selection test modules and preserve all existing Task 10 inputs:

1. `pytest -q tests/scripts/test_convergence_matrix_schema.py tests/scripts/test_remaining_work_convergence_canonical.py tests/scripts/test_remaining_work_convergence_git.py tests/scripts/test_remaining_work_convergence.py tests/scripts/test_remaining_work_convergence_pairs.py tests/scripts/test_create_remaining_work_convergence.py tests/scripts/test_verify_remaining_work_convergence_cli.py tests/scripts/test_remaining_work_convergence_consumer.py tests/scripts/test_preflight_remaining_work_launch.py tests/scripts/test_g01_root_candidate_handoff_schema.py tests/scripts/test_g01_root_selection_manifest_schema.py tests/scripts/test_g01_root_candidate_handoff.py tests/scripts/test_g01_root_selection.py`
2. `python -m compileall -q scripts/remaining_work_convergence_canonical.py scripts/remaining_work_convergence_git.py scripts/remaining_work_convergence_evidence.py scripts/remaining_work_convergence.py scripts/remaining_work_convergence_pairs.py scripts/remaining_work_convergence_consumer.py scripts/verify-remaining-work-convergence.py scripts/create-remaining-work-convergence.py scripts/preflight-remaining-work-launch.py scripts/g01_root_candidate_handoff.py scripts/g01_root_selection.py scripts/create-g01-root-candidate-handoff.py scripts/create-g01-root-selection-manifest.py`
3. `python3 scripts/verify-remaining-work-atlas.py --require-prompt-metadata`; require `ATLAS-VERIFY status=PASS`.
4. Run `git diff --check`, then `bash scripts/verify-workspace.sh`; capture the verifier’s tracked-file high-confidence secret-scan result as the required secret audit. Require the secret-scan result to pass and record any separate baseline verifier failures without changing unrelated files.
5. Inspect `git diff --name-status <authorized-base-sha>...HEAD` and verify there are no writes to `schemas/orchestration/convergence-matrix.v1.schema.json`, generic receipt templates, Atlas data/schemas, Frozen Cores, product roots, root evidence paths, credentials, caches, or generated media. Also verify no root handoff or runtime selection exists unless all six exact closures are evidenced.
6. Re-run the applicable Task8/G02 preflight regression tests from step 1 and explicitly verify target movement and post-selection supersession refuse before mutation.
7. Request independent code review of the concrete implementation candidate and record its exact candidate SHA, findings, and disposition; review does not authorize integration.

Finally, assert `convergence-matrix.v1` is unchanged, no product integration occurred, and no nonexistent root was represented. Record every command, exit code, base/head/tree, changed paths, open Problems, review disposition, and push status. If committed Atlas inputs are absent on the authorized implementation base, record the exact verifier result and the governing baseline evidence; do not patch Atlas to make this check pass.

**Dependency:** Milestones A–F accepted and all six exact root closures/selection prerequisites actually exist if a real matrix run is in scope. If roots are still absent, run only implementation verification; do not manufacture a matrix or handoff.

## Dependency Order

`A → B → C → D → E → F → G`

Within A, schemas and independent structural tests may be developed concurrently under exclusive paths. Within B, pure canonicalization and separate temporary-repository validators may be sharded only after APIs are frozen. C publication is serialized per root and has one writer per root ledger. D has one manifest writer. E is serial for shared writer/verifier/preflight files. F tests may be independent after interfaces freeze. G is serial read-only verification. There is no concurrency quota; do not overlap writers or invent root work.

## Independent Plan Review Request

The independent reviewer must review this plan as a plan, read-only, against the approved design at the exact Design HEAD. Challenge at minimum: generation race; rollback/branch replacement; ordinal reuse; same-SHA reclosure/idempotency; Problem/delta substitution; stale-base substitution/movement; six-root selection ambiguity; matrix-v1 and Task8/G02 compatibility; migration for nonexistent roots; and scope/authorization/write-domain boundaries. Return only findings with severity, exact plan heading/line, concrete failure scenario, required plan correction, and an overall `APPROVE` or `NEEDS_CHANGES`. Do not edit the plan or any implementation/evidence artifact. Record reviewer identity/model, plan digest, review time, findings, disposition, and parent response in the run review record.
