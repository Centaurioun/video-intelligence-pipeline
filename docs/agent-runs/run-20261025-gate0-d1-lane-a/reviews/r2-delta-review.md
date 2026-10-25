# R2 delta security review — Lane A (P-08) D-1 remediation (S5–S7 + R1 re-cut)

Reviewer: R2 (independent security / data-provenance / fail-closed-ordering)
Shared task: `task-6`
Mode: read-only review; all adversarial work in a throwaway copy under `/tmp/g0d1-r2-scratch`; nothing committed or pushed.

| Field | Value |
| --- | --- |
| Branch | `lane-a/p08-gate0-d1-source-only-prep-20261025` |
| Base | `8808b3de5ea914526833276a0e3fb29439c14ab9` |
| Pinned review HEAD | `f012550f40fbd46a3add5d2f2a703290661158bf` (docs correction) |
| Code candidate | `9de356f07` (last source/test commit) |
| Superseded candidate | `c4e2ae3af` (old R2 memo `r2-security-review.md`, PASS_WITH_FINDINGS) |
| Worktree state | `git status --porcelain` empty at start; after probes only other reviewers' untracked memos |

## Verdict

**PASS_WITH_FINDINGS** — the two carry-over findings from the superseded review are closed, every delta re-attack fails closed, and six of six named mutations plus the new S5/S6/S7 tests behave as claimed. Two LOW-severity findings remain (unhashable-value error type in the human-gold loader; one mutation survival in the observed-seam test strength). Neither produces evidence, opens the gate, or touches a declared source.

| # | Item | Verdict |
| --- | --- | --- |
| 1 | F2 manifest evidence honesty (`build_source_manifest_from_declaration`) | **PASS** (F2 closed) |
| 2 | S6 human-gold closed vocabularies + label quota | **PASS_WITH_FINDINGS** (F-D1 LOW) |
| 3 | S5 declaration hardening (quota, locators, symlink/dir/unreadable) | **PASS** |
| 4 | Item-1 zero-precondition ordering regression | **PASS** |
| 5 | S7 gate honesty / no exit-0 or READY path | **PASS** |
| 6 | Mutation testing of new tests | **PASS_WITH_FINDINGS** (F-D2 LOW) |
| 7 | Hygiene for PR (deps/lock/config, secrets, paths, status) | **PASS** |
| — | F1 (superseded ledger non-reproducibility) | **PASS** (resolved; chronology now reproducible) |

## 1. F2 closure — manifest is a declaration projection

`src/gate0/media_experiment.py:483-574` rebuilds records only from declaration fields:

```python
"byte_count": revision.declared_byte_count,
"content_sha256": revision.declared_content_sha256,
"evidence_state": AUTHORIZED_EVIDENCE_CLASS,   # "NOT_OBSERVED"
```

The old `record["evidence_state"] = str(observation.get("evidence_state", "MEASURED"))` is gone. Probe (`/tmp/g0d1-r2-scratch/probe_a.py`, 37/37 checks, 0 failed):

| Attack | Observed result |
| --- | --- |
| Lead's forgery: undeclared corpus + `{"byte_count": 999, "content_sha256": "a"*64, "evidence_state": "MEASURED"}` | `AUTHORIZED_CORPUS_OBSERVED_EVIDENCE_CLASS_NOT_OBSERVED: rev_eval_a: 'MEASURED'` |
| observed `byte_count` where declaration has none | `AUTHORIZED_CORPUS_OBSERVED_IDENTITY_UNDECLARED: rev_eval_a: byte_count` |
| observed `content_sha256` where declaration has none | `AUTHORIZED_CORPUS_OBSERVED_IDENTITY_UNDECLARED: rev_eval_a: content_sha256` |
| unknown observed field `observer` | `AUTHORIZED_CORPUS_OBSERVED_FIELD_UNKNOWN: observer` |
| unknown revision | `AUTHORIZED_CORPUS_OBSERVED_UNKNOWN_REVISION: rev_ghost` |
| duplicate observed revision | `AUTHORIZED_CORPUS_OBSERVED_IDENTITY_MISMATCH: observed revision repeated: rev_eval_a` |
| `evidence_state` `True` / `"AUTHENTIC"` | `AUTHORIZED_CORPUS_OBSERVED_EVIDENCE_CLASS_NOT_OBSERVED` |
| observed byte_count 999 vs declared 111 | `AUTHORIZED_CORPUS_OBSERVED_IDENTITY_MISMATCH: rev_eval_a: byte_count 999 != 111` |
| observed content_id cross-identity | `AUTHORIZED_CORPUS_OBSERVED_IDENTITY_MISMATCH` |
| cross-check rows with matching identity (`NOT_OBSERVED` and `None`) | accepted; all 3 records `NOT_OBSERVED`, `byte_count`/`content_sha256` = declaration values (`111`/`b…`), no `MEASURED`, no `999` anywhere in the JSON |

