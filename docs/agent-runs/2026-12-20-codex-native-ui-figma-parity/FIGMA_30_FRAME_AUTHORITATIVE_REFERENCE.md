# Authoritative Figma reference and per-frame RC03 handoff

**Authority:** Figma file `eHIFbQvyNcGJhKP4lXfD3Q`, page `15:334`. Thirty nodes below were individually queried for design context, screenshot and interaction context; all 90 calls returned without a tool error, with 241 interaction entries across the 30 returned responses. The stored connector responses are represented by full interaction descriptions and node-specific design evidence; transient screenshot URLs and private connector payloads are not published. The original NUI traceability matrix is preserved privately and remains NOT_OBSERVED for native rendered parity where it says so.

## Requirement key

- **NQ01:** Source-bound automatic preview: indexed source cards should render authentic previews without per-card clicks; P2 search-card preview is not this witness.
- **NQ02:** Per-source chronological filmstrip, ordered by source-native PTS/timebase and isolated by source identity.
- **NQ03:** Selected-source contact sheet reaches all indexed samples using bounded paging and reconciles count/continuation.
- **NQ04:** Natural-language query routes to the connected local backend and returns attributable result/source/window identities.
- **NQ05:** Research separates candidate-local samples from whole-source context and binds both to the selected candidate/source.
- **NQ06:** Focus inspection and navigation remain bound to selected source, candidate, generation and source revision.
- **NQ07:** Original-media playback eligibility and controls reject stale or mismatched selections; preserve original immutable media.
- **NQ08:** Collection operations preserve selected candidates and identity across cold restart.
- **NQ09:** Index/runtime/settings surfaces report actual backend/library/index state and persist only supported preferences.
- **NQ10:** Responsive modes/preferences and error states remain visible and correctly bound; authored static states are design evidence only.
- **NQ11:** Preview and sample work is bounded, cancellable, generation-safe, accounted and cleaned up after invalidation or shutdown.

## Thirty individually reconciled frames

