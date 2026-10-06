# H3-A07 exact candidate feature verification

- Task: `H3-A07-EXACT-CANDIDATE-FEATURE-VERIFICATION`
- Status: `VERIFIED_FAIL` (feature-level Important finding; no repair authorized)
- Requested executor policy: `LUNA`, reasoning `medium`; reviewer was dispatched as `gpt-6-luna`, `medium`. Effective root-session model metadata was not exposed.
- Base: `1d53b3ece46c93bb02dac64298087b55febd30cb`
- Candidate: `90af719c6c7de590331ebe7e62e924d8580b34c8`
- Candidate tree: `9fc7ed5359378a774164a541b6fdf3363c0f3c34`
- Frozen core: `h3-a07-core-v1.0.0`, SHA-256 `999d100bcb7f79e9f4f3d1335944cfe3ffad8f2b59bf9cfc1f65334560699ce7`

## Git identity and evidence binding

Candidate SHA/tree matched. Candidate parent and merge-base to base both equal the supplied BASE_SHA. The base-to-candidate change is exactly the expected seven paths. Candidate-to-Task12-evidence head `52c31176f59ee9b516d2ded0b16a6590b7b207f8` is 44 paths, all under `.orchestration/remaining-work/runs/H3-A07/task12-verification/`; no product/test path changes occur in that range.

Task12 barrier and receipts bind to the candidate generation, SHA, and tree. The task11 candidate-equivalence record reports no product/test delta from its evidence head. Accepted aggregate attempt 3 binds A–D accepted receipts plus SHARD-E attempt 2, and the attempt-4 handoff binds the aggregate path/digest, candidate identity, and no open problems. Product/test manifest is 92 rows, aggregate digest `36b200decb18f5c84c5503fb07e92d674d74927d94f9ec2f47430aa04e759fc6`.

Five consumed contract blobs were re-resolved from their recorded source refs and match exactly:

- `canonical_contracts`: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- `gate0_rev18_plan_v7`: `aad90adfedd616eee25b8302ce4f937130462bd6`
- `gate0_projection_successor_spec`: `d3d7a4611e375317e651049bceb345fe0d879744`
- `gate0_projection_successor_plan`: `5770a349b2b052e201d9c49b78092cb41bb38d39`
- `gate0_task4_successor_amendment`: `bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96`

## Fresh exact-candidate checks

Commands ran from the isolated worktree at the candidate SHA. The existing `.venv-gate0` pytest executable in the original checkout was reused; no packages were installed or downloaded.

- Focused boundary/projection/seal tests: `320 passed`.
- Constants and frozen successor interface test: `38 passed`.
- Broad `tests/gate0/unit`: `1560 passed`.
- `git diff --check BASE_SHA CANDIDATE_SHA`: pass.
- Exact changed-path audit: pass, seven paths.
- Python AST parse over `src/gate0/feasibility` and `tests/gate0/unit`: pass, 91 files.

## Feature review

Read-only review of exactly the candidate against the frozen core found one Important false-green risk:

- `tests/gate0/unit/test_evidence_projection.py:1262`, `test_projection_fixture_does_not_supply_expected_values_to_verifier`: the test flips one byte of `executable`, but only checks that the bytes differ and validates unrelated fixture shape plus the frozen expected literal. It never sends original or mutated input through capture, projection, or verification. Thus the named regression oracle does not prove that fixture input is independent of verifier expectations or that mutation changes the verified behavior. This is an unmet Task 11 core requirement and prevents VERIFIED_PASS.

Review strengths: manifest serialization/digest is checked against independent literals; malformed identity members are rejected; seal tests cover old-signature rejection, copied capability refusal, single-use handoff, and path delta; contract/core pins are explicit.

## SHARD-E accounting adjudication

Disposition: `A_HARMLESS_BOOKKEEPING_DEFECT`.

The accepted SHARD-E attempt-2 receipt contains 11 named check entries: 10 values are `PASS`; `open_blocking_problems` is `NONE`. It records `checks_passed=10`, `checks_total=11`, `checks_failed=0`. The single non-PASS value represents the zero-open-problems success state, not a failed substantive check. The check map and referenced receipts/evidence support each named substantive result; aggregate attempt 3 binds this exact receipt digest. I found no substantive evidence ambiguity from this off-by-one-style accounting summary. Historical Task12 evidence was not changed.

## Disposition

- Problems: `IMPORTANT-FG02-FIXTURE-INDEPENDENCE` at `tests/gate0/unit/test_evidence_projection.py:1262`.
- Contract deltas: none observed.
- Candidate/product/test files: unchanged.
- Controller/A07 adoption/Gate promotion: not performed.
- Unlocks: none; VERIFIED_PASS is withheld.
- Next action: authorized BUILD/REPAIR lane should correct the FG02 oracle, then submit a new exact candidate for fresh verification.
