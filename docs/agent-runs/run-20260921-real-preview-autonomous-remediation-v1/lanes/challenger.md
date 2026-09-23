# Real-preview autonomous remediation — challenger memo

## Identity and mandatory preflight

run_id=run-20260921-real-preview-autonomous-remediation-v1
lane_id=challenger
task=independent challenge of pasted goal, current implementation, and diagnostic package
model=gpt-5.6-luna
reasoning=medium
repository_root=/private/tmp/remediation-challenger
worktree_path=/private/tmp/remediation-challenger
branch=agent/run-20260921-real-preview-autonomous-remediation-v1/challenger
base_sha=e31db3e1a88d5e97ca77e3f48166ee9611d2182a
head_sha=e31db3e1a88d5e97ca77e3f48166ee9611d2182a
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/lanes/challenger.md

The preflight passed: this is an isolated non-main lane, the observed head
matches the assigned base, and the only substantive write is this unique memo.
No real source, provider, network, model, export, or production path was
accessed.

## Evidence inspected

- `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/ledger.md`
- `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/controller/cold-synthesis-challenge.md`
- `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/controller/six-cycle-convergence-review.md`
- `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/synthesis/diagnostic-synthesis.md`
- `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/synthesis/contradictions.md`
- `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/synthesis/unresolved-questions.md`
- `docs/agent-runs/run-20260921-preview-debug-v1/preview-v2-execution-failure.md`
- `docs/agent-runs/run-20260921-real-source-fvs-acceptance/editorial-acceptance-evidence.md`
- `src/vip_fvs/local_preview.py`, `src/vip_fvs/real_preview_verifier.py`,
  `src/vip_fvs/real_preview_receipt.py`, `src/vip_fvs/real_source_probe.py`,
  `src/vip_fvs/cli.py`
- `tests/vip_fvs/integration/test_real_preview_cli.py`
- `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`

## Findings

### BLOCKING — the current ledger is not an attempt authorization

The run ledger calls its authority an `owner-approved local-real bounded
envelope from pasted goal`, but it does not bind a concrete, loadable
attempt-specific authorization. The ledger has no exact policy/authorization
artifact reference and digest, attempt configuration digest, output-root
identity, tool identity/configuration digest, source-probe artifact/digest,
expiry/revocation state, or derived retry relation. The remote-durability
protocol explicitly requires derived attempt configuration and authorization to
be independently digest-bound, durable, and attributable; standing authority
cannot silently widen temporal, source, or production scope.

Consequently, a controller that retries from this ledger string alone would be
an authority violation even if the pasted goal intended to permit one local
preview. Before a real attempt, the controller must materialize and validate a
fresh attempt envelope whose source, exact interval, stream, output root,
tool/configuration identity, plan/mapping/decision digests, non-production
flags, attempt id, and retry-of/failure lineage are explicit. If the goal
does not actually supply that authority, the safe outcome is
`GOAL_BLOCKED_AUTHORIZATION`; do not infer permission from the old v2 digest.

### BLOCKING — exact representability is an unresolved runtime prerequisite

The ledger declares `exact_policy=EXACT_REPRESENTABILITY` for `[35110,35120)`
at `1/600`. The implementation currently requires both endpoints to appear in
the pinned source evidence (`SOURCE_PTS_NOT_OBSERVED` otherwise) and requires
the rendered video duration to equal `end-start`. The diagnostic package also
measured that decode/filter output follows observed frame PTS and can have a
different duration for non-frame-aligned endpoints. This is a real contract
decision, not a mechanical validation tweak.

The safe real-attempt path therefore exists only if a fresh, authoritative
source probe proves endpoint representability and the generated-media RED/GREEN
matrix covers frame-aligned, non-frame-aligned, and empty-selection cases. If
either endpoint is absent, the controller must stop as a bounded
`BLOCKED_PREREQUISITE`; it must not round, pad, synthesize frames, widen the
interval, or relax duration equality under autonomous remediation authority.

### BLOCKING — causal diagnosis is not closed and current adapter diagnostics are insufficient

