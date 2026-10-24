# Gate-1 V2 Representation Source Execution

**Run ID:** `2026-10-25-gate1-v2-representation-execution`
**Instance:** `VIP-GATE1-REPRESENTATION-EXECUTION`
**Goal:** `VIP-20261025-G1-V2-SOURCE-EXECUTION`
**Role:** Gate-1 Implementation Root
**Executor route:** DeepSeek Harness, `deepseek-official/deepseek-flash`, Low reasoning (root and subagents)
**Write class:** source + tests + this Gate-1 execution report only. No model, processor, cache, media,
provider, network, benchmark, MPS, or canonical-main work was performed.

## 1. Identity and base bindings

| Binding | Value | Class |
| --- | --- | --- |
| Canonical `main` / branch base | `fe2e5352a284f0ce39012eb42f062cd3a47681e2` | `MEASURED` |
| Execution branch | `implementation/g1-v2-representation-20261025` | — |
| Execution worktree | `.worktrees/g1-v2-representation-20261025` | — |
| Implementation head | `4815ff0ce` (gaps closed) + `53d2872cd` (review follow-up) | `MEASURED` |
| Report head | recorded in the PR body (docs commit on the same branch) | `MEASURED` |
| V1 preservation anchor | `origin/preservation/vip-v1-post-v2-design-20261009` = `3586eeaa904fc5a2e6a2745078611886f482f3de` | `MEASURED` |
| Backup branch | `origin/backup/OWNER-DO-NOT-MODIFY-main-20261024-17edacbe` = `17edacbe64983ae284f09a8386377200bf538ec3` (untouched) | `MEASURED` |

Canonical `main` matched the expected initial SHA exactly at start and was **not** modified.

## 2. Scope and authority state

- `ADR-0002` remains `ACCEPTED` but "does not authorize that work to begin now". Task 2+ stays behind Gate B;
  the authentic native runtime, model acquisition, MPS execution and the three-arm benchmark are **not**
  authorized by this run.
- The adopted pre-Gate-B exception permits synthetic T2/T3/T4 slices; each slice needs its own exact grant.
  This run performed **only source-only, model-free work** and makes no grant claim.
- `docs/decisions/ADR-0003-development-source-authorization-enforcement-removed.md`: development
  source-authorization enforcement is `DISABLED_BY_OWNER`. The workspace verifier reports it as `DISABLED`;
  no `PASS`/grant/Owner-Witness state is fabricated here.
- `siglip2_native.py` at the base was a **fake-injected synthetic adapter** boundary (injected embedding
  callables only), not an authentic SigLIP2 runtime. Nothing in this run changes that; the new session
  boundary is source-only and deliberately has no authentic loader.

## 3. Verified pre-existing implementation (not reimplemented)

At base `fe2e5352`, the T1-T4-SYN slices were already merged, and the on-disk blob identities match the
ADR-0002 2026-10-19 source-observation map exactly:

| Slice | File | Blob | Status |
| --- | --- | --- | --- |
| T1 | `experiments/persistent_local_index/model_profile.py` | `45a2201e8` | verified present |
| T2 | `experiments/persistent_local_index/storage.py` | `b769889559` | verified present |
| T2 | `experiments/persistent_local_index/indexer.py` | `c2a9b0a0aa` | verified present |
| T3 | `experiments/persistent_local_index/search.py` | `61ba5cb8a4` | verified present |
| T4-SYN | `experiments/persistent_local_index/siglip2_native.py` | `b494379d31` | verified present |
| T5-SYN (partial) | `embedding.py` (`build_fake_profile_runtime`) + CLI synthetic profile selection | — | verified present |

Verified behaviors (no code change needed): closed 3-profile identity contract with deterministic
`SemanticSpace`/`semantic_space_id`; V1 semantic-space digest preservation; profile-derived 768/1152 row
geometry in the write path; generation/manifest compatibility and sibling-space refusal; width-aware query
validation; exact top-k with a deterministic total order built on instants as `Fraction`s (never float
seconds); fake-vector runtime and CLI synthetic profile selection.

A readiness statement that these were absent is **stale** for current `main`; this run did not re-add them.

## 4. Genuine gaps closed in this run

### 4.1 Fail-closed committed geometry on read paths (commit `8bfa4b54e`)

The writer path enforced `committed_bytes == committed_rows * row_width_bytes`, but
`storage.memmap_committed_prefix()` and `search.open_generation_for_query()` only checked byte alignment.
A corrupt commit with a row-aligned byte count that disagreed with the row count could be memmapped as
`committed_rows` rows: committed rows silently became unsearchable, and when
`committed_bytes < committed_rows * width` the memmap read past EOF instead of refusing.

Fix: shared `storage.require_committed_geometry(committed_rows, committed_bytes, row_width_bytes)` raising
`COMMITTED_COUNTS_NEGATIVE:rows=..:bytes=..` (a negative pair can satisfy the product),
`COMMITTED_BYTES_NOT_ROW_ALIGNED:{bytes}:{width}` then
`COMMITTED_ROWS_BYTES_DISAGREE:rows={rows}:bytes={bytes}`, now used by `reconcile_vector_tail()`,
`append_source_segment()`, `memmap_committed_prefix()` and `open_generation_for_query()`.

