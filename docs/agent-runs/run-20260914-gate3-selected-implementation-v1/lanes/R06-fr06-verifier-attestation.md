# Lane R06-fr06-verifier-attestation

## 1. Lane identity

- RUN ID: `run-20260914-gate3-selected-implementation-v1`
- LANE ID: `R06-fr06-verifier-attestation`
- KIND: RED (tests only; no production, schema, or existing-test edits)
- EXACT BASE SHA: `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` (`git rev-parse HEAD`, clean tree before work)
- BRANCH: `red/R06-fr06-verifier-attestation`
- WORKTREE: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R06-fr06-verifier-attestation`
- RED artifact commit: `704053cd602309961c21cc6ee17a459ddfa203b5` (module + first memo revision; the
  SHA-annotation revision of this memo is the branch HEAD reported in the chat handoff).
- FR SCOPE: FR-06 (BLOCKER) — complete verifier attestation / provenance / self-check.

## 2. Scope and question answered

Author one new authority-derived RED module for FR-06 and empirically prove it fails on the base SHA
for the intended reasons. I did **not** edit production code, `schemas/gate3/verifier_attestation.json`
(FR-10-owned), any existing test module, the wrapper, or any other lane's paths; I did not spawn
subagents, use the network, or touch protected media. All fixtures are the deterministic stdlib
synthetic `cfr_4s_shape` container under a temporary directory. I re-derived L05's R1–R9 designs into
one module, corrected two of them where frozen authority (Appendix A.10) contradicts L05's assumed
field names, and added the required positive control.

## 3. Authority read

All quotes are at base SHA `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`.

1. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` — read in
   full (§1–§7). Binding: "the module must be observed **failing on the lane's base SHA for the
   intended authority-derived reason** — not an import error, not a typo, not a missing helper";
   "a test that already passes is **not** RED evidence and must be reported as `ALREADY_PASSES`";
   write only assigned paths; no nested delegation; no network.
2. `.../lanes/L05-verifier-attestation.md` — §4 (observed base behavior, probes A1–A7/B1–B5), §5
   (12-row fail-closed matrix), §6 (R1–R9 designs + observed pre-fix text), §9 (NOT_OBSERVED).
3. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` — §2 frozen invariants, §3 evidence
   discipline, §4 FR-06 (verbatim below), §5 Candidate-B matrix, §6 dependency constraints, §8 test
   discipline.
4. `.../root/R-03-fr10-sequencing-correction.md` — R-03.1 (FR-10-FRONT restores Appendix A verbatim;
   `tools/schema_subset.py` extended with `minItems`), R-03.2 (producer FRs need no schema edit),
   R-03.3.4 (canonical blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, 9755 bytes).
5. `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` — **Appendix A.10 only**
   (L8055–8084) plus the A.13 test `test_verifier_attestation_requires_computed_independence_fields`
   (L8242–8246). A.10 `required` (14 keys): `attestation_id`, `subject_assertion_refs`,
   `verifier_entry_point_id`, `verifier_attempt_id`, `producing_entry_point_ids`, `named_inputs`,
   `named_input_digest`, `method`, `configuration_digest`, `observed_result`, `agreement`,
   `independent_of_producer`, `NOT_OBSERVED`. Optional properties include `observations`,
   `residual` (`{"type":["integer","null"]}`), `tool_and_runtime_identity` (`{"type":"object"}`),
   `expected_total_tests`. `additionalProperties: false`. Verbatim preamble: "Independence is
   **computed** by the verifier, never caller-supplied."
6. `docs/agent-runs/.../reference/FINAL_RECONCILIATION.79b8b526.md` L241–251 — FR-06 remedy: "validate
   and emit the complete frozen attestation: subject refs, verifier/producer entry-point identities,
   unique attempt identity, named inputs, method/config digest, observed result, agreement,
   independence, residual/tolerance, tool/runtime identity, `NOT_OBSERVED`. Independence identity
   must live in/cross-bind to the attestation. Restore canonical-contract blob self-check."
   Acceptance: "same-path producer/verifier, omitted identity, contradictory top-level/nested
   identity, wrong subject/digest/stream, missing runtime identity or contract mismatch all fail
   closed." Candidate-B contribution: "adapt digest/subject/stream comparisons only; **reject**
   report-level verifier-independence logic."

Binding acceptance sentence (contract §4 FR-06, verbatim):

> **Required result:** complete frozen verifier representation, attestation-bound independence,
> runtime/tool identity, named inputs, agreement/residual/tolerance, and canonical-contract blob
> self-check.
> **Acceptance:** same-path producer/verifier, missing/contradictory identities, wrong
> subject/digest/stream, missing runtime identity, or contract mismatch fail closed.

Candidate-B adoption row (contract §5, verbatim): `report-level verifier independence logic | REJECT
| independence remains attestation-bound`.

## 4. Observed facts (base SHA, commands run)

- The base module emits a 15-key attestation with **no** `residual`, **no**
  `tool_and_runtime_identity`, **no** tolerance record, and `independent_of_producer` as the module
  constant `VERIFIER_ID not in PRODUCING_IDS` (`src/gate3/verify.py:30`). `verifier_attempt_id` is
  `sha256(measured + VERIFIER_ID)` with no attempt nonce (`verify.py:30`). `mandatory_checks_passed`
  (`verify.py:31-37`) reads only `report['checks']` and ignores any FAIL outside
  `MANDATORY_VERIFIER_CHECKS` (today 3 names). `evidence.py:16-20` (`attestation_covers`,
  `may_consume_for_pass`) never reads `stream_index` or the observations' measured stream, and never
  re-hashes `named_inputs`.
- `MANDATORY_VERIFIER_CHECKS = ('gate3_does_not_import_other_gates', 'independent_re_derivation',
  'source_stream_and_tail_identity')` — observed in the failure text of test 7 (§6.7); no
  `canonical_contract_blob_unchanged` entry exists.
- Canonical blob verified by me (`PYTHONPATH=src python3 -c ...`): `docs/architecture/
  CANONICAL_CONTRACTS.md` is 9755 bytes and `sha1("blob 9755\0" + bytes)` =
  `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` — it currently matches the pinned identity, and nothing
  in the verifier path compares it.
- The base schema `schemas/gate3/verifier_attestation.json` carries `expected_total_tests` and
  `observations` but **not** `residual` / `tool_and_runtime_identity`; R-03.1's FR-10-FRONT
  restoration is therefore still pending. No test in this module validates against that file, so the
  RED does not depend on restoration order.

Commands and results (verbatim, full logs in `/tmp/fr06_red.txt`, `/tmp/fr06_discover_*.txt`):

```
$ cd <worktree> && PYTHONPATH=src python3 -m unittest tests.gate3.test_fr06_verifier_attestation -v
Ran 11 tests in 0.068s
FAILED (failures=10)                     # 10 RED, 1 positive control "ok"

$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'   # with this module
Ran 90 tests in 0.144s
FAILED (failures=10, skipped=1)          # every failure is a test_fr06_* test

