# LANE G — RERUN / DURABILITY / TEST-SUITE EVIDENCE

**Lane id:** G (RERUN / DURABILITY / TEST-SUITE EVIDENCE)
**Run:** run-20260915-gate3-functional-acceptance-reconciliation
**Candidate worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1`
**HEAD SHA inspected:** `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` (docs-only over `FINAL_FUNCTIONAL_CODE_SHA 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`)
**Read-only for repo source:** yes — no tracked file in either repo was modified, created, or deleted. All scratch work in `/tmp`.
**Self-observation time:** 2026-09-15 ~18:52–18:54 local.

**Coordination note.** Mid-lane the controller instructed that the ROOT was already running the
authoritative `scripts/run-gate3-suite.sh` and the full 888-test unittest discovery ONCE, and to stop
re-running them. Sequence actually executed by me:
1. I ran the full `unittest discover` ONCE **before** that message; it completed (`Ran 888 tests`, exit 0).
2. I invoked `bash scripts/run-gate3-suite.sh` ONCE; it **aborted at lease acquisition** against the
   ROOT's live lease (`RuntimeError: lease held: owner_pid=72496 attempt_id='attempt-72496-1789487589716945000'`, exit 1) and wrote no artifacts. I did **not** retry it. Per instruction I then read the
   ROOT-regenerated artifacts instead.

---

## 1. Commands run (exact)

```
cd /Users/yusuf/Repos/video-intelligence-pipeline-functional-v1
find docs/gate3 -type f | sort | xargs shasum -a 256                 # before/after snapshots
find .gate3-artifacts -type f | sort | xargs shasum -a 256           # before/after snapshots
shasum -a 256 F1-real/source.mp4 F1-real/rendered_media.mp4 F3-rerun/source.mp4 \
              F3-rerun/rendered_media.mp4 F2-multi/rendered_media.mp4 F2-vfr/source.mp4
shasum -a 256 F1-real/run-manifest.json F3-rerun/run-manifest.json F3-rerun/{staging-set,chain-evidence,receipt,verification-report,container-measurement,discriminating-vfr-report,module-execution-records}.json F3-rerun/synthetic-render-envelope.bin
ls tests/gate3/test_*.py | wc -l                                     # -> 97
grep -c 'def test_' tests/gate3/test_*.py | awk -F: '{s+=$2} END {print s}'   # -> 888
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'     # ONCE
bash scripts/run-gate3-suite.sh                                      # ONCE (lease-blocked by ROOT)
python3 scripts/verify-gate3.py                                      # cheap, permitted
python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py \
        --base d367652 --check placeholders,scope,blob,schemas,properties,inventory   # ONCE, exact
