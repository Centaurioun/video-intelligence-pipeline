# VIP Archive Retrieval Quality Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` to implement this plan task-by-task. The plan requires test-first work, stage-level independent review, and explicit Owner authorization before any real-media run.

**Goal:** Establish deterministic local video indexing, independently measurable frame retrieval quality, and separately measured temporal-event coverage with complete experiment evidence.

**Architecture:** Preserve the historical RQ/01 evaluator, protocol, labels, and run artifacts. Add narrowly versioned retrieval-quality evaluation and run-evidence adapters that reuse the persistent indexer's provenance and existing manifest/receipt/review-bundle patterns. Keep synthetic/read-only integrity work separate from real-source validation; no real video stage can start until the evidence-instrumentation readiness gate passes.

**Tech Stack:** The repository's one Python interpreter `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`; existing pytest, NumPy, PyTorch/Transformers and local pinned SigLIP2; existing FFprobe/FFmpeg-backed media path; repository JSON/JSONL/CSV, digest, schema, receipt, Git and GitHub PR workflows. Do not add a package or model dependency without an S0 evidence-backed need and separate approval.

**Spec:** `docs/superpowers/specs/2026-11-23-vip-archive-retrieval-quality-design.md`

## Global Constraints

- Use only `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` for Python commands; do not create another environment.
- Do not modify or reinterpret historical `VIP/RETRIEVAL-QUALITY/01`, its protocol, results, 177-row human review, legacy metric adapter, or their existing tests.
- New evaluator behavior uses a separately versioned module/schema and reports every frozen query, denominator, population, and pool-completeness state.
- Before any new real-video/source validation—including S1's bounded integrity sample—prove that run logging and evidence instrumentation pass the readiness checks in Task 4. Synthetic tests and read-only code inspection may proceed before then.
- Before a real-media task begins, obtain and record explicit Owner authorization for that task's exact source scope, operation, retention, and output location. This plan is not execution authorization.
- The owner-authorized model stays pinned to the existing local SigLIP2 checkpoint/revision. No download, model change, external provider, cloud, or network inference.
- Preserve source media and never derive frame position from nominal FPS when source-native integer PTS and rational timebase are available.
- A sampled frame PTS is a point observation, never a movement start/end or edit boundary.
- Keep `LOCAL_FULL_EVIDENCE` complete and restricted. Publish only a reviewed `GITHUB_REVIEW_BUNDLE` allowlist; never publish raw video, embeddings/vector stores, full source crosswalks, credentials, or PR #274 data.
- `OWNER_EXPLORATORY_LABELS` and AI diagnostics may inform development; official semantic-accuracy claims require the independent human protocol, adjudication, and Owner disposition. No Gate promotion is in this plan.
- Make one writer responsible for each shared source path and each run-output directory. Commit focused, reviewable units; do not alter the dirty integration checkout.

## Review Focus

1. **Underfilled, zero, or absent retrieval output:** test returned-count denominators, successful zero results, and missing execution records as distinct states in the v2 evaluator.
2. **Source/stream/sample/vector identity drift:** test source mutation, stream mismatch, PTS/timebase mismatch, row reordering, vector truncation, and stale generation receipts in the persistent-index test suite.
3. **Temporal claims from sparse frames:** test native PTS preservation and prove that frame relevance, event coverage/localization, and sampling misses are separate metrics.
4. **Evidence gate bypass:** test that missing run identity, event, artifact, or provenance records reject readiness before any real-source workflow can begin.
5. **Development/holdout contamination:** test exact duplicate source hashes, known session/occurrence relationships, and paraphrase groups remain in one split.

---

## Worktree and Dependency Order

Start implementation only in a fresh feature worktree based on the then-current, synchronized `origin/main`. Preserve the existing integration checkout and branch.

```text
S0 baseline reconciliation
 ├─ S1-SYN: identity invariants and synthetic/read-only verification
 ├─ S2-EVAL: separate v2 metric evaluator + regression suite
 └─ S2-EVIDENCE: run/event/manifest instrumentation + positive/negative readiness checks
       ├─ S1-REAL: bounded real-source identity verification (blocked until S2-EVIDENCE passes)
       ├─ S3: preregistered sampling and event-coverage study
       ├─ S4: measured retrieval/runtime changes
       ├─ S5: bounded held-out validation and human review
       └─ S6: incremental 130-source expansion
```

S1's synthetic and read-only tasks can run before S2. Its real-source validation subtask cannot. S3–S6 require both S2-EVAL and S2-EVIDENCE to be accepted. Each stage ends in a fresh independent review of its exact diff and evidence before dependent stages proceed. Review is an engineering quality gate, not a Gate certification.

## File and Interface Map

### Existing implementation to inspect and reuse

