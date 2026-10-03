# FV4 — Complete Adversarial Requirements Review (certification lane)

**RUN_ID:** `run-20260920-gate0-recovery-evidence-dag-spec-final-certification`
**LANE_ID:** `FV4-complete-adversarial-requirements`
**BRANCH:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/FV4-complete-adversarial-requirements`
**WRITE_MODE:** `REVIEW_ONLY` — this memo is the only file written.
**ALLOWED_WRITE_PATHS:** `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/lanes/FV4-complete-adversarial-requirements.md`
**VERDICT:** **`FV4_BLOCKED`**

---

## 1. Preflight tuple (observed, not copied)

| Item | Observed value |
|---|---|
| repository_root | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/lanes/FV4-complete-adversarial-requirements` (`git rev-parse --show-toplevel`) |
| worktree_path | same as above; distinct from `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` and `/Users/yusuf/Repos/video-intelligence-pipeline` (never touched) |
| branch | `agent/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/FV4-complete-adversarial-requirements` |
| base_sha | `b3056550666bb683fb9715d691e2f05c75dc8d49` |
| head_sha | `b3056550666bb683fb9715d691e2f05c75dc8d49` (`git rev-parse HEAD` == BASE_SHA ✓) |
| write_mode | `REVIEW_ONLY` |
| allowed_write_paths | the single lane memo path above |

**Spec identity, from this worktree (`[C1]`):**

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

`SPEC_BLOB` MATCH · `SPEC_SHA256` MATCH · `SPEC_LINES` MATCH · branch MATCH · worktree MATCH · `HEAD == BASE_SHA` MATCH.
`git status --porcelain` was empty at preflight. Preflight PASSED; no blocker from identity.

## 2. Model / reasoning

| | Value | Evidence |
|---|---|---|
| Declared | `deepseek-flash` / reasoning `high` | lane contract |
| Effective | `deepseek-flash` / `reasoningEffort: "high"` | `[C14]` `zstd -dc ~/.dsh/sessions/…/06c775f1-…/session.v3.jsonl.zstd \| grep -o '"model"[^,]*'` → `"model":"deepseek-flash"`; `grep -o '"reasoning[^,]*'` → `"reasoningEffort":"high"` — **VERIFIED EFFECTIVE**, matches assignment |

`DSH_SESSION_ID=06c775f1-5d6c-413a-a42e-af853caa0216`; no escalation, no model change.

## 3. Read scope (read-only, this turn)

Certification subject: the frozen 1328-line spec blob `dc5c2a33…`, read in full from this worktree (all 1328
lines) and re-read as raw bytes at `/tmp` for mechanical checks.

Definition sources read: normalization ledger `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/ledger.md`
(§4, §5, §5.1, §6, §9, §9.1, §12.4, §12.7); revision-2 register
`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md` (§"Material blockers", §`P-MB-1`…`P-MB-18`);
final-review closeout `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md` (§"Material blockers (exact, classified)");
normalization closeout `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-normalization-closeout.md` (subject/identity block).

Git objects: revision-1/2/3/4 spec blobs, `/tmp/rev2.md` (`1c0bc3e9…`), `/tmp/rev3.md` (`7778b5cf…`), `/tmp/rev4.md`
(`dc5c2a33…`), the design-ruling record, `scripts/stage-b-render-entitlements.py`,
`src/gate0/feasibility/macos_stage_b_verdict.py`, `scripts/stage-b-signed-controller.py`, `scripts/verify-stage-b-sandbox.py`.

**No** live probe, provider call, network fetch, install, build, sign, media access, or nested subagent was performed.
The spec was never written to. No remediation of any kind was performed.

## 4. Method

Every prior closure claim was treated as a hypothesis to falsify. Each status below is re-derived from the frozen
bytes by a command actually run this turn. `NOT_OBSERVED` is used where I did not verify.

**Command tags used in the tables**

- `[C1]` preflight identity (above).
- `[C2]` `git diff 3dd8e16ef860be3241f373f01696bae08188876c b3056550666bb683fb9715d691e2f05c75dc8d49 -- <spec>` — the two hunks analysed in §7.
- `[C3]` `git cat-file -p 7778b5cf… > /tmp/a.md; git cat-file -p dc5c2a33… > /tmp/b.md` + per-section block comparison (heading-keyed) → changed-section set.
- `[C4]` graph battery: node rows / rank parse / edge-row rank validation / equal-rank pair enumeration / `→` census.
- `[C5]` predicate–code–gate battery: row counts, duplicate ids, predicate↔code bijection, gate-row predicate naming, ungated set.
- `[C6]` §3.3 echo re-derivation against each named authority table.
- `[C7]` `TABLE-CODES` set difference revision 2 (`/tmp/rev2.md` §12.1, 33 rows) vs revision 4 (§13.1, 29 rows).
- `[C8]` textual claim scans (forbidden sentences, absolute team-identifier claim, `derived at`, `S11`/`S10` digest cells, `P24`/`P25`, `V-9`/`V-18`, `STANDING` tokens, `TARGET_SAFETY_NOT_VALIDATED`, `/Users/…`, placeholders).
- `[C9]` git checks: `git hash-object` of the four §1 authorities; ruling-path resolution at HEAD / `d6a3b10…` / `7a1f75d9…`; `git log --all --diff-filter=A` for the ruling path.
- `[C10]` node consumer/home completeness; cross-reference inventory and unresolved-`§N.M` set.
- `[C11]` cross-reference **target** verification (§4.2 content vs the DR-6 claim; §8.2 content vs §1.1 rows 10–11).
- `[C12]` edit-2 artifact checks (ledger lines 44/576/637; closeout lines 48/50/56–57).
- `[C13]` §9.7 / §14.3 repository spot-checks.
- `[C15]` external-reference resolution check: heading inventory of the design-ruling record and `grep -n "6\.3"` against it.

