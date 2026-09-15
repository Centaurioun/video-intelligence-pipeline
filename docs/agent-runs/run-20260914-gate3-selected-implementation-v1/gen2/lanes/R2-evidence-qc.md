# Gen-2 Lane R2 — Evidence / technical-QC identity (RED verification)

## 1. Lane identity

- run id: `run-20260914-gate3-selected-implementation-v1`
- generation: **gen2** (remediation generation 2, RED verification wave)
- lane id: `R2-evidence-qc`
- role: evidence / technical-QC authority — independent verification of BLOCKER-4 (FR-06 + FR-14)
- branch: `gen2/R2-evidence-qc`
- worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/lanes/R2-evidence-qc`
- base SHA (exact, verified at lane start): `6a38c5522ccac6c385bbcd567aa08633c4d94f26`
- tree at lane start: clean (`git status --short` produced no output)
- head SHA (lane content commit that introduces both deliverables):
  `5f03348a823e645f2809819adb6a76a441459560` — a memo-only finalization commit on top of it
  updates this line and is the branch tip; the tip's own 40-hex value is reported in the lane
  handoff (`git rev-parse HEAD` on `gen2/R2-evidence-qc`). A commit cannot contain its own hash.
- write mode: RED-only. Exactly two files created, no other file touched:
  - `tests/gate3/test_gen2_r2_evidence_qc_identity.py` (new permanent regression module)
  - `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/lanes/R2-evidence-qc.md`
    (this memo)
  No production code, schema, existing test, or script was modified. No dependency was added.
  No network, provider, model, protected/archive media, or real media was used; every fixture is a
  synthetic in-repo container built by `gate3.fixturegen`.

## 2. Authority and reference surface read

- `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §2 (frozen invariants:
  "separate independent verifier", "technical and editorial QC remain distinct"), §3 (evidence
  discipline: exactly `MEASURED`/`MATCHED`/`VISUALLY_OBSERVED`/`AUDIO_OBSERVED`/`EDITORIAL_INFERENCE`;
  `NOT_OBSERVED` is a state marker), §4 FR-06 (`:84-88`) and FR-14 (`:132-136`).
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/root/ROOT_ADJUDICATION.md`
  §4 BLOCKER-4 (`:178-193`, root status **CONFIRMED**), and the FR-06/FR-14 rows of the
  static-closure table (`:312`, `:320`).
- Code read in full: `src/gate3/evidence.py`, `src/gate3/qc.py`, `src/gate3/refinement.py`,
  `src/gate3/verify.py`, `src/gate3/attestation.py`, `src/gate3/fixturegen.py`,
  `src/gate3/container.py` (`parse_iso_bmff_timing`), `scripts/verify-gate3.py`.
- Style/API reference tests: `tests/gate3/test_fr14_technical_qc_coverage.py`,
  `tests/gate3/test_fr06_verifier_attestation.py`, `tests/gate3/test_fx04_qc_identity_seam.py`
  (the task named this file `test_fr04_qc_identity_seam.py`, which does not exist at this SHA; the
  FX-4 identity-seam module is the `test_fx04_...` file), plus `tests/gate3/test_qc.py`,
  `tests/gate3/test_fr15_full_chain.py`, `tests/gate3/test_m3_end_to_end.py`.

Key production facts confirmed by reading:

- `src/gate3/evidence.py:55-56` — `may_consume_for_pass(r,a,*,source_content_digest=None)` tests
  `evidence_class`, `method_kind_of(r)`, `replay_availability`, `attestation_covers(a,r,source_content_digest)`,
  `a["agreement"]`, `a["independent_of_producer"]` and `_stream_binding_ok(a,r)`. It never calls
  `is_binding_eligible` / `may_consume_for_binding` (defined immediately above at
  `evidence.py:34-41`) and never compares `r["source_content_digest"]` with the digest the item is
  admissible under. `attestation_covers` (`evidence.py:32-33`) compares the **argument**
  `source_content_digest` with `a["named_input_digest"]`, never the record's own digest.
- `src/gate3/qc.py:79-83` — `QCReport.status` iterates `supporting_evidence_refs` and delegates each
  item to `may_consume_for_pass(record, attestation, source_content_digest=digest)` alone, then to
  `_consumed_subject_identity_ok` (`qc.py:23-33`), which verifies the *observation's*
  `measured_source_digest`/`measured_stream_index` and `record["stream_index"]` — but not
  `record["source_content_digest"]`.
- `src/gate3/refinement.py:317` and `:334` — `refinement_id = "ref_" + sha256(f"{attempt_id}:{source_revision_id}:{stream_index}:{start}:{end}:{time_domain}")[:16]`;
  `source_content_digest` and the byte-source reference are **not** part of the key, so two records
  bound to different byte sources collide whenever attempt/revision/stream/interval/domain match
  (which is what `revision_reencode` versus `cfr_4s_shape` do).

## 3. Per-sub-claim verdicts

| # | Sub-claim (as stated in the task) | Verdict |
| --- | --- | --- |
| R2-A(i) | `may_consume_for_pass` never consults the record's own byte authority and never compares `source_content_digest` with the attestation's measured digest | **REPRODUCED** |
| R2-A(ii) | `qc.py:79-83` iterates support refs through that predicate alone; `qc.py:23-33` verifies only the observation digest/stream | **REPRODUCED** |
| R2-A(iii) | `refinement_id` is not content-addressed, so records bound to different byte sources collide | **REPRODUCED** |
| R2-A(a) | honest attestation over one fixture's bytes + support record whose `source_content_digest` is a different revision's real digest (same `refinement_id`) yields `qc_status == PASS` | **REPRODUCED** |
| R2-A(b) | record with byte authority stripped (`binding_eligible=false`, `is_structurally_eligible=false`, `may_consume_for_binding=false`) still returns `may_consume_for_pass == True` and produces a technical PASS | **REPRODUCED** |

### Minimal reproduction (measured, not inferred)

Fixtures: `cfr_4s_shape` digest `56ab06f32f69…` and `revision_reencode` digest `92f3cf18f092…`
(same presentation PTS and timescale; the `variant_tag` changes the bytes). Both refinements use
`attempt_id="gen2-r2-shared-attempt"`, `source_revision_id="gen2-r2-shared-revision"`, interval
`(0,50)`, `stream_index=0`, `time_domain="source_pts"`.

```
A digest 56ab06f32f69 B digest 92f3cf18f092 digests differ: True
refinement_id A ref_c7e2f7762da10056 B ref_c7e2f7762da10056 COLLIDE: True
A binding eligible: True B binding eligible: True
att agreement AGREE ... att refs ['ref_c7e2f7762da10056']
--- (a) cross-source collision ---
may_consume_for_pass(B, att, digest=A): True
QC status (a): PASS
QC status (a, digest keyword omitted): PASS
--- (b) byte authority stripped ---
stripped is_binding_eligible: False is_structurally_eligible: False may_consume_for_binding: False
stripped may_consume_for_pass: True
QC status (b): PASS
--- positive control ---
QC status honest: PASS
```

Both digests match the root's RC1-B B-04 reproduction (`ROOT_ADJUDICATION.md:187-190`: `56ab06…`
and `92f3cf…`), so the defect is the same one the root CONFIRMED, not a new artifact.

### R2-A(i)/(ii)/(iii) code trace

- `evidence.py:55-56`: the boolean expression contains no reference to `r["source_content_digest"]`
  and no call to `may_consume_for_binding`/`is_binding_eligible`; `attestation_covers` compares the
  caller-supplied digest to `a["named_input_digest"]`.
- `qc.py:74-83`: `digest` comes from `_consumed_digest()` (explicit report digest, else
  `named_input_digest`); each ref is admitted iff `may_consume_for_pass(record, att, source_content_digest=digest)`
  and `_consumed_subject_identity_ok(...)` hold. The record's own digest is never read.
- `refinement.py:334` (honest record) and `:317` (FR-01-refused record) both derive `refinement_id`
  from `attempt_id:source_revision_id:stream_index:start:end:time_domain`; `source_content_digest`
  is absent from the preimage, hence the collision above.

## 4. Exact commands and verbatim observed output

All commands run from the worktree root.

### 4.1 Start-of-lane confirmation

```
$ git rev-parse HEAD
6a38c5522ccac6c385bbcd567aa08633c4d94f26
$ git status --short
(no output)
$ git branch --show-current
gen2/R2-evidence-qc
```

### 4.2 Baseline: the pre-existing gate3 suite is green at this base (control)

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fr14_technical_qc_coverage \
    tests.gate3.test_fx04_qc_identity_seam tests.gate3.test_fr06_verifier_attestation \
    tests.gate3.test_fr15_full_chain tests.gate3.test_qc
..........................................................
----------------------------------------------------------------------
Ran 58 tests in 0.727s

OK
```

