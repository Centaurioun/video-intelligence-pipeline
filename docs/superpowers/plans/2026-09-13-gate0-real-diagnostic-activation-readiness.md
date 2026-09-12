# Gate-0 Real Diagnostic Retrieval Activation/Readiness Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. This is a planning artifact; it does not authorize execution. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the repository from `M3_SYNTHETIC_READY` to a separately evidenced, owner-authorized readiness state for one frozen real Gate-0 diagnostic retrieval run, without executing that run in this plan.

**Architecture:** Keep the Gate-0 runtime deterministic, local-only, single-process-attributable, and independent of Pilot-1 orchestration. Complete a read-only preflight and authorization package first; only after every scored-run gate is `READY` may a future activation execute the existing T00–T11 pipeline against an owner-approved already-local corpus. Any missing corpus, policy, human-label, model, runtime, sandbox, capacity, or provenance prerequisite stops the run as `BLOCKED_PREREQUISITE`, `REQUIRES_USER_AUTHORIZATION`, or `NOT_OBSERVED`; it is never converted into retrieval evidence.

**Tech Stack:** Repository-local Python 3.11.9/`requirements/gate0.lock`, `scripts/gate0-run.sh`, `python -m gate0.cli`, FFmpeg/ffprobe for source-native probing, the existing JSON/JSONL Gate-0 schemas and verifier, one offline local text-to-image embedding adapter, and local filesystem artifacts only.

**Spec:** `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` (blob `55a90e54580f116119103e4d8231f73dfc1d7f0d`), overlaid by `docs/implementation-spec-v1.1.1-erratum.md`, with implementation interfaces in `docs/implementation-spec-v1.1.md`, `docs/plans/2026-09-12-gate0-implementation.md`, and `docs/architecture/CANONICAL_CONTRACTS.md`.

## Global Constraints

- The scientific question is exactly: **Can one locally executed sampled visual semantic retrieval arm improve an editor's chance of finding a useful visual moment within the first ten ranked candidates over the declared transparent metadata floor?**
- This plan is preparation only: no real/protected media read, decode, hash, probe, label, embedding, model download, provider/cloud call, network egress, or scored run.
- The only intended semantic arm is one offline local text-to-image embedding model; no cloud/provider fallback, ASR, VDF, fusion/reranking, vector service, Drive materializer, scheduler, UI, editing/rendering, or Gate 1–3 work.
- Use an owner-approved, already-local 60–120 minute corpus spanning at least three recording sessions and six source revisions; source identity, revision, session/copy grouping, policy, and retention are immutable evidence.
- Freeze known exact-byte, transformed, partial-copy, and same-session groups before any allocation; no group may cross development and evaluation.
- Development is optional and source-disjoint: at most 10–15 minutes and exactly eight separate development queries; it never contributes to the evaluation denominator.
- Evaluation is exactly 32 queries: 24 positive (six per appearance, visible action, interaction, and scene/composition/camera-movement family) plus eight plausible absent queries. Preserve query text in the editor's actual language.
- Two independent human labelers inspect the full evaluation corpus, use grades 0/1/2, adjudicate disagreements, record interval uncertainty, and perform a blinded union-of-top-ten review after ranking. One-person evidence is exploratory only.
- The metadata floor is exactly the frozen unchanged-query/original-basename/immediate-parent token-set Jaccard baseline; it consumes no annotations, transcript, generated title, or model description.
- Use fixed four-second non-overlapping half-open technical windows and the declared 2 FPS targets `0.0, 0.5, 1.0, ...` within each window. Select the first decoded presentation frame at or after each target, deduplicate repeated frames, and record source-native PTS/time-base/stream/missing coverage. Never infer frames from seconds times nominal FPS.
- L2-normalize frame vectors, mean and renormalize each window vector, L2-normalize the query, and rank by exact local cosine with the frozen tie rule. Freeze model/weights/processor/runtime/precision/preprocessing/window profile/space/config digest before held-out labels are accessed.
- Produce the contract's 13 result artifacts only: `source_manifest.json`, `discovery_authorizations.jsonl`, `policy_decisions.jsonl`, `split_manifest.json`, `queries.jsonl`, `gold_events.jsonl`, `window_judgments.jsonl`, `window_sample_manifest.jsonl`, `run_manifest.json`, `ranked_candidates.jsonl`, `runtime_and_failure_ledger.json`, `metrics.json`, and `gate_decision.md`.
- Primary metric is query-macro grade-2 `Hit@10` over exactly 24 positive queries. Report numerator/denominator, six-query family results, paired difference versus metadata floor, every failure, and secondary Hit@1/5, MRR@10, grade-2 Precision@10, graded nDCG@10, duplicate occupancy, cold/warm latency, resources, and coverage failures. Absent queries are separate; no calibrated abstention claim.
- Freeze provisional diagnostics before labels are accessed: semantic Hit@10 at least 20/24, paired lift at least 5/24, and at least 3/6 in every positive family. These are reversible protocol thresholds, not SLAs or editor-time claims.
- Run the index twice from identical frozen inputs/configuration; require identical candidate identities/coverage, primary hit count, and top-ten order under the tie rule. Record p50/p95 timing (three randomized warm passes; cold load separately), indexing time, peak RSS, storage/index bytes, source minutes/windows/samples, hardware/OS/accelerator, and thermal observations. Initial provisional limits are warm p95 at most 5 s, indexing at most 4 h, and peak RSS below 80% of installed RAM.
- Identity mismatch, source mutation, unauthorized processing/egress, missing provenance, label leakage/invalid labels, or missing coverage is `INVALID_PROTOCOL` and blocks promotion. Quality/resource failure is valid negative evidence. Preserve source media and all failure/provenance/tombstone records.
- Pilot-1 `KEEP_2_CONTROLLERS` is repository-process evidence only. It must not enter the Gate-0 run, result, timing budget, or retrieval claim.

