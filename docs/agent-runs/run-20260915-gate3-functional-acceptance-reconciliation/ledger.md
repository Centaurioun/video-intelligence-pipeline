# Gate-3 Functional Acceptance Reconciliation — run ledger

**Run id:** `run-20260915-gate3-functional-acceptance-reconciliation`
**Controller:** fresh independent Gate-3 functional acceptance reconciler (read-only / execution-only)
**Scope:** verify the reported `GATE3_FUNCTIONAL_PROTOTYPE_PASS` against the exact LOCAL candidate and runtime evidence. No repair. No security re-open. No push.

| Field | Value |
| --- | --- |
| Candidate worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1` |
| Functional branch | `experiment/gate3-functional-prototype-v1` |
| `BASE_CODE_SHA` | `d36765212ecb34e0aa7565998b47969a2253d67e` |
| `FINAL_FUNCTIONAL_CODE_SHA` | `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` |
| `EVIDENCE_HEAD_SHA` | `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` |
| Historical static security | `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED` (unchanged) |
| Deferred hardening | `DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION` |
| Primary disposition | `GATE3_FUNCTIONAL_PASS_INDEPENDENTLY_ACCEPTED` |

## Lane verdicts (union, not a vote)

| Lane | Verdict | Load-bearing contribution |
| --- | --- | --- |
| A git/lineage/scope | `CLEAN` | 3 SHAs exist; `d367652 → 1eddef9 → dadbcfc`; exactly 5 changed paths; contract blob `c0b665d7…` unchanged at all three revisions; no provider/network/model code; no binary media committed; main untouched |
| B media-generation path | `A_PROTOTYPE_PRODUCES_MEDIA` | `run_chain` step 5 itself spawns local ffmpeg (`functional_prototype.py:409`); reproduced `8343db06…`; `render_adapter` writes only an explicitly non-production, separately-attributed envelope |
| C temporal/VFR | `SOUND` | F1 `(16384−1024)/15360 = 1` exactly from measured PTS; F2a naive `779*25//1000 = 19` vs measured ordinal `4` reproduced; half-open frozen in `CANONICAL_CONTRACTS.md:101-102` |
| D placement/mapping/reverse | `SOUND` | tick `9216 → p2`, tick `18432 → none`; production `check_no_overlap`; reverse `p1→[1024,10240]`, `p2→[15360,24576]` |
| E verifier/technical QC | `SOUND` | verifier is in-chain and re-derives over the produced `source.mp4`; byte-flip control fails closed; QC cannot pass without re-measured attested support |
| F receipt/terminal artifact | `DESIGNED_SEPARATION` | suite axis belongs to the production 97-module inventory; authoritative receipt claimable at `1eddef9` |
| G rerun/durability/suite | `PARTIAL` | F3, 888 tests, 97 modules, 4/4 digests, static PASS reproduced; §6 receipt axis failed *at the stated worktree HEAD* (see finding 1) |
| H finish-line adjudication | `ACCEPT_PASS` | every RT-03 step reproduced first-hand; both retained limitations are contract-frozen/by-design, not missing chain elements |

## Union findings

### Load-bearing (answered PASS)

1. **Q1 real output — PASS.** The executable prototype's own `run_chain` creates both the frozen attribution envelope (production `SyntheticRenderAdapter.render`) and the actual decodable H.264 output (`render_media_ffmpeg`, called at `functional_prototype.py:409`; re-measured at `:411`; required check `rendered_output_is_decodable_media` at `:573`). Independently reproduced: ffprobe exit 0 (`h264`, `1/15360`, `1.000000 s`, 30 frames), `ffmpeg -f null -` exit 0, sha256 `8343db0605597f443190ebfe221b8a689b4c78099a54a268c615fd2c202f8966` = handoff claim exactly. It is **not** external-fixture manufacture: tests call `run_chain` / spawn the CLI and only observe.
2. **Q2 terminal receipt — PASS.** The chain-scoped receipt's only blocked axis is `SUITE_COMPLETENESS_NOT_DERIVED` (108 named errors = 97 `MODULE_EXECUTION_RECORD_MISSING` + 11 `harness-local:` `NOT_IN_INVENTORY`; zero RESOURCE/VERIFIER/MANIFEST/DISCRIMINATING errors). The blocking decision is made by the **production** inventory cross-check (`receipt.py:324-326`, `runmanifest.module_execution_errors`). The authoritative `docs/gate3/evidence/receipt.json` is reproducibly claimable at `1eddef9` (`m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []`) — reproduced by the root in a detached `1eddef9` worktree. Two complementary artifacts, a documented designed separation; no fabrication.

### Non-blocking defects and residuals (recorded, NOT repaired)

