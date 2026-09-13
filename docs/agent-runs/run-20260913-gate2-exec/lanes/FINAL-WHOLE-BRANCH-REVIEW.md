# FINAL-WHOLE-BRANCH-REVIEW — Gate 2 one-shot read-only review

**Skill:** `superpowers:requesting-code-review` (broad final reviewer, adversarial).
**Pinned range:** `70575fc7ce127cfc9c154be1733e7b8558ff527e` .. `0ea081a425e7e705e2c297c95ded4cec0521aaf9`.
**Independence:** no byte reviewed here was authored in this lane. Every reviewed byte was read with
`git show <sha>:<path>` or from a `git archive <sha> | tar -x` extraction under `/tmp/g2final`. No test was
run inside the worktree; every execution happened in `/tmp`. Exactly one worktree file was written: this memo.

---

## 0. MANDATORY LANE PREFLIGHT TUPLE (command-verified)

| Field | Value | Verification |
| --- | --- | --- |
| `repository_root` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `pwd` |
| `worktree_path` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `pwd`, `git rev-parse --show-toplevel` |
| `branch` | `controller/gate2/portfolio-v1` | `git branch --show-current` |
| `base_sha` | `70575fc7ce127cfc9c154be1733e7b8558ff527e` | `git rev-parse 70575fc7…` |
| `head_sha` (observed) | `0ea081a425e7e705e2c297c95ded4cec0521aaf9` | `git rev-parse HEAD` |
| `write_mode` | `REVIEW_ONLY` | one lane memo written |
| `allowed_write_paths` | `docs/agent-runs/run-20260913-gate2-exec/lanes/FINAL-WHOLE-BRANCH-REVIEW.md` | this file |

Pinned authority blobs re-verified by content address (not by name):

```
$ git rev-parse a4a8e3300a20412397b378b79cbdc613a3cce76b   -> a4a8e330…  (DELIVERED_PLAN_BLOB_SHA)
$ git rev-parse 0fee9ae94c1640e665edd98ac11305838fd099ec   -> 0fee9ae9…  (APPROVED_DESIGN_BLOB_SHA)
$ git rev-parse c0b665d70b311dd98b7ff9f4f564b2d5750ed17b   -> c0b665d7…  (SHARED_CONTRACT_BLOB)
$ git show c0b665d70b311dd98b7ff9f4f564b2d5750ed17b | shasum -a 256
87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa  -
$ git ls-tree 0ea081a4 -- docs/superpowers/plans/2026-09-13-gate2-m2-m3-synthetic-reliability-scaffolding.md \
      docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md
100644 blob a4a8e3300a20412397b378b79cbdc613a3cce76b  …plans/…scaffolding.md
100644 blob 0fee9ae94c1640e665edd98ac11305838fd099ec  …specs/…design.md
```

Range shape (17 commits = 16 TDD + 1 fix; 52 files, 4030 insertions / 5 deletions):

```
$ git rev-list --count 70575fc7..0ea081a4        -> 17
$ git log --oneline 70575fc7..0ea081a4 | head -3
0ea081a fix(gate2): bounded fix cycle for BATCH-1 and BATCH-2 review blockers
1e965c2 feat(gate2): Task 16 - derived evidence, verifier scans, CLI and M2/M3 receipts
ce422fb feat(gate2): Task 15 - fail-closed M2/M3 maturity verifier
```

Baseline execution in the read-only extraction (Python 3.14.7, matching `config/gate2/default.json`):

```
$ cd /tmp/g2final && PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/gate2 -t .
Ran 217 tests in 0.516s
OK
$ bash scripts/verify-gate2.sh
… all seven checks PASS …
Gate-2 verification complete      EXIT=0
```

---

## 1. Spec non-compliance — `M2-1`…`M2-9`, `M3-1`…`M3-8`

**Item verdict: BLOCKER.** Four criteria are not *decided* as the design states (M2-7, M2-8, M2-9, M3-4); the
other thirteen are decided, several by a weaker proxy (comments C-1…C-6).

### 1.1 `M2-9` — BLOCKER (see BLOCKER-1)

Design §11.1 requires "an independent certifier, operating before the first measured run, confirms **in
writing** that the sealed protocol can return `BR-1`". The committed evidence key calls the guard with literals
declared in the same statement:

`src/gate2/evidence.py:214-221`
```python
    # M2-9 - the meta-guard accepts the sealed protocol.
    try:
        result = check_clean_negative_reachable(
            declared_dispositions=[member.value for member in Disposition],
            bounds={"duplicate_work_count": 0}, observations_are_complete=True)
        evidence["metaguard_reachable"] = bool(result.reachable)
```

Nothing derived from the repository's own sealed protocol reaches this call. Probe (scratch copy, mutated
`_sealed_protocol` to carry `experiment_bounds={}` — a protocol for which the clean negative is undecidable
under the guard's own rule "no experiment-local bound is declared, so the negative is vacuous"):

```
sealed experiment_bounds = {}
metaguard_reachable = True
maturity = M3_SYNTHETIC_READY failed = ()
```

No written independent-certifier confirmation exists anywhere: `grep -rniE "meta.?guard|M2-9|certifier|
clean.?negative" docs/agent-runs/run-20260913-gate2-exec docs/gates/gate2 src/gate2` returns only
`M2-9: metaguard_reachable = True`, the Task-12 file list, and the plan's task header. The plan's Task 12
(`/tmp/g2rev/PLAN.md:2929-3046`) implements only the mechanical guard and states only
"Design reference: section 9.6, wired to criterion M2-9" — the design's written-certification requirement was
dropped by the plan, not by the implementer.

### 1.2 `M2-8` — BLOCKER (see BLOCKER-2)

Design §11.1 `M2-8`: "The §10.1 branch-closure conditions are recorded machine-readably, one per mechanism."
The committed key is derived from two things that are not §10.1:

`src/gate2/evidence.py:197-210`
```python
    # M2-8 - the closure register covers all thirteen classes exactly once.
    try:
        register = branch_closure_register()
        fault_register_complete = (
            len(register) == len(FAULT_CLASSES)
            and tuple(sorted(row["fault_class"] for row in register))
            == tuple(sorted(fault_class.value for fault_class in FAULT_CLASSES)))
        # Design M2-8 cites the design 10.1 per-mechanism branch-closure conditions,
        # recorded machine-readably in gate2.decision.REQUIRED_MEASURED_PATTERN.
        from gate2.decision import MECHANISMS, REQUIRED_MEASURED_PATTERN
        mechanism_closure_complete = all(
            REQUIRED_MEASURED_PATTERN.get(name) for name in MECHANISMS)
        evidence["branch_closure_recorded"] = bool(
            fault_register_complete and mechanism_closure_complete)
```

(a) `branch_closure_register()` is the **design §4** fault-class register for classes `(a)`–`(m)`
(`src/gate2/branch_closure.py:1-5`: "The Gate-2 branch-closure register for fault classes (a)-(m)"), not the
§10.1 mechanism set. (b) `REQUIRED_MEASURED_PATTERN` quotes the design **§10** "Minimal measured pattern for
later evaluation" column, not §10.1 — its `persistence` value is verbatim §10 (design line 559), not §10.1's
T1 PASS/FAIL limb. (c) The second conjunct cannot be False:

