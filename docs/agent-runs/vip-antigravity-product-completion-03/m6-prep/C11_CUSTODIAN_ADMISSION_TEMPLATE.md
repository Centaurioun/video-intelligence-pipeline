# `C11` Offline Custodian Admission Sheet Template

**Status:** `TEMPLATE_ONLY — CORPUS_ADMISSION_NOT_AUTHORIZED`  
**Boundaries:** Zero real/private media paths, zero file reads, zero corpus selection. `GOLD_ACCEPTED=false`, `STUDY_EXECUTION=NOT_AUTHORIZED`.  
**Companion Schema File:** `C11_CUSTODIAN_ADMISSION_TEMPLATE.yaml`  
**Aligned With:** `docs/superpowers/specs/2026-12-26-vip-c12-study-protocol-readiness.md` (§3.1, §3.3) & `docs/superpowers/plans/2026-12-17-vip-discovery-packets.md` (`C11`)

---

## 1. Purpose & Privacy Boundary

The `C11` Custodian Admission Sheet is the offline governance artifact completed by the Corpus Custodian & Owner when selecting `5–10` representative local videos prior to `A22` import and `C22` joint freeze.

- **Public/Git Output Rule:** Only the sanitized `decision_id` and `corpus_manifest_digest` (and aggregate slot counts) belong in shared/versioned handoffs. Real filesystem paths, personal identifiers, and raw metadata text remain strictly outside Git in the restricted `C11`/`C22` vault.
- **No-File-Reads Rule:** Filling `C11` planning templates inspects zero media bytes.

---

## 2. Mandatory Schema Sections (`C11_CUSTODIAN_ADMISSION_TEMPLATE.yaml`)

| Section | Required Fields | Validation & Fail-Closed Guard |
|---|---|---|
| `sanitized_decision` | `decision_id`, `corpus_manifest_digest`, `admitted_at_utc`, `effective_from_utc`, `expires_at_utc`, `revoked`, `revocation_ref` | `effective_from_utc < expires_at_utc`; `revoked == false`; sanitized `decision_id` returned externally |
| `eligibility_guard` | `min_eligible_videos: 5`, `max_eligible_videos: 10`, `declared_eligible_count`, `under_minimum_disposition: "INCONCLUSIVE"` | **`< 5` eligible guard:** if `declared_eligible_count < 5` (or `> 10`), abort `C22` freeze and mark study `INCONCLUSIVE` (`STOP_INCOMPLETE_PROVENANCE`) |
| `custodian_and_operator_governance` | `custodian_id`, `custodian_attestation_ref`, `authorized_operator_id`, `study_lead_id`, `architect_approval_ref` | Independent sign-off required prior to `C22` freeze (`RUL-130B`) |
| `rights_consent_and_handling_policy` | `rights_basis`, `third_party_consent_verified`, `local_only_processing_required`, `external_ai_disclosure_permitted`, `network_egress_permitted`, `derivative_and_index_policy`, `viewing_limits`, `retention_and_expiry_policy` | Source media remains immutable/read-only; `allow_edited_media_export=false`; blinded judges never see filename, `arm_id`, `rank`, `score`, or co-judge labels |
| `resource_ceiling` | `max_members`, `max_occurrences`, `max_source_bytes_per_video`, `max_total_source_bytes`, `max_store_bytes`, `max_member_artifact_bytes`, `max_total_artifact_bytes`, `max_window_rows`, `max_result_candidates`, `max_wall_clock_seconds`, `max_rss_bytes`, `max_mps_driver_bytes`, `max_temp_bytes` | Aligned with `EG2ResourceLimits` (`6 GiB` RSS / `8 GiB` MPS driver / `64 MiB` temp) and `PersonalLocalLibrarySearchSessionAuthorization` bounds |
| `lineage_partition_rules` | `invariant`, `allowed_partitions: ["EVALUATION", "DEV_OR_SMOKE"]`, `forbid_cross_partition_lineage_split: true` | Every `lineage_group_id` must map 100% of its recordings to a single partition (`C12` §3.3) |
| `video_slots` (`C11-V01` .. `C11-V10`) | `slot_id`, `required`, `eligible`, `video_id`, `lineage_group_id`, `partition`, `source_sha256`, `source_revision_id`, `occurrence_id`, `restricted_media_ref`, `rights_cleared`, `consent_status`, `viewing_tier`, `retention_days`, `expires_at_utc`, `revoked`, `frozen_metadata` | Slots `V01–V05` required; `V06–V10` optional. `frozen_metadata` (`title`, `description`, `tags`) frozen before semantic indexing (`MetadataVideo.semantic_score` forbidden) |

---

## 3. Offline Schema Validation Checklist (Before `C22` Joint Freeze)

1. Confirm `5 <= count(slot where eligible == true and rights_cleared == true and revoked == false) <= 10`; otherwise fail closed as `INCONCLUSIVE`.
2. Confirm every `lineage_group_id` maps to exactly one `partition` (`EVALUATION` or `DEV_OR_SMOKE`).
3. Confirm `expires_at_utc` for every slot is strictly after the planned `C22–C24` completion window and `max_retention_days` matches `PersonalLocalStartupConfig.retention_policy.expires_after_days`.
4. Confirm `frozen_metadata` contains zero semantic/LLM-generated captions or scores.
5. Publish only sanitized `(decision_id, corpus_manifest_digest, eligible_count)` to shared status ledgers; keep `restricted_media_ref` and private titles outside Git.
