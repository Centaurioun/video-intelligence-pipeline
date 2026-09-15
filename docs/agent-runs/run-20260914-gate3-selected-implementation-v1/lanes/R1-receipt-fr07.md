# Lane R1-receipt-fr07

## 1. Lane identity

- Run id: `run-20260914-gate3-selected-implementation-v1`
- Lane id: `R1-receipt-fr07`
- Kind: GREEN remediation (owner-authorized bounded remediation generation 1; authored its own RED first)
- **Base SHA (actual, `git rev-parse HEAD` on entry): `0596a792fa36009be7366fa98a73ccb543cebbd3`**
- Base SHA as stated in the lane packet: `8a224ac`. **Correction:** that commit is *not* this
  worktree's base. `8a224acdbbfc0665104b3b916e20697a162206fd`
  ("remediation generation 1 write-collision map and wave plan", 2026-09-15 14:32:39 +0300) is a
  **descendant** of `0596a79` ("exploit verification", 14:32:22 +0300) on branch
  `experiment/gate3-selected-candidate-v1`; `git merge-base --is-ancestor HEAD 8a224ac` returns 0 and
  `git log --oneline 8a224ac..HEAD` is empty. All work here is against the real worktree HEAD.
- Branch: `rem/R1-receipt-fr07`
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R1-receipt-fr07`
- Head SHA after commits: `f0784c1` (RED tests) then `20a10a6` (GREEN implementation); memo commit
  SHA recorded in section 10.

## 2. Scope and question answered

I was asked to remediate three confirmed FR-07/FX-1 defects inside a closed writable set
(`src/gate3/receipt.py`, `scripts/make-gate3-receipt.py`, `scripts/run-gate3-suite.sh`, two new test
modules, this memo): D1, a claimable receipt over an attestation that records its own verification
failure; D2, an unattributable caller `passed` scalar accepted as suite completeness; D3, the shipped
entry point never binding the persisted run manifest. I did not touch any other path; I did not edit
the read-only modules `tests/gate3/test_fr07_receipt_claimability.py` or `src/gate3/verify.py`; I did
not spawn subagents, use the network, or weaken/skip/edit any existing test or assertion. One clause
of D1 (the attestation attempt binding) could not be implemented without breaking a closed-FR
positive control and is reported as a blocker in section 9.

## 3. Authority read

1. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` — read in
   full (§2 absolute rules, §5 GREEN requirements, §6 memo format).
2. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §4 FR-07 (lines 90-94), quoted
   verbatim at `0596a79` (the contract file is unchanged since and its blob is
   `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`):

   > ### FR-07 — Exact receipt candidate/run/suite/evidence binding
   > **Severity:** BLOCKER
   > **Affected:** `receipt.py`, `scripts/make-gate3-receipt.py`, receipt tests.
   > **Required result:** receipt consumes exact persisted run manifest for exact selected
   > candidate/attempt and derives completeness/success from attributable evidence.
   > **Acceptance:** wrong SHA, fake pass count, missing/mismatched manifest, absent measurement
   > path, exact B2 wrong-byte attack, tampered strings/digests all block claimability.

   Contract §6 (`:166`): "FR-06/08/09/10/14/15 precede final FR-07 claimability closure."
3. `docs/agent-runs/.../certification-round-1/README.md` — frozen SHA reviewed by certifiers
   `0d539523033e780292b1f9c9258f463ab652983a`; C-A `BLOCKERS`, C-B `BLOCKERS` (7 exploits).
4. `docs/agent-runs/.../certification-round-1/memos/C-A-authority-spec.md` §3 FR-07 (`:35-36`) and
   §5 blockers 1-2 (`:71-72`) — my findings:

   > 1. **FR-07 — fake pass count does not block claimability.** ... `src/gate3/receipt.py:31` takes
   >    `passed` as a caller scalar and the only use is the gate `("NO_TESTS_PASSED", passed>0)` at
   >    `receipt.py:66` ... An honest manifest (`test_receipt.py:14`, `modules_executed` present) plus
   >    `passed=10**6` yields `m3_would_be_claimable=True`.
   > 2. **FR-07 — the shipped receipt entry point never consumes the run manifest.** ...
   >    `scripts/make-gate3-receipt.py:19` calls `build_receipt(...)` without `run_manifest_path`
   >    (nor does `run-gate3-suite.sh` record any candidate SHA in `input_revision_refs`;
   >    `run-gate3-suite.sh:43` passes `input_revision_refs=[]`).

