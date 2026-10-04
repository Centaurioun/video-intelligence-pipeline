# LANE-C — Build-Output Seal, `S8`, CDHash Claim, Privacy Projection, Re-Measurement

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision`
**Lane:** `LANE-C-build-output-seal-s8-privacy-projection`
**Mode:** `REVIEW_ONLY` — exactly one file written (this memo). No spec, audit, contract, plan, code,
test, schema, script, `COORDINATOR_STATE.md`, or `main` file was edited. No git write command was issued.
No build, sign, `codesign` mutation, `swift build`, live probe, network/provider call, model download, or
dependency install was performed. No nested delegation.
**Scope:** the build-output seal, `S9`, `S8`, `P9`, the CDHash claim, the retained/elided byte projection,
seal privacy, and later re-measurement — `P-MB-14`, `P-MB-16`, and `FR3` `MB-1`…`MB-5` where they concern
the seal.
**Intended model/reasoning:** provider `deepseek-official`, model `deepseek-flash`, reasoning `high`
(as declared in the spawn contract). **Effective** runtime metadata is `NOT_OBSERVED` from inside this
lane; the parent must verify it before acceptance (AGENTS.md rule 21).
**Authority read in full before any decision:** architecture authority
`docs/audits/2026-09-20-gate0-build-output-identity-architecture-review.md` §2.5, §3, §4, §5, §6.3, §8.2;
frozen spec §1, §3–§16; the final-review closeout; `LANE-F`, `LANE-C`, `LANE-D`, and `FR3` in the
scope-relevant parts; and the producer/controller/verifier sources.

---

## 0. Boundary verification (first, and repository evidence wins)

| Item | Command | Observed | Verdict |
|---|---|---|---|
| `HEAD` | `git rev-parse HEAD` | `edfbd67dac384d417c460a1dc53fd714dc9c9b5f` | **MATCH** contract |
| branch | `git rev-parse --abbrev-ref HEAD` | `controller/gate0/portfolio-v1` | MATCH |
| `main` / `origin/main` | `git rev-parse` | both `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | untouched |
| spec **at HEAD** | `git show HEAD:…design.md \| wc -l` / `git hash-object --stdin` | 774 lines, blob `33278b3b60f2a918cf8143a41503a16d08d0e675`, sha256 `ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42` | **MATCH** the frozen subject |
| spec **working tree** | `git hash-object <path>` | 1159 lines, blob `08fdcf80899af88e05ca1245a09551a06c6169f8` | **DIRTY vs HEAD** |

**Coordination fact (recorded, not acted on).** The shared worktree already contains an **uncommitted**
in-progress A′ revision of the spec (`git status --porcelain` → ` M …design.md`; +985/−600). It mentions
`BUILD_OUTPUT_SEAL_NOT_FROZEN` (6×) and `SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL` (4×). This lane did **not**
touch it. The **frozen normative review subject** is HEAD's 774-line blob `33278b3b…`; the draft is
reviewed below only where it makes a claim inside this lane's scope, labelled **DRAFT@08fdcf80**.

**Pre-existing untracked state preserved unmodified:** `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`,
`macos/stage_b/.build/`.

---

## 1. Re-derived MEASURED figures (exact commands, observed output)

All figures below were produced this turn from the preserved fixture
`.stage-b-build/StageBSandboxRunner.app` and from Git. Every figure reproduces the architecture
authority's §2.5 / §4.2 values; one authority figure is base-dependent (§7, F-10).

### 1.1 Bundle shape and member digests

```
find <APP> -type f | wc -l              → 3
find <APP> -type d | wc -l              → 4
find <APP> -type l | wc -l              → 0
find <APP> -exec xattr {} \; | grep -c . → 0
```
| Member | Bytes | sha256 |
|---|---|---|
| `Contents/Info.plist` | 514 | `eeca4de87622d3415e88a968a1b3faf7df458ca44789c42bda80a9afff154318` |
| `Contents/MacOS/StageBSandboxRunner` | 279,856 | `fa016551103e239a5335d8cf45e62f9b558d2b11d3a83ad2c423a1df9a6e63ef` |
| `Contents/_CodeSignature/CodeResources` | 2,200 | `6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b` |

### 1.2 Signature region and superblob (big-endian, as Apple stores it)

```
Mach-O: ncmds=31, sizeofcmds=4168
LC_CODE_SIGNATURE (0x1d): dataoff=259392, datasize=20464, dataoff+datasize == EOF → true
superblob magic=0xfade0cc0 length=7248 count=5
structural index bytes = 12 (hdr) + 5×8 = 52 ; Σ blob lengths 7196 + 52 = 7248  → exact
```
| Idx | Type | Offset | Length | Blob magic | Absolute file offset |
|---|---|---|---|---|---|
| 0 | `0x00000` | 52 | 892 | `0xfade0c02` | 259,444 |
| 1 | `0x00002` | 944 | 220 | `0xfade0c01` | 260,336 |
| 2 | `0x00005` | 1,164 | 811 | `0xfade7171` | 260,556 |
| 3 | `0x00007` | 1,975 | 481 | `0xfade7172` | 261,367 |
| 4 | `0x10000` | 2,456 | 4,792 | `0xfade0b01` | 261,848 |

