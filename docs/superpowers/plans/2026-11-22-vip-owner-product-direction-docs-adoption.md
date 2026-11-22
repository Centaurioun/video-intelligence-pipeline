# VIP Owner Product Direction Documentation Adoption — Implementation Plan

> **2026-11-22 execution closeout (docs-only):** All 20 plan checklist items were exercised and checked against the exact proposed PR #307 and GitHub file contents. `main@8fc4569b95ed4cde7e30111176806c9722531c4a` was the verified base; the PR has only the eight expected Markdown paths. New links and frozen-file blob identity checks passed. This marks the **documentation preparation and draft PR deliverable**, not runtime tests, model/media acceptance or merge completion. The Owner separately requested an adversarial review and conditional merge after this plan was written; no merge is implied by these checked boxes. The original scope/authority text below is preserved as historical planning context.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans or subagent-driven-development for scoped execution. Steps use checkbox syntax for traceable review. This is a **docs-only** plan; it grants no feature implementation or media/model/cloud operations.

**Goal:** Reconcile the living project documents with the Owner-approved long-term outcome (multi-source human-editable Reels proposals) and prospective 5+5 AI-assisted evaluation design, without altering historical or frozen evaluation evidence.

**Architecture:** Retain the full approved design as a dated specification, record a small prospective ADR, and add narrow navigation/scope updates to canonical product and handoff documents. Preserve all existing history and Gate contracts; a draft PR against verified `main` is the sole integration deliverable.

**Tech stack:** Markdown, GitHub branch/PR; no executable product code changes.

**Spec:** `docs/superpowers/specs/2026-11-22-vip-editorial-product-goal-and-ai-evaluation-design.md`

## Global constraints

- Baseline `main@8fc4569b95ed4cde7e30111176806c9722531c4a`; check live head again before PR creation.
- Do not merge or modify `main`; this is a reviewable draft PR.
- Preserve `docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md`, all historical result records, canonical contracts, and `AGENTS.md`.
- The 59 × 3 = 177 human judgments remain pending; historical AI-only labels are not human ground truth, and `GOLD_ACCEPTED=false`.
- Keep source immutability, exact PTS/timebase proof for cuts, evidence classes, human editorial authority, and all separate egress/model/media/production grants.
- No browser automation, file upload, new AI execution, real-media work, code changes, or Gate promotion.

## Review focus

1. **Product scope regression:** no wording that reduces the Owner's ultimate goal to retrieval-only or implies autonomous Reels publishing.
2. **History laundering:** existing frozen design/runs/old alpha freeze must remain discoverable and not be silently rewritten as completed or superseded evidence.
3. **Human-gold laundering:** AI 5+5 consensus, even 10/10, cannot be presented as a human-approved result.
4. **Privacy/authority leakage:** prior social-media permission does not automatically authorize third-party AI transmission of the source.
5. **PR/branch safety:** PR #305 touches a separate handoff; document its still-open status without inventing completion or merging the two branches.

## Tasks

### Task 1 — Preserve approved design
**Files:** Create `docs/superpowers/specs/2026-11-22-vip-editorial-product-goal-and-ai-evaluation-design.md`.

- [x] Copy the full Owner-reviewed source into the repository without silently deleting its history.
- [x] Add an adoption header distinguishing Owner's docs-only approval from implementation authorization.
- [x] Verify the source is non-public-sensitive and contains the 5+5, random audit, 177, Reels, and PTS safeguards.

### Task 2 — Record prospective authority
**Files:** Create `docs/decisions/ADR-0004-owner-reels-outcome-and-ai-assisted-review.md`.

- [x] Record accepted product direction, 5+5 review goal, alternatives, rejected automatic human-gold substitution, and reconsideration triggers.
- [x] Preserve old ADRs, D02/D24/D25 historical decisions and frozen Gate contracts.
- [x] Verify status grammar: product direction approved; evaluator implementation, NLE, cloud/media operations pending.

### Task 3 — Align product surface without product claims
**Files:** Modify `PRODUCT.md` and minimally `docs/project/00_PROJECT_CHARTER.md`.

- [x] State user-requested natural-language, multi-source, editable Reels proposals as the long-term outcome, not a built feature.
- [x] Keep edit proposals distinct from actual human-accepted Gate-3 plans and authorized exports.
- [x] Retain present retrieval / evidence and non-production UX constraints, and mark preview/interface as proposed.
- [x] Check no unsupported NLE compatibility or real 400h coverage claim.

### Task 4 — Reconcile living handoff and indexes
**Files:** Modify `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`, `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`, `docs/INDEX.md`.

- [x] Add concise dated overlay preserving full historical sections.
- [x] Record 14 prior PR merges as **reported, independently verify count if reasserted**, and PR #305 as open at observed time.
- [x] Keep original 177-label status and synthetic-only versus authentic evidence distinct.
- [x] Show Gate 0–3 dependencies, future implementation scopes and links to approved spec and ADR.
- [x] Correct stale 'CURRENT' entrypoints without rewriting historic freeze.

### Task 5 — Verify and open draft PR
**Files:** No additional changes except necessary docs-only repairs.

- [x] Verify branch descends from the pinned `main` SHA and compare exact changed-file list (docs/Markdown only).
- [x] Re-fetch files and verify expected text, valid internal Markdown links, owner decision and status semantics.
- [x] Verify no source/test changes, no secrets/absolute private paths, no modifications to frozen study.
- [x] Open **draft PR** against `main`, include verification limitations and links; report URL and head SHA.
- [x] Preserve branch and never merge without separate Owner instruction.

## Completion evidence

A draft PR is complete **only** if the exact branch/head and changed paths are verified by GitHub, the docs-only coverage checklist passes, and PR metadata confirms `base=main`, `draft=true`, `merged=false`. No runtime test or model/media result is claimed by this documentation check.
