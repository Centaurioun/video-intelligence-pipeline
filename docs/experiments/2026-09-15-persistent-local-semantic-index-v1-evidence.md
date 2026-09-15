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
PYTHONPATH=src pytest -q \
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

---

## 8. Attempt 2 — one-file real-media persistent-index smoke

**Session:** fresh DeepSeek Harness Gate-0 session, 2026-09-15 (UTC 20:2x).
**Implementation branch:** `experiment/persistent-local-semantic-index-v1`.
**Branch head at start of Attempt 2:** `bced5d2c5f0506ba6a41e434fb837569ce83d85e`
(working tree clean; no implementation change was made in this attempt).
**Gate effect:** none. No controller, `main`, planning, or spike branch touched.

### 8.1 Exact authorization scope

The owner authorized **exactly one** real-media source:

```text
/Users/yusuf/Movies/kolaj-1-uzun.mp4
```

Permitted: read-only indexing of that exact file, persistent index creation,
querying the resulting persistent index with the seven already-used queries, and
one re-index of the same file to verify unchanged-source skipping.

No other real media file or directory was discovered, enumerated, inspected,
hashed, decoded, or indexed. The source was passed to the CLI as a **file** path,
and `discover_inputs` returns exactly that one path for a file input (no
directory traversal, no globbing, no sibling enumeration).

### 8.2 Authority verification performed in this session

Independent fresh `git fetch --prune origin` before any work:

| Ref | Observed SHA | Expected | Result |
|---|---|---|---|
| implementation branch head | `bced5d2c5f0506ba6a41e434fb837569ce83d85e` | same | **MATCH** |
| implementation base | `0c14fce1fa979d466292fbd5cfd1e876bfacee92` | same (ancestor of head) | **MATCH** |
| `planning/persistent-local-semantic-index-v1` | `0a84753148938fccf3f786b070723dd57ca5a3fc` | same | **MATCH** |
| `controller/gate0/portfolio-v1` | `eaf11479279eb54480d36b926a0d16f0a3c77730` | same | **MATCH** |
| `origin/main` | `1026a790d6b85d88f38036fee4cd6decfe31c439` | at or beyond `1026a79…` | **MATCH** |

The existing persistent-index worktree
(`/Users/yusuf/Repos/video-intelligence-pipeline-persistent-index`) was clean and
exactly at the expected branch, so it was reused. No history was rewritten.

### 8.3 Source identity, runtime, and model identity before the run

| Observation | Value |
|---|---|
| source path | `/Users/yusuf/Movies/kolaj-1-uzun.mp4` |
| source size | `841,521,389` bytes |
| source mtime (ns) | `1789495404019984763` (Sep 15 21:03 local) |
| **source SHA-256 (before)** | `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139` |
| expected historical digest | `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139` |
| digest comparison | **MATCH** — the run proceeded |
| runtime | `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv` (Python 3.14.7, torch 2.14.0) |
| device | `mps` (`torch.backends.mps.is_available() == True`; no silent fallback path exercised) |
| model root | `/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` |
| model identity / revision | `google/siglip-base-patch16-224` / `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` |
| `model.safetensors` SHA-256 | `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8` (matches expected) |
| sampling interval | `4.5` s (fixed generation-wide constant, not a CLI knob) |
| text contract | `padding="max_length"` (`TEXT_PREPROCESSING_CONTRACT`) |
| network | `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`; no download, no install, no cloud, no provider call, no CUDA, no VideoToolbox, no ANN/vector database |

Independent stream probe of the authorized source (read-only, ffprobe metadata
only — no frame enumeration):

```text
codec=hevc  size=1440x2560  time_base=1/600  duration=265.333333 s  stream_index=0
```

Nominal `r_frame_rate`/`avg_frame_rate` were observed as `60/1` but were **not**
used to derive any temporal evidence.

### 8.4 Fresh index root

```text
/Users/yusuf/Movies/kolaj-1-uzun-persistent-index-smoke-20260915-bced5d2
```

The preferred path did not exist, so no suffix was needed and no old index was
reused for the first measurement. The root is outside the source tree and outside
the repository. Its generation directory is:

```text
generations/648dd7391ec2a92e51aacdd20d11c4bd5c1a5c3ce88755066c819e0faa852508/
  manifest.json  index.sqlite  vectors.f32  thumbs/<row>.jpg  staging/  writer.lock
```

### 8.5 Phase A — fresh real-media persistent index

One `index` invocation on the exact authorized file.

```text
PYTHONPATH=<repo>/experiments python -m persistent_local_index.cli index \
  --input /Users/yusuf/Movies/kolaj-1-uzun.mp4 \
  --index-root /Users/yusuf/Movies/kolaj-1-uzun-persistent-index-smoke-20260915-bced5d2 \
  --model-root <frozen siglip root> --weights-sha256 <verified> \
  --model-identity google/siglip-base-patch16-224 --model-revision 7fd15f… --device mps
```

CLI disposition: `indexed=1 skipped=0 reused=0 failed=0`, `row_start=0`,
`row_end=59`, `source_sha256=3834a376…`, `device=mps`.

| Metric | Value |
|---|---|
| generation ID | `648dd7391ec2a92e51aacdd20d11c4bd5c1a5c3ce88755066c819e0faa852508` |
| semantic space ID | `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a` |
| selected stream | `stream_index=0`, `hevc`, `1440x2560` |
| timebase | `1/600` |
| source duration (stream) | `265.333333` s |
| sample count | `59` |
| committed rows | `59` |
| physical `vectors.f32` bytes | `181248` |
| expected row bytes (rows × 768 × 4) | `59 × 3072 = 181248` |
| `bytes == rows × 3072` | **PASS** (`181248 == 181248`, remainder 0) |
| committed vector bytes (SQLite authority) | `181248` |
| manifest `committed_rows` mirror | `59` (equal to SQLite authority) |
| thumbnail count | `59` |
| `vectors.f32` SHA-256 | `533c58b3c4702f8e48f056d43ba275cd593ba8730862fb54916aac0ccec0b4cc` |
| sample row range | `[0, 58]` |
| active sample rows | `59` (all physical rows active) |
| index wall time | **51.30 s** (`real 51.30`, `user 413.50`, `sys 4.69`) |
| device | `mps` |
| sampling interval | `4.5` s |

Per-sample evidence requirement (every one of the 59 rows verified by direct SQL
read, not by inspection of a sample):

| Required field | Observed |
|---|---|
| source SHA-256 | all 59 rows carry `3834a376ecdb…` (1 distinct value) |
| integer measured PTS | present (`pts` integer; first `0`, last `156630`) |
| timebase numerator/denominator | all 59 rows `1 / 600` (1 distinct pair) |
| derived timestamp | present (`timestamp_human`, e.g. `00:00:04.500` … `00:04:21.050`) |
| thumbnail reference/status | all 59 rows have a distinct `thumbnail_relpath`; 59/59 files present on disk |

Temporal evidence is measured, not inferred:

- distinct measured inter-sample deltas are `4.5 s` and `4.516667 s` — i.e. real
  decoded frame instants straddling the 4.5 s selection threshold, **not** a
  synthetic nominal-FPS grid;
- for the record only, all 59 sampled instants happen to coincide with a 60 fps
  nominal grid, which is why nominal-FPS inference would have looked plausible
  here while still being methodologically invalid.

### 8.6 Phase B — first persistent query invocation

All seven fixed queries in **one** fresh process against the already-persisted
index. Query wording, Top-K=5, model, sampling interval, and scoring were not
changed or tuned at any point.

Before the query (recorded from the index root, read-only):

| Pre-query observation | Value |
|---|---|
| `vectors.f32` SHA-256 | `533c58b3c4702f8e48f056d43ba275cd593ba8730862fb54916aac0ccec0b4cc` |
| `vectors.f32` size | `181248` bytes |
| committed row count | `59` |

After the query, the same three values were re-measured and were **identical**;
the complete index-state snapshot (vectors hash/size, SQLite `generation_state`,
sample counts, `source_objects`, `source_locations`, thumbnail count, staging
emptiness) was byte-identical to the pre-query snapshot. The query neither
mutated vectors, committed rows, SQLite state, nor source media.

**First query wall time (7 texts, Top-5, incl. model cold load): 3.07 s**
(`user 1.99`, `sys 0.56`).

Top-5 results (`dist` = sampled time − owner anchor; the anchor is used only
post-hoc for this table and never drove indexing or ranking):

