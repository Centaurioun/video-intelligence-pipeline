# Lane f-human-tests — Task 4 human-decision contract/test matrix

## Preflight

- run_id: `run-20260921-real-source-fvs-implementation`
- packet/run-doc path: `docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/`
- lane_id: `f-human-tests`
- worktree: `/Users/yusuf/.codex/worktrees/real-fvs-f-human-tests/video-intelligence-pipeline`
- branch: `agent/run-20260921-real-source-fvs-implementation/f-human-tests`
- exact base SHA: `b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`
- effective executor: `gpt-5.6-luna/medium`
- write mode: `REVIEW_ONLY`; this memo is the only assigned write path
- real media/provider/model activity: `NO`; no dependency installation or test execution performed
- working tree at preflight: clean (`git status --short` empty)
- packet authority inspected at `1cd71d61038b3a80cde49241714a8b412c397d44`
- approved design inspected at `20e7630b67901783a299b6f0168b3ac494caa0f6`
- approved implementation plan inspected at `cc55653ecfe5130997c94561ecb352ea36200a7d`

The packet's durable run ledger is currently stored under the `...-integration-implementation`
directory name; this lane preserves that existing path and does not rename it.

## Existing editorial authority inspected

1. `src/gate3/editorial.py` is the canonical decision boundary. It admits
   `principal_kind` values `human` and `SYNTHETIC_HUMAN`, rejects model/tool
   principals, requires a non-empty rationale, and admits exactly `ACCEPT`,
   `REJECT`, and `MODIFY`. `DEFER` must remain invalid. `principal_ref` is not
   authority evidence: `principal_authority_evidence` is currently `None`, and
   `real_authority_eligible` is only a shape predicate (human, non-fixture,
   no fixture scope).
2. `src/gate3/plan.py` is a second, independent boundary. A REAL plan must pin
   a non-empty source revision, a binding-eligible refinement, its exact
   `evidence_digest`, and a decision on that refinement. A bare human decision
   cannot make a plan export eligible; `export_eligible` requires unavailable
   evidence-backed principal authority. Task 4 must not manufacture or attach
   `principal_authority_evidence`.
3. `src/vip_fvs/editorial_plan.py` is the existing synthetic bridge. It may be
   used as a compatibility reference only; Task 4 must not route through its
   plan-building functions or import Task 5 (`real_plan`) in either direction.
4. Existing adversarial coverage in
   `tests/vip_fvs/adversarial/test_editorial_authority.py` confirms that missing
   decisions and fixture-addressed/synthetic-human decisions cannot leak into a
   REAL plan. Task 4 extends this boundary to persisted, digest-bound human
   artifacts rather than weakening the synthetic tests.

## Task 4 contract

`HumanDecisionArtifact` is an immutable, separately persisted editorial
disposition over one sealed `ReviewBundle`. It is produced only by an explicit
human decision path; retrieval/model code never creates it. The implementation
may expose constructors/loaders/validators, but its public behavior must be
equivalent to the following contract:

| Contract surface | Required behavior | Fail-closed condition |
|---|---|---|
| Decision class | Closed enum exactly `ACCEPT`, `REJECT`, `MODIFY` | Any other value, including `DEFER`, rejected |
| Principal | `principal_kind=human`; stable non-empty human `principal_ref` | Model/tool principal, `SYNTHETIC_HUMAN`, fixture-prefixed principal, or missing principal rejected |
| Rationale | Non-empty, non-whitespace rationale; preserved verbatim after defined normalization | Empty/whitespace rationale rejected |
| Bundle binding | Store and validate ReviewBundle `record_digest` and `dependency_digest` | Missing, malformed, unresolved, or mismatched bundle digest rejected |
| Refinement binding | Store exact reviewed `refinement_id`, refinement evidence digest, source revision and source SHA | Any changed/missing refinement, evidence, source revision, or source digest rejected |
| Plan target | Store positive integer `target_plan_revision` | Missing, non-integer/bool, or non-positive revision rejected |
| ACCEPT disposition | Persist `disposition=ACCEPTED_FOR_PLAN`, `plan_action=BUILD_REAL_PLAN` | Must not build/import/call Task 5; only emits a validated disposition |
| REJECT disposition | Persist `disposition=REJECTED`, `plan_action=NONE` | Any plan artifact or plan-construction call is a failure |
| MODIFY disposition | Persist `disposition=MODIFICATION_REQUESTED`, `plan_action=NONE`; require non-empty `requested_modification` | Missing/empty modification or any plan artifact is a failure |
| Accepted sub-interval | Optional reference may point only to the already-reviewed binding refinement/interval | Raw new ticks, semantic interval, or another refinement requires MODIFY and a new ReviewBundle |
| Bundle lifecycle | Original sealed bundle remains immutable and `AWAITING_EDITORIAL_DECISION` until explicit decision persistence | Decision validator must not mutate/reseal/rewrite bundle |
| Supersession | Same decision/input digest is idempotent; changed choice/rationale/principal/policy creates a new immutable decision that explicitly supersedes prior | In-place mutation or silent replacement rejected |
| Evidence class | Decision is `EDITORIAL_INFERENCE`, not timing, policy, or export evidence | Decision must not upgrade `MATCHED` to `MEASURED` or grant production authority |
| Serialization | Closed schema and canonical five-field record/digest shape compatible with ReviewBundle persistence | Unknown fields, digest mismatch, or non-canonical record rejected |