Representative observed outputs are quoted in §6–§9.

---

## 5. Requirement closure tables

### 5.1 `MB-A` … `MB-H` (revision-3 certification residuals, revision-4 normalization)

| ID | What it was | Status | Evidence (command → observed) |
|---|---|---|---|
| `MB-A` | §15 `V-9` asserted a digit-bearing code-token count that §13.1 falsified, irrelevant to the check | **CLOSED** | `[C8]` `V-9` row reads: "one code row of `TABLE-CODES` = exactly one code token; no duplicate code token; each code row's `Evaluated at`, `Reachable because` and `Resulting branch` cells are non-empty. The instrument counts **rows and tokens**, and makes **no** claim about how many code names contain a digit". Regex `digit-bearing\|contains a digit` over the whole spec → `[]`. `[C5]` duplicate code tokens `0`. |
| `MB-B` | `P22` named by no gate row so `V-10`'s "zero unguarded" was unproducible; `P23` self-referential | **CLOSED** | `[C5]` `ungated predicates: []`; `row19: [['P22']]`, `row20: [['P23']]`, `row21: [[]]`; `P23 named by rows: [20]`, `P22 by: [19]`; §14.2 declares "four declared row kinds" and row 21 "names **no** predicate id". |
| `MB-C` | Frozen prior ledger §11 recorded false `PASS` rows / false closure bases | **CLOSED** (spec-side) | `[C6]` §3.3 echoes re-derived: tier-1 gate rows `21` = 21 rows; predicates `29` = 29 rows; distinct failure codes `29` = 29 rows; checks `21` = 21 rows. The spec repeats none of the frozen ledger's false values. |
| `MB-D` | A live absolute team-identifier claim contradicted by the retained `CodeDirectory` | **CLOSED** | `[C8]` the only occurrences of the absolute claim are the two *prohibitions* (L822 "must never be written", L912 "that claim is false and must never be written"); §12.4's field table row states the "declared, textual or convenience" rule only, and the single normative rule paragraph states minimization + the structural residual. |
| `MB-E` | §8.4 defined `S8` as derived from the retained payload, contradicting exact-byte retention | **CLOSED** | `[C8]` regex `derived at` → `[]`; §8.4 states "the exact bytes the verifier captures at `N5`" (`True`); §8.4 retains `NON_LOAD_BEARING` and P8 reads "The payload-to-`S8` **transformation** is not required by this predicate and is not a gate". |
| `MB-F` | §12.3 named `P24` for the raw-discovery prohibition; governing predicate is `P25` | **CLOSED** | `[C8]` `'P25' in §12.3` → `True`; census of `P24` → exactly two lines: L408 (its §5.2 row) and L1123 (gate row 17). |
| `MB-G` | §3.1 digest-home cells for `S2`/`S3`/`S4` said "digest in `S10`" | **CLOSED** | `[C8]` `'digest recorded in \`S11\`'` cells in §3.1 = `4`; `'digest in \`S10\`'` cells = `0`. `[C4]` regex `\|\s*\`S10\`\s*\|\s*\`S[1234]\`` over `TABLE-EDGES` → `[]`. `[C8]` `N6c` row: "may record `S0`, `S7`, `S8`, `S9` …, `S11`, `S12`". |
| `MB-H` | Composite: 8 sub-items (`MB-H.1`…`MB-H.8`) | **CLOSED** (all 8) | `.1` `[C6]` edge echo authority = "row count of `TABLE-EDGES` (§4.4)" checked by `V-4`; `.2` `[C8]` `'Indexed invariants' in spec` → `False`; `.3` `[C7]` mechanically added = exactly the 7 codes enumerated in §13.1; `.4` `[C7]` removed = 11 and `33 − 11 + 7 = 29` = actual code rows 29; `.5` `[C4]` `→` count = `1`, at L274 (the §4.3 ban statement itself); `.6` `[C10]` unresolved this-document `§N.M` = `[]`; four external refs remain (§6.3, §11.5, §15.3, §28) of which `§6.3` does not exist in the named record and §4.2/§8.2 point at the wrong section — **see `FV4-B2`**; `.7` `[C8]` `V-18` Expected = "zero bound occurrences … instrument is field-scoped, not text-scoped"; `.8` `[C8]` `V-20` Method/Expected self-consistent and domain-excluding. |

### 5.2 `MB-1` … `MB-13` (revision-2 register)

