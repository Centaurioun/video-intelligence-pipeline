# R245 — Operational Readiness Decision Packet

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Purpose:** prepare a narrow, decision-ready path from R240 model-free composition to a separately authorized, bounded real-world retrieval pilot.
**Disposition:** proposal only; no source rights, operational trust, or execution authority is established or issued.

## 1. Verified starting point

- Execution worktree: `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`
- Branch: `codex/vip07-r193-runtime-readiness-20261209`
- R244 HEAD: `9f39c5a4cad2847e20fd698811285a5f0f88111e`
- R244 tree: `57bda898649adca30c488760a59474e1b019672b`
- R244 is the accepted model-free operational-composition checkpoint. R240 is not reopened.
- Canonical `main`: `8b726fdb38835b808deddf6a654b22575abb3889`; unchanged.
- At the time of inspection, the execution worktree was clean and its direct live remote ref matched R244.

This packet reconciles repository records and source code only. No local private evidence, trust registry, source archive, rights record, real media, or credentials were inspected. No keys were generated, no network/provider calls or downloads were made, and no model or media operation occurred.

## 2. Recommended bounded defaults

These technical defaults are approved by the Architect for this proposal; they do not themselves authorize any operation.

| Area | Recommended default |
|---|---|
| Deployment | Local-first; no external disclosure of source-derived material |
| First source | One short, representative performing-arts video, only after processing rights are evidenced and the source is expressly selected |
| First corpus | One source and its explicitly documented source/corpus identity; no inferred related assets |
| Preparation | R234 Stage 1 only: locally inspect identity, hash, probe source-native streams/timebase/PTS, and sample/estimate a small ordered workload within a source-specific grant |
| Model | The previously qualified pinned EmbeddingGemma 2 configuration, only at separately authorized Stage 2 |
| Pilot operation | One `BUILD`, one attempt/reservation, one bounded ordered workload; no retry unless a new attempt-specific release is issued |
| Model loads | Exactly one if Stage 2 is later authorized |
| Other resource ceilings | Freeze all six positive integer ceilings from the permission-cleared Stage 1 workload and measured/validated resource plan; do not reuse R223 synthetic observations or R227 provisional limits as operational ceilings |
| Evaluation | Exploratory and non-confirmatory; no human-gold or Gate claim. Initial objective, if the chosen video supports it: “Sahnenin ortasında piruet yapan balerini bul.” The text is not yet an executable query commitment. |
| Trust | One narrowly scoped, independently governed issuer/trust configuration; no general-purpose registry or PKI service |
| Key custody | Issuer-controlled, outside Git and conversational transcripts; this Controller does not generate or receive private keys |
| Status | Verify current issuer status and validity at each required boundary; fail closed on stale, unavailable, revoked, future-dated, rolled-back, or identity-mismatched state |
| Admission | Pilot-only authenticated output; no ordinary/production admission, export, training, or broad corpus rights |

The frozen R240 release schema uses six fields: `max_model_loads`, `max_encoded_inputs`, `max_wall_clock_seconds`, `max_rss_bytes`, `max_mps_driver_bytes`, and `max_temp_bytes`. The parser requires positive exact integers and requires `max_model_loads == 1`. Numeric values for the remaining limits are not established; they must be frozen only after Stage 1 fixes the source-native workload and the measured resource plan is reviewed.

## 3. Trust-boundary options

### Option A — Reuse an existing independently governed signing authority (preferred if one is available)

Use an authority already governed outside this project, but only if its issuer identity, trust-anchor provenance, approval authority, custody, status/revocation path, and operational status freshness can be independently evidenced and bound to this one-run BUILD scope. Reuse the repository's closed signed-envelope and verifier interfaces; do not accept caller-supplied arbitrary trust as an operational root.

**Advantages:** least new governance machinery; issuer custody and independent status can remain with an established authority.
**Conditions:** no qualifying authority or integration is evidenced in the inspected repository; external availability and authority scope must be established before relying on this option. A rights approver and a cryptographic issuer need not be the same entity and their roles must not be conflated.

### Option B — One narrowly pinned local trust configuration

If Option A is unavailable, use exactly one externally approved issuer anchor for the named pilot, with its provenance and fingerprint independently verified out of band and its trust snapshot held in access-restricted local configuration. Its private signing material stays under the independent issuer's custody. The process obtains the anchor through a fixed trusted configuration path, not a caller argument, and revalidates signed/current status without accepting rollback.

