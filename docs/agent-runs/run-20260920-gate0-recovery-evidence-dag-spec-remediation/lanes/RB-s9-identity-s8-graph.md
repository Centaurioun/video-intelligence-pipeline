# RB — `S9` seal identity / exact-`S8` retention / graph-topology root-cause analysis

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-remediation`
**Lane:** `RB-s9-identity-s8-graph` · **Mode:** `REVIEW_ONLY` · **Reasoning:** `high`
**Scope:** `S9` seal identity home · exact-`S8` retention model · graph/identity/topology consistency · material
blockers `MB-5` and `MB-6`
**No nested delegation.** Exactly one file written (this memo).

---

## 1. Isolation preflight (verbatim values; two path values redacted by policy)

The preflight block is recorded value-for-value as issued. **The two absolute path values are rendered as
`<repo-root>` / `<repo-root>-lanes/RB`** because this lane's hard prohibition forbids transcribing a concrete
local username or home-directory prefix into any file it writes (the class of the revision run's own `MB-13`).
The redaction is a path-prefix substitution only: `repository_root` is the canonical
`video-intelligence-pipeline-gate0` checkout and `worktree_path` is its `-lanes/RB` git worktree; branch,
SHAs, write mode and the allowed-write path are byte-verbatim.

```
repository_root=<repo-root>
worktree_path=<repo-root>-lanes/RB
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-remediation/RB
base_sha=d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1
head_sha=d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/lanes/RB-s9-identity-s8-graph.md
```

`head_sha == base_sha`; the worktree is clean at start (`git status --porcelain` empty). All commands were run
with cwd `<repo-root>-lanes/RB`. The canonical worktree `<repo-root>` was touched **read-only** (fixture
inspection and python byte parsing only); nothing was written there. The memo path is the only tracked path
this lane writes. All paths below are relative to the worktree; `<repo-root>` and `<user-home>` replace the
absolute prefixes by policy.

## 2. Effective model / reasoning — VERIFIED from my own session descriptor

| Source | Observed |
|---|---|
| own DSH session descriptor `<user-home>/.dsh/sessions/<worktree-scope>/<session-id>/session.v3.jsonl.zstd`, `zstd -d -c … \| grep -o '"config":{[^}]*}'` | `{"provider":"deepseek-official","model":"deepseek-flash","reasoningEffort":"high","maxTokens":256000}` |
| `<user-home>/.dsh/settings.yaml` `agent-default-model` | `provider: deepseek-official`, `model: deepseek-flash`, `reasoningEffort: high` |
| runtime `DSH_SESSION_ID` | present, matches the descriptor directory name; `origin=subagent`, parent `session-b24e80aa-…` |

**Result: `deepseek-official` / `deepseek-flash` / reasoning `high` — CONFIRMED. No `MODEL_VERIFICATION_BLOCKED`.**
No personal value is transcribed anywhere in this memo.

## 3. Subject under review — verified independently from HEAD

```
$ git rev-parse HEAD                                  -> d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1
$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
                                                      -> 1c0bc3e95ceee06935f35fae407ea01389ca9550
$ shasum -a 256 <same path>                           -> 37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43
$ wc -l <same path>                                   -> 1099
```

All three identifiers MATCH the contract. The spec was read in full (all 1099 lines), together with the
revision closeout, the revision ledger, `CR1`…`CR4`, and the architecture authority. **All findings below are
re-derived from the frozen bytes and the preserved local fixture, not from reviewer wording.** Where a
certifier memo disagrees with my measurement, §9 says so with evidence.

## 4. Method — exact commands and regexes

```bash
S=docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md

