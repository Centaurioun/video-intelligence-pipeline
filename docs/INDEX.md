# Project Reading Order

This workspace intentionally separates current architecture/specification,
repository process contracts, historical design/evidence context, curated
references, and complete external source trees.

For a **new Gate-0 planning task**, read in this order:

1. [Project README](../README.md)
2. [Workspace guidance](../AGENTS.md)
3. [Main-agent synchronization protocol](architecture/MAIN_AGENT_SYNC_PROTOCOL.md)
4. [Subagent lane protocol](architecture/SUBAGENT_LANE_PROTOCOL.md)
5. [Gate-0 implementation specification v1.1](implementation-spec-v1.1.md)
6. [Gate-0 implementation specification v1.1.1 erratum](implementation-spec-v1.1.1-erratum.md)
7. [Gate-0 specification normalization review](audits/GATE0_SPEC_NORMALIZATION_REVIEW.md)
8. [Gate-0 experiment contract](architecture/GATE_0_EXPERIMENT_CONTRACT.md)
9. [Canonical contracts](architecture/CANONICAL_CONTRACTS.md)
10. [Architecture decision register](architecture/ASTRA_DECISION_REGISTER.md)
11. [Post-Astra six-cycle refinement](audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md)
12. [Architecture decision package](audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md)
13. [Subagent lane six-cycle refinement](audits/SUBAGENT_LANE_PROTOCOL_SIX_CYCLE.md)
14. [Main-agent sync six-cycle refinement](audits/MAIN_AGENT_SYNC_PROTOCOL_SIX_CYCLE.md)

For **architecture provenance and challenge history**, continue with:

15. [Astra six-cycle ledger](audits/ASTRA_SIX_CYCLE_LEDGER.md)
16. [Phase-0.5 evidence synthesis](audits/PRE_ASTRA_EVIDENCE_SYNTHESIS.md)
17. Phase-0.5 cross-critiques in `research/pre-astra/cross-critiques/`
18. Phase-0.5 stream memos in `research/pre-astra/`
19. Astra reviewer memos in `research/astra/`
20. [Astra architecture review brief](audits/ASTRA_ARCHITECTURE_REVIEW_BRIEF.md)
21. [Luna Gate-0 six-cycle ledger](audits/LUNA_GATE0_SIX_CYCLE_LEDGER.md)
22. [Authoritative v1.0 report](../Video_Intelligence_Pipeline_Raporu_v1.0.md)
23. [Phase-0 requirement traceability](audits/PHASE_0_REQUIREMENT_TRACEABILITY.md)
24. [Phase-0 six-cycle ledger](audits/PHASE_0_SIX_CYCLE_LEDGER.md)

For **reference-source evidence**, use this order:

24. [Reference manifest](../reference-pack/manifest.yaml)
25. Per-source `reference-pack/<id>/NOTES.md`
26. Selected `reference-pack/<id>/source/` files
27. `external/<id>/` only when a focused, recorded question requires full-source
    context

For **multi-agent execution history**, use the current task's
`docs/agent-runs/<run_id>/ledger.md` and lane memos after the governing task has
created them. These files are the durable detail surface; completed child agents
should not be asked to restate full work into the main chat context.

For the current Issue #8 closeout, use
`audits/ISSUE8_GATE0_V1_1_1_ERRATUM_CLOSEOUT.md` together with
`agent-runs/run-20260912-issue8-dispatch-repair/ledger.md` and its lane memos.

For every repo-working main-agent turn, the local canonical `main` and
`origin/main` are synchronized at both turn boundaries according to
`architecture/MAIN_AGENT_SYNC_PROTOCOL.md`. Subagent lane branches remain local
by default and become remotely durable through main-agent integration, not by
pushing one remote branch per child.

The v1.0 report remains preserved historical design authority for what was
originally proposed, but it is no longer the current architecture contract where
later audited decisions supersede it.

Gate-0 Implementation Specification v1.1 has explicit user approval for
**implementation planning only**. The next authorized task may invoke
`writing-plans`; neither this reading order nor that approval authorizes
production implementation, real-archive execution, model download, provider
request, cloud egress, or later gates.
