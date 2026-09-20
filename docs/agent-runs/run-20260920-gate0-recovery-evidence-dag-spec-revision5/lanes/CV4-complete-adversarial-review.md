# CV4 — Complete Adversarial Certification Lane (spec revision 5)

**Lane:** `CV4-complete-adversarial-review`
**Mode:** `REVIEW_ONLY` — exactly one file written (this memo). No spec, code, script, test or schema edit. No build, signing, live probe, provider/cloud call, model download, dependency install, network activity, or destructive git. No nested subagent. No `writing-plans`, no implementation plan.
**Verdict:** **`CV4_BLOCKED`** — both named blockers of revision 4 are closed, but this remediation introduces one self-falsifying record-honesty claim of the same `FALSE_CLAIM` species as `MB-C1`, plus one stale self-identity that makes a second sentence false of the revision it names, plus one false instrument attribution that leaves the new anti-selector guard unenforced.

---

## 1. Preflight (recorded verbatim, then observed values)

```
repository_root=<git rev-parse --show-toplevel>
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV4-complete-adversarial-review
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/CV4-complete-adversarial-review
base_sha=4addd9c26fa98a7fbb544a44d541967c084a3b42
head_sha=<observed>
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV4-complete-adversarial-review.md
```

Observed, raw:

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV4-complete-adversarial-review
worktree_path   =/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV4-complete-adversarial-review   (declared path exists; is the lane worktree)
branch          =agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/CV4-complete-adversarial-review
base_sha        =4addd9c26fa98a7fbb544a44d541967c084a3b42
head_sha        =4addd9c26fa98a7fbb544a44d541967c084a3b42
write_mode      =REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV4-complete-adversarial-review.md
git status --porcelain (pre-work, lane worktree) = (empty)
```

`head_sha == base_sha` → **no `BLOCKED`**. Note: the harness session working directory is the separate
gate-0 portfolio worktree `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
(`controller/gate0/portfolio-v1`, clean except pre-existing untracked `.agents/`, `.stage-b-build/`,
`docs/gate0/runs/`, `macos/stage_b/.build/`). All spec reads, hashes and the single write were performed
against the **lane worktree** above; the two worktrees carry the identical frozen blob
(`c35416c9d6b67418a18cfd504d3307f998dabd74`), which is itself a checked identity fact.

## 2. Model policy

Declared: `deepseek-flash` / reasoning `high`. **Effective model/reasoning = `NOT_OBSERVED`.** No runtime
metadata exposing model or reasoning was available to this lane: the only managed environment variables
present are `DSH_WEB_URL`, `DSH_SHELL`, `DSH_SESSION_ID`, `DSH_HOME`; there is no model/reasoning/config
variable and no in-session self-inspection path. Per the model policy this is recorded as `NOT_OBSERVED`
rather than guessed.

---

## 3. Subject identity — verified from this lane's own worktree (raw output)

Command set and raw results:

```
$ git rev-parse --show-toplevel
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV4-complete-adversarial-review
$ git rev-parse HEAD
4addd9c26fa98a7fbb544a44d541967c084a3b42
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/CV4-complete-adversarial-review
$ git ls-files -s docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
100644 c35416c9d6b67418a18cfd504d3307f998dabd74 0  docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
c35416c9d6b67418a18cfd504d3307f998dabd74
$ shasum -a 256 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92
$ wc -l docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
1395
$ git log --oneline -3 4addd9c26fa98a7fbb544a44d541967c084a3b42
4addd9c2 gate0(spec-r5): surgical remediation of MB-C1 and FV2-B1 - spec freeze
aa33df9d gate0(spec): final certification of evidence-DAG spec revision 4 at b305655 - NOT_CERTIFIED (2 material blockers)
b3056550 gate0(spec): revision 4 final freeze and normalization closeout - AG1_CERTIFIED
```

| Item | Contract | Observed | Result |
|---|---|---|---|
| freeze commit | `4addd9c26fa98a7fbb544a44d541967c084a3b42` | `4addd9c26fa98a7fbb544a44d541967c084a3b42` | **MATCH** |
| SPEC_BLOB | `c35416c9d6b67418a18cfd504d3307f998dabd74` | `c35416c9d6b67418a18cfd504d3307f998dabd74` | **MATCH** |
| SPEC_SHA256 | `ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92` | `ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92` | **MATCH** |
| SPEC_LINES | `1395` | `1395` | **MATCH** |

Revision-4 (diff base) identity re-derived, raw: `git rev-parse b3056550666bb683fb9715d691e2f05c75dc8d49:<path>`
= `dc5c2a33dec4766c20cdade384066cb6f838a4ba`; sha256 `d8460062c6e582057c41d4e4e52a28bdd5e33c677884fa6474f573a9f90a8c55`; 1328 lines.
No identity mismatch → **`CV4_BLOCKED_IDENTITY` NOT triggered**.

## 4. Method and evidence actually gathered

- Read the **entire** 1395-line frozen document (lines 1–240, 241–480, 481–720, 721–960, 961–1200, 1201–1395), not only the changed parts.
- Own per-section hashing of revision 4 vs the frozen text (script below), producing the independent touched-section set (§11).
- Mechanical BATTERY (inline `python3`/`grep`, no files written) over the frozen text: table row counts, predicate↔code bijection both directions, rank discipline, non-edge set equality, code-delta cardinalities, tier-label honesty, gate-coverage domain, code reachability, forbidden-token/arrow/local-path scans.
- Read-only repository verification of every falsifiable claim the frozen text makes about the repository: §1 authority blobs, §14.3 base/line claims, §14.2 "matches no implementation file" claims, `CodeResources`, and the preserved local Stage-B fixture.
- **Independent forensic re-derivation of the seal's core `MEASURED` values** by parsing the untracked preserved fixture read-only (superblob index, CodeDirectory, all slots, and the B1 constant). The concrete team identifier found at `teamOffset` is **deliberately not transcribed** here, per the frozen §12.6 forward rule (no personal signing value in a new tracked document).
- Read-only cross-checks of the named source closeouts/ledgers that define the requirement families (`MB-A`…`MB-H`, `MB-1`…`MB-13`, `P-MB-1`…`P-MB-18`, `R-1`…`R-6`, `S-1`, `T-1`, `T-2`) and the §16.2 domain disposition duty, so that each family is re-derived against the frozen text rather than trusted.

---

## 5. `MB-C1` closure (`FALSE_CLAIM` — §1.1 row 16's universal changed-section list)

**Text of frozen row 16 (line 64), verbatim except for the elided §3.3/§17 prose:**