# node rows (S3.1)              awk 'NR>=109 && NR<=124' $S | grep -c '^| `S'
# stage rows (S4.1)             awk 'NR>=162 && NR<=173' $S | grep -c '^| \*\*N'
# sub-stage rows (S4.2)         awk 'NR>=181 && NR<=188' $S | grep -c '^| `N'
# edge rows (S4.4)              awk 'NR>=212 && NR<=252' $S | grep -c '^| [0-9]'
# non-edge rows (S4.5)          awk 'NR>=261 && NR<=269' $S | grep -c '^| [0-9]'
# predicate rows (S6.2)         awk 'NR>=313 && NR<=340' $S | grep -c '^| \*\*P'
# failure-code rows (S12.1)     awk 'NR>=814 && NR<=848' $S | grep -c '^| `'
# N8 gate rows (S13.2)          awk 'NR>=886 && NR<=910' $S | grep -c '^| [0-9]'
# verification rows (S14)       awk 'NR>=984 && NR<=1011' $S | grep -c '^| V-'
# dependency glyph census       grep -n '⟸' $S
# identity-home census          grep -n "tree\b.*SHA\|member blob id\|own SHA\|recorded in the seal\|seal manifest" $S
# transform census              grep -n "NON_LOAD_BEARING\|re-deriv\|from the retained payload\|transformation" $S
# codes bearing a digit         awk 'NR>=814&&NR<=848' $S | grep -o '^| `[A-Z0-9_]*`' | grep '[0-9]'
```

Python (inline, read-only, no file written) parsed the §4.3 rank map, re-validated every §4.4 row
(`CONSUMER_RANK > CONSUMED_RANK`, declared rank cells vs §4.3, self-edge, duplicate ordered pair), enumerated
all `C(n,2)` equal-rank pairs against §4.5, and closed §6.2↔§12.1↔§13.2. The fixture was parsed with
`struct`/`hashlib`/`plistlib` over the Mach-O `LC_CODE_SIGNATURE` superblob (`0xfade0cc0`); no `codesign`,
`swift build`, signing, probe or network call was made.

## 5. `MB-5` — seal self-identity and the hash fixed point (re-derived)

### 5.1 Every sentence that assigns `B`'s tree SHA / member blob ids / `B`'s own SHA to a home

| # | Location | Frozen text (abridged, verbatim wording) | Home assigned |
|---|---|---|---|
| H1 | §3.1 `S9` row, L118 | "commit `B`'s SHA and the CodeDirectory identity class **recorded in the seal** (§7.5)" | `B`'s **commit** SHA → inside `B`'s tree |
| H2 | §5 `I-3`, L286–287 | "because a commit SHA is not a pure content digest, **the seal manifest records `B`'s tree SHA and every member blob id**" | `B`'s **tree** SHA + all member blob ids → inside `B`'s tree |
| H3 | §7.5 "`S9` has two identity layers", L465–466 | "the **seal's manifest also records `B`'s tree SHA and every member blob id**" | same as H2 |
| H4 | §3.1 digest-homes paragraph, L126–129 | "**No path inside `S7`'s tree records `S7`'s own SHA**, and **no path inside `B`'s tree records `B`'s own SHA**: such an artifact would have to contain the hash of the commit containing it, which has no fixed point. Their commit identities are recorded forward only, in `S10` and in the tracked run ledger." | the **correct** rule, and the **correct** forward home |
| H5 | §7.3 row 8, L394 | "`identity.json` — … the CodeDirectory identity class, `codeLimit`, page size, the slot digests, the elided-blob digests, the bundle identifier and the projection path list" | the seal manifest's **declared field list — omits** tree SHA and blob ids |
| H6 | §3.1 `S7` row, L117 | "its own commit SHA, assigned by the container; **no path inside its tree records it**" | the same correct rule as H4, applied to `S7` |

**H4 and H6 state the rule; H1, H2 and H3 violate it; H5 shows the manifest's own field list does not contain
the values H2/H3 say it carries.** This is an internal contradiction inside one document, and `H6`'s asymmetry
with `H1` (same table, adjacent rows, opposite discipline) is decisive.

### 5.2 The fixed-point argument (mechanical)

Let `I` be the bytes of `identity.json`, committed at projection path `p` inside `B`'s tree. Let
`h` be the Git blob hash and `g` the Git tree hashing function over the sorted entry list.

- `blob_id(I) = h(I)`.
- `tree_sha(B) = g(…, (mode, p, blob_id(I)), …) = g(…, h(I), …)`.
- `commit_sha(B) = k(tree_sha(B), parent(B), author, committer, message)`.

**(a) `B`'s tree SHA inside `B`'s tree — unrepresentable.** Every path inside `B`'s tree is, by definition, an
entry of the tree whose SHA is being recorded. If `I` contains the literal `tree_sha(B)`, then
`tree_sha(B) = g(…, h(I(tree_sha(B))), …)`: the value is a fixed point of a function built from a
cryptographic hash. It is computable only by inverting `h` or by a `2^160` search. There is no exclusion trick:
`identity.json` is a declared member of the projection (§7.3 row 8), committed flat under the
generation-scoped directory, so it is always inside the tree it would have to describe.

**(b) `B`'s commit SHA inside `B`'s tree — unrepresentable**, for the same reason one level up: `I` would
contain `k(tree_sha(I), …)`, again a fixed point. H4 already says exactly this.

**(c) "every member blob id" — partially unrepresentable.** The blob ids of projection members 1–7 (retained
byte-exact, §7.3 rows 1–7) are computable **before** `identity.json` is finalised. The **aggregate** list
"every member blob id" includes `blob_id(identity.json) = h(I)`, which is a self-reference: `I ⊇ h(I)`. So the
quantifier in H2/H3 cannot be satisfied as written.

### 5.3 Which values are computable when

| Known BEFORE `B` exists | Known ONLY AFTER `B` exists |
|---|---|
| the CodeDirectory identity class and `sha256(CodeDirectory)`; `codeLimit`; page size; the code-slot and special-slot digest sets; the elided-blob (`Requirements`, `CMS`) digests; the bundle identifier; the projection path list; the member blob ids of members 1–7 | `B`'s **commit** SHA; `B`'s **tree** SHA; `blob_id(identity.json)` itself; any aggregate member-blob-id list that includes `identity.json` |

### 5.4 Minimum correction — reuse `S10` (already a later, graph-declared home)

**A lawful later artifact already exists and already carries `B`'s commit SHA: `S10**
`RESULT_MANIFEST` (rank 8, "post-build digest home; created **last**; self-excluding"), which is already the
`CONSUMER` of §4.4 **row 29 `S10 ⟸ S9 NAMES_COMMIT`**, and to which H4 already assigns forward-only
recording. The correction is therefore a **relocation of text**, not a new artifact, node, edge, rank,
predicate or code.

**Minimum edit set `MB-5-FIX` (all local text; reuses `S10`):**

