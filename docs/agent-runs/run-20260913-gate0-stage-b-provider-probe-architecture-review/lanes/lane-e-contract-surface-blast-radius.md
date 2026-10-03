# Lane E — Contract surface / blast radius

**Child:** `f205972c-3ee5-4e0a-ba69-0c2321555bb2` (one-shot, separate context, read-only)
**Base:** `8afddd32702ccc2ac510e7c393872704651a5425`; also `origin/main@b7ded2e`, `865c55c3`, `95ab12cd`
**Parent verification:** controller re-checked that `schemas/gate0/registry.json` does **not**
contain the Stage-B schema, and that the Stage-B run ledger declares shared contract
`033ef0370e1367d8736007712ff2a3814f09c9a8`; the only importers are the Stage-B receipt module,
Stage-B scripts, and Stage-B tests. `INTEGRATED`.

## Key finding

The literal hostname requirement is **not** in the canonical shared contracts. `provider_shaped`,
`api.openai.com`, `_DENIAL_KEYS`, `network_pass`, `materialize_network_evidence`, and
`stage-b-app-sandbox` occur only in Stage-B code, the Stage-B schema, the Stage-B verifier,
Stage-B tests, Stage-B run docs, and `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md:117`.
`CANONICAL_CONTRACTS.md` and `GATE_0_EXPERIMENT_CONTRACT.md` never name them.
`schemas/gate0/registry.json` (13-artifact registry) does **not** include the Stage-B schema.

## 1. Option A (status quo) — all `NONE`

`macos_stage_b_network.py:113, 126, 134-152`; `macos_stage_b_contract.py:8, 10, 18, 29-40, 59-70`;
`macos_stage_b_receipt.py:19-23`; `macos_stage_b_worker.py:81-82, 92-97`;
`schemas/gate0/stage-b-app-sandbox-receipt.schema.json:3, 7, 19`;
`scripts/verify-stage-b-sandbox.py:21, 54-61`; all five Stage-B test files;
`docs/gate0/*-receipt.md`; the design spec. Residual: Stage B stays
`…_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`.

## 2. Option B (composite; provider row `NOT_OBSERVED`)

- `macos_stage_b_network.py` — MODIFY `:126` `network_pass` (four generic OS-denied + provider row
  only `attempted`/`connected=false`/`bytes=0`).
- `macos_stage_b_contract.py` — MODIFY `_DENIAL_KEYS :18` (split generic vs provider), `:61-64`
  loop, `STAGE_B_SCHEMA_VERSION :8`; ADD a composite-denial predicate.
- schema — MODIFY `:19` required-probe list and enum allowance (current enums admit only
  `APP_SANDBOX|MACOS_SANDBOX` and `DENIED|BLOCKED`, so a `NOT_OBSERVED` row cannot pass as-is),
  `:7` const, `:3` `$id`.
- `scripts/verify-stage-b-sandbox.py` — MODIFY `:21` `PROBES` + ADD composite branch `:54-61`.
- tests — MODIFY `test_macos_stage_b_network.py:41, 43, 53, 56-65, 74-81`;
  `test_macos_stage_b_contract.py:12, 27-36`; `test_macos_stage_b_receipt.py:8-9`;
  `test_macos_stage_b_worker.py:58`; `test_macos_stage_b_sandbox.py:18, 50-54`.
- docs — ADD a new `docs/gate0/` receipt; never edit the historical one.

## 3. Option C (provider-intent staged proof)

- `macos_stage_b_network.py` — ADD `stage`/`denial_stage` on `ProbeResult:22-30` and `to_dict():32-41`;
  ADD a resolver-support denial seam that returns an attributable `EPERM`/`EACCES` **without**
  resolving or connecting a provider hostname; MODIFY `_is_sandbox_denial`/`_error :44-60` to carry
  the stage (keep `errno=8` `NOT_OBSERVED`); MODIFY `network_pass :126` to require
  `os_denied AND stage ∈ {RESOLVER_SUPPORT, TRANSPORT}`; MODIFY `materialize_network_evidence :146-151`.
- `macos_stage_b_contract.py` — ADD stage values; MODIFY `_require_denial_probe :29-40`; version `:8`.
- schema — ADD `stage` with an enum, conditional-required for `provider_shaped`
  (top level has `additionalProperties: true :25`, so a purely additive field alone does not force a
  bump, but the acceptance predicate changes); MODIFY `$id`/const.
- `scripts/verify-stage-b-sandbox.py` — MODIFY `:54-61` (+ optionally `PROBES :21`).
- tests — MODIFY the five files; ADD resolver-support-denial and `errno=8 → NOT_OBSERVED` oracles.
- docs — ADD a new run receipt and a versioned design-spec note; `NONE` on the canonical contracts.

## 4. Shared vs Gate-0-local

- **SHARED** (separate owner approval; the Gate-0 controller may not change these unilaterally —
  `COORDINATOR_STATE.md:6, :22`): `docs/architecture/CANONICAL_CONTRACTS.md` (blob `c0b665d7…`,
  §5 `:115-147`, §6 `:149-155`); `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:138-162`;
  `AGENTS.md §17`; the user-approved
  `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md:117, :266` plus its
  approval doc; `docs/implementation-spec-v1.1.md §7 :240-244` plus the v1.1.1 erratum.
