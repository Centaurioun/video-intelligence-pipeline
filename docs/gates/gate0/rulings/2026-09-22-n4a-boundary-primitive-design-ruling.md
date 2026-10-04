# Gate-0 N4a Boundary Primitive — Successor Design Ruling

**Status:** `DURABLE_SUCCESSOR_DESIGN_DECISION_RECORD` — design/specification authority only.

This record authorizes no implementation, implementation plan, build/sign execution, Generation-B
execution, live Stage-B execution, provider/model call, runtime policy decision, or Gate promotion.

---

## 1. Decision-record identity

| Field | Value |
|---|---|
| `decision_record_id` | `GATE0-N4A-BOUNDARY-PRIMITIVE-DESIGN-RULING-2026-09-22` |
| `record_class` | `SUCCESSOR_DESIGN_AUTHORITY_RECORD` |
| `decision_time` | `2026-09-22` |
| `governed_spec_path` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| `approved_architecture_token` | `G0-N4A-OPTION-B-D1` |
| `predecessor` | `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` |
| `supersedes` | `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` |
| `supersession_scope` | `N4A_BOUNDARY_PRIMITIVE_AND_DIRECTLY_DEPENDENT_SPEC_SEMANTICS_ONLY` |
| `cryptographic_owner_attestation_claimed` | `false` |

The predecessor record is
`docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`.
This successor **supersedes that authority only to the limited extent necessary** to add the
owner-approved N4a boundary primitive, its direct graph/schema consequences, and the phase/evidence-source
semantics required for later re-verification. Every predecessor decision not expressly changed below
remains governing and is preserved.

This record deliberately carries no commit SHA, tree SHA, blob id, or digest of itself. Those identities
can only be recorded forward after the record exists.

---

## 2. Owner approval and provenance

The owner explicitly approved `G0-N4A-OPTION-B-D1` and authorized preparation of a Revision-7 successor
specification revision plus the corresponding durable successor design-ruling record. The repository
record of that approval is:

`docs/agent-runs/run-20260922-chatgpt-first-remaining-work-execution-v1/g0-n4a-option-b-d1-owner-approval.md`

at `planning/chatgpt-first-remaining-work-v1@aca402721f94672d61e14cda04b4678795ba6a87`.

The approved architecture analysis is:

`docs/agent-runs/run-20260922-gate0-n4a-architecture-review-v1/n4a-retention-options.md`

at `review/gate0-n4a-retention-architecture-v1@87397176cea1c33d0bf4b1a48743dde0f1f6b74e`.

The supported provenance claim is **repository-recorded explicit owner approval plus
repository-resolvable design authority**. **No cryptographic owner attestation is claimed.**

---

## 3. Successor decision

### 3.1 Existing node, no new node

The N4a boundary primitive is absorbed into the existing verifier-owned `S9`
`SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL`. **No new evidence-DAG node is created.**

Its durable home is a closed nested object in `S9/identity.json`, named
`n4a_boundary_primitive`, containing exactly the approved minimal boundary commitments:

- `format` — fixed schema discriminator `N4A_BOUNDARY_PRIMITIVE_V1`;
- `renderer_input_sha256` — SHA-256 measured by the verifier over the exact canonical `S1` bytes
  passed through the governed renderer handoff;
- `renderer_input_octets` — octet count of that exact renderer handoff;
- `signer_entitlements_sha256` — SHA-256 measured by the verifier over the exact `S2` entitlement
  bytes passed through the governed signer handoff;
- `signer_entitlements_octets` — octet count of that exact signer handoff.

The primitive contains no path, scratch reference, raw-discovery value, certificate identity, standalone
team identifier, runtime-policy selector, or predicate-result boolean.

### 3.2 Measurement and exact-preimage law

The four measured values above are produced by the **verifier-owned N4a boundary** from the exact immutable
byte objects it hands onward. They are not accepted from the producer, build script, runtime-adapter result,
caller-supplied path, ledger row, or an existing predicate result.

`S7` remains the durable exact-preimage home for `S1`, `S2`, and `S3`. The new SHA-256 values are
therefore content commitments to already retained exact preimages; the preimages are not duplicated in
`S9`.

If the boundary cannot guarantee that the bytes measured are the same immutable bytes actually consumed
by the renderer or signer, the governed event fails closed. Hashing before or after an uncontrolled
mutable-path window is not admissible evidence.

### 3.3 Graph consequence

Revision 8 shall add:

`S9 ⟸ S1 / RECORDS_IDENTITY`

to `TABLE-EDGES`.

The existing `S9 ⟸ S2 / RECORDS_IDENTITY` relation remains and covers the signer-handoff commitment.
No `S9 ⟸ S3` edge is introduced because the approved primitive serializes no `S3`-derived value.
The new edge is rank-valid: `rank(S1)=1 < rank(S9)=4`. No rank or node addition is required.

