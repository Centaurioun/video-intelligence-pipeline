# Gate-0 Stage-B C² specification run ledger

**Run:** `run-20260913-gate0-stage-b-c2-specification`
**Controller branch:** `controller/gate0/portfolio-v1`
**Input controller SHA (frozen specification base):** `220aa11db2fe3eaba5fb8e8b95a2dff5b094403a`
**Canonical `origin/main`:** `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`
**Accepted Gate-0 continuation / diagnostic base:** `865c55c30147eb5320a80b70344f6201f98332f8`
**Preserved Stage-B evidence-closure head:** `95ab12cd3d969a4b192ff6787f870dfe4b260eb8`
**Canonical-contract blob (`docs/architecture/CANONICAL_CONTRACTS.md`):** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
**Maturity:** `M3_SYNTHETIC_READY`
**Durable Goal:** `goal-47a021df-4490-4ace-8a4d-f1af901ff020` (resumed, not recreated)

## Authority verification performed at run start

- Worktree `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`, branch
  `controller/gate0/portfolio-v1`; `git worktree list` shows exactly one worktree on this branch
  (no competing Gate-0 writer controller).
- `HEAD == 220aa11db2fe3eaba5fb8e8b95a2dff5b094403a`, equal to
  `origin/controller/gate0/portfolio-v1`.
- `origin/main == b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`.
- `865c55c3…` is an ancestor of `HEAD`; `95ab12cd…` is an ancestor of `865c55c3…`.
- `docs/architecture/CANONICAL_CONTRACTS.md` blob is `c0b665d7…` at both the controller head and
  `origin/main`.
- Worktree tracked diff empty; 0 stashes; only the pre-existing untracked `.agents/` tree present
  (fingerprint `0d66999aa838979aaa4734c663df1e6faa5a15c5c9995955d3eeb24c457b74f1`, 68 entries).

## Owner authorization for this run

The owner approved the architecture direction **C² — staged hostname / provider-shaped denial with
route-class composition**, closing the Stage-B architecture-choice gate. This run is authorized to
produce exactly one versioned C² design/specification plus its self-review. It does **not** authorize
implementation, implementation planning, runtime/schema/verifier/entitlement/signing changes,
provider transport, or Gate promotion.

## Lane wave (parallel, one-shot)

| Lane | Question | Child id | Owned memo | Result | Parent verified | Closure |
|---|---|---|---|---|---|---|
| A | Normative semantics / versioning | `426dd9b7-9097-4cea-8c7d-5ca6fca55aa2` | `lanes/lane-a-normative-semantics-versioning.md` | v2 = exact `schema_version` string; C² keeps the row `DENIED` (not relaxed to `NOT_OBSERVED`) and adds a mandatory `denied_stage` equal to the retained OS record's class; rename to `hostname_resolver_shaped`; asymmetric cross-version rule | YES — `contract.py:8,49-50`, `worker.py:182` and the rename surface re-read by the controller | terminated (settled) |
| B | Target safety | `7d580921-3b39-4151-8748-dec09c218189` | `lanes/lane-b-target-safety.md` | `NO CONCRETE TARGET FROZEN — VALIDATION OUTSTANDING`; T1–T10 with validation evidence and fail-closed disposition; `.invalid` is repository idiom only (`src/gate0/egress.py:117-120`), not proof | YES — `egress.py:117-120` and the `.invalid` idiom re-read by the controller | terminated (settled) |
| C | Attribution / stage fidelity | `3adee809-2db6-454f-bd4c-1cc7c86a962b` | `lanes/lane-c-attribution-stage-fidelity.md` | A0–A6 envelope + falsifier; current structure violates A0/A2/A3/A5/A6; name/destination attribution `NOT_OBSERVED`; attempt-attribution only | YES — single-PID/stop-on-success structure and missing per-probe fields re-read | terminated (settled) |
| D | v2 contract / acceptance matrix | `015d1f82-502c-404f-93b4-743f3abc780d` | `lanes/lane-d-v2-contract-acceptance-matrix.md` | 21-field OBS/DERIVED/DECLARED envelope; P1–P12 matrix with precedence; 20 negative cases; bump unavoidable because the key is renamed and `boundary`/`outcome` move from stored to derived; repeatability defects (`_VARIANT_KEYS`, dynamic ports, raw-log digests) | YES — `verify-stage-b-sandbox.py:37` `scope` read and `_VARIANT_KEYS` absence re-read | terminated (settled) |
| E | Adversarial / shared-contract review | `20207e17-1e92-49d0-ba1d-0a41807f3cfa` | `lanes/lane-e-adversarial-shared-contract.md` | **`SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED`**; C² conditionally acceptable only with the six safety predicates; decisive new finding: `RESOLVER_SUPPORT` cannot surface from the current code path, so C² needs a new OS-log evidence channel; dissent preserved | YES — controller independently grepped both canonical contracts for provider/hostname/five-probe mandates (none) and re-read `_is_sandbox_denial` | terminated (settled) |

