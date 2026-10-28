# A-7 S5 Synthetic Implementation-Readiness Evidence

**Verdict: `BLOCKED_PENDING_SYNTHETIC_EVIDENCE`**
**Architecture state:** PR #254 adopted D1–D7; implementation remains unauthorized.
**Production state:** `PRODUCTION_RESOURCE_BUDGET = PENDING_EVIDENCE`.
**Scope:** source-backed, synthetic-only diagnostics; no application or test changes; no FFmpeg/FFprobe, real media, model/provider, export, or Gate action.

## 1. Baseline and authority

- Live `origin/main` after `git fetch --prune origin`: `bc032924d7129f3a7b96a9db17942d007757b00f`.
- The diagnostic branch was created in a new isolated worktree at that exact commit. The previous shared worktree was clean but behind main and was not used for writes.
- The adoption record [`2026-10-28-a7-s5-shared-admission-owner-adoption.md`](../../decisions/2026-10-28-a7-s5-shared-admission-owner-adoption.md) states **ARCHITECTURAL CONTRACT ADOPTED — IMPLEMENTATION NOT AUTHORIZED — PRODUCTION ADMISSION BLOCKED PENDING EVIDENCE**. Its D1–D7 dispositions authorize architectural direction only, not implementation or production budgets.
- PR #252 and #253 proposals remain historical proposals; A-12/P-11 amendment PR #251 is integrated. This report does not reopen or extend those decisions.
- Relevant governing instructions read: root and `src/gate3/AGENTS.md`, `docs/INDEX.md`, project handoff documents `00_PROJECT_CHARTER.md`, `01_CURRENT_STATE_AND_HANDOFF.md`, `02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`, and `03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md`.
- **VERIFIED:** target source surfaces are unchanged between the adopted decision base and this main: `src/gate3/{container,refinement}.py` and the listed `src/vip_fvs` E01/Snapshot/ReviewBundle/S5/consumer modules.

## 2. Evidence labels and execution inventory

`VERIFIED` means a repository fact or command output observed in this Goal. `MEASURED` means a diagnostic was executed here. `INFERRED` is a bounded interpretation of those observations. `NOT_OBSERVED` means the case was not exercised. `BLOCKED` means the evidence needed for a stronger claim is absent. No workflow status is represented as an evidence class.

**Executed here:** seven parser fixture cases (three repetitions each), four probe JSON sizes (three repetitions each), thirteen descriptor-prototype cases, and three combined-memory subprocess configurations (one repetition each). Python compilation succeeded for the four temporary diagnostic scripts. These were diagnostic scripts, not repository tests; no RED/GREEN or suite-pass claim is made.

**Environment:** CPython 3.14.9; macOS 27.0.1; arm64; Darwin kernel 27.0.0; APFS-like temporary filesystem supplied by the host (filesystem type not separately queried). `os.O_NOFOLLOW=256`, `dir_fd` support for `os.open` present, effective uid 501. Linux and Windows were not exercised.

**Safety ceilings:** parser fixtures at most 20,000 samples; each parser child had a 5-second timeout. Probe fixtures at most 4,096 rows; each child had a 5-second timeout. Descriptor prototype used a 64 KiB admission limit and 4 KiB read chunks; maximum observed read was 65,537 bytes (limit + one detection byte), with allocation proxy no greater than 65,536 bytes on the over-limit-growth case. Combined memory used 1, 4, and 8 MiB sources, 2,000 selected-video samples, and an 8-second subprocess timeout. No OS-enforced memory cap was configured; these are small synthetic experiments, not hard-cap proofs.

## 3. Parser and JSON measurements

The parser fixtures were generated in-process by `gate3.fixturegen.build_mp4`, with one video track and constant 40-tick deltas. `stts` run-length compression makes the `stts`-only source 482 bytes at all listed counts. The `ctts` fixture adds one signed offset per sample. Each case ran in a separate subprocess, with three timed parser calls and `tracemalloc` active around parsing. RSS is `ru_maxrss` process high-water, in bytes on this host; it includes interpreter/import baseline and is not an operation-only allocation measurement.

| Layout | Samples | Source bytes | `tracemalloc` peak | Median of 3 parse calls | Process `ru_maxrss` high-water |
|---|---:|---:|---:|---:|---:|
| stts | 1 | 482 | 3,205 B | 0.057 ms | 22,937,600 B |
| stts | 1,000 | 482 | 163,869 B | 0.532 ms | 23,314,432 B |
| stts | 10,000 | 482 | 1,608,189 B | 4.170 ms | 26,443,776 B |
| stts | 20,000 | 482 | 3,216,029 B | 8.537 ms | 29,949,952 B |
| stts+ctts | 1,000 | 4,498 | 228,201 B | 1.489 ms | 23,707,648 B |
| stts+ctts | 10,000 | 40,498 | 2,252,841 B | 13.228 ms | 29,425,664 B |
| stts+ctts | 20,000 | 80,498 | 4,508,521 B | 28.770 ms | 34,799,616 B |

Probe JSON rows were synthetic dictionaries with index, ID, media type, and one tag. `_parse_probe_streams` was loaded directly from its file to avoid importing `vip_fvs.__init__`, whose optional `persistent_local_index` dependency is absent in this environment. The measurement covers JSON decoding and the helper's row extraction; it does not verify package-wide behavior.

| Rows | JSON bytes | `tracemalloc` peak | Median parse time (3) | Process `ru_maxrss` |
|---:|---:|---:|---:|---:|
| 1 | 81 | 2,475 B | 0.008 ms | 24,051,712 B |
| 100 | 6,903 | 103,951 B | 0.167 ms | 24,281,088 B |
| 1,000 | 69,903 | 1,061,415 B | 1.560 ms | 27,115,520 B |
| 4,096 | 289,719 | 4,382,335 B | 6.439 ms | 37,027,840 B |

**MEASURED:** in the tested range, expanded timing objects and parsed JSON object graphs use much more Python memory than their encoded fixtures. 20,000 `stts+ctts` samples used about 56× the source byte count as traced peak; 4,096 probe rows used about 15.1× the JSON byte count. These ratios are fixture-specific and include parser/output or decoder objects as applicable.

**INFERRED, not measured:** a finite count/row budget must be checked before expansion/JSON object creation to bound this amplification. Linear extrapolation to 250,000 samples or 256 MiB sources is not accepted as capacity evidence. The parser currently expands `_parse_stts` run counts with `[d] * c` and expands `_parse_ctts` into per-sample lists before a source-wide budget check exists.

## 4. Combined operation-memory experiment

Each isolated subprocess generated a synthetic two-track MP4 (audio track first, video track second), with 2,000 video samples and 2,000 `ctts` offsets. The fixture was padded with synthetic trailing bytes to the target source size and written to a temporary file. The measured operation read that file in 1 MiB chunks into a mutable `bytearray`, froze it to immutable `bytes`, computed SHA-256, ran `parse_iso_bmff_timing_bytes` on the immutable bytes, ran the pure `require_stream_identity` predicate on the same byte object, and decoded small synthetic probe, refinement, ReviewBundle, and manifest JSON payloads. The JSON sizes were 101 B, 16,102 B, 16,100 B, and 4,286 B respectively. The manifest is a bounded stand-in; `verify_snapshot_evidence` was not called. ReviewBundle's full loader, E01 authority predicate, and snapshot verifier were not invoked in this model.

