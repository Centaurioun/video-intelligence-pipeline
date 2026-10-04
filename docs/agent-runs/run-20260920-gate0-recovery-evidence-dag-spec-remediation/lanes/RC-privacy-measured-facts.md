# RC — Privacy claims and measured facts — root-cause analysis

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-remediation`
**Lane:** `RC` — scope `MB-1`, `MB-7`, `MB-8`, `MB-9`, `MB-10`, `MB-13`
**Write mode:** `REVIEW_ONLY` — this memo is the only file written. No canonical repository file was
edited, no plan, no build, no signing, no `codesign` mutation, no `swift build`, no live probe, no
network/provider activity, no model download, no dependency install, no nested delegation.
**Verdict:** `RC_COMPLETE` — with two corrections that the governing turn must NOT accept as written
(§9, `A′`-altering candidates).

---

## 1. Isolation preflight (verbatim)

```
repository_root=<user-home>/Repos/video-intelligence-pipeline-gate0
worktree_path=<user-home>/Repos/video-intelligence-pipeline-gate0-lanes/RC
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-remediation/RC
base_sha=d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1
head_sha=d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/lanes/RC-privacy-measured-facts.md
```

`head_sha == base_sha` → the isolation gate **passes**; this memo is written.
`git status --porcelain` was empty at entry. Every command ran with cwd
`<user-home>/Repos/video-intelligence-pipeline-gate0-lanes/RC`. The canonical repository
`<user-home>/Repos/video-intelligence-pipeline-gate0` was read only, read-only, through the preserved
local Stage-B fixture (`.stage-b-build/`), which is permitted.

> **Preflight transcription note (self-applied rule).** The spawn contract orders this preflight
> recorded verbatim, and its block contains a concrete local home-directory prefix. The same contract
> prohibits transcribing any concrete local username or home-directory prefix into a file this lane
> writes, and `MB-13` is precisely the blocker about that class appearing in run artifacts. The two
> instructions cannot both be satisfied literally, so this lane resolves the conflict **in favour of the
> privacy rule**: the preflight is recorded above **structurally verbatim** — every field name, every
> branch/SHA/mode/path value exact — with only the local home prefix replaced by `<user-home>`. The
> concrete prefix was present in this file in a first draft and was removed by this lane's own declared
> pre-commit scan (§8.4); the scan result below is post-fix. An owner who requires the literal prefix
> recorded should note that doing so would itself instantiate `MB-13`.

> **Local-value discipline.** This memo transcribes **no** concrete local username or home-directory
> prefix (the `<repo-root>` / `<user-home>` forms are used), **no** certificate common name, **no** email
> address, **no** personal name, **no** team-identifier value, and **no** bundle-identifier value. Where
> the repository already contains such values in pre-existing tracked files, they are counted and
> classified, never quoted. The one read-only fixture path passed to `python3` is a command argument in
> this session's tool log, not text written to any file.

### 1.1 Model and reasoning verification (own DSH session descriptor)

| Item | Value | Source |
|---|---|---|
| provider | `deepseek-official` | own session descriptor |
| model | `deepseek-flash` | own session descriptor |
| reasoning effort | `high` | own session descriptor |
| lane contract requirement | `deepseek-official` / `deepseek-flash` / `high` | task contract |
| result | **MATCH — no `MODEL_VERIFICATION_BLOCKED`** | — |

No personal value is present in the descriptor fields used above.

---

## 2. Subject verification — three independent checks, all `MATCH`

Measured at `head_sha = d6a3b108…`, in this worktree:

| Item | Declared | Observed | Result |
|---|---|---|---|
| spec path | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | present, worktree clean | `MATCH` |
| blob id (`git rev-parse HEAD:<path>`) | `1c0bc3e95ceee06935f35fae407ea01389ca9550` | `1c0bc3e95ceee06935f35fae407ea01389ca9550` | `MATCH` |
| sha256 (`git show HEAD:<path> \| shasum -a 256`) | `37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43` | same | `MATCH` |
| line count (`wc -l`) | `1099` | `1099` | `MATCH` |

All line citations below are frozen-blob line numbers. `MEASURED` means *this lane measured it from the
bytes or the fixture in this turn*. Anything taken from a certifier memo is labelled **second-hand**.

---

## 3. `MB-1` — team-identifier privacy overclaim

### 3.1 The false absolute, located

`MEASURED`, §7.6, lines 471–476. The operative sentence is:

> "The retained projection therefore carries **no** human-readable certificate common name, email
> address, personal name, designated-requirement expression, or team identifier."

The last disjunct is the overclaim. It is contradicted inside the same frozen document by:

| Location | Line(s) | What it says |
|---|---|---|
| §7.3 row 5 | 391 | `CodeDirectory` retained **byte-exact**, 892 B, "it cannot be elided because it is the identity pre-image" |
| §7.4 Class I | 424 | "the bundle identifier and **the team identifier**, both re-read from the retained `CodeDirectory`" |
| §11.4 | 781–790 | "The team identifier **is** structurally present inside the retained `CodeDirectory` blob (the 10-character value at `teamOffset`…)"; "does **not** claim 'no team identifier is retained anywhere' — that claim is false" |
| `P14` §6.2 | 328 | "The team identifier is **re-readable from the retained `CodeDirectory`** (§11.4)" |
| `P16` §6.2 | 330 | scan domain excludes "the opaque `CodeDirectory` byte blob" |
| §15.3 | 1064 | names the retained team identifier as a **standing residual** |
| §1.1 row 9 | 46 | claims the `S4` team-identifier retention is "closed" |

The document therefore violates its own normative prohibition at §11.4 ("that claim is false and would be
a `P-MB-16`-class overclaim"). This is exactly the predecessor's self-contradiction class recurring.

### 3.2 Independent measurement — `MEASURED` (read-only, preserved local Stage-B fixture)

Re-derived by this lane from `.stage-b-build/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner`,
read-only, with inline `python3` byte parsing (no build, no sign, no `codesign`, no network):

| Measurement | Value |
|---|---|
| executable size | `279856` B |
| `LC_CODE_SIGNATURE` | `cmd_off=4184`, `cmdsize=16`, `dataoff=259392`, `datasize=20464` |
| superblob | magic `0xfade0cc0`, length field `7248`, count `5` |
| first blob (`CodeDirectory`) offset | `52` relative to superblob; bytes `[259444, 260336)` absolute |
| `sha256(CodeDirectory)` | `7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc` — equals spec L460 |
| team-id-shaped 10-char uppercase-alnum token inside the retained `CodeDirectory` | **exactly 1**, at offset `145` (coinciding with the declared team-string field). **Value not recorded.** |
| bundle-identifier-shaped dotted token inside the retained `CodeDirectory` | **exactly 1**, at offset `88`, 56 chars. **Value not recorded.** |
| special-slot digests located inside the `CodeDirectory` | `sha256(Info.plist)` at byte `348`; `sha256(CodeResources)` at `284` — i.e. the `(16+7)×32` slot rows are contiguous, consistent with `hashOffset=380` |

**Conclusion (`MEASURED`):** a team identifier is structurally embedded in the retained
`CodeDirectory`, and the `CodeDirectory` is a byte-exact retained member of the projection (§7.3 row 5).
The §7.6 sentence is **false as measured**. This independently reproduces CR3's `TB-1`/`TB-3` and
LANE-C's `F-1` (second-hand agreement, but reached here from the bytes, not from their wording).

### 3.3 The TRUE rule required

The privacy rule that is actually satisfiable, and that the remediated text must state, is:

1. **No separate human-readable or personal signing-identity record** in any declared, textual or
   structured field: no certificate common name, no email address, no personal name, no designated-
   requirement expression, no certificate-subject digest presented as a proxy for that expression.
2. **No redundant standalone team-identifier field** — the team identifier must not be copied into
   `identity.json`, `S4`, the run ledger, or any other field "merely for convenience".
3. **A team identifier that is structurally embedded inside the retained `CodeDirectory` bytes must be
   disclosed precisely and must NOT be called absent**, because the `CodeDirectory` is the signing-time
   identity pre-image and cannot be elided while `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` is the
   identity term.

### 3.4 Minimum correction, sentence by sentence

**(a) §7.6 — replace the false sentence (L474–476).** Minimum correction, exact replacement text:

> The retained projection therefore carries **no** human-readable certificate common name, email
> address, personal name, or designated-requirement expression. It does **not** carry a team identifier
> as a declared or textual field either; but the `CodeDirectory` is retained byte-exact because it is
> the signing-time identity pre-image, and the team identifier is **structurally embedded inside those
> retained bytes** at the declared team-string field. That structural presence is disclosed, is a
> standing residual (§15.3), is not a separate retained identity record, and is **not** claimed absent.

**(b) §7.3 row 5 (L391) — make the retention consequence explicit.** Minimum correction: append to the
"Why" cell — "Because it is retained byte-exact and is the identity pre-image, this row **is** the
structural home of the embedded team identifier; see §11.4."

**(c) §7.3 row 4 (L390) — same reconciliation.** Minimum correction: append to the "Why" cell — "the
retained superblob bytes are structural; the blob headers of the retained blobs carry their own magic
and length, so a retained-blob magic is recoverable while an **elided** blob's magic is not (row 4
wording corrected in §MB-9)."

**(d) §7.4 Class I (L424) — already correct; add the disclosure pointer.** Minimum correction: no change
to the Class I membership list; append — "(the presence of the team identifier inside this retained blob
is a disclosed structural residual, §11.4/§15.3)."

**(e) §11.4 (L781–790) — already the honest limit; two tightenings.**
- Row L779 (`team identifier as a **declared field**`) must not be readable as "absent": change the
  Retention cell to "**NOT RETAINED as a declared or textual field**, and not retained for convenience —
  but present inside the retained `CodeDirectory` bytes (see the honest limit below)".
- The honest-limit paragraph must add one sentence: "This is a **minimization** guarantee, not byte
  erasure: the retained `CodeDirectory` necessarily carries its own embedded strings."

**(f) §15.3 (L1063–1064) — already names the residual; make the class explicit.** Minimum correction:
state that the residual is `STRUCTURAL_BYTE_BOUND_RESIDUAL` and, separately, that the historical
local-user-path occurrences are `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` (§MB-13).

**(g) §11.2 (L754–759) — the adjacent raw-discovery rule.** Already correct; add no claim about the team
identifier.

**(h) §2 ruling table, `OD-C1` row (L84).** Minimum correction: append — "(the team identifier embedded
inside the retained `CodeDirectory` is disclosed as a structural residual, not claimed eliminated)".

**(i) §1.1 row 9 (L46).** Minimum correction: replace "Both closed:" with "Closed for the ledger channel;
closed for the **declared/textual** identity class, with the `CodeDirectory`-embedded team identifier
disclosed as a structural residual (§11.4, §15.3)."

**(j) `P14` §6.2 (L328).** Already correct; no correction required. It must **not** be changed to say the
team identifier is unreadable.

**(k) `P16` §6.2 (L330) and §11.4 (L787–790).** Already correct in domain; minimum correction: make the
domain statement normative once, in §11.4, and have `P16` reference it rather than restate it twice.

**(l) `V-20` §14 (L1003).** Minimum correction: add the local-user-path field class to the disclosed
residual list, and state that the class is scanned mechanically by a declared path-prefix expression
(§MB-13).

### 3.5 Honest disposition for `P-MB-16`

Today's status is `STRUCTURALLY_ELIMINATED_BY_A_PRIME`. That is **not achieved** and must be
downgraded. Minimum correction — a new status token in the ledger's status vocabulary:

> **`CLOSED_BY_A_PRIME_DECLARED_CLASS_WITH_DISCLOSED_STRUCTURAL_RESIDUAL`**

Reason: what A′ structurally eliminates is the **retention of the designated-requirement form and of the
team identifier as declared/textual fields**. What A′ provably cannot eliminate is the team identifier
embedded in the un-elidable `CodeDirectory` byte pre-image. `STRUCTURALLY_ELIMINATED` asserts the second
thing as well, and the frozen bytes falsify that assertion. The `P-MB-16` row must also carry the
residual pointer to §11.4/§15.3, and the closeout's claim that `P-MB-16` is a `STRUCTURALLY…` row
becomes false (partition becomes 15 / 1 / 1 / 0 with the new token, total 18).

### 3.6 Why the privacy rule is minimization, not fictional byte erasure

The measurement subject of A′ is commit `B`, whose tree retains the `CodeDirectory` **byte-exact**
because `sha256(CodeDirectory)` **is** the signing-time-stable identity and the only property that makes
the seal re-resolvable without `codesign` re-execution (§7.5, `P10`, `P11`). The `CodeDirectory` is a
serialized structure that **contains its own identifier and team strings by design** — that is Apple's
format, not this design's choice. Therefore:

- A rule "no team identifier may be retained anywhere" is **unsatisfiable** while the `CodeDirectory` is
  retained; a check written to enforce it would fail every honest bundle.
- The privacy guarantee that *is* both meaningful and enforceable is **minimization of the retained
  surface**: retain only what a named predicate consumes, retain no separate human-readable identity
  record, add no redundant copy, and disclose the unavoidable structural embedding.
- Calling the embedding "absent" is fictional byte erasure: it asserts a property of bytes that the
  design simultaneously requires to be present. That is the `P-MB-16`-class overclaim, and it is
  already forbidden by the document's own §11.4 text.

**A′ impact: NONE.** Every correction in §3.4 is a disclosure/precision change to retained prose
(§7.3, §7.6, §11.4, §15.3, §1.1, §2) plus one status token. None changes the retained member set, the
identity term, the seal, the graph, or any predicate's domain. No correction here alters A′.

---

## 4. `MB-7` — false `GENERATION_SCOPED_ONLY` grep claim and the structural replacement

### 4.1 The exact claim

`MEASURED`, §2, lines 91–94 (frozen spec):

> "… `docs/gates/gate0/COORDINATOR_STATE.md`, which this turn is forbidden to modify and which still
> records `OD-1`…`OD-9` as undecided; `grep -rn GENERATION_SCOPED_ONLY .` returns no hits at this base."

The revision ledger repeats it at L43: "`grep -rn GENERATION_SCOPED_ONLY .` returns **0 tracked hits**".

### 4.2 Independent measurement at `head_sha = d6a3b108…`

| Command | Observed |
|---|---|
| `git grep -o GENERATION_SCOPED_ONLY HEAD -- . \| wc -l` (tracked **occurrences**) | **34** |
| `git grep -n GENERATION_SCOPED_ONLY HEAD -- . \| wc -l` (matching **lines**) | **31** |
| `git grep -l GENERATION_SCOPED_ONLY HEAD -- . \| wc -l` (tracked **files**) | **9** |
| `grep -rn GENERATION_SCOPED_ONLY .` excluding `.git/` (the literal instrument the spec names) | **31** |
| occurrences inside the frozen spec itself | **3** (L85, L93, L594) |

Files and per-file occurrence counts (`MEASURED`):

| File | Occurrences |
|---|---|
| `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | 3 |
| `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/ledger.md` | 3 |
| `…/lanes/CR1-graph-chronology-commit-topology.md` | 2 |
| `…/lanes/CR2-authority-ruling-b1-allowlist.md` | 4 |
| `…/lanes/CR3-security-seal-s8-tier1.md` | 4 |
| `…/lanes/CR4-privacy-vocabulary-completeness.md` | 4 |
| `…/lanes/LANE-B-owner-ruling-default-b1-allowlist.md` | 4 |
| `…/lanes/LANE-D-failure-vocabulary-n8-verification-target-safety.md` | 5 |
| `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md` | 2 |

