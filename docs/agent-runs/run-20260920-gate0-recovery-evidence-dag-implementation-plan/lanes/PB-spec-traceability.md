# PB-spec-traceability — revision-7 requirement inventory

REVIEW_ONLY lane. No plan prose, no edits outside this file.

## 0. Lane identity and freeze identity

| Item | Value |
|---|---|
| `run_id` | `run-20260920-gate0-recovery-evidence-dag-implementation-plan` |
| `lane_id` | `PB-spec-traceability` |
| Lane branch | `agent/run-20260920-gate0-recovery-evidence-dag-implementation-plan/PB-spec-traceability` |
| Base SHA | `8a5e4fd91d85b19218687c425a6a579cacb72a9d` |
| Worktree | `<lane-root>/run-20260920-gate0-recovery-evidence-dag-implementation-plan/lanes/PB-spec-traceability` |
| Mode / reasoning contract | `deepseek-flash` / high — declared, not self-escalated |
| `EFFECTIVE_MODEL` | `deepseek-flash`, `reasoningEffort=high`, provider `deepseek-official` — observed in this lane's own session descriptor `<user-home>/.dsh/storages/session_projcache/sessions/829e9274-b2c3-4575-8873-db4e56195ecd.json` → `record.rows.modelSelection.val.lastUsed` |
| Nested delegation | none |
| Subject commit | `9c9d1f7e63b7015cf628aadfd493210a430c02f7` |
| Subject path | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| Subject blob | `c2011ad8874a24d8d3459e20cf6d89d53472ccc1` |
| Subject sha256 | `c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b` (recomputed from `git show 9c9d1f7e:<path> \| shasum -a 256` — MATCH) |
| Subject lines | 1494 (`wc -l` on the subject blob — MATCH) |
| Working-tree copy | sha256 identical to the subject blob at this base commit — the subject read was nevertheless taken from `git show 9c9d1f7e:<path>`, pipe-dumped to `/tmp/r7-spec.md`, and all counts were derived from that dump |

All counts in this memo were re-derived mechanically (row enumeration + separator/header detection over the subject dump), not copied from §3.3. §3.3's echo was then compared. Unknowns are marked `NOT_OBSERVED`.

### Owner-path shorthand (used only to keep §9 compact)

| Shorthand | Resolves to |
|---|---|
| `NEW:feasibility/<m>.py` | `src/gate0/feasibility/<m>.py` — file does **not** exist at this base (proposed) |
| `EX:feasibility/<m>.py` | `src/gate0/feasibility/<m>.py` — exists at this base |
| `EX:src/<m>.py` | `src/gate0/<m>.py` — exists |
| `EX:scripts/<s>` | `scripts/<s>` — exists |
| `unit/<t>.py` | `tests/gate0/unit/<t>.py` (`test_*.py` naming follows the 54 existing files in that directory) |

Proposed test stems use the existing `test_macos_stage_b_*` / `test_stage_b_*` / `test_evidence_dag_*` families.

---

## 1. `TABLE-NODES` (§3.1) — node inventory

12 rows. `S5` (`OWNER_RULING`) and `S6` (`OWNER_DELTA`) do **not** remain (§2.2, §3.2).

| ID | Semantic name | Creator stage | Owner role | Identity / digest home | Named consumers | Rank |
|---|---|---|---|---|---|---|
| `S0` | `HISTORICAL_HEAD` | by reference | repository history | its commit SHA | `S7` (parent), `S10` | 0 |
| `S1` | `EFFECTIVE_RENDER_INPUT_SNAPSHOT` | `N2` | producer | bytes pinned in `S7`; digest recorded in `S11` (single home) | `S2`, `S7`, `S11`, `S12` | 1 |
| `S2` | `RENDERED_ENTITLEMENTS` | `N2` | producer | bytes pinned in `S7`; digest recorded in `S11`; sealed-payload binding in `S9` | `S7`, `S9`, `S11`, `S12` | 2 |
| `S3` | `RUN_CONFIG` | `N2` | producer | bytes pinned in `S7`; digest recorded in `S11` | `S7`, `S11` | 1 |
| `S4` | `SOURCE_IDENTITY` | `N1` | producer | bytes pinned in `S7`; digest recorded in `S11` | `S7`, `S11` | 1 |
| `S7` | `PREBUILD_ANCHOR` — commit `A` | `N3` | producer (commit creation only) | own commit SHA; no path inside its tree records it | `S9` (parent), `S13` (parent, contains bytes), `S10` | 3 |
| `S9` | `SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL` — commit `B` | `N4b` | **verifier** | own commit SHA recorded forward in `S10`; `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` in the seal's `identity.json` | `S8`, `S11`, `S13` (parent), `S10` | 4 |
| `S8` | `S8_VERIFIER_EXTRACTION_BYTES` | `N5` | **verifier** | digest recorded in `S10`; bytes and digest retained in `S13`'s tree | `S11`, `S12`, `S13` | 5 |
| `S11` | `VERIFICATION_RECORD` | `N6a` | producer | digest recorded in `S10` | `S10`, `S12`, `S13` | 6 |
| `S12` | `REPRODUCIBILITY_ATTESTATION` | `N6b` | producer | digest recorded in `S10` | `S10`, `S13` | 7 |
| `S10` | `RESULT_MANIFEST` (post-seal identity home; created last; self-excluding) | `N6c` | producer | self-excluding; integrity from `S13`'s tree | `S13` | 8 |
| `S13` | `EVIDENCE_PACKAGE` — commit `E` | `N7` | producer | content-addressed commit SHA, recorded forward only in the tracked run ledger | the tracked run ledger and later audits (by path) | 9 |

Single-valued digest homes: `S1`…`S4` digests are recorded **only** in `S11`; there is no `S10 ⟸ S2`/`S3`/`S4` edge and `S10` is not a digest home for them. `S8`, `S9`, `S11`, `S12` are recorded in `S10`. No path inside `S7`'s tree records `S7`'s SHA; no path inside `B`'s tree records `B`'s commit SHA or tree SHA.

**Node consumers check (V-12):** all 12 nodes name ≥1 consumer in their own row — MATCH.

---

## 2. `TABLE-STAGES` (§4.1) and the sub-stage table (§4.2)

### 2.1 Stages — 9 rows

| Stage | Action | Writes | Fails closed on |
|---|---|---|---|
| `N0` | record `S0` by reference | nothing | — |
| `N1` | freeze `S4`; verify the §7.3 verifier-derived authority tuple; record the generation's echo-coherence result | `S4` | `AUTHORITY_ECHO_MISMATCH` |
| `N2` | capture `S1`; render `S2` from `S1` only; write `S3` | `S1`, `S2`, `S3` | `RENDER_INPUT_NOT_FROZEN`, `OUTPUT_ROOT_AMBIGUOUS`, `GENERATION_IDENTITY_COLLISION` |
| `N3` | freeze `S7` (commit `A`, parent `S0`) adding exactly `{S1,S2,S3,S4}`; re-read every anchored path from the commit object | `S7` | `PREBUILD_ANCHOR_NOT_FROZEN` |
| `N4` | build/sign into the verifier-constructed sealed destination, then seal; sub-order `N4a ≺ N4b` | `S9` (destination is scratch, never tracked) | `SIGNING_ENTITLEMENTS_NOT_FROZEN`, `SIGNING_IDENTITY_DRIFT`, `BUILD_OUTPUT_SEAL_NOT_FROZEN`, `SEAL_PROJECTION_ELISION_INVALID` |
| `N5` | verifier measurement, read-only over `B`'s tree: object re-read; exact `S8` re-read and digest; signing-identity re-read; entitlement-key closure | `S8` | `SIGNED_BYTES_NOT_VERIFIER_DERIVED`, `FROZEN_EVIDENCE_MUTATED_BY_BUILD`, `ENTITLEMENT_ALLOWLIST_VIOLATION`, `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` |
| `N6` | result artifacts in sub-order `N6a ≺ N6b ≺ N6c` | `S11`, `S12`, `S10` | `ANCHOR_DIGEST_NOT_RECORDED`, `RENDER_NOT_BYTE_REPRODUCIBLE`, `REPRODUCIBILITY_PROOF_VACUOUS`, `RESULT_MANIFEST_NOT_FINAL`, `AUTHORITY_CONSUMPTION_NOT_RECORDED` |
| `N7` | commit `S13` `EVIDENCE_PACKAGE`, parent `S9` | `S13` | `EVIDENCE_PACKAGE_NOT_ADDITIVE`, `EVIDENCE_NOT_RETAINED`, `EVIDENCE_REFERENCE_UNRESOLVED` |
| `N8` | Generation-B execution gate — the eligibility precondition of §14; creates no artifact and produces no evidence; evaluated **before entry** and **re-asserted before `N7`** | nothing | `GENERATION_B_TIER1_GATE_UNMET` |

`N2` has an internal dependency (`S2 ⟸ S1`) but no sub-stage split: `S1` is captured and frozen before `S2` is rendered; `S3` is written from producer-authored values and verifier-derived echoes only.

### 2.2 Sub-stages — 5 rows, ordering constraints

| Sub-stage | Artifact | Constraint |
|---|---|---|
| `N4a` | sealed scratch destination | BUILD/SIGN: terminal mutating act of the build boundary; writes directly into the verifier-constructed destination |
| `N4b` | `S9` | SEAL: must complete **before** any launch, retry, entitlement extraction used as evidence, post-build verifier measurement, or repeatability walk |
| `N6a` | `S11` | may record `S1`…`S4`, `S7`, `S8`, `S9` and the `P17` design-record values; **must not** record `S10` or `S12` |
| `N6b` | `S12` | may record `S1`, `S2`, `S8`, `S11`; **must not** record `S10` |
| `N6c` | `S10` | may record `S0`, `S7`, `S8`, `S9` (commit SHA, tree SHA, member blob ids), `S11`, `S12` and the `P17` design-record values; **must exclude itself and `S13`'s commit SHA** |

Declared ordering constraints, in full: `N4a ≺ N4b`; `N6a ≺ N6b ≺ N6c`; `N2`'s intra-stage `S1` before `S2`; §9.3's result-boundary order `measurement (S8) ≺ S11 ≺ S12 ≺ S10 ≺ S13`; §9.6's `S7` ≺ `S9` ≺ `S13`. Permitted-record sets above are also closure constraints at each sub-stage.

---

## 3. `TABLE-PREDICATES` (§5.2) — 29 rows

Every row's class is `MACHINE_REQUIRES_TIER1` (mechanically confirmed: the class column has exactly one distinct value). `MACHINE_AVAILABLE_NOW` has **no** member among §5.2 rows.

