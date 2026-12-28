# OP05-C12 Study Readiness Receipt

**Campaign / lane:** `VIP-CODEX-OPERATIONAL-PRODUCT-COMPLETION-05` / `OP05-C12`

**Candidate reviewed:** `codex/op05-c12-study-readiness` at `6d8290d5e291b72699603986a6c086088301535a`, tree `1057b22a88f937c4bfac13a9b30e06aaa0b82741` (assigned clean worktree before this receipt was added).

**Disposition:** `PREPARED_ONLY`. This receipt records model-free readiness and current-candidate contract inspection. It does not freeze or execute the study and does not accept gold.

## Authority and outcome boundary

- `GOLD_ACCEPTED=false`; `human_gold_accepted=false`; `STUDY_EXECUTION=NOT_AUTHORIZED`.
- No query was run against a live corpus. No real or private media, model, MPS, provider, or network activity was used.
- No human judgments or human gold labels were created or accepted; no corpus answers or utility results were created or inferred. Synthetic independent/adjudicated labels are created by fixture builders in `scripts/vip_prep/c12_dry_run_prep.py` and are not human evidence.
- No source code, test, protocol, or freeze manifest was changed. The only authorized output is this candidate-bound receipt.

## Readiness requirements and current evidence

| Requirement | Current candidate evidence / disposition |
|---|---|
| Query-specific attribution | `docs/superpowers/specs/2026-12-26-vip-c12-study-protocol-readiness.md` specifies 24–30 query slots, stable IDs, category, novelty, answerability, explicit `confirmed_no_match`, query disjointness from B23 smoke/negative intents, and pre-result freeze. `StudyRunSpec` carries query records, explicit query-answerability entries, gallery size, source and corpus digests, per-arm config digests, model/tool identity, and run identity. The live C22 query strings and truth assignments remain `NOT_OBSERVED` and must stay in the restricted freeze record, not this Git receipt. |
| Scoring and pairing | `src/vip_fvs/retrieval_study_run.py` contains `StudyRunSpec`, `ArmSpec`, B22 and metadata adapters, `run_study`, a complete query × arm ledger, fixed primary Top-5 and secondary Top-10 metrics, and secondary Top-1/Top-3 metric bundles. The focused scorer and adapter unit files passed below. |
| Blinding and private attribution | The scorer creates opaque HMAC-derived judge IDs and separates public judgment records from private resolvers/rankings. C22/C23 still require a local/server-side resolver and neutral display that prevents arm, rank, score, source identity, filenames, and candidate locators from reaching judges. This operational view was not run or observed. |
| Independent scoring and label lock | The scorer accepts independently frozen label pairs and computes video-level and moment-level agreement separately. C23 requires two qualified humans to judge independently, preserve both original label sets before adjudication, and use a separate adjudicator for disagreements without ranking information. Synthetic fixtures cannot fulfill these roles. |
| Admission and freeze | C22 requires a digest-bound C11 admission of 5–10 eligible rights-cleared videos with source hashes, retention limits, and lineage groups; a bounded B12/B23 runtime and sampling profile with exact model/processor/tokenizer and configuration digests; the frozen C12 query/answerability manifest; and independent pre-result approvals. The study cannot leave `PREPARED_ONLY` before all are jointly frozen and approved. |
| Missingness, negatives, and decision | Preserve `COMPLETED_EMPTY`, explicit abstention, failed/missing/not-run pairs, `UNJUDGED`, and `CANNOT_JUDGE` as distinct states; retain denominators and uncertainty bounds. Keep confirmed-no-match false positives separate. Top-5 remains immutable primary; Top-1/Top-3/Top-10 are diagnostics and cannot replace it after results. C24 must recompute against frozen human labels and record positive, negative, or inconclusive disposition. |

### Candidate-specific reconciliation

The readiness spec’s §2.2 notes that C21 did not populate Top-1/Top-3 directly in the historical RC03 scorer and names a C21/C24 recomputation path. That statement is historical for this candidate: the current `StudyRunResult` and `run_study()` define and populate `secondary_metrics_k1` and `secondary_metrics_k3`, and the focused unit module includes corresponding tests. Static inspection also found explicit complete-answerability validation and separate video and moment independent-label paths. The synthetic dry-run and focused tests below executed successfully in the existing project environment. Their synthetic labels and metrics remain fixture behavior only.

