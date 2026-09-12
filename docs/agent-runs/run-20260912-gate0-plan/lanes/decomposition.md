# Gate-0 Implementation Planning — Decomposition Lane

## Lane identity and authority

- **Run/lane:** `run-20260912-gate0-plan/decomposition`
- **Question:** module/task decomposition and dependency graph; map every normative Gate-0 requirement to later implementation ownership, exact paths, ordering, bounded task size, and unresolved architecture decisions.
- **Base:** `84dfb6c37bcc25a5e20a022c3b30af0771fa6311`
- **Branch:** `lane/decomposition`
- **Model/reasoning:** `gpt-5.6-luna`, medium (this lane was not delegated further).
- **Write mode:** `REVIEW_ONLY`; only this lane memo is writable.
- **Planning boundary:** this memo proposes future files and tasks. It does not create production code, tests, fixtures, schemas, runtime artifacts, media outputs, providers, model weights, or canonical plan files.

## Evidence inspected

The decomposition is derived from these current authorities, read in the repository-prescribed order:

- `AGENTS.md`, `docs/INDEX.md`
- `docs/audits/GATE0_IMPLEMENTATION_PLANNING_TASK.md`
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`
- `docs/implementation-spec-v1.1.md`
- `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`
- `docs/architecture/CANONICAL_CONTRACTS.md`
- `docs/architecture/ASTRA_DECISION_REGISTER.md`
- `docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md`
- `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`
- `docs/audits/SUBAGENT_LANE_PROTOCOL_SIX_CYCLE.md`
- `docs/audits/MAIN_AGENT_SYNC_PROTOCOL_SIX_CYCLE.md`

Repository inspection at the base shows `src/README.md` only, no existing Gate-0 implementation or test tree, and no existing production module ownership to preserve. The normalized specification is still marked `GATE0_SPEC_DRAFT — REVIEW REQUIRED; IMPLEMENTATION NOT APPROVED`; the user request authorizes planning only.

## Proposed future ownership map

The following is a decomposition of the approved contract, not a new architecture. A later implementation plan should make each path a single-owner unit and should not add a database, service, provider adapter, queue, scheduler, UI, or persistent vector index.

### Runtime package (`src/gate0/`)

| Owner path | Sole responsibility | Contract seams / consumers |
|---|---|---|
| `src/gate0/ids.py` | Opaque ID syntax/generation and digest primitives; path is never identity. | All records, artifact envelopes, FK validation. |
| `src/gate0/canonical_json.py` | RFC-8785-style UTF-8 canonical JSON, JSONL LF ordering, SHA-256, finite-number checks, Markdown byte digest. | Every artifact/schema writer and verifier. |
| `src/gate0/status.py` | Namespaced statuses, coverage/PTS enums, legal stage-to-run projections, exit classes. | CLI, stage runner, schemas, metrics, gate decision. |
| `src/gate0/contracts.py` | Typed records/envelopes, field/nullability/unknown-field policy, typed interval and assertion models, FK references. | All stages; schema validator. |
| `src/gate0/artifacts.py` | Exactly-13 artifact registry, owner mapping, atomic publication, content/envelope digests, availability state. | Stage runner, invalidation, rollback, verifier. |
| `src/gate0/identity.py` | Occurrence/revision/content/relation identity, source-preservation state, relation graph and closure. | Inventory, split, policy, invalidation, matching. |
| `src/gate0/policy.py` | Discovery authorization versus effective processing policy, expiry/revocation, dispatch/read revalidation, retention class and local-only decision. | Inventory, every non-discovery stage, cache/projection reads, egress guard. |
| `src/gate0/provenance.py` | Run/attempt/invocation lineage, model/processor/runtime descriptors, input/config/policy digests, retry equivalence. | All stages and run manifest. |
| `src/gate0/inventory.py` | Read-only authorized discovery, hashing, ffprobe capture, stream/time-base selection, inventory failures. | `prepare`, `inventory`, source manifest, discovery authorizations, policy. |
| `src/gate0/split.py` | Freeze relation inventory, transitive components, development/evaluation allocation, leakage invalidation. | `split`, split manifest, identity. |
| `src/gate0/labels.py` | Query/gold/judgment records, two-reviewer/adjudication and blinding boundaries; ranker cannot read gold. | `label`, evaluation, preflight. |
| `src/gate0/temporal.py` | Four-second half-open windows, normalized origin, exact rational 2-FPS target schedule, typed mapping. | Extract, matching, coverage accounting. |
| `src/gate0/decoder.py` | Injectable decoder/PTS adapter; first qualifying presentation-order frame; malformed/VFR/B-frame/duplicate/tie outcomes. | Extract; only seam that can emit source PTS/frame evidence. |
| `src/gate0/extract.py` | Target-to-frame observations and `window_sample_manifest.jsonl`; no FPS multiplication or silent repair/deletion. | `extract`, embed, coverage/failure ledger. |
| `src/gate0/embeddings.py` | One offline local text-to-image arm, query/frame/window vector normalization, zero/non-finite status rows, representation descriptors. | `embed`, rank, model/processor injectable seam. |
| `src/gate0/baseline.py` | Unchanged-query + basename/immediate-parent Unicode-casefold token-set Jaccard floor; deterministic empty/all-zero ties. | `rank`, metrics. |
| `src/gate0/ranking.py` | Exact local cosine, finite-score filtering, deterministic total tuple, no gold access, coverage-bearing candidate rows. | `rank`, evaluation, repeatability. |
| `src/gate0/evaluation.py` | Deterministic grade-2 matching via revision and typed technical-to-semantic mapping, fixed denominator, family/secondary diagnostics. | `evaluate`, metrics, judgments/gold. |
| `src/gate0/repeat.py` | Frozen-index and full-pipeline replay comparison; identity-bearing mismatch invalidation; runtime-only differences excluded. | `repeat`, metrics/gate decision. |
| `src/gate0/failure.py` | Failure/omission/retry/egress/invalidation/rollback/tombstone/secret-scan records; target conservation. | All stages, artifact availability, cleanup. |
| `src/gate0/retention.py` | Retention classes, expiry transitions, quarantine/cleanup/tombstone state machine, rebuildability. | Policy, failure ledger, artifact reads. |
| `src/gate0/egress.py` | Deny-by-default network/process/child boundary and zero-byte blocked-event reporting; secret source/redaction checks. | Preflight, all dispatch/process seams, verifier. |
| `src/gate0/stages.py` | Legal predecessor graph, stage transactions, atomic publication, idempotency/new-run rules, interrupted-stage recovery. | CLI and every owner above. |
| `src/gate0/cli.py` | `prepare|inventory|split|label|preflight|extract|embed|rank|evaluate|report|repeat`, required options, stdout/stderr protocol, exit mapping. | User-facing entry point only. |
| `src/gate0/report.py` | Metrics and gate-decision projection, decision precedence, human summary, no hidden artifact. | `report`, gate decision. |
| `src/gate0/verify.py` | Static schema/digest/FK/unknown-field/secret/no-network/prohibited-artifact checks; runtime claims stay `NOT_OBSERVED`. | Local verifier and test commands. |
| `src/gate0/__main__.py` | Thin module entry point; no business logic. | `python -m gate0`. |

### Test/fixture ownership (`tests/gate0/`)

| Owner path | Responsibility |
|---|---|
| `tests/gate0/fixtures/catalog.yaml` | Stable fixture IDs, tool/generation/hash provenance, expected schedules, selected rows, coverage/failure oracle. IDs: `cfr_4s`, `vfr_nonunit`, `vfr_negative`, `duplicate_pts`, `missing_pts`, `tie_oracle`. |
| `tests/gate0/fixtures/generate.py` | Synthetic fixture generation only after implementation approval; no real media. |
| `tests/gate0/fixtures/oracles/*.json` | Expected rational targets, PTS/frame selections, duplicate/tie/failure outcomes. |
| `tests/gate0/synthetic/` | Tiny fake decoder/clock/embedding/filesystem/policy/egress seams. |
| `tests/gate0/unit/` | Canonical serialization, IDs/statuses/contracts, temporal/decoder, tokens/vectors/ranking, policy/failure. |
| `tests/gate0/integration/` | Stage order, atomic artifacts, CLI/retry/resume, schema/FK/digest, redaction/no-egress. |
| `tests/gate0/golden/` | End-to-end deterministic expected artifact projections and repeatability comparisons. |
| `tests/gate0/fixtures/tiny_media/` | One checked-in tiny media-backed adapter smoke fixture only; not a corpus or runtime artifact. |

### Configuration, schemas, and verification ownership

| Owner path | Responsibility |
|---|---|
| `config/gate0/default.json` | Canonical run-control input/profile; outside the 13 persisted result artifacts; no secrets. |
| `schemas/gate0/*.schema.json` | Machine-readable schemas/enum/field/nullability/FK declarations for the 13 files and embedded record types. Exact filenames must be finalized before implementation. |
| `scripts/verify-gate0-plan.sh` | Future static plan/runtime-surface check only if the canonical plan assigns it; must not process media or claim runtime validation. |
| `scripts/verify-workspace.sh` | Existing workspace verifier; implementation plan must extend only with explicit approval and preserve current boundaries. |

The exact schema filenames are an unresolved naming choice, but the ownership boundary is not: schemas cannot become a fourteenth runtime artifact, and fixture schemas remain test-only.

## Dependency graph and safe implementation order

The critical path is:

```text
IDs/canonical bytes/statuses
  → contracts/envelopes/FK validator
  → artifact/provenance/run-attempt primitives
  → policy + identity/inventory
  → relation closure/split + queries/labels
  → temporal/decoder/extract
  → embeddings + metadata floor
  → deterministic ranking
  → evaluation/matching/metrics
  → repeatability/report/gate decision
  → failure/retention/egress integration and CLI orchestration
```

Cross-cutting safety must be present before stage implementations can publish:

1. Canonical serialization, ID/digest, statuses, record contracts, and schema/FK validation.
2. Atomic artifact registry and immutable run/attempt/provenance records.
3. Policy/discovery/egress guards and source identity before any input read.
4. Failure ledger and target-conservation primitives before extract/rank.

Do not implement stages in CLI order without these prerequisites. The legal CLI order is a runtime state machine, while implementation order follows dependency closure.

## Bounded later implementation tasks

Each task below is intended as one independently reviewable deliverable with a dedicated RED → GREEN → regression cycle. The future canonical plan should expand each task with exact test names and commit boundaries; this lane records the decomposition and interface order.

| Task | Bounded deliverable | Exact primary paths | Depends on |
|---|---|---|---|
| 0. Contract skeleton | IDs, canonical bytes, statuses, typed contracts, schema/FK validator, no runtime I/O. | `src/gate0/{ids,canonical_json,status,contracts}.py`, `schemas/gate0/`, `tests/gate0/unit/test_{ids,canonical_json,status,contracts}.py` | None |
| 1. Artifact/provenance core | 13-file registry, envelope/digest scope, atomic write, run/attempt/invocation lineage, idempotency key. | `src/gate0/{artifacts,provenance}.py`, `tests/gate0/unit/test_artifacts.py`, `tests/gate0/integration/test_artifact_publication.py` | 0 |
| 2. Policy, identity, and inventory | Discovery authorization, effective ALLOW/DENY, source identity, ffprobe capture adapter, source preservation. | `src/gate0/{policy,identity,inventory}.py`, `tests/gate0/unit/test_policy_identity.py`, `tests/gate0/integration/test_inventory.py` | 0–1 |
| 3. Failure/retention/egress safety | Failure ledger events, target accounting primitive, invalidation closure, rollback transitions, retention/tombstone, deny-by-default network and secret checks. | `src/gate0/{failure,retention,egress}.py`, `tests/gate0/unit/test_failure_retention.py`, `tests/gate0/integration/test_no_egress_and_redaction.py` | 0–2 |
| 4. Split and labels | Relation-component closure, frozen split, query/gold/judgment records, two-reviewer/blinding access boundary. | `src/gate0/{split,labels}.py`, `tests/gate0/unit/test_split_labels.py`, `tests/gate0/integration/test_gold_access_boundary.py` | 1–2 |
| 5. Temporal/decoder/extract | Rational target schedule, window intervals, injectable decoder, VFR/malformed/tie/duplicate handling, sample manifest. | `src/gate0/{temporal,decoder,extract}.py`, `tests/gate0/unit/test_temporal_decoder.py`, `tests/gate0/integration/test_extract_artifact.py`, `tests/gate0/fixtures/*` | 1–3 |
| 6. Embedding and baseline arms | Offline model seam, exact vector normalization/statuses, representation descriptors, metadata floor. | `src/gate0/{embeddings,baseline}.py`, `tests/gate0/unit/test_vectors_baseline.py`, `tests/gate0/synthetic/` | 1–5 |
| 7. Ranking | Exact cosine, finite-score policy, deterministic total ordering, candidate artifact with `gold_accessed=false`. | `src/gate0/ranking.py`, `tests/gate0/unit/test_ranking.py`, `tests/gate0/integration/test_rank_no_gold.py` | 0–6 |
| 8. Evaluation and metrics | Typed technical-to-semantic mapping, grade-2 matching, fixed 24-query denominator, families, diagnostics, threshold freeze. | `src/gate0/evaluation.py`, `src/gate0/report.py`, `tests/gate0/unit/test_matching_metrics.py`, `tests/gate0/integration/test_metrics_projection.py` | 4, 7 |
| 9. Repeatability and report | Frozen-index/full-pipeline replay, identity mismatch invalidation, gate-decision precedence and summaries. | `src/gate0/{repeat,report}.py`, `tests/gate0/unit/test_repeatability.py`, `tests/gate0/integration/test_report_decision.py` | 3, 7, 8 |
| 10. Stage graph and CLI | Legal predecessor enforcement, changed-digest new runs, interrupted/retry semantics, stdout/stderr event protocol, exit 0/10/20/30/40. | `src/gate0/{stages,cli,__main__}.py`, `tests/gate0/integration/test_cli_state_machine.py` | 1–9 |
| 11. Full validator/verifier | All 13 schemas, digest/FK/unknown-field scans, prohibited artifact and secret checks, no-network/provider sentinels, current runtime claims remain `NOT_OBSERVED`. | `src/gate0/verify.py`, `tests/gate0/golden/`, `scripts/verify-gate0-plan.sh` if approved | 0–10 |

Task 3 should be implemented before any media-derived stage even though the failure ledger is consumed throughout; otherwise partial/blocked/rollback behavior will be retrofitted inconsistently. Task 10 is last because it must compose already-tested stage contracts rather than define them.

## Normative requirement traceability

The following maps every normative requirement group in `docs/implementation-spec-v1.1.md` and the companion contracts to a later owner. Requirement groups are intentionally grouped by the specification’s normative sections; no item is left to an unspecified “integration” task.

| Normative requirement | Later owner/task | Ordering / acceptance boundary |
|---|---|---|
| Gate-0 local-only sampled visual retrieval; 24 positive + 8 absent queries; four families; no later-gate scope | `labels.py`, `embeddings.py`, `baseline.py`, `evaluation.py`; Tasks 4, 6, 8 | Preflight rejects missing/unauthorized corpus/model/reviewers; no ASR/VDF/cloud/vector service/UI/edit/export/full archive. |
| CLI commands and legal order | `stages.py`, `cli.py`; Task 10 | Illegal predecessor returns BLOCKED/20; repeat is read-only; command coverage integration test. |
| Required options/run creation and exit classes | `cli.py`, `status.py`; Tasks 0, 10 | Missing option usage failure 40; exit mapping table is contract-tested. |
| Atomic stage writes/publication | `artifacts.py`, `stages.py`; Tasks 1, 10 | Crash injection leaves no partial published artifact; sealed failure ledger. |
| Opaque IDs/path-not-identity/idempotency/new-run semantics | `ids.py`, `provenance.py`, `stages.py`; Tasks 0, 1, 10 | Changed input/config/policy/arm/query/gold/threshold/profile never mutates prior run. |
| Distinct stage/provider/assertion/review/benchmark/availability status namespaces; NOT_OBSERVED semantics | `status.py`, `contracts.py`, `report.py`; Tasks 0, 8, 9 | Namespace validators reject cross-use; blocked prerequisite projects NOT_RUN, not negative retrieval. |
| Exactly 13 persisted artifacts and one canonical owner per embedded record | `artifacts.py`, `contracts.py`, each stage owner; Tasks 0, 1, 2, 4–11 | Artifact registry rejects 12/14 counts, duplicate record ownership, extra vector/index files. |
| Assertion/interval/attempt/relation/space envelopes and provenance | `contracts.py`, `provenance.py`, `temporal.py`, `embeddings.py`; Tasks 0, 1, 5, 6 | Required fields/FKs/payload digests and producer attempt refs validate before publication. |
| Canonical JSON/JSONL/Markdown serialization, SHA-256, ID/digest syntax, finite numbers, unknown-field rejection | `canonical_json.py`, `contracts.py`, schemas; Task 0/11 | Golden byte fixtures and schema validator; no hidden envelope headers or null-as-zero. |
| Discovery authorization only for local discovery/hash/probe; separate effective processing ALLOW; revalidate cached reads | `policy.py`, `inventory.py`; Tasks 2, 3 | Deny/expired/revoked/unknown policy blocks dispatch and governed reads; no embedding under discovery authorization. |
| Pinned ffprobe, stream/time-base evidence and failures | `inventory.py`; Task 2 | Inventory fixture/adapter test records raw probe and named failure, no invented orientation/VFR claim. |
| Relation inventory frozen before component split; no cross-split component; post-freeze relation invalidates | `identity.py`, `split.py`, `failure.py`; Tasks 2–4 | Synthetic relation graph test proves transitive closure and invalidation/new split version. |
| Development/evaluation duration/session/revision and coverage recording | `split.py`, `labels.py`, `inventory.py`; Tasks 2, 4 | Preflight checks actual coverage; missing corpus is BLOCKED_PREREQUISITE. |
| Query freeze/version; two human reviewers; grade 0/1/2; adjudication; labels inaccessible to ranker; blinding | `labels.py`, `contracts.py`; Task 4 | Gold path is excluded from stage inputs; one-reviewer run exploratory only; label mutation invalidates version. |
| Four-second half-open windows and normalized presentation origin | `temporal.py`; Task 5 | Golden endpoint tests use `[origin+4i, origin+4(i+1))`, omit/count incomplete tail. |
| Exact rational 2 FPS targets and PTS comparison without binary floating point | `temporal.py`, `decoder.py`; Task 5 | `0..7` ticks at `tick/2`; cross-multiplication oracle covers non-unit time base. |
| Decoder presentation order authoritative; first frame target ≤ PTS < end; raw/normalized PTS and frame identity | `decoder.py`, `extract.py`; Task 5 | Fake decoder oracle rejects reordering/substitution and records ordinal/order/source identity. |
| Negative/non-monotone/discontinuous/missing/out-of-range/wrong-stream/ambiguous PTS named failures | `decoder.py`, `failure.py`; Tasks 3, 5 | No silent repair; each target terminal disposition is conserved. |
| Target-slot rows, duplicate reasons, equal-PTS tie rule, no silent row deletion, aggregation declaration | `extract.py`, `contracts.py`; Task 5 | Duplicate/tie fixtures assert one auditable row per target and declared unique-frame vs target-slot aggregation. |
| Typed coordinate domains and no edit/cut authority | `temporal.py`, `evaluation.py`; Tasks 5, 8 | Matching consumes declared mapping; no module emits rendered/edit interval or frame-accurate cut claim. |
| Metadata floor tokenization/Jaccard and no annotations/transcript/model description | `baseline.py`; Task 6 | Token/casefold/empty/all-zero golden tests; baseline score provenance excludes forbidden inputs. |
| One local offline text-to-image arm; development-only model selection; no cloud fallback | `embeddings.py`, `policy.py`, `egress.py`; Tasks 3, 6 | Injected model seam; unavailable model is blocked/NOT_RUN, never provider escalation. |
| L2 frame normalization, average/normalize window, non-finite/zero status rows | `embeddings.py`; Task 6 | Vector oracle checks exact normalization and no rank for invalid vectors. |
| Deterministic ranking tuple, finite scores, collision error, display rounding not ordering | `ranking.py`; Task 7 | Bytewise ID/rational/window/candidate tie fixtures; sort-stability is not accepted. |
| Grade-2 Hit@10 over fixed 24 positive IDs; typed mapping, revision equality, half-open intersection, uncertainty expansion, duplicate policy | `evaluation.py`; Task 8 | Matching golden tests; missing mapping/time base/uncertainty is INVALID_PROTOCOL, not zero. |
| Family denominators, paired lift same candidate universe, secondary diagnostics, all failures | `evaluation.py`, `report.py`; Task 8 | Metrics artifact references frozen gold/judgment/ranking/baseline digests. |
| Frozen diagnostic thresholds 20/24, +5/24, ≥3/6; thresholds are protocol-versioned, not SLA | `report.py`, `contracts.py`; Task 8/9 | Threshold digest frozen before scoring and changed threshold creates a new run. |
| Frozen-index and full-pipeline repeatability; identity-bearing mismatch blocks PASS; runtime differences excluded | `repeat.py`, `report.py`; Task 9 | Repeatability oracle compares target/frame/vector/candidate/score/failure/metric identities. |
| One unchanged transient local-I/O retry only; immutable attempts and `retry_of`; target planned=succeeded+failed+omitted+quarantined | `provenance.py`, `failure.py`, `stages.py`; Tasks 1, 3, 10 | Failure-injection tests cover first retry and second failure/exit 40. |
| Stage-boundary/projection-read policy+identity revalidation; dependency invalidation closure | `policy.py`, `identity.py`, `artifacts.py`, `failure.py`; Tasks 1–3, 9 | Quarantined enclosing artifact makes all records unavailable; rebuild blocked until new authorized run. |
| Idempotent rollback and availability state machine; no source mutation; tombstone constraints | `retention.py`, `failure.py`; Task 3 | Transition guards and cleanup-failure tests; rollback never restores in place. |
| Fixed retention classes, expiry, rebuildability, audit/tombstone minimum | `retention.py`, `policy.py`; Task 3 | Expiry tests confirm derived cleanup and permitted digest-only audit residue. |
| Deny-by-default network/process/child boundary; zero-byte EGRESS_BLOCKED event | `egress.py`, `failure.py`; Task 3/11 | No-network/provider sentinel and attempted-call event tests; UI is not boundary. |
| Secret sources, deterministic redaction, fail-closed scan; no credentials/weights/media/vector stores in artifacts/logs/commits | `egress.py`, `verify.py`; Tasks 3, 11 | Secret audit scans env/config/ffprobe/locators/logs/manifests/artifacts and fails uncertainty. |
| Stable synthetic fixture catalog and tiny media adapter smoke fixture | `tests/gate0/fixtures/*`, `tests/gate0/synthetic/*`; Task 5 and later test tasks | Fixtures are checked in only after implementation approval; no real archive. |
| Machine-readable schemas for all 13 artifacts/FKs/digests/statuses/intervals/unknown fields | `schemas/gate0/*`, `contracts.py`, `verify.py`; Tasks 0, 11 | Schema validator is independent of runtime writer and rejects widening. |
| Golden coverage for temporal/VFR/duplicates/ties/vectors/tokens/labels/CLI/retry/rollback/invalidation/conservation/repeatability/security/prohibited artifacts | `tests/gate0/unit`, `integration`, `golden`; Tasks 0–11 | Each listed behavior has an owner test family; no generic “test above” bucket. |
| Decision precedence INVALID_PROTOCOL → NOT_RUN/BLOCKED_PREREQUISITE → repeatability failure → quality/resource FAIL or diagnostic PASS | `status.py`, `report.py`; Tasks 0, 8, 9 | Decision table tests reject PASS on invalid/blocked/repeatability failure. |
| Preflight corpus/retention/reviewers/manifests/policy/model/budget/fixture/docs/security checks; runtime state remains NOT_OBSERVED | `stages.py`, `verify.py`, `cli.py`; Tasks 10, 11 | Preflight is static/control validation; it must not process media or claim runtime success. |

## Unresolved architecture and implementation decisions

These are not permission to invent architecture. They must be resolved in the canonical plan or explicitly recorded as `GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK` when they affect contract fidelity:

1. **Exact module/package API signatures.** The spec defines record fields and seams but not Python function/class signatures. The plan must choose stable interfaces for decoder/PTS, embedding, filesystem/artifact-store, clock, policy, and egress adapters before task execution; otherwise two implementers can produce incompatible seams.
2. **Schema file naming and validator technology.** `schemas/gate0/*.schema.json` is the required ownership boundary, but exact names and whether validation uses JSON Schema plus custom FK/digest checks are not selected. This is load-bearing for generated artifacts and must be single-valued.
3. **CLI packaging/entry point.** The contract names `gate0` commands but does not state whether the implementation uses `python -m gate0`, a console script, or both. The plan must select one canonical invocation and one option parser/error format.
4. **Canonical artifact output layout.** The 13 filenames are fixed, but the run directory hierarchy, config path handling, atomic temporary naming, and whether repeated stages return prior output by reference need one explicit layout contract.
5. **ffprobe/FFmpeg adapter version and invocation.** The contract requires pinned probe evidence and provenance but does not select the supported binary version, command flags, or whether tiny media smoke is optional in environments without FFmpeg. Do not claim runtime validation until observed.
6. **Offline embedding runtime/model boundary.** The contract intentionally leaves the model/weights/processor reversible and development-selected. The plan must define an injectable interface and a test fake; it must not freeze a winner, download weights, or add a cloud fallback.
7. **Network enforcement mechanism.** Deny-by-default includes child process, DNS/proxy behavior and forbidden destinations, but the repository does not select OS firewall/sandbox implementation. The plan must choose a testable local enforcement seam and a fail-closed fallback; a process-local boolean is insufficient as the only boundary.
8. **Source media retention/quarantine destination.** State transitions are normative, but the quarantine storage location, permissions, and cleanup executor are not defined. The plan must keep this local/policy-bound and must not mutate source media.
9. **Deterministic ID generation versus random opaque IDs.** IDs must be opaque and stable enough for replay/FKs; the contract does not specify whether generated IDs are UUID-like, content-derived, or seeded. The plan must separate identity generation from content digest and define replay behavior without making paths identity.
10. **Aggregation semantics for repeated samples.** The contract requires declaring unique-frame versus target-slot aggregation, but the default choice is not explicitly frozen. The plan must select and persist one Gate-0 default or mark it a protocol-version decision before implementation.
11. **Development model selection recording.** The spec requires capability/license/local-smoke selection without held-out quality selection, but the exact control record and run/config digest fields need a single owner in `run_manifest.json`.
12. **Baseline score coverage and tie representation.** The contract says every window inherits the source metadata score and logs empty/all-zero ties; the exact `score_status`/coverage projection and candidate identity rule should be fixed before ranking implementation.
13. **Primary/secondary metric formulas.** The primary Hit@10 is precise, but the exact formula/denominators for paired difference, MRR@10, nDCG@10, duplicate occupancy, latency, and coverage diagnostics are not all enumerated in the schema matrix. The plan must either specify them or keep unsupported diagnostics `NOT_OBSERVED` rather than guessing.
14. **Current verifier integration.** The task requires workspace verifier, documentation integrity, secret checks, and lane/ledger checks, while the current verifier is a pre-implementation script. The canonical plan must identify exact verifier commands and any narrowly authorized changes without pretending they validate runtime behavior.

The most consequential blockers are 1–4 and 7–10: without single-valued interfaces, artifact layout, CLI surface, network boundary, and sample aggregation, two competent implementers could produce materially incompatible systems. Resolve these before implementation execution; do not silently choose during coding.

## Verification and stop conditions for the later plan

- A plan review must trace every row above to one task and one owner path; no requirement may be assigned only to “integration.”
- The final plan must preserve the exact 13-file runtime inventory and prohibit schemas/fixtures as runtime artifacts.
- TDD tasks must establish RED with isolated unit/integration commands, then GREEN, then full regression; no task may require real media, model downloads, provider calls, or network access.
- Any requirement whose implementation needs a new architecture decision stops planning with `GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK`.
- Current runtime behavior, model feasibility, VFR behavior, egress enforcement, retention cleanup, rollback, and repeatability remain `NOT_OBSERVED` until a separately authorized implementation/test turn.
- The main agent must integrate this memo only after verifying the committed memo, record `INTEGRATED`/`REJECTED`/`PARKED` in the run ledger, and keep this evidence before lane cleanup.

## Findings verdict

**DECOMPOSITION_COMPLETE_WITH_LOAD_BEARING_OPEN_DECISIONS** — the approved Gate-0 requirements have a bounded, acyclic ownership/dependency map, but implementation readiness still depends on resolving the interface/layout/network/aggregation decisions listed above in the canonical plan. No production implementation is authorized by this memo.

