# Run Ledger — `run-20260920-gate0-recovery-evidence-dag-spec-remediation`

**Main-agent-owned record.** Run identity, frozen base, subject verification, design-ruling provenance,
lane registry, handoff verification, dispositions, the `P-MB-1`…`P-MB-18` and `MB-1`…`MB-13` closure
tables, deterministic static-check evidence, the frozen candidate identity, the certifier registry and
results, parent independent verification, and end-of-turn synchronization. Lane detail lives in
`lanes/` and is referenced, never reproduced.

**Task:** one bounded local-specification remediation of the Gate-0 Recovery Evidence-DAG design against
the thirteen accepted material blockers `MB-1`…`MB-13`, plus formalization of the owner-delegated
design-scope rulings in a durable repository decision record, plus one independent final review.
**Main agent:** Gate-0 coordinator, DeepSeek Harness, `deepseek-official` / `deepseek-flash` / reasoning
`high` (verified from `~/.dsh/settings.yaml` → `agent-default-model`).
**Deliverable:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` —
**REVISION 3**.
**Disposition:** recorded in §11 and in the turn closeout.

**No implementation, no plan, no probe, no network, no Gate promotion was performed. No remediation was
performed after the certification wave.**

---

## 1. Start-of-turn synchronization (frozen base)

| Item | Observed |
|---|---|
| repository root | the Gate-0 controller worktree `video-intelligence-pipeline-gate0` (absolute local path deliberately not transcribed; see §7 `MB-13`) |
| branch | `controller/gate0/portfolio-v1` |
| local `HEAD` | `d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1` |
| `origin/controller/gate0/portfolio-v1` | `d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1` |
| local `main` / `origin/main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` / same |
| `git fetch --prune origin` | exit 0 |
| **start disposition** | `SYNCED` — `FROZEN_BASE_SHA = d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1` |
| pre-existing untracked state (preserved, never added, never deleted) | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` |
| pre-existing tracked dirty state | none |

No child was spawned before this base SHA was recorded.

---

## 2. Subject verification — the remediated-against revision