| Q | rank | score | row | PTS | timebase | timestamp | dist |
|---|---|---|---|---|---|---|---|
| Q1 | 1 | 0.072220 | 1 | 2700 | 1/600 | 00:00:04.500 | +1.500 s |
| Q1 | 2 | 0.060160 | 0 | 0 | 1/600 | 00:00:00.000 | −3.000 s |
| Q1 | 3 | 0.031679 | 12 | 32410 | 1/600 | 00:00:54.017 | +51.017 s |
| Q1 | 4 | −0.001605 | 2 | 5400 | 1/600 | 00:00:09.000 | +6.000 s |
| Q1 | 5 | −0.005391 | 10 | 27010 | 1/600 | 00:00:45.017 | +42.017 s |
| Q2 | 1 | 0.159595 | 13 | 35110 | 1/600 | 00:00:58.517 | +1.517 s |
| Q2 | 2 | 0.152350 | 18 | 48620 | 1/600 | 00:01:21.033 | +24.033 s |
| Q2 | 3 | 0.151014 | 14 | 37810 | 1/600 | 00:01:03.017 | +6.017 s |
| Q2 | 4 | 0.135159 | 31 | 83730 | 1/600 | 00:02:19.550 | +82.550 s |
| Q2 | 5 | 0.134048 | 29 | 78330 | 1/600 | 00:02:10.550 | +73.550 s |
| Q3 | 1 | 0.160906 | 31 | 83730 | 1/600 | 00:02:19.550 | +5.550 s |
| Q3 | 2 | 0.149281 | 30 | 81030 | 1/600 | 00:02:15.050 | +1.050 s |
| Q3 | 3 | 0.143190 | 26 | 70220 | 1/600 | 00:01:57.033 | −16.967 s |
| Q3 | 4 | 0.140554 | 27 | 72920 | 1/600 | 00:02:01.533 | −12.467 s |
| Q3 | 5 | 0.138109 | 22 | 59420 | 1/600 | 00:01:39.033 | −34.967 s |
| Q4 | 1 | 0.143329 | 36 | 97230 | 1/600 | 00:02:42.050 | +5.050 s |
| Q4 | 2 | 0.123591 | 35 | 94530 | 1/600 | 00:02:37.550 | +0.550 s |
| Q4 | 3 | 0.102555 | 22 | 59420 | 1/600 | 00:01:39.033 | −57.967 s |
| Q4 | 4 | 0.101450 | 20 | 54020 | 1/600 | 00:01:30.033 | −66.967 s |
| Q4 | 5 | 0.100849 | 31 | 83730 | 1/600 | 00:02:19.550 | −17.450 s |
| Q5 | 1 | 0.040282 | 39 | 105330 | 1/600 | 00:02:55.550 | +1.550 s |
| Q5 | 2 | 0.028109 | 38 | 102630 | 1/600 | 00:02:51.050 | −2.950 s |
| Q5 | 3 | 0.025370 | 41 | 110730 | 1/600 | 00:03:04.550 | +10.550 s |
| Q5 | 4 | 0.022616 | 46 | 124230 | 1/600 | 00:03:27.050 | +33.050 s |
| Q5 | 5 | 0.004906 | 48 | 129630 | 1/600 | 00:03:36.050 | +42.050 s |
| Q6 | 1 | 0.135599 | 45 | 121530 | 1/600 | 00:03:22.550 | −1.450 s |
| Q6 | 2 | 0.061740 | 46 | 124230 | 1/600 | 00:03:27.050 | +3.050 s |
| Q6 | 3 | 0.053513 | 43 | 116130 | 1/600 | 00:03:13.550 | −10.450 s |
| Q6 | 4 | 0.045546 | 42 | 113430 | 1/600 | 00:03:09.050 | −14.950 s |
| Q6 | 5 | 0.020978 | 47 | 126930 | 1/600 | 00:03:31.550 | +7.550 s |
| Q7 | 1 | 0.072910 | 49 | 132330 | 1/600 | 00:03:40.550 | +0.550 s |
| Q7 | 2 | 0.044959 | 25 | 67520 | 1/600 | 00:01:52.533 | −107.467 s |
| Q7 | 3 | 0.043125 | 28 | 75620 | 1/600 | 00:02:06.033 | −93.967 s |
| Q7 | 4 | 0.042380 | 20 | 54020 | 1/600 | 00:01:30.033 | −129.967 s |
| Q7 | 5 | 0.040706 | 53 | 143130 | 1/600 | 00:03:58.550 | +18.550 s |

Every hit on every query carried: `source_path`,
`source_sha256=3834a376ecdb…`, `row_id`, integer `pts`, `timebase_num/den`,
`timestamp_human`, and `thumbnail_status=PRESENT` with a resolved thumbnail path.

### 8.7 Dynamic no-decode check

A private temporary directory containing fail-fast trap executables named
`ffmpeg` and `ffprobe` was prepended to `PATH` **for the query process only**. The
traps write a marker file and then `kill -SEGV $$`, so any invocation is both
recorded and fatal. The trap mechanism was positively controlled first: invoking
`ffmpeg -version` through the trap produced exit code `139` and one marker line.
The marker log was then reset.

The real seven-query invocation ran under that `PATH` and **succeeded**
(`rc=0`, 3.07 s). The marker file was never created — zero invocations. The
system FFmpeg was never altered or replaced; only the temporary trap directory
was created, and it was removed after the check.

Classification:

```text
QUERY_TIME_VIDEO_DECODE = NO_DYNAMICALLY_CONFIRMED
```

Independent in-process corroboration: the same query was re-run through a
PEP-578 audit hook that recorded every `subprocess.Popen`/`os.exec`/`os.posix_spawn`
and every non-stdlib `open`. Result: **0 process spawns**, **0 media or image
file opens** (no `.mp4`/`.mkv`/`.png`/`.jpg` opened by the query process), and the
only non-stdlib opens were Python module caches, the model/processor assets, and
the index's own `manifest.json`/`vectors.f32`/`index.sqlite`. The source video
itself was never opened by the query path.

### 8.8 Image re-embedding check

Structural evidence (the primary basis for the classification):

- `query_generation(index_root, live_spec, texts, text_embedder, *, top_k)` takes
  a **text embedder only**; there is no image parameter and no image code path.
- `_cmd_query` builds `_build_text_embedder(...)` and never calls
  `_build_image_embedder` / `_embed_images`; `embedding.embed_images` is not on
  any query-command path.
- The query surface opens no source media (confirmed dynamically above), and
  `vectors.f32` SHA-256/size and SQLite committed state were bit-identical before
  and after each query invocation.

Classification (not upgraded to a dynamic claim, because the audit can observe
file opens and process spawns but not in-process tensor work):

```text
QUERY_TIME_IMAGE_REEMBED = NO_STRUCTURALLY_CONFIRMED
```

Caveat for honesty: `PIL.Image` is present in `sys.modules` at query runtime
because `transformers` imports it while loading the processor. Its presence is
therefore **not** evidence of image re-embedding, and no measurement here uses it
as such.

### 8.9 Phase C — second independent query invocation

The first query process exited completely. The identical seven queries were then
run in a **new** process against the same persistent index (two clean runs were
executed; both matched each other and Run 1 byte-for-byte).

| Run | Process | Wall time | Trap invocations |
|---|---|---|---|
| Query Run 1 | fresh process, under `PATH` trap | 3.07 s | 0 |
| Query Run 2 | fresh process | 2.58 s | 0 |
| Query Run 2b | fresh process (repeat) | 2.57 s | 0 |

Normalized comparison of Run 1 vs Run 2 across all 7 queries and all 35 hits
(ignoring wall-time/process metadata):

| Compared property | Result |
|---|---|
| ranked `row_id`s | identical (35/35) |
| scores | identical; max absolute delta `0.000e+00` (tolerance not even needed) |
| `source_sha256` | identical |
| `pts` / timebase / `timestamp_human` | identical |
| thumbnail identity (`thumbnail_path`, `thumbnail_status`) | identical |
| full normalized JSON | byte-identical |

```text
QUERY_RESULTS_DETERMINISTIC_ACROSS_PROCESSES = PASS
```

This is persistence across separate query invocations: process 2 rebuilt a model
session from scratch and answered from the persisted vectors alone.

### 8.10 Quality evaluation (post-hoc, owner anchors as approximate only)

Anchors were used strictly **after** retrieval. Classifications are the
rubric-enumerated ones; the visual judgement used only the **persisted
thumbnails** (no query-time source decode). Classification could not be tuned
after seeing results: the summary renderer was written with the first-run JSON
already frozen, and no query, model, interval, Top-K, threshold, or scoring
parameter was changed at any point.

| Q | anchor | top1 timestamp | top1 score | best expected rank | distance | classification |
|---|---|---|---|---|---|---|
| Q1 | 3 s | 00:00:04.500 | 0.072220 | 1 | +1.500 s | STRONG_HIT |
| Q2 | 57 s | 00:00:58.517 | 0.159595 | 1 | +1.517 s | STRONG_HIT |
| Q3 | 134 s | 00:02:19.550 | 0.160906 | 2 | +1.050 s | STRONG_HIT |
| Q4 | 157 s | 00:02:42.050 | 0.143329 | 2 | +0.550 s | STRONG_HIT |
| Q5 | 174 s | 00:02:55.550 | 0.040282 | 1 | +1.550 s | STRONG_HIT |
| Q6 | 204 s | 00:03:22.550 | 0.135599 | 1 | −1.450 s | STRONG_HIT |
| Q7 | 220 s | 00:03:40.550 | 0.072910 | 1 | +0.550 s | STRONG_HIT |

```text
STRONG_HIT = 7   USEFUL_HIT = 0   WEAK_HIT = 0   MISS = 0
```

Rubric observations for each query (Top-1 sanity: is the expected scene both
Top-1 and visually appropriate?):

- **Q1** Top-1 (r1, 4.5 s) shows young women photographing themselves with a
  phone in a busy mall concourse; the retrieved neighbourhood is the same
  selfie/shopping-centre scene. STRONG.
- **Q2** Top-1 (r13, 58.5 s) shows a line of ballet students at the studio
  barre; the whole Top-5 lies inside the studio sequence. STRONG.
