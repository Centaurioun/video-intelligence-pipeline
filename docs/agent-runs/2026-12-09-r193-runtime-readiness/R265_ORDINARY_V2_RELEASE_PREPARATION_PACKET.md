# R265 — Ordinary V2 Operational Release Preparation

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Task:** `VIP07-R265-ORDINARY-V2-RELEASE-PREPARATION`
**Classification:** NON-EXECUTABLE / NON-AUTHORIZING
**Disposition:** BOUNDED READ-ONLY PREPARATION COMPLETE / OPERATIONAL AUTHORIZATION HELD

This packet consolidates the authorized read-only preparation. It is not a
release, startup configuration, rights instrument, grant, signature, trust
activation, model authorization, media authorization, or approval to create or
serve an index.

## 1. Verified repository identity

The retained execution checkout is
`/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`,
branch `codex/vip07-r193-runtime-readiness-20261209`.

| Item | Observed identity |
|---|---|
| Local HEAD | `74dfba93918cb14f309f774d7b4513f06ad8da88` |
| Local HEAD tree | `9296863316ded610e9abb343502a7f04540e5c18` |
| Direct GitHub execution ref | `74dfba93918cb14f309f774d7b4513f06ad8da88` |
| Local `main` / `origin/main` | `8b726fdb38835b808deddf6a654b22575abb3889` |
| Direct GitHub `main` ref | `8b726fdb38835b808deddf6a654b22575abb3889` |
| Working tree | Only pre-existing untracked `apps/macos/VIPDesktop/.build/`; preserved |

The local remote-tracking execution ref remains stale at
`48ea972ab79543f50b106971f07fa062edd81fde` after the checkout's configured
fetch, which updated `FETCH_HEAD` only. The direct `git ls-remote origin`
observation above is the remote identity used here; no conclusion relies on
the stale tracking ref. The source checkout HEAD and direct GitHub execution
ref match.

The accepted substantive candidate is commit
`24176f1a358746cba3c4ed6ca55bb4b9ca9b7c50`, tree
`c63b103db1b2f1f0a719b1b7f6b73a93c11ff956`. A Git object comparison shows
that its receipt-only successor `74dfba93918cb14f309f774d7b4513f06ad8da88`
adds exactly the accepted R264 receipt path
`docs/agent-runs/2026-12-09-r193-runtime-readiness/R264_ORDINARY_V2_BUILD_IMPLEMENTATION_RECEIPT.md`
(162 lines) and no other changed path. Thus the reviewed application source
blobs are unchanged, while the full tree identity differs. The receipt-only
successor is recommended as the future operation's full execution identity;
the substantive candidate remains the separately reviewed source identity.
This recommendation is proposed for Architect adjudication and is not an
issued operation commitment.

## 2. Application identity requirements

Ordinary BUILD independently checks the full current Git `HEAD` and its tree
against `OrdinaryV2BuildScope.application_commit` and
`application_tree`. It also requires the application digest map to include
all 14 paths listed below, reads the exact current bytes, compares their
SHA-256 values, and verifies those bytes against the pinned commit's Git
blobs. The implementation digests alone do not replace the full Git identity.

Local V2 serving independently reads the full current Git `HEAD` and tree and
checks the same commit/tree pair in the serving binding. It also compares a
closed four-file digest map: `local_semantic`, `model_loader`,
`qualification`, and `observer` below. The same single future execution
identity must therefore be used by BUILD and SERVE. Pinning only the
substantive source SHA while running at the receipt-only HEAD would fail these
checks.

The following SHA-256 values were computed directly from the accepted
substantive candidate's Git blob bytes. Since the successor changed only the
receipt document, these implementation blob bytes are identical at the
recommended receipt-only execution identity.

### Required ordinary BUILD implementation digest set