| Edit | Location | Change |
|---|---|---|
| `R1` | §3.1 `S9` row, L118 (identity/digest-home cell) | Replace "commit `B`'s SHA and the CodeDirectory identity class recorded in the seal (§7.5)" with: "the CodeDirectory identity class, the slot digests and the elided-blob digests recorded in its `identity.json`; **`B`'s commit SHA and tree SHA are recorded forward in `S10`** and in the tracked run ledger — never inside `B`'s tree (§7.5, §4.4 row 29)". |
| `R2` | §5 `I-3`, L286–287 | Replace "the seal manifest records `B`'s tree SHA and every member blob id" with "**`S10` records `B`'s commit SHA, `B`'s tree SHA and the projection member blob ids** (forward, rank `8 > 4`)". |
| `R3` | §7.5 identity-layers paragraph, L465–466 | Same replacement as `R2`; keep the following sentence intact ("The **CMS blob digest is not signing-time stable** …"). |
| `R4` | §7.3 row 8, L394 | Add the explicit self-exclusion clause: "`identity.json` records **no value that depends on its own bytes** — not `B`'s commit SHA, not `B`'s tree SHA, and not its own blob id; the member blob ids it may carry are only those of members 1–7." |
| `R5` | §3.1 digest-homes paragraph, L128–129 | Extend "Their commit identities are recorded forward only, in `S10` and in the tracked run ledger" to "…including `B`'s tree SHA and the projection member blob ids". (H4 becomes the normative anchor the other three sentences point at.) |
| `R6` | §8.4 `COMMIT_OBJECT_REFERENCE` arm (c), L522 | Extend the resolution mechanism to cover the **tree-object** identity: "`git cat-file -e <sha>^{commit}` … and, under the same arm, the tree-object identity that commit resolves to (`git cat-file -p <sha>^{tree}`)". Without this, the relocated tree SHA is a **declared reference with no §8.4 arm**, which would fail `P22` — the relocation must bring its reference class with it. A fifth reference class is **not** required and must not be added. |
| `R7` | `P20` text, L334 (and, for symmetry, `V-15` L998 / `V-17` L1000) | Extend `P20` from "`S11 ≺ S12 ≺ S10`; `S10` excludes itself and `S13`'s commit SHA" to "…; `S10` excludes itself and `S13`'s commit SHA, and records `B`'s commit SHA, `B`'s tree SHA and the projection member blob ids". Content extension of an **existing** predicate under the **existing** code `RESULT_MANIFEST_NOT_FINAL` — no new predicate, code or count. |
| `R8` | `V-13` text, L996 | Extend from "exactly one creating stage, one owner and ≥1 named consumer" to "…and every `Identity / digest home` cell maps to a listed §4.4 row, or to the digest-homes paragraph for the commit/tree identities". See §7 finding `G-3`. |

**Projection-member blob ids resolve under §8.4 arm (a)**: the members are paths present in `S13`'s tree, and
`identity.json` (row 8) records the projection path list, so the name→path mapping exists. No new arm needed.

**If instead the claim is deleted entirely (alternative `MB-5-DELETE`):** delete the tree-SHA/blob-id clause in
`R2`/`R3` and the "commit `B`'s SHA" half of `R1`; then `R6`/`R7`/`R8` are unnecessary and nothing else changes.
**What is lost:** the seal loses its self-contained content-identity statement. `B`'s tree SHA and the member
blob ids remain *derivable* — `git cat-file -p B` yields the tree SHA and `git ls-tree -r B` yields every blob
id — and `P10` already requires the subject be resolved from the object database, so the loss is small and
recoverable. But §7.5's stated rationale ("because a commit SHA is not a pure content digest") then has no
realised artifact, and a recorded content identity no longer exists to compare against the retained bytes
without first trusting the commit object's own metadata. **Recommendation: relocate (`MB-5-FIX`), not delete**
— relocation preserves the stated intent at zero structural cost.

**A′ impact: NONE.** A′ (privacy-reduced, content-addressed, CodeDirectory-anchored sealed build-output
snapshot, absorbed by `S9`) is untouched: the projection's membership, its privacy reduction, its content
addressing and the CodeDirectory identity anchor are all unchanged. Only the *home of a forward reference*
moves from an impossible location to an already-declared one.

## 6. `MB-6` — payload → `S8` transform (re-derived)

### 6.1 Every normative location that makes the exact byte transformation load-bearing

| # | Location | Frozen text (abridged) | Effect |
|---|---|---|---|
| T1 | §7.4 `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` row, L424 | "…`parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`; **the re-derivation of `S8` from the retained payload**; …" | makes the transform a **Class I independently re-verifiable** member |
| T2 | §7.5 `S8_VERIFIER_EXTRACTION_BYTES` definition, L433–438 | "…defined byte-operationally … the whitespace-stripped `<?xml`…`</plist>` slice plus **one** trailing newline, **derived at `N5` from the retained payload re-read from commit `B`'s tree**" | makes the transform **definitional** for `S8`'s bytes |
| T3 | §13.2 `N8` row 22, L909 | machine check: "…and **re-derive `S8` from the retained payload**"; expected: "every re-derivable member matches with no `codesign` re-execution" | makes the transform a **Generation-B gate prerequisite** |
| T4 | §13.2 prose, L880–884 and L912–915 | "**`GENERATION B MUST NOT EXECUTE` until every row exists and verifies**"; each row is "evaluated by a **named command with an expected result**"; "`P26`'s gate-coverage clause is what makes this table complete" | incorporates row 22 into the hard gate |
| T5 | §14 `V-28`, L1011 | "from `B`'s tree alone, **re-derive every `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` member** \| byte-equality with no `codesign`" | by T1, `V-28` requires the transform byte-exactly |
| T6 | §7.5 `NON_LOAD_BEARING`, L445–452 | "classified `NON_LOAD_BEARING`: it **must not** be constitutive of B1 unless a later revision freezes the algorithm and demonstrates it on a second independent fixture" | **the contradiction** |
| T7 | §15.3 residual, L1062–1063 | "the §7.5 extra non-load-bearing transformation, which remains `NON_LOAD_BEARING` until a second fixture is demonstrated" | **restates the contradiction** |

### 6.2 The contradiction, sharpened by measurement

T6/T7 classify the transform `NON_LOAD_BEARING`; T1–T5 make it load-bearing. My re-derivation against the
preserved fixture shows the defect is **worse than a mislabel: the load-bearing definition is itself
incomplete.**

Measured (read-only, fixture `<repo-root>/.stage-b-build/StageBSandboxRunner.app`):

