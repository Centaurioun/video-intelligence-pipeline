# Gate-0 Implementation Plan

> Status: implementation plan for execution review only. This document does not authorize production implementation, test/fixture creation, real-media processing, model downloads, provider calls, cloud egress, or Gates 1–3.

## 1. Authority, outcome, and fixed boundary

Implement only the reviewed Gate-0 sampled-visual retrieval diagnostic described by `docs/implementation-spec-v1.1.md`, `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`, `docs/architecture/CANONICAL_CONTRACTS.md`, and `docs/architecture/ASTRA_DECISION_REGISTER.md`. The future implementation must answer one question: whether one locally executed offline text-to-image embedding arm improves grade-2 visual-moment retrieval over the transparent metadata floor on a frozen source-disjoint corpus. It must remain local-only, read-only with respect to source media, provider-neutral, and bounded to the declared 13 persisted artifacts.

The implementation starts only after this plan and the specification receive separate explicit approval. The current specification remains `GATE0_SPEC_DRAFT — REVIEW REQUIRED; IMPLEMENTATION NOT APPROVED`; all current runtime behavior and corpus availability are `NOT_OBSERVED`.

## 2. Repository surface and ownership

### Implementation-boundary decisions frozen by this plan

These are implementation choices within the approved contract, not new Gate-0 capabilities. They are recorded here so a later implementation session does not re-decide them:

0. **Authority precedence:** for this issue, `docs/implementation-spec-v1.1.md` is the current normalized Gate-0 implementation handoff and explicitly supersedes the older 12-file result inventory in `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` at the discovery-authorization boundary. The implementation therefore has exactly 13 persisted files, including `discovery_authorizations.jsonl`; the older list is historical architecture context and must be annotated in the implementation receipt, not used to remove the 13th file. For implementation planning, this plan’s exact control-path and required-field clarifications supersede the draft’s stale `config.json`/optional-field wording; implementation approval must accept that handoff or first issue a new versioned specification. Any change to this ruling requires a new versioned specification and plan review.
1. **Runtime and control input:** Python 3.11.9 is the planned runtime because the repository already uses Python for its verification/curation tooling and has no competing production runtime. `config/gate0/default.json` is the one canonical control input, UTF-8 RFC-8785-style canonical JSON, and its `config_digest` is the SHA-256 of canonical bytes. `requirements/gate0.lock` is the one exact resolved dependency lock; its canonical-byte SHA-256 is `dependency_lock_digest` and is recorded separately from `config_digest` in `run_manifest.json`. The run manifest also requires `python_version`, `os_release_digest`, `runtime_executable_digest`, `dependency_lock_digest`, and `blas/thread-control digest`. Changing language, minor version, lock path, or adding a service requires a plan revision.
2. **Artifact layout:** the output root contains exactly the 13 named result files from the specification. `schemas/`, `tests/`, fixtures, logs, temporary files, vector payloads, indexes, rollback records, and egress records are source/test inputs or records inside the 13 files, never additional persisted run artifacts. Atomic publication uses an ignored temporary path removed before successful completion.
3. **Timing authority:** the selected decoder’s declared presentation sequence is authoritative. The default adapter does not reorder frames; any adapter that must reorder declares and records its deterministic ordering operation and cannot substitute a later minimum PTS. Source PTS/frame evidence is emitted only by this adapter. Equal PTS uses decoder ordinal, then bytewise source-frame identity; a missing tie key is protocol-invalid.
4. **Repeated-sample aggregation:** Gate 0 v1.1 aggregates over target slots, not unique frame identities. This is the explicit interpretation of the older contract’s “deduplicate repeated frames” wording: deduplicate/annotate observations for audit, but do not delete target rows or collapse valid target slots before pooling. Every target row therefore contributes one auditable slot observation when it has a valid selected frame; repeated selection of one frame remains visible. Unique-frame occupancy is a secondary diagnostic only. This v1.1 clarification is frozen in the run/config digest; changing it creates a new protocol version/run and cannot be introduced during coding.
5. **Network boundary:** the supported launch contract is `scripts/gate0-run.sh`, which must execute the Gate-0 process under Linux `bwrap --unshare-net --die-with-parent` with an explicit read-only workspace/output policy and inherited child namespace; the launcher records the bwrap executable/version digest and network-boundary attestation in `run_manifest.json`. There is no fallback to a process-local monkeypatch, host networking, DNS/proxy exception, or loopback exception. If bwrap or the attestation is unavailable, preflight blocks with exit 20. The injected egress guard remains defense-in-depth and a test seam.
6. **Policy timing and retention:** the sole control input is `config/gate0/default.json`; its typed `policy` object supplies retention expiry values, authorities, quarantine destination, and permitted post-expiry fields, while the effective decisions are persisted in `policy_decisions.jsonl`. There is no second `policy.json` control path. The implementation must not invent durations or retain locators/digests after expiry by default. Missing/inconsistent values are `BLOCKED_PREREQUISITE`, not a negative result.
7. **Identifiers and diagnostics:** IDs are opaque, deterministic within a frozen run and replayable from declared inputs/configuration, but never content identity or path identity. `attempted_bytes` and `transmitted_bytes` are separate fields; a blocked attempt may report the former while requiring `transmitted_bytes=0`.

