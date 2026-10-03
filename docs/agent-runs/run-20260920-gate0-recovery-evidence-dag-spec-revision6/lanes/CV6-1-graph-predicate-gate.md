# CV6-1 — Graph / Predicate / Gate Certification Memo (REVIEW_ONLY)

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision6`
**Lane:** `CV6-1-graph-predicate-gate`
**Worktree:** `<lane-root>/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/CV6-1-graph-predicate-gate`
**Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/CV6-1-graph-predicate-gate`
**Write mode:** `REVIEW_ONLY` — exactly one file written (this memo).
**Freeze commit (subject):** `70ed8b67437a562d4fbe57193b1e3929822c6db6`
**Subject:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
**Model contract:** `deepseek-flash` / reasoning `high`. No nested delegation was performed.
**Base:** worktree `HEAD` == freeze commit at lane start; worktree clean before writing.

```
$ git -C <worktree> rev-parse HEAD
70ed8b67437a562d4fbe57193b1e3929822c6db6
$ git -C <worktree> branch --show-current
agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/CV6-1-graph-predicate-gate
$ git -C <worktree> status --short        # (no output: clean)
```

This lane trusts no prior memo, no parent statement, and not the document's own §3.3 echo
table. Every count below was re-derived by a purpose-written read-only parser over the frozen
bytes extracted with `git cat-file -p 70ed8b67:<spec>`.

---

## 1. Freeze identity (independent)

```
$ git -C <worktree> rev-parse 70ed8b67437a562d4fbe57193b1e3929822c6db6
70ed8b67437a562d4fbe57193b1e3929822c6db6
$ git -C <worktree> rev-parse 70ed8b67437a562d4fbe57193b1e3929822c6db6:<spec>
93f334a07625a6ef74082c7c14b2ea156d36e969
$ git -C <worktree> cat-file -p 70ed8b67:<spec> | git hash-object --stdin
93f334a07625a6ef74082c7c14b2ea156d36e969
$ git -C <worktree> cat-file -p 70ed8b67:<spec> | shasum -a 256
d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f  -
$ git -C <worktree> cat-file -p 70ed8b67:<spec> | wc -l
    1501
$ git -C <worktree> cat-file -p 70ed8b67:<spec> | wc -c
  143785
$ shasum -a 256 <worktree>/<spec>          # worktree copy identical to freeze blob
d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
```

| Value | Observed |
|---|---|
| FREEZE_COMMIT | `70ed8b67437a562d4fbe57193b1e3929822c6db6` |
| SPEC_BLOB | `93f334a07625a6ef74082c7c14b2ea156d36e969` |
| SPEC_SHA256 | `d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f` |
| SPEC_LINES | `1501` |
| SPEC_BYTES | `143785` |

**Commit-message claim check.** The commit message is a single subject line:

```
gate0(spec-r6): revision-6 spec-representation remediation - spec freeze
```

It makes **no** blob / sha256 / line-count claim, so there is nothing for those four values to
contradict. The commit's `%B` carries no body and no trailers; the raw object carries no notes.

**Additional identity claims inside the frozen text (independently checked, all TRUE).**

```
$ git -C <worktree> rev-parse 4addd9c2
4addd9c26fa98a7fbb544a44d541967c084a3b42         # §1.1 B predecessor commit  ✔
$ git -C <worktree> rev-parse 4addd9c2:<spec>
c35416c9d6b67418a18cfd504d3307f998dabd74         # §1.1 B predecessor blob    ✔
$ git -C <worktree> cat-file -p 4addd9c2:<spec> | shasum -a 256
ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92
$ git -C <worktree> rev-parse main ; git -C <worktree> rev-parse origin/main
e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b         # §1 "Canonical main" claim   ✔
```

§1 immutable-authority blobs (the `V-21` subject set), all resolved at the freeze commit and all
matching §1:

