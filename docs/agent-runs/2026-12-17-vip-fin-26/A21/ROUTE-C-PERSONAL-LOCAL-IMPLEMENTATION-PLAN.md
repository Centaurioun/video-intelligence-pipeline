# VIP-FIN-26 A21 Route C Personal Local implementation plan

**Status:** A21 baseline implementation exists; VIP-RUL-205 activates A21-C2 within a bounded generated/model-free scope. Acceptance remains pending actual producer-path evidence. No EG2 runtime, protected model asset, real source, provider, or operational execution is authorized or used.

**Task/run/lane:** VIP-FIN-26 / A21 / CLI multi-source operator mapping. Native existing A21 thread `01a283dc-f0d4-76c3-ad85-fd1f83a30b25`.

**Base:** branch `codex/vipfin26-a21-20261217`, commit `f0f2238a063a93f9da214907b0abcf28aef00896`, tree `ce1215cff5d84610b30f021184eeadf0d40f01bb`.

**Authority:** VIP-RUL-205 authorizes the bounded A21-C2 implementation and generated/model-free actual-producer verification. It does not authorize protected EG2 runtime, real-source, provider, production, or operational execution. No A11 conversion, shared contract edit, dual-index, or implicit authorization inheritance is permitted.

## Outcome and architecture

Provide a bounded Personal Local Route C operator contract for one declared library context. A batch proposal pins the selected folder/source identities, inventory revision, Personal Local profile, output destination, resource limits, and retention. The operator inspects every candidate, previews exact coverage and estimated cost/reuse, obtains one explicit consent for the bounded batch, observes producer events without inventing progress, verifies accepted Personal Local members, publishes a snapshot, and later reopens and searches that snapshot using its separately authorized query session.

The index route is `PERSONAL_LOCAL_VIDEO_WINDOW` only. A11 semantic generations and Personal Local video-window snapshots remain different contracts. Do not transfer generation identity, membership, authorization, query scores, or evidence between them. One library context has one route. Reprocessing is disclosed and counted; no A11 index reuse is claimed.

For the authorized A21-C2 acceptance slice, generated sources pass through the actual Personal Local producer using a deterministic test-only runtime/encoder seam. One pinned batch grant and the existing per-attempt reservation/completion/failure records provide continuity; no separate database, queue, scheduler, or generic workflow engine is introduced. Complete preflight validates all ordered source-to-preview identities, temporal/stream evidence, profile and limits before any producer starts. Continuation revalidates identity and authorization immediately before use, reuses completed members, accounts for prior durable encoding attempts against the original budget, and restarts an interrupted source under a fresh attempt only while the unchanged grant still covers it.

## Existing contract seams and hard gaps

- **Source proposal:** `source-select` in `src/vip_fvs/cli.py` records literal locators but does not inspect a folder. `source_adapter.py` preserves inventory/source identity but does not supply the complete batch operator flow.
- **Producer:** `run_personal_local_video_workflow` in `src/vip_fvs/personal_local_video.py` executes one prepared workload. The extension derives existing delegated per-attempt consent from one immutable batch grant, reports observed lifecycle/window events, and preserves the ordinary controlled runtime path. Recovery means batch continuation with completed-member reuse and a safe per-source restart, not mid-source encoding continuation.
- **Member publication and query:** `publish`, `inspect`, `preview`, and `query` in `src/vip_fvs/cli_personal_local_library.py` use A12-verified Personal Local member records, immutable snapshot identity, and a separately snapshot/runtime-bound query authorization.
- **Resolved gap H1 — batch consent:** a canonical batch grant binds proposal digest, ordered source preview identities, distinct attempt IDs, producer profile and limits. Per-source invocation derives `PersonalLocalConsentRecord.create_delegated(...)`; the ordinary attempt reservation still consumes and validates it.
- **Resolved gap H2 — observed lifecycle/recovery:** a producer callback reports actual start, per-window completion and terminal events, attributed to source/revision/attempt. Completed-member reuse requires independent terminal and completion verification. An interrupted source gets a new attempt under the still-valid grant; no partial-window continuation is claimed.
- **Remaining qualification gap H3 — live folder inspection and estimate:** the A21 CLI seam has no proven safe folder scanner, format eligibility inventory, or aggregate cost estimator. Generated fixtures can test deterministic candidate statuses and honest estimates, but cannot establish real-source behavior. This does not block the RUL-205 generated/model-free producer acceptance slice.

