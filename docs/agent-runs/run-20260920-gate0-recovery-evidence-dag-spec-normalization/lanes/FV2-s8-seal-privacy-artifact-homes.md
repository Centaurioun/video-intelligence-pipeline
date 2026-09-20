# FV2 — final-review certifier lane — `S8` / seal / privacy / artifact homes — Lane Memo

## 0. Header

| Item | Value |
|---|---|
| Lane | `FV2` |
| Frozen base SHA | `95547c7c1432e38bc9105d0f0d2ec3d1d154167f` |
| Branch | `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/FV2` |
| Subject | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| Verified subject identity | blob `155c981e849fd09525917e09b3e0c0592408923b`; sha256 `9e3ec6feebaf4b2ec0c0c3487b725a916bddaaad2ca2407d6b9ec35e73668c52`; **1306** lines |
| Mode | `REVIEW_ONLY` |
| Effective model / reasoning (observed from this session's own descriptor) | `deepseek-flash` / `high` |

**`REVIEW_ONLY` statement.** This lane is `REVIEW_ONLY`. Exactly one file was written — this memo.
No other repository file was created, modified, renamed or deleted; the frozen subject was **not** edited.
The only git write commands executed were `git add` and `git commit` of this one memo on this lane branch.
Nothing was pushed. No child/subagent was spawned. The preserved Stage-B fixture
`.stage-b-build/StageBSandboxRunner.app` (and its sidecars) was read **read-only** by a local byte parser;
it was **not** built, signed, mutated, launched, or passed to `codesign`.

**Subject identity, re-derived (`REVIEW_ONLY`, read-only commands).**

```
$ cd /tmp/g0norm/FV2 && git rev-parse HEAD
95547c7c1432e38bc9105d0f0d2ec3d1d154167f
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/FV2
$ git rev-parse HEAD:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
155c981e849fd09525917e09b3e0c0592408923b
$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
155c981e849fd09525917e09b3e0c0592408923b
$ shasum -a 256 docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
9e3ec6feebaf4b2ec0c0c3487b725a916bddaaad2ca2407d6b9ec35e73668c52
$ wc -l docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
1306
```

All three frozen identities (`FROZEN_SPEC_BLOB`, `FROZEN_SPEC_SHA256`, `FROZEN_SPEC_LINES`) match, and
`git status --porcelain` is empty. The fixture is **not** present in this worktree; it exists at the
controller worktree path `<controller-worktree>/.stage-b-build/` and was read there read-only.

**Effective model / reasoning, observed.** `~/.dsh/settings.yaml` declares
`agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}`.
The decompressed session descriptor for `$DSH_SESSION_ID` (`9511a624-…`) contains
`"model":"deepseek-flash"` ×37 and `"reasoningEffort":"high"` ×1; no `off`/`low`/`max` value observed.
Matches the assigned `deepseek-flash` / reasoning `high`.

**Normalization context (repository evidence, read-only).** The frozen base commit is
`gate0(spec): revision 4 normalization - stable table ids, single-home derived facts, MB-A..MB-H closure,
META-2 forward correction`. Its predecessor revision is `6b4ee264`; the `git diff 6b4ee264 95547c7c` of the
subject is 182 insertions / 127 deletions. Several findings below are **introduced or left by that
normalization**, identified by re-deriving against `6b4ee264` — never by trusting its prose.

---

## 1. Ordered findings

### FV2-1 — `MB-G` is not closed: §3.1 re-asserts the phantom `S9 ⟸ S2` `RECORDS_DIGEST` digest home

* **ID:** `FV2-1`
* **SEVERITY:** **BLOCKING**
* **DEFECT:** §3.1's single-valued digest-home paragraph types the `S9 ⟸ S2` relation as
  `RECORDS_DIGEST`, while `TABLE-EDGES` — declared in §4.4 as *the sole graph of record* — types row 8 as
  `RECORDS_IDENTITY`. No declared field of the seal's `identity.json` carries an `S2` digest, so a
  `RECORDS_DIGEST` `S9 ⟸ S2` edge is a **claimed digest home that resolves to nothing** under
  §9.5/`P20` — the exact defect `MB-G`/NR2-4a was raised to remove. The normalization changed
  `TABLE-EDGES` row 8 from `RECORDS_DIGEST` to `RECORDS_IDENTITY` (and the `S2` cell) but left the
  **new** §3.1 paragraph's prose on the old typing, so the frozen candidate simultaneously denies
  (table) and asserts (prose) the phantom edge, and the paragraph's own "only digest home" rule cites an
  edge the graph of record does not carry.
* **LOCATION:** §3.1 line **177**; contradicting graph of record §4.4 row 8 line **292**; seal field
  enumeration §8.2 line **504**; §8.4 lines **579–582**; §9.5 lines **705–708**; `P20` line **388**.
* **EVIDENCE (commands + observed output):**

  ```
  $ sed -n '174,179p' docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
  **Digest homes are single-valued.** `S1`…`S4` are pinned by the `S7` commit; the verifier computes their
  digests at `N5` and records them in `S11`, and **that is their only digest home**. `TABLE-EDGES` carries
  no `S10 ⟸ S2`/`S3`/`S4` edge, and the `N6c` permitted-record set does not admit them, so `S10` is **not** a
  digest home for any of `S1`…`S4`. The separate `S9 ⟸ S2` `RECORDS_DIGEST` edge and `S8 ⟸ S2`
  `RECORDS_IDENTITY` edge are **sealed-payload and identity bindings**, not digest homes. `S8`, `S9` and
  `S11`/`S12` are recorded in `S10`.

  $ sed -n '292p' docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
  | 8 | `S9` | `S2` | `RECORDS_IDENTITY` | 4 | 2 | PASS |

  $ git diff 6b4ee264 95547c7c -- docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md | grep -n 'RECORDS_IDENTITY'
  -| 8 | `S9` | `S2` | `RECORDS_DIGEST` | 4 | 2 | PASS |      (revision 3)
  +| 8 | `S9` | `S2` | `RECORDS_IDENTITY` | 4 | 2 | PASS |    (revision 4 / frozen)
  ```

  §8.4 lines 579–582 already state the precision that makes a `RECORDS_DIGEST` reading untenable:
  *"the slot's pre-image is the **811-byte blob**, not the 803-byte payload … the payload is bound
  **transitively**"*. §4.4's preamble (line 280) says *"this table **is** the sole graph of record"*.
  The prior lane that produced `MB-G` classified this exact phantom (`NR2-4a`, `BLOCKING: YES —
  a digest home that resolves to nothing is a retention-closure defect (P20/§9.5)`) and prescribed
  reclassifying edge 8 to `RECORDS_IDENTITY` **and** removing the `RECORDS_DIGEST` wording.
* **VERDICT:** **BLOCKING.** A normative paragraph denies the sole graph of record and re-asserts a
  digest home that resolves to nothing; `FROZEN_SPEC_BLOB` does not carry the `MB-G` closure it claims.

---

### FV2-2 — §14.2's capability-row claim is falsified by gate row 21, and the `S8`/`S9` re-measurement row is gated by nothing

* **ID:** `FV2-2`
* **SEVERITY:** **BLOCKING**
* **DEFECT:** §14.2 asserts *"Every **capability** row of this table names at least one predicate id of
  `TABLE-PREDICATES`; the single **aggregate** row (row 19) names `P22` and the single **closure** row
  (row 20) names `P23`."* Row **21** (`S9` later-re-measurement checks, §8.7) is neither the aggregate
  nor the closure row and names **no** predicate id, so the claim is false. Independently, `P22`'s
  declared domain is *"every capability row **1–18**"*, which conflicts with the §14.2 partition
  (capability = all rows except 19 and 20) and leaves row 21 — the `S8`/`S9` retained-byte
  re-measurement capability — outside the gate conjunction, named by no predicate, and checked by no
  verification row (`V-10` and `P23` check predicate→row coverage only). A generation that satisfied
  rows 1–18 but skipped row 21 would pass `P22` and `P23`, contradicting §14.2's own
  *"`GENERATION B MUST NOT EXECUTE` until every row exists and verifies."*
* **LOCATION:** §14.2 lines **1077–1079** (claim), row 21 line **1105**, `P22` line **390**,
  `P23` line **391**; §3.3 line **215** (declared gate-row echo **21**).
* **EVIDENCE (commands + observed output):**

  ```
  $ sed -n '1105p' docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
  | 21 | `S9` later-re-measurement checks (§8.7) | from `B`'s tree alone, recompute member digests, the
  CodeDirectory identity, the code slots, the special slots −1/−3/−5/−7 against the retained blobs, and
  re-measure the **retained exact `S8` bytes** and their digest | every re-derivable member matches with
  no `codesign` re-execution | NO |

  $ sed -n '390p' docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
  | **P22** | **Tier-1 gate (aggregate).** Every **prerequisite** row of `TABLE-TIER1-GATE` — that is,
  every capability row 1–18 of that table — exists and verifies. … |

  $ awk 'NR>=1083 && NR<=1105' docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md | grep -c -E '^\| [0-9]+ \|'
  23        # 21 data rows + 2 rows rendered from wrapped prose; the 21 rows are 1..21
  ```
  Rows 1–18 name predicates; row 19 names `P22`; row 20 names `P23`; row 21 names none. The
  normalization introduced row 19 (aggregate) and shifted the old row 20 to 21 without giving the
  shifted row a predicate or admitting it to `P22`'s domain.
* **VERDICT:** **BLOCKING.** A normative completeness claim over `TABLE-TIER1-GATE` is falsified by the
  table itself, and the `S8`/`S9` re-measurement capability is unguarded — the mirror image of the
  `RC-D`/`P23` defect class this revision claims to close.

---

### FV2-3 — `P7` binds B1 to §10.3, which contains no normative constant

* **ID:** `FV2-3`
* **SEVERITY:** NON-BLOCKING (documentation / broken cross-reference; value unambiguous)
* **DEFECT:** `P7` — a normative predicate row — says B1 *"equals the normative constant of **§10.3**"*.
  The constant is declared, once as authority, in **§10.2**; §10.3 is *"The supported owner-binding
  claim"* and contains no constant. The frozen normalization corrected the identical citation in
  §8.4's bullet 1 (`§10.3` → `§10.2`) but left `P7`'s.
* **LOCATION:** `P7` line **373**; constant-as-authority §10.2 line **772**; §10.3 heading line **782**;
  corrected counterpart §8.4 line **575**.
* **EVIDENCE:**

  ```
  $ grep -n '§10\.2\|§10\.3' docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
  373:| **P7** | **B1 byte-exact.** … equals the normative constant of §10.3. …
  575:   (§10.2), on the bytes as retained. …
  769:### 10.2 B1 model and the shape-versus-provenance limit
  782:### 10.3 The supported owner-binding claim
  ```
  Pre-existing: revision 3's `P7` already read `§10.3` while §10.2 was already the B1 section. The
  dangling pointer does not make B1 parameterizable — the constant string occurs exactly twice (lines
  568, 772), exactly one site declares it normative authority, and no declared field can supply,
  override or disable it.
* **VERDICT:** NON-BLOCKING comment; should still be fixed in the same pass (a normative predicate
  should cite the home of the value it evaluates).

---

### FV2-4 — §3.1's "only digest home" enumeration omits the `S12 ⟸ S2` `RECORDS_DIGEST` mirror

* **ID:** `FV2-4`
* **SEVERITY:** NON-BLOCKING (imprecision; the rule's operative content holds)
* **DEFECT:** §3.1 states `S1`…`S4`'s `S11` record *"is their only digest home"* and enumerates exactly
  two carve-outs — `S10` (not a home) and the `S9 ⟸ S2` / `S8 ⟸ S2` bindings (not homes). It does not
  address `TABLE-EDGES` row 19 `S12 ⟸ S2 RECORDS_DIGEST` or §4.2 `N6b`'s permitted set
  (*may record `S1`, `S2`, `S8`, `S11`*), which together let `S12` record `S2`'s digest. Read literally,
  `S2` therefore has two recorded digest locations and the "single-valued" rule is falsified; read with
  the paragraph's own binding/home distinction, row 19 is another binding and the rule holds. The frozen
  text does not say which, so the rule is not reconciled with two of its own mirrors.
* **LOCATION:** §3.1 line **175** (and cell lines 162–165); §4.4 row 19 line **303**; §4.2 `N6b`
  line **248**.
* **EVIDENCE:**

  ```
  $ grep -n 'only digest home\|RECORDS_DIGEST' docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
  175:digests at `N5` and records them in `S11`, and **that is their only digest home**.
  303:| 19 | `S12` | `S2` | `RECORDS_DIGEST` | 7 | 2 | PASS |
  $ sed -n '248p' docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
  | `N6b` | `S12` `REPRODUCIBILITY_ATTESTATION` | may record `S1`, `S2`, `S8`, `S11`; **must not** record `S10` |
  ```
  The other mirrors are consistent and were re-derived: `TABLE-NODES` cells for `S1`…`S4` all read
  *"digest recorded in `S11`"*; `N6a` permits `S1`…`S4` and `N6c` excludes them; `P18c` (line 386) binds
  the anchored-input digests to `S11`; §9.5, §9.6 and §3.1's `S9` cell are consistent.
* **VERDICT:** NON-BLOCKING comment; recommend one scoping clause naming the `S12 ⟸ S2` recording as a
  binding rather than a second home.

---

### FV2-5 — §9.5's retention domain is not scoped against §8.7's `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` class

* **ID:** `FV2-5`
* **SEVERITY:** NON-BLOCKING (reconcilable scoping gap, but the only place a recorded digest has no
  retained pre-image)
* **DEFECT:** §9.5 requires *"Every digest recorded in this generation's own artifacts (`S8`, `S9`,
  `S11`, `S12`, `S10`)"* to resolve to a retained home by arm (a)/(b)/(c); the only stated exemptions are
  `COMMIT_OBJECT_REFERENCE` values and the §2.2 design record. `S9`'s `identity.json` records the
  **elided** `Requirements` and `CMS-Signature` digests (§8.2 line 504), and §8.7 declares those bytes
  gone and re-checkable *"as recorded values only"*. On a literal reading the two elided-member digests
  resolve to no retained home and `P20`/`EVIDENCE_NOT_RETAINED` fires on an honest generation,
  contradicting §8.7's deliberate retention of them as seal-time measurements. (The `Requirements` digest
  is at least re-anchored to the retained `CodeDirectory` slot −2; the `CMS-Signature` digest is recorded
  only in `identity.json`.)
