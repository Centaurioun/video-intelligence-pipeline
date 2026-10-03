# Gate-0 — Build-Output Identity Architecture Review

**Run:** `run-20260920-gate0-build-output-identity-architecture-review`
**Author:** Gate-0 coordinator (DeepSeek Harness, `deepseek-flash` / reasoning `high`), sole canonical
integrator.
**Base SHA (frozen wave base):** `59b8bfaeeab9aa74763543755c38ca4384102687`
(`origin/controller/gate0/portfolio-v1`, verified at the start boundary and unchanged at the end).
**Canonical `main`:** `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` — unmodified, verified at both
boundaries.
**Lane memos:** `docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/`
(`LANE-A`…`LANE-F`).
**Ledger:** `docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/ledger.md`

**Status:** `GATE0_BUILD_OUTPUT_IDENTITY_ARCHITECTURE_READY_FOR_SPEC_REVISION`

This is **design research only**. It is not a certification, not a plan, not an implementation
authorization, and not a runtime result. The 774-line Evidence-DAG specification was **not** edited; no
runtime code, test, script, or schema was changed; `canonical main` was not touched. No build, sign,
live probe, network call, provider call, model download, dependency install, or protected-media touch
was performed.

---

## 0. Why this turn exists

The independent final review
(`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md`) returned
`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_REVIEW_FAILED` and confirmed **eighteen** parent-adjudicated
material blocker groups `P-MB-1`…`P-MB-18`. Exactly one is an `ARCHITECTURAL_DEFECT`:

> **`P-MB-14` / `U-12`.** The evidence graph has no identity-bearing home for the actual signed
> application bundle produced by build/sign stage `N4`. Therefore `P9` cannot prove that
> `S8 SIGNED_ENTITLEMENT_EXTRACTION` and `S9 SIGNED_APP_IDENTITY` were measured from **the same
> artifact** `N4` actually produced. `S9`'s clause is self-referential; `P9` derives its measurement
> subject from the **producer-authored** `S3` output root while its own last sentence forbids
> producer-authored paths; §7.2 re-reads only the *anchored inputs* after the build; §9.7 nevertheless
> asserts `S8`/`S9` are trustworthy; and §14.2 defers the bundle's durable home to residual `R10` /
> owner decision `OD-9`.

The graph is effectively

```
FROZEN INPUTS  →  BUILD / SIGN  →  [MISSING IDENTITY BOUNDARY]  →  POST-BUILD MEASUREMENTS
```

This turn settles `P-MB-14` first, before any of the seventeen `LOCAL_SPEC_DEFECT` groups is patched.
No local defect was fixed.

### 0.1 The principle the architecture must satisfy

The review distinguishes three concepts that must not be collapsed:

| | Concept | Test |
|---|---|---|
| **A** | **PATH** | a producer-authored path is **not** identity |
| **B** | **OBJECT IDENTITY** | a verifier-computed digest is identity **only for the bytes actually measured** |
| **C** | **RETAINED EVIDENCE** | a later auditor can re-measure **only if the bytes remain durably retained somewhere** |

`P-MB-14` is precisely a **substitution of A for B and C**. Confirmed independently this turn: the
repository's entire bundle-digest surface is producer-authored and path-selected, and no retained object
exists.

---

## 1. Start-of-turn verification

| Item | Command | Observed | Expected | Verdict |
|---|---|---|---|---|
| branch | `git rev-parse --abbrev-ref HEAD` | `controller/gate0/portfolio-v1` | same | MATCH |
| local `HEAD` | `git rev-parse HEAD` | `59b8bfaeeab9aa74763543755c38ca4384102687` | same | MATCH |
| `origin/controller/gate0/portfolio-v1` | `git rev-parse` | `59b8bfaeeab9aa74763543755c38ca4384102687` | same | MATCH |
| `origin/main` and local `main` | `git rev-parse` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | same | MATCH |
| ahead/behind vs controller remote | `git rev-list --left-right --count` | `0 0` | equal | MATCH |
| `git fetch --prune origin` | — | exit 0 (no output) | — | OK |

**Pre-existing untracked state, preserved unmodified** (recorded, never added, never deleted):
`.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/`.

Documents read before any decision: `AGENTS.md`; `docs/INDEX.md`;
`docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`; `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`; the
774-line Evidence-DAG specification; the final-review closeout and `FR3`; the architecture-reset review;
the historical recovery design (including `R10`, `OD-9`, `RD-1`); the C² specification rev-6 (§28–§29);
the frozen revision-9 plan (existence and blob only); and the build/sign/verifier source.
**Repository evidence wins over any prior claim, including prior coordinator claims.**

---

## 2. Root cause

### 2.1 What the implementation actually does (MEASURED, `LANE-A` + parent re-verification)

`scripts/stage-b-build-app.sh` (23 lines) is the producer. It derives
`BUILD_ROOT=${STAGE_B_BUILD_ROOT:-$ROOT/.stage-b-build}` (`:4`) and
`APP="$BUILD_ROOT/StageBSandboxRunner.app"` (`:9`); assembles the bundle at `:16`–`:18`; runs
`codesign --force --sign … --entitlements … "$APP"` at `:19` — **the last mutating statement** — then
three read-only `codesign` reads at `:20`–`:22`; and `echo "$APP"` at `:23`. **Nothing captures that
output.** All five environment overrides (`STAGE_B_BUILD_ROOT`, `STAGE_B_SIGN_IDENTITY`,
`STAGE_B_DISCOVERY`, `STAGE_B_ENTITLEMENTS`, `STAGE_B_OUTPUT_ROOT`) are producer-chosen, so the producer
picks the entire path.

`scripts/stage-b-signed-controller.py` takes `--app` as a **required, caller-supplied** path (`:544`),
computes `sha256_path(app)` at `:575` and again at `:615`, and fails with `SIGNED_APP_MUTATED` only if
those two differ (`:616`–`:617`). Its `sha256_path` (`:89`–`:104`) hashes member bytes plus each member's
relative path, sorted, over `p.is_file()` only — it **ignores** modes, xattrs, mtimes, owner, ACLs, and
symlink-ness.