The exact artifact-owner mapping is fixed as follows: `source_manifest.json` → inventory; `discovery_authorizations.jsonl` → inventory/policy; `policy_decisions.jsonl` → policy; `split_manifest.json` → split; `queries.jsonl` and `gold_events.jsonl` → labels/evaluation; `window_judgments.jsonl` → post-ranking labels; `window_sample_manifest.jsonl` → extract; `run_manifest.json` → run/stage owner; `ranked_candidates.jsonl` → rank; `runtime_and_failure_ledger.json` → operations/failure; `metrics.json` and `gate_decision.md` → evaluation/report. No other stage may create an independently persisted logical record for an owner’s record type.

Create production code only in `src/gate0/` and tests only in `tests/gate0/` after approval. Keep the existing `src/README.md`-only state unchanged during planning. Use these ownership boundaries:

| Area | Planned paths | Responsibility |
|---|---|---|
| CLI/stage orchestration | `src/gate0/cli.py`, `src/gate0/stages/` | legal stage order, options, exit classes, atomic publication, prerequisite projection |
| identity/canonicalization | `src/gate0/identity.py`, `src/gate0/canonical_json.py` | opaque IDs, RFC-8785-style JSON, record/file digests, bytewise ordering |
| contracts/schemas | `src/gate0/contracts/`, `schemas/gate0/` | 13-artifact schemas, envelopes, status namespaces, foreign keys, unknown-field rejection |
| inventory/policy | `src/gate0/inventory.py`, `src/gate0/policy.py` | discovery authorization, ffprobe evidence, effective ALLOW, local-only egress policy |
| split/labels | `src/gate0/split.py`, `src/gate0/labels.py` | relation freeze, transitive component split, query/gold/judgment versioning and blinding boundaries |
| temporal sampling | `src/gate0/temporal.py`, `src/gate0/adapters/decoder.py` | half-open windows, rational targets, presentation-order first-frame selection, VFR/PTS failure accounting |
| representations/arms | `src/gate0/arms/metadata.py`, `src/gate0/arms/semantic.py`, `src/gate0/adapters/embedding.py` | metadata floor and one offline semantic arm; no fallback or fusion |
| ranking/evaluation | `src/gate0/ranking.py`, `src/gate0/evaluation.py` | exact cosine, total-order ranking, blinded audit, Hit@10 and diagnostics |
| operations/artifacts | `src/gate0/artifacts.py`, `src/gate0/failure.py`, `src/gate0/repeat.py` | atomic outputs, immutable attempts, target conservation, retry, invalidation, rollback, repeatability |
| configuration | `config/gate0/default.json`, `requirements/gate0.lock` | one canonical control input and one exact dependency lock; no secret values |
| synthetic fixtures | `tests/gate0/fixtures/`, `tests/gate0/oracles/` | checked-in tiny fixture catalog and deterministic fake seams; one media-backed smoke fixture |
| integration tests | `tests/gate0/` | stage order, schemas, policy, temporal behavior, ranking, failure, no-egress, repeatability, verifier |
| documentation/verifier | `docs/gate0/`, `scripts/verify-gate0.py`, `scripts/verify-workspace.sh` | implementation contract receipts and static/security checks; no runtime claim without execution evidence |

No task may add a vector service, queue, scheduler, UI, Drive materializer, cloud adapter, ASR, VDF, editor/render pipeline, AI QC, MCP orchestration, archive-scale index, or later-gate artifact.

