# VIP V2 Two-Stage Migration Entry Gate Design

**Status:** `PROPOSED_FOR_OWNER_REVIEW — NOT APPROVED — NOT AUTHORIZED_FOR_EXECUTION`
**Authority snapshot:** canonical `main` / GitHub `main` / `origin/main` at `bf605b9b9008c634607cedf2e42d7fb8f54aa9d1`
**Run:** `run-20261011-vip-v2-two-stage-entry-gate-design`
**Purpose:** propose a narrow preparatory-code entry contract without activating it.

## 1. Intent and binding constraints

The owner authorized preparation of this design for review. This document is a proposal only. It does not amend any current authority, clear the blocked receipt, authorize Task 1, or authorize implementation, model or media activity. The current PR #72 decision remains `TASK1_MODEL_FREE_ENTRY_BLOCKED`; its independent review correctly concludes that the accepted plan and launch packet prohibit Task 1 source edits while the blocked receipt controls.

Preserve these current dispositions without reinterpretation: Task 0 `NO_GO_BLOCKED`; V2 Bootstrap `BLOCKED`; H3-C05 `UPHOLD_UNAUTHORIZED`; F07 `PASS_CURRENT_RUNTIME_RECEIPT_ONLY`; tokenizer semantic correctness `NOT_OBSERVED`. Do not rewrite the historical blocked refresh receipt or relabel it PASS. Preserve all 56 checklist condition IDs and meanings, its A–G/Go-No-Go structure, and all 13 refresh protocol steps.

## 2. Approaches considered

| Option | Shape | Benefit | Cost / risk | Disposition |
|---|---|---|---|---|
| A. Retain one hard implementation gate | No code starts until all applicable Task 0/full migration readiness passes. | Least authority complexity; directly follows current hard gate. | Keeps model-independent profile-contract work coupled to unresolved runtime/model/media readiness. | Safe fallback if a subordinate exception is not adopted. |
| B. Add a narrowly scoped preparatory entry gate | Define a separate, owner-approved Task 1 preparation entry while retaining the unchanged full migration gate. | Lets only the already planned model-free contract work proceed after fresh scoped assessment and explicit authorization. | Requires explicit amendments to the accepted plan and subordinate migration authority, strong scope enforcement, and independent review. | **Recommended**, conditional on owner approval of amendments and exact later execution authorization. |
| C. Separate synthetic prototype | Build a detached prototype outside accepted Task 1. | Avoids altering migration entry language. | Duplicates the contract and risks creating a second, weakly governed implementation that cannot be accepted as Task 1. | Reject; does not satisfy the requested plan-bounded work as cleanly. |

Option B is recommended because the ADR-0002 review finds a governance boundary, not a strategic architecture conflict: the ADR fixes the post-V1 sequence and model/benchmark direction but does not prescribe that profile validation must wait for model acquisition or runtime execution. Gate A must remain a subordinate preparatory activity after V1 completion, not start or promote the V2 migration. If the owner interprets ADR-0002's “migration shall begin after” language to include this preparatory Task 1, then ADR-level approval/amendment is required before adopting subordinate amendments; no subordinate wording can silently override that interpretation.

## 3. Two decisions and two gates

### Gate A — scoped model-free preparatory code

The only proposed eligible work is Task 1, “Closed, validated three-profile semantic-space contract,” from the accepted plan provenance blob `78127a9199a912531d5b2240eed66e93814d83f3` (planning approval only). Allowed operations, after both contract adoption and a separate explicit owner authorization, are limited to:

- a frozen `ModelProfile` type and closed validation logic;
- deterministic profile-to-existing-`SemanticSpace` mapping;
- synthetic model identity fixtures with complete immutable identity fields;
- model-free RED/GREEN/REFACTOR tests;
- V1 persisted identity preservation regression;
- independent feature review and bounded verification.

Only the Task 1 files and operations listed in the accepted plan are in scope: create `experiments/persistent_local_index/model_profile.py`; modify `experiments/persistent_local_index/model_space.py` only as needed for V2 compatibility while preserving V1 persisted identity semantics; add `experiments/persistent_local_index/tests/test_model_profile.py`; and use existing `test_model_space.py` for regression. The expected Task 1 interface and test cases remain those in the accepted plan. No other plan task or source path inherits Gate A authority.

Gate A requires: (1) adoption of the owner-approved subordinate amendments (or an ADR amendment if owner interpretation requires it); (2) a new current, exact-main, independently reviewed `TASK1_PREPARATORY_ENTRY_APPROVED` decision after complete A–D assessment and explicit E–G applicability; and (3) a distinct owner authorization naming this exact decision, task, files, operations, execution method, branch/base, and expiry/supersession rule. A readiness decision alone never grants execution permission.

### Gate B — full migration and runtime execution

Gate B is the existing Task 0/full migration gate. All current Task 0 requirements and applicable A–G checks remain binding for runtime migration. Model/checkpoint acquisition, processor acquisition, model load, MPS inference, archive or video input, providers/cloud/egress, indexing, benchmarks, Gate promotion, and production integration each remain separately governed by their existing exact authorization requirements. Gate A conveys no Gate B permission and does not reduce a Gate B predicate.

## 4. Authority precedence and adoption boundary

Proposed precedence after adoption: (1) repository and architecture authority, including ADR-0002; (2) an expressly owner-approved subordinate amendment limited to the Task 1 preparatory exception; (3) unchanged full-migration/Task 0 requirements for Gate B; (4) the accepted implementation plan as amended; (5) a current independently reviewed task-specific readiness decision; (6) exact owner task-start authorization. Lower layers cannot waive higher restrictions. In conflict, fail closed.