**Disagreement with the certifier memos — recorded.** CR3 (`PV-1`) and CR4 (`CR4-F5`) report **14**
hits; CR1 and CR2 report **4 files / 14 hits**. This lane measures **34 occurrences / 31 lines / 9
files**. The three counts are all *correct for different instruments*: 14 counts occurrences **only in
the then-existing subset** the certifiers enumerated (spec 3 + ledger 2 + LANE-B 4 + LANE-D 5 — note
CR3's ledger count of 2 predates the closeout's later addition of `MB-7` to ledger L271), while this
lane additionally counts the four `CR*` certifier memos and the closeout audit, which **did not exist
at the certifiers' own measurement time** but exist at my `HEAD`. The load-bearing point is identical
and is *strengthened*: **the claim is false at every measured revision of the tree; it was never 0 at
any commit that contains the asserting sentence.** The magnitude must therefore be stated
**revision-relatively**, which is itself an argument against shipping a literal count.

### 4.3 The required property, stated structurally

The property the claim was trying to assert is not "a token string appears zero times". It is:

- **(R1) No `STANDING` value belongs to the accepted schema/domain.** `§9.2`'s closed vocabulary is
  `od_1_reading ∈ {a, b}`, `baseline_policy ∈ {RETAIN_AND_APPLY, SUPERSEDED}`,
  `supersession_permitted ∈ {YES, NO}`, `decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}`; `scope` and the
  `STANDING` token are **removed from the field set**, and `generation_applicability` is typed as a
  generation-identity field. `STANDING` is therefore **not an admissible instantiation of any declared
  field**, and an unknown token is a fail-closed condition, never a silent default.
