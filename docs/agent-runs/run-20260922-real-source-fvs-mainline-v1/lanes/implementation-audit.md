# Implementation audit — real-source FVS remediation branch

## Identity and preflight

- run_id: `run-20260922-real-source-fvs-mainline-v1`
- lane_id: `implementation-audit`
- effective model/reasoning: `gpt-5.6-luna / medium`
- repository_root: `/Users/yusuf/Repos/video-intelligence-pipeline`
- worktree_path: `/private/tmp/goal-real-fvs-implementation-audit`
- branch: `agent/run-20260922-real-source-fvs-mainline-v1/implementation-audit`
- base_sha: `aed09ca6404c20609d6d14bd11e46e8392254fb9`
- head_sha at preflight: `aed09ca6404c20609d6d14bd11e46e8392254fb9`
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: this lane memo only

The lane is isolated and clean at the requested base. The audited remediation
tip is `29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504`; the accepted implementation
ancestor is `integration/real-source-fvs-integration-v1@63551cd23bf507338256f3af8f01435fa8757769`.

## Acceptance result

The accepted product/runtime surface is coherent at the integration ancestor
plus the remediation code/test commits below. The branch is linear from the
accepted implementation head to the remediation tip.

The focused suite was executed from the clean remediation worktree using the
approved bundled Python 3.14 runtime:

```text
PYTHONPATH=.:src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs -q
254 passed in 1.77s
```

The remediation receipt additionally records Gate-0 `179 passed`, persistent
index `179 passed, 10 skipped`, focused Gate-3 synthetic `16 passed`, focused
remediation `19 passed`, and a passing secret scan. Those are branch evidence,
not a claim that this lane re-ran each suite.

## Exact dependency closure

### Required accepted implementation base

Take the complete accepted implementation tree at
`63551cd23bf507338256f3af8f01435fa8757769`, not isolated late commits. Its
closure includes the real-source probe/service, immutable ReviewBundle and
human-decision persistence, real plan/editorial bridge, LocalPreviewAdapter,
real receipt/CLI boundary, schemas, FVS tests, and the proven local semantic /
persistent-index adapters. This head has 215 commits after the stated main
base; selecting only a late implementation commit will omit required ancestors.

### Required post-ancestor product fixes and tests

These commits form a dependency-ordered product closure. Preserve their
intervening history or apply the equivalent final tree together; do not
cherry-pick a final fix without its preceding contract/test changes:

| commit | accepted change |
|---|---|
| `41f19be1605b97bf99edc01ac86e81ba6faf5a6a` | exact local preview interval materialization plus generated-media/unit regressions |
| `ff789c26a3bdc76cb362ff88d46e4baf5d54cc1d` | preview authority hardening and v2 preflight |
| `ecaef804e87f59962552750cf02c2c456f31bc04` | bounded preview exception diagnostics |
| `4fdc887ef6cd3de85b101934695d0fcf0a506751` | independently measured preview timing in verifier/QC and adversarial coverage |
| `7565d26a2c658bd273b75d1373034b7b21befbe5` | QC timing contradiction assertion |
| `aadf3f8dd9b756d97224f3f527cb65adefdcb60a` | generated preview timing-probe integration test |
| `abac1e86353c590d69fb592dd8d8a9760bb36b5e` | private non-existent staging output path |
| `d1fbf2a796e9439f933c610fa246823412cccfce` | verifier binding to sealed authority digests |
| `3df871a6cd957ce993f38a5e35e2be3b61b4eebd` | successful preview receipt attestation/sealing |
| `f5bc8f23ed572b26c319176b88a83937ac8a73ad` | bounded failure-state preservation |
| `41f480b3bd1edbdc7e646f00ab08a388e4ed960e` | canonical digest binding while preserving legacy fixtures |
| `d252e61c0682951bfa3f6e748e0e66b8186c4f2c` | close preview authority/receipt boundaries |
| `ad9da15ea0f61bb83e9ef5e4f9254271284108b2` | adapter-bound generated-media lifecycle regression and v4 evidence closeout |

The final code/test delta from `63551cd2` is limited to:
`src/vip_fvs/{cli.py,local_preview.py,real_preview_qc.py,real_preview_receipt.py,real_preview_verifier.py}` and the corresponding adversarial, integration, and unit tests under `tests/vip_fvs`. No new package or lockfile dependency is introduced.

### Policy closure required by the Goal

The bounded autonomous-remediation policy is exact commit
`5565e14e091d7937a3cf46137586390c3b1c4ca9`; it depends on preceding remote-
durability policy commit `dfeb94bf` for the referenced protocol file. The
policy paths are `AGENTS.md`,
`docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`,
and `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`.

## Evidence and rejection boundary

Useful provenance surfaces are the implementation receipt/ledger,
compliance-remediation receipt/ledger, autonomous-remediation ledger,
diagnostic portfolio synthesis/ledger, and real-source acceptance
authorization/ledger. They document local-only bounded execution and preserve
negative/failure history; they do not authorize production export, Gate
promotion, provider/network activity, or archive expansion.

The v4 receipt is the latest successful bounded preview evidence. Its source
and output values are records for the authorized developer-local attempt, not
source media to add to Git. Generated preview files and paths under
`/Users/yusuf/.codex/video-intelligence-pipeline/...` must not be promoted.

Do not promote real preview media, model weights, caches, or local output
directories. `preview-v2-execution-failure.md` and the v2 review-only
authorization remain negative/diagnostic evidence, not success evidence. V3
authorization/receipt records are superseded by v4 and should be retained only
as historical provenance. The diagnostic portfolio (`be773e75...`) and its
lane/controller memos are review evidence, not runtime modules. Experimental
branches/tips (including local semantic pilot and persistent-index experiment
refs) are not separate integration targets; include their code only where it
is already part of the accepted ancestor closure. Preserved prototypes,
external sources, and unrelated dirty/untracked files remain out of scope.

## Verdict

`PASS_WITH_SELECTION_BOUNDARY`: use the complete accepted ancestor plus the 13
ordered product fix/test commits and explicit policy closure. Preserve selected
evidence docs; exclude external generated media and treat failed, superseded,
and experimental records as provenance only.
