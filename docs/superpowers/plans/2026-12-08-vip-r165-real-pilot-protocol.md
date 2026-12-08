# VIP Real-video Retrieval Pilot Protocol Preparation Plan

> **For agentic workers:** This is a documentation-only preparation plan. Do not perform pilot execution without a separate protocol and exact run authorization.

**Goal:** Prepare the smallest scientifically defensible protocol to evaluate retrieval usefulness on a permission-cleared real-video sample.

**Architecture:** Version a protocol against existing dataset lineage, P6 authority/evaluation contracts and the historical PR #325 evidence. Keep exploratory development results separate from confirmatory human-qualified claims. Do not build another evaluator or alter historical runs.

**Tech Stack:** Existing protocol and repository contracts; documentation/schema consistency checks only during this planning phase.

**Spec:** R164 completion decision at canonical main `988d89d8ba31d5cc87e393b1a13d04699c51bc81`; historical protocol `docs/superpowers/specs/2026-11-23-vip-archive-retrieval-quality-design.md`; P6 contracts at `6dbdc3c4c76ee40780fd6a221624e6d33708caa3`.

## Global Constraints

- PR #325 remains immutable exploratory evidence; do not reinterpret or overwrite its records.
- No accepted human semantic score or approved real-video source list currently exists.
- Existing archive inventory is metadata-only; source/session/performer/duplicate grouping and visual rights remain unestablished.
- Do not invent sample size, success threshold or source list.
- Do not access media, acquire dependencies/models, run inference/indexing/provider calls, or promote Gates.
- Confirmatory claims require qualified independent human relevance judgments, adjudication and Owner disposition.

## Review Focus

- Leakage across query/source/performer/session/near-duplicate groups: require group-level split evidence.
- Incomplete result pool or missing queries: retain explicit denominators and not-computable states.
- Historical tokenizer warning overgeneralized: assess only against exact selected model/runtime and record applicability.
- AI-generated labels mistaken for gold: prohibit from confirmatory ground truth.
- Permission or retention unknown: leave eligible set empty and prevent execution authorization.

---

### Task 1: Create a versioned protocol from existing contracts

**Files:**
- Create: `docs/superpowers/specs/2026-12-08-vip-real-video-retrieval-pilot-protocol.md`
- Reference: `docs/superpowers/specs/2026-11-23-vip-archive-retrieval-quality-design.md`
- Reference: `docs/agent-runs/vip-authentic-pilot/runs/20261123T193500+0300-siglip2-authentic/`
- Reference: existing dataset inventory/preparation report when published with R164
- Reference: `src/vip_fvs/eval_metrics.py`, `src/vip_fvs/eval_contracts.py`, `src/vip_fvs/eval_partitions.py`

**Interfaces:** Consumes existing source/rights/lineage records, evaluation authorities and metrics. Produces a protocol schema/checklist for a prospective run; no source list or run artifacts.

- [ ] Define purpose and separate exploratory from confirmatory claims.
- [ ] Require permissions, privacy/consent, retention and use scope per exact source before admission; until then mark source eligibility `NOT_ESTABLISHED`.
- [ ] Require source, session, performer, occurrence and duplicate/near-duplicate grouping; hold related groups together and report any unknown lineage as leakage risk.
- [ ] Freeze query set, intent groups, split, complete eligible candidate pool, ranking cutoff, ordering, metric formulas/denominators and all missing/unjudged/no-positive/zero-result states before results are viewed.
- [ ] Require two independent qualified reviewers and adjudication for confirmatory labels; AI labels may be exploratory only.
- [ ] Record exact model/checkpoint, processor/tokenizer, code/runtime/environment, source-native stream/PTS/timebase provenance, warnings, resource/timing and artifact commitments for each prospective run.
- [ ] Add a warning-applicability decision: compare historical BOS/EOS warning against the exact selected tokenizer/processor/runtime; resolve or explicitly scope it before any run, without treating unrelated warning as a global blocker.
- [ ] State privacy-safe disclosure and retention, abort triggers, resource limits, stop conditions and prohibited operations. Do not set sample size/threshold or name sources absent feasibility/approval.

### Task 2: Reconcile protocol against existing metric and lineage contracts

**Files:**
- Modify: `docs/superpowers/specs/2026-12-08-vip-real-video-retrieval-pilot-protocol.md`
- Reference: `src/vip_fvs/eval_metrics.py`, `src/vip_fvs/eval_contracts.py`, `src/vip_fvs/eval_partitions.py`

**Interfaces:** Consumes current accepted contract fields and returns a mapping table from protocol requirement to existing contract or explicit external prerequisite.

- [ ] Verify every proposed metric, status and authority exists in current contracts; remove or label any unsupported field instead of implying implementation.
- [ ] Demonstrate denominator semantics against complete eligible pool and returned rank prefix; preserve `NOT_COMPUTABLE` when judgments/pool/output are incomplete.
- [ ] Preserve exact query/source/movement-instance/occurrence identity and native timing; do not compare model claims across incompatible profile identities.
- [ ] Explicitly list rights, review personnel, source grouping, model/runtime and execution approval as unmet preconditions until supplied.

### Task 3: Static protocol self-review and receipt

**Files:**
- Create: `docs/agent-runs/2026-12-08-r165-pilot-protocol-preparation/RECEIPT.md`
- Review: new protocol and existing references

**Interfaces:** Consumes the document and contract crosswalk. Produces a compact checklist result; no runtime dataset/model/media evidence.

- [ ] Check references, formulas, thresholds and source list for unsupported assumptions; leave unknown values unset.
- [ ] Confirm historical PR #325 is referenced as exploratory and immutable, not an accepted baseline score.
- [ ] Run only static Markdown/link/schema consistency checks that do not read media or invoke model/runtime.
- [ ] Record `PROTOCOL_PREPARED_ONLY`; enumerate every separate approval/input required before execution.

**Dependencies:** Documentation preparation is independent. Execution waits permission/rights, source lineage/splits, qualified reviewers, exact model/runtime, resource/disclosure commitments, protocol approval and separate Owner run authorization.

**Acceptance:** protocol is versioned and contract-aligned, source list/sample size/threshold remain unmanufactured, exploratory and confirmatory claims are separate, and execution remains impossible without all enumerated preconditions.

**Stop condition:** rights, lineage, human-review, denominator or runtime prerequisites cannot be specified without guessing. Record them as blockers; do not access or run anything.
