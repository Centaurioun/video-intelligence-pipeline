# Gate 0 — First-Wave Diagnostic Readiness Inspection

**Scope:** G0.1.4 + G0.2.2, read-only repository inspection.  
**Baseline:** `main@f0d8d7c162cbc172c2965da477ce2d6f588d5095` (code inherited unchanged from `a39d7447a364b3ceac13a5cc6d466b185235b9af`).  
**Status:** `PARTIAL_READINESS_RECONCILED`; no approved real corpus, actual labels, host-run experiment or Gate-0 pass claim.  
**Evidence class:** module existence is `MATCHED` to Git source; proposed corpus/query artifacts remain `NOT_OBSERVED`.

## Existing implementation evidence

| Requirement | Exact source evidence | Finding |
|---|---|---|
| Source occurrence/probe and policy | `src/gate0/stages/inventory.py` blob `be4df73909a3565ceb2932fb2804b689a713a847`: `inventory(... occurrences, probe_by_revision, authorization ...)` | Implemented interface; no actual approved real corpus observed |
| Metadata arm | `src/gate0/arms/metadata.py` blob `ef9a529250ad53d0984fcd43d046bf2bd66331c0`: `metadata_score`, `token_set_jaccard` | Present |
| Semantic window arm | `src/gate0/arms/semantic.py` blob `db1ec58bd1d0203e53c91599c74ab7351b83f437`: `embed_windows`, `RepresentationRecord` | Present; real model and actual media sampling not observed in this audit |
| Rank/evaluation/report | `src/gate0/stages/rank.py` delegates `rank_candidates`; `src/gate0/stages/evaluate.py` delegates `gate0.evaluation.evaluate`; `src/gate0/stages/report.py` uses `decide_gate` and `render_gate_decision` | Stage adapters are **not missing implementations** merely because they are short |
| macOS S8 | `src/gate0/feasibility/macos_stage_b_evidence_s8.py` blob `fd2f08de9ffaa5cd38cd6f078a452fa85709b1e2`; PR #125 | Owner-accepted synthetic code; R-11 exact N4a identity and R-12 renderer exception taxonomy remain open |

## Not yet evidenced and hard dependencies

- **G0.1.4:** full live Stage-B feasibility and host tooling are `NOT_OBSERVED` in this GitHub-only audit. Do not turn existing code or CI smoke into a signed macOS App Sandbox outcome.
- **G0.1.5 [A]:** `NOT_OBSERVED`: authorized already-local 60–120 minute corpus, >=3 sessions, >=6 distinct source revisions, source hash/stream/policy manifest, source-disjoint evaluation split.
- **G0.2.2:** editor-authored frozen queries have **not** been created. No AI-invented query becomes an evaluation label. Required template: 6 appearance, 6 visible action, 6 interaction, 6 scene/composition/camera movement positives, 8 plausible absent, 8 independent development — preserve wording verbatim.
- **G0.2.3 [D: corpus]:** two independent real human judgments and adjudication `NOT_OBSERVED`; must follow source freeze and remain blind to the two ranked arms.
- **G0.3–0.4:** real measurement unavailable; no threshold/metric can be reported as achieved. Existing contract thresholds: macro grade-2 Hit@10 >=20/24; lift >=5/24; each family >=3/6, plus reproducibility, validity and operation limits; these are not production SLAs.
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` is the governing experiment, not permission for protected archive upload, real-media run or provider use.

## Earliest independent next tasks

1. **READY_READ_ONLY —** complete source-to-artifact contract crosswalk: inventory, labels, frozen query IDs, scoring/repeat metrics and evidence paths. No behavioral change unless an *exact reproduced* gap emerges.
2. **READY_DESIGN —** present the query-table/rubric template to the editorial reviewers; obtain their actual wording. This is not auto-generated ground truth.
3. **DEPENDENT / EXPLICIT AUTH —** authorize exact local corpus and policy before source reads and freeze.
4. **DEPENDENT —** actual human event labels, then technical config freeze, then paired experiment.
5. **CONDITIONAL CODE —** if a verified missing runtime join is found, create a fresh narrowly scoped TDD implementation task instead of copying old PRs.

**Do-not-do:** no real archive, no model/provider downloads/calls, no Stage-B hostname probe, no silent Gate promotion, no automatic conversion from four-second windows into source-frame endpoints.

**Done condition for this first inspection:** source/API map and exact blockers recorded. This document by itself does not close G0.1.4 or G0.2.2; completion requires review against full local host and editor inputs.
