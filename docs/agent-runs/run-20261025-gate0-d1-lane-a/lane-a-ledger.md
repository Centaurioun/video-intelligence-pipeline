# Lane A (G0-D1-A / P-08) — Gate-0 D-1 source-only preparation ledger

| Field | Value |
| --- | --- |
| Lane | Lane A (G0-D1-A / P-08), sole writer |
| Authority | D-1 "source-only preparation" decision `docs/decisions/2026-10-25-gate0-d1-source-only-preparation-approved.md`; plan `docs/superpowers/plans/2026-10-25-gate0-d1-source-only-preparation.md` (A0–A4); contract `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline/.gate0-d1-worktrees/lane-a-p08` |
| Branch | `lane-a/p08-gate0-d1-source-only-prep-20261025` |
| Base SHA | `8808b3de5ea914526833276a0e3fb29439c14ab9` |
| Pre-remediation candidate | `c4e2ae3af1ade9f91654dbc51af9e304328c523f` (reviewed by R1/R2; superseded by the R1 re-cut in §1.2) |
| HEAD | docs-correction commit (immediate child of `72c3b99b4`) — its exact SHA is what `git rev-parse HEAD` returns on `lane-a/p08-gate0-d1-source-only-prep-20261025` and is reported verbatim in the R1 handoff; a commit cannot write its own SHA into its own tree |
| Code candidate HEAD | `be91d5a4e` (last source/test commit; unchanged by the docs commits) |
| Python | `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` (3.14.9, pytest 8.3.3) |
| Write scope | `src/gate0/{cli,execution,media_experiment}.py`; `tests/gate0/unit/test_authorized_local_d1_*.py`; `tests/gate0/media/test_authorized_local_d1_*.py`; this ledger, the RED/GREEN log, the chronology script and the two reviewer memo directories |
| Status | Source-only preparation complete; real execution remains `NOT_AUTHORIZED` |

## 1. Commit chronology (post-rebase, RED→GREEN per slice)

Every commit below is verified **at its own commit** by
`bash docs/agent-runs/run-20261025-gate0-d1-lane-a/verify-chronology.sh`, which checks the
commit out in this worktree, runs that slice's targeted test file(s), records the pytest
result, and restores the worktree (`trap`). Command used at each commit:

```
PYTHONPATH=src:experiments:scripts /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
  -m pytest <slice test file(s)> -q
```

| SHA | Slice | Kind | Targeted test file(s) | At-commit result | Signature class |
| --- | --- | --- | --- | --- | --- |
| `90e7fee00` | S1 admission refusal | RED | `tests/gate0/unit/test_authorized_local_d1_refusal.py` | 11 failed | `ASSERTION_FAILURE` |
| `52d860916` | S1 admission refusal | GREEN | same | 11 passed | `PASS` |
| `8d373432c` | S2 declaration identity | RED | `tests/gate0/media/test_authorized_local_d1_declaration.py` | collection error | `COLLECTION_ERROR` |
| `e60130562` | S3 label seams | RED | `tests/gate0/unit/test_authorized_local_d1_label_seams.py` | 24 failed | `ASSERTION_FAILURE` |
| `3e8b06eba` | S2 declaration identity | GREEN | media declaration test | 40 passed | `PASS` |
| `4191400f1` | S3 label seams | GREEN | label-seam test | 24 passed | `PASS` |
| `1b77b84c1` | S4 model seam | RED | `tests/gate0/unit/test_authorized_local_d1_model_seam.py` | 14 failed, 1 passed | `ASSERTION_FAILURE` |
| `2143dbe32` | S4 model seam | GREEN | model-seam test | 15 passed | `PASS` |
| `c209430eb` | S5 evidence honesty | RED | media declaration test | collection error | `COLLECTION_ERROR` |
| `b36cf5652` | S5 evidence honesty | GREEN | media declaration test | 51 passed | `PASS` |
| `20d132942` | S6 closed vocabularies | RED | label-seam test | 13 failed, 25 passed | `ASSERTION_FAILURE` |
| `bf220dfb0` | S6 closed vocabularies | GREEN | label-seam test | 38 passed | `PASS` |
| `dfdfe6071` | S7 prep cardinality / honesty | RED | label-seam + model-seam tests | 11 failed, 48 passed | `ASSERTION_FAILURE` |
| `9de356f07` | S7 prep cardinality / honesty | GREEN | label-seam + model-seam tests | 59 passed | `PASS` |
| `e8efcc6be` | S8 gold non-string vocab values (R2 F-D1 / R1 LOW-1) | RED | label-seam test | 16 failed, 51 passed | `ASSERTION_FAILURE` |
| `074afd2c4` | S8 gold non-string vocab values | GREEN | label-seam test | 67 passed | `PASS` |
| `2f7740b47` | S9 observed byte_count provenance (R2 F-D2) | RED | media declaration test | 1 failed, 55 passed | `ASSERTION_FAILURE` |
| `d8f1e2ba8` | S9 observed byte_count provenance | GREEN | media declaration test | 56 passed | `PASS` |
| `67378f65e` | S10 declaration local-only policy (R1 LOW-2) | RED | media declaration test | 7 failed, 59 passed | `ASSERTION_FAILURE` |
| `be91d5a4e` | S10 declaration local-only policy | GREEN | media declaration test | 66 passed | `PASS` |

