# Task 15 Batch-006 Historical Structural Blocker Forensics Classification

## Executive Summary

| Attribute | Value |
|---|---|
| **Task** | `TASK15-BATCH006-HISTORICAL-STRUCTURAL-BLOCKER-FORENSICS` |
| **Launch Snapshot Commit** | `10655af6654fedd651c6f8de9170c4f998ee7880` |
| **Task15 Lane-A HEAD** | `703a55c26d3fbd483d0fd60e1813c30d50d44d94` |
| **Mode** | Read-Only Forensics (No Code/Test/Shared-State Fixes) |
| **Overall Classification** | **`TASK15_BATCH006_MIXED_FINDINGS`** |

This forensic audit resolved the three observed structural verification failure families encountered during the historical integrity verification of launch packet Batch-006 at commit `10655af6`.

---

## Detailed Findings by Failure Family

### Family 1: H3-B04 Contract Fingerprint Mismatches
- **Observed Errors**:
  - `contract fingerprint mismatch for H3-B04: vip_fvs_local_semantic`
  - `contract fingerprint mismatch for H3-B04: vip_fvs_retrieval_adapter`
  - `produced contract fingerprint does not match candidate blob for H3-B04: vip_fvs_retrieval_adapter`
  - `produced contract fingerprint does not match candidate blob for H3-B04: vip_fvs_local_semantic`
  - `produced contract fingerprint does not match candidate blob for H3-B04: vip_fvs_semantic_index`
  - `produced contract fingerprint does not match candidate blob for H3-E01: gate3_refinement`
