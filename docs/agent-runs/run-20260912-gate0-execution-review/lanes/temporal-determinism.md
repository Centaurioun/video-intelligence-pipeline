# Gate-0 execution-review lane memo: temporal-determinism

## Compact lane envelope

- Run/lane: `run-20260912-gate0-execution-review/temporal-determinism`
- Governing issue: GitHub issue #7 (issue body was not present in the local checkout; no networked issue retrieval was performed). Assigned scope was used as the task authority.
- Model/reasoning: `gpt-5.6-luna`, medium (Luna Medium)
- Repository root: `/Users/yusuf/.codex/worktrees/e9bd/video-intelligence-pipeline`
- Worktree: `/Users/yusuf/.codex/worktrees/e9bd/video-intelligence-pipeline`
- Branch state: detached `HEAD` (not `main`; isolated worktree)
- Base/HEAD at start: `d99249c5e386b2c84014e1b7164b0e6661054648`
- Allowed write path: `docs/agent-runs/run-20260912-gate0-execution-review/lanes/temporal-determinism.md` only
- Write mode: review-only; no production code, tests, fixtures, schemas, media, providers, model downloads, or canonical-plan edits

## Evidence read

- `AGENTS.md`, `docs/INDEX.md`
- `/Users/yusuf/.agents/skills/orchestrate/SKILL.md`
- `/Users/yusuf/.codex/skills/implementation-planning/SKILL.md` (current planning skill; no separate `writing-plans` skill was installed)
- `docs/implementation-spec-v1.1.md`
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`
- `docs/architecture/CANONICAL_CONTRACTS.md`
- `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`
- `docs/audits/luna-review/cycle3-temporal.md`
- `docs/plans/2026-09-12-gate0-implementation.md`
- `docs/audits/GATE0_IMPLEMENTATION_PLAN_SIX_CYCLE_REVIEW.md`
- Prior temporal/planning evidence: `docs/agent-runs/run-20260912-gate0-plan/lanes/temporal-ranking.md`, `tdd-fixtures.md`, and final red-team memos

## Scope result

The current plan is materially implementable for temporal/VFR/ranking review. It fixes the previously load-bearing issues: origin-subtracted exact rational comparison, strict half-open in-window selection, normalized nonzero-origin mapping, declared decoder/presentation ordering, equal-PTS tie fields, target-slot aggregation, float64/vector-digest ownership, total ranking key, and identity-bearing replay projections. These conclusions are static document evidence only. FFmpeg/ffprobe behavior, B-frame ordering in the selected runtime, model numerical stability, and any real-media result remain `NOT_OBSERVED`.

## Findings

### TD-01 — HIGH — T05 contradicts its own equal-PTS rule

Evidence:

- The frozen plan says equal PTS uses decoder ordinal followed by bytewise source-frame identity (`docs/plans/2026-09-12-gate0-implementation.md:20`).
- The normative specification says the same (`docs/implementation-spec-v1.1.md:156-165`).
- T05 then says “equal-PTS ambiguity” produces an explicit failure (`docs/plans/2026-09-12-gate0-implementation.md:86`).
- The task matrix requires a B-frame/equal-PTS oracle (`docs/plans/2026-09-12-gate0-implementation.md:160`), and the prior temporal lane correctly describes equal-PTS decoder-ordinal tie breaking (`docs/agent-runs/run-20260912-gate0-plan/lanes/temporal-ranking.md:49-52`).

Why it matters: an implementer can either deterministically select the first candidate under the declared tie order or reject every equal-PTS case. Those outcomes change selected-frame identity, coverage, and downstream vectors. “Ambiguous” must refer to absent/invalid tie keys or an adapter that cannot establish the declared sequence, not to equal PTS by itself.

Required disposition: revise T05 RED to say that equal PTS is accepted when decoder ordinal and, if needed, bytewise source identity satisfy the frozen total order; only missing/invalid tie evidence yields `pts_status=AMBIGUOUS`/protocol failure. Keep an explicit equal-PTS oracle asserting the selected identity and a missing-tie-key failure oracle. Until that wording is corrected, disposition is `NEEDS_CLARIFICATION` for execution review.

### TD-02 — MEDIUM — Repeatability task does not explicitly require a fresh process/cache-isolated replay

Evidence:

- The specification requires frozen-index and full-pipeline replay projections and compares identity-bearing outputs (`docs/implementation-spec-v1.1.md:196-205`).
- T10 names both replay types and the compared projections (`docs/plans/2026-09-12-gate0-implementation.md:112-116`), but does not state that each replay is a fresh independent process or define cache reuse/isolation.
- The earlier temporal lane identified the required stronger condition—fresh independent process/cache replay with deterministic controls—in its proposed obligation (`docs/agent-runs/run-20260912-gate0-plan/lanes/temporal-ranking.md:70`).
- The prior fixture lane also makes fresh-process replay an acceptance requirement (`docs/agent-runs/run-20260912-gate0-plan/lanes/tdd-fixtures.md:257-267`).

Why it matters: same-process replay can preserve decoder, BLAS, model, or cache state and fail to detect initialization/order/caching nondeterminism. Comparing complete projections is necessary but not sufficient to make the test independent.

Required disposition: add to T10 and `test_cli_repeatability.py` that frozen-index and full-pipeline replays run in fresh processes, with an explicit cache policy (fresh/cleared or immutable cache digest), same frozen inputs/configuration, and recorded deterministic runtime controls. A first identity-bearing difference remains a blocking repeatability failure. This is a planning clarification, not runtime evidence.

### TD-03 — MEDIUM — Pooling accumulation order is not named at the target-slot boundary

Evidence:

- The plan freezes target-slot aggregation (`docs/plans/2026-09-12-gate0-implementation.md:21`, `:86`) and ranking numeric controls/row-major accumulation (`:96-98`).
- T06 describes frame-vector normalization and window averaging but does not explicitly say that valid slot vectors are consumed in ascending `target_id`/tick order, with a fixed reduction tree or serial order (`docs/plans/2026-09-12-gate0-implementation.md:90`).
- The specification requires exact deterministic vector normalization/pooling and repeatability comparison of vectors/scores (`docs/implementation-spec-v1.1.md:170-178`, `:200-205`).

Why it matters: target-slot aggregation is now the frozen estimand. If the implementation uses decoder arrival order, filesystem order, or a parallel reduction, equal inputs can produce different float64 sums and vector digests. The current T07 numeric language reduces but does not fully eliminate this seam.

Required disposition: add to T06/T07 that valid slot vectors are ordered by canonical window/target identity (zero-based tick ascending), pooled with a specified serial or fixed reduction order, then normalized; record the pooling/accumulation descriptor in the existing representation record. Add a golden case whose slot order differs from decoder arrival order.

### TD-04 — LOW — Fixture catalog wording is broader than the v1.1 minimum and should be explicitly intentional

Evidence:

- v1.1 requires `cfr_4s`, `vfr_nonunit`, `vfr_negative`, `duplicate_pts`, `missing_pts`, and `tie_oracle` (`docs/implementation-spec-v1.1.md:400-404`).
- The plan adds `boundary_end` to its required catalog (`docs/plans/2026-09-12-gate0-implementation.md:124-126`).

This is a useful test-only addition, not a harmful scope expansion, because boundary start/end behavior is explicitly required by the temporal contract and T05 matrix. To avoid an execution agent reading the two lists as contradictory, state that the plan’s seven-item list is the minimum execution-review catalog and includes the six specification IDs plus the dedicated boundary oracle. No runtime artifact or real media is introduced.

## Exact temporal/oracle command assessment

The authoritative T05 focused command is coherent with its owned files:

```bash
python -m pytest tests/gate0/media -q
```

The required verifier is also appropriately bounded:

```bash
scripts/verify-gate0.py --sampling --target-conservation
```

The plan’s matrix correctly assigns nonzero-origin, non-unit-time-base, B-frame/equal-PTS, boundary, VFR, and conservation checks to T05 (`docs/plans/2026-09-12-gate0-implementation.md:151-168`). The temporal test suite should additionally make the following exact oracle assertions explicit during implementation:

- target `0` includes a frame exactly at window start; a frame exactly at window end is excluded from that window;
- every complete four-second window has exactly target ticks `0..7`, and omitted tail targets are accounted as `OMITTED` rather than silently absent;
- nonzero-origin windows use the origin-subtracted relative `<4` predicate, including at least two windows;
- non-divisible half-second targets are compared as rationals without pre-rounded stream ticks;
- equal PTS selects deterministically by the declared tie order, while missing tie evidence is the failure case;
- B-frame/decode-order fixture records both decoder ordinal and presentation order and verifies the declared authority;
- repeated frame selection retains one row per target and contributes according to the frozen target-slot aggregation rule;
- every target disposition conserves `PLANNED = SELECTED + FAILED + OMITTED + QUARANTINED`.

## NOT_OBSERVED / limitations

- No issue body was available in the checkout; the assigned delegation scope was the only local task statement used. No networked issue retrieval was performed.
- No implementation files, tests, fixtures, media, ffprobe/decoder process, model, provider, or verifier runtime were executed.
- Actual B-frame presentation behavior, malformed PTS behavior, hardware/BLAS determinism, and real-corpus coverage are `NOT_OBSERVED`.
- The repository has no current `tests/gate0/media` tree; the commands above are future execution commands mandated by the plan, not commands that passed in this review.

## Verdict

`NEEDS_CLARIFICATION_BEFORE_EXECUTION_REVIEW_ACCEPTANCE`: the plan is otherwise strong and bounded, but T05’s equal-PTS failure wording is internally contradictory and must be corrected. Add the fresh-process/cache-isolation repeat requirement and explicit target-slot pooling order before implementation execution review is accepted. No production implementation is authorized by this memo.

## Verification performed

- Start identity checked before substantive review: isolated worktree, detached non-main state, `HEAD=d99249c5e386b2c84014e1b7164b0e6661054648`.
- Read-only targeted document/search review only.
- No files other than this unique lane memo were modified.

## Handoff pointer

- Status: `COMPLETE_WITH_FINDINGS`
- Lane: `temporal-determinism`
- Base SHA: `d99249c5e386b2c84014e1b7164b0e6661054648`
- Memo path: `docs/agent-runs/run-20260912-gate0-execution-review/lanes/temporal-determinism.md`
- Changed path: memo only
- Verdict: `NEEDS_CLARIFICATION_BEFORE_EXECUTION_REVIEW_ACCEPTANCE`
- Blockers: TD-01 wording contradiction; TD-02 and TD-03 planning clarifications