The generated acceptance does not qualify real folder inspection, estimates, or operational product use. No new shared contract is edited.

## Alternatives and disposition

| Alternative | Decision | Reason / reconsideration trigger |
|---|---|---|
| Direct A11 semantic-generation reuse as A12 Personal Local members | Reject | Generation, compatibility, artifact, temporal, completion and authorization contracts differ. Reopen only after a verified common member/generation contract preserves both identities and evidence. |
| Evidence-preserving adapter from A11 output | Reject | A11 cannot establish A12's Personal Local attempt, window, completion, seal, retention or authorization evidence. Reopen only with a separately approved, verifiable derivation contract. |
| A11 plus Personal Local dual indexing or score fusion | Reject | Repeats decode/embed/index work and joins incomparable score/generation semantics. Reopen only under explicit product decision and measured cost/quality evidence. |
| Treat one `personal-local-run` as complete folder onboarding | Reject | It handles one workload and does not provide aggregate folder coverage/cost. The bounded operator invokes the same producer for each member under one pinned grant. |
| Personal Local only per library context | Select | Keeps one explicit producer and evidence model, with repeat processing disclosed. RUL-205 closes H1/H2 for generated/model-free acceptance; real folder operation remains unqualified on H3. |

## Exact implementation and test paths

The original A21 packet owns the earlier paths; VIP-RUL-205 adds these exclusive A21-C2 paths:

- Existing Personal Local producer and event seam: `src/vip_fvs/personal_local_video.py`.
- Batch consent orchestration and verified library consumer: `src/vip_fvs/cli_personal_local_library.py`.
- Generated actual-producer acceptance: `tests/vip_fvs/integration/test_personal_local_library_cli.py`.
- Producer contract unit coverage: `tests/vip_fvs/unit/test_personal_local_video.py`.

Do not modify `src/vip_fvs/cli.py`, A11/A12 implementation or tests, shared schemas/contracts, desktop Bridge/Swift, MCP startup, dependencies, runtime/provider/model files, or product plans. Do not add a queue, database, general scheduler, background service, or cross-route adapter. No concurrent writer may touch these same paths.

## Implementation tasks authorized by VIP-RUL-205

1. **Freeze a generated batch proposal.** Add deterministic request validation for one route, chosen fixture set, inventory revision, profile, output destination, limits and retention. Reject malformed, duplicate, unsupported, unavailable, or unbounded inputs without invoking a producer. Preserve each fixture occurrence as its own source identity.
2. **Inspect and preview.** Produce explicit per-fixture status and reason, exact included/excluded coverage, expected repeated processing, and an estimate bound to the proposal digest. The result is a preview, not a measured receipt. Any scope/profile/destination/limit/retention change invalidates it.
3. **Gate consent.** Pin one affirmative grant to the entire bounded proposal and ordered previews. Derive existing delegated consent records with distinct attempt IDs and the batch grant digest in the authorization reference. Preserve the ordinary per-source attempt reservation and consent checks.
4. **Observe the actual producer.** Call `run_personal_local_video_workflow` with a test-only checked synthetic runtime in generated acceptance. Report only actual producer start/window completion/terminal events. Interruption between sources leaves an incomplete attempt; continuation verifies the original grant, reuses only verified completed members, and starts the interrupted source with a new grant-covered attempt.
5. **Verify and publish accepted members.** Feed only generated test member records through the existing A12 verifier/publisher. Preserve accepted/rejected dispositions and missing coverage. Do not fabricate A12 member records from A11 output.
6. **Reopen and query.** Exercise the existing Personal Local snapshot inspect/preview/query consumer using generated records and doubles. Assert snapshot and query digests, exact source bindings, source-native PTS/timebase, evidence class and binding eligibility. No rebuild on reopen.
7. **Review boundary and stop.** Run the assigned focused producer-unit and CLI integration tests with the existing shared read-only interpreter and local import path. Inspect only the authorized paths and report generated vs unobserved behavior. No protected runtime or real-source operation follows.