Command:

```
$ cd .gate0-d1-worktrees/lane-a-p08
$ PYTHONPATH=src:experiments:scripts /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
    /tmp/g0d1-r2-scratch/probe_a.py
{"checks": 37, "failed": 0, "failed_names": []}
```

## 2. S6 human-gold closed vocabularies + label quota

`src/gate0/execution.py` requires closed vocabularies: `HUMAN_GOLD_EVIDENCE_CLASSES`, `HUMAN_GOLD_REVIEW_STATUSES`, `HUMAN_GOLD_REFINEMENT_ELIGIBILITY`, `LABEL_TIME_DOMAINS`; exact rationals for `origin`/`time_base`; integer `adjudicated_grade`; string `precision`; `LABEL_INPUT_MAX_BYTES = 2*1024*1024`.

Probe (`probe_b.py`, 41 checks / 3 failed, all three = F-D1):

| Injection | Result |
| --- | --- |
| `evidence_class`: `AUTHENTIC`, `NOT_OBSERVED` (status, not class), `measured`, `5`, `None` | `AUTHORIZED_HUMAN_GOLD_EVIDENCE_CLASS_UNKNOWN` |
| `review_status`: `SYNTHETIC`, `accepted` | `AUTHORIZED_HUMAN_GOLD_REVIEW_STATUS_UNKNOWN` |
| `refinement_eligibility`: `MAYBE` | `AUTHORIZED_HUMAN_GOLD_REFINEMENT_ELIGIBILITY_UNKNOWN` |
| `time_domain`: `NORMALIZED_PTS` (non-canonical) | `AUTHORIZED_HUMAN_GOLD_TIME_DOMAIN_UNKNOWN` |
| `adjudicated_grade`: `1.0`, `True`, `3`, `"1"` | `AUTHORIZED_HUMAN_GOLD_INVALID` |
| `origin`: `0.0`, scalar `1`, float components, bool component, zero denominator | `AUTHORIZED_HUMAN_GOLD_INVALID` (`origin: not an exact rational` / `components must be integers` / `zero denominator`) |
| `time_base`: float; `precision`: int / empty string | `AUTHORIZED_HUMAN_GOLD_INVALID` |
| frozen-schema-valid optionals (`EDITORIAL_INFERENCE`, `ACCEPTED`, `ELIGIBLE`, `SOURCE_PTS`, `adjudicated_grade=1`, `origin={0,1}`, `time_base=[1,1]`) | accepted and preserved verbatim |
| 2 MiB+1 label document | `AUTHORIZED_LABEL_INPUT_TOO_LARGE: 2097173` |
| spoof through `prepare_authorized_label_inputs` (forged `AUTHENTIC`, float `origin`) | rejected before projection (`…EVIDENCE_CLASS_UNKNOWN` / `…INVALID`); prepared gold carries only `VISUALLY_OBSERVED` |

### F-D1 (LOW) — unhashable optional values raise bare `TypeError`, not `AuthorizedLocalError`

`src/gate0/execution.py:1329,1333,1338,1342` do membership tests on caller JSON values without a hashability guard:

```
$ # evidence_class = ["MEASURED"]
TypeError: cannot use 'list' as a set element (unhashable type: 'list')
$ # review_status = {"x": 1} / time_domain = ["SOURCE_PTS"]
TypeError: cannot use 'dict' as a set element ... / ... 'list' ...
```

