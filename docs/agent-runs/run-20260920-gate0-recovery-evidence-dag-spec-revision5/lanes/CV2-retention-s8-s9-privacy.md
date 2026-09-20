# Lane `CV2-retention-s8-s9-privacy` — adversarial certification of the revision-5 two-class retention model

`REVIEW_ONLY`. This lane wrote exactly one file: this memo. No specification, code, script, test or
schema was modified. No build, signing, live probe, provider/cloud call, model download, dependency
install, network activity or destructive git was performed. No nested subagent was spawned.

---

## 0. Preflight (recorded verbatim before substantive work)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV2-retention-s8-s9-privacy
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV2-retention-s8-s9-privacy
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/CV2-retention-s8-s9-privacy
base_sha=4addd9c26fa98a7fbb544a44d541967c084a3b42
head_sha=4addd9c26fa98a7fbb544a44d541967c084a3b42
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV2-retention-s8-s9-privacy.md
```

`head_sha == base_sha` (`4addd9c2…`). Pre-existing worktree status at start: clean (no tracked or
untracked changes inside the lane worktree). No `BLOCKED` condition. Note: the harness *session* working
directory is the sibling linked worktree `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
(branch `controller/gate0/portfolio-v1`, also at `4addd9c2`); all lane verification and the memo commit
were performed inside the lane worktree above, on the lane branch.

### 0.1 Raw verification output (own worktree, read-only)

```
$ git rev-parse --show-toplevel
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV2-retention-s8-s9-privacy
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/CV2-retention-s8-s9-privacy
$ git rev-parse HEAD
4addd9c26fa98a7fbb544a44d541967c084a3b42
$ git rev-parse HEAD:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
c35416c9d6b67418a18cfd504d3307f998dabd74
$ shasum -a 256 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92
$ wc -l docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
    1395
$ wc -c < docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
136022
$ git log --oneline -3
4addd9c2 gate0(spec-r5): surgical remediation of MB-C1 and FV2-B1 - spec freeze
aa33df9d gate0(spec): final certification of evidence-DAG spec revision 4 at b305655 - NOT_CERTIFIED (2 material blockers)
b3056550 gate0(spec): revision 4 final freeze and normalization closeout - AG1_CERTIFIED
$ git rev-parse b3056550:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
dc5c2a33dec4766c20cdade384066cb6f838a4ba        # revision-4 blob, 127625 bytes
$ git rev-parse b3056550:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
dc5c2a33dec4766c20cdade384066cb6f838a4ba
```

**Subject identity — all four verified from this lane's own worktree:**

| Item | Required | Observed | Verdict |
|---|---|---|---|
| freeze commit | `4addd9c26fa98a7fbb544a44d541967c084a3b42` | `4addd9c26fa98a7fbb544a44d541967c084a3b42` | ✓ |
| `SPEC_BLOB` | `c35416c9d6b67418a18cfd504d3307f998dabd74` | `c35416c9d6b67418a18cfd504d3307f998dabd74` | ✓ |
| `SPEC_SHA256` | `ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92` | `ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92` | ✓ |
| `SPEC_LINES` | `1395` | `1395` (136022 bytes) | ✓ |

Revision-4 comparison identity: `b3056550` / blob `dc5c2a33dec4766c20cdade384066cb6f838a4ba` / 127625
bytes / 1328 lines — matches the context given in the lane contract. No `CV2_BLOCKED_IDENTITY`.

### 0.2 Model policy — self-observation

Declared: `deepseek-flash` / reasoning `high` (per the spawn contract and `AGENTS.md` §21 for
security/adversarial certification work). **VERIFIED EFFECTIVE = `NOT_OBSERVED`.** This session exposes
no runtime metadata that names the effective model or reasoning level: the only DSH variables present are
`DSH_WEB_URL`, `DSH_SHELL`, `DSH_SESSION_ID`, `DSH_HOME` plus `npm_*`; there is no model/reasoning
variable and no runtime config surface reachable read-only from this lane. Recorded as `NOT_OBSERVED`
rather than guessed (workspace rule 13/21).

### 0.3 Method and limits

Static, read-only inspection of the frozen revision-5 text (`4addd9c2`), the revision-4 text
(`b3056550`), and the in-run remediation lane memo `RA-change-history-mbc1.md` /
`RB-retention-semantics-fv2b1.md`. Section bodies were hashed independently with a purpose-written reader
(no spec file written, no scratch file created). No `codesign` re-execution, no fixture parsing and no
live probe were performed in this lane; where the preserved Stage-B fixture matters, lane `RB`'s
read-only measurement is cited **as external evidence, marked as such**.

---

## 1. Independently derived touched-section set (revision 4 → revision 5)

Derived by my own per-section-body SHA-256 over the two frozen blobs (`git show <rev>:<spec>`), keyed by
heading level + section number, 70 sections per revision. Raw result:

```
=== SPECIFIC SECTION BODY HASHES (rev4 -> rev5), sha256 truncated to 16 hex ===
  §2.2   r4=92a5799cc078255e r5=92a5799cc078255e  IDENTICAL
  §8.4   r4=48b92ec59055e148 r5=48b92ec59055e148  IDENTICAL
  §8.5   r4=dfb03d181d894ad2 r5=dfb03d181d894ad2  IDENTICAL
  §8.7   r4=3875f0279ebc1110 r5=4300ea138702aed3  *** DIFFERS ***
  §9.4   r4=2773ffce659cfbbd r5=985045a876a8c6b9  *** DIFFERS ***
  §9.5   r4=d2eb54cb8a05d974 r5=7799505babb8c734  *** DIFFERS ***
  §9.6   r4=4f07f0ac5b860aa6 r5=4f07f0ac5b860aa6  IDENTICAL
  §9.7   r4=758d3c50dc8e2713 r5=758d3c50dc8e2713  IDENTICAL
  §10.4  r4=65bef15b89f12307 r5=9deb43d4f41d3637  *** DIFFERS ***  (heading renamed too)
  §12.1  r4=025ec4477f43ff17 r5=025ec4477f43ff17  IDENTICAL
  §12.2  r4=36a1ab752a34d345 r5=36a1ab752a34d345  IDENTICAL
  §12.3  r4=a158bc32df583bb0 r5=a158bc32df583bb0  IDENTICAL
  §12.4  r4=bf95b919b377a8b9 r5=bf95b919b377a8b9  IDENTICAL
  §12.5  r4=ecea2793407cc1ea r5=244a7e2b987bdf98  *** DIFFERS ***
  §12.6  r4=95013c1fe73a81e4 r5=95013c1fe73a81e4  IDENTICAL
  §14.2  r4=b7dad4eb97320912 r5=be74e2b0e64b1f54  *** DIFFERS ***
  §5.2   r4=5008c87209b4ea95 r5=efd9cf50b2c77949  *** DIFFERS ***
  §4.2   r4=c8247acff7490acb r5=784a89375a53b7b0  *** DIFFERS ***
  §3.1   r4=51fd979102436d5f r5=b49d33d9c4a7f029  *** DIFFERS ***
  §1.1   r4=97726f260859f6be r5=2aeb102d5707dc04  *** DIFFERS ***
  §13.1  r4=826a636a86641ce6 r5=eb7cbe7e74a75f47  *** DIFFERS ***
  preamble (lines 1-33 incl. the selected-architecture line): r4=394a8712c610462f r5=394a8712c610462f IDENTICAL
  §2     r4=9c103e902a9f0893 r5=9c103e902a9f0893 IDENTICAL
  §2.1   r4=869f80ff6d63b84c r5=869f80ff6d63b84c IDENTICAL
  §2.3   r4=c3ffdcfa1ba5df5d r5=c3ffdcfa1ba5df5d IDENTICAL
  only in r4: ### 10.4 'Consumption record for the design record'
  only in r5: ### 10.4 'Recording of the design record'
  differing section bodies (all 70 keys compared): 20 = 10 containing parents + 10 leaves; plus the §10.4 heading rename
```

**Derived touched set (leaf/section-body changes, 11):**
`§1.1, §3.1, §4.2, §5.2, §8.7, §9.4, §9.5, §10.4, §12.5, §13.1, §14.2`.

**Containing parents whose rolled-up body also differs (10):**
`§1, §3, §4, §5, §8, §9, §10, §12, §13, §14`.

This is **exactly** the 11-surface set claimed in the freeze commit message ("Surfaces touched (11,
mechanical): §1.1 §3.1 §4.2 §5.2 §8.7 §9.4 §9.5 §10.4 §12.5 §13.1 §14.2"), and the freeze message's
additional claim that "Nothing else: TABLE-EDGES, ranks, all §3.3 echoes, §8.4/§8.5 B1, §9.6, §9.7,
§11, §12.1-§12.4, §12.6, §14.3/§14.4, §15 V-1..V-21, §16, §17 and P22/P23 are untouched" is
independently **CONFIRMED** by the hash table above (all of §4.4 `TABLE-EDGES` lives inside §4, whose only
differing child is §4.2; §6, §7, §11, §15, §16, §17 do not appear in the differing set at all).

---

## 2. Confirmations independent of the attacks

### 2.1 `§8.4` exact-`S8`/B1 model unchanged; B1 constant exactly twice, same value

- §8.4 body sha256 prefix `48b92ec59055e148` — **IDENTICAL** in `b3056550` and `4addd9c2`.
- §8.5 body sha256 prefix `dfb03d181d894ad2` — **IDENTICAL**.
- B1 constant `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` occurs **exactly twice**
  (`grep -c` = 2), at line **584** (§8.4, "its sha256 **is** …") and line **836** (§10.2, the normative
  constant), with the same value and no divergent copy. `§10.2` body is inside §10, whose only differing
  child is §10.4 → §10.2 is byte-identical too.

### 2.2 Architecture A′ unchanged

