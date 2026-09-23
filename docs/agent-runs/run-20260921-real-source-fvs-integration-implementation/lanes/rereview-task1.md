# Task 1 re-review — measured real-source probe

run_id=run-20260921-real-source-fvs-integration-implementation
lane_id=rereview-task1
task=Re-review Task 1 measured local ffprobe/source-identity probe after blocking-fix commit
model=gpt-5.6-luna
reasoning=medium

repository_root=/Users/yusuf/.codex/worktrees/real-fvs-rereview-task1/video-intelligence-pipeline
prior_review_head=277d8399cf1979e473beb07bae8fa3680af2e5f7
fix_commit=2b2c267cf6f3b70a90dd4b68b337d1126ee9f088
review_head=ae17aad9
write_mode=REVIEW_ONLY
changed_product_paths=src/vip_fvs/real_source_probe.py,tests/vip_fvs/unit/test_real_source_probe.py,tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py

## Summary

The three prior blocking findings are closed on the callable probe path. The
implementation now requires an explicit executable argument and rejects bare
PATH names, requires non-empty source-revision and policy identities, and
re-hashes the source after raw/canonical artifact publication before returning
a binding. The new regressions exercise all three boundaries, including a
mutation during publication. No new blocking finding was identified.

Verdict: **PASS_WITH_FOLLOWUPS** for this scoped re-review.

## Prior blocker verification

### BLOCKING_HARD_BOUNDARY — implicit executable discovery: RESOLVED

`probe_real_source()` no longer has a default executable. A bare `ffprobe`
name is rejected with `EXPLICIT_EXECUTABLE_REQUIRED`, while an explicit path is
used directly in the argv list with `shell=False`. The unit regression covers
both omission (`TypeError`) and a bare name refusal.

### BLOCKING_HARD_BOUNDARY — missing source/policy identity: RESOLVED on probe API

`source_revision_id` and `policy_identity` are now required keyword arguments
and empty/whitespace values fail closed with stable refusal reasons before
subprocess invocation. The unit regression covers both invalid identities.

### BLOCKING_FUNCTIONAL — rehash ordering around publication: RESOLVED

The source is checked before probing and again after both probe sidecars are
written. A test mutates the source while `probe-canonical.json` is published
and observes `SOURCE_DIGEST_MISMATCH`; no binding is returned. This closes the
prior stale-binding path.

## Residual observations

### 🟡 **Contract hardening: binding dataclass still permits absent policy identity**

`RealSourceProbeBinding.policy_identity` remains annotated as `str | None` with
a `None` default (`src/vip_fvs/real_source_probe.py:41`). The public
`probe_real_source()` constructor path now always requires and validates the
identity, so this is not a reopened blocker for the reviewed path. However,
callers can still manually construct a binding without policy provenance,
which conflicts with the stated invariant that every binding carries source
and authorization identity. Consider making this field a required non-optional
dataclass field before broader production use; current checked-in construction
sites already provide it.

### 💭 **Deferred persistence hardening remains from the prior review**

The source-mutation refusal occurs after sidecars have been written, so a
failed attempt can leave unquarantined probe files on disk. The binding is not
returned and no consumer in this scoped module accepts those files directly,
so this is not a blocker for the three requested fixes. Atomic temporary
writes plus explicit invalidation/quarantine would better match the repository
artifact-publication contract in a later persistence integration.

The prior raw-artifact identity/tool-runtime provenance observation also remains
deferred: the binding does not record executable version/digest, argv/config
digest, or a raw-stdout digest. This was explicitly outside the three-fix
scope and is not reopened here.

## Verification evidence

- `PYTHONPATH=src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_real_source_probe.py tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py -q`
  -> **16 passed**.
- `PYTHONPATH=src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_source_adapter.py -q`
  -> **2 passed**.
- `python3 -m py_compile` for the changed probe, adapter, and focused test files
  -> **PASS**.
- Focused `git diff --check 277d8399..HEAD` for the reviewed product/test paths
  -> **PASS**. Unrelated lane files elsewhere in the aggregate head retain
  pre-existing blank-line warnings.
- A broader service-test collection attempt was not usable at this head because
  `tests/vip_fvs/unit/test_real_source_service.py` imports the absent
  `vip_fvs.real_source_service`; this is an unrelated pending lane/module and
  does not affect the focused Task 1 probe suite.
- All execution used synthetic fixtures/injected runners only; no real archive,
  model, provider, network, or cloud activity occurred.

status=COMPLETE
verdict=PASS_WITH_FOLLOWUPS
blockers=none
