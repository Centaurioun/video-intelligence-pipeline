# RR4 — Record Honesty / Completeness Certification

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-remediation`
**Lane:** `RR4` — independent `REVIEW_ONLY` certifier, record honesty / completeness
**Scope class:** certification memorandum only; **no remediation performed in this lane**
**Verdict:** **`RR4_BLOCKED`** (five material blockers; see §12)

---

## 1. Isolation preflight (verbatim, with path placeholders)

```
repository_root=<repo-root>
worktree_path=<repo-root>-lanes/RR4
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-remediation/RR4
base_sha=6b4ee26483ccadb399483f039d3901d00740f42a
head_sha=6b4ee26483ccadb399483f039d3901d00740f42a
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/lanes/RR4-record-honesty-completeness.md
```

**Placeholder disclosure, stated explicitly.** `<repo-root>` and `<user-home>` are **placeholders for the
two absolute local path values**. `<repo-root>` stands for the absolute path of the Gate-0 controller
repository (directory basename `video-intelligence-pipeline-gate0`); `<user-home>` stands for the local
home-directory prefix. Both concrete values are **deliberately not transcribed** into this file: this
lane's own hard prohibition forbids transcribing a concrete local username or home prefix into any file it
writes, and §12.6 of the certified subject imposes the same forward rule. The worktree path is the
repository-root placeholder with the suffix `-lanes/RR4`.

`head_sha == base_sha`, therefore the mandated `STOP`-and-write-`BLOCKED` condition did **not** fire; this
memo is a full certification attempt, not a preflight block. Every command was run with cwd
`<repo-root>-lanes/RR4`. `git status --porcelain` was empty at start.

## 2. Effective model / reasoning verification (from this lane's own DSH session descriptor)

Read from my own session record `<user-home>/.dsh/sessions/…/<session-id>/session.v3.jsonl.zstd`
(decompressed read-only), record `type: "subagent/descriptor"`:

| Field | Observed |
|---|---|
| `agentProvider` | `deepseek-official` |
| `agentModel` | `deepseek-flash` |
| `agentReasoningEffort` | `high` |
| `mode` / `origin` / `delegationDepth` | `continuable` / `subagent` / `1` |
| sandbox / approval | `danger-full-access` / `never` |

**VERIFIED EFFECTIVE: `deepseek-official` / `deepseek-flash` / reasoning `high`** — matches the spawn
contract and `AGENTS.md` rule 21 for a certification lane.

## 3. Subject verification (frozen candidate) — all five identifiers MATCH

| Item | Required | Re-derived | Verdict |
|---|---|---|---|
| `SPEC_PATH` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | same | MATCH |
| `SPEC_BLOB` | `7778b5cf57653e9eee1ec102031096c5d9446400` | `git rev-parse HEAD:<path>` → same | MATCH |
| `SPEC_SHA256` | `763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179` | `shasum -a 256` → same | MATCH |
| `SPEC_LINES` | `1251` | `wc -l` → `1251` | MATCH |
| `DESIGN_RULING_PATH` / `DESIGN_RULING_BLOB` | `…/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` / `8259d48aac1bac40878a5288fc70e95f353431ac` | same | MATCH |
| `COORDINATOR_STATE_BLOB` | `d970489b68a9c28b4e44cb2ab989237ab3adb5d6` | same | MATCH |

The frozen commit `6b4ee26483ccadb399483f039d3901d00740f42a` is `HEAD`, its parent is the recorded
spec-writing base `d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1`, and the turn's changed-path set versus that
base is exactly ten files (five RCA/state lane memos, the run ledger, the remediation closeout, the
reconciled state surface, the design ruling, the spec). No untracked file exists under the remediation run
directory or the new rulings directory.

## 4. Scope 1 — mechanical re-count of every count-bearing surface

Re-derived by parsing the frozen bytes (not by trusting any prior figure). Column "echo" is §3.3's
declared value; "other statements" lists every other place in the document that states or references the
number.

| Surface | §3.3 echo | Independently re-derived | Other statements in the document | Result |
|---|---|---|---|---|
| §3.1 nodes | 12 | **12** (`S0,S1,S2,S3,S4,S7,S9,S8,S11,S12,S10,S13`) | §3.2 "All twelve nodes of §3.1" | MATCH |
| §3.2 conditional nodes | 0 | **0** ("This revision declares no conditional node") | — | MATCH |
| §4.1 stages | 9 (`N0`…`N8`) | **9** | §4.1 "That table has nine rows" | MATCH |
| §4.2 sub-stages | 5 | **5** (`N4a,N4b,N6a,N6b,N6c`) | §4.2 prose | MATCH |
| §4.3 rank groups | 10 (ranks 0…9) | **10** distinct ranks | §4.3 "**Ten rank groups.**" | MATCH |
| §4.4 edges | 28 | **28** rows | §17 "the 28-row dependency edge table" | MATCH |
| §4.5 non-edges | 3 | **3** rows | §17 "the 3-row declared non-edge table" | MATCH |
| §5.2 predicates | 29 | **29** rows (`P1,P2,P3a,P3b,P4,P5a,P5b,P6…P17,P18a,P18b,P18c,P19…P25`) | §17 "the 29 predicates"; §3.3 sub-identifier decomposition `25+1+1+2 = 29` | MATCH |
| §13.1 codes | 29 | **29** rows, 0 duplicates | §13.1 heading "29 codes"; §17 "the 29 failure codes" | MATCH |
| §6 invariants | 12 (`I-1`…`I-12`) | **12** | §6 "Twelve invariants" | MATCH |
| §15 checks | 21 (`V-1`…`V-21`) | **21** | §15 "`V-1`…`V-21`"; §17 "21 verification checks" | MATCH |
| §14.2 gate rows | 20 | **20** | §17 "the 20-row `N8` gate" | MATCH |
| §17 load-bearing tables | 6 | **6** enumerated | §17 enumerates exactly six | MATCH |

**§1.1's historical claim about revision 2 is independently confirmed.** §1.1 row 4 states that revision-2
`V-8`/`V-9` declared 27/34 against 26/33 predicates/codes. From the revision-2 blob
`1c0bc3e95ceee06935f35fae407ea01389ca9550` (`git show d6a3b10:<spec>`): **26** `P`-rows, **33** code rows,
`V-8` expected **27**, `V-9` expected **34**. Claim TRUE.

**Naive token-shape scan — explicit note (required).** A token-shape scan over §13.1's code column
over-counts a digit-bearing code token:

```
grep -oE '[A-Z_]{4,}'   (over the 29 §13.1 code tokens) -> 30 tokens   (rows = 29, over-count = +1)
grep -oE '[A-Z][A-Z_]{3,}'                              -> 30 tokens   (over-count = +1)
grep -oE '[A-Z0-9_]{4,}'                                -> 29 tokens   (no over-count)
```

The +1 arises because `GENERATION_B_TIER1_GATE_UNMET` is split at its digit into
`GENERATION_B_TIER` + `_GATE_UNMET`. §15's `V-9`/`V-11` instruction to count **by row, not by token
shape** is therefore correct and necessary. However `V-9`'s stated *reason* is false — see `MB-α` in §12.
**Two** code tokens in this revision contain a digit: `S8_NOT_RETAINED_EXACTLY` and
`GENERATION_B_TIER1_GATE_UNMET`. Revision 2 had exactly **one** digit-bearing code, so the parenthetical is
a stale revision-2 cell carried unmodified.

**One stale cell in the §3.3 table itself (non-blocking, `NB-1`).** §3.3's "Checked by" cell for
*Dependency edges* names `V-5`. `V-5`'s method ("scan §4.4 for `CONSUMER == CONSUMED`,
`CONSUMER_RANK ≤ CONSUMED_RANK`, repeated ordered pairs") contains no count; the count-bearing row is
`V-4` ("require the row count to equal §3.3's declared edge echo"), and §15's own count-bearing list
(`V-1, V-2, V-3, V-4, V-6, V-8, V-11, V-13, V-14, V-15`) excludes `V-5`. The declared value 28 is correct
everywhere; only the instrument attribution is stale.

## 5. Scope 2 — verification-instrument audit (`V-1` … `V-21`)

| Row | Class | Method can produce Expected? | Notes |
|---|---|---|---|
| `V-1` | `DOCUMENT_CHECK` | YES | re-counts §3.1 rows vs §3.3 node echo; 12 = 12 |
| `V-2` | `DOCUMENT_CHECK` | YES | re-counts §4.1/§4.2 and §3.2 conditional nodes; 9/5/0 |
| `V-3` | `DOCUMENT_CHECK` | YES | 10 distinct ranks; every §4.4 rank value (0…9) appears in §4.3; 0 undeclared |
| `V-4` | `DOCUMENT_CHECK` | YES | re-derived: 28 rows, **0** rank violations, 0 self edges, 0 duplicate ordered pairs |
| `V-5` | `DOCUMENT_CHECK` | YES | not count-bearing (see `NB-1`); its own subject returns 0 |
| `V-6` | `DOCUMENT_CHECK` | YES | equal-rank pairs needed = `{(S1,S3),(S1,S4),(S3,S4)}` = the 3 declared rows; set equality holds |
| `V-7` | `DOCUMENT_CHECK` | YES | predicate↔code map is a strict bijection: 29/29 both directions, 0 orphans, 0 many-to-one |
| `V-8` | `DOCUMENT_CHECK` | YES | re-counts §5.2 `P`-rows; 29 |
| `V-9` | `DOCUMENT_CHECK` | Expected yes, **Method text false** | count/duplicate/empty-cell expectations are satisfiable; the embedded claim "exactly one code token … contains a digit" is **false** (two do) → **`MB-α`** |
| `V-10` | `DOCUMENT_CHECK` | **NO** | `P22` is named by **no** §14.2 row → the stated Expected "zero unguarded" is not producible (28/29) → **`MB-β`** |
| `V-11` | `DOCUMENT_CHECK` | YES | re-counts §13.1 by row; 29 |
| `V-12` | `DOCUMENT_CHECK` | YES | all 12 §3.1 rows carry a non-empty named-consumer cell; all 29 §13.1 `Reachable because` cells non-empty; schema tables name existing predicates/stages |
| `V-13` | `DOCUMENT_CHECK` | YES | re-counts §15 `V`-rows; 21 |
| `V-14` | `DOCUMENT_CHECK` | YES | re-counts §14.2 rows; 20 |
| `V-15` | `DOCUMENT_CHECK` | YES | re-counts §17's six named tables |
| `V-16` | `MACHINE_REQUIRES_TIER1` | not executable at this base; class honest | correctly declared as not executed; no §14.2 capability exists |
| `V-17` | `DOCUMENT_CHECK` | YES | §9.4 declares four classes + arm (c) and no rule resolving a commit SHA as a file path |
| `V-18` | `DOCUMENT_CHECK` | unit mismatch | Method is field-based and executable; Expected is phrased as "zero occurrences", and `STANDING` occurs inside the stated domain at §7.4 line 468 (plus `scope` in §12 headings) → **`NB-2`** |
| `V-19` | `DOCUMENT_CHECK` | YES | §7 verifier-derived/echo rule, §10.1 separate runtime-policy decision, decision-record id cited by §2.2 |
| `V-20` | `DOCUMENT_CHECK` | **YES** | placeholder scan over the whole document (excluding its own method cell) returns **0** hits for `TBD/TODO/FIXME/XXX/PLACEHOLDER`; the row declares its own exclusion → **positive**; its stated rationale is nonetheless inaccurate (`NB-3`) |
| `V-21` | `MACHINE_AVAILABLE_NOW` | YES, class honest | its four subjects resolve: the four §1 authority blobs match byte-for-byte and the §7.2 authority path resolves |

**Count-bearing rows re-count their tables (confirmed).** All ten rows listed by §15's honest-limits
paragraph (`V-1, V-2, V-3, V-4, V-6, V-8, V-11, V-13, V-14, V-15`) name the table they count, and every
one of their results matches my independent count. No count-bearing `V` row asserts a copied literal.
**`V-23`-class obligation that follows.** `V-9`'s method text and `V-10`'s coverage expectation are
exactly the "method cannot produce the stated Expected" class: before the frozen candidate can be treated
as certifiable, (i) `V-9`'s digit parenthetical must be corrected to "two code tokens contain a digit; the
+1 over-count comes from the one the token-shape scan splits", and (ii) either a §14.2 row must name `P22`
or `P22` must be removed/re-scoped so that `V-10` can return zero. The ledger's blanket row
"`V-23`-class self-falsifying check rows | 0 | 0 | PASS" is therefore **false** against the frozen bytes.

## 6. Scope 3 — `MEASURED` claims versus fixture and repository

All fixture figures were re-measured read-only by parsing the preserved local Stage-B fixture at
`<repo-root>/.stage-b-build/StageBSandboxRunner.app` (static byte analysis; `codesign` was **not**
executed).

| Spec claim | Independent re-measurement | Verdict |
|---|---|---|
| fixture = 3 regular files / 4 directories / 0 symlinks | 3 files, 4 directories, 0 symlinks | CONFIRMED |
| member sizes `259,392 / 514 / 2,200 / 52 / 892 / 811 / 481` | all seven exact | CONFIRMED |
| member sum `264,342` | `259392+514+2200+52+892+811+481 = 264,342` | CONFIRMED |
| `265,101 = 264342 + 759` | arithmetic exact | CONFIRMED (subject existence: see `NB-4`) |
| `LC_CODE_SIGNATURE` `dataoff=259,392`, `datasize=20,464`, **region** ends at EOF | `259392+20464 = 279856 =` file size; region ends at EOF TRUE | CONFIRMED |
| superblob `0xfade0cc0`, length `7,248`, count `5` | exact | CONFIRMED |
| five blob offsets `52, 944, 1,164, 1,975, 2,456`; last ends at `7,248` | exact; derived lengths `892/220/811/481/4792` equal each blob's own header length | CONFIRMED |
| superblob does **not** end at EOF; `20,464 − 7,248 = 13,216` zero padding, disclosed | 13,216 trailing bytes, **all zero** | CONFIRMED |
| index = `12 + 5×8 = 52` bytes; each entry carries only `(type, offset)`, never a length | measured entries `(0,52) (2,944) (5,1164) (7,1975) (0x10000,2456)`; lengths derivable from header/next offset/superblob length | CONFIRMED |
| `CodeDirectory` `hashType=2`, `hashSize=32`, `nCodeSlots=16`, `nSpecialSlots=7`, `codeLimit=259392`, page size `2^14` | all exact | CONFIRMED |
| 16 code slots cover `[0, codeLimit)` and are independently re-verifiable | all 16 recompute from `data[i·16384 : min((i+1)·16384, 259392)]` | CONFIRMED |
| special slots −1/−2/−3/−5/−7 bound | `Info.plist`, `Requirements` (220 B), `CodeResources`, `Entitlements` blob (811 B), `DER-Entitlements` (481 B) all match | CONFIRMED |
| slot −5 pre-image is the **811-byte blob**, not the 803-byte payload | slot −5 == sha256(blob) TRUE; slot −5 == sha256(payload) **false** | CONFIRMED |
| `Entitlements` payload = 803 B; byte-identical to the standalone rendered file (`3a2c93d0…`) | payload 803 B, sha256 `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1`; equals the standalone `.entitlements` file byte-for-byte | CONFIRMED |
| `S8` slice 767 B + 1 newline = 768 B, sha256 `c6e5d058…` = B1 constant | transform → 767 B slice, 768 B total, sha256 `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` | CONFIRMED |
| `parsed(S8) == parsed(payload)` | both parse to the same three permitted keys | CONFIRMED |
| §9.7 renderer emits exactly the three permitted keys | sealed payload key set == the three declared keys | CONFIRMED |
| `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` = `7620baf7…` | `sha256(CodeDirectory)` = `7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc` | CONFIRMED |
| team identifier structurally embedded (10 chars at `teamOffset`) | `teamOffset=145`, 10-character value present in the retained blob | CONFIRMED (value not transcribed) |
| `CodeResources` has empty `files`/`files2` | both `{}` | CONFIRMED |
| §12.2 eight `roots.*` + two dependency lists + effective write root match the renderer | `scripts/stage-b-render-entitlements.py:15-19` uses exactly those eight, those two lists, and `roots.output` | CONFIRMED |
| §14.3 `verify-stage-b-sandbox.py:453` → `V3_CERTIFICATION_WALK_NOT_YET_WIRED` | exact line | CONFIRMED |
| §14.3 verifier CLI argument surface | exactly `receipt, --repeat-receipt, --allow-real, --os-evidence-capture, --target-safety-artifact, --now, --certification-surface` | CONFIRMED |
| §14.3 `stage-b-signed-controller.py:544` `add_argument("--app", required=True)` | exact line | CONFIRMED |
| §14.3 `stage-b-build-app.sh:23` `echo "$APP"` | exact line | CONFIRMED |
| §14.3 "the entitlement-allowlist code exists nowhere" | `ENTITLEMENT_ALLOWLIST_VIOLATION` matches 0 files under `scripts/ src/ macos/` | CONFIRMED |
| §14.3 C07 takes a caller-supplied inventory, defaulting to `NOT_OBSERVED`/`SIGNED_BUNDLE_NOT_PRESENT` | `scripts/target-safety-validate.py:123-129` | CONFIRMED |
| §14.4 `derive_target_safety_state` takes no inventory parameter | signature `(*, artifact, receipt_intent_label, run_config_digest, receipt_schema_version, now)` | CONFIRMED |
| §5.2 note: `O_EXCL`, seal, consumption record, generation-identity derivation, allowlist code all absent | 0 implementation-file matches for `O_EXCL`, `SEAL_IDENTITY_HOME_INCOMPLETE`, `GENERATION_IDENTITY_COLLISION`, `ENTITLEMENT_ALLOWLIST_VIOLATION`, `AUTHORITY_ECHO_MISMATCH` | CONFIRMED |
| §10.3 `commit.gpgsign=true`, no allowed-signers file, recent commits unsigned | `true`; `gpg.ssh.allowedSignersFile` unset; recent commits verify `%G? = N` | CONFIRMED |
| §12.4 implemented secret scan matches credential patterns only, no email/personal-name pattern | `scripts/verify-workspace.sh:228-236` — nine credential/key patterns only | CONFIRMED |
| §12.4 (second) team identifier cannot be erased without destroying the CDHash pre-image | consistent with the measured structural embedding | CONFIRMED |
| §8.3 second total: `MEASURED` for a **759-byte** `identity.json`; zlib-6 of the members `70,154 B` | no `identity.json` instance exists anywhere (`find` → none); independent zlib-6 of members 1–7 = **69,704 B**, and **69,717 B** with a 759-byte tail appended | **SECOND-HAND / NOT REPRODUCED** → `NB-4` |
| §17 "the exact line count is recorded there and in the turn's final report" | ledger §11.1 records `1251`; the turn's final report (remediation closeout) records no line count | pointer partially unsatisfied → `NB-5` |

## 7. Scope 4 — no stale repository metrics

**CONFIRMED.** The normative specification contains **no** mutable repository-wide file count or byte
total presented as current. A scan for the revision-2 offenders (`8,011,923`, `8011923`, "tracked bytes",
"repository-wide", "% of the") returns **zero** hits. The only byte totals present are projection-format
figures (§8.3), which describe the evidence format rather than repository state. §17 explicitly declines to
assert the document's own line count as a fixed value, and the value it points to is genuinely recorded in
the remediation run ledger (`1251`, `MEASURED` at freeze). `MB-10`'s root cause is therefore reached.

## 8. Scope 5 — deterministic prior/current blocker-set closure

**Domain A `PRIOR_MATERIAL_SET` = 18.** The named final-review closeout
`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md` enumerates eighteen
parent-adjudicated groups, each labelled `P-MB-1`…`P-MB-18` (§"Material blockers", items 1–18). Count
re-derived: **18**. MATCH.

**Domain B `CURRENT_REMEDIATION_SET` = 13.** The named revision-2 closeout
`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md` enumerates thirteen
deduplicated material blockers `MB-1`…`MB-13` (§"Material blockers (deduplicated, thirteen)"). Count
re-derived: **13**. MATCH.

**Ledger disposition rows — exact.** Parsed with identifier-boundary regexes (so the naive `MB-<n>` scan
that also matches `P-MB-16`/`P-MB-18` was avoided; the exact token sets were re-checked with
`(?<![A-Za-z0-9-])`):

| Check | Result |
|---|---|
| `MB-1`…`MB-13` disposition rows in ledger §7 | **13**, identifiers exactly `MB-1`…`MB-13`, **0** duplicates, **0** missing |
| `P-MB-1`…`P-MB-18` disposition rows in ledger §8 | **18**, identifiers exactly `P-MB-1`…`P-MB-18`, **0** duplicates, **0** missing |
| Disposition rows naming an identifier outside either domain | **0** |
| `MB-<n>` tokens anywhere in the ledger with `n > 13` | **0** |
| `P-MB-<n>` tokens anywhere in the ledger with `n > 18` | **0** |

**CONFIRMED:** every member of both domains carries exactly one disposition row, and no row names an
identifier outside the two domains. `MB-11`'s replacement instrument (§16.2, two finite domains with the
identifier literal as normalization key) is deterministically runnable and is the instrument this scope
used.

## 9. Scope 6 — `MB-1`…`MB-13` closure against the frozen bytes

Assessed from the frozen spec bytes, not from the closeout's description.

| Group | Root cause as the closeout describes it | Reaches it? | Note |
|---|---|---|---|
| `MB-1` | team-identifier overclaim | **YES** | the only remaining occurrences of "no team identifier" are §1.1 (defect description), §10.5 (forbidden-sentence list) and §12.4 (explicitly false and forbidden); §12.4 states minimization plus the structural embedding |
| `MB-2` | stale verification counts | **PARTIALLY — `MB-α`** | every count *value* is now a re-counted echo (29/29 verified), but `V-9`'s digit parenthetical is a stale revision-2 count left uncorrected, and §3.3's edge "Checked by" cell names the wrong row |
| `MB-3` | unconsumed `generation_applicability` | **YES** | the field and the whole branch layer are absent; only historical mentions survive (§1.1, §2.2 3, `V-18`) |
| `MB-4` | producer-election channel | **YES** | §7 makes every authority value verifier-derived, `S3` echo-only, `P1`/`P2` fail closed |
| `MB-5` | unrealizable identity home | **YES** | §8.2/§8.6 put `B`'s commit SHA, tree SHA and member blob ids in `S10` only; `P5b` + `SEAL_IDENTITY_HOME_INCOMPLETE`; `V-16` checks zero self-reference |
| `MB-6` | mislabelled load-bearing transform | **YES** | exact `S8` bytes are the retained/bound object; the transform is `NON_LOAD_BEARING`/optional and is absent from `N8`, `P8`, §8.7 Class I and the §11 byte table |
| `MB-7` | self-falsifying literal grep | **YES** | the literal grep is deleted, no replacement grep is used, the property is proved structurally (§12.4 three-part proof). Historical counts independently confirmed: rev-2 freeze `01d4794` = 14 occurrences/14 lines/4 files (spec §12.4's "14" TRUE); remediation base `d6a3b10` = 34/31/9 (ledger `MB-7` TRUE); frozen candidate `6b4ee26` = 59/56/14, with no "0 hits" claim anywhere |
| `MB-8` | superblob-ends-at-EOF error | **YES** | measured exactly (region ends at EOF; superblob does not; 13,216 all-zero pad bytes disclosed) |
| `MB-9` | index-carries-length error | **YES** | measured `(type, offset)`-only entries and the derived-length rule; the "elided magic not recoverable" limit is stated |
| `MB-10` | stale repository-wide metrics | **YES** | §7 above: none present |
| `MB-11` | doubly defined completeness instrument | **YES** | `V-24` is replaced by §16.2's two finite domains; both are fully dispositioned |
| `MB-12` | rulings had only a rejected prose home | **YES** | the durable ruling exists at the §7.2 authority path, the spec cites it by decision-record id, and the state surface carries a forward reconciliation notice |
| `MB-13` | recurrence of the local-user-path class | **YES** | §12.6 gives the truthful scope + `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` + the forward placeholder rule; independently verified 0 new occurrences (§11 below) |

## 10. Scope 7 — `P-MB-1`…`P-MB-18` status honesty

The ledger's eighteen statuses were checked against the frozen bytes. Two of them overclaim:

- **`P-MB-4`** — status `CLOSED_BY_REVISION_3`, basis "two disjoint relation symbols; **the forbidden
  character appears only in the ban statements**". The frozen spec contains `→` on four lines: L254 (the
  ban statement), L48 (§1.1's revision-2 defect description), **L575 (§8.4, a normative classification
  sentence)** and **L814 (§11, a normative "Byte discipline" table row)**. The basis sentence is
  therefore false, and the ledger's companion static-check row "normative use of the forbidden arrow |
  0 | 0 | PASS" is a false `PASS` → **`MB-ε`**.
- **`P-MB-15`** — status `CLOSED_BY_REVISION_3`, basis "the prohibition now has a code
  (`RAW_DISCOVERY_RETAINED`) and a predicate (`P25`)". `P25` and the code do exist and §14.2 row 18 names
  `P25` correctly, but the spec's *own normative enforcement sentence* in §12.3 attributes enforcement to
  `P24` → **`MB-δ`**. The closure is substantively right and mis-cited in the normative text.

The remaining sixteen statuses are honest against the frozen bytes: `P-MB-1` (rank/edge consistency),
`P-MB-2` (equal-rank non-edge completeness — I re-derived the set equality), `P-MB-3` (edge questions
decided by §4.4 alone), `P-MB-5` (four reference classes + arm (c)), `P-MB-6` (candidate-identity model
removed with the branch layer), `P-MB-7` (no ruling artifact, B1 unconditional), `P-MB-8` (`STANDING`
absent from every vocabulary/predicate/branch — §2.2/§7.4/§12.4 record only bans and the structural
proof), `P-MB-9` (29/29 bijection), `P-MB-10` (both entitlement constants declared with C² authority),
`P-MB-11` (`P7` names the normative constant; no field parameterizes it), `P-MB-12` (four labels only, all
29 predicates `MACHINE_REQUIRES_TIER1`, none described as enforced), `P-MB-13` (gate table covers every
predicate **except `P22`**, see `MB-β`; no branch row), `P-MB-14`
(`STRUCTURALLY_ELIMINATED_BY_A_PRIME` — no lane found A′ impossible), `P-MB-16`
(`CLOSED_BY_REVISION_3_WITH_DISCLOSED_STRUCTURAL_RESIDUAL` — matches the frozen §12.4 disclosure exactly,
and the residual is real: the 10-character team identifier is inside the un-elidable `CodeDirectory`),
`P-MB-17` (every declared field has a consumer; `S6` no longer exists), `P-MB-18` (see `MB-α`/`MB-β`:
"every count-bearing check re-counts the table it names" is TRUE — all ten do — but "no check claims a
result its method cannot produce" is FALSE for `V-10`).

## 11. Scope 8 — privacy scan of this turn's files

**File set.** `git diff --name-only <base>...HEAD` is **empty**, because the spawn contract's `<base>`
equals `HEAD` in this REVIEW_ONLY lane. The turn's actual created/modified set was therefore re-derived as
the delta from the recorded spec-writing base: `git diff --name-only d6a3b10...HEAD` → **10 files** (five
lane memos under the remediation run directory, the run ledger, the remediation closeout, the reconciled
`COORDINATOR_STATE.md`, the new design ruling, the spec). `git status --porcelain --untracked-files=all`
over the remediation run directory and the rulings directory is empty: **no untracked file** to scan.

**Instrument and its capability proof.** Three patterns: (A) `/(Users|home)/[A-Za-z0-9._-]+` (local-user
path class); (B) `[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}` (email); (C) `CN=|Apple Development:|Developer ID|Common Name` (signer name/CN).
The instrument **is capable** of detecting the class: it fires on two known positives — the pre-existing
occurrence at `COORDINATOR_STATE.md` line 36, and the historical revision-1 memos `LANE-B`, `LANE-C`,
`LANE-D` (the `MB-13` residual).

**Results over the 10 turn files.**

| File | (A) local-user path | (B) email | (C) CN/personal-name |
|---|---|---|---|
| `lanes/RA-authority-ruling-state.md` | 0 | 0 | 0 |
| `lanes/RB-s9-identity-s8-graph.md` | 0 | 0 | 0 |
| `lanes/RC-privacy-measured-facts.md` | 0 | 0 | 0 |
| `lanes/RD-verification-completeness-record-honesty.md` | 0 | 0 | 0 |
| `lanes/S-STATE-coordinator-state-reconciliation.md` | 0 | 0 | 0 |
| `ledger.md` | 0 | 0 | 0 |
| remediation closeout | 0 | 0 | 0 |
| `COORDINATOR_STATE.md` | **1** | 0 | 0 |
| `rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` | 0 | 0 | 0 |
| frozen spec | 0 | 0 | 0 |

The single (A) hit in `COORDINATOR_STATE.md` line 36 is **pre-existing**: the identical line with the
identical value is present at the base `d6a3b10`, and ledger §10.1 discloses it as "pre-existing and
preserved under the history-preservation rule". It is therefore **not a new occurrence** and is correctly
recorded as a historical residual, not repaired by history rewriting.

**Conclusion: 0 new local-user-path occurrences, 0 email shapes, 0 CN/personal-name shapes.**
`MB-13`'s "no new recurrence" claim is independently confirmed. **No new privacy occurrence is a
material blocker.** (One wording defect in the closeout, `NB-6`.)

## 12. Scope 9 — no false `PASS`, and Scope 10 — no new architecture

### 12.1 No false runtime `PASS` (positive)

- The spec's status is `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_DRAFT` and it states "**No `PASS` is
  claimed** for Gate 0, Stage B, this specification, or any generation, and no runtime test is claimed to
  have been executed."
- The **28** `PASS` values in the frozen spec are all in §4.4's `CHECK` column. They are honest: I
  independently re-derived all 28 rows and found 0 rank violations, 0 self/future edges and 0 duplicate
  ordered pairs. No other `PASS` appears except two descriptions of the derived `target_safety_state`
  semantics and one historical-item quote.
- §15 declares `MACHINE_REQUIRES_TIER1` checks "**were not executed in this turn**".
- Every §14.2 `Exists today` cell is `NO` or `PARTIAL` — no unavailable capability is recorded as
  satisfied.
- No certification, no Gate promotion, no executed predicate is claimed anywhere in the spec, ruling,
  ledger or closeout. `LIVE_V3_PROBE`, `C12` and Stage B remain `NOT_EXECUTED` / `NOT_OBSERVED` /
  `NEEDS_WORK` in the reconciled state surface, and `CANONICAL_MAIN` is verified unchanged at
  `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` (local `main` == `origin/main`).
- **Exception:** the *ledger's* static-check table contains static-count `PASS` rows that are false
  (`MB-β`, `MB-γ`, `MB-ε`). Those are false static `PASS` claims, not runtime `PASS` claims.

### 12.2 No new architecture (positive)

**No correction in revision 3 alters A′.** The correction set is textual/structural: removal of the
`OD-1(b)` branch layer (`S5`/`S6`, the resolver, the selector), verifier-derivation of authority values,
the `S10` identity-home relocation, the exact-`S8` retention model, the privacy-scope restatement, and the
closure-domain replacement of `V-24`. The selected architecture remains
**A′ — privacy-reduced content-addressed CodeDirectory-anchored build-output evidence projection,
absorbed by the existing node `S9`** — and the ledger records the two reviewer proposals that **would**
have altered A′ (eliding the `CodeDirectory`; freezing the transform) as `REJECTED`. The architecture authority is unchanged, and no
lane found A′ impossible.

## 13. `NOT_OBSERVED` register (this lane claimed no runtime result)

`NOT_OBSERVED` in this lane: execution of any generation/stage/worker; commit `B`, `S9`…`S13` artifacts;
a `S10` manifest; `identity.json` (no instance exists in the repository or fixture); the payload→`S8`
transformation on a second independent fixture; `codesign` re-execution (measurements were taken by
static byte parsing instead); `V-16`'s `S7`/`S9`/`S13` topology check; the 227-row findings-matrix
contents (referenced only, not an input to any normative instrument here); provider/network activity;
model download; dependency install; protected media; Gate promotion; remote push; the remediation
closeout's `PENDING_CERTIFICATION` fields.

## 14. Findings

### 14.1 Material blockers (each one sufficient for `RR4_BLOCKED`)

**`MB-α` — `V-9`'s digit-token count is a stale, false cell (stale/false normative number in a
verification row; `MB-2` class).**
Frozen bytes: §13.1 has **29** code rows, of which **two** contain a digit —
`S8_NOT_RETAINED_EXACTLY` and `GENERATION_B_TIER1_GATE_UNMET`. `V-9`'s Method asserts "*exactly one* code
token in this revision contains a digit, so a token-shape scan over-counts". The parenthetical was true of
revision 2 (`git show d6a3b10:<spec>` → exactly one digit-bearing code) and is **false** in revision 3.
The operative instruction (count by row) and the over-count conclusion remain correct — the naive scan
`grep -oE '[A-Z_]{4,}'` does return 30 tokens for 29 rows, the +1 coming from the split of
`GENERATION_B_TIER1_GATE_UNMET` — but the stated reason is stale and wrong. Ledger §6's adjudication
("the remediated `V-9` keeps the **true** parenthetical"; "`CR1-C8` had it right") is therefore itself
false against current bytes, as is the ledger's static row "stale revision-2 counts remaining | 0 | 0 |
PASS". This is exactly the defect class revision 3 claims to have closed under `MB-2`/`P-MB-18`.

**`MB-β` — `V-10` cannot return its stated Expected: predicate `P22` is unguarded (self-falsifying
instrument).**
`V-10` requires "every `MACHINE_REQUIRES_TIER1` predicate of §5.2 is named by ≥1 §14.2 row … Expected:
zero unguarded". Mechanical scan of §14.2's 20 rows against §5.2's 29 predicate identifiers finds **28 of
29** named; **`P22` ("Tier-1 gate. Every §14.2 prerequisite exists and verifies") is named by no row** —
row 19 names `P23`, not `P22`. Consequently: (i) `V-10` as written returns 1 unguarded predicate, not 0;
(ii) §14.2's normative sentence "Every `MACHINE_REQUIRES_TIER1` predicate of §5.2 is named by at least one
row" is **false**; (iii) `P23`'s own coverage closure (`GATE_COVERAGE_INCOMPLETE`) would fire; and (iv) the
ledger's static row "predicates named by ≥1 gate row | 29/29 | 29 | PASS" is a **false `PASS`**. `P-MB-18`'s
status sentence "no check claims a result its method cannot produce" is therefore not achieved.

**`MB-γ` — ledger stale gate-row count with a false `PASS`.**
Ledger §11 records "tier-1 gate rows | **21** | **21** | PASS". The frozen spec declares **20** in three
independent places (§3.3 echo, §14.2 with exactly 20 rows, §17 "the 20-row `N8` gate"), and my re-count is
20. The ledger's observed *and* expected values are both stale by one, and the row asserts `PASS`. This is
a stale normative count plus a false `PASS` inside the frozen run record — the same class the revision
claims to close, surviving in the record that certifies the closure.

**`MB-δ` — §12.3 attributes the raw-discovery prohibition to the wrong predicate (false normative
cross-reference).**
§12.3's closing normative sentence reads "`P24` enforces this over the generation's tracked artifacts."
`P24` is **envelope-reference acceptance** (§5.2, failure code `ENVELOPE_REFERENCE_NOT_ACCEPTED`); the
raw-discovery prohibition is **`P25`** (`RAW_DISCOVERY_RETAINED`), and §14.2 row 18 names `P25` correctly,
as does ledger §8's `P-MB-15` basis. The frozen spec is therefore internally contradictory on which
predicate enforces a security-relevant prohibition, and a consumer implementing the §12.3 sentence would
implement and execute the wrong check over the wrong domain. `P-MB-15`'s `CLOSED_BY_REVISION_3` status
claims more than the frozen bytes achieve.

**`MB-ε` — the spec uses its own forbidden character in normative statements, and the ledger reports
`PASS` on it.**
§4.3 declares "The character `→` is **forbidden** in normative statements." The frozen spec contains `→`
at L254 (the ban itself), L48 (§1.1's revision-2 defect description), **L575 (§8.4: "The payload→`S8`
exact byte transformation is OPTIONAL / EXTRA evidence." — a normative classification)** and **L814
(§11's normative "Byte discipline" table row)**. Ledger §8's `P-MB-4` basis "*the forbidden character
appears only in the ban statements*" is false, and ledger §11's static row "normative use of the forbidden
arrow | 0 | 0 | PASS" is a **false `PASS`**. (Judgment recorded: L575/L814 use the arrow as a compound
name for the optional transformation rather than as a dependency/order relation; a reviewer could call the
*use* benign — but the ledger's basis sentence and its `PASS` are factually wrong regardless, which is the
record-honesty defect.)

### 14.2 Non-blocking findings

- **`NB-1`** §3.3's *Dependency edges* row names `V-5` in its "Checked by" column; the count-bearing row
  is `V-4` (and §15's own count-bearing list excludes `V-5`). The declared value 28 is correct.
- **`NB-2`** `V-18`'s Expected is phrased as "zero **occurrences**" while its Method is a **field**
  inspection; the token `STANDING` occurs inside V-18's stated domain at §7.4 line 468, and `scope`
  occurs in §12's headings and prose. The field-level method remains executable; the Expected's unit is
  wrong.
- **`NB-3`** `V-20`'s rationale ("its own method cell … would otherwise be its own only hit") is not true
  of the frozen method cell, which names no marker token. The row nevertheless returns **0** and does
  declare its own exclusion, so the instrument is sound.
- **`NB-4`** §8.3's second total labels a **759-byte, 17-field `identity.json`** (and the zlib-6 figure
  `70,154 B`) as `MEASURED`. No such manifest instance exists in the repository or fixture; revision-1
  `LANE-C` itself labels it a "*computed canonical form*". Independent zlib-6 over members 1–7 is
  **69,704 B**, and 69,717 B with a 759-byte tail appended, so the stated value is not independently
  reproducible (the concatenation order and manifest bytes are unspecified, so it is not proven false).
  Correct status: second-hand / `NOT_OBSERVED`, not `MEASURED` under the spec's own label definition
  ("read from repository bytes or the preserved local Stage-B fixture").
- **`NB-5`** §17 says the exact line count is recorded "in the remediation run ledger **and in the turn's
  final report**". The ledger records `1251`; the remediation closeout — the turn's final report, still
  `PENDING_CERTIFICATION` — records no line count. Forward obligation, not a false normative figure.
- **`NB-6`** The remediation closeout states "`MEASURED` 0 in every file this turn created or modified".
  The literal result is 0 **new** occurrences (correct), but the one *modified* file that retains a
  pre-existing occurrence is `COORDINATOR_STATE.md` line 36 — a fact the ledger §10.1 discloses precisely.
  The closeout wording conflates "0 new" with "0 in every modified file".
- **`NB-7`** §15's honest-limits sentence "a stale literal can no longer falsify a verification row" is
  over-broad: `V-9`'s stale literal digit count and `V-10`'s unproducible coverage expectation are
  counter-examples (see `MB-α`, `MB-β`).

### 14.3 Positive confirmations (independently re-derived)

1. All thirteen declared counts match their tables, and §1.1's revision-2 figures (26/33 predicates/codes
   with `V-8`/`V-9` at 27/34) are confirmed from revision-2 bytes.
2. `V-7`'s predicate↔code closure is a strict 29/29 bijection with zero orphans and zero many-to-one
   mappings; every §13.1 code maps to exactly one predicate.
3. `V-4`/`V-5`/`V-6` mechanics hold: 28 rows, 0 rank violations, 0 self/future edges, 0 duplicate ordered
   pairs, and the declared non-edge set is exactly the three equal-rank pairs.
4. Every count-bearing `V` row re-counts the table it names rather than asserting a copied literal.
5. The full preserved-fixture measurement set reproduces exactly (members, superblob layout, offset-derived
   lengths, `(type, offset)`-only index, all-zero 13,216-byte padding disclosed, `CodeDirectory` fields,
   16 code slots, special slots −1/−2/−3/−5/−7, the slot −5 blob-vs-payload precision, 803-byte payload
   byte-identical to the standalone rendered file, 768-byte `S8` with the B1 constant, CDHash
   `7620baf7…`, empty `CodeResources` files maps).
6. §12.2's renderer-consumption claim matches `scripts/stage-b-render-entitlements.py` byte-for-byte in
   the eight roots, the two dependency lists and the write root.
7. Every §14.3/§14.4/§5.2/§10.3 repository-state `MEASURED` claim re-checked true (script line references,
   CLI argument surfaces, implementation-absence greps, git signing configuration, C07 validator,
   `derive_target_safety_state` signature, credential-only secret scan).
8. Scope 4: no stale repository-wide metric, and no claim that such a value is recorded where it is not.
9. Both closure domains are exactly the required cardinalities (18 and 13) and are fully, uniquely
   dispositioned, with no identifier outside either domain.
10. Privacy: 0 new local-user-path occurrences and 0 email/CN shapes in this turn's ten files, with the
    scan instrument validated against known positives; the one occurrence in a modified file is
    pre-existing, disclosed and scoped out as a historical residual.
11. `V-20` returns zero and declares its own exclusion; `V-21`'s `MACHINE_AVAILABLE_NOW` label is honest
    and its five subjects resolve.
12. No runtime `PASS`, no executed predicate, no certification and no Gate promotion is claimed anywhere;
    unavailable capabilities are recorded as `NOT_OBSERVED` / `MACHINE_REQUIRES_TIER1` / `NO` / `PARTIAL`.
13. No correction in revision 3 alters architecture A′.

## 15. Verdict

Five material blockers in the record-honesty / completeness scope:

1. `MB-α` — `V-9`'s digit-token count is a stale, false cell (`1` versus the true `2`), uncorrected in the
   very revision that claims `MB-2` closed.
2. `MB-β` — `V-10` is self-falsifying: `P22` is named by no §14.2 row, so its Expected "zero unguarded" is
   not producible, and §14.2's completeness sentence is false.
3. `MB-γ` — ledger §11's "tier-1 gate rows 21/21 PASS" is a stale count with a false `PASS` against the
   spec's declared 20.
4. `MB-δ` — §12.3 attributes the raw-discovery prohibition to `P24` instead of `P25` (false normative
   cross-reference).
5. `MB-ε` — the spec uses its forbidden character `→` in normative statements (§8.4 L575, §11 L814) and the
   ledger reports `PASS` on "0 normative uses" while its `P-MB-4` basis is false.

**`RR4_BLOCKED`.** No remediation was performed in this lane; the lane wrote exactly one file.