## 3. Dependency order and task cards

Each task is a separate implementation-session card. Every behavior-changing card follows RED → GREEN → REFACTOR and ends with its listed checks. A card may not consume a later card’s output unless the dependency is complete.

### T00 — approved workspace and configuration contract

Depends on: plan approval. Add only the exact approved lockfile `requirements/gate0.lock`; do not introduce an unreviewed dependency. Define `config/gate0/default.json` as the sole canonical control input with corpus, four-second windows, 2 FPS target schedule, thresholds, model/processor/runtime, policy, retention, and tie rules. Validate no secrets, provider endpoints, or mutable defaults.

RED: malformed/missing/secret-bearing `config/gate0/default.json`, missing `requirements/gate0.lock`, or mismatched config/lock digests is rejected with exit 30. GREEN: canonical config digest, dependency-lock digest, and immutable profile are emitted. REFACTOR: isolate filesystem/clock/policy seams. Check: `python -m pytest tests/gate0/unit/test_config.py -q`; canonical config/runtime/lock golden test.

### T01 — canonical IDs, JSON/JSONL, envelopes, and schemas

Depends on T00. Implement opaque IDs and canonical serialization. Define exactly 13 persisted artifact contracts: `source_manifest.json`, `discovery_authorizations.jsonl`, `policy_decisions.jsonl`, `split_manifest.json`, `queries.jsonl`, `gold_events.jsonl`, `window_judgments.jsonl`, `window_sample_manifest.jsonl`, `run_manifest.json`, `ranked_candidates.jsonl`, `runtime_and_failure_ledger.json`, `metrics.json`, and `gate_decision.md`. `config/gate0/default.json` is the input/control file, not a fourteenth result artifact. Define one owner, schema version, artifact envelope, record digest, payload digest, foreign keys, finite numbers, and unknown-field rejection.

RED: fixtures with wrong ID/status/type/digest/foreign key or an extra artifact fail. GREEN: all valid minimal fixtures validate and round-trip byte-identically. REFACTOR: centralize validators without duplicating logical records. Check schema and digest golden tests plus artifact-count assertion.

### T02 — source inventory and authorization

Depends on T01. Implement `prepare` and `inventory`, using only already-local authorized inputs. Discovery authorization permits only DISCOVER/HASH/PROBE. Record occurrence/revision/content identity, custody, selected stream/time base, pinned ffprobe JSON, inclusion/exclusion, relation components, source preservation, failures, policy references, and digests. A path is a locator only.

RED: missing/expired discovery or unreadable/probe-failing source yields named failure and no processing artifact. GREEN: deterministic synthetic inventory produces valid manifests and atomic publication. REFACTOR: injectable filesystem/probe/clock. Check `tests/gate0/integration/test_inventory_policy.py`, ffprobe fixture smoke, no source mutation assertion.

### T03 — relation freeze, split, query, and label protocol

Depends on T02. Implement `split` and `label`; freeze all relation edges before transitive-component allocation. Enforce source-disjoint development/evaluation. Persist 32 evaluation queries (24 positive, eight absent) plus eight development queries, exact text, family/presence/split/version digest. Persist two-reviewer grade-0/1/2 semantic intervals and adjudication; ranking cannot read labels. Blinded window judgments are post-ranking only.

RED: cross-split relation, changed held-out label, one-reviewer pass claim, or gold path in rank inputs yields invalid protocol. GREEN: valid versions freeze and join by typed IDs/intervals. REFACTOR: keep label data flow physically separate from ranking. Check split leakage, label-version, blinding, and query-count tests.

### T04 — preflight and policy/egress boundary

Depends on T02 and T03. Implement `preflight` with fail-closed effective ALLOW checks at every stage boundary and governed cache/projection read. Validate corpus, retention, reviewers, frozen digests, licensed feasible offline model, budgets, fixtures, local-only network policy, and documentation/security checks. Add process/child deny-by-default egress adapter; blocked attempts record destination/protocol/attempted bytes/decision without payload and zero bytes.

RED: unknown/stale/revoked policy, secret, forbidden destination, missing prerequisite, or model infeasibility blocks with exit 20 or 30 as specified. GREEN: a fully synthetic authorized preflight is reproducible and records decision digests. REFACTOR: policy and egress are injectable and independently testable. Check no-network/provider sentinels, child inheritance, DNS/proxy denial, separate attempted/transmitted byte accounting, secret redaction, policy-cache denial, tombstone privacy, and prohibited-artifact scans.

