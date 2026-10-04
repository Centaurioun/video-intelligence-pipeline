# Final certification closeout — Gate-0 Stage-B C² v3 reproducibility-recovery design

**Run:** `run-20260920-gate0-reproducibility-recovery-final-certification`
**Authorization:** the owner explicitly authorized ONE additional independent final certification
generation beyond the `SUBAGENT_LANE_PROTOCOL.md` §10.4 two-remediation-generation budget, strictly
for independent review, evidence verification, durable certification memos, and certification
ledger/closeout documentation. Remediation, design editing, implementation, implementation
planning, live Stage-B execution, provider/network activity, model download, dependency
installation, entitlement/signing widening, and Gate promotion were **NOT** authorized.
**Certification-only run.** No remediation was performed. No blocker was repaired.

## PRIMARY DISPOSITION

`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`

## Subject

| Item | Value |
|---|---|
| `CERTIFIED_FROZEN_SHA` (frozen certification base — object under review) | `7be6105dd7d89627006805ae371f3178f49a95ec` |
| Design file | `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` |
| Design git blob | `de0e1ebabad696593421105972db8c959ec7c1d5` |
| Design sha256 | `6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0` |
| Design line count | 932 |
| Controller SHA immediately before the closeout commit | `5a488bd` (memo-integration commit; all four lane memos integrated) |
| Current controller SHA at closeout | the tip of `controller/gate0/portfolio-v1` — the final certification commit is the commit that introduces this closeout file, identifiable by `git log -1 -- docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md`. Its SHA is reported in the run's final certification report; it is deliberately **not** asserted here, because a commit cannot record its own hash and asserting an unrecorded anchor is exactly the defect this certification raised as MB-1. |
| Current canonical main SHA | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` (unchanged) |

The object under review remained EXACTLY `7be6105d…` for the whole wave. Every lane started from
that SHA. The design blob and sha256 were re-verified independently by the parent and by all four
lanes.

## Lane verdicts

| Lane | Reasoning | Base SHA | Head SHA | Memo commit | Verdict |
|---|---|---|---|---|---|
| FC1-authority-spec-conformance | high | `7be6105d` | `8577bd050262b60c959e7b39776272a0179bb356` | `8577bd0` | **NOT_CERTIFIED** |
| FC2-reproducibility-evidence | high | `7be6105d` | `002a6148a159e0f5cab3f9ce50c56f4c4120f6f5` | `002a614` | **NOT_CERTIFIED** |
| FC3-security-nonweakening | high | `7be6105d` | `222815f9b62c3d0a9f75fab86d984330b9fd4eef` | `222815f` | **NOT_CERTIFIED** |
| FC4-state-process-reconciliation | high | `7be6105d` | `ee1dd92033dda1792a81069c943b593fcd927405` | `ee1dd92` | **STATE_RECONCILIATION_NOT_ATTESTED** |

All four lane preflights matched `7be6105d` with clean trees, correct lane worktrees (never the
canonical controller worktree, never `main`), and `git diff --name-only <base>..<head>` returning
**exactly** the lane's own memo path with an empty untracked listing.

No majority vote was taken. Blocker materiality was verified by the parent against repository
evidence. Blockers were **not** repaired.

## Union of justified material blockers

### MB-1 — `COORDINATOR_STATE.md` asserts a design-integrity anchor that does not exist, and the
recovery ledger declares the corresponding gating blocker `FIXED`

- **Raised by:** FC1 (B-1), FC4 (B-1). **Independently verified by the parent.**
- `docs/gates/gate0/COORDINATOR_STATE.md:58` (as of commit `7be6105d`) states that "the sha256 of the
  remediated design revision is recorded in
  `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md`".
- **Verification:** `git grep -n 6878197d 7be6105d -- .` → no match. `git grep -n de0e1eba 7be6105d
  -- .` → no match. The only 64-hex string in that ledger is the unrelated
  `c6e5d058…` (baseline digest). The final revision `7be6105d` is never named in that ledger.
- **Why material:** this clause was the generation-2 remediation for R1-BLOCKER-1 (the frozen
  post-remediation head being recorded nowhere), and
  `…/ledger.md:203` declares that blocker **FIXED**. The design-side half is also unfixed:
  design `:49` defers the post-integration head to "see §14", and §14 (lines 885–907) contains no
  SHA at all. The remediation record therefore certifies as closed a condition that remains open,
  and the remediated design has no recorded integrity anchor while several surfaces assert one
  exists.
- **Repair:** not performed (out of this turn's authority).

### MB-2 — The design's self-representation of its own certification provenance is wrong for the
artifact held, and it never discloses that its final revision was never certified

- **Raised by:** FC4 (B-2, B-3, B-4), FC1 (partially). **Independently verified by the parent.**
- The document header `:7–9` states "this document is the revision produced after certification
  generation 1 on frozen SHA `958fc4f6…`"; `:16–23` carries a "Revision note (certification
  generation 1)"; §12 `:858–860` describes generation 2 in the **future** tense; §14 `:885` is titled
  "Certification-generation-1 remediation record".
- At `7be6105d` the content **is** the generation-2 remediation: `git diff 44c33c4b 7be6105d`
  changes the design by +154/−48 lines and introduces §5.7b (B1), A16/A17,
  `FROZEN_EVIDENCE_MUTATED_BY_BUILD`, and two inline "(after certification generation 2)" markers
  (`:303`, `:753`).
- §15 `:930–932` states the design "survived six independent discovery lanes, one adversarial
  review, and two certification generations whose blockers were resolved without relaxing any
  security predicate". Generation 2 returned `NOT_CERTIFIED` ×3
  (`…/ledger.md:183–185`; memos `R1`, `R2`, `R3`).
- The design never cites the run ledger. Grepping the design for `ledger.md` returns only §5.3
  `:362` and §5.7 `:470`, which refer to a **future generation-B** ledger, plus the run-20260915
  "v3 ledger". The `run-20260919` ledger path is cited only as `…/lanes/` (header `:11`, §12 `:856`).
  The only accurate disclosure that "the final revision is **NOT independently certified**" lives at
  `…/ledger.md:214–227` and is **not reachable from the design**.
- **Why material:** it inverts how much independent assurance an owner reading the design would
  attribute to the text, and it is an overstatement of certification inside the formal §15 Standing
  section.
- **Repair:** not performed.

### MB-3 — §2.4's stated tracked corroboration for OD-1(a) is contradicted by the plan revisions it
cites and by the design's own §13 E-5

- **Raised by:** FC1 (B-2). **Independently verified by the parent.**
- Design `:178–182` claims "Plan revisions **1–3** explicitly qualified the baseline row … Revision
  **9** dropped that qualifier".
- **Verification:** plan revision 1 (blob `1dab3402…`, plan `:20`) has **no** baseline entitlement
  row at all (`b83479d` → 0 occurrences of `c6e5d058`). Revisions 2–3 (`511fa90:33`, `d1945ba:34`)
  carry **two** rows: the qualified row labelled "Baseline **rendered** entitlement policy sha256
  (`.stage-b-build/StageBSandboxRunner.entitlements`)" **and** a separate
  "Signed-bundle entitlement extraction sha256 (`codesign -d --entitlements :-`)" row with the same
  value annotated "(identical to the rendered policy)". The qualifier was dropped at revision **4**
  (`8ec3d41`), not revision 9 (revisions 4–9 all have 0 qualifier hits).
- The design's own §13 E-5 `:874` already corrected this to "revisions 2–3"; `:178` was not
  propagated. The design also **omits** the extraction row that would actually corroborate OD-1(a).
- **Why material:** OD-1 is the one security-relevant owner decision, and the design's stated
  tracked corroboration for its recommended reading points at revisions that record **conflation** of
  the two artifacts rather than the claimed reading. The OD-1(a) conclusion itself survives on the
  v2-receipt provenance chain (`macos-stage-b-c2-v2-receipt.md:54–59`, `:75`, `:117`, all
  parent-verified), so the defect is in the stated corroboration, not in the conclusion.
- **Repair:** not performed.

### MB-4 — §5.7 C7a's `EVIDENCE_NOT_RETAINED` row is unsatisfiable at the step it is bound to, and
§5.7 and §8 bind it to different steps

- **Raised by:** FC2 (blocker 1). **Independently verified by the parent from the design text.**
- `§5.7 :479` requires, as a C7a post-build condition, that
  "`git status --porcelain` over the tracked evidence paths is empty", failing with
  `EVIDENCE_NOT_RETAINED`.
- `§5.2 :338` places the **single** evidence-package commit at **C12**, which is *after* C7a, and
  C12 is normative ("One evidence-package commit, whose direct parent is the frozen substantive
  candidate"). At C7a the evidence artifacts are therefore necessarily uncommitted — the porcelain
  listing is non-empty (`?? <path>` / `A  <path>`), so the condition cannot hold.
- Under the narrow reading it is a no-op that cannot detect §8's gloss ("an evidence digest cites
  scratch state", `:641`). `§8 :641` binds `EVIDENCE_NOT_RETAINED` to **C12**, while `§5.7 :479`
  binds the same code to **C7a**.
- **Provenance:** this text is absent at `44c33c4b` and present only at `7be6105d` — i.e. introduced
  by the final, never-certified remediation.
- **Failure direction:** fail-closed (it cannot let a widened generation through), but it makes the
  procedure unexecutable as literally written.
- **Repair:** not performed.

### MB-5 — The pre-build anchor's anti-laundering property is asserted, not delivered

- **Raised by:** FC2 (blocker 2). **Independently verified by the parent.**
- `§5.3 :362` (A14) and `§5.7 :468–471` claim that anchoring the manifest digest before the build
  means "a post-build manifest rewrite cannot launder a clobbered artifact".
- The anchor is only "record[ed] … in the run ledger" with **no commit or immutability
  requirement**, and "the run ledger" is not disambiguated (so a post-build rewrite of the manifest
  has no mechanism that would be detected as such). A17 (`§5.3 :365`,
  `signer-input-anchors.json`), the other anchor home, is itself an artifact of the post-build C12
  evidence package. A7 is named in the anchor set but is **not** in the C7a post-check set
  (`:476` checks only A1/A2/A14/A15).
- **Nuance recorded by FC2 and confirmed:** the primary scratch-vs-manifest check (`:477`) is
  anchor-independent and does fail closed on an honest clobbering build. The unmet burden is
  specifically the post-build-rewrite case the design claims closed.
- **Provenance:** text absent at `44c33c4b`, present only at `7be6105d`.
- **Repair:** not performed.

### MB-6 — The recommended grant instrument (OD-3 / M1) still authorizes superseding the only
baseline-relative anti-widening predicate that §5.7b requires be retained

- **Raised by:** FC3 (blocker 1). **Independently verified by the parent.**
- `§10 OD-3 :697` recommends "YES / M1"; `:713–715` defines
  "**M1** … an **owner ruling** superseding Step D clause 1 for generation B"; `:698–701` still
  frames clause 1 as satisfied "by generation-local byte reproducibility".
- `§5.7b :496` states that "under OD-1(a), generation B **MUST** carry a baseline-relative pass
  condition" (B1), and `:506–509` states "the correct action is to **keep** the baseline check, not
  to supersede it. Superseding it is necessary only under `OD-1(b)`". OD-3's own Note `:724–726`
  agrees ("does not relax Step D clause 1 — it applies it"), and `§7 :599` states Tier 2 as an
  unconditional "Authority amendment re-anchoring Step D clause 1 for generation B".
- No §8 failure code detects the combination "OD-1(a) selected while B1 is not applied".
- **Why material:** by the design's own words (`:501–504`) B1 is the **only** detector of
  baseline-relative read-scope widening. An operator taking the recommended pair
  (OD-1(a) + OD-3/M1) literally can produce a widened-but-locally-reproducible generation B and
  describe it as non-widened. This is the generation-2 blocker R3-B2 only partially remediated.
- **Repair:** not performed.

### MB-7 — The newly added load-bearing A16 contradicts §5.5's generation-separation rule

- **Raised by:** FC3 (blocker 2). **Independently verified by the parent** (also flagged
  non-blocking by FC2).
- `§5.5 :412–413` states: "Generation A's baseline digest may appear in generation B **only** in a
  field explicitly named for non-satisfaction, together with the owner-visible delta record."
- A16 (`§5.3 :364`) is a **load-bearing** artifact defined as the "record of generation A's verbatim
  baseline digest, the OD-1 reading applied, and — under OD-1(a) — the **B1 pass-condition
  result**". Under OD-1(a) the baseline digest is therefore a **satisfaction target**, and A16
  carries a *satisfaction* record. `§5.7b :514` and `§8 :644` both require that record to live in
  A16.
- **Why material:** no admissible content specification exists for the artifact that carries the
  retention/supersession evidence for the sole baseline-relative predicate, so neither
  implementation nor verification can comply. Introduced by the final, never-certified remediation
  (absent at `44c33c4b`).
- **Repair:** not performed.

## What the wave confirmed as sound (not a blocker)

The union of lanes independently reproduced the design's central factual and procedural claims, so
the failure is **not** wholesale:

- `codesign -d --entitlements :-` on the still-present bundle = `c6e5d058…` (parent 2/2; FC3 3/3);
  renderer output = `3a2c93d0…`; parsed-equal / raw-unequal (768 vs 803 bytes); keys exactly the
  §5.6 three-key allowlist with **no** network key; 4 read-only + 1 read-write entries.
- The structural serialization proof holds: `codesign` emits a single-line XML header with an
  `https://` DOCTYPE while `plistlib` emits a multi-line, tab-indented `http://` header — so no
  `plistlib` output can equal `c6e5d058…`.
