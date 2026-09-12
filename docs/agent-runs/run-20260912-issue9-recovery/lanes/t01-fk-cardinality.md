# T01 FK/cardinality/scope review

Run/lane: `run-20260912-issue9-recovery` / `t01-fk-cardinality`  
Mode: `REVIEW_ONLY` (no production, schema, test, verifier, or canonical-main edits)  
Effective model: `gpt-5.6-luna` / reasoning `medium` (verified by parent dispatch)  
Base SHA: `594fa1930fee995d5449a23af3f5461b8d0edcd4`  
Worktree: `.worktrees/issue10-recovery/t01-fk-cardinality`

## Preflight tuple

`(run-20260912-issue9-recovery, t01-fk-cardinality, agent/run-20260912-issue9-recovery/t01-fk-cardinality, 594fa1930fee995d5449a23af3f5461b8d0edcd4, REVIEW_ONLY, docs/agent-runs/run-20260912-issue9-recovery/lanes/t01-fk-cardinality.md)`

## Authority read

The binding sources are `docs/implementation-spec-v1.1.md` §3, §4, §9.1–9.2;
the overlay `docs/implementation-spec-v1.1.1-erratum.md` (authority and
serialization, cardinality/scope/FK, purpose/use separation, required
oracles); and `docs/plans/2026-09-12-gate0-implementation.md` (T01/T02
interfaces, exact discovery payload and validation requirements). The erratum
controls the discovery-policy boundary; v1.1 controls all other joins.

## Normative discovery graph (load-bearing T01 contract)

`policy_decisions.jsonl` is the sole serialized owner of every
`PolicyDecision`, including discovery-purpose decisions. A row in
`discovery_authorizations.jsonl` owns only its scalar `policy_decision_id`;
it must not embed/copy a policy object. The policy schema is the sole schema
authority for that record; the discovery schema owns only the authorization
row and its reference.

For one T02 inventory attempt:

* Exactly one discovery `PolicyDecision` exists, and it covers the complete
  ordered tuple of all revision IDs in `source_manifest.json`, including
  revisions excluded after probe. An empty inventory is invalid protocol.
* There may be many discovery-authorization rows (one per authorized
  occurrence/locator context as applicable), but every row references that
  same one scalar decision ID. A per-row decision set is invalid.
* Both discovery artifact envelopes (`source_manifest.json` and
  `discovery_authorizations.jsonl`) carry that same scalar
  `policy_decision_id`; the envelope field is an FK, not an embedded object.
* The referenced decision must exist in the same candidate
  `policy_decisions.jsonl` payload; have `purpose=DISCOVER`,
  `decision=ALLOW`, exact `revision_scope` equality to the ordered
  source-manifest revision tuple, and `allowed_artifact_types` exactly
  `("source_manifest", "discovery_authorization")`.
* Missing, unknown, duplicate/per-row, out-of-scope, differently scoped,
  expired, or revoked references fail closed before atomic publication.
  Publication must produce neither discovery artifact on failure.
* `T04` may create a distinct processing decision with a distinct ID and
  purpose in the same policy owner; it receives only the discovery scalar
  reference and never copies or reserializes the discovery decision.

The operation-purpose mapping is closed: `DISCOVER→DISCOVER`,
`HASH→DISCOVER`, `PROBE→DISCOVER`, `PROCESS→PROCESS`,
`CACHE_READ→CACHE_READ`, `PROJECTION_READ→PROJECTION_READ`. `require_allow`
must match the decision purpose to both context fields and reject a discovery
decision for PROCESS, CACHE_READ, or PROJECTION_READ. Discovery authorization
never satisfies processing, cache-read, or projection-read authorization.

Required valid/invalid cardinality oracles are: one decision/one revision;
one decision/multiple revisions; per-row decision set (invalid); missing or
unknown FK (invalid); exact-scope mismatch (invalid); duplicated embedded
decision (invalid); expired/revoked decision (invalid); processing-purpose
decision used for discovery (invalid); and a discovery decision presented to
each PROCESS, CACHE_READ, and PROJECTION_READ context (invalid). Only the two
one-decision cases pass.

## Complete cross-artifact FK inventory

The following are executable joins. IDs are opaque IDs unless the join is a
digest FK; immutable artifact references carry both the referenced ID and its
`payload_digest` as required by v1.1 §9.1. Where the normative text specifies
only a join and does not state a global cardinality, this memo records the
minimum required relationship and does not invent a stronger bound.

