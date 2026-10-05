# ADR-0002: Post-Completion SigLIP2 Migration and Three-Way Benchmark

## Status

**ACCEPTED — COMMITTED POST-COMPLETION WORK**

This decision is accepted and is intended to be executed **after completion of the current Video Intelligence Pipeline implementation based on `google/siglip-base-patch16-224`.**

The work described in this ADR is **not optional future research**. It is the agreed next model-evolution phase of the project after the current V1 implementation reaches its verified completion boundary.

This ADR does **not** authorize that work to begin now.

Current execution remains focused on completing the existing SigLIP1 Base implementation. Model acquisition, SigLIP2 migration, benchmark execution, protected/archive-media processing, and full-archive re-indexing remain deferred until their appropriate later execution stage and authorization.

---

## 1. Decision Summary

The project will follow this sequence:

1. **Complete and freeze the current pipeline using SigLIP1 Base**
   - `google/siglip-base-patch16-224`

2. **Migrate the completed pipeline to SigLIP2 Base**
   - `google/siglip2-base-patch16-224`

3. **Extend the SigLIP2 implementation to SigLIP2 So400m**
   - `google/siglip2-so400m-patch14-384`

4. **Preserve all three reproducible implementations long enough to run a controlled project-specific benchmark**

5. **Benchmark the three models on the same small, representative video corpus**

6. **Use the benchmark evidence to decide which SigLIP2 representation should become the preferred representation for later full-archive indexing**

The benchmark candidates will therefore be:

| Candidate | Model |
|---|---|
| **VIP V1 Base** | `google/siglip-base-patch16-224` |
| **VIP V2 Base** | `google/siglip2-base-patch16-224` |
| **VIP V2 So400m** | `google/siglip2-so400m-patch14-384` |

The historical SigLIP1 So400m model is **not part of the required benchmark**.

It may be studied later only if there is a specific need to separate the effect of model scale from the effect of the SigLIP2 training generation.

---

## 2. Why This Sequence Is Deliberate

The current SigLIP1 Base implementation is already embedded in the active project architecture, tests, provenance model and execution work.

Changing the representation now would reopen already-established work and create unnecessary risk before the current pipeline is complete.

Therefore:

> **The current project will first be finished with SigLIP1 Base.**

Only after that completion point will model migration begin.

This preserves a complete, working and reproducible baseline before introducing a new representation family.

The completed V1 implementation will also provide the reference against which the two SigLIP2 candidates are evaluated.

---

## 3. Stage 1 — Complete and Freeze VIP V1 Base

The current implementation shall continue using:

`google/siglip-base-patch16-224`

until the existing Video Intelligence Pipeline reaches its separately defined and verified completion boundary.

At completion, the project shall preserve an immutable identity for the V1 implementation, including as applicable:

- exact repository SHA and/or release tag;
- model identity;
- frozen model revision;
- model weights hash;
- processor/preprocessing identity;
- embedding-space definition;
- runtime/dependency identity;
- relevant verification evidence.

This state becomes:

**Video Intelligence Pipeline — V1 Base**

V1 Base must remain reproducible through the later benchmark.

It must not be destructively overwritten by the SigLIP2 migration.

---

## 4. Stage 2 — Migrate V1 Base to VIP V2 Base

After V1 Base is complete and frozen, the first migration shall target:

`google/siglip2-base-patch16-224`

The resulting implementation becomes:

**Video Intelligence Pipeline — V2 Base**

This is intended to be an evolutionary migration of the completed pipeline, not a rewrite of the application.

The project shall preserve all pipeline behavior that does not genuinely depend on the semantic representation.

Expected migration concerns include:

- model loading;
- processor/tokenizer loading;
- SigLIP2 text preprocessing;
- immutable model revision and weights identity;
- processor/preprocessing provenance;
- semantic-space identity;
- model-specific validation;
- focused regression tests.

The following subsystems must not be redesigned merely because the representation model changes:

- source inventory;
- source provenance;
- source immutability;
- source-native PTS/timebase handling;
- temporal refinement;
- candidate evidence;
- editorial decisions;
- edit-plan representation;
- rendering;
- technical QC;
- editorial QC.

SigLIP2 Base remains broadly aligned with the current Base representation class:

- 224-pixel fixed-resolution input;
- patch size 16;
- 768-dimensional embedding space.

However, **the SigLIP1 and SigLIP2 embedding spaces are still incompatible semantic spaces**, even when they have the same dimensionality.

Existing SigLIP1 embeddings therefore must not be reused as SigLIP2 embeddings.

---

## 5. Stage 2 Engineering Requirement — Remove Unnecessary Model Hard-Coding