> `| **16** | **Revision 4 only.** … | **Normalization.** … the §3.3 echo table's authority cells now cite the stable identifier …; a value derivable from a table is not restated in prose without a named re-deriving check (§3.3); the **`MB-A`…`MB-H`** residuals of the revision-3 certification are closed, **and this revision maintains **no** changed-section list at all: the exact file/section change history is Git history, read from the commit range itself, and is deliberately **not** restated normatively here** |`

Evidence checked:

1. `diff` of revision 4 (`b3056550`) vs frozen text shows the revision-4 changed-section enumeration deleted in the direction of the edit: the entire `§1.1, §3.1, §3.3 … §17` list present in `dc5c2a33…` is gone.
2. Whole-document scan for any surviving enumeration: `grep -n -i 'changed|change history|this revision changed|revision-4 changed'` returns **only** line 64's declaration that no list is maintained. No section-number list survives anywhere (an exhaustive `§N.N, §N.N` scan finds only normative cross-references and the §17 navigational table directory).
3. The defect that motivated `MB-C1` (a hand-maintained universal list that was false in both directions) is not replaced by any new hand-maintained list.

`MB_C1_CLOSURE = **CONFIRMED**` — **for the specific defect that was registered**. It is **not** a clean bill
for the rest of row 16: the same rewritten cell still carries a *different* unhedged universal claim that is
false of its own subject (§13, BLK-2), and its "**this revision** maintains **no** changed-section list at
all" is false of the revision the document names as its identity (§13, BLK-1). Both are new text introduced
by this remediation.

## 6. `FV2-B1` closure (`UNSATISFIABLE_PREDICATE` — `P20`/§9.5 retention)

The remediation replaces the single "resolve by arm (a)/(b)/(c)" rule with **two mutually exclusive modes**
and extends §9.4 arm (c) to a commit's tree-object identity. I re-derived the **entire** `P20` domain
from the frozen text instead of trusting the claim.

`P20` (line 404) domain: "every digest, and every commit, tree or blob identity recorded in this generation's
own artifacts (`S8`, `S9`, `S11`, `S12`, `S10`)". Enumerated by recording home:

| Recorded value (home) | Authorizing text | Mode | Resolves because |
|---|---|---|---|
| `S1`…`S4` digests (in `S11`) | §3.1, `P18c`, `TABLE-EDGES` 11–14 | A `RETAINED_OBJECT` | pre-images are tracked repo paths pinned at `S7`; inherited byte-identical by `S13` (`P21`) → arm (a)/(b) |
| `S7` commit SHA (in `S11` row 15, `S10` row 23, `identity.json` "`B`'s parent") | §9.1, `TABLE-EDGES` 15/23, §8.2 | A | commit identity, object DB, durable ref → arm (c) |
| `S8` digest (in `S11` 16, `S12` 20, `S10` 25) | `TABLE-EDGES`, `P8` | A | `S8` bytes retained in `S13`'s tree → arm (a) |
| `S9` (`B`) commit SHA (in `S11` 17, `S10` 24) | `TABLE-EDGES`, §3.1 | A | arm (c) |
| **`B`'s tree SHA (in `S10`)** | §9.5 "Git object identities", §9.4 arm (c) | A | `git cat-file -e <sha>^{tree}` + durable ref → arm (c) — **the FV2-B1 fix** |
| every member blob id (in `S10`) | `P5b`, §9.5 "Git object identities" | A | resolves "through the projection path that carries it, under arm (a)" |
| `S11`, `S12`, `S10` digests (in `S10`) | `TABLE-EDGES` 26/27, §9.6 | A | their bytes are new paths in `S13` → arm (a) |
| `sha256(CodeDirectory)`, the 16 code-slot and the special-slot digests (in `identity.json`) | §8.3 row 5, §8.5, §12.4 | A | pre-images (code region, `Info.plist`, `CodeResources`, `Entitlements`, `DER-Entitlements`) are retained byte-exact in `B`'s tree → arm (a) |
| `requirements_blob_sha256` (in `identity.json`) | §9.5 cond. 1 | **B** | closed membership ✓; `P12` slot −2 binding ✓; proven-absent pre-image ✓ |
| `cms_signature_blob_sha256` (in `identity.json`) | §9.5 cond. 1 | **B** | closed membership ✓; §8.7 declared derived binding ✓; proven-absent pre-image ✓ |
| design-record blob digest (in `S10`/`S11`) | §9.5 "Exemption" | exempt from pre-image resolution (arm (d)) | the record is intentionally external |
| `applicable_spec_blob`, `applicable_plan_blob` (in `identity.json`) | §7.2, §9.4 `FILE_BLOB_REFERENCE` | A | `git hash-object` of the tracked authority file → arm (b) |
| `generation_ordinal` | §7.2 | not a digest/object identity → outside the domain | — |
| `generation_identity` | §7.3 (`S3` echo only) | `S3` is **not** in `P20`'s listed domain; §8.2's authoritative `identity.json` field enumeration does not include it | — |