- `experiments/persistent_local_index/media.py`: `probe_stream`, `sample_one_pass`, `SampledFrame`, source-native PTS/timebase, and frame extraction.
- `experiments/persistent_local_index/indexer.py`: `index_one_source`, source snapshot, generation row append, and failure recording.
- `experiments/persistent_local_index/model_space.py`: `SemanticSpace`, `GenerationSpec`, model/processor digests, generation identity, and manifest compatibility.
- `experiments/persistent_local_index/generation_provenance.py`: artifact digests and verified generation receipts.
- `experiments/persistent_local_index/storage.py` and `search.py`: committed-row/vector recovery, exact generation reads, and source-bound search results.
- `src/vip_fvs/source_snapshot.py`, `core_generation_evidence.py`, `multi_source_retrieval.py`: source and candidate evidence contracts.
- `src/vip_fvs/review_bundle.py`, `real_receipt.py`, and `schemas/vip_fvs/`: canonical digest, atomic sealed bundle, receipt, and artifact schema patterns.
- `experiments/retrieval_quality/metrics.py`, `review_input.py`, `tests/retrieval_quality/test_metrics.py`, and `test_review_input.py`: read-only historical behavior and compatibility evidence.
- `docs/agent-runs/vip-authentic-pilot/runs/20261123T193500+0300-siglip2-authentic/`: immutable PR #325 baseline run artifacts.

### New files, only when their task starts

- `experiments/retrieval_quality/metrics_v2.py`: new metric version; no changes to `metrics.py`.
- `schemas/retrieval_quality/metrics_v2.schema.json`: v2 evaluator input/output state contract.
- `experiments/retrieval_quality/run_evidence.py`: minimal run recorder and readiness verifier, built around repository canonical digest/atomic-publication patterns.
- `schemas/retrieval_quality/run_evidence_v1.schema.json`: run identity, stage/event, measurement, warning, and artifact manifest contract.
- `experiments/retrieval_quality/sampling_study.py`: sampler comparison harness retaining native PTS and recording per-policy resource/evidence provenance.
- `experiments/retrieval_quality/event_reference.py` and `schemas/retrieval_quality/event_reference_v1.schema.json`: validate independently reviewed source-native event intervals and uncertainty.
- New tests live under `tests/retrieval_quality/`; persistent-index regression tests live beside their existing counterparts under `experiments/persistent_local_index/tests/`.
- Future local full evidence and sanitized review bundles go under the owner-approved pilot output root, outside the source tree. Only an allowlisted, reviewed bundle may enter Git.

The first S0 task confirms that these are the narrowest safe boundaries. If an existing compatible writer or schema is found, extend it rather than adding a parallel framework; record any resulting path change before implementation and update this plan's durable run state.

## S0 — Baseline Reconciliation

### Task 0.1: Record an evidence-backed baseline inventory

**Files:**
- Create: `docs/agent-runs/vip-archive-retrieval-quality-01/S0_BASELINE_RECONCILIATION.md`
- Read: the approved specification's references, the PR #325 run folder, current indexer/search/provenance code, and historical RQ/01 protocol/results.

**Steps:**

- [ ] Record the exact Git SHA, PR #325 run ID, immutable artifact references, model/revision, generation, 15 sources, 139 samples, 4.5-second cadence, five queries, and 25 ranked rows as artifact-supported facts.
- [ ] Record post-run still/model-view provenance separately from inference-time input; list every `NOT_OBSERVED` timing/resource field without backfilling it.
- [ ] Record the tokenizer warning and the lack of human-gold acceptance; preserve `GOLD_ACCEPTED=false`.
- [ ] Verify the P@k discrepancy from the frozen protocol, `metrics.py`, and existing test helper. State that the helper produces 11 candidates and does not discriminate the denominator rule.
- [ ] Run `git diff --check` and verify that the inventory adds no source paths, video data, or derived images.
- [ ] Commit only the inventory after a stage-level independent review.

**Acceptance:** The baseline is independently traceable; historical files are unchanged; each statement is labeled with its actual evidence status; open risks and stop conditions are listed.

## S1 — Deterministic Index Integrity

### Task 1.1: Add synthetic integrity regressions before behavior changes

**Files:**
- Test: `experiments/persistent_local_index/tests/test_indexer.py`
- Test: `experiments/persistent_local_index/tests/test_media_pts.py`
- Test: `experiments/persistent_local_index/tests/test_source_lifecycle.py`
- Test: `experiments/persistent_local_index/tests/test_storage.py`
- Modify only if a failing test demonstrates a gap: `experiments/persistent_local_index/indexer.py`, `storage.py`, `generation_provenance.py`, `search.py`, `model_space.py`.

**Steps:**

- [ ] Add a regression proving the stored source SHA, stream index, integer PTS, rational timebase, row ID, and generation ID on an indexed synthetic fixture agree with the source probe and sample rows.
- [ ] Import the already-existing `probe_stream` and `sample_one_pass` from `persistent_local_index.media`; retain the file's existing `synth_video`, `make_spec`, `make_image_embedder`, `index_one_source`, `open_or_create_generation`, and `connect_db` fixtures/imports.

