# Gate-0 execution-review lane: batch interfaces

## Lane preflight and scope

- Run/lane: `run-20260912-gate0-execution-review/batch-interfaces`
- Review mode: `REVIEW_ONLY`
- Model/reasoning: `gpt-5.6-luna`, medium (Luna Medium)
- Allowed write path: `docs/agent-runs/run-20260912-gate0-execution-review/lanes/batch-interfaces.md`
- `pwd`: `/Users/yusuf/Repos/video-intelligence-pipeline-batch-interfaces`
- `git rev-parse --show-toplevel`: `/Users/yusuf/Repos/video-intelligence-pipeline-batch-interfaces`
- `git branch --show-current`: `agent/run-20260912-gate0-execution-review/batch-interfaces`
- `git rev-parse HEAD`: `eb1a23f8be60435ca8c57ca108c6661b42d4effc`
- `git status --short`: empty before memo creation
- Isolation/base/model/write-path conditions: PASS

Read `AGENTS.md`, `docs/INDEX.md`, both repository sync/lane protocols, the
current plan, the Gate-0 specification and authority documents, Issue #7
execution-review audit/ledger, and relevant prior interface/final-red-team
evidence. This is a static batch-interface review only; no production code,
tests, fixtures, schemas, media, models, providers, or runtime commands were
executed. Prior completed findings were treated as closed and not repeated.

## Verdict

`GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK`

The current plan is substantially more executable than the pre-remediation
state and its shared symbols, schema registry, metric formulas, fixture map,
and sandbox attestation are materially improved. It still has one P1
cross-task publication contradiction that makes the first stage boundary
non-implementable without inventing an interface value, plus one P2 CLI path
binding that should be made literal.

## Findings

### BI-01 — P1: required artifact-envelope policy reference is impossible at the T02/T04 boundary

Evidence:

- The normative envelope requires `policy_decision_id` as a field with no
  optionality: `docs/implementation-spec-v1.1.md:285-290`.
- The plan repeats that exact requirement in `ArtifactEnvelope`:
  `docs/plans/2026-09-12-gate0-implementation.md:329-333`; the shared
  `ArtifactRef`/publication contract does not define a discovery-only
  sentinel or alternate authorization field (`:262,276-277`).
- T02 runs before T04 (`docs/plans/2026-09-12-gate0-implementation.md:64-75`)
  and is explicitly the producer of `source_manifest.json` and
  `discovery_authorizations.jsonl` (`:675-682`). T04 is the later stage that
  consumes discovery authorization and produces the effective `PolicyDecision`
  (`:703-711`).
- The specification distinguishes these authorizations: discovery permits
  only DISCOVER/HASH/PROBE, while a separate effective processing policy is
  required for non-discovery artifacts (`docs/implementation-spec-v1.1.md:76-77,
  119-124`). The plan likewise states that discovery authorization alone never
  permits processing/cache reads (`docs/plans/2026-09-12-gate0-implementation.md:709-711`).

Impact: T02 cannot publish its two owned artifacts through the specified
`publish(..., ArtifactEnvelope, ...)` interface while satisfying the required
non-null `policy_decision_id`. Using `discovery_authorization_id` in that field
violates the declared ID/type contract; using a fabricated, null, or
`NOT_OBSERVED` value violates the envelope schema and opaque-ID rules. Deferring
publication until T04 conflicts with T02 ownership and the stage dependency,
because T04 must read the inventory outputs. Two implementers can therefore
choose incompatible envelope exceptions or circularize the stage order.

Bounded correction required before execution: explicitly define the
discovery-only envelope rule in the normative schema and shared publication
contract. The smallest compatible options are (a) make `policy_decision_id`
optional only for the two discovery-scope artifacts and require an explicit
`discovery_authorization_id`/scope rule, or (b) define a typed discovery
authorization reference in the envelope while preserving the separate
processing-policy reference for all later artifacts. Whichever option is
chosen, state the exact serialized field/null/absence rule, T02 oracle, and
cross-artifact validator rule; do not use a generic sentinel.

### BI-02 — P2: `--run` and `--output-root` are not explicitly bound to the canonical run directory

Evidence:

- The CLI boundary requires both `--run <run_dir>` and `--output-root <path>`
  (`docs/plans/2026-09-12-gate0-implementation.md:270`), and the launcher
  passes both `$RUN_DIR` and `$OUTPUT_ROOT` (`:545-547`).
- The layout says the result directory is exactly
  `<output-root>/<run-id>/` (`docs/plans/2026-09-12-gate0-implementation.md:616-619`),
  but the launcher contract never states that `RUN_DIR` must equal
  `$OUTPUT_ROOT/$RUN_ID`, nor whether `--run` is a required existing directory,
  a derived alias, or an independent path.

Impact: an implementation can accept divergent values and publish/read from
different directories, undermining stage predecessor checks, repeat replay,
artifact-count verification, and atomic publication while still matching the
literal option list.

Bounded correction: declare `run_dir == output_root / run_id` as a required
canonical-path invariant (with exact path normalization and rejection of
divergence), or remove one of the duplicate options. Add the invariant to the
CLI/T10 oracle and launcher acceptance test.

## Readiness questions

1. Can two competent implementers produce materially incompatible Gate-0
   systems while following the current plan? **Yes.** BI-01 forces an
   invented discovery-only policy-reference representation at the first
   artifact publication boundary; BI-02 permits divergent run/output roots.
2. Does any task still require inventing an interface, test oracle, command,
   or architecture decision? **Yes.** T02/T01 must invent the envelope policy
   reference rule and its validator/oracle; the launcher/CLI must invent the
   relationship between `--run` and `--output-root`.

## Evidence boundary

Runtime schema enforcement, CLI behavior, bwrap availability, decoder/model
behavior, corpus/policy inputs, and verifier results remain `NOT_OBSERVED`.
No architecture expansion is requested; the corrections above are bounded
contract closure only.

## Compact handoff envelope

STATUS: COMPLETE
RUN/LANE: run-20260912-gate0-execution-review/batch-interfaces
BRANCH: agent/run-20260912-gate0-execution-review/batch-interfaces
BASE_SHA: eb1a23f8be60435ca8c57ca108c6661b42d4effc
HEAD_SHA: TO_BE_FILLED_AFTER_COMMIT
MEMO: docs/agent-runs/run-20260912-gate0-execution-review/lanes/batch-interfaces.md
MEMO_COMMIT: TO_BE_FILLED_AFTER_COMMIT
CHANGED_PATHS: docs/agent-runs/run-20260912-gate0-execution-review/lanes/batch-interfaces.md
VERDICT: GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK
BLOCKERS: BI-01 P1 required policy-reference semantics at discovery-only T02 publication boundary; BI-02 P2 run/output directory binding
DETAILS_PERSISTED: YES

