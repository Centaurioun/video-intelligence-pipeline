# Lane R9-receipt-attempt-binding

## 1. Lane identity

* Run id: `run-20260914-gate3-selected-implementation-v1`
* Lane id: `R9-receipt-attempt-binding`
* Kind: **GREEN** (owner-authorized bounded remediation generation 1). RED was observed before every
  edit — see §6 for the per-RR before/after observations.
* Base SHA: `db571626ebcac09d55406a2d79c329840880acc2` (`db57162`; verified with
  `git rev-parse HEAD` inside the lane worktree). Confirmed to be the wave-2 integrated head
  (`db57162 gate3: integrate rem/R8-fx6-principal-authority`).
* Branch: `rem/R9-receipt-attempt-binding`
* Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R9-receipt-attempt-binding`
* Head SHA after the implementation commits: `8bfb17c724ad12bc6e6d1209008a0cabd849d65a`
* Memo commit: `6eb53a9e7523c0fd6229b3574ecf7d21affb4aa9` (this file's first commit; the commit
  carrying this line is the follow-up memo-only record commit, which is the branch tip reported in
  the R9 handoff message)

## 2. Scope and question answered

The owner delegated lane R5's seven `ROOT_RESERVED_EDIT_REQUEST`s (RR-1 … RR-7,
`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R5-fx4-qc-d1c.md` §6.3,
lines 256–591) to this lane and authorized all seven as specified. RR-1 closes FR-07 D1(c)'s
**consumer** half (`receipt.py` previously carried a literal "NOT ENFORCED HERE" comment): the
verifier attestation's `verifier_attempt_id` must equal the caller's expected run attempt. RR-2 …
RR-7 bind every honest call site to that single canonical attempt so the closed-FR positive controls
stay claimable under the now-strict equality; RR-6 additionally inverts the one root-owned test that
documented the pre-fix divergence.

I wrote **only** the seven assigned paths. I did **not** touch `src/gate3/verify.py`, `qc.py`,
`plan.py`, `evidence.py`, `refinement.py`, `ingress.py`, `editorial.py`, any schema,
`tests/gate3/test_fx01_absent_typed_fields.py`, `tests/gate3/test_fr11_plan_chain.py`, or any other
path. No subagents, no network. Nothing was reset, rebased, force-pushed, or stashed. The
`expected_verifier_attempt_id` ↔ `manifest.attempt_id` cross-binding (R5 §9.3 residual 3) is a root
contract decision and was **not** taken here: `expected_verifier_attempt_id` remains a
caller-supplied scalar.

## 3. Authority read

* `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` §2 (absolute
  rules), §5 (GREEN-lane requirements), §6 (required memo format), §7 (chat handoff discipline).
* `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R5-fx4-qc-d1c.md` §6.3
  (RR-1 … RR-7 verbatim current lines → intended replacements) and §9 (residuals).
* `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-15-policy-principal-authority.md`
  §R-15.b.1/§R-15.b.4 — the general principle the owner cites: authority must **resolve**, never be
  self-declared or self-minted; "The prefix-heuristic fallback is **deleted**, not tightened. An
  unresolvable reference fails closed."
* `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:90-94` (read at base SHA `db57162`),
  quoted verbatim:

```
### FR-07 — Exact receipt candidate/run/suite/evidence binding
**Severity:** BLOCKER  
**Affected:** `receipt.py`, `scripts/make-gate3-receipt.py`, receipt tests.  
**Required result:** receipt consumes exact persisted run manifest for exact selected candidate/attempt and derives completeness/success from attributable evidence.  
**Acceptance:** wrong SHA, fake pass count, missing/mismatched manifest, absent measurement path, exact B2 wrong-byte attack, tampered strings/digests all block claimability.
```

* `schemas/gate3/verifier_attestation.json` (`verifier_attempt_id` required, `minLength: 1`) and
  `src/gate3/verify.py:100-108` (the producer channel R5 added: `attempt_id` recorded verbatim, else
  a deliberately unbindable `vatt_…` mint) — read, not modified.

## 4. Observed facts

All commands were run with `cd <lane worktree>` and `PYTHONPATH=src`. The pristine base tree used
for before-observations was materialised read-only with
`git archive db57162 | tar -x -C /tmp/r9-base` (no git state touched).

1. **The divergent-identity attack was NOT caught at base.** Independent probe
   (`/tmp/r9-probe/probe_rr1.py`, four cases over one honest recipe) at `db57162`:

```
[divergent] attestation_verifier_attempt_id='vatt_c9ae6fb511c874b9'
            m3_would_be_claimable=True  m3_blocked_by=None
            evidence_errors=[]
