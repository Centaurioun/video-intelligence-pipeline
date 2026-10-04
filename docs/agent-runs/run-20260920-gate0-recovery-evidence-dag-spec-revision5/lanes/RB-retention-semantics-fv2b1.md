# Lane `RB-retention-semantics-fv2b1` — retention-semantics / `FV2-B1` adjudication

**Lane:** `RB-retention-semantics-fv2b1` · **Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision5`
**Write mode:** `REVIEW_ONLY` — this memo is the only file this lane wrote. **No specification, runtime,
script, test, schema, plan or authority document was modified.**
**Nested delegation:** none. **Prohibited operations:** none performed (no build, signing, live probe,
provider/cloud call, model download, dependency install, network activity, destructive git operation).

---

## 0. Preflight (recorded before substantive work)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/RB-retention-semantics-fv2b1
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/RB-retention-semantics-fv2b1
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/RB-retention-semantics-fv2b1
base_sha=aa33df9d04f89ee1739d51e268dd9e85a05c38ab
head_sha=aa33df9d04f89ee1739d51e268dd9e85a05c38ab
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/RB-retention-semantics-fv2b1.md
```

`head_sha == base_sha`, therefore **NOT BLOCKED**. Both values are the pre-commit observation; the
post-commit `HEAD` is the memo commit recorded in the handoff envelope.

### 0.1 Raw verification output (own worktree, read-only)

```
$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
dc5c2a33dec4766c20cdade384066cb6f838a4ba

$ shasum -a 256 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
d8460062c6e582057c41d4e4e52a28bdd5e33c677884fa6474f573a9f90a8c55  docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md

$ wc -l docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
    1328 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md

$ git rev-parse HEAD
aa33df9d04f89ee1739d51e268dd9e85a05c38ab

$ git rev-parse b3056550666bb683fb9715d691e2f05c75dc8d49:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
dc5c2a33dec4766c20cdade384066cb6f838a4ba

$ git merge-base --is-ancestor b3056550666bb683fb9715d691e2f05c75dc8d49 main ; echo $?
1        # NOT an ancestor of main — consistent with the controller-branch claim

$ git hash-object docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
8259d48aac1bac40878a5288fc70e95f353431ac
```

| Frozen identity | Claimed | Observed | Verdict |
|---|---|---|---|
| `SPEC_BLOB` | `dc5c2a33dec4766c20cdade384066cb6f838a4ba` | `dc5c2a33dec4766c20cdade384066cb6f838a4ba` | **VERIFIED** |
| `SPEC_SHA256` | `d8460062c6e582057c41d4e4e52a28bdd5e33c677884fa6474f573a9f90a8c55` | identical | **VERIFIED** |
| `SPEC_LINES` | `1328` | `1328` | **VERIFIED** |
| exists at `b3056550666bb683fb9715d691e2f05c75dc8d49`, not an ancestor of `main` | yes | blob identical at that commit; `merge-base --is-ancestor` → exit 1 | **VERIFIED** |
| Ruling blob | `8259d48aac1bac40878a5288fc70e95f353431ac` | identical | **VERIFIED** |
| C² rev-6 blob (spec §1) | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | identical | **VERIFIED** |
| Rev-9 plan blob (spec §1) | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | identical | **VERIFIED** |

All line citations below are line numbers of the frozen 1328-line revision-4 subject file unless a
different file is named explicitly.

### 0.2 Model policy — self-observation

Session default and lane declaration: `deepseek-flash` / reasoning `high`.
**Effective model/reasoning: `NOT_OBSERVED`.** The runtime exposed no model or reasoning metadata to this
process (`env` shows only `DSH_WEB_URL`, `DSH_SHELL`, `DSH_SESSION_ID`, `DSH_HOME`; no model, effort or
config surface). Per the lane contract this is recorded as `NOT_OBSERVED` and not guessed. The parent
must not accept this lane on an unverified-model basis; the lane's *work product* is independently
checkable against the citations below regardless.

### 0.3 Method and limits

