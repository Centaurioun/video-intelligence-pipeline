# VIP-RUL-541 consolidated operational checkpoint

**Status:** `ACTIVE_INCOMPLETE — FINAL_PRODUCT_ACCEPTANCE_PENDING`
**Authority:** VIP-RUL-541
**Scope:** accepted authentic-library browsing and shutdown evidence, current NQ01–NQ11 dispositions, 30-frame Figma comparison status, custody and remaining blockers. This is not final acceptance, release promotion, or Goal closure.

## Candidate and repository identity

- RC03 source release: `c6abbb8d126436e42ae5703a14dafe1fc8a69f04`, tree `d3ff4625139ca830e91f6fd82d45f07378c7c8e5`, release `c6abbb8d1264-d3ff4625139c`.
- Isolated candidate: private, version-matched copy of `VIP Discovery RC03 Isolated Ballet.app`; no source rebuild or candidate mutation was made for this checkpoint.
- Campaign branch: `codex/vip-rc03-rc02-preserving-figma-integration`; pre-checkpoint HEAD `679edd2a8fe90ebe76ba6f993fd494ac398f905d`, tree `6150f1524f30a606a5aa4c78f71e058836e4759a`. The direct remote branch ref matched this HEAD before the checkpoint. The older local remote-tracking ref is stale and is not used as the remote witness.
- Canonical `main` and `origin/main` both resolved to `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` at the pre-checkpoint fetch.
- Existing untracked `apps/macos/VIPDesktop/.build/` is unrelated generated state and remains untouched.
- Draft PR #396 remains unchanged and open. No canonical-main change, installation, production activation, source-code modification, or product-data mutation is included.

## Accepted authentic-library evidence

Under RUL-540B, the existing authenticated `ballet-samples` generation was selected in the isolated candidate. The native Library UI showed eight registered sources and 77/77 indexed windows. Gallery, Filmstrip, and Contact Sheet showed authentic source material; filename filtering reduced the view to one source; source/window selection updated the inspector with source-native PTS and timebase. The observed generation manifest remained `5d63c815ffdd7ba0117d6fb6dbe8364a7aae179945e984219ca0b2839d3619e8`.

No semantic query, inference request, reindex, or original-video playback was performed. The real-query and reindex budgets remain zero. The `MPS ... sample` worker marker is startup memory telemetry after model construction and before the request loop; it is not evidence of inference. Local model weights were loaded during startup.

The final bounded lifetime ended through the application’s normal Quit menu. Native app inventory subsequently showed the candidate stopped; `owner.sock` was absent; worker PID 67282 closed its lock descriptor; and no process held the global MPS lock. No force signal was used. The earlier unexpected exit’s initiating trigger remains unresolved, but it did not recur in this final lifetime.

## Current NQ01–NQ11 dispositions

These dispositions separate the RUL-541 accepted native observations from remaining end-to-end requirements. Historical generated-fixture evidence remains historical and is not upgraded to authentic-media evidence.