### 1.1 Slice adjacency (factual order, pre- and post-re-cut)

The rows above are **not** strictly `RED, GREEN, RED, GREEN`. Both the pre-remediation
series and the current branch order the S2/S3 slices as:

```
current:         90e7fee00 R-S1 -> 52d860916 G-S1 -> 8d373432c R-S2 -> e60130562 R-S3
                 -> 3e8b06eba G-S2 -> 4191400f1 G-S3 -> (S4..S10 RED/GREEN pairs)
                 -> docs commits

pre-remediation: 90e7fee00 R-S1 -> 52d860916 G-S1 -> 8d373432c R-S2 -> e60130562 R-S3
                 -> be06d57ce G-S2 -> 2e1997d9d G-S3 -> 55e5e9a00 R-S4 -> c4e2ae3a G-S4
```

Both orders are recoverable from the repository objects and reflog, e.g.
`git log --format='%h %p %s' 8808b3de..c4e2ae3a` (the pre-remediation chain) and
`git log --format='%h %p %s' 8808b3de..HEAD` (the current chain).

Facts about how this order arose:

* In the original session the S2 and S3 test files were both authored before their
  implementations landed; the S2 GREEN commit (`be06d57ce`, only
  `src/gate0/media_experiment.py` + log) was created after the S3 RED commit
  (`e60130562`), so the pre-remediation graph already had RED S2 -> RED S3 -> GREEN S2
  -> GREEN S3.
* The R1 re-cut did **not** introduce the interleaving and did not reorder commits: it
  ran `git rebase -i <base>` with `edit` on the S2 GREEN commit (`be06d57ce`) and applied
  the three relocated S2 test-harness hunks on
  `tests/gate0/media/test_authorized_local_d1_declaration.py` at that stop. Because that
  commit is a descendant of both RED commits, amending it rewrote only S2 GREEN and the
  commits after it; `8d373432c` and `e60130562` keep their exact SHAs, parents and trees,
  so the inherited adjacency is preserved unchanged.
* Unchanged by the re-cut: every slice's RED commit precedes **its own** GREEN commit
  (S1, S2, S3, S4, S5, S6, S7); every GREEN passes its own slice's targeted tests at its
  own commit (the matrix above, reproducible with `verify-chronology.sh`); and
  `git diff --exit-code <pre-remediation candidate> 2143dbe32` was 0, i.e. the re-cut
  moved commit boundaries only and changed no content.
* Residual limitation, stated plainly: the branch graph is not strictly
  RED, GREEN, RED, GREEN — it is RED S2, RED S3, GREEN S2, GREEN S3. That is still valid
  TDD evidence at slice granularity (each slice's failing test predates that slice's
  implementation commit, and the matrix proves the at-commit pass/fail state for every
  slice), but a reviewer looking for a pairwise alternating graph will not find one.

### 1.2 R1 chronology re-cut (item 8 FAIL → resolved)

The pre-remediation series had three S2 test-harness hunks in the S3 GREEN commit
(`root.mkdir(parents=True, exist_ok=True)`, `sentinel = _guard_declared_sources(...)`,
`assert [entry.name for entry in sentinel.iterdir()] == []`). Those three hunks were
relocated into the S2 GREEN commit via `git rebase -i` (`edit <S2 GREEN>`, checkout the
hunks, amend, continue). RED commits and final tree were untouched:

Verified immediately after the re-cut, with the branch tip then at `2143dbe32` (the
last replayed S1–S4 commit, before the later S5–S7 content slices existed):

```
$ git diff --exit-code backup/pre-remediation-c4e2ae3a 2143dbe32 ; echo $?
0
```