| Source | Selected video samples | Traced operation peak | Process `ru_maxrss` | Wall time | Digest / S5 |
|---:|---:|---:|---:|---:|---|
| 1 MiB | 2,000 | 2,356,238 B | 30,687,232 B | 0.0041 s | match / PROVEN |
| 4 MiB | 2,000 | 8,647,694 B | 42,057,728 B | 0.0089 s | match / PROVEN |
| 8 MiB | 2,000 | 17,036,302 B | 63,782,912 B | 0.0141 s | match / PROVEN |

These are one-run-per-size observations. The traced peak includes mutable staging, immutable freezing, hashing, parser output, pure identity evaluation and JSON objects. It is not a process-wide upper bound. RSS includes interpreter baseline. The combined experiment did not include full ReviewBundle/E01 execution or repeated snapshot digest reads, so actual combined operation peak may be higher. No 256 MiB source plus duplicate full buffer was attempted.

**MEASURED:** the prototype's mutable-to-immutable freeze temporarily requires both source-sized objects to coexist. The operation trace scales near two source sizes plus parser and fixed metadata costs in these small fixtures.
**NOT_OBSERVED:** production workload distribution, upper-tail sample counts, repeated snapshot verification peak, high-cardinality artifact JSON, OS-enforced memory ceilings, and a safe combined production maximum. The previously listed 256 MiB source, 250,000 samples, 16 MiB probe/refinement, 8 MiB ReviewBundle, 4,096 rows, depth 64 and 512 MiB process peak remain synthetic candidates only.

## 5. Descriptor/path admission prototype

A temporary prototype used a trusted temporary root directory descriptor, component-by-component `open(..., dir_fd=...)` for intermediate directories with `O_DIRECTORY|O_NOFOLLOW`, and a final `O_NOFOLLOW|O_NONBLOCK` open. It required a regular file, rejected `st_size > 65,536` before reading, read in chunks with a 65,537-byte maximum total detection window, compared pre/post descriptor metadata and final pathname `(dev, ino)`, froze the buffer to `bytes`, and checked SHA-256 over that exact returned object. On every refusal, the code returned no admitted object. Its allocation column is a prototype bookkeeping proxy (retained bytearray size and, on the success path, frozen copy), not allocator/RSS instrumentation.

| Synthetic case | Result | Bytes read by prototype | Buffer returned | Observation |
|---|---|---:|---|---|
| Valid regular file (1 KiB) | ADMIT | 1,024 | Yes | Digest matched |
| Initially oversized (65,537 B) | REFUSE | 0 | No | Pre-read size refusal |
| Final symlink | REFUSE | 0 | No | `O_NOFOLLOW` refused final component |
| Parent/intermediate symlink | REFUSE | 0 | No | Component open with `O_DIRECTORY|O_NOFOLLOW` refused |
| FIFO | REFUSE | 0 | No | Nonblocking open then regular-file check refused |
| Missing path | REFUSE | 0 | No | `ENOENT` |
| Truncate after first read | REFUSE | 1,024 | No | Pre/post metadata mismatch |
| Grow after first read | REFUSE | 1,124 | No | Pre/post metadata mismatch |
| Grow near 64 KiB limit | REFUSE | 65,537 | No | Limit + one detection byte; retained bytearray at most 65,536 B |
| Digest mismatch | REFUSE | 1,024 | No | Digest check after bounded materialization |
| Replace pathname after open | REFUSE | 1,024 | No | Final `(dev, ino)` differed; descriptor still referred to originally opened object |
| Controlled in-place overwrite after first read | REFUSE | 1,024 | No | Pre/post `mtime`/`ctime` changed |
| Simulated missing no-follow capability | REFUSE | 0 | No | Explicit refusal; no weaker fallback |
| Permission-denied file | NOT_EXECUTED | — | — | No portable deterministic permission-denial setup was established for this uid/filesystem |

The mutation/replacement cases used deterministic hooks in the same process, not a concurrent writer stress test. The prototype opened the supplied temporary root by pathname; safety of path components *above that root* was not established. A descriptor proves which opened object was read, not that a later pathname lookup or renderer sees the same bytes. Metadata checks can miss a writer that changes and restores bytes/metadata under a stronger adversary. macOS-only observations do not establish production platform support.

## 6. Source-read, caller, and refusal map

The table is a static source trace against this exact main. “Unbounded” means the source path has no finite read limit at that call site. “Same-byte digest” describes whether the consumed content buffer itself is hashed before parsing. A complete transitive behavior test was not run; rows below cover the identified direct S5/E01/snapshot/consumer paths, while unrelated application code is out of scope.

