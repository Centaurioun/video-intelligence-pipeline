# Lane R07-fr07-receipt-claimability

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `R07-fr07-receipt-claimability` |
| Kind | RED (tests only; no production code, no schema, no script) |
| FR scope | FR-07 (BLOCKER) — exact receipt candidate/run/suite/evidence binding |
| Exact base SHA | `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` |
| Branch | `red/R07-fr07-receipt-claimability` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R07-fr07-receipt-claimability` |
| Parent agent | `session-aaf916cd-3124-43f9-801f-f6ee3c6ea4b2` |
| Head SHA | `0d2d187657993fd663dfa94d602fe8848932814e` (the RED-module commit; verified by `git rev-parse` after that commit). The memo commit that carries this line is the lane head; its SHA is reported in the chat handoff and in the main-agent-owned ledger, because a commit cannot embed its own SHA. |

Verified at entry: `git rev-parse HEAD` = base SHA; `git status --porcelain` empty; branch correct.
No nested delegation, no network. Scratch probes ran only under `/tmp`; no scratch file was written
into the repository (`git status --porcelain` shows only the two owned paths).

## 2. Scope and question answered

Author the immediately-authorable FR-07 RED cases proving the receipt does not bind claimability to an
exact selected candidate / run manifest / attributable evidence, on this lane's base SHA, and record
the dependency-blocked remainder rather than asserting a failure the base cannot express. I did **not**
author the six `BLOCKED_ON` cases as failing tests (§9), did **not** edit
`src/gate3/receipt.py` or any other production/schema/script file, did **not** edit any root-reserved
existing test (in particular `tests/gate3/test_m3_discriminating_vfr.py`, whose exact wrong-byte
regression stays normative and untouched), and did **not** introduce any `gate3_challenger_b` path.

## 3. Authority read

| File | Sections read |
| --- | --- |
| `docs/agent-runs/.../CHILD_LANE_CONTRACT.md` | all (§2 absolute rules, §3 environment, §4 RED requirements, §6 memo format) |
| `docs/agent-runs/.../lanes/L07-receipt-claimability.md` | all (§4 observed matrix, §5 gap analysis, §6 RED designs R1–R15, §7 collision list, §8 Candidate-B, §9 risks) |
| `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` | §4 FR-06…FR-15, §5 Candidate-B adoption matrix, §6 dependency constraints, §7 orchestration |
| `docs/agent-runs/.../root/R-02-cross-fr-rulings.md` | R-02.a (build_receipt joint ownership), R-02.e/f (Candidate-B harvest; schema ownership), R-02.h.4 (RED + control pattern) |
| `docs/agent-runs/.../root/R-03-fr10-sequencing-correction.md` | R-03.1–R-03.5 (FR-10 FRONT restores frozen Appendix A including A.12 `resource_evidence_ref`, `declared_determinism_scope`, `NOT_OBSERVED`; FR-10 TAIL hands the reconciled SHA to FR-07 closure) |
| `AGENTS.md`, `tests/gate3/AGENTS.md`, `src/gate3/AGENTS.md` | repository + subtree discipline |

Binding acceptance, verbatim (`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:90-94`, base SHA
`1ef3d1c81d42cb9a1600b5b77bac6c758be12331`):

> ### FR-07 — Exact receipt candidate/run/suite/evidence binding
> **Severity:** BLOCKER
> **Affected:** `receipt.py`, `scripts/make-gate3-receipt.py`, receipt tests.
> **Required result:** receipt consumes exact persisted run manifest for exact selected candidate/attempt and derives completeness/success from attributable evidence.
> **Acceptance:** wrong SHA, fake pass count, missing/mismatched manifest, absent measurement path, exact B2 wrong-byte attack, tampered strings/digests all block claimability.

Contract §6 binding line (`:166`): "FR-06/08/09/10/14/15 precede final FR-07 claimability closure."

Contract §5 Candidate-B rows (`:151-156`), verbatim:

> | B2 implementation as parallel authority | REJECT | do not introduce a second canonical B2 authority path |
> | B2 adversarial matrix | TEST_ONLY | supplement A's stronger normative historical regression |
> | receipt digest/subject/observation/stream checks | ADAPT | place behind full attestation and exact run/candidate binding |

Root ruling R-02.a (`R-02-cross-fr-rulings.md:32-34`): "`src/gate3/receipt.py` remains FR-07-owned
overall. FR-09 may propose its resource-consistency hunk, but the root performs the edit as part of
FR-09 integration or FR-07 integration". `build_receipt` is therefore jointly owned by
FR-06/07/08/09/15 and this lane asserts only on its outcome fields.

## 4. Observed facts

All commands run as `cd <worktree> && PYTHONPATH=src python3 …` (Python 3.14.7, darwin/arm64),
`GATE3_ARTIFACT_ROOT` unset. Base file facts re-verified this lane:

1. `src/gate3/receipt.py:30` `build_receipt` still takes **no** run-manifest parameter; its signature
   is `candidate_sha, suite_command, passed, verifier_report_path, container_measurement_path,
   resource_evidence_path, subject_ref, discriminating_report_path, expected_verifier_attempt_id,
   control_container_path, fixture_container_path, out_dir, gate0_suite_executed` (`:30`).
2. `src/gate3/receipt.py:38` gates are `NO_VERIFIER_REPORT`, `NO_CONTAINER_MEASUREMENT`,
   `NO_RESOURCE_EVIDENCE`, `RESOURCE_FAILURE`, `NO_TESTS_PASSED` (`passed>0`), `VERIFIER_REPORT_INVALID`,
   `NO_DISCRIMINATING_VFR`; `:43` echoes `candidate_sha`/`suite_command`/`passed` verbatim and never
   compares them to a persisted identity.
3. `src/gate3/receipt.py:32-33` compares the attestation's `named_input_digest` to the **persisted
   measurement file's** `source_bytes_sha256`, never re-deriving the container bytes inside
   `build_receipt`.
4. `src/gate3/runmanifest.py:4` can persist `<out_dir>/run-manifest.json`;
   `schemas/gate3/run_manifest.json` already declares `resource_evidence_ref`,
   `declared_determinism_scope` and `NOT_OBSERVED` (consistent with R-03's Appendix-A reading), but
   **no** receipts path loads it (`grep -rn "run-manifest\|run_manifest" src scripts tests` finds no
   consumer).
5. `scripts/make-gate3-receipt.py:14` defaults `--candidate-sha` to `'UNBOUND'` and `--passed` to `0`;
   `:16-17` only checks `lease-evidence.json` existence, never a run manifest. There is no
   `schemas/gate3/receipt.json`.

Throwaway probe (never committed, `/tmp/r07probe/probe.py`, same honest chain recipe as
`tests/gate3/test_receipt.py:12-14`), exact output:

```
chain build seconds 0.016
0 HONEST: claimable=True blocked=None errors=[]
1 wrong-sha: claimable=True blocked=None errors=[]
2 unbound-sha: claimable=True blocked=None errors=[]
3 fake-pass: claimable=True blocked=None errors=[]
4 absent-measurement: claimable=False blocked=NO_CONTAINER_MEASUREMENT errors=['CONTAINER_MEASUREMENT_FILE_ABSENT', 'VERIFIER_REPORT_INVALID']
5 one-sided-digest-tamper: claimable=False blocked=VERIFIER_REPORT_INVALID errors=['NAMED_INPUT_DIGEST_MISMATCH']
6 b2-attempt-unbound: claimable=True blocked=None errors=[]
6b b2-attempt-mismatch: claimable=False blocked=NO_DISCRIMINATING_VFR errors=['WRONG_RUN_ATTEMPT']
7 inconsistent-resource: claimable=True blocked=None errors=[]
8 b2-control-not-selected-candidate: claimable=True blocked=None errors=[]
```

(L07's matrix is reproduced exactly; row 8 is this lane's new **binding** probe, distinct from L07's
already-closed row 8 classification attack.)

Focused RED run, exact command and tail:

```
cd <worktree> && PYTHONPATH=src python3 -m unittest tests.gate3.test_fr07_receipt_claimability -v
Ran 11 tests in 0.167s
FAILED (failures=7)
```

Full suite, exact command and tail:

```
cd <worktree> && PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 90 tests in 0.238s
FAILED (failures=7, skipped=1)
```

`grep -E '^(FAIL|ERROR): '` over that run lists **only** the seven new FR-07 cases; no pre-existing
module failed and no pre-existing test was edited. The 1 skip is the pre-existing
`test_suite_budget.py:8` conditional skip. Repeated twice: identical `FAILED (failures=7)`.

## 5. Analysis

Numbered status on this base SHA. OBSERVED = command/file evidence above; INFER = labelled.

1. **OBSERVED — wrong selected candidate SHA is not bound.** `build_receipt(candidate_sha='0'*40, …)`
   over an otherwise honest chain returns `m3_would_be_claimable=True`, `m3_blocked_by=None`,
   `evidence_errors=[]`. `candidate_sha` is never compared to a persisted identity (`receipt.py:43`).
2. **OBSERVED — `'UNBOUND'` is not bound, end-to-end through the production entry point.** In-process
   `scripts/make-gate3-receipt.py` with `--candidate-sha UNBOUND --passed 1` exits `0` and prints
   `{'m3_would_be_claimable': True, 'm3_blocked_by': None, 'evidence_errors': []}`, consuming no run
   manifest and no suite execution. This is FR-07's live false-GREEN path.
3. **OBSERVED — the pass count is caller-scalar authority.** `passed=10**6` with zero executed tests
   and no attributable suite record returns claimable `True` with `errors=[]`; the only suite rule is
   `passed>0` (`receipt.py:38`). No `modules_executed`/`modules_expected`/`failures`/suite-output
   digest is consumed even though `scripts/run-gate3-suite.sh:36` computes them.
4. **OBSERVED — B2 evidence is not bound to the selected candidate.** A fully self-consistent B2 report
   built over a *different* control container (`cfr_30000_1001`) than the selected candidate
   (`cfr_4s_shape`) still yields claimable `True`: `build_receipt` never cross-checks the
   discriminating report's `control_source_sha256` against the persisted container measurement's
   `source_bytes_sha256`. `verify_discriminating_report` re-measures the *named* bytes but has no
   knowledge of the selected candidate (`src/gate3/discriminating.py:32-51`).
5. **OBSERVED — the B2 attempt binding can be omitted.** `expected_verifier_attempt_id=None` is the
   documented "do not check" value (`discriminating.py:50` guards on `is not None`), so a claimable
   receipt is produced with the attempt identity unbound. When an attempt id *is* supplied and
   mismatches, the layer is already fail-closed (`WRONG_RUN_ATTEMPT`), which isolates the gap to the
   omission.
6. **OBSERVED — resource evidence is trusted, not recomputed.** A record with
   `observed_wall_clock_seconds=9999.0`, `observed_peak_disk_mib=9999.0`,
   `observed_max_heavy_children=7` against its own recorded ceilings
   (`300`/`256`/`1`) and `resource_failure: null` returns claimable `True`; the gate at
   `receipt.py:38` only asks whether `resource_failure` is `None`. This is FR-09's clause
   (R-02.a assigns the `receipt.py` resource hunk to FR-09/root integration).
7. **OBSERVED — already fail-closed at base:** absent measurement path
   (`NO_CONTAINER_MEASUREMENT` + `CONTAINER_MEASUREMENT_FILE_ABSENT`), one-sided measurement digest
   tamper (`VERIFIER_REPORT_INVALID` + `NAMED_INPUT_DIGEST_MISMATCH`), B2 attempt mismatch
   (`NO_DISCRIMINATING_VFR` + `WRONG_RUN_ATTEMPT`), and the exact B2 wrong-byte *classification*
   attack (root-reserved `tests/gate3/test_m3_discriminating_vfr.py:37-62`). The first three are
   locked by this lane as regression guards (`ALREADY_PASSES`, §6); the classification attack was
   deliberately not re-authored.
8. **INFER — the self-consistent measurement+attestation forgery (L07 probe 6) remains open** but its
   closure rule is FR-06's re-derivation contract, so it is recorded as `BLOCKED_ON(FR-06)` in §9
   rather than authored here.
9. **INTERFACE_ASSUMED.** Because `build_receipt` is jointly owned, this lane asserts only on outcome
   fields (`m3_would_be_claimable`, `m3_blocked_by`, `evidence_errors`) and assumes:
   (a) an unclaimable receipt **reports the attacked binding axis** — blocking for an unrelated reason
   is not accepted; (b) `candidate_sha` is bound to the exact persisted run manifest for the selected
   candidate/attempt, so an absent manifest or a non-matching SHA blocks (`CANDIDATE_SHA_UNBOUND` is
   additionally checkable as a caller scalar today); (c) suite completeness/success is derived from a
   persisted attributable suite record, never from the `passed` int; (d) the B2 control container bytes
   must equal the selected candidate's persisted measured bytes
   (`DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE`); (e) the B2 report must carry an exact
   attempt binding (`B2_EVIDENCE_ATTEMPT_UNBOUND` when omitted); (f) resource consistency is recomputed
   against the record's own ceilings (`RESOURCE_EVIDENCE_SELF_INCONSISTENT`/`RESOURCE_FAILURE`).
   Per-case expected-name tuples (canonical name first, plus admissible synonyms for the same clause)
   are declared at the top of the RED module so no single spelling is forced while the axis must still
   be reported.
10. **Gate ordering is assumed for nothing.** Every assertion reads the union of `m3_blocked_by` and
    `evidence_errors`, so a GREEN owner may order the new manifest gate before or after the axis check
    as long as the axis error is still accumulated (the existing accumulator pattern at
    `receipt.py:37`).
11. **INFER (not asserted) — the honest positive control is `BLOCKED_ON(FR-08)`.** A claimable honest
    receipt requires an exact persisted run manifest whose identity matches
    `SELECTED_CANDIDATE_SHA`; no such producer/interface exists at this base SHA, so this module
    carries no "honest chain is claimable" test (it would encode pre-closure behaviour). Non-vacuity
    is instead established by the probe's honest baseline row (`claimable=True blocked=None errors=[]`)
    recorded in §4: each attack axis is provably the only difference that flips the disposition.

## 6. Deliverable detail — RED designs and observed failures

New module: `tests/gate3/test_fr07_receipt_claimability.py` (11 tests: 7 RED, 4 `ALREADY_PASSES`).
Shared helper `_build_honest_chain` reproduces the honest persisted chain of
`tests/gate3/test_receipt.py:12-14` (root-reserved, unedited) plus the attack fixtures, so the only
difference between baseline and attack is the attacked axis. `SELECTED_CANDIDATE_SHA` is the real
reachable base commit `1ef3d1c8…`; the wrong SHA is the git null oid `'0'*40`.

| ID | Test | Attack input | Assertion | Status at base |
| --- | --- | --- | --- | --- |
| R07-1 | `test_wrong_selected_candidate_sha_blocks_claimability` | `candidate_sha='0'*40` | `m3_would_be_claimable is False` and one of `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA`/`CANDIDATE_SHA_NOT_BOUND`/`RUN_MANIFEST_FILE_ABSENT`/`NO_RUN_MANIFEST`/`RUN_MANIFEST_REQUIRED` ∈ outcome vocabulary | **RED** |
| R07-2 | `test_unbound_sentinel_candidate_sha_blocks_claimability` | `candidate_sha='UNBOUND'` | `False` and one of `CANDIDATE_SHA_UNBOUND`/`CANDIDATE_SHA_NOT_BOUND` ∈ vocabulary | **RED** |
| R07-3 | `test_production_shaped_entry_point_unbound_sha_blocks_claimability` | in-process `scripts/make-gate3-receipt.py --candidate-sha UNBOUND --passed 1` in a temp cwd with `src` symlinked | `main()` exit ≠ 0, printed `m3_would_be_claimable is False`, unbound-SHA axis reported | **RED** |
| R07-4 | `test_fake_pass_count_without_attributable_suite_evidence_blocks_claimability` | `passed=10**6`, no suite/manifest evidence | `False` and one of `SUITE_COMPLETENESS_NOT_DERIVED`/`SUITE_EVIDENCE_ABSENT`/`SUITE_COMPLETENESS_UNATTRIBUTABLE`/`RUN_MANIFEST_FILE_ABSENT`/`NO_RUN_MANIFEST` ∈ vocabulary | **RED** |
| R07-5 | `test_b2_evidence_not_bound_to_selected_candidate_blocks_claimability` | self-consistent B2 pair over `cfr_30000_1001` control while the persisted measurement is the `cfr_4s_shape` selected candidate | `False` and one of `DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE`/`DISCRIMINATING_EVIDENCE_NOT_BOUND_TO_SELECTED_CANDIDATE`/`DISCRIMINATING_CONTROL_NOT_SELECTED_CANDIDATE`/`B2_CONTROL_NOT_SELECTED_CANDIDATE` ∈ vocabulary | **RED** |
| R07-6 | `test_b2_attempt_binding_omitted_blocks_claimability` | `expected_verifier_attempt_id=None` | `False` and one of `B2_EVIDENCE_ATTEMPT_UNBOUND`/`DISCRIMINATING_ATTEMPT_UNBOUND`/`B2_ATTEMPT_NOT_BOUND`/`DISCRIMINATING_ATTEMPT_NOT_BOUND` ∈ vocabulary | **RED** |
| R07-7 | `test_self_inconsistent_resource_evidence_blocks_claimability` | `wall=9999.0, disk=9999.0, children=7, resource_failure=null` (ceilings 300/256/1 recorded in the same record) | `False` and one of `RESOURCE_EVIDENCE_SELF_INCONSISTENT`/`RESOURCE_FAILURE`/`RESOURCE_CONSISTENCY_VIOLATION`/`RESOURCE_CEILING_EXCEEDED` ∈ vocabulary | **RED** |
| R07-8 | `test_absent_measurement_path_blocks_claimability` | `container_measurement_path=<absent>` | `False` and `CONTAINER_MEASUREMENT_FILE_ABSENT`/`NO_CONTAINER_MEASUREMENT` | `ALREADY_PASSES` (regression lock) |
| R07-9 | `test_one_sided_persisted_digest_tamper_blocks_claimability` | measurement-file `source_bytes_sha256='f'*64` only | `False` and `NAMED_INPUT_DIGEST_MISMATCH`/`VERIFIER_REPORT_INVALID` | `ALREADY_PASSES` (regression lock) |
| R07-10 | `test_b2_attempt_mismatch_blocks_claimability` | `expected_verifier_attempt_id='other-attempt'` | `False` and `WRONG_RUN_ATTEMPT`/`NO_DISCRIMINATING_VFR` | `ALREADY_PASSES` (isolates R07-6's gap) |
| R07-11 | `test_no_parallel_candidate_b_receipt_authority` | static scan of `src/**`+`scripts/**` plus forbidden-namespace existence | no `gate3_challenger_b` path; module-level `build_receipt`/`bind_receipt_evidence` owners == exactly `src/gate3/receipt.py:build_receipt` | `ALREADY_PASSES` (contract §5 REJECT row, structural guard) |

Observed pre-fix failure text, verbatim (from the focused run in §4):

```
AssertionError: True is not false : wrong selected candidate SHA (git null oid): receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : candidate_sha='UNBOUND' sentinel: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: 0 == 0 : make-gate3-receipt.py must exit non-zero for candidate_sha='UNBOUND'; outcome={'m3_would_be_claimable': True, 'm3_blocked_by': None, 'evidence_errors': []}
AssertionError: True is not false : caller pass count 10**6 with no attributable suite evidence: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : B2 evidence over a control container that is not the selected candidate: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : B2 attempt binding omitted (expected_verifier_attempt_id=None): receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: True is not false : resource evidence breaching every ceiling while declaring resource_failure=null: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
```

Every RED failure is the intended authority-derived reason (claimable `True` with no binding error /
exit `0`), not an import error, typo, or missing helper. Each RED case fails on its **primary**
assertion, so the axis-name assertion is exercised only after GREEN; no case fails for a spelling
mismatch. Nothing was skipped, weakened, or xfailed.

## 7. Owned paths actually changed

- `tests/gate3/test_fr07_receipt_claimability.py` (new, 11 tests) — commit
  `0d2d187657993fd663dfa94d602fe8848932814e`.
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R07-fr07-receipt-claimability.md`
  (this memo).

Exactly the two assigned writable paths; no other path was created, modified, or deleted.

## 8. Candidate-B mapping

- **ADAPT — `receipt digest/subject/observation/stream checks` (contract §5).** This lane ports no B
  code. R07-5/R07-6 pin the *binding* precondition B's `bind_receipt_evidence` checks lack: the digest
  equality in `src/gate3/receipt.py:24/26-28` is only meaningful once the compared bytes and the
  attempt belong to the **selected candidate/run**. B's permissive `_named_input_digests` shape parser
  and its report-level independence channel are not adopted (independence stays attestation-bound in
  `src/gate3/evidence.py:13`, per the REJECT row).
- **REJECT — `B2 implementation as parallel authority` (contract §5).** R07-11 is the executable form
  of this row: the forbidden `src/gate3_challenger_b/**` / `tests/gate3_challenger_b/**` namespaces
  must not exist and `build_receipt`/`bind_receipt_evidence` must have exactly one owner,
  `src/gate3/receipt.py`. B's `build_receipt`-shaped parallel authority does not appear at this base
  SHA and may not appear.
- **TEST_ONLY — `B2 adversarial matrix` (contract §5).** Not used: L07 §8 already classified B's
  matrix as supplementary, and the normative wrong-byte regression stays
  `tests/gate3/test_m3_discriminating_vfr.py:37-62` (root-reserved, unedited, not re-authored).

## 9. Risks / NOT_OBSERVED

**Dependency-blocked cases — NOT authored as failing tests** (a later FR-07 closure pass adds them
once their interfaces exist). Each entry is `BLOCKED_ON(<FR>)` with the exact intended assertion:

1. `BLOCKED_ON(FR-08/FR-10)` — missing run manifest. Intended: `build_receipt(…, run_manifest_path=<absent>)`
   ⇒ `m3_would_be_claimable is False` and `RUN_MANIFEST_FILE_ABSENT` ∈ vocabulary. Cannot be expressed
   today: the parameter does not exist, so the call raises `TypeError` (an interface absence, not the
   intended authority-derived failure).
2. `BLOCKED_ON(FR-08/FR-10)` — manifest bound to another candidate/attempt. Intended:
   `run_manifest_path` with `run_id`/`attempt_id`/`output_artifact_digests` for a different candidate
   ⇒ `False` and `RUN_MANIFEST_CANDIDATE_MISMATCH` (resp. `RUN_MANIFEST_ATTEMPT_MISMATCH`) ∈ vocabulary.
3. `BLOCKED_ON(FR-08)` — B2 digests absent from the consumed manifest inventory. Intended: honest B2
   control/fixture bytes that verify locally but are not in the manifest's load-bearing digest
   inventory for the exact `run_id`/`attempt_id` ⇒ `False` and
   `DISCRIMINATING_DIGEST_NOT_IN_RUN_MANIFEST` ∈ vocabulary. This is the manifest half of R07-5.
4. `BLOCKED_ON(FR-08)` — tampered manifest after persistence. Intended: mutate a load-bearing manifest
   field, then `False` and `RUN_MANIFEST_DIGEST_MISMATCH` ∈ vocabulary (digest recompute).
5. `BLOCKED_ON(FR-06)` — self-consistent measurement + attestation forgery (L07 probe 6: both files
   tampered so `named_input_digest` agrees with the tampered measurement). Intended: `False` and
   `MEASUREMENT_NOT_RE_DERIVED_FROM_NAMED_BYTES` ∈ vocabulary, i.e. the receipt re-derives the digest
   from the named container bytes instead of trusting the persisted measurement file
   (`receipt.py:32-33`). Not authorable until FR-06 freezes the attestation/self-check shape.
6. `BLOCKED_ON(FR-14/FR-15)` — technical-QC and render/round-trip evidence coverage. Intended: an
   otherwise honest chain without QC/round-trip evidence refs ⇒ `False` and
   `TECHNICAL_QC_EVIDENCE_ABSENT` (resp. `ROUNDTRIP_EVIDENCE_ABSENT`) ∈ vocabulary. No such
   inputs/fields exist on `build_receipt` today.
7. `BLOCKED_ON(FR-10)` — receipt schema conformance. Intended: the serialized receipt validates
   against a restored normative `schemas/gate3/receipt.json` carrying the exact run/candidate/attempt
   identity fields. There is no receipt schema at this base SHA (FR-10 FRONT restores Appendix A.1–A.12;
   the receipt schema is FR-10 TAIL/FR-15 territory), so no assertion can be expressed.
8. `BLOCKED_ON(FR-08)` — honest positive control. Intended: an honest chain **with** a consumed exact
   run manifest for `SELECTED_CANDIDATE_SHA` ⇒ `m3_would_be_claimable is True` and
   `evidence_errors == []`. Deliberately absent from the module: post-closure a manifest-less honest
   chain must be unclaimable, so writing it now would encode pre-closure behaviour. Non-vacuity of the
   seven RED cases rests on the §4 probe baseline (honest chain: claimable `True`, `errors=[]`).

Other risks / unknowns:

- **NOT_OBSERVED:** FR-08's manifest interface shape (`run_manifest_path` vs manifest object), FR-06's
  final attestation field set, FR-10's restored receipt schema, and FR-09's chosen resource-consistency
  error name are undecided at this base SHA; the synonym tuples in §5.9/§6 are the tolerance for that.
- **NOT_OBSERVED:** no durable `docs/gate3/` receipt or manifest artifact exists in this worktree, so no
  historical runtime receipt could be re-verified; all evidence is static plus `/tmp` synthetic runs.
- **Risk — cross-FR closure:** R07-7's authoritative rule belongs to FR-09 (R-02.a assigns the
  `receipt.py` resource hunk to FR-09/root), so FR-09 integration must satisfy R07-7; FR-07 alone
  cannot close it.
- **Risk — weak adjacent guard:** `tests/gate3/test_receipt.py:15-16` `test_no_boolean_authority`
  passes for any unknown keyword and carries no FR-07 load; it must not be cited as a closed authority
  path. This lane deliberately did not touch it.
- **Not weakened:** no test was skipped, deleted, loosened, or xfailed; no production/schema/script
  file was modified; no scratch file remains in the repository; no `gate3_challenger_b` path exists.

## 10. Handoff

- **Status:** RED authored and observed failing on the exact base SHA; memo committed on the lane
  branch.
- **RED command:** `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr07_receipt_claimability -v`
  → `Ran 11 tests … FAILED (failures=7)`.
- **RED proven failing (7):** wrong candidate SHA, `UNBOUND` sentinel, production-shaped
  `make-gate3-receipt.py --candidate-sha UNBOUND --passed 1`, fake pass count, B2 evidence not bound to
  the selected candidate, B2 attempt binding omitted, self-inconsistent resource evidence.
- **`ALREADY_PASSES` (4, regression locks):** absent measurement path, one-sided digest tamper, B2
  attempt mismatch, no-parallel-Candidate-B-authority structural guard.
- **Suite:** `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` →
  `Ran 90 tests … FAILED (failures=7, skipped=1)`; the only failures are the seven new FR-07 cases, so
  no pre-existing module is affected.
- **Verdict:** FR-07 confirmed `STATIC_REPAIR_REQUIRED`; the wrong-SHA / `UNBOUND` / fake-pass-count
  false-GREEN path is live end-to-end through `scripts/make-gate3-receipt.py`, and B2/attempt/resource
  binding gaps are now RED-pinned.
- **Blockers to FR-07 closure:** FR-06 (attestation re-derivation), FR-08 (manifest identity + digest
  inventory), FR-09 (resource consistency recompute), FR-10 (restored schema set incl. receipt schema),
  FR-14/FR-15 (technical-QC and round-trip evidence refs).
- **Recommended next action:** integrate this module into the FR-07 closure lane; have the GREEN owner
  implement the §5.9 assumed interface (manifest-consuming receipt + axis-attributable errors); add the
  §9 blocked cases when FR-06/08/09/10/14/15 land.