| # | Predicate name | Class | Evaluated at | Failure code |
|---|---|---|---|---|
| `P1` | Verifier-derived authority binding and echo coherence | `MACHINE_REQUIRES_TIER1` | `N1`, re-asserted `N5` | `AUTHORITY_ECHO_MISMATCH` |
| `P2` | Generation identity derivation and separation | `MACHINE_REQUIRES_TIER1` | `N2` | `GENERATION_IDENTITY_COLLISION` |
| `P3a` | Capture-boundary coherence — render input | `MACHINE_REQUIRES_TIER1` | `N2`, `N4a`, `N5` | `RENDER_INPUT_NOT_FROZEN` |
| `P3b` | Capture-boundary coherence — write root | `MACHINE_REQUIRES_TIER1` | `N2`, `N4a`, `N5` | `OUTPUT_ROOT_AMBIGUOUS` |
| `P4` | Sign-time byte binding | `MACHINE_REQUIRES_TIER1` | `N4a` | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |
| `P5a` | Seal freeze | `MACHINE_REQUIRES_TIER1` | `N4b` | `BUILD_OUTPUT_SEAL_NOT_FROZEN` |
| `P5b` | Post-seal identity home | `MACHINE_REQUIRES_TIER1` | `N6c` | `SEAL_IDENTITY_HOME_INCOMPLETE` |
| `P6` | Verifier-derived measurement binding | `MACHINE_REQUIRES_TIER1` | `N5` | `SIGNED_BYTES_NOT_VERIFIER_DERIVED` |
| `P7` | B1 byte-exact | `MACHINE_REQUIRES_TIER1` | `N5` | `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` |
| `P8` | Exact `S8` retention | `MACHINE_REQUIRES_TIER1` | `N5`, `N7` | `S8_NOT_RETAINED_EXACTLY` |
| `P9` | Baseline application completeness | `MACHINE_REQUIRES_TIER1` | `N6a` | `BASELINE_ANCHOR_NOT_APPLIED` |
| `P10` | Entitlement key closure | `MACHINE_REQUIRES_TIER1` | `N5` | `ENTITLEMENT_ALLOWLIST_VIOLATION` |
| `P11` | Signing-identity derived-value drift | `MACHINE_REQUIRES_TIER1` | `N4a`, `N5` | `SIGNING_IDENTITY_DRIFT` |
| `P12` | Seal projection integrity | `MACHINE_REQUIRES_TIER1` | `N4b`, `N5` | `SEAL_PROJECTION_ELISION_INVALID` |
| `P13` | Privacy projection scan | `MACHINE_REQUIRES_TIER1` | `N4b`, `N5` | `SEAL_PROJECTION_PRIVACY_VIOLATION` |
| `P14` | Reproducibility byte equality | `MACHINE_REQUIRES_TIER1` | `N6b` | `RENDER_NOT_BYTE_REPRODUCIBLE` |
| `P15` | Reproducibility non-vacuity | `MACHINE_REQUIRES_TIER1` | `N6b` | `REPRODUCIBILITY_PROOF_VACUOUS` |
| `P16` | Result finalization order | `MACHINE_REQUIRES_TIER1` | `N6a`–`N6c` | `RESULT_MANIFEST_NOT_FINAL` |
| `P17` | Design-record record | `MACHINE_REQUIRES_TIER1` | `N1` pre-check, `N6c` | `AUTHORITY_CONSUMPTION_NOT_RECORDED` |
| `P18a` | Anchor byte equality | `MACHINE_REQUIRES_TIER1` | `N3` | `PREBUILD_ANCHOR_NOT_FROZEN` |
| `P18b` | Frozen-evidence immutability | `MACHINE_REQUIRES_TIER1` | `N5` | `FROZEN_EVIDENCE_MUTATED_BY_BUILD` |
| `P18c` | Anchor digest recording | `MACHINE_REQUIRES_TIER1` | `N6a` | `ANCHOR_DIGEST_NOT_RECORDED` |
| `P19` | Reference closure | `MACHINE_REQUIRES_TIER1` | `N5`, `N6c`, `N7` | `EVIDENCE_REFERENCE_UNRESOLVED` |
| `P20` | Retention closure | `MACHINE_REQUIRES_TIER1` | `N7` | `EVIDENCE_NOT_RETAINED` |
| `P21` | Additive package | `MACHINE_REQUIRES_TIER1` | `N7` | `EVIDENCE_PACKAGE_NOT_ADDITIVE` |
| `P22` | Tier-1 gate (aggregate) | `MACHINE_REQUIRES_TIER1` | before entry, re-asserted before `N7` | `GENERATION_B_TIER1_GATE_UNMET` |
| `P23` | Gate-coverage closure | `MACHINE_REQUIRES_TIER1` | before entry, re-asserted before `N7` | `GATE_COVERAGE_INCOMPLETE` |
| `P24` | Envelope-reference acceptance | `MACHINE_REQUIRES_TIER1` | `N2`, `N5` | `ENVELOPE_REFERENCE_NOT_ACCEPTED` |
| `P25` | Legacy raw-discovery prohibition (incl. tracked run ledger) | `MACHINE_REQUIRES_TIER1` | `N1`–`N7` | `RAW_DISCOVERY_RETAINED` |

`V-7` bijection mechanically verified: the 29 predicate rows name 29 **distinct** codes, with zero codes named twice, zero codes in `TABLE-CODES` unnamed, and zero codes named that are absent from `TABLE-CODES`.

---

## 4. `TABLE-CODES` (§13.1) — 29 rows, one semantic condition each

| Code | Semantic condition (exact) | Evaluated at | Resulting branch |
|---|---|---|---|
| `AUTHORITY_ECHO_MISMATCH` | an echoed authority value in `S3` differs from the verifier-derived value of §7.2 | `N1`, `N5` | fail closed |
| `AUTHORITY_CONSUMPTION_NOT_RECORDED` | `S10`/`S11` do not record the design record's `decision_record_id`, its resolved blob digest, or this generation's own provenance acknowledgement of its `N1` authority derivation | `N1` pre-check, `N6c` | fail closed on the record; B1 unaffected |
| `GENERATION_IDENTITY_COLLISION` | the verifier-derived generation identity is reused by a committed generation | `N2` | fail closed |
| `RENDER_INPUT_NOT_FROZEN` | the render input is not the frozen `S1` | `N2`, `N4a`, `N5` | fail closed |
| `OUTPUT_ROOT_AMBIGUOUS` | the effective write root has no unique recorded source, or disagrees with `S3` | `N2` | fail closed |
| `PREBUILD_ANCHOR_NOT_FROZEN` | `S7` was not created as specified, or an anchored digest read from it disagrees | `N3` | fail closed |
| `FROZEN_EVIDENCE_MUTATED_BY_BUILD` | an anchored path differs from its bytes in `S7` | `N5` | fail closed |
| `ANCHOR_DIGEST_NOT_RECORDED` | `S11` does not record each anchored input's digest | `N6a` | fail closed |
| `BUILD_OUTPUT_SEAL_NOT_FROZEN` | commit `B` was not created as specified, or a projection member re-read from it disagrees | `N4b` | fail closed |
| `SEAL_IDENTITY_HOME_INCOMPLETE` | `S10` omits `B`'s commit SHA, `B`'s tree SHA or a member blob id, or a member of `B`'s own tree carries `B`'s own SHA or tree SHA | `N6c` | fail closed |
| `SIGNING_ENTITLEMENTS_NOT_FROZEN` | the scratch signing bytes differ from `S2` | `N4a`, `N5` | fail closed |
| `SIGNING_IDENTITY_DRIFT` | the derived signing-identity values differ from the verifier's re-read of `B` | `N4a`, `N5` | fail closed |
| `SIGNED_BYTES_NOT_VERIFIER_DERIVED` | the measurement was not taken from commit `B` alone, or a caller/producer path selected the subject | `N5` | fail closed |
| `ENTITLEMENT_ALLOWLIST_VIOLATION` | a key in the extraction is outside `PERMITTED_ENTITLEMENT_KEYS`, or a `PROHIBITED_ENTITLEMENT_KEYS` key is present | `N5` | fail closed |
| `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` | B1's byte-exact equality fails on the retained `S8` bytes | `N5` | fail closed |
| `S8_NOT_RETAINED_EXACTLY` | the exact `S8` bytes are not retained in `S13`'s tree, or `parsed(S8)` differs from `parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)` | `N7` | fail closed |
| `BASELINE_ANCHOR_NOT_APPLIED` | `S11` records no applied B1 result | `N6a` | fail closed |
| `SEAL_PROJECTION_ELISION_INVALID` | a superblob member is neither retained nor elided-with-digest; or an elided member's digest does not equal its slot or derived binding; or, in the supported seal schema (`nSpecialSlots = 7`), an unbound special slot −4 or −6 is non-zero rather than the required all-zero entry | `N4b`, `N5` | fail closed |
| `SEAL_PROJECTION_PRIVACY_VIOLATION` | a retained projection member contains a forbidden personal-data field class | `N4b`, `N5` | fail closed |
| `RENDER_NOT_BYTE_REPRODUCIBLE` | a re-render from `S1` is not byte-identical to `S2` | `N6b` | fail closed |
| `REPRODUCIBILITY_PROOF_VACUOUS` | an effective-field perturbation did not diverge, or a non-effective one did | `N6b` | fail closed |
| `RESULT_MANIFEST_NOT_FINAL` | `S10` was not created last among result artifacts, or includes itself or `S13`'s commit SHA | `N6c` | fail closed |
| `EVIDENCE_PACKAGE_NOT_ADDITIVE` | `S13` modifies, deletes, renames or type-changes a path of `S7` or `S9` | `N7` | fail closed |
| `EVIDENCE_NOT_RETAINED` | a value recorded in this generation's own artifacts is assigned to no retention mode of §9.5; or is assigned to `RETAINED_OBJECT` and resolves to no retained home under arm (a), (b) or (c) of §9.4; or is claimed in `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` outside the closed set `MEASUREMENT_ONLY_DIGEST_KEYS`, or without its `P12` elision binding, or while a retained pre-image exists | `N7` | fail closed |
| `EVIDENCE_REFERENCE_UNRESOLVED` | a declared reference resolves to no arm of §9.4 | `N7` | fail closed |
| `RAW_DISCOVERY_RETAINED` | raw-discovery bytes, a raw-discovery digest or fingerprint, or a personal field appears in a tracked artifact of this generation, including the tracked ledger | `N1`–`N7` | fail closed |
| `GENERATION_B_TIER1_GATE_UNMET` | a §14.2 prerequisite does not exist or does not verify | `N8` | Generation B blocked |
| `GATE_COVERAGE_INCOMPLETE` | a `MACHINE_REQUIRES_TIER1` predicate of §5.2 is named by no §14.2 row | `N8` | Generation B blocked |
| `ENVELOPE_REFERENCE_NOT_ACCEPTED` | `S3`'s `execution_mode` or `target_safety_validation_ref` is absent, or is rejected by the governing C² rev-6 / rev-9 envelope checks | `N2`, `N5` | fail closed |

Vocabulary bookkeeping (declared and re-derived): 33 rows − 11 removed + 7 added = 29. Removed set (11, all `OD-1(b)` machinery): `OWNER_RULING_ABSENT`, `OWNER_RULING_AMBIGUOUS`, `OWNER_RULING_UNRESOLVABLE`, `OWNER_RULING_DIGEST_MISMATCH`, `OWNER_RULING_INAPPLICABLE`, `OWNER_RULING_NOT_EFFECTIVE`, `OWNER_RULING_ALREADY_CONSUMED`, `OWNER_RULING_BRANCH_CONFLICT`, `OWNER_RULING_SUPERSEDED_AFTER_FREEZE`, `OWNER_RULING_SUPERSESSION_INCOMPLETE`, `SUPERSESSION_DELTA_INVALID`. Also removed: `OWNER_RULING_NOT_PRIOR`, `OWNER_RULING_SCOPE_MISMATCH`, `TARGET_SAFETY_NOT_VALIDATED`. Added set (7): `AUTHORITY_ECHO_MISMATCH`, `AUTHORITY_CONSUMPTION_NOT_RECORDED`, `ENVELOPE_REFERENCE_NOT_ACCEPTED`, `GATE_COVERAGE_INCOMPLETE`, `RAW_DISCOVERY_RETAINED`, `S8_NOT_RETAINED_EXACTLY`, `SEAL_IDENTITY_HOME_INCOMPLETE`.

