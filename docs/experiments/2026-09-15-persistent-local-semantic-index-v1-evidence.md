# Persistent Local Semantic Index v1 — Execution Evidence Ledger

**Date opened:** 2026-09-15  
**Status:** IMPLEMENTATION NOT STARTED — first execution session stopped cleanly for session-context exhaustion  
**Planning branch:** `planning/persistent-local-semantic-index-v1`  
**Planning authority head:** `0a84753148938fccf3f786b070723dd57ca5a3fc`  
**Approved spec:** `docs/superpowers/specs/2026-09-15-persistent-local-semantic-index-design.md`  
**Approved implementation plan:** `docs/superpowers/plans/2026-09-15-persistent-local-semantic-index-implementation-plan.md`  
**Implementation base:** `experiment/single-video-semantic-spike-v1@0c14fce1fa979d466292fbd5cfd1e876bfacee92`  
**Intended implementation branch:** `experiment/persistent-local-semantic-index-v1`  
**Gate effect:** none; this remains a repository-level experimental vertical slice.

## 1. Purpose

This ledger preserves execution evidence for the owner-approved persistent local semantic index v1. It intentionally records unsuccessful or non-start attempts as well as successful work so future sessions can distinguish technical blockers from orchestration/session-capacity blockers.

The governing design is the approved Hybrid A+B local index: append-only contiguous `float32` vectors, SQLite lifecycle/provenance, retained per-sample thumbnails, fail-closed semantic-space identity, exact brute-force cosine search, source-native PTS/timebase provenance, one writer, local/offline operation, and no query-time source decode or image re-embedding.

## 2. Attempt 0 — existing DeepSeek Gate-0 session could not begin implementation

### 2.1 Disposition

`PERSISTENT_LOCAL_INDEX_IMPLEMENTATION_NOT_STARTED — SESSION CONTEXT BUDGET EXHAUSTED`

This was explicitly a **session-capacity limit**, not a repository, architecture, authorization, dependency, model, media, or technical failure.

### 2.2 Authority verification completed successfully

The session verified before stopping:

- `origin/planning/persistent-local-semantic-index-v1 = 0a84753148938fccf3f786b070723dd57ca5a3fc`
- `origin/experiment/single-video-semantic-spike-v1 = 0c14fce1fa979d466292fbd5cfd1e876bfacee92`
- `origin/controller/gate0/portfolio-v1 = eaf11479279eb54480d36b926a0d16f0a3c77730`
- approved spec present, 392 lines
- approved plan present, 879/880 lines depending line-count convention, with Tasks 1–7 mapped to the intended package
- the prior real-video spike evidence record present on `main`
- canonical `main` observed at `8ae593303a3a77c6273c9bfd144c5f6a8407743b`

The spec was **not** read in full in that exhausted session, so implementation correctly did not begin.

### 2.3 Work deliberately not performed

The stopped session created **none** of the following:

- no implementation worktree;
- no `experiment/persistent-local-semantic-index-v1` branch;
- no implementation files;
- no tests;
- no commits;
- no evidence file;
- no remote implementation branch;
- no real-media execution.

Tasks 1–7 all remained NOT STARTED:

1. semantic-space identity and generation manifest;
2. SQLite lifecycle store, vector file, crash-tail recovery;
3. proven one-pass measured-PTS sampler + thumbnails;
4. local SigLIP embedding seam for indexing/query;
5. incremental, duplicate-aware, restartable indexer;
6. read-only exact query engine with deterministic top-K;
7. minimal index/query CLI and synthetic end-to-end proof.

### 2.4 Tests and runtime work

No new tests were written or run in Attempt 0. Inherited spike regressions were not rerun in that session. No persistent index, synthetic index, or synthetic query was executed because no implementation existed.

### 2.5 Safety / scope observations