Read-only inspection of the frozen spec text, the four authority documents, and one read-only structural
read of the preserved local Stage-B fixture. The fixture read was taken because §8.7 invites a later
auditor to re-check "recorded values" without `codesign`, and because the disposition of the two
unassigned CodeDirectory special slots (§3.7 finding `B1-b`) is determinative. It is labelled
`MEASURED_FIXTURE` and is kept strictly separate from the frozen-spec textual adjudication
(`MEASURED_FIXTURE` is this lane's measurement, not a spec claim). **Nothing in this memo is a
certification, and no `PASS` is claimed for Gate 0, Stage B, the spec, or any generation.**

---

## Part 1 — Trace and independent adjudication of the retention contradiction

### 1.0 The chain, in one line

`P12` mandates elided-with-digest members → `§8.2`/`§8.3` row 8 make `identity.json` (a member of `B` =
`S9`) the recorded home of the elided digests → `§12.4` mandates those two digests be recorded there →
`§8.7` declares their pre-images permanently unretained → `§9.5` requires **every** digest recorded in
`S8`/`S9`/`S11`/`S12`/`S10` to resolve by arm (a)/(b)/(c) → none of those arms is a pre-image-free digest
arm and the exemption list names neither elided digest → `P20` is unsatisfiable → `EVIDENCE_NOT_RETAINED`
fires at `N7` → `TABLE-TIER1-GATE` row 16 cannot verify → `P22` cannot pass → `N8` blocks Generation B.

### 1.1 Element-by-element textual trace (exact quotes)

**(1) `P12` — the mandate to record an elided member's digest.** Line 394:

> `| **P12** | **Seal projection integrity.** Every superblob member is retained byte-exact or elided-with-digest, and every elided member's recorded digest equals its slot or declared derived binding | `N4b`, `N5` | `MACHINE_REQUIRES_TIER1` | `SEAL_PROJECTION_ELISION_INVALID` |`

`P12` therefore makes "elided-with-digest" a lawful member state and requires the digest to be **recorded**.

**(2) `§8.2` — the seal manifest and its field set.** Lines 517–522:

> "**The seal manifest carries only pre-`B` values.** `identity.json` is a member of `B`'s own tree, so it **cannot** carry `B`'s tree SHA, and it **cannot** carry its own blob id. It records the CodeDirectory identity class, `codeLimit`, page size, **the slot digests, the elided-blob digests**, the bundle identifier, the generation's verifier-derived authority tuple, `B`'s **parent** commit SHA (`S7`), and the projection path list."

`identity.json` is a member of commit `B` = `S9` (spec §3.1 line 176: "`S9` | `SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL` — commit `B`"). So the elided-blob digests live **inside `S9`**.

**(3) `§8.3` row 8 — the manifest is retained byte-exact, and its field set is closed by §8.2.** Line 538:

> `| 8 | `identity.json` — a canonical, deterministic manifest whose field set **is** the enumeration of §8.2 (that enumeration is the authority; no field cardinality is asserted anywhere). No personal value | small | declared projection manifest; it is the **only** lawful home for post-build derived values *that are computable before `B` exists* |`

So `identity.json` is a retained byte-exact member of `B`'s tree (inherited by `S13`, §9.6), and its field
set is **exactly** §8.2's enumeration — nothing more. This matters twice: it puts the elided digests inside
`S9` (hence inside `P20`'s domain), and it means `signingTime`/the certificate chain have **no** lawful
field (see §1.3 below).

**(4) `§12.4` — the mandatory recording of the two elided digests.** Line 896:

> `| Requirements blob digest (special slot −2) and CMS blob digest | retained in the seal's `identity.json` as a **digest**, each under its own name (consumed by `P12`); post-build, never in `S4` |`

and line 900–901:

> `| designated-requirement expression | **NOT RETAINED** — only its CodeDirectory slot digest |`
> `| certificate-subject digest as a proxy for that expression | **NOT RETAINED** — the digest of the elided blob is recorded under its own name and never described as a subject digest; the CMS digest is also **not** signing-time stable and must not be used as a stable identity term |`

This is the mandatory, normative recording act. It is required, not optional: `P12`'s failure code
`SEAL_PROJECTION_ELISION_INVALID` and §14.2 row 11's expected result ("require the −2 slot and CMS digests
to equal the declared elision digests") make it a gate row.

**(5) `§8.7` — the two-class re-verifiability statement, and the permanent unretention.** Lines 652–668:

> `| `Requirements` blob | 220 | its `sha256` **is** CodeDirectory special slot −2 | The auditor can verify that the **recorded** digest equals the digest bound into the retained `CodeDirectory`. The elided bytes are gone: the auditor **cannot** recompute the digest from the object and **cannot** read the designated-requirement expression. |`
> `| `CMS-Signature` blob | 4,792 | an exact digest recorded in the seal; the CMS signs the `CodeDirectory`, not vice versa, so it is not self-anchorable | The auditor can compare the **recorded** digest only. Later semantic inspection of the CMS blob — including the certificate chain, the leaf common name, and any email address — is **unavailable by design**. |`

> "**A retained digest of an elided object is evidence of the digest recorded at seal time.** It is **not** evidence that a later auditor can reconstruct or semantically inspect the elided bytes. That sentence is normative and forbids the opposite claim; the retained projection divides into exactly two classes."

Line 664 (the measurement-only class row):

> `| `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` | the `Requirements` elided bytes and their −2 special-slot value; the `CMS-Signature` elided bytes and their digest; the CMS `signingTime` and the certificate chain | Recorded at seal time and re-checkable **as recorded values** only. Reconstructing the underlying bytes, or inspecting them semantically, is impossible from the retained projection. |`

"The elided bytes are gone" is decisive: the pre-images are permanently and intentionally absent.

**(6) `§9.4` — the four arms.** Lines 711–717:

> "`P19` resolves every declared reference to exactly one of four arms: **(a)** a path present in `S13`'s tree; **(b)** a tracked repository path that already existed at `S7`, with `git hash-object` compared to the tree's blob id rather than to a path string; **(c)** a commit-object identity resolved from the object database and reachable from a durable ref; **(d)** the authority design-record reference resolving by the full tuple of §7.2."

and the class mechanism (lines 706–709): arm (a) `git cat-file -e <commit>:<path>`, **then blob
comparison**; arm (b) `git hash-object` **on the artifact, compared to the recorded blob id**; arm (c)
`git cat-file -e <sha>^{commit}` plus reachability; arm (d) the §7.2 six-term tuple.

Every one of (a), (b), (c) is an **object-resolution** mechanism: it resolves *the thing a digest denotes*.
None of them resolves "a digest whose denoted bytes do not exist". Arm (d) is the design record only.

**(7) `§9.5` — the rule, its domain, and its exemption list.** Lines 719–727, in full:

> "Every digest recorded in **this generation's own artifacts** (`S8`, `S9`, `S11`, `S12`, `S10`) must resolve to a retained home by arm (a), (b) or (c) of §9.4. `COMMIT_OBJECT_REFERENCE` values are exempt from path resolution by construction — they resolve under arm (c). The ephemeral scratch directory, the build-products directory and the sealed destination are **never** an acceptable home for retained evidence: the destination holds the transient build output, and the durable home of the governed projection is commit `B`'s tree, inherited by `S13`. The design record of §2.2 resolves by arm (d) and is not covered by this rule."

Domain: `S8`, `S9`, `S11`, `S12`, `S10`. Exemptions actually named: `COMMIT_OBJECT_REFERENCE` values, and
the design record. The `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` class is **not** named.

**(8) `P20`.** Line 404:

> `| **P20** | **Retention closure.** Every digest recorded in this generation's own artifacts resolves by §9.5 | `N7` | `MACHINE_REQUIRES_TIER1` | `EVIDENCE_NOT_RETAINED` |`

**(9) `EVIDENCE_NOT_RETAINED`.** Line 1038:

> `| `EVIDENCE_NOT_RETAINED` | a cited digest resolves to no retained home of §9.5 | `N7` | a scratch-only home is constructible | fail closed |`

The `Reachable because` cell is normative (V-12, line 1208: "every §13.1 row has a non-empty `Reachable
because` cell"). It presupposes a **constructible failure**, which is only possible under the
pre-image reading of §9.5 — see the falsification attempt in §1.2.

**(10) `TABLE-TIER1-GATE` row 16.** Line 1122:

> `| 16 | Package retention and additivity (`P20`, `P21`) | per-hop diffs `S7`..`S9`, `S9`..`S13`, `S7`..`S13`; §9.5 resolution over the staged package | empty diffs, else `EVIDENCE_PACKAGE_NOT_ADDITIVE`; every digest resolves, else `EVIDENCE_NOT_RETAINED` | PARTIAL — git mechanics exist, no generator |`

Expected result: "every digest resolves". §14.2 line 1094 makes rows 1–18 the domain of `P22`.

**(11) `P22` and `N8`.** Lines 406, 1088:

> `| **P22** | **Tier-1 gate (aggregate).** Every **prerequisite** row of `TABLE-TIER1-GATE` — that is, every capability row 1–18 of that table — exists and verifies. …`

> "**`GENERATION B MUST NOT EXECUTE` until every row of `TABLE-TIER1-GATE` exists and verifies.**"

**(12) The supporting principle.** §2.1 line 88–89 states the purpose of the whole rule:

> "*(P-C)* Retention is what makes later re-measurement possible: the measured bytes need a durable, independently re-resolvable home."

### 1.2 Question 1 — is an honest generation FORCED to fail `P20`? **YES. `FV2_B1_REPRODUCED`.**

The chain is closed and no step is optional:

1. `§12.4` (line 896) **mandates** that the `Requirements` blob digest (special slot −2) and the
   `CMS-Signature` blob digest be retained in the seal's `identity.json`, each under its own name, as
   digests — "post-build, never in `S4`". There is no lawful alternative home: §8.3 row 8 makes
   `identity.json` "the **only** lawful home for post-build derived values *that are computable before `B`
   exists*", and both digests are computable before `B` exists.
2. `identity.json` is a member of commit `B`'s tree (`§8.2` lines 512–513, 517; §3.1 line 176), i.e. of
   `S9`. `S9` is the **first** member of `§9.5`'s declared domain.
3. `§8.7` (line 654) states in terms that are expressly normative that "The elided bytes are gone: the
   auditor **cannot** recompute the digest from the object". §12.5 line 964 lists the Requirements blob and
   the CMS blob as "**not retained**". §12.6 line 981–983 confirms: "the two personal-data-bearing
   signature components — the `Requirements` blob and the `CMS-Signature` blob — are elided with digests
   retained only as seal-time measurements".
4. Therefore the two digests denote objects with **no pre-image anywhere**, and no arm of `§9.4` can
   resolve them: arm (a) requires a path in `S13`'s tree; arm (b) requires a tracked path whose blob id
   equals the digest; arm (c) requires a **commit** identity; arm (d) is the design record. `§9.5`'s
   exemption sentence names `COMMIT_OBJECT_REFERENCE` values and the design record, and **not** the
   `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` values that `§8.7` had just declared.
5. `P20` therefore fails on an honest generation at `N7` with `EVIDENCE_NOT_RETAINED`; row 16's expected
   result is unreachable; `P22` cannot pass; `N8` blocks Generation B indefinitely.

**Necessity of the recording is what makes it unavoidable.** This is not a "a producer could choose not to
record it" situation: §14.2 row 11 (line 1117) makes the −2 slot digest and the CMS digest equality a
machine check for `P12`, and `§12.4` makes recording a privacy-rule obligation. Removing the recording
would break `P12` and row 11; keeping it breaks `P20` and row 16. The frozen text cannot satisfy both.

**Falsification attempts — all fail.**

- *Attempt A: "resolve" means the digest **string** is retained, not its pre-image.* Falsified. Under that
  reading `P20` is a tautology, because every token of §9.5's domain list (`S8`, `S9`, `S11`, `S12`,
  `S10`) is itself retained in `S13`'s tree by §9.6 (line 735: "**Package membership is declared, not
  implied:** `S8`, `S11`, `S12` and `S10` are committed into `S13`'s tree, so §9.5 arm (a) can retain
  them"). `EVIDENCE_NOT_RETAINED` would then be unreachable, contradicting its own normative
  `Reachable because` cell (line 1038, "a scratch-only home is constructible") and making row 16 verify
  vacuously. It would also make §2.1's principle (P-C) meaningless. This reading is inadmissible.
- *Attempt B: the −2 slot digest is retained inside the retained `CodeDirectory`, so the digest has a
  retained home.* Falsified for the same reason: what is retained inside the `CodeDirectory` is the
  **32-byte digest value**, not the 220-byte `Requirements` blob. `§8.7` line 654 states exactly this and
  draws the conclusion expressly: the auditor "**cannot** recompute the digest from the object". If
  "recorded digest present" sufficed, `§8.7`'s two-class table and `§8.7`'s normative
  "It is **not** evidence that a later auditor can reconstruct or semantically inspect the elided bytes"
  sentence would have nothing to distinguish.
- *Attempt C: the design-record exemption covers it.* Falsified: the exemption names "The design record of
  §2.2", and the elided digests are not the design record. See §1.5.
- *Attempt D: `EVIDENCE_NOT_RETAINED` is reachable via some other, non-elided digest, so the instrument is
  fine.* Irrelevant to `P20`'s satisfiability: `P20` is a **universally quantified** predicate over
  §9.5's domain. One unsatisfiable member fails the whole predicate, and it does so on *every* honest
  generation, so row 16 can *never* verify and `P22` can never pass.

### 1.3 Question 2 — the exact closed set of `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` digests, and the `signingTime`/certificate-chain distinction

**The exact closed set of digests actually recorded in a generation's own artifacts whose pre-image has
no retained home is exactly two:**

| # | Digests with no retained pre-image | Recorded in | Authority for the recording | Recorded as a digest value? |
|---|---|---|---|---|
| 1 | `Requirements` blob digest — CodeDirectory special slot −2 | `S9` (`identity.json`) | `§12.4` line 896; `§8.7` line 654 ("its `sha256` **is** CodeDirectory special slot −2"); `§8.2` line 519 ("the slot digests, the elided-blob digests") | **YES** |
| 2 | `CMS-Signature` blob digest | `S9` (`identity.json`) | `§12.4` line 896; `§8.7` line 655 ("an exact digest recorded in the seal") | **YES** |

Nothing else. Every other recorded digest resolves to a retained object (§1.4).

**The `signingTime` / certificate-chain distinction — these are NOT in `P20`'s domain.**
`§8.7`'s class row (line 664) names four items: the `Requirements` elided bytes and their −2 slot value;
the `CMS-Signature` elided bytes and their digest; **the CMS `signingTime`**; **the certificate chain**.
The first two are recorded digest values. The last two are **not recorded as digest values in any
generation artifact**, for four independent textual reasons:

1. **`§8.2`'s enumeration is the authority for `identity.json`'s field set** (`§8.3` row 8, line 538), and
   that enumeration (line 519) admits only: CodeDirectory identity class, `codeLimit`, page size, the slot
   digests, the elided-blob digests, the bundle identifier, the authority tuple, `B`'s parent commit SHA,
   and the projection path list. No `signingTime` field. No certificate-chain field.
2. **`§12.4`'s retention table** (lines 892–902) lists exactly **two** retained digests (Requirements and
   CMS) and marks `certificate-subject digest as a proxy for that expression` **`NOT RETAINED`**
   (line 901). A certificate-chain digest cannot be more retained than a certificate-subject digest.
3. **`§8.7` line 655** states that "Later semantic inspection of the CMS blob — including the certificate
   chain, the leaf common name, and any email address — is **unavailable by design**."
4. **`§12.5` line 964** lists "the CMS blob and its certificate chain" among what is **not retained**, as
   distinct from the two digests.

So the frozen `§8.7` class row is **over-inclusive relative to what the design records**. Two consequences
must be stated precisely, and they are different:

- `signingTime` and the certificate chain are **outside `P20`'s domain**, because `P20`'s domain is "every
  **digest** recorded in this generation's own artifacts" and neither is recorded as a digest value. They
  are therefore **not** part of `FV2-B1`'s unsatisfiable set, and citing them as additional claimants would
  be incorrect.
- The class row is nevertheless **defective as written**, because it asserts "Recorded at seal time and
  re-checkable **as recorded values** only" of two things for which the design declares no recording field
  and, for `signingTime`, no retention row at all. This is a *documentation* defect in the same
  subsection, and the correction must narrow the row to the two recorded digests (§3.2). `§12.5`'s
  sentence "**Their digests** are retained seal-time measurements (§8.7)" (line 966) has the same
  over-breadth: "their" ranges over raw discovery bytes (for which `§12.3` line 880 and `P25` forbid
  recording any digest or fingerprint anywhere) and over the certificate chain. It must be narrowed too.

**Answer to the question as posed:** `SIGNINGTIME_CERTCHAIN_IN_P20_DOMAIN = NO` — not because they are
exempt, but because they are **not recorded digest values**, so `P20` never ranges over them. The only two
members are the two elided-blob digests.

### 1.4 Question 3 — every `P20` domain member whose pre-image IS retained, and the arm

| Recorded digest | Recorded in | Retained pre-image | Arm |
|---|---|---|---|
| `S1` digest | `S11` (`TABLE-EDGES` row 11) | `S1` bytes pinned in `S7`'s tree; byte-identical in `S13`'s tree (`§9.6`) | **(a)** — path present in `S13`'s tree (also present at `S7`) |
| `S2` digest | `S11` (row 12), `S12` (row 19) | `S2` bytes pinned in `S7`'s tree; byte-identical in `S13` | **(a)** |
| `S3` digest | `S11` (row 13) | `S3` bytes pinned in `S7`'s tree; byte-identical in `S13` | **(a)** |
| `S4` digest | `S11` (row 14) | `S4` bytes pinned in `S7`'s tree; byte-identical in `S13` | **(a)** |
| exact `S8` bytes' digest | `S11` (row 16), `S12` (row 20), `S10` (row 25) | exact `S8_VERIFIER_EXTRACTION_BYTES` retained byte-exact in `S13`'s tree (`§8.4` line 586–587; `P8`) | **(a)** |
| `S11` digest | `S12` (row 21), `S10` (row 26) | `S11` committed into `S13`'s tree (`§9.6` line 735) | **(a)** |
| `S12` digest | `S10` (row 27) | `S12` committed into `S13`'s tree (`§9.6`) | **(a)** |
| `S9` **commit** SHA (`B`) | `S11` (row 17), `S10` (row 24) | commit object in the object database | **(c)** — `COMMIT_OBJECT_REFERENCE`, expressly exempt from path resolution |
| `S0` commit SHA | `S10` (row 22) | commit object | **(c)** |
| `S7` commit SHA | `S11` (row 15), `S10` (row 23) | commit object | **(c)** |
| `S7` commit SHA (also in `identity.json` as `B`'s parent) | `S9` (`identity.json`) | commit object | **(c)** |
| `S9` **member blob ids** (projection members) | `S10` (`P5b`, `§8.6`) | every `S9` path exists byte-identically in `S13`'s tree (`§9.6`) | **(a)** |
| `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` = `sha256(CodeDirectory)` | `S9` (`identity.json`) | `CodeDirectory` retained byte-exact (`§8.3` row 5, line 535: "it cannot be elided because it is the identity pre-image") | **(a)** |
| 16 code-slot digests | `S9` (`identity.json`, "the slot digests") | retained executable code region `[0, codeLimit)` (`§8.3` row 1) | **(a)** |
| special slot −1 digest | `S9` (`identity.json`) | `Contents/Info.plist` (`§8.3` row 2) | **(a)** |
| special slot −3 digest | `S9` (`identity.json`) | `Contents/_CodeSignature/CodeResources` (`§8.3` row 3) | **(a)** |
| special slot −5 digest | `S9` (`identity.json`) | 811-byte `Entitlements` blob (`§8.3` row 6) | **(a)** |
| special slot −7 digest | `S9` (`identity.json`) | 481-byte `DER-Entitlements` blob (`§8.3` row 7) | **(a)** |
| `applicable_spec_blob` | `S9` (`identity.json`, authority tuple) | tracked spec path; blob id equals the tree blob at `S7` | **(b)** |
| `applicable_plan_blob` | `S9` (`identity.json`, authority tuple) | tracked plan path | **(b)** |
| `design_record_blob` (resolved digest) | `S9` (`identity.json`); `S10`/`S11` via `P17` | tracked design-record path; blob id equals the tree blob at `S7` in the normal case | **(b)** for the digest today; the *reference* is arm **(d)** — see §1.5 |
| design record's committing `base_controller_commit` | `S9` (`identity.json`, authority tuple) | commit object | **(c)** |

**Two `P20` domain members are assigned to NO arm by the frozen text:**

- **`B`'s tree SHA** (`S10`, mandated by `P5b` line 387 and `§8.6` line 634: "`B`'s **tree** SHA and every
  member **blob id** are also recorded"). It is not a path (arms (a)/(b)), not a blob, and **not a
  commit** — arm (c)'s mechanism is expressly `git cat-file -e <sha>^{commit}` (line 708), and §9.4
  declares no tree object arm. Recorded in `S10`, which §9.5 names. `§8.6` even says the object ids are
  recorded "because a commit SHA is not a pure content digest" (line 633–634), which confirms these ids
  are treated as content digests and thus fall inside "every digest recorded". `P5b`'s failure code
  `SEAL_IDENTITY_HOME_INCOMPLETE` (line 1024) makes the recording mandatory. This is a **latent third
  instance of the same instrument** — filed below as `B1-c`. It does not by itself make an honest
  generation fail (the tree object exists, so a checker can resolve it), but `P20` is **not deterministically
  evaluable from its own text** for this value.
- **special slots −4 and −6** of the seven declared special slots (`§8.3` line 565: `nSpecialSlots = 7`).
  `§8.7` files −2; `§8.3` row 663 and `row 21` file −1/−3/−5/−7. Slots −4 and −6 appear **nowhere** in the
  frozen text, yet `§8.2` line 519 says `identity.json` records "the slot digests" without qualification.
  Filed below as `B1-b`.

### 1.5 Question 4 — the design-record exemption sentence, and its residual gap

The sentence (line 726–727):

> "The design record of §2.2 resolves by arm (d) and is not covered by this rule."

**Coherence check against `P20`'s literal domain.** `P20`'s domain is "every **digest** recorded in this
generation's own artifacts". `P17` (line 399) mandates that "`S10` and `S11` record the `decision_record_id`
of the design record of §2.2 **and the digest of its bytes as resolved at `N1`**", and `§10.4` line 808
repeats it. So the design record's resolved blob digest **is** a digest recorded in `S10` and `S11` — both
of which are in `§9.5`'s domain list. **The exemption's subject is the design record (the arm-(d)
reference); `P20`'s subject is the recorded digest.** The two are not the same object, and the sentence
does not cover the digest.

**Residual gap, stated exactly.** Today the gap does **not** fire an error, but for a reason the exemption
sentence does not supply: the design record is also a **tracked repository path that already existed at
`S7`** (`§14.3` line 1151 measures that the authority path "does exist at the revision-4 spec-writing
base"; it was introduced by revision 3's turn, so it is present in `S7`'s tree, which is `S0`'s tree plus
`{S1,S2,S3,S4}`). The recorded digest therefore resolves **incidentally by arm (b)** as a tracked path's
blob id. Consequences:

- If the design record's blob at `base_controller_commit` ever differs from the blob present in `S7`'s
  tree (a record revised between `S0` and the evaluation point, or an evaluation against a base where the
  path is not in `S7`'s tree), arm (b) fails and `EVIDENCE_NOT_RETAINED` fires on a value the spec
  expressly intends to be outside the rule. The exemption provides no cover.
- `§7.2` (line 467) resolves `design_record_blob` from `base_controller_commit`, not from `S7`'s tree, so
  the equality that saves it is **not stated anywhere**. `§9.5` even asserts the opposite framing by
  separating the two mechanisms: "`COMMIT_OBJECT_REFERENCE` values are exempt from path resolution by
  construction — they resolve under arm (c). The design record of §2.2 resolves by arm (d)". Under a
  literal reading, `arm (d)` resolves the **reference**, while a *recorded digest value* still needs
  arm (a)/(b)/(c).

**Verdict:** `DESIGN_RECORD_EXEMPTION_GAP` = **the exemption names the resolution of the design-record
*reference* (arm (d)), not the *digest of the design record's bytes* that `P17` requires in `S10`/`S11`;
the recorded digest is inside `P20`'s literal domain and is covered today only incidentally, by arm (b)
path resolution, which no sentence requires.** Recommended wording is given in §3.2 (final `§9.5`
exemption clause).

### 1.6 The second `FV2-B1` instance — `§10.4`'s cross-generation digest. **REPRODUCED, with a precision.**

`§10.4` (lines 806–816) in full:

> "The design record's `decision_record_id` and resolved blob digest are recorded in `S10` and `S11` (`P17`), and the record is consumed **once**, keyed by its `decision_record_id`: the **first** committed generation that records that id is the consuming generation, and every later generation records the `decision_record_id` **and the digest of the consuming generation's `S10`** rather than claiming a second consumption. `MEASURED` at this base: no generation has ever run, so **zero** ids are consumed and every future generation is the first. A later generation resolves the same `decision_record_id` and proceeds under `OD-1(a)` regardless: **consumption is a record-honesty condition, never a branch selector**, because there is no branch. The failure code is `AUTHORITY_CONSUMPTION_NOT_RECORDED`, and it fails closed on the **record**, not on B1."

**Adjudication.** A later generation's `S10` records "the digest of the consuming generation's `S10`". By
`P20`/`§9.5`, that digest is a digest recorded in **this** generation's own `S10` and must therefore
resolve:

- arm (a) — a path in **this** generation's `S13` tree: **no.** `§9.6` makes `S13` a pure-addition
  descendant of `S7` containing `S7`'s and `S9`'s paths plus this generation's `S8`/`S11`/`S12`/`S10`.
  A previous generation's package is not among them.
- arm (c) — a commit identity: **no.** The digest is of a *file*.
- arm (d) — the design record: **no.**
- arm (b) — a tracked path that already existed at **this** generation's `S7`, compared by blob id:
  **conditional at best.** It succeeds only if the consuming generation's `S13` package is already an
  ancestor of this generation's `S7`. `§9.5` never states that condition; `§10.4` never requires it; and
  `§10.4` expressly contemplates a later generation proceeding "regardless", including from a branch where
  the prior package is not yet merged. When the condition fails, `EVIDENCE_NOT_RETAINED` fires.

So the prior certification's claim is **reproduced in substance** and I sharpen it: the digest is
**external to this generation** and no arm of `§9.4` reaches it *by the mechanisms §9.4 declares*;
arm (b) reaches it only through an unstated, conditional, cross-generation ancestry coincidence. Either
way, `§9.5`'s exemption list ("`COMMIT_OBJECT_REFERENCE` values … the design record") does not cover it, so
the frozen text makes `P20` fail closed on a later generation whenever the prior package is not yet in its
history. That is a genuine second instance.

**Note the coupling.** `§10.4` is the *only* place in the frozen spec where a digest of another
generation's artifact is required. Removing the one-shot model (Part 2) deletes this instance entirely
rather than patching it.

### 1.7 Additional instances of the same instrument (this lane's additive findings)

These are **not** part of the prior certification's `FV2-B1` claim; they are the same defect shape found
independently and are reported so the correction is complete rather than local.

- **`B1-b` — the two-class partition is not exhaustive over the declared special-slot set.** `§8.3`
  line 565 declares `nSpecialSlots = 7`; `§8.7` files −2; `§8.3` line 663 and `TABLE-TIER1-GATE` row 21
  (line 1127) file −1/−3/−5/−7. **Slots −4 and −6 are assigned to no class anywhere in the frozen text**,
  while `§8.2` line 519 says `identity.json` records "the slot digests" without qualification. So the
  revision-4 statement that "the retained projection divides into exactly two classes" (line 659) is not
  exhaustive over its own declared slot count. `MEASURED_FIXTURE` (read-only, §1.8): slots −4 and −6 are
  **all-zero** in the preserved fixture — i.e. in the governed configuration they denote no object and are
  not object-bound digests. The frozen spec never says this, so a seal whose −4/−6 were non-zero (a
  different signing configuration) would produce recorded digests with no class and no arm. Correction: a
  non-zero slot outside the seven named members must fail `P12`, and an all-zero slot must be declared a
  "no object" value outside both classes and outside `P20`'s domain. The former wording permits the latter
  to be skipped entirely.
- **`B1-c` — `B`'s tree SHA has no arm.** See §1.4. Recorded in `S10` (`P5b`), treated by `§8.6` as a
  content digest, and unreachable by any declared arm (`§9.4` line 708 restricts arm (c) to
  `^{commit}`). Correction required in `§9.5` (see §3.2 and §3.6).
- **`B1-d` — `P17`'s recorded design-record values have no permitted-record home and no dependency edge.**
  `§3.1`'s `S11` row (line 178) and `P17` (line 399) place the design-record `decision_record_id` and
  digest in `S10` and `S11`, but **`§4.2`'s `N6a` constraint** (line 263) permits `S11` to record only
  "`S1`…`S4`, `S7`, `S8`, `S9`" — the design record is not among them. `TABLE-EDGES` (28 rows) contains no
  row for the design record at all, so `I-7` ("no future reference", line 438) is not structurally enforced
  for it. `§4.2`'s `N6c` row (line 265) likewise omits it. Under the simplified model this gap persists and
  must be repaired (see §3.6); note that *adding* an edge row is **not representable**, because `V-4`
  (line 1200) requires both rank cells of every `TABLE-EDGES` row to name members of the rank set of
  `§4.3`, and the design record is not a node.
- **`B1-e` — `§12.5`'s "Their digests" is over-broad.** Line 964–966: "Raw discovery bytes, the
  Requirements blob, the CMS blob and its certificate chain, and the human-readable signing identity are
  **not retained** … **Their digests** are retained seal-time measurements (§8.7)". For raw discovery
  bytes this is **false**: `§12.3` line 879–881 and `P25` forbid any raw-discovery digest or fingerprint
  in any tracked artifact. For the certificate chain, no digest is recorded (§1.3). Only two digests are
  retained.

### 1.8 Independent read-only corroboration from the preserved fixture

`MEASURED_FIXTURE` (this lane; read-only structural parse of
`.stage-b-build/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner` in the main checkout; **no
`codesign`, no build, no signing, no network**). Reported only where it bears on the retention
adjudication:

```
file size 279856 ; LC_CODE_SIGNATURE dataoff 259392 datasize 20464
superblob magic 0xfade0cc0 length 7248 count 5
  entries: type 0x00000000 off 52 | 0x00000002 off 944 | 0x00000005 off 1164
           | 0x00000007 off 1975 | 0x00010000 off 2456
CodeDirectory: magic 0xfade0c02 len 892 | ident 'org.centaurioun.video-intelligence-pipeline.gate0.stageb'
  nSpecialSlots=7 nCodeSlots=16 codeLimit=259392 hashSize=32 hashType=2 pageSize=14
  teamOff=145 teamId='VF4LJB772J'
  special slots: -1 eeca4de8… | -2 e2f4b638… | -3 6686de10… | -4 ALL_ZERO
                 -5 6938bd98… | -6 ALL_ZERO   | -7 c24c93f8…
slot bindings verified by sha256:
  -1 == sha256(Contents/Info.plist)                       MATCH
  -3 == sha256(Contents/_CodeSignature/CodeResources)      MATCH
  -5 == sha256(811-byte Entitlements blob)                 MATCH  (payload = blob[8:] = 803 bytes)
  -7 == sha256(481-byte DER-Entitlements blob)             MATCH
  -2 == sha256(220-byte Requirements blob)                 MATCH  (whole blob, NOT blob[8:])
  CMS-Signature blob: 4792 bytes, sha256 a1e1a5ec991d1125fd879d707340a402344f7ae4b7a80c7aaa8dfb129ac22419,
                      bound by NO special slot
  13216 bytes of zero padding follow the 7248-byte superblob; padding is all-zero
```

Corroborations and their significance:

- Slots −1/−3/−5/−7 are bound to **retained** projection members (`§8.3` rows 2, 3, 6, 7) → mode A. ✓
- Slot −2's pre-image is the 220-byte `Requirements` blob, whose bytes are **elided** → the digest is a
  measurement-only value with no pre-image. ✓ **This is the live `FV2-B1` instance**, and it is the
  digest `§12.4` line 896 mandates in `identity.json`.
- The `CMS-Signature` blob is bound by **no** special slot, matching `§8.7` line 655's "the CMS signs the
  `CodeDirectory`, not vice versa, so it is not self-anchorable". Its digest's only home is the seal
  manifest — confirming that deleting the recording is not an option and mode B is required. ✓
- Slots −4 and −6 are all-zero → `B1-b` is, on this fixture, a *textual* gap only; but the frozen spec
  does not say so, which is the defect.
- These readings also independently corroborate `§8.3`'s `MEASURED` superblob geometry (7,248-byte
  superblob, offsets 52/944/1164/1975/2456, 13,216 zero-padding bytes) and `§8.4`'s 811/803-byte
  blob/payload precision. No spec `MEASURED` claim was found to be false.

---

## Part 2 — Is the `§10.4` cross-generation chain REQUIRED by higher authority?

### 2.1 Verdict

```
HIGHER_AUTHORITY_REQUIRES_ONE_SHOT_CONSUMPTION = NO
```

No higher authority requires a one-shot or cross-generation consumption chain. Removing it **contradicts
nothing** in the four documents examined. The requirement traces exclusively to a **review memo's**
predicate `R3`, built for the `OD-1(b)` owner-ruling security branch that this specification removed.

### 2.2 Formal design ruling — `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` (blob `8259d48aac1bac40878a5288fc70e95f353431ac`, VERIFIED)

§2 "Authority and its limit":

- `:66–70` — "The owner has delegated **routine repository-local design decisions** … The decisions of §4 are within that delegation … **They do not spend a runtime authorization, and they do not promote a Gate.**"
- `:76–79` — "**No such artifact is created here, and none of the §4 decisions may be consumed as one.** The future Generation-B runtime policy decision remains a **separate pre-execution artifact** …"
- `:100` — ``| `decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}` | **`NOT_A_RUNTIME_DECISION`** |``
- `:102–104` — "**No runtime consumer.** No field of this record may be read at generation runtime, and no generation artifact may cite this record as an **execution authority**. The governed specification cites it by path, blob and introducing commit **for provenance only**."

§6 "Supersession and revocation semantics":

- `:208–212` — "**Supersession is explicit and forward-only.** A later durable record supersedes this one **only if** it (a) declares a `decision_record_id` of its own, (b) names `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` in its `supersedes` field, (c) declares an `authority` at least equal …, and (d) is itself repository-resolvable …. **Silence, later commit dates, or prose in a run ledger do not supersede this record.**"
- `:222–225` — "**Design authority does not become runtime authority by age.** Continued existence of this record, and continued citation of it by the governed specification, confer no runtime authorization on any generation."
- `:226–228` — "**Conflict rule.** If this record conflicts with the governing C² specification, the revision-9 plan, `CANONICAL_CONTRACTS.md`, or an explicit direct owner instruction, the higher authority controls …"

§7 "What a consumer may and may not conclude":

- `:234–237` — "**May conclude:** that the design decisions of §4 were taken, are durably recorded at a repository-resolvable path, and **may be cited by the governed specification as its design authority**; and that the governed specification's `OD-1(a)`-only scope is a recorded design decision, not an unstated assumption."
- `:239–242` — "**May not conclude:** that any owner act is cryptographically attested; that any runtime policy decision exists; that implementation, execution, probing, egress or promotion is authorized; …"

**Greps:** the ruling contains **zero** occurrences of `consumption` in the one-shot sense and zero
occurrences of `one-shot` or `consuming generation`; its only `consum*` hits are "may not be consumed as
[t]he future Generation-B runtime policy decision" (`:77`, `:100`) — the opposite of a consumption
mandate. Its lifecycle model is **explicit supersession** (`supersedes`/`superseded_by`/`revocation_ref`,
`:21–24`, `:208–215`), never a consumption counter.

**Reading.** The record is *provenance*, cited per generation, with no runtime authority and no
exhaustion. A keyed "first consuming generation" ledger is precisely the reading §2.5 and §2.2 foreclose:
it converts a provenance citation into an authority that is *spent*. The simplified model — each
generation independently records `decision_record_id`, the resolved digest, and its own acknowledgement —
is **more** conformant to §2.5 than the frozen `§10.4` is.

### 2.3 `docs/architecture/CANONICAL_CONTRACTS.md` §5 in full (lines 115–147)

```
## 5. Policy and egress decision

policy_decision_id + authority + decision_time + expires_at
source_revision_ids and source occurrence contexts
sensitivity/consent state + purpose
allowed artifact types + processing boundary/provider family/model
approval reference + retention/deletion rule
egress manifest digest + request/spend/byte limits
decision = ALLOW | DENY | EXPIRED | REVOKED

There are two intentionally distinct authorizations. A narrowly scoped discovery authorization may bind an
occurrence/locator and custody context before its bytes are readable; …

Dispatch validates a currently effective `ALLOW` decision before producing a non-discovery artifact or
egressing any governed byte. Any source revision, occurrence context, purpose, artifact type,
provider/model/family, or retention change requires a new decision. Unknown, expired, or revoked policy
denies dispatch … The UI is never the policy boundary. A later egress event records the decision, exact
artifact manifest digest, destination, result, and retention outcome.

Gate 0 has local-only policy decisions. …
```

Relevant §1 row, line 36: `| Policy decision | exact subjects/actions, authority, validity, retention, revocation links | **Effective permission is recomputed at use time.** |`

**Reading.** §5's only consumption discipline is for a **`policy_decision`** with
`decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}`, validated *at dispatch*, with the rule that "any … change
requires a new decision". The design record is **explicitly not a policy decision**: the spec's §10.1
(line 783) says "The durable **design** record of §2.2 is a design-authority record, not a policy decision,
and claims no `ALLOW`"; the ruling's §2.2/§2.4 say "No such artifact is created here, and none of the §4
decisions may be consumed as one". §5 recites no `decision_record_id`-keyed one-time-consumption rule and
no cross-generation chain. Its `consum*` occurrences are unrelated (`:113` "a later edit plan consumes a
refined range"). Removing a *design-record* consumption chain neither strengthens nor weakens §5.

### 2.4 Governing C² rev-6 — `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` (blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`, VERIFIED)

