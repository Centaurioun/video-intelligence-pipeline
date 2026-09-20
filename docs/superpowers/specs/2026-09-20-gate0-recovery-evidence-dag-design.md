# Gate-0 Recovery **Evidence DAG** — Design Specification — **REVISION 2**

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision`
**Author:** Gate-0 coordinator (DeepSeek Harness, `deepseek-flash` / reasoning `high`), sole canonical integrator.
**Revision identity:** **REVISION 2.** Supersedes revision 1 in place — the 774-line
`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_DRAFT` (blob `33278b3b60f2a918cf8143a41503a16d08d0e675`, sha256
`ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42`), which failed independent final review
(`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_REVIEW_FAILED`, eighteen material groups `P-MB-1`…`P-MB-18`).
This is a coherent rewrite, not a patch set appended to the old text.
**Spec-writing base SHA:** `edfbd67dac384d417c460a1dc53fd714dc9c9b5f`.
**Canonical `main`:** `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` — unmodified, verified at both boundaries.
**Architecture authority:** `docs/audits/2026-09-20-gate0-build-output-identity-architecture-review.md`.
**Selected architecture:** **A′** — privacy-reduced, content-addressed, CDHash-anchored build-output
evidence projection, **absorbed by the existing node `S9`**.

**Status:** `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_DRAFT`. A **design specification**: not a
certification, not an implementation plan, not an implementation authorization. **No `PASS` is claimed**
for Gate 0, Stage B, this specification, or any generation, and no runtime test is claimed to have been
executed. Every figure labelled `MEASURED` was read from repository bytes or the preserved local Stage-B
fixture during this turn, read-only.

---

## 1. Authority, revision identity, and scope

| Item | Identity | State |
|---|---|---|
| Shared contracts (DO NOT MODIFY) | `docs/architecture/CANONICAL_CONTRACTS.md`, blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | byte-unchanged |
| Governing C² specification | `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` rev-6, FINAL-OWNER-APPROVED, blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | byte-unchanged |
| Frozen v3 implementation plan | `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` rev-9, blob `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | byte-unchanged |
| Historical recovery design | `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`, blob `1454b4649872905ef49d12191ddfaf6e96d0481d` | byte-unchanged; not patched again |
| Architecture authority; revision-1 failure record; local-defect interaction matrix; formal state surface | `docs/audits/2026-09-20-gate0-build-output-identity-architecture-review.md`; `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md`; `docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-F-local-defect-interaction.md`; `docs/gates/gate0/COORDINATOR_STATE.md` | byte-unchanged |

### 1.1 What revision 2 changes (ten structural deltas)

| # | Revision-1 defect | Revision-2 disposition |
|---|---|---|
| 1 | The rank assignment was unsatisfiable: `S2` rendered from `S1` **and** consumed `S3`'s recorded value while all three shared a rank; `S6` embedded `S5`'s identity at the same rank | Ranks rebuilt and verified edge by edge (§4.3–§4.5): `S2` rank 2 with both dependencies at rank 1; `S5` rank 0, `S6` rank 1 |
| 2 | `→` carried two opposite meanings; `V-4` was recorded `PASS` while falsified | Two disjoint symbols (`⟸` dependency, `≺` execution order; `→` forbidden) plus one machine-readable edge table (§4.4) that **is** the graph |
| 3 | The build output had no identity-bearing home; `P9` used a producer-authored path and its `S9` clause was self-referential | `N4a` writes into a verifier-constructed `O_EXCL` destination; `N4b` seals the privacy-reduced projection as commit `B`; `S9` **is** that seal and is the one measurement subject (§7) |
| 4 | `S7`'s commit SHA had no resolvable home | Four reference classes with explicit resolution arms, including `COMMIT_OBJECT_REFERENCE` (§8.4) |
| 5 | The resolver enumerated one candidate per ancestor commit, making "exactly one admissible candidate" unsatisfiable and `OD-1(b)` unreachable | Candidate identity `policy_decision_id` with a canonical introducing commit, dedup and divergent-blob handling (§9.3) |
| 6 | The "no valid ruling" default had no representable lifecycle; `S5` was unconditionally present; `STANDING` was simultaneously admitted and forbidden; `baseline_value` could parameterize B1 | `S5` is **conditional/nullable** and the default continues under the retention branch (§9.4); `STANDING` removed from every vocabulary and predicate; `baseline_value` **deleted**; the constant is normative authority (§9.2, §9.7) |
| 7 | `P16`'s permitted entitlement-key constant was never declared | `PERMITTED_ENTITLEMENT_KEYS` and `PROHIBITED_ENTITLEMENT_KEYS` declared with C² authority, derived from the unchanged renderer, never from the measured bundle (§9.6) |
| 8 | Zero candidates owned two codes; two codes were dead; two predicate conditions had no code | One code per semantic condition; dead codes removed with a reachability argument; every predicate maps to a reachable code or an explicit deterministic result (§12) |
| 9 | Raw discovery could still reach the tracked ledger; `S4` retained the designated-requirement form and team identifier | Both closed: the ledger is inside the prohibition; only digests required by a **named** predicate are retained (§11) |
| 10 | `TARGET_SAFETY_NOT_VALIDATED` had no producer, node or predicate; `N8` was incomplete and direction-blind, with a resolved owner question as prerequisite #10 | Target safety **removed from this graph and deferred** to the governing C² rev-6 §11.5 / `C15` contract, with a written re-entry trigger, because a seal-derived inventory cannot be bound by an offline artifact (§13.4); `N8` rewritten from first principles — twenty-three rows with gate coverage of every predicate, no `OPEN-B2` row, a named evaluator and a recorded result (§13.2) |

### 1.2 Scope

This specification does **not** authorize implementation, a plan, a live probe, or a generation execution.
It does **not** rewrite the C² specification, the revision-9 plan, the historical recovery design, the
architecture reviews, or `COORDINATOR_STATE.md`. It does **not** claim cryptographic attestation of any
owner act (§9.7). It does **not** reopen the architecture selection: Options A (tracked signed bundle), B
(machine-local CAS), C (identity manifest only) and the D variants were compared in the architecture
authority, and A′ is the only candidate satisfying all three principles of §2. Repository evidence would
have to prove A′ internally impossible; this turn found none.

---

## 2. Selected architecture and the owner rulings applied

**Three non-collapsible principles.** *(P-A)* A path is not identity: the measurement subject is never
selected by a producer-authored path or a caller-supplied argument. *(P-B)* A digest is identity only for
the bytes actually measured: an independent expected identity must exist for those bytes. *(P-C)*
Retention is what makes later re-measurement possible: the measured bytes need a durable, independently
re-resolvable home.

**The object.** The tracked object created at the build boundary is **`SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL`**
— a **privacy-reduced projection** of the signed build output, committed as commit `B`. It is **not** the
naive complete signed `.app` byte tree, and it is **not** the exact signed bundle. The exact signed output
exists transiently at `N4a`; the seal permanently retains only the governed bytes and digests required for
later independent verification (§7.3). Because the Requirements and CMS blobs are intentionally elided,
the sentence *"the exact signed bundle is retained"* is **false** and must never be written about this
design.

| Ruling | Application |
|---|---|
| **OD-1(a)** SELECTED | Historical baseline condition **B1 remains active**. The governing baseline object is the verifier-derived codesign entitlement extraction from the signed build output. Generation-local reproducibility **does not** replace B1 and is strictly weaker (§10). |
| **OD-4** | `B1` evaluates `sha256(S8_VERIFIER_EXTRACTION_BYTES)` byte-exactly against the normative constant; the extraction is retained as post-build evidence with the derivation and retention semantics of §7.5. |
| **OD-6** | Generation B **must not** execute before the required Tier-1 machine enforcement exists and verifies. There is no procedural Tier-0 Generation-B execution path (§13.2). |
| **OD-8** | YES for the **design scope** of the required verifier/allowlist strengthening, including the production host surface required to make verifier-derived bundle evidence real. No implementation is authorized by this turn. |
| **OD-9** | YES, **only** for the governed privacy-reduced build-output evidence projection defined by A′. Tracking the naive complete signed `.app` bundle is **not** authorized. |
| **OD-C1** | Track **only** the governing minimal projection. No human-readable certificate common name, email address, personal name, or raw host discovery may appear in new tracked evidence (§11). |
| **`OPEN-B2`** | RESOLVED for this design as **`GENERATION_SCOPED_ONLY`**. `STANDING` rulings are not admissible anywhere (§9.2, §9.3). |

Generation A remains historical failure and is never laundered.