- Network use for model/provider work: NO.
- Downloads: NO.
- Cloud: NO.
- Real user media execution: NO.
- `controller/gate0/portfolio-v1` modified: NO.
- canonical `main` modified by the DeepSeek execution session: NO.
- no Gate maturity or shared contract changed.

### 2.6 Why stopping was correct

The remaining session context was insufficient to read the full 392-line spec plus the roughly 880-line implementation plan and then execute seven TDD tasks with RED → intended failure → minimal GREEN → broader verification → per-task commit, followed by inherited regressions, local-model synthetic smoke, evidence preservation, and remote branch verification.

Starting despite that limit would have risked a partially constructed implementation and incomplete TDD/evidence discipline. The session therefore stopped before any write. This is recorded as a **clean non-start**, not as an implementation failure.

## 3. Independent reconciliation of the `main` movement noted by Attempt 0

The DeepSeek session correctly observed that `origin/main` had advanced to `8ae593303a3a77c6273c9bfd144c5f6a8407743b`. Independent GitHub comparison against the prior canonical `7dadc24b47daf1ad806a710a64bcaa0b367ee58f` shows that advance consisted only of two documentation/evidence commits affecting:

- `docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md`
- `docs/INDEX.md`

No runtime code, Gate contract, shared schema, or implementation authority changed in that `main` movement. Therefore there is **no shared-contract conflict to reconcile before implementation**. The planning branch itself is descended from `main@8ae5933...` and adds only the approved spec and implementation plan.

## 4. Durable next action

Use a **fresh DeepSeek Gate-0 Harness session** because the previous session exhausted its context budget.

The fresh session should:

1. independently fetch and verify all authority refs;
2. read the approved spec and plan in full;
3. create `experiment/persistent-local-semantic-index-v1` from exactly `0c14fce1fa979d466292fbd5cfd1e876bfacee92` in an isolated worktree;
4. execute Tasks 1–7 under TDD;
5. use only synthetic media and existing local frozen model/runtime during implementation;
6. stop before any real user-media indexing;
7. append both failures and successes to this ledger;
8. push only the experimental implementation branch after terminal verification.

No cleanup is required from Attempt 0 because it created nothing.

## 5. Standing non-claims

This ledger does not claim that the persistent index is implemented, tested, queryable, restartable, performant, production-ready, Gate-approved, or authorized for archive-wide media. It records only approved design/planning authority and the clean non-start of the first execution session.

---

## 6. Attempt 1 — fresh DeepSeek Harness Gate-0 session: Tasks 1–7 implemented

### 6.1 Disposition

`PERSISTENT_LOCAL_INDEX_READY_FOR_OWNER_REAL_MEDIA_SMOKE`

Implemented on `experiment/persistent-local-semantic-index-v1`, created from
exactly `experiment/single-video-semantic-spike-v1@0c14fce1fa979d466292fbd5cfd1e876bfacee92`
in the isolated worktree `/Users/yusuf/Repos/video-intelligence-pipeline-persistent-index`.

Orchestration note: this session inherited the plan's **inline execution**
recommendation. Task 7's steps were split across two commits (code, then
evidence) to keep the RED/GREEN cycle clean; every one of Tasks 1–7 has its own
commit and no task was collapsed into another.

### 6.2 Authority verified at session start (independent fresh fetch)

| Ref | Expected | Observed | Match |
|---|---|---|---|
| `origin/main` | at/beyond `ed20fd62852f1f776b7058bcb8dd83be3d2cc79c` | `ed20fd62852f1f776b7058bcb8dd83be3d2cc79c` | YES |
| `planning/persistent-local-semantic-index-v1` | `0a84753148938fccf3f786b070723dd57ca5a3fc` | same | YES |
| `experiment/single-video-semantic-spike-v1` | `0c14fce1fa979d466292fbd5cfd1e876bfacee92` | same | YES |
| `controller/gate0/portfolio-v1` | `eaf11479279eb54480d36b926a0d16f0a3c77730` | same | YES |