### 1.3 `CodeDirectory` and the two identity digests

```
CD sha256 = 7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc   (= CDHash)
CD magic=0xfade0c02 len=892 version=0x20400 flags=0x0
hashOffset=380 identOffset=88 nSpecialSlots=7 nCodeSlots=16
codeLimit=259392 hashSize=32 hashType=2(sha256) platform=0 pageSize=2^14=16384
spare2=0 scatterOffset=0 teamOffset=145 spare3=0 codeLimit64=0
execSegBase=0 execSegLimit=98304 execSegFlags=1
embedded strings: bundle-identifier string 56 B ; team string 10 B, alnum, at teamOffset=145
codesign -dvvv: CDHash=7620baf7… ; CandidateCDHashFull sha256=7620baf7…b8bc ; CMSDigest=7620baf7…
  CodeDirectory v=20400 size=892 hashes=16+7 ; Hash type=sha256 size=32 ; Signature size=4784
  Internal requirements count=1 size=220 ; Sealed Resources v=2 rules=13 files=0
```
**Verified `CodeDirectory` team binding:** the 10-character string at `teamOffset=145` is byte-equal to
the `TeamIdentifier` value `codesign -dvvv` reports → **true**. (Value withheld by policy; boolean and
shape only.)

### 1.4 Slot bindings (all recomputed, not transcribed)

```
all 16 code slots match sha256(exe[k*16384 : min((k+1)*16384, 259392)])   → True
slot −1 = sha256(Info.plist                                        )      → True  (eeca4de8…)
slot −2 = sha256(Requirements blob, 220 B                          )      → True  (e2f4b638…)
slot −3 = sha256(CodeResources, 2200 B                             )      → True  (6686de10…)
slot −4 = all-zero ; slot −6 = all-zero                            → True / True
slot −5 = sha256(Entitlements blob, 811 B                          )      → True  (6938bd98…)
slot −7 = sha256(DER-Entitlements blob, 481 B                      )      → True  (c24c93f8…)
code region [0, 259392) length = 259,392
```
Elided-blob digests retained by the seal: `Requirements` = `e2f4b6380241d5e3a64e4dd6ace814a4ab549304571b881bd5cdb3f8714ddd1f`;
`CMS-Signature` = `a1e1a5ec991d1125fd879d707340a402344f7ae4b7a80c7aaa8dfb129ac22419`
(4,792 B). The CMS digest equals **no** special slot → **not self-anchorable**, confirmed.

### 1.5 `S8` extraction and the entitlements objects

```
codesign -d --entitlements :- <APP> (stdout) → 768 bytes
  sha256 = c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4   (== B1 constant)
  structure: starts `<?xml` (0 leading whitespace) ; slice to first `</plist>` = 767 B ; trailing `\n` = 1
  repeated invocations on this host (≥3) yielded the identical 768-byte stream / identical digest
Entitlements blob = 811 B; payload = blob[8:] = 803 B
  sha256(payload) = 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
  payload byte-identical to .stage-b-build/StageBSandboxRunner.entitlements (803 B) → True
  parsed keys = 3 (app-sandbox, one read-only array key, one read-write array key); no team-identifier key
DER-Entitlements blob = 481 B, magic 0xfade7172
Requirements blob = 220 B, magic 0xfade0c01
CMS blob = 4792 B; signingTime OID 1.2.840.113549.1.9.5 present → true
  RFC-3161 timestamp OID absent ; counterSignature OID absent
  3 certificate validity UTCTime pairs + one depth-8 UTCTime 260915172354Z (= signingTime)
```

### 1.6 Privacy-shape scan (counts and booleans only; no value transcribed)

| Object | email-shape matches | `Apple Development` | `subject.CN` | `/Users/` |
|---|---|---|---|---|
| code region `[0, 259392)` | 0 | 0 | 0 | 11 |
| `CodeDirectory` (892) | 0 | 0 | 0 | 0 |
| `Entitlements` blob (811) | 0 | 0 | 0 | 3 |
| `DER-Entitlements` (481) | 0 | 0 | 0 | 3 |
| `Info.plist` (514) | 0 | 0 | 0 | 0 |
| `CodeResources` (2200) | 0 | 0 | 0 | 0 |
| superblob index (52) | 0 | 0 | 0 | 0 |
| **concatenated projection (264,342)** | **0** | **0** | **0** | 17 |
| `Requirements` blob (220, **elided**) | **1** | **1** | **1** | 0 |
| `CMS-Signature` (4792, **elided**) | **1** | **1** | 0 | 0 |

