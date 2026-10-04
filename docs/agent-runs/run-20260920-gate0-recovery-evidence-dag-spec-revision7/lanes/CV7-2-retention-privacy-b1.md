# CV7-2 — Retention / Privacy / B1 certification (REVIEW_ONLY)

**Lane id:** `CV7-2-retention-privacy-b1`
**Run id:** `run-20260920-gate0-recovery-evidence-dag-spec-revision7`
**Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision7/CV7-2-retention-privacy-b1`
**Worktree:** `<lane-root>/run-20260920-gate0-recovery-evidence-dag-spec-revision7/lanes/CV7-2-retention-privacy-b1`
**Write mode:** `REVIEW_ONLY` — exactly one file written (this memo). No spec edit, no other path, no push.
**Model / reasoning contract:** `deepseek-flash` / `high`. No nested delegation performed.
**Subject:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` @ freeze commit
`9c9d1f7e63b7015cf628aadfd493210a430c02f7`.

## 0. Verdict

```
CV7_2_VERDICT = CV7_2_CERTIFIED
FREEZE_COMMIT = 9c9d1f7e63b7015cf628aadfd493210a430c02f7
SPEC_BLOB     = c2011ad8874a24d8d3459e20cf6d89d53472ccc1
SPEC_SHA256   = c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
SPEC_LINES    = 1494
A_PRIME_UNCHANGED / B1_UNCHANGED / S8_UNCHANGED / SLOTS_UNCHANGED / P20_UNCHANGED / V18_UNCHANGED / PRIVACY_UNCHANGED = YES / YES / YES / YES / YES / YES / YES
MATERIAL_BLOCKERS = NONE
EFFECTIVE_MODEL = deepseek-flash / high  (provider deepseek-official)
```

Independently re-derived; no prior memo, closeout or lane result was trusted as evidence. Where a prior
finding is mentioned it is only to attribute a pre-existing observation, never to substitute for a check.

---

## 1. Freeze identity (independently re-derived)

Worktree `HEAD` equals the freeze commit exactly and the working tree was clean at start:

```
$ git -C <worktree> rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-recovery-evidence-dag-spec-revision7/CV7-2-retention-privacy-b1
$ git -C <worktree> rev-parse HEAD
9c9d1f7e63b7015cf628aadfd493210a430c02f7
$ git -C <worktree> status --porcelain
(empty)
```

Spec identity at that commit (path `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`):

```
$ git rev-parse 9c9d1f7e...:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
c2011ad8874a24d8d3459e20cf6d89d53472ccc1
$ shasum -a 256 <worktree file>
c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
$ git cat-file blob 9c9d1f7e...:<spec> | shasum -a 256
c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b   # worktree bytes == blob stream
$ wc -l  -> 1494        $ wc -c -> 143261
```

Predecessor revision 6 (`70ed8b67437a562d4fbe57193b1e3929822c6db6`) independently confirmed to carry the
declared spec blob and a distinct byte stream:

```
$ git rev-parse 70ed8b67...:<spec>  -> 93f334a07625a6ef74082c7c14b2ea156d36e969   # matches the assigned r6 blob
$ git cat-file blob 70ed8b67...:<spec> | shasum -a 256
d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
$ lines -> 1501
```

## 2. Change-set bound of the r7 revision