$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'   # module moved to /tmp
Ran 79 tests in 0.075s
OK (skipped=1)
```

90 = 79 + 11 and the failing names are exactly this lane's, so **no pre-existing test is affected**.

## 5. Analysis — per acceptance row

| # | Acceptance row | Status at base | Evidence |
| --- | --- | --- | --- |
| 1 | same-path producer/verifier | **OPEN** (RED) | `independent_of_producer=True` is a constant; no subject producer identity is consulted |
| 2 | missing identity | **OPEN** (RED) | `mandatory_checks_passed` never inspects the attestation; returns `(True, [])` for a bare forged report |
| 3 | contradictory identity | **OPEN** (RED) | top-level and nested identities are never cross-checked |
| 4 | wrong stream | **OPEN** at the verifier/evidence layer (RED) | `may_consume_for_pass(wrong-stream subject)==True`; only `receipt.py:26-28` checks stream, and only when `stream_index is not None` |
| 5 | forged digest vs named bytes | **OPEN** (RED) | `is_verifier_produced` trusts `named_input_digest`; a nonexistent `named_inputs` path still passes |
| 6 | missing runtime identity | **OPEN** (RED) | A.10's `tool_and_runtime_identity` is not emitted and is not required anywhere |
| 7 | contract mismatch | **OPEN** (RED) | no `canonical_contract_blob_unchanged` check or constant in the verifier path |
| 8 | unique attempt identity | **OPEN** (RED) | two distinct attempts both emit `vatt_a23f26e5d154ff50` |
| 9 | agreement / residual / tolerance | **PARTIAL** (RED) | `agreement` present; `residual` and tolerance absent from the frozen record |
| — | positive control (honest AGREE/PASS) | **ALREADY_PASSES** | `test_fr06_positive_control_honest_rederivation_stays_green` is green at base and must stay green |

Inference (labelled): rows 1, 3, 6, 9 cannot be satisfied in `verify.py`/`evidence.py` alone without
coordinated FR-10-FRONT schema availability for `tool_and_runtime_identity` and `residual`; R-03.1
schedules exactly that restoration, so GREEN can land the fields without schema edits.

## 6. Deliverable detail — RED designs and observed failures

Module: `tests/gate3/test_fr06_verifier_attestation.py` (class `FR06VerifierAttestation`, 11 tests).
Shared fixture: `chain(d)` = `generate_fixture('cfr_4s_shape', d, out_name='a.mp4')` →
`parse_iso_bmff_timing` → `PtsTable(TimeBase(1, media_timescale), pts_ticks)` →
`refine(t,(0,50), attempt_id='a', tool_identity={'name':'g3','version':'0.1'},
time_domain='source_pts', precision='source-pts', source_revision_id='rev',
source_content_digest=o['sha256'], stream_index=0)`.

1. `test_fr06_same_path_producer_verifier_fails_closed` — subject augmented with
   `producer_entry_point_id=VERIFIER_ID` and `method.tool={'name':VERIFIER_ID,...}`; asserts
   `attestation['independent_of_producer'] is False`, `agreement=='DISAGREE'`,
   `may_consume_for_pass(...) is False`, `mandatory_checks_passed(rep)[0] is False`. Observed:
   `AssertionError: True is not False : a subject produced by the verifier entry point cannot be
   independent of it`.
2. `test_fr06_missing_verifier_identity_fails_closed` — deletes each of
   `verifier_entry_point_id` / `verifier_attempt_id` / `producing_entry_point_ids` from the nested
   attestation of an honest report; asserts `mandatory_checks_passed` False with a non-empty failure
   list. Observed: `AssertionError: True is not false : missing attestation.verifier_entry_point_id
   must fail the self-check`.
3. `test_fr06_bare_forged_report_without_attestation_fails_closed` — report whose `checks` are all
   PASS (names taken from `MANDATORY_VERIFIER_CHECKS`) with no attestation, then with
   `attestation=None`; asserts `mandatory_checks_passed` False. Observed: `AssertionError: True is
   not false : a report with no attestation cannot pass the mandatory self-check`.
4. `test_fr06_contradictory_top_level_and_nested_identity_fails_closed` — mutates the report-level
   `verifier_entry_point_id` to `gate3.refinement.refine` (nested unchanged) and, in a second
   variant, the nested identity only; asserts both fail the self-check. Observed: `AssertionError:
   True is not false : top-level identity contradicting the attestation must fail closed`.
5. `test_fr06_wrong_stream_fails_closed_at_evidence_boundary` — honest attestation (measured stream
   0) vs subject `dict(r, stream_index=7)`, plus a variant whose observation records
   `stream_identity_matches=False`; asserts `may_consume_for_pass(...) is False` in both cases.
   Observed: `AssertionError: True is not false : a stream-7 subject must not be consumable against a
   stream-0 attestation`.
6. `test_fr06_forged_named_input_digest_fails_closed` — honest attestation with
   `named_inputs=['/nonexistent/fr06-does-not-exist.mp4']` and the honest `named_input_digest`;
   asserts `is_verifier_produced(att) is False` and `may_consume_for_pass(...) is False`. Observed:
   `AssertionError: True is not false : a named-input digest that does not match its named bytes is
   not provenance`.
7. `test_fr06_runtime_and_tool_identity_required` — asserts the built attestation carries a
   non-empty `tool_and_runtime_identity` dict (A.10 name), that stripping it makes
   `is_verifier_produced` False, and that a report carrying the stripped attestation fails the
   self-check. Observed: `AssertionError: None is not an instance of <class 'dict'> : A.10 requires a
   tool_and_runtime_identity object`.
8. `test_fr06_canonical_contract_blob_self_check` — asserts
   `canonical_contract_blob_unchanged in MANDATORY_VERIFIER_CHECKS`; honest run must emit that check
   with `result == 'PASS'`; a second run with `pathlib.Path.read_bytes` redirected to
   `b'fr06-tampered-canonical-contracts'` **for that filename only** (all other reads pass through)
   must emit `FAIL` and fail `mandatory_checks_passed`. Observed: `AssertionError:
   'canonical_contract_blob_unchanged' not found in ('gate3_does_not_import_other_gates',
   'independent_re_derivation', 'source_stream_and_tail_identity') : the contract-blob self-check
   must be mandatory, not advisory`.
9. `test_fr06_verifier_attempt_ids_unique_per_attempt` — two `run_verification` calls on the same
   container with `config_digest='fr06-config-a'` vs `'fr06-config-b'`; asserts the two
   `verifier_attempt_id` values differ. Observed: `AssertionError: 'vatt_a23f26e5d154ff50' ==
   'vatt_a23f26e5d154ff50' : two distinct verifier attempts must not share an attempt identity`.
10. `test_fr06_attestation_records_agreement_residual_and_tolerance` — asserts `agreement=='AGREE'`,
    `'residual' in att` with `int|None` type and `== 0` when not None, and that some key at
    attestation top level or inside an observation contains `tolerance`. Observed: `AssertionError:
    'residual' not found in {<15-key attestation>} : A.10 declares `residual`; the frozen record must
    carry it`.
11. `test_fr06_positive_control_honest_rederivation_stays_green` — **ALREADY_PASSES** (green at base):
    honest chain ⇒ `agreement=='AGREE'`, `independent_of_producer is True`, mandatory checks PASS,
    `is_verifier_produced(att) is True`, `may_consume_for_pass(r, att, source_content_digest=o['sha256'])
    is True`.

Corrections to L05 §6 designs (authority-derived, not weakening): L05 R6/R9 used separate
`runtime_identity` and `tool_identity` keys; A.10 declares the single property
`tool_and_runtime_identity` and `additionalProperties:false`, so this lane asserts the frozen name
(separate keys would be schema-illegal). L05 R9 asserted `residual` **and** `tolerance` top-level;
A.10 has no `tolerance` property, so this lane accepts a tolerance record at attestation top level
**or** inside an observation (the only schema-legal home after restoration). L05 R7 asserted a
private `_check_contract_blob` helper; this lane asserts only public observables
(`MANDATORY_VERIFIER_CHECKS` membership, the emitted check name/result, and the self-check outcome).

## 7. Owned paths actually changed

- `tests/gate3/test_fr06_verifier_attestation.py` (created)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R06-fr06-verifier-attestation.md`
  (this memo)

