# R3-receipt-run — Gate-3 selected-candidate remediation, generation 2 (RED verification)

**Lane id:** R3-receipt-run (receipt / run-manifest / resource integrity)
**Kind:** RED (tests + memo only; no production change)
**Branch:** `gen2/R3-receipt-run`
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/lanes/R3-receipt-run`
**Base SHA (exact):** `6a38c5522ccac6c385bbcd567aa08633c4d94f26`
**Head SHA:** the lane branch tip — the single two-file commit whose parent is the base SHA
(`git rev-parse HEAD` on `gen2/R3-receipt-run`). A commit cannot embed its own SHA, so per the
repo convention (`lanes/R12-fr12-match-comparability.md:241`) the exact head SHA is reported in the
lane handoff pointer and the main-agent-owned ledger; the stable content identifier is
`tests/gate3/test_gen2_r3_receipt_run_integrity.py` sha256
`c21db85d9becf67b48c6db1190383fc811ec36d0c831ed6c4723c6c187b0de1b` (710 lines).
**Files created (exactly two):**
- `tests/gate3/test_gen2_r3_receipt_run_integrity.py`
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/lanes/R3-receipt-run.md`

No other file was modified. `git status --short` before the commit shows only the new test
module untracked and no tracked-file diff.

---

## 1. Verdict summary

| Claim | Authority | Verdict | Evidence |
| --- | --- | --- | --- |
| R3-A — suite pass-count attribution is circular; the runner's own `tests_passed <= modules_executed` invariant is never checked and no independent execution record is consulted | BLOCKER-5 / FR-07 | **REPRODUCED** | library + shipped CLI; 3 RED tests |
| R3-B — `output_artifact_digests` is never read and `reconcile_output_artifact_digests` is never invoked; forged, absent, empty and unresolvable inventories all stay claimable | BLOCKER-6 / FR-07+FR-08 | **REPRODUCED** | library + shipped CLI; 4 RED tests |
| R3-C — `idempotency_key`/`attempt_id` are accepted as the candidate SHA and the manifest `attempt_id` is never bound to the expected attempt | BLOCKER-7 / FR-07 | **REPRODUCED** | library API **and** the shipped CLI entry point; 4 RED tests (3 CLI) |
| R3-D — empty / absent-in-substance resource evidence (`{}`, `{"resource_failure": null}`) yields a claimable receipt | MAJOR-1 / FR-09 | **REPRODUCED** (MAJOR, bounded — see §5) | library + shipped CLI; 3 RED tests |

All four verdicts are `REPRODUCED`; none is `NOT_REPRODUCED` or `PARTIALLY_REPRODUCED`.

---

## 2. Authority read (read, not assumed)

* `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`
  * §4 FR-07 (`:90-94`) — required result "receipt consumes exact persisted run manifest for exact
    selected candidate/attempt and derives completeness/success from attributable evidence";
    acceptance "wrong SHA, **fake pass count**, missing/mismatched manifest, absent measurement
    path, exact B2 wrong-byte attack, **tampered strings/digests** all block claimability".
  * §4 FR-08 (`:96-100`) — required result "unique attempt identity, separate idempotency,
    **complete load-bearing digest inventory**, atomic persistence and durable evidence staging";
    acceptance "**any load-bearing mutation changes/fails inventory**".
  * §4 FR-09 (`:102-106`) — required result "**resource consistency is recomputed**"; acceptance
    "inconsistent resource evidence blocks; ceiling violations become negative evidence".
* `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/root/ROOT_ADJUDICATION.md`
  §4 `:195-205` (BLOCKER-5), `:206-217` (BLOCKER-6), `:218-240` (BLOCKER-7), `:269` (MAJOR-1).
* `schemas/gate3/run_manifest.json:4-5` — `output_artifact_digests` is a **required** property of
  the frozen run manifest, so an inventory-less manifest is not a conforming attributable record.
* `scripts/run-gate3-suite.sh:49` — the authoritative runner's own invariant:
  `modules_executed=len(executed)`, `tests_passed=len(executed)-len(failed_modules)`, hence
  `0 <= tests_passed <= modules_executed`; the same statement records
  `tool_runtime_observations.candidate_revision` (the `git rev-parse HEAD` value) and the constant
  `idempotency_key='gate3-synthetic-implementation-suite'`.

---

## 3. Exact reproduction commands and verbatim output

Environment: run from the worktree root with `PYTHONPATH=src`.

### 3.1 Library API (all four claims) — probe

