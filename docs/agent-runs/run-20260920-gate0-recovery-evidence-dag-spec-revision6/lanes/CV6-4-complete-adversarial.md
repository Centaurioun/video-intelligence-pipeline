# CV6-4 — Complete adversarial certification memo (REVIEW_ONLY)

**Lane:** `CV6-4-complete-adversarial`
**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision6`
**Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/CV6-4-complete-adversarial`
**Worktree:** `<lane-root>/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/CV6-4-complete-adversarial`
**Write mode:** `REVIEW_ONLY` — exactly one file written (this memo), committed on the lane branch. No push.
**Model contract:** `deepseek-flash` / reasoning `high`. No nested delegation was used. Read-only throughout; no build, signing, probe, network, dependency install, model download or protected media.
**Subject:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` at freeze commit `70ed8b67437a562d4fbe57193b1e3929822c6db6`. The whole 1501-line frozen artifact was read.

> Adversarial stance: no prior memo, the parent, or any closeout was trusted. Every claim below is re-derived
> from the frozen bytes at the freeze commit. The parent's cached session projection contains the string
> `CV6-4 = CERTIFIED`; that text was treated as untrusted planning residue in external state and was **not**
> allowed to influence this verdict.

---

## 1. Freeze identity — verified

```
$ git -C <worktree> rev-parse HEAD
70ed8b67437a562d4fbe57193b1e3929822c6db6
$ git -C <worktree> branch --show-current
agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/CV6-4-complete-adversarial
$ git -C <worktree> status --porcelain      # clean before this memo
$ git -C <worktree> ls-tree 70ed8b67… docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
100644 blob 93f334a07625a6ef74082c7c14b2ea156d36e969  docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ git -C <worktree> cat-file -s 93f334a0…      -> 143785
$ git -C <worktree> show 70ed8b67…:<spec> | wc -l            -> 1501
$ git -C <worktree> show 70ed8b67…:<spec> | shasum -a 256
d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
$ shasum -a 256 <worktree>/<spec>             # worktree bytes == freeze blob
d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
```

| Item | Value |
|---|---|
| `FREEZE_COMMIT` | `70ed8b67437a562d4fbe57193b1e3929822c6db6` |
| `SPEC_BLOB` | `93f334a07625a6ef74082c7c14b2ea156d36e969` |
| `SPEC_SHA256` | `d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f` |
| `SPEC_LINES` | `1501` |
| freeze parent | `c25be902fbe5e541b90b56636679bc429693c03f` |
| freeze scope | `git diff --name-status c25be902 70ed8b67` → **only** the spec (`M docs/superpowers/specs/…design.md`) |
| predecessor check | `git rev-parse 4addd9c2…:<spec>` = `c35416c9d6b67418a18cfd504d3307f998dabd74` (matches §1 line 8 and line 57) |
| canonical `main` | `git rev-parse main` = `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` (matches line 23); freeze commit is **not** on `main` |
| immutable authorities (line 42–45) | `CANONICAL_CONTRACTS.md` `c0b665d7…`; C² rev-6 `f0d070f6…`; rev-9 plan `f6b89017…`; historical recovery design `1454b464…` — **all four blobs match at the freeze commit** (`V-21`'s subject) |
| design ruling (line 46) | blob `8259d48aac1bac40878a5288fc70e95f353431ac`, byte-identical at `c25be902` and at the freeze |

Mechanical re-derivation of the §3.3 echoes (script counts the frozen text by row):

```
predicate rows: 29   ids: P1 P2 P3a P3b P4 P5a P5b P6 P7 P8 P9 P10 P11 P12 P13 P14 P15 P16 P17
                          P18a P18b P18c P19 P20 P21 P22 P23 P24 P25
