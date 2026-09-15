# Lane R5-fx4-qc-d1c

## 1. Lane identity

- run id: `run-20260914-gate3-selected-implementation-v1`
- lane id: `R5-fx4-qc-d1c` (L-B)
- kind: GREEN with RED evidence (owner-authorized bounded remediation generation 1)
- named base SHA: `ec59280d9699c33c11e449a9d272fa2732f391a3`
- actual HEAD at lane start: `e14ec178051c8bffa27d9f9756ea2bff30763b23` — verified to be the **parent**
  of the named SHA (`git rev-parse ec59280^` == `e14ec17`), so the lane advanced with
  `git merge --ff-only ec59280` (fast-forward, no reset/rebase/force). Post-advance HEAD ==
  `ec59280d9699c33c11e449a9d272fa2732f391a3`.
- branch: `rem/R5-fx4-qc-d1c`
- worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R5-fx4-qc-d1c`
- head SHA after commits: see §10 (`git rev-parse HEAD`).

## 2. Scope and question answered

Two defects, traced to their real authority seam rather than to a final boolean:

1. **FX-4** — a technical QC `PASS` was obtainable while the consumed attestation observation
   recorded `source_bytes_match: false`, and while a support item declared a stream the named bytes
   do not have. The seam is `QCReport.status` → `evidence.may_consume_for_pass`, which consults only
   the attestation's *own* `measured_stream_index` claim and never the observation's recorded
   outcome fields nor the named bytes. Fixed in `qc.py` (the layer that owns the consumption seam)
   plus the verifier self-check in `verify.py`.
2. **FR-07 D1(c)** — the verifier minted an independent `vatt_<hash>` attempt identity, so on every
   honest chain `attestation.verifier_attempt_id != expected_verifier_attempt_id` and the equality
   clause was unenforceable. Fixed by making the attempt identity a caller/run-supplied binding in
   `verify.py`; the `receipt.py` consumer equality hunk is delivered as a
   `ROOT_RESERVED_EDIT_REQUEST` (§6), together with the root-owned producer-call updates.

Not done: no `receipt.py`/`evidence.py`/test-module edits (other-lane ownership); no schema change;
no widening of scope; no network, no real media, no production promotion.

## 3. Authority read

Read in full or in the cited sections:

- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` §1–§7.
- `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §2, §4 (FR-06/07/14), §5, §6, §8.
- `certification-round-1/memos/C-B-adversarial-falsegreen.md` (FX-1…FX-7),
  `C-A-authority-spec.md` (FR-01/02/04/06/07 + global checks),
  `certification-round-1/lane-b-probes/probe4_qc_verify.py`.
- `ledger.md` §17–§22 (exploit reproduction table, write-collision map, wave-2 frontier, D1(c)).
- `src/gate3/qc.py`, `verify.py`, `evidence.py` (read-only), `receipt.py` (read-only),
  `container.py`, `refinement.py`, `runmanifest.py`, `lease.py`, `discriminating.py`;
  `schemas/gate3/verifier_attestation.json`; `src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md`;
  the root static checker `root/checks/gate3_static_checks.py`.

Binding acceptance sentences, VERBATIM, all quoted at base SHA
`ec59280d9699c33c11e449a9d272fa2732f391a3`:

- FR-14 (`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:132-136`):
  "**Required result:** every deterministic support item consumed for technical PASS is
  independently admissibly verified." / "**Acceptance:** one verified plus one unverified support
  cannot PASS; fully verified support can; synthetic editorial authority remains blocked."
- FR-06 (`:84-88`): "**Acceptance:** same-path producer/verifier, missing/contradictory identities,
  wrong subject/digest/stream, missing runtime identity, or contract mismatch fail closed."
- FR-07 (`:90-94`): "**Required result:** receipt consumes exact persisted run manifest for exact
  selected candidate/attempt and derives completeness/success from attributable evidence." /
  "**Acceptance:** wrong SHA, fake pass count, missing/mismatched manifest, absent measurement path,
  exact B2 wrong-byte attack, tampered strings/digests all block claimability."
- A.10 (`schemas/gate3/verifier_attestation.json:12`): `"verifier_attempt_id": {"type":"string",
  "minLength":1}` (required field).
- A.12/FR-08 (`src/gate3/runmanifest.py:146-159`): the manifest carries `run_id` + a unique
  per-attempt `attempt_id` (`generate_attempt_id`), separate from `idempotency_key`.

## 4. Observed facts

### 4.1 FX-4 — pre-fix (reproduced, intent first)

Command (worktree, base SHA):

```
PYTHONPATH=src python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/certification-round-1/lane-b-probes/probe4_qc_verify.py
```

Observed (trimmed to the load-bearing rows; full output preserved at `/tmp/r5_probe4_prefix.txt`):

```json
"sanity_honest_qc": "PASS",
"ii_observations_record_failure_but_agreement_AGREE": {
  "observation_source_bytes_match": false, "agreement": "AGREE",
  "mandatory_checks_passed": [true, []]},
