# Gate-0 D1–D8 (+D9) Adjudication Memo — DRAFT

- **Lane:** `contract-trace` — read-only contract-analysis lane (Task 1 of `docs/superpowers/plans/2026-10-25-g0-schema-closure-and-generated-media-boundary.md`).
- **Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g0-schema-media-closure-20261025`
- **Branch:** `implementation/g0-schema-media-closure-20261025`
- **Adjudication base SHA:** `a2e9886e060fc5d5a221db7e5ee7beb14e744fac` (PR #166 `d50bc631a` + PR #168 plan doc).
- **Lane HEAD at memo write:** `6ef7d11b1f768b7e69b13cfc8f18cf35fd11cce4` (Lead Task-0 evidence commit `6ef7d11b1`; parent `8adcd228f` = `.gitignore` restoration; see D9).
- **Date:** 2026-10-25 (Europe/Istanbul).
- **Status of this memo:** `ADJUDICATED (Owner Q1–Q4 answered; §4.5)` — D1–D7 dispositions are recorded there; contract-owner authority gaps in §5 remain open and D8 stays blocked until they are resolved. `PROPOSED` = derivable strictly from frozen/approved-for-planning authority text; `DECISION_PENDING` = requires Owner (Q1–Q4) or contract-owner determination; `CONTRACT_GAP` = frozen authority does not settle the point (`NOT_FOUND` or self-contradictory).
- **Write scope:** this file only. No schema, producer, test, config, or git state was modified by this lane. The Lead owns commits (`AGENTS.md` §24–26, §45–46).

Authority used (with status):

| Authority | Status | Used for |
|---|---|---|
| `docs/superpowers/plans/2026-10-25-g0-schema-closure-and-generated-media-boundary.md` | approved direction (user-authorized schema reconciliation) | D1–D8 register, ownership, ordering |
| `docs/implementation-spec-v1.1.md` | `GATE0_SPEC_DRAFT — REVIEW REQUIRED; IMPLEMENTATION NOT APPROVED` (:3) | frozen field/enum/authority text |
| `docs/architecture/CANONICAL_CONTRACTS.md` | current architecture handoff | typed-domain + uncertainty vocabulary |
| `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` | frozen experiment constants | experiment semantics (untouched by D1–D8) |
| `docs/plans/2026-09-12-gate0-implementation.md` | approved-for-planning implementation plan | closed record shapes, T08 identities |
| `schemas/gate0/*`, `src/gate0/*`, `tests/gate0/*` | implementation artifacts, **not** authority | delta targets |

---

## 1. Evidence base and how to read it

### 1.1 Reproduced baseline (Lead, Task 0)

At `a2e9886e0`, ten-stage chain over disposable **generated** media (never source media).
Exact reproduced command (note: there is no `scripts/run-gate0.py`; the chain is driven by the
checked-in reproduction script, which builds disposable MP4s through
`tests/gate0/fixtures/generated-media/build_media_corpus.py`, executes
`python -m gate0.cli <stage>` for `prepare inventory split label preflight extract embed rank
evaluate report`, and then runs the checked-in verifier):

```
PA=/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python
cd <lane>; git checkout a2e9886e0
PYTHONPATH=src $PA docs/agent-runs/2026-10-25-g0-schema-closure/baseline_repro.py \
  --evidence-dir /tmp/g0_baseline_evidence
# equivalently, against a produced run directory <run_dir>:
PYTHONPATH=src $PA scripts/verify-gate0.py --schema-payloads --candidate-root <run_dir>
```

Observed: run chain reaches all ten stages; **report stage exit 20** (`BLOCKED_PREREQUISITE` → `NOT_RUN`, expected for fake embedding evidence); verifier **exit 30**; 13 artifacts.

| Artifact | `--schema-payloads` |
|---|---|
| `source_manifest.json` | FAIL |
| `discovery_authorizations.jsonl` | PASS |
| `policy_decisions.jsonl` | PASS |
| `split_manifest.json` | FAIL |
| `queries.jsonl` | PASS |
| `gold_events.jsonl` | FAIL |
| `window_judgments.jsonl` | PASS |
| `window_sample_manifest.jsonl` | FAIL |
| `run_manifest.json` | FAIL |
| `ranked_candidates.jsonl` | FAIL |
| `runtime_and_failure_ledger.json` | FAIL |
| `metrics.json` | FAIL |
| `gate_decision.md` | PASS |

Full pytest at `a2e9886e0`: **621 passed, 1 failed** — `tests/gate0/unit/test_evidence_seal.py::test_task15_has_no_successor_behavior_delta` (`.gitignore` blob drift; adjudicated as **D9**, not part of D1–D8).

Durable copies: `docs/agent-runs/2026-10-25-g0-schema-closure/evidence/task0-baseline-summary.json`, `docs/agent-runs/2026-10-25-g0-schema-closure/task0-baseline.md`, reproducer `docs/agent-runs/2026-10-25-g0-schema-closure/baseline_repro.py`.

### 1.2 Two observation limits that must not be over-claimed

1. **Payload-only validation.** `scripts/verify-gate0.py:63` validates JSONL records as `{"payload": <row.payload>}` (envelope elided), so **envelope drift is invisible** to `--schema-payloads`. The observed D1 error set is therefore narrower than the true schema drift (D1 `record_schema_version` item below is LATENT).
2. **Blocked-fake-embedding baseline.** `manifest["representations"] = []` in this baseline (embed stage blocked before publishing representation rows; rank then produced only the metadata floor: `ranked_candidates.jsonl` = 256 rows = 32 evaluation queries × 8 windows, zero semantic-arm candidates). Therefore **D5 representation-vocabulary drift and D1 semantic-arm payload drift are LATENT** (static trace below), not observed. A run with a representation-producing embed stage will expose additional failures. **"Fix the 8 observed failures ⇒ 13/13" is NOT established by this baseline**; it must be re-verified by a fully-instrumented chain (Lead handoff flag).
3. `baseline_summary.json` truncates each artifact's error array to 12 entries; `error_count` carries the true total.

This lane did not re-run the chain at the current lane HEAD (`6ef7d11b1`); the Task-0 evidence at `a2e9886e0` is the baseline of record. The only HEAD delta is `8adcd228f` (`.gitignore` bytes, D9), which cannot change artifact payloads; re-running closure at HEAD belongs to Task 7.

---

## 2. Adjudication summary

| ID | Artifact(s) | Primary class | Status | Change locus |
|---|---|---|---|---|
| D1 | `ranked_candidates.jsonl` (+ schema `ranked_candidates.json`) | CONTRACT_DELTA (producer emits duplicated coordinates, no `arm_id`/`window_id`/`revision_id`) + IMPLEMENTATION_DEFECT (schema lacks those fields; envelope `record_schema_version` const stale) | DECISION_PENDING (Q1 for arm representation; rest PROPOSED; plus `interval_ref` needs D8 matrix amendment) | schema + producer + config arm registry |
| D2 | `window_sample_manifest.jsonl` (+ schema) | CONTRACT_DELTA (producer emits only `sample_target`; technical windows duplicated into `run_manifest.windows`) + IMPLEMENTATION_DEFECT (no `typed_interval` union; non-canonical `coverage_status`; extra sample-target props) + CONTRACT_GAP (`source_frame_identity`/DTS/frame-index missing from §9.2 matrix while §5 demands them) | DECISION_PENDING (contract-owner) | schema + producer + run_manifest removal |
| D3 | `gold_events.jsonl` (+ schema) | CONTRACT_DELTA (gold_event record merges typed-interval fields; §9.2 gold_event matrix violated, §3:93–95 canonical separation violated) + IMPLEMENTATION_DEFECT (`uncertainty` shape `{lower,upper}:number` vs accepted producer/test `{start,end}:rational`) | PROPOSED (D3 split belongs with D2/D4 typed-interval decision) | schema + producer split |
| D4 | `gold_events.jsonl` (+ schema) | IMPLEMENTATION_DEFECT (schema enum = 4 legacy values; frozen canonical set = 8 SECTION 2 values; producer already emits canonical `SEMANTIC_SECONDS`) | PROPOSED | schema only |
| D5 | `run_manifest.json`, `runtime_and_failure_ledger.json` (+ schemas) | mixed: D5a artifact_type = IMPLEMENTATION_DEFECT; D5b representation vocabulary = IMPLEMENTATION_DEFECT; D5c ledger `decision/outcome` = CONTRACT_GAP (spec §7 vs §9.2 matrix conflict); D5d `blinding.reviewer_ids` = CONTRACT_DELTA; D5e ~30 root extension keys = DECISION_PENDING (Q3); D5f `schema_version` bump = consequence of Q3 | a,b,d PROPOSED; c DECISION_PENDING (contract-owner); e DECISION_PENDING (Q3) | schema + producer |
| D6 | `source_manifest.json`, `split_manifest.json` (+ schemas) | IMPLEMENTATION_DEFECT (schemas encode one-record envelopes; frozen authority assigns multi-record documents, producer already writes documents) | PROPOSED | schema only |
| D7 | `metrics.json` (+ schema) | IMPLEMENTATION_DEFECT (T08 metric identities contain literal dots; schema `$defs/id` pattern forbids dots; producer already emits frozen IDs) | PROPOSED — **do not rename producer metric IDs** | schema only |
| D8 | specification matrix sync | CONTRACT_DELTA (docs lag adjudicated contract) | BLOCKED until D1–D7 accepted | docs |
| D9 | `.gitignore` / evidence seal | UNDECIDED at baseline; **evidence restored** at `8adcd228f` and seal test passes at HEAD | DECISION_PENDING (Q4: retroactive confirmation) | git/config only |

No D1–D7 item touches experiment semantics (see each item's "Frozen values untouched").

---

## 3. Item adjudication

### D1 — Ranked-candidate identity and record-schema version

**Targets**
- Artifact: `ranked_candidates.jsonl`; schema `schemas/gate0/ranked_candidates.json`; producer `src/gate0/execution.py:409-534` (metadata arm payload `:440-470`, semantic arm payload `:495-528`, `_record("ranked_candidate", …)` `:461`/`:527`); envelope version source `src/gate0/contracts/types.py:18` (`SCHEMA_VERSIONS = {name: "gate0.v1" for name in ARTIFACT_TYPES}`); envelope writer `src/gate0/contracts/types.py:64-98` (`ArtifactEnvelope`, `:77` FIELDS, `:90` `create`).
- Registry: `schemas/gate0/registry.json:1-34` records `"ranked_candidates.jsonl": "ranked_candidates.json"` among exactly the 13 frozen filenames.

**Observed failure pointers (baseline, 256 rows → 256 errors)**
- `/payload` — `Additional properties are not allowed ('arm_id', 'end', 'input_artifact_refs', 'mapping_ref', 'origin', 'revision_id', 'start', 'time_base', 'window_id' were unexpected)`.
- LATENT (invisible to `--schema-payloads`): `/record_schema_version` — producer emits `"gate0.v1"` (`src/gate0/execution.py:137`; `src/gate0/contracts/types.py:18`) while `schemas/gate0/ranked_candidates.json:1` `#/properties/record_schema_version/const` = `"gate0.ranked_candidate.v1"` (an invented per-artifact version no frozen text authorizes). Semantic-arm rows would additionally show the same 9 unexpected keys (static trace `src/gate0/execution.py:508-526`), LATENT because no semantic candidates exist in this baseline.

**Authority trace**
- `docs/implementation-spec-v1.1.md:84` — `ranked_candidates.jsonl` row: *"Query/arm/window/representation, finite score, rank, total-order key, coverage/status."*
- `docs/implementation-spec-v1.1.md:306` (§9.2 normative): *"The following matrix is normative. Fields not listed are prohibited."* The `ranked_candidate` row (`:326`) permits exactly: `candidate_id S, query_id S, representation_id S, score O, score_status E, rank O, tie_key O, coverage_status E, gold_accessed B`.
- `docs/implementation-spec-v1.1.md:89-99` — canonical ownership: attempts/invocations → `run_manifest.json`; typed source relations → `source_manifest.json`; semantic typed intervals → `gold_events.jsonl`, technical windows/target intervals → `window_sample_manifest.jsonl`; *"No logical record is duplicated as an independent object in another file."* Hence `start/end/origin/time_base/mapping_ref/input_artifact_refs` do not belong on a ranked candidate.
- Plan register `docs/superpowers/plans/2026-10-25-g0-schema-closure-and-generated-media-boundary.md:36` (D1 row): *"Add exact `arm_id`, `window_id`, optional `interval_ref`; use the **governing record schema version**, not an invented duplicate interval"*.
- `docs/plans/2026-09-12-gate0-implementation.md:471-486` (§replay closed record): the run manifest schema is the sole closed serializer; artifact schema/record versions are `gate0.v1` family (`src/gate0/contracts/types.py:18`).

**Classification:** CONTRACT_DELTA (producer drift: duplicated coordinates, no arm/window identity) **+** IMPLEMENTATION_DEFECT (schema omits `arm_id`/`window_id`/`revision_id`, carries a non-governing `record_schema_version` const) **+** a narrow CONTRACT_GAP: optional `interval_ref` is not in the §9.2 matrix, so adding it requires the D8 matrix amendment (plan:36 deliberately decisioned it, but §9.2 says fields not listed are prohibited — reconcile in D8; `interval_id`-linked evidence already lives in `window_sample_manifest.jsonl`/`gold_events.jsonl`). Arm representation itself is **Q1**.

**Proposed minimal delta (before → after)**
- `#/properties/record_schema_version/const`: `"gate0.ranked_candidate.v1"` → `"gate0.v1"` (`types.py:18`; verify no frozen text pins per-artifact versions — `NOT_FOUND`; the other 12 schemas use the `gate0.*.v1` file-schema convention but record envelopes are `gate0.v1`).
- `#/properties/payload/required`: `[candidate_id, query_id, representation_id, score_status, coverage_status, gold_accessed]` → `[candidate_id, query_id, revision_id, window_id, arm_id, score_status, coverage_status, gold_accessed]`.
- `#/properties/payload/properties`: add `revision_id` (`#/$defs/id`), `window_id` (`#/$defs/id`), `arm_id` (`#/$defs/id`, constrained by the Q1 arm registry); make `representation_id` conditional: required when `arm_id` is the representation arm (Q1-A: `if arm_id == semantic-arm then require representation_id`), `ABSENT` for the metadata arm; add optional `interval_ref` **only after D8 amendment**.
- Remove from payload: `start`, `end`, `origin`, `time_base`, `mapping_ref`, `input_artifact_refs` (canonical in `window_sample_manifest.jsonl`/envelope `input_artifact_refs`).
- Producer (`execution.py:442-460`, `:508-526`): drop the six duplicated fields; add `revision_id`, `window_id`, `arm_id`; keep `candidate_id` opaque ID; keep `score`/`rank`/`tie_key`/`score_status`/`coverage_status`/`gold_accessed` exactly as-is (`score_status` FINITE row carries `score`+`rank`+`tie_key`; non-FINITE rows keep `ABSENT`).
- Typed example (metadata floor): `{"payload": {"candidate_id":"cand_x","query_id":"q_1","revision_id":"rev_a","window_id":"rev_a_window_0","arm_id":"metadata-floor","score_status":"FINITE","score":{"numerator":…}}}` — exact rational score preserved.

**Frozen experiment semantics untouched:** 24 positive + 8 absent queries; 2 FPS; 4 s half-open windows; T08 metric IDs; Hit@10 20/24; paired-lift 5/24; family 3/6; review isolation; rational uncertainty; source-native PTS. The `interval_ref` addition would not change matching (`§9.3` uses `gold_events.jsonl` + `window_sample_manifest.jsonl` mapping), but the D8 amendment is still required.

**Tests/goldens needing regeneration:** `tests/gate0/integration/test_verifier_payload_schema.py:64-73` (`AUDIT_VERIFIED_FAILURES` after closure), `:307-333` (assertion premise); `tests/gate0/unit/test_ranking.py:10-23` (rep fixture vocabulary is already canonical — stays); any fixture builder writing `ranked_candidate` rows in `tests/gate0/integration/test_synthetic_end_to_end.py` / `test_media_end_to_end.py` (targeted edits, not blanket replacement). No golden files exist under `tests/gate0/goldens` (none present at HEAD).

---

### D2 — Window/target sample manifest shape, typed-interval union, status vocabulary

**Targets**
- Artifact: `window_sample_manifest.jsonl`; schema `schemas/gate0/window_sample_manifest.json:1` (single-line); producer `src/gate0/temporal.py:62-160` (`SampleTarget` `:62-89`, `sample_target` id construction `:126`, status assignment `:93-160`), writer `src/gate0/execution.py:809-816`; consumers `src/gate0/execution.py:418` (`_window_rows`), `:869-889` (rank), `:955-976` (matching).
- Duplicate technical-window evidence: `src/gate0/execution.py:326-342` (`_window_evidence`) → `manifest["windows"]` (`:816`); authority says it is canonical in `window_sample_manifest.jsonl` (see trace), and `run_manifest.windows` is a forbidden extension (Q3).

**Observed failure pointers (32 rows → 64 errors)**
- `/payload` — `Additional properties are not allowed ('source_frame_identity', 'stream_index' were unexpected)` (×32).
- `/payload/coverage_status` — `'SUCCEEDED' is not one of ['PLANNED', 'SELECTED', 'FAILED', 'OMITTED', 'QUARANTINED', 'EMPTY']` (×32).
- `pts_status` observed `VALID` passes (producer's non-VALID vocabulary `MISSING_PTS`/`NO_COVERAGE`/`MIXED_TIME_BASE`/`MISSING_TIE_EVIDENCE`, `src/gate0/temporal.py:153-160`, would fail the frozen enum if exercised — latent).
- Schema has **no** `typed_interval` branch, so technical-window rows cannot be represented at all.

**Authority trace**
- `docs/implementation-spec-v1.1.md:321` (§9.2): `typed_interval` required fields — `interval_id S, revision_id S, stream_index I, time_domain E, origin R, start R, end R, endpoint_semantics E, time_base R, mapping_ref O, precision E, producer_attempt_id S, refinement_eligibility E`.
- `:322` — `sample_target` required fields — `target_id S, window_id S, interval_id S, tick I, target_offset R, selected_frame_id O, raw_pts O, normalized_pts O, decoder_ordinal O, presentation_order O, pts_status E, coverage_status E, duplicate_reason O`. (No `stream_index`, no `source_frame_identity`, no DTS/frame index.)
- `:89-99` (§3) — *"semantic typed intervals are canonical records in `gold_events.jsonl`, while technical windows and target intervals are canonical records in `window_sample_manifest.jsonl`"*; *"No logical record is duplicated as an independent object in another file."*
- `:331-335` (§9.2 enum namespace rule) — *"Required enum values are the namespaces in Section 2 plus `coverage_status` PLANNED/SELECTED/FAILED/OMITTED/QUARANTINED/EMPTY, `pts_status` VALID/MISSING/NON_MONOTONE/DISCONTINUOUS/OUT_OF_RANGE/WRONG_STREAM/AMBIGUOUS, and failure `event_type` … This matrix is the implementation contract; future machine-readable validators must encode it without widening it."*
- `docs/implementation-spec-v1.1.md:358` — *"Every planned target is exactly one of SELECTED, FAILED, OMITTED, or QUARANTINED."*
- `docs/superpowers/plans/2026-10-25-…md:37` (D2 row) — *"Closed union of `sample_target` and `typed_interval` with exact rational time-base and stable origin; align status vocabulary to actual approved canonical meanings"*.
- CONTRACT_GAP source: `docs/implementation-spec-v1.1.md:151-161` (§5 source-native PTS) — *"record decoder ordinal, presentation order, raw/normalized PTS, DTS/frame index, source-frame identity …"* — but §9.2 `:322` prohibits exactly those sample-target fields. Internal spec conflict, `NOT_FOUND` resolution. The plan's D2 row ("stable origin", "stream/time base") is closer to `typed_interval`, i.e. provenance moves to the typed-interval record.

**Classification:** CONTRACT_DELTA (producer: non-canonical raw statuses emitted; technical-window records not emitted; window evidence duplicated into `run_manifest.windows`) + IMPLEMENTATION_DEFECT (schema has no closed `oneOf` union; wrong status vocabularies; schema forbids the §5-mandated identity fields) + CONTRACT_GAP (`source_frame_identity`/DTS/frame-index placement between §5:154-161 and §9.2:322). **DECISION_PENDING** — the union/status part is derivable; the field placement needs contract-owner determination (recorded in §5 below, not Owner Q1–Q4).

**Proposed minimal delta**
- Schema: make the file a closed union of two record types — `record_type: "sample_target"` payload = §9.2:322 exactly; `record_type: "typed_interval"` payload = §9.2:321 exactly (`#/properties/payload` → `oneOf`, each `additionalProperties:false`; keep `record_schema_version` `gate0.v1`).
- `coverage_status` stays the frozen enum; producer maps `SUCCEEDED → SELECTED` for sampled targets and non-sampled planned targets to the matching canonical value (FAILED/OMITTED/QUARANTINED); `pts_status` maps `MISSING_PTS → MISSING`, `MIXED_TIME_BASE → AMBIGUOUS`, `NO_COVERAGE`/`MISSING_TIE_EVIDENCE` become canonical FAILED coverage with `duplicate_reason`/reason text (this mapping is an explicit producer status change — plan:101 requires explicit frozen-identity review + golden regeneration, not search/replace).
- Producer: emit one `typed_interval` row per technical window (`revision_id`, `stream_index`, `time_domain: "TECHNICAL_WINDOW"`, exact `origin/start/end`, `time_base`, `endpoint_semantics: "HALF_OPEN"`, `precision`, `producer_attempt_id`, `refinement_eligibility`) alongside `sample_target` rows; drop `stream_index`/`source_frame_identity` from sample-target payloads (move identity to the typed-interval row after the §5/§9.2 reconciliation adds an optional identity object); remove `manifest["windows"]` (`execution.py:816`, `_window_evidence` `:326-342`) and make `_window_rows` (`:418`) read the typed-interval rows from the artifact; `_target_counts` (`:307-320`) derives from canonical `coverage_status`.
- Typed example: `{"record_type":"typed_interval","payload":{"interval_id":"rev_a_window_0","revision_id":"rev_a","stream_index":0,"time_domain":"TECHNICAL_WINDOW","origin":{"numerator":0,"denominator":1},"start":{"numerator":0,"denominator":1},"end":{"numerator":4,"denominator":1},"endpoint_semantics":"HALF_OPEN","time_base":{"numerator":1,"denominator":90000},"precision":"frame","producer_attempt_id":"attempt_x","refinement_eligibility":"INELIGIBLE"}}`.

**Frozen semantics untouched:** 4 s half-open windows, 2 FPS target ticks, exact rational `target_offset`, source-native PTS (ffprobe-derived), target conservation (planned = SELECTED+FAILED+OMITTED+QUARANTINED), coverage denominators, Hit@10/paired-lift/family metrics. No schema/record change to gold grades or review isolation.

**Tests/goldens needing regeneration:** `tests/gate0/unit/test_temporal.py` (sample-target keys/status assertions), `tests/gate0/unit/test_split_labels.py` (gold/typed interval paths if gold split lands with D3), `tests/gate0/integration/test_verifier_payload_schema.py:64-73,307-333`, `tests/gate0/integration/test_media_end_to_end.py` (window evidence assertions), `tests/gate0/integration/test_synthetic_end_to_end.py:119-141`, `tests/gate0/unit/test_contract_validator.py` if sample-target validation is asserted. Targeted edits only.

---

### D3 — Gold-event uncertainty shape / typed-interval separation

**Targets**
- Artifact: `gold_events.jsonl`; schema `schemas/gate0/gold_events.json:1`; producer `src/gate0/labels.py:28-129` (`build_gold_events`, `_declared_uncertainty` `:73-84`, `_declared_time_domain` `:86-90`, payload assembly `:110-126`, `_record("gold_event", …)` `:128`); correlation with `gold_events.jsonl` consumer `src/gate0/execution.py:686-770` and matching `:944-976`.

**Observed failure pointers (48 rows → 192 errors = 4/row)**
- `/payload/uncertainty` — `Additional properties are not allowed ('end', 'start' were unexpected)`.
- `/payload/uncertainty` — `'lower' is a required property`.
- `/payload/uncertainty` — `'upper' is a required property`.
- Not an observed verifier error (schema currently declares these fields, so they validate): producer merges a `gold_event` assertion and its semantic `typed_interval` coordinates into one payload. `schemas/gate0/gold_events.json` payload requires `evidence_class/stream_index/time_domain/origin/start/end/time_base/endpoint_semantics/precision/producer_attempt_id/refinement_eligibility`, but §9.2 `gold_event` (`:319`) does not list them; they are §9.2 `typed_interval` fields (`:321`). Schema **and** producer therefore drift from the frozen record matrix; the verifier's payload check cannot see a drift both sides share. Static trace: `src/gate0/labels.py:110-126`.

**Authority trace**
- `docs/implementation-spec-v1.1.md:319` — `gold_event` required fields: `assertion_id S, interval_id S, query_id S, revision_id S, reviewer_id S, grade E, uncertainty O, rationale S, label_version S, review_status E, adjudication_ref O`. (`uncertainty` is optional and untyped there.)
- `:348-357` (§9.3) — *"Expand a gold interval [start,end) by its explicit exact uncertainty [u_start,u_end] to [start-u_start,end+u_end), then match …"*; *"Missing mapping, origin, time base, or uncertainty conversion yields INVALID_PROTOCOL, not zero."* So uncertainty must be two exact rationals, never floats.
- `:151-153` (§5) — *"compared to stream PTS by cross-multiplying integer rationals without binary floating point"*; `:307` (§9.2) — type suffix `R exact rational object`; `:299-301` (§9.1) — lowercase ASCII IDs/digests, required fields non-null unless `NOT_OBSERVED`.
- `docs/architecture/CANONICAL_CONTRACTS.md:50-61` — uncertainty is `known value` or `unknown` (never null-as-zero); `:91-98` typed interval half-open envelope.
- Plan register `docs/superpowers/plans/2026-10-25-…md:38` (D3 row) — *"Explicit optional rational `{start,end}`, never float conversion; missing certainty cannot yield real valid evaluation"*.
- Existing accepted implementation test (Wave-2 correction, pre-existing): `tests/gate0/unit/test_split_labels.py:113-129` asserts `payload["uncertainty"] == {"start": {num,den}, "end": {num,den}}`; `:132-139` accepts `lower/upper` input but re-normalizes to `{start,end}`. Producer `src/gate0/labels.py:73-84` already emits reduced exact-rational `{start,end}`. **The schema is the only artifact that violates this; the producer and the test already encode the accepted shape.**

**Classification:** IMPLEMENTATION_DEFECT (schema `uncertainty = {lower,upper}: number` + required, contradicts producer/test/plan; fix schema, producer already correct) **+** CONTRACT_DELTA on the record split (single merged record violates §9.2 gold_event matrix and §3:93–99 typed-interval ownership; producer/test must move semantic interval fields into `typed_interval` records in the same JSONL file). Status: the uncertainty fix is **PROPOSED**; the split is **PROPOSED** but coupled to D2/D4 and to the D8 matrix amendment decision (contract-owner), so its implementation is sequenced after Q1–Q3 + contract-owner determination.

**Proposed minimal delta**
- Schema `#/properties/payload/properties/uncertainty`: replace `{lower:number, upper:number, required:[lower,upper]}` with `{"type":"object","additionalProperties":false,"required":["start","end"],"properties":{"start":{"$ref":"#/$defs/rational"},"end":{"$ref":"#/$defs/rational"}}}`; remove `lower`/`upper`; do **not** require `uncertainty` (optional per §9.2; absent ⇒ §9.3 `INVALID_PROTOCOL` for affected query, never zero).
- Schema payload: move `stream_index/time_domain/origin/start/end/time_base/endpoint_semantics/precision/producer_attempt_id/refinement_eligibility` out of the `gold_event` branch into a `typed_interval` branch (same closed-union pattern as D2); add `evidence_class` only if D8 matrix amendment accepts it (matrix omits it → `NOT_FOUND`; evidence class is assertion-level per `AGENTS.md` §6, so it may legitimately live in the record; contract-owner decision).
- Keep `uncertainty` as `{start,end}` (the plan's naming) — do not invent `{u_start,u_end}` field names, since the accepted producer/test shape is `{start,end}`; the interval endpoints remain `start/end` on the typed-interval record. If contract-owner prefers disambiguated names, that is an explicit D8 amendment, not a silent rename.
- Producer change: emit two record types per assertion group — one `typed_interval` (`time_domain = SEMANTIC_SECONDS`, exact `origin/start/end`, `time_base`, `endpoint_semantics: HALF_OPEN`) and one `gold_event` (matrix fields + `interval_id` link). `build_gold_events` keeps grade-2/2-reviewer/adjudication invariants unchanged.

**Frozen semantics untouched:** exact rational uncertainty and time base (no float), half-open intersections, grade-2-only matching, `INVALID_PROTOCOL` for missing conversion, 24+8 query evaluation set, Hit@10 20/24, paired lift 5/24, family 3/6, T08 metric identity.

**Tests/goldens:** `tests/gate0/unit/test_split_labels.py:113-139` (already correct — no change unless split changes callable shape), `tests/gate0/integration/test_verifier_payload_schema.py:64-73,307-333`, `tests/gate0/integration/test_synthetic_end_to_end.py` (gold assertions), `tests/gate0/integration/test_media_end_to_end.py` (label stage).

---

### D4 — Gold time-domain enum

**Targets**
- Artifact `gold_events.jsonl`; schema `schemas/gate0/gold_events.json:1` `#/properties/payload/properties/time_domain/enum`; producer `src/gate0/labels.py:13-22` (canonical 8-value set), `:86-90` (`_declared_time_domain` default `SEMANTIC_SECONDS`, rejects non-canonical), emission `:113-126`.

**Observed failure pointer (×48)**
- `/payload/time_domain` — `'SEMANTIC_SECONDS' is not one of ['SOURCE_PTS', 'NORMALIZED_PTS', 'TIMELINE', 'TECHNICAL_WINDOW']`.

**Authority trace**
- `docs/implementation-spec-v1.1.md:331-334` — required enums are *"the namespaces in Section 2"*; Section 2 names the canonical eight typed time domains (`:45-51`): `SEMANTIC_SECONDS`, `TECHNICAL_WINDOW`, `MATCHED_OFFSET`, `SOURCE_PTS`, `SOURCE_FRAME`, `PROXY_TIME`, `TIMELINE_TIME`, `RENDERED_OUTPUT`.
- `docs/architecture/CANONICAL_CONTRACTS.md:91-112` (typed interval envelope; same eight namespaces, lower-case display form; source-PTS refinement is a distinct domain).
- `docs/implementation-spec-v1.1.md:185-196` — metric definitions block; time-domain names are not metric IDs (no rename pressure).
- Plan register `:39` (D4 row) — *"Use the canonical eight time-domain values; reject legacy alias unless a separately approved migration maps it exactly"*.

**Classification:** IMPLEMENTATION_DEFECT. Producer is already correct (`SEMANTIC_SECONDS` is canonical); schema enum is a stale 4-value subset. **PROPOSED.**

**Proposed minimal delta:** schema enum after: the eight Section-2 names exactly, in frozen order; no legacy aliases (`TIMELINE` etc. dropped, not mapped); optional `time_domain` remains required where §9.2 `typed_interval` requires it (`E`), and `gold_event` itself does not carry `time_domain` (moved per D3).

**Frozen semantics untouched:** eight typed coordinate domains remain distinct; no alias migration; source-native PTS untouched; no effect on scores (time domain is provenance, not arithmetic).

**Tests:** `tests/gate0/unit/test_split_labels.py:68-111` (`_declared_time_domain` canonical assertions already encode the 8 values — stays), `test_verifier_payload_schema.py:64-73,307-333`.

---

### D5 — Run-manifest / ledger closed vocabulary and extension keys

**Targets**
- Artifact `run_manifest.json`; schema `schemas/gate0/run_manifest.json` (root `:1-4`; `$defs/artifact_type` `:27-28`; `$defs/blinding` `:32`; `$defs/representation` `:33`; root required list line 2); producer `src/gate0/execution.py:620-663` (prepare manifest), `:709-720` (selected streams/media), `:796-880` (sandbox/preflight/rank), `:936-1032` (evaluate/repeat/frozen inputs).
- Artifact `runtime_and_failure_ledger.json`; schema `schemas/gate0/runtime_and_failure_ledger.json` (events `#/$defs/event`); producer `src/gate0/egress.py:28-70` (`Outcome`/egress record with `decision`/`outcome`); consumer `src/gate0/execution.py` report path.
- Artifact `gate_decision.md` (reviewer identities); schema none (markdown bytes checked by verifier).

D5 decomposes into five sub-items:

#### D5a artifact_type domain — IMPLEMENTATION_DEFECT, PROPOSED
- Observed: 54 errors across `/artifact_envelopes/{0..12}/artifact_type` and `/artifact_envelopes/{i}/input_artifact_refs/{j}/artifact_type`, pattern `'source_manifest.json' does not match '^[a-z0-9][a-z0-9_-]{0,127}$'` (and the other 12 filenames).
- Authority: `docs/implementation-spec-v1.1.md:63-71` (13 persisted files; `:68` *"Each file has one owner, one schema version, and a content digest"*) and `:75-87` (file/owner rows) — the 13 persisted filenames are the frozen artifact identities (`registry.json:1-34` repeats them); `:285-292` artifact-envelope fields include `artifact_type`; `src/gate0/contracts/types.py:12-17,56-58` — `ArtifactRef.artifact_type` is constrained to `ARTIFACT_TYPES` (filenames); producer `src/gate0/contracts/types.py:76-88` writes the filename. Envelope `input_artifact_refs` repeats the same domain.
- Classification: IMPLEMENTATION_DEFECT (schema `$defs/ref`/`envelope` use `$ref: id`; authority says filename set).
- Proposed delta: `#/$defs/artifact_type` = `{"enum": [<13 filenames in registry order>]}`; both `/artifact_envelopes/*/artifact_type` and `…/input_artifact_refs/*/artifact_type` `$ref` it. No schema/registry filename changes.
- Frozen semantics untouched: none touched (identity only).
- Tests: `tests/gate0/unit/test_schemas.py:52-74` (run-manifest references), `tests/gate1/unit/test_schemas.py:47` (registry↔schema consistency) — no change expected if enum mirrors registry.

#### D5b representation vocabulary — IMPLEMENTATION_DEFECT, PROPOSED
- Observed: **LATENT** (`manifest["representations"] = []` in the blocked-fake-embedding baseline). Static trace: schema `:33` enums `pooling ["mean","max","none"]`, `dtype ["float32","float64"]`, `normalization ["none","l2"]`, `metric ["cosine","euclidean"]`, `representation_status ["VALID","FAILED","ZERO_VECTOR","NON_FINITE"]`; producer `src/gate0/semantic.py:120-145` builds `pooling="MEAN_TARGET_SLOTS"`, `dtype="float64"`, `normalization="L2"`, `metric="COSINE"`, `representation_status="SUCCEEDED"`, `failure_reason` `ZERO_VECTOR`/`SAMPLE_FAILED`/`MISSING_PIXELS`, `accumulation_order="target_tick_ascending_serial"`; validator requires `pooling == "MEAN_TARGET_SLOTS"` and `accumulation_order == "target_tick_ascending_serial"` (`src/gate0/contracts/validator.py:285-298`); ranking unit fixtures use the same vocabulary (`tests/gate0/unit/test_ranking.py:10-23`).
- Authority: `docs/implementation-spec-v1.1.md:155-181` (frame vectors are *"L2-normalized, averaged per window, then normalized"*; non-finite/zero vectors remain status rows); `docs/plans/2026-09-12-gate0-implementation.md:426,471-486` representation record; plan register `:40` (D5 row) *"Match frozen artifact-type, representation and egress vocabulary"*; validator is implementation, not authority — but §9.2 row `space/representation` (`:325`) uses `E` namespaces and does not enumerate values, so the canonical values come from the approved plan/validator vocabulary. `NOT_FOUND` for a single frozen vocabulary list; the consistent implementation vocabulary (`MEAN_TARGET_SLOTS`, `float64`, `L2`, `COSINE`, `SUCCEEDED`) is the de-facto contract and is what D5 must encode.
- Classification: IMPLEMENTATION_DEFECT (schema drifted from the only coherent cross-artifact vocabulary; producer already canonical).
- Proposed delta: schema enums after: `pooling ["MEAN_TARGET_SLOTS"]` (+`"none"` only if a non-pooled representation exists — `NOT_FOUND`, do not widen), `dtype ["float64"]` (+`"float32"` only if frozen text names it — `NOT_FOUND`), `normalization ["L2"]`, `metric ["COSINE"]`, `representation_status ["SUCCEEDED","FAILED","ZERO_VECTOR","NON_FINITE"]`; add `accumulation_order` const `"target_tick_ascending_serial"`; keep `failure_reason` enum `["ZERO_VECTOR","SAMPLE_FAILED","MISSING_PIXELS"]` optional. Do **not** rename producer values (no frozen-identity rename of representation IDs; T08 metric IDs unaffected).
- Frozen semantics untouched: embedding identity/representation identity, L2 normalization, per-window mean pooling, unchanged scores. (Semantic-arm evidence remains `NOT_OBSERVED` in baseline — D5b verification requires a representation-producing chain.)
- Tests: `tests/gate0/unit/test_ranking.py` (stays), `tests/gate0/integration/test_media_end_to_end.py` (representation assertions), `test_synthetic_end_to_end.py:119-141`, `test_verifier_payload_schema.py:64-73`.

#### D5c runtime/failure ledger `decision`/`outcome` — CONTRACT_GAP, DECISION_PENDING (contract-owner)
- Observed: 4 events → `/events/0..3` — `Additional properties are not allowed ('decision', 'outcome' were unexpected)`; event_type `EGRESS_BLOCKED`. Producer `src/gate0/egress.py:28-70` writes `decision`/`outcome` on blocked-call records; plan `:109` step 2 explicitly requires *"required `decision/outcome` on blocked egress"*.
- Authority: `docs/implementation-spec-v1.1.md:242-244` (§7 prose) — *"blocks or rejects an attempted egress call, it writes a ledger event `EGRESS_BLOCKED` recording destination, protocol, attempted bytes, decision, tool/attempt identity, timestamp, and outcome"* — versus `:327` (§9.2 failure/control event matrix = `event_id, event_type, attempt_id, affected_refs, reason, before_status, after_status, authority, occurred_at, idempotency_key, membership_digest, payload_ref`) + `:307` *"Fields not listed are prohibited."* Two normative passages in the same frozen spec contradict each other for `decision`/`outcome`. `NOT_FOUND` resolution in either §7 or §9.2.
- Classification: CONTRACT_GAP (not implementation defect — both readings defensible) → **requires contract-owner determination + D8 matrix amendment**; not an Owner Q1–Q4 item, recorded in §5.
- Proposed minimal delta (if §7 wins): add `decision` (N/E) and `outcome` (S/E) to `#/$defs/event/properties` for `EGRESS_BLOCKED` events only (conditional `allOf`); if §9.2 wins, producer must drop them and record blocked disposition in `reason`/`payload_ref` (weaker audit trail — recommend §7 interpretation: the values are already written and the plan step explicitly requires them). Producer unchanged either way for the recommended branch.
- Frozen semantics untouched: egress remains blocked in Gate-0 (no network); no provider/model path; `EGRESS_BLOCKED` evidence preserved.
- Tests: `tests/gate0/integration/test_preflight_egress.py` (asserts ledger fields — targeted update), `test_verifier_payload_schema.py:64-73`.

#### D5d blinding.reviewer_ids — CONTRACT_DELTA, PROPOSED
- Observed: `/blinding` — `Additional properties are not allowed ('reviewer_ids' was unexpected)`.
- Authority: `docs/plans/2026-09-12-gate0-implementation.md:471-486` — closed `BlindingBinding = {mapping_version, blind_mapping_digest, token_map, reviewer_count, reviewer_visible_fields, reviewer_hidden_fields, access_scope: Literal["T08_only"]}` (no `reviewer_ids`); `docs/implementation-spec-v1.1.md:285-301` §9.1 envelope/record canonical source; reviewer identities are canonically enumerated in `gate_decision.md` (spec:329 gate-decision row `reviewers A`) and `config.policy.reviewer_ids` (`config/gate0/default.json:policy`).
- Classification: CONTRACT_DELTA (producer drift; comment at `src/gate0/execution.py:606-612` says "Required by the frozen run_manifest schema" — false; frozen shape excludes it).
- Proposed delta: producer drops `reviewer_ids` from `blinding` (`execution.py:609`); keep `reviewer_count`; reviewer list remains in `gate_decision.md` reviewers + `window_judgments.reviewer_id`. Do not add `reviewer_ids` to schema.
- Frozen semantics untouched: review isolation, two independent reviewers, `T08_only` access scope (Q2 literal separately).
- Tests: `tests/gate0/unit/test_contract_validator.py` / `test_schemas.py` blinding assertions if present; `test_verifier_payload_schema.py:64-73`.

#### D5e root extension keys — DECISION_PENDING (Q3)
- Observed: `/` — 36 additional-property errors (full key list and per-key recommendation in Q3 below). This is the single largest run_manifest violation and the only one that is discretionary: most keys carry real provenance, but the frozen run-manifest record is explicitly closed (plan 2026-09-12:462-486; spec:83 run_manifest scope: *"Frozen inputs/config/policies, thresholds, attempts, invocations, stage transitions, artifact digests, status projection, stop reason"*).
- Classification: UNDECIDED (Q3), with per-key proposal in §4.
- No blanket `additionalProperties:true` is proposed anywhere (plan register `:40`).

#### D5f artifact schema version — consequence of Q3, not a separate decision
- `schemas/gate0/run_manifest.json` root `schema_version` const is `gate0.run_manifest.v1`; `src/gate0/contracts/types.py:18` pins artifact record versions `gate0.v1`; spec `:68` says *"Each file has one owner, one schema version, and a content digest"*; `:289-290` says JSONL records carry `record_schema_version`. The `gate0.v1` record-version family is the frozen convention (`src/gate0/contracts/types.py:18`). If Q3 adds a **required** root key (`corpus_kind`), bump the file schema const to `gate0.run_manifest.v2` and update `tests/gate0/unit/test_schemas.py:52-74`; if Q3 stays additive/optional, keep `gate0.run_manifest.v1`. No experiment value changes with either choice (recorded run identity changes, not semantics).

---

### D6 — Multi-record document shape for source/split manifests

**Targets**
- `source_manifest.json`; schema `schemas/gate0/source_manifest.json:1-30` (single-record envelope); producer `src/gate0/stages/inventory.py:25` writes `{"records": [...], "revision_ids": [...]}` (observed on disk at baseline).
- `split_manifest.json`; schema `schemas/gate0/split_manifest.json:1-10`; producer `src/gate0/execution.py:746-748` writes `{"records": [...]}` and digests the whole document.
- Registry `schemas/gate0/registry.json:1-34` `required_payload_fields` describes the two files as **per-record payloads** (occurrence fields / split_allocation fields), i.e. registry already treats them as record collections while the schema says single envelope — internal contradiction inside the machine-readable layer; the registry map is consumed by `tests/gate1/unit/test_schemas.py:47`.

**Observed failure pointers (6 per artifact, 12 total)**
- `source_manifest.json` `/` — `Additional properties are not allowed ('records', 'revision_ids' were unexpected)`; `'record_id'/'record_type'/'record_schema_version'/'record_digest'/'payload' is a required property`.
- `split_manifest.json` `/` — `Additional properties are not allowed ('records' were unexpected)`; same five required-property errors.

**Authority trace**
- `docs/implementation-spec-v1.1.md:75` — `source_manifest.json` holds *"Frozen source inventory — occurrence, revision, content, custody, probe summaries, and typed source relations"*; `:89-99` canonical ownership assigns **records** to these documents; `:313-329` §9.2 matrix defines **record types** (`occurrence/revision`, `relation`, `split_allocation`), not document wrappers; `:68-71` fixes one schema version + per-record canonicalization per file; `:289-291` states *"A JSONL record additionally has record_id, record_type, record_schema_version, record_digest, and payload fields"* (JSONL-only envelope, so JSON files cannot be one-record-envelope documents). **`NOT_FOUND`**: frozen text never spells the JSON document wrapper key (`records` vs `entries` vs top-level array).
- Plan register `:26` (Review Focus 1) — *"`source_manifest.json` / `split_manifest.json` are multi-record documents, while JSONL entries carry their envelope; verify neither shape is silently reinterpreted → Task 2"*.
- `docs/plans/2026-09-12-gate0-implementation.md:375` (*"Unknown fields are rejected; arrays are canonical ordered arrays; digests are …"*) supports closed collection documents with per-record digests.
- Frozen text does **not** name the wrapper key (`records` vs `entries` vs top-level array): `NOT_FOUND`. Producer chose `records`; registry `required_payload_fields` implies inner-record shapes. Recommendation: encode `{"records": [record…]}` + `source_manifest` additionally `revision_ids` (producer already writes it; `revision_ids` is a frozen-listed concept via `source_revision_ids` on the run-manifest record, spec:83 run-manifest row).

**Classification:** IMPLEMENTATION_DEFECT (schemas encode the record envelope as if it were the document; producer already emits the multi-record document; registry already assumes record collections). **PROPOSED.**

**Proposed minimal delta**
- `source_manifest.json`: `{"type":"object","additionalProperties":false,"required":["records","revision_ids"],"properties":{"records":{"type":"array","items":{"$ref":"#/$defs/record"}},"revision_ids":{"type":"array","items":{"$ref":"#/$defs/id"},"uniqueItems":true}}}`; move the current single-record defs under `#/$defs/record`; `$defs/record` keeps `record_type` const set (`occurrence`, `revision`, `content`, `relation`, …per §9.2) and per-type payloads.
- `split_manifest.json`: `{"type":"object","additionalProperties":false,"required":["records"],"properties":{"records":{"type":"array","items":{"$ref":"#/$defs/record"}},"digest":{"type":"string","pattern":"^[0-9a-f]{64}$"}}}` if/when the producer adds a document digest; current producer digest is external (`execution.py:748` payload digest of the whole document, recorded via artifact envelope), so no document-level field is required. Keep `split_allocation` record shape from §9.2:315.
- Update `registry.json` `required_payload_fields` for the two entries to map to the **inner record** payload required sets (consistent with `tests/gate1/unit/test_schemas.py:47`); if the registry schema asserts payload-field equality to schema `properties.payload.required`, re-point it to `$defs/record`.
- No producer change; verifier already validates whole documents for `.json` (`scripts/verify-gate0.py:90-115`), which is exactly the multi-record semantics needed.

**Frozen semantics untouched:** source identity/revision provenance, custody, split allocation/leakage status, 13-artifact registry, artifact digests. No experiment value touched.

**Tests/goldens:** `tests/gate0/unit/test_schemas.py` (record-document shape assertions), `tests/gate1/unit/test_schemas.py:47` registry mapping, `tests/gate0/integration/test_verifier_payload_schema.py:64-73,307-333`, `tests/gate0/integration/test_inventory_policy.py` (source-manifest document assertions), `tests/gate0/unit/test_split_labels.py` (split document). Targeted edits.

---

### D7 — T08 metric identity vs generic ID grammar

**Targets**
- `metrics.json`; schema `schemas/gate0/metrics.json:1-5` (`#/$defs/id` pattern `^[a-z0-9][a-z0-9_-]{0,127}$`; `#/$defs/metric/properties/metric_id` `$ref` id); producer `src/gate0/evaluation.py:252-268` (`hit_at_10.metadata`, `hit_at_10.semantic`, `paired_lift.semantic_minus_metadata`, `family_hit_at_10.<arm>.<family_id>`, `absent_query_diagnostic.{metadata,semantic}`), writing `metrics.json` via `src/gate0/stages/report.py:20-63`; decision path `src/gate0/execution.py:1006-1032`.

**Observed failure pointers (13)**
- `/metrics/0/metric_id` … `/metrics/12/metric_id` — `'absent_query_diagnostic.metadata' does not match '^[a-z0-9][a-z0-9_-]{0,127}$'` (and all other dotted T08 IDs: `absent_query_diagnostic.semantic`, `family_hit_at_10.{metadata,semantic}.{appearance,interaction,scene_composition_camera_movement,visible_action}`, `hit_at_10.metadata`, `hit_at_10.semantic`, `paired_lift.semantic_minus_metadata`).

**Authority trace**
- `docs/plans/2026-09-12-gate0-implementation.md:623-632` — *"T08 metric IDs and formulas are fixed: `hit_at_10.metadata` … `family_hit_at_10.<arm>.<family_id>` …"* (metric identity block; spec:185-196 has the formulas).
- `docs/implementation-spec-v1.1.md:185-196` — Hit@10/paired/family formulas and diagnostics (metric identity text); T08 metric-ID identity is frozen in `docs/plans/2026-09-12-gate0-implementation.md:623-632`; `:327` metric record matrix (`metric_id S`) + `:331-335` *"This matrix is the implementation contract; future machine-readable validators must encode it without widening it."*; `:348-357` §9.3 matching/paired-qualification text.
- Plan register `:27` (Review Focus 2) — *"T08 frozen metric identity: dots in metric IDs must remain literal stable identities; do not rename to comply with an overly narrow generic ID regex → Task 3"*; `:42` (D7 row) — *"Explicit approved T08 identifiers or narrowly scoped dot-supporting metric-id grammar; **no producer metric renaming**"*.

**Classification:** IMPLEMENTATION_DEFECT (schema grammar violates frozen T08 identity; producer already correct). **PROPOSED.**

**Proposed minimal delta:** `schemas/gate0/metrics.json` `#/$defs/id`: pattern → `^\.[a-z0-9]…` no; recommended literal grammar `^[a-z0-9][a-z0-9_.-]{0,127}$` **only for `metric_id`** (dedicated `#/$defs/metric_id`), not for other ids; or superset with the four approved metric families enumerated via `oneOf`/pattern alternatives (`^hit_at_10\.(metadata|semantic)$`, `^paired_lift\.semantic_minus_metadata$`, `^family_hit_at_10\.(metadata|semantic)\.[a-z0-9_-]+$`, `^absent_query_diagnostic\.(metadata|semantic)$`). Recommendation: enumerate the approved families + fall back to the generic id pattern, so unknown metric IDs cannot appear silently; do not change `population_id`, digests, or any other `$defs/id` consumer. Producer: **no change** (explicitly no rename).
- Frozen semantics untouched: Hit@10 20/24, paired-lift 5/24, family 3/6, `family` definitions, T08 metric identity, numerator/denominator exact integers, `benchmark_status`/`validity` enums.
- Tests: `tests/gate0/unit/test_metrics_decision.py` (metric IDs/grammar), `tests/gate0/integration/test_verifier_payload_schema.py:64-73,307-333`, `test_verifier_semantic_closure.py` (metric closure). No golden metric values change.

---

### D8 — Specification/matrix synchronization (blocked)

- **Targets:** `docs/implementation-spec-v1.1.md` §9.2 matrix (`:309-329`) + §3 ownership (`:91-99`) + §5 source-native PTS (`:145-158`) + §7 egress prose (`:236-244`); `docs/architecture/CANONICAL_CONTRACTS.md` §4 typed envelope if its field list is affected; `docs/implementation-spec-v1.1.md` §9.1 envelope description.
- **Blocked reason:** D8 can only be authored after D1–D7 are accepted (plan:42 D8 row: *"Update only after D1–D7 acceptance … preserve old historical decisions"*), and after the contract-owner determinations below (D2 field placement, D5c §7/§9.2 conflict, D1 `interval_ref`, D3 `evidence_class`). Frozen-text edits require the Owner's narrow-erratum path (`AGENTS.md` §14: only a narrowly authorized Gate-0 v1.1.1 erratum was authorized for the discovery-authorization/policy-decision contradiction; D8's matrix edits are a new, separate authorization surface).
- **Classification:** CONTRACT_DELTA; **status BLOCKED** (not DECISION_PENDING — it literally depends on D1–D7).
- No frozen experiment constants (queries 24+8, 2 FPS, 4 s half-open, T08 metrics, thresholds, review isolation) may change in D8; only field/enum/ownership text that D1–D7 already justified.

---

### D9 — `.gitignore` / evidence-seal conflict (separate baseline finding, not D1–D8)

- **Targets:** `.gitignore`; `tests/gate0/unit/test_evidence_seal.py:95` `test_task15_has_no_successor_behavior_delta`, paths list `:100-107` (includes `.gitignore`), pinned accepted Task-15 baseline commit `:111` `bf7e68e856cc64ddc5ca86be8172331320f77e74`, comparison `:118-124` (HEAD blob vs accepted A05 blob `048cea2463295818e7fc5df96dda382f5f4f1f6e`).
- **Observed at `a2e9886e0`:** test failed; `HEAD:.gitignore` blob `30b0e72579ab5b35bc9153f5ed17e77838a0288d` vs accepted `048cea24…`. Cause: PR #166 (`d50bc631a`) added `!src/gate0/media/` and `!tests/gate0/media/` exception rules after the generic `media/` ignore line; the test is byte-pinning `.gitignore` against the accepted A05 evidence seal, so the new blob reads as "successor behavior delta" outside Task-15 authority.
- **Current state at lane HEAD `6ef7d11b1`:** `8adcd228f` restored `.gitignore` to the accepted A05 blob; seal test passes; all 13 media files remain **tracked** (`git ls-files`), `git check-ignore` reports none ignored. `pytest tests/gate0/unit/test_evidence_seal.py` = 7 passed at HEAD (Task-0 evidence reproduced).
- **Classification:** UNDECIDED (governance, Q4). No frozen experiment semantics involved; it is an evidence-seal/git hygiene conflict.
- **Impact if unresolved:** baseline pytest red persists (or future media files silently ignored), and Task-15 seal no longer matches HEAD `.gitignore`.

---

## 4. Decisions required from Owner

Every item below is `DECISION_PENDING`. Nothing in D1–D8 was silently settled. Recommendations are the lane's best reading of frozen authority, not approvals.

### Q1 — Metadata-arm representation

Observed need: metadata-floor candidates have no embedding model descriptor; the semantic arm has `space_id`/`representation_id`/`model_identity` (`schemas/gate0/run_manifest.json:33` requires those on every representation). Currently `execution.py:445-446` invents `arm_id` + `representation_id` and writes no representation row for the metadata arm, while `ranked_candidates` schema has `representation_id` required but no `arm_id`.

| Option | Shape | Consequence |
|---|---|---|
| **A (recommended)** explicit arm identity: add `arm_id` to `ranked_candidate` payload + required `revision_id`/`window_id`; declare arm registry in `run_manifest` (e.g. `arms: [{arm_id, representation_kind: "metadata_floor"|"embedding", space_id?}]`) and allow `representation_id` ABSENT for `metadata_floor`; metadata arm gets a declared `representation_kind` with **no fabricated** model descriptor | schema+producer+config change (config arm registry is `NOT_FOUND` today: `config/gate0/default.json` has no `arms` key; arms constants are `execution.py:76-77` `METADATA_ARM = "metadata-floor"`, `SEMANTIC_ARM = "offline-development-arm"`); Q3's `corpus_kind`-style required key may be needed to declare arms | Most honest: no invented embedding model, distinct metadata vs semantic representations remain visibly distinct; costs one config schema key + registry entry; **does not touch** semantic vectors, matching, or T08 IDs |
| B optional descriptor: keep `representation_id` required for all candidates, add optional arm descriptor object on metadata candidates | smaller schema delta, but metadata candidates would carry a `representation_id` with no representation row, or a fabricated descriptor | risks the exact thing the plan forbids (`docs/superpowers/plans/2026-10-25-…md:29`: *"no fabricated embedding model descriptor or misleading representation class"*); weaker auditability of arm→candidate identity |

Recommendation: **A**. Consequence of B: latent misclassification risk (metadata floor indistinguishable from a failed embedding arm in downstream schemas); it also leaves `arm_id` absent from candidates, so T08 paired-lift arm attribution would rely only on producer convention.

### Q2 — `blinding.access_scope` literal `"T08_only"`

Facts: schema pins `access_scope: const "T08_only"` (`schemas/gate0/run_manifest.json:32`); producer writes `"T08_only"` with comment *"Required by … T08 review isolation"* (`src/gate0/execution.py:610-612`); the frozen implementation plan's `BlindingBinding` includes `access_scope: Literal["T08_only"]` (`docs/plans/2026-09-12-gate0-implementation.md:471-486`). Plan register `:45`(b): *"`blinding.access_scope="T08_only"` is a provisional implementation value, not historically owner-approved."* `NOT_FOUND`: no frozen experiment-contract text names `T08_only`; it is a plan-level literal, `T08` being the metric/review identity in `docs/plans/2026-09-12-gate0-implementation.md:623-632`.

| Option | Consequence |
|---|---|
| **A (recommended) confirm** literal `T08_only` as the T08 review-isolation scope string (document it in D8 as the approved literal) | no code/schema change; replay identity stable; Q2 closed with a recorded confirmation |
| B rename to a descriptive value (e.g. `"T08_metric_evaluation_only"` or enum `["T08_REVIEW"]`) | schema const + producer literal + any ledger/golden strings change; run identity changes; needs D8 amendment; no semantic gain unless the old literal is ambiguous |

Recommendation: **A** — confirm, and if the Owner wants stricter semantics, an enum with one current value plus a documented migration; do not rename silently. Neither option alters blinding construction, token map, or review isolation.

### Q3 — `run_manifest` extension keys (36 observed root keys)

Frozen scope: spec `:83` run_manifest = *"Frozen inputs/config/policies, thresholds, attempts, invocations, stage transitions, artifact digests, status projection, stop reason"*; the closed record is `docs/plans/2026-09-12-gate0-implementation.md:462-486`. Principle: keep only keys that frozen authority requires and that are not already canonical elsewhere (artifact envelopes carry every `payload_digest`; metrics carry metric-level digests; `window_sample_manifest.jsonl` owns windows; ledger owns target accounting; `gate_decision.md` owns reviewers/decision).

| Key (observed) | Recommendation | Reason |
|---|---|---|
| `corpus_kind` | **REQUIRED** (`synthetic_generated` \| `real_archive` \| test fixture) | provenance that synthetic media is never promoted to experiment evidence (`AGENTS.md` §6/§17); no other artifact carries it |
| `synthetic_input` | **REQUIRED-IF** generated media (`generator`,`seed`,`bytes_digest`,`recipe`) | same as above; conditional on `corpus_kind` |
| `media_measurements` | **REQUIRED-IF** media run (tool identity+observed version, duration, stream/time_base, resolution, measured values) | no other persisted artifact owns the probe measurements (13-file registry fixed; `sandbox` object is host sandbox, not media probe) |
| `media_tools` | OPTIONAL | duplicate of sandbox tool identity/`media_measurements.tool`; keep only if `media_measurements` cannot embed it |
| `media_measurement_origin` | REMOVE (fold enum into `media_measurements.origin`) | avoided duplicate field |
| `frozen_input` | OPTIONAL | replay identity convenience; derivable from envelopes/config digest |
| `frozen_input_digests` | OPTIONAL | repeat comparison needs mode→digest; `run_manifest` is the canonical repeat owner (plan:426) but values derivable |
| `spec_digest` | OPTIONAL | authority fingerprint; useful provenance, not experiment value |
| `review_input` (`path`,`digest`) | OPTIONAL | T08 review-input provenance (window_judgments canonical); path outside run root, so digest is the only durable link |
| `label_isolation` | OPTIONAL | review-isolation audit flag; blinding record already required |
| `selected_streams` | OPTIONAL | probe result canonical in `source_manifest.json` (`stream_refs`/`probe_ref`); selection reproducibility value only |
| `threshold_digest` | OPTIONAL | `gate_decision.md` carries `threshold_digest` (spec §9.2 `:329`); duplicate otherwise |
| `run_decision` | **REMOVE** | duplicate of required `status`+`stop_reason` and `gate_decision.md` (`gate_decision` row `:329`); producer `execution.py:1016-1020` |
| `windows` | **REMOVE** | canonical in `window_sample_manifest.jsonl` per §3:93-99; producer `execution.py:326-342,816` (D2) |
| `target_counts` | **REMOVE** | target accounting canonical in `runtime_and_failure_ledger.json` (spec:87); derive |
| `metric_snapshot` | **REMOVE** | duplicate of `metrics.json`; producer `execution.py:937` |
| `baseline_digest` | **REMOVE** | `metric.baseline_digest` required in each metric row (spec `:328`); duplicate |
| `model_processor_digest` | **REMOVE** | `invocation.processor_digest`/`representation.processor_digest` required (§9.2 `:324-325`); duplicate |
| `judgments_digest` | **REMOVE** | artifact envelope payload digest for `window_judgments.jsonl`; duplicate |
| `gold_version_digest` | **REMOVE** | `metric.gold_version_digest` required + envelope; duplicate |
| `query_version_digest`, `query_version` | **REMOVE** | `query` record carries both; duplicate |
| `gold_version`, `label_version` | **REMOVE** | `gold_event.label_version` required; duplicate |
| `split_version` | **REMOVE** | `split_allocation.split_version` required; duplicate |
| `inventory_digest` / `split_digest` / `sample_manifest_digest` / `ranking_digest` / `metrics_digest` | **REMOVE** | each is an artifact `payload_digest` in `artifact_envelopes` (spec `:287-299`); duplicate |
| `replay_comparison` | **REMOVE** | canonical append-only `repeat_comparisons` tuple (plan:426); producer `execution.py:1010-1014` |
| `stage_inputs` | **REMOVE** | `attempt.input_digest` required (§9.2 attempt row); duplicate |
| `host_sandbox_observation` / `sandbox_observation_source` | **REMOVE** root; if needed add nested OPTIONAL `sandbox.observation_source` | `sandbox` is a required closed object in the frozen shape; observation status is `NOT_OBSERVED` string today (`execution.py:658,796,802`) |
| `evidence_class`, `evidence_class_boundary` | **REMOVE** | evidence classes are assertion-level (AGENTS §6), not run-level; runner-level class would invite promotion of a synthetic run |
| `media_measurements` vs `media_tools` | as above | – |

Net effect: ~28 root keys removed, 1 required (`corpus_kind`) + 2 required-if-media (`synthetic_input`, `media_measurements`), ~7 optional retained. Consequence: producer `execution.py:620-663,709-720,796-880,936-1032` stops emitting removed keys; `src/gate0/repeat.py:70-85` `frozen_input_digest` fallback fields (`sample_manifest_digest`, `representation_digests`, `ranking_digest`, `metrics_digest`, `config_digest`) must switch to envelope digests; consumers `src/gate0/repeat.py:70-85`, `src/gate0/cli.py:130-185`, `tests/gate0/integration/test_cli_repeatability.py:17-34,46-135`, `tests/gate0/integration/test_media_end_to_end.py:248-251` (reads `manifest["run_decision"]`) updated. Requires `run_manifest` schema const bump to `v2` if `corpus_kind` becomes required (D5f). No experiment semantics touched.

### Q4 — D9 `.gitignore` / evidence-seal conflict

Facts: accepted A05 seal blob `048cea24…`; PR166 blob `30b0e725…` (adds `!src/gate0/media/`, `!tests/gate0/media/` after `media/` ignore rule, `.gitignore:26,48-52`); all 13 media files tracked at HEAD; restoring the A05 blob (`8adcd228f`) makes the seal test pass (7 passed) but future media files would be ignored by `media/` and require `git add -f`.

| Option | Consequence |
|---|---|
| **(a) recommended** keep the A05-restored `.gitignore` (already applied at `8adcd228f`), treat restoration as the D9 resolution; future media additions use `git add -f` (documented) | seal test passes; Task-15 acceptance bytes unchanged; no frozen-evidence edit; small operational friction only; consistent with "first generate fixtures then amend allowlist" — if the Owner later wants tracked-media ergonomics, a **new** Task-15-governed change can add exceptions together with seal update |
| (b) keep PR166 exceptions and amend `test_evidence_seal.py` expectation to the PR166 blob | test still byte-pins, but now pins a blob the accepted A05 evidence did not include; that edits a frozen Task-15 seal expectation and effectively retroactively accepts a successor `.gitignore` — a governance weakening unless the Owner explicitly authorizes amending the seal; rejects the "no successor behavior delta" property for this exact file |
| (c) other (e.g. store media under a non-ignored path, or amend `.gitignore` **and** seal in one owner-approved change) | (c1) relocating generated media changes Task-6 path contract and fixture layout (more churn); (c2) is the clean long-term route: one explicit Owner-approved commit that (i) restores/edits `.gitignore`, (ii) updates the seal's accepted blob and re-records the Task-15 evidence — requires Task-15 owner sign-off |

Recommendation: **(a)** — it is already the observed HEAD state, it preserves the accepted A05 evidence seal exactly, and it does not retroactively reinterpret a frozen test. Note the trade-off (future files need `git add -f`; generated media remain disposable outputs and should generally not be committed — `AGENTS.md` §46). Option (b) only if the Owner affirmatively amends the Task-15 evidence seal.

### 4.5 Owner answers recorded (2026-10-25) and Lead dispositions

The Owner answered all four questions on 2026-10-25. These answers supersede the
recommendation column above where they differ; the analysis is retained as provenance.

| Q | Owner answer (verbatim intent) | Lead disposition / implementation |
|---|---|---|
| Q1 | **A** — explicit `arm_id` plus closed representation-kind/registry semantics; never fabricate a model descriptor for the metadata baseline | **PARTIALLY IMPLEMENTED — NOT fully applied.** Implemented in Task 5: the ranked-candidate payload carries an explicit required `arm_id` (and `window_id`), so the metadata arm is identified by arm id, not by a model descriptor. **Not implemented:** a closed representation-kind/registry and a metadata-arm representation rule. The producer still synthesizes a `representation_id` for the metadata arm (`src/gate0/execution.py:446`) that has no matching record in `run_manifest.representations`; the cross-file check in `src/gate0/contracts/validator.py:292` is tautological (`... or reps`). Resolving that requires a §9.2 matrix amendment (representation_id is a required ranked-candidate column; adding a representation-kind or making it metadata-arm-optional changes frozen semantics) — deferred to the contract-owner/D8 decision and recorded in the Task-7 review disposition (`task7-review-disposition.md` F1). |
| Q2 | **A** — accept `T08_only`, **but verify the access boundary is actually enforced**; a manifest declaration alone is not proof of isolation | Literal kept (schema const + producer). Enforcement independently verified by Lead from the implemented surfaces: review-input envelope schema allows only `blind_arm_token` and rejects `arm_id`/`revision_id` (`src/gate0/evaluation.py:115,121` `allowed`/`unknown reviewer field`; `config/gate0/default.json` `blinding.reviewer_hidden_fields=["arm_id"]`, `visible=["blind_arm_token"]`); reviewer rows are re-mapped through the token map only after `load_reviewer_input`, `reviewer_judgments` requires exactly two distinct reviewers and a single adjudication ref on disagreement (`src/gate0/evaluation.py:140-151`). Enforcement evidence recorded in the Task-7 report; the declaration alone is not treated as proof. |
| Q3 | **A** — explicitly enumerate documented fields, require only those mandated by governing contracts, reject unknown fields; preserve provenance without inventing requirements | Interpreted **conservatively and without deleting provenance**: Task 5 will enumerate every documented/observed run_manifest root key as a closed property, keep the transaction-mandated 18-key `required` set unchanged (corrected from the earlier "21-key" numeral after independent re-count), make non-mandated documented keys optional, and reject unknown keys. The 28-key removal table above is therefore **NOT authorized in this wave**; it is retained as a contract-owner/D8 proposal because removing provenance keys (`evidence_class`, `run_decision`, `media_measurements`, …) would delete evidence and force `repeat.py`/consumer rewrites beyond schema closure. Any future trimming requires a separate decision. |
| Q4/D9 | **B** (from the Lead's question set) — restore the exact accepted A05 `.gitignore` blob `048cea2463295818e7fc5df96dda382f5f4f1f6e`; keep the historical byte-identity test unchanged; previously tracked files stay tracked; `git add -f` for new source files | Same action as option (a) above, implemented as `8adcd228f`; `test_evidence_seal.py` is 7 passed at that commit. Memo option labels (a)/(b) differ from the Lead question labels; the Owner's B = restore A05 = memo (a). |

---

## 5. Authority gaps requiring contract-owner determination (outside Owner Q1–Q4)

These are recorded, not decided. They gate D8 and the relevant producer steps.

1. **D2 field placement:** `docs/implementation-spec-v1.1.md:151-161` (§5: record DTS/frame index/source-frame identity) vs `:322` (§9.2 sample_target prohibits those fields). Resolve by D8 amendment: move identity to `typed_interval` optional object, or add to sample_target. `NOT_FOUND`.
2. **D5c ledger `decision`/`outcome`:** `:236-244` (§7 requires them on `EGRESS_BLOCKED`) vs `:309,327` (§9.2 matrix prohibits unlisted fields). Recommend §7 wins + matrix amendment. `NOT_FOUND` resolution.
3. **D2/D3 typed-interval ownership split:** `:319` (gold_event matrix) + `:321` (typed_interval matrix) + `:93-99` (semantic typed intervals → `gold_events.jsonl`; technical windows → `window_sample_manifest.jsonl`) imply two record types per file; neither §9.1 nor §9.2 explicitly states the per-file record-type **union**. Derivable, but the field allocation needs sign-off (affects D1's duplicated coordinates too).
4. **D1 `interval_ref`:** plan:36 decisioned an optional `interval_ref` on ranked candidates; §9.2 `:309` prohibits unlisted fields. Amendment required.
5. **D6 wrapper key name:** `records` (producer) / `revision_ids` (`source_manifest`) are not named in frozen text; registry `required_payload_fields` already assumes inner records. Confirm at D8 (low risk; producer already writes them).
6. **D4/D3 alias policy:** spec `:331-334` names the eight Section-2 domains; canonical values are UPPER_SNAKE in section 2 but lower-case in `docs/architecture/CANONICAL_CONTRACTS.md:91-112`. Confirm the implementation spelling is the Section-2 UPPER_SNAKE set (producer already does this) and that `CANONICAL_CONTRACTS.md`'s lower-case display form is illustrative, not normative. `NOT_FOUND` for explicit casing rule.

---

## 6. Blocked work

| Task | Status | Dependency |
|---|---|---|
| Task 2 — D6 manifest document shape (schema only) | **DONE** — `c0adafa59` (T2/T3 lane) | plan:80 |
| Task 3 — D7 metrics identity grammar (schema only) | **DONE** — `2f5d5bfb4`, narrowed again after review (F3) | plan:82 |
| Task 4 — D2/D3/D4 typed intervals, statuses, gold uncertainty (schema+producer) | **DONE** — `bb3e66892`…`1b542454c` (T4 lane, cherry-picked) | plan:84 |
| Task 5 — D1/D5 schema+producer (arm identity, artifact/representation/ledger vocabulary, run_manifest extensions) | **DONE for the schema/vocabulary closure; Q1 representation-kind semantics deferred** — `2ed752fcd`, `231a6695c` | plan:86; exclusive producer writer |
| Task 6 — media integrity (independent) | **DONE** — `6f81c2ee2`, `a88a08383` | plan:88 |
| Task 7 — verifier/test closure + 13/13 evidence | **DONE** — `7247c080c`, `9fe623ccc`; independent review PASS-WITH-FINDINGS, disposition in `task7-review-disposition.md` | plan:90 |
| D8 — spec matrix sync | **BLOCKED on D1–D7 acceptance** (+ narrow erratum authorization; `AGENTS.md` §14) | plan:42 |
| D9 — Owner confirmation (Q4) | DECISION_PENDING; code already at recommended state (`8adcd228f`) | plan:97 |

Do not treat any schema edit as accepted until the Owner answers Q1–Q3 and the contract-owner resolves §5.1–§5.4; do not start Tasks 4/5 concurrently (same producer file).

---

## 7. Non-claims

- **No Gate-0 PASS is claimed.** The baseline experiment is `NOT_RUN`/`blocked_prerequisite` (report exit 20); `benchmark_status = NOT_RUN`; no threshold/Hit@10/paired-lift/family result is claimed; metrics are `NOT_RUN` inputs only (blocked-fake-embedding chain).
- **No schema semantic change is claimed as implemented.** Everything here is a proposal/decision request; no schema, producer, config, or test file was modified by this lane.
- **No provenance was invented.** No embedding model descriptor, processor digest, model identity, or measurement is fabricated; where frozen authority is silent (`NOT_FOUND`) it is marked CONTRACT_GAP, not filled.
- **Media evidence is MEASURED, not experiment evidence:** generated disposable media was probed via real ffprobe (`MEASURED`), and `experiment_result` remains `NOT_OBSERVED` (fake-embedding/boundary). Synthetic/generated media are never source/archive evidence; `corpus_kind` distinctness is part of Q3 for exactly this reason.
- **Benchmark/gate status is NOT_RUN,** including all T08 metrics; the verifier's 8 FAIL/5 PASS is a schema-closure measurement, not a benchmark result.
- **D9 is not a semantic adjudication** — it is an evidence-seal/git hygiene finding with no experiment impact.
- The 13/13 closure target is **not** established by this memo; it requires the fully-instrumented chain (Lead's baseline caveat in §1.2) and Task 7 evidence.

---

## Appendix A — Regeneration / consumer map (targeted, no blanket replacement)

| Change | Tests to regenerate/update (file:line) |
|---|---|
| D1 ranked payload + record version | `tests/gate0/integration/test_verifier_payload_schema.py:64-73,307-333`; fixture builders in `test_synthetic_end_to_end.py`, `test_media_end_to_end.py`; `tests/gate0/unit/test_ranking.py` stays (already canonical vocabulary) |
| D2 typed-interval union + statuses | `tests/gate0/unit/test_temporal.py`; `tests/gate0/integration/test_media_end_to_end.py`; `test_synthetic_end_to_end.py:119-141`; `test_verifier_payload_schema.py:64-73` |
| D3 gold uncertainty/split | `tests/gate0/unit/test_split_labels.py:113-139` (already correct — only adjust if split changes call shape); `test_synthetic_end_to_end.py`; `test_media_end_to_end.py` |
| D4 time domain | `tests/gate0/unit/test_split_labels.py:68-111` (already canonical); `test_verifier_payload_schema.py:64-73` |
| D5a artifact_type | `tests/gate0/unit/test_schemas.py:52-74`; `tests/gate1/unit/test_schemas.py:47` |
| D5b representation vocabulary | `tests/gate0/unit/test_ranking.py` (stays); `tests/gate0/integration/test_media_end_to_end.py`; `test_synthetic_end_to_end.py:119-141` |
| D5c ledger fields | `tests/gate0/integration/test_preflight_egress.py`; `test_verifier_payload_schema.py:64-73` |
| D5d blinding | `tests/gate0/unit/test_schemas.py` / `test_contract_validator.py`; `test_verifier_payload_schema.py:64-73` |
| D5e extension keys | `src/gate0/repeat.py:70-85`; `src/gate0/cli.py:130-185`; `tests/gate0/integration/test_cli_repeatability.py:17-34,46-135`; `tests/gate0/integration/test_media_end_to_end.py:248-251`; `tests/gate0/unit/test_schemas.py:52-60` |
| D6 multi-record documents | `tests/gate0/unit/test_schemas.py`; `tests/gate1/unit/test_schemas.py:47`; `tests/gate0/integration/test_inventory_policy.py`; `tests/gate0/unit/test_split_labels.py`; `test_verifier_payload_schema.py:64-73` |
| D7 metric grammar | `tests/gate0/unit/test_metrics_decision.py`; `test_verifier_semantic_closure.py`; `test_verifier_payload_schema.py:64-73` |
| Closure (Task 7) | `tests/gate0/integration/test_verifier_payload_schema.py:64-73` (`AUDIT_VERIFIED_FAILURES`) and `:307-333` — note `:309` currently asserts `failures` is non-empty ("expected the executable synthetic path to drift"), which inverts once schemas are closed; rewrite that test's premise explicitly (audited closure), never weaken assertions silently. No `tests/gate0/goldens` directory exists at HEAD. |

## Appendix B — Baseline error totals (from `evidence/task0-baseline-summary.json`, committed in `6ef7d11b1`)

| Artifact | errors | rows | per-row |
|---|---|---|---|
| `gold_events.jsonl` | 192 | 48 | 4 (uncertainty×3 + time_domain) |
| `window_sample_manifest.jsonl` | 64 | 32 | 2 (payload extras + coverage_status) |
| `ranked_candidates.jsonl` | 256 | 256 | 1 (payload extras) |
| `run_manifest.json` | 56 | 1 | root extras (1), blinding (1), artifact_type (54) |
| `runtime_and_failure_ledger.json` | 4 | 4 events | 1 (decision/outcome) |
| `metrics.json` | 13 | 13 metrics | 1 (metric_id grammar) |
| `source_manifest.json` | 6 | 1 doc | document shape |
| `split_manifest.json` | 6 | 1 doc | document shape |

*(Error arrays truncated to 12 entries per artifact by the summary writer; totals above are the observed `error_count` values.)*