| Item | Required | Observed | Verdict |
|---|---|---|---|
| path | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | same | MATCH |
| revision-2 blob | `1c0bc3e95ceee06935f35fae407ea01389ca9550` | `git rev-parse d6a3b10:<path>` → `1c0bc3e9…` | MATCH |
| revision-2 sha256 | `37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43` | `shasum -a 256` → `37ad082b…a0eef43` | MATCH |
| revision-2 lines | `1099` | `wc -l` → `1099` | MATCH |
| authority blobs (`CANONICAL_CONTRACTS.md`, C² rev-6, rev-9 plan, historical recovery design) | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`, `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f`, `1454b4649872905ef49d12191ddfaf6e96d0481d` | all four exactly | MATCH |

All four remediation lanes independently re-derived the same three revision-2 values before analysis and
reported **no `SUBJECT_MOVED`**.

---

## 3. Design-ruling provenance — the durable home, and its honest limit

### 3.1 The record

| Item | Value |
|---|---|
| `DESIGN_RULING_PATH` | `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` |
| `DESIGN_RULING_ID` | `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` |
| `DESIGN_RULING_BLOB` | `8259d48aac1bac40878a5288fc70e95f353431ac` (also in §12) |
| `DESIGN_RULING_INTRODUCING_COMMIT` | the freeze commit, recorded forward only in the turn closeout |
| authority path | this is the §7.2 authority path of the governed specification; at the frozen base the directory did not exist, and this turn creates it |
| self-reference | **NONE** — the record carries no commit SHA, tree SHA, blob id or digest of itself |
| claim class | `DURABLY_RECORDED_DESIGN_DECISION` + `REPOSITORY_RESOLVABLE`. **`CRYPTOGRAPHIC_OWNER_ATTESTATION` is not claimed.** |

### 3.2 Recorded design decisions

`DR-1` `OD-1 = (a)` B1 retained and mandatory · `DR-2` `OD-4` B1 binds the exact verifier-derived
entitlement extraction · `DR-3` `OD-6` Tier-1 enforcement before Generation B may execute · `DR-4`
`OD-8 = YES, design scope` · `DR-5` `OD-9 = YES`, only the governed privacy-reduced `S9` projection ·
`DR-6` `OPEN-B2 = GENERATION_SCOPED_ONLY`, no `STANDING` authorization · `DR-7` `OD-C1` minimal governed
tracked projection only · `DR-8` Generation A sealed as historical failure · `DR-9` the current
specification supports `OD-1(a)` only.

### 3.3 Provenance honesty — first-time decision vs republication

The record declares a per-item provenance class (§4.1 of the record): `DR-1`…`DR-5` were recorded as
**undecided** on the recovery-design surface and are **first-time design decisions here**, scoped to the
evidence-DAG line; `DR-6` and `DR-7` were previously recorded as **proposals** and are **decided here as
design decisions**; `DR-8` is a **republication** of an existing sealed terminal record; `DR-9` is a
**first-time decision**. The token `OD-1` is homonymous across the recovery-design and evidence-DAG
surfaces; the record resolves the homonymy explicitly and refuses to merge the two readings.

### 3.4 The earlier home, demoted

Revision 2 recorded the same decisions only in the previous run ledger's prose §2, which the
specification's own §9.1 lists among **rejected** ruling homes. **That home is now a pointer, not the
home.** The durable home is the record of §3.1. The false supporting measurement of that prose home
(`grep -rn GENERATION_SCOPED_ONLY .` returns 0 hits) is **deleted**, not replaced by another literal grep
(§7 `MB-7`).

### 3.5 What the design record does not authorize

live probe · real execution · Gate promotion · provider/network activity · protected media · `OD-7`
live-run behavior · any future `OD-1(b)` execution · runtime policy decisions. The future Generation-B
runtime policy decision remains a **separate pre-execution artifact** under `CANONICAL_CONTRACTS.md` §5.

---

## 4. Lane registry

### 4.1 Root-cause analysis wave — four `REVIEW_ONLY` lanes

One frozen base SHA for the whole wave; all four dispatched **before** the parent edited the spec, each in
its own isolated git worktree. Effective model/reasoning verified by the parent from each lane's own DSH
session descriptor: all four `deepseek-official` / `deepseek-flash` / `high`.

| Lane | Scope | Branch | Base | Head | Memo | Verdict | Disposition |
|---|---|---|---|---|---|---|---|
| `RA` | authority / ruling / state + `MB-3`, `MB-4`, `MB-12` | `…/RA` | `d6a3b10` | `8f8cb704dbe4816e0d23317fdfa10ec14f9a561b` | `lanes/RA-authority-ruling-state.md` | `RA_COMPLETE` | `INTEGRATED` |
| `RB` | `S9` identity / `S8` / graph + `MB-5`, `MB-6` | `…/RB` | `d6a3b10` | `5797c205c4a4676c1aca5b7524c6dfa3af1ac8a9` | `lanes/RB-s9-identity-s8-graph.md` | `RB_COMPLETE` | `INTEGRATED` |
| `RC` | privacy / measured facts + `MB-1`, `MB-7`, `MB-8`, `MB-9`, `MB-10`, `MB-13` | `…/RC` | `d6a3b10` | `181d1143076b8165faa96239b911c768c3902f55` | `lanes/RC-privacy-measured-facts.md` | `RC_COMPLETE` | `INTEGRATED` |
| `RD` | verification / completeness / record honesty + `MB-2`, `MB-11` and the non-blocking list | `…/RD` | `d6a3b10` | `18917cf44dd79e0f61da3ea81c805128a5b03bb4` | `lanes/RD-verification-completeness-record-honesty.md` | `RD_COMPLETE` | `INTEGRATED` |

**Preflight compliance.** Every lane recorded its preflight tuple. Three lanes (`RA`, `RB`, `RD`)
**abbreviated the two absolute local-path fields** to `<repo-root>` / `<repo-root>-lanes/<lane>` and
disclosed the reconciliation in the memo, because the spawn contract's own hard prohibition forbids
transcribing a local username prefix into any file. That is a **contract conflict, recorded here**: the
preflight rule and the privacy rule cannot both be satisfied verbatim. The parent **accepts** the
abbreviated form, requires all non-path preflight fields to be verbatim, and records the conflict rather
than treating either lane as `PREFLIGHT_BLOCKED`. `RC` additionally self-caught a first-draft violation of
this same class with its own declared pre-commit scan and corrected it before committing — recorded as
**positive evidence that the scan instrument works**.

All four lanes wrote exactly one file each, ran no git write other than `git add`/`git commit` of that
file on their own branch, pushed nothing, and used no nested delegation. Per `AGENTS.md` rules 27 and 42
they are recorded as **closed / completed-inactive**; their lane branches are preserved locally.

### 4.2 State reconciliation lane — one `CANDIDATE_WRITE` lane

| Lane | Scope | Writable set | Verdict | Disposition |
|---|---|---|---|---|
| `S-STATE` | independent `COORDINATOR_STATE.md` reconciliation | `docs/gates/gate0/COORDINATOR_STATE.md` + its own memo | recorded in §10 | recorded in §10 |

---

## 5. Lane-finding dispositions

`INTEGRATED` means the finding was adjudicated and its minimum correction landed in the remediation; a
finding whose reviewer proposal would have altered A′ is recorded as `REJECTED` with the reason.

| Finding (as re-derived by the lane) | Source | Disposition | Where it landed |
|---|---|---|---|
| `generation_applicability` unconsumed; `I-12` false; `V-14` name-existence-only | `RA` | `INTEGRATED` | The field and the whole branch layer are **removed** (§2.2 of the spec); `I-12` is restated as a real consumer obligation and `V-12` checks consumer closure |
| `S3.execution_mode` and `target_safety_validation_ref` unread | `RA` | `INTEGRATED` | New predicate `P24` + code `ENVELOPE_REFERENCE_NOT_ACCEPTED` give both a named consumer; `S3`'s node row names them |
| Producer-election channel survives via `S3`-authored spec/plan blobs; `P6` inputs unbound; `P6` stage contradiction | `RA` | `INTEGRATED` | §7 makes every authority value **verifier-derived** with `S3` echo-only; `P1`/`P2` fail closed on mismatch; the branch layer that made election meaningful is removed |
| `MB-12`: rulings' only home is a rejected home; `OD-C1`/`OPEN-B2` were proposals; other five were undecided | `RA` | `INTEGRATED` | The durable design record is created; §3.3 of this ledger and §4.1 of the record declare per-item provenance; the run-ledger prose home is demoted to a pointer |
| `MB-12` grep claim false at HEAD | `RA`, `RC` | `INTEGRATED` | The literal grep and its 0-hits claim are **deleted**; replaced by a structural three-part proof (schema/domain, predicates, branches) in the spec §12.4 |
| §9.1's "creating the rulings dir is a Tier-1 prerequisite (§13.2)" was a dangling citation | `RA` | `INTEGRATED` | The claim is removed; the path's resolvability is a `DOCUMENT_CHECK`/`MACHINE_AVAILABLE_NOW` obligation (`V-19`, `V-21`), not a Tier-1 gate row |
| `OD-1` token homonymy across two surfaces | `RA` | `INTEGRATED` | Resolved explicitly in the record §4.1 and cited in the spec as `OD-1(a)` |
| `execution_mode` binding to the governing envelope | `RA` | `INTEGRATED` | `P24`, above |
| C² cited by full-file blob vs semantic blob | `RA` | `INTEGRATED` | Spec §1 pins the **full-file** blob `f0d070f6…` and the spec header's separate semantic blob `2869bae5…` is not conflated in the authority table |
| `MB-5`: `B`'s tree SHA and member blob ids assigned to a manifest inside `B` | `RB` | `INTEGRATED` | §8.2 and §8.6: the seal carries only pre-`B` values; `B`'s commit SHA, tree SHA and member blob ids have exactly **one** home, `S10`; `P5b` + code `SEAL_IDENTITY_HOME_INCOMPLETE` |
| `MB-6`: payload→`S8` transform mislabelled while load-bearing at three locations | `RB` | `INTEGRATED` | §8.4: the exact `S8` bytes are the retained/bound object; the transform is `OPTIONAL_EXTRA_EVIDENCE`; `P8`, `N8` row 20 and the byte-discipline table are consistent |
| `MB-6` precision: slot −5 pre-image is the 811-byte **blob**, not the 803-byte payload | `RB` | `INTEGRATED` | §8.4 states the transitive binding and forbids the imprecise sentence |
| `MB-6`: whitespace-collapse alone yields 767 B / `5427f063…`, so even the load-bearing reading lacked a frozen algorithm | `RB` | `INTEGRATED` — supports the adopted option (ii) | §8.4 keeps the algorithm unfrozen and non-load-bearing, as the required end state demands |
| `G-3`: §3.1's identity/digest-home column was not closed against §4.4 | `RB` | `INTEGRATED` | §3.1 gains a **named-consumer** column; `V-12` checks consumer closure |
| Certifier disagreements: `TH-4` falsified; `CR1-24` unsound as written; `SB-3` "no other declared home" partly wrong; `CR1-30` falsified | `RB`, `RD` | `INTEGRATED` | §6 records the adjudications; the spec's `V-9` keeps the **true** digit parenthetical |
| `MB-1`: team-identifier overclaim in §7.6 | `RC` | `INTEGRATED` | §12.4 restates the rule as minimization with precise structural-embedding disclosure; the absolute claim is removed and named as forbidden in §10.5; §12.5 and §12.6 are consistent |
| `MB-7`: 34 occurrences / 31 lines / 9 files at HEAD | `RC` | `INTEGRATED` | literal grep deleted; structural proof added |
| `MB-8`: region ends at EOF, superblob does not; 13,216 zero-pad bytes | `RC` | `INTEGRATED` | §8.3 states the three boundaries distinctly; the padding carries no evidence value |
| `MB-9`: index carries `(type, offset)` only | `RC` | `INTEGRATED` | §8.3 states the derived-length rule explicitly, including that an elided blob's magic is not recoverable |
| `MB-10`: repository-wide file/byte counts stale | `RC` | `INTEGRATED` | every repository-wide statistic and the dangling "recorded in the run ledger" home are **deleted**; measured package/projection byte counts are retained because they describe the evidence format |
| `MB-13`: 3 historical files / 6 occurrences; spec and ledger 0 | `RC` | `INTEGRATED` | §12.6 states the scope, the `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` disclosure, the forward `<repo-root>`/`<user-home>` rule and the pre-commit scan; no history rewritten |
| `MB-2`: `V-8`/`V-9` stale | `RD` (and `RC`, `RB`) | `INTEGRATED` | every declared count is a **derived echo** of its table (§3.3) and each is checked by a count-bearing `V` row that re-counts the table |
| `MB-11`: `V-24` `F_source` doubly defined | `RD` | `INTEGRATED` | `V-24` is **replaced** by two explicitly enumerated closure domains with a declared normalization key (§16.2); lane-local historical ids are out of domain |
| 227-row matrix cited to the wrong file | `RD` | `INTEGRATED` | both citations retargeted to `docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-F-findings-matrix.md`, verified to contain the 227-row total |
| `§16` "five tables" vs six | `RD`, `RC` | `INTEGRATED` | §17 says **six** and enumerates six |
| `V-25` self-hit | `RD` | `INTEGRATED` | reformulated so the method names pattern classes as data and declares its own method cell the only permitted occurrence |
| §3.1 "renderer and signer consume" the signing policy | `RD` | `INTEGRATED` | §12.4 attributes the pre-build declared values to their real consumer and `S4`'s node row is consistent with §12.2's measured renderer inputs |
| `S13` has no named consumer | `RD` | `INTEGRATED` | §3.1 gains the consumer column; `S13`'s consumer is the tracked run ledger and later audits by path; `V-12` checks it |
| "matches no file" claims | `RD` | `INTEGRATED` | §14.3 states the claims against `scripts/`+`src/` implementation surfaces, which is the intended and true form |
| tier "no members" / "enforced" scoping | `RD`, `RB` | `INTEGRATED` | §5.1 scopes the emptiness claim to §5.2's predicate rows; §5.2 states no predicate is described as enforced |
| `P3` admissibility table / `P17` record-element enumeration / supersession element names | `RD`, `RA` | `INTEGRATED` — **obsolete by removal** | the whole `OD-1(b)` branch layer those items describe is removed from this revision |
| `V-14`/`V-19`/`V-20` under-specified domains | `RD` | `INTEGRATED` | `V-12` (field consumers over named tables), `V-19` (echo + runtime-policy separation), `V-20` (declared scan domain excluding its own method cell) all state their domains |
| `V-26` method precision | `RD` | `INTEGRATED` | `V-21` uses `git hash-object`/`git rev-parse` against the frozen ref and checks the authority path resolves |
| `V-15` scope split | `RD` | `INTEGRATED` | topology is `V-16`; the present-document clause and the Tier-1 clause are separated |
| Certifier `CR2-G1`/`CR3-TH-4` claim that no code token contains a digit | `RB`, `RD` | `INTEGRATED` as a **falsified finding** | `V-9` keeps the true parenthetical and explicitly forbids token-shape counting |
| `CR4`'s stale ledger-line locators | `RD` | `INTEGRATED` as a method note | the ledger was amended at closeout; §3.4 records that all this turn's citations were re-derived from current bytes |
| Reviewer proposal: freeze the payload→`S8` algorithm | `RB` (rejected), `RC` (rejected) | `REJECTED` | It contradicts the required end state and would re-freeze an algorithm on one fixture. A′ unaffected either way, but the governing instruction is explicit |
| Reviewer proposal: elide the `CodeDirectory` to make the privacy claim true | `RC` | `REJECTED` | destroys the identity pre-image and the whole A′ binding; would alter A′ |
| Reviewer proposal: replace the literal grep with another literal grep | `RC`, `RA` | `REJECTED` | reproduces the same self-falsifying instrument class |
| Reviewer proposal: rewrite the historical lane memos to remove the path class | `RC` | `REJECTED` | violates the write boundary and the preserve-history rule; closed instead by truthful scope + no recurrence + disclosure |

**Disposition summary: 41 `INTEGRATED`, 4 `REJECTED`, 0 `PARKED`, 0 pending.** Every lane memo was read
by the parent and every referenced commit verified.

---

## 6. Adjudications of certifier disagreements (revision-2 wave)

| Item | Revision-2 certifier position | This turn's adjudication, from re-measurement |
|---|---|---|
| `V-9`'s parenthetical "(one code contains digits)" | `CR2-G1`, `CR3-TH-4`: false | **Falsified.** `GENERATION_B_TIER1_GATE_UNMET` contains a digit; a token-shape scan yields one more code than the row count. `CR1-C8` had it right. The remediated `V-9` keeps the true parenthetical and forbids token-shape counting |
| `B`'s commit-SHA home "lawful" | `CR1-24`, closeout | **Unsound as written.** The commit-SHA half is lawful; the sentence they cite also assigns the tree SHA and member blob ids, which had no realizable home. Resolved by the `S10` relocation |
| "no other declared home" for the seal identity | `CR3-SB-3` | **Partly wrong.** `S10` already was the declared post-build digest home and edge-28 consumer; `MB-5` was a text relocation, not a missing home |
| "every §3.1 identity/digest-home cell maps to a listed §4.4 edge" | `CR1-30` | **Falsified** by the `S9` row, which records no self-consuming edge. The remediated spec closes the gap with a consumer column and `V-12` |
| "the 227-row matrix lives at `…build-output-identity…/LANE-F-local-defect-interaction.md`" | spec §15/§16 and the closeout | **Wrong file.** That file contains no `227` and at most 168 rows. Retargeted to `…recovery-evidence-architecture-reset/lanes/LANE-F-findings-matrix.md` |
| "the revision ledger contains an `F_source` source list" | `CR4`, `MB-11` write-up | **Stale.** The revision ledger contains no `F_source` list; the second definition lives in the revision-run `LANE-E` memo. Moot: `V-24` is replaced by two finite named domains |

---

## 7. Closure domain A — `CURRENT_REMEDIATION_SET` (`MB-1`…`MB-13`)

Domain: exactly the thirteen numbered material blockers of
`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md`. Normalization key: the
literal `MB-<n>` identifier of that closeout. **Every member has exactly one disposition row below.**

| ID | Verified defect (re-derived this turn) | Minimum correction applied | Status |
|---|---|---|---|
| `MB-1` | §7.6 asserted the retained projection carries "no team identifier", contradicting §11.4 and the retained `CodeDirectory` (`MEASURED`: a 10-character value at `teamOffset`) | §12.4 now states the minimization rule, discloses the structural embedding precisely, and names the absolute claim as false and forbidden; §12.5/§12.6 consistent | `CLOSED_BY_REVISION_3` |
| `MB-2` | `V-8` expected 27 predicates against 26; `V-9` expected 34 codes against 33 | every declared count is a non-normative **derived echo** of its table (§3.3), and each is checked by a count-bearing `V` row that re-counts the table it names | `CLOSED_BY_REVISION_3` |
| `MB-3` | `generation_applicability` had no consuming predicate; `I-12` false; `V-14` could not detect it | the field does not exist in this revision; the branch layer is removed; `I-12` is restated as a real consumer obligation and `V-12` checks consumer closure over named tables | `CLOSED_BY_REVISION_3` |
| `MB-4` | the `MC-3`/`RC-C` producer-election channel survived because applicability compared a ruling against producer-authored `S3` blobs | every authority value is verifier-derived from repository authority (§7.2); `S3` may only echo (§7.3); `P1`/`P2` fail closed on mismatch; the branch layer that made election meaningful is removed (§2.2) | `CLOSED_BY_REVISION_3` |
| `MB-5` | `B`'s tree SHA and every member blob id were assigned to a manifest inside `B` itself, which has no fixed point | §8.2 and §8.6 give the post-seal values exactly one home, `S10`; `identity.json` carries only pre-`B` values; `P5b` + code `SEAL_IDENTITY_HOME_INCOMPLETE`; `V-16` checks zero self-reference inside `B` | `CLOSED_BY_REVISION_3` |
| `MB-6` | the payload→`S8` transformation was classified non-load-bearing while three normative locations made it load-bearing, with no frozen algorithm | the **exact `S8` bytes** are the retained and bound object; the transformation is `OPTIONAL_EXTRA_EVIDENCE` and is absent from every load-bearing gate (`P8`, `N8` row 20, §11's byte table, §8.7 Class I) | `CLOSED_BY_REVISION_3` |
| `MB-7` | a "0 hits at this base" literal grep proved a vocabulary property and was self-falsified (`MEASURED` at the base: 34 occurrences / 31 lines / 9 files) | the claim and the literal grep are deleted and replaced by a structural three-part proof over schema/domain, predicates and branches; no replacement literal grep | `CLOSED_BY_REVISION_3` |
| `MB-8` | "the superblob ends exactly at EOF" was false | §8.3 states the three boundaries distinctly: the `LC_CODE_SIGNATURE` region ends at EOF, the superblob ends before it, and the remainder is zero padding with no evidence value | `CLOSED_BY_REVISION_3` |
| `MB-9` | the retained superblob index was said to carry each blob's length | §8.3 states the index carries `(type, offset)` pairs only and gives the derived-length rule explicitly | `CLOSED_BY_REVISION_3` |
| `MB-10` | mutable repository-wide file/byte counts were presented in normative text as current and said to be recorded where they were not | every repository-wide statistic and the dangling measurement-home paragraph are deleted; measured package/projection byte counts are retained only where they describe the evidence format | `CLOSED_BY_REVISION_3` |
| `MB-11` | `V-24`'s `F_source` was doubly and incompatibly defined, so the instrument was not deterministically runnable | `V-24` is replaced by two explicitly enumerated closure domains with the identifier literal as normalization key (§16.2); lane-local historical ids are out of domain; this ledger dispositions both domains | `CLOSED_BY_REVISION_3` |
| `MB-12` | the applied rulings' only tracked home was a run-ledger prose section that the spec's own §9.1 lists among rejected homes | the durable design record is created at the §7.2 authority path; the spec cites it by decision-record id; the state surface is reconciled forward by an independent lane (§4.2); per-item provenance class declared | `CLOSED_BY_REVISION_3` |
| `MB-13` | local-user-path values recurred in this line's own tracked artifacts while disclosure named only historical occurrences | §12.6 states the guarantee's exact scope, records `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`, forbids new occurrences, and declares the pre-commit scan; no historical document is rewritten; `MEASURED`: 3 historical files / 6 occurrences; 0 in the spec and 0 in the previous ledger at this base | `CLOSED_BY_REVISION_3` |

**`CURRENT_REMEDIATION_SET` cardinality: 13. Dispositioned: 13. Undispositioned: 0.**

---

## 8. Closure domain B — `PRIOR_MATERIAL_SET` (`P-MB-1`…`P-MB-18`)

Domain: exactly the eighteen material groups of
`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md`. Normalization key:
the literal `P-MB-<n>` identifier of that closeout. **Every member has exactly one disposition row.**

Revision 2's status for two of the eighteen was overclaimed (`P-MB-16`, `P-MB-18`). This revision either
closes them or, where the residual is structural and irreducible, records an explicit residual status.

| ID | Revision-3 status | Basis |
|---|---|---|
| `P-MB-1` | `CLOSED_BY_REVISION_3` | ranks and the edge table are consistent; `V-4`/`V-5` re-derived on this revision |
| `P-MB-2` | `CLOSED_BY_REVISION_3` | no two nodes of equal rank share an edge; the non-edge set is exactly the equal-rank pair set (`V-6`) |
| `P-MB-3` | `CLOSED_BY_REVISION_3` | every edge question is decided by the explicit table of §4.4, which is the sole graph of record |
| `P-MB-4` | `CLOSED_BY_REVISION_3` | two disjoint relation symbols; the forbidden character appears only in the ban statements |
| `P-MB-5` | `CLOSED_BY_REVISION_3` | four reference classes with explicit arms; a commit SHA is never resolved as a file path |
| `P-MB-6` | `CLOSED_BY_REVISION_3` | the candidate-identity/dedup model is removed with the branch layer; no "exactly one admissible candidate" obligation remains |
| `P-MB-7` | `CLOSED_BY_REVISION_3` | there is no ruling artifact to be absent, and B1 is unconditional; the default-lifecycle obligation is discharged by removing the branch |
| `P-MB-8` | `CLOSED_BY_REVISION_3` | `STANDING` is not a member of any vocabulary, predicate or branch; proved structurally, not by grep |
| `P-MB-9` | `CLOSED_BY_REVISION_3` | every code maps to exactly one predicate and vice versa; `V-7` checks both directions |
| `P-MB-10` | `CLOSED_BY_REVISION_3` | both entitlement constants are declared with C² authority and a ban on deriving them from the bundle |
| `P-MB-11` | `CLOSED_BY_REVISION_3` | no owner-authored field can parameterize B1; `P7` names the normative constant |
| `P-MB-12` | `CLOSED_BY_REVISION_3` | four tier labels only; every predicate is `MACHINE_REQUIRES_TIER1`; the class-emptiness claim is scoped to predicates and no predicate is described as enforced |
| `P-MB-13` | `CLOSED_BY_REVISION_3` | the gate table covers every predicate (`V-10`), names its evaluator and its recording artifact, and contains no branch row |
| `P-MB-14` | `STRUCTURALLY_ELIMINATED_BY_A_PRIME` | the verifier-constructed sealed destination and the seal as commit `B` are the measurement subject; unchanged by this revision and re-verified |
| `P-MB-15` | `CLOSED_BY_REVISION_3` | the tracked ledger is inside the prohibition, and the prohibition now has a code (`RAW_DISCOVERY_RETAINED`) and a predicate (`P25`) instead of prose alone |
| `P-MB-16` | `CLOSED_BY_REVISION_3_WITH_DISCLOSED_STRUCTURAL_RESIDUAL` | the designated-requirement **form**, the common name, the email address, the personal name, the subject-digest proxy and every redundant team-identifier **field** are eliminated; the team identifier remains **structurally embedded in the un-elidable `CodeDirectory`** and is now disclosed as a named residual instead of being overclaimed absent. **Upgraded from revision 2's overclaimed `STRUCTURALLY_ELIMINATED`** |
| `P-MB-17` | `CLOSED_BY_REVISION_3` | every declared field has a named consumer (`V-12`); `S6` no longer exists; the generation identity is verifier-derived |
| `P-MB-18` | `CLOSED_BY_REVISION_3` | every count-bearing check re-counts the table it names, `V-24` is replaced by two finite deterministic domains, and no check claims a result its method cannot produce. **Upgraded from revision 2's overclaimed `CLOSED_BY_REVISION`** |

**`PRIOR_MATERIAL_SET` cardinality: 18. Dispositioned: 18. Undispositioned: 0.**

---

## 9. Frozen candidate identity

| Item | Value |
|---|---|
| `SPEC_PATH` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` (REVISION 3) |
| `SPEC_BLOB` | recorded in §12 |
| `SPEC_SHA256` | recorded in §12 |
| `SPEC_LINES` | recorded in §12 |
| `DESIGN_RULING_PATH` | `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` |
| `DESIGN_RULING_ID` | `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` |
| `DESIGN_RULING_BLOB` | recorded in §12 |
| `DESIGN_RULING_INTRODUCING_COMMIT` | recorded in §12 |
| `COORDINATOR_STATE_BLOB` | recorded in §12 |
| freeze commit | recorded in §12 |
| freeze mechanism | committed on `controller/gate0/portfolio-v1` with this ledger, the design record, the state reconciliation and the five lane memos, **before** the certification wave was spawned |
| post-freeze edits | **NONE** |

