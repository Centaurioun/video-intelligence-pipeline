# Lane R6-fx1-residual

## 1. Lane identity

- Run id: `run-20260914-gate3-selected-implementation-v1`
- Lane id: `R6-fx1-residual`
- Kind: GREEN remediation (owner-authorized bounded remediation generation 1; authored its own RED
  first, observed RED before writing production code)
- Base SHA named in packet: `ec59280`
- **Base SHA (actual, `git rev-parse HEAD` on entry): `e14ec178051c8bffa27d9f9756ea2bff30763b23`**
  — the stale-packet case, exactly as the packet warned. `git rev-parse ec59280^` =
  `e14ec178051c8bffa27d9f9756ea2bff30763b23` = entry HEAD, i.e. HEAD *was the parent* of the named
  SHA. Per the packet's instruction ("if HEAD is the parent of the named SHA, advance with
  `git merge --ff-only`"), the lane ran `git merge --ff-only ec59280` from a clean tree, which
  fast-forwarded `e14ec17..ec59280` (1 file, `ledger.md`, +35). Work was done against the named
  base; **no reset/rebase/force was used.**
- Head SHA after the implementation commit: `ffe21b46763a262a7d6779714fbc4f5e2fe814a0`
- Branch: `rem/R6-fx1-residual`
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R6-fx1-residual`

## 2. Scope and question answered

I was asked to close R1's FX-1 residual: `verifier_observation_errors` compared declared-vs-measured
values with `==`, so a required typed provenance field that was **absent on both sides** compared
equal (`None == None`) and the forger passed. The owner ruling requires three distinguishable states
per authority-required typed field — present-and-equal (accept), present-and-unequal (fail closed),
**absent (fail closed under its own distinct axis)** — with absence never treated as agreement, over
at minimum `claimed_stream_index`, `declared_source_digest`, `measured_source_digest`,
`measured_stream_index`, `source_bytes_match`, `stream_identity_matches`.

I changed only `src/gate3/receipt.py` and added `tests/gate3/test_fx01_absent_typed_fields.py`, plus
this memo. I did not touch `verify.py`/`qc.py` (other lanes' paths), did not edit any existing test
module, used no subagents, no network, and did not weaken/skip/loosen any existing assertion or
expected contract.

## 3. Authority read

1. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` — read in
   full (§2 absolute rules, §5 GREEN requirements, §6 memo format).
2. `AGENTS.md` (repo root), `src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md`.
3. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:90-94` (blob unchanged at
   `ec59280`; contract blob digest `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`), quoted verbatim:

   > ### FR-07 — Exact receipt candidate/run/suite/evidence binding
   > **Severity:** BLOCKER
   > **Affected:** `receipt.py`, `scripts/make-gate3-receipt.py`, receipt tests.
   > **Required result:** receipt consumes exact persisted run manifest for exact selected
   > candidate/attempt and derives completeness/success from attributable evidence.
   > **Acceptance:** wrong SHA, fake pass count, missing/mismatched manifest, absent measurement
   > path, exact B2 wrong-byte attack, tampered strings/digests all block claimability.

4. `certification-round-1/memos/C-B-adversarial-falsegreen.md:23-40` (FX-1) —
   `build_receipt` returns `m3_would_be_claimable=True` for a self-contradicting attestation.
5. `lanes/R1-receipt-fr07.md` §9 item 3, quoted verbatim (the residual this lane closes):

   > **Deliberate strengthening beyond the literal owner text.** The derivation check
   > `stream_identity_matches == (claimed_stream_index == measured_stream_index)` (and the analogous
   > digest derivation) is what closes FX-1 attack D. It is tolerant of *absent* typed fields
   > (`None == None` counts as consistent), so a forger who omits `claimed_stream_index` and
   > `declared_source_digest` entirely while declaring the summary booleans true is not caught by the
   > derivation term alone (the truthiness and persisted-measurement terms still apply). Recorded as
   > a residual, not claimed as closed.

6. `src/gate3/receipt.py:16-50` (the defect), `src/gate3/verify.py:19-42` (the producer's
   observation shape), read-only.

## 4. Observed facts

**F1 — the defect reproduces, independently, on the unmodified base `ec59280`.**
Throwaway probe `/tmp/probe_r6_absent.py` (harness mirrors
`tests/gate3/test_fx01_receipt_binding.py::_honest_chain`), command
`PYTHONPATH=src python3 /tmp/probe_r6_absent.py`. Pre-fix output, verbatim:

```
[0] CONTROL: untouched honest chain
  m3_would_be_claimable = True
  m3_blocked_by         = None
  evidence_errors       = []