No expected authority ref had substantively advanced, so no conflict inspection
was required. The approved spec (392 lines) and the approved implementation plan
(880 lines) were both read in full before implementation began. No wording in the
plan contradicted the spec, so no spec-precedence override was needed.

### 6.3 Task commits

| Task | Commit | Message |
|---|---|---|
| 1 | `67b8ac2` | feat(index): define persistent semantic-space identity |
| 2 | `7391486` | feat(index): add transactional local vector storage |
| 3 | `7e97a7e` | feat(index): preserve measured PTS in one-pass sampler |
| 4 | `bf4f583` | feat(index): add local SigLIP embedding session |
| 5 | `e009848` | feat(index): add restartable incremental video indexing |
| 6 | `fbaf897` | feat(index): add exact read-only semantic search |
| 7 | see section 6.9 | feat(index): complete persistent local semantic index prototype |

### 6.4 Exact test commands and counts

All commands were run with the historical local runtime
(`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python`,
Python 3.14.7, torch 2.14.0, numpy 2.5.3, transformers 5.17.0, Pillow 12.3.0).

```bash
PYTHONPATH=experiments:src pytest -q experiments/persistent_local_index/tests
```

Result: **164 passed** (0 failed, 0 skipped), ~7 s.

Per-file collection counts:

| Test file | Tests |
|---|---|
| `test_model_space.py` | 39 |
| `test_storage.py` | 24 |
| `test_media_pts.py` | 16 |
| `test_embedding.py` | 19 |
| `test_source_lifecycle.py` | 21 |
| `test_indexer.py` | 11 |
| `test_search.py` | 21 |
| `test_cli_e2e.py` | 13 |
| **Total** | **164** |

Inherited spike regression oracles:

```bash
PYTHONPATH=src pytest -q \
  experiments/single-video-semantic-spike/test_text_padding_regression.py \
  experiments/single-video-semantic-spike/test_one_pass_sampler.py
```

Result: **4 passed** (1 padding + 3 sampler). The `/tmp/opt_media` CFR/VFR
fixtures were present and were used unmodified; no oracle was weakened.

### 6.5 Failures encountered, root causes, and fixes

Every failure below is recorded as it occurred. No failure was rewritten as a
success and no failing test was deleted to obtain green.

**F1 — stray syntax error in a newly written test file (Task 2).**
`test_storage.py` contained a leftover placeholder line
(`EmbeddingSpaceFactory := None`) that raised `SyntaxError` at collection.
This was my own authoring error, not an implementation failure. *Fix:* removed
the line; RED then showed the intended `ModuleNotFoundError`.

**F2 — `sqlite3.Row` compared to a tuple (Task 2).**
`assert row == ("COMPLETE", 0, 3, 1)` failed because `sqlite3.Row` does not equal
a plain tuple. *Root cause:* test oracle defect; the database contents were
correct. *Fix:* compare `tuple(row)`.

**F3 — memmap close closure raised `UnboundLocalError` (Task 2).**
`memmap_committed_prefix` returned a closure doing `del array`, which Python
treats as a local binding and therefore raised `UnboundLocalError`.
*Root cause:* real implementation bug in the returned cleanup handle.
*Fix:* hold the mapping in a list and clear that list, then close the handle.

**F4 — a space change created a sibling generation instead of failing closed (Task 2).**
`open_or_create_generation` keyed the directory on `generation_id`, so a
different semantic space silently produced a second, unreachable generation under
the same index root. *Root cause:* real gap against design section 6/19
("a semantic-space change requires a new generation" and v1 never mixes or
migrates generations automatically). *Fix:* added an explicit sibling-generation
check that fails closed naming the conflicting space field. A later test
(`test_two_specs_create_two_isolated_generations`) confirms separate index roots
are the supported isolation and that each generation's vector file holds exactly
its own committed prefix.

