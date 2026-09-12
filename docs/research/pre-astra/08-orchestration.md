# Phase 0.5 — Archive Orchestration and Durable State

**Stream:** H — orchestration, resume, and source-preserving execution
**Status:** architecture-audit evidence and proposed control contract; no production implementation
**Scope:** a 400-hour archive whose master media may remain in Google Drive and whose analysis produces derived proxies, segments, embeddings, transcripts, and provider enrichments.

This note deliberately separates what was observed in the reference material from
what is proposed for this project. The proposal is not an implementation approval;
it is a set of decisions and acceptance conditions for the architecture audit.

## 1. Evidence boundary

The required source reading began with [`reference-pack/indexing_tooling/NOTES.md`](../../../reference-pack/indexing_tooling/NOTES.md).
The only external source inspected for this stream was the targeted
`external/indexing_tooling/app.py` implementation at the revision recorded in the
notes (`9bff310264ebd466c99a569cba9d111c570de003`). No provider call, download,
task execution, or media mutation was performed.

The v1.0 report is treated as preserved evidence and hypotheses, not as an
approved implementation. Its relevant baseline is:

- the archive can be roughly 400 hours, so work must be idempotent and resumable;
- a file identity should retain size, modification time, and SHA-256 or a fast
  pre-hash;
- Google Drive may be the master source, with a local offline/cache copy used for
  analysis;
- an analysis proxy may be generated, but final refinement must return to the
  original source;
- source media should not be deleted automatically; and
- measured, matched, visually observed, and editorially inferred evidence classes
  must not be conflated.

The external source is useful for bounded batches, progress reporting, polling,
failure isolation, and long-video chunking. The notes explicitly classify its
session state, provider-specific downloader, cleanup, and chunk implementation as
unsuitable for a durable archive-ingestion foundation.

## 2. Observed behavior in Indexing-Tooling

The following are observations about the inspected source, not recommendations to
copy it.

### 2.1 State and queue durability

The application keeps setup, API key, provider index, current item, and aggregate
counts in Streamlit `st.session_state` (`app.py:56-87`). This is UI/process memory;
there is no persisted job record, transition log, lease, restart checkpoint, or
source-revision identity in the observed code.

The queue worker uses an in-memory `queue.Queue`, consumes a path, creates a
provider task, waits, and calls `queue.task_done()` (`app.py:503-545`). The queue
does not survive process exit, and the returned `successful_tasks` count is an
aggregate rather than a durable per-item result. A crash after task creation and
before the process returns leaves no local record from which to determine whether
the provider task should be reconciled or retried.

The UI limits a direct batch to five URL fields, downloads them with
`ThreadPoolExecutor(max_workers=5)`, and then indexes downloaded items
sequentially (`app.py:580-610`). This bounds one interaction but does not create a
global archive scheduler or a durable concurrency budget.

**Observed:** bounded UI work, in-memory queue, and visible per-item progress.
**NOT_OBSERVED:** persistent state, restart/resume, cancellation semantics,
ownership leases, idempotency keys, or reconciliation of uncertain provider tasks.

### 2.2 Provider task polling, retries, and backoff

Provider tasks are created directly with a file path and polled with a fixed
`sleep_interval=5` (`app.py:106-141`, `503-542`, `1069-1089`, `1144-1172`). The
displayed progress is a time-based heuristic capped at 0.95 while status is
`processing`; it is not provider-reported progress (`app.py:119-130`,
`1076-1089`).

Exceptions are caught and surfaced as failure. The downloader has a chain of
format/library/configuration attempts, but that is source-specific fallback logic,
not a durable retry policy for archive stages. No attempt number, retry class,
exponential backoff, jitter, absolute deadline, or persisted next-attempt time was
observed. The fixed five-second poll is not evidence of robust backoff. The
provider's behavior after a network interruption, process crash, or ambiguous
request is **NOT_OBSERVED**.

### 2.3 Long-video chunking and partial progress

For the Pegasus path, duration is measured with MoviePy and videos over 59 minutes
are split into nominal time windows. Chunks are re-encoded to H.264/AAC in a
`chunks` directory (`app.py:918-981`). The implementation loops over chunks and
records only local counters and returned provider video IDs in memory
(`app.py:989-1048`, `1057-1220`).

This gives a useful progress shape (`chunk i / total`) and permits later chunks to
be attempted after an earlier chunk fails. It does not create a durable chunk
manifest. Start/end values are derived from nominal seconds; no source PTS/timebase,
frame-boundary mapping, content checksum, tool version, or proxy-to-source
provenance is persisted in the inspected code. A process restart would have to
recreate and re-submit all work, and a repeated run can create duplicate provider
objects.