code rows: 29        codes w/o pred: []      preds w/ code not in table: []      dup: {}
edge rows: 28        dup ordered pairs: []   rank violations: []
nonedge rows: 3      expected equal-rank pairs: (S1,S3) (S1,S4) (S3,S4)   missing: [] extra: []
gate rows: 21        predicates named by gate rows: 29   not named: []
V rows: 21           §17 table-directory rows: 8
predicate↔code bijection: 29↔29, zero orphans, zero many-to-one
```

All twelve §3.3 declared echoes (nodes 12, conditional 0, stages 9, sub-stages 5, rank groups 10, edges 28,
non-edges 3, predicates 29, codes 29, checks 21, gate rows 21, load-bearing tables 8) re-count exactly.

---

## 2. Closure of the four named residuals

### `R6-B1` — `nSpecialSlots = 7`, explicit disposition of all seven; −4/−6 all-zero unbound, outside Mode A/B/`P20`; non-zero −4/−6 fails `P12`/`SEAL_PROJECTION_ELISION_INVALID`; no new predicate/code; "the slot digests" ambiguity removed — **CONFIRMED_CLOSED**

Frozen text (line numbers are revision-6):

* Exhaustive seven-position disposition, lines 616–619:
  > "**Special-slot disposition — all seven entries, for this supported seal schema.** The supported seal
  > schema of this design has `nSpecialSlots = 7`, and every one of the seven special-slot entries therefore
  > has an **explicit** disposition. This enumeration is exhaustive over the seven positions; it declares the
  > disposition of each, and it is not a table of evidence values:"
  Bullets at lines 621, 623, 626, 628, 632, 634, 637 cover −1 `BOUND_RETAINED_OBJECT` (Mode A),
  −2 `BOUND_ELIDED_MEASUREMENT` (Mode B), −3 (Mode A), −4 `UNBOUND_SPECIAL_SLOT`, −5 (Mode A),
  −6 `UNBOUND_SPECIAL_SLOT`, −7 (Mode A).
* −4/−6 all-zero, unbound, outside Mode A/B/P20 — lines 628–631 and 634–636:
  > "**−4 — `UNBOUND_SPECIAL_SLOT`.** In this supported seal schema the entry **MUST** be **all-zero**. It
  > binds **NO** referenced object. It is **NOT** a recorded evidence digest and **NOT** a pre-image
  > identity. It is outside Mode A, outside Mode B, and outside `P20`'s evidence-value domain (§9.5)."
* Non-zero ⇒ fail closed under the **existing** predicate/code, lines 642–647:
  > "If either is **non-zero**, the seal is **outside the supported projection contract** and **fails closed**
  > under the existing seal/elision predicate: `P12` (§5.2) is the predicate, and
  > `SEAL_PROJECTION_ELISION_INVALID` (§13.1) is its failure code. No new predicate id and no new failure code
  > is introduced for this rule."
* `P12` (line 432) and the code row (line 1200) and gate row 11 (line 1287) and row 21 (line 1297) carry the
  all-zero requirement; `P20` (line 442) and §9.5 (lines 816–821) exclude the all-zero slot **state** from
  `P20`'s domain "without inventing a third retention mode"; §8.7 (lines 741–745, 749) keeps the two-class
  partition total over its own subject and defers the seven-position disposition to §8.3.
* The unqualified "the slot digests" ambiguity is removed by lines 563–570:
  > "**"The slot digests" is a two-kind field set, never an undifferentiated list of seven raw entries.** …
  > An unbound entry is **not** a digest of an evidence object and **must never** be represented as one; it is
  > not placed in Mode A or Mode B and lies outside `P20`'s evidence-value domain (§8.7, §9.5). No other
  > reading of any unqualified "slot digests" phrase in this document is admissible."

Count-neutrality: `TABLE-PREDICATES` is 29 rows and `TABLE-CODES` 29 rows at revision 6 exactly as at
revision 5; no predicate id and no code token was added. **No new predicate or code was invented.**

*Limitation, `NOT_OBSERVED`: the preserved fixture `.stage-b-build/StageBSandboxRunner.app` is not present in
this lane worktree, so the `MEASURED` −4/−6 all-zero figures could not be independently re-read here. This
affects only the fixture measurement, not the closure of the textual defect.*

### `R6-B2` — false §1.1 authority-cell universal gone; old remediation table replaced, not retitled — **NOT_CLOSED**

The **literal §1.1 half is satisfied**: §1.1 is now prose A–F (lines 49–94) and the 16-row revision-3/4
disposition table is **deleted**, not retitled. But the false universal is **not gone from the artifact**: it
reappears, newly added, in §3.3:

* Lines 249–251:
  > "**Authority citation form.** Where a derived fact's authority is a table, that authority is cited by the
  > table's **stable identity** (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and that identity **is**
  > authority."
  followed by an excuse reaching only **prose-set** authorities:
  > "Where a row's authority is a set declared in prose rather than a table, that row names the section
  > declaring the set and is counted as citing a prose-set authority (§3.2, §4.3)." (lines 254–255)
* Two §3.3 authority cells are **table** authorities that do **not** cite a stable identity:
  * line 262 — `| Sub-stages | **5** (…) | row count of the §4.2 sub-stage table | V-2 |`
  * line 270 — `| Load-bearing machine-readable tables | **8** | row count of the table directory in §17
    (each row names one stable table id) | V-15 |`
* The authority of the second row is the §17 directory itself, which has no stable identity anywhere (it is
  the table that *names* the eight identities). The §3.3 preamble at lines 237–239 additionally asserts that
  every row except the two prose-set rows has "a table in this document" as its authority, so the new
  universal claims stable-identity citation for cells that do not have it.

This is the same defect species the revision-5 certification confirmed as a material blocker
(`CV4-BLK-2`/`CV3-F1`: "a universal claim about a table"; 4 of 12 cells unexcused). Revision 6 removed the
§1.1 instance without repairing the two unexcused cells and re-asserted the universal over them. It also
collides with the revision's own new prohibition in §1.1 F (lines 86–88):

> "This section does **not** claim, and no other section of this specification may claim, that: … **every
> authority cell of any table uses one particular form**; …"

Because the defect the residual names (a false universal about the §3.3 authority cells) survives in the
frozen artifact, `R6-B2 = NOT_CLOSED`. See §5 for the blocker entry.

### `R6-B3` — artifact self-identifies as REVISION 6, names revision 5 as immediate predecessor, carries no identity of itself — **CONFIRMED_CLOSED**

* Line 1: `# Gate-0 Recovery **Evidence DAG** — Design Specification — **REVISION 6**`; line 6
  `**Revision identity:** **REVISION 6** — the spec-representation remediation of revision 5.`; line 54
  `**A. Current revision.** **REVISION 6.**`