| ID | Defect (revision-2 register) | Status | Evidence |
|---|---|---|---|
| `MB-1` | Privacy overclaim / self-contradiction (team identifier) | **CLOSED** | `[C8]` see `MB-D`; single normative rule in §12.4, referenced elsewhere. |
| `MB-2` | Stale verification counts (`V-8` 27 vs 26; `V-9` 34 vs 33) | **CLOSED** | `[C5]`/`[C6]` predicates 29 = 29 rows; codes 29 = 29 rows; `V-8`/`V-9`/`V-11` each re-count the table they name. |
| `MB-3` | `generation_applicability` unbound normative field | **CLOSED (by removal)** | `[C8]` the token occurs only in §1.1 row 5 (historical revision-2 defect statement); it is not a field of any declared schema. |
| `MB-4` | Producer election survives (`S3` declared blobs not bound to verifier) | **CLOSED** | `[C8]` §7.1 "Authority values come only from repository authority … `S3` may **ECHO** these values; it may **never** DEFINE them"; `P1` compares every echo; §7.4 lists the only producer-authored values. |
| `MB-5` | Unrealizable identity home (`B`'s tree SHA / member blob ids inside `B`) | **CLOSED** | `[C8]` §8.2 "cannot carry `B`'s tree SHA … recorded **forward only**, in `S10` (§8.6)"; `[C4]` `TABLE-EDGES` row 24 = `S10 ⟸ S9 NAMES_COMMIT`; `[C8]` `P5b` states the rule. |
| `MB-6` | Load-bearing payload→`S8` transform mislabelled | **CLOSED** | `[C8]` §8.4 retains the `NON_LOAD_BEARING` classification; §14.2 gate table contains no `transformation` (`False`); P8 excludes it. |
| `MB-7` | Self-falsifying literal-`grep` instrument | **CLOSED** | `[C8]` grep census → only L57 (historical defect row), L947/L959/L960 (the deletion record: "The revision-2 instrument … is **deleted**, and no replacement literal `grep` is used"), L1124 (a gate row requiring a scan in a future implementation, not a claimed result). No live grep-result claim. |
| `MB-8` | "superblob ends exactly at EOF" false | **CLOSED** | `[C8]`/`[C11]` the measured statement is in §8.3 L542–548: "that **region** ends at EOF … the remaining `20,464 − 7,248 = 13,216` bytes of the region are **zero padding**". |
| `MB-9` | Index said to carry each blob's length | **CLOSED** | `[C11]` §8.3 L550–556: "**Each index entry carries only `(type, offset)`.** No index entry carries a length." |
| `MB-10` | Mutable repository-wide counts presented as current | **CLOSED (by deletion)** | `[C8]` regex `206` / `8,011,923` → absent; the only numeric corpora are the §8.3 fixture measurements and the derived count echoes. |
| `MB-11` | Non-deterministic completeness instrument (`V-24`) | **CLOSED** | `[C8]` §16.2 declares "exactly two" closure domains, `PRIOR_MATERIAL_SET` (18, key = the literal `P-MB-<n>`) and `CURRENT_REMEDIATION_SET` (13, key = the literal `MB-<n>`), instrumented as "a **membership check over two finite literal sets**". |
| `MB-12` | Authority provenance — split adjudication | **CLOSED** | `[C9]` the §7.2 design-record path resolves at HEAD; `[C8]` the record is cited by `decision_record_id` in §2.2/§2.3/§10.4/`P17`; §2.3 limits the claim to `DURABLY_RECORDED_DESIGN_DECISION + REPOSITORY_RESOLVABLE` and forbids `CRYPTOGRAPHIC_OWNER_ATTESTATION`. |
| `MB-13` | This turn's own local-user-path privacy residual | **CLOSED** | `[C8]` regex `/Users/[A-Za-z0-9._-]+` over the spec → `[]`; placeholders `<repo-root>`/`<user-home>` present (1 each); §12.6 states the scope once, records `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`, and the forward rule. |

### 5.3 `P-MB-1` … `P-MB-18` (final-review closeout, parent-adjudicated)

| ID | Defect | Status | Evidence |
|---|---|---|---|
| `P-MB-1` | `I-1` unsatisfiable for `S1`/`S2`/`S3` (same-ordinal nodes yet `S2` rendered from `S1`) | **CLOSED** | `[C4]` ranks are a strict total order: `S1`/`S3`/`S4` = 1, `S2` = 2, `S7` = 3 … `S13` = 9; `S2 ⟸ S1 RENDERS_FROM` has `2 > 1`; equal-rank pairs enumerated = exactly the 3 declared non-edges (`closure equal: True`); 0 rank violations. |
| `P-MB-2` | Second same-ordinal edge `S6 → S5` via `supersedes` | **CLOSED** | `[C4]`/`[C8]` `S5`/`S6` are not defined (§2.2, §3.2); `TABLE-EDGES` has 28 rows and no `S5`/`S6`; no `supersedes` field exists. |
| `P-MB-3` | `V-4` not mechanically evaluable (41 consumer entries naming non-ordinal things) | **CLOSED** | `[C4]` all 28 edge rows parse as `(CONSUMER, CONSUMED, EDGE_TYPE, CONSUMER_RANK, CONSUMED_RANK, CHECK)`; both rank cells equal the §4.3 rank map for every row; violations `[]`; row count 28 = §3.3 echo. |
| `P-MB-4` | `→` used in two opposite senses | **CLOSED** | `[C4]` `→` occurs exactly once, at L274, in the ban statement: "The character `→` is **forbidden** in normative statements"; §4.3 declares the two disjoint symbols `⟸` / `≺`. |
| `P-MB-5` | `S7`'s commit SHA has no resolvable home | **CLOSED** | `[C4]` `TABLE-EDGES` row 23 = `S10 ⟸ S7 NAMES_COMMIT`; `[C10]` node row `S7` names `S10` as consumer; `[C8]` §9.1: "`S7`'s SHA is recorded **forward only**: its lawful in-graph home is `S10`". |
| `P-MB-6` | No candidate-identity/dedup rule, no multi-ruling precedence | **CLOSED (structurally eliminated)** | `[C8]` §2.2: no generation-scoped ruling artifact, no delta artifact, no resolver, no branch selector, no supersession machinery; §12.4 "no branch selector, no ruling artifact, no supersession delta and no resolver". |
| `P-MB-7` | "No valid ruling" default has no representable lifecycle | **CLOSED** | `[C7]` none of `OWNER_RULING_*` / `NO_ADMISSIBLE_RULING` / `MULTIPLE_ADMISSIBLE_RULINGS` / `RULING_*` remains in `TABLE-CODES`; §13.1 lists 11 removed codes + 2 removed in revision 2. |
| `P-MB-8` | `STANDING` simultaneously admitted and forbidden | **CLOSED** | `[C8]` every `STANDING` occurrence is either a prohibition (L112, L123–124, L490, L950–956) or the field-scoped `V-18` instrument; §12.4's structural proof lists schema/domain, predicate and branch inspection. |
| `P-MB-9` | Zero candidates owned by two codes; `OWNER_RULING_NOT_PRIOR`/`_SCOPE_MISMATCH` dead | **CLOSED** | `[C5]` 29 predicates ↔ 29 codes: every predicate row names exactly one code, every code is named by exactly one predicate, `codes named by !=1 predicate: []`, `codes with no naming predicate: []`; the two named codes are absent from `TABLE-CODES`. |
| `P-MB-10` | `P16`'s permitted entitlement-key constant never declared | **CLOSED** | `[C8]` §9.7 declares `PERMITTED_ENTITLEMENT_KEYS` (3 keys) and `PROHIBITED_ENTITLEMENT_KEYS` (4 keys); `[C13]` renderer emits exactly the 3 permitted keys (`scripts/stage-b-render-entitlements.py:20`) and the verdict module declares the same 4 documented network-exception keys (`macos_stage_b_verdict.py:80–91`). |
| `P-MB-11` | Owner-authored `baseline_value` nominally consumed by `P8` | **CLOSED** | `[C8]` no such field exists; B1 is a normative constant (§10.2) and `P7` is "**Unconditional in this revision**: no field, echo, artifact or environment can parameterize, disable or weaken it". |
| `P-MB-12` | `MACHINE` vs `MACHINE (Tier-1)` labels dishonest; `V-11` unsatisfiable | **CLOSED** | `[C5]` every one of the 29 §5.2 rows has Class cell exactly `MACHINE_REQUIRES_TIER1` (`.!= label: []`); `[C6]` `V-11` counts code **rows**, and there are 29; `[C8]` §15 declares the single `V-21` `MACHINE_AVAILABLE_NOW` exception and §5.1's `MACHINE_AVAILABLE_NOW` emptiness claim is scoped to §5.2 rows only. |
| `P-MB-13` | `N8` incomplete and direction-blind; `P10`/`P18` ungated; `TARGET_SAFETY_NOT_VALIDATED` unproduced | **CLOSED** | `[C5]` `ungated predicates: []`; gate row 9 names `P10`, row 14 names `P18a–c`, row 17 `P24`, row 18 `P25`; `[C8]` `TARGET_SAFETY_NOT_VALIDATED` appears only as *removed* (L418 policy, L1054 removal list, L1155 §14.4) and is absent from `TABLE-CODES`; §14.4 gives the measured impossibility argument; §14.2 declares coverage as predicate→row (`V-10`, `P23`). |
| **`P-MB-14`** | **`ARCHITECTURAL_DEFECT`** — `P9` could not bind `S8`/`S9` to the artifact produced by `N4`; no retained home carried the built/signed bundle's identity | **CLOSED** | `[C4]` `TABLE-EDGES` row 7 `S9 ⟸ S7 PARENT_OF`, row 9 `S8 ⟸ S9 DERIVES_FROM`, row 24 `S10 ⟸ S9 NAMES_COMMIT`; `[C8]` §8.1/§8.2: the build writes into a verifier-constructed `O_EXCL` destination and `N4b` seals it as commit `B`; `P5a` freezes `B`, `P5b` sends `B`'s commit/tree SHA and member blob ids to `S10`, `P6` binds measurement to "commit `B` alone, read from the object database"; §8.6 splits repository-object identity from CodeDirectory identity; §10.2 explicitly refuses the "because they are separate, they are sound" paraphrase and names `P5a`/`P6`/`P12`/`P19` as the binding set; `V-16` checks the three empty additive ranges plus zero self-reference inside `B`. |
| `P-MB-15` | §10.3 ledger loophole (forbid raw-discovery digests, then permit one in the tracked ledger) | **CLOSED** | `[C8]` §12.3: "**No raw-discovery bytes, digest, fingerprint, or personal field may appear in ANY tracked artifact, including the tracked run ledger.**"; `P25` says the same and is gated by row 18; `RAW_DISCOVERY_RETAINED` is a code with a predicate. |
| `P-MB-16` | §10.4 retained the designated-requirement form (and team identifier) while forbidding them | **CLOSED** | `[C8]` §12.4 field table: designated-requirement expression "**NOT RETAINED** — only its CodeDirectory slot digest", team identifier as a declared/textual field "**NOT RETAINED**"; §8.7 elides the `Requirements` blob and retains only its digest; §12.4's "C² tension, resolved explicitly" paragraph states what is and is not retained. |
| `P-MB-17` | Residual `I-10`/`V-10` violations; `P17` uncoded; producer-chosen generation identity | **CLOSED** | `[C8]` the six named fields (`generation_applicability`, `decision_time`, `baseline_value`, `supersedes`/`superseded_by`, `superseded_value`, `owner_visible_delta`) appear nowhere as declared fields; `[C5]` `P17`'s code is `AUTHORITY_CONSUMPTION_NOT_RECORDED`; `P2` derives `generation_identity` from verifier-derived inputs and fails closed on reuse. |
| `P-MB-18` | Verification-instrument / record-honesty overclaims (`V-12` no instrument; `V-14`–`V-16` not static; §2.2 assigned sub-stages to `N8`) | **CLOSED** | `[C10]`/`[C8]` `V-12` now declares a concrete instrument ("every §13.1 row has a non-empty `Reachable because` cell; every field declared in the schema tables of §7.2, §7.3, §7.4, §9.7 and §12.4 names a predicate or a stage obligation …; and every §3.1 node names ≥1 consumer"); `V-16` is correctly classed `MACHINE_REQUIRES_TIER1`, `V-14`/`V-15` are `DOCUMENT_CHECK` count checks; §2.2 contains no `N8` token (`'N8' in §2.2` → `False`) and §4.2 declares the sub-stage order. |

### 5.4 `R-1` … `R-6` (wave-1 material defects of the normalization turn)

| ID | Defect | Status | Evidence |
|---|---|---|---|
| `R-1` | §3.1 typed the `S9 ⟸ S2` edge `RECORDS_DIGEST` while `TABLE-EDGES` has `RECORDS_IDENTITY` | **CLOSED** | `[C4]` `TABLE-EDGES` row 8 = `S9 ⟸ S2 RECORDS_IDENTITY`; `[C8]` §3.1 L186–191 names the three relations with their correct types and states the `S12 ⟸ S2` value "is the one already recorded in `S11`" (`TABLE-EDGES` rows 12 and 19). |
| `R-2` | §13.1 said "seven codes are new" while enumerating eight and had a self-contradictory trailing clause | **CLOSED** | `[C7]` mechanical added set = exactly the 7 enumerated codes; removed = 11; `33 − 11 + 7 = 29` = actual 29 code rows; the enumeration equals the mechanical difference (set equality `True`). |
| `R-3` | §14.2 claimed every capability row names a predicate id, falsified by row 21 | **CLOSED** | `[C5]` §14.2 declares "four declared row kinds"; `gate rows naming NO predicate: [21]`; `row21: [[]]`; prose: row 21 "names **no** predicate id and is deliberately outside `P22`'s capability domain". |
| `R-4` | `MB-13` regression: the turn's own artifacts transcribed local-user-path values | **CLOSED (spec-side)** | `[C8]` regex `/Users/[A-Za-z0-9._-]+` over the frozen spec → `[]`; §12.6 states the forward placeholder rule and the scan obligation. (The scan's own record lives in the normalization ledger §12.5/§12.8, outside the spec bytes.) |
| `R-5` | Candidate still self-identified as REVISION 3; change log recorded no revision-4 change | **CLOSED** | `[C1]`/`[C8]` header line 1 reads `REVISION 4`; lines 6–18 declare this run, both spec-writing bases, and the frozen identities; §1.1 contains the `**16**` revision-4 row. |
| `R-6` | §12.6 stated the privacy guarantee's scope twice, incompatibly | **CLOSED** | `[C8]` §12.6 states the scope once ("Its scope is stated exactly once, in this sentence") and then only references it ("**The scope of this guarantee is the single statement made above; it is not restated here.**"). |