Fail-closed is preserved (nothing is projected, no evidence is produced), but the error type escapes callers that catch `AuthorizedLocalError`, and malformed input crashes the seam instead of refusing it with a reason code. Reachable only through the programmatic preparation seam (`prepare_authorized_label_inputs` / `load_human_gold`), which is not wired into the CLI authorized-local refusal path; no declared-source or model access is involved. Suggested remediation: `isinstance(value, str) and value in VOCAB` or a `try/except TypeError` guard returning `AUTHORIZED_HUMAN_GOLD_*_UNKNOWN`.

## 3. S5 declaration hardening

| Attack | Result |
| --- | --- |
| 2 MiB+1 declaration (before JSON parse) | `AUTHORIZED_CORPUS_DECLARATION_TOO_LARGE: 2097160` |
| oversize check with sentinel root | zero opens/stats/lstats/reads on declared locators (spy violations `[]`, network `[]`) |
| locator `media\rev.mp4` / `media/rev\x01.mp4` / newline | `AUTHORIZED_CORPUS_LOCATOR_INVALID` |
| symlinked `authorized-corpus.json` | still detected as authorized-local input (`Path.is_file()` true) and refused by the CLI branch |
| directory named `authorized-corpus.json` | not filename presence (`is_file()` false) |
| unreadable (chmod 000) declaration | still detected and refused |

## 4. Item-1 ordering regression (zero-precondition source access)

Sentinel root = fake `authorized-corpus.json` whose declared locators and fallback names are trap files. Spies trap `builtins.open`, `io.open`, `os.{open,stat,lstat,scandir,listdir,access,readlink}`, `Path.{open,stat,lstat,read_bytes,read_text,iterdir}`, `socket.{socket,create_connection,getaddrinfo}`, `urllib.request.urlopen`, plus `decode_frames`, `FfprobeFrameDecoder`, `SyntheticDecoder`, `measure_revision`, `measure_corpus`, `load_media_corpus`, `LocalSiglipEmbeddingAdapter.load_cpu`. Positive control verified the traps fire; spies reset before the matrix.

```
stage prepare   -> exit 20, status BLOCKED_PREREQUISITE, evidence_state NOT_OBSERVED, source_access_attempted False
stage inventory -> … (same)
stage split     -> …   stage label -> …   stage preflight -> …
stage extract   -> …   stage embed -> …   stage rank -> …
stage evaluate  -> …   stage report-> …
violations=[] network=[] model_calls=[] output_root_artifacts=[]
sys.modules ∩ {torch, transformers, safetensors, hf_hub, huggingface_hub, sentence_transformers} = {}
```

All ten stages print the refusal projection and exit 20 with `declaration_error=None`; nothing under `--output-root` is created; the refusal branch sits in `cli.main` before run-manifest, config and stage dispatch.

## 5. S7 gate honesty

- `authorized_local_execution_gate_open(config)` is hard `return False` (`src/gate0/execution.py:1587-1594`); `decoder_capability` computes `status = "BLOCKED_PREREQUISITE" if (blockers or not gate_open) else "READY"` (`:1610`) — the only `READY` token in `src/gate0`; it is unreachable while the gate is hard-closed, confirmed by probe: fully declared config → `config_complete=True`, `gate_open=False`, `blockers=()`, status `BLOCKED_PREREQUISITE`.
- `model_preconditions` no longer returns a `ready` key; it reports `config_complete` + `gate_open` + blockers. Fully declared config: `config_complete=True, gate_open=False, blockers=()`. Placeholder config: six specific blockers (`MODEL_IDENTITY_NOT_OBSERVED`, `MODEL_WEIGHTS_DIGEST_MISSING`, `MODEL_PROCESSOR_DIGEST_PLACEHOLDER`, `MODEL_RUNTIME_PRECISION_MISSING`, `MODEL_LICENCE_MISSING`, `MODEL_SANDBOX_BINDING_MISSING`).
- `decoder_capability(full, decode_pixels=True)` → `{'status': 'BLOCKED_PREREQUISITE', 'gate_open': False, 'model_config_complete': True, 'blockers': ('DECODE_PIXELS_NOT_AUTHORIZED',)}`; without pixels → `BLOCKED_PREREQUISITE`, no decoder blocker.
- `build_deferred_siglip_seam(full).load()` → `RuntimeError("AUTHORIZED_LOCAL_MODEL_LOAD_NOT_AUTHORIZED")`, `is_loaded == False`; incomplete identity → `AUTHORIZED_LOCAL_MODEL_NOT_DECLARED: incomplete model identity: model_root, revision, weights_digest, processor_digest, preprocessing_digest, dimension, runtime_precision, licence`.
- `git diff 8808b3de5..HEAD -- src/ | grep -E '^\+' | grep -E 'return 0|READY|GATE_PASS'` → only the `status` line above; the remaining `return 0` sites are pre-existing synthetic/repeat paths behind the authorized-local refusal.
- S7 cardinality (`_authorized_query_cardinality`, `src/gate0/execution.py:1424-1452`) rejects family positive skew (`family APPEARANCE POSITIVE 7 != 6`), absent skew (`EVALUATION ABSENT 7 != 8`), development skew (`DEVELOPMENT 9 != 8`), single-family pile-up (`24 != 6`); `prepare_authorized_label_inputs` accepts the contract 40-query set and the frozen builders still reject total-level skew first (defence in depth).

