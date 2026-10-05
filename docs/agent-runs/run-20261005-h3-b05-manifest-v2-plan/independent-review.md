# Independent Review — H3-B05 Manifest v2 Implementation Plan

**Task:** `H3-B05-PROTECTED-MODEL-RELEASE-MANIFEST-V2-IMPLEMENTATION-PLAN`
**Review lane:** `impact-readonly-audit`
**Base:** `2cd4e7393c15b216ce155a7418c955963423d2f3`
**Mode:** read-only repository impact audit; no implementation or model execution.

## Findings

1. **No B05 protected-release manifest implementation currently exists.** The v1 JSON schema under `docs/agent-runs/run-20261004-h3-b05-model-artifact-admission/` and B05 decision/candidate-admission records are contracts/evidence artifacts. The audit found no code reader, writer, validator, or v1/v2 dispatch seam for those artifacts.
2. **Do not reuse index-generation manifest code as the release-manifest reader.** `experiments/persistent_local_index/model_space.py` and `storage.py` load/write generation manifests. Those artifacts describe index generation identity and are not B05 model release manifests.
3. **The semantic identity boundary is explicit and narrow.** `model_space.py` owns the nine-field `SemanticSpace`, `canonical_json`, processor digest, image-preprocessing digest, and `semantic_space_id`. The approved v2 design preserves these algorithms; only the single-file raw content digest is projected into the existing `SemanticSpace.weights_sha256` field.
4. **Runtime loaders are adjacent consumers, not manifest readers.** `experiments/persistent_local_index/local_model.py` validates a configured single weight digest and processor/revision before an injected runtime open. `src/gate0/adapters/siglip_local.py` separately loads local SigLIP assets. This plan correctly leaves both untouched and prohibits model execution.
5. **B05 admission records are static contracts today.** Existing decision, benchmark candidate-admission, offline-smoke, and v2 design artifacts have no executable record writer. A future result should use a new versioned output and preserve the historical records.

## Plan-Level Review and Repair Record

A separate read-only plan reviewer inspected candidate commit `3592992e81be68b0193706f32af6fe28e8efa12b` against the user request and approved design. The review returned **NEEDS WORK** with three findings:

1. The matrix covered 16 cases while the approved attack matrix defines A01–A22; authority binding, immutable model identity, processor/preprocessor swaps, semantic-space laundering, TOCTOU, publication race, network/cache override, legacy relabeling, and incomplete-evidence failures were missing or underspecified.
2. Tasks 2–4 ran tests before their modules/CLI existed without an executable scaffold, risking import or collection failures that are not behavioral RED.
3. Plan prose and DAG differed on when T3 tests could be authored.
4. The A07 mapping named symlink and hardlink tests but did not name a behavioral oracle for FIFOs, sockets, device files, or directories masquerading as files.

The candidate was repaired by adding explicit coverage mappings for all A01–A22 and concrete RED/GREEN oracles, adding importable `NOT_IMPLEMENTED`/JSON seed scaffolds before RED runs, aligning plan prose and DAG ownership/scheduling, and adding a named FIFO/socket/device/directory refusal test. Re-review of the repaired candidate is pending.

## Final Plan Review Disposition

A fresh read-only reviewer inspected final plan candidate `aa4d07d2813d248990f58d7b6d90aa0819a0c2c2` and returned **PASS** with no findings. The reviewer confirmed exact coverage of all 22 design attack IDs, including A07 FIFO/socket/device/directory oracles; assertion-based RED scaffolds; and coherent ownership, DAG and plan sequencing. This is a review of planning artifacts only, not implementation certification.

The impact map **PASSes** against source inspection. Compatibility hazards carried forward are: literal version dispatch; preserve frozen v1 `weights_sha256`; never conflate raw and set digests; preserve the exact `SemanticSpace` algorithm; and fail closed for multi-file semantic projection without separate authority.

## Limits

These reviews cover plan/impact documentation only. They did not review a completed implementation, execute implementation tests, open model artifacts, verify current model bytes, exercise a protected release, or establish selection/license/acquisition authority. A separate feature-level review remains mandatory during the later implementation task.