### 5.5 Later normalization residuals `S-1`, `T-1`, `T-2`

| ID | Defect | Status | Evidence |
|---|---|---|---|
| `S-1` | §3.1's digest-home clause asserted none of the three named relations records `S2`'s digest, contradicted by `TABLE-EDGES` row 19 | **CLOSED** | `[C4]` `TABLE-EDGES` row 19 = `S12 ⟸ S2 RECORDS_DIGEST`; `[C8]` §3.1 L186–192 now distinguishes **one recording home** (`S11`) from the three relations that merely **name** the digest, and says explicitly that the `S12 ⟸ S2` value is the `S11` record. The paragraph and row 19 agree. |
| `T-1` | §14.3 claimed the design-ruling path "did not exist at either spec-writing base" | **CLOSED** | `[C9]` `git rev-parse d6a3b108…:<ruling>` → `fatal: … exists on disk, but not in 'd6a3b108…'` (ABSENT); `git rev-parse 7a1f75d9…:<ruling>` → `8259d48aac1bac40878a5288fc70e95f353431ac` (PRESENT); frozen §14.3 states exactly that distinction. |
| `T-2` | §1's authority table attributed the design record to "this revision's turn" | **CLOSED** | `[C9]` `git log --all --diff-filter=A --format=%H -1 -- <ruling>` = `6b4ee26483ccadb399483f039d3901d00740f42a` (commit subject: "revision 3 remediation"); `[C8]` §1 L42 reads "introduced by **revision 3's** turn and byte-unchanged by revision 4". |