**Zero** occurrences of `decision_record_id`, `one-shot`, `consuming generation`, `design record`, or a
design-record ledger. Every `consum*` hit is the **predicate-dependency** sense, and three of them are
expressly framed as a *negative*:

- `:276` — "satisfaction of any single arm predicate; in particular it does **not** consume C12's …"
- `:307` — "C13 does not consume, imply, …"
- `:321` — "It does not read, consume, or require `c12_pass_eligible`, the C12 failure code, …"
- `:331` — "derivable without reference to the C12 outcome; were C13 to consume C12, the specific C12 …"
- `:1239` — "`status` is **DECLARED** and is consumed [by …]"
- `:1395` — "**verifier-derived C5/C6/C7 state** … consumed by C13"

C² rev-6 governs Stage-B certification semantics (C1–C16, Mode A, envelope, target safety, shared-contract
ruling); it creates no design-record artifact and no consumption lifecycle. `P17` remaining a
record-honesty predicate preserves exactly the strict separation C² demands between a declared value and a
verifier-derived one.

### 2.5 Frozen revision-9 plan — `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` (blob `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f`, VERIFIED)

- `decision_record_id` — **no matches at all.**
- `design record` / `design_record` — **no matches.**
- `supersed*` — **no matches.**
- `consum*` — only mechanical senses: `:1023`/`:1066` "`proc_listchildpids` consumes a byte-count buffer
  size"; `:1477` "Consumes retained primitives, configuration and authorization only"; `:2177`/`:2179`
  fixture consumers.
