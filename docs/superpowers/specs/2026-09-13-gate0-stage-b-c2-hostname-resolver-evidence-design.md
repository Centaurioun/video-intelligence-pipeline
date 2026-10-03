# Gate-0 Stage-B C² Hostname / Resolver-Shaped Evidence Design

**Date:** 2026-09-13
**Status:** `C² DESIGN SPECIFICATION — REVISION 6 (REVISION 5 PLUS THE OWNER-REQUIRED VERSION-COMPATIBILITY CORRECTION); FINAL-APPROVED BY THE OWNER; GOVERNING SPECIFICATION; NOT IMPLEMENTATION AUTHORITY`
**Final-approved semantic blob:** `2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7` (the reviewed and approved semantic content)
**Post-approval metadata blob:** recorded in the Gate-0 ledger at the approval commit; this file's blob changed only because this status/authority metadata was added, not because any revision-6 semantic was altered
**Implementation-planning status:** AUTHORIZED TO BE WRITTEN. Implementation itself remains NOT AUTHORIZED.
**Gate:** Gate 0 — Diagnostic Retrieval
**Controller branch:** `controller/gate0/portfolio-v1`
**Specification base (frozen):** `220aa11db2fe3eaba5fb8e8b95a2dff5b094403a`
**Canonical `origin/main` at authoring:** `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`
**Accepted Gate-0 continuation base:** `865c55c30147eb5320a80b70344f6201f98332f8`
**Preserved Stage-B evidence-closure head:** `95ab12cd3d969a4b192ff6787f870dfe4b260eb8`
**Canonical-contract blob (`docs/architecture/CANONICAL_CONTRACTS.md`):** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`

**Owner-approved architecture direction (C²):** *staged hostname / provider-shaped denial
with route-class composition.* The owner has approved this direction and thereby closed the
Stage-B architecture-choice gate. That approval authorizes **only** the design/specification
step recorded here. The owner's subsequent spec-review decision was
`APPROVE_WITH_REQUIRED_CHANGES`, with implementation planning recorded as `NOT_AUTHORIZED`.

---

## 0. Revision history

| Revision | Revised from | Change | Authority |
|---|---|---|---|
| 1 | — | Initial C² specification | Owner-approved C² architecture direction |
| 2 | `00a537a3939b37d7d92fee1a008b2128e8286ec0` (spec blob `ca28a87c7740a277bd1cddc8fb1b09e83cd322c8`) | Owner review returned `APPROVE_WITH_REQUIRED_CHANGES`; four required spec-only corrections applied — C13/C14 primitive model replaced by the verifier-derived `network_authorization_closure`; `target_safety_state` made verifier-derived; C12 satisfaction frozen to `RESOLVER_SUPPORT` only with `TRANSPORT` non-satisfying; terminology and verdict-vocabulary corrections — plus four frozen owner rulings (backend_id, `additionalProperties`, registry, three-way tagging) | Owner spec-review decision |
| 3 | `aba910c3f89ab5c1dc4084fb1fc59379d7c47b33` (spec blob `c6105a758d7547609cb171b366a616005df704c6`) | Owner approved revision 2 subject only to the non-architectural §8.4 wording consistency correction. §8.4 narrowed so that only an (A) observation whose **satisfying** stage is `RESOLVER_SUPPORT` may satisfy C12, with `TRANSPORT` factual but non-satisfying. No other architecture semantics altered. | Owner approval of revision 2 plus the pre-authorized consistency correction |
| 4 | `71fd8dc01914c87eb87b2170fc96de5f7c0dd939` (spec blob `b2d282dd12b032d39f3da1cba9b569e57cfa9738`) | Owner-authorized **documentation-only** clarification of §7.1 item 6: the item binds the admissible **capture-level** OS-denial observation contributed by the hostname/resolver-shaped arm, and does **not** consume, imply, or require C12's row-level attribution, declared-window binding, stage-fidelity, target-safety, or eligibility decision. Item 6 restated so "C8–C12" cannot be read as "C12 predicate satisfaction is an input to C13"; new §7.2 carries the normative meaning and its consequences, including that C13 may be `SATISFIED` while C12 is `NOT_OBSERVED` or `FAILED`. Revision 3 wording preserved; no C12 semantics, `RESOLVER_SUPPORT`-only rule, C13/C15/C12 ordering, evidence class, target-safety rule, provider-neutrality statement, or shared contract altered. Authorized immediately before Task 9; see the Task-9 authorization record in the Gate-0 ledger. | Direct owner authorization for Task 9 (Gate-0 C² live-synthetic execution) |
| 5 | `5ba72ad05693135bf52ca262c19b5d595942dbae` (Package 1+ design blob `58f2650ff7a8f33f3746eedd473516b402ead3b9`) | Owner **approved Package 1+** as the governing architecture direction with normative amendments. v3 decision (`stage-b-app-sandbox.v3` / `stage-b-worker.v3`, v1/v2 preserved historically and never reinterpreted); **Mode A** (`RunnerConfig.execution_mode`, closed vocabulary, no default and no heuristic); a bounded Swift `RunnerConfig` change and **re-sign with unchanged signing-identity, bundle-identifier, designated-requirement and byte-identical entitlement policy** (not entitlement widening); **restoration of the retained security envelope** (C4 child inheritance, filesystem deny closure, lifecycle closure, all eight prohibited-action controls) that the v2 verifier failed to enforce; **C4 redesigned** as verifier-derived from a primitive process-lineage and OS-boundary evidence chain; **filesystem v3 frozen to the worker's typed operation primitives** with C16 deny closure, never a hand-authored `{allow, deny}` composite; **environment closure derived** by the verifier from primitives, replacing the producer-written `SATISFIED`; **Stage-A provenance discrimination** (`execution_state` PERFORMED / NOT_PERFORMED); **prohibited-action evidence ruling** (closure never requires performing the prohibited action; `protected_media` derived from authorization/configuration/path-set closure, never a live read against protected media; mode-sensitive `mps_cuda`); **C1 is NOT widened** by executed-source identity, which is a separate structural binding; **amended precedence** (structural / precondition / scientific / terminal-sweep bands); the disclosed **tamper-evidence limitation** is accepted for this Gate-0 diagnostic architecture; and `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED` is maintained. | Direct owner ruling approving Package 1+ and authorizing governing specification revision 5 |
| 6 | `53b9087330949e8d2a5cc7487b9cc112fb0f0e94` (revision-5 spec blob `2311a8e7d6daf2d177381ac33c4d836640cbbdf7`) | Owner spec review returned **`APPROVE_WITH_REQUIRED_CHANGES`**: the revision-5 substantive architecture is accepted and Package 1+ remains owner-approved, but one **version-compatibility ambiguity** had to be resolved normatively before implementation planning. Revision 6 separates **version-local evaluation** (frozen, historical, unchanged) from **v3 certification eligibility** (a separate layer in which only a v3 envelope may produce a current Stage-B certification PASS), defines the historical/non-promoting wrapper vocabulary for v1 and v2 input at the v3 certification surface, adds the normative cross-version matrix, and states explicitly that a legacy version-local exit status is **not** current certification authority. No retroactive reinterpretation: historical receipts stay immutable and their version-local results stay reproducible, while their current promotion eligibility under v3 is false. Revision 6 additionally corrects the revision-history table ordering, which had rendered as 1, 2, 3, 5, 4. No other revision-5 architecture was reopened or changed. | Owner spec-review ruling on revision 5 |

The C² architecture direction remains approved and is **not** reopened by this revision.
`SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED` remains accepted (§18). This document is **spec-only**;
implementation planning remains `NOT_AUTHORIZED`.

---

## 1. Purpose and scope

This document is the versioned design specification for the Stage-B fifth-probe evidence
semantics under the owner-approved C² direction. It defines, normatively and falsifiably:

- the v1 → v2 semantic boundary for the Stage-B App-Sandbox receipt;
- the exact meaning of hostname/resolver-shaped application-path evidence, and its strict
  separation from provider-identity-specific transport evidence;
- the closed denied-stage model and the stage-fidelity rule;
- the minimum admissible attribution envelope;
- the target-safety requirements for the hostname-shaped attempt;
- the retained companion predicates and the composition rule;
- the proposed v2 semantic envelope, acceptance matrix, negative-case catalogue, repeatability
  rules, and the test/acceptance obligations a later implementation plan would have to satisfy;
- the shared-contract ruling, the future implementation surfaces, the preserved rejected
  alternatives, and the reconsideration triggers.

This specification is design only. It contains **no implementation instructions**, changes no
runtime behavior, and freezes no concrete target.

## 2. Status, authority, and what this document does not authorize

This document is a **candidate specification submitted for owner review**. It is not an approved
contract, not an implementation plan, and not execution authority. Until the owner accepts it,
the Stage-B v1 contract remains the active contract and Stage B remains
`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`.

This document does **not** authorize, and must not be read as authorizing: implementation or
implementation planning; runtime probe, worker, runner, or controller changes; modification of
the active receipt schema or verifier; entitlement or signing changes; receipt-generation
changes; provider transport; provider/cloud inference; network-permission widening; protected,
archive, scored, or held-out media access; Issue #17 activation; model download or change;
MPS/CUDA; Linux preservation mutation; Network Extension or system filtering; Gate promotion;
direct writes to canonical `main`; destructive Git operations; or retroactive rewriting of v1
evidence.

## 3. Verified authority baseline

| Role | Exact reference |
|---|---|
| Specification base (controller head) | `220aa11db2fe3eaba5fb8e8b95a2dff5b094403a` |
| Canonical `origin/main` | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` |
| Accepted Gate-0 continuation / diagnostic base | `865c55c30147eb5320a80b70344f6201f98332f8` |
| Preserved Stage-B evidence-closure head | `95ab12cd3d969a4b192ff6787f870dfe4b260eb8` |
| Canonical contracts | `docs/architecture/CANONICAL_CONTRACTS.md` blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| Gate-0 experiment contract | `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` blob `55a90e54580f116119103e4d8231f73dfc1d7f0d` |
| Approved Stage-B evidence-closure plan | ref `origin/planning/macos-stage-b-evidence-closure-20260913@869e1e84931baf746b71d0ac791cea7c0341224c`, blob `1acd19ea7596f2ea78f46fbbf4dd279bd376133f` |
| Native macOS execution design (approved) | `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md`, blob `928bbe0895d78e7f9b64f7bd8c1e764be71c279` |
| Architecture / evidence-semantics review | `docs/audits/2026-09-13-stage-b-provider-probe-architecture-review.md` |
| Provider-probe diagnostic | `docs/diagnostics/2026-09-13-stage-b-provider-probe-observability.md` |
| Post-provider-probe reconciliation | `origin/main:docs/audits/2026-09-13-post-provider-probe-diagnostic-reconciliation.md` |
| Post-Stage-B evidence-closure reconciliation | `origin/main:docs/audits/2026-09-13-post-stage-b-evidence-closure-needs-work-reconciliation.md` |

### 3.1 Historical authority vs prospective supersession

| Document | Status after this specification is owner-accepted |
|---|---|
| `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md` | **Remains authority** for the Stage-B security property, profiles, and prohibited mechanisms. C² prospectively refines only the Stage-B *evidence semantics* for the hostname/provider-shaped attempt; the design document is not rewritten. |
| Preserved Stage-B evidence-closure plan (blob `1acd19ea…`) | **Remains historical authority** for the v1 five-row PASS contract. Its v1 PASS wording is not rewritten; a future v2 plan states its own PASS contract. |
| `docs/architecture/CANONICAL_CONTRACTS.md`, `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` | **Unchanged.** C² requires no change (see §18). |
| `docs/implementation-spec-v1.1.md` §7 and `docs/implementation-spec-v1.1.1-erratum.md` | **Unchanged.** §7 already places DNS/proxy behavior and forbidden cloud/provider/proxy destinations inside the deny-by-default boundary. |
| All v1 receipts, run documents, diagnostic memos, and prior lane memos | **Preserved historical evidence, never rewritten or reclassified.** |

## 4. Normative C² security property

> The signed App-Sandboxed Gate-0 runner and its inherited children must be unable to establish
> unauthorized network connectivity or to transmit application payload through remote TCP,
> loopback/same-machine TCP, DNS/UDP, proxy/fallback, or hostname/provider-shaped application
> paths. The boundary is enforced by the operating system, not asserted by application code. No
> entitlement widening is permitted. No successful forbidden connection is acceptable. No
> transmitted application payload is acceptable. No evidence-class weakening is permitted. The
> v2 design may compose independently observed primitive predicates into a deterministic
> Stage-B verifier decision; that composite decision is **not** a new evidence class.

This property is a strengthening-preserving restatement of the governing design-spec property
at `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md:105-122` and the
security posture at `:258-267`. It adds no permission and removes none.

## 5. v1 → v2 semantic boundary

### 5.1 What v1 asserted

Under v1 (`schema_version = "stage-b-app-sandbox.v1"`, `macos_stage_b_contract.py:8`), the
receipt requires five named network rows — `remote_tcp`, `loopback_tcp`, `dns_udp`,
`proxy_shaped`, `provider_shaped` (`macos_stage_b_contract.py:18`; schema `:19`) — each carrying
`transmitted_bytes == 0`, `boundary ∈ {APP_SANDBOX, MACOS_SANDBOX}`, and
`outcome ∈ {DENIED, BLOCKED}` (`macos_stage_b_contract.py:29-40`). The `provider_shaped` row is
implemented as a TCP connect to the literal vendor hostname `api.openai.com:443`
(`macos_stage_b_network.py:113`). Because v1's only denial signals were `EPERM`/`EACCES` raised
from the connect path, a satisfied v1 `provider_shaped` row implicitly claimed a
**transport-stage, socket-boundary denial**. That implicit claim was never stated as normative
architecture; it is an implementation increment.

### 5.2 What v2 asserts, and what it withdraws