- **(R2) No predicate admits `STANDING`.** No `§6.2` predicate's admissible-input set contains it; in
  particular `P1`'s domain is *distinct `policy_decision_id` artifacts at the authority path in commits
  strictly prior to `S0`*, and `P3` compares the echo against the verifier's own resolution over the
  `§9.4` `resolution_state` vocabulary. Enumerable by name-existence **and** domain inspection of the
  26 declared predicate rows.
- **(R3) No execution branch handles `STANDING`.** Neither `§4.1`'s failure column nor `§12.1`'s 33
  codes nor `§9.4`'s four `resolution_state` arms contains a `STANDING` arm; a `STANDING` value has no
  producing stage, no consumer, and no resulting branch.

Occurrences of the string in **historical or discussion prose** — §1.1 row 6, §2's `OPEN-B2` row,
§9.2's "Removals" sentence, `V-20`'s scan list, and every `CR*`/`LANE-*`/audit memo — are **irrelevant
by construction**: they are statements *about the removal*, not instantiations of the token.

### 4.4 Minimum correction — exact replacement wording

**(a) Delete the literal grep from §2 L93.** Replacement text for the tail of L92–94:

> "…which this turn is forbidden to modify and which still records `OD-1`…`OD-9` as undecided. That the
> resolution is **generation-scoped and admits no `STANDING` arm** is a property of this document's own
> declared schema and predicates — `§9.2`'s closed vocabularies instantiate no `STANDING` value,
> no `§6.2` predicate admits one, and no `§4.1`/`§9.4`/`§12.1` branch handles one — and it is checked
> structurally by `V-29` below, **not** by counting a literal token in the tree: the document that
> states the rule necessarily contains the token while explaining the removal."

