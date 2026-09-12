# Issue #8 documentation-closeout review memo

- **Lane:** `docs-closeout`
- **Run:** `run-20260912-issue8-dispatch-repair`
- **Mode:** `REVIEW_ONLY`
- **Model/reasoning:** `gpt-5.6-luna` / `medium` (Luna Medium)
- **Base SHA:** `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- **Preflight:** PASS; HEAD, `origin/main`, and the assigned expected base matched, and the worktree was clean before this memo.

## Scope and checks

Reviewed the documentation/read-order/index and current Issue-8 evidence in:

- `docs/INDEX.md`
- `docs/agent-runs/run-20260912-issue8-dispatch-repair/ledger.md`
- `docs/agent-runs/run-20260912-issue8-dispatch-repair/lanes/canary.md`
- `docs/audits/ISSUE8_GATE0_V1_1_1_ERRATUM_CLOSEOUT.md`
- `docs/implementation-spec-v1.1.1-erratum.md`
- `docs/plans/2026-09-12-gate0-implementation.md`
- `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`

Commands included `git status --short --branch`, `git rev-parse HEAD`,
`git log --oneline --all`, targeted `rg` searches for Issue-8/dispatch/verdict
terms and recorded SHAs, and numbered reads of the affected sections.

## Findings

### BLOCKER — closeout audit is stale and contradicts the current run ledger

`docs/audits/ISSUE8_GATE0_V1_1_1_ERRATUM_CLOSEOUT.md:11-17,42-56,68-83`
describes the earlier `create_thread received invalid arguments` condition,
claims that no Issue-8 child was spawned, and reports the old synchronization
lineage (`018bf7f4...`, ledger checkpoint `585b635...`, receipt `6b5cbd56...`).
The current run ledger instead records the native
`collaboration.spawn_agent` mechanism with explicit Luna Medium pinning, a
passing isolated canary, and memo commit `3c9bb667...`
(`docs/agent-runs/run-20260912-issue8-dispatch-repair/ledger.md:14-22`); the
canary memo independently records `PASS` and the same model/reasoning
(`.../lanes/canary.md:1-24`). The assigned frozen SHA is `13204e2...`, not the
old closeout lineage. Therefore the audit’s current-tense “no child was
spawned” and “harness rejects” statements, old receipt SHAs, and final
`SYNCED` assertion are not evidence for this run. The old failure may remain
as historical context, but must be explicitly labeled historical and separated
from the current dispatch/certification status. The final verdict must be
recomputed from the actual post-remediation lane memos and final sync evidence;
it cannot be copied from the stale audit.

**Verdict:** `NEEDS_WORK` (closeout evidence/wording is not current-run
consistent). This blocks a READY closeout until corrected and re-certified.

### MAJOR — project reading order has a duplicate ordinal and omits the Issue-8 closeout surface

`docs/INDEX.md:13-22` numbers both the normalization review and experiment
contract as item `7`, shifting every later item’s displayed ordinal. This is a
mechanical read-order defect. The index also does not identify the current
Issue-8 closeout audit or the current run ledger as a named closeout evidence
surface; the generic execution-history paragraph (`:45-48`) is useful but does
not prevent a fresh reviewer from overlooking the stale audit/current-ledger
relationship. Renumber the sequence and add a bounded Issue-8 closeout pointer
(or an explicit statement that the audit is historical and the run ledger is
the current evidence source).

**Verdict:** `NEEDS_WORK` for documentation consistency; no architecture
change is implied.

### MAJOR — the plan declares two different authority lists

The plan’s top-level `Spec` list and Section 1 authority statement omit the
v1.1.1 overlay (`docs/plans/2026-09-12-gate0-implementation.md:11,26-30`),
while Section 2 explicitly declares that overlay as the current authority for
the discovery/policy, CLI, and gate-decision clauses (`:38`). A fresh execution
worker following only the prominent spec/authority declaration can therefore
miss the normative erratum. Add the erratum to both lists or state one
unambiguous canonical authority block that every worker is directed to read.
This is especially material because the same plan still contains the known
stale embedded `discovery_policy_decision` ownership sentence at `:436-440`,
which conflicts with the overlay’s scalar-reference-only contract.

**Verdict:** `NEEDS_WORK`; the discovery-owner lane independently identified
the embedded-decision contradiction, so this closeout should not declare the
plan single-valued until that paragraph is corrected.

## Overall disposition

`NEEDS_WORK`. No canonical files were edited. The assigned memo is the only
write in this lane. The current canary is positive, but it does not by itself
constitute the required fresh review/certification evidence; those statuses
must be recorded from the current native-dispatch lanes and then reflected in
an updated closeout audit with current SHAs and a current end-of-turn sync
receipt.

## Handoff

- **Changed paths:** this memo only.
- **Candidate base/head before commit:** `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe` (head will advance by this memo commit).
- **Blockers:** stale closeout audit, duplicate INDEX ordinal, split authority declarations, and stale embedded discovery-decision ownership in the plan.
- **No production code, tests, fixtures, schemas, runtime artifacts, or canonical documentation were changed.**
