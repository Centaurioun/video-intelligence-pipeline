# R227 — Real Pilot Readiness Implementation Plan

**Status:** planning artifact only; no implementation or run is released.
**Design:** [R227 Real Pilot Readiness Design](R227_REAL_PILOT_READINESS_DESIGN.md)
**Base for a future implementation release:** must be re-established by the Architect; this plan's current documentation base is `af8ead1536db9cdb2aba20b4f671fdba624bcf2e`.

## Goal and boundaries

Implement the smallest receipt-first startup and route needed for a corpus-bound, exploratory real-video pilot using the accepted `direct-modality-v2` POINT/VIDEO_WINDOW pair and the R214 shared retrieval route. Before any model invocation, validate a separately trusted, exact-scope pilot authorization; immutable model/processor/tokenizer/runtime/code identity; the applicable qualification receipt; query/corpus/pool commitments; schemas; and exact index-generation identities. Reuse the existing one-load bundle and VIDEO_WINDOW search path.

This plan does not authorize source changes, test execution, runtime setup, model loading/inference, media access/indexing, provider/network activity, Gate promotion, production use, or canonical-main integration. Each requires the later exact release appropriate to that operation.

## Future exact writable paths

Paths below are candidate implementation ownership only. A future Architect release must reconfirm them, base SHA, changed path set, and any needed schema paths before writes. Keep candidate-binding/model/receipt contract edits serialized under one owner.

| Task | Exact future paths | Responsibility |
|---|---|---|
| A. Pilot authority schema | `src/vip_fvs/pilot_authority.py` (new); `tests/vip_fvs/unit/test_pilot_authority.py` (new) | Canonical immutable envelope, pinned digest, issuer/status/expiry validation, exact corpus/query/pool/index scope and limit checks. Keep this authority type distinct from `EG2CandidatePrecallBinding`. |
| B. Pre-call identity closure | `src/vip_fvs/eg2_candidate_identity.py`; `src/vip_fvs/eg2_model_loader.py`; `src/vip_fvs/local_semantic.py`; `src/vip_fvs/representation_admission.py` only if a demonstrated compatibility gap exists; corresponding existing tests `tests/vip_fvs/unit/test_eg2_candidate_identity.py`, `tests/vip_fvs/unit/test_local_semantic.py`, `tests/vip_fvs/unit/test_representation_admission.py`, `tests/vip_fvs/integration/test_eg2_runtime_persistence.py` | Verify model, processor, full tokenizer inventory, effective config, complete lock/package/interpreter/device identity, relevant code digests and profile pair before constructor invocation. Preserve v1 fingerprints and ordinary-admission rules. |
| C. Receipt-first startup/cache | `src/vip_fvs/trusted_discovery_context.py`; `tests/vip_fvs/unit/test_trusted_discovery_context.py`; `tests/vip_fvs/adversarial/test_real_cli_isolation.py` | Add a separately explicit pilot startup configuration; validate authority, qualification receipt and all identities before loading. Include authority/binding/receipt/profile/index identities and expiry/revocation state in cache identity. Refuse caller-supplied overrides. |
| D. Corpus, query and schema gate | `src/vip_fvs/pilot_authority.py`; the exact existing corpus/query/schema adapter paths discovered and named by the future release; `tests/vip_fvs/unit/test_pilot_authority.py` and named adapter tests | Validate exact source membership and group split; deterministic query crosswalk; immutable ordered judgments and candidate pools; accepted schema IDs/projections/formulas; no ambient discovery or silent fallback. Do not invent an adapter path until the chosen pilot contract identifies the owning module. |
| E. Pilot-only route and receipt | `src/vip_fvs/video_serving.py` only if its current VIDEO_WINDOW seam lacks required scope validation; `src/vip_fvs/cli.py`; a pilot-only receipt module/path to be assigned by the release; `tests/vip_fvs/unit/test_video_serving.py`; `tests/vip_fvs/integration/test_video_serving.py`; `tests/vip_fvs/adversarial/test_real_cli_isolation.py` | Explicit opt-in route reuses shared `search_admitted_video`; restrict fixed queries and exact generations; preserve returned source identity, rank and source-native PTS/timebase; emit pilot-only evidence and forbid ordinary/production promotion. |
| F. Persistence boundary (conditional) | Existing pilot evidence persistence module/path only if present and required by the accepted receipt contract; associated focused tests | Add no persistent index writer by default. If pilot needs a new evidence store, its exact path, retention/deletion behavior, access controls and output schema must be specified and separately released. Never write into or mutate source media. |
| G. Model-free acceptance suite | Only tests already named above, plus `tests/vip_fvs/integration/test_r227_pilot_readiness.py` if the later release assigns it | Prove gates and failure behavior without model loads, media access, network or writes. This task is separate from any actual run. |

No task may edit the R214 shared retrieval design, introduce another model/provider, alter P1.3 history, or change schemas outside the explicitly assigned path set. Future schema compatibility work must preserve every accepted synthetic ID, projection, formula and digest; otherwise stop and return for adjudication.

## Dependency graph

```text
A pilot authority contract ─┐
B exact pre-call identity ───┼─> C receipt-first trusted startup/cache
D corpus/query/pool/schema ─┘                │
                                              v
                                   E pilot-only shared route/receipt
                                              │
                                              v
                                   G model-free acceptance
                                              │
                         external gates and new exact release required
                                              v
                            optional separately authorized real pilot
```

A, B and D may be designed or tested independently only after an Architect freezes their common authority and digest contract. Production writers for the candidate identity, model loader, startup context, and admission contract must remain serialized. E depends on the frozen startup object and schema/corpus contract. A real pilot is not a continuation of G: it is a separate operational attempt with its own immutable release, limits, evidence destination and terminal handling.