---

## 6. `FV4-B1` — MATERIAL BLOCKER: §1.1 row 16's revision-4 changed-section list is false

**Class:** `FALSE_CLAIM` (with `COUNT_MISMATCH` character). **Introduced by edit 1 of `b305655`** (see §7).

**The claim** (spec L64, §1.1 row 16, last clause):

> "… and every section this revision changed is §1.1, §3.1, §3.3, §4.2, §4.3, §4.4, §4.5, §5.1, §5.2, §6,
> §8.3, §8.4, §8.6, §8.7, §9.3, §11, §12.2, §12.3, §12.4, §12.5, §12.6, §13.1, §14.2, §14.3, §15, §16, §17"

**The falsification:** `[C3]` compared revision 3 (`7778b5cf…`, the revision this one supersedes) with the
frozen revision 4 blob section-by-section, heading-keyed:

```
$ git cat-file -p 7778b5cf57653e9eee1ec102031096c5d9446400 > /tmp/a.md
$ git cat-file -p dc5c2a33dec4766c20cdade384066cb6f838a4ba > /tmp/b.md
# per-section block comparison (heading-keyed) over the two files:
CHANGED_SECTIONS = §1, §6, §11, §15, §16, §17, §1.1, §2.2, §3.1, §3.2, §3.3, §4.1, §4.3, §4.4, §4.5,
                   §5.1, §5.2, §8.3, §8.4, §8.6, §9.3, §12.2, §12.3, §12.4, §12.5, §12.6, §13.1, §14.2,
                   §14.3, §(preamble)
UNCHANGED_SECTIONS = … §4.2, §8.7 … (full list includes every other section)
```

