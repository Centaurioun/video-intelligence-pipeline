# Review Task 2 — ReviewBundle integration

## Review scope and evidence

- run: `run-20260921-real-source-fvs-integration-implementation`
- lane: `review-task2`
- base: `bdb9c42079c9d45a8757e3bde1b95a250b4474da`
- reviewed head: `4f1d2865ec7605615c6c2f5187fcd8e245ee595e`
- mode: review-only; no implementation paths modified
- approved runtime focused suite: `PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_review_bundle.py tests/vip_fvs/integration/test_review_bundle_persistence.py -q`
- focused result: **15 passed**

I checked the checked-in ReviewBundle schema, the Task 2 implementation, its unit and persistence tests, and the integration packet's immutable/no-editorial-decision contract. The normal tests cover the intended happy path, digest changes, tamper rejection, and fresh-process readback. I found two contract-level blockers not covered by those tests.

## Findings

### 🔴 **Schema enforcement: malformed typed payloads are accepted and persistable**

`src/vip_fvs/review_bundle.py:52-85` only checks nested key sets and a few enum/boolean invariants. It does not enforce the types and formats in `schemas/vip_fvs/review_bundle.json`: digest values are only checked for length, IDs are not bounded/non-empty at nested fields, numeric fields are not checked as integers/non-negative, and interval/timebase objects are not type-validated. For example, `ReviewBundle.create()` accepts `source.source_sha256=123`, `source.source_byte_count="10"`, or `candidate.rank="1"`; each can then be atomically persisted and read back. The computed record/dependency digests make these malformed values internally self-consistent, so digest checks do not catch them.

**Why:** The approved boundary is a closed schema, and downstream editorial/plan consumers rely on source identity, digest, and measured source-PTS fields being typed. Accepting a syntactically sealed but schema-invalid bundle can turn malformed timing/provenance into an apparently authoritative review input. `from_record()` repeats the same incomplete validation, so persisted bad records are not rejected on readback.

**Suggestion:** Make the runtime validator enforce the JSON schema (or an equivalent complete validator) before computing either digest. At minimum, validate all nested string/ID/digest formats, integer bounds, finite numeric values, interval/timebase object shapes, and the source/refinement cross-field identity invariants. Add negative tests that construct and reload malformed records with recomputed digests, proving that digest self-consistency cannot bypass schema validation.

### 🔴 **Atomic publication is race-prone and can overwrite a different sealed bundle**

`src/vip_fvs/review_bundle.py:190-200` performs a check-then-`os.replace`: two writers can both observe an absent target, stage different bundles, and then replace the target in sequence. The later writer silently replaces the earlier sealed bundle. The documented behavior at lines 194-195 promises refusal to overwrite a different sealed bundle, but that promise only holds for a non-concurrent caller after the target is visible.

**Why:** The ReviewBundle is explicitly immutable and persistence is an idempotent publication boundary. A concurrent retry or duplicate worker can therefore lose the first bundle and leave a valid, different digest at the same path, violating immutability and making the returned path's identity depend on timing. The current tests exercise sequential idempotency only and do not cover this race.

**Suggestion:** Use an exclusive create/link reservation for the final path (for example, publish via a no-clobber hard-link from the fsynced temporary inode, or otherwise use an OS-level `O_CREAT|O_EXCL` finalization protocol), then load/compare the winner on `EEXIST`. Ensure a losing writer removes only its own temporary file and returns success only when the existing record has the same digest; a different digest must raise without changing the target. Add a two-process/thread contention test with different bundles and assert the original winner remains unchanged.

## Editorial-decision boundary

The reviewed API has no decision mutator and `create()`/`from_record()` require exactly `AWAITING_EDITORIAL_DECISION` with `decision is None`; the focused tests passed this invariant. `payload` and `to_record()` return deep copies, so callers cannot mutate the in-memory sealed object through those accessors. No implementation path here builds a HumanDecision, plan, or export authority.

## Verdict

**REQUEST CHANGES / BLOCKED** until runtime schema validation and no-clobber concurrent publication are addressed and covered by focused regression tests. The existing 15-test focused suite is green, but it does not exercise either blocker.

