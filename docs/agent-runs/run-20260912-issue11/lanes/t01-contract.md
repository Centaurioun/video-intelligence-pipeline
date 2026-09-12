# Issue 11 T01 contract freeze — recovery and acceptance map

## Handoff identity

| Field | Value |
|---|---|
| Run/lane | `run-20260912-issue11` / `t01-contract` |
| Mode | `REVIEW_ONLY`; memo-only write set |
| Branch/worktree | `agent/run-20260912-issue11/t01-contract` / `.worktrees/issue11/t01-contract` |
| Base SHA | `a79df90cf12f6e448c1e30ee1eeb29684a37cdaf` |
| Effective model | VERIFIED `gpt-5.6-luna` / `medium` |
| Allowed path | `docs/agent-runs/run-20260912-issue11/lanes/t01-contract.md` |

This memo freezes the T01 implementation contract from the Issue 10 recovery
memos (`run-20260912-issue9-recovery`), v1.1, the v1.1.1 erratum, and the
implementation plan. It is not evidence that implementation, pytest, or the
verifier exists or passes; those remain `NOT_OBSERVED` until the exact
environment and TDD run are observed.

## Governing boundary

The v1.1.1 overlay controls only discovery authorization/policy ownership,
cardinality/FK, purpose separation, CLI and gate-decision wording. v1.1 and
the plan control all other T01 behavior. T01 may add only contract code,
schemas, fixtures/tests, validator/verifier wiring, and bounded configuration
under the already authorized local/synthetic T00–T11 scope. No real archive,
model download, provider/cloud request, network egress, or later-gate work is
permitted.

The runtime registry is exactly these 13 result artifacts, with one closed
schema/owner each (config and tests are not result artifacts):

```text
source_manifest.json
discovery_authorizations.jsonl
policy_decisions.jsonl
split_manifest.json
queries.jsonl
gold_events.jsonl
window_judgments.jsonl
window_sample_manifest.jsonl
run_manifest.json
ranked_candidates.jsonl
runtime_and_failure_ledger.json
metrics.json
gate_decision.md
```

Unknown object keys are rejected recursively. Required fields are non-null;
optional fields are omitted unless their closed contract explicitly permits
null. Null is never zero, absent, or `NOT_OBSERVED`. JSON numbers are finite;
integer fields remain JSON integers. All IDs use exactly
`^[a-z0-9][a-z0-9_-]{0,127}$`; all SHA-256 digests are lowercase 64-hex.

## Frozen T01 contract

Every JSONL row has exactly `record_id`, `record_type`,
`record_schema_version`, `record_digest`, and `payload`. Every artifact has
one logical `ArtifactEnvelope` in the canonical `run_manifest.json` owner,
with exactly: `artifact_id`, `artifact_type`, `schema_version`,
`digest_algorithm`, `payload_digest`, `producer_attempt_id`,
`input_artifact_refs`, `policy_decision_id`, `retention_class`,
`availability_status`, and `created_at`. Each `ArtifactRef` is exactly
`artifact_id`, `payload_digest`, `artifact_type`; it is not a string. Record
digests hash the canonical record with only `record_digest` omitted. JSONL
payload digests hash ordered canonical LF-terminated lines; envelope fields and
the payload digest itself are excluded. `gate_decision.md` is UTF-8 LF text
with trailing whitespace removed and its exact normalized bytes are digested.

The 13 artifact payloads are closed at field level per the complete matrix in
`t01-schema-matrix.md` and `t01-test-oracles.md`: source/revision identity and
relations; discovery authorization; policy decision; split allocation;
queries; gold events; post-ranking window judgments; typed sample targets;
run/runtime/attempt/stage/representation/repeat records; ranked candidates;
failure/rollback/egress/tombstone events; metrics; and the gate decision.
The plan’s explicit handoff fields for `sample_target`, runtime identity,
representation descriptors/vector digest, and status/lineage fields are
required even where the older v1.1 shorthand is incomplete. No alternate
field names, open extensions, vector sidecars, or fourteenth result file are
valid.

T01’s custom validator must enforce what JSON Schema cannot: nested closed
types/enums/finite numbers, canonical bytes and digest scopes, record/schema
ownership, all cross-artifact joins, cardinality and purpose, target
conservation, status precedence, and artifact-count closure.

### Erratum discovery graph (load-bearing)

`policy_decisions.jsonl` is the sole owner of every `PolicyDecision`.
`discovery_authorizations.jsonl` contains only its scalar
`policy_decision_id`; embedding or copying a decision object is invalid.

For one T02 attempt:

1. There is exactly one discovery decision, `purpose=DISCOVER`,
   `decision=ALLOW`, with `allowed_artifact_types` exactly
   `("source_manifest", "discovery_authorization")`.
2. Its `revision_scope` equals the complete ordered source-manifest revision
   tuple, including revisions excluded after probe; empty inventory is invalid.
3. There may be many authorization rows, but every row and both discovery
   artifact envelopes reference that same scalar decision ID.
4. The decision must resolve in the same candidate policy payload and be
   unexpired/unrevoked. Missing, unknown, duplicate/per-row, out-of-scope,
   reordered, differently purposed/scoped, or expired/revoked references fail
   closed before either discovery artifact is published.
