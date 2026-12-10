# R255 — R254 Real-Source Exploratory Execution Receipt

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`

**Task:** `VIP07-R255-FIRST-REAL-SOURCE-EXPLORATORY-EVIDENCE-ADOPTION`

**Disposition:** `REAL_SOURCE_EXPLORATORY_EXECUTION_SUCCEEDED / ONE_RUN_AUTHORIZATION_CONSUMED / EVIDENCE_PUBLISHED`

## 1. Scope and evidence basis

This documentation-only receipt adopts the single R254 local exploratory execution. It was prepared from the Architect's R254-A03 authorization and R254-A04 disposition, the prior Controller terminal report, and only these four allowlisted local terminal JSON records: the supervisor record, exploratory result, consumed-reservation marker, and workload reservation. Their recorded SHA-256 digests are listed in section 6. No media derivative, source video, model weight, frame payload, or vector/index artifact was reopened. No model, inference, media, trust, admission, or provider operation was performed for R255.

The JSON records and their cross-record identities were reconciled locally. The operation and resource observations remain Controller-reported measurements preserved in those records; this documentation review does not independently reproduce model execution or inspect the underlying media.

## 2. Authorization and immutable execution identity

| Commitment | Value |
|---|---|
| Goal | `VIP07-R193-REAL-WORLD-QUALIFICATION` |
| R254 directive | `R254-ONE-RUN-LOCAL-EXPLORATORY-GRANT` |
| Candidate branch | `codex/vip07-r193-runtime-readiness-20261209` |
| Candidate commit / tree | `4563d09661fb3ccb01bc2bc75bd2fa67e9fd0dba` / `66d23121738aa3767522cde49a924f8f44041336` |
| Grant / attempt / campaign | `r254-s07-local-exploratory-grant-001` / `r254-attempt-001` / `vip07-r254-s07-replacement-001` |
| Classification | `LOCAL_EXPLORATORY`; `TEST_ONLY=FALSE` |
| Owner authorization reference | `R254-OWNER-AUTHORIZATION` |
| Source authorization reference | `R249-OWNER-SOURCE-RIGHTS` |
| Grant validity | `2026-12-10T18:50:00Z` through `2026-12-10T19:20:00Z` |
| Separately pinned grant SHA-256 | `089e94d1d661745f2ac4ca0fa81437f1104181e489090fc081c3e1c44951bf03` |
| Binding file SHA-256 | `39cf7c797a83246a7d2e51787fa752e335b89e2cfdb6dec365e007e172f9fa35` |
| Canonical binding SHA-256 | `0a6b8761087c924a8e578890046f3bbc24eb9a984e2740c827377e8150d00867` |
| Command SHA-256 | `4c61074e070657effa158c2d6dcad222dee7edd655ac8e3f5bf82b8ab3dea2a6` |
| Configuration SHA-256 | `ec4f49d16b538b5a382bfd65d6e619c21928f6e6c3064cb408a376ccfc2bd378` |
| Workload SHA-256 | `234473059b1cc3332572057ef9acfc1957b971b4b4cd2d314aecd265a6d77df4` |
| Verified technical identity SHA-256 | `eb1c155111f108d29a774b0eb6571375569ad3b71377bea6ba1666fc75fd4b95` |

The exact validity interval was reconciled against the supervisor timestamps. The workload reservation and supervised attempt began at `2026-12-10T18:50:29.133566Z`; the one-shot reservation was consumed at `2026-12-10T18:50:32.777083Z`; the supervisor completed at `2026-12-10T18:50:39.818220Z`. These events are within the pinned grant interval. The result record completed at `2026-12-10T18:50:39.335323Z`. The attempt, grant, binding, command, configuration, workload and source commit/tree identities agree across the applicable records. One reservation was consumed; no retry or reset occurred.

## 3. Supervisor outcome and bounded workload

The supervisor record reports `SUCCEEDED`, return code `0`, and elapsed time `10.684606416034512` seconds. Captured stdout was empty; the 151-byte stderr contained only the model weight-loading progress display.

The workload was the frozen Turkish query **“Bale barında egzersiz yapan dansçıyı bul.”** over three existing `VIDEO_WINDOW` candidates. The execution ledger reports three video units retaining 24 prepared frames total, plus one text query: four encoded inputs overall and one model load. No additional candidate, query, attempt, or model load was created.

All six grant ceilings and observed usage were:

| Resource | Authorized ceiling | Reported observation | Result |
|---|---:|---:|---|
| Model loads | 1 | 1 | Within ceiling |
| Encoded inputs | 4 | 4 | Within ceiling |
| Wall-clock seconds | 180 | 10.684606416034512 | Within ceiling |
| RSS bytes | 8,589,934,592 | 1,244,430,336 | Within ceiling |
| MPS driver bytes | 12,884,901,888 | 2,685,358,984 | Within ceiling |
| Temporary-storage bytes | 33,554,432 | 0 | Within ceiling |

The result record contains six resource samples. The reported values above are maxima across those samples for RSS, MPS driver allocation, MPS allocated memory (`1,494,520,320` bytes), and temporary storage. They are sampled observations, not continuous monitoring claims.

## 4. Ranked similarity results

Scores are recorded as `MEASURED` similarity scores. Window coordinates are source-native presentation timestamps for stream index `0`, with timebase `1/30000`; end PTS is exclusive.

| Rank | Similarity score | Stream | Start PTS | End PTS (exclusive) | Timebase |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.6961379746684575 | 0 | 463986 | 508986 | 1/30000 |
| 2 | 0.6911725259622377 | 0 | 301824 | 346824 | 1/30000 |
| 3 | 0.6829287510732691 | 0 | 139662 | 184662 | 1/30000 |

PTS-derived display times, where shown in the preceding Architect report, are presentation-coordinate conversions. They are not player-relative seek offsets or editorial cut boundaries. The top two similarity scores differ by approximately `0.004965`; that small gap has no established relevance or confidence interpretation.

## 5. Evaluation-readiness proposal — metadata only

The next usefulness assessment should use only the three existing windows and the frozen query above. This is a proposed protocol, not an evaluation result or authorization to access media:

1. Assign neutral candidate labels and present the three candidates to a human evaluator without model scores or rank. The evaluator must not have previously seen the ranking to be described as blinded. No evaluator has been assigned or assessed in this task.
2. Ask for one relevance judgment per candidate (`relevant`, `not relevant`, or `unable to judge`) against the query. Preserve `unable to judge` as missing/uncertain evidence; do not convert it to a negative label. Record a short rationale only if separately permitted.
3. Compare those judgments with the model ordering and a transparent metadata baseline that orders windows by ascending source-native start PTS. Where the baseline's declared sort keys tie, retain a shared rank; do not use hidden model scores or silently break a tie. Report the three judgments and descriptive top-1/top-3 comparisons only.
4. Keep the interpretation to this one source and this three-window candidate set. The result would be descriptive evidence, not an accuracy estimate, generalization claim, benchmark, Gate qualification, or production-readiness finding.

R255 permits preparation of this proposal only. It does not permit a new media inspection, evaluator transfer or upload, or inference. Any human viewing and evaluation must await an applicable separate authorization and handling plan. An Owner assessment after seeing the ranking may be useful editorial feedback but cannot be called blinded independent evaluation.

## 6. Private evidence commitments and retention

The following digests commit the local restricted terminal records; the records and their paths remain outside Git:

| Private record | SHA-256 |
|---|---|
| Supervisor attempt record | `24dc1d7c28d7fc2996a066b455b5dc4c0164b2d8b546e32e7768f4470b8ece39` |
| Exploratory result | `10fcd9f1e1aeb841835f8af155e81f34426876a5e66e91d1e3fb3dbcc8b99c94` |
| Consumed-reservation marker | `ba3d59f05b5e7b48ca65b8ae4f8da5f9ab29c7c81ebcbcdbb8532f5412f302a7` |
| Workload reservation | `af1b9aaef98f8a12bd4aee3aa7bafa37fa8fbdc2faa07ad4ec6192a2812f05b0` |

Restricted evidence remains local with the recorded retention deadline `2026-12-24T14:40:10+03:00`; there is no automatic deletion. No raw source locator, source/media digest, frame digest, derivative, credential, model weight, or restricted artifact is included in this repository receipt.

The R252 failed-attempt evidence is preserved unchanged. Its private supervisor-record SHA-256 remains `2980c71cc93fee2a0ce484670b8c2b1bbcc335ca4f645ff0598d9c7935bb25ac`; the terminal R252 authorization remains consumed and cannot be reused.

## 7. Evidence limits and control state

This receipt records a successful bounded real-source exploratory execution. It does not establish:

- Semantic relevance, retrieval usefulness, independent ground truth, or improvement over the metadata baseline (`NOT_OBSERVED` / `NOT_ESTABLISHED`).
- Archive-scale performance, exact editorial cut boundaries, or a player-relative seek mapping.
- Operational admission (`NONE`), production qualification (`false`), production activation, or Gate readiness.
- Independent verification of the private host's execution/resource instrumentation or independent inspection of the underlying media.

The R254 one-run authorization is consumed. R255 performed documentation and metadata-only proposal work. No further model load, inference, media access, trust activation, persistent indexing, external transfer, admission, production activation, canonical-main integration, or Gate promotion occurred or is authorized here. The existing execution writer lease is retained; canonical `main` remains unchanged. This receipt is published as one signed documentation-only execution-branch successor. Verification of the commit signature and remote checkpoint is recorded in the direct Architect completion report.

```text
R254_SUPERVISED_EXECUTION = SUCCEEDED_REPORTED
R254_ONE_RUN_AUTHORIZATION = CONSUMED
R255_EVIDENCE_RECONCILIATION = COMPLETE
R255_DOCUMENTATION_ONLY_ADOPTION = COMPLETE
R255_METADATA_ONLY_EVALUATION_PROPOSAL = PREPARED
RETRIEVAL_USEFULNESS = NOT_ESTABLISHED
GROUND_TRUTH = NOT_ESTABLISHED
ADDITIONAL_MODEL_OR_MEDIA_OPERATION = NOT_AUTHORIZED
OPERATIONAL_TRUST_ACTIVATION = NOT_AUTHORIZED
OPERATIONAL_ADMISSION = NONE
PRODUCTION_ACTIVATION = NOT_AUTHORIZED
CANONICAL_MAIN_INTEGRATION = NOT_AUTHORIZED
GATE_PROMOTION = NOT_AUTHORIZED
R193_GOAL_COMPLETE = FALSE
CONTINUE_EXECUTION = TRUE
END_TURN_AUTHORIZED = FALSE
```
