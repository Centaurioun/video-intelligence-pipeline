# Run ledger — `run-20260920-gate0-reproducibility-recovery-design-remediation`

**Task:** bounded DOCUMENTATION/DESIGN remediation of the Gate-0 Stage-B C² v3 reproducibility-recovery
design against the seven material blockers (MB-1…MB-7) and fifteen non-blocking comments (NB-1…NB-15)
raised by the 2026-09-20 independent final certification.

**Owner instruction:** final-certification feedback remediation of the recovery **design** only. Not
runtime implementation, not an implementation plan, not a live probe, not a certification wave.

**Controller branch:** `controller/gate0/portfolio-v1`
**Controller worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
**Lane worktree root:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-remediation-20260920/lanes/`

## 1. Start-of-turn synchronization (`MAIN_AGENT_SYNC_PROTOCOL.md` §3)

| Item | Observed value | Disposition |
|---|---|---|
| Repository root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` | — |
| Current branch | `controller/gate0/portfolio-v1` | — |
| Local `HEAD` | `9c3fea78c3356829a4ac0459b656066c059346e6` | — |
| `origin/controller/gate0/portfolio-v1` after `git fetch --prune origin` | `9c3fea78c3356829a4ac0459b656066c059346e6` | **MATCH** |
| Local `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | — |
| `origin/main` after fetch | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | **MATCH** |
| Ancestry `main` vs controller | `main` is **not** an ancestor of the controller branch | expected: the controller branch is the Gate-0 portfolio branch, not a `main` derivative; canonical `main` is unmodified |
| Pre-existing tracked dirty state | none (`git status --porcelain -uno` empty) | preserved |
| Pre-existing untracked state | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` | preserved, not modified |
| Sync disposition | controller branch == its remote; canonical `main` == `origin/main` | **SYNCED (start)** |