**F5 — `NO_SAMPLES` guard appeared unreachable (Task 3).**
`test_sampler_fails_closed_when_no_samples` asserted that a very large sampling
interval yields no samples. It does not: the preserved `select` expression begins
with `isnan(prev_selected_t)`, so frame 0 is *always* selected.
*Root cause:* my test oracle encoded a false belief about the proven algorithm,
not an implementation fault. I did **not** weaken the sampler to satisfy it.
*Fix:* replaced it with `test_huge_interval_still_yields_the_first_frame`
(asserting the real one-sample contract) plus a genuinely fail-closed
`test_sampler_fails_closed_when_decoder_produces_no_pixels` that stubs the
decoder to emit no pixels. The `NO_SAMPLES` guard is retained.

**F6 — over-complicated row↔vector oracle (Task 5).**
The first version of `test_committed_vector_prefix_matches_staged_embedding_order`
extracted expected digests with a confused `matching.pop(0)` loop and reported a
mismatch at row 3. *Root cause:* test oracle defect. Each source is embedded in
exactly one call and sources are indexed sequentially, so the flat concatenation
of recorded digests already *is* the row order. *Fix:* simplified the oracle; the
positions now match exactly. An earlier variant of this test also hashed the
downscaled thumbnails while the embedder receives full-resolution frame PNGs —
also an oracle defect, fixed by recording the bytes actually embedded.

**F7 — `thumbnail_status` was hardcoded `PRESENT` (Task 6).**
The missing-thumbnail test failed. *Root cause:* real implementation defect —
`SampleMeta` did not carry the measured status, so `exact_top_k` always reported
`PRESENT`, which would have hidden real thumbnail cache loss from the owner.
*Fix:* added a `thumbnail_status` field to `SampleMeta` (additive; every field
listed in the approved plan is preserved) and propagated the measured value.

**F8 — operator-precedence bug in the committed-length alignment check (Task 6).**
`committed_bytes % dim * 4` evaluates as `(committed_bytes % dim) * 4`.
*Root cause:* real implementation defect that would have mis-validated row
alignment. *Fix:* `committed_bytes % (dim * 4)`.

**F9 — a space mismatch was reported as a missing manifest (Task 6).**
Querying with an incompatible space raised `MANIFEST_MISSING` because the
generation directory legitimately does not exist for that space.
*Root cause:* error-fidelity gap against design section 6, which requires the
mismatch to *name the mismatched field*. *Fix:* the query path now inspects
sibling manifests and raises `SEMANTIC_SPACE_MISMATCH:<field>`.

**F10 — CLI derived `model_identity` from the local directory name (Task 7).**
`_build_space` used `model_root.name`, so the *same* frozen assets produced a
different semantic space merely by sitting at a different path. This is a real
design-consistency defect: identity must be artifact-bound, not path-bound.
*Fix:* added explicit `--model-identity` / `--model-revision` flags with the
revision defaulting to the weights SHA-256. Tests now index and query with an
identical, explicitly supplied identity.

**F11 — three earlier Task 7 test-oracle defects.**
(a) CLI output is pretty-printed JSON, so `splitlines()[-1]` captured only `}` —
fixed by parsing full stdout. (b) Several test signatures were not updated when a
`model_root` fixture was introduced, causing `NameError`. (c) `--fake-embedder`
skips model *loading* but correctly still derives space identity from processor
assets, so tests needed a synthetic asset root. All three were test-side; the CLI
behaviour was correct.

### 6.6 Rejected attempts and compromises

- **Rejected: two decode passes.** The first `media.py` draft implemented PTS
  readback as a *second* FFmpeg invocation. This would have doubled decode cost
  and contradicted the one-pass invariant. Rejected immediately; PTS is now read
  from the same invocation's `showinfo` stderr, so pixels and PTS provably come
  from one decode.
- **Rejected: silently allowing sibling generations.** Considered permitting a
  new space to open a second generation in the same index root. Rejected because
  a query could never legally join it under the no-mixing rule; failing closed
  with a named field is more honest.