[A: strip declared_source_digest + measured_source_digest]
  m3_would_be_claimable = True
  m3_blocked_by         = None
  evidence_errors       = []

[B: strip claimed_stream_index only]
  m3_would_be_claimable = False
  m3_blocked_by         = 'VERIFIER_REPORT_INVALID'
  evidence_errors       = ['ATTESTATION_OBSERVATION_INCONSISTENT:STREAM_IDENTITY_NOT_VERIFIED:ref_876b99cac6f27d36']

[C: strip measured_stream_index only]
  m3_would_be_claimable = False
  m3_blocked_by         = 'VERIFIER_REPORT_INVALID'
  evidence_errors       = ['ATTESTATION_OBSERVATION_INCONSISTENT:STREAM_IDENTITY_NOT_VERIFIED:ref_876b99cac6f27d36', 'MEASUREMENT_STREAM_INDEX_MISMATCH:ref_876b99cac6f27d36']

[D: strip claimed_stream_index + measured_stream_index]
  m3_would_be_claimable = False
  m3_blocked_by         = 'VERIFIER_REPORT_INVALID'
  evidence_errors       = ['MEASUREMENT_STREAM_INDEX_MISMATCH:ref_876b99cac6f27d36']

[E: strip source_bytes_match (boolean)]
  m3_would_be_claimable = False
  m3_blocked_by         = 'VERIFIER_REPORT_INVALID'
  evidence_errors       = ['ATTESTATION_OBSERVATION_INCONSISTENT:SOURCE_BYTES_NOT_VERIFIED:ref_876b99cac6f27d36']

[F: strip stream_identity_matches (boolean)]
  m3_would_be_claimable = False
  m3_blocked_by         = 'VERIFIER_REPORT_INVALID'
  evidence_errors       = ['ATTESTATION_OBSERVATION_INCONSISTENT:STREAM_IDENTITY_NOT_VERIFIED:ref_876b99cac6f27d36']

[G: strip declared_source_digest only]
  m3_would_be_claimable = False
  m3_blocked_by         = 'VERIFIER_REPORT_INVALID'
  evidence_errors       = ['ATTESTATION_OBSERVATION_INCONSISTENT:SOURCE_BYTES_NOT_VERIFIED:ref_876b99cac6f27d36']

[H: strip claimed+measured stream index AND measurement stream_index]
  m3_would_be_claimable = True
  m3_blocked_by         = None
  evidence_errors       = []