`diff -u r6 r7` yields `31 insertions / 38 deletions` and `cmp` reports the first difference at char 76,
line 1 (the document title's revision label). All 38 removed and all 31 added lines were enumerated
explicitly (not merely diffed by hunk) and each was read:

| Region | r7 change | Retention/privacy/B1 content |
|---|---|---|
| Title / run / predecessor block (r6 1–22 → r7 1–22) | revision-6 → revision-7 identity bookkeeping | none |
| §1.1.A–C (r6 54–66 → r7 54–66) | current-revision, predecessor and disposition relabelling | none |
| **§3.3 paragraph deletion** (r6 248–255) | removed the "**Authority citation form**" paragraph | **none** |
| §14.3 (r6 1310, 1321 → r7 1302, 1313) | refreshed this revision's spec-writing base SHA to `a7cbe6ab…` | none |
| §17 (r6 1464–1466 → r7 1456–1459; 1490 → 1483) | replaced the §17 echo of the deleted paragraph with a narrowed statement ("Section numbers are navigational prose, not authority") and `revision-6` → `revision-7` | none |

A token scan of every removed and added line for `retention|retain|P12|P20|V-18|privacy|personal|B1|
MEASUREMENT_ONLY|entitlement|Mode A|Mode B|slot|digest|team|identifier` returns no normative retention,
privacy or B1 statement: the only matches are commit-SHA/base-SHA bookkeeping lines in the header and §14.3.

Tree-wide, the r7 commit changed only two tracked paths — the spec and `docs/gates/gate0/COORDINATOR_STATE.md`
— and added the revision-6 run artifacts. `git diff --name-status 70ed8b67… 9c9d1f7e…`:

```
A docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/certification-closeout.md
A docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/CV6-1-graph-predicate-gate.md
A docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/CV6-2-s9-slots-retention-privacy.md
A docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/CV6-3-record-identity-history.md
A docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/CV6-4-complete-adversarial.md
A docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/RA6-revision-identity.md
A docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/RB6-special-slot-p20.md
A docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/RC6-anti-selector-instrument.md
A docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/S-R6-state-reconciliation.md
A docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/ledger.md
M docs/gates/gate0/COORDINATOR_STATE.md
M docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
```

No schema, fixture, script or contract path changed. The §3.3 deletion is therefore the only *content*
deletion in the revision, and it deleted no retention rule (see §4 below).

## 3. Per-surface byte-identity (r6 → r7)

Section bodies were extracted by exact `##`/`###` heading boundaries from both byte streams and hashed
with `sha256`. The parser yields **71 sections in each revision, in the same order**, of which **66 are
byte-identical** and exactly **5 differ**: `(prelude/header)`, `§1.1`, `§3.3`, `§14.3`, `§17` — i.e. exactly
the change set of §2 above. Every required retention/privacy/B1 surface lies outside those 5.

| Required surface | r6 sha256 | r7 sha256 | r7 lines | Identical |
|---|---|---|---|---|
| §2 in full — A′, `OD-1(a)`-only (heading + §2.1/§2.2/§2.3) | `9c103e902a9f08931edef3a1fe895c7073bbc08dc0d9460d946a5804bba9e469` | *(same)* | 112–188 | **YES** |
| §5.2 `TABLE-PREDICATES` (contains `P12`, `P20`) | `07712ec66ed37f299db7d2b5d8157d562cdd44014cea5db9a4ae4458712b847a` | *(same)* | 407–454 | **YES** |
| §8.3 retained projection + seven-special-slot disposition | `71a31214450104ea9f6d55dadaf85173446179340868a28f40333aafea204f22` | *(same)* | 564–639 | **YES** |
| §8.4 `S8` model, B1 constant, parsed-equality | `48b92ec59055e1488d6908065ea558fd1720f772911b83610aa2c654bbecc186` | *(same)* | 641–687 | **YES** |
| §8.5 `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` | `dfb03d181d894ad2bad942c669a9624ee2c8e5949cd2511893e94bbd6b68228e` | *(same)* | 689–699 | **YES** |
| §8.7 two-class re-verifiability statement | `8bc9cb888d4fa51375a4bca8b87a53ce51a05a118ac1453d8dfacae190a422b4` | *(same)* | 723–748 | **YES** |
| §9.5 retention rule `P20` + `MEASUREMENT_ONLY_DIGEST_KEYS` | `897670736b6712812cbfc4742f5697237f15d7776802cef9b8e315cb90ea9189` | *(same)* | 798–867 | **YES** |
| §9.7 entitlement allowlist constants | `758d3c50dc8e2713e9c7c4234e82a999a5a9426f86580acb6686fa896cf580cf` | *(same)* | 880–911 | **YES** |
| §10.2 B1 model and the normative constant | `a8441e380a7464784f625e3efee00160949ea243a768cd0087c822d7ccece7cf` | *(same)* | 925–936 | **YES** |
| §12 in full — privacy (heading + §12.1…§12.6) | `c1303a46b601bae30e949aaa93d858b5e8b22f663a2706b62142a5367d7d13cb` | *(same)* | 1000–1165 | **YES** |
| §15 `TABLE-VERIFICATION-CHECKS` (contains `V-18`) | `d701ce7d34c248538eb9520ea694ba52dbbeb6603faf652183f238280aca5fba` | *(same)* | 1350–1394 | **YES** |

Supporting sub-surfaces, all identical: §12.1 `025ec4477f43ff17…`, §12.2 `36a1ab752a34d345…`,
§12.3 `a158bc32df583bb0…`, §12.4 `bf95b919b377a8b9…` (the single normative privacy rule), §12.5
`244a7e2b987bdf98…`, §12.6 `95013c1fe73a81e4…`; plus §2.1 `869f80ff…`, §2.2 `92a5799c…`, §2.3
`c3ffdcfa…`, §7.4 `c97d4fe0…`, §9.2 `4e449de7…`, §11 `ec21bfea…`, §10.3 `25a1ff84…`.

Constant/identifier occurrence counts are also identical between the two byte streams, so nothing was
dropped from a retention surface by the deletion: B1 constant `c6e5d058…` 2/2; CodeDirectory identity
`7620baf7…` 1/1; payload sha prefix `3a2c93d0` 1/1; `MEASUREMENT_ONLY_DIGEST_KEYS` 7/7;
`RETAINED_SEAL_TIME_MEASUREMENT_ONLY` 5/5; `P12` 10/10; `P20` 21/21; `V-18` 2/2; `P13` 5/5; `P8` 3/3;
`P9` 2/2; `EVIDENCE_NOT_RETAINED` 6/6; `SEAL_PROJECTION_ELISION_INVALID` 5/5;
`EMBEDDED_ENTITLEMENT_PAYLOAD` 7/7; `S8_VERIFIER_EXTRACTION_BYTES` 9/9; `PERMITTED_ENTITLEMENT_KEYS` 3/3;
`PROHIBITED_ENTITLEMENT_KEYS` 3/3; `requirements_blob_sha256` 2/2; `cms_signature_blob_sha256` 1/1. The
§9.7 fenced allowlist literal block hashes identically in both revisions
(`9d087a92f7305b6ed4ca8ba8…`).

Substantive confirmations read directly from the frozen r7 bytes (not inferred from the hashes):

- **A′ / `OD-1(a)`-only (§2).** §2.1 states the three non-collapsible principles; the object is
  `SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL`, a privacy-reduced projection. §2.2 DR-9: "This specification supports
  **`OD-1(a)` only** — historical **B1 retained and mandatory**", with four structural clauses (no owner
  ruling artifact, no branch selector, no supersession machinery; no producer-authored field can weaken B1;
  no field carries `od_1_reading`/`baseline_policy`/`supersession_permitted`/`generation_applicability`/
  `scope`/`STANDING`; `OD-1(b)` history is by reference only). DR-7 records the privacy reduction.
