# Issue #8 — implementer ambiguity review

**Lane:** `implementer-ambiguity`  
**Branch:** `agent/run-20260912-issue8-dispatch-repair/implementer-ambiguity`  
**Base SHA:** `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`  
**Model/reasoning:** `gpt-5.6-luna`, medium  
**Mode:** REVIEW_ONLY; no production implementation, tests, fixtures, schemas, or canonical plan edits.

## Verdict

`NEEDS_REPAIR`: one direct contradiction with the v1.1.1 normative overlay and two omissions that can produce materially different runtime authorization and artifact-publication behavior between otherwise competent implementers.

## Findings

### P0 — the plan contains both the corrected and forbidden discovery decision shape

The shared handoff correctly says that `DiscoveryAuthorizationRecord` contains only the scalar `policy_decision_id`, and that the decision is serialized only in `policy_decisions.jsonl` (plan lines 303–317). The same plan later defines the supposedly exact Python alias as having an embedded `discovery_policy_decision` field owned by `schemas/gate0/discovery_authorizations.json` (lines 436–440).

This directly contradicts the erratum: `policy_decisions.jsonl` is the sole serialized owner, the authorization row MUST NOT embed/copy a second decision, and the discovery-authorization schema owns only the authorization record and its reference (erratum lines 17–30). An implementer following the later field-to-schema alias paragraph will create a duplicate decision object, violating the FK/cardinality oracle and potentially allowing T04 to consume an embedded object. Remove the embedded field and explicitly state that the discovery schema has only the scalar reference; retain the policy-decision schema as the only decision shape.

### P1 — T02's output contract omits the required policy-decision artifact

The plan's exact 13-file inventory and owner table include `policy_decisions.jsonl`, and the erratum requires T02 to create and validate the single discovery-purpose decision in that file before publishing either discovery artifact (erratum lines 25–52). However, the executable T02 interface says inventory produces only `source_manifest.json` and `discovery_authorizations.jsonl` (plan lines 721–730), and its `InventoryPayload` likewise exposes only source and authorization records (lines 300–311).

Two valid-looking implementations therefore diverge: one atomically publishes the policy-decision payload as a third T02 output, while another treats the decision as an unlisted side effect or omits it from the candidate payload, making the required pre-publication FK check impossible. State explicitly that T02's atomic publication set is all three files (source manifest, discovery-authorizations, and policy-decisions), that `InventoryPayload` carries the decision record/reference needed for validation, and that all three are included in the attempt's output references while remaining within the 13-file inventory.

### P1 — authorized review-input root is not bound to a concrete control or CLI rule

The T08 card correctly requires `--review-input` exactly once and says the file must be beneath an “authorized review-input root” (plan lines 834–843), matching the erratum's fail-closed rule (erratum lines 78–89). But the closed config shape has no review-input-root field (plan lines 376–390), and the generic CLI boundary names only `--input-root` without defining whether it is the corpus root, the review-input root, or both (lines 269–270). The verifier command also passes a fixture path without specifying the authorization-root binding.

An implementer can consequently accept arbitrary local paths, or reject the fixture path, while both appear compliant. Bind the root explicitly (for example, a named config policy field with canonical-path/symlink rules, or an unambiguous fixed relationship to `--input-root`) and state whether the review-input root may equal the corpus root. The T08 plan row and verifier must use the same binding; run-output, gold, and label paths must remain forbidden.

## Scope checks

- Read `docs/INDEX.md`, the v1.1 spec, v1.1.1 erratum, normalization review, implementation plan, and planning-task contract.
- No production or test files were changed.
- The worktree was isolated at the requested base SHA before review.

