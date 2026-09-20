# RB6-special-slot-p20 — independent verification lane memo

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision6`
**Lane:** `RB6-special-slot-p20`
**Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/RB6-special-slot-p20`
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/RB6-special-slot-p20`
**Base SHA (frozen):** `c25be902fbe5e541b90b56636679bc429693c03f`
**Model/reasoning contract:** `deepseek-flash` / `high` — **EFFECTIVE_MODEL observable and VERIFIED**, see §9.
**Write mode:** `REVIEW_ONLY` — exactly one file created (this memo). No push. No nested delegation. No subagent spawned.
**Subject:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` — blob `c35416c9d6b67418a18cfd504d3307f998dabd74`, 1395 lines (**blob and line count re-verified at lane HEAD**).

---

## 0. Scope deviation, disclosed first

The spawn contract states the preserved fixture is `.stage-b-build/StageBSandboxRunner.app` **in YOUR
worktree**. **That is not true.** A read-only filesystem search found **no** `.stage-b-build` under the
lane worktree, under any sibling lane worktree (`RA6-revision-identity`, `RC6-anti-selector-instrument`),
or anywhere under `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/`. The only copy is:

```
/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/StageBSandboxRunner.app
```

Commands run (read-only, no writes):

```
$ find /Users/yusuf/Repos/video-intelligence-pipeline-lanes -name "*.app" -o -name "StageBSandboxRunner*"
  (only macos/stage_b/{Sources,Tests}/StageBSandboxRunner* source dirs — no build product)
$ ls -la .stage-b-build/            # in lane worktree
  ls: .stage-b-build/: No such file or directory
$ git -C <lane> status --porcelain
  (empty)
```

The main checkout at that path is **at the identical frozen base SHA** `c25be902fbe5e541b90b56636679bc429693c03f`
(branch `controller/gate0/portfolio-v1`), so the fixture's provenance is consistent with the frozen base
rather than divergent. I read it **read-only** (byte parsing via Python `open(...,"rb")`, `shasum -a 256`,
`find`). Nothing was written, built, signed, or executed; **`codesign` was never invoked**; no network,
provider, install, or probe activity occurred. Nothing under the main checkout was modified.

**This deviation is reported, not buried.** It is the one procedural condition under which this lane's
evidence must be read. Every measurement below is reproducible from the path quoted, and each row carries
its own file SHA-256 so the parent can bind the artifact independently.

**Concurrent-writer provenance note.** At review time the main checkout's `HEAD` is still the frozen base
SHA `c25be902…`, but its **working tree** carries a modification to the *same* spec path
(`git -C <main> status --porcelain` → ` M docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`,
151 insertions / 63 deletions, `git hash-object` → `90f4d98f11dcc78babd7a8da6510bf32c96e34ea`, mtime
`19:12`). **That edit is the concurrent orchestrator's revision-6 drafting and was not made by this lane**:
this lane's only write anywhere is this memo, inside its own worktree. It is recorded here because the
reviewed subject must not be confused with the in-progress successor state. **Every normative quotation in
this memo is taken from the lane worktree's frozen blob `c35416c9d6b67418a18cfd504d3307f998dabd74`
(1395 lines), re-verified with `git hash-object` at both the start of the review and at the commit
boundary.** Nothing in this memo quotes or reviews the `90f4d98f…` working-tree state.

---

## 1. Item 1 — `nSpecialSlots` and the CodeDirectory, parsed from raw bytes

