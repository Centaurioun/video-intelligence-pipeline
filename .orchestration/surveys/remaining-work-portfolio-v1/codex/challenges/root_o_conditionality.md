# Root-O Conditionality Challenge

**Portfolio:** `remaining-work-portfolio-v1`
**Goal:** `codex-remaining-work-survey-v1`
**Challenge:** `root_o_conditionality`
**Base:** `72c71b7474968fa2dc88ecf9145489226a4cc986`
**Scope:** read-only challenge of Root-O state and dependency edges; this memo is the only write.

## Evidence checked

- First-wave Codex reports: `lanes/root_o_state.md`, `git_lineage.md`, `portfolio_dag.md`, `alternative_designs.md`, `gate0.md`, `gate1.md`, and `gate2.md`.
- Local and locally recorded `origin/*` refs for Root-O and Roots I–N, as observed without fetching. Current checkout `HEAD` remains the specified base.
- Root-N handoff at `d9533a4f1998717984f5cb1e46e6259da54ec2ef`; Root-M handoff at `b6265e3d758b7d66937852165f7432f78b22a170`.
- Root-O remediation handoff/evidence at `30ba5837a20885f262aff49338789b4b61a0be64`, final recertification ref `19f96fe41852ef1856e608c86107992ae54111e1`, reviewed subject `79770e70472b261b94dd53acaf0b13a4ba720a57`, and locally recorded remote-tracking Root-O remediation ref `13e42a16aaae9ee117abd30059bf56079617695d`.
- Root-N’s frozen builder inputs and order in its handoff; current task/authority boundaries recorded in `root_o_state.md`, `alternative_designs.md`, and Gate reports.

## Root-O current-state correction

**Fact — first-wave account is stale at the ref level.** `root_o_state.md` and `alternative_designs.md` report the remediation attempt as stopped at local `30ba5837` (`BLOCKED_ENVIRONMENT`, no candidate) and call `13e42a16` a remote-only test delta. In the observed local ref database, `origin/execution/.../root-o-recert-001-authority-boundary-remediation-v1` resolves to `13e42a16`, and `git log 30ba5837..13e42a16` shows six commits, not a test-only append. The tip changes `src/vip_fvs/cli.py`, `pilot_authorization.py`, `real_source_service.py` and multiple unit/integration/adversarial tests. It deletes the prior branch’s `handoff.json`, `PROBLEMS.json`, `REPAIR_EVIDENCE.json`, `REVIEW.md`, `VERIFICATION_LEDGER.json`, and `CONTEXT.md`.

**Fact — neither state is accepted as closure.** The old `30ba5837` record remains evidence that its attempt was blocked and did not establish behavioral RED. The newer `13e42a16` tree has substantial implementation/test changes, but the exact tip contains no replacement Root-O handoff/evidence files at the inspected path, and the reports supply no verified task authorization, sanctioned-runtime result, test result, or disposition for this newer tree. Therefore describe `13e42a16` as an **unadjudicated implementation candidate**, not “only tests,” not a verified repair, and not Root-O completion. The checked refs are local observations; no live remote fetch was performed.

**Fact — immutable earlier blocker remains the last durable recertification result.** At reviewed subject `79770e70`, final recertification ref `19f96fe4` recorded `PROB-ROOT-O-RECERT-001`: exported `prepare_real_source` could bypass required owner-envelope validation, including digest/expiry and selected-stream binding. The later `13e42a16` edits may address it, but no acceptance follows from code presence. Prior `PROB-ROOT-O-012` temporal follow-up and `PROB-ROOT-O-001` Gate-2 convergence also lack a final accepted disposition in the cited records; `PROB-ROOT-O-002` had recorded authority-link ratification; `PROB-ROOT-O-007` remains outside the package.

## Dependency classifications