The retained `CodeDirectory` contains **no** CN/email but **does** contain the 10-character team string
(§1.3). This is the source of finding **F-1**.

### 1.7 Denominator and size figures

```
git ls-tree -r -l HEAD | awk '{s+=$4;n++} END{print n,s}'          → 674 files, 8,011,923 B
git ls-tree -r -l 59b8bfaeeab9aa74763543755c38ca4384102687 …       → 666 files, 7,565,418 B
git grep -l -F "/Users/yusuf" -- . | wc -l                          → 206
```
The authority's `7,565,418` reproduces exactly at its own base `59b8bfae`; at `edfbd67` the tracked total
is `8,011,923`. No defect — base drift only (F-10).

### 1.8 A deterministic payload→`S8` transform *is* provable on this fixture

```
normalize(payload) := payload.replace(b'"http://www.apple.com/DTDs/PropertyList-1.0.dtd"',
                                      b'"https://www.apple.com/DTDs/PropertyList-1.0.dtd"')
                      then b"".join(line.strip() for line in …splitlines()) + b"\n"
normalize(payload) length = 768 ; equals codesign stdout → True
sha256 = c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  (== B1 constant)
```
The only non-whitespace divergence between the two byte streams is the DTD system-literal scheme
(`http` in the rendered file vs `https` in the `codesign` re-serialization). This is a **fixture-proven,
`codesign`-implementation-dependent** transform and must be an **extra, non-load-bearing** check (or a
cross-check only). It is **not** a general law.

---

## 2. Retained / elided projection (exact byte counts)

**Normative law:** the seal retains a **privacy-reduced flat projection**, *never* the complete signed
`.app` tree. The sentence "the exact signed bundle is retained" must never be written.

### 2.1 Retained byte-exact

| # | Retained byte-exact | Bytes | Role |
|---|---|---|---|
| 1 | executable code region `[0, codeLimit)` = `[0, 259392)` | 259,392 | makes the 16 code slots re-verifiable |
| 2 | `Contents/Info.plist` | 514 | bound by special slot −1 |
| 3 | `Contents/_CodeSignature/CodeResources` | 2,200 | bound by special slot −3 |
| 4 | superblob structural index (12-B header + 5×8-B entries) | 52 | superblob length/count + per-blob type/offset |
| 5 | `CodeDirectory` blob | 892 | `sha256` **is** the CDHash identity |
| 6 | `Entitlements` blob (8-B header + 803-B payload) | 811 | bound by special slot −5; source of the payload |
| 7 | `DER-Entitlements` blob | 481 | bound by special slot −7 |
| | **Sub-total, rows 1–7** | **264,342** | |
| 8 | `identity.json` (manifest; see §5) | 759 (computed canonical form) | declared projection manifest |
| | **Total governed projection (rows 1–8)** | **265,101** | |
| | compressed (zlib level 6) | **70,154** | 0.876 % of the 8,011,923 tracked bytes at HEAD |
| | compressed (zlib level 9) | 69,700 | |

The raw sub-total `264,342` is exact and reproduces the authority's figure. The authority's quoted
"264,342" is the sub-total of rows 1–7 and **excludes** `identity.json`; a draft that labels it "Total
retained" while also listing row 8 is internally inconsistent (**F-6**).

### 2.2 Elided → digest only

| Elided | Bytes | Retained binding | Honest limit |
|---|---|---|---|
| `Requirements` blob | 220 | its `sha256` **is** `CodeDirectory` special slot −2 (`e2f4b638…`) | the digest is authentic to the retained, CDHash-anchored `CodeDirectory`; the bytes are gone, so a later auditor **cannot** re-hash the pre-image and **cannot** read the DR expression or the leaf CN |
| `CMS-Signature` blob | 4,792 | an exact digest recorded in the seal (`a1e1a5ec…`); the CMS signs the `CodeDirectory`, not vice versa | **not self-anchorable**; the auditor may compare the recorded value only. Certificate chain, leaf CN, email, `signingTime`, validity windows, and revocation state are **unavailable by design**; `codesign --verify` **cannot** be re-run |

**Normative sentence (required):** *A retained digest of an elided object is evidence of the digest
recorded at seal time. It is not evidence that a later auditor can reconstruct, re-hash, or semantically
inspect the elided bytes.* The elisions are not redactions of retained evidence; they are a canonical
projection whose elisions are themselves digest-anchored.

### 2.3 Structural note on row 4 (**F-5**)

