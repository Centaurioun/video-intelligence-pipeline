# D21 exact-candidate review

- **Reviewed candidate:** `05cc4fc5714d1a5a65eefe252d2f5627c4d77bb7`
- **Tree:** `906d267a24dbb21fecb00e94513867f9e1468e5e`
- **Base:** `99e4e3778196a4e8f14a40edab3633f4dcd4b839`
- **Review result:** No release-blocking finding.
- **Reproduction:** Reviewer reported **3 passed** in `tests/vip_fvs/integration/test_personal_local_bridge.py`; root reran the exact candidate's assigned focused targets and observed **16 passed**.

The review confirmed the implementation reuses `resolve_manifest_occurrence_ids`, retains revision/source digest/stream checks, and resolves persisted selection identity again when reopening. The generated test covers catalog, point and window persistence, playback refusal, cached preview, and offline-source handling. It adds coverage without removing existing test code. The receipt and D22 handoff distinguish verified fixture behavior from unavailable UI refresh, seek, mounted playback, and real-media qualification.

Non-blocking observation: occurrence resolution currently runs per manifest entry during collection detail. This is acceptable for the tested bounded path; consider resolving once per operation if collection or manifest sizes grow materially.

This is a technical component review, not an Architect acceptance or product/operational qualification.

## VIP-RUL-206 D21-C1 exact candidate

- **Reviewed candidate:** `874a5b815ca75a14bc853cc3787f4cffdaf37bbf`
- **Tree:** `84c928121ec87a8926bf221e1c4111c584f22a54`
- **Parent:** `4f7f940a8d6337dc1f87a0b98135d1557989147c`
- **Signature/worktree:** good signed commit; clean candidate on `codex/vipfin26-d21-20261217`.
- **Review result:** no release-blocking finding.
- **Independent reproduction:** **14 passed** across `test_personal_local_bridge.py` and `test_media_daily_use_bridge.py` with the shared Python interpreter and worktree-local imports.

The review confirmed exact persisted POINT/WINDOW resolution, occurrence/revision/digest/stream matching, valid integer PTS and rational timebase, current playback authorization and source-byte revalidation through the existing resolver, and responses without a locator or playback side effect. The generated matrix denies ambiguous occurrence, changed revision/bytes, offline source, missing authorization, removed selection, and invalid timebase. The request is only evidence of authorization at resolution time. No player, real media, or operational behavior is qualified.