| §1 authority | §1 declared blob | `git rev-parse 70ed8b67:<path>` |
|---|---|---|
| `CANONICAL_CONTRACTS.md` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` ✔ |
| C² rev-6 design | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` ✔ |
| rev-9 plan | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` ✔ |
| historical recovery design | `1454b4649872905ef49d12191ddfaf6e96d0481d` | `1454b4649872905ef49d12191ddfaf6e96d0481d` ✔ |
| §7.2 design-ruling authority path | (resolves) | `8259d48aac1bac40878a5288fc70e95f353431ac` ✔ |
| §1.1 D durable source for r5 | (exists) | `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/certification-closeout.md` ✔ |

**Self-identity claim.** §1 states "Revision-6 self-identity is deliberately absent from this
file" and that its identity home is the r6 ledger + closeout. Verified: `git ls-tree -r
70ed8b67 | grep revision6` returns **no** paths — the r6 run directory does not exist at the
freeze commit, consistent with "recorded forward only".

**One honest observation on the predecessor (not an r6 defect).** The r5 *blob*
(`c35416c9…`) still carried the H1 label `REVISION 4`; r6 correctly identifies r5 by *blob* and
*commit* in §1.1 and does not claim r5's file title. r6's own H1 is `REVISION 6`. No false
identity claim was found.

---

## 2. Method

Two read-only tools were written by this lane (in `/tmp`, outside the repository):

* `/tmp/cv61_parse.py` — markdown-table parser + **192** assertions over the frozen bytes;
* `/tmp/cv61_secdiff.py` / `cv61_secdiff2.py` — section-level SHA comparison of the r5
  predecessor blob against the r6 freeze blob, for the "regression of the unchanged" duty.

Neither tool writes to the repository, executes a build, invokes `codesign`, or touches the
network. Result: **192 checks — 192 PASS, 0 FAIL.**

```
total checks: 192  pass: 192  fail: 0
```

Full transcript: `/tmp/cv61_out4.txt` (this lane's working log; not a repository artifact).

---

## 3. Full regression over the frozen text (mechanical)

### 3.1 `TABLE-NODES` (§3.1) — 12 rows, every node names ≥1 consumer

Row count **12** (echo 12 ✔). Consumers parsed from the `Named consumer(s)` cell:

| node | named consumers | consumer present |
|---|---|---|
| `S0` | `S7`, `S10` | ✔ |
| `S1` | `S2`, `S7`, `S11`, `S12` | ✔ |
| `S2` | `S7`, `S9`, `S11`, `S12` | ✔ |
| `S3` | `S7`, `S11` | ✔ |
| `S4` | `S7`, `S11` | ✔ |
| `S7` | `S9`, `S13`, `S10` | ✔ |
| `S9` | `S8`, `S11`, `S13`, `S10` | ✔ |
| `S8` | `S11`, `S12`, `S13` | ✔ |
| `S11` | `S10`, `S12`, `S13` | ✔ |
| `S12` | `S10`, `S13` | ✔ |
| `S10` | `S13` | ✔ |
| `S13` | prose: `the tracked run ledger and later audits (by path)` | ✔ (see below) |

`S13` names no `S`-id; §3.1 explicitly carves this out: *"for the terminal retention surface
`S13` those consumers are the tracked run ledger and later audits, resolved by path."* The cell
is non-empty and names two consumers, so `V-12`'s "every §3.1 node names ≥1 consumer" holds for
all 12 rows. Node ids are unique.

### 3.2 `TABLE-STAGES` (§4.1) and sub-stages (§4.2)

* §4.1 rows = **9** → `N0 … N8`, unique and contiguous (echo 9 ✔).
* §4.2 rows = **5** → `N4a, N4b, N6a, N6b, N6c` (echo 5 ✔).
* §3.2 declares **no** conditional node (echo `Conditional nodes = 0` ✔).

### 3.3 `TABLE-EDGES` (§4.4) — 28 rows

| check | result |
|---|---|
| row count == 28 (echo ✔) | **28** ✔ |
| numbering sequential 1..28 | ✔ |
| rank violations `CONSUMER_RANK > CONSUMED_RANK` | **0** ✔ |
| self-edges `CONSUMER == CONSUMED` | **0** ✔ |
| duplicate ordered pairs | **0** ✔ |
| every rank value used declared in §4.3 | **0 undeclared** ✔ |
| both rank cells == that node's §3.1 rank | **0 mismatches** ✔ |
| every `CHECK` cell == `PASS` | ✔ |

Edge-type census: `RECORDS_DIGEST` 11, `CONTAINS_BYTES` 5, `NAMES_COMMIT` 5, `RENDERS_FROM` 2,
`PARENT_OF` 2, `RECORDS_IDENTITY` 2, `DERIVES_FROM` 1.

### 3.4 `TABLE-NONEDGES` (§4.5) — declared set == mechanical equal-rank set

§4.3 rank map (parsed from prose): `0:{S0} 1:{S1,S3,S4} 2:{S2} 3:{S7} 4:{S9} 5:{S8} 6:{S11}
7:{S12} 8:{S10} 9:{S13}` — 10 distinct groups, contiguous 0..9 (echo 10 ✔).

Mechanically enumerated equal-rank pairs = `{(S1,S3),(S1,S4),(S3,S4)}`.
Declared `TABLE-NONEDGES` pairs = `{(S1,S3),(S1,S4),(S3,S4)}`.
→ **set equality ✔, cardinalities agree 3 == 3 ✔**; `RANK` cells match §4.3 ✔; no declared
non-edge appears as an edge in either direction ✔.

### 3.5 `TABLE-PREDICATES` (§5.2) ↔ `TABLE-CODES` (§13.1)

* §5.2 rows = **29** (echo 29 ✔). Ids present: `P1,P2,P3a,P3b,P4,P5a,P5b,P6…P17,P18a,P18b,P18c,
  P19…P25` — unique; there is **no** plain `P3`/`P5`/`P18`, and no dangling plain-token reference
  exists anywhere in the document. The §3.3 echo's sub-identifier arithmetic
  `25 − 3 + 2 + 2 + 3 = 29` is confirmed.
* Every §5.2 row is `MACHINE_REQUIRES_TIER1`; **no** §5.2 row is `MACHINE_AVAILABLE_NOW`; no
  other label appears.
* §13.1 rows = **29** (echo 29 ✔); code tokens unique (**0 duplicates** ✔); every row's
  `One semantic condition` / `Evaluated at` / `Reachable because` / `Resulting branch` cells
  non-empty (**0 empty** ✔).
* **Bijection:** each predicate names exactly one code (0 predicates with ≠1 code); 0 orphan
  predicate codes (every code named by a predicate); 0 many-to-one; 0 unused codes; cardinality
  29 ↔ 29 ↔ 29 ↔ 29. ✔
* Every failure code named in `TABLE-STAGES`'s "Fails closed on" column is defined in
  `TABLE-CODES` (0 unknown). Every failure code named in a `TABLE-TIER1-GATE` "Expected" cell is
  defined in `TABLE-CODES` (the only non-code token is the verifier-derived constant
  `MEASUREMENT_ONLY_DIGEST_KEYS`). ✔
* §13.1's revision-2 bookkeeping was re-derived against the actual revision-2 blob
  (`01d47944:<spec>` = `1c0bc3e95ceee06935f35fae407ea01389ca9550`, 1099 lines):
  rev2 `TABLE-CODES` = **33** rows; removed = **exactly 11** (the 11 named `OWNER_RULING_*` /
  `SUPERSESSION_DELTA_INVALID`, no extras, none missing); added = **exactly 7** (the 7 named, no
  extras, none missing). `33 − 11 + 7 = 29` == the r6 row count. ✔

### 3.6 `P22` / `P23` non-recursion

* `P22` domain: *"every capability row 1–18 of that table"* — capability rows are exactly
  1–18 (18 rows); `P22` is named by **exactly row 19** (the aggregate row) and by no other row.
* `P23` is named by **exactly row 20**, the single closure row, and by no capability row.
* `P23`'s text excludes itself: *"Every `MACHINE_REQUIRES_TIER1` predicate of `TABLE-PREDICATES`
  **other than the coverage predicate `P23` itself** is named by at least one
  `TABLE-TIER1-GATE` row … the domain therefore excludes `P23` so that the coverage predicate is
  never its own coverage obligation."*
* Every `MACHINE_REQUIRES_TIER1` predicate other than `P23` **is** named by ≥1 `TABLE-TIER1-GATE`
  row; with `P22`←row 19 and `P23`←row 20, all 29 predicates are named by some row (§14.2's
  *"All 29 predicates … are named by some row of this table"* holds). **Non-recursive ✔.**

### 3.7 `TABLE-TIER1-GATE` (§14.2) — 21 rows, four row kinds, row 21 names no predicate

Row count **21** (echo 21 ✔); numbering 1..21 ✔. Row kinds (18 + 1 + 1 + 1 = 21):

| kind | rows | requirement |
|---|---|---|
| capability | 1–18 | each names ≥1 predicate id ✔ (0 empty) |
| aggregate | 19 | names `P22` only ✔ |
| closure | 20 | names `P23` ✔ |
| re-verification | 21 | names **no** predicate id, requirement is §8.7 / `I-9` ✔ |

Row 21's `Prerequisite` and `Machine check` cells contain zero predicate tokens, and its
prerequisite is `§8.7`. ✔

### 3.8 `TABLE-VERIFICATION-CHECKS` (§15) — 21 rows, `V-18` is exactly one row

Rows = **21** (echo 21 ✔); ids `V-1 … V-21` exact ✔. The token `V-18` occurs exactly twice in
the whole document: once as the row id of `TABLE-VERIFICATION-CHECKS` and once as §9.5's
reference to that row — therefore `V-18` is **exactly one row** ✔, class `DOCUMENT_CHECK` ✔.
`V-21` carries the single declared non-`DOCUMENT_CHECK`/non-`MACHINE_REQUIRES_TIER1` label,
`MACHINE_AVAILABLE_NOW` (with a parenthetical), as §15 declares. ✔

### 3.9 §3.3 declared echoes re-count against their named authority — all twelve

| quantity | declared | mechanically re-counted | `Checked by` | verdict |
|---|---|---|---|---|
| Nodes | 12 | 12 | `V-1` | ✔ |
| Conditional nodes | 0 | 0 (§3.2) | `V-2` | ✔ |
| Stages | 9 | 9 | `V-2` | ✔ |
| Sub-stages | 5 | 5 | `V-2` | ✔ |
| Rank groups | 10 | 10 | `V-3` | ✔ |
| Dependency edges | 28 | 28 | `V-4` | ✔ |
| Declared non-edges | 3 | 3 | `V-6` | ✔ |
| Predicates | 29 | 29 | `V-8` | ✔ |
| Distinct failure codes | 29 | 29 | `V-11` | ✔ |
| Verification checks | 21 | 21 | `V-13` | ✔ |
| Tier-1 gate rows | 21 | 21 | `V-14` | ✔ |
| Load-bearing machine-readable tables | 8 | 8 (§17 directory) | `V-15` | ✔ |

**12 / 12 echoes re-count correctly.**

### 3.10 §17 table directory

Rows = **8**, ids unique, and each stable id (`TABLE-NODES`, `TABLE-STAGES`, `TABLE-EDGES`,
`TABLE-NONEDGES`, `TABLE-PREDICATES`, `TABLE-CODES`, `TABLE-TIER1-GATE`,
`TABLE-VERIFICATION-CHECKS`) occurs in the document. ✔

### 3.11 §3.3 "authority is a table" universal (the r5 `MB-C1`-class trap) — re-attacked

§3.3 claims the authority *"is a table in this document for every row except the two whose
authority is a set declared in prose"*. Mechanically: 10 of 12 authority cells name a table
(8 stable ids + `the §4.2 sub-stage table` + `the table directory in §17`); exactly 2 name
prose sets (`§3.2`, `§4.3`). **The universal is TRUE** — the r5 false universal ("every
authority cell cites the stable identifier") was deleted by r6, not merely narrowed. ✔

---

## 4. Special-slot change — seven-slot disposition, P12 / P20 reachability

### 4.1 The seven-slot disposition exists and is explicit

§8.3 contains a **"Special-slot disposition — all seven entries"** block whose seven bullet
entries parse as:

| slot | disposition | retention mode |
|---|---|---|
| −1 | `BOUND_RETAINED_OBJECT` (`Info.plist`) | Mode A |
| −2 | `BOUND_ELIDED_MEASUREMENT` (`Requirements` blob) | Mode B |
| −3 | `BOUND_RETAINED_OBJECT` (`CodeResources`) | Mode A |
| −4 | `UNBOUND_SPECIAL_SLOT` — **MUST be all-zero**, binds **NO** object | outside A/B/`P20` |
| −5 | `BOUND_RETAINED_OBJECT` (`Entitlements` blob) | Mode A |
| −6 | `UNBOUND_SPECIAL_SLOT` — **MUST be all-zero**, binds **NO** object | outside A/B/`P20` |
| −7 | `BOUND_RETAINED_OBJECT` (`DER-Entitlements` blob) | Mode A |

Exactly seven entries; positions `−1…−7` complete and unique. ✔

The rule is stated **consistently at nine loci** (all verified): §5.2 `P12`, §8.2, §8.3, §8.7,
§9.5, §13.1's `SEAL_PROJECTION_ELISION_INVALID` condition, `TABLE-TIER1-GATE` row 11, row 21,
and §5.2 `P20`. `nSpecialSlots = 7` is declared. §8.3 adds: *"No new predicate id and no new
failure code is introduced for this rule."* Verified: no predicate id contains
`UNBOUND`/`SLOT`, and no failure code contains `UNBOUND`/`SPECIAL_SLOT`. ✔

### 4.2 Attack: can an HONEST generation satisfy `P12` given the new all-zero requirement?

**Result: yes, under the specification's own authoritative reading; residual risk is
scope-bounded and non-material (recorded in §7-A).**

* `P12`'s new clause is scoped: *"In the supported seal schema (`nSpecialSlots = 7`), the two
  unbound special slots −4 and −6 are additionally required to be all-zero entries carrying no
  object binding."* §8.3: *"for this schema, slots −4 and −6 are **required** to be all-zero
  unbound entries."*
* §8.3 records the schema state as `MEASURED` on the preserved local fixture: *"slot **−4 =
  `ALL_ZERO`** and slot **−6 = `ALL_ZERO`**, while −1, −2, −3, −5 and −7 are non-zero and each
  equals the `sha256` of exactly the pre-image named above."*
* The requirement is **independently checkable from retained bytes**: §8.3 row 5 retains the
  `CodeDirectory` byte-exact, and gate row 21 requires the auditor to *"read back the all-zero
  unbound-slot state of −4 and −6 from the retained `CodeDirectory`"*. So no unbound-evidence or
  `P20` dependency is created for the check.
* §8.3 explicitly declines the over-claim: *"**No universal Apple-platform meaning is claimed
  for −4 or −6.** The normative statement is scoped to **this** supported seal schema."* Non-zero
  is defined as *"outside the supported projection contract"* and fails closed through the
  pre-existing predicate/code. The fail direction is **safe**.
* Therefore an honest Generation-B build of the *supported schema* (same canonical signer, same
  rendered entitlement policy forced by `B1`) satisfies `P12`; a build that populates −4/−6 is
  by construction outside the supported contract and is refused, not silently accepted.

### 4.3 Attack: can an HONEST generation satisfy `P20` given −4/−6 are outside its domain? Strongest case that some OTHER recorded value now has no mode.

**Result: yes — the two-mode partition remains total over recorded evidence values under the
authoritative reading. The strongest surviving case is the phrase "the generation's
verifier-derived authority tuple" in §8.2; it is resolvable and non-material (§7-A).**

Domain construction: `P20` covers *"every digest, and every commit, tree or blob identity — "
recorded in `S8`, `S9`, `S11`, `S12`, `S10`*. Value-by-value assignment on an honest generation:

| recorded value (home) | mode / basis |
|---|---|
| bound slot digests −1/−3/−5/−7 (`identity.json` ∈ `S9`) | **A** — pre-images retained byte-exact in `B`'s tree, arm (a) |
| elision digest −2 = `requirements_blob_sha256` | **B** — closed 2-member set, `P12` binding, elided pre-image |
| `cms_signature_blob_sha256` | **B** — closed 2-member set, `P12` binding, elided pre-image |
| all-zero −4 / −6 entries (`identity.json`, retained `CodeDirectory`) | **outside domain** — structural slot state, binds no object; governed by `P12` |
| `B` commit SHA, `B` tree SHA (`S10`) | **A** — `COMMIT_OBJECT_REFERENCE`, arm (c) |
| member blob ids (`S10`) | **A** — through their projection path in `S13`'s tree, arm (a) |
| `S1…S4` digests (`S11`) | **A** — paths that existed at `S7`, arm (b) |
| `S7`, `S9` commit SHAs (`S11`; `S7` also in `identity.json`) | **A** — arm (c) |
| `S8` digest (`S11`, `S12`, `S10`) | **A** — `S8` retained byte-exact in `S13`, arm (a) |
| `S11`/`S12` digests (`S10`) | **A** — arm (a) |
| `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` (`identity.json`) | **A** — `CodeDirectory` retained byte-exact (§8.3 row 5) |
| `base_controller_commit`, `applicable_spec_blob`, `applicable_plan_blob` (`identity.json`) | **A** — arms (c)/(b) |
| `design_record_blob`, `P17` design-record digest | **exempt** — §9.5 Exemption: arm (d), *"outside this rule's pre-image-resolution requirement"* |
| CMS `signingTime`, certificate chain | **outside domain** — *"neither is recorded as a digest value"* |
| `generation_identity` (hash) | **outside domain in the authoritative reading** — recorded only in `S3` (§7.3), and `S3` is not a `P20` artifact; `S8`'s §8.2 enumeration names the **§7.2** five-term tuple, which excludes it |

The **strongest case for a mode-less value** is `generation_identity *if*** a reader takes
§8.2's *"the generation's verifier-derived authority tuple"* to mean `S3`'s full §7.3 echo set
(which includes `generation_identity`) rather than the §7.2 table. Under that mis-reading, a
hash with no single retained pre-image, absent from `MEASUREMENT_ONLY_DIGEST_KEYS`, would fail
`P20` on an honest generation. §7.2 is itself titled **"The verifier-derived authority tuple"**
and enumerates exactly five terms (`base_controller_commit`, `applicable_spec_blob`,
`applicable_plan_blob`, `design_record_blob`, `generation_ordinal`), and `generation_identity`
is defined by `P2` *outside* that table; the authoritative reading therefore excludes it. This
is an ambiguity, not a structural gap.

