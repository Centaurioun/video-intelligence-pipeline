# Task 6 analysis — separately authorized local preview adapter

## Preflight

```text
run_id=run-20260921-real-source-fvs-integration-implementation
lane_id=task6-analysis
task=define LocalPreviewAdapter authorization/refusal/timing/argv/atomic-output/source-hash contract and focused tests
executor=Codex
effective_model=gpt-5.6-luna
effective_reasoning=medium
repository_root=/Users/yusuf/.codex/worktrees/real-fvs-task6-analysis/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-task6-analysis/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/task6-analysis
base_sha=fe1661e4894f67297bf3cc52832cfb924ecee099
head_sha=fe1661e4894f67297bf3cc52832cfb924ecee099
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/task6-analysis.md
real_media/provider/model/network_activity=NO
dependency_installation=NO
```

`git status --short --branch` was clean at preflight and the observed HEAD
matched the assigned base. No source media was opened, no ffprobe/ffmpeg was
run, and no provider, model, network, or dependency activity was performed.

## Authority and existing seam

The approved packet and implementation plan assign Task 6 exclusively to
`src/vip_fvs/local_preview.py`, with focused unit and integration tests. The
adapter consumes the complete persisted `RealPlanArtifacts` set and a separate
`PreviewAuthorization`; it must not recover authority from
`EditPlanRevision.to_record()` because that projection contains placement IDs,
not typed placement records. The approved call shape is:

```python
LocalPreviewAdapter.render_preview(
    artifacts: RealPlanArtifacts,
    *, authorization: PreviewAuthorization,
    source_path: Path, output_root: Path,
    ffprobe_executable: Path, ffmpeg_executable: Path,
    timeout_seconds: float,
) -> PreviewArtifact
```

`src/gate3/render_adapter.py` is a synthetic marker renderer. Its checked
admission and output-byte attribution are useful patterns, but it must remain
unchanged and must never be an alias, mode flag, fallback, or implementation
dependency of the real preview adapter. The preview remains local,
non-production, and export-ineligible; creation of a preview does not create
`VISUALLY_OBSERVED` or `AUDIO_OBSERVED` evidence without human inspection.

## Proposed closed contract

### Authorization and refusal boundary

`PreviewAuthorization` should be an immutable, closed, digest-bound record with
at least: authorization/policy IDs and digest, scope exactly
`NON_PRODUCTION_PREVIEW`, issue/expiry/revocation state, exact plan digest,
source revision ID and source SHA-256, placement digest, mapping digest,
selected stream index, allowed output root, and bounded timeout/output/interval
limits. It should include `production_eligible=False` and
`export_eligible=False`; any caller attempt to set either true is refused.

Admission must validate the complete `RealPlanArtifacts` (typed plan,
placement, mapping, projected decision, and retained digests), then exact-match
the authorization's plan/source/placement/mapping pins. Refuse before any
subprocess or source decode on absent, malformed, expired, revoked, wrong-scope,
stale, or digest-mismatched authorization. Refuse production/export scope,
protected/archive scope, unsupported artifact types, path traversal/output-root
escape, source URL/protocol locators, source path mismatch, ambiguous stream,
non-`source_pts` or wrong timing-domain placement, semantic/FPS-derived bounds,
caller filters/options, and missing tool identities. Stable reason labels are
needed for later CLI integration (`MISSING_AUTHORIZATION`, `STALE`,
`INVALID_SCOPE`, `PATH_ESCAPE`, `SOURCE_DIGEST_MISMATCH`,
`AMBIGUOUS_STREAM`, `INVALID_TIMING_DOMAIN`, `UNSUPPORTED_OPTIONS`).

The source is opened read-only and never overwritten. The adapter must not
accept arbitrary source paths merely because they are inside the output root;
source and output roles are distinct and output must be a new path.

### Timing and mapping

Only the retained measured source-native refinement may authorize timing. The
input interval is integer presentation PTS with an exact rational timebase and
half-open `[start,end)` semantics, bound to the selected video stream and source
SHA. Semantic seconds, nominal FPS, proxy/timeline coordinates, decode-order
DTS, and display timestamps are non-authoritative and must be rejected.

Before rendering, run a bounded argv-only ffprobe against the named source and
verify the selected stream/timebase and source digest. Build the allowlisted
trim path from integer PTS plus the exact rational timebase; do not multiply
seconds by FPS or accept caller-provided filter expressions. For VFR/B-frame
media, presentation-order PTS governs. Recheck source bytes/hash after the
tool exits; a mutation fails closed and the output is not accepted.

