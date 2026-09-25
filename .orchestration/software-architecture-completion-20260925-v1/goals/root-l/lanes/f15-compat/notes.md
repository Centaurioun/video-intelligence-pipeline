# lane-f15-compat — Root-F Tasks 1–5 compatibility audit against the Root-K substrate

**Lane:** `lane-f15-compat` (READ-ONLY analysis)
**Base SHA (verified):** `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f`
**K code terminal (substrate Root-L binds):** `ba4e0f84d957c048fd77f6b48e32506fd5975b73`
**K public interface digest:** `ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`
**Historical Root-F frontier audited:** `063de4075763193468c20e97bbcbac367aebb326`
**Root-C base Root-F bound:** `6ce41c7a9204eadace99b552af2b384a78a2cafb`

**Headline:** **ZERO load-bearing API incompatibilities.** The entire accepted Root-F Task-1…Task-5 product and
test family — 52 tests — runs GREEN against the current Root-K substrate once **one environment pin** is
updated. 13 of 17 files are `REUSABLE_AS_IS`; 4 need listed edits; none is `OBSOLETE` or `CONFLICTS_WITH_K`.

---

## 0. Provenance correction (read this first)

The task brief calls `063de407` the *accepted* substantive frontier for Tasks 1–5. That is **correct**, but the
durable state files *committed at* `063de407` are stale and say otherwise:

* `.orchestration/.../goal-20260924-gate2-reliability/handoff-deepseek-status-20260925.json` at `063de407`
  records `TASK5_FINAL_DISPOSITION = UNACCEPTED_REVIEWED_NEEDS_FIXES` and `TASKS_ACCEPTED = [1,2,3,4]`.