- **Rejected: weakening the `NO_SAMPLES` guard** to make F5 pass. The guard was
  kept and the test was corrected instead.
- **Compromise: `--fake-embedder` flag.** Added (hidden from help) so CLI
  orchestration is testable without loading an 812 MB checkpoint. It is never
  used for any measurement or evidence claim; the real-model smoke below uses the
  real path.
- **Compromise: `thumbnail_status` added to `SampleMeta`.** An additive field
  beyond the plan's literal listing, required to satisfy design section 5.3
  ("query must report a missing thumbnail rather than silently decode source
  video"). All plan-listed fields are preserved.
- **Compromise: `generation_spec_from_manifest` added in Task 2.** Needed so a
  manifest mirror refresh reuses the manifest's recorded identity verbatim and
  can never rewrite generation identity.

### 6.7 Storage layout and identities observed

```text
<index-root>/generations/<generation-id>/
  manifest.json   index.sqlite   vectors.f32   thumbs/<row-id>.jpg   staging/
```

- SQLite `generation_state` is the authority for `committed_row_count` and
  `committed_vector_bytes`; `manifest.json` mirrors `committed_rows` only.
- Row width is 3072 bytes (768 × float32). Vectors are L2-normalized before
  persistence.
- An interrupted/uncommitted vector tail is truncated by the next writer; a
  vector file *shorter* than the commit, or a commit not divisible by the row
  width, fails closed.
- A second writer fails closed with `CONCURRENT_WRITER` via `fcntl.flock`.

### 6.8 Crash / restart / duplicate / change evidence

Each of the following is covered by a passing test, not by inspection alone:

| Property | Test |
|---|---|
| unchanged source skips sampler and embedder | `test_unchanged_digest_skips_sampler_and_embedder` |
| duplicate bytes at a second path reuse rows, no re-embedding | `test_duplicate_digest_at_another_path_reuses_rows` |
| changed bytes append new rows | `test_changed_bytes_at_same_path_appends_and_moves_location_only_after_complete` |
| old digest stays active while another location references it | `test_old_digest_stays_active_while_another_location_references_it` |
| old digest superseded only when no location references it | `test_old_digest_superseded_only_when_no_location_references_it` |
| stale `IN_PROGRESS` source redone, no partial rows | `test_stale_in_progress_source_is_redone_with_no_partial_rows` |
| interrupted append leaves nothing searchable | `test_interrupted_append_leaves_no_searchable_rows_until_commit` |
| per-source failure preserves earlier COMPLETE sources | `test_per_source_failure_does_not_invalidate_complete_sources` |
| crash tail truncated on next index invocation | `test_crash_tail_recovered_on_next_index` |
| source media bytes unchanged by indexing | `test_source_media_bytes_unchanged_by_indexing` |

### 6.9 Synthetic local-model smoke (real frozen SigLIP, MPS)

Bounded smoke using **only** generated synthetic media and the existing frozen
local model; no real user media, no network, no download.

- model: `google/siglip-base-patch16-224`
- revision: `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- `model.safetensors` SHA-256 independently re-verified as
  `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8` (matches expected)
- device: MPS (available; not requested-but-missing, so no fail-loud path was triggered)

Synthetic inputs: three 10 s 128×96 libx264 colour clips (red/blue/green),
generated locally by FFmpeg. Sampling interval 4.5 s → 3 samples per clip.

Measured results:

| Observation | Value |
|---|---|
| indexing wall time (3 clips, real SigLIP on MPS) | 2.49 s |
| query wall time (2 text queries, top-3, MPS) | 0.80 s |
| committed rows | 9 |
| committed vector bytes | 27,648 (= 9 × 3072) |
| `vectors.f32` physical bytes | 27,648 (no uncommitted tail) |
| `samples` rows / active rows | 9 / 9 |
| retained thumbnails | 9 |
| query-time FFmpeg/ffprobe invocations | 0 |
| query-time image re-embeddings | 0 (query surface has no image embedder) |
| synthetic source media SHA-256 before/after | unchanged |
| generation id | `648dd7391ec2a92e51aacdd20d11c4bd5c1a5c3ce88755066c819e0faa852508` |

Retrieval orientation check: `"a solid red scene"` ranked `red.mp4` first
(rank 1, score 0.10423); `"a solid blue scene"` ranked `blue.mp4` first
(rank 1, score 0.10119). Every hit carried the source digest, an integer measured
PTS, its timebase (`1/10240`), a derived timestamp (`00:00:00.000`,
`00:00:04.500`, `00:00:09.000` — i.e. real 4.5 s spacing, not a nominal-FPS grid),
and a `PRESENT` thumbnail path.

This confirms the *plumbing* (persisted vectors are searchable by a separate
process, with measured temporal provenance) and that unrelated colours are not
systematically confused. It is **not** a semantic-quality measurement: the
scores are low in absolute terms, the margins between colours are small, the
stimuli are flat synthetic colours, and only two queries were used. No retrieval
quality claim is made.

### 6.10 Advantages and disadvantages observed

Advantages:
- Query is genuinely cheap and independent: no decode, no image embedding, no
  model cold-load beyond text; 0.80 s wall for two queries including process and
  model start.
- Fail-closed identity is cheap to enforce: the space mismatch is detected before
  any embedding work (asserted by a test that raises if the embedder is called).
- Keeping `manifest.json` non-authoritative and SQLite authoritative made crash
  recovery a single well-defined truncation.

Disadvantages / friction found:
- The byte-identity + row-range lifecycle is the most intricate part; the
  location-reference rule required explicit, carefully ordered transactions.
- `fcntl.flock` is advisory and process-scoped; within one process a second
  `WriterLock` still fails closed, but this is not a distributed-writer guarantee.
- Thumbnail publication happens *after* the commit by design, so a crash between
  them leaves a COMPLETE source with a missing thumbnail. This is accepted as
  cache loss, and the query path reports `MISSING` instead of decoding.
- Exact search materializes all committed metadata rows into memory per query;
  this is fine at synthetic scale but is an untested cost at the ~320k-row
  design scale.

### 6.11 Explicit non-claims

This attempt does **not** claim: semantic retrieval quality on real media;
archive-scale throughput; ~400-hour indexing feasibility; the ~320k-row query
latency or RAM estimate; multi-process writer safety beyond advisory locking;
production reliability; exact edit boundaries (semantic timestamps remain
candidate evidence only); thumbnail storage sizing; provider/cloud suitability;
any Gate promotion or shared-contract change; or that MPS correctness extends
beyond the CPU/MPS cosine-1.0 check performed here.

### 6.12 Real-media run status

`NOT_EXECUTED_PENDING_OWNER_AUTHORIZATION`

No real user media was decoded, hashed, sampled, indexed, or queried. In
particular `/Users/yusuf/Movies/kolaj-1-uzun.mp4` was never touched. A real-media
persistent-index smoke requires fresh explicit owner authorization naming the
exact file or directory.

### 6.13 Safety ledger for Attempt 1

- Network used: **NO** (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`; local model
  loaded with `local_files_only=True`).