The generated file is in a new `rendered_output` coordinate domain. Do not
assume identity mapping from source to output simply because duration appears
equal: output probe timing and source-to-output mapping must be measured and
retained, or the mapping state remains `NOT_OBSERVED` and no frame/cut claim is
made. This preview artifact is a visualization/materialization receipt, not
production render authority.

### Tool, argv, and atomic-output boundary

Use configured executable paths whose version and SHA-256 are recorded. Invoke
`ffprobe`/`ffmpeg` with explicit argv arrays and a bounded timeout, stderr, and
output-byte limit; no shell, URL/network protocol, environment bypass, user
filters, arbitrary extra options, provider SDK, model loader, or scheduler.
Tests should inject a subprocess runner/clock rather than execute a real tool.
The command should contain only the adapter's fixed allowlisted options, source
path, selected stream, measured timing arguments, and temporary output path.

Write to a temporary sibling under the authorized output root. Publish only
after successful exit, nonempty output, output probe success, and output byte
count/SHA-256 measured from the actual bytes written; atomically replace the
new final path. Never overwrite source or an existing authoritative artifact.
On timeout, nonzero exit, probe failure, digest mismatch, or interrupted write,
remove/quarantine only the unaccepted temporary output and emit no successful
preview artifact.

`PreviewArtifact` should retain output path, output bytes/SHA, source-before and
source-after SHA/byte counts, source revision/stream/timebase, plan/placement/
mapping/authorization refs and digests, exact argv/config digest, executable
identity/version, mapping/probe evidence refs, attempt/run identity, and hard
negative flags `production_eligible=False`, `export_eligible=False`. It must
not include synthetic-suite/M3 claimability fields or unearned visual/audio
evidence.

## Focused tests required before acceptance

`tests/vip_fvs/unit/test_local_preview.py` should cover refusal before tool call
for missing/stale/expired/revoked authorization, production/export scope,
wrong plan/source/placement/mapping digest, source URL/protocol, path escape,
ambiguous stream, wrong timing domain, semantic/non-integer/FPS-derived
intervals, arbitrary filters/options, source overwrite, and export-eligible
plans. Assert the injected runner was not called for every refusal.

`tests/vip_fvs/integration/test_local_preview.py` should use only generated
local CFR/VFR/B-frame-shaped fixtures and injected subprocess/probe seams. The
positive case must assert explicit argv-only ffprobe/ffmpeg, selected stream,
measured timebase, rational PTS-derived half-open bounds, source hash before
and after, atomic sibling publication, actual output byte/SHA attribution, and
all non-production flags. Additional cases must cover source mutation during
execution, failed/partial/empty output, timeout/byte cap, output probe or
mapping failure, fresh-process artifact readback, and same-digest idempotent
resume versus stale plan/authorization refusal.

Minimum discriminating fixture set: one CFR stream, one nonuniform VFR stream,
one non-zero-origin or B-frame presentation-order case, one ambiguous/malformed
stream case, and one two-boundary half-open interval. No protected/archive
media, provider, model download, or network operation is needed.

## Findings and disposition

- `SyntheticRenderAdapter` is synthetic-only and must remain unchanged.
- At this base there is no `LocalPreviewAdapter` or preview authorization
  implementation; preview timing/output mapping are therefore
  `NOT_OBSERVED`, not validated claims.
- Exact ffmpeg/ffprobe versions, codec/container, mapping residual tolerance,
  sandbox mechanism, retention policy, and final authorization schema remain
  `NOT_OBSERVED` and need implementation-owner decisions within the approved
  packet. They must not be guessed from the synthetic adapter.
- Task 6 is unblocked after Task 5's `RealPlanArtifacts` API is integrated,
  provided the implementation remains a distinct fail-closed adapter and uses
  synthetic/generated fixtures plus injected tools only.

## Verdict

`READY_FOR_TASK6_IMPLEMENTATION_AFTER_REAL_PLAN_INTEGRATION` — implement a
separate authorization-gated `LocalPreviewAdapter` with measured integer-PTS
timing, explicit local argv/tool identity, before/after source hashing, atomic
new-output publication, and truthful non-production receipt. No product files
or tests were changed in this review lane.

candidate_files_changed=NONE
checks=read-only inspection; no pytest run and no dependency installation
candidate_head_sha=fe1661e4894f67297bf3cc52832cfb924ecee099
memo_commit_sha=PENDING