- Renderer determinism 3/3 (including a relocated copy and a different CWD); the governed build form
  projects 4 read paths + 1 write root, and the full form yields `6de6d8dc…` with exactly **8**
  read-only entries (design §13 E-1 confirmed).
- §5.4 steps 3/4/5 now genuinely require `bytes(render N) == A2` (generation-2 blocker R2-B2 closed).
- C7a's scratch-copy procedure genuinely closes the `stage-b-build-app.sh:8,11–12,19` in-place
  overwrite hazard; `stage-b-build-app.sh` never writes `docs/gate0/**`.
- The D-5 seam and OD-4's raw-file `sha256` choice are accurate; §4's withdrawn §16/§27.4 citations
  are correct and §26 `:1093` / §47.2 `:1694` are exact.
- V1/V2 disclosure (§6, §9 R9/R10) is honest: `verify_v3_receipt` is a fail-closed `NEEDS_WORK` /
  `V3_CERTIFICATION_WALK_NOT_YET_WIRED` stub, `derive_stage_b_v3_verdict` has **zero** production
  callers, the verifier CLI has no app/bundle argument, and `ENTITLEMENT_ALLOWLIST_VIOLATION` has no
  implementation and is correctly assigned to Tier 1.
- The four-way authority distinction (design approval / plan authority / implementation
  authorization / live-probe authorization) is explicit and sound; M1 has an on-point precedent
  (Owner Ruling B / D4); the V1/V2 layer boundary is real; no Tier-1 work requires a spec revision.