## Current Evidence and State Boundary

- Frozen base observed: canonical `main@2dcea7bed61c81657e8d6372b7b7a79a8fcbf9d1`, equal to `origin/main` at planning start.
- Pilot-1 terminal state: `PILOT_1_COMPLETE`; certified candidate `a833667d4a541849bd4fad6be027281d21632bd3`; issue-16 evidence head `c3e56e8741927798ca3cbf00d18a68f81ba71930`; measured disposition `KEEP_2_CONTROLLERS`.
- Gate-0 maturity remains `M3_SYNTHETIC_READY`, evidenced by `docs/gate0/implementation-receipt.md` and the checked-in T00–T11 implementation/tests. Synthetic verifier/test evidence is not real corpus, model, decoder, resource, or host-sandbox evidence.
- The current configured semantic identity is `NOT_OBSERVED`, weights/processor/space are zero/unknown placeholders, and the configured exact host paths `/usr/bin/bwrap` and `/usr/bin/python3.11` are absent on the planning host. These are observations, not permission to install or download.
- No real Gate-0 corpus/run directory was found; only checked-in fixtures and `.venv-gate0` are present. Protected/archive paths were not inspected.

## Prerequisite Matrix (must be rerun by the future activation)

| Prerequisite | State at this planning turn | Evidence / blocking condition | Required transition evidence |
|---|---|---|---|
| 1. Corpus identity and local availability | `NOT_OBSERVED` | No authorized corpus path was inspected; no 60–120 minute, 3-session/6-revision manifest exists. | Owner supplies an already-local path; T02 produces immutable occurrence/revision/stream/content/probe manifest with measured duration and required coverage. |
| 2. Corpus processing authorization/policy | `REQUIRES_USER_AUTHORIZATION` | Current task forbids real/protected processing; only synthetic policy fixtures exist. | Owner signs local-only discovery and distinct processing decisions with purpose, revision scope, artifact types, retention, expiry/revocation, and zero-egress boundary; T02/T04 FK validation passes. |
| 3. Development/evaluation split feasibility | `NOT_OBSERVED` | Session/copy/revision groups and source-disjoint 10–15 minute subset are unknown. | Group manifest is complete before allocation; no group crosses splits; exactly 32 held-out evaluation queries and exactly eight development queries are bound. |
| 4. Human labeler availability and independence | `REQUIRES_USER_AUTHORIZATION` | No named independent two-person labeling/adjudication commitment is present. | Owner names two independent labelers, rubric/adjudicator, availability, blinded review procedure, and retained signed/digested judgments. |
| 5. Frozen query set availability | `NOT_OBSERVED` | No real-corpus language-preserving 24+8 query artifact exists. | Owner freezes `queries.jsonl` before held-out ranking: 24 positives (6/family) + 8 plausible absent + 8 separate development; query language is preserved. |
| 6. Local semantic model identity | `NOT_OBSERVED` | Config says `NOT_OBSERVED`; no selected local model/space identity. | Development-only selection record names one model, processor, space/dimension/dtype, preprocessing/instructions, and capability rationale. |
| 7. Model license | `NOT_OBSERVED` | No local model/license evidence is present. | Retained local license/notice and compatibility decision explicitly permit this offline evaluation and artifact retention. |
| 8. Model weights/runtime already local | `NOT_OBSERVED` | No weights or model runtime was found/inspected; downloading is forbidden. | Owner points to already-local immutable weights/runtime and digests them; otherwise a separate model-download/install authorization is required and this run remains blocked. |
| 9. Model smoke feasibility on intended machine | `NOT_OBSERVED` | No model may be loaded in planning; no intended machine/model smoke evidence. | After model authorization and before labels, run local development-only smoke with fixed preprocessing and record success, dimension, finite vectors, memory/time, and no network. |
| 10. Exact Python/runtime environment | `NOT_OBSERVED` | Repository lock requires pytest 8.3.3/Python 3.11.9; current required `/usr/bin/python3.11` is absent. | On intended execution host, capture interpreter/stdlib/dependency/FFmpeg/ffprobe/BLAS digests and exact lock verification; do not install during planning. |
| 11. Linux sandbox/process boundary (`/usr/bin/bwrap` + Python child) | `NOT_OBSERVED` | `/usr/bin/bwrap` and `/usr/bin/python3.11` are absent here; synthetic attestation is not host observation. | Observe the actual launcher: final argv/mount-policy digests, read-only input/repo mounts, output-only write mount, `--clearenv`, `--unshare-net`, child-network sentinel, and successful required Python child execution. This observation is required before a scored run because the contract treats missing attestation as fail-closed. |
| 12. Storage/RAM/compute budgets | `NOT_OBSERVED` | No real corpus/model run has measured decode/index/query resources. | Intended host preflight records installed RAM, free storage, accelerator/CPU, thermal policy; development smoke and corpus estimate remain within provisional budgets; scored run records actual p50/p95/RSS/index growth. |
| 13. Deterministic source PTS/time-base probing | `NOT_OBSERVED` | No protected source was probed; fixtures only validate seams. | T02/T05 run source-native ffprobe/decode evidence per selected stream, including non-zero origin/VFR/duplicate/missing PTS cases; no FPS inference; all windows have coverage/failure rows. |
| 14. Network-deny behavior | `READY` for synthetic contract, `NOT_OBSERVED` for host | Static/child sentinel tests and local-only policy exist; actual host child boundary is absent. | Host sandbox observation shows denied DNS/proxy/loopback/provider attempts and zero transmitted bytes; any failure blocks. |
| 15. Required artifact/verifier paths | `READY` for synthetic implementation, `NOT_OBSERVED` for real run | Schemas, verifier, launcher, and receipt exist; no real output set exists. | Future run writes exactly 13 artifacts, all schema/FK/digest/retention-valid; verifier, secret/prohibited-artifact scans, repeat comparison, and workspace checks pass. |