- **`B1` (§8.4, §10.2, §8.5).** §8.4: `S8_VERIFIER_EXTRACTION_BYTES` is the retained byte-exact verifier
  capture; `B1` hashes **those retained bytes**; "MEASURED: the slice is 767 bytes plus the newline =
  **768 bytes**, and its sha256 **is** `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`".
  §10.2: "`B1` is the byte-exact equality of `sha256(S8_VERIFIER_EXTRACTION_BYTES)` with
  `c6e5d058…`", and "The constant is **normative authority**". §8.5 defines
  `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` as `sha256(CodeDirectory)` + `codeLimit` + page size +
  both slot digest sets, explicitly rejecting "re-sign invariant" and any stable claim for the CMS blob.
- **Exact `S8` model + parsed equality (§8.4).** Byte identity and parsed equality are kept **distinct**:
  (1) `B1` evaluates `sha256(S8_VERIFIER_EXTRACTION_BYTES)` byte-exactly against the constant; (2)
  `parsed(S8_VERIFIER_EXTRACTION_BYTES) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`, `MEASURED` true, with the
  precision that the slot −5 pre-image is the 811-byte **blob**, not the 803-byte payload
  (`EMBEDDED_ENTITLEMENT_PAYLOAD = blob[8:]`). The payload→`S8` transformation is `NON_LOAD_BEARING` and
  required by nothing.
- **Seven-special-slot disposition (§8.3).** `nSpecialSlots = 7` with an explicit disposition per position:
  −1 `BOUND_RETAINED_OBJECT` (Info.plist, Mode A); −2 `BOUND_ELIDED_MEASUREMENT` (Requirements, Mode B);
  −3 `BOUND_RETAINED_OBJECT` (CodeResources, Mode A); **−4 `UNBOUND_SPECIAL_SLOT`** (MUST be all-zero);
  −5 `BOUND_RETAINED_OBJECT` (Entitlements blob, Mode A); **−6 `UNBOUND_SPECIAL_SLOT`** (MUST be all-zero);
  −7 `BOUND_RETAINED_OBJECT` (DER-Entitlements, Mode A). Non-zero −4/−6 fails closed under `P12` with code
  `SEAL_PROJECTION_ELISION_INVALID`, with **no new predicate id and no new failure code**.