### T05 — temporal windows and 2-FPS/VFR-safe sampling

Depends on T02 and T04. Implement `extract` over fixed four-second half-open windows from the selected stream’s normalized presentation origin. For integer target tick `t` in 0..7, define `target_num=t`, `target_den=2`, `window_start_num=4*i`, and `window_start_den=1` as exact rationals. For a frame with raw PTS `r` and origin PTS `o` in time base `q`, define reduced `normalized_pts_num=(r-o)*time_base_num`, `normalized_pts_den=time_base_den`; then define `relative_num=normalized_pts_num-window_start_num*normalized_pts_den` and `relative_den=normalized_pts_den`. Select iff `target_num*relative_den <= relative_num*target_den` and `relative_num*window_end_den < window_end_num*relative_den`, with `window_end_num=4`, `window_end_den=1`, all by integer cross-multiplication. Never compare a float or a pre-rounded stream tick. Store `target_rational={numerator:t,denominator:2}`, raw PTS, origin PTS, normalized PTS, exact stream time base, normalized origin, required `mapping_ref`, and any derived stream tick only as a diagnostic with an explicit exact conversion status; a non-representable target is compared as a rational and is never rounded for selection. Select the first decoded presentation-order frame satisfying the named predicate; never derive a frame from seconds×FPS. The selected-stream rule is exactly one configured video stream index, or failure when configuration is absent and the probe exposes zero or multiple eligible video streams. Persist raw/normalized PTS, time base, stream, decoder ordinal, presentation order, DTS/frame index when available, source-frame identity, duplicate reason, and named coverage failures. Preserve one auditable row per target and conserve planned = succeeded + failed + omitted + quarantined.

RED: negative/non-monotone/discontinuous/missing/out-of-range PTS, wrong stream, ambiguous time base, incomplete final window, missing mapping reference, and equal-PTS ambiguity produce explicit coverage/failure rows, never silent repair. GREEN: fake decoder oracles produce exact selected PTS/frame outcomes for CFR, VFR, B-frame, malformed, duplicate, equal-PTS, boundary, and rational-time fixtures. The decoder adapter consumes the declared presentation sequence; decoder ordinal is the primary equal-PTS key and bytewise source-frame identity is the secondary key. Aggregate valid frame vectors over target slots; preserve unique-frame occupancy only as a diagnostic. REFACTOR: decoder/PTS seam remains injectable and its ordering authority is single-valued. Check temporal golden tests, target-slot aggregation, selected-stream rule, and target-conservation property tests.

### T06 — metadata floor and offline semantic representation

Depends on T05 and T04. Implement `embed` for the transparent floor and one development-selected offline text-to-image arm only. Metadata uses unchanged query plus original basename/immediate parent, Unicode-casefolded non-alphanumeric tokenization, token-set Jaccard, no labels/transcript/generated metadata. Semantic vectors are L2-normalized, averaged by window, then normalized; non-finite/zero vectors are status rows without rank. Freeze model/weights/processor/runtime/space/config digests before held-out access; failure never calls cloud fallback.

RED: gold/judgment input or provider endpoint appears in arm inputs; zero/non-finite vectors or missing policy are not silently dropped. GREEN: deterministic fake embedding and local smoke adapter generate valid representations and run-manifest descriptors. REFACTOR: embedding/filesystem/policy seams are explicit. Check vector hashes, normalization, metadata token and no-fallback tests.

### T07 — deterministic ranking

Depends on T06. Implement `rank` with exact local cosine and no external index. Exclude failed vectors from primary score while retaining status rows. Use the total tuple: finite score descending, bytewise UTF-8 source revision ID, normalized rational window start, bytewise window ID, bytewise unique candidate ID. Collisions are errors; display rounding never orders.

RED: ties, NaN/inf, non-normalized vectors, colliding keys, gold/judgment reads, and unstable ordering fail or remain status rows. GREEN: golden candidate order and score fixtures pass across runs/interpreters. Numeric identity is frozen to float64 inputs/outputs, fixed row-major accumulation order, model evaluation mode, single-thread BLAS/runtime controls, and recorded interpreter/OS/library digests; the canonical tie key stores window start as a reduced integer numerator/denominator pair, never a float. REFACTOR: separate score computation from ordering and artifact publication. Check ranking determinism and no-gold-input tests.