**Provenance of these rulings — stated honestly.** They are **design rulings given by the direct owner
instruction for this revision**, and they are recorded as a durable tracked home in this turn's ledger
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/ledger.md`. They are **not** yet
reflected in the formal state surface `docs/gates/gate0/COORDINATOR_STATE.md`, which this turn is
forbidden to modify and which still records `OD-1`…`OD-9` as undecided; `grep -rn GENERATION_SCOPED_ONLY .`
returns no hits at this base. A revision of this specification must not cite an owner ruling whose only
home is prose: the resolution of `OPEN-B2`, the `OD-1(a)` selection and the `OD-9` design-scope grant are
recorded in the ledger above, and a future turn that resolves them in the governing state surface must
update this section by reference.

---

## 3. Artifact model

### 3.1 Nodes

`S0`…`S13` are retained from the architecture authority. Every node has exactly one creating stage, exactly
one owner and at least one named consumer. Rank is the dependency position (§4.3).

| ID | Semantic name | Purpose | Created at | Owner | Identity / digest home | Rank |
|---|---|---|---|---|---|---|
| `S0` | `HISTORICAL_HEAD` | pre-existing substantive head plus Generation A's sealed terminal record; ancestry anchor | by reference | repository history | its commit SHA | 0 |
| `S1` | `EFFECTIVE_RENDER_INPUT_SNAPSHOT` | deterministic, canonical, privacy-minimal representation of **exactly** the inputs the renderer consumes, including the effective write root | `N2` | producer | bytes pinned in `S7`; digest recorded in `S11` | 1 |
| `S2` | `RENDERED_ENTITLEMENTS` | the exact rendered entitlement bytes intended for signing | `N2` | producer | bytes pinned in `S7`; digest in `S11`; sealed-payload binding in `S9` | 2 |
| `S3` | `RUN_CONFIG` | exact `argv`; the **declared** output root and its **closed-vocabulary provenance token**; `execution_mode`; the **verifier-derived generation identity echo**; applicable spec/plan blobs; the **echoed** ruling reference; the target-safety reference. `S3` carries **no** copy, digest, path reference or subtree of `S1` (§4.5) | `N2` | producer | bytes pinned in `S7`; digest in `S11` | 1 |
| `S4` | `SOURCE_IDENTITY` | **pre-build, bundle-independent** tool/source blobs and version identity, plus the **pre-build declared** signing-policy values (bundle identifier, and the signing-identity policy the renderer and signer consume). **No post-build value may appear in `S4`** (§11.4) | `N1` | producer | bytes pinned in `S7`; digest in `S11` | 1 |
| `S5` | `OWNER_RULING` | the external generation-scoped security-branch decision — **conditional / nullable** (§9.4) | before the generation, owner-authored | owner | referenced by authority ref, path, blob, introducing commit, strict ancestry and `policy_decision_id`; never self-digested | 0 |
| `S6` | `OWNER_DELTA` | explicit supersession delta — present **only** on the `OD-1(b)` path | before the generation, owner-authored | owner | same reference form as `S5` | 1 |
| `S7` | `PREBUILD_ANCHOR` — commit `A` | content-addressed commit of the immutable pre-build set | `N3` | producer (commit creation only; content is `S1`…`S4`) | its own commit SHA, assigned by the container; no path inside its tree records it | 3 |
| `S9` | `SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL` — commit `B` | the privacy-reduced projection of the build output `N4a` produced; **the one lawful measurement subject**. Its `identity.json` carries the signing-time-stable CodeDirectory identity class, the slot digests, and the **elided-blob digests** — the only lawful home for post-build derived values | `N4b` | **verifier** | commit `B`'s SHA and the CodeDirectory identity class recorded in the seal (§7.5) | 4 |
| `S8` | `S8_VERIFIER_EXTRACTION_BYTES` | verifier-derived operational entitlement extraction bytes | `N5` | **verifier** | digest recorded in `S10`; retained in `S13`'s tree | 5 |
| `S11` | `VERIFICATION_RECORD` | predicate results; anchored-set re-check; resolved branch; B1 result; independent resolution of `S5`; the gate record; the derived target-safety state | `N6a` | producer | digest recorded in `S10` | 6 |
| `S12` | `REPRODUCIBILITY_ATTESTATION` | deterministic re-render proof; non-vacuity controls; verifier-computed supersession delta | `N6b` | producer | digest recorded in `S10` | 7 |
| `S10` | `RESULT_MANIFEST` | post-build digest home; created **last** among result artifacts; self-excluding; carries the ruling-consumption record | `N6c` | producer | self-excluding; integrity comes from `S13`'s tree | 8 |
| `S13` | `EVIDENCE_PACKAGE` — commit `E` | pure-addition descendant of `S7`; the retention and audit surface | `N7` | producer | content-addressed commit SHA | 9 |

**Digest homes are single-valued.** `S1`…`S4` are pinned by the `S7` commit; the verifier computes their
digests at `N5` and records them in `S11`. `S8`, `S9`, `S11`, `S12` are recorded in `S10`. **No path inside
`S7`'s tree records `S7`'s own SHA**, and no path inside `B`'s tree records `B`'s own SHA: such an artifact
would have to contain the hash of the commit containing it, which has no fixed point. Their commit
identities are recorded forward only, in `S10` and in the tracked run ledger.

### 3.2 Conditional nodes, dropped historical nodes, counts

`S5` is **conditional / nullable**: it exists if and only if at least one admissible generation-scoped
ruling resolves (§9.3). When it does not, `resolved_branch = OD1_RETAIN`, `b1_mandatory = true`, and
`S3`'s echoed reference carries `NO_ADMISSIBLE_RULING`. `S6` is **conditional**: it exists only on the
`OD-1(b)` path. **Declared node count = 14. Always-present node count = 12** — the two must not be
conflated. Dropped from the historical design: `A17` (a redundant anchor digest home and the direct cause
of the `A14↔A17` cycle; the anchor set is a verifier constant), `A12` (its surviving content is a subset of
`S3`), `A16` (split by immutability timing only; no path has both a pre-build and a post-build half), and
the pre-build `MANIFEST.sha256` (`S7`'s Git tree **is** the manifest).

| Quantity | Count | Checkable as |
|---|---|---|
| Nodes | **14** (`S0`…`S13`) | count of §3.1 rows |
| Always-present nodes | **12** (`S5`, `S6` conditional) | §3.2 |
| Stages | **9** (`N0`…`N8`) | count of §4.1 rows |
| Sub-stages | **5** (`N4a`, `N4b`, `N6a`, `N6b`, `N6c`) | count of §4.2 rows |
| Rank groups | **10** (ranks `0`…`9`) | §4.3 |
| Dependency edges | **38** | count of §4.4 rows |
| Declared non-edges | **7** | count of §4.5 rows |
| Predicates | **26** (`P1`…`P26`) | count of §6.2 rows |
| Distinct failure codes | **33** | count of §12.1 rows |
| Indexed invariants | **12** (`I-1`…`I-12`) | §5 |
| Verification checks | **28** (`V-1`…`V-28`) | §14 |

---

## 4. Stage order, rank model, and the explicit edge table

### 4.1 The nine stages

| Stage | Action | Writes | Fails closed on |
|---|---|---|---|
| **N0** | Record `S0` (pre-existing head plus Generation A's sealed terminal record), by reference | nothing | — |
| **N1** | Resolve the external owner ruling, if any (`S5`; `S6` only on the `OD-1(b)` path); freeze `S4` | `S4` | the owner-ruling codes of §12.1 — **except** `OWNER_RULING_ABSENT`, which resolves the default and continues (§9.4) |
| **N2** | Capture `S1`; render `S2` from `S1` **only**; write `S3` | `S1`, `S2`, `S3` | `RENDER_INPUT_NOT_FROZEN`, `OUTPUT_ROOT_AMBIGUOUS`, `GENERATION_IDENTITY_COLLISION` |
| **N3** | Freeze `S7` (commit `A`, parent `S0`) adding **exactly** `{S1,S2,S3,S4}`; re-read every anchored path from the commit object | `S7` | `PREBUILD_ANCHOR_NOT_FROZEN` |
| **N4** | Build/sign into the verifier-constructed sealed destination, then seal: sub-order `N4a ≺ N4b` (§4.2) | `S9` (the destination is scratch, never a tracked path) | `SIGNING_ENTITLEMENTS_NOT_FROZEN`, `SIGNING_IDENTITY_DRIFT`, `BUILD_OUTPUT_SEAL_NOT_FROZEN`, `SEAL_PROJECTION_ELISION_INVALID` |
| **N5** | Verifier measurement, read-only over `B`'s tree: object re-read; `S8` derivation; signing-identity re-read; entitlement-key closure | `S8` | `SIGNED_BYTES_NOT_VERIFIER_DERIVED`, `FROZEN_EVIDENCE_MUTATED_BY_BUILD`, `ENTITLEMENT_ALLOWLIST_VIOLATION`, `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` |
| **N6** | Result artifacts in sub-order `N6a ≺ N6b ≺ N6c` (§4.2) | `S11`, `S12`, `S10` | `ANCHOR_DIGEST_NOT_RECORDED`, `RENDER_NOT_BYTE_REPRODUCIBLE`, `REPRODUCIBILITY_PROOF_VACUOUS`, `SUPERSESSION_DELTA_INVALID`, `RESULT_MANIFEST_NOT_FINAL` |
| **N7** | Commit `S13` `EVIDENCE_PACKAGE`, parent `S9` | `S13` | `EVIDENCE_PACKAGE_NOT_ADDITIVE`, `EVIDENCE_NOT_RETAINED`, `EVIDENCE_REFERENCE_UNRESOLVED` |
| **N8** | Generation-B execution gate — the eligibility precondition of §13 | nothing | `GENERATION_B_TIER1_GATE_UNMET` |

**That table has nine rows.** `N8` creates no artifact and produces no evidence; it is an explicit, named,
mechanically evaluated precondition, so that "Generation B must not execute" is a checkable statement
rather than a sentence in a document. It is evaluated **before entry** to any Generation-B lifecycle and
**re-asserted before `N7`**.

### 4.2 Sub-stages

| Sub-stage | Artifact | Constraint |
|---|---|---|
| `N4a` | (the sealed scratch destination) | **BUILD / SIGN**: the terminal mutating act of the build boundary; writes directly into the verifier-constructed destination |
| `N4b` | `S9` `SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL` | **SEAL**: must complete before any launch, retry, entitlement extraction used as evidence, post-build verifier measurement, or repeatability walk |
| `N6a` | `S11` `VERIFICATION_RECORD` | may record `S1`…`S4`, `S5`, `S7`, `S8`, `S9`; **must not** record `S10` or `S12` |
| `N6b` | `S12` `REPRODUCIBILITY_ATTESTATION` | may record `S1`, `S2`, `S6`, `S8`, `S11`; **must not** record `S10` |
| `N6c` | `S10` `RESULT_MANIFEST` | may record `S0`, `S5`, `S7`, `S8`, `S9`, `S11`, `S12`; **must exclude itself and `S13`'s commit SHA** |

`N2` creates three artifacts with an internal dependency (`S2 ⟸ S1`) but no sub-stage split: `S1` is
captured and frozen **before** `S2` is rendered, and `S3` is written from producer-authored values only.
This intra-stage order is stated because revision 1 created three artifacts inside `N2` with an unmodelled
dependency.

### 4.3 Notation law and rank assignment

Two relations are used, with disjoint symbols. The character `→` is **forbidden** in normative statements.

| Relation | Symbol | Reading | Law |
|---|---|---|---|
| **DEPENDENCY EDGE** | `C ⟸ P` | "`C` depends on `P`": `C`'s bytes depend on `P`'s identity or bytes | requires `rank(P) < rank(C)` |
| **EXECUTION ORDER** | `X ≺ Y` | "`X` is created or executed strictly before `Y`" | total over stages and sub-stages |

A dependency edge is **not** an execution-order statement, and an execution order does not by itself create
a dependency. **Ranks.** `0`: `S0`, `S5`. `1`: `S1`, `S3`, `S4`, `S6`. `2`: `S2`. `3`: `S7`. `4`: `S9`.
`5`: `S8`. `6`: `S11`. `7`: `S12`. `8`: `S10`. `9`: `S13`. **Ten rank groups.** A conditional node holds
its rank when absent; conditionality changes no rank value.

### 4.4 Dependency edge table (`I-1`) — the sole graph of record

No dependency may be inferred from prose; no dependency exists that is not listed here.

| # | CONSUMER | CONSUMED | EDGE_TYPE | CONSUMER_RANK | CONSUMED_RANK | CHECK |
|---|---|---|---|---|---|---|
| 1 | `S2` | `S1` | `RENDERS_FROM` | 2 | 1 | PASS |
| 2 | `S3` | `S5` | `RECORDS_IDENTITY` | 1 | 0 | PASS |
| 3 | `S6` | `S5` | `RECORDS_IDENTITY` | 1 | 0 | PASS |
| 4 | `S7` | `S0` | `PARENT_OF` | 3 | 0 | PASS |
| 5 | `S7` | `S1` | `CONTAINS_BYTES` | 3 | 1 | PASS |
| 6 | `S7` | `S2` | `CONTAINS_BYTES` | 3 | 2 | PASS |
| 7 | `S7` | `S3` | `CONTAINS_BYTES` | 3 | 1 | PASS |
| 8 | `S7` | `S4` | `CONTAINS_BYTES` | 3 | 1 | PASS |
| 9 | `S9` | `S7` | `PARENT_OF` | 4 | 3 | PASS |
| 10 | `S9` | `S2` | `RECORDS_DIGEST` | 4 | 2 | PASS |
| 11 | `S8` | `S9` | `DERIVES_FROM` | 5 | 4 | PASS |
| 12 | `S8` | `S2` | `RECORDS_IDENTITY` | 5 | 2 | PASS |
| 13 | `S11` | `S1` | `RECORDS_DIGEST` | 6 | 1 | PASS |
| 14 | `S11` | `S2` | `RECORDS_DIGEST` | 6 | 2 | PASS |
| 15 | `S11` | `S3` | `RECORDS_DIGEST` | 6 | 1 | PASS |
| 16 | `S11` | `S4` | `RECORDS_DIGEST` | 6 | 1 | PASS |
| 17 | `S11` | `S5` | `RECORDS_IDENTITY` | 6 | 0 | PASS (conditional) |
| 18 | `S11` | `S7` | `NAMES_COMMIT` | 6 | 3 | PASS |
| 19 | `S11` | `S8` | `RECORDS_DIGEST` | 6 | 5 | PASS |
| 20 | `S11` | `S9` | `NAMES_COMMIT` | 6 | 4 | PASS |
| 21 | `S12` | `S1` | `RENDERS_FROM` | 7 | 1 | PASS |
| 22 | `S12` | `S2` | `RECORDS_DIGEST` | 7 | 2 | PASS |
| 23 | `S12` | `S6` | `RECORDS_IDENTITY` | 7 | 1 | PASS (conditional) |
| 24 | `S12` | `S8` | `RECORDS_DIGEST` | 7 | 5 | PASS |
| 25 | `S12` | `S11` | `RECORDS_DIGEST` | 7 | 6 | PASS |
| 26 | `S10` | `S0` | `NAMES_COMMIT` | 8 | 0 | PASS |
| 27 | `S10` | `S5` | `RECORDS_IDENTITY` | 8 | 0 | PASS (conditional) |
| 28 | `S10` | `S7` | `NAMES_COMMIT` | 8 | 3 | PASS |
| 29 | `S10` | `S9` | `NAMES_COMMIT` | 8 | 4 | PASS |
| 30 | `S10` | `S8` | `RECORDS_DIGEST` | 8 | 5 | PASS |
| 31 | `S10` | `S11` | `RECORDS_DIGEST` | 8 | 6 | PASS |
| 32 | `S10` | `S12` | `RECORDS_DIGEST` | 8 | 7 | PASS |
| 33 | `S13` | `S7` | `CONTAINS_BYTES` | 9 | 3 | PASS |
| 34 | `S13` | `S9` | `PARENT_OF` | 9 | 4 | PASS |
| 35 | `S13` | `S8` | `CONTAINS_BYTES` | 9 | 5 | PASS |
| 36 | `S13` | `S11` | `CONTAINS_BYTES` | 9 | 6 | PASS |
| 37 | `S13` | `S12` | `CONTAINS_BYTES` | 9 | 7 | PASS |
| 38 | `S13` | `S10` | `CONTAINS_BYTES` | 9 | 8 | PASS |

Rows 17, 23 and 27 exist only when their owner artifact exists; a conditional edge that is not instantiated
is not a violation.

### 4.5 Declared non-edges at shared ranks (`I-2`)

Two nodes of equal rank are **mutually independent by construction**: neither `X ⟸ Y` nor `Y ⟸ X` is
representable. Every equal-rank pair must therefore appear here with a basis.

| # | `X` | `Y` | RANK | INDEPENDENCE_BASIS |
|---|---|---|---|---|
| 1 | `S0` | `S5` | 0 | `S5` is strictly prior to `S0` by **Git ancestry**, which is execution order, not a byte dependency. Neither depends on the other's bytes. |
| 2 | `S1` | `S3` | 1 | `S1` is the captured render input. `S3` carries producer-authored `argv`, the declared output root and provenance token, the generation identity, blobs and the echoed reference; it embeds neither `S1`'s bytes nor its digest. Agreement of declared with effective root is a **predicate**, not a dependency. |
| 3 | `S1` | `S4` | 1 | `S4` is tool/source identity and derived signing-identity values; `S1` is render inputs. Disjoint field sets. |
| 4 | `S1` | `S6` | 1 | `S6` is an owner-authored supersession delta; `S1` is a producer-authored render snapshot. |
| 5 | `S3` | `S4` | 1 | Run configuration vs tool/source and signing identity. |
| 6 | `S3` | `S6` | 1 | `S3` echoes the reference to the **effective ruling** (`S5`) only; `S6` is referenced only by `S12` under `P17`. `S3` and `S11` do not depend on `S6`. |
| 7 | `S4` | `S6` | 1 | Disjoint authors and field sets. |

### 4.6 Acyclicity consequence

Every dependency edge strictly decreases rank, and rank is a strict total order. A cycle would require a
strictly decreasing sequence returning to its start, which is impossible: the dependency graph is a DAG
**by construction**. This is what makes the historical mutual digest cycle unrepresentable.

---

## 5. Structural invariants

Twelve invariants hold, each restating a rule already given above so that a reviewer can cite one name:
**I-1** dependency rank discipline (§4.4 is the complete edge set and every row satisfies
`CONSUMER_RANK > CONSUMED_RANK`); **I-2** same-rank independence (every equal-rank pair is a declared
non-edge, §4.5); **I-3** closed anchor set and per-hop additivity (the anchored set is **exactly**
`{S1,S2,S3,S4}`, and `git diff --diff-filter=MDRT --name-only` is empty for `S7`..`S9`, `S9`..`S13` **and**
`S7`..`S13`, so a modification in `S9` restored in `S13` is still caught — and because a commit SHA is not
a pure content digest, the seal manifest records `B`'s tree SHA and every member blob id); **I-4** additive
chain (every `S7` path is byte-identical in `S9`'s and `S13`'s trees; every `S9` path in `S13`'s);
**I-5** no hybrid artifact (no path is written at two stages); **I-6** owner-only branch in-edges (the
selector's in-edges come only from `S5`/`S6` and resolve strictly prior to `S0`); **I-7** no future
reference (no artifact's bytes depend on a later **rank** — ranks are finer than stages, so this also
governs the `S2 ⟸ S1` order inside `N2`); **I-8** verifier-derived security truth; **I-9** one measurement
subject (commit `B`'s tree and nothing else); **I-10** byte/semantic discipline (§10); **I-11** evidence
minimization (§11.1); **I-12** no unbound normative field.

---

## 6. Predicates

### 6.1 Tier vocabulary

Exactly four classes are used; no other tier label is admissible.

| Class | Meaning |
|---|---|
| `MACHINE_AVAILABLE_NOW` | The deterministic check, **every tool it needs**, and **an instance of its subject** all exist in the repository at this base. At this base the class has **no members** (§6.2). |
| `MACHINE_REQUIRES_TIER1` | The check is deterministic in form, but at least one required implementation component does not exist at this base. **Such a predicate must never be described as enforced.** |
| `DOCUMENT_CHECK` | Checkable against this specification's own text by static inspection: counts, closure tables, vocabulary closure, key uniqueness, placeholder absence. |
| `NOT_OBSERVED` | An availability/status condition: the measurement was not taken. It is not an evidence class. |

### 6.2 Predicate table

| # | Predicate | Stage | Class | Failure result |
|---|---|---|---|---|
| **P1** | **Ruling candidate resolution and admission.** Enumerate **distinct** `policy_decision_id` artifacts at the authority path in commits strictly prior to `S0` (§9.3); order related candidates by `supersedes`/`superseded_by` using `decision_time`; classify each by applicability, resolvability, digest agreement, effectiveness and consumption; require exactly one admissible candidate and emit the closed `resolution_state` | `N1`, re-asserted `N5` | `MACHINE_REQUIRES_TIER1` | `OWNER_RULING_ABSENT`, `OWNER_RULING_AMBIGUOUS`, `OWNER_RULING_UNRESOLVABLE`, `OWNER_RULING_DIGEST_MISMATCH`, `OWNER_RULING_INAPPLICABLE`, `OWNER_RULING_NOT_EFFECTIVE`, `OWNER_RULING_ALREADY_CONSUMED` |
| **P2** | **Fail-closed default.** Absent, unresolvable, digest-mismatched, inapplicable, ineffective, consumed or ambiguous ruling resolves the retention branch; the lifecycle **continues** | `N1`, re-asserted `N5` | `MACHINE_REQUIRES_TIER1` | explicit deterministic result: `resolved_branch = OD1_RETAIN`, `b1_mandatory = true` |
| **P3** | **Echo and token coherence.** `S3`'s echoed reference equals the independently resolved candidate, and `od_1_reading`/`baseline_policy`/`supersession_permitted` are mutually coherent. `S3` never elects the ruling | `N1`, `N5` | `MACHINE_REQUIRES_TIER1` | `OWNER_RULING_BRANCH_CONFLICT` |
| **P4** | **Post-anchor amendment invalidation.** An owner act after `S7` that changes a predicate input does not retarget this generation. `S7`'s tree is immutable and is **not** mutated: what lapses is the generation's **packaging eligibility**, so `N7` is blocked and the only lawful response is a new generation with a new anchor | `N5` | `MACHINE_REQUIRES_TIER1` | `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` |
| **P5** | **One-shot consumption.** The ruling's `policy_decision_id` is recorded in `S10` and `S11`; no **different** committed generation may have consumed it | `N1` pre-check, `N6c`, `N7` | `MACHINE_REQUIRES_TIER1` | `OWNER_RULING_ALREADY_CONSUMED` |
| **P6** | **Generation identity derivation and separation.** The generation identity is **verifier-derived**, never producer-chosen: `generation_identity = H(base_controller_commit ‖ applicable_spec_blob ‖ applicable_plan_blob ‖ generation_ordinal)`, where `generation_ordinal` is one plus the number of distinct generation identities already recorded in committed manifests reachable in history. The verifier recomputes it **before `N1`**; `S3` records it as an **echo**; a mismatch, or a reused identity, fails closed | `N2` | `MACHINE_REQUIRES_TIER1` | `GENERATION_IDENTITY_COLLISION` |
| **P7** | **Capture-boundary coherence.** The render input is the frozen `S1` and nothing else; the effective write root resolves uniquely and agrees with `S3`'s declared root and provenance token | `N2`, `N4a`, `N5` | `MACHINE_REQUIRES_TIER1` | `RENDER_INPUT_NOT_FROZEN`, `OUTPUT_ROOT_AMBIGUOUS` |
| **P8** | **Sign-time byte binding.** The scratch entitlement bytes handed to the signer equal `S2` byte-for-byte, and the render consumed the frozen `S1` | `N4a` | `MACHINE_REQUIRES_TIER1` | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |
| **P9** | **Seal freeze.** Commit `B` exists with `parent(B) = S7` and tree equal to `S7`'s tree plus exactly the projection paths, and every projection member re-read from the commit object equals the sealed bytes | `N4b` | `MACHINE_REQUIRES_TIER1` | `BUILD_OUTPUT_SEAL_NOT_FROZEN` |
| **P10** | **Verifier-derived measurement binding.** The measurement subject is commit `B` alone, read from the object database; no caller-supplied argument and no producer-authored path selects it | `N5` | `MACHINE_REQUIRES_TIER1` | `SIGNED_BYTES_NOT_VERIFIER_DERIVED` |
| **P11** | **B1 byte-exact.** `sha256(S8_VERIFIER_EXTRACTION_BYTES)` equals the normative constant of §9.7 | `N5` | `MACHINE_REQUIRES_TIER1` | `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` |
| **P12** | **Baseline application completeness.** When `b1_mandatory` is true, `S11` records an applied B1 result carrying the constant and the measured digest | `N6a` | `MACHINE_REQUIRES_TIER1` | `BASELINE_ANCHOR_NOT_APPLIED` |
| **P13** | **Entitlement key closure.** Every key in the verifier-derived extraction is in `PERMITTED_ENTITLEMENT_KEYS`, and no `PROHIBITED_ENTITLEMENT_KEYS` key is present | `N5` | `MACHINE_REQUIRES_TIER1` | `ENTITLEMENT_ALLOWLIST_VIOLATION` |
| **P14** | **Signing-identity derived-value drift.** The **pre-build declared** values in `S4` (bundle identifier and signing policy) equal the verifier's own re-read of the sealed bundle, and the **post-build** derived values live only in the seal's `identity.json`, never in `S4`. The team identifier is **re-readable from the retained `CodeDirectory`** (§11.4) and no human-readable field participates | `N4a`, `N5` | `MACHINE_REQUIRES_TIER1` | `SIGNING_IDENTITY_DRIFT` |
| **P15** | **Seal projection integrity.** Every superblob member is retained byte-exact or elided-with-digest, and every elided member's recorded digest equals its slot or declared derived binding | `N4b`, `N5` | `MACHINE_REQUIRES_TIER1` | `SEAL_PROJECTION_ELISION_INVALID` |
| **P16** | **Privacy projection scan.** No **declared or textual** retained member — and no elided member's recorded name — contains a forbidden personal-data field class (§11.4). The opaque `CodeDirectory` byte blob is out of scope of this scan by construction, because it cannot be elided and is the identity pre-image | `N4b`, `N5` | `MACHINE_REQUIRES_TIER1` | `SEAL_PROJECTION_PRIVACY_VIOLATION` |
| **P17** | **Supersession delta and record.** Under `OD-1(b)`: the delta is verifier-computed from `S6` (an empty-but-present delta does not satisfy it), `S6.supersedes` names the resolved `policy_decision_id`, and every required record element is present | `N6b` | `MACHINE_REQUIRES_TIER1` | `SUPERSESSION_DELTA_INVALID`, `OWNER_RULING_SUPERSESSION_INCOMPLETE` |
| **P18** | **Reproducibility byte equality.** A re-render from `S1` is byte-identical to `S2` | `N6b` | `MACHINE_REQUIRES_TIER1` | `RENDER_NOT_BYTE_REPRODUCIBLE` |
| **P19** | **Reproducibility non-vacuity.** An effective-field perturbation diverges; a non-effective perturbation does not | `N6b` | `MACHINE_REQUIRES_TIER1` | `REPRODUCIBILITY_PROOF_VACUOUS` |
| **P20** | **Result finalization order.** `S11 ≺ S12 ≺ S10`; `S10` excludes itself and `S13`'s commit SHA | `N6a`–`N6c` | `MACHINE_REQUIRES_TIER1` | `RESULT_MANIFEST_NOT_FINAL` |
| **P21** | **Anchor byte equality and digest recording.** For every path in the closed anchor set, `sha256(worktree) == sha256(git cat-file -p S7:p)`; the anchor commit exists with the required parent and exact added set; `S11` records each anchored digest | `N3`, `N5`, `N6a` | `MACHINE_REQUIRES_TIER1` | `PREBUILD_ANCHOR_NOT_FROZEN`, `FROZEN_EVIDENCE_MUTATED_BY_BUILD`, `ANCHOR_DIGEST_NOT_RECORDED` |
| **P22** | **Reference closure.** Every declared reference resolves to exactly one arm of §8.4, with the reference class tagged | `N5`, `N6c`, `N7` | `MACHINE_REQUIRES_TIER1` | `EVIDENCE_REFERENCE_UNRESOLVED` |
| **P23** | **Retention closure.** Every digest recorded in this generation's own artifacts resolves by §8.5 | `N7` | `MACHINE_REQUIRES_TIER1` | `EVIDENCE_NOT_RETAINED` |
| **P24** | **Additive package.** `git diff --diff-filter=MDRT --name-only` is empty for `S7`..`S9`, `S9`..`S13` and `S7`..`S13`, and every `S7`/`S9` path is byte-identical in `S13`'s tree | `N7` | `MACHINE_REQUIRES_TIER1` | `EVIDENCE_PACKAGE_NOT_ADDITIVE` |
| **P25** | **Ruling-consumption record on the manifest.** `S10` records the `resolution_state` of §9.4, the resolved `policy_decision_id` when one resolves, and the one-shot consumption record | `N6c` | `MACHINE_REQUIRES_TIER1` | `RESULT_MANIFEST_NOT_FINAL` |
| **P26** | **Tier-1 gate.** Every §13.2 prerequisite exists and verifies, and every `MACHINE_REQUIRES_TIER1` predicate is named by at least one §13.2 row | before entry, re-asserted before `N7` | `MACHINE_REQUIRES_TIER1` | `GENERATION_B_TIER1_GATE_UNMET` |

**Tier labelling is honest, not generous.** `MACHINE_AVAILABLE_NOW` requires the check, all its tools **and
an instance of its subject** to exist in the repository at this base. At this base **the class has no
members**: every governed subject is created by a generation that has never run, and `MEASURED` shows the
`O_EXCL` destination, the seal, the ruling home, the generation-identity derivation and the
allowlist-closure code all absent. Every predicate in §6.2 is therefore `MACHINE_REQUIRES_TIER1`, and none
is described as enforced anywhere in this document.

**Target safety is not a predicate of this revision.** `TARGET_SAFETY_NOT_VALIDATED` is **removed**: the
existing verifier derivation `derive_target_safety_state` takes no inventory parameter and never compares
an inventory (`MEASURED`), so a `VALIDATED` state cannot be reached from a seal-derived inventory that
comes into existence during the same generation. Target safety remains governed by C² rev-6 §11.5 / `C15`,
and §13.4 states the re-entry trigger.

---

## 7. The build-output seal

### 7.1 `N4a` — build/sign destination

The build/sign step writes the signed bundle **directly into a destination the verifier constructs**:
generation-scoped, created with an exclusive-create (`O_EXCL`) no-overwrite discipline that fails if it
already exists. The destination is **never** supplied by a caller `--app`-style argument and **never**
derived from a producer-authored `S3` value; that selection channel is **removed**. The build root remains
a scratch root, and the build must never be pointed at a tracked evidence path. The three simultaneous
preconditions of the historical `RD-1` rule are retained: the build root is a scratch root; the destination
is the verifier-constructed sealed destination; the build is invoked from the canonical script copy.
Satisfying only some of them makes B1 false on an honest bundle.

### 7.2 `N4b` — the seal act

`N4b` is `N4a`'s **terminal act** and must precede launch, retry, entitlement extraction used as evidence,
post-build verifier measurement, and the repeatability walk. It re-reads every governed field from the
produced bundle (code slots, special slots, `codeLimit`, page size, bundle identifier, elided-blob
digests); builds the privacy-reduced projection of §7.3; commits it as **commit `B`** with
`parent(B) = S7`, adding exactly the projection paths and nothing else; and re-reads every projection
member from the commit object, comparing it to the sealed bytes. Failure at any step is
`BUILD_OUTPUT_SEAL_NOT_FROZEN`.

### 7.3 Retained projection (byte-exact)

`MEASURED` at this base against the preserved local fixture `.stage-b-build/StageBSandboxRunner.app`
(3 regular files, 4 directories, 0 symlinks).

| # | Retained byte-exact | Bytes | Why |
|---|---|---|---|
| 1 | executable code region `[0, codeLimit)` | 259,392 | makes the 16 code-slot digests independently re-verifiable |
| 2 | `Contents/Info.plist` | 514 | bound by CodeDirectory special slot −1 |
| 3 | `Contents/_CodeSignature/CodeResources` | 2,200 | bound by CodeDirectory special slot −3 |
| 4 | superblob structural index (type, offset and length for each of the 5 indexed blobs; 12 + 5×8 = 52) | 52 | makes the projection reconstructible and every elision auditable. The index carries each blob's offset and length but **not** its internal magic; a magic is read from the retained blob itself, so an elided blob's magic is not recoverable |
| 5 | `CodeDirectory` | 892 | `sha256(CodeDirectory)` **is** the signing-time-stable CodeDirectory identity (§7.5); it cannot be elided because it is the identity pre-image |
| 6 | `Entitlements` blob (8-byte blob header + the 803-byte payload) | 811 | the sealed entitlement payload; `S8` is derived from the payload |
| 7 | `DER-Entitlements` blob | 481 | bound by CodeDirectory special slot −7 |
| 8 | `identity.json` — a canonical, deterministic manifest of the declared field set: the CodeDirectory identity class, `codeLimit`, page size, the slot digests, the elided-blob digests, the bundle identifier and the projection path list. No personal value | small | declared projection manifest; it is the **only** lawful home for post-build derived values |
| | **Total, byte-exact members 1–7** | **264,342** | ≈ 69 KB compressed at zlib level 6; ≤ 0.9 % of tracked bytes |
| | **Total including a 17-field `identity.json`** | **265,101** | `MEASURED` by an independent revision lane for its 759-byte manifest; zlib level 6 = 70,154 B = 0.876 % of the 8,011,923 tracked bytes |

**Projection path convention.** The projection is committed **flat** under a single generation-scoped
directory in commit `B`'s tree, one regular file per member above, with a declared, deterministic file
name per member and **no** captured directory hierarchy, symlink, xattr or ACL. `CodeResources` and
`Info.plist` are retained as bytes but are **not** re-materialised at their bundle-relative paths; the
mapping from member file name to bundle-relative path is recorded in `identity.json`.

`MEASURED` supporting figures: the `CodeDirectory` uses SHA-256 (`hashType = 2`, `hashSize = 32`),
`nCodeSlots = 16`, `nSpecialSlots = 7`, `codeLimit = 259392`, page size `2^14 = 16384`; the code slots
cover `[0, 259392)`, i.e. everything except the signature superblob; the superblob ends exactly at EOF. The
tracked-bytes denominator and the local-user-path occurrence count are measured at this base and recorded
in the run ledger; the architecture authority's earlier figures were measured at its own base and differ
only because commits landed in between.

### 7.4 Elided members, and the two-class re-verifiability statement

| Elided | Bytes | Binding retained | What a later auditor can and cannot do |
|---|---|---|---|
| `Requirements` blob | 220 | its `sha256` **is** CodeDirectory special slot −2 | The auditor can verify that the **recorded** digest equals the digest bound into the retained `CodeDirectory`. The elided bytes are gone: the auditor **cannot** recompute the digest from the object and **cannot** read the designated-requirement expression. |
| `CMS-Signature` blob | 4,792 | an exact digest recorded in the seal; the CMS signs the `CodeDirectory`, not vice versa, so it is not self-anchorable | The auditor can compare the **recorded** digest only. Later semantic inspection of the CMS blob — including the certificate chain, the leaf common name, and any email address — is **unavailable by design**. |

**A retained digest of an elided object is evidence of the digest recorded at seal time.** It is **not**
evidence that a later auditor can reconstruct or semantically inspect the elided bytes. That sentence is
normative and forbids the opposite claim; the retained projection divides into exactly two classes.

| Class | Members | Meaning |
|---|---|---|
| `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` | the CodeDirectory identity `sha256(CodeDirectory)`; the 16 code slots recomputed against the retained code region; special slots −1, −3, −5, −7 recomputed against retained members; every retained member digest; `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`; the re-derivation of `S8` **from the retained payload**; the bundle identifier and the team identifier, both re-read from the retained `CodeDirectory`; and B1, re-evaluated over the `S8` bytes **retained in `S13`'s tree** | Pure arithmetic over retained bytes. **No `codesign` re-execution and no certificate are required.** |
| `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` | the `Requirements` elided bytes and their −2 special-slot value; the `CMS-Signature` elided bytes and their digest; the CMS `signingTime` and the certificate chain | Recorded at seal time and re-checkable **as recorded values** only. Reconstructing the underlying bytes, or inspecting them semantically, is impossible from the retained projection. |

### 7.5 `S8`, B1, and the CodeDirectory identity

Two distinct objects. **`EMBEDDED_ENTITLEMENT_PAYLOAD`** is the **803-byte payload** of the sealed
`Entitlements` blob of §7.3 row 6 (the blob is 811 bytes: an 8-byte blob header plus the payload), retained
byte-exact in `B`'s tree. `MEASURED`: that payload is **byte-identical** to the standalone rendered
entitlement file (`sha256 3a2c93d0…`), which reconciles the two representations by definition and closes the
historical two-representations-of-one-policy splice. **`S8_VERIFIER_EXTRACTION_BYTES`** is the operational
`codesign -d --entitlements :-` extraction, defined byte-operationally and **independently of how the
capture was redirected** (the producer's own capture merges stderr): the whitespace-stripped
`<?xml`…`</plist>` slice plus **one** trailing newline, derived at `N5` from the retained payload re-read
from commit `B`'s tree. `S8` is written at `N5` and retained in `S13`'s tree; it is **not** a member of
commit `B`. `MEASURED`: the slice is 767 bytes plus the newline = **768 bytes**, and its sha256 **is**
`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`. The lawful binding is stated in two
parts, keeping byte identity and parsed equality **distinct**: (1)
`parsed(S8_VERIFIER_EXTRACTION_BYTES) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)` — `MEASURED` true on the
fixture; and (2) `EMBEDDED_ENTITLEMENT_PAYLOAD` is bound to the retained `CodeDirectory` entitlement special
slot (`-5`) — `MEASURED` true on the fixture.

**Extra, non-load-bearing check.** A deterministic exact transformation from the retained payload to the
exact `S8` bytes was **demonstrated on one retained fixture** during this turn: normalise the DTD URL
`http://www.apple.com/DTDs/PropertyList-1.0.dtd` to `https://…`, collapse every inter-tag whitespace run
(`>\s+<`) to `><`, strip trailing whitespace, and append one newline — 768 bytes whose sha256 is the B1
constant. It is recorded as `MATCHED`/`MEASURED` on **one** fixture and classified `NON_LOAD_BEARING`: it
must **not** be constitutive of B1 unless a later revision freezes the algorithm and demonstrates it on a
second independent fixture, because a `codesign` serialisation change would otherwise break an honest
bundle.

