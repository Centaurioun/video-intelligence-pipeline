# R10-A assembled delivery observations

**Campaign:** `VIP-CODEX-PRODUCT-COMPLETION-02`
**Ruling:** Architect RUL-016
**Lane:** R10-A
**Observation time:** 2026-12-27 02:38 UTC
**Candidate:** `973fed094fd4e5bde239e4162d0ec9cb86b90540`
**Tree:** `ed244adc0aa479b4c4a349a78f696dca13478c19`
**Parents:** `0811361a0e5bafb306fca3190682b301a970dced`, `ca794eeb889a23d9646f1d11bd4694e6f92b1317`
**Scope:** Attempt to observe the three assembled Workspace delivery gaps identified by R09-A, using generated-only state.

## Result

No new native or MCP observation was made. The current project handoff records `VIP06-PROBLEM-W06-A-001` as open: host default collection DB access had been reported, persistent effects were `NOT_OBSERVED`, containment was reported, and safe GUI launch/attachment was `NOT_ESTABLISHED` (`docs/project/01_CURRENT_STATE_AND_HANDOFF.md`, current handoff entry dated 2026-12-03). The same entry says not to perform trusted native use before the relevant isolation prerequisites are independently qualified. No safe assembled-app launch path or fresh isolation evidence was supplied with this packet. I therefore did not launch or attach to a GUI, manipulate Workspace state, or start an MCP process.

This is a safety blocker to the attempted observations, not evidence that the implementation fails. All three outcomes below remain `NOT_OBSERVED` on this candidate.

| Requested observation | Outcome on R10-A | Evidence and reason |
|---|---|---|
| A1. Actual assembled native Workspace Bridge interruption followed by supported reconnect/restart | `NOT_OBSERVED` | No app or Bridge process was launched. R09-A reports current-candidate headless Bridge close behavior and prior generated component recovery tests; it explicitly says the assembled native interruption/reconnect transition was not observed. Those results do not establish this transition. |
| A2. Isolated incompatible-runtime condition and user-facing fail-closed state | `NOT_OBSERVED` | No runtime was changed, app launched, or refusal UI observed. R09-A reports generated helper-level missing-artifact and MCP startup refusal tests; it explicitly says native Workspace missing/incompatible runtime presentation and recovery were not observed. Those tests do not establish the native UI outcome. |
| A3. Ordinary independent MCP client launched through assembled delivery and generated attributed retrieval | `NOT_OBSERVED` | No assembled delivery or MCP server/client was launched. R06 records an earlier controller-reported generated one-query stdio MCP parity journey on candidate `38b2e5b…`, accepted only for that bounded slice by RUL-012. R09-A states that assembled-delivery MCP retrieval was not rerun. Neither transfers to this candidate or demonstrates restart-stable references. |

## Evidence classes and lineage

- **Directly observed in this lane:** repository identity and clean branch state only. No native UI, Bridge interruption/reconnect, runtime refusal UI, MCP client sequence, generated retrieval output, recovery, or shutdown was directly observed.
- **Inherited, controller-reported native evidence:** R06 Workspace and one-query MCP observations, accepted by RUL-012 for the exact R06 synthetic scope. The R06 receipt identifies candidate `38b2e5b71f5f95cff3d850cf1c9b81d08d88b29b`; it is historical evidence and is not presented as a run on this lane.
- **Inherited generated/headless evidence:** R09-A reports five passing focused tests on candidate `90473f7819276a3a707af42e3d3bec22a8be6d56` (tree `74b5a36d64ca33c9b363e63903c1343edb95e5cd`) in an existing Python 3.13 project environment with `PYTHONPATH=src:experiments`. R08 separately summarizes generated component recovery tests on candidate `38b2e5b…`. These are test evidence from their stated candidate/environment and do not establish native assembled lifecycle behavior on R10-A.
- **Generated state and timebase:** no generated media or Workspace state was accessed or created in this lane. No timestamps, source PTS, or timebases were newly measured.
- **R09-C measurement opportunities:** none naturally observed; no workload or timing measurement was made.

## Commands and environment

The authorized read-only repository verification after branch binding was:

```text
pwd && git rev-parse --show-toplevel && git status --short --branch && git branch --show-current && git rev-parse HEAD && git rev-parse HEAD^{tree} && git rev-parse HEAD^1 && git rev-parse HEAD^2
```

Outcome: repository root matched the assigned isolated worktree; branch was `codex/vip-r10a-delivery-observations`; status was clean; HEAD, tree, and both parents matched the frozen base recorded above. No Python, Xcode, build, test, GUI, Bridge, or MCP command was run. No test failure or behavioral RED was observed. The local interpreter path and any machine-specific state are omitted.

## Boundaries and disposition

No installed application, operational library, Owner MCP configuration, trust infrastructure, real or protected media, credential, model, provider, or settings were accessed or modified. No implementation change was made. The native observations remain open pending a documented safe isolated launch/attachment route that addresses W06; no claim is made that RUL-016 itself closes that separate isolation issue.

**Changed path:** `docs/agent-runs/vip-codex-product-completion-02/R10-A-ASSEMBLED-DELIVERY-OBSERVATIONS.md`.
