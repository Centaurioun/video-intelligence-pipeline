# VIP-RUL-130A — Retrieval Utility Pilot Execution Readiness

**Status:** `PREPARATION_COMPLETE / EXECUTION_BLOCKED_PENDING_OWNER_AUTHORIZATION`
**Prepared:** 2026-12-16
**Controller:** successor Orchestrator `01a27cae-eb8f-72b1-901f-f27eb53a39a7`
**Evidence baseline:** RUL-129 certified product `c3442fee04ad0f80fae7c28f6d5e4fa3a4e140cf`, tree `5335c84ddc9d327cf12fe56ec29ebcf2efb9789e`; verified engineering branch head at preparation `6982465e2fbbedf0e887120f65829673f32995da`; canonical main observed `8b726fdb38835b808deddf6a654b22575abb3889`.

## 1. Durable-state finding

A fresh search of the authorized engineering lineage found no prior RUL-130A
receipt, decision, or commit. RUL-129 provides a complete exploratory pilot
design, but labels this work as preparation only and leaves media, model/runtime,
human-judgment, compute, privacy, and retention approvals outstanding. RUL-130A
was therefore incomplete as a separately attributable readiness checkpoint.
This packet closes the bounded preparation task; it does not assert that a
pilot is ready to execute.

Source decisions and constraints are in
[`RUL-129 discovery-first decision packet`](2026-12-16-rul129-discovery-first-decision-packet.md),
especially Track A and its six-cycle challenge. That packet remains unchanged.

## 2. Prepared pilot envelope

- **Question:** does bounded text-to-sampled-visual retrieval improve human-
  judged discovery of useful moments over a transparent metadata-only baseline
  on a small rights-cleared corpus?
- **Corpus:** 5–10 Owner-selected source videos with per-source identity,
  revision, explicit local analysis and frame extraction rights, embedding and
  derivative retention rights, judge-display permissions, expiry/revocation,
  and disposal conditions. No corpus is selected or admitted here. Fewer than
  five admitted sources makes the study `INCONCLUSIVE` and stops it.
- **Arms:** frozen deterministic metadata-only baseline versus one EG2
  text-to-sampled-visual candidate. Same admitted videos, candidate windows and
  frozen queries in both arms. No second model, generated-caption baseline,
  provider arm, or index redesign.
- **Candidate profile:** `google/embeddinggemma-2`, Sentence Transformers with
  local PyTorch MPS, and existing sampling path. This is a profile proposal,
  not a complete executable pin. Immutable model/processor digests, package
  lock and runtime versions, device/backend, sampling/preprocessing and
  configuration digest are `NOT_OBSERVED`; no values are inferred from public
  examples or the pinned cookbook source commit.
- **Queries and judgments:** prepare and freeze 24–30 English queries after
  corpus admission, across metadata-obvious, semantic paraphrase, visual
  appearance/context/action, ambiguous, cross-video and deliberate no-match
  strata. Two independent blind judges label randomized results
  `USEFUL`, `PARTLY_USEFUL`, `NOT_USEFUL`, or `CANNOT_JUDGE`. Preserve original
  labels and separately record disagreement adjudication.
- **Metrics:** pre-register K=5 and K=10; per-query useful-result rate, query
  coverage, admitted-video coverage, no-match false-positive rate, paired
  candidate-minus-baseline differences, judge agreement/adjudication, and
  failure categories. Report denominators and descriptive uncertainty; do not
  infer population significance from 5–10 videos.
- **Provenance/time:** bind each judged candidate to source occurrence and
  revision, stream index, integer source PTS, rational timebase, candidate
  window, query ID, arm/profile/configuration, run/attempt, and artifact
  identity. Frame identity is present only when actually known. Semantic time
  estimates never become frame-accurate claims.
- **Provisional success threshold:** Owner adjudication is required before
  registration. RUL-129 proposed at least +10 percentage points in K=5 useful
  result rate and query coverage, gains across multiple sources/strata, and no
  material no-match false-positive increase. These are exploratory thresholds,
  not formal Gate criteria.

## 3. Readiness blockers and required Owner decisions