The verifier (`scripts/verify-stage-b-sandbox.py:529`–`541`) accepts a **receipt path** plus flags and
has **no app/bundle/path/digest argument**; the file contains no `hashlib`/`sha256` reference. Its only
use of the app digest is a non-emptiness check (`:134`–`135`); the v3 predicate is truthiness
(`src/gate0/feasibility/macos_stage_b_v3_predicates.py:590`). The controller passes exactly two receipt
paths (`:618`). `verify_v3_receipt` returns a hard
`{"status": "NEEDS_WORK", "failure_code": "V3_CERTIFICATION_WALK_NOT_YET_WIRED"}` (`:452`–`:455`).
`target-safety-validate.py`'s `C07` check takes a **caller-supplied inventory path**, digests whatever
bytes are there, and applies a four-key denylist (`:122`–`:150`) — it never opens the bundle.

**The single most consequential measured fact:** `repeatability.app_digest` in the receipt is a bare
64-hex string with **no path and no retained home**, and the verifier only checks that it is non-empty.
Nothing in the repository relates any digest to bytes that still exist.

### 2.2 The eleven swap windows

`LANE-A` enumerated **eleven** windows between "the build signs" and "measurement reads". Exactly **one**
has a detector, and it is partial:

| Window | From → To | Detector today |
|---|---|---|
| `W1` | `build-app.sh:18` (`cp $PRODUCT`) → `:19` (`codesign`) | **none** |
| `W2` | `build-app.sh:19` returns → controller `:575` hashes | **none** — no binding from `:23` stdout to `--app` |
| `W3` | controller `:567` → `:574` | none |
| `W4` | `:575 before` → `:576 inspect_signature` | none |
| `W5` | `:576` → `:608` attempt 1 | none |
| `W6` | `:480` digest → `:511` launch | none |
| `W7` | attempt 1 receipt → attempt 2 digest | `app_digest` values exist but are **never compared** |
| `W8` | `:511` launch → `:615 after` | `SIGNED_APP_MUTATED` — **partial only** (producer-authored, persistent change only) |
| `W9` | `:615 after` → `:618` verifier invoked | none — the verifier never opens the bundle, yet prints `"verifier": "PASS"` |
| `W10` | `:618` returns → package staged | none — no retained home |
| `W11` | indefinite future | none — `.stage-b-build/` is untracked **and not gitignored** |

The controller therefore re-reads **one mutable tree six-plus times** with no binding between reads: a
live TOCTOU in the normal code path (`LANE-D`).

### 2.3 The root cause, stated exactly

The specification chose "build and sign **from scratch copies only**; writes **scratch only (never a
tracked path)**" (§4.1 `N4`) to close `RC-B` (mutation-after-freeze). That fix over-corrected: it removed
the build output from the evidence model **entirely**. The graph's only identity mechanism is a
content-addressed Git object, and it was applied to the **inputs** (`S7`) and never to the **output**.

`P9` then attempted to recover identity from a **path** — "the bundle at the path derived from `S3`'s
recorded output root and the `N4` build" — while its own final sentence forbids "a producer-authored
boolean, path, or inventory". The predicate forbids the channel it uses. Consequently `S9`'s clause
("equals the verifier's own read of that same bundle") compares two verifier-derived values to each
other and binds nothing.

**Root cause.** *The graph has no content-addressed, retained object for the build output, and it
compensates with a producer-authored path. Because a path is not identity, the verifier's measurement is
bound to whatever object happens to occupy that path at measurement time, and no predicate can
distinguish "the object `N4` produced" from "an object swapped in afterwards". The spec's own `N4` rule —
"scratch only (never a tracked path)" — is what makes the object unrepresentable.*

**Required predicate.** Identity must be (i) fixed at the build boundary by a party other than the
subject's beneficiary, over a destination the producer cannot select, and (ii) recomputable later from
retained bytes. Only a content-addressed object created as `N4`'s terminal act satisfies both.

### 2.4 Is a new node required? — the answer is **no**, and here is the proof

This was tested rather than assumed (`LANE-E` §7, E5).

- **A new *object* is forced.** A producer-authored digest artifact is barred by principle A and by the
  spec's own no-manifest design (§7.1:314); a worktree identity file is re-writable before `N5`, so the
  expectation can be swapped together with the artifact; and a verifier-created `N5` snapshot is created
  **after** the swap window, so it binds nothing. Only a Git object created at the build boundary gives
  *identity of bytes at a time*.