```

Two independent claimable holes are OBSERVED: **A** (both digest fields omitted, summary booleans
left `True`) and **H** (both stream fields omitted together with the persisted measurement's
`stream_index`, so the persisted-measurement term's `stream_index is not None` guard is inert). Both
are `None == None` agreement. Cases B–G already fail closed, but under the generic
`..._NOT_VERIFIED` / `MEASUREMENT_STREAM_INDEX_MISMATCH` axes — absence is **not diagnosable as
absence**, and case E/F (`False` vs absent) are reported identically.

**F2 — the pre-fix regression module is RED for the intended reason.**
`PYTHONPATH=src python3 -m unittest tests.gate3.test_fx01_absent_typed_fields` on base `ec59280`
(production file unmodified): `Ran 15 tests ... FAILED (failures=11)`. The 11 failures:

```
test_absent_claimed_stream_index_fails_closed_and_is_diagnosable
test_absent_declared_source_digest_fails_closed_and_is_diagnosable
test_absent_digest_pair_is_never_treated_as_agreement
test_absent_measured_source_digest_fails_closed_and_is_diagnosable
test_absent_measured_stream_index_fails_closed_and_is_diagnosable
test_absent_source_bytes_match_fails_closed_and_is_diagnosable
test_absent_stream_identity_matches_fails_closed_and_is_diagnosable
test_absent_stream_pair_is_never_treated_as_agreement
test_null_valued_typed_field_is_absent_not_agreement
test_absent_digest_pair_is_not_agreement
test_state_3_absent_fails_closed_with_its_own_axis
```

Representative pre-fix failure texts, verbatim:

```
AssertionError: True is not false : observation records null (not absent, not equal) digests: receipt must not be claimable; m3_blocked_by=None evidence_errors=[]
AssertionError: False is not true : absent declared_source_digest is not diagnosable: []
AssertionError: False is not true : absent claimed_stream_index is not diagnosable: []
```

No failure is an import error, typo or missing helper: each is a claimability or absence-axis
assertion, i.e. the intended authority-derived reason. The 4 tests that already passed pre-fix are
the positive controls (honest chain claimable; restated present-and-equal claimable; state-1
present-and-equal accepted; state-2 unequal fails without an absence axis) and are reported as
controls, not as RED.

**F3 — pre-fix baseline suite:** `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p
'test_*.py'` → `Ran 410 tests in 1.985s ... OK (skipped=1)`.

**F4 — the producer always emits all six fields on an honest chain** (so a strict presence rule
cannot break a closed-FR positive control): `verify.py:42` sets
`source_bytes_match`/`stream_identity_matches` from real predicates, `declared_source_digest` from
`refinement["source_content_digest"]`, `measured_source_digest` from the parsed container,
`claimed_stream_index`/`measured_stream_index` from `refinement["stream_index"]` /
`measurement["stream_index"]`; `refine()` (`refinement.py:174`) requires `stream_index` as a
mandatory keyword and `parse_iso_bmff_timing` always yields an int `stream_index`
(`container.py:115`). `tests/gate3` contains no `refine(...)` call that omits `stream_index`.

**F5 — no existing test asserts exact-equality of an error list.** All receipt assertions in
`tests/gate3` use membership/prefix/`in` checks over `evidence_errors` plus
`m3_would_be_claimable`/`m3_blocked_by`; `verifier_observation_errors` has exactly one caller
(`receipt.py:70`).

## 5. Analysis

1. **Root cause (OBSERVED).** `receipt.py:38` and `:40` (base) evaluated
   `o.get("declared_source_digest") != o.get("measured_source_digest")` and
   `o.get("claimed_stream_index") != o.get("measured_stream_index")`. `dict.get` returns `None` for
   an absent key, so a pair absent on both sides yields `None != None → False`: the disjunct is
   false and the summary boolean (attacker-set `True`) carries the term. This is precisely
   "absence treated as agreement".
2. **Why the persisted-measurement term did not save case H (OBSERVED).** `receipt.py:46` is guarded
   by `stream_index is not None`; `stream_index` is read from the *persisted measurement*
   (`receipt.py:105`). With `stream_index` removed there the guard is inert and the observation's
   absent pair passes all three stream terms.
3. **Diagnosability gap (OBSERVED, INFERRED severity MAJOR).** For B–G the receipt already failed
   closed, but the reported axis is a mismatch axis. A consumer cannot distinguish "forger recorded
   `False`" from "forger deleted the field", and cannot tell which typed field was missing. The
   owner ruling requires a distinct axis per absent field; INFERRED as the reason the ruling is
   phrased "so absence is diagnosable".
4. **Fix (OBSERVED, post-fix).** `absent_typed_field_names(o)` returns every mandated field whose
   value `is None` (so a key present with a `null` value counts as absent — this closes the
   `{"declared_source_digest": null}` variant, which pre-fix was also claimable). One
   `ABSENT_TYPED_FIELD_AXES[field]` error is appended per absent field. Both derivation terms now
   explicitly reject `None` on either side in addition to the `!=` comparison, so `None == None`
   can never satisfy the derivation whatever the absence-axis loop does. The change is additive:
   it can only add errors, never remove one.
5. **Not widened (INFERRED).** `endpoints_are_pts_members` is an authority-required observation
   boolean that already fails closed on absence via `is not True` but has no distinct absence axis.
   The packet mandates "at minimum" the six fields I implemented; I did not add a seventh absence
   axis without a RED test for it, and record the gap in §9 rather than speculatively widening.

## 6. Deliverable detail

Production change, `src/gate3/receipt.py` (diff scope: 31 lines changed, one function plus a new
module-level map and helper; nothing else in the module touched):

- new `ABSENT_TYPED_FIELD_AXES` (field → distinct absence axis) and
  `absent_typed_field_names(o)`;
- `verifier_observation_errors` appends one absence-axis error per absent mandated field, and its
  two derivation terms now test `is None` on both sides before comparing;
- docstring updated to state the three-state rule and the new axis family.

New RED module `tests/gate3/test_fx01_absent_typed_fields.py` (15 tests):

- positive controls (4): honest chain with all six fields present is claimable; explicitly restated
  present-and-equal fields still claim; derivation state-1 accepted; state-2 unequal fails closed
  *without* an absence axis;
- one absence regression per mandated field (6): `claimed_stream_index`,
  `declared_source_digest`, `measured_source_digest`, `measured_stream_index`,
  `source_bytes_match`, `stream_identity_matches` — each asserts not-claimable AND that field's
  absence axis is reported;
- the two reproduced `None == None` holes (2): absent digest pair; absent stream pair (with the
  persisted measurement's `stream_index` also removed);
- `null`-valued typed fields are absence, not agreement (1);
- derivation-level three-state tests (2).

Before/after evidence:

| evidence | pre-fix (`ec59280`) | post-fix (`ffe21b4`) |
|---|---|---|
| new module | `Ran 15 tests ... FAILED (failures=11)` | `Ran 15 tests ... OK` |
| `/tmp` probe case A (absent digest pair) | `claimable=True, blocked_by=None, errors=[]` | `claimable=False`, `DECLARED_SOURCE_DIGEST_ABSENT` + `MEASURED_SOURCE_DIGEST_ABSENT` + `SOURCE_BYTES_NOT_VERIFIED` |
| `/tmp` probe case H (absent stream pair + no persisted stream) | `claimable=True, blocked_by=None, errors=[]` | `claimable=False`, `CLAIMED_STREAM_INDEX_ABSENT` + `MEASURED_STREAM_INDEX_ABSENT` + `STREAM_IDENTITY_NOT_VERIFIED` |
| `/tmp` probe control | `claimable=True` | `claimable=True` (unchanged) |
| focused 7-module command | n/a (module new) | `Ran 73 tests ... OK` |
| full `discover` | `Ran 410 tests ... OK (skipped=1)` | `Ran 425 tests ... OK (skipped=1)` |
| `scripts/run-gate3-suite.sh` | — | exit 0, `modules_executed=59/59`, `failures: []` |
| static checks | — | `OVERALL: PASS` (properties, scope, blob, verify, suite) |

## 7. Owned paths actually changed

- `src/gate3/receipt.py` (modified)
- `tests/gate3/test_fx01_absent_typed_fields.py` (new)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R6-fx1-residual.md` (this memo)

