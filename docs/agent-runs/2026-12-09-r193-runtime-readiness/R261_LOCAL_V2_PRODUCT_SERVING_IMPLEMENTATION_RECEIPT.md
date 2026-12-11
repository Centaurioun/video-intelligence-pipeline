# R261 Local V2 Product Serving Implementation Receipt

**Disposition:** `PARTIAL_IMPLEMENTATION_PUBLISHED / T1_TEST_ONLY_ADMISSION_BOUNDARY_BLOCKED`

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Campaign:** `VIP07-R261-LOCAL-V2-PRODUCT-SERVING-IMPLEMENTATION`
**Execution branch:** `codex/vip07-r193-runtime-readiness-20261209`
**Implementation candidate:** `6b6803a60274c76f390924ce4ac82aa299ca6800`
**Candidate tree:** `e9cc5db7698d6d0e324ab83503b4ef3b1643c751`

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

- Planned W5 Python regression selection on the exact implementation content:
  **267 passed, 0 skipped**, exit 0. Python was the pinned persistent V2 runtime;
  existing R215 test packages were added through `PYTHONPATH` for MCP SDK
  availability. No dependency install or download occurred.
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
- Workspace verification passed on the exact implementation commit with one
  external reference-pack integrity check `SKIPPED / NOT_OBSERVED`; tracked-file
  secret scan had no matches. Commit signature verification passed.
- Swift `swift test --package-path apps/macos/VIPDesktop --filter
  BridgeEnvelopeTests` remains blocked by the baseline-reproduced host error
  `unknown argument '-target-arch-variant'` (Swift 6.3.3 / Xcode 27.2). No toolchain
  upgrade was attempted. Native desktop qualification is `HELD_ENVIRONMENTAL`.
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

Independent read-only review of exact candidate `6b6803a60274c76f390924ce4ac82aa299ca6800`
was requested and is pending. This receipt records a partial implementation
checkpoint; it does not claim final campaign qualification. Once T1 receives an
authorized resolution, complete that harness, rerun the affected suites and
W5 selection, obtain review of the resulting immutable candidate and update the
review disposition in this receipt.

Operational holds remain active: no model loading/inference, media processing,
trust activation, real admission, GUI activation, production activation,
canonical-main integration or Gate promotion occurred.