| Readiness item | Current status | Required decision/evidence before execution |
|---|---|---|
| Source selection and rights | `NOT_OBSERVED` | Owner names each source and grants local read/process, temporary frame extraction, embeddings/indexes, human review/display, retention, revocation and disposal scope. |
| Model/runtime immutable pin | `NOT_OBSERVED` | After acquisition is separately authorized, a bounded preflight records exact checkpoint and processor digests/revisions, code/package versions, device/backend, preprocessing and configuration identity. No artifact is downloaded or loaded in RUL-130A. |
| Query set and rubric | Proposed only | Study owner freezes queries, metadata fields, randomization, rubric, K, denominators and thresholds before any scored result is viewed. |
| Human judgment and disclosure | `NOT_OBSERVED` | Owner approves named judge access, blinding procedure, disclosure and private-label handling. |
| Compute/storage/retention | `NOT_OBSERVED` | Owner approves source duration/bytes, frame/sample ceiling, runtime, memory, scratch/index disk and retention/deletion periods. |
| Network/effect boundary | `NOT_OBSERVED` | Owner approves an enforceable offline/egress-denied operating envelope and evidence. Environment flags alone are insufficient. |
| Gate/product disposition | Not in scope | This exploratory result cannot change Gate maturity, product acceptance or product scope. Separate adjudication would be required. |

**Execution gate:** do not start sampling, indexing, model acquisition/loading,
inference, package installation, judging, or provider/network activity until the
applicable Owner approvals are explicit and a separate bounded execution
directive releases them. A model ID and a design packet do not constitute
authorization.

## 4. Resource, retention, reproducibility, and abort controls

Before any future authorized run, freeze maximum video count, duration and
bytes; sampled windows per source; wall-clock runtime; peak memory; scratch and
index storage; and retention periods. Keep private source paths, source-bound
hashes, frames, embeddings, query-to-source mappings and raw judge labels out of
public Git. Store a local attributable run receipt with software/model/config
identity, rights record references, source revision, environment boundary,
resource totals, per-arm denominator and abort outcome.

Abort immediately on missing or revoked rights; source identity/integrity
mismatch; unexpected egress; resource ceiling breach; lost PTS/timebase or
provenance; unapproved disclosure; inability to revoke access or dispose of
derivatives; or model/runtime identity mismatch. Preserve a minimal private
abort receipt and do not widen authority to recover the run.

## 5. Dependency order and disposition

```text
Owner corpus/right approvals ─┬─> exact model/runtime pin after separately
                              │   authorized acquisition/preflight ─┐
                              └─> frozen query/rubric/baseline ──────┴─>
                              paired single-writer run ─> blinded labels ─>
                              metric reconciliation ─> Architect/Owner decision
```

Corpus rights are a hard gate. Query/rubric preparation can proceed
independently of model artifact selection, but both must be frozen before a
paired run. Index/run ownership remains single-writer; independent blinded
judging may be parallel only after the run, with private labels kept separate
until freeze.

**RUL-130A disposition:** preparation complete; execution readiness is blocked
on the decisions above. The immediate next action is Principal Architect
adjudication of this readiness packet and request for the exact bounded Owner
authorizations, not RUL-130B and not pilot execution. The exploratory pilot is
not Gate 0 certification, Gate 1 promotion, archive-scale evidence, or product
acceptance.

## 6. Six-cycle readiness challenge

1. **User value:** evaluates human-judged useful moment discovery, not successful
   inference or throughput.
2. **Evidence:** existing component tests and historical studies do not supply
   current multi-video human-gold utility evidence.
3. **Fair comparison:** both arms share corpus/windows/queries; metadata fields,
   ranking and thresholds freeze before judgments; blind randomization includes
   deliberate no-match requests.
4. **Temporal integrity:** each claim retains source-native integer PTS and
   rational timebase; semantic timestamps remain estimates.
5. **Authority and privacy:** absent rights, exact artifact pin, offline
   boundary, judge disclosure, retention and budgets fail closed.
6. **Decision value:** positive, negative, and inconclusive outcomes all have a
   decision consequence; none is promoted to a Gate or product claim.

**Not performed:** no media access or processing, model/package acquisition or
loading, inference, indexing, provider call, app/Bridge launch, sandbox
experiment, product edit, or Gate action.