No other path was written. `verify.py` and `qc.py` were read only; `test_fr07_receipt_claimability.py`
and every other existing test module were read only. The runner's untracked byproducts under
`docs/gate3/` (manifest + evidence + verify fixture) were deleted, not committed — `docs/gate3/` is
untracked at base and outside this lane's writable set.

## 8. Candidate-B mapping

Not in scope for this lane; no Candidate-B code was consulted, adapted or added.
`src/gate3_challenger_b/**` and `tests/gate3_challenger_b/**` remain absent.

## 9. Risks / NOT_OBSERVED

1. **Absence axis names are this lane's choice, not a quoted authority string.** The owner ruling
   mandates a *distinct* axis per field but does not fix the spelling. I chose
   `ATTESTATION_OBSERVATION_<FIELD>_ABSENT`. If the root or a certifier requires a different
   vocabulary, the map `ABSENT_TYPED_FIELD_AXES` in `src/gate3/receipt.py` is the single rename
   point, and `ABSENCE_AXES` in the new test module must move with it. NOT_OBSERVED whether any
   downstream consumer keys on these strings today (grep found none outside this lane).
2. **`endpoints_are_pts_members` absence has no distinct axis.** It fails closed already (`is not
   True`), but a consumer cannot distinguish absent from `False`. Outside the packet's mandated
   minimum six fields; deliberately not added without its own RED test. Recommend the root decide
   whether a follow-up lane extends the same absence vocabulary to it (and to
   `tail_matches_measured_tail`, whose `None` state is semantically "not applicable" and must NOT be
   flipped to absent).