```python
def test_index_rows_bind_source_stream_pts_and_timebase(index_root, tmp_path):
    video = synth_video(tmp_path / "media" / "source.mp4", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    result = index_one_source(video, generation, spec, make_image_embedder())
    stream = probe_stream(video)
    samples = sample_one_pass(video, spec.sampling_interval_seconds, tmp_path / "expected")
    conn = connect_db(generation)
    rows = conn.execute(
        "SELECT source_sha256, stream_index, pts, timebase_num, timebase_den "
        "FROM samples ORDER BY row_id"
    ).fetchall()
    conn.close()
    assert result.disposition == "INDEXED"
    assert [tuple(row) for row in rows] == [
        (result.source_sha256, stream.stream_index, frame.pts,
         frame.timebase_num, frame.timebase_den)
        for frame in samples
    ]
```

- [ ] Run the focused regression against current code. If it passes, record the invariant as an existing verified capability and make no change for it; if it fails, record the behavioral failure before changing implementation.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q experiments/persistent_local_index/tests/test_indexer.py::test_index_rows_bind_source_stream_pts_and_timebase
```

- [ ] Add fail-closed cases for changed source bytes after snapshot, mismatched stream, invalid timebase, vector row reorder/truncation, generation/spec mismatch, duplicate source locations, and incomplete/corrupt receipt.
- [ ] Run each newly introduced fail-closed regression individually and verify that any failure is behavioral, not collection/import/setup.
- [ ] Implement the smallest fix only for an observed gap in the existing snapshot/generation/search path; do not make a new indexing subsystem.
- [ ] Re-run the focused tests and then `experiments/persistent_local_index/tests/test_indexer.py`, `test_media_pts.py`, `test_source_lifecycle.py`, `test_storage.py`, and `test_search.py` with the sole project interpreter.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q experiments/persistent_local_index/tests/test_indexer.py experiments/persistent_local_index/tests/test_media_pts.py experiments/persistent_local_index/tests/test_source_lifecycle.py experiments/persistent_local_index/tests/test_storage.py experiments/persistent_local_index/tests/test_search.py
```

- [ ] Commit the identity fix and tests as one bounded change; obtain a fresh independent review before S1-SYN is accepted.

**Acceptance:** All synthetic binding and recovery regressions pass; mismatched identity fails closed; all original source-native PTS/timebase values survive search; old RQ/01 and PR #325 artifacts remain unchanged.

### Task 1.2: Real-source identity verification (conditional)

**Files:**
- Create: a new local evidence record under the authorized run's `LOCAL_FULL_EVIDENCE` directory.
- Reuse: `experiments/persistent_local_index/media.py`, `indexer.py`, `generation_provenance.py`, `core_generation_evidence.py`.

**Hard dependency:** Tasks 2.2 and 2.3 evidence-instrumentation readiness pass and their readiness receipt is bound to this exact run. Obtain separate Owner approval for the exact source subset before opening any media. Do not use an uninstrumented one-off command.

**Steps:**

- [ ] Select a small deterministic source set and record its selection method, opaque aliases, and source digest/revision before processing.
- [ ] Verify unchanged source bytes, stream identity, integer PTS and rational timebase against probe/sample records.
- [ ] Reopen the exact generation read-only and reconcile row/vector digests to the recorded manifest.
- [ ] Produce a machine-readable `MEASURED` integrity report with sample counts and limitations; keep local paths/crosswalk restricted.
- [ ] Stop and preserve evidence on any source change, PTS ambiguity, identity mismatch, disk/memory pressure, or incomplete instrumentation.

**Acceptance:** Zero verified source/frame association errors within the explicitly measured sample; exact scope and remaining unverified coverage are stated. This does not claim every video is proven or semantically relevant.

## S2 — Evaluation Design and Evidence Instrumentation

### Task 2.1: Implement the separately versioned metric evaluator test-first

**Files:**
- Create: `experiments/retrieval_quality/metrics_v2.py`
- Create: `schemas/retrieval_quality/metrics_v2.schema.json`
- Create: `tests/retrieval_quality/test_metrics_v2.py`
- Read only: `experiments/retrieval_quality/metrics.py` and frozen `QUERY_AND_LABEL_PROTOCOL.md`.

**Interface:** `evaluate_v2(queries, rankings, judgments, *, query_digest, generation_digest)` returns a mapping by `query_id`; each value contains `population`, `metrics`, `denominators`, and `judged_pool_complete`. Query rows include `query_id`, `execution_status`, `judged_pool_complete`, and `has_positive`; ranking rows include `query_id`, `candidate_id`, `rank`, and unrounded `score`; judgment rows include `query_id`, `candidate_id`, `grade`, and `judged`. Use the frozen v2 tie order: descending unrounded score, then stable opaque candidate ID.

**Steps:**

