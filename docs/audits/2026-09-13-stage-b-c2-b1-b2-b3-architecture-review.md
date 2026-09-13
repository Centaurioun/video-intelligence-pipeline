# Stage-B C² B1/B2/B3 Architecture Review

**Date:** 2026-09-13
**Status:** `ARCHITECTURE / DESIGN REVIEW — DESIGN-ONLY; NOT IMPLEMENTATION AUTHORITY; AWAITING OWNER APPROVAL`
**Gate:** Gate 0 — Diagnostic Retrieval
**Controller branch:** `controller/gate0/portfolio-v1`
**Frozen source SHA (whole review):** `bf71a677486c80a4332c1a0d86d399e6efa6fc8b`
**Canonical `origin/main` at authoring:** `d7ad5a66dec14524de330384fba981b90d62e069`
**Governed specification:** `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` — revision 4, blob `0cafa7428378589f332334af06a74ff076d6a7b2`
**Shared-contract blob:** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
**Phase-A certified source:** `b3a177be68bfc328f2fa2ce77e95d860715f2775`
**Task-9 implementation candidate:** `2b9be1cffb33a23b2b4987f0af4195f04bd9700e`

**Scope of this document.** This is a review and design only. No implementation, no live probe,
no model download, no dependency install, and no entitlement or signing widening is authorized
by it or was performed under it. The runtime source was not modified.

---

## 0. Method

The three blockers were investigated root-cause-first, independently of any proposed repair.
Each was reproduced from the frozen source; the reproductions are recorded verbatim below.
Three independent read-only analysis lanes (worker-integrity placement, asserted-stage
semantics, Stage-A decoupling) ran against the same frozen SHA and their findings are
integrated here with the controller's own reproduction. Nothing was patched.

---

## 1. B1 — the authoritative verifier does not bind embedded worker integrity

### 1.1 Reproduction (falsifier)

Using the repository's own fixtures and the real v2 verdict engine:

| Case | Receipt state | Verdict |
|---|---|---|
| Baseline | everything satisfying | `PASS` |
| **B1a** | embedded `worker_receipt.status = "NEEDS_WORK"` | **`PASS`** (false PASS) |
| **B1b** | embedded `immutable_identity_before != immutable_identity_after` | **`PASS`** (false PASS) |
| B1c | outer top-level `status = "NEEDS_WORK"` | `PASS` |

Both B1a and B1b remain **schema-valid**: `validate_stage_b_v2_receipt` accepts them. The engine
reads `worker_receipt["status"]` **zero** times. The default embedded worker subreceipt in the
central fixture carries only `schema_version`.

### 1.2 Root cause

The producer-side guard already exists — `require_admissible_worker_receipt` in
`scripts/stage-b-signed-controller.py` (called at the top of `build_v2_receipt` and in
`run_attempt`) refuses a non-`SUCCEEDED` status and a drifted immutable identity. It is a
**producer** obligation only. The authoritative certification surface — the verifier — was never
given the corresponding obligation, so any receipt that does not come from that producer (a
hand-built or tampered receipt) bypasses the check entirely.

This is an **implementation / interface parity gap**, not an architecture failure. The v2 model
can already express the correct fix; no new evidence class, no precedence change, and no new
schema version is needed.

### 1.3 Recommended placement: fold into the existing structural stages (option B)

Worker integrity is a **structural envelope-integrity** property, not a scientific predicate.
It belongs in the two structural stages that §15.1 already enumerates, and **not** in C13, not in
A5, and not as a new enumerated predicate:

| What | Where | Spec basis |
|---|---|---|
| worker **namespace**: `worker_receipt.schema_version == "stage-b-worker.v2"` | §15.1 position 1 (version/schema validity) | §5.3 — a v2 receipt embedding a v1 subreceipt is invalid |
| worker **admissibility**: `status == "SUCCEEDED"` and `immutable_identity_before == immutable_identity_after` | §15.1 position 2 (required-field presence) | §14 three-way tagging; §6 Rules D1/D5 (a producer composite may act only as a fail-closed veto) |

