# Lane B — Evidence semantics

**Child:** `696421c8-09f0-4838-8a70-02c882dd5a69` (one-shot, separate context, read-only)
**Base:** `8afddd32702ccc2ac510e7c393872704651a5425`; also read `origin/main@b7ded2e`
**Parent verification:** canonical-contract blob hash recomputed by the controller at HEAD and
origin/main (`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, identical). `INTEGRATED`.

## 1. Canonical classes and NOT_OBSERVED status

`docs/architecture/CANONICAL_CONTRACTS.md:58-69` (blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`):

- `MEASURED` (`:60`) "Deterministic measurement/calculation against named bytes/stream with
  derivation."; `MATCHED`; `VISUALLY_OBSERVED`; `AUDIO_OBSERVED`;
  `EDITORIAL_INFERENCE` (`:64`) "Preference, recommendation, rubric score, or interpretation
  linked to inputs" → "does not grant … Factual, technical, policy, or export permission."
- `NOT_OBSERVED` (`:66-69`): "describes missing availability, not a class. A null field has no
  assertion class. A review decision may accept an assertion for a named use but does not
  promote its class." It is also an `assertion_status` enum value (`:77`).
- Confirmed at `docs/implementation-spec-v1.1.md:59` ("NOT_OBSERVED is a status/availability
  value, never an evidence class") and `:302` ("never null-as-zero").

## 2. Must be measured / must remain NOT_OBSERVED

- Measured per probe: `attempted`, `os_denied`, `errno`, `connected`, `attempted_bytes`,
  `transmitted_bytes` (`macos_stage_b_network.py:22-41`); derived `boundary`/`outcome`
  (`:34-40, :146-151`); entitlement state (`macos_stage_b_contract.py:56-58`); environment
  state (`network.py:91-94, :105-107`); per-probe `DENIED`/`BLOCKED` + zero bytes
  (`contract.py:33-40`).
- Remains `NOT_OBSERVED`: the provider-shaped transport denial — `boundary`/`outcome`
  `NOT_OBSERVED`, `errno=8` (diagnostic `:30-31`; post-provider-probe reconciliation
  `:30-35, :43-45`). It means no positive boundary evidence and no asserted class — neither
  "safe" nor "unsafe". `errno=8` must not be relabeled (reconciliation `:34`;
  `tests/gate0/unit/test_macos_stage_b_network.py:78-79`).

## 3. Can MATCHED / EDITORIAL_INFERENCE substitute? No.

`EDITORIAL_INFERENCE` "does not grant … Factual, technical, policy, or export permission"
(`:64`); no cross-class promotion exists (`:66-69`);
`GATE_0_EXPERIMENT_CONTRACT.md:138-140` makes unauthorized egress `INVALID_PROTOCOL` and
prevents promotion. `MATCHED`/`EDITORIAL_INFERENCE` cannot carry a security property.

## 4. PASS semantics: deterministic verifier/status decision

Binding gate = `validate_stage_b_receipt` (`contract.py:43-71`) via `macos_stage_b_receipt.py:91`
and `scripts/verify-stage-b-sandbox.py:93-95`; failure is raised by nested
`_require_denial_probe` (`contract.py:29-40`, called `:61-64`). `network_pass`
(`network.py:124-131`) only selects worker `status` (`macos_stage_b_worker.py:181-182`);
`materialize_network_evidence` decides nothing. `PASS` "exists only after validity and named
metric rule" (`CANONICAL_CONTRACTS.md:79`) — a decision, not a class. Neither the five-probe
rule nor a hostname-specific denial appears in canonical text; both are implementation-level
(`contract.py:18`; `network.py:126`).

## 5. Ruling: `ACCEPT_WITH_MODIFICATION`

Accepted as written: attributability-gated denial (`network.py:44-55, :146-147`);
connected/byte counts MEASURED (`:63-88`); entitlement/environment state MEASURED
(`contract.py:56-58`; `network.py:91-94`); provider-specific unobserved transport denial stays
`NOT_OBSERVED` (`:150-151, :40`); overall PASS = deterministic decision over measured predicates
(`contract.py:43-71`; `CANONICAL_CONTRACTS.md:79`).

Required modifications:

- (a) The five classes are assertion-level and the receipt has no `evidence_class` field, so
  probe fields are **primitive observations / verifier predicates**, not "MEASURED assertions"
  in the assertion-envelope sense.
- (b) `_is_sandbox_denial` (`network.py:54-55`) also accepts wrapper text
  "sandbox violation"/"sandbox deny" — weaker than errno `EPERM`/`EACCES`. It must be recorded
  as a separately weaker attribution, never silently equivalent.
- (c) "generic companion probe outcomes: MEASURED" is true for remote/loopback/DNS/proxy but
  **false** for the provider-shaped row, where only zero-bytes/hostname/port/errno are
  transport-stage measurements; the transport outcome stays `NOT_OBSERVED`.

## 6. What the contract must say / must not permit

Must say: the provider-intent row records the measured zero application bytes, the fixed
hostname/port intent, the failing stage (name resolution) and `errno=8`, with boundary/outcome
explicitly `NOT_OBSERVED` and the composite basis named.

Must not permit: promoting `NOT_OBSERVED` to `DENIED`/`APP_SANDBOX` (`:66-69`); reading a
missing field as zero transmitted bytes (`contract.py:31-34`); substituting
`MATCHED`/`EDITORIAL_INFERENCE` (`:64`); counting the provider row's non-denial errno as the
provider check.

## 7. Contradictions / NOT_OBSERVED

- (a) `CANONICAL_CONTRACTS.md` contains no Stage-B binding; the shared-contract **blob binding**
  is recorded in `docs/gates/gate0/COORDINATOR_STATE.md:22`, not inside that file (controller
  correction of the lane's wording; the hash itself is correct and identical at both SHAs).
- (b) `8afddd3` is not an ancestor of `origin/main` (controller-confirmed; merge-base `805e1e5`).
- (c) `network_pass` is not part of the receipt schema `validate_stage_b_receipt` enforces; the
  probe key set is duplicated (`contract.py:18` vs `network.py:126`).
- (d) `attempted_bytes` is nonzero only for `dns_udp` (`network.py:83, 86`): TCP rows report 0,
  folding absence-of-attempt into a zero count.
- (e) A passing (no-violation) environment state is never recorded in the receipt.
- (f) Worker schema `stage-b-worker.v1` vs top-level `stage-b-app-sandbox.v1`.

`NOT_OBSERVED`: provider_shaped boundary/outcome; provider-specific transport denial;
OS-log-to-hostname attribution.
