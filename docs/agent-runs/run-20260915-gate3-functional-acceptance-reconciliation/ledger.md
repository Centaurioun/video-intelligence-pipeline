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
7. **Handoff §6 digest provenance — CORRECTED AFTER CROSS-CHECK (lane P2).** The first-pass finding
   that `verification-report.json 3716a3e3…` "does not exist / is a duplicated container-measurement
   value" is **WRONG and is withdrawn**. Lane F registered the actual pre-run authoritative receipt
   (`14331157…`), which binds two distinct fields: `verifier_report_ref
   docs/gate3/evidence/verification-report.json → 3716a3e3…` and `container_measurement_ref
   docs/gate3/evidence/container-measurement.json → 86dd06c5…` (memo `F-receipt-terminal-artifact.md`
   lines 169-170). The mechanism confirms it: `scripts/make-gate3-receipt.py` calls
   `run_verification()` (which writes `verification-report.json`) and then digests that file. Both
   values are therefore correct for the handoff run; only `container-measurement.json` `86dd06c5…` is
   deterministic and was reproduced byte-for-byte. What remains true is narrower and was fixed in the
   docs-only correction `d021866`: the eight §6 digests are run-scoped snapshot values of untracked
   files that are overwritten in place, which the handoff did not say.
8. **Commit-message nit.** `dde6045` says "6 controls" for the boundary test; the handoff at the
   accepted evidence head correctly says 7 (the 7th control was added by `1eddef9`). The phrase exists
   only in `dde6045`'s commit message and the superseded `f8b031d` revision, which a docs-only
   commit on top of `dadbcfc` cannot rewrite. **No handoff edit applied; no defect in the accepted
   handoff.**
9. **No local owner "functional-prototype completion brief" exists** (lane H searched the candidate, its history, and both sibling repos). The governing finish line used was the execution contract + handoff; the "decodable output media" requirement is handoff-attested, not owner-brief-attested. The handoff's "existing broader owner execution authorization" (handoff §2) was likewise not located locally.
10. **Citation range.** Handoff §3 R1 cited `implementation.md:6484-6486`, which excludes the predicate
   line; the correct range is `:6484-6487` (the `if lo <= output_tick < hi:` predicate is line 6487 at
   both `d367652` and `1eddef9`). Corrected in `d021866`.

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
* Preparation lanes: `lanes/{P1-preservation-graph,P2-handoff-corrections,P3-controller-state-draft,P4-canonical-handoff-draft}.md`
* Root replay: `lanes/ROOT-replay.md`
* Root scratch: `/tmp/g3recon/**`

## Durable preservation + global reconciliation (2026-09-15, owner-authorized follow-up epoch)

Terminal local state after preservation, controller update and canonical reconciliation (recorded inline
because a commit cannot cite its own SHA):

| Ref | Tip SHA |
| --- | --- |
| `origin/main` | `6dd2022363576ae8132c5a8cefe291f1388709ac` |
| `origin/controller/gate3/portfolio-v1` | `3ba8bc1f8975fca77f206e7089d65c794201ebee` |
| `origin/experiment/gate3-functional-prototype-v1` | `d02186627ddb48113b79ddd97022dfc5062200bf` |
| `origin/experiment/gate3-authority-protocol-v1` | `edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7` |
| `origin/planning/gate3-authority-protocol-v1` | `c926195b19edea00171f1824299dbb9d4cbdde02` |
| `origin/audit/gate3-functional-acceptance-reconciliation-20260915` | `30ba82a8cc7dcec0273b072f8b828c6deae086ba` |

* `ACCEPTED_EVIDENCE_HEAD = dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` (preserved as historical; not rewritten).
* `CORRECTED_DOCS_PRESERVATION_TIP = d02186627ddb48113b79ddd97022dfc5062200bf` (docs-only handoff correction:
  §3 plan-citation range, §6 reproducibility precondition, §6 digest-stability note).
* `FUNCTIONAL_CODE_SHA = 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` (byte-identical inside `d021866`).
* Fixed a first-pass ledger error: the F-6a "missing `3716a3e3`" finding was **withdrawn** after lane P2's
  cross-check against lane F's receipt binding record; `3716a3e3…` is the handoff-run `verifier_report_digest`
  (distinct from `container_measurement_digest` `86dd06c5…`).
* Known unresolved and reported, NOT repaired: `bash scripts/verify-workspace.sh` in the canonical repo fails
  on one pre-existing, unrelated item — `src/.DS_Store`, an untracked, git-ignored macOS artifact dated
  2026-09-13, outside the verifier's authorized `src/` paths. No source file was added or changed by this
  reconciliation; deleting it was outside the authorized scope.

## Post-write independent verification wave

Two fresh read-only lanes verified the pushed state from remote refs (memos `lanes/V1-remote-durability.md`,
`lanes/V2-state-consistency.md`):

* `V1 — REMOTE_DURABLE`: fresh `fetch --prune` (exit 0), 6/6 remote-tracking refs proven byte-equal to
  `ls-remote` before any tree read. 10/10 required SHAs remotely reachable; 15 acceptance-artifact paths on
  `origin/audit/gate3-functional-acceptance-reconciliation-20260915` (ledger, proposal, ROOT-replay,
  A–H, P1–P4). Functional branch carries all three handoff correction markers and
  `1eddef9…..origin/experiment/gate3-functional-prototype-v1` lists exactly one path (the handoff markdown).
  No non-docs path in the main reconciliation diff; `origin/main` has no `src/gate3/` at all; canonical
  contract blob `c0b665d7…` unchanged.
* `V2 — CONSISTENT`: all 20 required state fields agree wherever stated across the five pushed documents;
  zero unreachable SHAs among the 35 cited tokens; no surviving "No Gate-3 implementation exists" claim in
  `docs/project/`; no promotion implied anywhere. Differences are absences in the condensed documents, not
  conflicts.
* Non-blocking residual reported by V2 and recorded, NOT repaired: the functional handoff's
  `EVIDENCE_HEAD_SHA` row is deliberately self-resolving (`git log -1 --format=%H -- <handoff>`), so after
  the docs-only correction tip `d021866…` it resolves to the correction rather than to the historical
  accepted evidence head `dadbcfc4…`. The canonical `01`/`03`-controller/audit documents disambiguate the
  two identities; the accepted-evidence-head semantics in this epoch remain `dadbcfc4…`.
* V2 observed no drift: the audit branch tip was exactly the cited `9caeb352…` at verification time.