| Site / caller | Input and current operation | Bound / symlink / digest | Reopen and future implication |
|---|---|---|---|
| `gate3.container._resolved_byte_source_path`, lines 33–59 (read at 54–56) | Artifact-declared `source_path`/`container_path` and declared-file list; `is_file()` then `Path.read_bytes()` for SHA | Unbounded; normal path following; hashes read bytes but returns a path, not those bytes | `parse_iso_bmff_timing` later reopens. Must resolve through shared admission or keep this authority check tied to the admitted view. |
| `gate3.container.parse_iso_bmff_timing`, lines 202–204 | Named source path to whole-file `read_bytes`; delegates to byte parser | Unbounded; symlinks followed; parser hashes its materialized bytes | Every path caller reopens. Preserve public helper semantics for non-S5 callers or add a narrowly internal admitted-bytes route. |
| `gate3.container._parse_stts`/`_parse_ctts`, 91–112; `_trak_timing`, 132–139; byte parser 155–202 | In-memory source bytes expanded into per-sample tuples/lists and PTS/DTS arrays | No pre-allocation sample budget; malformed counts can reach expansion before consistent coverage refusal | Future D2 check must precede every expansion, source-wide and non-double-counting; accepted temporal results must remain exact. |
| `gate3.container.verified_measurement_artifact`, 205–275 | Persisted JSON-like artifact; when resolving, hashes named source via `_resolved_byte_source_path` then parses path | Artifact read is handled by callers; source reads unbounded and can follow symlinks; digest and parser see separate opens | Same-byte E01 proof is not guaranteed across these opens today. |
| `gate3.refinement._resolve_byte_authority`, 56–90 | Named path: `parse_iso_bmff_timing`; persisted path: artifact `read_text`, then `verified_measurement_artifact(..., require_resolved_bytes=True)` | Path reads unbounded; named source follows symlinks; artifact JSON has no local size/depth cap | E01 derives source-native facts. Shared internal byte route must preserve `is_binding_eligible` public semantics and every source/stream/table/digest check. |
| `gate3.refinement._remeasured_facts`, 345–375, called from `_byte_authority_covers` and `is_binding_eligible` | Named bytes parse at 353–358; persisted artifact `read_text` at 363, verification at 368, then `_resolved_byte_source_path` again at 372 | Unbounded artifact/source reads; persisted route can re-hash and remeasure by reopening | Caller has bool-only `is_binding_eligible`; refusals collapse to `False`. Exact byte-oriented internal API and mapping need owner-approved scope. |
| `gate3.refinement._byte_authority_covers`, 377–390 onward | Calls remeasurement, digest/source/stream checks; optionally snapshot verification | Snapshot verifier uses bounded `_digest_fd` limits sourced from evidence; see below | Snapshot validation independently reopens source and manifest, so a shared E01/S5 view alone does not eliminate all dependency reads. |
| `source_snapshot._open_regular_nofollow` / `_digest_fd`, 300–325 | Opens a path with `getattr(O_NOFOLLOW, 0)`, fstats regular-file type; reads 1 MiB blocks and checks optional limit | Source capture/verify uses finite configured max; final-component no-follow only when capability exists; parent traversal is not descriptor-relative here | Existing code can silently have no final no-follow protection on a platform lacking the flag. It returns digest/count, not immutable bytes. |
| `source_snapshot._read_snapshot_bytes`, 328–357; timing bind paths 740–752 and 848–860 | Snapshot path opened no-follow where supported; size preflight, sized mutable allocation, bounded chunk read; read-only memoryview returned | Limit enforced from initial descriptor size; checks short read; not full parent-component traversal, no post-read size/metadata/path check; no extra digest inside helper | Bind callers call `self.verify(snapshot)` then reopen source for materialization. Snapshot verify and parser are separate reads. Read-only view retains underlying local bytearray but does not prove filesystem immutability. |
| `source_snapshot.verify_snapshot_evidence`, 1056–1132 | Opens snapshot and manifest, bounded digest reads (source limit from evidence, manifest 1 MiB), then reads manifest bytes and validates content/digests | Bounded streaming; final `O_NOFOLLOW` only if available; directory components lstat/private-mode checked, but path walk is not a single root-dirfd traversal | Repeated V3/E01 validation reopens both files. Does not produce shared source buffer for E01/S5. |
| `ReviewBundle._validate_payload` V3, lines 141–151 | Calls `verify_snapshot_evidence` before artifact resolution | External dependency read, bounded as snapshot verifier; exception makes structural payload validation fail today | Adopted rule intends structurally valid V3 load as unverified when external dependencies unavailable; implementation must separate phases without accepting malformed/tampered records. |
| `ReviewBundle._resolve_artifact_identity`, lines 322–355; `create` 376–389 | Reads persisted refinement JSON at 326, canonical/digest checks, invokes `is_binding_eligible` at 342 | Artifact read unbounded; source revalidation through E01 unbounded | ReviewBundle creation runs E01, not S5. No `require_bound_stream_identity` call was found in `review_bundle.py` on this main. |
| `ReviewBundle.load_review_bundle`, lines 478–494 | Reads sealed ReviewBundle JSON using `read_bytes`, validates canonical bytes and record | Unbounded; normal path following; record digest/canonical bytes checked after materialization | V1/V2/V3 structural load is coupled to external V3 snapshot validation in payload validator. |
| `stream_identity_gate._read_verified_container`, 77–91; `require_bound_stream_identity`, 170–204 | Reads source using `Path.read_bytes`; hashes same bytes; parses track structure. Multi-track then reads probe at 133–153 and JSON-decodes at 156–167 | Both reads unbounded; ordinary path following; SHA is over exact materialized byte objects | Single-track path skips probe artifact. Function is invoked by `refinement_adapter` at 213 (S4 bind-time), not by ReviewBundle in current tree. |
| `refinement_adapter`, 187–213, 280 | Parses source for E01-like refinement and later calls stream identity gate; then uses authoritative eligibility | Source may be opened once for timing and again inside S2/S3 identity; current independently bounded/shared identity not established here | Existing bind-time enforcement is separate from proposed fresh ReviewBundle consumer admission. Do not claim it implements S5. |
| HumanDecision create/resume, `human_decision.py` 130–137 and 263–287 | Requires `bundle.current_e01_validated`; decision load reads its artifact JSON | E01 predicate revalidation is an indirect read path; artifact loader itself uses `read_bytes` (264) | No S5 call found in these functions. Fresh operation-level S5 remains to be wired under its adopted authority. |
| Real-plan single/multi/lineage, `real_plan.py` 252–280, 284+, 477+, 580+, 595+ | Loads refinement artifact with `read_bytes` (256), calls `is_binding_eligible` (268); fixture path also calls it (417) | Artifact/source revalidation inherits unbounded E01 reads | Each selected record/lineage path needs its own fresh S5 at the approved boundary; later consumer reopen remains separate. |
| Local preview, `local_preview.py` 187, 651, 672, 783, 911, 944, 1020–1023 | Reads evidence/source and before/after source bytes; preview workflows can invoke runner and read output | Several source/evidence reads unbounded, normal path following | No preview execution occurred. S5 must guard admission, and a later native renderer/path reopen is a distinct identity boundary. |
| Sealed/decision/plan JSON (`review_bundle.py` 480, `human_decision.py` 264, `real_plan.py` 256/810; preview evidence paths) | Record/artifact JSON materialization | No uniform finite byte/depth/row cap observed | Candidate JSON budgets remain test-only; each parser needs pre-parse size and post-parse shape limits. |

### Refusal behavior visible in source

- `is_binding_eligible(record)` is authoritative and returns `False` when byte remeasurement or evidence checks do not succeed. Its internal named-byte and persisted-artifact paths distinguish reasons such as `NAMED_BYTES_UNMEASURABLE`, `PERSISTED_MEASUREMENT_ARTIFACT_UNREADABLE`, and unresolved declared bytes, but the public predicate remains boolean.
- Stream identity uses `StreamIdentityUnproven` with reasons including `BOUND-EVIDENCE-UNAVAILABLE`, `COUNT-MISMATCH`, `POSITIONAL-MISMATCH`, `TRACK-ID-UNUSABLE`, `TRACK-ID-DUPLICATE`, `SELECTED-NOT-VIDEO`, and selection ambiguity. Refused evidence keeps `demuxer_build_state=NOT_OBSERVED`.
- Snapshot paths raise `SourceSnapshotError` classifications including quota, path/open/non-regular, digest/manifest, and temporal-measurement refusals.
- A new sample-budget refusal code and its mapping through parser, E01 boolean eligibility, ReviewBundle loading, and consumer errors are **NOT_DEFINED**. D2 permits the principle but not the numeric limit, signature, caller inventory or code write.

## 7. Acceptance contracts for future synthetic TDD

These are **future predicates**, not tests run in this Goal.

### Parser / E01

1. Construct an ISO-BMFF file with a tiny `stts` box declaring a count over a low synthetic budget; assert refusal before any per-sample list/tuple allocation (instrument allocation or expansion helper). Repeat for `ctts` run expansion. Keep fixture bytes small.
2. Across multiple tracks, assert one source-wide cumulative sample budget; count `stts` samples once and do not double-count matching `ctts` coverage. Reject overflow, malformed table-size/count mismatch, unsupported versions, zero runs and over-budget shapes with stable documented refusal mapping.
3. For accepted fixture corpus, compare exact result mappings, `pts_ticks`, `dts_ticks`, composition offsets, selected stream and `media_timescale` before/after; no accepted source-native result may change.
4. Test named-byte and persisted-measurement-artifact E01 derivations against the same immutable admitted buffer; reject self-asserted digest, unresolved source, alternate locator, changed artifact digest, mismatched stream and caller-injected timing arrays. Confirm public `is_binding_eligible` remains authoritative and its accepted/refused semantics do not weaken.
5. Inventory and run compatibility tests for every direct parser caller, including `gate3.verify`, `qc`, `plan`, `discriminating`, functional prototype, source snapshot v1/v2 and `refinement_adapter`. Unrelated Gate-3 callers must retain default behavior unless exact parser exception scope states otherwise.