```
superblob 0xfade0cc0 len 7248 count 5; index 52 B = 12 + 5×8
CodeDirectory 892 B  sha256 = 7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc  == spec L460
Entitlements blob 811 B (8-byte header + 803-byte payload)
payload sha256 = 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1  == spec L432 head
payload == standalone rendered entitlement file (byte-identical): True
slot -1 == sha256(Info.plist) True ; slot -3 == sha256(CodeResources) True
slot -2 == sha256(Requirements blob) True ; slot -7 == sha256(DER blob) True
slot -5 == sha256(811-byte Entitlements BLOB) True
slot -5 == sha256(803-byte payload)               FALSE   <-- see 6.4
parsed(S8) == parsed(payload): True ; key count 3 == PERMITTED_ENTITLEMENT_KEYS
capture slice [<?xml…</plist>] = 767 B, already https DTD, 0 inter-tag whitespace runs
S8 = slice + 1 newline = 768 B, sha256 = c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  == B1 constant
transform(payload) == S8 byte-exact: True   (http→https, collapse `>\s+<`, rstrip, +newline)
```

The last line confirms the transformation exists and reproduces the constant **from the retained payload**.
But the algorithm that does so lives **only in the sentence that is classified `NON_LOAD_BEARING`**. The
definitional derivation of T2 names only *whitespace stripping*:

```
collapse-only(payload) + newline  =  767 B, sha256 = 5427f0637ed39aa2bd5f95e6917da74ae24fff16c4a9176c791cd9651d6f6545
                                       != 768 B / c6e5d058…
```

The DTD-URL scheme rewrite (`http://` → `https://`) is a **necessary, non-whitespace step** and appears nowhere
in the load-bearing definition. Hence, as written, even the load-bearing reading of `S8`'s derivation has **no
frozen algorithm that reproduces the B1 constant from the retained payload**. `N8` row 22 and `V-28` would
fail closed on an honest bundle, which is precisely the outcome §7.5's own risk note warns about
("a `codesign` serialisation change would otherwise break an honest bundle").

### 6.3 Evaluation of the three options against the required end state

Required end state: exact `S8` bytes retained; B1 evaluates exact `sha256(S8)`; the embedded payload is
retained/bound by the CodeDirectory slot; `parsed(S8) == parsed(payload)`; the payload→`S8` exact byte
transformation is **optional/extra evidence only**, **not required by `N8`**, **not required for later B1
remeasurement**, **not a Generation-B gate**.

| Option | Verdict |
|---|---|
| **(i) Reclassify as load-bearing and freeze the algorithm** | **REJECT.** Directly violates the required end state: the transform would remain a required `N8` row and a required part of `V-28`, and later B1 remeasurement would depend on a property-list serialisation artefact rather than on the retained bytes. It also requires the algorithm to be frozen on **one** fixture, which §7.5 itself declines to do. Option (i) is what `CR3`'s framing implies ("it is load-bearing and unfrozen"); it is the wrong remedy for the required end state (§9.1). |
| **(ii) Make exact `S8` bytes the retained/bound object; demote the transform to optional extra evidence** | **ACCEPT — recommended.** `S8` is already produced at `N5` and already "retained in `S13`'s tree" (§7.5 L437–438, §3.1 `S8` row L119); B1 is already `sha256(S8)` (§9.7 L696–697, `P11` L325); the payload is already retained byte-exact and bound via slot −5 (§7.3 row 6, L442–443). Only the *load-bearing claims about the transform* must be removed. Edits are local and change no table. |
| **(iii) Remove the transform entirely** | **ACCEPTABLE but not preferred.** It satisfies the end state but discards the recorded `MATCHED`/`MEASURED` extra evidence and forces deletion of the §15.3 residual entry. The end state says the transform should be kept as **optional/extra** evidence, so (ii) is preferred: demote, do not delete. |

### 6.4 Minimum edit set `MB-6-FIX` (option ii) and every downstream sentence that must change

| Edit | Location | Change |
|---|---|---|
| `S1` | §7.4 Class I row, L424 | **Delete** "the re-derivation of `S8` **from the retained payload**". **Keep** `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)` and "B1, re-evaluated over the `S8` bytes **retained in `S13`'s tree**". |
| `S2` | §7.5 `S8` definition, L433–438 | Replace "derived at `N5` from the retained payload re-read from commit `B`'s tree" with "**captured at `N5` by the verifier's operational `codesign -d --entitlements :-` extraction and retained byte-exact in `S13`'s tree**". Keep "defined byte-operationally and independently of how the capture was redirected" as the description of the *capture*, not of a payload→`S8` function. |
| `S3` | §7.5 binding part (2), L442–443 | Restate the binding precisely (measured): "`sha256(EMBEDDED_ENTITLEMENTS_BLOB)` equals the retained `CodeDirectory` special slot `-5` (811-byte blob), and `EMBEDDED_ENTITLEMENT_PAYLOAD = blob[8:]`". The slot pre-image is the **blob**; as written the sentence asserts a payload→slot identity that measurement falsifies. |
| `S4` | §7.5 extra-check paragraph, L445–452 | Keep the paragraph and the `MATCHED`/`MEASURED`-on-one-fixture record, but restate the classification as **"`OPTIONAL_EXTRA_EVIDENCE`: not required to produce, verify or re-verify `S8` or B1, and not constitutive of B1"**. Remove "must not be constitutive of B1 **unless a later revision freezes the algorithm** …" (that conditional is what makes it latently load-bearing). |
| `S5` | §13.2 `N8` row 22, L909 | Replace machine check "…and re-derive `S8` from the retained payload" with "…**re-read the retained `S8` bytes and re-evaluate B1 over them**"; expected stays "every re-derivable member matches with no `codesign` re-execution". **Row 22 is kept** (it remains a legitimate prerequisite), so the 23-row count and `P26`'s 26/26 coverage are unchanged. |
| `S6` | §14 `V-28`, L1011 | Drop the "re-derive every Class I member" over-reading caused by `T1`: restate Method as "from `B`'s tree alone, recompute member digests, the CodeDirectory identity, the code slots, the special slots −1/−3/−5/−7, re-read the retained `S8` bytes and re-evaluate B1 over them, and check `parsed(S8) == parsed(payload)`"; Expected stays "byte-equality with no `codesign`". |
| `S7` | §15.3 residual, L1062–1063 | Replace "remains `NON_LOAD_BEARING` until a second fixture is demonstrated" with "remains **optional extra evidence** (`OPTIONAL_EXTRA_EVIDENCE`), never required by `N8` or for later B1 remeasurement". |
| `S8` | `I-9` / `P10` / `V-17` (L293, L324, L1000) — **one-clause clarification** | The end state's demotion means `S8`'s initial bytes come from the verifier's extraction at `N5` over the produced bundle at the verifier-constructed sealed destination, not from `B`'s tree. Add to `P10`/`I-9`: "the extraction's subject is the **verifier-constructed sealed destination** (never a caller-supplied or producer-authored path); the retained measurement and **every remeasurement** subject is commit `B`." This preserves `P10`'s actual intent (no caller/producer election) while removing the literal tension with "commit `B` alone". This is the only one of the `MB-6` edits that touches a security-invariant sentence. |

