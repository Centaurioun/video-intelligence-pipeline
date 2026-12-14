# EX-173 G03 and D03 evidence closeout

**Disposition:** `NATIVE_REAL_RETRIEVAL_ACCEPTED / D03_CLOSED_WITH_LIMITATIONS / G03_EXPLORATORY_CAMPAIGN_CLOSED`

**Authority:** Principal Architect EX-173. This receipt consolidates evidence from the released campaign; it does not authorize additional runtime activity, gate promotion, canonical-main integration, or operational acceptance beyond the stated dispositions.

## Candidate and runtime identity

- Corrected source candidate: `2318ab0978d3137244e4f340daa6498453a07a7e`, tree `713098630b2144a4d3ce7d603d848361128cadac`; branch `codex/vip-prob-g03-aggregate-loader-contract-001`.
- Frozen integrated product baseline: `684ae454e1c036730cb6dd863f03672edad2738c`.
- Q4 native app executable SHA-256: `3a87e8a2d35f834f7032b179745be005bc80560eef0e5f4246d1032657fe1c83`.
- Runtime profile: pinned local EG2 Python 3.13 arm64 offline environment; exact model revision, weights, and processor identities were recorded in the private campaign evidence. No provider request occurred.
- Corpus outcome: four of four individually authorized sources indexed (384 retained frames and 48 persisted windows); the aggregate library contains three members. The native Q4 results represented two distinct source occurrences (01 and 03). The source media, prepared frames, index/vector data, and sensitive local logs remain outside Git.

## Attempt accounting and operational result

- Original campaign Q1: failed before the physical model constructor because of the product loader contract; the original allocation was consumed.
- Original campaign Q2: failed before the physical model constructor because of temporary sampler recursion; the original allocation was consumed.
- Corrected campaign Q1: CLI completed with results captured; constructor and query encoding completed.
- Corrected campaign Q2: MCP completed with results not captured; constructor and query encoding completed. This was not a pre-constructor sampler failure.
- Corrected campaign Q3: unauthorized duplicate MCP query completed with results not captured; constructor and query encoding completed. This remains an incident; it is not represented as authorized.
- Corrected campaign Q4: one native GUI query completed with visible results; constructor and query encoding completed. Query: “a dancer lifting one leg onto the ballet barre to stretch”. The UI reported ten source-attributed results spanning occurrences 01 and 03. Each was a `VIDEO_WINDOW` / `MATCHED` result with source PTS/timebase; the selected result exposed occurrence/revision, source digest, generation/revision/window fingerprints, and `binding_eligible=false`. “Play original source” was visibly disabled; playback was not attempted.
- Q4 debit: `1ef973560b25e6530be1c738680c34d7`; query SHA-256 `aaffc241832645146b8b6217ef70ddf4806e7669159836663ec5984232c039fe`; single constructor and encoding; status `COMPLETED`; record SHA-256 `1668dba0f40e519e13bf5fe8035bb5ecf2e271e8bc8fe270d1c9b4cada6fa823`.
- The actual GUI results were observed and recorded through the native UI and debit ledger. A standalone durable screenshot and raw Q4 model-output JSON were not located in the sanitized repository evidence; their absence is not represented as a saved artifact.
- Candidate app and Bridge were retired after the run; targeted process checks found neither exact candidate process running. A pre-existing unrelated app instance was left untouched.

## Bounded visual relevance review

Only existing prepared frames were inspected; no frame extraction, app launch, query, playback, or new model work occurred. One representative frame was visually reviewed for each Q4 result window. This is a qualitative spot check, not independent temporal judging or a human relevance study. The ten result windows are identified by source occurrence, source PTS range, and prepared-window fingerprint:

| Result | Occurrence | PTS range (timebase 1/15360) | Window fingerprint | Visual spot-check |
|---|---|---:|---|---|
| 1 | 01 | 0–23040 | `91dec8b1e350e341341a873a063bd8335ab3a02adabdba09b64f8c10cae1a430` | Clear raised-leg stretch beside barre; query is contextually relevant. |
| 2 | 01 | 1397061–1420101 | `0072e986eafe7ff146d69f6bfdc546d8da92acbd917ffa69a363a1872cce1512` | Dancer stretching beside barre; contextually relevant, exact “onto barre” action not established by one frame. |
| 3 | 01 | 1552290–1575330 | `49ebfff01dbbf6eb3843895e27de42e036b5769387b4791f1a4ba55bf3bfdd25` | Floor/acrobatic movement, not the queried barre stretch in the sampled frame. |
| 4 | 01 | 1086603–1109643 | `22b8ca5a7db3042500895ad62a786798a7aac0237ef690818761ac48a9d12e19` | Assisted inverted floor/acrobatic movement, not the queried action in the sampled frame. |
| 5 | 03 | 589963–613003 | `138dbdb1874647d8467f47b926c45aa0cbb48d8dd3f5de71c3b2d6e89e65bd44` | Ballet class at barre; sampled frame shows leg extension, but queried exact action is uncertain. |
| 6 | 03 | 353978–377018 | `ee43a73550b040a45d63ed43425af0e667845af4b869d395a59aac1213a704ce` | Barre class/dance visible; exact leg-on-barre stretch not established. |
| 7 | 03 | 943941–966981 | `ab8613d20b3d10d26bfa724d1de189eeb202ed490988ba059aebfc383f0f0e9f` | Group standing near barre; queried action not visible in sampled frame. |
| 8 | 03 | 235985–259025 | `45aa352101c8dbf78759d1a97a082d2be91cdc33a2c665d710219d7e173d4ca1` | Ballet class movement near barre; query-specific action not established. |
| 9 | 03 | 1179927–1202967 | `e4fab0da216cf9a073a095e4fbad97469bc4f8ea8e2b56d11b1a082b28fb434e` | Group posing/standing near barre; query-specific action not visible in sampled frame. |
| 10 | 03 | 471970–495010 | `d7c08f6ce34d0f3bd5321742b349df646402160aa70ac25de70d7c9fa60903a6` | Dancer moving beside barre; exact stretch action not established. |