- Downloads performed: **NO**.
- Dependency installation: **NO**.
- Model acquisition: **NO**.
- Cloud/provider inference: **NO**.
- CUDA / VideoToolbox / ANN / vector database: **NO**.
- Real user media executed: **NO**.
- `controller/gate0/portfolio-v1` modified: **NO**.
- canonical `main` modified: **NO**.
- `planning/persistent-local-semantic-index-v1` modified: **NO**.
- `experiment/single-video-semantic-spike-v1` modified: **NO** (immutable; used
  read-only as reference and as the implementation base).
- Gate maturity or shared contract changed: **NO**.

### 6.14 Inherited spike invariants — preserved

- **A. SigLIP text `padding="max_length"`** — preserved in
  `embedding.TEXT_PADDING`; enforced by an embedding test and by the inherited
  `test_text_padding_regression.py` (passing).
- **B. No full per-frame `ffprobe -show_frames`** — the operational sampler never
  invokes it; asserted by two spy tests on `probe_stream` and `sample_one_pass`.
- **C. No `seconds × nominal_fps` inference** — PTS is read back from `showinfo`
  in the same decode pass and round-tripped through the probed timebase; the VFR
  test additionally asserts the sampled times are not a nominal-FPS grid.
- **D. Pixels bound to the same decoded frame's measured PTS/timebase** —
  single invocation, single filter chain.
