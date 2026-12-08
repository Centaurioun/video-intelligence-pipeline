# R178 A/B1 isolated integration candidate receipt

## Scope and disposition

This is the isolated integration candidate explicitly authorized by Architect
R178 under the continuing R164 completion-first Goal. A is accepted for synthetic
route-to-P6 composition; B1 retains its R175 technical acceptance and custody
reconciliation. This receipt prepares an adjudicable candidate only. It does not
advance the engineering branch or canonical main, qualify real media, promote a
Gate, or authorize P6-T4/P7, production, W06, B3 or the real-video pilot.

## Exact integration graph

- Repository/worktree: `/Users/yusuf/.codex/worktrees/vip07-r178-a-b1-integration-20261209/video-intelligence-pipeline`
- Branch: `codex/vip07-r178-a-b1-integration-20261209`
- Integration candidate: `40e733c1bb3ad2292fc017c73682ce52207b0a5f`
- Candidate tree: `247c0d4e9a2d8a150812b05d2b90108ae1b34608`
- Ordered parents: first A receipt HEAD `50f3efcb9351e281e71009adef0cb9d7c10376a2`; second B1 receipt HEAD `22ec826dbed3ef18efde099a69f7c72545419f9e`.
- Exact shared base/common ancestor: `6a028877790a68e80cac340ea361a1fe2b7599a9`, tree `b7b3a32645371c2b86811ba9f0194a884ffd699d`.
- Engineering anchor remains `6dbdc3c4c76ee40780fd6a221624e6d33708caa3`; canonical main remains `988d89d8ba31d5cc87e393b1a13d04699c51bc81`.
- Before merging, `git merge-tree --write-tree <A> <B1>` predicted `247c0d4e9a2d8a150812b05d2b90108ae1b34608`; the merge index and committed tree match exactly. Automatic merge completed without conflicts.
- A changed 3 paths; B1 changed 4 paths from the shared base. Their path sets are disjoint and the merged path set is exactly their union:
  - A: `docs/agent-runs/2026-12-08-r167-a-route-composition/RECEIPT.md`, `src/vip_fvs/eval_runner.py`, `tests/vip_fvs/integration/test_eval_p6_route_composition.py`.
  - B1: `docs/agent-runs/2026-12-08-r167-b1-mcp-video-stdio/RECEIPT.md`, `docs/agent-runs/2026-12-09-r171-b1-visual-fixture/RECEIPT.md`, `tests/vip_fvs/integration/mcp_video_reference_stdio_bootstrap.py`, `tests/vip_fvs/integration/test_mcp_video_reference_stdio.py`.

The integration operation made no new product-code or test-source edits; it
preserved both accepted parent histories in one signed merge candidate.

## Bounded verification on the exact merge candidate

Environment: previously verified cached Python 3.13.18 / pytest 8.3.3, with
`PYTHONPATH=src:experiments`; no package acquisition or external model/provider
use.

| Command/check | Result |
|---|---|
| `PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/vip07-p5-101a-compatibility-closure/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/vip_fvs/integration/test_eval_p6_route_composition.py tests/vip_fvs/integration/test_eval_p6_contract_integration.py tests/vip_fvs/unit/test_eval_metrics.py tests/vip_fvs/integration/test_mcp_video_reference_stdio.py` | **109 passed** in 1.96s |
| `scripts/verify-workspace.sh --feature-worktree --expected-head 40e733c1bb3ad2292fc017c73682ce52207b0a5f` | Passed; reference-pack source/map check `SKIPPED / NOT_OBSERVED` because external source checkouts are absent; development source authorization `DISABLED_BY_OWNER` |
| `git diff --check 6a028877790a68e80cac340ea361a1fe2b7599a9..40e733c1bb3ad2292fc017c73682ce52207b0a5f` | Passed |
| `git verify-commit 40e733c1bb3ad2292fc017c73682ce52207b0a5f` | Valid RSA signature, signer `86323645+Centaurioun@users.noreply.github.com`, fingerprint `SHA256:krasL3b0r/WLfZR85fBc7b8d3yMEs9qScDYfS5wN0+A` |
| Gitleaks over each of the seven merged paths | No leaks found |

The 923-execution campaign was not repeated. The scoped suite is combined A/B1
verification only; it does not establish real-media, provider, production or
Gate qualification.

## Independent review

Independent immutable merge-delta review returned **READY** for exact candidate
`40e733c1bb3ad2292fc017c73682ce52207b0a5f` / tree
`247c0d4e9a2d8a150812b05d2b90108ae1b34608`. The reviewer independently verified
the signature, ordered parents, shared base, disjoint 3+4 path sets and exact
merged tree, and found no extra paths or integration-only code/test edits. The
reviewer did not run tests; test results above are from the controller's exact
candidate run. Prior A and B1 review evidence is preserved in the parent receipts.

## Current return state

`READY_FOR_A_B1_INTEGRATION_ADJUDICATION`. Candidate publication and this receipt
remain confined to the R178 integration branch. A/B1 acceptance is preserved;
engineering advancement and canonical-main integration remain withheld pending
Architect adjudication of this exact candidate.
