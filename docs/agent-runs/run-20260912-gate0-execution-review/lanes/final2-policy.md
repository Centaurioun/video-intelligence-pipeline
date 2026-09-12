# Final bounded convergence review — final2-policy

## Preflight

- run/lane: `run-20260912-gate0-execution-review/final2-policy`
- model/reasoning: `gpt-5.6-luna` / `medium`
- repository_root: `/Users/yusuf/Repos/video-intelligence-pipeline-final2-policy`
- worktree_path: `/Users/yusuf/Repos/video-intelligence-pipeline-final2-policy`
- `pwd`: `/Users/yusuf/Repos/video-intelligence-pipeline-final2-policy`
- top-level: `.env.example`, `.git`, `.gitignore`, `AGENTS.md`, `README.md`, `Video_Intelligence_Pipeline_Raporu_v1.0.md`, `docs/`, `prototypes/`, `reference-pack/`, `scripts/`, `src/`
- branch: `agent/run-20260912-gate0-execution-review/final2-policy`
- base/head before memo: `aed757e34f1a22c7b44d8fa0444d20f6aaec1559`
- status before memo: clean
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/agent-runs/run-20260912-gate0-execution-review/lanes/final2-policy.md`
- preflight: PASS; exact frozen base and isolated branch/worktree verified

## Review scope and evidence boundary

Read the repository guidance, `docs/INDEX.md`, architecture decision package/
register, canonical contracts, Gate-0 experiment contract, implementation
specification v1.1, specification-normalization review, both repository
protocols, the current implementation plan, the run ledger, and prior batch,
certifier, and final-red-team memos. This was the final permitted parallel
batch after the FC-01 remediation; prior six-cycle and already-remediated
findings were not re-opened. No implementation, test, fixture, schema, media,
model, provider, network, or runtime execution was performed; those states
remain `NOT_OBSERVED`.

## Finding

### FC-01 residual — P1: discovery `PolicyDecision` still has conflicting canonical ownership

The remediation adds a discovery `PolicyDecision` embedded in
`DiscoveryAuthorizationRecord`, says that embedded object is the canonical
serialized owner in `schemas/gate0/discovery_authorizations.json`, and makes
the T02 envelope `policy_decision_id` resolve to it (plan lines 300–314,
341–355, 430–434). It also says T04 copies the byte-identical decision into
`policy_decisions.jsonl` but does not create a second decision.

That is not fully compatible with the governing authority stack. The
implementation specification says the `policy_decision` record is owned by
`policy_decisions.jsonl`, discovery authorization is a separate record/file,
all other files carry only IDs/payload-digest references, and no logical
record is duplicated as an independent object (`docs/implementation-spec-v1.1.md:73–101,
311–315`). The plan’s own owner map likewise assigns `policy_decisions.jsonl`
to policy/T04, while assigning discovery authorization to inventory/T02.
The plan also describes the T04 copy as an effective-policy input/reference,
without specifying whether it is a policy record, a reference-only row, or
an excluded embedded object in the policy-file schema.

Therefore two competent implementers can still choose materially different
serialization and validation behavior: (a) accept the embedded discovery
object as the sole canonical policy record and treat the later policy file as
a reference projection, (b) emit a second policy-file record, or (c) use a
forward FK to a T04-owned policy record. These choices change the registry,
foreign-key closure, artifact publication timing, and duplicate-record
validation. The current plan does not state one exact owner, wire shape,
T02 publication rule, and T04 handoff rule that is consistent with the
normative no-duplication contract.

Required bounded correction: choose one canonical serialized owner and make
the other location reference-only, or explicitly revise the governing schema
authority. State the exact fields/absence rule, registry entry, FK validator
timing, whether T04 emits a record or only a reference, and golden cases for
missing, expired, processing-purpose, and unlisted references. Preserve the
two-authorization security boundary: discovery authorization must never satisfy
`PROCESS`, `CACHE_READ`, or `PROJECTION_READ`; no sentinel or implicit
forward-reference is acceptable.

## Policy/security convergence checks

- PASS at plan level: local-only/no-egress boundary, bwrap fail-closed
  attestation, typed policy-use context, attempt/tool receipt provenance,
  retention classes, invalidation/rollback states, tombstone restrictions,
  approval/implementation-only boundary, and lane write-scope rules are
  explicitly bounded.
- PASS at plan level: FC-01’s intended missing/expired/processing-purpose/
  unlisted cases are named; the remaining defect is the canonical owner and
  publication/reference semantics, not absence of denial cases.
- No other materially blocking P1/P2 contradiction was found in this bounded
  policy/security/process review.

## Verdict

`GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK` — FC-01 remains a P1 blocker because
the discovery policy record’s canonical owner and T02/T04 serialization/FK
boundary are still inconsistent with the governing policy-record ownership and
no-duplication contract. This is a documentation/schema-closure correction;
it does not authorize implementation or runtime execution.

## Checks and changed paths

- Read-only targeted `sed`/`nl`/`rg` review plus initial identity/status checks.
- No production/runtime side effects.
- Candidate changed path: this memo only.

## Handoff

STATUS: COMPLETE
RUN/LANE: run-20260912-gate0-execution-review/final2-policy
BRANCH: agent/run-20260912-gate0-execution-review/final2-policy
BASE_SHA: aed757e34f1a22c7b44d8fa0444d20f6aaec1559
HEAD_SHA: b9022b8468bbaf5310c718cb95f0c25e439c52ac
MEMO: docs/agent-runs/run-20260912-gate0-execution-review/lanes/final2-policy.md
MEMO_COMMIT: b9022b8468bbaf5310c718cb95f0c25e439c52ac
CHANGED_PATHS: docs/agent-runs/run-20260912-gate0-execution-review/lanes/final2-policy.md
VERDICT: GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK
BLOCKERS: FC-01 residual P1 canonical discovery PolicyDecision owner and T02/T04 FK/publication semantics
DETAILS_PERSISTED: YES

