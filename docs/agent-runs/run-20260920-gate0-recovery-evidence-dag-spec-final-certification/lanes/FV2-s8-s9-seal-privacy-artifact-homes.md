# FV2 — `S8` / `S9` seal / privacy / artifact homes — independent certification lane

**RUN_ID:** `run-20260920-gate0-recovery-evidence-dag-spec-final-certification`
**LANE_ID:** `FV2-s8-s9-seal-privacy-artifact-homes`
**BRANCH:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/FV2-s8-s9-seal-privacy-artifact-homes`
**WRITE_MODE:** `REVIEW_ONLY` (single permitted write: this memo)
**ALLOWED_WRITE_PATHS:** `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/lanes/FV2-s8-s9-seal-privacy-artifact-homes.md`
**SUBJECT:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` (REVISION 4, 1328 lines)

---

## 0. Preflight (observed)

| Item | Declared | Observed |
|---|---|---|
| repository_root (worktree toplevel) | — | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/lanes/FV2-s8-s9-seal-privacy-artifact-homes` |
| worktree_path | the path above | same (is my worktree; distinct from canonical main worktrees) |
| branch | `agent/run-.../FV2-s8-s9-seal-privacy-artifact-homes` | identical |
| BASE_SHA | `b3056550666bb683fb9715d691e2f05c75dc8d49` | `git rev-parse HEAD` = `b3056550666bb683fb9715d691e2f05c75dc8d49` |
| head_sha | — | `b3056550666bb683fb9715d691e2f05c75dc8d49` (unchanged before memo commit) |
| write_mode | `REVIEW_ONLY` | no tracked path written except this memo |
| allowed_write_paths | single lane memo | unchanged |
| working tree dirty state | — | `git status --porcelain` empty at preflight |

### 0.1 Spec identity — all four checks from MY worktree (raw output)

```
$ git rev-parse b3056550666bb683fb9715d691e2f05c75dc8d49:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
dc5c2a33dec4766c20cdade384066cb6f838a4ba
$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
dc5c2a33dec4766c20cdade384066cb6f838a4ba
$ shasum -a 256 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
d8460062c6e582057c41d4e4e52a28bdd5e33c677884fa6474f573a9f90a8c55  docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ wc -l < docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
    1328
```

`SPEC_BLOB = dc5c2a33dec4766c20cdade384066cb6f838a4ba` ✓, `SPEC_SHA256 = d8460062…a8c55` ✓, `SPEC_LINES = 1328` ✓, `HEAD == BASE_SHA` ✓, branch ✓, worktree ✓. **Preflight PASS.**

### 0.2 Declared vs effective model / reasoning

- **Declared** (spawn contract, not changeable by me): `deepseek-flash` / reasoning `high`.
- **Effective: `NOT_OBSERVED`.** I can find no runtime surface from which a lane can mechanically self-verify its own model/reasoning. Observed:

```
$ env | grep -i -E 'DSH_|MODEL|REASON' | sort
DSH_HOME=/Users/yusuf/.dsh
DSH_SESSION_ID=415f34da-a28c-45b7-971f-6826b91f6ea5
DSH_SHELL=1
DSH_WEB_URL=http://127.0.0.1:3080
```

No model/reasoning variable is exposed. Per the run policy the parent must verify the effective value from supported runtime/config/metadata before accepting this lane; from inside this session it is `NOT_OBSERVED`.

### 0.3 Read scope and method honesty

- Read **only** from my own worktree: the whole spec (lines 1–1328, read in four sequential chunks; the first chunk was initially resolved by the read tool against the session workspace path, so lines 1–200 were re-read from my worktree absolute path and are byte-identical to what is quoted here — see §7).
- Also read, read-only and only via `git show`/`git cat-file` **at BASE_SHA**: `scripts/stage-b-render-entitlements.py`, `scripts/verify-stage-b-sandbox.py`, `scripts/stage-b-signed-controller.py`, `scripts/stage-b-build-app.sh`, and repo path existence for the §7.2 authority record.
- No probe, no build, no `codesign`, no provider call, no network, no install, no nested subagent. No spec edit, no remediation, no planning skill. The canonical main worktrees were never operated on.
- I did **not** read any prior lane memo, closeout, ledger or audit as proof; nothing below rests on them.

---

## 1. Verdict

**`FV2_BLOCKED`** — one material blocker (§9.5 / `P20` retention closure is unsatisfiable on an honest generation because the mandatorily recorded elided-member digests have no resolvable retained home), plus a second, narrower unsound-instrument finding and several non-blocking comments.

---

## 2. BLOCKER-1 — `P20` / `§9.5` retention closure cannot be satisfied by an honest generation

**Classification:** `UNSATISFIABLE_PREDICATE` (with an `INTERNAL_CONTRADICTION` core). **Material**: it makes `N7` fail closed on *every* honest generation, so the `N8` Tier-1 gate (`TABLE-TIER1-GATE` row 16) can never verify and Generation B can never lawfully proceed.

### 2.1 The rules as written

`§5.2`, line 404 (spec text):

> `| **P20** | **Retention closure.** Every digest recorded in this generation's own artifacts resolves by §9.5 | `N7` | `MACHINE_REQUIRES_TIER1` | `EVIDENCE_NOT_RETAINED` |`

