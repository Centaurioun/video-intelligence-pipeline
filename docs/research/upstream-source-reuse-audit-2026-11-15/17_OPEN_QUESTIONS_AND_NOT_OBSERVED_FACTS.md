# Open questions and explicit NOT_OBSERVED facts

| Question | Current state | How to establish later without fabrication |
|---|---|---|
| Did any earlier unpreserved owner discussion approve VDF code adoption? | **NOT_OBSERVED**. September notes explicitly recommend external CLI, not source import. | Search authorized historical conversation/PR review/archive in full, trace exact instruction before asserting approval |
| Is any original historical repository absent from Phase-0 pack? | **NOT_OBSERVED**, 15-source captured registry is proven but not exhaustive of all conversations | Expand early Git log, deleted branches/PR/issues and user-authorized transcripts; preserve new provenance |
| Is `Centaurioun/videoduplicatefinder` currently behind original upstream? | **REFUTED for `master`** on observation; both equal `4ab0e821e941acebffefcc18484e9e1ca406e6cb` | Later check per branch/tags; historical fork lag timeline NOT_OBSERVED |
| Have all 35 upstream commits been examined for all behavioral regressions? | **PARTIAL**: exact compare tree + selected correctness commits; no runtime/regression test | Code-by-code complete 35 commit review, pinned executable tests on authorized environment |
| Which VDF per-class precision/recall applies to ballet? | **NOT_OBSERVED** | Frozen ground truth, hard negatives, positive transcodes/partial fixtures and measured evaluation |
| Is VDF C# CLI portable on Owner Mac with pinned source/runtime? | **NOT_OBSERVED** | Separate permission and isolated binary/dependency/runtime verification |
| Do VDF group IDs remain stable across runs? | **NOT_OBSERVED**; historical notes warn they are run-generated | Repeat identical CLI fixtures; never treat as canonical without proof |
| Is VDF partial visual fallback safe on decode-unavailable media? | **RESIDUAL SOURCE RISK**: quarantine can leave audio deciding | Targeted corrupt/blocked frame test; fail-closed import policy |
| Does VIP have an unexamined perceptual matcher in old branches or draft PRs? | **NOT_OBSERVED** (current inspected source does not demonstrate one) | Search full git history/code and open PRs for `phash`, `duplicate`, `fingerprint` |
| Are external reference licenses all compatible with planned distribution? | **NOT_OBSERVED** beyond VDF AGPL, two permissive reference notes, unlicensed demos | Pin LICENSE, NOTICE, dependencies, legal/attribution review |
| Can Google original project be identified as a *deployed AI Studio workspace*? | **NOT_OBSERVED**; matching source prototype exists | Owner-provided project ID/deployment/export; do not infer from local snapshot |
| Did the preserved Google app ever pass a complete provider-backed test? | **NOT_OBSERVED** | Scoped provider/media execution grant + credentials and test receipt |
| Have any current branch unit tests been executed in this research turn? | **NO**; code/test files read only | Separate authorized test run for runtime assertions |
| Does actual 130-video set contain any same-source derived encoding? | User reports all 130 distinct; **no file-level direct measurement in this audit** | Authorized SHA/content and visual adjudication |
| Are Gate0 retrieval gains and Gate2 archive costs measured on the real intended collection? | **NOT_OBSERVED in this audit** | Approved frozen benchmark/scale procedure |
| Can VDF auto-group same event different camera angle? | **NOT_OBSERVED** as reliability claim | Camera-pair ground truth and separate relation taxonomy |
| Are newer VDF builds safe from dependency regressions? | **NOT_OBSERVED** | Pin build assets/SHA and run test suite plus macOS codec matrix |
| Is Qdrant/LanceDB/OTIO etc actually superior for current VIP workload? | **NOT_OBSERVED** | Gate-specific benchmark on known baseline, only if deficit measured |
| Has GitHub docs PR been merged? | Research-only PR should remain **OPEN/UNMERGED** | Independently verify PR status after publication |

## Evidence gaps that should *not* be filled with plausible stories

- Search of every VIP old branch/commit, every discussion/comment and connected personal conversation was **not** completed; the Phase-0 manifest and targeted pre-ASTRA audit anchor confirmed history, not every historical statement.
- Exact VDF **cryptographic byte-by-byte duplicate classification** was not demonstrated as a distinct output; VIP SHA hashing remains authoritative.
- VDF's **integer-second partial offset** is a match candidate, not native PTS/frame.
- Source tests, README claims, release notes and marketing names are not runtime PASS receipts.
- Relative ranking of product video UX across VDF/Google/crop-seek/SAGE and performance at 400h archive scale remains empirical question.
- Audit publication verification is independent of technical tests; do not relabel one as the other.

**Owner decisions explicitly required before any future work:** real/protected archive access, synthetic/real benchmark execution, .NET/model runtime install, VDF/FFmpeg runs, provider/cloud calls, source-code import, UI/ingest changes, licensing-driven distribution, new Gate treatment/promotion, source-family graph scheduling, real-media edit/export.