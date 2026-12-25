# Gemini Decisions as an optional, durable concept index for VIP

**Date:** 2026-12-12  
**Disposition:** DORMANT_RESEARCH_PROPOSAL — POST-COMPLETION — NOT APPROVED FOR IMPLEMENTATION OR EXECUTION  
**Publication:** standalone documentation-only draft PR; intentionally left open and unmerged for later Owner consideration.  
**Baseline:** canonical main at [8b726fdb38835b808deddf6a654b22575abb3889](https://github.com/Centaurioun/video-intelligence-pipeline/commit/8b726fdb38835b808deddf6a654b22575abb3889).  
**Decision authority:** the Owner requested preservation of this proposal, not a new development goal, model/provider selection, budget, API experiment, corpus disclosure, implementation plan, or Gate promotion.

## 1. Executive summary and Owner intent

Complete the existing approved VIP product first. Do not interrupt completion-first work to implement this idea.

The Owner's proposal is **not** to replace EmbeddingGemma 2 with Gemini Decision 1. It is to enrich the same immutable video archive with a second, complementary, probabilistic concept index, generated once (or incrementally) using predefined questions. Keep both representations locally; combine their signals at retrieval time. A video moment ranked highly by the local embedding search and by a relevant, empirically useful concept classifier may deserve a higher position than a moment supported by only one signal. This is a testable hypothesis, not established accuracy or independent confirmation.

The Owner additionally proposed writing questions using ballet terminology **and explanatory movement definitions**, potentially including French, English and Turkish aliases. This may reduce terminology ambiguity without repeatedly sending the same visual input. Use independently versioned concept identities and question variants, rather than an unmaintainable list of human-readable tags.

The economic rationale is one-time enrichment rather than a recurring cloud call for every search. Free API access makes a restricted, rights-cleared proof of concept attractive. The published paid rate is low enough to justify investigation if useful quality is established and disclosure is lawfully authorized. Neither free nor paid archive processing is approved by this document.

The source of truth for the current product remains the [AI-first MCP retrieval design](../superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md), [completion-first design](../superpowers/specs/2026-12-08-vip-post-integration-completion-design.md), [workspace guidance](../../AGENTS.md), [charter](../project/00_PROJECT_CHARTER.md), and [current handoff](../project/01_CURRENT_STATE_AND_HANDOFF.md). The latest main ref was checked via GitHub at document preparation; dated handoff claims are historical snapshots, not proof of live execution. The existing ~400-hour archive is a target, not a verified eligible corpus or current index coverage. Current completion criteria, protected-source policy, local fallback, real-evaluation blockers, and Gate boundaries remain unchanged. Gate 3 editing/export/QC stays parked.

## 2. Primary-source review (2026-12-12)

The starting point is the official Google for Developers video, [Get started with Gemini Decisions API](https://www.youtube.com/watch?v=E02Hngge0zI), published 2026-12-11. Its full transcript was available to the reviewing ChatGPT session. This is a tutorial, not the initial announcement: the official Google announcement is dated 2026-11-11 [R1].

| Approximate tutorial location | Relevance to VIP |
| --- | --- |
| [0:18](https://www.youtube.com/watch?v=E02Hngge0zI&t=18s) | One multimodal input evaluated against multiple bounded questions. |
| [0:54](https://www.youtube.com/watch?v=E02Hngge0zI&t=54s) | Input-only token pricing and a no-charge prototype tier. |
| [1:26](https://www.youtube.com/watch?v=E02Hngge0zI&t=86s) | Binary, categorical and rubric questions with structured probability/confidence responses. |
| [2:34](https://www.youtube.com/watch?v=E02Hngge0zI&t=154s) | Multiple visual quality checks on one image. |
| [3:22](https://www.youtube.com/watch?v=E02Hngge0zI&t=202s) | Repeated short audio clips evaluated against several acoustic concepts. This inspires segment-level video indexing; it does not demonstrate ballet classification. |
| [4:44](https://www.youtube.com/watch?v=E02Hngge0zI&t=284s) | Candidate-set classification on drawing snapshots. |
| [5:45](https://www.youtube.com/watch?v=E02Hngge0zI&t=345s) | Document/PDF classification example; the relevant principle is reusable multi-question evaluation across media. |
| [6:17](https://www.youtube.com/watch?v=E02Hngge0zI&t=377s) | Prototype access through AI Studio credentials, client SDKs or REST. |

### 2.1 API capability and limitations

Google's current public Decisions API guide, model card, pricing and limits [R2–R5] support the following documentation-level facts (not a VIP runtime test).

| Item | Published capability |
| --- | --- |
| Model / interface | gemini-decision-1; Gemini Developer API v1beta; Decisions endpoint, not ordinary text generation. |
| Shared content | Text, image, video, audio and PDF inputs; up to 262,144 tokens across content **and questions**. |
| Questions | Up to 1,000 independent questions per request. |
| Binary | noul: yes probability from 0.01 to 0.99 plus confidence. |
| Categorical | choice: 2–255 mutually exclusive alternatives, selected option, probabilities, confidence. |
| Ordered rubric | score: 2–255 ordered levels starting at index zero, expected score, per-level probabilities, legend, confidence. |
| Video transport | Files API reference, eligible HTTPS URL, or inline base64 bytes; guide lists inline request ceiling 100 MB, subject to all other limits. |
| Video resolution | low, medium, high; ultra_high is image-only. |
| SDK | Guide currently specifies Google Gen AI SDK 3.2 or later; verify exact compatible version before any approved experiment. |
| Unsupported | Direct YouTube URL, gs:// URI, Batch API, context caching, Flex/Priority inference. No embedding output or free-form generated captions. |
| Billing | Shared content counted once **per request**; each question adds instruction, criteria and formatting tokens. Reusing a file reference or repeating a request does not imply free repeated inference. |
| Usage reporting | Structured input/output token usage with modality detail as documented; retain actual reported usage when authorized. |

Questions are evaluated independently: their keys are not semantic instructions and they cannot depend on preceding answers. Every question needs a complete instruction; combine outcomes locally. The 1,000-question ceiling is not a recommended default. Large banks consume context and quota, and a broad video input does not automatically return per-frame or per-event localization. The provider's latency claims (150–250 ms end-to-end median in its reported benchmark, near-flat from 1 to 100 questions within tested contexts) are not a throughput guarantee for arbitrary video length, uploads, 1,000 questions, or 400 hours of archive work.

Confidence is **not** equivalent to probability of presence: for noul the documented confidence is max(p_yes, 1-p_yes). A result p_yes=0.03, confidence=0.97 means strong model support for absence, not high relevance. Retain both fields; never rank positive retrieval by confidence alone. For choice and score preserve the complete distribution and rubric definitions; an expected rubric score is not itself a probability of correctness. Google recommends task-specific thresholds from labeled examples. Provider calibration claims must not be extrapolated to specialist ballet movements without independent evidence.

## 3. Proposed complementary representations

| Signal | Role | What it does not establish |
| --- | --- | --- |
| EmbeddingGemma 2 (existing preferred local research/reuse candidate) | Open-vocabulary text-to-video/visual similarity via vector representations; independent local retrieval remains primary. | No automatic named movement truth or calibrated event probability. |
| Gemini Decision 1 (proposed optional provider) | Fixed-bank, question-conditioned concept estimates; inspectable local filters and ranking features. | No open-ended vector index; unasked concepts are not known negatives. |
| MediaPipe (existing preferred pose research/reuse candidate) | Pose landmarks and potentially discriminative temporal geometry. | Pose tracking coverage alone is not a valid movement classifier. |
| FFmpeg/FFprobe and existing source catalog | Immutable source lineage, actual stream/timing identity, deterministic window/frame attribution and preview. | Measured location does not prove semantic meaning. |

These are distinct signals, not interchangeable model outputs. The preferred local models remain candidates under the approved design, not newly certified deployment dependencies. Do not conflate the local EmbeddingGemma 2 candidate with the separately named cloud Gemini Embedding 2 API.

```mermaid
flowchart TD
    A[Immutable source catalog] --> B[Shared source identity and native temporal windows]
    B --> C[Existing local vector representation]
    B --> D[Optional authorized Decisions enrichment]
    B --> E[Optional existing pose evidence]
    C --> F[Local semantic retrieval]
    D --> G[Versioned local concept index]
    E --> H[Pose evidence where qualified]
    F --> I[Candidate union and query-aware fusion]
    G --> I
    H --> I
    I --> J[Source-attributed discovery results]
    J --> K[Desktop and MCP inspection and playback]
```

The diagram describes a possible future extension, not an approved architecture change. Existing indexes must remain independently usable. No provider credential, network call or new classification store is a mandatory prerequisite of current product startup, search, MCP, or completion.

### 3.1 Candidate use cases and alternatives

| Alternative | Benefits | Limitations / reconsideration trigger |
| --- | --- | --- |
| A. Existing approved local approach only | No new disclosure or vendor dependency; open vocabulary. | Retain as default and control. Reconsider optional enhancement only on evidence of a meaningful quality gap. |
| B. One-time/incremental concept index | Offline search of existing labels, richer filtering, candidate discovery across common terms, transparent provenance. | Fixed vocabulary; may require broad indexing; only adopt if judged usefulness justifies cost and privacy. |
| C. Local retrieval plus candidate-only Decisions reranking | Minimal candidate uploads and dynamic questions; may be economical for rare queries. | Network and separate disclosure per authorized job; cannot recover relevant moments omitted by first-stage retrieval. Compare independently with B. |
| D. Selective coarse-to-fine enrichment | Lower token demand; refine uncertain/short action windows selectively. | Coarse filter can hide brief positives. Preserve control samples and candidate union. |
| E. Replace EmbeddingGemma 2 or make cloud mandatory | Simple single-provider architecture superficially. | Rejected for this proposal: loses open vocabulary, local independence, custody and existing investment. Only an explicitly new Owner decision could reopen. |
| F. Free-text caption/tag generation or another provider | Possible broader descriptions or alternatives. | Different capability, cost and error behavior; not necessary to test this hypothesis. Deferred; reconsider only if B–D fail or a clear comparative gap emerges. |
| G. Train/distill a local model from provider decisions | Hypothetically reduces repeated remote calls. | Not proposed: contractual restrictions on competing model development and extraction, label error, custody and training scope. No training authority; legal review necessary before any reconsideration. |

Optional intelligent model routing is a secondary future use, not a reason to expand the current product. No new vector service, database engine, cloud object store, queue framework, or separate application is preselected.

## 4. Source identity, temporal linkage and persistence

Filenames in the embedding and concept layers may happen to match, but must not be canonical join keys. Bind each observation to the existing repository source occurrence/revision/content identity, stream identity, native timebase and integer PTS interval. A user-visible name is only metadata. A changed file can invalidate its derived observations even if its name is unchanged; duplicates, renames and aliases must follow existing lineage rules rather than auto-delete, merge or skip.

Prefer aligned windows for a first controlled experiment, using the current design's candidate scales of CONTEXT ~10 s, ACTION ~5 s and selective FINE ~1 s. Actual sampling density, token budget, stride and window length are independent parameters, not certified settings. Compare alternatives such as 30-second context, overlapping 5–10-second action and selective 1-second refinement if useful. For different scales join only by common source revision/stream and exact interval overlap, and retain original support intervals. Never copy a positive 10-second decision to every frame or every finer window as observed truth.

Illustrative timeline (seconds for human display only):

| Representation | Native-source support |
| --- | --- |
| Embedding E1 / E2 | [45,50) / [50,55) |
| Decisions D1 | [45,55) |
| Pose samples | Individually measured frame PTS in the relevant region |
| Joint candidate | Source revision plus [45,55) with links to constituent supports |

Example: D1 has a high pirouette probability, E1 strongly matches the query, and E2 weakly matches. It is reasonable to prioritize inspecting E1, but it is not evidence that the pirouette starts at 45 s or occurs only in E1. Source-native reinspection must establish any stronger semantic or timing assertion. VFR media never use seconds × nominal FPS to infer frame identity.

The following **fictional logical record** illustrates information to preserve; it is not an approved schema, actual archive path, source hash, data row or API response:

```json
{
  "source_revision_id": "synthetic-source-rev-001",
  "stream_index": 0,
  "timebase": {"num": 1, "den": 90000},
  "start_pts_inclusive": 4050000,
  "end_pts_exclusive": 4950000,
  "window_profile": "context-10s-example",
  "frame_manifest_ref": "synthetic-frame-evidence",
  "input_artifact_digest": "synthetic-digest-placeholder",
  "model_id": "gemini-decision-1",
  "api_version": "v1beta",
  "taxonomy_version": "example-v0",
  "question_set_digest": "synthetic-question-digest",
  "question_id": "ballet.movement.pirouette",
  "question_revision": "definition-and-criteria-v1",
  "input_resolution": "high",
  "answer_type": "noul",
  "p_yes": 0.84,
  "confidence": 0.84,
  "availability": "AVAILABLE",
  "semantic_status": "UNVERIFIED_PROVIDER_ESTIMATE"
}
```

Preserve the request/attempt identity, exact question wording and criteria, aliases, taxonomy/version, media preparation and resolution, native sample manifest, SDK/API/model identifiers (including provider revision if actually exposed; otherwise NOT_OBSERVED), policy/rights grant, usage, errors, review status, timestamps, raw typed outcomes and normalized derived views. Provider media handles are temporary transport details, not canonical IDs. Where lawful, keep bounded local receipts; do not put raw private media, credentials, signed URLs, participant data, hashes of protected media, or per-source results in the public/shared Git repository.

Suggested incremental key comprises source revision + window/native support + media-preparation fingerprint + model/API identity + question definition/version. Cache results locally after successful validation; resume from durable receipts and use atomic upserts, schema/version checks and idempotent local writes. A local retry-safe key cannot guarantee exactly-once provider billing after a timeout. Track attempted spend, ambiguous outcomes and accepted coverage separately. New file/revision, changed question or changed model profile triggers targeted refresh only where required and authorized. Do not overwrite historical evidence or mix incompatible vintages silently. Failed, not asked, low-confidence, unavailable and stale states differ from observed negative estimates. Enrichment should be independently disableable without changing baseline result behavior.

Retain existing evidence classes MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED and EDITORIAL_INFERENCE. NOT_OBSERVED remains an availability marker. A provider score is a provisional model-derived signal, not an expert observation or MEASURED semantic truth; deterministic measured PTS and metered usage attach only to the assertions actually measured. Do not introduce a new canonical evidence class through this proposal.

## 5. Multilingual performing-arts concept bank

A research concept catalog should have stable IDs, domain and applicability, French/English/Turkish aliases, precise visual/kinematic definitions, near-negative examples, scope/visibility requirements, question versions, allowed answer type, evaluation status and provenance. A single question may include a technical term and its explanation or aliases. Prefer one canonical concept rather than three redundant language tags; evaluate whether multilingual wording helps instead of assuming it does. Store aliases for local query expansion regardless of provider prompt language.

Illustrative starter families, **not an approved or exhaustive taxonomy**:

| Family | Example concepts |
| --- | --- |
| Dance style | classical ballet, contemporary, modern, jazz, folk, mixed/other |
| Ballet movement | plié, relevé, tendu, développé, arabesque, attitude, pirouette, grand jeté, cabriole, fouetté |
| Motion primitives | rotation, leap, landing, extension, balance, lift, floorwork, transition |
| Group/choreography | solo, duet/pas de deux, ensemble, synchronization, formation, partnering |
| Space/objects | mirror, barre, studio, theater stage, backstage, outdoor, instruments |
| Activity | class, rehearsal, performance, warmup, preparation, social interaction, waiting |
| Camera/visibility | full body, partial body, occlusion, wide shot, close-up, fixed camera, pan, tracking |
| Technical quality | blur, exposure, contrast, motion visibility, audio availability |
| Audio | music, speech, applause, silence, mixed audio, unavailable |
| Non-dance retrieval | conversations, audience, musicians, stage preparations, transitions |

Prefer visibly verifiable attributes and avoid identity recognition, personal/sensitive inferences, individual scoring of children or other unneeded profiling. Use non-mutually-exclusive noul checks for attributes/movements that can co-occur. Use choice only when a defined dominant state or other exclusive outcome is meaningful. Include other/unclear/mixed choices where appropriate and an independent visibility/applicability check rather than forcing a false positive. Do not confuse the concept's absence with inability to observe it.

### 5.1 Owner's proposed terminology experiment

Canonical concept: ballet.movement.pirouette.

- French: pirouette; English: pirouette / turn on one supporting leg; Turkish aliases: piruet / tek ayak üzerinde dönüş.
- A — term-only: “Is a dancer performing a ballet pirouette?”
- B — definition: “Does at least one dancer rotate around the body's vertical axis on one supporting leg in a recognizable ballet pirouette during the supplied interval?”
- C — explicit differentiation: use B plus true criteria (rotation supported by one leg with visible evidence of the ballet movement) and false criteria (ordinary walking turns or stepping around on both feet; unrelated movement).
- D — multilingual: use the same definition with French/English/Turkish aliases; change no other condition.
- Evaluate one-leg turns and technical subtypes with a ballet-domain reviewer. Do not assume all one-leg rotations are classical pirouettes or require a specific free-leg shape for every subtype. Independently code insufficient visibility/uncertain cases.

Other example questions (candidate definitions require expert review, not authoritative dance pedagogy):

| Concept ID | French / English / Turkish aliases | Candidate instruction |
| --- | --- | --- |
| ballet.position.arabesque | arabesque / arabesque / arabesk | Is there a recognizable ballet position supported on one leg with the other leg extended behind, rather than an unrelated leg lift? |
| ballet.movement.developpe | développé / développé / developpe (bacağı açma) | Does the working leg unfold from a bent, raised position toward a controlled extension, rather than simply being held extended? |
| ballet.position.attitude | attitude / attitude / attitude (bükülü diz pozisyonu) | Is there a recognizable ballet attitude with a raised, bent working leg while supported on the other leg? |
| ballet.movement.grand_jete | grand jeté / grand jeté / büyük sıçrama | Is a recognizable large traveling ballet leap visible, with a transfer of support and split-like leg extension in flight? |
| ballet.movement.plie | plié / knee bend / pliye | Is there a controlled ballet knee bend while the feet remain in a recognizable supporting position? |
| scene.object.barre | barre / ballet barre / bale barı | Is a horizontal ballet practice barre visibly present? |
| scene.object.mirror | miroir / mirror / ayna | Is a mirror or mirrored wall visibly present, rather than a window or reflective stage effect? |
| activity.barre_practice | travail à la barre / barre practice / bar çalışması | Does at least one participant visibly use a barre during ballet practice? |
| activity.group_rehearsal | répétition de groupe / group rehearsal / grup provası | Are multiple participants visibly rehearsing dance together? Do not infer student status or personal identity. |
| framing.full_body | corps entier / full-body view / tam vücut görünümü | Is the relevant dancer's whole body visibly in frame during the target movement? |

A pose or static image may support a posture concept; a movement normally needs evidence of change over time. Discriminate arabesque/attitude/developpé, pirouette/ordinary turn, grand jeté/other jumps, and movement versus static imitation. Include hard negatives, occlusion, multiple dancers, mirror duplicates, difficult angles and brief events. A positive answer about any dancer in a segment must not be attached to a particular dancer or a simultaneous event unless supported.

### 5.2 Illustrative request and response

The JSON below follows the documented Decisions request structure [R2, R6], using a deliberately non-resolving placeholder URI. **Do not execute it.** No credentials, provider calls or actual media were used to produce this example. Identifiers are short wire keys; map them to local canonical concept IDs. The media bytes appear only once in a request.

```json
{
  "model": "gemini-decision-1",
  "input": [
    {"type": "video", "uri": "https://example.invalid/fictional-clip.mp4", "mime_type": "video/mp4", "resolution": "high"}
  ],
  "questions": {
    "has_barre": {
      "type": "noul",
      "instructions": "Is a ballet practice barre visibly present?"
    },
    "has_mirror": {
      "type": "noul",
      "instructions": "Is a mirror or mirrored wall visibly present?"
    },
    "barre_practice": {
      "type": "noul",
      "instructions": "Is someone visibly using a barre during ballet practice?"
    },
    "pirouette": {
      "type": "noul",
      "instructions": "Does at least one dancer perform a recognizable ballet pirouette in the supplied interval, rotating around the vertical axis on one supporting leg?",
      "criteria": {
        "true_description": "Visible ballet rotation on one supporting leg.",
        "false_description": "Ordinary walking turn, stepping on both feet, or no visible pirouette."
      }
    },
    "movement_observable": {
      "type": "noul",
      "instructions": "Is there sufficient visual and temporal evidence to distinguish the relevant dance movement?"
    },
    "main_setting": {
      "type": "choice",
      "instructions": "Which setting best describes the supplied clip?",
      "criteria": {
        "studio": "Dance practice studio.",
        "stage": "Performance stage.",
        "backstage": "Backstage area.",
        "other": "Other, mixed or indeterminate setting."
      }
    },
    "body_visibility": {
      "type": "score",
      "instructions": "Rate how clearly the relevant dancer's whole body can be inspected.",
      "criteria": [
        "Not visible or impossible to inspect.",
        "Major body parts hidden or cropped.",
        "Most body parts visible, occasional occlusion.",
        "Entire body clearly visible."
      ]
    }
  }
}
```

Fictional response excerpt, for explanation only (no claim of exact actual usage):

```json
{
  "answers": {
    "has_barre": {"type": "noul", "noul": 0.97, "confidence": 0.97},
    "has_mirror": {"type": "noul", "noul": 0.99, "confidence": 0.99},
    "barre_practice": {"type": "noul", "noul": 0.95, "confidence": 0.95},
    "pirouette": {"type": "noul", "noul": 0.12, "confidence": 0.88},
    "movement_observable": {"type": "noul", "noul": 0.94, "confidence": 0.94},
    "main_setting": {
      "type": "choice", "choice": "studio",
      "probabilities": {"studio": 0.96, "stage": 0.01, "backstage": 0.01, "other": 0.02},
      "confidence": 0.96
    },
    "body_visibility": {
      "type": "score", "score": 2.90,
      "probabilities": {"0": 0.01, "1": 0.01, "2": 0.05, "3": 0.93},
      "confidence": 0.93
    }
  }
}
```

The pirouette estimate is low despite high confidence; the query for mirrored barre practice can still retrieve this segment. The provider rubric legend and full usage fields are omitted from this abbreviated example, not from the proposed durable record.

## 6. Search, candidate union, and fusion

### 6.1 Example query workflow

Natural-language query: “Find students/dancers rehearsing at a ballet barre in front of a mirror, with their full bodies visible.” Turkish equivalent: “Ayna karşısında bale barında prova yapan, tam vücutları görünen dansçıları getir.”

1. Preserve the user's original query; expand descriptive terms/aliases locally or via an already authorized query-assistance route.
2. Existing vector retrieval computes text-to-video/window similarity in the qualified embedding space.
3. Map supported query constraints to canonical concepts: mirror, barre, barre practice, full-body visibility, optionally class/rehearsal. Leave unrecognized aspects to embedding retrieval; do not invent missing concept values or infer participants' identity/age.
4. Independently obtain relevant concept-index candidates, with applicability, coverage, positive/negative intent and provenance. For a required conjunction, marginal probabilities in a shared 10-second interval do not prove simultaneous co-occurrence. Compare same-subwindow evidence or explicitly label that relation uncertain.
5. Form candidate union (and retain embedding-only hits), align source/window supports, de-duplicate display groups without destroying lineage, combine eligible signals, and retain source-attributed inspection/playback.
6. Explain contributing signals and missingness. Search remains local after authorized one-time enrichment, provided retention/use rights allow it. New or uncatalogued concepts may require a future authorized request, otherwise use existing local retrieval.

A second query, “Find arabesque in a full-body stage shot with stable camera,” maps to position, setting, framing and camera-motion concepts, not a single forced label. A third query, “Two dancers approach each other with arms overhead while the background dancers remain still,” is compositional/open vocabulary. Preserve the full embedding query; partial tags alone do not establish actor relationships, simultaneity or the whole event. Any live query-specific cloud reranking is a separate opt-in research path, not automatic fallback.

### 6.2 Worked synthetic ranking example

Previous conversation example: 10 fictional video windows. The E and D numbers below are **invented, already comparable transformed relevance scales**, not raw cosine similarity, p_yes, empirical results or accuracy estimates. D represents a hypothetical composed concept relevance for the whole query.

| Window | E | D | 50/50 illustrative fusion | Fused rank |
| --- | ---: | ---: | ---: | ---: |
| Video A | 94 | 96 | 95.0 | 1 |
| Video D | 87 | 89 | 88.0 | 2= |
| Video G | 92 | 84 | 88.0 | 2= |
| Video C | 78 | 93 | 85.5 | 4 |
| Video F | 52 | 91 | 71.5 | 5 |
| Video H | 71 | 70 | 70.5 | 6 |
| Video B | 97 | 41 | 69.0 | 7 |
| Video I | 83 | 35 | 59.0 | 8 |
| Video J | 56 | 49 | 52.5 | 9 |
| Video E | 65 | 25 | 45.0 | 10 |

The baseline embedding leader B drops below A because the two signals disagree. F is a potential useful moment rescued by the concept channel. This is exactly why a strict intersection of two top-K sets may sacrifice recall. Preserve a reasonable candidate union and surface disagreement, rather than assuming high-high is always correct or low-low always wrong. Select tie-breaking deterministically, e.g. a stable window key after equal rank; test rather than favor a hidden provider.

### 6.3 Comparison of fusion strategies

| Method | Candidate rule | Failure mode / mitigation |
| --- | --- | --- |
| Candidate union | Union independently retrieved top lists. | Duplicate/overlapping windows and unequal depth; compare common budgets and canonical grouping. |
| RRF | RRF(x) = sum over available ranked lists of 1/(k + rank_i(x)). Use k=60 as literature baseline [R9], not an approved tuning. | Does not use probability magnitudes; absent ranks are no contribution, not negative evidence. Control truncation and coverage. |
| Calibrated/normalized score fusion | F(x,q)=w_E E'(x,q)+w_D D'(x,q) with eligible scores and weights. | Raw cosine is not a probability. Fit transformations/weights only on development labels; define missingness and per-query comparability. |
| Consensus boost | Bounded bonus for support from both independent retrieval channels, optionally plus qualified pose features. | Errors may be correlated. Agreement is not proof, and repeated alias variants are not independent votes. |
| Query-adaptive fusion | Increase concept weight only for supported, validated query facets; use local-only route for unknown concepts. | Query mapper errors and uneven coverage; freeze rule, compare held-out results and expose fallbacks. |
| Candidate-only reranking | Rescore a bounded local top list with cached concepts (or separately approved fresh decisions). | Cannot rescue candidates excluded from the initial list; compare to union. |
| Hard filter | For explicit constraints only when reliability and coverage justify it, with an accessible baseline search. | False negatives and missing labels hide relevant results. Default not to hard-filter on unqualified model estimates. |

Do not multiply probabilities as if model outputs/concepts were independent; for a conjunction, conservative composition (e.g., minimum as a ranking feature), a separately validated learned rule or a dedicated joint question are hypotheses, not calibrated joint probabilities. A decision about all dancers in the same broad clip is not a relation-specific observation. Retain disagreement and review uncertain cases. Qualify pose-only signals separately rather than treating every pose detection as classification.

## 7. Cost and throughput: transparent scenarios, not a quote

Published standard price [R4]: free input/output in the no-charge tier; paid USD 0.10 per 1,000,000 input tokens, no output-token charge. No Batch discount or server-side context cache for this model. Recheck prices, availability, regional eligibility, account billing, current rates and terms before an experiment.

Published rate table [R5] checked again on 2026-12-12:

| Tier | Requests/minute | Input tokens/minute | Requests/day |
| --- | ---: | ---: | ---: |
| Free | 200 | 50,000 | 10,000 |
| Tier 1 | 1,500 | 1,000,000 | 50,000 |
| Tier 2 | 5,000 | 4,000,000 | Unlimited |
| Tier 3 | 15,000 | 10,000,000 | Unlimited |

This corrects the earlier conversation's Tier 1 figures of 4,500 RPM / 3M TPM / 150k RPD, which do not match the currently retrieved official Decisions-specific table. Free figures match. These are published ceilings, not entitlement measurements. Quotas are project-scoped; daily quota resets at midnight Pacific Time. Spend throttles, active billing status and other limits may also apply. No quota circumvention.

### 7.1 Assumptions and formulas

The general Gemini static video guide [R7] provides rough video densities of ~100 tokens/second (low) and ~300 tokens/second (high), including ordinary video processing overhead/audio in that estimate. **These are proxies, not a measured Decision 1 tokenizer or guaranteed video density.** Higher sampling density, media transformations, ordered images, duration, modalities and question formatting can change usage.

Let H=400 hours, T=3,600H seconds, W=window seconds, o=overlap fraction, S=W(1-o). For a single contiguous, idealized duration with a final covered window, N=max(1, ceil((T-W)/S)+1) when T>0. Actual N must be summed per eligible source and policy; source boundaries/tails, variable durations and duplicates change it. Let r=estimated video tokens/s, Q=questions per request, t=estimated tokens per question, b=other per-request overhead. Approximate tokens = N × (W × r + Q × t + b). Paid USD = input_tokens × 0.10/1,000,000. Actual billed usage supersedes the approximation. In these scenarios b=0, full-length last windows and no retries; use measured values and headroom later.

| Duration | Video only, 100 t/s | Video only, 300 t/s |
| --- | ---: | ---: |
| 1 minute | $0.0006 | $0.0018 |
| 1 hour | $0.036 | $0.108 |
| 10 hours | $0.36 | $1.08 |
| 100 hours | $3.60 | $10.80 |
| 400 hours | $14.40 | $43.20 |
| 1,000 hours | $36.00 | $108.00 |

Assume Q=50 and t=30 tokens unless otherwise stated. A real descriptive rubric with criteria may take substantially more than 30 tokens.

| Window / stride assumption | Requests | Questions evaluated | Low / high estimated input tokens (millions) | Low / high paid USD |
| --- | ---: | ---: | ---: | ---: |
| 30 s, no overlap | 48,000 | 2,400,000 | 216 / 504 | $21.60 / $50.40 |
| 30 s, 50% overlap | 95,999 | 4,799,950 | 431.996 / 1007.990 | $43.20 / $100.80 |
| 10 s, no overlap | 144,000 | 7,200,000 | 360 / 648 | $36.00 / $64.80 |
| 5 s, no overlap | 288,000 | 14,400,000 | 576 / 864 | $57.60 / $86.40 |
| 30 s, 100 questions, no overlap | 48,000 | 4,800,000 | 288 / 576 | $28.80 / $57.60 |
| 30 s, 1,000 questions, no overlap | 48,000 | 48,000,000 | 1584 / 1872 | $158.40 / $187.20 |
| 30 s, 50 questions × 100 t, no overlap | 48,000 | 2,400,000 | 384 / 672 | $38.40 / $67.20 |

The cost of illustrative full 10-second CONTEXT + full 5-second ACTION passes at 50 questions × 30 tokens is $93.60 low or $151.20 high, before overlap or selective FINE work. Do not choose all scales just because the per-token price is small. A large archive, rich descriptions, multiple question variants, repeated passes, retry costs, and denser visual sampling can materially increase the budget. Estimate preparation CPU, upload bandwidth/transfer, storage and human review separately; taxes and applicable external service costs are excluded.

### 7.2 Rate-limited feasibility

At 50,000 TPM the free tier has a theoretical 72M input tokens per 24 hours at continuous full utilization. For 30-second segments and 50 questions:
- 216M low tokens / 72M = 3.0 token-quota day equivalents; 48,000/10,000 = 4.8 daily-request quota allocations. Request quota dominates.
- 504M high tokens / 72M = 7.0 token-quota day equivalents; request quota still 4.8 allocations. Token quota dominates.
- Paid Tier 1: 216M / 1M = 216 minutes of token-quota capacity (low), or 504 minutes (high). 48,000 requests fit within one published 50,000-request daily allocation, but RPM, spend cap and actual per-project rate still apply.
- With 10-second segments, 144,000 requests alone consume 14.4 free or 2.88 Tier 1 daily allocations. At 5 seconds, 288,000 requests consume 28.8 free or 5.76 Tier 1 daily allocations.

These are idealized quota workloads, **not elapsed times, throughput promises, spend authorization or calendar estimates**. Actual execution can be much slower because of file upload/readiness, local media preparation, request scheduling, API latency and service availability, retries, rate-window semantics, daily resets and other shared project usage. Respect both RPM and TPM plus daily and spend limits. Report token density and wall time from an approved small pilot; forecast archive processing from measured distributions rather than advertised median latency.

One-time local storage is also nonzero: 10-second windows × 50 concepts = 7.2 million binary outcomes. Two 32-bit floats per outcome would take 57.6 MB decimal as a lower-bound numeric payload, **excluding** IDs, provenance, indexes, JSON, rubric/choice distributions, receipts and storage overhead. Actual storage/runtime must be measured. Do not build new scale infrastructure before evidence justifies it.

## 8. Privacy, rights and authority: cost is not the principal gate

The [Additional Terms of Service, effective 2026-03-23][R8] and published pricing distinguish unpaid and paid data handling. Outside applicable exceptions, unpaid content and responses may be used to improve Google products, including human review; Google prohibits sending personal, confidential or sensitive information to unpaid services. Under the paid-service data handling terms, inputs and responses are not used for product improvement, but safety/legal logging and international transient storage may occur. The terms distinguish active Cloud Billing for API access, AI Studio account conditions, and regional exceptions (EEA, Switzerland and UK). Do not generalize a regional or paid-account exception to the Owner's project without checking the actual account/region and applicable terms.

No assumption that publicly viewable material is licensed for bulk third-party processing. A performing-arts archive can include identifiable people, children, teachers, copyrighted performances/music, backstage and private rehearsals. Paid processing reduces one risk; it does not create copyright licenses, performer permissions, data-transfer rights, lawful basis, consent or retention compliance. Establish authorization and review the applicable privacy/contract obligations (including Turkish KVKK and any cross-border transfer requirements if applicable) before any disclosure. Verify Google terms, data-processing addendum, region, file upload lifecycle/deletion, retention policy, permitted output storage and downstream use. Do not treat deletion of a Files API object as proof of zero retention or erasure of safety logs. A 400-hour local archive is not an approved upload corpus.

Recommended future distinction:
- Free prototype: only synthetic or explicitly rights-cleared, non-personal, non-confidential test media and eligible account conditions.
- Paid diagnostic: only on separately approved corpus, modality, provider, endpoint, account, budget, purpose, retention and egress envelope, after legal/rights/custody review. Restrict disclosure to minimally necessary derived windows; audio omitted where not relevant if authorized and technically verified.
- Production/whole-archive processing: separate decision after measured benefit and valid rights; no automatic transition from a pilot.

Secrets are held through approved local credential mechanisms; no keys, signed URLs, source paths, private frames, personal identifiers or raw responses in commits, logs visible beyond authorized scope, or MCP output to unapproved agents. Local access/MCP does not imply remote processing is local. External calls default disabled, no implicit provider fallback. No new provider request, model acquisition, source access, production operation, export, Gate change or spending is granted here.

## 9. Temporal and domain risks

Google's **general** static video understanding documentation [R7] describes default one-frame-per-second sampling and custom FPS for supported Interactions models. The Decisions guide [R2] explicitly describes media resolution but does not establish a Decision 1-specific FPS/processing override or effective sampling behavior. Treat effective frame selection, audio processing, supported duration, media limits for this workload, token counting and native correspondence as NOT_OBSERVED until qualified. Do not transplant general Gemini 4 processing options to the Decisions API without confirmation.

A rapid leap, foot position, turn or landing may occur between provider samples. Higher resolution does not necessarily increase temporal resolution. Possible comparisons, subject to authorization:
- Direct short video clips with independently measured native support.
- Ordered locally extracted frames with explicit PTS/order metadata; test whether motion information is actually retained.
- Contact sheets for static scene/context attributes, not presumed reliable for movement.
- Optional locally derived pose/temporal features; evaluate occlusion, mirror reflections, tracking continuity and multiple subjects.
- Coarse-to-fine selective windows with deliberate audit of missed short events and boundary cases.

Inspect original source playback and deterministic PTS evidence; no generated or provider-inferred time is a frame-accurate boundary. Motion before/after a clip, attribution to one of multiple dancers, occlusion and visual similarity may confound movement detection. Neither confidence nor agreement between two AI models certifies a movement. Avoid using provider labels as human gold or using high agreement as an excuse to omit random quality audit.

## 10. Future evaluation concept (NOT an executable plan)

Research question: **Does a rights-cleared, locally persisted Decisions concept index improve useful-moment retrieval compared with the same qualified EmbeddingGemma 2-based local retrieval, at acceptable cost, privacy and maintenance burden?**

Primary comparison must isolate the extra signal, rather than confound model changes with new window settings or a different corpus. Preserve the current real-evaluation authority, metrics, query/pool/judgment requirements and pending blockers. This PR neither relaxes domain guards nor creates a parallel evaluation framework.

| Arm | Representation / retrieval role |
| --- | --- |
| A | Existing transparent metadata baseline. |
| B | Qualified local EmbeddingGemma 2 baseline. |
| C | Same B + qualified pose features, if available. |
| D | Decisions-only cached concept retrieval, supported queries only; report unsupported query coverage. |
| E | Same B + cached Decisions, candidate union/fusion. **Primary incremental comparison E vs B.** |
| F | Same C + cached Decisions, if C qualified; compare F vs C to isolate incremental contribution. |
| Optional controlled ablation | Candidate-only reranking vs union; term-only vs explained vs multilingual prompt; window/resolution variants. Do not activate every variant by default. |

Proportionate sequential evidence:
1. After the existing approved product completion boundary and explicit Owner reconsideration, refresh API availability, terms, price, quotas, repository state and applicable policy. Verify a concrete unresolved retrieval-quality question and a valid existing evaluator route.
2. Separately approved non-personal synthetic or rights-cleared smoke materials: validate actual request/answer schema, modality support, usage reporting, error/missingness states and media handling. No private archive or broad provider grant.
3. If useful and lawful, an independently approved bounded diagnostic with frozen query intents, representative positive/hard-negative examples, lineage/group-disjoint development and held-out evaluation partitions, expert adjudication and comparable window/candidate budgets. Corpus size, budget, thresholds, model revision and run authority remain to be specified; no automatic production.
4. Advance only if E improves B on the predeclared useful-retrieval criterion with acceptable regression, coverage, cost and privacy. Otherwise park, narrow to proven concept families, or reject. A pilot success does not promote Gate 1 or authorize archive-scale runs.

Evaluation dimensions:
- Retrieval: Precision@K, first relevant hit/rank, nDCG@K if graded judgments support it, per-query success and temporal relevance; Recall@K only when complete eligible-gallery denominator/coverage is independently established with non-UNKNOWN judgments. Otherwise NOT_OBSERVED, not a guessed value. Report candidate union gain, agreement/disagreement, duplicates and unsupported query coverage.
- Classification: concept-specific precision/recall/F1, confusion matrices and applicability/abstention rates with uncertainty intervals; multi-label evaluation for co-occurring concepts; Brier/reliability/calibration assessment for valid labeled binary examples. Compare term-only/definition/contrast/alias variants on held-out cases.
- Human review: qualified ballet reviewer(s) with an independent judgment protocol, blinded model identity where feasible, frozen judgments or auditable adjudication, and representative consensus as well as disagreement inspection. No model-to-model consensus as gold.
- Runtime/economics: actual billed input tokens by modality, request count, file sizes, upload and service latency, retries, unavailable/partial records, local storage, incremental refresh burden, source-identity mapping, offline behavior with provider disabled. Avoid unbounded worker launches.
- Safety: authorized disclosure only, no hidden network fallback, retention audit, credential isolation, hard budget/volume caps and abort paths. If authority or source integrity cannot be established, stop and record BLOCKED.

Include static scenes, class/rehearsal and non-dance examples, mixed/rare vocabulary, near-negative ballet actions, short fast events, full-body versus partial crop, lighting variations, occlusion, multiple dancers and mirrors. Same source or near-duplicate lineage may not cross development/held-out partitions. Do not tune fusion, thresholds, questions or target labels on held-out judgments. Analyze uncertainty at an appropriate source/query unit rather than treating highly overlapping windows as independent observations.

A valid result might support only common setting/objects (studio, barre, mirror) rather than exact ballet actions. Partial useful capability is a legitimate outcome; do not force a single model winner or claim an archive-wide benefit from a tiny favorable sample.

## 11. Reconsideration checklist and decision ledger

This is an intentionally parked research candidate. Current product completion takes precedence. Suggested future decisions:
- [ ] Verify existing approved discovery product completion and exact live repository state; reconcile outstanding real-domain evaluator/custody blockers.
- [ ] Owner decides whether the concrete quality question warrants reopening Gate 1 research.
- [ ] Refresh official docs, API availability, SDK contract, pricing/quotas and terms (including rights to retain/use decision results).
- [ ] Approve exact data/rights scope, provider disclosure, budget and run authorization for a bounded experiment.
- [ ] Freeze concept bank/question variants, canonical identity/support, comparison design and independent judgment policy.
- [ ] Validate real request behavior and token usage; no promotion on documentation alone.
- [ ] Compare baseline versus incremental enrichment with held-out evidence and local fallback.
- [ ] Review findings and alternatives; separately approve or reject implementation planning, broader indexing and any operational deployment.

**Rejected now:** mandatory cloud architecture; replacing the current local semantic approach; raw arithmetic mixing of cosine and provider probabilities; filename-only linkage; global hard filtering on unvalidated labels; training on provider outputs; sending archive footage under free terms solely to save cost; adopting unrelated scale services; reviving editing/export scope. These are recorded for reconsideration only under a materially new, separately authorized evidence basis.

**Preserved hypothesis:** one-time or incremental, local, versioned concept enrichment may materially improve discovery while keeping EmbeddingGemma 2 and optional pose evidence intact. Spend only when authorized and worthwhile. No present claim of product readiness or actual cost, speed, coverage, calibration, ballet expertise, retention entitlement, security qualification, source-native event accuracy or archive-scale operation.

## 12. References and verification status

External documentation consulted 2026-12-12; mutable documentation and quotas must be revalidated. The official video transcript was reviewed in the preceding discussion; no live provider request was made. All example scores, concept records, prompts and costs are hypothetical/derived calculations. References support capability/pricing/methodology, not measured VIP performance.

- [R1] Google, Choi M, Yu F. [Gemini Decisions API: Fast, calibrated multimodal decisions](https://blog.google/innovation-and-ai/technology/developers-tools/gemini-decisions-api/). 2026-11-11.
- [R2] Google AI Studio. [Decisions API guide](https://aistudio.google.com/docs/decisions-api) — [confidence](https://aistudio.google.com/docs/decisions-api#confidence), [video](https://aistudio.google.com/docs/decisions-api#video), [best practices](https://aistudio.google.com/docs/decisions-api#best-practices), [limitations](https://aistudio.google.com/docs/decisions-api#limitations).
- [R3] Google AI Studio. [Gemini Decision 1 model card](https://aistudio.google.com/docs/models/gemini-decision-1).
- [R4] Google AI Studio. [Decision 1 standard pricing](https://aistudio.google.com/docs/pricing#gemini-decision).
- [R5] Google AI Studio. [Decision 1 rate limits](https://aistudio.google.com/docs/rate-limits#gemini-decision); [active project rate limits](https://aistudio.google.com/rate-limit).
- [R6] Google Codelabs. [Getting Started with the Gemini Decisions API](https://codelabs.developers.google.com/getting-started-with-gemini-decisions-api). [Decisions Playground](https://aistudio.google.com/apps/f6cbef57-8bad-443a-813f-4d4c8f9750af?fullscreenApplet=true) (linked from official guide, not executed).
- [R7] Google AI Studio. [General Gemini video understanding guide](https://aistudio.google.com/docs/video-understanding). General sampling/token estimates are extrapolation assumptions, not model-specific runtime data.
- [R8] Google. [Gemini API Additional Terms of Service](https://aistudio.google.com/docs/terms), effective 2026-03-23; [Data Processing Addendum](https://business.safety.google/processorterms/) (linked by terms, not a completed legal review). Account/region eligibility and terms for output retention require separate confirmation.
- [R9] Cormack GV, Clarke CLA, Büttcher S. Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. SIGIR 2009;758–759. [doi:10.1145/1571941.1572114](https://doi.org/10.1145/1571941.1572114); [Google Research record](https://research.google/pubs/reciprocal-rank-fusion-outperforms-condorcet-and-individual-rank-learning-methods/). RRF is a comparison baseline, not evidence that this particular fusion improves VIP.
- [R10] Google for Developers. [Get started with Gemini Decisions API](https://www.youtube.com/watch?v=E02Hngge0zI). 2026-12-11. Transcript reviewed; audiovisual demonstration not independently replayed.

[R8]: https://aistudio.google.com/docs/terms

Repository references (review the live versions at reconsideration):
- [Product scope](../../PRODUCT.md), [AGENTS.md](../../AGENTS.md), [documentation index](../INDEX.md).
- [Project charter](../project/00_PROJECT_CHARTER.md), [handoff](../project/01_CURRENT_STATE_AND_HANDOFF.md), [state maintenance protocol](../project/STATE_MAINTENANCE_PROTOCOL.md).
- [2026-12-01 AI-first MCP retrieval design](../superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md).
- [2026-12-08 completion-first design](../superpowers/specs/2026-12-08-vip-post-integration-completion-design.md).
- [Video retrieval evidence registry](../experiments/video-retrieval-evidence/INDEX.md); [historical EmbeddingGemma 2 / MediaPipe research spike](https://github.com/Centaurioun/vip-embeddinggemma2-mediapipe-spike); research provenance only, not a certified real benchmark.
- [2026-12-09 terminal real-evaluation plan receipt](https://github.com/Centaurioun/video-intelligence-pipeline/blob/afd10534d4cd7ed45df8cb504b56d665e6c05cf4/docs/agent-runs/2026-12-09-r189-real-evaluation-authority-plan/RECEIPT.md); preserve its blockers and status.

**Authority statement:** Publication of this draft is the only requested action. Do not merge, schedule, execute, reinterpret it as a frozen specification or implementation plan, or assign a new controller merely because it exists. No source, product code, contracts, tests, dependencies, current handoff, production state, or Gate maturity is changed by this proposal.