The 52 bytes are `{superblob magic, length, count}` (12) plus five `{type, offset}` entries (40). They do
**not** literally carry "length, magic per indexed blob". For the retained blobs, magic/length live in
each blob's own retained 8-byte header. For the two elided blobs they are recoverable only by rule:
magic is fixed by the type constant (`0xfade0c01`, `0xfade0b01`) and length by offset arithmetic
(`len(Requirements) = 944→1164 = 220`; `len(CMS) = 7246→7248-end = 4792`). The normative text must state
that derivation rule, or record both fields in `identity.json` (+16 B per elided blob).

---

## 3. Two-class re-verifiability

**Class I — independently re-verifiable from `B`'s tree alone** (pure arithmetic, no `codesign`, no
certificate):

1. sha256 of every retained member listed above.
2. `sha256(CodeDirectory)` equals the recorded `cd_identity` — the CDHash.
3. all 16 code slots recomputed from the retained code region with the retained `codeLimit` and page size.
4. special slots −1, −3, −5, −7 recomputed from retained members; −4 and −6 confirmed zero.
5. `CodeDirectory` structural fields (`nCodeSlots=16`, `nSpecialSlots=7`, `codeLimit=259392`,
   `pageSize=2^14`, `hashType=2`, `hashSize=32`) mutually consistent with the retained bytes.
6. the embedded bundle-identifier string and the embedded 10-char team string read from the retained CD.
7. superblob structural arithmetic: `Σ lengths + 52 == 7248`; each blob 8-byte aligned; elided lengths by
   offset difference.
8. `entitlements_blob_digest` recorded in `identity.json` equals the retained CD slot −5 (this verifies
   the **retained** payload against the retained CD).
9. the **recorded** slot −2 value equals `identity.json`'s recorded `requirements_slot_digest` (an
   equality of two recorded values — **not** a pre-image check).

**Class I′ — re-verifiable only from `S13`'s tree, not from `B`'s tree** (`S13 ⊇ B`):

10. `sha256(S8_VERIFIER_EXTRACTION_BYTES) == c6e5d058…` (B1), **because the 768 `S8` bytes are produced at
    `N5`, after `N4b`, and are retained in `S13`'s tree — not in `B`'s tree**; `S8` cannot be a member of
    `B` without violating the ordinal order.
11. `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`.
12. `len(S8) == 768`.

**Class II — retained seal-time measurement only (NOT reconstructable later):**

1. the `Requirements` blob's 220 bytes and any semantic reading of them (DR expression, leaf CN); the
   pre-image of slot −2 can never be re-hashed.
2. the `CMS-Signature` blob's 4,792 bytes: certificate chain composition, leaf common name, email,
   `signingTime`, certificate validity windows, revocation/expiry state, and **signature validity** —
   `codesign --verify --strict` is impossible from retained bytes.
3. the certificate-subject value behind the recorded CMS digest.
4. whether the elided pre-images ever hashed to the recorded digests.
5. the produced bundle's directory layout, file modes, xattrs, ACLs, and symlink-ness: the projection is
   flat and does not retain them. (The **fixture** has 3 files / 4 dirs / 0 symlinks / 0 xattrs, measured;
   the projection does not carry that shape.)

**Explicitly NOT Class II:** the team identifier and the bundle identifier are **re-readable from the
retained `CodeDirectory`** — they belong to Class I. This is exactly why the "no team identifier is
retained" claim fails (**F-1**).

---

## 4. Normative drafts

### 4.1 `P9` — final wording (predicate that binds `S8`/`S9` to the seal)

> **`P9` — Sealed build-output measurement binding.** `S9` is created at `N4b` as commit `B` with
> `parent(B) = S7`, whose tree is `S7`'s tree plus **exactly** the normative projection path set `Π` — a
> verifier constant, never a producer-authored list — and nothing else. `B`'s commit SHA is `S9`'s
> identity and is the **one lawful measurement subject**. At `N5`, resolved from the object database
> alone, with **no caller-supplied argument** and **no producer-authored path, boolean, or inventory**
> participating in the selection:
> (i) for every `p ∈ Π`, `git cat-file -p B:<p>` is byte-identical to the projection member sealed at
> `N4b` and to the corresponding bytes of the bundle at the verifier-constructed, generation-scoped,
> `O_EXCL` sealed destination;
> (ii) `sha256(CodeDirectory)` recomputes to the `cd_identity` recorded in the seal, every code slot
> recomputes against the retained code region, and every retained special slot recomputes against its
> retained member;
> (iii) `S8` is produced by the operational extraction on the sealed destination **at that instant**,
> after (i) re-confirms the destination still equals `B`'s tree; `sha256(S8)` is recorded.
> `S8` and `S9` are therefore measured from **one** artifact: the bundle `N4a` produced and `N4b` sealed.
> A bundle whose bytes differ from `B`'s tree fails closed with `SIGNED_BYTES_NOT_VERIFIER_DERIVED`; a
> seal that was not created, or a member re-read from `B` that disagrees, fails closed with
> `BUILD_OUTPUT_SEAL_NOT_FROZEN`.
> **A later independent re-measurement** performs, from `B`'s tree plus the `S8` blob retained in `S13`'s
> tree: every Class-I check of §3, the two elision-digest equalities, and `sha256(S8) == c6e5d058…`. No
> `codesign` re-execution and no certificate are required for Class I. The auditor **cannot** re-hash the
> elided `Requirements`/`CMS` pre-images or inspect them semantically.