- `once` — only `:1506` "**No later predicate runs once an earlier band blocks**" (a banded walk) and
  `:1878`/`:1942` "package once" / "commit that entire package ONCE as the evidence-package identity" —
  i.e. **commit packaging**, a `P21`/`§9.6` additivity matter, not authority consumption.

The plan is byte-frozen and no part of the correction touches it.

### 2.6 Where the one-shot rule actually came from, and why its referent is gone

`grep -rn -i 'one-shot|consuming generation|decision_record_id' docs/ --include='*.md'` (excluding
`docs/agent-runs/`) returns the spec's three `§10.4`/`P17`/`§13.1` sites and **one** origin:

- `docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md:366`:
  > `| **R3** | **One-shot consumption.** A ruling commit already consumed by a committed generation may not be consumed again; reuse requires a new owner commit | N3 | MACHINE | stale-ruling replay (Lane D `C-2`) |`
- `:279` — "The hypothesis must be augmented with an explicit ruling-freshness/**one-shot-consumption discipline** and a completeness-check instrument."

`R3` sits in that memo's `§7.4` "Minimum fail-closed predicate set" **beside `R1`, `R2`, `R5`, `R6`**, and
its whole model is `§7.6` "**Owner-ruling binding model**": the owner-authored ruling artifact `S5`
("**the security branch**", `:327`) plus the `OD-1(b)` supersession delta `S6` (`:327`, `:432–438`).
`R3`'s stated defeat target is "stale-ruling replay" **for a branch selector**.

