# Gate-0 final fresh red-team review #5

## Lane envelope

- Run/lane: `run-20260912-gate0-plan/final-red-team-5`
- Governing issue: #6, Gate-0 implementation planning
- Model/reasoning: `gpt-5.6-luna`, medium; no delegation
- Branch/worktree: `review/final-red-team-5` at `/private/tmp/gate0-final-red-team-5.96NI8U`
- Base SHA: `5ccc3773663d6e07c195ee9893ba6aadaa8b7d22`
- Write mode: `REVIEW_ONLY`; this memo is the only file written by this lane
- Scope: planning-only; no implementation, tests, fixtures, media, providers,
  network operations, model downloads, or runtime claims

## Authority and evidence boundary

I read `AGENTS.md`, `docs/INDEX.md`, the main-agent and subagent protocols,
the v1.1 implementation specification, specification-normalization review,
Gate-0 experiment contract, canonical contracts, decision register, six-cycle
implementation-plan review, `docs/plans/2026-09-12-gate0-implementation.md`,
the six-cycle/run ledgers, and all prior fresh red-team memos
(`final-red-team.md` through `final-red-team-4.md`).

The canonical checkout was observed ahead-only relative to `origin/main`:
local `main` was `5ccc377` and `origin/main` was `84dfb6c`. The local ahead
commit is the prior red-team-4 memo; it was preserved and not rewritten. The
isolated lane was based on that current local state. This is a synchronization
condition, not product evidence.

Read-only checks included:

```text
git status --short --branch
git fetch --prune origin
git rev-parse main
git rev-parse origin/main
git log --oneline --decorate -5
rg scans for config/policy paths, PTS predicates, digest/join fields, T11
commands, scope boundaries, and NOT_OBSERVED claims
nl -ba review of the plan, v1.1 field/matching sections, six-cycle ledger,
run ledger, and all prior red-team memos
```

No implementation or runtime command was run. FFmpeg/PTS behavior, decoder
selection, vector computation, bwrap enforcement, policy enforcement,
artifact publication, replayability, performance, corpus/model feasibility,
and provider/network behavior remain `NOT_OBSERVED`.

## Required red-team checks

### 1. Sole control input and policy decision output — PASS at plan level

The current plan makes `config/gate0/default.json` the one canonical control
input (`§2 decisions 0, 1, 6`; T00; configuration ownership). The policy is a
typed nested `policy` object in that file, including the five retention
classes and their owner/authority, start and expiry semantics, readers,
post-expiry fields, cleanup, and rebuildability (T09). Effective decisions
are output only as `policy_decisions.jsonl`, with no second
`config/gate0/policy.json` control path (T09 and the artifact-owner table).

The v1.1 `config.json` wording is explicitly identified as stale and
superseded by this plan's control-path clarification (`§2 decision 0` and
`§4 normative implementation-handoff fields`). Historical references in
older memos and audits are evidence of prior defects, not current execution
instructions. A static scan of the current plan found no `policy.json`,
`profile.yaml`, or active `config.json` alternative.

### 2. Relative PTS formula and two-window nonzero-origin oracle — PASS at plan level

T05 and the normative handoff now use one coordinate domain:

```text
normalized_pts_num = (raw_pts_ticks - origin_pts_ticks) * time_base_num
normalized_pts_den = time_base_den                 [reduced]
relative_num = normalized_pts_num - (4*i)*normalized_pts_den
relative_den = normalized_pts_den

target_num*relative_den <= relative_num*target_den
relative_num*1 < 4*relative_den
```

The end predicate is therefore the relative `<4 seconds` bound, not an
absolute `4*(i+1)` bound applied to an already-relative numerator. The plan
requires integer cross-multiplication, reduced rationals, no float or
pre-rounding, and `mapping_ref` on selected/terminally mapped rows. The T05
matrix and normative handoff require a nonzero-origin oracle covering at least
two windows and explicitly assert the second window uses the relative `<4`
predicate. No mixed endpoint domain remains in the current plan.

The v1.1 optional-field wording is explicitly subordinate to the plan's
required handoff for implementation planning; rejecting that clarification
requires a new versioned specification before implementation approval.

### 3. Vector digest fields, byte scope, and join — PASS at plan level

T10 and the normative handoff fix the canonical representation location as
`run_manifest.json.representations[]`. Every rank-eligible representation
requires `vector_digest`, `vector_digest_algorithm=SHA-256`,
`vector_encoding=float64_le_row_major`, vector length, normalization,
pooling, and accumulation order. The digest covers exactly the final
normalized vector's little-endian IEEE-754 binary64 bytes in row-major order;
JSON formatting is excluded. Failed, zero, and non-finite representations
carry status/failure fields and omit the digest.

`ranked_candidates.jsonl.representation_id` is the sole join. The plan
explicitly prohibits a separate digest-reference field and vector sidecar.
The v1.1 optional `vector_digest` matrix entry is overridden for valid
rank-eligible records by the plan's normative handoff, so agents cannot
choose different persistence locations or byte scopes while following the
current plan.

### 4. T11 command and matrix consistency — PASS at plan level

The §4 table is explicitly the sole authoritative task-to-test matrix. T11's
row has one exact RED/GREEN test command and one exact post-GREEN verifier:

```bash
python -m pytest tests/gate0/integration/test_synthetic_acceptance.py -q
python -m pytest tests/gate0/unit tests/gate0/media tests/gate0/integration -q && python scripts/verify-gate0.py --synthetic-only --deny-network --schemas --foreign-keys --artifact-count=13 --secrets --redaction --prohibited-artifacts --no-provider && bash scripts/verify-workspace.sh
```

The matrix row is consistent with T11's named owner, synthetic/no-side-effect
acceptance scope, and the plan's 13-artifact requirement. Earlier stale
`tests/gate0/test_config.py` wording is absent from the current plan; the
generic command block is explicitly non-authoritative and the matrix is the
only task-to-test command surface.

### 5. Scope and evidence discipline — PASS at plan level

The plan remains implementation-planning only, local-only, provider-neutral,
source-immutable, and bounded to 13 persisted artifacts. It continues to
prohibit cloud/provider dispatch, ASR, VDF, vector services, UI, scheduler,
Drive materialization, editor/render work, archive-scale indexing, and later
gates. No runtime or production-readiness claim is made. Current runtime,
corpus, model, performance, and enforcement status remains `NOT_OBSERVED`.

## Central question

On the reviewed current plan, two competent implementation agents no longer
have a materially different choice for the four load-bearing surfaces tested
here: control/policy identity, later-window PTS coordinates, vector digest
identity, or final T11 verification. The previous red-team-4 findings are
closed by explicit current-plan text and authority precedence, not merely by
historical disposition entries.

## Verdict

**READY** — ready for implementation execution review only.

This is not implementation approval, runtime validation, or production
readiness. A later implementation session must still prove the stated
contracts with the exact synthetic tests and verifier commands, and must
continue to report unobserved real-runtime/model/provider/performance claims
as `NOT_OBSERVED`. Any implementation approval that rejects the plan's
control-path, required-field, or matrix clarifications must first create a
new versioned specification and re-run this review.

## Lane disposition

- Candidate files changed: this memo only.
- Implementation/tests/media/providers/network/model downloads: none.
- Required re-assessment: after any change to the reviewed plan/specification,
  or after implementation evidence is produced.

