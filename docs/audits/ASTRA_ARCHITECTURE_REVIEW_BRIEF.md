# Astra Architecture Review Brief

## Purpose

Conduct an independent architecture audit and design synthesis for the Video
Intelligence Pipeline. This is an orientation brief, **not** authorization to
implement code.

## Required reading sequence

1. Begin with `Video_Intelligence_Pipeline_Raporu_v1.0.md`.
2. Inspect `reference-pack/` and its provenance notes.
3. Open targeted paths in ignored `external/` only when the curated evidence
   leaves a concrete question unanswered.

## Reviewer mandate

Challenge the v1.0 report rather than merely approving it. Identify unnecessary
or missing components, premature complexity, hidden dependencies,
contradictions, stale model/SDK assumptions, and evidence gaps.

For every reference project, classify its viable role as one or more of:

- `WRAP`
- `ADAPT`
- `REIMPLEMENT`
- `BENCHMARK`
- `OPTIONAL`
- `IGNORE`

## Required design outcomes

The review must:

1. Compare `LOCAL`, `DEEPSEEK`, and `GEMINI` roles without assuming any choice
   is final; assess optional TwelveLabs roles separately.
2. Define one canonical, provider-independent data model and an evidence-class
   policy that distinguishes measured, matched, visually observed, and
   editorial inference values.
3. Define the minimum viable PoC, including its archive slice, benchmark
   methodology, objective acceptance gates, and failure/rollback behavior.
4. Separate semantic candidate windows from deterministic frame/PTS refinement.
5. Identify decisions that must be frozen before implementation and decisions
   that should remain reversible.
6. Produce a phased implementation strategy and a concise decision log.
7. Explicitly state **WHAT NOT TO BUILD YET**.

## Focused questions

- Should VDF remain a CLI/tool boundary rather than embedded code?
- What timestamp precision and provenance are required at each pipeline stage?
- Which retrieval modalities require independent vectors or fusion?
- What should be benchmarked before provider/model selection is frozen?
- How can source media, keys, costs, and external/reference boundaries stay
  protected throughout a future PoC?
- Which Google Video Analyzer UI concepts are reusable without preserving its
  client-side credential exposure or provider coupling?

## Non-goal

Do **not** implement a pipeline, provider adapter, database schema, search UI,
MCP server, export path, or benchmark harness during this audit. Return an
auditable design synthesis first.

## Phase-0.5 orientation

The repository now contains a bounded pre-Astra evidence packet:
`docs/audits/PRE_ASTRA_EVIDENCE_SYNTHESIS.md`, twelve stream memos under
`docs/research/pre-astra/`, and six cross-critiques under
`docs/research/pre-astra/cross-critiques/`. Read the synthesis before opening
individual memos. It identifies a staged ladder rather than one undifferentiated
PoC: a 60–120 minute local diagnostic, a later stratified benchmark, and only
then archive-scale reliability work. It also records the unresolved contracts
that Astra must assign: one source/run/assertion identity join, assertion-level
evidence classes, semantic-versus-PTS timing types, a fail-closed egress-policy
decision, and a minimal Gate-0 artifact boundary.

These are orientation constraints, not architecture approval. Provider/model,
vector-space, canonicalization, orchestration, editing/QC, and UI choices remain
reversible until measured evidence and the Astra decision log justify promotion.
