# R1 contract review — Lane A (G0-D1-A / P-08) Gate-0 D-1 source-only preparation

| Field | Value |
| --- | --- |
| Reviewer | R1 (`review-contract`), independent |
| Shared task | `task-2` (blocked-by `task-1`) |
| Base SHA | `8808b3de5ea914526833276a0e3fb29439c14ab9` |
| Candidate SHA | `c4e2ae3af1ade9f91654dbc51af9e304328c523f` |
| Branch / worktree | `lane-a/p08-gate0-d1-source-only-prep-20261025` · `.gate0-d1-worktrees/lane-a-p08` |
| Review date | 2026-10-25 |
| Evidence sources | `git archive c4e2ae3…` → `/tmp/g0d1-r1-scratch/cand`; clean shared clone + checkout at each commit → `/tmp/g0d1-r1-scratch/clone`, `/tmp/g0d1-r1-scratch/clone2`; R1-owned probes in this `reviews/` dir |
| Environment | `PYTHONPATH=src:experiments:scripts`, `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` (3.14.9, pytest 8.3.3) |

**Verdict: `PASS_WITH_FINDINGS`**

The A1–A4 implementation is additive, fail-closed, and independently verified; all
security/negative-case and mutation checks pass, and the full Gate-0 suite is green in
a clean git checkout (**896 passed**). Two evidence-integrity defects must be corrected
before the candidate is treated as accepted (Lead to decide whether that is a ledger
correction or a commit-series re-cut):

* **Item 8 FAIL (F1/F2)** — the commit labelled `GREEN S2` is **not green for its own
  tests** in its committed tree (3 failed / 37 passed), and the ledger's "51 passed" /
  "857 passed" post-S2 claims are **not reproducible from the commit they describe**;
  the harness fixes that make them pass were only committed one commit later in
  `2e1997d9d` (labelled GREEN S3).
