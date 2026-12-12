# R276 Personal Local Mode Implementation Plan

> **For agentic workers:** Use `superpowers:executing-plans` for implementation, following the repository’s BUILD / VERIFY / REPAIR frontiers. Keep the root as canonical integrator. Do not use stock `subagent-driven-development`.

**Goal:** Add a bounded, explicit Personal Local BUILD-plus-query workflow over already prepared `VIDEO_WINDOW` inputs, with separate local consent and completion records, shared technical processing, and unchanged Strict Authority behavior.

**Architecture:** Personal Local owns its preview, consent, attempt, completion, and session contracts and calls narrow shared technical operations for prepared-input validation, controlled runtime construction, persistence, integrity inspection, and retrieval. Strict Authority keeps its existing public entrypoints and checks; no authority-bearing object crosses profiles, and no Personal Local output qualifies for Strict admission.

**Tech Stack:** Python 3.11+ project runtime, `argparse` CLI, existing controlled EG2 loader, existing `VIDEO_WINDOW` persistence implementation, existing NumPy ranking code, and pytest fixtures. No dependency or lockfile changes are planned.

**Spec:** `docs/superpowers/specs/2026-12-12-vip-r275-personal-local-mode-design.md`; Owner-approved and frozen by the R276 directive in `Pasted text.txt`.

## Global Constraints

- Keep the existing Strict Authority security semantics, proof contracts, trust boundaries, and entrypoints intact.
- Use an explicit Personal Local entrypoint; never add a bypass flag to a Strict entrypoint or downgrade a Strict refusal.
- Personal Local does not require or invoke Secure Enclave, Owner-key signatures, SourceAuthorityHelper, Apple Development certificates, signed grants, strict trust activation, or C4 remediation.
- Do not fabricate Strict grants, seals, capabilities, releases, reservations, attestations, or TEST_ONLY authority.
- Use the controlled model loader; no raw or unqualified model-loading route.
- One bounded BUILD-plus-query workflow owns one controlled model construction; retrieval must reuse the same runtime.
- Personal Local consent, startup configuration, attempts, and completion use separate closed schemas and a distinct local evidence namespace.
- Refuse missing, cancelled, stale, replayed, mismatched, incomplete, interrupted, or tampered work before it can become queryable.
- Preserve source identity, immutable source bytes, ordered windows/frames, source-native PTS/timebase, identity, accounting, resource and deadline controls, persistence semantics, and output integrity checks.
- All qualification uses deterministic, model-free synthetic fixtures. Do not access S07 or prepared real-media artifacts, load model weights, call providers, download artifacts, render/export, activate trust, promote a Gate, or merge canonical main.
- Reuse the existing persistence/index format. Add only the minimum Personal Local discriminator/namespace required for cross-profile refusal.
- Keep sampled RSS/MPS/temp observations distinct from hard containment guarantees.
- Preserve all pre-existing dirty or untracked files in the retained R193 worktree; execute from the clean R276 worktree.

## Verified Base and Writable Paths

- Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`; task: `VIP07-R276-PERSONAL-LOCAL-MODE-IMPLEMENTATION-AND-SYNTHETIC-QUALIFICATION`.
- Branch: `codex/vip07-r276-personal-local-20261212`.
- Exact base: `adc769806f22d392e6102294bb94045053cd5e95` (tree `64811cc833dd1dac55dfc87fde440fc8cf63d203`), equal to the direct R193 execution remote when this plan was started.
- Retained R193 worktree remains separate and contains pre-existing untracked `.build`, R270 receipt, and R271 plan artifacts; do not stage, change, or remove them.
- Proposed writable production paths: `src/vip_fvs/personal_local_video.py`, `src/vip_fvs/ordinary_v2_build.py`, `src/vip_fvs/eg2_model_loader.py`, `src/vip_fvs/ordinary_v2_output_evidence.py`, `src/vip_fvs/ordinary_v2_admission.py`, `src/vip_fvs/video_serving.py`, `src/vip_fvs/cli.py`, `experiments/persistent_local_index/video_persistence.py`.
- Proposed tests: `tests/vip_fvs/unit/test_personal_local_video.py`, `tests/vip_fvs/unit/test_personal_local_attempts.py`, `tests/vip_fvs/unit/test_ordinary_v2_build.py`, `tests/vip_fvs/unit/test_eg2_model_loader_ordinary_v2_build.py`, `tests/vip_fvs/unit/test_ordinary_v2_output_evidence.py`, `tests/vip_fvs/unit/test_video_serving.py`, `tests/vip_fvs/integration/test_personal_local_workflow.py`, `tests/vip_fvs/integration/test_personal_local_cli.py`, and the existing R228–R233 Strict regression modules named in the R276 receipt.
- Proposed durable receipt: `docs/agent-runs/2026-12-09-r193-runtime-readiness/R276_PERSONAL_LOCAL_IMPLEMENTATION_AND_SYNTHETIC_QUALIFICATION_RECEIPT.md`.

No new dependency, lockfile, general-purpose authorization framework, desktop UI, index format, provider path, strict trust mutation, or canonical-main write is in scope. If source inspection demonstrates that the listed paths cannot preserve the frozen contracts, stop the affected lane and report the exact dependency and path delta to the Architect; do not silently widen scope.

## Contract Freeze and Lane DAG

Freeze these interfaces in `personal_local_video.py` before dependent implementation:

- `PersonalLocalWorkloadPreview`: closed preview of exact source/workload/prepared-input/model-runtime/operation/destination/query/budget/resource/deadline/retention commitments plus a canonical digest.
- `PersonalLocalStartupConfig`: closed, digest-pinned local configuration. It contains no key, verifier callback, caller factory, grant, trust snapshot, Strict proof, or TEST_ONLY marker.
- `PersonalLocalConsentRecord`: separate local record for the active-session confirmation event, binding the preview digest and every acceptance-bearing commitment. It is not cryptographic authentication, a Strict capability, or non-repudiation.
- `PersonalLocalAttemptRecord`: durable attempt identity reserved before construction, with terminal state and output namespace. Duplicate/replayed IDs refuse; failure/interruption never refunds or publishes success.
- `PersonalLocalCompletionReceipt`: closed Personal Local record binding consent, source/workload, runtime/profile, attempt, output artifacts, temporal evidence, accounting, measurements, and final disposition. Strict admission schemas reject it.
- `PersonalLocalPlaybackLink`: a display/navigation payload built by `build_personal_local_playback_link(projected_hit, *, player_mapping=None)` from a verified projected hit. It always retains source revision/digest, stream index, integer source PTS interval and rational timebase. A player-relative seek coordinate is present only when an explicit mapping is supplied and validated; otherwise the payload says seek is unavailable. This is a pure projection contract, not a player, GUI or native playback qualification.
- Public operations following the approved design: `preview_personal_local_video_workload(...)`, `run_personal_local_video_workflow(...)`, and `open_personal_local_video_session(...)`.

| Node | Scope | Depends on | Ownership / contract |
| --- | --- | --- | --- |
| P0 | Exact source seam map and frozen API review | none | Root only; read-only; record path/API assumptions in the plan review disposition, including that `video_serving.py` emits native temporal hit fields but has no playback-link constructor |
| P1 | Consent, preview, startup, attempt, and completion contracts | P0 | `personal_local_video.py` + its unit tests; freeze shared types before other writers |
| P2 | Shared prepared-input/build and controlled-loader seams | P1 | `ordinary_v2_build.py`, `eg2_model_loader.py`, related unit tests; no persistence/retrieval path ownership |
| P3 | Personal output namespace and independent integrity eligibility | P1, P2 | `ordinary_v2_output_evidence.py`, `video_persistence.py`, related unit tests; no CLI ownership |
| P4 | Shared retrieval seam and one-runtime session query | P1, P2, P3 | `video_serving.py`, `personal_local_video.py`, retrieval unit tests; depends on frozen receipt/snapshot contract |
| P5 | Explicit preview/consent/run/query CLI | P1, P4 | `cli.py`, dedicated CLI integration tests; Strict command defaults unchanged |
| P6 | End-to-end synthetic qualification and Strict regressions | P2–P5 | workflow/CLI tests and existing Strict regression tests; BUILD candidate |
| V1 | Focused independent review of exact final candidate | P6 | fresh read-only native Codex thread, GPT-6 Luna / Medium; findings bind exact candidate SHA |
| I1 | Root integration, receipt, checks, and fast-forward checkpoint | V1 | root only; exact R193 execution branch/worktree path; preserve canonical main |

P1’s types are a hard dependency for P2–P5. P2, P3 and P4 are sequential where they share loader/build/persistence interfaces; no competing writers may touch the same paths. P5 can be prepared read-only while P3 runs, then implemented after the session signature is frozen. P6 integrates the full path. The review is independent of implementation and runs only after the exact integrated candidate is immutable.

## Shared and Profile-Specific Contracts

**Shared technical contracts:** validated prepared workload, safe descriptor-based artifact reads, source and artifact digests, ordered frame/window reconstruction, native PTS/timebase, controlled model/runtime profile, one-construction ownership, encode debit, deadline and sampled-resource accounting, existing `VideoBuildSpec` / `VideoIdentity`, existing persistence lifecycle, stable-output inspection, query encoding/ranking, source-temporal result projection, and the existing `video_serving.py` projected-hit fields used as input to PersonalLocalPlaybackLink. Source inspection found no current playback-link constructor in the Python serving path, so Task 7 adds only the narrow pure projection above; no UI/player is added.

**Personal Local-only contracts:** preview and digest pinning, application-observed one-time consent, local configuration, durable attempt reservation, output namespace discriminator, Personal Local completion eligibility, dedicated session entrypoints, and the pure playback-link payload with optional explicitly validated player mapping. No shared technical function may accept a profile’s authority claims as its sole technical expectations.

**Strict-only contracts:** all strict build authority, source-rights proof, signed output attestation, admission capability, strict startup/grant/trust checks, strict completion evidence, trust activation, and owner-key/helper handling. Strict wrappers retain their checks and error meanings; no Personal Local object is accepted as their proof.

## TDD Tasks and Integration Order

### Task 1 — Freeze Personal Local closed contracts and consent checks

**Files:** create `src/vip_fvs/personal_local_video.py`; create `tests/vip_fvs/unit/test_personal_local_video.py`.

1. Write failing tests for exact closed fields/types/canonical bytes and independently pinned digests for preview, startup, consent, attempt, and completion records.
2. Run `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/unit/test_personal_local_video.py -q`; confirm missing/extra/type-confused fields and changed source/workload/PTS/model/runtime/operations/destination/query/budget/resource/deadline/retention commitments fail for the intended reason.
3. Implement canonical parse/serialize and digest validation using repository canonical JSON helpers where semantics match. Reject unknown fields, duplicate keys, noncanonical bytes, unsafe paths, and digest pins supplied only by the same untrusted object.
4. Re-run the focused tests and add a test that cancellation yields no consent and zero constructor calls.

### Task 2 — Durable one-shot attempts and stale consent refusal

**Files:** `src/vip_fvs/personal_local_video.py`; create `tests/vip_fvs/unit/test_personal_local_attempts.py`.

1. Add failing tests for attempt reservation before construction, duplicate/replay refusal, interrupted-attempt ineligibility, terminal failure without refund, and consent invalidation after any acceptance-bearing value changes.
2. Run `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/unit/test_personal_local_attempts.py -q` and verify failures occur before the fake loader counter increments.
3. Implement a private local attempt journal rooted beneath the checked Personal Local output root using exclusive creation, safe path checks, canonical record bytes, and durable terminal transitions. Do not claim protection from malicious same-user rollback.
4. Re-run task tests and the contract suite from Task 1.

### Task 3 — Extract shared technical prepared-input/build operations

**Files:** modify `src/vip_fvs/ordinary_v2_build.py`; modify `src/vip_fvs/eg2_model_loader.py`; tests in `tests/vip_fvs/unit/test_ordinary_v2_build.py` and `tests/vip_fvs/unit/test_eg2_model_loader_ordinary_v2_build.py`.

1. Add tests that the Personal Local path validates the same `VideoBuildSpec`/`VideoIdentity`, safe reads, frame/window order, and PTS/timebase without constructing or passing Strict release/reservation types.
2. Run the two targeted test modules and confirm the new tests fail for missing Personal Local technical seams while existing Strict expectations remain unchanged.
3. Extract only pure technical checks and direct-modality construction operations needed by both wrappers. Keep strict authority checks in the existing strict wrapper before it calls the shared operations. Add an explicit Personal Local gate before the shared controlled loader; never expose caller-supplied factories/booleans as production parameters.
4. Add a model-free controlled-loader test with one fixed fake model construction, a single shared runtime object for BUILD and query, constructor count of exactly one, encoding debit, and zero constructor calls for invalid consent/configuration.
5. Run both modules; verify strict loader authority refusals still precede construction.

### Task 4 — Persist output and independently establish Personal Local eligibility

**Files:** modify `experiments/persistent_local_index/video_persistence.py` and `src/vip_fvs/ordinary_v2_output_evidence.py`; tests in `tests/vip_fvs/unit/test_ordinary_v2_output_evidence.py` plus a focused Personal Local persistence unit test in `tests/vip_fvs/unit/test_personal_local_video.py`.

1. Write failing tests for output namespace separation, ordered window append, stable seal/finalization, artifact byte mutation/missing/extra records, attempted-but-incomplete output, and strict-admission rejection of Personal Local artifacts.
2. Run the focused persistence/evidence tests; record exact expected refusal codes and constructor counter state.
3. Use the existing persistence engine and generation/revision semantics. Add the minimum profile discriminator in the Personal Local manifest/receipt. Publish completion only after a separate verifier reopens and reconciles sealed files, inventory, temporal bindings, encoding accounting, and receipt digest.
4. Ensure failure/interruption remains recoverable for diagnosis but never queryable, and strict readers reject the Personal Local namespace before issuing any Strict capability.
5. Run focused tests and the existing video persistence regression module.

### Task 5 — Shared retrieval and same-runtime Personal Local session

**Files:** modify `src/vip_fvs/video_serving.py`; implement session/open/query portions in `src/vip_fvs/personal_local_video.py`; tests in `tests/vip_fvs/unit/test_video_serving.py` and a focused Personal Local unit test.

1. Add failing tests that a verified Personal Local completion plus independently re-read artifacts opens successfully, retains PTS/timebase in projected results, and does not construct another model.
2. Add negative tests for absent/altered completion, invalid seal, mismatched profile/model/workload, cross-profile admission, and stale consent.
3. Extract shared query encoding/ranking/result projection beneath the Strict wrapper. Strict admission remains checked by its current entrypoint; Personal Local validates its own receipt and output integrity before calling the shared query operation.
4. Implement `build_personal_local_playback_link(projected_hit, *, player_mapping=None)` as a pure projection in `personal_local_video.py`. Require source revision/digest, stream index, integer half-open PTS interval and rational timebase from the verified projected hit; preserve them verbatim. Accept a player-relative seek value only from an explicit validated mapping. Return an explicit unavailable-seek state when mapping is missing or invalid; never infer it from nominal FPS or relabel source PTS as seek seconds.
5. Confirm exact same runtime identity/object is used from build through query and query/top-k budgets are enforced.
6. Run the focused serving and Personal Local tests.

### Task 6 — CLI preview, single consent, and explicit workflow commands

**Files:** modify `src/vip_fvs/cli.py`; create `tests/vip_fvs/integration/test_personal_local_cli.py`.

1. Add failing parser/handler tests for explicit `personal-local-preview`, `personal-local-run`, and `personal-local-query` commands, readable preview fields, one confirmation for the full bounded workflow, and cancellation before attempt/constructor creation.
2. Run `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/integration/test_personal_local_cli.py -q` and confirm the new commands are absent or fail with the expected missing-subcommand behavior.
3. Implement thin CLI handlers over the typed module APIs. Prompt once only after displaying the complete final preview. Never reuse Strict CLI startup args or retry Personal Local after a Strict error.
4. Re-run CLI tests and existing CLI acceptance tests.

### Task 7 — Full model-free synthetic vertical slice

**Files:** create `tests/vip_fvs/integration/test_personal_local_workflow.py`; extend the focused test modules only for uncovered contractual regressions.

1. Add a deterministic synthetic prepared workload with immutable source bytes, at least two ordered windows, multiple frames, nontrivial PTS/timebase, a fixed fake processor/model, and a bounded natural-language query.
2. Run `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/integration/test_personal_local_workflow.py -q`; confirm the intended red test exercises preview → consent → one constructor → encode → persist → independent output verification → open snapshot → query/result projection.
3. Assert the result contains source identity and original native PTS/timebase, vector provenance, expected coverage and inspectable top-k ranking. Assert source bytes are unchanged and model construction count remains one.
4. Construct a `PersonalLocalPlaybackLink` from the verified projected hit and assert source revision/digest, stream index, integer start PTS, exclusive end PTS and rational timebase survive unchanged. Include nontrivial PTS/timebase values; assert source-native PTS is never relabelled as player-relative seconds, any player-relative seek value requires an explicit validated mapping, an absent/invalid mapping yields unavailable seek, and no frame identity is derived by nominal-FPS multiplication. Reuse the `video_serving.py` projection as input; this does not launch a player or claim native playback qualification.
5. Add/execute failure injection for deadline/resource ceiling, encoder/worker error, late result, duplicate attempt, interrupted run, missing/extra/reordered frames/windows, tampered seal/vector/artifact, strict authority failure, and Personal Local object presented to Strict admission. Every negative must prevent retrieval eligibility; constructor count is zero for all preconstruction refusals.
6. Re-run the full workflow module and affected unit modules.

### Task 8 — Strict regression preservation and static checks

**Files:** only R276-owned production/tests/receipt paths. Do not edit existing Strict tests to make them pass.

1. Run the preserved R233 affected baseline plus R276 suites. The R233 receipt defines its baseline as all `tests/vip_fvs/unit/test_pilot_*.py` and `tests/vip_fvs/unit/test_video_*.py`, plus `tests/vip_fvs/integration/test_r228_pilot_readiness.py`, `tests/vip_fvs/integration/test_r231_pilot_lifecycle.py`, `tests/vip_fvs/integration/test_r233_qualified_pilot_lifecycle.py`, `tests/vip_fvs/integration/test_video_reference_cli.py`, `tests/vip_fvs/integration/test_video_retrieval_persistence.py`, and `tests/vip_fvs/integration/test_video_serving.py`. Run those exact selectors together with the two R276 integration modules using the command in the final block below. Preserve exact collection/output; distinguish inherited failures from introduced regressions.
2. Run `python -m compileall -q src/vip_fvs experiments/persistent_local_index` and `git diff --check`.
3. Run `bash scripts/verify-workspace.sh --feature-worktree --expected-head "$candidate_sha"` and `gitleaks git --no-banner --redact --log-opts='adc769806f22d392e6102294bb94045053cd5e95..HEAD' .` against the exact committed candidate. Retain `SKIPPED / NOT_OBSERVED` for unavailable reference-pack integrity.
4. Mechanically inspect Strict production entrypoints for unchanged signatures/check order, verify strict modules do not import Personal Local authority types, and verify no caller-provided loader injection is exposed outside tests.

### Task 9 — Receipt, exact-candidate review, and checkpoint

**Files:** create `docs/agent-runs/2026-12-09-r193-runtime-readiness/R276_PERSONAL_LOCAL_IMPLEMENTATION_AND_SYNTHETIC_QUALIFICATION_RECEIPT.md`.

1. Record design/plan commitments; exact changed paths; shared and profile-specific contracts; TDD RED/GREEN evidence; focused and affected regressions; constructor/encoding counts; synthetic resource observations; review disposition; implementation limits; next real-workload prerequisites; no-model/no-real-media boundary; exact commit/tree/parent; signature; receipt blob/hash; direct remote ref; canonical main observation.
2. Obtain one focused independent read-only review of the exact final candidate on a fresh isolated native Codex thread with GPT-6 Luna / Medium. Bind the review to the immutable candidate SHA and exact review scope.
3. Resolve concrete findings through a bounded repair; then perform one final exact-head verification. Do not loop reviewers.
4. Commit authorized paths only with the existing configured signing setup. Fetch origin and direct R193 ref again; require a fast-forward-safe non-force push to the R193 execution branch. Verify the remote readback and canonical main remains unchanged. No PR or canonical-main integration.

## Exact Verification Commands

Run from the clean R276 worktree with the project’s configured Python environment:

```bash
PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/unit/test_personal_local_video.py tests/vip_fvs/unit/test_personal_local_attempts.py -q
PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/unit/test_ordinary_v2_build.py tests/vip_fvs/unit/test_eg2_model_loader_ordinary_v2_build.py tests/vip_fvs/unit/test_ordinary_v2_output_evidence.py -q
PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/unit/test_video_serving.py tests/vip_fvs/integration/test_personal_local_workflow.py tests/vip_fvs/integration/test_personal_local_cli.py -q
PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/integration/test_video_retrieval_persistence.py tests/vip_fvs/integration/test_video_serving.py tests/vip_fvs/integration/test_local_v2_product_serving.py tests/vip_fvs/integration/test_eg2_runtime_persistence.py tests/vip_fvs/integration/test_personal_local_workflow.py tests/vip_fvs/integration/test_personal_local_cli.py -q
PYTHONPATH=src:experiments:tests/vip_fvs/unit:tests/vip_fvs/integration python -m pytest --import-mode=importlib -q tests/vip_fvs/unit/test_pilot_*.py tests/vip_fvs/unit/test_video_*.py tests/vip_fvs/integration/test_r228_pilot_readiness.py tests/vip_fvs/integration/test_r231_pilot_lifecycle.py tests/vip_fvs/integration/test_r233_qualified_pilot_lifecycle.py tests/vip_fvs/integration/test_video_reference_cli.py tests/vip_fvs/integration/test_video_retrieval_persistence.py tests/vip_fvs/integration/test_video_serving.py tests/vip_fvs/integration/test_personal_local_workflow.py tests/vip_fvs/integration/test_personal_local_cli.py
python -m compileall -q src/vip_fvs experiments/persistent_local_index
git diff --check
 gitleaks git --no-banner --redact --log-opts='adc769806f22d392e6102294bb94045053cd5e95..HEAD' .