### Historical ReviewBundle

For each V1/V2/V3: valid record + dependencies available; valid record + dependency absent/unreadable; malformed schema; changed record digest; changed dependency digest; mismatched source/snapshot/probe; and binding attempt while current E01/S5 unavailable. Structurally valid records with unavailable dependencies load only unverified and grant no authority. Malformed/tampered records refuse. Specifically assert V3 snapshot failure is classified as external revalidation/unverified instead of structural corruption, while sealed bytes, schema, digest and receipt remain byte-identical. `current_e01_validated` stays E01-only; no serialized S5 state appears.

### Consumers and source identity

Test fresh S5 for HumanDecision creation and resume; real-plan single selection, every multi-selection and every lineage link; local preview admission; repeated operation after source/probe mutation; artifact-only refusal; valid legacy single-track path; multi-track audio-before-video positional match and mismatch. Each new operation rechecks current evidence; no prior bool is cached/serialized/inherited. S5 does not imply that a later renderer reopening a path reads identical bytes.

### No-native / no-temporal-regression

Static and monkeypatch-based assertions: S5 calls only structural identity on admitted bytes; it adds no timing-table parse, no PTS/timebase/edit-boundary computation, no FFmpeg/FFprobe call, and no source write. Assert exact input digest equals the immutable buffer consumed by both E01 and S5. A later renderer is out of this scope.

### Descriptor and resource

Repeat the attack matrix with instrumented read-byte counters: oversized initial size has zero content reads; growth cannot exceed limit + one detection byte and no returned buffer; truncation, digest mismatch, mutation, path replacement, symlink, FIFO, missing capability and missing file return no buffer. Add platform-specific tests for intermediate path components and reparse points before declaring support. Test memory under isolated subprocesses with combined parser and JSON configurations; use RSS plus traced allocations and a documented safety margin. No production budget follows from these synthetic cases.

## 8. Budget and authority status

| Requirement | Status in this Goal |
|---|---|
| Finite synthetic source admission | `MEASURED` at 64 KiB prototype and 1/4/8 MiB combined cases; not a production limit |
| Finite sample pre-allocation budget | `BLOCKED`; current parser has none; over-budget parser refusal not implemented/tested |
| Probe JSON memory | `MEASURED` at up to 4,096 rows / 289,719 B fixture; larger candidate sizes not exercised |
| Combined peak memory | `MEASURED` only for stated small synthetic configurations; full application operation is `NOT_OBSERVED` |
| macOS descriptor behavior | `MEASURED` for deterministic prototype cases; not production certification or full concurrent race test |
| Linux / Windows | `NOT_OBSERVED` |
| Source-read inventory | `VERIFIED` for enumerated direct S5/E01/snapshot/review/consumer sites; broad transitive application-wide closure remains `INCOMPLETE` |
| Frozen parser caller inventory | `INCOMPLETE`; listed direct callers require ownership review and focused compatibility tests |
| E01 refusal compatibility | `PENDING`; public bool predicate retained by contract, but no new byte-view route tested |
| V1/V2/V3 acceptance specs | `COMPLETE` as proposed synthetic predicates; not executed |
| Consumer acceptance specs | `COMPLETE` for named boundaries; not executed |
| Production limits/platforms | `PENDING_EVIDENCE` |

Candidate values 256 MiB source, 250,000 timing samples, 16 MiB each probe/refinement JSON, 8 MiB ReviewBundle JSON, 4,096 probe rows, JSON depth 64 and 512 MiB process peak are **not approved maxima/defaults**. Combined candidate maxima were not allocated. Under a mutable-to-immutable freeze, source-sized copies coexist before parser/JSON overhead, so 256 MiB plus another 256 MiB already consumes 512 MiB nominally; no evidence supports that joint budget.

## 9. Remaining blockers and ownership

**Exact remaining prerequisites before an executable S5 TDD plan:** complete transitive read/caller/refusal closure; define and test a finite sample preflight/refusal mapping under the adopted narrow D2 exception; run V1/V2/V3 and every consumer acceptance suite; validate descriptor policy on each platform intended for support; and measure combined peak resource use with real snapshot/E01 helpers and justified safe caps.

Frozen/shared surfaces needing exact implementation scope remain:

- `src/gate3/container.py`: `_parse_stts`, `_parse_ctts`, `parse_iso_bmff_timing_bytes` and direct sample-budget plumbing under the already-adopted D2 exception in principle; still no code-write authorization or production ceiling.
- `src/gate3/refinement.py`: internal E01 byte-view path must preserve public `is_binding_eligible`; no code-write authorization.
- `src/vip_fvs/source_snapshot.py`: adapt or reuse bounded reads only after proving its verification and locator semantics; no universal reader guarantee inferred from the current helper.
- `src/vip_fvs/review_bundle.py`, `stream_identity_gate.py`, `human_decision.py`, `local_preview.py`, `real_plan.py`, and `refinement_adapter.py`: fresh S5 coverage and operation boundaries require a precise separate source/test scope.
- Corresponding narrow synthetic tests require separate implementation authorization. Schemas, receipts, sealed records, Atlas/WBS, source media and production tools stay out of scope.

## 10. Independent adversarial assessment

1. **Preflight placement:** parser count checking must happen before expansion, not after `len(out)` or PTS construction.
2. **Snapshot reader:** it preallocates based on initial `fstat` size and reads exactly that initial size. The helper alone does not prove no growth, pathname stability, parent-component safety, or digest of the exact returned view; callers perform separate verify/read operations.
3. **Metadata checks:** prototype before/after `stat` checks catch deterministic changes here, not every adversarial write/restore race. Stronger immutability requires trusted private immutable snapshot storage or filesystem snapshot assumptions.
4. **Digest view:** a digest must bind the exact immutable object consumed. Returning a path after hashing and reopening later is insufficient for D1.
5. **Historical authority:** external snapshot unavailability must not be treated as schema corruption, but tampered canonical/digest data still must refuse; keep these phases separate.
6. **Consumers:** current source inspection found S5 in `refinement_adapter` bind-time only; no S5 call in ReviewBundle/HumanDecision/preview/real-plan consumer paths. Do not claim consumer enforcement exists.
7. **Temporal authority:** S5 must remain structural identity only. The E01 parser remains source-native authority; `PRODUCER_SEALED` is not independent probe-source proof and `demuxer_build_state` remains `NOT_OBSERVED`.
8. **Native reopen:** a passing check on an admitted buffer cannot bind later path-based renderer reads. That remains a separate future identity boundary.

## 11. Reproduction appendix

Run from repository root with CPython 3.14.9, `PYTHONPATH=src`. All fixtures are generated synthetic bytes. The scripts below are the complete temporary diagnostic entrypoints used. Save each code block to a temporary `.py` file, then run the corresponding command shown here; do not put them in repository source or test paths.

