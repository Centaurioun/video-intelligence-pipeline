# Architecture and binding decision register

## Product scope

The 2026-12-01 Owner product-scope override defines local-first, source-attributed natural-language video/moment discovery, quality-first reusable multi-scale local indexes, AI-first query expansion and local fallback, an independent MCP server, and a shared core with a visual desktop library/search UI. Gate 3 cutting, montage, edit plans, timeline/NLE, render/export, output QC and related work remain parked; historical Gate 3 evidence is unchanged. Original playback and preview are not edited-media export. Local MCP does not imply local model inference. Preserve immutable sources, source-native PTS/timebase and assertion-level evidence classes. Use only supported account mechanisms and no quota bypass.

## Binding rulings

- **RUL-017 / COMP-D101:** corrected I02B1 candidate accepted and qualified in bounded scope. Identity binds occurrence + content digest + size + mtime; baseline and correction remain separate. Q01 result and receipt limitations remain distinct.
- **RUL-018 / COMP-D102–D111:** I02B2 generation-validation implementation and characterization accepted; candidate `d2f6325...` frozen cumulative foundation. Self-consistent historical manifest/inventory still validates under schema v1. This is a compatibility boundary gap, not a reason to overload the generation validator. COMPAT-01 design and I02B3/B4 planning were authorized; publication/reopen and operational compatibility remained held. Future qualification argv record must be built from the actual launch argument construction. Effective CPU enforcement, network isolation and hard memory/scratch ceilings were not demonstrated.
- **RUL-019:** I02A/B1/B2 terminal qualified (31, 16, 17 separately focused passes). Legacy self-consistency gap established. COMPAT-01 design-only; I02B3/B4 executable planning authorized but implementation held. I02B3/B4 decomposition evidence-dependent. I02B5 dependency preparation could continue. No push/PR/merge, main or RC03 mutation, migration, production/public operation, real media/model/provider, security probe or Gate promotion.
- **RUL-020 / COMP-D112–D123:** deterministic revision recomputation plus integrity-bound future derivation ID approved; source provenance/currentness remain separate; cold/warm compatibility required; inventory is the single corrected derivation owner. COMPAT-02 executable planning authorized; implementation held pending exact packet. Standalone private SQLite I02B3 exact two-path transfer + three test additions + one test-file attempt authorized. I02B4 design only, implementation held; cross-resource atomicity not established. Prefer current WriterLock, immutable record, CAS and pointer switch; do not add a transaction coordinator/journal/database absent evidence. Worker ceiling four under Codex ruling; automatic retries prohibited. No canonical integration or publication under RUL-020.
- **Owner Directive 002:** suspend Codex campaign execution; preserve all work and prepare Antigravity succession. Owner Directive 002A narrowly authorizes remote branch, safe preservation branches and an open Draft PR solely for handoff durability. It still prohibits merging, canonical-main/RC03 changes, production activation and Gate promotion.

## Compatibility and publication decisions

Corrected revision identity is library namespace UUID5 over JSON `[occurrence_id, SHA256, size, mtime_ns]`. Compatibility requires recomputing persisted entries through the inventory-owned implementation. Historical records without the new discriminator are refused for admission and preserved; mismatch, mixed semantics, missing/malformed evidence or unknown schema/version refuse whole state. This proves formula consistency only, not scan authorization, current-media agreement or authenticity against coordinated tampering.

An ID placed only in an unbound sidecar/cache or extra record field is insufficient. The COMPAT-02 plan proposes a versioned canonical publication-record envelope whose digest binds the discriminator to the current token, while leaving generation manifest v1 unchanged unless a later approved plan requires a change. This is a proposal, not implementation approval. Token callers and exact dependency closure need reconciliation. Reopen is structural and does not read media; publication’s current-source rescan is the place that can refuse source mismatch.

Publication has durable boundaries across vector bytes, video SQLite rows, committed mirror, job checkpoints, immutable generation records and the `current` pointer. Recovery must be deterministic at each boundary. No global atomic transaction is claimed. Preserve the previous current pointer on CAS/refusal; preserve orphan immutable records; never infer job completion from a pointer.

## Evidence and integration rules

Use assertion-level `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is availability/status, not an evidence class. Semantic timestamps are not frame-accurate cuts; source PTS/frame and timebase are distinct. Source media is immutable. The canonical destination remains main, but no merge is authorized here. Exact candidate, branch, tree, test, review, receipt, hosted CI, adoption, production and Gate status are separate predicates. A passing focused synthetic slice is not integrated product acceptance.

## Rejected alternatives / triggers

- No whole-branch merge as an initial convergence strategy; use exact contract mapping and selective staged convergence.
- No main-only rebuild assumption or RC03-as-canonical assumption without evidence. Preserve both lineages and existing fail-closed controls.
- No historical identity migration/translation or silent rewrite.
- No new coordinator solely because resources differ.
- Reconsider the record-token envelope if persisted consumers require manifest-hash token semantics, or source closure demonstrates incompatible ownership. Reconsider product lineage only after exact authority/state contract evidence.

## Durable source references

The exact observations, plans and source map are shipped in `evidence/`. Relevant files include `architect-rul-017-observation-0001.md`, `architect-rul-019-observation-0001.md`, `architect-rul-020-observation-0001.md`, `comp-i02b-compat-01-design-0001.md`, `comp-i02b-compat-02-executable-plan-0001.md`, `comp-i02b3-b4-transaction-boundary-map-0001.md`, its findings addendum, and `comp-i02b4-publication-recovery-design-0001.md`.