- [ ] Create `metrics_v2.py` with the stated importable API and a `NotImplementedError` body; add no metric behavior in this scaffold.
- [ ] Write `test_underfilled_top_k_uses_returned_denominator` with exactly two returned candidates, both relevant; expect P@5=1.0 and P@10=1.0, actual denominators 2 and 2.
- [ ] Run that test and confirm behavioral failure at `NotImplementedError`, not collection/import failure.
- [ ] Add an assertion/comment in the test that fixed-k counterfactual values are 0.4 and 0.2, so the fixture is demonstrably discriminating.
- [ ] Add separate tests for exactly k, successful zero results (P@k not computable), missing execution result (`execution_missing`), no-positive complete pool, no-positive incomplete pool, unjudged ranked candidate, duplicate candidate/query, missing score, tie ordering, rank gaps, and incomplete-pool Recall@k.
- [ ] Implement only the v2 evaluator and schema; leave `metrics.py`, its tests, historical results, and RQ/01 files unchanged.
- [ ] Run `tests/retrieval_quality/test_metrics_v2.py`, then `tests/retrieval_quality/test_metrics.py` as a historical compatibility check.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/retrieval_quality/test_metrics_v2.py
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/retrieval_quality/test_metrics.py
```
- [ ] Validate serialized v2 outputs against the new schema and record per-query denominators and exclusion reasons.
- [ ] Commit this evaluator independently and request review focused on denominators, populations, and protocol fidelity.

**Acceptance:** The discriminating underfilled fixture passes with returned-count denominator; zero result and missing output remain distinct; all frozen edge cases have passing regression tests; historical artifacts and adapter are unchanged.

### Task 2.2: Implement run evidence recording and fail-closed readiness

**Files:**
- Create or extend only after S0 confirms no existing compatible writer: `experiments/retrieval_quality/run_evidence.py`
- Create: `schemas/retrieval_quality/run_evidence_v1.schema.json`
- Create: `tests/retrieval_quality/test_run_evidence.py`
- Reuse: `generation_provenance.py`, `src/vip_fvs/review_bundle.py`, `src/vip_fvs/real_receipt.py`, and established schemas.

**Interface:** `RunEvidenceRecorder.create(run_root: Path, identity: Mapping[str, Any]) -> RunEvidenceRecorder`, `record_event(stage_id: str, event_id: str, event_type: str, payload: Mapping[str, Any], monotonic_ns: int | None = None) -> None`, `add_artifact(path: Path, role: str) -> None`, and `finalize(status: str, stop_reason: str | None = None) -> Path` write canonical run identity, append-only stage events, artifact digests, and a final receipt. Each event includes UTC wall time and monotonic elapsed measure when measurable. Missing measurements use `NOT_OBSERVED`; missing required identity/provenance is a hard refusal.

**Steps:**

- [ ] Create `run_evidence.py` with the stated method signatures and methods that raise `NotImplementedError`; add only the test module shell, without readiness behavior.
- [ ] Write a positive readiness test for a complete synthetic run with source alias, stream, PTS/timebase, model/runtime, generation, timings, event log, and artifact manifest; run it and confirm behavioral failure at `NotImplementedError`.
- [ ] Write negative readiness tests deleting each required event, source identity/PTS binding, environment identity, and artifact manifest entry; expect stable refusal codes and assert that the child runner was not called.
- [ ] Run the negative tests against the scaffold and verify behavioral failure because readiness is not implemented; then implement the minimal recorder and preflight so each negative case passes for its expected refusal code.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/retrieval_quality/test_run_evidence.py
```
- [ ] Implement atomic file writing and schema validation by adapting existing digest/receipt patterns; do not mutate a completed run or silently replace an artifact with a different digest.
- [ ] Record stdout/stderr and warning/error IDs in restricted local evidence; the GitHub bundle uses explicit allowlist, redacted aliases, path/user-ID scanning, image metadata review, size budget, and Git-history checks.
- [ ] Record timings using `time.monotonic_ns()`. Capture CPU/MPS/backend and versions; collect peak/resource measurements only through APIs actually available, including `resource.getrusage` where supported and PyTorch MPS counters where present. Persist unsupported/unavailable measurements as `NOT_OBSERVED` rather than estimating.
- [ ] Add interruption/resume tests: incomplete attempt remains incomplete, retry receives a new attempt ID, completed artifacts are reused only on exact digest match, and final manifest does not claim missing stages.
- [ ] Run focused tests and the secret scanner on the new fixture bundle; publish no real media in this task.
- [ ] Commit the recorder/schema/tests as an independent bounded change and obtain independent review.

**Acceptance:** Positive synthetic readiness passes; each negative readiness case refuses; artifacts and events are digest-bound; restart and warning behavior are explicit; local full evidence and a sanitized GitHub review bundle are demonstrably distinct. **No new real benchmark, S1 real sample, S3/S4 comparison, or S5 holdout run may start until this task passes.**

### Task 2.3: Add an instrumented local runner and readiness preflight

