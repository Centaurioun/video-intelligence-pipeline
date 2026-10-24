# Independent Review Record — Gate-1 Repair Packet, r5 Candidate, r6 Contract-Close Candidate and r7 Corrections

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
| 7 | r6 documentation candidate (**contract-close**) | candidate `91a19397a…`; tree `9e1663e81…`; pack tree `48dd00a04…`; authorized base `338973ff3…` | `ACCEPT_WITH_ISSUES` — two independent read-only reviews: contract/pack (0 BLOCKING/MATERIAL; 3 MINOR) and ledger-integrity (2 MATERIAL + 4 MINOR) | contract MINOR 1–2 repaired in r7; contract MINOR 3 (`README_VALIDATION.md`) is out of the literal write set → recorded residual; ledger findings corrected in the ledger commit |
| 8 | r7 documentation candidate (**review corrections**) | candidate `b3321a322…`; tree `06653f378…`; pack tree `641ed5b10…`; parent `c6539ffad2…` (r6 ledger); benchmark delta vs r6 = `B13:91` only | `ACCEPT_WITH_ISSUES` — independent read-only delta review: B13 delta contract-clean; 1 MATERIAL evidence-text defect and 3 MINOR ledger inconsistencies, all repaired in the following ledger commit | `R6_REVIEW_EVIDENCE.md` §5; residual: `README_VALIDATION.md` staleness outside the write set |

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

## r6 candidate: contract-close repair — reviewed; corrections in r7

- Owner grant `G1-DOCS-CONTRACT-CLOSE` (Option A) authorized a bounded repair of exactly `R5-M1` and `R5-m1`…`R5-m4`.
- Frozen r6 candidate: `91a19397aadc1735add59c8624a703731c024540` / tree `9e1663e81d472f3456ac769cdefb508cd45541e3`;
  benchmark-pack tree `48dd00a0407601fb4aa9345c68d73988fb8e96d8`; predecessor `338973ff3fd711c1d137c6003d748fb8a1468dc1`.
- r7 review-correction candidate: `b3321a3220831c671041442197e97353f117880a` / tree `06653f3785b7f8935590c24f88d5790bbc20be99`; pack tree `641ed5b10af61c8cdf0c6316ecc5bd575a3b1b79`;
  immediate predecessor r6.
- Repair summary: **13 insertions + 9 deletions = 22 changed lines across six benchmark files, net +4** (plus the
  two validation scripts); r7 adds one line pair in `B13:91`. No new field/schema version/estimator/threshold.
  `B11` `estimand_plan` enum is scope-only `THREE_ARM_FULL|REDUCED_TWO_ARM` in both schema locations and the template
  placeholder agrees; `B12`/`B13` use `frame_extraction_manifest_digest`; `B14`/`B15` assert B10-defined
  `judgment_status` plus `judgment_join_status` and contain no undefined `MISSING`; `B13` secondary list names
  `Recall@5/10`/`Irrelevant@5`; `B15` receipt mirrors `sampling_policy_digest`, `selected_stream_policy_digest`,
  `run_manifest_template_version`. `B07` ITT semantics, `B10`, `B16`, `B04`, `B17` untouched.
- RED: observed in-session on the unmodified predecessor worktree before the schema edit, and re-proved structurally
  by the committed fixture against the `git show 338973ff3fd711c1d137c6003d748fb8a1468dc1:…` predecessor blob. GREEN after the fix; all validation
  scripts PASS (`instance_test.py`, `check_candidate_docs.py`, `build_b10_v3.py`, `c14n_check.py`, `join_check.py`).
- Review-count reconciliation (corrected): r5's "5 MINOR" is **not** verifiable as five document minors — the
  preserved r5 evidence enumerates four (`R5-m1`…`R5-m4`). A ledger-integrity note was present at the durable-review
  HEAD `0897b2c7` (`REVIEW_RECORD.md:61`) and is a plausible fifth item, but its identity is
  `NOT_ENUMERATED_IN_PRESERVED_EVIDENCE`; the note was replaced in `d1a0a3930`, not in `0897b2c7`/`338973ff`. No
  finding is dropped, duplicated or invented.
