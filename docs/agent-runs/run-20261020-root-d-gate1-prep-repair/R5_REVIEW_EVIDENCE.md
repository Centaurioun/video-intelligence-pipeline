# r5 Documentation-Candidate Reviewer Evidence

**Run:** `run-20261020-root-d-gate1-prep-repair` · **Grant context:** `G1-DOCS-LEDGER-CLOSE` (evidence-only)
**Candidate under review (frozen):** `2ec314d5e20fd37800da2c51822f47ce293ec29a` / tree
`852fbdb5bd5a18b98a0ec8bef67ef00ffaf54830`; benchmark-pack tree
`8501ddc2ea821e58d0d3b88d70e461a0c11c89c8`; authorized base `0b312e8e325fa66614a80f64aa7c0a4cf5aa0824`.
**This file records reviewer evidence only.** It changes no benchmark document and grants no authority.

## Evidence classes

- `RETURNED_IN_SESSION` — a review that actually executed and returned to the Root during this run, recorded here in
  substance with its reviewed identities and findings.
- `DURABLE_INDEPENDENT` — a new independent review executed specifically for the G1-DOCS-LEDGER-CLOSE grant.

## 1. r5 candidate review — `RETURNED_IN_SESSION`

| Field | Value |
| --- | --- |
| Reviewer route | DeepSeek-V4.1-Flash (`deepseek-official/deepseek-flash`), reasoning Low, read-only |
| Reviewed HEAD | `d8f93d4a242dc7422efff5ab5ae5b5e370ba005c` (tree `edb49c62bc910201aa6612870cb97efb52b50101`) |
| Reviewed candidate | `2ec314d5…` / tree `852fbdb5…`; pack tree `8501ddc2…` |
| Verdict | `ACCEPT_WITH_ISSUES` — no blocking, no scope violation |
| Scripts observed | five committed validation scripts — all PASS, exit 0 |
| Scope observed | PASS — 16 modified + 3 added benchmark docs + run-dir evidence; B04/B17 byte-identical; docs diff empty after candidate |
| State observed | `B16 BLOCKED_DO_NOT_RUN`; no execution/model/media/winner claim |

Per-item disposition at that review:

| # | Item | Status then | Later action |
| --- | --- | --- | --- |
| 1 | Register authority block still asserted pre-grant facts | NOT_RESOLVED | fixed in ledger commit `0897b2c7` |
| 2 | README §1/§2 phase-labelled | RESOLVED | — |
| 3 | B10 attachment equals committed schema; auditor rejects divergence | RESOLVED | — |
| 4 | B16 blocked note cites r4 | RESOLVED | — |
| 5 | B16 H08 freezes N1 alongside NF1 | RESOLVED | — |
| 6 | `c14n_check.py` per-artifact composite CSV keys | RESOLVED | — |
| 7 | Receipt vocabulary `IMPLEMENTED_IN_CANDIDATE` | RESOLVED | — |

Defects then raised: duplicate `superseded_candidates`; stale "current r4" label in `REVIEW_RECORD`; README §10
dangling references. First two fixed in `0897b2c7`; the §10 references are fixed by the ledger-close commit.

## 2. r5 candidate review — `DURABLE_INDEPENDENT`

| Field | Value |
| --- | --- |
| Reviewer route | DeepSeek-V4.1-Flash (`deepseek-official/deepseek-flash`), reasoning Low, read-only |
| Reviewed candidate | `2ec314d5…` / tree `852fbdb5…`; pack tree `8501ddc2…` (confirmed as the 21-file pack tree) |
| Worktree HEAD at review | `0897b2c77a2f75ad6e2656348e9613477d555989` (ledger-only after candidate) |
| Verdict | **`ACCEPT_WITH_ISSUES`** — 1 MATERIAL, 5 MINOR |
| `ACCEPT_WITH_LIMITS` supportable? | **NO as-is** — a material contract contradiction remains in the frozen docs |
| Scripts observed | five committed validation scripts — all PASS, exit 0; B10/B11 draft-2020-12 meta-valid; B11 template-vs-schema 0 errors; B02/B11 YAML parse OK; CSV widths 12/25/13/11; `git diff --check` clean |
| Change shape verified | exactly 16 modified + 3 added vs base; B04 `5a61cc29…` / B17 `f47143a4…` byte-identical |
| r5 fixes ledger-only? | **YES** — `git diff 2ec314d5..0897b2c7 -- docs/benchmarks` empty; only the four run-dir files changed |

