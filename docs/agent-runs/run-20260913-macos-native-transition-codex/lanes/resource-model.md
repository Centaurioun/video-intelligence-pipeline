# Cycle 5 resource-model lane memo

## Preflight tuple

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260913-macos-native-transition-codex/resource-model
branch=agent/run-20260913-macos-native-transition-codex/resource-model
base_sha=805e1e555185c3bde97e7a2cfe2b8efd31718465
head_sha=805e1e555185c3bde97e7a2cfe2b8efd31718465
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-macos-native-transition-codex/lanes/resource-model.md
```

## Identity and evidence boundary

This is a Cycle 5 resource review for the observed target class: Apple M5 Pro,
24 GB unified memory, macOS/arm64. It is a planning/review artifact only. No
runtime, package, model, media, or provider was installed or executed. No
model binary was loaded. Any statement about runtime throughput, peak RSS,
thermal behavior, MPS kernel behavior, or FFmpeg decode rate is
`NOT_OBSERVED` unless explicitly marked as a host observation or an artifact
metadata fact below.

The exact acquisition metadata was inspected from the immutable acquisition
commit `fd72fe2` because the acquisition files are not present in the lane's
base tree. The frozen identity is
`google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`.
The acquired `model.safetensors` is 812,672,320 bytes and has SHA-256
`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, matching
the upstream LFS SHA-256. The acquired envelope totals 815,887,399 bytes;
eight repository files were acquired, `.gitattributes` was excluded, and the
duplicate `pytorch_model.bin` (812,762,989 bytes) was deliberately excluded.
The metadata audit says `REMOTE_CODE_NOT_REQUIRED`, but runtime behavior was
not tested. License status remains `LICENSE_AUDIT_CONDITIONAL`.

## Direct host observations

Commands run in this lane:

```text
uname -a
sysctl -n hw.model hw.memsize hw.logicalcpu hw.physicalcpu
system_profiler SPHardwareDataType
command -v ffmpeg; ffmpeg -version
command -v python3; python3 --version
```

Observed output:

| Item | Observation | Interpretation |
|---|---|---|
| OS/architecture | Darwin 25.6.0, `arm64` | macOS planning host; not the frozen Linux Gate-0 boundary |
| model | MacBook Pro `Mac17,9`; Apple M5 Pro | target host class named by this lane |
| cores | 15 total: 5 Super + 10 Performance | hardware inventory only; no scheduling benchmark |
| memory | 24 GB (`25,769,803,776` bytes reported by `hw.memsize`) | unified CPU/GPU address space; available headroom was not sampled |
| Python | `/opt/homebrew/bin/python3`, 3.14.7 | not the required Linux `/usr/bin/python3.11` reporting 3.11.9 |
| FFmpeg | no executable found in PATH | FFmpeg/ffprobe availability and decode behavior are `NOT_OBSERVED` |

These observations are not Gate-0 execution evidence. In particular, the
absence of `ffmpeg` in this shell does not prove that no decoder exists in a
future eligible Linux environment.

## Resource model (bounded, non-measured)

### Weights and runtime footprint

The 812.7 MB safetensors file is a storage lower bound, not a resident-memory
estimate. Loading can add framework/runtime code, tensor metadata, allocator
arenas, tokenizer and processor state, intermediate activations, temporary
conversion buffers, and caches. The acquisition record does not establish
parameter dtype, actual resident footprint, representation dimension, or
whether the selected stack keeps one or more copies during load. Therefore no
RAM budget or safe worker count can be inferred from file size alone.

The 24 GB unified-memory ceiling is shared by macOS, Python/framework
allocators, CPU tensors, MPS tensors, decoder buffers, filesystem/cache
activity, and other user processes. MPS placement does not create a separate
24 GB GPU pool. Memory pressure, compression, swap, and allocator high-water
marks can change with workload and are not characterized here.

### Frame decode and FFmpeg

Each sampled frame has decode-side cost (codec reference frames, demuxer and
decoder buffers, pixel conversion, and Python handoff) in addition to model
cost. Concurrent FFmpeg workers can multiply this footprint and compete for
memory bandwidth and CPU scheduling. No FFmpeg binary is available in the
observed PATH, and no decode benchmark or media inspection was performed;
decode throughput, buffering, and peak memory are all `NOT_OBSERVED`.

### Embeddings

Embedding memory depends on batch size, image resolution/processor output,
dtype, model execution placement, and whether outputs are retained for an
index or streamed into a bounded sink. The acquisition metadata establishes
neither runtime representation dimension nor dtype behavior. A design should
therefore begin with one model process and a bounded batch/queue, retain only
the minimum output needed for the current artifact contract, and measure
before increasing concurrency. This is a recommendation, not a measured
capacity claim.

