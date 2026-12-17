# VIP-FIN-26 D21 receipt

- **Packet:** D21 · Desktop bridge daily-use integration
- **Base:** `99e4e3778196a4e8f14a40edab3633f4dcd4b839`
- **D21-C1 candidate:** `874a5b815ca75a14bc853cc3787f4cffdaf37bbf` (tree `84c928121ec87a8926bf221e1c4111c584f22a54`, parent `4f7f940a8d6337dc1f87a0b98135d1557989147c`)
- **Branch:** `codex/vipfin26-d21-20261217`
- **State:** `COMPONENT_VERIFIED` under delegated VIP-RUL-205 acceptance; BD21 released. D22 remains held pending SA21.
- **Scope:** `src/vip_fvs/desktop_workspace.py`, `tests/vip_fvs/integration/test_personal_local_bridge.py`, and this D21/D22 handoff documentation. No protected EG2 runtime, real media, model/provider activity, production operation, push, or canonical-main integration.

## Work and regression evidence

The generated Bridge journey covers catalog listing, POINT search, fail-closed source-playback refusal, POINT save with source-native PTS/timebase identity, cached preview, Personal Local WINDOW search/accept/save, collection reopen, source disappearance, saved selection persistence, and cached-preview availability while the original source is offline. D21-C1 adds `collection_seek_request(collection_id, selection_id)`: it requires one persisted selection, validates occurrence/revision/digest/stream and integer PTS with rational timebase, reuses the existing authorized source resolver to revalidate the current bytes, and returns a typed seek request without playback or a locator. POINT preserves its point PTS; WINDOW targets its start PTS and retains its end boundary. Missing authorization, changed bytes, offline source, and removed selection fail closed.

The initial generated regression exposed `COLLECTION_SELECTION_IDENTITY_INVALID` at `collection_add_candidate`: a v1 manifest entry omitted `occurrence_id`, although the admitted `InventoryPayload` could resolve it. The repair delegates occurrence recovery to the existing `resolve_manifest_occurrence_ids` verifier, using the current discovery context's payloads and source-manifest constraints. The same resolver is used when reopening persisted selections. No second identity parser was added. The regression now passes with the repaired implementation.

The new journey was appended to the existing accepted test file; existing test bodies remain in place. The D21-C1 delta adds the Bridge operation and dispatch contract, saved-selection seek resolver, matrix assertions and handoff updates. It preserves existing acceptance assertions and introduces no player/playback implementation.

## Verification

Read-only environment audit selected an already-existing compatible shared engineering interpreter at `/Users/yusuf/.codex/worktrees/211e/video-intelligence-pipeline/.venv/bin/python` (Python 3.13.18; pytest 8.3.3; NumPy 2.5.5; Pillow 13.0.0; anyio 4.16.0; MCP 2.3.0). No package installation or environment mutation occurred. Tests used this explicit interpreter, `PYTHONDONTWRITEBYTECODE=1`, `pytest --import-mode=importlib`, disabled pytest cache, and worktree-local `PYTHONPATH`.

The same interpreter imported `vip_fvs.bridge` and `gate0.canonical_json` from this D21 worktree, confirmed by their absolute `__file__` paths.

The original frozen D21 candidate passed **16 tests** across its four focused targets. D21-C1 passed **15 tests** across `test_personal_local_bridge.py`, `test_media_daily_use_bridge.py`, and `test_bridge_discovery.py`; the matrix includes valid POINT/WINDOW, ambiguous occurrence, changed revision/source bytes, offline source, missing authority, removed selection, invalid timebase and locator exclusion. The earlier interpreter/import mismatch was resolved through explicit shared-interpreter selection and worktree-local `PYTHONPATH`; no package or environment changed.

Independent exact-candidate review of `874a5b815ca75a14bc853cc3787f4cffdaf37bbf` returned **no release-blocking finding** and reproduced **14 passed** across the focused Bridge and daily-use suites. `git verify-commit` reported a good signature. The earlier review of `05cc4fc5714d1a5a65eefe252d2f5627c4d77bb7` remains historical evidence in [REVIEW.md](REVIEW.md); its non-blocking per-entry occurrence-resolution observation remains applicable to collection detail, not the new seek path.

## Limits and handoff

This is generated-fixture evidence only. Source playback and seek resolution are refused without applicable authorization and return no locator. A seek request proves resolution and authorization at that instant; it is not perpetual authorization. Cached preview availability is separate from original-source availability. The Bridge still exposes no desktop refresh operation; the outstanding D13 refresh obligation is transferred to D22 in [the versioned consumer contract](../D22/CONSUMER_CONTRACT.json). No UI refresh, mounted playback, actual playback, or real source availability qualification is claimed.

Availability semantics follow the shared E12-C1 contract: known original-source states may be `AVAILABLE` or `UNAVAILABLE`; missing or `NOT_OBSERVED` evidence is public `UNKNOWN`, with evidence state preserved separately. A cached preview does not prove the original is available.

## Changed paths

- `src/vip_fvs/desktop_workspace.py`
- `src/vip_fvs/bridge.py`
- `tests/vip_fvs/integration/test_personal_local_bridge.py`
- `docs/agent-runs/2026-12-17-vip-fin-26/D21/RECEIPT.md`
- `docs/agent-runs/2026-12-17-vip-fin-26/D21/REVIEW.md`
- `docs/agent-runs/2026-12-17-vip-fin-26/D22/CONSUMER_CONTRACT.json`

Delegated D21/D21-C1 component acceptance is `COMPONENT_VERIFIED` and BD21 is released under VIP-RUL-205/206. No canonical-main integration or operational qualification is claimed. D22 remains held pending SA21.