```
$ PYTHONPATH=src python3 /tmp/r3_probe/probe_r3.py
== POSITIVE CONTROL ==
[honest] claimable=True blocked_by=None errors=[]

== R3-A: fake pass count, internally inconsistent manifest ==
[A1 tests_passed=1e6 modules=47 passed=1e6] claimable=True blocked_by=None errors=[]
[A2 fabricated modules_executed=1 tests_passed=1 passed=1] claimable=True blocked_by=None errors=[]
[A3 modules=3 tests_passed=65 passed=65] claimable=True blocked_by=None errors=[]

== R3-B: output_artifact_digests never re-verified ==
[B1 forged load-bearing digest] claimable=True blocked_by=None errors=[]
[B2 inventory key absent] claimable=True blocked_by=None errors=[]
[B3 inventory present-but-empty] claimable=True blocked_by=None errors=[]
[B4 inventory entry path absent] claimable=True blocked_by=None errors=[]

== R3-C: candidate/attempt identity not bound to manifest identity fields ==
[C1 candidate_sha=idempotency_key] claimable=True blocked_by=None errors=[]
[C2 candidate_sha=manifest attempt_id] claimable=True blocked_by=None errors=[]
[C3 candidate_sha=prefix of real SHA] claimable=False blocked_by=CANDIDATE_IDENTITY_UNBOUND errors=['CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA']
[C4 manifest attempt_id != attestation/B2 attempt] claimable=True blocked_by=None errors=[]
[C5 attempt_id == idempotency_key] claimable=True blocked_by=None errors=[]

== R3-D: empty / absent-in-substance resource evidence ==
[D1 {}] claimable=True blocked_by=None errors=[]
[D2 resource_failure=null] claimable=True blocked_by=None errors=[]
```

