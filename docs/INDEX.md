# Project Reading Order

This workspace intentionally separates current architecture decisions, historical
design/evidence context, curated references, and complete external source trees.

For a **new specification-drafting task**, read in this order:

1. [Project README](../README.md)
2. [Workspace guidance](../AGENTS.md)
3. [Post-Astra six-cycle refinement](audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md)
4. [Architecture decision package](audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md)
5. [Architecture decision register](architecture/ASTRA_DECISION_REGISTER.md)
6. [Canonical contracts](architecture/CANONICAL_CONTRACTS.md)
7. [Gate-0 experiment contract](architecture/GATE_0_EXPERIMENT_CONTRACT.md)
8. [Implementation-spec v1.1 lifecycle stub](implementation-spec-v1.1.md)

For **architecture provenance and challenge history**, continue with:

9. [Astra six-cycle ledger](audits/ASTRA_SIX_CYCLE_LEDGER.md)
10. [Phase-0.5 evidence synthesis](audits/PRE_ASTRA_EVIDENCE_SYNTHESIS.md)
11. Phase-0.5 cross-critiques in `research/pre-astra/cross-critiques/`
12. Phase-0.5 stream memos in `research/pre-astra/`
13. Astra reviewer memos in `research/astra/`
14. [Astra architecture review brief](audits/ASTRA_ARCHITECTURE_REVIEW_BRIEF.md)
15. [Authoritative v1.0 report](../Video_Intelligence_Pipeline_Raporu_v1.0.md)
16. [Phase-0 requirement traceability](audits/PHASE_0_REQUIREMENT_TRACEABILITY.md)
17. [Phase-0 six-cycle ledger](audits/PHASE_0_SIX_CYCLE_LEDGER.md)

For **reference-source evidence**, use this order:

18. [Reference manifest](../reference-pack/manifest.yaml)
19. Per-source `reference-pack/<id>/NOTES.md`
20. Selected `reference-pack/<id>/source/` files
21. `external/<id>/` only when a focused, recorded question requires full-source
    context

The v1.0 report remains preserved historical design authority for what was
originally proposed, but it is no longer the current architecture contract where
later audited decisions supersede it. The post-Astra refinement records factual
and consistency corrections to the initial architecture closeout.

The implementation specification has **not** yet been drafted. Its architecture
audit prerequisite is complete, so the next authorized planning task is a
bounded Gate-0 specification draft. Neither this reading order nor the
architecture package authorizes production implementation or real-archive
execution.
