# Gate-0 Execution Review Lane Memo — Policy/Provenance

## Lane envelope

- Run/lane: `run-20260912-gate0-execution-review/policy-provenance`
- Governing issue: `#7` (bounded Gate-0 implementation-plan execution review)
- Model/reasoning: `gpt-5.6-luna`, medium; no delegation
- Worktree: `/Users/yusuf/.codex/worktrees/d110/video-intelligence-pipeline`
- Branch: detached isolated lane; not `main`
- Exact base SHA: `d99249c5e386b2c84014e1b7164b0e6661054648`
- Write mode: `REVIEW_ONLY`; this memo is the only permitted write path
- Assigned scope: policy/security/zero-egress, identity/provenance, retention/tombstones, failure/retry/rollback, source immutability, secrets, provider neutrality, and `NOT_OBSERVED` discipline

## Authority and evidence boundary

Read: `AGENTS.md`, `docs/INDEX.md`, `docs/audits/GATE0_IMPLEMENTATION_PLANNING_TASK.md`, `docs/implementation-spec-v1.1.md`, `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`, `docs/architecture/CANONICAL_CONTRACTS.md`, the orchestrate skill, the available implementation-planning skill, `docs/plans/2026-09-12-gate0-implementation.md`, and the prior policy/security and final-red-team lane memos.

The current plan is explicitly planning-only and preserves the local-only, provider-neutral, source-immutable boundary (`docs/plans/2026-09-12-gate0-implementation.md:3-9, 19-26, 120-140`). Current runtime enforcement, corpus/model feasibility, FFmpeg behavior, real-archive results, and provider/network behavior remain `NOT_OBSERVED`; no implementation, test, media, model, provider, or network operation was performed in this lane.

## Positive controls verified

1. **Scope and provider neutrality — PASS at plan level.** The plan prohibits cloud/provider dispatch, ASR, VDF, vector services, UI, scheduler, Drive materialization, editing/rendering, archive-scale indexing, and later-gate artifacts (`:7, 43, 90, 120, 126, 140, 182, 205`). The offline semantic arm is described as one locally selected arm with no cloud fallback (`:90-92`).
2. **Source immutability and provenance shape — PASS, with a completeness gap below.** Source preservation, occurrence/revision/content identity, policy references, digests, immutable attempts, atomic publication, and no source deletion/rewriting are named (`:66-68, 108-110`). The 13-artifact owner table and no-independent-duplicate rule are explicit (`:26, 60, 172-178`).
3. **Zero-egress boundary — PASS at plan level.** The supported launcher is Linux `bwrap --unshare-net --die-with-parent`; there is no host-network, DNS/proxy, loopback, or process-local fallback (`:22`). T04 and the authoritative matrix require child inheritance, DNS/proxy denial, zero-byte accounting, and no-provider checks (`:76-80, 159, 166-168`). This remains a future synthetic/static proof, not runtime evidence.
4. **Retention and rollback shape — PASS, with test-specific gaps below.** The five retention classes, policy-driven fields, closed invalidation membership digest, state sequence, idempotency key, quarantine/tombstone constraints, and source immutability are named (`:106-110, 164, 168`). This aligns with the normative spec (`docs/implementation-spec-v1.1.md:216-248, 373-398`).
5. **Evidence discipline — PASS.** The plan repeatedly states that static/synthetic checks must not be presented as FFmpeg, model-quality, corpus-feasibility, performance, thermal, or production evidence (`:9, 114, 140, 168`). `NOT_OBSERVED` is preserved for missing runtime/host/thermal facts (`:114`).

## Findings requiring disposition

### P1 — HIGH: two-authorization boundary is not an explicit construction/test invariant

The current plan separates discovery authorization in T02 from policy/egress preflight in T04, but it does not state the required sequence and deny cases with the precision of the contract: discovery may authorize only `DISCOVER/HASH/PROBE`; processing requires a separate revision-bound effective policy `ALLOW`; no governed cache/projection read may occur without revalidation. The plan says “using only already-local authorized inputs” and “effective ALLOW checks,” but a competent implementer could collapse these into one authorization object (`:64-80`). The spec requires the separation and revalidation (`docs/implementation-spec-v1.1.md:124-129, 218-222`).

**Recommendation:** add a T02/T04 handoff invariant and owned oracle covering missing, expired, revoked, purpose-mismatched, artifact-mismatched, and digest-mismatched decisions; assert that discovery authorization alone cannot authorize frames, embeddings, derived storage, cache reads, or projections. Disposition: `NEEDS_WORK` unless added to the canonical plan/matrix.

### P2 — HIGH: retry/interruption equivalence and target-conservation behavior are under-specified in T09

T09 names “one unchanged transient-I/O retry,” `retry_of`, sealed attempts, and terminal target dispositions, but does not define “unchanged,” the second-failure exit behavior, interrupted-stage behavior, or changed-input behavior in the task card or its owned matrix (`:106-110, 164`). The normative spec does define these: same input/config/tool/environment digests, target set, and error class; second failure exit 40; interruption as `PARTIAL` with a sealed ledger and resumable new attempt; changed inputs/config/policy start a new run (`docs/implementation-spec-v1.1.md:207-214, 406-413`). A broad “retry equivalence” test label leaves materially different implementations possible.