bash scripts/verify-workspace.sh --feature-worktree --expected-head "$candidate_sha"
```

The four focused pytest commands are staged by dependency: new contracts, shared technical/persistence seams, retrieval/CLI composition, then the full affected baseline. The final R233 collection is derived from `R233_QUALIFIED_PILOT_IMPLEMENTATION_REPORT.md`; overlapping test counts must not be summed or treated as unique executions.

## Acceptance Criteria

1. Full explicit synthetic workflow completes with one fake construction, same runtime through build and query, and inspectable source-attributed retrieval.
2. All 17 minimum synthetic qualification requirements in the R276 Owner directive pass; all preconstruction refusals have zero constructor calls.
3. Consent invalidates on any source/workload/prepared input/order/PTS/runtime/operation/output/query/budget/resource/deadline/retention change.
4. Source bytes remain unchanged; ordered native temporal evidence survives persistence, result projection and PersonalLocalPlaybackLink construction with source-native and player-relative coordinate domains distinct.
5. Attempts are reserved before construction; replay, interruption, worker failure, deadline/resource breach, incomplete output, and failed independent integrity checks cannot publish queryable completion.
6. Personal Local receipts/artifacts are closed and profile-distinct; Strict admission rejects them, and Strict failure never dispatches Personal Local.
7. Personal Local code has no runtime dependency on signing, helper resolution, strict trust-status activation, or signed-grant verification.
8. Existing Strict tests pass unchanged and retain their original meaning; strict wrappers keep their authority checks and order.
9. Exact candidate independent review is resolved, required static/secret/workspace checks are reported accurately, and an R276 receipt records evidence limits.
10. Signed execution-branch checkpoint is remotely verified by fast-forward; canonical `main` remains unchanged. No real model/media/provider/Gate/production action occurs.

## R276 Original Synthetic Acceptance Traceability

Every row is owned by the listed task and is verified by the stated synthetic test or suite command. The expected result is an assertion from deterministic fixtures; classify that result as `MEASURED` (synthetic fixture). It does not establish real-model, real-media, production, authorization, or retrieval-quality behavior; those remain `NOT_OBSERVED`. Tests must preserve the original requirement wording and must not weaken existing Strict regressions.

| # | Original requirement | Owning task | Planned verification and expected observable result | Evidence class / limitation |
|---|---|---|---|---|
| 1 | Missing, cancelled, stale or mismatched consent refuses before construction. | 1–2 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/unit/test_personal_local_video.py tests/vip_fvs/unit/test_personal_local_attempts.py -q`; each refusal leaves constructor count at zero. | `MEASURED` synthetic; no live user-consent claim. |
| 2 | Acceptance-bearing configuration changes invalidate consent. | 1 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/unit/test_personal_local_video.py -q`; parameterized field changes reject the old consent digest before construction. | `MEASURED` synthetic; no production configuration claim. |
| 3 | Unsafe paths and altered or missing artifacts refuse. | 3–4 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/unit/test_ordinary_v2_build.py tests/vip_fvs/unit/test_ordinary_v2_output_evidence.py -q`; unsafe paths/artifact mismatch produce refusal and no eligible completion. | `MEASURED` synthetic filesystem fixtures; no hostile host-root claim. |
| 4 | Missing, extra or reordered frames and windows refuse. | 3, 7 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/integration/test_personal_local_workflow.py -q`; all inventory mutations refuse retrieval eligibility. | `MEASURED` synthetic; no real-media decoder claim. |
| 5 | Source bytes remain unchanged. | 7 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/integration/test_personal_local_workflow.py -q`; source digest and bytes before/after are identical. | `MEASURED` synthetic; no protected archive access. |
| 6 | Native PTS/timebase evidence survives persistence and result projection. | 3–5, 7 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/integration/test_personal_local_workflow.py -q`; exact stream, PTS interval and rational timebase match across persisted snapshot, projected hit and playback-link payload. | `MEASURED` synthetic; no native player behavior. |
| 7 | Model, processor and runtime commitments remain intact. | 1–3, 7 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/unit/test_eg2_model_loader_ordinary_v2_build.py tests/vip_fvs/integration/test_personal_local_workflow.py -q`; receipt/runtime identities match the pinned config and constructor record. | `MEASURED` with fake runtime only; actual model loading `NOT_OBSERVED`. |
| 8 | Constructor and encoding budgets are enforced. | 2–3, 7 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/unit/test_personal_local_attempts.py tests/vip_fvs/integration/test_personal_local_workflow.py -q`; over-budget attempts refuse and observed counts do not exceed limits. | `MEASURED` synthetic counters; no performance qualification. |
| 9 | Deadlines and sampled resource ceilings behave as specified. | 2–3, 7 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/integration/test_personal_local_workflow.py -q`; injected over-deadline/over-ceiling observations fail closed and no success receipt is published. | `MEASURED` injected observations; sampled RSS/MPS are not hard containment guarantees. |
| 10 | Duplicate and interrupted attempts cannot publish false success. | 2, 7 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/unit/test_personal_local_attempts.py tests/vip_fvs/integration/test_personal_local_workflow.py -q`; replay refuses and interrupted record stays ineligible. | `MEASURED` synthetic persistence; no arbitrary same-user/host-root threat claim. |
| 11 | Worker failure or incomplete output prevents retrieval eligibility. | 3–4, 7 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/integration/test_personal_local_workflow.py -q`; injected worker failure or incomplete inventory yields no eligible completion and query refuses. | `MEASURED` synthetic worker; no production worker supervision claim. |
| 12 | Independent output integrity verification precedes retrieval. | 4–5, 7 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/unit/test_ordinary_v2_output_evidence.py tests/vip_fvs/integration/test_personal_local_workflow.py -q`; tampered output is rejected before session opening/query. | `MEASURED` synthetic artifacts; no durable hostile-storage claim. |
| 13 | Personal artifacts cannot enter Strict Authority admission. | 4, 8 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/unit/test_ordinary_v2_output_evidence.py tests/vip_fvs/integration/test_personal_local_workflow.py -q`; Strict admission rejects Personal Local receipt/artifact schema. | `MEASURED` synthetic; no trust activation. |
| 14 | Strict failures cannot activate Personal Local. | 1, 5, 8 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/integration/test_personal_local_workflow.py tests/vip_fvs/integration/test_local_v2_product_serving.py -q`; strict refusal remains refusal and Personal Local constructor is not dispatched. | `MEASURED` synthetic fault injection; no operational authority claim. |
| 15 | Personal execution has no operational dependency on strict signing, helper resolution or trust-status activation. | 1–5, 8 | `rg -n 'SecureEnclave|SourceAuthorityHelper|OwnerKey|signed.grant|strict.trust' src/vip_fvs/personal_local_video.py tests/vip_fvs/unit/test_personal_local_video.py` (expected no production imports/calls), then `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/unit/test_personal_local_video.py tests/vip_fvs/unit/test_personal_local_attempts.py -q` (expected focused suite pass). | Static source evidence plus `MEASURED` synthetic; no helper invocation. |
| 16 | Existing affected Strict Authority regression tests preserve their original meaning and pass. | 8 | Exact combined R233/R276 selector in “Exact Verification Commands”; expected existing Strict cases pass unchanged, with inherited failures separately identified. | `MEASURED` local test run; no formal certification. |
| 17 | The combined synthetic workflow returns independently inspectable retrieval results through the intended shared technical seams. | 3–7 | `PYTHONPATH=src:experiments python -m pytest tests/vip_fvs/integration/test_personal_local_workflow.py -q`; query returns ranked source-attributed hits with independently verified artifacts and preserved native coordinates. | `MEASURED` synthetic; retrieval-quality/generalization and real media `NOT_OBSERVED`. |

The playback-link assertion in Task 7 covers the R275 design §8 requirement: it verifies exact source identity, stream, integer PTS interval and rational timebase through `build_personal_local_playback_link`; it distinguishes source-native coordinates from player-relative seek coordinates; it asserts explicit seek unavailability when mapping is absent or invalid; and it prohibits FPS-derived frame identity. It is synthetic projection evidence only, not player or desktop qualification.

## Six-Cycle Remediation Record

1. **Evidence:** The exact R275 §8 acceptance line requires temporal identity through playback-link construction. Source inspection found `video_serving.py` projected hits carry stream/PTS/timebase, but repository search found no current Python playback-link constructor. The original R276 directive supplies the exact 17-item minimum list now mapped above.
2. **Alternatives:** Reopening R275 or adding desktop/native playback work is unnecessary. Omitting link coverage would leave the R275 acceptance statement unverified. The bounded choice is one pure Personal Local projection payload using the existing verified hit and an optional explicit mapping.
3. **Authority:** The Architect authorized correction of this plan path only; product/test implementation remains held until plan acceptance. Strict Authority remains unchanged.
4. **Execution:** Task 5 owns the projection function and contract; Task 7 owns the vertical-slice assertion; no additional task, dependency, writable path, or agent is introduced.
5. **Adversarial review:** The test must reject absent/invalid mapping as unavailable, keep source PTS distinct from seek coordinates, preserve half-open bounds and rational timebase, and prohibit nominal-FPS frame inference. It makes no player or GUI claim.
6. **Verification:** The full traceability matrix covers all 17 source requirements with task, exact command, observable result and evidence limitation. Plan-only diff, type/dependency/ownership scan, independent exact-candidate review, signature verification and remote readback remain required before the terminal checkpoint.
