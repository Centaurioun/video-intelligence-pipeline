# INDEPENDENT CONCLUSIONS RECORDED BEFORE READING THE FREEZE ARTIFACT

Certifier C (gen2-certification-2, lane C). Subject: `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932`
(worktree tip `5cb60cf`, doc-only delta proven empty over `src/tests/schemas/scripts`).

Recorded BEFORE opening `docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN2_FREEZE.md`, so that
my verdict is independent of the remediation writers' claims. Sources used so far: the execution
contract, the execution authorization, the four AGENTS.md files, the implementation plan's
Appendix A.6, the code, and my own probes C1/C2/C3/C4/C5/C6.

## Command evidence (recorded)
- `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` -> exit 0,
  `Ran 667 tests`, `OK (skipped=1, expected failures=2)` (run 1, before the authoritative runner
  had created `docs/gate3/evidence/lease-evidence.json`); run 2 byte-identical modulo wall-clock.
- `bash scripts/run-gate3-suite.sh` -> exit 0, 73/73 modules executed, `failures: []`.
- `python3 scripts/verify-gate3.py` -> exit 0, `verify-gate3: PASS`, `agreement: AGREE`,
  `independent_of_producer: true`.
- `gate3_static_checks.py --check placeholders,scope,blob,schemas,properties,inventory,suite`
  -> exit 0, `OVERALL: PASS`.

## Probe evidence (recorded)
- C1 producer/schema/consumer: 67 checks, 2 deviations both of the same kind -> FINDING C1.
- C2 placements chain: 29/29.
- C3 full chain: 40/40.
- C4 test inventory/assertions: 27/27.
- C5 cross-lane interaction: 76/76.
- C6 scope/staleness: 34/34.

## Independent verdict (pre-freeze)
`CERT_C_VERDICT: ACCEPTABLE`, with one MINOR non-load-bearing finding (C1: `last_frame_extent` is
inert in the authoritative binding predicate) and two observations (the ICC/`artifact_id` note; the
absence of a runtime consumer for four Appendix shapes). No blocker found.

## Findings
- **F-C1 (MINOR, non-load-bearing).** In `src/gate3/refinement.py::_tail_evidence_ok` the
  authoritative predicate reads `extent_state` and `tail_measurement_ref` but never
  `last_frame_extent`. Consequence: a tail record with `last_frame_extent` removed, or with a
  contradictory numeric value, is still `is_structurally_eligible`/`is_binding_eligible`. Judged
  non-load-bearing because the honest producer always emits `None` at a tail (so absence is
  observationally identical to the honest value) and no production consumer reads the field; the
  FR-03 acceptance clause is carried by `extent_state` + `tail_measurement_ref` + the recomputed
  `uncertainty` entry, all three of which I proved load-bearing.
- **O-C1 (observation).** `QCReport.status` derives from the consumed support set and the
  attestation; `artifact_id` is not required to appear in `subject_assertion_refs`. No authority
  clause requires that binding, so this is recorded rather than raised.
- **O-C2 (observation).** `ingress_candidate`, `prerevision`, `presentation_manifest` and
  `fixture_attestation` have a producer and a normative schema but no runtime consumer in
  `src/`/`scripts/`; consumer agreement for them is N/A rather than violated.
- **O-C3 (observation, pre-existing).** `SyntheticRenderAdapter.render_plan` (unchanged from the
  gen-2 base) forwards `*args` without the `plan` it just checked, so calling it would raise
  `TypeError`. It is dead code: nothing in `src/`, `scripts/` or `tests/` calls it, and it is
  byte-identical at `6a38c552`, so it is not a regression of this generation.
- **O-C4 (observation).** `test_suite_budget.test_persisted_evidence_if_present` skips only while
  `docs/gate3/evidence/lease-evidence.json` is absent, so the suite summary is `skipped=1` before
  the authoritative runner and `skipped=0` after it. The skipTest is identical at the gen-2 base.
