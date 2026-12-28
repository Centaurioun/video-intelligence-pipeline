# OP05 F22 generated resource sample

**Disposition:** `GENERATED_WORKLOAD_RESOURCE_SAMPLE`

**Campaign:** `VIP-CODEX-OPERATIONAL-PRODUCT-COMPLETION-05`

**Candidate:** `codex/vip-op05-continuation` at `d6ccc2632e968926543905bca8f04e0ed63143bd`

**Tree:** `0f2b5d63924301110826f2912b98aeb4b6da9aac`

**Parent:** `de90e31d14e3479d89f5b5f7a9d4964eacec810e`

## Execution

The RUL-007 F22 release authorized a generated-fixture workload. On the composed candidate, the accepted monitor ran the existing five-iteration procedure with a 60-second deadline and 10 ms sampling interval. The compatible project Python 3.13.18 environment and FFmpeg/FFprobe 9.0.2 were used. The worktree had no `.venv`; the existing project environment was invoked by its local path, which is withheld here. The monitor's serialized command redacts the interpreter and output paths.

The corrected attempt completed successfully in 952.5165 ms and saved the raw result at [OP05-F22-D6CCC263-RESOURCE-SAMPLE.json](evidence/OP05-F22-D6CCC263-RESOURCE-SAMPLE.json), SHA-256 `b86b4809b77955e61ca70718fa09977dbe75263319a7b4e74e4ce2e443fa7f2b`. It observed 58 samples, a sampled child peak RSS of 50,364,416 bytes, and a sampled isolated temporary-tree high-water mark of 197,330 bytes of regular-file logical length. The workload generated three 64x48 clips totaling five seconds using the deterministic fake embedder. Retrieval result count was three in each of five iterations.

The harness reported build time 229.4867 ms; index-open median 6.1323 ms (five samples); retrieval median 0.6548 ms (five samples); interrupted-build duration 69.3858 ms; and resume duration 66.8792 ms. These are observations from this generated run only.

## Evidence limits

RSS is sampled for the child process and can miss short peaks; descendant-process RSS is excluded. Temporary-tree bytes are sampled logical file lengths, not allocated disk blocks, and can miss brief peaks. The harness labels fresh index opens as cold, but operating-system caches were not controlled, so these measurements do not establish cold-disk behavior. They do not measure real EmbeddingGemma-2, MPS, real-media decoding, concurrency/stress, archive-scale performance, or production readiness. No real media, model weights, MPS, provider, archive, network, or production workload was used.

The prior approximately 41-second parent attempt and 73.63-second bounds-test attempt remain `INCOMPLETE` with no result saved. This successful run does not retroactively change either disposition.
