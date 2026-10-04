# R-A-provenance-state-integrity — independent verification memo

## PREFLIGHT (recorded verbatim, before any substantive work)

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-remediation-20260920/lanes/R-A-provenance-state-integrity
branch=agent/run-20260920-gate0-reproducibility-recovery-design-remediation/R-A-provenance-state-integrity
base_sha=9c3fea78c3356829a4ac0459b656066c059346e6
head_sha=<observe with: git rev-parse HEAD>
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/R-A-provenance-state-integrity.md
```

**Observed preflight values (measured, not assumed):**

```
$ pwd
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-remediation-20260920/lanes/R-A-provenance-state-integrity
$ git rev-parse HEAD
9c3fea78c3356829a4ac0459b656066c059346e6
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-reproducibility-recovery-design-remediation/R-A-provenance-state-integrity
$ git status --porcelain
(empty — clean tree at preflight)
```

- `head_sha` at preflight = `9c3fea78c3356829a4ac0459b656066c059346e6` == `base_sha`. **PASS.**
- Branch is the lane branch, not `main`; the worktree is not the canonical main worktree. **PASS.**
- Canonical controller worktree read-only spot-check: `HEAD == 9c3fea78…`, `branch == controller/gate0/portfolio-v1`, `main == e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`. Read-only; no mutating git command was run against it.
- No network operation was performed (no `git fetch`), so remote/origin state is `NOT_OBSERVED` in this lane; all comparisons use local refs.

## MODEL / REASONING DECLARATION

- Model: `deepseek-flash`; reasoning: `high` (session default; declared intent for this lane is `high`).
- `deepseek-max` was **not** used and is not authorized. The work did not require materially more reasoning than `high`; no `ESCALATION_REQUIRED`.

## SCOPE

REVIEW_ONLY independent verification of the three material blockers grouped as **provenance / state-document integrity** for the 2026-09-20 Gate-0 Stage-B C² v3 reproducibility-recovery design remediation:

- **MB-1** — `COORDINATOR_STATE.md` asserts a design-integrity anchor that does not exist; the recovery ledger declares the corresponding gating blocker `FIXED`.
- **MB-2** — the design's self-representation of its own certification provenance is wrong for the artifact held, and it never discloses that its final revision was never certified.
- **MB-3** — §2.4's stated tracked corroboration for OD-1(a) is wrong (wrong revision range, wrong drop point, omits the extraction row).

Plus triage of **NB-2, NB-9, NB-10, NB-11, NB-12, NB-13, NB-14, NB-15**, and four additional analyses (minimum correct integrity anchor; correct chronological certification-provenance wording; correct OD-1(a) corroboration paragraph; stale/contradictory `COORDINATOR_STATE.md` assertions).

**Not in scope and not decided here:** OD-1 itself (which artifact Step D names) remains an owner decision. MB-4…MB-7 were read in the closeout but not re-measured (see `NOT_OBSERVED` register).

### Write discipline actually observed

- Only file written and committed: this memo. No edit to the design, `COORDINATOR_STATE.md`, any ledger, any spec, any plan, any runtime code, scripts, tests, schemas, or any other lane's memo.
- No implementation, no implementation plan, no live Stage-B probe, no provider/network request, no model download, no dependency installation, no protected/archive/scored/held-out media, no entitlement/signing widening, no spec revision, no frozen-plan revision, no Gate promotion, no destructive Git, no push.

## FILES INSPECTED (all read-only)

| Path | Why |
|---|---|
| `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` | MB-1, MB-2, MB-3, NB-2/9/10/11/12/13/14 subject |
| `docs/gates/gate0/COORDINATOR_STATE.md` | MB-1, NB-9, NB-12, additional analysis 4 |
| `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md` | MB-1 (`:203`, `:214–227`), MB-2 (`:183–185`) |
| `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/parent-verification.md` | MB-1 head-SHA search |
| `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/{closeout.md,ledger.md,lanes/FC1…FC4}` | reported blocker framing, criteria |
| `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` (+ revision blobs 1–9) | MB-3, NB-11, NB-14, frozen-plan blob check |
| `docs/gate0/macos-stage-b-c2-v2-receipt.md` | MB-3 stronger primary basis |
| `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md` | NB-11, NB-12 (task table) |
| `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` | NB-15 |
| `docs/project/STATE_MAINTENANCE_PROTOCOL.md` | anchor ownership (analysis 1), `COORDINATOR_STATE` ownership (analysis 4) |
| `scripts/stage-b-discover-host.py`, `scripts/stage-b-render-entitlements.py`, `scripts/stage-b-build-app.sh` | NB-2 |
| `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json` | NB-2 (`hosts_digest` home) |
| `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` | NB-11 (§28) |

## INDEPENDENTLY MEASURED EVIDENCE

### E-1. Frozen base is byte-identical to the certification subject

```
$ git rev-parse 7be6105d:docs/audits/2026-09-19-…-recovery-design.md
de0e1ebabad696593421105972db8c959ec7c1d5
$ git rev-parse HEAD:docs/audits/2026-09-19-…-recovery-design.md
de0e1ebabad696593421105972db8c959ec7c1d5
$ git cat-file -p HEAD:<design> | shasum -a 256
6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0  -
$ git cat-file -p HEAD:<design> | wc -l
     932
```

`COORDINATOR_STATE.md` blob at `7be6105d` and at `HEAD` are both `7b1880e5dbd8444b9761c7487074fac6fe855e92`.
The `run-20260919` recovery ledger blob at `7be6105d` and at `HEAD` are both `a113465d457389702d63f13b555c28d562d819c6`.
**Therefore the task statement's byte-identity claim is verified, not assumed.**

### E-2. MB-1 — the asserted integrity anchor does not exist (three independent counts)

```
$ git grep -n 6878197d 7be6105dd7d89627006805ae371f3178f49a95ec -- .
(no match; exit 1)
$ git grep -n de0e1eba 7be6105dd7d89627006805ae371f3178f49a95ec -- .
(no match; exit 1)
$ git grep -n '6878197d' HEAD -- . | grep -v run-20260920-gate0-reproducibility-recovery-final-certification
(no output; exit 1)
$ git grep -c '9c3fea78' HEAD -- .
(no match; exit 1)          # the current controller HEAD is recorded nowhere either
$ grep -nEo '[0-9a-f]{64}' docs/agent-runs/run-20260919-…-reproducibility-recovery/ledger.md | sort -u
117:c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
```

The only 64-hex string in the recovery ledger is the *baseline entitlement digest* `c6e5d058…` (line 117), which is unrelated to the design. The design sha256 `6878197d…` and blob `de0e1eba…` appear **only** in the final-certification run directory (files created *after* `7be6105d`).

```
$ grep -rn '7be6105d' docs/agent-runs/run-20260919-…-reproducibility-recovery/
(no match; exit 1)
```

The final remediation head `7be6105d…` is named **nowhere** in the entire `run-20260919` directory — not in `ledger.md`, not in `parent-verification.md`, not in any lane memo.

```
$ sed -n '885,907p' <design> | grep -nEo '[0-9a-f]{40}'
(no match)
$ grep -nEo '[0-9a-f]{40}' <design> | sort -u | awk -F: '$1>=885 && $1<=907'
(nothing)
```

Design `:49` says `see §14`; §14 is lines 885–907 and contains **no SHA of any length**. The only 40-hex values in the design sit at lines 6, 8, 48, 51, 52 (×2), 53, 54, 78, 150, 498, 853, 875 — none in §14.

**Additional MB-1 sub-defect found by this lane (not in the reported formulation).** `COORDINATOR_STATE.md:58` and design `:49` both call `958fc4f6…` "the design snapshot anchor". Measured, `958fc4f6` is a *different, shorter* revision of the same file:

```
$ for c in 958fc4f6 44c33c4b 7be6105d HEAD; do git rev-parse $c:<design>; done
958fc4f6 -> 2755df75f0d87d3dc8d2984d69850055ba1b7c97    (580 lines)
44c33c4b -> eb5b08dac0beae94581b28383d0e6fcaa346cc26    (854 lines)
7be6105d -> de0e1ebabad696593421105972db8c959ec7c1d5    (932 lines)
HEAD     -> de0e1ebabad696593421105972db8c959ec7c1d5    (932 lines)
```

So the "anchor" named on both surfaces (`958fc4f6`) is not the anchor of either the artifact under review (`7be6105d`/`de0e1eba`) or the current revision. It is the generation-1 **certification freeze** SHA, mislabelled as the design's own snapshot anchor.

### E-3. MB-2 — the artifact held is the generation-2 remediation, and generation 2 returned NOT_CERTIFIED ×3

```
$ git diff --stat 44c33c4b 7be6105d
 …/run-20260919-…/lanes/R1-authority-conformance.md   | 708 ++++
 …/run-20260919-…/lanes/R2-reproducibility-evidence.md| 568 ++++
 …/run-20260919-…/lanes/R3-security-nonweakening.md   | 282 ++++
 …/run-20260919-…/ledger.md                           |  65 +-
 …/run-20260919-…/parent-verification.md              |   4 +-
 …-reproducibility-recovery-design.md                 | 154 +++--   ← the design itself
 docs/gates/gate0/COORDINATOR_STATE.md                |   6 +-