**Files:**
- Create: `scripts/run_retrieval_quality_experiment.py`
- Test: `tests/retrieval_quality/test_run_retrieval_quality_experiment.py`
- Reuse: `experiments/retrieval_quality/run_evidence.py` and existing persistent-index CLI entry points.

**Interface:** `run_recorded(command: Sequence[str], *, run_root: Path, identity: Mapping[str, Any]) -> int` refuses to launch unless `RunEvidenceRecorder` readiness passes; it captures the child process status and returns that status after finalizing the attempt record.

**Steps:**

- [ ] Create the runner module and CLI shape with child launch disabled behind an explicit `NotImplementedError`; add a synthetic subprocess fixture that proves stdout, stderr, exit code, warnings, stage times, and child failure are captured in a unique attempt directory.
- [ ] Run the runner tests and verify the incomplete-manifest case fails before process start.
- [ ] Add a subprocess test where the artifact manifest is absent; assert the runner refuses before invoking the child command.
- [ ] Run the two runner tests and verify the missing-manifest case fails at readiness, not after child execution.
- [ ] Implement the narrow wrapper: validate run identity/readiness; create attempt record; launch the selected existing command as a subprocess; stream logs to local evidence; finalize event and artifact digests; return the child exit status.
- [ ] Test interrupted child, nonzero exit, repeated attempt ID, unsafe output path, and no-network mode. Do not add a generic workflow engine.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/retrieval_quality/test_run_retrieval_quality_experiment.py
```
- [ ] Commit separately and have an independent reviewer inspect refusal and path confinement.

**Acceptance:** Runner cannot launch without a passing evidence preflight; all terminal states leave a recoverable record; no command silently loses warnings or output.

## S3 — Sampling Capability and Temporal Coverage

### Task 3.1: Define source-native event references before rankings

**Files:**
- Create: `experiments/retrieval_quality/event_reference.py`
- Create: `schemas/retrieval_quality/event_reference_v1.schema.json`
- Create: `tests/retrieval_quality/test_event_reference.py`

**Interface:** `validate_event_reference(record: Mapping[str, object]) -> ValidatedEventReference` checks the schema and returns source alias/digest, stream index, source-native start/end PTS, rational timebase, reviewer, uncertainty, and event class.

**Steps:**

- [ ] Write fixtures for valid and invalid event references: source alias/digest, stream index, start/end integer PTS, rational timebase, reviewer, uncertainty/tolerance, and event class.
- [ ] Create the importable validator scaffold that raises `NotImplementedError`; then write tests and verify behavioral RED before implementing schema validation.
- [ ] Test rejection of end PTS before start PTS, nonpositive timebase, missing reviewer/uncertainty, path leakage, duplicate IDs, and a sample-point-only record presented as an interval.
- [ ] Implement the schema validator with strict rejection of unknown temporal coordinate types.
- [ ] Run the focused tests; freeze the event rubric and source grouping before model results are generated.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/retrieval_quality/test_event_reference.py
```
- [ ] Commit and request independent review of PTS conversion and interval semantics.

**Acceptance:** A validated interval is traceable to a stream and rational timebase; a sampled frame cannot be serialized as an event boundary; interval uncertainty is explicit.

### Task 3.2: Build and test the controlled sampling comparison

**Files:**
- Create: `experiments/retrieval_quality/sampling_study.py`
- Test: `tests/retrieval_quality/test_sampling_study.py`
- Reuse: `experiments/persistent_local_index/media.py::sample_one_pass` and `SampledFrame`.

**Policy candidates:** compare (1) the current uniform 4.5-second policy, (2) a uniform 1.5-second policy, and (3) an adaptive candidate that probes at 0.5-second intervals using low-resolution grayscale mean-absolute frame difference, retains an original-resolution sample when the preregistered threshold is crossed, enforces a 1.5-second retention cooldown and a declared maximum sample budget. Freeze the difference threshold using a development-only set before the held-out comparison; never tune it on held-out results. The adaptive candidate is evaluated against its extra decode/resource cost and is not presumed superior.

**Steps:**

