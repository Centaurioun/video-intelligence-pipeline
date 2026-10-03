# Gate-0 Recovery Evidence-DAG — Design Ruling Record

**Status:** `DURABLE_DESIGN_DECISION_RECORD` — **design authority only**. This record is **not** an
implementation authorization, **not** an implementation plan, **not** a certification, **not** a Gate
promotion, and **not** a runtime policy decision for any future generation. No `PASS` is claimed for
Gate 0, Stage B, the recovery specification, this record, or any generation.

---

## 1. Decision-record identity

| Field | Value |
|---|---|
| `decision_record_id` | `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` |
| `record_class` | `DESIGN_AUTHORITY_RECORD` |
| `decision_scope` | repository-local **design** decisions for the Gate-0 recovery evidence-DAG specification (`docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`) |
| `decision_time` | `2026-09-20` (repository-local date of the decision as exercised in this repository; no finer instant is claimed) |
| `authority` | direct owner delegation to the Gate-0 coordinator for routine repository-local **design** decisions, as exercised in the owner instruction governing the bounded local-spec remediation turn of 2026-09-20 |
| `authority_evidence_class` | **`DURABLY_RECORDED_DESIGN_DECISION` + `REPOSITORY_RESOLVABLE`** — the supported, and only supported, provenance claim |
| `not_claimed` | **`CRYPTOGRAPHIC_OWNER_ATTESTATION` is not claimed and must never be claimed.** The repository cannot cryptographically attest an owner act: `commit.gpgsign=true` is configured while recent commits are unsigned, no `gpg.ssh.allowedSignersFile` is configured, and commit identity does not separate the actors |
| `supersedes` | `none` (this is the first durable design-ruling record of the evidence-DAG recovery line) |
| `superseded_by` | `none` |
| `revocation_ref` | `none` |
| `expires_at` | `null` — a design decision does not expire by time; it is superseded or revoked explicitly (§6) |
| `governed_spec_path` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| `governing_contract` | `docs/architecture/CANONICAL_CONTRACTS.md` — shared contract, byte-unchanged |

**This record deliberately does not carry its own commit SHA, its own blob id, or any digest of itself.**
A record cannot contain the identity of the commit that introduces it. Its path, blob id and introducing
commit are recorded **forward only**, by the run ledger and closeout of the turn that introduces it.

**Canonical machine-readable form.** The block below is the canonical, machine-readable projection of
the decisions in §4. It is the digest subject for any consumer that needs a machine-checkable form.

```json
{
  "decision_record_id": "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20",
  "record_class": "DESIGN_AUTHORITY_RECORD",
  "authority_evidence_class": "DURABLY_RECORDED_DESIGN_DECISION+REPOSITORY_RESOLVABLE",
  "cryptographic_owner_attestation_claimed": false,
  "decision_time": "2026-09-20",
  "expires_at": null,
  "supersedes": "none",
  "superseded_by": "none",
  "revocation_ref": "none",
  "governed_spec_path": "docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md",
  "architecture_selected": "A_PRIME_PRIVACY_REDUCED_CONTENT_ADDRESSED_CODEDIRECTORY_ANCHORED_SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL",
  "od_1": "a",
  "od_1_current_scope": "A_ONLY_B1_RETAINED_AND_MANDATORY",
  "od_4": "B1_BINDS_EXACT_VERIFIER_DERIVED_ENTITLEMENT_EXTRACTION",
  "od_6": "TIER1_ENFORCEMENT_BEFORE_GENERATION_B_EXECUTION",
  "od_8": "YES_DESIGN_SCOPE",
  "od_9": "YES_GOVERNED_PRIVACY_REDUCED_S9_PROJECTION_ONLY",
  "open_b2": "GENERATION_SCOPED_ONLY_NO_STANDING_AUTHORIZATION",
  "od_c1": "MINIMAL_GOVERNED_TRACKED_PROJECTION_ONLY",
  "generation_a": "SEALED_HISTORICAL_FAILURE",
  "future_od_1_b": "REQUIRES_NEW_OWNER_RULING_AND_SPEC_REVISION",
  "runtime_generation_policy_decision": "SEPARATE_FUTURE_PRE_EXECUTION_ARTIFACT"
}
```

---

## 2. Authority and its limit

1. **What authorizes this record.** The owner has delegated **routine repository-local design
   decisions** to the Gate-0 coordinator for this recovery line. The decisions of §4 are within that
   delegation: they fix the reading of an already-selected architecture, they accept or reject
   *specification* machinery, and they scope retention and privacy **in the design**. They do not spend
   a runtime authorization, and they do not promote a Gate.