Instrument: a Python heredoc executed through `python3 - "$APP" <<'PY' … PY`. **No script file was
created** (the lane's one-file write budget is the memo itself). No `codesign`, no `codesign -d`, no build
or signing tool of any kind. Only `struct`, `hashlib`, `os`.

### 1.1 Fixture identity (read-only)

| Path | Bytes | SHA-256 |
|---|---|---|
| `…/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner` | 279,856 | `fa016551103e239a5335d8cf45e62f9b558d2b11d3a83ad2c423a1df9a6e63ef` |
| `…/Contents/Info.plist` | 514 | `eeca4de87622d3415e88a968a1b3faf7df458ca44789c42bda80a9afff154318` |
| `…/Contents/_CodeSignature/CodeResources` | 2,200 | `6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b` |
| bundle member types | 3 regular files, 4 directories, 0 symlinks | — |

The 3/4/0 member counts reproduce §8.3 line 527 (`3 regular files, 4 directories, 0 symlinks`) — VERIFIED.

### 1.2 Raw measured output (verbatim, abridged only by dropping the code-slot hex list)

```
exe size 279856
magic feedfacf
ncmds 31 sizeofcmds 4168
LC_CODE_SIGNATURE dataoff=259392 datasize=20464
superblob magic fade0cc0 length 7248 count 5
index: [('0x0', 52), ('0x2', 944), ('0x5', 1164), ('0x7', 1975), ('0x10000', 2456)]
type 0x0 off 52 len 892 magic fade0c02
type 0x2 off 944 len 220 magic fade0c01
type 0x5 off 1164 len 811 magic fade7171
type 0x7 off 1975 len 481 magic fade7172
type 0x10000 off 2456 len 4792 magic fade0b01
--- CodeDirectory ---
blob magic fade0c02 length 892 version 0x20400 (132096)
flags 0x0 hashOffset 380 identOffset 88 nSpecialSlots 7 nCodeSlots 16 codeLimit 259392
hashSize 32 hashType 2 platform 0 pageSizeLog2 14 -> page 16384
identifier org.centaurioun.video-intelligence-pipeline.gate0.stageb
declared cd length 892 derived-from-next-offset 892
sha256(CodeDirectory) = 7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc
sha256(CodeDirectory[:declared]) = 7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc
--- special slots ---
slot -1 off 348 : eeca4de87622d3415e88a968a1b3faf7df458ca44789c42bda80a9afff154318  ALL_ZERO=False
slot -2 off 316 : e2f4b6380241d5e3a64e4dd6ace814a4ab549304571b881bd5cdb3f8714ddd1f  ALL_ZERO=False
slot -3 off 284 : 6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b  ALL_ZERO=False
slot -4 off 252 : 0000000000000000000000000000000000000000000000000000000000000000  ALL_ZERO=True
slot -5 off 220 : 6938bd9834be809d1122571ddcf4281e84fc8d94c6cdbb7ca2f55480aff1b91a  ALL_ZERO=False
slot -6 off 188 : 0000000000000000000000000000000000000000000000000000000000000000  ALL_ZERO=True
slot -7 off 156 : c24c93f853ae4cc0c58a9f0bffc67e81a16db4bf4c2e0989ed6c5a3ef124db18  ALL_ZERO=False
--- candidate pre-image sha256 ---
[0,codeLimit)                  b74854863b5dc03a580efb1cf1bee7bdfda6f51d6384d73a2b32e25758fd7942
whole exe file                 fa016551103e239a5335d8cf45e62f9b558d2b11d3a83ad2c423a1df9a6e63ef
Info.plist                     eeca4de87622d3415e88a968a1b3faf7df458ca44789c42bda80a9afff154318
CodeResources                  6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b
Requirements blob              e2f4b6380241d5e3a64e4dd6ace814a4ab549304571b881bd5cdb3f8714ddd1f
Entitlements blob(811)         6938bd9834be809d1122571ddcf4281e84fc8d94c6cdbb7ca2f55480aff1b91a
Entitlements payload(803)      3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
DER-Entitlements blob(481)     c24c93f853ae4cc0c58a9f0bffc67e81a16db4bf4c2e0989ed6c5a3ef124db18
DER-Entitlements payload(473)  45597ea20b5c5168334e3fb4d50baccdd556458fc935b45421bd3f726be31698
CMS-Signature blob(4792)       a1e1a5ec991d1125fd879d707340a402344f7ae4b7a80c7aaa8dfb129ac22419
--- match matrix (special slot vs candidate) ---
slot -1 eeca4de8… matches=['Info.plist']
slot -2 e2f4b638… matches=['Requirements blob']
slot -3 6686de10… matches=['CodeResources']
slot -4 00000000… matches=[]
slot -5 6938bd98… matches=['Entitlements blob(811)']
slot -6 00000000… matches=[]
slot -7 c24c93f8… matches=['DER-Entitlements blob(481)']
--- code slot 0 vs first page ---
slot 0 code hash 87685b62fdb8834b7a379f4dd4701aed9e7f32491e08bf906a840ad11998fa12
sha256(page0 16384B) 87685b62fdb8834b7a379f4dd4701aed9e7f32491e08bf906a840ad11998fa12
--- blob sizes summary ---
CodeDirectory    892 bytes
Requirements     220 bytes
Entitlements     811 bytes
DER-Entitlements 481 bytes
CMS-Signature    4792 bytes
superblob declared length 7248 CS region size 20464 exe-trailing bytes after CS region 0
trailing padding all zero: True
```

### 1.3 Requested field values

| Field | Measured value |
|---|---|
| CodeDirectory version | `0x20400` (= 132096) |
| `hashOffset` | `380` |
| `nSpecialSlots` | **`7`** |
| `nCodeSlots` | `16` |
| `codeLimit` | `259392` |
| page size | `2^14` = **16384** bytes (`pageSizeLog2 = 14`) |
| `hashSize` / `hashType` | `32` / `2` (SHA-256) |
| `flags` / `platform` | `0x0` / `0` |
| `identOffset` | `88` |
| identifier | `org.centaurioun.video-intelligence-pipeline.gate0.stageb` |
| **`sha256(CodeDirectory)`** | **`7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc`** |

Structural cross-checks (all consistent, internal to the retained bytes):

* CodeDirectory blob length `892` = `hashOffset(380) + 16 × 32(512)` exactly; the 7 special slots occupy
  `[380 − 7×32, 380) = [156, 380)`, entirely inside the retained CodeDirectory blob.
* `dataoff(259392) + datasize(20464) = 279856` = the executable's exact size ⇔ the `LC_CODE_SIGNATURE`
  **region** ends at EOF, as §8.3 line 543 states. The superblob's declared length is `7248`, so
  `279856 − (259392 + 7248) = 13216` bytes of the region follow the superblob; **measured all-zero** —
  reproducing §8.3 line 546–548 exactly.
* Code slot 0 (`87685b62…`) equals `sha256` of the first 16384-byte page ⇒ per-page code hashing confirmed.

**VERDICT (item 1): VERIFIED / REPRODUCED.** `nSpecialSlots = 7`, `nCodeSlots = 16`,
`codeLimit = 259392`, page size `16384`, `hashType = 2`/`hashSize = 32`, and
`sha256(CodeDirectory) = 7620baf7…f358b8bc`, i.e. `7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc`
**exactly** reproduce §8.3 line 565 and §8.5 line 623. Superblob index `(type, offset)` pairs with
**no lengths in the index** reproduce §8.3 line 550–556: **VERIFIED**. Blob sizes `892 / 220 / 811 / 481 /
4792` reproduce §8.3 row 5, §8.7 line 654, §8.3 row 6, §8.3 row 7, §8.7 line 655 — **VERIFIED**.

---

## 2. Item 2 — disposition of slots −1 … −7

### 2.1 Per-slot table

Pre-image candidates tested by exact SHA-256 equality: executable code region `[0, codeLimit)`, the whole
executable file, `Contents/Info.plist`, `Contents/_CodeSignature/CodeResources`, the Requirements blob,
the Entitlements blob (811 B) **and** its 803-byte payload, the DER-Entitlements blob (481 B) **and** its
473-byte payload, and the CMS-Signature blob (4792 B).

| Slot | CD offset | Raw 32-byte value | ALL_ZERO | Pre-image that hashes to it | Binding status | Spec text that dispositions it |
|---|---|---|---|---|---|---|
| **−1** | 348 | `eeca4de87622d3415e88a968a1b3faf7df458ca44789c42bda80a9afff154318` | No | `Contents/Info.plist` (514 B, exact) | **BOUND, object retained** | §8.3 row 2 (L532), §8.7 L663, §14.2 row 21 (L1194) |
| **−2** | 316 | `e2f4b6380241d5e3a64e4dd6ace814a4ab549304571b881bd5cdb3f8714ddd1f` | No | `Requirements` superblob blob (220 B, exact) | **BOUND, pre-image ELIDED** | §8.7 L654 ("its `sha256` **is** … −2"), §8.7 L664, §9.5 L742, §12.4 L960, §12.4 L1005, §14.2 row 11 (L1184) |
| **−3** | 284 | `6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b` | No | `Contents/_CodeSignature/CodeResources` (2,200 B, exact) | **BOUND, object retained** | §8.3 row 3 (L533), §8.7 L663, §14.2 row 21 (L1194) |
| **−4** | 252 | `0000000000000000000000000000000000000000000000000000000000000000` | **YES** | **NONE** (no candidate matches; no superblob member of any type) | **UNBOUND** | **NONE — not dispositioned anywhere** |
| **−5** | 220 | `6938bd9834be809d1122571ddcf4281e84fc8d94c6cdbb7ca2f55480aff1b91a` | No | `Entitlements` blob (811 B, exact) — **not** the 803 B payload | **BOUND, object retained** | §8.3 row 6 (L536), §8.4 L595–598 (precision), §8.7 L663, §14.2 row 21 (L1194) |
| **−6** | 188 | `0000000000000000000000000000000000000000000000000000000000000000` | **YES** | **NONE** (no candidate matches; no superblob member of any type) | **UNBOUND** | **NONE — not dispositioned anywhere** |
| **−7** | 156 | `c24c93f853ae4cc0c58a9f0bffc67e81a16db4bf4c2e0989ed6c5a3ef124db18` | No | `DER-Entitlements` blob (481 B, exact) — **not** the 473 B payload | **BOUND, object retained** | §8.3 row 7 (L537), §8.7 L663, §14.2 row 21 (L1194) |

Derived digest of the one non-slot superblob member: `sha256(CMS-Signature blob) =
a1e1a5ec991d1125fd879d707340a402344f7ae4b7a80c7aaa8dfb129ac22419` — matches **no** special slot, which is
exactly what §8.7 line 655 asserts ("the CMS signs the `CodeDirectory`, not vice versa, so it is not
self-anchorable") — **VERIFIED**.

Also measured and relevant: `sha256([0, codeLimit)) = b7485486…` and `sha256(whole exe) = fa016551…` match
**no** special slot. The code-region digest is not a special-slot value by construction, so the parent's
candidate list is complete and correctly excludes a false positive.

### 2.2 Which slots the frozen spec explicitly dispositions

Exhaustive `grep -n "slot"` over the 1395-line frozen blob returns 24 lines. The only special-slot indices
named anywhere in the document are **−1, −2, −3, −5, −7**:

* `-1` — §8.3 row 2 (L532); §8.7 L663.
* `-2` — §8.7 L654, L664; §9.5 L742; §12.4 L960, L1005; §14.2 row 11 (L1184).
* `-3` — §8.3 row 3 (L533); §8.7 L663.
* `-5` — §8.3 row 6 (L536); §8.4 L595, L597; §8.7 L663.
* `-7` — §8.3 row 7 (L537); §8.7 L663.
* `-1/−3/−5/−7` as a set — §8.7 L663; §14.2 row 21 (L1194).

A `grep -n "−4\|−6"` (Unicode U+2212) over the same blob returns **no special-slot occurrence of −4 or
−6**. `grep -c "−"` = 14, all accounted for by `−1/−2/−3/−5/−7` and `20,464 − 7,248 = 13,216`-style
arithmetic. **§8.2's "the slot digests" (L519) is the only place in the document that refers to the
special-slot digest set as an unqualified whole**, and it never enumerates.

**VERDICT (item 2):**
* **VERIFIED** — slots `−1/−3/−5/−7` pre-images are the four retained members; slot `−2` pre-image is the
  elided Requirements blob; slot `−5`'s pre-image is the **811-byte blob, not the 803-byte payload**, so
  §8.4's "Precision" note (L595–598) is **correct and corroborated**.
* **VERIFIED** — slots `−4` and `−6` are 32 all-zero bytes with **no** pre-image among any candidate.
* **VERIFIED (spec defect)** — the frozen spec **explicitly dispositions exactly five of the seven**
  special-slot entries (`−1, −2, −3, −5, −7`). It **does not disposition `−4` or `−6` at all** — not as
  bound, not as elided, not as reserved, not as all-zero, not as out-of-scope. The words "all-zero",
  "unused slot", "application-specific", "rep-specific", "reserved" and "unbound" appear **nowhere** in
  connection with any slot.

---

## 3. Item 3 — the −4/−6 gap

### 3.1 The argument, constructed from quoted text only

* **(P1) §8.2, L519:** identity.json "records the CodeDirectory identity class, `codeLimit`, page size,
  **the slot digests**, the elided-blob digests, the bundle identifier, …". The phrase is **unqualified**.
* **(P2) §8.3 row 8, L538:** identity.json is "a canonical, deterministic manifest whose field set **is**
  the enumeration of §8.2 (**that enumeration is the authority**; **no field cardinality is asserted
  anywhere**)". So §8.2's unqualified phrase is the authoritative field set, and §8.3 explicitly refuses
  to fix its cardinality.
* **(P3) §8.3 L565:** "`nCodeSlots = 16`, **`nSpecialSlots = 7`**, `codeLimit = 259392`, page size
  `2^14 = 16384`" — measured and stated in the same section, one line below the projection table.
* **(P4) §8.5 L622:** `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` is "`sha256(CodeDirectory)` together
  with `codeLimit`, the page size, and the code-slot and **special-slot digest sets**, as sealed" —
  again an unqualified **set**, whose measured cardinality §8.3 L565 declares as 7.
* **(P5) §8.7 L659:** "…the retained projection **divides into exactly two classes**."
* **(P6) P20 (§5.2 L404):** "Every recorded evidence value — **every digest**, and every commit, tree or
  blob identity — recorded in this generation's own artifacts (`S8`, `S9`, `S11`, `S12`, `S10`) is
  assigned by the **verifier** to **exactly one** applicable retention mode declared by §9.5 and satisfies
  it: **A** `RETAINED_OBJECT` … or **B** `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` … `EVIDENCE_NOT_RETAINED`
  fires when a value satisfies neither mode."
* **(P7) §9.5 L740–750:** Mode B's condition 1 is closed membership in `MEASUREMENT_ONLY_DIGEST_KEYS`,
  "whose entire declared membership is **exactly two** members: `requirements_blob_sha256` … and
  `cms_signature_blob_sha256`". Condition 2 is "**Lawful elision.** `P12` holds for the corresponding
  **superblob member**: the member is elided-with-digest and the recorded digest equals its slot or
  declared derived binding".
* **(P8) MEASURED (§2.1 above):** slots −4 and −6 are 32 zero bytes; **no** candidate pre-image hashes to
  them; there is **no** superblob member corresponding to either.

**Derivation.** Under (P1)–(P4) a conforming generation author may record the special-slot digest set as
the measured 7 entries, so identity.json records the −4 and −6 all-zero 32-byte values. Each is then a
"recorded … digest" under (P6). Mode A requires "the referenced object/pre-image" to resolve to a retained
home — by (P8) **there is no referenced object and no pre-image**, so Mode A is unsatisfiable for −4/−6.
Mode B requires membership in a closed two-member set (P7, condition 1) — an all-zero entry is not a
member — **and** requires the value to be the lawful elision digest of a *superblob member* (P7,
condition 2) — −4/−6 are not superblob members and are not elided members. Therefore neither mode is
satisfiable and `EVIDENCE_NOT_RETAINED` fires on a bundle that is otherwise fully honest: nothing was
elided improperly, nothing was omitted, and the projection is byte-complete. The generation is punished
for recording a *structural fact of the retained CodeDirectory* that the spec's own §8.3 L565 declares
(nSpecialSlots = 7) but never dispositions.

### 3.2 The defeating reading, tested honestly

**Defeating reading:** "the slot digests" (§8.2 L519) denotes only the slots that *have* a digest — the
five bound entries `−1, −2, −3, −5, −7`. Under this reading identity.json records five digests, −4/−6 are
never recorded, P20's domain (P6: values "recorded in this generation's own artifacts") does not reach
them, and P20 is satisfiable. **This reading is textually available** and is supported by the fact that
the document's *only* per-slot statements (L532, L533, L536, L537, L654, L663, L1194) enumerate exactly
those five slots — never seven.

**Why the defeating reading does not refute the gap.** It is a permitted reading, not a required one, and
the spec provides no instrument that compels it:

1. **Nothing in the text restricts the phrase.** §8.2 L519 says "the slot digests"; §8.5 L622 says "the
   code-slot and special-slot digest **sets**". Neither says "the bound slot digests" or "the digests of
   bound slots". The nearest cardinality statement is §8.3 L565's `nSpecialSlots = 7`, i.e. the special
   domain has seven members, two of which are zero.
2. **§8.3 row 8 (L538) removes the tie-breaker.** It declares §8.2 "the authority" for the field set and
   simultaneously says "**no field cardinality is asserted anywhere**". The one clause that could have
   fixed 5-vs-7 is therefore **expressly disclaimed**.
3. **No verification row adjudicates it.** V-12 (L1275) binds "every field declared in **the schema tables
   of §7.2, §7.3, §7.4, §9.7 and §12.4**". `identity.json` is **not** declared in any schema table in the
   document — `grep -n "identity\.json"` returns only prose occurrences at L176, L517, L519, L538, L562,
   L639, L664, L758, L960, L991, none in a schema table. So no V-row, and no predicate, binds
   identity.json's field set at all, and the 5-vs-7 question is **unadjudicated by the document's own
   instrument set**.
4. **The choice is unconstrained and made before P20 runs.** §9.5 L725–726 says "No artifact field, label,
   flag or narrative selects, proposes or exempts a mode: the assignment is a total function of the
   recorded value, the sealed superblob structure and the closed set declared below." But *which slots are
   recorded* is decided by the generation, upstream of P20, and no predicate constrains it. Two
   generations with **byte-identical bundles** can therefore produce `PASS` (record 5) or
   `EVIDENCE_NOT_RETAINED` (record 7). That determinism defect is the real content of the gap, and it
   survives the defeating reading intact.

**VERDICT (item 3): GAP CONFIRMED** — as an **underspecification with a fail-closed trap**, not as a
proof that every honest generation must fail. The frozen text (a) permits the 7-entry reading, (b) makes
that reading fail P20 with `EVIDENCE_NOT_RETAINED` on a fully honest bundle, (c) expressly disclaims the
field cardinality that would settle it, and (d) contains no row that adjudicates it. The strongest
counter-argument — the five-slot reading, supported by every per-slot enumeration in the document — is
available but **not mandated**, which is precisely the defect: a conformance-critical choice is left to
the generation's discretion.

---

## 4. Item 4 — can P12 carry the rule?

### 4.1 What P12 / `SEAL_PROJECTION_ELISION_INVALID` say today

* **P12 (§5.2, L394):** "**Seal projection integrity.** Every **superblob member** is retained byte-exact
  or elided-with-digest, and every **elided member**'s recorded digest equals **its slot** or declared
  derived binding" → code `SEAL_PROJECTION_ELISION_INVALID`.
* **§13.1 (L1099):** "`SEAL_PROJECTION_ELISION_INVALID` | **a superblob member** is neither retained nor
  elided-with-digest, or **an elided member**'s digest does not equal its slot or derived binding | `N4b`,
  `N5` | a **miscounted or mislabelled projection** is constructible | fail closed".
* §13.1's header (L1075) states "**one semantic condition per row**".

### 4.2 As frozen, P12 does **not** express the rule

P12's first clause quantifies over "**every superblob member**"; its second over "**every elided
member**". Slots −4/−6 are **neither**: the measured superblob has exactly five members
(`CodeDirectory`, `Requirements`, `Entitlements`, `DER-Entitlements`, `CMS-Signature`), and neither −4
nor −6 corresponds to any of them. `CodeDirectory`, which *contains* the slot table, is retained
byte-exact and needs no elision, so P12's first clause is discharged by its retention and P12 never
inspects the CodeDirectory's interior. **A non-zero −4/−6 is therefore invisible to P12 and to
`SEAL_PROJECTION_ELISION_INVALID` as written.** This is a real finding and is reported as such.

### 4.3 But the rule **is** expressible under P12's own id and code — answer: YES

P12 is nonetheless the correct carrier, and **no new predicate id and no new failure code are needed**,
for four textually grounded reasons:

1. P12's own wording already uses "**its slot**" as a first-class term of art. CodeDirectory special slots
   are therefore **already inside P12's vocabulary**; the amendment extends P12's *quantifier domain*,
   not its vocabulary.
2. `SEAL_PROJECTION_ELISION_INVALID`'s declared **`Reachable because`** cell (L1099) is literally "a
   **miscounted or mislabelled projection** is constructible". A CodeDirectory whose −4/−6 entries are
   non-zero is exactly a miscounted/mislabelled projection — the code's stated rationale covers the case
   even though its *condition sentence* does not name it.
3. The mechanism is structurally identical to what P12 already checks: for each declared slot, the
   recorded digest must equal "its slot or declared derived binding". A non-zero −4/−6 has **no** declared
   derived binding, so it is a slot asserting a binding the projection cannot account for — the same
   genus as an unaccounted superblob member.
4. The supported seal schema is declared **once**, in the spec (nSpecialSlots = 7, §8.3 L565), so the rule
   can be scoped to "the supported seal schema of this revision" — **no universal Apple-platform claim is
   required or made**, and no claim is made about what −4/−6 mean on any other toolchain, CodeDirectory
   version, or platform.

Consequently: **P12_CAN_CARRY_THE_RULE = YES**, on the explicit condition that P12's text, §13.1's
condition cell for `SEAL_PROJECTION_ELISION_INVALID`, and §14.2 row 11's machine check are **amended**
(the id and the code are reused verbatim). See §5.2 for the exact wording.

**Strongest counter-argument (stated, then answered).** The rule is not about a *superblob member*, and
P12's subject is superblob members; §13.1 additionally promises "one semantic condition per row", so
widening P12 gives one predicate two conditions. **Answer:** §13.1's "one semantic condition per row" is a
*uniqueness* rule over rows (it parallels V-9's "one code row = exactly one code token" and V-7's
"exactly one code per predicate"); it forbids two rows sharing a condition, not two clauses in one
condition, and P12 already carries a two-clause conjunction today ("retained byte-exact **or**
elided-with-digest, **and** every elided member's digest equals …"). The amendment adds a third clause to
an already-conjunctive predicate and keeps the mapping P12 ↔ `SEAL_PROJECTION_ELISION_INVALID` **1:1**, so
V-7, V-9 and V-11 remain satisfied and no count in §3.3 changes.

---

## 5. Item 5 — removing the "slot digests" ambiguity

### 5.1 The representation

`identity.json` must record the special-slot table as an **ordered array of seven entries, one per slot
index −1 … −7**, each carrying either its 32-byte digest or an explicit **`null`**:

```json
"special_slots": [
  { "slot": -7, "digest": "c24c93f853ae4cc0c58a9f0bffc67e81a16db4bf4c2e0989ed6c5a3ef124db18" },
  { "slot": -6, "digest": null },
  { "slot": -5, "digest": "6938bd9834be809d1122571ddcf4281e84fc8d94c6cdbb7ca2f55480aff1b91a" },
  { "slot": -4, "digest": null },
  { "slot": -3, "digest": "6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b" },
  { "slot": -2, "digest": "e2f4b6380241d5e3a64e4dd6ace814a4ab549304571b881bd5cdb3f8714ddd1f" },
  { "slot": -1, "digest": "eeca4de87622d3415e88a968a1b3faf7df458ca44789c42bda80a9afff154318" }
]
```

Why this exact shape:

* **It is total and cardinality-honest.** Seven entries for `nSpecialSlots = 7`; the two `null`s are the
  measured all-zero entries. It does not silently shrink the set to five.
* **A `null` is not a digest.** `null` therefore records **slot state** and contributes **no recorded
  evidence value**: P20's domain clause ("every digest … recorded in this generation's own artifacts")
  does not reach it, so the two-mode partition stays total and **no third retention mode is created**.
* **It introduces no retention-mode/class/exemption field.** §9.5 L744–745 forbids an artifact carrying
  "a retention-mode, class or exemption field". `{slot, digest}` is pure structure; the distinction is
  carried by **value type** (`hex` vs `null`), not by a label the generation chooses. The verifier still
  derives the P20 mode from the recorded value + the sealed superblob structure, exactly as L726 requires.
* **It is mechanically derived, not authored.** `null` is emitted iff the retained CodeDirectory's 32
  bytes at `hashOffset − i·hashSize` are all-zero — a total function of retained bytes, so no author
  discretion re-enters.
* **It is self-policing under the amended P12.** A non-zero −4/−6 can no longer be represented as a
  "harmless structural entry": the amended P12 fails closed on it.
* `pre_image` is deliberately **not** added. §8.3's "Why" column (L532–537) and §8.7 already declare each
  binding, so a per-entry `pre_image` field would add an I-12/V-12 surface for no gain.

### 5.2 Exact proposed wording, by location

**(a) §8.2, L519** — replace the unqualified phrase and add a normative definition. Replace
"the slot digests" with "**the special-slot table defined immediately below**", and append after L519:

> **`the slot digests` is defined here, once.** It is the special-slot table of the retained
> `CodeDirectory`: one entry per slot index `−1` … `−nSpecialSlots`, each recorded either as that slot's
> 32-byte digest or as an explicit `null` where the slot's bytes are all-zero. **An all-zero entry is
> structural slot state, not an evidence value: it carries no digest, no pre-image and no referenced
> object, and it is therefore not a recorded evidence value in `P20`'s domain (§9.5).** In the supported
> seal schema of this revision `nSpecialSlots = 7` and the all-zero entries are exactly slots `−4` and
> `−6`. This sentence makes no claim about slot `−4` or `−6` under any other toolchain, CodeDirectory
> version or platform, and no such claim may be derived from it.

**(b) §8.3 row 8, L538** — add to the "Why" cell, without adding a table row or a member:

> … no field cardinality is asserted anywhere). Its special-slot table carries `nSpecialSlots` entries,
> of which the all-zero entries of §8.2 are recorded as `null`.

**(c) §8.3 L565** — no change (already states `nSpecialSlots = 7`); it is the anchor that makes the
definition determinate.

**(d) §8.5, L622** — qualify "the special-slot digest sets" as "…the code-slot and special-slot digest
**tables** of §8.2, as sealed (an all-zero slot contributes its all-zero value to the sealed table and a
`null` to the manifest)".

**(e) §8.7, L659** — append after "the retained projection divides into exactly two classes":

> **An all-zero unbound special-slot entry (§8.2) is neither a member of those two classes nor a third
> class**: it carries no digest, no pre-image and no referenced object, exactly as the zero padding of
> §8.3 (L546–548) carries no evidence value. The two-class statement therefore remains exactly two.

**(f) §8.7 L663 / L664** — no change required. L663's enumeration "special slots −1, −3, −5, −7
recomputed against retained members" is correct (those are exactly the recomputable slots); −2 is
correctly in the measurement-only class at L664. Optionally add at the end of L663's cell: "slots −4 and
−6 carry no pre-image and are therefore absent from this class by construction, not by omission."

**(g) P12, §5.2 L394** — amend to:

> **P12 | Seal projection integrity.** Every superblob member is retained byte-exact or
> elided-with-digest; every elided member's recorded digest equals its slot or declared derived binding;
> and, for the supported seal schema of this revision (`nSpecialSlots = 7`, §8.3), every special-slot
> entry of the retained `CodeDirectory` is either bound to a retained member, lawfully elided with a
> recorded digest, or one of the all-zero unbound entries that §8.2 declares for slots `−4` and `−6`. **A
> non-zero `−4` or `−6` carries no referenced object in the supported seal schema and is outside the
> supported projection contract: it fails this predicate.** This predicate asserts nothing about slots
> `−4`/`−6` in any unsupported seal schema. | `N4b`, `N5` | `MACHINE_REQUIRES_TIER1` |
> `SEAL_PROJECTION_ELISION_INVALID` |

**(h) §13.1 `SEAL_PROJECTION_ELISION_INVALID`, L1099** — extend the condition cell (keep the code, the
stage cells and the `fail closed` branch):

> a superblob member is neither retained nor elided-with-digest; or an elided member's digest does not
> equal its slot or derived binding; **or, in the supported seal schema of this revision, a
> special-slot entry of the retained `CodeDirectory` is neither bound to a retained member, nor lawfully
> elided, nor an all-zero unbound entry declared by §8.2 for slots `−4`/`−6`**

The `Reachable because` cell ("a miscounted or mislabelled projection is constructible") already covers
the added clause and needs no change.

**(i) §14.2 row 11, L1184** — Machine check: append "; require the `−1`/`−3`/`−5`/`−7` slot digests to equal
the retained members' digests and the `−4`/`−6` entries to be all-zero". Expected: append "the `−4`/`−6`
entries are all-zero, else `SEAL_PROJECTION_ELISION_INVALID`".

**(j) §14.2 row 21, L1194** — Machine check: append "and require special slots `−4` and `−6` to be all-zero
unbound entries". Expected: append "the `−4`/`−6` entries are all-zero".

**(k) P20, §5.2 L404** — **no change.** Its domain clause already reads "Every recorded evidence value —
every digest, and every commit, tree or blob identity — recorded in this generation's own artifacts". Once
§8.2 defines an all-zero entry as recording no digest, −4/−6 are outside that domain by the predicate's
own words. No third mode is created and none is needed.

**(l) §9.5, L722–727** — **one clarifying sentence recommended, not strictly required.** Append to the
opening paragraph:

> **A recorded structural slot state is not a recorded evidence value.** An all-zero unbound
> special-slot entry (§8.2) records no digest and no pre-image identity, so it is outside this rule's
> domain; the partition over recorded evidence values remains total over the two modes below, and no
> third mode exists.

**(m) V-rows, §15** — **amend V-12's method cell (L1275)**; add no V-row. Current domain: "every field
declared in the schema tables of §7.2, §7.3, §7.4, §9.7 and §12.4". Extend to "…§12.4 **and the
`identity.json` field enumeration of §8.2**", and append "and every `identity.json` special-slot entry
names `P12` as its consuming predicate". This is necessary because `identity.json` has **no schema table**
anywhere in the document (see §3.2 point 3), so the new field would otherwise be unbound under V-12's own
stated domain — the amendment closes that hole and is the reason the hole is reported.
No other V-row changes. **V-13** (check count 21), **V-14** (gate rows 21) and **V-15** (tables 8) are
unaffected.

### 5.3 Counts — does any table prove a count change is required?

**No. `COUNT_CHANGE_REQUIRED = NO`.** Evidence:

* §3.3's declared echoes are Nodes 12, Conditional nodes 0, Stages 9, Sub-stages 5, Rank groups 10,
  Dependency edges 28, Non-edges 3, **Predicates 29**, **Distinct failure codes 29**, **Verification
  checks 21**, **Tier-1 gate rows 21**, **Tables 8**. The proposal adds **no** node, stage, rank,
  predicate, failure code, check, gate row or table: P12 and `SEAL_PROJECTION_ELISION_INVALID` are
  **reused by identity**, §14.2 rows 11 and 21 are **amended in place**, and V-12's method cell is
  **amended in place**. Every echo is therefore unchanged and V-8, V-11, V-13, V-14, V-15 still pass.
* §17's governing clause is satisfied literally: "A future revision **must not add** a node, a stage, a
  rank, a predicate, a code, a check or a gate row **without naming what it replaces, or why the addition
  is necessary**" — nothing is added.
* §8.3 row 8 (L538) states "**no field cardinality is asserted anywhere**", so adding entries to the
  `identity.json` field set is expressly outside any asserted count.
* §8.3's retained-member table is unaffected: no retained-projection member is added or removed, so the
  byte-exact member total **264,342** (L539) is unchanged.
* **One figure must be recomputed as a consequence, and it is not a table-proved count change:** §8.3
  L540's "**265,101** … computed for a **759-byte** manifest" is explicitly
  "`NOT_OBSERVED` — **no such manifest instance exists** … a computed canonical form, **not** a `MEASURED`
  value". Representing −4/−6 as `null` changes the manifest's byte length, so that computed figure and its
  zlib-level-6 companion (also `NOT_OBSERVED`, same line) become stale. They should be recomputed or
  re-labelled `NOT_OBSERVED`; **no table proves any count change**, and the line's own text already
  disclaims the value as non-`MEASURED`.

---

## 6. Item 6 — P20's domain, and the measurement-only closed set

### 6.1 Domain: recorded evidence values only

**CONFIRMED, from the operative text:** §9.5 L722–724 — "Every **recorded evidence value** — every digest,
and every commit, tree or blob identity — **recorded in this generation's own artifacts** (`S8`, `S9`,
`S11`, `S12`, `S10`) is assigned by the verifier to exactly one applicable mode below"; and P20 L404 to the
same effect, ending "`EVIDENCE_NOT_RETAINED` fires when a value satisfies neither mode". L727 — "A value
satisfying neither mode fails `EVIDENCE_NOT_RETAINED`", consistent.

**CONFIRMED, with one honesty caveat:** that an unbound all-zero structural slot entry is recorded as
**slot STATE** and not as an evidence digest/pre-image identity **is the correct and intended reading, but
the frozen text does not yet say it** — §8.2 L519's unqualified "the slot digests" is the only operative
phrase, and it is the defect confirmed in §3. The carve-out must be **added** at §8.2 (§5.2(a)) with the
optional §9.5 clarification (§5.2(l)). Once added: an all-zero entry records no digest, so it is not a
"recorded evidence value", so the two modes remain the total partition and **no third retention mode is
invented**. Note that this is exactly the model the spec already uses for the other measured zero region:
§8.3 L547–548 — "the remaining `20,464 − 7,248 = 13,216` bytes of the region are **zero padding**,
measured all-zero. … the padding carries **no evidence value**." The −4/−6 carve-out is a one-sentence
application of a rule the document already states.

### 6.2 The measurement-only closed set, and what is retained

**CONFIRMED — exactly two members.** §9.5 L740–743: "the closed, verifier-derived, **exhaustive** set
`MEASUREMENT_ONLY_DIGEST_KEYS`, whose entire declared membership is **exactly two** members:
`requirements_blob_sha256` … and `cms_signature_blob_sha256`". Corroborated at §8.7 L664 ("these being the
entire membership of `MEASUREMENT_ONLY_DIGEST_KEYS`") and §12.5 L1030–1031 ("they are the **only** members
of `MEASUREMENT_ONLY_DIGEST_KEYS`").

| Object | Bytes retained? | Digest retained? | Authority |
|---|---|---|---|
| `Requirements` blob (220 B) | **NOT retained** — "The elided bytes are gone" | **Yes** — `requirements_blob_sha256`, which **is** special slot −2 | §8.7 L654, L664; §9.5 L742 |
| `CMS-Signature` blob (4,792 B) | **NOT retained** | **Yes** — `cms_signature_blob_sha256` | §8.7 L655, L664; §9.5 L743; §12.4 L965 |
| CMS `signingTime`, certificate chain | Not retained | **NOT recorded as digests ⇒ outside P20's domain** | §8.7 L664; §9.5 L746–747 |
| Raw discovery bytes, human-readable signing identity | Not retained | **No digest form at all** | §12.5 L1032–1034 |
| Slots `−4`/`−6` | n/a (structural zeros inside the retained CodeDirectory) | **No digest — slot state only** (after the §5.2(a) amendment) | proposed §8.2 + §8.7 amendment |

The set is closed in the strong sense the spec claims: "That constant is the sole authority for its own
membership" (§9.5 L743) and it "is **not** a field of any artifact" (L744). **VERIFIED, no conflict.**

**VERDICT (item 6): CONFIRMED.** P20's domain is recorded evidence values; the measurement-only closed set
is exactly `{requirements_blob_sha256, cms_signature_blob_sha256}`; Requirements bytes and CMS bytes are
**NOT retained**, and their **digests are retained**. The only missing piece is the explicit §8.2
declaration that an all-zero slot entry records no digest — a drafting addition, not a change to P20 or to
any retention mode.

---

## 7. Item 7 — higher authority

| Document | Blob re-measured at lane HEAD | Cited in spec §1 | Match | Claims about slots / CodeDirectory / retention modes / `identity.json` |
|---|---|---|---|---|
| `docs/architecture/CANONICAL_CONTRACTS.md` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | `c0b665d7…` | **YES** | **Zero.** `grep -i "special slot\|nSpecialSlots\|CodeDirectory\|retention mode\|RETAINED_OBJECT\|MEASUREMENT_ONLY\|identity.json"` → no matches. Its sections govern identity/provenance, evidence envelope, status model, interval envelope, policy/egress, rebuildability. No conflict. |
| C² rev-6 `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | `f0d070f6…` | **YES** (byte-unchanged) | **Zero** slot/CodeDirectory/`identity.json`/retention-mode matches. Its §28 (L1143–1159, "Swift / re-sign architecture wording") requires preserving "the same **designated-requirement form**" and "a **byte-identical rendered entitlement policy**". This design honours that at the code-signing layer — measured slot −2 binds the same 220-byte Requirements blob — and **this memo's proposal touches neither**: it neither retains nor elides the Requirements blob differently, and it changes no entitlement byte. **No conflict.** |
| rev-9 plan `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | `f6b89017…` | **YES** (byte-unchanged; 2,311 lines) | **Zero matches** for slot/CodeDirectory/retention/`identity.json`/Requirements/DER-entitlements terms. **No conflict.** |

All three blobs reproduce spec §1's declared values exactly. **VERDICT (item 7): CONFIRMED — no claim in
this memo conflicts with `CANONICAL_CONTRACTS.md`, C² rev-6 (blob `f0d070f6…`) or the frozen revision-9
plan (blob `f6b89017…`).** This memo proposes no change to those documents; the amendment is confined to
the revision-6 spec's own §5.2 / §8.2 / §8.3 / §8.5 / §8.7 / §9.5 / §13.1 / §14.2 / §15 text.

---

## 8. Findings ledger

| # | Finding | Verdict |
|---|---|---|
| F1 | `nSpecialSlots = 7`, `nCodeSlots = 16`, `codeLimit = 259392`, page 16384, hashType 2/hashSize 32 | **VERIFIED** (reproduces §8.3 L565) |
| F2 | `sha256(CodeDirectory) = 7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc` | **VERIFIED** (reproduces §8.5 L623) |
| F3 | Superblob: length 7248, count 5, `(type, offset)`-only index at 52/944/1164/1975/2456; 13,216 zero-padding bytes to EOF | **VERIFIED** (reproduces §8.3 L542–556) |
| F4 | Slot −1 → `Info.plist`; −3 → `CodeResources`; −7 → `DER-Entitlements` blob | **VERIFIED** |
| F5 | Slot −5 → the **811-byte Entitlements blob**, not the 803-byte payload | **VERIFIED** (corroborates §8.4 L595–598) |
| F6 | Slot −2 → the 220-byte `Requirements` blob ⇒ §8.7 L654's "its sha256 **is** … −2" is literally true | **VERIFIED** |
| F7 | CMS blob digest `a1e1a5ec…` matches no slot ⇒ §8.7 L655's non-self-anchorability claim holds | **VERIFIED** |
| F8 | Slots −4 and −6 are 32 all-zero bytes with no pre-image among any candidate | **VERIFIED** |
| F9 | The frozen spec explicitly dispositions exactly five slots (−1, −2, −3, −5, −7) and **never** dispositions −4 or −6 | **VERIFIED (defect)** |
| F10 | An honest generation recording the measured 7-entry special-slot table cannot satisfy P20 for −4/−6 under the unqualified reading of §8.2 L519 | **GAP CONFIRMED** (see §3.2 for the permitted, but unmandated, defeating reading) |
| F11 | `identity.json` is declared in **no** schema table; V-12's stated domain therefore cannot bind its field set | **VERIFIED (defect)** — the reason the §5.2(m) V-12 amendment is required |
| F12 | P12 / `SEAL_PROJECTION_ELISION_INVALID` **as frozen** does not cover −4/−6 (P12's quantifier domain is "superblob member" / "elided member") | **VERIFIED (defect)** |
| F13 | P12 is nonetheless the correct carrier: the rule is expressible by amending P12's text, §13.1's condition cell and §14.2 row 11, **reusing the existing id and code** | **YES** (with the counter-argument answered in §4.3) |
| F14 | No table requires a count change: no node/stage/rank/predicate/code/check/gate-row/table is added; §3.3's echoes are untouched; §8.3 L538 disclaims field cardinality | **NO COUNT CHANGE REQUIRED** |
| F15 | §8.3 L540's 759-byte / 265,101-byte computed figures become stale under the `null` representation; both are already declared `NOT_OBSERVED` | **NOTED** — recomputation obligation, **not** a table-proved count change |
| F16 | No conflict with `CANONICAL_CONTRACTS.md` (`c0b665d7…`), C² rev-6 (`f0d070f6…`), rev-9 plan (`f6b89017…`) | **CONFIRMED** |
| F17 | Fixture was **not** present in the lane worktree; read read-only from the main checkout, which is at the **same** base SHA | **SCOPE DEVIATION, DISCLOSED** (§0) |

---

## 9. Effective model / reasoning — observed

Read from the live session runtime record and configuration, not asserted:

```
$ cat ~/.dsh/settings.yaml
agent-default-model:
  provider: deepseek-official
  model: deepseek-flash
  reasoningEffort: high

$ zstd -dc <session>/session.v3.jsonl.zstd | grep -o '"model":"[^"]*"\|"reasoningEffort":"[^"]*"' | sort | uniq -c
  21 "model":"deepseek-flash"
   1 "reasoningEffort":"high"
```

**EFFECTIVE_MODEL = `deepseek-flash` / reasoning `high`** — **OBSERVED and consistent with the spawn
contract**. No self-escalation; no `max`; no nested delegation.

---

## 10. Envelope

```
RB6_VERDICT = REPRODUCED
SLOT_MINUS4_MEASURED_STATE = ALL_ZERO (32 zero bytes, no pre-image among 8 candidates, UNBOUND; inside the retained CodeDirectory at CD offset 252; not dispositioned anywhere in the frozen spec)
SLOT_MINUS6_MEASURED_STATE = ALL_ZERO (32 zero bytes, no pre-image among 8 candidates, UNBOUND; inside the retained CodeDirectory at CD offset 188; not dispositioned anywhere in the frozen spec)
P12_CAN_CARRY_THE_RULE = YES
COUNT_CHANGE_REQUIRED = NO
EFFECTIVE_MODEL = deepseek-flash / high (OBSERVED)
```

`RB6_VERDICT = REPRODUCED` refers to the **measurements**: every CodeDirectory/superblob figure asserted
by the frozen spec at §8.3 L542–566 and §8.5 L623 was independently re-derived from raw fixture bytes and
matched exactly, and the −4/−6 condition asserted by the spawn contract was independently reproduced. It
is **not** a claim that the spec text is sound: F9–F12 are four verified textual defects, and F17 is a
disclosed procedural deviation (fixture absent from the lane worktree).

## 11. Blocker

**None.** The fixture-absence condition is disclosed and worked around read-only; it did not prevent any
required measurement.

## 12. Constraint compliance

No build, no signing, no `codesign` invocation, no live probe, no provider/network activity, no dependency
install, no push, no modification of the spec, authority docs, runtime code, or any other path. Exactly one
file created in this lane's worktree: this memo. No subagent was spawned. No script file was created (the
byte parser ran as a `python3` heredoc on stdin).