- **Classification**: **`VERIFIER_EVOLUTION_FALSE_NEGATIVE`**
- **Forensic Evidence**:
  - Node `H3-B04` in `atlas.json` at snapshot `10655af6` is in state `VERIFY_READY` with exact candidate generation `73959e08ce962d9d21d294b29a703afc69e54009`.
  - The producer contract transition mechanism (`authorized_self_transition` and `produced_blob_mismatches` in [`scripts/remaining_work_contracts.py`](file:///Users/yusuf/Repos/video-intelligence-pipeline/scripts/remaining_work_contracts.py), introduced in commit `a6e72829`) was explicitly designed to allow a candidate producer to consume older contract fingerprints while registering advanced output fingerprints in `atlas.json`, provided that the candidate commit contains the exact source files matching those blobs.
  - When verified within a valid Git repository root, all candidate Git commits (`73959e08`, `5a092cd2`) exist in repository object history, and the exact Git blobs match:
    - `src/vip_fvs/retrieval_adapter.py@73959e08` = `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6` (Exact match)
    - `src/vip_fvs/local_semantic.py@73959e08` = `a00fd25861358a022f1fcfc97eae434f5bd62bc8` (Exact match)
    - `src/vip_fvs/semantic_index.py@73959e08` = `e81fd15ee243b59b02bace14131c9d6b39b66701` (Exact match)
    - `src/gate3/refinement.py@5a092cd2` = `a27f0081a94900ad3abc37f09e04d26345428062` (Exact match)
  - In Lane A's verification execution, the command was invoked with `--root /tmp/task15-batch-006-fi2JP7`, which was a bare file extract without a `.git` directory. As a consequence, `git -C <root> rev-parse` failed with exit code 128 (`fatal: not a git repository`), causing the verifier to mistakenly classify valid candidate blobs as absent and reject the authorized self-transition.
  - Therefore, at the historical snapshot `10655af6`, H3-B04's contract fingerprints were internally consistent and valid. The failure was a false negative due to execution against a detached directory lacking Git metadata.

---

### Family 2: Missing Implementation-Authorization Governing Blobs for H3-A02 through H3-A07
- **Observed Errors**:
  - `implementation_authorization_governing_blob_missing for H3-A02`
  - `implementation_authorization_governing_blob_missing for H3-A03`
  - `implementation_authorization_governing_blob_missing for H3-A04`
  - `implementation_authorization_governing_blob_missing for H3-A05`
  - `implementation_authorization_governing_blob_missing for H3-A06`
  - `implementation_authorization_governing_blob_missing for H3-A07`
- **Classification**: **`VERIFIER_EVOLUTION_FALSE_NEGATIVE`**
- **Forensic Evidence**:
  - Nodes `H3-A02` through `H3-A07` reference governing authorization record [`docs/agent-runs/run-20261003-gate0-successor-authority-v1/owner-implementation-authorization.json`](file:///Users/yusuf/Repos/video-intelligence-pipeline/docs/agent-runs/run-20261003-gate0-successor-authority-v1/owner-implementation-authorization.json) (`ce17ee6c3bc4952c48c308fbf6789a0a20bb329674e120c3b4e84c4aadecb6f6`).
  - In [`scripts/remaining_work_authority.py`](file:///Users/yusuf/Repos/video-intelligence-pipeline/scripts/remaining_work_authority.py), `validate_implementation_authority` verifies that the governing authority inputs exist at their declared `verified_at_commit`:
    1. `task4_amendment`: commit `2ffcf162f24580fcaed458a7bab397fd8c15c853`, blob `bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96`
    2. `successor_spec`: commit `e717030ad11c214dce6620938a3950ae9e12eef3`, blob `d3d7a4611e375317e651049bceb345fe0d879744`
    3. `successor_implementation_plan`: commit `e717030ad11c214dce6620938a3950ae9e12eef3`, blob `5770a349b2b052e201d9c49b78092cb41bb38d39`
  - Every single commit and blob exists in repository object history and matches with 100% exactness.
  - Crucially: **The verifier does NOT require the governing objects to live in the launch-snapshot working tree.** It explicitly runs `git -C <root> rev-parse <verified_at_commit>:<expected_path>`.
  - When `--root` pointed to the isolated directory `/tmp/task15-batch-006-fi2JP7` without Git objects, `git rev-parse` failed with exit code 128.
  - When evaluated against the repository with Git access, `validate_implementation_authority` returns `(None, actual_digest)` for all nodes `H3-A02` through `H3-A07`.
  - Therefore, all governing blobs are fully preserved and valid in repository history; their reported absence was an artifact of testing in a non-git root.

---

### Family 3: "Historical launch resource leases disagree"
- **Observed Errors**:
  - `historical launch resource leases disagree`
- **Classification**: **`GENUINE_HISTORICAL_SNAPSHOT_INVALID`**
- **Forensic Evidence**:
  - The Launch Pack generator ([`scripts/render-remaining-work-launch-pack.py`](file:///Users/yusuf/Repos/video-intelligence-pipeline/scripts/render-remaining-work-launch-pack.py)) and verifier ([`scripts/verify-remaining-work-atlas.py`](file:///Users/yusuf/Repos/video-intelligence-pipeline/scripts/verify-remaining-work-atlas.py)) establish that a launch pack embodies a common launch-wide resource lease map sourced from `atlas.json`.
  - In `atlas.json` at snapshot `10655af6`, `resource_leases` defines all six lease classes:
    `{"LIGHTWEIGHT_CPU_TEST": 16, "HEAVY_CPU": 2, "FFMPEG_HEAVY": 2, "MODEL_MPS": 2, "MIXED_HEAVY": 1, "ENV_ADMIN": 1}`.
  - All preceding launch packs (Batch-001 through Batch-005) uniformly embedded this complete 6-class dictionary across every single prompt overlay.
  - In Batch-006, four prompts embedded the full 6-class dictionary:
    - `01-H3-B04.md`: `{"ENV_ADMIN": 1, "FFMPEG_HEAVY": 2, "HEAVY_CPU": 2, "LIGHTWEIGHT_CPU_TEST": 16, "MIXED_HEAVY": 1, "MODEL_MPS": 2}`
    - `03-H3-C02.md`: `{"ENV_ADMIN": 1, "FFMPEG_HEAVY": 2, "HEAVY_CPU": 2, "LIGHTWEIGHT_CPU_TEST": 16, "MIXED_HEAVY": 1, "MODEL_MPS": 2}`
    - `04-H3-B05.md`: `{"ENV_ADMIN": 1, "FFMPEG_HEAVY": 2, "HEAVY_CPU": 2, "LIGHTWEIGHT_CPU_TEST": 16, "MIXED_HEAVY": 1, "MODEL_MPS": 2}`
    - `05-H3-E02.md`: `{"ENV_ADMIN": 1, "FFMPEG_HEAVY": 2, "HEAVY_CPU": 2, "LIGHTWEIGHT_CPU_TEST": 16, "MIXED_HEAVY": 1, "MODEL_MPS": 2}`
  - However, prompt `02-H3-A03.md` embedded an overlay containing only:
    - `{"LIGHTWEIGHT_CPU_TEST": 16}`.
  - This truncation was introduced when overlay file `.orchestration/remaining-work/prompts/H3-A03/overlay-authority-reconciliation-001.json` was committed in `d6309b24`.
  - When Batch-006 was rendered in commit `10655af6`, this divergent single-key map was written into `02-H3-A03.md`.
  - The historical verifier equality requirement (`elif snapshot_leases != historical_resource_leases: problems.add("historical launch resource leases disagree")`) was already codified in commit `a6e72829` *prior* to the generation of Batch-006.
  - Because Batch-006 was generated after this rule was already active and in violation of the generator's common-lease contract, this failure is an authentic historical defect in the snapshot itself.

---

## Conclusion & Next Actions

Because Families 1 and 2 are false negatives resulting from execution in a non-git root, but Family 3 is an authentic internal defect in snapshot `10655af6`, the final overall status is **`TASK15_BATCH006_MIXED_FINDINGS`**.

Historical repair or certification requires:
1. Running verifiers against a workspace that retains Git object history access (e.g. providing Git alternates or executing within the repository tree) to resolve the false negatives.
2. Formulating a controller disposition or amendment for the authentic defect in Batch-006's `02-H3-A03` resource lease map.
