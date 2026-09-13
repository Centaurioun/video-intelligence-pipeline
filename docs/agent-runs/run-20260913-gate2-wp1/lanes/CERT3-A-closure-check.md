# CERT3-A — Generation-3 bounded closure check (Gate-2 final revision)

Lane identity: `CERT3-A` (generation-3 closure check, remediation pass 2).
Role: independent certifier. Mandate: attempt to FAIL the fix; close or reopen exactly the four
enumerated generation-2 defects (REG-1, REG-2, REG-3, N-1) and confirm four non-blocking fixes.

## 0. Mandatory lane preflight tuple (command-verified)

| Field | Value | Verification |
| --- | --- | --- |
| repository_root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `git rev-parse --show-toplevel` |
| worktree_path | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `pwd` |
| branch | `controller/gate2/portfolio-v1` | `git rev-parse --abbrev-ref HEAD` |
| base_sha | `4e9cdac9344991c74591293c176ddd9b804c52e0` | prompt-declared BASE |
| head_sha | `4e9cdac9344991c74591293c176ddd9b804c52e0` | `git rev-parse HEAD` — **equals base_sha** |
| write_mode | `REVIEW_ONLY` | this lane writes exactly one path |
| allowed_write_paths | `docs/agent-runs/run-20260913-gate2-wp1/lanes/CERT3-A-closure-check.md` | this file only |

`head_sha == base_sha`, so the lane proceeds. It writes nothing else, commits nothing, mutates no
git ref, and runs no pytest and no workspace verifier.

Frozen-target verification:

```text
$ git hash-object docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md
3acc03faafa86b02ca4a977c3abf8e0a85d0bd0d          # == FINAL_DESIGN_BLOB
$ git rev-parse 4e9cdac:docs/superpowers/specs/...recovery-design.md
3acc03faafa86b02ca4a977c3abf8e0a85d0bd0d          # == FINAL_DESIGN_BLOB
$ git rev-parse f161b544:docs/superpowers/specs/...recovery-design.md
7edd0a2841a39cce818b99a165c95fccf8ac130f          # == PREVIOUS blob (defective revision)
```

Both digests match the prompt exactly. Working tree carries only pre-existing untracked `.agents/`.

## 1. Per-item verdict table

| # | Defect | Verdict | Key evidence (line numbers at `4e9cdac`) |
| --- | --- | --- | --- |
| 1 | REG-1 — §20 over-claim | **RESOLVED** | §20 L882–884, L926–934, L942–945, L947–949 |
| 2 | REG-2 — identifier collision | **RESOLVED** | §4(c) L225; §9.7 L487–500; L915 |
| 3 | REG-3 — stale ledger `§9.7` | **RESOLVED** | ledger L50 vs design L506 |
| 4 | N-1 — `§9.6 → §9.8` numbering gap | **RESOLVED** | design L481, L487, L506; mechanical audit below |
| 5 | M3-4 `errno=8` single owning class + discriminator | **SUFFICIENT** | §11.2 L645–648; §9.7 L494 |
| 6 | M3-8 forbidden-claim scan scope | **SUFFICIENT** | §11.2 L656–661 |
| 7 | §18 unqualified PASS removed | **SUFFICIENT** | §18 L835, L837 |
| 8 | §11.3 / §12 `BR-9 PRECONDITION_UNMET` | **SUFFICIENT** | L663–667, L696–698 (consistent with L448, L476) |

No item was reopened. No new defect of blocker severity was introduced.

## 2. Item detail

### REG-1 — §20 over-claim — **RESOLVED**

The prompt required four properties. All four hold.

**(a) True generation-1 sequence** (§20 L882–884, L886–890):

> "This design was frozen at commit `082a195e648f8fa6f1fdcf01ef8434139fa9c49d` (blob
> `433ae434626b17112ad635688c339923a80daa09`) and independently certified by three separate-context
> lanes, each starting from that same frozen SHA and each writing only its own memo."

with the verdict table: CERT-1 `CERTIFIED_PASS_WITH_COMMENTS` (0 blockers; 6 comments), CERT-2
`CERTIFIED_BLOCKED` (6 blockers), CERT-3 `CERTIFIED_BLOCKED` (7 blockers). Cross-checked against the
memos: CERT2-C L306–308 records CERT-1 `PASS_WITH_COMMENTS`/0 blockers/6 comments, CERT-2 6 blockers
`B1`–`B6`, CERT-3 7 blockers `B-1`–`B-7`, each `MATCH`. L936 ("generation 1's 13 blockers") equals
6 + 7.

