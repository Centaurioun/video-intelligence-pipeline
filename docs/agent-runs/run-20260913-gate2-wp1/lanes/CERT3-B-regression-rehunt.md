# CERT3-B — Independent Adversarial Regression Re-Hunt (Gate 2 only)

**Lane:** CERT3-B — generation-3 bounded regression re-hunt. Exclusive subject: **defects introduced
by remediation pass 2** on the changed regions. Generation-1 blockers and generation-2 blockers
already closed are not re-litigated.
**Run:** `run-20260913-gate2-wp1`
**Mode:** `REVIEW_ONLY` — exactly one written file (this memo). No design edit, no commit, no
mutating git, no `pytest`, no workspace verifier, no network, no installs.

---

## 0. Mandatory lane preflight tuple (each field command-verified)

| Field | Value | Verification command / observed result |
| --- | --- | --- |
| `repository_root` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `git rev-parse --show-toplevel` → same path |
| `worktree_path` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `pwd` → same path |
| `branch` | `controller/gate2/portfolio-v1` | `git rev-parse --abbrev-ref HEAD` → `controller/gate2/portfolio-v1` |
| `base_sha` | `4e9cdac9344991c74591293c176ddd9b804c52e0` | declared `FINAL_COMMIT_SHA` |
| `head_sha` (observed) | `4e9cdac9344991c74591293c176ddd9b804c52e0` | `git rev-parse HEAD` → identical to `base_sha`; **`head_sha == base_sha` → PROCEED** |
| `write_mode` | `REVIEW_ONLY` | one file written; no mutating git, no pytest, no verifier, no network, no installs |
| `allowed_write_paths` | `docs/agent-runs/run-20260913-gate2-wp1/lanes/CERT3-B-regression-rehunt.md` | this file only (did not exist before this lane) |

Pre-existing working-tree state observed and left untouched: `?? .agents/`.

**Frozen-target integrity (independently re-derived, not inherited from prose):**

```text
$ git rev-parse HEAD
4e9cdac9344991c74591293c176ddd9b804c52e0
$ git rev-parse HEAD:docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md
3acc03faafa86b02ca4a977c3abf8e0a85d0bd0d          # == FINAL_DESIGN_BLOB
$ git rev-parse f161b544:docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md
7edd0a2841a39cce818b99a165c95fccf8ac130f          # == PREVIOUS blob
$ git rev-parse HEAD:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b          # == SHARED_CONTRACT_BLOB
$ git diff f161b544 4e9cdac -- docs/architecture/CANONICAL_CONTRACTS.md
(empty — contract IMMUTABLE across the remediation, as required)
$ git diff --stat f161b544 4e9cdac
 .../lanes/CERT2-A-blocker-closure.md               | 437 +++++++++++++++++++++
 .../lanes/CERT2-B-blocker-closure.md               | 392 ++++++++++++++++++
 .../lanes/CERT2-C-regression-hunt.md               | 417 ++++++++++++++++++
 docs/agent-runs/run-20260913-gate2-wp1/ledger.md   |  10 +-
 ...-measurement-fault-injection-recovery-design.md |  82 ++--
 5 files changed, 1310 insertions(+), 28 deletions(-)
```

Changed-region census for the design (58 added lines, attributed by `git blame` to `4e9cdac`):
L225 (§4(c) row), L267+L282 (§5), L487+L494 (§9.7), L506 (§9.8), L645–L648 (`M3-4`),
L656–L661 (`M3-8`), L666–L667 (§11.3), L696–L698 (§12), L835/L837/L839 (§18),
L906–L907 + L914–L919 + L921–L922 + L924–L949 (§20/§20.1). Ledger: the dispositions table rows
CERT2-A/B/C (rewritten) and CERT3-A/CERT3-B (new), L50.

---

## 1. Item 1 — Cross-reference integrity, mechanically

**Verdict: BLOCKER (new).** Every reference in the **design** resolves. A **new ledger-internal
reference authored by pass 2 does not resolve anywhere.**

Command and observed output (design):