---

## 10. State reconciliation — result

| Item | Value |
|---|---|
| lane | `S-STATE`, `CANDIDATE_WRITE`, exclusive owner of `docs/gates/gate0/COORDINATOR_STATE.md` |
| branch / head | recorded in §10.1 |
| `COORDINATOR_STATE_RECONCILED` | recorded in §10.1 |
| history preservation | recorded in §10.1 |
| parent verification of the candidate | recorded in §10.1 |

### 10.1 Result

| Item | Value |
|---|---|
| lane | `S-STATE` — `CANDIDATE_WRITE`, exclusive owner of the surface, **not** the spec author, **not** the design-record author, **not** the ledger author |
| branch | `agent/run-20260920-gate0-recovery-evidence-dag-spec-remediation/S-STATE` |
| lane head commit | `e5c8e5f70d0a01b18b0c9c5c31cbe67d32e86d99` |
| memo | `lanes/S-STATE-coordinator-state-reconciliation.md` |
| changed paths | exactly two — the surface and its own memo |
| insertions / deletions | 388 / **0** |
| non-empty lines | **181** pre-existing → **264** post; **0 missing**; the first 185 lines are byte-identical to base |
| 64-hex digests on the surface | **0** (before and after) |
| local-user-path occurrences introduced | **0**; the surface's single such value at line 36 is **pre-existing and preserved** under the history-preservation rule |
| `COORDINATOR_STATE_RECONCILED` | **YES** |
| parent verification of the candidate | the parent re-ran the pre/post non-empty comparison, the deletion count, the digest-freeness scan and the changed-path check, and **integrated** the candidate. **One integration correction** was applied by the parent, forward-only and non-rewriting: the surface's citation of the design record's id was the path-derived file stem; the parent appended the **formal** decision-record id `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` alongside it, so the surface and the governed specification cite the same identity. This correction is recorded here rather than being silently folded in |

