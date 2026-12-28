# R04-B playback assurance boundary

**Campaign:** `VIP-CODEX-PRODUCT-COMPLETION-02`
**Evaluated implementation candidate:** R05-B4 `c87d598236479cb4104925d58678752b72a75255` (tree `7e7d508dba16f05c5a19a53f603a4c99f2e09856`), included in cumulative successor `0badbea44e9843a1a36004de46a0f299aaefc00d`. R05-B code candidate `b46f83232c6bdc133193b6560739dc8badb55999` received independent Critic PASS and provisional Architect acceptance under RUL-010; R05-B4 received independent Critic PASS and RUL-011 accepted the reported scoped verification.
**Disposition:** playback assurance boundary consistent with RUL-008, RUL-010 and RUL-011; not native runtime qualification or final product acceptance. The note's publication commit is recorded by Git ancestry and is a documentation-only successor.

## Contract question

The active Discovery v1 product contract requires source-attributed moments that can be visually inspected and played from the original source. VIP-FIN-26 D23 requires observing native source/window playback and recovery; its sandbox dependency/qualification remains separate. D24 requires the first-user journey, save/reopen after restart and a pinned direct query. The project charter and canonical typed-interval contract require source-native stream/timebase evidence where temporal claims are made and prohibit inferring VFR frame identity from nominal FPS.

Those requirements support P1/P2 below. The reviewed Discovery v1 text does not require proving identity of the exact bytes consumed by AVPlayer or measuring which decoded frame was actually displayed. The latter are stronger playback assurance levels, distinct from source attribution and temporal target handoff.

## Assurance levels

| Level | Claim | Contract / implementation finding | Evidence state |
|---|---|---|---|
| P1 | Source occurrence and revision are verified before playback | In the reviewed Bridge/source path, saved-reference occurrence resolution uses the existing verified source-manifest mechanism when the v1 source manifest omits an embedded occurrence ID. R05-B (`b46f8323`) received a reported Critic PASS and provisional RUL-010 acceptance. R05-B4 (`c87d5982`) now resolves, checks expected revision and authorizes playback using one selected entry under one active-context scope. | Implemented in the reviewed generated source path; corrected-candidate native playback success remains NOT_OBSERVED. |
| P2 | Source-native temporal target is validated and supplied to the player | The native playback path uses source PTS and rational timebase, subtracts the stream-start PTS with overflow checking, maps presentation time through loaded AVAsset track segments, waits for readiness and requests a zero-tolerance seek. The source does not infer a VFR frame from seconds multiplied by nominal FPS. | Implemented in source; actual corrected-candidate player handoff remains NOT_OBSERVED. |
| P3 | Identity of bytes actually consumed by the player is established | Pre-playback source digest verification exists, but no consumed-byte identity receipt or player-integrated byte measurement was found in the reviewed path. Admission-time verification cannot establish bytes later read by AVPlayer. | NOT_OBSERVED. Not an established D23/D24 requirement. |
| P4 | Requested PTS is measured to correspond to the displayed frame | A successful AVPlayer seek completion is not a decoded-frame identity measurement. No displayed-frame PTS receipt or measured requested-to-displayed correspondence was found. | NOT_OBSERVED. Not an established D23/D24 requirement. |

## Disposition

Keep P1/P2 as the Discovery v1 playback contract. Keep P3/P4 explicitly unqualified capabilities and do not imply them from a successful seek or playback status. Do not expand the native player architecture to add P3/P4 unless a governing approved contract is found that requires them or new evidence shows P1/P2 cannot be provided safely.

RUL-010 released a bounded generated-only native journey using the corrected R05-B candidate; RUL-011 broadened this into the unified R06-A journey and authorized read-only reuse of verified generated source files in newly isolated state. That journey can establish evidence for the applicable synthetic slice, but it does not by itself satisfy D23's separate sandbox/host qualification, real-source authority or all D24 actions. The earlier native `SOURCE_PLAYBACK_UNAVAILABLE` refusal remains a distinct accepted observation; session mode remains a separate variable until independently exercised. R05-B4's one-resolution/context-binding correction received independent review, but does not establish source-file immutability after the path is returned.

## Source basis and limits

- `docs/project/00_PROJECT_CHARTER.md` — source-native deterministic temporal evidence and VFR rule.
- `docs/architecture/CANONICAL_CONTRACTS.md` — typed interval domains, evidence refinement and required provenance for source PTS/frame claims.
- `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md` — active discovery outcome includes source-attributed candidates, visual inspection and original-source playback.
- Local sanitized VIP-FIN-26 D23/D24 rows preserved in `VIP_FIN_26_CURRENT_REGISTER.md` and the source handoff register.
- `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift` and `PlaybackController.swift` — source-PTS/timebase conversion and AVAsset track-segment mapping implementation.
- RUL-008 provisionally accepts this four-level distinction while requiring the governing-contract audit. RUL-010 and RUL-011 keep the corrected native journey released and P3/P4 unqualified. This source review is static and does not establish native player behavior, consumed bytes, or displayed-frame correspondence.
