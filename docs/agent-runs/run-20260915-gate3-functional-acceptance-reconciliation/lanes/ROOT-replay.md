# ROOT — independent bounded replay (Gate-3 functional acceptance reconciliation)

Run: `run-20260915-gate3-functional-acceptance-reconciliation`
Candidate worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1`
Code candidate: `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`
Evidence head (docs-only): `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1`
Base: `d36765212ecb34e0aa7565998b47969a2253d67e`

## 1. Identity

| Check | Command | Observed |
| --- | --- | --- |
| SHAs exist | `git cat-file -t <sha>` x3 | all `commit` |
| ancestry | `git merge-base --is-ancestor d367652 1eddef9` / `1eddef9 dadbcfc` | YES / YES |
| branch | `git rev-parse --abbrev-ref HEAD` | `experiment/gate3-functional-prototype-v1` |
| HEAD | `git rev-parse HEAD` | `dadbcfc4be…` |
| src/test bytes at HEAD == 1eddef9 | `git diff --stat 1eddef9 -- src/gate3/ tests/gate3/` | empty (only the docs handoff differs) |
| worktree state | `git status --porcelain` | `?? docs/gate3/` only (untracked local-only runner output) |

## 2. Root replay commands + results

| # | Command | Exit | Observed |
| --- | --- | --- | --- |
| 1 | `PYTHONPATH=src python3 src/gate3/functional_prototype.py --scenario F1 --source-kind real --out-dir /tmp/g3recon/F1-root --attempt-id att-root-recon-F1` | 0 | refined `(1024,16384)` @ `1/15360` = 1.0 s; mapping `exact`; verifier `AGREE`; QC `PASS`; `all_checks_passed=true`; `receipt_blocked_by=SUITE_COMPLETENESS_NOT_DERIVED` |
| 2 | `ffprobe rendered_media.mp4` | 0 | h264 video, `time_base 1/15360`, `duration 1.000000`, `nb_frames 30` |
| 3 | `ffmpeg -v error -i rendered_media.mp4 -f null -` | 0 | clean decode |
| 4 | `shasum -a 256` F1 source / rendered | — | `a9fc788bce0da17b…` / `8343db0605597f44…` — identical to handoff §7 |
| 5 | `--scenario F2 --source-kind real` (two placements) | 0 | intervals `(1024,10240)`,`(15360,24576)`; placements `p1[0,9216) p2[9216,18432)`; rendered `1.200000` s, 36 frames, sha `3bc2862d4b26911c…`; `validated_sample [0,9216,18432]`; reverse `p1→[1024,10240] p2→[15360,24576]` |
| 6 | half-open boundary probe via real `TimelinePlacement` + real adapter | 0 | tick `9216 → p2`; tick `18432 → None`; interior correct. Pre-fix inclusive emulation: `9216 → first hit p1`, `18432 → p2` (confirms R1 is load-bearing) |
| 7 | production `check_no_overlap` | 0 | valid set no raise; overlapped control raises `same-track placements overlap` |
| 8 | `--scenario F2 --source-kind recipe --recipe vfr_nonuniform` | 0 | refined `(0,160)`, mapping `exact`, `discriminating_vfr_verified` true |
| 9 | F3 fresh process (new attempt `att-root-recon-F3-rerun`, new out-dir) | 0 | source and rendered bytes byte-identical to F1; no lock file remained; readback `ok=true`; manifest digest differs (attempt differs) |
| 10 | `bash scripts/run-gate3-suite.sh` (builder worktree, HEAD=dadbcfc) | 0 | `97/97/97`, `failures=[]`, wall 12.3 s, peak disk 2.70 MiB, concurrency 1, `candidate_revision=dadbcfc4be…` |
| 11 | `bash scripts/run-gate3-suite.sh` (detached `/tmp/g3final` at `1eddef9`) | 0 | `97/97/97`, `failures=[]`, wall 12.0 s, `candidate_revision=1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` |
| 12 | `python3 scripts/make-gate3-receipt.py --candidate-sha 1eddef9… --passed 97` (at `1eddef9`) | 0 | `m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []` — reproduced |
| 13 | `python3 scripts/verify-gate3.py` | 0 | `verify-gate3: PASS`, agreement `AGREE`, 4/4 checks PASS (`gate3_does_not_import_other_gates`, `independent_re_derivation`, `source_stream_and_tail_identity`, `canonical_contract_blob_unchanged`) |
| 14 | `gate3_static_checks.py --base d367652 --check placeholders,scope,blob,schemas,properties,inventory` | 0 | `OVERALL: PASS`, all six sub-checks PASS, blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` MATCH, 5 integrated paths |
| 15 | test inventory | — | `ls tests/gate3/test_*.py = 97`; `grep -c 'def test_' = 888` (828 at 4-space indent + 60 nested); reconciles with `Ran 888 tests` |

## 3. Receipt architecture (independent observation)

* **Chain-scoped** `.gate3-artifacts/.../F1-real/receipt.json`: `m3_would_be_claimable=false`, top-level `m3_blocked_by=SUITE_COMPLETENESS_NOT_DERIVED`; 108 named errors = **97** `MODULE_EXECUTION_RECORD_MISSING:<test module>` + **11** `MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY:harness-local:*`. `candidate_sha=1eddef9…`.
* **Authoritative** `docs/gate3/evidence/receipt.json`: `candidate_sha=1eddef9…`, `m3_would_be_claimable=true`, `m3_blocked_by=null`, `evidence_errors=[]`, `suite_completeness_evidence.modules_executed=97`, `verifier_agreement=AGREE`, `verifier_independent=true`, `discriminating_vfr_verified=true`, `maturity_claimed=M1_CONTRACTED`, `provenance_scope="structural-content-addressed (NOT cryptographic non-forgeability)"`.
* The chain receipt's root cause is structural: `receipt.suite_completeness_errors` derives completeness from the persisted per-module collection, and `module_execution_errors` refuses `harness-local:` records that are not in the module inventory. The harness executed 0 of the 97 test modules by design, so it can never mint that collection; the suite axis belongs to `scripts/run-gate3-suite.sh`.
* The authoritative receipt does **not** bind the E2E chain's own subject (its `claimed_subject_ref` derives from the receipt CLI's own `cfr_4s_shape` control, `container_source_sha256=56ab06f3…`), while the chain receipt binds the chain's subject (`container_source_sha256=a9fc788b…`) but is suite-blocked. Two complementary artifacts, no single artifact closing both axes.

## 4. Digest binding of the real media (evidence for Q1)

* `mapping.digest == frozen_render.digest` = `755ada52e176f755…` — the JSON **envelope** (`synthetic-render-envelope.bin`) written by production `SyntheticRenderAdapter.render`.
* The decodable `rendered_media.mp4` sha `8343db0605597f44…` is recorded in `staging-set.json`, in `run-manifest.output_artifact_digests`, and in `chain-evidence.rendered_media` / `rendered_measurement.source_bytes_sha256`; it is **not** referenced by the chain receipt or by the mapping hop.
* Therefore: the semantic Gate-3 mapping/reverse/QC chain is bound to the frozen render envelope; the actual decodable media is produced and digest-attributed in the same executable run but on a parallel attribution channel.

## 5. Root observations carried into adjudication

* The executable prototype (`run_chain`) itself calls `render_media_ffmpeg` (functional_prototype.py:409) and `measure_source` on its output (line 411) — the media is created inside the executable path, not by external fixture setup.
* `production_renderer_selected=False` and the frozen envelope semantics are unchanged from the candidate.
* No tracked file was modified by any root command; the `/tmp/g3final` detached worktree is a separate checkout and will be removed.