---

## 5. `TABLE-TIER1-GATE` (§14.2) — 21 rows

Row-kind partition (declared, §14.2): rows **1–18** capability (each names ≥1 predicate id; together `P22`'s domain); row **19** aggregate (names `P22`); row **20** closure (names `P23`); row **21** re-verification (names **no** predicate id, outside `P22`'s domain; requirement is §8.7/`I-9`).

| # | Kind | Prerequisite | Machine check | Expected | Exists today |
|---|---|---|---|---|---|
| 1 | capability | verifier-derived authority binding and echo coherence (`P1`) | derive the §7.2 tuple from repository authority; substitute each `S3` echo with a divergent value | derivation succeeds; every substitution ⇒ `AUTHORITY_ECHO_MISMATCH` | NO (tuple derivation absent) |
| 2 | capability | frozen effective-input passthrough (`P3a`, `P3b`) | build/sign with the frozen snapshot; force a re-render attempt | exit 0 with no discovery call in the trace; forced re-render exits non-zero | NO (`scripts/stage-b-build-app.sh:11` re-runs discovery inline — verified) |
| 3 | capability | generation-identity derivation and separation (`P2`) | recompute the identity derivation; reuse a committed identity | recomputation equals the `S3` echo; reuse ⇒ `GENERATION_IDENTITY_COLLISION` | NO (code matches no implementation file — verified) |
| 4 | capability | sign-time byte binding (`P4`) | compare signer-input bytes with `S2`; swap the scratch render | byte-equality, else `SIGNING_ENTITLEMENTS_NOT_FROZEN` | NO |
| 5 | capability | verifier-constructed `O_EXCL` destination and seal `S9` as commit `B` (`P5a`, `P5b`) | start twice against one destination; grep the CLI surface for the removed argument; create `B`, re-read every projection member; verify `S10` carries `B`'s commit SHA, tree SHA and member blob ids | second start fails closed; argument absent; byte-equality per member, else `BUILD_OUTPUT_SEAL_NOT_FROZEN` | NO (`O_EXCL` matches no implementation file — verified) |
| 6 | capability | verifier measurement from `S9`, no caller-supplied subject (`P6`) | run the verifier against a deliberately mismatched bundle; require no bundle/inventory subject argument | `SIGNED_BYTES_NOT_VERIFIER_DERIVED` | NO |
| 7 | capability | exact `S8` retention and B1 (`P7`, `P8`) | pinned-input run; re-measure B1 from the retained `S13` bytes alone with `codesign` unavailable | `sha256(S8)` equals the constant on the retained bytes, else `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`; `parsed` equality holds | NO |
| 8 | capability | baseline application record (`P9`) | inspect `S11` on a pinned-input run | B1 row present, else `BASELINE_ANCHOR_NOT_APPLIED` | NO |
| 9 | capability | entitlement key closure (`P10`) | fixtures with one permitted-set-violating key and each of the four prohibited network keys | `ENTITLEMENT_ALLOWLIST_VIOLATION` in every case | NO |
| 10 | capability | signing-identity derived-value check (`P11`) | fixture with a substituted pre-build declared value; fixture with a post-build value wrongly in `S4` | `SIGNING_IDENTITY_DRIFT` | NO |
| 11 | capability | canonical projection, elision-digest computation and privacy scan (`P12`, `P13`) | reconstruct the projection manifest; require −2 and CMS digests to equal declared elision digests; require −4/−6 all-zero; run the closed personal-value scan | every superblob member accounted; digest equality else `SEAL_PROJECTION_ELISION_INVALID`; zero forbidden classes else `SEAL_PROJECTION_PRIVACY_VIOLATION` | NO |
| 12 | capability | reproducibility byte equality and non-vacuity (`P14`, `P15`) | re-render from `S1`; perturb one effective and one non-effective field | byte-equality with `S2` else `RENDER_NOT_BYTE_REPRODUCIBLE`; specified divergence pattern else `REPRODUCIBILITY_PROOF_VACUOUS` | NO |
| 13 | capability | result finalization order and manifest record (`P16`, `P17`) | create result artifacts out of order; omit the design-record consumption record | `RESULT_MANIFEST_NOT_FINAL`; `AUTHORITY_CONSUMPTION_NOT_RECORDED` | NO |
| 14 | capability | anchor byte equality, immutability and digest recording (`P18a`, `P18b`, `P18c`) | compare every anchored path with `git cat-file -p S7:<path>`; omit one digest from `S11` | agreement else `FROZEN_EVIDENCE_MUTATED_BY_BUILD` / `PREBUILD_ANCHOR_NOT_FROZEN`; omission ⇒ `ANCHOR_DIGEST_NOT_RECORDED` | NO |
| 15 | capability | reference resolution including commit-object identities (`P19`) | fixture package with one reference of each of the four classes, one dangling and one untagged | each tagged class resolves; dangling/untagged ⇒ `EVIDENCE_REFERENCE_UNRESOLVED` | PARTIAL — git mechanics exist; arm-(c)/(d) resolvers absent |
| 16 | capability | package retention and additivity (`P20`, `P21`) | per-hop diffs `S7..S9`, `S9..S13`, `S7..S13`; §9.5 mode assignment over the staged package; mode A under arm (a)/(b)/(c), otherwise mode B's three conditions | empty diffs else `EVIDENCE_PACKAGE_NOT_ADDITIVE`; every value outside `MEASUREMENT_ONLY_DIGEST_KEYS` resolves as retained object and exactly the two enumerated elided-member digests resolve as retained measurement records, the two kinds reported **separately**, else `EVIDENCE_NOT_RETAINED` | PARTIAL — git mechanics exist, no generator |
| 17 | capability | envelope-reference acceptance (`P24`) | `S3`'s `execution_mode` and `target_safety_validation_ref` present and accepted by the governing envelope checks | acceptance else `ENVELOPE_REFERENCE_NOT_ACCEPTED` | NO |
| 18 | capability | raw-discovery prohibition over tracked artifacts (`P25`) | scan every tracked artifact of a fixture generation, including the run ledger, for raw-discovery bytes, digests, fingerprints and personal fields | zero occurrences else `RAW_DISCOVERY_RETAINED` | NO (`grep` finds no implementation — verified) |
| 19 | aggregate | Tier-1 gate conjunction over rows 1–18 (`P22`) | evaluate the conjunction of rows 1–18; re-evaluate after result artifacts are created and before `N7` | every prerequisite row exists and verifies else `GENERATION_B_TIER1_GATE_UNMET` | NO (capabilities absent at this base, `MEASURED`) |
| 20 | closure | gate-coverage closure (`P23`) | enumerate the `MACHINE_REQUIRES_TIER1` rows of `TABLE-PREDICATES` other than `P23`; require each named by ≥1 other row | zero unguarded predicates else `GATE_COVERAGE_INCOMPLETE` | NO |
| 21 | re-verification | `S9` later-re-measurement checks (§8.7) | from `B`'s tree alone: recompute member digests, CodeDirectory identity, code slots, special slots −1/−3/−5/−7 against retained blobs; read back the all-zero unbound-slot state of −4/−6 from the retained `CodeDirectory`; re-measure the retained exact `S8` bytes and their digest | every re-derivable member matches with no `codesign` re-execution | NO |

Coverage mechanically verified: the 21 rows name all 29 `MACHINE_REQUIRES_TIER1` predicates, zero unguarded. `P22`'s domain excludes rows 19–21; `P23`'s domain excludes `P23` itself — the model is non-recursive.

---

## 6. `TABLE-VERIFICATION-CHECKS` (§15) — 21 rows

| # | Check | Method | Expected | Class |
|---|---|---|---|---|
| V-1 | node count self-consistency | mechanically count the `S`-rows of §3.1 vs §3.3 echo | equal | `DOCUMENT_CHECK` |
| V-2 | stage, sub-stage and conditional-node counts | count `N`-rows of §4.1 and §4.2 and the §3.2 conditional nodes vs §3.3 | all equal | `DOCUMENT_CHECK` |
| V-3 | rank-group count | count distinct ranks in §4.3 vs §3.3; require every §4.4 rank value to appear in §4.3 | equal; zero undeclared ranks | `DOCUMENT_CHECK` |
| V-4 | edge-table rank validation | per §4.4 row: `CONSUMER_RANK > CONSUMED_RANK`, `CONSUMER != CONSUMED`, no repeated ordered pair, both rank cells in the §4.3 rank set; row count vs §3.3 edge echo | row count equal; zero violations | `DOCUMENT_CHECK` |
| V-5 | no self edge, no future edge, no duplicate ordered pair | scan §4.4 for `CONSUMER == CONSUMED`, `CONSUMER_RANK ≤ CONSUMED_RANK`, repeated ordered pairs | zero | `DOCUMENT_CHECK` |
| V-6 | non-edge completeness and declaration | enumerate every unordered pair sharing a rank in §4.3; require exactly one appearance in §4.5; row count vs §3.3 non-edge echo | set equality; count equal | `DOCUMENT_CHECK` |
| V-7 | predicate-to-code and code-to-predicate closure | every §5.2 row names exactly one §13.1 code; every §13.1 row named by exactly one §5.2 predicate | zero gaps; zero orphans; no many-to-one mapping | `DOCUMENT_CHECK` |
| V-8 | predicate count self-consistency | count `P`-rows of §5.2 vs §3.3 echo | equal | `DOCUMENT_CHECK` |
| V-9 | code vocabulary uniqueness | one `TABLE-CODES` row = exactly one code token; no duplicate token; each row's `Evaluated at`, `Reachable because`, `Resulting branch` cells non-empty; the instrument makes no claim about digit-containing names | zero duplicates; zero empty cells | `DOCUMENT_CHECK` |
| V-10 | Tier-1 gate coverage and tier honesty | every `MACHINE_REQUIRES_TIER1` §5.2 predicate named by ≥1 §14.2 row; every §5.2 class in the four §5.1 labels; no §5.2 row is `MACHINE_AVAILABLE_NOW`; none described as enforced | zero unguarded; zero label violations; zero enforcement claims | `DOCUMENT_CHECK` |
| V-11 | failure-code count self-consistency | count §13.1 code-rows by row, not token shape, vs §3.3 echo | equal | `DOCUMENT_CHECK` |
| V-12 | reachability and consumer closure | every §13.1 row has a non-empty `Reachable because` cell; every field declared in the schema tables of §7.2, §7.3, §7.4, §9.7 and §12.4 names a predicate or stage obligation present in the document; every §3.1 node names ≥1 consumer | zero empty cells; zero unbound fields; zero nodes without a named consumer | `DOCUMENT_CHECK` |
| V-13 | verification-check count self-consistency | count `V`-rows of §15 vs §3.3 echo | equal | `DOCUMENT_CHECK` |
| V-14 | Tier-1 gate row count self-consistency | count §14.2 rows vs §3.3 echo | equal | `DOCUMENT_CHECK` |
| V-15 | table count self-consistency | count the load-bearing machine-readable tables named in §17 | equal to §3.3 echo | `DOCUMENT_CHECK` |
| V-16 | `S7`/`S9`/`S13` topology and self-identity | `parent(S9)=S7`, `parent(S13)=S9`, the three diff ranges empty, and no path inside `B`'s tree carries `B`'s commit SHA or tree SHA (those appear only in `S10`) | empty for all three ranges; zero self-reference in `B` | `MACHINE_REQUIRES_TIER1` |
| V-17 | commit-object reference resolution model | §9.4 declares all four reference classes and arm (c), and no rule resolves a commit SHA as a file path | present | `DOCUMENT_CHECK` |
| V-18 | verifier-derived security truth is not producer-selectable — security-branch selectors and retention-mode selectors | inspect every declared field of §7.2, §7.3, §7.4, §12 and every declared schema (incl. the §8.2 `identity.json` enumeration), reading name/type/value-source/consumer; test Class A (branch selectors: no field named/typed `od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`, `scope`, `STANDING`; no branch selector or supersession machinery in `TABLE-EDGES`, `TABLE-PREDICATES`, §6 or `TABLE-CODES`) and Class B (retention-mode selectors: zero declared artifact fields whose declared purpose selects/proposes/declares/overrides/exempts a `P20` mode/class, whether or not any listed token is in the name; additionally fails on promoting `MEASUREMENT_ONLY_DIGEST_KEYS` into an artifact/producer/policy-supplied field and on consuming the §10.1 runtime policy `retention rule` as a `P20` mode). Scan-only stems `retention_mode`, `retention_class`, `retention_exemption`, `measurement_only_mode`, `evidence_retention_class` are necessary-but-not-sufficient | zero bound occurrences for Class A; zero declared Class B fields via the schema-semantics test; instrument is field-scoped, not text-scoped | `DOCUMENT_CHECK` |
| V-19 | authority echo and runtime-policy separation | §7 declares authority values verifier-derived and `S3` echo-only; §10.1 declares the future runtime policy decision a separate artifact; the spec cites the design record by decision-record id | both present and cited | `DOCUMENT_CHECK` |
| V-20 | placeholder scan | deterministic scanner whose pattern list is data, not narrative; marker tokens supplied as separate command-line pattern arguments; plus a heading containing no body text; domain excludes the whole of this row's own cells; a heading counts as empty only when followed by no paragraph before the next heading at the same or shallower level | zero hits outside this row's own cells | `DOCUMENT_CHECK` |
| V-21 | authority immutability | `git hash-object` the four §1 immutable authorities and compare with the §1 blobs; require the §7.2 authority path to resolve | four blobs match; path resolves | `MACHINE_AVAILABLE_NOW` |