* **LOCATION:** §9.5 lines **705–708**; §8.7 lines **636–639** and class table line **648**; §8.2
  line **504**; `P12` line **378**; `P20` line **388**.
* **EVIDENCE:**

  ```
  $ sed -n '705,706p' docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
  Every digest recorded in **this generation's own artifacts** (`S8`, `S9`, `S11`, `S12`, `S10`) must
  resolve to a retained home by arm (a), (b) or (c) of §9.4.
  $ sed -n '648p' docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
  | `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` | … Recorded at seal time and re-checkable **as recorded
  values** only. Reconstructing the underlying bytes, or inspecting them semantically, is impossible … |
  ```
  The normative sentence of §8.7 (*"A retained digest of an elided object is evidence of the digest
  recorded at seal time"*, line 641) is sound and does **not** imply reconstructibility; the gap is only
  §9.5's unqualified domain.
* **VERDICT:** NON-BLOCKING comment; needs one scoping sentence, not a redesign.

---

### FV2-6 — §13.1's "Added in this revision" list over-enumerates by one; its trailing clause is incoherent

* **ID:** `FV2-6`
* **SEVERITY:** NON-BLOCKING (prose only; the counts themselves are correct — see EVIDENCE)
* **DEFECT:** The sentence *"Relative to revision 2's `TABLE-CODES`, **seven** codes are new:"* is
  followed by **eight** backticked identifiers, one of which (`EVIDENCE_REFERENCE_UNRESOLVED`) is not new
  against revision 2; the trailing clause *"the remaining two — `GATE_COVERAGE_INCOMPLETE` and
  `ENVELOPE_REFERENCE_NOT_ACCEPTED` — are the two named immediately above"* re-names two
  already-listed codes. `S8_NOT_RETAINED_EXACTLY` and `SEAL_IDENTITY_HOME_INCOMPLETE` are among the
  seal-surface codes in this list, which is why it is reported here rather than left to the count lane.
* **LOCATION:** §13.1 lines **1041–1050**.
* **EVIDENCE (mechanical revision-2 → revision-4 diff of the two code vocabularies):**

  ```
  $ python3  # extract '| `CODE` |' rows of rev2 §12.1 and rev4 §13.1, set-difference
  rev2 codes: 33      rev4 codes: 29
  rev2->rev4 ADDED (7): AUTHORITY_CONSUMPTION_NOT_RECORDED, AUTHORITY_ECHO_MISMATCH,
    ENVELOPE_REFERENCE_NOT_ACCEPTED, GATE_COVERAGE_INCOMPLETE, RAW_DISCOVERY_RETAINED,
    S8_NOT_RETAINED_EXACTLY, SEAL_IDENTITY_HOME_INCOMPLETE
  rev2->rev4 REMOVED (11): the ten OWNER_RULING_* codes + SUPERSESSION_DELTA_INVALID
  ```
  The **counts** "seven … new" and "**Eleven** codes are removed" are therefore both correct; the
  enumerated *list* under "seven" is wrong (it adds `EVIDENCE_REFERENCE_UNRESOLVED`, which revision 2
  already carried), and the last clause is a merge artefact. §3.3's code echo (29) and `V-11` bind to
  `TABLE-CODES` rows, not to this prose.
* **VERDICT:** NON-BLOCKING comment (cosmetic wording, no normative content depends on it).

---

### FV2-7 — clean findings: `MB-E`, the S8 identity model, and the digest-home mirrors that ARE consistent

* **ID:** `FV2-7`
* **SEVERITY:** NONE (verification result; recorded so the parent does not re-litigate)
* **DEFECT:** none. The pre-freeze `MB-E`/`MB-G` concerns raised against revision 3 do **not** survive in
  the frozen bytes on these points, except as recorded in `FV2-1`/`FV2-4`:
  1. **§8.4 no longer derives `S8` from the payload.** The clause *"derived at `N5` from the retained
     payload re-read from commit `B`'s tree"* (revision 3) is **gone**; the frozen text reads *"the exact
     bytes the verifier captures at `N5` by the operational `codesign -d --entitlements :-`
     extraction"*, states *"`S8`'s identity is therefore a property of the **retained bytes**"*
     (line 565–566), retains byte-exact in `S13`'s tree (line 571), and disclaims the phrase
     *"re-derivation of `S8` from the retained payload"* (line 650). Verified by diff:
     `git diff 6b4ee264 95547c7c` shows exactly that replacement.
  2. **The transformation is `OPTIONAL / EXTRA`** (line 584), *"NOT required by `N8` (the gate has no
     row for it)"* (line 592), *"NOT required for later B1 re-measurement"* (line 593), *"NOT a
     Generation-B gate, and no predicate, failure code, gate row or verification check depends on it"*
     (lines 595–596). Re-derived mechanically: `P8` (line 374) excludes it explicitly; no row of
     `TABLE-TIER1-GATE` (21 rows) or `TABLE-VERIFICATION-CHECKS` (21 rows) names a payload→`S8`
     transform; the failure code that could have carried it, `S8_NOT_RETAINED_EXACTLY` (line 1013),
     is conditioned on retention and parsed equality only; gate row 7 (line 1091) re-measures B1
     *"from the retained `S13` bytes alone, with `codesign` unavailable"*.
  3. **No `S10 ⟸ S2`/`S3`/`S4` edge exists.** Verified by reading all 28 rows of `TABLE-EDGES`
     (lines 285–312): `S10`'s only consumed nodes are `S0`, `S7`, `S9`, `S8`, `S11`, `S12`
     (rows 22–27), exactly matching §4.2 `N6c`.
  4. **§3.1's `S9` cell and §8.6 create no self-reference.** The cell (line 167) sends only `B`'s commit
     SHA to `S10` (`TABLE-EDGES` row 24 = `NAMES_COMMIT`, verified) and places the
     `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` in the seal's own `identity.json`, with §8.6's
     *"None of them may appear anywhere inside `B`'s own tree"* and `P5b`/`V-16` enforcing it. The
     revision-3 `S9`-cell defect (CodeDirectory identity wrongly sent to `S10`) is **fixed**.