- The Generation-A historical failure is honestly characterised and not laundered; the baseline was
  not replaced.
- No lane could construct an end-to-end false "reproducible and non-widened" claim under OD-1(a)
  **as normatively written** in §5.7b/§8.
- 12 lane memos present in the frozen tree; 9 owner decisions present and typed; all cited spec
  line numbers exact; `COORDINATOR_STATE.md` annotation is history-preserving (41 pre-existing
  non-empty lines at `425d4b10`, 0 missing, insertions only).

## Parent independent checks (§8 of the owner instruction)

| Check | Result |
|---|---|
| Controller frozen SHA | `origin/controller/gate0/portfolio-v1` == local `HEAD` == `7be6105dd7d89627006805ae371f3178f49a95ec` at start — **PASS** (no `BASE_MOVED`) |
| `origin/main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` — **PASS** |
| Design blob / sha256 | `de0e1eba…` / `6878197d…`, 932 lines — **PASS** |
| Spec blob (rev 6) | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` — **PASS** |
| Plan blob (rev 9) | `f6b89017f61ffc5dce4e6b1f2fe9929b268353f`; unchanged from `7de380f` (revision 9) through `7be6105d` — i.e. the final remediation did **not** rewrite the frozen plan — **PASS**. (The *plan-file blob* differs across revisions 1–8, e.g. `ea4b660b…` at rev 4; only the recorded baseline *value* is constant from rev 4 on.) |
| `CANONICAL_CONTRACTS.md` blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` — **PASS** |
| Recovery ledger/memo ancestry | ledger + `parent-verification.md` introduced at `958fc4f`; 9 memos at `44c33c4`; 12 memos at `7be6105d`. Memo **content** at HEAD is byte-identical to each lane's own memo commit (12/12) — **PASS (content-preserving integration; not commit ancestry)** |
| All expected lane evidence present | 6 discovery + 3 gen-1 + 3 gen-2 memos + ledger + parent-verification — **PASS** |
| No runtime-code change `425d4b10`→`7be6105d` | `git diff 425d4b1 7be6105d -- src/ scripts/ tests/ schemas/ macos/` is **empty**; changed paths are docs only — **PASS** |
| No canonical-main modification | local `main` == `origin/main` == `e551bec…`; no commit of this turn touches `main` — **PASS** |
| No live-run artifact | `docs/gate0/macos-stage-b-c2-v3-receipt.md` does not exist at any commit; `git ls-files docs/gate0/runs` empty; `.stage-b-build/output/` empty; `live_v3_probe_executed: False` hardcoded — **PASS** |
| No Gate promotion | spec §51 `:1779/:1781/:1783`; maturity `M3_SYNTHETIC_READY`; Stage B `NEEDS_WORK` — **PASS** |
| No Stage-B `CERTIFIED_CANDIDATE_SHA` | absent from spec, code and artifacts — **PASS** |
| Current test-evidence claims correctly attributed | parent reproduced `1028 passed, 2 deselected` and the v3 falsifier+verdict slice `55 passed`, and the workspace verifier's exact three historical `FAIL` lines + `PASS high-confidence secret scan`. **Attribution correct, with one qualification** — see NB-1 |
| OD-1…OD-9 present and non-contradictory | all nine present and typed. **Present: PASS. Non-contradictory: FAIL** — MB-6 records an internal contradiction inside OD-3/§5.7b/§7 |
| Final design states it is not implementation authority | `:3–4` ("DESIGN ONLY — not an implementation plan, not an implementation authorization, not a promotion"), `:34–35` ("It authorizes nothing") — **PASS** |