[bound    ] attestation_verifier_attempt_id='run-attempt-expected'
            m3_would_be_claimable=True  m3_blocked_by=None
[unbound  ] m3_would_be_claimable=False  m3_blocked_by='CANDIDATE_IDENTITY_UNBOUND'
            evidence_errors=['B2_EVIDENCE_ATTEMPT_UNBOUND']
[mismatch ] attestation_verifier_attempt_id='run-attempt-other'
            m3_would_be_claimable=True  m3_blocked_by=None
            evidence_errors=[]
```

   `divergent` (producer minted its own identity) and `mismatch` (attestation names a foreign run
   attempt) were both fully claimable with **no** evidence error at base.

2. **RR-1's comment was literally the only record of non-enforcement.**
   `src/gate3/receipt.py:76-83` contained `# NOT ENFORCED HERE (owner D1(c), …)`; the function
   `verify_verifier_report` (`:84`) had no `expected_verifier_attempt_id` parameter and
   `build_receipt` called it at `:131` without one.

3. **The five honest call sites R5 named were unbound.** At base
   `PYTHONPATH=src python3 -m unittest tests.gate3.test_receipt tests.gate3.test_fr09_resource_recovery tests.gate3.test_fr07_receipt_claimability tests.gate3.test_fx_fr07_manifest_completeness tests.gate3.test_fx01_receipt_binding`
   → `Ran 47 tests … OK` (exit 0). The focused ten-module acceptance set was also green at base:
   `Ran 113 tests … OK` (exit 0).

4. **Applying RR-1 alone flips six honest controls to blocked** (observed at commit `130b25a`,
   the RR-1-only RED commit):

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_receipt tests.gate3.test_fr09_resource_recovery \
    tests.gate3.test_fr07_receipt_claimability tests.gate3.test_fx_fr07_manifest_completeness \
    tests.gate3.test_fx01_receipt_binding
FAIL: test_persisted_chain (tests.gate3.test_receipt.T.test_persisted_chain)
FAIL: test_honest_baseline_chain_is_claimable (tests.gate3.test_fr09_resource_recovery…)
FAIL: test_honest_manifest_with_attributable_evidence_is_claimable (tests.gate3.test_fx_fr07…)
FAIL: test_honest_manifest_without_expected_total_tests_is_claimable (tests.gate3.test_fx_fr07…)
FAIL: test_entry_point_consumes_the_persisted_run_manifest_by_default (tests.gate3.test_fx_fr07…)
FAIL: test_honest_bound_chain_is_claimable (tests.gate3.test_fx01_receipt_binding…)
Ran 47 tests in 0.892s
FAILED (failures=6)
```

   Representative exact messages:
   `AssertionError: False is not true : ['VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT']`
   (`test_receipt`, `test_fr09_resource_recovery`);
   `AssertionError: False is not true : honest attributable suite evidence was rejected: m3_blocked_by='VERIFIER_REPORT_INVALID' evidence_errors=['VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT']`
   (`test_fx_fr07_manifest_completeness`);
   `AssertionError: 1 != 0 : the shipped entry point did not bind the persisted run manifest; outcome={'m3_would_be_claimable': False, 'm3_blocked_by': 'VERIFIER_REPORT_INVALID', … 'evidence_errors': ['VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT']}`
   (`TestShippedEntryPointBindsManifest`).

5. **BLOCKER — an eighth honest call site exists that RR-1 … RR-7 do not cover.**
   `tests/gate3/test_fx01_absent_typed_fields.py:121` (lane **R6**'s module, explicitly outside this
   lane's writable set) calls `run_verification(evidence_dir=str(work), subjects=[refinement],
   container_path=selected["path"])` with no `attempt_id`, and its manifest (`:131-138`) has no
   `attempt_id`. RR-1 therefore flips two of its controls:

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fx01_absent_typed_fields
FAIL: test_explicitly_restated_present_and_equal_typed_fields_still_claim (…)
FAIL: test_honest_bound_chain_with_all_typed_fields_present_is_claimable (…)
Ran 15 tests in 0.238s
FAILED (failures=2)

AssertionError: False is not true : honest bound chain was rejected:
m3_blocked_by='VERIFIER_REPORT_INVALID'
evidence_errors=['VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT']
  at tests/gate3/test_fx01_absent_typed_fields.py:227
```

   R5's RR list was authored against base `ec59280`, before R6's wave-2 module existed, so no RR
   could have covered it. The required repair is the identical mechanical binding (no assertion
   change) and is reported as an open blocker / recommended RR-8 (§10).