### 15:335 — D4 • 01 Library / visual gallery

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Video library`, `View controls`, `Action / exploration`, `Visual card grid`, `Card row`, `Studio rehearsal A`, `Admitted still (mock)`, `16:9 display mat (illustrative)`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `Stage camera B`, `4:3 display mat (illustrative)`, `UI04 / Synthetic still / Stage • ensemble`, `Vertical practice`, `9:16 display mat (illustrative)`, `UI04 / Synthetic still / Contemporary • rehearsal`, `Orchestra rehearsal`, `UI04 / Synthetic still / Orchestra • rehearsal`, `Earlier rehearsal revision`, `UI04 / Synthetic still / Studio • at barre`, `Archive transfer`, `Missing visual`, `Inspector`, `Ordered cached sample strip`, `Sample 1`, `UI04 / Overview still / Studio arrival`, `Overview sheet crop`, `Sample 2`, `Sample 3`, `UI04 / Overview still / Studio instruction`, `Divider`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:571 @ node 15:340 "NavItem / exploration" | top-level 15:335 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:572 @ node 15:341 "NavItem / exploration" | top-level 15:335 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:573 @ node 15:342 "NavItem / exploration" | top-level 15:335 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:574 @ node 15:343 "NavItem / exploration" | top-level 15:335 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 17:456 @ node 15:354 "Action / exploration" | top-level 15:335 | ON_CLICK -> NAVIGATE_TO 15:466
- interaction 18:519 @ node 15:355 "Action / exploration" | top-level 15:335 | ON_CLICK -> NAVIGATE_TO 16:334
- interaction 18:566 @ node 15:361 "Admitted still (mock)" | top-level 15:335 | MOUSE_ENTER -> NAVIGATE_TO 15:1163
- interaction 18:520 @ node 15:413 "Action / exploration" | top-level 15:335 | ON_CLICK -> NAVIGATE_TO 16:334
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID → immutable source ID/revision → sample occurrence; preserve source-native integer PTS and rational timebase, order and pagination tokens. Reject stale revision/generation data. Hover previews additionally require bounded decode/cache work and cancellation.
- **RC03 witness:** NQ01, NQ09, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 15:466 — D4 • 02 Library / filmstrip & contact sheet

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Sample 4`, `UI04 / Overview still / Studio across floor`, `Sample 5`, `UI04 / Overview still / Studio center arabesque`, `Sample 6`, `UI04 / Overview still / Studio instruction`, `Horizontal scroll hint`, `Stage camera B`, `4:3 display mat (illustrative)`, `UI04 / Synthetic still / Stage • ensemble`, `UI04 / Overview still / Stage group wide`, `UI04 / Overview still / Stage alternate`, `Sparse visual coverage`, `Vertical practice`, `9:16 display mat (illustrative)`, `UI04 / Synthetic still / Contemporary • rehearsal`, `UI04 / Overview still / Contemporary later`, `Orchestra rehearsal`, `UI04 / Synthetic still / Orchestra • rehearsal`, `UI04 / Overview still / Orchestra later`, `Earlier rehearsal revision`, `Historical or unavailable sample context`, `Historical sample`, `UI04 / Synthetic still / Studio • at barre`, `Historical label`, `Archive transfer`, `Missing cache summary`, `Inspector`, `Contact sheet row`, `Source sample`, `Divider`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:575 @ node 15:470 "NavItem / exploration" | top-level 15:466 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:576 @ node 15:471 "NavItem / exploration" | top-level 15:466 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:577 @ node 15:472 "NavItem / exploration" | top-level 15:466 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:578 @ node 15:473 "NavItem / exploration" | top-level 15:466 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:579 @ node 15:474 "NavItem / exploration" | top-level 15:466 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 18:527 @ node 15:484 "Action / exploration" | top-level 15:466 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:528 @ node 15:486 "Action / exploration" | top-level 15:466 | ON_CLICK -> NAVIGATE_TO 16:334
- interaction 18:529 @ node 15:659 "Action / exploration" | top-level 15:466 | ON_CLICK -> NAVIGATE_TO 16:334
- interaction 18:530 @ node 15:660 "Action / exploration" | top-level 15:466 | ON_CLICK -> NAVIGATE_TO 16:334
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID → immutable source ID/revision → sample occurrence; preserve source-native integer PTS and rational timebase, order and pagination tokens. Reject stale revision/generation data. Hover previews additionally require bounded decode/cache work and cancellation.
- **RC03 witness:** NQ02, NQ03, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 15:702 — D4 • 03 Discover / visual ranked results

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Navigation / Workspace selector`, `D4 • 03 Discover / visual ranked results`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Discover visual results`, `Discover useful moments`, `Explicit search`, `View controls`, `Visual card grid`, `Card row`, `#1  Studio rehearsal A`, `Admitted still (mock)`, `16:9 display mat (illustrative)`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `#2  Studio rehearsal A`, `UI04 / Synthetic still / Studio • forward stretch`, `#3  Vertical practice`, `9:16 display mat (illustrative)`, `UI04 / Synthetic still / Contemporary • rehearsal`, `#4  Studio rehearsal A`, `UI04 / Synthetic still / Studio • leg lift`, `#5  Stage camera B`, `4:3 display mat (illustrative)`, `UI04 / Synthetic still / Stage • ensemble`, `#6  Archive transfer`, `Missing visual`, `Inspector`, `Divider`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:580 @ node 15:706 "NavItem / exploration" | top-level 15:702 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:581 @ node 15:708 "NavItem / exploration" | top-level 15:702 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:582 @ node 15:709 "NavItem / exploration" | top-level 15:702 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:583 @ node 15:710 "NavItem / exploration" | top-level 15:702 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 23:969 @ node 15:720 "Action / exploration" | top-level 15:702 | ON_CLICK -> NAVIGATE_TO 21:557
- interaction 23:967 @ node 15:723 "Action / exploration" | top-level 15:702 | ON_CLICK -> NAVIGATE_TO 23:776
- interaction 23:968 @ node 15:725 "Action / exploration" | top-level 15:702 | ON_CLICK -> NAVIGATE_TO 23:677
- interaction 23:972 @ node 23:970 "Action / exploration" | top-level 15:702 | ON_CLICK -> NAVIGATE_TO 21:1195
- interaction 18:543 @ node 15:767 "Action / exploration" | top-level 15:702 | ON_CLICK -> NAVIGATE_TO 15:920
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID, query ID and search-attempt ID to result/candidate ID, source ID/revision, generation and source window. Carry exact source PTS/timebase; represent pending, empty, partial and terminal failure distinctly without replacing the last valid snapshot.
- **RC03 witness:** NQ04, NQ10, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 15:821 — D4 • 04 Discover / grouped compact results

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `ResultGroup / raw rank projection`, `QueryBar / explicit semantic intent`, `Navigation / Workspace selector`, `D4 • 04 Discover / grouped compact results`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Grouped results`, `Discover useful moments`, `Explicit search`, `View controls`, `Grouped results viewport`, `#1  Studio rehearsal A`, `Admitted still (mock)`, `16:9 display mat (illustrative)`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `Moment details`, `#2  Studio rehearsal A`, `UI04 / Synthetic still / Studio • forward stretch`, `#4  Studio rehearsal A`, `UI04 / Synthetic still / Studio • leg lift`, `#3  Vertical practice`, `Frame`, `UI04 / Synthetic still / Contemporary • rehearsal`, `#5  Stage camera B`, `UI04 / Synthetic still / Stage • ensemble`, `#6  Archive transfer`, `Missing visual`, `Inspector`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:584 @ node 15:825 "NavItem / exploration" | top-level 15:821 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:585 @ node 15:826 "NavItem / exploration" | top-level 15:821 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:586 @ node 15:827 "NavItem / exploration" | top-level 15:821 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:587 @ node 15:828 "NavItem / exploration" | top-level 15:821 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:588 @ node 15:829 "NavItem / exploration" | top-level 15:821 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 23:981 @ node 15:839 "Action / exploration" | top-level 15:821 | ON_CLICK -> NAVIGATE_TO 21:557
- interaction 23:979 @ node 15:841 "Action / exploration" | top-level 15:821 | ON_CLICK -> NAVIGATE_TO 23:677
- interaction 23:980 @ node 15:843 "Action / exploration" | top-level 15:821 | ON_CLICK -> NAVIGATE_TO 23:776
- interaction 18:547 @ node 15:853 "Action / exploration" | top-level 15:821 | ON_CLICK -> NAVIGATE_TO 15:920
- interaction 18:546 @ node 15:879 "Action / exploration" | top-level 15:821 | ON_CLICK -> NAVIGATE_TO 15:920
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID, query ID and search-attempt ID to result/candidate ID, source ID/revision, generation and source window. Carry exact source PTS/timebase; represent pending, empty, partial and terminal failure distinctly without replacing the last valid snapshot.
- **RC03 witness:** NQ04, NQ10, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 15:920 — D4 • 05 Research / candidate & source context

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Result 2`, `UI04 / Synthetic still / Studio • forward stretch`, `Result 3`, `9:16 display mat (illustrative)`, `UI04 / Synthetic still / Contemporary • rehearsal`, `Result 4`, `UI04 / Synthetic still / Studio • leg lift`, `Result 5`, `4:3 display mat (illustrative)`, `UI04 / Synthetic still / Stage • ensemble`, `Result 6`, `Missing visual`, `Selected candidate`, `Cached sample controls`, `Ordered cached sample strip`, `Sample 1`, `Sample 2`, `Sample 3`, `Sample 4`, `UI04 / Synthetic still / Studio • reset`, `Sample 5`, `UI04 / Synthetic still / Studio • extension`, `UI04 / Overview still / Studio arrival`, `Overview sheet crop`, `UI04 / Overview still / Studio barre group`, `UI04 / Overview still / Studio across floor`, `UI04 / Overview still / Studio center arabesque`, `Sample 6`, `UI04 / Overview still / Studio instruction`, `Inspector`, `Divider`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:589 @ node 15:924 "NavItem / exploration" | top-level 15:920 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:590 @ node 15:925 "NavItem / exploration" | top-level 15:920 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:591 @ node 15:926 "NavItem / exploration" | top-level 15:920 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:592 @ node 15:927 "NavItem / exploration" | top-level 15:920 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:593 @ node 15:928 "NavItem / exploration" | top-level 15:920 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 18:548 @ node 15:984 "Action / exploration" | top-level 15:920 | ON_CLICK -> NAVIGATE_TO 17:457
- interaction 18:550 @ node 15:987 "Action / exploration" | top-level 15:920 | ON_CLICK -> NAVIGATE_TO 15:1095
- interaction 18:556 @ node 15:1000 "Sample 3" | top-level 15:920 | ON_CLICK -> NAVIGATE_TO 17:457
- interaction 19:725 @ node 19:723 "Action / exploration" | top-level 15:920 | ON_CLICK -> NAVIGATE_TO 19:519
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind source ID/revision and candidate ID to generation/window and sample IDs; retain exact source PTS/timebase and distinguish candidate-local from whole-source samples. Playback must verify source identity and eligibility before opening original media.
- **RC03 witness:** NQ05, NQ06, NQ07, NQ10: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 15:1095 — D4 • 06 Focus / cached visual inspection

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `Navigation / Workspace selector`, `D4 • 06 Focus / cached visual inspection`, `Shared navigation`, `NavItem / exploration`, `Space`, `Focus workspace`, `Focus toolbar`, `Admitted still (mock)`, `16:9 display mat (illustrative)`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `Focus sample controls`, `Ordered cached sample strip`, `Sample 1`, `UI04 / Synthetic still / Studio • leg lift`, `Sample 2`, `Sample 3`, `UI04 / Synthetic still / Studio • forward stretch`, `Sample 4`, `UI04 / Synthetic still / Studio • reset`, `Sample 5`, `UI04 / Synthetic still / Studio • extension`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:594 @ node 15:1099 "NavItem / exploration" | top-level 15:1095 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:595 @ node 15:1100 "NavItem / exploration" | top-level 15:1095 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:596 @ node 15:1101 "NavItem / exploration" | top-level 15:1095 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:597 @ node 15:1102 "NavItem / exploration" | top-level 15:1095 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:598 @ node 15:1103 "NavItem / exploration" | top-level 15:1095 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 18:554 @ node 15:1108 "Action / exploration" | top-level 15:1095 | ON_CLICK -> NAVIGATE_TO 15:920
- interaction 18:552 @ node 15:1117 "Action / exploration" | top-level 15:1095 | ON_CLICK -> NAVIGATE_TO 17:633
- interaction 18:558 @ node 15:1130 "Sample 3" | top-level 15:1095 | ON_CLICK -> NAVIGATE_TO 17:633
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind source ID/revision and candidate ID to generation/window and sample IDs; retain exact source PTS/timebase and distinguish candidate-local from whole-source samples. Playback must verify source identity and eligibility before opening original media.
- **RC03 witness:** NQ05, NQ06, NQ07, NQ10: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 15:1163 — D4 • 07 Library / hover scrub state

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Admitted still (mock)`, `16:9 display mat (illustrative)`, `UI04 / Overview still / Studio center arabesque`, `Overview sheet crop`, `Hover scrub overlay • static interaction state`, `Cached sample position • illustrative`, `Sample 1`, `Sample 2`, `Sample 3`, `Sample 4`, `Sample 5`, `Sample 6`, `Stage camera B`, `4:3 display mat (illustrative)`, `UI04 / Synthetic still / Stage • ensemble`, `Synthetic contact sheet crop`, `Vertical practice`, `9:16 display mat (illustrative)`, `UI04 / Synthetic still / Contemporary • rehearsal`, `Orchestra rehearsal`, `UI04 / Synthetic still / Orchestra • rehearsal`, `Earlier rehearsal revision`, `UI04 / Synthetic still / Studio • at barre`, `Archive transfer`, `Missing visual`, `Inspector`, `UI04 / Synthetic still / Studio • stretch`, `Ordered cached sample strip`, `UI04 / Overview still / Studio arrival`, `UI04 / Overview still / Studio instruction`, `Divider`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:599 @ node 15:1167 "NavItem / exploration" | top-level 15:1163 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:600 @ node 15:1168 "NavItem / exploration" | top-level 15:1163 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:601 @ node 15:1169 "NavItem / exploration" | top-level 15:1163 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:602 @ node 15:1170 "NavItem / exploration" | top-level 15:1163 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:603 @ node 15:1171 "NavItem / exploration" | top-level 15:1163 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 18:521 @ node 15:1182 "Action / exploration" | top-level 15:1163 | ON_CLICK -> NAVIGATE_TO 15:466
- interaction 18:522 @ node 15:1183 "Action / exploration" | top-level 15:1163 | ON_CLICK -> NAVIGATE_TO 16:334
- interaction 18:567 @ node 15:1189 "Admitted still (mock)" | top-level 15:1163 | MOUSE_LEAVE -> NAVIGATE_TO 15:335
- interaction 18:523 @ node 15:1250 "Action / exploration" | top-level 15:1163 | ON_CLICK -> NAVIGATE_TO 16:334
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID → immutable source ID/revision → sample occurrence; preserve source-native integer PTS and rational timebase, order and pagination tokens. Reject stale revision/generation data. Hover previews additionally require bounded decode/cache work and cancellation.
- **RC03 witness:** NQ10, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 15:1303 — D4 • 08 Library / light theme

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `Visual card grid`, `Card row`, `Studio rehearsal A`, `Admitted still (mock)`, `16:9 display mat (illustrative)`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `UI04 / Media caption`, `Stage camera B`, `4:3 display mat (illustrative)`, `UI04 / Synthetic still / Stage • ensemble`, `Vertical practice`, `9:16 display mat (illustrative)`, `UI04 / Synthetic still / Contemporary • rehearsal`, `Orchestra rehearsal`, `UI04 / Synthetic still / Orchestra • rehearsal`, `Earlier rehearsal revision`, `UI04 / Synthetic still / Studio • at barre`, `Archive transfer`, `Missing visual`, `Inspector`, `Inspector / source identity header`, `Ordered cached sample strip`, `Sample 1`, `UI04 / Overview still / Studio arrival`, `Overview sheet crop`, `Sample 2`, `Sample 3`, `UI04 / Overview still / Studio instruction`, `Divider`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:604 @ node 15:1307 "NavItem / exploration" | top-level 15:1303 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:605 @ node 15:1308 "NavItem / exploration" | top-level 15:1303 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:606 @ node 15:1309 "NavItem / exploration" | top-level 15:1303 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:607 @ node 15:1310 "NavItem / exploration" | top-level 15:1303 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:608 @ node 15:1311 "NavItem / exploration" | top-level 15:1303 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 18:524 @ node 15:1322 "Action / exploration" | top-level 15:1303 | ON_CLICK -> NAVIGATE_TO 15:466
- interaction 18:525 @ node 15:1323 "Action / exploration" | top-level 15:1303 | ON_CLICK -> NAVIGATE_TO 16:334
- interaction 18:526 @ node 15:1381 "Action / exploration" | top-level 15:1303 | ON_CLICK -> NAVIGATE_TO 16:334
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID → immutable source ID/revision → sample occurrence; preserve source-native integer PTS and rational timebase, order and pagination tokens. Reject stale revision/generation data. Hover previews additionally require bounded decode/cache work and cancellation.
- **RC03 witness:** NQ10, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 15:1434 — D4 • 09 Research / compact inspector closed

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed authored compact inspector-closed static state at 1024×640; responsive behavior and preference persistence NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Main workspace`, `Search session shortlist`, `Result 1`, `Shortlist item`, `Admitted still (mock)`, `16:9 display mat (illustrative)`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `Result 2`, `UI04 / Synthetic still / Studio • forward stretch`, `Result 3`, `9:16 display mat (illustrative)`, `UI04 / Synthetic still / Contemporary • rehearsal`, `Result 4`, `UI04 / Synthetic still / Studio • leg lift`, `Result 5`, `4:3 display mat (illustrative)`, `UI04 / Synthetic still / Stage • ensemble`, `Result 6`, `Missing visual`, `Selected candidate`, `Cached sample controls`, `Ordered cached sample strip`, `Sample 1`, `Sample 2`, `Sample 3`, `Sample 4`, `UI04 / Synthetic still / Studio • reset`, `Sample 5`, `UI04 / Synthetic still / Studio • extension`, `Compact context and eligibility`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:609 @ node 15:1438 "NavItem / exploration" | top-level 15:1434 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:610 @ node 15:1439 "NavItem / exploration" | top-level 15:1434 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:611 @ node 15:1440 "NavItem / exploration" | top-level 15:1434 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:612 @ node 15:1441 "NavItem / exploration" | top-level 15:1434 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:613 @ node 15:1442 "NavItem / exploration" | top-level 15:1434 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 18:562 @ node 15:1501 "Action / exploration" | top-level 15:1434 | ON_CLICK -> NAVIGATE_TO 15:1095
- interaction 18:560 @ node 15:1530 "Action / exploration" | top-level 15:1434 | ON_CLICK -> NAVIGATE_TO 15:920
- interaction 18:561 @ node 15:1531 "Action / exploration" | top-level 15:1434 | ON_CLICK -> NAVIGATE_TO 15:920
- interaction 24:882 @ node 24:880 "Action / exploration" | top-level 15:1434 | ON_CLICK -> NAVIGATE_TO 21:1320
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind source ID/revision and candidate ID to generation/window and sample IDs; retain exact source PTS/timebase and distinguish candidate-local from whole-source samples. Playback must verify source identity and eligibility before opening original media.
- **RC03 witness:** NQ05, NQ06, NQ07, NQ10: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 15:1558 — D4 • 10 State board / actions and archive lifecycle

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `CollectionRow / retained reference`, `D4 • 10 State board / actions and archive lifecycle`, `Action eligibility examples`, `A · Source viewing (eligible mock)`, `Synthetic selected source frame`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `Source state`, `Action / exploration`, `B · Retained candidate reference (planned)`, `Lifecycle examples`, `C · Index & System`, `Independent scope counts`, `Known catalog sources`, `Fully indexed`, `Current cached visuals`, `D · Offline, stale, or unavailable`, `Drive offline · cache available`, `Changed source · historical cache`, `AI disconnected · local catalog ready`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 19:815 @ node 15:1571 "Action / exploration" | top-level 15:1558 | ON_CLICK -> NAVIGATE_TO 19:727
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind the visible state to runtime instance, owning route, library/index identity, source revision, job/attempt ID and settings revision. Show stale/partial/unavailable/error state from backend facts, not UI labels.
- **RC03 witness:** NQ09, NQ10: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 16:334 — D4 • 11 Library / full contact sheet

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `Inspector / source identity header`, `Navigation / Workspace selector`, `D4 • 11 Library / full contact sheet`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Selected source contact sheet`, `Workspace heading`, `View controls`, `Contact sheet row`, `Source sample 00:04`, `Admitted sample (synthetic)`, `Display fit`, `UI04 / Overview still / Studio arrival`, `Overview sheet crop`, `Source sample 18:10`, `UI04 / Overview still / Studio barre group`, `Source sample 42:20`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `Source sample 1:02:16`, `UI04 / Overview still / Studio across floor`, `Source sample 1:26:00`, `UI04 / Overview still / Studio center arabesque`, `Source sample 1:48:00`, `UI04 / Overview still / Studio instruction`, `Inspector`, `Sample stepping`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:614 @ node 16:338 "NavItem / exploration" | top-level 16:334 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:615 @ node 16:339 "NavItem / exploration" | top-level 16:334 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:616 @ node 16:340 "NavItem / exploration" | top-level 16:334 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:617 @ node 16:341 "NavItem / exploration" | top-level 16:334 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:618 @ node 16:342 "NavItem / exploration" | top-level 16:334 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 18:531 @ node 16:360 "Action / exploration" | top-level 16:334 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:532 @ node 16:362 "Action / exploration" | top-level 16:334 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:533 @ node 16:364 "Action / exploration" | top-level 16:334 | ON_CLICK -> NAVIGATE_TO 15:466
- interaction 18:539 @ node 16:388 "Source sample 1:02:16" | top-level 16:334 | ON_CLICK -> NAVIGATE_TO 17:702
- interaction 18:537 @ node 16:421 "Action / exploration" | top-level 16:334 | ON_CLICK -> NAVIGATE_TO 17:702
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID → immutable source ID/revision → sample occurrence; preserve source-native integer PTS and rational timebase, order and pagination tokens. Reject stale revision/generation data. Hover previews additionally require bounded decode/cache work and cancellation.
- **RC03 witness:** NQ02, NQ03, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 16:427 — D4 • 12 Collections / retained candidates

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Inspector / source identity header`, `Action / exploration`, `Navigation / Workspace selector`, `D4 • 12 Collections / retained candidates`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Collection list`, `Retained references`, `Workspace heading`, `Collection context`, `Barre stretch · Studio rehearsal A`, `Admitted sample (synthetic)`, `Display fit`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `Reference context`, `Stage camera B · retained point`, `UI04 / Synthetic still / Stage • ensemble`, `Inspector`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:619 @ node 16:431 "NavItem / exploration" | top-level 16:427 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:620 @ node 16:432 "NavItem / exploration" | top-level 16:427 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:621 @ node 16:434 "NavItem / exploration" | top-level 16:427 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:622 @ node 16:435 "NavItem / exploration" | top-level 16:427 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 18:563 @ node 16:473 "Action / exploration" | top-level 16:427 | ON_CLICK -> NAVIGATE_TO 17:796
- interaction 18:564 @ node 16:503 "Action / exploration" | top-level 16:427 | ON_CLICK -> NAVIGATE_TO 15:702
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind collection ID and saved candidate ID to source ID/revision, generation and source window; persist and reload associations without silently retargeting stale candidates.
- **RC03 witness:** NQ08: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 16:508 — D4 • 13 Index & System / archive lifecycle

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `Navigation / Workspace selector`, `D4 • 13 Index & System / archive lifecycle`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Catalog and independent coverage`, `Workspace heading`, `Scope counts`, `Known catalog sources`, `Explicitly indexed`, `Current visual cache`, `Source status headers`, `Studio rehearsal A`, `Stage camera B`, `Vertical practice`, `Orchestra rehearsal`, `Earlier rehearsal revision`, `Archive transfer`, `Maintenance context`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:623 @ node 16:512 "NavItem / exploration" | top-level 16:508 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:624 @ node 16:513 "NavItem / exploration" | top-level 16:508 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:625 @ node 16:514 "NavItem / exploration" | top-level 16:508 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:626 @ node 16:516 "NavItem / exploration" | top-level 16:508 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 24:885 @ node 24:883 "Action / exploration" | top-level 16:508 | ON_CLICK -> NAVIGATE_TO 15:1558
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind the visible state to runtime instance, owning route, library/index identity, source revision, job/attempt ID and settings revision. Show stale/partial/unavailable/error state from backend facts, not UI labels.
- **RC03 witness:** NQ09, NQ10: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 16:609 — D4 • 14 Settings / local and AI routes

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `Navigation / Workspace selector`, `D4 • 14 Settings / local and AI routes`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Preferences and capability status`, `Workspace heading`, `Appearance`, `Preference choices`, `Visual browsing`, `Search & AI connection`, `Keyboard & media`, `Connection information`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:627 @ node 16:613 "NavItem / exploration" | top-level 16:609 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:628 @ node 16:614 "NavItem / exploration" | top-level 16:609 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:629 @ node 16:615 "NavItem / exploration" | top-level 16:609 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:630 @ node 16:616 "NavItem / exploration" | top-level 16:609 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:569 @ node 16:640 "Action / exploration" | top-level 16:609 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:568 @ node 16:642 "Action / exploration" | top-level 16:609 | ON_CLICK -> NAVIGATE_TO 15:1303
- interaction 18:570 @ node 16:650 "Action / exploration" | top-level 16:609 | ON_CLICK -> NAVIGATE_TO 15:1434
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind the visible state to runtime instance, owning route, library/index identity, source revision, job/attempt ID and settings revision. Show stale/partial/unavailable/error state from backend facts, not UI labels.
- **RC03 witness:** NQ09, NQ10: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 17:457 — D4 • 15 Research / selected candidate sample 42:22

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `UI04 / Synthetic still / Studio • forward stretch`, `Result 3`, `9:16 display mat (illustrative)`, `UI04 / Synthetic still / Contemporary • rehearsal`, `Result 4`, `UI04 / Synthetic still / Studio • leg lift`, `Result 5`, `4:3 display mat (illustrative)`, `UI04 / Synthetic still / Stage • ensemble`, `Result 6`, `Missing visual`, `Selected candidate`, `Cached sample controls`, `Action / exploration`, `Ordered cached sample strip`, `Sample 1`, `Sample 2`, `Sample 3`, `Sample 4`, `UI04 / Synthetic still / Studio • reset`, `Sample 5`, `UI04 / Synthetic still / Studio • extension`, `UI04 / Overview still / Studio arrival`, `Overview sheet crop`, `UI04 / Overview still / Studio barre group`, `UI04 / Overview still / Studio across floor`, `UI04 / Overview still / Studio center arabesque`, `Sample 6`, `UI04 / Overview still / Studio instruction`, `Inspector`, `Divider`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:631 @ node 17:461 "NavItem / exploration" | top-level 17:457 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:632 @ node 17:462 "NavItem / exploration" | top-level 17:457 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:633 @ node 17:463 "NavItem / exploration" | top-level 17:457 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:634 @ node 17:464 "NavItem / exploration" | top-level 17:457 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:635 @ node 17:465 "NavItem / exploration" | top-level 17:457 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 18:549 @ node 17:520 "Action / exploration" | top-level 17:457 | ON_CLICK -> NAVIGATE_TO 15:920
- interaction 18:551 @ node 17:524 "Action / exploration" | top-level 17:457 | ON_CLICK -> NAVIGATE_TO 17:633
- interaction 18:557 @ node 17:532 "Sample 2" | top-level 17:457 | ON_CLICK -> NAVIGATE_TO 15:920
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind source ID/revision and candidate ID to generation/window and sample IDs; retain exact source PTS/timebase and distinguish candidate-local from whole-source samples. Playback must verify source identity and eligibility before opening original media.
- **RC03 witness:** NQ05, NQ06, NQ07, NQ10: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 17:633 — D4 • 16 Focus / selected candidate sample 42:22

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `Navigation / Workspace selector`, `D4 • 16 Focus / selected candidate sample 42:22`, `Shared navigation`, `NavItem / exploration`, `Space`, `Focus workspace`, `Focus toolbar`, `Admitted still (mock)`, `16:9 display mat (illustrative)`, `UI04 / Synthetic still / Studio • forward stretch`, `Synthetic contact sheet crop`, `Focus sample controls`, `Ordered cached sample strip`, `Sample 1`, `UI04 / Synthetic still / Studio • leg lift`, `Sample 2`, `UI04 / Synthetic still / Studio • stretch`, `Sample 3`, `Sample 4`, `UI04 / Synthetic still / Studio • reset`, `Sample 5`, `UI04 / Synthetic still / Studio • extension`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:636 @ node 17:637 "NavItem / exploration" | top-level 17:633 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:637 @ node 17:638 "NavItem / exploration" | top-level 17:633 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:638 @ node 17:639 "NavItem / exploration" | top-level 17:633 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:639 @ node 17:640 "NavItem / exploration" | top-level 17:633 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:640 @ node 17:641 "NavItem / exploration" | top-level 17:633 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 18:555 @ node 17:646 "Action / exploration" | top-level 17:633 | ON_CLICK -> NAVIGATE_TO 17:457
- interaction 18:553 @ node 17:654 "Action / exploration" | top-level 17:633 | ON_CLICK -> NAVIGATE_TO 15:1095
- interaction 18:559 @ node 17:663 "Sample 2" | top-level 17:633 | ON_CLICK -> NAVIGATE_TO 15:1095
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind source ID/revision and candidate ID to generation/window and sample IDs; retain exact source PTS/timebase and distinguish candidate-local from whole-source samples. Playback must verify source identity and eligibility before opening original media.
- **RC03 witness:** NQ05, NQ06, NQ07, NQ10: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 17:702 — D4 • 17 Contact sheet / selected source sample 1:02:16

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `Inspector / source identity header`, `Navigation / Workspace selector`, `D4 • 17 Contact sheet / selected source sample 1:02:16`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Selected source contact sheet`, `Workspace heading`, `View controls`, `Contact sheet row`, `Source sample 00:04`, `Admitted sample (synthetic)`, `Display fit`, `UI04 / Overview still / Studio arrival`, `Overview sheet crop`, `Source sample 18:10`, `UI04 / Overview still / Studio barre group`, `Source sample 42:20`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `Source sample 1:02:16`, `UI04 / Overview still / Studio across floor`, `Source sample 1:26:00`, `UI04 / Overview still / Studio center arabesque`, `Source sample 1:48:00`, `UI04 / Overview still / Studio instruction`, `Inspector`, `Sample stepping`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:641 @ node 17:706 "NavItem / exploration" | top-level 17:702 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:642 @ node 17:707 "NavItem / exploration" | top-level 17:702 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:643 @ node 17:708 "NavItem / exploration" | top-level 17:702 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:644 @ node 17:709 "NavItem / exploration" | top-level 17:702 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:645 @ node 17:710 "NavItem / exploration" | top-level 17:702 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 18:534 @ node 17:719 "Action / exploration" | top-level 17:702 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:535 @ node 17:720 "Action / exploration" | top-level 17:702 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:536 @ node 17:721 "Action / exploration" | top-level 17:702 | ON_CLICK -> NAVIGATE_TO 15:466
- interaction 18:540 @ node 17:734 "Source sample 42:20" | top-level 17:702 | ON_CLICK -> NAVIGATE_TO 16:334
- interaction 18:538 @ node 17:764 "Action / exploration" | top-level 17:702 | ON_CLICK -> NAVIGATE_TO 16:334
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID → immutable source ID/revision → sample occurrence; preserve source-native integer PTS and rational timebase, order and pagination tokens. Reject stale revision/generation data. Hover previews additionally require bounded decode/cache work and cancellation.
- **RC03 witness:** NQ02, NQ03, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 17:796 — D4 • 18 Research / retained reference (planned)

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `UI04 / Synthetic still / Studio • forward stretch`, `Result 3`, `9:16 display mat (illustrative)`, `UI04 / Synthetic still / Contemporary • rehearsal`, `Result 4`, `UI04 / Synthetic still / Studio • leg lift`, `Result 5`, `4:3 display mat (illustrative)`, `UI04 / Synthetic still / Stage • ensemble`, `Result 6`, `Missing visual`, `Selected candidate`, `Cached sample controls`, `Action / exploration`, `Ordered cached sample strip`, `Sample 1`, `Sample 2`, `Sample 3`, `Sample 4`, `UI04 / Synthetic still / Studio • reset`, `Sample 5`, `UI04 / Synthetic still / Studio • extension`, `UI04 / Overview still / Studio arrival`, `Overview sheet crop`, `UI04 / Overview still / Studio barre group`, `UI04 / Overview still / Studio across floor`, `UI04 / Overview still / Studio center arabesque`, `Sample 6`, `UI04 / Overview still / Studio instruction`, `Inspector`, `Divider`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:646 @ node 17:800 "NavItem / exploration" | top-level 17:796 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:647 @ node 17:801 "NavItem / exploration" | top-level 17:796 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:648 @ node 17:802 "NavItem / exploration" | top-level 17:796 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:649 @ node 17:803 "NavItem / exploration" | top-level 17:796 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:650 @ node 17:804 "NavItem / exploration" | top-level 17:796 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 18:565 @ node 17:971 "Action / exploration" | top-level 17:796 | ON_CLICK -> NAVIGATE_TO 16:427
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind source ID/revision and candidate ID to generation/window and sample IDs; retain exact source PTS/timebase and distinguish candidate-local from whole-source samples. Playback must verify source identity and eligibility before opening original media.
- **RC03 witness:** NQ05, NQ06, NQ07, NQ10: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 19:519 — D4 • 19 Research / expanded evidence

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `4:3 display mat (illustrative)`, `UI04 / Synthetic still / Stage • ensemble`, `Result 6`, `Missing visual`, `Selected candidate`, `Cached sample controls`, `Action / exploration`, `Ordered cached sample strip`, `Sample 1`, `Sample 2`, `Sample 3`, `Sample 4`, `UI04 / Synthetic still / Studio • reset`, `Sample 5`, `UI04 / Synthetic still / Studio • extension`, `UI04 / Overview still / Studio arrival`, `Overview sheet crop`, `UI04 / Overview still / Studio barre group`, `UI04 / Overview still / Studio across floor`, `UI04 / Overview still / Studio center arabesque`, `Sample 6`, `UI04 / Overview still / Studio instruction`, `Inspector`, `Source identity`, `Source revision`, `Rank / window`, `Sample scope`, `Native PTS / timebase`, `Candidate action eligibility`, `Preview admission`, `Original / save`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:589 @ node 19:523 "NavItem / exploration" | top-level 19:519 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:590 @ node 19:524 "NavItem / exploration" | top-level 19:519 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:591 @ node 19:525 "NavItem / exploration" | top-level 19:519 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:592 @ node 19:526 "NavItem / exploration" | top-level 19:519 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:593 @ node 19:527 "NavItem / exploration" | top-level 19:519 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 18:548 @ node 19:583 "Action / exploration" | top-level 19:519 | ON_CLICK -> NAVIGATE_TO 17:457
- interaction 18:550 @ node 19:586 "Action / exploration" | top-level 19:519 | ON_CLICK -> NAVIGATE_TO 15:1095
- interaction 18:556 @ node 19:599 "Sample 3" | top-level 19:519 | ON_CLICK -> NAVIGATE_TO 17:457
- interaction 19:726 @ node 19:695 "Action / exploration" | top-level 19:519 | ON_CLICK -> NAVIGATE_TO 15:920
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind source ID/revision and candidate ID to generation/window and sample IDs; retain exact source PTS/timebase and distinguish candidate-local from whole-source samples. Playback must verify source identity and eligibility before opening original media.
- **RC03 witness:** NQ05, NQ06, NQ07, NQ10: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 19:727 — D4 • 20 Source viewer / independently eligible scenario

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `Navigation / Workspace selector`, `D4 • 20 Source viewer / independently eligible scenario`, `Shared navigation`, `NavItem / exploration`, `Space`, `Focus workspace`, `Source viewer header`, `Original video player surface · design-only`, `UI04 / Overview still / Studio arrival`, `Overview sheet crop`, `Single source playback controls (mock)`, `Source-only timeline (mock)`, `Illustrative position`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:594 @ node 19:731 "NavItem / exploration" | top-level 19:727 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:595 @ node 19:732 "NavItem / exploration" | top-level 19:727 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:596 @ node 19:733 "NavItem / exploration" | top-level 19:727 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:597 @ node 19:734 "NavItem / exploration" | top-level 19:727 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:598 @ node 19:735 "NavItem / exploration" | top-level 19:727 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 19:814 @ node 19:796 "Action / exploration" | top-level 19:727 | ON_CLICK -> NAVIGATE_TO 15:1558
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind source ID/revision and candidate ID to generation/window and sample IDs; retain exact source PTS/timebase and distinguish candidate-local from whole-source samples. Playback must verify source identity and eligibility before opening original media.
- **RC03 witness:** NQ05, NQ06, NQ07, NQ10: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 21:557 — D4 • 21 Discover / ready and explicit route

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `QueryBar / explicit semantic intent`, `Navigation / Workspace selector`, `D4 • 21 Discover / ready and explicit route`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Search state canvas`, `Explicit query submission`, `Primary state`, `Explicit state actions`, `Search context`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:580 @ node 21:561 "NavItem / exploration" | top-level 21:557 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:581 @ node 21:563 "NavItem / exploration" | top-level 21:557 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:582 @ node 21:564 "NavItem / exploration" | top-level 21:557 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:583 @ node 21:565 "NavItem / exploration" | top-level 21:557 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 21:1489 @ node 21:685 "Action / exploration" | top-level 21:557 | ON_CLICK -> NAVIGATE_TO 21:710
- interaction 21:1490 @ node 21:692 "Action / exploration" | top-level 21:557 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 21:1491 @ node 21:694 "Action / exploration" | top-level 21:557 | ON_CLICK -> NAVIGATE_TO 21:1034
- interaction 21:1492 @ node 21:696 "Action / exploration" | top-level 21:557 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 21:1500 @ node 21:707 "Action / exploration" | top-level 21:557 | ON_CLICK -> NAVIGATE_TO 15:335
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID, query ID and search-attempt ID to result/candidate ID, source ID/revision, generation and source window. Carry exact source PTS/timebase; represent pending, empty, partial and terminal failure distinctly without replacing the last valid snapshot.
- **RC03 witness:** NQ04, NQ10, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 21:710 — D4 • 22 Discover / pending new query

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `QueryBar / explicit semantic intent`, `Navigation / Workspace selector`, `D4 • 22 Discover / pending new query`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Search state canvas`, `Explicit query submission`, `Primary state`, `Explicit state actions`, `Retained previous search`, `Prior valid snapshot`, `Cached synthetic sample`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `Prior query context`, `Search context`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:580 @ node 21:714 "NavItem / exploration" | top-level 21:710 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:581 @ node 21:716 "NavItem / exploration" | top-level 21:710 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:582 @ node 21:717 "NavItem / exploration" | top-level 21:710 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:583 @ node 21:718 "NavItem / exploration" | top-level 21:710 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 21:1493 @ node 21:845 "Action / exploration" | top-level 21:710 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 21:1494 @ node 21:847 "Action / exploration" | top-level 21:710 | ON_CLICK -> NAVIGATE_TO 21:873
- interaction 24:812 @ node 21:849 "Action / exploration" | top-level 21:710 | ON_CLICK -> NAVIGATE_TO 24:749
- interaction 21:1504 @ node 21:859 "Action / exploration" | top-level 21:710 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 21:1501 @ node 21:870 "Action / exploration" | top-level 21:710 | ON_CLICK -> NAVIGATE_TO 15:335
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID, query ID and search-attempt ID to result/candidate ID, source ID/revision, generation and source window. Carry exact source PTS/timebase; represent pending, empty, partial and terminal failure distinctly without replacing the last valid snapshot.
- **RC03 witness:** NQ04, NQ10, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 21:873 — D4 • 23 Discover / completed with no hits

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `QueryBar / explicit semantic intent`, `Navigation / Workspace selector`, `D4 • 23 Discover / completed with no hits`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Search state canvas`, `Explicit query submission`, `Primary state`, `Explicit state actions`, `Retained previous search`, `Prior valid snapshot`, `Cached synthetic sample`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `Prior query context`, `Search context`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:580 @ node 21:877 "NavItem / exploration" | top-level 21:873 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:581 @ node 21:879 "NavItem / exploration" | top-level 21:873 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:582 @ node 21:880 "NavItem / exploration" | top-level 21:873 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:583 @ node 21:881 "NavItem / exploration" | top-level 21:873 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 24:813 @ node 21:1001 "Action / exploration" | top-level 21:873 | ON_CLICK -> NAVIGATE_TO 21:557
- interaction 21:1496 @ node 21:1008 "Action / exploration" | top-level 21:873 | ON_CLICK -> NAVIGATE_TO 21:557
- interaction 21:1497 @ node 21:1010 "Action / exploration" | top-level 21:873 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 21:1505 @ node 21:1020 "Action / exploration" | top-level 21:873 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 21:1502 @ node 21:1031 "Action / exploration" | top-level 21:873 | ON_CLICK -> NAVIGATE_TO 15:335
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID, query ID and search-attempt ID to result/candidate ID, source ID/revision, generation and source window. Carry exact source PTS/timebase; represent pending, empty, partial and terminal failure distinctly without replacing the last valid snapshot.
- **RC03 witness:** NQ04, NQ10, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 21:1034 — D4 • 24 Discover / runtime unavailable

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `QueryBar / explicit semantic intent`, `Navigation / Workspace selector`, `D4 • 24 Discover / runtime unavailable`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Search state canvas`, `Explicit query submission`, `Primary state`, `Explicit state actions`, `Retained previous search`, `Prior valid snapshot`, `Cached synthetic sample`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `Prior query context`, `Search context`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:580 @ node 21:1038 "NavItem / exploration" | top-level 21:1034 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:581 @ node 21:1040 "NavItem / exploration" | top-level 21:1034 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:582 @ node 21:1041 "NavItem / exploration" | top-level 21:1034 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:583 @ node 21:1042 "NavItem / exploration" | top-level 21:1034 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 21:1498 @ node 21:1169 "Action / exploration" | top-level 21:1034 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 21:1499 @ node 21:1171 "Action / exploration" | top-level 21:1034 | ON_CLICK -> NAVIGATE_TO 21:557
- interaction 21:1506 @ node 21:1181 "Action / exploration" | top-level 21:1034 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 21:1503 @ node 21:1192 "Action / exploration" | top-level 21:1034 | ON_CLICK -> NAVIGATE_TO 15:335
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID, query ID and search-attempt ID to result/candidate ID, source ID/revision, generation and source window. Carry exact source PTS/timebase; represent pending, empty, partial and terminal failure distinctly without replacing the last valid snapshot.
- **RC03 witness:** NQ04, NQ10, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 21:1195 — D4 • 25 Discover / partial scope and preview states

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Inspector / source identity header`, `UI04 / Media caption`, `QueryBar / explicit semantic intent`, `Navigation / Workspace selector`, `D4 • 25 Discover / partial scope and preview states`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Discover visual results`, `Discover useful moments`, `Explicit search`, `Action / exploration`, `View controls`, `Visual card grid`, `Card row`, `#1  Studio rehearsal A`, `Admitted still (mock)`, `16:9 display mat (illustrative)`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `#2  Studio rehearsal A`, `#3  Vertical practice`, `#4  Studio rehearsal A`, `#5  Stage camera B`, `4:3 display mat (illustrative)`, `UI04 / Synthetic still / Stage • ensemble`, `#6  Archive transfer`, `Missing visual`, `Inspector`, `Divider`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:580 @ node 21:1199 "NavItem / exploration" | top-level 21:1195 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:581 @ node 21:1201 "NavItem / exploration" | top-level 21:1195 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:582 @ node 21:1202 "NavItem / exploration" | top-level 21:1195 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:583 @ node 21:1203 "NavItem / exploration" | top-level 21:1195 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 23:986 @ node 21:1213 "Action / exploration" | top-level 21:1195 | ON_CLICK -> NAVIGATE_TO 21:557
- interaction 23:985 @ node 23:982 "Action / exploration" | top-level 21:1195 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:543 @ node 21:1260 "Action / exploration" | top-level 21:1195 | ON_CLICK -> NAVIGATE_TO 15:920
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID, query ID and search-attempt ID to result/candidate ID, source ID/revision, generation and source window. Carry exact source PTS/timebase; represent pending, empty, partial and terminal failure distinctly without replacing the last valid snapshot.
- **RC03 witness:** NQ04, NQ10, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 21:1320 — D4 • 26 Research / minimum 900×620

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed authored minimum-size frame at 900×620; actual live resize/reflow and preference persistence NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `D4 • 26 Research / minimum 900×620`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Minimum research header`, `Cached synthetic sample`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `Keyboard sample controls`, `Five candidate-local samples`, `Candidate sample 1`, `UI04 / Synthetic still / Studio • leg lift`, `Candidate sample 2`, `Candidate sample 3`, `UI04 / Synthetic still / Studio • forward stretch`, `Candidate sample 4`, `UI04 / Synthetic still / Studio • reset`, `Candidate sample 5`, `UI04 / Synthetic still / Studio • extension`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:609 @ node 21:1324 "NavItem / exploration" | top-level 21:1320 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:610 @ node 21:1325 "NavItem / exploration" | top-level 21:1320 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:611 @ node 21:1326 "NavItem / exploration" | top-level 21:1320 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:612 @ node 21:1327 "NavItem / exploration" | top-level 21:1320 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:613 @ node 21:1328 "NavItem / exploration" | top-level 21:1320 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 21:1507 @ node 21:1446 "Action / exploration" | top-level 21:1320 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 21:1508 @ node 21:1448 "Action / exploration" | top-level 21:1320 | ON_CLICK -> NAVIGATE_TO 19:519
- interaction 21:1509 @ node 21:1450 "Action / exploration" | top-level 21:1320 | ON_CLICK -> NAVIGATE_TO 16:334
- interaction 24:878 @ node 21:1458 "Action / exploration" | top-level 21:1320 | ON_CLICK -> NAVIGATE_TO 24:814
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind source ID/revision and candidate ID to generation/window and sample IDs; retain exact source PTS/timebase and distinguish candidate-local from whole-source samples. Playback must verify source identity and eligibility before opening original media.
- **RC03 witness:** NQ05, NQ06, NQ07, NQ10: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 23:677 — D4 • 27 Discover / raw compact list

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `QueryBar / explicit semantic intent`, `Navigation / Workspace selector`, `D4 • 27 Discover / raw compact list`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Raw compact results`, `Discover useful moments`, `Explicit search`, `View controls`, `Raw ranked compact rows`, `#1  Studio rehearsal A`, `Admitted still (mock)`, `Frame`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `Moment details`, `#2  Studio rehearsal A`, `UI04 / Synthetic still / Studio • forward stretch`, `#3  Vertical practice`, `UI04 / Synthetic still / Contemporary • rehearsal`, `#4  Studio rehearsal A`, `UI04 / Synthetic still / Studio • leg lift`, `#5  Stage camera B`, `UI04 / Synthetic still / Stage • ensemble`, `#6  Archive transfer`, `Missing visual`, `Inspector`, `16:9 display mat (illustrative)`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:584 @ node 23:681 "NavItem / exploration" | top-level 23:677 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:585 @ node 23:682 "NavItem / exploration" | top-level 23:677 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:586 @ node 23:683 "NavItem / exploration" | top-level 23:677 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:587 @ node 23:684 "NavItem / exploration" | top-level 23:677 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:588 @ node 23:685 "NavItem / exploration" | top-level 23:677 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 23:975 @ node 23:695 "Action / exploration" | top-level 23:677 | ON_CLICK -> NAVIGATE_TO 21:557
- interaction 23:973 @ node 23:698 "Action / exploration" | top-level 23:677 | ON_CLICK -> NAVIGATE_TO 15:821
- interaction 23:974 @ node 23:699 "Action / exploration" | top-level 23:677 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 23:908 @ node 23:906 "Action / exploration" | top-level 23:677 | ON_CLICK -> NAVIGATE_TO 15:920
- interaction 18:546 @ node 23:735 "Action / exploration" | top-level 23:677 | ON_CLICK -> NAVIGATE_TO 15:920
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID, query ID and search-attempt ID to result/candidate ID, source ID/revision, generation and source window. Carry exact source PTS/timebase; represent pending, empty, partial and terminal failure distinctly without replacing the last valid snapshot.
- **RC03 witness:** NQ04, NQ10, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 23:776 — D4 • 28 Discover / grouped gallery

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Main workspace`, `Grouped gallery results`, `Discover useful moments`, `Explicit search`, `Action / exploration`, `View controls`, `Source groups — scrollable gallery`, `S01 group`, `#1  Studio rehearsal A`, `Admitted still (mock)`, `16:9 display mat (illustrative)`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `#2  Studio rehearsal A`, `UI04 / Synthetic still / Studio • forward stretch`, `#4  Studio rehearsal A`, `UI04 / Synthetic still / Studio • leg lift`, `One-hit source groups`, `Source group Vertical practice · raw rank 3`, `#3  Vertical practice`, `9:16 display mat (illustrative)`, `UI04 / Synthetic still / Contemporary • rehearsal`, `Source group Stage camera B · raw rank 5`, `#5  Stage camera B`, `4:3 display mat (illustrative)`, `UI04 / Synthetic still / Stage • ensemble`, `Source group Archive transfer · raw rank 6`, `#6  Archive transfer`, `Missing visual`, `Inspector`, `Divider`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:580 @ node 23:780 "NavItem / exploration" | top-level 23:776 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:581 @ node 23:782 "NavItem / exploration" | top-level 23:776 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:582 @ node 23:783 "NavItem / exploration" | top-level 23:776 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:583 @ node 23:784 "NavItem / exploration" | top-level 23:776 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 23:978 @ node 23:794 "Action / exploration" | top-level 23:776 | ON_CLICK -> NAVIGATE_TO 21:557
- interaction 23:976 @ node 23:796 "Action / exploration" | top-level 23:776 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 23:977 @ node 23:799 "Action / exploration" | top-level 23:776 | ON_CLICK -> NAVIGATE_TO 15:821
- interaction 18:543 @ node 23:842 "Action / exploration" | top-level 23:776 | ON_CLICK -> NAVIGATE_TO 15:920
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID, query ID and search-attempt ID to result/candidate ID, source ID/revision, generation and source window. Carry exact source PTS/timebase; represent pending, empty, partial and terminal failure distinctly without replacing the last valid snapshot.
- **RC03 witness:** NQ04, NQ10, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 24:749 — D4 • 29 Discover / terminal request failure

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed screenshot 1024×640 (source 1440×900); runtime responsive/reflow behavior NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `QueryBar / explicit semantic intent`, `Navigation / Workspace selector`, `D4 • 29 Discover / terminal request failure`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Search state canvas`, `Explicit query submission`, `Primary state`, `Explicit state actions`, `Retained previous search`, `Prior valid snapshot`, `Cached synthetic sample`, `UI04 / Synthetic still / Studio • stretch`, `Synthetic contact sheet crop`, `Prior query context`, `Search context`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:580 @ node 24:753 "NavItem / exploration" | top-level 24:749 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:581 @ node 24:755 "NavItem / exploration" | top-level 24:749 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:582 @ node 24:756 "NavItem / exploration" | top-level 24:749 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:583 @ node 24:757 "NavItem / exploration" | top-level 24:749 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 21:1498 @ node 24:772 "Action / exploration" | top-level 24:749 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 24:811 @ node 24:773 "Action / exploration" | top-level 24:749 | ON_CLICK -> NAVIGATE_TO 21:557
- interaction 21:1506 @ node 24:781 "Action / exploration" | top-level 24:749 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 21:1503 @ node 24:792 "Action / exploration" | top-level 24:749 | ON_CLICK -> NAVIGATE_TO 15:335
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind library ID, query ID and search-attempt ID to result/candidate ID, source ID/revision, generation and source window. Carry exact source PTS/timebase; represent pending, empty, partial and terminal failure distinctly without replacing the last valid snapshot.
- **RC03 witness:** NQ04, NQ10, NQ11: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

### 24:814 — D4 • 30 Research / minimum 900×620 next sample

- **Evidence:** design-context, screenshot and interaction-context calls each returned individually. Observed authored minimum-size frame at 900×620; actual live resize/reflow and preference persistence NOT_OBSERVED. No temporary authenticated screenshot URL is retained.
- **Design-context component labels:** `Action / exploration`, `D4 • 30 Research / minimum 900×620 next sample`, `Shared navigation`, `NavItem / exploration`, `Space`, `Main workspace`, `Minimum research header`, `Cached synthetic sample`, `UI04 / Synthetic still / Studio • forward stretch`, `Synthetic contact sheet crop`, `Keyboard sample controls`, `Five candidate-local samples`, `Candidate sample 1`, `UI04 / Synthetic still / Studio • leg lift`, `Candidate sample 2`, `UI04 / Synthetic still / Studio • stretch`, `Candidate sample 3`, `Candidate sample 4`, `UI04 / Synthetic still / Studio • reset`, `Candidate sample 5`, `UI04 / Synthetic still / Studio • extension`, `Status footer`
- **Existing NUI candidate surface:** NOT_OBSERVED. Matrix status: NOT_OBSERVED. Recorded deviation / missing witness: NOT_OBSERVED.
- **Complete interaction-context response:**

```text
- interaction 18:609 @ node 24:817 "NavItem / exploration" | top-level 24:814 | ON_CLICK -> NAVIGATE_TO 15:335
- interaction 18:610 @ node 24:818 "NavItem / exploration" | top-level 24:814 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 18:611 @ node 24:819 "NavItem / exploration" | top-level 24:814 | ON_CLICK -> NAVIGATE_TO 16:427
- interaction 18:612 @ node 24:820 "NavItem / exploration" | top-level 24:814 | ON_CLICK -> NAVIGATE_TO 16:508
- interaction 18:613 @ node 24:821 "NavItem / exploration" | top-level 24:814 | ON_CLICK -> NAVIGATE_TO 16:609
- interaction 21:1507 @ node 24:827 "Action / exploration" | top-level 24:814 | ON_CLICK -> NAVIGATE_TO 15:702
- interaction 21:1508 @ node 24:828 "Action / exploration" | top-level 24:814 | ON_CLICK -> NAVIGATE_TO 19:519
- interaction 21:1509 @ node 24:829 "Action / exploration" | top-level 24:814 | ON_CLICK -> NAVIGATE_TO 16:334
- interaction 24:879 @ node 24:833 "Action / exploration" | top-level 24:814 | ON_CLICK -> NAVIGATE_TO 21:1320
```
- **Backend requirements/identity binding (inferred handoff; verify against current RC03 contract):** Bind source ID/revision and candidate ID to generation/window and sample IDs; retain exact source PTS/timebase and distinguish candidate-local from whole-source samples. Playback must verify source identity and eligibility before opening original media.
- **RC03 witness:** NQ05, NQ06, NQ07, NQ10: cite exact candidate commit/tree and exercise the named state with a controlled fixture/source identity; preserve backend receipts, generation, source revision and source-native PTS/timebase. Record native output and deviation. Generated qualification requires an exercised connected native application with authorized generated media and actual backend services; static Figma frames, mocks and disconnected UI simulations do not satisfy that witness. This can satisfy applicable generated qualification only; it does not establish real-media operational acceptance, production reliability or archive-scale readiness.

## Cross-frame evidence limits

- Figma MCP retrieval is design evidence, not native rendering or behavior evidence. The hierarchy list is the set of component labels returned in design context, not an assertion that every label is visible simultaneously.
- Complete interaction strings are reproduced above without arbitrary truncation. Prototype links do not, by themselves, specify backend contracts.
- The screenshot metadata establishes static frame dimensions only. Responsive behavior, transitions, persistence, keyboard navigation and playback are NOT_OBSERVED unless a separate witness says otherwise.
- Candidate source surfaces and functional limits come from the preserved original NUI traceability matrix. They are not product acceptance claims.
- RC03 handoff: P2 closes reusable search-card preview behavior only. Gallery-specific NQ01 needs source-card evidence in P3 and consolidated revalidation in P5. P3 owns NQ02/NQ03 and source context for NQ05/NQ06; P4 integrates NQ04–NQ10; P5 supplies consolidated restart, lifecycle and safety witnesses.
- Original media is immutable. Preserve source ID/revision, generation, occurrence/window, source-native integer PTS and rational timebase. Semantic timestamps do not define edit boundaries.