## Model-free test requirements

All tests in this implementation plan must use spies/fakes that prove zero model constructor calls and zero media/index access on preflight failures. Focused suites should include:

1. **Authority parsing:** canonical digest match; duplicate/unknown keys, unsupported schema, wrong types, missing required evidence, expired/revoked issuer status and altered digest refuse.
2. **Scope enforcement:** source/query outside manifest, changed ordering, changed pool/judgments, group overlap, exceeded count/resource/retention ceiling and request-supplied widening refuse before loader entry.
3. **Exact pre-call identity:** missing/substituted model inventory, processor, tokenizer inventory, modality config, runtime lock/package set, interpreter/device profile, source digest, v2 profile pair, qualification receipt or expected index identity refuses with zero loads.
4. **Compatibility:** preserve frozen P1.3 profile fingerprints and accepted R223 synthetic schema IDs/projections/formulas; reject v1/v2 cross-pairing and unsupported schema prefixes without silent fallback.
5. **Cache correctness:** identical full trusted identities may reuse a bundle; changed authority, expiry/revocation state, binding, receipt, profile or generation identity cannot reuse one. A stale cache cannot outlive authority expiry.
6. **Single-load composition:** test plumbing proves exactly one physical model object under the authorized explicit path and two distinct profile wrappers. Do not load the actual model in model-free suites.
7. **Route correctness:** query embedding is bound to the VIDEO_WINDOW v2 profile; retrieval requires exact admitted generation; results report observed returned rank/row/source/PTS/timebase rather than expected fixture values; source PTS is integer and timebase rational.
8. **Receipt separation:** pilot evidence contains all authority, corpus, query/pool, runtime/model/profile/index and retention commitments, and cannot satisfy ordinary admission or production readiness checks.
9. **Failure evidence:** denied attempts retain stable reason codes and relevant expected/observed identities without secrets or private media content; `internal_model_consumption` stays `NOT_OBSERVED` absent measurement.

Run the focused existing suites above, then the smallest composed integration suite for the pilot route. Do not run synthetic model qualification again merely to re-assert R223 acceptance. Any later actual-model attempt is separate and governed by a fresh exact release; it is not part of these tests.

## Operational and authority gaps that remain external

Before any real pilot, the Architect/Owner-authorized authority owners must independently close and evidence each applicable R191 condition:

- exact Text→VIDEO_WINDOW route, trusted model/processor/tokenizer and full runtime identity, all bound before invocation;
- deterministic verified query-ID to genuine primary `QUERY`-source crosswalk;
- immutable ordered per-query judgments and candidate-pool commitments bound to the run;
- schema dispatch/prefix compatibility preserving accepted synthetic schema IDs, projections, formulas and digests;
- exact source rights/consent, lineage, group-disjoint corpus/pool and holdout;
- qualified review/adjudication, disclosure and retention policy, resource limits, and a separate operational/run authorization.

The authority mechanism's design is not evidence that a valid authority exists. The software cannot infer consent, reviewer qualification, legal rights, correct ground truth, or permission from a signed-looking file without an independently trusted issuer and evidence chain. Any absent item is `NOT_OBSERVED`/open and blocks a real run. R223 attempt 007 remains synthetic-only evidence and does not close these gaps.

## Acceptance conditions for a future implementation candidate

- Exact scope, base SHA/tree, exclusive ownership and operational ceilings are issued before writes; current dirty/untracked state is preserved.
- Every negative preflight test refuses before model constructor, media read, index write or external call.
- Every positive model-free composition test proves explicit authority, exact v2 pair, matching receipt and exact authorized index identities with one-load factory composition.
- `search_admitted_video` is reused; no parallel retrieval implementation is added; only returned observed hit fields are placed in the pilot receipt.
- Legacy P1.3 fingerprints and historical behavior remain unchanged; R223 synthetic evidence/schema compatibility remains intact.
- Pilot evidence is isolated and cannot be admitted as ordinary/production data; no expiry or revocation can be bypassed by cache reuse.
- Focused tests and repository-required static/workspace checks pass on the exact candidate. These are implementation checks, not formal certification or a real-world quality claim.
- The report states separately: code/test evidence; R223 synthetic evidence referenced without rerunning; real-media quality `NOT_OBSERVED`; each outstanding authority gap; and that no real pilot, production use or Gate promotion occurred.

## Explicit exclusions

- No synthetic requalification or repeat of accepted R223 qualification predicates.
- No new model, provider, backend or model/provider competition.
- No unrelated architecture redesign, product expansion or legacy refactor.
- No real or protected media access, archive enumeration, indexing or retrieval.
- No real pilot until separate exact run authority; no production use or Gate promotion.
- No download, installation, cloud/provider request, canonical-main merge, push or operational activation under this plan.

## Six-cycle plan review

1. **Coverage:** design requirements map to A–G, tests and external authority gates.
2. **Ordering:** authority, identity and data contract precede startup; startup precedes route; model-free acceptance precedes any distinct real run.
3. **Identity integrity:** authority and candidate binding are separate objects; both are pinned and both participate in cache and receipts.
4. **Compatibility:** v1 and accepted synthetic data remain readable; unsupported versions refuse instead of silently migrating or projecting.
5. **Scope control:** shared retrieval is reused; conditional paths are touched only on demonstrated gaps; no new ranking/model architecture.
6. **Authority discipline:** implementation success cannot close corpus, human review or operational authority. The future real run remains separately gated and expressly excluded here.