6. **Two pre-existing base failures are NOT caused by this lane.** At pristine `db57162`
   `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` →
   `Ran 480 tests … FAILED (failures=1, errors=2, skipped=1)`, all in
   `tests/gate3/test_fx06_principal_authority.py`
   (`test_control_genuine_nonfixture_human_remains_real_authority`,
   `test_control_synthetic_human_fixture_scope_remains_valid_for_synthetic_plan`,
   `test_real_scope_plan_cannot_pin_fixture_addressed_principal`). The authoritative runner at
   pristine base also exits 1 with `modules_executed 64 / 64` and exactly
   `BASE FAIL: test_fx06_principal_authority`. This is lane R8 / root `plan.py` territory (the
   packet notes the root is concurrently editing `src/gate3/plan.py`); it was not touched here.

7. **`fr07-run-attempt` was an orphan literal.** `grep -rn "fr07-run-attempt" tests/ scripts/ src/`
   at base matches only `tests/gate3/test_fr07_receipt_claimability.py:178`; at HEAD it matches no
   source file. `verify_verifier_report` has exactly one caller (`src/gate3/receipt.py:132`).

8. **Final per-module state at HEAD `8bfb17c`:**

```
test_receipt                                   Ran 2 tests  OK
test_fr09_resource_recovery                    Ran 14 tests OK
test_fr07_receipt_claimability                 Ran 11 tests OK
test_fx_fr07_manifest_completeness             Ran 12 tests OK
test_fx01_receipt_binding                      Ran 8 tests  OK
test_fx01_absent_typed_fields                  Ran 15 tests FAILED (failures=2)   <-- RR-8 blocker
test_fx_d1c_attestation_attempt_binding        Ran 9 tests  OK
test_fx04_qc_identity_seam                     Ran 14 tests OK
test_fr06_verifier_attestation                 Ran 11 tests OK
test_fr15_full_chain                           Ran 17 tests OK
```

## 5. Analysis

1. **RR-1 is a real closure, not a tightening that leaves an escape.** The check is exact equality
   with no prefix/shape exemption, so a minted `vatt_…` identity and a different run's identity are
   both rejected; the two failure modes keep **distinct** axes (`VERIFIER_ATTEMPT_ID_UNBOUND` when no
   expectation is supplied, `VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT` on mismatch), and both
   are reported in `evidence_errors` in addition to firing the `VERIFIER_REPORT_INVALID` gate. The
   `None` case also keeps its pre-existing `B2_EVIDENCE_ATTEMPT_UNBOUND` axis, so the closed-FR
   binding-omitted control (`test_fr07_receipt_claimability`) is untouched.
2. **The honest positive controls required the call-site edits, exactly as the packet predicted.**
   Because the producer records a caller-supplied `attempt_id` verbatim and otherwise mints an
   unbindable `vatt_…`, every honest chain must now pass the run attempt to `run_verification` and
   record the same value in its persisted manifest. RR-2 … RR-7 do that at all five test call sites
   plus the shipped entry point.
3. **RR-6 is an inversion, not a deletion or a weakening.** The replaced test asserted
   `assertNotEqual(attestation_attempt, expected_attempt)` (documenting the divergence); it now
   asserts `assertEqual` on the same two values. The removed `assertIsInstance`/`assertTrue`
   sub-assertions are subsumed by the equality against a known non-empty string constant. The
   module's other seven tests (all fail-closed attack locks) are untouched.
