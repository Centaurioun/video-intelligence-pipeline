# Task 2 re-review — ReviewBundle post-fix certification

- run: `run-20260921-real-source-fvs-integration-implementation`
- lane: `rereview-task2`
- mode: review-only; only this memo was written
- reviewed head: `2701d066`
- prior reviewed head: `4f1d2865`
- remediation reference: `864a2e60` / `task2-review-fix`
- effective model: `gpt-5.6-luna`
- reasoning: `medium`

## Scope and verification

I re-reviewed the two prior Task 2 blockers against the post-fix
`src/vip_fvs/review_bundle.py` and the added persistence regressions:

1. runtime validation of the closed ReviewBundle schema, including nested
   types, bounded IDs, lowercase SHA-256 digests, finite numeric values,
   timebase/interval shapes, and source/refinement identity invariants;
2. concurrent publication of different immutable bundles to one target path;
3. fresh-process/readback and digest behavior covered by the focused suite.

Focused command:

```text
PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_review_bundle.py tests/vip_fvs/integration/test_review_bundle_persistence.py -q
```

Result: **21 passed**.

Additional deterministic checks:

- Repeated the two-thread different-bundle publication race for 100 rounds;
  every round produced exactly one successful publisher and one
  `different digest` refusal, and the final file remained one of the original
  two immutable winners.
- `py_compile` of `src/vip_fvs/review_bundle.py`: pass (recorded in the
  remediation memo).
- `git diff --check`: pass.
- The optional `jsonschema` package is not installed in the supplied runtime,
  so external JSON Schema execution was not available. The checked-in module’s
  equivalent closed-schema validator is the exercised runtime path, and the
  representative valid record plus malformed self-consistent records are
  covered by the 21-test suite.

## Re-review findings

### Runtime schema/type/digest/interval validation — resolved

`_validate_payload()` now validates all payload object key sets and the typed
fields before dependency or record digest calculation. In particular, malformed
values such as integer-as-string ranks, non-digest source hashes, invalid
timebases, incomplete intervals, non-finite numbers, and invalid digest casing
are rejected even when a caller recomputes both digests around the malformed
payload. `from_record()` invokes the same validation before accepting a
persisted record, so digest self-consistency cannot bypass the schema boundary.

The source/refinement revision, selected stream, timebase, and attempt identity
cross-checks are also enforced. The reviewed API continues to require
`AWAITING_EDITORIAL_DECISION`, `decision: null`, `MATCHED` non-binding candidate
evidence, measured refinement evidence, and display-only presentation.

### Concurrent no-clobber publication — resolved

`save_review_bundle()` writes and fsyncs a same-directory temporary file, then
publishes it with an exclusive hard link to the final path. A concurrent loser
loads the already-published winner, returns successfully only for the same
record digest, and raises on a different digest without replacing the target.
The final directory is fsynced after publication. The new contention regression
and the 100-round stress check observed the intended immutable behavior.

## Verdict

**PASS / ACCEPTED FOR TASK 2 RE-REVIEW.** No residual blocker or should-fix was
found in the requested schema/type/digest/interval validation or concurrent
publication scope. The prior two blockers are covered by implementation and
focused regressions. No editorial decision, plan, export, provider, or real
media execution path was introduced by this Task 2 fix.

