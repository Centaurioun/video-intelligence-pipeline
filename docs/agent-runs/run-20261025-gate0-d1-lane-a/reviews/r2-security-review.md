# R2 Security / Data-Provenance / Fail-Closed-Ordering Review — Lane A (P-08), Gate-0 D-1

- Reviewer: `review-security` (independent R2), task `task-3`
- Candidate: HEAD `c4e2ae3af1ade9f91654dbc51af9e304328c523f`, base `8808b3de5ea914526833276a0e3fb29439c14ab9`
- Branch: `lane-a/p08-gate0-d1-source-only-prep-20261025`
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.gate0-d1-worktrees/lane-a-p08`
- Environment: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` (3.14.9), `PYTHONPATH=src:experiments:scripts`
- Method: read-only review of the committed tree (never the implementer's claims); adversarial harnesses run out of `/tmp/g0d1-r2-scratch`; candidate worktree writes confined to this `reviews/` directory.

## Verdict: **PASS_WITH_FINDINGS**

No source, test, security, or fail-closed defect found. Every claimed invariant reproduced; all six mutation probes were killed by the candidate's own tests. Two non-blocking findings: **F1 (MEDIUM-LOW, evidence provenance)** — the ledger's "Post-S2" test evidence is not reproducible from the S2 GREEN commit (docs-only defect; source behaviour correct at that commit); **F2 (LOW, hardening)** — a test-only manifest seam defaults a caller-supplied observation to `MEASURED`. Three informational risks (F3, R1–R3) are listed at the end.

| # | Item | Result |
|---|------|--------|
| 1 | Zero-precondition source access / fail-closed ordering | **PASS** |
| 2 | No model/network surface added | **PASS** |
| 3 | Dependency honesty | **PASS** |
| 4 | Secrets / credentials / path leakage | **PASS** (informational F3) |
| 5 | Evidence-class honesty | **PASS** (hardening F2) |
| 6 | Path/identity defenses | **PASS** |
| 7 | Blocker explicitness | **PASS** |
| 8 | Adversarial mutation (all six killed) | **PASS** |
| 9 | Scope / process / chronological RED→GREEN | **FAIL (documentation-only)** — see F1 |

Candidate identity confirmed before testing:

```console
$ git rev-parse HEAD && git status --porcelain
c4e2ae3af1ade9f91654dbc51af9e304328c523f
?? docs/agent-runs/run-20261025-gate0-d1-lane-a/reviews/
$ git diff --name-status 8808b3de5ea914526833276a0e3fb29439c14ab9..HEAD
A  docs/agent-runs/run-20261025-gate0-d1-lane-a/lane-a-ledger.md
A  docs/agent-runs/run-20261025-gate0-d1-lane-a/lane-a-red-green.log
M  src/gate0/cli.py
M  src/gate0/execution.py
M  src/gate0/media_experiment.py
A  tests/gate0/media/test_authorized_local_d1_declaration.py
A  tests/gate0/unit/test_authorized_local_d1_label_seams.py
A  tests/gate0/unit/test_authorized_local_d1_model_seam.py
A  tests/gate0/unit/test_authorized_local_d1_refusal.py
```

Worktree status contains only the R2 review-artifact directory (expected; pre-existing `r1-checklist.md` / `r1_probe_common.py` also untracked there).

---

## 1. Zero-precondition source access — PASS

Harness: `/tmp/g0d1-r2-scratch/spies.py` + `build_sentinel.py` + `run_authorized_local_matrix.py`. A sentinel input root holds `authorized-corpus.json` whose declared locators point at trap files (`media/…`) plus fallback-name collisions (`synthetic-corpus.json`, `media-corpus.json`, `labels.json`, `query-vectors.json`, `gold-events.json`, …). Process-wide traps raise on any `builtins.open` / `io.open` / `os.open` / `os.stat` / `os.lstat` / `os.scandir` / `os.listdir` / `os.access` / `os.readlink` / `Path.{open,read_bytes,read_text,stat,lstat,iterdir}` under the sentinel root (the declaration file itself allow-listed), with realpath aliasing (`/tmp`→`/private/tmp`) fixed after a smoke test. `socket.socket`, `socket.create_connection`, `socket.getaddrinfo`, `urllib.request.urlopen` are trapped; `LocalSiglipEmbeddingAdapter.load_cpu`, `decode_frames`, `FfprobeFrameDecoder`, `measure_revision`, `measure_corpus`, `load_media_corpus` are spied.

```console
$ cd <worktree> && PYTHONPATH=src:experiments:scripts <venv>/python \
  /tmp/g0d1-r2-scratch/run_authorized_local_matrix.py --worktree "$(pwd)" \
  --sentinel /tmp/g0d1-r2-scratch/sentinel-valid --out /tmp/g0d1-r2-scratch/runs/valid --scenario valid
# rows for STAGES=prepare,inventory,split,label,preflight,extract,embed,rank,evaluate,report:
#   exit=20, status=BLOCKED_PREREQUISITE, evidence_state=NOT_OBSERVED,
#   source_access_attempted=False, spies.violations=[], spies.socket_calls=[],
#   model.model_or_decode_calls=[]  → 10/10 conforming; driver positive control fired
overall=True control=True stages=10 nonconforming=0
```

Invalid-declaration variants still refuse before any declaration-driven source access (`prepare` + all 10 stages, 10/10 each):

```console
abs_locator    overall=True control=True stages=10 nonconforming=0 decl_errors=['AUTHORIZED_CORPUS_INVALID_LOCATOR: /etc/passwd']
malformed      overall=True control=True stages=10 nonconforming=0 decl_errors=['AUTHORIZED_CORPUS_DECLARATION_INVALID: JSONDecodeError']
forged_marker  overall=True control=True stages=10 nonconforming=0 decl_errors=['AUTHORIZED_CORPUS_FORGED_GENERATED_FIXTURE: generated_synthetic_media']
dup_revision   overall=True control=True stages=10 nonconforming=0 decl_errors=['AUTHORIZED_CORPUS_DUPLICATE_REVISION: revision_id repeated']
```

Ordering is enforced before *any* precondition: `src/gate0/cli.py:241-249` checks `has_authorized_local_input` (filename `is_file()` only, `execution.py:1599-1604`) and returns the refusal projection **before** reading the run manifest, config, or dispatching a stage; the removed `input_root = Path(args.input_root)` line proves the check was moved above the synthetic/media admission block. Defence in depth: `execute_stage` raises `AuthorizedLocalError` at `execution.py:1647-1655` before `_load_inputs`.

Additional Lead-mandated angles (all PASS, `/tmp/g0d1-r2-scratch/check_item5_6_7.py`):

```console
[PASS] angleB symlinked declaration refuses exit 20 without traceback :: exit=20 artifacts=[]
[PASS] angleB directory named authorized-corpus.json handled without traceback :: exit=20 out={"command": "prepare", "evidence_state": "NOT_OBSERVED", "status": "NOT_OBSERVED"} artifacts=[]
[PASS] angleB unreadable declaration refuses exit 20 without traceback :: exit=20 artifacts=[]
[PASS] angleB 6MB declaration refuses exit 20 without traceback :: exit=20 artifacts=[]
[PASS] angleB malformed declaration refuses exit 20 without traceback :: exit=20 artifacts=[]
[PASS] angleB no output artifacts written on refusal paths :: []
[PASS] angleD all 10 stages refuse with no artifacts under output root :: []
```

## 2. No model/network surface added — PASS

```console
$ /tmp/g0d1-r2-scratch/check_item2_model_surface.py   # exit 0
# sys.modules after importing gate0.cli/gate0.execution/gate0.media_experiment:
#   no torch, transformers, safetensors, hf_hub, huggingface_hub, sentence_transformers,
#   requests, urllib3, aiohttp, httpx
# fully-declared config: model_preconditions(...)["ready"] is True (blockers==())
#   but authorized_local_execution_gate_open(FULL) is False   (execution.py:1491-1498, literal `return False`)
# decoder_capability(FULL, decode_pixels=True) ==
#   {'status': 'BLOCKED_PREREQUISITE', 'decode_pixels': True, 'gate_open': False,
#    'model_ready': True, 'blockers': ('DECODE_PIXELS_NOT_AUTHORIZED',)}
# DeferredSiglipSeam.load() -> RuntimeError("AUTHORIZED_LOCAL_MODEL_LOAD_NOT_AUTHORIZED"),
#   is_loaded False
# build_deferred_siglip_seam({"model": {}}) -> AUTHORIZED_LOCAL_MODEL_NOT_DECLARED:
#   incomplete model identity: model_root, revision, weights_digest, processor_digest,
#   preprocessing_digest, dimension, runtime_precision, licence
# load_cpu spy calls=[];  config keys authorized_local_execution_gate_open / execution_gate_open /
#   d3_authorized / decode_pixels / mode / authorization (top|policy|runtime) cannot open gate
# angle A: 30/30 CLI attempts (default config, fully-declared config, nonexistent config)
#   exit 20 BLOCKED_PREREQUISITE / NOT_OBSERVED, never 0
```

New tests contain no forbidden imports (`FORBIDDEN_IMPORTS = ("torch","transformers","hf_hub","sentence_transformers")`); the only added occurrences of the searched tokens are comments, that assertion list, and socket-trap code. The four new test files pass under a forced `LocalSiglipEmbeddingAdapter.load_cpu` trap (`/tmp/g0d1-r2-scratch/r2_plugin_nomodel.py`): `90 passed in 0.10s`.

## 3. Dependency honesty — PASS

```console
$ git diff 8808b3de..HEAD -- requirements/ .github/      # (empty)
$ git ls-tree -r --name-only HEAD requirements/
requirements/gate0.lock                                  # unchanged: comment + "pytest==8.3.3"
$ grep -n "BLOCKED_DEPENDENCY_VERIFICATION" docs/agent-runs/run-20261025-gate0-d1-lane-a/lane-a-ledger.md
136:- `BLOCKED_DEPENDENCY_VERIFICATION: offline artifact/pin verification not possible under
137:  D-1; no dependency downloads authorized`. `requirements/gate0.lock` is unchanged
```

No `pip install`, `download`, `curl`, `wget`, or `urlretrieve` added; no CI edit. `python-synthetic-smoke.yml:40-41` still installs the lock plus pinned `jsonschema==4.26.0 'numpy>=2.3,<3' 'pillow>=11.1,<13'` (pre-existing). Local venv observation independently confirmed (pytest 8.3.3, jsonschema 4.26.0, numpy 2.5.3, pillow 12.3.0; torch 2.14.1 present but unused; transformers absent). The required offline-verification blocker is recorded.

## 4. Secrets / credentials / path leakage — PASS (informational F3)

```console
$ bash scripts/verify-workspace.sh           # exit 1, environmental: see below
PASS  no tracked credential environment file is present
PASS  high-confidence secret scan has no tracked-file matches
DISABLED  development source authorization: DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER
FAIL  local branch is not main
FAIL  Python bootstrap or curation script does not compile
FAIL  reference-pack source/map integrity check failed
FAIL  prototype .env.local is absent or not ignored
```

All four verifier failures are environmental to the lane worktree, not candidate-caused:

- `local branch is not main` — structural (lane branch); the script's main-branch/remote checks are inapplicable here.
- `Python bootstrap or curation script does not compile` — reproduced as `PermissionError: [Errno 1] Operation not permitted: '/Users/yusuf/Library/Caches/com.apple.python/...'` from `python3 -m py_compile` writing its cache under sandbox; not a code error.
- `reference-pack source/map integrity check failed` — `python3 scripts/build-reference-pack.py --check` reports `failed=132` "missing external source …" because gitignored `external/` sparse checkouts are absent from the archive-based worktree.
- `prototype .env.local is absent or not ignored` — the untracked local `.env.local` simply does not exist in this worktree.

Replicated `git grep --cached` high-confidence pattern scan returned only two matches, both **pre-existing base content, false positives**, not in the candidate diff: `docs/audits/2026-10-08-branch-preservation-recovery-certification.json:4807,4821` and `tests/scripts/test_verify_workspace_source_authorization.py:222,231`, where `…task-packet-…` text matches the `sk-` fragment pattern. No tracked `.env` (only `.env.example`); added-line scan for `api[_-]?key|secret|password|token=|bearer` → none. No credentials in any added line.

**F3 (informational):** the two added ledger files contain absolute local paths (`/Users/yusuf/Repos/video-intelligence-pipeline/...`, `.venv/bin/python`) in their command transcripts. This is consistent with pre-existing repository practice (base commit `docs/agent-runs/**` already contains such paths in 8+ files) and contains no credential; noted because the review instruction asked to confirm none were added.

## 5. Evidence-class honesty — PASS (hardening F2)

```console
$ grep -n "MEDIA_CORPUS_KIND\|AUTHORIZED_CORPUS_KIND\|AUTHORIZED_EVIDENCE_CLASS" src/gate0/media_experiment.py
67:MEDIA_CORPUS_KIND = "generated_synthetic_media_not_experiment_evidence"   # identical to base line 66
91:AUTHORIZED_CORPUS_FILE = "authorized-corpus.json"
93:AUTHORIZED_CORPUS_KIND = "authorized_local_corpus_not_experiment_evidence"
94:AUTHORIZED_EVIDENCE_CLASS = "NOT_OBSERVED"
```

- Refusal payload: `{'status': 'BLOCKED_PREREQUISITE', 'evidence_state': 'NOT_OBSERVED'}`, no `gate_decision` field — never an authorization-looking projection.
- A synthetically generated corpus relabelled as authorized-local is refused: provenance origin `LOCAL_GENERATED_MEDIA` → `AUTHORIZED_CORPUS_FORGED_GENERATED_FIXTURE`.
- `build_source_manifest_from_declaration(corpus=...)` emits all records with `evidence_state = NOT_OBSERVED` (`media_experiment.py:532`), and is called only from tests (no production caller found by `grep -rn` over `src/`).
- The `MEASURED` literals in `src/gate0/cli.py:171,179,210` are pre-existing at base (`git show 8808b3de:src/gate0/cli.py` identical) — not added by this lane.
- No `GATE_PASS` decision can be produced: `docs/decisions/**` and contract files are untouched by the diff (see §9 diff list); the experiment decision remains `NOT_RUN`.
- Attempts to relabel generated fixtures (`forged_marker` template) cannot produce evidence: exit 20, `NOT_OBSERVED`, zero source access (§1).

**F2 (LOW, hardening, disclosed):** `src/gate0/media_experiment.py:536` in the test seam:
`record["evidence_state"] = str(observation.get("evidence_state", "MEASURED"))`.
A caller-supplied observation can set an arbitrary class and defaults to `MEASURED` when the key is omitted, in a module whose own default is `NOT_OBSERVED`. Currently unreachable from any production path (only the tests in `tests/gate0/media/test_authorized_local_d1_declaration.py` call the helper), so no forgery path exists under D-1; recommend hardening the seam to require an explicit class and/or default `NOT_OBSERVED` so a future wiring mistake fails closed.

## 6. Path / identity defenses — PASS

Template matrix via `check_item5_6_7.py` (all refusals exit 20; values are the `declaration_error` surfaced):

| Template | Result |
|---|---|
| abs_locator / dotdot_locator / tilde_locator | `AUTHORIZED_CORPUS_INVALID_LOCATOR` |
| dup_revision | `AUTHORIZED_CORPUS_DUPLICATE_REVISION` |
| dup_locator | `AUTHORIZED_CORPUS_DUPLICATE_LOCATOR` |
| dup_content | `AUTHORIZED_CORPUS_DUPLICATE_CONTENT` |
| cross_relation (EVALUATION↔DEVELOPMENT) | `AUTHORIZED_CORPUS_SPLIT_VIOLATION` |
| placeholder_provenance | `AUTHORIZED_CORPUS_PROVENANCE_PLACEHOLDER` |
| forged_marker | `AUTHORIZED_CORPUS_FORGED_GENERATED_FIXTURE` |
| wrong_kind | `AUTHORIZED_CORPUS_KIND_MISMATCH` |
| malformed | `AUTHORIZED_CORPUS_DECLARATION_INVALID` |

`window_count` zero/negative/`True`/`False`/`2.0`/`"2"` → `AUTHORIZED_CORPUS_INVALID_WINDOW_COUNT`; empty locator → `AUTHORIZED_CORPUS_INVALID_LOCATOR`; backslash and fullwidth-solidus locators are lexically accepted but never resolved (informational only — no open/stat, proven by the §1 trap matrix). Measured extent uses exact rational capture, `media_experiment.py:581`:

```python
measured = Fraction(duration_ts * time_base_num, time_base_den)
```

Verified outcomes: exact 8 s integer → accept; 8 000 000 µs time base → accept; 7 999 999/1 000 000 → reject; VFR 191·1001/24000 = 7.9596 s → reject (a naive `seconds*24` computation would have looked plausible); 240·1001/30000 = 8.008 s → accept; zero/float/bool duration → reject. Existing snapshot protections are **not** bypassed: the diff is purely additive (hunks at `execution.py:1172-1645`, `media_experiment.py:132-590`, small `cli.py`/`execute_stage` guards) and `git diff … | grep -E '^[-+].*(O_NOFOLLOW|snapshot_source|quota)'` returns nothing.

## 7. Blocker explicitness — PASS

- `media_experiment.py:100-103`: `AUTHORIZED_EXECUTION_BLOCKERS = ("D2_AUTHORIZED_CORPUS_INPUTS_PENDING", "D3_EXECUTION_NOT_AUTHORIZED")`, always present in every refusal projection.
- Placeholder config reports all six specific blockers, `ready False`: `MODEL_IDENTITY_NOT_OBSERVED`, `MODEL_WEIGHTS_DIGEST_MISSING`, `MODEL_PROCESSOR_DIGEST_PLACEHOLDER`, `MODEL_RUNTIME_PRECISION_MISSING`, `MODEL_LICENCE_MISSING`, `MODEL_SANDBOX_BINDING_MISSING`; removing one declared field retains exactly that field's blocker (isolation tested).
- Placeholder detection (`execution.py:1412`) rejects empty/`NOT_OBSERVED`/`TODO`/`TBD`/`PLACEHOLDER`/`UNKNOWN`/`NONE`/`N/A`/`PENDING`; digests must be valid and non-zero.
- `decode_pixels=True` capability remains closed (`DECODE_PIXELS_NOT_AUTHORIZED`, `execution.py:1408-1513`) and no decoder/ffprobe object is constructed on the `decoder_capability` / refusal / `model_preconditions` paths (spies show zero constructions).
- D-3 stays an Owner attestation: `authorized_local_execution_gate_open` is a literal `return False` (`execution.py:1498`), not a config lookup.

## 8. Adversarial mutation — PASS (6/6 killed)

Harness: `/tmp/g0d1-r2-scratch/check_item8_mutations.py`, fresh `git archive c4e2ae3af` copies; baseline copy `90 passed`; each mutant verified to import from the copy (`module_from_copy: true`) and re-run with the four new test files.

| Mutation | Applied | Killed | Tests that caught it (exact ids) |
|---|---|---|---|
| A: delete CLI authorization branch (`cli.py:246-249`) | yes | yes (exit 1) | `test_cli_refuses_authorized_local_before_manifest_config_or_dispatch`, `test_malformed_authorized_declaration_refuses_without_synthetic_fallback`, `test_generated_fixture_relabel_cannot_become_authorized_local`, `test_generated_fixture_provenance_markers_are_refused` |
| B: `authorized_local_execution_gate_open` → `True` (`execution.py:1498`) | yes | yes | `test_decoder_capability_stays_closed_under_closed_gate`, `test_decoder_capability_never_constructs_a_decoder` |
| C: `_placeholder_string` → `False` (accept placeholders, `execution.py:1412`) | yes | yes | `test_model_preconditions_report_placeholders_as_blockers`, `test_model_preconditions_isolated_blockers[runtime_precision-…]`, `test_model_preconditions_isolated_blockers[licence-…]`, `test_deferred_siglip_seam_rejects_incomplete_identity` |
| D: delete `execute_stage` defence-in-depth raise (`execution.py:1650-1655`) | yes | yes | `test_execute_stage_refuses_authorized_local_before_loading_inputs` |
| E: `DeferredSiglipSeam.load` raise → `return None` (`execution.py:1547`) | yes | yes | `test_deferred_siglip_seam_is_deferred_and_closed`, `test_deferred_siglip_seam_never_calls_local_adapter_load_cpu` |
| F: remove generated-fixture relabel check | yes | yes | `test_generated_fixture_provenance_markers_are_refused` |

Result summary: `{"total": 6, "not_killed": 0}` — the tests are load-bearing, not green-by-construction.

## 9. Scope / process / chronological RED→GREEN — FAIL (documentation-only; F1)

Passing parts: 8 commits linear, every commit single-parent, no merge commits, no tags at the candidate, diff confined to Lane A's exclusive set (three source files, four new test files, lane ledger/log). GREEN commits are logically split S1 cli/execution/media_experiment → S2 media_experiment → S3 execution → S4 execution. Worktree clean apart from the R2 review dir. Full suite at HEAD (`896 passed in 232.88s`) matches the implementer's claim (806 baseline + 90 new; new files alone: `90 passed in 0.09s`).

```console
$ for sha in $(git rev-list --reverse 8808b3de..HEAD); do git show -s --format='%h %s' $sha; done
90e7fee00 test(gate0): RED - S1 authorized_local admission refusal before source access
52d860916 feat(gate0): GREEN - S1 authorized_local admission refusal before source access
8d373432c test(gate0): RED - S2 authorized_local declaration identity, guarded manifest and measured extent
e60130562 test(gate0): RED - S3 authorized_local editor-query/human-gold seams
be06d57ce feat(gate0): GREEN - S2 authorized_local declaration identity, guarded manifest and measured extent
2e1997d9d feat(gate0): GREEN - S3 authorized_local editor-query/human-gold seams
55e5e9a00 test(gate0): RED - S4 authorized_local model preconditions and deferred SigLIP seam
c4e2ae3af feat(gate0): GREEN - S4 authorized_local model preconditions and deferred SigLIP seam
$ git log --merges --oneline 8808b3de..HEAD        # empty
$ git rev-list --parents 8808b3de..HEAD | awk '{print NF-1}' | sort -u
1
```

### F1 (MEDIUM-LOW, evidence provenance) — S2 GREEN commit was not green; the ledger's "Post-S2" evidence is not reproducible from it

Independent replay of each historical commit (`/tmp/g0d1-r2-scratch/check_item9_history.py`, fresh `git archive` per commit):

```console
[PASS] S1 RED 90e7fee00  expected=fail  :: 11 failed (AttributeError: … has no attribute 'AUTHORIZED_CORPUS_SCHEMA_VERSION' / 'AUTHORIZED_CORPUS_FILE')
[PASS] S1 GREEN 52d860916 expected=pass :: 11 passed
[FAIL] S2 RED 8d373432c  expected=fail  :: 1 error (ImportError: cannot import name 'build_source_manifest_from_declaration')  ← RED via collection error, still non-passing
[FAIL] S2 GREEN be06d57ce expected=pass :: 3 failed, 37 passed                  ← DEFECT (see below)
[PASS] S3 RED e60130562  expected=fail  :: 24 failed (no attribute 'load_editor_queries')
[PASS] S2 GREEN→S3 GREEN 2e1997d9d      :: declaration file 40 passed (fix arrived here)
[PASS] S3 GREEN 2e1997d9d expected=pass :: 24 passed
[PASS] S4 RED 55e5e9a00  expected=fail  :: 14 failed, 1 passed (no attribute 'model_preconditions')
[PASS] S4 GREEN c4e2ae3af expected=pass :: 15 passed
```

Reproduction of the S2 GREEN failure at commit `be06d57ce`:

```console
$ cd /tmp/g0d1-r2-scratch/hist/be06d57ce && PYTHONPATH=src:experiments:scripts <venv>/python -m pytest -q tests/gate0/media/test_authorized_local_d1_declaration.py
FAILED tests/gate0/media/test_authorized_local_d1_declaration.py::test_declaration_is_lexical_only_even_when_declared_sources_absent
FAILED tests/gate0/media/test_authorized_local_d1_declaration.py::test_digest_is_stable_and_document_sensitive
FAILED tests/gate0/media/test_authorized_local_d1_declaration.py::test_manifest_observed_seam_requires_matching_declared_identity
3 failed, 37 passed in 0.11s
# (S1 refusal file at the same commit: 11 passed → S1+S2 targeted at this commit = 48 passed, 3 failed,
#  not the ledger's "51 passed in 0.07s"; full suite at this commit would be 854 passed, 3 failed,
#  not "857 passed".)
```

The three failures are test-harness defects, not product defects: `_write` used `root.mkdir(exist_ok=True)` without `parents=True` (two `FileNotFoundError`s), and the lexical-only test's sentinel assertion used `(tmp_path/"declared-sources"/"media").exists()` which tripped its own stat guard. They were fixed **test-side only** in the S3 GREEN commit `2e1997d9d` (`root.mkdir(parents=True, …)`; `assert [entry.name for entry in sentinel.iterdir()] == []`; empty-locator assertion), and the product code for S2 is entirely in `be06d57ce`.

The implementer's own ledger discloses the *mechanism* (`lane-a-ledger.md:183-185`: "S2's RED test file carried three test-side harness fixes that land in the S3 GREEN commit … product behaviour for S2 is entirely in commit 4"), but the evidence table at `lane-a-ledger.md:105-106` presents `S1+S2 targeted → 51 passed` and `Post-S2 full → 857 passed` as if they were committed-state post-S2 evidence. They were evidently executed against a working tree that already contained the uncommitted S3 test fixes, so neither row is reproducible from any single commit. This is a provenance/attribution defect (item 9), not a runtime/security defect; HEAD is green and mutation-proof.

**Required remediation (documentation-only, before integration):** annotate those two ledger rows as "working-tree run (S3 test-harness fixes already applied, uncommitted; not reproducible from `be06d57ce`)" or re-run/move the evidence to commit `2e1997d9d`; state explicitly that `be06d57ce` had 3 failing S2 tests. No source or test change required.

### Additional process observations (not FAIL)

- `git reflog` shows the S4 GREEN commit was locally amended twice before handoff (`70a9cb5d9` → `e67c25c91` → `c4e2ae3af`, 14:08–14:09). History remains linear and unpushed; no merge/tag mutation observed.
- Remote-mutation checks are **NOT_VERIFIABLE_OFFLINE** under the no-network constraint (the verifier's remote/privacy checks require network/GH). The ledger asserts "local only — no push, no PR, no merge" (`lane-a-ledger.md:61,75`); local reflog/graph are consistent with that, but remote state was not independently observed.
- GREEN commits also modify test files from earlier slices (harness corrections, disclosed). The mutation matrix in §8 confirms the final tests are load-bearing despite this.

## Residual risks

| Id | Severity | Risk | Disposition |
|---|---|---|---|
| F1 | MEDIUM-LOW | Ledger "Post-S2" evidence rows not reproducible from the named commit (docs only) | Must be annotated/rerun before integration |
| F2 | LOW | Test-seam `obs.get("evidence_state", "MEASURED")` default can mislabel a caller-supplied observation; no production caller today | Harden to explicit class / `NOT_OBSERVED` default |
| F3 | INFO | Absolute local user paths added in the lane's ledger command transcripts | Consistent with existing repo practice; no credential leaked |
| R1 | LOW | Declaration JSON is parsed before refusal with no size/cardinality quota (6 MB case still refused quickly, exit 20) | Accept under D-1 (local operator-provided input); consider a size cap when D-2 inputs become real |
| R2 | INFO | `authorized_local_execution_gate_open` is a hard-coded `False`; opening D-3 will be a deliberate source change that must receive independent review | Tracked as design intent; mutation B proves tests guard it |
| R3 | INFO | Remote mutation / push status not independently verifiable offline | Lead to confirm against origin before integration |

## Evidence artifacts

All R2 harness scripts, sentinel trees, template matrices, mutation copies, and captured outputs live under `/tmp/g0d1-r2-scratch/` (`spies.py`, `build_sentinel.py`, `run_authorized_local_matrix.py`, `check_item2_model_surface.py`, `check_item5_6_7.py`, `check_item8_mutations.py`, `check_item9_history.py`, `r2_plugin_nomodel.py`, `item1-*.json`, `item5-6-7.out`, `item8-mutations.json`, `item9-history.txt`, `mut-*/`, `hist/*`, `runs/*`). Nothing under `/tmp` is committed; this memo and `r2-checklist.md` are the only candidate-worktree writes.