*Renumbering warning (F-11):* at the frozen base this predicate is `P9`; the concurrent draft assigns the
same content to `P11` (its `P9` is "sign-time byte binding"). Whichever numbering survives, the revision
must update every cross-reference and must not leave the old producer-path derivation in place.

### 4.2 `S8` — final definition draft (two distinct objects)

> **`S8`** comprises two distinct, separately named objects, and byte identity is never substituted for
> parsed equality:
>
> - **`EMBEDDED_ENTITLEMENT_PAYLOAD`** — the **803-byte payload** `Entitlements_blob[8:]` of the
>   **811-byte** `Entitlements` blob retained byte-exact in `B`'s tree. `MEASURED` on the fixture:
>   `sha256 = 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1`, and it is **byte-identical**
>   to the standalone rendered entitlements file (`S2`).
> - **`S8_VERIFIER_EXTRACTION_BYTES`** — the operational `codesign -d --entitlements :-` **stdout**: from
>   the first `<?xml` to the first `</plist>` inclusive, plus **one** trailing newline. `MEASURED`: 768
>   bytes, `sha256 = c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`. It is captured at
>   `N5` from the sealed destination and retained byte-exact in `S13`'s tree.
>
> `B1` is byte-exact on the extraction: `sha256(S8_VERIFIER_EXTRACTION_BYTES) == c6e5d058…`.
>
> Lawful relations: **(1)** `parsed(S8_VERIFIER_EXTRACTION_BYTES) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`
> — semantic, not byte; **(2)** `sha256(Entitlements_blob) == CodeDirectory` special slot **−5**, which
> binds the retained payload to the retained `CodeDirectory`; **(3)** `bytes(S2) ==
> bytes(EMBEDDED_ENTITLEMENT_PAYLOAD)` on the fixture, which makes the embedded payload the canonical `S2`
> form.
>
> **Extra, non-load-bearing check.** A deterministic transform from the retained payload to the exact `S8`
> bytes was demonstrated on the preserved fixture: rewrite the DTD system literal `http://`→`https://`,
> strip per-line whitespace, join without newlines, append one `\n` → 768 bytes whose sha256 is the B1
> constant. It is classified `NON_LOAD_BEARING`, must never be constitutive of `B1`, and must not cause an
> honest bundle to fail on a different `codesign` serialization.

### 4.3 Named seal-boundary failure code

`BUILD_OUTPUT_SEAL_NOT_FROZEN` — commit `B` was not created as specified, or a projection member re-read
from `B` disagrees with the sealed bytes. Evaluated at `N4b` (re-asserted at `N5`). Fail closed. It is a
genuinely distinct concept from `PREBUILD_ANCHOR_NOT_FROZEN` and must not be folded into it. A separate
binding failure remains `SIGNED_BYTES_NOT_VERIFIER_DERIVED`.

---

## 5. Privacy field-class rules and the retained `identity.json` field list

### 5.1 Field-class rules

| Field class | Rule |
|---|---|
| human-readable certificate common name | **FORBIDDEN** in any new tracked artifact, in any generation, for any reason |
| email address | **FORBIDDEN** |
| personal name | **FORBIDDEN** |
| full designated-requirement expression (`anchor apple generic`, `certificate leaf …`, identifier-and-certificate forms) | **FORBIDDEN**; only the `CodeDirectory` slot −2 digest may be retained |
| raw host discovery bytes, and any digest/fingerprint of them | **FORBIDDEN** in tracked evidence |
| certificate-subject digest | **NOT RETAINED**, and the recorded CMS-blob digest must never be described as a "certificate-subject digest" |
| 10-character team identifier | **PERMITTED, and unavoidable**: it is embedded in the retained `CodeDirectory` (`teamOffset=145`) and cannot be removed without destroying the CDHash pre-image. It is an opaque organizational identifier, not a personal value, and no separate copy may be added to `identity.json`. Any rule saying "no team identifier may be retained" is **unsatisfiable** while the CD is retained (**F-1**) |
| absolute-path strings in the retained entitlements / code region | permitted; **206** tracked files already contain the local-path substring (measured), so this is not a net-new class |