**Signing-time-stable CodeDirectory identity.** The retained CodeDirectory digest is **stable against CMS
signing-time variation when all CodeDirectory inputs remain identical**. It is **not** universally
"re-sign invariant", and that phrase must not be used: a changed `Requirements` blob, entitlement set, code
page, or other CodeDirectory input **may change the digest**. The precise term is
**`SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY`** — `sha256(CodeDirectory)` together with `codeLimit`, the
page size, and the code-slot and special-slot digest sets, as sealed; `MEASURED`, the fixture's value is
`7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc`. Byte-reproducibility of a signed
bundle is unsatisfiable by construction, because the CMS `SignedData` carries an authenticated `signingTime`
attribute and there is no `SOURCE_DATE_EPOCH` equivalent for `codesign`.

**`S9` has two identity layers, never conflated.** **Repository object identity** is commit `B`'s SHA — the
one lawful measurement subject, resolved from the object database; because a commit SHA is not a pure content
digest, the seal's manifest also records `B`'s **tree** SHA and every member blob id. **Code-signing
structural identity** is the `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY`. The **CMS blob digest is not
signing-time stable** — it changes on every re-sign — so it is retained as a Class II seal-time measurement
(§7.4) and must never be used as a stable identity term.

### 7.6 Privacy of the projection