### CPU-first versus MPS-second

CPU-first is the safer initial comparison for the frozen Gate-0 question: it
has a simpler resource story, avoids MPS/Metal placement and shared-memory
competition, and provides a baseline that can be compared against the
contract's Linux CPU-first preference. It does not imply that CPU is faster or
that this macOS host satisfies the Linux sandbox contract.

MPS-second is a bounded optimization arm to evaluate only after the CPU path
has a deterministic, media-free smoke and resource ledger. MPS may reduce
model wall time for supported operators, but could also incur host/device
copies, unsupported-op fallbacks, allocator retention, or reduced concurrent
headroom. Because unified memory is shared, CPU decode plus MPS inference may
be more memory-bandwidth/pressure sensitive than either component alone.
No MPS execution, operator coverage, fallback count, latency, throughput,
thermal, or peak-memory result was observed.

### Concurrency recommendation

Do not set worker count from the 15-core inventory or 24 GB capacity. Start
with one bounded pipeline: one decoder producer, one model consumer, and a
small explicit queue (or serial decode/inference for the first baseline).
Increase one dimension at a time only if the resource ledger shows stable
headroom and no quality, determinism, or failure regressions. Keep FFmpeg
parallelism and model batch size as separate knobs. Any future concurrency
claim must report host identity, process topology, queue/batch settings,
decoder/model versions, peak resident/unified memory, swap/compression,
throughput and latency percentiles, and thermal/power observations when
available.

## NOT_OBSERVED register

- SigLIP load success, processor execution, model dtype, parameter count as
  represented at runtime, representation dimension, and output finiteness.
- PyTorch/Transformers/tokenizers/SentencePiece/Pillow/safetensors/native
  dependency closure, Python 3.11.9 compatibility, and package license closure.
- CPU inference latency/throughput, MPS latency/throughput, MPS operator
  support/fallback behavior, CPU↔MPS transfer overhead, or determinism.
- Peak resident/unified memory, allocator high-water marks, memory pressure,
  compression, swap, thermal throttling, power, and background-process impact.
- FFmpeg/ffprobe resolution in the intended sandbox, codec decode throughput,
  pixel conversion cost, decoder buffer footprint, or decode/model overlap.
- Safe concurrency envelope, queue depth, batch-size limit, failure/retry
  behavior, and end-to-end indexing/query resource use.
- Linux bwrap/Python boundary and no-egress behavior. The M5 Pro macOS host
  cannot establish the frozen Linux execution prerequisite.

## Bounded measurement questions for a separately authorized experiment

1. On an eligible, contract-compliant host, can the frozen local SigLIP bundle
   load with `local_files_only=True`, `HF_HUB_OFFLINE=1`, and no network while
   emitting the expected finite representation and recorded runtime identity?
2. For an identical small synthetic frame set, what are CPU-only p50/p95
   inference latency, throughput, peak RSS/unified memory, and output digest
   under batch sizes 1 and a predeclared small batch?
3. On the M5 Pro only as a separate macOS optimization experiment, does MPS
   change latency/throughput or peak unified memory, and are any operators
   unsupported or falling back to CPU? Record all fallback and transfer
   evidence; do not extrapolate it to Linux Gate-0 readiness.
4. With decoder and model combined, what one-producer/one-consumer queue depth
   avoids starvation without increasing peak memory, and how does one versus
   two FFmpeg workers affect decode throughput and model latency?
5. At what bounded concurrency does memory pressure, swap/compression,
   thermal throttling, failure rate, or determinism change? Stop at the first
   predeclared resource limit and preserve the failed attempt as evidence.
6. Which exact runtime/dependency lock and FFmpeg/ffprobe paths can satisfy
   the required Python 3.11.9 Linux sandbox, independently of this macOS
   staging host?

## Verdict

`RESOURCE_MODEL_READY_FOR_BOUNDED_MEASUREMENT_PLAN` — the M5 Pro/24 GB host is
useful for a separately scoped CPU-first versus MPS-second resource experiment,
but it cannot establish the frozen Linux Gate-0 prerequisite. Acquisition
metadata is exact and sufficient to bind the later experiment; runtime
footprint, decode behavior, embeddings, MPS behavior, and safe concurrency
remain `NOT_OBSERVED` and must not be presented as measured.

## Checks and candidate changes

- Preflight tuple recorded before substantive inspection.
- Read-only metadata inspection used `git show fd72fe2:<path>`; the model was
  not loaded.
- Host inventory commands were read-only; no package or media operation was
  performed.
- Candidate files changed: this lane memo only.
