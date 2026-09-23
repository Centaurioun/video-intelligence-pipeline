# Final certification — lane final2-a

## Identity and preflight

```text
run_id=run-20260922-real-source-fvs-mainline-v1
lane_id=final2-a
repository_root=/private/tmp/final2-a
worktree_path=/private/tmp/final2-a
branch=agent/run-20260922-real-source-fvs-mainline-v1/final2-a
base_sha=e362ccccfef7e389eadf61c9fc23391e29764340
head_sha=e362ccccfef7e389eadf61c9fc23391e29764340
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/lanes/final2-a.md
effective_executor=Codex gpt-5.6-luna / medium
```

Preflight passed: the lane is isolated from the canonical worktree, started at
the requested frozen integration SHA, and had no pre-existing local changes.
Only this memo is written by this lane.

## Scope and evidence reviewed

Reviewed `docs/INDEX.md`, the run ledger, the accepted integration commits
through `e362cccc`, the selected `src/vip_fvs/`, `src/gate3/`, schemas, FVS
tests, historical evidence dispositions, certification memos, and the bounded
remediation record. The ledger's evidence-tree dispositions are explicit:
historical, provenance, diagnostic, terminal, dependency-provenance,
rejected/not-tracked, or parked/rejected surfaces are not silently promoted.
The current bounded claim remains local, non-production preview only; provider,
cloud, network, model-download, archive-wide, export, and production activity
remain `NOT_OBSERVED` or unauthorized. Visual/audio human evidence is not
upgraded by this candidate.

## Verification commands and results

All commands below were run from this isolated lane with generated/local test
inputs only; no real or protected media was accessed.

```text
PYTHONPATH=src:experiments:. uv run --with pytest==8.3.3 --with numpy --with pillow \
  pytest -q tests/vip_fvs tests/gate3/test_fvs_synthetic.py
266 passed in 1.49s

PYTHONPATH=src:experiments:. uv run --with pytest==8.3.3 --with numpy --with pillow \
  pytest -q tests/gate0 tests/gate3
180 passed in 0.75s

PYTHONPATH=src:experiments:. uv run --with pytest==8.3.3 --with numpy --with pillow \
  pytest -q experiments/persistent_local_index/tests \
  --ignore=experiments/persistent_local_index/tests/test_embedding.py \
  --ignore=experiments/persistent_local_index/tests/test_local_model.py
152 passed, 10 skipped in 6.94s

python3 -m compileall -q src/vip_fvs src/gate3 tests/vip_fvs tests/gate3
PASS

git diff --check aed09ca6404c20609d6d14bd11e46e8392254fb9..e362ccccfef7e389eadf61c9fc23391e29764340
PASS

bash scripts/verify-workspace.sh
EXPECTED BASELINE FAILURES ONLY: non-main execution branch; reference-pack
integrity; absent/ignored prototype .env.local; legacy allowlist exception for
src/vip_fvs/real_receipt.py. No new candidate-specific verifier failure.

tracked high-confidence secret-pattern audit over the candidate surfaces
PASS: no credential/key matches. .env.example contains only its documented
placeholder.
```

The complete FVS run was independently executable after providing only the
test runner and existing lightweight test dependencies through `uv`; no source
or product dependency was modified. The ten persistent-index skips are the
documented torch/local-model availability boundary, not failures in the
accepted FVS surface.

## Boundary and hygiene disposition

- Strict sealed-authority digest checks, owner output-root containment,
  absolute success artifact references, exact integer timebases, and
  selected-stream PTS scoping are implemented and covered by negative tests.
- Synthetic/REAL CLI separation, source immutability, semantic-vs-source PTS
  separation, receipt/verifier/QC attempt coupling, and fail-closed evidence
  handling are covered by the passing FVS tests.
- `export_eligible=false`, non-production policy, and explicit historical
  evidence dispositions remain intact. No generated media, model weights,
  caches, credentials, or archive outputs enter the integration tree.
- The candidate-wide diff check from the synchronized integration base passes;
  the prior formatting findings are resolved.
- Workspace verifier failures are pre-existing/environmental and explicitly
  recorded in the run ledger; they are not relabeled as passes and are not
  load-bearing defects in this candidate.

## Verdict

`PASS` — the frozen integration candidate is independently certifiable for its
bounded local, non-production real-source FVS preview scope. No product,
provenance, policy, boundary, test, secret, or hygiene blocker was found.
The documented verifier baseline failures and torch-dependent skips remain
explicit non-blocking limitations. Real/protected media execution, provider or
network activity, model downloads, export, production promotion, and any
stronger evidence claim remain `NOT_OBSERVED`/unauthorized.

candidate_product_files_modified_by_this_lane=NONE
real_or_protected_media_accessed=NO
provider_network_model_activity=NO
details_persisted=YES
