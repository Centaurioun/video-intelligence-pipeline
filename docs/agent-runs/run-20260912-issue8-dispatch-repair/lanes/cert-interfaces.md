# Issue #8 fresh certification — integrated interfaces

- lane_id: `cert-interfaces`
- task: certify the integrated v1.1.1 erratum/plan interfaces for policy ownership, discovery FK/cardinality, T02 publication, run-manifest gate-owner binding, and stale contradictory plan text
- repository_root: `/Users/yusuf/Repos/video-intelligence-pipeline-cert-interfaces`
- branch: `agent/run-20260912-issue8-dispatch-repair/cert-interfaces`
- base_sha: `3c6b67baca22d829e614ec851b2014ddc470dbbb`
- effective_model: `gpt-5.6-luna`
- reasoning_effort: `medium`
- write_mode: `REVIEW_ONLY`; only this lane memo was written

## Evidence and commands

Preflight passed before review: clean worktree, expected branch, and
`HEAD=3c6b67baca22d829e614ec851b2014ddc470dbbb`.

Reviewed the normative overlay, plan interface table/aliases, T02 and T08
cards, run-manifest shape, and Issue #8 closeout with targeted `sed`/`nl`
reads. Ran:

```text
rg -n "discovery_policy_decision|embedded (decision|PolicyDecision)|per-row.*decision|one decision per row|one .*decision.*row" docs/plans/2026-09-12-gate0-implementation.md docs/implementation-spec-v1.1.1-erratum.md docs/audits/ISSUE8_GATE0_V1_1_1_ERRATUM_CLOSEOUT.md
rg -n -i "T02|inventory.*produces|policy_decisions\\.jsonl|atomic publication|output_artifact_refs" docs/plans/2026-09-12-gate0-implementation.md docs/implementation-spec-v1.1.1-erratum.md
rg -n "gate_owner_id|study owner|run_manifest\\.json" docs/plans/2026-09-12-gate0-implementation.md docs/implementation-spec-v1.1.1-erratum.md
bash scripts/verify-workspace.sh
```

The workspace verifier completed with its known lane-baseline failures (local
branch is not `main`, reference-pack source/map integrity, and absent prototype
`.env.local`); no failure implicated the reviewed documentation interfaces.

## Findings

### P1 — T02 does not state the complete atomic publication/output set

The overlay requires T02 to create the discovery decision in the sole
`policy_decisions.jsonl` owner before publishing either discovery artifact and
requires the cross-file FK check before atomic publication (erratum lines
25–52). The plan's T02 interface still says inventory produces only
`source_manifest.json`, `discovery_authorizations.jsonl`, and
`StageResult[InventoryPayload]` (plan lines 725–730). It later says T02 creates
the policy row, but does not make `policy_decisions.jsonl` part of the atomic
publication set or the StageResult output references. A competent
implementation can therefore publish the two discovery files and treat the
decision as an unlisted side effect, leaving the required same-candidate-payload
FK contract underspecified. The T02 card should explicitly require atomic
publication of all three files and include all three in the attempt/output
references (while retaining the 13-file inventory).

### P1 — stale producer-owner wording contradicts sole-owner language

The plan correctly declares `policy_decisions.jsonl` the sole serialized owner
of every `PolicyDecision` (lines 44, 47, 306, 351). However, line 360 calls it
“the T04-owned `policy_decisions.jsonl`,” which can be read as a second owner
and conflicts with the same paragraph's sole-owner rule. This should say that
T04 may append distinct processing-purpose rows to the sole policy owner, never
that T04 owns the file.

## Certification verdict

`NEEDS_WORK` — the scalar FK, one-decision-per-T02-attempt cardinality, and
run-manifest `gate_owner_id` binding are present and stale embedded-object text
is removed from the plan. Certification is blocked by the two P1 interface/
wording issues above; no production implementation or test execution was
performed.

## Handoff

- status: `NEEDS_WORK`
- memo path: `docs/agent-runs/run-20260912-issue8-dispatch-repair/lanes/cert-interfaces.md`
- changed paths: memo only
- blockers: T02 atomic publication/output set omits the policy-decision artifact; “T04-owned” wording conflicts with sole serialized ownership
- head_sha: `b918bb27f0bb39f2037998c7a01af1a1d9894bb7` (memo commit before this metadata amendment)