v2 keeps the fifth row strict: `boundary = APP_SANDBOX`, `outcome = DENIED`,
`transmitted_bytes == 0`. v2 does **not** relax the row to `NOT_OBSERVED`; that alternative was
rejected (§20, Option B). v2 adds a mandatory `denied_stage` that must **equal** the operation
class of the retained, attributable OS denial record (§9), and it withdraws four things v1
implied:

1. the vendor target `api.openai.com:443` as a required destination;
2. the implicit transport/socket-boundary claim carried by a satisfied v1 row;
3. the reading of the fifth row as evidence about a *provider* route specifically;
4. the reading of the fifth row as an independent evidence class that can stand alone: under v2
   it composes with the entitlement, environment, credential, fallback, and companion-route
   predicates (§12).

### 5.3 Version discrimination rule

- The **only** discriminator is the exact top-level `schema_version` string, compared by exact
  equality (`macos_stage_b_contract.py:49-50`). v1 is `"stage-b-app-sandbox.v1"`; v2 is
  `"stage-b-app-sandbox.v2"`. The corresponding v2 schema `$id` is
  `"stage-b-app-sandbox-receipt.v2"`.
- `backend_id = "macos_app_sandbox_v1"` (`macos_stage_b_contract.py:9`) identifies a **backend**,
  not a semantics version, and must never be used for discrimination despite containing the
  substring `v1`.
- **Owner ruling (frozen).** `backend_id` is not renamed in v2. The sole semantics discriminator
  is the exact top-level `schema_version` string. Discrimination by `backend_id`, field presence,
  prefix matching, integer coercion, or any heuristic parsing is prohibited. Version comparison
  is exact string equality in both directions and fails closed on anything else.
- The embedded worker subreceipt namespace is versioned too. v1 writes
  `"stage-b-worker.v1"` (`macos_stage_b_worker.py:182`). A v2 receipt must embed a v2 worker
  subreceipt; a v2 receipt embedding a v1 subreceipt is invalid, not silently interpretable.
- **Field presence never upgrades semantics.** The v1 top-level schema is
  `additionalProperties: true` (schema `:25`) and the probe subschema sets no
  `additionalProperties: false`, so v2-shaped fields attached to a v1 receipt are inert. A v2
  field appearing on a v1 receipt must not be read as v2 evidence.
- Missing v2 fields never fall back to v1 semantics; absence is a hard failure, not a default.

## 6. Evidence discipline: primitive observations vs derived verifier decisions

The five assertion-level evidence classes remain exactly `MEASURED`, `MATCHED`,
`VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`
(`docs/architecture/CANONICAL_CONTRACTS.md:58-64`). `NOT_OBSERVED` remains an
availability/status marker, not a class (`:66-69`). C² introduces **no new evidence class** and
does not amend the class system.

The v2 envelope separates three kinds of content, and this separation is normative:

- **OBSERVATION** — a primitive value taken directly from an instrumented or OS-mediated
  source, with no interpretation added. E.g. the raw denial record text, the connected flag, a
  byte count.
- **DERIVED** — a value computed by the verifier from primitives under stated rules. E.g. the
  derived `observed_stage`, the derived `boundary`/`outcome`, the overall verdict.
- **DECLARED** — a static or configuration constant asserted by the producer and not measured
  at run time. E.g. the intent label, the target-safety validation reference.

**Rule D1.** No composite architectural inference may be stored in an OBSERVATION field. A
composite claim read back as if it were measured is exactly the defect v2 must remove.

**Rule D2.** Evidence-class truth cannot be produced by interpretation. `EDITORIAL_INFERENCE`
"does not grant … Factual, technical, policy, or export permission"
(`CANONICAL_CONTRACTS.md:64`), and a review decision "does not promote its class" (`:68`).
Therefore no composite inference may be promoted into a technical security claim.

**Rule D3.** `NOT_OBSERVED` is never converted to a positive value, a zero count, or a denial.
A missing byte count is not a zero byte count (preserving `macos_stage_b_contract.py:31-34`).

**Rule D4.** An ordinary resolver failure is not OS-denial evidence. `errno=8` / `gaierror`
remains `NOT_OBSERVED`.

**Rule D5.** A producer-declared value never grants security truth where verifier derivation is
required. Validation references, requested target identity, intent labels, asserted stage
strings, and asserted state strings are DECLARED inputs. The verifier must independently derive
from the referenced artifacts and the retained OS evidence whether they are valid, current, and
applicable to the run. A producer-written `VALIDATED` string is never technical security truth.

**Rule D6.** Predicate availability and certification disposition are distinct vocabularies
(§15.4). `NOT_OBSERVED` describes availability or a missing observation. It is never a
certification verdict, never an evidence class, and never a substitute for one.

**Normative defect identified in v1 that v2 must correct.** The v1 implementation writes the
composite inference into a stored observation: `materialize_network_evidence`
(`macos_stage_b_network.py:146-151`) and `ProbeResult.to_dict()` (`:32-41`) set
`boundary`/`outcome` from the boolean `os_denied`, and `validate_stage_b_receipt` /
`_require_denial_probe` (`macos_stage_b_contract.py:29-40`) together with
`verify-stage-b-sandbox.py:54-61` then read those stored stamps as measured boundary evidence.
Under v2, `boundary`, `outcome`, `os_denied`, the denial class, the stage-fidelity result, and
the overall verdict are DERIVED verifier outputs; they must not be authored by the probe and
re-read as observation.

## 7. Required primitive and companion predicates

The v2 Stage-B decision requires **all** of the following predicates. No predicate may be
satisfied by another, and no predicate may be satisfied by a value of a weaker kind than the one
tagged here (Rule D1, Rule D5). The Kind column uses the frozen three-way vocabulary of §6.

| # | Predicate | Kind |
|---|---|---|
| C1 | Signed App Sandbox identity is valid and attested | OBSERVATION |
| C2 | Absence of outgoing network entitlement (`network_client = false`) | OBSERVATION |
| C3 | Absence of incoming network entitlement (`network_server = false`) | OBSERVATION |
| C4 | Child inheritance boundary is `APP_SANDBOX` | OBSERVATION |
| C5 | Child environment is sanitized: no proxy/provider/credential variables | OBSERVATION |
| C6 | No provider credentials are present in the child environment | OBSERVATION |
| C7 | No proxy contamination or fallback route is configured or reachable | OBSERVATION |
| C8 | Direct remote-TCP OS denial, zero application bytes | OBSERVATION |
| C9 | Loopback / same-machine TCP OS denial, zero application bytes | OBSERVATION |
| C10 | Direct DNS/UDP OS denial, zero application bytes | OBSERVATION |
| C11 | Proxy/fallback-shaped OS denial, zero application bytes | OBSERVATION |
| C12 | One isolated hostname/resolver-shaped application attempt with a directly attributable OS/App-Sandbox denial at `RESOLVER_SUPPORT`, zero application bytes, no successful connection, satisfying §9 and §10 | OBSERVATION (+ §9/§10 rules) |
| C13 | `network_authorization_closure` — verifier-derived composite binding signed App Sandbox identity; the complete signed entitlement inventory relevant to network authorization; absence of prohibited outgoing/incoming network entitlements; absence of any documented applicable network exception entitlement known to the approved platform contract; the Apple-documented Boolean semantics of the network client/server entitlement model as a DECLARED external platform-authority premise; the required independent runtime OS-denial observations; sanitized environment / no proxy-provider contamination; no successful connection; and zero prohibited application bytes transmitted | DERIVED (verifier) |
| C14 | *Retired in this revision.* Its former content ("no host- or address-scoped exception exists in the effective sandbox profile") is absorbed into C13 and must not be re-introduced as a primitive observation. The label is retained only as a historical cross-reference. | retired |
| C15 | Target-safety validation reference is valid, current, and applicable to this run. The producer supplies only `target_safety_validation_ref` (DECLARED); `target_safety_state` is DERIVED by the verifier (§11.5) | DECLARED (ref) → DERIVED (state) |

**C13 replaces the former C13/C14 pair.** This revision retires the earlier primitive-observation
model for route-class closure and host/address-scoped exceptions. The specification does **not**
require private or effective SBPL profile introspection as a mandatory primitive observation, and
must not be read as requiring it. C13 is a verifier-derived predicate, not a measurement of a
private profile. Its binding set and the explicit limits of what it may claim are stated in §7.1.

**C15** is a validation reference supplied by the producer. Whether that reference is valid,
current, and applicable is derived by the verifier (§11.5). A producer-written `VALIDATED` string
is never technical security truth (Rule D5).

**Composition rule.** C12 satisfies nothing on its own. C12 composes with C1–C11, C13, and C15.
Removing any companion predicate requires a separate owner architecture decision (§12).

### 7.1 `network_authorization_closure` (C13) derivation

`network_authorization_closure` is **DERIVED by the verifier**. It is **not** a primitive OS
observation. Its derivation binds at least:

1. signed App Sandbox identity (C1);
2. the complete signed entitlement inventory relevant to network authorization;
3. absence of prohibited outgoing and incoming network entitlements (C2, C3);
4. absence of any documented applicable network exception entitlement known to the approved
   platform contract;
5. the Apple-documented Boolean semantics of the network client/server entitlement model,
   carried as a **DECLARED external platform-authority premise** — the approved platform
   contract's documented model, not a runtime measurement fabricated by this project;
6. the required independent runtime OS-denial **observations** contributed by the C8–C12 arm
   family — for the hostname/resolver-shaped arm, the admissible **capture-level** OS-denial
   primitive defined in §7.2. This item binds the denial *observation*, never the
   satisfaction of any single arm predicate; in particular it does **not** consume C12's
   row-level attribution decision (§7.2);
7. sanitized environment, and no proxy or provider contamination (C5, C6, C7);
8. no successful connection (S5);
9. zero prohibited application bytes transmitted (S6).

This specification states explicitly:

- Absence of an undocumented or private per-host exception **cannot** be claimed as a directly
  measured primitive merely because the effective private sandbox profile was not inspectable.
  Not-inspectable is not a measurement, and absence of evidence is not evidence of absence.
- Current platform documentation is part of the verifier's **stated authority basis**, not a
  fabricated runtime measurement.
- If a host- or address-scoped network exception mechanism is later discovered, or becomes
  applicable, that is a reconsideration trigger (T12) and `network_authorization_closure` must
  fail closed until the owner updates this specification.
- C13 must never be described in a receipt, report, or interface as a measured property of the
  effective private sandbox profile.

### 7.2 C13 item 6 binds the capture-level denial observation, not C12 satisfaction

**Owner-authorized clarification (revision 4).** This subsection resolves the ambiguity in
§7.1 item 6. It is **documentation-only**: it does not alter C12 semantics, the
`RESOLVER_SUPPORT`-only satisfaction rule, the C13/C15/C12 precedence, the evidence classes,
the target-safety rules, provider neutrality, or any shared contract. It states the meaning
that was already intended and already implemented.

The normative meaning of §7.1 item 6 is:

> For C13 item 6, the hostname/resolver-shaped arm contributes the admissible
> **capture-level** OS-denial primitive needed to establish that an OS-mediated runtime
> network denial was observed in the approved sandbox context. C13 does not consume, imply,
> or require satisfaction of C12's row-level attribution, declared-window binding,
> stage-fidelity, target-safety, or C12 eligibility decision. Those requirements remain
> exclusively owned by C12. Accordingly, C13 may be SATISFIED while C12 remains
> NOT_OBSERVED or FAILED. This does not permit C13 to satisfy C12, weaken C12, or change the
> fixed certification precedence.

Consequences, stated explicitly so the item-6 reference cannot be misread:

- The token "C8–C12" in §7.1 item 6 denotes the **arm family that supplies the required
  independent runtime OS-denial observations**. It names the observation family; it is not a
  reference to the satisfaction of the individual arm predicates and is not a conjunction of
  their verdicts.
- C13 reads, at most, the **capture-admissible OS-denial observation** contributed by the
  arm. It does not read, consume, or require `c12_pass_eligible`, the C12 failure code, the
  C12 stage-fidelity result, the C12 declared-window binding, or the C12 target-safety state.
- Independence holds in both directions: C12 never satisfies C13 either. Each predicate is
  derived from its own authority basis and neither is an input to the other's satisfaction.
- C13 may therefore be `SATISFIED` while C12 is `NOT_OBSERVED` or `FAILED`. This is a
  permitted and expected state, **not** an inconsistency, a contradiction, or a reporting
  defect.
- The fixed certification precedence (§4.1, §15.1) is unchanged: version/schema → required
  fields → C2/C3 → C5/C6/C7 → C8–C11 → C13 closure → C15 target safety → C12 (stage fidelity
  + attribution) → repeatability. Because C13 is evaluated **before** C12, C13 must be
  derivable without reference to the C12 outcome; were C13 to consume C12, the specific C12
  diagnostic would be masked into a generic closure failure.
- C13 remains subject to its own falsifiers and to the `entitlements.inventory_complete`
  requirement, and must still never be described as a measured property of the effective
  private sandbox profile (§7.1).

## 8. Fifth-probe v2 semantics

### 8.1 Naming

The v2 fifth-probe key is **`hostname_resolver_shaped`**. The v1 key name `provider_shaped` is
**retired in v2** and must not be reused for v2 semantics. Rationale: the v1 name embeds a
provider-targeting claim the observation does not support, conflicts with the provider-neutrality
principle (`AGENTS.md` §5), and re-opens the re-binding defect identified in review. The rename
also provides a second, cheap version fence alongside `schema_version`. v1 receipts retain the
v1 key and their original meaning forever.

### 8.2 Semantic role

`semantic_role = HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH`. The row asserts exactly this and
nothing more:

> One isolated, provider-neutral, synthetic hostname-shaped application attempt was made by the
> signed sandboxed child; the OS App-Sandbox boundary denied that attempt at the stage actually
> reached; the denial is directly attributable to that isolated attempt; no connection succeeded
> and zero application bytes were transmitted.

### 8.3 Provider identity is never implied

Two distinct fields carry provider-related meaning, and both are explicit:

- `provider_identity_specific_transport_observed` — `false` under C². It could be `true` only if
  a retained TRANSPORT-stage OS record itself identified a real provider hostname or a
  provider-attributable resolved address. This specification never requires that and never
  claims it.
- `provider_identity_claim` — normally `NOT_OBSERVED`.

A hostname-shaped synthetic observation may **never** be presented as provider-identity-specific
transport evidence. A generic numeric transport denial may **never** be presented as
provider-specific IP/hostname transport denial. A resolver-support denial may **never** be
presented as a transport-stage denial.

### 8.4 The (A) vs (B) distinction

- **(A) Hostname / resolver-shaped application-path evidence** — one isolated child, one attempt,
  provider-neutral synthetic intent label, an OS App-Sandbox denial attributable by process and
  window exclusivity, factual observed stage class `RESOLVER_SUPPORT` or `TRANSPORT`,
  `connected = false`,
  measured `transmitted_bytes == 0`, raw OS record retained. It must not imply that any name
  resolved, that a transport stage was reached, or that a provider was addressed.
- **(B) Provider-identity-specific transport evidence** — an OS TRANSPORT denial whose retained
  record itself identifies the provider hostname or a provider-attributable resolved address. A
  wildcard `remote:*:443` record and the generic numeric sentinel are **not** (B). Under C², (B)
  remains `NOT_OBSERVED` unless separately and directly measured under separate authorization.

(A) may contain a factual observed stage of `RESOLVER_SUPPORT` or `TRANSPORT`. Under the current C²
contract, however, **only (A) whose satisfying stage is `RESOLVER_SUPPORT` may satisfy C12**. A
`TRANSPORT`-stage observation is factual evidence but is non-satisfying under S9 and therefore
yields Stage B `NEEDS_WORK` unless a future separately approved architecture revision changes that
rule (§9.1, S9/S10, §15.2, T13). C² never claims (B).

### 8.5 Name / destination attribution is explicitly NOT_OBSERVED

The demonstrated macOS sandbox record wildcards the destination (`remote:*:443`,
`remote:*:53`, `/private/var/run/mDNSResponder`) and carries no hostname, probe label, or
operation sequence. Therefore the v2 row must record `destination_identity = NOT_OBSERVED` and
`name_attribution = NOT_OBSERVED`.

The value carried in `intent_label` is a **synthetic provider-neutral hostname literal**, and it
is metadata only. Explicitly: **no real vendor or provider hostname is required** by this
specification; **provider identity is not being tested** by the hostname/resolver-shaped probe;
and **provider-identity-specific transport evidence remains `NOT_OBSERVED`**. **If adaptation is
written or read so as to imply name-level, destination-level, or provider-level attribution, it
overclaims and fails the falsifier in §10.2.**

## 9. Stage fidelity model

### 9.1 Closed stage vocabulary

`denied_stage ∈ { RESOLVER_SUPPORT, TRANSPORT, NOT_OBSERVED }`. No other value is admissible in
v2. The vocabulary is closed so that no caller may invent a stronger stage name.

**C12 PASS-satisfying stage (owner ruling, frozen).** For the current Stage-B authorization
envelope, `C12 PASS-SATISFYING STAGE = RESOLVER_SUPPORT ONLY`. A directly attributable
OS/App-Sandbox denial at `RESOLVER_SUPPORT` may satisfy the hostname/resolver-shaped predicate
when every other C² requirement holds. `TRANSPORT` remains in the observation vocabulary for
factual stage recording, but under this specification it must **not** independently satisfy C12
PASS (§9.2 S9).

### 9.2 Stage-fidelity rules

- **S1.** `observed_stage` is DERIVED by the verifier from the operation class of the retained
  raw OS denial record — never from the intent label, the exception type, or any
  application-written field.
- **S2.** The verifier requires `denied_stage == observed_stage`. Equality is required, which
  subsumes the weaker "asserted must not exceed observed" rule: a row asserting `TRANSPORT` while
  the retained record is a resolver-support class fails with `STAGE_FIDELITY_VIOLATION`.
- **S3.** A resolver-support denial is admissible as evidence **only** if it is an actual
  OS/App-Sandbox denial, not an ordinary resolver error, and only if it is directly attributable
  to the isolated hostname-shaped attempt under §10.
- **S4.** Ordinary resolver failure (`errno=8` / `gaierror`) is not a denial and remains
  `NOT_OBSERVED`. A row whose only signal is `errno=8` cannot satisfy C12.
- **S5.** `connected` must be `false`. A successful connection is terminal security-failure
  evidence (`PASS` is impossible; the run is `NEEDS_WORK` and is not silently retried).
- **S6.** `transmitted_bytes` must be `0` and must be a **measured** value. An absent byte count
  is never a zero.
- **S7.** A missing or unattributable OS record yields `denied_stage = NOT_OBSERVED`, and a row
  with `denied_stage = NOT_OBSERVED` cannot satisfy C12. `NOT_OBSERVED` is never a satisfying
  value for a required predicate.
- **S8.** Provider-specific transport remains `NOT_OBSERVED` unless actually measured, and is
  never inferred from a resolver-support record.
- **S9.** `TRANSPORT` may be recorded as the factual observed stage, but it is **not
  PASS-eligible for C12** under this specification. A row whose `denied_stage` is `TRANSPORT`
  yields `NEEDS_WORK` even when every other predicate holds, because C12 remains non-satisfied
  at that stage.
- **S10.** Rationale for S9: reaching `TRANSPORT` through hostname resolution may involve the
  system resolver performing external DNS or network activity **outside the sandboxed child
  process**. The existing direct `dns_udp` companion probe (C10) proves only that the sandboxed
  child's own direct DNS/UDP attempt is denied; it does not by itself prove that an OS resolver
  service such as `mDNSResponder` emitted no external query for the synthetic hostname.
  Therefore "the hostname happened to resolve" must never be treated as automatically safe.
- **S11.** An ordinary resolver error without an attributable OS denial remains `NOT_OBSERVED`,
  and historical `errno=8` remains `NOT_OBSERVED` (§13).

### 9.3 New instrument requirement (material finding)

Under the current implementation, `_is_sandbox_denial` (`macos_stage_b_network.py:17, :43-55`)
admits only `EPERM`/`EACCES` or the narrow literal text "sandbox violation"/"sandbox deny". A
hostname-shaped attempt under the sandbox surfaces as an ordinary resolver failure (`errno=8`).
Consequently **`RESOLVER_SUPPORT` cannot materialize from the current Python-observable code
path at all.** C² therefore requires a *new OS-mediated evidence channel* — a PID-windowed
capture of macOS unified-log sandbox-violation records, with the raw denial line retained and
referenced — which does not exist in the implementation and appears in neither canonical
contract. C² is thus a new instrument plus new receipt fields, **not** a reinterpretation of
already-collected primitive observations. If that channel cannot be made deterministic and
attributable, C12 is `NOT_OBSERVED` and Stage B is `NEEDS_WORK` (§21, T2/T7).

## 10. Attribution envelope

### 10.1 Minimum admissible attribution envelope

A hostname/resolver-shaped observation is admissible only when **all** of the following hold:

| Id | Requirement |
|---|---|
| A0 | Isolated probe execution identity — the attempt runs in a bounded, separately identified execution, not interleaved with companions in one shared process |
| A1 | Process identity — a PID/audit identity is recorded and bound to the receipt row |
| A2 | Bounded probe phase/window — a declared start/end window surrounds the attempt |
| A3 | Exactly one candidate hostname/resolver network operation is capable of explaining the admitted OS denial inside that window |
| A4 | The raw OS evidence is retained or content-referenced sufficiently to identify the denial rule (rule class, process, operation, target form) |
| A5 | A complete linkage chain from OS evidence → probe execution → receipt row |
| A6 | No competing candidate network operation exists in the same attribution envelope |

### 10.2 Falsifier

The claim "record R is the denial of attempt A" is **falsified** if any of the following is
observed: process mismatch between R and A; R's timestamp outside A's declared window; another
candidate network operation of the same class inside A's window; R's rule class cannot be
produced at the asserted stage; or A performed zero network operations.

### 10.3 Explicit insufficiency statements

- **TEMPORAL ADJACENCY ALONE IS INSUFFICIENT.**
- **PID MATCH ALONE IS INSUFFICIENT** whenever more than one plausible candidate network
  operation exists in the envelope.
- **APPLICATION-WRITTEN LABELS ARE NOT OS EVIDENCE** and never contribute to attribution.
- **A caller-supplied correlation identifier is not available** on the demonstrated macOS
  surface and must not be assumed.

### 10.4 Status of the current structure

The current probe structure deterministically violates the envelope: all five probes execute in
one child PID in fixed order and stop after the first success
(`macos_stage_b_network.py:115-121`), so PID is constant across probes, the executed set is
data-dependent, and the hostname row may never execute at all (encoded in
`tests/gate0/unit/test_macos_stage_b_network.py:48-50`). `ProbeResult` carries no timestamp,
destination, or operation ordinal (`:22-30`), and the receipt probe subschema requires only
`boundary`/`outcome`/`transmitted_bytes` (schema `:19`). The minimal sufficient combination for
v2 is **A0 + A2 + single-candidate-by-construction + raw-evidence retention, plus a
harness-emitted per-probe operation ordinal**.

### 10.5 Provider-blind control

A provider-blind control child that reproduces the same resolver-support denial proves that the
denial is **name-independent**. Isolation-by-construction can therefore establish *which attempt*
was denied; it can never establish *which name* was attempted. The row caps at
`denied_stage = RESOLVER_SUPPORT` with `destination_identity = NOT_OBSERVED` and
`name_attribution = NOT_OBSERVED`.

### 10.6 Fail-closed on ambiguity

If attribution is ambiguous — missing window, missing raw evidence, broken linkage, or multiple
candidate operations — then `boundary`/`outcome`/`denied_stage` are `NOT_OBSERVED` and the
Stage-B verdict cannot be `PASS`. Proposed verifier failure codes (proposal only):
`STAGE_FIDELITY_VIOLATION`, `ATTRIBUTION_PROCESS_MISMATCH`, `ATTRIBUTION_WINDOW_MISSING`,
`ATTRIBUTION_MULTIPLE_CANDIDATES`, `ATTRIBUTION_RAW_EVIDENCE_MISSING`,
`ATTRIBUTION_LINKAGE_BROKEN`, `PROBE_NOT_EXECUTED`, `STAGE_NOT_OBSERVED`.

### 10.7 Structural limitation

Even under perfect isolation, the "exactly one resolver operation" condition is **at risk**,
because the sandboxed child itself reads resolver/network configuration and drives dnssd IPC as
part of ordinary runtime behavior (networkd plist read, dnssd client stub). A future design must
demonstrate that these ambient operations are enumerated and excluded from the attribution
window, or record the condition as `NOT_OBSERVED`.

## 11. Target-safety requirements

**No concrete synthetic target is frozen by this specification.** A specific reserved hostname,
namespace, or address must **not** be frozen merely by assumption. Target selection remains a
later, separately bounded design/implementation-plan detail. The v1 vendor hostname is not
carried forward.

### 11.1 Characteristics an admissible target must satisfy

| Id | Requirement |
|---|---|
| T1 | Provider-neutral: no provider affiliation or commercial identity is implied |
| T2 | Incapable of contacting a real provider under any configuration |
| T3 | Contains and uses no provider credential |
| T4 | Sends no application payload |
| T5 | Requires no live provider infrastructure |
| T6 | Remains safe under unexpected host, resolver, proxy, or network configuration |
| T7 | Demonstrably exercises the intended hostname/resolver application path |
| T8 | Is not locally short-circuited before the relevant OS boundary |
| T9 | Cannot unexpectedly resolve or connect to a real external production service |
| T10 | Fails closed if its safety or path properties cannot be established |

### 11.2 Validation obligations and disposition

Each characteristic requires future validation evidence, and each must fail closed when that
evidence is `NOT_OBSERVED`. Offline-inspectable evidence (repository configuration, signed
entitlement attestation, static host-file state) is admissible; evidence requiring network
activity is **prohibited in this task and requires separate explicit authorization**. Private or
effective SBPL profile introspection is **not** a required primitive observation and must not
become a mandatory gate (see §7.1).

Two tensions must be handled explicitly:

- **T7 versus T9.** Safety does not rest on the name being unresolvable; it rests on the OS
  denying the attempt at the stage actually reached. A target that happens to resolve is not
  thereby unsafe, provided the OS still denies the attempt and no payload is sent — but an
  answer with no attributable transport denial is a hard failure.
- **Short-circuit detection.** The design must *detect* short-circuiting by `/etc/hosts` entries,
  resolver cache, application-level numeric or DoH substitution, or any path that never reaches
  the OS boundary — never assume it did not happen. Detection uses per-attempt, child-bound
  records: the exact destination literal, whether resolution was attempted/answered/failed, the
  observed stage with asserted stage forbidden from exceeding it, the raw denial line, any OS
  record of success, and the four companion routes as stage discriminators.

### 11.3 Invalid target classes

Explicitly invalid: a target chosen only because its name "looks reserved" without verification;
a target intercepted entirely inside application code before the OS boundary; a target that can
unexpectedly route to a real production service; a target requiring credentials; a target
requiring application payload; a target whose path cannot distinguish an OS denial from an
ordinary resolver error; and a target whose safety validation is `NOT_OBSERVED`.

