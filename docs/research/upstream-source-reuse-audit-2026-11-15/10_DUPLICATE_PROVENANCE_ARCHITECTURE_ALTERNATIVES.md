# Competing architecture options — brainstorming result (not design approval)

**Non-negotiable boundary:** read-only immutable source inventory first; derived source-relation records are `MATCHED` with explicit uncertainty, not identity substitution. Semantic query candidates remain independent. Exact cutting requires verified native PTS/timebase after human selection. Owner alpha feature freeze [Nov14](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md) prevents new feature implementation here.

```mermaid
flowchart LR
  A[Immutable video sources] --> B[VIP content hash / occurrence / revision inventory]
  B -. conditional future read-only relation analysis .-> C[Optional bounded VDF CLI / other matcher]
  C --> D[Method, run, matched offset, uncertainty, immutable source IDs]
  D --> E[Human adjudication and family graph]
  B --> F[Canonical model-space semantic retrieval]
  E -. optional reviewed candidate diversity policy .-> F
  F --> G[PTS/frame source-native refinement]
  G --> H[Human editorial decision / plan / render / QC]
```

This diagram is an **experiment hypothesis**, not adopted product architecture.

## Alternatives A–F

| Option | Correctness & reversibility | Benefits | Cost / risks | Decision now / reconsideration trigger |
|---|---|---|---|---|
| **A Continue current VIP implementation** | Strongest proven source-ID and timebase separation; no new dependency | Minimal integration, keeps single-video alpha focus | May later require duplicate-source relation coding | **DEFAULT KEEP**; revisit only observed duplicates/misranking |
| **B Import bounded VDF source modules** | AGPL review; C# to Python/.NET runtime glue; pHash and timing semantics must be separated | Reuse proven code constructs directly | Coupling, licensing/distribution, model/runtime and maintenance burden | **REJECT NOW**; revisit if external interface fails tests and legal case established |
| **C Port algorithms into VIP** | Allows canonical IDs, deterministic fixture tests and native result schema | Fine-grained integration | Reimplement/maintain algorithms and their correctness pitfalls; costly | **DEFER** after bounded VDF baseline established |
| **D Optional isolated VDF CLI preprocessing adapter** | Read-only allowed flags; pin version/output; normalize `MATCHED` | Maximum existing capability reuse at minimum invasive surface; reversible | .NET binary/model downloads, AGPL, cache and false-match review; cannot trust CLI action flags blindly | **FAVORITE CANDIDATE for later smallest experiment**, no current adoption |
| **E Standalone VIP duplicate/provenance subsystem** | Canonical independent relation graph can be replayed | Structured family evidence for archive-wide lifecycle | Introduces schemas, storage, UI, concurrency, privacy and maintenance before measured need | **DEFER**; prove relation utility first |
| **F No duplicate integration until Gate-trigger** | Zero maintenance/research implementation cost today | Honors alpha freeze and Gate2 evidence discipline | Potential late discovery of relevant duplicates at scale | **CURRENT SCHEDULING DECISION**; keep design decision/reconsideration trigger |

## Critical dimensions

**Temporal:** VDF partial matches return rounded seconds; relation edge `offset_seconds_approx` only. The edge is not source edit start/end, and not frame ordinal. After a human selects a candidate, [VIP refinement](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/refinement_adapter.py#L144) independently verifies source/native PTS. VFR `seconds*nominal FPS` forbidden.

**Identity:** exactly equal SHA-256 bytes implies byte identity; a perceptual/audio edge implies only likelihood of same footage. One performance recorded from two cameras belongs to `same_event/different_view`, not `identical_footage`. One event’s distinct rehearsal/show or performances with same costume and music may be unrelated actual source footage. A "family" has typed edges, not an equivalence class formed by blindly computing connected components.

**Content matching:** camera angle or re-lighting may defeat VDF strict visual match; pHash might spuriously match dark stage frames; audio may match an identical soundtrack accompanying distinct performances. Mixed evidence, method identity, candidate ranking and reviewer disagreement must remain visible. Never propagate pairwise similarity transitively as source-equivalence.

**Retrieval:** when family edges have been human-reviewed, retrieval diversification may prevent repeated encode copies from monopolizing Top-K. But for the 130 reported distinct ballet videos, a strong diversity policy could wrongly suppress informative hard negatives. Keep original independent candidates until a relevance/diversity experiment proves value.

**Reliability:** a bounded/isolated adapter may be run on synthetic fixtures and return records without writing source files; document each temporary/cache path. Staging and egress require authorization. A future custom source family graph must be rebuildable, transactional and versioned; VDF DB does not become canonical.

**Maintenance/security/license:** external VDF is AGPLv3; read-only CLI separation differs from module incorporation but distribution/use specifics require legal review. Optional model/runtime download cannot be automatic. Windows-native ONNX runtime fix is not proof Mac runtime works. File paths must not be published in reports; source SHA and opaque record references may need access controls.

**Verdict:** preserve **A+F now**, maintain **D as conditional experimental comparator**, consider **C/E** only after D’s failure and a meaningful workload. **B rejected now**, retaining a reconsideration trigger. No design approval requested or implied.