**Result — the enumeration is wrong in both directions:**

| Kind | Sections |
|---|---|
| **Changed in revision 4 but omitted from the list** | `§1`, `§2.2`, `§3.2`, `§4.1` (and the unnumbered document header, lines 1–18) |
| **Listed as changed but byte-identical to revision 3** | `§4.2`, `§8.7` |

Direct spot-verification of the four omissions and two inclusions (all from `[C3]`, `diff -u /tmp/a.md /tmp/b.md`):

- `§2.2` — `widening — all of which this revision preserves (§11.3)` → `(§12.4)`.
- `§3.2` — `All twelve nodes of §3.1 are always present` + the four-node dropped list → `Every row of
  \`TABLE-NODES\` is always present` + one sentence; the dropped-node list was deleted.
- `§4.1` — `**That table has nine rows.**` → `**That table is \`TABLE-STAGES\`.**` (the introduction of a
  headline stable table identifier).
- `§1` — the design-record authority row (the `T-2` correction).
- `§4.2`, `§8.7` — `difflib.unified_diff` over their blocks printed **no** differing lines; and neither section
  appears in the changed set at **any** revision-4 freeze (`155c981e`, `5eef39e8`, `ee8ebebb`, `86786e47`,
  `4509325f`), so they were never touched by this revision.

**No interpretive rescue.** Under the *whole-revision* reading the list is wrong as above. Under the
*wave-1-only* reading (`7778b5cf…` → `155c981e…` = commit `95547c7c`) the changed set is
`§1.1, §2.2, §3.1, §3.2, §3.3, §4.1, §4.3, §4.4, §4.5, §5.1, §5.2, §6, §8.3, §8.4, §9.3, §11, §12.2,
§12.3, §12.4, §12.5, §12.6, §13.1, §14.2, §14.3, §15, §16, §17` — so `§4.2`/`§8.6`/`§8.7` are then spurious and
`§2.2`/`§3.2`/`§4.1` still omitted. **The list is false under every plausible reading of "changed".**

**Why it is material, not stylistic.** (i) It is a universal, checkable assertion about the document's own
bytes, and it is false. (ii) It is precisely the defect class revision 4 exists to eliminate — a manually
duplicated derived fact with no named re-deriving check (§3.3's own normalization rule; §1.1 row 16's own
statement of that rule). (iii) It is the *only* change-log description of revision 4, and it is the artifact
a later reader or auditor will use to bound what revision 4 touched; revision 2's register already treated
stale change-log cross-references as material (`MB-H.6`), and wave 1 raised "the change log recorded no
revision-4 change" as material (`R-5`). (iv) It was introduced by the final edit of the frozen commit, after
wave-4's `AG1` certification, and no lane has ever reviewed it.

## 7. `FV4-B2` — MATERIAL BLOCKER: cross-references whose target section does not contain the referenced content