```sh
PYTHONPATH=src python3 /tmp/measure_parser.py
PYTHONPATH=src python3 /tmp/measure_probe.py
python3 /tmp/admission_matrix.py
PYTHONPATH=src python3 /tmp/combined_memory.py
```

The parser script uses `build_mp4` with 1/1,000/10,000/20,000 samples, with and without `ctts`; each case is a 5-second child process, three timings. The probe script uses 1/100/1,000/4,096 rows, separate child processes, three timings. The descriptor script's fixed limits are 65,536 bytes and 4,096-byte chunks. The combined script uses 1/4/8 MiB temporary synthetic sources, 2,000 video samples, same immutable buffer for E01 parser and S2 pure predicate, and 8-second subprocesses. No result is generated from authentic media.

### Parser measurement source

```python
import json, os, platform, resource, statistics, subprocess, sys, time, tracemalloc
from gate3.fixturegen import build_mp4
from gate3.container import parse_iso_bmff_timing_bytes

CASES = [(1, False), (1000, False), (10000, False), (20000, False),
         (1000, True), (10000, True), (20000, True)]

def child(n, ctts):
    kwargs = dict(media_timescale=1000, sample_deltas=(40,) * n)
    if ctts: kwargs['ctts_offsets'] = (0,) * n
    blob = build_mp4(**kwargs)
    tracemalloc.start()
    samples=[]
    for _ in range(3):
        t=time.perf_counter(); result=parse_iso_bmff_timing_bytes(blob); samples.append((time.perf_counter()-t)*1000)
    cur, peak=tracemalloc.get_traced_memory()
    print(json.dumps({'samples':n,'ctts':ctts,'source_bytes':len(blob),'rows':result['nb_frames'],
      'wall_ms_3':samples,'median_ms':statistics.median(samples),'tracemalloc_peak':peak,
      'ru_maxrss_platform_units':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
      'python':sys.version.split()[0],'platform':platform.platform()}))

if __name__ == '__main__':
    if len(sys.argv)>1: child(int(sys.argv[1]),sys.argv[2]=='1')
    else:
        for n,c in CASES:
            p=subprocess.run([sys.executable,__file__,str(n),'1' if c else '0'],capture_output=True,text=True,timeout=5,env={**os.environ,'PYTHONPATH':'src'})
            if p.returncode: print(json.dumps({'samples':n,'ctts':c,'error':p.stderr[-500:],'returncode':p.returncode}))
            else: print(p.stdout.strip())
```

### Probe measurement source

```python
import json, os, platform, resource, statistics, subprocess, sys, time, tracemalloc
import importlib.util
spec=importlib.util.spec_from_file_location("stream_gate", "src/vip_fvs/stream_identity_gate.py")
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
_parse_probe_streams=mod._parse_probe_streams

def one(n):
    payload={'streams':[{'index':i,'id':f'0x{i:08x}','codec_type':'video' if i==0 else 'audio','tags':{'x':'y'}} for i in range(n)]}
    raw=json.dumps(payload,separators=(',',':')).encode()
    tracemalloc.start(); times=[]
    for _ in range(3):
        t=time.perf_counter(); out=_parse_probe_streams(raw,'0'*64,'synthetic','1'*64); times.append((time.perf_counter()-t)*1000)
    _,peak=tracemalloc.get_traced_memory()
    return {'rows':n,'json_bytes':len(raw),'wall_ms':times,'median_ms':statistics.median(times),'tracemalloc_peak':peak,'ru_maxrss':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'python':sys.version.split()[0],'platform':platform.platform(),'parsed_rows':len(out)}
if __name__=='__main__':
  for n in (1,100,1000,4096):
    p=subprocess.run([sys.executable,__file__,str(n)],capture_output=True,text=True,timeout=5,env={**os.environ,'PYTHONPATH':'src'}) if False else None
    # child-per-case for independent RSS high-water
    cmd=[sys.executable,'-c',f"import sys;sys.path.insert(0,'src');from runpy import run_path; d=run_path('{__file__}');print(d['one']({n}))"]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=5)
    print(p.stdout.strip() if p.returncode==0 else p.stderr[-500:])
```

### Descriptor admission prototype source

