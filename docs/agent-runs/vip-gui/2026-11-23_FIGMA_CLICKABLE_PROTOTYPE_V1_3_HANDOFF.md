# VIP Editorial Workspace — Clickable Figma Prototype v1.3

**Date:** 23 November 2026  
**Status:** `FIGMA_INTERACTION_STRUCTURE_VERIFIED / MANUAL_PRESENTATION_TEST_PENDING`  
**Authority:** Owner-approved synthetic Figma prototype following approved hybrid UX v1.2. No application implementation, model/media processing, backend/API work, NLE export, or Gate promotion.

## Entry point and preservation

- **Figma file:** https://www.figma.com/design/u5VhqlWLxFtkC5CTK7bm50
- **Prototype page:** `04 — VIP v1.2 Clickable Prototype · Synthetic`
- **Start screen:** [A — Discover](https://www.figma.com/design/u5VhqlWLxFtkC5CTK7bm50?node-id=27-3)
- **Native Figma flow start:** `27:3` (`VIP sentetik demo / Keşfet`)
- Previously approved static v1.2 and v1.1 pages and earlier A/B/C concepts remain in the same file. No shared component definitions or VIP code were altered for this prototype.
- Named Figma version history could not be created through the available MCP method in the earlier v1.2 stage. Separate pages protect working copies, but shared local component definitions may still affect earlier designs if edited in the future.

## Eight clickable prototype frames

| ID | Screen | Figma |
|---|---|---|
| `27:3` | A — Discover / source search and evidence | [Open](https://www.figma.com/design/u5VhqlWLxFtkC5CTK7bm50?node-id=27-3) |
| `27:103` | B — Focus source preview, REC-001 | [Open](https://www.figma.com/design/u5VhqlWLxFtkC5CTK7bm50?node-id=27-103) |
| `27:174` | C — Side-by-side Reels proposals | [Open](https://www.figma.com/design/u5VhqlWLxFtkC5CTK7bm50?node-id=27-174) |
| `27:262` | Evidence & Jobs drawer open, with BACK close | [Open](https://www.figma.com/design/u5VhqlWLxFtkC5CTK7bm50?node-id=27-262) |
| `27:324` | Compact A, 1280 × 800 | [Open](https://www.figma.com/design/u5VhqlWLxFtkC5CTK7bm50?node-id=27-324) |
| `31:2` | V1 selected for review — human decision still pending | [Open](https://www.figma.com/design/u5VhqlWLxFtkC5CTK7bm50?node-id=31-2) |
| `32:93` | Alternative scenario: REC-002 source access blocked | [Open](https://www.figma.com/design/u5VhqlWLxFtkC5CTK7bm50?node-id=32-93) |
| `32:134` | Alternative scenario: insufficient diversity, only two proposals | [Open](https://www.figma.com/design/u5VhqlWLxFtkC5CTK7bm50?node-id=32-134) |

[Editable six-cycle prototype audit board](https://www.figma.com/design/u5VhqlWLxFtkC5CTK7bm50?node-id=35-97)

## Demonstrable user tasks

1. Start in A, select synthetic A-01 or choose `Odak`, and reach B showing the same `REC-001`/`rev-01` context. Return to A.
2. Switch from A or B to C, compare the two visible nonbinding Reels proposals, select a `REC-001` clip, and return to the matching B source — not to a different video.
3. Open the Evidence & Jobs drawer from A, B or compact A; see that stream and native PTS are not established and actual job receipts do not exist. The drawer's `Kapat` action uses native Figma `BACK`.
4. Click the V1 proposal row to enter the *selected for review* state. `Human decision: PENDING` and export ineligibility remain visible.
5. Explore B-02/REC-002 access refusal without substituted footage. A clip from the same REC-002 source in C also leads to that refusal.
6. Choose the alternate `INSUFFICIENT_DIVERSITY` demonstration. It shows two proposals and explicitly does not invent V3/V4/V5.
7. Open compact A from the Discover footer, then return to the main A or navigate to B/C.

`REC-003` clips and the other V2–V5 candidate selections are visibly marked as outside this bounded interactive scenario where not wired. A larger production prototype would need separate, correctly attributable screens or stateful implementation for these.

## Six-cycle critical refinement

| Cycle | Main question | Outcome | Remaining limit |
|---|---|---|---|
| 1. Task entry/navigation | Can the editor find source then move into B/C? | Single A flow start, linked mode tabs and source CTA; compact alternative reachable. | Some candidate/variant controls remain illustrative. |
| 2. Provenance | Do click paths preserve source identity? | `REC-001` links exclusively to its matching focus screen; `REC-002` is explicitly blocked, never substituted. | No real source/stream resolution. |
| 3. Temporal evidence | Does a click accidentally upgrade approximate times? | `NOT_MEASURED` and semantic/playhead cautions persist on all screens. | No native PTS/timebase or actual seek. |
| 4. Human editorial authority | Can selection be mistaken for approval? | Review-selection variant stays pending and non-exportable. | No durable human decision or EditPlanRevision operation. |
| 5. Failure/recovery | Are refusals honest? | Blocked source and insufficient diversity have explicit alternative screens; no fabricated jobs/proposals. | Stale receipt/restart is not interactively simulated. |
| 6. Usability/accessibility/QA | Are routes valid and visuals stable? | Native Figma click/BACK reactions stored and independently read back. No broken targets or measured layout overflow. | Actual user clicking, keyboard traversal, focus, screen reader and WCAG compliance not tested. |

## Verification evidence — exact Figma readback

- **8** prototype screens, all reachable from start `27:3`.
- **35** native Figma `ON_CLICK`/`BACK` reactions recorded.
- **0** invalid node destinations.
- **0** detected frame boundary overflows in the eight frames.
- **345** editable text layers across the eight prototype screens.
- All eight screens include synthetic/demo disclosure, precise-time caution, and a no-export/approval boundary.
- Previous Figma pages retained; standalone six-cycle audit board retained.
- **Important:** This is tool-level verification of Figma's saved interaction structure and visual screenshots, **not an end-to-end execution of clicks inside Presentation view**, real keyboard accessibility testing, or a usability study.

## Rejected alternatives and future triggers

- **Frontend prototype instead of native Figma:** rejected for now; would require UI code and another technology choice without an approved backend adapter.
- **Treating all five proposals as working, true video results:** rejected; evidence does not support real outputs.
- **Routing different source IDs to a convenient single source preview:** rejected to avoid false provenance.
- **Adding authentic model/video playback, NLE import or export:** outside present authorization and unrelated to design link QA.
- **Next consideration:** manual Figma presentation walkthrough, keyboard/contrast review and owner-directed refinements. These require no VIP backend changes.

**Approval state:** Owner approved v1.2 and the synthetic clickable Figma exploration. This completed Figma candidate is presented for experiential review; no application implementation or product maturity claims follow from it.