```
$ PYTHONPATH=src python3 -c "
from gate2.decision import MECHANISMS, REQUIRED_MEASURED_PATTERN
print(set(MECHANISMS)==set(REQUIRED_MEASURED_PATTERN))"
True
```

Both are module constants with the same nine keys, so `all(REQUIRED_MEASURED_PATTERN.get(name) …)` is
constant-vs-constant. The §10.1 content does exist in `gate2.experiments.EXPERIMENTS` (`oracle`,
`licensed_on_fail`), but `ExperimentOutcome.to_dict()` does not emit the oracle and is not keyed by mechanism:

```
$ PYTHONPATH=src python3 -c "… print(json.dumps(run_synthetic_protocol(spec)['experiment_outcomes'],indent=1)[:200])"
{ "experiment_id": "T1", "result": "PASS", "licensed_on_fail_points_to": null,
  "adoption": false, "artifact_digest": "bfe0d9a7…" }
```

The pre-execution plan-sanity lane had already recorded this (`DELIVERED-PLAN-SANITY.md` §7 comment **C2**:
"`M2-8`'s derived evidence key measures the §4 fault register, not the §10.1 per-mechanism closure the design
cites"), but the running Task 16 *added* the tautological second conjunct rather than aiming the key at
`EXPERIMENTS` (`git log -S "mechanism_closure_complete" -- src/gate2/evidence.py` -> `1e965c2`).

### 1.3 `M3-4` — BLOCKER (see BLOCKER-3)

Design §11.2 `M3-4`: each of `C1`–`C7` needs "at least one synthetic positive case and one false-suggestion
discrimination case", and §9.4 `S7` requires "testing each class's *establishing* **and** *false-suggestion*
patterns". `run_discrimination` is a pure function of the literal signal dicts declared in the same table it
validates, and no classifier or scenario consumes the cases:

`src/gate2/discrimination.py:87-91`
```python
def run_discrimination(case: DiscriminationCase) -> DiscriminationResult:
    """A case passes when the establishing signals hold AND the false signals fail."""
    positive_detected = all(bool(value) for value in case.positive_signals.values())
    false_rejected = not all(bool(value) for value in case.false_signals.values())
    return DiscriminationResult(case.case_id, positive_detected, false_rejected)
```

Every committed `positive_signals` dict is all-`True` and every `false_signals` dict contains at least one
`False` literal, so the key `class_discrimination_complete` (`evidence.py:252-259`) cannot be False. Probe —
flipping **one literal** (not any behaviour) flips the key:

```
(a) baseline                                       -> class_discrimination_complete = True
(b) C3 false_signals: not_rebuildable/illegal -> True -> class_discrimination_complete = False
```

Consumer set (`grep -rn "DISCRIMINATION_CASES|run_discrimination|case_for" src/gate2 tests/gate2`) is
`evidence.py` and `test_discrimination.py` only. `test_discrimination.py:25-28` "discriminates" `errno=8` by
`assertIn("observability", case.distinguisher.casefold())` — a substring check on prose. The honest
alternative reading (that M3-4 is a pure existence criterion over documented cases) is stated in BLOCKER-3.

### 1.4 `M2-7` — BLOCKER (see BLOCKER-4)

Design §11.1 `M2-7`: "All artifacts are local-only; every egress-blocked event records zero transmitted bytes,
and no protected media was read." The key decides only "no network import statement in `src/gate2/**/*.py`":

`src/gate2/evidence.py:77-84`
```python
def scan_egress_surface(repo_root: Path) -> bool:
    """True when the Gate-2 package contains no network import surface."""
    import re
    for path in sorted((repo_root / "src/gate2").rglob("*.py")):
```

Coverage: 17 scanned `.py` files versus 58 committed Gate-2 artefacts outside `__pycache__`
(`tests/gate2`, `config/gate2`, `schemas/gate2`, `scripts/`, `requirements/gate2.lock`, receipts). No carrier
for the criterion's second clause exists anywhere:

```
$ grep -rniE "transmitted|egress_blocked|egress-blocked|bytes_transmitted|protected_media|media_read" \
      src/gate2 tests/gate2 config/gate2 schemas/gate2 docs/gates/gate2
(NO carrier for zero-transmitted-bytes or protected-media anywhere)
```

The `m2-scaffolded-receipt.md` maps `M2-7 -> local_only_zero_egress`, so a reader of the receipt is told zero
egress was decided. No egress actually occurs in the range (verified below), so the material risk is a
false-scope receipt claim, not an uncontrolled egress.

### 1.5 Criteria that are decided, and how strongly

| Criterion | Verdict | Deciding bytes / command |
| --- | --- | --- |
| `M2-1` preregistration artifact + validator + contract digest | **PASS** (comment C-1) | six fixtures committed; `missing_digest.json`/`placeholder.json` rejected; contract sha256 = `87d3b05e…` |
| `M2-2` I1–I10 explicit + placeholder scan | **PASS** (comment C-1) | `protocol._reject_placeholders` walks all inputs at `seal()`; schema `placeholder:false`; `placeholder.json` rejected |
| `M2-3` deterministic protocol re-run | **PASS** (comment C-2) | `REPRESENTATIVE_PAYLOADS` set-equals `HARNESSED`; two `inject()` calls byte-identical; `verify-gate2.sh` all PASS |
| `M2-4` frozen surface unaltered | **PASS** (comment C-4) | constant recomputes over committed bytes (below); pyc-insensitive; no Gate-0 path changed |
| `M2-5` verifier fails closed, deterministic exit codes | **PASS** (comment C-3) | `evaluate_maturity` raises `MaturityError`; CLI returns exit 2 on `M4`; empty bundle -> `M1_CONTRACTED`, 17 failed |
| `M2-6` no §10 mechanism in lock files | **PASS** | pattern is byte-identical to design §11.1; `grep -Eiq` over `requirements/gate0.lock requirements/gate2.lock` -> no match |
| `M2-8` | **BLOCKER** | §1.2 |
| `M2-9` | **BLOCKER** | §1.1 |
| `M3-1` N>=2 with identical result digests | **PASS** | CLI `run` twice; `identity` equal on all six surfaces (`test_runner.py:38-42`) |
| `M3-2` clean negative exercised end-to-end | **PASS** | real run returns `BR-1` (probe below), through `decide()` inside `run_synthetic_protocol` |
| `M3-3` conservation violation fails closed | **PASS** | `JobLedger(planned=3)` + 1 SUCCEEDED -> `conservation_holds() is False` |
| `M3-4` | **BLOCKER** | §1.3 |
| `M3-5` emitted rows carry `adoption:false` | **PASS** (comment C-5) | emitted run disposition carries 9 rows, all `adoption is False` (probe below) |
| `M3-6` numeric non-placeholder bounds | **PASS** | `config/gate2/default.json` bounds numeric; `bound_scope` all `SYNTHETIC_PROTOCOL_TEST` |
| `M3-7` scope receipt states the boundaries | **PASS** | all four required phrases present in `scope-receipt.md` |
| `M3-8` no production claim in protocol/prereg/report | **PASS** (comment C-6) | design's exact pattern over the artifacts returns **no match** (below) |

`M3-2` / `M3-5` probes:

```
$ PYTHONPATH=src python3 -m gate2.cli run --seed 41
disposition BR-1 ; mechanism_eligible False ; n_mech_rows 9 ; all adoption false True
preconditions met ['P1'…'P8'] ; unmet [] ; steps S0…S9
```

`M3-8` with the design's **exact** pattern (`SLA|service level|production target|guarantee|availability
target|\bp99\b|\bp95\b`), case-insensitive, over `config/gate2 schemas/gate2 docs/gates/gate2/receipts`:

```
grep exit=1     # no match — the substance of M3-8 holds
```

The *implemented* pattern (`FORBIDDEN_CLAIM_PATTERN`, `evidence.py:30-33`) substitutes
`production sla|archive-scale guarantee` for bare `sla|guarantee` and exempts `scope-receipt.md`.
Narrower than the design states; see comment C-6.

---

## 2. Hidden Gate-0 repair — **PASS**

No Gate-0 path changed anywhere in the range:

```
$ git log --oneline --name-only 70575fc7..0ea081a4 | grep -iE "gate0"
(no gate0 file touched in any range commit)

$ git diff --stat 70575fc7..0ea081a4 -- src/gate0 schemas/gate0 config/gate0 tests/gate0 \
      scripts/verify-gate0.py docs/architecture docs/implementation-spec-v1.1.md \
      requirements/gate0.lock docs/gates/gate0
(empty)

$ git diff --name-only 70575fc7..0ea081a4 -- docs/architecture docs/implementation-spec-v1.1.md \
      docs/gates/gate0 docs/portfolio | wc -l
0
```

`DEP-1`, `DEP-2`, `DEP-3`, `DEP-4`, `DEP-10` appear only as synthetic fakes, predicates or
`UPSTREAM_PARKED_*` markers:

```
$ grep -rn "UPSTREAM_PARKED" src/gate2 tests/gate2 | grep -v Binary
src/gate2/model.py:70:            collected = collected + ("UPSTREAM_PARKED_DEP-2",)
src/gate2/model.py:209:        "markers": ["UPSTREAM_PARKED_DEP-4"],
src/gate2/branch_closure.py:27:    FaultClass.D_RETRY_FAILED_JOB: "UPSTREAM_PARKED_DEP-2",
src/gate2/branch_closure.py:28:    FaultClass.G_PROJECTION_REBUILD: "UPSTREAM_PARKED_DEP-4",
src/gate2/faults.py:165:                divergent_attempt_ids=divergent, markers=("UPSTREAM_PARKED_DEP-10",))
$ grep -rn "DEP-[0-9]" src/gate2 | grep -v Binary
… "Gate-2 serialization retains every field (contrast the parked Gate-0 DEP-3)."   # model.py:87
… "as DEP-10 and is not repaired here."                                           # model.py:265
```

`DEP-1` appears only in `scope-receipt.md:15` and `COORDINATOR_STATE.md:26` as prose about a parked
dependency; its representation is the synthetic workload generator (no Gate-0 stage body is imported or
called: `grep -rn "gate0" src/gate2` -> `gate0.identity` imports only). No commit body in the range claims a
Gate-0 repair:

```
$ git log --format='%h %s%n%b' 70575fc7..0ea081a4 | grep -inE "repair|remediat|fix.*gate.?0|gate.?0.*fix"
(exit 1 — no match)
```

---

## 3. Fabricated evidence — **BLOCKER**

**Item verdict: BLOCKER.** Four committed evidence keys are assertions that no run or observation can falsify
(§1.1, §1.2, §1.3, and the `adoption`/`M3-5` literal below); the M2-7 key name and the M2 receipt overstate
what is derived (§1.4); and the delivered plan carries a digest/count that does **not** recompute.

Keys that cannot fail, exhaustively:

| Key | Why it cannot fail |
| --- | --- |
| `metaguard_reachable` | guard invoked with literal `declared_dispositions`/`bounds`/`observations_are_complete` |
| `branch_closure_recorded` (mechanism half) | `all(REQUIRED_MEASURED_PATTERN.get(n) for n in MECHANISMS)`; constant key sets |
| `class_discrimination_complete` | `all(...)` over literals in the same table the function reads |
| `dispositions_adoption_false` | `_rows()` hard-codes `"adoption": False` (`decision.py:100`); the check re-reads that literal |

`M3-5` probe (`evidence.py:262-271`), showing the key is derived from a throwaway call with a meaningless
metric, not from the `M3-1` emitted artifacts the design requires:

```
result = decide(bounds={"x": 10},
                observations={"x": Measurement.measured(metric_id="x", value=99, unit="count",
                                                        derivation="derived check")},
                classification={"x": DeficitClass.C3}, crossing_reproduced=True)
