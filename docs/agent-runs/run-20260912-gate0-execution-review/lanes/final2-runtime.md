# Gate-0 final2-runtime convergence review

## Preflight

- Run/lane: `run-20260912-gate0-execution-review/final2-runtime`
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-final2-runtime`
- `pwd`: `/Users/yusuf/Repos/video-intelligence-pipeline-final2-runtime`
- Top-level: `.env.example`, `.git`, `.gitignore`, `AGENTS.md`, `README.md`, `Video_Intelligence_Pipeline_Raporu_v1.0.md`, `docs`, `prototypes`, `reference-pack`, `scripts`, `src`
- Branch: `agent/run-20260912-gate0-execution-review/final2-runtime`
- Frozen base / observed starting HEAD: `aed757e34f1a22c7b44d8fa0444d20f6aaec1559`
- Starting status: clean
- Model/reasoning: `gpt-5.6-luna` / `medium`
- Write mode: `REVIEW_ONLY`
- Allowed write path: `docs/agent-runs/run-20260912-gate0-execution-review/lanes/final2-runtime.md`

## Review scope and evidence boundary

Read the repository guidance, `docs/INDEX.md`, the main-agent and subagent
protocols, the architecture/specification authority set, the full current plan
`docs/plans/2026-09-12-gate0-implementation.md`, Issue #7's audit/ledger, and
the prior batch/certifier and final-red-team memos. This is the final bounded
parallel batch after the FC-01 remediation; prior six-cycle findings and closed
batch findings were not reissued. No implementation, tests, fixtures, schemas,
media, model, provider, network, or verifier runtime was executed; those states
remain `NOT_OBSERVED`.

## Findings

### F2R-01 — P1: FC-01's discovery decision owner is present, but T02 envelope cardinality remains undefined

The FC-01 fix correctly adds an embedded `discovery_policy_decision` to each
`DiscoveryAuthorizationRecord` and names
`schemas/gate0/discovery_authorizations.json` as its canonical owner
(`docs/plans/2026-09-12-gate0-implementation.md:301-314,430-434`). It does not
close the publication cardinality. T02 emits two artifacts containing plural
source/authorization records, while every `ArtifactEnvelope` has exactly one
`policy_decision_id` (`:341-355`). The plan says the decision is bound to “the
source revision” and that each T02 artifact envelope resolves to “that embedded
object,” but it never specifies whether T02 creates one shared decision whose
`revision_scope` covers the complete inventory, one decision per revision with
one selected envelope reference, or a single decision per artifact copied into
every record. The source manifest's per-revision `discovery_authorization_id`
and the authorization file's per-record embedded decisions do not resolve this
one-ID-to-many-record relationship.

Impact: two implementers can produce different envelope/FK validation and
policy closure behavior for multi-revision inventories while satisfying the
literal FC-01 owner rule. That affects atomic publication, replay provenance,
revocation/invalidation scope, and whether all inventory records are covered by
the envelope's authorization.

Bounded correction: make the T02 rule single-valued. Prefer one shared
discovery `PolicyDecision` per T02 artifact (or one shared decision for both
artifacts) with an explicitly defined complete `revision_scope`, and require
every discovery record to reference that exact ID; alternatively revise the
envelope contract to carry a closed ordered reference set. State the exact
cardinality, revision-scope rule, record-to-envelope FK oracle, and multi-
revision golden cases. Preserve the FC-01 canonical owner and the prohibition
on using discovery permission for processing.

### F2R-02 — P1: policy purpose validation is asserted but not represented in the closed use context

The shared policy boundary declares that `require_allow(PolicyUseContext)`
rejects purpose mismatches (`docs/plans/2026-09-12-gate0-implementation.md:261-265`),
and `PolicyDecision.purpose` is an unconstrained string in the closed shape
(`:331-337`). However, `PolicyUseContext` contains no requested `purpose`
field, and the plan defines no closed mapping from its `operation` values
(`DISCOVER`, `HASH`, `PROBE`, `PROCESS`, `CACHE_READ`, `PROJECTION_READ`) to
policy purposes. T04 only says it produces effective decisions and invokes the
checker (`:746-759`); its task contract does not supply the missing purpose
binding.

Impact: an implementation can accept a decision with an arbitrary purpose for
the same operation, or invent a local operation-to-purpose mapping, while still
passing the listed field-shape contract. That makes stage-boundary, cache-read,
and projection-read authorization materially incompatible across workers and
weakens the discovery-versus-processing separation after FC-01.

Bounded correction: add `purpose` as a required field of a closed
`PolicyUseContext`, or define and serialize one exact operation-to-purpose map
in the config/schema and require the checker to use it. Add T04/T09 golden
cases for purpose mismatch and for each discovery operation versus processing,
cache-read, and projection-read use. Keep the existing fail-closed behavior for
missing, expired, revoked, revision-, artifact-, provider-, retention-, and
egress-digest-mismatched decisions.

## Positive controls and limitations

- The FC-01 canonical-record-owner defect itself is closed at plan level; this
  memo identifies the remaining multi-record publication ambiguity around it.
- The prior runtime/tool retry, failed-ranking denominator, run-directory,
  typed-egress, bwrap, temporal, vector-digest, and task-matrix findings were
  checked and not reissued here.
- No runtime or enforcement claim is made; all future behavior is
  `NOT_OBSERVED`.

## Verdict

`GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK` — F2R-01 and F2R-02 are bounded P1
runtime/policy contract blockers. The plan is not ready for a clean final
execution-review PASS until both are closed and independently rechecked.

## Compact handoff

STATUS: COMPLETE
RUN/LANE: run-20260912-gate0-execution-review/final2-runtime
BRANCH: agent/run-20260912-gate0-execution-review/final2-runtime
BASE_SHA: aed757e34f1a22c7b44d8fa0444d20f6aaec1559
HEAD_SHA: TO_BE_FILLED_AFTER_COMMIT
MEMO: docs/agent-runs/run-20260912-gate0-execution-review/lanes/final2-runtime.md
MEMO_COMMIT: TO_BE_FILLED_AFTER_COMMIT
CHANGED_PATHS: docs/agent-runs/run-20260912-gate0-execution-review/lanes/final2-runtime.md
VERDICT: GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK
BLOCKERS: F2R-01 P1 T02 discovery-envelope cardinality/FK closure; F2R-02 P1 policy-purpose use-context closure
DETAILS_PERSISTED: YES