`MEASURED`: the two personal-data-bearing signature components are the `Requirements` blob and the
`CMS-Signature` blob, and both lie outside the hashed code region. Both are elided (§7.4). The retained
projection therefore carries **no** human-readable certificate common name, email address, personal name,
designated-requirement expression, or team identifier. `MEASURED`: the retained code region contains the
absolute build path, and a local user-path substring is already present in the tracked tree at this base
(**206** tracked files), so the projection introduces **no net-new exposure of that class**; the literal
value is deliberately not transcribed here. The code signature does **not** seal the bundle's resource
files: `CodeResources` has empty `files` and `files2`, and `Info.plist` is bound by special slot −1, not by
`CodeResources`. The claim "the signature protects the bundle" is **false** and must never be used as an
identity mechanism.

---

## 8. Anchor, sign boundary, result order, package rule, references

### 8.1 Pre-build anchor `S7`

`S7` is **one commit** whose parent is `S0`'s commit, adding **exactly** the four paths `{S1, S2, S3, S4}`.
The anchor set is the **normative verifier constant** `{S1, S2, S3, S4}` — not "the set of paths the commit
happens to add" — and the mechanical check is bidirectional. No manifest lives inside that set, and no
member of it hashes itself. `S7`'s SHA is recorded **forward only**: its lawful in-graph homes are `S10`
(rank 3 < 8) and the tracked run ledger, and it is also the package-parent rule. Immediately after creating
`S7`, every anchored path is re-read from the commit object and compared to the working tree; failure is
`PREBUILD_ANCHOR_NOT_FROZEN`.

### 8.2 Sign boundary

Build and sign operate **only** from a scratch build root, into the verifier-constructed sealed
destination. The bytes the signer consumes must equal `S2` byte-for-byte, and the render must have consumed
the frozen `S1` only — never a freshly re-run discovery. After build/sign, `N5` re-reads **all** anchored
inputs from the commit object and verifies that the bytes used at the governed boundary match the frozen
bytes. **No pre-build artifact is rewritten.**

### 8.3 Result order

The execution order inside the result boundary is `measurement (S8) ≺ S11 ≺ S12 ≺ S10 ≺ S13`. No result
artifact may name a later-ranked value (`I-7`). `S10` is self-excluding and excludes `S13`'s commit SHA;
that SHA does not exist at `N6c`, so the rule is enforced structurally by `S10`'s field list and
mechanically by `P20`.

### 8.4 Reference classes and resolution arms (`P22`)

No class may be resolved by pretending it is another. **Every reference declares its class tag**, and an
untagged reference fails `P22`.

| Class | Denotes | Resolution mechanism |
|---|---|---|
| `PATH_REFERENCE` | a repository path expected in a commit's tree | `git cat-file -e <commit>:<path>`, then blob comparison |
| `FILE_BLOB_REFERENCE` | a blob identity independent of any path | `git hash-object` on the artifact, compared to the recorded blob id |
| `COMMIT_OBJECT_REFERENCE` | a commit identity (e.g. `S0`, `S7`, `S9`) | `git cat-file -e <sha>^{commit}` plus reachability from a durable ref. **A commit SHA is never resolved by `git ls-files`; it is not a file.** |
| `EXTERNAL_OWNER_RULING_REFERENCE` | `S5` / `S6`, committed strictly prior to `S0` at the authority path | the full reference tuple of §9.1 |

`P22` resolves every declared reference to exactly one of four arms: **(a)** a path present in `S13`'s
tree; **(b)** a tracked repository path that already existed at `S7`, with `git hash-object` compared to
the tree's blob id rather than to a path string; **(c)** a commit-object identity resolved from the object
database and reachable from a durable ref; **(d)** an external owner-ruling reference resolving by the full
tuple of §9.1. This specification deliberately does **not** assert a universal "everything must exist in
`S13`" rule, because the owner artifacts are intentionally external. No reference may resolve to an
untracked path, to scratch, or to a non-`ALLOW` ruling.