```

Keys that are genuinely derived and falsifiable: `preregistration_validates`, `placeholder_rejected`,
`fault_protocol_repeatable`, `frozen_surface_unchanged`, `verifier_fails_closed`,
`no_mechanism_dependency`, `local_only_zero_egress` (narrowly), `two_runs_identical`,
`clean_negative_exercised`, `conservation_fail_closed`, `bounds_numeric_non_placeholder`,
`scope_receipt_present`, `no_forbidden_claim`.

**Digests / counts.** The **code** constant recomputes exactly over committed bytes; the **plan's** stated
value does not:

```
$ python3 (exact algorithm: per-tree sorted rglob order, sha256 per file, JSON, sha256)
per-tree counts: {'src/gate0': 34, 'schemas/gate0': 15, 'config/gate0': 1, 'tests/gate0': 49} total 99
computed (committed bytes): a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af
code const               : a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af   match: True
plan value               : 2069f2e009233218637961ed0ce26e76ec8dc67bb82e390a0a9e3526c0c7dfa7   match: False
```

Adding a gitignored `.pyc` does not change it; changing a committed Gate-0 byte does:

```
$ add src/gate0/__pycache__/probe2.cpython-314.pyc -> before a814a03853110bec after a814a03853110bec equal True
$ printf '\n' >> src/gate0/identity.py (scratch)    -> mutated digest ef6216570cb52e52dbc3fad5d91638d1…
```

The plan text still carries the superseded value and the stale count — `PLAN.md:28` "`GATE0_SURFACE_
AGGREGATE_SHA256` (109 files …) | `2069f2e0…`" plus four more copies at `PLAN.md:187, 235, 256, 4487`.
The BATCH-1 reviewer recommended updating the plan copies as well; the fix commit re-derived the constant in
`src/gate2/__init__.py`, `config/gate2/default.json`, `tests/gate2/unit/test_package.py` and
`scripts/verify-gate2.sh` but left the plan blob untouched (documented in the fix commit body; see comment
C-10). No receipt, config, schema or script in the committed tree still carries `2069f2e0…`:

```
$ grep -rn "2069f2e0" <HEAD tree>   ->  only docs/superpowers/plans/…:28,187,235,256,4487
```

**Claim the code does not derive.** `m2-scaffolded-receipt.md` maps `M2-7 -> local_only_zero_egress`; the code
derives "no network import statement under `src/gate2`", not "zero transmitted bytes / no protected media"
(§1.4). That is a receipt criterion→key mapping whose key name asserts more than the derivation.

---

## 4. Maturity by fiat — **BLOCKER**

**Item verdict: BLOCKER** for the genuine-truth question; the fail-closed plumbing itself is correct.

Trace, CLI to evidence:

```
$ PYTHONPATH=src python3 -m gate2.cli maturity
{ "claims": ["M3_SYNTHETIC_READY"], "failed_criteria": [], "m2_passed": true, "m3_passed": true,
  "m4_ready": false, "maturity": "M3_SYNTHETIC_READY", "mechanism_justified": false,
  "reliability_deficit_observed": false, "report_digest": "a089ca27…" }