```text
$ grep -oE '^#{1,6} [0-9]+(\.[0-9]+)?' <design> | sed 's/^#* //' | sort -u
0 1 2 2.1 2.2 2.3 3 4 5 5.1 6 7 8 9 9.1 9.2 9.3 9.4 9.5 9.6 9.7 9.8
10 10.1 11 11.1 11.2 11.3 12 13 13.1 13.2 13.3 14 15 16 17 18 18.1 19 20 20.1
$ grep -oE '§[0-9]+(\.[0-9]+)?' <design> | sed 's/§//' | sort -u |
    while read r; do grep -qx "$r" /tmp/heads || echo "UNRESOLVED §$r"; done
(no output)
```

Design references present and all resolving: §1 §2 §2.2 §3 §4 §5 §5.1 §6 §7 §8 §9 §9.5 §9.6 §9.7
§9.8 §10 §10.1 §11 §11.3 §12 §13 §14 §15 §16 §17 §18 §18.1 §20 §20.1. No `§9.9` and no
old-numbering reference survives anywhere in the design (`grep -rn '9\.9'` → no match).

Ledger, design-directed references — all resolve:

```text
$ grep -n '§' docs/agent-runs/run-20260913-gate2-wp1/ledger.md
50: … no-threshold rule promoted into design §2.3/§5/§6/§9.8 …
(design §3 §15 §4 §7 §2.3 §5 §6 §9.8 §9 §10 §11 §12 §10.1 §13 §14 §16 §20 §17 all verified present)
```

Ledger, other references — correctly attributed to other documents, therefore not design
cross-references: `Gate-2 prompt §2` (L23), `SUBAGENT_LANE_PROTOCOL.md §4/§5` (L66, L70),
`DeepSeek executor amendment §6` and `Gate-2 controller prompt §10` (L66), `§4.1` of the lane
prompt (L71, L132), and ledger-self references `§1` (L33) and `ledger §4` (L131).

**The unresolved reference (new, authored by pass 2):**

```text
$ grep -n '^#\{1,3\} ' docs/agent-runs/run-20260913-gate2-wp1/ledger.md
1 12 27 43 64 68 73 90 99 121 137        # sections 1–8 only (+3.1, 3.2); there is NO §9 and NO §10
$ grep -n 'see §' docs/agent-runs/run-20260913-gate2-wp1/ledger.md
59:| CERT3-A | (see §10) | one-shot | Generation-3: bounded closure check on remediation pass 2 | pending | pending | pending |
60:| CERT3-B | (see §10) | one-shot | Generation-3: bounded regression re-hunt on changed regions | pending | pending | pending |
```