git diff --stat d367652 1eddef9 -- schemas/ docs/architecture/ docs/gates/
git diff --name-only d367652 1eddef9 ; git diff --name-only d367652 dadbcfc
python3 /tmp/laneG_readback.py                                       # persisted-only readback (task 2)
```

## 2. F3 fresh-process rerun (task 1) — VERIFIED

`.gate3-artifacts/run-20260915-gate3-functional-prototype-v1/F3-rerun/chain-summary.json`:

| Field | Observed |
| --- | --- |
| `attempt_id` | `att-F3-rerun` (distinct from `att-F1-real`, `att-F2-multi`, `att-F2-vfr`) |
| separate output dir | `…/F3-rerun/` (own source.mp4, rendered_media.mp4, run-manifest.json, …) |
| `base_code_sha` | `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` |
| `all_checks_passed` | `true` (26/26 checks `true`) |
| `required_checks` | 23, all satisfied |
| `run_manifest.sha256` | `435cf8d91500169f9a7127b987adb6764be5360d5ddef1c143c642a9153e1b42` |
| `readback` | `ok=true`, `digest=435cf8d9…`, `resource_evidence_ref_present=true`, `staged=[true×6]` |

Stale-lease check:
* **No lock file left.** `find .gate3-artifacts docs/gate3 -name '*lock*'` → empty; the recorded
  `lock_path` `/var/folders/7v/cl6dsv2d5vvb0_jy7b6_nm8m0000gn/T/gate3-heavy-lease.lock` does **not** exist.
* `lease-evidence.json` `observed_wall_clock_seconds = 6.145797669887543e-05` (**non-null**),
  `resource_failure = null`, `suite_completed = true`, `observed_max_heavy_children = 1`,
  `observed_peak_disk_mib = 0.0244903564453125`.
* **Caveat (PARTIAL on the "release-time observation" wording).** The record carries **no explicit
  release field** (`released_at`/`released` is absent from the key set). Release is evidenced only
  indirectly (lock absent + `suite_completed=true`). The wall-clock value is also physically
  implausible — **61 µs** for a chain that materialises media and runs `ffmpeg` — and the same
  implausible magnitude appears in every scenario (F1 `7.38e-05`, F2-multi `7.02e-05`, F2-vfr
  `8.95e-05` s), i.e. a systematic timer-scope issue in the harness, not an F3-specific defect.
  Non-null ⇒ the literal claim holds; the value is not a credible wall-clock observation.

Byte-identity F1-real vs F3-rerun:

| File | sha256 (observed) |
| --- | --- |
| F1-real/source.mp4 | `a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8` |
| F3-rerun/source.mp4 | `a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8` (identical) |
| F1-real/rendered_media.mp4 | `8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966` |
| F3-rerun/rendered_media.mp4 | `8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966` (identical) |

Also identical between F1 and F3: refined interval `[1024, 16384]`, reverse mapping
`p1 → source [1024,16384], timeline [0,15360]`, mapping `exact`, verifier `PASS`/`AGREE`, QC `PASS`,
rendered probe `time_base 1/15360`, `duration 1.000000`. Manifest digests differ as expected
(F1 `68aa09a7…` vs F3 `435cf8d9…`). **All §4 F3 claims VERIFIED.**

## 3. Persisted artifact readback (task 2) — VERIFIED

`/tmp/laneG_readback.py` loads **only** `chain-evidence.json` + `run-manifest.json` (no gate3 import)
and resolves every referenced path:

```
chain-evidence.json exists: True
run-manifest.json exists: True
-- resolved references (8) --
  OK …/container-measurement.json      <- chain-evidence.container_measurement_ref (900 B)
  OK …/discriminating-vfr-report.json  <- chain-evidence.discriminating_report_ref (5888 B)
  OK …/module-execution-records.json   <- chain-evidence.path (5004 B)
  OK …/rendered_media.mp4              <- chain-evidence.path (3541 B)
  OK …/run-manifest.json               <- chain-evidence.path (18736 B)
  OK …/source.mp4                      <- chain-evidence.container_path (7444 B)
  OK …/synthetic-render-envelope.bin   <- chain-evidence.path (3917 B)
  OK …/verification-report.json        <- chain-evidence.verifier_report_ref (3484 B)
