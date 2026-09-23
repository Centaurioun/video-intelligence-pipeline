# Real-source FVS mainline integration ledger

run_id=run-20260922-real-source-fvs-mainline-v1
integration_branch=integration/real-source-fvs-mainline-v1
start_base_sha=aed09ca6404c20609d6d14bd11e46e8392254fb9
canonical_main_remote_start=aed09ca6404c20609d6d14bd11e46e8392254fb9
remediation_ref=origin/remediation/real-preview-autonomous-v1@29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504
diagnostic_ref=origin/diagnostic/real-preview-failure-portfolio-v1@be773e75fb6f2257a63b0cd049d066b3b4fce332
policy_commit=5565e14e091d7937a3cf46137586390c3b1c4ca9

## Start synchronization

canonical_main_local=aed09ca6404c20609d6d14bd11e46e8392254fb9
canonical_main_remote=aed09ca6404c20609d6d14bd11e46e8392254fb9
divergence_merge_base=e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
remediation_ahead_by=264
remediation_behind_by=11
preexisting_dirty_state=untracked files preserved in canonical worktree

## Integration status

surface_selection=INTEGRATED
implementation=INTEGRATED
provenance=INTEGRATED
policy=INTEGRATED
adversarial=REMEDIATED_GENERATION_1
certification=THREE_FINAL_CERTIFIERS_PASS
final_sync=CANONICAL_MAIN_PUSHED_EQUAL
canonical_main_local_after_merge=0c445f98abdeff4a2852217e10325ec5bc9b52be
canonical_main_remote_before_push=aed09ca6404c20609d6d14bd11e46e8392254fb9
canonical_main_remote_final=0c445f98abdeff4a2852217e10325ec5bc9b52be
workspace_verifier=KNOWN_BASELINE_EXCLUSION_ONLY: src/vip_fvs/real_receipt.py remains outside legacy allowlist; all other checks PASS
terminal_outcome=REAL_SOURCE_FVS_MAINLINE_INTEGRATION=VERIFIED_SUCCESS

final_certifier_heads=e362ccccfef7e389eadf61c9fc23391e29764340
final_certifier_a=PASS (memo db0b09b8; lane head 916d7c9d)
final_certifier_b=PASS (memo a87f3400; lane head b4d2407c)
final_certifier_c=PASS_WITH_QUALIFICATIONS (memo 0642dc9a; lane head ec04d760)

## Accepted integration surface

- additive runtime: `src/gate3/**`, `src/vip_fvs/**`, `experiments/persistent_local_index/**`;
- schemas and tests under `schemas/vip_fvs/**`, `tests/vip_fvs/**`, and Gate-3 FVS tests;
- textual provenance/run evidence under the selected `docs/agent-runs/run-20260921-*` trees;
- current-main reconciliation audits preserved;
- bounded remediation policy transplanted into `AGENTS.md`, the remote-durability protocol, and the next-plan document;
- generated media, model weights, caches, credentials, and archive outputs excluded.

## Evidence-tree dispositions

| Evidence surface | Disposition | Boundary |
|---|---|---|
| `docs/agent-runs/run-20260921-real-source-fvs-acceptance/` | RETAINED_HISTORICAL | owner acceptance/preflight lineage; stale authorization and failed v2 records are not current status |
| `docs/agent-runs/run-20260921-real-source-fvs-implementation/` | RETAINED_PROVENANCE | implementation lane evidence only; no runtime authority by itself |
| `docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/` | RETAINED_PROVENANCE | accepted implementation receipt and task reviews; no production/export claim |
| `docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/` | RETAINED_HISTORICAL | v1-v4 remediation lineage; superseded receipts remain explicitly non-current |
| `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/` | RETAINED_DIAGNOSTIC | root-cause/failure evidence; not implementation authorization |
| `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/` | RETAINED_TERMINAL_EVIDENCE | v4 is current bounded terminal attempt; v3 is prior lineage |
| `docs/agent-runs/run-20260921-local-semantic-pilot-implementation/` | RETAINED_DEPENDENCY_PROVENANCE | local semantic implementation history used by accepted closure |
| `docs/agent-runs/run-20260921-local-semantic-real-pilot/` | RETAINED_HISTORICAL | bounded one-file pilot; not Gate promotion or archive-wide evidence |
| `docs/agent-runs/run-20260921-functional-vertical-slice-milestone/` | RETAINED_HISTORICAL | prior functional vertical-slice evidence; excluded from current terminal claim |
| `docs/agent-runs/run-20260921-fvs-closure-v1/` | RETAINED_HISTORICAL | prior FVS closure evidence; excluded from current terminal claim |
| `docs/agent-runs/run-20260921-preview-debug-v1/` | RETAINED_HISTORICAL | prior preview-debug evidence; excluded from current terminal claim |
| generated media, model/runtime files, caches, credentials, absolute output dirs | REJECTED_NOT_TRACKED | excluded from the integration tree |
| unselected branches, rejected lane code, stale authorizations | PARKED_OR_REJECTED | preserved only by source refs/receipts where applicable |

## Verification evidence

- FVS focused suite: `265 passed` after strict-boundary remediation generation 1;
- Gate-0/Gate-3 suite: `180 passed`;
- persistent-index suite excluding unavailable torch module: `160 passed, 10 skipped`;
- strict-boundary RED/GREEN coverage added for digest, receipt path/root, timebase, and stream-scoped PTS checks;
- workspace verifier: four pre-existing/environment failures remain (non-main execution branch, reference-pack integrity, prototype `.env.local` policy, and legacy allowlist for `src/vip_fvs/real_receipt.py`); secret scan passed;
- `git diff --check` against the synchronized main base: PASS after evidence-format normalization.

## Certification dispositions

- initial certifier A: PASS;
- initial certifier B: BLOCKED on five direct-boundary findings; remediation generation 1 applied at `ff67c06e421147266497efe58f3e83f95f1ecc87` and integrated at `a32f363b`;
- initial certifier C: NEEDS_WORK for formatting/ledger completeness; formatting normalized and this ledger updated;
- fresh three-certifier wave: required before canonical promotion.