**Class:** `DANGLING_REFERENCE`. Present in the frozen bytes (carried from revision 3, not corrected by
revision 4 and not detected because the revision's instrument only tests *resolvability*, not *target correctness*).

| # | Site | Claim | Actual home of the referenced content | Evidence |
|---|---|---|---|---|
| 1 | §2.2 table, `DR-6 / OPEN-B2` row, L112 | "`STANDING` is not a member of any vocabulary, predicate or branch in this specification (**§4.2**)" | §12.4 ("Structural vocabulary proof (`MB-7`)", items 1–3) and §7.4 | `[C11]` §4.2 is the sub-stage table; `'STANDING' in §4.2` → `False`, `'GENERATION_SCOPED_ONLY' in §4.2` → `False`; the only two `GENERATION_SCOPED_ONLY` occurrences are L112 and L946 (§12.4) |
| 2 | §1.1 row 10, L58 | MB-8's superblob-EOF measurement "(**§8.2**)" | §8.3, L542–548 | `[C11]` `zero padding` and `region** ends at EOF` occur only in §8.3; the whole of §8.2 (L508–522) never mentions EOF, the region size or padding |
| 3 | §1.1 row 11, L59 | MB-9's index-format measurement "(**§8.2**)" | §8.3, L550–556 | `[C11]` `Each index entry carries only` and `No index entry carries a length` occur only in §8.3 |
| 4 | §2.2 L134 | "`FUTURE_OD1_B_REQUIRES_NEW_OWNER_RULING_AND_SPEC_REVISION` (**design record §6.3**)" | the design record `§6` (its numbered item 3) — the record has **no** subsection §6.3 | `[C15]` `grep -nE "^#{2,4} " <ruling>` → `## 6. Supersession and revocation semantics` with **no** `### 6.x` child; `grep -n "6\.3" <ruling>` → no match; the ruling's own cross-reference to the same trigger reads "… `FUTURE_OD1_B_REQUIRES_NEW_OWNER_RULING_AND_SPEC_REVISION` **(§6)**" (`ruling L141`) |

**Self-falsification attempts (all failed to rescue it).** (a) §1.1's right column declares "section numbers are
**revision-3**"; in revision 3, `§8.2` is also `N4b — the seal act` and `§8.3` is `Retained projection (byte-exact)`,
and the EOF/padding text sits at rev3 L521–529, i.e. inside rev3 `§8.3` — so `§8.2` is wrong under the declared
convention too. (b) Under *revision-2* numbering the correct target would be `§7.3`, not `§8.2`. (c) `§4.2` exists,
so the reference *resolves* — but it does not contain the property, so the citation is false even though the
proposition itself is true. (d) For item 4, the design record's §6 has five numbered *list items* and no
subsections at all, and the record's own cross-reference to the same trigger reads "(`§6`)"; "§6.3" cannot be
rescued as a subsection, only as an imprecise pointer to §6's item 3.

**Materiality.** The propositions are true, but the frozen spec's citations are internally inconsistent with its
own content: a verifier following `DR-6`'s pointer or checking `MB-8`/`MB-9` closure at the cited section finds
unrelated text, and the `OD-1(b)` reconsideration trigger is cited to a subsection the named authority does not
contain. This is the same record-honesty class the revision-2 register scored as material (`MB-H.6`) and that
§1.1 row 16 claims is closed. The normalization ledger's battery asserted "unresolved this-document `§N.M`
references = `[]`" — that instrument cannot see the `§4.2`/`§8.2` instances (every cited section exists) and does
not test external-target subsection existence at all (the `§6.3` instance).

*(If a reviewer judges wrong-target-but-resolvable pointers non-material, `FV4-B1` alone still determines the
verdict.)*

## 8. The two spec edits introduced at `b305655` (`[C2]`)

`[C2]` `git diff 3dd8e16ef860be3241f373f01696bae08188876c b3056550666bb683fb9715d691e2f05c75dc8d49 -- <spec>`
returns exactly two hunks: `@@ -61,7 +61,7 @@` (§1.1 row 16) and `@@ -1148,7 +1148,7 @@` (§14.3).

### Edit 1 — §1.1 row 16 (the revision-4 changed-section list)

- **(a) Truthful against git and the rest of the spec?** **NO.** Falsified in §6: four changed sections are
  omitted (`§1`, `§2.2`, `§3.2`, `§4.1`) and two unchanged sections are included (`§4.2`, `§8.7`). The
  preceding clause in the same edit ("Every derived fact now has exactly one authoritative home") is itself
  contradicted by a fresh, un-re-derived derived fact introduced by the same edit.
- **(b) Stale echo / overclaim / contradiction?** Yes — an **overclaim**: the previous text scoped the
  parenthetical to the `MB-A`…`MB-H` closure sites; the edit widened it to an unqualified universal claim
  about every changed section, and that claim is not re-derived by any check (`V-15` counts §17's directory,
  not §1.1's list).
- **(c) Material defect?** **YES — `FV4-B1` (FALSE_CLAIM).**

### Edit 2 — §14.3 (design-ruling authority path blob / introducing-commit recording convention)

New text: "… its blob is recorded in this run's ledger and its introducing commit is recorded forward only in
this run's closeout, matching the convention revision 3 set."

- **(a) Truthful?** **Substantively YES; the exclusivity word "only" is not literally true.**
  - Blob in this run's ledger: **TRUE** — `[C12]` `grep -n 8259d48a… ledger.md` → L44
    (`| design ruling … | 8259d48aa… | 8259d48aa… |`).
  - Introducing commit in this run's closeout: **TRUE** — `[C12]` the normalization closeout carries the named
    field `DESIGN_RULING_INTRODUCING_COMMIT` / `6b4ee26483ccadb399483f039d3901d00740f42a` at L56–57.
  - Convention matches revision 3: **TRUE** — revision 3's ledger assigns the value to the turn closeout
    (`DESIGN_RULING_INTRODUCING_COMMIT = the freeze commit, recorded forward only in the turn closeout`), and
    revision 3's closeout carries `FREEZE_COMMIT 6b4ee264…`.
  - Git history: **TRUE** — `[C9]` `git log --all --diff-filter=A -- <ruling>` returns exactly one commit,
    `6b4ee264…` ("revision 3 remediation … durable design ruling"), and `7a1f75d9…` resolves to blob
    `8259d48aa…`.
  - **The "only" is falsified:** `[C12]` `grep -n 6b4ee264 ledger.md` → **L576** ("… (introduced by revision 3's
    turn `6b4ee264`)") and **L637** ("its only touching commit is `6b4ee264`"). L576 was already present at
    `3dd8e16` (verified with `git show 3dd8e16:…ledger.md | grep -n 6b4ee264`), so at the frozen commit the
    introducing commit value is recorded in the run's ledger as well as the closeout.
- **(b) Stale echo / overclaim / contradiction?** A minor **overclaim** (the word "only"); no contradiction
  with §1's row L42, which correctly scopes the same record to revision 3's turn and artifacts.
- **(c) Material defect?** **NO** — recorded as a non-blocking comment (N1). Unlike edit 1, the substantive
  content is verified true and the named artifacts do record it; the defect is the exclusivity adverb, not a
  false enumeration. This edit *does* correctly repair the predecessor claim AG1 had falsified (the
  predecessor said the introducing commit was in the ledger, which it was not at AG1's base).

**Note on provenance (non-blocking).** `[C12]` the normalization closeout's identity block reads
`FROZEN_SPEC_COMMIT 3dd8e16… ("fifth and final freeze")` together with `SPEC_BLOB dc5c2a33…`, but
`git rev-parse 3dd8e16:<spec>` = `4509325f8b56216c0ce8b986833a87019e8c7399`; the blob `dc5c2a33…` exists only
at `b305655`, i.e. **after** the freeze the closeout names, in the same commit as both edits. The closeout
therefore misnames the final freeze commit and its "No remediation was performed after the final freeze"
statement does not describe the two edits it shipped with. This is a defect of a closeout/ledger artifact, not
of the frozen spec bytes, so it does not by itself create a spec blocker — but it means edit 1 entered the
repository unreviewed.

## 9. New architectural-blocker hunt (F) — none found

| Probe | Result | Evidence |
|---|---|---|
| No predicate is its own gate | **HOLDS** | `[C5]` `P22` is named only by row 19 (the aggregate row) and its domain is rows 1–18; `P23` is named only by row 20 and its declared domain excludes `P23`; row 21 names no predicate. `ungated predicates: []`. |
| No node lacks a home | **HOLDS** | `[C10]` all 12 `TABLE-NODES` rows have a non-empty identity/digest-home cell and ≥1 named consumer; `S10` is self-excluding with integrity from `S13`; `S13`'s consumers are the ledger/later audits. |
| No failure code unreachable or unproduced | **HOLDS** | `[C5]` 29 codes ↔ 29 predicates, bijective both ways (`codes named by !=1 predicate: []`, `codes with no naming predicate: []`, predicate rows naming ≠1 code: `[]`); `[C8]` every code row's `Evaluated at`/`Reachable because`/`Resulting branch` cells are non-empty; every code's stage exists in `TABLE-STAGES`. |
| Ordered/rank model not falsified by the render model | **HOLDS** | `[C4]` `S2 ⟸ S1 RENDERS_FROM` with ranks 2 > 1; there is **no** `S2 ⟸ S3` edge; §12.2 states `S2` depends on `S1` alone; equal-rank pairs are exactly the three declared non-edges. |
| `S8` retention vs `B`'s tree | **HOLDS** | `[C8]` `S8` is not a member of `B` (§8.4), is retained in `S13`'s tree (`P8`), and `N6a` may record `S8` while `N6c`'s permitted set excludes `S1`…`S4`. |
| Derived counts vs their tables | **HOLDS** | `[C6]` all twelve §3.3 echoes re-derive: 12 nodes, 0 conditional nodes, 9 stages, 5 sub-stages, 10 rank groups, 28 edges, 3 non-edges, 29 predicates, 29 codes, 21 checks, 21 gate rows, 8 tables. |

**No new architectural defect was found.** The two blockers above are record/reference defects, not
architecture defects; the graph, rank, predicate, code, gate and retention models remain internally consistent
and non-recursive.

## 10. Verdict

**`FV4_BLOCKED`** — two material blockers survive adversarial falsification:

1. `FV4-B1` — `FALSE_CLAIM`: §1.1 row 16's revision-4 changed-section list is false (4 changed sections
   omitted, 2 unchanged sections included).
2. `FV4-B2` — `DANGLING_REFERENCE`: four cross-references do not resolve to content that exists at the cited
   location (§2.2 `DR-6` → §4.2; §1.1 rows 10 and 11 → §8.2, content in §8.3; §2.2 L134 → "design record §6.3",
   a subsection the design record does not have).

## 11. Non-blocking comments (do not affect the verdict)

- **N1** — §14.3 edit 2's "recorded forward **only** in this run's closeout" is over-claimed: the introducing
  commit `6b4ee264` also appears in the run's ledger at L576 and L637 (`[C12]`). The substantive claim holds.
- **N2** — The normalization closeout's identity block pairs `FROZEN_SPEC_COMMIT 3dd8e16` with
  `SPEC_BLOB dc5c2a33`; the blob at `3dd8e16` is `4509325f` (`[C12]`). A record-honesty defect in the closeout,
  outside the certification subject.
- **N3** — §1.1 row 12 cites "(§8.2, §8.5)" for the MB-10 deletion; neither section is where the removed
  repository-wide statistics lived in earlier revisions. Same class as `FV4-B2` but less crisply falsifiable
  (the defect was a *deletion*, so there is no positive content to point at); not scored as a blocker.
- **N4** — §15's "Honest limits" and the ledger's battery speak of "the three external references"
  (`§6.3`, `§11.5`, `§15.3`); a fourth external reference, C² rev-6 §28, is also present in §12.4. `[C9]` C²
  rev-6 has `### 11.5`, `### 15.3` and `## 28`, all resolving; the design record's `§6.3` is the one that does
  not (already scored in `FV4-B2` item 4). Only the "three" count is loose here.
- **N5** — `§8.4` states the `S8` slice is 767 bytes + newline = 768 and cites the B1 constant; the ledger
  additionally records that the DTD-URL normalisation step is not needed. Not re-measured this turn
  (`NOT_OBSERVED`, §12) — no conflict visible in the spec text.

## 12. Unresolved / `NOT_OBSERVED` items

- `NOT_OBSERVED`: the fixture-derived `MEASURED` figures in §8.3/§8.4/§8.5 (259,392; 264,342; 265,101; 768
  bytes; `c6e5d058…`; `7620baf7…`; `3a2c93d0…`) were **not** re-measured against `.stage-b-build/` this turn;
  no requirement family under review turns on them and no contradiction among them was found in the text.
- `NOT_OBSERVED`: the §14.3 claim that `ENTITLEMENT_ALLOWLIST_VIOLATION` / `O_EXCL` / the tuple derivation
  "match no implementation file" was not re-run repository-wide; two §14.3 line citations **were** spot-checked
  and hold (`[C13]`: `scripts/stage-b-signed-controller.py:544` = `parser.add_argument("--app", required=True)`;
  `scripts/verify-stage-b-sandbox.py:453` = `"failure_code": "V3_CERTIFICATION_WALK_NOT_YET_WIRED"`).
- Not verified: the 227-row findings matrix and the historical lane memos (explicitly non-normative, referenced
  only).

## 13. Attestation

```
SPEC_MODIFIED=NO
REMEDIATION_PERFORMED=NO
WRITE_MODE=REVIEW_ONLY
WRITTEN_PATHS=<this memo only>
IMPLEMENTATION_PERFORMED=NO
LIVE_PROBE_PERFORMED=NO
NETWORK_FETCH_PERFORMED=NO
NESTED_SUBAGENT_SPAWNED=NO
GIT_WRITES=one `git add` + one `git commit` of this memo on the lane branch
```