### 8.5 Retention rule (`P23`)

Every digest recorded in **this generation's own artifacts** (`S8`, `S9`, `S11`, `S12`, `S10`) must resolve
to a retained home by arm (a), (b) or (c) of §8.4. `COMMIT_OBJECT_REFERENCE` values are exempt from path
resolution by construction — they resolve under arm (c). The ephemeral scratch directory, the
build-products directory and the sealed destination are **never** an acceptable home for retained
evidence: the destination holds the transient build output, and the durable home of the governed
projection is commit `B`'s tree, inherited by `S13`. Owner artifacts `S5`/`S6` resolve by arm (d) and are
not covered by this rule.

### 8.6 Evidence package `S13`

`S13` is a pure-addition descendant with `parent(S9) = S7` and `parent(S13) = S9`. Mechanically,
`git diff --diff-filter=MDRT --name-only S7 S13` is **empty**, and so are `S7..S9` and `S9..S13`; every path
in `S7`'s tree and in `S9`'s tree exists in `S13`'s tree with an identical blob. No modification, deletion,
rename or type-change of a pre-build or sealed path is allowed at either hop. **Package membership is
declared, not implied:** `S8`, `S11`, `S12` and `S10` are committed into `S13`'s tree as new paths, so §8.5
arm (a) can retain them; `S10` is created last among them and its tree entry therefore post-dates the other
three in execution order while remaining additive.

---

## 9. Owner ruling contract

### 9.1 Artifact, home, and reference form

**Path (normative constant, one home only):** `docs/gates/gate0/rulings/<RULING_ID>.md`; the directory does
not exist at this base (`MEASURED`), and creating it is a Tier-1 prerequisite (§13.2). **Machine-readable
form:** Markdown carrying **one canonical-JSON fenced block**; the whole file at the pinned commit-path is
the digest subject, so rationale and machine-checked selection cannot diverge. **Reference form:**
`(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, policy_decision_id)`, where
`authority_ref` is a normative constant naming the tracked authority path. **Rejected homes:**
`docs/decisions/` (no authority declaration); `docs/architecture/` (a second, drift-prone anchor home);
`docs/audits/` (inside the artifact it governs); a run-ledger prose section (producer-owned, no id, no
digest, no machine-checkable selection); `docs/goals/**` (producer-owned by contract). The mechanism
**cannot** distinguish an owner-authored commit from a coordinator-authored one by bytes alone, and no gate
here rests on that distinction.

### 9.2 Field set, closed vocabularies, consumers

Instantiated from `CANONICAL_CONTRACTS.md` §5 `policy_decision`.

| Field | Meaning | Required | Consumed by |
|---|---|---|---|
| `policy_decision_id` | unique ruling identity, `<RULING_ID>` | yes | `P1`, `P5` |
| `authority` | owner identity as recorded in the authoring commit; non-empty | yes | `P1` |
| `decision_time` | when the decision was taken | yes | `P1` (the instant against which validity is evaluated) |
| `expires_at` | validity end; may be `null` | yes (may be `null`) | `P1` |
| `generation_applicability` | the **generation identity** this ruling governs | yes | `P1` |
| `decision` | effectiveness state | yes | `P1` |
| `od_1_reading` | branch selection `a` \| `b` | yes | `P1`, `P3` |
| `baseline_policy` | `RETAIN_AND_APPLY` \| `SUPERSEDED` | yes | `P3` |
| `supersession_permitted` | `YES` \| `NO` | yes | `P3` |
| `applicable_spec` / `applicable_plan` | blob identities of the governed spec and plan | yes | `P1` |
| `supersedes` / `superseded_by` | `<RULING_ID>` \| `none` | yes (may be `none`) | `P1`, `P17` |
| `revocation_ref` | `<RULING_ID>` \| commit \| `none` | yes (may be `none`) | `P1` |
| `superseded_value`, `replacement_value`, `owner_visible_delta`, `historical_value_retained` | the `OD-1(b)` supersession record | yes **under `OD-1(b)`** | `P17` |

**Closed vocabularies.** `od_1_reading ∈ {a, b}`; `baseline_policy ∈ {RETAIN_AND_APPLY, SUPERSEDED}`;
`supersession_permitted ∈ {YES, NO}`; `decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}`. An unknown token is a
fail-closed condition, never a silent default. **Removals.** `scope` and the `STANDING` token are removed:
`OPEN-B2` is resolved as `GENERATION_SCOPED_ONLY`, `generation_applicability` carries the identity
directly, and the union would otherwise be a one-member type. `baseline_value` is removed: it was an
owner-authored field that could parameterize B1 while B1's predicate compares a literal constant, and
under `OD-1(a)` the constant of §9.7 **is** the normative authority.

### 9.3 Candidate identity, deduplication, and precedence

1. **Candidate identity is `policy_decision_id`.** Two artifacts with different ids are two candidates;
   the same id appearing in any number of commits is **one** candidate.
2. **Introducing commit.** For each distinct id, the canonical commit is the **earliest** commit, in the
   ancestry of the current evaluation point, that is strictly prior to `S0` and at which that id appears at
   the authority path. If two such commits carry the id and **neither is an ancestor of the other**, the
   canonical commit is not unique and the candidate is `OWNER_RULING_UNRESOLVABLE` — the verifier does not
   choose a branch of history.
3. **Unchanged descendant appearance is not a new candidate** and creates no ambiguity.
4. **Divergence fails closed.** If the same id appears at the authority path with **different blobs** in
   different commits, the candidate is `OWNER_RULING_UNRESOLVABLE`; the verifier does not choose among
   divergent bytes.
5. **Deletion does not resurrect or erase.** A later-deleted id still has a resolvable introducing commit
   and remains a candidate; its admission classification is unaffected.
6. **Admission classification.** Each candidate is classified, and each classification failure has one
   code: applicability (`OWNER_RULING_INAPPLICABLE`), resolvability (`OWNER_RULING_UNRESOLVABLE`), digest
   agreement (`OWNER_RULING_DIGEST_MISMATCH`), effectiveness (`OWNER_RULING_NOT_EFFECTIVE`), consumption
   (`OWNER_RULING_ALREADY_CONSUMED`).
7. **Precedence.** `P1` requires **exactly one** admissible candidate. Zero admissible is
   `OWNER_RULING_ABSENT`; more than one admissible is `OWNER_RULING_AMBIGUOUS`. There is no "latest wins"
   rule and no producer tie-break. Any failure at `N1` forces the default of §9.4, not an abort.
8. **The generation's recorded reference is an echo** of the verifier's resolution, checked for agreement by
   `P3`. The echo is a **tagged** value over the closed `resolution_state` vocabulary of §9.4, so it is
   defined for the zero-candidate, one-candidate, multiple-candidate and rejected-candidate cases alike.

### 9.4 The default model is representable

When no admissible ruling resolves: `resolved_branch` becomes `OD1_RETAIN`; `b1_mandatory` becomes `true`;
`S5` is **ABSENT**; `S3`'s echoed reference carries the corresponding `resolution_state` token; and **the
lifecycle continues** under the stronger default. Absence of a valid ruling does **not** abort the
lifecycle, `S5` is nullable and `S6` conditional (§3.2), and nothing in the lifecycle requires an `S5`
artifact in order to evaluate B1. `N1` records the outcome and freezes `S4`; its failure column in §4.1
therefore excludes `OWNER_RULING_ABSENT`. A producer-authored field must **never** disable B1.

| `resolution_state` (closed) | Condition | `resolved_branch` | Echo token in `S3` |
|---|---|---|---|
| `RULING_RESOLVED` | exactly one admissible candidate | from the ruling's `od_1_reading` | the reference tuple |
| `NO_ADMISSIBLE_RULING` | zero admissible candidates | `OD1_RETAIN` | `NO_ADMISSIBLE_RULING` |
| `MULTIPLE_ADMISSIBLE_RULINGS` | more than one admissible candidate | `OD1_RETAIN`, `owner_attention = true` | `MULTIPLE_ADMISSIBLE_RULINGS` |
| `RULING_REJECTED` | one candidate present but failing an admission check | `OD1_RETAIN` | the failing code |

Every arm resolves `OD1_RETAIN` with `b1_mandatory = true` except `RULING_RESOLVED` on the `OD-1(b)` path.
There is no abort arm and no `FAIL_CLOSED_AMBIGUOUS` lifecycle: ambiguity fails closed **in the branch
sense** — it selects the retention branch — and is recorded as requiring owner attention.

Under `OD-1(b)`, **all five** of the following are required, or the supersession is inadmissible and the
default applies: (1) an explicit, uniquely admissible, effective ruling (`P1`, `P3`); (2) an explicit owner
delta artifact `S6` with its own `policy_decision_id` and an explicit `supersedes` naming
`S5.policy_decision_id` (`P17`); (3) a **verifier-computed** delta (`P17`) — an empty-but-present delta
does not satisfy it; (4) entitlement-key closure (`P13`); (5) a narrow C² revision **when** the
cross-environment reading of C² §28 applies. Item 5 is a **governed prerequisite, not a waiver**: if the
revision has not landed, the `OD-1(b)` path is inadmissible, and no field in any artifact may waive it.

### 9.5 Post-anchor amendment

An owner act that changes a predicate input after `S7` does not retarget this generation. `S7`'s tree is
immutable and is not rewritten: what lapses is the generation's **packaging eligibility**, so `N7` is
blocked and the only lawful response is a new generation with a new anchor. Detection domain: `P4`
re-enumerates the authority path at `N5` over commits that are descendants of `S0` and ancestors of the
current evaluation point, and fails closed when a ruling found there supersedes the resolved
`policy_decision_id` without accounting.

### 9.6 Entitlement allowlist — declared constants

Two closed constants are declared. Their authority is the governing C² specification rev-6 and the
entitlement renderer it declares `MUST NOT CHANGE` (`scripts/stage-b-render-entitlements.py`); they are
**not** inferred from the measured bundle.

```
PERMITTED_ENTITLEMENT_KEYS = {
  "com.apple.security.app-sandbox",
  "com.apple.security.temporary-exception.files.absolute-path.read-only",
  "com.apple.security.temporary-exception.files.absolute-path.read-write",
}
PROHIBITED_ENTITLEMENT_KEYS = {          # must be absent or false
  "com.apple.security.network.client",
  "com.apple.security.network.server",
  "com.apple.security.temporary-exception.network.client",
  "com.apple.security.temporary-exception.network.server",
}
```

`MEASURED`: the unchanged renderer emits exactly the three permitted keys and no other, and the sealed
entitlement payload's parsed key set is exactly that set. The four prohibited keys are the closed
"documented network exception" set of the approved platform contract — C² rev-6 §7.1 items 3 and 4, and its
implementation in `src/gate0/feasibility/macos_stage_b_verdict.py`
(`DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS`, `PROHIBITED_NETWORK_ENTITLEMENT_KEYS`); C² §15.3's `N20`
row makes their presence a security failure. C² rev-6 §28 requires a byte-identical rendered entitlement
policy and forbids outgoing/incoming network entitlement widening. `P13` is **branch-independent** and
evaluated on every generation. On `OD-1(a)` B1 remains the byte-exact anti-widening predicate and `P13` adds
a key-closure control; **neither substitutes for the other**, and a passing `P13` never weakens B1. On any
future supersession path the same declared constant remains the separate value/key-closure control. The
permit set must **never** be defined from `S2`, `S8`, or the measured bundle.

### 9.7 B1 model, honest claim limit, and shape versus provenance

`B1` is the byte-exact equality of `sha256(S8_VERIFIER_EXTRACTION_BYTES)` with
`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`. The constant is **normative
authority**: no artifact field supplies, overrides or parameterizes the expected value. `B1` is evaluated
on the **verifier-derived** extraction, never on a producer-authored declaration. Generation-local
reproducibility (`bytes(re-render) == S2`) is **necessary but strictly weaker** than B1 and has no
substitution relation to it.

The supported owner-binding claim is exactly **`EXTERNAL_TO_GENERATION` + `INDEPENDENTLY_RE_RESOLVABLE`**.
**`TAMPER_PROOF_OWNER_SIGNATURE` is not made and must never be made**, because the repository cannot
cryptographically attest an owner act. `MEASURED`: `commit.gpgsign=true` is configured while recent commits
are unsigned, `gpg.ssh.allowedSignersFile` is unconfigured, and commit identity does not separate the
actors. **"External" means external to the generation** — an in-repository artifact at a commit strictly
prior to `S0` — and does **not** mean external to the repository.

That the post-build artifacts are separate objects from the pre-build set is a **shape** property carrying
**no** provenance guarantee. Only `P10`, `P15` and `P22` together make `S8` and the seal trustworthy. This
must never be paraphrased as "because they are separate, they are sound".

---

## 10. Byte discipline