The notes also record an internal limitation: the downloader rejects sources over
3,600 seconds before the later 3,540-second chunk path, so the broad long-video
claim is not a reliable archive contract.

### 2.4 Proxy/chunk lifecycle and source-media mutation

Chunks are written beside the downloaded source in a `chunks` directory and use
temporary audio files under the process temp directory (`app.py:957-969`). Each
chunk is removed after either a successful or failed indexing attempt
(`app.py:1032-1040`, `1191-1200`), and the chunks directory is recursively removed
afterward (`app.py:1042-1046`, `1202-1206`).

More importantly, the source file is deleted after a successful non-chunked task
(`app.py:133-136`, `1094-1098`) and after the chunk path even when only some chunks
were successful (`app.py:1208-1216`). The queue callback also deletes the source
when a task reports `ready` (`app.py:524-530`). This violates the project rule that
source media is preserved and illustrates why cleanup must be limited to managed
derived artifacts.

**Observed:** derived files are treated as disposable working files; source
deletion is part of the success path and can follow partial chunk success.
**Proposed implication:** no equivalent deletion operation may exist in the core
pipeline. See the control contract below.

### 2.5 Hashing and change detection

No file hashing, source revision record, Drive file identity, ETag/revision check,
or incremental-change decision was observed in the targeted source. Filenames and
paths are used as operational identifiers. A changed file at the same path would
not be distinguished from the prior input by the observed implementation.

### 2.6 Google Drive and offline/cache behavior

The inspected source is a YouTube downloader and has no Google Drive source or
offline-cache implementation. The v1.0 report proposes Drive for Desktop and a
local cache, and identifies cloud-only/random-access behavior as a risk, but those
claims were not executed in this stream. Drive file ID, Drive revision ID/ETag,
offline pinning, copy verification, partial materialization, and behavior while a
source changes during read are therefore **NOT_OBSERVED**.

The future pipeline must not mistake a visible Drive-mounted path for a stable,
fully local byte source.

## 3. Proposed durable orchestration contract

The following is the proposed architecture for review. It is intentionally
provider-neutral and uses the terms `asset` (logical media item), `revision`
(immutable byte version), and `artifact` (a derived output for one revision and
profile).

### 3.1 Use a durable event log plus a current projection

Use a small durable control store (the engine is a reversible decision) with:

1. an append-only transition/attempt log;
2. a current projection for fast scheduling and status display; and
3. immutable artifact manifests linking every output to its exact input revision,
   profile, tool/model version, and checksum.

The log is the audit trail. The projection may be rebuilt from it. A UI progress
bar, process memory, provider dashboard, or aggregate counter is not a source of
truth.

Every transition should record at least:

```text
event_id, asset_id, revision_id, stage, prior_state, next_state,
attempt_id, worker_id, lease_expiry, observed_at, error_class,
retry_at, input_digest, output_digest, profile_version, tool_version,
source_locator, provider_task_id (if any), and provenance notes
```

The event should be written before the worker acknowledges completion. If the
worker dies after an external request but before recording the result, the stage
enters `UNCERTAIN` and is reconciled; it must not be blindly re-submitted.

### 3.2 Keep asset/revision state separate from stage-run state

A single linear video enum is insufficient for re-analysis. A source revision can
have a ready technical probe and proxy while a new embedding profile is queued, or
have a completed transcript but a failed enrichment. Model:

- **Asset:** stable logical identity (for example, a Drive file identity or local
  source locator).
- **Revision:** immutable observed bytes, identified only after a verified digest;
  a later byte change creates a new revision rather than mutating the old one.
- **Artifact:** a deterministic output keyed by revision and profile.
- **Stage run:** an attempt to produce one artifact, with its own retry and lease
  state.

Recommended revision-level progression:

```text
DISCOVERED
  -> LOCATOR_CAPTURED
  -> MATERIALIZING
  -> MATERIALIZED
  -> PROBING
  -> HASHED
  -> CLASSIFIED
  -> READY_FOR_ANALYSIS
```

Recommended stage-run states:

```text
PENDING -> CLAIMED -> RUNNING -> SUCCEEDED
                    |             |
                    |             +-> STALE (source/config superseded)
                    +-> RETRY_WAIT -> RUNNING
                    +-> BLOCKED (operator/input/external prerequisite)
                    +-> UNCERTAIN -> RECONCILING
                    +-> FAILED_PERMANENT
```