- **Two-class re-verifiability (§8.7).** Exactly two classes, total over the retained projection's members
  and recorded evidence values: `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` and
  `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` — with the explicit clarification that the two classes are **not** a
  classification of the seven special-slot positions and that the all-zero −4/−6 state lies outside the
  partition while remaining re-derivable from the retained `CodeDirectory`.
- **`P12` / `P20` (§5.2) and §9.5.** `P12` requires every superblob member retained byte-exact or
  elided-with-digest, plus the all-zero −4/−6 requirement. `P20` assigns every recorded evidence value to
  exactly one verifier-derived retention mode; the all-zero −4/−6 entries are **outside its domain** as
  recorded slot state, with no third mode invented.
  `MEASUREMENT_ONLY_DIGEST_KEYS` has **exactly two** members: `requirements_blob_sha256` (the elided
  Requirements digest, bound as special slot −2) and `cms_signature_blob_sha256` (the elided CMS-Signature
  digest); §9.5 states it "is **not** a field of any artifact", and the CMS `signingTime` and certificate
  chain are not members because neither is recorded as a digest.
- **`V-18` (§15).** The row is a `DOCUMENT_CHECK` over "**every declared field** of §7.2, §7.3, §7.4, §12 and
  every declared schema in this document (including the §8.2 `identity.json` field enumeration)" with two
  forbidden selector classes. Class B — retention-mode selectors — requires **zero declared artifact fields
  whose declared purpose is to select, propose, declare, override or exempt a `P20` retention mode/class**,
  "whether or not the field's name contains any listed token"; it independently fails closed on promoting
  `MEASUREMENT_ONLY_DIGEST_KEYS` into an artifact-carried field, and rules the §10.1 runtime policy
  decision's `retention rule` field outside its subject. Its expected result is schema-semantics-derived and
  explicitly **"field-scoped, not text-scoped"**, with the governing requirement being "that a `P20` mode is
  **derived by the verifier** and is **never producer-selected**".
- **§9.7 allowlist.** `PERMITTED_ENTITLEMENT_KEYS` = { `com.apple.security.app-sandbox`,
  `com.apple.security.temporary-exception.files.absolute-path.read-only`,
  `com.apple.security.temporary-exception.files.absolute-path.read-write` };
  `PROHIBITED_ENTITLEMENT_KEYS` = the four network keys. The permit set "must **never** be defined from `S2`,
  `S8`, or the measured bundle".
- **§12 privacy.** §12.4 states the single normative privacy rule once (minimization, not fictional byte
  erasure), discloses the structural team-identifier residual inside the retained `CodeDirectory`, enumerates
  8 prohibited classes, and fixes `P13`'s scan domain as "the declared and textual projection members plus
  the elided members' recorded names — **not** the opaque `CodeDirectory` byte blob". §12.5 lists what is not
  retained and binds the only two retained digest forms to the two `MEASUREMENT_ONLY_DIGEST_KEYS` members.
  §12.6 states the minimization scope exactly once and discloses the historical residual
  (`HISTORICAL_AUDIT_PRIVACY_RESIDUAL`), with the forward placeholder rule.

## 4. `P20` satisfiability and the §3.3 deletion

**The deleted §3.3 paragraph (r6 249–255) is quoted verbatim and contains no retention rule.** It concerned
only *authority citation form*: that a table authority is cited by its stable identity; that an inline
section number and §17's `Section (navigational)` column are navigational prose only, not authority; and that
a prose-set authority is cited by the section declaring the set (§3.2, §4.3). It names no `P12`, `P20`,
`V-18`, `MEASUREMENT_ONLY_DIGEST_KEYS`, mode, slot, digest or retention obligation. r7 also preserved the
substance of the two prose-set authorities in §3.3's own intro ("the `Conditional nodes` set of §3.2 and the
`Rank groups` set of the §4.3 rank assignment, both still checked by their own `Checked by` row"), and moved
the navigational-prose rule into §17. No retention rule was relocated, weakened or dropped.

**`P20` is satisfiable on an honest generation.** Every value class in its stated domain is covered:

1. retained-object digests (Info.plist, CodeResources, Entitlements blob, DER-Entitlements blob, the 16 code
   slots, the retained exact `S8` bytes, the anchored `S1`–`S4` digests recorded by `P18c`) resolve under
   Mode A;
2. the two elided digests resolve under Mode B by the closed two-member `MEASUREMENT_ONLY_DIGEST_KEYS`,
   with lawful elision (`P12`) and proven-absent pre-image;
