# Post-alpha benchmark preparation report

**Run ID:** 2026-11-15-archive-inventory-01
**Decision:** Ready for evidence review; not ready to freeze a video holdout split or run the benchmark.

## 1. Objective and evidence integrity

Owner-authorized SigLIP2 Base alpha acceptance is recorded separately from independent technical verification. The historical three-query first-use and the later single-video/54-query diagnostic remain separate, retain failures and warning context, and are explicitly not independent multi-video benchmark evidence. The evidence registry stores extracted machine-readable files and analyses individually; the source ZIPs remain optional local archives. Visual evidence is marked NOT_PUBLISHED_PRIVACY_OR_RIGHTS because release rights are not established.

## 2. Prior-work reuse and architecture

ADR-0002 defines the required three candidate representations: SigLIP Base 224, SigLIP2 Base 224, and SigLIP2 So400m 384. They require separate immutable checkpoint, preprocessing and semantic-space identities. Gate contracts and prior Gate dispositions were not altered. Current owner authorization covers preparation and inventory, not checkpoint download, model execution, indexing or Gate promotion.

## 3. Archive and corpus readiness

Read-only recursive inventory found 130 MP4 files, 3,105,175,664 bytes, 6,466.177328 seconds total FFprobe duration, 130 successful probes, no probe failures/timeouts, and no byte-identical duplicates. All reported streams are HEVC, 30/1 nominal and average rate, MP4-family container; dimensions are 59 at 1080 square and 71 at 606x1080 portrait. This describes metadata only. Equal nominal/average rates do not establish CFR. No scene labels or video decoding were done.

There is not enough evidence to assign the requested 6 development / 12 holdout videos. Underlying recording family and cross-file capture overlap have not been resolved. Camera angle, event, solo/group, scene brightness, close/distant framing, and dance style are not safely inferred from filenames or stream metadata. A pseudonymous per-file inventory is local. Exact duplicate check does not detect near-duplicates.

## Gate contract alignment

The measured archive duration sums to 107.77 minutes, within Gate 0's 60–120 minute duration range. The inventory does not establish the required three distinct recording sessions, six source revisions, authorized per-file policy, or development/evaluation split; Gate 0 therefore remains blocked from real execution on this evidence. The current handoff records Gate-B NO_GO_BLOCKED for the existing authentic adapter path. The accepted owner alpha does not supersede that Gate disposition. Gate 1 three-model representation comparison remains a future ADR-0002 benchmark and needs its own frozen corpus, labels, model identities, and applicable execution authorization. No Gate state was changed by this preparation.

## 4. Three-model design and leakage controls

Freeze one source revision manifest and group all correlated excerpts/camera recordings by underlying recording identity before assigning any group wholly to development or holdout. Establish visual labels from permitted review and distinguish direct visual observations from editorial inference. Build a query set and graded qrels before model runs; keep prior alpha queries exploratory and prevent tuning on holdout judgments. Use same source-native PTS sample positions, query set, labels, top-K definitions and evaluation across all arms. Preserve independent semantic spaces; never mix vectors or compare raw cosine scores across models.

Report P@1, P@5, Recall@5, Recall@10, nDCG@10, first relevant rank, strict/broad judgments, and explicit per-query denominators; stratify stage/studio, activity/environment, solo/group, Turkish/English and human/editorial usefulness. Include transparent metadata-only baseline, false-positive types, index wall-clock time, query cold/warm latency, peak memory, model/index storage, reliability and reproducibility. Declare graded nDCG gains and ideal DCG before runs. Use blinded independent human judgments (two reviewers, adjudication and agreement reporting). Freeze query/pooling rules before scoring; any post-hoc query changes start a new exploratory run.

## 5. Local hardware and SO400M readiness

Observed hardware: Apple M5 Pro MacBook Pro, 24 GB unified memory, 16-core Apple GPU, Metal 4; approximately 210 GiB free on the inspected data volume. The active Python environment cannot import PyTorch, so MPS readiness is NOT_OBSERVED. No SO400M model files were found in the inspected Hugging Face cache root; no model was loaded or fetched.