4. **RR-4 had no flipping control, and that is expected.** `test_fr07_receipt_claimability` contains
   no honest *claimable* control (its only `m3_would_be_claimable` reference is inside
   `_assert_not_claimable`), so it stayed green at RR-1-only. Its honest chain nevertheless carried
   three divergent identities (`manifest='fr07-run-attempt'`, `attestation='vatt_…'`,
   `B2=expected='fr07-attempt'`); RR-4 is the canonical-binding correction, and the module stays
   green before and after — no assertion changed.
5. **`expected_verifier_attempt_id` remains a caller scalar.** RR-1 binds it to the attestation only.
   The root residual (cross-binding it to `manifest["attempt_id"]` inside `build_receipt`, which
   would force `scripts/make-gate3-receipt.py`'s literal and the persisted runner manifest to move
   together) was deliberately **not** taken; see §9.
6. **The lane cannot reach the packet's "all OK" acceptance within its writable set.** The residual
   red is exactly the two R6-module assertions in §4.5 plus the two pre-existing R8/root failures in
   §4.6. I did not edit the R6 module (explicit prohibition) and did not weaken anything to make the
   suite look green.

## 6. Deliverable detail

### 6.1 Commits (base `db57162`)

| Commit | Label | Content |
| --- | --- | --- |
| `130b25a` | RED | RR-1 only: enforce the binding in `src/gate3/receipt.py` |
| `7cdca03` | GREEN | RR-2 + RR-3: bind the two closed-FR positive controls |
| `1ae7ff3` | GREEN | RR-4 + RR-5 + RR-6: bind the claimability controls and invert the divergence lock |
| `8bfb17c` | GREEN | RR-7: bind the shipped receipt entry point |
| memo commit | DOCS | this memo |

### 6.2 RR-1 … RR-7 → exact commit and exact before/after observation