- **GATE-0-OWNED but contract-grade** (the Stage-B run ledger declares
  `033ef0370e1367d8736007712ff2a3814f09c9a8` as that run's "Shared contract"):
  `src/gate0/feasibility/macos_stage_b_contract.py`,
  `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`,
  `scripts/verify-stage-b-sandbox.py`. No cross-Gate consumer exists (absent from `registry.json`).
- **GATE-0-LOCAL**: `macos_stage_b_network.py`, `_worker.py`, `_receipt.py`,
  `scripts/run-stage-b-feasibility.sh`, `scripts/stage-b-signed-controller.py:164`, Stage-B tests,
  new receipts.
- **NONE everywhere**: `docs/plans/2026-09-12-gate0-implementation.md` (Linux/bwrap line),
  `scripts/gate0-run.sh`, `scripts/verify-gate0.py` (only `--unshare-net` plus a generic provider
  regex at `:88-92`, which Option C must not trip).

## 5. Zero-shared-contract-change option / smallest change per option

- **ZERO shared-contract change:** Option A trivially. Among remediations, **Option C** can be done
  with zero change to the cross-Gate shared contracts, because the design wording requires
  "observed OS-boundary evidence" for a provider-shaped attempt without fixing the syscall stage.
  **Option B requires a shared-contract amendment** — it deletes the observed-OS-denial requirement,
  contradicting design spec `:117` and spec v1.1 §7 `:240-244`. Both B and C still need the Gate-0
  receipt-contract amendment with owner approval; C also needs a versioned design-spec note (not a
  relaxation).
- **Smallest C:** add one attributable-stage field plus one resolver-support denial seam and require
  `os_denied AND stage ∈ {RESOLVER_SUPPORT, TRANSPORT}` for `provider_shaped`; extend
  `_require_denial_probe`; add `stage` to the schema; enforce in the verifier; update the five test
  files; ADD a new receipt.
- **Smallest B:** remove `provider_shaped` from the required/denial-checked sets at
  `network.py:126`, `contract.py:18, :61-64`, schema `:19`, verifier `:21`; require only
  `attempted`, `connected=false`, `bytes=0` for that row plus the four generic denials.

## 6. Schema / version / preservation

`STAGE_B_SCHEMA_VERSION = "stage-b-app-sandbox.v1"` (`contract.py:8`; schema `$id :3`, const `:7`).
Option B mandates a bump; Option C changes the acceptance predicate so a bump is
recommended/unavoidable. `CERTIFIED_STAGE_A_CANDIDATE_SHA = "8bbb1288…"` is unchanged by A/B/C; no
Stage-B `CERTIFIED_CANDIDATE_SHA` exists. A v1→v2 bump invalidates the retained
`worker.json`/`receipt.json` under the runtime root cited at
`docs/gate0/macos-stage-b-evidence-closure-receipt.md:10` (historical, not repairable).
Preservation refs that must not be rewritten: `implementation/macos-stage-b-evidence-closure-20260913@95ab12c`,
`implementation/macos-stage-b-app-sandbox-feasibility-20260913@a8e012a`,
`implementation/macos-stage-b-signed-continuation-20260913@5920844`,
`diagnostic/stage-b-provider-probe-observability-20260913@865c55c3`,
`archive/linux-bwrap-pre-macos-pivot-20260913@e29af83`,
`archive/macos-native-pivot-base-20260913@755f5b2`. New evidence = ADD new files.

## 7. Five-probe expectation encoders (exhaustive from grep)

Code/schema/verifier: `network.py:108-114, 124-131, 134-152`; `contract.py:18, 61-64`;
`worker.py:81-82, 92-97`; `receipt.py:19-23, 54, 87`; schema `:19`; `verify-stage-b-sandbox.py:21, 54-61`;
`stage-b-signed-controller.py:164`.
Tests: `test_macos_stage_b_network.py:41, 43, 53, 56-65, 74-81`; `test_macos_stage_b_contract.py:12, 20-36`;
`test_macos_stage_b_receipt.py:8-9, 32-35`; `test_macos_stage_b_worker.py:58`;
`test_macos_stage_b_sandbox.py:18, 50-54`. No checked-in fixture files — the "fixtures" are in-test
dicts plus a `FakeSocket`.

## 8. NOT_OBSERVED

Any checked-in Stage-B receipt/`worker.json` (they live under
`/Users/yusuf/.codex/runtime-roots/…`, outside the tree); full text of the Stage-A plan and python314
amendment (not probe-owning); no `PRESERVATION.md`/manifest exists (preservation is the ref set plus
design-spec prose); **no literal resolver-support probe implementation exists anywhere**
(`resolver|gaierror|getaddrinfo|mDNSResponder` over src/scripts/tests/schemas = zero matches), so
Option C's earliest-stage seam is an ADD; possible hidden fixture outside git. Confidence HIGH on the
change surface and the shared-vs-local split; MEDIUM on whether Option C truly needs zero cross-Gate
shared-contract *text* change, since that is an ownership decision rather than a code fact.