- Preamble lines 1–33 (including the title block and the **selected-architecture** line 23–24:
  "**Selected architecture:** **A′** — privacy-reduced, content-addressed, CodeDirectory-anchored
  build-output evidence projection, **absorbed by the existing node `S9`**") —
  sha256 `394a8712c610462f` **IDENTICAL**.
- §2 (`9c103e902a9f0893`), §2.1 three non-collapsible principles (`869f80ff6d63b84c`), §2.2 design
  authority + `DR-1`…`DR-9` + the `OD-1(a)`-only structural statement (`92a5799cc078255e`), §2.3
  (`c3ffdcfa1ba5df5d`) — **all IDENTICAL**. Since `DR-1`…`DR-9` and the "**`OD-1(a)`-only is a structural
  property**" list (lines 117–134) are inside §2.2, both are byte-identical.

### 2.3 Privacy sections byte-identical to revision 4

| Section | r4 sha256 (16) | r5 sha256 (16) | Verdict |
|---|---|---|---|
| §12.1 Admission rule | `025ec4477f43ff17` | `025ec4477f43ff17` | IDENTICAL |
| §12.2 `S1` closed field set | `36a1ab752a34d345` | `36a1ab752a34d345` | IDENTICAL |
| §12.3 raw host discovery | `a158bc32df583bb0` | `a158bc32df583bb0` | IDENTICAL |
| §12.4 signing identity (**incl. retention table lines 956–966 and the normative privacy rule lines 968–979**) | `bf95b919b377a8b9` | `bf95b919b377a8b9` | IDENTICAL |
| §12.6 scope + `MB-13` residual | `95013c1fe73a81e4` | `95013c1fe73a81e4` | IDENTICAL |
| §12.5 honest statement | `ecea2793407cc1ea` | `244a7e2b987bdf98` | DIFFERS (intended) |

### 2.4 Requirements/CMS: bytes unretained, digests retained

- **Bytes unretained.** §8.3's byte-exact projection table (lines 529–540) retains only: code region,
  `Info.plist`, `CodeResources`, superblob structural index, `CodeDirectory`, `Entitlements` blob,
  `DER-Entitlements` blob, `identity.json`. No `Requirements` row, no `CMS-Signature` row. §2.1
  line 96: "Because the Requirements and CMS blobs are intentionally elided…". §12.5 line 1028:
  "Raw discovery bytes, the Requirements blob, the CMS blob and its certificate chain, and the
  human-readable signing identity are **not retained**". §12.6 line 1048–1049: "the two
  personal-data-bearing signature components — the `Requirements` blob and the `CMS-Signature` blob —
  are elided with digests retained only as seal-time measurements". **`REQUIREMENTS_CMS_BYTES_RETAINED = NO`** ✓
- **Digests retained.** §12.4 line 960: "Requirements blob digest (special slot −2) and CMS blob digest |
  retained in the seal's `identity.json` as a **digest**, each under its own name (consumed by `P12`)";
  §8.7 line 654 (Requirements), line 655 (CMS); §8.7 line 664 (both, as the closed set);
  §12.5 line 1030–1032 (only two retained digest forms, "the **only** members of
  `MEASUREMENT_ONLY_DIGEST_KEYS`"). **`REQUIREMENTS_CMS_DIGESTS_RETAINED = YES`** ✓

---

## 3. Attack-by-attack adjudication

### ATTACK 1 — Launder an ordinary missing pre-image as measurement-only → **DEFENDED**

Counterexample attempts and their outcomes:

1. **Omit an `S8`/code-slot/member-blob pre-image and re-record its digest in mode B.** Condition 1
   (closed membership) defeats it: "A recorded digest is in mode B only if **all three** conditions hold:
   1. **Closed membership.** Its recorded key is a member of the closed, verifier-derived, **exhaustive**
   set `MEASUREMENT_ONLY_DIGEST_KEYS`, whose entire declared membership is exactly two members"
   (lines 738–743). An `S8`/`slot_n1`/`info_plist`/member key is not one of the two → mode B refused; mode A
   fails because the pre-image is absent → `EVIDENCE_NOT_RETAINED` fires. Fail-closed, as intended.
2. **Record the `S8` digest *under the key* `requirements_blob_sha256` (key-spoof).** Condition 2 (lawful
   elision) defeats it: "`P12` holds for the corresponding superblob member: the member is
   elided-with-digest and the recorded digest equals its slot or declared derived binding" (lines 748–750);
   the `S8` digest ≠ slot −2 → `P12`/`SEAL_PROJECTION_ELISION_INVALID`. Even if `P12` were somehow
   satisfied, condition 3 (lines 751–754) defeats it independently: the retained exact `S8` bytes are a
   present pre-image, so "mode B is **refused**".
3. **Omit the digest entirely so it leaves `P20`'s domain.** Two independent predicates still bind:
   `P8` (line 390) requires the exact `S8` bytes retained byte-exact (`S8_NOT_RETAINED_EXACTLY`), and
   `P12`/`SEAL_PROJECTION_ELISION_INVALID` (line 394/1099) requires every superblob member to be
   "neither retained nor elided-with-digest" — i.e. an elided member must carry a recorded digest.
4. **Producer-selectability.** There is none. Line 725–727: "No artifact field, label, flag or narrative
   selects, proposes or exempts a mode: the assignment is a total function of the recorded value, the
   sealed superblob structure and the closed set declared below." Line 743–745: "That constant is the
   sole authority for its own membership. It is **not** a field of any artifact, and no artifact of this
   design carries a retention-mode, class or exemption field; such a field would violate `I-12`, `V-12`
   and `V-18`." `P20` (line 404): "No artifact field, label or narrative selects a mode." The recording
   artifact `identity.json` is owned by the **verifier** (`S9` owner = verifier, §3.1 line 176).
   **DEFENDED.**

### ATTACK 2 — Lose the Requirements/CMS measurement record → **DEFENDED**

- **Where the record lives.** §9.5 lines 756–759: "The measured subject, the measurement class, the
  digest algorithm, the digest value, the reason the pre-image is intentionally elided and the
  seal-subject identity are all recorded explicitly in the seal's `identity.json`, a member of commit
  `B`'s tree inherited by `S13`; that record resolves by arm (a) and survives into `S13` via `S9`."
  §8.2 line 517: "`identity.json` is a member of `B`'s own tree"; §8.3 row 8 (line 538) retains it as a
  projection member.
- **Which arm retains it.** Arm (a) — "a path present in `S13`'s tree" (§9.4 line 711), reached through
  `P21`/§9.6 additivity (§2.5 below).
- **Absent / scratch-only / lost.** Defeated by three sentences: (i) lines 732–734 — "The ephemeral
  scratch directory, the build-products directory and the sealed destination are **never** an acceptable
  home for retained evidence"; (ii) `EVIDENCE_NOT_RETAINED`'s own definition (line 1105) — "a value
  recorded in this generation's own artifacts is assigned to no retention mode of §9.5 … a missing
  required digest … satisfies neither mode"; (iii) `TABLE-TIER1-GATE` row 16's expected result
  (line 1189) — "**exactly the two enumerated elided-member digests resolve as retained measurement
  records** … else `EVIDENCE_NOT_RETAINED`". If the record were absent, the two mandated digests would
  resolve as neither mode and the gate row could not verify. **DEFENDED.**

### ATTACK 3 — Any surviving obligation requiring the elided pre-images to exist/resolve → **DEFENDED**

Every hit from an exhaustive text search for `Requirements`, `CMS`, `elided`, `pre-image`, `special slot`,
`recompute`, `reconstruct`, `resolve`, examined and dispositioned:

| Line | Surface | Requires the elided pre-image? |
|---|---|---|
| 96 | §2.1 prose | No — states the blobs are intentionally elided |
| 394 | `P12` | **No** — "Every superblob member is retained byte-exact **or elided-with-digest**, and every elided member's recorded digest equals its slot or declared derived binding". The disjunct *permits* elision |
| 511–512 | §8.2 `N4b` re-read | No — operates on the **produced bundle** at `N4b`, where the pre-image exists transiently; not a later obligation |
| 519 | §8.2 `identity.json` fields | No — records the digests, not the bytes |
| 534 | §8.3 row 4 | No — "makes the projection reconstructible and every elision auditable" (the *projection*, not the elided objects) |
| 554–556 | §8.3 index format | No — "an elided blob's **length** remains recoverable … an elided blob's **internal magic** is not recoverable" |
| 620 | §8.5 | No — hypothetical about CodeDirectory inputs, not an obligation |
| 654 | §8.7 Requirements row | **No, and it is explicit**: "The elided bytes are gone: the auditor **cannot** recompute the digest from the object" |
| 655 | §8.7 CMS row | No — "The auditor can compare the **recorded** digest only" |
| 663 | §8.7 class 1 | **No** — enumerates `INDEPENDENTLY_RE_VERIFIABLE` members, and special slots are **only** "−1, −3, −5, −7"; the −2 slot is deliberately absent |
| 664 | §8.7 class 2 | No — names the two digests as the entire membership; `signingTime`/cert chain "outside `P20`'s domain" |
| 736–737 | §9.5 Mode B | **No, and it is explicit**: "The underlying elided bytes are **intentionally not retained** and must not be required to resolve" |
| 1099 | `SEAL_PROJECTION_ELISION_INVALID` | No — mirrors `P12` |
| 1105 | `EVIDENCE_NOT_RETAINED` | No — "or while a retained pre-image exists" (the opposite condition) |
| 1184 | gate row 11 | No — "reconstruct the projection manifest **from the produced bundle**; require the −2 slot and CMS digests to equal the declared elision digests" — a seal-time digest-equality check while the produced bundle exists at `N4b` |
| 1189 | gate row 16 | No — "exactly the two enumerated elided-member digests resolve as **retained measurement records**" |
| 1194 | gate row 21 | **No, and this is the decisive negative**: "from `B`'s tree alone, recompute member digests, the CodeDirectory identity, the code slots, **the special slots −1/−3/−5/−7** against the retained blobs, and re-measure the retained exact `S8` bytes and their digest" — −2 is deliberately excluded |

`TABLE-EDGES` (§4.4, rows 1–28, byte-identical) and `§9.6` (byte-identical) contain no edge or membership
rule naming the `Requirements` or `CMS-Signature` object. `P19`, `P21`, `P22`, `P23` name no such
obligation. **No surviving obligation requires the elided pre-images to exist or resolve. DEFENDED.**
*(One precision note, R-4 below: line 1184's check text says "from the produced bundle", while §14.2
line 1155–1156 says the gate is "re-asserted before `N7`"; at `N7` the lawful source is `B`'s tree
(`P6`/`I-9`). Readable as "reconstruct the manifest from the retained structural index + `CodeDirectory`",
which §8.3 row 4 exists to make possible, so no pre-image obligation arises; flagged for the gate lane.)*

### ATTACK 4 — Claim the seal-time digest is independently recomputable → **DEFENDED**

No sentence permits recomputation. The defeating sentences, in the strongest order:

1. §8.7 line 657–659 (normative): "**A retained digest of an elided object is evidence of the digest
   recorded at seal time.** It is **not** evidence that a later auditor can reconstruct or semantically
   inspect the elided bytes. That sentence is normative and forbids the opposite claim".
2. §8.7 line 654: "the auditor **cannot** recompute the digest from the object and **cannot** read the
   designated-requirement expression."
3. §8.7 line 655: "The auditor can compare the **recorded** digest only. Later semantic inspection of the
   CMS blob — including the certificate chain, the leaf common name, and any email address — is
   **unavailable by design**."
4. §8.7 line 664: "Reconstructing the underlying bytes, or inspecting them semantically, is impossible
   from the retained projection."
5. §9.5 line 760–761: "The retained measurement record is evidence of **what was measured at seal time**.
   It is **not** evidence that a later auditor can recompute the digest."

Nearest miss, examined and cleared: §8.3 row 4 (line 534) "makes the projection reconstructible and every
elision auditable" — the object of "reconstructible" is the *retained projection* (index + elision map),
not the elided bytes, and line 659 forbids the stronger claim. §8.5 does permit re-derivation of the
**CodeDirectory** identity from retained bytes — that pre-image *is* retained, and §8.5 says so
("re-derivable from `B`'s retained bytes", line 640). **DEFENDED.**

### ATTACK 5 — Break `S9`/`S13` retention of `identity.json` and the measurement record → **DEFENDED**

- **Does the packaging rule carry it?** §9.6 line 779–782: "`S13` is a pure-addition descendant with
  `parent(S9) = S7` and `parent(S13) = S9`. Mechanically, `git diff --diff-filter=MDRT --name-only S7 S13`
  is **empty**, and so are `S7..S9` and `S9..S13`; every path in `S7`'s tree and in `S9`'s tree exists in
  `S13`'s tree with an identical blob." `P21` (line 405) restates the same mechanically:
  "`git diff --diff-filter=MDRT --name-only` is empty for `S7`..`S9`, `S9`..`S13` and `S7`..`S13`, and
  every `S7`/`S9` path is byte-identical in `S13`'s tree". A deleted path is `D`, a modified path is `M`
  — both are in the filter — so `identity.json` (a member of `B`'s = `S9`'s tree) cannot be lost without
  `EVIDENCE_PACKAGE_NOT_ADDITIVE` firing. `V-16` (line 1279) re-checks all three ranges.
- **Does Mode B depend on an arm it cannot reach?** No. Condition 1 is a constant lookup (no arm).
  Condition 2 re-checks `P12` for the sealed superblob, re-establishable from the retained structural
  index + `CodeDirectory` (§8.3 row 4; gate row 21 line 1194). Condition 3 scans `S13`'s tree and tracked
  paths at `N7`, where `S13` exists. The record itself resolves by arm (a). All reachable.
- **`S8`/`S13` pairing.** `P8` (line 390): "The exact `S8_VERIFIER_EXTRACTION_BYTES` read at `N5` are
  retained byte-exact in `S13`'s tree"; §9.6 line 783–784: "`S8`, `S11`, `S12` and `S10` are committed
  into `S13`'s tree as new paths, so §9.5 arm (a) can retain them". **DEFENDED.**

### ATTACK 6 — Enter mode B without the `P12` elision binding → **DEFENDED**

Mode B condition 2 makes `P12` a **necessary** condition ("A recorded digest is in mode B only if **all
three** conditions hold … 2. **Lawful elision.** `P12` holds for the corresponding superblob member"),
and line 749–750 sharpens it: "A digest that is not the lawful elision digest of a superblob member is
never admissible in mode B." Mode B is also not a reference class: §9.5 lines 765–768 and §9.4's opening
rule ("No class may be resolved by pretending it is another") leave `P19`'s four classes and four arms
untouched, so no bypass exists through re-classification. **DEFENDED.**

Partial-credit observation (R-3 below): for the `CMS-Signature` key, `P12`'s comparison is against a
"declared derived binding" that §8.7 line 655 identifies as the seal's own recorded digest — i.e. for that
one key `P12`'s equality is self-referential and supplies no independent check. This is honestly disclosed
("the CMS signs the `CodeDirectory`, not vice versa, so it is not self-anchorable") and it cannot launder
an ordinary digest, because condition 3 refuses mode B whenever a pre-image resolves and condition 1
restricts the key to the one closed member.

### ATTACK 7 — Modes not exhaustive / not exclusive → **BROKEN** (blocker `CV2-B1`)

**The enumerated values all resolve to exactly one mode** (these sub-checks pass):

| Value (recorded in `S8`/`S9`/`S11`/`S12`/`S10`) | Mode | Basis |
|---|---|---|
| exact `S8` bytes and their digest | A | bytes retained in `S13`'s tree → arm (a); §8.7 line 663; `P8` line 390 |
| `CodeDirectory` identity `sha256(CodeDirectory)` | A | pre-image retained (§8.3 row 5); §8.7 line 663 |
| special slots −1, −3, −5, −7 | A | pre-images retained (§8.3 rows 2, 3, 6, 7); §8.7 line 663 |
| `Requirements` −2 slot value | B | key `requirements_blob_sha256` (line 742); `P12` binding is the slot itself; no pre-image |
| commit `B`'s commit SHA | A | `COMMIT_OBJECT_REFERENCE`, arm (c); §9.5 lines 765–768; `P5b` line 387 |
| commit `B`'s **tree** SHA | A | arm (c) as amended in rev5 — §9.4 line 708 "or the tree-object identity of such a commit (e.g. commit `B`'s tree SHA) … `git cat-file -e <sha>^{tree}`"; §9.5 lines 769–771. **This is exactly the hole lane `RB` found as `B1-c`, and rev5 closes it.** |
| member blob ids | A | "a member blob identity through the projection path that carries it, under arm (a)" (lines 768–770) |
| `S1`…`S4` digests | A | anchored bytes in `S7`'s tree, inherited byte-identically by `S13` (arm (a)); `P18c` line 402 |
| the `S10` digest "recorded in `S13`" | out of domain | `S10` excludes itself (`P16` line 398) and `N6a`/`N6b` forbid `S11`/`S12` from recording `S10` (§4.2 lines 263–264); `S13`'s own tree entries are outside `P20`'s enumerated domain. No ambiguity, no mode needed; and if treated as a value it resolves trivially under arm (a) |
| the design record's recorded digest (`P17`) | A / exempt | see Attack 8 |

**Counterexample (`CV2-B1`).** The partition is **not total over the declared special-slot set**.
`§8.3` line 564–566 declares `nSpecialSlots = 7`, and the whole `CodeDirectory` (line 535) — i.e. all seven
256-bit special-slot entries — is retained byte-exact in `B`'s tree, inherited by `S13`. The frozen text
assigns a disposition to only **five** of them: −1/−3/−5/−7 (retained members, §8.7 line 663 and gate row 21
line 1194) and −2 (mode B, §8.7 line 664). **Special slots −4 and −6 are assigned to no class and no
mode anywhere in the frozen text** — searches for `−4`, `−6`, `all-zero`, `no object` and `nSpecialSlots`
return only the declaration at line 565 and the unrelated zero-padding measurement at line 547.
Meanwhile:
- §8.2 line 519 requires `identity.json` to record "**the slot digests**", unqualified, and §8.3 row 8
  (line 538) makes that enumeration `identity.json`'s authoritative field set ("that enumeration is the
  authority");
- §8.7 line 659 asserts "the retained projection divides into **exactly two classes**";
- `P20` line 404 asserts that *every* recorded evidence value "is assigned by the **verifier** to exactly
  one applicable retention mode declared by §9.5 and satisfies it".

For an unbound special slot the retained value is an all-zero 256-bit entry. Under the frozen text it is
(i) structurally present in a retained generation artifact (`S9`), and (ii) on the unqualified §8.2
reading, a recorded digest of `identity.json`. It then satisfies **neither** mode: Mode A fails because
there is no referenced object/pre-image to resolve (no path in `S13`'s tree and no tracked path hashes to
an all-zero value), and Mode B is **refused** because its key is not one of the two members of
`MEASUREMENT_ONLY_DIGEST_KEYS` (lines 738–743). `EVIDENCE_NOT_RETAINED` therefore fires
(line 1105: "a value recorded in this generation's own artifacts is assigned to no retention mode of
§9.5"), and `TABLE-TIER1-GATE` row 16 (line 1189) cannot verify — the same failure shape `FV2-B1`
produced in revision 4, re-entering through the two slot values the repair did not classify.
Additionally, §8.7's "exactly two classes" claim is falsified as an exhaustiveness claim over the
declared `nSpecialSlots = 7`.

**No defeating sentence exists.** The closest defence is an *inference* from §8.7's enumeration (the design
recognises only five slot values in play, therefore "the slot digests" means those five and an unbound slot
denotes nothing). The frozen text never states it: there is no sentence declaring an unbound or all-zero
special slot to be "no object", outside the two classes, or outside `P20`'s domain.

**Corroborating in-run evidence (external, marked as such).** Remediation lane
`RB-retention-semantics-fv2b1.md` independently reported this exact gap as `B1-b` (its §1.7, §3.2(b),
§3.6 item 1, and its envelope `ADDITIONAL_FINDINGS`), supplied the missing paragraph ("**Special-slot
disposition, stated completely.** … Special slots −4 and −6 **denote no object**: an all-zero special slot
carries no object binding, is therefore not a recorded digest, and is outside both modes and outside
`P20`'s domain"), and measured the preserved fixture read-only as `-4 ALL_ZERO`, `-6 ALL_ZERO`.
Revision 5 applied three of `RB`'s four additional corrections (`B1-c` → §9.4 arm (c) tree extension +
§9.5 "Git object identities"; `B1-d` → §3.1 `S11` row and §4.2 `N6a`/`N6c` "and the design-record values
required by `P17`"; `B1-e` → §12.5 narrowing) but **not `B1-b`**, even though both §9.5 and §8.7 — the
natural homes — were among the eleven surfaces it touched.

**Recommended (not applied — `REVIEW_ONLY`):** add `RB` §3.2(b)'s "Special-slot disposition, stated
completely" paragraph to §9.5 (or §8.7), i.e. declare −1/−3/−5/−7 mode A, −2 mode B, −4/−6 as denoting no
object and outside both modes and `P20`'s domain, and a non-zero/foreign slot outside the seven named
members as a `P12` failure; and align `TABLE-TIER1-GATE` row 21 (line 1194) and §8.7's class rows with that
disposition. This is a one-paragraph, count-neutral repair.

**Verdict: BROKEN → blocker `CV2-B1` = `UNASSIGNED_SPECIAL_SLOTS −4/−6`.**

### ATTACK 8 — The design-record exemption → **DEFENDED** (narrowly; precision finding R-1 recorded)

- **Is it too broad?** No. §9.5 lines 773–775 name exactly two subjects: "Both the
  `AUTHORITY_DESIGN_RECORD_REFERENCE` of §9.4 **and** the digest of the design record's bytes recorded by
  `P17` in `S10` and `S11` are outside this rule's pre-image-resolution requirement." No ordinary digest
  can enter: the exemption is keyed to the design record's identity and to the one `P17`-recorded digest,
  and mode B's membership is closed independently.
- **Does a tracked-path / arm-(b) alternative exist for that digest?** Yes as a matter of fact — the
  design record's authority path (`docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`,
  §7.2 line 467/470–473) is a tracked repository path introduced by revision 3's turn and therefore present
  in this generation's `S7` tree, so arm (b) would reach it. But §9.4's opening rule ("No class may be
  resolved by pretending it is another", line 701) plus Mode A's "under that object's **own declared
  reference class**" (line 730) block arm (b) for a value whose declared class is
  `AUTHORITY_DESIGN_RECORD_REFERENCE`. **The exemption is therefore load-bearing, not redundant.**
- **Too narrow / unsatisfiable?** This is the sharp edge, and it is defeated by two sentences read
  together: (i) the Exemption itself, which names the exact value and places it outside the rule's
  pre-image-resolution requirement — i.e. outside the Mode A requirement that Mode A's arm list
  "(a), (b) or (c)" would otherwise make unsatisfiable for an arm-(d) object; and (ii) §10.4 lines
  874–876, which enumerates the arms `P20`'s values resolve against as "this generation's own `S13` tree
  (arm a), paths that already existed at this generation's `S7` (arm b), the object database (arm c) and
  **the design record (arm d)** alone". Read with those two sentences, the design-record digest is assigned
  Mode A with its resolution supplied by arm (d), exactly one mode applies, and `P19`'s exactly-one-arm
  rule plus §7.2's tuple are untouched (mode B is a predicate mode, not a fifth reference class; `V-17`
  line 1280 and gate row 15's four-class fixture are unaffected).
- **Coherence with `P19`/§7.2.** Coherent: §9.4's arm (d) resolves the reference by the full §7.2 tuple
  `(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, decision_record_id)`; the
  exemption reuses that arm for the one recorded digest and creates no new class.
- **Non-blocking precision finding `R-1` (recorded, not elevated):** revision 4's wording was "The design
  record of §2.2 resolves by arm (d) and is not **covered by this rule**"; revision 5 narrowed it to
  "outside this rule's **pre-image-resolution requirement**" while Mode A still lists only
  "(a), (b) or (c)". A formalist implementer who reads `P20`'s universal quantifier and
  `EVIDENCE_NOT_RETAINED`'s row (line 1105, which contains no carve-out) before reaching the
  "**Exemption.**" paragraph can still conclude the value "satisfies neither mode". Recommended
  (future revision, free): restore "outside this rule" or state the value's resulting mode explicitly
  ("assigned to mode A, resolving by arm (d)"). **DEFENDED** on the text as written.

### ATTACK 9 — Privacy/elision regression → **DEFENDED**

- **`INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` intact and lists the retained `S8` bytes + digest and
  B1.** §8.7 line 663: "… the **retained exact `S8` bytes** and their `sha256`; the bundle identifier and
  the team identifier, both re-read from the retained `CodeDirectory`; and B1, re-evaluated as a digest over
  the **retained exact `S8` bytes`**". Membership is otherwise unchanged from revision 4 (revision 4's
  string "special slots −1, −3, −5, −7 recomputed against retained members" is preserved verbatim), and
  the `S8`/B1 entries were present in revision 4 as well. ✓
- **`RETAINED_SEAL_TIME_MEASUREMENT_ONLY` names exactly the two recorded digests as the closed set and
  places `signingTime`/cert chain outside `P20`'s domain.** §8.7 line 664: "the two recorded elided-member
  digests of §12.4 — the `Requirements` blob digest, which **is** CodeDirectory special slot −2, and the
  `CMS-Signature` blob digest — these being the entire membership of `MEASUREMENT_ONLY_DIGEST_KEYS`
  (§9.5); … and the CMS `signingTime` and the certificate chain, neither of which is recorded as a digest
  value and both of which are therefore **outside `P20`'s domain** … **No `P20` obligation is created for
  the CMS `signingTime` or the certificate chain**, because neither is a recorded digest." ✓ This is
  exactly the narrowing lane `RB` required (`M5`), and it removes revision 4's over-broad membership
  ("the `Requirements` elided bytes and their −2 special-slot value; the `CMS-Signature` elided bytes and
  their digest; the CMS `signingTime` and the certificate chain").
- **§12.4 retention table + normative privacy paragraph, §12.2, §12.3, §12.6 byte-identical to revision 4**
  — verified by hash in §2.3 above. The normative privacy rule (lines 968–979), the structural
  team-identifier disclosure, the forbidden-claim list (line 976–977), and the `P13` scan-domain clause
  (lines 992–994) are untouched. ✓
- **Requirements/CMS bytes unretained, digests retained** — verified in §2.4. ✓
- Revision 5's §12.5 also fixes lane `RB`'s `B1-e`: "Of that list only two have a retained digest form,
  and they are the **only** members of `MEASUREMENT_ONLY_DIGEST_KEYS` (§9.5) … Raw discovery bytes, the
  certificate chain and the human-readable signing identity are retained **neither as bytes nor in any
  digest form**." ✓

---

## 4. Further adversarial attempts (not in the numbered brief) and their outcomes

- **R-2 (= `CV2-B1`).** Unbound special slots −4/−6 — see Attack 7. **BREAKS the mode partition.**
- **R-3. `P12`'s check for the `CMS-Signature` key is self-referential.** §8.7 line 655 gives the CMS
  blob's binding as "an exact digest recorded in the seal", so condition 2's "recorded digest equals its
  slot **or declared derived binding**" compares the seal's value with itself. Consequence: an arbitrary
  value placed under `cms_signature_blob_sha256` passes condition 2 vacuously. It still cannot launder an
  ordinary retained digest (condition 3 refuses mode B whenever a pre-image resolves, and condition 1
  restricts the key). The limit is honestly disclosed ("the CMS signs the `CodeDirectory`, not vice versa,
  so it is not self-anchorable"; "The auditor can compare the **recorded** digest only"). **Not a
  blocker; a closing-recommendation item.**
- **R-4. Gate row 11's source text vs the "re-asserted before `N7`" clause.** Row 11 (line 1184) says
  "reconstruct the projection manifest **from the produced bundle**", while §14.2 (lines 1155–1156) says
  the gate "is evaluated **before entry** and re-asserted before `N7`". At `N7` the produced bundle is
  scratch (§9.5 lines 732–734) and `P6`/`I-9` make `B`'s tree the only lawful subject. Read as
  "reconstruct the manifest from the retained structural index + `CodeDirectory`" (§8.3 row 4 exists for
  exactly that), no pre-image obligation arises and no conflict with `P6` results. **Not a blocker;
  cross-lane note for the graph/gate lane.**
- **R-5. Mode B condition 3's domain is tracking-scoped.** "no path in `S13`'s tree and no **tracked**
  repository path hashes to the recorded digest" (lines 751–752). On this machine the preserved fixture
  `.stage-b-build/…` contains the real `Requirements`/`CMS-Signature` bytes but is untracked (it appears
  as `?? .stage-b-build/` in the primary worktree, and is **absent** from this lane worktree). A
  present-but-untracked pre-image therefore does not refuse mode B. This is coherent with a
  tracking-scoped retention guarantee, and it is not a laundering channel because mode B is closed to two
  keys whose pre-images are elided from tracked evidence by construction. **Not a blocker.**
- **R-6. Values outside `P20`'s enumerated domain.** `S3`'s echoed authority blob ids
  (`applicable_spec_blob`, `applicable_plan_blob`, `design_record_blob`, `base_controller_commit`,
  §7.2/§7.3) live in `S3`, which is not in `P20`'s parenthetical domain (`S8`, `S9`, `S11`, `S12`,
  `S10`); their pre-images are repository objects resolvable under arm (b). Likewise `S13`'s own tree
  entries and `S13`'s commit SHA (recorded forward only in the tracked run ledger). Benign scoping: no
  unsatisfiable value results, and the omission cannot hide a *required* digest because required digests
  are mandated into `S11`/`S10`/`S12` by `P8`, `P18c`, `P9`, `P17` and `P5b`. **Not a blocker.**
- **R-7. Content digests vs git blob ids in §9.4's arm mechanisms.** `P20`'s values include raw `sha256`
  content digests (`§8.5`'s `sha256(CodeDirectory)`, `§8.4`'s `sha256(S8)`, `S1`…`S4`), while §9.4's arm
  (a)/(b) mechanism column speaks of path presence and "`git hash-object` … compared to the tree's blob
  id". The operative reading is Mode A = "the retained bytes at that path hash, under the declared
  algorithm, to the recorded digest", which §8.7 line 663 already uses ("Pure arithmetic over retained
  bytes"). Pre-existing in revision 4 (the "resolve to a retained home by arm (a), (b) or (c)" wording is
  identical in `b3056550`), so **not a revision-5 regression; clarity note only.**
- **R-8. Cross-lane record-identity observation (outside this lane's scope).** The frozen revision-5
  artifact still self-identifies as `**REVISION 4**` in its H1 (line 1) and in the §1 "Revision identity"
  paragraph (line 6), and §1.1's heading is "What revisions 3 and 4 change", while the freeze commit and
  this run call it revision 5. The preamble is byte-identical to revision 4's. Flagged for the
  record-honesty / change-history lane (`CV3`); this lane's retention verdict does not depend on it.

---

## 5. Verdict

| Item | Result |
|---|---|
| `SPEC_FREEZE_COMMIT_VERIFIED` | **YES** (`4addd9c26fa98a7fbb544a44d541967c084a3b42`) |
| `SPEC_BLOB_VERIFIED` | **YES** (`c35416c9d6b67418a18cfd504d3307f998dabd74`) |
| `SPEC_SHA256_VERIFIED` | **YES** (`ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92`) |
| `SPEC_LINES_VERIFIED` | **YES** (1395) |
| `S8_B1_UNCHANGED` | **YES** |
| `A_PRIME_UNCHANGED` | **YES** |
| `PRIVACY_SECTIONS_UNCHANGED` | **YES** (§12.1–§12.4, §12.6 byte-identical; §12.5 intentionally narrowed) |
| `REQUIREMENTS_CMS_BYTES_RETAINED` | **NO** |
| `REQUIREMENTS_CMS_DIGESTS_RETAINED` | **YES** |
| `FV2-B1` (both instances: `Requirements`/CMS pre-image; §10.4 cross-generation `S10` digest) | **CLOSED** — the two-digest mode-B exception is closed, verifier-derived, `P12`-bound and proven-absent-pre-image guarded; the §10.4 cross-generation chain is removed and replaced by per-generation independent recording (§10.4 lines 856–880, §3.1 `S11` row line 178, §4.2 `N6a`/`N6c` lines 263/265, `P17` line 399) |
| `CV2-B1` | **OPEN — `UNASSIGNED_SPECIAL_SLOTS −4/−6`** (see Attack 7) |
| **`VERDICT`** | **`CV2_BLOCKED`** |

**Blockers**

1. **`CV2-B1` — the two-class/mode partition is not total over the declared special-slot set
   (`nSpecialSlots = 7`).** `§8.3` line 565 declares 7 special slots; the whole `CodeDirectory` (line 535)
   is retained; the frozen text assigns a disposition to only −1, −2, −3, −5, −7. Special slots −4 and −6
   are assigned to no class and no mode, while §8.2 line 519 requires `identity.json` to record "the slot
   digests" unqualified, §8.3 row 8 makes that the authoritative field set, and §8.7 line 659 claims "the
   retained projection divides into exactly two classes". An unbound all-zero slot value therefore
   satisfies neither mode of the new `P20` (line 404: "exactly one applicable retention mode … and
   satisfies it"), so `EVIDENCE_NOT_RETAINED` can fire on an honest generation and `TABLE-TIER1-GATE`
   row 16 (line 1189) cannot verify — the same defect shape `FV2-B1` produced. No sentence in the frozen
   text declares an unbound/all-zero special slot to be "no object", outside the two classes, or outside
   `P20`'s domain. Independently reported as `B1-b` by in-run lane `RB-retention-semantics-fv2b1`
   (its §1.7, §3.2(b), §3.6 item 1) and not repaired by revision 5, although both §9.5 and §8.7 were
   among its eleven touched surfaces. Repair: adopt `RB`'s "Special-slot disposition, stated completely"
   paragraph and align gate row 21 (line 1194) and §8.7's class rows — count-neutral, one paragraph.

**Non-blocking findings recorded for the parent (do not gate certification by themselves)**

- **R-1** — §9.5's Exemption (lines 773–775) narrowed revision 4's "not covered by this rule" to "outside
  this rule's pre-image-resolution requirement" while Mode A still lists only "(a), (b) or (c)". Defended
  as written (the Exemption names the value; §10.4 lines 874–876 enumerate arm (d) among `P20`'s
  resolution arms), but a future revision should restore the broader phrasing or state the resulting mode.
- **R-3** — `P12`'s equality for the `CMS-Signature` key is self-referential; honestly disclosed, cannot
  launder ordinary digests.
- **R-4** — gate row 11's "from the produced bundle" text vs the "re-asserted before `N7`" clause (gate
  lane).
- **R-5** — Mode B condition 3 is scoped to tracked paths (coherent; not a laundering channel).
- **R-6** — `S3` echoes and `S13`'s own tree/commit values sit outside `P20`'s enumerated domain (benign).
- **R-7** — content-digest vs git-blob-id framing in §9.4's arm mechanisms (pre-existing; clarity only).
- **R-8** — the frozen artifact still self-identifies as REVISION 4 (H1 line 1, line 6, §1.1 heading);
  record-identity, owned by the change-history lane (`CV3`).

**No specification, code, script, test or schema was modified. `SPEC_MODIFIED = NO`. No other file was
written by this lane.**

---

## 6. Handoff envelope

```
LANE_ID = CV2-retention-s8-s9-privacy
STATUS = COMPLETE_REVIEW_ONLY
BRANCH = agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/CV2-retention-s8-s9-privacy
BASE_SHA = 4addd9c26fa98a7fbb544a44d541967c084a3b42
HEAD_SHA = <memo commit — see MEMO_COMMIT; pre-commit observed head == BASE_SHA>
MEMO_PATH = docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV2-retention-s8-s9-privacy.md
MEMO_COMMIT = <reported in the parent message>

SPEC_FREEZE_COMMIT_VERIFIED = YES
SPEC_BLOB_VERIFIED = YES (c35416c9d6b67418a18cfd504d3307f998dabd74)
SPEC_SHA256_VERIFIED = YES (ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92)
SPEC_LINES_VERIFIED = YES (1395)
VERDICT = CV2_BLOCKED
ATTACK_1_LAUNDER_MISSING_PREIMAGE = DEFENDED
ATTACK_2_LOSE_MEASUREMENT_RECORD = DEFENDED
ATTACK_3_REQUIRE_ELIDED_BYTES = DEFENDED
ATTACK_4_RECOMPUTABLE_CLAIM = DEFENDED
ATTACK_5_S9_S13_RETENTION = DEFENDED
ATTACK_6_P12_BYPASS = DEFENDED
ATTACK_7_MODES_EXHAUSTIVE_EXCLUSIVE = BROKEN
ATTACK_8_DESIGN_RECORD_EXEMPTION = DEFENDED
S8_B1_UNCHANGED = YES
A_PRIME_UNCHANGED = YES
PRIVACY_SECTIONS_UNCHANGED = YES
REQUIREMENTS_CMS_BYTES_RETAINED = NO
REQUIREMENTS_CMS_DIGESTS_RETAINED = YES
TOUCHED_SECTIONS_DERIVED = §1.1 §3.1 §4.2 §5.2 §8.7 §9.4 §9.5 §10.4 §12.5 §13.1 §14.2
  (containing parents whose rolled-up bodies also differ: §1 §3 §4 §5 §8 §9 §10 §12 §13 §14)
SPEC_MODIFIED = NO
BLOCKERS = CV2-B1 UNASSIGNED_SPECIAL_SLOTS (-4/-6 unassigned by the two-class/mode partition while
  §8.3 declares nSpecialSlots=7 and §8.2 records "the slot digests" unqualified; EVIDENCE_NOT_RETAINED
  can fire on an honest generation; same shape as FV2-B1; = in-run lane RB's B1-b, unrepaired by rev5)
NON_BLOCKING_FINDINGS = R-1 (design-record Exemption wording narrowed vs rev4) R-3 (CMS P12 binding is
  self-referential) R-4 (gate row 11 source text vs re-assert-before-N7) R-5 (mode-B condition 3 is
  tracking-scoped) R-6 (S3 echoes / S13 values outside P20's domain) R-7 (content digest vs git blob id
  in §9.4 arm mechanisms; pre-existing) R-8 (frozen artifact still says REVISION 4; change-history lane)
EFFECTIVE_MODEL_REASONING = NOT_OBSERVED (declared deepseek-flash / high; no runtime metadata surface)
```