5. `docs/agent-runs/.../certification-round-1/memos/C-B-adversarial-falsegreen.md` exploits 1 (FX-1,
   `:23-40`) and `docs/agent-runs/.../ledger.md` §16-§17 (owner remediation union; FX-1 CONFIRMED).
6. `docs/agent-runs/.../root/checks/gate3_static_checks.py` — the acceptance checker (`scope` uses
   `AUTHORIZED_PREFIXES`/`AUTHORIZED_EXACT`; `suite` runs the correct unit invocation plus the runner).
7. Source read: `src/gate3/receipt.py` (whole), `src/gate3/verify.py` (read-only), `scripts/make-gate3-receipt.py`,
   `scripts/run-gate3-suite.sh`, `src/gate3/runmanifest.py`, and the FR-07/FR-08/FR-09/FR-06 test modules.

## 4. Observed facts

F1. **All three defects reproduce on the actual base SHA, not only on the frozen one.** Lane B's
preserved probe re-run at `0596a79`
(`PYTHONPATH=src GATE3_ARTIFACT_ROOT=/tmp/certb/artroot python3 /tmp/certb/probe1_receipt.py`):

```
"A_evidence_describes_other_bytes": {"wrong_bytes_accepted": true}
"B_verifier_attempt_not_the_run_attempt": {"m3_would_be_claimable": true}
"C_attestation_records_total_verification_failure": {"observation_source_bytes_match": false,
     "attestation_agreement": "AGREE", "mandatory_checks_passed": [true, []],
     "m3_would_be_claimable": true}
"D_declared_stream_not_in_named_bytes": {"real_stream_index": 0, "declared_stream_index": 1,
     "m3_would_be_claimable": true, "m3_blocked_by": null}
```

F2. `src/gate3/receipt.py:16-30` (base) inspected only field *presence*, `agreement`,
`independent_of_producer`, `named_input_digest` and `observations[0].measured_stream_index`; it never
read `source_bytes_match`, `stream_identity_matches`, `endpoints_are_pts_members`,
`tail_matches_measured_tail`, `claimed_stream_index` or `declared_source_digest`. `src/gate3/verify.py:75-107`
likewise checks only field presence plus the two top-level booleans.

F3. `src/gate3/receipt.py:54-55` (base) accepted any `failures` **list** (empty or not) and required
only a truthy `modules_executed`; `src/gate3/receipt.py:66` made `passed>0` a suite gate on its own.
`tests/gate3/test_receipt.py:14` and `tests/gate3/test_fr09_resource_recovery.py:267-270` both show
that an honest manifest plus `passed=10**6` yields `m3_would_be_claimable=True`.

F4. `scripts/make-gate3-receipt.py:19` (base) called `build_receipt` without `run_manifest_path`;
`scripts/run-gate3-suite.sh:43` (base) passed `input_revision_refs=[]`. Observed production
consequence: `docs/gate3/run-manifest.json` (written by the runner) named no candidate, so
`--candidate-sha <HEAD>` was blocked by `RUN_MANIFEST_FILE_ABSENT`.

F5. **The read-only FR-07 fake-pass case is vacuous, and this is now demonstrated against the base
code.** `tests/gate3/test_fr07_receipt_claimability.py:281-290` builds its chain through
`_build_honest_chain` (`:145-220`), whose `base` dict has **no** `run_manifest_path` key; the receipt
is therefore already blocked, and the blocking reason is in the test's own `SUITE_AXIS` synonym tuple
(`:76-82`). Observed by running the read-only module's own helper under both the base and the fixed
`receipt.py` (base extracted with `git show 0596a79:src/gate3/receipt.py` into a temporary
`PYTHONPATH` overlay; no repository file was modified):