$ PYTHONPATH=src python3 -m gate2.cli maturity --request-maturity M4_OUTCOME_GATED_READY ; echo exit=$?
MaturityError: M4_OUTCOME_GATED_READY cannot be claimed: it requires a frozen authorized real workload, …
exit=2
```

* **Can `M3_SYNTHETIC_READY` be reached without all 17 criteria being genuinely true? — YES.**
  `m3_passed = m2_passed and all(M3)`, and `m2_passed = all(M2)` (`maturity.py:84-91`), so *formally* all 17
  booleans must be `True`. But four of the 17 booleans are true by construction (§1.1, §1.2, §1.3, §3), so the
  maturity is reached while `M2-9`, `M2-8` and `M3-4` are nominal. Proof that the criterion can be false while
  the key stays true is in §1.1 (empty bound set -> still `M3_SYNTHETIC_READY`, `failed_criteria = ()`).
* **Can `M2_SCAFFOLDED` be reached without every `M2` criterion? — NO** (structurally).
  `if requested_maturity == "M2_SCAFFOLDED" and not m2_passed: raise MaturityError` (`maturity.py:93-94`);
  `test_M2_requires_every_M2_criterion` proves it. The *criteria* are nonetheless nominal in the same way.
* **Is `M4` unreachable? — YES.** `evaluate_maturity` raises for `M4` before any other branch
  (`maturity.py:65-70`); `MaturityReport.m4_ready` is always `False`; the CLI refuses with exit 2; no other
  code path constructs a maturity string.
* `reliability_deficit_observed` and `mechanism_justified` are hard-coded `False` in the report
  (`maturity.py:96-98`). Correct-by-design today (no real deficit exists), but they are un-falsifiable fields
  in an artifact a reader may treat as derived.

---

## 5. `BR-1` and branch reachability — **PASS**

A real synthetic run returns `BR-1`; `BR-2`, `BR-3`, `BR-9` are separately reachable; `BR-4`…`BR-8` are each
exercised by committed tests.

```
$ PYTHONPATH=src python3 - <<'PY'   (probe over decide() and run_synthetic_protocol())
BR-1 … BR-9  ->  BR-1 BR-2 BR-3 BR-4 BR-5 BR-6 BR-7 BR-8 BR-9   (one line per branch, all distinct)
real synthetic run [clean]    -> BR-1
real synthetic run [denied]   -> BR-2
real synthetic run [invalid]  -> BR-3
real synthetic run [P6 unmet] -> BR-9
```

Committing tests: `tests/gate2/unit/test_decision.py:19-73` covers `BR-1`…`BR-8` individually (including
`BR-4` `DEFICIT_NOT_REPRODUCED`, `BR-5` `CLASSIFICATION_AMBIGUOUS`, `BR-6` `NO_MECHANISM_MAPPED`, `BR-7`
`INSUFFICIENT_OBSERVABILITY`, `BR-8` `MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION` with
`adoption is False`); `tests/gate2/integration/test_runner.py:55-65` covers `BR-1`, `BR-2`, `BR-3`, `BR-9`
through the runner. `disposition` enum, schema `enum` and design §9.5 codes match one-for-one
(`schemas/gate2/disposition.json`).

---

## 6. Mechanism leakage — **PASS** (comment C-9)

No Gate-2 artifact installs, adopts, procures or prototypes a durable service. The `T1`–`T9` licences are
design-faithful:

`src/gate2/experiments.py:29-48`
```python
    FalsificationExperiment("T3", "gate2.queue", "poisoned_item_injected",
                            "per-item isolation and target conservation hold",
                            "NO_MECHANISM_MAPPED"),
    FalsificationExperiment("T4", "gate2.scheduler", "serial_workload_bounded",
                            "the serial implementation completes within the declared session",
                            "DIGEST_BOUND_SUCCESSOR_ATTEMPT"),
    FalsificationExperiment("T6", "gate2.lease", "heavy_exec_overlap_observed",
                            "no overlap and blocking within the preregistered budget",
                            "lease", limb_conditional=True,
                            limb_outcomes=(("a", "ENFORCE_EXISTING_SERIAL_RULE"), ("b", "lease"))),
    FalsificationExperiment("T8", "gate2.drive", "local_fixture_only",
                            "every declared dimension is exercisable locally",
                            "NOT_NEEDED_BY_GATE2"),
```

* `T8` never licenses materialization: FAIL -> `NOT_NEEDED_BY_GATE2`, PASS -> `None`
  (`test_t8_fail_means_not_needed_and_pass_licenses_nothing`).
* `T4` licenses a digest-bound successor attempt, not a scheduler
  (`test_t4_fail_licenses_a_digest_bound_successor_attempt_not_a_scheduler`).
* `T3` maps to no mechanism. `T6` is limb-conditional and raises `ValueError` when a limb is missing.
* Every mechanism row is `adoption: false` on every branch, including `BR-8`
  (`decision.py:97-108`, `test_mapped_reproduced_deficit_yields_BR8_without_adoption`).
* Language sweep over `config/gate2 schemas/gate2 docs/gates/gate2/receipts src/gate2 tests/gate2` for
  `install|deploy|adopt|procure|prototype|provision|vendor|purchase` returns only negations ("never adopts a
  mechanism", "No mechanism is adopted") and rejection fixtures ("adopt redis for durability" — a fixture
  whose purpose is rejection).

Comment **C-9**: `MECHANISM_BY_CLASS` maps `C2 -> scheduler`, `C5 -> retry-backoff`, `C6 -> queue`, none of
which matches the §10 row for that mechanism (scheduler = starvation/makespan regression; retry = transient
recurrence where retry-as-new-attempt succeeds; queue = arrival rate exceeding service rate). `BR-8` only
licenses later evaluation and adoption stays `false`, so this is mapping fidelity, not adoption leakage.
Comment **C-13**: the post-fix word-boundary mechanism guard (`protocol._MECHANISM_PATTERN`) would not match a
word-glued identifier such as `redis_cache` or `sqlite3` in a preregistration (already recorded as
`FIX-CLOSURE-REVIEW.md` C-3).

---

## 7. Production-claim leakage — **PASS**

Sweep of every Gate-2 artifact for production SLA / availability / throughput / latency / archive-scale / `M4`
claims:

```
$ grep -Einr 'SLA|service level|production target|guarantee|availability target|\bp99\b|\bp95\b' \
      config/gate2 schemas/gate2 docs/gates/gate2/receipts