- **E. Query performs no source decode and no image re-embedding** — asserted
  structurally (no image dependency in `query_generation`) and dynamically
  (zero FFmpeg/ffprobe calls, unchanged vector/SQLite files).
- **F. Semantic timestamps are candidate evidence only** — no exact edit boundary
  is produced or claimed; timestamps are recorded as measured PTS + timebase and
  labelled candidate retrieval evidence.

### 6.15 Durable next action

```text
OWNER_EXPLICITLY_AUTHORIZES_EXACT_REAL_VIDEO_OR_DIRECTORY_FOR_INDEXING
```

Canonical-`main` reconciliation of this implementation branch is a separate,
later owner-reviewed step. This branch must not be merged automatically and
`main` must not be modified by the implementation session.

---

## 7. Attempt 1 — final completion verification

Run after the Task 7 commit, against the frozen local model on MPS, synthetic
media only, read-only with respect to all source media.

### 7.1 §12 property matrix

| # | Property | Result | How verified |
|---|---|---|---|
| 1 | synthetic persistent index works | **PASS** | real `index` on 2 synthetic clips; 6 committed rows, 18432 committed bytes = 6 × 3072; 6 thumbnails; 2.55 s |
| 2 | separate query invocation can search persisted vectors | **PASS** | second process, `rc=0`, 0.81 s |
| 3 | query invokes no video decode | **PASS** | subprocess spy: 0 `ffmpeg`/`ffprobe` invocations |
| 4 | query invokes no image re-embedding | **PASS** | structural: `query_generation` params are `{index_root, live_spec, text_embedder, texts, top_k}` — no image dependency |
| 5 | unchanged source skips | **PASS** | re-index: `SKIPPED_UNCHANGED`, `vectors.f32` byte-identical |
| 6 | duplicate bytes reuse rows | **PASS** | duplicate copy indexed with `vectors.f32` byte-identical; duplicate location resolves to the original digest |
| 7 | changed source appends and supersedes correctly | **PASS** | old digest → `SUPERSEDED`/inactive, 0 active old rows, old physical rows preserved (3), new rows active, `bytes == rows × 3072` |
| 8 | interrupted/uncommitted vector tail recovers | **PASS** | appended 5 uncommitted rows (15360 B); next index truncated the file back to the committed length and left the row count unchanged |
| 9 | semantic-space mismatch fails closed | **PASS** | `SEMANTIC_SPACE_MISMATCH:processor_digest:...` raised and the text embedder was **never called** |
| 10 | inactive vectors cannot win | **PASS** | probed search with an *inactive row's own vector*: 3 rows returned for 6 physical rows, no inactive row or digest among hits |
| 11 | missing thumbnail is reported without decode | **PASS** | all thumbnails moved aside: `thumbnail_status="MISSING"`, `thumbnail_path=null`, 0 decode calls |
| 12 | requested unavailable MPS fails loudly | **PASS** | simulated unavailability: non-zero exit and `MPS_REQUESTED_BUT_UNAVAILABLE` on stderr |
| 13 | synthetic source remains unchanged | **PASS** | untouched `blue.mp4` SHA-256 identical before/after (the `red.mp4` used for the change test was *intentionally* replaced by that test) |

