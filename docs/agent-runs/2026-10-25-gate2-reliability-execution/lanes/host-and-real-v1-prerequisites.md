# Lane — Host Identity, Runtime, Lease Facts, and Real-V1 Prerequisites (G2.1.3/G2.1.4/G2.2.2)

**Lane:** `g2-env-recon` (READ-ONLY; no src/tests/schemas/production writes). **Date:** 2026-10-25 (Europe/Istanbul).
**Worktree:** `.gate2-worktrees/g2-reliability-20261025`; branch `implementation/g2-reliability-workloads-20261025`; HEAD `fe2e5352a284f0ce39012eb42f062cd3a47681e2`; `git status --porcelain` empty at capture.
**Scope:** host/runtime facts, v5 lease verdict, stdlib measurement capability, and a NOT-EXECUTED prerequisite checklist for G2.2.2. No benchmark, install, download, or network access was performed.

## 1. Host identity (MEASURED on this host; exact commands + output)

```
sw_vers            → ProductName: macOS  ProductVersion: 27.0.1  BuildVersion: 26A434
uname -a           → Darwin Yusuf-MacBook-Pro.local 27.0.0 ... RELEASE_ARM64_T6050 arm64
sysctl -n machdep.cpu.brand_string → Apple M5 Pro
sysctl -n hw.ncpu  → 15      sysctl -n hw.physicalcpu → 15     sysctl -n hw.logicalcpu → 15
sysctl -n hw.memsize → 25769803776   (bytes = 24 GiB exactly)
df -h .            → /dev/disk3s5 926Gi size, 725Gi used, 163Gi avail, 82%, mounted /System/Volumes/Data
stat -f "%T" .     → "/"  (macOS stat format quirk; mount is authoritative)
mount              → /dev/disk3s5 on /System/Volumes/Data (apfs, local, journaled, nobrowse, protect, root data)
python os.statvfs('.') → f_frsize=4096, f_bavail=42623625 blocks ∴ 174,586,368,000 bytes (~162.6 GiB) avail
```

- **CPU:** Apple M5 Pro, 15 cores (physical = logical = 15; no SMT accounting observed) — `MEASURED`.
- **RAM:** 25,769,803,776 bytes (24 GiB) — `MEASURED`.
- **Storage target:** APFS volume `/System/Volumes/Data`; worktree + home are on it; ~163 GiB available. Free space will drift with concurrent work — record `statvfs` per run, do not hardcode.
- **NOT_OBSERVED:** sustained thermal/power state, memory pressure, APFS defragmentation state, and any other host's capacity. The earlier GitHub-only readiness audit recorded host facts as `NOT_OBSERVED` (`docs/agent-runs/2026-10-25-four-gate-first-wave/gate2-readiness.md:21`); this lane supersedes that only for *this* host.
- Not run: `python .agents/skills/.../preflight.py --json` — the script is absent from this worktree (`PREFLIGHT_NOT_PRESENT_IN_WORKTREE`) and the parent checkout is out of scope. Status: `NOT_OBSERVED`.

## 2. Runtime environment (MEASURED)

```
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -VV
→ Python 3.14.9 (main, Oct 21 2026, 06:02:15) [Clang 21.0.0 (clang-2100.3.34.2)]
sys.implementation.name → cpython ; version_info → (3,14,9,'final',0) ; platform → macOS-27.0.1 arm64
pytest --version → pytest 8.3.3
```

| Package | State |
|---|---|
| `numpy` | 2.5.3 importable |
| `PIL` (Pillow) | 12.3.0 importable |
| `jsonschema` | 4.26.0 importable |
| `psutil` | **NOT_IMPORTABLE** (`ModuleNotFoundError: No module named 'psutil'`) — no per-child RSS sampling |
| stdlib: `time`, `resource`, `tracemalloc`, `os`, `statistics`, `hashlib` | all importable |
| `time.get_clock_info('perf_counter')` | `mach_absolute_time()`, monotonic=True, adjustable=False, resolution=4.166666666666666e-08 s (~41.7 ns) |

## 3. Resource policy v5 — exact governing lines (file: `docs/portfolio/portfolio-v1/resource-policy-v5.yaml`)

