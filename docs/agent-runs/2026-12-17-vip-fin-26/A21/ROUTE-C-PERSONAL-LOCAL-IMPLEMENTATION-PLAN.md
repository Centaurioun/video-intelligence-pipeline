# VIP-FIN-26 A21 Route C Personal Local implementation plan

**Status:** docs-only plan; conditional release is limited to generated fixtures and deterministic/model-free doubles. No source implementation has started. Live folder-to-producer operation remains blocked by missing batch-consent binding, producer progress events, and resume capability.

**Task/run/lane:** VIP-FIN-26 / A21 / CLI multi-source operator mapping. Native existing A21 thread `01a283dc-f0d4-76c3-ad85-fd1f83a30b25`.

**Base:** branch `codex/vipfin26-a21-20261217`, commit `f0f2238a063a93f9da214907b0abcf28aef00896`, tree `ce1215cff5d84610b30f021184eeadf0d40f01bb`.

**Authority:** RUL-197 permits this amendment and plan, then conditional A21 work only within the bounded generated/model-free scope. It does not authorize real-source, model/provider, runtime, production, or operational execution. No A11 conversion, shared contract edit, dual-index, or authorization inheritance is permitted.

## Outcome and architecture

Provide a bounded Personal Local Route C operator contract for one declared library context. A batch proposal pins the selected folder/source identities, inventory revision, Personal Local profile, output destination, resource limits, and retention. The operator inspects every candidate, previews exact coverage and estimated cost/reuse, obtains one explicit consent for the bounded batch, observes producer events without inventing progress, verifies accepted Personal Local members, publishes a snapshot, and later reopens and searches that snapshot using its separately authorized query session.

The index route is `PERSONAL_LOCAL_VIDEO_WINDOW` only. A11 semantic generations and Personal Local video-window snapshots remain different contracts. Do not transfer generation identity, membership, authorization, query scores, or evidence between them. One library context has one route. Reprocessing is disclosed and counted; no A11 index reuse is claimed.

For the authorized A21 implementation slice, all sources/producers are generated fixtures and deterministic/model-free doubles. A minimal file-backed batch proposal/result under the operator-selected output destination may preserve the frozen scope and observed receipts; it is not a queue, database, scheduler, or authority record. Any resume path must first revalidate all pinned bounds. Added/rebuilt sources, profile changes, or invalid limits require a revised proposal and fresh explicit consent.

## Existing contract seams and hard gaps

- **Source proposal:** `source-select` in `src/vip_fvs/cli.py` records literal locators but does not inspect a folder. `source_adapter.py` preserves inventory/source identity but does not supply the complete batch operator flow.
- **Producer:** `personal-local-preview` and `personal-local-run` in `src/vip_fvs/cli.py` execute one prepared workload. Its consent is pinned to that preview and one attempt. Its output includes terminal success/refusal summaries but no progress event stream and no exposed resume command.
- **Member publication and query:** `publish`, `inspect`, `preview`, and `query` in `src/vip_fvs/cli_personal_local_library.py` use A12-verified Personal Local member records, immutable snapshot identity, and a separately snapshot/runtime-bound query authorization.
- **Hard gap H1 — batch consent:** one consent per batch with each producer invocation demonstrably covered cannot be represented by the existing one-preview/one-attempt consent contract. Do not synthesize consent children or treat an operator click as unbounded authorization. The generated implementation must fail closed on missing batch-to-attempt binding.
- **Hard gap H2 — observed producer lifecycle:** the existing producer provides no intermediate progress stream or resume API. Report `PROGRESS_NOT_OBSERVED`; do not fabricate percentages. The generated implementation may test observed start/return/interruption events from a fake producer. Do not advertise connected live progress or resume.
- **Hard gap H3 — live folder inspection and estimate:** the A21 CLI seam has no proven safe folder scanner, format eligibility inventory, or aggregate cost estimator. Generated fixtures can test deterministic candidate statuses and honest estimates, but cannot establish real-source behavior.

These gaps block a usable live folder-to-search product route. Resolving them may require a separately authorized consent/event/recovery contract and may stale descendants. A21 will not edit those shared contracts.

## Alternatives and disposition