| Owner record/artifact | FK or digest reference | Referenced owner | Cardinality/scope rule |
|---|---|---|---|
| `source_manifest.json` occurrence/revision | `discovery_authorization_id` | `discovery_authorizations.jsonl` | Every discovered revision/attempt has an authorization; reference must resolve in the candidate payload and be within the discovery decision's complete revision scope. Source occurrence→revision→content identity chain must be intact. |
| `discovery_authorizations.jsonl` row | `policy_decision_id` | `policy_decisions.jsonl` | Many authorization rows→exactly one T02 discovery decision for the attempt; all rows share the same ID and decision scope described above. |
| Both discovery envelopes | `policy_decision_id` | `policy_decisions.jsonl` | Two envelopes→the same one discovery decision; scalar equality is required. No set-valued envelope field and no embedded decision. |
| `policy_decisions.jsonl` decision | each `revision_scope` ID | source revisions in `source_manifest.json` | Ordered scope must equal the complete source-manifest revision tuple for discovery. Any unknown, omitted, extra, reordered, or out-of-scope revision fails exact equality. |
| `split_manifest.json` relation allocation | `relation_component_id` | relation inventory in `source_manifest.json` | Relation inventory is frozen before allocation; every component is allocated once and no component crosses splits. A post-freeze crossing invalidates the split/version; never silently reallocate. |
| `gold_events.jsonl` event | `query_id`, `revision_id`, `interval_id` | `queries.jsonl`, source revision, typed interval record | Each event resolves to an existing query/revision/typed interval; interval is revision/stream-bound. Two-reviewer semantic labels and adjudication/version constraints apply; ranking must not read gold. |
| `window_judgments.jsonl` row | `assertion_id`, `query_id`, `window_id` | claim/assertion envelope, `queries.jsonl`, sampled window | Row is query/window/interval-bound and carries reviewer/arm; assertion envelope must resolve. One-reviewer runs are exploratory only. |
| `window_sample_manifest.jsonl` target | `window_id`, `interval_id` | typed technical window / `gold_events` interval domain | Each target is revision/window/interval/attempt-bound. Target accounting is conserved; selected frame/PTS fields are optional observations, not permission to invent coordinates. |
| `run_manifest.json` | frozen input/config/policy/artifact digests; attempts | all input artifacts, `policy_decisions`, invocation/output artifact owners | Run is the owner of attempts and stage transitions. Idempotency is `run+stage+input_digest+config_digest`; attempts immutable. Every named input/policy/artifact digest must resolve and remain byte-bound. |
| `ranked_candidates.jsonl` candidate | `query_id`, `representation_id` (plus representation/window/revision lineage) | query and space/representation owner | Every candidate resolves to query and representation; representation resolves to revision/window/sampling manifest. Gold labels are forbidden input (`gold_accessed=false` contract). |
| `runtime_and_failure_ledger.json` event | `attempt_id`, `affected_refs`, `payload_ref` | run attempt and affected artifacts | Failure/omission/retry/invalidation/rollback is a joinable output, not an absent row. Planned target accounting is conserved as succeeded+failed+omitted+quarantined. |
| `metrics.json` metric | query/gold/judgment/ranking/baseline digests | the corresponding frozen evaluation artifacts | All five digest inputs must resolve to the exact frozen versions. Numerator/denominator are population-specific and denominator is the declared population cardinality. |
| `gate_decision.md` | `run_id`, `metrics_digest`, `threshold_digest` | `run_manifest.json`, `metrics.json`, frozen threshold/config digest | Gate decision references the run and metrics digests; report publisher validates gate-owner equality and may emit only the four declared decisions. |

The required-joins table in v1.1 additionally requires query/window/space/
representation joins for ranking, query/gold/judgment/ranking/baseline joins
for metrics, and run/metrics digest joins for the gate decision. These are
not satisfied by filename existence or an ad-hoc list of policy IDs.

## Validator acceptance implications

`validate_artifact_set` must receive or derive candidate records/envelopes,
not merely compare caller-supplied ID lists. It must inspect source revision
IDs, authorization rows, policy records, and both discovery envelopes together
before publication. The implementation must reject unknown fields while
preserving fields marked optional in §9.2; it must distinguish nullable
optional fields from required fields and must enforce record-type ownership.
JSON Schema alone is insufficient: cross-file joins, cardinality, digest
scope, and status namespaces are custom checks in
`src/gate0/contracts/validator.py`, invoked by
`scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13`.

## Findings for main agent

1. The old Issue #9 reviews correctly identified a vacuous FK validator: an
   empty refs mapping/ad-hoc `policy_decision_ids` comparison cannot enforce
   the erratum. Recovery must require a candidate artifact-set API containing
   typed records and both envelope references.
2. The discovery authorization record must have the required scalar
   `policy_decision_id`; an embedded `discovery_policy_decision` object is
   prohibited. The one-policy-to-many-rows and same-ID-on-two-envelopes rules
   are load-bearing and must be tested as explicit golden fixtures.
3. The implementation must not strengthen unspecified global cardinalities;
   it must enforce the exact normative bounds and joins above, including the
   closed purpose mapping and fail-closed publication behavior.

## Status

`REVIEW_COMPLETE` — contract derived; no code changes made.

