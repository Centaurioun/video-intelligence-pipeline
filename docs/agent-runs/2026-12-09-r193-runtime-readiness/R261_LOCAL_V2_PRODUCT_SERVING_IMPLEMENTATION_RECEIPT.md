# R261 Local V2 Product Serving Implementation Receipt

**Disposition:** `R2_LIFECYCLE_REMEDIATION_REVIEWED / MODEL_FREE_REGRESSION_VERIFIED / OPERATIONAL_QUALIFICATION_HELD`

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Campaign:** `VIP07-R261-LOCAL-V2-PRODUCT-SERVING-IMPLEMENTATION`
**Execution branch:** `codex/vip07-r193-runtime-readiness-20261209`
**Initial implementation candidate:** `6b6803a60274c76f390924ce4ac82aa299ca6800`
**R1 remediation candidate:** `5cca459e56d2cb68e9593a5904bc81bc37de97dd`
**R1 candidate tree:** `641621f59e6a8c75a037c5da77021663bab3f4c8`

**R2 candidate:** `ff0bbbb87ad79583aa082e82f3b4124e11163d36`
**R2 tree:** `cca7a89a423e423d5256193ba78bc0922d9e5741`
**R2 code diff:** `src/vip_fvs/local_v2_session.py` and
`tests/vip_fvs/unit/test_local_v2_session.py`.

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

## R261-R2 bounded lifecycle closure

R261-A17 accepted the decomposed model-free T1 evidence, retained the original
combined T1 as held, and authorized a narrowly bounded R2 lifecycle correction.
No historical finding outside P08-R1, P09, and P10 was reopened.

- **P08-R1 — signed deadline starts before construction:** the child computes the
  earliest validity deadline across the serving grant, serving trust status,
  source-rights proof/status, and output-evidence proof/status. It checks the
  wall-clock ceiling and earliest authority expiry before construction and
  immediately after the shared loader returns. A `constructing` handshake sends
  the signed wall-clock ceiling, elapsed time and remaining authority validity;
  the parent tightens its absolute monotonic deadline before awaiting `ready`.
  Non-finite or invalid deadline values fail closed.
- **P09 — concurrent request and shutdown behavior:** a concurrent search now
  fails immediately with `LOCAL_V2_SESSION_BUSY`. `close()` does not wait on the
  active search lock; it requests shutdown and performs bounded process/IPC
  termination. A late child result after shutdown is refused.
- **P10 — authority expiry through result publication:** after search and
  resource sampling, the child rechecks the earliest applicable signed proof or
  trust-status expiry. Expired authority produces
  `LOCAL_V2_AUTHORITY_EXPIRED_DURING_OPERATION` and no result response.

Four focused regressions establish each behavior: immediate busy refusal,
bounded shutdown/late-result refusal, parent deadline tightening before the
ready wait, and no result after any signed authority expires during work. The
expiry aggregation test also confirms the minimum across grant, proof and
status expiries. The tests use model-free doubles and do not load model weights.
Prior accepted R1 evidence remains **decomposed**, not one uninterrupted
authority-to-constructor run: (1) genuine verifier-issued TEST_ONLY proofs are
produced and rejected by production entrypoints; (2) synthetic snapshot
integrity and proof commitments are independently verified without issuing
operational admission capabilities; (3) the shared direct-modality loader
reaches one injected physical-constructor double through an isolated,
nonqualifying fixture; (4) shared session lifecycle/query code reuses one
fixture runtime across repeated bounded queries; and (5) production admission
continues to refuse TEST_ONLY trust. The production loader still requires a
production grant, while the session fixture separately instantiates its
nonqualifying constructor double. The combined operational authority-to-loader
path remains `HELD`; these model-free slices establish neither real admission
nor operational trust.

### Fresh W5 verification on the R2 source candidate

The complete planned 13-file W5 selection was rerun after the R2 changes with
the pinned persistent Python 3.13 runtime and existing R215 MCP test packages
on `PYTHONPATH`, using offline `uv` execution and the frozen `requirements/gate0.lock`:

- The exact R2 selection across `test_local_v2_authority.py`,
  `test_source_authority_contracts.py`, `test_local_v2_session.py`,
  `test_eg2_candidate_identity.py`, `test_representation_admission.py`,
  `test_trusted_discovery_context.py`, `test_video_serving.py`,
  `test_local_v2_product_serving.py`, `test_product_index_query.py`,
  `test_mcp_server.py`, `test_bridge.py`, `test_video_persistence.py`, and
  `test_ordinary_v2_admission.py`: **284 passed, 0 skipped**, exit 0.
- Supplemental bridge/transport selection (`integration/test_video_serving.py`,
  `integration/test_bridge_discovery.py`,
  `integration/test_video_reference_bridge.py`, and
  `integration/test_cli_acceptance.py`): **36 passed**, exit 0.
- The first supplemental invocation named a non-existent stale path and pytest
  exited 4 before collection; the paths were checked against `rg --files`, and
  the corrected current paths above then passed. This is a command-selection
  correction, not a product test failure.
- The R2 session unit suite was separately observed at **22 passed**, exit 0,
  before the complete W5 run. No model/media operation, dependency download,
  or environment mutation occurred.