**(b) True generation-2 outcomes** (§20.1 L926–934):

> "The revision produced by the first remediation pass was frozen at
> `f161b544a44d8b91867ea8f37a95bff0812c2204` (blob `7edd0a2841a39cce818b99a165c95fccf8ac130f`) and
> certified by three further independent lanes from that exact SHA"

| Lane | Verdict on generation 1 | New defects found |
| --- | --- | --- |
| CERT2-A | `CERTIFIED_PASS_WITH_COMMENTS` | 0 blockers; 12/12 assigned items closed substantively |
| CERT2-B | `CERTIFIED_BLOCKED` | 1 new defect (§20 asserted a completed re-certification that had not happened) |
| CERT2-C | `CERTIFIED_BLOCKED` | 3 new defects (the same §20 over-claim; an identifier collision; a stale cross-reference in the ledger) |

Independently confirmed against the committed memos: CERT2-A L421–425
(`CERTIFIED_PASS_WITH_COMMENTS`, "Numbered blocker list (NEW or UNRESOLVED only): none", all 12
items `RESOLVED`); CERT2-B L72/L384 ("7/7 … RESOLVED … 1 NEW blocker introduced (N-1)"); CERT2-C
L410 ("Three NEW regression blockers … REG-1 (false re-certification)…"). The frozen SHA and blob
in L926–927 equal the prompt's `PREVIOUS` revision exactly. §20.1's "four textual defects of its
own" (L936–940) is the true union: REG-1 (counted by both CERT2-B and CERT2-C), REG-2, REG-3, and
the `§9.7` numbering gap.

**(c) No claim that the generation-3 closure check has completed** (§20.1 L942–944):

> "The four generation-2 defects are corrected here, and a bounded closure check is scheduled
> against this revision; its result is **not known at this commit** and is therefore recorded in
> the run ledger rather than asserted here."