**Recommendation:** add a T09 retry matrix with exact RED/GREEN cases for unchanged transient retry, changed digest/target/error denial, second failure exit 40, interruption/resume, and disjoint complete `planned = succeeded + failed + omitted + quarantined` accounting. Disposition: `NEEDS_WORK`.

### P3 — MEDIUM: rollback failure-injection and read-denial cases are named only generically

The plan gives the state sequence and asks for “rollback replay” and “retention transitions,” but does not require failure injection at each transition, cleanup failure remaining `CLEANUP_PENDING`, read denial while rollback is incomplete, already-quarantined idempotence, or an explicit assertion that rollback never writes the source locator (`:108-110, 164`). These are normative obligations (`docs/implementation-spec-v1.1.md:224-228, 383-398`) and were also the prior policy lane’s concrete remedy.

**Recommendation:** enumerate the transition guards and failure-injection oracle in T09, including repeated rollback returning the existing event/state without a divergent event. Disposition: `NEEDS_WORK` or explicitly mark the matrix oracle as covering each named case.

### P4 — MEDIUM: tombstone/privacy schema is not fully assigned to an exact oracle

The plan requires tombstones to be non-searchable and to exclude raw payload, pixels, query text, credentials, and unauthorized locators, but does not enumerate the required tombstone fields (deleted artifact/revision, parents, permitted digest/byte count, reason, policy/retention refs, deletion time, producer/run/attempt, schema version, rebuildability) or the access-controlled post-expiry read surface (`:110`). The spec does (`docs/implementation-spec-v1.1.md:229-238`).

**Recommendation:** make the T09 tombstone oracle assert the complete field set, policy-controlled omission of digest/byte count/locator where required, non-searchability, access control, and negative payload/query/credential tests. Disposition: `NEEDS_WORK`.

### P5 — MEDIUM: secret/redaction coverage is not explicit enough across all artifact surfaces

T04 and the verifier commands require `--secrets` and `--redaction`, but the plan does not enumerate environment/config values, exception text, ffprobe output, locators, stderr/control events, generated artifacts, staged diff, and model/runtime diagnostics as separate redaction surfaces, nor does it state that scanner/redactor uncertainty is a hard fail (`:78, 148-149, 166`). The normative security contract covers these sources and fail-closed behavior (`docs/implementation-spec-v1.1.md:241-248`).

**Recommendation:** expand the T04/verifier oracle to inject sentinel secrets through each named surface and require absence after redaction; scanner uncertainty or redactor failure must emit `SECRET_SCAN` and prevent stage success. Preserve the distinction between a current scan result and historical absence. Disposition: `NEEDS_WORK`.

### P6 — LOW: artifact-envelope provenance fields are named but not made a cross-artifact acceptance invariant

T01 names artifact envelopes, digests, foreign keys, and unknown-field rejection (`:60`), and T09/T10 name policy/retention and attempt identity. However, the plan does not explicitly require every published derived artifact to reject absent or mismatched `producer_attempt_id`, input artifact references, policy decision, retention class, availability state, and source-revision closure. The spec makes this construction-level provenance requirement (`docs/implementation-spec-v1.1.md:91-99, 288-301`).

**Recommendation:** add a T01/T09 cross-artifact provenance oracle and verifier check; no record should become rank/evaluation input without resolving the source revision, producer attempt, applicable policy, retention class, and availability. Disposition: `NEEDS_WORK`.

## NOT_OBSERVED / non-findings

- No current runtime or child-process network enforcement was observed; plan-level bwrap and sentinel obligations are not proof.
- No real corpus, source media, model weights, provider endpoint, cloud egress, performance, thermal/resource, or frame-accuracy result was observed.
- No source mutation, secret exposure, generated runtime artifact, or later-gate leakage was performed or observed in this review.
- Provider status fields and invocation seams must not be interpreted as cloud-provider use; the plan correctly treats the semantic arm as local/offline and provider-neutral.

## Checks run

- `pwd; git rev-parse --show-toplevel; git branch --show-current; git rev-parse HEAD; git status --short --branch`: worktree is `/Users/yusuf/.codex/worktrees/d110/video-intelligence-pipeline`, detached isolated lane, HEAD exactly `d99249c5e386b2c84014e1b7164b0e6661054648`, no pre-existing changes shown.
- Targeted `rg`/`nl` reads over `docs/INDEX.md`, the planning task, current plan, implementation spec, and prior policy/red-team memos.
- Read the orchestrate skill and available implementation-planning skill; no implementation skill was invoked for production work.
- No media, model, provider, network, or runtime command was used.

## Recommended disposition

`GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK` for this policy/provenance lane. The architecture and boundary choices are sufficiently constrained, and the plan has correctly carried forward the prior security remedies at a high level. Execution review should remain open until P1–P6 are made exact task/matrix/verifier obligations; these are bounded plan clarifications and do not require a new architecture decision.

## Compact handoff envelope

- status: `NEEDS_WORK`
- lane: `policy-provenance`
- branch/base: detached isolated lane / `d99249c5e386b2c84014e1b7164b0e6661054648`
- memo: `docs/agent-runs/run-20260912-gate0-execution-review/lanes/policy-provenance.md`
- changed paths: memo only
- verdict: `GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK`
- blockers: explicit two-authorization invariant; exact retry/interruption matrix; rollback transition failure injection; tombstone field/privacy oracle; fail-closed secret-surface coverage; cross-artifact provenance invariant
- runtime evidence: `NOT_OBSERVED`
