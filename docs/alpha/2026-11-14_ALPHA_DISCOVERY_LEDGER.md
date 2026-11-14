# SigLIP2 Base Single-Video Alpha — Discovery and Decision Ledger

**Campaign:** `SIGLIP2_BASE_SINGLE_VIDEO_ALPHA_20261114`  
**Initial status:** `REVIEW_FIRST / NO_BUILD`. No discovery has been promoted, implemented or independently verified by this documentation-only setup.  
**Authority:** `docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`.  
**Canonical classes:** `MUST_FOR_ALPHA`, `OWNER_BLOCKED_MUST`, `DEFERRED_COMMITTED`, `SUGGESTED_NOT_APPROVED`, `REJECTED_OUT_OF_SCOPE`.  

## 1. New findings (append, do not erase history)

| Finding ID | Observed SHA and source | Actual observation | AC blocked and causal proof | Classification | Minimal disposition / authority | Evidence or STOP |
|---|---|---|---|---|---|---|
| — | — | **NO NEW FINDINGS RECORDED YET** | — | — | — | — |

For every new finding copy the YAML template in `docs/project/14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md`. The original source, exact tests, permissions, reviewer, immutable candidate SHA and outcome must be linked. **Never mark MUST because a feature is appealing**; one `AC-01..07` must demonstrably be impossible without the minimal action. Never silently transform a suggestion into a committed task.

## 2. Already-deferred committed work

Source of truth remains `14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md` section B: `D01..D09`. This ledger records **newly discovered dependencies or amendments**, not duplicate tickets for those nine frozen deferred entries. No execution before alpha Owner handoff and separate later authority.

## 3. Suggestions (not approved for implementation)

Source of truth remains `14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md` section C: `S01..S04`. Owner ratified keeping these ideas on record only. New suggestions go here with benefit, risk, source and dated proposer, but cannot be deployed, granted a coding lane or made an alpha gate.

## 4. Owner-blocked decisions

No new exact model/asset, real-media, inference, Gate B or architecture permission is inferred from alpha scheduling documents. Add each **proposed** bounded ruling with governing authority, exact operations/paths/assets/source SHA, test and expiry. Track `PENDING_OWNER_DECISION` until explicit approval; never change `Gate B=NO_GO_BLOCKED` as a documentation shortcut.

## 5. Review milestones

- [ ] Local/remote sync confirmed in a clean isolated Antigravity worktree (actual HEAD recorded).
- [ ] A00 current code/authority matrix reviewed by Owner.
- [ ] Concrete file/test ownership and safe Teamwork lanes reviewed by Owner.
- [ ] Missing authorization decisions explicitly resolved before restricted operations.
- [ ] Implementation GO issued **separately**; none in this ledger at creation.
- [ ] A01–A06 executed only after the applicable grants; true exact-SHA evidence collected.
- [ ] Alpha candidacy independently reviewed and explicitly accepted by Owner.
