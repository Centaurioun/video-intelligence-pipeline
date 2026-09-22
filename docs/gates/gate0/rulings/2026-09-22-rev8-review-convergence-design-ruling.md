# Gate-0 Revision-8 Review Convergence — Successor Design Ruling

**Status:** `DURABLE_SUCCESSOR_DESIGN_DECISION_RECORD` — specification/design authority only.

This record authorizes specification representation of the decisions below. It authorizes **no**
implementation, implementation-plan modification or execution, build/sign execution, Generation-B
execution, live Stage-B execution, provider/model call, model/dependency download, protected/archive-media
execution, runtime-policy decision or `ALLOW`, Gate promotion, canonical-main integration, or destructive
Git operation.

---

## 1. Decision-record identity and authority chain

| Field | Value |
|---|---|
| `decision_record_id` | `GATE0-REV8-REVIEW-CONVERGENCE-DESIGN-RULING-2026-09-22` |
| `record_class` | `SUCCESSOR_DESIGN_AUTHORITY_RECORD` |
| `decision_time` | `2026-09-22` |
| `governed_spec_path` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| `immediate_design_predecessor` | `GATE0-N4A-BOUNDARY-PRIMITIVE-DESIGN-RULING-2026-09-22` |
| `root_design_predecessor` | `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` |
| `supersession_scope` | `REV8_REVIEW_CONVERGENCE_AD_R8_01_02_03_AND_DIRECTLY_DEPENDENT_SPEC_SEMANTICS_ONLY` |
| `cryptographic_owner_attestation_claimed` | `false` |

The certified specification predecessor remains Revision 7 at
`9c9d1f7e63b7015cf628aadfd493210a430c02f7`, spec blob
`c2011ad8874a24d8d3459e20cf6d89d53472ccc1`.

The immediate design predecessor is
`docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`, which selected
`G0-N4A-OPTION-B-D1`. The root predecessor is
`docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`.

This record becomes the current successor design authority for the governed specification only to express
AD-R8-01, AD-R8-02, AD-R8-03 and their mechanically necessary dependent semantics. It supersedes the
immediate design predecessor **only within that enumerated convergence scope**. It does **not** erase,
rewrite or invalidate either predecessor. The 2026-09-22 B+D1 ruling remains historical authority for the
approved N4a primitive; the 2026-09-20 ruling remains governing for every unaffected decision. Where
AD-R8-03 necessarily clarifies the inherited P20 treatment of the authority design record, this record is
the explicit later authority for that one enumerated point.

This record deliberately carries no commit SHA, tree SHA, blob id or digest of itself. Those identities
can only be recorded forward after the record exists.

---

## 2. Owner-delegated provenance

The independent Revision-8 review converged on seven material blockers in
`docs/agent-runs/run-20260922-gate0-rev8-independent-review-v1/consolidated-finding-register.md`.

The owner/user delegated selection of the necessary solution path to the moderator. The durable record is:

`docs/agent-runs/run-20260922-gate0-rev8-independent-review-v1/owner-delegated-architecture-direction.md`

at
`review/gate0-rev8-moderator-convergence-v1@94809512f5ff9f4d34d0869a3e25ad6efe75786d`,
blob `8f1120cca42e3391219b0f221f540823f2a90700`.

That record freezes AD-R8-01, AD-R8-02 and AD-R8-03 for one corrected successor specification candidate.
The supported provenance claim is **explicit conversational delegation durably recorded in the
repository plus repository-resolvable design authority**. **No cryptographic owner attestation is
claimed.**

The earlier owner approval of `G0-N4A-OPTION-B-D1` remains historical provenance at
`planning/chatgpt-first-remaining-work-v1@aca402721f94672d61e14cda04b4678795ba6a87`, approval-record blob
`c83eca5ee9c397c8ad06b7fa02c8f35ed44b9562`. This convergence ruling does not rewrite it.

---

## 3. Frozen successor decisions

### 3.1 AD-R8-01 — two-surface N5 / S8 subject model

1. The verifier-owned, generation-scoped, sealed signed application produced at N4a is the lawful
   **event-time operational subject** for N5's `codesign -d --entitlements :-` extraction.
2. That signed application is verifier-controlled, generation-scoped and transient. It is not
   caller-selected, producer-selected or a tracked evidence home.
3. Commit `B` remains the durable privacy-reduced seal/projection and identity anchor. It does not retain
   the complete signed application.
4. N5 captures exact `S8_VERIFIER_EXTRACTION_BYTES` from the transient event-time subject and those exact
   bytes are retained byte-exact into `S13`.
