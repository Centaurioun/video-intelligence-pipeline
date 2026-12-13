# R279 P1 Expiry Boundary and Shared Transport Startup Receipt

**Status:** `READY_FOR_INDEPENDENT_REVIEW`

**Authority:** Architect-directed bounded absolute-expiry correction and one shared reopen-only startup contract for the P2 MCP and P3 desktop adapters.

## Candidate

- Execution branch: `codex/vip07-r279-product-completion-20261213`
- Accepted S1 starting checkpoint: `45c5b6dfb908366861c5fc69ffce2067a26d1aaa`, tree `743fd50ab4552ca7ca7bf3981ef8e7c8177310c2`
- P1 correction commit: `da832270 (fix: recheck Personal Local authorization expiry at execution boundaries)`
- Shared transport startup commit: `93a8e2749c96827f66ecb23d73080538af521574`
- Shared transport startup tree: `03bf1242fe06b01db22640fcb8fbc2eaac51fad6`
- P1 query implementation commitment after the expiry correction: `2060a2f6b004dfd679f36e38fc056cda5655a40ef04dda213088c193f55c1833`
- Session implementation commitment remains `9aa9dba9b1ffd207e2239dffa44c972880336b0bf10f51fdb7652c80fe2681fb`.

Both commits have valid Git signatures. The shared execution branch was fetched immediately before publication; its parent was the accepted S1 checkpoint. The branch update was a normal fast-forward push, and a subsequent fetch confirmed remote HEAD `93a8e2749c96827f66ecb23d73080538af521574`. Canonical `main` and `origin/main` remain `8b726fdb38835b808deddf6a654b22575abb3889`.

## Absolute query authorization expiry

`PersonalLocalSearchConstructionGate.check_boundary()` now compares the authorization's absolute `expires_at` value to UTC wall time before continuing through the existing monotonic deadline and resource checks. The existing boundary call sites cover the pre-constructor claim, query-encoding boundaries, and pre-success return. No ranking, runtime, DTO, authorization schema, or public interface changed. The monotonic deadline checks and existing hook order remain intact.

The focused regression uses a controlled UTC clock and verifies refusal when the absolute authorization expires after preparation but before constructor claim, between constructor completion and query encoding, and before success publication. The new test first failed against the old implementation because the pre-constructor boundary did not raise after expiry; it passes with the correction.

## Shared transport startup contract

The Controller-owned module `src/vip_fvs/personal_local_search_transport.py` defines one startup argument and open contract for MCP and bridge transports:

- `add_personal_local_search_startup_arguments(parser)` adds the four pinned record arguments: session authorization path and expected SHA-256, startup evidence path, and completion evidence path.
- `open_personal_local_search_from_transport_args(args)` returns `None` when all four options are absent, refuses partial startup configuration, reads the pinned inputs with no-follow regular-file checks and fixed byte limits, validates their recorded digests, and calls only `open_existing_authorized_session(...)`.
- The opener obtains the state root and direct-modality identity path from the parent authorization and reuses its pinned startup and build evidence commitments. It does not initialize or replenish a session.

Dedicated unit tests cover the absent and partial configuration paths, pinned argument propagation into the existing-session opener, a prohibition against session initialization, and symlink refusal. P2 and P3 have been instructed to consume this helper in their owned transport startup/shutdown paths. Until their wiring is complete, the helper test proves the shared contract but not live MCP or bridge startup.

The supplied authorization record and digest must originate from an applicable trusted local launcher. This helper checks the closed canonical record, its caller-supplied digest, pinned evidence, state commitments, and existing session ledger; it does not create parent authority or independently establish an external Owner-consent signature. No real execution is authorized by this receipt.

## Verification

Test interpreter: the existing VIP Python 3.13 test environment at `VIP_TEST_PYTHON=/Users/yusuf/VIP-Workspace/runtime/environments/vip07-r215-test-py313/bin/python` (observed Python 3.13.18, pytest 8.3.3, NumPy 2.3.5, Pillow 12.0.0). The relevant `vip_fvs` import resolved from this Controller worktree; no dependencies were installed. The registered EG2 v2 interpreter was separately bootstrapped at model-free scope and returned `READY_MODEL_FREE`, `PROCESSOR_READY_MODEL_FREE`; model loading and inference were `NOT_PERFORMED`.

Because existing unit and integration fixtures import same-named helper modules, their owning test files were run as separate pytest invocations with the worktree-specific `PYTHONPATH=src:experiments:tests/vip_fvs/unit:tests/vip_fvs/integration`:

- `tests/vip_fvs/integration/test_personal_local_search.py`: **6 passed**.
- `tests/vip_fvs/unit/test_personal_local_search_session.py`: **19 passed**.
- `tests/vip_fvs/unit/test_personal_local_search_transport.py`: **4 passed**.

`git diff --check` passed. `scripts/verify-workspace.sh --mode feature-worktree --expected-head 93a8e2749c96827f66ecb23d73080538af521574` passed with one `reference-pack source/map integrity` check `SKIPPED / NOT_OBSERVED` because external reference sources are absent. The verifier's tracked-file high-confidence secret scan found no matches; redacted Gitleaks over `45c5b6df..93a8e274` reported no leaks. Development source-authorization enforcement remains `DISABLED_BY_OWNER`.

## Limits and next work

- Independent bounded code review is pending.
- MCP and desktop adapters are still in progress and have not yet consumed the published startup helper.
- N2 continues on its five exclusive Swift paths; P3 remains unrouted pending the explicit handoff for `VIPDesktopApp.swift`.
- The new P1 query implementation commitment must be used by any subsequent stable query authorization. No old commitment is rewritten, and historical BUILD evidence remains unchanged.
- No real/model inference, protected/real-source access, provider activity, production activation, Gate promotion, or canonical-main integration occurred.