- **Contract/pack review (independent read-only): `ACCEPT_WITH_ISSUES`, no BLOCKING/MATERIAL.**
  MINOR 1 — `B13_WINNER_DECISION_RULES.md:91` cited a nonexistent `B07` §Recall/Irrelevant (real headings
  `B07:84 "## Recall@K"`, `:108 "### Recall@5 / Recall@10"`, `:170 "## Irrelevant-Result Burden"`); repaired in r7.
  MINOR 2 — the same line attached an eligible-subset/count notion to `Irrelevant@5` although `B07:174` defines
  `Irrelevant@K = count(grade 0 in top K)/K` (fixed denominator) and `B12:106` requires eligible counts only for
  Recall; repaired in r7. MINOR 3 — `attachments/validation/README_VALIDATION.md:22-25,:35` expected-output list is
  stale relative to the new B11 RED/GREEN check; outside the Owner's literal write set ("the two validation
  scripts") → recorded residual, not repaired.
- **Ledger-integrity review (independent read-only): `ACCEPT_WITH_ISSUES`.**
  MATERIAL 1 — `R6_REVIEW_EVIDENCE.md` cited as existing but absent → created by this ledger batch.
  MATERIAL 2 — register `docs_candidate` still named r5 → canonical identity set to r7 with r5/r6 preserved as
  superseded. MINOR 3 — "12 changed lines" → corrected to 13 insertions + 9 deletions (22 changed, net +4).
  MINOR 4 — fifth-MINOR repair-commit attribution → corrected (see reconciliation above). MINOR 5 —
  `check_candidate_docs.py` coverage overstatement → corrected. MINOR 6 — chronological-RED wording → corrected.
- Verdict for r7: `ACCEPT_WITH_ISSUES` (independent read-only delta review). The `B13:91` delta is contract-clean (existing `B07` citations, fixed-denominator `Irrelevant@5`, eligible counts only for `Recall@5/10`, no hierarchy/number change). One MATERIAL evidence-text defect (wrong r6→r7 range in `R6_REVIEW_EVIDENCE.md` §2) and three MINOR ledger inconsistencies were repaired in the following ledger commit; see `R6_REVIEW_EVIDENCE.md` §5.

## r8 candidate: R5 docs-stream repair — current review state

- **Source review:** independent R5 review `40e8c1cfc6da8f0fa83d9dfc44caebb3025863be` (`docs/agent-runs/2026-10-24-deepseek-pr-convergence/R5/`)
  dispositioned PR #123's pack (`9fabe2d58c7fbd8c083d50d42d51d9eebcf4b159`) as
  `ADOPT_AS_NON_AUTHORITATIVE_DESIGN_REFERENCE_WITH_REPAIRS` and issued a DECISION_MATRIX of required
  documentation-stream repairs.
- **r8 candidate (current):** `f9a9ed278ff19f38a065e40ce8df86a84397f1dc` / tree `1ad277e63e5b40b746612c33bcb912e788ade680` / pack tree `4989e01755a76e742ea5635bfa2088d2aec9903d` (branch
  `implementation/deepseek-pr-closure-20261024-gate1-docs`, base `17edacbe64983ae284f09a8386377200bf538ec3`).
  First R5 repair commit `ce5febd94d4699dc79da0a3017fc3bd5e3b5db3a` (tree `93dc6ea62…`, pack `044500db4…`),
  ledger commit `253b90f1b…`.
- **r8 change:** the R5 repairs are applied to `B00`, `B01`, `B02`, `B03`, `B05`, `B07`, `B12`, `B13`,
  `B14`, `B15`, `B16`, `B18` — M-01, M-02, M-03, M-04, M-05, M-09, S-01, S-02, S-03, S-04, S-05, the
  B18 reconciliation with `src/gate1/canonical_json.py`, and the estimand distinctness cross-reference.
  `M-08` and `M-13` are recorded `WITHDRAWN_BY_R5` (false positive / unsupported claim) and were not
  repaired. `M-06` remains an Owner decision with its `B02` placeholder open; `M-07` remains
  `PROVISIONAL_DESIGN`. The fifteen provisional Owner decisions are consolidated in one `B16` table.