| Relation | Lawful form | Forbidden substitution |
|---|---|---|
| Scratch signing bytes vs frozen render | **byte-exact**: `bytes(scratch) == S2` | parsed equality |
| Anchored path vs commit object | **byte-exact**: `sha256(worktree) == sha256(git cat-file -p S7:p)` | parsed equality |
| B1 baseline | **byte-exact** on `S8_VERIFIER_EXTRACTION_BYTES` | any structural or key-set equivalence |
| Sealed extraction vs embedded payload | **parsed equality** only: `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)` | raw-byte equality across the serialization boundary |
| Retained member vs commit object | **byte-exact**: re-read from `B`'s tree | reading the mutable destination |
| Generation-local reproducibility | `bytes(re-render) == S2` — necessary, strictly weaker than B1 | presenting it as a satisfier of B1 |

---

## 11. Privacy and retention

### 11.1 Admission rule (`I-11`)

A field may enter tracked evidence **only if** it is (1) consumed by a named governing predicate; (2)
consumed by the renderer, build or sign boundary; (3) required to reproduce a governed output; **or** (4)
required for provenance under frozen authority. Anything else is excluded, whatever a capture tool happened
to emit.

### 11.2 `S1` — the closed render-input field set

`S1` contains **only** the renderer-effective values, canonically represented: the **eight named read
roots** the renderer reads — `roots.worktree`, `roots.worktree_src`, `roots.python`, `roots.python_runtime`,
`roots.model`, `roots.synthetic`, `roots.ffmpeg`, `roots.ffprobe` — resolved exactly as the renderer
resolves them and in the renderer's own order; the two dependency-root lists the renderer reads
(`tool_dependency_roots`, `python_dependency_roots`), in consumed order with each entry resolved
identically; and the **effective write root** (`roots.output`), i.e. the renderer's own resolved output
root. `S3` records the declared root and its provenance token, and `OUTPUT_ROOT_AMBIGUOUS` fails closed when
they disagree. **That is the complete set — three groups and nothing else**, matching
`scripts/stage-b-render-entitlements.py`'s consumed keys exactly. In particular `S1` carries **no** digest,
copy or fingerprint of raw discovery bytes. Canonical representation: UTF-8, no BOM, keys sorted
lexicographically, no insignificant whitespace, one trailing newline. Because `S1` carries the effective
write root, the renderer takes **no** unfrozen input, and `S2` depends on `S1` alone (§4.4 row 1) — which is
why `S2` has no dependency on `S3`.

### 11.3 Raw host discovery — including the tracked ledger

Raw host discovery output is **NOT** a tracked Generation-B evidence artifact and is **NOT** required as
byte-exact package content. **No raw-discovery bytes, digest, fingerprint, or personal field may appear in
ANY tracked artifact, including the tracked run ledger.** A diagnostic raw-discovery hash, if computed,
remains **local and untracked**; it is never copied into the ledger and is never a package reference. The
generation's renderer **MUST** consume the frozen `S1` directly and must not re-run discovery as its render
input. The historical privacy finding is recorded **by reference**; **no personal value is transcribed into
this specification or into any revision-lane memo.**

### 11.4 Signing identity in tracked evidence

A signing identity participates in exactly one governed check (`P14`) and is admitted only in a
privacy-minimal derived form.

| Field class | Retention |
|---|---|
| bundle identifier | retained in `S4` (non-personal, pre-build declared; consumed by `P14`) |
| `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` | retained in the seal's `identity.json` (consumed by `P10`, `P14`); it is post-build and must not appear in `S4` |
| Requirements blob digest (special slot −2) and CMS blob digest | retained in the seal's `identity.json` as a **digest**, each under its own name (consumed by `P15`); post-build, never in `S4` |
| human-readable certificate common name | **NOT RETAINED** — in any artifact, in any generation, for any reason |
| email address | **NOT RETAINED** |
| personal name | **NOT RETAINED** |
| designated-requirement expression | **NOT RETAINED** — only its CodeDirectory slot digest |
| certificate-subject digest as a proxy for that expression | **NOT RETAINED** — the digest of the elided blob is recorded under its own name and never described as a subject digest; the CMS digest is also **not** signing-time stable and must not be used as a stable identity term |
| team identifier as a **declared field** | **NOT RETAINED**, and not retained for convenience |

**The team identifier: the honest limit, `MEASURED`.** The team identifier **is** structurally present
inside the retained `CodeDirectory` blob (the 10-character value at `teamOffset`, byte-equal to the value
`codesign` reports), because the `CodeDirectory` is the identity pre-image and cannot be elided. This
specification therefore does **not** claim "no team identifier is retained anywhere" — that claim is false
and would be a `P-MB-16`-class overclaim. What it claims, and what `P16` enforces, is narrower and true:
the team identifier is not retained as a **declared or textual field**, not duplicated into
`identity.json`, and not retained for convenience; and the privacy scan's domain is the declared and
textual projection members plus the elided members' recorded names, **not** the opaque `CodeDirectory`
byte blob. The net-new-exposure argument of §7.6 is unaffected: the team identifier was already inside the
signed executable's signature in every historical artifact of this pipeline.

`P16` evaluates the projection for the forbidden classes above, within that stated domain. `MEASURED`: the
repository's implemented secret scan matches credential patterns only and has **no** email or personal-name
pattern, so a leak of the personal-value class would be invisible to the existing audit; that is recorded as
a forward-compliance obligation, not a solved problem. **C² tension, resolved explicitly.** C² rev-6 §28
requires the designated-requirement *form* to be preserved across a bounded re-sign. This revision honours
that at the **code-signing layer** — the CodeDirectory special slot −2 binds the same Requirements blob, so
a byte-identical rendered entitlement policy and an unchanged designated-requirement binding both hold —
while **not** retaining the human-readable expression in tracked evidence. What is absent is only the
human-readable rendering, which no predicate needs.

### 11.5 Honest statement of what is not retained

Raw discovery bytes, the Requirements blob, the CMS blob and its certificate chain, and the human-readable
signing identity are **not retained**, and later semantic inspection of those objects is **unavailable by
design**. Their digests are retained seal-time measurements (§7.4), not reconstruction inputs.

---

## 12. Failure model

### 12.1 Vocabulary — 33 codes, one semantic condition each

| Code | One semantic condition | Evaluated at | Reachable because | Resulting branch |
|---|---|---|---|---|
| `OWNER_RULING_ABSENT` | zero **admissible** candidates for this generation | `N1`, `N5` | the authority path may hold no ruling, or none admitting this generation | `OD1_RETAIN`, continue |
| `OWNER_RULING_AMBIGUOUS` | **more than one** admissible distinct candidate | `N1`, `N5` | two distinct ids may both admit this generation | fail closed to `OD1_RETAIN` |
| `OWNER_RULING_UNRESOLVABLE` | a candidate's canonical artifact does not resolve, or one id carries divergent blobs | `N1`, `N5` | divergent bytes and non-resolving commits are constructible | `OD1_RETAIN` |
| `OWNER_RULING_DIGEST_MISMATCH` | resolved ruling bytes differ from the recorded digest | `N1`, `N5` | a recorded digest may disagree with the resolved blob | `OD1_RETAIN` |
| `OWNER_RULING_INAPPLICABLE` | `applicable_spec`/`applicable_plan` differ from this generation's `S3` blobs, or `authority` is empty | `N1`, `N5` | a ruling may admit the identity yet name another spec/plan | `OD1_RETAIN` |
| `OWNER_RULING_NOT_EFFECTIVE` | `decision ≠ ALLOW`, or `expires_at` lapsed, or `revocation_ref` resolves to an effective revocation | `N1`, `N5` | each of the three is constructible | `OD1_RETAIN` |
| `OWNER_RULING_ALREADY_CONSUMED` | this id was consumed by a different committed generation | `N1`, `N6c`, `N7` | a prior generation may carry the same id in `S10` | `OD1_RETAIN` |
| `OWNER_RULING_BRANCH_CONFLICT` | the echoed reference or branch differs from the verifier's resolution, or `P3` token coherence fails | `N1`, `N5` | a producer echo may disagree | `OD1_RETAIN` |
| `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` | a descendant commit after `S0` supersedes the resolved ruling without accounting | `N5` | a later owner act is constructible | `OD1_RETAIN`, new generation required |
| `OWNER_RULING_SUPERSESSION_INCOMPLETE` | `OD-1(b)` selected but a required record element is missing, or `S6.supersedes` does not name the resolved id | `N6b` | an incomplete delta is constructible | `OD1_RETAIN` |
| `GENERATION_IDENTITY_COLLISION` | the generation identity is reused | `N2` | an identity may be reused | fail closed |
| `RENDER_INPUT_NOT_FROZEN` | the render input is not the frozen `S1` | `N2`, `N4a`, `N5` | discovery may be re-run | fail closed |
| `OUTPUT_ROOT_AMBIGUOUS` | the effective write root has no unique recorded source, or disagrees with `S3` | `N2` | two sources may disagree | fail closed |
| `PREBUILD_ANCHOR_NOT_FROZEN` | `S7` was not created as specified, or an anchored digest read from it disagrees | `N3` | the commit may be absent or wrong | fail closed |
| `FROZEN_EVIDENCE_MUTATED_BY_BUILD` | an anchored path differs from its bytes in `S7` | `N5` | a build may write a tracked path | fail closed |
| `ANCHOR_DIGEST_NOT_RECORDED` | `S11` does not record each anchored input's digest | `N6a` | a recording step may be omitted | fail closed |
| `BUILD_OUTPUT_SEAL_NOT_FROZEN` | commit `B` was not created as specified, or a projection member re-read from it disagrees | `N4b` | the seal may be absent or divergent | fail closed |
| `SIGNING_ENTITLEMENTS_NOT_FROZEN` | the scratch signing bytes differ from `S2`, or the sealed payload does not parse-equal the extraction | `N4a`, `N5` | a swapped render is constructible | fail closed |
| `SIGNING_IDENTITY_DRIFT` | the derived signing-identity values differ from the verifier's re-read of `B` | `N4a`, `N5` | a substituted identity is constructible | fail closed |
| `SIGNED_BYTES_NOT_VERIFIER_DERIVED` | the measurement was not taken from commit `B` alone, or a caller/producer path selected the subject | `N5` | a swapped bundle is constructible | fail closed |
| `ENTITLEMENT_ALLOWLIST_VIOLATION` | a key in the extraction is outside `PERMITTED_ENTITLEMENT_KEYS`, or a `PROHIBITED_ENTITLEMENT_KEYS` key is present | `N5` | a widened entitlement set is constructible | fail closed |
| `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` | B1's byte-exact equality fails on the verifier-derived extraction | `N5` | a changed entitlement policy is constructible | fail closed |
| `BASELINE_ANCHOR_NOT_APPLIED` | `b1_mandatory` is true but `S11` records no applied B1 result | `N6a` | a recording omission is constructible | fail closed |
| `SEAL_PROJECTION_ELISION_INVALID` | a superblob member is neither retained nor elided-with-digest, or an elided member's digest does not equal its slot or derived binding | `N4b`, `N5` | a miscounted or mislabelled projection is constructible | fail closed |
| `SEAL_PROJECTION_PRIVACY_VIOLATION` | a retained projection member contains a forbidden personal-data field class | `N4b`, `N5` | a projection may include a personal value | fail closed |
| `RENDER_NOT_BYTE_REPRODUCIBLE` | a re-render from `S1` is not byte-identical to `S2` | `N6b` | a non-deterministic renderer is constructible | fail closed |
| `REPRODUCIBILITY_PROOF_VACUOUS` | an effective-field perturbation did not diverge, or a non-effective one did | `N6b` | a vacuous proof is constructible | fail closed |
| `SUPERSESSION_DELTA_INVALID` | the verifier-computed delta is empty, incomplete, or does not resolve to `S6` | `N6b` | an empty delta is constructible | fail closed |
| `RESULT_MANIFEST_NOT_FINAL` | `S10` was not created last among result artifacts, or includes itself or `S13`'s commit SHA, or its ruling-consumption record is malformed | `N6c` | a misordered or malformed manifest is constructible | fail closed |
| `EVIDENCE_PACKAGE_NOT_ADDITIVE` | `S13` modifies, deletes, renames or type-changes a path of `S7` or `S9` | `N7` | a non-additive diff is constructible | fail closed |
| `EVIDENCE_NOT_RETAINED` | a cited digest resolves to no retained home of §8.5 | `N7` | a scratch-only home is constructible | fail closed |
| `EVIDENCE_REFERENCE_UNRESOLVED` | a declared reference resolves to no arm of §8.4 | `N7` | a dangling reference is constructible | fail closed |
| `GENERATION_B_TIER1_GATE_UNMET` | a §13.2 prerequisite does not exist or does not verify | `N8` | the capabilities are absent at this base (`MEASURED`) | Generation B blocked |