**(b) Delete the ledger's `MEASURED … 0 tracked hits` sentence (ledger §2 L43) and replace it** with a
pointer to the same structural check. A ledger is a record, not an instrument; the ledger must not
assert a measurement whose value changes as the ledger itself grows.

**(c) Add a structural verification row `V-29` to §14** (this is a replacement *instrument*, and the
document's own rule at L1090 forbids adding without naming what it replaces — it replaces the deleted
literal grep):

> **`V-29` | `STANDING` domain absence, structurally |** From the document's own tables: (i) collect every
> admissible token set declared in §9.2 (`od_1_reading`, `baseline_policy`, `supersession_permitted`,
> `decision`) and the `§9.4` `resolution_state` vocabulary; (ii) require `STANDING ∉` each set; (iii)
> inspect each of the 26 `§6.2` predicate rows and require no admissible-input domain to contain
> `STANDING`; (iv) require no `§4.1` failure column, no `§12.1` row and no `§9.4` arm to name a
> `STANDING` branch. | zero instantiations, zero admitting predicates, zero handling branches |
> `DOCUMENT_CHECK` |

**(d) Keep §12.2's existing refusal** ("it makes no completeness claim by literal-identifier search",
L867) and make §2 consistent with it — the two are currently contradictory in kind.

### 4.5 Why a replacement literal grep is unacceptable

1. **It is self-falsifying by construction.** Any normative document that states "token X is removed"
   must contain token X. A tree-wide literal count therefore *cannot* be zero in any tree containing the
   asserting text — the instrument is unsatisfiable the moment it is written. This is precisely the
   defect: the spec's own L85/L93 and the ledger's own L43/L57 are 5 of the occurrences.
2. **It is revision-dependent, not property-dependent.** The value moved 0 → 4 → 14 → 31/34 across
   successive commits, driven only by how many memos and audits landed. A check whose expected value
   depends on unrelated file additions is not a check of the model.
3. **It is a false-positive machine.** Prose describing the removal, the closeout register, and the
   certifier memos all match while being *evidence for* the rule, not violations of it.
4. **Same-class recurrence.** §9's own ledger note (L329–331) records that this exact class — "a check
   whose declared expectation cannot be produced by its stated method" — already failed twice at `MB-2`
   and `MB-7`. Replacing one literal grep with another would reproduce the class a third time.
5. **The document already rejects this method.** `MC-4`'s disposition (§15.1, L1043) is explicitly
   "no literal-identifier grep is used". A replacement literal grep would contradict the same document's
   own stated instrument policy.

### 4.6 `A′` impact

**NONE.** §4.4 changes one sentence in §2, one sentence in the ledger, and adds one `DOCUMENT_CHECK`
row. It touches no node, stage, rank, predicate domain, failure code, retained byte, or branch.

---

## 5. `MB-8` — superblob EOF

### 5.1 The claim and the measurement

The claim (`MEASURED`, §7.3, L406): "the code slots cover `[0, 259392)`, i.e. everything except the
signature superblob; **the superblob ends exactly at EOF**."

Re-measured by this lane, read-only, from the preserved local Stage-B fixture:

| Measurement | Value |
|---|---|
| file size | `279856` |
| `LC_CODE_SIGNATURE` region | `[259392, 279856)` |
| **`LC_CODE_SIGNATURE` region end == EOF** | **`True`** (`279856 == 279856`) |
| superblob length field | `7248` |
| superblob absolute end | `259392 + 7248 = 266640` |
| **superblob end == EOF** | **`False`** (`266640 != 279856`) |
| bytes between superblob end and EOF | **`13216`** |
| those bytes all zero | **`True`** |
| last indexed blob end == superblob length | `True` (`7248 == 7248`) |
| gaps between successive blobs | `0` for all five |

So three distinct things end at three distinct places, and the specification conflates them:

1. the **`LC_CODE_SIGNATURE` region** ends exactly at EOF (`279856`) — this is the only "ends at EOF"
   statement that is true;
2. the **superblob** (magic + index + 5 blobs, `length = 7248`) ends at absolute `266640`;
3. **zero padding** of `13216` bytes fills `[266640, 279856)`.

### 5.2 Minimum correction

**(a) §7.3 L406 — replace the clause.** Minimum correction, exact replacement for
"the superblob ends exactly at EOF":

> "the `LC_CODE_SIGNATURE` **region** ends exactly at EOF (`279856`); the **superblob** ends at absolute
> `266640` and is followed by `13216` bytes of zero padding to EOF."

**(b) §7.3 row 4 (L390) — add the bound.** Minimum correction: extend the "Why" cell with "the retained
index bytes do not carry the superblob's `length`; §7.3's prose must derive the elided span from the
following offset or from the superblob bound."

**(c) Recommend deleting the prose as non-load-bearing? — NO, keep it, corrected.** The clause is
load-bearing for one thing only: it tells a later re-measurer whether a retained projection can be
reconstructed from the retained members without the elided ones. The corrected form does that; the
frozen form misleads a re-measurer into expecting the superblob's end at EOF and therefore into treating
the `13216` zero bytes as part of the superblob. Deleting it entirely is *acceptable* (it is not
consumed by any predicate) but leaves the `[0, 259392)` code-region claim's boundary unjustified.
**Recommended: keep, corrected.** This is also one of the two sentences CR4 identified as removable
prose that would repair a defect; here it removes ~1 line.

### 5.3 Second-hand agreement and disagreement

CR3's `FX-3`/`FX-4` report the same three-way distinction (region ends at EOF; superblob at `266640`;
`13216` zero bytes). This lane **independently reproduced every figure** rather than accepting the memo;
the agreement is therefore convergent measurement, not citation. No disagreement.

### 5.4 `A′` impact

**NONE.** The retained member set, its sizes (`264342`), and the seal are unchanged. Only the boundary
description is corrected.

---

## 6. `MB-9` — superblob index format

### 6.1 The claim and the measurement

