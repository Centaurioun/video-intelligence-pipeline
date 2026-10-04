# RC2 — Evidence Lifecycle / Reproducibility Certification

**Verdict: `NOT_CERTIFIED`** (two material blockers; see §9).

---

## 0. Preflight tuple (recorded verbatim, before any substantive work)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recert-20260920/lanes/RC2-evidence-lifecycle-reproducibility
branch=agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC2-evidence-lifecycle-reproducibility
base_sha=e241d4ee5018c93a2da1fb69274e842c5aed7ce0
head_sha=e241d4ee5018c93a2da1fb69274e842c5aed7ce0   (at start; == base_sha, satisfies the start invariant)
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/lanes/RC2-evidence-lifecycle-reproducibility.md
```

Observed preflight commands:

| Command | Observed |
|---|---|
| `pwd` | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recert-20260920/lanes/RC2-evidence-lifecycle-reproducibility` |
| `git rev-parse HEAD` | `e241d4ee5018c93a2da1fb69274e842c5aed7ce0` |
| `git rev-parse --abbrev-ref HEAD` | `agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC2-evidence-lifecycle-reproducibility` |
| `git status --porcelain` | empty at start |

`HEAD == base_sha`, branch is not `main`, worktree path matches. **Preflight PASS.**

**Identity/model.** Run `run-20260920-gate0-reproducibility-recovery-remediation-final-recertification`,
lane `RC2-evidence-lifecycle-reproducibility`. Task: independent final certification (RC2) of the Gate-0
Stage-B C² v3 reproducibility-recovery design remediation, evidence-lifecycle / reproducibility scope.
Declared model/reasoning: `deepseek-flash` / reasoning `high`; work performed at high reasoning. No
subagents were spawned (prohibited).

**Assigned scope.** READ: the frozen design in full, archived certification/remediation records, and the
repository scripts the design makes claims about. WRITE: exactly one file — this memo. No remediation, no
design edit, no implementation planning, no live Stage-B probe, no network, no `git fetch`, no destructive
git; only `git add`/`git commit` of this memo on the lane branch.

---

## 1. Frozen subject verification

| Item | Expected | Observed | Command |
|---|---|---|---|
| design blob at base | `1454b4649872905ef49d12191ddfaf6e96d0481d` | `1454b4649872905ef49d12191ddfaf6e96d0481d` | `git rev-parse e241d4ee…:docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` |
| design sha256 | `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` | identical | `shasum -a 256 <design>` |
| design lines | `1593` | `1593` | `wc -l <design>` |

All three match. The design is read in full (lines 1–1593).

**Anchor cross-check (context only; RC1 owns provenance).** The design header (`:27–36`) and §1 (`:81`)
claim the remediation ledger owns the blob/sha256/line count and the closeout owns the introducing commit
SHA. Observed: `docs/agent-runs/…design-remediation/ledger.md:210–214` records exactly
`1454b464… / 60a96dc0… / 1593`; `…/closeout.md:47–48` records `43c155e7…`, `fa172e0…`, `d38a1a3f…`.
`git rev-parse d38a1a3:<design>` == `git rev-parse e241d4ee:<design>` == `git rev-parse HEAD:<design>` ==
`1454b464…`. The anchor is present and consistent. This is noted, not adjudicated (RC1 scope).

---

## 2. Files inspected and evidence base

**Design (frozen, read in full):** `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`
— §0–§15, with §5.1–§5.8, §5.7.1–§5.7.4, §5.7b, §5.7c, §6, §7, §8, §9, §13 (E-13/E-14/E-20/E-21/E-22/
E-23/E-25/E-28/E-29/E-33), §14.3 (MB-4/MB-5/RD-1/RD-2/RD-4/RD-7, O-1/O-4/O-6), §15.

**Archive evidence:**
- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md:118–153`
  (MB-4, MB-5 definitions and their cited predecessor lines).
- `…/lanes/FC2-reproducibility-evidence.md` (blocker provenance).
- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/{ledger.md,closeout.md}`.
- `…/lanes/R-B-evidence-procedure-reproducibility.md`, `…/lanes/R-D-review-completeness-regression-triage.md`
  (RD-1…RD-7, recommendation list §9.2 item 6).
- Predecessor revision text: `git show 7be6105d…:<design>` (lines 327/362/364/365/371/476/479/641).

**Runtime claims checked against (read in full):**
- `scripts/stage-b-build-app.sh` (23 lines)
- `scripts/stage-b-render-entitlements.py` (27 lines)
- `scripts/stage-b-discover-host.py` (127 lines)
- `scripts/target-safety-validate.py` (287 lines; existence and CLI shape)

---

## 3. Full normative lifecycle trace (execution order), per-step satisfiability

Order asserted at design `:425–428`: `C1 → C2 → C3 → C4 → C5 → C6 → C7 → C7a → C8 → C7b → C9 → C9a →
C9b → C7c → C10 → C11 → C12`. The §5.2 table is stated to be in execution order. Trace:

| Step | Requires | Creates | Consumes | Satisfiable at that point? |
|---|---|---|---|---|
| C1 | generation identity, tool-source identities, §5.6 allowlist (`:407`) | A7, A15 | — | **YES** |
| C2 | one discovery run into a generation-scoped tracked path, frozen argv (`:408`) | A1 | — | **YES** (procedural no-overwrite; §5.7c discloses `BASELINE_INPUT_EXISTS` is not machine-enforced at Tier 0) |
| C3 | re-read discovery + verify digest (`:409`) | — | A1 | **YES** |
| C4 | draft frozen-input `MANIFEST.sha256` (`:410`) | A14 (draft) | A1 | **YES as a draft**; A2 does not exist until C6, so finalization cannot occur before C6 — the design defers it to C7b, which is consistent |
| C5 | resolve/record output root + source; record effective input projection incl. `roots.output`; exact argv (`:411`) | A5 | A1 | **YES** |
| C6 | render from frozen discovery with recorded `--output-root` (`:412`) | A2 | A1 | **YES** |
| C7 | verify render digest vs manifest (`:413`) | — | A2, A14 | **YES** |
| C7a | scratch copy of A1/A2; three equality conditions; "No build or sign may run before this holds" (`:414`, `:682–686`) | scratch only | A1, A2, A14 | **YES as written.** Note: this row's gate wording names C7a, not C7b (finding F7); the design elsewhere requires `S` before the build |
| C8 | record provenance/config/signing identity (`:415`) | A4, A6, A9 | — | **YES** |
| C7b | one commit `S` (parent = pre-existing head) adding A1,A2,A4,A5,A6,A7,A8,A9,A12(open),A14,A15,A16(pre-build),A17; re-read every anchor from `S`; record `S`'s SHA in ledger + A12/A16 post-build portions (`:416`, `:688–735`) | `S`, A8, A12(open), A16(pre-build), A17, A14 (final) | A1,A2,A4,A5,A6,A7,A9,A14,A15,A12(open),A16(pre-build) | **NO — see BLK-1.** A14 must digest A17 (`:472`) and A17 must digest A14 (`:475`); neither can be finalized first. Secondary unsatisfiability at C10, see BLK-2 |
| C9 | build+sign from scratch copies; extract A3 (stdout-only); validate allowlist (`:417`) | A3, A13 | scratch copies, A9 | **YES**, *if* `S` exists (BLK-1 blocks this precondition). The build script overwrites the scratch copies at `:11–12`; equality of the signed bytes to A2 is therefore established only post hoc (disclosed at `:755`) |
| C9a | every pinned/discovered root exists (`:418`) | — | A5 | **YES** |
| C9b | regenerate v3-bound target-safety artifact offline (`:419`) | A10 | A4, A5 | **YES** |
| C7c | for X in {A1,A2,A7,A14,A15} **and A17**: `sha256(worktree X) == sha256(git cat-file -p S:<X>)`; re-assert scratch A1/A2; `parsed(A3)==parsed(A2)`; B1; A16/`BASELINE_ANCHOR_NOT_APPLIED` (`:420`, `:737–756`) | A16 (result/delta) | `S`, A3, A14, A16(pre-build) | **Partly NO.** The X-set comparison is satisfiable; but C7c rewrites A16 (`:498`, `:748` requires A16 to *carry* `b1_result` at C7c), which invalidates A14's `A16(pre-build)` row → BLK-2 |
| C10 | §5.4 steps 1–9 (`:421`, `:510–565`) | A11 | A1,A2,A7,A14,A15,A16,A17, A6 | **NO — BLK-2.** §5.4 step 1 (`:512`) "Verify `MANIFEST.sha256`" plus A14's "verifiable with `shasum -c`" (`:472`) cannot pass once A16 was rewritten at C7c. Also F3 (A11 → A12(final)) |
| C11 | write generation record (`:422`) | A12(final) | A13, A12(open) | **YES**, but A12(final) invalidates A14's `A12(open)` row (`:472`) — latent only, since nothing re-runs `shasum -c` after C11 |
| C12 | one evidence commit `E` (direct parent `S`) + package-binding invariants + retention path-provenance audit (`:423`, `:768–790`) | `E` | A3,A10,A11,A12(final),A13,A16(result) | **YES as an audit** — but reachable only if C7b/C10 succeed (they do not). F5 records the audit's evasion channel |