The prior cold challenge and convergence review correctly separate:

- `H_temp_path`: measured synthetic FFmpeg refusal when a pre-created output
  pathname is passed without `-y`; and
- `H_v2_zero_code_invalid_output`: the unresolved hypothesis most consistent
  with the committed v2 `output_state=missing_or_invalid` detail.

`LocalPreviewAdapter` still creates an existing `mkstemp` pathname before the
FFmpeg call, so the synthetic hazard remains present. But the adapter records
only a bounded refusal string and does not persist the exact failed attempt's
argv digest, return code, stderr digest/excerpt, temporary-path existence and
byte count, or tool/runtime identity as a failure artifact. The controller
must not call the temp-path fix the v2 root cause, and must not retry real media
until a synthetic RED test captures these observations and the chosen
implementation change is independently green.

### HIGH — the green suite does not certify the adapter/tool lifecycle

The existing integration test injects a fake FFmpeg that writes bytes and a
fake FFprobe that returns a fixed stream. It does not exercise the real
adapter-to-FFmpeg/FFprobe lifecycle. Before a real retry, add bounded
adapter-bound generated-media tests for: existing versus non-existing temp
paths; nonzero refusal diagnostics; empty selection/header-only output;
frame/non-frame endpoint policy; stale-temp cleanup on every failure; final
output collision/idempotency; output probe stream/timebase/duration checks; and
receipt/verifier artifact binding. Treat the earlier synthetic green result as
`MEASURED` fixture evidence, not lifecycle certification.

### MEDIUM — probe evidence and runtime identity need explicit handoff checks

`real_source_probe.py` can persist frames/packets, but the preview CLI itself
does not invoke that source-probe boundary; `LocalPreviewAdapter` consumes a
pre-pinned evidence artifact and runs a narrower stream/format probe. A safe
attempt must verify that the evidence artifact is present, digest-valid,
source-revision/source-SHA bound, selected-stream bound, and created under the
same policy before rendering. It must also record the actual interpreter,
FFmpeg, and FFprobe identities used by the attempt. Current test evidence does
not establish the authoritative repository runtime for the reported 24-pass
synthetic suite.

## Bounded preflight required before any real operation

1. Preserve the committed v2 failure record and freeze a fresh attempt id; do
   not mutate the sealed plan, accepted decision, source interval, or source.
2. Run the deterministic/static checks and synthetic RED/GREEN adapter matrix
   described above, including diagnostic retention and cleanup assertions.
3. Create a new digest-bound attempt authorization that references the exact
   plan/mapping/decision, source SHA/path, stream and `[35110,35120)` interval,
   `EXACT_REPRESENTABILITY`, output root, tool identities/config digest,
   non-production/non-export flags, expiry, and `retry_of` the failed attempt.
4. Validate the pinned source evidence and representability before invoking
   FFmpeg. If either endpoint is not observed, stop without a render.
5. If preflight passes, perform at most the one exact local preview permitted
   by the envelope, retaining bounded subprocess diagnostics and checking
   source immutability before/after. Any failure becomes a sealed failed
   attempt; it is not silently retried or reclassified.

## Verdict

`CONDITIONAL_SAFE_PATH; CURRENTLY_BLOCKED_PRE_REAL_ATTEMPT`

The diagnostic package is converged enough to support a bounded synthetic
remediation, but not enough to justify a real retry from the current ledger.
The two causal hypotheses must remain separate, exact representability must be
resolved under the existing policy, and attempt-specific authority plus
adapter-bound lifecycle evidence must exist first. No source/code change was
made in this lane.

## Checks run

- `git status --short --branch` and `git rev-parse HEAD`: clean isolated lane at
  the assigned base before memo creation.
- Targeted `sed`/`rg` reads of the files listed above: completed.
- No test, probe, FFmpeg/FFprobe invocation, source read, or network operation
  was run.

candidate_files_changed=NONE
real_media_accessed=NO
provider_network_model_activity=NO
unresolved=exact pasted-goal envelope contents and endpoint representability are NOT_OBSERVED here