Rationale for rejecting the alternatives:

- **New predicate (option A)** is not wrong but inserts an unenumerated stage into the *fixed*
  precedence of §15.1, which is a specification amendment requiring its own owner ruling. The
  defect is a parity gap, so the smaller and truer claim is a fold-in. Option A becomes
  acceptable only if the owner separately amends §15.1 to enumerate the predicate.
- **Into C13** is worse and is already forbidden: §7.2 states that C13 must not consume anything
  outside its own authority basis and that doing so "would mask the specific C12 diagnostic …
  into a generic closure failure". A non-`SUCCEEDED` worker would surface as a false
  network-authorization verdict (`C13_FAILED`).
- **Into A5** is worse: A5 is scoped to the attribution linkage chain, lives inside C12 (the
  *last* scientific predicate), and its worker binding is **vacuous** for controller-assembled
  receipts (§1.6 item 5), so it cannot carry this load.

Diagnostics are preserved without a new predicate by returning a **distinct failure code** under
the existing `required_fields` predicate — a pattern the engine already uses (`_predicate_c13`
returns security-specific codes under `failing_predicate == "C13"`).

### 1.4 Evidence-class ruling

- `worker_receipt.status` → **DECLARED**. It is authored by `run_worker` as a *composite* over
  measured digests and network closure; §6 Rule D1 bars a composite from being stored as an
  OBSERVATION, and it is not verifier-DERIVED. It may therefore be consumed **only as a
  fail-closed veto** (a necessary condition), never as positive security truth (Rule D5).
- `immutable_identity_before` / `_after` → each map is **OBSERVATION** (measured digests); their
  **equality is DERIVED**, and the verifier can re-derive that equality itself.
- Consuming these fields introduces **no** forbidden producer-authored DERIVED field:
  `V2_FORBIDDEN_DERIVED_FIELDS` is enforced at the receipt top level and inside probe rows, and
  `worker_receipt` is neither. The fields must **never** be hoisted to the top level or into a
  probe row.
- Supporting asymmetry that *is* the defect: `_v2_projection` already carries
  `worker_receipt.status` and the identity maps through the repeatability comparison, yet they are
  never certified.

### 1.5 Outer `status` is vestigial

The outer top-level `status` is hardcoded `"SUCCEEDED"` by both assemblers, membership-checked
only, and absent from §14's field table (which assigns the disposition to the DERIVED `verdict`).
The assembler must **not** be made to copy the worker status into it — that would recreate the
producer-composite defect one level up. The binding must be verifier-side, reading only the
nested `worker_receipt`; because that subobject is a leaf and the check reads no field of the
receipt being certified, no circularity is possible.

### 1.6 Additional integrity holes found in the same class (new, material)

These are **not** required to close B1, but they are the same defect and the owner should see them:

1. **C4 is entirely unverified in v2.** `child_inheritance` is a required §7 predicate, but the v2
   engine never reads it, and the contract checks only that it is a Mapping. The v1 verifier *did*
   enforce it. The assembler checks `observed`; the verifier checks nothing.
2. **`filesystem`, `lifecycle` and the `prohibited_actions` closure were dropped in v2.** v1's
   `_verify_security_evidence` enforced the filesystem deny boundary/outcome, lifecycle
   (`no_orphaned_children`, `exit_status`, `termination_reason`, `post_cleanup_alive`) and all
   eight prohibited actions. The v2 path never calls that function and reads none of the three.
3. **`worker.ffprobe` and `worker.stage_a` are never read**, and `ffprobe` is not even copied into
   the outer envelope.
4. **`worker.run_id` is never bound to the outer `run_id`** — a worker subreceipt from a different
   run can be embedded undetected.