## Model-free validation

The first attempt using the shell-default Python failed before fixture execution because that interpreter lacked Pillow; pytest was also absent there. Recovered using the already-existing project interpreter, without installing or changing dependencies. The actual interpreter path is intentionally represented portably below:

```text
Environment: <EXISTING_PROJECT_PYTHON>
Python 3.13.18; pytest 8.3.3; Pillow 13.0.0
PYTHONPATH=src:experiments:scripts PYTHONDONTWRITEBYTECODE=1 <EXISTING_PROJECT_PYTHON> scripts/vip_prep/c12_dry_run_prep.py
```

**Result:** exit `0`. The entrypoint emitted its JSON summary to stdout; no `--json-out` file was requested. It reported `synthetic_only=true`, `gold_accepted=false`, `human_gold_accepted=false`, and `study_execution=NOT_AUTHORIZED`; 28 synthetic query slots, a 5-video synthetic gallery, exhaustive answerability and incomplete-answerability refusal, Top-1/Top-3 recomputation parity, both video and moment independent-agreement fixture paths, and zero-score-leakage checks. These are synthetic mechanics results only.

The output `artifact_digest` is **per-run and nondeterministic**: the dry-run creates fresh 32-byte seeds with `secrets.token_bytes()` for study runs; the scorer derives HMAC judge IDs and public ordering from those seeds, and the artifact digest binds the resulting public judgments, private resolvers/rankings, labels, and metrics. This run printed `ba3621d2855187d4559c5c2312c3c7a17d37f8863524f40214cc989a2ba6d4ef`. The parent independently reported `b3bca7f96357e4228c650eefdf3fb5a6f500f7c946819add4a6647f78f522073` from the identical command/environment. The differing values are not a deterministic-output mismatch; neither digest is a frozen study identity or accepted evidence. The other synthetic checks passed in both observations.

Ran the focused current-candidate scorer and adapter unit files under the same existing interpreter:

```text
PYTHONPATH=src:experiments:scripts PYTHONDONTWRITEBYTECODE=1 <EXISTING_PROJECT_PYTHON> -m pytest -q -p no:cacheprovider tests/vip_fvs/unit/test_retrieval_study_run.py tests/vip_fvs/unit/test_retrieval_study_adapter.py
```

**Result:** exit `0`, `71 passed in 0.32s`. No broad test suite was run. This validates only the focused model-free scorer/adapter unit tests and synthetic fixture behavior; it does not validate corpus relevance, human agreement, live blinding UX, or utility.

## Exact remaining dependencies and handoff

1. **C11:** Custodian must admit and digest-bind the eligible 5–10 source set, rights/retention constraints, immutable source identities, and lineage groups. Current C11 admission is not established in this receipt.
2. **B12/B23:** The bounded runtime/sampling profile and all arm configuration identities must be established; B23’s non-scored smoke/negative intents must be available for disjointness checking. No model or MPS activity is authorized by this preparation receipt.
3. **Joint C22 freeze:** Study Lead, C11 Custodian, and Principal Architect/Owner must approve and digest-bind C11 + B12/B23 + C12 inputs, scoring rules, thresholds, lineage partition, and query disjointness before any scored ranking is inspected. C21 interface readiness is a prerequisite to the paired run.
4. **C23 genuine independent humans:** Two qualified independent human judges and an adjudicator must be designated and authorized. AI consensus or synthetic labels do not substitute for human gold. C23 remains held until C22 and human authorization.
5. **C24:** Only after an authorized C22 run and locked C23 labels may the analyst recompute the preregistered metrics, uncertainty and sensitivity diagnostics and issue a utility disposition.

Until these conditions are met, keep `PREPARED_ONLY`, `GOLD_ACCEPTED=false`, `human_gold_accepted=false`, and study execution unauthorized. No live corpus query, media viewing, model load, or human evaluation is implied by this receipt.