### Matrix interpretation

`READY` means repository evidence is sufficient for the specific synthetic/readiness claim, not that a real run is authorized. `NOT_OBSERVED` means no claim may be made yet. `REQUIRES_USER_AUTHORIZATION` is a decision the executor must not infer. `BLOCKED_PREREQUISITE` is the terminal preflight status when an authorization has not been granted or a required observation fails. A future activation may proceed to scored labels only when every row is `READY`; otherwise it must stop before held-out ranking.

## Bounded Work Packages

### Task 1: Freeze the planning and activation boundary

**Files:**
- Read: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`, `docs/audits/2026-09-13-post-issue16-pilot1-reconciliation.md`, `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`.
- Read: `docs/implementation-spec-v1.1.md`, `docs/implementation-spec-v1.1.1-erratum.md`, `docs/plans/2026-09-12-gate0-implementation.md`, `docs/architecture/CANONICAL_CONTRACTS.md`.
- Verify: `docs/gate0/implementation-receipt.md`, `config/gate0/default.json`, `requirements/gate0.lock`, `scripts/gate0-run.sh`, `scripts/verify-gate0.py`.

- [ ] Confirm the future activation starts from a fresh frozen SHA and records the contract blob `55a90e54580f116119103e4d8231f73dfc1d7f0d`, config digest, lock digest, and plan/goal blobs.
- [ ] Confirm no Issue #17 tracker exists; do not create one. The inactive repository Goal is the only Issue-17 planning artifact.
- [ ] Confirm no protected/archive path is opened and no model/provider/network operation occurs during readiness planning.
- [ ] Verify `git diff --check`, the workspace verifier, and secret/prohibited-artifact scans before any later activation branch is proposed.

### Task 2: Perform read-only host and workspace preflight

**Files:**
- Read: `config/gate0/default.json`, `requirements/gate0.lock`, `scripts/gate0-run.sh`.
- Future artifact: a local-only preflight record outside the 13 result artifacts, or an append-only readiness memo under the activation run directory; it must not contain protected bytes or labels.

- [ ] Check, without installation, the exact interpreter, lock, FFmpeg/ffprobe, BLAS-thread setting, available RAM/storage, and intended output mount.
- [ ] Check `/usr/bin/bwrap` and `/usr/bin/python3.11` existence, executable identity/digest, and the actual launcher child process boundary. If either is absent, stop `BLOCKED_PREREQUISITE`; do not fallback to unsandboxed execution.
- [ ] Observe clear-environment, read-only repo/input mounts, output-only writable mount, network namespace denial, and child-network sentinel on a harmless non-corpus probe. Record `NOT_OBSERVED` rather than substituting synthetic attestation.
- [ ] Exercise only repository fixtures for verifier/secret/prohibited-artifact checks; do not point any command at protected media.

### Task 3: Obtain and validate corpus/policy authority without processing media

**Files:**
- Future inputs/artifacts: owner-provided local corpus root, owner policy decision package, `source_manifest.json`, `discovery_authorizations.jsonl`, `policy_decisions.jsonl`.
- Interfaces: T02 inventory and v1.1.1 policy FK/ownership rules; `src/gate0/policy.py`, `src/gate0/inventory.py`, `src/gate0/stages/inventory.py`.

- [ ] Obtain the owner's explicit decision identifying the already-local 60–120 minute corpus, allowed local read/probe/process purposes, retention, reviewers, and no-egress rule. If the path is protected and authorization is absent, stop and request that owner input.
- [ ] With discovery authorization only, inventory occurrence/revision/stream identity, byte/hash/probe evidence, session/revision/copy relations, and actual content coverage. No embedding or label reads occur in discovery.
- [ ] Publish exactly one discovery `PolicyDecision` for the complete ordered revision scope and have each discovery authorization reference only its ID. Then obtain a distinct `PROCESS` decision before derived processing.
- [ ] Fail closed on unknown/duplicated/expired/revoked/scope-mismatched IDs, embedded duplicate decisions, or artifact/purpose mismatch. Preserve no partial discovery artifacts on failed FK validation.

### Task 4: Freeze source-disjoint allocation and query/label protocol

**Files:**
- Future artifacts: `split_manifest.json`, `queries.jsonl`, `gold_events.jsonl`, `window_judgments.jsonl`.
- Interfaces: `src/gate0/split.py`, `src/gate0/labels.py`, `schemas/gate0/split_manifest.json`, `schemas/gate0/queries.json`, `schemas/gate0/gold_events.json`, `schemas/gate0/window_judgments.json`.

- [ ] Before any arm ranks held-out media, finalize known group relations and allocate a source-disjoint optional development subset (10–15 minutes maximum) and the evaluation set. Verify at least three sessions/six revisions remain in evaluation as declared.
- [ ] Freeze exactly eight development queries and exactly 32 evaluation queries (24 positive, six per family; eight plausible absent) in the editor's actual language. Record query-set digest, language, author, freeze time, and no model-derived rewriting.
- [ ] Have two independent labelers inspect the full evaluation corpus, create revision-keyed event intervals, apply grade 0/1/2, record uncertainty, adjudicate disagreements, and digest the gold/judgment versions. Keep labels out of ranker inputs.
- [ ] Pre-register the blinded union-of-top-ten review and invalidation rule: any new positive or mistaken absent label invalidates the held-out label version and makes the result exploratory.

### Task 5: Select and freeze one local semantic arm on development data only

**Files:**
- Future run-manifest fields: model/weights/processor/runtime/precision/preprocessing/window/space/config digests.
- Interfaces: `src/gate0/adapters/embedding.py`, `src/gate0/arms/semantic.py`, `config/gate0/default.json`, `schemas/gate0/run_manifest.json`.

- [ ] Use only an already-local model/runtime. If absent, stop `REQUIRES_USER_AUTHORIZATION` and identify the exact separate authorization needed for model download/install; do not download during this task.
- [ ] Record model identity, immutable weights digest, processor digest, license/notice, dimension/dtype, instructions/preprocessing, space ID, runtime/precision, and local-only boundary. Reject unknown or incompatible license.
- [ ] Run a development-only smoke on the intended host before held-out labels are accessed. Require finite normalized vectors, expected dimension, stable preprocessing, bounded memory/time, and zero network.
- [ ] Freeze the selected arm and all configuration digests before evaluation allocation is opened. Any later change starts a new experiment version.

### Task 6: Execute the eventual frozen Gate-0 scored run

**Files:**
- Run output: exactly the 13 artifacts listed in Global Constraints.
- Interfaces: `scripts/gate0-run.sh`; T00–T11 stage modules under `src/gate0/stages/`; `python -m gate0.cli evaluate` and `repeat` contracts from the v1.1.1 erratum.

- [ ] Run the complete preflight again and require all matrix entries `READY`, owner processing authorization effective, actual sandbox attestation present, model smoke passed, and frozen input/config/query/gold digests bound in `run_manifest.json`.
- [ ] Inventory and process immutable sources using source-native PTS/time-base evidence; form four-second half-open windows and declared 2 FPS target slots; record missing/duplicate/non-finite coverage failures explicitly.
- [ ] Rank both arms locally with exact normalized cosine and frozen total-order tie rule. Do not expose gold labels to ranking, and do not add transcript/provider/fusion/vector-service inputs.
- [ ] Publish metrics and the owner-authorized `gate_decision.md` only after validity, policy/preflight, blinded review, and repeat state are available. Report absent queries separately and do not infer editor-time savings.
- [ ] Repeat the index twice with the exact `repeat` CLI binding (`frozen-index` or `full-pipeline`, predecessor run ID, frozen input digest). Require identity/coverage/hit-count/top-ten-order equality; one transient local-I/O retry is allowed only if both attempts are unchanged and recorded.

### Task 7: Close, rollback, and promotion-bound the result

**Files:**
- Future `runtime_and_failure_ledger.json`, `metrics.json`, `gate_decision.md`, retained manifests/tombstones, and a separate activation receipt.

- [ ] If protocol validity fails, mark `INVALID_PROTOCOL`, quarantine derived outputs, preserve manifests/failures/tombstones, and do not interpret quality metrics.
- [ ] If valid quality/resource thresholds fail, retain a valid negative diagnostic result and permit only one preregistered Gate-1 comparison after failure attribution; do not shop providers or relax thresholds.
- [ ] If valid thresholds pass, record only a bounded Gate-1 benchmark proposal on fresh stratified data for one named capability; do not authorize cloud, archive scaling, editing, UI, or production deployment.
- [ ] Run workspace verifier, schema/FK/artifact-count/digest checks, secret/prohibited-artifact scans, and final repository synchronization before declaring the future task complete.

## Decision: must actual sandbox execution precede scoring?

Yes. The contract and implementation are fail-closed around `/usr/bin/bwrap`, `/usr/bin/python3.11`, exact launcher argv/mount digests, clear environment, network namespace isolation, and child-network sentinel. Synthetic attestation proves only the validator contract. Because the current receipt explicitly says actual host enforcement is `NOT_OBSERVED` and the planning host lacks both required binaries, a future scored corpus run must first observe the real process boundary on the intended machine. Unsandboxed or synthetic-only execution cannot be promoted to a scored Gate-0 result.

## Transition criteria (no invented maturity label)

The repository remains `M3_SYNTHETIC_READY` after this planning commit. The next state is intentionally named **`GATE0_REAL_RUN_READY_PENDING_ACTIVATION`** only as a proposed execution-state label, not as an existing maturity promotion: it may be recorded only after all 15 matrix rows are `READY`, owner corpus/process authorization is effective, two-labeler/query/gold digests are frozen, one local model/license/runtime is observed and smoke-tested, host sandbox/network-deny behavior is observed, capacity/PTS evidence is recorded, and the exact 13-artifact/verifier plan is acceptance-checked. A future scored execution then yields `benchmark_status=VALID`, `PASS`, or `FAIL` (or `INVALID_PROTOCOL`/`NOT_RUN`) according to the frozen contract; it does not automatically promote product maturity. Any failed prerequisite leaves maturity at `M3_SYNTHETIC_READY`.

## Genuine ambiguity audit

No genuine Gate-0 design or contract ambiguity remains on current evidence. The v1.1.1 erratum resolves discovery-policy serialization/ownership, purpose mapping, exact evaluation/repeat CLI, and gate-decision ownership. The only open items are external prerequisites or observations—corpus owner/policy, human labelers, local model/license/weights/runtime, intended-host sandbox, capacity, and source-native probing—not unresolved design choices. If a future host or owner input contradicts a frozen clause, stop with `INVALID_PROTOCOL`/`BLOCKED_PREREQUISITE` and version the contract before proceeding; do not improvise.

## Future activation forbids

The eventual activation remains forbidden from cloud/provider fallback, protected-media upload, ASR/transcript search, VDF execution, canonicalization, fusion/reranking, Qdrant/LanceDB/vector service, Drive materialization, proxy lifecycle, queue/scheduler/durable event infrastructure, Google Video Analyzer reuse, custom UI, OTIO/Premiere/FFmpeg export/render, crop tracking, Reel planning, AI QC, MCP/agent orchestration inside the experiment, full-archive indexing, Gate 1–3 execution, production promotion, or destructive source cleanup.

## Plan self-review

- Spec coverage checked against every Gate-0 contract section: question/scope, corpus/grouping, query/labels/blinding, two arms, windows/sampling/PTS, 13 artifacts, primary/secondary metrics, thresholds, repeatability/resources, failure/rollback/promotion, and prohibited dependencies.
- Placeholder scan: no `TBD`, `TODO`, or unspecified implementation step; absent external facts are explicitly classified `NOT_OBSERVED` or authorization-dependent.
- Type/CLI consistency: the plan uses the v1.1.1 `evaluate --review-input` and `repeat --mode --predecessor-run-id --frozen-input-digest` contracts and the existing artifact/schema names.
- Scope check: no repository production code, protected media, model, dependency, provider, cloud, or canonical `main` file is changed by this planning task.
