# R278 — Personal Local First Real-Source Authorization Proposal

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`

**Authority:** Principal Architect directive `R278-A01` — documentary authorization preparation only.

**Disposition:** `OWNER_AUTHORIZATION_PACKET_PREPARED / EXECUTION_HELD`

## 1. Documentary basis and status

This proposal uses existing repository records only. No source media, private manifest, prepared frame, model, or external service was accessed for this packet.

| Claim | Existing documentary evidence | Status and limit |
|---|---|---|
| Candidate source | `R246-S07` was selected in R249 and reused for bounded preparation in R250 | Candidate only; no media inspected under R278-A01 |
| Prior rights statement | R249 records the Owner's source-rights attestation for limited local use; R250 records the R249 selection and limited preparation authority | Historical and purpose-bound; this packet requests explicit renewed authorization for the proposed Personal Local run |
| Candidate/query fit | R250 records Controller visual observations of ballet studio/barre exercise and a provisional Turkish query; R255 records a later single-source exploratory run | Editorial evidence only; not independent curator judgment, relevance ground truth, or proof of temporal relevance |
| Prepared workload | R250 records three ordered windows, 8 retained frames each, 24 total, stream 0, timebase `1/30000`, workload commitment `234473059b1cc3332572057ef9acfc1957b971b4b4cd2d314aecd265a6d77df4` | Commitment is in the existing record; private locator, source digest, PTS manifest and frame artifacts remain outside Git |
| Prior execution | R255 documents one consumed R254 `LOCAL_EXPLORATORY` authorization over that workload: one model load, four encoded inputs, 10.685 seconds, sampled RSS 1,244,430,336 bytes, sampled MPS driver 2,685,358,984 bytes, and sampled temporary storage 0 bytes | Historical measurements only. They do not authorize reuse, prove current Personal Local behavior, or establish future resource ceilings |
| Current Personal Local path | R276 accepted the model-free Personal Local implementation and R277 accepted one synthetic actual-model BUILD-plus-query execution | Does not qualify this real workload or establish real-media quality |

The relevant documentary sources are `R249_FIRST_PILOT_ACTIVATION_DECISION_PACKET.md`, `R250_FIRST_PILOT_PREPARATION_AND_AUTHORIZATION_DECISION.md`, `R255_R254_REAL_SOURCE_EXPLORATORY_EXECUTION_RECEIPT.md`, the accepted R276 receipt, and the R277 attempt-002 receipt plus its append-only provenance clarification.

## 2. Proposed bounded operation

If separately authorized, conduct **one** Personal Local BUILD-plus-query attempt on the existing prepared R246-S07 workload, with one process and one physical construction of the already pinned `google/embeddinggemma-2` model. Reuse the existing three ordered `VIDEO_WINDOW` inputs (eight prepared frames each, 24 total), then encode the one frozen query `Bale barında egzersiz yapan dansçıyı bul.` once. Total encoded-input ceiling: four (three windows plus one query). Reuse only the existing privately prepared derivatives and source-native PTS/timebase evidence; do not resample or reread the source video. Keep output in a new attempt-specific local namespace with no serving, admission, or external transfer.

The source-specific workload commitment is `234473059b1cc3332572057ef9acfc1957b971b4b4cd2d314aecd265a6d77df4`. Its exact private source identity, locator, ordered PTS, frame digests, runtime and artifact paths must be freshly checked against the retained private preparation bundle by the designated operator before any run. This packet intentionally does not reproduce those private values.

### Proposed resource envelope for Architect ratification

| Bound | Candidate value | Basis and limitation |
|---|---:|---|
| Physical model constructions | 1 | Workload requirement |
| Encoded inputs | 4 | Three windows plus one query |
| Workflow deadline | 180 seconds | Candidate based on R254's same-workload historical release; not a performance guarantee |
| Sampled RSS ceiling | 8,589,934,592 bytes | Candidate based on R254's historical release; sampling is not continuous peak monitoring |
| Sampled MPS driver ceiling | 12,884,901,888 bytes | Candidate based on R254's historical release; not transferable proof for the current application/runtime state |
| Temporary-storage ceiling | 33,554,432 bytes | Candidate based on R254's historical release; output retention is separately bounded below |

These are proposed ceilings for Architect review, not active limits or permission to execute. Before an Owner grant is effective, the Architect must ratify exact positive limits, the host/resource sampling plan, pinned model/runtime/application identities, attempt ID, output namespace and retention interval in a fresh attempt-specific release. If the existing runtime, application, prepared artifacts, query or private workload commitment differs, refuse before construction and return for new adjudication. Any failure after construction terminates the single attempt; no retry or second constructor is requested.

## 3. Output handling and independent checks

- Preserve the prepared source and derivatives unchanged. Reuse only those pre-existing prepared inputs whose private commitments match the frozen workload; no new source decode, frame extraction or media sampling is proposed.
- Retain all attempt receipts, completion/terminal records, persisted index artifacts and logs in the exact private attempt namespace. No automatic deletion. Proposed retention: 14 days from terminal completion, matching the recorded R250 preparation retention interval; Owner/Architect may set a shorter period before grant, but no period is inferred from past consent.
- Require pre-call identity/workload/PTS reconciliation, actual consent at the application's interactive prompt, constructor/encoding accounting, completion and terminal-state reconciliation, output seal/inventory verification, source revision and source-native playback-link checks, and sampled resource/deadline reconciliation.
- Keep any result local to the Owner. No evaluator transfer, external disclosure, serving, production index/admission, trust activation, provider, or Gate action is included.
- Require independent documentary review of the exact candidate and terminal evidence after the run. Do not describe technical projection checks as semantic quality evaluation.

## 4. Six-cycle refinement

1. **Need:** determine whether the newly implemented Personal Local path preserves source-attributed native-temporal output on one useful real source.
2. **Candidate:** reuse the previously prepared smallest R246-S07 workload and its already frozen query, avoiding a new media preparation campaign.
3. **Evidence:** existing records support computational bounds and a provisional subject/query association, but no independent relevance ground truth or proof that all three windows match the query.
4. **Authority:** old source-use attestations and the consumed R254 run grant do not release another run; require renewed explicit Owner authorization and a new Architect release.
5. **Controls:** one construction, four inputs, fresh source/workload/runtime/app identity checks, explicit interactive consent, bounded local retention and independent output reconciliation.
6. **Decision:** seek authorization for one isolated exploratory Personal Local run under Architect-ratified ceilings; keep quality, serving, trust, production and Gate decisions separate.

## 5. Exact Owner authorization request (pending Architect ratification)

> I authorize one local Personal Local BUILD-plus-query attempt using the existing R246-S07 prepared workload committed as `234473059b1cc3332572057ef9acfc1957b971b4b4cd2d314aecd265a6d77df4`, the query “Bale barında egzersiz yapan dansçıyı bul.”, three ordered VIDEO_WINDOW inputs (eight retained frames each) and one text query, for four encoded inputs total and one physical construction of the exact model/runtime/application identity later bound by the Principal Architect's release. The attempt may use only the matching existing privately prepared derivatives and source-native temporal evidence, with no source-video reread or new media preparation. Output is restricted to one new local attempt namespace and retained for the exact period stated in the Architect's release. The positive time, sampled RSS, sampled MPS-driver and temporary-storage ceilings, attempt ID, host sampling plan and identities must be frozen in that release before execution. I will provide explicit consent at the actual Personal Local prompt. This authorization grants no retries, further model or media operation, evaluator disclosure, serving, persistent production admission, trust activation, provider use, main integration, or Gate promotion.

**Owner action requested:** explicitly approve or decline the exact bounded use above, confirm that the existing source-rights attestation remains applicable to this specific Personal Local exploratory purpose, and accept or amend the Architect-ratified workload/resource/retention fields before the Architect issues any execution release. This request is not evidence that authorization has been granted.

```text
R278_DOCUMENTARY_PREPARATION = COMPLETE
R278_OWNER_AUTHORIZATION = PENDING
R278_ARCHITECT_RELEASE = PENDING
REAL_MEDIA_ACCESS_OR_EXECUTION = NOT_PERFORMED
MODEL_EXECUTION = NOT_AUTHORIZED
OPERATIONAL_TRUST / SERVING / PRODUCTION / GATE = NOT_AUTHORIZED
END_TURN_AUTHORIZED = FALSE
```
