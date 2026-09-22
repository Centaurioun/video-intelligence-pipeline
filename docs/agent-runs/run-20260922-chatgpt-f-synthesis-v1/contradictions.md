# Portfolio Contradiction Ledger

This ledger resolves by exact repository authority; it does not average prose.

| ID | Surfaces | Classification | Ruling / preserved consequence |
| --- | --- | --- | --- |
| CTR-01 | canonical-main Gate-0 handoff vs current Gate-0 controller/Lane A/R1 | STALE_SURFACE | Main handoff still names an older Gate-0 ref/frontier. Current controller evidence governs: rev7 spec is certified+owner-approved for planning, current frozen implementation plan is PLAN_NEEDS_WORK, PB-1..PB-12 repair and clean review precede owner plan review. |
| CTR-02 | Gate-2 approved design vs current Gate-2 coordinator/main handoff for DEP-4 | UNRESOLVED | Approved design uses PARKED_UPSTREAM_GATE0; current coordinator/main prose groups DEP-4 as PARKED_GATE0_REMEDIATION. Substantive dependency is identical: missing Gate-0 projection-rebuild entrypoint, Gate-0-owned, no Gate-2 unblock. Do not normalize token silently. |
| CTR-03 | FVS meaning across Gate 0, Gate 1, Gate 2, Gate 3 | DIFFERENT_SCOPE_NOT_CONTRADICTION | FVS does not satisfy Gate-0 diagnostic validity, so it does not unpark Gate 1 and does not create Gate-2 reliability evidence. The same bounded FVS run can directly satisfy selected Gate-3/FVS assertions such as source-native PTS and source immutability without becoming Gate-3 certification/promotion. |
| CTR-04 | Lane-D byte-identity proof vs changed src/gate3/container.py | RESOLVED | R2 independently found the dependency delta and inspected it. Presentation-order handling changed, but F-1..F-5 remain open. Preserve this provenance nuance; do not claim all Gate-3 source was byte-identical. |
| CTR-05 | scripts/verify-workspace.sh source guard vs current main src/gate3 and src/vip_fvs | STALE_SURFACE | Current generic verifier has a false-red Gate-0-only source boundary. Its failure is verifier-scope evidence, not a product verdict. Future fix must preserve a fail-closed guard rather than delete it. |
| CTR-06 | historical Mac/Codex classifications vs Lane-E portability evidence | RESOLVED | Pure Python/schema/parser/verifier work and generated-media logic with explicit tool identity are portable. Codesign/App Sandbox and exact Homebrew/Apple-local facts remain Mac-local when the frozen truth condition selects the owner Mac. Gate-2 real measurement is bound to the exact frozen runtime/workload/sandbox environment rather than Mac as a universal scientific requirement; if that study selects another exact accepted environment, routing must be reconsidered using the existing executor classes. |
| CTR-07 | original R2 Lane-B NEEDS_WORK vs corrected B head | RESOLVED | R2-B-01 CLOSED and R2-B-02 ACCEPTED at controlling R2 head. Accepted B head is 4e1ab18cde0398f1c390b203005e0a67905d7329; obsolete c3224e0... is not a synthesis input. |
| CTR-08 | original R1 Lane-E NEEDS_WORK vs corrected E head | RESOLVED | E-B1 and E-B2 CLOSED at controlling R1 head. Accepted E head is 1e46352bc12cafd5745f48268e711d44b12171d1; obsolete 6ed62be... is not a synthesis input. |
| CTR-09 | mainline product FVS frontier vs Gate-local Gate-0 plan frontier | DIFFERENT_SCOPE_NOT_CONTRADICTION | Product-functionality FVS success and the still-open Gate-0 Stage-B recovery path are parallel evidence surfaces. FVS does not supersede Gate-0's validity-bearing diagnostic prerequisite. |
| CTR-10 | Gate-3 formal M1_CONTRACTED vs M3 evidence-supported observation and bounded FVS SATISFIES rows | DIFFERENT_SCOPE_NOT_CONTRADICTION | Formal maturity remains M1 until owner/controller ruling. Evidence-supported M3 and bounded assertion success do not self-promote. |
| CTR-11 | Linux n9.0.2 replay vs exact FFmpeg 9.0.1/Homebrew/macOS | DIFFERENT_SCOPE_NOT_CONTRADICTION | Corrected Lane E establishes only FFMPEG_VERSION_SENSITIVE. Exact 9.0.1 and Homebrew/macOS behavior remain NOT_OBSERVED. |
| CTR-12 | Gate-2 real-admission code gaps vs M3 synthetic certification | DIFFERENT_SCOPE_NOT_CONTRADICTION | P1/P2/P4/P6/P7/P8 gaps matter for future real admission but do not invalidate current synthetic M3, establish a reliability deficit, or justify infrastructure. |
| CTR-13 | Gate-3 FVS stronger analogous behavior vs historical F-1..F-5 | DIFFERENT_SCOPE_NOT_CONTRADICTION | Analogous FVS mechanisms do not repair the original residual-bearing path. Closure requires the same path repaired/verified or explicit supersession. |

## Unresolved set

UNRESOLVED_CONTRADICTIONS = CTR-02

CTR-02 is bookkeeping-only at the current parked frontier. It does not block the remaining-work DAG, but it must remain explicit until the owning Gate-2/state-maintenance authority reconciles the token.