**Advantages:** fits the local-first, single-run scope and existing closed proof schema.
**Costs:** the independent trust owner, provenance, status freshness, revocation mechanism, and custody still need explicit governance and implementation. A local file is storage, not an independent trust root by itself.

### Rejected — New general-purpose PKI, issuer registry, or caller-owned trust

This would exceed the one-pilot need, add trust-management and lifecycle surface, and still would not establish source rights. R234/R240 also deliberately classify every caller-supplied `PilotTrustSnapshot` as test-only. Do not weaken that boundary by relabeling a caller-owned snapshot as production trust.

**Recommendation:** prefer Option A only if an existing independent authority is positively identified and shown to meet the stated conditions. Otherwise propose Option B for direct approval and engineering design. Until the authority and its provenance/status are established, both remain proposals and all operational proofs remain test-only.

## 4. What exists and what still requires engineering

### Existing repository capability (not operational authority)

- Closed BUILD and one-run release payloads, signature-check primitives, immutable proof objects, scope reconciliation, status revalidation, six ceiling fields, durable reservation consumption, and test-only separation exist in `pilot_authority.py` / `pilot_execution.py`.
- The existing verifier interface accepts a `TrustStore`, verifier, trust snapshot, and status-refresh callback. The generic signature verifier validates a signature against a supplied anchor; it does not establish where that anchor came from.
- R234 gives a two-stage sequence: source-specific Stage 1 preparation grant, followed by a distinct Stage 2 execution release.
- R240 composition and output-identity contracts are accepted; the accepted implementation remains immutable.

### Engineering gap 1 — operational issuer trust

`_trust_is_test_only()` deliberately returns `True` for every caller-provided `PilotTrustSnapshot`. Therefore the current signature and status primitives cannot issue a production-operational proof. After the trust design and independent authority are approved, the minimum implementation must:

1. Resolve exactly one approved trust configuration through a trusted, non-caller-controlled source.
2. Verify its independently approved provenance and issuer fingerprint.
3. Obtain and validate current issuer status, freshness, validity, and revocation state, with rollback/unavailability failing closed.
4. Preserve test-only classification for test anchors and prove operational proofs cannot be substituted, downgraded, replayed, or minted from caller-supplied trust.
5. Bind the resulting verifier-issued proof to the existing source, workload, runtime, attempt, reservation, namespace, command, and six-ceiling commitments.

This is a bounded trust adapter/provenance boundary, not a new PKI. The exact verifier, storage path, status source, freshness window, and outage/revocation semantics remain technical design choices for the Architect after the independent authority is identified.

### Engineering gap 2 — actual-pilot post-run output authority

`verify_actual_pilot_operational_authority()` accepts no test-only release for actual admission and currently refuses because genuine post-run output-evidence proof is unavailable. A valid pre-run release cannot attest an output that has not yet been produced. Trust implementation alone will not close this second boundary.

After Stage 1/2 permissions and trust design, a separate bounded design must define the minimum verifier-issued post-run evidence that authenticates and reconciles the produced manifest/database/vectors/seal, accepted source/workload and source-native windows, application/runtime identity, one-shot attempt/reservation, measured resource use, and execution outcome to the exact Stage 2 release. It must fail closed on missing, altered, mismatched, or test-only evidence and must not mint ordinary/production admission. No implementation is authorized by R245.

### Engineering preparation after design approval

- Trust-boundary adapter and negative cases for substitution, status rollback, staleness, revocation, expiry, outage, wrong workload/attempt and caller-supplied trust.
- Post-run output evidence verifier and reconciliation tests, including zero admission on missing/mismatched evidence and no test-only promotion.
- Preserve the accepted R223 representation/qualification code, R240 contract, existing persistence writer/reader and source-native PTS/timebase semantics.
- Verify the smallest affected test set, protected file/blob identities and relevant existing regressions under an exact candidate; obtain independent review before any operational grant.

These are future dependencies only. R245 authorizes documentation/design work, not implementation, test campaign, activation, source access, or actual execution.

## 5. Source-specific Stage 1 request — one consolidated owner decision

