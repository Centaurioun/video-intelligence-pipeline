# Lane n-preview-analysis — Gate-3 render/preview boundary review

## Identity and preflight

```text
run_id=run-20260921-real-source-fvs-integration-implementation
lane_id=n-preview-analysis
task=Review Gate-3 render adapter; define LocalPreviewAdapter authorization, timing, tool boundary, and focused test matrix
executor=Codex
effective_model=gpt-5.6-luna
effective_reasoning=medium
repository_root=/Users/yusuf/.codex/worktrees/real-fvs-n-preview-analysis/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-n-preview-analysis/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/n-preview-analysis
base_sha=b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
head_sha=b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/n-preview-analysis.md
```

Preflight checks: `git status --short --branch` showed the assigned branch and no
changes; `git rev-parse HEAD` matched the expected base SHA; the worktree path is
the assigned isolated path and is not the canonical repository worktree. No
provider, network, model, real-media, FFmpeg, or media-decoding operation was run.

## Evidence inspected

- `src/gate3/render_adapter.py`: `SyntheticRenderAdapter` and
  `render_synthetic` admit only non-production scopes, validate integer non-empty
  intervals, resolve A.6 placement IDs only through complete A.7 records, require
  identified timeline domains, cross-bind plan identity, attribute output from
  bytes actually written, and fail closed on digest/byte-count/scope tampering.
  Its `time_domain` is `rendered_output`, but its mapping is an identity hop over
  synthetic timeline ticks. It must remain a synthetic test-harness adapter.
- `src/gate3/functional_prototype.py`: `render_media_ffmpeg` is a prototype
  harness helper, not the Gate-3 adapter. It converts already selected measured
  source PTS/timescale intervals to bounded FFmpeg trim expressions, re-encodes
  local output, and marks the result `production_eligible=False` and
  `scope=SYNTHETIC_FIXTURE`. The prototype runs this helper only for its local
  synthetic case and retains the synthetic envelope separately.
- `src/vip_fvs/coordinator.py`: the FVS coordinator currently calls
  `SyntheticRenderAdapter` and enforces `export_eligible is False`; it does not
  have a real-source preview seam.