That entire apparatus is what revision 4's `§2.2` removed as executable structure (lines 117–130: "there
is **no** generation-scoped owner-ruling artifact, **no** owner delta artifact, **no** ruling resolver,
**no** branch selector, and **no** supersession machinery"; §16.1 line 1255: the selector "do not exist").
So the spec inherited `R3`'s *mechanism* while deleting the *referent* that justified it. `§10.4`'s own
words concede this: "**consumption is a record-honesty condition, never a branch selector**, because there
is no branch." With no branch, replay cannot occur, and a consumption counter protects nothing. The memo
is moreover an **architecture review**, not an authority document (`:14–18`: "It answers three
questions…"; `:1`), describing **Option B′**, in which — note — there is **no seal `identity.json`
manifest and no elided-digest recording at all** (memo `§7.2` node table, `:318–336`). The elision-recording
requirement (`P12`/`§12.4`/`§8.7`) was added later, in this spec line's privacy remediation; that addition
is what collided with the memo's retention predicate `R10` (`:373`, "Every digest in the package resolves
to a path present in `E`'s tree") as the spec hardened it into `§9.5`.

### 2.7 Does removing the chain contradict any of the four documents? **No.**

| Document | Contradiction? | Why |
|---|---|---|
| Design ruling `8259d48a…` | **No** | §2.5 "for provenance only" and §2.2 "may not be consumed as [a policy decision]" are *better* honoured by per-generation independent provenance records than by a spent-credit ledger. §6's supersession model is `supersedes`/`revocation_ref`-keyed and time-independent (`:122–125`), not consumption-counted. The simplified model must keep §10.1's separation sentence and must not imply that one generation's record supersedes or re-consumes another's. |
| `CANONICAL_CONTRACTS.md` §5 | **No** | §5 governs `policy_decision`; the design record is expressly not one (§10.1 line 783; ruling `:76–79`, `:100`). §5's "Effective permission is recomputed at use time" (`:36`) and "any change requires a new decision" (`:135–139`) remain untouched because they attach to policy decisions and egress, not to a design-authority citation. |
| C² rev-6 `f0d070f6…` | **No** | C² declares no design-record artifact and no consumption lifecycle; its `consum*` uses are predicate-dependency statements. `P17` staying a record-honesty predicate preserves C²'s declared/verifier-derived separation. |
| Rev-9 plan `f6b89017…` | **No** | The plan never names `decision_record_id`, design records, authority consumption or supersession. Its Task-20 "package once" (`:1878`, `:1942`) is *commit packaging*, governed by `P21`/`§9.6` and unaffected. |

Additionally, the spec itself already measured this in `§2.2` lines 136–141: "**No conflict with higher
authority.** `MEASURED`: neither `CANONICAL_CONTRACTS.md`, nor C² rev-6 …, nor the revision-9 plan …
requires this specification to support `OD-1(b)`." The one-shot discipline was `OD-1(b)` machinery.

---

## Part 3 — Minimal internally consistent correction (repair specification; NOT applied)

Nothing below is written into the specification. This is a repair specification for the parent.

### 3.1 Evaluation of the candidate two-class retention model

**Verdict: `TWO_CLASS_MODEL_CONSISTENT = YES`**, with exactly one named condition and one named
prerequisite.

The candidate model — `RETAINED_OBJECT` resolves the pre-image through the applicable §9.4 arm;
`RETAINED_SEAL_TIME_MEASUREMENT_ONLY` resolves the *measurement record* to the retained `S9`/`S13`
evidence surface while the pre-image is explicitly and lawfully unretained — is **the right shape** and is
already latent in the frozen text: `§8.7` line 659 declares that "the retained projection divides into
exactly two classes" and line 664 already names the second class
`RETAINED_SEAL_TIME_MEASUREMENT_ONLY`. The correction does not invent a model; it promotes `§8.7`'s
existing two-class statement into `P20`'s semantics and closes `§9.5`'s exemption hole.

| Counterpart | Consistent? | Basis / required condition |
|---|---|---|
| `§8.7` | **YES, conditionally** | Structure, class names and both class meanings are adopted verbatim. **Condition:** the `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` row must be narrowed to the **two actually-recorded digests**. As frozen, it names the CMS `signingTime` and the certificate chain, which are not recorded values (§1.3); a model that requires the measurement-only class to be a **closed list** cannot coexist with a class row naming unrecorded members. If the parent declines to narrow `§8.7`, the model is **NOT** consistent and the edit must not be made. |
| `§9.4` | **YES** | Mode A references arms (a)/(b)/(c) as defined; mode B resolves the **record** through arm (a) — `identity.json` is a member of `B`'s tree, inherited by `S13` — while the *denoted pre-image* is declared lawfully unretained. **No fifth reference class and no fifth arm is introduced**, so `P19`, the four-class closure, `TABLE-TIER1-GATE` row 15 and `V-17` are untouched. |
| `§9.6` | **YES** | Mode B's "the measurement record itself resolves to the retained `S9`/`S13` evidence surface" is exactly what `§9.6` already guarantees: "every path in `S7`'s tree and in `S9`'s tree exists in `S13`'s tree with an identical blob". Optional (recommended, not required) clarifying clause naming the seal manifest's members as mode B's resolution surface. |
| `P12` | **YES — and strengthened** | `P12` is unchanged and becomes mode B's **admissibility gate** (condition 2). Mode B is available only to a value that `P12` has already certified as a lawful elided-with-digest member. This is the anti-escape mechanism: the exception cannot be claimed by a digest that `P12` did not lawfully elide. |
| `P17` | **YES** | `P17` becomes a pure record-honesty predicate under the simplified model; its recorded design-record digest is classified mode A (arm (b), §1.4/§1.5) with an explicit exemption covering the recorded digest. See `B1-d` in §3.6 for the `N6a`/`TABLE-EDGES` companion repair. |
| `P19` | **YES, unchanged** | Every declared reference still resolves to exactly one of the four tagged classes. Mode B is a *predicate mode over a recorded digest*, not a reference class. |
| `P22` | **YES, unchanged** | Still the conjunction of `TABLE-TIER1-GATE` rows 1–18. No row added or removed; only row 16's *expected result* text changes. |
| `P23` | **YES, unchanged** | `P20` remains `MACHINE_REQUIRES_TIER1` and remains named by row 16, so the coverage obligation is discharged. `P23`'s self-exclusion and `P22`'s exclusion of the aggregate/closure rows are untouched, so the model stays **non-recursive**. |
| `§2.1` (P-B)/(P-C), `§7.4` | **YES** | Mode assignment is **verifier-derived** and total; no producer-authored field selects, labels or exempts a mode, honouring `§7.4` ("No security-relevant value is producer-authored") and `P-B`/`P-C`. |

**Anti-escape requirement — how it is met (do NOT implement this as a producer field).** The escape risk is
"a digest whose pre-image is genuinely missing labels itself measurement-only and passes". Three
independent guards close it, and all three must be present:

1. **Closed key membership.** Mode B is available only for keys in the constant
   `MEASUREMENT_ONLY_DIGEST_KEYS`, declared **once** in `§9.5` (§3.3's one-authoritative-home rule), with
   membership exactly the two elided-member digests. It is a **verifier constant, not an artifact field** —
   no artifact of this design may carry a `retention_mode`, `class` or `exempt` field; adding one would
   violate `I-12` (line 441), `V-12` (line 1208) and `V-18` (line 1214).
2. **`P12` elision binding.** Mode B additionally requires `P12` to hold for the corresponding superblob
   member (elided-with-digest; recorded digest equals slot/derived binding). A non-elided member's digest
   is never admissible.
3. **Proven absent pre-image.** The verifier must demonstrate that no path in `S13`'s tree and no tracked
   repository path hashes to the digest. **If a pre-image is present, mode A resolves it and mode B is
   refused**, making the two modes mutually exclusive by construction. Mode A is attempted first for every
   digest.

Together these make the assignment a **total function** of the recorded value, the sealed superblob
structure and the two closed constants — so no value can be unclassified and none can escape.

**Disposition of the two residual values.** `B`'s tree SHA (`B1-c`) and special slots −4/−6 (`B1-b`) are
*outside both modes* under the frozen text. The correction must say so explicitly rather than leaving them
unassigned: `§9.5` gains a git-object-identity clause and a special-slot-disposition clause (§3.2), and
`§8.7` gains the "denotes no object" rule (§3.2). These are **prerequisites**; without them the promoted
two-class model is total only over the values the frozen text happens to enumerate.

### 3.2 Exact final text — `P20`, `§9.5`, `TABLE-CODES` row, `TABLE-TIER1-GATE` row 16

**(a) `P20` — `§5.2` row (replaces line 404).** One line, keeping the table's five-column form; the closed
set is *not* restated here (single authoritative home = `§9.5`):

```
| **P20** | **Retention closure.** Every digest recorded in this generation's own artifacts (`S8`, `S9`, `S11`, `S12`, `S10`) is assigned by the verifier to exactly one retention mode declared by §9.5 and satisfies it: **A** `RETAINED_OBJECT` — the object the digest denotes resolves by arm (a), (b) or (c) of §9.4 under its own declared reference class; or **B** `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` — the digest's key is a member of the closed verifier constant `MEASUREMENT_ONLY_DIGEST_KEYS` of §9.5, `P12` holds for the corresponding lawfully elided member, and its pre-image is demonstrated absent from every tracked home. No producer-authored field, label or narrative selects or exempts a mode; mode A is attempted first and mode B is refused for any digest whose pre-image resolves under mode A | `N7` | `MACHINE_REQUIRES_TIER1` | `EVIDENCE_NOT_RETAINED` |
```

**(b) `§9.5` — the whole subsection (replaces lines 719–727):**

```markdown
### 9.5 Retention rule (`P20`)

**Two retention modes, exactly one assignment per recorded digest.** Every digest recorded in **this
generation's own artifacts** (`S8`, `S9`, `S11`, `S12`, `S10`) is assigned by the **verifier** to exactly
one of the two modes below, and `P20` holds only if the assigned mode is satisfied. No producer-authored
field, label, flag or narrative selects, proposes or exempts a mode: the assignment is a total function of
the recorded value, the sealed superblob structure, and the two closed constants of this subsection. A
digest that satisfies neither mode fails `EVIDENCE_NOT_RETAINED`.

**Mode A — `RETAINED_OBJECT` (attempted first for every digest).** The object the digest denotes resolves
to a retained home by arm (a), (b) or (c) of §9.4 under that object's own declared reference class:
**(a)** a path present in `S13`'s tree; **(b)** a tracked repository path that already existed at `S7`,
compared by `git hash-object` to the tree's blob id rather than to a path string; **(c)** a commit-object
identity resolved from the object database and reachable from a durable ref. `COMMIT_OBJECT_REFERENCE`
values are exempt from path resolution by construction — they resolve under arm (c). The ephemeral scratch
directory, the build-products directory and the sealed destination are **never** an acceptable home for
retained evidence: the destination holds the transient build output, and the durable home of the governed
projection is commit `B`'s tree, inherited by `S13`.

**Mode B — `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` (the closed exception).** A recorded digest is in mode B
only if **all three** conditions hold:

1. **Closed key membership.** Its key is a member of the closed, verifier-derived constant
   `MEASUREMENT_ONLY_DIGEST_KEYS`, whose **entire** declared membership is
   `requirements_blob_sha256` (the elided `Requirements` blob, bound as CodeDirectory special slot −2) and
   `cms_signature_blob_sha256` (the elided `CMS-Signature` blob). This constant is declared here as the
   sole authority for its own membership. It is a **verifier constant and is not a field of any artifact**;
   no artifact of this design may carry a `retention_mode`, class or exemption field, and any such field
   would violate `I-12`, `V-12` and `V-18`.
2. **Lawful elision.** `P12` holds for the corresponding superblob member: the member is
   elided-with-digest and the recorded digest equals its slot binding or declared derived binding (§8.7).
   A digest that is not the lawful elision digest of a superblob member is never admissible in mode B.
3. **Proven absent pre-image.** The verifier demonstrates that no path in `S13`'s tree, and no tracked
   repository path, hashes to the digest. If any such pre-image is present, the digest resolves under mode
   A and mode B is **refused**; the two modes are therefore mutually exclusive by construction, and an
   ordinary retained-object digest cannot escape pre-image resolution by being labelled
   measurement-only.

What mode B retains is the **measurement record**, not the object. The digest is recorded in the seal's
`identity.json`, a member of commit `B`'s tree inherited by `S13`, and that record resolves by arm (a); the
underlying pre-image is **explicitly and lawfully unretained** (§8.7, §12.5), and no later auditor can
reconstruct or semantically inspect it. Mode B is therefore a **measurement-record resolution**, and
wherever `P20`'s result is recorded it is recorded as such. It is **never** reported as retained-object
resolution, and the two are never conflated.

**Git object identities.** `S10` records commit `B`'s commit SHA, commit `B`'s tree SHA and every member
blob id (`P5b`, §8.6). These are identities of the object database, recorded under `P5b` and not declared
as §9.4 references, so `P19`'s class-tag rule does not apply to them and no fifth reference class exists.
Each resolves by its own object type: a commit identity as a `COMMIT_OBJECT_REFERENCE` under arm (c); a
member blob identity through the projection path that carries it, under arm (a) (§9.6); and commit `B`'s
**tree** identity by resolution of that tree object in the object database. A tree identity is never
resolved by pretending it is a path, a blob or a commit (`P19`).

**Special-slot disposition, stated completely.** `§8.3` declares `nSpecialSlots = 7`. Special slots −1, −3,
−5 and −7 are bound to retained projection members and are `RETAINED_OBJECT` under arm (a); special slot
−2 is the elided `Requirements` digest and is the first member of `MEASUREMENT_ONLY_DIGEST_KEYS`. Special
slots −4 and −6 **denote no object**: an all-zero special slot carries no object binding, is therefore not
a recorded digest, and is outside both modes and outside `P20`'s domain. A special slot that is neither
all-zero nor one of the seven declared members above fails `P12` and is not admissible in mode B.

**Exemptions.** The design record of §2.2 resolves by arm (d). Both the
`AUTHORITY_DESIGN_RECORD_REFERENCE` of §9.4 **and** the digest of the design record's bytes recorded by
`P17` in `S10` and `S11` are outside this rule's pre-image-resolution requirement.

**Why the exception is not a gap.** Because mode B's membership is closed and verifier-derived, is
conditioned on the `P12` elision binding, and is refused whenever a pre-image exists, every digest recorded
by this design other than the two enumerated elided-member digests must resolve under mode A. A missing,
altered, half-written, foreign or unrecorded digest satisfies neither mode and still fails closed.
```

**(c) `TABLE-CODES` — the `EVIDENCE_NOT_RETAINED` row (replaces line 1038):**

```
| `EVIDENCE_NOT_RETAINED` | a digest recorded in this generation's own artifacts is assigned to no retention mode of §9.5, or is assigned to `RETAINED_OBJECT` and resolves to no retained home under arm (a), (b) or (c) of §9.4, or is claimed in `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` outside the closed constant `MEASUREMENT_ONLY_DIGEST_KEYS`, without the `P12` elision binding, or while a retained pre-image exists | `N7` | a scratch-only home, a missing digest, and a foreign digest are each constructible, and each satisfies neither mode | fail closed |
```

**(d) `TABLE-TIER1-GATE` row 16 (replaces line 1122).** The expected result now **distinguishes
retained-object resolution from retained measurement-record resolution** and no longer says merely "every
digest resolves":

```
| 16 | Package retention and additivity (`P20`, `P21`) | per-hop diffs `S7`..`S9`, `S9`..`S13`, `S7`..`S13`; §9.5 mode assignment over the staged package: assign every digest recorded in `S8`/`S9`/`S11`/`S12`/`S10`, resolve mode A under arm (a)/(b)/(c), otherwise verify mode B's three conditions (closed key membership, `P12` elision binding, proven absent pre-image) | empty diffs, else `EVIDENCE_PACKAGE_NOT_ADDITIVE`; **every digest outside `MEASUREMENT_ONLY_DIGEST_KEYS` resolves as a retained object** under mode A, and **exactly the two enumerated elided-member digests resolve as retained measurement records** under mode B, with the two resolution kinds reported separately, else `EVIDENCE_NOT_RETAINED` | PARTIAL — git mechanics exist, no generator |
```

**(e) `TABLE-CODES` `AUTHORITY_CONSUMPTION_NOT_RECORDED` row (replaces line 1016)** — required by §3.3
below:

```
| `AUTHORITY_CONSUMPTION_NOT_RECORDED` | `S10`/`S11` do not record the design record's `decision_record_id`, the digest of its bytes as resolved at `N1`, or this generation's own provenance acknowledgement of its `N1` authority derivation | `N1` pre-check, `N6c` | a recording step may be omitted | fail closed on the record; B1 unaffected |
```

### 3.3 Exact final text — `P17` and `§10.4` under the simplified model

**(a) `P17` — `§5.2` row (replaces line 399):**

```
| **P17** | **Design-record record.** `S10` and `S11` record the `decision_record_id` of the design record of §2.2 and the digest of its bytes as resolved at `N1`. Every generation records this independently for itself; no generation's record is keyed to, exhausted by, or resolved through another generation's evidence, and the acknowledgement is that **this** generation derived its authority tuple from that record at `N1`. `P17` is a **record-honesty predicate and never a branch selector** | `N1` pre-check, `N6c` | `MACHINE_REQUIRES_TIER1` | `AUTHORITY_CONSUMPTION_NOT_RECORDED` |
```

**(b) `§10.4` — the whole subsection (replaces lines 806–816):**

```markdown
### 10.4 Delivery record for the design record

The design record's `decision_record_id` and its resolved blob digest are recorded in `S10` and `S11`
(`P17`). The record is recorded **per generation and independently**: every generation records (i) the
`decision_record_id`, (ii) the digest of the design record's bytes as resolved at `N1` via the
`AUTHORITY_DESIGN_RECORD_REFERENCE` tuple of §7.2, and (iii) its own provenance acknowledgement that its
authority tuple was derived from that record at `N1`. There is **no first consuming generation**, no keyed
exclusive consumption, no digest of any other generation's `S10`, and no requirement to resolve another
generation's `S10`. A generation neither consumes nor exhausts another generation's record, and the failure
of one generation's record is not a condition of another's. `MEASURED` at this base: no generation has ever
run.

The record is a **provenance** record and not an authority. **No consumer may read it as an execution
authority, and no field of it may be consumed as a runtime `ALLOW`** (design record §2.2 and §2.5); it is
not the future Generation-B runtime policy decision of §10.1. A generation proceeds under `OD-1(a)`
regardless of how many generations have recorded the same `decision_record_id`, because there is no branch
to select: **record-honesty, never a branch selector.** The failure code is
`AUTHORITY_CONSUMPTION_NOT_RECORDED`; it fails closed on the **record** — specifically on the omission or
divergence of (i), (ii) or (iii) above for **this** generation — and never on B1.

**What is deliberately absent, and why.** No generation records a digest of any other generation's `S10`,
`S11`, `S12` or `S13`, and no generation resolves another generation's evidence. Such a digest would also
be a value `P20` could not lawfully require: §9.4's arms resolve against this generation's `S13` tree
(arm a), paths that already existed at this generation's `S7` (arm b), the object database (arm c) and the
design record (arm d) alone. A prior generation's artifact would be reachable, if at all, only by the
arm-(b) coincidence that its package commit happens to be an ancestor of this generation's `S7` — a
condition this specification does not state and does not impose, and one that is false whenever the prior
package is not merged. Requiring it would make `P20` fail closed on an honest later generation; requiring
it is therefore removed rather than repaired.
```

**Optional cosmetic item — deliberately NOT recommended.** `AUTHORITY_CONSUMPTION_NOT_RECORDED` retains
the token `CONSUMPTION` while no longer naming a keyed consumption. Renaming it (e.g.
`AUTHORITY_RECORD_NOT_RECORDED`) is cosmetic and would mirror into `P17`, `TABLE-CODES`, `§3.1`'s `S11`
row, `§4.1`'s `N6` row, `§14.2` row 13 and `§13.1`'s "Added in this revision" paragraph, with no closure
benefit; `§13.1`'s "one semantic condition per row" is satisfied by the redefined condition. **Recommend
keeping the token.** (If the parent renames anyway, note that `§13.1` line 1059–1060 names
`AUTHORITY_CONSUMPTION_NOT_RECORDED` as one of the "seven codes … new" — a stale-echo site.)

### 3.4 Coherence verification of the correction

| Requirement (Part 3.4) | Verdict | Basis |
|---|---|---|
| `P12` remains meaningful | **YES — strengthened** | `P12` (line 394) is unedited and becomes mode B's condition 2. Elision is now lawful *and* classified, rather than lawful and unresolvable. `P12`'s code `SEAL_PROJECTION_ELISION_INVALID` stays named by exactly `P12` (`V-7`), and `TABLE-TIER1-GATE` row 11's expected result is unchanged. |
| `P19` remains coherent | **YES** | `§9.4`'s four classes and four arms are untouched; mode A cites "arm (a), (b) or (c)". Mode B is a predicate mode over a recorded digest, **not** a fifth reference class, so `V-17` (line 1213), row 15's "one reference of each of the four classes" fixture and the `AUTHORITY_DESIGN_RECORD_REFERENCE` arm (d) are unaffected. The new git-object-identity clause explicitly forbids resolving one class as another, per `§9.4`'s opening rule ("No class may be resolved by pretending it is another"). |
| `EVIDENCE_NOT_RETAINED` remains reachable for genuinely missing required evidence | **YES, and for the right reason** | Reachable when: a projected member digest does not resolve; a required digest (`S1`…`S4`, `S8`, `S11`, `S12`) is unrecorded; a foreign/half-written digest appears in `S10`; a non-zero special slot outside the seven members appears; commit `B`'s tree identity fails to resolve. The code's `Reachable because` cell is sharpened to "a scratch-only home, a missing digest, and a foreign digest are each constructible, and each satisfies neither mode", keeping `V-12`'s non-empty reachability obligation and `§13.1`'s "one semantic condition per row" satisfied. |
| `P22` / `P23` unchanged and non-recursive | **YES** | `P22` (line 406) is still the conjunction of rows 1–18; row 16's text changes but its existence, its predicate naming (`P20`, `P21`) and its membership of rows 1–18 do not. `P23` (line 407) still excludes itself, `P22` still excludes the aggregate/closure rows, §14.2's closing paragraph (lines 1129–1136) stays true. **No predicate, code, gate row, check, node, stage, rank, edge or non-edge is added or removed**, so §3.3's echoes (29 predicates, 29 codes, 21 gate rows, 21 checks, 28 edges, 3 non-edges, 12 nodes, 9 stages, 5 sub-stages, 10 rank groups, 8 tables) and `V-1`…`V-15` are all untouched. |
| B1 untouched | **YES** | `P7` (line 389), `P8` (line 390), §8.4's exact-`S8`-byte retention model, §8.5's `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY`, §10.2's normative constant `c6e5d058…`, §11's byte-discipline table and `P10`/§9.7's allowlists are unedited. Mode B *preserves* B1's evaluation: `S8`'s exact bytes remain mode A retained under arm (a), which is precisely what makes B1 re-measurable from the package alone. |
| architecture A′ untouched | **YES** | `§2.1`'s object description (lines 91–97), §8.3's byte-exact projection rows and totals, `DR-5`/`OD-9`'s privacy-reduced projection rule and §12.4's minimization rule are unedited. Mode B *retains exactly the digest and never the pre-image*, so `OD-C1`/`DR-7` minimization is honoured and the sentence "the exact signed bundle is retained" stays false and forbidden. |

### 3.5 Mirror surfaces

**MUST change as a strict logical consequence** (each is a place the current text would otherwise assert
something the corrected text contradicts):

| # | Surface | Required change |
|---|---|---|
| M1 | `§5.2` `P20` row (line 404) | Restate per §3.2(a). |
| M2 | `§9.5` (lines 719–727) | Replace per §3.2(b). Sole authoritative home of `MEASUREMENT_ONLY_DIGEST_KEYS`. |
| M3 | `§13.1` `TABLE-CODES` `EVIDENCE_NOT_RETAINED` row (line 1038) | Restate per §3.2(c). |
| M4 | `§14.2` `TABLE-TIER1-GATE` row 16 (line 1122) | Restate per §3.2(d); must name both resolution kinds. |
| M5 | `§8.7` two-class table, `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` row (line 664) | Narrow members to **exactly** the two recorded digests; remove the CMS `signingTime` and the certificate chain from the row, adding that they are not recorded values and are outside `P20`'s domain. Cross-reference the mode names. |
| M6 | `§8.7` two-class table, `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` row (line 663) | Add that these are the values `§9.5` assigns to `RETAINED_OBJECT` (navigational only; membership unchanged). |
| M7 | `§8.7` prose (lines 657–659) | Add the special-slot disposition (including "an all-zero special slot denotes no object") and the git-object-identity note, or reference `§9.5` for both. `MEASURED_FIXTURE` from §1.8 may be cited. |
| M8 | `§14.2` `TABLE-TIER1-GATE` row 21 (line 1127) | Its machine check enumerates "the special slots −1/−3/−5/−7"; align with the declared disposition (and state that −2 is deliberately excluded, and −4/−6 denote no object). |
| M9 | `§12.5` (lines 964–966) | Narrow "**Their digests** are retained seal-time measurements" to the two enumerated digests; state that the certificate chain and `signingTime` are not recorded values and that no raw-discovery digest is retained anywhere (`§12.3`, `P25`). |
| M10 | `§12.4` (line 896) | Add a reference to `§9.5`'s `MEASUREMENT_ONLY_DIGEST_KEYS` so the recording obligation and the classification have one name. |
| M11 | `P17` row (line 399) | Replace per §3.3(a). |
| M12 | `§10.4` (lines 806–816) | Replace per §3.3(b). Removing the cross-generation digest deletes the second `FV2-B1` instance. |
| M13 | `§13.1` `AUTHORITY_CONSUMPTION_NOT_RECORDED` row (line 1016) | Replace per §3.2(e) (drop "the one-shot consumption record"). |
| M14 | `§3.1` `S11` node row (line 178) | "the design-record consumption record" → "the design-record record (`P17`)". |
| M15 | `§4.1` `N6` row (line 248) | `AUTHORITY_CONSUMPTION_NOT_RECORDED` remains listed; no textual change required beyond consistency with M13. Verify only. |
| M16 | `§14.2` row 13 (line 1119) | "omit the design-record consumption record" → "omit the design-record record or this generation's own `N1` provenance acknowledgement". |
| M17 | `§4.2` `N6a` row (line 263) and `N6c` row (line 265) | Admit the design-record reference of `P17` to each permitted-record set (see `B1-d`, §3.6). Without this, `§3.1`/`P17` require `S11` to record a value `N6a` forbids. |
| M18 | `§3.3` "Added in this revision" paragraph (lines 1058–1063) | Verify the seven-code list still names `AUTHORITY_CONSUMPTION_NOT_RECORDED` (yes) and that no count moved (yes). Verify only. |
| M19 | `§1.1` revision table | A future revision must add its own row naming what it replaces/why (`§17` line 1319). Revision-identity obligation of the next revision, not a logical consequence of these edits. |
| M20 | `§15` `V-12` (line 1208) | Verify only: its domain is the schema tables of `§7.2`, `§7.3`, `§7.4`, `§9.7` and `§12.4`; `MEASUREMENT_ONLY_DIGEST_KEYS` lives in `§9.5` as a constant consumed by `P20`, so no new `V-12` obligation arises. Confirm `I-12` reads the constant as consumed. |

**Deliberately recommended NOT to touch** (changing any of these is outside the minimal repair and would
risk regression or count drift):

| Surface | Why not |
|---|---|
| `P7`, `P8`, `§8.4`, `§8.5`, `§10.2`, §10.3, `§11` | B1, exact-`S8` retention and the byte/semantic discipline are independently certified and are *relied on* by mode A. Untouched by construction. |
| `P13`, `§12.4`'s normative privacy paragraph (lines 904–915), `§12.6` (lines 970–1002) | The privacy guarantee is not the defect. Mode B keeps the pre-image unretained, so minimization, the structural team-identifier disclosure and the `MB-13` scope statement remain correct verbatim. **Do not weaken `§8.7`'s "The elided bytes are gone" or the normative "A retained digest of an elided object … is **not** evidence that a later auditor can reconstruct or semantically inspect the elided bytes".** |
| `§8.3` rows 1–7 and the byte totals | `MEASURED` projection content; independently corroborated in §1.8. |
| `P21`, `§9.6`'s additivity rule | Unaffected. An *optional* clarifying clause naming the seal manifest's members as mode B's resolution surface is permissible but not required. |
| `TABLE-EDGES` (28 rows), `TABLE-NONEDGES`, `§4.3` ranks, §3.3's echoes | `B1-d`'s repair must **not** add an edge: `V-4` requires both rank cells to name `§4.3` members and the design record is not a node. Adding a row would also falsify the declared edge echo. |
| `P19`, `§9.4`'s four classes/arms, row 15, `V-17` | No fifth class; mode B is not a reference class. |
| `§2.2`, the design ruling, `OD-1(a)`-only scope, `DR-1`…`DR-9`, `§12.2`'s `S1`, `§12.3`'s raw-discovery prohibition, `P25` | Design authority and unrelated guarantees. `§10.4`'s rewrite must keep `§10.1`'s separation sentence verbatim. |
| `§14.3`'s `MEASURED` gap statements, `§14.4` | Measurements of today's base; unaffected. |
| `§16.2` closure domains, `§15`'s `V-1`…`V-21`, `§17`'s table directory | No count or table changes. |
| The code token `AUTHORITY_CONSUMPTION_NOT_RECORDED` | Keep (see §3.3's optional-item note). |
| `docs/architecture/CANONICAL_CONTRACTS.md`, C² rev-6, the rev-9 plan, the design ruling, architecture reviews, `COORDINATOR_STATE.md` | Byte-unchanged and out of this line's write scope (ruling §5 item 10). |

### 3.6 Prerequisite determinations the parent must make before applying M1–M20

1. **`B1-b` (slots −4/−6).** The proposed `§9.5` text asserts that an all-zero special slot denotes no
   object. `MEASURED_FIXTURE` (§1.8) confirms all-zero for −4 and −6 on the preserved fixture, but the
   assertion is a **rule**, not a measurement, and it must hold for any governed seal. Confirm that the
   governed signing configuration always leaves −4/−6 all-zero; if not, assign them explicitly to a mode
   in `§9.5` and to a class in `§8.7`.
2. **`B1-c` (`B`'s tree SHA).** Confirm the recommended exemption form: `P5b`'s three recorded identities
   are **object identities of the object database, recorded under `P5b` and not declared as `§9.4`
   references**, each resolved by object type. The alternative — broadening arm (c) from "a commit
   identity" to "a git object identity" — would falsify `§9.4`'s `COMMIT_OBJECT_REFERENCE` row and row
   15's four-class fixture and is **not** recommended.
3. **`B1-d` (`N6a`/`N6c` vs `P17`).** Confirm the recommended repair: admittance wording in M17 rather
   than a new `TABLE-EDGES` row (which `V-4` cannot represent). Confirm no third surface needs it.
4. **`B1-e` (`§12.5`).** Confirm the narrowed sentence in M9.

---

## 4. Disposition summary

| Item | Result |
|---|---|
| `FV2-B1` (first instance, `P20`/`§9.5` × `P12`/`§8.2`/`§8.3`/`§12.4`/`§8.7`) | **`FV2_B1_REPRODUCED`** |
| `FV2-B1` (second instance, `§10.4` cross-generation `S10` digest) | **`FV2_B1_REPRODUCED`** (with the precision in §1.6) |
| Honest generation forced to fail `P20` | **YES** |
| `TWO_CLASS_MODEL_CONSISTENT` | **YES** (conditional on narrowing `§8.7`'s measurement-only row; see §3.1) |
| `HIGHER_AUTHORITY_REQUIRES_ONE_SHOT_CONSUMPTION` | **NO** |
| Additional same-shape findings | `B1-b` (special slots −4/−6 unassigned), `B1-c` (`B`'s tree SHA has no arm), `B1-d` (`P17` values outside `N6a`'s permitted record set and without a `TABLE-EDGES` row), `B1-e` (`§12.5` "Their digests" over-broad) |
| Specification modified | **NO** |
| Other repository files modified | **NONE** |

---

## 5. Handoff envelope

```
LANE_ID = RB-retention-semantics-fv2b1
STATUS = COMPLETE_REVIEW_ONLY
BRANCH = agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/RB-retention-semantics-fv2b1
BASE_SHA = aa33df9d04f89ee1739d51e268dd9e85a05c38ab
HEAD_SHA = <memo commit — see MEMO_COMMIT; pre-commit observed head == BASE_SHA>
MEMO_PATH = docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/RB-retention-semantics-fv2b1.md
MEMO_COMMIT = <filled by the commit step and reported in the parent message>

SPEC_BLOB_VERIFIED = YES (dc5c2a33dec4766c20cdade384066cb6f838a4ba)
SPEC_SHA256_VERIFIED = YES (d8460062c6e582057c41d4e4e52a28bdd5e33c677884fa6474f573a9f90a8c55)
SPEC_LINES_VERIFIED = YES (1328)
FV2_B1_VERDICT = FV2_B1_REPRODUCED
HONEST_GENERATION_FORCED_TO_FAIL_P20 = YES
MEASUREMENT_ONLY_CLOSED_SET = exactly two members: (1) the `Requirements` blob digest (CodeDirectory special
  slot -2) recorded in S9's `identity.json`; (2) the `CMS-Signature` blob digest recorded in S9's
  `identity.json`. Every other recorded digest has a retained pre-image.
SIGNINGTIME_CERTCHAIN_IN_P20_DOMAIN = NO — neither is recorded as a digest value in any generation
  artifact: §8.2's closed field enumeration (authoritative per §8.3 row 8) admits no such field, §12.4
  retains exactly two digests and marks a certificate-subject digest NOT RETAINED, and §8.7 line 655 /
  §12.5 line 964 declare the certificate chain unretained; §12.5's "Their digests" is over-broad.
DESIGN_RECORD_EXEMPTION_GAP = the §9.5 sentence "The design record of §2.2 resolves by arm (d) and is not
  covered by this rule" exempts the arm-(d) REFERENCE, while P20's literal domain is "every digest recorded
  in this generation's own artifacts" and P17 mandates recording the design record's resolved blob digest
  in S10 and S11. The recorded digest is therefore inside P20's domain while the exemption names a
  different subject; it is covered today only INCIDENTALLY, by arm (b) path resolution (the record is a
  tracked path present in S7's tree), which no sentence requires and which fails if the record's blob at
  base_controller_commit differs from the blob in S7's tree. Residual gap = the digest itself is unnamed
  by the exemption; §3.2(b) supplies the corrected clause.
HIGHER_AUTHORITY_REQUIRES_ONE_SHOT_CONSUMPTION = NO
HIGHER_AUTHORITY_EVIDENCE = docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md:102-104
  (§2.5 "No runtime consumer ... for provenance only"), :66-70, :76-79, :100, :122-125, :208-212, :216-221,
  :222-225, :234-237, :240-242; docs/architecture/CANONICAL_CONTRACTS.md:115-147 (§5 governs
  policy_decision only; :36 "Effective permission is recomputed at use time"; :135-139), :113;
  docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md
  (blob f0d070f6..., zero design-record/one-shot matches; :276, :307, :321, :331 predicate-dependency
  sense only); docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md
  (blob f6b89017..., zero `decision_record_id`/design-record/`supersed*` matches; :1023, :1066, :1477,
  :1506, :1878, :1942 unrelated senses). Sole origin of the rule:
  docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md:366 (predicate R3, defeat
  target "stale-ruling replay") and :279; R3 belongs to §7.4/§7.6's OD-1(b) owner-ruling branch selector,
  removed as executable structure by spec §2.2/§16.1.
TWO_CLASS_MODEL_CONSISTENT = YES (conditional on narrowing §8.7's RETAINED_SEAL_TIME_MEASUREMENT_ONLY row to
  the two actually-recorded digests, and on the B1-b/B1-c prerequisite clauses of §3.2(b)/§3.6)
MIRRORS_REQUIRED = M1 P20 row (§5.2:404); M2 §9.5 (719-727); M3 TABLE-CODES EVIDENCE_NOT_RETAINED (1038);
  M4 TABLE-TIER1-GATE row 16 (1122); M5 §8.7 measurement-only class row (664); M6 §8.7
  independently-re-verifiable class row (663); M7 §8.7 prose (657-659); M8 TABLE-TIER1-GATE row 21 (1127);
  M9 §12.5 (964-966); M10 §12.4 (896); M11 P17 row (399); M12 §10.4 (806-816); M13 TABLE-CODES
  AUTHORITY_CONSUMPTION_NOT_RECORDED (1016); M14 §3.1 S11 row (178); M15 §4.1 N6 row (248, verify);
  M16 §14.2 row 13 (1119); M17 §4.2 N6a (263) and N6c (265); M18 §3.3 added-codes paragraph (1058-1063,
  verify); M19 §1.1 revision table (next-revision obligation); M20 §15 V-12 (1208, verify)
MIRRORS_DO_NOT_TOUCH = P7/P8/§8.4/§8.5/§10.2/§10.3/§11 (B1 + byte discipline); P13 and §12.4's normative
  privacy paragraph/§12.6; §8.3 rows 1-7 and byte totals; P21 and §9.6 additivity; TABLE-EDGES (28 rows),
  TABLE-NONEDGES, §4.3 ranks, §3.3 echoes; P19/§9.4 four classes and arms/row 15/V-17; §2.2, the design
  ruling, OD-1(a)-only scope, DR-1..DR-9; §12.2 S1; §12.3 and P25; §10.1's separation sentence; §14.3/§14.4;
  §16.2 closure domains; §15 V-1..V-21; §17 table directory; the code token AUTHORITY_CONSUMPTION_NOT_RECORDED;
  CANONICAL_CONTRACTS.md, C² rev-6, the rev-9 plan, the design ruling, architecture reviews,
  COORDINATOR_STATE.md (byte-unchanged, out of scope)
SPEC_MODIFIED = NO
BLOCKERS = NONE
ADDITIONAL_FINDINGS = B1-b (CodeDirectory special slots -4/-6 assigned to no class by the frozen text while
  §8.2 records "the slot digests" and nSpecialSlots=7; MEASURED_FIXTURE all-zero on the preserved fixture);
  B1-c (commit B's tree SHA recorded in S10 under P5b and treated as a content digest by §8.6, but no §9.4
  arm resolves a tree object because arm (c) is `^{commit}`-only); B1-d (§3.1 S11 row and P17 require the
  design-record values in S10/S11, but §4.2 N6a's permitted-record set omits the design record and
  TABLE-EDGES has no row for it, so I-7 is not structurally enforced for it; adding an edge is NOT
  representable under V-4); B1-e (§12.5:966 "Their digests" is false for raw discovery bytes and the
  certificate chain)
```
