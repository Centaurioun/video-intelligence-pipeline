# Project Reading Order

This workspace intentionally separates current architecture/specification,
repository process contracts, historical design/evidence context, curated
references, and complete external source trees.

For a **new Gate-0 planning task**, read in this order:

1. [Project README](../README.md)
2. [Workspace guidance](../AGENTS.md)
3. [Subagent lane protocol](architecture/SUBAGENT_LANE_PROTOCOL.md)
4. [Gate-0 implementation specification v1.1](implementation-spec-v1.1.md)
5. [Gate-0 specification normalization review](audits/GATE0_SPEC_NORMALIZATION_REVIEW.md)
6. [Gate-0 experiment contract](architecture/GATE_0_EXPERIMENT_CONTRACT.md)
7. [Canonical contracts](architecture/CANONICAL_CONTRACTS.md)
8. [Architecture decision register](architecture/ASTRA_DECISION_REGISTER.md)
9. [Post-Astra six-cycle refinement](audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md)
10. [Architecture decision package](audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md)
11. [Subagent lane six-cycle refinement](audits/SUBAGENT_LANE_PROTOCOL_SIX_CYCLE.md)

For **architecture provenance and challenge history**, continue with:

12. [Astra six-cycle ledger](audits/ASTRA_SIX_CYCLE_LEDGER.md)
13. [Phase-0.5 evidence synthesis](audits/PRE_ASTRA_EVIDENCE_SYNTHESIS.md)
14. Phase-0.5 cross-critiques in `research/pre-astra/cross-critiques/`
15. Phase-0.5 stream memos in `research/pre-astra/`
16. Astra reviewer memos in `research/astra/`
17. [Astra architecture review brief](audits/ASTRA_ARCHITECTURE_REVIEW_BRIEF.md)
18. [Luna Gate-0 six-cycle ledger](audits/LUNA_GATE0_SIX_CYCLE_LEDGER.md)
19. [Authoritative v1.0 report](../Video_Intelligence_Pipeline_Raporu_v1.0.md)
20. [Phase-0 requirement traceability](audits/PHASE_0_REQUIREMENT_TRACEABILITY.md)
21. [Phase-0 six-cycle ledger](audits/PHASE_0_SIX_CYCLE_LEDGER.md)

For **reference-source evidence**, use this order:

22. [Reference manifest](../reference-pack/manifest.yaml)
23. Per-source `reference-pack/<id>/NOTES.md`
24. Selected `reference-pack/<id>/source/` files
25. `external/<id>/` only when a focused, recorded question requires full-source
    context

For **multi-agent execution history**, use the current task's
`docs/agent-runs/<run_id>/ledger.md` and lane memos after the governing task has
created them. These files are the durable detail surface; completed child agents
should not be asked to restate full work into the main chat context.

The v1.0 report remains preserved historical design authority for what was
originally proposed, but it is no longer the current architecture contract where
later audited decisions supersede it.

Gate-0 Implementation Specification v1.1 has explicit user approval for
**implementation planning only**. The next authorized task may invoke
`writing-plans`; neither this reading order nor that approval authorizes
production implementation, real-archive execution, model download, provider
request, cloud egress, or later gates.