```

The design diff is `+154/−48`; the design at `7be6105d` carries two inline markers literally reading "(after certification generation 2)" at `:303` and `:753`. Therefore the held content **is** the generation-2 remediation, as reported.

```
$ sed -n '181,185p' docs/agent-runs/run-20260919-…/ledger.md
| Certifier | Reasoning | Base SHA | Head SHA | Memo commit | Verdict |
| R1-authority-conformance   | high | 44c33c4b | 103c2c7fa6c82f0d77a423671f741b8c2d9d26a6 | 103c2c7 | NOT_CERTIFIED |
| R2-reproducibility-evidence| high | 44c33c4b | d8cd6847530f9c77aaee8570eb30d68e7a9808be | d8cd684 | NOT_CERTIFIED |
| R3-security-nonweakening   | high | 44c33c4b | d4283b7c28a274a5222fc6590bc57014ac7c84d8 | d4283b7 | NOT_CERTIFIED |
```

Recovery ledger `:214–227` ("Certification status of the final revision (disclosed, not glossed)") states in terms: "the final revision is **NOT independently certified**". That passage is the only accurate disclosure, and:

```
$ grep -n 'ledger\.md' <design>
(no match; exit 1)
$ grep -n 'run-20260919' <design>
5, 11, 856   # all three cite only the run's `lanes/` subdirectory, never ledger.md
```

So the design never cites `ledger.md`, `parent-verification.md`, or the final-certification closeout. A reader of the design cannot follow a link to the disclosure (the run directory is one level up from the cited `lanes/` path).

**Review-of-the-review correction.** The closeout (`:86–88`) asserts: "Grepping the design for `ledger.md` returns only §5.3 `:362` and §5.7 `:470`". Measured, `grep -n 'ledger\.md' <design>` returns **0 matches**; `:362` and `:470` say "run ledger" without the `.md` suffix. The closeout's *conclusion* (the disclosure is not reachable from the design) survives; its quoted grep result does not. This does not change the MB-2 verdict.

### E-4. MB-3 — plan revision history does not support the stated corroboration

Measured from the revision **blobs** named in the task, and cross-checked from the revision **commits** named in the closeout:

```
$ for r in 1dab3402b87b9eeb89daea43a04effcd42b0f7e9 df03980d37a77c311c3923cbd352580fb04c7198 \
           67c0cbf18540675ca0efcb42cdaf64970146d791 ea4b660b5ff2d5adbfd5937d4c856393bfe1227f \
           9d7a3aaa4a986e03d0d6e382dfbb03c3af83b478 b3d1cfa59e2db46edb5abe6946da102a797f9ece \
           f2e021aede427586d63c28b750f509a701c6fc30 3e48ae76fabd21721e6c8289223c059864ab5b53 \
           f6b89017f61ffc5dce4e6b1f2fe9929b268b353f; do
    printf '%s -> ' "${r:0:8}"; git cat-file -p $r | grep -c c6e5d058; done
1dab3402 -> 0     ← revision 1: NO baseline entitlement row
df03980d -> 7
67c0cbf1 -> 8
ea4b660b -> 4     ← revision 4: qualifier and extraction row already gone
9d7a3aaa -> 4
b3d1cfa5 -> 4
f2e021ae -> 4
3e48ae76 -> 4
f6b89017 -> 4     ← frozen revision 9
```

Row-level measurement:

```
$ git cat-file -p df03980d | sed -n '33,34p'
| Baseline rendered entitlement policy sha256 (`.stage-b-build/StageBSandboxRunner.entitlements`) | `c6e5d058…a0e4` |
| Signed-bundle entitlement extraction sha256 (`codesign -d --entitlements :-`) | `c6e5d058…a0e4` (identical to the rendered policy) |

$ git cat-file -p 67c0cbf1 | sed -n '34,35p'      # same two rows, shifted one line
$ git cat-file -p ea4b660b | sed -n '35p'
| Baseline rendered entitlement policy sha256 | `c6e5d058…a0e4` |        ← qualifier and extraction row gone
$ git cat-file -p f6b89017 | sed -n '40p'
| Baseline rendered entitlement policy sha256 | `c6e5d058…a0e4` |        ← still unqualified at revision 9
```

```
$ for c in b83479d 511fa90 d1945ba 8ec3d41; do git show $c:<plan> | grep -c c6e5d058; done
b83479d → 0      (revision 1 commit)
511fa90 → 7      (revision 2: rows at :33 and :34)
d1945ba → 8      (revision 3: rows at :34 and :35)
8ec3d41 → 4      (revision 4: single unqualified row at :35)
```

Revisions 5–9 each show exactly one unqualified `Baseline rendered entitlement policy sha256` row (`9d7a3aaa:36`, `b3d1cfa5:37`, `f2e021ae:38`, `3e48ae76:39`, `f6b89017:40`). **The qualifier was dropped at revision 4, not revision 9; revision 1 has no baseline entitlement row at all; revisions 2–3 carry two rows at one value with an "(identical to the rendered policy)" annotation.**

Design `:178` therefore contradicts design `:874` (§13 E-5), which already says "revisions 2–3" and explicitly notes that an earlier "revisions 1–3" draft "was itself wrong" (cross-checked by recovery ledger `:204`: "rev `1dab3402` has 0 occurrences of `c6e5d058`; revs 2–3 carry the qualifier").

The stronger primary basis is measured and present:

```
$ sed -n '54,59p' docs/gate0/macos-stage-b-c2-v2-receipt.md
The entitlement inventory was extracted as a **parseable plist** with:
  /usr/bin/codesign -d --entitlements :- \
    .stage-b-build/StageBSandboxRunner.app \
    > .stage-b-build/StageBSandboxRunner.entitlements 2>/dev/null
$ sed -n '75p' docs/gate0/macos-stage-b-c2-v2-receipt.md
| `--entitlement-inventory` | `.stage-b-build/StageBSandboxRunner.entitlements` |
$ grep -nEo '[0-9a-f]{64}' docs/gate0/macos-stage-b-c2-v2-receipt.md
114,115,116 (other digests) ; 117:c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  ; 149,370 (run_config_digest)
```

Note also that design `:153–157` **already states this chain correctly**. The defect at `:178–182` is a redundant paragraph that contradicts both `:153–157` and `:874`.

### E-5. NB-2 — `host-discovery.json` carries neither the bundle id nor `hosts_digest`

```
$ sed -n '125p' scripts/stage-b-discover-host.py    # the only writer of that file
data={"schema_version":"stage-b-host-discovery.v1","signing":identity(),"tools":{…},"roots":{…},
      "tool_dependency_roots":…,"python_dependency_roots":…,"status":"OBSERVED"}
$ grep -n 'bundle_identifier\|bundle_id' scripts/stage-b-discover-host.py scripts/stage-b-render-entitlements.py
(no match; exit 1)
$ grep -n -- '--identifier' scripts/stage-b-build-app.sh
19:/usr/bin/codesign --force --sign "$IDENTITY" --entitlements "$ENTITLEMENTS" \
   --identifier org.centaurioun.video-intelligence-pipeline.gate0.stageb "$APP"
$ grep -o '"host_state_binding":{[^}]*}' docs/gate0/target-safety/…target-safety-validation.json
"host_state_binding":{"hosts_digest":"c7dd0e2ed261ce76d76f852596c5b54026b9a894fa481381ffd399b556c0e2da",
 "literal_present_in_hosts":false,"read_at":"2026-09-13T22:27:45+00:00","resolver_state":"ABSENT"}