- **Q3** Top-1 (r31, 139.6 s) shows the group rehearsal in front of the mirror
  wall. Note honestly: the *nearest* anchor match is at Top-2 (r30, 135.1 s,
  +1.05 s), and Top-1 is 5.55 s past the anchor while still being the same
  mirrored-rehearsal scene. STRONG by the rubric's "expected scene is Top-1 and
  visually appropriate" clause, with the sub-second-nearest frame recorded here.
- **Q4** Top-1 (r36, 162.1 s) shows a studio rehearsal with a male figure in
  dark clothing leading; Top-2 (r35, 157.6 s, +0.55 s) is the closest anchor
  frame of the same scene. STRONG by the same clause.
- **Q5** Top-1 (r39, 175.6 s) shows the castle/esplanade scene with a crowd;
  rank 2 (r38, 171.1 s) is the closer outdoor group selfie. STRONG by "expected
  scene present and Top-1"; the rank-1 composition is the wider castle view
  rather than the group selfie itself. This is the weakest visual Top-1 of the
  seven (score 0.040 vs 0.028 at rank 2 — a narrow margin).
- **Q6** Top-1 (r45, 202.6 s) shows a large Gothic cathedral facade in a city
  square, and it is also the closest anchor frame (−1.45 s). STRONG.
- **Q7** Top-1 (r49, 220.6 s) shows a poster/print of a leaping male ballet
  dancer, the closest anchor frame as well (+0.55 s). STRONG.

The persistent-implementation distribution **matches** the historical corrected
non-persistent spike distribution (STRONG 5 / USEFUL 2) but is not required to:
it is reported here as an observation, not as a target that was optimized for.

### 8.11 Phase D — re-index of the same exact file

The `index` command was run a **second** time on the same path with the same
index root and same generation configuration.

```text
disposition = SKIPPED_UNCHANGED
generation_id = 648dd7391ec2a92e51aacdd20d11c4bd5c1a5c3ce88755066c819e0faa852508 (same)
row_start = 0, row_end = 59 (same range)
indexed = 0, skipped = 1, reused = 0, failed = 0
wall time = 2.74 s (real), user 2.12, sys 0.55
```

Pre/post comparison across the re-index invocation:

| Property | Before | After | Result |
|---|---|---|---|
| `vectors.f32` SHA-256 | `533c58b3c4702f8e48f056d43ba275cd593ba8730862fb54916aac0ccec0b4cc` | same | **PASS** |
| `vectors.f32` bytes | `181248` | `181248` | **PASS** |
| committed row count | `59` | `59` | **PASS** |
| committed vector bytes | `181248` | `181248` | **PASS** |
| source row range | `[0, 58]` | `[0, 58]` | **PASS** |
| physical / active sample rows | `59 / 59` | `59 / 59` | **PASS** |
| thumbnail count | `59` | `59` | **PASS** |
| staging entries | `[]` | `[]` | **PASS** |
| manifest `committed_rows` / `created_at` | `59` / `2026-09-15T20:22:28.614222+00:00` | unchanged | **PASS** |
| full index-state snapshot | — | byte-identical | **PASS** |

No new vector rows, no image re-embedding, no duplicate thumbnail generation, no
source mutation. The skip decision is made from the source SHA-256 alone
(`source_objects.state='COMPLETE'` for the same digest, same path association),
so the sampler, thumbnailer, and image embedder were never reached.

### 8.12 Source immutability

Recomputed after **all** phases:

| Observation | Value |
|---|---|
| source SHA-256 (after) | `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139` |
| source SHA-256 (before) | `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139` |
| source size / mtime (ns) | `841521389` / `1789495404019984763` (unchanged) |
| equality | **EXACT** |

```text
SOURCE_MUTATED = NO
```

### 8.13 Performance observations

| Operation | Wall time |
|---|---|
| `FIRST_INDEX_WALL_SECONDS` | **51.30 s** |
| `FIRST_QUERY_7_TEXTS_WALL_SECONDS` | **3.07 s** |
| `SECOND_QUERY_7_TEXTS_WALL_SECONDS` | **2.58 s** (a third run measured 2.57 s) |
| `UNCHANGED_REINDEX_WALL_SECONDS` | **2.74 s** |

Readings:

- The first index is dominated by a single sequential HEVC decode of a
  265 s 1440×2560 source plus 59 SigLIP image embeddings; `user` time (413.5 s)
  far exceeds wall time, so decode/embedding are using the machine in parallel.
- Query cost is *not* a function of video duration. Across the three query runs
  the wall time is 2.57–3.07 s for 59 persisted vectors, seven texts, and a full
  cold model load — i.e. essentially text embedding plus process/model start.
  The spread between runs is larger than the search itself.
- The unchanged re-index (2.74 s) is almost entirely the fixed cost of loading
  the frozen model in the `index` command; notice that the CLI builds the image
  embedder *before* it knows whether any source will be skipped, so a
  no-work re-index still pays the model load. That is recorded as an observed
  friction, not a defect.
- **No linear extrapolation by video hours is performed or implied here.** Cost
  attribution in a persistent design is persisted-vector count + text embedding
  + exact search, not archive duration.

Clearly-labelled diagnostic comparison only (not a production benchmark) against
the previous single-video **non-persistent** spike run of **44.839 s** for the
same seven queries on the same real source:

| Aspect | Previous non-persistent spike | This persistent smoke |
|---|---|---|
| 7-text query cost | 44.839 s (encode/decode-coupled pipeline) | 3.07 s / 2.58 s |
| query-time source decode | required by that design | none (dynamically confirmed) |
| repeat query in a new process | re-derived from the video again | reads persisted vectors, byte-identical results |

The ~14× figure above is a diagnostic comparison of two differently-shaped
prototypes on one file. It is **not** a benchmark, not a throughput claim, and not
evidence about archive-scale behaviour.

### 8.14 Failures encountered in Attempt 2

No implementation defect was found, so no fix was needed and no test was added or
changed. Two process/observability issues were encountered and corrected without
touching the implementation:

1. The first version of the query-run helper captured `/usr/bin/time` output into
   a file that was then overwritten, so a wall-time reading was briefly
   unavailable. Corrected by re-running the identical command and reading
   `/usr/bin/time` directly; both readings (2.58 s / 2.57 s) agree.
2. The first version of the `PATH` trap used `exit 127`, which the shell reported
   as success in a compound command. Corrected by hardening the traps to
   `kill -SEGV $$` and re-establishing a positive control (exit 139 + marker
   line) *before* re-running the real query. The hardened traps were used for the
   recorded dynamic check.

Neither correction changed query wording, model, sampling interval, Top-K,
thresholds, or scoring. The first real-media result was preserved unmodified.

### 8.15 Advantages and disadvantages newly observed

Advantages observed on real media:

- **Persistence is real and cheap.** A second, fully independent process answers
  the same seven queries in 2.6 s with zero decode and byte-identical results.
- **Dynamic no-decode separation holds on a real 265 s HEVC source.** Zero
  `ffmpeg`/`ffprobe` invocations and zero spawns under both trap and audit-hook
  observation, with an unchanged vector file and unchanged SQLite state.
- **Unchanged-source skipping is invisible work.** Re-indexing the same 841 MB
  file costs 2.74 s and leaves every byte of the index identical.
- **Measured temporal provenance survives persistence.** Every returned hit has an
  integer PTS with its source-native `1/600` timebase, and the sampled instants
  show real-frame jitter (4.5167 s deltas) rather than a nominal-FPS grid.

Disadvantages / friction newly observed:

- The `index` command loads the frozen model before it can discover that every
  input is unchanged; a no-op re-index still pays a ~2.6–2.7 s model load.
- Absolute scores are low (0.14 best, and Q1/Q5 below 0.08) even for correct
  Top-1 hits, so a fixed absolute cosine threshold would be a poor decision rule
  on this material. Ranking, not absolute score, is what carried the retrieval.
- Q5's Top-1 is the wider castle view rather than the closer group selfie at
  rank 2, on a narrow score margin (0.040 vs 0.028) — a reminder that Top-1
  temporal proximity and compositional exactness are not the same property.
- The exact search still materializes all committed metadata rows per query;
  59 rows cannot speak to the ~320k-row design scale.

### 8.16 Non-claims (Attempt 2)

This attempt does **not** claim, and must not be read as claiming:

- archive-wide or multi-file retrieval quality (one authorized file only);
- any progress on ~400-hour indexing or ~320k real rows;
- production readiness, Gate promotion, or any shared-contract change;
- exact edit boundaries — all timestamps remain measured candidate retrieval
  evidence, not frame-accurate cuts;
- ANN necessity or non-necessity at scale;
- multi-file reliability, real-directory restartability, or scheduler behaviour;
- audio understanding or generative captioning;
- that the seven queries generalize, or that the observed STRONG distribution
  would repeat on other media;
- any behavioural guarantee of untrusted local media beyond this one file;
- dynamic proof of "no image re-embedding" beyond the structural + observational
  evidence recorded in 8.8.

### 8.17 Safety ledger for Attempt 2

- Network used: **NO** (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, local
  model root only).
- Downloads performed: **NO**.
- Dependency installation: **NO**.
- Cloud/provider inference: **NO**.
- CUDA / VideoToolbox / ANN / vector database: **NO**.
- Real media touched: **exactly one** authorized file
  (`/Users/yusuf/Movies/kolaj-1-uzun.mp4`), read-only.
