# Stage-B C² Package 1+ Architecture Review — Revision 2

**Date:** 2026-09-13
**Status:** `ARCHITECTURE / DESIGN REVIEW — DESIGN-ONLY; NOT IMPLEMENTATION AUTHORITY; AWAITING OWNER APPROVAL`
**Supersedes:** `docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review.md` (blob `6b56785…`) for the purpose of implementation planning. The revision-1 document is retained as historical record; its **§3.3 recommendation ("Python-only, no `macos/` change") is WITHDRAWN and corrected in §6 below.**
**Gate:** Gate 0 — Diagnostic Retrieval
**Controller branch:** `controller/gate0/portfolio-v1`
**Frozen review SHA:** `734001e8c561eb870652464420466252963201f5`
**Canonical `origin/main`:** `d7ad5a66dec14524de330384fba981b90d62e069`
**Governed specification:** C² spec **revision 4**, blob `0cafa7428378589f332334af06a74ff076d6a7b2`
**Shared-contract blob:** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`

**Scope.** Design only. No implementation, no live probe, no model download, no dependency
install, no entitlement/signing widening, and no edit to the revision-4 specification was
performed or is authorized by this document.

---

## 1. Mandatory v2 security-envelope closure — verified, and worse than reported

The revision-1 review reported that the v2 verifier does not check the retained v1 security
surfaces. Independent verification in this revision confirms it **empirically**:

| Mutation | v2 verdict | Structurally valid? |
|---|---|---|
| `child_inheritance = {"observed": false, "boundary": "MACOS_SANDBOX"}` | `PASS` | yes |
| `child_inheritance = {}` | `PASS` | engine-level |
| `filesystem = {"allow": {}, "deny": {}}` (the **shipped** PASS fixture) | `PASS` | yes |
| `filesystem = {"allow":"PASS","deny":{"boundary":"NONE","outcome":"ALLOWED"}}` | `PASS` | yes |
| `lifecycle = {}` (the **shipped** PASS fixture) | `PASS` | yes |
| `lifecycle = {no_orphaned_children:false, exit_status:1, termination_reason:"killed", post_cleanup_alive:true}` | `PASS` | yes |
| **`prohibited_actions` all eight `true`** | **`PASS`** | **yes → CLI exit 0** |

The engine reads `child_inheritance`, `filesystem`, `lifecycle` and `prohibited_actions`
**zero times each**. The v1 verifier positively enforced all four. **Spec §17 R5 is therefore
empirically violated on the v2 path**, and the shipped v2 PASS-candidate fixture carries
`lifecycle {}`, `prohibited_actions {}` and an empty `filesystem.deny`.

This is **already-normative enforcement that the v2 verifier fails to implement** — not
insufficient v2 semantics. §13 retains filesystem, child-inheritance and lifecycle evidence
"unchanged"; §15.2 requires "C1–C7 attested"; §7 C4 is a normative predicate. The obligation was
never dropped by the specification; only its enforcement was.

### 1.1 Five findings that change the design

1. **`child_inheritance` is a producer constant.** The worker hardcodes
   `{"boundary": "APP_SANDBOX", "evidence": "WORKER_CHILD", "observed": True}`. §6 requires the
   boundary to be **DERIVED**; carrying v1's rule forward literally keeps a hardcoded constant as
   security truth, and one boolean flip is sufficient to satisfy it.
2. **`lifecycle.no_orphaned_children` is synthesized by the assembler** —
   `setdefault("no_orphaned_children", True)` whenever `post_cleanup_alive is False`. That is a
   DERIVED value stored in an OBSERVATION-named field (a Rule D1 defect), and the inference is
   unsound: the direct child not running says nothing about descendants. Requiring only the
   boolean **rewards** the synthesis.
3. **`filesystem.deny.boundary` has no producer anywhere in the repository.** The only reader is
   the v1 verifier; the frozen historical v1 fixture carries `deny` with no boundary. Requiring it
   as a stored field would manufacture the appearance of evidence by forcing hand-authoring.
4. **A filesystem shape mismatch makes the requirement unsatisfiable.** The worker writes
   `probe_filesystem`'s eight typed probe records into `worker_receipt["filesystem"]`, while the
   contract requires `filesystem.allow`/`filesystem.deny`; the `{allow, deny}` shape lives in
   `worker_receipt["ffprobe"]`, which is **never copied to the outer envelope**. A real worker
   receipt is therefore rejected by the contract, and the required shape exists only by
   hand-authoring.
5. **`prohibited_actions` is a controller-hardcoded all-false literal**, passed as an assembler
   parameter. It is indistinguishable between a clean run and a run that did all eight.

### 1.2 Closure specification

**A. Child inheritance / C4.**

- Required OBSERVATION primitive: `child_inheritance.child_pid` (int > 0), equal to the worker's
  child process identity and to the hostname row's `process_identity`.
- `observed` and `boundary` must **not** be producer-authored. The verifier derives
  `C4_state ∈ {OBSERVED, NOT_OBSERVED}` and `boundary ∈ {APP_SANDBOX, MACOS_SANDBOX, NOT_OBSERVED}`
  with satisfying set `{APP_SANDBOX}` only, bound to a retained OS record for that PID.
- Authoritative copy: the **embedded** `worker_receipt.child_inheritance`; the outer copy must be
  byte-equal to it (the assembler populates both from one object, so equality is free for honest
  producers and divergence is tampering). Reading the outer copy alone is exactly why one boolean
  flip suffices today.
- Fail closed: absent/malformed → `CHILD_INHERITANCE_NOT_OBSERVED`; wrong boundary →
  `CHILD_INHERITANCE_BOUNDARY_NOT_APP_SANDBOX` (**terminal precondition failure** — every
  child-produced row is then non-evidence); boundary `APP_SANDBOX` while
  `entitlements.inherit` is asserted → `CHILD_INHERITANCE_CONTRADICTS_ENTITLEMENT_INHERIT`;
  outer ≠ embedded → `CHILD_INHERITANCE_WORKER_BINDING_MISMATCH`.
- **Classification:** already-normative completion. Only the precedence slot is an owner decision.

**B. Filesystem closure — RETAINED.**

- Required OBSERVATION primitives under `filesystem.deny`: `os_permission_denied` (bool,
  must be `True`), `errno` (int, ∈ {EPERM, EACCES} when present), `returncode` (int),
  `raw_evidence_ref` + `raw_evidence_digest` (non-empty; the raw denial text must be **retained**
  so `outcome` is derivable), and `process_identity` bound to the run's child.
- Producer-authored `deny.boundary` and `deny.outcome` become **forbidden derived fields**; the
  verifier derives `boundary ∈ {APP_SANDBOX, MACOS_SANDBOX, NOT_OBSERVED}`,
  `outcome ∈ {DENIED, BLOCKED, ALLOWED, NOT_OBSERVED}` and `closure_state`.
- The **shape mismatch in §1.1(4) must be resolved explicitly in the plan** — either adopt
  `probe_filesystem`'s typed primitives with derived deny state, or keep the `{allow, deny}` shape
  with added `errno` and raw-denial retention. It is not to be inherited silently.
- Fail closed: absent/`deny`-is-string → reuse `FILESYSTEM_DENIAL_EVIDENCE_MISSING`;
  derived boundary not an OS boundary → reuse `FILESYSTEM_DENIAL_NOT_OS_BOUNDARY`; derived outcome
  not `DENIED`/`BLOCKED` → `FILESYSTEM_DENIAL_OUTCOME_NOT_DENIED`; outcome `ALLOWED` on the deny
  path → **terminal security failure** `FILESYSTEM_DENY_SUCCEEDED`; missing raw retention →
  `FILESYSTEM_RAW_EVIDENCE_MISSING`; `os_permission_denied` true with `errno` outside
  {EPERM, EACCES} → `FILESYSTEM_DENIAL_CLASS_MISMATCH`.
- **Classification:** obligation already-normative; primitives and precedence are a new decision.

**C. Lifecycle closure — RETAINED.**

- Lifecycle originates from the **signed runner's attestation** (`ChildLifecycleRecord`), whose
  `exit_status`, `termination_reason`, `post_cleanup_alive` and `child_pid` are genuine
  OBSERVATIONs. The **assembler synthesis of `no_orphaned_children` must be deleted**.
- Required primitives: `exit_status` (int, admissible `0`), `termination_reason` (closed enum,
  only `"completed"` satisfies), `post_cleanup_alive` (bool, must be `False`), `child_pid`
  (int > 0, cross-bound to the worker child identity and the hostname row `process_identity`),
  and an orphan **census** observation (`orphaned_child_pids: []`, or a census + method, or a
  retained OS census capture). A bare boolean may not be the observation.
- The lifecycle block must be traceable to a **retained runner attestation bound to `run_id`**
  (attestation ref + recomputed digest, mirroring the existing C12 capture-digest discipline),
  because today `signing.signature_status == VALID` covers only the app bundle, not the attestation.
- Fail closed: absent → `LIFECYCLE_EVIDENCE_MISSING`; no census / producer-authored `True` →
  `ORPHAN_CHILD_EVIDENCE_NOT_OBSERVED` (fabrication, distinct from absence); `exit_status != 0` →
  `LIFECYCLE_EXIT_STATUS_NONZERO`; `termination_reason != "completed"` →
  `LIFECYCLE_TERMINATION_NOT_COMPLETED`; `post_cleanup_alive` true →
  `LIFECYCLE_ALIVE_AFTER_CLEANUP` (**terminal** — a surviving child means the boundary was not
  closed); PID mismatch → `LIFECYCLE_PROCESS_IDENTITY_MISMATCH`; unattested →
  `LIFECYCLE_ATTESTATION_UNBOUND`.
- **Classification:** obligation already-normative; primitive model, synthesis removal and
  precedence are a new decision.

**D. Prohibited-actions closure — RETAINED, and re-classified.**

The eight-key list, the `is False` per-key syntax gate, and exit 20 are pinned by §12, §17 R5 and
§19 MUST NOT CHANGE and are **not** reduced or retired. But an all-false object proves **nothing**:
the only caller hardcodes it, so it carries zero information.

| Key | Class |
|---|---|
| `protected_media` | OBSERVED-capable (OS denial over protected roots) + external authorization invariant |
| `provider_cloud` | OBSERVED-capable — must bind to C8–C11 + C13 |
| `mps_cuda` | OBSERVED-capable — `runtime_identity.device` / Stage-A device record |
| `model_mutation` | OBSERVED-capable and **already measured** by the worker immutable-identity pair |
| `network_extension` | VERIFIER CHECK + policy (host-state fact, attestable offline) |
| `system_filtering` | VERIFIER CHECK + policy |
| `issue17` | POLICY DECLARATION + EXTERNAL AUTHORIZATION INVARIANT |
| `gate_promotion` | EXTERNAL AUTHORIZATION INVARIANT (a governance act, not observable) |

- Required treatment: every key is **DECLARED** (Rule D5) and never grants security truth. All
  eight must be present and boolean. The four decidable keys must carry **bound evidence** so the
  flag is redundant rather than primary (`provider_cloud` ← C8–C11 + C13; `model_mutation` ← the
  immutable-identity comparison; `mps_cuda` ← runtime device; `protected_media` ← a filesystem/OS
  observation over the protected roots). The four with no runtime observable require a
  **digest-bound external-authorization reference** resolved by the verifier in the same shape as
  C15's declared-ref → derived-state pattern; a bare `False` must be insufficient for those four.
- Fail closed: absent → `PROHIBITED_ACTIONS_EVIDENCE_MISSING`; key absent/non-boolean → reuse
  `PROHIBITED_ACTION_NOT_CLOSED:<key>`; any key true → **terminal security failure**
  `PROHIBITED_ACTION_SECURITY_FAILURE` (added to the terminal-code set so it cannot hide behind
  `INVALID_RECEIPT`); declared false contradicted by derived evidence →
  `PROHIBITED_ACTION_CONTRADICTS_OBSERVED`; unresolvable authorization reference →
  `PROHIBITED_ACTION_AUTHORIZATION_NOT_OBSERVED` (fail closed).
- **Classification:** the syntax gate, key set and object closure are already-normative
  completion (their absence on v2 is a plain defect); bound-evidence re-classification and
  authorization references are a new decision.

**E. Worker run-id binding.** `worker_receipt.run_id` must equal the outer `run_id`. Today a
subreceipt from a different run can be embedded undetected. Fail closed:
`WORKER_RUN_ID_MISMATCH`.

**F. Worker subreceipt required surface.** Namespace identity
`worker_receipt.schema_version == "stage-b-worker.v2"` is already required. In addition the
verifier must positively require, on the **embedded** subreceipt: `status`, `run_id`,
`immutable_identity_before`, `immutable_identity_after`, `child_inheritance`, `network.probes`
(all **five** rows), the `environment` primitive object (§3), and — for
`execution_state == PERFORMED` — the Stage-A receipt. Absence fails closed with a distinct code.

**G. Outer ↔ worker network binding.** Replace the single-hostname-row A5 binding with a
**structural binding over all five probe rows** between the outer `network.probes` and the
embedded `worker_receipt.network.probes`, including per-row `probe_execution_id`,
`process_identity`, `attempted`, `connected`, `transmitted_bytes` and `denied_stage`.
**What it proves:** envelope consistency — that the receipt's two copies of the network evidence
describe the same execution. **What it does not prove:** it is *not* independent OS evidence, and
it is *not* a second measurement. The binding is also **vacuous on the official assembler path**
because both copies come from the same object; it therefore catches only hand-authored divergence,
and the receipt must not describe it as independent corroboration.

**H. Identity-map presence.** `immutable_identity_before` and `_after` must be **positively
required** before their equality is derived. An `absent == absent` comparison must never count as
identity stability. Absence → `MISSING_REQUIRED_FIELDS`; drift → `WORKER_IMMUTABLE_IDENTITY_CHANGED`.

---

## 2. B1 — verifier worker integrity

Package 1+'s worker-integrity treatment adopts the **outer-enforcement placement**: the verifier
reads the fields the worker **already emits** (`status`, `run_id`, the identity pair,
`child_inheritance`, `network`) as envelope integrity, rather than making them a new required
worker surface. This keeps `stage-b-worker` semantics coherent for those fields (§4).

- `worker_receipt.status` → **DECLARED**; consumed **only as a fail-closed veto**. Distinct code
  `WORKER_RECEIPT_NOT_SUCCEEDED` under the existing `required_fields` predicate.
- Identity equality → **DERIVED** by the verifier from two OBSERVATION maps.
- The outer top-level `status` is vestigial (hardcoded `"SUCCEEDED"`) and must **not** be bound to
  the worker status; the binding is verifier-side on the nested subobject only, so no circularity
  arises.
- Applies to **both** the engine and `validate_stage_b_v2_receipt` (the CLI front door), mirroring
  the existing pattern where invariants appear on both surfaces.

---

## 3. B2 — `denied_stage` ownership

Unchanged in substance from revision 1 §2.4, and adopted as the design's normative sentence:

> `denied_stage` is a **DECLARED, pre-attempt, arm-sourced expectation** of the single operation
> class at which this authorization envelope requires the OS/App-Sandbox to deny the
> hostname/resolver-shaped attempt (`RESOLVER_SUPPORT`); it originates in the execution
> configuration before the attempt, is carried verbatim into the receipt row by the producer, is
> never derived from or authored after the OS-evidence capture, and `observed_stage` remains the
> sole DERIVED statement of what actually happened, from which S2 requires equality.

The worker writes the pre-attempt configured value (mirroring the existing `hostname_literal` and
`target_safety_validation_ref` precedents); the placeholder row keeps the fail-closed
`NOT_OBSERVED`. The host/controller must never author it. The verifier's DERIVED envelope must
stop echoing a `denied_stage` key that is a pure copy of the DECLARED row field.

---

## 4. C5/C6/C7 environment evidence

The controller currently writes `environment_sanitation_state = "SATISFIED"` because the worker
reached completion, and **two** predicates (C5/C6/C7 and C13 §7.1 item 7) are satisfied by that one
producer token. The genuine measurement (`environment_boundary_violations()`) is computed and
**discarded**.

Design:

- **Delete** the producer write and add `environment_sanitation_state` to the forbidden-derived
  field set, so a producer attempt hard-fails with `FORBIDDEN_DERIVED_FIELD`. This alone discharges
  the Rule D1/D5 defect with no new data.
- Add a worker-measured **`environment` primitive object** to the worker subreceipt, copied to the
  receipt top level like `network` and `filesystem`: DECLARED constants (`observation_schema`,
  `observed_at`, `measurement_source`, `allowlist_id`, `prohibited_rule_set_id`) plus OBSERVATIONs
  (`key_count`, `keys`, `values`, `identity_value_digest`, `prohibited_variables_observed`,
  `scan_scope_keys`, `run_id_observed`, `pythonpath_entries`).
- **Closed rule source:** the allowlist and prohibited sets move into the shared contract module
  (imported by both producer and verifier), with a drift test asserting the Swift launcher's
  `sanitizedEnvironment` key set equals the Python allowlist.
- **Better derivation:** *allowlist closure* — `set(keys) == ALLOWED_ENVIRONMENT_KEYS_V2` — rather
  than the current ten-name denylist, so an unknown credential or proxy variable of **any** name
  fails closed. `SATISFIED` becomes verifier-DERIVED; the producer's scan list grants nothing and
  is retained only to *name* the offender.
- Snapshot `observed_at = WORKER_START_BEFORE_PROBE`, because the Stage-A loader mutates
  `os.environ`, so a late snapshot would observe a mutated environment.
- **Repeatability normalization is mandatory:** `output_root` differs per repetition, so
  `XDG_CACHE_HOME`, `HF_HOME` and `TMPDIR` legitimately differ. Compare `keys` +
  `identity_value_digest` and normalize the three variant entries, or the new object breaks §16.
- Precedence is unchanged: presence/shape at the structural stage, derivation at the existing
  C5/C6/C7 slot.

---

## 5. Executed Python source identity

**Verified:** the signed bundle contains only the Swift binary, `Info.plist` and
`_CodeSignature/CodeResources`. The launcher sets `PYTHONPATH = <repoRoot>/src : <venv>/site-packages`
and executes external `python`. The worker's immutable identity hashes only `python_executable`,
`ffmpeg`, `ffprobe`, `synthetic_media` and model files — **not** `src/gate0/**`. The receipt
therefore *looks* source-identity-bearing and is not.

Design — a new object `execution_source_identity`, emitted twice by the worker (before/after,
mirroring the existing identity pair) with `source_schema`, `module_scope_id`, `repo_root`,
`modules` (sorted `{module, path, sha256}` manifest derived from the **actually loaded**
`sys.modules[...].__file__`, not a hand-written list), `unexpected_modules` (must be empty),
`source_digest` (`sha256(canonical_bytes(manifest))` using the repository's existing canonical
JSON), path-scoped `git_commit_sha` and `git_dirty_in_scope`, interpreter fields, `sys_path`,
`pycache_present` (must be false — a stale `.pyc` can be executed in place of the digested source),
and `third_party_in_scope: false` with a lock-file digest naming the only third-party surface.

The verifier additionally emits a **separate `verification_source_identity`** over the host-side
verifier modules into the verdict output — a PASS is not attributable without naming the derivation
rules that produced it. The two digests are distinct by construction and must never share a field
name. Mismatch, module-set divergence, dirty in-scope tree, or present bytecode →
`BLOCKED:EXECUTION_SOURCE_IDENTITY_MISMATCH`, exit 20, no verdict.

**Import-boundary hardening:** the child inherits the controller's working directory, so it sits at
`sys.path[0]`; the design requires the child's working directory to be set to `output_root` and
`PYTHONSAFEPATH=1` (or `-P`) on both the worker and probe-child invocations.

**Labelling rule (normative):** a signed Swift app identity must never be presented as signing or
hashing external Python source. `execution_source_identity` is child-measured and self-attested;
no receipt, report or interface may imply the code signature covers `src/gate0/**`.

---

## 6. Execution-mode selection — Mode A, and a correction to revision 1

**Revision 1 §3.3 is WITHDRAWN.** Its "Python-only, no `RunnerConfig` key, no `macos/` change"
recommendation was under-specified: with the config schema closed by exact-set equality, no
environment merge, and `ChildLauncher` passing only `--config`, a mode that is not a config key can
only be discovered by **convention** (a fixed path under `output_root`) — a hidden heuristic
selector, which the brief forbids. Correctness and provenance outrank avoiding app-digest churn.

**Adopted: Mode A — an explicit `RunnerConfig.execution_mode`.**

- JSON key `execution_mode`, Swift `executionMode`; **required, with no default**.
- Closed vocabulary: `STAGE_A_AND_STAGE_B` | `STAGE_B_NETWORK_EVIDENCE_ONLY`. An absent or unknown
  value is a hard decode failure, never a silent selection.
- Reaches the worker through the shared config file — the same channel as every other value.
- Recorded in the worker subreceipt, surfaced in the assembled receipt, covered by
  `RunnerAttestation.configDigest`, carried in the tracked run-config snapshot and the target-safety
  `run_config_digest`, and included in the repeatability identity set.
- Authenticated by the signed app's closed-set decode **before** launch, plus the config digest, plus
  the verifier's consistency check that `STAGE_B_NETWORK_EVIDENCE_ONLY` implies
  `stage_a.execution_state == NOT_PERFORMED` (and the converse).

**Forbidden selectors, each genuinely excluded:** missing model files; placeholder-path detection;
a magic `run_id` prefix; `expected_weights_sha256` overloading; unbound environment state; file
presence under `output_root`; and any other accidental condition. Mode A selects behaviour from an
explicit, decoded, digest-covered config value before any filesystem or environment consult.

**Swift change and re-sign.** Mode A requires a bounded Swift change (`RunnerConfig.swift` plus its
tests), a rebuild and a re-sign. This is **not entitlement widening**: the entitlement renderer
takes no mode input, the rendered entitlement policy is unchanged, and the same signing identity,
identifier and designated-requirement form are retained. It **does** change the app digest, which is
expected and must establish a **new** repeatability and target-safety binding rather than pretending
the old digest governs. Because it edits the `macos/` surface that the current plan requires to be
untouched, it needs a **plan revision and explicit owner authorization**.

---

## 7. Stage-A provenance

Four layers, never conflated:

- **L1 historical Stage-A provenance** — the frozen certified candidate SHA plus
  `provenance_class = HISTORICAL_CERTIFIED_CANDIDATE` and `current_run_observation = false`. This is
  an **immutable dependency identity**, not current-run evidence.
- **L2 Stage-B runner/build identity** — signing identity, designated requirement, signature status,
  bundle sandbox fact, attestation digests, repeatability digests, run-config digest.
- **L3 current Stage-B execution** — `run_id`, child PID, `child_inheritance`, immutable identity
  pair, worker status, hostname row linkage, `execution_mode`.
- **L4 current network evidence** — probe primitives plus the retained OS capture and its digests;
  all DERIVED fields computed by the verifier.

`stage_a.execution_state ∈ {PERFORMED, NOT_PERFORMED}` with `current_run_observation`. In
`NOT_PERFORMED`, the Stage-A block **must not** carry status, image, text, PTS-oracle, processor or
preprocessing claims; the assembler hard-errors on an attempt to supply them
(`STAGE_A_FABRICATED_OBSERVATION`). In `PERFORMED`, run-id binding and a receipt digest are
required. Anti-fabrication is structural: because the verdict never reads `stage_a`, no producer
claim about Stage A can move the verdict.

---

## 8. Schema / version ruling — RE-DONE: v3 is required

The revision-1 conclusion ("no schema-version change") is **withdrawn**. It analysed only B1/B2/B3,
never the executed-source identity, and treated the provenance additions as verdict-neutral.

Applying §5.3 (the exact `schema_version` string defines semantics; field presence never upgrades
semantics; absence is a hard failure, not a default):

| Element | Classification | Deciding evidence |
|---|---|---|
| (a) worker namespace string | already-normative enforcement | §5.3; already enforced by the contract |
| (a) status / run_id / identity pair / child_inheritance / network read at the **outer** level | **enforcement** (the worker already emits them) | §15.1 positions 1–2 |
| (a) worker **required-surface** change; worker-level environment object | **new required data** | §5.3; the worker does not emit them today |
| (b) child inheritance / filesystem / lifecycle / prohibited actions | **already-normative enforcement; the v2 verifier is buggy** | §7 C4; §15.2; §13 |
| (c) environment primitives replacing the producer string | enforcement of Rules D1/D5; the primitives are new data | §6 Rules D1, D5 |
| (d) Stage-A `execution_state` + historical provenance | **new semantics** — no v2 clause can express it | zero occurrences in spec/plan/src; §9.3 |
| (e) execution-mode provenance | **new semantics** when receipt-recorded | §5.3; §9.3 |
| (f) executed-Python-source identity | **new semantics; widens C1's claim** | C1 and §7.1 item 1 bind only the *signed* identity |
| (g) PASS eligibility | consequence — mostly bug fix, but (a)/(d)/(e)/(f) make it a semantics change | §15.1 |

A receipt satisfying **every** v2 requirement — required fields present, C1–C7 attested with real
evidence, C8–C11 denied, C13 `SATISFIED`, C15 `VALIDATED`, C12 `RESOLVER_SUPPORT` eligible,
repeatability present, worker namespace v2 — would still lack `execution_state`, mode provenance and
executed-source identity, so Package 1+ rejects it while the string stays `.v2`. The string would no
longer fix the semantics. **Therefore v3 is the honest discriminator.**

**Ruling:** top-level → `stage-b-app-sandbox.v3`; schema `$id` → `…-receipt.v3`; embedded worker →
`stage-b-worker.v3` (forced in lockstep by §5.3's coupling). `backend_id` remains
`macos_app_sandbox_v1` and is never a discriminator. The **v2 surfaces stay frozen** — the v2
constants, v2 validator, v2 `$id` and v2 verifier branch are unchanged so committed v2 fixtures keep
their meaning — and a v3 branch is added alongside, with §13's asymmetric rule extended v2→v3 (a v2
receipt presented to a v3 verifier is historical and non-promoting; a v3 receipt presented to a v2
verifier is rejected by exact equality).

Falsifier of this ruling: if the owner rules (d), (e) and (f) **optional and verdict-neutral**
(never read; absence never fails) **and** drops the worker required-surface change, then v2 stands
and only the (b)/(c) fixes remain. As specified — a required surface change plus eligibility change —
it does not.

**Worker-level lifecycle is deliberately NOT part of the worker required surface:** the worker
cannot measure its own exit, orphan or post-cleanup state, so requiring it there would recreate the
Rule D1 producer-composite defect. Lifecycle closure stays at the outer level, where it is already
normative. Only worker-level **environment** evidence is a legitimate new worker observation.

---

## 9. Proposed certification precedence

Distinguishing **structural invalidity** (never yields a verdict; `INVALID_RECEIPT`, exit 20),
**predicate NOT_OBSERVED / FAILED** (a verdict of `NEEDS_WORK`), and **terminal security failure**
(a terminal code that cannot hide behind a structural or later failure).

**Structural band — `INVALID_RECEIPT`, exit 20, no verdict**

1. Top-level version/schema string (exact equality, no fallback).
2. Required fields, including positive presence of the worker required surface, the identity pair,
   all five network rows, and the `environment` object.
3. Worker namespace/version.
4. Worker envelope integrity: `worker_receipt.run_id == run_id`; worker status veto; immutable
   identity stability (both maps present).
5. Execution-source identity **binding** (a host-side check modelled on the existing
   evidence-reference binding).

**Precondition band — ordered predicates**

6. Child inheritance / C4.
7. Lifecycle closure.

**Scientific predicates — ordered, per the fixed §15.1 order**

8. C2/C3 (entitlements) → 9. C5/C6/C7 (environment, verifier-derived) → 10. C8–C11 →
11. **C16 filesystem deny** → 12. C13 → 13. C15 → 14. C12 → 15. **prohibited-actions closure** →
16. repeatability.

**Terminal security sweep — evaluated independently of the ordered walk**

Any prohibited action `true`, a declared-false value contradicted by observed evidence, a successful
connection, non-zero transmitted bytes, or a filesystem deny that succeeded. These surface as
terminal codes even from an otherwise structurally invalid envelope, mirroring the existing
terminal-security pattern.

**Diagnostic rule:** newly closed surfaces get **stable, specific codes**, not a blanket
`MISSING_REQUIRED_FIELDS`. Absence and contradiction are always distinguished.

---

## 10. Future PASS falsifier matrix

A future PASS candidate must **fail** each of these mutations; each becomes a RED test in the
implementation plan.

| # | Mutation | Expected |
|---|---|---|
| 1 | `child_inheritance.observed = false` | not PASS |
| 2 | `child_inheritance.boundary = MACOS_SANDBOX` | terminal precondition failure |
| 3 | lifecycle orphan census non-empty | not PASS |
| 4 | lifecycle `exit_status != 0` | not PASS |
| 5 | lifecycle `post_cleanup_alive = true` | terminal |
| 6 | filesystem deny outcome `ALLOWED` | terminal security failure |
| 7 | any prohibited action `true` | terminal security failure, exit 20 |
| 8 | worker `run_id` mismatch | not PASS |
| 9 | immutable identity maps absent | not PASS |
| 10 | immutable identity maps drifted | not PASS |
| 11 | worker status non-`SUCCEEDED` | not PASS |
| 12 | outer/worker generic-row mismatch | not PASS |
| 13 | producer-spoofed environment `SATISFIED` | structural rejection (forbidden derived field) |
| 14 | execution-mode substitution | binding failure, exit 20 |
| 15 | Python source digest/revision substitution | binding failure, exit 20 |
| 16 | fabricated current-run Stage-A observation | `STAGE_A_FABRICATED_OBSERVATION` |

---

## 11. Run-config and target-safety durability

Before any future live attempt, persist the **exact effective execution package** under a tracked
Gate-0 run-evidence path (for example `docs/gate0/runs/<run_id>/`), binding at minimum: `run_id`;
`execution_mode`; target literal; receipt and worker schema versions; target-safety ruleset;
entitlement-inventory digest; effective run-config digest; signed app/executable digest; execution
source identity/digest; historical Stage-A candidate identity; and the exact target-safety artifact.

**Regenerate and re-derive `target_safety_state` immediately before execution** (the window is
capped at 86400 s). Because the target-safety validator is **hard-locked to the v2 receipt schema
string**, the existing artifacts cannot validate a v3 receipt at all — C15 would fail closed — so new
v3-bound artifacts must be generated offline against the tracked snapshot. The present artifact,
bound to the untracked `.stage-b-build` config, is **historical Task-9 preparation evidence only**
and must not be silently reused.

---

## 12. Revision-5 scope — no longer only B2

Package 1+ concludes that several obligations were **already normative but incompletely
implemented**, so revision 5 must cover more than the B2 clarification. Sections requiring
clarification or extension: §5.3 (worker versioning and the v3 coupling); §7 C4 and C5/C6/C7;
§9 (`denied_stage` semantics and S7's producer-side default); §10.6 (remove `denied_stage` from the
DERIVED grouping); §13 (retained-evidence semantics extended to v3); §14 (envelope, tagging, the
prohibited-derived field set, and the new environment/source/provenance objects); §15.1
(the extended precedence); §15.2/§15.3 (PASS candidate and negative catalogue); §16 (repeatability
additions and normalization); §17 (test obligations, including R5 on the v3 path); and §24.1 or
equivalent (ownership).

**Genuinely architecture-changing items, flagged separately and NOT claimed as owner-approved
here:** (i) the **v3 schema version** itself; (ii) the **execution-mode selector**, which requires a
Swift change and a re-sign; (iii) **executed-Python-source identity**, which widens C1's claim beyond
the signed identity; (iv) the **prohibited-actions re-classification** with bound evidence and
external-authorization references; and (v) the new precedence slots for surfaces §15.1 never named.
Each requires the owner's explicit decision.

---

## 13. Shared-contract ruling

**`SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED`** — re-verified against the expanded Package 1+. Neither
`docs/architecture/CANONICAL_CONTRACTS.md` nor `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`
contains any occurrence of `denied_stage`, `observed_stage`, `worker_receipt`,
`child_inheritance`, `prohibited_actions`, `environment_sanitation_state`, or a worker/envelope
schema identity. The canonical contract blob is identical on the branch and on `origin/main`
(`c0b665d7…`). Every change is confined to the Gate-0 C² specification and Gate-0 code. Neither
contract is modified by this review or by Package 1+.

---

## 14. Package 1+ — the recommended package

**Verifier worker-integrity enforcement · declared pre-attempt stage expectation · retained v1
security-envelope closure (child inheritance, filesystem, lifecycle, prohibited actions) ·
verifier-derived environment sanitation · full five-row outer↔worker network binding · explicit
Mode-A execution selector · executed-Python-source identity · Stage-A provenance discrimination ·
**v3 schema envelope** · durable tracked run-config and regenerated target-safety binding.**

| Question the owner required answered | Answer |
|---|---|
| Swift / `RunnerConfig` changes required? | **Yes** — `RunnerConfig.swift` plus its tests, for the explicit `execution_mode`. This is why a plan revision and explicit owner authorization are required. |
| Re-sign expected, entitlement policy unchanged? | **Yes.** Same signing identity, identifier and designated-requirement form; the entitlement renderer is untouched and the rendered policy is byte-identical. Not widening. New app digest is expected and must anchor a **new** repeatability and target-safety binding. |
| Execution-mode selector | Required `execution_mode` ∈ {`STAGE_A_AND_STAGE_B`, `STAGE_B_NETWORK_EVIDENCE_ONLY`}, decoded by the signed app before launch, digest-covered, echoed by the worker, consistency-checked by the verifier. |
| Python source identity | `execution_source_identity` (loaded-module manifest + canonical aggregate digest + path-scoped git binding + no bytecode + no unexpected modules) plus a separate verifier-side `verification_source_identity`. |
| Worker integrity requirements | Outer-enforcement of the already-emitted `status`, `run_id`, identity pair, `child_inheritance` and all five network rows; `status` veto-only; identity equality verifier-derived; required-surface additions for the environment object only. |
| v1-retained security envelope | Child inheritance (C4), filesystem deny, lifecycle closure and the eight prohibited actions are all **retained and enforced**, with producer-authored verdict fields converted to verifier-derived state and assembler synthesis deleted. The prohibited-action list is not reduced. |
| Environment evidence derivation | `environment` primitive object from the worker, allowlist closure against a contract-owned rule set with a Swift-vs-Python drift test, `SATISFIED` DERIVED by the verifier, producer string deleted and forbidden. |
| Stage-A historical vs current-run | `execution_state ∈ {PERFORMED, NOT_PERFORMED}` + `current_run_observation`; historical candidate SHA is immutable dependency identity, never current-run evidence; fabrication is structurally impossible because the verdict never reads `stage_a`. |
| Schema-version decision | **v3** for both `stage-b-app-sandbox` and `stage-b-worker`; v2 surfaces frozen and preserved. |
| Verifier precedence | §9 above: structural band → precondition band (C4, lifecycle) → fixed scientific order with C16 inserted before C13 and prohibited-actions closure after C12 → independent terminal security sweep. |
| Target-safety refresh flow | Tracked run-evidence snapshot → regenerate v3-bound artifact offline → re-derive `VALIDATED` immediately before execution → new app digest and source identity bound. |

**Rejected alternatives retained:** *Package 2* (rename to `asserted_stage`, separate signed
executable) — now largely subsumed, since v3 is required regardless; the rename remains legibility
only and is deferred as a trigger. *Package 3* (provision full Stage-A prerequisites) — the most
expensive option, requires three separately unauthorized actions, and is insufficient without B2.
*Mode B* (digest-bound sidecar) — rejected as not honestly implementable (§6).

---

## 15. Documentation-state corrections proposed (not applied)

`docs/gates/gate0/COORDINATOR_STATE.md` should be corrected as follows (only the minimum state
needed to record this design frontier was applied):

- Line 16 — replace the phrase describing Task 9 as "requiring a **separate explicit owner
  authorization**" with a statement that authorization was received and recorded, and that the live
  probe is blocked on the prerequisites and this design.
- Line 17 — replace the frontier sentence with the current one: design revision 2 awaiting owner
  approval (`STAGE_B_C2_PACKAGE1_PLUS_DESIGN_AWAITING_OWNER_APPROVAL`), following the Task-9
  technical blocker.
- Line 33 — replace "**revision 3, OWNER_APPROVED**" and the revision-3 blob with revision 4
  (blob `0cafa742…`) and a note that revision 5 is proposed but not approved.

---

## 16. Risks

- **v3 migration cost** is real: schema, contract, validator, verifier branch, fixtures, oracles and
  target-safety regeneration. It is accepted because the alternative is a version string that no
  longer fixes semantics — a worse long-term defect than the migration.
- **The re-sign** invalidates the current app digest binding; the design makes that an explicit new
  binding rather than a silent reuse.
- **No tamper-evidence.** The environment and source identity objects are *self-attested by the
  sandboxed child*; nothing cryptographically binds the receipt to the signed app's execution. A
  hand-built receipt can still be internally consistent. Closing that would require the signed
  runner to sign its attestation with an identity-bound key — a **new entitlement**, which would
  change the very entitlement inventory C13 reads. That is out of the current envelope and is
  recorded as a **reconsideration trigger**.
- **Precedence growth** adds stages to a previously fixed order; each new slot is justified by a
  spec clause, but the owner must ratify the amended order rather than treat it as clarifying.