grep exit=1      # no match
```

`M4` appears only as a refusal: `src/gate2/maturity.py:65-70` (raise), `maturity.py:23` (`M4` constant),
`docs/gates/gate2/receipts/scope-receipt.md:11` "`M4_OUTCOME_GATED_READY is not claimed`",
`m3-synthetic-ready-receipt.md:22` "`M4` is not claimed". No throughput/latency/archive-scale figure exists in
any Gate-2 artifact. Every numeric bound is labelled experiment-local:

```
$ python3 -c "import json;c=json.load(open('config/gate2/default.json'));print(c['experiment_bounds'],c['bound_scope'])"
{'duplicate_work_count': 0, 'recovery_attempt_count': 2, 'conservation_residual': 0}
{'duplicate_work_count': 'SYNTHETIC_PROTOCOL_TEST', 'recovery_attempt_count': 'SYNTHETIC_PROTOCOL_TEST',
 'conservation_residual': 'SYNTHETIC_PROTOCOL_TEST'}
```

`runtime.observed_version: 3.14.7` is a measured host fact, not a production claim; the design's Gate-0
retrieval diagnostics (20/24, 5/24, 3/6) appear nowhere. Out-of-range note: `COORDINATOR_STATE.md:14-16`
(authority document, not in the range) still states `Maturity: M1_CONTRACTED` and prohibits `M4` — no `M4`
claim, so no leakage, only staleness (comment C-12).

---

## 8. Shared-contract mutation — **PASS**

```
$ git rev-parse 70575fc7:docs/architecture/CANONICAL_CONTRACTS.md -> c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
$ git rev-parse 0ea081a4:docs/architecture/CANONICAL_CONTRACTS.md -> c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
$ git show c0b665d7… | shasum -a 256                              -> 87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa
$ git diff --name-only 70575fc7..0ea081a4 -- docs/architecture    -> (empty)
```

No new evidence class, status namespace, interval domain or idempotency field was added to the contract — it
is byte-identical to its pinned blob, so the question is vacuous for the contract itself. Gate-2-local
surfaces were checked for drift too:

* evidence classes are exactly the design's five (`measure.py:14-20`, `protocol.py:27-33`); `NOT_OBSERVED` is
  a status sentinel with `evidence_class is None`, never a class;
* `grep -rnE "interval|domain" src/gate2` -> none (no new typed coordinate domain);
* the logical idempotency key is still the five-part formula excluding `target_set_digest`, per `AR-5A`
  (`model.py:31-43`; `test_idempotency_key_excludes_target_set_digest`).

---

## 9. Incorrect evidence class — **PASS** (comment C-7)

* `MEASURED` is accepted only with a non-empty `derivation` and one of the five canonical classes
  (`measure.py:44-55`); `NOT_OBSERVED` is a status with `evidence_class=None` and requires a reason that
  contains no decision label (`measure.py:57-63`) — a decision label or `NOT_OBSERVED` presented as a class
  raises `ValueError` (`test_measure.py:36-49`).
* The runner labels exactly two `MEASURED` values, both deterministic functions of the named synthetic
  fixture/ledger: `synthetic_cost_units` ("sum of fixture stage cost_units") and `duplicate_work_count`
  ("ledger.duplicate_work_count()"). Wall-clock is quarantined to `NON_IDENTITY_OBSERVATIONS` and carries no
  evidence class.
* No decision label or maturity string is emitted as a measurement anywhere.
* Comment **C-7**: `gate2.cli decide` emits a `MEASURED` value with a derivation that names an object that
  does not exist in that path — `Measurement.measured(metric_id="duplicate_work_count", value=0, …,
  derivation="synthetic ledger with no duplicate work")` while `grep -n "ledger" src/gate2/cli.py` finds no
  ledger. The value is a literal, and the derivation is prose. Not on any maturity path, but it is an
  emitted artifact asserting false provenance.

---

## 10. Unsafe or nondeterministic behaviour — **PASS**

```
$ grep -rnE 'sleep|alarm|thread|Thread|signal|hostname|getpid|getppid|os\.environ|tempfile|mkstemp|
             random\.|time\.|datetime|uuid|platform\.|socket|subprocess|os\.system|shutil' src/gate2