```
$ PYTHONPATH=src python3 -m unittest $(ls tests/gate3/test_*.py | sed 's#tests/gate3/##;s#\.py$##;s#^#tests.gate3.#' | tr '\n' ' ')
...
Ran 486 tests in 2.504s

OK (skipped=1)
```

### 4.3 RED: the new module on the unfixed base

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r2_evidence_qc_identity -v
```

Verbatim result footer and the nine failure lines:

```
Ran 14 tests in 0.299s

FAILED (failures=9)
```

```
FAIL: test_cross_source_matched_support_cannot_pass (...) 
AssertionError: True is not false : a MATCHED support bound to a different byte source must not be consumable
FAIL: test_cross_source_support_cannot_pass_when_explicit_digest_keyword_is_omitted (...)
AssertionError: 'PASS' != 'BLOCKED'
FAIL: test_cross_source_support_with_colliding_refinement_id_cannot_pass (...)
AssertionError: True is not false : a support record bound to a different byte source than the attestation must not be admissibly consumable for a technical PASS (FR-06 wrong-digest fail-closed)
FAIL: test_support_stripped_of_byte_authority_cannot_pass (...)
AssertionError: True is not false : a support record with no byte authority must not be consumable for a technical PASS
FAIL: test_support_whose_byte_authority_names_absent_bytes_cannot_pass (...)
AssertionError: True is not false : a declared digest without re-measurable byte authority is not verified support
FAIL: test_support_with_absent_or_empty_source_content_digest_cannot_pass (...) (variant='key-absent')
AssertionError: True is not false : a support record with a key-absent source_content_digest must not be consumable
FAIL: test_support_with_absent_or_empty_source_content_digest_cannot_pass (...) (variant='key-none')
AssertionError: True is not false : a support record with a key-none source_content_digest must not be consumable
FAIL: test_support_with_absent_or_empty_source_content_digest_cannot_pass (...) (variant='key-empty')
AssertionError: True is not false : a support record with a key-empty source_content_digest must not be consumable
FAIL: test_support_without_c2_binding_entry_cannot_pass (...)
AssertionError: True is not false : a support record with no C2 byte-bound entry is structural only and cannot PASS
```

Representative full traceback (the (a) flagship):

```
======================================================================
FAIL: test_cross_source_support_with_colliding_refinement_id_cannot_pass (tests.gate3.test_gen2_r2_evidence_qc_identity.TestGen2R2ByteSourceIdentity.test_cross_source_support_with_colliding_refinement_id_cannot_pass)
BLOCKER-4(a): a record bound to a DIFFERENT byte source sharing one ``refinement_id``.
----------------------------------------------------------------------
Traceback (most recent call last):
  File ".../tests/gate3/test_gen2_r2_evidence_qc_identity.py", line 175, in test_cross_source_support_with_colliding_refinement_id_cannot_pass
    self.assertFalse(
        may_consume_for_pass(p.r_b, p.att, source_content_digest=p.digest_a),
        "a support record bound to a different byte source than the attestation must not be "
        "admissibly consumable for a technical PASS (FR-06 wrong-digest fail-closed)",
    )