`CANCELLED` is an explicit operator outcome, not a hidden exception. `SKIPPED`
requires a recorded reason (for example, a duplicate mapped to a canonical
revision). A stage that partially completes must remain visible as `PARTIAL`, with
completed artifact IDs and failed/pending units, rather than being represented as
success or as a single opaque failure.

For a 400-hour archive, schedule independently resumable units such as
`revision × stage × profile` and, where required, `revision × chunk × stage`.
Do not make the whole archive or whole video one transaction.

### 3.3 Idempotency and exactly-once effects

The system can provide exactly-once *committed artifacts* only with durable unique
keys and reconciliation; it cannot assume exactly-once behavior from an external
provider.

For each deterministic stage, derive an idempotency key from all input dimensions:

```text
idempotency_key = hash(
  revision_digest,
  stage_name,
  stage_schema_version,
  profile/config digest,
  dependency artifact digests
)
```

Persist a unique constraint on that key. A worker first looks up an existing
`SUCCEEDED` artifact, then claims the same key under a lease. Concurrent workers
must converge on one artifact record. Write derived output to a temporary path,
verify it, atomically rename it into the managed artifact store, and commit the
manifest only after the output digest and technical validation pass.

For provider calls:

- send the key as a provider idempotency key when the API supports it;
- otherwise persist the local key and provider task ID before waiting;
- after a timeout or crash, reconcile by querying the provider task and matching
  recorded source/profile metadata where available;
- only submit a new provider task after reconciliation establishes that no prior
  task exists; and
- mark the outcome `UNCERTAIN` when the provider cannot be queried, requiring a
  bounded reconciliation job or operator decision.

Do not use a basename, path, UI count, or provider-returned video ID alone as an
idempotency key. A changed file at the same path is a different revision.

### 3.4 Hashing and change detection

Use a two-step intake identity:

1. capture source locator metadata (Drive file ID and revision ID/ETag where
   available; local path, size, mtime, and capture date for local sources);
2. use size plus a fast prefix/suffix or chunked pre-hash only to prioritize work;
3. materialize a stable local byte copy before analysis;
4. compute SHA-256 over the materialized bytes; and
5. commit the immutable `revision_id` only after the copy and digest verify.

The fast pre-hash is a scheduling optimization, not the canonical identity. If a
source has no stable Drive revision metadata, a full SHA-256 is mandatory before
reusing any prior artifact. Hashing should be streamed and checkpointable so a
restart does not discard already verified chunks, but the final digest must cover
all bytes.

Change rules:

- same stable locator revision and same SHA-256: reuse compatible artifacts;
- same locator but changed bytes/digest: create a new revision and mark dependent
  work on the old revision retained, not overwritten;
- metadata-only change with unchanged bytes: preserve the revision digest and log
  the metadata change separately;
- digest unavailable or source changed during copy: `BLOCKED`/`RETRY_WAIT`, never
  `VERIFIED`.

### 3.5 Retry, backoff, and leases

Retries belong to a durable stage-run record, not a loop around a function call.
Classify failures before retrying:

| Class | Examples | Default action |
| --- | --- | --- |
| `TRANSIENT` | network timeout, Drive temporarily offline, provider 5xx/rate limit | exponential backoff with jitter, bounded attempts/deadline |
| `RESOURCE` | disk full, cache quota, worker unavailable | pause/alert and retry after resource check |
| `INPUT` | corrupt media, unsupported codec, missing permission | `BLOCKED` or `FAILED_PERMANENT`; no blind retry |
| `EXTERNAL` | provider task rejected, expired auth, schema mismatch | bounded retry only when classified; otherwise `BLOCKED` |
| `UNCERTAIN` | request may have succeeded but result is unknown | reconcile first; do not duplicate-submit |
| `CANCELLED` | operator or policy cancellation | terminal until explicitly requeued |

For retryable work, persist `attempt_count`, `first_started_at`, `last_error`,
`next_attempt_at`, and an absolute stage deadline. Use exponential backoff with
bounded maximum and jitter; polling intervals may also back off after stable
statuses. A retry budget should be stage/profile-specific and visible in the
status API. An archive-wide concurrency limit and per-provider rate limit are
separate controls.

Workers claim work with a renewable lease. On lease expiry, a sweeper marks the
run recoverable only after checking for a committed output and reconciling any
external task ID. A stale worker must not be allowed to delete or overwrite a
newer attempt.

### 3.6 Partial progress and resumability

Long media requires an immutable chunk manifest created after probe/hash:

```text
chunk_id
revision_digest
ordinal
start_pts, end_pts, time_base
semantic_start_sec, semantic_end_sec (if applicable)
proxy_profile/tool_version
byte/output digest
status and attempt history
```