3. **`measured_stream_index` absence is still additionally reported as
   `MEASUREMENT_STREAM_INDEX_MISMATCH`** when a persisted stream exists (observed, probe case C).
   The new absence axis is additive; the pre-existing axis name was preserved deliberately so no
   existing consumer regresses. INFERRED to be harmless (tests use membership checks).
4. **The R1 D1(c) blocker and the read-only vacuous test remain open** (`R1-receipt-fr07.md` §9
   items 1-2). This lane did not address them: D1(c) needs a producer change in `verify.py`
   (another lane's path), and the vacuous test is root-owned.
5. **NOT_OBSERVED:** the fix was not exercised against a multi-observation attestation where only
   one observation omits a field (the honest chains here carry a single observation). The
   implementation is per-observation and `ref`-keyed, so this is expected to hold, but it was not
   measured.
6. **NOT_OBSERVED:** no attempt was made to determine whether real (non-synthetic) attestations ever
   legitimately omit these fields; all evidence here is synthetic/local per contract §2.

## 10. Handoff

- Status: COMPLETE. FX-1 residual closed with fail-closed, diagnosable absence axes; no blocker
  introduced.
- Verdict: `R6_FX1_RESIDUAL_REMEDIATED`.
- Base SHA: `ec59280` (entry HEAD was its parent `e14ec17`; advanced with `git merge --ff-only`
  exactly as the packet directs). Implementation commit:
  `ffe21b46763a262a7d6779714fbc4f5e2fe814a0`. Head after this memo's commit: the memo commit itself
  (reported in the chat pointer).
- Changed paths: `src/gate3/receipt.py`, `tests/gate3/test_fx01_absent_typed_fields.py`, this memo.
- Evidence: RED `11/15` failing pre-fix → GREEN `15/15`; focused 7-module command `Ran 73 tests ...
  OK`; `discover` `Ran 425 tests ... OK (skipped=1)`; runner exit 0 with `modules_executed=59/59`
  and `failures: []`; static checks `--base f6b4df26... --check properties,scope,blob,verify,suite`
  → `OVERALL: PASS`.
- Added absence axis names:
  `ATTESTATION_OBSERVATION_SOURCE_BYTES_MATCH_ABSENT`,
  `ATTESTATION_OBSERVATION_STREAM_IDENTITY_MATCHES_ABSENT`,
  `ATTESTATION_OBSERVATION_DECLARED_SOURCE_DIGEST_ABSENT`,
  `ATTESTATION_OBSERVATION_MEASURED_SOURCE_DIGEST_ABSENT`,
  `ATTESTATION_OBSERVATION_CLAIMED_STREAM_INDEX_ABSENT`,
  `ATTESTATION_OBSERVATION_MEASURED_STREAM_INDEX_ABSENT`.
- `ROOT_RESERVED_EDIT_REQUEST`: none. No change to `verify.py`/`qc.py` is required for this fix.
- Recommended next action: root verification of the `receipt.py` diff against the reproduced probe,
  then disposition; a certifier should independently re-run the probe on `ffe21b4` and decide
  whether to extend the absence vocabulary to `endpoints_are_pts_members` (§9 item 2).