1. **Authoritative receipt CLI re-run is HEAD-bound; the handoff does not say so.** `run-gate3-suite.sh:61-62` records `candidate_revision = git rev-parse HEAD`. Because the evidence head `dadbcfc` is a docs-only commit *over* `1eddef9`, running the suite then the receipt CLI **at `dadbcfc`** yields `m3_would_be_claimable: false` / `CANDIDATE_IDENTITY_UNBOUND` / `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA`. The handoff's §6 step 5 command is only valid at HEAD == `1eddef9`. **Root reproduced the claimable result by running suite+receipt in a fresh detached `1eddef9` worktree.** The builder's pre-existing docs/gate3 snapshot (manifest binds `1eddef9`) was consistent.
2. **Harness exit gate does not consume the verifier verdict.** `functional_prototype.py:577-578` gates on `report["checks"]` presence + attestation `AGREE` only. Reproduced by the root: invoking the CLI from a non-repo CWD causes the verifier's CWD-relative `gate3_does_not_import_other_gates` and `canonical_contract_blob_unchanged` checks to FAIL (`verification_verdict: FAIL`, `mandatory_checks_passed: false`) while the CLI still exits 0 with `all_checks_passed: true` and `failed_checks: []`. No false claim propagates (the summary honestly records `verdict: FAIL`; the receipt stays blocked), and the canonical repo-root runs are genuinely PASS/PASS. Medium gate weakness, not a claim-path defect.
3. **The decodable MP4 is not semantically bound to the mapping/QC chain.** `mapping.digest == render.digest` over the **envelope** (by shared construction, `render_adapter.py:254-270`); QC's `artifact_id` is the envelope and its `source_content_digest` is the source; the verifier's `named_input_digest` is the source. The MP4 digest is recorded in `staging-set.json` and `run-manifest.output_artifact_digests` and is **recompute-verified fail-closed** (`RUN_MANIFEST_INVENTORY_INCONSISTENT:DIGEST_MISMATCH` on a one-byte mutation), but no Gate-3 semantic consumes it. Disclosed in handoff §9.
4. **Self-declared QC check labels.** `functional_prototype.py:423,425` write literal `"PASS"` for `rendered_output_attribution` / `source_native_temporal_measurement`; the underlying facts are computed but the labels are not re-derived by `qc.py`. No false PASS (the receipt stays blocked on the suite axis).
5. **`render_adapter.py:328-337` contradiction precheck** is still inclusive and iterates a per-segment cross-product; fail-closed and unreachable on the honest path (`params == {}` via `render()`). Broader than the handoff's "still inclusive" wording; no functional effect.
6. **`observed_wall_clock_seconds` in the chain lease is implausible** (6e-05 s) because the harness holds the lease around a near-no-op rather than around the ffmpeg work. Non-null, so the FR-09 substance checks pass; the figure is not a credible wall clock.
7. **Handoff §6 digest provenance error.** `verification-report.json 3716a3e3…` does not exist anywhere; `3716a3e3…` is the `container-measurement.json` value already listed in the same sentence, which is listed twice under two names. Root reproduced `86dd06c5…` for `container-measurement.json`; the other claims (`4efcc576`, `14331157`, `2a468e30`, `8a8b8b69`, `221389e2`) match the pre-run snapshot per lanes F/A/G. All `docs/gate3/**` digests are run-scoped and non-replay-stable except `container-measurement.json`.
8. **Commit-message nit.** `dde6045` says "6 controls" for the boundary test; the final SHA and handoff say 7. Cosmetic.
9. **No local owner "functional-prototype completion brief" exists** (lane H searched the candidate, its history, and both sibling repos). The governing finish line used was the execution contract + handoff; the "decodable output media" requirement is handoff-attested, not owner-brief-attested. The handoff's "existing broader owner execution authorization" (handoff §2) was likewise not located locally.

### Reconciliation-side side effects (disclosed)

* The root's authoritative suite run in the builder worktree (HEAD `dadbcfc`) **overwrote the untracked local-only `docs/gate3/**` snapshot**, replacing the builder's `1eddef9`-bound manifest/collection with a `dadbcfc`-bound one. No tracked file was modified (`git status` remains `?? docs/gate3/`); no committed code/contract/schema byte changed. Lane F's authorized receipt CLI re-run subsequently rewrote the untracked receipt to the blocked `CANDIDATE_IDENTITY_UNBOUND` state.
* A fresh detached worktree `/tmp/g3final` at `1eddef9` was created for the clean authoritative reproduction and removed after the run.
* Lane H disclosed that `scripts/verify-gate3.py` writes `docs/gate3/evidence/verification-report.json` (and touches `verify-fixture/verify.mp4`, content byte-identical) despite appearing read-only.

## Remote durability (observed, no fetch performed)

* `origin/main` = `bcdffb5cdd70abe65b4e53034b0fed623e98d6b1`; local `main` = `d7ad5a66…` is **behind-only** (1 commit) and was not modified by this run.
* `1eddef9…`, `dadbcfc…`, `d367652…`, and the authority tip `edd4732…` are **NOT** contained in any `origin/*` ref → all LOCAL-ONLY.
* The base `d367652…` is itself not on `origin/main`, so the entire Gate-3 candidate lineage pre-exists only locally. The reported remote-durability gap is therefore larger than the two functional SHAs.

## Artifacts

* Lane memos: `lanes/{A-git-lineage-scope,B-media-generation-path,C-temporal-vfr,D-placement-mapping-reverse,E-verifier-technical-qc,F-receipt-terminal-artifact,G-rerun-durability-suite,H-finish-line-adjudication}.md`
* Root replay: `lanes/ROOT-replay.md`
* Root scratch: `/tmp/g3recon/**`