| RR | Path / change | Commit | Before (observed) | After (observed) |
| --- | --- | --- | --- | --- |
| **RR-1** | `src/gate3/receipt.py`: comment `NOT ENFORCED HERE` → `ENFORCED`; `verify_verifier_report(...,expected_verifier_attempt_id=None)`; insert `VERIFIER_ATTEMPT_ID_UNBOUND` / `VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT` after the `VERIFIER_DID_NOT_AGREE` line; pass the expectation at `build_receipt` | `130b25a` | base `db57162`, `/tmp/r9-probe/probe_rr1.py`: `[divergent] m3_would_be_claimable=True m3_blocked_by=None evidence_errors=[]`; `[mismatch] attestation_verifier_attempt_id='run-attempt-other' m3_would_be_claimable=True` | HEAD, same probe: `[divergent] attestation_verifier_attempt_id='vatt_d565b3a1aadb44a1' m3_would_be_claimable=False m3_blocked_by='VERIFIER_REPORT_INVALID' evidence_errors=['VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT']`; `[mismatch]` identical axis; `[unbound] evidence_errors=['VERIFIER_ATTEMPT_ID_UNBOUND','B2_EVIDENCE_ATTEMPT_UNBOUND']` (distinct); `[bound] m3_would_be_claimable=True` (honest control preserved) |
| **RR-2** | `tests/gate3/test_receipt.py:14`: `run_verification(...,attempt_id='a')`; manifest `{'idempotency_key':'x','attempt_id':'a',…}` | `7cdca03` | RR-1-only tree `130b25a`: `PYTHONPATH=src python3 -m unittest tests.gate3.test_receipt` → `Ran 2 tests … FAILED (failures=1)`; `AssertionError: False is not true : ['VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT']` | HEAD: `PYTHONPATH=src python3 -m unittest tests.gate3.test_receipt` → `Ran 2 tests … OK` |
| **RR-3** | `tests/gate3/test_fr09_resource_recovery.py:256` multi-line `run_verification(…,attempt_id="a")`; manifest gains `"attempt_id": "a"` | `7cdca03` | RR-1-only tree: `… test_fr09_resource_recovery` → `Ran 14 tests … FAILED (failures=1)`; `AssertionError: False is not true : ['VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT']` (in `test_honest_baseline_chain_is_claimable`) | HEAD: `Ran 14 tests … OK` |
| **RR-4** | `tests/gate3/test_fr07_receipt_claimability.py:167` multi-line `run_verification(…,attempt_id=ATTEMPT_ID)`; manifest `"attempt_id": "fr07-run-attempt"` → `ATTEMPT_ID` | `1ae7ff3` | base `db57162`, `/tmp/r9-probe/probe_identities.py`: `manifest.attempt_id='fr07-run-attempt'`, `attestation.verifier_attempt_id='vatt_0121bd4bdc313698'`, `B2='fr07-attempt'`, `expected='fr07-attempt'` (three divergent identities). No test flipped (this module has no honest *claimable* control) | HEAD, same probe: all four values are `'fr07-attempt'`; `Ran 11 tests … OK` both before and after (no assertion changed) |
| **RR-5** | `tests/gate3/test_fx_fr07_manifest_completeness.py:145` multi-line `run_verification(…,attempt_id=ATTEMPT_ID)`; `honest_manifest` gains `"attempt_id": ATTEMPT_ID` | `1ae7ff3` | base: `manifest.attempt_id=None`, `attestation='vatt_68a9e6e260ac1b3c'`, `B2=expected='fxfr07-attempt'`; RR-1-only tree: `Ran 12 tests … FAILED (failures=3)` — `honest attributable suite evidence was rejected: … ['VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT']` (×2) and `the shipped entry point did not bind the persisted run manifest; … 'm3_blocked_by': 'VERIFIER_REPORT_INVALID'` | HEAD: probe shows all four values `'fxfr07-attempt'`; `Ran 12 tests … OK` |
| **RR-6** | `tests/gate3/test_fx01_receipt_binding.py:133` multi-line `run_verification(…,attempt_id=ATTEMPT_ID)`; manifest gains `"attempt_id": ATTEMPT_ID`; test **inverted**: `test_attestation_naming_an_unrelated_verifier_attempt_is_recorded` (`assertNotEqual`) → `test_attestation_attempt_is_bound_to_the_run_attempt` (`assertEqual`) | `1ae7ff3` | base: `manifest.attempt_id=None`, `attestation='vatt_bee7675c238d98d9'`, `B2=expected='fx01-attempt'`; the old test name occurs once in source and asserted the divergence; RR-1-only tree: `Ran 8 tests … FAILED (failures=1)` — `honest bound chain was rejected: … ['VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT']` | HEAD: probe shows all four values `'fx01-attempt'`; old test name occurrences = 0; `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx01_receipt_binding.TestFx01ReceiptBinding.test_attestation_attempt_is_bound_to_the_run_attempt -v` → `Ran 1 test … OK`; module `Ran 8 tests … OK` |
| **RR-7** | `scripts/make-gate3-receipt.py:22`: `run_verification(…,attempt_id='receipt-attempt')` | `8bfb17c` | base, `/tmp/r9-probe/probe_entrypoint.sh` (production-shaped temp workspace): `entry_point_exit=0`, `m3_would_be_claimable = True`, `m3_blocked_by = None`, `attestation.verifier_attempt_id = 'vatt_d7f7ebc4c6525d8b'` (minted, unbindable); RR-1-only tree: `TestShippedEntryPointBindsManifest.test_entry_point_consumes_the_persisted_run_manifest_by_default` → `AssertionError: 1 != 0 : … 'm3_blocked_by': 'VERIFIER_REPORT_INVALID' … ['VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT']` | HEAD, same probe: `entry_point_exit=0`, `m3_would_be_claimable = True`, `m3_blocked_by = None`, `evidence_errors = []`, `attestation.verifier_attempt_id = 'receipt-attempt'`; `Ran 12 tests … OK` for the module |

### 6.3 Changes made (diff scope)