### T08 — evaluation, report, and decision precedence

Depends on T03 and T07. Implement `evaluate`, `report`, and `gate_decision.md`. Compute query-macro grade-2 Hit@10 over exactly 24 positives, six-query family results, paired lift over the same candidate universe, absent-query diagnostics, all failures, coverage, and secondary diagnostics. Apply precedence INVALID_PROTOCOL → NOT_RUN/BLOCKED_PREREQUISITE → repeatability failure → quality/resource FAIL or diagnostic PASS. Thresholds are frozen per run and remain diagnostic, not an SLA or productivity claim.

RED: wrong denominator, empty ranking conflated with absent label, label leakage, invalid protocol projected to PASS, or one-reviewer pass fails. GREEN: synthetic oracle produces exact numerators/denominators and decision state. REFACTOR: evaluation only consumes declared digests and blinded post-ranking judgments. Check metrics and decision precedence tests.

### T09 — attempts, retries, invalidation, rollback, retention

Depends on T01–T08. Implement immutable attempts, stage transitions, atomic publication, one unchanged transient-I/O retry, `retry_of`, failure ledger, invalidation propagation, and idempotent rollback `AVAILABLE → QUARANTINED → CLEANUP_PENDING → CLEANED|TOMBSTONED`. Every target has a terminal disposition; source is never deleted/rewritten. Tombstones contain only permitted provenance/digest metadata and no raw payload.

RED: changed inputs/config/policy/model/threshold mutate an old run, retry silently overwrites, rollback is non-idempotent, or expired policy permits reads. GREEN: injected failures create sealed attempts, complete ledgers, quarantine and tombstone records. The typed `policy` object in `config/gate0/default.json` must define all five retention classes (`SOURCE_REFERENCE`, `DERIVED_REPLAYABLE`, `DERIVED_RESTRICTED`, `AUDIT_MINIMUM`, `TOMBSTONE`) with owner/authority, start event, expiry event/time zone, permitted readers, post-expiry fields, cleanup action, and rebuildability; effective decisions are published only in `policy_decisions.jsonl`. The failure-ledger `INVALIDATION`/`ROLLBACK` event owns a bytewise-sorted closed artifact-ID set and `membership_digest = SHA-256(LF-joined IDs)`, plus actor/authority, trigger, before/after state, quarantine destination, timestamps, errors, and idempotency key. Tombstones are non-searchable and contain no raw payload, pixels, query text, credentials, or unauthorized locator. REFACTOR: isolate artifact store/clock/policy. Check retry equivalence, invalidation graph, rollback replay, retention transitions, tombstone privacy, and source immutability tests.

### T10 — repeat and operational verification

Depends on T09. Implement read-only `repeat` for frozen-index query replay and full-pipeline replay as separate attempts. For every rank-eligible representation, persist required `vector_digest`, canonical float64 vector encoding descriptor, normalization descriptor, and accumulation descriptor in the representation record owned by `run_manifest.json`; failed/zero/non-finite representations have no vector digest and a required status reason. `ranked_candidates.jsonl` carries `representation_id` as the sole join to that representation record; it has no independent digest-reference field and never a vector sidecar. Compare identity-bearing source/window/target mapping, selected PTS/frame, vector hashes/canonical values, candidate identity/order, exact finite scores, failure ledger, and metrics; runtime/host/RSS/timing may differ and missing thermal data is `NOT_OBSERVED`. Any identity mismatch blocks PASS. Add `scripts/verify-gate0.py` and integrate static artifact-count, schema, secret, no-network/provider, prohibited-later-gate, and documentation checks into the workspace verifier without pretending runtime validation.

RED: changed digest or identity mismatch is accepted; GREEN: unchanged synthetic replay passes and changed fixture/config fails. REFACTOR: verifier reports evidence state explicitly. Check repeatability golden tests, CLI integration, and verifier exit behavior.

### T11 — end-to-end synthetic acceptance and handoff

Depends on T00–T10. Run only checked-in synthetic fixtures and the tiny media-backed smoke fixture. Verify legal CLI order, all 13 artifact outputs, no fourteenth runtime artifact, atomicity, source immutability, no network/provider calls, exact schemas/digests, failure accounting, repeatability, rollback, and final documentation. Produce a bounded implementation receipt; do not process the real archive.

