# Gate-0 implementation-planning lane memo: temporal-ranking

## Identity and scope

- Run/lane: `run-20260912-gate0-plan/temporal-ranking`
- Governing issue: GitHub issue #6, “Luna — Draft Gate-0 Implementation Plan with Durable Subagent Lanes”
- Model/reasoning: `gpt-5.6-luna`, medium (Luna Medium)
- Base SHA: `84dfb6c37bcc25a5e20a022c3b30af0771fa6311`
- Branch: `agent/run-20260912-gate0-plan/temporal-ranking`
- Write mode: `REVIEW_ONLY`; only this lane memo is writable
- Assigned question: FFmpeg/ffprobe, PTS/VFR-safe sampling, rational 2-FPS target handling, technical windows, duplicate/tie behavior, deterministic ranking, and exact implementation/test plan obligations
- Production code, tests, fixtures, schemas, runtime artifacts, media processing, provider calls, model downloads, and canonical plan files are out of scope.

## Governing evidence inspected

- `AGENTS.md`: Gate 0 is local-only and minimal; source media is immutable; semantic, technical-window, source-PTS/frame, proxy, timeline, and rendered coordinates are distinct; `NOT_OBSERVED` is not an evidence class; no production implementation without later approval.
- `docs/INDEX.md`: current specification/audit reading order and reference-pack-first rule.
- `docs/audits/GATE0_IMPLEMENTATION_PLANNING_TASK.md`: the plan must name exact module/test/fixture/schema paths, dependencies, RED/GREEN/regression commands, rational 2-FPS/VFR behavior, deterministic ranking, failure/retry/rollback/repeatability, stop conditions, and bounded task sizes.
- `docs/implementation-spec-v1.1.md`: current normative Gate-0 handoff, especially sections 5, 8, 9.3, and 9.4.
- `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`: the temporal corrections are integrated into the core specification; runtime decoder behavior and fixtures remain `NOT_OBSERVED`.
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`: fixed four-second windows, 2-FPS sampled-visual retrieval, no frame/FPS conversion, local-only scope, and repeatability boundary.
- `docs/architecture/CANONICAL_CONTRACTS.md`: typed interval domains and half-open semantics; source PTS/frame requires deterministic source-native mapping.
- `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`: FFmpeg/ffprobe is a reversible wrapped inspection boundary, not a reason to widen Gate 0.
- `docs/audits/luna-review/cycle3-temporal.md`: prior temporal review findings C3-T01 through C3-T09 and the required acceptance gate.
- `docs/research/astra/05-benchmark.md`: historical benchmark detail, used only where consistent with the normalized spec; the normalized spec supersedes the earlier “retain final short window” wording.
- `reference-pack/videoduplicatefinder/NOTES.md`: VDF/FFmpeg observations are reference evidence only; its approximate rounded-second offsets and caches are not Gate-0 source-PTS authority.
- `docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md`: 2 FPS means 0.5-second intervals, and VFR/refinement fixtures are still execution blockers/unknowns.
- `src/README.md` and repository file inventory: `src/` remains a placeholder and no test tree exists yet; the paths below are future implementation-plan targets, not current files.

## Contract findings

### 1. FFmpeg/ffprobe boundary and provenance

1. Use a project-owned adapter boundary around pinned `ffprobe`/decoder invocations. Do not treat VDF’s process-mode `-ss` sampling, rounded partial offsets, path-based caches, or output identifiers as canonical timing evidence. The adapter must capture executable/version/configuration digests, command policy (including no-network), input revision/content digest, selected stream, raw probe result, exit status, stderr classification/redaction, and attempt identity.
2. Inventory is read-only and may use discovery authorization for local discovery, hashing, and technical probing only. Extract/sampling requires a separate effective local `ALLOW` policy and revalidates source identity and policy at stage boundaries.
3. Freeze an eligible video-stream selection rule before implementation. A multi-stream input must produce a deterministic selected stream/index or a named failure; do not silently choose “first stream” if the contract does not define that rule. Persist exact rational time base, stream index, normalized presentation origin, raw start/offset evidence, duration/end evidence, and tool/runtime provenance in the canonical owning artifacts.
4. All unsupported or ambiguous cases remain visible target/window failures. Do not invent timestamps, repair missing/non-monotone/discontinuous PTS silently, use FPS metadata to derive frame identities, or silently fall back to another decoder/arm/provider.

### 2. Technical windows and target schedule

1. Define `origin` as the selected stream’s normalized presentation origin. For complete windows, emit `window_i = [origin + 4i, origin + 4(i+1))`; the final incomplete tail is omitted by the normalized default profile and counted in coverage. Preserve the exact profile/config digest.
2. Each complete four-second window has exactly eight zero-based target slots `tick = 0..7`, with target offset `tick/2` seconds. The exact endpoint rule is start included and end excluded. The target is an exact rational, never a binary float.
3. For a stream time base `tb_num/tb_den`, compare target and presentation PTS by integer cross-multiplication. A derived stream tick may be stored only with an explicit deterministic conversion/rounding policy; retain both the target rational and the derived tick. The plan must specify the representation and rounding policy when a half-second is not exactly representable in the stream time base, and tests must exercise non-unit/non-divisible time bases.
4. Selection predicate is strictly `target <= presentation_pts < window_end`. The first qualifying frame in declared decoder/presentation order wins. A frame at exactly `window_end` is not eligible for the current window. No qualifying frame produces a target-level missing/coverage row rather than a fabricated or next-window frame.
5. Every planned target has exactly one terminal disposition: `SELECTED`, `FAILED`, `OMITTED`, or `QUARANTINED`; complete-window targets normally become selected or failed, and a declared incomplete tail becomes omitted before scoring while remaining in coverage accounting. Any unplanned or multiply classified target is `INVALID_PROTOCOL`.

### 3. Decoder order, PTS anomalies, and duplicate behavior

1. The adapter must make its ordering authority explicit. If it consumes decoder presentation order, record decoder ordinal and presentation order; if it reorders, record that operation and its deterministic key. It may not silently replace the declared order with a later minimum-PTS choice.
2. Persist, when available, decoder ordinal, presentation order, source-frame identity, DTS/frame index, raw PTS, normalized comparison PTS, time base, stream index, and selection/missing reason. Equal-PTS candidates use decoder ordinal first, then bytewise source identity.
3. Define named status behavior for negative, non-monotone, discontinuous, missing, out-of-range, wrong-stream, overflowed, and ambiguous PTS. Raw values remain auditable; invalid mapping is not silently normalized into a valid frame. Distinguish `pts_status` from `coverage_status`.
4. Deduplication is an observation, not deletion. Retain one auditable row for every target slot. The implementation plan must choose and freeze whether vector aggregation is over unique frame identities or target slots, and must define the scope (within-window only unless a new approved contract says otherwise). Distinguish:
   - one frame selected for multiple targets;
   - equal PTS but different source-frame identities;
   - repeated decoded pixels at different PTS;
   - missing target coverage.
   None may be collapsed into an untyped “duplicate” or removed from the sample manifest.
5. A frame at an adjacent window boundary must never be selected twice merely because a prior target search crossed its half-open end. A repeated source frame at different valid PTS remains distinct timing evidence even if a later aggregation policy excludes duplicate identities.

### 4. Deterministic ranking

1. Rank only finite, eligible representations. Non-finite or zero vectors remain status rows with no primary score/rank; failed vectors are excluded from primary ranking and counted in coverage/failure accounting.
2. Freeze frame-vector normalization, window pooling, query normalization, numeric dtype/precision, accumulation order, BLAS/thread settings, model evaluation mode, and deterministic runtime controls before labels are accessed. Exact local cosine scoring is required; display rounding cannot affect ordering.
3. The total primary key is:

   `finite score DESC → bytewise UTF-8 source_revision_id → normalized rational window start → bytewise window_id → bytewise unique candidate_id`.

   Canonicalize ID comparison as raw UTF-8 bytewise ordering, not locale/Unicode collation. Encode rational window starts canonically (normalized numerator/denominator or the contract’s exact integer-tick form) so different time bases cannot produce runtime-dependent comparisons. Candidate-key collisions are an error, never an appeal to sort stability.
4. Keep candidate scope explicit: a candidate is a revision/window/representation identity; top ten is ten candidates without diversity reranking. Preserve duplicate occupancy diagnostics, but never automatically prune or demote source revisions because of duplicate relations. Metadata-floor all-zero and empty-token ties are valid explicit outputs and use the same deterministic tie machinery.
5. Repeatability must compare complete identity-bearing outputs, not only top ten: source/window/target mapping, selected frame identity and PTS, coverage/status rows, vector hashes or canonical values, exact finite scores, complete candidate identity/order, failure/omission ledger, and metrics. A fresh independent process/cache replay with the same frozen inputs/configuration and recorded deterministic controls is required. The first differing identity-bearing record blocks PASS and identifies the mismatch.

## Proposed implementation-plan obligations for the main plan

The following are bounded future targets. They must be presented as planned paths only; none exists in this lane.

### Module ownership and dependency order

1. `src/gate0/media/ffprobe_adapter.py` — read-only subprocess boundary, pinned tool/runtime capture, JSON parsing, stream selection, redaction, and typed probe failure mapping. It must not own window or ranking semantics.
2. `src/gate0/media/pts.py` — exact rational type/normalization and cross-multiplication comparisons; canonical encoding; explicit conversion policy for non-representable half-second targets.
3. `src/gate0/media/windows.py` — normalized-origin four-second half-open window grid, complete-window/tail policy, eight target slots, and target conservation.
4. `src/gate0/media/sampler.py` — injectable decoder/presentation sequence, strict in-window predicate, anomaly classification, selected-frame provenance, and duplicate observations. The decoder seam must accept a fake sequence; real FFmpeg smoke is a separate adapter test.
5. `src/gate0/ranking.py` — vector-status filtering, exact local cosine/pooling contract, canonical total key, collision rejection, and metadata-floor tie behavior. It must not access gold labels.
6. `src/gate0/repeatability.py` — canonical projection comparison and first-difference diagnostics for sample/ranking/failure/metric identity.
7. `src/gate0/artifacts/window_sample_manifest.py` and `src/gate0/artifacts/ranked_candidates.py` — serialization/ownership adapters only; use the approved 13-file model and do not add runtime files.
8. `src/gate0/cli.py` — stage wiring only after the temporal/ranking seams are independently green; illegal order and changed-digest behavior remain in the CLI owner’s plan.

Safe dependency order: rational primitives → windows → fake-decoder sampler → ffprobe/real-decoder adapter → vector/ranking contract → repeatability projection → CLI integration. The main plan must assign each path to one implementation task and avoid concurrent ownership.

### Exact future test/fixture obligations

Future implementation approval may create only test-owned paths such as:

- `tests/gate0/media/test_pts.py`: exact rational comparison, canonical encoding, half-second non-divisibility, start inclusion/end exclusion, negative/out-of-range status.
- `tests/gate0/media/test_windows.py`: normalized origin, exact eight targets `0..7`, complete-window count, incomplete-tail omission/coverage, no target at the excluded end.
- `tests/gate0/media/test_sampler.py`: first qualifying in-window frame, frame-at-end rejection, sparse VFR, B-frame/decode-order distinction, equal PTS, non-monotone/discontinuous/missing PTS, wrong stream, adjacent-window boundary, repeated frame identity/pixels, one auditable row per target, target conservation.
- `tests/gate0/media/test_ffprobe_adapter.py`: pinned JSON parsing, selected-stream rule, exact time-base retention, malformed/ambiguous probe failure, subprocess exit/stderr redaction, no-network sentinel.
- `tests/gate0/test_ranking.py`: canonical bytewise tie order, rational window-start key, duplicate candidate identity, collision error, finite/non-finite/zero-vector handling, exact score-before-display-rounding, metadata all-zero ties, deterministic repeated ordering.
- `tests/gate0/test_repeatability.py`: fresh-process or equivalent isolated replay; complete sample/vector/score/candidate/failure/metric projections and first-difference blocking.
- `tests/gate0/fixtures/catalog/`: checked-in metadata/oracles for the required stable IDs `cfr_4s`, `vfr_nonunit`, `vfr_negative`, `duplicate_pts`, `missing_pts`, and `tie_oracle`; each must include generation/tool version, container/codec or fake-decoder source, exact time base, PTS sequence, duration, duplicate state, expected target schedule, selected PTS/frame or named failure, generation/check-in method, and hash.
- One tiny media-backed adapter smoke fixture is required in addition to fake-decoder oracles, but must remain small, generated/checksummed, and test-only. No real archive media is a fixture.

Required TDD sequence per behavior: first add a focused oracle and test that fails for the missing behavior (RED); implement the smallest owning module change (GREEN); run focused plus temporal/ranking regression tests; then run the full Gate-0 test suite and verifier (REFACTOR/regression). The planning document must put the exact project test command(s) here after the implementation runtime is explicitly chosen; do not invent a current command while `tests/` and production source are absent.

### Acceptance and stop conditions

- Stop implementation planning/execution if a requirement needs a new architecture decision, especially a different timestamp authority, alternate window profile, cross-window deduplication policy, frame-vs-target aggregation rule, or new runtime artifact; record `GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK`.
- Stop sampling on missing/ambiguous policy, source digest mismatch, wrong stream, invalid time base, unaccounted target coverage, non-monotone/discontinuous PTS without an approved mapping, or prohibited egress. Record the named failure and preserve raw evidence.
- Reject a ranking run on non-finite/zero primary vectors, key collision, gold access by ranker, missing provenance, non-canonical serialization, or changed input/config/policy digest. Do not silently retry with another arm/provider.
- Accept temporal/ranking implementation only when all synthetic oracle cases pass, one tiny media-backed adapter smoke test passes, target dispositions conserve exactly, all primary ties are total/collision-free, and two independent replay projections match identity-bearing records exactly.
- Final verification must include focused tests, full tests, no-network/provider sentinel, secret scan, prohibited-artifact scan, canonical schema/digest/FK checks, and the repository verifier. Runtime quality, decoder behavior on real archive media, and model feasibility remain `NOT_OBSERVED` until separately authorized execution.

## Risks and unresolved points

- `docs/research/astra/05-benchmark.md` contains an earlier “retain the final short window” option, while the normalized v1.1 spec requires incomplete final windows to be omitted by default. The v1.1 rule is authoritative; the main plan must not revive the historical alternative without a new protocol version/decision.
- The current repository does not define a language, package manager, subprocess library, decoder binding, or test runner. Exact commands and dependencies must be selected in the main plan only after an implementation-language decision is explicitly authorized; this lane records the obligation, not a runtime choice.
- Actual ffmpeg/ffprobe version behavior, B-frame ordering, malformed PTS handling, hardware/runtime determinism, and model-vector numerical stability are `NOT_OBSERVED`; synthetic oracles and the tiny smoke fixture are mandatory before any real corpus claim.
- The spec says “decoder/presentation order” and allows an adapter to record reordering, but implementation must make the chosen authority single-valued before coding. If that requires architecture change, stop with `GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK`.
- Exact dedup aggregation (unique frame identities versus target slots) is required by the spec but not selected by the current documents. The main plan must surface this as an explicit pre-implementation decision; it must not silently choose one.

## Verification performed in this lane

- Start synchronization: `git fetch --prune origin`; local base and `origin/main` both observed as `84dfb6c37bcc25a5e20a022c3b30af0771fa6311`.
- Worktree: isolated sibling worktree created from the exact base SHA; branch has no pre-existing changes before this memo.
- Read-only repository searches and document reads only; no production tests, fixtures, schemas, runtime artifacts, media, providers, model downloads, or networked media operations were performed.
- No runtime behavior is claimed verified. Decoder/FFmpeg behavior remains `NOT_OBSERVED`.

## Verdict

`TEMPORAL_RANKING_PLAN_INPUT_COMPLETE_WITH_TWO_EXPLICIT_DECISIONS_REQUIRED`: the normalized specification is implementable as a bounded temporal/ranking workstream, but the main plan must explicitly freeze (1) decoder/presentation ordering authority and (2) unique-frame versus target-slot aggregation before implementation. Historical tail-profile wording must not override v1.1’s omit-tail default.