No other path was written; `git status --porcelain` shows only the new test module before commit.

## 8. Candidate-B mapping

- `report-level verifier independence logic` — **REJECT** (contract §5). This lane never asserts a
  report-level independence channel; it asserts attestation-bound observables
  (`attestation['independent_of_producer']`, `agreement`) and, for the contradiction row, that any
  report-level identity channel must *cross-bind* to the attestation rather than replace it.
- `receipt digest/subject/observation/stream checks` — **ADAPT**, TEST_ONLY here: this lane moves the
  stream comparison semantics exercised by `receipt.py:26-28` behind the attestation consumption
  boundary (row 4, test 5). Nothing is ported into production by a RED lane.

## 9. Risks / NOT_OBSERVED / INTERFACE_ASSUMED

`INTERFACE_ASSUMED` (GREEN must honour or the root must rule):

1. **Subject producer identity (row 1).** The same-path fixture declares
   `subject['producer_entry_point_id'] == VERIFIER_ID` *and* sets `subject['method']['tool']['name']`
   to the same value, because neither a producer field nor a producer-identity channel exists at base.
   A GREEN that derives the subject producer from `method.tool` and/or a new
   `producer_entry_point_id` field satisfies this; a GREEN that only inspects
   `produced_by_gate3_refinement_attempt` cannot express same-path and must add a channel.