The existing R234 packet is the governing request template. Current repository evidence still records the source, source locator, rights, consent, lineage, source-native workload, query/source crosswalk, disclosure/retention policy, and Stage 1 grant as `NOT_OBSERVED` or `NOT_ISSUED`. This does not prove eligible sources do not exist elsewhere.

### Recommended request

Nominate one short representative performing-arts video only if the nominating party can point to evidence that the named rights holder/custodian permits the exact requested local preparation. Provide a redacted evidence reference and authorized contact/approver through the agreed private channel; do not place raw contracts, credentials, or sensitive rights records in Git or this conversation.

Ask for one consolidated decision covering:

| Decision | Recommended default and rationale | If approved | If refused/unavailable |
|---|---|---|---|
| Source nomination and rights | One short representative performance with documentary authority for the exact local preparation, minimizing scope while preserving task relevance | Only the named source may enter Stage 1 after rights references and scope are verified | No source access/preparation; continue repository-only work |
| Stage 1 preparation grant | Local-only identity inspection, hashing, probe and bounded source-native sampling; named operator/host, expiry, access controls, failure handling; no inference/indexing/retrieval/provider/publication/training | Permit only those named preparation actions and resulting limited records | `REAL_SOURCE_PREPARATION_AND_PILOT_EXECUTION_HELD` |
| Data handling | Access-restricted local storage, minimum retention with an explicit deletion date, named internal reviewers, no external disclosure | Retain only the approved local preparation evidence for the approved period | Do not collect source-derived records |
| Trust governance | Name an independent trust-anchor owner and issuer/approval arrangement; separately identify rights approver and cryptographic issuer where distinct; keep keys under issuer custody outside Git/transcripts | Begin the bounded trust design/implementation only after provenance, approval, custody and status path are established | All operational proofs remain test-only; no Stage 2 release |

The request does not approve Stage 2. Approval consequence across the bundle: once applicable rights evidence and issuer governance are verified, only the named Stage 1 preparation may proceed; no model/inference/pilot permission follows. Refusal or inability to establish any item retains the relevant held status; continue only repository-only engineering/design preparation.

This packet does not itself ask the Project Owner to approve. The Principal Architect will present the consolidated decision request directly to Yusuf after reviewing this packet.

## 6. Stage 2 — later, separate execution decision

Stage 2 is not part of the current approval request and remains `NOT_ISSUED`. After Stage 1 only, freeze and review:

- Exact source identity/revision/digest, rights references and lineage/exclusion record.
- Source-native stream, PTS and timebase facts and the ordered bounded windows actually observed; never infer VFR positions from nominal FPS.
- Exact query bytes, source suitability, deterministic query-to-primary-source crosswalk and ordered pool/judgment commitments. The ballet query remains exploratory and non-executable until these are frozen.
- Workload-derived values for all six ceilings, with the one-model-load default; do not use the unapproved R227 time/RSS/MPS/temp values or synthetic-only ceilings as operational values.
- Verified operational trust proof, separate source-specific run permission, exact model/runtime/application identity, one BUILD command/configuration/attempt/reservation/evidence namespace, expiry/revocation/status semantics, stop conditions and output handling.
- Local result projection, review access, retention/deletion and any recipient authorization. No model-derived or source-identifying disclosure is assumed.

Only a later explicit Stage 2 one-run release may permit model loading/inference and the specific pilot operation. Even then, actual-pilot admission requires the separately engineered, verified post-run output evidence boundary described above. No actual operation, admission, production use, export, or Gate promotion is implied.

## 7. Dependency order and parallel-safe preparation

```text
R245 decision packet (this document)
          │
          ├── Owner/rightsholder source + Stage 1 decision ──> authorized Stage 1 preparation ──> frozen workload + measured estimates
          │                                                                                         │
          ├── independent issuer/governance decision ──> bounded trust design ──> approved trust implementation ─┤
          │                                                                                         │
          └──────────────────────────────────────────────────────────────────────────────> Stage 2 one-run release
                                                                                                    │
                                                                   actual execution (still held) ──> post-run output proof/admission
```

After the relevant approvals, the narrow operational-trust implementation and authorized Stage 1 source preparation may proceed concurrently where dependencies and writer/resource ownership permit. Stage 2 release and actual execution depend on both completed trust and frozen Stage 1 evidence. Post-run output admission depends on attributable actual execution evidence. No parallel lane is dispatched by this packet.