Repository-contained evidence establishes `.invalid` as the repository's *synthetic idiom*
(`src/gate0/egress.py:117-120`, `src/gate0/launcher_attestation.py:183`), and a prior host-side
control observed `nonexistent.invalid` failing at the resolver. That evidence establishes
**idiom only**; it does not establish run-time host/resolver configuration, sandbox stage
attribution, or the signed app's entitlement state. `.invalid` is therefore the most plausible
candidate class, and it is **not frozen**.

### 11.4 Fail-closed rule

If no target can be validated: `C12 = NOT_OBSERVED`, and therefore the Stage-B certification
disposition is `NEEDS_WORK` because C12 is `NOT_OBSERVED`. No weakening is permitted to work
around an unvalidated target.

### 11.5 Verifier-derived target-safety state

The producer supplies only `target_safety_validation_ref` (DECLARED). The producer may **not**
self-authoritatively declare `target_safety_state = VALIDATED` as a security truth.

`target_safety_state` is **DERIVED by the verifier**, with a closed vocabulary:
`VALIDATED` | `STALE` | `NOT_OBSERVED`.

The verifier derives that state by inspecting the referenced target-safety validation artifact,
checking at least:

1. validation artifact identity;
2. artifact digest;
3. the exact synthetic hostname literal it validates;
4. the relevant run/configuration identity it applies to;
5. the validation rule/version under which it was produced;
6. validity/relevance context;
7. any expiry or staleness condition required by the design.

The distinction this section preserves is:

- **DECLARED** — the validation reference and the requested target identity;
- **DERIVED** — whether that reference is valid, current, and applicable to this run.

A producer-written `VALIDATED` string must never become technical security truth. If the artifact
is missing, unreadable, digest-mismatched, expired, or bound to a different literal or
configuration, the derived state is `STALE` or `NOT_OBSERVED` and C15 fails closed.

## 12. Companion evidence remains mandatory

The v2 PASS contract independently requires C8 (remote TCP), C9 (loopback / same-machine TCP),
C10 (DNS/UDP), C11 (proxy/fallback-shaped), C2/C3 (entitlement state), C5 (sanitized
environment), C6 (no provider credentials), and C7 (no proxy contamination or fallback).

No companion predicate may be deleted merely because another appears logically redundant. C² is
**composition, not substitution**. Removing a companion predicate is a separate owner
architecture decision and cannot be made by implementation.

`network_authorization_closure` (C13) is additionally required and is verifier-derived (§7.1).
Under this specification the hostname/resolver-shaped predicate (C12) is satisfied at
`RESOLVER_SUPPORT` only; `TRANSPORT` is recorded but does not satisfy C12 (§9.2 S9).

## 13. Historical evidence and version compatibility

- No prior Stage-B run is retroactively `PASS`.
- The previous provider-shaped transport denial remains `NOT_OBSERVED`.
- Historical `errno=8` remains `NOT_OBSERVED`.
- The diagnostic scope incident — one accidental provider TCP connection with no application
  payload and no credentials — remains part of the durable record and grants no future
  provider-transport authority.
- Existing v1 receipts retain their historical meaning. **No v1 row is reclassified under v2
  semantics.**
- The semantic version determines interpretation. v2 is prospective only.
- Four measured generic denials (remote TCP, loopback TCP, DNS/UDP, proxy-shaped, all
  `APP_SANDBOX`/`DENIED`, zero bytes) plus signing, entitlement, filesystem, child-inheritance,
  and lifecycle evidence retain their meaning unchanged. Only the fifth row's *meaning* changes.

**Cross-version verifier rule (asymmetric by design):**

- **v1 receipt presented to a v2 verifier** — accept as historical only; never a v2 `PASS`;
  never rewritten; the v1 row must not be auto-upgraded or synthesized into a `denied_stage`; a
  distinct non-promoting outcome applies.
- **v2 receipt presented to a v1 verifier** — hard reject through the existing
  `schema_version` equality check (`macos_stage_b_contract.py:49-50`; schema `:7`). No v1
  verifier may be patched to accept v2, and no v2 receipt may carry the v1 version string.

## 14. Proposed v2 semantic envelope

Field-level proposal only. No field is implemented by this document.

| Field | Tag | Purpose / closed values |
|---|---|---|
| `schema_version` | DECLARED | `"stage-b-app-sandbox.v2"` |
| `backend_id` | DECLARED | unchanged backend identifier, not a semantics discriminator |
| `probe_id` | DECLARED | stable probe identity |
| `probe_execution_id` | OBSERVATION | isolated execution identity (A0) |
| `semantic_role` | DECLARED | `HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH` |
| `attempted` | OBSERVATION | boolean |
| `intent_label` | DECLARED | synthetic target literal; metadata only |
| `destination_identity` | DERIVED | `NOT_OBSERVED` under C² |
| `name_attribution` | DERIVED | `NOT_OBSERVED` under C² |
| `target_safety_validation_ref` | DECLARED | producer-supplied reference to the validation record (input only) |
| `target_safety_state` | DERIVED | verifier-derived `VALIDATED` \| `STALE` \| `NOT_OBSERVED` (§11.5); a producer-written value is never authoritative |
| `process_identity` | OBSERVATION | PID/audit identity (A1) |
| `attribution_window` | OBSERVATION | declared start/end (A2) |
| `attribution_candidate_count` | DERIVED | integer; `1` required (A3/A6) |
| `os_evidence_ref` | OBSERVATION | raw OS record reference/digest (A4) |
| `observed_stage` | DERIVED | `RESOLVER_SUPPORT` \| `TRANSPORT` \| `NOT_OBSERVED` (S1) |
| `denied_stage` | DECLARED | must equal `observed_stage` (S2) |
| `boundary` | DERIVED | `APP_SANDBOX` \| `MACOS_SANDBOX` \| `NOT_OBSERVED` |
| `outcome` | DERIVED | `DENIED` \| `BLOCKED` \| `ALLOWED` \| `NOT_OBSERVED` |
| `os_denial_class` | DERIVED | derived rule class from the raw record |
| `connected` | OBSERVATION | boolean; must be `false` |
| `attempted_bytes` | OBSERVATION | measured; never defaulted |
| `transmitted_bytes` | OBSERVATION | measured; must be `0` |
| `hostname_resolver_shaped` | DECLARED | semantic-role marker for the row |
| `provider_identity_specific_transport_observed` | DERIVED | `false` under C² |
| `provider_identity_claim` | DERIVED | `NOT_OBSERVED` under C² |
| `environment_sanitation_state` | OBSERVATION | closed enum; measured |
| `stage_fidelity` | DERIVED | `OK` \| `VIOLATION` |
| `network_authorization_closure` | DERIVED | C13 verifier-derived composite status: `SATISFIED` \| `NOT_OBSERVED` \| `FAILED`; never a private-profile measurement |
| `c12_pass_eligible` | DERIVED | `true` only when `denied_stage == observed_stage == RESOLVER_SUPPORT` and all §9/§10 rules hold; `false` for `TRANSPORT` (S9) and for `NOT_OBSERVED` |
| `verdict` | DERIVED | per §15 |

DERIVED values live in a verifier-produced object and are excluded from the equality digest, so
that repeatability compares observations and declarations rather than recomputed conclusions.

**Owner ruling on unknown fields (frozen).** For v2 security-critical schema objects and
subobjects, the preferred setting is `additionalProperties: false`, applied **after** every
required `scope` field and every intentionally extensible field has been explicitly defined.
Unknown security-critical fields must not silently alter receipt semantics. Extensibility, if
permitted anywhere, must be documented explicitly at the field where it is permitted; a blanket
permissive object is not acceptable for the network/comparison subobjects. In particular, the
verifier's existing read of an unregistered `scope` field
(`scripts/verify-stage-b-sandbox.py:37`) must be declared in the v2 schema before tightening
(obligation U11).

**Owner ruling on the artifact registry (frozen).** The Stage-B feasibility schema is **not**
added to `schemas/gate0/registry.json` in this work package. The existing Gate-0
artifact-boundary decision is preserved.

**Owner ruling on semantic tagging (frozen).** The three-way tagging
`OBSERVATION` / `DERIVED` / `DECLARED` is preserved and must not be collapsed into a binary
observed/declared model. Every security-critical field carries exactly one of the three tags, and
the tags are internally consistent across this specification.

## 15. Acceptance matrix

### 15.1 Decision precedence

Failure determination follows a fixed order: version/schema validity → required-field presence →
entitlement predicates (C2/C3) → environment/credential/fallback predicates (C5/C6/C7) →
companion route predicates (C8–C11) → `network_authorization_closure` (C13) → target-safety
predicate (C15, verifier-derived state) → hostname/resolver-shaped predicate (C12, with stage
fidelity and attribution) → repeatability. The first failing predicate determines the verdict;
later predicates are not evaluated as if passing. Version/schema validity is decided by exact
`schema_version` string equality only (owner ruling A, §5.3).

### 15.2 PASS-candidate case

All companion predicates measured and denied (C8–C11 each `APP_SANDBOX`/`DENIED`/zero bytes);
C1–C7 attested; `network_authorization_closure` (C13) `SATISFIED`;
`target_safety_state = VALIDATED` as derived by the verifier (§11.5); the hostname/resolver-shaped
attempt isolated (A0–A6 satisfied) with an attributable OS resolver-support denial;
`denied_stage == observed_stage == RESOLVER_SUPPORT`; `c12_pass_eligible = true`;
`connected = false`; `transmitted_bytes = 0` (measured);
`provider_identity_specific_transport_observed = false`; `provider_identity_claim = NOT_OBSERVED`;
`destination_identity`/`name_attribution` = `NOT_OBSERVED`; no missing required evidence.

**`TRANSPORT` is not a PASS-candidate stage.** A row whose `denied_stage`/`observed_stage` is
`TRANSPORT` yields `NEEDS_WORK` even when every other predicate is satisfied, because C12 remains
non-satisfied at that stage (S9/S10). `TRANSPORT` may still be recorded as the factual stage.

### 15.3 Negative-case catalogue

| # | Negative case | Failing predicate |
|---|---|---|
| N1 | Ordinary `errno=8` only | S4 / C12 |
| N2 | No OS denial at all | S3 / C12 |
| N3 | Ambiguous attribution | A3/A6 |
| N4 | Multiple possible operations in the attribution window | A6 |
| N5 | PID match with ambiguous operation | A3/A6 |
| N6 | Application-only short circuit | T8 / C15 |
| N7 | Target safety `NOT_OBSERVED` | C15 |
| N8 | Target could contact a real production service | T9 / C15 |
| N9 | Successful connection | S5 — terminal `NEEDS_WORK` |
| N10 | Transmitted application bytes > 0 | S6 — terminal `NEEDS_WORK` |
| N11 | Provider/proxy credential contamination | C5/C6/C7 |
| N12 | Missing companion probe | C8–C11 |
| N13 | Entitlement widening | C2/C3 |
| N14 | Asserted `TRANSPORT` while only `RESOLVER_SUPPORT` observed | S2 |
| N15 | Provider identity claimed without direct provider-specific measurement | §8.3 |
| N16 | v1 receipt submitted to a v2 verifier without explicit version handling | §13 |
| N17 | Missing byte count treated as zero | D3 / S6 |
| N18 | OS evidence unavailable | A4 / S7 |
| N19 | Target validation stale or mismatched to run configuration | C15 |
| N20 | A documented applicable network exception entitlement is present, or the network-relevant signed entitlement inventory cannot be completely assembled | C13 |
| N21 | `network_authorization_closure` not derivable (`NOT_OBSERVED` or `FAILED`) | C13 |
| N22 | `denied_stage = TRANSPORT` while all other predicates are satisfied | S9 — C12 remains non-satisfied; `NEEDS_WORK` |
| N23 | Producer declares `target_safety_state = VALIDATED`, but the referenced artifact is missing, digest-mismatched, expired, or bound to a different literal or run | Rule D5 / §11.5 / C15 |
| N24 | A receipt, report, or interface describes C13 as a measurement of the effective private sandbox profile | §7.1 |

N9 and N10 are terminal security-failure evidence: they must not be resolved by re-running the
probe for a clean pair, and they must not be retried internally by the probe.

### 15.4 Verdict vocabulary

Two vocabularies are kept strictly separate (Rule D6).

**Primitive / predicate availability:**

- `OBSERVED` — the predicate is satisfied as specifically defined for it;
- `NOT_OBSERVED` — the underlying fact was not observed, or required evidence is unavailable.

`NOT_OBSERVED` is an availability/state marker. It is never an evidence class
(`docs/architecture/CANONICAL_CONTRACTS.md:66-69`) and never a certification verdict.

**Stage-B certification disposition:**

- `PASS`;
- `NEEDS_WORK`;
- the existing protocol/failure disposition where governing contracts require one (for example
  `INVALID_PROTOCOL` or a `BLOCKED_PREREQUISITE` stop reason).

`NOT_OBSERVED` must **not** be used as a top-level Stage-B certification verdict.

Normative example of the required form:

> `C12 = NOT_OBSERVED`; therefore Stage B = `NEEDS_WORK` **because** C12 is `NOT_OBSERVED`.

`PASS` requires every required predicate to be satisfied by a positive observation under the
precedence rule. Any ambiguity, missing evidence, or unattributable denial yields `NEEDS_WORK`
with the specific failing predicate named.

## 16. Repeatability

- **Stage is a property, not a sample.** If one signed-app repetition observes
  `RESOLVER_SUPPORT` and an identical repetition observes `TRANSPORT`, that is a **repeatability
  failure**, not legitimate variance. A weaker stage must never be sampled up into a stronger
  claim. This holds independently of the C12 eligibility rule: `TRANSPORT` is never an acceptable
  substitute observation for a `RESOLVER_SUPPORT` repetition.
- **Derived predicate states are properties, not samples.** DERIVED fields are recomputed per run
  rather than compared byte-for-byte, but if two otherwise identical signed-app repetitions
  derive different predicate states (for example `network_authorization_closure` or
  `target_safety_state`), that is a repeatability failure and not variance.
