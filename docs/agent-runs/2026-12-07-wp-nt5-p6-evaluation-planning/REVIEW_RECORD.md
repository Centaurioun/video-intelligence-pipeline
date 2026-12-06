# Six-Cycle Iterative Refinement Record — Task 073 (`NT5-P6` Evaluation Readiness)

**Task:** `VIP07-WP-NT5-P6-EVALUATION-ARCHITECTURE-AND-EXECUTABLE-PLAN-073`  
**Base:** `d8b0d238e23332f2c5526270bab858dc168d9c94`  
**Pinned Workbench Snapshot:** `dataset_workbench_research` @ `ddc591f7e2179c1b5b81607f2c4796833615b686`

## Six-Cycle Summary
1. **Cycle 1 (Workbench Crosswalk):** Inspected `schema.py`, `splitting.py`, `dedup.py`, `consensus.py`, `review_ingest.py`, `curation.py`, `export_eg2.py` at `ddc591f7e2179c1b5b81607f2c4796833615b686`. Selected Alternative B (thin adaptation into `src/vip_fvs/eval_contracts.py` + `eval_partitions.py`) over direct `experiments/` import or full reimplementation.
2. **Cycle 2 (Evaluation Unit & Timebase):** Unified `POINT` and `VIDEO_WINDOW` under `MovementInstanceUnit` with rational `Fraction(timebase_num, timebase_den)` and half-open `[start_pts, end_pts)` native-PTS intervals.
3. **Cycle 3 (Partitions & Leakage):** Defined all 5 partitions (`Primary group-disjoint`, `Performer-confound`, `Background-confound`, `Temporal`, `Duplicate sanity check`) with `relation_components` lineage and fail-closed `UNKNOWN_GROUP` quarantine.
4. **Cycle 4 (Judgment Governance):** Separated `Track E` (exploratory AI-assisted) from `Track C` (human gold) and enforced `NOT_OBSERVED` as an observation status distinct from `IRRELEVANT`.
5. **Cycle 5 (Metrics & Toy Verification):** Specified exact formulas, zero-denominator `NOT_OBSERVED` rules, original-rank preservation with `UNKNOWN`, and verified numerical toy examples (`P@5`, `PooledRecall@5`, `MRR`, `DCG@5`, `judgment_coverage@5`).
6. **Cycle 6 (Scope & P1 Hold Compliance):** Verified `0` production/test source changes, `0` model loads, `0` real dataset access, and documented `F73-01..F73-03` in the Deferred P1 Architectural Review Appendix without modifying `NT5-P1`.