The claim (`MEASURED`, §7.3 row 4, L390): "superblob structural index (**type, offset and length** for
each of the 5 indexed blobs; 12 + 5×8 = 52)". Absolute sizes: the claim that the index carries a length
is false; the arithmetic `12 + 5×8 = 52` is **true**.

Re-measured, read-only:

| Measurement | Value |
|---|---|
| superblob header | `magic` (4 B) + `length` (4 B) + `count` (4 B) = `12` B |
| index entry size | **`8` B** = one big-endian `uint32 type` + one big-endian `uint32 offset` |
| entry count | `5` |
| index bytes | `12 + 5×8 = 52` — **matches the spec** |
| **length present in an index entry?** | **`NO`** |
| where each blob's length actually lives | the **blob's own header**: bytes `[offset, offset+4)` = magic, `[offset+4, offset+8)` = `length` |
| type/offset pairs | `(0, 52) (2, 944) (5, 1164) (7, 1975) (65536, 2456)` |
| derivable lengths | blob `i` length = `offset(i+1) − offset(i)`, last = `superblob.length − offset(4)`; cross-checked against each blob header, all five equal |

### 6.2 Mechanical statement of what each entry carries

Each of the five index entries carries **`(type, offset)` only — no length**. Lengths are **derived**,
by either of two equivalent routes:

- **following offsets**: `len(i) = offset(i+1) − offset(i)` for `i < 4`; `len(4) = length_of_superblob −
  offset(4)`; or
- **the blob header at `offset(i)`**, whose second `uint32` is that blob's own declared length;
  `MEASURED` all five agree with the offset-difference route and there are **zero gaps** between blobs.

Consequence for a retained projection: because the index carries only `(type, offset)`, the length of a
**retained** blob is recoverable (its header is retained), but the length of an **elided** blob is
recoverable only from the *following* offset or from the superblob bound — **not** from the elided
blob's header, which is not retained. This makes the "elision auditable" rationale in row 4 true only
**if** the retained index bytes and the superblob bound are retained, which they are (row 4, 52 B).

### 6.3 Minimum correction — corrected §7.3 row 4 wording

Replace the row's second cell with:

> "superblob structural index — 5 × 8-byte entries, each `(type, offset)` **only** (no length in the
> index); plus the 12-byte superblob header (`magic`, `length`, `count`); `12 + 5×8 = 52`"

and replace the "Why" cell with:

> "makes the projection reconstructible and every elision auditable. Each entry carries `(type, offset)`;
> per-blob lengths are **derived** from the following offset (last from the superblob `length` bound), or
> equivalently from the retained blob's own header. The index carries neither a length nor a magic: a
> **retained** blob's magic is read from the retained blob itself, while an **elided** blob's magic and
> declared length are not recoverable from the retained projection."

The original row's closing sentence ("The index carries each blob's offset and length but **not** its
internal magic…") is half-correct and must be replaced: it is right about the magic and wrong about the
length.

### 6.4 Second-hand agreement

CR3's `FX-7` reports the same `(type, offset)`-only layout and the same "length lives in the blob header"
attribution. This lane re-derived the layout and the five derived lengths from the bytes; the agreement
is convergent. No disagreement.

### 6.5 `A′` impact

**NONE.** The retained 52 index bytes are unchanged; only the description of their field structure and
the derivation of elided spans are corrected.

---

## 7. `MB-10` — stale repository size / file counts

### 7.1 Every mutable repository-wide count in the normative spec, located

`MEASURED` by scanning the frozen blob:

| # | Location | Line | Text | Class |
|---|---|---|---|---|
| 1 | §7.3 total row | 396 | "= 0.876 % of the **8,011,923** tracked bytes" | repository-wide byte total, presented as current |
| 2 | §7.3 total row | 396 | "zlib level 6 = 70,154 B" | projection-only, load-bearing, **KEEP** |
| 3 | §7.3 total row | 396 | "`MEASURED` by an independent revision lane for its 759-byte manifest" | projection-only, `NOT_OBSERVED` by this lane, keep-with-label |
| 4 | §7.3 total row 1–7 | 395 | "**264,342**" | projection-only, load-bearing, **KEEP** |
| 5 | §7.3 total row 1–7 | 395 | "≈ 69 KB compressed at zlib level 6; ≤ 0.9 % of tracked bytes" | the "0.9 %" is **repository-denominator-dependent** |
| 6 | §7.3 total incl. manifest | 396 | "**265,101**" | projection-only (arith. `264342+759`), keep |
| 7 | §7.3 closing prose | 406–409 | "The tracked-bytes denominator and the local-user-path occurrence count are measured at this base and recorded in the run ledger; the architecture authority's earlier figures were measured at its own base…" | **the cross-reference and the two stale figures** |
| 8 | §7.6 | 477–478 | "a local user-path substring is already present in the tracked tree at this base (**206** tracked files)" | repository-wide file count, presented as current |

There is **no other** repository-wide count in the frozen spec. The two figures CR3/CR4 flagged are
exactly `#1` and `#8`; `#5` shares their denominator defect and is added here.

### 7.2 The claim that these are "recorded in the run ledger" is false — `MEASURED`

`git grep -n -E '206|8,011,923|8,300,425|tracked files|tracked bytes' HEAD -- <revision ledger>` returns
**one** match: the ledger's own `MB-10` blocker row (L274) that *describes the defect*. Neither
`8,011,923` nor `206` appears as a recorded measurement. The spec's L407–409 cross-reference is
**dangling** in the frozen pair of artifacts, exactly as CR3's `PR-3`/CR4's `CR4-F6` report.

### 7.3 Current measured values at `head_sha = d6a3b108…` — `MEASURED`

| Quantity | This lane's measurement | CR3/CR4's figure (second-hand, different base) |
|---|---|---|
| tracked files (`git ls-tree -r HEAD --name-only \| wc -l`) | **`685`** | `680` at the freeze commit |
| tracked bytes (`git ls-tree -r -l HEAD \| awk '{s+=$4} END{print s}'`) | **`8429876`** | `8300425` at the freeze commit |
| files whose content contains the local-user-path class (`git grep -l -F <prefix> HEAD`) | **`211`** | `209` at the freeze commit |
| occurrences of that class (`git grep -o -F <prefix> HEAD \| wc -l`) | **`616`** | not reported |