Minimal reproduction for BLOCKER-5 (the adjudication's own root case), at the code under test:

* `src/gate3/receipt.py:98-128` (`suite_completeness_errors`): the guard at `:112-113` only
  requires `tests_passed` to be an `int`; `:123-125` merely requires the caller scalar to *equal*
  the manifest's own `tests_passed`. `modules_executed` is read at `:109` only for truthiness. No
  `tests_passed <= modules_executed` term exists anywhere in the function.
* `src/gate3/receipt.py:111` is the only attribution source; the only independent record consulted
  is the attestation's optional `expected_total_tests` (`:114`), which is `None` on every honest
  chain (`src/gate3/verify.py:83` defaults it to `None` and `run_verification` never supplies it).

Minimal reproduction for BLOCKER-6:

* `src/gate3/receipt.py:139-151` reads `idempotency_key`, `attempt_id`, `input_revision_refs`,
  `failures`, `tool_runtime_observations` and nothing else. `output_artifact_digests` appears
  nowhere in `receipt.py` (`grep -n output_artifact_digests src/gate3/receipt.py` → no match), and
  `runmanifest.reconcile_output_artifact_digests` is never imported or called.

Minimal reproduction for BLOCKER-7:

* `src/gate3/receipt.py:149`
  `declared=[manifest.get("idempotency_key"),manifest.get("attempt_id")]+list(manifest.get("input_revision_refs") or [])`
  — `idempotency_key` is documented at `src/gate3/runmanifest.py:146` as "caller-supplied and stays
  stable across attempts of the same logical run" and the authoritative runner sets it to the
  constant `gate3-synthetic-implementation-suite` (`scripts/run-gate3-suite.sh:49`); `attempt_id`
  is minted per execution at `src/gate3/runmanifest.py:56-58`. The manifest's `attempt_id` is
  compared only inside the *B2/attestation* checks (`receipt.py:94`, `:135`), never against the
  manifest.

Minimal reproduction for MAJOR-1:

* `src/gate3/receipt.py:136` — `res_errors=resource_consistency_errors(res) if isinstance(res,dict) else []`.
* `src/gate3/receipt.py:166` — `("NO_RESOURCE_EVIDENCE",isinstance(res,dict) and not rr)` i.e. the
  gate only asserts the file parsed. `("RESOURCE_FAILURE", ... res.get("resource_failure") is None)`
  is satisfied vacuously by `{}`.
* `src/gate3/lease.py:49-77` — `resource_consistency_errors` skips every field that is `None`, so
  `{}` produces `[]` by design (the docstring at `:52-54` states an unobserved field "is skipped,
  never treated as a violation, so a record produced by an older lease stays admissible").

### 3.2 Shipped CLI entry point — exact argv and stdout

`python3 scripts/make-gate3-receipt.py` run from a scratch cwd with the repo's `src`, `schemas`,
`scripts`, `tests` symlinked and `docs/architecture/CANONICAL_CONTRACTS.md` linked, a persisted
`docs/gate3/run-manifest.json`, and `docs/gate3/evidence/lease-evidence.json` present. The
persisted manifest for the identity exploits is the authoritative runner's own shape:
`idempotency_key="gate3-synthetic-implementation-suite"`, `attempt_id="receipt-attempt"` (the value
the CLI hardcodes as `expected_verifier_attempt_id`), `input_revision_refs=[<base SHA>]`,
`tool_runtime_observations={modules_executed:47, tests_passed:65, candidate_revision:<base SHA>}`,
`failures=[]`.

R3-C (BLOCKER-7) headline exploit — verbatim:

```
$ cd <scratch> && python3 scripts/make-gate3-receipt.py --candidate-sha gate3-synthetic-implementation-suite --passed 65
exit_code: 0
{
  "m3_would_be_claimable": true,
  "m3_blocked_by": null,
  "run_manifest": "docs/gate3/run-manifest.json",
  "run_manifest_present": true,
  "evidence_errors": []
}
------------------------------------------------------------------------
$ cd <scratch> && python3 scripts/make-gate3-receipt.py --candidate-sha receipt-attempt --passed 65
exit_code: 0
{
  "m3_would_be_claimable": true,
  "m3_blocked_by": null,
  "run_manifest": "docs/gate3/run-manifest.json",
  "run_manifest_present": true,
  "evidence_errors": []
}
------------------------------------------------------------------------
$ cd <scratch> && python3 scripts/make-gate3-receipt.py --candidate-sha 6a38c5522ccac6c385bbcd567aa08633c4d94f26 --passed 65
   # manifest attempt_id = "a-different-run-attempt" != attestation/B2 attempt "receipt-attempt"
exit_code: 0
{
  "m3_would_be_claimable": true,
  "m3_blocked_by": null,
  "run_manifest": "docs/gate3/run-manifest.json",
  "run_manifest_present": true,
  "evidence_errors": []
}
```

Control (arbitrary non-matching label is correctly blocked, so the defect is *exactly* the
identity-set membership, not a missing check):

```
ARGV: python3 scripts/make-gate3-receipt.py --candidate-sha not-any-manifest-field --passed 65
exit: 1
RESULT: claimable=False blocked_by='CANDIDATE_IDENTITY_UNBOUND' errors=['CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA']
```

R3-A / R3-B / R3-D through the same shipped entry point:

```
CASE: CONTROL honest               ARGV: ... --candidate-sha 6a38c5... --passed 65   exit: 0  claimable=True  blocked_by=None errors=[]
CASE: R3-A fake pass count         ARGV: ... --candidate-sha 6a38c5... --passed 1000000 exit: 0  claimable=True  blocked_by=None errors=[]
CASE: R3-B forged load-bearing digest  ARGV: ... --candidate-sha 6a38c5... --passed 65  exit: 0  claimable=True  blocked_by=None errors=[]
CASE: R3-B inventory absent        ARGV: ... --candidate-sha 6a38c5... --passed 65   exit: 0  claimable=True  blocked_by=None errors=[]
CASE: R3-D empty resource evidence {}  ARGV: ... --candidate-sha 6a38c5... --passed 65  exit: 0  claimable=True  blocked_by=None errors=[]
CASE: R3-D resource_failure=null   ARGV: ... --candidate-sha 6a38c5... --passed 65   exit: 0  claimable=True  blocked_by=None errors=[]
```

(`... --candidate-sha 6a38c5...` is the ELISION ONLY of the 40-hex base SHA
`6a38c5522ccac6c385bbcd567aa08633c4d94f26` for memo readability; the real argv carries it in full.)

---

## 4. Permanent regression module and the exact RED command

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r3_receipt_run_integrity -v
...
Ran 25 tests in 0.307s

FAILED (failures=17)
```

17 of 25 tests fail on this UNFIXED base **for the intended authority-derived reason** —
`receipt must not be claimable; m3_blocked_by=None evidence_errors=[]` on an attack whose only
difference from the claimable positive control is the attacked axis. 8 tests pass on base: the
positive controls plus the fail-closed locks listed below.

Verbatim RED failure text (first block, full):

```
======================================================================
FAIL: test_non_integer_modules_executed_does_not_authorise_a_pass_count (tests.gate3.test_gen2_r3_receipt_run_integrity.TestR3ASuitePassCountAttribution.test_non_integer_modules_executed_does_not_authorise_a_pass_count)
Adversarial variant of my own: a type-confused count must not satisfy the invariant.
----------------------------------------------------------------------
Traceback (most recent call last):
  File ".../tests/gate3/test_gen2_r3_receipt_run_integrity.py", line 343, in test_non_integer_modules_executed_does_not_authorise_a_pass_count
    _assert_not_claimable(
    ...
  File ".../tests/gate3/test_gen2_r3_receipt_run_integrity.py", line 182, in _assert_not_claimable
    case.assertFalse(
    ...
AssertionError: True is not false : modules_executed is the string '47' while tests_passed=10**6: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
```

Verbatim one-line assertions for the headline cases:

```
AssertionError: True is not false : fake pass count tests_passed=10**6 against modules_executed=47: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : pass count 48 > modules_executed 47 (runner invariant violated by one): receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : manifest inventory declares a forged sha256 for the load-bearing src/gate3/refinement.py: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : run manifest carries no output_artifact_digests inventory at all: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : output_artifact_digests present but empty (incomplete load-bearing inventory): receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : inventory declares a digest for a load-bearing path that does not exist: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : candidate_sha=idempotency_key ('gate3-synthetic-implementation-suite'): receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : candidate_sha=manifest attempt_id: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : candidate_sha where manifest attempt_id == idempotency_key: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : manifest attempt_id != attestation/B2 expected_verifier_attempt_id: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: 0 == 0 : make-gate3-receipt.py --candidate-sha <runner idempotency_key>: shipped entry point exited 0 for an unattributable identity; argv=['--candidate-sha', 'gate3-synthetic-implementation-suite', '--passed', '1'] outcome={'m3_would_be_claimable': True, 'm3_blocked_by': None, 'run_manifest': 'docs/gate3/run-manifest.json', 'run_manifest_present': True, 'evidence_errors': []}
AssertionError: 0 == 0 : make-gate3-receipt.py --candidate-sha <manifest attempt_id>: shipped entry point exited 0 for an unattributable identity; argv=['--candidate-sha', 'r3-gen2-attempt', '--passed', '1'] outcome={'m3_would_be_claimable': True, 'm3_blocked_by': None, 'run_manifest': 'docs/gate3/run-manifest.json', 'run_manifest_present': True, 'evidence_errors': []}
AssertionError: 0 == 0 : make-gate3-receipt.py with manifest attempt_id != attestation attempt: shipped entry point exited 0 for an unattributable identity; argv=['--candidate-sha', '6a38c5522ccac6c385bbcd567aa08633c4d94f26', '--passed', '1'] outcome={'m3_would_be_claimable': True, 'm3_blocked_by': None, 'run_manifest': 'docs/gate3/run-manifest.json', 'run_manifest_present': True, 'evidence_errors': []}
AssertionError: True is not false : resource evidence is the empty object {} (nothing observed): receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : resource evidence carries only resource_failure=null: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : resource evidence declares ceilings but observes nothing: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
```

**Positive controls that pass on base and MUST stay green (8):**

1. `TestR3ASuitePassCountAttribution::test_honest_suite_record_stays_claimable` — honest manifest
   (`modules_executed=47`, `tests_passed=1`, `passed=1`) with a complete inventory, exact revision
   ref, matching attempt → `claimable=True`, `blocked_by=None`, `errors=[]`.
2. `TestR3ASuitePassCountAttribution::test_absent_modules_executed_blocks_claimability` (lock).
3. `TestR3BLoadBearingDigestInventory::test_complete_recompute_consistent_inventory_stays_claimable`
   — manifest built by the FR-08 producer `build_run_manifest(..., output_artifact_digests=[])`
   which completes the recursive load-bearing inventory; persisted by `persist_run_manifest`.
4. `TestR3CCandidateAndAttemptIdentity::test_exact_input_revision_ref_stays_claimable`.
5. `TestR3CCandidateAndAttemptIdentity::test_candidate_sha_prefix_of_the_real_revision_blocks_claimability`
   (lock: exact membership already rejects a 12-hex prefix).
6. `TestR3CShippedEntryPointIdentity::test_honest_chain_through_shipped_entry_point_is_claimable`
   — `python3 scripts/make-gate3-receipt.py --candidate-sha <exact SHA> --passed 1` → `exit 0`,
   `claimable=True`.
7. `TestR3DResourceEvidenceSubstance::test_ceiling_violation_in_resource_evidence_blocks_claimability`
   (lock: a non-empty contradicting record is already blocked by `lease.py:59-76`).
8. `TestR3DResourceEvidenceSubstance::test_honest_resource_evidence_stays_claimable`.

The module reuses the fixture/chain technique of `tests/gate3/test_fr07_receipt_claimability.py`
(`_build_honest_chain`) and `tests/gate3/test_fr09_resource_recovery.py` (a real released
`Lease.evidence()` record), but authors its own helpers; no test was copied wholesale. Manifests are
produced and persisted only through `build_run_manifest` / `persist_run_manifest`, and one exploit
class is additionally driven through the shipped CLI in a subprocess.

---

## 5. Characterisation of R3-D (MAJOR, bounded)

* **Reachable:** on an otherwise honest, fully-bound chain, replacing the resource-evidence file
  with `{}` or `{"resource_failure": null}` (or a ceilings-only blob) yields
  `m3_would_be_claimable=true`, `m3_blocked_by=None`, `evidence_errors=[]` — both through
  `build_receipt` and through `scripts/make-gate3-receipt.py`.
* **Not reachable:** a record that *does* carry contradicting values (wall/disk/concurrency over
  ceiling, inflated self-declared `ceilings`, non-numeric observed values, or
  `resource_failure=None` while a ceiling is breached) IS blocked already
  (`src/gate3/lease.py:59-76`; locked by `test_fr09_resource_recovery.py` and by control #7 above).
* **So the defect is scoped:** FR-09's "resource consistency is recomputed" holds for present
  values; the violation is that *absence of evidence* is admitted as *absence of violation*. The
  receipt's `NO_RESOURCE_EVIDENCE` gate (`receipt.py:166`) asserts only that the file parsed, and
  `lease.py:49-77` skips unobserved fields by documented design, so nothing in the seam requires
  the document to have substance or to belong to the run at all.
* **Bounded severity (why MAJOR, not BLOCKER):** the empty record carries no false positive claim
  about resource usage; it withholds the whole-suite resource attribution rather than forging a
  passing one. It is nevertheless an unattributable-evidence admission on the FR-07 claimability
  seam.

---

## 6. Adversarial variants (my own) and results on the UNFIXED base

| # | Variant | Claim | Base result | Permanent test |
| --- | --- | --- | --- | --- |
| V1 | `modules_executed="47"` (string) with `tests_passed=10**6`, `passed=10**6` (type-confused count) | R3-A | `claimable=true`, `errors=[]` — RED | `test_non_integer_modules_executed_does_not_authorise_a_pass_count` |
| V2 | `modules_executed=47`, `tests_passed=48` (one above the runner invariant) | R3-A | `claimable=true`, `errors=[]` — RED | `test_pass_count_one_above_modules_executed_blocks_claimability` |
| V3 | `output_artifact_digests=[]` (key present but empty) | R3-B | `claimable=true`, `errors=[]` — RED | `test_present_but_empty_inventory_key_blocks_claimability` |
| V4 | inventory entry `src/gate3/no_such_module.py:<digest>` (path absent) | R3-B | `claimable=true`, `errors=[]` — RED | `test_inventory_entry_with_absent_path_blocks_claimability` |
| V5 | `attempt_id == idempotency_key == "collapsed-identity-label"` and `candidate_sha` equal to it | R3-C | `claimable=true`, `errors=[]` — RED | `test_collapsed_attempt_and_idempotency_identities_are_not_a_candidate_identity` |
| V6 | `candidate_sha = SELECTED_CANDIDATE_SHA[:12]` (prefix of the real revision) | R3-C | `claimable=false`, `blocked_by=CANDIDATE_IDENTITY_UNBOUND`, `errors=['CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA']` — already fail-closed | `test_candidate_sha_prefix_of_the_real_revision_blocks_claimability` (lock) |
| V7 | ceilings-only resource blob (`ceilings` + `resource_failure=None`, no observations) | R3-D | `claimable=true`, `errors=[]` — RED | `test_declared_ceilings_without_observations_blocks_claimability` |
| V8 | `modules_executed` absent, `tests_passed=10**6`, `passed=10**6` | R3-A | already blocked (`MODULES_EXECUTED_NOT_RECORDED`) | `test_absent_modules_executed_blocks_claimability` (lock) |

**Characterised residual (deliberately NOT asserted as a RED test):** a manifest that is fully
internally consistent but fabricated — `modules_executed=1, tests_passed=1, passed=1`, or
`47/47` — is `claimable=true` on base (probe case `[A2]`). This cannot be closed from `receipt.py`
alone: the authoritative runner persists **no** per-module execution record
(`scripts/run-gate3-suite.sh:49` writes only the two counts plus `python`/`platform`/
`candidate_revision`), so no independent artefact exists for a receipt-only fix to cross-check. The
adjudication's BLOCKER-5 names both prongs ("never checks the runner's own invariant
`tests_passed <= modules_executed` **and** consults no independent execution record"); I verified
the first prong is closeable in `receipt.py` (V1/V2 are RED) and record the second as residual
requiring a runner change. Asserting V-A2 as a RED test would force an interface the producer does
not yet provide and would over-constrain the green lane, so it is reported rather than asserted.

---

## 7. Controls on the unfixed base (no over-blocking of honest chains)

```
$ PYTHONPATH=src python3 -m unittest \
    tests.gate3.test_fr07_receipt_claimability tests.gate3.test_fr08_run_manifest \
    tests.gate3.test_fr09_resource_recovery tests.gate3.test_fx_d1c_attestation_attempt_binding \
    tests.gate3.test_fx_fr07_manifest_completeness tests.gate3.test_fx01_receipt_binding \
    tests.gate3.test_receipt tests.gate3.test_lease tests.gate3.test_suite_budget \
    tests.gate3.test_fr15_full_chain tests.gate3.test_fx02_authoritative_binding \
    tests.gate3.test_m3_discriminating_vfr tests.gate3.test_fx01_absent_typed_fields

Ran 122 tests in 1.392s

OK (skipped=1)
```

(For reference, the four modules named in the lane packet alone run 34 tests, `OK`.)

### 7.1 Over-rejection measured against a simulated candidate fix

Because a RED lane may not change production code, the proposed directions in §8 were applied
**only to a throwaway copy of the worktree at `/tmp/r3_green_sim`** (never in the lane worktree,
never committed, not part of any lane artefact), and the 13 control modules above were re-run there.
Under the full 5-prong candidate fix, `tests/gate3/test_gen2_r3_receipt_run_integrity.py` is
`Ran 25 tests ... OK` — every RED test is closeable. Per-prong existing-test damage:

| Prong | Existing-test failures caused | Notes |
| --- | --- | --- |
| Suite invariant (`modules_executed` positive non-bool int; `0 <= tests_passed <= modules_executed`) | **0** | safest prong; no existing positive control uses an inconsistent suite record |
| Inventory **recompute-verify when present** | **0** | closes forged digest / absent path / internal contradiction with no collateral |
| Inventory **presence + non-empty required** | **8** | see §7.2 |
| Candidate set restricted to revision refs (drop `idempotency_key`/`attempt_id`) | **5** | see §7.2 |
| Manifest `attempt_id == expected_verifier_attempt_id` | **1** | `test_fx_fr07_manifest_completeness.py::TestShippedEntryPointBindsManifest::test_entry_point_consumes_the_persisted_run_manifest_by_default` (its manifest has no `attempt_id`) |
| Resource substance (narrow: `ceilings` + numeric `configured_concurrency` + numeric `observed_peak_disk_mib` + `suite_completed`/wall-clock) | **1** | see §7.2 |
| Resource substance (broad: all observed fields non-None) | **2** | adds `test_fr09::test_honest_baseline_chain_is_claimable` because `lease.py:176` legitimately emits `observed_max_heavy_children=None` when no heavy child ran |

### 7.2 Existing positive controls that assert the *defective* state

These are the real over-rejection cost. Each one passes an **inventory-less** manifest and/or binds
the candidate identity through `idempotency_key`/`attempt_id`, i.e. each encodes the BLOCKER-6 /
BLOCKER-7 behaviour that the gen-2 authority closes. They are enumerated so the root can decide
between repairing them and narrowing the fix:

| Test (`file:line`) | Why it breaks |
| --- | --- |
| `tests/gate3/test_receipt.py:14` (`T.test_persisted_chain`) | manifest `{'idempotency_key':'x','attempt_id':'a',...}` — no inventory; candidate `'x'` is the idempotency key; `resource.json = {'resource_failure': None, 'observed_max_heavy_children': 1}` |
| `tests/gate3/test_fr09_resource_recovery.py:272-275` + `:362-369` (`test_honest_baseline_chain_is_claimable`) | manifest has no inventory; candidate `"x"` is the idempotency key; measured `Lease.evidence()` has `observed_max_heavy_children=None` |
| `tests/gate3/test_fx_fr07_manifest_completeness.py:165-171` + `:206`, `:217` (2 positive controls) | honest manifest has no inventory; in `:217` the candidate is the SHA but `attempt_id` and inventory are absent |
| `tests/gate3/test_fx_fr07_manifest_completeness.py:325-334` + `:345` (`test_entry_point_consumes_the_persisted_run_manifest_by_default`) | manifest has no `attempt_id` and no inventory |
| `tests/gate3/test_fx01_receipt_binding.py::test_honest_bound_chain_is_claimable` | inventory-less manifest |
| `tests/gate3/test_fx01_absent_typed_fields.py::test_honest_bound_chain_with_all_typed_fields_present_is_claimable` and `::test_explicitly_restated_present_and_equal_typed_fields_still_claim` | inventory-less manifest |

**Genuine honest-chain controls that stay green under every prong** (these are the ones that prove
the fix does not over-block): `test_fr07_receipt_claimability` (all 11),
`test_fx_d1c_attestation_attempt_binding` (all 8), `test_fr08_run_manifest` (all),
`test_lease`, `test_suite_budget`, `test_fr15_full_chain`, `test_fx02_authoritative_binding`,
`test_m3_discriminating_vfr`, and my module's 8 positive controls/locks. Notably
`test_fx_fr07_manifest_completeness.py:217`'s *intent* — "absent `expected_total_tests` must not
block an otherwise honest manifest" — is preserved by every prong (no prong requires
`expected_total_tests`).

---

## 8. PROPOSED GREEN DIRECTION (not performed)

> **Not performed.** Nothing below was applied to the lane worktree. These are the minimal changes
> the authority implies, with the over-rejection cost measured in §7.

### FR-07 / BLOCKER-5 — R3-A

* **Files:** `src/gate3/receipt.py` (function `suite_completeness_errors`, `:98-128`); optionally
  `scripts/run-gate3-suite.sh` for the independent-record prong.
* **Minimal change:** after `modules_executed` is established (`:109`), require it to be a positive
  non-`bool` `int` (fail closed with a distinct axis otherwise) and add the runner's own invariant
  `0 <= observed_passed <= modules_executed`, reported as
  `SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_EXCEEDS_MODULES_EXECUTED:<passed>>:<modules>`.
* **Independent record (§6 residual, optional in scope):** have the runner persist a per-module
  result list (e.g. `tool_runtime_observations.module_results`) and require
  `len(module_results) == modules_executed` and `tests_passed == <passing modules>`. Without a
  producer-side change the internally-consistent fabrication (`47/47`) remains claimable; state that
  as a recorded residual rather than pretending it is closed.
* **Do not weaken:** keep the existing exact equality `passed == observed_passed` (`:123-125`) — it
  is a genuine cross-check, not the authority. Do **not** make the attestation's
  `expected_total_tests` mandatory (the control at
  `test_fx_fr07_manifest_completeness.py:217` proves an honest manifest without it must stay
  claimable) and do not accept a caller scalar as the authority.
* **Over-rejection:** measured **0** existing failures for this prong alone (§7.1).

### FR-07 + FR-08 / BLOCKER-6 — R3-B

* **Files:** `src/gate3/receipt.py` only (import `runmanifest.reconcile_output_artifact_digests`).
* **Minimal change:** when a manifest is present, read `manifest["output_artifact_digests"]`,
  require it to be a non-empty list (the schema marks it required, `run_manifest.json:4-5`), call
  `reconcile_output_artifact_digests(inventory)` and append a distinct error such as
  `RUN_MANIFEST_DIGEST_INVENTORY_UNVERIFIED` when it returns `DIGEST_MISMATCH` /
  `DIGEST_UNVERIFIABLE` / `DIGEST_MALFORMED` failures. Report it in `evidence_errors` as well as in
  the gate list so it survives another gate firing first.
* **Do not weaken:** do not accept the caller's declared digest as authority — FR-08's primitive
  already recomputes and *rewrites* to the real digest while recording a failure; consume the
  **failures**, not the corrected entries. Never downgrade the check to "only if the entry looks
  load-bearing" or to a set-intersection.
* **Over-rejection:** the recompute-when-present half is **0** existing failures; making presence
  and non-emptiness mandatory breaks the **8** inventory-less positive controls listed in §7.2.
  Recommendation: take the full prong and repair those controls (they assert the adjudicated
  defect), or take only the recompute half and record the absent-key residual explicitly. Do not
  quietly accept an absent key while claiming BLOCKER-6 closed.

### FR-07 / BLOCKER-7 — R3-C

* **Files:** `src/gate3/receipt.py:143-151`.
* **Minimal change:** build the accepted candidate set from `input_revision_refs` **only**, plus
  `tool_runtime_observations.candidate_revision` when it is a string (the authoritative runner
  already records it at `scripts/run-gate3-suite.sh:49`), and drop `idempotency_key` and
  `attempt_id`. Separately require `manifest.get("attempt_id") == expected_verifier_attempt_id`
  (fail closed with a distinct axis when `expected_verifier_attempt_id` is `None` — that case is
  already `B2_EVIDENCE_ATTEMPT_UNBOUND`).
* **Do not weaken:** keep **exact string equality** for both the candidate and the attempt. Do not
  switch to prefix/substring/case-normalised matching (that would re-open V6 and worse), do not
  fall back to `idempotency_key` when `input_revision_refs` is empty, do not skip the attempt check
  when the manifest lacks `attempt_id`, and keep `candidate_sha="UNBOUND"` and the git null oid
  blocked. The required result keeps typed, distinct, correctly cross-bound exact
  candidate/attempt binding.
* **Over-rejection:** candidate-set prong measured **5** existing failures; attempt prong measured
  **1** (§7.1 / §7.2). `tests/gate3/test_fx_fr07_manifest_completeness.py`
  `TestRunnerRecordsSelectedCandidate` already locks the production runner to a non-empty
  `input_revision_refs` resolved from `git rev-parse HEAD`, so the production path is unaffected —
  only test-local manifests that bound identity through `idempotency_key` break.

### FR-09 / MAJOR-1 — R3-D

* **Files:** `src/gate3/receipt.py` (resource gate, `:136`, `:166`); optionally
  `src/gate3/lease.py` if the vocabulary belongs with `resource_consistency_errors`.
* **Minimal change:** strengthen `NO_RESOURCE_EVIDENCE` so a document with no substance cannot
  establish the resource axis: require `ceilings` to be an object, `configured_concurrency` and
  `observed_peak_disk_mib` to be numbers, and either `suite_completed is True` or a numeric
  `observed_wall_clock_seconds`; optionally require `attempt_id == expected_verifier_attempt_id`
  (which is the same canonical attempt as §8/FR-07). Report as `RESOURCE_EVIDENCE_INCOMPLETE` and
  keep the existing `lease.resource_consistency_errors` output unchanged for present values.
* **Do not weaken:** do **not** convert a missing observation into a ceiling violation — the FR-09
  "an unobserved field is skipped" boundary at `lease.py:52-54` is intended and its tests must stay
  green; do **not** require `observed_max_heavy_children` to be non-`None`, because the
  authoritative producer legitimately writes `None` when no heavy child ran (`lease.py:176`); and do
  not replace recompute with a caller declaration.
* **Over-rejection:** the narrow prong breaks exactly **1** existing test — the root-reserved
  `tests/gate3/test_receipt.py:14`, whose `resource.json` is
  `{'resource_failure': None, 'observed_max_heavy_children': 1}`; the broad prong breaks **2**
  (adds `test_fr09::test_honest_baseline_chain_is_claimable`). Because R3-D is a MAJOR and the
  conflicting control is root-reserved, the root must either repair that control as part of the
  gen-2 acceptance or record the empty-evidence admission as an accepted, documented boundary.

---

## 9. NOT_OBSERVED

* **No real-media / provider / model / network execution.** Every fixture is synthetic and in-repo
  (`gate3.fixturegen.generate_fixture`); no protected/archive media, no provider call, no model.
* **The authoritative runner was not executed end-to-end.** `scripts/run-gate3-suite.sh` runs every
  module in `tests/gate3`, so invoking it from inside the suite would recurse; its manifest shape was
  read at `:47-50` and reproduced through `build_run_manifest` / `persist_run_manifest`.
* **NOT_OBSERVED whether the authoritative runner's real persisted manifest is exactly the shape I
  reproduced** — I reproduced the source-derived shape, not a real runner output.
* **NOT_OBSERVED whether the gen-2 green lane repairs the six existing positive controls listed in
  §7.2**; that is an open root adjudication.
* **NOT_OBSERVED whether a per-module execution record is in gen-2 scope.** No such record exists in
  the current producer; BLOCKER-5's independent-record prong therefore cannot be closed by
  `receipt.py` alone (see §6).
* The over-rejection measurement in §7.1 is a **simulation** in a throwaway copy
  (`/tmp/r3_green_sim`); it is guidance for the green lane, not a claim about any committed fix.
* No `VERIFIED`/`MEASURED` label is asserted for any gate-level property; the evidence classes here
  are command outputs of synthetic in-repo tests only.
