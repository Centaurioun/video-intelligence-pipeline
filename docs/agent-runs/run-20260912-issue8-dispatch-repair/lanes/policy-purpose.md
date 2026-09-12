# Issue #8 review lane: policy purpose/use-context closure

## Lane receipt

- Lane: `policy-purpose`
- Mode: `REVIEW_ONLY` (no implementation edits)
- Branch: `agent/run-20260912-issue8-dispatch-repair/policy-purpose`
- Base/head at review start: `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- Model/reasoning: `gpt-5.6-luna` / `medium`
- Allowed write path: this memo only

## Verdict

`NEEDS_WORK` — the erratum closes the `PolicyUseContext` type shape, but it
does not close the discovery operation semantics for `HASH` and `PROBE`.

## Finding P1: discovery decision purpose conflicts with the identity map

The erratum requires the one T02 discovery decision to have
`purpose=DISCOVER` and says that discovery authorization permits
`DISCOVER/HASH/PROBE` (`docs/implementation-spec-v1.1.1-erratum.md:45-50`,
and the implementation plan at `docs/plans/2026-09-12-gate0-implementation.md:91-95`).
It then defines a closed context purpose and an identity operation-to-purpose
map: `HASH→HASH` and `PROBE→PROBE`; `require_allow` requires the decision
purpose to equal the context purpose (`erratum:55-65`). Consequently, passing
the T02 `DISCOVER` decision to `require_allow` for a HASH or PROBE context
fails the purpose equality check. The plan repeats both halves: one
`purpose=DISCOVER` decision (`plan:303-310`) and identity mapping with a sole
checker (`plan:264`).

This leaves an implementer unable to determine whether HASH/PROBE are (a)
operations covered by the single DISCOVER decision, (b) separate policy
decisions with purposes HASH and PROBE, or (c) inventory-local operations
that bypass `require_allow`. Options (b) and (c) would change the stated
one-decision/cardinality or checker contract unless explicitly specified.
The required oracles list PROCESS/CACHE_READ/PROJECTION_READ rejection but
has no HASH/PROBE positive/negative oracle (`erratum:67-74`).

### Required bounded repair

Choose and state one rule in both the erratum and plan, then add matching
oracles. The least disruptive rule appears to be: the single T02 discovery
decision with `purpose=DISCOVER` covers the three local discovery operations
`DISCOVER`, `HASH`, and `PROBE`; `require_allow` must compare the decision to
the operation's *authorized discovery purpose family* (or the mapping must
map `HASH` and `PROBE` to `DISCOVER`) while retaining exact identity for
`PROCESS`, `CACHE_READ`, and `PROJECTION_READ`. If identity mapping is
intended instead, define distinct HASH/PROBE decisions and revise the
one-decision/cardinality and discovery artifact requirements accordingly.
The contract must also state that no discovery decision authorizes egress,
proxy creation, embedding, transcription, or long-term derived storage;
these prohibitions are present in `docs/architecture/CANONICAL_CONTRACTS.md:127-133`
but are not fully surfaced in the erratum's purpose/use rule.

## Scope checks

- The closed literal itself is single-valued and includes all six named
  operations (`erratum:57-61`).
- Processing/cache/projection rejection is explicit (`erratum:62-65`) and
  correctly prevents discovery permission from satisfying those uses.
- Discovery policy artifact scope is narrow (`erratum:46-51`), and the
  separate egress boundary in the canonical contract provides supporting
  protection; the unresolved issue is specifically the HASH/PROBE decision
  path and its required positive/negative behavior.
- No implementation, schema, fixture, test, or external source was changed.

## Evidence SHA

Review evidence was read at `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`.