TDD: the original `tests/test_read_geometry_refusal.py` (5 tests) was RED before the fix (4 failed / 1
passed — the 768 case returned a `(2,768)` memmap for `rows=2, bytes=3072`; the 1152 case failed later with
`VECTOR_FILE_SHORTER_THAN_COMMITTED:4608<9216`) and GREEN after. Valid generations are unaffected; the
writer's error precedence is unchanged. Review follow-up added 3 more tests (negative-count refusal, valid
1152 query read, empty-generation read), for 8 tests total.

### 4.2 Guarded SigLIP2 native session SOURCE boundary (commit `4815ff0ce`)

The plan-named interfaces `open_siglip2_session()`, `Siglip2Session`, `encode_image_paths()` /
`encode_texts()` did not exist anywhere in the repository. They are now implemented as a **source-only,
model-free** boundary:

- `open_siglip2_session(profile, model_root, *, device, loader=None) -> Siglip2Session` validates the
  closed profile, an absolute existing model root, and the profile-pinned device backend; `loader` is
  mandatory and there is no default authentic loader (`SIGLIP2_AUTHENTIC_RUNTIME_UNAVAILABLE`).
- It validates the injected session's interface, non-empty `runtime_identity`, declared profile identity
  (`SIGLIP2_SESSION_PROFILE_MISMATCH`), and refuses any double claiming `authentic=True`
  (`SIGLIP2_AUTHENTIC_HANDOFF_REQUIRES_NATIVE_ACCEPTANCE`).
- Encoded outputs are validated at the profile width (768/1152) with the existing shape/dtype/finite rules.
- `AUTHENTIC_SESSION_REQUIREMENTS` records the eight conditions a genuine runtime must later satisfy
  (asset digests before open, text special-token 49406/49407 discrepancy, preprocessing bound to
  profile size/patch, pooled-layer contract, precision policy, device without silent CPU fallback,
  `local_files_only=True`/`trust_remote_code=False`/`use_safetensors=True`, identity bound before/after).
  None of them is claimed satisfied.
- No torch/transformers import, no cache/network code: module imports are stdlib + numpy + local
  `model_profile`, and tests monkeypatch `Path.open`/`read_bytes`/`read_text` so module code reads no asset.
  An injected `loader`'s own I/O is outside this boundary (documented in §12).

TDD: `tests/test_siglip2_session.py` was RED on the missing module interface, then GREEN; the tightened
profile-declaration check was itself RED first (`DID NOT RAISE`), then GREEN. Review follow-up added 4 tests
(loader not invoked on pre-validation failure, absent `authentic` accepted as non-claim, equal-value profile
copy accepted, wrapper `authentic=False` + width checks), for 26 tests total.

## 5. Verification matrix

Run in the execution worktree with the project interpreter
(`/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`, Python 3.14.9, pytest 8.3.3) and
`PYTHONPATH=src:experiments`.

| # | Command | Result |
| --- | --- | --- |
| E1 | `python -m pytest -q experiments/persistent_local_index/tests` | `310 passed, 10 skipped` (baseline was `276 passed, 10 skipped`; +34) |
| E2 | `python -m pytest -q tests/vip_fvs` | `1019 passed` |
| E3 | `python -m pytest -q tests/gate1` | `211 passed` |
| E4 | `bash scripts/verify-workspace.sh` | exit 0; 4 pre-existing FAILs outside this change (§5.1); secret scan PASS |

### 5.1 Workspace verifier notes

The four FAILs (`local branch is not main`, bootstrap/curation script does not compile, reference-pack
source/map integrity, prototype `.env.local` absent or not ignored) are outside the changed
`experiments/persistent_local_index/` surface and are present at the untouched base/workspace; this run
did not cause or "fix" them. The push-relevant checks PASS: no tracked credential environment file, no
high-confidence secret match in tracked files, private GitHub repository, source-authorization reported
`DISABLED_BY_OWNER`.

### 5.2 Independent review

Two independent read-only reviews (one fresh subagent, one Team reviewer) reproduced the RED/GREEN evidence
against the base tree and returned **ACCEPT_WITH_LIMITS** with no blocking defect. Their low-severity
findings were addressed in follow-up commit `53d2872cd`:

- `append_source_segment()` now shares `require_committed_geometry()` instead of duplicating the checks;
- negative committed counts are refused (`COMMITTED_COUNTS_NEGATIVE`) rather than surfacing a numpy error;
- added tests: negative counts, valid 1152 query read, empty-generation read, loader not invoked on
  pre-validation failure, absent `authentic` attribute, equal-value profile copy.
Remaining accepted limits are recorded in §12.

## 6. V1 preservation evidence

- V1 modules were **not** touched: `experiments/persistent_local_index/embedding.py`,
  `local_model.py`, `model_profile.py`, `model_space.py`, `indexer.py`, and `src/vip_fvs/cli.py`.