* **VERDICT:** verified, no action.

---

## 2. Fixture re-derivation (`S8` / seal measurements, read-only)

All figures below were re-derived from the preserved fixture with a local byte parser; `codesign` was
**not** run against it. Commands were read-only `open(...)`/`hashlib`; nothing was written to the fixture.

| Measurement | Spec claim | Re-derived | Match |
|---|---|---|---|
| `LC_CODE_SIGNATURE` `dataoff` / `datasize` | 259,392 / 20,464 and region ends at EOF | `259392 / 20464`, `259392+20464 == 279856 == len(file)` → **True** | ✓ |
| zero padding after superblob | 20,464 − 7,248 = 13,216, all-zero | 13,216 bytes, all zero → **True** | ✓ |
| superblob magic / length / count | `0xfade0cc0` / 7,248 / 5 | `0xfade0cc0` / `7248` / `5` | ✓ |
| five blob header offsets | 52, 944, 1,164, 1,975, 2,456; last ends at 7,248 | identical; `ents[-1][1]+len == 7248` | ✓ |
| index format | `12 + 5×8 = 52` bytes, `(type, offset)` only | 52 bytes, 5×(type,offset); lengths absent from index | ✓ |
| `CodeDirectory` | 892 B; `sha256` = `7620baf7…8bc` | 892 B; `sha256` = `7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc` | ✓ |
| CodeDirectory fields | `hashType=2`, `hashSize=32`, `nCodeSlots=16`, `nSpecialSlots=7`, `codeLimit=259392`, page `2^14` | identical; `hashOffset 380 + 16×32 == 892` | ✓ |
| 16 code slots over retained `[0, 259392)` | re-verifiable | **15/16** verify with an unclipped last page; with the last page clipped to `codeLimit` (**13,632** B) **16/16 verify** | ✓ |
| special slots −1/−2/−3/−5/−7 | bound to retained members | −1 = `sha256(Info.plist)`; −2 = `sha256(Requirements 220)`; −3 = `sha256(CodeResources)`; −5 = `sha256(Entitlements blob 811)`; −7 = `sha256(DER blob 481)` — all **True**. −5 vs `sha256(payload 803)` is **False**, confirming §8.4's precision | ✓ |
| `EMBEDDED_ENTITLEMENT_PAYLOAD` | 803 B, `sha256 3a2c93d0…`, byte-identical to the standalone rendered file | 803 B; `sha256` = `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1`; `payload == StageBSandboxRunner.entitlements` → **True** | ✓ |
| `S8` byte count | "slice 767 bytes plus the newline = **768 bytes**" | capture `<?xml`…`</plist>` slice = **767** B; + one `\n` = **768** B | ✓ |
| `sha256(S8)` | `c6e5d058…a0e4` (= B1) | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` | ✓ |
| retained projection members 1–7 | 264,342 total | 259,392+514+2,200+52+892+811+481 = **264,342** | ✓ |
| total incl. `identity.json` | 265,101 (759-byte manifest), `NOT_OBSERVED` | 264,342 + 759 = **265,101**; no manifest instance exists in the worktree or fixture | ✓ |
| fixture shape | 3 regular files, 4 directories, 0 symlinks | 3 / 4 / 0 (for `.app`) | ✓ |

**Answer to the "is any optional transformation step actually required" question — re-derived, and it
splits by route:**

```
$ python3  # capture slice, collapse, newline, compare to B1
capture slice bytes 767 | inter-tag `>\s+<` runs 0 | contains https://  True | contains http://  False
variant A = capture slice, collapse-only, rstrip, +"\n" -> 768 bytes
    sha256 == B1 constant: True
