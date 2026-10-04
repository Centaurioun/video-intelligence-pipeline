# Task 3 test efficacy review

Run/lane: `run-20260927-g0r/task3-test-efficacy`
Base/head reviewed: `bdb0d89c07d2e44059599eae0b3b7c164a12e182`
Scope: review only; no product edits.

## Verdict

**CONDITIONAL / needs test-hardening before treating the suite as an
independent efficacy proof.** The normal Task-3 runtime file collects the
expected 48 nodes (`pytest --collect-only`), and the ordinary run is green
(48 passed). The construction records do not carry expectation fields and the
executor does not receive `StableCensusExpectation`; CENSUS-19 actions are
fresh and individually invoke the governing call. Those are genuine controls.

Two concrete false-green risks remain.

## Findings

1. **High — Python optimization removes every oracle assertion.**
   `tests/gate0/unit/test_evidence_runtime.py` is assertion-driven throughout,
   including the independent enumeration and mutation checks. Running the
   exact focused command with the project environment gave:

   ```text
   normal:    48 passed in 0.11s
   optimized: 48 passed in 0.11s
   warning: assertions not in test modules ... are not executed ... python -O
   ```

   This is a direct false-green execution mode: a broken implementation can
   report the same pass count when Python is launched with `PYTHONOPTIMIZE=1`.
   The frozen task does not state that optimized execution is prohibited. Add
   an explicit test-session guard (or repository test command contract) that
   rejects optimization, and record the guard in the implementation receipt.

2. **Medium — CENSUS-20 does not observe the return value of its declared
   governing serializer.** `tests/gate0/unit/evidence_dag_fixtures.py:1691-1702`
   calls `capture_stable_census`, then calls
   `serialize_native_manifest(result)`, but discards the serializer return and
   returns the capture result. `_case_trace` at `:1681-1683` checks
   `result.native_manifest_bytes`, which was populated by the earlier internal
   serializer call in production (`src/...evidence_runtime.py:470-475`).
   A mutation that makes the explicit CENSUS-20 serializer call return
   arbitrary bytes therefore still compares green. Reproduction (without
   workspace edits): monkeypatching `rt.serialize_native_manifest` to return
   `b"garbage"` produced `success=True` and the expected CENSUS-20 comparison.
   The executor should retain and observe the explicit governing return bytes,
   while the CENSUS-20 observer should inspect those bytes directly and verify
   their digest/absence properties.

## Controls verified

- The plan's Task-3 construction table enumerates CENSUS-01..21, with four
  independent CENSUS-19 subactions; the test file's parametrization expands to
  48 collected nodes, matching its stated `36 + 4 + 4 + 4` inventory.
- `execute_stable_census_construction` validates construction metadata against
  the plan and its public wrapper has no expectation parameter.
- `_run_subaction` installs the observer around the real production call and
  records classifier probes; the CENSUS-19 cheat falsifier rejects no-op,
  synthesized-trace, omitted-call, no-mutation, combined-mutation, and reused-
  fixture cheats.
- The direct Census-A/B tests independently inspect enumeration counts,
  lstat-before-readlink ordering, source-byte ownership, and native digest
  stability.

No Task-3 product change is proposed in this lane. The two findings are
test/verification hardening items for the parent disposition.