- V1 semantic-space identity is still regenerated exactly: the preservation test asserts
  `semantic_space_id(V1 profile) == 3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a`,
  and V1 vs V2-Base 768 spaces never match.
- The frozen V1 anchor ref is present locally and on origin:
  `preservation/vip-v1-post-v2-design-20261009` = `3586eeaa904fc5a2e6a2745078611886f482f3de`
  ("docs: publish VIP V2 SigLIP2 integration architecture for review (#64)").
- V1 CLI default behavior is unchanged (CLI not edited; `tests/vip_fvs` and `tests/gate1` green).
- The only V1-reachable behavior change is the added refusal on an already-inconsistent/corrupt
  committed state, which previously could crash or under-read.

## 7. Actual remaining native adapter work (NOT done here)

1. An authentic `loader` implementation behind `open_siglip2_session()`: real processor/tokenizer/model
   construction with the eight `AUTHENTIC_SESSION_REQUIREMENTS`, asset digests, and `offline` flags.
2. Resolution of the text special-token discrepancy (BOS/EOS `49406`/`49407`) from an authentic tokenizer,
   not from documentation.
3. Precision/device execution evidence (fp16 compute → fp32 output policy; MPS availability and no silent
   CPU fallback; SO400M 384/1152 with ≥2 GiB post-load MPS reserve).
4. Native acceptance runs Task 6/Task 8 (real model, real device) and the resulting quality evidence.
5. Real three-arm benchmark: **blocked** — requires a valid Gate-0 receipt and separately approved authentic
   model operation.

## 8. Blocking conditions (explicit)

- Gate B is not satisfied; Task 0 post-completion refresh receipt is still blocked.
- No authorization in this run for model acquisition/download, authentic model execution, MPS inference,
  provider/cloud calls, real/protected media, or the three-arm benchmark.
- The authentic Task 4/5 source-only exception in ADR-0002 is `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION`
  and is treated as **PENDING**; it was not used to justify authentic code.
- No claim of model quality, tokenizer/processor identity, or benchmark outcome is made from synthetic
  embeddings.

## 9. WBS status (Gate 1, this run's contribution)

| Task | Status after this run | Note |
| --- | --- | --- |
| G1.1.4 reconcile baseline/design/tasks | completed | T1-T4-SYN verified by blob identity + behavior; stale readiness claims corrected |
| G1.2.1 storage geometry | completed for source-only scope | verified existing 768/1152 write geometry; closed read-path geometry refusal gap |
| G1.2.2 query geometry | completed for source-only scope | verified width-aware query + deterministic order; query open now shares the geometry invariant |
| G1.2.3 native V2 adapters | source boundary completed; authentic part `[A]` | `open_siglip2_session` source boundary + requirements checklist; authentic runtime pending |
| G1.2.4 product-facing runtime seam | not started (Gate-3 handoff) | see `GATE3_CLI_HANDOFF.md`; `src/vip_fvs/cli.py` deliberately not edited |

## 10. Next READY tasks

1. Gate-3 owner: integrate the checked V2 runtime seam per `GATE3_CLI_HANDOFF.md` (needs its own grant and
   Gate B/exception for any real path; synthetic CLI wiring can proceed under T5-SYN grant).
2. Owner decision: adopt or reject the proposed native Task 4/5 source-only exception; if adopted, an
   authentic loader implementation can be written source-only behind the existing boundary.
3. Once authentic runtime is separately authorized: T6 (Base native acceptance), then T7/T8 (SO400M),
   then T9 real E2E; benchmark only after valid Gate-0 evidence.
4. Keep `require_committed_geometry()` invariant in any alternative index backend.

## 11. Non-claims

This report does not claim: authentic SigLIP2 tokenizer/processor/preprocessing behavior, pooled-layer
correctness, precision/device parity, MPS execution, model quality, any benchmark winner, Gate promotion,
or production integration. The work is source-only, synthetic, and model-free; real gates remain open.

## 12. Known limits (accepted, review-confirmed)

- The session boundary validates **after** the injected `loader` returns; it cannot constrain what an
  arbitrary future authentic loader does before returning. The model-free guarantee applies to module code
  and test doubles.
- `_validate_rows` enforces shape/rows/width/dtype/finiteness and float32 casting but **not** unit norm.
  `normalization="l2"` is enforced later by the storage writer (`VECTOR_NOT_UNIT_NORM`), not at this boundary.
- `AUTHENTIC_SESSION_REQUIREMENTS` is inert data (the native acceptance checklist), not an enforced gate.
- `_InjectedSiglip2Session` is directly constructible; per-call output validation still applies and
  `authentic` is always False.
- The no-asset-read test monkeypatches `Path.open`/`read_bytes`/`read_text`; it is supplemental to static
  import inspection, not proof over `os.open`/`importlib`/`torch`.
- "Valid generations unaffected" is test-pinned for 0-row, 768 and 1152 reads and the read-only query path,
  not for every possible generation state.