**Removed from revision 1.** `OWNER_RULING_NOT_PRIOR` — under §9.3 the candidate domain is by construction
restricted to commits strictly prior to `S0`, so the condition is unreachable; a generation-authored echo
naming a non-prior commit is `OWNER_RULING_BRANCH_CONFLICT`. `OWNER_RULING_SCOPE_MISMATCH` — a candidate
whose applicability names another generation is simply not admissible, which reduces the admissible count
and resolves to `OWNER_RULING_ABSENT`; the code named an unreachable condition once enumeration replaced
reference-resolution. `TARGET_SAFETY_NOT_VALIDATED` — removed for a different reason: its condition is
reachable, but the predicate that would evaluate it is **not implementable**, so retaining the code would
have made the gate fail closed on a capability that cannot exist (§13.4). **Added relative to revision 1.**
`OWNER_RULING_INAPPLICABLE` (the previously uncoded applicability and authority-emptiness condition),
`ANCHOR_DIGEST_NOT_RECORDED` (the previously uncoded recording step), `BUILD_OUTPUT_SEAL_NOT_FROZEN`,
`SEAL_PROJECTION_ELISION_INVALID`, `SEAL_PROJECTION_PRIVACY_VIOLATION`.

### 12.2 No false single-stage invariant

A code **may** be evaluated and re-asserted at multiple stages, and that is intentional: fail-closed
conditions on the owner branch are re-asserted after the anchor freeze so that a post-freeze divergence
cannot pass. This specification therefore does **not** claim "every failure code appears at exactly one
stage", and it makes no completeness claim by literal-identifier search.

---

## 13. Implementation boundary, the `N8` gate, and target safety

### 13.1 This specification authorizes nothing

It defines the target architecture and does not authorize the implementation phase of §13.2, a plan, a
generation execution, a live probe, a widening, or a Gate promotion.

### 13.2 `N8` — required Tier-1 implementation phase

**`GENERATION B MUST NOT EXECUTE` until every row exists and verifies.** Each row is evaluated by a **named
command with an expected result**; a producer-authored boolean, prose statement, or caller-supplied path
satisfies no row. The gate is evaluated **before entry** and re-asserted before `N7`. Its evaluator is the
**verifier role**, and its result is recorded as `tier1_gate_state` in `S11` and as the pre-entry record in
the tracked run ledger. Neither record carries a personal value.

| # | Prerequisite | Machine check | Expected | Exists today |
|---|---|---|---|---|
| 1 | Frozen effective-input passthrough (`P7`) | build/sign invoked with the frozen snapshot; a forced re-render attempt must fail closed | exit 0 with no discovery call in the trace; forced re-render exits non-zero | NO (`stage-b-build-app.sh:11` re-runs discovery inline) |
| 2 | Generation-scoped owner-ruling resolver and admission (`P1`) | resolver run against fixtures with 0, 1 and 2 admissible distinct candidates, one divergent-blob candidate, and one incomparable-introduction candidate | 0 ⇒ `OWNER_RULING_ABSENT` + continue; 1 ⇒ resolved token; 2 ⇒ `OWNER_RULING_AMBIGUOUS`; divergent or incomparable ⇒ `OWNER_RULING_UNRESOLVABLE` | NO (§13.3) |
| 3 | No-ruling stronger-default behavior and `resolution_state` (`P2`) | pin a generation with no admissible ruling, then with two | `OD1_RETAIN`, `b1_mandatory = true`, lifecycle continues, B1 still evaluated; the echo carries `NO_ADMISSIBLE_RULING` then `MULTIPLE_ADMISSIBLE_RULINGS` | NO |
| 4 | Echo and token coherence (`P3`) | fixture whose `S3` echo disagrees with the verifier resolution | `OWNER_RULING_BRANCH_CONFLICT` | NO |
| 5 | Post-anchor amendment invalidation (`P4`) | amend the authority path in a descendant commit after `S7` | `OWNER_RULING_SUPERSEDED_AFTER_FREEZE`; `N7` blocked; `S7`'s tree unchanged | NO |
| 6 | One-shot consumption (`P5`) | replay a consumed `policy_decision_id` in a second generation | `OWNER_RULING_ALREADY_CONSUMED` | NO |
| 7 | Generation-identity derivation and separation (`P6`) | recompute the identity derivation; then reuse a committed identity | recomputation equals the `S3` echo; reuse ⇒ `GENERATION_IDENTITY_COLLISION` | NO (`GENERATION_IDENTITY_COLLISION` matches no file) |
| 8 | Sign-time byte binding (`P8`) | compare the bytes handed to the signer with `S2`; swap the scratch render | byte-equality, else `SIGNING_ENTITLEMENTS_NOT_FROZEN` | NO |
| 9 | Verifier-constructed `O_EXCL` destination and build-output seal `S9` as commit `B` (`P9`) | start twice against one destination; grep the CLI surface for the removed argument; create `B` and re-read every projection member | second start fails closed; the argument is absent; byte-equality for every member, else `BUILD_OUTPUT_SEAL_NOT_FROZEN` | NO (`O_EXCL` matches no file) |
| 10 | Verifier measurement from `S9`, no caller-supplied subject (`P10`) | run the verifier against a deliberately mismatched bundle; require no bundle/inventory subject argument on the CLI | `SIGNED_BYTES_NOT_VERIFIER_DERIVED` | NO |
| 11 | Exact `S8` retention and B1 (`P11`) | pinned-input run | `sha256(S8)` equals the constant, else `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` | NO |
| 12 | Baseline application record (`P12`) | inspect `S11` on a `b1_mandatory` run | B1 row present, else `BASELINE_ANCHOR_NOT_APPLIED` | NO |
| 13 | Entitlement key closure (`P13`) | fixtures with one permitted-set-violating key and each of the four prohibited network keys | `ENTITLEMENT_ALLOWLIST_VIOLATION` in every case | NO |
| 14 | Signing-identity derived-value check (`P14`) | fixture with a substituted pre-build declared value, and one with a post-build value wrongly placed in `S4` | `SIGNING_IDENTITY_DRIFT` | NO |
| 15 | Canonical projection, elision-digest computation and privacy scan (`P15`, `P16`) | reconstruct the projection manifest from the produced bundle; require the −2 slot and CMS digests to equal the declared elision digests; run the closed personal-value scan over declared and textual members | every superblob member accounted; digest equality, else `SEAL_PROJECTION_ELISION_INVALID`; zero forbidden classes, else `SEAL_PROJECTION_PRIVACY_VIOLATION` | NO |
| 16 | Supersession delta and record (`P17`) | `OD-1(b)` fixture with an empty delta and one with `S6.supersedes` mismatched | `SUPERSESSION_DELTA_INVALID`, `OWNER_RULING_SUPERSESSION_INCOMPLETE` | NO |
| 17 | Reproducibility byte equality and non-vacuity (`P18`, `P19`) | re-render from `S1`; then perturb one effective and one non-effective field | byte-equality with `S2`, else `RENDER_NOT_BYTE_REPRODUCIBLE`; divergence pattern as specified, else `REPRODUCIBILITY_PROOF_VACUOUS` | NO |
| 18 | Result finalization order and manifest record (`P20`, `P25`) | create result artifacts out of order; malform the consumption record | `RESULT_MANIFEST_NOT_FINAL` | NO |
| 19 | Anchor byte equality and digest recording (`P21`) | compare every anchored path against `git cat-file -p S7:<path>`; omit one digest from `S11` | agreement, else `FROZEN_EVIDENCE_MUTATED_BY_BUILD` / `PREBUILD_ANCHOR_NOT_FROZEN`; omission ⇒ `ANCHOR_DIGEST_NOT_RECORDED` | NO |
| 20 | Reference resolution including commit-object identities (`P22`) | fixture package with one reference of each of the four classes, one dangling reference, and one untagged reference | each tagged class resolves; dangling or untagged ⇒ `EVIDENCE_REFERENCE_UNRESOLVED` | PARTIAL — git mechanics exist, the arm-(c) resolver does not |
| 21 | Package retention and additivity (`P23`, `P24`) | per-hop diffs `S7`..`S9`, `S9`..`S13`, `S7`..`S13`; §8.5 resolution over the staged package | empty diffs, else `EVIDENCE_PACKAGE_NOT_ADDITIVE`; every digest resolves, else `EVIDENCE_NOT_RETAINED` | PARTIAL — git mechanics exist, no generator |
| 22 | `S9` later-re-measurement checks (§7.4) | from `B`'s tree alone, recompute member digests, the CodeDirectory identity, the code slots, the special slots −1/−3/−5/−7, and re-derive `S8` from the retained payload | every re-derivable member matches with no `codesign` re-execution | NO |
| 23 | Authoritative vocabulary and gate-coverage closure (`P26`) | mechanically require every `MACHINE_REQUIRES_TIER1` predicate to be named by at least one row of this table, and every §12.1 code to be named by a predicate | zero unguarded predicates; zero orphan codes | NO |

`P26`'s gate-coverage clause is what makes this table complete rather than illustrative: a predicate that no
row names is a capability with no gate, and the check fails closed on it. This is **not** a no-code Tier-0
generation. It requires code, hence a new substantive candidate and its own certification, and it must land
**before** any Generation-B freeze.

### 13.3 Measured statement of today's gap

`MEASURED` at this base, read-only: the v3 certification walk is a hard stub
(`scripts/verify-stage-b-sandbox.py:453` returns `V3_CERTIFICATION_WALK_NOT_YET_WIRED`); the verifier CLI
has no app/bundle/digest argument (its `add_argument` surface is `receipt`, `--repeat-receipt`,
`--allow-real`, `--os-evidence-capture`, `--target-safety-artifact`, `--now`, `--certification-surface`);
the controller requires a caller-supplied bundle path (`scripts/stage-b-signed-controller.py:544`,
`add_argument("--app", required=True)`); the producer emits its bundle path and nothing captures it
(`scripts/stage-b-build-app.sh:23`, `echo "$APP"`); the entitlement-allowlist code exists nowhere
(`ENTITLEMENT_ALLOWLIST_VIOLATION` matches no Python file); the ruling home does not exist
(`docs/gates/gate0/` contains only `COORDINATOR_STATE.md`); the existing secret scan cannot detect a
personal-value leak (it matches credential patterns only); no admissible verifier-derived `C07` precedent
exists (the validator's C07 check takes a caller-supplied inventory and defaults to
`NOT_OBSERVED`/`SIGNED_BUNDLE_NOT_PRESENT`); and the bundle's resource files are not sealed by the
signature (`CodeResources` has empty `files`/`files2`). **There is no admissible verifier-derived `C07`
precedent in the repository.**

### 13.4 Target safety — the orphan code removed and deferred

`TARGET_SAFETY_NOT_VALIDATED` is **removed**, resolving by option (B): the orphan code and its claim are
deleted from this specification, and target safety is deferred to the governing existing contract.

**Why option (A) is impossible, measured.** Option (A) would have defined a predicate by which the verifier
derives `target_safety_state` from the referenced validation attempt **and** the seal-derived signed
entitlement inventory. Three measured facts close that path:

1. `derive_target_safety_state(*, artifact, receipt_intent_label, run_config_digest,
   receipt_schema_version, now)` takes **no inventory parameter** and never compares an inventory; it only
   requires that the artifact's `configuration_binding.entitlement_inventory_digest` **is a digest**.
2. The C07 entitlement-inventory check is consumed by the **offline producer**
   `scripts/target-safety-validate.py`, which runs **before** the generation; it defaults to `NOT_OBSERVED` /
   `SIGNED_BUNDLE_NOT_PRESENT` when no inventory is supplied.
3. The only verifier-derived signed inventory in A′ comes from seal `B` at `N4b`, i.e. **during** the
   generation.

The offline artifact therefore cannot bind a digest of an inventory that does not yet exist, and
`derive_target_safety_state` — which returns `VALIDATED` only when every required check is `PASS` — can
never return `VALIDATED` in A′. Option (A) would have installed a **false prerequisite** that blocks
Generation B forever while claiming to gate it.

