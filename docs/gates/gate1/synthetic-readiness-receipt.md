# Gate 1 Synthetic Readiness Receipt

**Gate:** Gate 1 — Representation / Capability Benchmark
**Maturity claimed by this receipt:** `M3_SYNTHETIC_READY`
**Execution mode:** `SYNTHETIC`
**Date scope:** 2026-09-13

This receipt is the durable Gate-local certification record for the owner-approved
synthetic M2/M3 scaffolding. It is not a benchmark result, not a winner, and not
Gate promotion.

---

## 1. Authority bindings

| Binding | Value |
| --- | --- |
| Approved implementation plan | `docs/superpowers/plans/2026-09-13-gate1-synthetic-benchmark-scaffolding-v2.md` |
| PLAN commit | `6071ff37028a7bf8e79fce39f77db4edb380cd6b` |
| Approved design spec | `docs/superpowers/specs/2026-09-13-gate1-representation-capability-benchmark-design.md` |
| SPEC commit | `d39fad8412b904d7d79cad8e15688bd4b348991f` |
| `execution_authority_sha` (execution-time `origin/main`) | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` |
| `canonical_contract_blob` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| Gate-1 controller branch | `controller/gate1/portfolio-v1` |
| `CERTIFIED_CANDIDATE_SHA` | `2db80cdc666ef28e00e078db53d107b00a2bd41c` |
| `CLOSEOUT_HEAD_SHA` | recorded by the documentation commit that adds this file |

`execution_authority_sha` and `spec_sha` are commit identities, as the plan
specifies for `run_manifest` provenance; the canonical contract is bound by blob
identity. `origin/main` did not advance between planning and execution, so no
stale-base re-read was required.

---

## 2. Environment

| Item | Value |
| --- | --- |
| Interpreter | `/Users/yusuf/.venvs/video-intelligence-pipeline-gate1-pytest833/bin/python` |
| Python | 3.14.7 |
| pytest | 8.3.3 (exact) |
| Locked dependencies | `iniconfig==2.3.0`, `packaging==26.3`, `pluggy==1.6.0`, `pytest==8.3.3` |
| Dependency lock | `requirements/gate1.lock` (pytest only; no runtime/provider/model/vector dependency) |

The interpreter ruling: the plan's commands write bare `python`, which this host
does not expose. Every plan command was executed with the dedicated environment
interpreter above. This changes executable resolution only — not tests, expected
results, dependency versions, schemas, comparison semantics, acceptance
matrices, artifact identity, PLAN_SHA, or SPEC_SHA.

---

## 3. Exact verification commands and exit codes

Run against the frozen candidate `2db80cdc666ef28e00e078db53d107b00a2bd41c` with
`GATE1_PYTHON=/Users/yusuf/.venvs/video-intelligence-pipeline-gate1-pytest833/bin/python`.

| Command | Result |
| --- | --- |
| `PYTHONPATH=src "$GATE1_PYTHON" -m pytest tests/gate1 -q` | `247 passed`, exit 0 |
| `PYTHONPATH=src "$GATE1_PYTHON" -m pytest tests/gate1 -q` (integration subset) | `80 passed`, exit 0 |
| `"$GATE1_PYTHON" scripts/verify-gate1.py --schemas --synthetic-only --m2` | `GATE1_VERIFY_OK`, exit 0 |
| `"$GATE1_PYTHON" -m compileall -q src/gate1 tests/gate1 scripts/verify-gate1.py` | exit 0 |
| `git diff --check` | exit 0 |
| tracked-secret scan (high-confidence key prefixes / private-key headers) | no matches |
| prohibited-runtime-artifact scan (`models`, `media`, `produced` caches, `qdrant_storage`, `output`, …) | none present |
| tracked binary/database artifact scan (`.db`, `.sqlite`, `.pt`, `.safetensors`, …) | no matches |
| `git rev-parse HEAD:docs/architecture/CANONICAL_CONTRACTS.md` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, unchanged |

---

## 4. M2 acceptance matrix — M2-01 … M2-10

All rows evidenced at the certified candidate.

| ID | Required evidence | Result |
| --- | --- | --- |
| M2-01 | Gate-1 contract/schema namespace exists without modifying canonical shared contracts | PASS — `schemas/gate1/` is disjoint from `schemas/gate0/`; `CANONICAL_CONTRACTS.md` unchanged; `test_m3_canonical_shared_contract_is_not_owned_by_gate1` |
| M2-02 | Per-comparison schema requires question, estimand, changed axis, pinned controls, arm identities, metric/decision rule, validity rules, dependency refs, policy eligibility | PASS — `schemas/gate1/comparison_contract.json` `required` covers all groups; validator rejects each missing/typed defect |
| M2-03 | Descriptor schemas project canonical `space_id`/`representation_id` identity with no rival compatibility identifier | PASS — `capability_descriptor.json` requires `space_id`, defines no rival field and no arm-level `representation_id`; `representation_id` required only in the embedding payload |
| M2-04 | Operation-specific result contracts, with the common envelope separate from operation payloads | PASS — `embedding_result.json` requires separate top-level `envelope` (16 fields) and `payload` (7 fields) with zero overlap |
| M2-05 | Fail-closed comparison-eligibility validator; synthetic parked dependency allowed, real mode refuses without an eligible exact Gate-0 SHA | PASS — `ContractError` on missing controls, axis drift, incompatible representation use, ineligible policy, malformed provenance; real mode rejects a null or continuation-base Gate-0 SHA |
| M2-06 | No provider/network/model-download dependency; explicit zero-egress boundary | PASS — AST import audit over `src/gate1` shows stdlib + `gate1` only; `--synthetic-only` passes; receipt asserts zero provider calls and zero egress bytes |
| M2-07 | Ranking/arm interfaces have no gold/judgment input path; evaluation consumes judgments only after candidate production | PASS — `rank_arm(query, candidates)` exposes no label parameter; the evaluator does not import adapters or the ranker; the runner opens judgments only after all ranking completes |
| M2-08 | Reporting keeps `benchmark_status` separate from winner/conclusion text; no PASS when validity is false | PASS — canonical status enum only; `conclusion` is a separate field; invalid protocol yields `INVALID_PROTOCOL` and no outcome claim |
| M2-09 | Artifact/run identities and rebuild references present for all outputs including failures/omissions | PASS — run/digest identity on every artifact; `failure_ledger.json` is run- and comparison-bound; omitted candidates remain `coverage_status=FAILED` with `rank=null` |
| M2-10 | Deterministic verifier validates the complete synthetic artifact set and fails closed on unexpected/missing artifacts | PASS — `--m2` verifies the committed produced root; closure, digest recomputation, reference resolution and outcome recomputation all fail closed; exit code 30 |

---

## 5. M3 acceptance matrix — valid cases V01 … V07

| ID | Case | Result |
| --- | --- | --- |
| M3-V01 | Same-operation comparison, exactly one changed axis, controls pinned | PASS — validity `VALID`; Arm A `0.5`, Arm B `1.0`, delta `+0.5`; `benchmark_status=PASS`; deterministic report |
| M3-V02 | Exactly tied arms under the preregistered tie rule | PASS — equal arm values, delta `0.0`, `FAIL`, conclusion `NO_MEANINGFUL_ADVANTAGE_DEMONSTRATED`; byte-stable ordering across repeated runs |
| M3-V03 | Explicit partial coverage / omissions | PASS — omission retained as a visible failed coverage row and failed operation record; validity stays `VALID`; status `FAIL` with `COVERAGE_INCOMPLETE` |
| M3-V04 | Valid quality failure under a frozen protocol | PASS — validity `VALID`, status `FAIL`, `failure_class=QUALITY` |
| M3-V05 | Valid resource/operability failure under a frozen protocol | PASS — validity `VALID`, status `FAIL`, `failure_class=RESOURCE_OPERABILITY`, recorded in the run-bound ledger, and the fault changes the frozen protocol digest |
| M3-V06 | Complete retained inputs rebuilt twice | PASS — identical identity digests, run id, frozen protocol digest, rankings, report and status; volatile `wall_time_ms` excluded from identity; execution authority SHA is provenance only |
| M3-V07 | Retention removes a rebuild-required artifact while preserving permitted tombstone/provenance | PASS — exact rebuildability refused (`EXACT_REBUILD_UNAVAILABLE`), post-retention root fails the ten-file closure, tombstone carries only id/type/payload digest/producer ref/availability with no locator, path, credential, request body or environment value |

---

## 6. M3 acceptance matrix — invalid cases I01 … I10

Every case is rejected fail-closed and produces no winner or PASS claim.

| ID | Condition | Result |
| --- | --- | --- |
| M3-I01 | More than one material changed axis while claiming a one-axis comparison | PASS — `ContractError`; no material descriptor field outside the declared treatment may differ |
| M3-I02 | Required pinned control absent or silently different | PASS — missing and altered pinned controls both rejected |
| M3-I03 | Source-disjointness violation | PASS — overlapping development/evaluation partitions rejected |
| M3-I04 | Gold/judgment data reaches ranking/arm code | PASS — `judgments.jsonl` rejected as a ranking input; ranker has no label parameter |
| M3-I05 | Mixed/incompatible canonical spaces scored as compatible | PASS — ranker rejects query/candidate space and dimension mismatch; verifier rejects a payload whose space disagrees with its arm descriptor |
| M3-I06 | Missing or inconsistent identity/provenance/run/config digest | PASS — missing config digest, corrupt reference digest and dangling artifact reference all rejected |
| M3-I07 | Governed arm/artifact lacks an effective eligible policy decision | PASS — `DENY`, `EXPIRED` and `REVOKED` all fail closed |
| M3-I08 | Provider-shaped synthetic record claims an unobserved resolved backend | PASS — descriptor and envelope overclaims both rejected; `NOT_OBSERVED` cannot be upgraded |
| M3-I09 | Threshold, metric, arm configuration, tie rule, retry rule or changed axis modified inside a frozen run | PASS — contract threshold/tie/retry, descriptor, policy, source partition and synthetic fault mutations all change the frozen protocol digest and are rejected |
| M3-I10 | Report attempts PASS while validity is false or a required failure/coverage record is missing | PASS — PASS with false validity, missing failure record, and ledger/report disagreement all rejected |

### 6.1 Outcome-integrity cases added during certification

M3 certification falsified an earlier state of the verifier: a forged
`benchmark_report.json` and a swapped rank order in `ranked_candidates.jsonl`
were accepted, because the frozen protocol digest covered the comparison
*inputs* but nothing anchored the *outcome* artifacts. The verifier now rebuilds
the rankings from the frozen embeddings and the report from those rankings plus
the judgments, and requires the stored artifacts to equal that deterministic
result. Regression cases: `test_forged_report_arm_values_are_rejected`,
`test_forged_report_primary_value_is_rejected`,
`test_forged_report_conclusion_is_rejected`,
`test_forged_report_status_is_rejected`, `test_forged_ranking_order_is_rejected`,
`test_forged_ranking_score_is_rejected`,
`test_forged_coverage_accounting_is_rejected` (7 tests; RED observed as 7
failures before the fix).

---

## 7. Independent certification

Certifiers were read-only, run from one frozen SHA, and independently reproduced
by the parent.

### Wave at candidate `9b458060b50fc0ece81c5c52f225480d9f2d166f` (superseded)

| Certifier | Verdict | Disposition |
| --- | --- | --- |
| Contracts/schemas | CONFIRMED | M2-01…10, V01–V05 PASS |
| Determinism/invalid matrix | CONFIRMED_WITH_CONDITIONS | V06, V07, I01–I10 PASS; falsified the outcome artifacts and found the gap fixed above |
| Receipt/scope | CONFIRMED | scope, import, prohibited-artifact and receipt audits PASS; 10 receipt probes exit 30 with a non-vacuity control |

### Wave at `CERTIFIED_CANDIDATE_SHA = 2db80cdc666ef28e00e078db53d107b00a2bd41c`

| Certifier | Verdict | Disposition |
| --- | --- | --- |
| Outcome anchor | CONFIRMED | Recomputes rankings + report; certifier-2 probes rejected; 9 further falsifications (status, judgment, vector, row deletion, rank and primary values) rejected; control accepted; no over-rejection |
| Row sweep | CERTIFIED | 247 tests pass; 80 integration pass; `GATE1_VERIFY_OK`; all M2-01…10, V01–V07, I01–I10 rows PASS |
| Scope/audit | CONFIRMED | changed paths all Gate-1-owned; imports stdlib + `gate1` only; no prohibited artifacts; receipt boundary intact |

Non-blocking observations retained from certifiers: the spec's M2/M3 matrices
self-describe as "proposed for freeze by owner approval" and rows are mapped by
test name/content rather than literal row tags; `real_model_provider_claims` is
the string `NOT_OBSERVED` rather than a boolean; `execution_authority_sha` and
`spec_sha` name commits rather than blobs; V01's "validity before outcome
calculation" is asserted only by its terminal status; and real mode accepts any
40-hex Gate-0 SHA other than the continuation base, because eligibility against a
receipt that does not yet exist cannot be tested. None of these is a blocker.

---

## 8. Synthetic evidence boundary

```json
{
  "spec_sha": "d39fad8412b904d7d79cad8e15688bd4b348991f",
  "execution_authority_sha": "b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4",
  "canonical_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
  "execution_mode": "SYNTHETIC",
  "real_benchmark_executed": false,
  "provider_calls": 0,
  "network_egress_bytes": 0,
  "protected_media_used": false,
  "model_download_or_change": false,
  "winner_observed": false,
  "real_model_provider_claims": "NOT_OBSERVED",
  "gate0_terminal_sha": null,
  "gate_promotion": false
}
```

The synthetic fixture result — Arm A `Hit@1 = 0.5`, Arm B `Hit@1 = 1.0`, delta
`+0.5` — is **TEST FIXTURE EVIDENCE ONLY**. It is not a real model result, a
provider result, a real Gate-1 winner, archive-performance evidence, or a
production metric default.

### Still `NOT_OBSERVED` / parked

- real Gate-1 benchmark execution and its question;
- an exact terminal validity-bearing Gate-0 milestone/receipt SHA;
- corpus authority and real label reviewers;
- provider/cloud credentials, execution and measured capability;
- real local model identity and execution;
- additional operation-class adapters and any cross-operation abstraction;
- ANN comparison or vector-service adoption;
- production persistence/scale infrastructure (Gate 2);
- editing/render/QC semantics (Gate 3);
- shared-contract change, canonical-main integration and Gate promotion.

`865c55c30147eb5320a80b70344f6201f98332f8` (Gate-0 continuation base) remains
explicitly unusable as the real-execution prerequisite.

---

## 9. Changed paths

63 tracked paths, all confined to `schemas/gate1/`, `src/gate1/`, `tests/gate1/`,
`scripts/verify-gate1.py`, `requirements/gate1.lock`, plus one additive
`.gitignore` line for the git-ignored Gate-1 execution ledger. No
`docs/architecture/`, `docs/portfolio/`, `docs/project/`, Gate-0, Gate-2 or
Gate-3 path was modified. This receipt and the Gate-local coordinator state
update are the only documentation changes, committed after certification.