**PARENT_INDEPENDENT_CHECK: FAIL** (MB-1, MB-2, MB-6 and MB-7 are parent-confirmed material defects in
the artifact and the state surface under review).

## Non-blocking comments (union, deduplicated)

- **NB-1.** The design's §1 `:61` figure "`1028 passed, 2 deselected, 0 failed`" is reproducible only
  in the canonical worktree, where the **untracked and not-gitignored**
  `.stage-b-build/stage-b-v2-run-config.json` is present. In a clean worktree the suite collects 1030
  and yields **1026 passed, 2 failed, 2 deselected** — the two failures are `FileNotFoundError` on
  that file (`tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:40`). Environment-dependent,
  not fabricated, but the environment dependency is exactly the untracked-scratch reliance the
  design's own §5.1 rule targets and should be disclosed.
- **NB-2.** §2.3 `:106–108` still claims `host-discovery.json` carries the bundle id and
  `hosts_digest`; §13 E-2 `:871` already corrects this. Not propagated.
- **NB-3.** §5.2 `:340–341` claims a two-way §5.2↔§8 correspondence; it does not hold for §8 `:631`
  (`BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` bound to a non-§5.2 "B1"), `:640`
  (`GENERATION_NAMESPACE_REUSE`), `:641` (`EVIDENCE_NOT_RETAINED`, bound to C12 not C7a) and the two
  self-declared V1/V2 rows.