PTS/timebase and frame-boundary fields are required when available. Nominal seconds
may be retained as a semantic window but must not be labeled frame-accurate.

For each chunk, commit a manifest only after the derived chunk/proxy passes
validation and its digest is stored. On restart, skip only a manifest whose input
revision, profile, tool version, and output digest still match. Resume pending or
failed chunks independently; preserve successful chunk artifacts even when sibling
chunks fail. Mark the parent stage `PARTIAL` until a policy-defined completion gate
is met.

An interrupted write must leave either the prior committed artifact or a clearly
identified temporary object—not a partially trusted final path. Atomic rename and
post-write `ffprobe`/checksum verification are required controls, not progress UI.

### 3.7 Proxy lifecycle

Proxies and chunk files are managed derived artifacts, not replacements for source
media. Key a proxy by:

```text
proxy_key = hash(revision_digest, proxy_profile, encoder/tool version)
```

The lifecycle is:

```text
NEEDED -> GENERATING -> VALIDATING -> READY
                         |             |
                         +-> FAILED   +-> RETAINED/RECLAIMABLE
```

Generate under a temporary managed directory, validate dimensions, codec, duration,
audio policy, and source timing mapping, then atomically commit the proxy manifest.
Keep a mapping to the original revision digest and source PTS/timebase. If a proxy
is invalid or the encoder/profile changes, create a new artifact; do not overwrite
the old artifact in place.

Retention should be reference-aware: retain a proxy while any pending segment,
embedding, transcript, review, or audit record refers to it, then make it
`RECLAIMABLE` after a configurable grace period. A separate, explicit garbage
collector may remove only managed derived artifacts after checking references and
recording a deletion event. It must never delete, move, or overwrite a master
source as a side effect of successful analysis or partial failure.

### 3.8 Drive offline/cache contract

For Drive-backed sources, discovery records the remote identity and the local
locator separately. A mounted path is only a locator; it is not proof that bytes
are offline or stable.

Before probe/hash:

1. ensure the source is explicitly available offline or copy it to a dedicated
   managed cache root;
2. acquire a read-only materialization lease;
3. copy/read with a resumable mechanism into a temporary cache object;
4. verify byte count and SHA-256 (and remote revision metadata when available);
5. atomically commit the cache manifest keyed by Drive identity + remote revision
   + digest; and
6. run all analysis stages against that verified materialization, not an
   untracked mount path.

If Drive is cloud-only, offline, permission-denied, or changes during materialization,
the state is `BLOCKED` or `RETRY_WAIT` with the reason recorded. The worker must not
silently fall back to a partial file. A cache hit is valid only when the remote
identity/revision and digest match; otherwise a new revision/materialization is
created. Cache quota and eviction are explicit resource policies, and eviction may
remove only derived/local cache copies that have no active lease or dependent run.

Final frame/PTS refinement should resolve the verified original revision (or its
byte-identical materialization), not an untracked proxy. The exported edit record
must retain source locator, revision digest, PTS/timebase, and evidence precision.

### 3.9 Source-media non-mutation rule

The source-preservation invariant is absolute for normal pipeline execution:

- source files are opened read-only;
- no stage writes beside, over, renames, moves, truncates, chmods, or deletes a
  source path;
- all writes go to a managed cache/artifact root outside the source tree;
- source revision bytes are never replaced by a proxy or chunk;
- failed and partially successful runs retain source and derived evidence;
- duplicate detection creates mappings/labels, not automatic deletion; and
- any future archive-retention operation is a separately authorized workflow, not
  cleanup embedded in ingestion/indexing.

An acceptance test should use a fixture whose source is hash-protected before and
after a full interrupted/resumed run. The source digest, size, and metadata must
remain unchanged; the test should also verify that a partial chunk failure leaves
the source and successful sibling artifacts intact.

## 4. Recommended end-to-end state shape

The following is a proposal for a provider-neutral scheduler. It is not a command
or production schema.

```text
discover locator
  -> capture remote/local identity
  -> materialize stable bytes (Drive cache if needed)
  -> probe technical metadata
  -> compute/verify SHA-256
  -> classify duplicates/provenance (no delete)
  -> create immutable chunk/proxy manifests as needed
  -> schedule independent stage runs:
       segment -> embed -> transcript -> enrich -> index projection
  -> validate artifacts and evidence classes
  -> READY (or PARTIAL / BLOCKED / FAILED_PERMANENT)
```

Each arrow is an event. Each stage can be rerun against the same revision under a
new profile/model version without changing prior artifacts. A provider adapter may
report task progress, but the scheduler owns state, retry budget, leases,
idempotency, and provenance.