The practical assessment classifies one result as a strong contextual match, five as related context or uncertain exact action, and four where the requested action was not visible in the sampled frame. This is a qualitative executor observation from one retained frame per window, not a precision estimate or independent human relevance judgment. Even the strongest sampled result does not conclusively establish that the leg was placed onto the barre. Ranking scores are not relevance judgments.

## D03 native macOS functional qualification

The exact corrected candidate was built and packaged in a fresh temporary directory after the first packaging attempt failed due to an incorrect plist path. The Architect confirmed the correct path and released bounded recovery. `plutil -lint` passed; copied executable and plist were byte-identical to build outputs. The exact executable digest is recorded above. The app was launched once under the existing authorization and retired after one query.

**Reported pass:** native app launch; Bridge operation; collection persistence; retrieval; source attribution and identity disclosure; visible result/inspector labels; honest playback availability; targeted process retirement.

**Limitations:** complete keyboard traversal, actual VoiceOver speech output, wide-layout behavior, and actual preview/playback remain `NOT_OBSERVED`. Full OS-level containment remains `NOT_ESTABLISHED`; PID-specific attachment did not itself establish filesystem isolation. No source playback was attempted. Accordingly D03 is accepted and closed only with these limitations frozen.

## Resource and measurement disclosure

The campaign used the already pinned local runtime and model artifacts. No new model download, provider activity, or index rebuild occurred. An existing source-01 build completion record reports one sampled observation: 12/12 build encodings succeeded, 12 windows persisted, one physical constructor, one successful query encoding, 13,030 ms elapsed, RSS 1,453,277,184 bytes, MPS driver 2,685,845,504 bytes, and temporary storage 192,535 bytes. These are a single attempt's sampled resource values, not a peak or benchmark. The Q4 native search and D03 app resource profiles, CPU use, and disk delta remain `NOT_OBSERVED` in the evidence consolidated here. The campaign therefore does not support a resource-bounded production claim.

## Contract and successor reconciliation

- H01 remains accepted at governing identity `599335cb0717702f08d3cc37fae1942451f9e06c`. Against the original integrated candidate, exactly four product/test files changed: `personal_local_library_search.py` and `test_personal_local_library_search.py` under EX-164; `VIPDesktopApp.swift` and `BridgeEnvelopeTests.swift` under EX-170. Three of these four paths are among 37 protected H01 lineage entries; all three are explicitly reviewed successors and the other 34 protected entries are unchanged. This contract-level reconciliation does not reopen H01.
- F03 remains accepted with limitations within its historical synthetic stdio protocol scope. MCP transport code is unchanged. The shared real-model executor changed, but this does not invalidate the executor-injection synthetic qualification. Corrected-campaign ledgers report real MCP execution, while successful end-to-end real MCP result capture remains unqualified. No further F03 test was performed.
- The controlling product baseline remains `684ae454e1c036730cb6dd863f03672edad2738c`; no product files were changed by this closeout.
- EX-174 portfolio disposition: engineering closure 22/22; portfolio closure 26/27 after H02 evidence evaluation closed with limitations. H03 remains optional and unreleased. The campaign supports exploratory retrieval functionality, not representative quality, archive-wide performance, confirmatory accuracy, or Gate promotion.
- H01 and F03 source records were inspected on their governing branches for EX-174; this closeout records the affected-contract reconciliation and does not reproduce or alter their underlying receipts.

## Evidence boundaries and next disposition

Private source media, prepared frames, vectors/indexes, local logs, and authorization details remain in protected local evidence storage and are not copied into this repository. This sanitized record preserves only necessary candidate/runtime identities, attempt accounting, the ten result-window identities, visual spot-check findings, and limitations.

No query retry, additional GUI launch, fixture, inference, model/provider call, corpus expansion, Gate promotion, H03 work, or canonical-main integration is authorized by this closeout. H02 evidence evaluation closes with limitations: real local indexing, persistent library reuse, natural-language native retrieval, cross-source retrieval, and source-native attribution are established as reported; reliable action-specific discovery, actual preview/playback, real MCP end-to-end result delivery, archive-scale performance, and independent human usefulness evaluation are not established or not qualified. Full practical acceptance remains not established.
