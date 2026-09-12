# Issue #8 review lane — policy serialization

## Lane envelope and preflight

- lane: `policy-serialization`
- branch: `agent/run-20260912-issue8-dispatch-repair/policy-serialization`
- worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-policy-serialization`
- mode: `REVIEW_ONLY` (no production or test edits)
- required base: `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- observed base at preflight: `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- effective model/reasoning: `gpt-5.6-luna` / `medium`
- preflight status: `PASS`; worktree was clean and only the assigned lane memo path was writable

## Review scope

Reviewed `docs/implementation-spec-v1.1.1-erratum.md`, the normative schema and
serialization sections of `docs/implementation-spec-v1.1.md`, the shared typed
boundaries and T01/T02/T04 cards in `docs/plans/2026-09-12-gate0-implementation.md`,
and the Issue #8 closeout and normalization review records.

## Findings

### Blocker P1 — plan still requires the forbidden embedded decision

The erratum makes `policy_decisions.jsonl` the sole serialized owner of every
`PolicyDecision`, and explicitly says that a discovery-authorization row must
contain only the scalar `policy_decision_id` and must not embed a second decision
object (`docs/implementation-spec-v1.1.1-erratum.md:17-30`). The shared typed
boundary correctly repeats that rule: `DiscoveryAuthorizationRecord` has a
scalar reference only (`docs/plans/2026-09-12-gate0-implementation.md:300-317`).

However, the later alias-to-schema contract reverses it and requires
`discovery_policy_decision` as an embedded field owned by the discovery-
authorization schema (`docs/plans/2026-09-12-gate0-implementation.md:436-449`,
especially lines 439-440). This is not merely historical wording: the plan
calls the alias-to-schema table part of T01's field-level closure check, so an
implementation following that check would serialize the forbidden duplicate.
The plan therefore has two incompatible executable contracts for the same
record. Remove the embedded-field requirement and make the alias exactly the
erratum shape: authorization fields plus scalar `policy_decision_id`; the
`PolicyDecision` fields and schema remain exclusively in
`policy_decisions.jsonl`/`schemas/gate0/policy_decisions.json`.

### P1 — T02 publication/ownership does not explicitly publish the sole owner

The plan says T02 creates exactly one discovery decision in the sole
`policy_decisions.jsonl` owner and validates its FK before publication
(`docs/plans/2026-09-12-gate0-implementation.md:721-732`). But its T02 output
contract names only `source_manifest.json` and
`discovery_authorizations.jsonl` (`:724-725`), while the artifact-owner map
assigns the policy file to “policy” and later text calls the policy file
“T04-owned” for processing decisions (`:47`, `:360-361`). This leaves it
unclear whether T02 atomically publishes the discovery decision into the
shared policy file, whether T04 is the sole publisher, or whether the T02
decision is only an in-memory object. That ambiguity can produce a discovery
authorization whose FK has no serialized target, violating the erratum's
same-candidate-payload FK requirement (`docs/implementation-spec-v1.1.1-erratum.md:45-53`).

The plan should state one append/publication rule: T02 is the producer of the
discovery decision row and atomically includes it in the candidate
`policy_decisions.jsonl` payload together with the two discovery envelopes;
T04 may append distinct processing-purpose rows to that same sole-owner file,
but never republishes or rewrites the T02 row. The T02 `StageResult`/output
artifact references and owner table should name this shared policy artifact
explicitly, while retaining one logical owner and one file.

### P2 — base schema wording needs an explicit overlay mapping

The v1.1 field matrix still lists a discovery-authorization record with
`decision_digest` and no `policy_decision_id`
(`docs/implementation-spec-v1.1.md:311-316`). The erratum supersedes this for
the affected boundary, but the plan's schema/alias closure is intended to be
machine-actionable. Add a direct mapping or update the plan's schema registry
language so implementers cannot choose the stale field based on the v1.1
matrix. The accepted wire form must be scalar `policy_decision_id`; any
`decision_digest` may only be a referenced policy-record/envelope digest if a
future contract explicitly adds it, not a second decision payload.

## Verdict

`ISSUE8_POLICY_SERIALIZATION_NEEDS_WORK`

The erratum itself is coherent, but the implementation plan is not yet
single-valued because its field-level closure check still mandates the
forbidden embedded object and T02's atomic publication ownership is underspecified.
No production implementation, tests, schemas, or unrelated documentation were
changed in this review lane.