Count-bearing rows bound to re-count their own named table: `V-1`, `V-2`, `V-3`, `V-4`, `V-6`, `V-8`, `V-11`, `V-13`, `V-14`, `V-15`. Class tally: 19 `DOCUMENT_CHECK`, 1 `MACHINE_REQUIRES_TIER1` (`V-16`), 1 `MACHINE_AVAILABLE_NOW` (`V-21`).

---

## 7. `TABLE-EDGES` (§4.4) and `TABLE-NONEDGES` (§4.5)

### 7.1 `TABLE-EDGES` — 28 rows, the sole graph of record

| # | CONSUMER | CONSUMED | EDGE_TYPE | CR | CD |
|---|---|---|---|---|---|
| 1 | `S2` | `S1` | `RENDERS_FROM` | 2 | 1 |
| 2 | `S7` | `S0` | `PARENT_OF` | 3 | 0 |
| 3 | `S7` | `S1` | `CONTAINS_BYTES` | 3 | 1 |
| 4 | `S7` | `S2` | `CONTAINS_BYTES` | 3 | 2 |
| 5 | `S7` | `S3` | `CONTAINS_BYTES` | 3 | 1 |
| 6 | `S7` | `S4` | `CONTAINS_BYTES` | 3 | 1 |
| 7 | `S9` | `S7` | `PARENT_OF` | 4 | 3 |
| 8 | `S9` | `S2` | `RECORDS_IDENTITY` | 4 | 2 |
| 9 | `S8` | `S9` | `DERIVES_FROM` | 5 | 4 |
| 10 | `S8` | `S2` | `RECORDS_IDENTITY` | 5 | 2 |
| 11 | `S11` | `S1` | `RECORDS_DIGEST` | 6 | 1 |
| 12 | `S11` | `S2` | `RECORDS_DIGEST` | 6 | 2 |
| 13 | `S11` | `S3` | `RECORDS_DIGEST` | 6 | 1 |
| 14 | `S11` | `S4` | `RECORDS_DIGEST` | 6 | 1 |
| 15 | `S11` | `S7` | `NAMES_COMMIT` | 6 | 3 |
| 16 | `S11` | `S8` | `RECORDS_DIGEST` | 6 | 5 |
| 17 | `S11` | `S9` | `NAMES_COMMIT` | 6 | 4 |
| 18 | `S12` | `S1` | `RENDERS_FROM` | 7 | 1 |
| 19 | `S12` | `S2` | `RECORDS_DIGEST` | 7 | 2 |
| 20 | `S12` | `S8` | `RECORDS_DIGEST` | 7 | 5 |
| 21 | `S12` | `S11` | `RECORDS_DIGEST` | 7 | 6 |
| 22 | `S10` | `S0` | `NAMES_COMMIT` | 8 | 0 |
| 23 | `S10` | `S7` | `NAMES_COMMIT` | 8 | 3 |
| 24 | `S10` | `S9` | `NAMES_COMMIT` | 8 | 4 |
| 25 | `S10` | `S8` | `RECORDS_DIGEST` | 8 | 5 |
| 26 | `S10` | `S11` | `RECORDS_DIGEST` | 8 | 6 |
| 27 | `S10` | `S12` | `RECORDS_DIGEST` | 8 | 7 |
| 28 | `S13` | `S7` | `CONTAINS_BYTES` | 9 | 3 |

`S13`'s `PARENT_OF`/`CONTAINS_BYTES` relations to `S9` and `CONTAINS_BYTES` to `S8`, `S11`, `S12`, `S10` are §9.6 package-membership relations and are **deliberately not** rows of this table. Mechanically verified: 28 rows, zero `CONSUMER_RANK ≤ CONSUMED_RANK`, zero self-edges, zero repeated ordered pairs, every rank cell a member of the §4.3 rank set. Acyclicity holds because every edge strictly decreases rank over a strict total order.

### 7.2 `TABLE-NONEDGES` — 3 rows (complete)

| # | `X` | `Y` | RANK | INDEPENDENCE_BASIS |
|---|---|---|---|---|
| 1 | `S1` | `S3` | 1 | `S1` is the captured render input; `S3` carries producer-authored `argv`, the declared output root and provenance token, `execution_mode`, and echoed verifier-derived authority tuple; it embeds neither `S1`'s bytes nor its digest. Agreement of declared with effective root is a predicate, not a dependency |
| 2 | `S1` | `S4` | 1 | `S4` is tool/source identity and declared signing-identity values; `S1` is render inputs; disjoint field sets |
| 3 | `S3` | `S4` | 1 | run configuration vs tool/source and signing identity; disjoint field sets |

`S0` is alone at rank 0; ranks 2–9 hold exactly one node each — the equal-rank pair set is `{(S1,S3),(S1,S4),(S3,S4)}`, so the 3-row declaration is complete and `V-6`'s set-equality check is satisfiable.

---

## 8. Named normative requirements (task item 8)

