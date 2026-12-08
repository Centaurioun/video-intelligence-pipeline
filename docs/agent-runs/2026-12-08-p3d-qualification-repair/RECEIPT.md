# P3-D Qualification Repair Receipt

- **Run/lane:** `VIP07-P3D-QUAL-REPAIR-127`
- **Base:** `d71ef2679b17b9b038704109d6ce132a826ba1ff`
- **Scope:** synthetic/model-free composed qualification only; no source, media, production, or provider execution.

## Change and result

Added a parameterized case to `tests/vip_fvs/integration/test_video_reference_qualification.py` that exercises the actual `search_by_video_reference` serving path with (a) a startup target generation incompatible with the persisted target, and (b) an incorrect server-owned admission commitment. Both refuse before P1 query encoding. The test checks the admitted-reader call count, unchanged persisted index payloads and registered reference files, and that the revision writer lock can be reacquired after refusal. The compatible fixture remains synthetic and uses no model or provider.

**Exact compatibility command (cached P3 environment):**

```sh
PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/vip07-p5-101a-compatibility-closure/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib -q \
  tests/vip_fvs/integration/test_video_reference_retrieval.py \
  tests/vip_fvs/integration/test_video_reference_qualification.py \
  tests/vip_fvs/unit/test_video_serving.py \
  tests/vip_fvs/unit/test_video_retrieval.py \
  tests/vip_fvs/integration/test_video_serving.py \
  tests/vip_fvs/integration/test_video_retrieval_persistence.py \
  tests/vip_fvs/integration/test_mcp_shared_parity.py \
  experiments/persistent_local_index/tests/test_video_persistence.py
```

**Result:** exit 0; 137 passed in 1.28s. The initial invocation without `PYTHONPATH=src:experiments` failed during conftest import (`ModuleNotFoundError: persistent_local_index`), before test collection; the rerun above supplied the repository package paths and passed. This was collection setup failure, not behavioral RED. The controller reported the same eight-module set had 135 passes on the base before this correction.

## Ruling 109 C1 and D103-P3 mapping

The subjects below use the canonical C1 names. Disposition is limited to observed synthetic/model-free tests; it is not production qualification or Architect certification.

| ID and C1 subject | Qualification evidence and disposition |
|---|---|
| D103-P3-01 — Startup-owned authority | **Partially supported.** The composed fixture uses startup-owned generation/revision/space/runtime expectations; the added incompatible-generation case refuses before snapshot read and P1 encoding. This case does not exhaustively qualify every startup-authority field or lifecycle. |
| D103-P3-02 — Ordered trust boundary | **Supported for exercised path.** Existing valid composed serving case reads one admitted snapshot before one P1 call. The added wrong-admission-commitment case is refused by the actual serving/persistence path before P1. No broader trust-boundary proof is claimed. |
| D103-P3-03 — Snapshot consistency | **Supported for exercised mutation cases.** Existing qualification cases cover scoring only the captured snapshot after mutation and refusing mutation during capture with lock/database descriptor cleanup. |
| D103-P3-04 — Singleton encoding and processor-receipt commitments | **Supported for valid fixture case.** Existing composed assertions require one query encode call with one ordered window and distinguish the query preflight processor receipt from the persisted candidate's forward-bound receipt. Broader runtime behavior is not established. |
| D103-P3-05 — Representation-matched embedding validation | **Partially supported.** The valid composed request verifies the expected two-dimensional normalized synthetic result through successful scoring. Malformed dimension, normalization, and all runtime/profile mismatch variants are not established by this supplementary suite. |
| D103-P3-06 — Private deterministic exact scoring | **Partially supported.** Captured-snapshot scoring and equal-vector parity with the text path are asserted. Exhaustive arithmetic, tie-order, and production-scale qualification are not claimed here. |
| D103-P3-07 — Separate query and candidate receipt semantics | **Supported for fixture case.** The qualification assertions require distinct query `preflight` and candidate `forward_bound` receipts and preserve separate query/candidate provenance. |
| D103-P3-08 — Candidate identity and native temporal attribution | **Supported for fixture case.** The composed result is checked against independently specified candidate generation/revision, source digest, stream, integer PTS interval, and rational timebase. This is synthetic PTS evidence only. |
| D103-P3-09 — Dense-only reference provenance | **Partially supported.** The reference result asserts exact dense score behavior in the exercised synthetic case and null RRF fields in query provenance. This does not establish every retrieval-fusion exclusion or future route. |
| D103-P3-10 — Text compatibility and provisional/admitted separation | **Partially supported.** Existing text response-shape and text/reference equal-vector parity tests pass; an incorrect admission commitment is refused before P1. No persisted provisional admission state was created or qualified, so provisional/admitted-state separation itself remains `NOT_OBSERVED`. |

## Limits and open evidence

- Empty admitted retrieval remains unsupported by the existing persistence API (`EXPECTED_COVERAGE_MUST_BE_NONEMPTY`); the existing test records this limitation without weakening admission.
- Source immutability assertions cover only registered synthetic reference files. No real media, model, provider, or production-serving operation was run.
- Ruling 127's verbatim text was not present in the checkout/current handoff supplied to this lane. No additional clause is inferred. The two supplied review findings and the exact authorized compatibility set were addressed here; any further Ruling 127 criteria remain `NOT_OBSERVED` pending its text.
- Open Problem IDs: `NOT_OBSERVED` in the supplied handoff.