`(see §10)` on ledger **L59 and L60** is new text (the pass-2 diff replaced the three placeholder
rows `CERT2-1/2/3 | (see §9)` with the expanded CERT2-A/B/C rows and appended the two new CERT3
rows). It resolves to **no section of the ledger**, and design §10 ("Q10 — Evidence that would
specifically justify *later* evaluation of each mechanism") is unrelated content. This is the same
defect family that generation 2 graded a blocker in the same file (`REG-3`, "a stale old-numbering
`§9.7` reference in the ledger it rewrote"); pass 2 fixed that one reference and authored a new
unresolvable one. Because the design's own §20.1 (L942–L943) delegates the closure-check status to
the ledger, a reader following that pointer lands on a row whose only locator is dangling.

**New regression blocker: `REG-4`.**

*Weakest honest correction:* either add the missing ledger sections (§9 generation-2 certification
record, §10 generation-3 record) or replace `(see §10)` with a resolvable locator such as
`(recorded below; §3 dispositions table)`.

**Additional ledger-integrity comment (`CN-b7`, non-blocking, pre-existing staleness made visible by
the pass):** the pass-2 edit rewrote §3 to record that generation-2 certification completed and
generation 3 is `pending`, but left §8 "Open items / next frontier" (L137–L143) describing the
pre-remediation state — "1. Collect and disposition the three certification lane memos. 2. Resolve
any justified blockers in at most one remediation pass (bounded convergence). 3. Commit
certification evidence; push `controller/gate2/portfolio-v1`". Those items are now done/superseded
by the rows above them. Not a pass-2 regression (the text predates both passes) and not a
cross-reference failure, but it is a reader-visible contradiction inside the artifact §20.1 points
to.

---

## 2. Item 2 — Identifier integrity

**Verdict: PASS.** All twelve namespaces are complete, uniquely defined, and free of
cross-namespace collision at this commit.

```text
$ M2 defs: 9   M3 defs: 8
$ BR rows: 9   T bullets: 9
$ P bullets: 8 I rows: 10
$ C rows: 7    DEP rows: 10   AR rows: 6
$ fault-class rows: 13          # (a)–(m)
```

Per-namespace membership, extracted with
`grep -oE '<ns>' <design> | sort -u -V`:

| Namespace | Observed set | Complete? |
| --- | --- | --- |
| Deficit classes | `C1 C2 C3 C4 C5 C6 C7` (§9.7 table L494–L500) | yes, 7/7 |
| Disposition branches | `BR-1 … BR-9` (§9.5 table L468–L476) | yes, 9/9 |
| Falsification experiments | `T1 … T9` (§10.1 L560–L596) | yes, 9/9 |
| Prerequisites | `P1 … P8` (§9.3 L441–L453) | yes, 8/8 |
| Steps | `S0 … S9` (§9.4 L457–L462) | yes, 10/10 |
| Declared inputs | `I1 … I10` (§9.2 L428–L437) | yes, 10/10 |
| Fault classes | `(a) … (m)` (§4 L223–L235) | yes, 13/13 |
| `M2` criteria | `M2-1 … M2-9` (§11.1 L612–L635) | yes, 9/9, each defined once |
| `M3` criteria | `M3-1 … M3-8` (§11.2 L639–L661) | yes, 8/8, each defined once |
| Dependencies | `DEP-1 … DEP-10` (§15 L772–L781) | yes, 10/10 |
| Architecture questions | `AR-1 … AR-6` (§17 L817–L822) | yes, 6/6 |

Defined-once verification: `grep -cE '^- \[ \] \*\*M2-[0-9]+\*\*'` → 9, `M3` → 8, and every ID in
each namespace passes `grep -q` against its definition site (no `MISSING` output). No identifier is
duplicated.

**Collision closure.** The generation-2 `C1`/`C2` collision is genuinely gone: `grep -n -E
'C1 live|C2 offline'` and `grep -n -i '\blive\b|\boffline\b'` return no `C1 live` / `C2 offline`
anywhere; §4(c) now reads `live-injection:` / `offline-synthesis:` (L225). `T1`–`T9` remain bound
only to §10.1 experiments, and the deliberate disambiguation note is at L478–L479.

**Comments (pre-existing, not pass-2 damage — reported for completeness):**

- **CN-g1** — `R10` (L143, "red-team guard R10") and `R12` (L367, "guard R12") are used but never
  defined in this document; they live in lane E's memo. They sit adjacent to the separately-defined
  recovery predicates `R-1`…`R-6` (L350–L355). Pre-existing since `082a195`; no literal collision.
- **CN-g2** — `C1`–`C7` (deficit classes, no hyphen) and `C-1`…`C-11` (contradiction register,
  hyphen, L53 and L393) are typographically adjacent but distinct strings; no observed
  mis-reference. Pre-existing/unchanged by pass 2.

---

## 3. Item 3 — New-text consistency in the changed regions

**Verdict: PASS**, with two non-blocking new inconsistencies recorded.

**(i) §4(c) renamed sub-modes.** The rename is applied at the collision site (L225:
"live-injection: shim raises after the first replace (barrier-verified). offline-synthesis:
synthesize the resulting state by truncation") and the `C1`/`C2` tokens are gone (item 2). **One
downstream reference was not updated:**

> L248–L252: "Classes (b) and (c-live) are **`NOT_YET_HARNESSED`** — reachable in principle via the
> declared `PYTHONPATH` shim …"

`(c-live)` is neither of the two new names. It contains no `C1`/`C2` token, so the collision that
motivated the rename is not reintroduced and a reader can still map it to the L225 row; graded
**comment `CN-b1`**, not a blocker. Weakest honest correction: "Classes (b) and the class-(c)
`live-injection` sub-mode are `NOT_YET_HARNESSED`".

**(ii) §5 threshold wording no longer over-claims.** L266–L269 now reads:

> "… `I5`, `P5`, the §10.1 pass/fail limbs, `M2-1` and `M3-6` all *require* numeric bounds
> **wherever a limb gates on a comparison**. Such bounds must be declared experiment-local and
> reversible, must be frozen before the run that tests them …"

The generation-2 `CN-2` over-generalisation is removed by the added clause: the categorical limbs
`T3` (L569–L571), `T4` (L572–L575) and `T8` (L588–L592) are no longer claimed to require numeric
bounds. Residual looseness remains for `T1` (a `≥1` count limb) and `T5(b)` ("measurable
contention", L578), which are comparison-shaped without a declared numeric bound — **comment
`CN-b2`**, not a contradiction with any other section.

**(iii) §11.3/§12 `BR-9` statements agree with each other and with §9.5.**

- §9.5 L476: "`BR-9` `PRECONDITION_UNMET` | Any of `P1`–`P3` or `P5`–`P8` fails at `S0`; a governed
  input lacks an effective `ALLOW` (`P4`); or the freeze digest `I10` does not verify … This is the
  correct disposition **today**, because `P6` is currently unsatisfied".
- §9.4 L457: "`S0` verify freeze digest and `P1`–`P8`; any unmet precondition halts at `BR-9`".
- §11.3 L666–L667 (new): "The correct present-day disposition of the §9 procedure is `BR-9
  PRECONDITION_UNMET`, because precondition `P6` is unsatisfied — **not** a deficit claim."
- §12 L696–L698 (new): "Today the correct disposition of the §9 procedure is `BR-9
  PRECONDITION_UNMET` (precondition `P6` unsatisfied), which is not a deficit finding and licenses
  no mechanism."

All four agree on branch, precondition, and the "no deficit/no mechanism" consequence. ✔

**(iv) §18 corrected rows agree with §20.1.** §18 L835/L837 now say the collision "is corrected here
(§20.1)" and that "generation-2 certification caught it"; §20.1 L936–L940 names the same identifier
collision among the four pass-2 defects. The §18 L839 enumeration (five further corrected
child-lane claims (i)–(v)) is consistent with §20 items 1, 2, 5, 12, 13 except that the §3-row-4
retry-bound attribution (item (v)) has no matching bullet in §20's list — **comment `CN-b3`**
(completeness, not contradiction; the same gap was raised by CERT2-B as `N-C5`).

**(v) One new descriptor is inaccurate.** L282 (new text):

> "Only report generation (**and one validator formatting path**) uses real time, and on a different
> artifact."

The second real-clock call site is `src/gate0/contracts/validator.py:213`
(`_parse_time(expires, "policy expiry") <= datetime.now(timezone.utc)` → `_fail("discovery policy is
expired")`), which is a **policy-expiry comparison**, not a formatting path. The only other
real-clock read is `src/gate0/stages/report.py:60`. This is new text introduced by pass 2 in
response to CERT2-B `N-C2`, and it swaps one inaccuracy ("only report generation") for another
("formatting path"). The row's classification (`NOT_RELIABLY_MEASURABLE`) is unaffected, and "on a
different artifact" is true (a policy-decision artifact, not an attempt/transition record) —
graded **comment `CN-b4`**. Weakest honest correction: "Only report generation stamps a real time
(and one validator compares a policy expiry against real time), on a different artifact."

---

## 4. Item 4 — §20 / §20.1 factual accuracy against the memos

**Verdict: BLOCKER (new).** The table, the counts, the 16-item list and the "13 blockers closed"
claim all check out. One new §20.1 sentence over-states what the pass actually corrected.

**Generation-1 table (§20 L886–L890) — exact match.**

| §20 claim | Memo evidence | Result |
| --- | --- | --- |
| CERT-1 `CERTIFIED_PASS_WITH_COMMENTS`, 0 blockers, 6 comments | `CERT-1-contract-consistency.md:6` "**Verdict:** `CERTIFIED_PASS_WITH_COMMENTS` (no blockers; 6 numbered comments)"; `:196` "Numbered blocker list: none (0 blockers)." | MATCH |
| CERT-2 `CERTIFIED_BLOCKED`, 6 blockers | `CERT-2-evidence-falsifiability.md:406–424` register `B1`–`B6`; `:431` "**CERTIFIED_BLOCKED** … Six blockers" | MATCH |
| CERT-3 `CERTIFIED_BLOCKED`, 7 blockers | `CERT-3-adversarial-falsification.md:343–361` blockers `B-1`…`B-7`; `:363` "**CERTIFIED_BLOCKED** — 7 numbered blockers (B-1 … B-7)." | MATCH |

**"generation 1's 13 blockers were closed" (L936) — TRUE.** `CERT2-A` §6: "All six CERT-2 blockers
(`B1`–`B6`) … are `RESOLVED` on the substance"; `CERT2-B` §5: "**RESOLVED:** all seven CERT-3
blockers **B-1 … B-7**". 6 + 7 = 13, and 0 CERT-1 blockers. ✔

**§20.1 table (L930–L934) — exact match.**

| §20.1 claim | Memo evidence | Result |
| --- | --- | --- |
| CERT2-A `CERTIFIED_PASS_WITH_COMMENTS`, 0 blockers, 12/12 closed | `CERT2-A` §6 "**CERTIFIED_PASS_WITH_COMMENTS** / Numbered blocker list (NEW or UNRESOLVED only): none"; §1 covers CERT-2 B1–B6 + CERT-1 #1–#6 = 12 | MATCH |
| CERT2-B `CERTIFIED_BLOCKED`, 1 new defect | `CERT2-B` §3 heading "The new defect: §20 misstates what happened in generation 1 — **BLOCKER N-1**"; §5 "**NEW blocker (1):** **N-1**" | MATCH |
| CERT2-C `CERTIFIED_BLOCKED`, 3 new defects | `CERT2-C` §9 `REG-1` (false re-certification), `REG-2` (`C1`/`C2` collision), `REG-3` (stale ledger `§9.7`); §10 "Three NEW regression blockers" | MATCH |
| frozen at `f161b544…` / blob `7edd0a28…`, three lanes from that exact SHA | all three gen-2 memos' preflight tables record `base_sha = head_sha = f161b544…`; blob independently re-derived above | MATCH |

**The 16-item correction list (L895–L919) — accurate as applied.** Items 1–13 were verified present
in the `f161b544` artifact and independently re-confirmed by CERT2-C §6; items 14–16 are present at
this commit (14 → L225; 15 → §9.7/§9.8 headings L487/L506 + ledger L50; 16 → L645–L648, L656–L661).
Spot-checks run this lane: `T2` hit-rate limb removed (L566–L568) ✔; `BR-1`–`BR-9` table present
(L468–L476) ✔; `DEP-10` present (L781) ✔; G2-A1 pins `7ab1a293…` / `24b7e1cf…` (L39–L47), both
re-derived with `git rev-parse origin/main:<path>` ✔.

**BLOCKER — `REG-5`, L936–L940:**

> "So generation 1's 13 blockers were closed, and the **first remediation pass introduced four
> textual defects of its own** — an over-claimed completion status, an identifier collision between
> `§4(c)` sub-mode labels and the new deficit-class IDs, a numbering gap at `§9.7`, and a stale
> cross-reference in the run ledger. **All four are corrected in this second and final remediation
> pass, together with the non-blocking comments those lanes raised.**"

The plain reading of the final clause is that the non-blocking comments raised by the generation-2
lanes were also corrected. **Two were not, and are untouched by the pass-2 diff:**

- `CERT2-B` **`N-C3`** ("residual tension on the contention limb"): §5 L267 permits `I5`'s
  preregistered numeric bounds, which explicitly include "contention" (L432), while `DEP-7` L778
  ("Gate 2 must not invent one"), §13.2 L732 ("Declare a numeric contention bound inside Gate 2" —
  rejected) and `AR-4` L820 still treat a numeric contention bound as a governance decision Gate 2
  may not make. The pass-2 diff touched only the "wherever a limb gates on a comparison" clause
  (L267); nothing in §13.2, §15, §17 or §5 reconciles the two.
- `CERT2-B` **`N-C5`** ("§20's correction list omits the remediated CERT-3 comments … the
  C-1/C-2/C-3 text changes … are not mentioned"): the three pass-2 additions (items 14–16) are the
  §4(c) rename, the numbering gap, and `M3-8`/`M3-4` — none names `C-1`, `C-2` or `C-3`, so the
  list still omits them.

This is the run's recurring failure mode — a completion claim broader than the work performed — in
the certification record that §20.1 itself frames as the honest correction of exactly that defect.
It is a one-line textual repair, and both unaddressed items were themselves graded non-blocking by
their lane; but the sentence as written is a misstatement of what was done and is precisely the
class the task tells me not to wave through.

*Weakest honest correction:* "All four are corrected in this second and final remediation pass;
of the non-blocking comments those lanes raised, `N-C2`/`N-C4`/`N-2`/`CN-1`–`CN-6` are corrected,
and `N-C3` (contention-bound governance tension) and `N-C5` (list completeness) are recorded as
accepted/deferred rather than corrected."

**Additional non-blocking accuracy comments in §20/§20.1:**

- **`CN-b5`** — §20.1's column header "Verdict on generation 1" (L930) mislabels its object: the
  CERT2-* lanes certified the **revision produced by remediating generation 1** (`f161b544`), not
  generation 1 (the `082a195` artifact, certified by CERT-1/2/3). The values are right; the label is
  not. Suggested: "Verdict on the gen-1 remediation (`f161b544`)".
- **`CN-b6`** — §20's numbered list is introduced under "The union of justified blockers was
  resolved in **one** remediation pass" (L892) but items 14–16 are second-pass corrections
  (they cite §20.1). Accurate content, mixed attribution; suggest a sub-heading split.

---

## 5. Item 5 — New claim accuracy

**Verdict: PASS — all five enumerated claims are TRUE.** (One further new factual phrase is FALSE as
worded; recorded as `CN-b4` in item 3.)

**(a) The final design's §9.x heading sequence is contiguous — TRUE.**

```text
$ grep -n '^### 9\.' <design>
416:### 9.1  424:### 9.2  439:### 9.3  455:### 9.4  464:### 9.5  481:### 9.6
487:### 9.7 Causal deficit classification set (`C1`–`C7`) — the enumerated set
506:### 9.8 No-invented-threshold rule
$ grep -c '9\.9' <design>
0
```

The `f161b544` gap (9.6 → 9.8 → 9.9) is closed.

**(b) `§4(c)` no longer contains `C1 live`/`C2 offline` — TRUE.**

```text
$ grep -n -E 'C1 live|C2 offline' <design>
(no match)
$ sed -n '225p' <design>
| **(c)** Failure after partial artifact creation | … | live-injection: shim raises after the first
replace (barrier-verified). offline-synthesis: synthesize the resulting state by truncation | …
```

**(c) The design states the closure-check result is not known at this commit — TRUE.**

> L942–L945: "**Status of this revision.** The four generation-2 defects are corrected here, and a
> bounded closure check is scheduled against this revision; its result is **not known at this
> commit** and is therefore recorded in the run ledger rather than asserted here. This revision must
> not be described as fully certified until that check is recorded."

The ledger does record it as outstanding (L59–L60, `CERT3-A`/`CERT3-B` = `pending`), although its
locator is the dangling `(see §10)` of `REG-4`.

**(d) The ledger's no-threshold-rule reference now points at the section that contains the
no-threshold rule — TRUE.**

```text
$ git diff f161b544 4e9cdac -- docs/agent-runs/run-20260913-gate2-wp1/ledger.md | grep '9\.'
-… promoted into design §2.3/§5/§6/§9.7; closed/inactive |
+… promoted into design §2.3/§5/§6/§9.8; closed/inactive |
$ sed -n '506p' <design>
### 9.8 No-invented-threshold rule
```

**(e) `M3-8`'s scan genuinely cannot be tripped by the design's own §14 over-claim register as
scoped — TRUE.**

`M3-8` (L656–L661) now scopes the scan to "any Gate-2 **protocol, preregistration, or measurement
report**" and adds the parenthetical "**(this design rationale is excluded**, since it necessarily
quotes the forbidden claims in order to forbid them)". §14 (L746–L764) is inside this design
rationale (L753/L757/L758 would otherwise match `guarantee`/`production target`), as are the
document's own prohibition sentences (L607 "carry **no production SLA**", L656 itself). The scan
therefore cannot trip on this document. The old escape hatch ("outside an explicit prohibition
sentence") is gone, and the exclusion clause replaces it correctly. ✔

---

## 6. Item 6 — Residual over-claim sweep across the whole document

**Verdict: PASS for pass-2 damage** — no *new* over-claim was introduced in the changed regions
beyond `REG-5` (booked under item 4). **Two pre-existing over-claims remain in the document and are
reported here as the item requires; they are not pass-2 regressions.**

**`OC-1` (pre-existing, unchanged by pass 1 and pass 2) — L60–L61:**

> "Lane memos are **candidate evidence**; their findings were independently re-verified by the
> controller against the bytes before any were promoted into this design (§18)."

This is falsified by the design's own §18 L839 ("the first committed revision promoted one
child-lane assertion **without** the byte re-verification §18.1 claimed: the placeholder-digest
count") and by §18.1 L845–L848 ("it claimed re-verification of items that had not in fact been
re-counted"). The sentence was **already cited as falsified in generation 1**: `CERT-2`
BLOCKER-1 evidence line names "design L155–L156, **L55–L56**, L751–L760" — L55–L56 of `082a195` is
this exact sentence. It was never corrected, so the "independently re-verified … before any were
promoted" universal is a live over-claim of verification performed. *Weakest honest correction:*
"Lane findings were promoted only after controller re-verification against bytes; the
placeholder-digest count escaped that check and is corrected in §20."
*Disposition note:* pre-existing, not a new regression; it is a residue of a blocker marked closed
in generation 2, reported because item 6 mandates a whole-document sweep.

**`OC-2` (pre-existing) — L127 and L754:**

> L127: "**B0 is contractually complete and synthetically verified, but it is not executable
> end-to-end.**"
> L754: "It is contractually complete and synthetically verified; its adequacy at any authorized
> workload is `NOT_OBSERVED`."

The Gate-0 receipt (`origin/main:docs/gate0/implementation-receipt.md`) does record local synthetic
verification with PASS results ("T02 … synthetic tests passed", "Full synthetic Gate-0 verifier …
all PASS; `artifact_count=13`", "This receipt does not claim that real runtime execution
occurred"), so the claim is *supported* rather than invented — but it is stated without tying it to
that receipt, in a document whose §8 warns that synthetic verification is `MEASURED` "of the sealed
fixture set" and whose §2.2 shows no stage body executes. *Weakest honest correction:* "B0's frozen
surface passed the Gate-0 T00–T11 local/synthetic checks with real runtime execution `NOT_OBSERVED`;
B0 is not executable end-to-end." Graded a precision comment, not a defect.

**Swept and found honest (no action):** §8 L392–L395 (structural inference explicitly not
measurement), L397–L404 (`NOT_OBSERVED` list), L406–L410 (anti-inflation rules); §11 L607–L608
("None is satisfied today"); §11.3 L665–L675 (maturity ceiling), L696–L698; §14 L751–L764
(corrected-claim column, including L761's honest "verified synthetically"); §18 L834 (placeholder
scan verified this lane: `grep -n -E 'TODO|TBD|XXX|FIXME'` matches only the criterion text itself);
§18 L838/L840/L841; §19 L863–L876 ("installed nothing … promoted no gate"); §20 L882–L884, L921–L922
(contract blob unchanged — independently re-derived); §20.1 L942–L945 (closure check not asserted).

---

## 7. Item 7 — Mechanism leakage and scope-creep regression

**Verdict: PASS.** No added sentence in the changed regions recommends, presupposes, or would let a
reader procure a queue, scheduler, lease, durable log, cache service, vector store, Drive
materializer, or proxy lifecycle; no scope widening; no contract mutation.

```text
$ git diff f161b544 4e9cdac -- <design> | grep '^+' | grep -v '^+++' | grep -inE \
    'queue|scheduler|lease|durable log|cache|vector|drive|proxy|broker|daemon|redis|kafka|materiali[sz]|scope|procure|adopt'
20:+ | **Internal consistency** … consistent with §13's rejection of pre-emptive adoption; no
      mechanism is recommended anywhere …
29:+ 16. `M3-8`'s scan scoped to the protocol/preregistration/report artifacts, and `M3-4`'s `errno=8`
$ git diff f161b544 4e9cdac -- docs/agent-runs/run-20260913-gate2-wp1/ledger.md | grep '^+' | grep -inE '<same list>'
(no match)
```

Both hits are benign: a negation ("rejection of pre-emptive adoption"; "no mechanism is
recommended") and "scoped" in the sense of narrowing a scan. The remaining changed passages are
deficit-class definitions with falsifiers (§9.7, including `C7` L500 "**never justifies a
mechanism**"), a `BR-9`/`PRECONDITION_UNMET` statement (§11.3 L666–L667), and a statement that a
`BR-9` disposition "licenses no mechanism" (§12 L697–L698). §20.1's closure-check paragraph widens
nothing. The shared contract is byte-identical across the pass
(`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` at both revisions; empty `git diff`).

---

## 8. Summary of findings

**New regression blockers (pass-2 damage only):**

| ID | Item | New regression | Evidence |
| --- | --- | --- | --- |
| **REG-4** | 1 | Pass 2 authored an unresolvable in-ledger cross-reference: `CERT3-A`/`CERT3-B` rows point at `(see §10)`, but the ledger has only §§1–8 and design §10 is unrelated. Same defect family as the gen-2 `REG-3` it was fixing. | `ledger.md:59–60`; `grep -n '^#\{1,3\} ' ledger.md` → 1,12,27,43,64,68,73,90,99,121,137 |
| **REG-5** | 4 | §20.1 (L936–L940) claims the pass corrected "the non-blocking comments those lanes raised"; CERT2-B `N-C3` (contention-bound tension, §5 L267 vs DEP-7 L778 / §13.2 L732 / AR-4 L820) and `N-C5` (§20 list still omits C-1/C-2/C-3) are untouched. An over-claim of work performed in the certification record. | design L940; CERT2-B §4; pass-2 diff touches none of L732/L778/L820 |

**Non-blocking new defects/inconsistencies (pass-2 damage):** `CN-b1` residual `(c-live)` label at
L249 after the L225 rename; `CN-b4` "one validator formatting path" at L282 mischaracterises
`src/gate0/contracts/validator.py:213` (policy-expiry comparison).

**Non-blocking §20/§20.1 presentation issues:** `CN-b5` mislabelled table column "Verdict on
generation 1"; `CN-b6` pass-2 items 14–16 listed under the first-pass corrections header;
`CN-b3` §18 (v) retry-bound correction absent from §20's list.

**Pre-existing items reported for the record (not pass-2 regressions):** `OC-1` (L60–L61
verification over-claim, previously cited by CERT-2 B1 and never corrected); `OC-2` (L127/L754
"synthetically verified"); `CN-g1`/`CN-g2` (undefined `R10`/`R12`; `C1`–`C7` vs `C-1`–`C-11`
adjacency); `CN-b7` (ledger §8 frontier items stale after the §3 rewrite).

**Closed and confirmed closed (not re-litigated):** gen-1 13 blockers (`CERT2-A`/`CERT2-B`);
gen-2 `REG-1`/`REG-2`/`REG-3` (re-certification over-claim removed at L921–L922 and replaced by the
"not known at this commit" statement; `C1`/`C2` collision removed; ledger §9.7 → §9.8 corrected);
`CN-1`–`CN-6` and `N-1`/`N-2`/`N-C2`/`N-C4` addressed.

---

## 9. Final verdict

**CERTIFIED_BLOCKED**

Two **new** regression blockers introduced by remediation pass 2, both textual and one-line in cost:

- **REG-4** — `docs/agent-runs/run-20260913-gate2-wp1/ledger.md:59–60` carries a newly authored
  `(see §10)` reference that resolves to no section of the ledger (sections 1–8 only).
- **REG-5** — `docs/.../2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md:940`
  claims the pass corrected the generation-2 non-blocking comments; `N-C3` and `N-C5` are
  demonstrably unaddressed.

Everything else in scope passes: design cross-references all resolve (item 1, ledger-internal
reference excepted); all twelve identifier namespaces are complete and collision-free (item 2); the
renamed `§4(c)` sub-modes, the rescoped §5 threshold wording, the `BR-9` statements, and the §18/§20.1
rows are consistent (item 3); §20/§20.1's verdicts, blocker counts, 16-item list and "13 blockers
closed" claim are accurate (item 4); claims (a)–(e) are all TRUE (item 5); the whole-document
over-claim sweep found no new pass-2 over-claim beyond REG-5, with two pre-existing over-claims
reported (item 6); and there is no mechanism leakage, scope widening, or contract mutation (item 7).

No gate promoted; maturity remains `M1_CONTRACTED`; reliability/scale deficit remains `NOT_OBSERVED`.
This lane wrote one file and nothing else.