| Alternative | Decision | Reason / reconsideration trigger |
|---|---|---|
| Direct A11 semantic-generation reuse as A12 Personal Local members | Reject | Generation, compatibility, artifact, temporal, completion and authorization contracts differ. Reopen only after a verified common member/generation contract preserves both identities and evidence. |
| Evidence-preserving adapter from A11 output | Reject | A11 cannot establish A12's Personal Local attempt, window, completion, seal, retention or authorization evidence. Reopen only with a separately approved, verifiable derivation contract. |
| A11 plus Personal Local dual indexing or score fusion | Reject | Repeats decode/embed/index work and joins incomparable score/generation semantics. Reopen only under explicit product decision and measured cost/quality evidence. |
| Treat one `personal-local-run` as complete folder onboarding | Reject | It handles one workload, does not provide exact folder coverage/cost, and pins consent to one preview/attempt. Reopen if product scope is expressly narrowed to one source per library context and per-run consent. |
| Personal Local only per library context | Select | Keeps one explicit producer and evidence model, with repeat processing disclosed. Live operation stays blocked until H1–H3 are resolved. |

## Exact implementation and test paths

Only these exclusive A21 paths may be changed after the parent activates implementation:

- Orchestration and generated operator flow: `src/vip_fvs/cli_multi_source.py`.
- Existing Personal Local snapshot publication/inspect/preview/query operator mapping: `src/vip_fvs/cli_personal_local_library.py`.
- Generated operator tests: `tests/vip_fvs/integration/test_multi_source_operator.py`.
- Personal Local CLI tests: `tests/vip_fvs/integration/test_personal_local_library_cli.py`.

Do not modify `src/vip_fvs/cli.py`, A11/A12 implementation or tests, shared schemas/contracts, desktop Bridge/Swift, MCP startup, dependencies, runtime/provider/model files, or product plans. Do not add a queue, database, general scheduler, background service, or cross-route adapter. No concurrent writer may touch these same paths.

## Implementation tasks (only after parent releases the candidate)

1. **Freeze a generated batch proposal.** Add deterministic request validation for one route, chosen fixture set, inventory revision, profile, output destination, limits and retention. Reject malformed, duplicate, unsupported, unavailable, or unbounded inputs without invoking a producer. Preserve each fixture occurrence as its own source identity.
2. **Inspect and preview.** Produce explicit per-fixture status and reason, exact included/excluded coverage, expected repeated processing, and an estimate bound to the proposal digest. The result is a preview, not a measured receipt. Any scope/profile/destination/limit/retention change invalidates it.
3. **Gate consent.** Test refusal before producer invocation. Accept consent only when it is explicitly pinned to the entire bounded proposal. If no approved verifiable batch-to-attempt mapping is available, return a stable missing-capability refusal. Do not manufacture one-attempt Personal Local consent records from a batch click.
4. **Observe generated producer doubles.** Drive a sequence of deterministic fake producer events and record their actual states, attempts, per-source terminal outcomes and interruptions. Report progress only at observed member/event boundaries. Interruption yields an actionable recovery state and no automatic retry. Resume tests must reject invalid limits or changed profile/source scope; no live resume is wired without existing producer support.
5. **Verify and publish accepted members.** Feed only generated test member records through the existing A12 verifier/publisher. Preserve accepted/rejected dispositions and missing coverage. Do not fabricate A12 member records from A11 output.
6. **Reopen and query.** Exercise the existing Personal Local snapshot inspect/preview/query consumer using generated records and doubles. Assert snapshot and query digests, exact source bindings, source-native PTS/timebase, evidence class and binding eligibility. No rebuild on reopen.
7. **Review boundary and stop.** Run the assigned focused test command, inspect only the four authorized paths, and report synthetic vs unobserved behavior. Stop at generated/model-free qualification; no runtime inference or real-source operation follows.

The assigned focused command is:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts /tmp/vipfin26-a11-py313/bin/python -m pytest -q -p no:cacheprovider tests/vip_fvs/integration/test_multi_source_operator.py tests/vip_fvs/integration/test_personal_local_library_cli.py
```

Tests have not been run for this docs-only plan.

## Acceptance and stop conditions

The limited A21 candidate can pass only if generated tests prove: deterministic batch proposal identity; exact source/inventory/profile/destination/limits/retention binding; explicit eligible/unsupported/unavailable statuses; honest coverage/cost/reuse and progress reporting; no producer call on refusal or stale scope; each observed fake invocation maps to the explicit batch consent or fails closed; interruptions do not publish success or trigger retry; resume refuses invalid bounds; A12 verifies every published member; reopen/search preserves snapshot identity, evidence class and PTS/timebase; and A11 conversion, dual index, implicit auth inheritance, score equivalence and background scheduling are absent.

Stop and return a contract delta if implementation requires a new shared consent schema, producer event API, live resume API, A11/A12 mapping, change to A12 validation, source/runtime/model/provider operation, writes outside the four paths, or any authority not listed above. No partial test result can qualify the live folder workflow. Descendants that consumed a changed contract must be marked `STALE_IN_FLIGHT` and reconciled before integration.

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
