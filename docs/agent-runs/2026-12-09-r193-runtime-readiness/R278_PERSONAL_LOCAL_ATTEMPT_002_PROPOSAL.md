# R278 Personal Local Attempt 002 Proposal

**Status:** `DOCUMENTARY_PROPOSAL_ONLY / OWNER_AUTHORIZATION_REQUIRED`

**Preparation authority:** Principal Architect directive `R278-A07`.

## Candidate and changed technical commitment

- Exact execution candidate: `40569555e5136a8735338826b6d2e219f34b835a` (tree `871393442dab4e107f1bb50c475d045b74b1dc2b`).
- Personal Local application implementation commitment recomputed from the accepted source code at that candidate: `c231a9fd8d5f844021d0ce2395cb2321f80899abd6b7be0a94041ee9eee6d5b1` (19 implementation source files).
- The prior A04 preview and application identity are stale for this candidate. A future exact release and immutable pre-call binding must name the candidate and recompute/pin a fresh preview for it.
- Previously pinned model (`google/embeddinggemma-2`, revision `f9972ac22e696a105c482202646979e33e4b5a1e`), runtime lock/package set, processor and modality-profile commitments are proposed unchanged, subject to independent revalidation and explicit inclusion in any future exact release. No runtime or private workload material was reopened for this proposal.

## Proposed bounded workload

- Attempt ID: `attempt-002`.
- Attempt namespace: `attempts`.
- Output root: `/Users/yusuf/VIP-Workspace/evidence/vip07_r278_personal_local_real_source/attempt-002/output/`.
- Workload: the same previously authorized R246-S07 prepared derivative set, three ordered `VIDEO_WINDOW` inputs with eight retained frames each; no source-video reread, frame preparation, or changes to prior artifacts.
- Query: `Bale barında egzersiz yapan dansçıyı bul.`; `top_k=3`, as in the prior R278 readiness preview.
- One physical model construction; at most three BUILD encoding attempts and one query encoding attempt; four total encoded inputs; one process and one launch, with no retry.
- Proposed workflow deadline: 180 seconds.
- Proposed sampled ceilings: RSS `8,589,934,592` bytes; MPS driver `12,884,901,888` bytes; temporary storage `33,554,432` bytes. These remain point-sampling limits, not continuous-peak guarantees.
- New attempt outputs retained for 14 days from terminal completion, with no automatic deletion. Preserve all prior attempt receipts and artifacts and their existing retention deadlines; do not extend or clean them up.
- Local-only output. No serving, external transfer, trust activation, production operation, or Gate promotion.

The workload and temporal commitments stay bound to the existing restricted preparation record. Their private manifests, prepared frames, vectors, source media, and locators were not reopened or copied into this public proposal. The future release must compare their independently pinned digests and temporal commitments against fresh startup, preview, and launch arguments before any constructor entry.

## Required release predicates

An attempt-002 grant would need to bind the exact execution candidate, attempt ID and namespace, output root, workload and temporal commitments, query and `top_k`, application and runtime commitments, constructor and encoding ceilings, deadline, resource ceilings, and retention policy. The independent release values must be the source of expected values; startup and preview agreeing with each other is insufficient. Any mismatch must refuse before model construction and dispatch.

This proposal does not renew Owner consent, source-rights authority, real-source access, model construction or inference. Those remain unauthorized pending a separate exact attempt-specific release and actual consent.

```text
R278_ATTEMPT_002_PROPOSAL = PREPARED
OWNER_AUTHORIZATION = REQUIRED
ARCHITECT_RELEASE = REQUIRED
MODEL_CONSTRUCTION = NOT_AUTHORIZED
INFERENCE = NOT_AUTHORIZED
PRIVATE_REAL_WORKLOAD_ACCESS = NOT_AUTHORIZED
REAL_SOURCE_REEXECUTION = NOT_AUTHORIZED
```
