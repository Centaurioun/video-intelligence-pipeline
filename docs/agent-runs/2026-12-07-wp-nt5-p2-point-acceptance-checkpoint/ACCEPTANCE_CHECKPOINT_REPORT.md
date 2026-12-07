# P2 Image-to-POINT Acceptance Checkpoint — Ruling 091A

Date: 2026-12-07

## Scope and anchor

Task: `VIP07-WP-NT5-P2-POINT-ACCEPTANCE-CHECKPOINT-091A`.

Base: `571d3a3f4ff22cee142b4d603696af9c118d016b`; base tree: `247ab446305c5904e2f9cc7748e173f544e9d39b`.
Canonical main observed at `92788977033515770c58444592dbcc65fde31ae6`.
Frozen P1 acceptance blob: `67c1666a4482b6d0e5e5639141576922e96f11c2`.

This checkpoint adds only the P2 plan reconciliation, acceptance-test module, and evidence. No production source is changed. P1 remains accepted; no P1 remediation, P2 production implementation, P4/P5, VIDEO_WINDOW, P6, P7, model execution, archive access, or Gate promotion was performed.

## Six-cycle reconciliation

1. **Evidence:** the accepted P1 operation composes reference admission and image encoding; existing search provides exact vector ranking, active-row handling and guarded metadata access. The prior P2 sketch using a precomputed vector did not bind those steps to one attested generation snapshot.
2. **Root cause:** encoding before attestation, or reopening an index after verification, permits a query to escape the generation/snapshot whose provenance was checked.
3. **Contract:** one shared creation-lock and generation-writer-lock transaction must verify independently supplied attestation and metadata commitments, consume the P1 reference exactly once, rank persisted POINT vectors, join source-native candidate attribution, and release locks on all paths.
4. **Acceptance:** the new fixture uses real schema-v2 SQLite and vector files, a synthetic receipt and the actual generation-attestation verification path. Existing P1 reference-consumption regressions were run separately.
5. **Adversarial coverage:** tests specify invalid commitments and attestation ordering, malformed embeddings, strict top_k, ties/inactive rows/filtering, ambiguous attribution, empty/no-eligible results and schema-v1 refusal. P2 behavior remains unimplemented; those checks currently stop at the intentional missing-interface boundary.
6. **Scope:** 091A is test/planning/evidence only. 091B remains unapproved pending Architect review. No protected data, provider/model, installation, destructive Git, or canonical-main operation occurred.

## Verification evidence

Command environment: `/Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python`, `PYTHONPATH=src:experiments`.

- `python -m pytest tests/vip_fvs/unit/test_image_reference_retrieval.py -v`: exit 1; 22 collected, 21 failed with `INTERFACE_RED` because `PersistentLocalSemanticIndexEngine.query_image_reference` is absent, 1 passed (`test_ac91_10_existing_text_and_similarity_interfaces_remain_compatible`). Full output: `p2_acceptance_test_output.txt`.
- `python -m pytest tests/vip_fvs/integration/test_reference_consumption_integration.py -v`: exit 0; 28 passed. Full output: `p1_reference_consumption_regression.txt`.
- The initial focused run exposed a fixture profile dimension mismatch, corrected to the actual 768-dimensional EmbeddingGemma2 profile before the recorded run. It was setup failure, not product behavior evidence.
- `git diff -- src experiments` was empty at inspection. The pre-existing untracked `apps/macos/VIPDesktop/.build/` was preserved and excluded.

## Candidate disposition requested

Request Architect review of the test-only checkpoint. No P2 production source is authorized by this checkpoint. Preserve the accepted P1 and frozen test blob. Await explicit ruling before 091B.
