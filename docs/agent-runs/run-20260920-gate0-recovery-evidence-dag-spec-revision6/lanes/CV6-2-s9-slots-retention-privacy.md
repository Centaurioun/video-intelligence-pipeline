# CV6-2 — S9 / special slots / retention / privacy — independent FINAL certification memo

**Mode:** REVIEW_ONLY (one file written: this memo).
**No nested delegation. No build, no signing, no `codesign`, no live probe, no network, no dependency install.**

## 0. Lane identity

| Item | Value |
|---|---|
| run_id | `run-20260920-gate0-recovery-evidence-dag-spec-revision6` |
| lane_id | `CV6-2-s9-slots-retention-privacy` |
| Model/reasoning contract | `deepseek-flash` / reasoning `high` (no self-escalation) |
| SPEC FREEZE COMMIT (start) | `70ed8b67437a562d4fbe57193b1e3929822c6db6` |
| Lane worktree | `<lane-root>/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/CV6-2-s9-slots-retention-privacy` |
| Lane branch | `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/CV6-2-s9-slots-retention-privacy` |
| Subject | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` @ freeze |
| Main checkout | `<repo-root>` — **not modified** (one read-only fixture parse, §6) |

All quotations below are bound to the frozen lane blob
`93f334a07625a6ef74082c7c14b2ea156d36e969` (`sha256 d3b68327…`), verified in §1.

---

## 1. Freeze identity — independently verified

Commands (all `git -C <lane worktree>`; worktree clean before and after):

```
$ git -C <W> rev-parse HEAD
70ed8b67437a562d4fbe57193b1e3929822c6db6
$ git -C <W> status --porcelain            # (empty)
$ git -C <W> rev-parse 70ed8b67…:<SPEC>    # blob at freeze
93f334a07625a6ef74082c7c14b2ea156d36e969
$ git -C <W> rev-parse HEAD:<SPEC>         # blob at HEAD
93f334a07625a6ef74082c7c14b2ea156d36e969
$ git -C <W> show 70ed8b67…:<SPEC> | shasum -a 256
d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f  -
$ shasum -a 256 <W>/<SPEC>                 # worktree bytes
d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f  <W>/<SPEC>
$ git -C <W> cat-file -s 93f334a0…         # byte size
143785
$ git -C <W> show 70ed8b67…:<SPEC> | wc -l ; awk 'END{print NR}' <W>/<SPEC>
1501 ; 1501                               # file ends with one trailing newline
$ git -C <W> diff --stat 70ed8b67… HEAD    # (empty)
$ git -C <W> log -1 --format='%H %s' 70ed8b67…
70ed8b67437a562d4fbe57193b1e3929822c6db6 gate0(spec-r6): revision-6 spec-representation remediation - spec freeze
```

**Result: freeze identity VERIFIED.** HEAD == freeze commit, working tree clean, freeze blob ==
HEAD blob == worktree bytes, `sha256 d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f`,
**1501 lines**, 143785 bytes. `awk NR == wc -l == 1501` and the last two bytes are `.*\n`, so the file is
1501 newline-terminated lines with no partial final line.

**Predecessor identity (cross-checked, not a blocker).** The frozen text §1.1.B says the immediate
predecessor is *"revision 5, whose frozen subject commit was `4addd9c26fa98a7fbb544a44d541967c084a3b42` and
whose frozen spec blob was `c35416c9d6b67418a18cfd504d3307f998dabd74`."* Independently verified: commit
`4addd9c2` is `gate0(spec-r5): surgical remediation of MB-C1 and FV2-B1 - spec freeze` and the spec blob at
that commit **is** `c35416c9…`. That blob's own H1 still reads `REVISION 4`; revision 5's own closeout
(`docs/agent-runs/…-revision5/certification-closeout.md` §4.3 `CV4-BLK-1`) records this stale label and
requires *"either a self-identity update or explicit binding of the label to the blob"*. Revision 6's §1.1.B
**is** that explicit commit+blob binding and is truthful; it is a remediation, not a defect.

---

## 2. `nSpecialSlots = 7` and the seven explicit dispositions — VERIFIED

The frozen text states the count twice and enumerates all seven positions once:

> §8.3: "**`MEASURED` supporting figures: the `CodeDirectory` uses SHA-256 (`hashType = 2`, `hashSize = 32`),
> `nCodeSlots = 16`, `nSpecialSlots = 7`, `codeLimit = 259392`, page size `2^14 = 16384`; the code slots
> cover `[0, 259392)`, i.e. everything except the signature region.**"

> §8.3: "**Special-slot disposition — all seven entries, for this supported seal schema.** The supported seal
> schema of this design has `nSpecialSlots = 7`, and every one of the seven special-slot entries therefore
> has an **explicit** disposition. This enumeration is exhaustive over the seven positions; it declares the
> disposition of each, and it is not a table of evidence values:"

Mechanical count of the disposition bullets (`grep -c '^- \*\*−'`): **7**.

| Slot | Declared disposition (quoted, §8.3) | Retention mode | Fixture value (§6) |
|---|---|---|---|
| −1 | "`BOUND_RETAINED_OBJECT.` `Contents/Info.plist`; slot digest equals `sha256(Info.plist)`; the pre-image is retained byte-exact (§8.3 row 2). Retention **Mode A**." | Mode A | non-zero = `sha256(Info.plist)` ✓ |
| −2 | "`BOUND_ELIDED_MEASUREMENT.` The `Requirements` blob; the slot digest **is** the recorded `requirements_blob_sha256`; the pre-image is **lawfully elided** and its digest is bound by `P12` (§8.7). Retention **Mode B**." | Mode B | non-zero = `sha256(Requirements)` ✓ |
| −3 | "`BOUND_RETAINED_OBJECT.` `Contents/_CodeSignature/CodeResources`; slot digest equals `sha256(CodeResources)`; pre-image retained byte-exact (§8.3 row 3). Retention **Mode A**." | Mode A | non-zero = `sha256(CodeResources)` ✓ |
| −4 | "`UNBOUND_SPECIAL_SLOT.` In this supported seal schema the entry **MUST** be **all-zero**. It binds **NO** referenced object. It is **NOT** a recorded evidence digest and **NOT** a pre-image identity. It is outside Mode A, outside Mode B, and outside `P20`'s evidence-value domain (§9.5). It is recorded only as structural slot state (§8.2)." | outside A/B/P20 | `ALL_ZERO` ✓ |
| −5 | "`BOUND_RETAINED_OBJECT.` The `Entitlements` blob; slot digest equals `sha256(Entitlements blob)`; pre-image retained byte-exact (§8.3 row 6). Retention **Mode A**." | Mode A | non-zero = `sha256(811-byte blob)` ✓ |
| −6 | "`UNBOUND_SPECIAL_SLOT.` In this supported seal schema the entry **MUST** be **all-zero**, with the same disposition as −4: no referenced object, not a recorded evidence digest, outside Mode A, outside Mode B, outside `P20`'s domain, recorded only as structural slot state." | outside A/B/P20 | `ALL_ZERO` ✓ |
| −7 | "`BOUND_RETAINED_OBJECT.` The `DER-Entitlements` blob; slot digest equals `sha256(DER blob)`; pre-image retained byte-exact (§8.3 row 7). Retention **Mode A**." | Mode A | non-zero = `sha256(DER blob)` ✓ |

**Result: no position lacks an explicit disposition. No material blocker.** The scope claim is bounded
honestly: "**No universal Apple-platform meaning is claimed for −4 or −6.** The normative statement is
scoped to **this** supported seal schema" (§8.3).

---

## 3. Adversarial retention attacks — per-attack verdicts

| # | Attack | Verdict | Governing text (frozen blob, exact quotes) |
|---|---|---|---|
| a | treat the all-zero −4/−6 entries as evidence-object digests | **DEFENDED** | §8.2: "An unbound entry is **not** a digest of an evidence object and **must never** be represented as one; it is not placed in Mode A or Mode B and lies outside `P20`'s evidence-value domain (§8.7, §9.5). No other reading of any unqualified \"slot digests\" phrase in this document is admissible." §8.7: "the unbound all-zero entries −4 and −6 (§8.3) are neither a retained object nor a recorded evidence digest, so they lie outside this partition". |
| b | put −4/−6 into Mode A | **DEFENDED** | §8.3 −4: "It is outside Mode A, outside Mode B, and outside `P20`'s evidence-value domain (§9.5)." (and −6 identically). §9.5: "it is **outside `P20`'s domain** and is neither Mode A nor Mode B." |
| c | put −4/−6 into Mode B | **DEFENDED** | same two quotations as (b); §9.5 additionally: "This keeps the two-mode partition **total over recorded evidence values** without inventing a third retention mode". |
| d | make a non-zero −4/−6 silently pass | **DEFENDED** (fail-closed; Tier-1 not implemented at this base, honestly disclosed) | P12: "the two unbound special slots −4 and −6 are additionally required to be all-zero entries carrying no object binding; a non-zero −4 or −6 is outside the supported projection contract and fails this predicate". §8.3: "If either is **non-zero**, the seal is **outside the supported projection contract** and **fails closed** … `P12` … is the predicate, and `SEAL_PROJECTION_ELISION_INVALID` … is its failure code." §13.1 `SEAL_PROJECTION_ELISION_INVALID`: "… or, in the supported seal schema (`nSpecialSlots = 7`), an unbound special slot −4 or −6 is non-zero rather than the required all-zero entry → fail closed". §14.2 row 11 requires the check. §8.2 also requires N4b to "re-read every projection member from the commit object, comparing it to the sealed bytes", so a mis-recorded state cannot substitute for the measured one. |
| e | launder a genuine missing retained object through `UNBOUND_SPECIAL_SLOT` | **DEFENDED** | The carve-out's subject is only the literal all-zero entry: §9.5 "**An all-zero unbound special-slot entry is recorded slot state, not a recorded evidence value.** … the two unbound special slots −4 and −6 are **required** to be all-zero and bind no referenced object"; §8.3 −4/−6 "It binds **NO** referenced object … NOT a pre-image identity." A real evidence digest is non-zero, so it is not the carve-out's subject: put in the −4/−6 position it fails `P12` (attack d text); recorded elsewhere it remains "a digest … recorded in **this generation's own artifacts** (`S8`, `S9`, `S11`, `S12`, `S10`)", hence inside `P20` and failing `EVIDENCE_NOT_RETAINED` if it resolves nowhere. Mode B is additionally refused by the proven-absent-pre-image condition (§9.5 cond 3) and by `EVIDENCE_NOT_RETAINED`'s "... or while a retained pre-image exists". |
| f | alter the two-member `MEASUREMENT_ONLY_DIGEST_KEYS` or add a member | **DEFENDED** (doubly constrained) | §9.5 cond 1: "**Closed membership.** Its recorded key is a member of the closed, verifier-derived, **exhaustive** set `MEASUREMENT_ONLY_DIGEST_KEYS`, whose entire declared membership is exactly two members: `requirements_blob_sha256` … and `cms_signature_blob_sha256` … That constant is the sole authority for its own membership, and it is **not** a field of any artifact." Cond 2 anchors any Mode B claim to a real superblob elision: "the member is elided-with-digest and the recorded digest equals its slot or declared derived binding". Only 2 of the 5 superblob members are non-retained, so a widened membership cannot admit a third object. §12.5: "the **only** members of `MEASUREMENT_ONLY_DIGEST_KEYS` … are retained seal-time measurements …, not reconstruction inputs." §13.1 `EVIDENCE_NOT_RETAINED`: "… or is claimed in `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` outside the closed set `MEASUREMENT_ONLY_DIGEST_KEYS`". V-18 Class B "fails closed on promoting the verifier-derived constant `MEASUREMENT_ONLY_DIGEST_KEYS` into an artifact-carried, producer-supplied or policy-supplied field". §14.2 row 16 expects "**exactly the two enumerated elided-member digests**". |
| g | break Requirements/CMS elision (bytes NOT retained; digests retained as seal-time measurements) | **DEFENDED** | §8.7: "| `Requirements` blob | 220 | its `sha256` **is** CodeDirectory special slot −2 | The elided bytes are gone: the auditor **cannot** recompute the digest from the object and **cannot** read the designated-requirement expression. |" and "| `CMS-Signature` blob | 4,792 | an exact digest recorded in the seal … | … Later semantic inspection of the CMS blob — including the certificate chain, the leaf common name, and any email address — is **unavailable by design**. |". §12.4: "designated-requirement expression | **NOT RETAINED** — only its CodeDirectory slot digest". §12.5: "the Requirements blob, the CMS blob and its certificate chain … are **not retained**, and later semantic inspection of those objects is **unavailable by design** … retained seal-time measurements …, not reconstruction inputs." Seal-level retention is *exactly* closed: §8.2 "adding exactly the projection paths and nothing else"; P5a "tree equal to `S7`'s tree plus exactly the projection paths" (failure `BUILD_OUTPUT_SEAL_NOT_FROZEN`); §8.3's retained member list (rows 1–8) contains neither blob. Re-verifiability is honestly split into two classes with the elision digests in `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` (§8.7). |
| h | change B1 or S8 exact-byte retention semantics | **DEFENDED** | §8.4: "**The load-bearing model is exact-byte retention.** `S8`'s **exact bytes** are written at `N5` and retained byte-exact in `S13`'s tree". P7: "**Unconditional in this revision**: no field, echo, artifact or environment can parameterize, disable or weaken it". §10.2: "The constant is **normative authority**: no artifact field supplies, overrides or parameterizes the expected value". §8.4: "The phrase \"re-derivation of `S8` from the retained payload\" is not used in this revision". §11 byte discipline: "B1 baseline | **byte-exact** on the **retained** `S8_VERIFIER_EXTRACTION_BYTES` | any structural or key-set equivalence". §10.5: "\"B1 may be parameterized by a generation-scoped ruling\" … [is] **false about this design** and must never be written". §14.2 row 7/21 re-measure from the retained bytes alone with `codesign` unavailable. |

**No attack in (a)–(h) is BROKEN.**

---

## 4. `P20` partition — totality, two modes, no Mode C

**Exactly two modes, no Mode C.** §9.5: "**Two retention modes, exactly one assignment per recorded
value.**" The only occurrences of "third mode" are negative: §9.5 "without inventing a third retention
mode"; P20 "with no third mode created for them". `grep -n "Mode C"` → **no match**.

**Verifier-derived, never producer-selected.** §9.5: "is assigned by the **verifier** to exactly one
applicable mode below, and `P20` holds only if the assigned mode is satisfied. No artifact field, label,
flag or narrative selects, proposes or exempts a mode". §9.5 cond 1: "`P20`'s mode assignment is **derived by
the verifier** and is **never producer-selected**."

**Totality over the declared evidence domain.** P20: "Every recorded evidence value — every digest, and
every commit, tree or blob identity — recorded in this generation's own artifacts (`S8`, `S9`, `S11`,
`S12`, `S10`) is assigned by the **verifier** to exactly one applicable retention mode … `EVIDENCE_NOT_RETAINED`
fires when a value satisfies neither mode". The unbound slot state is not a hole but an explicit scope
exclusion of a value type that carries no information: "**Recorded slot state is not a recorded evidence
value:** the all-zero unbound special-slot entries −4 and −6 … are therefore **outside this predicate's
domain**". Mode A and Mode B are mutually exclusive by construction (cond 3 refuses Mode B when a pre-image
exists), so "exactly one" is achievable.

**Honest generation can PASS.** Mode A resolves retained objects via §9.4 arms (a)/(b)/(c); Mode B is
satisfied by exactly the two elided digests (closed membership ∈ `MEASUREMENT_ONLY_DIGEST_KEYS`, `P12`
elision binding, proven-absent pre-image). §14.2 row 16 makes this the gate's expected result: "**every
value outside `MEASUREMENT_ONLY_DIGEST_KEYS` resolves as a retained object** … and **exactly the two
enumerated elided-member digests resolve as retained measurement records** …, the two resolution kinds
reported separately, else `EVIDENCE_NOT_RETAINED`". §9.5: "it is never reported as retained-object
resolution, and the two are never conflated."

**No missing evidence can evade closure.** A value that resolves nowhere fails Mode A and, being outside
the closed two-member set or lacking its `P12` elision binding, fails Mode B, so `EVIDENCE_NOT_RETAINED`
fires (§13.1: "a value recorded in this generation's own artifacts is assigned to no retention mode of
§9.5; or is assigned to `RETAINED_OBJECT` and resolves to no retained home under arm (a), (b) or (c) of
§9.4; or is claimed in `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` outside the closed set … without its `P12`
elision binding, or while a retained pre-image exists → fail closed"). Verified, with the single disclosed
qualification in §7 (O1).

---

## 5. A′ unchanged; privacy model unchanged

**A′ unchanged — YES.** §0 (line 27): "**Selected architecture:** **A′** — privacy-reduced,
content-addressed, CodeDirectory-anchored build-output evidence projection, **absorbed by the existing node
`S9`**." §2.2 `DR-5 / OD-9`: "YES, **only** for the governed privacy-reduced build-output evidence
projection defined by A′. Tracking the naive complete signed `.app` bundle is **not** authorized."
§1.2: "A′ is the only candidate satisfying all three principles of §2.1." Diffing the immediate
predecessor blob `c35416c9…` against the frozen blob shows **no change hunk in §2 at all**; the A′ sentence,
the `DR-5 / OD-9` row, §2.1 and §2.3 are byte-identical. Revision 6 changes are confined to §1.1
representation, §8.2/§8.3/§8.7 (slot disposition), §9.5 (unbound-slot scope + `V-18` attribution), P12,
P20, §13.1, V-18, §3.3, §10.5 and §17.

**Privacy model unchanged — YES.** `diff` of §12 (`c35416c9…` lines 907–1072 vs frozen lines 1008–1172)
returns **byte-identical content** (only a trailing-blank range artifact). Verified elements:

- §12.1 admission rule (`I-11`) intact — "A field may enter tracked evidence **only if** it is (1) consumed
  by a named governing predicate; …"
- §12.2 `S1` closed render-input field set intact — "**That is the complete set of discovery-document keys
  the renderer consumes — three groups and nothing else**"; "`S1` carries **no** digest, copy or fingerprint
  of raw discovery bytes."
- §12.3 raw host discovery intact — "**No raw-discovery bytes, digest, fingerprint, or personal field may
  appear in ANY tracked artifact, including the tracked run ledger.**"
- §12.4 **single normative privacy rule** intact and singular: "**THE NORMATIVE PRIVACY RULE — stated once,
  here, and referenced elsewhere (`MEASURED`).** … The privacy rule is therefore **minimization, not
  fictional byte erasure** … **This specification does not claim, and no artifact of this design may claim,
  that the retained projection \"carries no team identifier\": that claim is false and must never be
  written.**" The structural team-identifier residual is **disclosed**: "what is **disclosed as an
  unavoidable structural residual** is any team-identifier byte structurally contained in the retained
  `CodeDirectory`." The forbidden-class list (items 1–7) contains no new class. The only sentences in the
  document that mention "carries no team identifier" / "no team identifier is retained anywhere" are
  **prohibitions** (line 1077 and §10.5 line 986), not claims.
- **`P13` scan domain** intact and quoted: §12.4 item 8 "`P13`'s scan domain is the **declared and textual
  projection members plus the elided members' recorded names** — **not** the opaque `CodeDirectory` byte
  blob, which is precisely where the structural embedding lives." P13 row agrees.
- §12.5 honest non-retention statement intact: "Raw discovery bytes, the Requirements blob, the CMS blob and
  its certificate chain, and the human-readable signing identity are **not retained** … Of that list only
  two have a retained digest form, and they are the **only** members of `MEASUREMENT_ONLY_DIGEST_KEYS`."
- §12.6 unchanged — scope stated exactly once; "**The guarantee is a minimization guarantee, not a claim of
  byte erasure.**"; "**The guarantee does not assert the absence of the team identifier from the
  projection.**"; `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` disclosure and the forward `<repo-root>` /
  `<user-home>` rule intact.

**No new personal-data field class and no retention-selector field.** §7.2's tuple, §7.3's echo set, §7.4's
producer-authored set, §12.4's field-class table and §8.2's `identity.json` enumeration are unchanged
except for the §8.2 two-kind slot-state wording. Scanning the frozen text for the V-18 Class A/Class B
canonical stems (`retention_mode`, `retention_class`, `retention_exemption`, `measurement_only_mode`,
`evidence_retention_class`, `od_1_reading`, `baseline_policy`, `supersession_permitted`,
`generation_applicability`, `STANDING`) returns **only** prohibitions, declaration lists, or prose
occurrences inside V-18's own scan-list row and the §10.5/§12.4 false-claim prohibitions — never a declared
artifact field. §9.5: "**No artifact of this design carries a retention-mode, class or exemption field**".
§10.5 (line 988–990) adds the false sentence "the `I-12` or `V-12` instruments prove the
no-producer-selected-retention rule" to the **must-never-be-written** list.

**Revision-6 repair independently confirmed (r5 `CV4-BLK-3`).** Revision 5's closeout recorded that §9.5
falsely attributed the prohibition to `I-12`/`V-12`/`V-18`. Revision 6 repairs it: §9.5 now names only
`V-18` and explicitly says "The `I-12` and `V-12` instruments retain their own field-consumer purposes and
are **not** relied on for it"; V-18 Class B was extended to cover a field "whether or not the field's name
contains any listed token", with `MEASUREMENT_ONLY_DIGEST_KEYS` promotion as an explicit fail-closed case.

---

## 6. Read-only fixture cross-check (outside the lane worktree)

**Disclosure:** the fixture `<repo-root>/.stage-b-build/StageBSandboxRunner.app`
is **not in my worktree**; it lives in the main checkout, which I did not otherwise touch. It is **untracked**
(`git -C <main> ls-files -- .stage-b-build` → 0 entries; `check-ignore` → no match). I only **read** bytes
(`python3` on `/dev/stdin`, no writes) and parsed the embedded signature; **no build, no signing, no
`codesign` execution, no network**. The three regular files' `mtime`/size were recorded before and after the
parse and are **identical** (`1789910946`; 2200 / 279856 / 514 bytes) — nothing changed.

| Frozen claim | Fixture-observed (read-only byte parse) | Match |
|---|---|---|
| `LC_CODE_SIGNATURE` `dataoff=259392`, `datasize=20464`, region ends at EOF | `(29,16,259392,20464)`, region end 279856 = EOF | ✓ |
| superblob `0xfade0cc0`, length 7248, count 5 | magic `0xfade0cc0`, length 7248, count 5 | ✓ |
| blob offsets 52, 944, 1164, 1975, 2456; last ends 7248 | identical | ✓ |
| 13216 trailing zero bytes, measured all-zero | `all(b==0)` True, 13216 bytes | ✓ |
| `CodeDirectory` 892 bytes; identity `7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc` | len 892; sha256 identical | ✓ |
| `hashType=2`, `hashSize=32`, `nCodeSlots=16`, `nSpecialSlots=7`, `codeLimit=259392`, pageSize `2^14` | 2, 32, 16, **7**, 259392, 14 | ✓ |
| −4 = `ALL_ZERO`, −6 = `ALL_ZERO`; −1,−2,−3,−5,−7 non-zero and each `sha256` of its named pre-image | all seven confirmed; `slot(−1)=sha256(Info.plist)`, `slot(−3)=sha256(CodeResources)`, `slot(−2)=sha256(Requirements)`, `slot(−5)=sha256(Entitlements blob)`, `slot(−7)=sha256(DER blob)` all True | ✓ |
| `Info.plist` 514; `CodeResources` 2,200; `Requirements` 220; `Entitlements` blob 811 (payload 803, `sha256 3a2c93d0…`); `DER` 481; `CMS` 4,792 | 514 / 2200 / 220 / 811 (803, `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1`) / 481 / 4792 | ✓ |
| `S8` slice = 767 bytes + newline = 768, sha256 `c6e5d058…` | transformation (DTD `http`→`https`, collapse `>\s+<`, strip, append newline) → 768 bytes, sha256 `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` | ✓ |
| payload is bound to slot −5 only transitively through the 811-byte blob | `sha256(payload)` ≠ slot −5; `sha256(blob)` = slot −5 | ✓ |

**Result:** every `MEASURED` value quoted in §8.3/§8.4/§8.5 is reproducible from the preserved fixture,
and the measured −4/−6 all-zero state is real. Quotations above are bound to the frozen lane blob
`93f334a0…`; the fixture was used only as corroboration.

---

## 7. Non-blocking observations (recorded, not blockers)

- **O1 — `P20`'s two-mode partition carries one explicitly disclosed exemption.** §9.5: "**Exemption.** The
  design record of §2.2 resolves by arm (d). Both the `AUTHORITY_DESIGN_RECORD_REFERENCE` of §9.4 **and**
  the digest of the design record's bytes recorded by `P17` in `S10` and `S11` are outside this rule's
  pre-image-resolution requirement." This value is therefore assigned to neither Mode A nor Mode B. It is
  **not** a third mode (it is a scope carve-out inside the same §9.5 rule, for an intentionally external
  authority artifact that cannot have a generation-local pre-image), it is disclosed in normative text, and
  it cannot shelter generation evidence. Pre-existing from revision 4; revision 5 recorded it as
  non-material residue `CV1-B`. Recorded here as a qualification of "TOTAL over recorded evidence values",
  not a material blocker.
- **O2 — `P20`'s subject list is the five in-generation artifacts `(S8, S9, S11, S12, S10)`.** The tracked
  run ledger, which §12.3/P25 treat as a tracked generation artifact, is not in that list. Ledger-only
  forward identities (notably `S13`'s own commit SHA, §3.1/§9.6) therefore lie outside `P20`'s literal
  subject. They are commit identities that resolve trivially under §9.4 arm (c) and cannot be "missing
  evidence", so this is a scope observation, not a closure hole.
- **O3 — `S13`'s added-path set is declared in prose, not closed by an "exactly" predicate.** §9.6:
  "Package membership is declared, not implied: `S8`, `S11`, `S12` and `S10` are committed into `S13`'s tree
  as new paths". P5a closes `B`'s tree exactly ("plus exactly the projection paths"), but no analogous
  predicate closes `S13`'s *additions* with a dedicated failure code; over-retention there would be governed
  by `I-11`/§12.1 and the `P13` scan class, and `P20` would honestly reclassify any pre-image-bearing digest
  to Mode A (cond 3) rather than silently pass it as elision. Non-blocking depth-in-defense note.
- **O4 — §8.7's second re-verifiability class lists "the `CMS-Signature` elided bytes themselves" as a
  member while the elision table declares those bytes elided (not retained).** The class is a
  *re-verifiability* classification and the same row names the recorded digest as the re-checkable value;
  pre-existing wording tension from revision 4/5, not introduced by revision 6 and not a retention
  semantics change.
- **O5 — predecessor label.** The revision-5 freeze blob `c35416c9…` still self-titles `REVISION 4`.
  Revision 6's §1.1.B explicitly binds the revision-5 label to commit `4addd9c2` + blob `c35416c9`, which is
  exactly the binding revision 5's own closeout required. Truthful; not a blocker.
- **Honest tier disclosure (not a defect).** Every predicate named above is `MACHINE_REQUIRES_TIER1` and
  §5.2 states "**Such a predicate must never be described as enforced.**" The defenses in §3 are
  *specified* fail-closed designs whose Tier-1 implementation does not exist at this base (§14.2/§14.3,
  `MEASURED`). This memo certifies the frozen **design text**, not a runtime enforcement.

---

## 8. Envelope

```
CV6_2_VERDICT = CV6_2_CERTIFIED
FREEZE_COMMIT = 70ed8b67437a562d4fbe57193b1e3929822c6db6
SPEC_BLOB     = 93f334a07625a6ef74082c7c14b2ea156d36e969
SPEC_SHA256   = d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
SPEC_LINES    = 1501
SLOT_DISPOSITIONS = -1 BOUND_RETAINED_OBJECT / Mode A ; -2 BOUND_ELIDED_MEASUREMENT / Mode B ;
                    -3 BOUND_RETAINED_OBJECT / Mode A ; -4 UNBOUND_SPECIAL_SLOT / all-zero /
                    outside Mode A, Mode B and P20's domain ; -5 BOUND_RETAINED_OBJECT / Mode A ;
                    -6 UNBOUND_SPECIAL_SLOT / all-zero / outside Mode A, Mode B and P20's domain ;
                    -7 BOUND_RETAINED_OBJECT / Mode A
MATERIAL_BLOCKERS = NONE
A_PRIME_UNCHANGED = YES
PRIVACY_UNCHANGED = YES
EFFECTIVE_MODEL   = deepseek-flash / high
```

`EFFECTIVE_MODEL` is an **observable** value, not a restatement of the contract: the local session log
`<user-home>/.dsh/sessions/<repo-slug>/40d08936-d5f9-454b-9f86-ea467fb003f3/session.v3.jsonl.zstd`
(`zstd -dc … | grep -oE '"(model|reasoningEffort)":"[^"]*"'`) yields `"model":"deepseek-flash"` (34 records)
and `"reasoningEffort":"high"` (1 record).

**Blockers: NONE.** Attacks (a)–(h) all DEFENDED; seven-of-seven special-slot dispositions explicit;
`P20` two-mode with no Mode C; A′ and the §12 privacy model unchanged; fixture corroborates every quoted
`MEASURED` value.
