# F Targeted Re-Review — R3

## Scope and frozen inputs

This is the targeted re-review of the bounded F correction only.

- Original F head: `73a65c5f3390ea39d8e0ce069f81f04d6a5d3978`
- Original R3 review head: `215556ae550272707243ea2f6954240a3d7858d8`
- Corrected F head: `0778c99c39a0ed65d039c659378a0b454b90e623`
- Coordinator targeted-review freeze: `planning/chatgpt-first-remaining-work-v1@7f1e086ece1be7960a25f078eb0cb8b071504f63`
- Canonical main verified unchanged: `12e3b199591511f46c9e885008ad69237f462fb7`

The correction delta is exactly one commit ahead of original F and changes only nine files under the F synthesis run directory:

- codex-residual-goal-queue.md
- contradictions.md
- node-register.json
- owner-decision-queue.md
- owner-summary.md
- proposed-integration-order.md
- r3-bounded-correction.md
- remaining-work-dag.md
- six-cycle-review.md

No product/runtime code, Gate implementation, provider execution, media work, A–E lane artifact, or canonical-main file is changed by the correction.

## Targeted disposition

`F_FINAL_VERDICT = PASS_WITH_FINDINGS`

Blocking findings: **NONE**.

The four original blockers are closed. The original non-blocking R3-N01 is materially incorporated in the measurement/executor routing surfaces, but one stale downstream wording remains, so its disposition is `PARTIALLY_INCORPORATED`.

## R3-B01 — CLOSED

The corrected graph contains `G0-O01B-IMPLEMENTATION-AUTH` with:

- primary executor: `OWNER_REQUIRED`;
- dependency: `G0-O01-PLAN-APPROVAL`;
- semantics: explicit authorization for the exact approved bounded implementation plan;
- explicit exclusions for runtime policy, live Stage-B probe, model/download exceptions, Gate promotion, and production/export.

`G0-P01-PORTABLE-IMPLEMENTATION` depends on `G0-O01B-IMPLEMENTATION-AUTH`.

`G0-M01-MAC-PREFLIGHT`, which contains the implementation-turn signed-build/codesign identity work, depends on both `G0-P01` and `G0-O01B`. The owner-decision queue also records plan approval and implementation authorization as two distinct decisions even if taken in one future owner interaction.

No implementation/build-sign path identified in the corrected node register bypasses the explicit implementation authorization.

## R3-B02 — CLOSED

`G0-M01-MAC-PREFLIGHT` is now a safe pre-runtime node. Its task is limited to read-only/local prerequisite facts and authorized signed-build/codesign identity. It explicitly says:

`Do not perform governed Stage-B/App-Sandbox denial attempts.`

Its expected evidence preserves Stage-B/App-Sandbox denial as `NOT_OBSERVED`.

Actual governed runtime observations are moved into `G0-M02-LIVE-PROBE`, including:

- App-Sandbox filesystem denial;
- App-Sandbox socket/network denial;
- Stage-B attempt behavior;
- live signed probe evidence.

`G0-M02` has machine dependencies on:

- `G0-M01-MAC-PREFLIGHT`;
- `G0-O02-RUNTIME-POLICY`;
- `G0-O03-LIVE-PROBE-AUTH`.

Therefore the graph structurally prevents the original pre-policy/pre-live-auth runtime-observation bypass.

## R3-B03 — CLOSED

### Provider routing

The old unconditional `G1-P01-PROVIDER-ARM = CHATGPT_PORTABLE_EXECUTABLE` node is absent.

`G1-N02A-PROVIDER-ROUTING` is:

- `CHATGPT_NATIVE`;
- downstream of `G1-O02-EXEC-AUTH`, which is itself downstream of exact preregistration;
- no-call routing/capability inspection only;
- prohibited from inventing a fifth executor class;
- prohibited from defaulting provider execution to Codex;
- explicit that required provider execution remains parked when no authorized provider-capable executor exists.

### Arm completeness

`G1-N02B-ARM-CLOSURE` is machine-readable and fail-closed.

Its completion rule is:

`EVERY_ARM_NAMED_BY_FROZEN_PREREGISTRATION_HAS_EXACTLY_ONE_VALID_TERMINAL_STATE`

Valid terminal states are either:

1. sealed required output artifacts; or
2. a preregistered permitted terminal failure/omission/coverage outcome.

