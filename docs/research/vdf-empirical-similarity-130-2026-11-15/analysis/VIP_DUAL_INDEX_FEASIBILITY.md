# VIP dual-index feasibility

## Evidence and current system

The repository already has a local SigLIP image-embedding path tied to sampled video frames and a separate semantic image/text retrieval path. Those vectors support semantic query-to-frame retrieval. This experiment adds empirical evidence that VDF can generate method-specific video/video relations with classic frame matching, local DINOv2 and audio/visual partial modes. It does not establish semantic relevance, editorial usefulness, or a better search ranking.

## Options

| Option | Assessment from this experiment |
|---|---|
| A. Keep VDF as a standalone offline tool | Supported now. It is read-only and fast on this 130-file corpus, with caches reused for threshold sweeps. |
| B. Import versioned VDF relation records | Plausible, not yet validated. Preserve source SHA IDs, method/model/build, config, threshold, timestamps/offset type, run ID, and reversible provenance. Import only explicit VDF outputs; keep group membership distinct from pair edges. |
| C. Port selected algorithms to Python | Premature. pHash produced no groups here; grayscale/AI behavior and VDF preprocessing must be independently reproduced and licensed before considering a port. |
| D. Use existing SigLIP frame embeddings for video/video similarity | Technically feasible in current architecture, but this run did not compare it against VDF. It would be a new benchmark, not an empirical winner. |
| E. Combine VDF relations with SigLIP rankings | Potentially useful as query-time candidate expansion or an editor's neighbor view. Do not add unlike percentage/cosine scores; retain separate ranks/evidence and test with adjudicated queries. |
| F. Use visually related recordings for hard retrieval benchmarks | Promising. Candidate pairs/groups can seed human-reviewed hard negatives/near-neighbor sets, with uncertainty and source identity preserved. |

## Decision

Keep semantic retrieval and visual-neighbor relations as separate method-specific evidence. The smallest justified next step is a human review of a small set of high-threshold AI and low-threshold classic/audio groups, then design a separate labeled comparison against current SigLIP retrieval. No application change is justified by these measurements alone.