| Work item | Classification relative to Root-O | Evidence-based disposition |
|---|---|---|
| Root-O `PROB-ROOT-O-RECERT-001` closure | **Part of Root-O** | One bounded owner must adjudicate authority/runtime and the `13e42a16` candidate, bind exact code and evidence heads, then verify and recertify. It owns `prepare_real_source` plus its CLI/reload authority path. |
| Root I–M candidate capabilities and Root-N integration | **Hard dependency on a future frozen Root-O candidate/milestone SHA for software-closure claim** | Root-N handoff names candidate `458960a855800ff915a7ab26f7f511f6dcfbf557`, says `ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O`, and states Root O had not been performed/consumed. It records exact I→J→K→L→M integration and frozen input heads. The first-wave DAG’s broad A–E writers are therefore stale as new parallel product Goals; avoid reissuing them. Root-O review/closure must bind a specified candidate before a combined software-completion claim. |
| Optional Gate-1 synthetic preregistration/corpus-review preparation on separate documents | **Independent NOW, conditional on a separately scoped/authorized Goal** | `alternative_designs.md` §Track B says it can be independent if desk/synthetic, reversible, disjoint, and uses no real corpus/provider/model/heavy execution. It is not a prerequisite for Root-O. |
| Root I Gate-0 runtime closure / candidate A (T00–T11) | **Already completed candidate; new Pilot-1 work is a separate authority-gated item** | Root I appears as a frozen Root-N input. `gate0.md` says Issue #14 synthetic closure is later than Issue #12 and Pilot 1 remains unactivated. Neither should be reopened or treated as a Root-O dependency without a specific defect/authority. |
| Root J Gate-1 framework / candidate E | **Already completed candidate; real comparison is hard-gated elsewhere, not on Root-O** | Root J is a frozen Root-N input. `gate1.md` places real comparison behind a valid Gate-0 terminal receipt, frozen preregistration, corpus/reviewer assignment, and distinct authorization. Synthetic preparation can remain independent; Root-O is not named as its scientific execution prerequisite. |
| Root K semantic/multi-source work / candidates B–C | **Already completed candidate; no current writer inferred** | Root K is a frozen Root-N input with an interface digest. Do not launch B/C again based on the older DAG. Any new follow-up needs a specific uncovered capability and explicit paths; no such Root-O edge is established by these reports. |
| Root L Gate-2 reliability work | **Already completed candidate; broader Gate-2 continuation is separately parked** | Root L is a frozen Root-N input. `gate2.md` records real-outcome work parked on Gate-local dependencies and owner direction. Earlier `PROB-ROOT-O-001` acceptance on the selected combined candidate remains to be adjudicated through Root-O evidence; this does not make new Gate-2 expansion a Root-O repair lane. |
| Root M editorial/render/QC work / candidate D | **Already completed candidate; further shared-surface writer must wait for Root-O disposition** | Root M is a frozen Root-N input and its output is integrated in Root N. Its handoff names VIP-FVS service, plan, receipt, and verifier paths; any new writer touching service authorization, temporal/provenance, shared verifier/receipt/QC or manifest/schema surfaces must wait for Root-O ownership/freeze. Purely disjoint downstream design/read-only preparation can proceed if separately authorized. |
| Canonical-main integration, Gate promotion, archive/provider/model/production execution | **Not implied by Root-O; separate owner authority required** | Root-O records and current portfolio rules keep these outside closure. No DAG edge makes them automatic successors. |

## Conditional DAG

```text
Root-O authority/runtime adjudication
  -> exact candidate + evidence binding (adjudicate 13e42a16; do not assume it)
  -> single-owner authorization-boundary repair, if still required
  -> focused verification on exact candidate
  -> fresh Root-O recertification / disposition of carried Problems
  -> only then: software-architecture completion claim for the bound Root-N candidate

Gate-1 synthetic preparation (disjoint, authorized)  ||  Root-O chain
Gate-1 real comparison <- accepted Gate-0 receipt + frozen preregistration/data/reviewer authority
```

The last Root-O arrow is about the combined Root-N software-closure claim. It does **not** create a universal hard dependency from Root-O to every future Goal. In particular, Gate-1 synthetic prep is separable, and the Gate-1 memo specifies its real-comparison prerequisite independently. Any new work that consumes or edits Root-O’s authorization/API contract, or claims the integrated Roots I–N software closure, must bind to a future exact Root-O candidate/milestone SHA. Root-O is currently **candidate-present, evidence/disposition-missing**, not simply environment-blocked and not complete.

## Challenge conclusion

The earlier “Root-O first, park broad work” recommendation is sound for shared authorization writers and the final integrated software-closure decision, but too broad if read as a portfolio-wide stop. Independent, disjoint preparation can proceed when separately commissioned. The older proposed A–E roots mostly map to completed Roots I–M and should not be rescheduled. Root-O’s latest recorded tip changes the stale-state narrative: reconcile its authority, exact candidate, runtime, test evidence, and deleted durable state before deciding whether to repair again or recertify.

**NOT_OBSERVED:** live remote state after the locally recorded tracking refs; authorization/disposition for `13e42a16`; whether its changes pass; whether its source repair fully closes `PROB-ROOT-O-RECERT-001`, `-012`, or `-001`; and current owner commissioning of optional parallel prep. No tests, provider/model calls, archive/media operations, Git ref mutations, or product edits were performed.

## Handoff

- `STATUS=COMPLETE` (read-only challenge)
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986` (memo only; no commit)
- `CHANGED_PATHS=.orchestration/surveys/remaining-work-portfolio-v1/codex/challenges/root_o_conditionality.md`
- `OPEN_PROBLEM_IDS=PROB-ROOT-O-RECERT-001; PROB-ROOT-O-012; PROB-ROOT-O-001; PROB-ROOT-O-007 (excluded/deferred); PROB-ROOT-O-002 (ratified, monitor only)`
- `BLOCKER=NONE_FOR_SURVEY; Root-O candidate adjudication/disposition remains NOT_OBSERVED`
