# Final certification lane final2-b — exact integration-head adversarial certification

## Identity and preflight

```text
run_id=run-20260922-real-source-fvs-mainline-v1
lane_id=final2-b
intended_effective_model_reasoning=gpt-5.6-luna/medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/private/tmp/final2-b
branch=agent/run-20260922-real-source-fvs-mainline-v1/final2-b
base_sha=e362ccccfef7e389eadf61c9fc23391e29764340
head_sha_at_preflight=e362ccccfef7e389eadf61c9fc23391e29764340
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/lanes/final2-b.md
preflight=PASS
```

The lane was created from the requested exact integration head in an isolated
worktree. No product files, schemas, tests, media, credentials, or generated
outputs were modified.

## Scope and evidence inspected

Reviewed `docs/INDEX.md`, the repository guidance and subagent protocol, the
integration ledger, the implementation receipt, the current project handoff
overlays, the bounded remediation ledger and v4 authorization lineage, the
selected-path/evidence memos, and the integrated REAL source/preview/receipt
implementation under `src/vip_fvs/` with its schemas and adversarial tests.

The current head is `e362ccccfef7e389eadf61c9fc23391e29764340` (`docs: close
historical evidence dispositions`). The integration ledger explicitly records
the selected implementation, provenance, policy, and adversarial surfaces as
integrated, retains historical evidence dispositions, and preserves the
non-production boundary. The current handoff and next-plan overlays retain the
bounded `REAL_SOURCE_FVS_LOCAL_NON_PRODUCTION_PREVIEW_PASS` disposition and
the explicit non-claims: `production_eligible=false`, `export_eligible=false`,
provider/network activity `NO_OBSERVED`, model download `NO`, and visual/audio
and editorial observations `NOT_OBSERVED`.

## Executed checks and results

Commands were read-only apart from this memo; temporary Python environments
were provided by `uv` and did not alter repository dependencies or lockfiles.

1. `PYTHONPATH=src:experiments:. uv run --with pytest --with numpy --with pillow
   pytest -q tests/vip_fvs` (excluding the duplicate local-semantic synthetic
   invocation) — **263 passed**.
2. Focused authority/receipt/probe/verifier subset — **82 passed**. This covers
   strict timebase typing, selected-stream PTS evidence, source immutability,
   digest-bound plans/authorization, closed REAL receipts, forged-success
   refusal, and receipt/QC fail-closed cases.
3. `PYTHONPATH=src:experiments:. uv run --with pytest --with numpy --with
   pillow pytest -q tests/gate0 tests/gate3` — **180 passed**.
4. `PYTHONPATH=src:experiments:. uv run --with pytest --with numpy --with
   pillow pytest -q experiments/persistent_local_index/tests
   --ignore=.../test_embedding.py` — **160 passed, 10 skipped**. Skips are the
   documented unavailable media-fixture/optional paths; they are not relabeled
   as passes.
5. `python3 -m compileall -q src/vip_fvs src/gate3
   experiments/persistent_local_index` — **PASS**.
6. JSON parsing of all `schemas/**/*.json` — **PASS**.
7. `git diff --check aed09ca6404c20609d6d14bd11e46e8392254fb9..HEAD` — **PASS**.
8. `bash scripts/verify-workspace.sh` — reproduces exactly four documented
   baseline failures: non-main checkout, reference-pack integrity, prototype
   `.env.local` policy, and the legacy authorized-path exception for
   `src/vip_fvs/real_receipt.py`. The verifier's high-confidence tracked-secret
   scan — **PASS**. No credential pattern was found.

## Adversarial certification

The measured source probe requires a local file and explicit executable, uses
argv with `shell=False`, rejects malformed/nonzero probe results, ambiguous or
missing video streams, malformed timebases, and source mutation, and persists
raw plus canonical probe evidence. Source-native integer PTS and the measured
rational timebase are carried through selected-stream refinement and preview;
no nominal-FPS or semantic-seconds conversion is used for an exact cut.

The independent preview verifier re-derives authority from the sealed plan,
mapping, placement, and authorization; checks their digests and source
revision; requires digest-matching source PTS evidence for the selected stream;
re-probes source/output; checks one video stream, output timebase and duration,
source/output bytes and digests, tool digests, source immutability, and
non-production scope. The strict-boundary regressions pass, including malformed
digest, wrong-stream, invalid-timebase, missing-PTS, and output/root coupling
cases addressed by the integrated remediation.

The REAL receipt is a separate closed schema and constructor. It is immutable,
canonical JSON with a sealed digest, explicit local-only flags, explicit
`NOT_OBSERVED`, and recursive rejection of Gate-3, synthetic, rendering, QC,
export, and production claims. Existing historical receipts and external local
preview paths are retained as evidence, not promoted to repository-tracked
media deliverables or portable production authority.

## Findings, blockers, and verdict

No new load-bearing bypass, selected-stream/timebase defect, policy widening,
provenance gap, secret exposure, or candidate diff-hygiene issue was found at
the requested integration head. The four workspace-verifier failures are
pre-existing/repository-baseline conditions and are independently reproduced
and recorded by the integration ledger; they are not silently treated as
successes. The ten persistent-index skips are similarly qualified.

The broader integration ledger still labels the fresh certification wave and
final canonical sync as pending; that is a main-agent closeout/synchronization
responsibility, not a product blocker for this isolated certification lane.

**VERDICT: PASS — exact integration head is certifiable for the bounded local,
non-production REAL-source FVS scope, subject to main-agent ledger disposition
and canonical end-of-turn synchronization.**

real_media_accessed_by_this_lane=NO
provider_network_model_activity_by_this_lane=NO_OBSERVED
candidate_product_files_modified_by_this_lane=NONE
details_persisted=YES
