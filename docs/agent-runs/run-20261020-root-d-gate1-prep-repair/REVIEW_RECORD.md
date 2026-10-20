# Independent Review Record — Gate-1 Documentation-Repair Candidate

**Reviewer route:** DeepSeek-V4.1-Flash (`deepseek-official/deepseek-flash`), reasoning **Low**, read-only worker.
**Reviews received:** two independent read-only reviews.
- Controlling (stricter): `ACCEPT_WITH_ISSUES` — 0 blocking, 4 material, 4 minor; reviewed HEAD `48a57f6d…`.
- Secondary: `ACCEPT` — 0 blocking; reviewed HEAD `51409504f`.
**Current documentation candidate (r5, reviewed):** `2ec314d5e20fd37800da2c51822f47ce293ec29a` / tree
`852fbdb5bd5a18b98a0ec8bef67ef00ffaf54830`; benchmark-pack tree `8501ddc2ea821e58d0d3b88d70e461a0c11c89c8`.
**Superseded candidates:** r4 `c5f25f2b…` (tree `43823a47…`), r3 `bec21c64e…` (tree `49c6c17c4…`).
**Earlier candidate:** `bec21c64e` / tree `49c6c17c4…` (pack `c4f60927…`), preserved as history.
**Authorized base:** `0b312e8e325fa66614a80f64aa7c0a4cf5aa0824` / tree `e215b0615fd467bac2f2ac01956584dd5f07f694`

## r4→r5 correction cycle

The r4 candidate review (`ACCEPT_WITH_ISSUES`: 1 material, 6 minor) confirmed **all eight r3 findings resolved** and
scope/labelling PASS, then raised seven small follow-ups. All were corrected in r5:
register authority block phase-labelled (pre-grant determination + received grant); README §1/§2 phase labels;
attachment synced to committed B10 with the auditor rejecting divergence; B16 note label corrected to r4 and H08 now
freezes N1; `c14n_check.py` implements per-artifact composite CSV keys; receipt vocabulary unified to
`IMPLEMENTED_IN_CANDIDATE`. A final review of r5 was requested.

## Controlling verdict and r4 disposition

The controlling verdict was `ACCEPT_WITH_ISSUES` (0 blocking, 4 material, 4 minor). Every reported defect was
adjudicated and corrected in r4:

| # | Severity | Defect | r4 disposition |
| --- | --- | --- | --- |
| 1 | MATERIAL | README §6/§7 claimed only ledger changed / benchmarks unchanged | **FIXED** — phase-scoped claims; Phase 2 explicitly lists the 16+3 changed docs |
| 2 | MATERIAL | Register dispositions still `DESIGN_COMPLETE_NOT_WRITTEN` | **FIXED** — `IMPLEMENTED_IN_CANDIDATE`; freeze_status `REPAIRED_PROPOSED` with `B16 BLOCKED` |
| 3 | MATERIAL | B06 exemplar `hit_id` violated the derived alias | **FIXED** — `Q001:SMP000001`; harness now asserts the rule |
| 4 | MATERIAL | B18 CSV sort key underspecified for `B17a` | **FIXED** — explicit per-artifact keys incl. B17a |
| 5 | MINOR | `c14n_check.py` domain table incomplete | **FIXED** — six domains added; self-tests PASS |
| 6 | MINOR | BQ-16 `judgment_id` not implemented in B10 | **FIXED** — optional `judgment_id` added to the hit contract |
| 7 | MINOR | B16 decision box unmarked | **FIXED** — `BLOCKED_DO_NOT_RUN` recorded with a no-execution note |
| 8 | MINOR | B11 schema `$id` version vs `schema_version` | **FIXED** — `run-manifest-schema:v2` |

The secondary review's `ACCEPT` remains recorded; the controlling review's issues were resolved before this record.
A new independent review of the r4 candidate is requested and its verdict will be appended.

## Secondary verdict (r3 candidate)

`ACCEPT` — no blocking or material defects.

## Evidence observed by the reviewer

| Check | Result |
| --- | --- |
| `build_b10_v3.py` (v3 delta audit, no undocumented drift, meta-valid) | PASS |
| `instance_test.py` (positive v3 instance + 6 negative controls) | PASS |
| `c14n_check.py` (`vip-c14n-v1` self-tests) | PASS |
| `join_check.py` (identity/join fixture, 0 alias/unresolved/conflict/unjudged) | PASS |
| `check_candidate_docs.py` (predicate IDs, provisional labels, pins, cross-refs, B04/B17, B16 state) | PASS |
| Scope: changed paths = 19 authorized benchmark docs + run-directory evidence only | PASS |
| `B04`/`B17` byte-identical to base (`5a61cc29…`, `f47143a4…`) | PASS |
| `B16` state: `BLOCKED_DO_NOT_RUN`; ready box unchecked | PASS |
| Provisional labels for A4/DG1/M1/H1 (PROVISIONAL_DESIGN + OWNER_DECISION_PENDING) | PASS |
| `B10` v3 / `B11` v3 pins | PASS |
| No execution/model/provider/media/winner claim introduced | PASS |

**Informational note (no change required):** both `B16` decision boxes are unchecked, which is the correct
pre-execution template state because no freeze is being performed. A recorded `freeze_status` is only expected when
a real pre-execution freeze is attempted; that remains blocked.

## Scope of this acceptance

This acceptance is limited to the **documentation-repair candidate**. It does not authorize benchmark execution,
empirical threshold adoption, model/media/provider activity, winner selection, Gate promotion, canonical-main
integration, or PR publication. `B16` remains `BLOCKED_DO_NOT_RUN`; the hard stop before authentic V2 SigLIP2 Base
validation remains in force.

## Follow-up needed

None for the candidate itself. The 15 provisional Owner decisions remain open and are listed in
`REPAIR_RECEIPT.md` §7 and `NEXT_AUTHORIZATION_PACKET.md` §2.