**Frozen wave base SHA (this remediation's records):** `9c3fea78c3356829a4ac0459b656066c059346e6`.

## 2. Executor model policy (this session)

Declared intent: parent/coordinator `deepseek-flash` / reasoning `high`; every review lane
`deepseek-flash` / reasoning `high`; the state-reconciliation lane `deepseek-flash` / reasoning
`high`. `deepseek-max` is **not** authorized and is **not** used.

Effective values, verified from the runtime surface available to this harness, are recorded in §6.

## 3. Object under remediation

| Item | Value |
|---|---|
| Design file | `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` |
| Design revision as received (`7be6105d`) | git blob `de0e1ebabad696593421105972db8c959ec7c1d5`; sha256 `6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0`; 932 lines |
| Failed certification subject | `7be6105dd7d89627006805ae371f3178f49a95ec` |
| Final-certification disposition under remediation | `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED` |
| Governing C² spec (revision 6) | file blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`; semantic blob `2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7` |
| Frozen v3 plan (revision 9) | blob `f6b89017f61ffc5dce4e6b1f2fe9929b268353f` |
| `CANONICAL_CONTRACTS.md` | blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |

## 4. Lane registry (frozen wave base = `9c3fea78`)

| Lane | Question | Reasoning | Write mode | Branch | Base SHA |
|---|---|---|---|---|---|
| `R-A-provenance-state-integrity` | Are MB-1/MB-2/MB-3 and NB-2/9/10/11/12/13/14/15 real, and what is the minimum correct correction? | high | REVIEW_ONLY | `agent/<run>/R-A-provenance-state-integrity` | `9c3fea78` |
| `R-B-evidence-procedure-reproducibility` | Are MB-4/MB-5 and NB-1/3/4/5/6/8 real, and what is the minimum coherent evidence-lifecycle correction? | high | REVIEW_ONLY | `agent/<run>/R-B-evidence-procedure-reproducibility` | `9c3fea78` |
| `R-C-authority-security-semantics` | Are MB-6/MB-7 and NB-7 real, and what is the unambiguous OD-1(a)/OD-1(b) semantics? | high | REVIEW_ONLY | `agent/<run>/R-C-authority-security-semantics` | `9c3fea78` |
| `R-D-review-completeness-regression-triage` | Coupled findings, contradiction displacement, next-certification blocker prediction, disclaim-only separation | high | REVIEW_ONLY | `agent/<run>/R-D-review-completeness-regression-triage` | `9c3fea78` |
| `S-state-reconciliation` | Independent Gate-0 state reconciliation and `COORDINATOR_STATE.md` candidate | high | CANDIDATE_WRITE (`docs/gates/gate0/COORDINATOR_STATE.md` only) | `agent/<run>/S-state-reconciliation` | post-remediation design SHA |

Each review lane may write **only** its own memo path
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/<lane_id>.md`.
No review lane may edit the recovery design, the specification, the implementation plan,
`COORDINATOR_STATE.md`, runtime code, tests, schemas, or scripts.

## 5. Allowed writes for this remediation turn

The parent may write only:

- the recovery design `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`;
- this run ledger and its `lanes/` memos (lane-owned) plus the lane-disposition records;
- a remediation verification record / closeout.

`docs/gates/gate0/COORDINATOR_STATE.md` may be written **only** by the exclusive-ownership
`S-state-reconciliation` candidate lane, and only through the parent's independent verification.

**Not modified by this turn (checked at closeout):** the governing C² specification, the frozen
revision-9 implementation plan, the historical 2026-09-15 v3 ledger, the `run-20260919` recovery
ledger and its lane memos, the `run-20260920` final-certification ledger/memos/closeout, runtime
code (`src/`, `scripts/`, `tests/`, `schemas/`, `macos/`), and canonical `main`.

<!-- MAIN-AGENT SECTION: model verification, lane dispositions, synthesis, deterministic checks,
     remediation record, verification, and closeout are appended below as the run progresses.
     Child lanes must not edit this file. -->

## 6. VERIFIED EFFECTIVE model/reasoning (AGENTS.md rule 21)

Verified by the parent from the runtime surface available to this harness:

```
~/.dsh/settings.yaml   agent-default-model:
                         provider: deepseek-official
                         model:    deepseek-flash
                         reasoningEffort: high
```

**Declared intent for this run:** parent/coordinator `deepseek-flash` / reasoning `high`; every review
lane `deepseek-flash` / reasoning `high`; the state-reconciliation lane `deepseek-flash` / reasoning
`high`. `deepseek-max` was **never requested and never used**; it appears nowhere as an executed model
value.

**Disposition.** `deepseek-flash` is **VERIFIED** for the parent and for every child lane. The
**child-scoped reasoning component is `NOT_OBSERVED`**: the harness exposes no per-child
model/reasoning attribute and `subagentModelSelectionPolicy` is `null`, so the declared `high` for each
child is the session default applied to that child, not an independently observed per-child record.
This limitation is recorded honestly rather than asserted away — the same limitation the
`run-20260919` and `run-20260920` runs disclosed. No lane reported `ESCALATION_REQUIRED`, and no lane
was assigned `off`/`low`.

## 7. Lane dispositions

| Lane | Head SHA | Memo commit | Changed paths (vs base) | Memo blob | Disposition |
|---|---|---|---|---|---|
| `R-A-provenance-state-integrity` | `67dadf4d4b191c78abc45f29862b96cf30bee9f4` | `67dadf4` | lane memo only | `8425c19cf06d5b5d3ee776c830e06b7d7772e628` | **INTEGRATED** |
| `R-B-evidence-procedure-reproducibility` | `c96fef5bc979a219994fbd3704b7ea0e3044ed8b` | `c96fef5` | lane memo only | `dbf2d349d279ac0b052193a8f38bd41189d4ced1` | **INTEGRATED** |
| `R-C-authority-security-semantics` | `5a269f3d72245dbbe214e041f79559f57ca82cb5` | `5a269f3` | lane memo only | `e331d206a404e8fef62e9301521a98525de796eb` | **INTEGRATED** |
| `R-D-review-completeness-regression-triage` | `896ecfc5ec5778e36f8d05ef21fa59777ca5f26e` | `896ecfc` | lane memo only | `a15bd66be36cd41edd5526831745f900e79e1f37` | **INTEGRATED** |
| `S-state-reconciliation` | `9f17fd043eba7a6ef6f0c764a4e1ff4c8345e498` | `9f17fd0` | `COORDINATOR_STATE.md` + own memo | `28d99272d0ac680a63fc64e57a00c9fb72aa911a` (memo) | **REJECTED — superseded base.** Method and evidence accepted (36 insertions / 0 deletions; 41/41 pre-existing non-empty lines preserved; surface kept digest-free), but the candidate bound its design-anchor citation to the **intermediate** design revision at its base `43c155e7…` (blob `d77374e3…` / sha256 `51f436d9…` / 1564 lines). The parent had amended the design after that base, so the candidate names a superseded revision as current — the MB-1 defect class on the very surface the lane exists to repair. Its **memo is preserved** (evidence), its **state-file candidate is rejected**; scope respawned as `S2-state-reconciliation` from the final revision |
| `S2-state-reconciliation` | see §13 | see §13 | `docs/gates/gate0/COORDINATOR_STATE.md` + own memo | — | see §13 |

**Parent verification of every preflight.** For each of the four review lanes,
`git diff --name-only <base> <head>` returned **exactly** that lane's own memo path, the untracked
listing was empty, the branch was the assigned lane branch, the worktree was never the canonical
controller worktree nor `main`, and `head`'s parent was the frozen wave base `9c3fea78…`. The lane
memos copied into the controller branch are **byte-identical** to each lane's own memo commit
(verified 4/4 by `git hash-object`). No review lane proposed a candidate change, so no candidate
disposition was required. No majority vote was taken; blocker materiality was verified by the parent
against repository evidence.

## 8. Parent synthesis — root cause, dependencies, and the one remediation design

**Root cause, per blocker (parent-verified against the repository, not taken from the reviewers).**

- **MB-1 / MB-2 (one provenance defect, two faces).** The generation-2 remediation closed
  R1-BLOCKER-1 by *asserting* that a different location records the frozen-revision anchor, without
  ever recording it, and it advanced only the normative content — not the document's own
  self-description. Consequently the design asserted a durability property it does not have, declared
  a gating blocker `FIXED` that is not fixed, and never disclosed that its final revision had had no
  independent review. Root cause: the "a commit cannot record its own hash" constraint was answered
  with a deferred pointer to a section that contains no SHA, instead of with an externally owned
  anchor.
- **MB-3.** The corrections register (§13) and the body (§2.4) diverged: E-5's replacement claim was
  itself only partially accurate, and the body was never propagated to. Root cause: treating the
  corrections register as sufficient without re-deriving the body text from it.
- **MB-4 / MB-5 (one lifecycle defect, one root cause).** The design's **only** commit was `C12`,
  placed **after** the build. With no pre-build commit there is nowhere immutable to fix a pre-build
  value and no way to enforce §5.1's durability rule; the `EVIDENCE_NOT_RETAINED` precondition was
  therefore borrowed from a *committed-state* rule and bound to a *pre-commit* stage, and the anchor's
  anti-laundering property was asserted in prose rather than delivered by a mechanism.
- **MB-6.** The OD-3 question text and M1's definition were carried over verbatim from the OD-1(b)
  framing while §5.7b was added later on the OD-1(a) framing; the terms "supersede" and "apply" were
  never reconciled, and no failure code covered the unsafe combination.
- **MB-7.** A16 was added as a load-bearing satisfaction record **without amending the §5.5 rule it
  contradicts**; that rule's "only … non-satisfaction" clause was written for the pre-A16 world.

**Dependencies among the seven blockers (verified).** MB-1 ⇄ MB-2 (same provenance pass);
MB-3 → MB-6 (the OD-1 instrument must not rest on a contradicted passage for MB-6 to be decidable);
MB-4 ⇄ MB-5 (same single root cause, fixed by one lifecycle change); MB-7 → MB-6 (MB-6's A16 routing is
admissible only once §5.5 is rewritten). The lifecycle↔authority seam is real: R-D's **RD-1** shows
that the obvious NB-8 fix falsifies B1, so NB-8 and MB-6 are one edit.

**Grouping check.** The expected classification (MB-1/2/3 provenance/state · MB-4/5 evidence lifecycle
· MB-6/7 authority semantics) was **CONFIRMED as a primary assignment but CONTRADICTED as a partition**
(R-D §1.4): NB-7 is materially adjacent to MB-6, and the lifecycle↔authority seam is load-bearing.

**One bounded remediation design (no C² architecture reopened).** The design document was edited in one
cohesive pass: a truthful, non-circular provenance chain and integrity anchor (MB-1/MB-2); a corrected
OD-1(a) corroboration paragraph resting on the v2-receipt chain (MB-3); a two-commit evidence lifecycle
with a pre-build anchor commit `S` that *is* the frozen substantive candidate and a single
evidence-package commit `E` whose direct parent is `S`, plus one canonical `EVIDENCE_NOT_RETAINED`
binding at C12 with a path-provenance meaning (MB-4/MB-5); a normative retention rule, an authoritative
B1, a re-characterised M1, a conditional Tier 2, and a fail-closed `BASELINE_ANCHOR_NOT_APPLIED` code
bound to C7c (MB-6); and a §5.5 rewrite plus a path-typed A16 field specification (MB-7). All
non-blocking comments were dispositioned, including eight that the final-certification closeout's
"union, deduplicated" list omitted, and six new blocker-grade findings raised by this run's own lanes.

## 9. Deterministic / static checks (before closeout)

| Check | Command | Result |
|---|---|---|
| All MB-1…MB-7 references present and dispositioned | `grep -c "MB-<n>"` for n=1..7 | **PASS** — 13/4/6/9/9/10/10; each has a §14.3 row |
| All NB-1…NB-15 references present and triaged | `grep -c "NB-<n>"` for n=1..15 | **PASS** — every ID appears; each has a §14.3 disposition |
| Omitted comments O-1…O-8 dispositioned | `grep -c "O-<n>"` for n=1..8 | **PASS** — all eight dispositioned in §14.3 |
| New findings RD-1…RD-7 dispositioned | `grep -c "RD-<n>"` for n=1..7 | **PASS** — all seven dispositioned in design §14.3 |
| No self-referential digest/anchor claim remains in the design | `grep -n "own bytes\|its own digest\|its own hash"` plus a manual read of the A12/A16/A17 rows and §5.7.2 | **PASS** — A17 records no self-digest and is verified against the commit object; `S`'s SHA appears only in the run ledger and in A12/A16's **post-build** portions committed in `E`; §5.7.2 states the general rule (RD-7 / §13 E-33) |
| No contradictory "supersede / retain B1" wording | `grep -n -i -E 'supersed\|re-anchor'` | **PASS** — the only normative uses are the corrected ones (§5.7b retention rule, OD-3 M1, conditional Tier 2, OD-1 consequence, §15 vocabulary, and historical-record quotations) |
| `EVIDENCE_NOT_RETAINED` has exactly one binding | `grep -n 'EVIDENCE_NOT_RETAINED'` | **PASS** — §5.2 C12 row, §5.7.4 (the canonical definition), §8 row (bound to C12 only), §13 E-13/E-21, §14.3. The old C7a `git status` row is **deleted** |
| Step ⇄ code binding is two-way and single-valued | mechanical parser over §5.2's step table and §8's rows | **PASS** — no code declared in §5.2 is absent from §8; no code in §8 is undeclared in §5.2; **every** §5.2 step (C1–C12, C7a, C7b, C7c, C9a, C9b) has ≥1 bound code; and no code is bound to more than one canonical stage. `EVIDENCE_NOT_RETAINED` → **C12 only**; `PREBUILD_ANCHOR_NOT_FROZEN` → **C7b**; `BASELINE_ANCHOR_NOT_APPLIED`, `FROZEN_EVIDENCE_MUTATED_BY_BUILD`, `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` → **C7c** |
| No step requires a clean tracked tree | `grep -n 'git status --porcelain'` | **PASS** — only the historical-corrective mentions in §5.7.4/E-13; no live condition |
| Every load-bearing A1–A17 artifact has a creating stage, owner and consumer | §5.3 lifecycle table + coverage audit | **PASS** — A12 is the only consumer-less artifact and §5.5 declares it non-load-bearing |
| A16 semantics are path-specific and non-contradictory | §5.3 A16 row + §5.7b + §8 | **PASS** — disjoint `b1_*` / `owner_*` field sets selected by an explicit discriminator; no field changes meaning by branch |
| Design certification history is chronological and truthful | header table, §1, §12, §15 | **PASS** — gen-1 → gen-2 `NOT_CERTIFIED` ×3 → gen-2 remediation (never certified) → 2026-09-20 `NOT_CERTIFIED` → this remediation `NOT_CERTIFIED` |
| Final-certification `NOT_CERTIFIED` is reachable directly from the design | `grep -n 'GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED'` | **PASS** — header, §12, §15 |
| No `PASS` is claimed | §15 PASS-accounting paragraph | **PASS** — enumeration corrected (RD-6) |
| Frozen C² spec blob unchanged | `git rev-parse HEAD:<spec>` | **PASS** — see §12 |
| Frozen revision-9 plan blob unchanged | `git rev-parse HEAD:<plan>` | **PASS** — see §12 |
| Runtime/source/test/schema/macOS diffs empty | `git diff --name-only <base> <remediation> -- src scripts tests schemas macos` | **PASS** — see §12 |
| Canonical `main` unchanged | `git rev-parse main origin/main` | **PASS** — see §12 |
| Lane memos byte-identical to lane commits | `git hash-object` 4/4 | **PASS** |
| Placeholder / TODO scan on changed docs | `grep -n -E 'TBD\|TODO\|FIXME'` over the changed paths | **PASS** — none introduced |

## 10. Integrity anchor for the remediated design (MB-1, non-circular)

Recorded here, by the design's own single authoritative owner (this ledger), and **not** asserted
inside the design (a document cannot hash itself):

| Item | Value |
|---|---|
| Design path | `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` |
| Design git blob (**authoritative**) | `1454b4649872905ef49d12191ddfaf6e96d0481d` |
| Design sha256 (**authoritative**) | `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` |
| Design line count | 1593 |
| Predecessor revision (`7be6105d`, final-certification subject) | blob `de0e1ebab696593421105972db8c959ec7c1d5`, sha256 `6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0`, 932 lines |
| Introducing commit SHA of this revision | recorded in this run's `closeout.md` — **not** here, because a commit cannot record its own SHA |

**Anchor history (recorded, not hidden).** The remediation was committed at `43c155e7…` with the design
at blob `d77374e3508b425432fdc87f6e248264dd92de13` (sha256 `51f436d9715d8a1572858a47236167cf602899921cac04607ae027308ea5310f`, 1564 lines).
The parent's post-edit self-review then found **RD-7 / §13 E-33** — the first draft of the new lifecycle
text required A17 to record a digest of its own bytes, and required `S`'s SHA inside A12/A16 whose
`S`-committed portions live *within* `S`; both are unsatisfiable self-references of exactly the MB-1
defect class. A second parent review then corrected stale internal cross-references (`§14 G-x` →
`§14.1 G-x`, `§5.7.2` used where C7c/§5.7.3 is meant, `C7a` used where the anchor commit C7b is meant),
clarified that Tier 0's "New substantive SHA: no" refers to **source** change, and recorded two further
`NOT_OBSERVED` items in §11. Each amendment landed in the **same commit** that updated this table, so
at every commit the recorded anchor matches that commit's design bytes. **Nothing in the design was
amended after the commit that carries the authoritative anchor above.** Historical anchors are preserved
here rather than overwritten, so a certifier can follow every change.

**Non-circularity.** The blob and sha256 are content-derived and commit-independent, so this ledger can
record them truthfully in the same commit that introduces the design. The one value that *cannot* be
recorded in that commit — its own SHA — is deferred to the closeout commit, which is exactly the
mechanism the design's header describes. `COORDINATOR_STATE.md` carries **no** digest; it points at
this ledger. The design itself asserts no self-hash and no unrecorded SHA, and states the general rule
(§5.7.2) that no artifact may record the hash of the commit that contains it.

**Supersession recorded forward (MB-1).** `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md:203`
declares `R1-BLOCKER-1` `FIXED` and `COORDINATOR_STATE.md:58` (as of `7be6105d`) asserted a design
sha256 record that did not exist; `git grep 6878197d`/`de0e1eba` at `7be6105d` returns no match. Those
historical files are **not** edited (they are preserved records of what was believed at the time).
This ledger **supersedes** that claim: R1-BLOCKER-1 is closed by the anchor recorded in §10 above and
by the state-surface correction produced by the `S-state-reconciliation` lane, not by the 2026-09-19
claim.

**Further forward corrections to the historical record (recorded, not applied).**

- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md:86–88`
  quotes a `grep -n 'ledger.md' <design>` result as if the design cited the `run-20260919` ledger path;
  the design's occurrences at that revision read "run ledger" (a future generation-B ledger), not the
  path (R-A finding 4). The MB-2 verdict is unaffected. The closeout is a historical certification memo
  and is **not** edited.
- The closeout's "Non-blocking comments (union, deduplicated)" list was **not** a complete union
  (R-D W-3); the omitted comments are dispositioned in design §14.3 under IDs `O-1`…`O-8`.
- The closeout's `NB-8` parenthetical "(fail-closed; disclosed via R10/OD-9)" **understates** the
  hazard: R10/OD-9 disclose the bundle's missing durable *home*, not the Tier-0 procedure destroying
  the only baseline-derivable bundle (R-D W-1, now stated in design §5.7.1).

## 11. Independent state reconciliation

`docs/gates/gate0/COORDINATOR_STATE.md` was edited **only** through the exclusive-ownership
`CANDIDATE_WRITE` state-reconciliation path, and the parent independently verified the candidate before
integrating or rejecting it. The path ran **twice**, and both outcomes are recorded:

| Attempt | Lane | Base | Head | Candidate state blob | Disposition |
|---|---|---|---|---|---|
| 1 | `S-state-reconciliation` | `43c155e7…` | `9f17fd043eba7a6ef6f0c764a4e1ff4c8345e498` | `c4abbb0d…` (98 lines) | **REJECTED — superseded base.** Method and evidence accepted; the candidate named the **intermediate** design revision (`d77374e3…` / `51f436d9…` / 1564 lines) and cited design §15 `:1518` as the current anchor. The design was amended after that lane's base, so the candidate asserted a stale anchor on the very surface the lane exists to repair (the MB-1 class). Its **memo is preserved**; its state-file candidate was **not** integrated, and it is not an ancestor of the accepted commit (`merge-base = 43c155e7…`) |
| 2 | `S2-state-reconciliation` | `d38a1a3f…` (**final design revision**) | `28db68a082d10e3c0c11d33c813e0ccbca99441c` | `657b2e6cb469852c3f875a1656df1129efad8eee` (185 lines) | **ACCEPTED and INTEGRATED** as `3ba6bf7` |

**Accepted candidate — parent verification (independent of the lane's own report).** Exactly the two
allowed paths changed; **123 insertions / 0 deletions** on the state surface; **no 64-hex digest**
anywhere on the surface (`grep -nEo '[0-9a-f]{64}'` → no match before or after); pre-existing non-empty
lines preserved **41/41** at `425d4b10` and **59/59** at `43c155e7` with 0 missing (re-measured by the
parent); the anchor citation names the **final** design values (`1454b464…` / `60a96dc0…` / 1593) in
abbreviated form and points at this ledger §10 as the owning location; and the superseded intermediate
values are explicitly labelled as the superseded `43c155e7` revision. The parent's own verification
therefore confirms the S2 lane's report rather than relying on it.

**Honest limitation (recorded, not glossed).** The reconciliation is independent of the design author
and is parent-verified, but the state it records still rests on artifacts produced by the same run
family, and **no independent certification pass over `43c155e7…` or `d38a1a3f…` has occurred.** The
state surface is therefore **`NOT_CERTIFIED` as an attested state**, and says so.

## 12. Final verification (recorded after the remediation commits)

| Check | Command | Observed |
|---|---|---|
| Design blob at the frozen remediation commit | `git rev-parse <HEAD>:<design>` | `1454b4649872905ef49d12191ddfaf6e96d0481d` — equals this ledger §10's authoritative row |
| Design sha256 | `shasum -a 256 <design>` | `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` |
| Design line count | `wc -l <design>` | 1593 |
| Frozen C² spec blob | `git rev-parse HEAD:<spec>` | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` — **unchanged** |
| Frozen v3 plan blob | `git rev-parse HEAD:<plan>` | `f6b89017f61ffc5dce4e6b1f2fe9929b268353f` — **unchanged** |
| `CANONICAL_CONTRACTS.md` blob | `git rev-parse HEAD:<contracts>` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` — **unchanged** |
| Spec / plan / contracts diff vs wave base | `git diff --name-only 9c3fea78 HEAD -- <paths>` | **empty** |
| Runtime / source / tests / schemas / macOS diff vs wave base | `git diff --name-only 9c3fea78 HEAD -- src/ scripts/ tests/ schemas/ macos/` | **empty** |
| Historical ledgers / memos / closeouts diff vs wave base | `git diff --name-only 9c3fea78 HEAD -- docs/agent-runs/run-20260915-… docs/agent-runs/run-20260919-… docs/agent-runs/run-20260920-…` | **empty** |
| Canonical `main` | `git rev-parse main origin/main` | both `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` — **unchanged** |
| Pre-push workspace verifier | `bash scripts/verify-workspace.sh` | exactly the three historical `FAIL` lines + `PASS high-confidence secret scan`; **no new failure** |
| Lane memos byte-identical to lane commits | `git hash-object` 5/5 (R-A…R-D, S) vs each lane's `HEAD:<memo>` | **identical** |

**End-of-turn synchronization (`MAIN_AGENT_SYNC_PROTOCOL.md` §5/§9).** Recorded as observed facts.
A commit cannot record its own SHA, so the closeout-bearing commit's SHA and the post-push equality are
recorded in the follow-up end-sync commit rather than here.

| Item | Observed value |
|---|---|
| Start local SHA / remote (controller) | `9c3fea78c3356829a4ac0459b656066c059346e6` / `9c3fea78…` — **MATCH**; disposition `SYNCED (start)` |
| Start local `main` / `origin/main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` / same — **MATCH** |
| Pre-existing tracked dirty state | none; pre-existing untracked `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` preserved untouched |
| Commits added on `controller/gate0/portfolio-v1` | `43c155e7` (remediation), `fa172e07` (RD-7 self-reference fix + re-anchor), `d38a1a3f` (consistency pass + re-anchor), `3ba6bf7c` (state-reconciliation integration) |
| Remediation-integrity commit (introduces the final design) | `d38a1a3fdf2a031cc3055000c85d6f54c20e1d62` |
| Closeout-bearing commit SHA | `73cb037fded2e16fb7294b5c440966fbd1ec23fd` (introduces this run's `closeout.md`; recorded forward here because a commit cannot record its own SHA) |
| Canonical `main` after all commits | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`, equal to `origin/main`, **unchanged** |
| Push | fast-forward, non-force: `9c3fea7..73cb037  controller/gate0/portfolio-v1` |
| Post-push equality after `73cb037` | local `HEAD` == `origin/controller/gate0/portfolio-v1` == `73cb037fded2e16fb7294b5c440966fbd1ec23fd` — verified by `git fetch --prune origin` + `git rev-parse` |
| Pushed-state verifier | `bash scripts/verify-workspace.sh --require-pushed` — exactly the three historical `FAIL` lines + `PASS high-confidence secret scan`; **no new failure** |
| Final sync state | `SYNCED` (controller branch local == remote); canonical `main` local == remote, untouched |

## 13. State-reconciliation lane record (accepted candidate)

| Item | Value |
|---|---|
| Lane | `S2-state-reconciliation` |
| Branch | `agent/run-20260920-gate0-reproducibility-recovery-design-remediation/S2-state-reconciliation` |
| Base SHA | `d38a1a3fdf2a031cc3055000c85d6f54c20e1d62` (final design revision) |
| Head SHA | `28db68a082d10e3c0c11d33c813e0ccbca99441c` |
| Memo | `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/S2-state-reconciliation.md` (662 lines) |
| Candidate state surface blob | `657b2e6cb469852c3f875a1656df1129efad8eee` |
| Integrated as | commit `3ba6bf7cfd8cf217b3c72adce93f375da1efd20c` |
| Parent verification | **ACCEPTED** — see §11. The lane's own independent measurements (final design blob/sha256/lines, frozen blobs, `main`, the invariants, the three MB-1 sub-defects, history preservation, digest-free surface) were re-run by the parent and agreed |
| Lane-reported findings outside its write set | (a) the closeout does not exist at its base, so it declined to attribute any value to it — correct and now satisfied; (b) this ledger's §11/§13/registry named the rejected `S` lane — corrected in this commit; (c) a correction to the respawn briefing (the rejected candidate is reachable and is not an ancestor of the accepted base) — recorded in §11 |
| Lifecycle | `HANDOFF_READY` → `INTEGRATED` → `CLOSED` / `COMPLETED_INACTIVE` (no harness close operation exists). Rejected sibling `S-state-reconciliation`: `HANDOFF_READY` → `REJECTED` → `CLOSED`, memo preserved, never reused |