=> `TREE_IDENTICAL` to the reviewed candidate `c4e2ae3` at the re-cut point; only commit
boundaries moved. The later S5–S7 commits intentionally add new source/tests on top.
The backup branch was deleted after this proof was recorded. The per-commit matrix above
is reproducible offline with the committed script.

R1's item-8 re-check was performed against the corrected §1.1 wording in this commit: the
earlier version wrongly claimed the S2/S3 interleaving was "unchanged from the
pre-remediation series" while a subsequent R1 reading asserted the opposite (that the
re-cut introduced it). Both are superseded here by the object-level evidence above
(`8d373432c -> e60130562 -> be06d57ce -> 2e1997d9d` pre-remediation).

## 2. Slices and deliverables

| Slice | Deliverable (all additive except the S7 key rename) |
| --- | --- |
| S1 | Refusal admission before any manifest/config/source access: `media_experiment.AUTHORIZED_*` constants, `AuthorizedLocalError`, declaration loader, pending-evidence blockers; `execution.has_authorized_local_input` (filename existence only), `authorized_local_refusal` (never raises), `execute_stage` first-line defence-in-depth; `cli.main` refusal block ordered before `run_manifest.json`/config/dispatch. |
| S2 | `load_authorized_local_declaration` lexical validation (schema/kind, forged generated-fixture markers, locators, duplicate identity, split groups, relations, window/stream counts, placeholder provenance); `build_source_manifest_from_declaration`; `validate_measured_window_extent` (exact rational ticks, never `seconds × nominal_fps`). |
| S3 | `load_editor_queries` (`gate0.editor-queries.v1`), `load_human_gold` (`gate0.human-gold.v1`), `prepare_authorized_label_inputs` projecting typed records via the **frozen** `labels.build_queries` / `labels.build_gold_events`; gold only for declared EVALUATION revisions; `ranker_inputs` carries no gold. |
| S4 | `model_preconditions` (config-only, deterministic, no import/env/filesystem probing), `authorized_local_execution_gate_open` (always False under D-1), `decoder_capability` (closed, `DECODE_PIXELS_NOT_AUTHORIZED`), frozen `DeferredSiglipSeam` whose `.load()` raises `AUTHORIZED_LOCAL_MODEL_LOAD_NOT_AUTHORIZED`. |
| S5 (R2 F2, R2 R1) | Manifest is a pure declaration projection: always `NOT_OBSERVED`; observation may only cross-check declared identity (`_OBSERVED_FIELD_UNKNOWN`, `_EVIDENCE_CLASS_NOT_OBSERVED`, `_IDENTITY_UNDECLARED`); locators reject backslash/control characters; declaration size quota 2 MiB before parse. |
| S6 | Human-gold optional fields validated against the frozen `schemas/gate0/gold_events.json` closed vocabularies; label-input size quota 2 MiB before parse. |
| S7 (R1 F3, honesty) | Prep-time query cardinality guard: 32 EVALUATION / 24 positive at 6 per family / 8 absent / 8 DEVELOPMENT, raising `AUTHORIZED_QUERY_CARDINALITY_INVALID` with precise counts after the frozen builders; `model_preconditions` reports `config_complete` + `gate_open` (no `ready`, config completeness is not authorization). |
| S8 (R2 F-D1, R1 LOW-1) | Human-gold closed-vocabulary checks are type-gated: `isinstance(value, str)` before set membership, so valid-but-unhashable JSON (`["MEASURED"]`, `{"a":1}`, `[]`, `{}`) and numbers/`None` raise the canonical `AUTHORIZED_HUMAN_GOLD_*_UNKNOWN` reason instead of a raw `TypeError`. |
| S9 (R2 F-D2) | Observed-seam provenance: the `byte_count` cross-check is covered (mismatch → `AUTHORIZED_CORPUS_OBSERVED_IDENTITY_MISMATCH`) and exact (`bool`/`float` are not integers even when `True == 1`/`10.0 == 10`); records stay pure declaration projections (`NOT_OBSERVED`, declared `byte_count`/`content_sha256` only). Kills R2 mutation M4. |
| S10 (R1 LOW-2) | Declaration `policy` is enforced as exactly `{"local_only": true}`: extra keys refuse with `AUTHORIZED_CORPUS_POLICY_KEY_UNKNOWN` (sorted-first), missing/false/non-bool `local_only` refuses with `AUTHORIZED_CORPUS_POLICY_NOT_LOCAL_ONLY`. |