-- MISSING references (0) --
recomputed sha256(run-manifest.json): 435cf8d91500169f9a7127b987adb6764be5360d5ddef1c143c642a9153e1b42
RESOLVABLE_FROM_PERSISTED_ONLY: True
```

Readback digest `435cf8d9…` **equals** my independently recomputed `sha256(run-manifest.json)` and the
recorded `run_manifest.sha256`. Same property holds for F1/F2 (`readback.digest == recomputed manifest
digest` for all four scenarios). **No required hidden in-memory state; 0 missing references.**

Cross-checked secondary digests (all independently recomputed, all match the chain-summary values):
`container-measurement.json 63629676…`, `discriminating-vfr-report.json 84d9f626…`,
`verification-report.json 97814f01…`, `module-execution-records.json de36fb7b…`,
`synthetic-render-envelope.bin 3d89017d…`.

## 4. Source/render equality claims (task 3) — VERIFIED

| File | Claimed | Observed | Match |
| --- | --- | --- | --- |
| F1-real/source.mp4 | `a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8` | same | ✅ |
| F1-real/rendered_media.mp4 | `8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966` | same | ✅ |
| F2-multi/rendered_media.mp4 | `3bc2862d4b26911c1acf88ba89bfd20ed242712b89e3c424217a726e264aa80d` | same | ✅ |
| F2-vfr/source.mp4 | `56bbe0b4f90ff1cc253836a281a7249cd94dcb3b24cce7508da701837b2a618b` | same | ✅ |

4/4 exact. `F2-multi` rendered probe duration `1.200000` s on `1/15360`; refined intervals
`(1024,10240)`+`(15360,24576)`; reverse mapping `p1→[1024,10240]`, `p2→[15360,24576]` — matches §4 F2b.

## 5. Full test count (task 4) — VERIFIED

```
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'   # ONCE
Ran 888 tests in 8.342s

OK (expected failures=2)
EXIT_CODE=0
```

* Modules: `ls tests/gate3/test_*.py | wc -l` → **97**.
* Declared tests: `grep -c 'def test_' tests/gate3/test_*.py` summed → **888**.
* **97 modules / 888 executed reconcile exactly**: 97 modules, 888 `def test_`, 888 collected/executed.
* **Zero skips** (`grep -c skipped` → 0; unittest tail shows no `skipped=` and no `s` marks).
  2 `x` marks = the 2 **expected failures**, reported by `OK (expected failures=2)`.
* Two `ResourceWarning`s (unclosed file handles) in `test_gen3_measured_authority.py` and
  `test_gen3_verifier_evidence.py` — cosmetic, non-failing.

**Skip-count note (§6) VERIFIED.** `tests/gate3/test_suite_budget.py:6-9` does
`if not p.exists(): self.skipTest(...)` where `p = docs/gate3/evidence/lease-evidence.json`. That file
was present, so the control executed (asserts `resource_failure is None`,
`observed_peak_disk_mib ≤ 256`, `observed_max_heavy_children ≤ 1`) rather than skipping. The handoff's
"post-runner, strictly stronger state" note is accurate. The file is read-only in that test — **the
tests do not regenerate any `docs/gate3` artifact** (verified by reading every test that mentions
`docs/gate3`; the only writers target `tempfile` dirs).

## 6. Suite runner (task 5) — PARTIALLY_VERIFIED

My own invocation (ONCE) was lease-blocked by the ROOT's authoritative run and produced **no JSON**:

```
RuntimeError: lease held: owner_pid=72496 attempt_id='attempt-72496-1789487589716945000'
EXIT_CODE=1
```

This is correct FR-09 behaviour (concurrency ceiling = 1), not a product defect; it is **my** run
failing, not the ROOT's. I therefore read the ROOT-regenerated artifacts
(`attempt-20260915T155321Z-72496-aee02b1ed6a4ab72`, `run_id=gate3-synthetic-implementation`):

| Field | Handoff §6 row 2 | Observed (ROOT run) | Verdict |
| --- | --- | --- | --- |
| `modules_executed` | 97 | **97** (`tool_runtime_observations.modules_executed`) | ✅ |
| `modules_expected` | 97 | **97** (97 records; 97 modules on disk) | ✅ |
| `modules_passed` / `tests_passed` | 97 | **97** (97/97 `outcome=PASS`, `returncode=0`) | ✅ |
| `failures` | `[]` | **`[]`** (`run-manifest.failures`) | ✅ |
| `candidate_revision` | `1eddef9…` | **`dadbcfc4be1f397e5966fd8e8d68a079d93c67b1`** | ❌ **MISMATCH** |
| wall clock | `12.16` s | **`12.273520249989815`** s (≤ 300 ceiling) | ≈ (run-to-run variance) |
| peak disk | `2.70` MiB | **`2.7018585205078125`** MiB (≤ 256 ceiling) | ✅ |
| concurrency | `1` | **`configured_concurrency=1`, `observed_max_heavy_children=1`** | ✅ |
| `resource_failure` | — | `null`; `suite_completed=true` | ✅ |

**Root cause of the candidate_revision mismatch (confirmed in source, not inferred):**
`scripts/run-gate3-suite.sh:61-62` derives `candidate_revision = git rev-parse HEAD`. At the current
worktree HEAD that is the **docs-only** commit `dadbcfc`, which the runner records verbatim into
`input_revision_refs` and `tool_runtime_observations.candidate_revision`. The handoff's F4 table was
produced while HEAD was `1eddef9`; it is **not reproducible at the stated worktree HEAD** (which the
task itself defines as docs-only `dadbcfc`). Functionally harmless (dadbcfc differs from 1eddef9 only
in the handoff markdown), but the recorded F4 numbers are HEAD-bound and do not replay as stated.

## 7. `verify-gate3` (task 6) — VERIFIED

```
$ python3 scripts/verify-gate3.py
verify-gate3: PASS                       # stderr
EXIT=0
```

`verification_verdict=PASS`, `agreement=AGREE`, `independent_of_producer=true`,
`mandatory_checks_passed=true`, `mandatory_check_failures=[]`, all four checks `PASS`:
`gate3_does_not_import_other_gates`, `independent_re_derivation`,
`source_stream_and_tail_identity`, `canonical_contract_blob_unchanged`.
Matches handoff row 3.

## 8. Static checker (task 7) — VERIFIED

```
$ python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py \
      --base d367652 --check placeholders,scope,blob,schemas,properties,inventory