5. Later repository-only B1 verification hashes the retained exact S8 bytes. It does **not** re-run
   `codesign` against commit `B`.
6. Later repository-only seal verification may use `B` and its retained projection only for subjects
   that `B` actually contains.
7. The payload-to-S8 transform remains `OPTIONAL / EXTRA / NON_LOAD_BEARING`.
8. Full signed-application tracked retention remains prohibited.

The event-time operational subject and durable repository audit subject are therefore intentionally
different surfaces. Their roles must never be collapsed.

### 3.2 AD-R8-02 — deterministic non-personal canonical execution root

The selected contract is `VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1`.

For any Generation-B-capable execution, the verifier constructs exactly one generation-scoped canonical
execution root:

`/private/tmp/vip-gate0/<generation_identity>/root`

where `<generation_identity>` is the verifier-derived generation identity already governed by the
specification. Before renderer invocation the verifier materializes the renderer-visible execution layout
under that root. Every path-valued S1 entry consumed by the renderer is an absolute path within that
generation root. The renderer actually consumes those canonical absolute paths; S1 is never redacted or
rewritten after consumption.

The canonical layout is verifier-selected and verifier-materialized. Producer/caller-selected aliases are
not admissible. Symlinks or other indirections that resolve outside the canonical generation root are not
admissible. Scratch/staging remains non-authoritative and is never a durable evidence home merely because
it supplies the canonical execution layout.

A generation fails closed before any tracked generation evidence is committed if a renderer-effective S1
path contains a concrete local username or user-home prefix, is outside the canonical generation root, or
was selected through a producer/caller alias. No cloud service, provider call, protected/archive media or
real execution is authorized by this representation rule.

### 3.3 AD-R8-03 — P17 authority-record digest is P20 Mode A

1. P20 remains exactly two modes:
   `RETAINED_OBJECT` and `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`.
2. P19 remains exactly four reference classes.
3. `AUTHORITY_DESIGN_RECORD_REFERENCE` remains existing arm (d).
4. The immutable current successor design-record bytes are a retained repository authority object.
5. The P17 digest of those exact bytes recorded in S10/S11 is ordinary Mode-A
   `RETAINED_OBJECT` evidence.
6. Arm (d) resolves the full authority tuple and thereby resolves both the immutable authority-record
   bytes at the tuple's repository path/commit/blob and the recorded digest of those exact bytes.
7. No third P20 mode, fifth P19 class, producer-selectable exemption or mode-less treatment exists.

The former P20 design-record “Exemption” is superseded and must not survive in the successor
specification.

---

## 4. Required coupled closure

The same successor specification must also close the independently adjudicated non-architecture blockers:

- CR-01: mechanically prove same-invocation N4a-measurement → N4b-serialization continuity, rejecting
  recomputation, prior-generation replay, matching-value injection and alternate producer/build/runtime
  sources;
- CR-02: repair stale internal references;
- CR-03: close the exact S3 field census and truthful consumer bindings;
- CR-04: declare a closed normative V-20 token set.

No new DAG node is authorized for those repairs. P3a/P3b/P4 truth conditions remain unchanged. S11
predicate results remain non-primitive evidence.

---

## 5. Preserved architecture and explicit non-supersession

Except for §§3–4 above, all predecessor architecture remains governing, including:

- A′ as the privacy-reduced, content-addressed S9 architecture;
- `OD-1(a)` / B1 retained and mandatory;
- verifier-derived security truth and authority binding;
- Tier-1 enforcement before any Generation-B execution;
- complete signed-application tracked-retention prohibition;
- `GENERATION_SCOPED_ONLY` and absence of standing authorization;
- minimal signing-identity projection and raw-discovery prohibition;
- Generation A as sealed historical failure;
- runtime-policy separation under `CANONICAL_CONTRACTS.md`.

This ruling does **not** supersede or amend `CANONICAL_CONTRACTS.md`, the governing C² specification,
either frozen implementation plan, historical review/certification evidence, the failed Revision-8
subject, reviewer memos, moderator records, Gate controller state, or canonical `main`.

---

## 6. Explicit non-authorization

This ruling authorizes only representation of the frozen decisions in one successor specification
candidate plus remediation-run documentation.

It authorizes **NO** implementation; implementation-plan modification, approval or execution; build/sign;
Generation B; live Stage B; provider/model activity; dependency/model download; protected/archive-media
processing; runtime policy or `ALLOW`; Gate promotion; canonical-main integration; destructive cleanup;
or historical-evidence rewriting.

Independent review and any later owner approval remain separate future acts.