- Other real media touched: **NO** (no directory enumeration; the source was
  passed as a single file path).
- `controller/gate0/portfolio-v1` modified: **NO**.
- canonical `main` modified: **NO**.
- `planning/persistent-local-semantic-index-v1` modified: **NO**.
- `experiment/single-video-semantic-spike-v1` modified: **NO**.
- Implementation code changed in Attempt 2: **NO** (observations only; the branch
  change is this evidence section).
- Index artifacts committed to git: **NO** — the whole index root, including
  thumbnails and the rendered result page, lives under
  `/Users/yusuf/Movies/kolaj-1-uzun-persistent-index-smoke-20260915-bced5d2` and
  is untracked.
- Automated tests re-run in Attempt 2:
  `PYTHONPATH=experiments:src python -m pytest experiments/persistent_local_index -q`
  → **164 passed in 7.12 s** (no regression from the real-media run; no test
  changed).

### 8.18 Attempt 2 artifacts (outside the repository)

```text
/Users/yusuf/Movies/kolaj-1-uzun-persistent-index-smoke-20260915-bced5d2/
  generations/648dd739…52508/
    manifest.json  index.sqlite  vectors.f32  thumbs/<row>.jpg
    index-A.json           (Phase A CLI summary)
    index-D.json           (Phase D re-index CLI summary)
    query-run-1.json       (Phase B query results)
    query-run-2.json       (Phase C query results, byte-identical)
    query-results.html     (per-query Top-5 page built from persisted thumbnails)
    contact-sheet-all-59.png
    query-<1..7>-top5.png
    state-pre-reindex.json  state-post-reindex.json
```

The rendered page and contact sheets were produced **only** from persisted
JPEG thumbnails; no source video was decoded to create them.

### 8.19 Attempt 2 disposition

```text
PERSISTENT_LOCAL_INDEX_REAL_MEDIA_SMOKE_PASS — ONE_FILE_ONLY
```

Real-media indexing, persistence across separate query processes, dynamic
no-decode confirmation, unchanged-source skipping, and source immutability all
hold for the single authorized file. Merge to canonical `main` remains a
separate, later owner-reviewed step; this branch must not be merged automatically.

---

## 9. Attempt 3 — synthetic 320k target-scale exact-search benchmark

**Session:** same persistent-index DeepSeek Harness session, 2026-09-15 (UTC 20:4x).
**Implementation branch:** `experiment/persistent-local-semantic-index-v1`.
**Branch head at start of Attempt 3:** `01ff6a0d9238c8bf443d067d3fcd46e0bb65f70a`.
**Implementation code changed in this attempt:** **NONE** — benchmark/evidence
work only. No ANN, HNSW, FAISS, vector database, GPU search rewrite, caching
daemon, server, or metadata redesign was implemented, and exact-search semantics
were not altered.

**Purpose.** Attempt 2 removed the real-media functional uncertainty but left the
design-scale question open: *can the current exact brute-force query path remain
practical at the intended ~400-hour sample count?* Design scale is
`400 h × 3600 / 4.5 ≈ 320,000` samples at 768 float32 (`≈ 937.5 MiB` of raw
vectors). This attempt measures that locally instead of assuming an ANN or vector
database is required.

**No real media was involved.** `/Users/yusuf/Movies/kolaj-1-uzun.mp4` was not read,
hashed, decoded, or opened; only its `stat` metadata was observed (size
`841521389`, mtime_ns `1789495404` — unchanged from Attempt 2). No user media
directory was enumerated.

### 9.1 Authority verification and benchmark root

| Ref | Observed SHA | Result |
|---|---|---|
| implementation branch head | `01ff6a0d9238c8bf443d067d3fcd46e0bb65f70a` | **MATCH** (expected) |
| `origin/main` | `1026a790d6b85d88f38036fee4cd6decfe31c439` | unchanged, not modified |
| `origin/controller/gate0/portfolio-v1` | `eaf11479279eb54480d36b926a0d16f0a3c77730` | unchanged, not modified |
| `origin/planning/persistent-local-semantic-index-v1` | `0a84753148938fccf3f786b070723dd57ca5a3fc` | unchanged, not modified |
| `origin/experiment/single-video-semantic-spike-v1` | `0c14fce1fa979d466292fbd5cfd1e876bfacee92` | unchanged, not modified |

Fresh benchmark root (outside source media and outside Git):

```text
/tmp/video-intelligence-persistent-index-scale-benchmark-320k
```

The preferred path did not exist, so no suffixed fallback was needed.

Runtime: `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv`
(Python 3.14.7, torch 2.14.0, numpy). Device `mps`
(`Apple M5 Pro`, 15 cores, 25,769,803,776 bytes RAM). Frozen local model
`google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`,
`model.safetensors` SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`.
Offline only (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`); no download, no
install, no cloud, no provider call.

### 9.2 Synthetic state generation method

Generated through the **current storage contract** (`persistent_local_index
.storage.append_source_segment` plus `open_or_create_generation`), not by writing
files by hand, so every format invariant (schema, row width, L2 normalization
check, `generation_state` authority, manifest mirror) was enforced by the
implementation itself:

- 400 synthetic source objects × 800 samples/source = **320,000** sample rows;
- vectors: `numpy.random.default_rng([20260915, source_index])` standard normal,
  L2-normalized, `float32`, row-major, C-contiguous — deterministic, finite,
  768-dimensional, unit norm (probed rows all `1.0` to float32 resolution);
- per-source deterministic fake SHA-256 identity
  (`sha256("synthetic-benchmark-source-%06d")`);
- source paths in a clearly non-existent namespace
  (`/synthetic-benchmark/nonexistent/source-%06d.mp4`) — 0 rows use any other
  path prefix;
- measured-looking integer PTS on a 4.5 s grid with timebase `1/600`
  (`pts = i × 2700`, `timestamp_human` derived exactly as the real path does);
- `state='COMPLETE'`, `active=1`, and a real `source_locations` row for each
  source;
- **no video files created, no FFmpeg/ffprobe call, no thumbnail images created.**
  Every sample's synthetic `thumbnail_relpath` points at a non-existent file, so
  the query path must report `MISSING` (it did) instead of decoding anything.

### 9.3 Storage integrity checks

| Requirement | Observed | Result |
|---|---|---|
| `committed_row_count` | `320000` | **PASS** |
| vector physical bytes | `983040000` | **PASS** |
| `320000 × 768 × 4` | `983040000` | **PASS** |
| physical == committed vector bytes (no tail) | `983040000 == 983040000` | **PASS** |
| row IDs unique / within committed prefix | `320000` distinct, min `0`, max `319999`, 0 rows `>= 320000` | **PASS** |
| active rows | `320000` | **PASS** |
| source objects | `400` (`COMPLETE`=400, `active`=400) | **PASS** |
| source locations | `400`, all under `/synthetic-benchmark/`, 0 real-looking paths | **PASS** |
| manifest mirror | `committed_rows = 320000` (equals SQLite authority) | **PASS** |

Artifact sizes:

| Artifact | Bytes |
|---|---|
| `vectors.f32` | `983,040,000` (937.5 MiB) |
| `index.sqlite` (incl. 3 indexes, wt-checkpointed) | `71,217,152` |
| `manifest.json` | `1,065` |
| `writer.lock` | `0` |
| `index.sqlite-shm` | `32,768` |
| thumbnails | `0` files (by design) |
| **generation directory total** | `1,054,290,985` (1005.5 MiB) |
| **index root total** | `1,054,291,534` (1005.5 MiB) in 7 files |

```text
SYNTHETIC_INDEX_BUILD_SECONDS = 2.139
```

The build is fast because it is pure vector generation plus batched SQLite
commits; it is **not** an indexing-throughput measurement (no media is decoded).

### 9.4 Progressive exact-search sizes (measurement A: core search, B: metadata + search)

Query vector: a real persisted unit vector from the index itself (row `106666`,
one third of the largest prefix), so the same query is used at every size.
Top-K = 5, 1 warm-up + 7 timed repetitions per size per path.

| rows | core median ms | core p95 ms | metadata+search median ms | metadata+search p95 ms | of which metadata load median ms |
|---|---|---|---|---|---|
| 10,000 | 0.90 | 1.03 | 71.63 | 92.04 | 56.15 |
| 80,000 | 9.31 | 9.38 | 692.70 | 725.23 | 537.53 |
| 160,000 | 19.03 | 19.18 | 1,449.94 | 1,636.71 | 1,054.78 |
| 320,000 | 41.99 | 44.23 | 3,043.62 | 3,179.71 | 2,117.58 |

Raw 320k samples:

```text
core      [41.72, 42.30, 43.69, 41.93, 44.23, 40.78, 41.99] ms
metadata  [3086.1, 2989.5, 3179.7, 3031.7, 3113.6, 3019.7, 3043.6] ms
```

Both paths scale linearly with committed rows. **The vector math is not the
cost:** at 320k rows the entire float32 matvec plus a realistic
`argsort`-based top-5 selection costs **42 ms (1.4 %)** of the **3,044 ms**
end-to-end exact search. The remaining ~98.6 % is materializing 320,000 sample
metadata rows from SQLite into Python objects and building/sorting 320,000
`SearchHit` records — ~2,118 ms of it is the metadata load alone.