3. commit `B`'s commit/tree identities resolve by arm (c) and member blob ids by arm (a), as §9.5's "Git
   object identities" paragraph states;
4. the all-zero −4/−6 entries are outside the domain as recorded slot state;
5. the CMS `signingTime` and certificate chain are outside the domain because neither is recorded as a
   digest;
6. the design-record reference and the `P17` design-record digest are covered by §9.5's **Exemption**
   paragraph (arm (d) plus the digest are "outside this rule's pre-image-resolution requirement").

`P20` therefore has no mode-less recorded evidence value on an honest generation, and the revision-7
deletion removed nothing that assigned a mode.

## 5. `V-18` still tests the rule; no retention-selector field exists

`V-18` Class B is present and unedited at §15 (r7 line 1376), and it tests the requirement under **schema
semantics** — reading each field's declared name, type, value source and consumer — with an explicit
"**field-scoped, not text-scoped**" domain and the statement that "**string matching alone does not define
semantics**". It is **count-neutral**: its expected result is "zero declared artifact fields" of Class B, and
a listed token occurring as ordinary prose is declared outside the domain and is not an assertion. `V-12` is
deliberately left unedited and Class B is explicitly stated not to overlap it (`V-12` asks whether a field is
consumed; Class B asks whether it *selects*).