RED: any prohibited side effect or missing evidence blocks execution review. GREEN: all static and synthetic acceptance checks pass with captured commands and artifact digests. REFACTOR: remove redundant tasks/docs while preserving explicit ownership. Final acceptance requires a separate user approval before any production implementation session.

### Required fixture/oracle catalog

The implementation session must create only test-owned fixtures with stable IDs: `cfr_4s`, `vfr_nonunit`, `vfr_negative`, `duplicate_pts`, `missing_pts`, `boundary_end`, and `tie_oracle`. Each fixture records generation/tool version, codec/container or fake-decoder source, exact time base, PTS sequence, duration, duplicate state, expected eight-target schedule, selected PTS/frame or named failure, generation/check-in method, and checksum. The suite must include one tiny media-backed FFmpeg/ffprobe smoke fixture in addition to fake seams. No real-archive media, model weights, vector store, or generated runtime artifact may enter the repository.

## 4. Commands and verification gates

The later implementation session must run tests in narrow task order, then the full Gate-0 suite, then repository checks. Representative commands are:

```bash
python -m pytest tests/gate0 -q                                # after each integrated card
python -m pytest tests/gate0 -q --disable-warnings
python scripts/verify-gate0.py --synthetic-only
bash scripts/verify-workspace.sh
git grep --cached -nE 'AIza|AKIA|github_pat_|sk-|BEGIN .*PRIVATE KEY'
```

The implementation must run with network denied for Gate 0 and test that child processes inherit the boundary. A verifier result is static/synthetic evidence only; real corpus, model feasibility, and runtime performance remain `NOT_OBSERVED` until a separately approved experiment.

The future implementation session must also run the exact bounded matrix below; no real archive is needed for any of it:

```bash
python -m pytest tests/gate0/unit tests/gate0/media tests/gate0/integration -q
python scripts/verify-gate0.py --synthetic-only --deny-network
python scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13
python scripts/verify-gate0.py --secrets --redaction --prohibited-artifacts --no-provider
```

The following table is the sole authoritative task-to-test ownership matrix. For every row, RED runs before the owning code exists and is expected to fail; GREEN runs after the smallest implementation; the verifier column is the required post-GREEN check. Each test file has one owner; shared contract changes are integrated only by the main implementation owner after focused tests pass.