2. **What this record is not.** It is **not** the future Generation-B runtime policy decision. Under
   `CANONICAL_CONTRACTS.md` §5 a *policy decision* is a runtime-scoped artifact with `authority`,
   `decision_time`, `expires_at`, named source revisions, sensitivity/consent state, purpose, allowed
   artifact types, a processing boundary, an approval reference, a retention/deletion rule, an egress
   manifest digest, and a `decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}`. **No such artifact is created
   here, and none of the §4 decisions may be consumed as one.** The future Generation-B runtime policy
   decision remains a **separate pre-execution artifact** to be authored before any generation executes,
   under §5 and under the governing C² specification.

3. **Bounded borrowing of the §5 field form.** Where this record borrows §5 field names
   (`decision_record_id`, `authority`, `decision_time`, `expires_at`, `decision`, `supersedes`,
   `superseded_by`, `revocation_ref`, `retention_rule`), it borrows the **provenance and lifecycle
   discipline** of §5 only. It does **not** claim to instantiate §5's `policy_decision` schema, and no
   field of this record may be read as a runtime `decision = ALLOW`. The record's own `decision` is the
   *design* decision recorded in §4.

4. **§5 fields declared NOT_APPLICABLE, with reasons.** A design-authority record is **not** a §5 egress
   policy decision, and **omitting these fields silently while claiming §5 conformance would be exactly
   the record-honesty defect this line is remediating**. They are therefore declared, not omitted:

   | §5 field | Status | Reason |
   |---|---|---|
   | `source_revision_ids` / source occurrence contexts | `NOT_APPLICABLE_TO_A_DESIGN_RECORD` | this record governs no source revision and reads no media; it binds a *specification's* design scope |
   | sensitivity / consent state, purpose | `NOT_APPLICABLE_TO_A_DESIGN_RECORD` | no governed byte is processed under this record; sensitivity and purpose attach to the future runtime decision |
   | allowed artifact types, processing boundary, provider family/model | `NOT_APPLICABLE_TO_A_DESIGN_RECORD` | this record authorizes no artifact production, no processing boundary and no provider use |
   | approval reference | `NOT_APPLICABLE_TO_A_DESIGN_RECORD` | no approval is claimed; the only claim is `DURABLY_RECORDED_DESIGN_DECISION` + `REPOSITORY_RESOLVABLE`, and **no cryptographic owner attestation** |
   | `retention_rule` | **`APPLICABLE_AND_DECLARED`** | the design retention rule is DR-5 (`OD-9`): only the governed privacy-reduced `S9` projection is tracked; the naive complete signed `.app` is not authorized |
   | `egress manifest digest`, request/spend/byte limits | `NOT_APPLICABLE_TO_A_DESIGN_RECORD` | no egress is authorized, requested or bounded by this record |
   | `decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}` | **`NOT_A_RUNTIME_DECISION`** | the record's `decision` is the design decision of §4; it is not, and must never be consumed as, a runtime `ALLOW` |

5. **No runtime consumer.** No field of this record may be read at generation runtime, and no generation
   artifact may cite this record as an execution authority. The governed specification cites it by path,
   blob and introducing commit **for provenance only**.

6. **No laundering.** Nothing here rewrites, re-labels or rehabilitates any historical failure record,
   certification result, or review memo. Generation A remains exactly what its sealed terminal record
   says it is.

---

## 3. Scope

**In scope (design).** The reading of the selected architecture **A′**; the retention and elision scope
of the governed build-output evidence projection; the security baseline that is mandatory for every
generation of this line; the disposition of owner decisions `OD-1`, `OD-4`, `OD-6`, `OD-8`, `OD-9`,
`OD-C1` and `OPEN-B2` at **design** level; the rule that only the governed minimal projection is
tracked; and the rule that Generation A is sealed historical failure.

**Out of scope — explicitly not decided, not authorized, and not pre-empted by this record.** See §5.

**Validity.** This record is valid from its `decision_time` until it is superseded or revoked by a later
durable record of equal or higher authority (§6). It does not expire by time. Its validity is
**repository-resolvable**: a consumer resolves it by its declared path in a tracked commit, not by
prose in any run ledger, and not by any cryptographic signature.

---

## 4. Design decisions recorded