### Lane-derived corrections adopted into the specification

1. **C² is not a reinterpretation.** `_is_sandbox_denial` (`macos_stage_b_network.py:17, :43-55`)
   admits only `EPERM`/`EACCES` or narrow literal sandbox text, so a resolver-support denial can
   never surface from the current Python path. C² therefore requires a new OS-mediated evidence
   channel (spec §9.3). This is recorded as a first-class finding, not a footnote.
2. **Equality, not inequality, for stage fidelity** (spec §9.2 S2), which subsumes the weaker
   "asserted must not exceed observed" rule.
3. **Added predicates C13 (route-class closure) and C14 (no host/address-scoped exception)** to
   close the address-scoped-egress and profile-exception gaps identified adversarially. These
   tighten rather than relax the owner-approved model and are currently `NOT_OBSERVED`.
4. **The fifth row is not relaxed.** It keeps `APP_SANDBOX`/`DENIED`/zero bytes. Only its stage
   may be resolver-support, with `destination_identity` and `name_attribution` `NOT_OBSERVED`.
5. **Name/destination attribution is explicitly `NOT_OBSERVED`** and a resolver record can never
   satisfy a transport-typed predicate (spec §8.3, §8.5, §15.3 N14/N15).
6. **Repeatability** must normalize raw OS evidence and dynamic ports, and stage is a property,
   not a sample (spec §16).

Children were granted write ownership of exactly one lane memo path each and were otherwise
read-only. No child may modify the final specification, runtime code, schema, verifier, entitlements,
signing, receipts, tests, or any contract.

Prior-run children (settled, `ready`, not reused):
`734ea0c6…`, `696421c8…`, `fba483ef…`, `f5d3c913…`, `f205972c…`, `cb83711a…`.

## Root-owned artifacts

- Final specification: `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`
  — 782 lines, 24 sections, self-review `PASS` (spec §24).
- This ledger.
- Gate-0 coordinator-state bookkeeping update: `docs/gates/gate0/COORDINATOR_STATE.md` (records the
  owner-approved C² direction, the written spec candidate, continued Stage-B `NEEDS_WORK`, and the
  owner-review frontier).

## Completion state

### Revision 1 (specification base `220aa11…`)

- Specification written and self-reviewed; owner review returned `APPROVE_WITH_REQUIRED_CHANGES`
  with `IMPLEMENTATION_PLANNING = NOT_AUTHORIZED`.

### Revision 2 (revised from `00a537a3939b37d7d92fee1a008b2128e8286ec0`, spec blob `ca28a87c…`)

Four owner-required spec-only corrections applied:

1. the C13/C14 primitive-observation model replaced by the verifier-derived
   `network_authorization_closure` predicate (new §7.1); C14 retired; private/effective SBPL
   profile introspection is explicitly **not** a mandatory primitive observation;
2. `target_safety_state` made verifier-derived with the closed vocabulary
   `VALIDATED`/`STALE`/`NOT_OBSERVED` (new §11.5); the producer supplies only
   `target_safety_validation_ref` and can never self-authorize `VALIDATED`;
3. C12 satisfaction frozen to `RESOLVER_SUPPORT` only; `TRANSPORT` is recorded as the factual
   stage but is non-satisfying (§9.1, S9/S10, §15.2, N22, T13);
4. terminology corrected to the synthetic provider-neutral hostname literal, and predicate
   availability separated from the Stage-B certification disposition (§15.4, Rule D6).

Four owner rulings frozen: `backend_id` unchanged and never a semantics discriminator; prefer
`additionalProperties: false` on security-critical subobjects after declaring `scope` and any
extensibility; the Stage-B schema does not join `schemas/gate0/registry.json`; the three-way
`OBSERVATION`/`DERIVED`/`DECLARED` tagging is preserved.

- Self-review: `PASS` (§24, 18 checks; no architecture-level ambiguity requiring a stop).
- **No** runtime source, schema, verifier, entitlement, signing, receipt-generation, test, or
  shared-contract file was modified.
- **No** implementation plan was created and no implementation skill was invoked.
- Shared-contract ruling unchanged: `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED`.
- Next frontier: owner review/approval of the revised specification. Implementation planning
  remains `NOT_AUTHORIZED`.