| Task | Owned tests and oracle | RED → GREEN | Verifier/regression |
|---|---|---|---|
| T00 | `tests/gate0/unit/test_config.py`; config/runtime/lock golden | `python -m pytest tests/gate0/unit/test_config.py -q` → same | `scripts/verify-gate0.py --config --digests` |
| T01 | `tests/gate0/unit/test_identity.py`, `test_canonical_json.py`, `test_schemas.py`; 13-file/unknown-field oracle | `python -m pytest tests/gate0/unit/test_identity.py tests/gate0/unit/test_canonical_json.py tests/gate0/unit/test_schemas.py -q` → same | `scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13` |
| T02 | `tests/gate0/integration/test_inventory_policy.py`; authorization/probe oracle | `python -m pytest tests/gate0/integration/test_inventory_policy.py -q` → same | `scripts/verify-gate0.py --inventory --source-immutable` |
| T03 | `tests/gate0/unit/test_split_labels.py`; leakage/blinding oracle | `python -m pytest tests/gate0/unit/test_split_labels.py -q` → same | `scripts/verify-gate0.py --split --labels` |
| T04 | `tests/gate0/integration/test_preflight_egress.py`; bwrap-unavailable, child-DNS/proxy, zero-byte oracle | `python -m pytest tests/gate0/integration/test_preflight_egress.py -q` → same | `scripts/verify-gate0.py --deny-network --no-provider --secrets` |
| T05 | `tests/gate0/media/test_pts.py`, `test_windows.py`, `test_sampler.py`, `test_ffprobe_adapter.py`; nonzero-origin, nonunit-timebase, B-frame/equal-PTS, boundary, VFR catalog | `python -m pytest tests/gate0/media -q` → same | `scripts/verify-gate0.py --sampling --target-conservation` |
| T06 | `tests/gate0/unit/test_arms.py`; normalization/zero-vector/no-fallback oracle | `python -m pytest tests/gate0/unit/test_arms.py -q` → same | `scripts/verify-gate0.py --representations --no-provider` |
| T07 | `tests/gate0/unit/test_ranking.py`; bytewise/rational tie and collision oracle | `python -m pytest tests/gate0/unit/test_ranking.py -q` → same | `scripts/verify-gate0.py --ranking --determinism` |
| T08 | `tests/gate0/unit/test_metrics_decision.py`; denominator/precedence oracle | `python -m pytest tests/gate0/unit/test_metrics_decision.py -q` → same | `scripts/verify-gate0.py --metrics --decision-precedence` |
| T09 | `tests/gate0/unit/test_failure_retention.py`, `test_rollback.py`; cleanup-pending/tombstone/closure oracle | `python -m pytest tests/gate0/unit/test_failure_retention.py tests/gate0/unit/test_rollback.py -q` → same | `scripts/verify-gate0.py --retention --rollback --invalidation` |
| T10 | `tests/gate0/integration/test_cli_repeatability.py`, `test_verifier.py`; vector-digest/replay oracle | `python -m pytest tests/gate0/integration/test_cli_repeatability.py tests/gate0/integration/test_verifier.py -q` → same | `scripts/verify-gate0.py --repeatability --synthetic-only` |
| T11 | `tests/gate0/integration/test_synthetic_acceptance.py`; all fixture/artifact/no-side-effect oracle | `python -m pytest tests/gate0/integration/test_synthetic_acceptance.py -q` → same; RED must fail if any artifact count, side-effect, or synthetic projection is absent, GREEN must pass all synthetic projections | `python -m pytest tests/gate0/unit tests/gate0/media tests/gate0/integration -q && python scripts/verify-gate0.py --synthetic-only --deny-network --schemas --foreign-keys --artifact-count=13 --secrets --redaction --prohibited-artifacts --no-provider && bash scripts/verify-workspace.sh` |

The static verifier must check the exact artifact-owner table, the dependency-closure membership digest, tombstone non-searchability, child-process deny-boundary sentinel, `attempted_bytes != transmitted_bytes` semantics when applicable, and the plan’s target-slot aggregation choice. It must not claim that static checks validate FFmpeg behavior, model quality, real-corpus feasibility, or thermal/resource limits.

### Normative implementation-handoff fields

For this planning task, the exact plan fields below are the single-valued downstream handoff. They clarify implementation shape without adding a Gate-0 capability or a fourteenth artifact. Where the older architecture text says 12 result files, v1.1 plus this plan’s authority ruling controls; where a draft field matrix marks an implementation-required field optional, the required handoff field below controls for a valid rank-eligible run. Any implementation approval that rejects these clarifications must first produce a new versioned specification and re-run this planning task.

- `run_manifest.json.runtime.python_version`, `.os_release_digest`, `.runtime_executable_digest`, `.dependency_lock_digest`, `.config_digest`, and `.blas_thread_control_digest` are required strings. `requirements/gate0.lock` is canonical UTF-8 LF text; `dependency_lock_digest` is SHA-256 over its exact bytes. `config_digest` is SHA-256 over canonical UTF-8 RFC-8785-style bytes of `config/gate0/default.json`. The lock digest is not folded into the config digest.
- `window_sample_manifest.jsonl` selected/terminally mapped rows require `raw_pts_ticks` (integer), `origin_pts_ticks` (integer), `time_base_num` and `time_base_den` (positive integers), `normalized_pts_num` and `normalized_pts_den` (reduced integers), `target_num` and `target_den` (reduced integers), and `mapping_ref` (opaque ID). The exact mapping is `normalized_pts_num = (raw_pts_ticks - origin_pts_ticks) * time_base_num`, `normalized_pts_den = time_base_den`, reduced by GCD. For window `i`, define `relative_num = normalized_pts_num - (4*i)*normalized_pts_den` and `relative_den = normalized_pts_den`; selection is the literal pair of predicates `target_num*relative_den <= relative_num*target_den` and `relative_num*1 < 4*relative_den`, after cross-multiplication and without float/pre-rounding. A failure/omission row may omit `mapping_ref` only when it has no valid PTS mapping and records the named failure. The nonzero-origin oracle covers at least two windows and asserts that the second window still uses the relative end `<4` predicate.
- `run_manifest.json.representations[]` is the canonical representation record. Every rank-eligible record requires `vector_digest`, `vector_digest_algorithm=SHA-256`, `vector_encoding=float64_le_row_major`, `vector_length`, `normalization`, `pooling`, and `accumulation_order`. `vector_digest` hashes the exact little-endian IEEE-754 binary64 bytes of the final normalized vector in row-major element order; no JSON formatting is in its scope. Failed/zero/non-finite records require `representation_status` and `failure_reason` and omit `vector_digest`. `ranked_candidates.jsonl.representation_id` is the sole join; no separate digest-reference field or vector sidecar exists.

