# ADR-0004 — Owner product outcome and prospective AI-assisted relevance review

**Date:** 2026-11-22
**Decision status:** `OWNER_APPROVED_DIRECTION / DOCS_ONLY_ADOPTION`
**Authority:** Explicit Owner approval of the 2026-11-22 design and permission to prepare a documentation PR. Implementation/runtime authorizations remain separate.
**Design:** [VIP Owner product goal and AI evaluation spec](../superpowers/specs/2026-11-22-vip-editorial-product-goal-and-ai-evaluation-design.md)
**Evidence baseline:** independently observed `main@8fc4569b95ed4cde7e30111176806c9722531c4a`; current or future status must be checked anew.

## Context and problem

The original 2026-09-07 `Video_Intelligence_Pipeline_Raporu_v1.0.md` describes a local-first semantic archive that finds useful moments across sources and supports editable social-media Reels workflows. A later provisional `PRODUCT.md` narrowed the stated positioning to retrieval and evidence-preserving editorial handoff; it even named an autonomous reel generator as a non-goal. The Owner has clarified the intended **long-term product outcome**, which must not be confused with a claim about today's software.

The bounded existing SigLIP2 Base index contains 59 sampled frames from one video. `VIP/RETRIEVAL-QUALITY/01` used 3 search intents and 12 query formulations; 177 relevance cells were assessed by a single AI for exploratory diagnosis, not accepted by human raters. Frozen protocol requirements are **two independent human reviewers**, third-person adjudication when necessary, blinded relevance labels, and explicit acceptance. `GOLD_ACCEPTED=false`. The Owner does not want every ordinary development diagnostic to depend on personally grading hundreds of such cells.

## Decision A — Outcome and human authority

VIP's ultimate purpose is to reduce manual footage search and rough-cut assembly time for a large (target approximately 400-hour) dance/ballet/performing-arts archive. A user should be able to request, in natural language, **multiple genuinely different, editable Reels draft proposals** built from useful moments in different source videos.

The draft may provide more surrounding source material and a longer rough-cut than the requested target duration, because the Owner will shorten and revise it. Source provenance, musical rights, image framing, candidate diversity and original clip context should remain inspectable. The proposed external editor/NLE is **not chosen or verified** (e.g. Premiere or another tool), and an editable timeline import is a future acceptance requirement, not a current claim.

Separate stages remain authoritative: semantic/retrieval candidate (not an exact cut); deterministic source-native `MEASURED` interval proof for actual cut ranges; `AI_PROPOSED_EDIT` or other clearly nonbinding rough-cut proposal; genuine human inspection/decision; versioned eligible edit plan; separately authorized production/export/QC. An earlier conceptual storyboard suggestion may exist without measured cuts, but cannot masquerade as a cut-ready or export-eligible plan. The names here describe design states, **not new canonical schema enums or implemented interfaces**. Do not silently modify frozen Gate-3 placement or human-decision contracts. No automatic publication or assertion that the assistant has approved the Owner's edit.

## Decision B — Repeated, family-aware AI evaluation as a prospective diagnostic

The Owner-selected **target design** is 5 independent *sessions* of ChatGPT and 5 of Gemini, all judging the same frozen eligible candidate/intent set with identical blind rubric, neutral IDs, no retrieval rank/score leakage, and no inter-session feedback. Ten sessions are **not ten independent human experts** and are not automatically independent statistical samples.

Record per-session provider/model identity when available, prompt/rubric/candidate manifest digests, input coverage, graded decision, optional basis/uncertainty and validity. Compute family-internal consistency, cross-family distributions, variance and disagreement. Preserve missing, refused, corrupt or not-observed responses instead of treating them as negative labels. Do not average uncalibrated confidence values into a factual accuracy probability.

An example routing strategy (not frozen threshold): matching class with 4/5 or greater votes in **each** family enters `AI_CONSENSUS_PROVISIONAL`; opposing family modes, uncertainty, inadequate visual evidence and high editorial impact are candidates for targeted human checks. In addition, use a **reproducible random audit sample from high-consensus cases** to detect shared correlated errors. Audit rate, priority thresholds, model identities, allowed budget and visual-resolution requirements remain prospective calibration decisions; no claim of exactly three human checks.

The Owner may defer optional manual review while allowed automated diagnostic analysis continues. Human-only benchmark acceptance, required legally/materially consequential approval, real editorial acceptance, actual production/export and publication remain human-controlled. Existing frozen `QUERY_AND_LABEL_PROTOCOL.md`, its 177-row template, result summaries, experiment identities and all historical decisions are preserved, **not retroactively rewritten**. AI-only feedback can guide later experiments but does not fine-tune or automatically retrain SigLIP2.

## Decision C — Research and execution boundary

The initial one-video probe is useful for method diagnostics, not proof of 400-hour accuracy or continuous temporal event coverage. A future separately approved study should include multiple source families, varied stage/studio/lighting/negative cases, source/session-disjoint held-out evaluation, and distinct measures for sampling coverage, retrieval relevance/ranking and actual editorial use.

Codex/browser/UI upload to ChatGPT or Gemini, ZIP/container behavior, model inference, high-resolution extraction, and paid or remote-provider use must be proved through a separately authorized bounded test. The Owner states that the performers/families have authorized existing social-media use; this is **not itself a general grant for new provider-side data processing**. Preserve local-first default and explicit egress/retention policy. Do not put private images, identities, locators, reviews, query texts or media into public Git.

Source bytes remain immutable. Semantic/provider timestamps are nonbinding candidate evidence; actual cuts require deterministic native PTS/timebase/frame proof. Preserve the canonical evidence classes `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED` and `EDITORIAL_INFERENCE`; `NOT_OBSERVED` is a state marker, never a class.

## Alternatives and trade-offs

- **Require the Owner to complete 177 labels now as a global delivery gate — rejected.** This protocol is necessary for *its specific human-accepted experiment*, not for unrelated dependency-safe product work.
- **Treat 10/10 AI agreement as ground truth — rejected.** Common correlated mistakes cannot be ruled out by agreement alone.
- **Two sessions only as a permanent cap — not selected.** It obscures within-family response variance; session repetition is useful diagnostic information when cost/availability permit.
- **Unlimited ensemble runs — rejected.** Additional repeats can provide diminishing and correlated information, increasing cost and review noise. The selected 5+5 target is a versioned protocol, not an assurance of precision.
- **Build an autonomous publishing app before retrieval evidence — rejected for now.** The desired product makes *editable draft proposals* for human refinement, not automatic release.
- **Keep retrieval-only as the ultimate product position — rejected as the final mission.** Retrieval is a necessary enabling subsystem, not the Owner's intended outcome.

## Reconsideration triggers

Revisit the 5+5 panel only after measured model-family variance, human audit errors, operational limits and budget. Reconsider added sampling, metadata/tagging, audio, fusion or fine-tuning only after documented retrieval/editing failure mechanisms. Select NLE adapter/preview strategy only after an end-to-end **authorized, multi-source, human-editable** trial and measured import compatibility.

## Relation to prior authority

This ADR does **not** rewrite historical `D02`, `D24`, `D25`, the four Gate contracts, the frozen relevance protocol, prior Gate acceptance, source rights, operating permits, or the historical alpha freeze. It records a higher-level Owner-confirmed long-term product outcome and a separately scoped future AI-review approach. Implementation design, `writing-plans`, TDD, explicit scope/rights authorizations and verification are still required.

**This PR is documentation-only.** It does not create model, browser, source archive, provider/cloud, production/export, Gate-promotion, or protected-main merge authority.
