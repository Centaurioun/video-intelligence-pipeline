# Lane A — system executability and regression

- Base SHA: 356c3a532f95bee0cdbffb2b3b121a36e23f6dfe
- Model limitation: this harness runs subagents on deepseek-v4-flash/high; the repository policy in AGENTS.md §21 asks for gpt-5.6-luna/medium, which this harness exposes no per-call override for. Authority governing this wave: the human's explicit instruction to run it. Stated as a limitation, not treated as a finding against the plan.
- Verdict: **PASS_WITH_COMMENTS**
- Lane: cert-a-executability (read-only; the only repository write is this memo)

## Method

Read the frozen plan from the working tree at the base SHA
(`docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md`, 7 940 lines,
76 python / 40 bash / 13 json / 4 plain fences = **133 fences**). Read
`/tmp/g3ev/rehearse.py` and `/tmp/g3ev/full_rehearsal.py` only to learn the extraction
convention; wrote my **own** materializer `/tmp/certA/materialize.py` and did **not** import
`/tmp/g3ev/*` and did not reuse any tree from a previous generation.

Materializer convention (derived from the plan's own bytes, not from the reference scripts):

| Block form | Target |
| --- | --- |
| python fence, first non-blank line `# <src\|tests\|scripts>/….py` | that file (create) |
| python fence preceded by `(append to `<path>`)` prose | append to that file (T5–T9 all append to `src/gate3/temporal.py`) |
| indented python fence preceded by `The Task 6 test gains …` | insert into that task's test module (T6 only) |
| json fence under `### A.N `schemas/gate3/<name>.json`` | `schemas/gate3/<name>.json` (Appendix A is **outside** the task sections and needs its own pass) |
| json fence preceded by a `tests/gate3/fixtures/…` label | that fixture file |
| bash fence starting `#!/usr/bin/env bash` | `scripts/run-gate3-suite.sh` |
| python fence in Appendix A.13 | `tests/gate3/test_schemas.py` (Task 26's Step 1 defers to it; Task 26 has no code fence of its own) |

Disposable tree: `/tmp/certA/tree`. It simulates the repository root (execution precondition
C-1) by copying the existing `.gitignore` (which already ignores `media/`, so Task 29's N10
guard has its precondition), the three authority documents the guard/verifier tests read,
and the plan itself, then `git init` + commit (Task 29's guard shells out to
`git hash-object` / `git check-ignore` / `git ls-files`). Nothing else is added; all
program files come from the plan's fences.

Execution order honoured: T1–T29, **T31, T30**, T32–T38 (R-15).

## Evidence

### 1. Every specified file produced; no block silently skipped

```
$ python3 /tmp/certA/materialize.py
files materialised: 83
unresolved fenced blocks: 0
```

Full fence accounting (script over the plan): 69 python create + 1 Appendix-A.13 create
+ 5 append + 1 test fragment + 12 A-schema json + 1 fixture json + 1 runner bash
+ 37 informational `git add`/`git commit` bash + 2 command bash + 4 plain = **133/133
accounted for, 0 unaccounted, 0 skipped**. No OVERWRITE ever occurred (each target written once).

Declared vs produced (`**Files:**` lines, 76 distinct entries = 74 concrete paths + glob
`schemas/gate3/*.json` + directory `docs/gate3/evidence/`):

- 71 of 74 concrete paths materialized directly from fenced code blocks;
- 12/12 glob-expanded schemas present;
- `docs/gate3/run-manifest.json` produced by running the plan's own runner;
- **2 of 74 concrete paths never produced** — see Blockers.

### 2. Every Python module imports/executes

```
$ for m in src/gate3/*.py; do PYTHONPATH=src python3 -c "import gate3.$mod"; done
ok gate3.<all 27 non-__init__ modules>        # 0 failures
$ python3 -m compileall -q src tests ; echo rc=$?
rc=0
```

No `NameError` / `SyntaxError` / `ImportError` in any of the 28 materialized
`src/gate3/*.py` modules.

### 3. Authoritative suite runner (Task 38) — claim CONFIRMED

```
$ bash scripts/run-gate3-suite.sh ; echo EXIT=$?
EXIT=0
{
  "complete_suite_wall_clock_seconds": 1.602,
  "observed_wall_clock_seconds": 1.510199707990978,
  "observed_peak_disk_mib": 0.043646812438964844,
  "observed_max_heavy_children": 1,
  "configured_concurrency": 1,
  "resource_failure": null,
  "modules_executed": 38,
  "modules_expected": 38,
  "lease_evidence": "docs/gate3/evidence/lease-evidence.json",
  "run_manifest": "docs/gate3/run-manifest.json",
  "failures": []
}
```

Independently confirmed: `modules_executed == 38` (36 distinct phase-B modules ∪
{phase A `test_lease`, phase C `test_suite_budget`} == the 38 discovered modules,
each exactly once — verified from the runner's own phase markers), and **`failures == []`**.

Independent per-module matrix (not the runner), every module separately:

```
modules: 38  green: 38  red: []
TOTAL tests collected: 231
$ PYTHONPATH=src python3 -m unittest <all 38 modules> -q
Ran 231 tests in 0.471s
OK
skip scan over all 38 modules (verbose): 0 skips
```

The plan's `modules_executed=38` / `failures=[]` claims are **reproduced, not refuted**.

### 4. Durable outputs written, digests match, nothing generated into the tree

```
$ ls docs/gate3 docs/gate3/evidence
docs/gate3/run-manifest.json
docs/gate3/evidence/{lease-evidence,run-manifest,verification-report,container-measurement,discriminating-vfr,receipt}.json

manifest output_artifact_digests: 78 entries, sha256 mismatches: 0
manifest profile_config_digests == sorted sha256(schemas/gate3/*.json): True
manifest resource_evidence_ref exists: True
manifest failures: []   A.12 schema validation errors: []
```

Receipt-side digests independently recomputed: `verifier_report_digest`,
`container_measurement_digest`, `resource_evidence_digest` all **MATCH**;
`receipt.container_source_sha256 == measurement.source_bytes_sha256`.

Generated media does **not** land in the repository tree: `GATE3_ARTIFACT_ROOT` resolves
under `tempfile.gettempdir()` (on this host `/var/folders/.../T/gate3-synthetic-artifacts`),
and `find . -name '*.mp4|*.mov|*.bin'` inside the tree returns **[]**. Durable evidence under
`docs/gate3/**` is declared by Task 38's own `Files:` line, not an unintended artifact.

### 5. Resource ceilings — all three hold

| Ceiling | Plan assertion | Observed |
| --- | --- | --- |
| complete serial suite wall clock | < 300 s | `complete_suite_wall_clock_seconds = 1.602`; lease `observed_wall_clock_seconds = 1.5102` (clean run from an empty artifact root) |
| generated/test media | ≤ 256 MiB | `59` files, **45 767 B = 0.0436468 MiB**; byte-identical to `observed_peak_disk_mib` (`0.043646812438964844`) |
| max concurrent heavy children | == 1 | `observed_max_heavy_children = 1`, `configured_concurrency = 1`; structurally enforced by the runner's serial loop and by `test_lease.test_second_concurrent_holder_is_refused` (O_EXCL lease lock, green) |

The 300 s and 256 MiB ceilings are also exercised by real breach tests in `test_lease`
(`test_disk_ceiling_breach_is_recorded_as_resource_failure`,
`test_wall_clock_breach_is_recorded_as_resource_failure`) — green, not constant assertions.

Determinism: two consecutive clean runs produced **byte-identical**
`docs/gate3/run-manifest.json`; `lease-evidence.json` differs only in its monotonic
timestamps / measured wall clock, which is by design for a measurement record.

### 6. Implementation receipt (Task 37 script) — exit 0, claimable

```
$ PYTHONPATH=src python3 scripts/make-gate3-receipt.py \
    --candidate-sha "$(git rev-parse HEAD)" --passed 231 \
    --suite-command 'bash scripts/run-gate3-suite.sh' ; echo EXIT=$?
EXIT=0
{ "m3_would_be_claimable": true, "m3_blocked_by": null, "evidence_errors": [],
  "verifier_entry_point_id": "gate3.verify.run_verification",
  "agreement": "AGREE", "independent_of_producer": true,
  "claimed_subject_ref": "ref_eba0fd20471b65ac", "vfr_basis": "measured_span",
  "discriminating_vfr_passed": true, "control_vfr": "false",
  "discriminating_fixture_vfr": "true",
  "container_sha256": "e620e16b854817443b1b6876bd6abc208ebd696727fc68e30b15d8ad02307567" }
```

`docs/gate3/evidence/receipt.json` carries a populated `NOT_OBSERVED` (6 entries) and
`maturity_claimed: "M1_CONTRACTED"`, i.e. it does **not** advance maturity.

### 7. Tests that do not exist / are not collected / are claimed to pass but do not

Every task's claimed `OK (N tests)` was compared against the actually collected count for
that task's module. **37 of 38 tasks match exactly.** One mismatch:

- **Task 30 → `tests/gate3/test_verify.py`: plan claims `OK` (8 tests) (line 5178); the
  plan supplies only 3 test methods** (lines 4962–4995), and the materialized module
  collects exactly 3:

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_verify -q
Ran 3 tests ... OK
```

The five additional cases the plan names ("the four re-derivation, disagreement …
and the A.10 conformance case") exist in **no** fenced block. They are also unreachable in
that module under the plan's own R-15, because they need `gate3.container`, created by
Task 31. (The underlying capability is covered elsewhere — `test_m3_revision` asserts real
`DISAGREE` re-derivations, `test_schemas` asserts the A.10 required field set — but not as
the tests Task 30 claims.)

No test module is missing or uncollected: all 38 `Run:` module references resolve to
materialized modules; 0 skips anywhere.

RED-step spot checks (falsification attempts, both reproduce the plan's stated failure):

- Task 26 Step 2 — with no `schemas/gate3/`: `FileNotFoundError: [Errno 2] No such file or
  directory: 'schemas/gate3/ingress_candidate.json'` — exactly as the plan claims (observed
  incidentally during a first, intentionally incomplete materialization pass).
- Task 30 Step 2 — with `src/gate3/verify.py` removed: `FAILED (errors=1)`,
  `ModuleNotFoundError: No module named 'gate3.verify'` — as claimed.
- Task 38 Step 2 — with `scripts/run-gate3-suite.sh` removed:
  `FileNotFoundError: [Errno 2] No such file or directory: 'scripts/run-gate3-suite.sh'` —
  as claimed.

### Repository integrity (this lane)

```
$ git -C <repo> status --porcelain
 M docs/agent-runs/run-20260914-gate3-evidence-integrity-closure/ledger.md   <- not written by this lane
?? .agents/                                                                  <- harness skills, pre-existing
?? docs/agent-runs/run-20260914-gate3-evidence-integrity-closure/lanes/      <- lane-memo directory
$ ls src/gate3 tests/gate3 schemas/gate3 docs/gate3
No such file or directory (all four)
```

No `src/gate3`, `tests/gate3`, `schemas/gate3`, `docs/gate3` path exists in the repository,
and `git ls-files` shows no gate3 path tracked. No repository file was created, modified,
checked out, reset, stashed or cleaned by this lane other than this memo. No network access,
no model download, no protected/archive media touched, no real media rendered or edited.

## Blockers (VERIFIED BLOCKING / VERIFIED MATERIAL)

**No VERIFIED BLOCKING finding.** Nothing found invalidates the plan's claimed GREEN: the
authoritative runner, all 38 modules, and the receipt reproduce end-to-end on the plan's own
bytes. Three VERIFIED MATERIAL defects, all in declared-but-unspecified deliverables and one
test-count claim:

1. **VERIFIED MATERIAL — `scripts/verify-gate3.py` is declared but its content is never
   specified anywhere in the plan.**
   - Plan refs: line 119 (§1 one-line description only), line 4958 (Task 30 `**Files:** Create
     … scripts/verify-gate3.py …`), line 5184 (Task 30 Step 5 `git add … scripts/verify-gate3.py`).
     No fenced block, and no prose body, defines it.
   - Reproduced: `git add scripts/verify-gate3.py` → `exit 128`,
     `fatal: pathspec 'scripts/verify-gate3.py' did not match any files`.
   - Impact: Task 30 Step 5's commit command cannot succeed as written; the plan's §5
     placeholder-scan claim ("every step carries runnable code or an exact command") does not
     hold for this deliverable. No runtime path imports it, so the suite/runner/receipt are
     unaffected.

2. **VERIFIED MATERIAL — `docs/gate3/implementation-receipt.md` is declared and `git add`ed
   but no block or command produces it.**
   - Plan refs: line 122 (§1), line 5980 (Task 37 `**Files:**`), line 6533 (prose requirements
     only: "Scope and boundary", "Observed checks", "Reproducibility", explicit
     `NOT_OBSERVED`, maturity `M1_CONTRACTED`), lines 6541 and 6877 (`git add`).
   - Reproduced: the task's own script writes `receipt.json`, not the markdown, so after
     running Task 37's exact command the file is absent and both `git add` lines fail.
   - Impact: milder than (1) — the prose does specify *what* the artifact must contain, so a
     human/agent implementer can author it; materializing fenced blocks alone cannot.

3. **VERIFIED MATERIAL — Task 30's acceptance evidence is not reproducible: it claims
   `OK` (8 tests) for a module the plan defines with 3 tests** (line 5178 vs lines 4962–4995;
   see §7 above). An executor can never observe the stated Step 4 output, and the 5 named
   cases are absent from the plan.

## Non-blocking observations

- **R-15's recorded justification is overstated (does not change the plan's behaviour).**
  Lines 7705–7710 / 7769–7776 state that ascending heading order "would fail at Task 30 …
  an import failure". Falsification test: with `src/gate3/container.py` deleted (Task 31 not
  yet executed), `PYTHONPATH=src python3 -m unittest tests.gate3.test_verify -v` → `Ran 3
  tests … OK`. Task 30's three tests never call `_re_derive`, so the lazy import never fires.
  The override is harmless but is not load-bearing for Task 30's own module.
- **`src/gate3/gate_guard.py` is created by Task 29 (line 4881) but is absent from the §1
  file map (lines 67–97, 27 entries).** §6.2/S-5 record the removal of the *differently named*
  `contract_guard.py`; `gate_guard.py` is a separate omission. The file is materialized and
  used correctly, so this is documentation drift only.
- **Task 38 Step 5's `--passed <observed>` is an unfilled placeholder** (line 6875), and the
  authoritative runner emits no test count in its JSON stdout (`modules_executed`, not
  `tests`). An executor must obtain the number some other way. The value only gates
  `passed > 0` in `build_receipt`, and I used the independently measured 231.
- **`observed_max_heavy_children` is the lease's own accounting**, produced by the same
  process that could violate it (`heavy_child_enter`/`exit` around each `subprocess.run`).
  It is corroborated structurally by the serial loop and by the green
  `test_second_concurrent_holder_is_refused`, but it is not an independent observer.
- **`lease-evidence.json` is not byte-reproducible across runs** (monotonic timestamps and
  the measured wall clock). This is inherent to a measurement record; the run manifest, which
  is the content-addressed artifact, is byte-identical across consecutive runs.
- The repository working tree was **not** clean at the moment of certification:
  `docs/agent-runs/run-20260914-gate3-evidence-integrity-closure/ledger.md` shows as
  modified and `docs/agent-runs/.../lanes/` as untracked. Neither was written by this lane
  (this lane wrote only this memo, at `06:56`; the ledger mtime was `06:52`). Recorded so the
  main agent does not attribute them to Lane A.

## NOT_OBSERVED

- **Per-task RED→GREEN progression for all 38 tasks — NOT_OBSERVED.** Only the three RED steps
  listed in §7 were exercised; the remaining Step 2 "verify it fails" expectations were not
  re-enacted task-by-task, because this lane materialized the whole plan at once rather than
  replaying the plan's 38 sequential commits.
- **The plan's Step 5 commit commands — NOT_OBSERVED.** `git commit` was deliberately not run
  in the simulated tree for each task (measurement value nil, repo-write risk real), and the
  repository itself was never committed to. Consequence: the per-task `git add` pathspecs were
  resolved statically and exercised individually (that is how finding 1 was found), but the
  full commit sequence was not executed.
- **`docs/gate3/implementation-receipt.md` content — NOT_OBSERVED.** The plan specifies it only
  in prose; no artifact exists to compare against, so its conformance to the four required
  sections could not be checked.
- **Gate-0 non-regression by execution — NOT_OBSERVED**, for the plan's own stated reason
  (`pytest` absent: `python3 -m pytest --version` → `No module named pytest`). The plan's
  structural basis (no Gate-0 path created/modified/deleted) is consistent with what this lane
  observed: `git ls-files` shows no gate3 path and no Gate-0 path was touched.
- **Behaviour on a machine without the frozen authority blobs — NOT_OBSERVED.** The guard tests
  assert `git hash-object` equality with `c0b665d7…`/`351a03d8…`; I verified those two values
  match the repository's actual bytes at the base SHA, but not what happens elsewhere.
- **Real-media / provider / model paths — NOT_OBSERVED by design** (out of lane scope and
  unauthorized). No media was rendered or edited; `ffmpeg`/`ffprobe` were never invoked, and
  `src/gate3/*.py` contains no `subprocess` or `ffmpeg` reference at all, so the plan's code
  indeed does not need them.

## Artifacts

- Lane memo (only repository write):
  `docs/agent-runs/run-20260914-gate3-evidence-integrity-closure/lanes/cert-a-executability.md`
- Scratch (outside the repository): `/tmp/certA/materialize.py`, `/tmp/certA/tree/`,
  `/tmp/certA/materialize-log.json`, `/tmp/certA/permodule.json`,
  `/tmp/certA/final_runner.json`, `/tmp/certA/final_receipt.json`.