The current repository contains implementation and test assumptions tied directly to the existing Base representation, including historical 768-dimensional constants.

During the V2 Base migration, the representation boundary shall be made sufficiently model-aware to support the already-planned So400m successor without requiring another broad architectural rewrite.

At minimum, model-dependent properties should be represented explicitly where required, including concepts such as:

- model identity;
- frozen revision;
- weights digest;
- processor identity;
- image preprocessing identity;
- text preprocessing contract;
- input resolution;
- patch configuration where relevant;
- embedding dimension;
- dtype;
- vector normalization.

This shall be a **targeted migration refactor**, not an unrestricted generic model framework.

Only abstractions needed by the agreed candidates should be introduced.

---

## 6. Stage 3 — Extend V2 Base to VIP V2 So400m

After V2 Base is working and independently verified, the project shall add:

`google/siglip2-so400m-patch14-384`

The resulting candidate becomes:

**Video Intelligence Pipeline — V2 So400m**

The So400m candidate materially differs from Base in model scale and visual representation parameters.

Important differences include:

- 384-pixel fixed-resolution image input instead of 224;
- patch size 14 instead of 16;
- 1152-dimensional embedding space instead of 768;
- substantially larger model/runtime requirements.

The V2 So400m work should reuse the already-established SigLIP2 integration from V2 Base.

It should **not** become a separately reimplemented copy of the complete Video Intelligence Pipeline.

Where the architecture permits it cleanly, the difference between V2 Base and V2 So400m should be confined primarily to the model/semantic-space profile and its corresponding runtime requirements.

---

## 7. Preservation Strategy

The project will temporarily preserve three independently reproducible states:

### V1 Base

`google/siglip-base-patch16-224`

### V2 Base

`google/siglip2-base-patch16-224`

### V2 So400m

`google/siglip2-so400m-patch14-384`

These should preferably be represented through immutable Git history, tags, candidate/release SHAs and isolated development branches/worktrees rather than three permanently duplicated repositories.

The objective is:

> **three independently runnable benchmark candidates, not three indefinitely diverging codebases.**

All three must remain reproducible until the comparison benchmark and its resulting model decision have been completed.

---

## 8. Mandatory Three-Way Project Benchmark

After V2 Base and V2 So400m are available, the project **will perform a controlled three-way benchmark**:

**V1 Base vs V2 Base vs V2 So400m**

This benchmark is a committed part of the post-completion migration sequence.

It will occur **before** selecting the preferred representation for full-archive re-indexing.

---

## 9. Benchmark Corpus

The benchmark will use a small frozen corpus drawn from the actual target domain.

The expected scale is approximately:

**10–20 representative videos**

rather than the complete approximately 400-hour archive.

The exact number will be frozen when the benchmark protocol is prepared.

The corpus should intentionally represent relevant variation such as:

- ballet;
- other dance styles;
- solo performance;
- group performance;
- small and large performer groups;
- close and distant framing;
- formation changes;
- stage movement;
- different costumes;
- different lighting conditions;
- visually crowded scenes;
- visually simple scenes;
- different camera positions where available.

The benchmark should be small enough to run quickly while broad enough to expose meaningful differences between candidate representations.

---

## 10. Controlled Comparison

All three candidates shall be evaluated under the same comparison conditions.

They must receive, as far as technically applicable:

- the same source videos;
- the same source revisions;
- the same sampling policy;
- the same measured source-native sample positions;
- the same PTS/timebase evidence;
- the same query set;
- the same relevance judgments;
- the same Top-K definitions;
- the same evaluation procedure.

The purpose is to isolate representation/model differences rather than accidentally measure different sampling or pipeline behavior.

---

## 11. What Will Be Measured

The benchmark shall evaluate both retrieval quality and operational cost.

At minimum, it should capture:

- Top-1 retrieval success;
- Recall@5;
- Recall@10 where useful;
- ranking quality such as nDCG where appropriate;
- human/editorial usefulness;
- irrelevant-result / false-positive behavior;
- performance on visually subtle performing-arts concepts;
- group/solo differentiation;
- composition/formation-related retrieval where supported;
- Turkish query performance;
- English query performance;
- indexing wall-clock time;
- query latency;
- cold-start behavior where relevant;
- warm-query behavior;
- peak/runtime memory burden;
- persistent embedding/index storage;
- model storage;
- operational stability;
- reproducibility.

The benchmark protocol may refine these measures before execution.

It must not alter the evaluation after seeing results merely to favor a particular candidate.

---

## 12. Public Benchmark Results Are Not the Project Decision

SigLIP2 has published evidence of improved performance over corresponding SigLIP models on general image-text retrieval and other vision-language benchmarks.

That evidence justifies testing SigLIP2.