The assigned focused command is:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts:tests/vip_fvs/unit:tests/vip_fvs/integration /Users/yusuf/.codex/worktrees/211e/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib -q -p no:cacheprovider tests/vip_fvs/integration/test_personal_local_library_cli.py tests/vip_fvs/unit/test_personal_local_video.py
```

Focused unit and CLI integration tests have been run during implementation; the current result is recorded in the execution receipt. The actual multi-source producer acceptance is still pending until its end-to-end generated test traverses the producer, interruption/restart, verified publication, reopen, and search.

## Acceptance and stop conditions

The limited A21 candidate can pass only if generated tests prove the actual Personal Local producer path for at least two generated sources: one explicit batch grant, distinct attributed attempts, observed producer progress, interruption between sources, validated grant on restart, completed member reuse without re-encoding, safe new attempt for interrupted member, verified publication, persistent reopen/search, and refusal on stale source/profile/limits. A11 conversion, dual index, implicit auth inheritance, score equivalence and background scheduling remain absent.

Stop and return a contract delta if implementation requires a new shared schema or persistence system, A11/A12 mapping, a change to A12 validation, protected runtime/source/provider execution, writes outside the exact authorized paths, or any authority not listed above. No partial test result qualifies real folder operation. Descendants that consumed a changed contract must be marked `STALE_IN_FLIGHT` and reconciled before integration.

## VIP-RUL-205 A21-C2 executable extension plan

**Frozen architecture:** keep the existing Personal Local video-window producer and A12 verified publisher. One frozen batch proposal is approved once. Its consent binds the exact source/revision/occurrence set, producer profile and preview, resource/output limits, distinct per-source attempts, and continuation/reuse conditions. Derive per-source authorization through the existing `PersonalLocalConsentRecord` checks; never bypass the per-source construction gate. Expose only observed producer start/window-completion/terminal events. Deterministic encoder injection is for generated tests and may not change the ordinary controlled runtime default or permit silent substitution.

**Recovery:** completed source members are required to be revalidated and reused without re-encoding. Batch continuation after a later source interruption is required under the original valid proposal/grant and remaining limits. The interrupted source may restart safely under a new attributable attempt where existing producer attempt rules permit; do not label that as mid-source resume. Mid-source per-window continuation is conditional on existing durable support. Keep `resume_video_finalization` limited to its existing post-build role; do not add a checkpoint engine or parallel journal.

**Exact implementation ownership under RUL-205:** production writes are limited to `src/vip_fvs/personal_local_video.py` and `src/vip_fvs/cli_personal_local_library.py`; integration writes to `tests/vip_fvs/integration/test_personal_local_library_cli.py`; focused unit writes may use the already recorded exact file `tests/vip_fvs/unit/test_personal_local_video.py`. No other file is authorized by this extension.

**TDD sequence:**

1. Add failing contract tests for immutable proposal/consent binding, distinct source attempts, event identity, changed proposal/profile/limits refusal, completed-member reuse, and terminal publication admission.
2. Add a generated integration test that traverses first-use proposal, one explicit consent, at least two calls through `run_personal_local_video_workflow`, actual observed progress, interruption between sources, process restart, first-source reuse, second-source safe restart under a distinct attempt, verified publish, reopen and query.
3. Add the narrow producer event callback and test-only deterministic runtime injection to the existing producer. Keep the default controlled EG2 loader unchanged. Exercise generated integration only through the checked synthetic runtime; never load/run EG2.
4. Implement only the operator orchestration and existing admission/persistence reuse needed for that test. Refuse invalid/stale bounds and inconsistent attempt/completion records before publication. Do not add new persistence unless existing artifacts are insufficient; return an exact path delta for adjudication in that case.
5. Re-run the focused producer unit and CLI integration suites with the shared read-only interpreter and worktree-local import path; verify imported module `__file__` values, `git diff --check`, receipt and exact candidate.

**Acceptance evidence:** actual existing Personal Local producer function calls (not an injected fake producer), generated sources, deterministic encoder injection, one consent, separate attributed attempts, real producer observations, process interruption between sources, reuse of a completed source without a second encoding, safe restart of the interrupted source, and A12 verified publication/reopen/query. Per-window progress may be emitted only for observed producer-completed windows. Keep unsupported finer recovery explicit.

## Dependencies and downstream handoffs

- **A11:** producer contract is `multi_source_index.py`; incompatible with Personal Local, and not used by this route.
- **A12:** provides Personal Local snapshot/member/session consumer. A21 emits only accepted A12 members and exact snapshot identity; A21 does not weaken A12 validation.
- **A22:** needs A12, A21, B12 and C11. It receives exact route, batch scope, coverage/cost receipt and published snapshot. Release R build/admission remains separately authorized.
- **B22:** consumes snapshot-bound retrieval behavior and must preserve score semantics, provenance, PTS/timebase and missing-source states. No A11 score comparison.
- **D21/D22:** consume a stable capability/status contract for browse, preview, search, inspect and reopen; A21 changes neither Bridge nor Swift. UI composition and stale-response handling stay with D21/D22.
- **E12:** direct/MCP parity compares the same Personal Local snapshot, runtime profile, original query and tie rules under E12's release. No AI rewrite or implicit auth inheritance is introduced here.

Any amendment changing these consumed surfaces makes running descendants `STALE_IN_FLIGHT` until their exact contract fingerprints are reconciled.

## Method record: brainstorming, writing plan, six cycles

The configured Superpowers files were not available at the expected locations: `/Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/brainstorming/SKILL.md` and `/Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/writing-plans/SKILL.md` both returned absent. Therefore this record does not claim conformance to those installed skill instructions. The repository's existing `docs/agent-runs/2026-12-09-r182-trusted-startup-plan/PLAN.md` provides the documented alternatives/task-plan pattern; `docs/agent-runs/run-20261025-g0-1-4-git-anchor-portability/SIX_CYCLE_REFINEMENT.md` documents cumulative six-cycle refinement. The following six cycles apply those in-repo examples, without inventing unavailable skill steps.

| Cycle | Challenge | Decision / refinement |
|---|---|---|
| 1 — Outcome and evidence | The initial A21 task appeared to map a synthetic multi-source CLI directly into Personal Local. | Separate Route C from A11 completely; use only the persistent Personal Local video-window route and existing A12 consumer. Do not claim real folder eligibility or completion. |
| 2 — Alternatives and reuse | Direct reuse, adapter, dual index, single-source run, or Personal Local-only route. | Reject direct reuse, adapter, dual indexing/score fusion, and treating a single invocation as folder onboarding. Select one Personal Local route per context, with repeats disclosed. |
| 3 — Identity and consent | A batch needs one consent while the current producer binds consent to one preview and attempt. | Freeze a full proposal identity (source/inventory revision, profile, destination, limits, retention) and require verifiable batch-to-attempt coverage. Current contract cannot express it; fail closed and hold connected execution. |
| 4 — Ownership and dependencies | New scheduler, database, or shared contracts could hide incompatible A11/A12 ownership. | Bound A21 to the four assigned module/test paths. Prohibit queue/database/general scheduler and shared schema edits. Keep A11/A12, A22/B22/D21/D22/E12 ownership separate. |
| 5 — Failure and evidence | Coordinator progress could be mistaken for producer progress; retries could exceed scope. | Record only observed generated producer events/receipts. Current producer has only terminal output and no resume operation; report progress unavailable, do not automatically retry, and require valid limits before any resume. |
| 6 — Freeze and release | A task-local design might be misread as authorization for real folder processing. | Freeze a generated-fixture-only plan. Conditional release is limited to deterministic fake orchestration and fail-closed capability tests; live folder operation remains blocked pending consent/event/recovery contract. No product execution is authorized by this document. |

## Freeze receipt

Docs-only candidate paths: this plan and `docs/agent-runs/2026-12-17-vip-fin-26/A21/ROUTE-C-PERSONAL-LOCAL-CONTRACT-AMENDMENT.md`. Required final record after the signed commit: exact commit/tree, document digests, signing verification result, and implementation-release disposition. Do not push.
