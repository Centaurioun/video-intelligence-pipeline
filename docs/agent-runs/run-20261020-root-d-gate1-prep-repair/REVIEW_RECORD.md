# Independent Review Record — Gate-1 Repair Packet and r5 Documentation Candidate

**Run:** `run-20261020-root-d-gate1-prep-repair`
**Reviewer route:** all reviews DeepSeek-V4.1-Flash (`deepseek-official/deepseek-flash`), reasoning **Low**, read-only.
**Frozen r5 candidate:** `2ec314d5e20fd37800da2c51822f47ce293ec29a` / tree
`852fbdb5bd5a18b98a0ec8bef67ef00ffaf54830`; benchmark-pack tree
`8501ddc2ea821e58d0d3b88d70e461a0c11c89c8`; authorized base `0b312e8e325fa66614a80f64aa7c0a4cf5aa0824`.
**Detailed r5 evidence:** `R5_REVIEW_EVIDENCE.md`.

## Review history (verified, chronologically ordered)

| # | Reviewed artifact | Identity | Verdict | Follow-up |
| --- | --- | --- | --- | --- |
| 1 | r1 repair packet | snapshot commit `e9251c91c` (r1 digests) | `ACCEPT_WITH_ISSUES` — 8 MATERIAL, 7 MINOR | corrected in packet r2 |
| 2 | r2 repair packet | snapshot commit `0b312e8e3` (r2 digests) | `R2_HAS_ISSUES` — 0 blocking, 4 residual, 4 new | corrected in packet r3 |
| 3 | r3 documentation candidate | HEAD `48a57f6d…`; candidate `bec21c64e…` | controlling `ACCEPT_WITH_ISSUES` — 4 MATERIAL, 8 MINOR total (4M/4m + 4 new); secondary review `ACCEPT` | corrected in candidate r4 |
| 4 | r4 documentation candidate | HEAD `f2136ae8…`; candidate `c5f25f2b…` | `ACCEPT_WITH_ISSUES` — 1 MATERIAL, 6 MINOR; all eight r3 findings verified RESOLVED | corrected in candidate r5 |
| 5 | r5 documentation candidate | HEAD `d8f93d4a…`; candidate `2ec314d5…` | `ACCEPT_WITH_ISSUES` (`RETURNED_IN_SESSION`) — 6/7 prior items RESOLVED, 1 ledger item open; 3 ledger defects | ledger fixes in `0897b2c7`; §10 fixed in this ledger close |
| 6 | r5 documentation candidate (**durable evidence**) | candidate `2ec314d5…`; pack tree `8501ddc2…`; worktree HEAD `0897b2c7…` | `ACCEPT_WITH_ISSUES` (`DURABLE_INDEPENDENT`) — **1 MATERIAL** (R5-M1), 5 MINOR | repaired in candidate r6 (§7.2 receipt) |
| 7 | r6 documentation candidate (**contract-close**) | candidate `91a19397…`; tree `9e1663e8…`; pack tree `48dd00a0…`; authorized base `338973ff…` | **pending** (`PENDING_INDEPENDENT_REVIEW`, dispatched read-only) | completes this file with verdict + `R6_REVIEW_EVIDENCE.md` |

## r3 candidate findings and disposition (preserved)

The controlling r3 verdict was `ACCEPT_WITH_ISSUES` (0 blocking, 4 MATERIAL, 4 MINOR); all eight were corrected in r4:
README §6/§7 phase scoping; register disposition states; B06 exemplar alias; B18 per-artifact CSV sort keys;
`c14n_check.py` domain table; B10 `judgment_id`; B16 decision box; B11 schema `$id` version.

## r4 candidate findings and disposition (preserved)

r4 review confirmed **all eight r3 findings RESOLVED** and scope/labelling PASS, raising seven follow-ups; all were
corrected in r5: register authority block phase-labelling; README §1/§2 phase labels; attachment/auditor sync for the
B10 v3 schema; B16 r4 label + N1 in H08; `c14n_check.py` composite CSV keys; receipt vocabulary.