- `docs/architecture/CANONICAL_CONTRACTS.md`: semantic, technical-window,
  matched-offset, source-PTS, source-frame, proxy, timeline, and rendered-output
  coordinates are distinct; only deterministic source-native refinement may emit
  source PTS/frame evidence; a human editorial decision is separate from
  refinement; policy decisions govern non-discovery artifacts.
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`: Gate 3 remains M1 contracted;
  protected/real-media editing and production QC are `NOT_OBSERVED` and
  unauthorized, while the synthetic functional prototype is accepted and parked.

## Review verdict

`LocalPreviewAdapter` should be a new, explicitly later-authorized adapter. It
must not be an alias, mode flag, or broadened implementation of
`SyntheticRenderAdapter`, and it must not turn a local preview into production
render/export authority. The current code provides a useful seam pattern—checked
admission, output-byte attribution, retained mapping, independent verification—
but does not authorize real-source execution.

## Proposed LocalPreviewAdapter contract (design only)

### Authorization boundary

Admission should require an owner-created, immutable policy/authorization record
whose scope is the exact source revision and one bounded preview attempt. At
minimum it should bind:

1. `authorization_id`, `policy_decision_id`, issue/expiry/revocation state,
   authority and purpose (`LOCAL_PREVIEW`);
2. exact source occurrence/revision, canonical source path/locator, source
   byte digest, selected video stream index, and custody/read-only state;
3. permitted artifact type(s) (`preview_media`, `preview_manifest`,
   `preview_mapping`, technical QC/receipt), output root, retention/deletion
   rule, and byte/duration/interval-count limits;
4. exact local tool boundary (ffmpeg/ffprobe executable identities and config
   digest), with `network_allowed=false`, provider/cloud/model execution false,
   and no export/production permission;
5. the referenced measured-refinement IDs, editorial decision/plan revision,
   mapping inputs, and an attempt/idempotency key.

Missing, expired, revoked, denied, source-digest/path mismatch, output-root
mismatch, unsupported artifact type, or a changed tool/config must reject before
opening/decoding source bytes. The existing `PilotAuthorization` is not a direct
fit: it requires decode/embed/index stages and model identity, so a preview needs
its own envelope rather than silently reusing or widening that schema.

The authorization permits local preview materialization only. It does not permit
source mutation, cloud/provider egress, model inference, archive-scale work,
human editorial approval, production export, or promotion of `VISUALLY_OBSERVED`
claims. A preview receipt must retain `production_eligible=false`,
`export_eligible=false`, and explicit `NOT_OBSERVED`/non-claims for production
render correctness and editorial acceptance.

### Timing and mapping boundary

- Input intervals must be binding-eligible Gate-3 refinement records in
  `source_pts` (or `source_frame` with its source-native basis), carrying source
  digest, selected stream, exact integer PTS/time base, endpoint semantics, and
  retained evidence/mapping references. A semantic locator, nominal FPS,
  technical window, proxy time, or timeline interval alone is not render input.
- Revalidate source bytes and re-measure the selected stream immediately before
  preview. Presentation-order PTS and the measured source time base are
  authoritative. Never compute boundaries as `seconds * nominal_fps`; preserve
  half-open `[start,end)` semantics and reject non-monotonic/ambiguous/duplicate
  boundary cases unless the Gate-3 timing owner explicitly resolves them.
- The adapter may translate measured PTS/time-base values into the local tool's
  invocation representation, but must persist the exact conversion, selected
  stream, filter/trim parameters, tool version/digest, and argv/config digest.
  Float formatting is an invocation detail, not new timing evidence.
- The output is a new `rendered_output` preview coordinate domain. Because
  re-encoding/filtering may change output PTS, do not claim an identity mapping
  merely because input and output durations look equal. Probe the output and
  retain a mapping artifact that relates each output presentation range to its
  source-PTS interval, with measured residual/precision and endpoint semantics.
  If that relation cannot be established, emit a preview artifact with mapping
  status `NOT_OBSERVED`/blocked and do not expose source-frame or cut claims.
- Multiple placements must be ordered, same-track non-overlapping, cross-bound
  checked, and bound to one plan revision and timeline domain. A preview may
  visualize an edit plan; it cannot make an otherwise ineligible plan exportable.

### Tool/process boundary

Use a narrow local subprocess wrapper around pinned, pre-authorized ffmpeg and
ffprobe paths. The wrapper should pass an explicit argv (no shell), use a bounded
temporary/output root, disable network through the execution environment, cap
runtime/output bytes, capture stderr as bounded diagnostic evidence, and record
executable version plus SHA-256. Source mounts/opens are read-only; output is a
new file and must not overwrite source or prior authoritative artifacts. User
filters, arbitrary input paths, and unbounded output destinations are outside the
adapter contract. No provider SDK, model loader, cloud transport, scheduler,
UI, or production exporter belongs in this seam.

The artifact envelope should include source and output digests/byte counts,
attempt and authorization/policy refs, input refinement/plan refs, stream/time
base, measured output probe, exact tool/config identity, mapping artifact ref,
scope `LOCAL_PREVIEW`, and the hard-negative flags
`production_eligible=false`, `export_eligible=false`,
`production_renderer_selected=false`. Re-verification must re-read output bytes
and independently probe/reconcile the envelope, failing closed on tampering or
missing provenance.

## Focused test matrix for a future implementation

| Area | Focused cases | Expected invariant |
|---|---|---|
| Authorization admission | absent; malformed; `DENY`; expired/revoked; wrong source path/digest/revision; wrong output root; unsupported artifact; missing tool/config digest | Reject before decode/process; stable reason code; no output/index mutation |
| Scope/authority | semantic-only hit; unbound refinement; production/`export_eligible=true` plan; synthetic adapter passed real scope; missing editorial/plan cross-bind | Refuse; preview cannot create production/export authority |
| Source timing | CFR control; nonuniform VFR; non-zero PTS origin; B-frame/reordered decode vs presentation order; wrong time base; ambiguous/multiple video streams; duplicate/non-monotone PTS; degenerate/inverted intervals | Use measured presentation PTS and exact time base; reject ambiguity; never nominal-FPS arithmetic |
| Placement integrity | missing A.7 record; duplicate placement ID; mismatched plan/revision; unknown timeline domain; same-track overlap; boundary-contiguous half-open placements; out-of-order placements | Fail closed or resolve exact half-open ownership; no manufactured interval |
| Invocation/tooling | ffmpeg/ffprobe absent or digest/version drift; shell metacharacter input; network sentinel; timeout/byte cap; bounded stderr; injected command recorder | Explicit argv only; local/no network; limits and tool identity persisted |
| Output attribution | empty/partial output; source overwrite attempt; output digest/byte-count tamper; probe failure; unsupported codec/container; output PTS mismatch; mapping residual above threshold | No PASS/claimable preview; source preserved; artifact verification fails closed |
| Mapping/timing | output PTS measured; each source interval mapped; multi-placement ordering; output boundary ownership; inability to establish source-frame mapping | `rendered_output` mapping is retained and measured; otherwise `NOT_OBSERVED`, never identity by assumption |
| Receipt/integration | fresh-process readback; manifest/receipt digest; tool/runtime identity; re-run idempotency; failure ledger; production flags | Preview receipt is reproducible, bounded, export-ineligible, and explicit about non-claims |

The minimum discriminating fixture set is one CFR, one VFR/nonuniform, one
non-zero-origin or reordered-presentation case, one malformed/ambiguous-stream
case, and one two-placement half-open boundary case. Tests should use tiny
test-owned fixtures or injected subprocess seams; no protected/archive media,
provider, model, or cloud execution is needed to validate the boundary.

## Open blockers / authorization requirements

- No current owner authorization for real-source Gate-3 preview was found in the
  inspected handoff; current docs explicitly keep real/protected-media Gate-3
  validation unauthorized and `NOT_OBSERVED`.
- The current Gate-3 render adapter has no output-media timing probe or
  non-identity source-to-render mapping contract; these must be specified before
  implementation rather than inferred from the synthetic identity hop.
- The exact local ffmpeg/ffprobe versions, sandbox mechanism, resource limits,
  output codec/container, preview retention policy, and acceptable mapping
  residual are `NOT_OBSERVED` in this lane and require owner/runtime decisions.
- This lane did not alter product code, add tests, run FFmpeg, open media, load a
  model, access a provider, or use the network.

## Checks and disposition

Commands run (read-only/static):

```text
git status --short --branch                         PASS (clean assigned branch)
git rev-parse HEAD                                  PASS (b1784038... expected)
rg targeted Gate-3/render/preview references        PASS (evidence located)
nl -ba source/docs for line-addressable review      PASS
```

Candidate files changed: this memo only.

**VERDICT: REVIEW_COMPLETE / IMPLEMENTATION_NOT_AUTHORIZED.** Preserve the
synthetic adapter unchanged; if owner direction later authorizes local real-source
preview, implement a separate fail-closed `LocalPreviewAdapter` under the
authorization, measured source-PTS, explicit local-tool, output-probe, and
non-production receipt contract above.