### 9.5 Real text-embedding end-to-end query at 320k (decomposed, MPS)

Decomposition by wrapping the real callables (`load_session`, `_embed_texts`,
`search._load_committed_metadata`, `search.exact_top_k`) with `unittest.mock`
patches — observation only, no implementation file changed. Benchmark texts are
arbitrary benign strings; the vectors are synthetic random, so **no semantic
conclusion of any kind is possible from these results.**

7 texts in one invocation:

| Phase | Seconds |
|---|---|
| metadata load (320k rows) | `2.095` |
| text embedding (7 texts, MPS) | `0.103` |
| vector search (7 × exact top-5) | `1.082` |
| decomposed total | `8.985` |
| model cold load (inferred total − phases) | `≈ 5.70` |

1 text in one invocation: total `6.967 s` (see 9.6 for wall-time ranges).

Per-phase reading at 320k: metadata **≈ 2.10 s**, vector search **≈ 0.15 s per
query**, text embedding **≈ 15 ms per text**, model cold load **≈ 5–6 s**. The
query path at target scale is dominated by metadata materialization plus fixed
model cold load, not by vector math.

### 9.6 Separate-process query wall time (real CLI, 320k)

The real CLI (`python -m persistent_local_index.cli query`) run as an operator
would, under a sampling memory monitor and fail-fast FFmpeg/ffprobe `PATH` traps:

| Invocation | Wall seconds | Peak RSS MB | Trap invocations |
|---|---|---|---|
| 1 text | `6.967` | 3,506.1 | 0 |
| 1 text (repeat) | `6.130` | 3,507.9 | 0 |
| 1 text (repeat) | `5.770` | 3,506.1 | 0 |
| 7 texts | `11.932` | 3,509.2 | 0 |
| 7 texts (repeat) | `11.531` | 3,509.1 | 0 |
| 7 texts (repeat) | `11.441` | 3,509.3 | 0 |
| 7 texts (best-effort cache-evicted) | `11.697` | 3,509.5 | 0 |

```text
FULL_320K_ONE_QUERY_WALL_SECONDS   = 6.967 (range 5.770–6.967 over 3 runs)
FULL_320K_SEVEN_QUERY_WALL_SECONDS = 11.932 (range 11.441–11.932 over 3 runs)
```

The incremental cost of six extra texts is only ~3.0 s, i.e. the 7-text
invocation is *not* seven times the 1-text invocation: model cold load and the
one-time metadata materialization are amortized across the batch.

The best-effort cache-eviction run wrote 4.29 GB of unrelated fresh data before
the query but **did not** perform a privileged `purge`; `vm_stat` "File-backed
pages" barely moved (306,033 → 302,002), so this is **not** a verified cold
page-cache measurement. It is recorded as a cache-pressure observation with
wall time inside the warm range (`11.697 s`), which at least shows no dramatic
cold-cache cliff on this machine/SSD.

### 9.7 Memory behaviour: mapped vs resident

Measured with an in-process `proc_pid_rusage` phys-footprint probe plus `ps`
(no profiling software installed). The mapped vector file is `937.5 MiB`.

| Point | Phys footprint / RSS |
|---|---|
| process start | `23.9 MB` |
| after `open_generation_for_query` (memmap mapped **and** 320k metadata rows materialized) | `282.5 MB` |
| after first full matvec pass (touches every mapped page once) | `1,221.0 MB` |
| after 4 further matvec passes | `1,221.1 MB` (plateau) |

```text
MAPPED_VECTOR_MB = 937.5   (virtual/mapped mapping length)
```

Key findings, stated without conflating the two numbers:

- A read-only `np.memmap` of the 937.5 MiB file does **not** by itself make the
  file resident: after open + full metadata materialization the process sits at
  `282.5 MB`, only ~`26 MB` above the metadata-only cost.
- The matvec does touch every page, so resident memory rises to `1,221 MB` — the
  mapped file becomes resident as it is read. First pass `0.118 s`, subsequent
  passes `0.022 s`, i.e. the file stays mapped/cached after the first pass.
- Peak RSS in the full CLI 320k query processes was `3,509 MB`, versus `1,144 MB`
  after model load in the decomposed run — so the **dominant resident cost is the
  per-query Python object graph** (320,000 `SearchHit`/`SampleMeta` objects plus
  the 1.28 MB score vector and interpreter/BLAS overhead), not the vector file.
- Swap: `vm.swapusage` was byte-identical before and after every query run
  (`used = 1697.31M`), `swapouts_delta_bytes = 0`, and compressor size was flat
  (`4,814 MB → 4,807 MB`). **No swap or memory-pressure event was observed at
  320k on this 24 GiB machine** — but peak RSS of ~3.5 GiB per query process
  leaves materially less headroom than the synthetic row count alone suggests.

### 9.8 Query purity during the 320k benchmark

- Fail-fast `ffmpeg`/`ffprobe` `PATH` traps (crash-on-invoke) were positively
  controlled (exit `139` + marker line) and then used for every recorded query
  run: **0 invocations**, marker log never created.
- `stat`/SHA-256 of `vectors.f32`, and `index.sqlite` size+mtime, were captured
  before and after every query run: `state_unchanged = true` in all 7 runs.
- A PEP-578 audit hook run of the real query against a compact synthetic index
  recorded **0 process spawns**, **0 opens** of any `.mp4`/`.mkv`/`.png`/`.jpg`,
  **0 opens** of any `/synthetic-benchmark/...` source path, and **0 opens** of
  any `thumbs/` path; the only index-root files opened were `manifest.json` and
  `vectors.f32` (plus the SQLite database, which is opened by the sqlite3 C
  library and therefore does not appear as a Python `open` audit event).
- Missing thumbnails were reported, not repaired: every synthetic hit returned
  `thumbnail_status = "MISSING"` and `thumbnail_path = null`, with no source
  access. This confirms the Attempt-2 design intent on a state where *all*
  thumbnails are missing.

```text
FFMPEG_CALLS_DURING_QUERY  = 0
FFPROBE_CALLS_DURING_QUERY = 0
SOURCE_MEDIA_OPENS         = 0
IMAGE_REEMBED              = NO (structural, as Attempt 2; no image path exists)
INDEX_MUTATED_BY_QUERY     = NO
```

### 9.9 Determinism across independent processes

Five independent query processes were run at 320k (three 1-text, four 7-text
including the cache-pressure run); results were compared on row IDs, ordering,
and scores.

| Comparison | Result |
|---|---|
| ranked row IDs (Top-5) | **identical** in all runs: `[73045, 198258, 267345, 193799, 262042]` |
| ordering | **identical** |
| `source_sha256`, PTS, timebase, timestamp, thumbnail status | **identical** |
| full JSON output, 7-text run A vs run B vs run C | **byte-identical** |
| full JSON output, 1-text runs (3 processes) | **byte-identical** |

```text
DETERMINISM = PASS (ranking and ordering exact; identical within each invocation shape)
```

**One honest numerical qualification, diagnosed rather than waved away.** The
1-text runs and the 7-text runs differ in the least significant bits of the
scores (max absolute delta `2.98e-08`; e.g. rank-1 `0.171860158443` vs
`0.171860143542`). Root cause was isolated to the **model**, not the search:
`embed_texts` on MPS returns a *batch-shape-dependent* float32 vector. The same
text embedded alone gives query-vector SHA-256
`e9d7fc3eacceca77ac8785cfa8d4dd8f312ca391b0804e2400510753ffc52a72`, while the
same text embedded in a 7-text batch gives
`5c5671e8ff4400fd438def74fd67b12f11b2114150aec4db159cb7b83311e036` (max element
delta `8.2e-08`). Consequences:

- scores are **reproducible bit-for-bit within one invocation shape** (same
  batch size ⇒ byte-identical output across processes);
- rankings are stable across shapes, because the rank-4/rank-5 score gap
  (`1.8e-06`) is ~60× larger than the observed perturbation;
- text-embedding output should therefore be treated as deterministic per batch
  shape and only reproducible within normal float tolerance across shapes. No
  rank changed because of this, and it must not be mistaken for search
  nondeterminism.

Read the exact `1-text − 7-text = 1.5e-08` difference as a **model-side**
observation, not as evidence that `exact_top_k` varies.

### 9.10 Exact-search scale classification and bottleneck

```text
EXACT_SEARCH_SCALE_STATUS = EXACT_SEARCH_USABLE_BUT_COSTLY_AT_320K
BOTTLENECK_AT_320K        = SQLite sample-metadata materialization +
                            Python SearchHit construction/sort (≈ 3.0 s),
                            NOT the vector math (42 ms) and NOT the exact scan itself.
```

Evidence for the classification:

- **Correctness/robustness first:** at 320k the exact path still returns exactly
  the right answer (a query set to a persisted row returns that row at rank 1
  with cosine `1.0`), all 320,000 rows participate, and no tail/inactive row can
  win. Nothing about the scale breaks the contract.
- **Latency:** ~6–7 s for one query and ~11.5 s for seven queries per fresh
  process, of which ~5–6 s is fixed model cold load and ~3.0 s is the 320k
  metadata/result construction. Excluding fixed cold load, the scale-dependent
  part of a 7-text invocation is ~3.2 s.
- **Memory:** ~3.5 GiB peak RSS per query process, of which 937.5 MiB is the
  resident mapped vector prefix and the rest is the per-query Python object
  graph. No swap observed on a 24 GiB machine, but the headroom is real.
