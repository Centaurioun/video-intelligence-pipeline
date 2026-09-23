# Task 1 review — measured real-source probe

run_id=run-20260921-real-source-fvs-integration-implementation
lane_id=review-task1
task=Review Task 1 measured local ffprobe/source-identity probe
model=gpt-5.6-luna
reasoning=medium

repository_root=/Users/yusuf/.codex/worktrees/real-fvs-review-task1/video-intelligence-pipeline
base_sha=bdb9c42079c9d45a8757e3bde1b95a250b4474da
review_head=277d8399cf1979e473beb07bae8fa3680af2e5f7
write_mode=REVIEW_ONLY
changed_product_paths=src/vip_fvs/real_source_probe.py,src/vip_fvs/source_adapter.py

## Summary

The focused probe and source-adapter regression tests pass, and the implementation
is clear and small. It correctly uses an argv list with `shell=False`, rejects
URL-like source locators, captures source SHA-256/byte count, validates a single
or explicitly selected video stream and positive rational time base, retains raw
and canonical JSON sidecars, and exposes an explicit post-probe mutation check.

The lane is **NEEDS_WORK** because the implementation currently violates the
approved local-only/provenance contract at three load-bearing boundaries. The
tests do not cover these gaps, so their green result is not sufficient for
integration acceptance.

## Findings

### BLOCKING_HARD_BOUNDARY — implicit executable discovery

`src/vip_fvs/real_source_probe.py:118-122` gives `executable` the default
`"ffprobe"`, and line 145 passes that bare name to `subprocess.run`. This lets
the process resolve an arbitrary executable through the ambient `PATH`. The
approved design requires a configured local executable and explicitly forbids
implicit executable discovery (design §6, lines 110–116); the implementation
plan also gives the caller a required `probe_executable: Path`.

Why it matters: a changed PATH or untrusted launch environment can select a
different binary, while the resulting probe is still accepted as measured
evidence. That breaks the local tool-boundary and makes the evidence
non-reproducible.

Suggestion: remove the default, require an explicit executable path, reject
non-local/protocol locators, and validate the configured file/tool identity
before invocation. Add a regression asserting omission or a bare PATH name is
refused and that the recorded invocation uses the configured executable.

### BLOCKING_HARD_BOUNDARY — source/policy identity is optional or fabricated

`src/vip_fvs/real_source_probe.py:124-125` defaults
`source_revision_id` to `"unassigned"` and `policy_identity` to `None`. The
approved interface requires both identities, and the design requires an opaque
source revision plus policy/authorization identity on every binding. A caller
can therefore obtain a seemingly valid `RealSourceProbeBinding` without an
authorized source revision or policy reference.

Why it matters: downstream review/refinement artifacts can bind only to the
SHA/path and accidentally lose the authorization and custody context that
controls whether processing is allowed. `source_revision_id="unassigned"` is
not a measured identity and should not be silently accepted.

Suggestion: make both arguments required non-empty validated values (or accept
an already validated authorization object), and fail closed before probing when
either is absent. Test that missing/empty revision or policy identity cannot
produce a binding.

### BLOCKING_FUNCTIONAL — post-probe source rehash is before artifact publication

The implementation re-reads and compares the source at lines 172–174, then
writes the raw/canonical evidence at lines 178–184 and returns the binding.
The approved plan requires hashing before and after artifact creation, and the
design says every load-bearing boundary re-reads SHA and byte count. A source
mutation during `mkdir`/`write_bytes` can therefore leave a returned binding
whose recorded SHA is stale while its probe sidecars were produced from the
earlier observation.

Why it matters: later consumers can accept a binding that no longer identifies
the bytes actually present at the stage boundary; the failure is not
fail-closed and no quarantine/invalidation event is emitted.

Suggestion: publish raw/canonical evidence atomically, rehash and compare after
publication (including byte count), and refuse/quarantine the dependent
artifacts on mismatch. Add a test seam that mutates the source during artifact
publication and expects `SOURCE_DIGEST_MISMATCH` with no accepted binding.

## Deferred hardening / non-blocking observations

### DEFERRED_HARDENING — incomplete probe provenance and raw-artifact identity

The approved design calls for tool identity/version and invocation configuration
alongside the canonical payload and digest. `RealSourceProbeBinding` retains
only the canonical digest and artifact paths; it does not retain tool identity,
argv/configuration digest, or a digest for the exact raw stdout. Also, the
artifact directory is keyed only by the canonical digest (`:176-183`), so two
raw JSON byte streams with the same parsed payload can overwrite the same raw
sidecar. Add explicit provenance fields and immutable raw/canonical artifact
addressing before relying on these records for independent replay. This is
important, but can be handled with the next evidence-schema integration if the
parent keeps Task 1 narrowly bounded.

### DEFERRED_HARDENING — persistence failure/atomicity handling

`mkdir`/`write_bytes` errors propagate as raw `OSError`, and the two sidecars are
written independently. A disk or permission failure can leave a partial probe
artifact without a named refusal. Consider atomic temporary writes and a
fail-closed `ProbeFailure`/quarantine path in the artifact persistence layer.

## Verification evidence

- `PYTHONPATH=src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_real_source_probe.py tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py -q`
  → **13 passed**.
- `PYTHONPATH=src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest experiments/persistent_local_index/tests/test_media_pts.py tests/vip_fvs/unit/test_source_adapter.py -q`
  → **8 passed, 10 skipped**.
- `py_compile` for the changed implementation/tests → **PASS**.
- `git diff --check` against the review base reports an unrelated pre-existing
  blank line at EOF in `lanes/n-preview-analysis.md`; no whitespace issue was
  introduced by the Task 1 product files.

## Verdict

`NEEDS_WORK`: do not integrate Task 1 until the three blocking findings are
resolved and their regression tests pass. The existing focused tests are a good
baseline and should be retained; the implementation's synthetic runner seam
did not invoke real media, models, providers, or network activity during this
review.

status=COMPLETE
verdict=NEEDS_WORK
blockers=3 blocking findings; focused tests pass but do not cover them