`§9.5`, lines 719–727 (spec text, abridged to the load-bearing sentences):

> `### 9.5 Retention rule (`P20`)`
> `Every digest recorded in **this generation's own artifacts** (`S8`, `S9`, `S11`, `S12`, `S10`) must`
> `resolve to a retained home by arm (a), (b) or (c) of §9.4. `COMMIT_OBJECT_REFERENCE` values are exempt`
> `from path resolution by construction — they resolve under arm (c). The ephemeral scratch directory, the`
> `build-products directory and the sealed destination are **never** an acceptable home for retained`
> `evidence: the destination holds the transient build output, and the durable home of the governed`
> `projection is commit `B`'s tree, inherited by `S13`.`

The resolution arms, `§9.4` lines 711–714:

> `**(a)** a path present in `S13`'s tree; **(b)** a tracked repository path that already existed at `S7`, with `git hash-object` compared to the tree's blob id rather than to a path string; **(c)** a commit-object identity resolved from the object database and reachable from a durable ref; **(d)** the authority design-record reference resolving by the full tuple of §7.2.`

Failure code, `§13.1` line 1038:

> `| `EVIDENCE_NOT_RETAINED` | a cited digest resolves to no retained home of §9.5 | `N7` | a scratch-only home is constructible | fail closed |`

Gate row, `§14.2` line 1122:

> `| 16 | Package retention and additivity (`P20`, `P21`) | per-hop diffs `S7`..`S9`, `S9`..`S13`, `S7`..`S13`; §9.5 resolution over the staged package | empty diffs, else `EVIDENCE_PACKAGE_NOT_ADDITIVE`; every digest resolves, else `EVIDENCE_NOT_RETAINED` | PARTIAL — git mechanics exist, no generator |`

That `P20`'s arms constrain the **referenced object's** durable home — not merely the recording location of the digest value — is fixed by the section's own text: arm (b) can only ever be satisfied by an object ("a tracked repository path that already existed at `S7`, with `git hash-object` compared to the tree's blob id"), and `§9.6` line 735–736 says of the four result artifacts "`S8`, `S11`, `S12` and `S10` are committed into `S13`'s tree as new paths, **so §9.5 arm (a) can retain them**" — i.e. the arms retain *artifacts*.

### 2.2 The counter-objects: two digests the design **mandates** recording while eliding the pre-image

`§8.7` elision table, lines 652–655 (spec text):

> `| `Requirements` blob | 220 | its `sha256` **is** CodeDirectory special slot −2 | The auditor can verify that the **recorded** digest equals the digest bound into the retained `CodeDirectory`. The elided bytes are gone: the auditor **cannot** recompute the digest from the object and **cannot** read the designated-requirement expression. |`
> `| `CMS-Signature` blob | 4,792 | an exact digest recorded in the seal; the CMS signs the `CodeDirectory`, not vice versa, so it is not self-anchorable | The auditor can compare the **recorded** digest only. ... |`

Both digests are mandatory recorded content of the seal:

- `§8.2` lines 517–520: "*It records ... the `CodeDirectory` identity class, `codeLimit`, page size, the slot digests, **the elided-blob digests**, the bundle identifier, ...*";
- `§8.3` row 8 line 538: identity.json is the manifest "whose field set **is** the enumeration of §8.2";
- `§12.4` line 896: "`Requirements blob digest (special slot −2) and CMS blob digest | retained in the seal's `identity.json` as a **digest**, each under its own name (consumed by `P12`)`";
- `P12` line 394 requires "every elided member's recorded digest equals its slot or declared derived binding", so `P12` cannot be satisfied unless those digests are recorded.

And the pre-images are deliberately, permanently absent:

- `§8.7` line 657–659: "*A retained digest of an elided object is evidence of the digest recorded at seal time. It is **not** evidence that a later auditor can reconstruct or semantically inspect the elided bytes.*";
- `§8.7` line 664 (`RETAINED_SEAL_TIME_MEASUREMENT_ONLY`): "Recorded at seal time and re-checkable **as recorded values** only. Reconstructing the underlying bytes ... is impossible from the retained projection.";
- `§12.5` lines 964–966: "*Raw discovery bytes, the `Requirements` blob, the `CMS` blob and its certificate chain, and the human-readable signing identity are **not retained** ... Their digests are retained seal-time measurements (§8.7), not reconstruction inputs.*"

### 2.3 Why no arm can resolve them — and why no clause exempts them

`identity.json` is a member of commit `B` = `S9`, and `P20`'s domain explicitly includes `S9`. Therefore the `Requirements` (−2) and `CMS` digests are "digest[s] recorded in this generation's own artifacts" (`P20`) and must resolve:

- **arm (a)** "a path present in `S13`'s tree" — the 220-byte `Requirements` blob and the 4,792-byte `CMS-Signature` blob are **not** paths in `S13`'s tree; they are elided (`§8.3` row 4 names only the structural *index* as retained; the elision table is exactly these two blobs);
- **arm (b)** "a tracked repository path that already existed at `S7`" — neither blob is a tracked repository path at `S7` (`S7` adds exactly `{S1,S2,S3,S4}`, `§9.1` line 676);
- **arm (c)** a commit-object identity — neither digest is a commit;
- **arm (d)** — reserved for the design record of `§2.2` only.

`§9.5`'s exemption list is explicit and closed: "`COMMIT_OBJECT_REFERENCE` values are exempt from path resolution by construction" and "The design record of §2.2 resolves by arm (d) and is not covered by this rule." **`RETAINED_SEAL_TIME_MEASUREMENT_ONLY` values are not exempted anywhere.** The class exists (`§8.7` lines 661–664, `§12.5` line 966) but no clause connects it to `§9.5`/`P20`. `§8.7` line 663 even promotes the *opposite* class members into arm-satisfiable status ("recomputed against retained members") while saying nothing about the −2/CMS digests' `P20` status.

**Consequence.** At `N7`, `P20` evaluates "every digest recorded ... resolves by §9.5" = false on an honest generation, so `EVIDENCE_NOT_RETAINED` fires, `N7` fails closed (`§4.1` line 249), and `TABLE-TIER1-GATE` row 16's expected result ("every digest resolves") is unreachable. The failure is unconditional: it holds for generation 1 and every later generation, because the elision is mandatory design (`§2.1` lines 91–97, DR-5 line 111, DR-7 line 113).

### 2.4 The same defect has a second, independent instance (`§10.4`)

`§10.4` line 809–812:

> `The design record's `decision_record_id` and resolved blob digest are recorded in `S10` and `S11``
> `(`P17`), and the record is consumed **once**, keyed by its `decision_record_id`: the **first** committed`
> `generation that records that id is the consuming generation, and every later generation records the`
> `decision_record_id` **and the digest of the consuming generation's `S10`** rather than claiming a second`
> `consumption.`

For every generation after the first, a digest of *another generation's* `S10` blob is recorded in this generation's `S10`/`S11`. No arm of `§9.4` reaches it: it is not a path in this generation's `S13` tree (a), not a tracked path that existed at this `S7` (b), and not a commit (c). So `P20`/`EVIDENCE_NOT_RETAINED` fires here too. (This instance is not in my declared scope list, but it is the same instrument and the same failure mode, so I record it rather than leave the blocker under-stated.)

### 2.5 Falsification attempts (all failed)

1. *"Maybe `§8.7`'s second class scopes those values out of `P20`."* — Checked the whole class table (lines 661–664) and `§12.5` (lines 962–968). Both declare *re-verifiability*, never *`§9.5`/`P20` status*. Falsification failed.
2. *"Maybe `§9.6`/`§9.4` give a second-generation arm."* — `§9.4` declares exactly four arms; none is generation-external. Falsification failed.
3. *"Maybe `P20` means only the digest *value* must sit in a retained home"* (under which identity.json's location would satisfy it). — This reading makes arms (b) and (c) incoherent (a digest value is not "a tracked repository path that already existed at `S7`", nor a commit object) and contradicts `§9.6`'s "arm (a) can retain **them**" (the artifacts). It also leaves `P20` with no discriminating power over artifacts that `§9.6` already forces into `S13`'s tree. So the value-reading is not the section's operative meaning. **However**, I record it honestly: if the author intended the value-reading, the defect degrades from "unsatisfiable" to "the instrument silently exempts exactly the two digests `§8.7` labels non-reconstructable, and no clause says so". Either way `§9.5` as written does not deterministically evaluate `P20`, and the section must name the `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` disposition explicitly.
4. *"Maybe another predicate re-derives or re-homes those digests."* — `P12` re-checks equality against the retained slot; it does not create a retained home. `P19` (line 403) additionally pushes toward the same trap: the elided-blob digests are blob identities with no path and no class tag, so if they count as *declared references* they must resolve to exactly one arm "with the reference class tagged". Falsification failed.

**Minimal repair (not performed — review only):** one sentence in `§9.5` naming `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` values (the `Requirements` −2 digest, the `CMS-Signature` digest, and the cross-generation consuming-`S10` digest of `§10.4`) as resolving by their recording home in `S9`/`S13` and exempt from pre-image resolution — or, equivalently, restricting `P20`'s domain to digests whose referenced object is declared retained. Either must be paired with a re-derived statement in `§13.1`/`§14.2` row 16.

---

## 3. Non-blocking findings

**NB-1 (recorded as a non-blocker after a successful partial falsification — but flag it for the same remediation pass).**
`§14.2` row 21, line 1127:

> `| 21 | `S9` later-re-measurement checks (§8.7) | from `B`'s tree alone, recompute member digests, the CodeDirectory identity, the code slots, the special slots −1/−3/−5/−7 against the retained blobs, and re-measure the **retained exact `S8` bytes** and their digest | every re-derivable member matches with no `codesign` re-execution | NO |`

`S8`'s bytes are **not** in `B`'s tree — `§8.4` line 586–587 says so verbatim: "`S8`'s **exact bytes** are written at `N5` and retained byte-exact in `S13`'s tree; they are **not** a member of commit `B`." So "from `B`'s tree alone ... re-measure the **retained exact `S8` bytes**" is false as written. It also contradicts the same table's row 7 (line 1113): "re-measure B1 from the retained `S13` bytes alone, with `codesign` unavailable". Falsification: row 21's *requirement* is correctly declared to be `§8.7`/`I-9` (line 1097) and `§8.7`'s class is `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` (line 663), whose definition includes the retained `S8` bytes; row 7 supplies the correct tree scope. Because the normative requirement is correct and satisfiable, and no predicate is left unsatisfiable, I did **not** count this as the verdict-driving blocker — but it is a false scope word inside the Generation-B gate table (`§15`'s own standard, line 1228: "A row whose method cannot produce its expected result is not admissible") and should be corrected to "from the retained package tree (`S13`, which inherits `B`'s tree)".