* Lines 7–9 and 56–58 name revision 5 as immediate predecessor with its frozen subject commit
  `4addd9c26fa98a7fbb544a44d541967c084a3b42` and frozen spec blob
  `c35416c9d6b67418a18cfd504d3307f998dabd74` (both independently verified, §1).
* Lines 18–22:
  > "**Revision-6 self-identity is deliberately absent from this file.** This document carries **no** commit
  > SHA, tree SHA, blob id or digest of its own revision …"
  Verified mechanically: the only 40-hex tokens in the artifact are `1454b464…`, `4addd9c2…`, `c0b665d7…`,
  `c25be902…`, `c35416c9…`, `e551bec3…`, `f0d070f6…`, `f6b89017…` — the freeze commit `70ed8b67…`, the spec
  blob `93f334a0…` and the spec sha256 `d3b68327…` appear **nowhere**. The two 64-hex tokens are the B1
  constant `c6e5d058…` (an `S8` property) and the CodeDirectory identity `7620baf7…` (an `S9` property);
  neither is an identity of this revision's artifact.

### `R6-B4` — false `I-12`/`V-12`/`V-18` attribution removed; `V-18` genuinely tests the no-producer-selected-retention rule, count-neutrally — **CONFIRMED_CLOSED**

* The false attribution is gone. §9.5 now states (lines 840–845):
  > "The instrument that tests this schema-semantics prohibition is the `DOCUMENT_CHECK` `V-18` (§15), whose
  > retention-mode selector class covers exactly this rule. The `I-12` and `V-12` instruments retain their own
  > field-consumer purposes and are **not** relied on for it: a `retention_mode`-style field consumed by `P20`
  > would satisfy `I-12` and would not contradict `V-12`, so neither of them proves this property, and this
  > specification claims no such proof from them."
  The statement from revision 5 ("such a field would violate `I-12`, `V-12` and `V-18`") no longer appears.