```python
import hashlib, json, os, stat, tempfile
from pathlib import Path
LIMIT=65536; CHUNK=4096; LAST={}
class Refuse(Exception): pass

def admit(root, rel, expected, hook=None, nofollow=True):
    global LAST
    reads=0; nread=0; allocated=0; returned=False; LAST={'reads':0,'bytes_read':0,'allocation_proxy':0,'returned':False}
    if not nofollow or not hasattr(os,'O_NOFOLLOW') or not os.O_NOFOLLOW:
        raise Refuse('NO_NOFOLLOW_CAPABILITY')
    rootfd=os.open(root, os.O_RDONLY | getattr(os,'O_DIRECTORY',0))
    cur=rootfd; opened=[]
    try:
        parts=Path(rel).parts
        for part in parts[:-1]:
            nxt=os.open(part, os.O_RDONLY | getattr(os,'O_DIRECTORY',0) | os.O_NOFOLLOW, dir_fd=cur)
            if cur!=rootfd: os.close(cur)
            cur=nxt; opened.append(nxt)
        parentfd=cur
        fd=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parentfd)
        try:
            before=os.fstat(fd)
            if not stat.S_ISREG(before.st_mode): raise Refuse('NOT_REGULAR')
            if before.st_size>LIMIT: raise Refuse('OVERSIZED_PRE_READ')
            buf=bytearray(); allocated=len(buf)
            while True:
                request=min(CHUNK,LIMIT-len(buf)+1)
                chunk=os.read(fd,request); reads+=1; nread+=len(chunk); LAST.update(reads=reads,bytes_read=nread)
                if hook and reads==1: hook(root,rel,fd)
                if not chunk: break
                if len(buf)+len(chunk)>LIMIT: raise Refuse('GROWTH_LIMIT')
                buf.extend(chunk); allocated=max(allocated,len(buf)); LAST['allocation_proxy']=allocated
            after=os.fstat(fd)
            try:
                now=os.stat(parts[-1],dir_fd=parentfd,follow_symlinks=False)
                if (now.st_dev,now.st_ino)!=(after.st_dev,after.st_ino): raise Refuse('PATH_REPLACED')
            except FileNotFoundError: raise Refuse('PATH_DISAPPEARED')
            if (before.st_dev,before.st_ino)!=(after.st_dev,after.st_ino): raise Refuse('FD_IDENTITY_CHANGED')
            if before.st_size!=after.st_size or before.st_mtime_ns!=after.st_mtime_ns or before.st_ctime_ns!=after.st_ctime_ns:
                raise Refuse('MUTATED_DURING_READ')
            data=bytes(buf); allocated=max(allocated,len(buf)+len(data)); LAST['allocation_proxy']=allocated
            if hashlib.sha256(data).hexdigest()!=expected: raise Refuse('DIGEST_MISMATCH')
            returned=True; return {'state':'ADMIT','data':data,'reads':reads,'bytes_read':nread,'allocation_proxy':allocated,'returned':returned,'fd_inode':after.st_ino}
        finally: os.close(fd)
    finally:
        for fd0 in opened:
            try: os.close(fd0)
            except OSError: pass
        os.close(rootfd)

def run_case(name, setup, hook=None, nofollow=True, bad_digest=False):
  with tempfile.TemporaryDirectory(prefix='vip-s5-') as td:
    root=Path(td); setup(root)
    p=root/'f'
    try:
      expected=hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() and not p.is_symlink() else '0'*64
    except OSError: expected='0'*64
    if bad_digest: expected='0'*64
    try:
      res=admit(root,'f',expected,hook=hook,nofollow=nofollow)
      result={'outcome':res['state'],'bytes_read':res['bytes_read'],'read_calls':res['reads'],'allocation_proxy':res['allocation_proxy'],'returned':True}
    except Exception as e:
      result={'outcome':'REFUSE','reason':str(e),'bytes_read':LAST.get('bytes_read',0),'read_calls':LAST.get('reads',0),'allocation_proxy':LAST.get('allocation_proxy',0),'returned':LAST.get('returned',False)}
    print(json.dumps({'case':name,**result}))

def regular(root): (root/'f').write_bytes(b'A'*1024)
def oversized(root): (root/'f').write_bytes(b'A'*(LIMIT+1))
def final_symlink(root): (root/'target').write_bytes(b'x'); (root/'f').symlink_to(root/'target')
def parent_symlink(root):
  (root/'d').mkdir(); (root/'d'/'f').write_bytes(b'x'); (root/'p').symlink_to(root/'d',target_is_directory=True)
  # run separately special relative path
  (root/'f').write_bytes(b'x')
def fifo(root): os.mkfifo(root/'f')
def missing(root): pass
def truncate(root,rel,fd):
  with open(root/rel,'r+b') as f:f.truncate(100)
def grow(root,rel,fd):
  with open(root/rel,'ab') as f:f.write(b'G'*100)
def replace(root,rel,fd):
  (root/'new').write_bytes(b'new'); os.replace(root/'new',root/'f')
def mutate(root,rel,fd):
  with open(root/rel,'r+b') as f:f.seek(0);f.write(b'Z')
def grow_large(root,rel,fd):
  with open(root/rel,'ab') as f:f.write(b'G'*200)

if __name__=='__main__':
  run_case('valid',regular); run_case('initial_oversize',oversized); run_case('final_symlink',final_symlink); run_case('fifo',fifo); run_case('missing',missing)
  def parent_case(root): parent_symlink(root)
  # parent-component test via direct API path p/f
  with tempfile.TemporaryDirectory(prefix='vip-s5-') as td:
    root=Path(td);parent_case(root)
    try: admit(root,'p/f',hashlib.sha256(b'x').hexdigest()); print(json.dumps({'case':'parent_symlink','outcome':'ADMIT','returned':True}))
    except Exception as e: print(json.dumps({'case':'parent_symlink','outcome':'REFUSE','reason':str(e),'returned':False}))
  run_case('truncate_after_first_read',regular,truncate)
  run_case('grow_after_first_read',regular,grow)
  run_case('replace_path_after_open',regular,replace)
  run_case('inplace_mutation_after_first_read',regular,mutate)
  run_case('digest_mismatch',regular,bad_digest=True)
  def near_limit(root): (root/'f').write_bytes(b'A'*(LIMIT-100))
  run_case('growth_over_limit',near_limit,lambda root,rel,fd: grow_large(root,rel,fd))
  run_case('simulated_no_nofollow',regular,nofollow=False)
```

### Combined-memory source

```python
import hashlib,json,os,platform,resource,statistics,subprocess,sys,time,tracemalloc,tempfile
from pathlib import Path
from gate3.container import parse_iso_bmff_timing_bytes
from gate3.fixturegen import build_multi_trak_mp4
from gate3.stream_identity import require_stream_identity

def once(source_mb):
    src_size=source_mb*1024*1024
    fixture=build_multi_trak_mp4(media_timescale=1000,traks=[
      {'media_timescale':48000,'sample_deltas':(1024,)*100,'handler':b'soun'},
      {'media_timescale':1000,'sample_deltas':(40,)*2000,'handler':b'vide','ctts_offsets':(0,)*2000}])
    if len(fixture)>src_size: raise RuntimeError('fixture exceeds source target')
    raw=fixture+b'\0'*(src_size-len(fixture))
    expected=hashlib.sha256(raw).hexdigest()
    probe_obj={'streams':[{'index':0,'id':'0x1','codec_type':'audio'},{'index':1,'id':'0x2','codec_type':'video'}]}
    probe_json=json.dumps(probe_obj,separators=(',',':')).encode()
    refinement=json.dumps({'evidence_digest':'a'*64,'payload':'r'*16000}).encode()
    bundle=json.dumps({'record_digest':'b'*64,'payload':'b'*16000}).encode()
    manifest=json.dumps({'snapshot_sha256':expected,'manifest_sha256':'c'*64,'metadata':'m'*4096}).encode()
    with tempfile.TemporaryDirectory(prefix='vip-s5-combined-') as td:
      p=Path(td)/'src.synthetic';p.write_bytes(raw)
      tracemalloc.start(); start=time.perf_counter()
      fd=os.open(p,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)); st=os.fstat(fd)
      if st.st_size>src_size:raise RuntimeError('preflight')
      mutable=bytearray()
      while True:
        b=os.read(fd,min(1024*1024,src_size-len(mutable)+1))
        if not b:break
        if len(mutable)+len(b)>src_size:raise RuntimeError('growth')
        mutable.extend(b)
      os.close(fd)
      immutable=bytes(mutable)
      digest=hashlib.sha256(immutable).hexdigest()
      if digest!=expected: raise RuntimeError('digest')
      facts=parse_iso_bmff_timing_bytes(immutable,selected_stream_index=1)
      probe=json.loads(probe_json)
      identity=require_stream_identity(container_bytes=immutable,container_sha256=digest,
        probe_streams=probe['streams'],probe_digest=hashlib.sha256(probe_json).hexdigest(),
        probe_provenance='synthetic://probe',selected_stream_index=1)
      ref_obj=json.loads(refinement);bundle_obj=json.loads(bundle);manifest_obj=json.loads(manifest)
      elapsed=time.perf_counter()-start; _,peak=tracemalloc.get_traced_memory()
      rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
      print(json.dumps({'source_mib':source_mb,'source_bytes':len(immutable),'samples':facts['nb_frames'],
       'probe_json_bytes':len(probe_json),'refinement_json_bytes':len(refinement),'bundle_json_bytes':len(bundle),
       'manifest_json_bytes':len(manifest),'sha256_ok':digest==expected,'identity_state':identity.state,
       'tracemalloc_peak_operation_bytes':peak,'ru_maxrss_platform_units':rss,'elapsed_s':elapsed,
       'python':sys.version.split()[0],'platform':platform.platform()}))
if __name__=='__main__':
 for mb in (1,4,8):
  cmd=[sys.executable,'-c',f"import sys;sys.path.insert(0,'src');from runpy import run_path;run_path('{__file__}')['once']({mb})"]
  try:
   p=subprocess.run(cmd,capture_output=True,text=True,timeout=8)
   print(p.stdout.strip() if p.returncode==0 else json.dumps({'source_mib':mb,'returncode':p.returncode,'stderr':p.stderr[-600:]}))
  except subprocess.TimeoutExpired: print(json.dumps({'source_mib':mb,'status':'TIMEOUT_8S'}))
```