"iii_producing_and_verifying_entry_points_not_disjoint": {
  "producing_entry_point_ids": ["gate3.verify.run_verification"],
  "verifier_entry_point_id": "gate3.verify.run_verification",
  "mandatory_checks_passed": [true, []]},
"vii_qc_PASS_wrong_stream": {"real_stream_index": 0, "declared_stream": 1, "status": "PASS"},
"viii_qc_PASS_unverified_support": {"observation_source_bytes_match": false, "status": "PASS"},
"ix_qc_PASS_empty_subject_id": {"status": "BLOCKED"},
"x_control_model_scored_blocked": "BLOCKED"
```

The defect REPRODUCED exactly as reported: a technical `PASS` over support whose own attestation
observation records `source_bytes_match: false` (`viii`), and over a wrong-stream support (`vii`,
real stream 0 / declared 1). `ix` is already blocked at base (`subject_identity("")` is falsy, so
`attestation_covers` is False) and `x` is the admissible-negative control.

Permitting code (read): `src/gate3/qc.py:39-43` delegates each item wholesale to
`may_consume_for_pass`; `src/gate3/evidence.py:45-53` (`_stream_binding_ok`) compares the record's
`stream_index` only to the attestation's own `measured_stream_index` and never reads
`source_bytes_match`/`stream_identity_matches`/`endpoints_are_pts_members` or the named bytes;
`src/gate3/verify.py:75-107` (pre-fix) inspected field *presence* plus `agreement` /
`independent_of_producer` only.

### 4.2 FX-4 — post-fix (same probe, same command)

```json
"sanity_honest_qc": "PASS",
"ii_observations_record_failure_but_agreement_AGREE": {"mandatory_checks_passed": [false,
  ["attestation.observations[ref_617827ba92f51ffa].source_bytes_match: NOT_VERIFIED",
   "attestation.observations[ref_617827ba92f51ffa].stream_identity_matches: NOT_VERIFIED",
   "attestation.observations[ref_617827ba92f51ffa].endpoints_are_pts_members: NOT_TRUE",
   "attestation.observations[ref_617827ba92f51ffa].tail_matches_measured_tail: FALSE"]]},
"iii_producing_and_verifying_entry_points_not_disjoint": {"mandatory_checks_passed": [false,
  ["verifier_entry_point_id: NOT_DISJOINT_FROM_PRODUCING_ENTRY_POINTS"]]},