### Open findings from the durable review

| ID | Severity | Finding | Required action |
| --- | --- | --- | --- |
| R5-M1 | **MATERIAL** | `B11_run-manifest.schema.json` `estimand_plan` enum is `{ITT_FROZEN_DENOM, REDUCED_TWO_ARM}` and the `B11` template placeholder encodes the same pair, while `B13:28`/`B12:38`/`B16:134` and BQ-05 require the default `THREE_ARM_FULL`. A frozen manifest using the documented default fails validation (reproduced: `THREE_ARM_FULL` rejected). BQ-05 is therefore **not closed end-to-end**. | New bounded docs-repair grant: add `THREE_ARM_FULL` to both enums and correct the template placeholder (or explicitly accept the deviation in writing). |
| R5-m1 | MINOR | `B12:292`/`B13:311` use `frame_extraction_digest`; canonical name is `frame_extraction_manifest_digest` (`B08:41`, `B10:35`, `B18:51`). | Align name or define an alias in the follow-up docs repair. |
| R5-m2 | MINOR | `B15:77`/`B14:124` use `judgment_status=MISSING`, which is undefined in `B05:211`/the B10 enum. | Use `judgment_join_status` or define `MISSING`. |
| R5-m3 | MINOR | `B13:68/90` secondary hierarchy omits Recall@5/10 and Irrelevant@5 although `B07:185`/`B12:100-103` treat them as secondary metrics. | Add to the B13 secondary list. |
| R5-m4 | MINOR | `B15:154-166` audit receipt omits `sampling_policy_digest`, `selected_stream_policy_digest`, `run_manifest_template_version` required by the BQ-13 mirror. | Add the missing receipt fields. |

The durable review's own limits statement (adopted verbatim as the limits boundary for any future acceptance):

> Documentation-repair acceptance only for `2ec314d5` / pack `8501ddc2`: no benchmark execution and no
> model/media/provider/network authority; no empirical threshold, band, or Winner adoption; 15 provisional Owner
> decisions remain pending (A4,A5,A6,A9,N1,N2,N3,H1,E2,DG1,V2,NF1,M1,B1,B2); B16 = `BLOCKED_DO_NOT_RUN`; no Gate
> promotion, canonical-main integration, or PR publication. Any benchmark-doc change requires fresh review.

## 3. Disposition

**r5 documentation candidate: `REVIEW_COMPLETE_ACCEPT_WITH_ISSUES` — NOT ACCEPTED as-is.**
`ACCEPT_WITH_LIMITS` is not supportable while R5-M1 remains open, because the frozen pack contains an internal
contract contradiction (B11 vs B12/B13/B16). The ledger records this honestly rather than asserting acceptance.

**G1-DOCS-ADOPT readiness: NOT READY for Owner review.** The remaining path is one of:
1. a new bounded **docs-repair grant** to fix R5-M1 and the four MINOR findings in the frozen pack (the smallest
   change is the `estimand_plan` enum + template placeholder); or
2. an explicit Owner decision accepting the `THREE_ARM_FULL` deviation as recorded, with the consequence that the
   default estimand cannot be represented in a frozen run manifest.

No benchmark document was modified by this ledger-close grant. The 15 provisional Owner decisions remain pending and
`B16` remains `BLOCKED_DO_NOT_RUN`.