| Tracked path | SHA-256 |
|---|---|
| `src/vip_fvs/ordinary_v2_build.py` | `09a8afd52f1e4d32fd85b6534b8b1c78905e07b06354dc202dedad918b83596b` |
| `src/vip_fvs/eg2_model_loader.py` | `6cdd3430cff9a41d2db746b379dd0eb647a081e31ff345d01ff9c4a94d03a070` |
| `src/vip_fvs/eg2_candidate_identity.py` | `2d105c5056877d5b9a4c938c6b586a70be9ce7ecca145c5f6aaf157bc13a91ca` |
| `src/vip_fvs/ordinary_v2_build_authority.py` | `97ed393e2c2ba6b4a7aa0873a4c596625ec55a1dfa295909f51ac05877d5aabe` |
| `src/vip_fvs/ordinary_v2_output_evidence.py` | `6123d3670baad339eb3eec37cbfb7a9950b9bb2ed329db95556d3d733306c225` |
| `src/vip_fvs/ordinary_v2_admission.py` | `8f37bc498347f7e005663637712491495ab0ebad1247dbf20c9854be13dd9fb2` |
| `src/vip_fvs/source_authority/contracts.py` | `c87d14db5b51999f6bcf5d9fd79a3ccffebbd58d871eedfe5ade255122718e86` |
| `src/vip_fvs/local_v2_authority.py` | `66491f64b2637f3040ddaa74c798125db6f82dbd15b4ee3ed88ed87857fa9544` |
| `src/vip_fvs/eg2_qualification.py` | `fe01145a2f52b92fb9a747e0b7ac89ca5f2a2cdd966bb0216406244e025d18c3` |
| `src/vip_fvs/pilot_runtime.py` | `e93b8aec17bd96fa822a3a65b4347f11c456f3a3ab19f83d27caaed84f66c10a` |
| `src/vip_fvs/eg2_runtime.py` | `9cb9fc98ccbf60eac1552d75d54e9bafa688a8c917e97748ccb1c2981b8fad9a` |
| `src/gate0/canonical_json.py` | `087ccef1519976823cf1b771c660e365357d4f2e634a4b0e052193c70cd21e9b` |
| `experiments/persistent_local_index/storage.py` | `7fea524ac7c4740ac502fffea2737a5301b2f1a93986b2322e69652f4f3f54bb` |
| `experiments/persistent_local_index/video_persistence.py` | `f3e9309777865f902d4787de4432090b430319c1785cc1211866b42133733f99` |

### Required local V2 serving implementation digest set

| Serving key | Tracked path | SHA-256 |
|---|---|---|
| `local_semantic` | `src/vip_fvs/local_semantic.py` | `68e2d64b59531d231ae1b0ea5003577289449717181a3ee582bcaf7be6b2f095` |
| `model_loader` | `src/vip_fvs/eg2_model_loader.py` | `6cdd3430cff9a41d2db746b379dd0eb647a081e31ff345d01ff9c4a94d03a070` |
| `qualification` | `src/vip_fvs/eg2_qualification.py` | `fe01145a2f52b92fb9a747e0b7ac89ca5f2a2cdd966bb0216406244e025d18c3` |
| `observer` | `scripts/vip-eg2-direct-modality-qualification.py` | `117f2b0a60a74ddc032cf3d3ddfe1cf6a37ef404320cf3aa10383793e92f0995` |

The digests above are repository-derived application commitments, not a signed
release. Runtime/model/profile identities remain distinct from application
identity. Historical R233 qualification does not qualify the current
application or authorize a new run.

## 3. Four-purpose release prerequisite matrix

Statuses refer to current evidence, not permission to execute:

- `AVAILABLE_VERIFIED`: directly verified from the accepted repository/Git
  objects in this preparation.
- `AVAILABLE_HISTORICAL`: present as a prior receipt or qualification at its
  recorded scope only.
- `OWNER_POLICY_APPROVED`: Owner policy decision recorded by the Architect;
  it is not a signed proof.
- `PENDING_INDEPENDENT_EVIDENCE`: requires an independent rights/issuer/
  verifier/attester source or approval.