- **`HEAVY_CPU`** — lines 73–77: `policy: ADAPTIVE_MEASURED_LEASE`, `initial_max_concurrent: 2`, `calibration_target_max_concurrent: 3`, `fallback_max_concurrent: 1`.
- **`LIGHTWEIGHT_CPU_TEST`** — lines 70–72: `policy: ADAPTIVE_READY_WORK`, `fixed_quota: false` (no lease needed for light tests).
- `FFMPEG_HEAVY` lines 78–83 (not this lane); `MODEL_MPS` lines 84–89 (`model_download_for_calibration_authorized: false`); `MIXED_HEAVY` lines 90–91 (`CALIBRATE_SEPARATELY`); `ENV_ADMIN` lines 92–94 (serialized, max 1).
- **Calibration rule** — v5:73–77 above; protocol restatement `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md:25`: HEAVY_CPU/FFMPEG “begin at two concurrent ordinary-development jobs, calibrate to three when stable/useful, and fail soft by resource class”.
- **Failure rule** — v5:96–100: `fail_soft_by_class: true`, `lower_only_affected_lease_class: true`, `globally_serialize_lightweight_work_on_heavy_failure: false`, `optimize_wall_clock_not_process_count: true`.
- **Machine binding** — `src/gate2/verify.py:186–221` (`_resource_policy_lease`) narrow-parses exactly the `HEAVY_CPU` block and requires it to equal the frozen projection (`verify.py:237–239`); `--help` shows no lease-acquisition command (`src/gate2/cli.py`, commands `decide`, `verify` only).

**Lease verdict:** a single bounded local synthetic measurement lane requires **one `HEAVY_CPU` lease slot**. **Concurrency of 2 is permitted** (`initial_max_concurrent: 2`), may calibrate to 3 only on measured stability, and must fall back to 1 on class failure without serializing lightweight work. No code-enforced lease broker exists in `src/`; v5 compliance is process/claim discipline, not a runtime token. Separately, the fixture spec itself caps logical concurrency at 1 (`src/gate2/workload.py:24` `"concurrency": (1, 1)`), so one runner process is the expected shape.

## 4. Stdlib-only measurement inputs (what is achievable, with caveats)

- **Process wall latency:** `time.perf_counter()` brackets; monotonic, non-adjustable, ~41.7 ns resolution — `MEASURED`.
- **Peak RSS of a child:** `resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss`. Probe (child allocating 50 MiB) returned `66158592` → **units are BYTES on macOS**. Caveat: it is the max over *all reaped children* since process start, not per-child; isolate one child per measurement or subtract a baseline. Probe `ru_utime=0.0141`, `ru_stime=0.0145`.
- **CPU time:** `ru_utime`/`ru_stime` seconds (float) and `os.times()` `children_user`/`children_system`; observed granularity ~0.01 s (clock tick), so sub-10 ms attribution is unreliable.
- **On-disk artifact bytes:** `os.stat().st_size` (apparent) and `st_blocks*512` (allocated); APFS clone/compression/CoW can make these diverge — record both. Volume headroom via `os.statvfs`.
- **fsync durability:** `os.fsync(fd)` exists; on APFS plain `fsync` does not guarantee full hardware flush, and stdlib exposes no `F_FULLFSYNC` wrapper — a "durable" claim beyond process-level flush stays `NOT_OBSERVED`.
- **`tracemalloc`:** Python-allocator peaks only; **not** a substitute for process RSS.
- **`statistics`:** `median`/`quantiles` available; p95 must be stated as a chosen quantile convention, never implied.
- **Identity:** `hashlib.sha256` over canonical bytes (repo already digests with `gate0.identity.digest_json`, used by `src/gate2/measure.py:146`).
- **First-touch/cache effects:** first read of newly written files pays APFS page-cache fills; cold vs warm must be labeled explicitly, not averaged together.
- **`psutil` absent:** no sampling of intermediate RSS; the only RSS primitive is the child-max above.

## 5. Real V1 workload (G2.2.2) — prerequisite checklist, **NOT EXECUTED**

G2.2.2 is gated: `[D: G2.1 + accepted exact source/runtime/host; A]` (`docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:165`), where `A` = fresh explicit authorization for the specified media/model/host (`WBS:22`). Concrete existing media-prerequisite list: `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-readiness.md:29–30`.