- [ ] Create the sampler-study module with importable policy interfaces and `NotImplementedError` bodies; add synthetic timestamp-sequence tests for the three policy candidates. Verify each output keeps original integer PTS/timebase and stable sample IDs.
- [ ] Run the new tests and verify behavioral RED before implementing policy behavior.
- [ ] Add synthetic event tests distinguishing frame relevance from event coverage, localization overlap/error, and sampling miss rate; an event never sampled is a sampling miss, not a semantic false negative.
- [ ] Implement the comparison harness so it emits separate frame-level and event-level tables, counts decoded/extracted frames, and binds each policy to a new generation identity.
- [ ] Record the exact adaptive policy/threshold/cooldown/resource cap in the preregistration before seeing outputs. Do not select the winner after viewing outcomes.
- [ ] Run focused synthetic tests and verify no nominal-FPS frame-position calculations exist in the sampling path.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/retrieval_quality/test_sampling_study.py
```
- [ ] Commit and request independent review.

**Acceptance:** 4.5-second baseline and alternatives are comparable on the same source groups; all outputs use source-native PTS; frame P/R, event coverage/localization, sampling misses, and compute costs have separate denominators; no point PTS is called a motion boundary.

### Task 3.3: Run bounded sampling study (real data, conditional)

**Hard dependencies:** Tasks 2.1–2.3 accepted; Task 3.1 event references frozen; Task 3.2 harness reviewed; explicit Owner authorization for exact source subset; passing run-evidence preflight.

**Steps:**

- [ ] Freeze run ID, source groups, query set, policy parameters, event rubric, and budget in the local preregistration before opening ranked outputs.
- [ ] Use only the pinned local model and existing source access; run the instrumented wrapper offline.
- [ ] Stop on any source digest drift, unresolvable stream/PTS, missing event/manifest record, resource cap, or unauthorized network attempt.
- [ ] Reconcile source/frame/vector identities and compute the separately specified frame/event metrics.
- [ ] Record failures and `NOT_OBSERVED` fields; do not backfill telemetry.
- [ ] Review local evidence and a bounded sanitized GitHub bundle before opening a publication PR.

**Acceptance:** Reproducible bounded comparison with paired source-native evidence, complete event-reference coverage accounting, and honest retrieval/event/resource limits. No Gate or universal motion-detection claim.

## S4 — Runtime Forensics and Measured Retrieval Improvement

### Task 4.1: Add deterministic tokenizer/runtime contract diagnostics

**Files:**
- Test: `experiments/persistent_local_index/tests/test_siglip2_native.py`
- Test: `experiments/persistent_local_index/tests/test_siglip2_session.py`
- Modify only if tests demonstrate a defect: `experiments/persistent_local_index/siglip2_native.py`, `model_profile.py`, `model_space.py`.

**Hard dependency for any real runtime/inference measurement:** Tasks 2.2 and 2.3 readiness pass, and the Owner explicitly authorizes the exact local model/runtime operation. Synthetic fixture tests and read-only inspection may proceed earlier.

**Steps:**

- [ ] Add local fixture tests binding tokenizer vocabulary, BOS/EOS IDs, token-ID bounds, text embedding rows, attention mask, output shape, processor digest, and pinned model revision.
- [ ] Add a test that unresolved BOS/EOS configuration emits a recorded warning/refusal instead of silently suppressing it.
- [ ] Run fixture tests and verify they fail on one deliberately mismatched tokenizer/embedding profile.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q experiments/persistent_local_index/tests/test_siglip2_native.py experiments/persistent_local_index/tests/test_siglip2_session.py
```
- [ ] Implement only evidence-backed fixes; do not substitute model or revision.
- [ ] Run focused tests and compare the unchanged baseline outputs to the new diagnostic run using the instrumented runner.
- [ ] Obtain independent review of runtime identity and warning disposition before any real inference.

**Acceptance:** Runtime claims are tied to actual local assets, model/processor digests and recorded warnings; unexplained warning remains unresolved; all changes receive new model-space/generation identity.

### Task 4.2: Measure retrieval failure classes and apply one-factor improvements

**Files:**
- Modify only if justified: `experiments/retrieval_quality/metrics_v2.py`, `experiments/retrieval_quality/review_input.py`, or `experiments/persistent_local_index/search.py`.
- Test each change in the corresponding `tests/retrieval_quality/` or persistent-index test module.

**Steps:**

- [ ] Freeze dev queries, hard negatives, paraphrase groups, source-diversity definition, and transparent model-independent baseline before comparing rankings.
- [ ] Classify observed failures into fixed categories: query formulation, sampling miss, low-resolution/scale, runtime/tokenization, ranking/tie, duplicate concentration, or candidate-pool incompleteness.
- [ ] For one measured category, write one failing test for the smallest change; do not change multiple factors in one commit.
- [ ] Run the focused test to confirm RED; implement the minimal fix; rerun to confirm GREEN and run the v2 metric suite.
- [ ] Compare paired results on the same frozen development pool and list all queries, score precision, denominators, resource changes, and negative-control behavior.
- [ ] Keep held-out sources and query forms sealed until implementation and parameters are frozen.
- [ ] Get independent review after each coherent change; reject post-hoc success thresholds or a change that only improves cherry-picked queries.

**Acceptance:** Every improvement has a measurable cause, a new identity, a RED/GREEN regression, paired comparisons, and independent review; held-out data remains untouched until freeze.

## S5 — Bounded Held-Out Validation and Human Acceptance

### Task 5.1: Freeze and audit development/holdout split

**Files:**
- Create: `experiments/retrieval_quality/split_manifest.py`
- Create: `tests/retrieval_quality/test_split_manifest.py`
- Create schema: `schemas/retrieval_quality/split_manifest_v1.schema.json`

