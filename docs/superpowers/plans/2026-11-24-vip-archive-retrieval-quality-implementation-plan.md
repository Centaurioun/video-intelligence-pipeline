# VIP Archive Retrieval Quality Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` to implement this plan task-by-task. The plan requires test-first work, stage-level independent review, and explicit Owner authorization before any real-media run.

**Goal:** Establish deterministic local video indexing, independently measurable frame retrieval quality, and separately measured temporal-event coverage with complete experiment evidence.

**Architecture:** Preserve the historical RQ/01 evaluator, protocol, labels, and run artifacts. Add narrowly versioned retrieval-quality evaluation and run-evidence adapters that reuse the persistent indexer's provenance and existing manifest/receipt/review-bundle patterns. Keep synthetic/read-only integrity work separate from real-source validation; no real video stage can start until the evidence-instrumentation readiness gate passes.

**Tech Stack:** The repository's one Python interpreter `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`; existing pytest, NumPy, PyTorch/Transformers and local pinned SigLIP2; existing FFprobe/FFmpeg-backed media path; repository JSON/JSONL/CSV, digest, schema, receipt, Git and GitHub PR workflows. Do not add a package or model dependency without an S0 evidence-backed need and separate approval.

**Approved specification:** [immutable file at PR #326 merge `32130914cd41dbd21a549940058611973285ef19`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/32130914cd41dbd21a549940058611973285ef19/docs/superpowers/specs/2026-11-23-vip-archive-retrieval-quality-design.md)

**Independent specification review:** [immutable review memo at the same merge SHA](https://github.com/Centaurioun/video-intelligence-pipeline/blob/32130914cd41dbd21a549940058611973285ef19/docs/agent-runs/vip-archive-retrieval-quality-review-20261123/independent-review.md)

**Revision basis:** [PR #327 independent review comment](https://github.com/Centaurioun/video-intelligence-pipeline/pull/327#issuecomment-7114514694); corrections are documented in the Six-cycle refinement recheck below.

## Global Constraints

- Use only `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` for Python commands; do not create another environment.
- Do not modify or reinterpret historical `VIP/RETRIEVAL-QUALITY/01`, its protocol, results, 177-row human review, legacy metric adapter, or their existing tests.
- New evaluator behavior uses a separately versioned module/schema and reports every frozen query, denominator, population, and pool-completeness state.
- Before any new real-video/source validation—including S1's bounded integrity sample—prove that run logging and evidence instrumentation pass Tasks 2.2–2.3. Synthetic tests and read-only code inspection may proceed before then.
- Before S3/S4 comparative experiments, Task 2.4 must freeze development/holdout source groups and query paraphrase families. S5 audits this immutable split; it does not create or revise it.
- For every authorized real run in S1/S3/S4/S5/S6, create a unique run ID, retain the complete local evidence archive, and produce a privacy-reviewed GitHub review bundle using the manual publisher in Task 2.5 until safe automation exists. `PUBLISHED` is valid only after push and API readback of the exact commit/files; never auto-merge.
- Resolve and record the sole interpreter, `sys.executable`, Git SHA/dirty state, and import origins for the actual worktree modules before child launch. Fail closed if an import resolves outside the expected checkout.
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
 ├─ S2-EVIDENCE: PRE-RUN / IN-RUN / POST-RUN recording + worktree identity checks
 └─ S2-SPLIT: group source sessions/occurrences/duplicates and query paraphrases; freeze manifest
       ├─ S1-REAL: bounded real-source identity verification (after S2-EVIDENCE)
       ├─ S3: preregistered sampling and event-coverage study (after S2-SPLIT)
       ├─ S4: measured retrieval/runtime changes (development split only)
       └─ S5: independent audit of frozen split + held-out evaluation/human review
             └─ S6: incremental 130-source expansion
```

S1 synthetic/read-only tasks can run before S2. Its real-source validation cannot start before Tasks 2.2–2.3 pass. S3/S4 comparisons require S2-EVAL, S2-EVIDENCE, and the frozen S2-SPLIT manifest. S5 independently audits that already-frozen manifest and cannot make a replacement split after seeing results. Each stage ends in a fresh independent review of its exact diff and evidence before dependent stages proceed. Review is an engineering quality gate, not a Gate certification.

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
- [ ] Reconcile POST-RUN receipt, retain the local full archive, and use Task 2.5 manual GitHub publisher; publication remains `LOCAL_ONLY`/`BLOCKED` until push and exact readback.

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

**Three-phase contract and interface:** `RunEvidenceRecorder.prepare(run_root, preregistration) -> PreparedRun` is PRE-RUN; it records unique run/attempt identity, parent run, expected source/model/config identity, permissions and scope, expected artifact roles (not future payload hashes), a safe output root, selected interpreter and source checkout identity, schema versions, and a successful recorder/readiness self-check. `record_event(...)` is IN-RUN and appends immutable events with sequence/event IDs, UTC time, monotonic duration, stdout/stderr references, warnings/errors, interruption and retry links. `finalize(...)` is POST-RUN; it inventories artifacts that actually exist, computes their hashes, reconciles expected roles to observed files, records missing/incomplete/extra outputs, and writes the final receipt. Output hashes are never required before the run produces those outputs. Unsupported measurements remain `NOT_OBSERVED`.

**Steps:**

- [ ] Create `run_evidence.py` with the stated method signatures and methods that raise `NotImplementedError`; add only the test module shell, without readiness behavior.
- [ ] PRE-RUN tests: valid preregistration succeeds with declared artifact roles but no output payloads; missing run/source/model/config identity, permission/scope, unsafe output root, unsupported schema, recorder failure, wrong `sys.executable`, dirty/SHA mismatch, or import origin outside the expected checkout each refuses before the child runner is called.
- [ ] IN-RUN tests: append-only event ordering, stdout/stderr capture, timing, warning/error capture, child nonzero exit, interruption, and retry with a new attempt ID. Verify earlier events cannot be rewritten.
- [ ] POST-RUN tests: correct hashes for actual files, expected-vs-observed reconciliation; missing declared output, unexpected file, interrupted child, and incomplete closure get explicit statuses and never a successful complete receipt.
- [ ] Run each phase's tests against the scaffold and verify behavioral RED; implement the minimum recorder and readiness contract so positive and negative cases match their phase-specific expectations.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/retrieval_quality/test_run_evidence.py
```
- [ ] Implement atomic PRE-RUN registration, append-only IN-RUN event/log recording, and POST-RUN manifest reconciliation by adapting existing digest/receipt patterns; do not mutate a completed run or silently replace an artifact with a different digest.
- [ ] Use only `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`; record resolved `sys.executable`, `sys.path`, Git SHA/dirty state, expected worktree root, and `importlib.util.find_spec(...).origin` plus loaded-module `__file__` paths for the actual modules used under `persistent_local_index`, `experiments.retrieval_quality`, and `vip_fvs`. Each origin must resolve inside the declared source checkout. Add an isolated-worktree negative regression where an editable install points to another checkout and verify fail-closed refusal.
- [ ] Record stdout/stderr and warning/error IDs in restricted local evidence; the GitHub bundle uses explicit allowlist, redacted aliases, path/user-ID scanning, image metadata review, size budget, and Git-history checks.
- [ ] Record timings using `time.monotonic_ns()`. Capture CPU/MPS/backend and versions; collect peak/resource measurements only through APIs actually available, including `resource.getrusage` where supported and PyTorch MPS counters where present. Persist unsupported/unavailable measurements as `NOT_OBSERVED` rather than estimating.
- [ ] Add interruption/resume tests: incomplete attempt remains incomplete, retry receives a new attempt ID, completed artifacts are reused only on exact digest match, and final manifest does not claim missing stages.
- [ ] Test publication-state transitions: `LOCAL_ONLY` to `READY_FOR_REVIEW` requires reviewed allowlist; `PUBLISHED` requires signed pushed commit plus exact GitHub API content readback; push failure or absent/mismatched readback remains `BLOCKED`/unpublished. The test uses synthetic Git/API fixtures and never publishes data.
- [ ] Add a manual publisher checklist/command contract for every run: stage only manifest-allowlisted files from `GITHUB_REVIEW_BUNDLE`; privacy/secret/path/image-metadata/size/history audit; signed commit; push a separate PR; API readback of exact SHA and files; rendered gallery verification; set `PUBLISHED` only after all readbacks succeed. The local full archive remains authoritative if publication is blocked. No automatic merge.
- [ ] Run focused tests and the secret scanner on the new fixture bundle; publish no real media in this task.
- [ ] Commit the recorder/schema/tests as an independent bounded change and obtain independent review.

**Acceptance:** PRE-RUN can pass before payload files exist and refuses invalid identity, scope, output location, interpreter, or import provenance; IN-RUN is append-only and preserves events/logs/timing/warnings/errors/retry; POST-RUN hashes actual files and explicitly reconciles missing/extra/incomplete outputs. Positive and negative tests pass for all three phases. Every real run has unique identity, local full evidence, and an auditable manual GitHub publisher path; `PUBLISHED` requires exact push/readback. **No new real benchmark, S1 real sample, S3/S4 comparison, or S5 holdout run may start until Tasks 2.2–2.3 pass; S3/S4 additionally require the frozen Task 2.4 split.**

### Task 2.3: Add an instrumented local runner and readiness preflight

**Files:**
- Create: `scripts/run_retrieval_quality_experiment.py`
- Test: `tests/retrieval_quality/test_run_retrieval_quality_experiment.py`
- Reuse: `experiments/retrieval_quality/run_evidence.py` and existing persistent-index CLI entry points.

**Interface:** `run_recorded(command: Sequence[str], *, run_root: Path, preregistration: Mapping[str, Any], expected_checkout: Path) -> int` runs PRE-RUN validation before launching, records IN-RUN events and streams stdout/stderr into local evidence, then performs POST-RUN artifact reconciliation and receipt finalization. A missing future artifact is not a PRE-RUN error; a missing required output is a POST-RUN incomplete status.

**Steps:**

- [ ] Create the runner module and CLI shape with child launch disabled behind an explicit `NotImplementedError`; add a synthetic subprocess fixture that proves stdout, stderr, exit code, warnings, stage times, and child failure are captured in a unique attempt directory.
- [ ] Run runner tests and verify behavioral RED for missing PRE-RUN preregistration and wrong-worktree imports; verify valid PRE-RUN passes with no output payload yet.
- [ ] Add subprocess cases for missing declared output, extra output, interruption, nonzero exit, and incomplete POST-RUN closure; assert the child starts when PRE-RUN is valid and POST-RUN classifies its result correctly.
- [ ] Implement the narrow wrapper: validate identity/scope/interpreter/import readiness; create attempt record; launch selected existing command as a subprocess; append logs/events; reconcile actual files and hashes after termination; return child exit status.
- [ ] Test interrupted child, nonzero exit, repeated attempt ID, unsafe output path, and no-network mode. Do not add a generic workflow engine.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/retrieval_quality/test_run_retrieval_quality_experiment.py
```
- [ ] Commit separately and have an independent reviewer inspect refusal and path confinement.

**Acceptance:** Runner cannot launch without valid PRE-RUN identity, scope, recorder, interpreter, and source checkout/import identity. It can launch before result payloads exist. All terminal outcomes leave recoverable IN-RUN logs and POST-RUN reconciliation; missing outputs are incomplete, not preflight failures or false successes.

### Task 2.4: Freeze leakage-resistant development/holdout groups before comparisons

**Files:**
- Create: `experiments/retrieval_quality/split_manifest.py`
- Create: `tests/retrieval_quality/test_split_manifest.py`
- Create: `schemas/retrieval_quality/split_manifest_v1.schema.json`
- Local-only: source relationship crosswalk and sensitive group evidence under `LOCAL_FULL_EVIDENCE`.

**Interface:** `build_split_manifest(source_groups, query_groups, *, seed: int) -> dict[str, object]` emits opaque group assignments and a digest; `validate_split_manifest(record) -> None` rejects leakage and incomplete relationship evidence. The split manifest and digest are frozen before any S3/S4 comparative experiment.

**Steps:**

- [ ] Before comparing sampling policies or retrieval changes, inventory source hashes, known recording sessions, source/occurrence relationships, duplicate/near-duplicate clusters, query base forms, and paraphrase families.
- [ ] Test exact source digest duplicates, known shared sessions/occurrences, duplicate/near-duplicate links, and paraphrases cannot cross development/holdout.
- [ ] Test unknown/unresolved relationship evidence fails closed for an independent-holdout claim.
- [ ] Keep the full source crosswalk local; emit only opaque group IDs and safe proof material in the review bundle.
- [ ] Freeze and hash the manifest before any new S3/S4 experimental ranking or comparison output is generated or opened; S0 may inspect already-existing historical baseline rankings. All S3/S4 tuning uses development groups only. Record the immutable split digest in every run preregistration.
- [ ] Have an independent reviewer verify grouping, query-family closure, and frozen digest before S3/S4 comparison work begins.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/retrieval_quality/test_split_manifest.py
```

**Acceptance:** Split digest predates all S3/S4 comparisons; known related sources and query families remain grouped; uncertainty about relationships blocks independent holdout claims. S5 may audit but cannot rebuild this split.

### Task 2.5: Publish a reviewed bundle for every real run

This is an evidence-readiness dependency, not an optional later convenience. Until automated publication is separately designed and approved, use this auditable manual publisher contract for each authorized real run: create a unique run ID; retain the complete local archive; prepare a manifest-allowlisted `GITHUB_REVIEW_BUNDLE`; perform privacy, secret, path, metadata, size, commit-history, signature, and image rendering checks; push it in a separate PR; read back exact SHA/files through GitHub API. Preserve raw videos, embeddings, source crosswalks, credentials, and sensitive logs locally. Do not use `PUBLISHED` until push and exact-SHA readback succeeds. Never auto-merge.

**Acceptance:** S1/S3/S4/S5/S6 run plans and receipts all contain local archive and bundle/PR references, or explicit `BLOCKED` publication reason; publication state can only be `LOCAL_ONLY`, `READY_FOR_REVIEW`, `PUBLISHED`, or `BLOCKED`, with `PUBLISHED` backed by remote readback.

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
- [ ] Run the focused tests; bind event references to the already frozen Task 2.4 source groups before model results are generated.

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
- [ ] Add synthetic event tests distinguishing frame relevance, event coverage, and sampling miss rate. Do not emit localization error/overlap from sampled point observations.
- [ ] Emit event localization error/overlap only if a separately specified interval estimator and independent source-native interval reference have been validated before comparison. Otherwise serialize localization fields as `NOT_OBSERVED` and leave those metrics absent; do not infer event boundaries from sample PTS.
- [ ] Implement the comparison harness so it emits separate frame-level and event-coverage/sampling-miss tables, counts decoded/extracted frames, and binds each policy to a new generation identity. Localization output is conditional on the estimator/reference gate above.
- [ ] Record the exact adaptive policy/threshold/cooldown/resource cap in the preregistration before seeing outputs. Do not select the winner after viewing outcomes.
- [ ] Run focused synthetic tests and verify no nominal-FPS frame-position calculations exist in the sampling path.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/retrieval_quality/test_sampling_study.py
```
- [ ] Commit and request independent review.

**Acceptance:** 4.5-second baseline and alternatives are comparable on the same frozen source groups; all outputs use source-native PTS; frame P/R, event coverage, sampling misses, and compute costs have separate denominators. Localization metrics are emitted only with a validated interval estimator and independent interval references; otherwise status is `NOT_OBSERVED`. No point PTS is called a motion boundary.

### Task 3.3: Run bounded sampling study (real data, conditional)

**Hard dependencies:** Tasks 2.1–2.5 accepted; Task 2.4 split frozen before comparisons; Task 3.1 event references frozen; Task 3.2 harness reviewed; explicit Owner authorization for exact source subset; passing PRE-RUN identity/evidence preflight.

**Steps:**

- [ ] Freeze unique run ID, previously frozen split digest, source groups, query set, policy parameters, event rubric, and budget in PRE-RUN preregistration before opening ranked outputs.
- [ ] Use only the pinned local model and existing source access; run the instrumented wrapper offline.
- [ ] Stop on any source digest drift, unresolvable stream/PTS, missing event/manifest record, resource cap, or unauthorized network attempt.
- [ ] Reconcile source/frame/vector identities and compute the separately specified frame/event metrics.
- [ ] Record failures and `NOT_OBSERVED` fields; do not backfill telemetry.
- [ ] Reconcile POST-RUN manifest, hashes, and receipt; then use the manual publisher to open a bounded sanitized GitHub review-bundle PR. Mark `PUBLISHED` only after push and exact-SHA API readback.

**Acceptance:** Reproducible bounded comparison with paired source-native evidence, complete event-reference coverage accounting, split digest predating the run, local archive and GitHub bundle publication state, and honest retrieval/event/resource limits. No Gate or universal motion-detection claim.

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
- [ ] For any separately authorized real inference, create a unique run ID, bind the frozen split digest, retain PRE/IN/POST local evidence, and publish through Task 2.5. Do not infer `PUBLISHED` from a local receipt.

**Acceptance:** Runtime claims are tied to actual local assets, model/processor digests and recorded warnings; unexplained warning remains unresolved; all changes receive new model-space/generation identity.

### Task 4.2: Measure retrieval failure classes and apply one-factor improvements

**Files:**
- Modify only if justified: `experiments/retrieval_quality/metrics_v2.py`, `experiments/retrieval_quality/review_input.py`, or `experiments/persistent_local_index/search.py`.
- Test each change in the corresponding `tests/retrieval_quality/` or persistent-index test module.

**Steps:**

- [ ] Use only Task 2.4's frozen development sources and query paraphrase families; confirm split digest in PRE-RUN record before comparing rankings. Freeze hard negatives, source-diversity definition, and transparent model-independent baseline within development data.
- [ ] Classify observed failures into fixed categories: query formulation, sampling miss, low-resolution/scale, runtime/tokenization, ranking/tie, duplicate concentration, or candidate-pool incompleteness.
- [ ] For one measured category, write one failing test for the smallest change; do not change multiple factors in one commit.
- [ ] Run the focused test to confirm RED; implement the minimal fix; rerun to confirm GREEN and run the v2 metric suite.
- [ ] Compare paired results on the same frozen development pool and list all queries, score precision, denominators, resource changes, and negative-control behavior.
- [ ] Keep held-out source groups and query paraphrase families sealed until implementation and parameters are frozen. Never rebuild the split based on results.
- [ ] Get independent review after each coherent change; reject post-hoc success thresholds or a change that only improves cherry-picked queries.

**Acceptance:** Every improvement has a measurable cause, a new identity, a RED/GREEN regression, paired comparisons, and independent review; held-out data remains untouched until freeze.

## S5 — Bounded Held-Out Validation and Human Acceptance

### Task 5.1: Independently audit the pre-frozen development/holdout split

**Files:**
- Read only: `experiments/retrieval_quality/split_manifest.py`, `tests/retrieval_quality/test_split_manifest.py`, and the frozen Task 2.4 manifest digest.
- Extend only audit tests if needed; do not create or revise the split in S5.

**Interface:** `audit_frozen_split(record, expected_digest: str) -> SplitAudit` verifies exact digest, completeness, relationship closure, and no cross-split source/query-family links without modifying assignments.

**Steps:**

- [ ] Test audit refusal for a changed manifest digest, exact duplicates or related sessions crossing splits, query paraphrase family leakage, omitted relationship rows, and unknown relation status.
- [ ] Test that the audit is read-only: it cannot change assignments or mint a replacement manifest digest.
- [ ] Verify the Task 2.4 freeze timestamp and digest predate S3/S4 result timestamps; if not, block held-out claims and require Owner disposition instead of repairing the split post hoc.
- [ ] Keep full crosswalk local and include only opaque IDs plus safe audit results in the review bundle.

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/retrieval_quality/test_split_manifest.py
```
- [ ] Have an independent reviewer verify group leakage and split freeze.

**Acceptance:** The exact Task 2.4 split digest is independently verified as frozen before comparisons; no known duplicate/related source or paraphrase crosses splits; unresolved relation blocks independent-holdout claims. This task never builds or changes the split.

### Task 5.2: Execute held-out evaluation and human review (conditional)

**Hard dependencies:** S1 integrity; S2 evaluator/instrumentation and Task 2.4 frozen split; S3 sampling results; S4 configuration freeze; Task 5.1 independent split audit; explicit Owner authorization for exact run/source/query scope.

**Steps:**

- [ ] Run the frozen candidate once on the holdout through PRE-RUN validated, instrumented local runner; do not retune on holdout output. Create unique run ID and local full archive; use Task 2.5's manual publisher for any GitHub review bundle.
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
| 3. Sampling/temporal | Are short events missed by sampling, and are frame relevance and event coverage kept separate from any localization claim? | Preregistered 4.5s/dense/adaptive PTS-bound study; independently reviewed source-native event intervals. Localization tests activate only if a separately validated interval estimator exists. | Modify the policy only when measured event-coverage/cost evidence justifies it; never infer intervals from sample points. | Frame metrics, event coverage and sampling miss rate are independently measurable; localization is reported only with the validated estimator/reference gate, otherwise `NOT_OBSERVED`; resource evidence is retained. |
| 4. Runtime/false matches | Does tokenizer/runtime or query/ranking behavior explain a measured false match? | Pinned local runtime identity, warning capture, hard negatives, paraphrase grouping and source-diversity measurements. | Apply one-factor evidence-backed change; no silent model substitution. | Paired dev results and preserved warning disposition. |
| 5. Reliability/scale | Can the run recover without losing or duplicating artifacts, and what are actual costs? | Interrupted-stage, digest, disk/memory cap and resume tests; measured per-batch throughput. | Correct only observed reliability bottlenecks before scale. | Recovery tests and measured budget/risk statement. |
| 6. Human validation/durability | Can independent reviewers assess the exact result and reproduce its provenance? | Blind dual review/adjudication, Owner disposition, allowlist/hash/signature/API/image-readback checks. | Fix provenance/privacy/review packet defects before formal claims/publication. | Accepted human evidence or explicitly exploratory outcome plus immutable review bundle. |

### Six-cycle refinement recheck after PR #327 review

The following recheck records the earlier plan shape, concrete failure mode, correction, discriminating validation, and residual risk. It demonstrates dependency and evidence changes rather than merely renaming the six cycles.

| Cycle | Earlier plan issue / failure example | Applied plan correction | Discriminating check required by plan | Remaining risk |
|---|---|---|---|---|
| 1. Integrity and ordering | Split creation in S5 occurred after S3/S4 comparisons, allowing related session sources or query paraphrases to leak across development and holdout. | Added Task 2.4 as S2 prerequisite; S5 is now read-only independent audit. | Exact/near-duplicate and shared-session groups, plus paraphrase families, cannot cross split; freeze digest predates all comparison runs. | Undiscovered source/session relationships may remain; unknown relation blocks independent-holdout claims. |
| 2. Evaluation and run-state correctness | A single readiness “artifact manifest” implied result artifacts and hashes must exist before the child process starts. | Split PRE-RUN declarations, IN-RUN append-only events, and POST-RUN actual file hashes/reconciliation. | PRE-RUN succeeds when payloads do not yet exist; missing expected output and interrupted/incomplete closure are classified only POST-RUN. | Process termination may prevent clean closure; receipt must preserve incomplete status and recoverable event log. |
| 3. Temporal evidence | Sample PTS points could be mistaken for event interval boundaries and produce invented overlap/error scores. | Localization requires a separately validated interval estimator plus independent interval references; otherwise `NOT_OBSERVED`. Event coverage and sampling misses remain computable separately. | Point-only fixtures must not serialize intervals or localization metrics; unsampled event counts toward miss rate, not frame semantic false negative. | Reference intervals can carry reviewer uncertainty and temporal ambiguity; report uncertainty and avoid precision claims beyond it. |
| 4. Runtime and code provenance | Absolute venv path alone does not prevent importing a stale editable install from a different worktree. | PRE-RUN binds interpreter, `sys.path`, Git SHA/dirty state, expected checkout, and module `find_spec().origin`. | A fixture with one module resolved outside expected worktree must fail before child launch. | Editable import behavior can vary by module/package layout; record all runtime origins actually consumed, not merely top-level package names. |
| 5. Reliability and publication | Local run completion could be confused with remote publication; later S5 publication would leave S1/S3/S4 runs without review bundles. | Every-run unique local archive plus Task 2.5 manual, reviewed allowlist publisher; S1/S3/S4/S5/S6 reference it. | `PUBLISHED` requires successful push and exact-SHA API file readback; unpublished/failed runs stay `LOCAL_ONLY` or `BLOCKED`. | Manual publisher can omit a run unless run ledger checks each receipt against a PR/readback reference; no automation is authorized by this plan. |
| 6. Independent review and references | Readiness pointed to the wrong task number and post-merge links pointed to nonexistent filenames. | Fixed readiness references to Tasks 2.2–2.3 and replaced file links with actual paths pinned at immutable merge SHA. | Reviewer verifies each linked file exists at SHA `32130914…`; exact-head review and CI rerun after docs changes. | Review approval and CI remain hosted-state facts that must be rechecked on final commit; this plan remains unmerged pending Owner review. |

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
| Evidence instrumentation before every real-source task | Tasks 2.2–2.3 are hard prerequisites for Tasks 1.2, 3.3, 4.1 real diagnostics, 5.2, and 6.2; Task 2.5 covers every run's publisher path. |
| Frame versus temporal-event success, native PTS, and 4.5-second sampling limits | Tasks 3.1–3.3. |
| Human gold, exploratory labels, holdout leakage, preregistration | Tasks 2.4 (freeze before S3/S4), 4.2 (development only), and 5.1–5.2 (audit/held-out review). |
| Reliability, performance, resume, and controlled scale | Tasks 2.2–2.3 and 6.1–6.2. |
| Six adversarial refinement cycles and independent review | Six-cycle table and stage-level review protocol. |
| Two-layer local/full and GitHub/review evidence for every run | Tasks 2.2–2.3 and 2.5; each conditional real-run task records its local archive and manual publisher outcome. |

Placeholder scan: no TODO/TBD steps remain. New interfaces are defined above; each code task names its file paths, focused regression command, stage review, and acceptance condition. No tests or implementation commands were run while authoring this plan. The final plan PR does not authorize execution; the Owner must review the plan and choose an execution method first.

## Owner Authorization and Plan Boundary

This plan describes future executable work. The Owner has authorized specification merge and planning only. Product-code implementation, real model inference, real video validation/indexing, model downloads or changes, Gate promotion, NLE, Reels, or rendering remain out of scope until separately authorized. Even after this plan PR is reviewed, implementation does not begin until the Owner explicitly approves the plan and selects an execution method.