The proposed amendments are limited to `01_AUTHORITY_SCOPE_AND_ACTIVATION.md`, `19_POST_COMPLETION_REFRESH_PROTOCOL.md`, `24_FUTURE_CODEX_LAUNCH_PACKET.md`, `26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md`, and the accepted implementation plan. Supporting exact replacement/addition text is in the run packet's `proposed-contract-redlines.md`; none is applied here. PR #72 and its blocked decision remain untouched historical/current evidence.

ADR-0002 itself need not be changed if the owner adopts Option B as subordinate preparation after verified V1 completion, expressly confirms it does not commence the ADR's V2 migration sequence, and accepts the amendment within that reading. If the owner considers even model-free Task 1 to be “beginning migration,” an ADR-level owner decision is a prerequisite; the proposed subordinate amendments would not suffice. This is a human authority interpretation, not something a reviewer or readiness evaluator can decide on the owner's behalf.

## 5. Machine-readable decision contract

The proposed decision values are:

- `TASK1_PREPARATORY_ENTRY_APPROVED`
- `TASK1_PREPARATORY_ENTRY_BLOCKED`
- `FULL_MIGRATION_NO_GO_BLOCKED`

They are contract values only, not current states. The current state remains the PR #72 blocked decision. The field contract, required provenance, complete A–D predicate inventory, E–G applicability/deferred boundaries, freshness rules, stop rules, and fail-closed acceptance cases are in `docs/agent-runs/run-20261011-vip-v2-two-stage-entry-gate-design/gate-decision-contract.json`.

An APPROVED value means only that the proposed Task 1 decision procedure is satisfied. Work still cannot start without the separately recorded owner authorization and task-start authorization. Missing, stale, inconsistent, unreviewed, or superseded evidence resolves to `TASK1_PREPARATORY_ENTRY_BLOCKED`; the independent full-migration decision remains `FULL_MIGRATION_NO_GO_BLOCKED` whenever Task 0 remains blocked.

## 6. Fail-closed acceptance behavior

| Case | Required result |
|---|---|
| Exact Task 1 synthetic-only scope, current approved assessment, exact owner authorization | Gate A may start only after independent review and a current task-start token bind the same SHA, scope and expiry. Gate B stays blocked. |
| No owner authorization | `TASK1_PREPARATORY_ENTRY_BLOCKED`; no edits or tests under migration authority. |
| Missing, mutable, unresolved, or inconsistent source/model identities | Reject profile; blocked decision if required fixture/provenance identity is incomplete. Never synthesize real checkpoint identity. |
| Attempt to acquire/load V2 checkpoint, processor, or model | Immediate STOP; outside Gate A; requires separate current authority under Gate B. |
| Request to access archive/video/media bytes | Immediate STOP; outside Gate A. |
| Task 2 or later under Task 1 authority | Reject; no inherited authority. |
| Unreviewed SemanticSpace persistence/schema/shared-contract change | STOP; mark decision superseded and require new design/review/authorization. |
| Stale branch, changed canonical main, changed relevant contract blob, or superseded evidence | STOP; decision cannot be reused; refresh and reassess from current authority. |
| Task 1 completion claim without fresh focused tests, V1 regression and independent review | Reject completion claim; no `PASS`/acceptance state. |
| Gate B request while Task 0 is blocked | `FULL_MIGRATION_NO_GO_BLOCKED`; deny runtime/model/media/index/benchmark/promotion operations. |

## 7. Freshness, stop, and completion rules

Bind every decision to exact canonical-main SHA; design and accepted-plan provenance; changed governing-document blob IDs; the 56-predicate contract identity; refresh receipt identity and its unchanged blocked outcome; current scope; reviewer identity/disposition; owner authorization reference; task base/head and expiry. A main advance does not automatically stale every decision, but any change to a consumed authority, plan, checklist, protocol, relevant implementation contract, or evidence source does. Require reassessment when in doubt.

Stop immediately on scope expansion, identity ambiguity, real artifact access, unreviewed shared-contract change, unexpected branch/base drift, changed test semantics, failed required tests, reviewer rejection, owner authorization expiry/revocation, or contradiction between authority surfaces. Preserve failure evidence, publish no PASS, and return to owner review as appropriate.

A Task 1 completion candidate requires fresh focused tests and existing model-space regression on the exact candidate; `git diff --check`; path/scope audit; independent review of the exact frozen candidate SHA; and a handoff stating Gate B remains blocked. This design does not run or authorize these implementation checks.

## 8. Non-goals and release boundary

No Task 1 implementation plan is created by this design. Do not invoke writing-plans or implementation before owner approval of this written proposal. This document and its PR, if opened, are for owner review only. Adoption of this document alone cannot activate Gate A. Do not modify PR #72, merge this branch, amend canonical main, or claim the new gate is active.

## 9. Open owner decisions

1. Approve, reject, or revise Option B and the exact subordinate amendments.
2. Confirm whether the ADR-0002 activation wording permits model-free Task 1 preparation after V1 completion, or require an ADR-level decision first.
3. If the design and amendments are approved, separately authorize the Task 1 implementation plan and method, then issue a distinct exact Task 1 owner authorization after a fresh reviewed readiness decision.

No answer is presumed by this proposal.