**What replaces it.** Target safety remains governed by C² rev-6 §11.5 and `C15`
(blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`), including the `target_safety_validation_ref` reference
carried in `S3` and the derived `VALIDATED` | `STALE` | `NOT_OBSERVED` vocabulary; this specification
asserts **no** target-safety result of its own and creates no predicate, node or failure code for it.

**Re-entry trigger.** If any future stage launches the application, this specification must be re-entered
with (i) a new predicate whose subject is the seal-derived inventory, (ii) a named failure code, and (iii)
an explicit statement of which artifact is the inventory's lawful home — because the temporal ordering above
must then be re-solved, not assumed. No orphan failure code remains in §12.1.

### 13.5 What must never be said

Until §13.2 lands and verifies, any description of Generation B must say **"not V1-protected, not
allowlist-protected"**. Producer-authored truth (including a producer-authored target-safety `PASS`) must
never substitute for verifier-derived truth.

---

## 14. Verification strategy

`V-1`…`V-28`. Each check states its class, drawn **only** from the four §6.1 labels. `DOCUMENT_CHECK`
checks are executable against this document's own text; `MACHINE_AVAILABLE_NOW` checks are executable with
repository tooling **and** an existing subject instance; `MACHINE_REQUIRES_TIER1` checks require the §13.2
capabilities and **were not executed in this turn**. There is no fifth label.

| # | Check | Method | Expected | Class |
|---|---|---|---|---|
| V-1 | Node count | count `S0`…`S13` rows in §3.1 | 14 | `DOCUMENT_CHECK` |
| V-2 | Stage and sub-stage counts | count `N0`…`N8` rows in §4.1 and §4.2 rows | 9 and 5 | `DOCUMENT_CHECK` |
| V-3 | Rank-group count | count distinct ranks in §4.3 | 10 | `DOCUMENT_CHECK` |
| V-4 | Always-present node count | 14 minus the conditional nodes `S5`, `S6` | 12 | `DOCUMENT_CHECK` |
| V-5 | **Edge-table rank validation** | for every §4.4 row require `CONSUMER_RANK > CONSUMED_RANK`, and require the row count to equal §3.2's declared 38 | 38 rows, zero violations | `DOCUMENT_CHECK` |
| V-6 | No self edge, no future edge | scan §4.4 for `CONSUMER == CONSUMED` or `CONSUMER_RANK ≤ CONSUMED_RANK` | zero | `DOCUMENT_CHECK` |
| V-7 | **Non-edge completeness** | every unordered pair sharing a rank appears in §4.5 | 7 rows, complete | `DOCUMENT_CHECK` |
| V-8 | Predicate count | count §6.2 rows | 27 | `DOCUMENT_CHECK` |
| V-9 | Failure-code count | count §12.1 rows **by row, not by token shape** (one code contains digits) | 34 | `DOCUMENT_CHECK` |
| V-10 | **Predicate-to-result closure** | every §6.2 row names ≥1 code defined in §12.1, or an explicit deterministic result | zero gaps | `DOCUMENT_CHECK` |
| V-11 | **Code-to-predicate closure** | every §12.1 row is named by ≥1 §6.2 predicate | zero orphans | `DOCUMENT_CHECK` |
| V-12 | **Reachability audit** | every §12.1 row has a non-empty `Reachable because` cell | zero empty | `DOCUMENT_CHECK` |
| V-13 | Creator/owner/consumer closure | every §3.1 row has exactly one creating stage, one owner and ≥1 named consumer | zero gaps | `DOCUMENT_CHECK` |
| V-14 | Normative-field consumer closure | every `Required = yes` field of §9.2 names a predicate that exists in §6.2 | zero unconsumed | `DOCUMENT_CHECK` |
| V-15 | **`S7`/`S9`/`S13` topology** | `parent(S9) = S7`, `parent(S13) = S9`, and `git diff --diff-filter=MDRT --name-only` is empty for `S7`..`S9`, `S9`..`S13` and `S7`..`S13` | empty for all three ranges | `MACHINE_REQUIRES_TIER1` |
| V-16 | **Commit-object reference resolution model** | §8.4 declares all four reference classes and arm (c), and no rule resolves a commit SHA as a file path | present | `DOCUMENT_CHECK` |
| V-17 | `S8`/`S9` binding | §4.4 rows 11–12 and §7.5 make commit `B` the only measurement subject; no caller or producer path appears | present | `DOCUMENT_CHECK` |
| V-18 | **Retention closure** | §8.5 arms (a)/(b)/(c) exist and commit identities are exempt from path resolution | present | `DOCUMENT_CHECK` |
| V-19 | **No raw-discovery evidence in tracked surfaces** | scan every tracked artifact of this revision, **including the run ledger**, for raw-discovery bytes, digests or fingerprints | zero; §11.3 holds | `DOCUMENT_CHECK` |
| V-20 | **No forbidden personal-data field class in NEW evidence** | scan the tracked evidence artifacts authored by this revision — **not** specification prose — for a human-readable certificate common name, email address, personal name, designated-requirement expression, or a `STANDING` token | zero new occurrences. Pre-existing occurrences in historical tracked files are a **disclosed residual** (§15.3), not a satisfied check, and the credential-only scanner is not an instrument for this class | `DOCUMENT_CHECK` |
| V-21 | Ruling candidate uniqueness and no-ruling default | §9.3 states identity, dedup, canonical introducing commit, divergent-blob and incomparable-introduction handling; §9.4 makes the default representable with `S5` nullable and the `resolution_state` vocabulary defined | both present | `DOCUMENT_CHECK` |
| V-22 | **Tier-classification honesty, mechanically** | every §6.2 row's class is one of the four §6.1 labels; no row is `MACHINE_AVAILABLE_NOW` (`MEMBERS = ∅` at this base); no row is described as enforced; and every `MACHINE_REQUIRES_TIER1` predicate is named by ≥1 §13.2 row | zero violations | `DOCUMENT_CHECK` |
| V-23 | **Record honesty, mechanically** | no §14 row's `Expected` names a result its `Method` cannot produce; no `DOCUMENT_CHECK` row requires a resolver or generation instance; no row claims an executed runtime result; each `MACHINE_REQUIRES_TIER1` row names the missing capability | zero violations | `DOCUMENT_CHECK` |
| V-24 | **Historical-finding closure by two-way set difference** | enumerate the source comment lists of every accepted lane and of the `P-MB-1`…`P-MB-18` adjudication into `F_source`, and the closure rows of the revision ledger into `D`; require `F_source \ D = ∅` **and** `D \ F_source = ∅` | both differences empty. A non-empty difference **blocks the ledger's disposition**; there is no "or reported" escape | `DOCUMENT_CHECK` over the ledger |
| V-25 | Placeholder scan | scan this document for `TBD`, `TODO` or an unfilled section | zero | `DOCUMENT_CHECK` |
| V-26 | Authority immutability | `git hash-object` the four immutable authorities against §1 | blobs match | `MACHINE_AVAILABLE_NOW` (its four subject files exist today — the only such check in this table) |
| V-27 | **Runtime default-check fixture** | run the resolver and the default path on a fixture generation with no admissible ruling, and on one with two | `OWNER_RULING_ABSENT` then `OWNER_RULING_AMBIGUOUS`; `OD1_RETAIN`; B1 applied; the echo token correct in both cases | `MACHINE_REQUIRES_TIER1` |
| V-28 | **Seal re-measurement fixture** | from `B`'s tree alone, re-derive every `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` member | byte-equality with no `codesign` | `MACHINE_REQUIRES_TIER1` |

**Honest limits.** `V-27` and `V-28` require the §13.2 capabilities and were **not** executed. The
`DOCUMENT_CHECK` class verifies this specification's internal consistency; it is not a runtime
certification. `V-20` cannot be satisfied by the repository's implemented secret scan, which matches
credential shapes only; the personal-value class is a forward-compliance obligation whose historical
occurrences are disclosed in §15.3 rather than claimed clean. Because revision 1 shows that a count check
can pass while the invariant it names is falsified, `V-5` is bound to the explicit edge table of §4.4 — the
sole graph of record — and not to prose "consumed by" cells.

---

## 15. Historical finding coverage

The full 227-row matrix is **referenced, not copied**:
`docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-F-local-defect-interaction.md`.

| Class | Representative members | Structural rule in this revision |
|---|---|---|
| **RC-A** — unbounded artifact-graph coupling | `MC-1`; `MB-1`, `RD-7`, `E-33`; `CY-2`…`CY-6` | `I-1` plus the explicit edge table (§4.4) and `I-2`/§4.5; the anchor set is a verifier constant (`I-3`); no separate anchor artifact (§3.2) |
| **RC-B** — mutation-after-freeze via hybrid artifacts | `MC-2`; `MB-4`, `RD-2` | `I-4`, `I-5`, `P21`, `P24`; the additive chain `S7` ≺ `S9` ≺ `S13` (§8.6) |
| **RC-C** — producer election of a security branch | `MC-3`; `O-14`/`O-15` write-only fields | `I-6`, `I-12`, `P1`–`P6`; the selector lives in the owner nodes, external and strictly prior to `S0`; the generation identity is fixed before `N1` |
| **RC-D** — a record asserts completeness it lacks | `MC-4`, `MC-5`; `MB-1`, `MB-2`, `R1-BLOCKER-1` | `V-24`'s set-difference instrument; `V-10`, `V-11`, `V-12`, `V-14`; §12.2 refuses the false single-stage invariant; §14 labels every check's class and refuses results it cannot produce |
| **RC-E** — descriptive-artifact creep | cumulative | §16 line and scope discipline; historical artifacts referenced rather than reproduced |

### 15.1 Explicit accounting for `MC-1`…`MC-5` and `N-12`

| Finding | Disposition in this revision |
|---|---|
| `MC-1` — the mutual digest cycle made the anchor uncreatable | **Structurally eliminated**: the separate anchor artifact is dropped, the anchor set is a verifier constant, and the edge table forbids the edge (§3.2, §4.4, §4.6) |
| `MC-2` — a frozen manifest re-verified after a hybrid artifact was rewritten | **Structurally eliminated**: no in-anchor manifest, no hybrid path, additive chain checked per hop (§3.2, §8.6, `I-4`, `I-5`, `P21`, `P24`) |
| `MC-3` — the branch selector was producer-authored and bound by nothing | **Addressed by externalization plus binding; enforcement remains Tier-1.** The selector is owner-authored and strictly prior to `S0`, the generation identity is now **verifier-derived** before `N1` (`P6`), and the generation's reference is an echo over a closed `resolution_state` vocabulary (`P1`–`P5`). **The enforcement code does not exist yet** (§13.2 row 2) |
| `MC-4` — a reported finding had no disposition while two surfaces asserted completeness | **Handled as a completeness process**: no literal-identifier grep is used, and the instrument is `V-24`'s **two-way** set difference. `N-12`'s defect is resolved by one identity term and one code (§12.2, §14) |
| `MC-5` — a false "exactly one canonical stage" assertion with a recorded `PASS` | **Not inherited and repaired**: many-to-many stage evaluation is declared intentional, `V-22`/`V-23` forbid a check whose class or method cannot produce its stated result, and `V-5` uses the sole graph of record (§12.2, §14) |
| `N-12` — identity-code ambiguity | **Structurally resolved**: one identity concept, `GENERATION_IDENTITY_COLLISION`, defined in §12.1 and evaluated at `N2` by `P6`; the term "namespace reuse" is not used |

### 15.2 Closure of `P-MB-1`…`P-MB-18`

The eighteen material groups of the revision-1 failure are dispositioned **one row each** in the revision
run ledger `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/ledger.md`, with the
columns `P-MB ID | ROOT CAUSE | REVISION CHANGE | STATUS | INDEPENDENT REVIEW RESULT`. No finding is
dispositioned by omission; the instrument is the two-way set difference of `V-24`.

### 15.3 Standing residuals

Named so that no reader mistakes them for solved: the environment-bound half of `C5` guarding (B1's
dependence on canonical worktree and versioned roots); `R6` (`models/` and `output/` are ignored, so model
and synthetic identity cannot be durable evidence); `R7` (`codesign`/`swift build` network behaviour is
`NOT_OBSERVED`); `R12` (producer-authored self-attestation of `S11`, `S12` and — under the verified-role
limit of §9.7 — the verifier-role artifacts `S8` and `S9`, whose "verifier" ownership is a **role** claim,
not a principal separation); `LD-6` (the live, undetected tracked `C07` source/digest mismatch) and the
forward-compliance obligation of §11.4, both outside this turn's write authority; the §7.5 extra
non-load-bearing transformation, which remains `NON_LOAD_BEARING` until a second fixture is demonstrated;
the **already-present team identifier inside every retained `CodeDirectory`** (§11.4), which is structural
and unavoidable rather than a retained convenience field; the **historical personal-value occurrences** in
pre-existing tracked files, which `V-20` discloses rather than claims clean; and the **`C07`
entitlement-inventory gap**, which A′ does not close — an offline validation attempt cannot bind a digest of
a seal-derived inventory, which is why target safety is deferred (§13.4) rather than claimed satisfied.

---

## 16. Scope, size discipline, and disposition

**Line budget, stated honestly.** The target for this revision is **600–900 lines**. The frozen revision-2
candidate is **longer than that target**, and this section does not claim otherwise. The overage is
deliberate and is recorded as a justified exception in the revision run ledger
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/ledger.md`; the exact line count is
recorded there and in the turn's final report, not asserted here as a fixed number that a later edit could
falsify. The reason is structural rather than narrative: the load-bearing content is five machine-readable
tables — the 38-row dependency edge table (§4.4), the 7-row declared non-edge table (§4.5), the 26
predicates (§6.2), the 33 failure codes (§12.1), the 23-row `N8` gate (§13.2) and the 28 verification checks
(§14) — and those tables are precisely the closure surface that `P-MB-1`, `P-MB-2`, `P-MB-3`, `P-MB-9`,
`P-MB-10`, `P-MB-12`, `P-MB-13`, `P-MB-17` and `P-MB-18` require. Compressing them into prose is the exact
defect `P-MB-3` identified, where a "consumed by" cell could not be resolved by the check that named it.
Prose has been reduced to the minimum that keeps each table interpretable; `RC-E` (descriptive-artifact
creep) is addressed by **not** embedding the 227-row finding matrix, the historical certification
transcripts, the owner-decision texts, or any repeated evidence narrative — all are referenced by path and
blob.

A future revision **must not add a node, a stage, a rank, a predicate or a failure code without naming what
it replaces, or why the addition is necessary.**

The terminal disposition for this turn is recorded in the revision run ledger, one of
`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_READY_FOR_WRITING_PLANS`,
`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_NOT_READY`, or
`GATE0_RECOVERY_EVIDENCE_DAG_ARCHITECTURE_RECONSIDERATION_REQUIRED`.

**This specification does not authorize implementation, does not invoke plan writing, and is not a
certification.**