The official Hugging Face repo google/siglip2-so400m-patch14-384 was observed at revision e8e487298228002f3d8a82e0cd5c8ea9c567f. Pinned config declares image size 384, patch 14, 1152 projection/hidden width. The model page listed 4.58 GB total repository files and a 4.54 GB model.safetensors. This is checkpoint metadata and a storage estimate only, not a MPS compatibility, runtime, peak-memory or throughput result. Official references: [checkpoint tree](https://huggingface.co/google/siglip2-so400m-patch14-384/tree/e8e487298228002f3d8a82e0cd5c8ea9c567f57f), [pinned config](https://huggingface.co/google/siglip2-so400m-patch14-384/blob/e8e487298228002f3d8a82e0cd5c8ea9c567f57f).

## 6. Exact next-stage authorization packet (proposed, not effective)

Before any model/benchmark execution, the Owner decision should state: unique Gate/experiment ID and governing contract revision; exact approved source aliases/revisions and recording-family membership; permitted local download of the pinned Hugging Face checkpoint files; allowed runtime and PTS sampling/embedding/evaluation operations; explicit prohibition of provider APIs/cloud inference; storage, memory, time and abort limits; allowed output artifacts and retention; visual review/release basis; frozen query/qrels/reviewer protocol; benchmark pass/fail/decision thresholds; and an explicit statement that this packet does not promote a Gate or authorize full-archive indexing. The current preparation request is not that execution authorization.

## 7. Six-cycle iterative refinement

1. **Objective/evidence:** preserve both historical studies verbatim in substance, separate acceptance from independent verification, and retain failures and limitations.
2. **Architecture/reuse:** reuse ADR-0002's three arms and Gate contracts; avoid product code changes or alternative providers.
3. **Dependency-safe work:** registry import and metadata inventory are independently complete; visual review, recording-family resolution, corpus split, pinned benchmark assets and runtime readiness remain predecessors to execution.
4. **Adversarial methods:** one video/54 queries is exploratory; exact duplicate checks do not detect near-duplicates; differing relevant-pool denominators require explicit recall/nDCG labels; prevent holdout leakage and post-hoc cherry-picking.
5. **Security/scope:** keep source file maps local; redact personal paths and content digest; no visuals published; no weights or model run; no Gate promotion.
6. **Delivery/readiness:** evidence registry and local inventory are prepared. The exact next action is a reviewed corpus-family/visual-release decision, followed by a separate execution authorization. No benchmark should begin before both are satisfied.

### Rejected alternatives and reconsideration triggers

- **Copy thumbnails/visual HTML into GitHub:** rejected because rights/privacy basis is unknown. Reconsider only with documented release permission and explicit selected-file review.
- **Choose holdout clips from filenames or codec metadata:** rejected because they cannot establish scene attributes or independent recording families. Reconsider after local family mapping and approved visual review.
- **Start SO400M now based on reported model sizes:** rejected because checkpoint size does not prove MPS loadability or memory/runtime feasibility. Reconsider after explicit authorization, pinned-assets review, and a bounded dry-run plan.
- **Treat alpha acceptance or 54-query findings as Gate/benchmark pass:** rejected because they do not establish independent multi-video evaluation and do not change prior Gate disposition.

## 8. Alpha-to-main integration audit and delivery decision

Remote origin/main was fetched and observed at 7d906c92993a51592d60467db7bfd3d215d1b3d9. The supplied tested code SHA addb7aa78ceb0a20582af286ef8824ca6022b20a and docs HEAD e9f793c97dd8cfb3a82587624441e5d4aba57ae1 both exist on alpha/siglip2-base-single-video-20261114. Neither is an ancestor of current origin/main@7d906c92993a51592d60467db7bfd3d215d1b3d9. Thus the owner-accepted tested state is present on its alpha branch but is not integrated into current canonical main. This evidence task does not cherry-pick alpha commits, modify source code, merge into main or reinterpret alpha acceptance. Registry integration is left for reviewed PR disposition.

**Decision matrix:**

| Area | Status | Evidence/next action |
|---|---|---|
| Historical evidence import | Prepared | Three-query and 54-query records are separate and machine-readable. |
| Privacy | Pass with omission | No performer images, visual HTML, local paths or local file map published. |
| Archive metadata inventory | Complete | 130/130 FFprobe success; no decode/index. |
| Representative split | Blocked pending evidence | Resolve recording families and visual/release labels locally first. |
| Three-model protocol | Proposed | ADR-aligned; no query/corpus freeze yet. |
| Gate 0/1 execution | Not authorized by this preparation | Follow governing contracts and obtain specific execution decision. |
| SO400M asset identity | Pinned metadata observed | Revision/config verified; assets not downloaded or runtime-tested. |
| Local MPS | Not observed | PyTorch missing; no MPS runtime claim. |
| Publication | Pending PR | Evidence branch only; no claim of presence on canonical main until merge. |