| ID | Requirement (one sentence) | Section | Constant(s) |
|---|---|---|---|
| M-01 | **B1**: `B1` is the byte-exact equality of `sha256(S8_VERIFIER_EXTRACTION_BYTES)` with the normative constant, evaluated on the verifier-derived extraction and unconditional — no field, echo, artifact or environment can parameterize, disable or weaken it | §10.2, §2.2 DR-2/DR-9, `P7` | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` |
| M-02 | **S8 exact-byte retention**: the exact `S8_VERIFIER_EXTRACTION_BYTES` read at `N5` are retained byte-exact in `S13`'s tree and are not a member of commit `B`, so B1 re-measurement is a `sha256` over the retained bytes rather than a re-derivation | §8.4, `P8` | — |
| M-03 | **Exact `S8` capture definition**: `S8_VERIFIER_EXTRACTION_BYTES` is defined byte-operationally as the operational `codesign -d --entitlements :-` capture, independently of how the capture was redirected (the producer's own capture merges stderr), namely the whitespace-stripped `<?xml`…`</plist>` slice plus one trailing newline | §8.4 | slice 767 bytes + 1 newline = 768 bytes; sha256 = the M-01 constant |
| M-04 | **Parsed equality**: `parsed(S8_VERIFIER_EXTRACTION_BYTES) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`, where `EMBEDDED_ENTITLEMENT_PAYLOAD` is the 803-byte payload `blob[8:]` of the 811-byte sealed `Entitlements` blob, bound transitively through the blob to special slot −5 (the bare sentence "the payload is bound by special slot −5" is imprecise and must not be used) | §8.4, `P8`, §11 | blob 811 B = 8-byte header + 803-byte payload; standalone rendered file sha256 prefix `3a2c93d0…` |
| M-05 | **NON_LOAD_BEARING payload→`S8` transformation**: the deterministic exact transformation (normalise the DTD URL `http://www.apple.com/DTDs/PropertyList-1.0.dtd` to `https://…`, collapse every `>\s+<` run to `><`, strip trailing whitespace, append one newline, 768 bytes whose sha256 is the B1 constant) is `MATCHED` on one fixture and classified `NON_LOAD_BEARING` — not required by `N8`, not required for B1 re-measurement, not a Generation-B gate, and no algorithm is frozen | §8.4, §11 | 768 bytes; 1 fixture only |
| M-06 | **`SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY`**: the precise term is `sha256(CodeDirectory)` together with `codeLimit`, the page size and the code-slot and special-slot digest sets as sealed — stable against CMS signing-time variation when all CodeDirectory inputs remain identical, never "re-sign invariant", and it is post-build so it must not appear in `S4` | §8.5, §8.6, §12.4 | fixture `7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc`; `codeLimit = 259392`; page size `2^14 = 16384` |
| M-07 | **`P12`**: every superblob member is retained byte-exact or elided-with-digest, every elided member's recorded digest equals its slot or declared derived binding, and in the supported seal schema the two unbound special slots −4 and −6 are additionally required to be all-zero entries carrying no object binding — a non-zero −4 or −6 is outside the supported projection contract and fails closed | §5.2 `P12`, §8.3, §8.7 | `nSpecialSlots = 7`; failure `SEAL_PROJECTION_ELISION_INVALID` |
| M-08 | **`P17`**: `S10` and `S11` record the design record's `decision_record_id`, the digest of its bytes as resolved at `N1`, and this generation's **own** provenance acknowledgement that its authority tuple was derived from that record at `N1`; every generation records (i) the id, (ii) the resolved blob digest and (iii) its own acknowledgement **independently for itself**, with no first-consuming-generation semantics, no keyed one-shot consumption, no digest of any other generation's `S10` and no requirement to resolve it; `P17` is a record-honesty predicate and never a branch selector | §5.2 `P17`, §10.4, §2.2 | `decision_record_id = GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`; authority path `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`; failure `AUTHORITY_CONSUMPTION_NOT_RECORDED` |
| M-09 | **`P20`**: every recorded evidence value — every digest and every commit, tree or blob identity — recorded in this generation's own artifacts (`S8`, `S9`, `S11`, `S12`, `S10`) is assigned by the **verifier** to exactly one applicable retention mode: **Mode A `RETAINED_OBJECT`** (attempted first; resolves through arm (a), (b) or (c) of §9.4; `COMMIT_OBJECT_REFERENCE` values resolve under arm (c) by construction; the ephemeral scratch directory, build-products directory and sealed destination are never an acceptable home) or **Mode B `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`** (the closed exception, requiring **all three** of closed membership in `MEASUREMENT_ONLY_DIGEST_KEYS`, lawful `P12` elision, and proven-absent pre-image); no artifact field, label, flag or narrative selects, proposes or exempts a mode; an all-zero unbound special-slot entry is recorded slot **state**, not a recorded evidence value, and is outside this predicate's domain with no third mode created | §9.5, §5.2 `P20`, §8.2 | `MEASUREMENT_ONLY_DIGEST_KEYS = {requirements_blob_sha256, cms_signature_blob_sha256}` — exactly two members, the sole authority for its own membership, and not a field of any artifact; failure `EVIDENCE_NOT_RETAINED` |
| M-10 | **`P22`**: the aggregate whose result is `all prerequisite rows pass`, namely that every **capability** row 1–18 of `TABLE-TIER1-GATE` exists and verifies, and it is named by row 19 of that table | §5.2 `P22`, §14.2 | rows 1–18; failure `GENERATION_B_TIER1_GATE_UNMET` |
| M-11 | **`P23`**: every `MACHINE_REQUIRES_TIER1` predicate of `TABLE-PREDICATES` **other than `P23` itself** is named by at least one `TABLE-TIER1-GATE` row, with the coverage obligation discharged by row 20, the single closure row, so the coverage predicate is never its own coverage obligation | §5.2 `P23`, §14.2 | row 20; failure `GATE_COVERAGE_INCOMPLETE` |
| M-12 | **V-18's two classes**: **Class A — security-branch selectors** requires zero bound occurrences of the field names/types `od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`, `scope`, `STANDING` and no branch selector or supersession machinery in `TABLE-EDGES`, `TABLE-PREDICATES`, §6 or `TABLE-CODES`; **Class B — retention-mode selectors** requires zero declared artifact fields whose declared purpose is to select, propose, declare, override or exempt a `P20` retention mode/class for any recorded value, whether or not the name contains a listed token, and additionally fails closed on promoting `MEASUREMENT_ONLY_DIGEST_KEYS` into an artifact-carried, producer-supplied or policy-supplied field and on consuming the §10.1 runtime policy `retention rule` as a `P20` mode | §15 `V-18`, §9.5, §12.4 | scan-only stems `retention_mode`, `retention_class`, `retention_exemption`, `measurement_only_mode`, `evidence_retention_class` (necessary but not sufficient); instrument is field-scoped, not text-scoped |
| M-13 | **Seven special-slot dispositions**: in the supported seal schema every one of the seven special-slot entries has an explicit disposition — −1 `BOUND_RETAINED_OBJECT` (`Contents/Info.plist`, Mode A), −2 `BOUND_ELIDED_MEASUREMENT` (`Requirements` blob, Mode B), −3 `BOUND_RETAINED_OBJECT` (`Contents/_CodeSignature/CodeResources`, Mode A), **−4 `UNBOUND_SPECIAL_SLOT` MUST be all-zero, binding no referenced object and outside Mode A, Mode B and `P20`'s domain**, −5 `BOUND_RETAINED_OBJECT` (`Entitlements` blob, Mode A), **−6 `UNBOUND_SPECIAL_SLOT` MUST be all-zero with the same disposition as −4**, −7 `BOUND_RETAINED_OBJECT` (`DER-Entitlements` blob, Mode A) — and the enumeration is exhaustive over the seven positions | §8.3, §8.2, §9.5 | −1, −3, −5, −7 slot digests equal `sha256` of the named pre-image; −2 slot digest **is** `requirements_blob_sha256`; `MEASURED` −4 = `ALL_ZERO`, −6 = `ALL_ZERO` |
| M-14 | **Supported-seal-schema scoping of the −4/−6 rule**: the normative all-zero requirement for −4 and −6 is scoped to this supported seal schema (`nSpecialSlots = 7`) with no universal Apple-platform meaning claimed, and a non-zero −4 or −6 puts the seal outside the supported projection contract and fails closed under the existing predicate `P12` and code `SEAL_PROJECTION_ELISION_INVALID` with no new predicate id and no new failure code introduced | §8.3, §8.7, §5.2 `P12`, §13.1 | `nSpecialSlots = 7` |
| M-15 | **`S7`→`S9`→`S13` topology and parent rules**: `S7` is one commit whose parent is `S0`'s commit adding exactly the normative verifier constant `{S1,S2,S3,S4}` (not "the paths the commit happens to add"; no manifest inside that set; no member hashes itself), `parent(S9) = S7`, `parent(S13) = S9`, all three `git diff --diff-filter=MDRT --name-only` ranges are empty, every `S7`/`S9` path is byte-identical in `S13`'s tree, `S7`'s SHA is recorded forward only into `S10` and the tracked ledger, and `S13`'s own commit SHA is recorded forward only in the tracked run ledger | §9.1, §9.6, §4.4 (row 7, `PARENT_OF`), `V-16` | `{S1,S2,S3,S4}`; ranges `S7..S9`, `S9..S13`, `S7..S13`; failure `EVIDENCE_PACKAGE_NOT_ADDITIVE` / `PREBUILD_ANCHOR_NOT_FROZEN` |
| M-16 | **Package additivity**: `git diff --diff-filter=MDRT --name-only` is empty for `S7`..`S9`, `S9`..`S13` **and** `S7`..`S13`, every `S7`/`S9` path is byte-identical in `S13`'s tree (so a modification in `S9` restored in `S13` is still caught), package membership is declared not implied (`S8`, `S11`, `S12`, `S10` committed into `S13`'s tree as new paths, with `S10` created last among them), and no modification, deletion, rename or type-change of a pre-build or sealed path is allowed at either hop | §9.6, `P21`, `I-3`, `I-4`, §11 | three diff ranges; failure `EVIDENCE_PACKAGE_NOT_ADDITIVE` |
| M-17 | **Four reference classes and four resolution arms**: every reference declares its class tag and an untagged reference fails; the classes are `PATH_REFERENCE` (`git cat-file -e <commit>:<path>`, then blob comparison), `FILE_BLOB_REFERENCE` (`git hash-object` compared to the recorded blob id), `COMMIT_OBJECT_REFERENCE` (`git cat-file -e <sha>^{commit}`, or `^{tree}` for a tree identity, plus reachability from a durable ref — a commit or tree SHA is never resolved by `git ls-files`), and `AUTHORITY_DESIGN_RECORD_REFERENCE` (the full §7.2 tuple); `P19` resolves every declared reference to exactly one of four arms — (a) a path present in `S13`'s tree, (b) a tracked repository path that already existed at `S7` with `git hash-object` compared to the tree's blob id rather than a path string, (c) a commit-object identity and the tree-object identity of such a commit resolved from the object database and reachable from a durable ref, (d) the authority design-record reference by the full tuple — and no reference may resolve to an untracked path, to scratch, or to an unresolvable authority value | §9.4, `P19`, §7.2 | tuple `(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, decision_record_id)`; failure `EVIDENCE_REFERENCE_UNRESOLVED` |
| M-18 | **Privacy rule of §12.4 and §12.5/§12.6**: the rule is minimization, not fictional byte erasure — the team identifier is structurally embedded in the retained `CodeDirectory` blob (the 10-character value at `teamOffset`, byte-equal to the value `codesign` reports), the `CodeDirectory` **is** the identity pre-image so it cannot be elided, and what is prohibited is every standalone, declared, textual or convenience team-identifier field while any team-identifier byte structurally contained in the retained `CodeDirectory` is disclosed as an unavoidable structural residual; the claim that the retained projection "carries no team identifier" is false and must never be written; the eight enumerated classes are (1) no separate human-readable or personal signing-identity record, (2) no certificate common name, (3) no email address, (4) no personal name, (5) no designated-requirement expression, (6) no redundant standalone team-identifier field, (7) the team identifier is not duplicated into `identity.json`, (8) `P13`'s scan domain is the declared and textual projection members plus the elided members' recorded names, **not** the opaque `CodeDirectory` byte blob; §12.5 states that raw discovery bytes, the `Requirements` blob, the CMS blob and its certificate chain, and the human-readable signing identity are not retained, of which only two have a retained digest form — the two `MEASUREMENT_ONLY_DIGEST_KEYS` members; §12.6 states the minimization guarantee's scope exactly once (the Generation-B evidence package and seal `S13`/`S9`, this specification and the C² rev-6 contract it defers to, the design-ruling record of §2.2 and the formal state surface, and the operational run artifacts authored by this turn and by later turns including the tracked run ledger), records historical appearances as `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` (disclosed, scoped out, not repaired by history rewriting), and imposes the forward rule that new/modified tracked documents use `<repo-root>` and `<user-home>` placeholders with a mechanical local-user-path scan before commit recorded in the remediation run ledger | §12.4, §12.5, §12.6, `P13`, `P25`, §8.7 | `teamOffset` value length 10 characters; `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`; `<repo-root>`, `<user-home>` |
| M-19 | **Entitlement allowlist constants**: two closed constants are declared whose authority is C² rev-6 and the renderer it declares `MUST NOT CHANGE` (`scripts/stage-b-render-entitlements.py`), not the measured bundle — `PERMITTED_ENTITLEMENT_KEYS` = {`com.apple.security.app-sandbox`, `com.apple.security.temporary-exception.files.absolute-path.read-only`, `com.apple.security.temporary-exception.files.absolute-path.read-write`} and `PROHIBITED_ENTITLEMENT_KEYS` = {`com.apple.security.network.client`, `com.apple.security.network.server`, `com.apple.security.temporary-exception.network.client`, `com.apple.security.temporary-exception.network.server`} (must be absent or false) — `P10` is unconditional and evaluated on every generation, neither `P10` nor B1 substitutes for the other, and the permit set must **never** be defined from `S2`, `S8` or the measured bundle | §9.7, `P10`, §2.2 | 3 permitted keys; 4 prohibited keys; failure `ENTITLEMENT_ALLOWLIST_VIOLATION` |
| M-20 | **§10.5's never-to-be-written list**: until §14.2 lands and verifies, any description of Generation B must say "not V1-protected, not allowlist-protected", producer-authored truth must never substitute for verifier-derived truth, and these eight sentences are false about this design and must never be written — "the exact signed bundle is retained", "no team identifier is retained anywhere", "the superblob ends exactly at EOF", "the retained index carries each blob's length", "because they are separate, they are sound", "the signature protects the bundle", "B1 may be parameterized by a generation-scoped ruling", and "the `I-12` or `V-12` instruments prove the no-producer-selected-retention rule" | §10.5, §8.2, §8.3, §10.2, §9.5 | 8 forbidden sentences |
| M-21 | **§16.2's two closure domains**: this specification defines exactly two closure domains, both explicitly enumerated with a declared normalization key and neither a union over historical review comments — `PRIOR_MATERIAL_SET` = exactly the `P-MB-1`…`P-MB-18` groups enumerated in `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md` (exactly 18; normalization key the literal `P-MB-<n>` identifier) and `CURRENT_REMEDIATION_SET` = exactly the `MB-1`…`MB-13` material blockers enumerated in `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md` (exactly 13; normalization key the literal `MB-<n>` identifier) — with every member of both domains carrying exactly one disposition row in the remediation run ledger and no disposition row naming an identifier outside the two domains | §16.2, §16.1, §1.1 E | 18 + 13; two closeout paths + one ledger |

### 8.1 Structural requirements