- [ ] **Authorized source inventory:** owner-designated, already-local, **nonprotected** excerpts with explicit stream + digest + separate candidate/attempt output dirs; source remains immutable (`gate3-readiness.md:29`). Inventory content itself is `NOT_OBSERVED` — do not invent counts/minutes/bytes/codec mix (`gate2-readiness.md:19–20`).
- [ ] **Immutable source identity / no-follow / digest:** `SourceSnapshotStore` + `_open_regular_nofollow` (`src/vip_fvs/source_snapshot.py:206`, `:234`, `:279`); no-follow/digest proof policy (`WBS:34`, `G3.1.1 WBS:194`). Byte mutation of source is forbidden (`WBS:166`).
- [ ] **Host + storage target:** this host (§1) plus an isolated run directory on `/System/Volumes/Data`; re-record `statvfs` at run start; never write into source directories.
- [ ] **V1 model/representation provenance frozen:** `google/siglip-base-patch16-224`, revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, weights SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, processor digest `4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980`, preprocessing digest `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a`, 768-D float32/L2, SemanticSpace ID `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a` (`docs/migrations/siglip2-post-completion/11_V1_TO_V2_BASE_RUNBOOK.md:15`; also `03_V1_BASELINE_SNAPSHOT.md:13`, `26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md:26`). Local bundle directory exists (778 MB, revision dir present) but **has not been re-hashed** — digest match is `NOT_OBSERVED`.
- [ ] **Explicit approval gate:** fresh `A` authorization for the exact media/model/host/read-write envelope; real protected/archive work needs separate approval (`WBS:34`, `gate2-readiness.md:13`). Not granted by any checkbox or by this lane.
- [ ] **Until then, all of these remain `NOT_OBSERVED`:** archive counts/minutes/bytes, codec/container/VFR mix, cold/warm ingest and query latency, index disk growth, peak RSS on real workload, interruption/restart/recovery outcome, throughput/queue saturation, MPS capacity (`gate2-readiness.md:19–28`).

## 6. Proposed minimal deterministic instrumentation contract (design only, NOT implemented)

Existing substrate to reuse rather than duplicate: `Measurement`/`MeasurementSet`/`NOT_OBSERVED` (`src/gate2/measure.py`, blob `c8d68e019d7b4340346f02162fd2e0cc8c7c936d`) and schema `schemas/gate2/measurement.json` (`gate2.measurement.v1`, requires `metric_id/unit/value/evidence_class/derivation`, or `status=NOT_OBSERVED` + reason). No measurement runner exists today: `gate2.cli` has only `decide`/`verify`; `gate2.workload.generate()` is library-only; `src/gate2/protocol.py` (consumed blob contract) is **absent** from this worktree.

| metric_id | unit | derivation | state |
|---|---|---|---|
| `run.wall_latency` | `s` | `perf_counter()` end−start around one `generate()`/dispatch cycle | measurable now |
| `process.peak_rss` | `bytes` | `getrusage(RUSAGE_CHILDREN).ru_maxrss` with one isolated child | measurable now (macOS bytes) |
| `process.cpu_user`, `process.cpu_system` | `s` | `ru_utime`/`ru_stime` of the isolated child | measurable now (~10 ms floor) |
| `artifact.bytes_apparent`, `artifact.bytes_allocated` | `bytes` | Σ`st_size`, Σ`st_blocks*512` over run dir | measurable now (label APFS divergence) |
| `fsync.latency` | `s` | `perf_counter()` around `os.fsync` on the receipt file | measurable now, durability caveat §4 |
| `workload.fixture_digest` | `sha256` | `SyntheticFixture.fixture_digest` (`src/gate2/workload.py:120–126`) | deterministic identity |
| `workload.config_digest` | `sha256` | `WorkloadSpec.config_digest` (64-hex, `workload.py:24`) | deterministic identity |
| `run.spec` / repetitions | — | ≥2 identical-spec repetitions so `MeasurementSet.summarize` reports a distribution (`measure.py:121–138`) | required for p50/p95 shape |
| `archive.ingest_throughput`, `archive.index_growth`, `archive.cold_query_p50`, `archive.warm_query_p95`, `recovery.restart_outcome` | — | — | **`NOT_OBSERVED`** (real-archive dependent, §5) |

Rules: (a) identity digests are deterministic; timing/RSS are environment observations and must never be presented as reproducible identity; (b) every emitted set carries `host_identity` + `evidence_state` and is digest-bound (`measure.py:140–146`); (c) a metric with no observation is emitted via `Measurement.not_observed` with a reason, never a zero or a guessed value; (d) the runner is not to be written in this lane.

## HANDOFF

- File: `docs/agent-runs/2026-10-25-gate2-reliability-execution/lanes/host-and-real-v1-prerequisites.md` (read-only lane; only this file written).
- Host: Apple M5 Pro / 15 cores / 24 GiB RAM / macOS 27.0.1 arm64 / APFS `disk3s5` 926 GiB with ~163 GiB free.
- Lease verdict: one bounded synthetic lane = 1× `HEAVY_CPU`; v5 allows concurrency 2 (calibrate 3, fallback 1); no code-enforced lease broker exists.
- Stdlib measurement: **sufficient** for wall latency, child peak RSS, CPU time, artifact bytes, fsync timing, digests; insufficient for per-child RSS sampling (`psutil` absent) and full `F_FULLFSYNC` durability.
- G2.2.2 remains NOT_EXECUTED: needs explicit `A` authorization + frozen source inventory + re-verified V1 SigLIP Base digests; all archive facts stay `NOT_OBSERVED`.