AssertionError: True is not false : a support record bound to a different byte source than the attestation must not be admissibly consumable for a technical PASS (FR-06 wrong-digest fail-closed)
```

The five tests that pass on the base are the intended controls (both honest positive controls, the
honest-chain anchor, and the two already-closed attestation/stream locks); the nine failures are
exactly the seven negative tests (one carries three sub-tests).

## 5. Adversarial variants (beyond the reported ones)

| Variant | Construction | Base result | Verdict |
| --- | --- | --- | --- |
| explicit `source_content_digest` keyword omitted | cross-source record, report built without the keyword so `_consumed_digest()` falls back to `named_input_digest` | `PASS` | **REPRODUCED** (seam is not keyword-dependent) |
| `evidence_class="MATCHED"` cross-source | honest B-bound record reclassified `MATCHED` | `PASS` | **REPRODUCED** — the class is legitimately admitted, the bytes are not checked |
| record digest matches the report but byte authority names absent bytes | C2 entry's `byte_authority.container_path` set to `/nonexistent/...` | `is_binding_eligible=False`, predicate `True`, `QC PASS` | **REPRODUCED** — digest equality alone would not close this |
| `source_content_digest` key deleted / `None` / `""` | three sub-variants on the honest record | all `PASS` | **REPRODUCED** |
| no `C2_named_byte_binding` entry at all | entry removed from `validation_results` | `is_binding_eligible=False`, predicate `True`, `QC PASS` | **REPRODUCED** |
| `binding_eligible=false` flag only, authority intact | flag set on an otherwise honest record | predicate `True`, `QC PASS` | OBSERVED (flag is decorative). **Not** turned into a test: a byte-authority-consulting fix that re-measures would still admit it, so asserting refusal would over-constrain a valid fix. |
| attestation observation names a different source digest (both declared and measured = B while `named_input_digest` = A) | deep-copied attestation | `BLOCKED` | **NOT_REPRODUCED** — already closed by `qc.py:23-33` |
| observation `measured_source_digest` = B while `declared_source_digest` = A | deep-copied attestation | `BLOCKED` via `verify.observation_identity_errors` | **NOT_REPRODUCED** |
| attestation `named_input_digest` swapped to B while its `named_inputs` bytes are A | deep-copied attestation | `BLOCKED` (FR-06 re-hash) | **NOT_REPRODUCED** |
| support declares a different stream (`stream_index=1`) under the shared key | honest record with one field changed | `BLOCKED` | **NOT_REPRODUCED** — the coverage key and the consumer *are* stream-sensitive; only the byte-source dimension is open. A natural refinement collision across two different stream indices is impossible because `stream_index` is in the key preimage; the exact statement that reproduces is "two different byte sources at the *same* stream index collide". |

These already-closed cases are locked as permanent controls inside the new module so a later edit
cannot silently reopen them.

## 6. Positive controls inside the new module (must stay green; a blanket refusal cannot satisfy them)

- `test_honest_fully_verified_support_still_passes` — honest `MEASURED` support PASSes with the
  explicit digest **and** with the digest left to the attestation (`FR-14` "fully verified support
  can").
- `test_honest_multi_subject_support_still_passes` — two honest subjects of one byte source both
  remain consumable.
- `test_honest_matched_support_still_passes` — a `MATCHED` deterministic replayable support of the
  **same** bytes still PASSes (the class may not be blanket-refused).
- `test_honest_chain_verifier_and_self_check_still_pass` — the honest chain's `run_verification`
  attestation is `AGREE`, `mandatory_checks_passed` is `True`, `verification_verdict == "PASS"`,
  and the honest record is `is_binding_eligible`/`may_consume_for_binding`/`is_structurally_eligible`.

## 7. Over-rejection assessment for a byte-source-aware fix

A DIGEST-ONLY guard can close the collision but not the "absent byte authority" variant (§5 row 3).
A guard that additionally requires `may_consume_for_binding(record)` for **every** support item
over-rejects: `is_structurally_eligible` requires `evidence_class == "MEASURED"`
(`refinement.py:193`), so it would break the authoritative FR-14 positive control
`test_matched_deterministic_replayable_support_is_admissible`
(`tests/gate3/test_fr14_technical_qc_coverage.py:277-294`), which the contract explicitly admits
("the frozen predicate admits MEASURED and MATCHED"). The proposed direction below is therefore
conditional on the evidence class.

Empirical check (no repository file modified): the candidate predicate was injected **in memory**
(a `/tmp` runner patching `gate3.evidence.may_consume_for_pass` before `gate3.qc` and the test
modules import it) and the whole gate3 suite plus the new module was run:

```
$ PYTHONPATH=src:. python3 /tmp/r2probe/simulate_fix.py
...
Ran 500 tests in 2.798s