5. **A5's worker binding is vacuous for controller-assembled receipts**: the assembler populates
   `network` and `worker_receipt.network` from the same object, so `_worker_subreceipt_binds`
   compares a row with itself. It only bites on hand-authored receipts.
6. **A5 binds only the hostname row**; the four generic worker probe rows are never cross-checked.
7. **Identity-map presence is required nowhere** — a worker subreceipt omitting them still
   assembles and validates.
8. Same class, noted for completeness: C5/C6/C7 is satisfied by the producer-set string
   `environment_sanitation_state`, a Rule-D5-shaped producer declaration rather than a verifier
   derivation.

---

## 2. B2 — `denied_stage` ownership and semantics

### 2.1 Reproduction (data-flow contradiction)

Production-shaped row (`denied_stage` = the worker's constant) against a real resolver-support
capture:

| row `denied_stage` (what the worker writes) | `observed_stage` (verifier-DERIVED) | `stage_fidelity` | `c12_pass_eligible` | failure code |
|---|---|---|---|---|
| `NOT_OBSERVED` | `RESOLVER_SUPPORT` | **VIOLATION** | `False` | `STAGE_FIDELITY_VIOLATION` |
| `RESOLVER_SUPPORT` | `RESOLVER_SUPPORT` | OK | `True` | — |
| `TRANSPORT` | `RESOLVER_SUPPORT` | **VIOLATION** | `False` | `STAGE_FIDELITY_VIOLATION` |

The worker hardcodes `"denied_stage": "NOT_OBSERVED"` at `macos_stage_b_worker.py:466` and
`:514`, while every neighbouring field is a genuine observation (real child PID, child-marker
attribution window, `os_evidence_ref`). S2 requires the **declared** `denied_stage` to equal the
**verifier-derived** `observed_stage`, and only `RESOLVER_SUPPORT` satisfies C12. Therefore
**C12 is unreachable from any production worker receipt.**

### 2.2 Decisive new evidence

1. **The worker physically cannot measure the stage.** The OS-evidence instrument is
   **HOST-SIDE ONLY** and is explicitly forbidden from being imported by the worker or the
   network module; §9.3 confirms the Python-observable path can only ever yield a resolver
   failure (`errno 8`), never `RESOLVER_SUPPORT`. A worker-authored *statement of what happened*
   is therefore impossible. The only honest reading is a **DECLARED expectation**.
2. **The v2 envelope already implements that reading structurally.** `denied_stage` is in the
   producer-authored hostname-row field set while `observed_stage` is in the
   forbidden-derived set; the schema carries the same split and enum.
3. **Every v2 fixture already uses `denied_stage = "RESOLVER_SUPPORT"`** in PASS-shaped rows —
   the central factory, the shipped `v2_pass_candidate.json`, and the integration fixture.
4. **§16 already treats it as a stored, config-like constant:** it is inside the
   `SPEC16_MUST_BE_IDENTICAL` set while `observed_stage` is explicitly excluded as recomputed.
5. **§11.5 supplies the exact precedent:** `target_safety_validation_ref` is a DECLARED pointer
   while `target_safety_state` is DERIVED by the verifier. B2 is the same split applied to stage.
6. **A tagging defect:** the verifier's DERIVED envelope also carries a `denied_stage` key that is
   a pure echo of the DECLARED row field, inviting consumers to read a declaration as a
   derivation.

### 2.3 The specification is genuinely ambiguous

The **intent/DECLARED** reading is supported by §14 (`denied_stage | DECLARED`), §6's definition of
DECLARED as "a static or configuration constant asserted by the producer and not measured at run
time", S2's own word "asserted", and §24.1. The **outcome** reading is supported by §5.2, §8.2
("the stage actually reached"), S7 ("yields"), and §10.6 (which groups `denied_stage` with the
DERIVED `boundary`/`outcome`). The ambiguity is real and must be resolved by the owner.

The tiebreaker is that S2 is only non-tautological if `denied_stage` is an independent
pre-attempt assertion; §16 requires it stored-and-identical while `observed_stage` is recomputed;
and the worker cannot measure it at all. Only one coherent reading survives.

### 2.4 Recommended semantics (Approach A/D)

> `denied_stage` is a **DECLARED, pre-attempt, arm-sourced expectation** of the single operation
> class at which this authorization envelope requires the OS/App-Sandbox to deny the
> hostname/resolver-shaped attempt (`RESOLVER_SUPPORT`); it originates in the execution
> configuration **before** the attempt, is carried verbatim into the receipt row by the producer,
> is **never** derived from or authored after the OS-evidence capture, and `observed_stage`
> remains the sole DERIVED statement of what actually happened, from which S2 requires equality.

Ownership: the DECLARED value is produced by the sandboxed producer from **pre-attempt**
configuration, mirroring the existing `hostname_literal` and `target_safety_validation_ref`
precedents; the DERIVED value is produced by the verifier alone, from the retained host-side OS
record. **The host/controller must never author it.**

Rejected: **Approach B (host-side post-capture declaration)** would have the component that holds
the capture re-run the same classifier the verifier re-runs, making S2 tautological and deleting
its discriminating power; it converts a DERIVED observation into a purported DECLARED input —
precisely the class of defect the v2 design exists to remove — and it contradicts the §16
stored-identical oracle. **Approach C (rename to `asserted_stage`)** is honest but is legibility,
not semantics; because the exact `schema_version` string is the sole discriminator, a rename
requires a **new v3 schema** and a full rename sweep. Defer it as a reconsideration trigger.

### 2.5 Classification

A **specification clarification plus a bounded producer conformance fix** — the same class as the
owner-authorized §7.1 item-6 clarification, and, like it, documentation-only with respect to the
v2 envelope semantics. **Not a new v2 minor** (there is no minor; a semantic change means v3).
**Not v3**, because the deployed envelope already means Approach A everywhere that matters; only
the production worker and two specification sentences are non-conformant. The clarification must
also state the producer-side fail-closed default and remove `denied_stage` from the §10.6 DERIVED
grouping. Unlike the §7.1 clarification, this one **additionally authorizes a producer-side code
change**, which the owner must grant explicitly.

---

## 3. B3 — decoupling network evidence from the Stage-A ML smoke

### 3.1 Reproduction (dependency chain)

signed app → `ChildLauncher` spawns the worker → worker runs the generic probes and the dedicated
hostname probe → worker **unconditionally** calls `run_stage_a(...)` → only then persists
`worker.json`. Because Stage A needs model weights, the ML stack, synthetic media and
sandbox-readable ffmpeg/ffprobe — none of which exist, and acquiring which is outside the
authorization — **no worker receipt can materialize**, so the live Stage-B evidence experiment
cannot run at all.

### 3.2 The experiment does not require Stage A

| # | Component | Needed in the same invocation? | Basis |
|---|---|---|---|
| 1 | Immutable/signed runner identity | **YES** | C1; §7.1 items 1–4 |
| 2 | Stage-A certified historical capability | **NO as execution**; yes as historical provenance / immutable dependency identity | no predicate references it; the only Stage-A equality check is the frozen candidate SHA |
| 3 | Stage-B runtime network-denial observations | **YES — this is the experiment** | §7 C8–C13, §9, §10 |
| 4 | ML model inference | **NO** | the verdict never reads `model` or `runtime_identity` |
| 5 | Synthetic media access | **NO** | only a non-decisive filesystem probe read; the verdict never reads `filesystem` |
| 6 | ffmpeg / ffprobe | **NO** | a hard *implementation* dependency only; the verdict never reads them |

The verdict engine reads only entitlements, network probes, bundle, signing,
`environment_sanitation_state`, repeatability, and the embedded worker hostname row. `stage_a` is
consumed **only** by the assembler, purely to lift three envelope objects the verdict ignores.
Spec §7 (C1–C15) and §14 contain no model-inference, media, or ffprobe predicate. `stage_a` is
**not** required to be a current-run observation by the schema, the validator, or the verdict.

### 3.3 Recommended: a dedicated Stage-B network-evidence mode, Python-only (Approach A′)

Add an explicit, non-default execution mode that performs the Stage-B
security/environment/network probes and emits the v2 worker receipt **without** running the
Stage-A ML smoke. The mode remains bound to the same signed App-Sandbox identity and immutable
runner/config identity, keeps Stage-A as provenance only, and requires **no** entitlement
widening.

Deliberate refinement over the obvious form: realize the mode **without adding a `RunnerConfig`
key**. The runner config is a closed schema validated by exact-set equality, so a new key would
force a Swift change, a rebuild and a **re-sign**, churning `executableDigest`/`app_digest`
(breaking §16 repeat baselines) and breaking the frozen `macos/` surface — none of which is
authorized. Python sources are not inside the sealed bundle, so a Python-side mode switch does
not touch the signature.

Rejected: **Approach B (a separate minimal signed executable)** adds a second target, plist,
codesign path and designated requirement for no continuity gain (Stage A is Python, not the Swift
binary) and churns the app digest. **Approach C (provision the full Stage-A prerequisites)** is
the most expensive option, requires three separately unauthorized actions, and is **insufficient**
— it still fails on B2.

### 3.4 Provenance rule (no fabricated Stage-A observation)

Four layers, never conflated:

- **L1 historical Stage-A provenance** — the frozen certified candidate SHA and an explicit
  `provenance_class = HISTORICAL_CERTIFIED_CANDIDATE` with `current_run_observation = false`. It
  is an **immutable dependency identity**, not current-run evidence.
- **L2 Stage-B runner/build identity** — signing identity, designated requirement, signature
  status, bundle app-sandbox fact, runner attestation digests, repeatability digests, run-config
  digest.
- **L3 current Stage-B execution** — `run_id`, lifecycle/child PID, `child_inheritance`,
  immutable identity before/after, worker status, hostname row `probe_execution_id` /
  `process_identity` / attribution window boot id.
- **L4 current network evidence** — the probe primitives plus the retained OS capture and its
  digests; all DERIVED fields computed by the verifier.

The Stage-A block carries `execution_state ∈ {PERFORMED, NOT_PERFORMED}` with a
`current_run_observation` boolean. `NOT_PERFORMED` **forbids** status/image/text/PTS-oracle/
processor/preprocessing fields; the assembler must hard-error on an attempt to supply them
(`STAGE_A_FABRICATED_OBSERVATION`). `PERFORMED` requires run-id binding and a receipt digest.
Anti-fabrication is structural: because the verdict never reads `stage_a`, no producer claim about
Stage A can move the verdict; the discriminator protects the human and audit reader.

### 3.5 Honest residual cost of Approach A′

The closed runner-config schema still requires the five path keys to **exist** inside the sandbox.
Content is not needed, but the paths must be re-pointed at empty placeholders inside
already-entitled roots, and because that changes `run_config_digest` the committed offline
target-safety artifact must be **regenerated** (offline, non-privileged) before any live attempt.
Approach A′ removes the *content* prerequisites, not path existence. Also: the worker's
`probe_ffprobe` allow-branch is currently unguarded and would crash even after `run_stage_a` is
skipped, so it must be guarded in the same change.

### 3.6 Classification

An **implementation / interface defect**. The C² security property is unaffected; the spec can
already express the correct design.

---

## 4. Architecture packages

All three packages solve B1, B2 and B3 together. B1 is common to all three.

### PACKAGE 1 — RECOMMENDED

**Verifier worker-integrity fold-in · declared pre-attempt stage semantics · Python-only Stage-B
network-evidence mode · durable run-config snapshot.**

| Axis | Assessment |
|---|---|
| Security properties | Closes the B1 false-PASS route at the authoritative surface; preserves the fixed precedence; no entitlement or signing change; no new attack surface. |
| Evidence properties | Keeps `observed_stage` the sole DERIVED statement; makes the asserted stage an honest DECLARED pre-attempt expectation; no fabricated Stage-A observation (structural, not merely documentary). |
| Files / interfaces | `macos_stage_b_verdict.py` (fold-in + codes), `macos_stage_b_contract.py` (mirror in the validator), `macos_stage_b_worker.py` (pre-attempt stage value; mode skip; ffprobe guard), `macos_stage_b_receipt.py` (provenance discriminator), the Gate-0 spec (revision 5), fixtures/oracles listed in §5, and a tracked run-config snapshot. No `macos/` change. |
| Schema / spec impact | Spec **revision 5**, documentation-only w.r.t. envelope semantics. **No schema-version change.** |
| Compatibility cost | Low. Fixtures must gain a full `SUCCEEDED` worker with identity maps (one central factory line repairs most uses). |
| Implementation complexity | Moderate; all Python. |
| Authorization required | Owner approval of the design + explicit grant for the producer-side `src/gate0/**` change (B2). |
| Accept? | **Yes — recommended.** |

### PACKAGE 2

**Verifier fold-in · stage rename to `asserted_stage` as a new v3 schema · separate signed Stage-B
executable.**

Rejected: buys legibility and a second executable at the cost of a **new v3 schema version**, a
full rename sweep across schema, `$id`, contract, verifier, controller, fixtures and every oracle,
plus a second target/plist/codesign path with its own designated requirement and app-digest churn
— for no security or evidence gain over Package 1. Correct but disproportionate.

### PACKAGE 3

**Verifier fold-in · minimal stage fix · provision full Stage-A ML/media/runtime prerequisites.**

Rejected: the most expensive option — a model download, a dependency install and an entitlement
or signing widening, each separately unauthorized — and it is **insufficient**: without the B2 fix
the live run still derives `STAGE_FIDELITY_VIOLATION`. It pays the highest authorization cost for
a structurally guaranteed `NEEDS_WORK`.

---

## 5. Migration and blast radius (recommended package)

- **Spec:** §9.2 S7 (producer-side fail-closed default), §10.6 (remove `denied_stage` from the
  DERIVED grouping), §14 (row note + ownership clause), §24.1 — as revision 5, preserving the
  revision-4 record.
- **Worker:** `:466` stays `NOT_OBSERVED` (fail-closed placeholder); `:514` writes the
  pre-attempt configured value via `cfg.get(..., <frozen constant>)` mirroring `hostname_literal`;
  mode skip of `run_stage_a`; guard the `probe_ffprobe` allow branch.
- **Assembler:** Stage-A provenance discriminator with the forbidden-field hard error.
- **Verifier + contract:** fold-in at §15.1 positions 1–2 on both surfaces; three new failure
  codes added to the closed set (absence deliberately remains `MISSING_REQUIRED_FIELDS`).
  Omitting the codes is **not** acceptable: the disposition stays fail-closed but the code is
  silently rewritten to `MISSING_REQUIRED_FIELDS`, erasing the diagnostic and the parity with the
  producer guard.
- **Fixtures / oracles:** the central `make_v2_receipt` factory and the frozen pass-candidate must
  embed a full `SUCCEEDED` worker with identity maps; the envelope, attribution-binding and
  versioning oracles need their worker subreceipts completed. The `STAGE_FIDELITY_VIOLATION`
  oracle set is **unchanged** under Package 1. The worker oracle that asserts the executed path
  writes `NOT_OBSERVED` changes to the declared value; the spawn-failure paths stay
  `NOT_OBSERVED`.

---

## 6. Shared-contract ruling

**`SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED`.**

Verified independently for this review: neither `docs/architecture/CANONICAL_CONTRACTS.md` nor
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` contains any occurrence of `denied_stage`,
`observed_stage`, `worker_receipt`, or the worker subreceipt schema identity. The canonical
contract blob is identical on the branch and on `origin/main`
(`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`). The changes in every package are confined to the
Gate-0 C² specification and Gate-0 code. No shared contract is modified by this review, and none
would be modified by the recommended package.

---

## 7. Reconsideration triggers

Assessed against the existing C² triggers:

- **B1** — **implementation/interface defect.** It does not invalidate the C² security property;
  the envelope can already express the correct check. No trigger fires.
- **B2** — **specification ambiguity requiring a v2 semantic clarification (revision 5)**, not a
  new schema and not an architecture failure. The governing spec *can* express the correct fix;
  it says it in two places and contradicts itself in two others. No trigger fires; a clarification
  is due. A **new trigger** is proposed: if the owner later prefers the rename, that is a v3 event
  and should be tracked alongside T13.
- **B3** — **implementation/interface defect.** No trigger fires.
- **New trigger proposed (T14):** if the v2 verifier continues to omit the v1-era security closure
  (§1.6 items 1–3), that is an evidence-coverage regression rather than an architecture failure,
  but it must be closed before any Stage-B PASS is accepted.

No existing C² trigger is invalidated and no architecture decision is required. **This review does
not reopen the C² architecture.**

---

## 8. Documentation-state corrections proposed (not applied)

`docs/gates/gate0/COORDINATOR_STATE.md` contains stale Gate-local metadata that is not
architecture and must not be mixed into implementation work. Proposed corrections:

- Line 16 describes Task 9 as "requiring a **separate explicit owner authorization**" — stale:
  authorization was received and recorded.
- Line 17 describes the frontier as "owner review of the Phase-A implementation and the explicit
  decision whether to authorize Task 9" — stale: it predates both the Task-9 technical blocker and
  this architecture review.
- Line 33 still records the C² specification as "**revision 3, OWNER_APPROVED**" with the
  revision-3 blob — stale: revision 4 exists (blob `0cafa742…`), and this review proposes
  revision 5.

Only the minimum truthful edit needed to record `GOAL_NEEDS_ARCHITECTURE_REVIEW` is applied with
this document; the rest is proposed and left for a dedicated documentation pass.

---

## 9. Target-safety evidence durability and refresh

**Defect.** The committed artifact's `configuration_binding.run_config_path` points at
`.stage-b-build/stage-b-v2-run-config.json`, which is intentionally untracked. The digest binding
is real and normative, but the path is not durable.

**Design.** Before any future live attempt, persist the **exact effective run configuration**
under a tracked Gate-0 evidence path (for example `docs/gate0/runs/<run_id>/run-config.json`) and
regenerate the target-safety artifact against that tracked file, so the tracked snapshot binds the
exact literal, schema version, ruleset, entitlement-inventory digest, run-config digest, relevant
executable/app digest, and the artifact's own digest. Commit only that minimal snapshot — never
the `.stage-b-build` tree.

**Refresh.** The artifact's validity window is capped at 86400 s. A future live run must
**re-derive `VALIDATED` immediately before execution** and must not rely indefinitely on the
current artifact; the binding also changes whenever the config changes, which the B3 path
guarantees it will.

---

## 10. Required owner decisions

1. Approve the recommended architecture package.
2. Resolve the §2.3 ambiguity in favour of the declared pre-attempt expectation (or choose
   otherwise explicitly).
3. Authorize Gate-0 specification **revision 5**.
4. Authorize the bounded producer-side change in `src/gate0/**` (B2) and the verifier fold-in
   (B1).
5. Authorize the Python-only Stage-B network-evidence mode (B3), including re-pointing the five
   runner-config paths at placeholders inside already-entitled roots and regenerating the offline
   target-safety artifact.
6. Decide when to sequence the §1.6 additional integrity holes.

**No implementation plan may be written until the owner approves the design.**
