# Run ledger — Local Semantic Pilot Design v1

run_id=run-20260921-local-semantic-pilot-design
base_sha=f33080d6562b8d7ff0a3e72c712a8e7379d056ff
canonical_main_start=ec2a223cb127852bc3f1f1e1841bc04a9a66e56f
origin_main_start=ec2a223cb127852bc3f1f1e1841bc04a9a66e56f
planning_start=f33080d6562b8d7ff0a3e72c712a8e7379d056ff
origin_planning_start=f33080d6562b8d7ff0a3e72c712a8e7379d056ff
start_sync=SYNCED
pre_existing_primary_untracked=.agents/,docs/agent-runs/run-20260913-macos-stage-b-evidence-closure/,docs/agent-runs/run-20260913-macos-stage-b-signing-continuation/,video-intelligence-pipeline-prompt.md
design_commit=6c43d14681df54be774cf58f5aa469726a2e8cb6
planning_post_push=6c43d14681df54be774cf58f5aa469726a2e8cb6
origin_planning_post_push=6c43d14681df54be774cf58f5aa469726a2e8cb6
canonical_main_final=ec2a223cb127852bc3f1f1e1841bc04a9a66e56f
origin_main_final=ec2a223cb127852bc3f1f1e1841bc04a9a66e56f
final_sync=SYNCED
workspace_verifier=scripts/verify-workspace.sh --require-pushed: baseline failures on non-main planning branch, pre-existing reference-pack source/map integrity, and prototype .env.local; tracked-secret scan passed

## Lanes

| lane | status | disposition |
|---|---|---|
| current-fvs-seam | INTEGRATED | Architecture A; FVS seam memo committed as 96473a49 |
| historical-real-embedding | INTEGRATED | Historical modules/contracts memo committed as b738fd1c |
| siglip-lineage | INTEGRATED | Adapter lineage memo committed as 9e0e3224 |
| local-model-inventory | INTEGRATED | VERIFIED_PRESENT_MATCHING; memo committed as eaa2d746 |
| local-runtime-inventory | INTEGRATED | Historical runtime READY; memo committed as 5dcde07f |
| offline-safety | INTEGRATED | Fail-closed contract; memo committed as 79f3335e |
| media-boundary | INTEGRATED | Authorization boundary; memo committed as e42a4050 |
| usefulness-measurement | INTEGRATED | Seven-query pilot evidence; memo committed as a6846459 |
| performance-surface | INTEGRATED | Diagnostic metrics; memo committed as ae4f1765 |
| persistent-index-completeness | INTEGRATED | Two-module restore; memo committed as ba1e6e3b |
| e2e-acceptance | INTEGRATED | Synthetic/real pilot acceptance; memo committed as 7af4e4b6 |
| alternatives-critique | INTEGRATED | Architecture A recommendation; memo committed as 276eb6a8 |