## r5 candidate: current review state

- `RETURNED_IN_SESSION` review: all previously reported benchmark-container findings verified resolved except one
  ledger item; its three ledger defects are fixed (`0897b2c7` + this commit). Scripts all PASS; scope PASS.
- `DURABLE_INDEPENDENT` review: **one MATERIAL finding remains in the frozen pack** — `B11_run-manifest.schema.json`
  `estimand_plan` enum and the `B11` template placeholder omit the documented default `THREE_ARM_FULL` required by
  `B13:28`/`B12:38`/`B16:134` and BQ-05, so a frozen manifest using the documented default fails validation (BQ-05
  is not closed end-to-end). Four MINOR naming/mirror findings are listed in `R5_REVIEW_EVIDENCE.md` §2.
- `ACCEPT_WITH_LIMITS` is not supportable as-is while R5-M1 is open.
- Ledger correction: `B16` records `[x] BLOCKED_DO_NOT_RUN` with the ready box unchecked; earlier ledger wording that
  claimed both boxes were unchecked was itself corrected here.

## r6 candidate: contract-close repair (current review state)

- Owner grant `G1-DOCS-CONTRACT-CLOSE` (Option A) authorized a bounded repair of exactly `R5-M1` and `R5-m1`…`R5-m4`.
- Frozen r6 candidate: `91a19397aadc1735add59c8624a703731c024540` / tree `9e1663e81d472f3456ac769cdefb508cd45541e3`;
  benchmark-pack tree `48dd00a0407601fb4aa9345c68d73988fb8e96d8`; predecessor `338973ff3fd711c1d137c6003d748fb8a1468dc1`.
- Repair summary (12 changed lines total across six benchmark files; no new field/schema version):
  `B11` `estimand_plan` enum is scope-only `THREE_ARM_FULL|REDUCED_TWO_ARM` in both schema locations and the template
  placeholder agrees; `B12`/`B13` use `frame_extraction_manifest_digest`; `B14`/`B15` assert B10-defined
  `judgment_status` plus `judgment_join_status` and contain no undefined `MISSING`; `B13` secondary list names
  `Recall@5/10`/`Irrelevant@5`; `B15` receipt mirrors `sampling_policy_digest`, `selected_stream_policy_digest`,
  `run_manifest_template_version`. `B07` ITT semantics, `B10`, `B16`, `B04`, `B17` untouched.
- RED reproduced on the predecessor schema before the fix; GREEN after; all validation scripts PASS
  (`instance_test.py`, `check_candidate_docs.py`, `build_b10_v3.py`, `c14n_check.py`, `join_check.py`).
- Review-count reconciliation: r5's "5 MINOR" = four document identities (`R5-m1`…`R5-m4`) + one ledger-integrity
  note already repaired in the r5 ledger close; not five document minors.
- Verdict: **pending** — independent read-only review of the frozen r6 candidate is dispatched; this file and
  `R6_REVIEW_EVIDENCE.md` will record the outcome and any residual open item before any `G1-DOCS-ADOPT` request.

## Disposition and limits

**Disposition:** `REVIEW_COMPLETE_ACCEPT_WITH_ISSUES` — the r5 documentation candidate is **not accepted as-is**;
`G1-DOCS-ADOPT` is **not ready for Owner review**. No benchmark document was modified by the r5 ledger-close grant.
For r6, repair is applied and its independent review is **pending**; r6 is not accepted or adopted by this record.

Any acceptance, if later granted, carries the durable reviewer's limits verbatim:

> Documentation-repair acceptance only for `2ec314d5` / pack `8501ddc2`: no benchmark execution and no
> model/media/provider/network authority; no empirical threshold, band, or Winner adoption; 15 provisional Owner
> decisions remain pending (A4,A5,A6,A9,N1,N2,N3,H1,E2,DG1,V2,NF1,M1,B1,B2); B16 = `BLOCKED_DO_NOT_RUN`; no Gate
> promotion, canonical-main integration, or PR publication. Any benchmark-doc change requires fresh review.