The −4/−6 carve-out cannot be used to smuggle a real evidence value out of `P20`: the carve-out
selects only entries that `P12` **requires to be all-zero**, and a non-zero entry fails closed
under `SEAL_PROJECTION_ELISION_INVALID`. Carve-out subset ⊆ `P12`-governed set. **No escape. ✔**

### 4.4 Attack: is `EVIDENCE_NOT_RETAINED` still reachable ONLY for genuinely bad generations?

**Result: yes, subject to the §7-A ambiguity.**

* Bad-generation reachability is preserved and named in §13.1: *"a scratch-only home, a missing
  required digest, and a foreign or mislabelled digest are each constructible, and each satisfies
  neither mode"*; Mode B additionally refuses a value with a retained pre-image, or outside the
  closed two-member set, or without its `P12` elision binding. ✔
* No honest value is left modelless under the §7.2 reading (§4.3 table). The only residual is the
  `generation_identity` reading ambiguity (§7-A), which does **not** arise if §8.2 is read against
  §7.2 as its title requires.
* The new carve-out does not weaken bad-generation detection: the −4/−6 exemption is predicated
  on all-zero, which is enforced by `P12`.

### 4.5 Attack: does the `P12` change break the `P12`↔`SEAL_PROJECTION_ELISION_INVALID` bijection or gate row 11/21 coverage?