**Interface:** `build_split_manifest(source_groups, query_groups, *, seed: int) -> dict[str, object]` returns deterministic opaque assignments and a digest; `validate_split_manifest(record) -> None` rejects leakage and incomplete relationship evidence.

**Steps:**

- [ ] Write tests that exact byte-digest duplicates, known same-session/source occurrences, and paraphrases of one base query cannot cross development/holdout.
- [ ] Create importable manifest function scaffolds with `NotImplementedError`, then write and run the leakage tests to obtain behavioral RED.
- [ ] Test that unknown relationship evidence yields an explicit leakage-risk refusal rather than optimistic independence.
- [ ] Implement split manifest digests and keep the source crosswalk local; export only opaque groups and safe validation evidence.
- [ ] Run tests before seeing held-out rankings and lock manifest digest.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/retrieval_quality/test_split_manifest.py
```
- [ ] Have an independent reviewer verify group leakage and split freeze.

**Acceptance:** No known duplicate/related source or paraphrase crosses splits; unresolved relation blocks independent-holdout claims.

### Task 5.2: Execute held-out evaluation and human review (conditional)

**Hard dependencies:** S1 integrity; S2 evaluator/instrumentation; S3 sampling results; S4 configuration freeze; Task 5.1 split acceptance; explicit Owner authorization for exact run/source/query scope.

**Steps:**

- [ ] Run the frozen candidate once on the holdout through the instrumented local runner; do not retune on holdout output.
- [ ] Generate blind neutral-ID review packets that omit model identity/rank where feasible; validate packet digests and complete eligible pools.
- [ ] Collect two independent reviewers, adjudicate disagreements under the frozen protocol, and record the Owner's explicit accept/reject disposition.
- [ ] Keep Owner-only judgments as `OWNER_EXPLORATORY_LABELS`; temporary AI labels remain diagnostic and cannot replace the human protocol.
- [ ] Score strict/broad metrics separately; mark unjudged, no-positive, incomplete, zero-result, and missing-execution states distinctly.
- [ ] Publish a safe review bundle only after allowlist, secret/path, metadata, size, git-history, signature, API readback, and rendered-image checks pass.

**Acceptance:** Official semantic-quality claim only after the complete human review/adjudication/Owner process; otherwise report exploratory results and explicit limits. No Gate promotion.

## S6 — Controlled Scale-Out

### Task 6.1: Add restart and resource-budget integration tests

**Files:**
- Extend: `experiments/persistent_local_index/tests/test_cli_e2e.py`, `test_storage.py`, `test_source_lifecycle.py`.
- Modify only if tests prove necessary: `experiments/persistent_local_index/cli.py`, `indexer.py`, `storage.py`.

**Steps:**

- [ ] Add tests for interruption after source snapshot, after embedding/vector append, and before receipt finalization; restart must neither duplicate committed rows nor claim incomplete work as complete.
- [ ] Add tests for disk-budget refusal, source digest change between stages, memory/resource cap refusal, and exact generation-resume match.
- [ ] Run each test to RED, implement minimal recovery changes, then run focused persistence tests.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q experiments/persistent_local_index/tests/test_cli_e2e.py experiments/persistent_local_index/tests/test_storage.py experiments/persistent_local_index/tests/test_source_lifecycle.py
```
- [ ] Review recovery manifest and failure evidence independently.

**Acceptance:** Restart/recovery behavior is deterministic and fail-closed; completed work is preserved; source media is unchanged.

### Task 6.2: Expand incrementally toward 130 sources (conditional)

**Hard dependencies:** S1–S5 accepted at their actual evidence level; measured throughput/disk/memory budget and resume tests pass; an explicit Owner execution authorization names the source scope and retention; evidence instrumentation readiness remains valid for the run.

**Steps:**

- [ ] Freeze an ordered source manifest of opaque aliases, source digests, and per-batch budget before processing.
- [ ] Process one batch at a time with a unique run/attempt ID and exact index generation; verify manifest and source identity before each batch.
- [ ] After each batch reconcile indexed/skipped/failed counts, row/vector digests, PTS/timebase samples, warning/error rates, elapsed time, and resource measures.
- [ ] Stop on source mutation, identity mismatch, incomplete logging, disk/memory cap, repeated failure, or rights/scope change; retain all completed evidence for exact resume.
- [ ] Do not describe 130-source scale-out as retrieval success; report count and quality evidence separately.

**Acceptance:** Measured completion ratio and provenance reconcile across batches; resume does not duplicate or omit committed work; all limitations and resource costs are explicit; no Gate promotion.

## Six Iterative Improvement and Review Cycles

These are evidence-driven loops across S0–S6, not six model swaps or six repeated review swarms. Each loop ends with an independent review of the exact changed paths, test evidence, and remaining risk.