| ID | Decision | Exact content |
|---|---|---|
| **DR-1** | **`OD-1 = (a)`** | The governing recovery path retains and applies **B1**. The governing baseline object is the **verifier-derived** `codesign` entitlement extraction from the signed build output. Generation-local reproducibility does **not** replace B1 and is strictly weaker. |
| **DR-2** | **`OD-4`** | B1 binds the **exact verifier-derived entitlement extraction**: `B1` is the byte-exact equality of `sha256(S8_VERIFIER_EXTRACTION_BYTES)` with the normative constant. No artifact field supplies, overrides or parameterizes the expected value. |
| **DR-3** | **`OD-6`** | **Tier-1 machine enforcement MUST exist and verify before Generation B may execute.** There is no procedural Tier-0 Generation-B execution path. |
| **DR-4** | **`OD-8 = YES`, design scope** | Verifier-derived evidence and entitlement-allowlist strengthening belong in the **required implementation design**, including the production host surface required to make verifier-derived bundle evidence real. This decision authorizes **design inclusion only**; it authorizes no implementation. |
| **DR-5** | **`OD-9 = YES`** | **Only** the governed privacy-reduced `S9` projection may be tracked. The naive complete signed `.app` is **NOT** authorized for tracked retention. |
| **DR-6** | **`OPEN-B2` → `GENERATION_SCOPED_ONLY`** | Rulings are generation-scoped only. **No `STANDING` authorization** is granted, admitted or representable. |
| **DR-7** | **`OD-C1`** | Minimal governed tracked projection only. No human-readable certificate common name, email address, personal name, designated-requirement expression, or redundant standalone team-identifier field may appear in new tracked evidence. Where a value is structurally unavoidable inside a retained identity pre-image, the specification must disclose it precisely and must not call it absent. |
| **DR-8** | **Generation A** | Generation A remains **sealed historical failure** and is never laundered, re-labelled or re-derived. |
| **DR-9** | **Current specification supports `OD-1(a)` only** | The current specification **SHALL** support only `OD-1(a)`: historical **B1 retained and mandatory**. No live `OD-1(b)` branch, no producer-selectable security branch, no runtime field that can disable B1, and no resolver that chooses between `(a)` and `(b)` may exist in it. A future desire to use `OD-1(b)` becomes the explicit reconsideration trigger **`FUTURE_OD1_B_REQUIRES_NEW_OWNER_RULING_AND_SPEC_REVISION`** (§6). |

**DR-9 is a design decision about the *current* specification's scope.** It does not decide that
`OD-1(b)` is permanently unavailable; it decides that the current revision must not carry an executable
branch for it. Historical discussion of `OD-1(b)` may remain **by reference**, as non-normative history,
but it must not be an executable branch, and no vocabulary, predicate, node, edge or failure code must
be load-bearing for it.

### 4.1 Provenance class of each recorded item — first-time decision vs republication

The decisions above come from two different surfaces, and **this record must not launder a proposal or an
undecided item into a taken decision**. Each item therefore declares its provenance class:

| Item | Provenance class | Basis |
|---|---|---|
| **DR-1 (`OD-1 = (a)`)** | **FIRST_TIME_DECISION_HERE**, **republication of an undecided token** | `OD-1` belonged to the **reproducibility-recovery** design's owner-decision set, recorded as **undecided** on the formal state surface. This record fixes the **evidence-DAG** reading as `(a)`. The recovery-design `OD-1` question ("which artifact does Step D name") is **not** decided here and is not pre-empted |
| **DR-2 (`OD-4`)** | `FIRST_TIME_DECISION_HERE`, republication of an undecided token | as DR-1; this record fixes the evidence-DAG B1 byte object only |
| **DR-3 (`OD-6`)** | `FIRST_TIME_DECISION_HERE`, republication of an undecided token | as DR-1 |
| **DR-4 (`OD-8`)** | `FIRST_TIME_DECISION_HERE`, republication of an undecided token | as DR-1; scoped to design inclusion only |
| **DR-5 (`OD-9`)** | `FIRST_TIME_DECISION_HERE`, republication of an undecided token | as DR-1; scoped to the governed A′ projection only |
| **DR-6 (`OPEN-B2`)** | **FIRST_TIME_DECISION_HERE**, adopted from a **previously recorded proposal** | `OPEN-B2 = GENERATION_SCOPED_ONLY` was recorded in the architecture-review lane evidence as a **proposal**; it is **decided here as a design decision**, and the `STANDING` token is refused |
| **DR-7 (`OD-C1`)** | **FIRST_TIME_DECISION_HERE**, adopted from a **previously recorded proposal** | the minimal-projection privacy rule was recorded in the architecture-review lane evidence as a **proposal**; it is **decided here as a design decision** |
| **DR-8 (Generation A sealed)** | **REPUBLICATION of an existing terminal record** | Generation A's sealed terminal disposition is already recorded in repository evidence; this record restates it and decides nothing new |
| **DR-9 (`OD-1(a)`-only scope)** | **FIRST_TIME_DECISION_HERE** | the narrowing of the current specification to a single security branch is decided here and has no prior tracked home |

**Token homonymy, explicitly resolved.** The token `OD-1` is used by **two different surfaces** — the
reproducibility-recovery design line and this evidence-DAG line — and its two readings are **not the
same question**. This record decides the **evidence-DAG** reading only, cites it in the governed
specification under the **non-homonymous** token `OD-1(a)`, and names both surfaces here so that no
reader merges them. The recovery-design reading remains exactly as its own surface records it.