- `NOT_OBSERVED`: unavailable in repository evidence or not inspected under
  this task.
- `BLOCKED`: a required predecessor is absent, so this purpose cannot yet be
  issued or consumed.

| Purpose | Required evidence/commitments and supplier | Verification boundary | Current status |
|---|---|---|---|
| `ORDINARY_V2_SOURCE_RIGHTS` | Owner manifest digest; exact source ID/revision/content SHA; authorization reference; permitted operations `READ_FOR_INDEX` and `LOCAL_VIDEO_SEARCH`; canonical signed grant SHA; issuer identity/fingerprint; purpose-specific pinned trust config and current status. The Owner/rightsholder or delegated rights signer supplies the authorization and rights evidence. | Independent `LocalV2TrustSnapshot` construction and signature/status/scope verification; source-rights verifier compares exact expected scope and bytes before BUILD. | Narrow Owner policy scope `OWNER_POLICY_APPROVED`. Public repo contains only non-private source/workload descriptors (`AVAILABLE_HISTORICAL`). Actual private rights/lineage record, source digest, manifest digest, signed proof, independent issuer provenance, trust pins and current status are `PENDING_INDEPENDENT_EVIDENCE` or `NOT_OBSERVED`. Third-party rights/consent/lineage are not inferred. Operational use `BLOCKED`. |
| `ORDINARY_V2_BUILD` | Source-rights grant; source ID/revision/SHA; workload manifest SHA; ordered window fingerprints, prepared frame IDs and PTS/timebase commitment; full application commit/tree and 14 implementation digests; qualified model inventory, weight, processor, runtime lock/package, modality config and POINT/VIDEO_WINDOW profiles; attempt/reservation/output namespace/generation/revision; validity/status snapshot; six ceilings. Independent operational issuer supplies and signs a one-attempt BUILD grant; runtime supplier supplies identity evidence. | Startup parser pins raw config bytes/digest; child independently reconstructs trust and rights; checks BUILD signature, status, expected claims, Git identity/blobs, model/runtime and prepared-workload identities before consuming one durable reservation and constructing. | Application digests and exact Git identities `AVAILABLE_VERIFIED`; historical technical/model/profile identities `AVAILABLE_HISTORICAL`; workload shape (three ordered VIDEO_WINDOWs, 24 frames) `AVAILABLE_HISTORICAL`; exact private manifest/frame identities remain uninspected and `NOT_OBSERVED`. Proposed ceilings are not grants. Issuer, proof, trust/status, exact private commitments and attempt release `PENDING_INDEPENDENT_EVIDENCE`; operation `BLOCKED`. |
| `ORDINARY_V2_OUTPUT_ATTESTATION` | Owner manifest digest; source identity; source-rights grant SHA; BUILD attempt/generation/revision; independently recomputed output inventory and seal; representation version; effective modality config and profile; model inventory/weights/processor/runtime lock; v2 scope schema and exact BUILD evidence SHA. A reviewer/attester independent of the BUILD process and Controller supplies the attestation. | Independent inspector reopens and rehashes sealed artifacts, reconciles exact authorized workload and BUILD accounting, then an independently authorized verifier checks signature/status/scope. Only after success may ordinary V2 admission be published. | Required contract and verifier `AVAILABLE_VERIFIED`; output inventory/seal and BUILD evidence do not exist before a future authorized BUILD (`NOT_OBSERVED`); independent attester identity/provenance and signed proof `PENDING_INDEPENDENT_EVIDENCE`; output attestation and admission `BLOCKED`. |
| `LOCAL_V2_SERVING` | Operator/session/namespace; exact query commitment; full application commit/tree and four serving implementation digests; accepted model/runtime/profile commitments; source/right proof; index root, generation/revision and ordinary admission receipt; six resource ceilings plus `max_queries`; separately signed single-session serving grant; purpose-specific serving trust config/status. Independent issuer supplies SERVE authorization only after ordinary admission. | Serving startup verifies application bytes and full Git identity, historical technical identity, fresh serving trust/status/signature, independently re-reads and verifies source-rights/output proofs and ordinary admission, reconciles all commitments, then consumes its separate one-use reservation before controlled runtime construction. | Application identity and contract `AVAILABLE_VERIFIED`; historical model/runtime `AVAILABLE_HISTORICAL`; exact query and handling scope `OWNER_POLICY_APPROVED`; ordinary admitted index, proof, serving config/status and grant `NOT_OBSERVED`/`PENDING_INDEPENDENT_EVIDENCE`; operation `BLOCKED`. |