The implementation plan, not a generic command example, is the only task-to-test command surface: the matrix below is authoritative, and every task-card `Check` must match its matrix row exactly. In every row, RED is expected to fail because the named behavior/oracle is not implemented; GREEN is accepted only when the named oracle passes: T00 canonical config/lock/runtime fields; T01 13-file/schema/FK/digest validation; T02 authorization and source immutability; T03 split leakage and blinding; T04 bwrap-unavailable, child-DNS/proxy, zero-byte, and secret denial; T05 nonzero-origin/nonunit-timebase/B-frame/equal-PTS/boundary sampling and conservation; T06 vector normalization/zero/no-fallback; T07 total-order ranking/collision; T08 metric denominator/decision precedence; T09 retry/retention/rollback/tombstone closure; T10 CLI/replay/vector digest; T11 complete synthetic no-side-effect acceptance.

## 5. Acceptance, stop, and rollback conditions

Stop immediately and mark the run `GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK`/implementation blocked if a task requires an architecture decision, a cloud/provider dependency, a new persisted artifact, a source mutation, a semantic-to-frame claim, a hidden label input, a relaxed policy, or later-gate capability. Preserve failure artifacts and do not guess.

Execution review is ready only when every task has exact ownership, dependencies, RED/GREEN/REFACTOR checks, schema/fixture paths, provenance/policy obligations, failure/retry/rollback behavior, and a verifier command; all six refinement cycles and fresh red-team review pass; and the explicit implementation approval remains a separate gate.

The following preflight decision table is normative for the later implementation session:

| Condition | Required result |
|---|---|
| Missing effective discovery authorization | no governed read; `BLOCKED_PREREQUISITE`, exit 20 |
| Missing/expired/revoked/mismatched processing policy or retention inputs | no derived artifact; `BLOCKED`/`INVALID_PROTOCOL` as applicable, exit 20/30 |
| Source digest or identity mismatch | dependency closure, quarantine, `INVALID_PROTOCOL`, exit 30 |
| Forbidden network/provider/proxy attempt | one redacted `EGRESS_BLOCKED` event, transmitted bytes 0, no stage success |
| Missing/ambiguous PTS or unaccounted target | named coverage failure; if protocol cannot account, `INVALID_PROTOCOL`, exit 30 |
| Quality/resource failure with complete accounting | valid negative evidence, `FAIL`, exit 10 |
| Missing corpus/model/reviewer/fixture before a valid attempt | `NOT_RUN` with `BLOCKED_PREREQUISITE`, exit 20 |
| Repeatability identity mismatch | repeatability failure; never `PASS` |

## 6. Checkpoint and integration strategy

Use one approved implementation branch with small commits by task card: `gate0: contract`, `gate0: inventory`, `gate0: temporal`, `gate0: arms`, `gate0: ranking`, `gate0: evaluation`, `gate0: failure`, and `gate0: verification`. Before each integration checkpoint run the focused suite and secret/prohibited-artifact scans. Never commit credentials, weights, large media, caches, vectors, or external source. Preserve source and all failure/provenance records. The main agent or designated implementation lead remains the sole integrator for shared contracts.

## 7. Plan-to-spec traceability

T00–T01 cover identity, statuses, exactly 13 artifacts, canonical serialization, and schema annex. T02–T04 cover discovery/processing authorization, inventory, policy, split, labels, blinding, frozen inputs, and zero-egress. T05 covers all temporal/VFR/PTS/2-FPS obligations. T06–T08 cover the two declared arms, ranking, metrics, threshold and decision semantics. T09–T10 cover failure, invalidation, rollback, retention, repeatability, and verifier obligations. T11 covers synthetic acceptance and the explicit no-real-archive boundary. No task authorizes later gates.