The exact ReviewBundle field names and dependency-digest projection must be
consumed from the integrated Task 2 public contract; this lane does not invent
an alternate bundle schema. Task 4 should validate by resolving the sealed
bundle, not by trusting duplicated decision payload fields.

## Task 4 test matrix

The following matrix is the minimum focused suite for `tests/vip_fvs/unit/test_human_decision.py`
and the decision-focused portion of `tests/vip_fvs/integration/test_editorial_resume.py`.
Names are proposed stable test IDs; implementation may split/parameterize them
without reducing coverage.

| ID / proposed test | Setup | Required assertion |
|---|---|---|
| HD-01 `test_schema_is_closed_and_classes_are_exact` | Minimal valid sealed ReviewBundle fixture | Schema rejects unknown fields and `DEFER`; only three classes validate |
| HD-02 `test_empty_rationale_is_rejected` | ACCEPT/REJECT/MODIFY with `""` and whitespace rationale | Validation fails before persistence |
| HD-03 `test_non_human_principal_is_rejected` | `model`, `tool`, `SYNTHETIC_HUMAN`, `fixture:editor`, and missing principal cases | All fail closed; no artifact is emitted |
| HD-04 `test_accept_is_bound_and_plan_action_only` | Valid bundle + human ACCEPT | Artifact stores exact bundle/refinement/source/evidence pins, `ACCEPTED_FOR_PLAN`, `BUILD_REAL_PLAN`, `EDITORIAL_INFERENCE`; no plan module import/call |
| HD-05 `test_reject_and_modify_are_planless` | Valid bundle with REJECT; valid bundle with MODIFY + request | Both persist durable dispositions with `plan_action=NONE`; no `real_plan` import/call and no plan file |
| HD-06 `test_modify_requires_nonempty_requested_modification` | MODIFY with absent/empty/whitespace request | Validation fails; no partial artifact |
| HD-07 `test_bundle_digest_mismatch_is_rejected` | Alter record digest and dependency digest independently | Each mismatch fails; original bundle remains unchanged |
| HD-08 `test_refinement_source_and_evidence_pins_must_match` | Alter refinement ID, evidence digest, source revision, source SHA one at a time | Every alteration fails; no decision can retarget a different refinement |
| HD-09 `test_target_plan_revision_is_positive_integer` | 0, negative, bool, string, and valid integer | Invalid values fail; valid value round-trips |
| HD-10 `test_accepted_sub_interval_cannot_introduce_new_timing` | ACCEPT with reviewed refinement ref; raw tick interval; semantic interval; different refinement ref | Reviewed ref may pass; all new/different timing choices require MODIFY/new reviewable bundle |
| HD-11 `test_no_decision_preserves_awaiting_editorial_decision` | Load sealed bundle without decision | Status remains exactly `AWAITING_EDITORIAL_DECISION`; no decision or plan side effect |
| HD-12 `test_same_decision_is_idempotent` | Persist identical decision twice | Same decision digest/artifact identity is returned; no mutation/new plan |
| HD-13 `test_changed_decision_supersedes_immutably` | Persist changed rationale/class/principal against same bundle | New decision has new digest and explicit supersession; prior artifact and bundle remain readable/unchanged |
| HD-14 `test_fresh_process_readback_validates_all_pins` | Persist valid ACCEPT/REJECT/MODIFY; reload in a fresh interpreter | Readback re-resolves bundle and validates exact digest pins; no in-memory trust |
| HD-15 `test_decision_never_creates_export_authority` | Valid human ACCEPT projected to Gate-3 decision | `principal_authority_evidence` remains absent and any eventual REAL plan remains `export_eligible=false` |

## Integration/resume assertions

The integration test should exercise the pause boundary, not a full Task 5
implementation:

1. A sealed ReviewBundle loaded from disk with no decision remains
   `AWAITING_EDITORIAL_DECISION`.
2. Persisting ACCEPT creates only a HumanDecisionArtifact with
   `plan_action=BUILD_REAL_PLAN`; the test should monkeypatch/guard
   `vip_fvs.real_plan` so any import or call fails the test.
3. Persisting REJECT or MODIFY creates no plan path/artifact and leaves the
   original ReviewBundle intact.
4. Fresh-process reload rejects changed bundle/refinement/source/evidence
   digests and does not attempt best-effort repair.

## Review disposition

`REVIEW_ONLY_PENDING_REVIEWBUNDLE_INTEGRATION`: this lane intentionally does
not implement or test against a mutable/absent Task 2 API. Once the ReviewBundle
contract is integrated, the matrix above is ready for the Task 4 RED/GREEN
implementation lane to instantiate.