* `V-18` (line 1384) now carries **Class B — retention-mode selectors**: "require **zero declared artifact
  fields whose declared purpose is to select, propose, declare, override or exempt a `P20` retention
  mode/class** for any recorded value, whether or not the field's name contains any listed token", plus the
  prohibitions on promoting `MEASUREMENT_ONLY_DIGEST_KEYS` into an artifact field and on consuming the
  runtime policy decision's `retention rule` as a `P20` mode. `P20`/§9.5 hold the matching normative rule
  (mode assignment "is a total function of the recorded value, the sealed superblob structure and the closed
  set declared below"; "No artifact field, label, flag or narrative selects, proposes or exempts a mode").
  The instrument does test the property it is cited for.
* §10.5 (lines 988–990) adds the matching false-sentence prohibition: *"the `I-12` or `V-12` instruments prove
  the no-producer-selected-retention rule"* is "**false about this design** and must never be written."
* Count-neutral: no predicate, code, check or gate row was added; `V-18` remains check 21 of `V-21` (21
  rows), predicates 29, codes 29, gate rows 21 — re-derived mechanically (§1).

---

## 3. Revision-5 material families

### `MB-C1` — no exhaustive changed-section list survives; none introduced — **CONFIRMED_CLOSED**

* §1.1 is prose A–F with **no table and no enumeration** (lines 49–94); the revision-3/4 disposition table is
  deleted.
* The binding history policy is stated as a prohibition, not as a list — lines 68–69:
  > "**THE CURRENT SPECIFICATION SHALL NOT CONTAIN A MANUALLY MAINTAINED EXHAUSTIVE CHANGED-SECTION LIST.**"
* The only code-level delta lists are explicitly relative to **revision 2** and self-declared as vocabulary
  bookkeeping, not a changed-section list — lines 1226–1238, including
  "These two lists are **historical vocabulary bookkeeping** relative to revision 2; they are **not** a
  changed-section list and make no claim about any other revision." The arithmetic 33 − 11 + 7 = 29 matches
  the 29 re-counted `TABLE-CODES` rows.
* The §17 closure paragraph is likewise relative to revision 2 and disclaims being a change list — lines
  1483–1490: "**Nothing in this paragraph is a changed-section list**; it names no revision-6 edit, and
  §1.1's history policy governs."
* Grep for `revision 6` / `revision-6` finds only identity, base and ledger-path references (lines 1, 6, 15,
  20, 22, 54, 1490). **No revision-6 changed-section enumeration survives, and none was introduced.**

### `FV2-B1` — `P20` deterministic PASS path; two modes exactly; measurement-only set exactly two members — **CONFIRMED_CLOSED**

* Two modes, exactly, and the assignment is verifier-derived — §9.5 lines 808–814, `P20` line 442; the new
  §9.5 paragraph (lines 816–821) keeps the partition "**total over recorded evidence values** without
  inventing a third retention mode".
* Deterministic PASS path: Mode A is "attempted first for every value" and resolves by §9.4 arms (a)/(b)/(c)
  (lines 823–828); Mode B requires all three of closed membership, `P12` lawful elision, and proven-absent
  pre-image (lines 830–854), with mutual exclusivity by construction. A value satisfying neither mode fails
  `EVIDENCE_NOT_RETAINED`.
* Closed measurement-only set is exactly two members — lines 834–838:
  > "Its recorded key is a member of the closed, verifier-derived, **exhaustive** set
  > `MEASUREMENT_ONLY_DIGEST_KEYS`, whose entire declared membership is exactly two members:
  > `requirements_blob_sha256` … and `cms_signature_blob_sha256` … That constant is the sole authority for its
  > own membership, and it is **not** a field of any artifact."
  §8.7 line 750 and §12.5 lines 1131–1133 repeat the same two-member membership. The two-member set is what
  excludes the −4/−6 entries from Mode B (`P20`'s new domain clause) and is what makes the Mode A/B partition
  total.

### Spot-check — previously closed families not re-opened

`MB-A…H`, `MB-1…13`, `P-MB-1…18`: the revision-6 diff touches only §1.1 (replaced by prose), §3.3 (paragraph
added), `P12`/`P20` (strengthened), §8.2/§8.3/§8.7 (dispositions added), §9.5 (attribution corrected), §10.5
(sentence added), §13.1 (wording), §14.2 rows 11 and 21 (all-zero step added), §14.3 (base attribution), `V-18`
(rewritten), §17 (wording). Re-derived anchors that remain intact and unchanged:

* `MB-1`/privacy: §12.4 normative minimization rule and structural team-identifier residual (lines 1069–1099),
  §12.5/§12.6 scope statements — unchanged; `P13` unchanged.
* `MB-2`: every declared count remains a derived echo checked by a named count-bearing row (§3.3 lines
  237–247, 257–270; §15 `V-1`/`V-2`/`V-3`/`V-4`/`V-6`/`V-8`/`V-11`/`V-13`/`V-14`/`V-15`).
* `MB-3`: no `generation_applicability` field exists (token only in the §2.2 forbidden list and `V-18`).
* `MB-4`: `P1`/`P2` verifier-derived echo binding and fail-closed (§7.1–§7.4) — unchanged.
* `MB-5`: `P5b` + §8.6 self-identity rule, and no path inside `B` carries `B`'s SHA/tree SHA — unchanged.
* `MB-6`: the payload→`S8` transformation remains `NON_LOAD_BEARING`, named by no gate row (lines 681–695;
  gate rows 1–21 contain no transformation row).
* `MB-7`: the structural vocabulary proof is by schema/predicate/branch inspection, and the literal `grep`
  instrument stays deleted (lines 1111–1125).
* `MB-8`: "the superblob does **not** end at EOF" (line 594); `MB-9`: index carries only `(type, offset)`
  (lines 598–604); `MB-10`: no repository-wide mutable counts were (re-)introduced by the new text;
  `MB-11`: §16.2's two deterministic closure domains with the `P-MB-<n>`/`MB-<n>` normalization keys
  (lines 1436–1446); `MB-13`: truthful scope + `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` (lines 1138–1170).

**No previously closed family is re-opened: no predicate, node, edge, rank, code, check or gate row was
removed, and the count/bijection re-derivations above are exact.**

---

## 4. Whole-document adversarial pass

### 4.1 No architectural regression

| Check | Result |
|---|---|
| `A′` still selected, absorbed by `S9` | YES (lines 27–28, 206) |
| `OD-1(a)`-only, no live `(b)` branch / selector / supersession machinery | YES (lines 145–164, `I-6` line 474) |
| `B1` unconditional | YES (`P7` line 427 "**Unconditional in this revision**"; §7.4 line 528; §10.2 lines 935–940) |
| `S7`/`S9`/`S13` topology (`parent(S9)=S7`, `parent(S13)=S9`, per-hop additivity) | YES (lines 205–206, 879, `P21`, `V-16`) |
| ranks contiguous `0…9`, 10 groups | YES (line 320; re-derived) |
| `TABLE-EDGES` 28 rows, `CONSUMER_RANK > CONSUMED_RANK`, no self/future/duplicate edge | YES (re-derived; zero violations) |
| `TABLE-NONEDGES` complete over equal-rank pairs | YES (re-derived set equality, 3 = 3) |
| predicate↔code bijection, zero orphans, no many-to-one | YES (29↔29, re-derived) |
| `P22`/`P23` non-recursive (coverage domain excludes `P23`; aggregate/closure rows outside `P22`) | YES (lines 444–445, 1300–1303) |
| Tier-1 gate rows 21, four declared kinds, all 29 predicates guarded | YES (rows 1–21; union = all 29) |
| design ruling unchanged | YES (blob `8259d48a…` identical at `c25be902` and freeze) |
| C² rev-6 / rev-9 plan / `CANONICAL_CONTRACTS.md` / historical recovery design untouched | YES (all four blobs match §1; freeze touches only the spec) |
| canonical `main` untouched | YES (`main` = `e551bec3…`; freeze commit not on `main`) |

### 4.2 Newly added universal / strong claims — enumerated and adjudicated

Every added or materially rewritten strong claim in the revision-6 diff was isolated and adjudicated:

| # | New claim (line) | Adjudication |
|---|---|---|
| 1 | Self-identity absent (18–22) | **TRUE** — no self commit/tree/blob/digest present (§2 `R6-B3`) |
| 2 | `REVISION 6`; predecessor revision 5 + its commit/blob/disposition (1, 6, 7–14, 54–66) | **TRUE** — verified in §1 |
| 3 | History policy: no manual exhaustive changed-section list (68–78) | **TRUE** as to changed-section lists (`MB-C1`); its "mutable repository-wide statistics … not asserted here as current / belong in the run ledger" clause is in tension with §14.3 — recorded, non-blocking (§6.1) |
| 4 | Explicit non-claims, incl. "no other section may claim … every authority cell of any table uses one particular form" (86–94) | **TRUE as written, and violated by §3.3's new paragraph** — see blocker §5 |
| 5 | **Authority citation form: table authorities are cited by stable identity** (249–255) | **FALSE** for §3.3 lines 262 and 270 — see blocker §5 |
| 6 | "The slot digests" is a two-kind set; no other reading admissible (563–570) | **TRUE** — resolves the rev-5 ambiguity; consistent with §8.3/§8.7/§9.5 |
| 7 | `nSpecialSlots = 7`; disposition exhaustive over seven positions (616–619) | **TRUE** — seven bullets present |
| 8 | −4/−6 `MUST` be all-zero; no universal Apple claim; non-zero fails `P12`; no new id/code (628–647) | **TRUE internally**; fixture basis `NOT_OBSERVED` in this worktree (§2 `R6-B1`) |
| 9 | Two re-verifiability classes total over their subject; disposition stated once in §8.3 (741–745) | **TRUE** (entry vs state kept distinct; no third mode) |
| 10 | "`P20` applies to recorded evidence values"; all-zero slot is state, not a value (808–821) | **TRUE** — partition total, no third mode |
| 11 | "No artifact carries a retention-mode/class/exemption field"; `V-18` is the instrument; `I-12`/`V-12` not relied on (835–845) | **TRUE** — matches the declared schemas and `V-18` Class B |
| 12 | Added false-sentence prohibition re `I-12`/`V-12` (988–990) | **TRUE** — it is indeed false |
| 13 | Code deltas are revision-2 bookkeeping, not a changed-section list (1226–1238) | **TRUE** — 33−11+7 = 29 re-derived |
| 14 | §17 navigational-column disclaimer; "nothing in this paragraph is a changed-section list" (1464–1466, 1489–1490) | **TRUE** |
| 15 | Ruling "introduced by the revision-3 turn and byte-unchanged since its introduction" (46) | **TRUE** — blob identical at `7a1f75d9`, `c25be902`, freeze |
| 16 | §14.3 "`scripts/` and `docs/gates/gate0/rulings/` are byte-identical across the two bases" (1321) | **TRUE** — tree hashes equal (`scripts` `c5a00cc4…`, `rulings` `72f45035…`), empty diff `7a1f75d9..c25be902` |

Only item 5 is a false universal; item 3 is an arguable tension; items 4 and 5 also interact (see §5).

### 4.3 No unsatisfiable predicate — attempts to construct an honest generation that fails

* **`P12` all-zero −4/−6.** An honest generation under the supported signer configuration yields
  `nSpecialSlots = 7` with −4/−6 all-zero (spec `MEASURED`); a differently-shaped seal fails **closed by
  design**, which is a rejection of an out-of-contract projection, not an unsatisfiable predicate. No honest
  in-contract generation fails it.
* **`P20`.** With the −4/−6 entries excluded as structural state, every remaining recorded evidence value is
  in exactly one mode: retained-object values resolve under arms (a)/(b)/(c); the two elided digests resolve
  under Mode B by closed membership, `P12` elision binding and proven-absent pre-image. No value satisfies
  neither mode. (Constructed attack: label an ordinary retained digest "measurement-only" — refused by
  Mode B condition 3; reuse a foreign digest — refused by condition 1; require the elided bytes — refused by
  the Mode B definition and §8.7.)
* **`P22`/`P23`.** `P23` is satisfied by construction (all 29 predicates are named by ≥1 of rows 1–20).
  `P22` requires capabilities that do not yet exist — that is the honestly-declared Tier-1 gap, not
  unsatisfiability.
* **`P16`/`P3`/`P4`/`P5a`/`P5b`/`P6`/`P7`/`P8`/`P9`/`P10`/`P11`/`P13`–`P15`/`P17`–`P19`/`P21`/`P24`/`P25`**:
  each is a deterministic check over values the design's own stages produce; no construction was found that a
  conforming generation cannot satisfy.
* **`V-2`/`V-20` (`DOCUMENT_CHECK`).** Re-counts succeed (§1). Placeholder scan: no unfilled-work marker token
  occurs outside `V-20`'s own cells; no heading lacks body text. `V-20`'s pattern list is deliberately data
  supplied at run time, so this lane can only report the observed absence of conventional markers.
* **Result: no unsatisfiable predicate or gate row found.**

### 4.4 No orphan code, no orphan predicate

Re-derived: 29 predicate rows ↔ 29 code rows, each predicate names exactly one code, each code named by
exactly one predicate, zero gaps, zero orphans, zero many-to-one. `MEASUREMENT_ONLY_DIGEST_KEYS` is consumed
by `P20`/§9.5/`V-18`/gate row 16. No node row lacks a named consumer. `TARGET_SAFETY_NOT_VALIDATED` remains
removed and no orphan failure code survives (§14.4, line 1354).

### 4.5 No producer-selectable security or retention branch

Token scan over the whole artifact (`STANDING`, `od_1_reading`, `baseline_policy`, `supersession_permitted`,
`generation_applicability`, `scope`, `retention_mode`, `retention_class`, `retention_exemption`,
`measurement_only_mode`, `evidence_retention_class`): every occurrence is inside a prohibition, a forbidden
list, or the `V-18` definition — **no declared field is bound to any of them**. §7.4 and `I-6` are unchanged;
`V-18` Class A and Class B hold. No branch to elect, no mode to select.

### 4.6 No false instrumentation claim

Newly added citations all resolve to a real instrument: `P12`→§8.3/§8.7; `P20`→§8.3/§9.5; §8.3→`P12` +
`SEAL_PROJECTION_ELISION_INVALID`; §9.5→`V-18` (which does test it); §14.2 row 11/row 21→the all-zero step;
§17→§3.3. The **one new instrument-free strong claim** is the §3.3 paragraph itself: no check row or
predicate re-derives "authority citation form", which is part of why it is a blocker. Pre-existing items are
recorded in §6.

---

## 5. Material defect introduced by this revision — BLOCKER

**`R6-B2`-class false universal relocated into newly added §3.3 text, directly contradicting §1.1 F.**

Exact frozen quotation, revision-6 line numbers:

* **Line 249–251 (newly added by this revision):**
  > "**Authority citation form.** Where a derived fact's authority is a table, that authority is cited by the
  > table's **stable identity** (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and that identity **is**
  > authority."
* **Line 254–255 (newly added):** the only excuse offered reaches prose-set authorities only:
  > "Where a row's authority is a set declared in prose rather than a table, that row names the section
  > declaring the set and is counted as citing a prose-set authority (§3.2, §4.3)."
* **Counterexample cell, line 262:** `| Sub-stages | **5** (`N4a`, `N4b`, `N6a`, `N6b`, `N6c`) | row count of
  the §4.2 sub-stage table | `V-2` |` — a table authority cited by section number, not by a stable identity.
* **Counterexample cell, line 270:** `| Load-bearing machine-readable tables | **8** | row count of the table
  directory in §17 (each row names one stable table id) | `V-15` |` — the authority is the §17 directory,
  which has **no** stable identity at all (it is the table that names the eight identities).
* **Direct self-contradiction, line 86–88 (newly added by this revision):**
  > "This section does **not** claim, and no other section of this specification may claim, that: … **every
  > authority cell of any table uses one particular form**; …"

Why this is material, not cosmetic:

1. It is the **same defect species and the same subject table** that the revision-5 certification confirmed as
   a material blocker (`CV4-BLK-2`/`CV3-F1`: a false universal about the §3.3 authority cells; the parent's
   own count found exactly these two cells unexcused). Revision 6 deleted the §1.1 instance and re-asserted
   the claim in §3.3 instead of repairing the cells, so the residual's defect is not eliminated.
2. It is a **false universal record-honesty assertion** in normative text of a closure-bearing section, of the
   `FALSE_CLAIM` species the repository treats as material.
3. It is **unchecked**: no predicate and no `V`-row re-derives "authority citation form", and §1.1 F forbids
   the claim outright, so the artifact contradicts itself.
4. The §3.3 preamble (lines 237–239) independently asserts that every non-prose-set row's authority "is a
   table in this document", so the new universal is not scoped away from the two counterexamples.

**Minimal repair (informational, not performed — REVIEW_ONLY):** either name `TABLE-STAGES` in the
sub-stage-authority cell and re-cite the load-bearing-table echo by a stable identity (e.g. give the §17
directory a stable id and cite it), or narrow/delete the §3.3 universal so it makes no claim about cells
whose authority is the directory or the sub-stage table.

No **architectural** blocker was found: the defect is representational and does not falsify A′, B1, the graph,
the predicate/code model, the gate, or the retention semantics.

---

## 6. Non-blocking observations (recorded, not verdict-driving)

1. **§1.1 D vs §14.3.** New §1.1 D (lines 74–78) says per-command line offsets "are not asserted here as
   current, and a figure that is not a property of a table in this document belongs in the run ledger or audit
   rather than in normative text", while §14.3 (lines 1310–1316) asserts `scripts/verify-stage-b-sandbox.py:453`,
   `scripts/stage-b-signed-controller.py:544`, `scripts/stage-b-build-app.sh:23` (and gate row 2 line 1278,
   `stage-b-build-app.sh:11`). Arguable rather than clear-cut: §14.3 attributes every figure to a named base
   ("this revision's spec-writing base `c25be902…`"), so it does not present them as un-dated current facts.
   Recorded for the next turn.
2. **Pre-existing "enforced" wording** (§5.2 line 454 "none is described as enforced anywhere in this
   document" vs lines 781/1049/1082 "`P16` enforces…", "`P25` enforces…", "`P13` enforces…"). Already recorded
   as non-material residue by the revision-5 certification; unchanged by this revision; the usages describe
   the predicates as the enforcement instruments, not as currently enforced.
3. **Pre-existing `§12.4` instrument citation** "(consumed by `P5a`, `P11`)" for
   `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` (line 1060). `P5a` binds the seal member byte-exactly and
   `P11` binds post-build derived values to `identity.json`; the identity's *value* re-derivation is carried
   by §8.7 and gate row 21, which name no predicate. Pre-existing, not introduced here, not independently
   verdict-driving.
4. **Fixture measurement `NOT_OBSERVED`.** The preserved Stage-B fixture is absent from this lane worktree,
   so §8.3/§8.4/§8.5 `MEASURED` figures (including −4/−6 all-zero and the B1 constant) could not be
   independently re-read. The textual logic depending on them is internally consistent and fail-closed.

---

## 7. Envelope

```
CV6_4_VERDICT                 = CV6_4_BLOCKED
FREEZE_COMMIT                 = 70ed8b67437a562d4fbe57193b1e3929822c6db6
SPEC_BLOB                     = 93f334a07625a6ef74082c7c14b2ea156d36e969
SPEC_SHA256                   = d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
SPEC_LINES                    = 1501
R6_B1                         = CONFIRMED_CLOSED
R6_B2                         = NOT_CLOSED
R6_B3                         = CONFIRMED_CLOSED
R6_B4                         = CONFIRMED_CLOSED
MB_C1                         = CONFIRMED_CLOSED
FV2_B1                        = CONFIRMED_CLOSED
NEW_ARCHITECTURAL_BLOCKERS    = NONE
MATERIAL_BLOCKERS             = 1 — newly added §3.3 "Authority citation form" universal
                                (lines 249–251) is a false universal about §3.3 authority cells because
                                the table authorities at lines 262 and 270 cite no stable identity, and it
                                contradicts §1.1 F's own prohibition (lines 86–88); same FALSE_CLAIM
                                species as the revision-5 material blocker CV4-BLK-2/CV3-F1, relocated
                                rather than closed.
EFFECTIVE_MODEL               = deepseek-flash / reasoning high — observed in this lane's own DSH session
                                transcript (DSH_SESSION_ID f62674b0-7581-4c32-bba0-7f53aca6656a:
                                `"model":"deepseek-flash"`, `"reasoningEffort":"high"`); matches the
                                declared contract; no self-escalation.
```

Verdict: **`CV6_4_BLOCKED`.** The architecture is not falsified, both revision-5 material families
(`MB-C1`, `FV2-B1`) and three of the four named residuals (`R6-B1`, `R6-B3`, `R6-B4`) are genuinely closed,
and no architectural regression, orphan, unsatisfiable predicate, producer-selectable branch, or
instrumentation fraud was found. Certification nonetheless fails because `R6-B2`'s false-universal defect
survives in newly added §3.3 text and contradicts §1.1 F.