**NB-2 — `P7`'s authority pointer cites the wrong section.** Line 389: "`sha256(S8_VERIFIER_EXTRACTION_BYTES)` equals the normative constant of §10.3." The B1 constant is normative in **§10.2** (line 788: "`B1` is the byte-exact equality of `sha256(S8_VERIFIER_EXTRACTION_BYTES)` with `c6e5d058…0e4`. The constant is **normative authority**"); §10.3 (line 798) is "The supported owner-binding claim" and contains no constant. `§8.4` line 591 cites §10.2 correctly. Falsification: the constant occurs exactly twice in the document and with the identical value —

```
$ grep -n "c6e5d058" <spec>
584:`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.
788:`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`. The constant is **normative
```

— so `P7` remains uniquely resolvable and evaluable. Non-blocking navigational error; recommend correcting to §10.2.

**NB-3 — "recorded forward only ... in `S10`" vs `TABLE-EDGES` rows 15/17.** `§8.2` line 521–522 ("`B`'s own commit SHA, `B`'s tree SHA and the member blob ids are recorded **forward only**, in `S10` (§8.6) and in the tracked run ledger"), `§8.6` line 635, and `§9.1` line 680 ("`S7`'s SHA is recorded **forward only**: its lawful in-graph home is `S10`") are in tension with `TABLE-EDGES` row 15 (`S11` ⟸ `S7` `NAMES_COMMIT`, line 315) and row 17 (`S11` ⟸ `S9` `NAMES_COMMIT`, line 317), and with `§4.2`'s `N6a` permitted-record set (line 263, which admits `S7` and `S9`). Falsification: `§3.1`'s own doctrine (lines 186–191) distinguishes *naming* a value from a *recording home* ("Three further declared relations **name** `S2`'s digest without being a second recording home ... none has to resolve to a retained home of its own beyond the `S11` record"), and the enforceable rule (`P5b` line 387, `V-16` line 1212, `§8.6` line 635) is about `B`'s own tree only. So the spec is reconcilable, but "forward only, in `S10`" is overstated; recommend "the recording home for `B`'s identity values is `S10`; `S11` names them as `COMMIT_OBJECT_REFERENCE` values".

**NB-4 — `§4.4`'s "sole graph of record" vs `§9.6`'s declared package relations.** `§4.4` line 296–297 says "this table **is** the sole graph of record ... the surviving table is the complete graph", and `I-1` line 430 says "§4.4 is the complete edge set"; yet `§4.4`'s closing paragraph (lines 330–334) and `§9.6` (line 731) declare `S13` in `PARENT_OF`/`CONTAINS_BYTES` relations to `S9`, and `CONTAINS_BYTES` to `S8`, `S11`, `S12`, `S10`, each of which satisfies `§4.3`'s definition of a dependency edge (line 278: "`C`'s bytes depend on `P`'s identity or bytes"). Falsification: the same paragraph explicitly scopes the table to "only dependencies that constrain rank", and rank discipline is unaffected (`rank(S13)=9` is maximal, so every such edge satisfies `consumer > consumed`); `P21` performs the packaging check. No predicate is broken — but the "complete graph" phrasing is imprecise and the spec's own `V-4` count (28 rows) should not be read as the total edge universe.

**NB-5 — `identity.json`'s field set: "is the enumeration of §8.2" vs the mapping added in `§8.3`.** `§8.3` row 8 (line 538) says the manifest's "field set **is** the enumeration of §8.2", while `§8.3`'s projection-path-convention paragraph (lines 558–562) says "the mapping from member file name to bundle-relative path is recorded in `identity.json`". `§8.2`'s enumeration (lines 518–520) does not name that mapping unless "the projection path list" is read to *be* the mapping. Falsification: reconcilable under that reading, and `V-12`'s field-scope domain (line 1208) covers §7.2/§7.3/§7.4/§9.7/§12.4 only, so no check depends on the difference. Ambiguity noted; recommend naming the mapping explicitly in `§8.2`'s enumeration.

**NB-6 — `P11`'s "signing policy" operand is not operationally defined.** Line 393 requires "The **pre-build declared** values in `S4` (bundle identifier and signing policy) equal the verifier's own re-read of the sealed bundle". `§12.4`'s retention table (lines 894–896) operationalizes only the bundle identifier (retained in `S4`, consumed by `P11`) and the CodeDirectory identity (retained in `identity.json`, "consumed by `P5a`, `P11`"); the bundle attribute a "signing policy" value is compared against is never named. Falsification: the predicate is fail-closed and the identity half is served by `§8.5`/`§12.4`/`§8.7`, so this is vagueness rather than an unsatisfiable predicate; still, an implementer cannot mechanically build this half of `P11` from the text.

**NB-7 — local-user-path residual scope (observation, not a false claim).** `§12.6` lines 972–975 state the guarantee's scope exactly, and lines 988–991 disclose the residual only for "a historical review/audit memo". The tracked, byte-unchanged (`MUST NOT CHANGE`) renderer embeds a concrete local username:

```
$ git show b3056550666bb683fb9715d691e2f05c75dc8d49:scripts/stage-b-render-entitlements.py
6:FORBIDDEN={"/", "/Users", "/Users/yusuf", "/opt/homebrew", "/usr", "/System"}
```

Also, by construction, `S1` stores resolved absolute paths (`§12.2` lines 866–871) and the rendered entitlement payload therefore carries home-directory-prefixed read/write paths. No clause of the spec claims the repository or the evidence package is path-clean — the guarantee's prohibited classes are the signing-identity classes (line 977–982) — so nothing here is false. I record it because `§12.6`'s residual-disclosure sentence names only memos, while at least one pre-existing tracked non-memo file carries the same class.

**NB-8 — durable-ref reachability is assumed, not required.** `§9.4` arm (c) (line 708) requires commit identities to be "reachable from a durable ref", and `B`/`S13` are recorded forward only in the tracked run ledger (`§3.1` line 176, `§9.6` line 737–738). Nothing requires the ledger-recording commit to *descend from* `S13`, which is what would make `S13` (and hence `B`) reachable from the branch ref. Satisfiable in practice, but not specified.

**NB-9 — the B1 constant is stated twice** (line 584 as `MEASURED` fixture arithmetic, line 788 as the normative constant). `§3.3`'s normalization rule (lines 213–216) targets table-derived facts and names `P7` as the re-deriving check, so this is acceptable; it is nonetheless the mechanism that made NB-2 possible.

---

## 4. Independent findings on the eleven required questions

Each row states what I could verify **this turn** with the command behind it.

| # | Question | Finding |
|---|---|---|
| 1 | A′ durable identity-bearing home; every consumer resolves; no self-reference | **PASS.** `B`'s SHA/tree/member blob ids have exactly one in-graph recording home (`S10`, created after `B`; `§8.6` lines 632–637; `TABLE-EDGES` row 24) plus the tracked ledger; `identity.json` records only pre-`B` values including `B`'s **parent** `S7` (`§8.2` lines 517–522); `P5b`/`V-16` encode the no-fixed-point rule. No clause defines `S9` in terms of itself. Consumers resolve: `S8` at `N5` from the verifier-created commit object (`P6`), `S10` forward, later auditors via `S10` ∈ `S13` and `S13`'s ancestry. Wording imprecision only (NB-3, NB-8). |
| 2 | Exact `S8` retention well-defined, byte-checkable, consistent with `§8.3` | **PASS.** Byte-operational definition (`§8.4` lines 576–584: the `<?xml`…`</plist>` slice plus one trailing newline, explicitly independent of capture redirection), retained byte-exact in `S13`, and B1 = `sha256` over those **retained** bytes (lines 586–592). `§8.4` correctly keeps raw-byte equality (forbidden across the serialization boundary) distinct from `parsed` equality (`§11` line 836). Re-derivation is computable with `codesign` unavailable, `§8.7` line 663. Internal byte arithmetic is consistent (see §6). Only defect: NB-1's tree scope in row 21. |
| 3 | Unconditional B1 in every path | **PASS.** `P7` line 389 ("**Unconditional in this revision**"), `I-6` lines 436–437, `§7.2` (producer "echo only" for every authority term), `§10.2` line 790 ("no artifact field supplies, overrides or parameterizes the expected value"), `§10.4` line 815 ("fails closed on the **record**, not on B1"), `P22`'s domain includes gate row 7 (`§14.2` lines 1094–1098, 1113). Grep for bypass wording (`unless`, `except`, `waiv`, `degraded`, `at the producer`, `may be omitted`) found no B1 bypass; the only `NOT_OBSERVED` use is the availability condition of `§5.1`/`§14.4` and does not touch B1. No producer-authored selector exists (`§2.2` lines 117–130, `V-18` line 1214). |
| 4 | Payload bytes vs parsed/derived values kept distinct | **PASS.** All five `parsed(` occurrences (lines 390, 593, 663, 836, 1030) are the *same* boundary: sealed extraction vs embedded payload, always "parsed equality only" (`§11` line 836). B1 (`P7`), sign-time binding (`P4`), anchored paths (`P18a`), retained member re-read (`P5a`), reproduciblity (`P14`) are all byte-exact (`§11` lines 833–838). `§8.4` lines 595–598 explicitly forbid the imprecise "payload is bound by slot −5". No predicate compares the wrong kind. `P11`'s value comparison is outside `§11`'s table (NB-6). |
| 5 | `S9` measured from a verifier-derived subject, no caller-supplied subject | **PASS.** `P6` line 388; `§8.1` line 500 (destination "**never** supplied by a caller `--app`-style argument and **never** derived from a producer-authored `S3` value"); `§14.2` row 6 line 1112 requires "no bundle/inventory subject argument on the CLI"; `I-9` line 440. Verified against the code at BASE_SHA: `scripts/verify-stage-b-sandbox.py` `add_argument` surface is exactly `receipt`, `--repeat-receipt`, `--allow-real`, `--os-evidence-capture`, `--target-safety-artifact`, `--now`, `--certification-surface` (lines 531–539) — no bundle/digest subject; the caller-supplied `--app` exists today only in `scripts/stage-b-signed-controller.py:544` and `§8.1`/gate row 5 remove that channel. No clause admits a caller-supplied inventory as the measurement subject; the C07 inventory of `§14.4` is explicitly the offline producer's and installs no predicate. |
| 6 | CodeDirectory wording precise | **PASS.** `§8.5` lines 616–626: signing-time-stable, explicitly **not** "re-sign invariant", `sha256(CodeDirectory)` + `codeLimit` + page size + slot digest sets; per-slot semantics are correct and consistent — `Info.plist` = −1 (`§8.3` row 2), `CodeResources` = −3 (row 3), `Entitlements` blob = −5 (row 6), `DER-Entitlements` = −7 (row 7), `Requirements` = −2 (`§8.7`), and the CMS blob is correctly *not* given a slot ("the CMS signs the `CodeDirectory`, not vice versa"). The word `cdhash` never appears; the CMS digest is correctly barred from stable-identity use (line 642–643). Later re-measurement from retained blobs is achievable (16 code slots over the retained `[0, codeLimit)` region, four special slots against retained members, `sha256(CodeDirectory)` over the retained blob, `S8` bytes + digest retained) — subject to NB-1's wording. |
| 7 | Privacy minimization; "closed" field sets actually closed; nothing retained beyond disclosure | **PASS with one scope observation.** Verified the strongest "closed" claim against source: `§12.2` says `S1` carries exactly the eight named read roots + `tool_dependency_roots` + `python_dependency_roots` + the effective write root — and the renderer consumes exactly that and nothing else (`stage-b-render-entitlements.py` lines 14–18 and 24). `§9.7`'s "the unchanged renderer emits exactly the three permitted keys and no other" matches renderer line 20 exactly, and `PERMITTED_ENTITLEMENT_KEYS` (lines 747–751) equals that emitted set; the permit set is explicitly barred from being derived from `S2`/`S8`/the bundle (line 769). `I-11`/`§12.1` admission rule is stated. Nothing retained is undisclosed: `S1`'s resolved absolute paths are disclosed at lines 866–871, the team identifier residual at lines 904–915. NB-7 records the one scope boundary. |
| 8 | Team-identifier residual disclosed honestly and consistently | **PASS.** The residual is stated once (lines 904–915) and every other mention is scoped or referential: `§12.4`'s table row explicitly limits itself to the declared/textual/convenience rule and points to the paragraph (line 902); item 7 forbids *duplication* into `identity.json` (line 927), not the structural embedding; `§12.5` line 966–968 excludes the team identifier from the "not retained" list; `§12.6` lines 983–985 refuses to assert absence; `§8.7` line 663 lists it as re-readable from the retained `CodeDirectory`; `§10.5` line 822 names "no team identifier is retained anywhere" as a forbidden false sentence. Grep found no surviving negative claim (only the `MB-1` history row and the two forbidden-sentence statements). |
| 9 | `Requirements`/`CMS` elision, `P20`/`EVIDENCE_NOT_RETAINED` on an honest generation | **FAIL — see BLOCKER-1.** Digest-home/elision *description* is coherent (`P12`, `§8.7`, `§12.5`); the *retention predicate* is not. |
| 10 | Raw-discovery prohibition covers all tracked artifacts including the ledger; no exemption | **PASS.** `§12.3` lines 878–885 ("**No raw-discovery bytes, digest, fingerprint, or personal field may appear in ANY tracked artifact, including the tracked run ledger**"; a diagnostic hash "remains **local and untracked**; it is never copied into the ledger"), `P25` line 409 ("**including the tracked run ledger**"), `§13.1` `RAW_DISCOVERY_RETAINED` line 1040, gate row 18 line 1124 ("scan every tracked artifact of a fixture generation, including the run ledger"). I searched every `ledger` occurrence (30 hits): none grants the ledger an exemption; the only ledger privileges are for *identity/consumption* records (lines 522, 635, 738, 1091) and `§14.2` line 1091 adds "Neither record carries a personal value". No contradiction found. |
| 11 | Row 21 / `§8.7` re-measurement set complete vs `§8.6`/`§9.6` homes and what `S13` retains | **Complete by distribution, wrong scope word.** All eight members of `§8.7`'s `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` are covered across gate rows: member digests / CodeDirectory identity / code slots / special slots −1,−3,−5,−7 / retained `S8` bytes + digest in row 21 (line 1127); `parsed(S8)==parsed(payload)` in row 7 (`P8`, line 1113); bundle identifier + team identifier in row 10 (`P11`, line 1116); B1 in row 7. `S10`'s identity values are re-resolvable from `S13`'s tree. Remaining defect is NB-1's "from `B`'s tree alone". |

---

## 5. Commands run this turn (with observed output)

Quoted outputs are the decisive lines of the commands shown; nothing is asserted that was not observed.

**P1 — preflight identity (see §0.1 for the four raw outputs).** `git rev-parse HEAD` → `b3056550666bb683fb9715d691e2f05c75dc8d49`; `git rev-parse --abbrev-ref HEAD` → the lane branch; `git rev-parse --show-toplevel` → my worktree; `git status --porcelain` → empty.

**P2 — spec-identity quadruple.** All four match `SPEC_BLOB`/`SPEC_SHA256`/`SPEC_LINES` (§0.1).

**P3 — B1 constant uniqueness / section citations.**

```
$ grep -n "c6e5d058" <spec>
584:…c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.
788:…c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`. The constant is **normative
$ grep -n "§10\.2\|§10\.3\|§8\.4\|§8\.7" <spec>
389:…equals the normative constant of §10.3. …
591:   (§10.2), on the bytes as retained.
```

**P4 — privacy self-scan of the spec and team-identifier audit.**

```
$ grep -n "/Users/\|/home/" <spec>          → (no matches)
$ grep -n "team identifier|teamOffset|TEAM"  → 13 hits, all consistent with §12.4 (see Q8)
```

**P5 — authority record resolvability at BASE_SHA (needed by `§7.2`, `P17`, `P19` arm (d)).**

```
$ git cat-file -e b3056550…:docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md && echo EXISTS
EXISTS
$ git rev-parse b3056550…:docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
8259d48aac1bac40878a5288fc70e95f353431ac
```

**P6 — renderer (`§12.2` closed field set, `§9.7` three-key emission).** Full file read; decisive lines:

```
14:    roots=discovery.get("roots",{})
15:    read=[roots.get(k) for k in ("worktree","worktree_src","python","python_runtime","model","synthetic","ffmpeg","ffprobe")]
16:    read.extend(discovery.get("tool_dependency_roots", []))
17:    read.extend(discovery.get("python_dependency_roots", []))
20:    return {"com.apple.security.app-sandbox":True,"com.apple.security.temporary-exception.files.absolute-path.read-only":…,"com.apple.security.temporary-exception.files.absolute-path.read-write":[write+"/"]}
24:    … root=a.output_root or d.get("roots",{}).get("output")
  6:FORBIDDEN={"/", "/Users", "/Users/yusuf", "/opt/homebrew", "/usr", "/System"}
```

**P7 — `§14.3` measured claims (support `P6`/item 5).**

```
$ git show b3056550…:scripts/verify-stage-b-sandbox.py | grep -n add_argument
531:    parser.add_argument("receipt", type=Path)
532:    parser.add_argument("--repeat-receipt", type=Path)
533:    parser.add_argument("--allow-real", …)
534:    parser.add_argument("--os-evidence-capture", type=Path,
536:    parser.add_argument("--target-safety-artifact", type=Path,
538:    parser.add_argument("--now", …)
539:    parser.add_argument("--certification-surface", choices=("legacy","v3"), default="legacy",
$ … | sed -n '450,456p'  → failure_code "V3_CERTIFICATION_WALK_NOT_YET_WIRED"
$ git show b3056550…:scripts/stage-b-signed-controller.py | sed -n '540,548p' → parser.add_argument("--app", required=True)
$ git show b3056550…:scripts/stage-b-build-app.sh   (lines 11, 19–23) → line 11 re-runs discovery inline; line 21 `codesign -dvvv --entitlements :- "$APP" > … 2>&1`; line 23 `echo "$APP"`
$ git grep -n "ENTITLEMENT_ALLOWLIST_VIOLATION" b3056550… -- '*.py'   → (no output; matches no Python file)
```

**P8 — `§1` authority blobs (V-21 subjects).**

```
CANONICAL_CONTRACTS.md                                  c0b665d70b311dd98b7ff9f4f564b2d5750ed17b  ✓
…2026-09-13-…c2-hostname-resolver-evidence-design.md    f0d070f6e34ca107c03c8cfd35b79b246110f4a0  ✓
…2026-09-14-…c2-v3-implementation-plan.md               f6b89017f61ffc5dce4e6b1f2fe9929b268b353f  ✓
…2026-09-19-…v3-reproducibility-recovery-design.md      1454b4649872905ef49d12191ddfaf6e96d0481d  ✓
```

**P9 — fixture availability (the basis of §6).**

```
$ ls -la .stage-b-build            → ls: .stage-b-build: No such file or directory
$ git ls-tree -r b3056550… --name-only | grep -i "stage-b-build|StageBSandbox"  → (no tracked .app)
```

---

## 6. Independent arithmetic re-derivation of the `§8.2`/`§8.3`/`§8.7` byte figures

The fixture itself is absent from my worktree (§7), so every fixture-`MEASURED` value is **`NOT_OBSERVED`** by me. However, the *internal* arithmetic of the spec's own figures is independently checkable and I checked it:

| Derived quantity | Re-derivation | Spec value | Result |
|---|---|---|---|
| byte-exact members 1–7 total | `259392+514+2200+52+892+811+481` | `264,342` (line 539) | ✓ |
| total incl. `identity.json` | `264342+759` | `265,101` (line 540) | ✓ |
| superblob length | `52 + 892 + 220 + 811 + 481 + 4792` | `7,248` (lines 543–546) | ✓ |
| blob offsets | `52`; `52+892=944`; `944+220=1164`; `1164+811=1975`; `1975+481=2456`; `2456+4792=7248` | `52, 944, 1,164, 1,975, 2,456` (line 544) | ✓ |
| zero padding in the `LC_CODE_SIGNATURE` region | `20464 − 7248` | `13,216` (line 546) | ✓ |
| code-slot count | `ceil(259392 / 16384)` | `nCodeSlots = 16` (line 565) | ✓ |
| `codeLimit` vs `dataoff` | code slots cover `[0,259392)`, `dataoff = 259,392` (lines 542–543, 566) | consistent | ✓ |

This matters for BLOCKER-1: the elision arithmetic is right (the `Requirements` blob's 220-byte length is recoverable from offsets 944→1164 while its bytes and internal magic are not), so the contradiction is not a counting slip — it is a genuine conflict between a mandated recording and the retention predicate.

---

## 7. Unresolved / `NOT_OBSERVED`

1. **Fixture-`MEASURED` values are `NOT_OBSERVED` by me.** `.stage-b-build/StageBSandboxRunner.app` is absent from my lane worktree and is not tracked at BASE_SHA (P9). Therefore the following cannot be independently confirmed this turn: 3 regular files / 4 directories / 0 symlinks; `259,392`; `514`; `2,200`; `52`; `892`; `811` (8+803); `481`; `220`; `4,792`; the five offsets; superblob length `7,248`/count `5`; `nCodeSlots = 16`; `nSpecialSlots = 7`; `codeLimit = 259392`; page `2^14`; the 767+1 = 768-byte `S8`; and the sha256 values `c6e5d058…`, `3a2c93d0…`, `7620baf7…`. Only their internal arithmetic (§6) was verified. This is an availability limit of a lane worktree, not a spec defect.
2. **No `§5.2` predicate, gate row or `V`-row was executed** — all are `MACHINE_REQUIRES_TIER1` and their subjects/implementations do not exist at this base (and execution is prohibited in this review). `MACHINE_AVAILABLE_NOW` was not adjudicated as a class; I read `§5.1`/`§15` as stated.
3. **`V-21`'s authority-immutability claim**: I verified the four subject blobs (P8) and that the `§7.2` authority path resolves (P5), which supports V-21's subject-existence clause; I did not run V-21 as a row.
4. **Effective model/reasoning is `NOT_OBSERVED`** (§0.2).
5. I did not read the run ledger, closeouts, `COORDINATOR_STATE.md`, prior lane memos, or `§16.2`'s named closeouts, and none of this memo depends on them. `§16.2`'s 18/13 membership claim and `§1.1`'s revision-history claims are outside my scope and unverified here.
6. Cross-reference sweep was scoped to my surfaces; `§14.3`'s other line-number claims (e.g. `verify-stage-b-sandbox.py:453`) were spot-verified and matched.

---

## 8. Declaration

```
SPEC_MODIFIED=NO
REMEDIATION_PERFORMED=NO
```

No file other than this memo was created or modified. No `git` state was altered beyond the single `git add` + `git commit` of this memo on the lane branch (no push, checkout, reset, stash, clean, merge, or rebase; the spec was never staged or committed by me).
