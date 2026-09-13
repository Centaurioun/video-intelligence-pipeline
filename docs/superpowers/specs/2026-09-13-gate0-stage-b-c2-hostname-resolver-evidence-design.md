# Gate-0 Stage-B C² Hostname / Resolver-Shaped Evidence Design

**Date:** 2026-09-13
**Status:** `C² DESIGN SPECIFICATION — REVISION 4 (REVISION 3 PLUS THE OWNER-AUTHORIZED §7.1 ITEM-6 CLARIFICATION); OWNER-APPROVED SPECIFICATION; NOT IMPLEMENTATION AUTHORITY`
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