```
BASE   m3_blocked_by=CANDIDATE_IDENTITY_UNBOUND  evidence_errors=['RUN_MANIFEST_FILE_ABSENT']
       claimable=False   axis in SUITE_AXIS: ['RUN_MANIFEST_FILE_ABSENT']
FIXED  m3_blocked_by=SUITE_COMPLETENESS_NOT_DERIVED
       evidence_errors=['RUN_MANIFEST_FILE_ABSENT','SUITE_COMPLETENESS_NOT_DERIVED:NO_ATTRIBUTABLE_RUN_MANIFEST']
       claimable=False   axis in SUITE_AXIS: ['SUITE_COMPLETENESS_NOT_DERIVED','RUN_MANIFEST_FILE_ABSENT']
```

Baseline confirmation: before any change, `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr07_receipt_claimability tests.gate3.test_receipt tests.gate3.test_fr09_resource_recovery tests.gate3.test_fr06_verifier_attestation` → `Ran 38 tests ... OK`, i.e. the fake-pass case is green without ever exercising the fake-pass path.

F6. **D1(c) is not implementable inside the writable set.** `src/gate3/verify.py:72` mints
`verifier_attempt_id = "vatt_" + sha256(f"{measured}|{VERIFIER_ID}|{'|'.join(ids)}|{time.time_ns()}")[:16]`,
i.e. an identity independent of any caller-supplied attempt, and `run_verification`
(`verify.py:109`) has no attempt parameter. Observed on an honest chain: attestation
`verifier_attempt_id = "vatt_0c638a855df8d223"` versus the caller's
`expected_verifier_attempt_id = "fx01-attempt"`. The shipped callers
(`scripts/make-gate3-receipt.py:19`, `tests/gate3/test_receipt.py:14`,
`tests/gate3/test_fr09_resource_recovery.py:281`) pass the B2/run attempt, which
`receipt.py:37` consumes as `verify_discriminating_report(expected_run_attempt=...)`. Probe 1's
honest sanity case is claimable with exactly this divergence.

F7. Baseline and post-fix suite/runner evidence (all serial, one process at a time):

```
base   discover: Ran 339 tests ... OK (skipped=1)
post   discover: Ran 359 tests ... OK (skipped=1)      # 339 + 20 new
post   runner:   exit 0, modules_executed=56 modules_expected=56, failures=[], 0 failure entries
post   static:   OVERALL: PASS (properties, scope, blob, verify, suite)
```

## 5. Analysis

1. **D1 (OBSERVED, fixed).** The defect is that the receipt trusts an attestation's *self-declared*
   summary (`agreement`, and the per-observation booleans it never reads). The fix re-derives each
   observation's outcome from the observation's own typed fields and requires it to agree with the
   persisted measurement. This closes attacks C (each outcome field) **and** attack D, because in
   attack D the attacker tampers `measured_stream_index` to `1` while `claimed_stream_index` stays
   `0`; a plain truthiness test on the summary boolean would still have accepted it. That
   derivation step is INFERRED as necessary rather than literal in the owner text: the owner text
   lists truthiness plus "each observation's `measured_stream_index` must equal the persisted
   measurement's stream", and the latter alone does not close attack D (both the tampered
   measurement and the tampered observation say `1`). Section 9 records this as a deliberate,
   documented strengthening.