"vii_qc_PASS_wrong_stream": {"real_stream_index": 0, "declared_stream": 1, "status": "BLOCKED"},
"viii_qc_PASS_unverified_support": {"observation_source_bytes_match": false, "status": "BLOCKED"},
"ix_qc_PASS_empty_subject_id": {"status": "BLOCKED"},
"x_control_model_scored_blocked": "BLOCKED"
```

The honest `sanity_honest_qc` remains `"PASS"`; every FX-4 exploit now fails closed.

### 4.3 FR-07 D1(c) — pre-fix honest-chain demonstration

Command: `PYTHONPATH=src python3 /tmp/r5_d1c_repro.py` (probe written to `/tmp`, never in-repo).
It builds the canonical run manifest with `gate3.runmanifest.build_run_manifest`, refines a real
synthetic fixture, and then runs `run_verification` — the honest path the root-owned positive
controls use.

```json
{
  "run_manifest_attempt_id": "attempt-20260915T115438Z-4982-421164ea3e9dc8de",
  "caller_expected_verifier_attempt_id": "a",
  "attestation_verifier_attempt_id": "vatt_e30c865c28b9f0af",
  "attestation_binds_run_manifest_attempt": false,
  "attestation_binds_caller_expected_attempt": false,
  "attestation_attempt_is_minted_vatt": true
}
```

Confirmed: on the honest chain the attestation attempt is a minted `vatt_…` value that equals
neither the run manifest's `attempt_id` nor the expected attempt the callers bind through the B2
report. Permitting code (read): `src/gate3/verify.py:72` (pre-fix) minted
`"vatt_"+sha256(measured|VERIFIER_ID|ids|time_ns)[:16]`, and the producer exposed no parameter for a
caller/run-supplied identity; `src/gate3/receipt.py:51-58` recorded exactly this as unenforceable.

### 4.4 FR-07 D1(c) — post-fix (same probe, supplying the manifest attempt)

Command: `PYTHONPATH=src python3 /tmp/r5_d1c_postfix.py`

```json
{
  "run_manifest_attempt_id": "attempt-20260915T115643Z-8572-8b934e1226a082cb",
  "persisted_attestation_verifier_attempt_id": "attempt-20260915T115643Z-8572-8b934e1226a082cb",
  "producer_matches_run_manifest": true,
  "agreement": "AGREE",
  "wrong_attempt_verifier_attempt_id": "some-other-run-attempt",
  "wrong_attempt_equals_run_manifest_attempt": false
}
```

The producer, the **persisted** `verification-report.json` attestation and the run manifest now
record one canonical identity, while a mismatched run attempt stays observable and unequal (so the
consumer's equality clause blocks it).

### 4.5 RED evidence (observed failing pre-fix, then passing)

`PYTHONPATH=src python3 -m unittest tests.gate3.test_fx04_qc_identity_seam`
→ pre-fix `Ran 14 tests … FAILED (failures=9)` (full text `/tmp/r5_fx04_prefix.txt`); post-fix
`Ran 14 tests … OK`. Failing pre-fix: `...refuses_source_bytes...`, `...refuses_stream_identity...`,
`...refuses_endpoint...`, `...refuses_tail...`, `...refuses_observation_digest...`,
`...refuses_unconsumed...`, `...wrong_stream_support...`, `mandatory_checks_refuse_observation...`,
`mandatory_checks_refuse_producing_entry_point...`. `ALREADY_PASSES` (base-blocked, kept as
regression locks): `...named_bytes_cannot_be_re_measured`, `...support_record_stream...`, and the
three positive controls.

`PYTHONPATH=src python3 -m unittest tests.gate3.test_fx_d1c_attestation_attempt_binding`
→ pre-fix `Ran 9 tests … FAILED (failures=1, errors=9)` (full text
`/tmp/r5_d1c_tests_prefix.txt`); post-fix `Ran 9 tests … OK`. The assertion-form RED is
`test_producer_accepts_a_caller_supplied_run_attempt_identity` (`AssertionError: 'attempt_id' not
found in mappingproxy(OrderedDict({... 'expected_total_tests' ...}))`); the remaining pre-fix
failures are the same interface absence surfaced as `TypeError: … got an unexpected keyword
argument 'attempt_id'`.

## 5. Analysis

1. OBSERVED: FX-4 was a **consumption-authority** defect, not a missing final boolean. `QCReport`
   accepted the attestation's self-declared `agreement`/`measured_stream_index` as authority for the
   subject's identity. (base `qc.py:39-43`, `evidence.py:45-53`.)
2. INFER (labelled): the wrong-stream case cannot be closed by comparing the attestation to itself;
   the only ground truth available to the consumer is the named bytes that `is_verifier_produced`
   already re-hashes. Hence `qc.py` re-parses `named_inputs[0]` and fails closed if unmeasurable.
3. OBSERVED: `mandatory_checks_passed` was blind to observation outcomes and to
   producing∩verifying overlap (probe4 ii/iii) — same defect family, same evidence surface, also in
   the lane's writable `verify.py`. Hardened in the blocking direction only.
4. OBSERVED: the D1(c) gap was structural — the producer offered no identity channel at all, so no
   consumer check could ever be satisfiable. Deferring the equality check (as
   `receipt.py:51-58` did) was the only alternative to breaking the closed-FR controls.
5. INFER (labelled): the canonical run attempt identity is the run manifest's `attempt_id` (A.12 /
   FR-08 `generate_attempt_id`), because it is the per-attempt identity the lease, the persisted
   manifest and the B2 discriminating report already carry — not `run_id` (stable across attempts)
   and not `idempotency_key` (stable across retries of the same logical run).
6. OBSERVED: with the producer parameter added, all honest chains that pass
   `expected_verifier_attempt_id=<X>` to `build_receipt` must also pass `attempt_id=<X>` to
   `run_verification`; those call sites are root-owned tests/scripts and are delivered as
   `ROOT_RESERVED_EDIT_REQUEST`s (§6).

## 6. Deliverable detail

### 6.1 GREEN changes (lane-owned)

`src/gate3/verify.py`

* NEW `observation_identity_errors(att)` — re-derives each observation's outcome from its own typed
  fields: `source_bytes_match is True` AND `declared_source_digest == measured_source_digest`;
  `stream_identity_matches is True` AND `claimed_stream_index == measured_stream_index`;
  `endpoints_are_pts_members is True`; `tail_matches_measured_tail is not False`;
  missing/empty/non-object observations are errors.
* `build_verifier_attestation_from_re_derivation(..., attempt_id=None)` — records a
  caller/run-supplied attempt verbatim as `verifier_attempt_id` when it is a non-blank string,
  otherwise mints exactly as before (design intent preserved).
* `mandatory_checks_passed` — additionally fails when the verifier names itself among
  `producing_entry_point_ids`, and extends its failure list with `observation_identity_errors(att)`.
* `run_verification(..., attempt_id=None)` — passes the identity through to the producer.

`src/gate3/qc.py`

* NEW `_named_bytes_stream_index(att)` — re-measures `named_inputs[0]` with
  `gate3.container.parse_iso_bmff_timing`; missing input / unmeasurable bytes / non-int stream all
  return a fail-closed error.
* NEW `_consumed_subject_identity_ok(att, record, *, digest, named_stream)` — requires exactly one
  observation for the consumed subject's identity, its `measured_source_digest == digest`, its
  `measured_stream_index == named_stream`, and the record's `stream_index == named_stream`.
* `QCReport.status` — after the digest resolution, blocks if ANY observation in the consumed
  attestation records an identity failure (complete coverage), blocks if the named bytes cannot be
  re-measured, and blocks unless every consumed ref passes both `may_consume_for_pass` (FR-14
  per-item, unchanged) and the new per-subject identity audit. Editorial scope remains `BLOCKED`.

### 6.2 New permanent regression modules (lane-owned)

* `tests/gate3/test_fx04_qc_identity_seam.py` — 14 tests: 9 RED regressions (own-observation
  source/stream/endpoint/tail/digest failures, whole-attestation coverage, named-byte wrong stream,
  mandatory-check ii/iii) + 2 already-blocked interaction locks + 3 honest positive controls
  (single subject, multi subject, mandatory checks). `PYTHONPATH=src python3 -m unittest
  tests.gate3.test_fx04_qc_identity_seam` → `Ran 14 tests … OK`.
* `tests/gate3/test_fx_d1c_attestation_attempt_binding.py` — 9 tests: interface binding, verbatim
  recording, persisted-report recording, manifest agreement, mismatched-attempt attacker case,
  distinct attempts, absent/blank identity never falsy, default-mint positive control, honest
  verdict preserved. `PYTHONPATH=src python3 -m unittest
  tests.gate3.test_fx_d1c_attestation_attempt_binding` → `Ran 9 tests … OK`.

### 6.3 `ROOT_RESERVED_EDIT_REQUEST`s (exact current lines → intended replacement)

All line numbers are against base `ec59280d9699c33c11e449a9d272fa2732f391a3` (this lane has not
touched these files). RR-2 and RR-3 are the two positive controls named in the packet; RR-1 is the
owner-mandated consumer change; RR-4…RR-7 are the other call sites that would otherwise flip to
`BLOCKED` the moment RR-1 lands.

**RR-1 `src/gate3/receipt.py` — enforce the attestation-attempt binding (consumer half).**

Current lines 51-58:

```
# NOT ENFORCED HERE (owner D1(c), "the attestation's verifier_attempt_id must equal the expected
# attempt"): `gate3.verify.build_verifier_attestation_from_re_derivation` mints an independent
# per-attempt identity, so on every honest chain the attestation's `verifier_attempt_id` differs
# from the caller's `expected_verifier_attempt_id` (which the shipped callers pass as the B2/run
# attempt). Requiring equality would flip the closed-FR positive controls
# (tests/gate3/test_receipt.py, tests/gate3/test_fr09_resource_recovery.py) and
# tests/gate3/test_fr07_receipt_claimability.py to blocked. The producer must first record a
# caller-supplied attestation attempt; see the lane memo section 9.
```

Intended replacement:

```
# ENFORCED (owner D1(c)): the attestation's `verifier_attempt_id` must equal the expected run
# attempt. `gate3.verify.build_verifier_attestation_from_re_derivation` now records a
# caller/run-supplied `attempt_id` verbatim, so every honest caller supplies the run manifest's
# `attempt_id`; a producer that minted its own identity instead can no longer be presented as if
# it verified the expected attempt.
```

Current line 59:

```
def verify_verifier_report(report,*,subject_ref,source_content_digest,stream_index=None):
```

Intended replacement:

```
def verify_verifier_report(report,*,subject_ref,source_content_digest,stream_index=None,expected_verifier_attempt_id=None):
```

Current line 69:

```
    if att.get("agreement")!="AGREE" or att.get("independent_of_producer") is not True:errors.append("VERIFIER_DID_NOT_AGREE")