`V-12`'s or `P17`'s scan must be scoped to **declared, textual, or projected** members and must either
exclude the `CodeDirectory`'s structural team string or assert it equals the declared expected team value.
A generic "scan for an unknown 10-char team string inside a binary blob" is not implementable and would
either miss the string or fail every honest bundle.

### 5.2 `identity.json` — proposed closed field set, each with its consumer

Canonical form: UTF-8, sorted keys, no insignificant whitespace, one trailing newline. No CN, email,
personal name, DR expression, certificate-subject digest, or duplicate team identifier. No path inside
`B`'s tree may record `B`'s own SHA (no fixed point) — the same rule as `S7`.

| Field | Bytes (form) | Consuming predicate |
|---|---|---|
| `schema` | string | projection-schema check |
| `projection_version` | int | projection-schema/version check |
| `cd_identity_algorithm` | `"sha256"` | `P9` (CDHash recomputation) |
| `cd_identity` | 64 hex | `P9` |
| `code_limit` | int (259392) | `P9` / projection integrity (code-slot recomputation) |
| `page_size_log2` | int (14) | `P9` / projection integrity |
| `hash_type` | int (2) | projection integrity |
| `hash_size` | int (32) | projection integrity |
| `n_code_slots` | int (16) | projection integrity (completeness) |
| `n_special_slots` | int (7) | projection integrity (completeness) |
| `requirements_slot_digest` | 64 hex | elision binding (must equal CD slot −2) |
| `cms_digest` | 64 hex | elision binding; signing-identity derived-value comparison |
| `entitlements_blob_digest` | 64 hex | elision/retention binding (must equal CD slot −5) |
| `s8_extraction_len` | int (768) | `B1` shape check |
| `s8_extraction_digest` | 64 hex | `B1` |
| `superblob_length` | int (7248) | projection integrity (structural arithmetic) |
| `bundle_identifier` | string | signing-identity derived-value comparison |

17 fields; canonical serialization with the measured values = **759 bytes**. Two fields must be
`RETAINED_SEAL_TIME_MEASUREMENT_ONLY` if they cannot be recomputed (`cms_digest` compared as a recorded
value; `requirements_slot_digest` compared as a recorded value). A field that merely duplicates a value
derivable from retained bytes (e.g. `cd_identity`, `entitlements_blob_digest`) is admissible only as a
**declared cross-check**, never as an independent anchor — otherwise it is an `I-10` unconsumed/duplicate
field.

---

## 6. CDHash wording law

**Precise term:** `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` = `sha256(CodeDirectory)` together with
`codeLimit`, the page size, the code-slot digest set, and the special-slot digest set, all as sealed.
On the fixture it is `7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc`.

**What MAY be said**

- The retained `CodeDirectory` digest is stable against **signing-time / CMS variation when all
  `CodeDirectory` inputs are unchanged** — the code pages, the entitlements, the requirements, the other
  special slots, and the `CodeDirectory`'s own embedded fields.
- The CMS `SignedData`'s `messageDigest` attribute equals the CDHash (`CMSDigest=7620baf7…`), i.e. **the
  CMS signs the `CodeDirectory`, not vice versa**.
- The `CodeDirectory` contains **no time field** (measured: none of the parsed fields is a timestamp), so
  a re-sign at a different instant with identical inputs leaves it byte-identical.

**What MAY NOT be said**

- ❌ "CDHash is re-sign invariant" (unqualified). A changed `Requirements` blob changes special slot −2; a
  changed entitlement set changes slot −5; a changed code page changes a code slot; each changes the CD
  and therefore the CDHash.
- ❌ "CDHash changes only if the code changes."
- ❌ "CDHash identifies the signed bundle" or "CDHash proves the signature is valid." It identifies a
  `CodeDirectory`; signature validity requires the elided CMS and **cannot** be re-verified from the
  projection.
- ❌ "The `CodeDirectory` is PII-free." It embeds the 10-character team identifier.
- ❌ "Byte-reproducibility of the signed bundle holds." The CMS carries an authenticated `signingTime`
  (`UTCTime 260915172354Z`) and there is no RFC-3161 timestamp and no `SOURCE_DATE_EPOCH` equivalent for
  `codesign`; the signed-bundle bytes are not reproducible by construction.