2. **Report-level identity retained (row 3).** The test requires `verifier_entry_point_id` to remain a
   report-level field that must equal the nested attestation identity. If GREEN single-sources
   identity by *deleting* the report-level duplicates, the injected-contradiction attack becomes
   inexpressible and this test must be re-ruled rather than silenced.
3. **Contract-blob read path (row 7).** Tampering is injected through
   `pathlib.Path.read_bytes` for `CANONICAL_CONTRACTS.md` only (the frozen plan's `_check_contract_blob`
   reads `p.read_bytes()`; `container.py:36` also uses `Path.read_bytes`, hence the pass-through
   wrapper). GREEN must read the blob via `pathlib.Path.read_bytes` and emit the check named
   `canonical_contract_blob_unchanged` in `report['checks']`.
4. **`agreement == 'DISAGREE'` on same-path (row 1) and `mandatory_checks_passed` False.** The
   reconciliation/acceptance say "fail closed"; L05 R1 read that as DISAGREE. If GREEN prefers
   independence-only blocking with `agreement` left as the re-derivation outcome, the root must rule
   explicitly instead of the assertion being relaxed.
5. **Tolerance key name (row 9).** Only a key containing the substring `tolerance` is required, in the
   attestation or in an observation; the exact field name is GREEN's choice.

`NOT_OBSERVED`:

- Runtime identity content (Python/platform/tool fingerprints) — no such field or value exists at the
  base SHA; this lane cannot assert content, only presence, type, and fail-closed behavior.
- `residual`/tolerance semantics beyond "present, correctly typed, zero on AGREE" — the intended
  granularity is not frozen in A.10 and is not invented here.
- Cryptographic non-forgeability — `receipt.py:43` scopes provenance as structural/content-addressed;
  all fail-closed assertions here are structural.
- Whether the FR-10-FRONT restoration has landed in the integration worktree by the time GREEN runs;
  no test depends on the schema file's contents, so restoration order cannot make this module error.
- `scripts/verify-gate3.py` exit-code behavior (L05 R9) is **not** asserted: the wrapper/exit-code
  surface is a separate interface assumption and the acceptance rows above are provable without it.

## 10. Handoff

- Status: RED COMPLETE on base SHA `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`; RED module committed at
  `704053cd602309961c21cc6ee17a459ddfa203b5`; module observed failing
  with 10/11 tests for the intended authority-derived reasons; positive control green; rest of the
  suite unaffected (79 → 90 tests, 10 new failures, all in this module).
- Verdict: FR-06 is **NOT SATISFIED** at the base SHA. All nine acceptance rows are RED except the
  honest positive control (`ALREADY_PASSES`, must stay green).
- Blocker for GREEN: rows 1/3/6/9 need the FR-10-FRONT Appendix-A restoration (`residual`,
  `tool_and_runtime_identity`) plus production changes in `src/gate3/verify.py` /
  `src/gate3/evidence.py`; GREEN must also decide INTERFACE_ASSUMED items 1–4 above (root ruling
  recommended for items 2 and 4).
- Recommended next action: root integrates this module, then GREEN lane implements the minimal
  production change against it (no schema edits needed after FR-10-FRONT), then FR-10-TAIL audits the
  union; FR-14/FR-07 closure must wait behind FR-06 per contract §6.