New tests (160 total): `test_authorized_local_d1_refusal.py` (11),
`test_authorized_local_d1_declaration.py` (66), `test_authorized_local_d1_label_seams.py`
(67), `test_authorized_local_d1_model_seam.py` (16). S8 adds 24 cases, S9 5, S10 10.

## 3. Review dispositions

### R1 contract review (`PASS_WITH_FINDINGS`, candidate `c4e2ae3`)

| R1 item | Disposition after remediation |
| --- | --- |
| 1 Additivity | PASS, unchanged (no `_stage_*`/`_load_inputs` rewrite, no new modules) |
| 2 Frozen contracts untouched | PASS, unchanged; final gate 3 re-proves it |
| 3 Negative case 1 (refuse before source access) | PASS, unchanged |
| 4 Negative case 2 (forgery never becomes evidence) | PASS; strengthened by S5 (observation can never promote evidence state) |
| 5 Test efficacy (mutation) | PASS, unchanged; S5/S6/S7 add their own failing-first tests |
| 6 Label isolation | PASS, unchanged; S7 adds the missing 6-per-family assertion |
| 7 Synthetic/media golden path preserved | PASS, unchanged |
| 8 Scope discipline + chronology | **FAIL → RESOLVED**: §1.2 re-cut makes S2 GREEN green for its own tests and makes every post-S2 count reproducible from its commit; `verify-chronology.sh` reproduces the matrix offline |
| 9 Plan traceability A1–A4 | PASS with defect **F3 → FIXED**: S7a asserts 32/24/6-per-family/8/8 at preparation and refuses skew with a precise detail (labels.py has no family rule; the earlier ledger wording is corrected) |

### R2 security review (`PASS_WITH_FINDINGS`, candidate `c4e2ae3`)

| R2 item | Disposition after remediation |
| --- | --- |
| 1 Zero-precondition source access / fail-closed ordering | PASS, unchanged |
| 2 No model/network surface added | PASS, unchanged; S4 keeps `sys.modules` free of torch/transformers |
| 3 Dependency honesty | PASS; see §4 |
| 4 Secrets / path leakage | PASS (F3 informational: absolute local paths in run transcripts pre-exist in `docs/agent-runs/**`; no credential) |
| 5 Evidence-class honesty | PASS, hardened by **F2 → FIXED** in S5a |
| 6 Path/identity defenses | PASS, hardened by S5b (backslash/control-character locators) |
| 7 Blocker explicitness | PASS, unchanged |
| 8 Adversarial mutation (six killed) | PASS, unchanged |
| 9 Scope / process / chronology | FAIL (docs only, F1) → **RESOLVED** by the §1.2 re-cut + reproducible chronology script (§1) |

R2 informational items: `R1` declaration size quota → added in S5c (2 MiB, before parse);
`R2` hard-coded closed gate → intentional, mutation-tested; `R3` remote push status →
this lane never pushes (Lead owns remote work).

### Delta reviews on `f012550f4` (R1 / R2) and R2 LOW closure

Both delta reviews returned `PASS_WITH_FINDINGS`; the three LOW findings are closed by
S8–S10 rather than merely documented.

| Finding | Reviewer | Disposition |
| --- | --- | --- |
| item 8 (GREEN commits not green for their own tests) | R1 delta | **PASS** — re-verified via `verify-chronology.sh` (all slices EXPECTED) |
| F3 query-cardinality skew | R1 delta | **PASS** — S7 guard verified (7/5, 8/4, 12/6/6/0, 9/9/6 refused) |
| F1 ledger non-reproducibility | R2 delta | **PASS** — matrix regenerated from the committed verifier |
| F2 manifest evidence honesty | R2 delta | **PASS** — S5 declaration projection holds |
| LOW-1 / F-D1 unhashable values raise raw `TypeError` | R1 / R2 delta | **CLOSED by S8** — `isinstance(str)` gate, canonical reason codes |
| LOW-2 declaration `policy` not enforced local-only | R1 delta | **CLOSED by S10** — exactly `{"local_only": true}` |
| F-D2 `byte_count` provenance uncovered; mutation M4 survives | R2 delta | **CLOSED by S9** — mismatch + exactness + declaration-only projection tests; M4 now killed |