| ID | Requirement | Section |
|---|---|---|
| X-1 | This revision declares **no conditional node**: every `TABLE-NODES` row is always present; `S7`'s Git tree **is** the anchor manifest so no separate manifest artifact is defined | §3.2, §3.3 |
| X-2 | Rank assignment: 10 distinct ranks, `0`: `S0`; `1`: `S1`,`S3`,`S4`; `2`: `S2`; `3`: `S7`; `4`: `S9`; `5`: `S8`; `6`: `S11`; `7`: `S12`; `8`: `S10`; `9`: `S13` — complete, contiguous, retained as verified | §4.3 |
| X-3 | Count-echo discipline: every §3.3 declared count is a non-normative echo of a named authority (a table in this document for every row except the §3.2 conditional-node set and the §4.3 rank set), re-derived by the count-bearing check named in its own `Checked by` cell, and the §17 table directory is the authority for the load-bearing-table echo | §3.3, §17 |
| X-4 | Four declared `TABLE-TIER1-GATE` row kinds partition all 21 rows: capability 1–18 (each naming ≥1 predicate and forming `P22`'s domain), aggregate 19 (naming `P22`), closure 20 (naming `P23`), re-verification 21 (naming no predicate id, outside `P22`'s domain) | §14.2 |
| X-5 | Exactly four tier classes are admissible and no other tier label is: `MACHINE_AVAILABLE_NOW` (no members among §5.2 predicates), `MACHINE_REQUIRES_TIER1` (must never be described as enforced), `DOCUMENT_CHECK`, `NOT_OBSERVED` (an availability/status condition, not an evidence class) | §5.1, §5.2 |

---

## 9. Expected owners and dependencies (task item 9)

`OWNER` = EXPECTED_IMPLEMENTATION_OWNER, `TEST` = EXPECTED_TEST_OWNER, `DEPS` = DEPENDENCIES (requirement ids needed first). Every path is a proposal from current repository structure; the plan decides. `NOT_OBSERVED` is used only where no current-structure owner is identifiable.

### 9.1 Nodes

| ID | Require-ment | OWNER | TEST | DEPS |
|---|---|---|---|---|
| N-S0 | `S0` historical head by reference | `EX:scripts/verify-stage-b-sandbox.py` (object re-read) | `unit/test_evidence_dag_nodes.py` | X-2 |
| N-S1 | `S1` closed render-input snapshot | `EX:scripts/stage-b-discover-host.py` + `EX:src/canonical_json.py` (NEW assembler `NEW:feasibility/evidence_dag_nodes.py`) | `unit/test_evidence_dag_render_input_snapshot.py` | X-3, P-P3a, P-P3b |
| N-S2 | `S2` rendered entitlements | `EX:scripts/stage-b-render-entitlements.py` | `unit/test_stage_b_entitlements.py` (existing) | N-S1, E-01 |
| N-S3 | `S3` run config + echo set | `NEW:feasibility/evidence_dag_authority.py` | `unit/test_evidence_dag_run_config.py` | M-08, P-P1, X-2 |
| N-S4 | `S4` pre-build source identity | `EX:feasibility/macos_stage_b_source_identity.py` | `unit/test_macos_stage_b_v3_source_identity.py` (existing) | ST-N1, P-P11 |
| N-S7 | `S7` pre-build anchor commit `A` | `NEW:feasibility/evidence_dag_anchor.py` | `unit/test_evidence_dag_anchor.py` | M-15, M-16, E-02…E-06 |
| N-S9 | `S9` seal commit `B` | `NEW:feasibility/evidence_dag_seal_projection.py` | `unit/test_evidence_dag_seal_projection.py` | M-06, M-07, E-07, E-08, ST-N4b |
| N-S8 | `S8` verifier extraction bytes | `NEW:feasibility/evidence_dag_s8_retention.py` | `unit/test_evidence_dag_s8_retention.py` | M-01…M-05, E-09, E-10 |
| N-S11 | `S11` verification record | `NEW:feasibility/evidence_dag_results.py` | `unit/test_evidence_dag_results.py` | M-08, E-11…E-17 |
| N-S12 | `S12` reproducibility attestation | `NEW:feasibility/evidence_dag_results.py` | `unit/test_evidence_dag_reproducibility.py` | E-18…E-21 |
| N-S10 | `S10` result manifest (last, self-excluding) | `NEW:feasibility/evidence_dag_results.py` | `unit/test_evidence_dag_result_order.py` | E-22…E-27, P-P5b, P-P16 |
| N-S13 | `S13` evidence package commit `E` | `NEW:feasibility/evidence_dag_package.py` | `unit/test_evidence_dag_package.py` | M-15, M-16, E-28 |

### 9.2 Stages and sub-stages

| ID | Require-ment | OWNER | TEST | DEPS |
|---|---|---|---|---|
| ST-N0 | record `S0` by reference | `EX:scripts/verify-stage-b-sandbox.py` | `unit/test_evidence_dag_stages.py` | N-S0 |
| ST-N1 | freeze `S4`; verify authority tuple; record echo-coherence | `NEW:feasibility/evidence_dag_authority.py` | `unit/test_evidence_dag_authority_echo.py` | M-08, P-P1, P-P17 |
| ST-N2 | capture `S1`; render `S2` from `S1`; write `S3` | `EX:scripts/stage-b-render-entitlements.py` | `unit/test_evidence_dag_render_boundary.py` | N-S1, N-S2, N-S3, P-P2, P-P3a, P-P3b, P-P24 |
| ST-N3 | freeze `S7`; re-read anchored paths | `NEW:feasibility/evidence_dag_anchor.py` | `unit/test_evidence_dag_anchor.py` | N-S7, P-P18a |
| ST-N4 | build/sign then seal (`N4a ≺ N4b`) | `EX:scripts/stage-b-build-app.sh` + `EX:scripts/stage-b-signed-controller.py` + `NEW:feasibility/evidence_dag_seal_projection.py` | `unit/test_evidence_dag_seal_projection.py` | SS-N4a, SS-N4b, P-P4, P-P5a, P-P11, P-P12, P-P13 |
| ST-N5 | verifier measurement over `B`'s tree | `EX:scripts/verify-stage-b-sandbox.py` + `NEW:feasibility/evidence_dag_s8_retention.py` | `unit/test_evidence_dag_verifier_measurement.py` | N-S8, P-P6…P-P8, P-P10, P-P18b, P-P19 |
| ST-N6 | result artifacts (`N6a ≺ N6b ≺ N6c`) | `NEW:feasibility/evidence_dag_results.py` | `unit/test_evidence_dag_result_order.py` | SS-N6a…SS-N6c, P-P9, P-P14…P-P17 |
| ST-N7 | commit `S13` package | `NEW:feasibility/evidence_dag_package.py` | `unit/test_evidence_dag_package.py` | N-S13, P-P8, P-P19…P-P21 |
| ST-N8 | Generation-B execution gate precondition | `NEW:feasibility/evidence_dag_tier1_gate.py` | `unit/test_evidence_dag_tier1_gate.py` | M-10, M-11, G-01…G-21 |
| SS-N4a | build/sign into `O_EXCL` sealed destination | `EX:scripts/stage-b-build-app.sh` | `unit/test_stage_b_build_script.py` (existing) | P-P3b, P-P4 |
| SS-N4b | seal act completes before any post-seal act | `NEW:feasibility/evidence_dag_seal_projection.py` | `unit/test_evidence_dag_seal_projection.py` | P-P5a, P-P12, P-P13 |
| SS-N6a | `S11` permitted-record set | `NEW:feasibility/evidence_dag_results.py` | `unit/test_evidence_dag_result_order.py` | N-S11, P-P9, P-P16, P-P17, P-P18c |
| SS-N6b | `S12` permitted-record set | `NEW:feasibility/evidence_dag_results.py` | `unit/test_evidence_dag_reproducibility.py` | N-S12, P-P14, P-P15 |
| SS-N6c | `S10` permitted/excluded-record set | `NEW:feasibility/evidence_dag_results.py` | `unit/test_evidence_dag_result_order.py` | N-S10, P-P5b, P-P16, P-P17 |

### 9.3 Edges and non-edges

All 28 edges and 3 non-edges share the same owner pair: OWNER `NEW:feasibility/evidence_dag_edges.py`, TEST `unit/test_evidence_dag_edges.py`. Their only DEPENDENCIES are X-2 (rank assignment) and, for the consumer/producer pairs, the endpoint node obligations named in §9.1.

| IDs | DEPS |
|---|---|
| E-01 | X-2, N-S1, N-S2 |
| E-02 | X-2, N-S0, N-S7 |
| E-03, E-04, E-05, E-06 | X-2, N-S1/N-S2/N-S3/N-S4, N-S7 |
| E-07 | X-2, N-S7, N-S9 |
| E-08 | X-2, N-S2, N-S9 |
| E-09 | X-2, N-S8, N-S9 |
| E-10 | X-2, N-S2, N-S8 |
| E-11, E-12, E-13, E-14, E-16 | X-2, N-S11, M-08 |
| E-15, E-17 | X-2, N-S11, N-S7/N-S9 |
| E-18, E-19, E-20, E-21 | X-2, N-S12 |
| E-22, E-23, E-24, E-25, E-26, E-27 | X-2, N-S10, X-4 |
| E-28 | X-2, M-16, N-S13 |
| NE-1, NE-2, NE-3 | X-1, X-2 |

### 9.4 Predicates and codes

| IDs | OWNER | TEST | DEPS |
|---|---|---|---|
| P-P1, P-P2, P-P17 | `NEW:feasibility/evidence_dag_authority.py` | `unit/test_evidence_dag_authority_echo.py` | M-08, N-S3, ST-N1 |
| P-P3a, P-P3b, P-P24 | `NEW:feasibility/evidence_dag_envelope.py` | `unit/test_evidence_dag_capture_boundary.py` | N-S1, X-5, M-19 |
| P-P4 | `EX:scripts/stage-b-signed-controller.py` | `unit/test_stage_b_signed_controller_sign_binding.py` | ST-N4, N-S2 |
| P-P5a, P-P11, P-P12, P-P13 | `NEW:feasibility/evidence_dag_seal_projection.py` | `unit/test_evidence_dag_seal_projection.py` | M-06, M-07, M-13, M-14, M-18, N-S9 |
| P-P5b | `NEW:feasibility/evidence_dag_results.py` | `unit/test_evidence_dag_result_order.py` | N-S10, SS-N6c |
| P-P6 | `EX:scripts/verify-stage-b-sandbox.py` | `unit/test_evidence_dag_verifier_measurement.py` | ST-N5, N-S9 |
| P-P7, P-P8 | `NEW:feasibility/evidence_dag_s8_retention.py` | `unit/test_evidence_dag_s8_retention.py` | M-01…M-05, N-S8 |
| P-P9 | `NEW:feasibility/evidence_dag_results.py` | `unit/test_evidence_dag_results.py` | M-01, ST-N6, N-S11 |
| P-P10 | `NEW:feasibility/evidence_dag_entitlements.py` (constants re-exported from `EX:feasibility/macos_stage_b_verdict.py:80,88`) | `unit/test_evidence_dag_entitlement_allowlist.py` | M-19, N-S8 |
| P-P14, P-P15 | `NEW:feasibility/evidence_dag_results.py` | `unit/test_evidence_dag_reproducibility.py` | N-S1, N-S2, N-S12 |
| P-P16 | `NEW:feasibility/evidence_dag_results.py` | `unit/test_evidence_dag_result_order.py` | SS-N6a…SS-N6c, N-S10 |
| P-P18a, P-P18b, P-P18c | `NEW:feasibility/evidence_dag_anchor.py` | `unit/test_evidence_dag_anchor.py` | M-15, N-S7, N-S11 |
| P-P19 | `NEW:feasibility/evidence_dag_references.py` | `unit/test_evidence_dag_reference_resolution.py` | M-17 |
| P-P20 | `NEW:feasibility/evidence_dag_retention_modes.py` | `unit/test_evidence_dag_retention_modes.py` | M-09, P-P12, P-P19 |
| P-P21 | `NEW:feasibility/evidence_dag_package.py` | `unit/test_evidence_dag_package_additivity.py` | M-16, N-S13 |
| P-P22, P-P23 | `NEW:feasibility/evidence_dag_tier1_gate.py` | `unit/test_evidence_dag_tier1_gate.py` | M-10, M-11, G-01…G-21 |
| P-P25 | `NEW:feasibility/evidence_dag_privacy.py` (scan harness `EX:scripts/verify-workspace.sh`) | `unit/test_evidence_dag_raw_discovery_prohibition.py` | M-18, X-4 |
| C-AUTHORITY_ECHO_MISMATCH … C-ENVELOPE_REFERENCE_NOT_ACCEPTED (all 29 `TABLE-CODES` rows) | `NEW:feasibility/evidence_dag_codes.py` | `unit/test_evidence_dag_failure_codes.py` | the owning predicate row per `V-7`; `C-AUTHORITY_CONSUMPTION_NOT_RECORDED` additionally M-08; `C-SEAL_PROJECTION_ELISION_INVALID` additionally M-13, M-14; `C-EVIDENCE_NOT_RETAINED` additionally M-09 |