**Reconciliation of the file-count delta (`MEASURED`, and a caution for the remediation turn).** The
certifiers' `680` and this lane's `685` are **five files apart at the same commit**, and the
certifiers' `209`/this lane's `211` are **two apart at the same commit**. Restricted to
`-- .` and computed through `git ls-tree`/`git grep` on the tracked tree, this lane cannot reproduce
`680`/`209`; a `680` reading is reproducible only under a different path set or a different counting
convention. The delta is immaterial to the disposition, and **is itself the argument**: a normative
design specification must not carry a repository-wide count whose value depends on counting convention
and on every subsequent commit. The remediation turn must therefore **not** substitute a new absolute
number for `206`/`8,011,923`.

For calibration, the same instrument reproduces the *historic* figures exactly: at
`edfbd67` (the declared spec-writing base) this lane measures `674` tracked files / `8011923` tracked
bytes, and at `01d4794` (the freeze commit) `680` / `8300425` — i.e. exactly CR3's figures. So the
certifiers measured a **real historical pair**; the spec's error is that it presents a
**pre-revision-base** pair as "at this base", and 8,011,923 was already stale by 288,502 bytes when the
spec froze.

### 7.4 Minimum correction — recommend DELETE

**(a) §7.3 L396 — delete the repository-denominator clause.** Minimum correction: replace
"= 0.876 % of the 8,011,923 tracked bytes" with "of the owner-authorized projection budget" **or simply
delete the percentage**, keeping the projection-local figures that *are* load-bearing:
`264342`, `265101`, `70154 B` (zlib level 6). A tracked-repository denominator is **not** part of the
evidence format; it is a point-in-time workspace statistic.

**(b) §7.3 L395 — the "0.9 %" clause.** Delete "≤ 0.9 % of tracked bytes" for the same reason, or
re-express it against the projection budget only. (For the record: against this lane's measured
`8429876` tracked bytes the same projection is `3.1358 %` uncompressed and `0.8322 %` at zlib level 6;
the frozen "≤ 0.9 %" is within a factor of ~3.8 of truth depending on which of the two figures it
means — an ambiguity the deletion removes.)

**(c) §7.3 L406–409 — delete the whole closing-measurement paragraph.** It is the dangling
cross-reference plus the two stale figures. Nothing in §6.2, §12.1, §13.2 or §14 consumes it.
Minimum correction: delete L406–409 entirely, or reduce to one sentence with **no** number:
"The projection's retained size is a property of the signed output, not of the repository."

**(d) §7.6 L477–478 — delete the `206` figure and keep the argument.** Minimum correction, exact
replacement:

> "`MEASURED`: the retained code region contains the absolute build path, and that path class is already
> present throughout the pre-existing tracked tree, so the projection introduces **no net-new exposure
> of that class**; the literal value is deliberately not transcribed here, and no repository-wide file
> count is asserted in this specification."

**(e) §7.6 — also correct the honesty of the class-level statement.** The net-new-exposure argument
currently rests only on the build-path class. It must additionally disclose that the embedded team
identifier was already inside every historical signed artifact of this pipeline (the §11.4 argument,
moved up or referenced), so the sentence is true for **both** classes the projection carries.

**(f) Where point-in-time repository statistics belong.** They belong in the **run ledger / audit** of
the turn that measured them, labelled with the exact commit and the exact command — never in the
normative design specification, which must remain true at every later commit.

### 7.5 Enumerated list of spec locations to change (for the remediation turn)

`MB-10` touches, at minimum: **§7.3 L390 (row 4), L395 (total row), L396 (total row + percentage),
L404–409 (closing prose), §7.6 L476–478.** If the turn also accepts `MB-8`/`MB-9`, row 4 and the closing
prose are edited once, not twice — the three blockers share lines L390 and L406–409 and must be fixed in
a single pass to avoid a third inconsistent state.

### 7.6 `A′` impact

**NONE.** No retained byte, member size, digest or predicate changes. Only repository-denominator
statistics and their dangling cross-reference are removed.

---

## 8. `MB-13` — local user paths in historical review memos

### 8.1 Scope clarification (the core of the correction)

The Generation-B evidence privacy guarantee applies to:

1. the **Generation-B evidence package** (`S13` / commit `E`) and the seal (`S9` / commit `B`);
2. the **formal specification** (this design spec and the C² rev-6 contract it defers to);
3. the **owner-ruling record** (the §9.1 authority path and the formal state surface);
4. **operational run artifacts** authored by the generation itself, including the tracked run ledger
   (§11.3 already puts the ledger inside the prohibition).

It does **not**, and must not purport to, apply retroactively to **historical review/audit documents**,
which are **preserved evidence**. Rewriting history to make an old memo match a new privacy rule destroys
the audit trail that proves the rule was adopted — the same reason §9 of the revision ledger corrects
historical false `PASS` records by a *superseding row* rather than by editing them.

### 8.2 Residual register — `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`

`MEASURED` at `head_sha = d6a3b108…` for the **revision-run artifacts** (the value itself not
transcribed; the class is matched by a literal path-prefix expression):

| Artifact class | Files with the class | Occurrences |
|---|---|---|
| **frozen design spec** | **`0`** | **`0`** |
| **revision run ledger** `…-spec-revision/ledger.md` | **`0`** | **`0`** |
| **revision closeout audit** `docs/audits/2026-09-20-…-revision-closeout.md` | **`0`** | **`0`** |
| **revision lane memos** (`lanes/`, 9 files) | **`3`** | **`6`** |
| — `LANE-B-owner-ruling-default-b1-allowlist.md` | 1 | 2 |
| — `LANE-C-build-output-seal-s8-privacy-projection.md` | 1 | 2 |
| — `CR4-privacy-vocabulary-completeness.md` | 1 | 2 |
| **whole tracked repository** | **`211`** | **`616`** |

Agreement with the certifier memos: CR4's `CR4-F7` names the ledger, `LANE-B` and `LANE-C`; this lane
**finds 0 in the ledger at my `HEAD`** because the parent already amended that occurrence at closeout
(recorded in the closeout §"Non-activity attestation" and the `MB-13` register row), and finds the
remaining exposure in `LANE-B` (2), `LANE-C` (2) and additionally in **`CR4` itself** (2 — the memo that
reports the finding cites the class). So the true residual set is **3 files / 6 occurrences**, not the
2 files the closeout names, and the frozen spec is **clean (0)**.