- Both successful invocations used the same command form:
  `PYTHONPATH="$PWD/src:$PWD/experiments:$PWD/experiments/persistent_local_index/tests:$PWD/tests/vip_fvs/unit:/Users/yusuf/VIP-Workspace/runtime/environments/vip07-r215-test-py313/lib/python3.13/site-packages" uv run --offline --no-project --python /Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000/bin/python --with-requirements requirements/gate0.lock python -m pytest -q -ra <the exact file lists above>`. The first supplemental command attempt (exit 4 before collection) and corrected invocation are both retained in the controller's local command log; only the corrected 36-test result is part of the successful selection.

The earlier R1 W5 summary contained an arithmetic mismatch between its headline
and its detailed subgroup total. This R2 receipt records the fresh exact
selection counts independently rather than carrying that aggregate forward.
The prior 267-pass/zero-skip result remains the baseline; the R2 284-pass result
is reported as a distinct exact selection and is not a synthetic equivalence
claim. `P01 = CLOSED`, `P03 = CLOSED`, and the sanitized R256 Owner result remains
all three groups relevant under `OWNER_UNBLINDED_EDITORIAL` classification.

### Operational readiness reconciliation (read-only)

This matrix is repository and fixed-path metadata inspection only. No model,
media, protected source, credential, private rights record or trust secret was
opened; no runtime bootstrap or activation was performed.

| Prerequisite | Reconciled evidence | Disposition |
|---|---|---|
| Historical qualification vs current serving candidate | R223 remains an accepted historical synthetic qualification record. R233's pinned historical model/runtime/profile/artifact and most implementation digests remain evidence; current application must be rebound to the final serving commit/tree. `eg2_model_loader.py` now has serving-loader control flow added since the R233 digest, so that one current file digest intentionally differs from the historical implementation digest. This does not say the model artifact changed. | Historical result preserved; current application identity requires exact rebind before any operational grant. |
| Issuer/verifier/status artifacts and deployment | Repository verification primitives and test-only separation exist. Fixed deployment locations for trust config/status/helper/high-water material were absent (`NOT_PRESENT`) at inspection. No independently governed issuer, anchor provenance, current-status authority or custody evidence was established. | Engineering interfaces exist; operational trust activation remains held. No general PKI or synthetic trust infrastructure proposed. |
| Source rights and lineage | R246 records the Owner's limited Stage 1 rights attestation for eight prepared files, with third-party rights/consent/lineage not independently verified. R249/R250 later selected S07 and recorded Owner source-rights attestation and scoped source crosswalk. These are bounded attestations, not independent rights evidence for broader use. | Do not infer broader rights. Preserve source-specific scope and separate rights evidence from cryptographic issuer authority. |
| Ordinary V2 indexing and admission | The repository supports a model-free ordinary V2 flow from a rights-bound build through sealed index, authenticated output/rights evidence, admission commitment/receipt, authenticated snapshot/capability read, and local serving session. No ordinary V2 real index or admission was created or claimed in this campaign. | Technical path exists; real build/admission remains held pending exact source, rights, release and post-run evidence. |
| Minimum Stage 2 serving request | Narrow proposal: one selected source/corpus, one BUILD, one attempt/reservation/evidence namespace, one model load, at most four encoded inputs for the prepared 3-window × 8-frame workload, exact application/runtime/config identity, local-only handling, stop/expiry/revocation semantics and all six positive ceilings. Wall-clock, RSS, MPS-driver and temporary-storage ceilings remain unmeasured/unapproved; no synthetic ceilings are carried forward. | Decision-ready outline only. A new exact one-run release and operational trust proof are absent; no execution authorization follows from this receipt. |

Native Swift qualification remains held on the baseline-reproduced host failure
`unknown argument '-target-arch-variant'`; no toolchain or dependency install
was attempted. All operational holds remain in force.

## R2 review and publication

The R2 code commit is signed; `git verify-commit` reported a valid GitHub
identity signature. `bash scripts/verify-workspace.sh --feature-worktree
--expected-head ff0bbbb87ad79583aa082e82f3b4124e11163d36` passed; its only skipped
check was reference-pack source/map integrity (`SKIPPED / NOT_OBSERVED`, external
reference sources absent). The tracked-file high-confidence secret scan passed;
development source authorization remains `DISABLED_BY_OWNER`. A first verifier
invocation supplied an abbreviated SHA and failed the exact-40-character input
check; the rerun with the complete candidate SHA passed. The fresh remote push
was fast-forward and `git ls-remote` read back exactly
`ff0bbbb87ad79583aa082e82f3b4124e11163d36` on
`codex/vip07-r193-runtime-readiness-20261209`.

Independent reviewer (Codex `gpt-6-luna`, Medium) verified exact commit
`ff0bbbb87ad79583aa082e82f3b4124e11163d36`, tree
`cca7a89a423e423d5256193ba78bc0922d9e5741`, and parent
`3a9edae332251620ecde067b4421b4998f5135f6`, then reviewed the exact two-file
diff. Disposition: **no material code findings**. The reviewer confirmed the
P08-R1/P09/P10 behavior and noted a low-priority coverage gap: tests do not
currently drive malformed/non-finite `constructing` handshakes or every
individual proof/status expiry through the entire lifecycle. The corresponding
finite/type validation and minimum-expiry implementation are present; this
coverage gap is recorded for later work and did not justify expanding this
bounded remediation. The reviewer did not modify files or run tests. R2 test
evidence is separately recorded above.

The signed consolidated receipt commit/tree and its remote readback are the
publication identity for this receipt and will be reported to the Architect in
the direct handoff. This publication does not promote to canonical `main` or
Gate.
