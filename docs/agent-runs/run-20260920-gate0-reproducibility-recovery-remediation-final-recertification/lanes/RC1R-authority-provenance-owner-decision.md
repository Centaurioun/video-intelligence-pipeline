# RC1R — Authority / Provenance / Owner-Decision Certification (RESPAWN)

## 0. Preflight tuple (recorded verbatim, before substantive work)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recert-20260920/lanes/RC1R-authority-provenance-owner-decision
branch=agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC1R-authority-provenance-owner-decision
base_sha=e241d4ee5018c93a2da1fb69274e842c5aed7ce0
head_sha=e241d4ee5018c93a2da1fb69274e842c5aed7ce0   (== base_sha at start)
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/lanes/RC1R-authority-provenance-owner-decision.md
```

**Run/lane/task identity:** `run-20260920-gate0-reproducibility-recovery-remediation-final-recertification` /
lane `RC1R-authority-provenance-owner-decision` / task: certify independently whether the remediated
Gate-0 Stage-B C² v3 reproducibility-recovery design closes MB-1, MB-2, MB-3, MB-6, MB-7 and introduces
no new material defect.

**Model/reasoning:** declared `deepseek-flash` / reasoning `high` (certification class per `AGENTS.md`
rule 21). No nested delegation was used.

**One-line path assertion:** the run-id embedded in this memo's path is exactly
`run-20260920-gate0-reproducibility-recovery-remediation-final-recertification` — with the `re` before
`certification` in `recertification` (confirmed by
`printf '%s\n' '<allowed path>'`, observed output containing that token).
This lane is `RC1R`; the rejected predecessor lane `RC1` committed to
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-certification/lanes/RC1-authority-provenance-owner-decision.md`
(verified: `git show --name-only 79171ee`), a run-id missing the `re`. This lane did **not** write there.

**Write-scope gate — observed, with one disclosed deviation.** `git rev-parse HEAD` in the declared
worktree returned `e241d4ee…` == base_sha, and the write-scope string check passed. **Deviation:** the
declared worktree and its branch did **not** exist at lane start — `ls -la
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recert-20260920/lanes/` listed only
`RC1-`, `RC2-`, `RC3-`, `RC4-…` and `git branch --list '*RC1R*'` returned nothing. I therefore created
my own declared worktree at the declared path on the declared branch from the frozen base
(`git worktree add -b <declared branch> <declared path> e241d4ee5018c93a2da1fb69274e842c5aed7ce0`,
exit 0, "HEAD is now at e241d4e"). This is setup, not remediation: no tracked file, branch, or run
namespace other than my own declared one was created or modified. Disclosed here rather than acted on
silently.

**Assigned read scope:** AGENTS.md; `docs/project/00–02`; `STATE_MAINTENANCE_PROTOCOL.md`;
`docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`, `SUBAGENT_LANE_PROTOCOL.md`;
`docs/gates/gate0/COORDINATOR_STATE.md`; the C² rev-6 spec; the frozen v3 rev-9 plan; the v3
implementation ledger; the recovery design (all 1593 lines); the `run-20260919-…` run; the
`run-20260920-…-final-certification` run; the `run-20260920-…-design-remediation` run.
**Write scope:** this memo only.

**Subject identity — independently observed (design path
`docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`):**

| Item | Expected | Observed | Result |
|---|---|---|---|
| `git rev-parse e241d4ee:<design>` | `1454b4649872905ef49d12191ddfaf6e96d0481d` | `1454b4649872905ef49d12191ddfaf6e96d0481d` | **MATCH** |
| `shasum -a 256 <design>` | `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` | same | **MATCH** |
| `wc -l <design>` | 1593 | 1593 (162597 bytes) | **MATCH** |

---

## 1. Per-blocker findings (severity / disposition)

| ID | Disposition | Basis |
|---|---|---|
| **MB-1** (integrity anchor asserted but nonexistent; gating blocker falsely declared FIXED) | **CLOSED** — the document-level anchor is real, single-owner and non-circular. **However** a *new* unsatisfiable anchor reference exists one layer down, in the generation-B artifact graph: **N-1**. | §2.1–§2.4 below |
| **MB-2** (false self-provenance; never-certified revision narrated as survived) | **CLOSED** | §2.5 |
| **MB-3** (§2.4 OD-1(a) corroboration contradicted the plan revisions it cited) | **CLOSED** | §2.6 |
| **MB-6** (OD-3/M1 defined as superseding Step D clause 1 while §5.7b required it retained; no code for "OD-1(a) selected but B1 not applied") | **PARTIALLY_CLOSED** — all three named root causes are corrected in text, but the fail-closed rule is keyed on a producer-authored discriminator and its only guard (V2) is not fireable at the design's own Tier 0, so B1 remains droppable by producer election: **N-2 (NEW material defect)**. | §2.8 |
| **MB-7** (load-bearing A16 was a satisfaction record while §5.5 allowed the digest only in a non-satisfaction-named field) | **CLOSED** (one non-blocking imprecision, NB-R1) | §2.9 |