| Requirement | Current disposition | Remaining witness |
|---|---|---|
| NQ01 Gallery previews | `AUTHENTIC_GALLERY_AND_FILTERING_ACCEPTED` by RUL-541. Eight authentic sources and cached sample previews were shown. | Exact six-source Figma composition, card proportions, and all missing/stale preview states. |
| NQ02 per-source Filmstrip | `AUTHENTIC_FILMSTRIP_ACCEPTED` by RUL-541 across multiple sources. | Exact horizontal navigation/order behavior, complete source isolation under paging, and Figma visual parity. |
| NQ03 Contact Sheet | `AUTHENTIC_CONTACT_SHEET_ACCEPTED` by RUL-541 across authentic sources. | Full paged traversal with gap/duplicate accounting and exact Figma composition. Hover remains unobserved. |
| NQ04 Discover | `NOT_OBSERVED_AUTHENTIC`. | Authentic semantic results and ready, pending, empty, partial, unavailable, failure, and stale-response states. Query budget is zero. |
| NQ05 Research | `NOT_OBSERVED_AUTHENTIC`. | Authentic candidate/source context, navigation and hover; requires an authorized query. |
| NQ06 Focus | `NOT_OBSERVED_AUTHENTIC`. | Authentic result navigation and return-preservation; requires an authorized query. |
| NQ07 playback | `NOT_OBSERVED_AUTHENTIC`. | Original-video playback and exact timing on an authentic search result; library inspector had no playback action without a result. |
| NQ08 collections | `HISTORICAL_GENERATED_EVIDENCE_ONLY`. | Authentic save/reopen, persistence through cold restart, and stale-source handling. |
| NQ09 index/settings/runtime | `PARTIAL`. | Current authenticated coverage was visible and the candidate/runtime preflight had passed earlier. Preference persistence and native cancel/retry remain unverified. |
| NQ10 responsiveness/preferences | `NOT_OBSERVED_IN_AUTHENTIC_RUN`. | Minimum-size, compact, inspector-closed, light/error layouts, and preference persistence against the relevant Figma frames. |
| NQ11 preview/lifecycle safety | `PARTIAL; NORMAL_SHUTDOWN_ACCEPTED`. | Accepted owner/model-lock release closes the shutdown issue for this run. Native cancellation latency, stale asynchronous preview rejection, integrated memory/disk bounds, and sustained resource measurements remain open. |

## 30-frame Figma comparison

`FIGMA_TRACEABILITY.md` retains all 30 registered authoritative nodes and their prior generated-fixture evidence/deviations. RUL-541 accepts authentic Library interactions corresponding to the Gallery and multi-source Filmstrip/Contact Sheet states, including source filtering and inspector PTS/timebase synchronization. This acceptance is behavioral evidence only; no frame receives full visual-parity clearance from it.

No private screenshot set was retained or content-addressed for this run. Therefore the checkpoint does not claim screenshot-backed or pixel-level comparison. Frame-specific missing witnesses remain explicit in the existing traceability table: exact layout/composition and registered sample states, hover scrub, all Discover result states, Research/Focus, collections, playback/source viewer, minimum-size and appearance variants, runtime/error states, and terminal failure presentation. The complete 30-frame visual comparison remains `PENDING`.

## Evidence custody and regression limits

- Private qualification receipt: host-local `qualification-receipt.json`, SHA-256 `8a9a259197af64379ab4a943442abc147a00fe99c837dcb9d6495e464dc2d118`, mode `0600`. It is outside Git and contains no media payload.
- Host-local candidate `owner.log` SHA-256 after the second owner lifetime: `163b542cd61568fed9f9bcb94334b129f265fb9e13fd17c10fe344ab6b606140`.
- Authenticated generation manifest SHA-256: `5d63c815ffdd7ba0117d6fb6dbe8364a7aae179945e984219ca0b2839d3619e8`.
- No source video, private index/vector data, credentials, screenshot, or raw private query was added to this repository.
- Existing frozen-candidate Swift result remains 405 total / 395 passed / 10 skipped / 0 failed. The documented Python comparison remains unresolved: the final `tests/vip_fvs` run reported 2,776 passed / 93 failed / 1 skipped / 1 xfailed, and the focused corrected test/full-suite discrepancy was not reconciled. No tests were run for this documentation-only checkpoint.

## Remaining blockers and authority

1. Authentic Discover, Research, Focus, and original playback need a separately issued bounded real-query budget and one additional isolated candidate lifetime. RUL-541 explicitly authorizes none (`remaining_real_query_budget=0`, `additional_owner_lifetimes=0`).
2. Full 30-frame Figma visual comparison lacks retained native screenshots and frame-by-frame visual witnesses.
3. The prior application exit trigger remains unresolved; normal termination was observed in the final bounded session.
4. RUL-534 MCP transport is already closed. RUL-538 bars bypassing the platform control refusal. RUL-541 directs normal Owner-mediated Codex restart/new session, preserve this Goal and signed checkpoint, then inspect only read-only `library_list` and `library_status`; do not change MCP settings. Until that ordinary session boundary occurs, this session cannot restore the closed transport.
5. Goal remains incomplete. Only an Architect-issued `VIP-RC03-GOAL-COMPLETE` can close it.