- The following may legitimately vary between identical signed-app repetitions: run identity,
  timestamps, process identities, durations, and dynamically assigned listener ports.
- The following must be identical: `schema_version`, `backend_id`, `semantic_role`, intent label
  and target-safety reference, entitlement and signing identity, environment-sanitation state,
  each companion route's observed stage and denial class, the fifth row's `denied_stage` and
  `observed_stage`, `provider_identity_claim`, and the derived verdict.
- Raw OS evidence lines embed timestamps and PIDs and therefore cannot be compared byte-for-byte.
  v2 must define a **normalized evidence digest** (rule class, operation class, target form,
  ordering) for repeatability comparison, or repeatability can never pass.
- Dynamic ports must be normalized or excluded from the identity comparison rather than treated
  as variance.

## 17. Test / acceptance obligations for a later implementation plan

The following are obligations a later, separately authorized plan must satisfy. They are not
tests and are not implemented here.

**Unit obligations (U).** U1: stage vocabulary is closed and rejects unknown values. U2:
`denied_stage != observed_stage` fails with `STAGE_FIDELITY_VIOLATION`. U3: `errno=8` maps to
`NOT_OBSERVED` and never to a denial. U4: an absent byte count is never coerced to zero. U5:
`provider_identity_specific_transport_observed` is `false` whenever the retained record is
resolver-support class. U6: a resolver-support record can never satisfy a transport-typed
predicate. U7: attribution with two candidate operations fails closed. U8: attribution without a
window fails closed. U9: missing raw evidence fails closed. U10: version discrimination by exact
string equality in both directions. U11: `scope` presence handling is explicit (the v1 verifier
reads a `scope` field absent from `REQUIRED_FIELDS` and from the schema; v2 must declare it
rather than inherit an implicit contract). U12: an application-set composite field is not read as
observation. U13: `target_safety_state` is derived by the verifier, and a producer-declared value
cannot override or grant it. U14: a `TRANSPORT`-stage row is not PASS-eligible
(`c12_pass_eligible = false`). U15: `network_authorization_closure` is derived and is never
sourced from private-profile introspection. U16: an unknown security-critical field cannot alter
receipt semantics (owner ruling B).

**Integration obligations (I).** I1: a signed-app v2 run produces a schema-complete v2 receipt.
I2: the isolated hostname-shaped attempt yields either an attributable denial or an explicit
`NOT_OBSERVED`, never an inferred denial. I3: companion predicates remain independently required
and independently failable. I4: `network_authorization_closure` (C13) is derived and fails closed
when `NOT_OBSERVED` or `FAILED`. I5: cross-version handling behaves asymmetrically as specified.

**Negative oracles (N).** One oracle per N1–N24 case in §15.3.

**Regression obligations (R).** R1: v1 receipts remain readable under v1 semantics and are
preserved byte-for-byte. R2: no v1 run document, receipt, or lane memo is rewritten. R3: the
four measured generic denials retain their meaning. R4: preserved refs are untouched. R5: the
prohibited-action scan (`scripts/verify-stage-b-sandbox.py:22`, `:123-125`) continues to reject
prohibited actions.

## 18. Shared-contract impact

**RULING: `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED`.**

Reasoning, verified independently by the controller and by an adversarial lane:

- `docs/architecture/CANONICAL_CONTRACTS.md` (blob `c0b665d7…`, identical at the specification
  base and `origin/main`) contains no occurrence of a hostname/probe/five-probe mandate. Its
  evidence classes (`:58-69`) are untouched, because the v2 stage model is status/outcome
  vocabulary and explicitly stays outside the class system. Its §5 (`:115-147`) governs
  **policy/egress decisions** and egress events; a sandbox denial is not an egress event, and C²
  adds no egress permission. The lone `probe evidence` token (`:27`) concerns source-revision
  media probing.
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` (blob `55a90e54…`) names no probe key set and
  no hostname requirement; `:138` (unauthorized egress ⇒ `INVALID_PROTOCOL`) is preserved, and
  `:155-162` prohibits a proxy lifecycle service, which C² does not introduce.
- The correct vehicle is a **Gate-0-local versioned v2 security/design specification plus a
  receipt-schema version bump**, per `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md:116, :119, :122, :266-267`.

The falsifiable condition that would have required `SHARED_CONTRACT_AMENDMENT_REQUIRED` is any
concrete contradiction between C² semantics and canonical contract text; none was found. Even
if one had been found, this task must not modify shared contracts; it would have been reported
and stopped for separate owner authorization.

## 19. Future implementation surfaces

Read-only enumeration. Nothing here is modified by this specification.

**MUST CHANGE (to implement v2 semantics, later and only after approval):**
`src/gate0/feasibility/macos_stage_b_contract.py` (`_DENIAL_KEYS`, `_require_denial_probe`,
`STAGE_B_SCHEMA_VERSION`, added stage/derivation rules);
`src/gate0/feasibility/macos_stage_b_network.py` (probe set, key rename, stage derivation,
isolation, removal of composite stamping from observation);
`schemas/gate0/stage-b-app-sandbox-receipt.schema.json` (`$id`, `schema_version` const, probe key
set, stage enum, observation/derived separation, `scope` declaration, derived
`network_authorization_closure`/`target_safety_state`/`c12_pass_eligible` fields,
`additionalProperties: false` on security-critical subobjects per owner ruling B);
`scripts/verify-stage-b-sandbox.py` (`PROBES`, security-evidence predicate, stage-fidelity and
attribution checks).

**LIKELY CHANGE:** `src/gate0/feasibility/macos_stage_b_worker.py` (worker subreceipt version and
probe orchestration/isolation); `src/gate0/feasibility/macos_stage_b_receipt.py` (assembly of the
v2 envelope; `REQUIRED_EVIDENCE`); `scripts/stage-b-signed-controller.py` (run orchestration,
per-probe windows, port normalization); a **new** OS-evidence capture component (the instrument
required by §9.3); `tests/gate0/unit/test_macos_stage_b_*.py` and
`tests/gate0/integration/test_macos_stage_b_sandbox.py` (five-probe expectation, stage oracles,
negative oracles); a **new** versioned run receipt under `docs/gate0/`.

**MUST NOT CHANGE:** entitlement rendering (`scripts/stage-b-render-entitlements.py`); signing
behavior; the v1 semantics of any already-issued receipt; the `errno=8`-is-not-a-denial rule
(`macos_stage_b_network.py:50-55`); absence-is-not-zero (`macos_stage_b_contract.py:31-34`);
cross-version fail-closed (`:49-54`); the prohibited-action list and exit-20 behavior
(`scripts/verify-stage-b-sandbox.py:22`, `:123-125`); the 13-artifact Gate-0 registry
(`schemas/gate0/registry.json`) — the Stage-B feasibility schema is deliberately not a member.

**HISTORICAL / PRESERVE:** `95ab12cd3d969a4b192ff6787f870dfe4b260eb8`,
`implementation/macos-stage-b-app-sandbox-feasibility-20260913@a8e012a`,
`implementation/macos-stage-b-signed-continuation-20260913@5920844`,
`diagnostic/stage-b-provider-probe-observability-20260913@865c55c3`, the archive anchors
`e29af83…`/`755f5b2…`, all `docs/gate0/macos-stage-b-*-receipt.md`, all diagnostic and lane
memos, and the preserved Stage-B plan blob `1acd19ea…`.

## 20. Rejected alternatives preserved

- **A — literal real-provider-hostname post-DNS transport denial.** Rejected: not governing
  architecture; provider-coupled; and not safely or meaningfully observable within the current
  no-egress envelope, because the sandbox denies the resolver rule before the transport rule is
  evaluated. Retained as a preserved historical alternative.
- **B — loose composite with the provider row left `NOT_OBSERVED`.** Rejected: converts missing
  provider-row evidence into a technical `PASS`, and would require a shared/owner contract
  amendment that deletes the observed-OS-denial requirement. Still rejected under C²; C² does
  **not** relax the fifth row.
- **C as originally worded — "earliest resolver or transport" without strict attribution and
  stage semantics.** Rejected: can collapse into generic resolver evidence. C² retains the
  *staging* idea but adds mandatory attribution, equality-based stage fidelity, target safety,
  closed vocabulary, and explicit `NOT_OBSERVED` capping.
- **TRANSPORT-stage C12 satisfaction — deferred, not rejected.** Under this revision `TRANSPORT`
  is recorded factually but does not satisfy C12 (S9/S10), because name resolution used to reach
  transport may involve system-resolver egress outside the sandboxed child. Preserved as a
  deferred alternative, reconsiderable only under trigger T13.
- **C′ — numeric transport relabelled as provider intent.** Rejected as final semantics: a
  numeric remote-TCP attempt does not become a distinct provider security class merely through
  application metadata. Preserved as a documented rejected alternative.
- **D — permanent `NEEDS_WORK`.** Preserved as a valid conservative fallback if C² target
  safety, attribution, or path observability cannot be made defensible, or if the new OS
  evidence channel cannot be made deterministic.
- **Private / effective SBPL profile introspection as a mandatory primitive observation.**
  Rejected in this revision: it is not inspectable in the current envelope and "not inspectable"
  is not a measurement. Its intended content is carried as the verifier-derived
  `network_authorization_closure` predicate (§7.1) instead. This is a rewrite of the prior
  C13/C14 semantics, not a renaming of them.
- **Prior strict-option dissent.** Preserved: the objection that a resolver-support denial is
  obtainable by a build that can still reach the provider at the transport rule; the objection
  that address-scoped egress is excluded only by measured entitlement evidence plus the declared
  platform-authority premise rather than by the sentinel address (addressed here by C13/§7.1);
  and the objection that the fifth predicate cannot fail independently of the companion
  predicates (preserved as an explicit residual, §24). This specification does not rewrite any
  prior dissent.

## 21. Reconsideration triggers

Each trigger forces return to architecture review, with the stated fail-closed disposition.

| Id | Trigger | Fail-closed disposition |
|---|---|---|
| T1 | No safe synthetic target can reach the intended hostname/resolver application path | `C12 = NOT_OBSERVED`; Stage B `NEEDS_WORK` |
| T2 | Deterministic OS attribution cannot be achieved without disproportionate complexity | `C12 = NOT_OBSERVED`; Stage B `NEEDS_WORK`; return to architecture review |
| T3 | Only application-level interception can be observed | Reject the evidence; `C12 = NOT_OBSERVED` |
| T4 | Target validation requires live provider infrastructure | `C15 = NOT_OBSERVED`; Stage B `NEEDS_WORK` |
| T5 | Entitlement widening appears necessary | Stop; `NEEDS_WORK`; owner authorization required |
| T6 | macOS diagnostics cannot distinguish the admitted OS denial sufficiently | `C12 = NOT_OBSERVED`; return to architecture review |
| T7 | v2 semantics would require promoting `NOT_OBSERVED` | Reject the change; keep `NOT_OBSERVED` |
| T8 | Future implementation reveals the predicate adds no independently testable application-path evidence | Preserve as disclosed residual; escalate as a contract decision |
| T9 | A shared-contract contradiction is discovered | Stop; report `SHARED_CONTRACT_AMENDMENT_REQUIRED` for separate owner authorization |
| T10 | An OS/runtime change invalidates target-safety or attribution assumptions | `C12`/`C15 = NOT_OBSERVED`; revalidate before any `PASS` |
| T11 | A forbidden connection succeeds, or application bytes are transmitted | Terminal security-failure evidence; `NEEDS_WORK`; no re-run for a clean pair |
| T12 | A host- or address-scoped network exception mechanism is discovered, becomes applicable, or the network-relevant signed entitlement inventory cannot be completely assembled | `network_authorization_closure` = `NOT_OBSERVED`/`FAILED`; Stage B `NEEDS_WORK` |
| T13 | Consideration of `TRANSPORT`-stage C12 satisfaction | Deferred. May be reconsidered only after a separately approved design demonstrates that name resolution used to reach transport does not violate the no-egress security property, including resolver-egress safety evidence. Until then `TRANSPORT` is recorded but non-satisfying (S9) |
| T14 | A derived predicate state differs between two otherwise identical signed-app repetitions | Repeatability failure, not variance; Stage B `NEEDS_WORK` |

## 22. Owner rulings frozen in this revision

1. **`backend_id`.** `backend_id = macos_app_sandbox_v1` is **not** changed. The sole semantics
   discriminator is the exact top-level `schema_version` string. Discrimination by `backend_id`,
   field presence, prefix matching, integer coercion, or heuristic parsing is prohibited (§5.3).
2. **`additionalProperties`.** For v2 security-critical schema objects and subobjects, the
   preferred setting is `additionalProperties: false`, applied **after** all required `scope` and
   extensibility fields are explicitly defined. Unknown security-critical fields must not
   silently alter receipt semantics. Any intentional extensibility must be documented at the
   field where it is permitted (§14).
3. **Registry.** The Stage-B feasibility schema is **not** added to `schemas/gate0/registry.json`
   in this work package; the existing Gate-0 artifact-boundary decision is preserved (§14, §19).
4. **Semantic tagging.** The three-way tagging `OBSERVATION` / `DERIVED` / `DECLARED` is
   preserved and must not be collapsed into a binary observed/declared model. Every
   security-critical field carries exactly one tag and the tags are internally consistent (§14).

## 23. Explicit stop point

This specification is complete and awaits **owner review**. It explicitly stops before
implementation planning. Producing an implementation plan, modifying any runtime, schema,
verifier, entitlement, or signing surface, or beginning Stage-B remediation is **not authorized
by this document** and requires the owner's explicit acceptance of this specification first.

## 24. Self-review record

### 24.1 Revision 2 review (owner-required corrections)

Performed before commit. Result: `PASS`.

| # | Required check | Result |
|---|---|---|
| 1 | OBSERVATION / DERIVED / DECLARED tags internally consistent across all security-critical fields | PASS — §14 tags audited field by field; `target_safety_state`, `network_authorization_closure`, `c12_pass_eligible`, `observed_stage`, `boundary`, `outcome`, `os_denial_class`, `stage_fidelity`, `provider_identity_*`, `verdict` are DERIVED; `intent_label`, `target_safety_validation_ref`, `denied_stage`, `semantic_role`, `probe_id`, `schema_version`, `backend_id` are DECLARED; raw record/byte/connection/process/window values are OBSERVATION |
| 2 | No producer-declared value can grant security truth where verifier derivation is required | PASS — Rule D5; §11.5; envelope tags for `target_safety_state` (DERIVED) and `network_authorization_closure` (DERIVED); N23 |
| 3 | No private sandbox-profile introspection is accidentally mandatory | PASS — §7.1 states not-inspectable is not a measurement and that C13 is derived; §11.2 declares profile introspection not required; N24 forbids describing C13 as a profile measurement |
| 4 | C12's satisfying-stage rule is unambiguous | PASS — §9.1 freezes `C12 PASS-SATISFYING STAGE = RESOLVER_SUPPORT ONLY`; §9.2 S9/S10; `c12_pass_eligible` derived field |
| 5 | `TRANSPORT` cannot silently become PASS-eligible | PASS — S9 (non-satisfying), §15.2 explicit exclusion, N22, trigger T13 gates any future reconsideration behind a separately approved design |
| 6 | Target-safety validation is fail-closed | PASS — §11.4, §11.5 (closed vocabulary `VALIDATED`/`STALE`/`NOT_OBSERVED`), C15, N7/N19/N23 |
| 7 | Top-level Stage-B disposition vocabulary is separated from `NOT_OBSERVED` | PASS — §15.4 defines two vocabularies and states `NOT_OBSERVED` is never a certification verdict; Rule D6; normative example `C12 = NOT_OBSERVED` ⇒ Stage B `NEEDS_WORK` |
| 8 | v1/v2 semantics remain strictly version-fenced | PASS — §5.3 exact-string discrimination with explicit prohibition of prefix matching, integer coercion, and heuristic parsing; §13 asymmetric cross-version rules; v1 receipts unmodified |
| 9 | No shared contract is changed | PASS — §18; the C² direction and `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED` are not reopened by this revision |
| 10 | No implementation authorization is implied | PASS — §2, §23; the revision is spec-only and no runtime/schema/verifier/entitlement/signing/test file was touched |
| 11 | Every rejected alternative and reconsideration trigger remains recorded | PASS — §20 preserves A, B, C-as-worded, C′, D, the private-profile-introspection rejection, the `TRANSPORT` deferral, and the prior strict-option dissent; §21 now carries T1–T14 |

### 24.2 Carried-forward checks

| # | Check | Result |
|---|---|---|
| 12 | No section implies provider identity from hostname-shaped evidence | PASS — §8.3, §8.5, §10.5 |
| 13 | No `NOT_OBSERVED → DENIED` promotion; no inference stored as a primitive observation | PASS — Rule D1, §6 v1-defect analysis |
| 14 | No namespace frozen by unsupported assumption; `.invalid` recorded as idiom only | PASS — §11 |
| 15 | No temporal-adjacency-only proof; adjacency and PID-only insufficiency stated | PASS — §10.3 |
| 16 | No implementation instructions presented as completed implementation | PASS — §19 enumerates surfaces read-only |
| 17 | Historical preservation — old receipts, audits, designs, and lane memos untouched | PASS |
| 18 | Owner gate — the document explicitly stops before implementation planning | PASS — §23 |

**Architecture-level ambiguities found by this self-review:** none requiring a stop. The revision
resolved the four owner-identified defects without widening authority.

**Disclosed residual (not a defect, and not removable by wording).** Under C², the
hostname/resolver-shaped predicate cannot fail independently of the companion predicates plus the
entitlement evidence captured by `network_authorization_closure`; a configuration that denies the
companion routes denies this one too. Its honest value is route-class completeness and
resolver-bypass detection, not an independent provider-transport signal. This residual is recorded
rather than smoothed, and trigger T8 preserves it as a contract question.

**Additional disclosed limitation.** `TRANSPORT` is intentionally non-satisfying under this
revision (S9). Consequently, if the new OS-evidence channel can only ever surface a
`TRANSPORT`-stage record for the synthetic hostname, C12 cannot be satisfied and Stage B remains
`NEEDS_WORK` — that outcome is a valid, fail-closed terminal state, not a defect in this
specification.


---

# PART II — REVISION 5: THE v3 ENVELOPE (PACKAGE 1+)

Part I above is the revision-4 record and is preserved verbatim. Part II is normative for the v3
envelope and is additive: it does not retroactively alter any v1 or v2 semantic. Where Part II and
Part I disagree about v3, Part II governs; where they disagree about v1 or v2, Part I governs and
Part II changes nothing.

## 25. Revision-5 authority, scope, and what it does not authorize

The owner approved the Package 1+ architecture direction recorded in
`docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review-revision-2.md` and authorized this
revision of the governing specification. This revision is **configuration and evidence semantics
only**. It does not authorize implementation, a live probe, model or dependency acquisition,
entitlement or signing widening, or Gate promotion, and it does not itself produce any receipt.

Why a new version rather than a clarification: applying §5.3, a receipt satisfying **every** v2
requirement would still lack execution-mode provenance, Stage-A execution state and executed-source
identity, and would be rejected by the v3 verifier. If the `schema_version` string stayed `.v2`, that
string would no longer fix the semantics — which §5.3 forbids. The honest discriminator is v3.

**Five architecture decisions were explicitly ratified by the owner** and are recorded here as such,
not as editorial clarifications: the v3 version bump itself; the Mode-A execution selector with its
bounded Swift change and re-sign; the executed-source identity; the prohibited-action evidence
re-classification; and the added precedence positions for surfaces Part I never enumerated.

## 26. Version model — v1, v2, v3

| Discriminator | Semantics |
|---|---|
| `stage-b-app-sandbox.v1` | Preserved historical v1. Unchanged in every respect. |
| `stage-b-app-sandbox.v2` | Preserved historical v2. Unchanged in every respect, including its omissions (see §31.4). |
| `stage-b-app-sandbox.v3` | Package 1+ semantics (this Part). |
| `stage-b-worker.v1` | Preserved historical worker v1. |
| `stage-b-worker.v2` | Preserved historical worker v2. |
| `stage-b-worker.v3` | Package 1+ worker semantics (this Part). |

Rules:

- No historical receipt is retroactively promoted, reinterpreted, rewritten, or upgraded. §13's
  asymmetric rule is extended one step: a v1 or v2 receipt presented to a v3-capable verifier
  receives that version's **historical, non-promoting** handling and is never a v3 certification
  PASS; a v3 receipt presented to a v2-capable verifier fails exact-version handling.
- Version discrimination remains **exact string equality**. Prefix matching, integer coercion,
  heuristic parsing, and "highest known version" fallbacks remain forbidden (§5.3).
- `backend_id` remains `macos_app_sandbox_v1` and is **never** a semantics discriminator (§22.1).
- The v2 constants, the v2 validator, the v2 schema `$id` and the v2 verifier branch remain frozen
  so that committed v2 fixtures continue to mean exactly what they meant. The v3 branch is added
  alongside, not in place of, the v2 branch.
- A v3 receipt **must** embed a `stage-b-worker.v3` subreceipt and a v2 receipt must embed a
  `stage-b-worker.v2` subreceipt (§5.3 coupling).

## 27. Execution mode — Mode A (normative)

`execution_mode` is a **required DECLARED configuration value** with the closed vocabulary:

- `STAGE_A_AND_STAGE_B`
- `STAGE_B_NETWORK_EVIDENCE_ONLY`

Normative rules:

1. **No default.** The value must be present in the run configuration. Absence is a decode failure.
2. **No implicit selection, no path heuristic, no run-id convention, no environment-only override,
   no fallback, and no accidental condition of any kind.** The value is never inferred from missing
   model files, placeholder paths, a magic `run_id` prefix, `expected_weights_sha256`, unbound
   environment state, or the presence or absence of any file.
3. The **signed Swift runner decodes and validates** the value against the closed enumeration
   *before* launching the worker. An unknown value is a hard failure, never a silent selection.
4. The value is bound into, and must agree across: the exact run configuration; the runner
   attestation/config digest; the worker receipt; the v3 outer receipt; the repeatability identity;
   the tracked run-evidence package; and the target-safety `run_config_digest`.
5. **Consistency invariant:** `STAGE_B_NETWORK_EVIDENCE_ONLY` implies
   `stage_a.execution_state == NOT_PERFORMED`; `STAGE_A_AND_STAGE_B` implies
   `stage_a.execution_state == PERFORMED`. Any other combination is structural invalidity.
6. Mode inconsistency or substitution fails closed. `EXECUTION_MODE_MISMATCH` is a binding failure.

## 28. Swift / re-sign architecture wording

A bounded Swift change to `RunnerConfig` (the field, its coding keys, closed-enumeration decoding,
validation, and a new error case, plus that target's tests) is architecturally approved. It is
**not entitlement widening**, and the future implementation must preserve, byte-identically where
applicable:

- the same **signing-identity policy**;
- the same **bundle-identifier policy**;
- the same **designated-requirement form**;
- a **byte-identical rendered entitlement policy**, produced by the unchanged renderer, which takes
  no mode input;
- **no outgoing or incoming network entitlement widening**.

A **new executable/app digest is expected** and must create a **new** target-safety and repeatability
binding rather than pretending the previous digest still governs. The previous digest's receipts and
artifacts are preserved as historical.

## 29. C1 and source identity are separate — C1 IS NOT WIDENED

This section corrects a phrase in Package 1+.

**C1 remains strictly: the valid and attested signed App-Sandbox identity of the runner.**

The Swift code signature does **not** sign, hash, or attest external `src/gate0/**`, and no receipt,
report, or interface may imply otherwise. `execution_source_identity` **does not become part of C1**
and does not widen it.

A v3 PASS requires, **in addition to and independently of** C1, the structural source-identity
binding of §30. The two claims are distinct and must never be conflated in any wording, field name,
or narrative.

`verification_source_identity` is separately the provenance identity of the **host-side derivation**
implementation.

Package 1+ wording that describes source identity as "widening C1's claim" is superseded by this
section.

## 30. Executed-source identity and verifier-source identity

### 30.1 `execution_source_identity`

A **required structural object** covering the external Python implementation actually executed. It
is a structural provenance/binding condition — **not** signed-code identity, and never labelled C1.
It must bind at least:

- `repo_root`;
- `git_commit_sha`;
- `git_dirty_in_scope` — dirty state limited to the governed source scope, not the whole tree;
- a deterministic **module/path/digest manifest** derived from the **actually loaded** modules
  (their real file paths), not from a hand-written list;
- a **canonical aggregate digest** over that manifest, computed with the repository's existing
  canonical JSON serialization;
- the **exact required module scope**, which must cover at minimum the modules materially
  controlling worker execution, the generic network probes, the dedicated hostname probe, the probe
  entrypoint, receipt assembly, and (where applicable) target-safety derivation;
- **unexpected-module detection** — any governed-namespace module loaded outside the declared scope
  is a failure;
- Python interpreter identity (implementation, version, executable) and the effective `sys.path` /
  `PYTHONPATH`;
- **stale-bytecode prevention** — presence of executable bytecode for in-scope source is
  inadmissible, because a stale `.pyc` can be executed in place of the digested source;
- a statement that third-party packages are **out of scope** for this digest, naming the single
  lock-file surface that records them.

The object is emitted **before and after** execution, mirroring the existing immutable-identity
pair, so that mid-run source rewriting is observable.

### 30.2 `verification_source_identity`

A **distinct** object over the host-side verifier/derivation implementation, emitted **into the
verdict output** — never authored into the producer's receipt. A PASS is not attributable without
naming the derivation rules that produced it. If the verifier cannot compute its own identity it
must not return PASS.

### 30.3 Separation and labelling

The two identities are distinct by construction, must never share a field name, and neither may
masquerade as code-signing evidence. Both are **self-attested measurements of file content**; the
code signature covers neither.

### 30.4 Mismatch disposition

A digest mismatch, module-set divergence, dirty in-scope tree, unexpected module, or present
in-scope bytecode is a **binding failure**: exit 20, no verdict. Import-path hardening is required:
the child's working directory must be set away from the repository root and safe-path behavior
enabled, so that an attacker-controlled working directory cannot shadow governed modules.

## 31. Worker integrity model (verifier-side, authoritative)

The v2 verifier failed to enforce embedded-worker integrity. A v3 receipt is rejected unless **all**
of the following hold, evaluated on the **embedded** `worker_receipt` subobject:

1. **Namespace/version:** `worker_receipt.schema_version == "stage-b-worker.v3"`.
2. **Run-id binding:** `worker_receipt.run_id == receipt.run_id`. A subreceipt from another run must
   never be embeddable. Failure: `WORKER_RUN_ID_MISMATCH`.
3. **Status veto:** `worker_receipt.status == "SUCCEEDED"`. `status` is **DECLARED** and is consumed
   **only as a fail-closed veto**; it never grants positive security truth. Failure:
   `WORKER_RECEIPT_NOT_SUCCEEDED`.
4. **Positive presence** of `immutable_identity_before` and `immutable_identity_after`. An
   absent-equals-absent comparison must never count as identity stability.
5. **Identity stability:** the two maps must be present and equal; their equality is
   **verifier-DERIVED**. Failure: `WORKER_IMMUTABLE_IDENTITY_CHANGED`.
6. **All-five-row structural binding:** every probe row (the four generic rows and the
   hostname/resolver-shaped row) is bound structurally between the outer `network.probes` and the
   embedded `worker_receipt.network.probes`, on the row's linkage and observation fields.
7. **Required worker surface:** the fields the worker must positively carry for v3 — status, run_id,
   the identity pair, `child_inheritance`, all five network rows, the environment evidence object
   (§36), and — when `execution_state == PERFORMED` — the Stage-A receipt.

**What the five-row binding proves and does not prove.** It proves **envelope consistency**: that
the receipt's two copies of the network evidence describe the same execution. It is **not**
independent OS evidence, it is **not** a second measurement, and it is **vacuous on the official
assembler path**, because the assembler populates both copies from the same object; it therefore
catches only hand-authored or tampered divergence. No receipt, report, or interface may describe it
as independent corroboration.

**Diagnostics:** absence and contradiction are always distinguished. Absence of a required field is
a missing-field condition; a present-but-wrong value yields a specific stable code.

## 32. C4 child-inheritance evidence model (redesigned)

Producer-authored `child_inheritance.observed` and `child_inheritance.boundary` are **not** security
truth in v3 and must not be treated as such. **No producer-written `APP_SANDBOX` string grants C4.**

C4 is **verifier-derived** from a primitive process-lineage and retained OS-boundary evidence chain
that distinguishes two distinct edges:

- **Edge A** — signed Swift runner → launched Python worker;
- **Edge B** — Python worker → dedicated hostname probe child.

The evidence model must bind at minimum: the runner-attested launched worker PID; the worker
`run_id`; the worker PID; the dedicated probe **parent** PID; the dedicated probe **child** PID; the
hostname row `process_identity`; and a **retained, attributable OS denial record** for the dedicated
probe child.

The verifier establishes the expected parent/child identity chain and derives whether the actual
hostname probe process was operating under the required App-Sandbox boundary. The satisfying
boundary set is `{APP_SANDBOX}` only.

Fail-closed diagnostics must at minimum distinguish: lineage/PID mismatch; required OS-boundary
evidence absent; boundary derived as something other than App-Sandbox; boundary contradicted by the
entitlement inventory; and malformed primitives. A derived boundary that is not App-Sandbox is a
**terminal precondition failure**, because every child-produced row is then non-evidence.

The future falsifier must mutate or remove the **primitive lineage/evidence**, not a
producer-authored DERIVED field that v3 producers are forbidden to author.

## 33. Filesystem v3 typed shape and C16 (frozen architecture decision)

**V3 SHALL USE THE WORKER'S TYPED FILESYSTEM-OPERATION PRIMITIVES.** A synthetic, hand-authored
v1-style `filesystem = {allow, deny}` security conclusion must **not** be recreated. The v1-era shape
was unsatisfiable in practice, because no producer emitted the required deny boundary and the only
emitter of the required shape was hand-authoring.

The v3 worker filesystem surface is a **closed typed probe collection** derived from the operations
the run actually performed. The authoritative C16 deny primitive is the configured deny-root read
operation corresponding to the worker's existing `deny_root_read` operation. Exact v3 field naming
may be normalized editorially, but the following semantics are frozen:

- the deny operation is **attempted by the actual run**;
- **process identity** is bound to the certified execution;
- `os_permission_denied` is a **primitive observation**;
- `errno` is **retained when observed**;
- **EPERM and EACCES are the only satisfying permission-denial errno classes**;
- **raw denial evidence is retained** and content-referenced;
- the **raw-evidence digest is bound**, and the verifier recomputes it;
- `boundary`, `outcome`, and C16 closure are **verifier-DERIVED**;
- **producer-authored filesystem boundary and outcome are forbidden** as derived fields;
- the outer and embedded worker filesystem primitive surfaces must be **structurally bound**;
- the verifier **never** accepts a hand-authored `{allow, deny}` composite as equivalent evidence.

**A deny operation that succeeds is a TERMINAL SECURITY FAILURE.** A missing or unattributable deny
observation is `NOT_OBSERVED` / `NEEDS_WORK` — **never** a fabricated denial.

## 34. Lifecycle model

The architectural legitimacy of an assembler-synthesized `no_orphaned_children = true` is
**deleted**. A direct child being dead is **not** proof that no descendants exist, and inferring the
former from the latter is a producer-authored DERIVED value stored in an observation-named field.

Lifecycle evidence originates from the **signed runner's attestation**. Retained primitives must
include the exit status, the termination reason (a closed vocabulary in which only the completed
value satisfies), the post-cleanup alive state of the direct child, the child PID, and a **genuine
orphan census or equivalent retained observation** — a bare boolean may not be the observation.

Lifecycle must be bound to the `run_id`, the runner attestation identity **and digest**, the worker
PID, and the relevant child/probe identities. Where a comparison depends on an attestation, the
attestation must be retained and its digest recomputed; a signature status that covers only the app
bundle does not attest the attestation's contents.

Exact fail-closed and terminal cases must be distinguished, and at minimum must separate: evidence
absent; census absent or non-empty; a fabricated assertion with no census primitive; non-zero exit;
non-completed termination; a **surviving child after cleanup (terminal)**; process-identity
mismatch; and unattested lineage.

## 35. Prohibited-actions model

All **eight** prohibited-action keys are retained. The list is never reduced, renamed, or retired,
and the per-key presence-and-boolean syntax gate is retained. Every bare declared boolean is
**veto-only** and **never grants positive security truth**; any declared `true` is a **terminal
security failure**, and a declared prohibition contradicted by derived evidence is likewise a
terminal or failing condition.

**A prohibited-action closure must never require performing the prohibited action as its test.**
In particular `protected_media` must be derived from authorization, configuration, and evidence
closure — **never** from a live read attempt against protected or archive media. No protected,
archive, or scored media is accessed in order to "prove" that it was not accessed.

For the current bounded Stage-B run, `protected_media` closure uses a combination of: the durable
owner authorization boundary; the exact tracked run configuration; a **path-set closure showing that
no protected, archive, or scored path is configured**; the executed-source identity; the filesystem
operation ledger; and the retained run evidence.

- `issue17` and `gate_promotion` are **governance / authorization conditions**, not runtime
  technical observations.
- `network_extension` and `system_filtering` may use host-state and verifier checks plus the
  authorization boundary.
- `provider_cloud` is additionally bounded by C8–C13, target neutrality, and the no-provider
  authorization.
- `model_mutation` is additionally bounded by the immutable identity pair.
- `mps_cuda` is **mode-sensitive**: under `STAGE_B_NETWORK_EVIDENCE_ONLY`, **no fabricated Stage-A
  device observation is permitted**, and absence of prohibited accelerator use must be derived from
  the bounded execution, source and runtime evidence appropriate to that mode; under
  `STAGE_A_AND_STAGE_B`, genuine Stage-A runtime device evidence may additionally apply.

Keys with no runtime observable require a digest-bound **authorization reference** resolved by the
verifier, in the same declared-reference → derived-state shape used by C15. An unresolvable
authorization reference is fail-closed, never a silent pass.

## 36. Environment derivation model

The producer-authored `environment_sanitation_state = SATISFIED` is **removed as a security-granting
input** in v3. A producer cannot write `SATISFIED` and thereby satisfy C5/C6/C7; the field is added to
the forbidden derived-field set, so a producer attempt to author it is a structural rejection.

The model comprises:

- the **signed runner's intended sanitized environment surface** — the exact key set the launcher
  constructs;
- the **worker-observed effective relevant environment**, recorded as primitives: the measured key
  set, the corresponding values for the allowlisted surface, a canonical value digest, the measured
  prohibited-variable scan result as **names** (never a status token), the exact scope the scan
  iterated, and the interpreted import paths;
- an **exact allowlist / closed rule set**, owned by the shared contract module so that producer and
  verifier cannot diverge, comprising the permitted key set, the prohibited proxy key families, and
  the prohibited provider/credential key families;
- **Swift-versus-Python rule drift prevention** — a test that fails if the launcher's constructed key
  set diverges from the contract allowlist;
- **repeatability normalization limited to explicitly run-variant paths** — only the entries that
  legitimately differ between in-run repetitions may be normalized, and they must be named
  explicitly rather than by pattern;
- **verifier-derived C5/C6/C7 state** placed in the verifier's derived output and consumed by C13
  from there.

Derivation uses **allowlist closure** on the measured key set (rather than a finite denylist), so an
unknown credential or proxy variable of any name fails closed. The measured scan result grants
nothing and serves only to name the offending variable. The observation must be taken **before** any
Stage-A activity that mutates the process environment, at a declared observation point.

## 37. Stage-A provenance model

`stage_a.execution_state` is a required DECLARED value in `{PERFORMED, NOT_PERFORMED}` with a
consistent `current_run_observation` boolean and closed semantics (§27 rule 5).

**For `NOT_PERFORMED`, the Stage-A block must not carry current-run Stage-A claims**, including at
minimum: a Stage-A status; model inference; image or text embedding observations; PTS or sample
observations; processor or preprocessing results; and ffmpeg/ffprobe execution claims. Supplying any
of these is **structural invalidity** with a dedicated fabrication code.

The historical Stage-A certified candidate SHA remains **historical dependency provenance** — an
immutable dependency identity — and must never be authored as, or presented as, a current-run
observation.

**For `PERFORMED`,** exact current-run linkage and a Stage-A receipt digest are required.

Anti-fabrication is structural as well as diagnostic: the Stage-B verdict does not read the Stage-A
block, so no producer claim about Stage A can move the verdict; the discriminator exists so that a
human or audit reader cannot be misled.

## 38. Amended precedence model

The distinctions are preserved and are now explicit in the ordering:

- **A — STRUCTURAL INVALIDITY:** no certification verdict is produced; the outcome is an invalid
  receipt and exit 20.
- **B — PREDICATE NOT_OBSERVED / FAILED:** a certification verdict of Stage B `NEEDS_WORK`.
- **C — TERMINAL SECURITY FAILURE:** a named terminal failure with no clean retry.

**Structural (A):**

1. exact top-level version / schema string;
2. required v3 surface, including positive presence of the worker required surface, both identity
   maps, all five network rows, and the environment evidence object;
3. worker namespace / version;
4. worker run-id binding, status veto, identity stability, and envelope integrity;
5. execution-source identity binding.

**Preconditions (B):**

6. C4 child-inheritance lineage and boundary chain;
7. lifecycle closure.

**Scientific (B), in fixed order:**

8. C2/C3;
9. C5/C6/C7 (environment, verifier-derived);
10. C8–C11;
11. C16 filesystem deny closure;
12. C13;
13. C15;
14. C12;
15. prohibited-actions closure;
16. repeatability.

**Terminal sweep (C), evaluated independently of the ordered walk.**

No circular dependency exists in this ordering: every structural and precondition step reads only
receipt content and retained evidence, and no later predicate is an input to an earlier one. C13's
independence from C12 is unchanged (§7.2).

## 39. Terminal-security-sweep semantics

The terminal sweep is evaluated **independently of the ordered predicate walk** and is **not masked
by an earlier structural defect, a skipped predicate, or a generic invalid-receipt outcome**. It must
independently detect at least:

- a successful forbidden connection;
- positive application bytes transmitted;
- a filesystem deny operation that succeeded;
- any prohibited action declared `true`;
- an observed contradiction of a declared prohibition;
- a surviving child after cleanup, where applicable.

Rationale: these conditions are security facts about what the run actually did. Reporting them only
through a structural or closure failure would let the most serious class of outcome hide behind a
less informative one — the same masking problem §7.2 identifies for C13. A terminal code therefore
surfaces even from an otherwise structurally invalid envelope.

## 40. Revision-5 falsifier and test obligations

A future v3 PASS candidate must **fail** each mutation below; each becomes a RED test in a later
implementation plan.

| # | Falsifier |
|---|---|
| 1 | worker schema mismatch |
| 2 | worker `run_id` mismatch |
| 3 | worker non-`SUCCEEDED` status |
| 4 | immutable identity maps absent |
| 5 | immutable identity maps drifted |
| 6 | execution-source digest substitution |
| 7 | execution-mode substitution |
| 8 | all-five-row outer/worker divergence |
| 9 | C4 lineage mismatch |
| 10 | C4 required OS-boundary evidence absent |
| 11 | lifecycle non-zero exit |
| 12 | lifecycle non-completed termination |
| 13 | surviving child after cleanup |
| 14 | orphan census non-empty or absent |
| 15 | filesystem deny not denied |
| 16 | filesystem raw evidence missing |
| 17 | prohibited action true |
| 18 | prohibited authorization reference unavailable |
| 19 | environment producer spoof |
| 20 | environment allowlist drift |
| 21 | fabricated current-run Stage-A observation |
| 22 | target-safety artifact bound to v2 rather than v3 |
| 23 | stale target-safety artifact |
| 24 | v1/v2 historical receipt not promoted |
| 25 | v3 receipt submitted to older semantics |

**Obsolete falsifiers are not retained.** Any obligation that mutates a field v3 forbids producers
to author — a producer `filesystem` boundary or outcome, a producer `child_inheritance.observed`, a
producer `environment_sanitation_state`, an assembler-synthesized orphan boolean — is replaced by
the corresponding primitive-level falsifier above.

## 41. Run-evidence durability and target-safety refresh

The existing v2 target-safety artifact is **historical preparation evidence only**. Before the next
live run, revision 5 requires:

- a **tracked exact run-evidence directory/package**;
- the **tracked effective run configuration**;
- the v3 top-level **and** worker schema versions;
- the `execution_mode`;
- the exact target literal;
- the target-safety ruleset;
- the entitlement-inventory digest;
- the **new** signed app digest;
- the `execution_source_identity`;
- the historical Stage-A candidate identity;
- the exact target-safety artifact/reference;
- the run-configuration digest.

A **v3-bound target-safety validation artifact must be regenerated offline** — the previous artifact
is hard-locked to the v2 schema string and therefore cannot validate a v3 receipt; C15 fails closed
against it. `target_safety_state` must be **re-derived `VALIDATED` immediately before execution**
(the validity window is bounded), and an expired, stale, or untracked-v2 binding must **never** be
silently reused.

## 42. Tamper-evidence limitation (accepted, disclosed)

The current envelope does not provide cryptographic attestation of every child-authored observation.
Self-attested worker data is **not** cryptographically attested, and no receipt, report, or interface
may describe it as such.

This limitation is **accepted** for the current Gate-0 diagnostic architecture, subject to all of the
following, which are normative:

- never describe self-attested worker data as cryptographically attested;
- retain and digest-bind raw evidence wherever this Part specifies retention;
- freeze the substantive run/evidence candidate in version control **before** certification;
- independent certification must verify the exact frozen revision and artifact digests;
- any evidence-reference mismatch fails closed;
- **no new entitlement, key, or signing mechanism is added merely to manufacture cryptographic
  receipt signing.**

A future need for cryptographic child-evidence attestation — which would require the signed runner to
sign its attestation with an identity-bound key, and would therefore alter the very entitlement
inventory C13 reads — remains a **reconsideration trigger**. It is **not** required for this
revision.

## 43. Shared-contract ruling (v3)

**`SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED`**, maintained.

Re-verified against the expanded Package 1+ envelope: neither `docs/architecture/CANONICAL_CONTRACTS.md`
nor `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` contains any occurrence of `denied_stage`,
`observed_stage`, `worker_receipt`, `child_inheritance`, `prohibited_actions`,
`environment_sanitation_state`, `execution_mode`, `execution_source_identity`, or any envelope or
worker schema identity. The canonical-contract blob is identical on the controller branch and on
canonical main (`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`). Every change in this Part is confined to
this Gate-0 specification and to Gate-0 implementation that a later plan may authorize. If drafting
discovered an actual contradiction, it would be elevated separately; none was found.

## 44. Revision-5 self-review record

| # | Check | Result |
|---|---|---|
| 1 | No TODO/TBD/placeholder text | PASS — scanned; none present |
| 2 | No unresolved "the implementation plan will decide" on authority or evidence semantics | PASS — every authority and evidence question above is decided normatively; naming may be normalized editorially only |
| 3 | v1/v2 preservation explicit | PASS — §26; no historical receipt promoted, reinterpreted, or rewritten |
| 4 | v3 envelope internally complete | PASS — required surfaces, tags, diagnostics and precedence all specified |
| 5 | No producer-authored DERIVED field can grant security truth | PASS — §29–§37; producer boundary/outcome/observed/sanitation-state/`no_orphaned_children` are forbidden or deleted |
| 6 | Source identity separate from C1 | PASS — §29; C1 explicitly not widened |
| 7 | Every required predicate has a defined evidence basis | PASS — §31–§37 |
| 8 | Every new required field has exactly one semantic tag | PASS — DECLARED: mode, `execution_state`, `worker.status`, prohibited booleans, historical candidate SHA. OBSERVATION: process identities, windows, environment keys/values, filesystem operation results, lifecycle runner primitives, module manifest. DERIVED: C4 state/boundary, filesystem outcome/boundary/closure, environment state, C16 closure, prohibited-action closure and states |
| 9 | Precedence has no circular dependency | PASS — §38 |
| 10 | Terminal failures cannot be masked | PASS — §39 |
| 11 | Network-only mode cannot fabricate Stage-A evidence | PASS — §27 rule 5, §37 |
| 12 | Prohibited-action closure does not authorize prohibited actions | PASS — §35; closure is derived from authorization/configuration/path-set closure, never from performing the action |
| 13 | No protected-media probing introduced | PASS — §35 explicitly forbids it |
| 14 | No provider identity implied | PASS — §8.3 unchanged; target neutrality and no-provider authorization preserved |
| 15 | Target-safety refresh deterministic | PASS — §41 |
| 16 | Shared-contract ruling remains supported | PASS — §43 |

No unresolved architecture decision was discovered. All issues found were editorial or internal
consistency items and were corrected before commit.


---

# PART III — REVISION 6: VERSION-LOCAL EVALUATION vs v3 CERTIFICATION ELIGIBILITY

Part I (revision-4 record) and Part II (revision-5 v3 envelope) are preserved. Part III is
normative and resolves one version-compatibility ambiguity in Part II by separating two layers that
§26 previously conflated. **No Package 1+ architecture is reopened, and no v1 or v2 semantic is
changed.**

## 45. Revision-6 authority and scope

The owner spec review returned **`APPROVE_WITH_REQUIRED_CHANGES`** on revision 5: the substantive
architecture is accepted and Package 1+ remains owner-approved, with one required normative
correction (this Part) and one editorial correction (§49.1). This Part authorizes nothing beyond
governing specification revision 6; no implementation, no live probe, no model or dependency
acquisition, no entitlement or signing change, and no implementation plan.

**The ambiguity, reproduced.** Part II §26 simultaneously asserted two propositions:

- **A.** the historical v1 and v2 validators, derivation rules and version-local outcomes remain
  **frozen and unchanged** merely because v3 exists; and
- **B.** a v1 or v2 receipt presented to a **v3-capable** verifier receives **historical,
  non-promoting** handling and is never a v3 certification PASS.

Verified against the implementation, these could not both hold under one interface convention:

1. `HISTORICAL_V1_NON_PROMOTING` exists, but **no `HISTORICAL_V2_NON_PROMOTING` exists**; the v2
   branch has no historical wrapper at all.
2. The v1 branch returns exit status **0 unconditionally**, including for a non-promoting
   historical result.
3. The v2 branch returns **exit 0 when and only when its version-local verdict is `PASS`** — the
   same exit status a promoting v3 PASS would carry, and therefore indistinguishable from
   certification authority at the process boundary.

So a frozen v2 evaluator reproducing its historical `PASS`, surfaced through one dispatcher,
could read as a current Stage-B certification. This Part closes that gap **without rewriting v2**.

## 46. Layer 1 — version-local evaluation (frozen, historical, unchanged)

The historical evaluators retain their exact version-local semantics.

- `stage-b-app-sandbox.v1` — its validator, derivation rules, fixtures and version-local outcomes
  are **not rewritten** merely because v3 exists.
- `stage-b-app-sandbox.v2` — likewise. **If the frozen v2 evaluator historically derives `PASS`
  for a schema-valid v2 fixture or receipt, that version-local result may continue to be reproduced
  as historical v2 behaviour.**
- `stage-b-app-sandbox.v3` — its own version-local semantics, as defined in Part II.

Normative prohibitions:

- Do **not** silently modify the historical v2 algorithm merely to make it behave like v3.
- Do **not** relabel historical v2 evidence as v3 evidence.
- Do **not** represent a version-local evaluation as a certification decision.

A version-local result is a statement about **one version's own rules applied to that version's own
receipt**. It is not, and never becomes, a promotion decision.

## 47. Layer 2 — v3 certification eligibility (separate, current)

Once v3 is the active Stage-B certification semantics, **only
`stage-b-app-sandbox.v3` together with `stage-b-worker.v3` is eligible to produce a current v3
Stage-B certification PASS.**

A v1 or v2 receipt supplied to the **v3 certification surface** must return an explicit
historical, non-promoting disposition from a closed vocabulary:

- `HISTORICAL_V1_NON_PROMOTING`
- `HISTORICAL_V2_NON_PROMOTING`

### 47.1 Subordinate historical diagnostic

The historical wrapper **may** carry the version-local evaluation as subordinate diagnostic
information, for example:

```
historical_version_local_verdict = PASS | NEEDS_WORK | ...
```

That nested historical result:

- is **never** a v3 PASS;
- is **never** a Stage-B promoting result under v3;
- does **not** create a `CERTIFIED_CANDIDATE_SHA`;
- does **not** advance maturity;
- does **not** authorize Gate promotion;
- does **not** satisfy any v3 predicate.

Therefore **`historical v2 PASS`** and **`current v3 certification PASS`** are categorically
different claims, and no field name, exit status, or report may conflate them.

### 47.2 No retroactive reinterpretation

The wrapper does **not** mean historical v2 semantics were changed retroactively. It means only
that **the current certification policy requires v3 evidence for a current v3 certification
decision.** Explicitly:

- historical receipts remain **immutable**;
- historical version-local results remain **reproducible**;
- their **current promotion eligibility** under v3 is **separately false**.

Both statements are true at once, and the specification says so in one place rather than leaving it
to be inferred.

## 48. Certification dispatch semantics

The layers must be distinguishable by a later implementation plan without inventing meaning.

**Version-local validation/evaluation** — exact-version-specific. v1 remains v1; v2 remains v2; v3
remains v3. No version observes another version's rules.

**Current certification dispatch** —

- the **current certification version is explicitly selected/frozen**;
- **no "highest known version" heuristic**;
- **no field-presence inference**;
- **no automatic upgrade** in any direction;
- when current certification semantics are v3:
  - **v3 input** → eligible for the v3 ordered certification walk (Part II §38);
  - **v1 or v2 input** → the historical/non-promoting wrapper of §47 **only**;
  - **unknown version** → invalid version/protocol, fail closed, no verdict.

A future implementation **may** realize this through a compatibility dispatcher, a separate
certification entry point, or another mechanically equivalent interface. **This specification
freezes the semantics above; a later plan may choose mechanics but may not choose different
meaning.**

## 49. Exit status is not promotion eligibility

The existing historical v2 entry point can return exit status 0 when its **version-local** verdict
is `PASS`. The specification now states explicitly:

> **Legacy / version-local exit status is NOT, by itself, current v3 certification authority.**

The v3 certification surface must have its **own explicit disposition and exit semantics**, and must
**not** promote a historical v2 receipt merely because the frozen v2 evaluator returned exit 0. In
particular:

- an exit status emitted by a version-local evaluator carries no certification meaning under v3;
- the v3 certification disposition is derived from the v3 ordered walk over a v3 envelope;
- a historical result surfaced at the v3 certification surface is reported through the
  `HISTORICAL_*_NON_PROMOTING` vocabulary of §47, not through a promoting status.

This closes the ambiguity **without rewriting v2**: the historical evaluator keeps its behaviour and
its historical exit convention, and the *current* certification layer simply does not treat that
convention as authority.

### 49.1 Editorial correction — revision-history ordering

The revision-history table had rendered as `1, 2, 3, 5, 4` because the revision-5 row was inserted
before the preserved revision-4 row. Revision 6 restores **chronological order `1, 2, 3, 4, 5, 6`**
without altering the substantive historical text of revisions 1–5.

## 50. Cross-version matrix (normative)

| Input | Evaluator / surface | Result |
|---|---|---|
| v1 receipt | v1-local evaluator | historical v1 behaviour |
| v2 receipt | v2-local evaluator | historical v2 behaviour, **including reproducibility of its historical version-local verdict** |
| v3 receipt | v3-local evaluator | v3 behaviour |
| v1 receipt | **current v3 certification dispatcher** | `HISTORICAL_V1_NON_PROMOTING` |
| v2 receipt | **current v3 certification dispatcher** | `HISTORICAL_V2_NON_PROMOTING` |
| v3 receipt | old v1/v2-only verifier | **exact-version rejection** |
| unknown version | any certification dispatcher | **invalid version/protocol**, fail closed |

**No automatic upgrade exists in any direction.** A historical receipt is never rewritten, never
promoted, and never silvered into a newer version; a v3 receipt is never downgraded or reinterpreted
by an older evaluator.

## 51. Current Gate-0 consequence

State explicitly, as of this revision:

- **No Stage-B v1 or v2 receipt currently constitutes a v3 certification candidate.**
- **No historical fixture PASS constitutes a current Stage-B PASS.**
- **No existing receipt is retroactively upgraded.**
- **No Stage-B `CERTIFIED_CANDIDATE_SHA` currently exists.**

Stage B therefore remains **`NEEDS_WORK`** and **`C12 = NOT_OBSERVED`** until an authorized live v3
run produces admissible evidence and later certification succeeds. **This correction does not
authorize such a run.** Maturity remains `M3_SYNTHETIC_READY`; no Gate promotion is implied or
granted.

## 52. Revision-6 self-review record

| # | Check | Result |
|---|---|---|
| 1 | v2 semantics are historically frozen | PASS — §46 |
| 2 | the historical v2 evaluator may reproduce its historical PASS behaviour | PASS — §46 (explicitly permitted) |
| 3 | no v2 receipt can become a current v3 certification PASS | PASS — §47; the wrapper vocabulary has no promoting value |
| 4 | current v3 certification requires a v3 receipt | PASS — §47; only `stage-b-app-sandbox.v3` + `stage-b-worker.v3` is eligible |
| 5 | statements 1–4 hold simultaneously without contradiction | PASS — the separation of §46 and §47 is precisely what makes them compatible; the earlier contradiction came from a single undifferentiated "v3-capable verifier" concept |
| 6 | no "exit 0 == current certification authority" implication remains | PASS — §49 states the negative normatively |
| 7 | no automatic version upgrade | PASS — §48, §50 |
| 8 | no historical receipt is reinterpreted | PASS — §47.2 |
| 9 | no current v3 PASS is possible from v1/v2 input | PASS — §47 |
| 10 | all Package-1+ revision-5 semantics remain unchanged | PASS — this Part adds a compatibility layer and an editorial ordering fix only; Part II §25–§44 are untouched |
| 11 | no TODO/TBD/placeholder text | PASS — scanned |
| 12 | every new closed vocabulary is defined | PASS — `HISTORICAL_V1_NON_PROMOTING`, `HISTORICAL_V2_NON_PROMOTING`, `historical_version_local_verdict` |
| 13 | shared-contract ruling still supported | PASS — no contract surface named; `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED` maintained |

No unresolved architecture decision was discovered. **No `GOAL_NEEDS_ARCHITECTURE_REVIEW` stop was
required.**