### 9.5 Gate rows and verification checks

| IDs | OWNER | TEST | DEPS |
|---|---|---|---|
| G-01, G-19, G-20 | `NEW:feasibility/evidence_dag_tier1_gate.py` | `unit/test_evidence_dag_tier1_gate.py` | M-10, M-11, P-P1, P-P22, P-P23 |
| G-02 | `EX:scripts/stage-b-build-app.sh` + `NEW:feasibility/evidence_dag_nodes.py` | `unit/test_stage_b_build_script.py` | P-P3a, P-P3b, N-S1 |
| G-03 | `NEW:feasibility/evidence_dag_authority.py` | `unit/test_evidence_dag_generation_identity.py` | P-P2 |
| G-04 | `EX:scripts/stage-b-signed-controller.py` | `unit/test_stage_b_signed_controller_sign_binding.py` | P-P4 |
| G-05 | `NEW:feasibility/evidence_dag_seal_projection.py` | `unit/test_evidence_dag_seal_projection.py` | P-P5a, P-P5b, M-15 |
| G-06 | `EX:scripts/verify-stage-b-sandbox.py` | `unit/test_evidence_dag_verifier_measurement.py` | P-P6 |
| G-07, G-08 | `NEW:feasibility/evidence_dag_s8_retention.py` | `unit/test_evidence_dag_s8_retention.py` | M-01…M-04, P-P7…P-P9 |
| G-09 | `NEW:feasibility/evidence_dag_entitlements.py` | `unit/test_evidence_dag_entitlement_allowlist.py` | M-19, P-P10 |
| G-10 | `NEW:feasibility/evidence_dag_seal_projection.py` | `unit/test_evidence_dag_seal_projection.py` | M-06, P-P11 |
| G-11 | `NEW:feasibility/evidence_dag_seal_projection.py` + `NEW:feasibility/evidence_dag_privacy.py` | `unit/test_evidence_dag_seal_privacy.py` | M-07, M-13, M-14, M-18, P-P12, P-P13 |
| G-12 | `NEW:feasibility/evidence_dag_results.py` | `unit/test_evidence_dag_reproducibility.py` | P-P14, P-P15 |
| G-13 | `NEW:feasibility/evidence_dag_results.py` | `unit/test_evidence_dag_result_order.py` | M-08, P-P16, P-P17 |
| G-14 | `NEW:feasibility/evidence_dag_anchor.py` | `unit/test_evidence_dag_anchor.py` | M-15, P-P18a…P-P18c |
| G-15 | `NEW:feasibility/evidence_dag_references.py` | `unit/test_evidence_dag_reference_resolution.py` | M-17, P-P19 |
| G-16 | `NEW:feasibility/evidence_dag_retention_modes.py` + `NEW:feasibility/evidence_dag_package.py` | `unit/test_evidence_dag_retention_modes.py` | M-09, M-16, P-P20, P-P21 |
| G-17 | `NEW:feasibility/evidence_dag_envelope.py` + `EX:feasibility/macos_stage_b_target_safety.py` | `unit/test_macos_stage_b_v2_target_safety.py` (existing) | P-P24 |
| G-18 | `NEW:feasibility/evidence_dag_privacy.py` | `unit/test_evidence_dag_raw_discovery_prohibition.py` | M-18, P-P25 |
| G-21 | `NEW:feasibility/evidence_dag_seal_projection.py` | `unit/test_evidence_dag_seal_reverification.py` | M-07, M-13, M-14 |
| R-V1, R-V2, R-V3, R-V8, R-V11, R-V13, R-V14, R-V15 | `NEW:feasibility/evidence_dag_counts.py` | `unit/test_evidence_dag_counts.py` | X-3, X-4, X-5 |
| R-V4, R-V5 | `NEW:feasibility/evidence_dag_edges.py` | `unit/test_evidence_dag_edges.py` | X-2 |
| R-V6 | `NEW:feasibility/evidence_dag_edges.py` | `unit/test_evidence_dag_nonedges.py` | X-1, X-2 |
| R-V7, R-V9 | `NEW:feasibility/evidence_dag_codes.py` | `unit/test_evidence_dag_failure_codes.py` | all `P-P*` |
| R-V10 | `NEW:feasibility/evidence_dag_tier1_gate.py` | `unit/test_evidence_dag_tier1_gate.py` | M-10, M-11, G-01…G-21 |
| R-V12 | `NEW:feasibility/evidence_dag_predicates.py` + `NEW:feasibility/evidence_dag_nodes.py` | `unit/test_evidence_dag_closure.py` | all N-* and P-P* |
| R-V16 | `NEW:feasibility/evidence_dag_package.py` | `unit/test_evidence_dag_package_topology.py` | M-15, M-16 |
| R-V17 | `NEW:feasibility/evidence_dag_references.py` | `unit/test_evidence_dag_reference_resolution.py` | M-17 |
| R-V18 | `NEW:feasibility/evidence_dag_predicates.py` | `unit/test_evidence_dag_selector_prohibition.py` | M-12 |
| R-V19 | `NEW:feasibility/evidence_dag_authority.py` | `unit/test_evidence_dag_authority_echo.py` | M-08, P-P1, P-P17 |
| R-V20 | `EX:scripts/verify-workspace.sh` (NEW checker `NEW:feasibility/evidence_dag_document_scan.py`) | `unit/test_evidence_dag_document_scan.py` | V-20's marker token list (see W5) |
| R-V21 | `EX:scripts/verify-gate0.py` | `unit/test_evidence_dag_authority_immutability.py` | X-3 |

### 9.6 Named normative requirements and structural requirements

| ID | OWNER | TEST | DEPS |
|---|---|---|---|
| M-01, M-02, M-03, M-04, M-05 | `NEW:feasibility/evidence_dag_s8_retention.py` | `unit/test_evidence_dag_b1_baseline.py` | N-S8, N-S13, ST-N5, ST-N7 |
| M-06 | `NEW:feasibility/evidence_dag_seal_projection.py` | `unit/test_evidence_dag_seal_projection.py` | ST-N4b, P-P5a, P-P11 |
| M-07 | `NEW:feasibility/evidence_dag_seal_projection.py` | `unit/test_evidence_dag_seal_projection.py` | M-13, M-14, P-P12 |
| M-08 | `NEW:feasibility/evidence_dag_authority.py` | `unit/test_evidence_dag_design_record_consumption.py` | N-S3, N-S10, N-S11, ST-N1 |
| M-09 | `NEW:feasibility/evidence_dag_retention_modes.py` | `unit/test_evidence_dag_retention_modes.py` | M-07, P-P12, P-P19, P-P20 |
| M-10, M-11 | `NEW:feasibility/evidence_dag_tier1_gate.py` | `unit/test_evidence_dag_tier1_gate.py` | G-01…G-21, P-P22, P-P23 |
| M-12 | `NEW:feasibility/evidence_dag_predicates.py` | `unit/test_evidence_dag_selector_prohibition.py` | X-5, §7.2/§7.3/§7.4/§12 field declarations |
| M-13, M-14 | `NEW:feasibility/evidence_dag_seal_projection.py` | `unit/test_evidence_dag_special_slots.py` | M-06, M-07, P-P12 |
| M-15, M-16 | `NEW:feasibility/evidence_dag_package.py` | `unit/test_evidence_dag_package_additivity.py` | N-S7, N-S9, N-S13, P-P21 |
| M-17 | `NEW:feasibility/evidence_dag_references.py` | `unit/test_evidence_dag_reference_resolution.py` | P-P19 |
| M-18 | `NEW:feasibility/evidence_dag_privacy.py` | `unit/test_evidence_dag_privacy_projection.py` | P-P13, P-P25, M-07 |
| M-19 | `NEW:feasibility/evidence_dag_entitlements.py` (constants re-exported from `EX:feasibility/macos_stage_b_verdict.py:80,88`) | `unit/test_evidence_dag_entitlement_allowlist.py` | P-P10 |
| M-20 | narrative surface owned by the run's plan/closeout artifacts (`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-implementation-plan/ledger.md`); mechanically checkable by `NEW:feasibility/evidence_dag_document_scan.py` | `unit/test_evidence_dag_document_scan.py` | X-4, M-10, M-11 |
| M-21 | `NEW:feasibility/evidence_dag_closure_domains.py` (subject: the main-agent-owned `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-implementation-plan/ledger.md`) | `unit/test_evidence_dag_closure_domains.py` | §16.2 closeout paths |
| X-1, X-2, X-3, X-4, X-5 | `NEW:feasibility/evidence_dag_counts.py` | `unit/test_evidence_dag_counts.py` | §3.2, §4.3, §3.3, §17, §14.2, §5.1 |

**REQUIREMENTS_WITHOUT_EXPECTED_OWNER = NONE** — all 183 inventory ids resolve to a proposed implementation owner and a `tests/gate0/unit/` test owner. `NOT_OBSERVED` was not needed for any owner cell.

---

## 10. Mechanically-derived counts vs §3.3 declared echoes

Method: subject dump `/tmp/r7-spec.md` from `git show 9c9d1f7e:<path>`; per-section line ranges; pipe-row enumeration with separator-row and header-row detection; independent re-derivation of predicate→code, edge-rank, non-edge-pair and gate-coverage relations.

| Quantity | Mechanically derived | §3.3 declared echo | Match | Check named by §3.3 |
|---|---|---|---|---|
| Nodes | **12** | 12 | MATCH | `V-1` |
| Conditional nodes | **0** | 0 | MATCH | `V-2` |
| Stages (`N0`…`N8`) | **9** | 9 | MATCH | `V-2` |
| Sub-stages | **5** (`N4a`, `N4b`, `N6a`, `N6b`, `N6c`) | 5 | MATCH | `V-2` |
| Rank groups | **10** (`0`…`9`) | 10 | MATCH | `V-3` |
| Dependency edges | **28** | 28 | MATCH | `V-4` |
| Declared non-edges | **3** | 3 | MATCH | `V-6` |
| Predicates | **29** | 29 | MATCH | `V-8` |
| Distinct failure codes | **29** | 29 | MATCH | `V-11` |
| Verification checks | **21** (`V-1`…`V-21`) | 21 | MATCH | `V-13` |
| Tier-1 gate rows | **21** | 21 | MATCH | `V-14` |
| Load-bearing machine-readable tables | **8** (directory rows) | 8 | MATCH | `V-15` |
| §16.2 closure domains | **2** (18 + 13 members) | declared "exactly two" / exactly 18 / exactly 13 | MATCH | not a `TABLE-VERIFICATION-CHECKS` row (by design, §16) |

