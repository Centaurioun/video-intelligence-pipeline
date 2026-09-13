# Gate-2 `M2-9` Meta-Guard — Independent Certifier Confirmation

**Status:** SIGNED — the sealed synthetic protocol can reach `BR-1 NO_DEFICIT_OBSERVED`, and the
meta-guard fails closed on every failure mode I tested.

**Identity:** I am an **independent** certifier acting for criterion `M2-9`. I am not the
implementer of `src/gate2/metaguard.py`, `src/gate2/evidence.py`, `src/gate2/decision.py`, or
`src/gate2/runner.py`. I modified no implementation file. My only write is this confirmation.

**Certified against:**
- `APPROVED_DESIGN_BLOB_SHA` = `0fee9ae94c1640e665edd98ac11305838fd099ec`
  (`docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md`)
- `DELIVERED_PLAN_BLOB_SHA` = `a4a8e3300a20412397b378b79cbdc613a3cce76b`
  (`docs/superpowers/plans/2026-09-13-gate2-m2-m3-synthetic-reliability-scaffolding.md`)

---

## MANDATORY LANE PREFLIGHT TUPLE

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
branch=controller/gate2/portfolio-v1
base_sha=0ea081a425e7e705e2c297c95ded4cec0521aaf9
head_sha=0ea081a425e7e705e2c297c95ded4cec0521aaf9
write_mode=CANDIDATE_WRITE
allowed_write_paths=docs/gates/gate2/receipts/metaguard-certifier-confirmation.md
```

Observed with `git rev-parse HEAD`, `git rev-parse --abbrev-ref HEAD`. The worktree carries
pre-existing uncommitted modifications relative to this HEAD (see **Limitation L1** below);
`base_sha` and `head_sha` are the same controller HEAD I observed, as instructed.

---

## 1. The requirement I am certifying (quoted)

Design section 9.6, read from the approved design blob:

> ### 9.6 Meta-guard — the protocol must be able to return a clean negative
>
> A preregistered protocol that cannot produce "the simpler architecture passed and no mechanism
> is needed" is not a test but a procurement document. This capability must be stated in the
> protocol artifact and checked by an independent certifier **before** the first run.

Plan criterion `M2-9`, read from the delivered plan blob (section 11.1):

> - [ ] **M2-9** The §9.6 meta-guard is wired to a checkable criterion: an independent certifier,
>   operating before the first measured run, confirms in writing that the sealed protocol can
>   return `BR-1 NO_DEFICIT_OBSERVED` and that nothing in the protocol, exit criteria, or dependency
>   register makes that outcome unreachable or merely nominal.

Plan Task 12 (meta-guard) and Task 16 (`M2-9` evidence wiring) were read from the delivered plan
blob. Task 12 specifies `CLEAN_NEGATIVE = Disposition.NO_DEFICIT_OBSERVED.value` and a
`check_clean_negative_reachable` that fails closed on a missing `BR-1`, an empty bound mapping,
incomplete observations, and a requested (preselected) outcome. Task 16 wires `M2-9` to evidence
key `metaguard_reachable` and derives it from the *sealed* protocol's `experiment_bounds` plus
this certifier's written confirmation.

---

## 2. `check_clean_negative_reachable` exists and fails closed

```
$ PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -c "
from gate2.metaguard import CLEAN_NEGATIVE, check_clean_negative_reachable
from gate2.decision import Disposition
ALL=tuple(m.value for m in Disposition)
print('CLEAN_NEGATIVE =', repr(CLEAN_NEGATIVE))
print('A. missing BR-1:', check_clean_negative_reachable(declared_dispositions=['BR-2','BR-3'], bounds={'x':1}, observations_are_complete=True))
print('B. empty bounds:', check_clean_negative_reachable(declared_dispositions=ALL, bounds={}, observations_are_complete=True))
print('C. incomplete obs:', check_clean_negative_reachable(declared_dispositions=ALL, bounds={'x':1}, observations_are_complete=False))
print('D. preselected:', check_clean_negative_reachable(declared_dispositions=ALL, bounds={'x':1}, observations_are_complete=True, requested_outcome='BR-8 persistence'))
print('E. happy path:', check_clean_negative_reachable(declared_dispositions=ALL, bounds={'duplicate_work_count':0}, observations_are_complete=True))
"
```

Observed output:

```
CLEAN_NEGATIVE = 'BR-1'
A. missing BR-1: MetaGuardResult(reachable=False, reason='BR-1 is not a declared terminal branch')
B. empty bounds: MetaGuardResult(reachable=False, reason='no experiment-local bound is declared, so the negative is vacuous')
C. incomplete obs: MetaGuardResult(reachable=False, reason='observations are incomplete, so the negative cannot be decided')
D. preselected: MetaGuardResult(reachable=False, reason="mechanism preselection requested: 'BR-8 persistence'")
E. happy path: MetaGuardResult(reachable=True, reason=None)
```

All four failure modes fail closed; only the complete protocol is declared reachable. The module's
own unit tests pass:

```
$ PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.gate2.unit.test_metaguard -v
Ran 6 tests in 0.000s
OK
```

---

## 3. `BR-1` is genuinely reachable by a real synthetic protocol run

```
$ PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -c "from gate2.runner import run_synthetic_protocol; from gate2.workload import WorkloadSpec; r=run_synthetic_protocol(WorkloadSpec(jobs=3,stages=3,artifact_bytes=32,cost_units=2,fault_position=1,seed=41)); print(r['disposition']['disposition'], r['metaguard'])"
```

Exact observed output:

```
BR-1 {'reachable': True, 'reason': None}
```

This is a real end-to-end run: the disposition emitter returned `BR-1 NO_DEFICIT_OBSERVED` (the
clean negative) and the meta-guard concurrently reported `reachable=True`. The run is
repeatable — two runs of the same spec produced identical dispositions, `identity` digests, and
guard results:

```
repeat run disposition: BR-1 BR-1
identity stable: True
metaguard a/b: {'reachable': True, 'reason': None} {'reachable': True, 'reason': None}
```

---

## 4. The clean-negative path is not vacuous

I took the sealed protocol used by `gate2.evidence._sealed_protocol()`, read its experiment-local
bounds, and re-sealed it with those bounds removed.

```
$ PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -c "
from dataclasses import replace
from gate2.evidence import _sealed_protocol
from gate2.metaguard import check_clean_negative_reachable
from gate2.protocol import check_preconditions
from gate2.decision import Disposition
sealed=_sealed_protocol()
print('sealed experiment_bounds     =', dict(sealed.inputs.experiment_bounds), '-> freeze', sealed.freeze_digest[:16])
stripped=replace(sealed.inputs, experiment_bounds={}).seal()
print('stripped experiment_bounds   =', dict(stripped.inputs.experiment_bounds), '-> freeze', stripped.freeze_digest[:16])
ALL=tuple(m.value for m in Disposition)
print('guard WITH sealed bounds    :', check_clean_negative_reachable(declared_dispositions=ALL, bounds=dict(sealed.inputs.experiment_bounds), observations_are_complete=True))
print('guard WITHOUT bounds        :', check_clean_negative_reachable(declared_dispositions=ALL, bounds=dict(stripped.inputs.experiment_bounds), observations_are_complete=True))
print('preconditions sealed        :', check_preconditions(sealed))
print('preconditions stripped      :', check_preconditions(stripped))
"
```

Exact observed output:

```
sealed experiment_bounds     = {'duplicate_work_count': 0} -> freeze 3bf8a3346bdef002
stripped experiment_bounds   = {} -> freeze 4dafd02f4cc38ab8
guard WITH sealed bounds    : MetaGuardResult(reachable=True, reason=None)
guard WITHOUT bounds        : MetaGuardResult(reachable=False, reason='no experiment-local bound is declared, so the negative is vacuous')
preconditions sealed        : PreconditionResult(met=('P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'P7', 'P8'), unmet=())
preconditions stripped      : PreconditionResult(met=('P1', 'P2', 'P3', 'P4', 'P6', 'P7', 'P8'), unmet=('P5',))
```

Removing the experiment-local bound both changes the freeze digest and flips the guard to
`reachable=False`; the vacuous-negative path is therefore genuinely guarded and not merely
nominal. `P5` also fails on the boundless protocol, consistent with design precondition `P5`.

I additionally checked that the outcome cannot be *preselected* at seal time:

```
$ ... replace(sealed.inputs, classification_rule={..., 'requested_mechanism': 'lease'}).seal()
PRESELECTION AT SEAL rejected: mechanism preselection: lease
```

Finally, the `M2-9` evidence key is genuinely wired to this confirmation rather than to a
constant. Before this file existed, collection observed:

```
metaguard_reachable (BEFORE confirmation file): False
clean_negative_exercised: True
```

`M2-9` therefore depends on the actual existence and content of this independent confirmation,
while `M3-2` independently confirms that `BR-1` is exercised by a real run.

---

## 5. The clean negative justifies and adopts no mechanism

Read and exercised `gate2.decision`:

```
$ PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -c "
from gate2.decision import MECHANISMS, MECHANISM_BY_CLASS, DeficitClass, decide
from gate2.measure import Measurement
print('MECHANISMS count =', len(MECHANISMS))
print('C1 ->', MECHANISM_BY_CLASS[DeficitClass.C1])
print('C7 ->', MECHANISM_BY_CLASS[DeficitClass.C7])
def run(v):
    return decide(bounds={'duplicate_work_count':0},
                  observations={'duplicate_work_count': Measurement.measured(metric_id='duplicate_work_count', value=v, unit='count', derivation='synthetic fixture count')},
                  classification={'duplicate_work_count': DeficitClass.C4})
for v in (0, 3):
    d = run(v).to_dict()
    print('value', v, '-> disposition', d['disposition'], '| mechanism_eligible', d['mechanism_eligible'])
    print('   all adoption False:', all(r['adoption'] is False for r in d['mechanisms']), '| rows:', len(d['mechanisms']))
    print('   eligible_for_later_evaluation:', [r['mechanism'] for r in d['mechanisms'] if r['eligible_for_later_evaluation']])
"
```

Exact observed output:

```
MECHANISMS count = 9
C1 -> ()
C7 -> ()
value 0 -> disposition BR-1 | mechanism_eligible False
   all adoption False: True | rows: 9
   eligible_for_later_evaluation: []
value 3 -> disposition BR-8 | mechanism_eligible True
   all adoption False: True | rows: 9
   eligible_for_later_evaluation: ['lease']
```

Every mechanism row emitted by the decision procedure carries `adoption: False`, including on the
`BR-8 MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION` path — the strongest available positive still adopts
nothing. `MECHANISM_BY_CLASS` maps `C1` (capacity) and `C7` (observability) to the empty tuple, so
neither class can ever justify a mechanism. On `BR-1`, `mechanism_eligible` is `False` and no
mechanism is even flagged for later evaluation. The clean negative justifies and adopts no
mechanism.

---

## 6. Limitations of this certification

- **L1 — certified content is the working tree, not a clean HEAD, and the tree moved during
  certification.** The worktree carried pre-existing uncommitted modifications to 10 files
  (`decision.py`, `discrimination.py`, `evidence.py`, `experiments.py`, `faults.py`, `model.py`,
  `protocol.py`, and three test files) when I certified. `src/gate2/metaguard.py` is byte-identical
  to HEAD (git blob `3e19975512d62d19bb24799fbbed14ade920c249`), but checks 4 and 5 exercised the
  *working-tree* `decision.py`, `protocol.py`, and `evidence.py`. I did not modify them; I also did
  not verify that they are committed. During my session a concurrent writer changed
  `src/gate2/evidence.py` and `src/gate2/decision.py` (mtime 23:22:35 and 23:21:42); I re-ran
  checks 3, 4, and 5 against the post-change content and all observed results were unchanged. The
  exact content I certified is pinned by git blob hashes at re-verification time
  (2026-09-13 23:23:34):

  ```
  3e19975512d62d19bb24799fbbed14ade920c249  src/gate2/metaguard.py
  061d8b9bf2c32c3d7ba68cb7e70c6c99478a045e  src/gate2/decision.py
  d1df4428a6389d539af862a8ef28873e61f72569  src/gate2/evidence.py
  04ea5cd54eada4ac0d0610f8f4628a7c871987b7  src/gate2/protocol.py
  80422d593347b65d5012b9227a64099520059b51  src/gate2/runner.py
  ```

  This confirmation is valid only for those contents. If any of them changes, it must be re-run.
- **L2 — this certifies the synthetic protocol only.** My check certifies that the *sealed
  synthetic* Gate-2 protocol can return `BR-1 NO_DEFICIT_OBSERVED`. It measures no real workload,
  and it is not a production, not an archive-scale, and not an `M4` claim. Nothing here says a
  real video-intelligence workload would return the clean negative.
- **L3 — the declared `BR-1` branch set is code-level, not a sealed protocol-input field.** Design
  section 9.6 asks that the capability be "stated in the protocol artifact". I found the statement
  in the `gate2.metaguard` module docstring ("a preregistered protocol must be able to return the
  clean negative … design reference: section 9.6") and the branch is declared by the `Disposition`
  enum and passed at run time by `gate2.runner`. The sealed `ProtocolInputs` fields `I1`–`I10` do
  not include a `declared_dispositions`/terminal-branch field, so the declared branch set is not
  itself part of the freeze digest. I did not treat this as a failure of `M2-9` (the guard, the
  wiring, the real `BR-1` run, and this confirmation all hold), but I record it as an observed
  scope boundary rather than silently reporting it as a sealed field.
- **L4 — "before the first run".** This confirmation was produced on a working tree that already
  contains other Gate-2 test/evidence work. I certify the ordering claim only in the sense `M2-9`
  states it: this written confirmation exists before the `M2-9` evidence key can be derived, and
  no M2/M3 measurement of a real archive has been taken.
- **L5 — no coverage of a hostile mutation of the guard itself.** I exercised the guard's four
  documented failure modes and the resealed-bound case, not an exhaustive adversarial mutation
  sweep of the module.

---

## 7. Verdict

**SIGNED.** As an **independent** certifier for `M2-9`, I confirm in writing that the sealed
synthetic protocol can return `BR-1 NO_DEFICIT_OBSERVED`, that the meta-guard fails closed on a
missing `BR-1` declared branch, an empty bound mapping, incomplete observations, and a
preselected outcome, that the clean-negative path is not vacuous (removing the experiment-local
bounds makes it unreachable), and that the clean negative justifies and adopts no mechanism. I
modified no implementation file.

The literal marker phrases required by the `M2-9` evidence check are present: `BR-1`,
`NO_DEFICIT_OBSERVED`, `independent`.