### 3.4 Predicate truth conditions are preserved

The truth conditions of `P3a`, `P3b`, and `P4` are **not weakened and are not replaced**:

- `P3a`: the renderer handoff is frozen `S1` and nothing else;
- `P3b`: the effective write root from that exact `S1` resolves uniquely and agrees with `S3`'s
  declared root and provenance token;
- `P4`: the exact signer-handoff entitlement bytes equal `S2` byte-for-byte and the renderer consumed
  frozen `S1`.

The successor changes the **durable evidence source used to re-establish those existing truths**, not the
truths themselves.

### 3.5 Tier-1 rows 2 and 4 become phase-explicit

Revision 8 shall preserve the existing predicates while making the phase and evidence source explicit.

**Pre-entry capability evaluation:**

- Tier-1 row 2 proves that the implementation exposes a verifier-owned, no-re-discovery renderer handoff
  and fails closed on a forced bypass/re-render attempt.
- Tier-1 row 4 proves that the signer boundary measures the actual signer input and fails closed on a
  substituted signer input.
- This phase proves capability. It does not claim that a future N4a event has already occurred.

**Generation re-assertion and later repository-only evaluation:**

- row 2 re-derives `P3a` and `P3b` from `S9.n4a_boundary_primitive` plus exact `S1`/`S3` bytes
  inherited from parent `S7`;
- row 4 re-derives `P4` from the same primitive plus exact `S2` bytes inherited from `S7`;
- missing, malformed, generation-incoherent, non-resolvable, or mismatching primitive evidence fails closed;
- later repository-only evaluation does not rerun N4a and does not claim to re-observe the past event.

`S11` predicate results are **not primitive evidence**. A later verifier must recompute the relevant
comparisons from the retained N4a primitive and retained exact preimages; it must not trust an `S11`
`SATISFIED`/`PASS` result as evidence that the historical boundary event occurred.

### 3.6 Retention, reference, privacy, and self-reference consequences

The two new SHA-256 evidence values use existing `P20` Mode A `RETAINED_OBJECT`: their exact preimages
are retained in `S7` and remain reachable in the additive `S9`/`S13` lineage. No new `P20` mode is
created.

The primitive adds no new `P19` reference class. Its SHA-256 and octet values are evidence values, not a
new reference type; the retained preimages continue to resolve through the existing retained-object model.

All primitive fields are known before commit `B` exists. None contains `B`'s commit SHA, `B`'s tree
SHA, `identity.json`'s blob id, or another value that depends on itself. `S10` remains the forward-only
home for `B`'s post-creation commit/tree/member object identities.

The existing privacy rule is preserved without widening. The complete signed application remains
prohibited from tracked retention. The primitive does not retain raw discovery, duplicate path values,
certificate common name, email address, personal name, designated-requirement expression, standalone team
identifier, or scratch bytes.

---

## 4. Preserved predecessor authority

Except for the narrow amendment in §3, the 2026-09-20 predecessor ruling remains authoritative.
In particular, this successor preserves:

- A′ as the privacy-reduced, content-addressed `S9` architecture;
- `OD-1(a)` / B1 retained and mandatory;
- verifier-derived security truth and authority binding;
- Tier-1 enforcement before Generation-B execution;
- the governed minimal-projection rule;
- the complete-signed-`.app` retention prohibition;
- `GENERATION_SCOPED_ONLY` and the absence of a standing authorization;
- the signing-identity privacy/minimization rule;
- Generation A as sealed historical failure;
- the separation between design authority and any future runtime policy decision.

No unaffected Revision-7 decision is reopened by this record.

---

## 5. Explicit non-authorization

This ruling authorizes **NO**:

- implementation;
- implementation-plan creation or modification;
- build or signing execution;
- Generation-B execution;
- live Stage-B execution;
- provider or model call;
- runtime policy decision;
- Gate promotion.

It also does not authorize protected/archive-media processing, dependency/model download, canonical-main
integration, destructive Git operations, or any widening of the approved evidence/privacy boundary.

---

## 6. Revision-8 representation boundary

A Revision-8 specification may express only the approved delta above and its mechanically necessary
consistency updates: successor authority/predecessor identity, the existing-`S9` closed-schema extension,
the `S9 ⟸ S1` edge, the resulting edge-count echo, phase/evidence-source wording for Tier-1 rows 2 and 4,
and directly dependent verification/retention/re-verification wording.

If representing `G0-N4A-OPTION-B-D1` would require a new node, a new retention mode, a new reference
class, a privacy-rule widening, a weakened `P3a`/`P3b`/`P4` truth condition, or another architectural
choice not already approved, work must stop for an additional owner decision rather than improvise.