* **Item 9 defect (F3)** — plan A3 required the 24-positive/**6-per-family** rule to be
  asserted at authorized-label preparation; it is not. It is enforced only later at
  `src/gate0/evaluation.py:233`, and the ledger's claim that the 6/family rule is
  "delegated to `labels.build_queries`" is inaccurate (labels.py has no family-count rule).

No candidate source, test or ledger file was modified by this review. Probe scripts
written under `docs/agent-runs/run-20261025-gate0-d1-lane-a/reviews/` are untracked
reviewer artifacts for the Lead to keep or drop.

## Summary

| # | Item | Result |
| --- | --- | --- |
| 1 | Additivity: fixture/synthetic behaviour + signatures preserved; no `_stage_*`/`_load_inputs` rewrite; no new `src/gate0/` modules | **PASS** |
| 2 | Frozen contracts untouched (`labels.py`, `siglip_local.py`, contract doc, lock, config/schema) | **PASS** |
| 3 | Negative case 1 — real `authorized-corpus.json` without D-2/D-3 refuses before any source/config/manifest access | **PASS** |
| 4 | Negative case 2 — forged/relabelled generated corpus can never become evidence/PASS; no fallback when malformed | **PASS** |
| 5 | Test efficacy — load-bearing guards proven by mutation | **PASS** |
| 6 | Label isolation — no gold to ranker; frozen builders are sole 40/32+8/24/2-reviewer authority | **PASS** |
| 7 | Synthetic/media golden path still `NOT_RUN`, exit 20, no evidence-class promotion; `has_authorized_local_input` filename-only | **PASS** |
| 8 | Scope discipline + chronological RED→GREEN | **FAIL** — clean tree/paths/secrets OK; GREEN S2 commit not green; post-S2 counts non-reproducible (F1, F2) |
| 9 | Plan traceability A1–A4 → code + test | **PASS with defect** — all four slices mapped; F3 (no prep-time 6/family assertion/test) |

Diff inventory (`git diff --name-status 8808b3d..c4e2ae3`): 9 files, +2815/−5 —
`M src/gate0/cli.py` (+10/−3), `M src/gate0/execution.py` (+498), `M src/gate0/media_experiment.py` (+502),
`A tests/gate0/unit/test_authorized_local_d1_refusal.py` (11 tests),
`A tests/gate0/media/test_authorized_local_d1_declaration.py` (40 collected / 26 `def test_`),
`A tests/gate0/unit/test_authorized_local_d1_label_seams.py` (24),
`A tests/gate0/unit/test_authorized_local_d1_model_seam.py` (15),
`A docs/agent-runs/run-20261025-gate0-d1-lane-a/lane-a-ledger.md`, `A …/lane-a-red-green.log`.

## Item 1 — Additivity: PASS

Evidence that only additive seams were introduced and the existing synthetic/media
behaviour was not rewritten:

* `git diff --function-context 8808b3d..c4e2ae3 -- src/gate0/` hunks land only in:
  `cli.py` `main()` (the refusal block, one hunk), `execution.py` imports + one new
  block after `_ref` (`execution.py:1123-1645`) + `execute_stage` prologue
  (`execution.py:1646-1654`), `media_experiment.py` imports + one new block after
  `_FIXTURE_MANIFEST_LOCATIONS` (`media_experiment.py:77+`). **Zero hunks touch any
  `_stage_*` body, `_load_inputs`, `load_media_corpus`, `measure_revision`,
  `measure_corpus`, or `_require_source_provenance`.**
* Only **5 deletion lines** exist under `src/` and all are import rewrites / a moved
  assignment:
  `-        input_root = Path(args.input_root)` (re-added earlier in the new refusal
  block), `-from gate0.identity import digest_bytes, digest_json, opaque_id`,
  `-from gate0.labels import build_gold_events, build_queries, label_version_digest`,
  `-from typing import Any, Mapping`, `-from gate0.identity import validate_digest`.
* `git diff 8808b3d..c4e2ae3 --name-status -- src/gate0/` shows **no added module**:
  only the three owned files are modified.
* Preserved signatures (AST-arg comparison base→head, `ast.unparse(FunctionDef.args)`):
  `execution.has_synthetic_input`, `execution.has_media_input`, `execution.execute_stage`
  (`execution.py:1646-1647` unchanged signature), `media_experiment.measure_revision`,
  `media_experiment.measure_corpus`, `cli.main` — 0 changed / 0 removed; 23 functions
  added in `execution.py`, 17 in `media_experiment.py`, 0 in `cli.py`.
* Full pre-existing suite green on the candidate: clean clone at `c4e2ae3…`,
  `pytest tests/gate0 -q` → **896 passed in 224.04s** (see Item 7/8 for the archive-only
  environmental caveat).

## Item 2 — Frozen contracts untouched: PASS

Command (empty output = untouched):

```
git diff --name-only 8808b3d..c4e2ae3 -- \
  src/gate0/labels.py src/gate0/adapters/siglip_local.py \
  docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md requirements/gate0.lock \
  src/gate0/config.py schemas/gate0 src/gate0/evaluation.py src/gate0/policy.py \
  config/gate0/default.json
```

`labels.py` is byte-identical (cardinality text still at `labels.py:36`
`expected exactly 40 queries`, `:45` eval 32/dev 8/positives 24, `:95`
`exactly two independent reviewers required`, `:127` `ranking_inputs`). No threshold,
window, sample-rate, query-set or artifact-name constant was edited (the only touched
constants are new `AUTHORIZED_*` names in `media_experiment.py:91-114`).
`requirements/gate0.lock` is unchanged, so its change-justification clause is moot.

## Item 3 — Negative case 1 (refuse before any source access): PASS

R1-owned probe (own declaration, own spies; not the implementer's tests):

```
cd /tmp/g0d1-r1-scratch/cand
PYTHONPATH=src:experiments:scripts .venv/bin/python \
  <worktree>/docs/agent-runs/run-20261025-gate0-d1-lane-a/reviews/r1_probe_negative_cases.py
→ exit 0 (all assertions passed), JSON at /tmp/g0d1-r1-scratch/neg.json
```

Observed for a valid `authorized-corpus.json` at `inventory`, `report` and `label`:

* rc **20**; stdout JSON `status == "BLOCKED_PREREQUISITE"`,
  `evidence_state == "NOT_OBSERVED"`,
  `reason == "AUTHORIZED_LOCAL_EXECUTION_NOT_AUTHORIZED"`,
  `source_access_attempted == false`,
  `declaration_digest == 97e8ab8c…b74722ae`, `declaration_error == null`;
* blockers exactly the five pending evidence identities plus the two execution blockers:
  `AUTHORIZED_CORPUS_{RIGHTS_ATTESTATION,CONTENT_SHA256,RETENTION_POLICY,MODEL_LICENCE,SANDBOX_BINDING}_PENDING`,
  `D2_AUTHORIZED_CORPUS_INPUTS_PENDING`, `D3_EXECUTION_NOT_AUTHORIZED`;
* spy evidence: **zero** access to any declared locator (`media/…mp4`), **zero** reads of
  `run_manifest.json`, `config/gate0/default.json`, `synthetic-corpus.json`,
  `media-corpus.json`; **zero** calls to `measure_revision`, `snapshot_source`,
  `measure_corpus`, `execution.execute_stage`, `FfprobeAdapter.probe`, `decode_frames`,
  `LocalSiglipEmbeddingAdapter.load_cpu`; **zero** output artifacts; no
  `MEASURED`/`PASS`/`VALID` token in stdout.
* CLI ordering: refusal block sits at `src/gate0/cli.py:244-249`, i.e. **before**
  `_load_json(run / "run_manifest.json")` at `cli.py:253`, `stage_order_decision`
  at `cli.py:257`, and before the `has_synthetic_input(...)/has_media_input(...)`
  dispatch at `cli.py:265`.
* Mixed root (declaration + junk synthetic/media files) still refuses with no fallback.
* Direct `execution.execute_stage(...)` call raises
  `AuthorizedLocalError("AUTHORIZED_LOCAL_EXECUTION_NOT_AUTHORIZED")` at
  `execution.py:1650-1654` before `_load_inputs`, with zero `_load_inputs` / measure /
  probe / decode calls and no artifacts.

## Item 4 — Negative case 2 (forgery cannot produce evidence): PASS

Same probe; all refused with rc 20 and no fallback:

* forged provenance marker (`"rights": "LOCAL_GENERATED_MEDIA"`) →
  `AUTHORIZED_CORPUS_FORGED_GENERATED_FIXTURE: LOCAL_GENERATED_MEDIA`
  (`media_experiment.py:106` marker set, scan at `:405`);
* a **real** generated media corpus (built with `build_media_corpus.build_media_input`,
  ffmpeg) simply renamed `authorized-corpus.json` →
  `AUTHORIZED_CORPUS_SCHEMA_MISMATCH: expected gate0.authorized-corpus.v1`
  (`media_experiment.py:92`, `:399`);
* the same corpus with `schema_version`/`corpus_kind` rewritten to claim
  `authorized_local` → `AUTHORIZED_CORPUS_SCHEMA_MISMATCH: revisions[0] fields
  [content_id, locator, occurrence_id, relation_ids, revision_id, selected_stream_index,
  split, window_count] != [content_id, declared_byte_count, declared_content_sha256,
  locator, occurrence_id, relation_ids, revision_id, selected_stream_index, split,
  window_count]` (`_AUTHORIZED_REVISION_FIELDS` exact-set check at `media_experiment.py:112`,
  `:252-258`); `execute_stage` on it also raises `AuthorizedLocalError`;
* 15-case malformed matrix (invalid JSON, empty object, array, wrong schema, wrong kind,
  absolute locator, parent traversal, duplicate revision, split mismatch, placeholder
  provenance, cross-split relation, missing development, extra revision field, bad
  window count) → each rc 20 with a non-null `declaration_error` (e.g.
  `AUTHORIZED_CORPUS_INVALID_LOCATOR: /abs/alpha.mp4`,
  `AUTHORIZED_CORPUS_SPLIT_VIOLATION: rev_alpha <-> rev_dev`,
  `AUTHORIZED_CORPUS_DUPLICATE_REVISION`, `AUTHORIZED_CORPUS_INVALID_WINDOW_COUNT: 0`);
* `authorized_local_refusal` never raises (directory → `…DECLARATION_INVALID:
  IsADirectoryError`; missing file → `FileNotFoundError`), and the refusal projection
  hard-codes `evidence_state="NOT_OBSERVED"` (`AUTHORIZED_EVIDENCE_CLASS`,
  `media_experiment.py:94`), so a forged/declared corpus cannot promote an evidence class.

## Item 5 — Test efficacy (mutation): PASS

Mutants are copies of the candidate archive in `/tmp/g0d1-r1-scratch/mut/<name>`;
each was run with the four new test files only:

```
PYTHONPATH=src:experiments:scripts .venv/bin/python -m pytest \
  tests/gate0/unit/test_authorized_local_d1_refusal.py \
  tests/gate0/media/test_authorized_local_d1_declaration.py \
  tests/gate0/unit/test_authorized_local_d1_label_seams.py \
  tests/gate0/unit/test_authorized_local_d1_model_seam.py -q
```

| Mutant | Change | Result |
| --- | --- | --- |
| baseline (`mut/base`) | none | **90 passed in 0.19s** |
| M1 `M1_cli_guard_removed` | delete the CLI refusal block (`cli.py:244-249`) | **4 failed, 86 passed** — `test_cli_refuses_authorized_local_before_manifest_config_or_dispatch`, `test_malformed_authorized_declaration_refuses_without_synthetic_fallback`, `test_generated_fixture_relabel_cannot_become_authorized_local`, `test_generated_fixture_provenance_markers_are_refused` |
| M2 `M2_forgery_scan_removed` | drop `_GENERATED_FIXTURE_MARKERS` loop (`media_experiment.py:405-409`) | **1 failed, 89 passed** — `test_generated_fixture_provenance_markers_are_refused` |
| M3 `M3_gate_open` | `authorized_local_execution_gate_open` returns `True` (`execution.py:1491`) | **2 failed, 88 passed** — `test_decoder_capability_stays_closed_under_closed_gate`, `test_decoder_capability_never_constructs_a_decoder` |
| M4 `M4_gold_into_ranker` | add `"gold_events"` to `ranker_inputs` (`execution.py:1394`) | **1 failed, 89 passed** — `test_prepare_builds_typed_projections_without_gold_leakage` |

Every guard the plan calls load-bearing (CLI ordering, declaration forgery rejection,
closed execution gate, gold firewall) is proven by at least one failing new test.

## Item 6 — Label isolation: PASS

R1-owned probe (`r1_probe_label_isolation.py`, independent declaration/documents) →
all assertions passed:

* prepared projection: 40 queries = 32 EVALUATION + 8 DEVELOPMENT, 24 EVALUATION
  positives + 8 absent, 6 per family (fixture), 4 gold events (2 queries × 2 reviewers);
* `prepare_authorized_label_inputs` (`execution.py:1361`) returns `ranker_inputs` whose
  only key is `queries` and whose rows are exactly
  `{query_id, text, query_version, query_version_digest}`; no grade/reviewer/rationale/
  gold text; `gold_excluded_from_ranker=True` (`execution.py:1394-1395`);
* frozen builders are the sole enforcement: 39 queries → `ValueError: expected exactly 40
  queries`; 23 positives → `ValueError: invalid query cardinality`; single reviewer →
  `ValueError: exactly two distinct reviewers required`; grade 3 →
  `AUTHORIZED_HUMAN_GOLD_INVALID` at the loader;
* seam guards: gold on a DEVELOPMENT revision → `AUTHORIZED_GOLD_REVISION_NOT_EVALUATION`;
  unknown revision → `AUTHORIZED_GOLD_REVISION_UNKNOWN`;
* edited query text rotates every one of the 40 version digests; no declared source was
  touched during preparation (spy clean).

No reimplementation of 40/32+8/24 or 2-reviewer rules exists in `execution.py`; the
frozen `labels.build_queries`/`build_gold_events` are called directly.

## Item 7 — Synthetic/media golden path unchanged, `has_authorized_local_input` filename-only: PASS

* `git diff --name-only 8808b3d..c4e2ae3 -- tests/gate0/integration tests/gate0/fixtures
  tests/gate0/media/generated_media.py` → **0 files**.
* Clean clone at `c4e2ae3…`:
  `pytest tests/gate0/integration/test_synthetic_end_to_end.py
  tests/gate0/integration/test_media_end_to_end.py -q` → **11 passed in 10.63s**.
  Those tests still assert report rc 20 / `gate_decision NOT_RUN` / evidence classes
  `SYNTHETIC_FIXTURE` or `MEASURED` with
  `GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS`, `evidence_class_boundary.experiment_result =
  NOT_OBSERVED` and no promotion of synthetic/media to experiment evidence.
* `execution.has_authorized_local_input` (`execution.py:1599-1605`) is
  `return (Path(input_root) / AUTHORIZED_CORPUS_FILE).is_file()` — **filename existence
  only**: no JSON parse, no policy decision, no source access (docstring states this).
* Full suite in the clean clone: **896 passed in 224.04s**.

## Item 8 — Scope discipline + RED→GREEN chronology: FAIL

Cleanliness / scope / secrets (all PASS):

* `git status --porcelain` in the worktree shows only
  `?? docs/agent-runs/run-20261025-gate0-d1-lane-a/reviews/` (this reviewer's own
  untracked artifacts); candidate tree otherwise clean.
* Changed paths are exactly Lane A's exclusive set (`cli.py`, `execution.py`,
  `media_experiment.py`, the four `test_authorized_local_d1_*` files) plus the lane's own
  run-ledger documents under `docs/agent-runs/run-20261025-gate0-d1-lane-a/`. No
  `src/gate0/*` module additions, no other gate/lane files.
* Secret scan over the whole diff
  (`git diff 8808b3d..c4e2ae3 | grep -Ein 'api[_-]?key|secret|password|token|BEGIN (RSA|OPENSSH|PRIVATE)|AKIA'`)
  → no matches.
* Extra (a): `tests/gate0/media/test_authorized_local_d1_declaration.py` is ignored by
  `.gitignore:26: media/`, yet it **is** tracked in the candidate tree
  (`git ls-tree -r c4e2ae3 -- tests/gate0/media/` → blob `3a9fa71f…`; base tree already
  tracked 10 files in that ignored dir) and is present in the `git archive` checkout;
  `pytest --collect-only` on the four new files → **90 tests collected (11+40+24+15)**.
  PASS.

Chronology (FAIL, F1/F2). Measured with a clean clone, checking out each commit:

```
cd /tmp/g0d1-r1-scratch/clone2
# per commit:
git checkout -q <sha>
PYTHONPATH=src:experiments:scripts .venv/bin/python -m pytest tests/gate0 -q -k authorized_local_d1
```

| Commit | Label | Observed |
| --- | --- | --- |
| `90e7fee00` | RED S1 | **11 failed**, 806 deselected — correct RED (missing seams) |
| `52d860916` | GREEN S1 | **11 passed** |
| `8d373432c` | RED S2 | **1 error** — `ImportError: cannot import name 'build_source_manifest_from_declaration'` (collection error; S2 tests never execute) |
| `e60130562` | RED S3 | **1 error** — same S2 collection `ImportError` interrupts collection; S3 tests never execute in a whole-suite run |
| `be06d57ce` | GREEN S2 | whole selection: **27 failed, 48 passed**; S2 file alone: **3 failed, 37 passed** |
| `2e1997d9d` | GREEN S3 | **75 passed** (11+40+24) |
| `55e5e9a00` | RED S4 | **14 failed, 76 passed** (one invariant test passes pre-implementation; disclosed in log) |
| `c4e2ae3af` | GREEN S4 | **90 passed** |

Failing at `be06d57ce` (S2 file),
`pytest tests/gate0/media/test_authorized_local_d1_declaration.py -q`:

* `test_declaration_is_lexical_only_even_when_declared_sources_absent` —
  the test's own guard raises `AssertionError: forbidden source stat:
  …/declared-sources/media` because the final assertion
  `assert not (tmp_path / "declared-sources" / "media").exists()` itself trips the
  forbidden-stat guard;
* `test_digest_is_stable_and_document_sensitive` and
  `test_manifest_observed_seam_requires_matching_declared_identity` —
  `FileNotFoundError` because `_write()` used `root.mkdir(exist_ok=True)` for a missing
  `inputs/` parent.

The fixes (mkdir `parents=True`; listing `sentinel.iterdir() == []` instead of
`.exists()`) are committed **only** in `2e1997d9d`:
`git diff be06d57ce..2e1997d9d -- tests/gate0/media/test_authorized_local_d1_declaration.py`
shows exactly those two edits. The committed `GREEN S2` therefore does not satisfy
"feat commit turns its own tests green".

Consequently the ledger claims are not reproducible from the commits they describe:
`docs/agent-runs/run-20261025-gate0-d1-lane-a/lane-a-ledger.md:105`
("S1+S2 targeted … 51 passed"), `:106` ("Post-S2 full … 857 passed") and
`lane-a-red-green.log` S2 GREEN section ("RESULT: 51 passed", "RESULT: 857 passed") were
observed on a working tree that already contained the later harness fixes. The log does
disclose the interleave in a note ("its test-side harness fixes land here"), but the
reported green counts are still attributed to the wrong commit. F1/F2 are evidence
defects, not product defects — the final tree is green.

## Item 9 — Plan traceability: PASS with defect (F3)

| Requirement | Code | Enforcing tests |
| --- | --- | --- |
| A1 admission refusal before manifest/config/source; no fallback | `cli.py:244-249`, `execution.py:1599` (`has_authorized_local_input`), `:1607` (`authorized_local_refusal`), `:1650-1654` (execute_stage defence-in-depth) | `test_authorized_local_d1_refusal.py` (11) |
| A2 declaration identity/splits/relations/lexical locator, guarded manifest, measured extent (no seconds→FPS) | `media_experiment.py:380` (`load_authorized_local_declaration`), `:457` (`validate_authorized_local_declaration`), `:470` (`build_source_manifest_from_declaration`), `:545` (`validate_measured_window_extent`) | `test_authorized_local_d1_declaration.py` (40) |
| A3 editor queries / human gold seams; ranker gets no gold; frozen builders sole cardinality/reviewer authority | `execution.py:1286`, `:1355`, `:1361` (`prepare_authorized_label_inputs`), `:1394-1395` | `test_authorized_local_d1_label_seams.py` (24) |
| A4 model preconditions / closed gate / decoder capability / deferred SigLIP seam (no load, no fs/import/network) | `execution.py:1445` (`model_preconditions`), `:1491` (`authorized_local_execution_gate_open` → hard-coded `False`), `:1501` (`decoder_capability`), `:1594` (`build_deferred_siglip_seam`) | `test_authorized_local_d1_model_seam.py` (15) |

Defects noted:

* **F3 (medium)** — A3's "24 positives, 6 per family" assertion is **not** performed at
  authorized-label preparation. `labels.build_queries` enforces only 40 total /
  32 eval / 8 dev / 24 positives (`labels.py:36,45`); the per-family rule lives later at
  `evaluation.py:233`. R1 probe confirmed a 7/5 family skew is accepted by
  `prepare_authorized_label_inputs` and only fails at evaluate. The ledger/red-green log
  claim that the 6/family rule is "delegated to `labels.build_queries`" is therefore
  inaccurate. Fail-closed overall (evaluate refuses), but plan A3's preparation-time
  assertion is missing and has no enforcing test.
* **F4 (low)** — A2/A3/A4 seams are not wired into any production dispatch today
  (`grep -rn` finds callers only from tests, plus `validate_authorized_local_declaration`
  from `authorized_local_refusal` and `model_preconditions` from `decoder_capability`).
  Only A1's refusal is wired. This is consistent with D-1/D-3 ("no execution"), but it
  means seam correctness is currently test-only; re-review on wiring is required at D-3.
* **F5 (low)** — `build_source_manifest_from_declaration(*, corpus, observed=())`
  lets a caller supply `observed` rows that set `MEASURED` evidence
  (`media_experiment.py:470+`). It is unwired today; if wired later without a real
  probe/PTS observation this is an evidence-forgery path and must be gated.

Extra items requested by the Lead:

* **(c) model seam separation — acceptable/honest.** `model_preconditions().ready` can be
  `True` for a fully declared model config while
  `authorized_local_execution_gate_open()` is hard-coded `False` (`execution.py:1491`)
  and `decoder_capability()` is always `BLOCKED_PREREQUISITE` (`:1501`) — no config can
  open execution, and tests pin that separation. Recommendation only: "ready" is
  arguably better named `config_complete` to avoid misreading; not a defect.
* **(b) GREEN-commit test-harness edits — no assertion weakening, but see F1.** S1
  GREEN edits (guard prefix keyed on `os.sep`; `forbid_execute_stage` parameter) fixed a
  self-contradictory harness; S2's later edit replaces a self-tripping
  `not …exists()` with `sentinel.iterdir() == []` (stronger). No assertion was loosened
  to earn a green.
* **(d) golden path** — verified in Item 7 (11 integration tests pass; files unchanged).

## Residual risks

1. The D-1 seam set is large (≈1,000 added `src/` lines) for a slice that must not
   execute; most of it is unexercised by production code (F4). Reviewing it at D-3
   wiring time will be a second, non-trivial review.
2. Preparation-time label checks are weaker than plan A3 (F3); a real D-2 query set with
   wrong family distribution is caught only at evaluate, after preparation/side effects.
3. The committed RED/GREEN narrative (`lane-a-red-green.log`, ledger) must not be used as
   chronology evidence until corrected; the true commit-level facts are in this memo's
   Item 8 table.
4. `build_source_manifest_from_declaration` `observed` seam (F5) is the only place in the
   reviewed code where caller data could label itself `MEASURED`; keep it unwired until a
   real observation path exists.

## Reproduce (all commands used, self-contained)

```bash
WT=/Users/yusuf/Repos/video-intelligence-pipeline/.gate0-d1-worktrees/lane-a-p08
PY=/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python
BASE=8808b3de5ea914526833276a0e3fb29439c14ab9; HEAD=c4e2ae3af1ade9f91654dbc51af9e304328c523f

# diff inventory / frozen paths / deletions / signatures
git -C "$WT" diff --name-status $BASE..$HEAD
git -C "$WT" diff --name-only $BASE..$HEAD -- src/gate0/labels.py src/gate0/adapters/siglip_local.py \
  docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md requirements/gate0.lock src/gate0/config.py \
  schemas/gate0 src/gate0/evaluation.py src/gate0/policy.py config/gate0/default.json
git -C "$WT" diff --function-context $BASE..$HEAD -- src/gate0/
git -C "$WT" diff $BASE..$HEAD -- src/gate0/ | grep -c '^-[^-]'     # 5

# full suite in a clean git checkout (archive extraction fails 3 git-dependent tests)
cd /tmp/g0d1-r1-scratch && git clone -q --shared --no-checkout "$WT" clone
cd clone && git checkout -q $HEAD
PYTHONPATH=src:experiments:scripts $PY -m pytest tests/gate0 -q        # 896 passed in 224.04s

# negative cases + label isolation (R1 probes)
cd /tmp/g0d1-r1-scratch/cand
PYTHONPATH=src:experiments:scripts $PY "$WT"/docs/agent-runs/run-20261025-gate0-d1-lane-a/reviews/r1_probe_negative_cases.py
PYTHONPATH=src:experiments:scripts $PY "$WT"/docs/agent-runs/run-20261025-gate0-d1-lane-a/reviews/r1_probe_label_isolation.py

# mutations (baseline + M1..M4 under /tmp/g0d1-r1-scratch/mut/)
# chronology (clean clone2, checkout each sha)
cd /tmp/g0d1-r1-scratch/clone2
for s in 90e7fee00 52d860916 8d373432c e60130562 be06d57ce 2e1997d9d 55e5e9a00 c4e2ae3af; do
  git checkout -q $s
  PYTHONPATH=src:experiments:scripts $PY -m pytest tests/gate0 -q -k authorized_local_d1 | tail -1
done

# golden path
PYTHONPATH=src:experiments:scripts $PY -m pytest \
  tests/gate0/integration/test_synthetic_end_to_end.py \
  tests/gate0/integration/test_media_end_to_end.py -q       # 11 passed in 10.63s
```

Scratch state (`/tmp/g0d1-r1-scratch/{cand,clone,clone2,mut}`) was removed after the
review; only the small probe scripts in this directory are retained. The candidate
worktree, tests, ledger and branch were never modified or committed by R1.