* That file was written **before** the F-5.1 fix commits `b14c904a` and `063de407`, then carried forward.
* Acceptance is recorded by the **bookkeeping-only successor** `4feffa9c` (*"chore(gate2): accept task 5 and
  record the F-5.1 remediation frontier"*), which is the branch head of
  `execution/execution-portfolio-20260924-v1/gate2-reliability` and touches **only two `.orchestration`
  JSON files**. Its `state.json` records
  `accepted_substantive_frontier_sha = 063de407...`, `completed_lanes = [task1..task5 _accepted]`,
  `task5_review_result.fix_round_2_remediation = {commit: 063de407, spec_compliance: PASS, code_quality: PASS}`.

So the brief is right in substance; anyone reading the in-tree handoff blob at `063de407` alone will
misread it. **F Tasks 6–11 are `NOT_STARTED`** — no `faults.py`, `recovery.py`, `decision.py`, `artifacts.py`,
`verify.py`, no `fault_recovery.json`/`decision.json`/`evidence_bundle.json`, no Task 6–10 test files exist at
`063de407` or anywhere on that branch. F's real scope is exactly the 17 audited files.

---

## 1. Classification of all 17 files

All 17 exist at `063de407`; none exists at `0c76c8fc` (`src/gate2/`, `schemas/gate2/`, `tests/gate2/` are
entirely absent — never merged, not renamed).

| # | Path | Class | One-line reason (grounded in the read source) |
|---|---|---|---|
| 1 | `schemas/gate2/measurement.json` | **REUSABLE_AS_IS** | Valid draft-2020-12 JSON; loaded by `tests/gate2/unit/test_measurement.py:40` via `parents[3]`; Task-3 suite GREEN; zero Root-C coupling. |
| 2 | `schemas/gate2/preregistration.json` | **REUSABLE_WITH_ADAPTATION** | Line 24 pins `"root_c_commit": {"const": "6ce41c7a…"}` — the schema itself rejects Root-L's actual substrate. |
| 3 | `schemas/gate2/workload.json` | **REUSABLE_AS_IS** | Valid JSON, loaded by `test_workload.py:50`; Task-4 GREEN; module imports stdlib + `gate0` + `gate2.contracts` only. |
| 4 | `src/gate2/__init__.py` | **REUSABLE_AS_IS** | One-line docstring; no imports. |
| 5 | `src/gate2/contracts.py` | **REUSABLE_AS_IS** | Depends only on `gate0.canonical_json.canonical_bytes` + `gate0.identity.{digest_bytes,validate_digest}`; Task-1 GREEN. |
| 6 | `src/gate2/measurement.py` | **REUSABLE_AS_IS** | Imports only `gate2.contracts`; no Root-C import; Task-3 11/11 GREEN. |
| 7 | `src/gate2/preregistration.py` | **REUSABLE_WITH_ADAPTATION** | Line 27 `ROOT_C_BASELINE_SHA = "6ce41c7a…"` + lines 103-104 reject any other value; lines 60-63 demand a byte-clean worktree. |
| 8 | `src/gate2/rootc_observe.py` | **REUSABLE_AS_IS** | Every Root-C seam it touches verified present with a compatible signature; Task-5 integration 15/15 GREEN unmodified. |
| 9 | `src/gate2/workload.py` | **REUSABLE_AS_IS** | Deterministic generator; only `gate0.canonical_json`, `gate0.identity`, `gate2.contracts`; Task-4 GREEN. |
| 10 | `tests/gate2/adversarial/test_write_boundary.py` | **REUSABLE_WITH_ADAPTATION** | Passes, but `ALLOWED_WRITE_PREFIXES` (26-31) is hardcoded to Task-5's five paths and line 88 asserts on `Path.cwd()/"index"`. |
| 11 | `tests/gate2/conftest.py` | **REUSABLE_AS_IS** | Its precondition still holds verbatim at `0c76c8fc` (no `pyproject.toml`/`pytest.ini`/`setup.cfg`/`tox.ini`); it is what makes `rootc_fixtures` importable. |
| 12 | `tests/gate2/integration/test_rootc_observe.py` | **REUSABLE_AS_IS** | All 13 nodes (incl. 3 parametrised) pass unmodified against K. |
| 13 | `tests/gate2/rootc_fixtures.py` | **REUSABLE_AS_IS** | Every constructor it calls exists with the same field order / keyword names at `0c76c8fc`; proven by the passing suites. |
| 14 | `tests/gate2/unit/test_contracts.py` | **REUSABLE_AS_IS** | Pure `gate2.contracts` contract test; 7/7 GREEN. |
| 15 | `tests/gate2/unit/test_measurement.py` | **REUSABLE_AS_IS** | Only path assumption is `parents[3]/schemas/gate2/measurement.json`, which holds; 11/11 GREEN. |
| 16 | `tests/gate2/unit/test_preregistration.py` | **REUSABLE_WITH_ADAPTATION** | Line 57 hardcodes `runtime_identity {"python": "3.12.13"}` — the sole cause of all 6 failures on this host. |
| 17 | `tests/gate2/unit/test_workload.py` | **REUSABLE_AS_IS** | Determinism/bounds test + schema load by path; 8/8 GREEN. |

**Counts:** `ALREADY_MAINLINE` 0 · `REUSABLE_AS_IS` **13** · `REUSABLE_WITH_ADAPTATION` **4** ·
`OBSOLETE` 0 · `CONFLICTS_WITH_K` **0** · `NEWLY_REQUIRED` 0 (file granularity).

`NEWLY_REQUIRED` is non-zero at *symbol/plan* granularity: F Tasks 6–11 were never written (12 files), and the
observer never surfaces K's new `MultiSourceResult.excluded_unattributed_hits`.

---

## 2. The decisive empirical result

F's 17 files were extracted read-only from `063de407` into `/tmp/f15/f` (**no write inside the repository**)
and executed against the repository's own `src/` and `experiments/` trees with
`PYTHONDONTWRITEBYTECODE=1 -p no:cacheprovider` so the repo stayed byte-identical.

```
# Unmodified
PYTHONPATH=<repo>/src:<repo>/experiments:/tmp/f15/f/src \
  .venv/bin/python -m pytest /tmp/f15/f/tests/gate2 -q -p no:cacheprovider --rootdir=/tmp/f15/f
   -> 6 failed, 46 passed in 0.52s
        tests/gate2/unit         6 failed, 29 passed
        tests/gate2/integration  15 passed
        tests/gate2/adversarial   2 passed

# With the one environment pin neutralised (platform.python_version() -> "3.12.13")
   -> 52 passed in 0.47s
```

**All 6 failures are the same `ValueError('runtime_identity drift for python')`.** No failure is attributable
to any Root-C or Root-K interface change. This is a clean, decisive isolation.

---

## 3. CRITICAL — every Root-C / VIP-FVS symbol F imports or calls, verified at `0c76c8fc`

F's *complete* external dependency surface (from a full import + dotted-reference sweep of all 17 files) is
12 modules. The prompt's hypothesised symbols are **not** all real F dependencies — flagged below.

### Verified present and compatible

| Symbol | Current signature | Location | F call site / verdict |
|---|---|---|---|
| `storage.read_committed_counts` | `read_committed_counts(conn: sqlite3.Connection) -> tuple[int, int]` | `storage.py:329` | **CONFIRMED** exact name + 2-tuple. F: `rootc_observe.py:331`, imported at `:45`. ✅ |
| `storage.generation_paths` | `generation_paths(generation_root: Path) -> GenerationPaths` | `storage.py:143` | Exists; **F never calls it** (hand-derives the layout). ✅ |
| `storage.connect_db` | `connect_db(paths: GenerationPaths, *, readonly: bool = False) -> sqlite3.Connection` | `storage.py:262` | Exists; **F never calls it** — the observer builds its own `file:…?mode=ro` handle. ✅ |
| `storage.SCHEMA_SQL` | module-level `str` | `storage.py:40` | Exists; **F never references it**. ✅ |
| `storage.WriterLock` | `class WriterLock(lock_path)`; raises `RuntimeError("CONCURRENT_WRITER")` | `storage.py:297` | Referenced only as a *forbidden name* in the boundary oracle. ✅ |
| `storage.append_source_segment` | `(paths, conn, *, source_sha256, source_metadata, samples, normalized_vectors, stream_index=None, source_location_path=None) -> tuple[int,int]` | `storage.py:416` | Additive K keyword; no F call site. ✅ |
| `storage.reconcile_vector_tail` | `(paths, conn, row_width_bytes) -> tuple[int,int]` | `storage.py:347` | Writer; F must never call it — asserted, and it does not. ✅ |
| `indexer.index_inputs` | `(input_path, index_root, spec, image_embedder, *, source_revision_id=None) -> IndexSummary` | `indexer.py:356` | No F direct call site (reached via `run_multi_source`). ✅ |
| `indexer.index_one_source` | `(video, generation, spec, image_embedder, *, source_revision_id=None) -> SourceIndexResult` | `indexer.py:139` | Signature unchanged C→K. ✅ |
| `indexer.SourceIndexResult` | `{path, source_sha256, disposition, row_start, row_end, error}` | `indexer.py:64` | ✅ |
| `indexer.IndexSummary` | `{generation_id, indexed, skipped, reused, failed, results}` | `indexer.py:74` | ✅ |
| `indexer.probe_stream` / `sample_one_pass` / `make_thumbnail` | `probe_stream(video) -> StreamInfo`; `sample_one_pass(video, every_seconds, staging_dir)`; `make_thumbnail(src, dst, …)` | **re-exported into `indexer`'s namespace** at `indexer.py:40-45` (defs `media.py:83,120,179`) | Module-level rebinding is exactly what makes `rootc_fixtures.py:110-112` `monkeypatch.setattr(indexer, …)` work. ✅ |
| `media.StreamInfo` | `{stream_index, codec, width, height, timebase_num, timebase_den, duration_seconds}` | `media.py:43` | F's positional `StreamInfo(0,"synthetic",16,16,1,90000,1.0)` — field order matches. ✅ |
| `media.SampledFrame` | `{pts, pts_time, timebase_num, timebase_den, timestamp_human, image_path}` | `media.py:54` | F's positional construction — field order matches. ✅ |
| `model_space.GenerationSpec` | `{schema_version, generation_id, space, space_id, sampling_policy_id, sampling_policy_version, sampling_interval_seconds, selected_stream_policy}` | `model_space.py:68` | **`model_space.py` is byte-identical C→K (empty diff).** ✅ |
| `model_space.build_generation_spec` | `(space: SemanticSpace, *, sampling_interval_seconds: float = 4.5) -> GenerationSpec` | `model_space.py:168` | F uses both the positional and keyword forms. ✅ |
| `model_space.load_manifest` / `validate_manifest_compatibility` | `(path) -> dict` / `(manifest, live) -> None` | `model_space.py:282` / `:298` | F's tests match `MANIFEST_MISMATCH:generation_id`, `MANIFEST_FIELD_MISSING:space_id`, `MANIFEST_SPACE_NOT_OBJECT` — all verbatim in current source. ✅ |
| `search.open_generation_for_query` | `(index_root: Path, live_spec: GenerationSpec) -> tuple[GenerationPaths, np.ndarray, np.ndarray, Callable[[],None]]` | `search.py:486` | **CONFIRMED 4-tuple**, arity unchanged C→K. F unpacks exactly 4 names at `rootc_observe.py:300-302` and calls `close()` at `:313`. ✅ |
| `search.query_generation` | `(index_root, live_spec, texts, text_embedder, *, top_k: int) -> dict[str, tuple[SearchHit, …]]` | `search.py:638` | `top_k` keyword-only in C *and* K. F: `rootc_observe.py:350-356`, reads `results.get(query_text, ())` at `:370`. ✅ |
| `search.SearchHit` | `{query, rank, score, row_id, source_path, source_sha256, pts, timebase_num, timebase_den, timestamp_human, thumbnail_path, thumbnail_status, source_revision_id=None}` | `search.py:73` | **Every attribute F reads CONFIRMED**, incl. `source_revision_id`, `source_path`, `thumbnail_status`. Dataclass declaration unchanged C→K. ✅ |
| `search.SampleMeta` | `{row_id, source_sha256, source_path, pts, timebase_num, timebase_den, timestamp_human, thumbnail_path, active, thumbnail_status=PRESENT, source_revision_id=None}` | `search.py:58` | **`source_path`, `thumbnail_status`, `source_revision_id` CONFIRMED.** ✅ |
| `coordinator.MultiSourceRequest` | `{sources, query, index_root, invocation_ref, runtime, top_k=5, run_dir=None}` | `coordinator.py:35` | F constructs with exactly these keyword names (`rootc_fixtures.py:148-156`). ✅ |
| `coordinator.run_multi_source` | `(request: MultiSourceRequest) -> MultiSourceResult` | `coordinator.py:126` | ✅ |
| `coordinator.MultiSourceResult` | `{generation_id, space_id, invocation_ref, complete, sources, hits, manifest_path=None, excluded_unattributed_hits=0}` | `coordinator.py:97` | Every attr F reads CONFIRMED. `excluded_unattributed_hits` is **NEW** (`:110`, DELTA-K-1) and unread by F — a coverage gap, not a break. ✅ |
| `coordinator.MultiSourceSourceResult` | `{revision_id, content_id, source_path, source_sha256, inventory_digest, policy_decision_ref, custody_state, selected_stream_index, selection_source, invocation_ref, generation_id, space_id, disposition, error=None}` | `coordinator.py:48` | **`source_sha256` CONFIRMED at `:52`** — all `getattr` targets at `rootc_observe.py:407-448` exist. ✅ |
| `source_adapter.SourceBinding` | `{revision_ref, source_path, source_sha256, inventory, policy_decision_ref, custody_state, inventory_envelope=None}` + `.revision_id` property | `source_adapter.py:26` | F's `hasattr` guards + property read all satisfied. ✅ |
| `source_adapter.order_source_bindings` | `(bindings) -> tuple[SourceBinding, …]` | `source_adapter.py:101` | K extracted the inline policy block into `recheck_source_policy` and calls it at `:141` — **pure extraction, no behaviour change**. Tokens F matches intact: `INVALID_SOURCE_BINDINGS` (:110), `DUPLICATE_SOURCE_REVISION` (:123-124), `SOURCE_DIGEST_MISMATCH` (:135-136). ✅ |
| `source_adapter.recheck_source_policy` | `(binding: SourceBinding) -> None` | `source_adapter.py:65` | NEW (DELTA-K-3); reached indirectly. ✅ |
| `source_adapter.inventory_source` | `(source_path, run_dir, policy, *, occurrence_id=None, revision_id=None, content_id=None, selected_stream_index=0, now="1970-01-01T00:00:00Z") -> SourceBinding` | `source_adapter.py:184` | F calls with `revision_id=` only. ✅ |
| `local_semantic.fake_runtime` | `() -> CheckedLocalSemanticRuntime` | `local_semantic.py:136` | ✅ |
| `retrieval_adapter.fake_text_embedder` | `(texts: Sequence[str]) -> np.ndarray` | `retrieval_adapter.py:124` | F imports it **lazily** inside `_embedder_for` (`rootc_observe.py:251`) — which is precisely why `test_rootc_observe.py:452`'s monkeypatch is observed. ✅ |
| `retrieval_adapter.fake_image_embedder` | `(paths: Sequence[Path]) -> np.ndarray` | `retrieval_adapter.py:98` | Now **content-keyed** (DELTA-K-6) — makes F's fixtures *more* reproducible. ✅ |
| `gate0.canonical_json.canonical_bytes` | `(value: Any) -> bytes` | `canonical_json.py:35` | Used in 3 product files + 4 tests. ✅ |
| `gate0.identity.digest_bytes` | `(value: bytes) -> str` | `identity.py:19` | ✅ |
| `gate0.identity.validate_digest` | `(value: str) -> bool` (raises on malformed) | `identity.py:27` | F relies on the **raising** behaviour. ✅ |
| `gate0.policy.PolicyDecision` | 12 fields, exactly the ones F passes | `policy.py:19` | F's `policy_multisource_a/_b` satisfy `validate_opaque_id`. ✅ |

### The specific questions answered

**(b) The SQLite DB filename — DEFINITIVE.** `GenerationPaths.database = root / "index.sqlite"`
(`storage.py:148`) — **NOT** `index.sqlite3`. Mirror at `search.py:505`.

* F's **implemented code is CORRECT**: `rootc_observe.py:224` and `:290` use `index.sqlite`; tests at
  `test_rootc_observe.py:273, :328, :412` use `index.sqlite`.
* The string `index.sqlite3` appears **only in the F plan document**, at
  `docs/superpowers/plans/2026-09-24-root-c-gate2-reliability-implementation-plan.md:274`. The implementation
  did not follow the plan's illustrative snippet. **No `index.sqlite3` exists anywhere in Root-C or K.**
  A porter who copies the plan snippet literally will open a second, empty database.

**(a) `read_committed_counts`** — exists, exact name, `storage.py:329`, `(conn) -> tuple[int,int]`. ✅
**(c) `open_generation_for_query`** — exists, `search.py:486`, 4-tuple, arity unchanged C→K. ✅

**(d) dataclass attributes** — `SearchHit.source_revision_id` ✅, `.thumbnail_status` ✅, `.source_path` ✅;
`SampleMeta.source_revision_id` ✅; `MultiSourceResult.excluded_unattributed_hits` ✅ (new, unread by F);
`IndexSummary.{indexed,skipped,reused,failed,generation_id,results}` ✅;
`SourceIndexResult.{path,source_sha256,disposition,row_start,row_end,error}` ✅.

---

## 4. K deltas checked against F — **all non-breaking**

Every one of the seven deltas in K's `PRODUCED_CONTRACT_DELTAS` plus the undocumented search/indexer repairs
was read in the actual `6ce41c7a..0c76c8fc` diffs and evaluated against F:

| Delta | Effect on F |
|---|---|
| **K-1** `MultiSourceResult.excluded_unattributed_hits` | Additive key; F never reads it → coverage gap only. |
| **K-2** `samples.source_location_path` + guarded `ALTER TABLE` + `append_source_segment` keyword | Additive; F unaffected, and it **improves** F's `{rev-a, rev-b}` provenance assertion. |
| **K-3** `recheck_source_policy` | Pure extraction from `order_source_bindings`; F's rejection-token assertions intact. |
| **K-4** `SOURCE_REVISION_ALREADY_BOUND_TO_OTHER_CONTENT` | Fires only for a revision rebound to different content at a different path; F's fixtures never build that. |
| **K-5** thumbnail failure → `INDEXED` + `THUMBNAIL_PUBLICATION_FAILED` | **Agrees** with F design §8(6) and the F Task-6 test name `test_thumbnail_failure_preserves_complete_rows_and_reports_missing_thumbnail`. |
| **K-6** content-keyed `fake_image_embedder` | Makes F's fixtures more reproducible — but see risk **R-1**. |
| **K-7** per-source use-time authorization recheck | Additive; F's `PolicyDecision` fixtures are long-lived ALLOW (expiry 2099). |
| Undocumented: `open_generation_for_query` now re-validates `generation_state.generation_id`/`space_id` → `GENERATION_MISMATCH:…` | F **deliberately** excludes those tokens from `_AVAILABILITY_REASONS`, so a genuine mismatch still propagates — pinned by `test_absent_database_does_not_mask_a_genuine_manifest_mismatch`. Compatible *by construction*. |
| Undocumented: `_source_path_projection` / `_revision_projection` now resolve from the row's recorded producing location | F's exact `{rev-a, rev-b}` assertion is preserved because the indexer records `source_location_path`. |
| Undocumented: `query_generation` up-front `INVALID_TOP_K` guard | Additive fail-closed. |

---

## 5. Where an F assumption is **now FALSE**

| # | F location | Current K location | Mismatch | Severity |
|---|---|---|---|---|
| **A1** | plan `…implementation-plan.md:274` | `storage.py:148` | Plan snippet uses `index.sqlite3`; the real database is `index.sqlite`. | **PLAN PROSE ONLY** — F's code and tests are already correct. |
| **A2** | `src/gate2/preregistration.py:27` (+ guard at `:103-104`) | workspace | `ROOT_C_BASELINE_SHA = "6ce41c7a…"` hard-pins the consumed Root-C base; Root-L's substrate is K's `ba4e0f84` / base `0c76c8fc`. Every real preregistration naming the actual substrate is refused. | **LOAD-BEARING** |
| **A3** | `schemas/gate2/preregistration.json:24` | — | `"root_c_commit": {"const": "6ce41c7a…"}` — the schema itself rejects a Root-L preregistration even after A2 is fixed. | **LOAD-BEARING** |
| **A4** | `src/gate2/preregistration.py:61-63` | `git status` at `0c76c8fc` | `resolve_execution_identity()` demands a byte-clean worktree; the L workspace has **119 untracked paths** → raises `ValueError("Root-F execution worktree must be clean and committed")`. F's own tests hide this by monkeypatching (see A6). | **LOAD-BEARING** |
| **A5** | `tests/gate2/unit/test_preregistration.py:57` (and `:110`) | runtime `.venv` | `runtime_identity {"python": "3.12.13"}` vs the L interpreter **CPython 3.14.7** → 6 identical failures. | **ENV PIN** |
| **A6** | `tests/gate2/adversarial/test_write_boundary.py:26-31` + `src/gate2/rootc_observe.py:61-67, :70-79` | F-owned oracle | `ALLOWED_WRITE_PATHS` hardcoded to Task-5's five paths; `FORBIDDEN_WRITE_PREFIXES` contains `"schemas/"`, so **any lane writing `schemas/gate2/**` is rejected by F's own boundary oracle.** | **PORT-SCOPE HAZARD** |
| **A7** | `src/gate2/rootc_observe.py:224, :290` | `storage.py:143` | *Not false today* — recorded as latent coupling: F hand-derives the DB path instead of calling `generation_paths`. A future layout change yields a silent `GENERATION_NOT_PERSISTED` rather than a loud failure. | latent |
| **A8** | `src/gate2/rootc_observe.py:397-450` | `coordinator.py:110` | *Not false today* — coverage gap: F never reads `excluded_unattributed_hits`, so K's withholding accounting is invisible to F's observation surface. | coverage gap |

---

## 6. Missing or renamed

**NONE.** Every one of F's 12 external import targets resolves at `0c76c8fc`, and all 52 tests *collect and
execute*. The failure mode "F test imports a module that no longer exists" does **not** occur.

What is absent is different from renamed:

* `src/gate2/` (entire), `schemas/gate2/` (entire), `tests/gate2/` (entire) — **never merged** into this tree.
* `docs/superpowers/specs/2026-09-24-root-c-gate2-reliability-delta-design.md` and
  `docs/superpowers/plans/2026-09-24-root-c-gate2-reliability-implementation-plan.md` — **both absent at
  `0c76c8fc`**, present only at `063de407`. They must be restored (or replaced by an L-era binding doc)
  before a port is authorized.
* **NEWLY_REQUIRED (F Tasks 6–11, never written):** `schemas/gate2/{fault_recovery,decision,evidence_bundle}.json`;
  `src/gate2/{faults,recovery,decision,artifacts,verify}.py`;
  `tests/gate2/integration/{test_fault_recovery,test_bundle_verifier,test_protocol_end_to_end}.py`;
  `tests/gate2/unit/{test_decision,test_artifacts}.py`.

---

## 7. Exact pytest invocation the F plan used, and path/conftest assumptions

**F plan invocations (verbatim):**

```
# T1
PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_contracts.py
# T2
PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_preregistration.py
PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_contracts.py tests/gate2/unit/test_preregistration.py
# T3
PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_measurement.py
# T4
PYTHONPATH=src python3 -m pytest -q tests/gate2/unit/test_workload.py
# T5  <-- the ONLY entrypoint needing experiments/ on PYTHONPATH
PYTHONPATH=src:experiments python3 -m pytest -q tests/gate2/integration/test_rootc_observe.py tests/gate2/adversarial/test_write_boundary.py
PYTHONPATH=src:experiments python3 -m pytest -q tests/gate2/integration/test_rootc_observe.py tests/gate2/adversarial/test_write_boundary.py tests/vip_fvs/integration/test_multisource_operational_path.py
# T11 acceptance + Root-C regression set
PYTHONPATH=src:experiments python3 -m pytest -q tests/gate2 \
  tests/vip_fvs/integration/test_multisource_operational_path.py \
  experiments/persistent_local_index/tests/test_storage.py \
  experiments/persistent_local_index/tests/test_indexer.py \
  experiments/persistent_local_index/tests/test_source_lifecycle.py \
  experiments/persistent_local_index/tests/test_search.py
```

**Path / conftest assumptions (all still valid at `0c76c8fc`, verified):**

1. **`tests/gate2/conftest.py` is load-bearing.** It does
   `sys.path.insert(0, Path(__file__).resolve().parent)` so the bare `from rootc_fixtures import …` in
   `tests/gate2/integration/test_rootc_observe.py:22` resolves. This is **required** because the tree has
   **no `pyproject.toml`, `pytest.ini`, `setup.cfg`, or `tox.ini`** (verified) and no
   `tests/gate2/__init__.py`, so pytest's default `prepend` import mode adds only each test file's own
   directory. K's explicit `PYTHONPATH=src:experiments` does **not** substitute for this.
2. **`PYTHONPATH=src:experiments`** is mandatory for the Task-5 suites: `persistent_local_index` lives under
   `experiments/`, while `vip_fvs` and `gate0` live under `src/`.
3. The plan says `python3`; this workspace's pytest 8.3.3 lives in `.venv/bin/python` (**3.14.7**). F's Goal
   used a `.venv` with Python **3.12.13**.
4. `tests/gate2/unit/test_measurement.py:40` and `test_workload.py:50` locate schemas via
   `Path(__file__).resolve().parents[3] / "schemas" / "gate2" / "<name>.json"` — so the exact
   `tests/gate2/unit/<file>.py` depth **and** a checked-in `schemas/gate2/` are both required.
5. `src/gate2/preregistration.py:32` sets `_REPOSITORY_ROOT = Path(__file__).resolve().parents[2]` — the
   module must sit exactly two levels under the repo root for `resolve_execution_identity()` to shell out to
   the correct git repo. (Confirmed as a real failure mode: importing the module from a staged copy outside
   the repo made `git -C <staged-root> status` exit 128.)
6. F's Task-11 command names the four Root-C regression **files** individually rather than the
   `experiments/persistent_local_index/tests` directory — which is why it never trips the torch-dependent
   `test_embedding.py` that K records as an inherited deferred gap.

---

## 8. Recommendation per file

| Path | Recommendation |
|---|---|
| `schemas/gate2/measurement.json` | **PORT_AS_IS** |
| `schemas/gate2/workload.json` | **PORT_AS_IS** |
| `src/gate2/__init__.py` | **PORT_AS_IS** |
| `src/gate2/contracts.py` | **PORT_AS_IS** |
| `src/gate2/measurement.py` | **PORT_AS_IS** |
| `src/gate2/rootc_observe.py` | **PORT_AS_IS** |
| `src/gate2/workload.py` | **PORT_AS_IS** |
| `tests/gate2/conftest.py` | **PORT_AS_IS** |
| `tests/gate2/integration/test_rootc_observe.py` | **PORT_AS_IS** |
| `tests/gate2/rootc_fixtures.py` | **PORT_AS_IS** |
| `tests/gate2/unit/test_contracts.py` | **PORT_AS_IS** |
| `tests/gate2/unit/test_measurement.py` | **PORT_AS_IS** |
| `tests/gate2/unit/test_workload.py` | **PORT_AS_IS** |
| `schemas/gate2/preregistration.json` | **PORT_WITH_EDITS** — line 24 `root_c_commit` const → L's substrate (or replace with the existing `gitSha` `$ref` so the pin lives in one place). |
| `src/gate2/preregistration.py` | **PORT_WITH_EDITS** — line 27 `ROOT_C_BASELINE_SHA` → same value; lines 58-75 replace the whole-worktree cleanliness check with a `src/gate2`+`schemas/gate2` path-scoped check (or a caller-supplied commit+digest). |
| `tests/gate2/adversarial/test_write_boundary.py` | **PORT_WITH_EDITS** — re-scope `ALLOWED_WRITE_PREFIXES` (26-31) to the porting lane's owned paths (and note `FORBIDDEN_WRITE_PREFIXES` contains `"schemas/"`); de-CWD line 88's `Path.cwd()/"index"` assertion. |
| `tests/gate2/unit/test_preregistration.py` | **PORT_WITH_EDITS** — line 57 `runtime_identity` python → `3.14.7` (or derive from `platform.python_version()`); consider one test that exercises the real `resolve_execution_identity` instead of only the monkeypatch at 21-26. |

---

## 9. Blockers

| ID | Kind | Statement | Needs owner? |
|---|---|---|---|
| **B1** | Governance / shared verifier | `src/gate2/**` is a **new `src/` path**. Root-H cannot resolve a current write root for these execution branches (`current-write-root=NONE`), so any new `src/` path classifies `UNAUTHORIZED`. K complied by adding zero new `src/` paths. `scripts/verify-workspace.sh` derives its admitted `src/` set from a frozen baseline listing + digests. | **YES** |
| **B2** | F precondition unmet | `resolve_execution_identity()` requires a byte-clean worktree; the L workspace has 119 untracked paths → real sealing raises. | no |
| **B3** | Baseline identity mismatch | F pins the consumed product baseline to Root-C `6ce41c7a` in two places and rejects all others; Root-L's substrate is `ba4e0f84`/`0c76c8fc`. Choosing the L-era value is a **design decision**, not a substitution. | **YES** |
| **B4** | Environment pin | `test_preregistration.py:57` python `3.12.13` vs `3.14.7` → 6/52 tests fail for this reason alone. | no |
| **B5** | Binding documents absent | Both binding F documents are absent at `0c76c8fc` (present only at `063de407`). Restoring them as-is re-binds a superseded substrate. | **YES** |
| **B6** | Inherited test-efficacy gap | No JSON Schema validator installed → `schemas/gate2/*.json` `allOf`/`if-then` conditionals have no oracle (F recorded this itself). | no |
| **B7** | Port-scope hazard | F's boundary oracle rejects `schemas/**` and pins Task-5's five paths; must be re-scoped, never silently widened. | no |

### Risks that are *not* currently false (watch items)

* **R-1:** `test_rootc_observe.py:82` asserts `len(hits) == 2` with `top_k=5` across two sources whose staged
  frame bytes are identical (`rootc_fixtures.py:93`, `b"synthetic frame"`). With K's **content-keyed**
  `fake_image_embedder` both rows now hold the *same* vector and the *same* score, so this passes today only
  because K's tie-break (`-score`, `source_sha256`, exact rational pts, `row_id`) separates them. The test
  originally rested on distinct scores.
* **R-2:** F hand-derives the generation DB path instead of `storage.generation_paths` → silent
  mis-observation if the layout changes.
* **R-3:** K's `_revision_projection` returns `NULL` when a digest has several distinct revisions and no
  recorded producing location. A **legacy C-era** index root (no `samples.source_location_path`) with
  multi-revision aliases would surface `revision_id=None` hits that `coordinator.py:300-315` now **withholds**
  and counts, rather than failing closed. F's fixtures always index fresh, so F's suite never exercises this.

---

## 10. Confidence

**HIGH.** Every F call site was read at `063de407` and matched against the current source at `0c76c8fc`; all
seven K handoff deltas were read in the actual `6ce41c7a..0c76c8fc` diffs (including the empty
`model_space.py` diff); and the entire F suite was executed against the current substrate with a decisive
before/after (**6F/46P → 52P**) isolating the single failure cause.

Residual uncertainty: (i) F's own monkeypatch means the clean-worktree precondition (B2) was verified by
direct source reading + a direct `git status` probe, not by a failing test; (ii) no JSON Schema validator is
installed, so schemas were verified for JSON validity and via their loading tests, not full draft-2020-12
validation; (iii) F's staged copy sat outside the repository, so `_REPOSITORY_ROOT` resolved to the staging
root for `preregistration.py` only — detected and immaterial to every other module.

**Nothing was implemented, ported, committed, or written outside this lane's two authorized output files.**