- ❌ Any conflation of the Git object identity (commit `B`'s SHA) with the code-signing structural
  identity. They are two distinct layers.

Additional measured nuance: the code region includes the `LC_CODE_SIGNATURE` load command
(`dataoff=259392`, `datasize=20464`), so a signature whose length differs changes the code region — and
therefore can change the CDHash — even with identical code and entitlements.

---

## 7. Findings

**F-1 — MATERIAL / contradicts a normative claim (DRAFT@08fdcf80 §7.9 and §11.4; and any A′ text with
the same sentence).** The retained `CodeDirectory` (projection row 5, mandatory for CDHash) **embeds the
10-character team identifier** at `teamOffset=145`, and the embedded string is byte-equal to the
`TeamIdentifier` reported by `codesign`. Therefore the projection **does** retain the team identifier.
Sentences such as "the retained projection carries … no team identifier" and the field-class row
"team identifier | NOT RETAINED" are **false as measured**. `P17`'s scan is also defective: it cannot
generically detect an unknown 10-char team string inside a 892-byte binary blob, and if implemented by
reading `teamOffset` it would fail every honest bundle. Because the CD cannot be elided without
destroying the CDHash pre-image, the only lawful resolution is to **permit** the team identifier in its
single structural home (the CD) and scope the privacy scan to declared/textual/projected members. A
strict "no team identifier may be retained" rule is **unsatisfiable** under A′.

**F-2 — MATERIAL / ordering (`I-6`) (frozen-base `S4` at `N1`; DRAFT §11.4/P15).** The "derived
signing-identity values" include the designated-requirement digest (CD slot −2) and the CMS digest. Both
are **post-build** values: the `Requirements` blob and the `CMS-Signature` blob exist only after
`codesign` runs at `N4a`. `S4` is created at `N1`, **pre-build**. No pre-build artifact may depend on a
post-build value. `P15`'s statement that "the derived opaque values in `S4` equal the verifier's re-read
of `B`'s tree" is therefore unsatisfiable for those two values. Fix: `S4` may carry only a pre-build
**expectation** (e.g. expected bundle identifier / expected team identifier); the post-build derived
digests belong to the seal (`identity.json`) and are compared to `S4`'s expectation, never stored back
into `S4`.

**F-3 — MATERIAL / precise mislabel (frozen-base architecture §4.2; DRAFT §7.6).** `EMBEDDED_ENTITLEMENT_PAYLOAD`
is described as "the sealed `Entitlements` blob payload" but measured as **811 bytes**, which is the
**whole blob** (8-byte header + payload). The **payload is 803 bytes** (`sha256 3a2c93d0…`); the blob is
811 (`sha256 6938bd98…`, = slot −5). `plistlib.loads` on the 811-byte blob fails; the parsed-equality
relation must be defined on the 803-byte payload. The normative text must define both objects and their
byte counts exactly.

**F-4 — MATERIAL / overclaim (frozen-base architecture §4.3 row 9; DRAFT §7.5 class (i)).** "Re-derive
`S8` from the retained `Entitlements` blob and evaluate `P8` against the constant" / listing "the `S8`
re-derivation and B1" as independently re-verifiable **from `B`'s tree** is an overclaim. `S8` is
produced at `N5`, **after** `N4b`, so it cannot be in `B`'s tree without violating the ordinal order; it
is retained in `S13`'s tree only. `B1` is re-verifiable from `S13`'s tree (Class I′) or from `B`'s tree
only via the **non-load-bearing** transform of §1.8. The two-class table must name the tree for each row.

**F-5 — LOCAL / under-specified (architecture §4.2; DRAFT §7.3 row 4).** The 52-byte "superblob
structural index" carries the header and per-blob `{type, offset}` only; "length, magic per indexed blob"
are not literally retained for the two elided blobs. State the derivation rule (fixed type-constant magic;
length by offset arithmetic) or record them in `identity.json` (+16 B).

**F-6 — LOCAL / incomplete total (architecture §4.2; DRAFT §7.3).** The `264,342` figure is the sum of
rows 1–7 and excludes row 8 (`identity.json`), yet is labelled the retained total. Measured total with a
759-byte canonical manifest is **265,101**. Row 8 also names no fields, no encoding, no size bound, and no
per-field consumer — an `I-10` gap. Use §5.2's closed field set.

**F-7 — LOCAL / under-specified (projection layout and `S8` derivation).** The normative text never
defines the projection's Git layout or path set `Π`, nor how a *sub-range* of a file (`[0, codeLimit)`) is
stored as a blob. `Π` must be a normative verifier constant naming flat extraction members. Separately,
"DRAFT §7.6: `S8` is derived at `N5` from the retained payload" conflates the operational `codesign`
extraction (which requires the signed bundle at the sealed destination) with a pure function of the
retained payload. `S8` is captured at `N5` on the destination after re-confirming the destination equals
`B`'s tree; the transform is a separate non-load-bearing cross-check.

**F-8 — LOCAL / class assignment (DRAFT §7.5 class (ii)).** Listing "the derived signing-identity values"
wholesale as `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` is wrong: the bundle identifier and the 10-char team
identifier **are** re-readable from the retained `CodeDirectory` and belong to Class I. Only the CMS
digest (as a pre-image) and any certificate-subject value are Class II.

**F-9 — POSITIVE reconciliation (resolves `MB-4`/`LD-6` splice).** The 803-byte `Entitlements` blob
payload is **byte-identical** to the standalone rendered entitlements file `S2`
(`sha256 3a2c93d0…`), while the `codesign` extraction is a different 768-byte object
(`sha256 c6e5d058…`). Declaring the embedded payload to **be** the canonical `S2` byte form closes the
"two competing representations of one policy" ambiguity by definition, instead of leaving a byte-exact
predicate that fires on a benign re-serialization.

**F-10 — NOTE / base drift.** The authority's `7,565,418` tracked bytes and "198 tracked files" were
measured at base `59b8bfae`; at `edfbd67` the figures are `8,011,923` and `206`. Both reproduce exactly at
their own bases. The draft's `206` is correct at HEAD. No defect; the two bases must not be compared
without stating the base.

**F-11 — NOTE / renumbering hazard.** At the frozen base the seal-binding predicate is `P9`; the
concurrent draft assigns that content to `P11` and reuses `P9` for sign-time byte binding. The revision
must not leave stale references (the architecture authority's §6.3 text and the frozen spec's
`P9`/§9.7/§12.2 rows all cite `P9`).

**F-12 — NOTE / `LD-6` splice remains live.** The tracked `C07` record names the 803-byte standalone
file as its `source` while recording the 768-byte extraction digest. Retaining both objects and defining
them distinctly (F-9) makes the splice visible; the tracked record itself is outside this lane's write
authority and remains a standing obligation.

**F-13 — Impossible / unsatisfiable claims, stated exactly.**
(i) "No team identifier is retained" is unsatisfiable with the `CodeDirectory` retained (F-1).
(ii) "The exact signed bundle is retained" must never be written; A′ retains a flat projection.
(iii) "A later auditor can reconstruct or semantically inspect the elided `Requirements`/`CMS` blobs" is
false by design.
(iv) "`sha256(S8)` is re-verifiable from `B`'s tree alone" is false without the non-load-bearing transform.

---

## 8. `NOT_OBSERVED` items and honest attestation

**Not performed / not verified:**

1. No build, sign, `codesign` mutation, `swift build`, launch, repeatability walk, live probe,
   network/provider call, model download, or dependency install. No `PASS` is claimed for anything.
2. No runtime certification of any generation; no sealed destination, commit `B`, `identity.json`, or
   projection member exists on disk. The `759`-byte `identity.json` figure is a **computed** canonical
   serialization of §5.2's proposed field set, not an observed artifact.
3. `codesign`'s XML serialization was observed on **this host only**. The `http`→`https` DTD rewrite is
   fixture-local and `codesign`-version-dependent; other macOS/`codesign` versions are `NOT_OBSERVED`.
4. Re-sign stability of the CDHash was reasoned from the parsed field set and the presence of
   `signingTime`; no re-sign was performed (prohibited), so end-to-end re-sign invariance is `NOT_OBSERVED`.
5. Certificate-chain composition beyond "3 validity pairs and 3 `Authority` lines" and revocation/expiry
   status are `NOT_OBSERVED`; the CN/email values were deliberately not decoded or transcribed.
6. `P16`'s `PERMITTED_ENTITLEMENT_KEYS` constant (FR3 `MB-1`) and the remaining out-of-scope predicate
   families were not re-derived.
7. The concurrent uncommitted draft (`08fdcf80`) was reviewed only within this lane's scope; its other
   sections, its completeness, and its other lanes' findings are out of scope.
8. File modes, xattrs, ACLs, symlink-ness, APFS case/normalization behavior, and hardlink/mount behavior
   were not re-measured beyond "0 symlinks / 0 xattrs on the fixture".
9. Effective model/reasoning runtime metadata is `NOT_OBSERVED` from inside this lane.
10. One transient scratch file **outside** the worktree (`/tmp`) was used once for a byte count and
    deleted; no repository file was created or modified except this memo.

**Attestation.** Every figure in §1 was produced by a command run in this turn against the preserved
fixture and the Git object database; every digest, size, offset, and boolean above is a transcription of
observed output, not of a prior claim. Where a prior claim and repository evidence disagreed (tracked-byte
denominator, team-identifier retention, `S8` re-verifiability), repository evidence is reported. No
personal value (certificate common name, email address, personal name, or team identifier string) was
transcribed into this memo or into any quoted command output; only boolean/shape properties are recorded.
No spec, audit, contract, plan, code, test, schema, script, `COORDINATOR_STATE.md`, or `main` content was
written. No git write command was issued. `HEAD` remains
`edfbd67dac384d417c460a1dc53fd714dc9c9b5f`; the pre-existing dirty spec draft was neither created,
modified, nor reverted by this lane.

---

`LANE_C_COMPLETE`