- **Why "costly" rather than "comfortable":** the cost is dominated by work that
  is *linear in committed rows and allocated per query* (metadata rows + result
  objects), so it grows with the archive; at 400 hours this is already
  ~3 s/query of avoidable-if-streamed work and ~3.5 GiB of per-query RSS.
- **Why not "needs further design":** the measured numbers are practical for
  interactive/experimental use on one machine, the fixed cold-load dominates a
  single query anyway, and batching amortizes the rest. Nothing measured here
  shows the exact scan is infeasible at 320k.

**This is not an ANN recommendation.** The measurement does not show an ANN is
required, and it does not show one is unnecessary. What it does show is that if a
future turn wants a cheaper query at this scale, the first thing to fix is
metadata/result materialization, which is orthogonal to ANN and does not require
changing exact-search semantics.

### 9.11 Advantages and disadvantages newly observed

Advantages:

- Exact search is **cheap in the part people expect to be expensive**: 42 ms of
  vector math at 320k, linear and predictable (`≈ 0.13 µs/row`).
- The mmap design behaves as intended: opening the index does **not** page in
  937.5 MiB; residency follows access and plateaus after the first pass.
- The generation/storage contract held at scale without modification: 320,000
  rows committed with zero tail, exact mirror equality, and no format bypass.
- Query purity scales: at 320k with *all* thumbnails missing, the query still
  performed zero decode, zero source access, and zero index mutation.
- Batching texts is strongly amortized: 6 extra texts cost ~3.0 s, not ~6× the
  single-query cost.

Disadvantages / friction newly observed:

- **Metadata materialization is the real cost**: `_load_committed_metadata`
  builds a 320,000-entry Python dict of `SampleMeta` per invocation (~2.1 s), and
  `exact_top_k` builds and sorts 320,000 `SearchHit` objects (~0.9 s), versus
  42 ms of actual vector math.
- Per-query RSS is ~3.5 GiB at 320k, dominated by those Python objects rather
  than by the vector store.
- The CLI pins one generation per query but re-materializes all metadata for
  every invocation; there is no streaming or shared-state option (by design: no
  daemon), so the per-query cost is paid in full every time.
- A ~5–6 s frozen-model cold load is paid by every fresh query process; for
  single-query use it is the largest single term.
- `mps` text embeddings are batch-shape-dependent at the 1e-8 level, so
  cross-shape bitwise score equality cannot be claimed (rankings are unaffected).

### 9.12 Failures encountered in Attempt 3

No implementation defect was found; no fix, no test change, and no code change
was made. Three measurement-tooling issues were corrected:

1. The first progressive benchmark's "core search" included only
   `argpartition`, which understated realistic top-K selection work; it was
   re-run with `argsort(-scores)[:5]` so core is a fair upper-ish bound and the
   comparison against the engine path is honest. Both runs are recorded
   (`argpartition` variant: 22.62 ms at 320k; `argsort` variant: 41.99 ms).
2. The memory probe's first version could not separate footprint from RSS on
   macOS; it was rewritten to use `proc_pid_rusage` phys-footprint, with `ps` as
   fallback, and to report mapped bytes separately.
3. `bench_monitor.py` used `Path.with_suffix`, which replaced `.json` rather than
   appending, briefly hiding one stdout capture; located and handled.

Separately, one genuine **observation** (not a defect) was diagnosed with
systematic reasoning rather than accepted as noise: the 1e-8 score difference
between invocation shapes was traced to batch-shape-dependent MPS text
embeddings (9.9), not to the search path.

### 9.13 Non-claims (Attempt 3)

This attempt does **not** claim:

- 400-hour real-archive retrieval quality, or that synthetic random vectors say
  anything about semantic quality;
- 400-hour real indexing duration or throughput (the synthetic index is not built
  from media and decodes nothing);
- real thumbnail storage cost, behaviour, or sizing (zero thumbnails exist here);
- the real metadata distribution of an actual archive (paths, digests, and PTS
  are synthetic and uniform);
- production latency, concurrency, or multi-user behaviour;
- ANN superiority or inferiority beyond the measured exact-search result at
  320k synthetic rows;
- Gate promotion, production readiness, or any shared-contract change;
- cold-page-cache latency (the cache-pressured run was best-effort, not a
  privileged purge);
- that peak RSS measured here (which includes interpreter, BLAS, and MPS
  runtime) generalizes to another machine or deployment shape.

### 9.14 Safety ledger for Attempt 3

- Real user media read/decoded/hashed: **NO**. Only `stat` metadata of the
  Attempt-2 authorized file was observed; its size and mtime are unchanged.
- User media directory enumerated: **NO**.
- FFmpeg/ffprobe invoked for benchmark construction or query: **NO**.
- Network used / downloads / dependency install: **NO / NO / NO**.
- Cloud or provider inference: **NO**.
- CUDA / VideoToolbox / ANN / vector database added: **NO**.
- Implementation code changed: **NO** (benchmark scripts live under
  `/tmp/vip-attempt3/`, outside the repository).
- `controller/gate0/portfolio-v1`, `main`, planning branch, and the preserved
  spike branch: **unmodified** (verified by fresh fetch + `rev-parse`).
- Index/benchmark artifacts committed to git: **NO** — the 1005.5 MiB synthetic
  index root is untracked and lives under `/tmp`.
- Automated tests re-run: **NO** — no implementation file changed in this
  attempt, so there is no new code to regress; the Attempt-2 run of
  `experiments/persistent_local_index` remains the last recorded state
  (**164 passed**).

### 9.15 Attempt 3 artifacts

```text
/tmp/video-intelligence-persistent-index-scale-benchmark-320k/        (1005.5 MiB, 7 files)
  generations/648dd739…52508/{vectors.f32, index.sqlite, manifest.json, writer.lock, …}
  build-summary.json
/tmp/vip-attempt3/
  bench_build.py  bench_search.py  bench_full_query.py  bench_monitor.py
  bench_memory.py  audit_query.py
  search-progressive.json / .log
  decomposed-320k-7text.json / .log
  full-320k-{1text,1text-r1,1text-r2,7text,7text-run2,7text-run4,7text-cold}.json (+stdout/stderr)
  memory-320k.json / .log
  audit-compact.json, audit-compact.stdout.json
  build-320k.log
```

The synthetic index root is disposable and was **not** deleted in this turn, so
the measurements remain re-verifiable; nothing under it is tracked by Git.

### 9.16 Attempt 3 disposition

```text
PERSISTENT_LOCAL_INDEX_TARGET_SCALE_EXACT_SEARCH_MEASURED — NO_IMPLEMENTATION_CHANGE
```

Exact search at 320,000 synthetic rows is correct, deterministic in ranking,
memory-bounded at ~3.5 GiB peak RSS with no observed swap, and dominated by
metadata/result materialization (~3.0 s) rather than vector math (42 ms). The
measurement neither justifies nor rules out an ANN; it identifies the actual
bottleneck and leaves the implementation unchanged.

---

## 10. Attempt 4 — exact-search metadata/result materialization optimization

**Session:** same persistent-index DeepSeek Harness session, 2026-09-15 (UTC 21:0x).
**Implementation branch:** `experiment/persistent-local-semantic-index-v1`.
**Branch head at start of Attempt 4:** `1f00bcde74fa9c94fc0243393bf9c7c2fb329e73`.
**Authority re-verified:** `origin/main` advanced from `1026a790…` to
`6d9818b7025ba2dd8f40dc357d195ff8ca7b8b7d` (documentation/evidence reconciliation
commits only, as the turn brief stated); `origin/controller/gate0/portfolio-v1`
`eaf11479279eb54480d36b926a0d16f0a3c77730`, planning branch `0a847531…`, and the
preserved spike branch `0c14fce1…` are unchanged. Nothing was implemented on
`main`.

**Scope.** A bounded performance refactor of the existing exact-search path,
driven by Attempt 3's measured root cause. **Not** an ANN experiment, not a
vector-database experiment, not a new retrieval architecture, not a model change,
and not a real-media run.

**No real user media involved.** `/Users/yusuf/Movies/kolaj-1-uzun.mp4` was not
read, hashed, decoded, or opened (only `stat` metadata observed, unchanged);
no user media directory was enumerated; no FFmpeg/ffprobe call was made.

### 10.1 Baseline being improved (Attempt 3, frozen)

| Quantity | Baseline |
|---|---|
| 320k core vector math + realistic Top-K | `41.99 ms` median |
| 320k full metadata + search path | `3,043.62 ms` median |
| of which full committed-metadata load | `2,117.58 ms` median |
| 1-text fresh process, 320k | `6.967 s` |
| 7-text fresh process, 320k | `11.932 s` |
| peak RSS per query process | `3,509 MB` |
| RSS after index open (320k metadata materialized) | `282.5 MB` |
| RSS after first full matvec | `1,221.1 MB` |

Root cause: one `SampleMeta` per committed row plus one `SearchHit` per **active**
row were materialized on every query, then nearly all were discarded by Top-K.

### 10.2 RED evidence (frozen before the production change)

New test module
`experiments/persistent_local_index/tests/test_search_materialization.py`
(16 tests). First run, before the production change:

```text
$ PYTHONPATH=experiments:src python -m pytest \
    experiments/persistent_local_index/tests/test_search_materialization.py -q
E   ImportError: cannot import name 'exact_top_k_indexed' from 'persistent_local_index.search'
!!! Interrupted: 1 error during collection !!!
1 error in 0.06s
```

That is the intended failure for a not-yet-existing API. The *behavioural* RED
then appeared while the new path existed but still selected candidates
incorrectly: the "bounded materialization" tests failed with counts proportional
to committed rows rather than results —

```text
E   AssertionError: built 76 SampleMeta objects for 5 hits over 80 committed rows
E   assert 76 <= (2 * 5)
E   AssertionError: constructed 9 SearchHit objects for 2 returned hits over 5 committed rows
```

Those failures were **not** test flakiness: they exposed a real off-by-semantics
defect in the new candidate selection (`np.argpartition(scores, top_k - 1)`
selects the *k-th smallest*, because a negative `kth` counts from the end). Fixed
by using the non-negative k-th-largest index `size - top_k`; see 10.4.

### 10.3 Implementation shape

`search.py` now has two explicit entry points:

* `exact_top_k(vectors, query, metadata, top_k)` — **unchanged reference
  semantics**, kept exported as the equivalence oracle for tests. It still builds
  one `SearchHit` per active row.
* `exact_top_k_indexed(vectors, query, active_mask, fetch_metadata, top_k, *, scores=None)`
  — the production query path:

  1. validate generation, semantic space, committed prefix (unchanged);
  2. mmap the committed vector prefix (unchanged);
  3. load a compact boolean **activity mask** (`load_active_row_mask`: one
     `SELECT row_id … WHERE active=1`, no joins, no metadata objects);
  4. exact-score all committed vectors with the *same* arithmetic as the
     reference (`_scores_for`, one float32 matvec promoted to float64);
  5. select winning + boundary-tied row ids from scores and the mask only
     (`_select_candidate_rows`);
  6. fetch full metadata **once per invocation** for the union of candidate row
     ids (`fetch_sample_metadata`, a single `row_id IN (…)` query);
  7. build `SearchHit` objects only for returned results.

`query_generation` now embeds all queries in one batch (unchanged), scores each
query **once** and reuses those scores for both selection and result building, and
opens/closes one SQLite connection per invocation for the metadata fetch.

`_load_committed_metadata` (the all-rows loader) was **removed** rather than kept
as dead code; no duplicate legacy implementation is retained for testing. The
observable public surface (`query_generation`) is unchanged, and the CLI is
untouched. **No schema change, no migration, no `vectors.f32` format change, no
model/sampling/calibration change, and no query-wording change.**

### 10.4 Failures encountered, root causes, rejected approaches

1. **RED collection failure** — `exact_top_k_indexed` did not exist yet. Expected;
   resolved by the implementation.
2. **Genuine defect: candidate selection covered the whole active set.** Root
   cause: `np.argpartition(active_scores, top_k - 1)`. NumPy treats a negative
   `kth` as an offset from the end of the array, so `top_k - 1` selected the
   *k-th smallest* score; the threshold comparison then selected ~all active rows.
   Consequence: correct results (the oracle tests passed) but the optimisation
   silently did nothing. Diagnosed by direct reproduction
   (`selected count: 76` of 80 vs `true top5: [66, 52, 65, 7, 5]`), fixed with the
   non-negative index `active_scores.size - top_k`, and locked in by the bounded
   materialization tests that had failed.
3. **Test-harness issue: monkeypatching a frozen dataclass.** `SampleMeta` /
   `SearchHit` are `@dataclass(frozen=True)` with `slots=True` and reject
   subclassing, so a counting subclass is impossible; the tests instead patch the
   module attribute with a wrapper function and delegate to the captured real
   class.
4. **Test-harness issue: the first bound was too tight.** The original
   `SearchHit` count was compared against `4 × hits` on a 5-row index; the real
   count is `(candidates + hits)` per scan pass plus final hits, so the bound was
   re-derived and the fixture enlarged to 80 committed rows, which also makes
   "bounded by results" genuinely distinguishable from "bounded by committed
   rows".
5. **Rejected: passing `np.argpartition` candidates without tie expansion.** A
   tie straddling the Top-K cut must be resolved by the existing tie-break order
   (source bytes → exact rational PTS → row id), so all rows at the threshold
   score are fetched. Without this, the boundary tie test failed.
6. **Rejected: changing the reference `exact_top_k` in place.** Keeping it as the
   frozen oracle is what makes the equivalence evidence meaningful.
7. **Rejected: streaming/`LIMIT`-based metadata paging** — unnecessary; fetching
   ~5–K rows by primary key is already ~0.5 ms at 320k.

### 10.5 Test results

Targeted (new module, after fix):

```text
$ PYTHONPATH=experiments:src python -m pytest \
    experiments/persistent_local_index/tests/test_search_materialization.py -q
16 passed in 0.10s
```

Complete persistent-index suite, after the refactor:

```text
$ PYTHONPATH=experiments:src python -m pytest -q experiments/persistent_local_index/tests
180 passed in 7.35s
```

(The suite was `164 passed` before this attempt; the new module adds 16.)

Inherited spike regressions:

```text
$ PYTHONPATH=src python -m pytest -q \
    experiments/single-video-semantic-spike/test_text_padding_regression.py \
    experiments/single-video-semantic-spike/test_one_pass_sampler.py
4 passed in 0.61s
```

Frozen behaviour covered by the new module: all-active ordering; an inactive row
holding the *exact* query vector must not win (both on hand-built fixtures and on
a real generation with the top three rows deactivated); mixed active/inactive;
missing thumbnail reporting; the existing tie order and boundary ties (including a
12-way tie cut at five); Top-K larger and smaller than the active set; input
validation; real-generation equivalence against the reference over full metadata
for Top-K of 1/3/5/40/200; and bounded `SampleMeta`/`SearchHit` construction.

### 10.6 Before/after — progressive exact search (same 320k synthetic state)

Benchmark identical to Attempt 3: 1 warm-up + 7 timed repetitions per size per
path, query vector taken from the index itself (row `106666`), Top-K = 5.

| rows | OLD metadata+search median | NEW metadata+search median | speedup | NEW p95 | NEW core (vector math, median) | NEW scoring | NEW select | NEW Top-K fetch | NEW result build | candidates |
|---|---|---|---|---|---|---|---|---|---|---|
| 10,000 | 71.63 ms | **2.18 ms** | 32.8× | 2.31 ms | 0.91 ms | 0.65 ms | 0.07 ms | 0.52 ms | 0.80 ms | 5 |
| 80,000 | 692.70 ms | **12.33 ms** | 56.2× | 12.61 ms | 9.36 ms | 5.58 ms | 0.29 ms | 0.55 ms | 5.90 ms | 5 |
| 160,000 | 1,449.94 ms | **23.77 ms** | 61.0× | 24.47 ms | 19.17 ms | 11.05 ms | 0.51 ms | 0.51 ms | 11.58 ms | 5 |
| 320,000 | 3,043.62 ms | **47.69 ms** | **63.8×** | 48.52 ms | 39.28 ms | 22.71 ms | 0.93 ms | 0.56 ms | 23.42 ms | 5 |

Raw 320k NEW metadata+search samples:
`[46.99, 46.65, 46.64, 48.52, 47.99, 47.69, 48.41] ms`.
Top-1 at 320k is still the query's own row `106666` with score
`0.9999999403953552`, identical to Attempt 3.

Phase reading: scoring (22.7 ms) + candidate selection (0.9 ms) + Top-K metadata
fetch (0.6 ms) + result construction (23.4 ms) ≈ 47.7 ms. The former
`2,117.58 ms` committed-metadata load is gone entirely; the remaining cost is the
one unavoidable full-prefix matvec plus the result-object construction for the
five returned hits (the "build" phase re-scores in the benchmark's
`exact_top_k_indexed` call, which is why it mirrors the scoring cost).

### 10.7 Before/after — 320k real-model end-to-end (frozen SigLIP, MPS, fresh processes)

| Measurement | Attempt 3 baseline | Attempt 4 optimized |
|---|---|---|
| 1 text, fresh process | `6.967 s` | **`3.126 s`** |
| 7 texts, fresh process | `11.932 s` | **`3.036 s`** (median of 3.055 / 3.018) |
| peak RSS (1 text) | `3,506.1 MB` | **`3,141.1 MB`** |
| peak RSS (7 texts) | `3,509.2 MB` | **`3,154.2 / 3,164.6 MB`** |

End-to-end speedup: **2.23×** for one text and **3.93×** for seven texts; peak RSS
reduced by **~10 %** (~365 MB / ~350 MB).

Decomposed 7-text run over the 320k state (model loaded before the measured
invocation, so cold load is excluded here):

| Phase | Seconds |
|---|---|
| text embedding (7 texts, MPS) | `0.095` |
| activity-state load (320k rows) | `0.075` |
| exact vector scoring, 7 queries × 320k | `0.275` |
| candidate selection | `0.026` |
| winning-row metadata fetch (union of candidates) | `0.0009` |
| result construction | `0.013` |
| total measured invocation | `0.459` |
| model cold load (fresh-process run, inferred: 3.126 − 0.459) | `≈ 2.67` |

Attempt 3's same-shape decomposed run was `8.985 s` with `2.095 s` metadata load;
the metadata term is now sub-millisecond and the whole measured invocation is
`0.459 s`.