```

Intended: keep that line, then insert immediately AFTER it:

```
    if expected_verifier_attempt_id is None:
        errors.append("VERIFIER_ATTEMPT_ID_UNBOUND")
    elif att.get("verifier_attempt_id")!=expected_verifier_attempt_id:
        errors.append("VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT")
```

Current line 106:

```
    att,ae=verify_verifier_report(report,subject_ref=subject_ref,source_content_digest=measured_sha,stream_index=stream) if isinstance(report,dict) and measured_sha and subject_ref else (None,["VERIFIER_REPORT_INVALID"])
```

Intended replacement:

```
    att,ae=verify_verifier_report(report,subject_ref=subject_ref,source_content_digest=measured_sha,stream_index=stream,expected_verifier_attempt_id=expected_verifier_attempt_id) if isinstance(report,dict) and measured_sha and subject_ref else (None,["VERIFIER_REPORT_INVALID"])
```

Why: FR-07 D1(c). This is deliberately strict equality (no prefix/shape exemption), so a minted
`vatt_…` identity or a different run's identity cannot satisfy it.

**RR-2 `tests/gate3/test_receipt.py:14` — supply the run attempt to the honest producer.**

Current (single line 14, relevant fragment):

```
...(d/'run-manifest.json').write_text(json.dumps({'idempotency_key':'x','failures':[],'tool_runtime_observations':{'modules_executed':1,'tests_passed':1}}));rc=build_receipt(...)
```

and earlier on the same line:

```
run_verification(evidence_dir=str(d),subjects=[r],container_path=c['path']);
```

Intended: (a) write the manifest with the same attempt identity:
`'run-manifest.json').write_text(json.dumps({'idempotency_key':'x','attempt_id':'a','failures':[],...`
(b) call `run_verification(evidence_dir=str(d),subjects=[r],container_path=c['path'],attempt_id='a');`
(its `build_receipt` already passes `expected_verifier_attempt_id='a'`, and
`build_discriminating_report` already uses `verifier_attempt_id='a'`).
Why: makes the persisted manifest `attempt_id`, the attestation `verifier_attempt_id`, the B2 report
identity and `expected_verifier_attempt_id` all the single value `'a'` (canonical binding), so the
honest positive control stays claimable under RR-1.

**RR-3 `tests/gate3/test_fr09_resource_recovery.py:256` — same, for the honest baseline control.**

Current lines 256-258:

```
    run_verification(evidence_dir=str(work), subjects=[refinement], container_path=control["path"])
```

Intended replacement:

```
    run_verification(
        evidence_dir=str(work),
        subjects=[refinement],
        container_path=control["path"],
        attempt_id="a",
    )
```

and current lines 267-270 (inline manifest):

```
    (work / "run-manifest.json").write_text(json.dumps({
        "idempotency_key": "x", "failures": [],
        "tool_runtime_observations": {"modules_executed": 1, "tests_passed": 1},
    }))
```

Intended: add `"attempt_id": "a",` to that dict (its `expected_verifier_attempt_id` is `"a"` at
line 281 and the B2 report uses `verifier_attempt_id="a"` at line 262).
Why: `test_honest_baseline_chain_is_claimable` must remain claimable under RR-1; the identity is the
FR-09/FR-07 run attempt, not a new notion.

**RR-4 `tests/gate3/test_fr07_receipt_claimability.py` — bind the honest chain's producer.**

Current line 167:

```
    run_verification(evidence_dir=str(work), subjects=[refinement], container_path=selected["path"])
```

Intended replacement:

```
    run_verification(
        evidence_dir=str(work),
        subjects=[refinement],
        container_path=selected["path"],
        attempt_id=ATTEMPT_ID,
    )
```

and current line 178 (inside the persisted manifest written at lines 173-181):
`"attempt_id": "fr07-run-attempt",` → `"attempt_id": ATTEMPT_ID,`
Why: this module's honest chain passes `expected_verifier_attempt_id=ATTEMPT_ID` (line 229) and its
B2 report uses `verifier_attempt_id=ATTEMPT_ID`; `"fr07-run-attempt"` is referenced nowhere else in
the module (verified by grep). The point of the change is that the manifest attempt and the expected
attempt become the same canonical identity; the module's own attack cases
(`expected_verifier_attempt_id=None` at :334 and `"other-attempt"` at :397) are unaffected and stay
blocked.

**RR-5 `tests/gate3/test_fx_fr07_manifest_completeness.py` — bind the honest chain's producer.**

Current line 145:

```
    run_verification(evidence_dir=str(work), subjects=[refinement], container_path=selected["path"])
```

Intended replacement: add `attempt_id=ATTEMPT_ID` (kwarg), i.e.

```
    run_verification(
        evidence_dir=str(work),
        subjects=[refinement],
        container_path=selected["path"],
        attempt_id=ATTEMPT_ID,
    )
```

and current lines 160-165 (`honest_manifest`): add `"attempt_id": ATTEMPT_ID,` to the dict.
Why: the module's `base` already passes `expected_verifier_attempt_id=ATTEMPT_ID` (line 180) and its
B2 report uses `verifier_attempt_id=ATTEMPT_ID`; the honest entry-point and claimability controls
must stay claimable under RR-1.

**RR-6 `tests/gate3/test_fx01_receipt_binding.py` — bind the honest chain and retire the divergence
observation.**

Current line 133:

```
    run_verification(evidence_dir=str(work), subjects=[refinement], container_path=selected["path"])
```

Intended replacement: add `attempt_id=ATTEMPT_ID` as a kwarg (same shape as RR-5). Its inline
manifest at lines 147-154 has no `attempt_id`; add `"attempt_id": ATTEMPT_ID,` there too.

Current lines 330-350:

```
    def test_attestation_naming_an_unrelated_verifier_attempt_is_recorded(self):
        """Evidence, not a gate: the honest verifier attempt is independent of the run attempt.
        ...
        It asserts only what is observable today, so it does not encode the gated behaviour.
        """
        with scratch_dir("fx01-attempt-identity") as d:
            chain = _honest_chain(d)
            attestation_attempt = chain["report"]["attestation"]["verifier_attempt_id"]
            self.assertIsInstance(attestation_attempt, str)
            self.assertTrue(attestation_attempt)
            self.assertNotEqual(
                attestation_attempt,
                chain["base"]["expected_verifier_attempt_id"],
                "producer behaviour changed: the attestation attempt is now bound to the run "
                "attempt, so the owner's D1(c) clause becomes enforceable in build_receipt",
            )
```

Intended replacement (the divergence is gone; the honest chain now binds, so the observation is
inverted into a binding assertion):

```
    def test_attestation_attempt_is_bound_to_the_run_attempt(self):
        """D1(c) closed: the honest attestation records the run attempt, not a minted identity."""
        with scratch_dir("fx01-attempt-identity") as d:
            chain = _honest_chain(d)
            attestation_attempt = chain["report"]["attestation"]["verifier_attempt_id"]
            self.assertEqual(
                attestation_attempt,
                chain["base"]["expected_verifier_attempt_id"],
                "the producer must record the caller/run-supplied attempt identity verbatim",
            )
```

Why: this root-owned test exists only to document the pre-fix divergence; once RR-1+RR-6 land, the
assertion would be false-by-construction. The replacement is the same test inverted to the correct
binding, not a deletion or a weakening (the module's attack cases are untouched).

**RR-7 `scripts/make-gate3-receipt.py:22` — the shipped entry point must bind the same identity.**

Current fragment (line 22, one long line):

```
...run_verification(evidence_dir=str(e),subjects=[r],container_path=c['path']);v=generate_fixture('vfr_nonuniform',media,out_name='vfr.mp4');build_discriminating_report(control_path=c['path'],fixture_path=v['path'],verifier_attempt_id='receipt-attempt',out_dir=str(e));rc=build_receipt(...expected_verifier_attempt_id='receipt-attempt'...)
```

Intended replacement of just the call:

```
run_verification(evidence_dir=str(e),subjects=[r],container_path=c['path'],attempt_id='receipt-attempt')
```

Why: FR-07's required result is that the *shipped* path consumes the exact persisted
candidate/attempt; without this the entry point would block under RR-1, breaking
`test_fx_fr07_manifest_completeness.TestShippedEntryPointBindsManifest` and the production-shaped
FR-07 path. `receipt-attempt` is already the identity its B2 report and its
`expected_verifier_attempt_id` use; a follow-up may prefer the persisted manifest's `attempt_id`,
which is a root contract decision (see §9 residual 3).

### 6.4 Acceptance command evidence (serial)

* `PYTHONPATH=src python3 -m unittest tests.gate3.test_fx04_qc_identity_seam
  tests.gate3.test_fx_d1c_attestation_attempt_binding tests.gate3.test_fr14_technical_qc_coverage
  tests.gate3.test_fr06_verifier_attestation tests.gate3.test_qc tests.gate3.test_receipt
  tests.gate3.test_fr09_resource_recovery tests.gate3.test_fr15_full_chain`
  → `Ran 83 tests in 1.050s` / `OK` (exit 0).
* `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`
  → `Ran 433 tests in 2.318s` / `OK (skipped=1)` (base was 410; +14 +9 lane tests).
* `bash scripts/run-gate3-suite.sh` → exit 0, `modules_executed 60 / 60`, `failures []`
  (see §9 residual 1 for one pre-existing flaky failure observed on a first attempt).
* `python3 docs/agent-runs/.../root/checks/gate3_static_checks.py --repo . --base
  f6b4df2638273bcf10140551573fd90b5110b0b9 --check properties,scope,blob,verify,suite`
  → `OVERALL: PASS` (`properties` PASS, `scope` PASS, `blob` MATCH
  `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, `verify` exit 0 / agreement AGREE / 4 checks PASS,
  `suite` unit exit 0 `Ran 433 tests … OK` + runner exit 0).

## 7. Owned paths actually changed

* `src/gate3/qc.py`
* `src/gate3/verify.py`
* `tests/gate3/test_fx04_qc_identity_seam.py` (new)
* `tests/gate3/test_fx_d1c_attestation_attempt_binding.py` (new)
* `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R5-fx4-qc-d1c.md` (this memo)

No other path was written. `src/gate3/evidence.py`, `src/gate3/receipt.py`, the eleven existing
`tests/gate3/test_*.py` modules and `scripts/**` were read only. `docs/gate3/**` present in the
worktree is the authoritative runner's own untracked byproduct (deliberately not committed).

## 8. Candidate-B mapping

Not in scope for this lane; no Candidate-B code was read, adapted or introduced. The two new test
modules are A-authored authority regressions (TEST_ONLY-equivalent, but they are the primary RED, not
supplementary). No `src/gate3_challenger_b/**` path appears.

## 9. Risks / NOT_OBSERVED

1. **Pre-existing flaky `test_fr09_resource_recovery` (NOT caused by this lane).** On the first
   runner invocation the suite failed with
   `RuntimeError: lease held: stale-lock recovery lost the race`
   (`src/gate3/lease.py:121`) in `TestFr09ResourceConsistency.setUp`; 1 of 5 isolated runs also failed.
   Reproduced on the **pristine** base tree (`git archive ec59280` → `/tmp/r5-base`, untouched):
   1 failure in 5 runs. `lease.py` is not in this lane's writable set; not fixed here. Subsequent
   serial runs (10× isolated, then the runner) were green. Root/lane owning `lease.py` should treat
   this as an FR-09 residual (`_persist_released_record` deliberately leaves a released lock at the
   global `/tmp/gate3-heavy-lease.lock` after a takeover, and `tearDownModule` deletes foreign live
   locks; a subsequent acquisition can observe that leftover).
2. **Named-byte re-measurement cost.** `qc.py` re-parses `named_inputs[0]` on each `status`
   evaluation. Synthetic fixtures make this negligible (full suite 2.3 s); a large real container
   would make `status` heavier. This is the price of not trusting the attestation's own stream claim.
3. **`expected_verifier_attempt_id` is still a caller scalar.** RR-1 binds it to the attestation,
   not to the persisted run manifest. A follow-up could require
   `expected_verifier_attempt_id == manifest["attempt_id"]` inside `build_receipt`; that is a
   root-owned contract decision because `test_fr07_receipt_claimability`'s manifest attempt
   (`fr07-run-attempt`) and the `scripts/make-gate3-receipt.py` literal (`receipt-attempt`) would
   also need to move to the manifest value. Recorded as a residual, not silently widened.
4. **NOT_OBSERVED:** real-media execution, provider/model calls, protected media, production
   promotion, real editorial authority — none were exercised or claimed.
5. **NOT_OBSERVED:** whether any *other* consumer outside `qc.py` reads
   `evidence.may_consume_for_pass` in a way that still trusts the attestation's self-declared stream;
   repo-wide grep shows `qc.py:42` is the only production caller (tests call the predicate directly),
   but `evidence.py` itself is owned elsewhere and was not changed.

## 10. Handoff

- Status: COMPLETE (GREEN with RED evidence); lane claim is not acceptance.
- Verdict: FX-4 CLOSED at the QC consumption seam (+ verifier self-check); FR-07 D1(c) producer half
  CLOSED and testable; consumer half delivered as `ROOT_RESERVED_EDIT_REQUEST` RR-1 with RR-2…RR-7
  required for the honest chains to stay claimable.
- Base SHA: `ec59280d9699c33c11e449a9d272fa2732f391a3` (advance from `e14ec17` was fast-forward only).
- Head SHA / memo commit: recorded in the root handoff message after `git commit`
  (`git -C <worktree> rev-parse HEAD`).
- Focused evidence: 83 tests OK; discover 433 tests OK; runner exit 0 (60/60); static checks
  properties/scope/blob/verify/suite all PASS; probe4 honest `PASS` preserved and every exploit
  `BLOCKED`.
- Blockers: none for this lane's scope. Residuals: §9.1 (pre-existing `lease.py` flake, other
  owner), §9.3 (manifest↔expected attempt cross-binding, root decision).
- Recommended next action: root applies RR-1…RR-7 in one pass (RR-1 after any other `receipt.py`
  writer has landed), then re-runs the focused set + full suite + runner + static checks, and routes
  the `lease.py` flake to the FR-09 owner.
