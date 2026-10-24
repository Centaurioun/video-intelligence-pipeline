# P0 / P1–P6 CLOSURE MATRIX — Root-H candidate at `4ae2acf49`

Scope: the documented synthetic test scope. "Closed" means reproduced by executing the suite in this Goal, not inherited
from a previous report.

| ID | Requirement | Status | Evidence |
| --- | --- | --- | --- |
| P1 | Immutable source/provenance resolution (no caller override of the canonical ref) | CLOSED | constant `CANONICAL_REF` resolved in `resolve_admin()`; suite cases asserting override refusal pass |
| P2 | Exhaustive inventory of tracked + untracked + staged sources | CLOSED | `enumerate_sources()` unions all three; suite cases pass |
| P3 | `skip-worktree` and `assume-unchanged` handling | CLOSED | suite cases asserting these flags cannot hide a path pass |
| H1 | NUL-safe source enumeration | CLOSED | `-z`-separated plumbing calls; suite cases pass |
| P4 | Exact current-write domain admission | CLOSED | `_validated_current_write_domains` + `_current_write_domain_matches`; wildcard/dir/traversal forms refused; empty narrowing denies |
| P5 | Candidate content safety (verify staged and committed content, not only worktree) | CLOSED | commits `99a10e740`, `8b096c2ce`, `03af04ce8`; suite cases pass |
| P6 | Strict JSON admission + independent denial of malformed authority records | CLOSED | malformed/duplicate/overflow records denied; suite cases pass |
| X2 | Frozen real administrative corpus end-to-end | CLOSED (evidence) | frozen 44-slot / 88-path corpus reproduced by the suite under the pinned fixture |
| P0-X1 | Aggregate fail-closed denial for invalid authority (blast-radius isolation) | **PARTIAL** | aggregate fail-closed denial is preserved and verified: an invalid record cannot be silently ignored. True *scoped* blast-radius isolation needs an owner-declared per-record scope that the frozen manifest schema does not carry. This Goal did **not** widen the schema and did **not** implement scoped degradation. |
| — | Preserve current-write vs historical-presence separation | CLOSED | `AUTHORIZED_HISTORICAL` never satisfies a write predicate |
| — | Fail-closed on unknown/missing trust | CLOSED | denies on absent ref/record/packet/witness |
| — | No silent accepted-dependency promotion | CLOSED | no accepted-dependency path was enabled; `accepted_mutation_bases` remains empty |
| — | Three-state source vocabulary preserved | **PARTIAL / OPEN FINDING** | the candidate adds no new class, but the authorized base `9715d57f` already contains a latent `AUTHORIZED_DEPENDENCY` (`scripts/verify-workspace.sh:2395`) that is data-gated rather than dead code (the `goal-20261022-g1-b17-sample-plan-validation` packet does declare `source_dependency_refs`; unreachable only for this Root-H root, whose packet declares none; `accepted_mutation_bases` empty). If made reachable it would let paths bypass the `unauthorized` list. Owner decisions D7/D9. |

## Deliberately not attempted

- Scoped degradation requiring a new authority schema (needs an Owner-approved design).
- Any fourth successful source class (`AUTHORIZED_CANDIDATE`, `AUTHORIZED_DEPENDENCY`); these remain separate
  architecture decisions.
- Production Owner trust activation.

## Caveat

P0-X1 remains the only open P0 item and it is open for an architectural reason, not a coding reason. Do not read
"CLOSED" in this table as production security readiness.