**Table closure under `MB-6-FIX`:** no node, no edge, no rank, no predicate, no failure code and no check
**count** changes. `N8` keeps 23 rows; `§14` keeps 28 rows; `P26` keeps 26/26 coverage; `§12.1` keeps 33 codes.
Only cell **text** in `§7.4`, `§7.5`, `§13.2`, `§14`, `§15.3` changes.

**Rejected non-minimum variant — make `S8` a member of `B`.** Recording `S8` inside the seal would keep
`P10`/`I-9` literally intact, but it adds a projection member (changing §7.3's declared member set and totals),
requires a new §4.4 edge (`S9 CONTAINS_BYTES S8`, and possibly a digest edge), and changes the declared
38-row edge count and §3.2 counts — violating §16's "must not add a node, a stage, a rank, a predicate or a
failure code without naming what it replaces". **Reject as non-minimum; flagged as edge-adding.**

**A′ impact: NONE.** The retained projection, the content-addressed seal, the CodeDirectory anchor and the
exact-`S8`/B1 model are unchanged; the correction removes claims that `S8` must be *reconstructible* from the
payload, which A′ never required.

## 7. `S9` self-reference check, and graph/topology re-derivation

### 7.1 Self-reference (scope item 3)

| Value | May any path inside `B`'s tree contain it? | Where the spec asserts it today |
|---|---|---|
| `B`'s own **commit** SHA | **NO** — fixed point (§5.2b) | §3.1 `S9` row (H1) — **violation** |
| `B`'s own **tree** SHA | **NO** — fixed point (§5.2a); every path in `B`'s tree is an entry of that tree | §5 `I-3` (H2), §7.5 (H3) — **violation** |
| the blob ids of members 1–7 | **YES** — computable before `B` exists | not asserted (H5's field list omits them) |
| `identity.json`'s own blob id (or an aggregate list including it) | **NO** — self-reference `I ⊇ h(I)` | "every member blob id" (H2/H3) — **violation** |
| `S9`'s rank/`identity.json`'s declared field set (CodeDirectory identity class, `codeLimit`, page size, slot digests, elided-blob digests, bundle identifier, projection path list) | **YES** — all pre-computable | §7.3 row 8 — correct |

**What the Git object itself supplies.** The object database computes and stores `B`'s commit SHA as a pure
function of the commit object's bytes (tree SHA, parent SHA, author/committer identity and time, message), the
tree SHA as a pure function of the sorted `(mode, name, blob id)` entry list, and each entry's blob id as a pure
function of that blob's bytes. Git objects are **content-addressed, not self-describing**: identity is
*derivable from* the resolved object, never *stored inside* it. `§3.1`'s digest-homes paragraph (H4) already
states this correctly for `B`; the correction is to make H1/H2/H3 obey H4.

### 7.2 Exact measured graph numbers

| Quantity | §3.2 declares | Cell `Checkable as` | **Measured (this lane)** | Verdict |
|---|---|---|---|---|
| §3.1 node rows | 14 | count §3.1 rows | **14** (`S0`…`S13`, unique) | MATCH |
| Always-present nodes | 12 | §3.2 | **12** (`S5`, `S6` conditional) | MATCH |
| §4.1 stages | 9 | count §4.1 rows | **9** (`N0`…`N8`) | MATCH |
| §4.2 sub-stages | 5 | count §4.2 rows | **5** (`N4a`,`N4b`,`N6a`,`N6b`,`N6c`) | MATCH |
| §4.3 rank groups | 10 | §4.3 | **10** (ranks 0…9) | MATCH |
| §4.4 dependency edges | 38 | count §4.4 rows | **38**, 38 distinct ordered pairs, 0 duplicates | MATCH |
| §4.5 declared non-edges | 7 | count §4.5 rows | **7** | MATCH |
| §6.2 predicates | 26 | count §6.2 rows | **26** (`P1`…`P26`) | MATCH |
| §12.1 failure codes | 33 | count §12.1 rows | **33** | MATCH |
| §5 invariants | 12 | §5 | **12** (`I-1`…`I-12`) | MATCH |
| §14 verification checks | 28 | §14 | **28** (`V-1`…`V-28`) | MATCH |
| §13.2 `N8` rows | 23 (§1.1 L47) | count §13.2 rows | **23** | MATCH |

`§4.3` rank map exactly as written: `0:{S0,S5}`, `1:{S1,S3,S4,S6}`, `2:{S2}`, `3:{S7}`, `4:{S9}`, `5:{S8}`,
`6:{S11}`, `7:{S12}`, `8:{S10}`, `9:{S13}`.

**`§4.4` validation (all 38 rows):** `CONSUMER_RANK > CONSUMED_RANK` — **0 violations**; declared
`CONSUMER_RANK`/`CONSUMED_RANK` cells vs §4.3 — **0 disagreements**; self-edges (`CONSUMER == CONSUMED`) —
**0**; future edges — **0**; duplicate ordered pairs — **0**; every `CHECK` cell `PASS` or `PASS (conditional)`
(rows 17, 23, 27 conditional) — **0 exceptions**.

**`§4.5` completeness:** equal-rank unordered pairs = `C(2,2)+C(4,2) = 1+6 = 7`; declared rows = 7;
`missing = []`, `extra = []`; **0** declared non-edges are edges in §4.4; **0** same-rank edges in §4.4.

**Topology:** `parent(S9) = S7` — §4.4 row 9 (`S9 ⟸ S7 PARENT_OF`), `P9` L323, §8.6 L545;
`parent(S13) = S9` — §4.4 row 34 (`S13 ⟸ S9 PARENT_OF`), §8.6 L545, §4.1 `N7` L171, `V-15` L998.
**The three additive hops are stated**: `S7..S9`, `S9..S13` and `S7..S13` at `I-3` L285–286, `P24` L338,
§8.6 L546, `V-15` L998, `N8` row 21 L908 — including the `S9`-modification-restored-in-`S13` case
(`I-3` L286–287) and "at either hop" (§8.6 L546).

**Closure:** §6.2→§12.1 — 0 undefined failure tokens; §12.1→§6.2 — 0 orphan codes; §12.1 `Reachable because` —
0 empty; §13.2 predicate coverage — **26/26 named, 0 unguarded**; exactly **one** `N8` row (row 22) names no
predicate, and under `MB-6-FIX` that row remains and still needs no predicate. §14 classes: 23
`DOCUMENT_CHECK`, 1 `DOCUMENT_CHECK` (over the ledger), 3 `MACHINE_REQUIRES_TIER1`, 1
`MACHINE_AVAILABLE_NOW` = 28.

### 7.3 Graph/consistency findings beyond `MB-5`/`MB-6`

| ID | Finding | Class |
|---|---|---|
| `G-1` | **`MB-2` reproduced.** `V-8` L991 expects **27** §6.2 rows where **26** exist; `V-9` L992 expects **34** §12.1 rows where **33** exist. Both contradict §3.2 L151–152 (`26`, `33`) and §16 L1080–1081, and both are `DOCUMENT_CHECK` rows whose Method cannot produce their Expected — falsifying `V-23`'s "zero violations" (L1006). Minimum correction: `27 → 26`, `34 → 33`. No table changes. | MATERIAL (`MB-2`) |
| `G-2` | **`MB-9` reproduced.** §7.3 row 4 L390 states the retained superblob index carries "type, offset **and length** for each of the 5 indexed blobs". Measured: the index is 5 × 8-byte `(type, offset)` entries = 52 B (`12 + 5×8`); **length lives in each blob's own header** (offset +4), not in the index. Minimum correction: "type and offset for each of the 5 indexed blobs; each blob's length is read from its own header (or from the next member's offset / the superblob's declared length for the final member)". The "every elision auditable" conclusion survives (consecutive offsets give the elided lengths). | MATERIAL (`MB-9`) |
| `G-3` | **§3.1's `Identity / digest home` column is not mechanically closed against §4.4.** `CR1-30` asserts "every §3.1 identity/digest-home cell maps to a listed §4.4 edge"; the `S9` row's cell (`B`'s SHA "recorded in the seal") maps to **no** §4.4 row — the only edges touching `S9` are rows 9 (`S9 ⟸ S7`), 10 (`S9 ⟸ S2`), 11 (`S8 ⟸ S9`), 20 (`S11 ⟸ S9`), 29 (`S10 ⟸ S9`), 34 (`S13 ⟸ S9`), none of which has `S9` as consumer of "its own commit SHA". `MB-5` lives exactly in this unchecked gap. Minimum correction: extend `V-13` (`R8`) — **no new `V` row**, so the 28-check count is unchanged. | NON_BLOCKING (enabling defect; `MB-5` is its material instance) |
| `G-4` | **`MB-8` reproduced.** §7.3 L406 "the superblob ends exactly at EOF" is false: superblob declared length 7248; `LC_CODE_SIGNATURE` region is 20464 B (codeLimit 259392 → EOF 279856); **13,216 trailing bytes, all zero**. The *signature region* ends at EOF, not the superblob. Minimum correction: "the signature region `[codeLimit, EOF)` ends exactly at EOF; the superblob's declared length is 7,248 B and the remaining 13,216 B to EOF are zero padding". Does not change the retained set. | MATERIAL (`MB-8`) |
| `G-5` | §6.1 L306 says `MACHINE_AVAILABLE_NOW` "has **no members**"; §14 `V-26` L1009 is labelled `MACHINE_AVAILABLE_NOW` with all four subject files present today. `V-22` L1005 scopes its "no row is `MACHINE_AVAILABLE_NOW`" clause to §6.2 rows, so it does not catch this. Minimum correction: qualify §6.1 to "no **predicate** in §6.2 is `MACHINE_AVAILABLE_NOW`; `V-26` is the one **check** that is". (Confirmed as `CR3`'s `TH-2`.) | NON_BLOCKING |
| `G-6` | `V-9`'s note "(one code contains digits)" is **accurate**: `GENERATION_B_TIER1_GATE_UNMET` contains the digit `1`. | see §9.2 |
| `G-7` | §7.5 binding sentence L442–443 assigns the payload to special slot −5; measured, the slot pre-image is the **811-byte blob** (`payload = blob[8:]`). `CR3`'s `S8-5` records this as "transitively true"; the spec sentence should say so explicitly. Folded into `MB-6-FIX`/`S3`. | NON_BLOCKING (precision) |

### 7.4 Rank/edge-table closure under the fixes (scope item 5)

| Fix | New node | New edge | New/renumbered rank | New predicate/code | Check-count change | Tables still close |
|---|---|---|---|---|---|---|
| `MB-5-FIX` (relocate to `S10`) | no | no (row 29 already `S10 ⟸ S9 NAMES_COMMIT`) | no | no | no (text-only extensions to `P20`, `V-13`; `§8.4` arm (c)) | **YES** |
| `MB-5-DELETE` (remove the claim) | no | no | no | no | no | **YES** |
| `MB-6-FIX` (option ii) | no | no | no | no | no (`N8` stays 23 rows, `§14` stays 28) | **YES** |
| `S8` as a member of `B` (**rejected**) | no | **YES** (`S9 CONTAINS_BYTES S8`) | no | no | no | **NO** — changes the declared 38-row edge count, §7.3 member set/totals and §3.2 counts; violates §16 L1090–1091 |

**Result: neither recommended fix creates a node, an edge, a rank, a predicate or a failure code, and both
leave every closure table closing at its declared count (14/12/9/5/10/38/7/26/33/12/28/23).** The only
consumers of the relocated `MB-5` values are `S10` (already edge 29) and the tracked run ledger (already
named in H4). The only table cells that change are text cells in §7.3, §7.4, §7.5, §13.2, §14, §15.3, §5 and
§8.4.

### 7.5 Referenced-evidence check (scope item 6)

`§4.4` **is** genuinely the sole graph of record: L208–210 declares it ("the sole graph of record"; "No
dependency may be inferred from prose; no dependency exists that is not listed here"). The dependency glyph
`⟸` appears at only five lines — L39 (revision-1 history), L189 (§4.2 prose restating `S2 ⟸ S1`), L200 (the
notation law), L258 (`I-2`'s independence statement) and L292 (`I-7`'s restatement) — and **every prose use
restates §4.4 row 1**; §11.2 L751–752 also cites "§4.4 row 1" explicitly. **No normative dependency is
inferable only from prose.** The one non-§4.4 normative binding surface is §3.1's `Identity / digest home`
column plus the digest-homes paragraph — a *home* declaration surface, not a dependency graph — and finding
`G-3` shows it is not mechanically closed by any check. `§4.4` alone therefore does not, by itself, guarantee
that every identity claim has a representable home; `V-13`'s extension (`R8`) closes that gap.

## 8. Minimum-correction summary, with A′ impact

| # | Finding | Minimum correction | Artifacts touched | Alters A′? |
|---|---|---|---|---|
| 1 | `MB-5` unrealizable identity home (H1/H2/H3 vs H4/H5/H6) | Relocate `B`'s commit SHA, `B`'s tree SHA and the projection member blob ids to `S10` + run ledger; make `identity.json` self-excluding; extend §8.4 arm (c) to the tree-object identity; extend `P20`/`V-13`/digest-homes paragraph (`R1`–`R8`) | §3.1, §5, §7.3, §7.5, §8.4, `P20`, `V-13` | **NO** |
| 2 | `MB-5` alternative | Delete the claim; lose the seal's self-contained content identity (recoverable from the commit object) | §5, §7.5, §3.1 | **NO** |
| 3 | `MB-6` load-bearing transform mislabel + incomplete load-bearing definition | Adopt option (ii): keep exact `S8` bytes retained; delete the transform from Class I; recapture-and-retain rather than payload-derive; demote the transform to `OPTIONAL_EXTRA_EVIDENCE`; fix `N8` row 22 and `V-28`; one-clause `I-9`/`P10`/`V-17` clarification (`S1`–`S8`) | §7.4, §7.5, §13.2, §14, §15.3, `I-9`, `P10`, `V-17` | **NO** |
| 4 | `MB-6` precision | Restate the slot −5 binding over the 811-byte blob, payload `= blob[8:]` | §7.5 | **NO** |
| 5 | `G-1`/`MB-2` | `V-8` Expected `27 → 26`; `V-9` Expected `34 → 33` | §14 | **NO** |
| 6 | `G-2`/`MB-9` | §7.3 row 4: index carries `(type, offset)` only; length from the blob header | §7.3 | **NO** |
| 7 | `G-3` | Extend `V-13` to close §3.1 home cells against §4.4 (no new `V` row) | §14 | **NO** |
| 8 | `G-4`/`MB-8` | §7.3: the signature *region* ends at EOF; 13,216 zero-pad bytes follow the superblob | §7.3 | **NO** |
| 9 | `G-5` | §6.1: qualify "no members" to §6.2 predicates; `V-26` is the one such check | §6.1 | **NO** |

**No correction above alters A′.** Every one is local identity/topology/count text inside the existing node
set. No option to reopen Option A/B/C/D, to change the projection's privacy reduction, to change the
content-addressing scheme, or to move the CodeDirectory anchor is required or implied. **No correction
requires a new node, edge, rank, predicate or failure code**, and the one variant that would (`S8` as a
member of `B`) is rejected in §7.4.

## 9. Disagreements with the certifier memos (with evidence)

1. **`CR3` `S8-7` framing (and the ledger's `MB-6` wording) — partially disagree on the remedy.**
   `CR3` concludes "the transformation is **load-bearing** and its algorithm is **not frozen**". Both clauses
   are true of the frozen text, and my re-derivation confirms them. But `CR3`'s framing implies the remedy
   "freeze the algorithm" (= option (i)), which the required end state forbids. `CR3` also does not record that
   the load-bearing definition is *incomplete*: measured, the definitional derivation from the retained payload
   yields **767 B / sha256 `5427f063…`**, not **768 B / `c6e5d058…`**, because the necessary DTD-scheme rewrite
   appears only inside the `NON_LOAD_BEARING` sentence. The correct remedy is demotion (option ii), not
   freezing.
2. **`CR3` `TH-4` — FALSIFIED by measurement.** `TH-4` claims "no §12.1 code token contains a digit".
   `GENERATION_B_TIER1_GATE_UNMET` contains `1` (`awk 'NR>=814&&NR<=848' $S | grep -o '^| `[A-Z0-9_]*`' |
   grep '[0-9]'` → one hit). `V-9`'s note "(one code contains digits)" is therefore **accurate**, and `CR1`'s
   `C8` reaches the same conclusion. `CR3`'s `TH-4` is itself a false `NON_BLOCKING` finding and should be
   withdrawn rather than carried into remediation.
3. **`CR1` `CR1-24` and the ledger/closeout "`B`'s commit-SHA home is lawful" — unsound as written.** The
   *commit SHA* half is lawful (§3.1 digest-homes paragraph + §4.4 row 29). But `CR1-24`'s cited evidence
   includes §7.5 L465–466 — the very sentence that assigns `B`'s **tree SHA** and **every member blob id** to
   the seal — and the closeout/ledger positive-confirmation lists repeat the "lawful" verdict without that
   qualification. `CR3`'s `SB-3` falsifies the tree-SHA/blob-id half. So the correct statement is: **the commit
   SHA has a lawful forward home; the tree SHA and the member blob ids do not, and §3.1's `S9` row
   additionally places the commit SHA inside the seal**, which that row must not do.
4. **`CR3`'s `SB-3` "no other declared home" — partially disagree.** A later, graph-declared home already
   exists: `S10` is the "post-build digest home", is edge 29's `CONSUMER` for `NAMES_COMMIT S9`, and H4 already
   assigns forward-only recording to `S10` and the run ledger. The `MB-5` defect is therefore a **text
   relocation to an existing artifact**, not the construction of a new home — which is why the fix is
   count-neutral (§7.4).
5. **`CR1-30` "every §3.1 identity/digest-home cell maps to a listed §4.4 edge" — falsified.** See `G-3`: the
   `S9` row's cell maps to no §4.4 row. This is the structural gap in which `MB-5` lives, and it is why `R8`
   (extending `V-13`) belongs in the same remediation pass.
6. **`CR1`/`CR3` `V-24`/`F_source` and `MB-11`** are outside this lane's scope; this memo makes no
   determination on them.

## 10. `NOT_OBSERVED` register

| Item | State |
|---|---|
| Commit `B` / `S9` instance | **`NOT_OBSERVED` — does not exist.** No `S9` artifact, no `identity.json` anywhere in the tree (`git ls-files \| grep -i 'identity\.json'` → empty) |
| `identity.json` instance, its 759 B / 17 fields / 70,154 B compressed figures | **`NOT_OBSERVED`** — no instance exists; those figures are not re-derivable |
| `S8` / `S10` / `S11` / `S12` / `S13` instances, commit `E` | **`NOT_OBSERVED` — do not exist**; every `MACHINE_REQUIRES_TIER1` predicate/check is unexecuted and no `PASS` is claimed by this lane |
| `docs/gates/gate0/rulings/` | **`NOT_OBSERVED`** — `docs/gates/gate0/` contains only `COORDINATOR_STATE.md` |
| CMS blob bytes, CMS `signingTime`, certificate chain, leaf common name, email address | **`NOT_OBSERVED` by design** — elided in A′; deliberately not inspected beyond a whole-blob digest |
| `Requirements` (designated-requirement) expression | **`NOT_OBSERVED`** — elided |
| Team-identifier value, bundle-identifier value | Observed only as **shape** (teamOffset present, 10-byte value; identifier 56 chars dotted). **Values not transcribed.** |
| Any runtime execution, generation, build, sign, `codesign` invocation/mutation, `swift build`, live probe, network/provider call, model download, dependency install, nested delegation | **NOT PERFORMED.** Tooling was read-only (`git`, `awk`/`grep`, inline `python3` `struct`/`hashlib`/`plistlib`); the only file written is this memo |
| A second independent fixture for the payload→`S8` transformation | **`NOT_OBSERVED`** — one fixture only, as §7.5 itself limits |
| Whether the fix variants behave as predicted under a real generation | **`NOT_OBSERVED`** — this lane is `REVIEW_ONLY` and implements nothing |

## 11. Verdict

**`RB_COMPLETE`.**

- `MB-5` reproduced independently and located in four sentences (`H1`/`H2`/`H3` vs `H4`/`H5`/`H6`); the
  fixed-point argument is stated (§5.2) and a **count-neutral, existing-artifact** correction is given
  (`MB-5-FIX`, `R1`–`R8`), with the delete-alternative and its cost stated.
- `MB-6` reproduced independently, and sharpened: the load-bearing definition is measurably **incomplete**
  (767 B / `5427f063…` vs 768 B / `c6e5d058…`), so the remedy is **demotion (option ii)**, not algorithm
  freezing. Minimum edit set `S1`–`S8` given, including `§7.4` Class I's re-derivation entry, `N8` row 22 and
  `V-28`'s expected result.
- `S9` self-reference check: confirmed violations for `B`'s commit SHA, `B`'s tree SHA and its own blob id;
  Git supplies identity from the resolved object, never from inside it.
- Graph/topology re-derived mechanically: **14 / 12 / 9 / 5 / 10 / 38 / 7 / 26 / 33 / 12 / 28 / 23** all match
  their declarations; 0 rank violations, 0 self/future edges, 0 duplicate ordered pairs, 7/7 equal-rank
  non-edges, `parent(S9)=S7`, `parent(S13)=S9`, all three additive hops stated; closure holds 26/26 and 33/33
  with 0 unguarded predicates.
- Every recommended fix is **count-neutral and A′-neutral**; the only edge-adding variant is identified and
  rejected.
- The architecture selection is **not** reopened. A′ stands.

**Blocker list: none for this lane.** The findings above are remediation inputs, not lane blockers. No
canonical file was modified other than this memo; no push was performed.
