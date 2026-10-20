# ROOT D — Gate 1 Frontier Reconciliation Run

**Run ID:** `run-20261020-root-d-gate1-frontier`
**Root:** `ACTIVE_ROOT=D` — Gate 1: Representation / Capability Benchmark
**Gate question:** which representation, modality, model, provider, or retrieval capability deserves broader study?
**Executor:** DeepSeek Harness (`deepseek-flash`), controller profile `docs/portfolio/portfolio-v1/DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md`
**Write class:** documentation-only ledger. No source, test, schema, model, media, provider, network, or benchmark work was performed.

---

## 1. Identity and base bindings

| Binding | Value | Class |
| --- | --- | --- |
| Canonical `main` = `origin/main` | `bae340ae6588ee4a873aab6c61c90033cfc5f811` | `MEASURED` (`git fetch --prune origin`; no advancement) |
| Administrative bootstrap commit | `b3d54620a5aa5511a2e46bed86bd1f75d4b595f9` | `MEASURED` (`SOURCE-AUTH admin-commit`, independently resolved by `scripts/verify-workspace.sh`) |
| Execution branch | `root-d/gate1-representation-benchmark-20261020` | — |
| Execution worktree | `.worktrees/root-d/gate1-20261020` | — |
| Branch base | `bae340ae6588ee4a873aab6c61c90033cfc5f811` | `MEASURED` |
| Registered write root | `SOURCE-AUTH current-write-root=NONE`, `current-root-identity=NOT_OBSERVED` | `MEASURED` |
| Enumerated source paths | 123 tracked source paths, `unauthorized-count=0` (88 frozen baseline + 66 post-baseline authority paths) | `MEASURED` |

The administrative bootstrap commit matched the portfolio-reference bootstrap independently through the
repository's own source-authorization resolver. No source-write authority is registered for this branch:
any **new** file under the enumerated source roots would classify `UNAUTHORIZED` and fail the boundary.

---

## 2. Authority state (what is and is not authorized today)

Authority precedence applied: `AGENTS.md` → `docs/INDEX.md` reading order and its rule that current verified
repository evidence supersedes stale handoff text → `ADR-0002` → migration preparation pack
(`00`, `01`, `19`, `26`) → benchmark pack `B00`–`B17` → mutable project handoff `docs/project/01`–`02` →
historical reviewer memo `docs/research/astra/01-gates.md`.

- `ADR-0002` is `ACCEPTED` as a decision but explicitly "does not authorize that work to begin now"
  (`docs/decisions/ADR-0002-…md:9,11,13,74,463`).