```

`host-discovery.json` keys are exactly `schema_version`, `signing`, `tools`, `roots`, `tool_dependency_roots`, `python_dependency_roots`, `status`. The bundle id is a build-script constant (`:19`); `hosts_digest` lives in the target-safety artifact's `host_state_binding`. §13 E-2 `:871` is correct; §2.3 `:106–108` is wrong. Note `:107`'s *other* two claims (the signing identity and tool digests) **are** in the file (`signing`, `tools`), so the error is confined to the two named fields.

### E-6. NB-9 — the maturity citation line is stale

```
$ sed -n '13p' docs/gates/gate0/COORDINATOR_STATE.md
> `docs/audits/2026-09-19-…-recovery-design.md`;       ← part of the reconciliation notice
$ sed -n '22p' docs/gates/gate0/COORDINATOR_STATE.md
- Maturity: `M3_SYNTHETIC_READY`                        ← the actual maturity line
```

Design `:55` cites `COORDINATOR_STATE.md` `:13` for maturity. The value it attributes is correct; the line reference is wrong.

### E-7. NB-10 — "stale in 9 clauses" is corrected only in E-11

```
$ grep -n '9 stale clauses\|9 clauses\|stale in 9' <design>
245:| 13 | `COORDINATOR_STATE.md` stale in 9 clauses | A §6 | **ACCEPTED** — reconciled in this turn |
880:| E-11 | "9 stale clauses reconciled" | Overstated. Only the clauses carrying a currently-false current-state assertion were annotated (5 bullets) plus the added current-frontier bullet …
904:| "9 stale clauses reconciled" overstated; S8/S9 not annotated | C1 | **FIXED** — §13 E-11/E-12 …
```

The count is disputed in three places; only E-11 `:880` supplies the measured replacement ("5 bullets" + the added frontier bullet). Finding row `:245` and the §14 row at `:904` were never updated. The reported NB-10 statement ("only E-11 `:880` corrects it") is **confirmed with the refinement** that `:904` also repeats the phrase without a count.

### E-8. NB-11 — both citations are imprecise

```
$ sed -n '11p' docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md
**Spec:** revision 6, FINAL-OWNER-APPROVED, semantic blob `2869bae5…` (post-approval metadata blob `f0d070f6…`).
$ sed -n '339,341p' docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md
**Owner authorization:** pre-live implementation scope of the revision-9 Gate-0
Stage-B C² v3 implementation plan, Tasks 1–20. Live v3 signed Stage-B probe is
**NOT** authorized.
```

Design `:53` cites `plan :11` **and** `v3 ledger :339–341` for "owner-authorized for pre-live Tasks 1–20". Plan `:11` is the Spec line and carries no plan or implementation authorization (grep of the plan for `authoriz` finds no owner-authorization statement; the plan's own revision-history row for revision 9 still reads "awaiting owner approval", plan `:26`). The load-bearing basis is v3 ledger `:339–341`, which records an **implementation-scope authorization**, not a plan approval.

Spec §28 measured:

```
$ sed -n '1143,1155p' <spec>
## 28. Swift / re-sign architecture wording
… the future implementation must preserve, byte-identically where applicable:
- the same signing-identity policy; - the same bundle-identifier policy;
- the same designated-requirement form;
- a **byte-identical rendered entitlement policy**, produced by the unchanged renderer, which takes no mode input;
- no outgoing or incoming network entitlement widening.
$ sed -n '237,243p' docs/agent-runs/run-20260915-…/ledger.md
## OWNER RULING — Step D requires literal BYTE INVARIANCE; one bounded reproduction attempt
The owner ruled that Step D is **literal byte invariance** … The baseline `c6e5d058…`
must not be replaced with the environment-current digest, and the drift is a **build-input reproducibility problem** …
```

So §28 *does* say "byte-identical", but of the **rendered** entitlement policy — precisely the artifact whose identity is OD-1's question. What makes the obligation *literal* and non-substitutable is the **owner ruling** (v3 ledger `:237–245`), which design `:88` cites only as `:237–241`. NB-11 is **partly confirmed**: the §28 citation is not baseless, but it is not the basis for *literal* byte invariance, and the range `:237–241` truncates a section that runs to `:245`.

### E-9. NB-12 — E-10's promised phrase appears nowhere else; §15 over-claims `COMPLETED`

```
$ grep -n "ledger table's per-task states as recorded" <design>
879:  … corrected to "Tasks 1–19 implemented, with the ledger table's per-task states as recorded" …
(one occurrence — inside E-10's own "Correction" cell)
$ sed -n '919p' <design>
| `COMPLETED` | Tasks 1–19 of the v3 plan (implemented and durably evidenced per the v3 ledger), and the six discovery + three certification lanes of this run |
$ sed -n '29p' docs/gates/gate0/COORDINATOR_STATE.md
… Tasks 1–19 are `DONE`; Task-20 Steps A, D, F–J were executed. …
$ sed -n '616p;619p;621p' docs/agent-runs/run-20260915-…/ledger.md
| 15 v3 verdict + terminal sweep | **PARTIAL (fail-closed)** | … |
| 18 falsifier sensitivity suite (25/39) | PLANNED | … |
| 20 pre-live freeze/build/evidence/certify | PLANNED | … |
```

Confirmed. Two additional measured facts sharpen it: (a) §15 `:919`'s `COMPLETED` row asserts "Tasks 1–19 … implemented", which is false for **Task 18 (`PLANNED`)** — so the design's own §15 carries the same over-claim E-10 criticises, and E-10's fix was never propagated into §15; (b) §15 `:920` already records generation B as `NOT_EXECUTED`, so the *design* is self-consistent there — the false claim is specifically the "Tasks 1–19 implemented" characterisation.

### E-10. NB-13 — duplicate heading confirmed

```
$ grep -n '^#\{1,4\} .*What explicitly does NOT happen' <design>
516:### 5.7c What explicitly does NOT happen
532:### 5.8 What explicitly does NOT happen
```

§5.7c's body (`:518–530`) is a two-bullet "Tier-0 honesty (corrected)" list, not a "does NOT happen" list; §5.8's body (`:534–542`) is an actual five-bullet "does NOT happen" list.

### E-11. NB-14 — D-4 is assigned to no tier and no OD

```
$ grep -n 'D-4' <design>
215:- **D-4 — the plan's byte-identity cross-reference is dangling.** …
243:| 11 | Plan:71 `(Task 3 step 7)` cross-reference is dangling (D-4) | B §Q5; E §8.2 | **ACCEPTED** — new defect |
483:  expectations under OD-1/OD-4.       ← substring match, unrelated
777:### OD-4 — Which byte object does spec §41's entitlement-inventory digest bind? (clarifying)
$ sed -n '215,218p' <design>
- **D-4 — the plan's byte-identity cross-reference is dangling.** Global Constraint 2 (plan `:71`)
  cites "(Task 3 step 7)" for the byte-identity requirement, but Task 3 Step 7 (plan `:648`) is the
  **commit** step; revision 9 has no `entitle` hit in the Task-3 body. This defect is absent from
  the v3 ledger's recorded B2-1…B2-26 list (found independently by lanes B and E).
$ sed -n '71p;648p' <plan>
2. **No entitlement or signing-policy widening**; rendered entitlement policy **byte-identical** (Task 3 step 7).
- [ ] **Step 7: Commit** — `git commit -m "feat(stage-b): add Mode-A execution_mode, …"`
```

Confirmed. D-4 appears only at `:215–218` (the defect register) and `:243` (the findings table). §7 tiers (`:595–599`) do not mention it; §10 ODs (`:668–799`) do not mention it; §9 residual risks (`:648–665`) do not mention it.

### E-12. NB-15 — the project handoff is stale and out of write scope

```
$ sed -n '5p' docs/project/01_CURRENT_STATE_AND_HANDOFF.md
**Last reconciled:** 2026-09-13
$ grep -c -i 'stage-b\|C²\|recovery' docs/project/01_CURRENT_STATE_AND_HANDOFF.md
0
$ wc -l docs/project/01_CURRENT_STATE_AND_HANDOFF.md
     271
```

Zero Stage-B / C² / recovery content. `STATE_MAINTENANCE_PROTOCOL.md` §2 assigns this file to an **independent reconciliation agent**, and this turn's authorized write set does not include it.

### E-13. Anchor ownership and non-circularity facts (for analysis 1)

```
$ grep -n '^#\{1,4\} ' docs/project/STATE_MAINTENANCE_PROTOCOL.md
7:## 1. Source-of-truth model   23:## 2. Ownership   53:## 3. Update triggers
74:## 4. Required fields …   94:## 5. Certified state vs bookkeeping state
$ sed -n '27,36p' docs/project/STATE_MAINTENANCE_PROTOCOL.md
Owns task-local execution evidence only …: implementation code/tests; task/run ledger; lane memos;
receipts; candidate SHAs; task-specific verification evidence.
An execution controller SHOULD NOT normally update the global `01_CURRENT_STATE_AND_HANDOFF.md` as
part of its own success claim. This avoids self-attestation and closeout-SHA recursion.
$ sed -n '90p' docs/project/STATE_MAINTENANCE_PROTOCOL.md
Do not replace exact SHAs with vague phrases such as "latest commit".
$ sed -n '26p' docs/agent-runs/run-20260920-…-final-certification/closeout.md
… it is deliberately not asserted here, because a commit cannot record its own hash and asserting
an unrecorded anchor is exactly the defect this certification raised as MB-1.
```

Two constraints follow: (1) the run ledger is the protocol-sanctioned home for task-local anchors; (2) exact SHAs/digests are required and vague phrases are forbidden — so the current `COORDINATOR_STATE.md:58` wording ("the authoritative current controller head is whatever `git rev-parse` reports at read time") is protocol-compliant *for a moving head* but the *design digest* claim must be an exact, correct value in a task-local ledger, never on the global state surface.

```
$ ls docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/
(does not exist at base_sha — this turn creates it; no pre-existing anchor could exist)
```

### E-14. `COORDINATOR_STATE.md` state-surface measurements (analysis 4)

```
$ wc -l docs/gates/gate0/COORDINATOR_STATE.md
      62
$ grep -nEo '[0-9a-f]{64}' docs/gates/gate0/COORDINATOR_STATE.md
(no match; exit 1)          # the file carries no digest at all — yet :58 asserts one is recorded
$ sed -n '58p' docs/gates/gate0/COORDINATOR_STATE.md
- **CURRENT controller head (2026-09-19):** local `controller/gate0/portfolio-v1` advanced beyond
  `425d4b10` during the reproducibility-recovery turn; the design snapshot anchor is `958fc4f6`; the
  sha256 of the remediated design revision is recorded in
  `docs/agent-runs/run-20260919-…-reproducibility-recovery/ledger.md`, which also records every
  lane/certifier base and head SHA. … `origin/main` is **unchanged** at `e551bec3…`.
$ grep -n 'NOT_CERTIFIED\|final certification\|20260920' docs/gates/gate0/COORDINATOR_STATE.md
(no match; exit 1)
```

`COORDINATOR_STATE.md` therefore (a) asserts an anchor that does not exist, (b) names the wrong "design snapshot anchor", (c) claims the named ledger "records every lane/certifier base and head SHA" — measured false for the final remediation head `7be6105d` — and (d) contains **no** record of the 2026-09-20 `NOT_CERTIFIED` final certification, even though that run's artifacts are tracked at `HEAD`.

## PER-BLOCKER VERDICTS, REQUIRED CORRECTIONS, DRAFT REPLACEMENT TEXT

All three reported blockers are **CONFIRMED**, with the additions marked **NEW**.

### MB-1 — `CONFIRMED` (with one NEW sub-defect)

Verified: design `:49` → §14 contains no SHA; recovery ledger has exactly one 64-hex (`c6e5d058…`); the design sha256/blob appear nowhere at `7be6105d`; the final remediation head `7be6105d` appears nowhere in the `run-20260919` directory; recovery ledger `:203` declares `R1-BLOCKER-1` `FIXED`.
**NEW:** the value both surfaces call "the design snapshot anchor" (`958fc4f6`) is the 580-line generation-1 revision (`blob 2755df75…`), not the 932-line artifact under review (`blob de0e1eba…`).

**Required corrections (three separate edits, two of them by other lanes):**

1. **Design `:49`** must stop pointing at §14 and stop calling `958fc4f6` this document's anchor (replacement text in analysis 1/2 below).
2. **`COORDINATOR_STATE.md:58`** (state-reconciliation lane only — this lane must not edit it) must be rewritten to (i) drop the false "sha256 … is recorded in the run-20260919 ledger" clause, (ii) drop the false "the design snapshot anchor is `958fc4f6`" clause, (iii) point at the remediation run ledger that actually carries the anchor, and (iv) record the 2026-09-20 final certification outcome. Draft:

```text
- **CURRENT controller head (2026-09-20):** the local `controller/gate0/portfolio-v1` head is whatever
  `git rev-parse controller/gate0/portfolio-v1` reports at read time; this bullet deliberately does not
  freeze a moving SHA. This file carries **no** design digest. The authoritative integrity anchor for
  the remediated reproducibility-recovery design (git blob + sha256 + line count) is recorded in
  `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md`.
  **Correction (2026-09-20):** the prior text of this bullet claimed the design's sha256 was recorded in
  `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md`; that was
  false — that ledger contains exactly one 64-hex value (`c6e5d058…`, the baseline entitlement digest)
  and never names the final remediation head `7be6105d…`. The prior text also named `958fc4f6` as the
  design snapshot anchor; `958fc4f6` is the generation-1 *certification freeze*, whose design revision is
  580 lines (`blob 2755df75…`), not the 932-line revision under review (`blob de0e1eba…`).
  **Certification status:** the 2026-09-20 independent final certification of `7be6105d…` returned
  `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED` (closeout
  `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md`, `:14`);
  the design's final revision is **NOT independently certified**. `origin/main` is **unchanged** at
  `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`; canonical main was not written or merged.
```

3. **Recovery ledger `:203`'s `FIXED` disposition.** `run-20260919/ledger.md` is **not** in this turn's authorized write set (the authorized set is the design, `COORDINATOR_STATE.md` via the reconciliation lane, and NEW remediation-run artifacts). The old `FIXED` claim must therefore be **superseded by disclosure in the NEW remediation ledger**, not overwritten. Draft supersession row:

```text
| **R1-BLOCKER-1 (superseded)** | prior run `run-20260919-…/ledger.md:203` declares this `FIXED` | **RE-MEASURED 2026-09-20 — NOT FIXED at the time it was written.** `grep -rn '7be6105d' docs/agent-runs/run-20260919-…-reproducibility-recovery/` → no match; `grep -nEo '[0-9a-f]{64}' …/ledger.md` → exactly one value, `c6e5d058…`. The generation-2 post-remediation head was recorded nowhere. | **SUPERSEDED — the anchor is now carried by this ledger (see the integrity-anchor section), and `COORDINATOR_STATE.md:58` is corrected through the independent state-reconciliation lane.** |
```

**Acceptance check for the remediation lane (mechanical):**

```sh
D=docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
git rev-parse HEAD:$D                     # must equal the ledger's recorded blob
shasum -a 256 $D | cut -d' ' -f1          # must equal the ledger's recorded sha256
git grep -n "$(shasum -a 256 $D | cut -d' ' -f1)" -- .   # must match, not be empty
```

### MB-2 — `CONFIRMED`

Verified: held content is the generation-2 remediation (`git diff --stat 44c33c4b 7be6105d` design `+154/−48`; "(after certification generation 2)" at `:303`, `:753`); generation 2 returned `NOT_CERTIFIED` ×3 (recovery ledger `:183–185`); the design header/§12/§14/§15 misrepresent that chronology; the only accurate disclosure is recovery ledger `:214–227`, unreachable from the design (no `ledger.md` reference at all).
Refinement: the design's §14 records only the **generation-1** remediation; the generation-2 remediation record lives only in the recovery ledger `:195–209`. So §14's title understates the file's content as well as mis-stating its provenance.

**Required corrections:** the exact replacement text is given in **Additional analysis 2**, at header `:7–14`, `:16–23`, §12 `:848–860`, §14 `:885`, §15 `:910–932`, and §1 `:49`. The one forbidden sentence (`:931–932`, "survived … two certification generations whose blockers were resolved") must be deleted outright.

### MB-3 — `CONFIRMED` (all three sub-claims)

| Reported sub-claim | Independent measurement | Verdict |
|---|---|---|
| revision 1 has no baseline entitlement row | `git cat-file -p 1dab3402… \| grep -c c6e5d058` → `0`; `git show b83479d:<plan> \| grep -c c6e5d058` → `0` | CONFIRMED |
| revisions 2–3 carry two rows at one value, with an "(identical to the rendered policy)" conflation annotation | `df03980d:33–34`, `67c0cbf1:34–35`; `511fa90:33–34`, `d1945ba:34–35` | CONFIRMED |
| the qualifier was dropped at revision 4, not revision 9 | `ea4b660b:35` unqualified; `9d7a3aaa:36`, `b3d1cfa5:37`, `f2e021ae:38`, `3e48ae76:39`, `f6b89017:40` all unqualified | CONFIRMED |
| design `:178` contradicts §13 E-5 `:874` | E-5 says "revisions 2–3" and calls "revisions 1–3" "itself wrong" | CONFIRMED |
| the design omits the extraction row that better corroborates OD-1(a) | `:178–182` describes only a "qualifier", never the second row or the conflation | CONFIRMED |
| the stronger primary basis is the v2-receipt chain | receipt `:54–59` (command), `:75` (path row), `:117` (digest) — all measured | CONFIRMED |

**Required correction:** replace design `:176–187` with the paragraph in **Additional analysis 3**. The OD-1(a) **conclusion** is unaffected; only the stated corroboration is wrong.

### Grouping check (as required)

- **MB-1 / MB-2 / MB-3 grouping = provenance / state-document integrity: NOT CONTRADICTED.** MB-1 is a false anchor claim on the global state surface plus a mis-declared `FIXED`; MB-2 is a false self-provenance claim inside the artifact; MB-3 is a false provenance citation inside the artifact. All three are assertion-vs-evidence integrity defects over documentary provenance.
- **MB-4 / MB-5 = evidence lifecycle / order / immutability: NOT_OBSERVED** (read in the closeout `:118–153`, not re-measured here; out of this lane's scope). Nothing in the measurements above contradicts the grouping.
- **MB-6 / MB-7 = owner-decision / baseline semantic consistency: NOT_OBSERVED** (read in the closeout `:155–189`, not re-measured). Nothing contradicts the grouping.
- One observation the owner may want: **MB-3's materiality is narrower than MB-1/MB-2's.** MB-3 is a citation defect in a corroborating paragraph whose conclusion survives on the v2-receipt chain, whereas MB-1 and MB-2 place false statements on the global state surface and in the formal §15 Standing section respectively. Grouping them as one "provenance" tier is defensible but flattens a real severity gradient. **This is a severity observation, not a grouping contradiction.**

## NB TRIAGE TABLE

Dispositions: `FIX_NOW` = the correction is in this turn's write scope and should be applied now; `DISCLOSE_ONLY` = do not change semantics, only disclose; `PARK_WITH_REASON` = out of scope, record and defer.

| NB | Underlying fact, independently verified | Verdict | Disposition | One-line justification |
|---|---|---|---|---|
| **NB-2** | `host-discovery.json` keys are `schema_version/signing/tools/roots/tool_dependency_roots/python_dependency_roots/status`; no bundle id (`grep` → ∅), no `hosts_digest` (it lives in the target-safety artifact's `host_state_binding`); build script `:19` carries the bundle id as a constant | CONFIRMED | **FIX_NOW** | Design `:106–108` directly contradicts §13 E-2 `:871` in the same file; deleting two named fields is a one-line, non-semantic edit. |
| **NB-9** | `COORDINATOR_STATE.md:13` is the reconciliation-notice pointer; `:22` is `- Maturity: M3_SYNTHETIC_READY` | CONFIRMED | **FIX_NOW** | One-token citation fix; the *value* cited is correct, so this is pure precision. |
| **NB-10** | `:245` "stale in 9 clauses"; E-11 `:880` supplies the measured count ("5 bullets" + 1 added); `:904` repeats the phrase with no count | CONFIRMED | **FIX_NOW** | The design's own §3 finding row must not assert a count its own §13 correction refutes; replace "9" with "5 annotated + 1 added (see E-11)". |
| **NB-11** | plan `:11` is `**Spec:** revision 6 …`; the owner-authorization basis is v3 ledger `:339–341` (an implementation-scope authorization, not a plan approval); spec §28 `:1153` does say "byte-identical **rendered** entitlement policy" but literal non-substitutability comes from the owner ruling at v3 ledger `:237–245` (design cites `:237–241`) | PARTLY_CONFIRMED | **FIX_NOW** | Both citations are imprecise rather than baseless — the fix is `plan :11` → `v3 ledger :339–341` only, and `:88`'s `spec §28` → `spec §28 :1147–1154 for the rendered-policy byte-identity obligation; owner ruling v3 ledger :237–245 for its literal, non-substitutable scope`. |
| **NB-12** | E-10 `:879`'s phrase occurs only in E-10; §15 `:919` still says "Tasks 1–19 … implemented"; `COORDINATOR_STATE.md:29` says "Tasks 1–19 are `DONE`"; v3 ledger `:616` Task 15 `PARTIAL (fail-closed)`, `:619` Task 18 `PLANNED`, `:621` Task 20 `PLANNED` | CONFIRMED | **FIX_NOW** | Propagate E-10's phrase into §15 `:919` (draft below); the `COORDINATOR_STATE.md:29` half must be fixed by the independent state-reconciliation lane only — **do not edit it from this remediation**. |
| **NB-13** | `:516` and `:532` share the exact heading; `:518–530` is a Tier-0 honesty correction list, `:534–542` is a genuine does-NOT-happen list | CONFIRMED | **FIX_NOW** | Retitle `:516` to `### 5.7c Tier-0 honesty corrections` — the body already matches that title, so no content moves. |
| **NB-14** | D-4 exists only at `:215–218` and the findings row `:243`; absent from §7 tiers, §10 ODs, §9 residual risks | CONFIRMED | **FIX_NOW** | Add one `§9` residual-risk row naming D-4 as not remediated by any tier and repairable only by an owner-authorized plan revision (the frozen plan `:71`/`:648` must not be edited); this converts an implicit gap into an explicit, owner-visible residual without touching architecture. |
| **NB-15** | `01_CURRENT_STATE_AND_HANDOFF.md` last reconciled `2026-09-13`, 0 Stage-B/C²/recovery mentions; `STATE_MAINTENANCE_PROTOCOL.md` §2 assigns it to an independent reconciliation agent; not in this turn's write set | CONFIRMED | **PARK_WITH_REASON** | Genuinely stale and outside this turn's authorized paths; fixing it from this remediation would breach the independent-reconciliation ownership rule. Record it as the trigger for the next reconciliation pass. |

**Draft `§15 :919` replacement (NB-12):**

```text
| `COMPLETED` | Tasks 1–19 of the v3 plan **as the v3 ledger's per-task table records them**
(`docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md:598–622`): implemented and
durably evidenced, except that the table records Task 15 as `PARTIAL (fail-closed)` and Task 18 as
`PLANNED`. "Tasks 1–19 implemented" is **not** an accurate shorthand. Also the six discovery + three
generation-1 + three generation-2 certification lanes of the `run-20260919` wave |
```

**Draft `§9` addition (NB-14):**

```text
- **D-4 — frozen-plan byte-identity cross-reference is dangling and is not remediated by any tier.**
  Plan `:71` cites "(Task 3 step 7)" for the byte-identity requirement; plan `:648` Step 7 is the
  *commit* step. No tier in §7 removes this defect and no OD in §10 owns it, because the frozen
  revision-9 plan must not be edited (`COORDINATOR_STATE.md:43`). **Disposition: `PARKED` —
  repairable only by a future owner-authorized plan revision; recorded here so it is not read as
  closed.** The design's own byte-identity obligation does not depend on this cross-reference:
  §5.4 steps 3/4/5 and §5.7b carry it normatively.
```

## ADDITIONAL ANALYSIS 1 — the minimum correct integrity anchor for MB-1

**Requirement.** The anchor must be (a) exact (protocol §4: "do not replace exact SHAs with vague phrases"), (b) truthful at the commit that carries it, (c) non-circular, (d) owned by exactly one artifact, and (e) robust to later edits of the design.

**Mechanisms considered.**

| Mechanism | Truthful at its own commit? | Non-circular? | Robust? | Verdict |
|---|---|---|---|---|
| A. Design states its own sha256 | No — impossible | Circular | — | Rejected |
| B. Design states the containing **commit** SHA | No | Circular (commit hash covers the file) | — | Rejected |
| C. Design states the **prior** revision's blob/sha256 | Yes | Yes | Prior anchor stays valid forever | Keep as a secondary row |
| D. A **later** commit's ledger records the design blob + sha256 | Yes — the ledger is a different file, so its content can depend on the design's hash | Yes | Valid unless the design is edited | **Recommended** |
| E. Externally recordable value (e.g. a signed/remote anchor) | Not available offline; no signing widening is authorized | Yes | High operational cost | Rejected for this turn |

**Hashing structure of D (why it is acyclic).** `blob(design) = H(bytes(design))`; `blob(ledger) = H(bytes(ledger))`, where `bytes(ledger)` *contains* the literal `blob(design)` and `sha256(design)`; `commit = H(trees)`, where the trees contain both blobs. Each edge runs from the design to the ledger, never back. The ledger may therefore contain `blob(design)` and `sha256(design)` — but it must **not** attempt to contain `sha256(ledger)` or the containing commit's SHA, which would close the cycle and be unwritable. This is exactly the constraint the final-certification closeout already applies to itself (`closeout.md:26`).

**Recommended mechanism (one, with a single authoritative owner).**

- **Authoritative owner:** `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md` — a task-local run ledger, which `STATE_MAINTENANCE_PROTOCOL.md` §2 assigns to the execution controller. No other file is authoritative.
- **Values recorded (commit-independent, so they survive `--amend`/rebase):** design repo-relative path; `git rev-parse <commit>:<path>` (blob); `shasum -a 256 <path>`; `wc -l`; the measurement date (UTC). **Do not record the containing commit's own SHA.**
- **Optional non-authoritative locator:** the *parent* commit SHA of the anchor commit (a value that does not depend on the anchor commit's own content), explicitly labelled "locator, not identity".
- **`COORDINATOR_STATE.md` must carry no digest at all** (confirmed currently true: `grep -nEo '[0-9a-f]{64}' docs/gates/gate0/COORDINATOR_STATE.md` → ∅). It should point at the ledger, as drafted in MB-1 correction 2. A digest on a global surface goes stale on the next design edit and re-creates MB-1.
- **The closeout may restate the anchor but is not the authority.**

**Commit ordering (single commit, no circularity, no future-tense claim):**

1. Freeze the design bytes at the revision to be anchored; make no further edits.
2. `git add <design>`.
3. Compute the three anchor values: `git rev-parse :<design>` (staged blob); `shasum -a 256 <design> | cut -d' ' -f1`; `wc -l <design> | awk '{print $1}'`.
4. Write the ledger's anchor row using those three values (step 4 happens *after* step 2, which is what makes the row true at the commit).
5. `git add <ledger>`; create **one** commit containing both files.
6. Do not `--amend` the ledger's anchor row afterwards; if the design is edited again, append a new anchor row (append-only) rather than rewriting the old one.

**Correct design §1 wording.** The design must (i) record the *predecessor* revision's anchor truthfully, (ii) state the certification freezes truthfully, and (iii) **explicitly defer** its own anchor rather than assert one. Replace the row at `:49` and the surrounding provenance rows:

```text
| Controller head at the discovery-wave freeze | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` | `git rev-parse` at wave start |
| Controller head now (post-integration) | intentionally **not** frozen by this document; read `git rev-parse controller/gate0/portfolio-v1` at read time | `git rev-parse` |
| Certification-generation-1 freeze (design revision certified there) | `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6`; design blob `2755df75f0d87d3dc8d2984d69850055ba1b7c97`, 580 lines | `git rev-parse 958fc4f6:<this path>` |
| Certification-generation-2 freeze | `44c33c4b52e851e2afdbc720aaeccb1170096193`; design blob `eb5b08dac0beae94581b28383d0e6fcaa346cc26`, 854 lines | `git rev-parse 44c33c4b:<this path>` |
| Final-certification freeze (2026-09-20) | `7be6105dd7d89627006805ae371f3178f49a95ec`; design blob `de0e1ebabad696593421105972db8c959ec7c1d5`, sha256 `6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0`, 932 lines | `git rev-parse 7be6105d:<this path>`; `shasum -a 256` |
| **Integrity anchor for THIS revision** | **deferred by construction.** A file cannot contain its own hash. The authoritative anchor — `git rev-parse <commit>:<this path>`, `shasum -a 256 <this path>`, and the line count — is recorded in `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md`, committed with this revision. If this file is edited after that ledger entry, the recorded anchor is **invalid** and must be re-recorded by appending a new row. This document therefore asserts **no** digest for itself. | remediation run ledger `:…` |
```

Two rules to state in the ledger text (they are what MB-1 lacked): **(1)** the anchor names the design path and is invalidated by any edit to that path; **(2)** no surface other than the ledger may claim an anchor value exists.

## ADDITIONAL ANALYSIS 2 — correct chronological certification-provenance wording for MB-2

**The five stages, with measured values:**

| # | Stage | Frozen SHA | Design blob / lines | Outcome (measured) |
|---|---|---|---|---|
| i | Certification generation 1 | `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6` | `2755df75…` / 580 | `CERTIFIED_WITH_COMMENTS` / `NOT_CERTIFIED` / `NOT_CERTIFIED` (design `:853–854`) |
| ii | Certification generation 2 | `44c33c4b52e851e2afdbc720aaeccb1170096193` | `eb5b08da…` / 854 | `NOT_CERTIFIED` ×3 — R1/R2/R3 (recovery ledger `:181–185`) |
| iii | Remediation generation 2 (the artifact held) | `7be6105dd7d89627006805ae371f3178f49a95ec` | `de0e1eba…` / 932 | applied; design diff `+154/−48`; recorded in recovery ledger `:195–209`, **not** in the design |
| iv | Final certification (2026-09-20) | `7be6105d…` | `de0e1eba…` / 932 | `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED` — FC1/FC2/FC3 `NOT_CERTIFIED`, FC4 `STATE_RECONCILIATION_NOT_ATTESTED`, parent check `FAIL` (closeout `:14`, `:37–40`, `:246`, `:299`) |
| v | This remediation (2026-09-20) | head of the remediation lane branch | — | **not yet certified**; no wave has run |

**Header `:7–14` — replace `:7–11` with:**

```text
**Design revision identity:** this document is the revision produced by **remediation generation 2**,
applied after the generation-2 certification wave (`44c33c4b…`) returned `NOT_CERTIFIED` for all
three lanes. It carries the generation-1 remediation record (§14) and the generation-2 remediation
whose blocker union and resolutions are recorded in
`docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md` `:195–209`.
The five-stage chronology — generation-1 certification (`958fc4f6…`, design blob `2755df75…`,
580 lines), generation-1 remediation (`44c33c4b…`, design blob `eb5b08da…`, 854 lines),
generation-2 certification of `44c33c4b…` (`NOT_CERTIFIED` ×3), generation-2 remediation
(`7be6105d…`, design blob `de0e1eba…`, 932 lines), the 2026-09-20 final certification of
`7be6105d…` (`NOT_CERTIFIED`; closeout
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md` `:14`),
and this remediation (**not yet certified**) — is stated in full at §12. **The controller head at
the time of writing is not any of these SHAs; see §1.** Lane evidence is durably integrated under
`docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/`.
```

**Header `:16–23` — replace the whole blockquote with:**

```text
> **Revision notes (two remediation generations, in chronological order).**
> *Generation 1.* Three independent certifiers reviewed the prior snapshot from `958fc4f6…` and
> returned `CERTIFIED_WITH_COMMENTS` / `NOT_CERTIFIED` / `NOT_CERTIFIED`. Their union of justified
> blockers is resolved in §14. Two were **integration** defects (cited lane evidence was not in the
> frozen tree), two were **authorization/wiring** defects (strengthenings declared but ungranted; a
> guard with no mechanism), and one was a **genuine design gap** (the signed entitlement bytes were
> not bound to the frozen render).
> *Generation 2.* The generation-2 wave re-certified `44c33c4b…` and returned **`NOT_CERTIFIED` for
> all three lanes** (`R1`, `R2`, `R3`; recovery ledger `:181–185`). Its blockers are remediated in
> this document — the §5.7 scratch-copy prohibition with `FROZEN_EVIDENCE_MUTATED_BY_BUILD`,
> §5.7b's B1 pass condition with A16, A17, and the §13 E-5/E-6 corrections — and most of these edits
> were made **after** that wave. That remediation is recorded in the recovery ledger `:195–209`,
> **not** in this document.
> *Certification standing.* Because the protocol's §10.4 budget of two remediation generations was
> exhausted, **no third certification wave ran over the remediated revision**; the 2026-09-20 final
> certification of the predecessor revision `7be6105d…` then returned
> `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`. **This revision is not certified.** See
> `docs/agent-runs/run-20260919-…/ledger.md` `:214–227`
> ("Certification status of the final revision (disclosed, not glossed)").
> **No security predicate was relaxed in either generation, and this document does not claim to have
> "survived" a generation that returned `NOT_CERTIFIED`.**
```

**§12 `:848–860` — replace `:850–860` with:**

```text
Per `SUBAGENT_LANE_PROTOCOL.md` §10.3, three independent `high` certification lanes review the
frozen post-synthesis state from one SHA. They review the integrated design, not each other's work.

**Generation 1** (frozen SHA `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6`; design blob `2755df75…`,
580 lines) returned `CERTIFIED_WITH_COMMENTS` / `NOT_CERTIFIED` / `NOT_CERTIFIED`. Its blockers were
resolved by remediation generation 1, recorded in §14. Memos are durably integrated under
`docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/`.

**Generation 2** (frozen SHA `44c33c4b52e851e2afdbc720aaeccb1170096193`; design blob `eb5b08da…`,
854 lines) returned **`NOT_CERTIFIED` for all three lanes** — `R1-authority-conformance`,
`R2-reproducibility-evidence`, `R3-security-nonweakening` (recovery ledger `:181–185`). Its blockers
were resolved by remediation generation 2, recorded in the recovery ledger `:195–209` and **not** in
this document. Because §10.4's two-remediation-generation budget was then exhausted, no third wave
was run: the revision at `7be6105d…` is **NOT independently certified** (recovery ledger `:214–227`).

**Final certification (2026-09-20; one additional owner-authorized, certification-only generation).**
It reviewed `7be6105dd7d89627006805ae371f3178f49a95ec` and returned
`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`: `NOT_CERTIFIED` for FC1/FC2/FC3,
`STATE_RECONCILIATION_NOT_ATTESTED` for FC4, and `FAIL` for the parent independent check (closeout
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md`
`:14`, `:37–40`, `:246`, `:299`). Its material blockers `MB-1`…`MB-7` are the input to this
remediation.

**This revision has not been certified by any wave.**
```

**§14 `:885` — replace the heading and append a generation-2 subsection:**

```text
## 14. Certification remediation record (generations 1 and 2)

### 14.1 Generation-1 remediation record (applied before `44c33c4b…`)

[existing table at `:887–906`, unchanged]

### 14.2 Generation-2 remediation record (applied in the revision at `7be6105d…`; recorded in the recovery ledger, not in this document)

The generation-2 wave (`44c33c4b…`) returned `NOT_CERTIFIED` ×3. Its blocker union and the parent's
resolutions are recorded in
`docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md` `:195–209`:
`C7a-B1`, `R2-B2`, `R2-B1(c)`, `R3-B2`, `R1-BLOCKER-1`, `R1 E-5`, `R1 E-6`, the
`parent-verification.md` 9-vs-8 count, the `COORDINATOR_STATE.md` OD-set / pre-turn-line-count /
lane-registry items, the withdrawn C² §16 / §27.4 citation, and the
OD-8 / `ENTITLEMENT_ALLOWLIST_VIOLATION` / §8 step-binding items. Those edits were applied to this
document; **no certification wave reviewed the result**.

**Correction (2026-09-20).** `R1-BLOCKER-1` is recorded `FIXED` at recovery ledger `:203`, but the
condition it names is **not** closed: the generation-2 remediation head `7be6105d…` appears nowhere
in the run's `ledger.md`, its `parent-verification.md`, this design, or any lane memo
(`grep -rn '7be6105d' docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/`
→ no match). The correct disposition is `PARTIALLY_FIXED / SUPERSEDED`; the integrity anchor for
the current revision is carried by
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md`.
`COORDINATOR_STATE.md:58` also asserted the anchor was recorded in the recovery ledger and named
`958fc4f6` as the design snapshot anchor; both clauses are false and are being corrected through the
independent state-reconciliation lane.
```

**§15 `:910–932` — replace `:930–932` with:**

```text
This document stops at design approval. It does not create an implementation plan, does not
authorize implementation, does not execute the live probe, and does not promote Gate 0. The
preferred shape in §4 is the **tested outcome** of this analysis, not a predetermined verdict.

**Certification standing (accurate, not glossed).** This analysis was reviewed by six independent
discovery lanes and one adversarial review. It has been through **two certification generations and
two remediation generations**: generation 1 (`958fc4f6…`) returned `CERTIFIED_WITH_COMMENTS` /
`NOT_CERTIFIED` / `NOT_CERTIFIED`; generation 2 (`44c33c4b…`) returned `NOT_CERTIFIED` for all three
lanes; and the 2026-09-20 final certification of the remediated revision (`7be6105d…`) returned
`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`. **No security predicate was relaxed at any
stage.** But this design did **not** "survive" certification: its current standing is *not
certified*, and an independent certification pass over this revision remains outstanding (recovery
ledger `:214–227`). This is recorded as a **residual risk, not a passed check.**
```

And the `COMPLETED` row at `:919` is replaced as drafted under NB-12.

**§1 `:49`** is replaced as drafted in analysis 1.

## ADDITIONAL ANALYSIS 3 — correct OD-1(a) corroboration paragraph for MB-3

Replace design `:176–187` (i.e. the `**Two further pieces of corroboration…**` lead and its two numbered items) with:

```text
**Corroboration for the OD-1(a) reading — corrected and re-ordered (2026-09-20):**

1. **Stronger primary basis — the v2-receipt provenance chain (not plan history).**
   `docs/gate0/macos-stage-b-c2-v2-receipt.md` records, in tracked form, that the baseline path was
   populated by the extraction command and that the recorded baseline digest is the extraction
   digest:
   - `:56–59` — the exact command
     `/usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app > .stage-b-build/StageBSandboxRunner.entitlements 2>/dev/null`;
     the path named in the plan's qualified row is the **codesign-extraction output path**;
   - `:75` — the `--entitlement-inventory` input row names that same path
     (`.stage-b-build/StageBSandboxRunner.entitlements`);
   - `:117` — `entitlement_inventory_digest = c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.
   This chain is primary, tracked, and unambiguous: the recorded baseline digest is the digest of the
   **codesign-extracted inventory artifact**. Plan `:40`'s word "rendered" is the drift.

2. **Secondary corroboration — what the plan revisions actually record (corrected).** The plan's
   baseline table changed as follows, measured from the revision blobs:
   - revision 1 (`1dab3402b87b9eeb89daea43a04effcd42b0f7e9`): **no** baseline entitlement row at all
     (0 occurrences of `c6e5d058`);
   - revisions 2 (`df03980d37a77c311c3923cbd352580fb04c7198`) and 3
     (`67c0cbf18540675ca0efcb42cdaf64970146d791`): **two** rows carrying the *same* value — the row
     "Baseline rendered entitlement policy sha256 (`.stage-b-build/StageBSandboxRunner.entitlements`)"
     and a separate row "Signed-bundle entitlement extraction sha256 (`codesign -d --entitlements :-`)"
     annotated "(identical to the rendered policy)". This is a **conflation of two distinct artifacts
     at one value**, not a clean qualification: the rendered-policy row is annotated with the path the
     **codesign extraction** wrote, while the second row asserts the extraction is identical to the
     rendered policy — true only after parsing (`c6e5d058…` vs `3a2c93d0…`, 803 vs 768 bytes raw).
     The qualifier corroborates OD-1(a) because it names the extraction's output path; the co-recorded
     "identical" annotation is itself part of why the artifact identity became ambiguous;
   - revision 4 (`ea4b660b5ff2d5adbfd5937d4c856393bfe1227f`): the file-path qualifier **and** the
     extraction row are dropped; the row reads "Baseline rendered entitlement policy sha256" with no
     qualifier. Revisions 5–9 (`9d7a3aaa…`, `b3d1cfa5…`, `f2e021ae…`, `3e48ae76…`, `f6b89017…` — the
     frozen revision 9) keep the unqualified row. **The qualifier was dropped at revision 4, not
     revision 9.**
   An earlier draft of this paragraph said "revisions 1–3" and "revision 9 dropped it". Both were
   wrong; §13 E-5 already corrected the range to "revisions 2–3", and this paragraph was not
   propagated. This secondary evidence must **not** be presented as the decisive basis.

3. **Structural impossibility proof.** No `plistlib`-produced file can ever equal `c6e5d058…`,
   because `codesign` emits a single-line XML header with an `https://` DOCTYPE while `plistlib`
   emits a multi-line, tab-indented header with `http://`. This upgrades the argument from
   "no reconstruction was found" to "no renderer output of any input can match this digest" — a
   strictly stronger and more durable finding.
```

The OD-1(a) **conclusion** in the surrounding text is unchanged and remains supported by item 1, by
design `:153–157`, and by design §2.4's artifact table; only the stated corroboration changes. **OD-1 itself remains an owner decision and is not decided here.**

## ADDITIONAL ANALYSIS 4 — stale / internally contradictory `COORDINATOR_STATE.md` assertions

This lane **must not** edit `COORDINATOR_STATE.md`; everything below is a hand-off to the separately authorized independent state-reconciliation lane. File is 62 lines at `base_sha`; it carries no 64-hex value.

| # | Line(s) | Assertion | Measured current fact | Disposition |
|---|---|---|---|---|
| S-1 | `:58` | "the sha256 of the remediated design revision is recorded in `docs/agent-runs/run-20260919-…/ledger.md`" | That ledger's only 64-hex is `c6e5d058…` (`:117`); the design sha256 `6878197d…` is recorded nowhere outside the final-certification run dir | **FIX_NOW** |
| S-2 | `:58` | "the design snapshot anchor is `958fc4f6`" | `958fc4f6` is the generation-1 certification freeze; its design revision is `blob 2755df75…`, 580 lines, not the 932-line `de0e1eba…` artifact | **FIX_NOW** |
| S-3 | `:58` | the recovery ledger "also records every lane/certifier base and head SHA" | False for the generation-2 *remediation* head `7be6105d`: `grep -rn '7be6105d' docs/agent-runs/run-20260919-…/` → no match (it does record the gen-2 *certifier* heads and the `44c33c4b` freeze) | **FIX_NOW** |
| S-4 | `:29` | "Tasks 1–19 are `DONE`" unqualified | v3 ledger `:616` records Task 15 `PARTIAL (fail-closed)`; `:619` Task 18 `PLANNED`; `:621` Task 20 `PLANNED` | **FIX_NOW** |
| S-5 | whole file | no record of the 2026-09-20 final certification | `grep -n 'NOT_CERTIFIED\|20260920' docs/gates/gate0/COORDINATOR_STATE.md` → ∅, while the final-certification run dir is tracked at `HEAD` | **FIX_NOW** |
| S-6 | `:44` | "CURRENT reproducibility-recovery frontier (2026-09-19) … design … is `READY_FOR_OWNER_APPROVAL`" | True but incomplete: it omits that the design's final revision was independently certified `NOT_CERTIFIED` on 2026-09-20 and that `MB-1`…`MB-7` are open; it also does not mention this remediation run | **FIX_NOW** (append a certification-status clause + pointer to the final-cert closeout) |
| S-7 | `:23` | "**CURRENT:** verified unchanged at `425d4b1`" | The maturity *value* `M3_SYNTHETIC_READY` is still correct (design `:55`, closeout `:303`), but the verification point predates `958fc4f6`/`44c33c4b`/`7be6105d`, none of which is a recorded re-verification | **FIX_NOW** (re-anchor, or label as "last verified at `425d4b1`; value carried forward") |
| S-8 | `:59` | Self-disclosure that the recovery-turn annotation was authored by the design's own author | Accurate and honest. A second notice is now required: it should record the `NOT_CERTIFIED` final certification and this remediation run | **FIX_NOW** |
| S-9 | `:44` vs design `:912` | CS says status `READY_FOR_OWNER_APPROVAL`; design §15 says `GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_READY_FOR_OWNER_APPROVAL` | Tag/status drift only; both denote the same pending state | **DISCLOSE_ONLY** |
| S-10 | `:44` | "nine in total in the current revision" of ODs | Verified: design §10 carries OD-1…OD-9 | No defect (**no action**) |

Constraint for the reconciliation lane: `STATE_MAINTENANCE_PROTOCOL.md` §4 forbids vague replacements for exact SHAs, and §2 reserves global current-state updates for an **independent** agent — so the reconciliation lane, not this remediation lane, owns S-1…S-8.

## `NOT_OBSERVED` REGISTER

- **Live Stage-B signed probe / any v3 run artifact** — `NOT_OBSERVED`; not executed and not permitted in this lane.
- **MB-4, MB-5, MB-6, MB-7 substance** — `NOT_OBSERVED` (read in the final-certification closeout `:118–189`, not re-measured; out of this lane's scope). No measurement in this memo contradicts their reported grouping.
- **`origin/controller/gate0/portfolio-v1` and `origin/main` at read time** — `NOT_OBSERVED`: no `git fetch` or other network request was performed. All remote statements are inherited from tracked documents, not re-measured.
- **Whether the "run's final certification report" referenced at `closeout.md:26` exists as a tracked file** — `NOT_OBSERVED`; the run dir contains only `closeout.md`, `ledger.md`, and `lanes/FC1…FC4.md`.
- **Whether plan revision 9 was ever formally owner-*approved* (as distinct from its pre-live scope being owner-*authorized*)** — `NOT_OBSERVED`. The durable record found (v3 ledger `:339–341`) authorizes the *implementation scope* of Tasks 1–20; the plan's own revision-history row still reads "awaiting owner approval". This is the reason NB-11 is `PARTLY_CONFIRMED` rather than `CONFIRMED`.
- **Content of `docs/gate0/runs/`** — `NOT_OBSERVED` (not enumerated; not needed for MB-1/2/3).
- **The 12 lane memos' individual claims** — `NOT_OBSERVED` beyond the specific rows cited (recovery ledger `:183–185`, `:195–209`).

## CORRECTIONS TO THE REPORTED FRAMING (independent-verification deltas)

1. **`closeout.md:86–88`** asserts the design contains `ledger.md` references at `:362` and `:470`. Measured: **zero** `ledger.md` occurrences; those lines say "run ledger". The MB-2 conclusion is unaffected.
2. **MB-1 has a third defect** beyond the reported two: the value both surfaces name as "the design snapshot anchor" (`958fc4f6`) is not this artifact's revision at all (580-line `2755df75…` vs 932-line `de0e1eba…`). The reported formulation covers the missing anchor and the false `FIXED`, not the mislabelling.
3. **`closeout.md:103–108` cites plan revisions by commit (`b83479d`, `511fa90`, `d1945ba`, `8ec3d41`)** where the parent instruction cites blobs. This lane confirmed both representations independently and they agree; recording it so the two evidence forms are not mistaken for a discrepancy.
4. **NB-10** is corrected in *two* places textually (`:880` with the measured count, `:904` without any count), not one; the count itself is supplied only at `:880`.
5. **NB-12 has a second, unreported half inside the design:** §15 `:919`'s `COMPLETED` row asserts "Tasks 1–19 … implemented", which is false for Task 18 (`PLANNED`). E-10's promised correction was never propagated into §15 — the same class of defect the NB reports for `COORDINATOR_STATE.md:29`.
6. **Grouping:** `MB-1/2/3 = provenance/state-document integrity` is **not contradicted**, but MB-3 is a citation defect whose conclusion survives on an independent chain, while MB-1 and MB-2 place false statements on the global state surface and in the formal §15 Standing section. Same tier, materially different severity.

## FINAL VERDICT

**MB-1, MB-2 and MB-3 are all `CONFIRMED` against the repository at `9c3fea78` (byte-identical to the `7be6105d` certification subject for every file examined), and none of them is self-healing:** the design's integrity anchor exists nowhere, the final remediation head is recorded nowhere in its own run, and design `:178` directly contradicts design `:874` while contradicting the plan history it cites. All eight triaged NBs are `CONFIRMED` except NB-11 (`PARTLY_CONFIRMED`), with seven `FIX_NOW`, one `PARK_WITH_REASON` (NB-15), and no `DISCLOSE_ONLY`-only item. This lane's distinctive additions are: the measured non-circular anchor mechanism (design-blob + sha256 recorded by the remediation ledger in the same commit as the design's final bytes, with no self-hash and no global-surface digest), the five-stage certification chronology with exact frozen SHAs and design blobs for each stage, the corrected OD-1(a) corroboration paragraph that demotes plan history to secondary evidence, and the S-1…S-8 state-surface correction list handed to the independent reconciliation lane. **OD-1 itself is not decided here.** No blocker was repaired; no artifact outside this memo was written.

**This lane's review verdict: `REVIEW_COMPLETE — 3/3 MATERIAL BLOCKERS CONFIRMED, 7 FIX_NOW / 1 PARK_WITH_REASON, 0 REFUTED`.**