R2 mutation M4 ("copy observed `byte_count` into the record + drop the byte mismatch
check") was re-applied in a throwaway `git archive` copy under `/tmp/g0d1-r2-m4` and is now
killed by two independent tests:

```
$ cd /tmp/g0d1-r2-m4
$ PYTHONPATH=src:experiments:scripts /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
    -m pytest tests/gate0/media/test_authorized_local_d1_declaration.py -q
2 failed, 54 passed
FAILED …::test_manifest_refuses_observed_byte_count_mismatch
FAILED …::test_manifest_refuses_observed_byte_count_of_inexact_type
```

S9's RED additionally pinned an exactness gap found while writing the F-D2 tests:
Python equality (`True == 1`, `10.0 == 10`) let a boolean/float observation cross-check an
exact integer declaration. S9 GREEN makes the observed identity cross-check exact
(`isinstance(int)` with `bool` excluded for `byte_count`, `isinstance(str)` for
`content_sha256`); the record projection is unchanged (still declaration-only,
`NOT_OBSERVED`).

## 4. Dependency honesty

`requirements/gate0.lock` is unchanged (`pytest==8.3.3` only):

```
$ git diff --stat 8808b3de..HEAD -- requirements   # (empty)
```

**BLOCKED_DEPENDENCY_VERIFICATION: offline artifact/pin verification not possible under
D-1; no dependency downloads authorized.** No installs, no network, no registry access
were attempted or performed by this lane. Locally observable runtime evidence only:
venv pytest 8.3.3 / jsonschema 4.26.0 / numpy 2.5.3 / pillow 12.3.0; torch 2.14.1 present
in the shared venv but never imported by `src/gate0`; transformers absent; no
`*.safetensors` or model directory in the worktree. CI may install its own extras; this
lane's verification used only the existing venv.

## 5. Verification evidence

| Gate | Command | Result |
| --- | --- | --- |
| Full Gate-0 suite | `PYTHONPATH=src:experiments:scripts /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest tests/gate0 -q` | `966 passed in 277.47s (0:04:37), 0 failed` (927 before R2 remediation + 39 new) |
| New tests only | same, four `test_authorized_local_d1_*` files | `160 passed` (refusal 11, declaration 66, label seams 67, model seam 16) |
| Chronology | `bash docs/agent-runs/run-20261025-gate0-d1-lane-a/verify-chronology.sh` | 20 rows (S1–S10), every GREEN `PASS`, every RED expected signature, `CHRONOLOGY OK`, rc 0 — reproducible offline from the committed script |
| Workspace verifier (candidate) | `bash scripts/verify-workspace.sh` at the code candidate `be91d5a4e` | same 4 pre-existing FAILs as base (branch-not-main, python compile, reference-pack integrity, prototype `.env.local`); secret scan PASS; `DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER`; no new FAIL |
| Workspace verifier (base control) | same script in detached base worktree `/tmp/g0d1-base-verify` @ `8808b3de` | identical 4 FAILs at base → pre-existing, not lane-caused |
| Frozen paths | `git diff --name-only 8808b3de..HEAD -- src/gate0/labels.py src/gate0/adapters/siglip_local.py src/gate0/config.py src/gate0/evaluation.py src/gate0/policy.py requirements/gate0.lock config/gate0/default.json schemas/gate0 docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` | empty |
| `src/` scope | `git diff --name-only 8808b3de..HEAD -- src/` | only `src/gate0/cli.py`, `src/gate0/execution.py`, `src/gate0/media_experiment.py` |
| Import surface | `git grep -nE 'torch\|transformers\|hf_hub\|urllib\|requests\|socket' -- src/gate0` | only pre-existing frozen lines (`adapters/siglip_local.py` lazy `transformers`/`torch` inside `load_cpu`, `egress.py` `urllib.parse`) + docstrings; no new imports |

## 6. Explicit non-claims (D-1 boundary)

* No real media/source path was opened, stat'ed, hashed, decoded, indexed or touched; the
  only file this lane stats/reads is the operator-provided declaration/label JSON and the
  tests' synthetic fixtures.
* No model weight was downloaded, loaded or inspected; no torch/transformers import; no
  decoder or SigLIP adapter was constructed.
* No network, PyPI, provider or cloud call was made; no outbound socket was created.
* No Gate-0 verdict, PASS or verdict token was produced. Real-media path remains
  `NOT_RUN`; evidence state for every authorized-local artifact is `NOT_OBSERVED`;
  `execution_authorized` is false and the D-3 gate is closed.
* The synthetic/generated 10-stage path retains its original `NOT_RUN`/exit-20 behavior
  and `generated_synthetic_media_not_experiment_evidence` corpus kind; the authorized
  path is additive and never falls back to it.