---

## 11. Deterministic static-check evidence (all run by the parent, read-only)

| Check | Observed | Expected | Verdict |
|---|---|---|---|
| node rows | 12 | 12 | PASS |
| always-present nodes | 12 | 12 | PASS |
| stage rows | 9 | 9 | PASS |
| sub-stage rows | 5 | 5 | PASS |
| rank groups | 10 | 10 | PASS |
| edge rows | 28 | 28 | PASS |
| non-edge rows | 3 | 3 | PASS |
| predicate rows | 29 | 29 | PASS |
| failure-code rows | 29 | 29 | PASS |
| indexed invariants | 12 | 12 | PASS |
| verification-check rows | 21 | 21 | PASS |
| tier-1 gate rows | 21 | 21 | PASS |
| edge rank validation (`CONSUMER_RANK > CONSUMED_RANK`) | 0 violations | 0 | PASS |
| self / future edges | 0 | 0 | PASS |
| duplicate ordered edge pairs | 0 | 0 | PASS |
| equal-rank pair closure | 3 needed / 3 declared, 0 missing, 0 extra | complete | PASS |
| predicate→code mapping | exactly one code per predicate | 1:1 | PASS |
| code→predicate mapping | exactly one predicate per code | 1:1 | PASS |
| unreferenced codes | 0 | 0 | PASS |
| duplicate codes | 0 | 0 | PASS |
| predicates named by ≥1 gate row | 29/29 | 29 | PASS |
| §5.2 tier labels | all `MACHINE_REQUIRES_TIER1` | one of four labels | PASS |
| normative use of the forbidden arrow | 0 | 0 | PASS |
| authority blobs vs §1 | 4/4 match | match | PASS |
| 227-row matrix path | resolves and contains a 227-row total | resolves | PASS |
| design-ruling path | resolves | resolves | PASS |
| spec cites the design record | present by decision-record id | present | PASS |
| live `OD-1(b)` branch | absent | absent | PASS |
| B1 parameterizable by any field | no | no | PASS |
| producer-authored security authority | none | none | PASS |
| payload→`S8` transform in a load-bearing gate | absent | absent | PASS |
| raw-discovery digest retained | none | none | PASS |
| new local-user-path occurrences in this turn's files | 0 | 0 | PASS |
| forbidden personal signing value | none | none | PASS |
| placeholder scan (own method cell excluded) | 0 | 0 | PASS |
| `PRIOR_MATERIAL_SET` cardinality | 18 | 18 | PASS |
| `CURRENT_REMEDIATION_SET` cardinality | 13 | 13 | PASS |
| every member of both sets dispositioned | 31/31 | 31 | PASS |
| stale revision-2 counts remaining | 0 | 0 | PASS |
| false `GENERATION_SCOPED_ONLY` grep claim | absent | absent | PASS |
| repository-wide statistics in the normative spec | absent | absent | PASS |
| `V-23`-class self-falsifying check rows | 0 | 0 | PASS |
| canonical `main` | unchanged | unchanged | PASS |
| C² rev-6 / rev-9 plan / runtime code / schemas / tests | unchanged | unchanged | PASS |