**Result: no. ✔**

* `P12`'s code cell is still exactly `SEAL_PROJECTION_ELISION_INVALID`; that code is named by
  exactly one predicate and appears as exactly one `TABLE-CODES` row; §13.1's condition cell was
  extended to include the non-zero −4/−6 case, consistent with `P12`'s new text; `TABLE-CODES`
  is still 29 rows. No new predicate id and no new failure code were introduced (verified).
* Gate row 11 still names `P12` (and `P13`) and its `Machine check` now adds *"require the unbound
  special slots −4 and −6 to be all-zero"*; row 11 remains a capability row inside `P22`'s domain.
* Gate row 21 remains the re-verification row, names **no** predicate, and now reads back the
  −4/−6 state. `P23`'s coverage of `P12` is therefore unchanged and row 21 remains outside
  `P22`'s capability domain, so **no recursion was introduced**.

---

## 5. Regression of the unchanged

Section-level SHA256 comparison of the r5 predecessor blob (`c35416c9…`) against the r6 freeze
blob (`93f334a0…`), splitting on `##`/`###` heading numbers:

**Byte-identical (55 sections), including every section the contract requires unchanged:**

`§1.2`, `§2`, `§2.1`, `§2.2` (all `DR-*`), `§2.3`, `§3`, `§3.1`, `§3.2`, `§4`, `§4.1`, `§4.2`,
`§4.3`, `§4.4`, `§4.5`, `§4.6`, `§5`, `§5.1`, `§6`, `§7`, `§7.1`, `§7.2`, `§7.3`, `§7.4`,
`§8`, `§8.1`, **`§8.4`**, **`§8.5`**, `§8.6`, `§9`, `§9.1`, `§9.2`, `§9.3`, `§9.4`, `§9.6`,
`§9.7`, `§10`, `§10.1`, **`§10.2`**, `§10.3`, `§10.4`, `§11`, `§12`, `§12.1`–`§12.6`, `§13`,
`§13.2`, `§14`, `§14.1`, `§14.4`, `§16`, `§16.1`, `§16.2`.