Mode exclusivity holds: Mode B condition 3 ("no path in `S13`'s tree and no tracked repository path hashes
to the recorded digest") refuses Mode B exactly when Mode A can resolve; Mode B condition 1 confines Mode B
to a two-member closed set, so no commit/tree/blob identity can enter Mode B. The "attempted first" ordering
in Mode A is therefore well-defined, and **no mandated value satisfies neither mode**.

Independent empirical support for Mode B condition 3 and condition 2 on the real fixture (read-only parse of
`.stage-b-build/StageBSandboxRunner.app`):

```
LC_CODE_SIGNATURE dataoff=259392 datasize=20464, region ends at EOF: True
superblob magic=fade0cc0 length=7248 count=5
index (type,offset): (0,52) (2,944) (5,1164) (7,1975) (65536,2456)   # 12+5*8 = 52 bytes, no lengths in the index
blob lengths: CodeDirectory 892, Requirements 220, Entitlements 811, DER 481, CMS 4792
pad after superblob: 13216 bytes, all zero
CodeDirectory: nSpecialSlots=7 nCodeSlots=16 codeLimit=259392 hashSize=32 hashType=2 (SHA-256)
sha256(CodeDirectory) = 7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc   (§8.5 claim MATCH)
slot -1/-3/-2/-5/-7 recompute against the retained members: all True
all 16 code slots recompute from [0,codeLimit): True
Entitlements payload 803 bytes; sha256 3a2c93d0…; byte-identical to StageBSandboxRunner.entitlements (§8.4 MATCH)
team identifier present at teamOffset=145 (value deliberately not transcribed)
CodeResources <key>files</key><dict/> and <key>files2</key><dict/>: empty (matches §14.3)
```

`FV2_B1_CLOSURE = **CONFIRMED**`. `TABLE-TIER1-GATE` row 16 (rewritten, line 1189) is now satisfiable and
its expected result is producible: "every value outside `MEASUREMENT_ONLY_DIGEST_KEYS` resolves as a
retained object … and exactly the two enumerated elided-member digests resolve as retained measurement
records … the two resolution kinds reported separately".

Residual risk on this family (non-blocking, §13 F-6): `P20`'s domain is defined by *what an artifact
records*, while the internal field sets of `S11`/`S12` are described only in prose ("predicate results;
anchored-set re-check; authority echo-coherence result; B1 result; the gate record; the design-record
record"). A future generation that records an additional digest-shaped, non-object value there (for example a
re-render byte digest inside `S12`, or the echoed `generation_identity` inside `S11`) would satisfy neither
mode and would again fail `Evidence_NOT_RETAINED` on an honest generation. No such field is mandated by the
frozen text, so this is a scoping recommendation, not a current unsatisfiability.

---

## 7. Previously closed requirement families — re-derived against the frozen text

Each family below was re-derived from the frozen text itself (or, where the family's *subject* is a ledger or
a repository fact, from that named source read-only). A family is reported `NOT_OBSERVED` only where the
frozen text alone cannot decide it.

### 7.1 `MB-A`…`MB-H` (8 revision-3 residuals) — **CLOSED**

Definitions from `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-normalization-closeout.md` §“MB-A…MB-H”; verified in the frozen text:

| ID | Requirement (normalization closeout) | Frozen-text evidence | Result |
|---|---|---|---|
| `MB-A` | `V-9`'s digit-bearing token assertion deleted; `V-9` binds row/token uniqueness + non-empty cells only | line 1272 `V-9`; line 1295 "`V-9` carries no token-shape literal"; measured 29 rows / 29 unique tokens / 0 empty cells | CLOSED |
| `MB-B` | `P22` = aggregate, named by gate row 19; `P23` domain excludes itself, named by row 20; §3.3/`V-10`/`V-14` agree | lines 406–407; §14.2 lines 1161–1167, 1192–1193; measured: rows 1–18 name 27 predicates, row 19 names `P22`, row 20 names `P23`, 0 uncovered | CLOSED |
| `MB-C` | frozen ledger not edited; false `PASS` rows corrected forward in the ledger | spec-side: no ledger `PASS` row and no repetition of the old measurements appears in the frozen text; the correction is ledger-scoped | CLOSED (spec-side); ledger correction not re-adjudicated here |
| `MB-D` | absolute team-identifier-absence clause removed; one normative privacy rule in §12.4 with the structural residual disclosed | lines 968–979 ("does not claim … 'carries no team identifier': that claim is false and must never be written"); line 966 restricts to declared/textual/convenience; empirically the retained `CodeDirectory` does embed the team identifier | CLOSED |
| `MB-E` | §8.4 defines `S8` as the exact bytes captured at `N5`; payload-derivation clause deleted; transformation EXTRA/NON_LOAD_BEARING by no gate | lines 576–584 (byte-operational definition), 600–614 (OPTIONAL/EXTRA, no gate row); gate rows 1–21 never name it | CLOSED |
| `MB-F` | §12.3 cites `P25` | line 948 "`P25` enforces this …" | CLOSED |
| `MB-G` | `S2`/`S3`/`S4` digest homes corrected to `S11`; `S9 ⟸ S2` retyped `RECORDS_IDENTITY`; §3.1 distinguishes one recording home from mere naming; `S9` node cell corrected | lines 172–174 (`digest recorded in S11`), 183–192, 176; `TABLE-EDGES` row 8/10 `RECORDS_IDENTITY` | CLOSED |
| `MB-H` | 8 sub-items: edge echo → `V-4`; instrument-free invariant echo deleted; §13.1 added-set = 7; removed arithmetic = 11; forbidden `→` reduced to a single ban; stale §1.1 references repointed; `V-18` expected-cell unit; `V-20` rationale | line 226 (`V-4`); §3.3 has no invariant-count row; measured added = 7 exactly, removed = 11 exactly, 33−11+7 = 29 = `TABLE-CODES` count; `→` occurs exactly once, at line 274, as the ban; §1.1 references resolve; lines 1281, 1283 | CLOSED |

### 7.2 `MB-1`…`MB-13` (13 revision-2 material blockers, `CURRENT_REMEDIATION_SET`) — **CLOSED**

Definitions from `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md`; §1.1 rows 3–14 carry the dispositions; §16.2 fixes the set at exactly 13. Re-derived:

- `MB-1` (team-identifier privacy claim) → §12.4 single normative rule + structural residual; the frozen field table no longer carries a live absolute claim (lines 961–979). CLOSED.
- `MB-2` (stale declared counts) → §3.3 declares 12 echoes; I re-counted every one against its named authority: nodes 12, conditional 0, stages 9, sub-stages 5, rank groups 10, edges 28, non-edges 3, predicates 29, codes 29, checks 21, gate rows 21, tables 8 — **all 12 match**, each with a count-bearing `Checked by`. CLOSED.
- `MB-3` (`generation_applicability` unbound) → field absent; the token survives only in the "closed by removal" disposition (§1.1 row 5), the forbidden list (§2.2 #3) and `V-18`'s prohibited list. CLOSED.
- `MB-4` (producer election channel) → §7.3/§7.4 + `P1`/`P2`; §9.5 adds "No artifact field, label, flag or narrative selects, proposes or exempts a mode". CLOSED.
- `MB-5` (tree/blob id hash fixed point) → §3.1 194–197, §8.2 517–522, §8.6, `P5b`, `SEAL_IDENTITY_HOME_INCOMPLETE`. CLOSED.
- `MB-6` (payload→`S8` classification) → §8.4 exact-byte retention, `P8`, no gate row. CLOSED.
- `MB-7` (literal-grep vocabulary proof) → §12.4 1010–1024 structural proof, instrument deleted. CLOSED.
- `MB-8` (superblob-at-EOF falsity) → §8.2 542–548 "**does not** end at EOF … 13,216 bytes … zero padding" (empirically confirmed: 13,216 all-zero). CLOSED.
- `MB-9` (index carries lengths) → §8.2 550–556 "(type, offset)"; confirmed by the parse. CLOSED.
- `MB-10` (repository-wide statistics in normative text) → §17 1349–1357 states the line-count overage without a literal, and no repository-wide count appears in normative text. CLOSED.
- `MB-11` (`V-24` doubly-defined domain) → §16.2 two enumerated domains with a declared normalization key; instrument is a membership check over two finite literal sets. CLOSED.
- `MB-12` (authority provenance split adjudication) → §1 row 42, §2.2, §2.3, §10.3, `P17`/§10.4. CLOSED.
- `MB-13` (local-user-path recurrence) → `grep -nE '/Users/[A-Za-z0-9._-]+'` over the frozen spec = **0**; §12.6 truthful scope + `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`. CLOSED.

### 7.3 `P-MB-1`…`P-MB-18` (18 final-review groups, `PRIOR_MATERIAL_SET`) — **SATISFIED**

Definitions from `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md` (the 774-line revision-2-era text). Each group's subject was re-checked against the frozen text; most are closed **by structural removal** (the `OD-1(b)` machinery and the old ordinal model no longer exist), which is legitimate closure for a defect whose subject is gone:

| Group | Subject in the old text | Frozen-text basis | Result |
|---|---|---|---|
| 1 | `I-1` unsatisfiable for `S1`/`S2`/`S3` | `S2` is rank 2, `S1` rank 1; `TABLE-EDGES` row 1; §12.2 "`S2` has no dependency on `S3`" | closed |
| 2 | second same-rank edge `S6→S5` | `S5`/`S6` and supersession removed (§2.2, §3.2, §13.1) | closed by removal |
| 3 | `V-4` not mechanically evaluable | `TABLE-EDGES` carries explicit ranks; measured 28 rows, 0 violations, 0 self-edges, 0 duplicate pairs | closed |
| 4 | `→` used in two senses | `→` occurs exactly once (line 274), as the single ban | closed |
| 5 | `S7` SHA has no resolvable home | §9.4 arm (c); §9.1 forward-only; edges 15/23; `S7` consumer cell names `S10` | closed |
| 6 | candidate-identity/dedup rule absent; `OD-1(b)` unreachable | branch removed; `P2` verifier-derived identity + `GENERATION_IDENTITY_COLLISION` | closed by removal |
| 7 | "no valid ruling" lifecycle vs `N1` | ruling machinery removed; `N1` fails closed on `AUTHORITY_ECHO_MISMATCH` | closed by removal |
| 8 | `STANDING` admitted and forbidden | no declared field admits it; §2.2 #3, §7.4, `V-18` | closed |
| 9 | zero candidates owned by two codes | both codes removed; `V-7` bijection measured 29/29 both directions, 0 orphans | closed |
| 10 | permitted entitlement constant never declared | §9.7 declares both closed constants; `P10` consumes them | closed |
| 11 | owner `baseline_value` unbound | token absent (0 hits) | closed by removal |
| 12 | dishonest tier labels; undefined third label; `V-11` unsatisfiable | §5.1 four labels; measured all 29 predicate rows `MACHINE_REQUIRES_TIER1`; `V-11` counts rows | closed |
| 13 | `N8`/§12.2 incomplete and direction-blind | §14.2 rows 1–21 with `V-10`/`P23` closure; `TARGET_SAFETY_NOT_VALIDATED` removed (§14.4) | closed |
| 14 | `ARCHITECTURAL_DEFECT`: no identity-bearing home for the built/signed artifact | A′ reselected: `S9` = commit `B` is the one lawful measurement subject (`P5a`, `P6`, I-9), with `B`'s tree/blob ids in `S10` | closed by the A′ architecture |
| 15 | tracked-ledger raw-discovery loophole | §12.3 includes the ledger; `P25` domain includes it | closed |
| 16 | designated-requirement form / team identifier retained while forbidden | §12.4 rows + §12.6; only slot digests retained; structural residual disclosed | closed |
| 17 | residual unbound fields; `P17` uncoded; producer-chosen identity | all listed tokens absent; `P17`→`AUTHORITY_CONSUMPTION_NOT_RECORDED`; `P2` verifier-derived | closed |
| 18 | instrument/record-honesty overclaims (`V-12`, `V-14`–`V-16`, §2.2 sub-stage attribution) | `V-12` enumerates fields/nodes; `V-14`/`V-15` are static counts; `V-16` is honestly `MACHINE_REQUIRES_TIER1`; §2.2 no longer assigns sub-stages to `N8` | closed |

`CURRENT_REMEDIATION_SET`/`PRIOR_MATERIAL_SET` **disposition duty** (§16.2) checked read-only: the
remediation run ledger `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/ledger.md`
contains all 18 `P-MB-<n>` identifiers and all 13 `MB-<n>` identifiers; the normalization ledger additionally
carries all 13 `MB-<n>`. Both domains are disposed. (The revision-5 ledger itself names none of the 36
identifiers — consistent with §16.2, which places the duty on *the remediation run ledger*, not on this turn.)

### 7.4 `R-1`…`R-6` — **CLOSED**

Definitions from the normalization run ledger §“`R-1`…`R-6`”:

- `R-1` digest-home/edge typing → §3.1 183–192 names `S12 ⟸ S2` as `RECORDS_DIGEST` whose value *is* the `S11` record, and `S9 ⟸ S2`/`S8 ⟸ S2` as `RECORDS_IDENTITY` bound by `P8` parsed equality; matches `TABLE-EDGES` rows 8/10/12/19. CLOSED.
- `R-2` §13.1 added-code enumeration → exactly 7 codes listed (measured), 33−11+7 = 29. CLOSED.
- `R-3` §14.2 four row kinds → lines 1161–1167; row 21 names no predicate id and is outside `P22`'s domain. CLOSED.
- `R-4` local-user-path recurrence → 0 occurrences in the frozen spec. CLOSED.
- `R-5` revision header/base declaration → header identifies the revision, the run, both bases distinctly, and §1.1 carries a revision-4 row. CLOSED as written for revision 4; see BLK-1 for the revision-5 carry-forward.
- `R-6` §12.6 scope stated once → "Its scope is stated exactly once, in this sentence" (line 1039) and the later sentence is explicitly a reference ("not restated here", line 1054). CLOSED.

### 7.5 `S-1`, `T-1`, `T-2` — **CLOSED**

- `S-1` (`S12 ⟸ S2` clause) → §3.1 distinguishes one recording home (`S11`) from the three naming relations and states the `S12` value is the `S11` record; `TABLE-EDGES` rows 12 and 19 both present. CLOSED.
- `T-1` (ruling-path base claim) → line 1218 states absent at revision-3 base `d6a3b10…`, present at revision-4 base `7a1f75d9…`, unchanged at the frozen candidate. **Verified against git**: `git cat-file -e d6a3b10…:<ruling path>` → `fatal: path … exists on disk, but not in 'd6a3b10…'`; the same command succeeds at `7a1f75d9…` and at `4addd9c2…`. CLOSED.
- `T-2` (authority-table attribution) → §1 row 42 "introduced by **revision 3's** turn and byte-unchanged by revision 4". CLOSED.

---

## 8. Regression hunt on the `P17`/`P20`/§9.5/§9.4 edits

| Surface | Coherent? | Evidence / residual |
|---|---|---|
| `I-1` rank discipline | YES | `TABLE-EDGES` untouched; 28 rows, `CONSUMER_RANK > CONSUMED_RANK` for all 28, every rank in the §4.3 set |
| `I-2` same-rank independence | YES | `TABLE-NONEDGES` untouched and exactly the enumerated equal-rank pairs (3) |
| `I-3` closed anchor + per-hop additivity | YES | §9.6/`P21` untouched; anchor constant `{S1,S2,S3,S4}` unchanged |
| `I-4` additive chain | YES | unchanged |
| `I-5` no hybrid | YES | unchanged |
| `I-6` **no branch selector** | YES, strengthened | §10.4 "record-honesty, never a branch selector, because there is no branch"; `P17` now explicitly "never a branch selector"; §9.5 "No artifact field, label, flag or narrative selects, proposes or exempts a mode" |
| `I-7` no future reference | YES | Mode A/B resolve against this generation's own surfaces; the removed cross-generation `S10` digest eliminates the only arm-(b)-dependent backward reference; `P20` evaluates at `N7`, after `S10` (rank 8) exists |
| `I-8` verifier-derived security truth | YES | §9.5 assigns modes "by the **verifier**"; `MEASUREMENT_ONLY_DIGEST_KEYS` is a verifier-derived constant, not an artifact field |
| `I-9` one measurement subject | YES | commit `B` only; `P6`/§8.6 untouched |
| `I-10` byte/semantic discipline | YES | §11 untouched; §9.5 forbids conflating measurement-record with retained-object resolution |
| `I-11` evidence minimization | YES | §12.1 untouched |
| `I-12` no unbound field | YES for the new constant | `MEASUREMENT_ONLY_DIGEST_KEYS` is consumed by `P20`/§9.5 and gate row 16; it is explicitly not an artifact field. (But §9.5's claim that a retention-mode *field* would violate `I-12`/`V-12`/`V-18` is false — F-4.) |
| §3.3 echo doctrine | YES | preamble unchanged; the §1.1 row-16 characterisation of its authority cells is the defect (BLK-2), not §3.3 itself |
| §4.2 sub-stage permitted sets | YES | `N6a` admits "the design-record values required by `P17`" and still excludes `S10`/`S12`; `N6c` admits them and still excludes itself and `S13`'s SHA; matches `P17`, `P16`, I-7 |
| §6 invariants | YES | unchanged; each still restates a live rule |
| §9.1 pre-build anchor | YES (one pre-existing imprecision, F-7) | `S7`'s SHA is recorded forward in `identity.json` (as `B`'s parent), `S11` (edge 15) and `S10` (edge 23), while §9.1 says its singular "lawful in-graph home is `S10`" |
| §9.2 sign boundary | YES | unchanged; "no pre-build artifact is rewritten" holds with the additive chain |
| §9.3 result order | YES | `S8 ≺ S11 ≺ S12 ≺ S10 ≺ S13` unchanged; the removed cross-generation digest was never part of this order |
| §9.4 reference classes | YES | four classes; arm (c) extended to tree identities and mirrored in `V-17`'s subject; the "declared reference class" wording tension is F-5 |
| §9.5 retention rule | YES (new rule satisfiable) | §6 above; F-4 and F-6 are the residuals |
| §9.6 evidence package | YES | unchanged; package membership still `{S8,S11,S12,S10}` new paths |
| §9.7 allowlist constants | YES | unchanged; `P10` unconditional |
| §10.1 runtime-policy separation | YES | unchanged; §10.4's new text preserves "no field of it may be consumed as a runtime `ALLOW`" |
| §10.2/§10.3 supported-claim limit | YES | unchanged; no cryptographic attestation claimed |
| §11 byte discipline | YES | unchanged; consistent with Mode A/B separation |
| §12.1 admission rule | YES | unchanged |
| §13.2 no false single-stage invariant | YES | unchanged; the r5 co-firing of `SEAL_PROJECTION_ELISION_INVALID` and `EVIDENCE_NOT_RETAINED` on a mislabelled elision is permitted by §13.2 |
| §14.1 authorizes nothing | YES | unchanged |
| §14.4 target safety | YES | unchanged; no orphan code remains |
| §15 honest limits | YES | unchanged; `V-7`'s "exactly one code" and `V-9`'s non-empty-cell obligations still measurable (both PASS) |
| §16.2 two closure domains | YES | exactly two enumerated domains, 18 and 13 members, normalization key = the identifier literal; both sets disposed in the named remediation ledger |
| §17 revision duty clause | YES | line 1386: "A future revision must not add a node, a stage, a rank, a predicate, a code, a check or a gate row without naming what it replaces, or why the addition is necessary." This remediation adds none (28 edges, 29 predicates, 29 codes, 21 checks, 21 gate rows all unchanged) |

---

## 9. Adversarial pass — the six requested falsification attempts

1. **Unsatisfiable / unreachable / self-referential predicate or its own gate — NONE found.**
   `P22`'s domain is gate rows 1–18 and it is named by row 19; `P23`'s domain excludes `P23` and it is named
   by row 20; measured coverage: rows 1–18 name 27 predicates, plus `P22` (row 19) and `P23` (row 20) = all
   29. `P20`, `P7`, `P16`, `P21` are all reachable at their declared stages (`N7`, `N5`, `N6a`–`N6c`, `N7`).
   No predicate's domain includes itself.
2. **Failure code with no reachable condition, or condition with no code — NONE.**
   `TABLE-CODES` has 29 unique rows with 5 non-empty cells each; `TABLE-PREDICATES` names each code exactly
   once and every code exactly once (`V-7` bijection measured both directions, 0 orphans, 0 many-to-one);
   every code is referenced outside its own row; every code named in `TABLE-STAGES` exists in `TABLE-CODES`;
   every predicate's stage reference names a declared stage or sub-stage.
3. **Value recorded in a generation's own artifacts satisfying neither mode — NONE for every mandated value**
   (§6 table). Residual scoping risk for unmapped `S11`/`S12` fields: F-6 (non-blocking).
4. **Producer-authored field that selects, weakens or exempts a security policy — NONE.**
   §7.3/§7.4: the producer authors only `argv`, the declared output root + provenance token, and
   `execution_mode`. `S9` (and therefore the seal's `identity.json`, including the two mode-B key names) is
   owned by the **verifier** (§3.1 `S9` row), `MEASUREMENT_ONLY_DIGEST_KEYS` is a verifier-derived constant
   that "is **not** a field of any artifact", and §9.5 makes the mode assignment "a total function of the
   recorded value, the sealed superblob structure and the closed set declared below" with no narrative
   channel. No `STANDING`/branch token is admitted by any declared field. **Accounting gap (F-3):**
   `S3`'s `target_safety_validation_ref` (required by `P24`, line 408; named at lines 1244 and 1110) is
   neither in §7.3's echo set nor in §7.4's producer-authored list, so its authorship home is undeclared. It
   is not shown to select or weaken any policy in this revision — target safety has no predicate, node or code
   here (§14.4) — so this is an accounting/consistency gap, not a live election channel.
5. **Remaining self-referential hash fixed point — NONE.**
   §3.1 194–197, §8.2 517–522, §8.6, §9.1, §9.6, `P5b`, `P16`, `V-16` all keep `S7`/`B` SHA, `B` tree SHA
   and member blob ids out of their own trees; `S10` excludes itself and `S13`'s SHA; `S13`'s SHA is recorded
   only in the tracked run ledger, which is not a package member (only `S8`, `S11`, `S12`, `S10` are added
   paths) — so the ledger↔`S13` pair is a forward record, not a cycle.
6. **False statement about the repository — TWO found** (BLK-1 and BLK-2); everything else checked true:
   §1's four authority blobs (`c0b665d7…`, `f0d070f6…`, `f6b89017…`, `1454b464…`) all match `git hash-object`;
   canonical `main` is `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`; §14.3's `verify-stage-b-sandbox.py:453`
   returns `V3_CERTIFICATION_WALK_NOT_YET_WIRED`; the verifier CLI `add_argument` surface is exactly
   `receipt, --repeat-receipt, --allow-real, --os-evidence-capture, --target-safety-artifact, --now,
   --certification-surface`; `stage-b-signed-controller.py:544` is `add_argument("--app", required=True)`;
   `stage-b-build-app.sh:11` re-runs discovery inline and `:23` is `echo "$APP"`;
   `ENTITLEMENT_ALLOWLIST_VIOLATION`, `O_EXCL` and `GENERATION_IDENTITY_COLLISION` match no implementation
   file; the fixture is 3 regular files / 4 directories / 0 symlinks; every §8.2–§8.5 measured number and the
   B1 constant reproduce exactly (payload whitespace-only = 767 bytes / `5427f063…`; payload with the DTD
   normalised to `https` + collapse + one newline = 768 bytes / `c6e5d058…` = B1; the verifier's captured
   slice likewise = `c6e5d058…`).

**Internal contradictions — four found**, all non-blocking except BLK-2 (which is the §1.1-row-16 claim):

- F-1 (§8.7 class membership): §8.7's `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` member list includes "the
  `CMS-Signature` elided bytes themselves; and the CMS `signingTime` and the certificate chain", while the
  same cell's Meaning column reads "Recorded at seal time and re-checkable **as recorded values** only", the
  same section's first table says of the CMS blob "The auditor can compare the **recorded** digest only", and
  §12.5 says the certificate chain is "retained **neither as bytes nor in any digest form**". Calling elided
  bytes and an unretained chain members of a `RETAINED_…` class is self-contradictory. The r5 tail sentence
  ("neither of which is recorded as a digest value and both of which are therefore outside `P20`'s domain")
  removes the `P20` consequence but not the class-membership wording. Pre-existing (identical in `dc5c2a33…`).
- F-2 (consumption terminology): §5.2 line 414 ("the design-record consumption record"), §13.1 line 1127
  ("`AUTHORITY_CONSUMPTION_NOT_RECORDED` (the design-record consumption record)") and §14.2 gate row 13
  ("omit the design-record consumption record") all use "consumption", against §10.4's new "There is **no**
  first-consuming-generation semantics, no keyed one-shot consumption". The code token is fixed, but the
  descriptive noun is now stale in three places outside the §10.4 edit.
- F-4 (§9.5 instrument attribution, new text): "It is **not** a field of any artifact … such a field would
  violate `I-12`, `V-12` and `V-18`." A hypothetical `retention_mode` field would be **consumed by `P20`**,
  and `V-12` tests only that each declared field "names a predicate or a stage obligation that exists in this
  document" (`V-12` PASS); `V-18`'s prohibited-token list is `od_1_reading`, `baseline_policy`,
  `supersession_permitted`, `generation_applicability`, `scope`, `STANDING` — `retention_mode` is not in it
  (`V-18` PASS); `I-12` forbids *unbound* fields, and a `P20`-consumed field is bound (`I-12` PASS). So the
  prohibition is normative but **no named instrument would detect its violation**.
- F-5 (§9.5 Mode A wording, new text): Mode A requires resolution "under that object's own declared
  reference class", while the same section's next paragraph says the `S10`-recorded commit/tree/blob
  identities "are object-database identities, recorded under `P5b` and not declared as §9.4 references, so
  `P19`'s class-tag rule does not apply to them". Operationally repaired by the following sentence ("Each
  resolves by its own object type") and by `P20`'s own row wording ("resolves through the applicable §9.4
  retained-object arm"), so the assignment is still total — but the two sentences read inconsistently.

Additional non-blocking observations (checked but not contradictions): F-3 (above), F-6 (above),
F-7 (§9.1's singular "lawful in-graph home is `S10`" for `S7`'s SHA vs §8.2's `identity.json` field and
`TABLE-EDGES` rows 15/23), F-8 (§3.1 "Named consumer(s)" cells omit declared consumers for `S2` (omits
`S8`), `S7` (omits `S11`) and `S8` (omits `S10`) — the stated rule is "at least one consumer", so `V-12`
still passes; the column simply reads as exhaustive), F-9 (the two mode-B key *names* are declared in §9.5
and §12.4, not in §8.2, although §8.3 row 8 makes "the enumeration of §8.2" the authority for
`identity.json`'s field set).

---

## 10. `A′` integrity (three principles, `OD-1(a)`-only, `DR-1`…`DR-9`)

- §2.1's three non-collapsible principles `(P-A)` path-is-not-identity, `(P-B)` digest-is-identity-only-for-
  measured-bytes, `(P-C)` retention-enables-re-measurement: **unchanged** — my section hashing shows §2
  byte-identical between `dc5c2a33…` and the frozen text.
- §2.2's `OD-1(a)`-only structural statement (no ruling artifact, no delta artifact, no resolver, no branch
  selector, no supersession machinery; no producer field can disable/weaken/re-target B1; no
  `od_1_reading`/`baseline_policy`/`supersession_permitted`/`generation_applicability`/`scope`/`STANDING`
  field): **unchanged**; the forbidden-token scan finds those tokens only inside prohibitions or the
  closed-by-removal dispositions.
- `DR-1`…`DR-9`: **unchanged** (all inside the byte-identical §2.2 table).
- Architecture selection **not re-opened**: §1.2's "does not reopen the architecture selection … A′ is the
  only candidate satisfying all three principles" is unchanged; the remediation's own text (§9.4/§9.5/§10.4)
  refines resolution mechanics only. No node, stage, rank, predicate, code, check or gate row was added or
  removed (measured: 12/9/5/10/28/3/29/29/21/21/8, all equal to revision 4's).
- The retained `S9 = commit B` measurement subject, `B1` byte-exactness, and `§10.2`'s supported-claim limit
  are untouched.

`A_PRIME_UNCHANGED = **YES**`.

## 11. Independent touched-section derivation

Own method: split each revision into blocks at every `#{1,4}` heading, hash each block's exact text
(heading included) with SHA-256, and compare maps. Reproduction:

```
r4 sections: 71   r5 sections: 71
only-in-r4: [('###', '10.4 Consumption record for the design record')]
only-in-r5: [('###', '10.4 Recording of the design record')]
CHANGED (10):
  ### 1.1 What revisions 3 and 4 change                080e7907f377ce37 -> ade0fc553f00e4c2
  ### 3.1 Nodes                                        ac4faf430ea3fda1 -> 8bcf15185719d007
  ### 4.2 Sub-stages                                    efd56fef45c9169d -> b296508a94ce82f8
  ### 5.2 Predicate table                              1b679f4e7a52f820 -> 4a89517c5c2c3c93
  ### 8.7 Elided members, and the two-class …           3bb7142ec64db695 -> 6e319b0e88ebcc41
  ### 9.4 Reference classes and resolution arms (P19)  84b358d8d23c4e0f -> 6e83ca4f85a64e17
  ### 9.5 Retention rule (P20)                         27862f630714775d -> ed4a419572e61f71
  ### 12.5 Honest statement of what is not retained    9726ba5c01aa98de -> 8bf0555733279a3f
  ### 13.1 Failure vocabulary (TABLE-CODES) …          880417ee4ef09930 -> bed962827b3ecb18
  ### 14.2 N8 — required Tier-1 implementation phase   a3f5d39391d4da39 -> b2f5cb611159b760
UNCHANGED count: 60
```

**`TOUCHED_SECTIONS_DERIVED = {§1.1, §3.1, §4.2, §5.2, §8.7, §9.4, §9.5, §10.4, §12.5, §13.1, §14.2}` (11)** —
exactly the parent's claimed 11 (the §10.4 heading change plus 10 body changes). **`TOUCHED_SECTIONS_UNCLAIMED
= NONE`**; **no claimed section failed to reproduce**. This matches the parent's own claim list
("§1.1 §3.1 §4.2 §5.2 §8.7 §9.4 §9.5 §10.4 §12.5 §13.1 §14.2") and the commit message's "Nothing else:
TABLE-EDGES, ranks, all §3.3 echoes, §8.4/§8.5 B1, §9.6, §9.7, §11, §12.1-§12.4, §12.6, §14.3/§14.4,
§15 V-1..V-21, §16, §17 and P22/P23 are untouched" — independently confirmed.

---

## 12. Verification battery summary (all values re-derived this lane)

```
counts        nodes 12 | conditional 0 | stages 9 | sub-stages 5 | rank groups 10
              edges 28 | non-edges 3 | predicates 29 | codes 29 | checks 21 | gate rows 21 | tables 8
              -> all 12 §3.3 echoes MATCH their named authority
V-7           predicate<->code bijection: 29 / 29 both directions, 0 orphans, 0 many-to-one
V-4/V-5       28 edges: 0 rank violations, 0 self-edges, 0 duplicate ordered pairs, 0 undeclared ranks
V-6           3 non-edges == enumerated equal-rank pair set, counts equal
V-10          27 predicates named by gate rows 1-18 + P22 (row 19) + P23 (row 20) = 29 -> 0 unguarded
tier honesty  all 29 §5.2 rows MACHINE_REQUIRES_TIER1; only V-21 is MACHINE_AVAILABLE_NOW (declared exception)
§13.1         added = 7 (exactly as enumerated), removed = 11, 33 - 11 + 7 = 29 = row count
forbidden     1 arrow occurrence (the ban itself); 0 /Users/...; forbidden sentences only inside §2.1/§10.5
              prohibition lists; no STANDING/branch field in any declared schema
A′/identity   §2.x byte-identical to revision 4; 4 authority blobs match; main = e551bec3...
fixture       17/17 independently re-derived §8.2-§8.5 numbers, incl. B1 = c6e5d058... from the retained bytes
```

---

## 13. Findings and verdict

### Blockers

- **BLK-1 — `SPEC_SELF_IDENTITY_STALE` / self-falsifying row-16 sentence (record honesty; `FALSE_CLAIM` species of `MB-C1`).**
  Line 1 and line 6 declare "**REVISION 4**" and "**Revision identity:** **REVISION 4** — the
  spec-representation normalization of revision 3. Supersedes revision 3"; the same revision-4 bytes are
  frozen at blob `dc5c2a33dec4766c20cdade384066cb6f838a4ba` / 1328 lines, and the frozen artifact under
  review is a different revision (commit `4addd9c2` "gate0(spec-r5)", blob `c35416c9…`, 1395 lines).
  Line 64 (row 16) then asserts: "**this revision maintains **no** changed-section list at all**". That
  sentence is false under either identity reading: if "this revision" is the revision the document names
  (revision 4), revision 4's frozen bytes **do** contain such a list (the very list this remediation
  deleted); if "this revision" is the artifact actually frozen, the identity header misstates the artifact.
  This is a normative-prose falsehood introduced by this remediation, in the cell the remediation rewrote,
  and it is exactly the `MC-4`/`MC-5`/`MB-C1` "a record asserts something its own subject contradicts"
  class. Minimal fix (parent's call): update the identity header/§1.1 section title to the new revision, or
  re-scope the "this revision" sentence.
- **BLK-2 — §1.1 row 16's surviving universal claim about §3.3's authority cells is false (`FALSE_CLAIM`).**
  Line 64: "the §3.3 echo table's authority cells **now cite the stable identifier**". Measured against the
  12 authority cells of §3.3 (lines 221–232), only 8 cite a backticked stable identifier
  (`TABLE-NODES`, `TABLE-STAGES`, `TABLE-EDGES`, `TABLE-NONEDGES`, `TABLE-PREDICATES`, `TABLE-CODES`,
  `TABLE-VERIFICATION-CHECKS`, `TABLE-TIER1-GATE`). Four do not: "Conditional nodes → §3.2", "Sub-stages →
  row count of the §4.2 sub-stage table", "Rank groups → distinct ranks in §4.3", "Load-bearing
  machine-readable tables → row count of the table directory in §17". §3.3's own preamble excuses the first
  and third ("except the two whose authority is a set declared in prose"), a qualification row 16 omits;
  the Sub-stages authority is covered by the stable id `TABLE-STAGES` (per the §17 directory) yet the cell
  does not cite it, and the §17 directory itself has no id in its own table. A universal claim that is false
  in at least two of its twelve instances — the same defect shape as the deleted changed-section list. Fix:
  delete the sentence or qualify it exactly (the two prose-set rows and the two non-identifier cells).
- **BLK-3 — §9.5's new false instrument attribution leaves the anti-selector guard unenforced.**
  Lines 744–745: "no artifact of this design carries a retention-mode, class or exemption field; such a
  field would violate `I-12`, `V-12` and `V-18`". As shown in F-4, a `retention_mode` field consumed by
  `P20` passes `I-12`, passes `V-12` and is not a `V-18` token. The normative prohibition ("No artifact
  field, label, flag or narrative selects, proposes or exempts a mode") is therefore stated but is the one
  part of the `FV2-B1` remedy with no working instrument — a future revision could add such a field and
  still pass every `DOCUMENT_CHECK`. Fix (parent's call): add the field-name class to `V-18`'s list, or
  state the true enforcing invariant instead of the three citations.

### Non-blocking findings (do not, in this lane's judgement, falsify any requirement family)

`F-1` §8.7 retained-class membership vs §8.7/§12.5 elision and non-retention statements (pre-existing,
partially repaired by r5). `F-2` residual "consumption record" terminology in §5.2/§13.1/§14.2 vs §10.4.
`F-3` `S3`'s `target_safety_validation_ref` has no declared authorship home in §7.2/§7.3/§7.4 (pre-existing).
`F-5` §9.5 Mode A "declared reference class" vs "not declared as §9.4 references" (new text, operationally
repaired). `F-6` `P20`'s domain is content-defined over `S11`/`S12` whose field sets are not enumerated — an
extra digest-shaped non-object value would satisfy neither mode (recommend scoping). `F-7` §9.1's singular
`S7`-SHA home. `F-8` three §3.1 consumer cells omit declared consumers (rule is "≥1", so no violation).
`F-9` the two mode-B key names are declared in §9.5/§12.4 rather than in §8.2's authoritative enumeration.

### Verdict

Both named revision-4 blockers are genuinely closed on the frozen text: **`MB-C1` = CONFIRMED**
(the changed-section list is deleted and no enumeration survives) and **`FV2-B1` = CONFIRMED** (`P20`'s
two-mode assignment is total, exclusive and empirically satisfiable, with §9.4 arm (c) covering the tree
identity that previously failed). Every previously closed family re-derives clean, `A′` is untouched, and my
independent touched-section set equals the parent's 11 exactly. Nevertheless the remediation introduced a
self-falsifying record-honesty sentence (BLK-1), left a second false universal claim in the row it rewrote
(BLK-2), and attached a false instrument citation to the new anti-selector rule (BLK-3). Because two of the
three are `FALSE_CLAIM`-class defects in normative prose — the exact species this run exists to eliminate —
the honest adversarial verdict is **`CV4_BLOCKED`**, with the note that all three fixes are textual and
narrow.

---

## 14. Envelope

```
LANE_ID / STATUS / BRANCH / BASE_SHA / HEAD_SHA / MEMO_PATH / MEMO_COMMIT
SPEC_FREEZE_COMMIT_VERIFIED / SPEC_BLOB_VERIFIED / SPEC_SHA256_VERIFIED / SPEC_LINES_VERIFIED
VERDICT = CV4_BLOCKED
MB_C1_CLOSURE = CONFIRMED
FV2_B1_CLOSURE = CONFIRMED
MB_A_TO_H = CLOSED
MB_1_TO_13 = CLOSED
P_MB_1_TO_18 = SATISFIED
R_1_TO_6 = CLOSED
S1_T1_T2 = CLOSED
UNSATISFIABLE_PREDICATE_REMAINS = NONE
ORPHAN_CODE = NONE
VALUE_SATISFYING_NEITHER_MODE = NONE
PRODUCER_SELECTABLE_SECURITY = NONE
FALSE_STATEMENT_ABOUT_REPO = BLK-1 (self-identity/stale "this revision" row-16 sentence), BLK-2 (row-16 §3.3 authority-cell over-claim)
INTERNAL_CONTRADICTIONS = F-1, F-2, F-3, F-4 (=BLK-3), F-5, F-7
A_PRIME_UNCHANGED = YES
TOUCHED_SECTIONS_DERIVED = {§1.1, §3.1, §4.2, §5.2, §8.7, §9.4, §9.5, §10.4, §12.5, §13.1, §14.2}
TOUCHED_SECTIONS_UNCLAIMED = NONE
SPEC_MODIFIED = NO
BLOCKERS = BLK-1, BLK-2, BLK-3
```

## 15. Lane hygiene

- Files written: exactly one — this memo.
- Commands run: read-only (`git rev-parse/rev-parse --show-toplevel/rev-parse --abbrev-ref/hash-object/
  cat-file/ls-files/show/diff/log/status/worktree list`, `shasum`, `wc`, `grep`, `sed`, `find`, `ls`,
  inline `python3` reading repo/fixture bytes) plus the single `git add`/`git commit` of this memo.
- No build, sign, live probe, provider/cloud call, model download, dependency install, network request, or
  destructive git. No nested subagent. No plan written. The spec and all repository content are byte-unchanged
  by this lane (`SPEC_MODIFIED = NO`).
- The concrete team identifier observed at `teamOffset` in the fixture is deliberately **not** transcribed,
  per §12.6's forward rule for new tracked documents.
