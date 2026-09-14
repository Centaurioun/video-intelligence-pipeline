# Gate 3 Sandbox Cross-Audit — Status Dashboard

**Planning branch:** `planning/gate3-sandbox-cross-audit-v1`  
**Common authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Authoritative Gate-3 maturity:** `M1_CONTRACTED`  
**Current experiment state:** `READY_TO_START_CANDIDATE_BUILD`  
**Setup verification:** independently checked against GitHub branch/file state on 2026-09-14

## Active branches

| Role | Branch | Verified setup SHA | State |
|---|---|---|---|
| Planning / coordination | `planning/gate3-sandbox-cross-audit-v1` | pre-refresh orchestration head `99d2cf3af5d05b15bc5ba25cc0ba67bb45ae531b`; this file refresh advances it by one commit | ACTIVE |
| Builder A | `experiment/gate3-builder-a-reuse-v1` | `b06143f6ee81177cb7a466d1f568a1e0b66900b1` | ROLE_READY |
| Challenger B | `experiment/gate3-challenger-b-v1` | `8bd703977fe3f0d96b7fd16f0d579eeadca7c2b0` | ROLE_READY |
| Master Auditor | `audit/gate3-master-auditor-v1` | `4ee57eaa7da6403e3554e41382bd6808b6468628` | ROLE_READY |
| Cold Code Auditor | `audit/gate3-cold-code-auditor-v1` | `2f983feed2c533ac9d1bb613873485ffb803fc79` | ROLE_READY |
| Historical early sandbox | `experiment/gate3-chatgpt-sandbox-v1` | `5624e1b67cddfbcc86198f15c9e86ef9dae0b4f8` | FROZEN_HISTORY |

## Deliberately deferred branches

These are **not created yet** because their correct base SHA is not knowable until later:

- selected/hybrid candidate branch — after final reconciliation + owner checkpoint;
- DeepSeek validation/repair branch — from exact selected/hybrid frozen SHA.

## Stage checklist

- [x] Brainstorm architecture approved by owner
- [x] Current Gate-3 controller authority independently verified
- [x] Planning branch created
- [x] Cross-audit design committed
- [x] Cross-audit execution plan committed
- [x] Builder A branch created from common authority base
- [x] Challenger B branch created from common authority base
- [x] Master Auditor branch created from common authority base
- [x] Cold Code Auditor branch created from common authority base
- [x] Builder A role contract committed
- [x] Challenger B role contract committed
- [x] Master Auditor role contract committed
- [x] Cold Code Auditor role contract committed
- [x] Initial branch topology independently verified
- [ ] Builder A Candidate A frozen
- [ ] Challenger B Candidate B frozen
- [ ] Master A-only audit frozen
- [ ] Master B-only audit frozen
- [ ] Master A-vs-B comparison frozen
- [ ] Cold A-only audit frozen
- [ ] Cold B-only audit frozen
- [ ] Cold A-vs-B comparison frozen
- [ ] Master review of Cold baseline audits frozen
- [ ] Cold review of Master baseline audits frozen
- [ ] Final reconciliation frozen
- [ ] Owner checkpoint selects candidate/hybrid path
- [ ] Selected/hybrid candidate branch created
- [ ] Selected/hybrid candidate frozen
- [ ] DeepSeek validation/repair branch created from selected SHA
- [ ] DeepSeek Mac-local validation complete
- [ ] Bounded repair complete or experiment stopped `NEEDS_WORK`
- [ ] Integration decision recorded

## Current next actions

1. Start **Builder A** in a branched copy of the context-rich Gate-3 chat using the Builder A kickoff prompt.
2. Start **Challenger B** in a fresh ChatGPT session using the Challenger B kickoff prompt. It must remain blind to Builder A implementation until its own freeze.
3. A fresh **Cold Code Auditor** session may be created/bootstrap-verified now, but it must not inspect candidate code until exact candidate freeze SHAs are supplied.
4. This original chat remains **Master Auditor / coordinator** and does not write Candidate A or B.
5. Do not begin baseline audits until both relevant candidate freezes exist.

Builder A and Challenger B may execute concurrently because they have isolated branches and are forbidden from reading each other's implementation before freeze.

## Stop conditions

Stop and return to the owner if any role attempts to:

- write another role's branch;
- write Gate-3 controller or canonical main;
- widen authorization to protected media/provider/model/production work;
- claim Gate maturity promotion;
- read sealed auditor reports early;
- read the other candidate early where independence forbids it;
- require a destructive Git operation;
- begin an unbounded repair/review recursion.

## Evidence rule

No checkbox is marked complete from an agent's narrative alone. Exact branch/SHA/file state must be verified. Runtime GREEN additionally requires fresh local execution evidence tied to the exact frozen candidate SHA.