## 8. Unresolved decisions and current status

| Decision/prerequisite | Owner or authority | Recommended default | Current status / consequence if unresolved |
|---|---|---|---|
| Exact first source and authority to process it | Project Owner nominates; rights holder/custodian evidence governs permission | One short representative performance video with documented local-preparation rights | `NOT_OBSERVED`; no source access or preparation |
| Stage 1 actions, operator, host, expiry and handling | Project Owner and applicable rights holder | Local-only identity/hash/probe/source-native sample; restricted storage; minimal retention; no external disclosure | `NOT_ISSUED`; no preparation |
| Independent trust-anchor owner and provenance | Project Owner identifies/designates governance; independent authority evidences provenance | Reuse an existing independently governed signer if it meets the packet; otherwise one approved pinned anchor, no registry/PKI | `NOT_ESTABLISHED`; proofs stay test-only |
| Issuer identity, fingerprint, custody and status/revocation authority | Independent issuer/trust authority; Architect validates technical fit | Authority-controlled key custody outside Git/transcripts; fail closed on stale/unavailable/rollback/revoked status | `NOT_ESTABLISHED`; no operational proof |
| Actual post-run output-evidence verifier | Architect/engineering design after trust and source decisions | Narrow verifier-issued evidence reconciled to the exact release and sealed output | `NOT_IMPLEMENTED`; no actual-pilot admission |
| Query/crosswalk/pool and exact workload | Prepared only after Stage 1; Architect approves technical freeze | One source-suitable exploratory query and small ordered source-native window set | `NOT_OBSERVED`; no executable evaluation |
| Six numeric resource ceilings and Stage 2 scope | Architect and independent release authority, after measured Stage 1 evidence | One model load; all remaining limits exact, positive, and workload-derived | `NOT_ESTABLISHED`; no Stage 2 release |
| Stage 2 execution permission | Project Owner/rights holder and independent issuer under a later explicit grant | Separate one-run authorization after prerequisites are verified | `NOT_ISSUED`; no model/inference/pilot execution |

## 9. Explicit current holds and evidence classification

R245 authorizes this proposal only. It does **not** authorize or establish:

- Actual model loading or inference.
- Real/protected media access, inspection, probing or preparation.
- Key generation, key custody changes, issuer enrollment, or operational trust activation.
- Provider calls, downloads, source uploads, or external disclosure.
- Stage 1 preparation, actual-pilot admission, or Stage 2 execution.
- Canonical-main integration, production activation, or Gate promotion.

No evidence is upgraded by this packet. Source rights, issuer provenance, operational status, real-source PTS/timebase/workload, resource estimates, output authority and real retrieval performance remain `NOT_OBSERVED`, `NOT_ESTABLISHED`, `NOT_ISSUED`, or `HELD` as applicable. The R193 Goal remains open.

## 10. Repository evidence consulted

- `R240_OPERATIONAL_TRUST_BOOTSTRAP_PACKET.md` — narrow trust proposal and external provenance/approval requirements.
- `R234_OPERATIONAL_AUTHORITY_PACKET.md` and `R234_OPERATIONAL_EXECUTION_BOUNDARY_CONTRACT.md` — separate Stage 1/Stage 2 boundaries and exact required commitments.
- `R244_R240_FINAL_ADOPTION_RECEIPT.md` — accepted R240 scope and continuing operational holds.
- `R227_READINESS_RECEIPT.md` — repository-only source/query/rights gaps and explicit nonclaims.
- `R228_OPERATIONAL_AUTHORITY_PACKET.md` — unestablished source, rights, workload, handling, ceilings, issuer/status, and admission requirements.
- `R240_OPERATIONAL_COMPOSITION_CONTRACT.md` — frozen output/identity/resource contract.
- `src/vip_fvs/pilot_authority.py` — trust classification, signed BUILD release, and fail-closed actual-output authority boundary.
- `src/vip_fvs/pilot_execution.py`, `src/vip_fvs/source_authority/signature_check.py` — existing reservation and generic signature-verification primitives; neither constitutes an operational trust root.

**R245 authorization:** one documentation file only. No implementation is authorized. Continue under the existing R193 Goal and report this decision-ready packet directly to the Principal Architect.