## 5. Decisions to freeze before implementation

These are architecture invariants, not technology selections:

1. Source bytes are immutable and never automatically deleted or overwritten.
2. A verified content digest identifies a revision; path/name/mtime alone never
   identifies one.
3. Durable event history plus a rebuildable status projection is required.
4. Idempotency is per revision, stage, profile, and dependency digest; provider
   task IDs are supporting evidence, not the sole key.
5. `PARTIAL`, `UNCERTAIN`, `BLOCKED`, and `FAILED_PERMANENT` are distinct outcomes.
6. Retry/backoff/deadline/lease state is persisted and observable.
7. Chunk/proxy timing retains PTS/timebase and explicitly labels semantic versus
   frame-accurate precision.
8. Drive materialization is verified before analysis; cloud-only or changing input
   cannot be treated as a stable source.
9. Derived-artifact garbage collection is separate from ingestion and cannot touch
   source media.
10. Evidence classes and provenance fields survive provider changes and re-indexing.

## 6. Decisions that should remain reversible

The audit should not freeze these yet:

- SQLite versus another durable control-store engine;
- a local worker queue versus a workflow engine;
- Google Drive for Desktop versus an API-based/resumable materializer;
- FFmpeg versus another approved deterministic proxy implementation;
- exact proxy resolution/codec and chunk duration;
- local, DeepSeek, Gemini, or optional TwelveLabs provider choice;
- exact retry counts, backoff caps, and worker concurrency after benchmark data;
- UI framework and progress presentation; and
- vector index/storage technology.

## 7. Minimum verification gates before build approval

An implementation specification should not be approved until a bounded PoC proves,
with actual files and recorded evidence:

1. kill/resume after discovery, materialization, hashing, proxy generation, and
   each provider-task boundary;
2. a repeated run produces no duplicate committed artifact for one identical
   revision/profile key;
3. a file changed at the same path creates a new revision and does not reuse stale
   descendants;
4. a provider request that may have succeeded is reconciled rather than blindly
   duplicated;
5. one failed chunk resumes independently while successful sibling chunks remain
   usable;
6. Drive cloud-only/offline/change-during-copy conditions are explicit
   `BLOCKED`/`RETRY_WAIT` outcomes;
7. proxy reuse is keyed by revision/profile/tool digest and validated before use;
8. all retries, leases, errors, costs, and state transitions survive process
   restart; and
9. source hashes and metadata are byte-for-byte unchanged after success, failure,
   interruption, and garbage collection of derived artifacts.

The PoC should report observed counts and timings. It should not claim that a
provider task being `ready` proves semantic quality, frame-accurate timing, or
canonical archive ingestion.

## 8. Open questions / NOT_OBSERVED

- Which Drive metadata API or Desktop integration can provide a stable revision
  token in the intended deployment?
- What is the available local disk/cache budget for the largest source and its
  proxy, chunk, and temporary working sets?
- Which media containers/codecs require a source-preserving fallback when probing
  or proxy encoding fails?
- Which provider APIs support idempotency keys, task lookup, cancellation, and
  durable progress, and what are their current rate limits?
- What is the policy for retaining provider task IDs and cost records when an
  external task is `UNCERTAIN`?
- What benchmark slice and fault-injection harness will establish retry budgets,
  throughput, cache hit rate, and operator recovery time?
- How will source-side permissions, file locks, VFR, and a file changing during
  materialization be detected and exposed to operators?

These questions are intentionally left open. No production implementation,
provider selection, or destructive cleanup policy is authorized by this note.

## 9. Source verification record

| Item | State | Evidence |
| --- | --- | --- |
| Indexing-Tooling source identity and analyzed SHA | `VERIFIED` | `reference-pack/indexing_tooling/NOTES.md`; `reference-pack/manifest.yaml` |
| Targeted queue, polling, chunking, and cleanup behavior | `VERIFIED` | Static inspection of `external/indexing_tooling/app.py` at cited lines |
| Durable resume/idempotency/hash/change detection in source | `NOT_OBSERVED` | No durable ledger, hash, revision, or idempotency path in inspected source |
| Drive offline/cache behavior | `NOT_OBSERVED` | Source is YouTube-specific; no Drive materializer was inspected |
| Provider retry reliability or task reconciliation | `NOT_OBSERVED` | No live task or provider execution performed |
| Source-preserving behavior in source | `CONTRADICTED` | Success and partial-chunk paths call `delete_file`; see `app.py:133-136`, `1094-1098`, `1208` |
| Production design approval | `NOT_APPROVED` | This document is an architecture-audit input only |