**Disposition — confirm `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`.** Minimum correction:

- Do **not** rewrite or delete any historical memo, including `CR4`'s. Record the three files and the
  exact occurrence count in the **remediated spec's §15.3 residual list** and in the remediation run
  ledger, as `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`, with the note that the class is a *local
  developer-environment path*, not a signing identity, an email, a personal name, or a team identifier.
- Do **not** claim §15.3 discloses them today: as frozen it discloses only *historical personal-value*
  occurrences. The correction is to name this class explicitly and to split the residual into
  `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` (this class) and `STRUCTURAL_BYTE_BOUND_RESIDUAL` (the team
  identifier inside the retained `CodeDirectory`, §MB-1).

### 8.3 The forward rule

In **every NEW or MODIFIED tracked file** of the remediation turn:

- write `<repo-root>` and `<user-home>` instead of any concrete local prefix;
- write `<TEAM-ID>` / `<CN>` / `<EMAIL>` placeholders rather than signing values;
- never quote the renderer's embedded home-directory literal, even inside a code fence;
- never restate a historical memo's concrete value "for completeness".

### 8.4 The mechanical scan to run over every new/modified file before committing

Declared expression (the remediation turn must paste this into its ledger as an executable check; the
value is expressed once, in the ledger, and never in the spec prose):

```
$ git diff --name-only --diff-filter=ACMR <remediation-base> HEAD \
  | xargs -I{} grep -n -E '<user-home-prefix>|<repo-root-absolute-prefix>|<team-id-and-CN-shape-classes>' {} \
  ; # expected: NO output; any hit is a pre-commit failure
```

Scope: **every added/modified file of the turn**, including the spec, the ledger, the lane memos and the
closeout audit. Complementary class scan (email / CN / personal-name / designated-requirement
expression): the repository's implemented secret scan matches **credential shapes only** (`MEASURED`,
§11.4 L792–795), so it is **not** an instrument for this class; the turn must either add the pattern or
record the class as a forward-compliance obligation, as the frozen text already does for the
personal-value class. This lane's own scan caught **4 occurrences of the local home prefix in this
memo's own first draft** (the preflight block, §1); they were replaced by `<user-home>` and the
post-fix scan returns `0` for the class, `0` for email shapes, `0` for CN expressions, and `0` for any
transcribed team-identifier value. That self-catch is recorded deliberately: it is a live demonstration
that the scan is the instrument that closes `MB-13`, and that the rule must be applied to the
remediation lane's own memo, not only to the spec.

### 8.5 Why this blocker closes by truthful scope + no new recurrence + durable disclosure

- **Truthful scope:** the guarantee is defined over the four surfaces in §8.1. A guarantee over
  *Generation-B evidence and the documents that govern it* is satisfiable, checkable and meaningful; a
  guarantee over *all history ever tracked* is neither, and no gate can enforce it.
- **No new recurrence:** the forward rule plus the pre-commit scan make the class non-recurring in the
  remediation turn and every later turn, which is the only part of the property that is under the
  design's control.
- **Durable disclosure:** the residual is recorded in the normative spec's residual list and in the run
  ledger, with an exact file set and count, so a reader cannot mistake it for solved — which is exactly
  what §15.3 exists to do.
- **History is not rewritten** because the historical memos are the evidence that the finding was found,
  disclosed, and scoped. Deleting them would be the `RC-D` "a record asserts completeness it lacks"
  class in reverse: it would make the artifact set *look* clean while destroying the proof of
  diligence. `MB-13` is therefore closed by **disclosure**, not by erasure — the same disposition the
  revision ledger already applies to historical false `PASS` records (§9 of that ledger).

### 8.6 `A′` impact

**NONE.** §8 changes residual disclosure and adds a pre-commit scan. No retained byte, member, digest,
predicate or branch changes.

---

## 9. Corrections that would ALTER A′ — flagged

Every correction in §3–§8 is a text/measurement correction. **Two candidate corrections that a
well-meaning reader might propose MUST be rejected**, because they would alter A′ or reproduce a failed
class:

| Rejected correction | Why it must be rejected | A′ effect |
|---|---|---|
| "Make the privacy claim true by **eliding the `CodeDirectory`** (or by eliding just its embedded strings) and retaining only its digest." | `sha256(CodeDirectory)` **is** the signing-time-stable identity (`P10`, `P11`, §7.5) and the only term that makes `S8`/B1 re-verifiable without `codesign` re-execution; §7.4 Class I explicitly requires the team identifier and bundle identifier to be re-readable from the retained `CodeDirectory`. Eliding it makes "re-derivable from `B`'s tree alone" false, breaks `V-28`/`N8` row 22, and removes the anti-substitution anchor. | **ALTERS A′** — destroys the identity pre-image |
| "Replace the false §7.6 sentence with a **new literal grep** (e.g. `git grep -c 'STANDING'`) so the removal is 'measured'." | Self-falsifying by construction (§4.5), revision-dependent, and it reproduces the `MB-7`/`MB-2` class a third time. | Text-only, but **reproduces a material blocker** |
| "Rewrite the three historical memos to hold `<repo-root>` placeholders." | Destroys preserved audit evidence; converts a disclosed residual into an *undisclosed* history edit; violates the repository's own "historical evidence is not edited" rule (revision ledger §9). | **ALTERS the evidence record** — must not be done |

---

## 10. `NOT_OBSERVED` register

- `V-27` (resolver/default-path runtime fixture), `V-28` (seal re-measurement fixture) — **not executed**;
  require the absent §13.2 Tier-1 capabilities.
- `V-15` per-hop `git diff --diff-filter=MDRT` emptiness for `S7..S9`, `S9..S13`, `S7..S13` — no
  generation and no commit `B` exist; `NOT_OBSERVED`.
- Commit `B`, `identity.json`, `S8`, `S10`, `S11`, `S12`, `S13`, `docs/gates/gate0/rulings/` — do not
  exist at this base.
- The 759-byte / 17-field `identity.json` and the `70154 B` zlib total (spec L396) — the manifest does
  not exist in the fixture; **not re-measurable** by this lane. (Arithmetic `264342 + 759 = 265101` is
  true; the 264,342-byte member sum is corroborated only by the individual member sizes, which this lane
  did verify, not by concatenation.)
