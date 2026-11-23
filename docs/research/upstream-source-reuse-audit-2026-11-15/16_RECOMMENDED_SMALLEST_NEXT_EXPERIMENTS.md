# Recommended smallest next experiments — conditional, not authorized

**Primary current action: finish existing Owner SigLIP2 Base one-video alpha.** This is the only near-term actual implementation/release recommendation. The following are **future decision packets only**.

## E0 — zero-execution preservation (NOW, docs only)

- Preserve all 15 exact historical/current SHA pairs and the exact VDF 35-commit delta.
- Keep VDF as **`MATCHED` relation-evidence candidate**, not a canonical identity/export dependency.
- Preserve hard-negative distinction: 130 ballet recordings contain no reported trimmed exports, and visually similar movements may be different performances.
- No source or code changes. **Done within this audit document set** once GitHub publication verified.

## E1 — earliest eligible future experiment (only after separate approval)

**Question:** can a pinned VDF *read-only* CLI identify known derived-video pairs without misleadingly grouping independent dance footage, at acceptable decode/cache/restart cost?

**Smallest fixtures:** 4-6 synthetic stems and 12-20 prelabelled derived/negative file pairs (exact bytes, reencode, rescale, nonzero offset trim, same music/different animation, dark/bright shift, optional rotation). Use original upstream pinned binary/digest and mutually exclusive scan output names **only if separately authorized**. Compare: (A) VIP canonical exact SHA baseline (already supported) vs (B) VDF grayscale/pHash *without model download* vs (C) VDF audio+visual if audio tool is installed/authorized. Optional DINOv2 is **separate future permission** because it can download model/runtime.

**Success/stop:** No source mutation; all expected labeled positives/negatives explicitly counted; no unreviewed pair used to collapse source ID; offsets remain `MATCHED` and approximate. Collect precision/recall by class, FP harm, read time, memory, cached rescan cost, nonzero exit/error handling and namespaced run provenance. If VDF misses needed classes, prove its mechanism limitation before designing a new engine.

**Authority needed:** Owner permission for actual synthetic fixture generation and execution, tool installation/download, safe writable temp/cache roots, runtime budgets; no real archive.

## E2 — hard-negative audition only if E1 passes and relevance need demonstrated

Question: can 130 *distinct* ballet recordings be used as **hard negatives** to calibrate false-source-equivalence, without violating rights/consent? Requires separate explicit protected-media scan approval and independently adjudicated distinct-footage ground truth. Do not call every shared music track duplicate.

## E3 — recovery improvement only after observed failure

Question: does VIP's own [`MultiSourceRunJournal`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/multi_source_recovery.py) plus index tail reconciliation already recover the suspected failure? Capture deterministic crash fixture and compare to VDF [per-file crash breadcrumbs](https://github.com/0x90d/videoduplicatefinder/blob/4ab0e821e941acebffefcc18484e9e1ca406e6cb/VDF.Core/Utils/ScanCrashJournal.cs). Implement nothing until failure gap demonstrated.

## E4 — backend/review UI only after alpha and owner request

Question: does candidate review need VDF-style side-by-side grouping/metadata diff, or suffice existing CLI/review bundle? Freeze a sample of source-labeled candidate rows (without protected thumbnails), measure human error/review time and only then design UI.

## E5 — future Gate2 backend workload

Question: does optimized current exact `vectors.f32`/SQLite retrieval fail latency, active-generation filtering or restart constraints? A later approved experiment may compare Qdrant exact/payload and LanceDB embedded local against existing exact baseline, **without reembedding** and without any ANN as first step. This is not duplicate engine research.

## When to upgrade recommendation

Only move P2→P1/P0 if prespecified recorded workload shows material loss, proposed VDF candidate meets exact correctness and false-positive constraints, operational delta wins, and Owner authorizes design/implementation. No current Gate disposition or alpha backlog changes are implied.