# OP05 F22 bounded generated resource sample

**Authority:** `VIP-CODEX-OP05-RUL-011`

**Candidate:** `88ed32eb2660c7e3e0cc2bdc7bd37b300fc6cca2`

**Tree:** `0e1aabefcd88386155793b6a29358188944f14bc`

**Disposition:** `GENERATED_WORKLOAD_RESOURCE_SAMPLE`

## Command and result

```text
PYTHONPATH=src:experiments:scripts VIP_REQUIRE_FFMPEG=1 <existing-project-python> scripts/vip_benchmarks/op05_f22_resource_monitor.py --iterations 5 --interval-ms 10 --timeout-seconds 60 --json-out <new-run-directory>/OP05_F22_RESOURCE_MONITOR.json
```

The run completed in 860.5716 ms with 55 samples. The monitor recorded a sampled child-process RSS high-water of 45,809,664 bytes and sampled temporary-tree logical-file high-water of 192,839 bytes. It observed three generated 64x48 clips totaling five seconds, five index-open/retrieval iterations returning three results each, a 66.7506 ms interrupted build, and a 66.6099 ms resume. The existing Python 3.13.18 environment and local FFmpeg/FFprobe were used on macOS 27.0.1 arm64.

Raw result: [OP05-F22-88ED32E-RESOURCE-SAMPLE.json](evidence/OP05-F22-88ED32E-RESOURCE-SAMPLE.json), SHA-256 `f39df4adda446c6e64b8bab1698bb0152034244afc50154754025bb4caafbd34`.

## Evidence boundaries

- `MEASURED`: generated-only timing and sampled resource values in the raw result.
- The deterministic fake embedder was used. These observations cover local SQLite/memmap/FFmpeg/journal overhead only.
- RSS sampling covers the harness process and may miss brief peaks; it excludes descendants. Temporary-tree bytes are sampled logical file lengths, not allocated blocks.
- This is not a B08 comparative run, real EmbeddingGemma-2 or MPS qualification, real-media decoding, concurrency/stress test, archive-scale projection, or production result.
- The two earlier interrupted monitor attempts remain `INCOMPLETE`. This completed run does not relabel or overwrite them.