5. Purpose mapping is closed: `DISCOVER`, `HASH`, and `PROBE` require the
   discovery purpose; `PROCESS`, `CACHE_READ`, and `PROJECTION_READ` require
   their own matching purpose. Discovery never authorizes the latter three.

The validator API must inspect candidate records and both envelopes, not accept
an empty caller-supplied ID map or compare an ad-hoc list of policy IDs.

## Durable blockers and exact acceptance conditions

These are the blockers preserved by the Issue 9/10 evidence and old T01
reviews. A candidate is not accepted unless each condition is demonstrated.

| Durable blocker | Exact acceptance condition |
|---|---|
| Placeholder/generic schemas accepted arbitrary payloads | All 13 artifact/record owners have complete required/optional/null/type/enum/conditional-field schemas; generic `{}` and unknown nested keys fail. |
| Required/optional matrix was narrowed incorrectly | The complete recovery matrix is implemented, including explicit sample-target, run runtime/attempt/stage, representation, and status fields; unavailable optional values are omitted and required values are not silently nulled. |
| Artifact envelope was the wrong shape or unvalidated by record validation | The exact listed envelope field set and typed 3-field refs validate; record envelope, owner/type join, envelope-to-payload binding, and digest scopes are exercised by valid/invalid goldens. |
| FK validator was vacuous/ad hoc | Candidate artifact-set validation resolves typed records and digests across the full FK inventory; unresolved/wrong-digest refs fail before publication. |
| Erratum discovery cardinality/ownership was absent | The two valid one-decision cases pass (one and multiple revisions); per-row decisions, embedded copies, missing/unknown FKs, scope/order mismatch, wrong allowed types/purpose, expiry/revocation, and discovery-to-processing reuse all fail closed with no discovery outputs. |
| ID syntax was inconsistent or over-restricted | One helper/schema rule accepts valid `revision_a-b` and `run_1_extra`, rejects uppercase/empty/path/Unicode/129-char IDs, and is used for every opaque ID. |
| Digest/canonicalization/finite-number behavior was incomplete | SHA-256 lowercase 64-hex, payload binding, RFC-8785-style UTF-8 canonical bytes, LF-only ordered JSONL, finite numbers, integer typing, record/file digest scope, and Markdown exception all have golden pass/fail coverage. |
| Timestamp grammar and registered schema-version literals were absent from authority | Before claiming acceptance, implementation records one bounded parser and one exact artifact/record schema-version registry, tests malformed/impossible/noncanonical timestamps and unknown/mismatched versions, and fails closed. Until then these remain explicit `NOT_OBSERVED` blockers, not guessed values. |
| Some enum spellings remained registry-dependent | Freeze one closed spelling registry for source status, ambiguity, score status, pooling/dtype/normalization/metric, and failure reasons; reject aliases/widening and test each owner. |
| No executable TDD evidence | For the authoritative T01 command, observe intended RED (not import failure), minimal GREEN, then green refactor/regression in a fresh exact environment. Prior compile/manual evidence does not substitute. |
| Exact test environment was unavailable in Issue 10 | Verify Python `3.11.9` and locked `pytest==8.3.3` plus the full lock; after authorized bootstrap disable network. If not exact, stop with `GATE0_EXACT_ENVIRONMENT_BOOTSTRAP_BLOCKED`. |
| 13-file closure was unverified | `--artifact-count=13` passes with exactly the listed names; missing/duplicate/renamed/fourteenth runtime result fails, while config/tests/schemas/temp files remain outside the count. |

## Required TDD/oracle and verifier gate

Authoritative RED → GREEN command:

```bash
python -m pytest tests/gate0/unit/test_identity.py \
  tests/gate0/unit/test_canonical_json.py \
  tests/gate0/unit/test_schemas.py -q
```

The oracle set must cover every row’s valid case plus unknown fields, bad
types/enums, null/omission rules, nonfinite numbers, ID/digest failures,
timestamp/version failures, envelope/ref/digest scope, JSONL ordering, all
erratum CF cases, and 13-file closure. Required verifier gate:

```bash
python scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13
```

The erratum-dependent CLI surface is also closed: `evaluate` requires exactly
one existing regular `--review-input` beneath the configured authorized root
(structural/path/digest errors exit 30; policy denial exits 20), and `repeat`
requires exactly `--mode`, `--predecessor-run-id`, and
`--frozen-input-digest`, forbidding review/stage/label/gold/output-file
options. T08 alone owns `metrics.json`; the report substage alone publishes
`gate_decision.md`, and its authority must equal the configured and copied
`gate_owner_id`. These are acceptance checks for the dependent contract and
must not become a new artifact or architecture stage.

T01 acceptance is `PASS` only when focused tests and this verifier pass on the
canonical integrated branch, with `git diff --check`, secret/prohibited-artifact
checks, and workspace verification also green. Runtime/model/corpus/provider
claims remain `NOT_OBSERVED`; T02 must not start until fresh T01 certification
passes.

## Disposition

`COMPLETE_REVIEW_ONLY` — frozen contract and blocker-to-acceptance map. No
implementation paths were changed; no test or verifier result is claimed.
