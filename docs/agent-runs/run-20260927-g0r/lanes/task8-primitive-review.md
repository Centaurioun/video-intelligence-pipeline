# Task 8 follow-up primitive provenance review

- Run/lane: `run-20260927-g0r/task8-primitive-review-v2`
- Mode: `REVIEW_ONLY`
- Candidate base/head reviewed: `21827d08142e97dbd6b4441d31435252b7d49eef`
- Verdict: `ACCEPTED`
- Scope: Task 8 follow-up capability-keyed primitive association and one-time consumption.

## Findings

The candidate satisfies the requested narrow follow-up:

- The measured `N4ABoundaryPrimitive` is attached only to the exact opaque
  `N4ASealCapability` registry entry created in the same handoff. The registry
  stores the exact capability object, repository context, generation, kind,
  lifecycle token, primitive, and consumed state.
- `_consume_n4a_primitive` first requires the exact capability type and passes
  `_validate_registered_handle`, which checks object identity, context identity,
  generation identity, context token, and capability lifecycle token. Forged,
  copied, stale, and cross-generation capabilities therefore fail before the
  primitive is returned.
- Successful consumption is single-use. The registry record is immediately
  rewritten with the primitive set to `None` and the consumed flag set. A replay
  fails with the existing registered-handle/replay checks and the added
  primitive-consumed guard.
- The public `N4ASealCapability` dataclass shape and existing production call
  signature are unchanged. No primitive is recomputed at the consumer.
- The new assertions are folded into the existing
  `test_same_s1_renderer_s2_signer_object_chain` node; no additional pytest
  node was added. The frozen inventory remains the recorded `105/105` expansion
  (`7 + 56 + 30 + 12`).

## Verification

- `git status --short --branch`: clean at review start; branch was at the exact
  candidate head above.
- Static inspection of the implementation and test diff: passed.
- Intended focused command:
  `PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py`
- This lane environment has no `pytest` module and no `.venv-gate0` checkout,
  so focused execution and collect-only inventory could not be rerun here.
  The previously recorded Task 8 verification in the durable orchestration
  state reports `105 passed`; this review independently confirmed the exact
  node-preserving test edit and the relevant lifecycle behavior by inspection.

## Disposition

No blocker or follow-up finding remains within the assigned Task 8 follow-up
scope. Parent should verify the candidate commit and rerun the frozen focused
test in the Goal environment before integration.