---

**Final disposition:** diagnostic evidence has closed several previously missing synthetic observations, but does not close all source-read/refusal paths or establish combined application peak memory, parser budget behavior, or supported-platform guarantees. `BLOCKED_PENDING_SYNTHETIC_EVIDENCE`; no implementation authorization is implied.

## Follow-up — 2026-10-29 actual-helper synthetic closure

### Scope and verification

This addendum preserves the preceding evidence and records one additional synthetic execution against the current checkout. The execution did not change repository source or tests and used only a generated 506-byte ISO-BMFF fixture in a temporary directory. No media tool, provider, protected media or authentic media was used.

At the start of this follow-up, the clean worktree was on `codex/a7-s5-synthetic-readiness-evidence`; `HEAD` and `origin/codex/a7-s5-synthetic-readiness-evidence` were both `8f38519e507779f93b4bffc896aec7fd5af9238a`. A fresh `git fetch --prune origin` observed `origin/main=bc032924d7129f3a7b96a9db17942d007757b00f`; PR #255 remained OPEN and Draft, based on `main`, at the expected HEAD. No unexpected branch advancement was observed.

Environment observed: CPython 3.14.9, macOS 27.0.1, arm64. `pytest`, `persistent_local_index` and `jsonschema` were not importable. No dependency was installed. Consequently the repository pytest suite and consumer test suites were **NOT_EXECUTED**. The direct-module experiment below imported the exact `vip_fvs.source_snapshot` and `vip_fvs.review_bundle` modules under a temporary namespace package because normal `vip_fvs` package initialization imports the unavailable optional `persistent_local_index` through `coordinator`. This exercised the named target modules, but did not exercise package-level initialization or prove full application-path equivalence. No claim of test-suite success is made.

The temporary experiment entrypoint was `/tmp/vip_s5_final_closure_20261029.py` (SHA-256 `991a0b9a7e2fdf141bf2f3377e9fdb91265e75524531f0ddf4ba145dc50906e6`). It ran as `python3 /tmp/vip_s5_final_closure_20261029.py`; the captured JSON summary was `/tmp/vip_s5_final_closure_20261029.json` (SHA-256 `6937d5361a2590409f994ec77e082a5e43224065abe628f89eeb88d138ab4e91`). These temporary files are execution provenance, not durable repository fixtures. The diagnostic source hashes and fixture/method description are recorded here; the experiment is not represented as an independently rerun baseline suite.

### Actual-helper observations

The diagnostic used `gate3.fixturegen.build_mp4`, `gate3.container.parse_iso_bmff_timing`, `gate3.refinement.refine`, the authoritative `gate3.refinement.is_binding_eligible`, `SourceSnapshotStore.capture/verify`, `verify_snapshot_evidence`, `_read_snapshot_bytes`, `parse_iso_bmff_timing_bytes`, and actual `ReviewBundle.create/save_review_bundle/load_review_bundle` paths. It also generated a persisted measurement artifact from the same synthetic source. Read instrumentation wrapped `Path.read_bytes`, `Path.read_text` and `os.read` only within the temporary process.

Observed in this one small run (**MEASURED**, n=1; synthetic-only):

- Named-byte E01: `is_binding_eligible=True`.
- Persisted-measurement E01: `is_binding_eligible=True`.
- V2 ReviewBundle save/load with available E01: loaded with `current_e01_validated=True`.
- Snapshot capture, store verification and evidence-projection verification: `PASS`; byte-oriented snapshot timing parse returned a digest equal to the snapshot digest.
- V3 ReviewBundle with available snapshot dependencies: loaded with `current_e01_validated=True`.
- V3 load after deleting the snapshot source: raised `SourceSnapshotError:SNAPSHOT_PATH_OPEN_FAILED`. Thus the adopted intended “structurally valid historical record loads unverified when external dependency is unavailable” behavior is **NOT_IMPLEMENTED** in this observed path.
- Synthetic V1 record with unavailable E01 artifact: loaded with `current_e01_validated=False`.
- Total instrumented operation: 64 read events, `tracemalloc` peak 1,177,175 bytes and wall time 13.54 ms. These are Python allocation and elapsed-time observations for this fixture only. **Process RSS was NOT_OBSERVED**. The number of repeated reads is a diagnostic observation, not a performance benchmark.
- Source-path byte totals included 5,566 bytes across 11 `Path.read_bytes` calls for the 506-byte original source; 2,024 bytes through four reads of the snapshot file; and descriptor-read totals of 4,048 bytes for the snapshot source and 8,540 bytes for its manifest. The named E01 artifact was read as text three times (6,909 encoded bytes); persisted measurement JSON twice (1,342 bytes); V3 E01 JSON three times (9,447 bytes); V2 bundle once (3,390 bytes); and V3 bundle twice (8,382 bytes, including the load attempted after snapshot removal). These counts show repeated independent source and artifact reads; they do not establish a single shared admission.

### Read, caller and refusal map update

Static source inspection at this base confirms the following reachable or shared paths. Line references are for the inspected `bc032924d7129f3a7b96a9db17942d007757b00f` tree and should be refreshed before implementation.