- **NB-4.** §5.4 step 6's "mutated `python_dependency_roots` entry" control is a no-op on this host
  (that list is `[]`); measured to leave the digest unchanged. The channel-level reading still works.
- **NB-5.** A4/A5/A8/A9/A15/A16/A17 have no §5.2 creating step; A7 is anchored but never
  post-checked (see MB-5).
- **NB-6.** §5.2 C7a `:331` and §14 `:895` still say "pre-sign" although the C7a mechanism is
  post-build.
- **NB-7.** §8's `ENTITLEMENT_ALLOWLIST_VIOLATION` row `:634` lacks the Tier-0 "not fireable" caveat
  that the V1/V2 rows received; §5.6 constrains keys but not values.
- **NB-8.** §5.7 names only `STAGE_B_DISCOVERY`/`STAGE_B_ENTITLEMENTS`, so the build still re-signs
  and replaces the pre-existing bundle under `$BUILD_ROOT` (fail-closed; disclosed via R10/OD-9).
- **NB-9.** §1 `:55` cites `COORDINATOR_STATE.md:13` for maturity; the current line is `:22`.
- **NB-10.** §3 finding 13 "stale in 9 clauses" is corrected only by E-11 `:880` (5 bullets).
- **NB-11.** §1 `:53` cites plan `:11` for plan authorization; `:11` is the Spec line. §2.2 `:88`
  cites spec §28 for literal byte invariance, which is the owner ruling, not §28.