base=d367652  head=dadbcfc4be1f397e5966fd8e8d68a079d93c67b1  changed_paths=5
[placeholders] PASS
[scope]        PASS   integrated paths checked: 5
[blob]         PASS   MATCH docs/architecture/CANONICAL_CONTRACTS.md:
                      blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b size=9755
                      sha256=87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa
[schemas]      PASS   all 12 schemas conform structurally to Appendix A
[properties]   PASS   all 12 schemas declare exactly the Appendix-A property sets
                      (plus sanctioned additive deltas)
[inventory]    PASS   recursive load-bearing entries: 151 ; top-level-glob: 146
                      runner's non-recursive glob OMITS 5 (informational)
OVERALL: PASS
EXIT=0
```

* **All six sub-checks PASS; OVERALL PASS; exit 0** — matches handoff row 4.
* **Canonical contract blob = `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`** — matches the claimed
  `c0b665d7…` exactly.
* "5 integrated paths, none outside authorized scope" ✅ (`changed_paths=5`, scope PASS).
* Informational: 5 inventory entries omitted by the runner's non-recursive glob
  (`scripts/make-gate3-receipt.py`, `scripts/run-gate3-suite.sh`, `scripts/verify-gate3.py`,
  `tests/gate3/fixtures/__init__.py`, `tests/gate3/fixtures/catalog.json`) — consistent with the
  checker's own `inventory` note, sub-check still PASS.

## 9. Canonical blob unchanged, independent of the checker (task 8) — VERIFIED

```
$ git diff --stat d367652 1eddef9 -- schemas/ docs/architecture/ docs/gates/
 ...SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md | 243 +++++++++++++++++++++
 1 file changed, 243 insertions(+)
