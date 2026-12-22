# NQ01–NQ11 qualification handoff to RC03

These requirements are the Architect's current reconstruction issued in VIP-RUL-496. They are not claimed as a verbatim recovered historical specification. Missing evidence stays `NOT_OBSERVED`.

| ID | Requirement | Minimum witness | Current evidence / handoff |
|---|---|---|---|
| NQ01 | Automatic Gallery previews | Populated source cards render authentic previews without per-card clicks. | NUI implementation exists. RUL-493 reports RC03 generated search previews, which are not the same as Gallery qualification. RC03 must witness Gallery specifically. |
| NQ02 | Per-source Filmstrip | Each source has its own horizontally navigable chronological samples. | NUI implementation exists, not independently accepted. RC03 P3 should prove source isolation and order. |
| NQ03 | Selected-source Contact Sheet | All available indexed samples are reachable with bounded pagination. | NUI implementation exists. RC03 P3 should reconcile declared totals, page continuation and lazy image availability. |
| NQ04 | Discover | Natural-language retrieval returns attributable results through connected backend. | RUL-492 reports generated GUI search with correlated bridge receipts. Preserve generation, source revision, occurrence and window attribution. |
| NQ05 | Research | Candidate-local samples and whole-source context are distinguished and accessible. | NUI code path exists; RC03 native witness pending. Use one candidate plus another source sample to prove distinction. |
| NQ06 | Focus | Selected-source/candidate inspection stays bound to correct identities. | NUI code path exists; identity transitions and return navigation are unverified. |
| NQ07 | Native playback | Original media playback, candidate navigation and stale-selection protection work. | Not covered by RUL-492/493 reports. Requires explicit authorized synthetic or operational media path and playback witness. |
| NQ08 | Collections | Saved results and collection contents survive cold restart. | NUI UI/API exists. RC03 must prove create/save/quit/reopen/read with correlated persistence evidence. |
| NQ09 | Index & Settings | Actual runtime, library, indexing and diagnostic information is accurate. | Source surface exists. Verify values against backend and settings persistence; do not infer from labels. |
| NQ10 | Responsive layout/preferences | Layout, mode, density, inspector and preference persistence work; errors stay visible. | Figma references include compact and error states. Native resize and persistence witnesses pending. |
| NQ11 | Preview lifecycle/resource safety | Bounded concurrency, cancellation, memory accounting, stale rejection and cleanup. | NUI source estimates 16 MiB (not measured ceiling). RC03 must verify cancellation, eviction and stale-generation behavior. |

Cross-cutting: use connected native app/backend; mark generated fixtures synthetic; static checks cannot replace GUI witnesses; retain source identity/revision/generation and exact temporal attribution; semantic timestamps are not edit boundaries; label estimates separately from measurements.

RC03 sequencing: P2 supplies reusable preview infrastructure and closes only search-card preview behavior plus preview portions of NQ11. Gallery-specific NQ01 requires source-card evidence in P3 and consolidated revalidation in P5. P3 closes NQ02/NQ03 and supplies NQ05/NQ06 source-context evidence. P4 integrates NQ04–NQ10 across the unified shell, including playback and persistence. P5 performs consolidated cold-start, lifecycle, safety and regression witnesses. This is a handoff mapping, not evidence that any listed requirement is accepted.