## 6. Mutation results (throwaway copy of `f012550f4`)

`/tmp/g0d1-r2-scratch/mut2.py` (`git archive f012550f4` copy): baseline `110 passed` (3 non-refusal new test files; 121 with the refusal file).

| Mutation | Result |
| --- | --- |
| M1 drop observed-`evidence_state` guard | **KILLED** — `test_manifest_refuses_observed_evidence_state_other_than_not_observed` |
| M2 drop per-family cardinality check | **KILLED** — `test_prepare_rejects_family_positive_skew`, `test_query_cardinality_guard_reports_precise_counts` |
| M3 `authorized_local_execution_gate_open` → `True` | **KILLED** — 10 failures incl. `test_model_preconditions_report_placeholders_as_blockers`, `test_decoder_capability_stays_closed_under_closed_gate` |
| M4 copy observed `byte_count` into record + drop byte mismatch check | **SURVIVED** (see F-D2) |
| M5 drop declaration size quota | **KILLED** — `test_declaration_size_quota_fails_closed_before_json_parse` |
| M6 drop locator control-char/backslash hardening | **KILLED** — 5 parametrised `test_locator_rejects_backslash_and_control_characters` cases |

### F-D2 (LOW) — no test pins declaration-side `byte_count` provenance

`test_manifest_observed_seam_requires_matching_declared_identity` compares a matched observation against the no-observation projection, but the observed `byte_count` equals the declared value (10), so copying it is indistinguishable; the only mismatch case exercised is `content_sha256`. Production code still rejects mismatches (`src/gate0/media_experiment.py:535`) and records only declaration values (`:560`), so no forgery is possible today; the gap is regression-test strength for the `byte_count` branch. Suggested remediation: add a mismatch case (`byte_count=11` vs declared `10` → `…IDENTITY_MISMATCH`) and/or assert `records[0]["byte_count"] != observed["byte_count"]` for a distinguishable value.

## 7. Hygiene for PR