### 10.8 Memory at 320k (optimized)

| Point | Attempt 3 baseline | Attempt 4 optimized |
|---|---|---|
| mapped vector bytes | 937.5 MiB | 937.5 MiB (unchanged) |
| RSS after index open | `282.5 MB` (320k `SampleMeta` objects) | **`33.6 MB`** (activity mask only) |
| open seconds | `2.061 s` | **`0.077 s`** |
| RSS after first full matvec | `1,221.1 MB` | `973.3 MB` |
| RSS after 4 further matvecs | 1,221.1 MB | 973.6 MB (plateau) |
| peak RSS (full CLI query) | `3,509 MB` | `3,164.9 MB` |

Mapped bytes are still reported separately from resident bytes and are **not**
inferred from one another: the 937.5 MiB mapping is not resident at open
(`33.6 MB`), becomes resident as the scan touches it, and plateaus.

Swap/compressor: `swapouts_delta_bytes = 0`, `vm.swapusage` identical before and
after every query run, compressor unchanged (`4,556,668,928` bytes before and
after the memory probe). **No memory-pressure event observed.**

Peak RSS is now dominated by the fixed model/MPS runtime (~2.16 GB after model
load) plus the resident vector prefix; the per-query Python object graph that
previously pushed peak to 3.5 GB is gone.

### 10.9 Semantic equivalence (old vs new)

Compared on the frozen 320k state, same invocation shape (never across different
MPS batch shapes):

| Comparison | Hits compared | Field mismatches | Result |
|---|---|---|---|
| Attempt-3 baseline vs optimized, 1 text | 5 | 0 | **PASS** |
| Attempt-3 baseline vs optimized, 7 texts | 35 | 0 | **PASS** |
| optimized run 1 vs optimized run 2 (fresh processes) | 35 | 0 | **PASS** |

All compared fields: `rank`, `score` (exact float equality), `row_id`,
`source_sha256`, `source_path`, `pts`, `timebase_num`, `timebase_den`,
`timestamp_human`, `thumbnail_path`, `thumbnail_status`. The 7-text stdout of the
two optimized processes was **byte-identical**, and per-query Top-1 rows/scores
match Attempt 3 exactly (Q1 `73045` / `0.171860143542`, Q2 `251294` /
`0.159658163786`, Q3 `174760` / `0.176009088755`, Q4 `11876` / `0.161759272218`,
Q5 `136320` / `0.167207673192`, Q6 `170014` / `0.154789417982`, Q7 `189895` /
`0.158949494362`).

```text
OUTPUT_EQUIVALENCE = PASS
INACTIVE_ROW_EXCLUSION = PASS
TIE_BEHAVIOR_PRESERVED = PASS
```

### 10.10 Query purity (optimized path)

- Fail-fast `ffmpeg`/`ffprobe` `PATH` traps (positive-controlled at exit 139) used
  for every fresh-process run: **0 invocations**, marker file never created.
- Vectors/SQLite state compared before and after every run:
  `state_unchanged = true` in all runs (`vectors.f32` SHA-256
  `479ad3ae8f2d482c2d4e3654ebc1dc4360ea76367d21ff10356b2b52b1b10e3b`, same size,
  same SQLite size/mtime).
- PEP-578 audit hook over the optimized query path: **0 process spawns**,
  **0 opens** of any media/image file, **0 opens** of any synthetic source path,
  **0 opens** of any `thumbs/` path. Only `manifest.json` and `vectors.f32` were
  opened under the index root (plus the SQLite database, opened by the sqlite3 C
  library, which does not raise a Python `open` audit event).
- Missing thumbnails are still reported (`thumbnail_status = "MISSING"`) and never
  repaired by decoding.

```text
FFMPEG_CALLS = 0   FFPROBE_CALLS = 0   SOURCE_MEDIA_OPENS = 0
IMAGE_REEMBED = NO   INDEX_MUTATED_BY_QUERY = NO
```

### 10.11 New bottleneck

With metadata out of the way, the 320k query path is now:

1. **fixed frozen-model cold load (~2.6–2.7 s)** — the dominant term for a
   one-shot text query; explicitly **not** optimized in this turn (no daemon,
   cache service, or shared model process was introduced);
2. the unavoidable full-prefix float32 matvec (~23 ms per query at 320k, ~0.07 µs
   per row) plus ~23 ms of result-object construction per query in the benchmark's
   re-scoring call;
3. text embedding (~14 ms per text) and the one-time activity-mask load (~75 ms
   per invocation at 320k).

Query cost is now dominated by constants (model load) and by the one linear term
(vector math) that exact search genuinely requires.

### 10.12 Performance classification

```text
EXACT_METADATA_OPTIMIZATION_MATERIAL_SUCCESS
```

Substantial reduction in both the 320k scale-dependent latency
(`3,043.62 ms → 47.69 ms`, **63.8×**; end-to-end `11.93 s → 3.04 s`, **3.93×** for
seven texts) and per-query peak RSS (`3,509 MB → 3,165 MB`, **~10 %**, with the
index-open footprint down `282.5 MB → 33.6 MB`, **88 %**), while every compared
output field is exactly equal and determinism is byte-identical across fresh
processes. No ANN, vector database, daemon, server, or model-lifetime work was
introduced.

### 10.13 Advantages and disadvantages newly observed

Advantages:

- The measured bottleneck was removable exactly where the measurement said it
  was: metadata materialization is now sub-millisecond and the exact scan is the
  main linear cost, as an exact search should be.
- Memory now scales with the resident vector prefix rather than with a per-query
  object graph: opening the index costs `33.6 MB` instead of `282.5 MB`.
- The reference semantics are still executable and are the equivalence oracle, so
  the optimization is provably behaviour-preserving rather than asserted.
- Multi-text invocations improved more than single-text ones (`3.93×` vs `2.23×`)
  because the removed work was paid per query.

Disadvantages / friction newly observed:

- Peak RSS is now dominated by the frozen model + MPS runtime (~2.16 GB), so
  further memory work at 320k would have to attack model residency, which this
  turn deliberately does not.
- A 7-text query is now essentially the same wall time as a 1-text query: the
  fixed cold load dominates, and the marginal text cost is tiny. Any further UX
  gain requires the model-lifetime question that a later turn may address.
- Result-object construction (~23 ms per query at 320k) now peers with the
  matvec (~23 ms) in the benchmark's conservative inner loop; it is small in
  absolute terms but is the largest remaining code-level term.
- The candidate selection uses `argpartition`, which allocates a full-length
  index array (~2.6 MB at 320k) per query; negligible here but a real allocation.

### 10.14 Non-claims (Attempt 4)

This attempt does **not** claim: archive-wide or real-media retrieval quality (no
real media was touched); real 400-hour indexing duration; production latency;
ANN superiority or inferiority; Gate promotion or production readiness; that the
~63.8× improvement generalizes to other hardware, other Top-K, or other row
counts; that model cold load can or should be optimized; or any change to
semantic-space identity, sampling, score calibration, or the persistent schema
(none changed).

### 10.15 Safety ledger for Attempt 4

- Real user media read/decoded/hashed: **NO** (only `stat` of the Attempt-2 file).
- User media directory enumerated: **NO**.
- FFmpeg/ffprobe invoked: **NO** (only as positive-control traps, which are not
  the system binaries).
- Network / downloads / dependency install / cloud: **NO / NO / NO / NO**.
- CUDA / VideoToolbox / ANN / vector DB / daemon / server added: **NO**.
- Persistent schema changed or migrated: **NO**.
- `controller/gate0/portfolio-v1`, `main`, planning branch, preserved spike
  branch: **unmodified** (verified by fresh fetch + `rev-parse`).
- Files changed: `experiments/persistent_local_index/search.py` (implementation)
  and `experiments/persistent_local_index/tests/test_search_materialization.py`
  (new tests), plus this ledger section. No index artifacts are tracked.

### 10.16 Attempt 4 artifacts

```text
Implementation:  experiments/persistent_local_index/search.py
Tests:           experiments/persistent_local_index/tests/test_search_materialization.py
Benchmarks:      /tmp/vip-attempt3/bench_search.py  bench_full_query.py
                 bench_monitor.py  bench_memory.py  bench_build.py  audit_query.py
Results:         /tmp/vip-attempt3/search-progressive-OLD-attempt3.json (baseline)
                 /tmp/vip-attempt3/search-progressive-NEW.json      (optimized)
                 /tmp/vip-attempt3/final-320k-{1text,7text-r1,7text-r2}.json (+stdout)
                 /tmp/vip-attempt3/final-decomposed-320k-7text.json
                 /tmp/vip-attempt3/final-memory-320k.json
                 /tmp/vip-attempt3/audit-new-compact.json
Synthetic state: /tmp/video-intelligence-persistent-index-scale-benchmark-320k
                 (320,000 rows, 983,040,000 vector bytes, no tail; untracked)
```

### 10.17 Attempt 4 disposition

```text
EXACT_METADATA_OPTIMIZATION_MATERIAL_SUCCESS — EXACT_OUTPUTS_PRESERVED
```

The bounded refactor removes the measured bottleneck (full sample-metadata and
per-row `SearchHit` materialization) without changing exact-search semantics,
ranking, tie behaviour, provenance, error behaviour, or the persistent format.
The next measured frontier is frozen-model cold load, which this turn explicitly
left untouched.
