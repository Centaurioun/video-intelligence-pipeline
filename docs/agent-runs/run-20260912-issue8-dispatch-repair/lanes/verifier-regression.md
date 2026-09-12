# Issue #8 verifier-regression review

## Run envelope

- run_id: `run-20260912-issue8-dispatch-repair`
- lane_id: `verifier-regression`
- branch: `agent/run-20260912-issue8-dispatch-repair/verifier-regression`
- base_sha: `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- head_sha: pending until memo commit
- model/reasoning: `gpt-5.6-luna` / `medium`
- mode: `REVIEW_ONLY`; allowed write path is this memo only
- runtime implementation, schema files, tests, fixtures, and Gate-0 verifier were not created or executed

## Scope reviewed

Reviewed the v1.1.1 erratum, the Gate-0 implementation plan's artifact-owner
map, exact schema/fixture/run-layout map, task-to-test matrix, T08/T09 task
cards, and the existing workspace verifier. Findings below are plan/static
contract findings; runtime behavior remains `NOT_OBSERVED`.

## Findings

### VR-01 — P1: the future static verifier needs an explicit authoritative registry boundary

The plan correctly declares `schemas/gate0/registry.json` as the only registry,
requires 13 one-to-one entries, and excludes `config.json` from the result
count (plan lines 642–660). However, the repository currently has no registry,
schema tree, `src/gate0/contracts/validator.py`, or `scripts/verify-gate0.py`.
The existing `scripts/verify-workspace.sh` checks documentation lifecycle and
repository hygiene only; it cannot establish the 13-entry bijection or owner
mapping. This is expected under the planning-only boundary, but a later
implementation must make the verifier fail closed for: missing/duplicate
registry entries, an entry pointing at a non-existent schema, an extra result
schema, a registry entry for `config.json`, and a runtime output containing
anything outside the exact 13-file allowlist (with `.tmp` excluded only while
atomic publication is in progress).

The verifier should consume the registry as its source of truth rather than
reconstructing filenames from a second hard-coded list. It must also invoke
custom checks for cross-file FKs/cardinality/digest scopes and use a dedicated
Markdown contract check for `gate_decision.md`; treating all 13 entries as
JSON Schema would be incorrect (plan lines 655–657).

### VR-02 — P1: 12-file historical wording can cause false verifier failures

`implementation-spec-v1.1.md` retains the historical “12-file list” wording
while defining the normalized 13-file inventory (lines 63–70). The plan and
erratum explicitly resolve this by making the 13-file list authoritative (plan
line 38; erratum lines 14–23). A broad static grep for `12-file` or a verifier
that imports the old architecture list would therefore report a false
regression and/or reject the required `discovery_authorizations.jsonl`.

The future verifier must parse the plan/erratum-authorized registry and check
that the 12-file phrase occurs only in historical/provenance context. It must
assert that `discovery_authorizations.jsonl` is present, that its rows contain
only the scalar `policy_decision_id`, and that `policy_decisions.jsonl` is the
sole serialized owner of every `PolicyDecision` (erratum lines 17–30).

### VR-03 — P1: policy/FK regression coverage must be wired to artifact publication, not only row shape

The erratum requires one discovery decision per T02 attempt over the complete
ordered revision tuple, the same ID in both discovery envelopes, every
authorization row referencing that ID, and pre-publication fail-closed FK,
purpose, scope, expiry, and revocation checks (erratum lines 34–52). The T01
matrix row names `--foreign-keys`, but the current planning documents do not
provide a separate verifier option or an explicit assertion that failed FK
validation publishes *none* of the discovery artifacts. T01/T02 implementation
must add this as one deterministic verifier oracle, including the negative
cases listed in the erratum (unknown/missing/duplicated/embedded decision,
scope mismatch, expired/revoked, and discovery decision used for PROCESS,
CACHE_READ, or PROJECTION_READ). No per-row decision set may pass.

### VR-04 — P2: T09 retains a potentially misleading `policy.json` test name

The global plan says `config/gate0/default.json` is the sole control input and
there is no second `policy.json` control path (plan lines 39–44). The T09 card
later names `tests/gate0/fixtures/golden/policy.json` as a test-only input.
The card does state that it is never a runtime control path, so this is not an
architecture change, but a naive artifact/prohibited-file verifier could flag
it or an implementer could accidentally treat it as configuration. The future
task matrix/verifier should either rename the fixture to an unmistakably
test-only envelope (for example `policy-retention-golden.json`) or explicitly
exclude the exact fixture path from runtime-control and 13-artifact checks while
asserting that the CLI never reads it as configuration.

### VR-05 — P2: task-matrix command checking needs two distinct contracts

The T08 matrix verifier command uses `--review-input=tests/gate0/fixtures/...`
(plan line 190), while the normative CLI invocation requires exactly one
`--review-input <path>` option, a regular file under the authorized review-input
root, and rejection of output/gold/label paths (erratum lines 78–89). The
verifier's own option syntax need not be identical to the CLI's, but the plan
must state that distinction. Static checks should validate the CLI invocation
and path-policy contract independently from the verifier's command-line
parser, and should not accidentally count the test golden as a runtime result
artifact.

## Disposition

`NEEDS_WORK` at the future implementation-verifier contract level, with no
authorized documentation change in this review lane. VR-01–VR-03 are required
acceptance checks for the schema registry/static verifier and policy envelope;
VR-04–VR-05 are bounded clarity risks. This review does not authorize runtime
implementation or tests, and no runtime readiness/certification claim is made.

## Evidence boundary

The current workspace verifier and all runtime/schema/verifier execution are
`NOT_OBSERVED` for Gate 0. The findings are deterministic consequences of the
written plan/erratum and should be resolved in the canonical implementation
handoff before execution approval.