* `src/gate3/receipt.py` — 11 insertions / 10 deletions; exactly the four RR-1 hunks.
* `tests/gate3/test_receipt.py` — two fragments on the single existing line 14.
* `tests/gate3/test_fr09_resource_recovery.py` — the `run_verification` call and one manifest key.
* `tests/gate3/test_fr07_receipt_claimability.py` — the `run_verification` call and one manifest value.
* `tests/gate3/test_fx_fr07_manifest_completeness.py` — the `run_verification` call and one manifest key.
* `tests/gate3/test_fx01_receipt_binding.py` — the `run_verification` call, one manifest key, the test
  inversion, and a documentation-only replacement of the module header's `CONFLICT RECORDED`
  paragraph (which asserted in the present tense that the clause "is NOT enforceable in
  `src/gate3/receipt.py`") with a `RESOLVED` paragraph. **No assertion was weakened, skipped or
  deleted anywhere**; the only assertion change is RR-6's `assertNotEqual` → `assertEqual`.
* `scripts/make-gate3-receipt.py` — one kwarg added to the `run_verification` call.

### 6.4 Acceptance commands

| Command | Result |
| --- | --- |
| `PYTHONPATH=src python3 -m unittest tests.gate3.test_receipt tests.gate3.test_fr09_resource_recovery tests.gate3.test_fr07_receipt_claimability tests.gate3.test_fx_fr07_manifest_completeness tests.gate3.test_fx01_receipt_binding tests.gate3.test_fx01_absent_typed_fields tests.gate3.test_fx_d1c_attestation_attempt_binding tests.gate3.test_fx04_qc_identity_seam tests.gate3.test_fr06_verifier_attestation tests.gate3.test_fr15_full_chain` | **exit 1** — `Ran 113 tests … FAILED (failures=2)`; both failures are `tests.gate3.test_fx01_absent_typed_fields` (RR-8 blocker, §4.5). All nine other modules OK. |
| `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | **exit 1** — `Ran 480 tests in 2.609s`, `FAILED (failures=3, errors=2)`; base was `Ran 480` / `FAILED (failures=1, errors=2)`, so the R9 delta is exactly the two R6-module failures. (`skipped=1` appears only when `docs/gate3/run-manifest.json` is absent — `tests/gate3/test_suite_budget.py:8` skips itself; after the runner has been executed here the skip correctly disappears.) |
| `bash scripts/run-gate3-suite.sh` | **exit 1** — `modules_executed 64 / 64`, `failures` = `[test_fx01_absent_typed_fields (B, FAILED), test_fx06_principal_authority (B, FAILED)]`; base runner was `failures = [test_fx06_principal_authority]`. |
| `python3 scripts/verify-gate3.py` | **exit 0** — `agreement = AGREE`, `mandatory_checks_passed = True`, 4/4 checks PASS (`gate3_does_not_import_other_gates`, `independent_re_derivation`, `source_stream_and_tail_identity`, `canonical_contract_blob_unchanged`). |
| `python3 docs/agent-runs/…/root/checks/gate3_static_checks.py --repo . --base f6b4df2638273bcf10140551573fd90b5110b0b9 --check properties,scope,blob,verify,suite` | **exit 1 / OVERALL FAIL** — `properties` PASS (12 schemas exactly Appendix-A), `scope` PASS (109 integrated paths), `blob` MATCH `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, `verify` PASS (4/4), **`suite` FAIL** (unit exit 1: `Ran 480 … failures=3, errors=2`; runner exit 1). The suite failure is the union of the two pre-existing base failures and R9's RR-8 blocker. |
| `git diff --name-only db57162..HEAD` | **exactly the seven assigned code paths** (see §7); the lane memo is the eighth path and is the required §6 artifact. |

## 7. Owned paths actually changed

Code paths (exactly the seven assigned, no more):

* `src/gate3/receipt.py`
* `tests/gate3/test_receipt.py`
* `tests/gate3/test_fr09_resource_recovery.py`
* `tests/gate3/test_fr07_receipt_claimability.py`
* `tests/gate3/test_fx_fr07_manifest_completeness.py`
* `tests/gate3/test_fx01_receipt_binding.py`
* `scripts/make-gate3-receipt.py`

Plus the mandated lane memo `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R9-receipt-attempt-binding.md`
(CHILD_LANE_CONTRACT §6). `docs/gate3/**` exists untracked as the authoritative runner's own
byproduct and was deliberately **not** committed (same practice as lane R5).

## 8. Candidate-B mapping

Not in scope. No Candidate-B code was read, adapted or introduced; no `src/gate3_challenger_b/**` or
`tests/gate3_challenger_b/**` path exists or was created. `scope` static check PASS confirms the
authorized-path boundary.

## 9. Risks / NOT_OBSERVED

1. **BLOCKER (open): the R6 module is an uncovered honest call site.** RR-1 flips
   `tests/gate3/test_fx01_absent_typed_fields.py:227` and its sibling
   (`test_explicitly_restated_present_and_equal_typed_fields_still_claim`) to blocked with
   `VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT`. The one-line-class repair is **outside this
   lane's writable set** and was not made. Recommended RR-8 (root-owned, no assertion change):
   in `_honest_chain` add `attempt_id=ATTEMPT_ID` to the `run_verification(...)` call at `:121`, and
   add `"attempt_id": ATTEMPT_ID,` to the run-manifest dict at `:131-138`.
2. **Pre-existing base red, not this lane's.** `tests/gate3/test_fx06_principal_authority.py` fails
   at pristine `db57162` (1 failure, 2 errors) and is the only runner failure at base. It belongs to
   lane R8 / the root's concurrent `src/gate3/plan.py` work and was not read or modified here.
3. **`expected_verifier_attempt_id` is still a caller scalar (R5 §9.3 residual 3, root decision).**
   RR-1 binds it to the attestation, not to the persisted run manifest. A follow-up could require
   `expected_verifier_attempt_id == manifest["attempt_id"]` inside `build_receipt`; that would also
   require moving `scripts/make-gate3-receipt.py`'s `'receipt-attempt'` literal and the runner's
   persisted manifest attempt into agreement. Recorded, not silently widened.
4. **`tests/gate3/test_fx01_receipt_binding.py` header edit.** RR-6's spec enumerated three hunks;
   I additionally replaced the module header's now-false `CONFLICT RECORDED` paragraph (present
   tense: "That clause is NOT enforceable in `src/gate3/receipt.py`") with a `RESOLVED` paragraph.
   This is documentation only — no assertion, fixture or test name other than the RR-6 inversion
   changed — and is disclosed here because it goes slightly beyond RR-6's literal hunk list.