**State-surface status of DR-1…DR-5.** Those five tokens were recorded **undecided** on the formal state
surface at the time of this decision. This record does not edit that surface; the same turn's independent
state reconciliation lane records the design decisions forward there, and until that happens the tokens
must be read as **decided at design scope in this record** and **still undecided on the state surface for
any runtime purpose**. No runtime authorization follows from either reading.

---

## 5. Explicit exclusions — what this record does NOT decide or authorize

**NOT decided here, and NOT authorized by this record:**

1. **live probe** of any kind;
2. **real execution** of any generation, stage, or worker;
3. **Gate promotion** of Gate 0 or any other gate;
4. **provider / network activity** of any kind, including model inference, transport or egress;
5. **protected / archive / scored / held-out media** access or processing;
6. **`OD-7` live-run behavior** — `OD-7` is **not** decided, not pre-empted, and not resolved by
   implication anywhere in this record or in the governed specification;
7. **any future `OD-1(b)` execution** — and any `OD-1(b)` requirement not expressed as a new owner
   ruling plus a new specification revision;
8. **the future Generation-B runtime policy decision** — a separate pre-execution artifact under
   `CANONICAL_CONTRACTS.md` §5;
9. **implementation, implementation planning, build, signing, dependency installation, and model
   download**;
10. **any change to `docs/architecture/CANONICAL_CONTRACTS.md`, the governing C² specification, the
    frozen revision-9 plan, the historical recovery design, historical reviews, or canonical `main`.**

**Exclusions are part of the decision.** A consumer that needs any item in this section must obtain a
new, separate, explicit authorization; this record cannot be cited as one, and no field of it may be
widened by implication.

---

## 6. Supersession and revocation semantics

1. **Supersession is explicit and forward-only.** A later durable record supersedes this one **only if**
   it (a) declares a `decision_record_id` of its own, (b) names
   `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` in its `supersedes` field, (c) declares an
   `authority` at least equal to this record's, and (d) is itself repository-resolvable at a tracked
   path. Silence, later commit dates, or prose in a run ledger do **not** supersede this record.
2. **Revocation is explicit.** A revocation names this record in `revocation_ref` and states the
   revoking authority. A revoked record is **not** erased: it is preserved and marked revocable, in the
   same way an expired policy decision never erases the immutable provenance it governed.
3. **`OD-1(b)` reconsideration trigger.** `FUTURE_OD1_B_REQUIRES_NEW_OWNER_RULING_AND_SPEC_REVISION`.
   A future desire to use `OD-1(b)` requires **both** a new owner ruling recorded as its own durable
   decision record **and** a new revision of the governed specification that defines the machinery
   `OD-1(b)` needs. Neither is created, implied, or pre-authorized here. Editing the governed
   specification to re-admit an executable `OD-1(b)` branch without a new owner ruling is
   **not permitted**.
4. **Design authority does not become runtime authority by age.** Continued existence of this record,
   and continued citation of it by the governed specification, confer no runtime authorization on any
   generation. Runtime authorization is only ever the §5 policy decision of §2.2, evaluated at use
   time.
5. **Conflict rule.** If this record conflicts with the governing C² specification, the revision-9
   plan, `CANONICAL_CONTRACTS.md`, or an explicit direct owner instruction, the higher authority
   controls and the conflict is recorded rather than silently resolved.

---

## 7. What a consumer may and may not conclude

**May conclude:** that the design decisions of §4 were taken, are durably recorded at a
repository-resolvable path, and may be cited by the governed specification as its design authority;
and that the governed specification's `OD-1(a)`-only scope is a recorded design decision, not an
unstated assumption.

**May not conclude:** that any owner act is cryptographically attested; that any runtime policy
decision exists; that implementation, execution, probing, egress or promotion is authorized; that
`OD-7` is decided; that `OD-1(b)` is foreclosed forever; or that this record replaces the future
Generation-B runtime policy decision required by `CANONICAL_CONTRACTS.md` §5.

---

## 8. Provenance of this record

| Item | Value |
|---|---|
| `record_path` | `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` |
| `introducing_commit` | recorded **forward only** by the introducing turn's run ledger and closeout |
| `record_blob_id` | recorded **forward only** by the introducing turn's run ledger and closeout |
| `record_sha256` | recorded **forward only** by the introducing turn's run ledger and closeout |
| `self_reference` | **NONE** — this file contains no commit SHA, tree SHA, blob id or digest of itself |
| `governing_spec_citation` | the governed specification cites this record by its `decision_record_id` and its `record_path` |
| `personal_values` | **NONE** — no certificate common name, email address, personal name, team-identifier string, or local user-path value appears in this file |
