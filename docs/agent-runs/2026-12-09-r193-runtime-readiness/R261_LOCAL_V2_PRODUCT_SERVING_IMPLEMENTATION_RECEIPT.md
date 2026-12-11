# R261 Local V2 Product Serving Implementation Receipt

**Disposition:** `PARTIAL_IMPLEMENTATION_PUBLISHED / T1_DECOMPOSED_MODEL_FREE_QUALIFICATION / INDEPENDENT_REVIEW_NO_MATERIAL_FINDINGS`

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Campaign:** `VIP07-R261-LOCAL-V2-PRODUCT-SERVING-IMPLEMENTATION`
**Execution branch:** `codex/vip07-r193-runtime-readiness-20261209`
**Initial implementation candidate:** `6b6803a60274c76f390924ce4ac82aa299ca6800`
**R1 remediation candidate:** `5cca459e56d2cb68e9593a5904bc81bc37de97dd`
**R1 candidate tree:** `641621f59e6a8c75a037c5da77021663bab3f4c8`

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

- Expanded W5 Python regression selection on R1 remediation candidate
  `5cca459e`:
  **279 passed, 0 skipped**, exit 0 across three invocations: the 12-file
  serving/admission/authority selection (243 passed), three transport-serving
  regressions (24 passed), and CLI acceptance (12 passed). This adds eleven
  R261 regression cases over the prior 267-pass baseline. Python was the
  pinned persistent V2 runtime; existing R215 test packages were added through
  `PYTHONPATH` for MCP SDK availability. No dependency install or download
  occurred.
- Reproduction environment: Python
  `/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000/bin/python`, with the existing R215 site-packages at
  `/Users/yusuf/VIP-Workspace/runtime/environments/vip07-r215-test-py313/lib/python3.13/site-packages` on `PYTHONPATH`. All three W5 invocations used `uv run --offline --no-project --python <pinned-python> --with-requirements requirements/gate0.lock python -m pytest -q -ra`; no network or package mutation was performed. The selected paths were:

  1. `tests/vip_fvs/unit/test_local_v2_session.py tests/vip_fvs/unit/test_local_v2_authority.py tests/vip_fvs/unit/test_eg2_candidate_identity.py tests/vip_fvs/unit/test_pilot_runtime.py tests/vip_fvs/unit/test_source_authority_contracts.py tests/vip_fvs/unit/test_bridge.py tests/vip_fvs/unit/test_video_serving.py tests/vip_fvs/integration/test_local_v2_product_serving.py tests/vip_fvs/integration/test_mcp_server.py experiments/persistent_local_index/tests/test_ordinary_v2_admission.py experiments/persistent_local_index/tests/test_video_persistence.py experiments/persistent_local_index/tests/test_cli_e2e.py` — 242 passed, exit 0.
  2. `tests/vip_fvs/integration/test_video_serving.py tests/vip_fvs/integration/test_bridge_discovery.py tests/vip_fvs/integration/test_video_reference_bridge.py` — 24 passed, exit 0.
  3. `tests/vip_fvs/integration/test_cli_acceptance.py` — 12 passed, exit 0.
- Direct R1 local-session suite: **17 passed**, exit 0, including P04–P08 and
  supervisor startup/IPC/cleanup cases. Decomposed model-free T1 evidence:
  **4 passed**, exit 0, for verifier-issued TEST_ONLY rejection, synthetic
  admission refusal, one shared direct-modality constructor, and repeated
  nonqualifying session queries.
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
- On the published R1 remediation candidate, `bash scripts/verify-workspace.sh`
  exited 1 in `canonical-main` mode: it reported `local branch is not main` and
  could not verify reference-pack source/map integrity because external
  reference sources are absent. All other checks passed, including the tracked-
  file high-confidence secret scan; development source authorization reported
  `DISABLED_BY_OWNER`. This branch-specific verifier result is recorded as a
  limitation, not as a code test pass. Signed commit verification passed.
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

## R261-R1 remediation and decomposed qualification

Architect R261-A16 held the original combined T1 predicate and authorized
decomposed model-free evidence without synthetic production admission authority.
The test-only grants remain nonqualifying; ordinary production admission still
rejects test-only source-rights and output proofs; no synthetic admission
capability is issued. The evidence is separated as follows:

- **Authority:** a verifier-issued TEST_ONLY proof is classified as test-only;
  both the production grant requirement and public construction reservation
  reject it.
- **Admission:** signed test proofs are independently verified, and the ordinary
  V2 regression confirms they cannot publish or read production admission. The
  session admission reader validates the complete eight-item result contract.
- **Physical loader:** the shared direct-modality V2 loader fixture reaches an
  injected physical constructor exactly once using local test files and fake
  Torch/model objects. It does not load model weights.
- **Session composition:** the spawned local V2 session owns one explicit
  nonqualifying fixture runtime and serves repeated bounded queries through the
  shared session/lifecycle code.
- **Production orchestration:** focused tests cover startup configuration,
  resource accounting, IPC failures, child cleanup/reaping, deadline checks and
  late-result refusal.

R1 corrected P04–P08 identified by Architect source inspection at `96b5579`:

- P04: accept concrete `Path` subclasses such as macOS `PosixPath` while
  retaining absolute-path and no-follow checks.
- P05: validate the eight-value authenticated admission return contract before
  extracting the snapshot/capability pair.
- P06: sample resources from `_ResourceContext.temp_root` during preconstruction
  and from the production reservation root after construction.
- P07: use one lock-owned cleanup routine, never reacquire the non-reentrant
  supervisor lock during search error/expiry handling; startup, send, poll, EOF,
  malformed-response, query-error and shutdown paths close/reap.
- P08: propagate the verified child wall-clock ceiling in the ready handshake;
  parent waits use the lesser of it and 60 seconds and reject responses observed
  after expiry.
- Independent R1 review found one additional medium cleanup defect: a failed
  terminal timeout reap could leave the supervisor marked open and its IPC
  connection attached. The regression reproduced that state; timeout now marks
  the supervisor closed before reaping, and `_terminate` closes IPC in a `finally`
  block even when the child cannot be reaped. The regression and all W5 suites
  pass after this correction.

The previous independent review disposition on `96b5579` was superseded by the
Architect's P04–P08 findings. Renewed independent review verified exact commit
`5cca459e56d2cb68e9593a5904bc81bc37de97dd` / tree
`641621f59e6a8c75a037c5da77021663bab3f4c8` and found **no material code
findings**. The reviewer did not run tests and noted that its two-file scope did
not directly inspect the synthetic admission-proof verifier. The executed W5
admission tests remain separately recorded above. The decomposed evidence does
not establish operational end-to-end qualification. Actual-pilot/model
execution and the original combined T1 predicate remain `HELD` until real
authority and admission prerequisites have separate authorization.

Operational holds remain active: no model loading/inference, media processing,
trust activation, real admission, GUI activation, production activation,
canonical-main integration or Gate promotion occurred.