5. **Known pre-existing flake (R5 §9.1).** `tests/gate3/test_fr09_resource_recovery.py` can fail
   with `RuntimeError: lease held: stale-lock recovery lost the race` (`src/gate3/lease.py:121`) when
   a sibling holds the shared `/tmp/gate3-heavy-lease.lock`. Not observed during this lane's runs
   (single-digit retry loop never needed a retry); `lease.py` is outside this lane's scope and was
   not touched. The lock file was never manipulated.
6. **NOT_OBSERVED:** real-media execution, provider/model calls, protected media, production
   promotion, real editorial authority — none exercised or claimed. `NOT_OBSERVED` for any
   interaction between this change and paths owned by other concurrently-running lanes.

## 10. Handoff

* Status: COMPLETE for the seven authorized requests (all applied as specified, RED-first evidence
  captured); lane claim is not acceptance.
* Verdict: FR-07 D1(c) **consumer half CLOSED** at the receipt seam (`receipt.py` now enforces exact
  equality with distinct `VERIFIER_ATTEMPT_ID_UNBOUND` / `VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT`
  axes), and all five assigned honest call sites plus the shipped entry point bind the one canonical
  run attempt. RR-6's divergence test is inverted to the binding assertion.
* Base SHA: `db571626ebcac09d55406a2d79c329840880acc2`. Head: `8bfb17c724ad12bc6e6d1209008a0cabd849d65a`
  (implementation commits) + `6eb53a9` (this memo) + the follow-up memo-record commit (branch tip).
* Memo commit: `6eb53a9e7523c0fd6229b3574ecf7d21affb4aa9` (see §1).
* Changed paths: exactly the seven assigned code paths (§7) + this memo.
* Blockers: **one** — the R6-module honest call site (§9.1) needs RR-8; until then the packet's
  "all OK" acceptance cannot be reached (suite exit 1: 480 tests, failures=3, errors=2 vs base's
  failures=1, errors=2).
* Recommended next action: root applies RR-8 (§9.1) in `tests/gate3/test_fx01_absent_typed_fields.py`
  (two mechanical edits, no assertion change), then re-runs the focused set + discover + runner +
  verify + static checks; the residual `test_fx06_principal_authority` red is root/R8's own
  `plan.py` workstream. No assertion was weakened anywhere to produce this result.
