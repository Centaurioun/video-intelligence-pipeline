# R261 Local V2 Product Serving Implementation Receipt

**Disposition:** `PARTIAL_IMPLEMENTATION_PUBLISHED / T1_TEST_ONLY_ADMISSION_BOUNDARY_BLOCKED / REMEDIATION_ACCEPTED`

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Campaign:** `VIP07-R261-LOCAL-V2-PRODUCT-SERVING-IMPLEMENTATION`
**Execution branch:** `codex/vip07-r193-runtime-readiness-20261209`
**Initial implementation candidate:** `6b6803a60274c76f390924ce4ac82aa299ca6800`
**Reviewed remediation candidate:** `96b55798c6c13a358272835c5b411bcab4c0583c`
**Remediation candidate tree:** `c6aa9176422e58ff0f5d54f6b35ba474acf59c29`

## Published implementation

The signed candidate adds a shared supervised local V2 session and composes its
startup and query path through CLI, MCP, Python bridge and Swift desktop entry
points. The common startup contract pins `--local-v2-selected`,
`--local-v2-config` and `--expected-local-v2-config-sha256`. The implementation
checks configuration completeness, keeps request payloads from supplying
authority, bounds session queries and closes the shared session deterministically.
Production startup still verifies independently issued authority and ordinary
V2 admission before construction.

Commit `6b6803a60274c76f390924ce4ac82aa299ca6800` is signed and was pushed
fast-forward to the existing execution branch. No canonical-main integration or
Gate promotion was performed. The generated, untracked Swift `.build/` directory
was left untouched and excluded from the commit.

## Verification evidence

- Expanded W5 Python regression selection on remediation candidate `96b5579`:
  **268 passed, 0 skipped**, exit 0 across three invocations: the 12-file
  serving/admission/authority selection (232 passed), three transport-serving
  regressions (24 passed), and CLI acceptance (12 passed). The selection adds
  the new idle-expiry test relative to the 267-pass baseline. Python was the
  pinned persistent V2 runtime; existing R215 test packages were added through
  `PYTHONPATH` for MCP SDK availability. No dependency install or download
  occurred.
- Reproduction environment: Python
  `/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000/bin/python`, with the existing R215 site-packages at
  `/Users/yusuf/VIP-Workspace/runtime/environments/vip07-r215-test-py313/lib/python3.13/site-packages` on `PYTHONPATH`. All three W5 invocations used `uv run --offline --no-project --python <pinned-python> --with-requirements requirements/gate0.lock python -m pytest -q -ra`; no network or package mutation was performed. The selected paths were:

  1. `tests/vip_fvs/unit/test_local_v2_session.py tests/vip_fvs/unit/test_local_v2_authority.py tests/vip_fvs/unit/test_eg2_candidate_identity.py tests/vip_fvs/unit/test_pilot_runtime.py tests/vip_fvs/unit/test_source_authority_contracts.py tests/vip_fvs/unit/test_bridge.py tests/vip_fvs/unit/test_video_serving.py tests/vip_fvs/integration/test_local_v2_product_serving.py tests/vip_fvs/integration/test_mcp_server.py experiments/persistent_local_index/tests/test_ordinary_v2_admission.py experiments/persistent_local_index/tests/test_video_persistence.py experiments/persistent_local_index/tests/test_cli_e2e.py` — 232 passed, exit 0.
  2. `tests/vip_fvs/integration/test_video_serving.py tests/vip_fvs/integration/test_bridge_discovery.py tests/vip_fvs/integration/test_video_reference_bridge.py` — 24 passed, exit 0.
  3. `tests/vip_fvs/integration/test_cli_acceptance.py` — 12 passed, exit 0.
- Direct affected subset after the expiry fix: **59 passed**, exit 0, including
  the updated local V2 session tests, authority, serving transport and MCP
  server tests.
- P01 durable reservation: the prior focused verification recorded **100 paired
  process trials**, with one successful reservation per race and cross-process
  replay denial. `P01 = CLOSED` for this candidate lineage.
- P03 MCP availability: resolved using the already present R215 test runtime;
  the MCP server selection passed **5 tests**, with no installation or download.
  `P03 = CLOSED`.
- CLI/MCP/bridge common startup composition, configuration digest propagation,
  incomplete-configuration refusal, authority isolation and deterministic
  shutdown are covered in the focused product-serving suite. MCP tool-level
  behavior was exercised model-free. Native Swift qualification remains held.
- Workspace verification passed at remediation candidate `96b5579` with one
  external reference-pack integrity check `SKIPPED / NOT_OBSERVED`; tracked-file
  secret scan had no matches. Commit signature verification passed.
- Swift `swift test --package-path apps/macos/VIPDesktop --filter
  BridgeEnvelopeTests` remains blocked by the baseline-reproduced host error
  `unknown argument '-target-arch-variant'` (Swift 6.3.3 / Xcode 27.2). No toolchain
  upgrade was attempted. Native desktop qualification is `HELD_ENVIRONMENTAL`.
- Initial independent review of immutable candidate `6b6803a` found one Medium
  issue: the child checked expiration only before a blocking `recv()`, so an
  idle child could retain its runtime past the deadline. Commit `96b5579` fixes
  this by polling the IPC connection for no longer than the remaining signed
  session budget and exits with `LOCAL_V2_SESSION_EXPIRED`. The new regression
  test proves the child sends the expiry error and closes the connection.
- R256 Owner editorial evaluation: all three candidate groups were marked
  relevant for “Bale barında egzersiz yapan dansçıyı bul.” Classification is
  `OWNER_UNBLINDED_EDITORIAL`; this is not blinded ground truth or independent
  retrieval-quality validation.

## T1 blocker: private fixed harness

The requested positive T1 proof must traverse genuine local V2 loader
construction, verified `TEST_ONLY` authority, authenticated admission, durable
reservation and repeated bounded session queries, while production continues to
refuse test-only authority.

The existing local V2 production loader calls
`require_production_local_v2_grant()` before the physical constructor. The
ordinary admission issuer independently rejects test-only source-rights or
output-evidence proofs in `issue_ordinary_v2_admission_capability()`.
Accordingly, the already available test-only trust fixtures cannot reach the
ordinary admission and loader path. Removing or bypassing either check would
make the test-only proof act as production authority and would invalidate the
required unconditional production refusal. The prior R240 test-only
fake-constructor helper exercises a different frozen loader path and does not
demonstrate local V2 session construction or ordinary admission.

No bypass, trust activation, synthetic admission authority, or test-only
production switch was added. T1 remains blocked pending a narrowly specified
Architect scope amendment defining a private fixed-harness path that can verify
test-only authority and authenticated synthetic admission without weakening the
production admission/loader gates. This is a concrete code-level boundary, not
an unresolved investigation.

## Review and remaining status

Independent read-only review confirmed the exact checkout for `6b6803a` and
reviewed session lifecycle, loader authority, admission, and CLI/MCP/bridge
composition. It identified the idle-expiry defect recorded above. Follow-up
review confirmed clean checkout at `96b55798c6c13a358272835c5b411bcab4c0583c`
/ tree `c6aa9176422e58ff0f5d54f6b35ba474acf59c29` and found **no material
correctness or security findings**. The review verified expiry is bounded by
both fixed session and signed context limits; it did not run tests or operational
actions. T1 remains held at the TEST_ONLY admission boundary pending a narrow
Architect scope amendment; do not weaken production refusal. This receipt is a
partial implementation checkpoint, not final campaign qualification.

Operational holds remain active: no model loading/inference, media processing,
trust activation, real admission, GUI activation, production activation,
canonical-main integration or Gate promotion occurred.