| Check | Command | Result |
| --- | --- | --- |
| Dependency/config/CI unchanged | `git diff --name-only 8808b3de5..HEAD -- requirements/ config/ .github/` | empty (lock still only `pytest==8.3.3`; no new install/download in code/tests/CI) |
| Docs-only correction commit | `git diff --name-only 9de356f07 f012550f4` | only `docs/agent-runs/…` (ledger, log, `reviews/*`, `verify-chronology.sh`); no `src/` or `tests/` |
| High-confidence secret scan over every changed file @HEAD | `git grep -nE '(AIza…|AKIA…|ASIA…|gh[pousr]_…|github_pat_…|sk-…|tlk_…|xox[baprs]-…)' HEAD -- <changed files>` | no matches |
| Private-key headers | `git grep -nE '\-\-\-\-\-BEGIN [A-Z ]*PRIVATE KEY\-\-\-\-\-'` | no matches |
| Credential-like added lines | `git diff … \| grep -E '^\+' \| grep -inE '(api[_-]?key\|secret[_-]?key\|password\|bearer \|authorization:\|\.env)'` | only prose in the ledger/reviews describing previously run scans |
| Absolute personal paths | added lines: `src/`/`tests/` | none; `docs/` 17 × `/Users/yusuf` (pre-existing repo documentation convention — see residual risk R2) |
| Media test tracked despite `.gitignore` | `git ls-files …media/test_authorized_local_d1_declaration.py` / `git check-ignore -v` | tracked, not ignored |
| Worktree after probes | `git status --porcelain` | only other reviewers' untracked memos |
| Full suite at HEAD | `.venv/bin/python -m pytest tests/gate0 -q` | `927 passed in 292.89s` (matches ledger's `927 passed (0:04:46)`) |
| New tests only | four `test_authorized_local_d1_*` files | `121 passed in 0.16s` |

No dependency or provenance overclaim: the ledger records `BLOCKED_DEPENDENCY_VERIFICATION` and the offline/lock evidence, and the S5–S7 delta adds no import surface.

## F1 closure (superseded ledger non-reproducibility)

The old finding (ledger rows claiming tests green at a commit where the S2 harness was not) is resolved by the R1 re-cut, not merely annotated:

- The pre-remediation commit `be06d57ce` is **not** an ancestor of the candidate (`git merge-base --is-ancestor be06d57ce HEAD` → false); the re-cut replaced the S2/S3 GREEN chain.
- The committed `docs/agent-runs/run-20261025-gate0-d1-lane-a/verify-chronology.sh` replayed every slice commit and reproduced the current matrix exactly:

```
SHA         SLICE KIND   RC  PASSED  FAILED  SIGNATURE          VERDICT
90e7fee00   S1    RED    1   0       11      ASSERTION_FAILURE  EXPECTED
52d860916   S1    GREEN  0   11      0       PASS               EXPECTED
8d373432c   S2    RED    2   0       0       COLLECTION_ERROR   EXPECTED
e60130562   S3    RED    1   0       24      ASSERTION_FAILURE  EXPECTED
3e8b06eba   S2    GREEN  0   40      0       PASS               EXPECTED
4191400f1   S3    GREEN  0   24      0       PASS               EXPECTED
1b77b84c1   S4    RED    1   1       14      ASSERTION_FAILURE  EXPECTED
2143dbe32   S4    GREEN  0   15      0       PASS               EXPECTED
c209430eb   S5    RED    2   0       0       COLLECTION_ERROR   EXPECTED
b36cf5652   S5    GREEN  0   51      0       PASS               EXPECTED
20d132942   S6    RED    1   25      13      ASSERTION_FAILURE  EXPECTED
bf220dfb0   S6    GREEN  0   38      0       PASS               EXPECTED
dfdfe6071   S7    RED    1   48      11      ASSERTION_FAILURE  EXPECTED
9de356f07   S7    GREEN  0   59      0       PASS               EXPECTED
CHRONOLOGY OK: every GREEN commit passes its slice tests; every RED commit fails with an expected signature
```

The ledger now states the non-alternating order (`R-S1, G-S1, R-S2, R-S3, G-S2, G-S3, …`) explicitly instead of claiming pairwise RED→GREEN, and the worktree HEAD is restored after the replay (verified `f012550f4`).

## Residual risks

| ID | Severity | Risk |
| --- | --- | --- |
| F-D1 | LOW | Human-gold loader raises unhashable `TypeError` for list/dict values instead of a typed refusal; fail-closed, programmatic seam only. |
| F-D2 | LOW | `byte_count` declaration-provenance branch has no regression test (mutation M4 survives); production guard intact. |
| R1 | LOW | Full-suite result is a single run; no repetition/flakiness assessment for the new tests was performed beyond the mutation matrix. |
| R2 | INFO | Committed Ledger/reviewer docs contain the absolute worktree path `/Users/yusuf/…` (17 added lines, docs only); matches pre-existing `docs/agent-runs` convention and is not a credential, but it does embed a personal path in the PR. |
| R3 | INFO | Remote branch/push state is not verifiable offline; this review covers the local commits only. |
| R4 | INFO | `verify-chronology.sh` temporarily checks out commits in the shared worktree (restores on `trap`); concurrent use of that worktree during the replay is unsafe. |

## Non-claims

- No model was loaded or downloaded; no declared source was opened, stat'ed, hashed, decoded or probed; no network call was made.
- The `repeat` stage is outside the Lead's required stage list; it does not accept `--input-root` and reads only the run manifest, so it does not create a declared-source path (not exercised as an authorized-local refusal).
- Nothing was committed or pushed; this memo is the only file written by R2 in the worktree.
