# R249 — First Pilot Activation Decision Packet

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`\
**Task:** `VIP07-R249-FIRST-PILOT-ACTIVATION-READINESS`\
**Disposition:** `READINESS_ASSESSMENT_COMPLETE / OWNER_AND_ISSUER_EVIDENCE_REQUIRED / OPERATIONAL_ACTIVATION_HELD`

## 1. Scope and checkpoint

This packet follows R249 using only the accepted R246/R247 preparation records and a read-only check of the fixed trust deployment locations. It does not reopen R248 or authorize another source-preparation pass, model execution, key or configuration changes, trust activation, or Stage 2.

The execution checkout at assessment start was branch `codex/vip07-r193-runtime-readiness-20261209`, HEAD `a894c04c8d6ae11863fa869a3c5cb5954f3bfbb6`, tree `f77c32542c2f3f4b95ed2a239149a09492be9ac4`. The existing deployment contract is from `src/vip_fvs/pilot_trust_config.py` and `src/vip_fvs/pilot_operational_status.py`. Current canonical `main` and `origin/main` both resolved to `8b726fdb38835b808deddf6a654b22575abb3889`; no main integration is authorized.

## 2. Track A — technical shortlist from existing R246 records

The restricted R246 evidence directory `/Users/yusuf/VIP-Workspace/evidence/vip07_r246_stage1` was present with mode `0700`; its existing JSON preparation records were mode `0600`. Only technical inventory and preparation metadata were read. No source media, image/frame pixels, audio, or source locator/hash values were read or included here. The existing R247 PTS-attribution reconciliation is accepted as preparation evidence; it does not add semantic inspection or rights evidence.

The candidates below are ranked only for a small prospective computational workload, using recorded size, duration, frame count, dimensions and timing metadata. They are not ranked for semantic relevance or legal eligibility.

| Rank | Source ID | Duration | Source bytes | Video | FFprobe `nb_frames` / declared average rate | Time base | Existing prep | Technical basis |
|---:|---|---:|---:|---|---|---|---|
| 1 | `R246-S07` | 21.621600 s | 9,818,071 | HEVC, 1920×1080 | 648 / 30000/1001 | 1/30000 | 3/3 bounded samples | Shortest and smallest candidate by recorded duration/bytes/frame count; requires source-native handling of its distinct 30000/1001 timing. |
| 2 | `R246-S06` | 38.000000 s | 17,748,393 | HEVC, 606×1080 | 1,140 / 30/1 | 1/15360 | 3/3 bounded samples | Lowest pixel count per frame among the next-shortest candidates, with the second-lowest duration and byte size. |
| 3 | `R246-S03` | 38.846009 s | 18,129,363 | HEVC, 1920×1080 | 1,165 / 30/1 | 1/15360 | 3/3 bounded samples | Slightly longer and larger than S06, but still a short, technically complete candidate with the common recorded time base. |

All eight records identify HEVC video, successful FFprobe inventory, and 3/3 sampled plus bounded derivative records. The declared rate and frame counts are inventory metadata, not proof that every interval is constant-rate; future temporal construction must use source-native PTS/timebase evidence and the accepted R247 attribution method. Source ordering, completeness, semantic content, rights, performer consent, custody and query relevance are not established by this ranking.

**Recommendation:** conditionally nominate `R246-S07` as the first technical candidate because it minimizes recorded duration, bytes and frame count. This is a computational-scope recommendation only. An authorized curator must confirm that its actual content supports the selected query before the query is frozen. Do not assume or claim it contains a pirouette. If it does not fit the intended retrieval question, select a query that does fit or nominate another rights-cleared source through the same decision route; do not inspect it under this packet.

R246's 24 isolated samples (three single-frame samples per each of eight sources) are not the proposed ordered multi-frame workload, motion coverage, semantic crosswalk or query judgment set. They cannot be reused as a motion-retrieval benchmark.

## 3. Owner decision — source, rights and permitted processing

R245/R246 already record the Owner's nomination of eight sources, local-only Stage 1 preparation, restricted local handling, 14-day retention and Option B's single independently governed pinned configuration. The rights statement is an Owner attestation for the specified Stage 1 preparation; it is not independent third-party rights, consent, custody or lineage evidence. This request does not repeat those accepted decisions.

The following source-specific matters remain unresolved for the first pilot:

1. Confirm or replace the conditional candidate `R246-S07`, with the source's actual content and query pairing confirmed by an authorized human curator. The current exploratory phrase “Sahnenin ortasında piruet yapan balerini bul.” is not an executable query commitment.
2. Provide an evidence reference for the applicable rights holder/custodian, lineage and any performer/consent conditions for the chosen source and the proposed local model-based indexing/retrieval. The record must cover the actual operation, not only hashing/probing and bounded Stage 1 sample preparation.
3. Decide permission for any new, source-specific ordered multi-frame preparation needed to form the pilot workload, and separately state whether local EmbeddingGemma 2 inference, indexing and retrieval may follow after a later Stage 2 grant. No additional media read, decode, frame sample or semantic inspection is permitted by R249.
4. Name the permitted human reviewers and output recipients, any disclosure limits, the local retention period/deletion trigger and backup treatment for the later pilot artifacts. Existing R246 evidence remains on its already approved retention deadline; R249 does not extend or delete it.

The minimum workload, if later approved, is one source, one curator-confirmed query, and the smallest ordered multi-frame VIDEO_WINDOW set adequate for that query. The freeze must bind exact source revision, ordered source-native PTS/timebase windows, query bytes and normalization, source crosswalk, pool/coverage and judgment method, exclusions, and a deterministic workload-manifest digest. No values are supplied now because query suitability and the new ordered workload are not observed.

## 4. Track B — read-only deployment availability

R249 fixed the following deployment locations. They were checked with filesystem metadata only; the status verifier/helper was not invoked and no file was created, installed, modified, read for secret content or activated.

| Path | Observation on this host |
|---|---|
| `/Library/Application Support/Centaurioun/VIP` | Directory `NOT_PRESENT`. |
| `operational-trust.json` | `NOT_PRESENT`. |
| `operational-trust.sha256` | `NOT_PRESENT`. No independently approved digest is deployed. |
| `operational-status.json` | `NOT_PRESENT`. No deployed authenticated status snapshot is available at the fixed path. |
| `SourceAuthorityHelper` | `NOT_PRESENT`; deployed helper identity/signature and integrity are `NOT_OBSERVED`. |
| `~/Library/Application Support/Centaurioun/VIP/status-high-water` (resolved as `/Users/yusuf/Library/Application Support/Centaurioun/VIP/status-high-water`) | Parent directory and protected high-water path are `NOT_PRESENT`. |

The configured paths were independently confirmed in the existing repository modules. The R246/R248 repository records name no independent operational issuer, public-key fingerprint/provenance, private-key custodian, role-policy grant, authenticated freshness/revocation service, or approved configuration digest. With every fixed deployment location absent, none is independently available or verified from this host/repository evidence. Whether an issuer exists outside these inspected records is `NOT_OBSERVED`; no keychain, private signing material, or external account was inspected. Do not interpret repository verifier code or test fixtures as an operational signer.

**Result:** operational trust cannot be activated on the observed deployment state. An independently governed issuer must first be identified and supply its authority, public-key provenance, custody and revocation evidence; the trust owner must approve one exact configuration digest; and the trusted helper/status/high-water deployment must be established and inspected under a later exact authorization. R249 authorizes none of that deployment work.

## 5. Workload and resource-ceiling method

The future one-run release must bind all six exact positive ceilings. Do not set values from R223 synthetic ceilings or the R246 aggregate Stage 1 sample costs.

After source/query permission and the exact ordered workload are frozen:

| Signed ceiling | R249 method / current value |
|---|---|
| `max_model_loads` | Exactly `1`. |
| `max_encoded_inputs` | Derive from the frozen window count and existing qualified encoder's fixed per-window input contract. |
| `max_wall_clock_seconds` | Derive from the frozen workload, exact command, existing preparation measurements and a bounded execution/output plan. |
| `max_rss_bytes` | Bound from the pinned model/runtime and named operational host plan. |
| `max_mps_driver_bytes` | Bound from the pinned model/runtime and named operational host plan. |
| `max_temp_bytes` | Derive from the frozen workload and bounded temporary/artifact plan. |

Historical synthetic measurements may inform planning only, clearly labeled with their source and uncertainty; they are not operational observations or release ceilings. Assign positive integer ceilings with a documented rationale and margin, have the Architect and independent issuer review them, and bind them into the separate exact one-attempt release. Do not load the model or perform inference just to estimate them before that later grant.

The available R246 technical shortlist helps choose a small source candidate; it does not define encoded-input count, memory use, MPS use, temporary output or real Stage 2 duration. Numeric values therefore remain `NOT_ESTABLISHED` until the workload and host plan are authorized and frozen.

## 6. Consolidated decision and blocker routing

The Architect should present Yusuf one compact first-pilot decision bundle covering:

1. **Source and rights:** accept/replace the conditional S07 candidate; provide the applicable source/consent/lineage evidence reference; select a curator-confirmed query; authorize or decline the exact local ordered-window preparation and proposed later local AI operation; name reviewers/recipients and retention/output-handling bounds.
2. **Issuer arrangement:** identify the independent operational issuer and trust-anchor owner, or state that none is currently available; provide evidence of issuer authority, independently attributable public-key provenance, out-of-band private-key custody, explicit `BUILD`, `OUTPUT_ATTESTATION` and `RETRIEVAL` roles, and status/revocation responsibility. Ask for explicit acceptance of the eventual bounded status/host/rollback residual-risk statement, not blanket risk acceptance now.

| Blocker | Party able to resolve it | Current effect |
|---|---|---|
| Source/query suitability, third-party rights/consent/lineage and exact processing/disclosure permission | Owner/rightsholder/custodian, with an authorized curator for semantic fit | No additional source preparation or AI operation. |
| Independent issuer identity, authority, key provenance/custody and revocation/status evidence | Independent issuer/trust custodian, identified through the Architect/Owner decision | Proofs remain test-only; no operational trust activation. |
| Approved pinned config digest, deployed verifier helper, authenticated status path and protected rollback state | Independent trust owner and qualified deployment maintainer after evidence exists; Architect reviews scope | No operational proof or activation. All five fixed locations are currently absent. |
| Frozen query/workload, six ceilings and exact command/config/runtime identities | Authorized curator and engineering/Architect after source permissions and necessary preparation | No Stage 2 release. |
| One exact attempt-specific release with expiry, stop conditions and six ceilings | Independent issuer and Architect after prerequisites; source rights authority for processing scope | No model load, inference, indexing, retrieval or actual-pilot admission. |

The independent issuer must make its own governed approval and must not be represented by the Owner's rights attestation, this Controller, or a repository test fixture. The Stage 2 grant remains a later, distinct decision even if the source and issuer package is accepted.

## 7. Evidence and continuing holds

This packet reuses recorded R246/R247 technical evidence and reports only the read-only observations above. It makes no semantic, rights, issuer, deployment, resource-ceiling or actual-pilot qualification claim beyond the stated evidence.

No model was loaded; no media pixels/audio were inspected; no additional media was read, decoded or sampled; no status verifier/high-water updater, helper, key or signer was invoked; no trust/config was installed or activated; no provider was contacted; and no Stage 2 operation, admission, canonical-main integration or Gate promotion occurred. Preserve the restricted R246 evidence through **2026-12-24 14:40:10 +03:00**; no deletion or retention extension is authorized.

`R249_READ_ONLY_ACTIVATION_ASSESSMENT_COMPLETE = TRUE`\
`OWNER_SOURCE_AND_ISSUER_DECISIONS_REQUIRED = TRUE`\
`OPERATIONAL_TRUST_ACTIVATION_AUTHORIZED = FALSE`\
`STAGE2_ACTUAL_EXECUTION_AUTHORIZED = FALSE`\
`R193_GOAL_COMPLETE = FALSE`