payload (803) contains http://  True | contains https://  False
full specified transform (DTD http->https, collapse, rstrip, +\n) -> 768 bytes, sha256 == B1: True, == S8: True
collapse + trailing newline ONLY, starting from the payload    -> 767 bytes, sha256 == B1: False, == S8: False
parsed(payload) == parsed(S8): True
```

* **Over the raw `codesign` capture (the load-bearing object): whitespace collapse plus one trailing
  newline suffices.** The DTD `http`→`https` step is a **no-op** on the capture, because `codesign`'s own
  re-serialization already emits `https`; the capture's slice contains zero inter-tag whitespace runs and
  already ends at `</plist>`.
* **Over the retained 803-byte payload (the optional route): collapse plus a newline does NOT suffice**
  — it yields **767** bytes with a different sha256. The DTD scheme normalization is additionally
  required to reach the constant. So the DTD step is required *only* by the `OPTIONAL / EXTRA`
  payload→`S8` route, and the spec's own statement of that transformation (line 586–589) is faithful and
  complete.
* The capture is the genuine producer capture, not a post-processed file: `shasum -a 256
  codesign-entitlements.txt` = `93dfdaa2b8f98f043d7f2572d1dbcea13731cd4e752ff80e9af4054c12ebf866` /
  1,861 B, matching the value recorded independently by the earlier architecture-review lane; the file is
  the merged `2>&1` output of the producer's `codesign -dvvv --entitlements :-` invocation.

---

## 3. Canonical statements

**`S8` load-bearing model, one sentence.** `S8_VERIFIER_EXTRACTION_BYTES` **is** the exact bytes the
verifier's operational `codesign -d --entitlements :-` extraction captured at `N5`, retained byte-exact
in `S13`'s tree and hashed by `B1` as those retained bytes; the separately retained
`EMBEDDED_ENTITLEMENT_PAYLOAD` is bound to it by **parsed equality only**, the payload-to-`S8`
transformation is `OPTIONAL / EXTRA` and named by no predicate, failure code, gate row or verification
check, and **`B1`** is the byte-exact equality of `sha256` of the retained `S8` bytes with the single
normative constant of **§10.2** — unconditional, supplied by no field, echo, artifact or environment.

**`S1`…`S4` digest home.** **`S11`**, and only `S11`, for all four: `TABLE-EDGES` rows 11–14
(`RECORDS_DIGEST`), §4.2 `N6a`'s permitted set, `P18c`, and the §3.1 cells all agree; `S10` is not a
digest home (no `S10 ⟸ S2/S3/S4` edge; `N6c` excludes `S1`…`S4`). The `S9 ⟸ S2` and `S8 ⟸ S2` relations
are sealed-payload and parsed-identity **bindings**, not digest homes — and each must be typed
`RECORDS_IDENTITY` for the graph of record and §3.1's paragraph to agree (`FV2-1`).

**Privacy battery — observed counts (frozen spec only; values never transcribed).**

| Check | Observed |
|---|---|
| (a) absolute "no team identifier in the retained projection" claim | **0 assertions.** The phrase occurs only at line 43 (revision-2 defect being described), line 806 (a forbidden-sentence list entry), line 896 (§12.4 declaring the claim **false and forbidden**). The normative privacy rule is stated once (line 888) with §12.5 line 951, §12.6 line 966, `P11` line 377 and §1.1 line 43 reduced to references |
| (b) concrete local-user-home paths | the UNIX user-home prefix pattern (`grep -c`) **0**; the Linux home prefix pattern **0**; the fixture's home-directory basename token and its absolute-path form both **0**. `~` occurs only in the §12.2 `expanduser()` discussion (lines 851, 854), never as a concrete path. `<repo-root>`/`<user-home>` placeholders: **1** line (the §12.6 forward rule) |
| (c) email-shaped tokens | **0** (`grep -Eo '[A-Za-z0-9._%+-]+@…'` → no output) |
| (d) fixture personal values transcribed | team-identifier string **0**; bundle-identifier string **0**; all three `Authority=` CN tokens **0**; the CN's email substring **0**; candidate personal-name tokens in spec **0**; designated-requirement expression (whole and quoted sub-expression) **0** |
| (e) raw-discovery bytes / digest / fingerprint | `host-discovery.json` full bytes **0**; its sha256 **0**; the token `host-discovery` **0**. Only **3** distinct 64-hex tokens exist in the spec — the revision-2 spec sha256, the CodeDirectory identity, and the B1 constant — none is a raw-discovery digest |
| net-new absolute-team-identifier claim anywhere in the spec | **0** |

---

## 4. `VERDICT`

`FV2_BLOCKED`

Blocking findings: **`FV2-1`, `FV2-2`**. Non-blocking comments: **`FV2-3`, `FV2-4`, `FV2-5`, `FV2-6`**.
Verified-clean: **`FV2-7`** (the `MB-E` exact-byte `S8` model, the `OPTIONAL / EXTRA` transformation
classification, the absence of any `S10 ⟸ S2/S3/S4` edge, and the privacy battery are all as claimed).

The `S8` load-bearing model, the `B1` authority and the privacy surface all certify; the **digest-home**
surface does not: the frozen candidate still asserts, in the very paragraph that declares digest homes
single-valued, the `S9 ⟸ S2` `RECORDS_DIGEST` edge that the sole graph of record removed and that
resolves to no declared seal field.

---

## 5. `NON_ACTIVITY` statement

`NON_ACTIVITY`: this lane is `REVIEW_ONLY`. Exactly one file was written — this memo. No other repository
file was created, modified, renamed or deleted; the frozen subject was not edited and no candidate/spec
edit was applied. The only git write commands executed were `git add` and `git commit` of this memo on
the lane branch `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/FV2`. Nothing was
pushed. No subagent or child agent was spawned. The preserved Stage-B fixture
`.stage-b-build/StageBSandboxRunner.app` (3 regular files, 4 directories, 0 symlinks — re-verified) and
its sidecars were read **read-only** by a local byte parser; they were not built, signed, mutated,
launched, or passed to `codesign`, and no `codesign` command was executed against them. No personal value
(team-identifier string, certificate common name, email address, personal name, designated-requirement
expression) and no local-user-home path was transcribed into this memo; such values are referred to only
by field name. No raw-discovery bytes, digest or fingerprint is recorded here.
