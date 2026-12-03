# ADR-012: T6a cached visual preview and advanced retrieval priority

**Disposition:** ACCEPTED_WITH_LIMITATIONS_CONTINUE  
**Decision ID:** VIP-G02-ADR-012  
**Candidate base:** `137fb38de6527ddfda81a7fef52f3676560322a2`  
**Scope:** Accept the reported synthetic T6a milestone; rebalance the active implementation frontier toward T2d, T2c and portfolio integration.

## Ruling

- Accept the reported 3x2 contact sheet and 6x1 filmstrip as synthetic demonstration configurations. They are not frozen production sampling policies. Preserve independent configuration identity for whole-video contact sheets, whole-video or interval filmstrips, cached scrubbing frames, source revision, selected stream and sampling provenance.
- The reported cached artifacts remain usable after source detachment. Cached hover scrubbing, collections, Index Manager and Settings are not established by this milestone. Independent artifact review remains pending.
- Preserve the T6 limitations: synthetic source-policy authenticity only; playback locator TOCTOU remains open; playback byte continuity and native PTS mapping are not established; real archive playback authorization is not granted.
- Prioritize T2d canonical metadata eligibility before ranking and T2c stored-vector moment/video similarity as the next primary implementation work. If capacity allows one substantial task, prioritize T2d.
- The next T2d milestone should exercise a synthetic persistent index through validated metadata filter, canonical eligibility mask, ranking/top-k, shared discovery response and eligible CLI/MCP presentation. Preserve ADR-002 vocabulary and unfiltered behavior. Do not reopen the approved metadata API design.
- Continue P0 portfolio integration coordination: preserve the current candidate unchanged, establish exclusive writer ownership through supported means, and prepare exact-diff controlled publication and hosted CI. Do not bypass Git restrictions.
- Continue EG2 admission as independent P1 work. Collections are P1; cached scrubbing is P2.
- Campaign remains active. The T6a implementation and running-app observations are locally reported evidence pending independent candidate inspection.

## Evidence and boundaries

The Architect reviewed the T6a milestone report in the designated authenticated project conversation and returned this ruling. The local 103-entry source archive and digest were reported, but the Architect did not independently access or hash that archive. Canonical main remains unchanged; PR #331 remains open, draft and unmerged at the reported checkpoint `137fb38de6527ddfda81a7fef52f3676560322a2`.

No remote publication, hosted CI, real/private media, model inference, dependency installation, or production qualification is authorized or claimed by this ruling.