**Conclusion of the trace:** the lifecycle is not executable in the stated order. The failure is not the
old MB-4 defect (the `git status` row is genuinely gone); it is a **new** unsatisfiability inside the
MB-5 fix, at two points: C7b (BLK-1, a mutual digest deadlock between A14 and A17) and C10 (BLK-2, the
manifest verification invalidated by A16's own C7c rewrite).

---

## 4. Per-item dispositions

### MB-4 — `EVIDENCE_NOT_RETAINED` bound to a C7a `git status --porcelain` condition, and §5.7/§8 bound the same code to different steps → **CLOSED (stated defects), with a new member of the same defect class**

- Predecessor text confirmed at `git show 7be6105d:<design>`: `:479` `| \`git status --porcelain\` over the tracked evidence paths is empty | \`EVIDENCE_NOT_RETAINED\` |`; `:641` binds it to `C12`. The two-stage mismatch was real.
- Current design: C7a's acceptance table (`:682–686`) contains only the three byte-equality conditions; no git condition. `grep -n -E 'git status|porcelain|clean tree|working tree is clean'` returns only `:400` (historical), `:638` (historical/corrective), `:781–782` (corrective, "a clean tracked tree is not a condition of this design anywhere"), `:1349`, `:1446` (E-13 and MB-4 corrective rows). **No live cleanliness condition exists.**
- `EVIDENCE_NOT_RETAINED` hits: `:423` (§5.2 C12 row), `:770` (§5.7.4 canonical definition, "bound to **C12 only**"), `:1011` (§8 row, "**C12** … **Not** a git-cleanliness condition, and **not** bound to C7a"), plus the two corrective rows. **One stage, one meaning.**
- The replacement meaning is positive and falsifiable in its intended domain (a digest naming bytes whose only home is outside `E`'s tree ⇒ `git ls-files --error-unmatch` failure or a scratch path). **However** it is not complete: it is path-based, so a digest recorded without a path (or with bundle-relative paths) is uncheckable, and clause (b) ("already existed at `S`") is not mechanically distinguishable from "added in `E`" by `git ls-files`. The design's own residual `R10` (`:1031`) states that A13/the signed bundle "conflicts with §5.1 clause 2 unless the signed bundle is captured as a tracked artifact". See F5. The design discloses this and routes it to OD-9 — honest — but MB-4's replacement mechanism therefore does not fully enforce the rule §5.1 states.
- **Disposition: CLOSED for the two recorded MB-4 defects** (row deleted, binding unified). The remediation nonetheless reintroduces a condition a correct run cannot satisfy at C10 (BLK-2), so MB-4's *pathology* (unsatisfiable sequencing among evidence artifacts) is not eliminated.

### MB-5 — pre-build anchor's anti-laundering property asserted, not delivered → **NOT_CLOSED**

Sub-item accounting (against the closeout's four cited defects, `closeout.md:138–153`):

| MB-5 sub-defect | Status in this revision | Evidence |
|---|---|---|
| anchor was mutable in-tree ledger text with no commit requirement | **FIXED in shape** — a real commit `S` before the build | `:416`, `:640–642`, `:688–735` |
| "the run ledger" ambiguous | **NOT disambiguated** — the phrase survives unnamed at `:695`, `:700`, `:715`, `:735`; R-D §9.2 item 6 explicitly asked for a named, committed location | `:730–735` argues the commit is now the anchor of record, which removes the security weight, but the named location is still absent |
| A17 itself was a post-build artifact | **FIXED** — A17 is committed in `S` pre-build | `:475`, `:692`, `:713` |
| A7 anchored but never post-checked | **FIXED** — A7 is in the C7c set | `:420`, `:743`, `:999` |
| **the anti-laundering property is delivered** | **NOT DELIVERED** — the anchor pair cannot be constructed (BLK-1) and the manifest verification that would cover the non-anchored entries cannot pass (BLK-2) | `:472`, `:475`, `:512`, `:498`, `:748` |

- The design *claims* the property: `:1447` ("Immutability is by content addressing, so a post-build rewrite of A1/A2/A7/A14/A15/A17 is detected at C7c") and `:472` ("cannot launder a clobbered artifact").
- The claim is still an assertion over an unsatisfiable artifact graph. **MB-5 is NOT_CLOSED** for the reason it was originally blocked — the property is asserted, not delivered — even though three of its four enumerated mechanisms were correctly re-shaped.

### RD-1 — B1's preconditions undisclosed; the obvious scratch-`BUILD_ROOT` fix falsifies B1 → **CLOSED**

- Verified against source. `scripts/stage-b-build-app.sh:4` `BUILD_ROOT="${STAGE_B_BUILD_ROOT:-$ROOT/.stage-b-build}"`; `:11–12` pass `--output-root "${STAGE_B_OUTPUT_ROOT:-$BUILD_ROOT/output}"`; `:3` `ROOT="$(cd "$(dirname "$0")/.." && pwd)"`; `:11` passes `--worktree "$ROOT"`. Moving only `STAGE_B_BUILD_ROOT` to scratch therefore defaults `STAGE_B_OUTPUT_ROOT` to `<scratch>/output`, changing `roots.output` and the single read-write entitlement entry (`stage-b-render-entitlements.py:19–20`) → B1 (`:808`) fails. Confirmed exactly as RD-1 stated.
- The design states all three requirements together at `:651–677` (scratch `STAGE_B_BUILD_ROOT` **and** `STAGE_B_OUTPUT_ROOT` = canonical recorded root **and** canonical script copy), and discloses the lane-worktree/B1 interaction at `:758–766`. **CLOSED.**

### RD-2 — A14's scope contradictory; post-build artifacts had no manifest home → **PARTIALLY_CLOSED**

- The contradiction is addressed in form: C4 (`:410`) and A14 (`:472`) now agree that A14 is the
  **frozen-input** manifest, immutable after C7b; post-build artifacts are bound by A11's
  `package_digests` (`:469`) and the C12 package-binding invariants.
- It is not correctly closed: A14's enumerated list includes **A16(pre-build)** and **A12(open)** —
  the two artifacts the design itself rewrites in `E` — and A16 is in fact rewritten earlier, at C7c.
  The result is a live unsatisfiable verification at C10 (BLK-2) and a latent false `shasum -c`
  failure after C11. The list also includes **A17**, creating the mutual deadlock BLK-1.
- **PARTIALLY_CLOSED** (scope declared, but the declared scope is not internally consistent).

### RD-4 — §5.1 loses its only working check if MB-4 is repaired by deletion alone → **CLOSED in structure, weakened in force**

- `EVIDENCE_NOT_RETAINED` is given a new positive meaning at C12 (`:770–786`) before the old row is removed, and §5.1 clause 2 is re-founded onto it (`:397–401`). **CLOSED** as a design move.
- Residual: the audit's mechanical form is path-based and has a documented evasion channel, and `R10` (`:1031`) says §5.1 clause 2 is still violated by A13 pending OD-9. See F5.

### RD-7 / E-33 — self-referential anchor claims in the new lifecycle text → **PARTIALLY_CLOSED**

- A17's self-digest is correctly removed (`:475` "A17 records no digest of itself"; `:703–704`), and
  `S`'s SHA is confined to A12/A16 post-build portions (`:695–701`); the general rule is stated at
  `:698`. Those two sub-defects are fixed.
- The defect class is **not** eliminated: a **mutual** reference remains — A14 digests A17 and A17
  digests A14 (BLK-1) — and A11 is declared created at C10 while digesting A12(final) (finalized at
  C11) (F3). E-33's claim that the correction removed the class is therefore false for the mutual case.
- **PARTIALLY_CLOSED.**

### RD-3, RD-5, RD-6 (context)

- **RD-3** (three `C` vocabularies): the three-vocabulary table is present and explicit at `:430–442`, and §5.2's order note at `:425–428`. **CLOSED.** (No evidence-lifecycle impact.)
- **RD-5** (design existed only as uncommitted edit / self-claimed anchor): the design is committed; the
  anchor is present in ledger §10 and closeout `:47–48`, and `git rev-parse d38a1a3:<design>` ==
  `e241d4ee:<design>` == `1454b464…`. **CLOSED** (RC1 owns the provenance adjudication).
- **RD-6** (§15 `PASS` accounting false enumeration): §15 `:1572–1583` now enumerates the occurrences
  accurately. **CLOSED.**

### New material defects → **BLK-1, BLK-2** (§9)

---

## 5. The twelve explicit verifications

**V1. No stage requires a clean git tree before the evidence commit → PASS.**
`grep -n -E 'git status|porcelain|clean tree|working tree is clean|git clean'` → `:400`, `:638`, `:781–782`,
`:1349`, `:1446`. Every hit is historical/corrective; `:781–782` states the negative explicitly. The
predecessor's live row existed (`7be6105d:<design>:479`) and is absent from `:405–423` and `:682–686`.
`grep` for `must be committed|not yet committed|staged|uncommitted|clean` returns only non-conditions
(`:779`, `:781`, `:783`, plus history at `:345`, `:1068`).

**V2. `EVIDENCE_NOT_RETAINED` has one canonical meaning and one canonical stage → PASS (meaning), with a caveat.**
§5.2 C12 row (`:423`), §5.7.4 (`:770`), §8 (`:1011`) all bind C12 with the path-provenance meaning; the old
C7a row is genuinely **deleted**, not reworded (`7be6105d:479` vs current `:682–686`). The new meaning is
positive/falsifiable (path must be `git ls-files --error-unmatch`-tracked and not under
`.stage-b-build/`/scratch/swift products). **Caveat (loophole):** the rule is about digests that "name an
artifact", but the mechanical enforcement is "for each digested **path**" (`:778–780`) — a digest recorded
without a path, or with bundle-relative paths, is not checkable; and clause (b) "already existed at `S`"
is not enforced by `git ls-files --error-unmatch`, which cannot separate "existed at S" from "added in E".
The design's own `R10` (`:1031`) demonstrates the channel is live (A13/bundle). See F5.

**V3. `S` genuinely exists before build/sign → PASS in the stated order, with a wording weakness.**
Order `:426–428` places C7b before C9; `:692` "Before invoking the build, commit … `S`"; §5.1 (`:393–396`)
requires the signed inputs to be committed in `S` before C9. Nothing schedules a build before C7b: C9 is
the only build/sign step. Weakness F7: C7a's row reads "**No build or sign may run before this holds**"
(`:414`), naming C7a rather than C7b as the gate; read alone it would permit a build between C7a and C7b.
The normative §5.1 rule and the table order dominate, so this is a wording residual, not a loophole —
**but it is not the reason this lane fails; BLK-1 is.**

**V4. `S` is the frozen substantive candidate; C12's parent rule preserved "verbatim" → PASS in substance, FAIL in the literal "verbatim" claim.**
H→S→E diagram at `:709–720`; "exactly two commits" (`:706`); A7 records substantive blobs unchanged
from H (`:714`, `:961`); E adds only A3/A10/A11/A12(final)/A13/A16(result) (`:719`). Coherence of E's
parent rule with `EVIDENCE_PACKAGE_IS_THE_CANDIDATE` / `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION`:
E ≠ S and E touches no implementation path, so neither guard is contradicted (`:722–728`). However,
the current C12 row reads "whose direct parent is the **pre-build anchor commit `S`** — i.e. the frozen
substantive candidate" (`:423`); the exact predecessor phrase "whose direct parent is the frozen
substantive candidate" (`closeout.md:126`) does not appear there. `:718` marks the rule "preserved
**VERBATIM**" and `:1447` repeats it. Substance preserved; the "verbatim" characterisation is inaccurate (F9).

**V5. A17 is non-self-referential; verified by byte comparison against `git cat-file -p S:<A17>` → PASS.**
`:475` "A17 records no digest of itself"; `:692` anchor set "A1, A2, A7, A14, A15 — and A17 itself";
`:703–704` "verified by direct comparison against `git cat-file -p S:<A17>`"; `:743` C7c row; `:752–754`
restates. No self-digest requirement survives (the E-33 first-draft defect is fixed). **But the mutual
A14↔A17 edge remains (BLK-1), which V5 does not cover.**

**V6. `S` does not require its own SHA inside itself → PASS.**
`:698` "No artifact may record the hash of the commit that contains it (`S`'s SHA is not written inside
`S`)"; `:416`/`:695–700` place S's SHA only in the ledger and in A12/A16 **post-build** portions committed
in `E`; `:474` A16 "never inside `S`"; `:470` A12 "recorded only in its post-build portion, committed in
`E`". A12/A16 are correctly **excluded** from the C7c anchor set (`:420`, `:743`), consistent with their
S→E mutation. Search for a residual requirement that S's SHA be written inside S: none found.

**V7. Post-build re-check set exactly matches the pre-build anchor set plus A17 → PASS.**
Mechanical enumeration:
- A17's anchor set (`:475`, `:499`): `{A1, A2, A7, A14, A15}`.
- §5.2 C7b anchored set (`:416`): same five + A17.
- §5.7.2 (`:692`): "A1, A2, A7, A14, A15 — and A17 itself".
- §5.7.3 C7c table (`:743`): `{A1, A2, A7, A14, A15}` and A17 itself.
- §5.4 step 1 (`:512`): same five + A17's own bytes from `S`.
- §8 `FROZEN_EVIDENCE_MUTATED_BY_BUILD` (`:999`): "A1, A2, A7, A14, A15 or A17".
All five statements agree; A7 is no longer anchored-but-inert (the MB-5 sub-defect is closed). No anchored
artifact is un-post-checked and no post-checked artifact is unanchored.

**V8. Every load-bearing A1–A17 artifact has a creator and a consumer → PASS with one bookkeeping contradiction (F4).**
Re-derived all 17 rows of `:481–499`. Creators all exist within C1–C12 (A1 C2; A2 C6; A3 C9; A4/A6/A9 C8;
A5 C5; A7/A15 C1; A8/A12(open)/A16(pre-build)/A17 C7b; A10 C9b; A11 C10; A12 finalize C11; A13 C9;
A14 C4→C7b; A16 result C7c; A12/A16 home S+E). Each load-bearing row names ≥1 consumer, and the consumer
cited (`:483–499`) is the step that actually consumes it elsewhere in the design (spot-checked: A7's
"§5.4 step 2" at `:516`; A10's C9b/C15; A11's C12; A15's C9 validation (`:417`); A17's C7c).
**A12 is the only artifact declared non-load-bearing** (`:494`, `:592` `generation.json` non-load-bearing;
`:502`). **Contradiction:** `:494` nevertheless gives A12 the consumer "C11 collision check", while `:502`
states "the only artifact without a consumer is A12" (repeated in the remediation ledger `:190`). Internal
inconsistency in a non-load-bearing row (F4). No load-bearing flag was found to contradict its use.

**V9. No post-build rewrite launders an earlier clobber without detection → mostly PASS, with a precisely bounded residual.**
- Rewriting the worktree A1/A2/A7/A14/A15/A17 after `S` is caught at C7c (`:743` compares against
  `git cat-file -p S:<X>`); rewriting A14 cannot hide a clobber because A14 is itself in the anchored set.
- `E` cannot rewrite `S`'s content: `E` is a child commit; `S`'s tree is fixed by content addressing
  (`:730–735`). Content-addressing `S` is sufficient against accidental clobber and against worktree
  rewrites *while history is not rewritten*.
- **Residual hole (disclosed class):** nothing outside the mutable repository pins *which* commit is `S`.
  `S`'s SHA lives in the run ledger and in A12/A16 inside `E`; C7c's "read from the commit object `S`"
  takes `S` from the operator's own record. A dishonest producer can create a substitute anchor commit
  after the build, make it `E`'s parent, and populate A12/A16 with its SHA — no predicate re-derives `S`
  independently. This is the §42 producer-self-attestation residual disclosed at `R1`/`R12` (`:1022`,
  `:1033`), and it is a threat-model boundary rather than a hidden hole. **Recorded, not counted as a blocker.**
- Separately: rewriting the **non-anchored** A14 entries (A4, A5, A6, A8, A9) is covered only by
  §5.4 step 1's manifest verification — which BLK-2 shows cannot pass. That is a live detection gap.

**V10. No proof is vacuous; steps are honestly labelled → PASS with one overstatement (F8).**
- §5.4 step 3 (`:517–518`): genuine control (`RENDER_NOT_BYTE_REPRODUCIBLE`).
- §5.4 step 4 (`:519–527`): the note states "when the recorded and discovered roots agree this step cannot
  *fail*", but then calls it "a confirmation with a **real trigger**". Since C5 (`:411`, `:994`) already
  fails closed on `OUTPUT_ROOT_SOURCE_CONFLICT`, no run reaching C10 can diverge → the trigger is
  unreachable. The non-falsifiability is disclosed; the "real trigger" claim is an overstatement (F8).
- §5.4 step 5 (`:528–534`): honestly labelled "**cannot fail** on the unchanged renderer … it is not a
  live control"; the earlier unqualified "Require" was corrected (E-27/O-1). **Honest.**
- §5.4 step 6 (`:535–554`): effective-field perturbations must diverge; unread-field perturbations must
  not; `REPRODUCIBILITY_PROOF_VACUOUS` fires on **both** directions (`:553–554`, and §8 `:1009`: "an
  effective-field perturbation failed to diverge, **or** an unread-field perturbation did diverge").
  **Both directions verified.**

**V11. Effective-field and unread-field controls are meaningful on the described host/input shape → PASS.**
Verified by reading `stage-b-render-entitlements.py:13–20` (the renderer reads only
`roots.{worktree,worktree_src,python,python_runtime,model,synthetic,ffmpeg,ffprobe}`,
`tool_dependency_roots`, `python_dependency_roots`, and the `--output-root` argument / `roots.output`
fallback), and independently by executing the pure `render()` function in memory against a synthetic
discovery whose roots reproduce the governed build form (`PYTHONDONTWRITEBYTECODE=1`, no filesystem or
network side effects, no Stage-B probe):

```
baseline render digest: 417288c54286b5a9
read-only entries: 4 ['<canonical worktree>/', '<canonical worktree>/src/',
                      '/opt/homebrew/Cellar/mpg123/1.33.7/lib/', '/opt/homebrew/Cellar/zstd/1.5.7_1/lib/']
read-write entries: 1
eff: mutate roots.worktree               diverges=True  expected=True  OK
eff: mutate tool_dependency_roots entry  diverges=True  expected=True  OK
eff: ADD python_dependency_roots entry   diverges=True  expected=True  OK   ([] -> ["/tmp/…-extra"])
eff: mutate --output-root                diverges=True  expected=True  OK
unread: mutate signing.common_name       diverges=False expected=False OK
unread: mutate tools.*.digest            diverges=False expected=False OK
unread: mutate schema_version            diverges=False expected=False OK
unread: mutate status                    diverges=False expected=False OK
```

This reproduces the design's stated four-read-path/one-write-root shape. `python_dependency_roots` is
**empty on the governed path by construction**: `stage-b-discover-host.py:124`
`tree_dependency_roots(python_runtime)` with `python_runtime = None` when `--python` is absent
(`:110–115`), returning `[]` at `:65`; `stage-b-build-app.sh:11` never passes `--python`. Hence the
design's channel-level "**add** an entry" specification (`:542–548`) is correct, and an in-place mutation
of the empty list would indeed be a no-op. `tool_dependency_roots` is non-empty on this host via the
mpg123/zstd Cellar globs (`stage-b-discover-host.py:120–123`), so that control genuinely diverges. The
four unread fields are genuinely unread. **No remaining control was found that cannot fail.** (Caveat:
this validates the renderer's field sensitivity; the on-host discovery values themselves are
`NOT_OBSERVED`, §7.)

**V12. OUTPUT-ROOT / SCRATCH-BUILD-ROOT relationships do not falsify B1 → PASS.**
`stage-b-build-app.sh` verified line by line: `:3` `ROOT="$(cd "$(dirname "$0")/.." && pwd)"`; `:4`
`BUILD_ROOT="${STAGE_B_BUILD_ROOT:-$ROOT/.stage-b-build}"`; `:9` `APP="$BUILD_ROOT/StageBSandboxRunner.app"`;
`:11` discovery `--output "$DISCOVERY" --worktree "$ROOT" --output-root "${STAGE_B_OUTPUT_ROOT:-$BUILD_ROOT/output}"`;
`:12` render into `$ENTITLEMENTS` with the same output-root default; `:19` signs `$ENTITLEMENTS`; `:21`
writes `$BUILD_ROOT/codesign-entitlements.txt`; `:22` writes `$BUILD_ROOT/designated-requirement.txt`.
RD-1's mechanism is confirmed exactly, and all three requirements are stated together at `:667–677`.
The design's assertion of the `--output-root` default behaviour and the variable names is accurate.

---

## 6. Regression searches (mechanical, with observed results)

### Class C — EVIDENCE ORDERING
- *Verifier requires committed state before the commit stage:* `grep -n -E 'must be committed|not yet committed|staged|uncommitted|tracked tree|clean'` → only `:779`/`:781`/`:783` (the C12 audit is explicitly "staged but not yet committed"; "a clean tracked tree is not a condition of this design anywhere") and historical rows (`:345`, `:1068`, `:1350`). **No live committed-state precondition.** The old one (`7be6105d:479`) is gone.
- *Post-build artifact presented as pre-build anchor:* the C7b/S artifact set is genuinely pre-build (`:416`, `:713`); A17 is pre-build (`:475`); the post-build artifacts are A3/A10/A11/A12(final)/A13/A16(result) (`:719`). **No regression** — but see BLK-1/BLK-2 for the converse failure (pre-build artifacts declared to digest artifacts the lifecycle mutates).
- *Mutable scratch presented as durable evidence:* the C12 audit rejects scratch paths (`:778–780`); §5.3 keeps `.stage-b-build/` and the scratch-copy directory out of evidence homes (`:506–508`); `R10` (`:1031`) discloses that A13/the bundle still lacks a durable home. **Disclosed residual, not hidden.**

### Class A — SELF-REFERENCE (evidence-lifecycle aspect)
- *Artifact hashing its own bytes:* A17's self-digest removed (`:475`, `:703`). **Clear.**
- *Commit claiming its own SHA:* §5.7.2 general rule (`:698`); `S`'s SHA confined to A12/A16 post-build portions and the ledger; design's own header anchor is externally owned (`:27–36`). **Clear.**
- *Anchor referring to a future/uncreated artifact:* **FOUND.**
  1. **A14 digests A17 while A17 digests A14** (`:472` vs `:475`) — mutual, unsatisfiable (BLK-1).
  2. **A11 (creating stage C10, `:493`) must carry `package_digests` "over A3, A10, A12(final), A13 and A16" (`:469`), but A12 is finalized at C11 (`:494`)** — A11 as specified refers to an artifact that does not exist at its creating step (F3).

### Class D — BASELINE SEMANTICS (evidence-lifecycle aspect)
- *Generation-local reproducibility substituted for baseline-relative identity:* **NO.** §5.7b is explicit: B1 is "the authoritative baseline-relative anti-widening predicate" (`:811`); generation-local byte reproducibility is "**strictly weaker**" and "**must not** be recorded, described or accepted as satisfying Step D clause 1 in place of B1" (`:813–816`); `BASELINE_ANCHOR_NOT_APPLIED` is bound to C7c (`:748`, `:1001`) and consumes A16. §6 (`:939–942`) discloses that key-set closure is not value-level closure and that B1 is the Tier-0 cover. **Clean.**
- *A14/A11 manifest-home contradictions:* **PARTIALLY PRESENT.** RD-2's split (A14 = frozen-input, A11 = post-build `package_digests`) is declared, but A14's frozen-input list contains artifacts the lifecycle mutates (**A16** at C7c, **A12** at C11, **A17** mutually), producing BLK-1, BLK-2 and F3. The old "every artifact's digest" contradiction is replaced by a new one.

---

## 7. Unresolved blockers / `NOT_OBSERVED` register

- **NOT_OBSERVED:** the on-host `host-discovery.json` bytes, its invocation and run-state roots (design §11
  concurs; no generation-B artifact exists). V11 therefore validates the renderer's *field sensitivity*,
  not any on-host discovery value; the four-read-path/one-write-root shape was reproduced from the
  governed build form's synthetic equivalent, not from a retained discovery.
- **NOT_OBSERVED:** `tool_dependency_roots`' actual on-host membership for generation B — inferred from
  `stage-b-discover-host.py:120–123` plus the system's Cellar directories, not measured by a discovery run.
- **NOT_OBSERVED:** the signed bundle / `codesign` extraction for generation B (no generation B exists);
  B1's satisfiability in practice is a design-level argument.
- **NOT_OBSERVED:** implementation behaviour of `EVIDENCE_PACKAGE_*`, `PREBUILD_ANCHOR_NOT_FROZEN`,
  `FROZEN_EVIDENCE_MUTATED_BY_BUILD`, `EVIDENCE_NOT_RETAINED` — none of these has a Tier-0 implementation;
  they are normative design conditions. All findings above are from the design text and the scripts.
- **NOT_OBSERVED:** whether A11's `package_digests` and A13 record paths (their internal format is
  unspecified) — this is why F5's evasion channel cannot be excluded from the text alone.

---

## 8. Commands run (representative; all observed results cited above)

```
git rev-parse HEAD ; git rev-parse --abbrev-ref HEAD ; git status --porcelain
git rev-parse e241d4ee…:<design>            -> 1454b4649872905ef49d12191ddfaf6e96d0481d
shasum -a 256 <design>                      -> 60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6
wc -l <design>                              -> 1593
grep -n -i -E 'git status|porcelain|clean tree|working tree is clean|git clean' <design>
grep -n 'EVIDENCE_NOT_RETAINED' <design>
grep -n 'frozen substantive candidate' <design>
grep -n -i 'pre-sign' <design>
grep -n -i -E 'circular|cycle|mutual|self-referen|its own digest|own hash' <design>
grep -n 'A11' / 'A12' / 'A14' / 'A16' / 'A17' <design>
grep -n -i -E 'must be committed|not yet committed|staged|uncommitted|tracked tree|clean' <design>
git show 7be6105d…:<design> | grep -n -E 'git status|porcelain|EVIDENCE_NOT_RETAINED'
git show 7be6105d…:<design> | grep -n -E '^\| A1[47] \|'
git rev-parse d38a1a3:<design> ; git rev-parse e241d4ee:<design> ; git rev-parse HEAD:<design>
sed -n '472p;475p' <design>                 # A14 and A17 rows, read verbatim
read scripts/stage-b-build-app.sh scripts/stage-b-render-entitlements.py scripts/stage-b-discover-host.py
PYTHONDONTWRITEBYTECODE=1 python3 <in-memory render() sensitivity harness>   # output reproduced in V11
```

No command performed a fetch, a network call, a build, a codesign invocation, a discovery run, a model or
dependency operation, or any write outside this memo.

---

## 9. FINAL VERDICT: `NOT_CERTIFIED`

### Blockers (exact)

**RC2-BLK-1 — MATERIAL: A14 and A17 form an unsatisfiable mutual digest reference, so the pre-build anchor commit `S` cannot be created.**
- Evidence: `design:472` — A14 (`MANIFEST.sha256`) is "the digest of every artifact that exists at the
  pre-build freeze (… **A17**)", and "its own digest is recorded in A17". `design:475` — A17
  (`signer-input-anchors.json`) records "the digests of A1, A2, A7, **A14**, A15". `design:416` and
  `design:691–695` require both to be committed together in `S`, and §5.7.2 requires every anchored digest
  to be re-read from `S` and verified, failing `PREBUILD_ANCHOR_NOT_FROZEN`.
- Why material: writing A14 requires A17's final bytes; writing A17 requires A14's final bytes. Neither can
  be finalized, so `S` cannot be created and C7b cannot pass, and §5.1 clause 1 / C9 cannot be reached. This
  is the MB-1/RD-7 self-reference defect class in mutual form; the E-33/RD-7 correction removed A17's
  *self*-digest but not the A14→A17 edge, and the design nowhere excludes A17 from A14's list (checked:
  `grep -n 'A14'` and the full A14 row).
- Consequence for the assigned scope: **MB-5 is NOT_CLOSED** — the anti-laundering property the remediation
  claims to deliver cannot be instantiated.

**RC2-BLK-2 — MATERIAL: A14's frozen-input manifest digests A16(pre-build), which the lifecycle rewrites at C7c, so §5.4 step 1's manifest verification at C10 cannot pass on a correct run (the MB-4 defect class).**
- Evidence: `design:472` lists **A16(pre-build)** in A14 and states A14 is "verifiable with `shasum -c`".
  `design:498` gives A16 the creating stages "C7b (pre-build portion), **C7c** (result/delta)"; `design:748`
  requires that at C7c "A16 carries `b1_result = \"SATISFIED\"`" (or the supersession record), so A16 is
  rewritten **before** C10. `design:512` (§5.4 step 1 = C10) then requires "Verify `MANIFEST.sha256`".
- Why material: the A16 row of the manifest no longer matches the worktree at C10, so the verification
  fails closed on a run that did everything correctly — exactly the MB-4 unsatisfiability pattern (a
  condition a correct run cannot satisfy, caused by execution order), relocated from C7a to C10. It also
  removes the only check covering A14's non-anchored entries (A4, A5, A6, A8, A9), which are not in the
  C7c anchor set. Latent second instance: A12(open) → A12(final) at C11 (`design:494`) makes the
  "verifiable with `shasum -c`" claim false after C11 as well.
- Consequence for the assigned scope: **RD-2 is PARTIALLY_CLOSED**, and A14's manifest home is still
  internally inconsistent.

### Non-blocking findings (recorded, not decisive)

- **F3 (class A, ordering):** A11's creating stage is C10 (`design:493`) but its content must include
  `package_digests` over **A12(final)** (`design:469`), which is finalized at C11 (`design:494`). A11 as
  specified refers to an artifact that does not exist at its creating step. The design should state A11's
  finalization at/after C11 or remove A12(final) from the C10-created record.
- **F4 (bookkeeping):** `design:494` gives A12 the consumer "C11 collision check", while `design:502`
  (and remediation `ledger.md:190`) claim "the only artifact without a consumer is A12". One of the two is
  wrong.
- **F5 (audit completeness / `R10` tension):** §5.7.4's mechanical check is path-based, so a digest without
  a path (or with bundle-relative paths) is uncheckable, and clause (b)'s "already existed at `S`" is not
  enforced by `git ls-files --error-unmatch`. `design:1031` (R10) itself states that A13/the signed bundle
  "conflicts with §5.1 clause 2 unless the signed bundle is captured as a tracked artifact", pending OD-9.
  The audit is positive and falsifiable in its intended domain but does not fully enforce the rule §5.1
  states.
- **F6 (RD-5/RD-2 residue):** "the run ledger" remains unnamed (`design:695`, `:700`, `:715`, `:735`)
  despite R-D §9.2 item 6 asking for a named, committed location. The anchor-of-record is now the commit
  (`:730–735`), so this is a traceability residual, not a security hole.
- **F7 (wording):** C7a's "No build or sign may run before this holds" (`design:414`) names C7a rather than
  C7b as the pre-build gate; §5.1 and §5.7.2 independently require `S`. 
- **F8 (overstatement):** §5.4 step 4 (`design:522–523`) calls itself "a confirmation with a real trigger",
  but C5 (`design:411`) already fails closed on the same condition, so the trigger is unreachable; the
  non-falsifiability *is* disclosed, the "real trigger" phrasing is not accurate.
- **F9 (inaccurate claim):** `design:718`/`:1447` say C12's parent rule is preserved "**VERBATIM**",
  but the C12 row (`design:423`) now reads "direct parent is the pre-build anchor commit `S` — i.e. the
  frozen substantive candidate". Substance preserved; the literal claim is false.
- Cross-lane note (not adjudicated here): the design's own anchor chain (blob `1454b464…`, sha256
  `60a96dc0…`, 1593 lines, introducing commit `d38a1a3f…`) is present and consistent with
  `d38a1a3:<design> == e241d4ee:<design> == HEAD:<design>`. Provenance/state questions belong to RC1;
  evidence-set completeness belongs to RC4.

### One-line conclusion

The remediation genuinely fixed MB-4's two recorded defects (the live C7a `git status` condition is
deleted; `EVIDENCE_NOT_RETAINED` is single-staged and single-meaning at C12) and correctly re-shaped three
of MB-5's four enumerated mechanisms — but the MB-5 anchor it introduces is **unsatisfiable** (A14↔A17
mutual digest) and the manifest verification that supports it **cannot pass on a correct run** (A16's C7c
rewrite invalidates A14's `A16(pre-build)` row at C10). MB-5 is therefore **NOT_CLOSED**, and this lane
returns **NOT_CERTIFIED**.
