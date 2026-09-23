# Handoff-docs lane — REAL_SOURCE_FVS_MAINLINE_INTEGRATION documentation review

## Identity and preflight

```text
run_id=run-20260922-real-source-fvs-mainline-v1
lane_id=handoff-docs
intended_effective_model_reasoning=gpt-5.6-luna/medium
expected_base_sha=aed09ca6404c20609d6d14bd11e46e8392254fb9
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
observed_worktree=/Users/yusuf/Repos/video-intelligence-pipeline
observed_branch=main
observed_head=aed09ca6404c20609d6d14bd11e46e8392254fb9
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/lanes/handoff-docs.md
```

The assigned expected base and observed HEAD agree, but the checkout is the
canonical `main` worktree rather than an isolated lane worktree. This is a
preflight isolation discrepancy under `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`.
No canonical project file or product file was edited; this memo is the only
write. The findings below are therefore a review pointer for the main
integrator, not a claim that this lane was isolated correctly.

## Evidence inspected

- Current-main handoff and orchestration: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
  and `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` at
  `aed09ca6404c20609d6d14bd11e46e8392254fb9`.
- Current process authority: `docs/project/STATE_MAINTENANCE_PROTOCOL.md`,
  `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`,
  `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`, and
  `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`.
- Remediation branch `remediation/real-preview-autonomous-v1@29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504`:
  its run ledger, v3/v4 authorization records, certification memos, verifier/receipt
  remediation memos, and final workspace-verification entry.
- Diagnostic portfolio `diagnostic/real-preview-failure-portfolio-v1@be773e75fb6f2257a63b0cd049d066b3b4fce332`.
- Repository-process policy commit
  `5565e14e091d7937a3cf46137586390c3b1c4ca9`.

## Findings and exact handoff-doc requirements

### 1. Current-state handoff must receive an additive, dated overlay

The current-main handoff already has the 2026-09-21 local semantic pilot and
FVS overlays. It does not yet describe the later bounded real-source preview
remediation. The main integrator should add a new top overlay (without
replacing the existing pilot/FVS history) that records:

- milestone disposition: `REAL_SOURCE_FVS_MAINLINE_INTEGRATION` only after the
  mainline candidate itself passes the integration gates; before that use an
  explicit pending/reconciliation label;
- accepted source scope: one owner-authorized developer-local file, local tools,
  non-production preview only;
- remediation branch/head and run-ledger path;
- v4 receipt/authorization identifiers and exact artifact digests from the
  remediation ledger, preferably with the receipt path treated as evidence
  rather than a portable repository artifact;
- test/verification totals with their scope and environment qualifiers; and
- explicit non-claims: `production_eligible=NO`, `export_eligible=NO`,
  `production_executed=NO`, `export_executed=NO`, provider/network activity
  `NO_OBSERVED`, model download `NO`, no protected/archive expansion, no Gate
  promotion, no archive-wide quality or scale claim, and no visual/audio or
  editorial observation inferred from technical evidence.

Do not overwrite the current-main 2026-09-21 overlay with the remediation
branch's `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`: that branch carries a
stale 2026-09-15 reconciliation header and removes the local-pilot/FVS overlay.
That whole-file replacement would regress current handoff state.

### 2. Orchestration handoff must name the completed frontier and preserve policy

`docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` on current main still
names Real-Source FVS Integration as the next design target. After successful
mainline integration, add a dated overlay that changes the frontier to the
verified bounded preview milestone and names the next action as owner-directed
continuation/review, not automatic Gate promotion. Preserve the pipeline:

`authorized developer-local media -> real local semantic retrieval -> measured
source-native refinement -> editorial decision -> versioned plan ->
non-production preview/QC -> digest-bound receipt`.

The overlay must retain the bounded autonomous-remediation policy introduced by
`5565e14e...`: failures remain internal scheduler events, retries use fresh
digest-bound authorization, and remediation cannot widen source, timing,
provider/model, production/export, destructive, or Gate-promotion scope. Do not
state that the real preview proves OS-level egress denial or a Gate-1 winner.

### 3. Receipt/evidence documentation must be path- and digest-specific

The durable receipt evidence is in
`docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/ledger.md`
and the two authorization JSON records. The ledger records v4 as:

```text
authorization_id=preview-auth-real-source-fvs-20260921-v4
attempt_id=preview-attempt-real-source-fvs-20260921-v4
attempt_status=SUCCEEDED
source_pts=[35110,35120) @ 1/600
preview_sha256=7bd06d8661db9beb331b734a3c368ee9ed16703fb059ebecfe82719b3b0408ce
preview_bytes=305047
verifier_status=PASS
technical_qc_status=PASS
authoritative_receipt_revalidation=PASS
production_eligible=NO
export_eligible=NO
production_executed=NO
export_executed=NO
provider_network_activity=NO_OBSERVED
model_download=NO
```

The handoff should distinguish receipt canonical digest and file SHA-256, and
should state that the output path is an external local artifact path, not a
repository-tracked media deliverable. The v3/v4 certification memos support
technical/output/receipt consistency; they do not establish visual, audio, or
editorial observations. Preserve `NOT_OBSERVED` for those domains.

### 4. Test totals require qualification

The remediation ledger reports a 254-passed focused `tests/vip_fvs` run and a
607-passed/10-skipped repository rerun with five unrelated `torch` environment
failures. Earlier ledger entries also report 608 passed/10 skipped and a
37-passed focused suite at earlier remediation points. The handoff must label
which total belongs to the final v4 head and must not merge these totals into
one undifferentiated “all tests passed” claim. It should separately retain the
workspace-verifier baseline failures (non-main execution branch,
reference-pack integrity, prototype `.env.local` policy, and the pre-existing
`src/vip_fvs/real_receipt.py` exception) and the clean secret-scan result.

### 5. Do not promote remediation branch docs wholesale

The remediation branch contains valuable run evidence but its project handoff
files are stale relative to current main. The safe integration unit is the
implementation/tests plus the run ledger, authorization records, and selected
lane memos, followed by a main-agent-owned additive update to the two project
handoff docs. The existing current-main overlays and historical Gate sections
must remain intact.

## Verdict

`DOCUMENTATION_HANDOFF_READY_WITH_PREFLIGHT_BLOCKER`: current-main handoff
docs need additive, evidence-bounded updates after the main integrator has
selected and verified the accepted implementation surface. Do not cherry-pick
the remediation branch's whole-file project-doc replacements. The strongest
receipt claim currently supported is a bounded local non-production preview
with exact source-PTS representability and digest-bound technical/QC evidence;
it does not support production/export, visual/audio/editorial, provider/model,
archive-scale, Gate-1, or Gate-promotion claims.

candidate_files_changed=NONE
canonical_files_changed=NONE
real_media_accessed_by_this_lane=NO
provider_network_model_activity_by_this_lane=NO
details_persisted=YES