2. **D1(c) (OBSERVED conflict, NOT implemented).** See F6. Enforcing "the attestation's
   `verifier_attempt_id` must equal the expected attempt" flips the closed-FR positive controls
   `tests/gate3/test_receipt.py:14` and `tests/gate3/test_fr09_resource_recovery.py:357-364` from
   claimable to blocked, and would make `tests/gate3/test_fr07_receipt_claimability.py`'s
   `test_b2_attempt_mismatch_blocks_claimability` unfalsifiable. Per contract §2 ("If an existing
   test appears wrong, raise it to the root - do not edit it") I did not weaken or edit any test and
   did not implement the clause. The correct repair is upstream: the verifier producer
   (`src/gate3/verify.py`, outside this lane's writable set) must accept a caller/run-supplied
   attestation attempt (or `run_verification` must echo the run attempt into the attestation), after
   which `build_receipt` can bind it. A one-line comment at `src/gate3/receipt.py:53-59` records this
   so the gap cannot be mistaken for an oversight.
3. **D2 (OBSERVED, fixed).** Suite completeness is now a function of attributable evidence
   (`manifest.failures` must be an EMPTY list, `manifest.tool_runtime_observations.modules_executed`
   must be recorded) with the caller scalar bounded by the attestation's `expected_total_tests` when
   present; the axis is its own gate (`SUITE_COMPLETENESS_NOT_DERIVED`) and is also carried in a new
   `suite_completeness_evidence` audit field. The read-only synonym list already contained the axis
   name, so the read-only module is unaffected. INFERRED design choice: the cross-check is a
   one-sided upper bound (`passed > expected_total_tests` blocks) rather than equality, because the
   authority says "cross-checked against" and an honest run may legitimately record fewer passing
   tests than expected (skips). A caller scalar can therefore never make a receipt claimable by
   itself, but it can make it unclaimable.
4. **D3 (OBSERVED, fixed).** The runner now records the resolved `git rev-parse HEAD` revision in
   `input_revision_refs` and in `tool_runtime_observations.candidate_revision`, and the entry point
   locates and passes `--run-manifest` (default `<evidence-dir>/../run-manifest.json`, i.e. the path
   the runner persists). `--candidate-sha` deliberately keeps its `UNBOUND` default rather than being
   derived from the manifest: the caller's candidate claim must be *checked against* the manifest,
   never silently taken from it. Absent manifest and wrong candidate SHA both stay fail-closed
   (observed: `RUN_MANIFEST_FILE_ABSENT` / `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA`, exit 1).
5. **Vacuous-test repair (OBSERVED, repaired out-of-module).** Per the lane packet the read-only
   module must not be edited, so the genuine D2 regression lives in
   `tests/gate3/test_fx_fr07_manifest_completeness.py`. The root must repair
   `tests/gate3/test_fr07_receipt_claimability.py:281-290` by giving that case a persisted honest
   manifest so the fake-pass path is actually exercised. Evidence of vacuity is F5.

## 6. Deliverable detail

### RED designs and their observed pre-fix failures

`tests/gate3/test_fx01_receipt_binding.py` (8 tests; 5 RED, 1 positive control, 2 fail-closed
locks) — `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx01_receipt_binding -v` at
`0596a79` → `Ran 8 tests ... FAILED (failures=5)`:

```
FAIL: test_observation_recording_source_bytes_failure_blocks_claimability
AssertionError: True is not false : attestation observation records source_bytes_match=False:
  receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
FAIL: test_observation_recording_stream_identity_failure_blocks_claimability
AssertionError: True is not false : ... stream_identity_matches=False ...
FAIL: test_observation_recording_tail_failure_blocks_claimability
AssertionError: True is not false : ... tail_matches_measured_tail=False ...
FAIL: test_observation_recording_endpoint_failure_blocks_claimability
AssertionError: True is not false : ... endpoints_are_pts_members=False ...
FAIL: test_observation_summary_boolean_contradicting_its_own_typed_fields_blocks_claimability
AssertionError: True is not false : observation summary boolean contradicts its own
  claimed/measured stream ...
```

`tests/gate3/test_fx_fr07_manifest_completeness.py` (12 tests; 6 RED, 3 positive controls, 3 locks) —
`PYTHONPATH=src python3 -m unittest tests.gate3.test_fx_fr07_manifest_completeness -v` at `0596a79`
→ `Ran 12 tests ... FAILED (failures=6)`:

```
FAIL: ...TestAttributableSuiteCompleteness.test_manifest_recording_failures_blocks_claimability
FAIL: ...test_caller_pass_count_exceeding_expected_total_tests_blocks_claimability
FAIL: ...test_unattributable_scalar_cannot_ride_on_a_single_module_record
  AssertionError: True is not false : caller pass count 10**6 ...: receipt must not be claimable;
    m3_blocked_by=None evidence_errors=[]
FAIL: ...TestShippedEntryPointBindsManifest.test_entry_point_consumes_the_persisted_run_manifest_by_default
  AssertionError: 1 != 0 : the shipped entry point did not bind the persisted run manifest;
    outcome={'m3_would_be_claimable': False, 'm3_blocked_by': 'CANDIDATE_IDENTITY_UNBOUND',
             'evidence_errors': ['RUN_MANIFEST_FILE_ABSENT']}
FAIL: ...TestRunnerRecordsSelectedCandidate.test_runner_no_longer_records_an_empty_input_revision_set
FAIL: ...test_runner_records_the_candidate_revision_from_git
```

Each RED failed for the intended authority-derived reason (the receipt was claimable, or the
entry point reported `RUN_MANIFEST_FILE_ABSENT`), never for an import/typo/setup error.

### GREEN change and before/after evidence

- `src/gate3/receipt.py`: new `verifier_observation_errors(att, *, subject_ref, stream_index)` called
  from `verify_verifier_report` (re-derivation of `source_bytes_match` from the declared/measured
  digest pair, of `stream_identity_matches` from the claimed/measured stream pair, plus truthiness of
  the endpoints/tail outcomes and every observation's `measured_stream_index` equal to the persisted
  measurement's stream; axes `ATTESTATION_OBSERVATION_INCONSISTENT:<detail>` /
  `MEASUREMENT_STREAM_INDEX_MISMATCH:<ref>`); new `suite_completeness_errors(manifest, att, passed)`
  wired into `cid_errors` and as its own gate `SUITE_COMPLETENESS_NOT_DERIVED`; `NO_TESTS_PASSED` now
  also requires an integral `passed`; new `suite_completeness_evidence` audit field recording what the
  verdict was derived from; a comment recording why D1(c) is not enforced.
- `scripts/make-gate3-receipt.py`: `--run-manifest` (default `<evidence-dir>/../run-manifest.json`),
  passed to `build_receipt` as `run_manifest_path`; the printed outcome now reports the manifest path
  and its presence.
- `scripts/run-gate3-suite.sh`: resolves `git rev-parse HEAD` (fail-closed to `UNBOUND`), records it
  in `input_revision_refs` and `tool_runtime_observations.candidate_revision`, and reports it in the
  runner summary. The digest inventory, atomic `persist_run_manifest` persistence, staging set and
  phase-C ordering are untouched.

Post-fix: both new modules green; `58 tests ... OK` on the focused set;
`Ran 359 tests ... OK (skipped=1)` on the full discover; runner exit 0 with 0 failure entries;
end-to-end production binding observed with the real persisted manifest:

```
$ python3 scripts/make-gate3-receipt.py --candidate-sha $(git rev-parse HEAD) --passed 359
{"m3_would_be_claimable": true, "m3_blocked_by": null,
 "run_manifest": "docs/gate3/run-manifest.json", "run_manifest_present": true,
 "evidence_errors": []}                                    -> exit 0
$ ... --run-manifest /tmp/does-not-exist-manifest.json
{"m3_would_be_claimable": false, "m3_blocked_by": "SUITE_COMPLETENESS_NOT_DERIVED", ...
 "evidence_errors": ["RUN_MANIFEST_FILE_ABSENT",
                     "SUITE_COMPLETENESS_NOT_DERIVED:NO_ATTRIBUTABLE_RUN_MANIFEST"]}  -> exit 1
$ ... --candidate-sha 0000000000000000000000000000000000000000
{"m3_would_be_claimable": false, "m3_blocked_by": "CANDIDATE_IDENTITY_UNBOUND",
 "evidence_errors": ["CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA"]}                          -> exit 1
```

`docs/gate3/run-manifest.json` after the runner: `input_revision_refs =
['20a10a6e9a3b1877f9f750f37587f02d45231f16']`, `failures = []`,
`tool_runtime_observations.candidate_revision` identical, 0 failure entries.

## 7. Owned paths actually changed

```
src/gate3/receipt.py                                    (D1 + D2)
scripts/make-gate3-receipt.py                           (D3)
scripts/run-gate3-suite.sh                              (D3)
tests/gate3/test_fx01_receipt_binding.py                (new; D1 RED+GREEN)
tests/gate3/test_fx_fr07_manifest_completeness.py       (new; D2/D3 RED+GREEN)
docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R1-receipt-fr07.md  (this memo)
```

Nothing else was written. `docs/gate3/**` (runner/receipt output) was regenerated by running the
authoritative tooling and is deliberately left untracked, matching the static checker's
`is_generated()` classification. `src/gate3/verify.py` and
`tests/gate3/test_fr07_receipt_claimability.py` were read but not modified.

## 8. Candidate-B mapping

Not in this lane's scope. No Candidate-B namespace path was created or consulted; the forbidden
paths `src/gate3_challenger_b/**` and `tests/gate3_challenger_b/**` do not exist, and
`tests/gate3/test_fr07_receipt_claimability.py::test_no_parallel_candidate_b_receipt_authority`
remains green (single `build_receipt` owner in `src/gate3/receipt.py`).

## 9. Risks / NOT_OBSERVED

1. **BLOCKER carried, not resolved: D1(c).** The owner requirement "the attestation's
   `verifier_attempt_id` must equal the expected attempt when one is supplied" is not enforced (F6).
   Probe 1 attack B therefore remains open at the receipt layer: an attestation naming a foreign
   `verifier_attempt_id` is still consumable. Recommended next action: extend the verifier producer
   (`src/gate3/verify.py`) to accept and record a caller/run-supplied attestation attempt, then bind
   it in `build_receipt`; the two closed-FR positive controls must be updated in the same change
   (root-owned paths).
2. **Read-only vacuous test not repaired** (F5). The root must repair
   `tests/gate3/test_fr07_receipt_claimability.py:281-290`; this lane could not, by writable-set rule.
3. **Deliberate strengthening beyond the literal owner text.** The derivation check
   `stream_identity_matches == (claimed_stream_index == measured_stream_index)` (and the analogous
   digest derivation) is what closes FX-1 attack D. It is tolerant of *absent* typed fields
   (`None == None` counts as consistent), so a forger who omits `claimed_stream_index` and
   `declared_source_digest` entirely while declaring the summary booleans true is not caught by the
   derivation term alone (the truthiness and persisted-measurement terms still apply). Recorded as a
   residual, not claimed as closed.
4. **The runner assertion is source-level, deliberately.** The runner test asserts on
   `scripts/run-gate3-suite.sh` text (no `input_revision_refs=[]`, a `rev-parse` revision, a non-empty
   revision list) instead of executing the runner, because the runner executes every module in
   `tests/gate3` and would recurse from inside the suite. The behavioural end-to-end evidence for D3
   is the production entry point run recorded in section 6 plus the persisted manifest contents.
5. **One transient spurious failure was observed and is not a defect of this change.** The first
   post-fix `discover` run failed `test_lease.T.test_disk` with
   `RuntimeError: lease held: owner_pid=99467 attempt_id='attempt-99467-1789472356797363000'`. That
   pid was a foreign, then-live process holding the shared `/tmp/gate3-heavy-lease.lock` (the
   concurrency hazard the lane packet warns about); no gate3 process and no lock remained afterwards,
   and three subsequent consecutive `discover` runs were `Ran 359 tests ... OK (skipped=1)`. This
   lane's tests acquire no lease.
6. **NOT_OBSERVED:** the D1 checks were not exercised against a *genuine* stream-tail subject
   (`end_is_stream_tail=True`); the tail term is exercised by flipping
   `tail_matches_measured_tail` to `False` on an honest non-tail observation. A tail-eligible
   container was not produced in this lane, so a real tail observation's `True` value is unobserved
   here (it is covered by FR-03/FR-09 chains that remain green).

## 10. Handoff

- Status: COMPLETE except the carried D1(c) blocker and the read-only vacuous-test repair.
- Verdict: `R1_RECEIPT_FR07_REMEDIATED_WITH_ONE_REPORTED_CONFLICT`.
- Base SHA: `0596a792fa36009be7366fa98a73ccb543cebbd3` (the packet's `8a224ac` is a descendant, not
  this worktree's base). Head: `f0784c1` (RED) → `20a10a6` (GREEN) → this memo's commit.
- Evidence: focused `58 tests OK`; `discover` `Ran 359 tests ... OK (skipped=1)`; runner exit 0 with
  0 failure entries; static checks `--base f6b4df26... --check properties,scope,blob,verify,suite`
  → `OVERALL: PASS`.
- Blockers for the root: (a) D1(c) needs a producer-side change in `src/gate3/verify.py` before the
  receipt can bind the attestation attempt; (b) repair the vacuous case at
  `tests/gate3/test_fr07_receipt_claimability.py:281-290`.
- Recommended next action: root review of `src/gate3/receipt.py` `verifier_observation_errors` and
  `suite_completeness_errors`, then a fresh certifier pass focused on the D1(c) residual and on
  whether the derivation term should also reject *absent* typed fields.