Supplementary re-derivations (all MATCH): ranks used in `TABLE-EDGES` ⊆ §4.3 rank set, zero undeclared ranks (`V-3`); every `CONSUMER_RANK > CONSUMED_RANK`, no self-edge, no duplicate ordered pair (`V-4`, `V-5`); equal-rank pair set = the 3 declared non-edges, cardinalities agree (`V-6`); predicate↔code bijection with zero gaps, zero orphans, no many-to-one (`V-7`); all 29 predicates `MACHINE_REQUIRES_TIER1`, zero `MACHINE_AVAILABLE_NOW`, all named by ≥1 gate row (`V-10`); all 21 gate rows partition into 18+1+1+1 kinds (X-4); all 12 nodes name ≥1 consumer (`V-12`); code arithmetic 33 − 11 + 7 = 29 consistent with the declared sets.

`TABLE-CODES` "Evaluated at" stages span `N1`, `N2`, `N3`, `N4`, `N4a`, `N4b`, `N5`, `N6a`, `N6b`, `N6c`, `N7`, `N8` — `N0` is named by no code (its row's fails-closed cell is `—`), consistent with `N0` writing nothing.

---

## 11. Spec-widening needs and internal tensions (reported, not resolved)

### 11.1 Requirements that cannot be implemented without widening the spec

| ID | Requirement | Section | What is missing |
|---|---|---|---|
| W1 | `P2` generation identity | §5.2 `P2`, §7.2 | `generation_identity = H(base_controller_commit ‖ applicable_spec_blob ‖ applicable_plan_blob ‖ generation_ordinal)` names no hash function `H` and no concatenation/encoding rule (separator, byte encoding, term order), so two honest implementers can produce different identities for the same inputs. |
| W2 | `P2` `generation_ordinal` domain | §5.2 `P2`, §7.2 | "one plus the number of distinct generation identities already recorded in committed result manifests reachable from the current evaluation point" does not fix the traversal root or the ref set, so the ordinal is not mechanically computable as written. |
| W3 | §8.3 projection path convention | §8.3 | "a declared, deterministic file name per member" is asserted but the file names (and the generation-scoped directory name) are declared nowhere, so the flat projection cannot be built or re-read consistently. |
| W4 | `P13`/`P25` forbidden personal-data field class | §12.4, `P13`, `P25`, §15 `V-20` | the prohibited classes are enumerated in prose but never as a closed machine vocabulary, and §12.4 itself records `MEASURED` that the repository's implemented secret scan matches credential patterns only with no email or personal-name pattern; implementing the personal-value clause requires a declared closed pattern set. |
| W5 | `V-20` marker tokens | §15 `V-20` | the unfilled-work marker tokens are deliberately withheld from the document ("data, not narrative") and must be supplied as a separate pattern argument list; the token set is `NOT_OBSERVED` in the spec. |
| W6 | §8.2 `identity.json` schema | §8.2, §8.3 row 8 | the field **set** is the §8.2 prose enumeration and "no field cardinality is asserted anywhere"; the concrete field names, types and canonical encoding of the manifest are not declared, so the manifest cannot be constructed or schema-validated from the spec alone. The 265,101-byte total is explicitly `NOT_OBSERVED` (computed for a 759-byte manifest; "no such manifest instance exists"). |
| W7 | §12.2 `S1` canonical serialization | §12.2 | "canonical representation: UTF-8, no BOM, keys sorted lexicographically, no insignificant whitespace, one trailing newline" does not name the serialization format; `src/gate0/canonical_json.py` is consistent with it but the binding is not stated. |
| W8 | `P20` Mode B condition 3 domain | §9.5, §14.2 row 16 | "no tracked repository path hashes to the recorded digest" does not bound the tracked-path universe (which commit/ref/tree), so the proven-absent-pre-image check has no closed domain. |
| W9 | §8.3 superblob structural generality | §8.3 | the retained structural index (`12 + 5×8 = 52`), the five blob headers and the `nSpecialSlots = 7` dispositions are `MEASURED` for one fixture instance; the projection contract for any other blob count or special-slot count is not declared (only "the supported seal schema" is named). |

### 11.2 Internal tensions (reported, not resolved)

| ID | Tension | Evidence |
|---|---|---|
| T1 | `TABLE-STAGES`' "Fails closed on" column is **not exhaustive** over `TABLE-CODES`' "Evaluated at" mapping. Codes assigned by §13.1 to a stage but absent from that stage's `TABLE-STAGES` cell: `AUTHORITY_ECHO_MISMATCH`, `ENVELOPE_REFERENCE_NOT_ACCEPTED`, `RENDER_INPUT_NOT_FROZEN`, `SEAL_PROJECTION_ELISION_INVALID`, `SEAL_PROJECTION_PRIVACY_VIOLATION`, `SIGNING_ENTITLEMENTS_NOT_FROZEN`, `SIGNING_IDENTITY_DRIFT` (all at `N5`); `BASELINE_ANCHOR_NOT_APPLIED`, `SEAL_IDENTITY_HOME_INCOMPLETE` (at `N6a`/`N6c`); `RAW_DISCOVERY_RETAINED`, `S8_NOT_RETAINED_EXACTLY` (`N7`); `GATE_COVERAGE_INCOMPLETE` (`N8`); `AUTHORITY_CONSUMPTION_NOT_RECORDED`, `RAW_DISCOVERY_RETAINED` (`N1`); `ENVELOPE_REFERENCE_NOT_ACCEPTED` (`N2`). | §13.2 explicitly refuses a "single-stage invariant" and makes no completeness claim by literal search, so the omission is arguably intended; the two tables are nonetheless readable as inconsistent for any consumer that treats the stage cell as the stage's closed fail-closed set. |
| T2 | `TABLE-STAGES` in the §17 directory is one row covering **two** physical tables (§4.1 and §4.2), so the directory row count (8) is one less than the number of physical table instances (9), while §3.3 declares "Load-bearing machine-readable tables: 8". | §3.3 + §17 rows; `V-15` counts directory rows. Internally consistent, but a count-granularity ambiguity for any consumer equating "table" with "section table". |
| T3 | `TABLE-CODES`' heading claims "one semantic condition per row", yet three rows state **disjunctive** conditions: `PREBUILD_ANCHOR_NOT_FROZEN` ("was not created as specified, **or** an anchored digest read from it disagrees"), `SEAL_PROJECTION_ELISION_INVALID` (three disjuncts), `EVIDENCE_NOT_RETAINED` (four disjuncts). | §13.1 heading vs §13.1 rows. |
| T4 | `V-12`'s declared subject surface is "the schema tables of §7.2, §7.3, §7.4, §9.7 and §12.4", but only §7.2 and §12.4 contain Markdown tables; §9.7 is a fenced constant block and §7.3/§7.4 are prose lists. | §15 `V-12`. The check is still executable against declared fields, but its subject is mislabelled as "tables". |
| T5 | `§3.3`'s `Rank groups` row's authority is a prose statement in §4.3 (no table exists there), so its `Checked by` (`V-3`) is a `DOCUMENT_CHECK` over prose rather than over a table bound by identity, unlike every other table-backed count row. | §3.3 discloses this exception; §15 states every row whose subject is a table is bound to that table by identity — the rank row is the one exception that is not a table. |
| T6 | Gate row 7 names both `P7` and `P8` but its expected-result cell names only `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`; `S8_NOT_RETAINED_EXACTLY` is not named in any `TABLE-TIER1-GATE` cell, although `P8` is. | §14.2 row 7 vs §5.2 `P8`. `P23` measures predicate-to-row coverage only, so this is not a coverage failure — but no gate row's *expected result* text exercises `P8`'s code. |
| T7 | `§14.2`'s preamble asserts "All 29 predicates of `TABLE-PREDICATES` are named by some row of this table" in prose, while §3.3's discipline says a value derivable from a normative table must not be restated in prose unless a named mechanical check re-derives it. | §14.2 closing paragraph vs §3.3; the named re-derivation exists (`V-10`, `P23`), so the restatement is arguably compliant. |
| T8 | §3.1's `S9` row and §8.6 make the seal commit SHA "recorded forward in `S10`", and §8.2 says it is also recorded "in the tracked run ledger"; §9.6 says `S13`'s own commit SHA is recorded forward only in the tracked run ledger. The tracked run ledger is thus a second lawful forward home for `S9`/`S7` identity while `TABLE-EDGES` records only `S10`. | §8.2, §8.6, §9.1, §9.6, §4.4. The specification states the ledger relation in prose and deliberately excludes it from `TABLE-EDGES`; a consumer that reads `TABLE-EDGES` as the complete identity-record graph would miss it. |
| T9 | §8.3's "Total including `identity.json`" row (265,101) is declared `NOT_OBSERVED` while being arithmetically derived (264,342 + 759); the same row also declares the zlib-level-6 compressed figure `NOT_OBSERVED`. | §8.3. Consistent with §1.1 D and §5.1's `NOT_OBSERVED` definition (an availability condition), but the row mixes a `MEASURED`-class total (members 1–7) with a computed total in one table. |

No tension was resolved and no requirement was rewritten.

---

## Envelope

```
PB_VERDICT = TRACED
COUNTS = nodes=12/edges=28/non-edges=3/predicates=29/codes=29/V=21/gate=21/tables=8
LOAD_BEARING_REQUIREMENTS = 183
REQUIREMENTS_WITHOUT_EXPECTED_OWNER = NONE
SPEC_WIDENING_NEEDED = W1 P2 hash function/encoding undeclared; W2 P2 generation_ordinal traversal domain undefined; W3 §8.3 projection member file names undeclared; W4 P13/P25 closed personal-value pattern set undeclared (and MEASURED absent from the repo scan); W5 V-20 marker token list withheld; W6 §8.2 identity.json field names/types/encoding undeclared; W7 §12.2 S1 serialization format unnamed; W8 P20 Mode B condition-3 tracked-path universe unbounded; W9 §8.3 superblob structural contract declared only for the measured fixture instance
EFFECTIVE_MODEL = deepseek-flash / reasoningEffort=high (provider deepseek-official), observed at <user-home>/.dsh/storages/session_projcache/sessions/829e9274-b2c3-4575-8873-db4e56195ecd.json -> record.rows.modelSelection.val.lastUsed
```

**LOAD_BEARING_REQUIREMENTS arithmetic:** 12 nodes + 9 stages + 5 sub-stages + 28 edges + 3 non-edges + 29 predicates + 29 codes + 21 gate rows + 21 V-rows = 157; + 21 named normative requirements (`M-01`…`M-21`) = 178; + 5 structural requirements (`X-1`…`X-5`) = **183**. Every id appears exactly once in §9.

**PB_VERDICT rationale.** `TRACED`: all twelve closure surfaces in §3.3 were independently re-derived from the subject blob and matched; the predicate↔code bijection, edge rank discipline, non-edge completeness and gate coverage were each mechanically confirmed; every one of the 183 load-bearing requirements has a proposed implementation owner and a `tests/gate0/unit/` test owner; nine widening needs and nine internal tensions are recorded without being resolved. `EFFECTIVE_MODEL` was observed, not asserted.