**NEW material defect N-1 — A14 ↔ A17 is an unsatisfiable mutual digest cycle (MB-1/MB-5 class).**
`docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md:472` defines A14's
frozen-input manifest as "the digest of every artifact that exists at the pre-build freeze
(A1, A2, A4, A5, A6, A7, A8, A9, A12(open), A15, A16(pre-build), **A17**)" and states "its own digest
is recorded in A17". `:475` defines A17 as carrying "the digests of **A1, A2, A7, A14, A15**". Both are
committed together in `S` at C7b (`:691–692`), both are verified by `shasum -c` / byte comparison
(`:512–515`, `:743`), and A14 is load-bearing with five consumers (`:496`). A14 must therefore contain
`sha256(A17)` while A17 must contain `sha256(A14)`: neither file can be produced before the other, and
no ordering inside C7b can break the cycle. **Why material:** C7a, C7b, C7c, §5.4 step 1 and
`MANIFEST_INCOMPLETE` all become unsatisfiable on a correct run, i.e. the pre-build anchor commit `S`
— the entire MB-4/MB-5 remediation — cannot be executed as specified. The design nowhere discloses or
resolves this: an exhaustive case-insensitive search for `mutual|cycle|circular` returns only the
document-level anchor discussion (`:27`, `:1354`) and the E-33/RD-7 self-hash fix (`:1369`, `:1511`),
both of which address *self*-reference (A17 hashing itself; `S`'s SHA inside `S`) and neither of which
addresses the A14↔A17 *pair*. This defect was latent-but-ambiguous at `7be6105d` (`A14` = "every
artifact's digest"; `A17` = "digests of A1, A2, A14, A15, A7") and was **made explicit and definite** by
this remediation's RD-2 enumeration. Evidence and commands in §3, reg-A.

**NEW material defect N-2 — producer election of the OD-1 branch (MB-6 consequence, new mechanism).**
The §5.7b fail-closed rule (`:828–837`) is governed entirely by "the recorded `od_1_reading` **in A16**",
and A16's C7c conditions (`:747–748`) are likewise keyed on it. `od_1_reading` is a field written by the
same producer that writes A16; nothing binds it to an owner decision. The two fields that could have
cross-checked it are write-only: `baseline_predicate_binding` (`A17`, `:475`) and `a17_anchor_ref`
(`A16`, `:474`) each occur **exactly once in the whole design** — their own definition — and have **no
consumer, no bound step and no failure code** (exhaustive grep, §3). `owner_authorization_ref`
(`:474`, `:836`) is a free-form field inside the same producer's record with no verification predicate.
The only guard on the OD-1(b) path, V2 `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`, is self-declared
"declared but not step-bound" and **not fireable at Tier 0** (`:1014`; §7 Tier 1 owns its implementation,
`:962`). Consequently, at the design's own Tier 0, a producer can set `od_1_reading = "b"` and author the
four supersession fields; C7c's B1 row is conditioned on `od_1_reading == "(a)"` so B1 is never
evaluated, V2 cannot fire, and generation B passes with the baseline-relative anti-widening predicate
silently dropped — although §5.7b (`:811`) calls B1 "the authoritative baseline-relative anti-widening
predicate" and §6 (`:933`) "the strongest of the three" Tier-0 protections. **Prevented / disclosed / left
open: it is left open, and it is not disclosed.** The §9 residual table (`R1`–`R14`) has no entry for it
(`R12` covers A11/A14 producer self-attestation only) and the §11 `NOT_OBSERVED` register does not list
it. A `grep -in 'elect|discriminator|producer election'` over the design returns no such disclosure.

---

## 2. The twelve explicit verifications (verdict + evidence)

### 2.1 Integrity anchor real and non-circular — **VERIFIED (document level)**, one imprecision
- Which commit introduced the final design bytes: `git log --format='%h %H' 9c3fea78..e241d4ee -- <design>`
  with per-commit blob+lines observed `43c155e blobs d77374e3 (1564)`, `fa172e0 d77ac4e5 (1580)`,
  `d38a1a3 **1454b464 (1593)**`. `d38a1a3f` is the introducer; `e241d4ee:<design>` is still `1454b464`,
  so the design was **not** amended after it.
- The remediation ledger §10 records blob `1454b464…`, sha256 `60a96dc0…`, 1593 lines (observed exactly).
- The introducing SHA is recorded: **ledger §12 line 309** `Remediation-integrity commit (introduces the
  final design) | d38a1a3fdf2a031cc3055000c85d6f54c20e1d62`, and **closeout §3 line 48**
  ("Design-amendment commits … `fa172e07…`, `d38a1a3f…`" adjacent to line 49 "Remediated design blob
  **as finally committed** | `1454b464…`"). Non-circular: `d38a1a3f` precedes the closeout commit
  `73cb037`, which precedes `e241d4ee`. ✓
- No commit claims its own SHA: `closeout.md` was added at `73cb037` and the version **at** `73cb037`
  contains no `73cb037` (observed `git show 73cb037:<closeout> | grep 73cb037` → no match); the values
  naming `73cb037` were added one commit later by `e241d4ee` (ledger §12 lines 310/312/313, closeout
  line 3), whose own message states it "Names the closeout commit forward rather than inside itself".
  `git grep -n 'e241d4ee\|e241d4e' e241d4ee` → **NO MATCH**: no surface names its own commit.
- No self-hash: `git grep -n '60a96dc0\|1454b464' e241d4ee -- <design>` → no match. The only 64-hex
  strings in the design are four occurrences of the baseline constant
  `c6e5d058…` (observed `grep -oE '\b[0-9a-f]{64}\b' | sort | uniq -c` → `4 c6e5d058…`).
- **Imprecision (non-blocking, NB-R2):** the design (`:31–32`, `:81`, `:1323`) attributes the
  design-introducing SHA to "this run's closeout record". The closeout does record `d38a1a3f` but labels
  it a "Design-amendment commit"; the explicit words "introduces the final design" appear in **ledger
  §12**, not the closeout.
- **Caveat that does bite:** the *generation-B* anchor graph is **not** satisfiable — see N-1.

### 2.2 The named ledger contains the claimed blob / sha256 / line count — **VERIFIED**
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md` §10
(lines 210–212) records `1454b4649872905ef49d12191ddfaf6e96d0481d`, `60a96dc0…e7455e6`, `1593`, matching
the observed values exactly, and records predecessor `de0e1eba…`/`6878197d…`/932 (independently
recomputed: `git show 9c3fea78:<design> | shasum -a 256` → `6878197d…`).

### 2.3 The subsequent closeout records the introducing commit SHA correctly — **VERIFIED (with NB-R2)**
`d38a1a3f` is the commit that introduced blob `1454b464`/1593; it is recorded in closeout §3 line 48 and
labelled the introducer in ledger §12 line 309. No wrong SHA was observed anywhere.

### 2.4 No self-hash / self-SHA claim in the design or the remediation records — **VERIFIED**
Observed: design has no self-hash (only `c6e5d058…` ×4); no tracked file at `e241d4ee` names `e241d4ee`;
the closeout's `73cb037` reference was added after `73cb037`; §5.7.2 (`:698–704`) states the general rule
"No artifact may record the hash of the commit that contains it (`S`'s SHA is not written inside `S`)";
A17 explicitly "records no digest of itself" (`:475`); A14's entry list excludes A14; A11's
`package_digests` (A3, A10, A12(final), A13, A16) excludes A11. **Exception found: the A14↔A17 mutual
reference (N-1) is a cycle, not a self-hash, and is undisclosed.**

### 2.5 Certification history chronologically accurate; no failed certification described as passed — **VERIFIED**
Cross-checked every SHA and verdict against the run artifacts:

| Claim in header/§1/§12/§15 | Independent observation | Result |
|---|---|---|
| gen-1 freeze `958fc4f6`; `CERTIFIED_WITH_COMMENTS/NOT_CERTIFIED/NOT_CERTIFIED` | `958fc4f6:<design>` = blob `2755df75`, 580 lines; lanes `C1` `NOT_CERTIFIED`, `C2` **`CERTIFIED_WITH_COMMENTS`**, `C3` `NOT_CERTIFIED` | **MATCH** |
| gen-1 remediation / gen-2 freeze `44c33c4b` | `44c33c4b:<design>` = `eb5b08da`, 854 lines (content changed); at that commit the nine discovery + three gen-1 memos are integrated under `lanes/` | **MATCH** |
| gen-2 `NOT_CERTIFIED` ×3 | `R1` `NOT_CERTIFIED` (`:688`), `R2` "Verdict: `NOT_CERTIFIED`" (`:568`), `R3` `NOT_CERTIFIED` (`:260`), all at `7be6105d` | **MATCH** |
| gen-2 remediation `7be6105d`, never independently certified | `7be6105d:<design>` = `de0e1eba`, 932 lines; recovery ledger `:214–227` discloses "the final revision is **NOT independently certified**" (observed verbatim) | **MATCH** |
| 2026-09-20 final certification of `7be6105d` → `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`; FC1/FC2/FC3 `NOT_CERTIFIED`, FC4 `STATE_RECONCILIATION_NOT_ATTESTED`, parent `FAIL`; MB-1…MB-7, NB-1…NB-15 | final-cert `closeout.md` `:37–40`, `:246`, `:291–299`; `grep -oE 'MB-[0-9]+' \| sort -u -V` → `MB-1…MB-7`; NB → `NB-1…NB-15` | **MATCH** |
| remediation gen-3 base `9c3fea78` | `9c3fea78:<design>` still `de0e1eba`/932 (unchanged from subject); closeout §1 line 22 `CERTIFICATION_RUN = NOT_RUN` | **MATCH** |

No occurrence of `surviv` in the design asserts survival: `:1315` "The design did not survive this
generation", `:1444`/`:1593` explicitly negate it; `:670` is about the bundle surviving. §15 asserts
"this revision does not claim to have survived anything" (`:1593`).

### 2.6 OD-1(a) historical corroboration is accurately stated — **VERIFIED**
The plan revisions are **blobs** listed in the plan's own revision-history table (plan `:18–28`), not
commits; inspected directly with `git cat-file -p <blob>`:

| Revision | `c6e5d058` count | Baseline rows observed | Design's claim | Result |
|---|---|---|---|---|
| 1 `1dab3402…` | **0** | none | "no baseline entitlement row at all" | **MATCH** |
| 2 `df03980d…` | 7 | `:33` `Baseline rendered entitlement policy sha256 (`.stage-b-build/StageBSandboxRunner.entitlements`)` + `:34` `Signed-bundle entitlement extraction sha256 (`codesign -d --entitlements :-`)` … `(identical to the rendered policy)` | two rows = conflation | **MATCH** |
| 3 `67c0cbf1…` | 8 | `:34` + `:35`, same two rows and annotation | two rows = conflation | **MATCH** |
| 4 `ea4b660b…` | 4 | `:35` `Baseline rendered entitlement policy sha256` — qualifier **and** extraction row gone | dropped at rev 4, not 9 | **MATCH** |
| 9 `f6b89017…` | 4 | `:40` `Baseline rendered entitlement policy sha256` — still no qualifier, no extraction row | revs 4–9 carry neither | **MATCH** |

The design's revised account (`:212–247`, §13 E-5 `:1341`) is correct in all three particulars it claims
to correct.

### 2.7 The v2 receipt is correctly used as the stronger primary provenance basis — **VERIFIED**
`docs/gate0/macos-stage-b-c2-v2-receipt.md`: `:54–59` contains the extraction command
`/usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app >
.stage-b-build/StageBSandboxRunner.entitlements 2>/dev/null` (observed at `:57–59`; the design's quote
omits the trailing `2>/dev/null`, which does not change stdout bytes); `:75` records
`--entitlement-inventory | .stage-b-build/StageBSandboxRunner.entitlements`; `:117` records
`entitlement_inventory_digest | c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.
All three design claims (`:192–193`, `:239–247`) match. The design states the receipt is the primary
basis and the plan rows are secondary (`:239`, `:247`) — consistent with the observed evidence.

### 2.8 OD-3/M1 under OD-1(a) cannot be read as superseding B1 — **NOT FULLY VERIFIED (text CLOSED; enforcement open)**
Text: `§5.7b:799–804` "Under **OD-1(a)**, generation B **retains and applies** Step D clause 1 … Only
**OD-1(b)** may authorize a supersession … Neither an OD-3/M1 grant nor an OD-3/M2 plan revision
authorizes dropping clause 1 in the OD-1(a) branch"; `§10 OD-3 M1:1096–1103` "**M1 does not supersede,
re-anchor, replace or relax Step D clause 1**"; OD-3 "Does not authorize" `:1113–1116`; §7 Tier 2
conditional on OD-1(b) `:963`; §8 `BASELINE_ANCHOR_NOT_APPLIED` exists and is bound to C7c `:1001`.
The three named MB-6 root causes are corrected. **But** the rule that decides which branch applies is
`od_1_reading`, a producer-authored A16 field, and **N-2** shows the OD-1(b) branch can be elected by
the producer at Tier 0 with no fireable guard. Conclusion on the attack: the design **leaves open**
producer election of the branch; it neither prevents nor discloses it. This is my own conclusion from
the exhaustive consumer search below, not the other lane's.
- `grep -n 'baseline_predicate_binding' <design>` → **1** line: `475` (its own definition). No consumer.
- `grep -n 'a17_anchor_ref' <design>` → **1** line: `474` (its own definition). No consumer.
- `grep -n 'od_1_reading' <design>` → `474` (definition), `586` (internal-consistency obligation),
  `747`/`748` (C7c), `828`/`831`/`835` (§5.7b rule), `1001` (§8 effect). Every consumer reads the same
  producer-authored A16 field; none reads an owner artifact.
- Is V2 fireable at Tier 0? **No.** §8 `:1014` "**V2** — declared but not step-bound"; §7 Tier 1 `:962`
  "**V2's implementation belongs to this same tier**".

### 2.9 B1 remains mandatory under OD-1(a) and is the authoritative baseline-relative predicate — **VERIFIED as written**
`§5.7b:806–816`: "under OD-1(a), generation B MUST carry a baseline-relative pass condition: **B1.**
`sha256(A3) == c6e5d058…`", "**B1 is the authoritative baseline-relative anti-widening predicate for
generation B under OD-1(a)**", and generation-local byte reproducibility is "a **necessary but strictly
weaker** condition … **must not** be recorded, described or accepted as satisfying Step D clause 1 in
place of B1". §8 `:1000–1001` binds the failure codes; §5.4 `:510–556` keeps generation-local proof
separate and subordinate. No text substitutes generation-local reproducibility. **Enforcement remains
contingent on N-2.**

### 2.10 OD-1(b) is the ONLY path permitting explicit supersession / re-anchoring of Step D clause 1 — **VERIFIED as written**
`§5.7b:799–804`; `§10 OD-1:1054–1060` (the two branches are "not symmetric and must not be read as
such"); `§7:963` Tier 2 amendment only if OD-1(b); `§8:1014` V2 "applies **only** on the OD-1(b) path".
No other clause authorizes supersession or re-anchoring. **The branch selector is producer-electable
(N-2), so "only OD-1(b)" is a documentary rather than an enforced restriction.**

### 2.11 A16 path semantics are disjoint and non-contradictory — **VERIFIED**, one imprecision
`§5.3 A16:474`: path-typed by recorded `od_1_reading`, "carries **no** field whose meaning changes by
branch". OD-1(a) field set: `od_1_reading`, `step_d_clause_1_disposition`, generation A's verbatim
baseline digest, `b1_predicate`, `b1_predicate_subject`, `b1_binding_stage`, `b1_result`,
`b1_observed_digest`, `b1_evidence_ref`. OD-1(b) field set: `od_1_reading`,
`step_d_clause_1_disposition`, `owner_authorization_ref`, `superseded_value`, `replacement_value`,
`historical_value_retained`, `owner_visible_delta`. Shared fields (`load_bearing`, `a17_anchor_ref`,
`S`'s SHA) have single-valued meaning; the branch-specific sets are named distinctly and are disjoint;
the discriminator is explicit (`od_1_reading` + `step_d_clause_1_disposition`), and §5.5 `:586` adds the
consistency obligation. **NB-R1 (non-blocking imprecision):** OD-1(a)'s baseline-digest field is
described but not **named** (OD-1(b)'s analogue `superseded_value` is named), so a certifier cannot
mechanically test that the two are different fields.

### 2.12 No owner decision silently taken; OD-1…OD-9 undecided, typed, non-pre-empted — **VERIFIED**
`grep -nE '^### OD-[0-9]|^- \*\*Type:\*\*'` returns exactly nine blocks, OD-1…OD-9, each with a Type
line and (except OD-5) an explicit `Recommend`, and none stated as decided:
OD-1 A/B `:1043`; OD-2 Yes/No `:1066`; OD-3 Yes/No+mechanism `:1078`; OD-4 A/B `:1139`; OD-5 Yes/No
`:1150`; OD-6 A/B `:1155`; OD-7 A/B `:1165`; OD-8 Yes/No `:1170`; OD-9 Yes/No `:1199`.
`§14.3 "What this revision explicitly does not claim":1516` — "It does **not** decide `OD-1`; both
branches are made unambiguous, not chosen". `§12:1323` and `§15:1547` state `NOT_CERTIFIED`.
`COORDINATOR_STATE.md:102` — "all nine owner decisions `OD-1`…`OD-9` remain undecided — none is taken,
decided or pre-empted here". The strong recommendation of (a) is advocacy inside an open decision, not
pre-emption.

---

## 3. Regression searches (commands + observed results)

**A. SELF-REFERENCE.**
- `git grep -n '60a96dc0\|1454b464' e241d4ee -- <design>` → no match (no self-hash in the design).
- `git grep -n 'e241d4ee\|e241d4e' e241d4ee` → **NO MATCH** (no commit claims its own SHA).
- `git show 73cb037:<closeout> | grep -n '73cb037'` → no match (the closeout did not name its own commit).
- `grep -n -iE 'mutual|cycle|circular' <design>` → only `:27`, `:381`, `:401`, `:640`, `:1354`, `:1454`,
  `:1457`, `:1511` — document-level anchor/E-33/RD-7 self-hash discussion; **no A14/A17 entry**.
- `sed -n '472p'` → A14 entry list ends "…A12(open), A15, A16(pre-build), **A17**)"; `sed -n '475p'` →
  A17 "the digests of **A1, A2, A7, A14, A15**"; `sed -n '691,692p'` → both A14 and A17 in `S`;
  `sed -n '743p'` → C7c re-checks "A1, A2, A7, A14, A15 **and A17 itself**".
- **Result: DEFECT N-1.** The A14↔A17 mutual digest is an unsatisfiable anchor cycle. It is *not* a
  literal self-hash; it is the same **MB-1/MB-5 defect class** (an anchor that cannot exist / an anchor
  reference that can never be satisfied). At `7be6105d` the same pair was implicit (`A14` = "every
  artifact's digest"; `A17` = "digests of A1, A2, A14, A15, A7"); this remediation made it explicit.
  **Not disclosed, not resolved.**

**B. PROVENANCE MISREPRESENTATION.** No failed certification is described as passed; every frozen SHA and
verdict matched the run artifacts (§2.5). §2.2's historical-failure table (`:118–128`) describes the
failure as genuine and preserves it. No stale "current" assertion found in the design: the header
(`:14–25`), §1 (`:81`), §12 (`:1281–1327`) and §15 (`:1588–1593`) all describe the *remediated* revision
as `NOT_CERTIFIED` and awaiting re-certification. `COORDINATOR_STATE.md:122` **does** retain the old
false clause ("the sha256 of the remediated design revision is recorded in `run-20260919-…/ledger.md`")
but it is immediately and explicitly superseded forward at `:123–150` ("the integrity-anchor claim above
was false … `MB-1`"), history-preserving, with the correct owner named at `:139–140`. **No new
misrepresentation; the retained text is a disclosed historical record, not a live claim.**

**D. BASELINE SEMANTICS.** No text permits dropping B1 under OD-1(a)+OD-3 (§2.8, §2.9). A16 does **not**
reuse one field with opposite meanings across branches (§2.11). Generation-local byte reproducibility is
explicitly refused as a clause-1 satisfier (`:813–816`) and is kept a separate, weaker condition
(`:510–556`, `:1008`). **However: the OD-1(b) escape hatch is producer-electable and unguarded at Tier 0
→ N-2.** The generation-1..3 "conflation" and plan-row history are now stated accurately (§2.6).

**E. SCOPE LEAKAGE.** `git diff --name-only 9c3fea78 e241d4ee` → exactly 10 paths, all documentation
(the design, the remediation `ledger.md`/`closeout.md`/6 lane memos, and
`docs/gates/gate0/COORDINATOR_STATE.md`). `git diff --name-only 9c3fea78 e241d4ee -- src/ scripts/
tests/ schemas/ macos/ docs/superpowers/ docs/architecture/` → **empty**. Frozen authority blobs are
identical at the wave base and at the frozen base: C² spec `f0d070f6…`, v3 plan `f6b89017…`,
`CANONICAL_CONTRACTS.md` `c0b665d7…` (both revisions). **No spec/plan/contract/runtime change; no scope
leakage by wording.** All nine owner decisions remain undecided and typed (§2.12). The only
"pre-selection" pressure is the explicit, permitted recommendation of OD-1(a), which the design itself
labels a recommendation.

---

## 4. Unresolved blockers / `NOT_OBSERVED` register

**Blockers (see §5).**
- **N-1** A14↔A17 unsatisfiable mutual digest (design `:472`, `:475`, `:499`, `:691–692`, `:512–515`,
  `:743`).
- **N-2** Producer election of the OD-1 branch; B1 droppable at Tier 0 (design `:474`, `:475`, `:747–748`,
  `:828–837`, `:1014`; §7 `:962`).

**`NOT_OBSERVED` (not established by this lane; not counted as pass or fail).**
- Whether V2, if implemented at Tier 1 as the design scopes it, would verify an **owner-issued**
  authorization rather than only the presence of a self-authored `owner_authorization_ref`. The design
  specifies only the latter (`:1014`: "the historical value was silently dropped, the supersession
  record is incomplete, or the delta is absent").
- Independent re-measurement of the design's decisive empirical pair (`codesign` extraction `c6e5d058…`
  vs renderer output `3a2c93d0…`), of render determinism, and of the script-identity blobs. These are
  generation-1-reproduced measurements and are outside this lane's authority/provenance scope (no live
  Stage-B probe, no host measurement was performed by this lane). Deferred to the reproducibility/evidence
  lane.
- Whether any *reader* of the superseded `run-20260919` record defects relied on them (the design itself
  lists this in §11).
- Whether plan revision 9 ever received formal owner approval as distinct from the implementation-scope
  authorization at v3 ledger `:339–341` (design §11; independently observed at `:339–341`: "Owner
  authorization: pre-live implementation scope … Tasks 1–20. Live v3 signed Stage-B probe is **NOT**
  authorized"). Confirms the design's chosen wording; formal approval `NOT_OBSERVED`.
- Lane-worktree provisioning: the declared RC1R worktree/branch did not exist at lane start (disclosed in
  §0). Whether the parent intended an existing-based respawn rather than a new worktree is `NOT_OBSERVED`.

---

## 5. Verdict

**`NOT_CERTIFIED`**

Exact blockers:

1. **N-1 — unsatisfiable A14↔A17 mutual digest reference (material; MB-1/MB-5 defect class).**
   `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md:472` (A14's entry list
   includes A17) together with `:475` (A17 carries A14's digest), both committed in `S` at C7b
   (`:691–692`) and both verified at C7a/C7b/C7c/§5.4 step 1 (`:512–515`, `:743`, `:496`). **Why
   material:** no assignment of bytes satisfies both; the pre-build anchor commit `S` — the entire
   MB-4/MB-5 remediation and the only anti-laundering mechanism in the design — cannot be created on a
   correct run, and `MANIFEST_INCOMPLETE` / `FROZEN_EVIDENCE_MUTATED_BY_BUILD` become unsatisfiable or
   spuriously firing. **Evidence:** exhaustive grep shows no disclosure or resolution of any
   `mutual|cycle` reference anywhere in the design.
2. **N-2 — producer election of the OD-1 branch; B1 droppable at Tier 0 (material; MB-6 consequence).**
   `:828–837` and `:747–748` key the entire fail-closed rule on A16's producer-authored `od_1_reading`;
   `baseline_predicate_binding` (`:475`) and `a17_anchor_ref` (`:474`) each have **exactly one
   occurrence in the design — their own definition — with no consumer, no bound step, no failure code**;
   `owner_authorization_ref` is unverified; the only OD-1(b) guard, V2, is self-declared not fireable at
   Tier 0 (`:1014`, `:962`). **Why material:** §5.7b `:811` and §6 `:933` make B1 the only — and
   strongest — baseline-relative anti-widening predicate at Tier 0; an operator can disable it by writing
   `od_1_reading = "b"` plus four self-authored fields, with nothing firing. The hazard is neither
   prevented nor disclosed (no §9 residual, no §11 entry).

Consequently **MB-6 is `PARTIALLY_CLOSED`** (its three named textual root causes are corrected, but the
effective protection it claims is producer-electable), and **MB-1 is `CLOSED` at the document level while
a new unsatisfiable anchor graph (N-1) exists inside the generation-B artifacts**. MB-2, MB-3 and MB-7 are
`CLOSED`; NB-R1 and NB-R2 are non-blocking imprecisions.

Because one material blocker is sufficient for `NOT_CERTIFIED`, this lane returns **`NOT_CERTIFIED`** on
N-1 and N-2. Both are recorded, not fixed (`REVIEW_ONLY`; "if you find a blocker: record it and stop").

---

## 6. Commands actually run (representative, all read-only; no network, no live probe, no destructive git)

```
git rev-parse HEAD; git rev-parse --abbrev-ref HEAD; git status --porcelain
git worktree list
git worktree add -b <declared branch> <declared path> e241d4ee5018c93a2da1fb69274e842c5aed7ce0   # setup only
git rev-parse e241d4ee:<design>; shasum -a 256 <design>; wc -l <design>; wc -c <design>
git log --diff-filter=A --format='%H %s' -- <remediation closeout>; ... -- <remediation ledger>
git log --format='%h %H' 9c3fea78..e241d4ee -- <design>   (+ per-commit blob/lines)
git log --oneline 9c3fea78..e241d4ee
git show 73cb037:<closeout> | grep -n '73cb037|d38a1a3|fa172e07|1454b464|60a96dc0'
git show 73cb037:<ledger> | grep -n '73cb037'
git show e241d4ee:<ledger> | grep -n '73cb037'
git grep -n '60a96dc0\|1454b464' e241d4ee -- <design>
git grep -n 'e241d4ee\|e241d4e' e241d4ee
grep -oE '\b[0-9a-f]{64}\b' <design> | sort | uniq -c
git log -1 --format='%B' e241d4ee
git show 9c3fea78:<design> | shasum -a 256 ; git show 43c155e7:<design> | shasum -a 256
git log -1 --format='%s' <958fc4f6|44c33c4b|7be6105d|9c3fea78|425d4b10>
git rev-parse <S>:<design> for S in 958fc4f6 44c33c4b 7be6105d 9c3fea78
git ls-tree -r --name-only <958fc4f6|44c33c4b|7be6105d> -- <run dir>
git show 44c33c4b:<run>/lanes/{C1,C2,C3}-*.md | grep -n 'NOT_CERTIFIED|CERTIFIED_WITH_COMMENTS'
git show 7be6105d:<run>/lanes/{R1,R2,R3}-*.md | grep -n 'NOT_CERTIFIED'
git show 7be6105d:<run>/ledger.md | sed -n '195,230p'
grep -oE 'MB-[0-9]+' <final-cert closeout> | sort -u -V ; same for NB-
grep -n 'c6e5d058|Baseline rendered entitlement policy|Signed-bundle entitlement extraction' <final-cert closeout>
git cat-file -t/-p <plan revision blobs 1dab3402 df03980d 67c0cbf1 ea4b660b f6b89017>
sed -n '16,30p' <plan>            # revision-history table
sed -n '40p;71p;1908p' <plan> ; sed -n '237,245p;339,341p' <v3 ledger>
sed -n '52,60p;73,77p;115,119p' docs/gate0/macos-stage-b-c2-v2-receipt.md
grep -n 'baseline_predicate_binding' <design>; grep -n 'a17_anchor_ref' <design>
grep -n 'od_1_reading' <design>; grep -n 'owner_authorization_ref' <design>
grep -n -iE 'mutual|cycle|circular' <design>; grep -n -iE 'elect|discriminator' <design>
grep -nE '^### OD-[0-9]|^- \*\*Type:\*\*' <design>
grep -n 'surviv' <design>; grep -n 'did not pass' <design>
git diff --name-only 9c3fea78 e241d4ee
git diff --name-only 9c3fea78 e241d4ee -- src/ scripts/ tests/ schemas/ macos/ docs/superpowers/ docs/architecture/
git rev-parse 9c3fea78:<spec|plan|contracts>  and  e241d4ee:<spec|plan|contracts>
sed -n '472p;475p;499p;512,515p;691,692p;743p;747,748p;811p;828,837p;962,963p;1000,1001p;1014p' <design>
sed -n '96,160p' docs/gates/gate0/COORDINATOR_STATE.md
```

No write occurred outside this memo's path. No protected/archive/scored media, no bundle signing or
`codesign` invocation, no provider/network activity, no model download, no dependency install, no
entitlement/signing widening, no spec/plan edit, no Gate promotion.