| Cycle | Start question | Required test/evidence | Correction criterion | Exit evidence |
|---|---|---|---|---|
| 1. Integrity | Does every sample and result point to the correct source revision, stream, PTS/timebase, vector row and generation? | S1 source/stream/PTS/row corruption and restart fixtures; bounded real check only after S2 readiness. | Fix only a reproduced association or recovery failure. | Passing synthetic suite and, if authorized, bounded real reconciliation with zero verified sample errors. |
| 2. Evaluation | Do v2 metrics implement the frozen contract for every population and denominator? | Underfilled two-result fixture, zero/missing/unjudged/tie/incomplete pool tests. | Change only the new evaluator and keep old adapter/history frozen. | Regression suite and independent protocol review pass. |
| 3. Sampling/temporal | Are short events missing due to sampling, and are frame relevance and event localization measured separately? | Preregistered 4.5s/dense/adaptive PTS-bound study with independent event intervals. | Modify the policy only when measured coverage/cost evidence justifies it. | Separate frame metrics, event coverage/localization, sampling miss rate and resource evidence. |
| 4. Runtime/false matches | Does tokenizer/runtime or query/ranking behavior explain a measured false match? | Pinned local runtime identity, warning capture, hard negatives, paraphrase grouping and source-diversity measurements. | Apply one-factor evidence-backed change; no silent model substitution. | Paired dev results and preserved warning disposition. |
| 5. Reliability/scale | Can the run recover without losing or duplicating artifacts, and what are actual costs? | Interrupted-stage, digest, disk/memory cap and resume tests; measured per-batch throughput. | Correct only observed reliability bottlenecks before scale. | Recovery tests and measured budget/risk statement. |
| 6. Human validation/durability | Can independent reviewers assess the exact result and reproduce its provenance? | Blind dual review/adjudication, Owner disposition, allowlist/hash/signature/API/image-readback checks. | Fix provenance/privacy/review packet defects before formal claims/publication. | Accepted human evidence or explicitly exploratory outcome plus immutable review bundle. |

## Cross-Stage Test and Review Protocol

- Every behavior change starts with one targeted failing test; record the exact RED failure, implement one minimal change, then record GREEN and the focused regression suite.
- A dependency/import/fixture failure is not behavioral RED. Repair the test environment using the one existing project venv; do not install packages into another environment.
- Each task commits only its listed paths. No generated media, model weights, local evidence archives, secrets, embeddings, or source maps enter Git.
- At each stage boundary, a fresh independent reviewer checks exact base/head SHA, file ownership, diff, tests, invariants, failure artifacts, and open risks. The reviewer does not write implementation code or certify Gate readiness.
- Before each PR: run `git diff --check`, repository `trail check`, `head_sha="$(git rev-parse HEAD)"`, `bash scripts/verify-workspace.sh --mode feature-worktree --expected-head "$head_sha"`, Gitleaks on `origin/main..HEAD`, and exact-base/main synchronization. After push, run the same verifier with `--require-pushed` and query GitHub API for exact head, signatures, CI, file readback, and PR state.
- Use signed non-force execution-branch commits and docs-only evidence PRs when publishing safe review bundles. Do not auto-merge; obtain Owner approval for any merge.
- A plan task is complete only when its stated tests/evidence, independent review, and stage acceptance criteria pass. Preserve `NOT_OBSERVED`, `PENDING`, and `BLOCKED` as status values, not evidence classes.

## Plan Author Self-Review

| Specification requirement | Plan coverage |
|---|---|
| S0 baseline, historical preservation, and verified P@k gap | Task 0.1; Task 2.1 preserves the legacy evaluator and defines a discriminating v2 fixture. |
| Deterministic source/stream/PTS/vector identity | Tasks 1.1–1.2 and 6.1. |
| Evidence instrumentation before every real-source task | Tasks 2.2–2.3 are hard prerequisites for Tasks 1.2, 3.3, 4.1 real diagnostics, 5.2, and 6.2. |
| Frame versus temporal-event success, native PTS, and 4.5-second sampling limits | Tasks 3.1–3.3. |
| Human gold, exploratory labels, holdout leakage, preregistration | Tasks 2.1, 4.2, 5.1–5.2. |
| Reliability, performance, resume, and controlled scale | Tasks 2.2–2.3 and 6.1–6.2. |
| Six adversarial refinement cycles and independent review | Six-cycle table and stage-level review protocol. |
| Two-layer local/full and GitHub/review evidence | Tasks 2.2–2.3 and 5.2, plus global evidence constraints. |

Placeholder scan: no TODO/TBD steps remain. New interfaces are defined above; each code task names its file paths, focused regression command, stage review, and acceptance condition. No tests or implementation commands were run while authoring this plan. The final plan PR does not authorize execution; the Owner must review the plan and choose an execution method first.

## Owner Authorization and Plan Boundary

This plan describes future executable work. The Owner has authorized specification merge and planning only. Product-code implementation, real model inference, real video validation/indexing, model downloads or changes, Gate promotion, NLE, Reels, or rendering remain out of scope until separately authorized. Even after this plan PR is reviewed, implementation does not begin until the Owner explicitly approves the plan and selects an execution method.