```

* Under `schemas/` and `docs/architecture/`: **zero** changes.
* Under `docs/gates/`: only the new handoff markdown (not a canonical contract/schema).
* Full changed-path set `d367652..1eddef9` = exactly 5 paths (handoff + `functional_prototype.py`,
  `render_adapter.py`, `test_functional_prototype_runner.py`,
  `test_reverse_resolution_half_open_boundary.py`); `d367652..dadbcfc` = the same 5. Matches §4/§5
  scope claim. **No canonical contract or schema changed.** Independently confirms blob `c0b665d7…`.

## 10. Handoff §6 citation digests — 7/8 reproduced, 1 FAILED

Before-state snapshot taken at lane start (before any of my runs, and matching the handoff's binding):

| Artifact | Handoff cites | Observed at lane start | Verdict |
| --- | --- | --- | --- |
| `docs/gate3/run-manifest.json` | `4efcc576…` | `4efcc576d8baf4f7bcf6fd5e2a985fc97bec00ffbae54630becedfb84c40fd4d` | ✅ |
| `docs/gate3/evidence/receipt.json` | `14331157…` | `1433115767974dbf3a7307ac6aaf812f2c498db19da4e9db633fb790463fbd27` | ✅ |
| `docs/gate3/evidence/module-execution-records.json` | `2a468e30…` | `2a468e304e75f582c218012342a6a2e02f7d2a2f4b7f3bca8dae50e3a9b476a7` | ✅ |
| `docs/gate3/evidence/lease-evidence.json` | `8a8b8b69…` | `8a8b8b6948569ecacffef66612ac96b8c244faef92411d7af93dc20c862df172` | ✅ |
| `docs/gate3/evidence/verification-report.json` | `3716a3e3…` | `2072f828768e3a910f7c422dff15316673457f863e5681613417505ad16ab1b9` | ❌ **NOT FOUND** |
| `docs/gate3/evidence/container-measurement.json` | `86dd06c5…` | `86dd06c502017d826a05ab566bf12f925a1d8b70892d202e29932d5de07fe246` | ✅ |
| `docs/gate3/evidence/discriminating-vfr-report.json` | `5b644810…` | `5b64481056e620f24d930e0c1ff2ed7bc99b6d579165b343ad61c44d3881355c` | ✅ |
| `docs/gate3/implementation-receipt.md` | `221389e2…` | `221389e2d8252b17a26d1c9fa8e657d93bff4afa4028b15380ad4ba5cc78b375` | ✅ |

No file anywhere in `docs/` or `.gate3-artifacts/` has digest prefix `3716a3e3` (grep + full-tree
`shasum` sweep). The handoff's `verification-report.json` digest citation is therefore **not
reproduced**; the artifact present at lane start was `2072f828…`.

## 11. Handoff §6 row 5 / §8.2 — authoritative receipt — **FAILED**

Handoff claims (`m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []`).
Observed on the persisted `docs/gate3/evidence/receipt.json` after the ROOT's suite run
(digest `c82aa7daea7e25f6378072eb020f19c9a42aeeb72f2e7acdfcd9b3005c59e513`, mtime 18:53:44):

```json
"candidate_sha":           "1eddef9e31c705f3e07bf55b3de95f8807d1a1ab",
"m3_would_be_claimable":   false,
"m3_blocked_by":           "CANDIDATE_IDENTITY_UNBOUND",
"evidence_errors":         ["CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA"],
"tests_passed":            97,
"suite_completeness_evidence": {"modules_executed": 97, "manifest_failures": [], "suite_errors": [],
                                "expected_total_tests": null}