It does **not** by itself select the model for this project.

The Video Intelligence Pipeline operates on a specialized archive involving dance, ballet, music and performing arts.

Therefore:

> **Project-specific benchmark evidence controls the final representation decision.**

Hugging Face likes, downloads, model popularity, parameter count or generic benchmark superiority alone are insufficient grounds for production selection.

---

## 13. Candidate Semantic Spaces Must Remain Separate

Each candidate shall have its own attributable semantic-space identity.

Embeddings produced by:

- SigLIP1 Base;
- SigLIP2 Base;
- SigLIP2 So400m

must never be silently combined into one vector space.

Even where two candidates have the same dimensionality, their embedding coordinates are model-specific.

Likewise, raw cosine scores across different semantic spaces shall not be treated as directly comparable quality scores.

Comparison shall occur through shared benchmark outcomes such as relevance, rank and retrieval success.

---

## 14. Benchmark Before Full-Archive Re-Indexing

The approximately 400-hour archive shall **not** be fully re-indexed with all three models merely to determine which one is preferable.

The sequence shall be:

**small benchmark first → model decision second → full-archive indexing later**

This prevents unnecessary processing of the full archive.

Once a preferred representation is selected, full-archive indexing may be performed under the authorization applicable at that time.

The initial full archive is expected to represent a largely one-time bulk indexing cost.

Subsequent newly arriving videos may then be indexed incrementally under the selected representation.

---

## 15. Decision After the Benchmark

The benchmark does not assume that the largest model must win.

Valid outcomes include:

### Outcome A — V2 Base is sufficient

If SigLIP2 Base gives the best practical quality/cost balance, it becomes the preferred active representation.

In that case, the extra compute cost of So400m may not be justified.

### Outcome B — V2 So400m provides a material advantage

If V2 So400m demonstrates a meaningful project-specific retrieval improvement, it may become the preferred representation despite its greater indexing/runtime cost.

### Outcome C — SigLIP2 does not justify migration

If neither SigLIP2 candidate provides a meaningful practical gain, the completed V1 Base implementation remains a valid reference and fallback.

This outcome is considered scientifically legitimate even though SigLIP2 performs better on public benchmarks.

---

## 16. Post-Benchmark Consolidation

After the benchmark and model decision, the project does not need to maintain three active application variants indefinitely.

The expected long-term direction is:

- preserve V1 Base as immutable historical/reproducibility evidence;
- maintain the selected SigLIP2 implementation as the active successor;
- if V2 Base and V2 So400m share a sufficiently clean model boundary, they may be exposed through one V2 application with validated model profiles rather than separate application copies.

Whether both SigLIP2 profiles remain user-selectable will be decided after the benchmark.

This consolidation happens **after**, not before, the three-way comparison.

---

## 17. Preserved Project Invariants

No model migration changes the core evidence architecture of the Video Intelligence Pipeline.

The following remain mandatory:

- semantic/model timestamps are candidate evidence only;
- exact edit boundaries require source-native PTS/timebase evidence;
- VFR frame positions must never be inferred from seconds × nominal FPS;
- source media remains immutable unless separately and explicitly authorized;
- evidence classes remain unchanged;
- model confidence does not silently upgrade evidence class;
- model identity and preprocessing remain attributable;
- incompatible semantic spaces remain isolated;
- provenance must survive model replacement;
- editorial decisions remain distinct from model inference.

A stronger semantic model improves retrieval capability; it does not gain temporal authority.

---

## 18. Explicitly Deferred Details

This ADR intentionally does not freeze:

- the exact 10–20 benchmark videos;
- the exact benchmark query set;
- final relevance labels;
- exact acceptance thresholds;
- exact future SigLIP2 checkpoint revisions;
- exact model hashes;
- hardware-specific benchmark timings;
- final batch sizes;
- full-archive indexing duration;
- whether V2 Base or V2 So400m ultimately becomes default;
- whether both SigLIP2 profiles remain exposed in the final application.

Those are evidence-dependent decisions for the later benchmark-design and execution stage.

---

## 19. Activation Trigger

The work in this ADR shall begin **after the current SigLIP1 Base Video Intelligence Pipeline has reached its verified completion boundary.**

The committed next sequence is:

**Complete V1 Base**

→ **freeze/preserve V1 Base**

→ **migrate to V2 Base**

→ **verify V2 Base**

→ **extend to V2 So400m**

→ **verify V2 So400m**

→ **run the frozen small-corpus three-way benchmark**

→ **record the comparative evidence**

→ **select the preferred representation**

→ **then consider separately authorized full-archive indexing**

This sequence is the agreed post-completion direction of the project.

**It is to be carried out after the current project implementation is finished.**
