# VIP-FIN-26 D21 receipt

- **Packet:** D21 · Desktop bridge daily-use integration
- **Base:** `99e4e3778196a4e8f14a40edab3633f4dcd4b839`
- **Candidate commit:** `05cc4fc5714d1a5a65eefe252d2f5627c4d77bb7` (tree `906d267a24dbb21fecb00e94513867f9e1468e5e`)
- **Branch:** `codex/vipfin26-d21-20261217`
- **State:** Generated component review/reproduction complete; final acceptance disposition remains with the Architect.
- **Scope:** `src/vip_fvs/desktop_workspace.py`, `tests/vip_fvs/integration/test_personal_local_bridge.py`, and this D21/D22 handoff documentation. No protected EG2 runtime, real media, model/provider activity, production operation, push, or canonical-main integration.

## Work and regression evidence

The generated Bridge journey covers catalog listing, POINT search, fail-closed source-playback refusal, POINT save with source-native PTS/timebase identity, cached preview, Personal Local WINDOW search/accept/save, collection reopen, source disappearance, saved selection persistence, and cached-preview availability while the original source is offline.

The initial generated regression exposed `COLLECTION_SELECTION_IDENTITY_INVALID` at `collection_add_candidate`: a v1 manifest entry omitted `occurrence_id`, although the admitted `InventoryPayload` could resolve it. The repair delegates occurrence recovery to the existing `resolve_manifest_occurrence_ids` verifier, using the current discovery context's payloads and source-manifest constraints. The same resolver is used when reopening persisted selections. No second identity parser was added. The regression now passes with the repaired implementation.

The new journey was appended to the existing accepted test file; existing test bodies remain in place. Current delta: `tests/vip_fvs/integration/test_personal_local_bridge.py` +247 lines, 0 removed; `src/vip_fvs/desktop_workspace.py` +18/-4. The test changes provide durable generated lifecycle coverage; no temporary print, debugger, or instrumentation statements remain. Existing acceptance assertions were not removed or relaxed.

## Verification

Read-only environment audit selected an already-existing compatible shared engineering interpreter at `/Users/yusuf/.codex/worktrees/211e/video-intelligence-pipeline/.venv/bin/python` (Python 3.13.18; pytest 8.3.3; NumPy 2.5.5; Pillow 13.0.0; anyio 4.16.0; MCP 2.3.0). No package installation or environment mutation occurred. Tests used this explicit interpreter, `PYTHONDONTWRITEBYTECODE=1`, `pytest --import-mode=importlib`, disabled pytest cache, and worktree-local `PYTHONPATH`.

The same interpreter imported `vip_fvs.bridge` and `gate0.canonical_json` from this D21 worktree, confirmed by their absolute `__file__` paths.

Focused verification passed: **16 passed** across `test_personal_local_bridge.py`, `test_media_daily_use_bridge.py`, the ordinary bridge subprocess journey, and the explicit unconfigured-bridge availability case. `git diff --check` passed.

Independent exact-candidate review returned **no release-blocking finding**; the reviewer reproduced the three personal-local Bridge tests. Root reran the four focused targets at the committed candidate and observed **16 passed**. See [REVIEW.md](REVIEW.md); its non-blocking note concerns repeated per-entry occurrence resolution if collection sizes grow materially.

## Limits and handoff

This is generated-fixture evidence only. Source playback is refused without the applicable authorization and returns no locator. Cached preview availability is separate from original-source availability. The Bridge exposes no desktop refresh operation and no explicit seek operation; those gaps and the existing D13 refresh obligation are carried in [the versioned D22 consumer contract](../D22/CONSUMER_CONTRACT.json). No UI refresh, mounted playback, frame-accurate seeking, or real source availability qualification is claimed.

Availability semantics follow the shared E12-C1 contract: known original-source states may be `AVAILABLE` or `UNAVAILABLE`; missing or `NOT_OBSERVED` evidence is public `UNKNOWN`, with evidence state preserved separately. A cached preview does not prove the original is available.

## Changed paths

- `src/vip_fvs/desktop_workspace.py`
- `tests/vip_fvs/integration/test_personal_local_bridge.py`
- `docs/agent-runs/2026-12-17-vip-fin-26/D21/RECEIPT.md`
- `docs/agent-runs/2026-12-17-vip-fin-26/D21/REVIEW.md`
- `docs/agent-runs/2026-12-17-vip-fin-26/D22/CONSUMER_CONTRACT.json`

No push or main integration performed. Component review passed; this does not claim Architect acceptance, UI completion, or operational qualification.