```

**Mechanism (confirmed in source):** `scripts/make-gate3-receipt.py:42` calls
`manifest_identity_errors(doc, candidate_sha=args.candidate_sha)` against the persisted
`docs/gate3/run-manifest.json`. The runner (`run-gate3-suite.sh:61-62`) bound that manifest's
`candidate_revision` to `git rev-parse HEAD = dadbcfc`, while the receipt is invoked with
`--candidate-sha 1eddef9`. The two identities disagree ⇒ `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA` ⇒
`m3_would_be_claimable=false`.

Consequence: at the stated worktree HEAD (`dadbcfc`, docs-only) the chain-scoped receipt axis is
**falsified**, and the handoff's claim only holds if HEAD is `1eddef9`. The suite-completeness axis
itself is fine (97 modules, no failures, no suite errors); only the candidate-identity binding fails.

**Additional observed inconsistency (concurrency/re-run artifact, flagged for the ROOT).** At snapshot
time the `docs/gate3` set was internally **stale/inconsistent**: the persisted receipt's
`verifier_report_digest = 6bb350e7a20ecb3b7f05fc7e9210610a363c08a2027a9eee0364763e26b90123`, but
`docs/gate3/evidence/verification-report.json` on disk had moved on to
`df5d1427cd67b9b8619b17d0b0d4ca090b2bc573267cacedaacf5926026c0386` (I observed this file change
`2072f828 → 6bb350e7 → df5d1427` within ~40 s). The ROOT must re-establish one coherent final
`docs/gate3` snapshot (suite run **then** receipt build, no interleaved re-runs) before any final
digest is cited. Every `docs/gate3` digest is run-scoped (attempt id + timestamps) and therefore
**not** reproducible by design across replays; only `container-measurement.json` (`86dd06c5…`) stayed
constant across the ROOT's re-runs.

## 12. Effect of my own replay (task 9) — attributable

* **`.gate3-artifacts/` is byte-identical before vs after my lane** — full-tree `shasum` diff of all
  58 files returned `GATE3_ARTIFACTS_UNCHANGED`. My unittest run did not touch the F1/F2/F3 evidence,
  so §2–§4 findings above are unaffected by my replay.
* **`docs/gate3/` was regenerated** — but by the **ROOT's** `run-gate3-suite.sh` runs, not by me:
  its `run-manifest.json`/`module-execution-records.json` carry `attempt_id`
  `attempt-20260915T155321Z-72496-…` (suite-runner identity, pid 72496), and I confirmed by reading
  that no test in `tests/gate3/` writes into `docs/gate3` (only `test_suite_budget.py` reads
  `lease-evidence.json`; the other three mentioning `docs/gate3` write to `tempfile` paths). My own
  `run-gate3-suite.sh` attempt never acquired the lease and wrote nothing.
* **Explicit note: I did re-run the full 888-test suite and attempted the suite runner once.** Net
  tracked-tree effect: none — `git status --porcelain` shows only `?? docs/gate3/` (git-ignored/local-only
  by frozen convention). No tracked file in either repo was created, modified, or deleted by this lane.
* Before/after digests for the local-only artifacts that changed during the lane (ROOT-driven):
  `run-manifest.json 4efcc576… → 7131edbf…`;
  `module-execution-records.json 2a468e30… → e286227d…`;
  `lease-evidence.json 8a8b8b69… → ce6177e8…`;
  `staging-set.json 0b68392e… → 4277306046…`;
  `receipt.json 14331157… → c82aa7da…`;
  `verification-report.json 2072f828… → df5d1427…`;
  `discriminating-vfr-report.json 5b644810… → 00b6eded…`;
  `implementation-receipt.md 221389e2… → dbb527f9…`;
  `container-measurement.json 86dd06c5… → 86dd06c5…` (unchanged).

## 13. Per-claim classification

| # | Claim | Verdict |
| --- | --- | --- |
| 1 | F3 new attempt identity `att-F3-rerun`, separate dir, fresh process | **VERIFIED** |
| 2 | F3 no stale lease; lock absent; `observed_wall_clock_seconds` non-null | **PARTIALLY_VERIFIED** — lock absent ✅, field non-null ✅, but no explicit release field and the value (61 µs) is not a credible wall clock |
| 3 | F3 source/render byte-identical to F1-real | **VERIFIED** (both digests identical) |
| 4 | Persisted readback ok, digest == recomputed manifest digest | **VERIFIED** |
| 5 | No hidden in-memory state (persisted-only resolution) | **VERIFIED** (0 missing refs) |
| 6 | §7 media digests (4 values) | **VERIFIED** (4/4 exact) |
| 7 | `Ran 888 tests`, `OK (expected failures=2)`, zero skips, exit 0 | **VERIFIED** |
| 8 | 97 modules / 888 collected reconcile | **VERIFIED** |
| 9 | §6 skip-count note | **VERIFIED** |
| 10 | Suite runner 97/97 passed, `failures=[]`, disk 2.70 MiB, concurrency 1 | **VERIFIED** |
| 11 | Suite runner `candidate_revision == 1eddef9…` | **FAILED** — observed `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` |
| 12 | `verify-gate3.py` PASS, exit 0, AGREE, 4/4 checks | **VERIFIED** |
| 13 | Static checker OVERALL PASS, 6/6 sub-checks | **VERIFIED** |
| 14 | Canonical contract blob `c0b665d7…` | **VERIFIED** (checker + independent git diff) |
| 15 | No canonical contract/schema changed | **VERIFIED** |
| 16 | §6 citation digest `verification-report.json 3716a3e3…` | **FAILED** — observed `2072f828…` at lane start; `3716a3e3` exists nowhere |
| 17 | §6 row 5 / §8.2 `m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []` | **FAILED** — observed `false` / `CANDIDATE_IDENTITY_UNBOUND` / `["CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA"]` |
| 18 | Suite runner JSON tail captured by this lane | **NOT_OBSERVED** — my single invocation was lease-blocked by the ROOT's live lease (see §6) |

## 14. Not reproducible (exact observed values)

1. `bash scripts/run-gate3-suite.sh` from LANE G: exit **1**, `RuntimeError: lease held:
   owner_pid=72496 attempt_id='attempt-72496-1789487589716945000'` — contention with the ROOT's
   authoritative run, so no LANE-G JSON tail exists.
2. `candidate_revision` = **`dadbcfc4be1f397e5966fd8e8d68a079d93c67b1`**, not `1eddef9…`.
3. `docs/gate3/evidence/receipt.json` → **`m3_would_be_claimable=false`**,
   **`m3_blocked_by="CANDIDATE_IDENTITY_UNBOUND"`**,
   **`evidence_errors=["CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA"]`**.
4. `docs/gate3/evidence/verification-report.json` `3716a3e3…` not found anywhere; lane-start value
   **`2072f828768e3a910f7c422dff15316673457f863e5681613417505ad16ab1b9`**.
5. `lease-evidence.json` `observed_wall_clock_seconds` = **`6.145797669887543e-05`** s (and
   6–9 × 10⁻⁵ s in every scenario) — non-null as claimed, but not a credible wall clock; no explicit
   `released_at` field exists in the record.
6. `docs/gate3/evidence/*` and `run-manifest.json` digests are **run-scoped and not replay-stable**
   (only `container-measurement.json 86dd06c5…` held constant); at snapshot time the persisted receipt
   referenced `verifier_report_digest 6bb350e7…` while `df5d1427…` was on disk.

## 15. Scope/limit compliance

No subagents spawned. Full 888-test discovery executed **once**; `scripts/run-gate3-suite.sh` invoked
**once** (lease-blocked, no artifacts written); static checker executed **once**. Repo source was
read-only; scratch confined to `/tmp` (`/tmp/laneG_readback.py`, `/tmp/laneG_*.txt/out`). Lane memo is
the only file written outside `/tmp`.

---

**LANE_G_VERDICT: PARTIAL** — F3 durability/readback/digest/media/test-count/static-checker axes fully reproduced, but the §6 F4 receipt axis fails at the stated worktree HEAD: `docs/gate3/evidence/receipt.json` reports `m3_would_be_claimable=false` / `m3_blocked_by="CANDIDATE_IDENTITY_UNBOUND"` / `evidence_errors=["CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA"]` because `run-gate3-suite.sh:61` binds `candidate_revision` to `git rev-parse HEAD` (`dadbcfc4be1f397e5966fd8e8d68a079d93c67b1`) while the receipt is built with `--candidate-sha 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`; and the §6 citation `verification-report.json 3716a3e3…` does not exist (lane-start value `2072f828…`).
