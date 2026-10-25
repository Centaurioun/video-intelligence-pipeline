# R1 delta re-review — Lane A (P-08) Gate-0 D-1 remediation

- Reviewer: R1 (independent, read-only). Shared task: `task-5` (owner `review-contract`).
- Pinned candidate: `f012550f40fbd46a3add5d2f2a703290661158bf` (branch `lane-a/p08-gate0-d1-source-only-prep-20261025`).
- Base: `8808b3de5ea914526833276a0e3fb29439c14ab9`. Superseded prior candidate: `c4e2ae3af` (reviewed earlier; not re-reviewed as a candidate here).
- Method: all evidence from clean clones (`git clone --shared --no-checkout` → detached `git checkout`) and `git archive` trees under `/tmp`; no test or source command was run against the live candidate worktree, and no candidate file was modified. Probes are the committed reviewer probes re-run from the `f012550f4` archive plus one new F3/S5/S6/S7 probe.
- Environment: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` with `PYTHONPATH=src:experiments:scripts`.
- Chronology: 16 commits from base to HEAD (`git rev-list --count 8808b3de5..HEAD` = 16); tip commit `f012550f4` is docs-only.

## Verdict: **PASS_WITH_FINDINGS**

The prior item-8 FAIL (GREEN commits not green for their own tests) is **resolved**: every GREEN commit passes its own slice's targeted tests at its own commit, with the exact counts claimed. The F3 defect (5/7-per-family query skew not refused at preparation time) is **fixed** and enforced by `prepare_authorized_label_inputs`. S5/S6/S7 add fail-closed declaration/label hardening and an honest `config_complete` / `gate_open` model seam without touching frozen contracts, without new third-party imports, without new source access, and without weakening any test. No item FAILs. Two LOW findings and three INFO notes remain (below).

## Delta scope item table

| # | Scope item | Result | Key evidence |
|---|------------|--------|--------------|
| 1 | Item-8 re-check: per-commit RED→GREEN matrix, independent of ledger; committed HEAD incl. docs commit; `verify-chronology.sh` honest | **PASS** | My matrix matches S1..S7 = 11/40/24/15/51/38/59 GREEN and 11f/COLLECTION_ERROR/24f/14f1p/COLLECTION_ERROR/13f25p/11f48p RED; script really checks out and runs pytest per commit and prints `CHRONOLOGY OK` (rc 0) |
| 2 | Pre-remediation objects; ledger §1.1 accuracy/completeness vs objects | **PASS** (INFO) | `git cat-file -p` parents prove pre-remediation was already R-S2→R-S3→G-S2→G-S3; ledger §1.1 states exactly that and the residual limitation; `git diff --stat c4e2ae3af 2143dbe32` = empty → TREE_IDENTICAL claim true |
| 3 | F3 fix: prep-time 32/24/6-per-family/8/8 cardinality enforcement | **PASS** | `src/gate0/execution.py:1424 _authorized_query_cardinality` (called at `:1455 prepare_authorized_label_inputs`); 7/5, 8/4, 12/6/6/0, 9/9/6 all refused with `AUTHORIZED_QUERY_CARDINALITY_INVALID`; valid 6×4 accepted |
| 4 | S5/S6/S7 content: frozen-contract, imports, source access, label isolation, closed-vocabulary bypass | **PASS** (LOW finding) | diffs are confined to the authorized seam + tests; only internal `gate0.labels`/`gate0.identity`/stdlib imports; S5 manifest keeps every record `NOT_OBSERVED`; S6 closed vocabularies reject strings/None/float; label isolation probe re-run green |
| 5 | No regression: frozen paths, src scope, lock, media test still tracked+collected | **PASS** | frozen-path diff empty; `src/` changed = `cli.py`, `execution.py`, `media_experiment.py`; no added src modules; `requirements/gate0.lock` unchanged; media test tracked (`blob 6d18c047…`) and collected (51) |
| — | Full suite at HEAD | **PASS** | `927 passed in 326.98s`, exit 0 in clean clone (implementer claimed 927 passed; count matches) |
| — | Prior negative case 1 (refuse before source access) re-run | **PASS** | 3 stages rc 20, `BLOCKED_PREREQUISITE`/`NOT_OBSERVED`, `source_access_attempted=false`, 7 blockers, zero declared-source/manifest/config/synthetic/media access |
| — | Prior negative case 2 (forgery/relabel) re-run | **PASS** | forged marker / renamed real-media corpus / relabelled corpus / 15 malformed declarations all rc 20 with `declaration_error`; `execute_stage` raises `AuthorizedLocalError` |
| — | Prior label isolation (item 6) re-run | **PASS** | 40/32/8/24 prepared, 4 gold events, ranker firewall only `queries` rows {query_id,text,query_version,query_version_digest}, `gold_excluded_from_ranker=True` |

## 1. Item-8 re-check — independent matrix

`verify-chronology.sh` (committed at `docs/agent-runs/run-20261025-gate0-d1-lane-a/verify-chronology.sh`) is honest: it requires a clean tracked tree, saves/restores the original ref with a trap, iterates `git rev-list --reverse --topo-order 8808b3de5..HEAD`, maps each commit subject to a slice/kind and its targeted test files, detaches to the commit, and really runs `pytest <files> -q`; it parses `N passed`/`N failed`, classifies the signature (PASS / `COLLECTION_ERROR` / `ASSERTION_FAILURE`), and flags a GREEN that isn't fully green or a RED that passes. It does not read any cached log. (It does not assert the expected counts themselves — see INFO-2.)

Run in a clean clone → rc 0, every row `EXPECTED`, `CHRONOLOGY OK`:

| Commit | Slice | Kind | Result |
|---|---|---|---|
| 90e7fee00 | S1 | RED | 11 failed (ASSERTION_FAILURE) |
| 52d860916 | S1 | GREEN | 11 passed |
| 8d373432c | S2 | RED | rc 2, COLLECTION_ERROR |
| e60130562 | S3 | RED | 24 failed |
| 3e8b06eba | S2 | GREEN | 40 passed |
| 4191400f1 | S3 | GREEN | 24 passed |
| 1b77b84c1 | S4 | RED | 1 passed, 14 failed |
| 2143dbe32 | S4 | GREEN | 15 passed |
| c209430eb | S5 | RED | rc 2, COLLECTION_ERROR |
| b36cf5652 | S5 | GREEN | 51 passed |
| 20d132942 | S6 | RED | 25 passed, 13 failed |
| bf220dfb0 | S6 | GREEN | 38 passed |
| dfdfe6071 | S7 | RED | 48 passed, 11 failed |
| 9de356f07 | S7 | GREEN | 59 passed |

I independently reproduced this per-commit matrix with my own loop (checkout each commit in a second clone; run each new test file separately), not by invoking the script or reading its log. Per-file counts agree exactly, including RED slices where the planned slice's own tests still fail after the preceding GREEN (e.g. `3e8b06eba` S2 GREEN 40 passed with S3 file still 24 failed; expected because S3's implementation lands later). Docs commits `72c3b99b4` and `f012550f4` keep 11/51/43/16 green. There is **no contradiction** with the counts the Lead pinned (S1 11, S2 40, S3 24, S4 15, S5 51, S6 38, S7 59).

## 2. Pre-remediation objects and ledger §1.1/§1.2

Pre-remediation chain, from `git log --format='%h %p %s' 8808b3de5..c4e2ae3af` and confirmed with `git cat-file -p`:

```
c4e2ae3af ← 55e5e9a00 ← 2e1997d9d ← be06d57ce ← e60130562 ← 8d373432c ← 52d860916 ← 90e7fee00 ← 8808b3de5
```

`git cat-file -p` parent lines: `8d373432c`→`52d860916ff497…`, `e60130562`→`8d373432c5ec569…`, `be06d57ce`→`e6013056241294…`, `2e1997d9d`→`be06d57cefca339…`. The pre-remediation series was therefore already interleaved RED S2 → RED S3 → GREEN S2 → GREEN S3. The implementer's and Lead's factual correction is right; the earlier "the re-cut introduced the interleaving" premise was wrong. Ledger §1.1 says exactly this (and that the re-cut did not reorder commits), so §1.1 is accurate.

Ledger §1.1 also claims `git diff --exit-code <pre-remediation candidate> 2143dbe32` was 0. The literal command names a deleted backup branch, so it is no longer runnable (INFO-1), but the underlying claim is independently true: `git diff --stat c4e2ae3af 2143dbe32` prints nothing (rc 0) → the re-cut tip tree is **identical** to the reviewed candidate's tree. `git show --stat be06d57ce` = `src/gate0/media_experiment.py` + the red-green log only, matching §1.1. §1.2's statement that the three S2 test-harness hunks were relocated into the new S2 GREEN is verifiable: at `3e8b06eba`, `tests/gate0/media/test_authorized_local_d1_declaration.py:94` has `root.mkdir(parents=True, exist_ok=True)` and `:148` has `assert [entry.name for entry in sentinel.iterdir()] == []`; both are absent at `be06d57ce`. §1.2 honestly records that R1's earlier wording was corrected twice and supersedes both readings with object-level evidence. §1.1's residual limitation (graph not strictly alternating, but valid TDD at slice granularity) is stated plainly and is correct.

## 3. F3 fix

`src/gate0/execution.py:1417-1421` define `EVALUATION_QUERY_COUNT = 32`, `EVALUATION_POSITIVE_COUNT = 24`, `EVALUATION_ABSENT_COUNT = 8`, `POSITIVE_PER_FAMILY = 6`, `DEVELOPMENT_QUERY_COUNT = 8`; `:1424 def _authorized_query_cardinality(queries)` is called from `:1455 prepare_authorized_label_inputs` on the frozen-builder output immediately after `build_queries(...)` and before `build_gold_events(...)`. Probe (own fixtures): valid 6×4 accepted (40 queries, 4 gold events); positive-family skews 7/5, 8/4, 12/6/6/0 and 9/9/6 all raise `AuthorizedLocalError("AUTHORIZED_QUERY_CARDINALITY_INVALID", ...)` (detail e.g. `family APPEARANCE POSITIVE 7 != 6`); absent queries all in one family are **accepted** (correct — the per-family rule applies only to evaluation positives); direct guard calls reject absent 7/9, development 7, and totals 33. Duplicate `query_id` is refused earlier by the loader (`AUTHORIZED_EDITOR_QUERIES_INVALID`). The totals branches are defence-in-depth (frozen `labels.build_queries` already fixes 40/32/24), so they are not reachable in the normal path but are not wrong. Enforcing tests exist at `tests/gate0/unit/test_authorized_local_d1_label_seams.py:441 test_prepare_rejects_family_positive_skew`, `:449 test_prepare_rejects_absent_and_development_skew`, `:486 test_prepare_accepts_contract_cardinality`, plus `:464 test_query_cardinality_guard_reports_precise_counts` / `:482 test_query_cardinality_guard_accepts_the_contract_set`. F3 is fixed and covered.

## 4. S5/S6/S7 content review

`git diff 2143dbe32 9de356f07 -- src/gate0/`: only `execution.py` (import `CANONICAL_TIME_DOMAINS as LABEL_TIME_DOMAINS`; label-input/query-cardinality code; model-seam rename) and `media_experiment.py` (manifest projection hardening + declaration quota/locator rules). No `_stage_*`, `_load_inputs`, `measure_revision`, `measure_corpus`, `_require_source_provenance` or `load_media_corpus` changes; `git diff --stat c4e2ae3af f012550f4 -- src/gate0/cli.py` is empty, so the CLI refusal ordering is untouched.

- **S5** (`media_experiment.py:483 build_source_manifest_from_declaration`): plain projection emits three `NOT_OBSERVED` records with `byte_count`/`content_sha256` left `None`; caller-supplied "observed" rows cannot promote anything — `MEASURED` → `AUTHORIZED_CORPUS_OBSERVED_EVIDENCE_CLASS_NOT_OBSERVED`, unknown field → `AUTHORIZED_CORPUS_OBSERVED_FIELD_UNKNOWN`, undeclared identity → `AUTHORIZED_CORPUS_OBSERVED_IDENTITY_UNDECLARED`; valid observed identity is accepted but the returned records are identical to the no-observation projection. Declaration quota (`AUTHORIZED_CORPUS_DECLARATION_TOO_LARGE` at 2 MiB) and locator hardening (backslash/control characters → `AUTHORIZED_CORPUS_LOCATOR_INVALID`) hold.
- **S6** (`execution.py:1406 load_human_gold`): closed vocabularies for `evidence_class`, `review_status`, `refinement_eligibility`, `time_domain` refuse unknown strings and `None`/float values with the canonical `AUTHORIZED_HUMAN_GOLD_*_UNKNOWN` reasons; `adjudicated_grade`, `origin`, `precision` reject wrong types; label-input quota (`AUTHORIZED_LABEL_INPUT_TOO_LARGE` at 2 MiB) fails closed before JSON parse. One gap: unhashable JSON values (`[]`/`{}`) in a frozenset-membership field raise a raw `TypeError` instead of `AuthorizedLocalError` (LOW-1).
- **S7** (`execution.py:1540 model_preconditions`): result is `{config_complete, gate_open, blockers, model_identity, weights_digest, processor_digest, dimension, runtime_precision, decode_pixels}` — the ambiguous `ready` key is gone. Default config: `config_complete=False`, `gate_open=False`, six blockers. Fully declared model config: `config_complete=True`, `gate_open=False`, `blockers=[]`; `authorized_local_execution_gate_open(...)` is still hard-coded `False`; `decoder_capability(...)` stays `BLOCKED_PREREQUISITE` (complete + `decode_pixels=True` adds `DECODE_PIXELS_NOT_AUTHORIZED`); `DeferredSiglipSeam.load()` raises `RuntimeError("AUTHORIZED_LOCAL_MODEL_LOAD_NOT_AUTHORIZED")`. `torch`/`transformers` are not imported. Config completeness is clearly separated from authorization.
- **Imports**: no new third-party imports anywhere in base..HEAD `src/` (`dataclasses`, `typing`, `hashlib`, and internal `gate0.identity`/`gate0.labels` only). No new file-system or media access was added: the only new file reads are the declaration JSON and the editor-queries/human-gold JSON inputs, both explicitly scoped by D-1.
- **Label isolation** re-verified on the new HEAD: `prepare_authorized_label_inputs` returns `ranker_inputs` = `ranking_inputs(queries)` only (40 rows of `{query_id,text,query_version,query_version_digest}`), `gold_excluded_from_ranker=True`; the frozen builders remain the sole cardinality/reviewer/adjudication authority (39 queries, 23 positives, one reviewer, grade 3 all refused by `labels.*`). Test diff contains no weakened assertions: the five removed lines are the old `ready` assertions and the old MEASURED-promotion test, replaced by stricter `config_complete`/`gate_open`/`"ready" not in result` and by refusal + identity-preservation assertions.

## 5. No-regression checks

- Frozen/contract paths empty: `git diff --name-only 8808b3de5 f012550f4 -- src/gate0/labels.py src/gate0/adapters/siglip_local.py src/gate0/config.py src/gate0/evaluation.py src/gate0/policy.py requirements/gate0.lock config/gate0/default.json docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md schemas/gate0` → no output (`requirements/gate0.lock` unchanged).
- Source scope: `git diff --name-status 8808b3de5 f012550f4 -- src/` → M `cli.py`, M `execution.py`, M `media_experiment.py` only; no new modules under `src/gate0/`; no file deletions (`--diff-filter=D` empty).
- Media test force-add survived: `git ls-tree -r f012550f4 -- tests/gate0/media/test_authorized_local_d1_declaration.py` → `100644 blob 6d18c047…`; `git check-ignore -v --no-index` matches `.gitignore:26:media/` yet the tracked file wins; collected 51 tests. Extra item (a) PASS.
- Docs-only tip: `git diff --name-only 72c3b99b4 f012550f4` = only `lane-a-ledger.md`; `f012550f4` touches nothing else.
- Golden path unchanged: `tests/gate0/integration/test_synthetic_end_to_end.py` and `tests/gate0/integration/test_media_end_to_end.py` are not in the diff, and the full suite (927 passed) includes their NOT_RUN/exit-20 evidence-class assertions. Extra item (d) PASS.
- Full suite: clean clone at `f012550f4` → `927 passed in 326.98s`, exit 0; 121 new tests collected (11/51/43/16).
- Candidate worktree remained at `f012550f4` with `git status --porcelain` empty before this memo was written.

## Findings

**LOW-1 — unhashable JSON values in closed-vocabulary fields raise raw `TypeError`.** `src/gate0/execution.py:1406 load_human_gold` does `value in LABEL_EVIDENCE_CLASSES` / `LABEL_TIME_DOMAINS` / review-status sets; `[]` or `{}` are valid JSON but unhashable, so e.g. `evidence_class: []` raises `TypeError: cannot use 'list' as a set element`, not `AuthorizedLocalError`. Same for `time_domain` (`[]`, `{}`) and `review_status` (`[]`). Reproduction: `load_human_gold(path)` on a row with `"evidence_class": []`. Impact: fail-closed (never accepted, no evidence produced) but it escapes the seam's error contract and would surface as an unhandled exception to any caller of `prepare_authorized_label_inputs`. Fix: type-check `isinstance(value, str)` before set membership.

**LOW-2 — declaration `policy` is not validated for local-only.** `src/gate0/media_experiment.py:448` stores `policy` via `_authorized_mapping(document.get("policy"), "policy")` without checking `local_only is True` or a closed key set. Probe: `{"local_only": false}`, `{"local_only": "true"}` and `{"local_only": true, "cloud": true}` all load successfully (missing `policy` does refuse with `AUTHORIZED_CORPUS_SCHEMA_MISMATCH: policy must be an object`). Plan A2 lists "local-only policy" among the declaration checks; today the field is carried but not enforced. Impact: no evidence/authenticity impact — loading the declaration grants nothing, every stage still refuses, and the real-path policy check remains in `_stage_evaluate` config handling — but a declaration that claims non-local policy should be refused at load time for honesty. Recommended follow-up (small, Lane A scope).

**INFO-1 — ledger §1.2's literal proof command is no longer runnable.** It cites `git diff --exit-code backup/pre-remediation-c4e2ae3a 2143dbe32`; that backup branch was deleted. The claim itself is true and independently verified via `git diff --stat c4e2ae3af 2143dbe32` (empty). Suggest the ledger record the object-level command it can still rely on.

**INFO-2 — `verify-chronology.sh` classifies RED leniently.** A RED commit is accepted as `EXPECTED` for any non-PASS signature; it does not require the per-slice expectation (collection error vs assertion failure) or the expected counts. In practice the observed signatures match the expectation exactly, but the script cannot catch a regression that turns an intended assertion-failure RED into a collection-error RED. Not a defect for this review; a tightening opportunity.

**INFO-3 — script environment portability.** `verify-chronology.sh` defaults `PYTHON` to an absolute local venv path (`/Users/yusuf/…/.venv/bin/python`), overridable via the `PYTHON` env var. Acceptable for a lane-local reproducibility tool; noted because the path is machine-specific.

## Residual risks

- LOW-1 and LOW-2 above are the only behavioral gaps found; both are fail-closed and below the artifact/authenticity boundary.
- `decoder_capability` contains a `"READY"` branch that is unreachable today because the gate is hard-coded closed; it remains a latent string that must never be reachable without a real D-3 authorization.
- The `Torch` presence in the venv (2.14.1, never imported by `src/gate0`) means a future accidental import would silently succeed; the no-import property is test-enforced (`test_model_preconditions_never_report_authorized` with a hostile environment), not environment-enforced.
- Dependency pins were not independently verifiable offline (ledger §4 records this honestly as `BLOCKED_DEPENDENCY_VERIFICATION`; no network was attempted, consistent with D-1).

## Commands used (representative)

```bash
cd /tmp/g0d1-r1-delta/clone2 && git checkout -q f012550f4
bash docs/agent-runs/run-20261025-gate0-d1-lane-a/verify-chronology.sh           # rc 0, CHRONOLOGY OK
for sha in $(git rev-list --reverse --topo-order 8808b3de5..f012550f4); do … done  # per-commit matrix
git log --format='%h %p %s' 8808b3de5..c4e2ae3af && git cat-file -p <sha>       # pre-remediation objects
git diff --stat c4e2ae3af 2143dbe32                                             # empty → tree identity
git diff --name-only 8808b3de5 f012550f4 -- <frozen paths>                       # empty
git diff --name-status 8808b3de5 f012550f4 -- src/                              # 3 modified files
git ls-tree -r f012550f4 -- tests/gate0/media/test_authorized_local_d1_declaration.py
PYTHONPATH=src:experiments:scripts .venv/bin/python -m pytest tests/gate0 -q     # 927 passed
git archive f012550f4 | tar -x -C /tmp/g0d1-r1-scratch/cand && \
  PYTHONPATH=src:experiments:scripts .venv/bin/python …/reviews/r1_probe_negative_cases.py
PYTHONPATH=src:experiments:scripts .venv/bin/python …/reviews/r1_probe_label_isolation.py
PYTHONPATH=src:experiments:scripts .venv/bin/python /tmp/g0d1-r1-delta/probes/delta_probe.py
```

Scratch (removable): `/tmp/g0d1-r1-delta/{clone,clone2,neg_head.json,label_head.json,delta_probe.json,probes/delta_probe.py}`, `/tmp/g0d1-r1-scratch/cand`.