### 11.1 Line-budget exception (written justification, per the inherited rule)

Revision 2 was 1099 lines against a 600–900 target, and its written justification was adjudicated
inaccurate in two figures. Revision 3 is **1251 lines** (`MEASURED` at freeze). The exception is
recorded honestly: the overage is **smaller than revision 2's on the load-bearing axis** — the whole
`OD-1(b)` branch layer (2 nodes, 5 predicates, 10 edges, 4 non-edges, 12 codes, a rank and a gate row)
is removed — but the net line count is slightly higher because this revision adds the design-authority
section, the verifier-derivation model, the closure-domain section, the privacy-scope and
structural-residual disclosures, the derived-count discipline, the per-node consumer column and the
corrected measured-fact text that `MB-1`…`MB-13` require. The line-budget exception is therefore
**recorded and not sustained as compliance**: the count is stated as a measurement, not as a target met,
and the load-bearing content is six machine-readable tables whose compression is the exact defect
`P-MB-3` identified. `MEASURED` composition at freeze: table lines 307, blank lines 228, headings 71, other
prose 645.

---

## 12. Frozen candidate identity — values

| Field | Value |
|---|---|
| `SPEC_BLOB` | `7778b5cf57653e9eee1ec102031096c5d9446400` |
| `SPEC_SHA256` | `763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179` |
| `SPEC_LINES` | `1251` |
| `DESIGN_RULING_BLOB` | `8259d48aac1bac40878a5288fc70e95f353431ac` |
| `DESIGN_RULING_INTRODUCING_COMMIT` | the freeze commit of §9 — recorded **forward only** in the turn closeout, because a commit cannot record its own SHA and neither the record nor the ledger may carry a value that only exists after it |
| `COORDINATOR_STATE_BLOB` | `d970489b68a9c28b4e44cb2ab989237ab3adb5d6` |
| freeze commit | recorded **forward only** in the turn closeout (same reason) |

---

## 13. Certifier registry (final-review wave)

| Lane | Scope | Memo | Verdict |
|---|---|---|---|
| `RR1` | graph / identity / topology | `lanes/RR1-graph-identity-topology.md` | `PENDING` |
| `RR2` | authority / B1 / ruling provenance | `lanes/RR2-authority-b1-ruling-provenance.md` | `PENDING` |
| `RR3` | security / Tier-1 / privacy | `lanes/RR3-security-tier1-privacy.md` | `PENDING` |
| `RR4` | record honesty / completeness | `lanes/RR4-record-honesty-completeness.md` | `PENDING` |

### 13.1 Parent independent verification

`PENDING` — run from the same certified battery from the frozen candidate.

---

## 14. End-of-turn synchronization

| Item | Observed |
|---|---|
| freeze commit | recorded in §12 |
| closing commit | the certifier-memo/closeout commit on `controller/gate0/portfolio-v1` |
| canonical `main` | local == `origin/main` == `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` → `MAIN_UNCHANGED_AND_SYNCED` |
| `END_SYNC_STATUS` | recorded in the turn's final report |