runner.py:89 :    started = time.perf_counter()
runner.py:190:            "wall_clock_seconds": time.perf_counter() - started,
workload.py:117:    rng = random.Random(spec.seed)
… (dogfood docstrings only: "never sleeps", "no sleeping, no timers, no threads, no signals, no wall-clock reads")
```

* No `sleep`/`alarm`/thread/signal/hostname/PID/temp-path use. The single wall-clock read is
  `time.perf_counter()`, is placed only in `NON_IDENTITY_OBSERVATIONS = ("synthetic_cost_units",
  "wall_clock_seconds")`, and never reaches `decide`, `evaluate_maturity`, or any identity digest.
* Severity-relevant functions are pure: `inject`, `run_discrimination`, `decide`, `rebuild_projection`,
  `recovery_predicates`, `branch_closure_register`, `evaluate_maturity`, `check_preconditions`.
  `random.Random(spec.seed)` is instance-local (no global `random` state).
* Fixture generation is seed-pure and hash-seed independent across fresh processes and under `-O`:

```
$ for s in 0 1 12345 random; do PYTHONHASHSEED=$s python3 -c "…fixture/freeze/disposition/projection/measurement digests…"; done
0        c3d970226d0be0fe 1e09d4fb587d1146 19d78f524370c701 2c1032dcafbbc202 3091aea93feee6e1
1        c3d970226d0be0fe 1e09d4fb587d1146 19d78f524370c701 2c1032dcafbbc202 3091aea93feee6e1
12345    c3d970226d0be0fe 1e09d4fb587d1146 19d78f524370c701 2c1032dcafbbc202 3091aea93feee6e1
random   c3d970226d0be0fe 1e09d4fb587d1146 19d78f524370c701 2c1032dcafbbc202 3091aea93feee6e1
$ PYTHONHASHSEED=7 python3 -O -c "…"   -> c3d970226d0be0fe 19d78f524370c701
```

  (`digest_json` -> `gate0.canonical_json.canonical_bytes` -> `json.dumps(sort_keys=True, …, allow_nan=False)`;
  `opaque_id` -> sha256, not Python `hash()`.)
* Nothing in `src/gate2` writes to disk at all: `grep -rnE "write_text|write_bytes|open\(|mkdir|unlink|rename"
  src/gate2` returns only `dataclasses.replace` (`protocol.py:192`) and read-only `Path(...).parents[2]`
  roots. The only write in the whole surface is in a **test**
  (`tests/gate2/unit/test_package.py::test_the_frozen_surface_digest_ignores_gitignored_bytecode`, which
  creates a `.pyc` under `REPO_ROOT` and unlinks it) — containment is per-test under the extracted tree.

---

## 11. False receipt claims — **BLOCKER (documentary, BLOCKER-5)**

**Item verdict: BLOCKER.** Every criterion→evidence-key mapping matches the code, and the scope receipt's
statements are true of the code; but the certified-candidate distinction is asserted without a candidate SHA,
and the M3 receipt was not re-issued after a code-changing commit.

Mapping check, parsed from the committed receipts and compared with `gate2.verify`:

```
m2-scaffolded-receipt.md   receipt keys == code keys  MATCH: True
m3-synthetic-ready-receipt.md  receipt keys == code keys  MATCH: True
```

Scope receipt — every statement verified true of the code: "not production outcomes" (§7),
"No mechanism is adopted" / all nine `adoption: false` (§6), "`M4` is not claimed" (§4), "Parked dependencies
(`DEP-1`, `DEP-2`, `DEP-3`, `DEP-4`, `DEP-5`, `DEP-6`, `DEP-7`, `DEP-9`, `DEP-10`) … were **not repaired**"
(§2; `DEP-8` correctly omitted because `AR-2` resolved it), "No protected or real media was read. No provider
or cloud request was made. No model was downloaded or changed. The shared contract was consumed and never
modified" (§2, §7, §8). `M3-7`'s required phrases all present.

The defect is the candidate/bookkeeping distinction:

```
$ 40-hex SHAs named in the receipts
m2-scaffolded-receipt.md     : ['0fee9ae9…' (design blob), 'a546e65b…' (erratum commit), 'c0b665d7…' (contract blob)]
m3-synthetic-ready-receipt.md: ['0fee9ae9…', 'c0b665d7…']           <- no candidate commit SHA
scope-receipt.md             : []
```

`m3-synthetic-ready-receipt.md` states "this receipt records the **certified candidate** code revision that
produced the evidence. Any later documentation or bookkeeping commit has a different SHA and does not claim
that verification ran there" — yet it records no revision, and HEAD is a **code**-fix commit (`0ea081a`:
`src/gate2/evidence.py`, `src/gate2/model.py`, `src/gate2/faults.py`, `src/gate2/protocol.py`,
`src/gate2/workload.py`, `tests/…`) after the receipt's own commit (`1e965c2`). At the revision that produced
the receipt, the M3 evidence did not reproduce on a clean checkout (BATCH-1 BLOCKER-1: the frozen-surface
constant was a digest of this host's gitignored `__pycache__`), and at HEAD the receipt's evidence keys are
produced by different code. The receipt therefore cannot be tied to a code state whose M3 claim holds.

No other receipt claim is unsupported: neither receipt asserts a value the code does not derive, and the
mapping tables are exact.

---

## 12. The one authorized shared-file change — **PASS**

```
$ git diff 70575fc7..0ea081a4 -- scripts/verify-workspace.sh
@@ -241,17 +241,19 @@
 # Gate-0 and Gate-2 implementation are separately authorised under src/gate0/ and…
   ! -path 'src/gate0/*' \
+  ! -path 'src/gate2/*' \
   -print -quit)"