- Code-slot 16/16 and special-slot `−1/−2/−3/−5/−7` recomputation: this lane did **not** re-execute the
  slot-hash recomputation (the fixture's `CodeDirectory` layout resisted this lane's struct parse and the
  independent code-slot scan found no 16-slot array under the assumed page size). `NOT_OBSERVED` by this
  lane. This lane **did** re-verify independently: the exact `CodeDirectory` length `892`, its
  `sha256` `7620baf7…`, the `LC_CODE_SIGNATURE` and superblob boundaries, the index layout, the presence
  of `sha256(Info.plist)` at byte `348` and `sha256(CodeResources)` at byte `284` **inside** the
  `CodeDirectory`, one 10-char team-id-shaped token at offset `145`, and one 56-char dotted
  identifier-shaped token at offset `88`. The slot-by-slot figures remain **second-hand from CR3**.
- CMS blob bytes, CMS `signingTime`, certificate chain, leaf common name, email address, designated-
  requirement expression — elided at seal time and absent from all retained bytes → `NOT_OBSERVED` by
  design; deliberately not transcribed.
- Team-identifier **value** and bundle-identifier **value** — observed only as **shape facts** (length,
  position, uppercase-alnum-ness, dotted-ness). Values not recorded here or anywhere in this memo.
- Whether the local-user-path class exists in **untracked** files — `NOT_OBSERVED` (tracked scans only).
- The certifiers' own instrument details for the `14`/`209`/`680` figures — not reproducible from this
  worktree; reconciled in §4.2 and §7.3 as counting-convention differences and labelled second-hand.
- `COORDINATOR_STATE.md` beyond its `GENERATION_SCOPED_ONLY`/`OD-1` absence — not read in full.

---

## 11. Minimum corrections — one line per item

| Blocker | Minimum correction | A′ |
|---|---|---|
| `MB-1` | Replace §7.6's "or team identifier" absolute with the minimization+disclosure sentence (§3.4a); reconcile §7.3 r4/r5, §7.4 Class I, §11.4 L779, §15.3, §2 `OD-C1`, §1.1 r9; downgrade `P-MB-16` to a disclosed-residual status | none |
| `MB-7` | Delete the literal `grep` from §2 L93 and ledger L43; add structural check `V-29` (no `STANDING` in any declared token set, predicate domain, or branch); never ship a replacement literal grep | none |
| `MB-8` | Replace "the superblob ends exactly at EOF" with: the `LC_CODE_SIGNATURE` **region** ends at EOF (`279856`); the superblob ends at `266640`; `13216` zero-pad bytes follow | none |
| `MB-9` | Rewrite §7.3 row 4: the index is 5 × 8-byte `(type, offset)` entries with **no** length and no magic; lengths derive from the following offset / superblob bound / the retained blob's own header | none |
| `MB-10` | Delete the repository-denominator statistics (L396 `8,011,923` and `0.876 %`, L395 `≤ 0.9 %`) and the whole dangling L406–409 paragraph; delete `206` from §7.6 while keeping the no-net-new-exposure argument; point-in-time stats belong in the ledger/audit, never in the normative spec | none |
| `MB-13` | Confirm `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`; **do not** rewrite any historical memo; record the measured set (3 files / 6 occurrences; spec `0`); state the forward `<repo-root>`/`<user-home>` rule; run the declared pre-commit class scan over every new/modified file | none |

---

## 12. Privacy-scope statement — draft for the remediated specification

The following single paragraph is the statement the remediated specification should carry. It is the
exact text to be quoted in the final report.

> **Privacy scope.** The privacy guarantee of this design is a **minimization guarantee over the
> Generation-B evidence surface**, not a claim of byte erasure. It binds four surfaces: the
> Generation-B evidence package and seal (`S13`, `S9`), this specification and the C² rev-6 contract it
> defers to, the owner-ruling record at the §9.1 authority path and in the formal state surface, and the
> operational run artifacts of the generation, including the tracked run ledger. Within those surfaces
> the retained projection and the seal are the closed set of bytes and digests required by a named
> predicate: no human-readable certificate common name, email address, personal name, or
> designated-requirement expression is retained in any declared, textual, or structured field; no
> standalone team-identifier field is retained for convenience; and the two personal-data-bearing
> signature components — the `Requirements` blob and the `CMS-Signature` blob — are elided with digests
> retained only as seal-time measurements, so later semantic inspection of those objects is unavailable
> by design. The guarantee does **not** assert the absence of the team identifier from the projection:
> the `CodeDirectory` is retained byte-exact because it is the signing-time-stable identity pre-image,
> and the team identifier is therefore **structurally embedded inside retained bytes**, disclosed as a
> standing residual rather than claimed absent, and not duplicated into any declared field. Historical
> review, audit and lane documents are **preserved evidence**, not part of this guarantee; concrete
> local developer-environment paths in them are recorded as a `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`, and
> from this revision forward every new or modified tracked document uses `<repo-root>` and `<user-home>`
> and no personal signing value, enforced by a mechanical pre-commit scan. The guarantee is therefore
> stated as what it is: retention is minimized to what a predicate consumes, redundant identity records
> are eliminated, what is structurally unavoidable is disclosed precisely, and what was historical is
> disclosed rather than rewritten.

---

## 13. Verdict

**`RC_COMPLETE`.**

- All six assigned groups (`MB-1`, `MB-7`, `MB-8`, `MB-9`, `MB-10`, `MB-13`) were re-derived from the
  frozen bytes and from measurement; none was accepted from reviewer wording.
- Every `MEASURED` figure in §3.2, §4.2, §5.1, §6.1, §7.3 and §8.2 was produced in this lane in this
  turn. Items taken from `CR3`/`CR4` are labelled second-hand; the one substantive disagreement
  (`MB-7` magnitude: **34 occurrences / 31 lines / 9 files** here vs `14` in CR3/CR4, explained by
  which memos existed at measurement time) and the `MB-10` counting delta (**685/8,429,876** here vs
  `680/8,300,425`) are both recorded with evidence.
- **No correction proposed here alters A′.** The three corrections that *would* alter it or reproduce a
  material blocker are explicitly rejected in §9.
- No canonical repository file was edited; exactly one file (this memo) was written.
