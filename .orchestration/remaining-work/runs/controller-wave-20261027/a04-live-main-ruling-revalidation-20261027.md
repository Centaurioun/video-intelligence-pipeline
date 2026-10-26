> Publication copy of Lane C. Original lane report SHA-256: `f56d2391d9a1b677b5aa9d99bc86943ca88426578cd13765e28174a1e7ae38c1`. Markdown hard-break spaces were converted to backslash breaks for whitespace-clean Git delivery; original remains unchanged in its lane worktree.

# H3-A04 Live-Main Ruling Revalidation

**Run/lane:** VIP-20261027 / Lane C\
**Purpose:** Revalidate the accepted H3-A04 primitive-producer proposal at the exact post-#218/#219 live-main base. This report is evidence only; it neither adopts the proposal nor authorizes implementation.

## Checkout binding

- Repository: `/Users/yusuf/Repos/video-intelligence-pipeline` (worktree at `/Users/yusuf/.codex/worktrees/fe0b/video-intelligence-pipeline`)
- Base: `eb3478d18d6aecced486f492b6962ab8a4e7e2c9`
- Tree: `8bb47cdc53167f73345a78e0221ba75a0995fdae`
- State: detached HEAD, clean (`git status --porcelain=v1` empty)
- `origin`: `git@github.com:Centaurioun/video-intelligence-pipeline.git`
- HEAD is labeled `origin/main` in this checkout.

## Revalidation findings

| Evidence | Exact live-base binding | Finding |
|---|---|---|
| H3-A04 Frozen Core | `.orchestration/remaining-work/prompts/H3-A04/core.md` blob `e8d9627ca904df95c0f92f901bd7af7ae1a81e0e` | Still states that the fixed measurement leaf is sole primitive producer and runs exactly once. Its consumed fingerprints still name the successor amendment/spec/plan blobs below. |
| Boundary implementation | `src/gate0/feasibility/macos_stage_b_evidence_boundary.py` blob `309fa7436d61ff3c48cd6f078a452fa8577bb82ce` | Same as the proposal: boundary calls the signer helper and constructs the `N4ABoundaryPrimitive` inline. |
| Signer observation helper | `src/gate0/feasibility/macos_stage_b_evidence_s8.py` blob `fd2f08de9ffaa5cd38cd6f078a452fa85709b1e2` | Same helper fingerprint cited by the proposal; proposal/review characterize it as returning `CompletedProcess[bytes]`. |
| Focused boundary tests | `tests/gate0/unit/test_evidence_boundary.py` blob `9113a6ee14cb7f2a8b3235da74f86dee71690649` | Same fingerprint cited by proposal. No tests were run in this lane. |
| Successor spec | historical blob `d3d7a4611e375317e651049bceb345fe0d879744` | Blob object exists locally, but it is not present in the live HEAD tree and is not reachable through `git rev-list HEAD --objects`. Current-main successor-spec wording: **NOT_OBSERVED**. |
| Successor Task-6 plan | historical blob `5770a349b2b052e201d9c49b78092cb41bb38d39` | Blob object exists locally, but it is not present in the live HEAD tree and is not reachable through `git rev-list HEAD --objects`. Current-main plan wording: **NOT_OBSERVED**. |
| Task-4 post-Task-3 amendment | historical blob `bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96` | Blob object exists locally, but it is not present in the live HEAD tree and is not reachable through `git rev-list HEAD --objects`. Current-main amendment wording: **NOT_OBSERVED**. |

The core and the three directly cited implementation/test blobs are byte-identical to the proposal’s reported evidence. No source or Frozen Core change relevant to the producer ambiguity is present in the two merge commits identified as PR #218 and #219. The observed #218 merge adds the four-lane closure report and updates the current-state handoff; the #219 merge’s changed path is the A04 ancestry-claim correction. These documentary updates do not resolve or adopt a producer interpretation. The exact signed evidence payloads associated with #218/#219 were not independently revalidated for producer-contract content in this lane.

## Disposition

The factual basis for the ambiguity remains unchanged in the live source and Frozen Core: the core literally assigns primitive production to the fixed measurement leaf, while the observed boundary code constructs the primitive and the signer helper is an observation helper. The proposal’s cited successor contract language is historical/unreachable from this live base, so its continued current status is **NOT_OBSERVED**. Do not describe the proposal’s reading of that historical successor material as a current-main contract fact.

**Recommendation remains proposed, not adopted.** The proposal’s conditional recommendation (interpret the helper as the one-shot signer-observation subleaf and retain the single boundary constructor) still conflicts with the live Frozen Core wording absent an explicit Owner ruling/amendment. The immutable references for that unresolved Owner decision are the live core blob `e8d9627ca904df95c0f92f901bd7af7ae1a81e0e` and the historical successor blobs listed above. No Owner adoption was found in the inspected #218/#219 merge scope. H3-A04 remains parked pending an explicit Owner choice and separately authorized execution.

**Status:** `REVALIDATION_COMPLETE — PROPOSAL_NOT_ADOPTED — OWNER_DECISION_REQUIRED — SUCCESSOR_CURRENT_STATUS_NOT_OBSERVED`
