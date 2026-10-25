# Gate-2 Reliability Execution Report — executed synthetic workload (G2.1.3 / G2.1.4 / G2.2.1)

- Instance: `VIP-GATE2-RELIABILITY-EXECUTION`
- Goal: `VIP-20261025-G2-MEASURED-RELIABILITY`
- Date: 2026-10-25 (Europe/Istanbul)
- Branch: `implementation/g2-reliability-workloads-20261025`
- Base / expected main: `fe2e5352a284f0ce39012eb42f062cd3a47681e2` (`origin/main`, verified)
- Code + repair head: `4453430a9be0edd21d89ccaa389bd662f48219f6`
- Evidence runs recorded at head `4453430a9be0edd21d89ccaa389bd662f48219f6` with clean worktree
- Backup `backup/OWNER-DO-NOT-MODIFY-main-20261024-17edacbe` (`17edacbe…`) never touched

> Headline: a bounded, reproducible generated workload was **actually executed**
> against the local filesystem, including the fixture's preregistered
> interruption and a fresh-instance resume from the persisted journal.
> All preregistered bounds were met by the existing simple design, so the
> same-run disposition is **BR-1** ("the simpler design met every
> preregistered bound") and **no additional architecture is justified**.
> Archive, model, provider, and production behaviour remain **NOT_OBSERVED**.

> **ERRATUM — G-12 (2026-10-25).** The §3B measured-value table, the §3B
> derived bullets, the final column of the §4 table, the §4 payload ratio,
> fixture-cost range and bound margin, the §3A preview-invocation fixture-digest
> scope, the §5 RED-phase evidence-class caveat and regression count, the §2
> identity-digest "by construction" scope, and the §10 artifact-payload bytes were
> derived from an earlier invocation whose bundle was never committed (the §2 and §5
> items are scope/wording clarifications, not transcribed numbers). They are corrected
> in place below from the
> committed digest-bound carriers: `evidence/run-v2/receipt.json`,
> `evidence/run-v2-confirmation/receipt.json`, and the nine raw
> `evidence/*.raw.json` carriers per run, all 28 files verifying against
> `evidence/BUNDLE_MANIFEST.json`. Every superseded value is preserved verbatim
> in the "original (superseded) values" tables below and in
> `docs/agent-runs/2026-10-25-g2-12-receipt-report-reconciliation/G2_12_RECEIPT_REPORT_RECONCILIATION.md`,
> which holds the full before/after discrepancy matrix, the per-number
> derivation and units, the root-cause analysis, and the new CI check
> `tests/gate2/integration/test_report_receipt_reconciliation.py`. Evidence
> files, receipts, preregistrations, and the decision block embedded in each
> receipt (`receipt.json → decision`, digest `b80c9ec5…`) were not modified.
> Scope is unchanged: local synthetic apparatus observations only.
>
> **Do not quote a superseded value as a measurement.** Carrier/receipt values
> are the only quotable numbers.

## 1. What was executed

Exact commands (worktree `.gate2-worktrees/g2-reliability-20261025`,
interpreter `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`,
CPython 3.14.9, pytest 8.3.3):

```bash
# canonical evidence run (records identity + observations for this commit)
PYTHONPATH=src:experiments:scripts .venv/bin/python -m gate2.cli run \
  --out docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/run-v2 \
  --expect-head 4453430a9be0edd21d89ccaa389bd662f48219f6 \
  --discard-artifacts

# independent confirmation invocation (separate process, same frozen inputs)
PYTHONPATH=src:experiments:scripts .venv/bin/python -m gate2.cli run \
  --out docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/run-v2-confirmation \
  --expect-head 4453430a9be0edd21d89ccaa389bd662f48219f6 \
  --discard-artifacts

# behavioral + regression verification
PYTHONPATH=src:experiments:scripts .venv/bin/python -m pytest \
  tests/gate2/integration/test_synthetic_run_execution.py -q      # 7 passed
PYTHONPATH=src:experiments:scripts .venv/bin/python -m pytest tests/gate2 -q  # 829 passed (pre-G-12 suite)
```

Frozen workload input (inside `src/gate2/runner.py`, no invented archive
statistics):

```json
{
  "workload_id": "gate2-synthetic-scale-v2",
  "config_id": "gate2-synthetic-config-20261025-v2",
  "seed": 20261025,
  "dimensions": {"jobs": 6, "stages": 4, "artifact_bytes": 65536,
                  "cost_units": 400, "fault_position": 2,
                  "concurrency": 1, "repetitions": 3},
  "artifact_bytes_total": 1572864,
  "interruption": "after_side_effect_before_completion",
  "fault_schedule": [[0, 2, 2], [1, 3, 2], [2, 1, 2]]
}
```

Identity digests (stable across code/host changes by construction for the v2
runner — `gate2.runner._configuration()` contains workload semantics only, not
the base commit; the earlier baseline lane's `WorkloadSpec.config_digest` did
embed `base_sha`, so this stability claim is scoped to the frozen v2
configuration):

```
config_digest        a2e3e050ee6663d6259f12eae2c23e9c201537e7d239c3468067ea6461c283fb
workload_digest      ccb38bfd2b1a46a3df51cd56b1186b753b7ee938073bcb3785b3dd5b329abcf7
fixture_digest       b5a8391774e428686cfeab55be5c33d2ebd8bde1500076b48528ef307a14fe4b
fault_schedule_digest (preregistration) + preregistration digest in receipt.json
```

## 2. Measurement environment (G2.1.4)

| Fact | Value |
| --- | --- |
| Host | Apple M5 Pro, 15 cores (15 logical), 24 GiB RAM (`25,769,803,776` B) |
| OS | macOS 27.0.1 build 26A434, Darwin 27.0.0 arm64 |
| Storage | APFS `/dev/disk3s5` on `/System/Volumes/Data`, 926 GiB total, ~163 GiB free |
| Runtime | CPython 3.14.9, pytest 8.3.3, numpy 2.5.3, Pillow 12.3.0, jsonschema 4.26.0 |
| Measurement primitives | `time.perf_counter_ns` (mach_absolute_time, monotonic), `resource.getrusage(RUSAGE_SELF).ru_maxrss` (bytes on macOS), `os.stat` apparent + `st_blocks*512` allocated, `statistics.median` |
| Resource class | 1 × `HEAVY_CPU` slot, concurrency 1 per `resource-policy-v5.yaml` (adaptive lease 2→3, not consumed by a single bounded lane) |
| Isolation | dedicated git worktree; no network; no media, model, provider, or protected archive access |
| Not importable | `psutil` (absent); no `F_FULLFSYNC` in stdlib ⇒ hardware flush stronger than `fsync` is NOT_OBSERVED |

## 3. Evidence classification (kept separate on purpose)

**A. Generated fixture properties** (deterministic, reproducible identity):
6 jobs × 4 stages × 65,536 B = 1,572,864 B payload; per-stage synthetic work
`cost_units × (stage_index+1)` = 400/800/1200/1600 hash iterations; fault
schedule `[[0,2,2],[1,3,2],[2,1,2]]`; fixture digest identical across the three
repetitions of each committed run and across both committed runs (the earlier
private-preview invocations are not part of the committed bundle and are
**NOT_OBSERVED** here).

**B. Actually measured local synthetic-run results (MEASURED, this host only)** —
**corrected 2026-10-25 from the committed carriers (G-12; see the erratum banner
and `docs/agent-runs/2026-10-25-g2-12-receipt-report-reconciliation/`)**. Values
are `evidence/run-v2/receipt.json`; values in parentheses are the independent
`run-v2-confirmation` invocation:

| Metric | Unit | run-v2 values (median) | confirmation values (median) | Bound |
| --- | --- | --- | --- | --- |
| `fixture_generation_wall_time` | ms | 178.02525, 173.118959, 174.831208 (174.83) | 173.872375, 170.37925, 172.724417 (172.72) | 30000 |
| `stage_execution_wall_time` | ms | 8.662125, 5.844167, 5.757084 (5.84) | 6.122415, 5.615254, 5.444832 (5.62) | 30000 |
| `restart_recovery_wall_time` | ms | 11.472125, 5.746333, 10.42075 (10.42) | 8.461917, 5.449, 10.253209 (8.46) | 30000 |
| `peak_rss_bytes` | bytes | 42,532,864 | 44,433,408 | 200,000,000 |
| `disk_space_growth_bytes` | bytes (apparent) | 1,579,263 ×3 (1,581,056 allocated; 25 files) | 1,579,263 ×3 (same) | 8,000,000 |
| `artifact_integrity_mismatches` | artifacts | 0, 0, 0 | 0, 0, 0 | 0 |
| `restart_duplicate_writes` | writes | 0, 0, 0 | 0, 0, 0 | 0 |
| `restart_idempotent_replays` | applications | 1, 1, 1 | 1, 1, 1 | 24 |
| `repeatability_digest_mismatches` | digests | 0 | 0 | 0 |

Original (superseded) §3B values — preserved verbatim for audit history. These
values are **not** in the committed carriers, are not traceable to
`evidence/run-v2*/`, and must not be quoted. See
`docs/agent-runs/2026-10-25-g2-12-receipt-report-reconciliation/G2_12_RECEIPT_REPORT_RECONCILIATION.md`
for every superseded → carrier value pair.

| Metric | Unit | run-v2 values (median) | confirmation values (median) | Bound |
| --- | --- | --- | --- | --- |
| `fixture_generation_wall_time` | ms | 187.3550, 185.3045, 186.3842 (186.38) | 181.5020, 181.5604, 177.8449 (181.50) | 30000 |
| `stage_execution_wall_time` | ms | 8.0790, 6.2807, 7.0960 (7.096) | 6.7047, 6.0439, 6.0935 (6.094) | 30000 |
| `restart_recovery_wall_time` | ms | 9.3874, 6.0862, 11.3645 (9.387) | 8.5380, 6.0218, 10.9440 (8.538) | 30000 |
| `peak_rss_bytes` | bytes | 42,762,240 | 42,352,640 | 200,000,000 |
| `disk_space_growth_bytes` | bytes | 1,579,263 ×3 | 1,579,263 ×3 | 8,000,000 |
| `artifact_integrity_mismatches` | artifacts | 0, 0, 0 | 0, 0, 0 | 0 |
| `restart_duplicate_writes` | writes | 0, 0, 0 | 0, 0, 0 | 0 |
| `restart_idempotent_replays` | applications | 1, 1, 1 | 1, 1, 1 | 24 |
| `repeatability_digest_mismatches` | digests | 0 | 0 | 0 |

Derived run observations (descriptive, not identity; recomputed from the raw
carriers and receipts, with the exact formula and aggregation semantics recorded
in the reconciliation document):

- Job completion: 6/6 jobs, 24/24 stages per repetition, 0 failure outcomes.
- Stage throughput: 2,770.68 / 4,106.66 / 4,168.78 stages·s⁻¹ (per repetition,
  run-v2); confirmation 3,920.02 / 4,274.07 / 4,407.85 stages·s⁻¹. Formula:
  24 completed stages ÷ per-repetition busy time; the 1,572,864 B payload is per
  repetition, not per run.
- Artifact write throughput: 181,579,462.31 / 269,133,992.92 / 273,204,976.69
  B·s⁻¹ = 181.58 / 269.13 / 273.20 MB·s⁻¹ at MB = 10⁶ bytes (per repetition,
  run-v2); confirmation 256.90 / 280.11 / 288.87 MB·s⁻¹. Native B·s⁻¹ is given
  so the unit basis is unambiguous.
- Stage latency distribution (all repetitions): n=75, min 0.044917 ms, median
  0.210167 ms, max 2.93025 ms (run-v2); confirmation n=75, min 0.045875 ms,
  median 0.215041 ms, max 0.654708 ms. The min and max are pooled extremes over
  the 75 stage applications; the median is `statistics.median` of the three
  per-repetition medians (`derived_observations.stage_latency_ms_all`), not a
  pooled 75-sample median.
- Process RSS before run 42,401,792 B → peak 42,532,864 B (growth 131,072 B =
  128 KiB; run-v2). Confirmation: 44,318,720 B → 44,433,408 B (growth 114,688 B
  = 112 KiB). The "before" baseline is the interpreter plus the in-memory
  fixture, not the workload alone.
- Disk growth 1,579,263 B (apparent) = 1,572,864 B payload (24 × 65,536 B) +
  6,399 B of journal for **one repetition** (48 fsynced records: one per stage
  application start and completion). Three separate 6,399 B journals exist, one
  per repetition; the measured `disk_space_growth_bytes` metric is per
  repetition.

- Interruption/recovery: every repetition interrupted after the durable
  artifact write and before the completion record, then resumed in a fresh
  executor that rebuilt state from the journal only: `recovered_stages=1`,
  `idempotent_replays=1`, `duplicate_writes=0`, `repairs=0`.
- Persisted-artifact integrity: 72/72 artifacts re-hashed against the journal,
  0 mismatches; deliberate tamper test flips one byte and is detected
  (`tests/gate2/integration/test_synthetic_run_execution.py::test_integrity_verification_detects_tampered_artifacts`).
- Repeatability: fixture digest, workload digest, config digest, fault schedule,
  preregistration digest, artifact manifest, and decision digest are identical
  between the two independent invocations; only observation-bearing fields
  (timings, RSS, timestamps, `receipt_digest`) differ.
- Fault-class API: the executed run's own observed facts were evaluated through
  the existing `gate2.faults.inject` API — `H_INTERRUPTED_RECOVERY` with
  `interruption_observed=true`, `recovery_swallowed=false` → `PASS` /
  `BLOCKED_PREREQUISITE` / `false_success=false`, and
  `E_REPEATED_IDEMPOTENCY_KEY` with the observed second application of the
  interrupted stage → `PASS` / `EQUAL_NO_MUTATION`; both capability
  `HARNESSED`, payload digests recorded in `receipt["fault_injection"]`, and
  required by self-verification.

**C. Real archive / model / production observations — NOT_OBSERVED.** No
archive count/length/codec/bytes, no SigLIP2 inference, no provider call, no
protected media, no production throughput, no hardware-flush durability.
These are declared explicitly in `receipt["not_observed"]` and asserted by
`test_real_scale_evidence_remains_not_observed`.

## 4. Baseline vs final

The historical `metrics-003` bundle (base `17edacbe…`) and the current-base
reproduction lane (commit `47bf2f2be`, pre-change code, same test host) give the
"before" side; both committed runs above give the "after" side.

| Observation | historical `metrics-003` @ `17edacbe` | baseline @ `fe2e5352` (2 invocations) | final @ `4453430a9` (2 invocations) |
| --- | --- | --- | --- |
| fixture generation (ms) | 0.135, 0.101041 (median 0.1180) | 0.1328 / 0.1238 | 174.83 / 172.72 (medians) |
| restart recovery (ms) | 1.097417, 1.026208 (median 1.0618) | 1.2985 / 1.1369 | 10.42 / 8.46 (medians) |
| duplicate applications | 1.0, 1.0 | 1.0, 1.0 | 1.0, 1.0 |
| peak RSS (bytes) | NOT_OBSERVED | 27,066,368 | 42,532,864 / 44,433,408 |
| disk growth | NOT_OBSERVED | NOT_OBSERVED | 1,579,263 B (apparent; 1,581,056 B allocated) |
| throughput | NOT_OBSERVED | NOT_OBSERVED | 2,770.68–4,168.78 stages·s⁻¹; 181.58–273.20 MB·s⁻¹ (run-v2); 3,920.02–4,407.85 stages·s⁻¹; 256.90–288.87 MB·s⁻¹ (confirmation) |
| decision | BR-7 (missing carrier) | BR-7 | BR-1 |

Original (superseded) §4 values — preserved verbatim for audit history; the
"final" column below is the generation that was **not** in the committed
bundle and must not be quoted:

| Observation | historical `metrics-003` @ `17edacbe` | baseline @ `fe2e5352` | final @ `4453430a9` (as originally reported) |
| --- | --- | --- | --- |
| fixture generation (ms) | 0.135, 0.101041 (median 0.1180) | 0.1328 / 0.1238 | 186.38 / 181.50 |
| restart recovery (ms) | 1.097417, 1.026208 (median 1.0618) | 1.2985 / 1.1369 | 9.387 / 8.538 |
| duplicate applications | 1.0, 1.0 | 1.0, 1.0 | 1.0, 1.0 |
| peak RSS (bytes) | NOT_OBSERVED | 27,066,368 | 42,762,240 / 42,352,640 |
| disk growth | NOT_OBSERVED | NOT_OBSERVED | 1,579,263 B |
| throughput | NOT_OBSERVED | NOT_OBSERVED | 3.0–3.8 k stages/s; 195–250 MB/s |
| decision | BR-7 (missing carrier) | BR-7 | BR-1 |

Interpretation: the historical numbers are **not comparable** to the new run —
they measure a 4-job × 3-stage × 64 B workload through the in-memory adapter,
while the new run executes a 6 × 4 × 65,536 B workload (**2,048× more payload**:
768 B historical vs 1,572,864 B per repetition) against the real filesystem with
a durable journal. The larger fixture generation cost (~170.4–178.0 ms observed;
medians 172.72 / 174.83 ms) is the Python-level byte generation for 1.5 MiB per
repetition (4.5 MiB total across the three repetitions), not an execution
bottleneck, and both bounds (30 s) are met by >168× margin (fixture generation
30,000 / 178.02525 = 168.5×; stage execution 3,463× and restart recovery
2,615×). Peak RSS is dominated by the CPython interpreter baseline. Nothing in
these observations indicates a capacity, latency, durability, concurrency,
recovery-time, amplification, or observability deficit at this bounded scale.

**Two distinct comparability properties were proven deliberately:**

1. fixture-generation code is byte-identical to the historical runner: recomputing
   the historical spec with the historical config digest reproduces historical
   `fixture_digest 5f78830b…` and `workload_digest 94046d37…` exactly (baseline lane memo);
2. the new runner's fixture identity is **base/host independent**, so the same
   frozen workload re-executed after a code change produces the same
   `fixture_digest b5a83917…` and artifact manifest (verified above and by
   `test_repeated_runs_reproduce_identity_but_not_wall_clock`).

## 5. Bugs and defects

| ID | Severity | Finding | Action |
| --- | --- | --- | --- |
| D1 | medium (provenance) | Shipped `metrics-003` evidence is bound to `base_sha 17edacbe…` while Gate-2 code under test is `fe2e5352…`; no test noticed. | Fixed structurally: `gate2 run --expect-head` refuses a stale base before any measurement, and every receipt records `head_sha`, `head_tree`, `merge_base_origin_main`, `worktree_clean`, and a `src/gate2/*.py` `source_digest`. New evidence is bound to `4453430a9`. |
| D2a | low (test efficacy) | `tests/gate2/unit/test_workload.py` asserted a literal equals itself. | Replaced with a real assertion that the generated fixture preserves accepted F01/C04/E05 identity. |
| D2b | low (test efficacy) | `tests/gate2/integration/test_recovery_apparatus.py` asserted a literal equals itself. | Replaced with real `RecoveryBinding` validation: accepted F01 digest accepted; uppercase/truncated variants rejected. |
| D4 | cosmetic | `src/gate2/recovery.py` said "must be a lowercase SHA-256 digest" for fields that legitimately accept 40-hex git SHA-1 identities. | Refusal text now names the accepted digest forms. |
| D3 | informational | `MECHANISM_BY_CLASS` cannot ever reach cache / vector-persistence / drive-materialization / proxy-lifecycle mechanisms (C1/C7 map to no mechanism), so those mechanism names are structurally unreachable at BR-8. | Reported only. Not edited: changing the decision contract is a product/spec decision for the owner, and no measured deficit exists. |
| D5 | informational | `experiments/gate2_evidence_rebuild.py` has an unused `MEASURED_METRICS` path. | Reported only. Out of the Gate-2 ownership scope (`experiments/`), and the historical bundle must stay untouched. |

TDD evidence for the new capability: `tests/gate2/integration/test_synthetic_run_execution.py`
was written against a signature-only stub and failed 7/7 with
`NotImplementedError: gate2.runner.execute_and_emit is not implemented`
(behavioral RED), then passed after implementation (GREEN). **Evidence-class
caveat (G-12):** that RED phase is process narration — the stub was never
committed (`git show 4e77c9da4^:src/gate2/runner.py` does not exist) and the
string appears only in this report — so it is not independently verifiable from
repository history and is not cited here as committed evidence. Regression:
`pytest tests/gate2 -q` → 829 passed (815 pre-existing + 14 new: 7 in
`test_synthetic_run_execution.py` plus 7 in
`test_synthetic_run_evidence_bundle.py`). That is the count at this commit; the
suite is **837 passed** after the 8 G-12 reconciliation tests in
`test_report_receipt_reconciliation.py` were added.

## 6. VERIFIED_NO_CHANGE outcomes

- `src/gate2/workload.py`, `src/gate2/faults.py`, `src/gate2/decision.py`,
  `src/gate2/verify.py`, `src/gate2/measure.py`, `src/gate2/preregistration.py`:
  no behavioural change; all existing suites pass unmodified.
- `src/gate2/recovery.py`: only the refusal message text changed; the
  checkpoint/harness semantics are byte-for-byte equivalent (all recovery
  suites pass).
- `experiments/gate2_evidence_rebuild.py` and the checked-in historical bundle
  `.orchestration/remaining-work/runs/H3-F03/measurement/metrics-003`: untouched;
  `tests/gate2/integration/test_scale_restart_decision.py` still replays the
  historical BR-7 disposition.
- No Gate 0/1/3 production file, shared resource-policy contract, WBS file, or
  backup path was modified.
- No Redis, ANN, queue, cache, checkpoint subsystem, or orchestration layer was
  added.

## 7. Architecture decision

Measured evidence at this bounded synthetic scale shows no crossing of any
preregistered bound (all nine metrics are within bounds with wide margin), no
duplicate canonical writes, no integrity mismatch, and deterministic restart
identity. The existing simple design (generator + durable journal + fail-closed
resume + decision engine) is sufficient. Per the mission's "measure first,
implement only mechanisms that are demonstrably required", **no additional
architecture is justified**, and BR-1 is the correct disposition.

Limits of that conclusion: it is synthetic, single-host, single-process,
filesystem-journal evidence. It is not evidence about protected archive scale,
concurrent operator load, model inference, storage hardware durability, or
production failure modes. BR-1 here must not be promoted to a Gate-2 acceptance
or production claim.

## 8. WBS mapping (recommendation; the integration controller owns the WBS file)

- **G2.1.3** Representative workload profile — partially satisfied for the
  synthetic profile: frozen dimensions, identity digests, fault schedule,
  interruption/recovery/repeatability workload definitions, and a declared
  metric/measurement contract are now recorded and executable. Real archive
  counts/lengths/codecs/storage/operator concurrency remain NOT_OBSERVED and
  require owner-provided inventory. Recommend `PARTIAL`, not `[x]`.
- **G2.1.4** Measurement environment — satisfied for this host: exact hardware,
  OS, storage, interpreter, measurement primitives, resource class, isolation,
  and synthetic-vs-authentic separation are recorded in the receipts and this
  report.
- **G2.2.1** Synthetic baseline execution — satisfied: bounded generated
  workloads and interruptions were actually executed; latency, throughput,
  space growth, restart identity, and integrity were recorded at a
  base-bound commit, with an independent confirmation invocation and a
  CI-checkable bundle test. Recommend `[x]` once the integration controller
  reviews the exact commit.
- **G2.2.2 / G2.2.3** remain untouched (`A` authorization and real
  source/model bindings absent).
- **G2.3.x / G2.4.x** remain untouched: no deficit was observed, so no failure
  attribution, mechanism fix, or reliability acceptance decision is supported
  by evidence.

## 9. Real V1 prerequisites still required (NOT executed)

1. Fresh explicit `A` authorization for a bounded real workload.
2. Owner-designated, already-local, non-protected source inventory.
3. Immutable no-follow source binding with digests
   (`src/vip_fvs/source_snapshot.py`).
4. Frozen V1 provenance bound to `google/siglip-base-patch16-224` revision
   `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, weights SHA-256
   `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`,
   processor digest `4806b21b…`, preprocessing digest `d11ccb80…`,
   SemanticSpace `3840a0f4…`; the local 778 MB bundle exists but was not
   re-hashed, so digest match is NOT_OBSERVED.
5. Accepted runtime/host declaration and a bounded protected-source execution
   window under resource-policy v5 leases.

## 10. Evidence location

Committed, digest-pinned and CI-verifiable:

- `docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/run-v2/`
  — `preregistration.json`, `receipt.json`, nine `evidence/*.raw.json`
  carriers, three `repetitions/rep-*/journal.jsonl` (48 fsynced records each).
- `docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/run-v2-confirmation/`
  — independent invocation of the same frozen workload.
- `docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/BUNDLE_MANIFEST.json`
  — sha256 of every committed evidence file plus both runs' identity digests.
- `tests/gate2/integration/test_synthetic_run_evidence_bundle.py` — verifies the
  committed bundle (self-verification status, carrier hashes/values, repetition
  coverage, cross-invocation identity equality, journal completeness/order,
  BR-1 disposition, NOT_OBSERVED scopes).
- Lane memos: `lanes/host-and-real-v1-prerequisites.md`,
  `lanes/existing-execution-paths.md`, `lanes/baseline-current-base.md`.

Artifact payload bytes (72 stage payload writes × 64 KiB = 4,718,592 B ≈ 4.5 MiB
in total across the three repetitions; 1.5 MiB per repetition) were verified
in-run and then discarded to keep the repository compact; the journals and
artifact manifest preserve the digests that were verified.

## 11. Next READY tasks

1. Integration-controller review of commit `4453430a9` as the G2.2.1 baseline
   (no Gate-2 promotion implied).
2. Owner decision on D3 (`MECHANISM_BY_CLASS` unreachable mechanisms) — spec
   question, no code change justified by measurement.
3. Maintainer cleanup of D5 in `experiments/gate2_evidence_rebuild.py`
   (separate lane; historical evidence untouched).
4. Prepare the bounded real V1 workload packet (authorization + inventory +
   provenance binding) without executing protected sources.
5. Optional cheap scale-up of the *same* frozen workload dimensions
   (e.g. `jobs 20`, `artifact_bytes 1_000_000`, still ≤ 8 MB bound) only if an
   owner wants a second synthetic point; current evidence does not require it.
