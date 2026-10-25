# Independent recompute — Gate-2 reliability report vs committed evidence

Lane: independent verification (read-only; only this memo written).
Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g2-receipt-reconciliation-20261025`
Branch: `docs/g2-receipt-reconciliation-20261025`
Base HEAD: `078fd6f4b25cc1f684b16e249700e241b79cbe1c`

**STATUS: FAIL.** The committed bundle is intact (28/28 manifest files OK; 46/46
receipt carrier rows OK), but the narrative report's §3B table and derived
observations do **not** match the committed carriers/receipts. The report's
timing, RSS, throughput, latency, payload-ratio, test-count and payload-total
claims are wrong (details below). The carrier/receipt ground truth is internally
consistent and its derived values reproduce exactly from `src/gate2/runner.py`.

**Target revision.** All line numbers and quoted report values are from the
committed report at `HEAD` (`078fd6f4b25cc1f684b16e249700e241b79cbe1c`). While
this lane ran, a different actor modified the working-tree copy of that report
(an in-progress G-12 erratum, +117/−28 lines); this lane did not touch it and
did not audit the uncommitted correction.

## Verification commands run

```sh
# manifest: sha256 + byte count for all 28 listed files, and receipt-row cross-check
python3 - <<'PY'  # (script over BUNDLE_MANIFEST.json / receipt.json / *.raw.json)
PY

# per-repetition recomputation + median/derived aggregation
python3 - <<'PY'  # (script over both receipt.json files)
PY

# report lines inspected
sed -n '60,70p;95,120p;148,166p;190,198p;280,292p' \
  docs/agent-runs/2026-10-25-gate2-reliability-execution/gate2-reliability-execution-report.md

# test count and suite
grep -c "^def test_" tests/gate2/integration/test_synthetic_run_execution.py
grep -c "^def test_" tests/gate2/integration/test_synthetic_run_evidence_bundle.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
  -m pytest tests/gate2 -q -p no:cacheprovider
# -> 829 passed in 24.23s