Adversarial scan for a retention-selector field anywhere in the frozen bytes: all occurrences of
`retention_mode`, `retention_class`, `retention_exemption`, `measurement_only_mode`,
`evidence_retention_class`, `od_1_reading`, `baseline_policy`, `supersession_permitted`,
`generation_applicability` and `STANDING` fall inside **prohibition or scanner-declaration text**
(§2.2 clause 3, §9.5's prohibition, §12.4's structural proof, and `V-18`'s own row). No declared schema
carries such a field: §7.2's authority tuple is verifier-derived with "echo only" for the producer; §7.3
limits producer authorship to `argv`, declared output root + provenance token, and `execution_mode`; §7.4
confirms none selects a security policy; §8.2's `identity.json` enumeration records the CodeDirectory
identity class, `codeLimit`, page size, bound slot digests and unbound all-zero slot **state**, elided-blob
digests, bundle identifier, the verifier-derived authority tuple, `B`'s **parent** SHA and the projection
path list; §9.7 is a key set; §12.4 is a retention table with no mode column. The bound/unbound
"two distinguished kinds" of §8.2 is a verifier-derivable structural distinction of recorded slot state,
not a producer-elected mode, and §9.5 states the mode assignment is "a total function of the recorded value,
the sealed superblob structure and the closed set declared below"; `MEASUREMENT_ONLY_DIGEST_KEYS` is
explicitly not an artifact field. **No retention-selector field exists anywhere.**

## 6. No privacy regression

- §12 in full is byte-identical (§3 table), including the single normative privacy rule of §12.4
  (`bf95b919b377a8b9…`), the disclosed structural team-identifier residual, `P13`'s stated scan domain
  (declared/textual members + elided members' recorded names; `CodeDirectory` byte blob out of scope), the §12.5
  not-retained list and the two retained digest forms, and §12.6's once-stated scope plus the historical residual.
- No new field class is introduced by the r7 change set: the five changed regions are the document title/run
  block, §1.1 revision bookkeeping, the §3.3 citation-form deletion, §14.3's base-SHA substitution, and §17's
  navigational-prose sentence plus `revision-7` relabel. None declares, adds or reclassifies a field.
- §12.6's forward rule (new/modified tracked documents use `<repo-root>`/`<user-home>` placeholders; no
  concrete local username or home prefix) is not violated by the modified revision: the frozen r7 spec
  contains **zero** occurrences of the concrete macOS user-home prefix form or the local username. (This
  controller-branch copy declares those scan patterns by class rather than inlining their literals, so the
  copy's own class scan is clean; the lane-branch original preserves the literals.)
- §2.2 DR-7 ("no human-readable certificate common name, email address, personal name, designated-requirement
  expression, or redundant standalone team-identifier field") and §2.3's provenance honesty are unchanged.

## 7. Optional read-only fixture cross-check

Performed. I used the preserved fixture at
`<repo-root>/.stage-b-build/StageBSandboxRunner.app` **read-only**,
by byte parsing in Python: **no build, no signing, no `codesign`, no write**. The fixture is untracked and
outside my worktree; its file sizes and mtimes are unchanged after the check (all three files
`Sep 20 16:29:06 2026`). Every quoted `MEASURED` value re-derived:

```
inventory: regular=3 dirs=4 symlinks=0                     OK   (§8.3 "3 regular files, 4 directories, 0 symlinks")
Info.plist bytes=514 / CodeResources bytes=2200            OK   (§8.3 rows 2,3)
LC_CODE_SIGNATURE dataoff=259392 datasize=20464, region ends at EOF   OK   (§8.3)
superblob 0xfade0cc0 len=7248 count=5; offsets 52/944/1164/1975/2456  OK   (§8.3)
  blob types 0=CodeDirectory(892) 2=Requirements(220) 5=Entitlements(811) 7=DER(481) 0x10000=CMS(4792)
  last blob ends at 7248; remaining 13216 bytes all-zero padding       OK   (§8.3)
CodeDirectory ver=0x00020400 nSpecialSlots=7 nCodeSlots=16 codeLimit=259392 hashType=2 hashSize=32 page=2^14  OK
sha256(CodeDirectory)=7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc  OK   (§8.5)
special slots: -1=sha256(Info.plist) -2=sha256(Requirements) -3=sha256(CodeResources)
               -5=sha256(Entitlements blob) -7=sha256(DER)             OK   (§8.3)
special slots -4 = ALL_ZERO and -6 = ALL_ZERO                          OK   (§8.3 measured claim)
all 16 code slots recompute against exe[0,259392)                     OK
Entitlements blob 811 = 8-byte header + 803-byte payload; sha256(payload)=3a2c93d0a9169fa8…  OK   (§8.4)
payload parsed key set == the three PERMITTED_ENTITLEMENT_KEYS; no PROHIBITED key  OK   (§9.7 MEASURED claim)
[S8 transformation, NON_LOAD_BEARING] 768 bytes, sha256=c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  OK  (§8.4)
```

The last line independently reproduces the **B1 constant** from the fixture's entitlement payload under the
§8.4-stated transformation, confirming the constant's provenance on this fixture. (Two harness bugs were hit
and corrected during this check — a bytes-vs-hex comparison and a wrong code-slot base index; the code slots
are stored in **forward** page order in this fixture. Neither affected the final results, which are all
green.)

## 8. Non-blocking observations (NOT blockers; none is a r7 regression)

1. **`P7`'s inline pointer says "the normative constant of §10.3"; §10.3 is the owner-binding claim.** The B1
   constant lives normatively in §10.2 (and is quoted in §8.4, which points to §10.2). §5.2 is
   **byte-identical** between r6 and r7, so this is pre-existing, not a r7 regression; the constant's value
   is unambiguous (reproduced from the fixture above) and no check depends on the pointer. Recorded for a
   future navigation cleanup only.
2. **The deleted §3.3 paragraph's prose-set-authority convention** ("counted as citing a prose-set
   authority") was not carried into §17's replacement sentence. The two prose-set authorities and their
   `Checked by` rows remain identified in §3.3's own intro, so no authority is orphaned and no check depends
   on the convention. Out of this lane's subject; noted for completeness.
3. **§9.5's design-record Exemption** (arm (d) plus the `P17` design-record digest) excuses those two values
   from `P20`'s pre-image-resolution requirement without assigning a mode. This is **pre-existing from
   revision 5**, byte-identical here, and it cannot shelter generation evidence because it names exactly the
   design-record reference and its digest; `P20` remains satisfiable (§4). Consistent with the revision-6
   wave's recorded non-material disposition, which I re-derived rather than assumed.

`MATERIAL_BLOCKERS = NONE`.

## 9. Method and limits

Read-only throughout: local `git cat-file`/`rev-parse`/`diff` reads, `shasum`, Python byte parsing, and
read-only reads of the untracked fixture and of DSH session metadata. No build, signing, probe, network,
dependency install, model download or push. No file other than this memo was created in the worktree; the
main checkout at `<repo-root>` was not modified (its pre-existing
untracked directories are untouched). `B1` itself is a verifier-derived runtime capture that does not exist
at this base, so it is certified here as **specification correctness plus fixture-level provenance
reproduction**, not as a runtime `B1` pass; no Generation-B execution was performed or authorized.

**EFFECTIVE_MODEL** — observable: `deepseek-flash` / reasoning `high`. Evidence: `~/.dsh/settings.yaml`
`agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}`, and the
session record `~/.dsh/sessions/<repo-slug>/8a255d48-…/session.v3.jsonl.zstd`
contains `"model":"deepseek-flash"` (×7, provider `deepseek-official`) and `"reasoningEffort":"high"`, with no
`max`. Matches the assigned contract; no self-escalation.