OK (skipped=1)
PATCHED-SUITE ran=500 failures=0 errors=0 skipped=1
```

500 = 486 pre-existing + 14 new. So under that candidate the entire existing FR-14/FR-06/FR-15/
FX-04/evidence/QC surface stays green while all seven RED tests go green. The specific existing
tests exercised as controls in that run include: `test_fr14_technical_qc_coverage` (all positive
and negative controls), `test_fr15_full_chain`, `test_fx04_qc_identity_seam`,
`test_fr06_verifier_attestation`, `test_qc`, `test_evidence`, `test_fr01_source_authority`,
`test_fx02_authoritative_binding`, `test_fr11_plan_chain`, `test_fr03_tail_state`,
`test_fr02_presentation_ordinal`, `test_m3_end_to_end`, `test_schemas`,
`test_fr10_appendix_a_conformance`. No currently-honest FR-14/FR-15 path was over-rejected.

Residual risk that the simulation cannot rule out (recorded, not asserted): the candidate requires
`is_binding_eligible` for every `MEASURED` support item, i.e. re-measurable byte authority. A future
legitimately-`MEASURED` support record that does not carry a C2 byte-bound entry (for example a
non-source-native measurement consumed as technical support) would be refused fail-closed. No such
record exists anywhere in the current tree or test suite; if one is introduced, its authority must
be defined explicitly rather than inherited from the shared coverage key.

## 8. PROPOSED GREEN DIRECTION (not performed)

**Files it would touch:** `src/gate3/evidence.py` (the consumption predicate only). Optionally
`src/gate3/refinement.py` for content-addressing the key (second, independent hardening; not
required if the predicate compares digests).

**Minimal predicate change** — in `evidence.py::may_consume_for_pass`, before the existing
conjunction:

1. fail closed unless `r` and `a` are objects;
2. require `isinstance(r.get("source_content_digest"), str) and r["source_content_digest"]` truthy;
3. resolve `expected = source_content_digest if source_content_digest is not None else a.get("named_input_digest")`
   and fail closed unless `expected` is a non-empty string and `r["source_content_digest"] == expected`
   (this compares the record's **own** byte identity with the digest the item is admissible under,
   which is the missing R2-A comparison);
4. if `r.get("evidence_class") == "MEASURED"`, additionally require `may_consume_for_binding(r)`
   (the FR-01 authoritative, re-measuring predicate) so a stripped/unreachable byte authority cannot
   be consumed; keep the `MATCHED` branch free of the `is_structurally_eligible` MEASURED-only
   requirement so that the FR-14 MATCHED positive control keeps passing;
5. keep the existing `attestation_covers` / `agreement` / `independent_of_producer` /
   `_stream_binding_ok` conjunction unchanged.

**Optional key hardening** — include `source_content_digest` (and the byte-authority reference) in
the `refinement.py:317/334` derivation preimage so the coverage key is content-addressed. This is
defence in depth: the predicate change alone already refuses the foreign record. Note it changes
every derived `refinement_id`, so it must be sequenced with any test or artifact that pins one; no
test at this SHA hard-codes a derived id (the only literal `ref_...` ids in tests are forged records
in `test_fx02_authoritative_binding.py`).

**Over-rejection risk:** see §7. The only behavioural widening is that a `MEASURED` support item
without re-measurable byte authority is now refused; that is exactly the FR-01/FR-14 standard, and
the in-memory simulation shows zero regressions across the existing 486-test suite.

**NOT performed in this lane:** no line of `src/gate3/evidence.py`, `src/gate3/qc.py`,
`src/gate3/refinement.py`, any schema, script, or existing test was edited. The proposal above is
advisory for the GREEN lane / root.

## 9. NOT_OBSERVED / limitations

- No real archive/media, no provider/cloud/model execution, no FFmpeg/ffprobe, no target-Mac runtime
  measurement, no RT-01–RT-04 matrix. All evidence is synthetic in-repo fixtures.
- The over-rejection check is an **in-memory monkeypatch simulation**, not a committed GREEN
  implementation, because this lane is RED-only and must not modify production code. It faithfully
  exercises the production QC entry point (`QCReport.status`) and the public predicate, but it is
  not itself a committed fix.
- `qc.py:23-33` continues to verify only the observation's digest/stream and the record's
  `stream_index`; that layer is already closed for the cases probed in §5 but remains a second,
  non-content-addressed seam if the predicate is not hardened.
- The `refinement_id` collision was demonstrated between `cfr_4s_shape` and `revision_reencode`.
  Whether other fixture pairs also collide was not exhaustively enumerated; any pair with identical
  `attempt_id:source_revision_id:stream_index:start:end:time_domain` collides by construction.
- `mandatory_checks_passed`/`verify.py` were exercised only as honest-path controls; this lane did
  not re-audit FR-06's other acceptance rows (already covered by `test_fr06_verifier_attestation.py`).

## 10. Files created and handoff

- `tests/gate3/test_gen2_r2_evidence_qc_identity.py` — 14 tests: 7 negative RED regressions
  (9 failing assertions on the unfixed base), 2 already-closed locks, 5 positive/control tests.
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/lanes/R2-evidence-qc.md` —
  this memo.
- head SHA: the **lane content commit** that introduces both deliverables is
  `5f03348a823e645f2809819adb6a76a441459560` (`gen2(r2): RED evidence/QC identity verification`).
  The branch tip is the memo-only finalization commit that records this value; its SHA is reported
  in the lane handoff (a commit cannot contain its own hash). Base SHA remains
  `6a38c5522ccac6c385bbcd567aa08633c4d94f26`.

**Verdict: BLOCKER-4 is CONFIRMED and fully REPRODUCED at `6a38c5522ccac6c385bbcd567aa08633c4d94f26`
for both reported consequences plus five additional adversarial variants; every claimed-positive
control remains green.**
