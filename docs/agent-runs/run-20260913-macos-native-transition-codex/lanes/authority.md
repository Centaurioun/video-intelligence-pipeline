# Authority lane memo

## Mandatory preflight tuple

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260913-macos-native-transition-codex/authority
branch=agent/run-20260913-macos-native-transition-codex/authority
base_sha=805e1e555185c3bde97e7a2cfe2b8efd31718465
head_sha=805e1e555185c3bde97e7a2cfe2b8efd31718465
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-macos-native-transition-codex/lanes/authority.md
```

Preflight result: PASS. The observed branch, worktree, and starting SHA match the assigned lane contract; this memo is the sole permitted write path.

## Run/lane/task identity

- Run/lane: `run-20260913-macos-native-transition-codex/authority`
- Task: Cycle 1 authority/user-intent reconstruction for a possible native-Mac transition.
- Model/reasoning: `gpt-5.6-luna` / `medium` (assigned repository policy).
- Base and starting SHA: `805e1e555185c3bde97e7a2cfe2b8efd31718465`.
- Write mode: `REVIEW_ONLY`; no implementation, package installation, model/media execution, or external research.

## Governing evidence inspected

Read at the frozen base: `docs/INDEX.md`; `docs/implementation-spec-v1.1.md`; `docs/implementation-spec-v1.1.1-erratum.md`; `docs/plans/2026-09-12-gate0-implementation.md`; `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`; `docs/architecture/CANONICAL_CONTRACTS.md`; `docs/architecture/ASTRA_DECISION_REGISTER.md`; `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`; and `docs/audits/2026-09-13-post-issue14-terminal-reconciliation.md`. Evidence below is contract/document review, not runtime validation; host/runtime behavior not directly observed here is marked `NOT_OBSERVED`.

## Authority and user-intent reconstruction

1. The user intent is a bounded Gate-0 retrieval diagnostic: test whether one locally executed sampled visual-semantic arm improves useful-moment retrieval within ten ranked candidates over a transparent metadata floor. It is expressly not native-video reasoning, audio search, frame-accuracy, editing, production UI, archive-scale indexing, or provider comparison (`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:3-17`). A native-Mac transition must preserve this question and cannot silently turn a host migration into a new capability.
2. Authority precedence is explicit: the v1.1.1 erratum controls only discovery authorization/policy ownership, envelope cardinality/FK, purpose, CLI, and gate-decision wording; v1.1 remains authoritative for all other Gate-0 behavior (`docs/implementation-spec-v1.1.1-erratum.md:10-15`; `docs/plans/2026-09-12-gate0-implementation.md:36-38`). Any unrelated architecture change, including changing the execution platform contract, requires a new versioned specification/plan review.
3. Current state is synthetic-ready only (`M3_SYNTHETIC_READY`); real corpus processing, host provisioning, runtime installation, model execution/smoke, and scored execution are not authorized. The current planning host is macOS/arm64, while real execution remains blocked on an eligible Linux environment and the literal sandbox/runtime boundary (`docs/project/01_CURRENT_STATE_AND_HANDOFF.md:13-35`, `:150-190`). This is planning evidence, not evidence that native Mac can satisfy the Gate-0 runtime contract.

## Classification of the frozen contract

### Scientific/protocol invariants (must survive a host transition)

- Question, bounded scope, provider neutrality, and no later-gate promotion (`GATE_0_EXPERIMENT_CONTRACT.md:3-17`, `:145-162`).
- Frozen source-disjoint corpus, relation-component split, query/gold/judgment versions, two independent reviewers, blinded post-ranking audit, and exploratory-only one-reviewer behavior (`GATE_0_EXPERIMENT_CONTRACT.md:19-55`).
- Transparent metadata floor semantics and the single offline text-to-image arm; no cloud fallback/fusion/reranking (`GATE_0_EXPERIMENT_CONTRACT.md:57-88`; `ASTRA_DECISION_REGISTER.md` D02-D04, D18-D22).
- Four-second half-open windows, rational 2-FPS target ticks, selected-stream presentation-order authority, PTS/time-base recording, and no seconds×FPS frame identity. The implementation plan additionally freezes target-slot aggregation: repeated frame selection remains visible as repeated auditable slots (`docs/implementation-spec-v1.1.md` §5; `docs/plans/2026-09-12-gate0-implementation.md:41-42`).
- Opaque identity/provenance graph; path is locator, digest is byte identity; assertion classes remain exactly `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` is a status, not an evidence class (`docs/architecture/CANONICAL_CONTRACTS.md:7-42`; `:44-67`).
- Typed time domains and the prohibition on promoting semantic/model time to frame-accurate cuts (`CANONICAL_CONTRACTS.md:75-100`; `ASTRA_DECISION_REGISTER.md` D10-D11).
- Exact 13-file persistence/ownership, immutable attempts, failure/coverage accounting, exact local cosine/ranking tie rules, 24-positive-query macro Hit@10, family thresholds, and repeatability identity comparison. Thresholds are diagnostic and must be frozen before a scored run, not treated as SLAs (`docs/implementation-spec-v1.1.md` §§3,5-6; `GATE_0_EXPERIMENT_CONTRACT.md:90-134`).

### Platform-independent contracts (portable in meaning, implementation-neutral)

- Canonical UTF-8/RFC-8785-style serialization, SHA-256 digests, closed schemas/status namespaces, foreign-key/cardinality validation, atomic publication, and stage/attempt CLI ordering. The v1.1.1 overlay makes `policy_decisions.jsonl` the sole `PolicyDecision` owner and requires one discovery decision per T02 inventory attempt with every authorization row referencing it (`docs/implementation-spec-v1.1.1-erratum.md:17-53`).
- Policy-use contexts and gate-decision ownership: discovery `DISCOVER/HASH/PROBE` cannot authorize `PROCESS`, `CACHE_READ`, or `PROJECTION_READ`; T08 owns metrics and report alone publishes the four legal gate decisions (`docs/implementation-spec-v1.1.1-erratum.md:55-65`, `:111-124`).
- Source preservation, reversible derived artifacts, idempotent retry/rollback/invalidation, retention classes, tombstones, secret redaction, and evidence-state reporting. These are semantic/security obligations independent of OS; only the enforcement mechanism may vary (`docs/implementation-spec-v1.1.md` §§6-8; `CANONICAL_CONTRACTS.md:118-154`).

### Linux-specific implementation choices (not scientific findings)

- Planned runtime is Python 3.11.9 with one exact `requirements/gate0.lock`, FFmpeg/ffprobe adapter, float64 row-major operations and thread controls (`docs/plans/2026-09-12-gate0-implementation.md:8-18`, `:38-40`).
- The supported process boundary is literal Linux `bwrap --unshare-net --die-with-parent`, with `/usr/bin/python3.11`, explicit read-only mounts, output-only write scope, `--clearenv`, inherited child namespace, executable/version/digest and attestation recording; unavailable boundary must exit 20, with no fallback (`docs/plans/2026-09-12-gate0-implementation.md:41-44`; current runtime result remains `NOT_OBSERVED` per `docs/audits/2026-09-13-post-issue14-terminal-reconciliation.md:20-31`).
- `scripts/gate0-run.sh`, Linux binary paths, Linux OS-release digest, and the preferred CPU-only Linux x86_64 host are implementation/deployment choices. They are not evidence that the scientific protocol requires x86_64 or that macOS equivalents are valid.

### Security hardening (must be preserved, not relaxed for Mac convenience)

- Separate pre-read discovery authorization from effective processing policy; fail closed on unknown/stale/expired/revoked or scope-mismatched decisions. Do not embed a duplicate policy object in discovery rows (`docs/implementation-spec-v1.1.1-erratum.md:17-30`, `:45-53`).
- Deny-by-default process-and-child network boundary, zero transmitted bytes on blocked egress, no provider/cloud/proxy fallback, UI never a policy boundary, deterministic secret scan/redaction, and no credentials, weights, large media, vector stores, or secrets in artifacts/logs/commits (`docs/implementation-spec-v1.1.md` §7; `CANONICAL_CONTRACTS.md:118-154`).
- Preserve source media; quarantine derived outputs and retain authorized provenance/tombstones. Match or duplicate observations never authorize deletion, canonicalization, exclusion, demotion, or scheduler skipping (`ASTRA_DECISION_REGISTER.md` D12-D13, D19-D22; `AGENTS.md` repository guidance).

## Native-Mac implications

1. A native-Mac implementation may be useful as a development/synthetic harness, but it cannot be treated as Gate-0 execution evidence while the frozen contract requires literal Linux `bwrap` + `/usr/bin/python3.11` 3.11.9 and its child-network attestation. On the current macOS/arm64 host, Linux boundary enforcement, real decoder/runtime behavior, model feasibility, and performance are `NOT_OBSERVED` unless separately measured in an eligible Linux environment.
2. A Mac-native sandbox (for example, a platform-specific process or entitlement mechanism) must not be declared equivalent to bwrap/no-egress merely because it blocks some calls. Equivalence would require a new, explicit platform contract covering executable identity, mount/read-write policy, clear environment, child inheritance, DNS/proxy/loopback denial, attempted versus transmitted bytes, attestation digest joins, and failure/exit semantics. Without that authority, the safe behavior is fail closed / `BLOCKED_PREREQUISITE`, not fallback.
3. Changing Python minor version, dependency lock, decoder/toolchain, OS boundary, filesystem semantics, model execution backend, or numeric/thread controls can change identity-bearing outputs and therefore creates a new configuration/protocol/run—not an in-place port. The plan explicitly says changing language/minor version/lock path or adding a service requires plan revision (`docs/plans/2026-09-12-gate0-implementation.md:38-40`).
4. Portable Mac work is limited to contract/schema/static checks, deterministic synthetic seams, documentation, and bounded dependency-resolution planning under explicit authority. It must not install the real runtime/model, process protected media, egress, or claim a scored result. A Mac test pass is evidence about that test execution only, not Linux sandbox/runtime readiness.
5. Architecture remains provider-neutral: the acquired SigLIP identity is acquisition evidence, not a license to run it on Mac or to change the frozen arm. License/runtime feasibility and executable smoke remain separate prerequisites; current acquisition is conditional on license audit and runtime/host remain blocked (`docs/project/01_CURRENT_STATE_AND_HANDOFF.md:96-146`, `:150-190`).

## Findings and recommendations

- **P1 / authority boundary:** Do not merge a “native-Mac transition” into Gate-0 merely as a host substitution. It would alter a frozen Linux execution/security contract and needs a versioned platform decision plus explicit user approval.
- **P1 / security:** Preserve fail-closed semantics. If Mac cannot prove the required sandbox/attestation, report `BLOCKED_PREREQUISITE`/`NOT_OBSERVED`; never substitute process-local guards, host networking, DNS/proxy exceptions, or UI policy.
- **P2 / portability:** Keep all scientific and platform-independent contracts portable, and isolate OS/tool/runtime adapters behind existing seams. Compare outputs only after freezing a new run/config digest; do not infer parity from semantic similarity.
- **P2 / evidence:** Keep evidence labels assertion-level. Static/synthetic Mac checks are `MEASURED` only for what they actually measure; host capability, model feasibility, real media behavior, and Linux child-boundary enforcement remain `NOT_OBSERVED` until observed.

## Checks and unresolved items

- `git status --short --branch`: clean at preflight; branch matched assignment.
- `git rev-parse HEAD`: exact expected base `805e1e555185c3bde97e7a2cfe2b8efd31718465`.
- No package install, model/media execution, external research, implementation, or canonical-file mutation performed.
- `NOT_OBSERVED`: native-Mac sandbox equivalence, macOS FFmpeg/ffprobe behavior, model runtime feasibility, numeric parity across architectures, Linux child-network enforcement on this host, and all real-corpus/performance outcomes.

## Disposition

`COMPLETE — authority reconstructed; native-Mac transition is portable only at the contract/adapter level unless a separately approved platform contract replaces the literal Linux execution boundary.`