- **NB-12.** E-10 `:879` promises §15's wording is corrected to "Tasks 1–19 implemented, with the
  ledger table's per-task states as recorded"; that phrase appears only in E-10, and
  `COORDINATOR_STATE.md:29` still reads "Tasks 1–19 are DONE" unqualified.
- **NB-13.** Duplicate heading: "What explicitly does NOT happen" appears at both §5.7c and §5.8.
- **NB-14.** D-4 (the dangling `(Task 3 step 7)` cross-reference at plan `:71`) is recorded but
  assigned to no tier or OD.
- **NB-15.** `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` is stale (no Stage-B/C²/recovery content)
  — outside this turn's write scope; reported only.

## Verdict

| Lane | Verdict |
|---|---|
| FC1 | `NOT_CERTIFIED` |
| FC2 | `NOT_CERTIFIED` |
| FC3 | `NOT_CERTIFIED` |
| FC4 | `STATE_RECONCILIATION_NOT_ATTESTED` |
| Parent independent check | `FAIL` |

Because not all four lanes certified and the parent's independent check found material blockers:

## `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`

## Formal Gate-0 state after this certification (unchanged by it)

- maturity `M3_SYNTHETIC_READY`
- Stage B `NEEDS_WORK`
- `C12` `NOT_OBSERVED`
- live v3 probe `NOT_EXECUTED`
- no Stage-B `CERTIFIED_CANDIDATE_SHA`
- `NOT_PROMOTED`

## Owner decisions still required

`OD-1`, `OD-2`, `OD-3`, `OD-4`, `OD-5`, `OD-6`, `OD-7`, `OD-8`, `OD-9` — all nine remain
undecided. `OD-3`'s mechanism framing requires correction before it is put to the owner (MB-6).

## Authorization status after this certification

- `IMPLEMENTATION_AUTHORIZED`: **NO**
- `LIVE_PROBE_AUTHORIZED`: **NO**

No remediation generation was opened. The blocker set above is recorded and preserved, not repaired.