- Preparation authority: creating documentation/preparation artifacts is allowed
  (`docs/migrations/siglip2-post-completion/01_AUTHORITY_SCOPE_AND_ACTIVATION.md:14-25`).
  Real benchmark model/media execution is not.
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md:272-273`: "Reversible benchmark preparation may be
  planned only when separately authorized".
- Atlas authority backlog: `AUTH-02 Real Gate-1 benchmark outcome and winner selection = BLOCKED_AUTHORITY`
  and not in the active H0 denominator (`.orchestration/remaining-work/atlas/authority-backlog.json`).
- No Gate-1 execution grant exists in `docs/` or `.orchestration/`.
- The historical Gate-1 synthetic M2/M3 grant epoch is **exhausted**; its receipt lives only on
  `controller/gate1/portfolio-v1` (`fdb39ea358cbf8690321df2790696669818d91d6`), which is **not** an ancestor
  of canonical `main` (`MEASURED`, `git merge-base --is-ancestor` exit 1).

---

## 3. Verification evidence

All commands were executed in the run worktree at base `bae340ae6` (or against an extracted historical tree),
with the mandated project interpreter `.venv/bin/python` (Python 3.14.7, pytest 8.3.3).

### 3.1 Canonical-main Gate-1 surface

| # | Command | Result |
| --- | --- | --- |
| E1 | `.venv/bin/python scripts/verify-gate1.py --schemas` | `PASS`, exit 0 |
| E2 | `PYTHONPATH=src:. .venv/bin/python -m pytest tests/gate1 -q` | `120 passed in 1.12s`, exit 0 |
| E3 | `.venv/bin/python -m gate1.cli run-generated --case-id positive_one_axis --output-dir <tmp>` | exit 0; 10-artifact closure; `validity=VALID`, `benchmark_status=PASS`, `conclusion=SYNTHETIC_ONLY_NO_REAL_WINNER_OR_PROMOTION_CLAIM`, `arm_values={"arm_a":0.0,"arm_b":1.0}`, `primary_metric_id=macro_hit_at_1` |
| E4 | `.venv/bin/python -m gate1.cli verify-generated --artifact-dir <tmp>` | exit 0 |

`MEASURED`: canonical `main` carries a deterministic, local-only, **2-arm** generated-fixture protocol harness
plus an independent artifact verifier. It has no model, media, provider, or network path.

### 3.2 Historical certified Gate-1 evidence (reproduction)

Tree `2db80cdc666ef28e00e078db53d107b00a2bd41c` extracted read-only with `git archive` (no checkout, no worktree
or ref mutation): 491 files.

| # | Command | Result |
| --- | --- | --- |
| E5 | `PYTHONPATH=src .venv/bin/python -m pytest tests/gate1 -q` | `247 passed`, exit 0 |
| E6 | `PYTHONPATH=src .venv/bin/python -m pytest tests/gate1/integration -q` | `80 passed`, exit 0 |
| E7 | `.venv/bin/python scripts/verify-gate1.py --schemas --synthetic-only --m2` | `GATE1_VERIFY_OK`, exit 0 |

Verdict: `HISTORICAL_M3_EVIDENCE_REPRODUCED`. The recorded `M3_SYNTHETIC_READY` certification commands, counts
and exit codes reproduce today. The certification receipt itself sits one documentation commit later at
`fdb39ea35`, not inside the candidate tree.

### 3.3 Three-arm benchmark preparation package

`docs/benchmarks/siglip-three-way/` = 18 artifacts (`B00`–`B17`); `docs/migrations/…/02_PACKAGE_MANIFEST.yaml`
records `benchmark_pack_state: COMPLETE`, `execution_authorized: false`.

`MEASURED` in this run:

- `B10_result-schema.json` is valid JSON and meta-validates as JSON Schema draft 2020-12 (22 required fields,
  `candidate` enum = `VIP_V1_BASE` / `VIP_V2_BASE` / `VIP_V2_SO400M`);
- `B04`, `B06`, `B17` CSV headers are consistent with the protocol texts and carry integer `pts` plus rational
  `time_base_num`/`time_base_den` fields (source-native temporal evidence preserved);
- `B16_PRE_EXECUTION_FREEZE_CHECKLIST.md` contains 60 unchecked predicates and both decision boxes unchecked —
  no freeze may be claimed; `B15` contains 83 unchecked post-run audit predicates and `B14` 74 unchecked
  failure/bias predicates;
- cross-document naming is consistent where it matters: `B09` uses all three frozen candidate IDs, `B13` uses all
  four frozen outcomes, and `B07`/`B12`/`B13` share the Success@1/5/10, nDCG@10 and Irrelevant@K vocabulary;
- checklist ID sets are unique (`B16`: 58 bold IDs, no duplicates).

`NOT_OBSERVED`: any corpus manifest, B17 sample plan, query set, relevance judgments, per-arm identities,
resource envelope, or benchmark execution. No SigLIP three-way benchmark software exists on canonical `main`.

---

## 4. Reconciliation findings

| ID | Finding | Severity | Evidence |
| --- | --- | --- | --- |
| G1-F01 | Canonical `main`'s Gate-1 harness is a **distinct later reimplementation** of the 2-arm synthetic-fixture capability class, added wholesale (single-parent) by `5f0cf24e308283cf43567d5ae3719e544458ebb9` ("Integrate exact accepted D05 dependency closure"); it is not the certified artifact `2db80cdc…`. | MATERIAL | `MEASURED` |
| G1-F02 | `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:491` cites `docs/gates/gate1/synthetic-readiness-receipt.md` as the readiness receipt, but `docs/gates/` does not exist on canonical `main`; the receipt exists only at `fdb39ea35`. | MATERIAL | `MEASURED` |
| G1-F03 | Both lineages hard-cap comparisons at exactly two arms: canonical `schemas/gate1/comparison_contract.json` `arm_ids` `minItems=maxItems=2` and `src/gate1/evaluation.py:47-48`; historical candidate `types.py:44`, `validator.py:95,207`. The frozen three-arm benchmark protocol cannot be expressed. | BLOCKING (for synthetic 3-arm work) | `MEASURED` |
| G1-F04 | No three-arm benchmark implementation exists on `main`: no SigLIP candidate identities, no 768/1152 dimension handling in `gate1`, no corpus/qrels generator, no CLI arm/model/seed/dims surface, and no metric beyond macro `hit@k`. `B09`/`B10` have no implementing code. | BLOCKING | `MEASURED` |
| G1-F05 | Canonical fixture vectors are 2-D hand-authored literals (`tests/gate1/fixtures/generated_cases.py`); there is no seeded 768-D/1152-D fake-vector generator, so synthetic rehearsal scope `23_SYNTHETIC_REHEARSAL_SPEC.md` S1/S2 is unimplemented at the benchmark layer. | MATERIAL | `MEASURED` |
| G1-F06 | Benchmark metrics frozen in `B07` (primary `Success@5`, `nDCG@10`) are not implemented; only macro `hit@k` exists. | MATERIAL | `MEASURED` |
| G1-F07 | Arm-geometry enforcement is weak: `B10` requires `semantic_space_id` but not `embedding_dim`, `B11` dimension is a free integer, and no arm→expected-dimension map exists in `B00`/`B09`/`B13`, so a mismatched 768-D So400M manifest would validate. Mitigated only by human checklists `B14:94` / `B16:18`. | MATERIAL | `MEASURED` |
| G1-F08 | `src/vip_fvs/retrieval_adapter.py:31,113` hard-codes `_FAKE_EMBEDDING_DIM = 768`; the FVS fake path cannot express the 1152-D So400M profile, contradicting `10_TARGET_MODEL_PROFILE_DESIGN.md:243-248`. Only `experiments/persistent_local_index/embedding.py` is profile-parametric. | MATERIAL | `MEASURED` (source inspection) |
| G1-F09 | The migration preparation pack is stale against canonical `main` for facts it itself marks `REVERIFY_AT_V1_COMPLETION`: fixed `768*4` write geometry (`06:29`, `07:98,113`, `08:15,95`) is now profile-derived (`experiments/persistent_local_index/indexer.py:61-66`, `storage.py:331`); "no ModelProfile" (`07:253`, `10:274`) is now false (`model_profile.py:24,46`, including 1152); "no rehearsal code created" (`23:11`) is now false for synthetic 1152 storage/index/search tests; the V1 asset snapshot (`03:59`, `07:29`) predates the six-asset registry; `05_model-contracts.yaml:18-23` omits `image_preprocessing_digest` although it is identity-defining. | MATERIAL | `MEASURED` (source inspection; worker-audited, spot-checked by Lead) |
| G1-F10 | No completed post-completion refresh receipt exists on canonical `main` (only template `30_…`); the single instance is a `BLOCKED`-outcome receipt off-main (`229d08f…`). `docs/project/01` states the refresh remains `PENDING`. | BLOCKING | `MEASURED` |
| G1-F11 | Authority-evidence gap (Root B scope, recorded not acted on): `ADR-0002:521` still labels Task 2–5 synthetic slices `NOT_AUTHORIZED_FOR_EXECUTION` while T2–T5-SYN code is merged (`4e0f1eb6d`, `3d42ed625`, `2bbd2db0a`), and the pack cites no executed-grant receipt. | MATERIAL (cross-root) | `MEASURED` |
| G1-F12 | Repository verifier baseline on canonical `main` in a fresh worktree has 4 failures, none caused by this run: branch-name check (expected on a non-`main` branch), `reference-pack` curated sources absent locally, prototype `.env.local` absent in a fresh worktree, and a high-confidence secret-scan **false positive** in the tracked file `docs/audits/2026-10-08-branch-preservation-recovery-certification.json` (an audit-record filename whose `sk-` prefix plus a long task-packet token satisfies the `sk-[A-Za-z0-9_-]{20,}` pattern; it is not a credential). | MATERIAL (repo hygiene) | `MEASURED` |
| G1-F13 | Benchmark pack contains two dangling reference placeholders (`B16_COMPLETED_RECEIPT_REFERENCE`, `B17_COMPATIBLE_SAMPLE_PLAN_REFERENCE`) and template-only fill markers in `B02` (`<FILL_AFTER_BENCHMARK_FREEZE>`). | MINOR (intended template) | `MEASURED` |
| G1-F14 | `B10` requires `judgment_set_digest` and `run_manifest_digest`, but `B11`'s run-manifest template carries `judgment_protocol_version` only (no judgment-set digest) and cannot carry its own `run_manifest_digest`. A result therefore cannot be tied to a frozen judgment set through the run manifest alone. | MINOR | `MEASURED` |

---

## 5. Exact blockers to three-arm Gate-1 execution

| ID | Predicate | Status | Evidence |
| --- | --- | --- | --- |
| BLK-01 | V1 post-completion refresh (protocol 19) executed with a PASS receipt bound to the preserved V1 SHA | UNSATISFIED — `PENDING` | `docs/project/01:1`; template `30_…` only on `main` |
| BLK-02 | V2 Base implementation frozen and independently verified | UNSATISFIED — `BLOCKED` | `B00:32`; Gate B `BLOCKED` (`ADR-0002:531,543`; `01_AUTHORITY…:46-57`) |
| BLK-03 | V2 So400M implementation frozen and independently verified | UNSATISFIED — `BLOCKED` | `B00:33`; Gate B `BLOCKED` |
| BLK-04 | Corpus / sample plan / query set / relevance / metrics / performance / winner rules frozen with digests + completed `B16` | UNSATISFIED | `B00:36-44`; `B16` 0/60 checked; `B02` `template_state: TEMPLATE`; `B17` `DRAFT` |
| BLK-05 | Protected/archive-media execution authorization current | UNSATISFIED | `B00:45`; `AUTH-01 BLOCKED_AUTHORITY` |
| BLK-06 | Model acquisition/use authorization + immutable revisions/weights/processor identities | UNSATISFIED — `NOT_OBSERVED` | `AUTH-06 BLOCKED_AUTHORITY`; `05_model-contracts.yaml:59-62,107-110` |
| BLK-07 | Owner Gate-1 benchmark execution + winner-selection authorization | UNSATISFIED — never granted | `AUTH-02 BLOCKED_AUTHORITY`; `ADR-0002:11,13` |
| BLK-08 | Gate-0 terminal validity-bearing receipt (Gate-ladder predicate) | UNSATISFIED — `NOT_OBSERVED` | `docs/project/01:496-499,687-689`; Gate 0 still `M3_SYNTHETIC_READY` |
| BLK-09 | Task 0 implementation-entry readiness | `NO_GO_BLOCKED` | `ADR-0002:531`; `26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST` overlay |
| BLK-10 | Registered source-write root/slot for any Gate-1 implementation | UNSATISFIED — `current-write-root=NONE` | `scripts/verify-workspace.sh` SOURCE-AUTH resolver |

`B16` decision on the frozen evidence: `BLOCKED_DO_NOT_RUN` (not a run authorization, and not a maturity ruling).

---

## 6. Maturity ruling

- Historical Gate-local claim `M3_SYNTHETIC_READY` at `2db80cdc…` / controller head `fdb39ea35` remains valid
  **as branch-local historical evidence**, and its certification commands reproduce today.
- Canonical `main` freshly supports a **protocol-readiness** claim only: deterministic, local-only, 2-arm
  synthetic contract/ranking/evaluation/verification machinery, `120 passed` + schema registry `PASS`.
- Canonical `main` does **not** carry the certified artifact, the `docs/gates/gate1` readiness receipt, any
  three-arm capability, any 768/1152 handling, any model/provider/media observation, or any benchmark result.
- Therefore: **no maturity promotion, no reclassification, and no winner claim** are made by this run. Gate 1
  remains `PARKED_UPSTREAM_DEPENDENCY` for real execution, now with an exact and freshly verified gap list.

---

## 7. Next frontier

No source-level Gate-1 work is READY or authorized today. The only legally available advances are:

1. the bounded, model-free **synthetic three-arm protocol-extension slice** described in
   `OWNER_DECISION_PACKET.md` (requires a new exact owner grant **and** a source-authorization amendment);
2. a canonical documentation reconciliation of the Gate-1 readiness citation and maturity basis
   (requires owner direction because it mutates canonical project state);
3. waiting for the Gate-0 terminal receipt / Gate B path (no action available to this root).

---

## 8. Resource, ownership and side-effect release

- Heavy-resource leases consumed: **0** (`HEAVY_CPU: 0`, `FFMPEG_HEAVY: 0`).
- Source writes: **0**. Test/schema/model/media/provider/network execution: **0**.
- Git refs created: the run branch only; no sibling or administrative ref was moved; no canonical-`main` write.
- Worker slots: 5 read-only workers, all terminal.
- Branch/worktree: retained for durable handoff; may be removed once this run is dispositioned.

---

## 9. Limits of this run

`NOT_OBSERVED`: real benchmark execution; any model/provider capability measurement; V2 Base/So400M weights,
processor, revision or runtime identity; corpus, query, relevance or sample-plan artifacts; post-completion
refresh PASS receipt; Gate-0 terminal receipt; PR #121 repository material (absent from this repository's
`docs/` and `.orchestration/`; latest canonical merge observed is PR #98 at `bae340ae6`).