The owner policy decision is intentionally distinct from a source-rights proof.
The owner approved the limited R246-S07 purpose and local data handling; no
third-party rights, performer consent, custody or source-lineage instrument is
claimed as examined here. Private locators, manifests, source digests,
prepared-frame bytes and confidential rights evidence are intentionally not
included.

The ordinary proof purposes require independently pinned purpose-specific
trust/status inputs. The separate fixed R193 operational trust config schema
supports only its declared `BUILD`, `OUTPUT_ATTESTATION`, and `RETRIEVAL`
roles; it does not itself supply `ORDINARY_V2_SOURCE_RIGHTS` or
`LOCAL_V2_SERVING` proof snapshots. These must be supplied/approved through
their existing purpose-bound authority contracts. Treating the fixed pilot
config as a universal trust root would be unsupported.

## 4. Deployment metadata observations

The following previously identified deployment locations were checked with
`lstat` only. No file content was opened, no signature verifier was invoked,
and no permissions were changed:

| Location | Current metadata result |
|---|---|
| Fixed system VIP trust deployment directory | `ABSENT` |
| `operational-trust.json` | `ABSENT` |
| `operational-trust.sha256` | `ABSENT` |
| `operational-status.json` | `ABSENT` |
| `SourceAuthorityHelper` | `ABSENT` |
| User-local `status-high-water` directory | `ABSENT` |

Because the paths are absent, their file types, owners and modes are not
available. No filesystem metadata establishes issuer provenance, key custody,
status freshness, revocation responsibility, protected monotonic state, or
verifier/helper qualification. Source-rights and ordinary-purpose trust/status
paths supplied later in their closed startup bundles are separate required
inputs; no current paths or bytes were supplied or inspected for them.

This matches R262's earlier `NOT_PRESENT` observation; no changed deployment
presence was observed. Absence is an environmental observation, not proof
that an issuer or configuration cannot later be established.

## 5. Proposed sequence and resource ceiling disposition

Carry forward the separately proposed ceilings, pending review by the
Architect and independent issuer:

| Ceiling | Ordinary BUILD proposal | Subsequent SERVE proposal | Evidence/limit |
|---|---:|---:|---|
| `max_model_loads` | 1 | 1 | Separate grants and accounting; do not combine into one multi-operation grant. |
| `max_encoded_inputs` | 3 | 1 | BUILD encodes three VIDEO_WINDOW entries; SERVE encodes the one frozen text query. |
| `max_wall_clock_seconds` | 120 | 60 | Proposals only; ordinary BUILD persistence and local serving have not been measured. |
| `max_rss_bytes` | 4 GiB | 2 GiB | Proposals only; RSS observations below were sampled in a different exploratory route. |
| `max_mps_driver_bytes` | 8 GiB | 4 GiB | Proposals only; no continuous containment claim. |
| `max_temp_bytes` | 256 MiB | 64 MiB | Explicit reserve proposals; actual BUILD/SERVE temporary use is unknown. |

R255 records one historical R254 exploratory attempt: one model load, four
encoded inputs (three video windows plus one text query), 10.6846 seconds
reported elapsed time, sampled peak RSS 1,244,430,336 bytes, sampled peak MPS
driver memory 2,685,358,984 bytes, and zero sampled temporary bytes. It is
not an ordinary BUILD or serving measurement, continuous monitoring result,
or operational ceiling. Splitting the four encoder calls across two purposes
is consistent with the proposed three-input BUILD and one-input SERVE limits.
The purpose limits are separate and permit one model load in each distinct
operation, not two loads in a single grant.