**Changed (as intended by the r6 remediation):** preamble + `§1` + `§1.1` (revision identity /
history policy), `§3.3` (added "Authority citation form" paragraph *only* — the echo table
itself is unchanged), `§5.2` (`P12`, `P20` **only**), `§8.2`, `§8.3`, `§8.7`, `§9.5`, `§10.5`,
`§13.1` (`SEAL_PROJECTION_ELISION_INVALID` row + vocabulary bookkeeping wording), `§14.2`
(rows 11 and 21 **only**), `§14.3` (spec-writing base rebase to `c25be902…`), `§15` (`V-18`
**only**), `§17`.

Targeted confirmations:

| required-unchanged item | evidence |
|---|---|
| **A′ unchanged** | `§2`/`§2.1`/`§2.2`/`§2.3` byte-identical; `**Selected architecture:** **A′**` and *"absorbed by the existing node `S9`"* present in both blobs; no `A″` token anywhere |
| **B1 constant unchanged** | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` present verbatim in `§8.4` and `§10.2`; `§8.4` (3540 chars), `§8.5` (887), `§10.2` (892) byte-identical |
| **§8.4 / §8.5 / §10.2 semantics** | byte-identical; exact-byte retention, `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` (`7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc`), and the shape-vs-provenance limit all present |
| **`S8` exact-byte retention** | `P8` byte-identical; `§8.4` byte-identical (768-byte slice, payload-to-`S8` transformation still `NON_LOAD_BEARING`) |
| **`S7`/`S9`/`S13` topology** | `§9.1`/`§9.6` byte-identical; `parent(S9) = S7`, `parent(S13) = S9`, pure-addition descendant, self-identity forward-only all present in both; `V-16` row byte-identical |
| **`P22`/`P23` unchanged apart from rows 11/21** | `P22` row SHA8 `ea08e65a` and `P23` row SHA8 `dfe36070` **identical** r5→r6; the only `§14.2` delta is row 11 (adds the −4/−6 all-zero requirement) and row 21 (adds the read-back) |
| **Privacy `§12.1`–`§12.6`** | byte-identical |
| **`P22`/`P23` non-recursion** | unchanged (see §3.6) |
| **No change outside the frozen spec** | `git diff --name-only 4addd9c2 70ed8b67` touches only the spec path |

---

## 6. Observable model / reasoning

```
$ python3 -c "import json; d=json.load(open('<user-home>/.dsh/storages/session_projcache/sessions/981adce0-76ce-433a-b50f-df9a32cf1dc7.json')); print(d['record']['rows']['modelSelection']['val']['lastUsed'])"
{'provider': 'deepseek-official', 'model': 'deepseek-flash', 'reasoningEffort': 'high'}
```

**EFFECTIVE_MODEL = `deepseek-flash` / reasoning `high` / provider `deepseek-official`** —
observed in this session's own DSH session-metadata row `record.rows.modelSelection.val.lastUsed`,
matching the spawn contract. No self-escalation occurred and no subagent was spawned.

---

## 7. Non-blocking observations (adversarial residue, no verdict effect)

**A. `§8.2` "authority tuple" phrase can be mis-read as including `generation_identity`.**
§8.2 (frozen line 559): *"the generation's verifier-derived authority tuple"*. §7.3 (line 515)
lists `generation_identity` among the values `S3` echoes. §7.2 (lines 500–506) is titled
*"The verifier-derived authority tuple"* and enumerates exactly five terms that exclude
`generation_identity`. Under the authoritative §7.2 reading there is no mode-less value; under a
loose reading a `generation_identity` recorded in `identity.json` would satisfy neither `P20`
mode. Non-material because `§8.2`'s phrase refers to the named §7.2 table and `S3` is not a
`P20` artifact; recommended (future revision, not this lane) to qualify the §8.2 phrase with
"of §7.2".

**B. `TABLE-TIER1-GATE` row 16's universal is broader than `§9.5`'s arm-(d) Exemption.**
Row 16 `Expected` (line 1292): *"**every value outside `MEASUREMENT_ONLY_DIGEST_KEYS` resolves as
a retained object**"*. §9.5's Exemption (lines 873–875): *"Both the
`AUTHORITY_DESIGN_RECORD_REFERENCE` of §9.4 **and** the digest of the design record's bytes
recorded by `P17` in `S10` and `S11` are outside this rule's pre-image-resolution requirement."*
The `P17` digest is outside `MEASUREMENT_ONLY_DIGEST_KEYS` yet is not required to resolve as a
retained object, so row 16's rendering is over-broad. `P20`'s own cell does **not** contain the
universal; `P20` holds via the Exemption. This is pre-existing (byte-identical to r5, where the
r5 closeout already recorded it as non-material residue `CV1-B`), unchanged by r6, and outside
r6's change scope. Non-material: it cannot make an honest generation fail and cannot let one
pass.

**C. `§17`'s `TABLE-STAGES` denotation residue.** §17 (line 1471) describes `TABLE-STAGES` as
*"the stage table and the sub-stage table"*, while `§3.3` cites it for `Stages` and cites *"the
§4.2 sub-stage table"* for `Sub-stages`. Pre-existing (r5 residue `CV3-F1b`), non-material: the
authority is still a table and `V-2` re-counts both.

**D. `P12`'s honest-generation satisfiability rests on one `MEASURED` fixture.** The preserved
local Stage-B fixture `.stage-b-build/StageBSandboxRunner.app` is **absent** from this lane
worktree (it is local/untracked; `ls .stage-b-build` → `No such file or directory`; no tracked
`stage-b-build` path exists). The −4/−6 `ALL_ZERO` measurement could therefore **not** be
independently re-measured in this lane, and this lane deliberately performed no `codesign`
invocation and did not read the main checkout. The requirement is scoped to the supported seal
schema and fails closed on non-zero, so this is a residual evidentiary breadth limit — not a
defect — recorded here rather than silently accepted.

---

## 8. Envelope

```
CV6_1_VERDICT = CV6_1_CERTIFIED
FREEZE_COMMIT = 70ed8b67437a562d4fbe57193b1e3929822c6db6
SPEC_BLOB     = 93f334a07625a6ef74082c7c14b2ea156d36e969
SPEC_SHA256   = d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
SPEC_LINES    = 1501
MATERIAL_BLOCKERS = NONE
EFFECTIVE_MODEL = deepseek-flash / reasoning high / provider deepseek-official
```

**Basis.** 192/192 independent mechanical checks pass; all twelve §3.3 echoes re-count; the
predicate↔code bijection is 29↔29 with zero orphans/many-to-one/duplicates; `TABLE-EDGES` has
zero rank violations, zero self-edges and zero duplicate ordered pairs; `TABLE-NONEDGES` equals
the mechanically enumerated equal-rank set; `P22`/`P23` are non-recursive and their rows are
byte-identical to the predecessor; the seven-slot disposition is present, exhaustive and
consistent at nine loci; `−4/−6` cannot make an honest generation fail `P12`/`P20` under the
specification's authoritative reading nor escape `P20`; `EVIDENCE_NOT_RETAINED` remains reachable
only for genuinely bad conditions; the `P12` bijection and gate rows 11/21 are intact; and every
required-unchanged section (`A′`, `B1`, `§8.4`, `§8.5`, `§10.2`, `S8` retention, `S7`/`S9`/`S13`
topology, `P22`/`P23`) is byte-identical to the revision-5 predecessor blob. Four non-blocking
observations are recorded in §7; none is a material blocker.

**Limits of this lane.** `REVIEW_ONLY`; static/document inspection only. No build, signing,
`codesign`, live probe, network, dependency install, model download, or protected-media access.
The `MEASURED` fixture constants were not re-measured (fixture absent; §7-D). This memo
certifies the frozen text's graph/predicate/gate representation, not any runtime behavior.