The provider rule explicitly allows local-only preregistration without provider execution and leaves closure blocked when a provider arm is required but no authorized executor exists.

`G1-P02-DETERMINISTIC-VERIFY` depends on `G1-N02B-ARM-CLOSURE`.

`G1-N03-EVIDENCE-PACKAGE` also depends on the same closure.

No required arm can structurally disappear before comparison or packaging.

## R3-B04 — CLOSED

`G2-N03B-ADMISSION-CLOSURE` is a machine-readable fail-closed conditional closure.

### NO_FIX_REQUIRED

Completion is allowed only with exact evidence for:

- assessed frozen protocol identity;
- assessed candidate identity;
- explicit no-fix-required assessment.

### BOUNDED_FIX_REQUIRED_AND_VERIFIED

Completion is allowed only with the `G2-P01-ADMISSION-FIX` node plus exact evidence for:

- fix authorization;
- fix candidate identity;
- TDD verification;
- independent review.

### ARCHITECTURE_WIDENING_REQUIRED

`completion_allowed = false`.

The closure records the blocking follow-up requirements:

- approved architecture/design;
- implementation plan;
- explicit implementation authorization;
- implementation;
- verification/review;
- reassessment against the new exact candidate.

Architecture approval alone cannot make admission measurement-eligible.

`G2-M01-REAL-MEASUREMENTS` depends on `G2-N03B-ADMISSION-CLOSURE`, not merely `G2-N03-ADMISSION-ASSESS`.

Therefore real Gate-2 measurement cannot structurally bypass unresolved bounded repair or architecture widening.

## R3-N01 — PARTIALLY INCORPORATED

The load-bearing correction is present and internally safe:

- `G2-M01-REAL-MEASUREMENTS` is defined against the exact frozen runtime/workload/sandbox environment;
- its `CODEX_MAC_LOCAL_REQUIRED` classification is explicitly conditional on the frozen executable study selecting the owner's Mac/local environment;
- its reconsideration rule says a different exact accepted environment must be rerouted through the existing executor-class system;
- runtime identity, workload binding, measurement units, sandbox identity, and provenance remain explicit invariants;
- the Codex residual queue, owner summary, proposed integration order, and CTR-06 all carry the same conditional Mac routing.

One stale downstream phrase remains in both `node-register.json` and the generated DAG table:

`G2-P02-DISPOSITION-REPLAY.task = "Deterministically replay classification/verifier logic over the frozen Mac-measured artifacts ..."`

Because `G2-P02` is `CHATGPT_PORTABLE_EXECUTABLE` and depends on `G2-M01`, this wording does not open an unsafe executor path or weaken measurement identity. It is nevertheless inconsistent with the corrected premise that G2-M01 may originate from another exact accepted environment.

Smallest remaining correction, if desired before later integration:

replace `frozen Mac-measured artifacts` with `frozen measured artifacts from the exact accepted environment` in the G2-P02 task and its DAG rendering.

This is non-blocking for owner graph review.

## Independent node-register validation

Validator input:

`docs/agent-runs/run-20260922-chatgpt-f-synthesis-v1/node-register.json@0778c99c39a0ed65d039c659378a0b454b90e623`

Blob SHA:

`0b0779da408ad3c6ba9596cb2a6338109cca5192`

Method:

1. parse exact JSON bytes;
2. enumerate IDs and detect duplicates;
3. verify every registered dependency resolves;
4. build directed graph and use Kahn topological elimination for cycle detection;
5. validate executor class and status vocabularies;
6. verify every READY node's registered dependencies are COMPLETE;
7. scan COMPLETE nodes for false runtime-observation claims;
8. validate conditional-closure `required_node_ids`;
9. independently evaluate INV-01..INV-07 against exact node fields.

Results:

- JSON parse: PASS
- node count: 60
- duplicate IDs: 0
- unresolved dependency IDs: 0
- dependency cycles: 0
- unapproved executor classes: 0
- invalid status values: 0
- READY nodes with unresolved registered prerequisites: 0
- COMPLETE nodes falsely claiming runtime execution/measurement: 0
- conditional-closure required-node references: all resolve

Semantic invariants:

- INV-01 Gate-0 implementation requires explicit implementation authorization: PASS
- INV-02 Stage-B/App-Sandbox runtime observation requires runtime policy + live authorization: PASS
- INV-03 Gate-1 deterministic comparison requires all-arms closure: PASS
- INV-04 Gate-1 evidence packaging consumes the same closure: PASS
- INV-05 Gate-2 real measurement requires measurement-valid admission closure: PASS
- INV-06 architecture-widening mode is non-completing/blocking: PASS
- INV-07 owner graph approval depends on this targeted re-review: PASS

Because the stale G2-P02 artifact-origin phrase remains inside the machine-readable register, overall `NODE_REGISTER_VALIDATION = PASS_WITH_FINDINGS`, not plain PASS. The finding does not affect any dependency or authority invariant.

## Corrected critical path

The corrected path is authority-correct:

original R3 review
→ this targeted re-review
→ owner portfolio-graph approval
→ Gate-0 authoritative plan revision
→ clean plan review
→ owner plan approval
→ explicit implementation authorization
→ portable/static implementation
→ safe Mac preflight and Generation-B runtime-policy preparation where dependency-safe
→ explicit live authorization after both prerequisites are valid
→ actual governed Stage-B/App-Sandbox runtime observations
→ terminal Gate-0 reconciliation
→ Gate-1 upstream provenance.

The graph does not impose unnecessary serialization between safe preflight and runtime-policy preparation, but actual runtime observation remains strictly downstream of both runtime policy and live authorization.

`CRITICAL_PATH_VALIDATION = PASS`.

## Executor partition

Gate-0 and Gate-1 executor partition defects are closed.

Gate-2's measurement executor qualification is also corrected at the load-bearing measurement node and in the Codex routing queue. The only residual is the stale G2-P02 "Mac-measured artifacts" wording described under R3-N01.

`EXECUTOR_PARTITION_VALIDATION = PASS_WITH_FINDINGS`.

## Regression/scope check

No targeted correction reopened the accepted prior conclusions:

- CTR-02 remains unresolved bookkeeping-only with unchanged substantive dependency;
- Gate-specific FVS interpretations remain scoped;
- B/E historical supersession remains intact;
- Gate-3 `container.py` provenance nuance remains intact;
- stale workspace verifier remains a false-red/fail-closed-guard finding;
- Linux n9.0.2 remains distinct from exact 9.0.1/Homebrew/macOS evidence;
- Gate 1 still requires a terminal validity-bearing Gate-0 receipt, not Gate-0 promotion;
- NW-G0-PLAN remains the immediate technical critical-path Goal after graph approval;
- NW-X-PORTABILITY remains bounded/test-only;
- Gate-3 remains one reopening decision for the residual epoch;
- path-selective integration plus later state reconciliation remains proposed;
- no A–E lane was reopened.

No new material contradiction was introduced by the correction.

## Compact six-cycle targeted check

1. **Factual accuracy — PASS.** Exact corrected head, exact one-commit delta, coordinator freeze, review branch and canonical main were independently checked.
2. **Consistency — PASS_WITH_FINDINGS.** Load-bearing DAG/JSON/owner/Codex/summary semantics agree; one downstream G2-P02 artifact-origin phrase remains Mac-specific.
3. **Contract integrity — PASS.** Gate-0 implementation/runtime boundaries and Gate-2 admission closure are fail-closed.
4. **Experimental validity — PASS.** Gate-1 comparison and Gate-2 real measurement cannot structurally bypass required evidence branches.
5. **Provenance/safety — PASS.** Original F/R3 heads are preserved; no runtime/provider evidence was upgraded from NOT_OBSERVED.
6. **Handoff readiness — PASS_WITH_FINDINGS.** The graph is safe to present to the owner for approval/revision; the residual N01 wording should be normalized before or during later controlled synthesis integration.

## Final targeted disposition

```text
F_TARGETED_REREVIEW_STATUS=READY
REVIEWER=R3

R3_B01=CLOSED
R3_B02=CLOSED
R3_B03=CLOSED
R3_B04=CLOSED
R3_N01=PARTIALLY_INCORPORATED

NODE_REGISTER_VALIDATION=PASS_WITH_FINDINGS
CRITICAL_PATH_VALIDATION=PASS
EXECUTOR_PARTITION_VALIDATION=PASS_WITH_FINDINGS

F_FINAL_VERDICT=PASS_WITH_FINDINGS

BLOCKING_FINDINGS=NONE
NONBLOCKING_FINDINGS=R3-N01

F_OWNER_REVIEW_READY=YES
```