The ledger corroborates the pending state: L59–60 list `CERT3-A` / `CERT3-B` as `pending`. The old
false sentence ("The corrected revision was re-certified by a second certification generation before
this design was reported as ready for architecture review") is **absent** from the final blob — the
`git diff f161b544 4e9cdac` shows it deleted and replaced by the two sentences above.

**(d) Explicit non-certification instruction** (§20.1 L944–945):

> "This revision must not be described as fully certified until that check is recorded."

**Verdict: RESOLVED.** All four required properties present; the factual falsehood is deleted and
the pending check is disclosed rather than asserted.

### REG-2 — identifier collision — **RESOLVED**

Final blob contains **zero** occurrences of `C1 live` / `C2 offline` (case-insensitive and
separator-insensitive scan `C[12][ _-]*(live|offline)` → `NONE`). The previous blob had the collision
at its L225 (`C1 live: shim raises … C2 offline: synthesize …`); the diff shows that cell rewritten.

§4(c) (L225) now reads:

> "live-injection: shim raises after the first replace (barrier-verified). offline-synthesis:
> synthesize the resulting state by truncation"

— two distinct, non-`C`-prefixed labels, matching the §20.1 remediation record L915 ("the `§4(c)`
sub-mode labels renamed to `live-injection`/`offline-synthesis`").

`C1`/`C2` now denote **only** deficit classes: the sole definitional occurrences are §9.7 L487
heading "Causal deficit classification set (`C1`–`C7`)" and the table rows L494 (`C1` = Capacity)
and L495 (`C2` = Latency), plus downstream deficit-class uses at L645, L647–648 and L906. No
residual sub-mode use exists. No `C1`/`C2` reference was left dangling by the rename.

**Verdict: RESOLVED.** Non-blocking residual noted as C-2 in §4 below.

### REG-3 — stale ledger cross-reference — **RESOLVED**

Final ledger L50 (lane C disposition) now points the no-threshold rule at §9.8:

> "measurement variable table, policy limits, no-threshold rule promoted into design
> **§2.3/§5/§6/§9.8**; closed/inactive"

The design's no-threshold rule heading is `### 9.8 No-invented-threshold rule` (design L506). The
old line pointed at §9.7 (diff `-`/`+` on ledger L50 confirms the single-token change). Every
design section reference on that ledger line resolves: §2.3 (design L148), §5 (L256), §6 (L324),
§9.8 (L506) — all present headings.

The only remaining `§9.7` string in the ledger is at L58, inside the CERT2-C disposition text
quoting the *historical defect* ("a stale `§9.7` reference in this ledger") — a description of the
past error, not an active pointer to the no-threshold rule.

**Verdict: RESOLVED.**

### N-1 — numbering gap — **RESOLVED**

§9.x heading sequence at `4e9cdac` is contiguous (design L414–506):

```text
9 (L414) → 9.1 (L416) → 9.2 (L424) → 9.3 (L439) → 9.4 (L455)
        → 9.5 (L464) → 9.6 (L481) → 9.7 (L487) → 9.8 (L506)
```

The gap is gone: the deficit-class set moved from `9.8` to `9.7` (L487) and the no-invented-
threshold rule from `9.9` to `9.8` (L506). No `9.9` string survives anywhere in the design or the
ledger (`grep '9\.9'` over both → `NONE`). Internal pointers were updated in lockstep: §11.2 M3-4
L645 now cites `§9.7` (was `§9.8`); §20 corrections L906–907 cite `§9.7`/`§9.8` (were
`§9.8`/`§9.9`).

**Mechanical resolution of every `§N` / `§N.M` reference** (the required command):

```bash
git show 4e9cdac:docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md \
| python3 -c "
import sys,re
lines=sys.stdin.read().split('\n')
heads={}
for l in lines:
    m=re.match(r'^(#{1,6})\s+(\d+(?:\.\d+)*)[\.\s]',l)
    if m: heads[m.group(2)]=1
bad={}
for i,l in enumerate(lines,1):
    for m in re.finditer(r'§\s?(\d+(?:\.\d+)*)',l):
        if m.group(1) not in heads: bad.setdefault(m.group(1),[]).append(i)
print('UNRESOLVED:', bad or 'NONE')"
```

Observed output:

```text
UNRESOLVED: NONE
```

Distinct reference tokens found: `1, 2, 2.2, 3, 4, 5, 5.1, 6, 7, 8, 9, 9.5, 9.6, 9.7, 9.8, 10,
10.1, 11, 11.3, 12, 13, 14, 15, 16, 17, 18, 18.1, 20, 20.1` — each maps to a real heading.

A second mechanical pass over sibling-group contiguity (`N.M` children of each parent) reports the
only deviation as the intentional top-level start at `§0` (preamble "0. Authority envelope"), with
top-level headings occupying `0..20` with no missing integer.

**Verdict: RESOLVED.**

## 3. Non-blocking fixes (5–8) — substantively sufficient, not cosmetic

**5. M3-4 `errno=8` bound to one owning class with the discriminator named — SUFFICIENT.**
§11.2 L645–648:

> "The `errno=8` versus attributed-denial distinction is the `C1` case: a resolver failure read as a
> sandbox capacity denial is a `C1` false suggestion, and `C7` supplies the discriminator that says
> so."

This is no longer the previous ambiguous "one of the `C1`/`C7` cases". It is consistent with the
§9.7 table, which lists `C1` (Capacity) "Falsely suggested by … a resolver `errno=8` read as a
sandbox capacity denial" and its Distinguisher "The `errno=8` case is discriminated by `C7`"
(L494). Owning class = `C1`; discriminator = `C7` (Observability, L500). Not cosmetic.

**6. M3-8 forbidden-claim scan scoped — SUFFICIENT.** §11.2 L656–661:

> "No production SLA, availability target, or capacity guarantee appears in any Gate-2 **protocol,
> preregistration, or measurement report** (this design rationale is excluded, since it necessarily
> quotes the forbidden claims in order to forbid them): a case-insensitive scan of those artifacts
> for `SLA|service level|production target|guarantee|availability target|\bp99\b|\bp95\b` returns no
> match."

The prior text scanned "Gate-2 artifacts" with only a vague "outside an explicit prohibition
sentence" carve-out; the final text names the scanned artifact classes and excludes this design
rationale (which itself contains "guarantee"/"availability target" in §11.2/§16). Substantive.

**7. §18 Internal-consistency and Ambiguity rows de-qualified — SUFFICIENT.** Both no longer assert
an unqualified PASS. L835: "Internal consistency … | PASS **after correction**: … generation-2
certification caught it and it is corrected here (§20.1)". L837: "Ambiguity check … | PASS **after
correction** for the load-bearing items: … The same identifier collision was an ambiguity defect and
is corrected (§20.1)". The correction is attributed to the same wave recorded in §20.1.

**8. §11.3 / §12 present-day disposition — SUFFICIENT.** §11.3 L665–667: "The correct present-day
disposition of the §9 procedure is `BR-9 PRECONDITION_UNMET`, because precondition `P6` is
unsatisfied — **not** a deficit claim." §12 L696–698: "Today the correct disposition of the §9
procedure is `BR-9 PRECONDITION_UNMET` (precondition `P6` unsatisfied), which is not a deficit
finding and licenses no mechanism." Both are consistent with §9.3 `P6` "**currently unsatisfied**"
(L448–449), §9.4 "any unmet precondition halts at `BR-9`" (L457), and §9.5's `BR-9`
`PRECONDITION_UNMET` row (L476). No contradiction.

## 4. The decisive question — does the revision still over-claim its certification status?

**No. Answer: YES — free of any false or over-claimed certification-status statement.**

Every certification-status sentence in §20 and §18 was checked against what had actually happened by
`4e9cdac`:

- The one factual falsehood (a completed generation-2 re-certification) is **deleted** — verified by
  `git diff f161b544 4e9cdac`.
- Generation-1 and generation-2 facts are each confirmed against the committed lane memos and the
  real frozen SHA/blob.
- The generation-3 closure check is expressly described as scheduled, its result "**not known at
  this commit**", and the revision "must not be described as fully certified until that check is
  recorded" (L942–945).
- §18's remaining rows are either self-review scope statements or explicitly qualified
  "PASS **after correction**"; the self-review record does not claim external certification.
- §18 "Self-approval | PASS (i.e. correctly avoided): status remains `DRAFT_FOR_ARCHITECTURE_REVIEW`"
  (L841) is accurate and conservative.

**Non-blocking comments** (no action required for Gate-2 architecture-review readiness; recorded for
the next revision):

- **C-1 (cosmetic / forward-leaning phrasing).** §20 L947 opens "**Unresolved at freeze:** no open
  blocker and nothing that blocks architecture review". This is a readiness judgment, not a
  certification claim, and it is immediately bounded by the L942–945 disclosure; it would read more
  defensibly if tied explicitly to the pending closure check (e.g. "no *known, uncorrected* blocker
  pending the scheduled closure check"). Not a blocker: it is not a certification-status assertion
  and the document forbids the fully-certified description two sentences earlier.
- **C-2 (residual shorthand).** §4's honest-unreachability paragraph (L249) still writes "Classes
  (b) and (c-live)" while §4(c) renamed its sub-modes to `live-injection`/`offline-synthesis`
  (L225). This is a lowercase class-(c) variant shorthand, not a `C1 live`/`C2 offline` label, so it
  introduces no identifier collision; aligning it to "(c) live-injection" would be cleaner.
- **C-3 (out of REG-3 scope).** Ledger L59–60 mark `CERT3-A`/`CERT3-B` as "(see §10)". The ledger's
  own top-level sections are 1–8, so this is not an intra-ledger section reference; it matches the
  prior revision's "(see §9)" pattern and most plausibly points at the controller-prompt §10 that
  enumerates the generation-3 lanes. It does not affect the lane-C line REG-3 targets (ledger L50),
  whose four design references all resolve.

## 5. Final verdict

**CERTIFIED_PASS_WITH_COMMENTS**

- NEW blockers: **none**.
- UNRESOLVED blockers: **none**.
- Reopened defects: **none**.
- Non-blocking comments: C-1, C-2, C-3 (§4).

REG-1, REG-2, REG-3 and N-1 are all **RESOLVED**; non-blocking fixes 5–8 are **SUFFICIENT**. The
revision carries no false or over-claimed statement about its own certification status. Gate-2
architecture-review readiness is not blocked by this lane.

Lane-produced artifacts: this memo only. No design, ledger, contract, code, or git state was
modified; no commit was created; no mutating git command was run.