| Surface | Current path/read and behavior | Bounded/digest/path facts | S5 implication and status |
|---|---|---|---|
| `gate3.container` | `_resolved_byte_source_path` 33–59 reads candidate source bytes; `parse_iso_bmff_timing` 202–204 uses unbounded `Path.read_bytes`; `verified_measurement_artifact` 205–275 resolves and remeasures; `_parse_stts` 91–95 and `_parse_ctts` 96–123 expand sample arrays. | Source reads are unbounded; resolver validates digest/path but later parser reopens; no pre-expansion sample budget. | Binding routes need bounded shared bytes and preflight sample limits. Parser callers are shared/frozen and require the adopted narrow D2 exception plus exact caller/refusal scope. **VERIFIED by source inspection.** |
| `gate3.refinement` | `_resolve_byte_authority` 56–90; `_remeasured_facts` 345–375; `_byte_authority_covers` 377–410; public `is_binding_eligible` 461 onward. | Named path parses source by path; persisted artifact path reads JSON and calls `verified_measurement_artifact`; source can be reopened by `_resolved_byte_source_path`; optional snapshot verification reopens snapshot/manifest. | Any internal byte-oriented route must retain every current E01 predicate and evidence digest/locator rule; public boolean behavior stays unchanged. Multiple reads remain. **VERIFIED by source inspection; complete transitive runtime closure NOT_OBSERVED.** |
| `vip_fvs.source_snapshot` | `_open_regular_nofollow` 300–310; `_digest_fd` 313–325; `_read_snapshot_bytes` 328–357; snapshot temporal binding parses bytes at 740–752 and 848–860; `verify_snapshot_evidence` 1056–1132. | Descriptor reads are chunked and capped where the caller supplies a limit. `O_NOFOLLOW` defaults to zero when unavailable. Capture/verify/read/parse can be separate operations and repeat bytes. | It is not automatically equivalent to the future shared admission; capability and platform semantics need an explicit contract. **Partly exercised by the small helper run; race guarantees NOT_OBSERVED.** |
| `vip_fvs.review_bundle` | V3 `_validate_payload` calls `verify_snapshot_evidence` 144–151 before the rest of payload validation; `_resolve_artifact_identity` reads artifact at 322–355 and invokes authoritative `is_binding_eligible`; `load_review_bundle` reads bundle at 478–494. | Bundle/artifact reads are unbounded. V3 dependency check precedes external E01 revalidation. No S5 call exists here. | Current V3 unavailable snapshot rejects; required future unverified-load behavior needs a narrow compatibility change that still rejects malformed/tampered records. Actual V1/V2/V3 subset observed above; corrupt-record cases NOT_EXECUTED. |
| `vip_fvs.stream_identity_gate` | Source `Path.read_bytes` 77–90; multi-track probe read/JSON parse 133–167; `require_bound_stream_identity` 170–204. | Unbounded reads; digest is checked on bytes read; single-track branch can avoid probe. | No use at ReviewBundle or downstream consumers is present in the inspected tree. Probe and source must be within bounded admission in future implementation. |
| `vip_fvs.refinement_adapter` | `parse_iso_bmff_timing` 187; `require_bound_stream_identity` 213; `is_binding_eligible` 280. | Current S4 bind path independently parses source for E01 and S5 identity. | Existing bind-time enforcement is present; do not add another timing parse. **VERIFIED by source inspection, not dynamically executed here.** |
| Consumers | `human_decision.py` gates `current_e01_validated` at 137 and 287; `real_plan.py` calls E01 predicate at 268 and 417 and has single/multi/lineage paths around 284, 477, 580, 595; `local_preview.py` has E01 admission at 573 and several source/evidence reads (187, 651, 672, 783, 911, 944, 1020–1023). | Consumer-specific source and artifact reads/revalidation remain independent; local preview has native runner paths not invoked. | Fresh operation-scoped S5 enforcement is **NOT_IMPLEMENTED** at these ReviewBundle consumers in this tree. Dynamic HumanDecision/plan/preview characterization was **NOT_EXECUTED** due unavailable pytest/dependencies and is not inferred from static inspection. |

Known direct timing-parser caller search also found `gate3.verify:35`, `gate3.discriminating:12,15`, `gate3.functional_prototype:140`, `gate3.qc:17`, `vip_fvs.coordinator:401`, `vip_fvs.refinement_adapter:187`, `vip_fvs.source_snapshot:746,854`, plus `gate3.refinement:68,355` and `gate3.container:204,268`. Direct `is_binding_eligible` references include `gate3.evidence:91`, `gate3.plan:73`, `gate3.functional_prototype:344,564`, `vip_fvs.refinement_adapter:280`, `vip_fvs.review_bundle:342`, and `vip_fvs.real_plan:268,417`. This is a targeted `rg` inventory, not proof that every dynamically loaded/indirect caller has been found; transitive closure remains **INCOMPLETE**.

Existing E01 refusal details include `_remeasured_facts` reason codes such as `NAMED_BYTES_UNMEASURABLE`, `PERSISTED_MEASUREMENT_ARTIFACT_UNREADABLE` and unresolved artifact reasons; `is_binding_eligible` collapses ineligible outcomes to `False`. Snapshot failures use `SourceSnapshotError` categories for path/quota/digest failures. S5 has typed refusal results in its own gate. A new sample-budget overflow reason and its mapping into parser exceptions, E01 `False`, ReviewBundle refusal, and consumer refusal are **NOT_DEFINED** and require an exact contract mapping before implementation. No refusal behavior was changed by this diagnostic.

### Exact byte-cap interpretation

The prior prototype's 65,537-byte read against a 65,536-byte cap can detect a one-byte overrun but is not a literal “read no more than the admitted cap” implementation. A cap-compliant candidate is: open and validate the descriptor; reject `fstat` size greater than the cap before allocation/read; allocate or grow only up to the admitted initial size; read exactly that size in bounded chunks; refuse on early EOF; post-read `fstat` the same descriptor and compare relevant identity/size/change metadata; compare the final path entry relative to its held parent descriptor where the platform supports that policy; compute SHA-256 on the exact immutable buffer to be returned; and return no buffer after any failure. This does not read N+1 bytes. Growth or mutation that is visible through the post-read metadata fails closed; metadata checks cannot prove absence of a hostile same-identity writer that mutates and restores metadata, nor can they bind a later renderer reopening a pathname to this admitted buffer. Such residuals require stronger filesystem immutability/snapshot assumptions. This is a **PROPOSED** interpretation, not implemented or platform-certified behavior.

### Parser budget proposal and caller compatibility

Current parser signatures are `parse_iso_bmff_timing_bytes(raw, *, selected_stream_index=None)`, `parse_iso_bmff_timing(path, *, selected_stream_index=None)`, `_parse_stts(raw, a)` and `_parse_ctts(raw, box, sample_count)`. Current `_parse_stts` expands each run before a total bound; `_parse_ctts` constructs expanded offsets before validating final coverage. The adopted D2 principle requires counting all timing-bearing `stts` runs across the source before per-sample allocation, using overflow-safe accumulation (`count > limit - total`), then validating `ctts` coverage against the corresponding already-counted sample total without counting the same samples twice. Over-limit, inconsistent and malformed data must refuse before expansion. Accepted input results must remain identical in PTS/timebase, ordering and result shape.

A finite internal budget argument must reach the shared parser and every binding/E01 path without an unlimited binding fallback. The generic parser's direct callers listed above need compatibility review; public result shapes and existing refusals stay stable. A proposed budget-exceeded internal refusal must map to existing E01 `False`/ReviewBundle fail-closed behavior without upgrading evidence. Exact parameter name/default, production sample ceiling and exception mapping remain **PENDING CONTRACT/CALLER DESIGN**. `250,000` samples is a synthetic candidate only, not an adopted production or API default. No parser budget test was executed in this follow-up.

### Baseline test and readiness status

Focused pytest tests for ReviewBundle V1/V2/V3, malformed/tampered records, E01 refusal, HumanDecision create/resume, real-plan single/multi/lineage and non-native preview admission were **NOT_EXECUTED** because `pytest` and the optional package dependency were unavailable. This is an environment blocker, not behavioral RED. The actual-helper synthetic observations above characterize only the paths explicitly run. HumanDecision, real-plan and local-preview runtime outcomes remain **NOT_OBSERVED**. Future assertions for adopted unverified V3 loading, consumer-scoped fresh S5 checks, sample preflight and no extra timing/native invocation are acceptance criteria, not current behavior.

The readiness verdict remains **`BLOCKED_PENDING_SYNTHETIC_EVIDENCE`**. The bounded actual-helper run adds evidence for named and persisted E01, snapshot helpers, and V1/V2/V3 subsets. Remaining blockers include executable focused regression tests, transitive read/caller/refusal closure, current consumer runtime characterization, sample-budget refusal mapping and tests, combined application memory/RSS under an enforceable ceiling, and supported-platform path/race evidence. `PRODUCTION_RESOURCE_BUDGET = PENDING_EVIDENCE`; no production limits or OS support are inferred from this fixture.