- **Mandatory statuses kept:** every repaired document still carries `NOT_AUTHORIZED_FOR_EXECUTION`; `B16`
  remains `BLOCKED_DO_NOT_RUN`; the pack is `REPAIRED_PROPOSED` / `INFERRED_DESIGN` — a proposed protocol,
  not the implemented system. No benchmark-ready, frozen, execution-authorized, model-evidence or Gate-1
  promotion claim is made.
- **Adversarial review of the first r8 commit:** one independent read-only review of `ce5febd94` found **no
  BLOCKING** issues and rated the R5 closure matrix as M-01,M-02,M-03,M-04,M-05,M-09,S-01,S-02,S-03,B18 and the
  15-decision table CLOSED; M-06/M-07/M-08/M-13 `OUT_OF_SCOPE_BY_AUTHORITY`; S-04 and S-05 `PARTIAL`. It raised
  three MATERIAL self-contradictions and four MINOR defects, remediated in `f9a9ed278`:
  `D-1` one-query band-width predicate contradicted the nDCG/Turkish bands → scoped to Success@5/Success@1
  (`B16` F13, `B14` E12);
  `D-2` `B12` sensitivity scope contradicted the `B13` Step 11 operational trigger → aligned (`B12` §12.1);
  `D-3` one condition had three consequences → annotation-quality failure and guardrail inapplicability separated
  with one consequence each (`B05`, `B07`, `B13` Step 9, `B14` D14, `B15` E15, `B16` D11/D12);
  `D-4` receipt aliases → canonical `success5_band`/`success1_band`/`ndcg10_band`/`editorial_usefulness_band`/
  `irrelevant10_band`/`min_independent_reviewers`;
  `D-5` duplicated `B12` summary block merged, `NOT_APPLICABLE_UNATTESTED` item moved to §14;
  `D-6` receipt ancestry wording corrected (`9fabe2d` is a content source, not an ancestor);
  `D-7` stale `r2`/`r4` revision labels in `B12`/`B16` updated to r8. Review verdict: `ACCEPT_WITH_ISSUES`-class
  (no BLOCKING); remediation addresses all seven findings. The review did not accept the pack.
- **Validation:** all five scripts exit 0 from the r8 worktree root (re-run after the remediation commit);
  `check_candidate_docs.py` assertions
  were extended to require the repaired content positively (and never weakened). The mapping from R5
  finding to file/line because of these changes is in
  `docs/agent-runs/2026-10-24-deepseek-gate1-implementation-delivery/README.md`.
- **Review state:** `REPAIRED_PROPOSED_REVIEW_OPEN` — r8 is **not accepted**; it awaits an independent
  read-only review of the r8 delta. `G1-DOCS-ADOPT` remains **not ready for Owner review**.

## Disposition and limits

**Disposition:** `REVIEW_COMPLETE_ACCEPT_WITH_ISSUES` — the r5 documentation candidate is **not accepted as-is**.
r6 was independently reviewed `ACCEPT_WITH_ISSUES` (contract: no BLOCKING/MATERIAL, 3 MINOR; ledger: 2 MATERIAL +
4 MINOR); its in-scope minors and ledger findings are corrected in r7 and the following ledger commit. `r7` is not
accepted until its delta review verdict is recorded; `G1-DOCS-ADOPT` is **not ready for Owner review**. The r7 delta review verdict is recorded (`ACCEPT_WITH_ISSUES`; its ledger findings repaired).
The current candidate is r8, which applies the separate R5 docs-stream repairs; r8 is
`REPAIRED_PROPOSED_REVIEW_OPEN` and is not accepted, and `G1-DOCS-ADOPT` remains **not ready**. No benchmark
document was modified by the r5 ledger-close grant.

Any acceptance, if later granted, carries the durable reviewer's limits verbatim:

> Documentation-repair acceptance only for `2ec314d5` / pack `8501ddc2`: no benchmark execution and no
> model/media/provider/network authority; no empirical threshold, band, or Winner adoption; 15 provisional Owner
> decisions remain pending (A4,A5,A6,A9,N1,N2,N3,H1,E2,DG1,V2,NF1,M1,B1,B2); B16 = `BLOCKED_DO_NOT_RUN`; no Gate
> promotion, canonical-main integration, or PR publication. Any benchmark-doc change requires fresh review.