- **A new *node* is not forced, because the object can be absorbed by the existing node `S9`.** Un-folded,
  `I-1` (§4.3's ordinal totality), `I-10`, and `V-7` each force the seal to appear as a declared,
  ordinaled, consumed node (15 nodes). Folded — i.e. `S9` **is** the seal — the change costs **0 nodes**.
- **The ordinal squeeze has a zero-cost solution.** `I-1` requires
  `ord(S7) < ord(seal) < ord(S8)`, and `ord(S7)=4`, `ord(S8)=5` are adjacent. But the ordinal table is
  **already unsatisfiable** (`P-MB-1`: `S2→S1` and `S2→S3` at ordinal 2; `P-MB-2`: `S6→S5` at ordinal 1).
  Any `I-1`-consistent repair must separate those pairs, and the minimal separation **also vacates one
  rank** by merging `S0` with `S5` (both depend on nothing in this graph; `I-5`'s "strictly prior to `S0`"
  is Git ancestry, not a digest edge). The seal then consumes exactly the vacated rank: **net ranked
  ordinals change = 0.**

**Therefore: one new content-addressed object; zero new nodes.**

### 2.5 Three measured facts that constrain the design (and that a naive fix gets wrong)

1. **Byte-reproducibility of a signed bundle is unsatisfiable by construction** (`LANE-B`, parent
   re-verified). The CMS `SignedData` carries a `signingTime` **authenticated attribute**
   (OID `1.2.840.113549.1.9.5`, `UTCTime 260915172354Z`), and there is **no** RFC-3161 or Apple secure
   timestamp. `codesign` has no `SOURCE_DATE_EPOCH` equivalent. Re-signing identical code at a different
   instant therefore changes the executable's bytes, hence any whole-bundle digest. **`S9` as "sorted
   per-file digests" changes on every re-sign and is the wrong identity.**
   The **CodeDirectory has no time field**, so `CDHash = sha256(CodeDirectory)` is **re-sign-invariant**.
   MEASURED: `CDHash = 7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc` (parent
   independently recomputed; it is also present in the producer's `codesign-entitlements.txt`).
2. **The code signature does not seal the bundle's resource files.** MEASURED: `CodeResources` has
   `files` and `files2` **both empty**, and `rules2["^Info\\.plist$"]["omit"] = true`. `Info.plist` is
   bound via CodeDirectory **special slot −1**, not via `CodeResources`. **"The signature protects the
   bundle" is false and must never be used as the identity mechanism.**
3. **The two PII-bearing signature components are exactly identifiable, and both lie outside the hashed
   code region.** MEASURED superblob layout (`LC_CODE_SIGNATURE` at file offset 259,392, length 20,464,
   ending exactly at EOF; superblob length 7,248, 5 indexed blobs):

   | Index | Type | Blob | Length | PII |
   |---|---|---|---|---|
   | 0 | `0x00000` | CodeDirectory | 892 | clean |
   | 1 | `0x00002` | Requirements (designated requirement) | 220 | **contains the leaf CN** |
   | 2 | `0x00005` | Entitlements | 811 | clean |
   | 3 | `0x00007` | DER-Entitlements | 481 | clean |
   | 4 | `0x10000` | CMS-Signature | 4,792 | **contains the certificate chain** |

   The CodeDirectory uses SHA-256, `hashSize=32`, `nCodeSlots=16`, `nSpecialSlots=7`,
   `codeLimit=259392`, `pageSize=2^14=16384`, and its code slots cover `[0, 259392)` — i.e. everything
   except the signature superblob. Parent-verified slot identities:
   `−1 = sha256(Info.plist)`, `−2 = sha256(Requirements blob)`, `−3 = sha256(CodeResources)`,
   `−5 = sha256(Entitlements blob)`, `−7 = sha256(DER-Entitlements blob)`; `−4`/`−6` are unused; and
   **code slot 0 == `sha256(executable[0:16384])`**.

### 2.6 A pre-existing derivation defect, corrected this turn

The final review's `P-MB-10`-adjacent residual `LD-6` claimed the tracked `C07` `PASS` records a digest
that no present artifact produces. **`LANE-D` showed, and the parent independently verified by
exhaustive window search, that `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` is
exactly `sha256` of the `<?xml`…`</plist>` slice of the `codesign` extraction plus its trailing newline**
(768 bytes, found at offset 1093 of `.stage-b-build/codesign-entitlements.txt`).

So `P8`'s B1 baseline **is reproducible at the frozen base**, and `LD-6` is a **derivation-protocol**
defect, not a missing artifact: the tracked record names the standalone `.entitlements` **file** as its
`source` (803 bytes, `sha256 3a2c93d0…`) while recording the **extraction** digest. The two are
semantically equal (`plistlib.loads` identical) but byte-unequal — **two competing representations of one
policy, already spliced in the wild and undetectable.** This is the `MB-4` class: a byte-exact predicate
that fires on a benign `codesign` re-serialization. `S8` must therefore be defined **operationally**,
and the architecture below does so.

---

## 3. Candidate architectures compared

Six independent HIGH-reasoning REVIEW_ONLY lanes ran from the one frozen base SHA
`59b8bfaeeab9aa74763543755c38ca4384102687`, each in an isolated worktree/branch, each writing exactly one
memo. The parent independently reproduced every material claim used below.

### 3.1 The candidate set

| Option | Substance | Verdict |
|---|---|---|
| **A** — retained signed-bundle snapshot (tracked) | commit the exact signed `.app` into generation-scoped tracked evidence; all measurements read only from it | **NOT VIABLE as stated.** `LANE-C` measured that the bundle's own executable embeds the signing leaf CN and a personal email address inside the CMS, so no form of the **signed** bundle can satisfy spec §10.4's non-discretionary floor ("No human-readable certificate common name, email address, or personal name may appear in any tracked artifact, in any generation, for any reason"). Size is **not** the blocker: +0.97 % of tracked bytes per generation; rule 9 is satisfied. |
| **B** — local content-addressed store (untracked) | seal the bundle into a machine-local CAS; the package records CAS identity + provenance | **NOT VIABLE before Gate 2.** It violates `P11`'s and §7.4's "exactly two" retention arms; a fresh clone, a different machine, or `git clean` destroys it; a single copy on the creating machine is **less** recoverable than the scratch it replaces. The repository already proves this failure mode via the `LD-6` cross-artifact splice. |
| **C** — identity manifest only | retain no bytes; a deterministic manifest of paths/digests/modes becomes the identity home | **Not sufficient alone.** It proves "the bytes measured later match the manifest" and **cannot** prove "those bytes are what `N4` produced" — the `N4`→manifest swap window is open. It is a partial mitigation, and it fails principle C for a later auditor. |
| **D variants** — atomic seal / clone / sealed build destination / fd handoff / deterministic tar | capture-time mechanisms | Viable **mechanisms** whose durable home is unresolved. Committing that home re-imports A's §10.4 failure. `D3` (build directly into a verifier-constructed, generation-scoped, `O_EXCL` destination) is the **only** change that makes any attack *impossible by construction* rather than merely detected (`LANE-D`). |
| **A′ (this review's recommendation)** — **privacy-reduced, content-addressed, CDHash-anchored sealed build-output snapshot** | `D3`'s verifier-constructed destination + a verifier-owned seal sub-stage that commits a **privacy-reduced structured projection** of the produced bundle as a content-addressed commit, absorbed by the existing node `S9` | **RECOMMENDED.** The projection is PII-free, so all three principles hold simultaneously: A (a verifier constant destination and a commit SHA, not a producer path), B (verifier-computed identity over exactly the measured bytes), C (a durable, content-addressed, independently re-resolvable retained object). |

### 3.2 Why the gap in the current set closes

`LANE-C`'s conclusion — *"no option in the current set both retains the bundle bytes durably AND satisfies
§10.4"* — is correct **for the options as stated**, and `LANE-B`'s conclusion — *"principle (C) versus
§10.4 is a tension that must be resolved"* — is the same finding from the other side. Both are resolved
by the observation that the retained object need not be the signed bundle:

> **The retained object must be the minimum byte set that makes every governed measurement
> independently re-derivable, and that set excludes exactly the two PII-bearing signature components
> — while the `CodeDirectory` anchors their absence by digest.**

This is not a redaction of retained evidence; it is a **canonical projection whose elisions are
themselves anchored**, and it is mechanically checkable at both seal time and audit time.

---

## 4. The recommended architecture

### 4.1 The object

`N4a` (build/sign) writes the signed bundle **directly into a destination the verifier constructs**:
generation-scoped, owned by the verifier role, created `O_EXCL` (fail if it already exists), never
supplied by `--app` and never derived from a producer-authored `S3` value. The build root remains a
scratch root; the destination is the governed output location, and the build must not be pointed at any
tracked evidence path.

`N4b` (**SEAL**, verifier) then, as `N4a`'s terminal act and before any measurement or launch:

1. computes `sha256(CodeDirectory)` = **CDHash** and re-reads every governed field from the produced
   bundle — the 16 code slots, the 7 special slots, `codeLimit`, `page_size`, the certificate-subject
   digest, the designated-requirement **digest**, the bundle identifier, and the team identifier;
2. builds the **privacy-reduced structured projection** (below);
3. commits it as **commit `B`** with `parent(B) = S7`, adding exactly the projection paths and nothing
   else; and
4. **re-reads every projection member from the commit object** and compares it to the sealed bytes,
   exactly as §7.1 re-reads the anchored inputs from `S7`.

`S9` **is** this seal. `S9`'s identity is `B`'s commit SHA (object identity of the produced artifact),
and the seal's `identity.json` carries the **re-sign-invariant** identity term — the CDHash class.

### 4.2 The privacy-reduced structured projection (the exact retained byte set)

MEASURED sizes from the retained artifact; retained total **264,342 bytes** (zlib level 6 ≈ **68 KB**,
≈ 0.92 % of the 7,565,418 tracked bytes):

| Retained (byte-exact) | Bytes | Why |
|---|---|---|
| executable code region `[0, 259392)` | 259,392 | the signed code; makes the 16 code-slot hashes independently re-verifiable |
| `Contents/Info.plist` | 514 | bound by special slot −1 |
| `Contents/_CodeSignature/CodeResources` | 2,200 | bound by special slot −3 |
| superblob index (types/offsets/lengths/magics) | 52 | makes the projection reconstructible and the elision auditable |
| `CodeDirectory` | 892 | **`CDHash = sha256(CodeDirectory)`; re-sign-invariant** |
| `Entitlements` blob | 811 | the **sealed** entitlements subject (special slot −5); `S8` is derived from it |
| `DER-Entitlements` blob | 481 | bound by special slot −7 |
| `identity.json` (manifest) | small | CDHash class, slot digests, derived signing-identity values |

| **Elided → digest only** | Bytes | Anchor |
|---|---|---|
| `Requirements` blob | 220 | **`sha256` is CodeDirectory special slot −2** → the elision is provably of the *sealed* blob |
| `CMS-Signature` blob | 4,792 | digest recorded; not self-anchorable (the CMS signs the CodeDirectory, not vice versa); bound by `P18`'s derived-value comparison |

**Why this is lawful and not a weakening.** For every retained member the auditor recomputes SHA-256 and
compares it to a value that **Apple's `codesign` computed at signing time** and that is now retained — so
the chain `retained bytes → CodeDirectory slot → CDHash` is pure arithmetic, needs no `codesign`
re-execution, and never touches the certificate. The two elisions are covered: the `Requirements` digest
*is* a CodeDirectory slot, and the CMS digest is a declared derived value compared by `P18`. The
projection therefore retains **no** human-readable CN, email address, or personal name.

**Measured justification that the build-path substring is not a new exposure.** The code region contains
the absolute build path. `/Users/yusuf` already appears in **198 tracked files** (MEASURED). The net-new
exposure that naive Option A would create — the certificate's personal email — is precisely what the
projection removes.

### 4.3 Who freezes it, and the honest claim limit

The freeze is performed by the **verifier role**: the seal is the act that fixes the verifier's own
measurement subject, and its destination is verifier-constructed. `S9`'s owner cell therefore reads
**verifier**, not producer.

This is a **role** separation and must be stated as such. Per the specification's own §9.5 and the
parent's re-reading: `commit.gpgsign=true` while recent commits are unsigned,
`gpg.ssh.allowedSignersFile` is unconfigured, and commit identity does not separate the actors.
`LANE-D` adds the sharpest form of the limit: the controller itself invokes the verifier wrapper
(`:619`), so `I-7` is role separation, not principal separation. The supported claim is exactly

```
EXTERNAL_TO_GENERATION  +  INDEPENDENTLY_RE_RESOLVABLE
```

and **`TAMPER_PROOF_OWNER_SIGNATURE` is never claimed.**

---

## 5. What the recommended architecture answers

| # | Requirement | Answer |
|---|---|---|
| 1 | **What exact object `N4` produces** | The signed macOS app bundle `StageBSandboxRunner.app`: 3 regular files, 4 directories, **0 symlinks, 0 xattrs, 0 ACLs** (MEASURED). Members: `Contents/MacOS/StageBSandboxRunner` (279,856 B, Mach-O 64-bit arm64, mode 755, `sha256 fa016551…`), `Contents/Info.plist` (514 B, `sha256 eeca4de8…`), `Contents/_CodeSignature/CodeResources` (2,200 B, `sha256 6686de10…`). |
| 2 | **When its identity becomes frozen** | At sub-stage **`N4b`**, as `N4a`'s terminal act — after `codesign` returns and **before** any measurement, launch, repeat, or verifier invocation. The freeze *is* the creation of commit `B`. |
| 3 | **Who freezes it** | The **verifier role**, into a verifier-constructed `O_EXCL` generation-scoped destination. Claim limited to `EXTERNAL_TO_GENERATION + INDEPENDENTLY_RE_RESOLVABLE`. |
| 4 | **Where its durable bytes live** | In **`B`'s tree**, inherited by `S13`'s tree with `parent(S13) = S9`, resolvable by §7.4 branch (a). No machine-local, untracked, scratch, or CAS home; survives a fresh clone, a different machine, and `git clean`. |
| 5 | **How the verifier references it** | By **`B`'s commit SHA**, read from the object database (`git cat-file -p S9:<path>`), and by nothing else. **No path and no CLI argument selects the measurement subject** (`--app`-style selection is removed). |
| 6 | **How `S8` is derived** | From the retained sealed `Entitlements` blob in `B`'s tree. `S8`'s byte stream is defined **operationally**: `codesign -d --entitlements :-` **stdout only**, i.e. the leading whitespace-stripped `<?xml`…`</plist>` slice plus its single trailing newline — the derivation the parent verified reproduces `P8`'s constant `c6e5d058…` exactly (768 bytes). The blob payload is byte-identical to the standalone rendered entitlements file (`sha256 3a2c93d0…`), so the two representations are reconciled by definition rather than left ambiguous. |
| 7 | **How `S9` is derived** | `S9` **is** the seal. Object identity = `B`'s commit SHA. Re-sign-invariant identity = the **CDHash class** recorded in the seal: `CDHash = sha256(CodeDirectory) = 7620baf7…aef358b8bc`, `codeLimit = 259392`, `page_size = 16384`, the 16 code-slot digests, the 7 special-slot digests, the two elided-blob digests, and the §10.4 derived signing-identity values. Per-file digest sets are **derived** at `N5` from `B`'s tree and are not a separate artifact. |
| 8 | **How a swap is detected or made impossible** | `LANE-D`'s minimum sufficient core `{EP-1, EP-2, EP-3, EP-4}`, all four load-bearing for a *different* one of A/B/C. **Impossible by construction** (via the verifier-constructed `O_EXCL` generation-scoped destination, no `--app`): wrong-bundle, stale-bundle, and path-alias attacks. **Detected** (and only detectable): swap-after-build, cross-artifact splice, TOCTOU, and re-sign — by the `P9` byte-equality re-read of `B`'s tree, the CDHash recomputation, and the member-tuple digest. Honest limit: a colluding producer who controls the verifier code defeats every predicate. |
| 9 | **How a later auditor re-measures** | From `B`'s tree alone: recompute `sha256` of each retained member; recompute `sha256(CodeDirectory)` and compare to the recorded CDHash; verify the 16 code slots against the retained code region; verify special slots −1/−2/−3/−5/−7; re-derive `S8` from the retained `Entitlements` blob and evaluate `P8` against the constant; confirm the two elided-blob digests. No `codesign` re-execution and no certificate required. |
| 10 | **What happens on restart** | `B` is a repository object reachable from a durable ref (`parent(S13)` and the package ancestry) and resolvable from a fresh clone on any machine. If `B` is absent or a re-read member disagrees → `BUILD_OUTPUT_SEAL_NOT_FROZEN`, fail closed. Nothing depends on the sealed destination or any other machine-local state. |
| 11 | **What privacy data is retained** | **None new.** No certificate, no common name, no email address, no personal name in any retained artifact; the two PII-bearing blobs are replaced by digests, one of which the `CodeDirectory` anchors. The build-path substring is already present in 198 tracked files and is therefore not a net-new exposure. |
| 12 | **How the object fits the evidence package** | `S9` is a content-addressed **ancestor** of `S13`; `parent(S9) = S7`, `parent(S13) = S9`. Every projection path resolves by §7.4 branch (a) in `S13`'s tree. `I-3` holds along the chain `S7 → S9 → S13` (`git diff --diff-filter=MDRT --name-only S7 S13` empty for both hops). `S10` names `S7`'s and `S9`'s SHAs **forward only** (ord 8 > 4, 3). No path inside `B`'s tree records `B`'s own SHA. |

---

## 6. Graph change, ordinals, and the new topological order

### 6.1 The change

**Redefine `S9` in place.** No node is added; `S9`'s semantic changes from
`SIGNED_APP_IDENTITY` (a per-file digest list of an unbound bundle) to
**`SIGNED_BUILD_OUTPUT_SEAL`**, created at a new sub-stage `N4b`, owner **verifier**, identity = commit
`B`'s SHA plus the CDHash class.

| Quantity | Spec §3.4 | After the change | Δ |
|---|---|---|---|
| Nodes | 14 | **14** | 0 |
| Nodes always present | 13 | **13** | 0 |
| Stages | 9 | **9** | 0 |
| Sub-stages | 3 | **5** (`N4a`, `N4b` added) | +2 |
| Predicates | 19 | **19** (`P9` rewritten in place) | 0 |
| Distinct failure codes | 31 | **32** (`BUILD_OUTPUT_SEAL_NOT_FROZEN`) | +1 |
| Ranked ordinals | 10 | **10** (seal consumes the rank vacated by the mandatory `B1`/`B2` repair) | 0 |
| Indexed invariants | 11 | **11** (`I-1` table and `I-3` topology amended in place) | 0 |
| Verification checks | 23 | **24** (`V-24` seal↔measurement binding) | +1 |

`+1` failure code is a **genuine net addition** and is justified under §15: folding it into
`PREBUILD_ANCHOR_NOT_FROZEN` would put two concepts under one code — the `N-12` class the specification
claims to have closed by its "one identity concept, one code" discipline. **No predicate and no invariant
is added.**

Two **shared amendments** are required and are pre-existing obligations, not costs of this change:
`P11` gains a **commit-object arm (c)** and §7.4 gains **branch (c)** for commit-object identities
(re-read from the object database, reachable from a durable ref). This is final-review `P-MB-5` /
`FR1 B5` made load-bearing: without it `S10`'s naming of `S7`'s SHA — and now `S9`'s — is
`EVIDENCE_REFERENCE_UNRESOLVED`. One amendment retires **two** homeless identities.

### 6.2 New topological order

Ordinals: `{S0,S5}=0`; `{S1,S3,S4,S6}=1`; `{S2}=2`; `{S7}=3`; `{S9}=4`; `{S8}=5`; `{S11}=6`;
`{S12}=7`; `{S10}=8`; `{S13}=9` — **10 ranked-ordinal groups**.

```
N8  (gate: eligibility, no writes)                                          ord —
N0  S0                                                                      ord 0
N1  S5 (owner-authored, referenced)  ·  S4                                  ord 0, 1
N2  S1  ·  S3  ·  S6 (OD-1(b) path only)                                    ord 1
      S2   (rendered from S1 only; consumes the output-root value in S3)    ord 2
N3  S7  = commit(S1, S2, S3, S4), parent S0                                 ord 3
N4a (build/sign from scratch copies only; output written directly into the
     verifier-constructed, generation-scoped, O_EXCL sealed destination)    ord —
N4b S9  = SEAL: commit B over the privacy-reduced projection, parent S7     ord 4
N5  S8   (verifier extraction, re-read from S9's commit tree, never from
          a CLI-supplied subject; CDHash and slot set recomputed)           ord 5
N6a S11                                                                     ord 6
N6b S12                                                                     ord 7
N6c S10   (LAST among results; self-excluding; names S7's and S9's SHAs)    ord 8
N7  S13 = pure-addition descendant of S7; parent(S13) = S9                  ord 9
```

Edge-by-edge `I-1` check (`ord(consumed) < ord(consumer)`): `S2→S1`/`S2→S3` (1<2); `S3→S5`/`S6→S5`
(0<1); `S7→S0` (0<3), `S7→S1/S3/S4` (1<3), `S7→S2` (2<3); `S9→S7` (3<4), `S9→S2` (2<4); `S8→S9` (4<5);
`S11→{≤4, 5}` (<6); `S12→{≤5, 6}` (<7); `S10→{≤5, ≤7}` (<8); `S13→{≤7, 8}` (<9).
**Zero same-ordinal edges; zero backward edges.** Declared non-edges at shared ranks (provably
independent): `S0⊥S5`, `S1⊥S3`, `S1⊥S4`, `S1⊥S6`, `S3⊥S4`, `S3⊥S6`, `S4⊥S6`.

### 6.3 Required supporting amendments (normative text for the spec revision — not applied here)

- **`S9` one-line definition:** the content-addressed seal over the build output: commit `B`,
  `parent(B) = S7`, whose tree is `S7`'s tree plus **exactly** the privacy-reduced projection paths and
  nothing else. Identity = `B`'s commit SHA; re-sign-invariant identity = the CDHash class recorded in
  the seal. Per-file digest sets are derived at `N5` from `B`'s tree, not a separate artifact. Owner:
  **verifier**. Created at `N4b`.
- **`S8` one-line definition:** verifier-derived post-build bytes (`codesign -d --entitlements :-`,
  stdout only, defined as the `<?xml`…`</plist>` slice plus one trailing newline), extracted from the
  sealed `Entitlements` blob re-read from `S9`'s commit tree and verified byte-identical to the bytes at
  the measurement path. Digest recorded in `S10`.
- **`P9` (rewritten in place, count stays 19):** *"`S9` is created at `N4b` as commit `B`
  (`parent(B)=S7`) over the signed bundle `N4a` produced. `B`'s commit SHA is `S9`'s identity and is the
  ONE lawful measurement subject. At `N5` the verifier (i) re-reads every path of `B`'s tree from the
  object database, (ii) requires each re-read blob to be byte-identical to the bytes at the corresponding
  measurement path, and (iii) produces `S8` and re-derives the CDHash class from THAT SAME object read.
  `S8` and `S9` are therefore measured from one artifact: the bundle `N4a` produced and `N4b` sealed.
  The measurement subject is never selected by a caller-supplied CLI argument and never derived from a
  producer-authored path; a producer-authored boolean, path, or inventory is never sufficient. A bundle
  whose bytes differ from `B`'s tree fails closed with `SIGNED_BYTES_NOT_VERIFIER_DERIVED`."*
- **§7.1:** add that `S9` is the build-boundary analogue of `S7` (one commit, one parent, adding exactly
  the projection and nothing else; its SHA recorded forward only, in `S10`; no path inside its tree
  records its own SHA) and that `S9` is **not** a member of the `I-2` prepaid anchor set.
- **§7.2:** `N4a` writes into the verifier-constructed `O_EXCL` sealed destination; the SEAL is `N4a`'s
  terminal act and must precede any measurement, launch, or repeat.
- **§7.4:** topology clause `parent(S9)=S7`, `parent(S13)=S9`; the mechanical check remains
  `git diff --diff-filter=MDRT --name-only S7 S13` empty; add branch **(c)** for commit-object identities.
- **`P11`:** add arm **(c)** for commit-object identities.
- **§11.1:** new row `BUILD_OUTPUT_SEAL_NOT_FROZEN` — the seal `S9` was not created, or a digest re-read
  from `B`'s tree disagrees — evaluated at `N4b`.
- **§9.7:** qualify the trust claim: "Only `P9`, bound to `S9`'s commit tree, plus `P11` with its
  commit-object arm, make `S8`/`S9` trustworthy"; the unconditional form is an overclaim while `P-MB-5`
  is open.
- **§10.4:** the derived opaque values become **mechanically** the digests of the two elided blobs
  (designated-requirement digest = CodeDirectory slot −2; certificate-subject digest = the CMS blob
  digest). This **structurally eliminates `P-MB-16`**: §10.4 no longer retains a form that can embed the
  leaf CN.
- **§12.2 item 3:** the verifier is invoked with the seal `S9` (or with nothing, deriving it from the
  generation identity), **never** with a caller-supplied bundle or inventory; the "deliberately mismatched
  bundle" fixture becomes constructible because an independent expected identity (`B`'s tree) now exists.
- **§12.2 new prerequisite rows:** (i) the verifier-constructed `O_EXCL` generation-scoped destination
  exists and the `--app`-style selection is removed; (ii) the canonical projection + elision-digest
  computation exists and is re-read from the commit object; (iii) the retained projection passes a
  personal-data scan (no CN, email, or personal name).
- **§13:** new check `V-24` — for the fixture package, re-read `B`'s tree, require byte-equality to the
  measurement path, and require `S8` to be the extraction of that re-read → zero violations.

### 6.4 Tier

**Tier-1.** The seal step, the verifier's object re-read, the projection computation, and the removal of
any CLI-supplied measurement subject are code. The change therefore belongs to the **existing** §12.2
prerequisite phase that already blocks Generation B and **adds no new gate**.

---

## 7. Spec impact

| Question | Answer |
|---|---|
| One additional **evidence node**? | **NO.** `S9` is redefined in place; node count stays 14. |
| A **stage split**? | **Sub-stage split only.** `N4` gains `N4a` (build/sign) → `N4b` (seal); stages stay 9, sub-stages 3 → 5. |
| A different **`S8`/`S9` definition**? | **YES** — the substantive change. `S8`'s subject and byte stream are pinned; `S9` becomes `SIGNED_BUILD_OUTPUT_SEAL` carrying both the object identity (commit SHA) and the re-sign-invariant CDHash class. |
| Resolution of **`OD-9`**? | **YES — required, and it must be an owner disposition.** See §8. |
| **C² spec revision**? | **POSSIBLY.** Under `OD-1(a)` no C² revision is needed: §28's "a new executable/app digest is expected and must create a new target-safety and repeatability binding" is *satisfied* by the seal, and this turn's CDHash finding supplies the correct invariant term for that binding. Under `OD-1(b)` (spec §28's cross-environment reading) a narrow revision is required. |
| **Revision-9 plan change**? | **AFTER_SPEC_APPROVAL.** The plan is frozen and byte-unchanged; the Tier-1 seal work follows spec approval. |

---

## 8. Required owner-level choice and routed dependencies

**The parent takes the owner-level design choice.** Among the compared architectures, the recommendation
is **A′ — the privacy-reduced, content-addressed, CDHash-anchored sealed build-output snapshot**, absorbed
by the existing node `S9`, with a verifier-constructed `O_EXCL` generation-scoped destination.

**Why this one**, against the seven required balances:

1. **Security** — the only candidate that makes any attack *impossible by construction* rather than merely
   detected (`LANE-D` EP-1); every other window is detected by `P9`'s object re-read and the CDHash.
2. **Reproducibility** — correctly *abandoned as a security property* (MEASURED: `signingTime` makes
   byte-reproducibility of a signed bundle unsatisfiable) and replaced by what is achievable: retention
   plus verifier recomputation.
3. **Later independent auditability** — the retained projection supports a complete SHA-256 re-derivation
   chain from retained bytes, with no `codesign` and no certificate required.
4. **Minimality** — 0 new nodes, 0 net ranked ordinals, 0 new predicates, 0 new stages; +2 sub-stages,
   +1 failure code, +1 verification check.
5. **Privacy** — the only candidate that satisfies §10.4's non-discretionary floor **and** principle (C)
   simultaneously; `P-MB-16` is structurally eliminated.
6. **Repository cleanliness** — a bounded, deterministic, ~68 KB packed addition per generation (0.92 % of
   tracked bytes), with a declared path convention; no untracked or machine-local evidence home.
7. **Avoidance of Gate-2 persistence leakage** — no CAS, no external store, no network, no new backing
   mechanism; it uses Git's existing content-addressed object format, which is the specification's own
   idiom (`S7`).

### 8.1 Routed dependencies (not decided by this turn)

1. **`OD-9` — owner disposition REQUIRED.** `OD-9` is typed *Yes/No* and asks whether Generation B may
   retain the signed bundle "or, minimally, its signed entitlements plus the signature/designated-
   requirement record" as a **tracked** artifact. `LANE-C` established that it is an **owner** decision,
   that `R10` and the reset review place it *before* implementation, and that the `OD-9` note is
   **under-specified**: it evaluates AGENTS.md rule 9 (correctly: no violation; +0.97 % size cost) but is
   **silent on spec §10.4**, which is the actual blocker. **A′ resolves that silence**: the sealed object
   is exactly OD-9's own recommended "governed, minimal form", with the PII-bearing components elided and
   digest-anchored. The owner must still decide, because A′ is a new tracked binary — but the decision is
   now low-risk and pre-shaped rather than blocked.
2. **Final-review `P-MB-5` / `FR1 B5` must be fixed in the same revision.** `P11` and §7.4 have no
   commit-object arm/branch, so `S10`'s naming of `S7`'s SHA (and now `S9`'s) is unresolvable. The seal
   **adds a second homeless identity of the same class**; one shared amendment retires both.
3. **Final-review `P-MB-1`/`P-MB-2`/`P-MB-3` are presupposed.** No `I-1`-consistent topological order
   exists without re-ranking `S1`/`S2`/`S3` and separating `S6` from `S5`; the recommended order folds
   that repair in, and that is also what makes the seal's ordinal cost net zero.
4. **The `S9` owner cell is resolved here as VERIFIER.** The spec is ambiguous in one place (§3.1 says
   "the bundle the verifier **built**"; §4.1 assigns the build to `N4`; `S7`'s owner is producer). The
   parent resolves it to **verifier**, because the seal fixes the verifier's own measurement subject and
   its destination is verifier-constructed; claiming producer ownership would re-open the
   producer-election channel. The claim is a *role* claim and must be qualified per §9.5.

### 8.2 Standing finding routed out of this turn (no write authority here)

**The signing leaf CN — an `Apple Development:` string containing a personal email address — is already
committed in 7 tracked files** (parent-verified, presence-only measurement; no value copied anywhere):
`docs/gate0/macos-stage-b-c2-v2-receipt.md`, `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`,
`docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md`, two memos under
`run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/`, `tests/gate0/conftest.py`, and
`tests/gate0/integration/test_macos_stage_b_v3_sandbox.py`.

Spec §10.4 is written as a forward-looking, non-discretionary floor, and §6 claims the `OD-C1` privacy
question is "resolved". **It is resolved in the specification document, not in the repository.** Three precise corrections to the
lane evidence, all parent-measured: the count is **7** files; the repository's implemented secret scan
(`scripts/verify-workspace.sh:228`–`239`) matches credential patterns only (`AIza…`, `AKIA…`, `ghp_…`,
`sk-…`, `-----BEGIN … PRIVATE KEY-----`, …) and contains **no** email or personal-name pattern, so **this
leak is invisible to the audit as implemented**; and the repository's GitHub visibility check in the same
verifier returns **`PASS GitHub repository visibility is private`**, so the exposure is confined to
private history rather than being a public disclosure. It remains a genuine §10.4 forward-compliance
finding and a standing obligation, not a blocker. The frozen revision-9 plan is byte-unchanged by this
turn and is not repairable here. This is recorded for a future authorized turn; it does not block the
architecture, which adds no personal value.

---

## 9. Local-spec defect interaction

The seventeen `LOCAL_SPEC_DEFECT` groups were **not** fixed. `LANE-F` classified each of `P-MB-1`…`P-MB-18`
as `UNCHANGED_LOCAL_FIX` / `STRUCTURALLY_ELIMINATED` / `CHANGED_BY_NEW_ARCHITECTURE` /
`REQUIRES_SEPARATE_DECISION` across five architecture classes, with per-class new-defect lists and an
ordering recommendation. Full matrix:
`docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-F-local-defect-interaction.md`.

Summary under the recommended architecture:

| Classification | Count | Ids |
|---|---|---|
| `UNCHANGED_LOCAL_FIX` | 11 | `P-MB-2`, `P-MB-4`, `P-MB-5`, `P-MB-6`, `P-MB-7`, `P-MB-8`, `P-MB-9`, `P-MB-10`, `P-MB-11`, `P-MB-15`, `P-MB-16` |
| `CHANGED_BY_NEW_ARCHITECTURE` | 6 | `P-MB-1`, `P-MB-3`, `P-MB-12`, `P-MB-13`, `P-MB-17`, `P-MB-18` |
| `STRUCTURALLY_ELIMINATED` | 1 | `P-MB-14` |
| `REQUIRES_SEPARATE_DECISION` | 0 | — |

**Parent adjudications of the lane matrix.** (i) `P-MB-16` should be reclassified as
`STRUCTURALLY_ELIMINATED` under A′, not `UNCHANGED_LOCAL_FIX` with a blocking constraint: the projection
replaces the designated-requirement **form** with its **digest**, which is exactly the `§10.4` derived-
value treatment, so the defect's object no longer exists. That is **two** structurally eliminated groups.
(ii) `P-MB-5` is correctly `UNCHANGED_LOCAL_FIX` but its fix is now **load-bearing for the recommended
architecture**, so it must ride the same revision despite being "unchanged" in form. (iii) `P-MB-17`'s
warning that architecture-generic retention fields would create new `I-10` violations is accepted: A′
consumes its fields by predicate — the seal identity by rewritten `P9`, the CDHash class by `P9`/`P18`,
the retention home by `P11` arm (c) and §7.4 branch (c). No unconsumed field is introduced.

**Deterministic checks that must ride the same revision:** `P-MB-1`, `P-MB-2`, `P-MB-3`, `P-MB-5`,
`P-MB-12`, `P-MB-13`, `P-MB-16`, `P-MB-17`, `P-MB-18`.

**No architecture class removes the local remediation pass.** It removes at most two of eighteen groups.

---

## 10. Terminal disposition

```
GATE0_BUILD_OUTPUT_IDENTITY_ARCHITECTURE_READY_FOR_SPEC_REVISION
```

| Field | Value |
|---|---|
| `BASE_SHA` | `59b8bfaeeab9aa74763543755c38ca4384102687` |
| `CURRENT_CONTROLLER_SHA` | `59b8bfaeeab9aa74763543755c38ca4384102687` (at the start boundary) |
| `CURRENT_MAIN_SHA` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` |
| `ROOT_CAUSE` | The graph has no content-addressed, retained object for the build output and compensates with a producer-authored path; §4.1's `N4` rule "scratch only (never a tracked path)" makes the object unrepresentable as evidence. |
| `OPTIONS_COMPARED` | A (retained signed bundle), B (local CAS), C (manifest only), D1–D5 (atomic seal / clone / sealed destination / fd handoff / deterministic tar), **A′** (privacy-reduced sealed snapshot) |
| `RECOMMENDED_OPTION` | **A′ — privacy-reduced, content-addressed, CDHash-anchored sealed build-output snapshot**, absorbed by existing node `S9`; verifier-constructed `O_EXCL` generation-scoped destination |
| `WHY_RECOMMENDED` | The only candidate satisfying A/B/C simultaneously: PII-free (satisfies §10.4 and unblocks `OD-9`), content-addressed and immutable (object identity), tracked and independently re-resolvable (retained evidence), minimal (0 new nodes, 0 net ordinals, 0 new predicates, 0 new stages), and it makes three attack classes impossible by construction. |
| `BUILD_OUTPUT_OBJECT` | The signed `.app` bundle produced by `N4a`: 3 files / 4 dirs / 0 symlinks / 0 xattrs; executable 279,856 B (Mach-O arm64) + `Info.plist` 514 B + `_CodeSignature/CodeResources` 2,200 B |
| `FREEZE_BOUNDARY` | Sub-stage `N4b` (SEAL), `N4a`'s terminal act, after `codesign` returns and before any measurement/launch/repeat |
| `DURABLE_HOME` | Commit `B`'s tree (`parent(B)=S7`), inherited by `S13`'s tree with `parent(S13)=S9`; §7.4 branch (a) |
| `VERIFIER_BINDING` | `B`'s commit SHA + the CDHash class recorded in the seal; read from the object database; no path and no CLI argument selects the subject |
| `SWAP_RESISTANCE` | Wrong-bundle / stale-bundle / path-alias **impossible by construction** (verifier-constructed `O_EXCL` destination, no `--app`); swap-after-build / splice / TOCTOU / re-sign **detected** by `P9`'s byte-equality object re-read, the CDHash recomputation, and the member-tuple digest; a colluding producer controlling the verifier code defeats all predicates (honest residual) |
| `LATER_REMEASUREMENT` | From `B`'s tree alone: member digests, `sha256(CodeDirectory)` = CDHash, 16 code slots against the retained code region, special slots −1/−2/−3/−5/−7, `S8` re-derivation and `P8`, and the two elided-blob digests — no `codesign` and no certificate required |
| `RESTART_MODEL` | `B` is a repository object reachable from a durable ref and resolvable from a fresh clone on any machine; absent or divergent ⇒ `BUILD_OUTPUT_SEAL_NOT_FROZEN` fail-closed; zero dependence on machine-local state |
| `PRIVACY_MODEL` | Retain the minimum byte set that keeps every governed measurement independently re-derivable, and **elide exactly the two PII-bearing signature blobs as anchored digests**; no CN, email, or personal name in any retained artifact; no net-new exposure |
| `GRAPH_CHANGE` | Redefine `S9` in place as `SIGNED_BUILD_OUTPUT_SEAL`; `N4` gains sub-order `N4a`→`N4b`; 0 new nodes, 0 net ranked ordinals, 0 new predicates, 0 new stages, +2 sub-stages, +1 failure code, +1 verification check |
| `NEW_TOPOLOGICAL_ORDER` | §6.2 — `{S0,S5}=0`; `{S1,S3,S4,S6}=1`; `{S2}=2`; `{S7}=3`; `{S9}=4`; `{S8}=5`; `{S11}=6`; `{S12}=7`; `{S10}=8`; `{S13}=9`; zero same-ordinal and zero backward edges |
| `OD9_DISPOSITION_REQUIRED` | **YES** — owner Yes/No on a new tracked binary; A′ instantiates `OD-9`'s own recommended "governed, minimal form" and removes its unstated §10.4 blocker, but the decision is not taken here |
| `C2_SPEC_CHANGE_REQUIRED` | **POSSIBLY** — not under `OD-1(a)`; a narrow revision is required under `OD-1(b)` (spec §28's cross-environment reading) |
| `REV9_PLAN_CHANGE_REQUIRED` | **AFTER_SPEC_APPROVAL** |
| `LOCAL_DEFECT_INTERACTION_MATRIX_PATH` | `docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-F-local-defect-interaction.md` |
| `EXISTING_774_LINE_SPEC_CHANGED` | **NO** |
| `RUNTIME_CODE_CHANGED` | **NO** |
| `C2_SPEC_CHANGED` | **NO** |
| `REV9_PLAN_CHANGED` | **NO** |
| `CANONICAL_MAIN_CHANGED` | **NO** |
| `LIVE_PROBE_EXECUTED` | **NO** |
| `NETWORK_PROVIDER_ACTIVITY` | **NO** |
| `MODEL_DOWNLOAD` | **NO** |
| `DEPENDENCY_INSTALL` | **NO** |
| `PROTECTED_MEDIA_TOUCHED` | **NO** |
| `IMPLEMENTATION_AUTHORIZED` | **NO** |
| `END_SYNC_STATUS` | recorded in the run ledger §9 |

**This review does not write a revised specification, does not write an implementation plan, and does not
authorize implementation.** A later turn may revise the specification against this architecture and
re-review the resulting text from a new frozen base.