-  pass 'source files are limited to src/README.md and authorized src/gate0/ paths'
+  pass 'source files are limited to src/README.md and the authorized src/gate0/ and src/gate2/ subtrees'
-  fail "unexpected source file exists outside authorized paths: $unexpected_source_path"
+  fail "unexpected source file exists outside the authorized gate0/gate2 subtrees: $unexpected_source_path"
```

One hunk; exactly one predicate line added (`! -path 'src/gate2/*'`); otherwise only the four comment lines
and the two message strings. No other `scripts/verify-workspace.sh` behaviour changed, and no other shared
file is touched by the range (52 changed paths, all under `src/gate2`, `tests/gate2`, `schemas/gate2`,
`config/gate2`, `requirements/gate2.lock`, `scripts/verify-gate2.sh`, `scripts/verify-workspace.sh`,
`docs/gates/gate2/receipts/`). File mode unchanged (`100755`). The allowlist remains deny-by-default for
every other path.

---

## NUMBERED BLOCKERS

### BLOCKER-1 — `M2-9` is not decided, and the design's written independent-certifier confirmation does not exist

**Where.** `src/gate2/evidence.py:214-221` (guard fed literals); design §11.1 `M2-9` / §9.6;
`docs/gates/gate2/receipts/m2-scaffolded-receipt.md` (`M2-9 -> metaguard_reachable`).

**Why it blocks.** (i) No artifact anywhere records an independent certifier's written confirmation that `BR-1`
is reachable and not nominal — a literal requirement of M2-9 that the plan's Task 12 dropped. (ii) Even the
mechanical proxy is not applied to the repository's sealed protocol: the guard is invoked with
`declared_dispositions=<the whole Disposition enum>`, `bounds={"duplicate_work_count": 0}` and
`observations_are_complete=True` written in the same call, so the key cannot fail. Proven: neutering the
protocol's bound set to `{}` (which makes the negative vacuous under the guard's own rule) still yields
`metaguard_reachable = True` and `M3_SYNTHETIC_READY`. Consequently `M2_SCAFFOLDED` (and therefore `M3`) rests
on a criterion that is nominal at best.

**Exact minimal correction.** (a) Implementation-level: derive the guard inputs from the sealed protocol
artifact — pass `declared_dispositions` and `bounds` read from `_sealed_protocol()`/the committed
preregistration, and set `observations_are_complete` from whether the protocol's declared metrics actually have
carriers — so the key can return `False`. (b) Plan-level, and partly beyond code: add the §9.6 statement to
the protocol artifact and record an independent certifier's written `BR-1`-reachability confirmation as a
committed Gate-2 artifact, then make `M2-9` require that artifact. (b) cannot be produced by the implementer
and requires an amendment to the approved plan (the plan's Task 12 code block and Task 16 mapping) —
**plan-level**; (a) is **implementation-level**. No architecture change is needed.

### BLOCKER-2 — `M2-8`'s evidence key does not decide the §10.1 per-mechanism branch-closure criterion

**Where.** `src/gate2/evidence.py:197-210`; `src/gate2/branch_closure.py`; `src/gate2/decision.py:64-74`;
design §11.1 `M2-8`.

**Why it blocks.** The key is derived from (i) the design **§4** fault-class register `(a)`–`(m)` and (ii) the
design **§10** "minimal measured pattern for later evaluation" table, while the code comment claims design
"10.1". The §10.1 conditions (the `T1`–`T9` PASS/FAIL closure and their design-faithful licences) live in
`gate2.experiments.EXPERIMENTS`, are not keyed by mechanism, and their `oracle` field is not emitted by
`ExperimentOutcome.to_dict()`. The second conjunct
`all(REQUIRED_MEASURED_PATTERN.get(name) for name in MECHANISMS)` compares two module constants with identical
key sets, so it cannot be `False`. M2-8 is therefore satisfied by a boolean that does not measure the
criterion the design states.

**Exact minimal correction.** Build the machine-readable per-mechanism closure record from
`EXPERIMENTS` (mechanism name <- `T-id`, PASS oracle, `licensed_on_fail`, `limb_outcomes`), emit it in the run
artifact, and derive `branch_closure_recorded` from that record plus the §4 register — dropping the
constant-vs-constant conjunct. The required data already exists in `experiments.py`; the pre-execution
plan-sanity lane reached the same correction independently (`DELIVERED-PLAN-SANITY.md` §7 C2).
**Implementation-level**; no architecture change. The plan's Task 16 code block (which prescribed only the
register conjunct) would also need the corresponding text amendment — a plan edit, not a scope change.

### BLOCKER-3 — `M3-4`'s evidence key is self-referential, so no execution can falsify it

**Where.** `src/gate2/discrimination.py:39-91`; `src/gate2/evidence.py:252-259`;
`docs/gates/gate2/receipts/m3-synthetic-ready-receipt.md` (`M3-4 -> class_discrimination_complete`).

**Why it blocks.** `run_discrimination` is a pure function of the literal `positive_signals`/`false_signals`
dicts declared in the same table it validates; every committed positive map is all-`True` and every false map
contains a `False`, so the key is `True` on any input. Nothing consumes the cases except this function and its
own test — no classification procedure is exercised, so the design's §9.4 `S7` "testing each class's
establishing **and** false-suggestion patterns" does not occur; the `errno=8`/`C7` discriminator is asserted by
a substring check on prose (`test_discrimination.py:28`). Proven: flipping one literal (no behaviour change
possible) flips the key. *Honest alternative reading:* M3-4's text ("has at least one synthetic positive case
and one false-suggestion discrimination case") is an existence requirement and the seven documented cases
satisfy it; under that reading only the *evidence key* is defective. Either way the maturity claim is carried
by a boolean that cannot fail.

**Exact minimal correction.** Add a real deterministic classification predicate that consumes the per-class
signals (map a signal set to a `DeficitClass` or to "rejected as a false suggestion") and drive each
`DISCRIMINATION_CASES` entry through it, deriving `positive_detected`/`false_suggestion_rejected` from that
predicate's output rather than from the literals; keep the `C1`-vs-`C7` `errno=8` ownership as an executed
distinction. **Implementation-level** (one new pure function plus wiring); the plan's Task 11/16 code blocks
would be amended as text, which changes the plan blob identity but not the architecture.

### BLOCKER-4 — `M2-7`'s key decides a narrower proposition than the criterion, and the M2 receipt presents it as zero egress

**Where.** `src/gate2/evidence.py:77-84` (`scan_egress_surface`),
`src/gate2/evidence.py:191-195` (`local_only_zero_egress`);
`docs/gates/gate2/receipts/m2-scaffolded-receipt.md` (`M2-7 -> local_only_zero_egress`).

**Why it blocks.** The criterion quantifies over *all* artifacts and over two clauses — "every egress-blocked
event records zero transmitted bytes" and "no protected media was read" — for which **no carrier exists
anywhere** (`grep -rniE "transmitted|egress_blocked|bytes_transmitted|protected_media|media_read"` over all
Gate-2 artifacts returns nothing). The derivation covers only network **import statements** in `src/gate2/*.py`
(17 files), leaving 41 committed Gate-2 artefacts unscanned; egress via `subprocess`, dynamic import or a
non-`src` artefact, and any protected-media read, would leave the key `True`. The receipt maps `M2-7` to a key
whose name asserts zero egress, so the receipt claims more than the code derives. *Material risk is low*: no
egress and no media read actually occurs in the range (verified in §2, §7, §10), so the criterion's substance
holds vacuously today — but `M2-7` is not *decided*, and it gates `M2`.

**Exact minimal correction.** Derive the key from an explicit machine-readable local-only record: a scan of
every Gate-2 artefact directory plus a declared `egress_attempts = 0` / `transmitted_bytes = 0` /
`media_paths_read = 0` record produced by the run, and a check that no Gate-2 artefact references a media or
remote path. **Implementation-level** (extend `scan_egress_surface` to the whole Gate-2 artifact set and add
the zero-bytes/media record to the emitted run evidence); the plan's Task 16 scan block would be amended as
text. No architecture change.

### BLOCKER-5 — the `M3_SYNTHETIC_READY` receipt names no certified-candidate revision and was not re-issued after the code fix

**Where.** `docs/gates/gate2/receipts/m3-synthetic-ready-receipt.md` ("Distinction preserved" paragraph);
commits `1e965c2` (receipt) and `0ea081a` (code fix).

**Why it blocks.** The receipt asserts that it "records the **certified candidate** code revision that
produced the evidence" but names no commit SHA (the only 40-hex strings are the design blob and the contract
blob). HEAD is a **code**-changing fix commit after the receipt, so the revision that produced the receipt's
evidence is not the revision under review, and at that earlier revision the `M3` claim was not reproducible on
a clean checkout (BATCH-1 BLOCKER-1). The document therefore cannot substantiate the maturity claim it makes.

**Exact minimal correction.** Re-issue `m3-synthetic-ready-receipt.md` (and `m2-scaffolded-receipt.md`) naming
the exact candidate commit SHA that produced the evidence — i.e. `0ea081a4…` or a later commit at which
`scripts/verify-gate2.sh` exits 0 on a clean checkout — and state the bookkeeping-only commits separately.
**Implementation-level (documentation)**; no plan or architecture change.

---

## COMMENTS (non-blocking; recorded, not blockers)

* **C-1.** `M2-1`/`M2-2` evidence keys validate an in-memory document and one `hypothesis_id` placeholder;
  they do not validate the committed preregistration artifacts at a declared path nor that a validator exits 0
  on one. The artifacts and fixtures exist (`tests/gate2/fixtures/protocol/*.json`, six files) and are
  exercised by `test_protocol_fixtures.py`, so the capability is present; only the key is aimed short.
* **C-2.** `M2-3` is decided by two in-process calls of the same pure function, not by a harness re-run
  producing output digests.
* **C-3.** `M2-5` is decided by the *maturity* verifier's empty-bundle fail-closed property, not by the
  design's "verifier mode fails closed when the freeze digest or any precondition is unmet, with deterministic
  exit codes". `SealedProtocol.verify` raises `ProtocolError` and `check_preconditions` yields `P*` unmet, and
  the runner reaches `BR-9`, but no CLI exit code is derived from an unmet freeze digest/precondition.
* **C-4.** `M2-4`'s `FROZEN_SURFACE_TREES = ("src/gate0", "schemas/gate0", "config/gate0", "tests/gate0")`
  covers 99 files; the design's literal guard (`git diff origin/main -- schemas/ config/gate0/default.json
  src/`) also covered `requirements/gate0.lock`, `scripts/` and all of `schemas/`/`src/`. No committed check
  would notice a modified `requirements/gate0.lock`. The narrowing is recorded in the plan's own review table
  and is currently harmless: this lane independently confirmed `git diff 70575fc7..0ea081a4` is empty for every
  Gate-0 path.
* **C-5.** `M3-5`'s key is derived from a separate `decide()` call with a dummy metric (`metric_id="x",
  value=99`), not from the `M3-1` emitted run artifacts. The emitted artifact does carry the nine
  `adoption: false` rows (verified by CLI `run` and by two committed tests), so the substance holds.
* **C-6.** `M3-8`'s implemented pattern (`evidence.py:30-33`) omits the design's bare `sla` and `guarantee`
  alternatives and exempts `scope-receipt.md` from the scan, although the design scopes the scan to "any
  Gate-2 protocol, preregistration, or measurement report". Applying the design's exact pattern returns no
  match, so the substance holds; the implementation scans a narrower language than the design states.
* **C-7.** `gate2.cli decide` emits a `MEASURED` measurement whose stated derivation
  ("synthetic ledger with no duplicate work") names a ledger that does not exist in that code path
  (`cli.py:51-60`); the value is a literal `0`. No maturity path consumes it.
* **C-8.** Preconditions `P1`/`P2` are checked as non-empty workload/configuration identity, whereas design
  §9.3 defines `P1` as "the simplest admissible design … contains none of the §10 mechanisms" and `P2` as "the
  workload is exact, bounded, authorized; protected/archive media is out of bounds" (mechanism exclusion is
  enforced separately at `seal()`, media bounds are never checked). `P4` tests only that a
  `policy_decision_id` is bound, so a `DENY` yields `BR-2` and never `BR-9`, although design §9.5 assigns "a
  governed input lacks an effective `ALLOW` (`P4`)" to `BR-9`. The pre-execution plan lane recorded the
  P1/P2 half as `DELIVERED-PLAN-SANITY.md` §7 C4.
* **C-9.** `MECHANISM_BY_CLASS` maps `C2 -> scheduler`, `C5 -> retry-backoff`, `C6 -> queue`, which do not
  correspond to the design §10 establishing patterns for those mechanisms. `BR-8` only licenses later
  evaluation and `adoption` stays `false`, so no adoption is implied.
* **C-10.** The delivered plan (`a4a8e330…`) still carries the superseded `GATE0_SURFACE_AGGREGATE_SHA256`
  and the "(109 files)" count at `PLAN.md:28, 187, 235, 256, 4487`; the committed code value
  (`a814a038…`/99 files) is the one that recomputes over committed bytes. The fix commit documents the
  deviation but does not re-issue the plan blob, so plan text and code disagree on a frozen binding.
* **C-11.** `time.perf_counter()` is the only wall-clock/host entropy in `src/gate2`; it is confined to
  `NON_IDENTITY_OBSERVATIONS` and never feeds a decision. No host/PID/temp-path/environment entropy exists.
* **C-12.** Out of range but present at HEAD: `docs/gates/gate2/COORDINATOR_STATE.md` still says
  `Maturity: M1_CONTRACTED` and `Implementation authorization: NOT GRANTED`, and
  `docs/agent-runs/run-20260913-gate2-wp2/ledger.md:135` still reports the superseded digest `2069f2e0…` as
  `PASS`. Neither file is in the pinned range; recorded so the parent can decide whether to refresh them.
* **C-13.** Post-fix word-boundary mechanism matching (`protocol._MECHANISM_PATTERN`) misses word-glued
  identifiers (`redis_cache`, `sqlite3`), as already recorded in `FIX-CLOSURE-REVIEW.md` C-3. The `M2-6` lock
  scan is unaffected (plain substring regex).

---

## ITEM VERDICT SUMMARY

| # | Item | Verdict |
| --- | --- | --- |
| 1 | Spec non-compliance `M2-1`–`M2-9`, `M3-1`–`M3-8` | **BLOCKER** (M2-7, M2-8, M2-9, M3-4; 13 criteria pass, 6 with comments) |
| 2 | Hidden Gate-0 repair / `DEP-*` markers | **PASS** |
| 3 | Fabricated evidence / digests / counts | **BLOCKER** (four keys cannot fail; M2-7 key overstates; plan text carries a non-recomputing digest and count) |
| 4 | Maturity by fiat | **BLOCKER** (`M3` reachable while `M2-8`/`M2-9`/`M3-4` are nominal; `M2` fail-closed and `M4` unreachable = PASS) |
| 5 | `BR-1` and `BR-2`…`BR-9` reachability | **PASS** |
| 6 | Mechanism leakage / `T8`/`T4`/`T3`/`T6` licences | **PASS** (comment C-9, C-13) |
| 7 | Production-claim leakage | **PASS** |
| 8 | Shared-contract mutation | **PASS** |
| 9 | Incorrect evidence class | **PASS** (comment C-7) |
| 10 | Unsafe / nondeterministic behaviour | **PASS** |
| 11 | False receipt claims | **BLOCKER** (candidate-revision distinction not pinned; M3 receipt not re-issued after the code fix) |
| 12 | The one authorized shared-file change | **PASS** |

---

## FINAL VERDICT

### `BRANCH_BLOCKED`

Five numbered blockers. Four are genuine gaps between the approved design's `M2`/`M3` criteria and what the
committed evidence actually decides (BLOCKER-1 `M2-9`, BLOCKER-2 `M2-8`, BLOCKER-3 `M3-4`, BLOCKER-4 `M2-7`);
one is the documentary falsifiability of the maturity receipt (BLOCKER-5). Because `M2-9`, `M2-8`, `M2-7` and
`M3-4` each gate the maturity claim and three of them are decided by booleans that cannot fail, the claimed
`M3_SYNTHETIC_READY` is not earned at this revision.

All five minimal corrections are **implementation-level** in their primary form, and none requires an
architecture change. BLOCKER-1 additionally requires an amendment to the approved plan to add the §9.6
independent-certifier written confirmation that the plan dropped (that artifact can only be produced by an
independent certifier, not by the implementer); BLOCKER-2, BLOCKER-3 and BLOCKER-4 require the corresponding
plan code blocks to be amended as text, which changes the plan blob identity (`a4a8e330…`) and therefore
requires the owner to re-approve the corrected blob or to accept the corrected code against the delivered plan
with the deviation recorded — the same choice the plan's own review table already framed for its comments.

Everything else in the range is sound: no Gate-0 byte changed and no parked dependency was repaired; the
shared contract and both authority blobs are byte-identical to their pinned identities; the frozen-surface
digest recomputes over committed bytes and is insensitive to gitignored bytecode; `M4` is unreachable and
`M2` is fail-closed; a real synthetic run returns `BR-1` with `BR-2`/`BR-3`/`BR-9` separately reachable and
`BR-4`–`BR-8` test-covered; the `T1`–`T9` licences are design-faithful; no mechanism is adopted, installed or
recommended; no production or archive-scale claim appears; identity outputs are deterministic across
`PYTHONHASHSEED` and `-O`; and the single shared-file edit is exactly the authorized `src/gate2/*` allowlist
widening.