`LOCAL_V2_SERVING` also requires `max_queries`; the purpose contract currently
uses a positive integer ceiling. Recommend `max_queries=1` for the single
approved session/query. This is an additional operation-count field, not one
of the six resource ceilings above. No grant value is issued here.

Required sequence remains strictly separated:

1. Complete source-rights and lineage evidence and an independently trusted
   `ORDINARY_V2_SOURCE_RIGHTS` proof.
2. Establish and approve issuer/key custody, exact public-key/config digests,
   fixed verifier/helper identity, status freshness/revocation duties and
   protected high-water handling.
3. Issue a separate one-attempt `ORDINARY_V2_BUILD` release bound to the
   adjudicated application identity, exact private workload and reviewed
   ceilings.
4. Build only the authorized ordinary index, then preserve affirmative
   successful terminal evidence bound to its attempt and completion digest.
   Persisted successful-looking bytes alone are insufficient; interrupted,
   failed, uncertain or unobserved publication remains ineligible, and
   automated crash recovery remains unqualified.
5. Have an independent verifier rehash/reconcile output and issue a distinct
   `ORDINARY_V2_OUTPUT_ATTESTATION`; only then perform ordinary admission.
6. Issue a separate one-session `LOCAL_V2_SERVING` release bound to the
   admitted snapshot, application identity, exact query, namespace, attempt,
   validity and SERVE ceilings; only then start the serving session.

No existing R254 exploratory grant is reusable. Owner source-use approval
does not release any of these execution operations.

## 6. Exact unresolved prerequisites and disposition

1. Confirmed identities, delegated duties and provenance for source-rights
   authority, operational issuer, key custodian, independent output attester,
   and trust/status/revocation custodian remain pending. Roles may be combined
   only where independence constraints remain satisfied; the Controller may
   not sign its execution authority or attest its own output.
2. Third-party source rights, consent and lineage evidence remain unverified.
   Owner policy approval is not that evidence.
3. Exact approved public-key fingerprints, issuer authority, private-key
   custody, operational config digests, fixed verifier/helper deployment and
   independent deployment qualification are not observed.
4. Purpose-specific source-rights, BUILD, output-attestation and local-serving
   trust config/status inputs and current status/revocation ownership are not
   established. All fixed deployment metadata locations checked above are
   absent.
5. The complete private source/workload manifest and prepared artifacts were
   not accessed by this task. Their private exact commitments must be
   independently reverified when a separately authorized release is prepared.
6. The one operation application identity is proposed as HEAD
   `74dfba93918cb14f309f774d7b4513f06ad8da88` / tree
   `9296863316ded610e9abb343502a7f04540e5c18`, with substantive reviewed
   source provenance retained as `24176f1a358746cba3c4ed6ca55bb4b9ca9b7c50`
   / `c63b103db1b2f1f0a719b1b7f6b73a93c11ff956`. This exact execution choice
   still requires Architect adjudication before release issuance.
7. The six proposed ceilings above require exact operation-specific review.
   They are not signed grants. The native Swift host-toolchain blocker remains
   historical and is not reopened here.

## 7. Preserved boundaries

This preparation used repository/Git evidence and bounded path metadata only.
No private source locator or manifest, prepared frame, source video,
credential, private key, trust file content, or confidential rights record
was opened or copied. No signature verification or signing operation was
invoked. No trust root, helper, status, grant, reservation or index was
created, activated, consumed or published. No model was loaded, no inference
or provider call ran, no download or non-repository network operation
occurred, and no serving, admission, canonical-main integration or Gate
promotion took place.

**R193 remains incomplete and held.** This packet only records the bounded
preparation and recommendations; R265 grants no operational release.