# provenance
git log --all --oneline -- docs/agent-runs/2026-10-25-gate2-reliability-execution/
git show 214833828:.../gate2-reliability-execution-report.md
git show 53d8a3c1d:.../gate2-reliability-execution-report.md
git show <rev>:.../evidence/run-v2/receipt.json
git log --all -S '187.3550' -- '*.raw.json' '**/receipt.json'   # no hits
git log --all --oneline -S '42,762,240' -- .                  # only report/docs hits
```

## 1. Bundle manifest

`BUNDLE_MANIFEST.json` lists 14 files per bundle (9 raw carriers +
`preregistration.json` + `receipt.json` + 3 journals) for each of `run-v2` and
`run-v2-confirmation` = **28 files**. Recomputed SHA-256 and byte length:
**28 OK / 0 BAD**.

Receipt-row check (metric_id, repetition, value, unit, carrier_sha256 against
the raw carrier JSON): **23/23 rows OK in run-v2, 23/23 in run-v2-confirmation
(46/46 total), 0 bad rows.**

Identity fields in both `receipt.json` (`workload_identity`) and
`BUNDLE_MANIFEST.json` agree; report lines 66–68 agree with both:

| digest | value | status |
| --- | --- | --- |
| config_digest | `a2e3e050ee6663d6259f12eae2c23e9c201537e7d239c3468067ea6461c283fb` | CORRECT |
| workload_digest | `ccb38bfd2b1a46a3df51cd56b1186b753b7ee938073bcb3785b3dd5b329abcf7` | CORRECT |
| fixture_digest | `b5a8391774e428686cfeab55be5c33d2ebd8bde1500076b48528ef307a14fe4b` | CORRECT |
| fault_schedule_digest | `db283f36d3210c190db2981eb997261f5925f6afee52cc6a3e4a7dc3f2c3548e` | matches manifest/receipt |
| preregistration digest | `f4e04e1c2204ff3c14f2cab6830514625559d95331ba1360ae89d055caea67e1` | matches manifest/receipt |
| decision_digest / disposition | `b80c9ec5f3214abc28fa1f5ea84a8fcb6135abec05e0a54fa06770d60dc87859` / `BR-1` | matches manifest/receipt |

Frozen dimensions (both runs, receipt `workload_identity.dimensions`): jobs=6,
stages=4, artifact_bytes=65536, repetitions=3, concurrency=1, cost_units=400,
seed=20261025; `artifact_bytes_total`=1,572,864; fault schedule
`[[0,2,2],[1,3,2],[2,1,2]]`.

## 2. Recomputation from receipt.json + raw carriers

Times are milliseconds at stored float precision; "median" for a metric is
`statistics.median` of the three per-repetition values (the report's parenthetical
medians are this statistic). Throughput is recomputed from unrounded inputs.
RSS is a single process-level observation per run (not per repetition).

### run-v2

| rep | fixture ms | stage_exec ms | restart ms | stage tp (stages/s) | write tp (B/s) | latency n | lat min | lat median | lat max |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 178.025250 | 8.662125 | 11.472125 | 2770.682714 | 181579462.31 | 25 | 0.127542 | 0.236167 | 2.930250 |
| 2 | 173.118959 | 5.844167 | 5.746333 | 4106.658828 | 269133992.92 | 25 | 0.061250 | 0.205916 | 0.593500 |
| 3 | 174.831208 | 5.757084 | 10.420750 | 4168.777110 | 273204976.69 | 25 | 0.044917 | 0.210167 | 0.552667 |
| **median** | **174.831208** | **5.844167** | **10.420750** | — | — | — | — | — | — |
| **derived all** | — | — | — | — | — | **75** | **0.044917** | **0.210167** | **2.930250** |

- `rss_before_bytes` = 42,401,792; `peak_rss_bytes` = 42,532,864.
  Difference = **131,072 B = 128 KiB**.
- Disk, every repetition: apparent 1,579,263 B; allocated 1,581,056 B; files 25.
  Decomposition: 24 artifacts × 65,536 = 1,572,864 B + journal 6,399 B =
  1,579,263 B (1,579,263 − 1,572,864 = 6,399). `journal.jsonl` = 6,399 B,
  48 records.

### run-v2-confirmation

| rep | fixture ms | stage_exec ms | restart ms | stage tp (stages/s) | write tp (B/s) | latency n | lat min | lat median | lat max |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 173.872375 | 6.122415 | 8.461917 | 3920.021756 | 256902545.81 | 25 | 0.050792 | 0.216417 | 0.654708 |
| 2 | 170.379250 | 5.615254 | 5.449000 | 4274.072019 | 280105583.83 | 25 | 0.045875 | 0.215041 | 0.484292 |
| 3 | 172.724417 | 5.444832 | 10.253209 | 4407.849498 | 288872824.73 | 25 | 0.052750 | 0.205333 | 0.508041 |
| **median** | **172.724417** | **5.615254** | **8.461917** | — | — | — | — | — | — |
| **derived all** | — | — | — | — | — | **75** | **0.045875** | **0.215041** | **0.654708** |

- `rss_before_bytes` = 44,318,720; `peak_rss_bytes` = 44,433,408.
  Difference = **114,688 B = 112 KiB**.
- Disk identical to run-v2: 1,579,263 apparent / 1,581,056 allocated / 25 files /
  6,399 B journal per repetition.

Other carrier values (both runs, all three reps): artifact integrity mismatches
= 0/0/0; restart duplicate writes = 0/0/0; restart idempotent replays = 1/1/1;
repeatability digest mismatches = 0 (single value).

## 3. Exact derivation semantics (`src/gate2/runner.py`)

- **stage_execution_wall_time (busy_ms)** = `sum(stage_latencies)` where
  `stage_latencies = partial_latencies + resumed.stage_latencies_ms`; that is a
  **25-sample** sum per repetition (24 completed stages + the one replayed
  stage), not 24 samples. Line 790–797.
- **stage_throughput** = `completed / (busy_ms / 1000.0)` with `completed = 24`
  (= 6 jobs × 4 stages). `24000 / busy_ms`. Line 797.
- **artifact_write_throughput** = `TOTAL_ARTIFACT_BYTES / (busy_ms / 1000.0)`,
  `TOTAL_ARTIFACT_BYTES = 1,572,864`. Line 799.
- **per-repetition stage latency** = n=25, `min`, `statistics.median`,
  `max` of the 25 stage latencies (line 846–850).
- **stage_latency_ms_all aggregate** (line 941–947):
  - `n = sum(item["stage_latency_ms"]["n"])` = 25+25+25 = **75**;
  - `min = min(per-rep mins)` = **0.044917**;
  - `max = max(per-rep maxes)` = **2.930250**;
  - `median = statistics.median([per-rep medians])` = median of
    `[0.236167, 0.205916, 0.210167]` = **0.210167**.
  - This is a **median of three per-repetition medians, NOT a pooled
    75-sample median.** The report's "median" implies the latter; the receipt
    implements the former.

Recomputation of stage/write throughput from `busy_ms` reproduces every receipt
float **exactly** for all six repetitions (e.g.
`24/(8.662125/1000) = 2770.682713537383`;
`1572864/(8.662125/1000) = 181579462.31438592`). The receipt's derived values are
correct under the implemented formula. Units: throughput in stages·s⁻¹ and
bytes·s⁻¹; latency in ms.

## 4. Payload ratio and totals

- Historical synthetic shape: 4 jobs × 3 stages × 64 B = **768 B** per run.
- Executed v2 shape: 6 × 4 × 65,536 B = **1,572,864 B** per repetition.
- Ratio = 1,572,864 / 768 = **2048×** (exact), not "≈819×".
- Artifacts per repetition = 24; per-repetition payload = 24 × 65,536 =
  1,572,864 B = **1.5 MiB**.
- Total payload across all three repetitions = 72 × 65,536 = 4,718,592 B =
  **4.5 MiB** (per run; both runs = 9.0 MiB). The report's line 286 conflates
  the per-repetition figure with the per-run figure.

## 5. Line-by-line audit

Convention: report values are quoted exactly; recomputed values come from
receipt/carriers. MB below means **10⁶ bytes**; MiB means **2²⁰ bytes**.

| line | report claim | recomputed | verdict |
| ---: | --- | --- | --- |
| 99 | run-v2 fixture 187.3550 / 185.3045 / 186.3842 (186.38); conf 181.5020 / 181.5604 / 177.8449 (181.50) | run-v2 178.025250 / 173.118959 / 174.831208 (median 174.831208); conf 173.872375 / 170.379250 / 172.724417 (median 172.724417) | **MISMATCH** |
| 100 | stage exec 8.0790 / 6.2807 / 7.0960 (7.096); conf 6.7047 / 6.0439 / 6.0935 (6.094) | 8.662125 / 5.844167 / 5.757084 (median 5.844167); conf 6.122415 / 5.615254 / 5.444832 (median 5.615254) | **MISMATCH** |
| 101 | restart 9.3874 / 6.0862 / 11.3645 (9.387); conf 8.5380 / 6.0218 / 10.9440 (8.538) | 11.472125 / 5.746333 / 10.420750 (median 10.420750); conf 8.461917 / 5.449000 / 10.253209 (median 8.461917) | **MISMATCH** |
| 102 | peak RSS 42,762,240 / 42,352,640 | 42,532,864 / 44,433,408 | **MISMATCH** |
| 103 | disk 1,579,263 ×3 / 1,579,263 ×3 | 1,579,263 ×3 both | CORRECT |
| 104 | integrity mismatches 0,0,0 / 0,0,0 | 0,0,0 both | CORRECT |
| 105 | duplicate writes 0,0,0 / 0,0,0 | 0,0,0 both | CORRECT |
| 106 | idempotent replays 1,1,1 / 1,1,1 | 1,1,1 both | CORRECT |
| 107 | repeatability mismatches 0 | 0 both | CORRECT |
| 112 | stage tp 2,971 / 3,821 / 3,382 | 2770.682714 / 4106.658828 / 4168.777110 | **MISMATCH** |
| 113 | write tp 194.7 / 250.4 / 221.7 MB·s⁻¹ | 181,579,462.31 / 269,133,992.92 / 273,204,976.69 B/s = **181.579 / 269.134 / 273.205 MB/s** (10⁶) = **173.168 / 256.666 / 260.549 MiB/s** (2²⁰) | **MISMATCH** under either convention |
| 114 | n=75, min ≈0.46, median ≈0.24, max ≈0.92 ms | n=75; min **0.044917**, median **0.210167**, max **2.930250** (run-v2). Confirmation: 75 / **0.045875** / **0.215041** / **0.654708**. Per rep — run-v2: (0.127542,0.236167,2.930250), (0.061250,0.205916,0.593500), (0.044917,0.210167,0.552667); conf: (0.050792,0.216417,0.654708), (0.045875,0.215041,0.484292), (0.052750,0.205333,0.508041) | **MISMATCH** (n CORRECT only) |
| 115 | RSS 42,647,552 → 42,762,240, growth ≈112 KiB | 42,401,792 → 42,532,864, growth **131,072 B = 128 KiB** (confirmation growth is 114,688 B = 112 KiB, but that is a different run) | **MISMATCH** |
| 116 | 1,579,263 = 1,572,864 + 6,399 (3 × 48 fsynced records) | equation correct per repetition: 1,572,864 + 6,399 = 1,579,263; but 6,399 B is **one** journal × 48 records; three journals total **19,197 B** (3 × 6,399), not 6,399 | equation **CORRECT**; "(3 × 48)" annotation **MISMATCH** |
| 151 | fixture hist 0.135, 0.101041 (0.1180); baseline 0.1328/0.1238; final 186.38/181.50 | historical and baseline correct (hist median 0.1180205; baseline medians 0.1328335/0.1238335); final **174.831208/172.724417** | historical/baseline CORRECT; **final MISMATCH** |
| 152 | restart hist 1.097417, 1.026208 (1.0618); baseline 1.2985/1.1369; final 9.387/8.538 | historical/baseline correct (median 1.0618125; 1.2985415/1.1369165); final **10.420750/8.461917** | historical/baseline CORRECT; **final MISMATCH** |
| 153 | duplicate apps 1.0,1.0 / 1.0,1.0 / 1.0,1.0 | historical [1.0,1.0], baseline 1.0/1.0, final 1.0/1.0 | CORRECT |
| 154 | peak RSS NOT_OBSERVED / 27,066,368 / 42,762,240 / 42,352,640 | historical NOT_OBSERVED; baseline 27,066,368; final **42,532,864 / 44,433,408** | historical/baseline CORRECT; **final MISMATCH** |
| 155 | disk growth NOT_OBSERVED / NOT_OBSERVED / 1,579,263 B | same | CORRECT |
| 156 | throughput 3.0–3.8 k stages/s; 195–250 MB/s | stages 2770.68–4407.85 stages/s (**2.77–4.41 k** over six reps; run-v2 2.77–4.17 k); write 181.579–288.873 MB/s (10⁶) / 173.168–275.491 MiB/s (2²⁰) | **MISMATCH** |
| 157 | decision BR-7 / BR-7 / BR-1 | historical metrics-003 = BR-7; baseline memo = BR-7; both v2 receipts = BR-1 | CORRECT |
| 161 | ≈819× more payload | **2048×** (1,572,864 / 768) | **MISMATCH** |
| 163 | fixture generation cost ~181–186 ms | six observed fixtures **170.379250–178.025250 ms**; medians 174.831208 / 172.724417 | **MISMATCH** |
| 164 | both 30 s bounds met by >160× margin | worst-case fixture margin 30000/178.02525 = **168.52×**; medians 171.59×/173.69× | CORRECT (still >160×; numbers are conservative, not derived from 181–186) |
| 194 | `828 passed (815 pre-existing + 13 new)` | `829 passed in 24.23s`; new test functions = 7+7 = **14**; 829−14 = 815 pre-existing | **MISMATCH** (829/14, not 828/13) |
| 286 | "72 × 64 KiB per run ≈ 1.5 MiB" | 72 × 65,536 = 4,718,592 B = **4.5 MiB per run** (24 × 64 KiB = 1.5 MiB is per *repetition*) | **MISMATCH** |

## 6. Test-count evidence

- `tests/gate2/integration/test_synthetic_run_execution.py`: **7** test functions.
- `tests/gate2/integration/test_synthetic_run_evidence_bundle.py`: **7** test functions.
- `pytest tests/gate2 -q -p no:cacheprovider`: **829 passed** (24.23 s), exit 0.
- Both files were introduced/updated by the execution commits (`214833828`,
  `4453430a9`), so the new count is 14, and 829 − 14 = 815 pre-existing. The
  report's "828 (815 + 13)" is internally inconsistent with its own command
  block, which shows 829.

## 7. Git provenance of the report numbers

- The report was touched by exactly two commits: `214833828` (publish executed
  evidence) and `53d8a3c1d` (rebind evidence to the current code head).
- At `214833828`, report values matched that commit's evidence (fixture
  168.0605 / 174.087208 / 168.042792 ms).
- At `53d8a3c1d`, the evidence was replaced with the current carriers (fixture
  178.02525 / 173.118959 / 174.831208 ms), while the report was rewritten to
  187.3550 / 185.3045 / 186.3842 ms, peak 42,762,240, restart 9.3874, stage
  8.0790, etc. These values are **not present in any committed carrier at
  `53d8a3c1d` or later**: `git log --all -S '187.3550' -- '*.raw.json'
  '**/receipt.json'` returns no commits. They are, however, mutually consistent
  with the report's own wrong stage time
  (`1572864/(8.0790/1000) = 194.68e6 B/s`; `24/(8.0790/1000) = 2970.7 stages/s`),
  i.e. they came from a run/render whose raw evidence was never committed.
- `73f2af2bb` later documents the same disagreement (`G2_1_3_GAP_REGISTER.md`
  G-12; `lanes/independent-verification.md`) but adds no carriers and does not
  fix the report.
- Conclusion: **the report's §3B/§4 numbers are not derivable from any
  committed evidence.** The committed carrier/receipt values are the
  authoritative record.

## 8. Limitations

- The **pooled 75-sample median is not reconstructible** from the committed
  data: the receipt stores only per-repetition n/min/median/max, and no raw
  per-stage latency carrier exists. What is verifiable is the implemented
  semantics (median of the three per-repetition medians) and the aggregate
  min/max. Thus line 114 can be checked against the implemented aggregate, but a
  true pooled median cannot be recomputed and would not equal 0.210167 in
  general.
- RSS is a single process-lifetime observation per run; `rss_before_bytes` exists
  only in `derived_observations` (no carrier), and the peak carrier has one row
  per run. RSS differences are therefore single observations, not repetitions.
- Disk "apparent_bytes" is filesystem-dependent; the numbers here are the
  recorded observations, not a portable expectation. The journal byte count was
  confirmed from the files themselves (6,399 B / 48 records).
- MB/MiB: the report says "MB" without defining it; both conventions are given
  above, and neither matches the report's numbers.
- This audit read the 28 files by hash and parsed the receipts/carriers; it did
  not re-execute the workload (which would produce new wall-clock/RSS values and
  is outside this read-only lane).