Additional integrity checks: `manifest.committed_rows` equals the SQLite committed
row count, and `vectors.f32` physical size equals `rows × 3072` exactly (no
uncommitted tail left behind).

### 7.2 Inherited spike protections

```bash
PYTHONPATH=examples:src pytest -q \
  experiments/single-video-semantic-spike/test_text_padding_regression.py \
  experiments/single-video-semantic-spike/test_one_pass_sampler.py
```

(actual command uses `PYTHONPATH=src`)

Result: **4 passed**. Mapping to the required protections:

| Protection | Where enforced | Result |
|---|---|---|
| max-length-padding regression | `test_text_padding_regression.py` + `test_embedding.py::test_text_embedding_requests_max_length_padding` | **PASS** |
| CFR measured-PTS test | `test_one_pass_sampler.py::test_cfr_sampler_uses_measured_pts` + `test_media_pts.py::test_cfr_sampler_uses_measured_pts` | **PASS** |
| VFR measured-PTS test | `test_one_pass_sampler.py::test_vfr_sampler_uses_measured_pts_not_nominal_fps` + `test_media_pts.py` VFR test (also asserts times are not a nominal-FPS grid) | **PASS** |
| no-full-frame-enumeration oracle | `test_one_pass_sampler.py::test_no_full_frame_enumeration_is_invoked` + two new spies on `probe_stream` and `sample_one_pass` | **PASS** |

### 7.3 Finding: last-location removal without re-index is not reconciled

Discovered while correcting the final verification sequence. In v1, old-digest
activity is recomputed **inside the per-source commit path**, keyed to the source
object currently being indexed. That means:

- If a path that was the *last* location referencing digest **D** simply
  disappears (or its association is dropped) and **no new source is indexed in
  that same invocation**, nothing re-evaluates D's activity. D's rows can remain
  `active=1` and therefore searchable even though no location references D.

This is a genuine v1 limitation, now recorded rather than hidden. Mitigating
facts:

- The *documented* rule — "old rows become inactive for ordinary search only when
  no currently active source location in the index refers to that old digest" — is
  satisfied on the normal path and is **PASS** (section 7.1 #7 and the dedicated
  re-verification below).
- Removing a location is not a v1 user-facing operation: the CLI never deletes
  locations, and source media is never removed or rewritten by the index.
- Consequently this cannot be triggered through the implemented command surface;
  it would require direct SQL manipulation of `source_locations`.

Dedicated re-verification of the documented rule (both locations moved to new
bytes, then one index invocation): old digest `COMPLETE→SUPERSEDED`, `active=0`,
`old_active_rows=0`, `old_physical_rows=3` preserved, new rows active, rows
3→9, locations regrouped to the two new digests. **PASS.**

A future v1.x may add an explicit reconciliation pass
(`recompute_activity(all_complete_objects)`) so a location removal is reconciled
without requiring a new-source index. This is recorded as a candidate
improvement, not implemented, because it is outside the approved design's
specified lifecycle and the plan defines no such step.

### 7.4 Measured cost observations (synthetic only)

| Operation | Count / time |
|---|---|
| index 2 clips (6 samples), real SigLIP on MPS, incl. model cold load | ~2.5 s |
| index 3 clips (9 samples), real SigLIP on MPS | 2.49 s |
| query 2 texts, top-3, separate process incl. cold load | 0.80 s |
| exact search over 6–9 committed rows | sub-millisecond (not a scale measurement) |

These are diagnostic timings on tiny synthetic inputs and are **not** a
throughput, latency, or scale claim.

### 7.5 Scope confirmation

- Changed paths are confined to `experiments/persistent_local_index/**` and
  `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-evidence.md`.
- No controller, `main`, planning, or spike branch was modified.
- No model, media, vector store, or index artifact is tracked: all index output
  lives under `/tmp` in this attempt, and no large binary was added to git.
- Real-media run status remains
  `NOT_EXECUTED_PENDING_OWNER_AUTHORIZATION`.
