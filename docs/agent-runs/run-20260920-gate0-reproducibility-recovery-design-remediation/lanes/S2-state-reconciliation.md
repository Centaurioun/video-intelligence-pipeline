# Lane memo — `S2-state-reconciliation`

Independent Gate-0 **state-reconciliation** lane: `CANDIDATE_WRITE`, exclusive owner of exactly one
writable repository path (`docs/gates/gate0/COORDINATOR_STATE.md`) plus this memo. This lane is a
**respawn** of `S-state-reconciliation` (commit `9f17fd043eba7a6ef6f0c764a4e1ff4c8345e498`), whose
candidate was **rejected by the parent for one reason only**: it bound its design-anchor citation to a
**superseded design revision**. Everything else that lane did was accepted; its memo was read as a
checklist, and **every check below was independently re-run from repository bytes** — no conclusion was
copied.

## MANDATORY PREFLIGHT (recorded verbatim, before any substantive work)

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-remediation-20260920/lanes/S2-state-reconciliation
branch=agent/run-20260920-gate0-reproducibility-recovery-design-remediation/S2-state-reconciliation
base_sha=d38a1a3fdf2a031cc3055000c85d6f54c20e1d62
head_sha=d38a1a3fdf2a031cc3055000c85d6f54c20e1d62
write_mode=CANDIDATE_WRITE
allowed_write_paths=docs/gates/gate0/COORDINATOR_STATE.md, docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/S2-state-reconciliation.md
```

(`head_sha` is the **preflight observation**, i.e. the frozen base before this lane's commit. A commit
cannot name its own SHA, so the memo commit is deliberately **not** asserted inside this file and is
reported in the handoff envelope instead.)

Preflight observations:

```text
$ pwd
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-remediation-20260920/lanes/S2-state-reconciliation
$ git rev-parse --show-toplevel
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-remediation-20260920/lanes/S2-state-reconciliation
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-reproducibility-recovery-design-remediation/S2-state-reconciliation
$ git rev-parse HEAD
d38a1a3fdf2a031cc3055000c85d6f54c20e1d62
$ git status --porcelain          # (empty — clean tree)
$ git rev-parse main
e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
```

- Branch is the assigned lane branch, **not** `main`; `HEAD == base_sha`; `--show-toplevel` is the lane
  worktree, **not** the canonical controller worktree; tree clean. **Preflight PASS**, no `BLOCKED`
  condition.
- **Path-resolution hazard handled.** The harness `read`/`write`/`edit` tools resolve *relative* paths
  against the canonical controller worktree `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`.
  Every file operation in this lane therefore used the **absolute lane path**, and every bash command
  was run with an explicit `workdir` of the lane worktree. The canonical worktree was **read only**;
  no mutating git command was run in it. (It is additionally dirty — modified
  `…design-remediation/ledger.md`, untracked `closeout.md`, `lanes/S-state-reconciliation.md`,
  `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` — none of it touched.)

## MODEL / REASONING DECLARATION

Declared intent for this lane: `deepseek-flash`, reasoning `high` (session default). `deepseek-max` was
not requested and not used. Consistent with this run's ledger §6, the **child-scoped reasoning
component is `NOT_OBSERVED`**: the harness exposes no per-child model/reasoning attribute. The declared
`high` is the session default applied to this child, not an independently observed per-child record.
This lane did not encounter materially harder reasoning than `high`; no `ESCALATION_REQUIRED`.

## SCOPE AND WRITE DISCIPLINE

- Writable set used: **exactly two paths**. Verified at close: `git status --porcelain` lists only
  these two, and `git diff --name-only <base>..<head>` returns exactly them.
- Read-only inspection of tracked `docs/`, git objects, and the read-only canonical worktree.
- No runtime implementation, no implementation plan, no live Stage-B probe, no provider/network
  request, no model download, no dependency install, no protected/archive/scored/held-out media, no
  entitlement/signing widening, no C² spec revision, no frozen plan revision, no Gate promotion, no
  destructive Git, no push, no edit to the recovery design, the remediation ledger, any historical
  ledger/memo/closeout, the spec, the plan, or canonical main.
- **No owner decision was made.** `OD-1` and `OD-2`…`OD-9` are untouched; nothing was promoted.

---

## E-1. Design artifact — my own measurement at base `d38a1a3f`

```text
$ git rev-parse d38a1a3f:docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
1454b4649872905ef49d12191ddfaf6e96d0481d
$ git cat-file blob <that blob> | shasum -a 256
60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6
$ git cat-file blob <that blob> | wc -l
1593
$ git cat-file blob <that blob> | wc -c
162597        # newline-terminated (last byte 0x0a)
```

All three match the parent's authoritative values, and the design's status token is present at header
`:45–46` (`GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_REMEDIATION_READY_FOR_RECERTIFICATION` /
**`NOT_CERTIFIED`**) and restated at §15 `:1547–1550`. The **superseded intermediate** values are also
real and are recorded in the remediation ledger §10 as *anchor history*:

```text
$ git rev-parse 43c155e7:<design>              → d77374e3508b425432fdc87f6e248264dd92de13
$ git cat-file blob d77374e3… | shasum -a 256  → 51f436d9715d8a1572858a47236167cf602899921cac04607ae027308ea5310f
$ git cat-file blob d77374e3… | wc -l          → 1564
```

**Design amendment chain measured from git (newest first), so the base is provably final for this
artifact:**

| Commit | Design blob | sha256 | lines |
|---|---|---|---|
| `d38a1a3f` (**base**, newest) | `1454b464…` | `60a96dc0…` | 1593 |
| `fa172e07` | `d77ac4e5e5b402f13fee46573f4a64cbb23de80b` | `39389c770d98192813b34bde5d497730555e2aead8f6853f9ed970876ecdb8d6` | 1580 |
| `43c155e7` (initial remediation) | `d77374e3…` | `51f436d9…` | 1564 |
| `7be6105d` (final-certification subject) | `de0e1ebabad696593421105972db8c959ec7c1d5` | `6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0` | 932 |
| `44c33c4b` (gen-2 freeze) | `eb5b08dac0beae94581b28383d0e6fcaa346cc26` | `ef2b961bb42ed6aea9f22b335df985929bfb5f0c67788b0e44681db34df5ccff` | 854 |
| `958fc4f6` (gen-1 freeze) | `2755df75f0d87d3dc8d2984d69850055ba1b7c97` | `fc20aa32c1b97338a04971551f039352dd70e6839a186678319a9c98913ddfe2` | **580** |

`git log -8 d38a1a3f -- <design>` lists `d38a1a3f, fa172e07, 43c155e7, 7be6105d, 44c33c4b, 958fc4f6` —
`d38a1a3f` is the newest commit touching the design path, so the design is not amended after my base.

## E-2. Frozen blobs and canonical `main` (my own measurement)

```text
$ git rev-parse d38a1a3f:docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md
f0d070f6e34ca107c03c8cfd35b79b246110f4a0     # C² spec, 1805 lines — MATCH
$ git rev-parse d38a1a3f:docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md
f6b89017f61ffc5dce4e6b1f2fe9929b268353f     # v3 plan rev 9, 2311 lines — MATCH
$ git rev-parse d38a1a3f:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b   # 168 lines — MATCH
$ git rev-parse main ; git rev-parse origin/main
e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b    # both equal; commit dated 2026-09-20T00:00:40+03:00
```

Note the plan is at `docs/superpowers/plans/2026-09-14-…`; `docs/implementation-plan-v1.1.md` does
**not** exist at this base (`git cat-file -e` fails). No divergence from the parent's table.

## E-3. Current Gate-0 formal state — each invariant independently sourced

| Field | Observed value | Source I inspected |
|---|---|---|
| Maturity | `M3_SYNTHETIC_READY` | spec §51 `:1783` ("Maturity remains `M3_SYNTHETIC_READY`"); remediated design §1 `:88` (`git rev-parse` at base) |
| Stage B | `NEEDS_WORK` | spec §51 `:1781`; v3 ledger `:945` |
| `C12` | `NOT_OBSERVED` | spec §51 `:1781`; v3 ledger `:944` |
| Stage-B `CERTIFIED_CANDIDATE_SHA` | **absent** | `git grep -n CERTIFIED_CANDIDATE_SHA d38a1a3f -- src scripts tests schemas macos` → **no match, exit 1**; spec §51 `:1779` states none exists |
| `LIVE_V3_PROBE` | `NOT_EXECUTED` | v3 ledger `:944`; `scripts/stage-b-signed-controller.py:680` hardcodes `"live_v3_probe_executed": False`; `docs/gate0/macos-stage-b-c2-v3-receipt.md` does not exist at base (`git cat-file -e` → fatal) |
| Gate promotion | **none** | spec §51 `:1783`; design §15 `NOT_PROMOTED` `:1570` |
| Generation-A terminal state | `GOAL_BLOCKED_TECHNICAL` / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE` | v3 ledger `:310` (Case-B determination `:308–336`; `eaf1147`) |
| Canonical `main` | `e551bec3…`, unmodified | `git rev-parse main` == `origin/main` |
| Design status | `…REMEDIATION_READY_FOR_RECERTIFICATION` / `NOT_CERTIFIED`, owner approval pending | design header `:45–46`, §15 `:1547–1550` |
| Owner decisions | **all nine** `OD-1`…`OD-9` undecided | design `grep -oE 'OD-[0-9]+' \| sort -u -V` → exactly `OD-1 … OD-9`; final-certification closeout `:310–312` |

`git ls-tree -r --name-only d38a1a3f -- docs/gate0/runs` → **0 entries**. No live Stage-B artifact exists.

## E-4. `MB-1` — the false integrity anchor (all three sub-defects confirmed, re-measured)

```text
$ git grep -n 6878197d 7be6105d                    → no output, exit=1
$ git grep -n de0e1eba 7be6105d                    → no output, exit=1
$ git cat-file blob <run-20260919 recovery ledger> | grep -nEo '[0-9a-f]{64}' | sort -u
117:c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4     # the ONLY 64-hex in that ledger
$ sed -n '203p' <that ledger>
| **R1-BLOCKER-1** … | R1 | CONFIRMED | **FIXED** — `COORDINATOR_STATE.md` no longer freezes a moving SHA …
```

- **(a)** The `:58` clause ("the sha256 of the remediated design revision is recorded in
  `docs/agent-runs/run-20260919-…/ledger.md`") is **false**: neither `6878197d…` nor `de0e1eba…` occurs
  anywhere at `7be6105d`, and that ledger's only 64-hex value is the unrelated baseline digest at
  `:117`. The same ledger's `:203` declares `R1-BLOCKER-1` **`FIXED`**; that historical ledger is left
  **byte-unchanged** (it records what was believed) and the supersession is disclosed forward.
- **(b)** `958fc4f6` — named at `:58` as "the design snapshot anchor" — is blob `2755df75…`, **580**
  lines, versus the certified artifact at `7be6105d` (`de0e1eba…`, 932 lines). Confirmed **wrong
  revision**. (Parent's 580-line count reproduces exactly.)
- **(c)** The state surface carries **no** 64-hex digest at base:
  `grep -nEo '[0-9a-f]{64}' docs/gates/gate0/COORDINATOR_STATE.md` → no match, **exit 1**. Verified
  for `958fc4f6`/`44c33c4b`/`7be6105d` too (count 0 in each).
- **(d)** *Where the prior lane's accepted reading needed care, on my own measurement.* The remediation
  ledger **§10** (`:200–253` of
  `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md`) is where
  the **blob + sha256 + line count** live (`:208`, `:209`, `:210`), and it explicitly states at `:230`
  that "`COORDINATOR_STATE.md` carries **no** digest; it points at this ledger". **But §10 `:212`
  explicitly does *not* carry the introducing commit SHA** — it defers it to this run's `closeout.md`
  "because a commit cannot record its own SHA". So the correct statement is *two* owners, not one: the
  ledger §10 owns blob/sha256/line-count; the closeout owns the introducing commit SHA.

## E-5. `closeout.md` at my base — it does **not** exist

```text
$ git cat-file -e d38a1a3f:docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/closeout.md
fatal: … does not exist
```

**Confirmed absent at this base.** Therefore this lane **attributes no value to `closeout.md`** and
records it as `NOT_OBSERVED` — including the introducing commit SHA that ledger §10 defers to it. (An
*untracked* `closeout.md` exists in the dirty canonical controller worktree; it is not committed, is
not part of my base, and I make no claim about its content.) The tracked contents of the remediation
run directory at base are exactly the five lane memos `R-A`…`R-D` plus `ledger.md`.

## E-6. `MB-2` — chronological certification provenance (re-measured from git objects)

```text
$ sed -n '16p;18p;20p' <design at base>   # the design's own provenance table
| Certification generation 1 | `958fc4f6…` | `CERTIFIED_WITH_COMMENTS` / `NOT_CERTIFIED` / `NOT_CERTIFIED` (3 lanes) |
| Certification generation 2 | `44c33c4b…` | **`NOT_CERTIFIED` ×3** (blockers R1/R2/R3) — the design did **not** pass |
| Final certification (2026-09-20) | `7be6105d…` | **`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`** — FC1/FC2/FC3 `NOT_CERTIFIED`, FC4 `STATE_RECONCILIATION_NOT_ATTESTED`; MB-1…MB-7, NB-1…NB-15 |
$ sed -n '14p' docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md
`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`
```

Generation 2 returned `NOT_CERTIFIED` ×3 on `44c33c4b`; the remediation that produced `7be6105d` was
**never submitted to a certifier**; the 2026-09-20 final certification of `7be6105d` returned
`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`; and the current remediation
(`43c155e7` → `fa172e07` → `d38a1a3f`) is itself `NOT_CERTIFIED`. Design §15 `:1588–1593` states the
same chain and ends "this revision does not claim to have survived anything." The design side of
`MB-2` is closed at my base; what was open was the **state surface**, which carried no record of the
2026-09-20 certification at all.

## E-7. `NB-12` (state half) — the unqualified "Tasks 1–19 are `DONE`"

```text
$ sed -n '616p;619p;621p' docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md
| 15 v3 verdict + terminal sweep | **PARTIAL (fail-closed)** | … | clean envelope returns NEEDS_WORK, never PASS — see B2-22 |
| 18 falsifier sensitivity suite (25/39) | PLANNED | — | — | depends on 15 |
| 20 pre-live freeze/build/evidence/certify | PLANNED | — | — | depends on 19; STOP at live boundary |
$ grep -n '^## ' <that ledger> | head
3:## OWNER EXECUTION AMENDMENT …   55:## Task 18 — COMPLETE   77:## Task 20 — PARTIAL, …
```

**Confirmed**, and the narrative-supersedes-table reading is independently established, not inherited:
`:40–54` records Task 15's blocker `B2-22` as **`CLOSED`** ("the v3 walk is **PASS-capable** on the
clean synthetic surface"), `:55` is the heading `## Task 18 — COMPLETE` (`1028 passed, 2 deselected, 0
failed`), `:77` is `## Task 20 — PARTIAL, with one adjudication required`. So Tasks 1–19 are complete
**per the narrative** while the table rows read `PARTIAL`/`PLANNED` — the claim is defensible but
**unqualified on the state surface**, which is exactly `NB-12`'s state half. Design §15 `:1564` carries
the same qualifier.

## E-8. `a-note` tag — `NOT_OBSERVED` (re-measured, not inherited)

```text
$ grep -n 'kind\|a-note' <COORDINATOR_STATE.md at base>   → no match, exit=1
$ per-revision grep -c 'a-note' → 425d4b10:0  958fc4f6:0  44c33c4b:0  7be6105d:0  43c155e7:0  d38a1a3f:0
$ grep -n 'a-note' <design at base>
1348:| E-12 | `kind: a-note` on S8's `both`→`three` wording | …
```

The token occurs in the **design** only, never on this surface in any inspected revision. Recorded as
`NOT_OBSERVED` / `DISCLOSE_ONLY`; no change made.

## E-9. History-preservation baselines (my own measurement)

```text
425d4b10  COORDINATOR_STATE blob=ebc24adec872408f6c325eff93ad6ab7770be698  lines=43  nonempty=41
958fc4f6  blob=66da30ed8767973e23ec282dfc596362a69711e3  lines=59  nonempty=56
44c33c4b  blob=8970354713aad2434d0b074b54e5af4338f3d2d0  lines=62  nonempty=59
7be6105d  blob=7b1880e5dbd8444b9761c7487074fac6fe855e92  lines=62  nonempty=59
43c155e7  blob=7b1880e5dbd8444b9761c7487074fac6fe855e92  lines=62  nonempty=59
d38a1a3f  blob=7b1880e5dbd8444b9761c7487074fac6fe855e92  lines=62  nonempty=59   <-- this lane's base
```

**Note for the parent:** the candidate surface is **byte-identical at `43c155e7` and `d38a1a3f`**
(blob `7b1880e5`), because the two design-amendment commits touched only the design and the ledger. So
the prior lane's `59`-line base and my `59`-line base are the same bytes; what changed between the two
lanes is the **design anchor values**, not the state surface.

## E-10. The rejected prior lane's candidate — measured from its own commit

The prior lane's work is committed on its own lane branch, so I measured it rather than inferring it:

```text
$ git log -1 --format='%H %aI %s' 9f17fd043eba7a6ef6f0c764a4e1ff4c8345e498
9f17fd04… 2026-09-20T01:14:16+03:00 docs(gate0): independently reconcile the coordinator state surface (MB-1, MB-2, NB-12)
$ git log -1 --format='%P' 9f17fd04…      → 43c155e7e59bb9ece90e454160d42bc1b0c6dd96
$ git diff-tree --no-commit-id --name-status -r 9f17fd04…
A  docs/agent-runs/run-20260920-…-design-remediation/lanes/S-state-reconciliation.md
M  docs/gates/gate0/COORDINATOR_STATE.md
$ git rev-parse 9f17fd04:docs/gates/gate0/COORDINATOR_STATE.md   → c4abbb0dfa87e307847317ebb3734f21b4c89536
    98 lines / 95 non-empty / 0 occurrences of a 64-hex digest
$ git merge-base --is-ancestor 9f17fd04 d38a1a3f   → false (merge-base = 43c155e7)
```

So: the candidate was **committed but never integrated** (not an ancestor of my base). Its bytes confirm
the stated rejection reason — it bound the anchor to `d77374e3…` / `51f436d9…` / **1564** lines and
cited design §15 `:1518` (the status line at `43c155e7`; it is `:1547` at my base). This lane therefore
corrects the design artifact it cites (E-1) while reproducing the same checks, and it does **not** copy
the prior lane's conclusions.

---

## STATE-SURFACE CORRECTIONS APPLIED

Framework rule honoured: **delete nothing**. Approach: a mechanical generator inserted blocks *after*
seven original line numbers into the pristine 62-line base, so no pre-existing byte could be rewritten
or dropped.

- Result: **185 lines** (was 62); **181** non-empty (was 59);
  `git diff --numstat` = **123 added / 0 deleted**; `git diff -U0 | grep -cE '^-[^-]'` = **0**;
  every hunk header is of the form `-N,0 +M,K` (pure insertion), 7 hunks.
- 64-hex scan on the edited file: **no match (exit 1)** — the surface remains digest-free.
- Non-empty preservation, mechanically checked against **three** baselines:
  `d38a1a3f` 59/59 **0 missing**; `43c155e7` 59/59 **0 missing**; `425d4b10` 41/41 **0 missing**; and
  no repeated line lost an occurrence (`shrunk_count=0` in all three).

### Insertion record (exact before/after)

| # | Inserted after original line | Anchor line (unchanged, verbatim) | New-file lines | Count |
|---|---|---|---|---|
| 1 | `:16` | `*(blank separator line, preserved)` | `:17–31` | 15 |
| 2 | `:23` | `  - **CURRENT:** verified unchanged at `425d4b1`; maturity remains `M3_SYNTHETIC_READY`.` | `:39–45` | 7 |
| 3 | `:29` | `  - **SUPERSEDED BY:** the v3 plan revision 9, `docs/superpowers/plans/2026-09-14-gate0-stage…` | `:52–64` | 13 |
| 4 | `:39` | `  - **WORDING NOTE (2026-09-19):** this bullet says "both" while enumerating **three** blocke…` | `:75–81` | 7 |
| 5 | `:44` | `- **CURRENT reproducibility-recovery frontier (2026-09-19):** the 2026-09-15 pre-live generat…` | `:87–108` | 22 |
| 6 | `:58` | `- **CURRENT controller head (2026-09-19):** local `controller/gate0/portfolio-v1` advanced be…` | `:123–168` | 46 |
| 7 | `:59` | `- **State-surface ownership note:** this file was annotated in the reproducibility-recovery t…` | `:170–182` | 13 |

#### Insertion 1 — after original `:16` (new `:17–31`, 15 lines)

Unchanged anchor line (preserved verbatim):

```text

```

Exact added text (byte-identical to `docs/gates/gate0/COORDINATOR_STATE.md` lines 17–31):

```text
> **STATE RECONCILIATION NOTICE (2026-09-20, design-remediation final revision).** This surface was
> reconciled by a **separate, exclusive-ownership** lane, `S2-state-reconciliation` — a respawn of
> `S-state-reconciliation`, whose candidate the parent rejected **solely** because it bound its
> design-anchor citation to a superseded design revision. Frozen base of this reconciliation:
> `d38a1a3fdf2a031cc3055000c85d6f54c20e1d62`, the **final** design-amendment commit. The annotation is
> **history-preserving**: every pre-existing non-empty line survives verbatim (59/59 at this base;
> insertions only), and nothing below was deleted or rewritten. Independently re-verified current
> formal Gate-0 state from repository bytes at that base: maturity `M3_SYNTHETIC_READY`; Stage B =
> `NEEDS_WORK`; `C12 = NOT_OBSERVED`; `LIVE_V3_PROBE = NOT_EXECUTED`; **no** Stage-B
> `CERTIFIED_CANDIDATE_SHA`; **no** Gate promotion; Generation A terminal at `GOAL_BLOCKED_TECHNICAL`
> / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`; canonical `main` unmodified at
> `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`. The reproducibility-recovery design is now a
> **remediated and `NOT_CERTIFIED`** revision, not an owner-approval candidate; its integrity anchor
> is owned by this run's remediation ledger **§10**, not by this surface.

```

#### Insertion 2 — after original `:23` (new `:39–45`, 7 lines)

Unchanged anchor line (preserved verbatim):

```text
  - **CURRENT:** verified unchanged at `425d4b1`; maturity remains `M3_SYNTHETIC_READY`.
```

Exact added text (byte-identical to `docs/gates/gate0/COORDINATOR_STATE.md` lines 39–45):

```text
  - **STALENESS QUALIFICATION (2026-09-20, independent reconciliation).** The **value**
    `M3_SYNTHETIC_READY` is re-verified current (spec §51 `:1783`: "Maturity remains
    `M3_SYNTHETIC_READY`"; remediated design §1 `:88`). What is stale is only the **currency claim**:
    `425d4b1` is the last *recorded explicit re-verification point*, and the value is carried forward
    unchanged through `958fc4f6`, `44c33c4b`, `7be6105d` and `d38a1a3f` with no recorded
    re-verification at any of them. The reading is therefore "correct value, stale provenance", not
    "stale value".
```

#### Insertion 3 — after original `:29` (new `:52–64`, 13 lines)

Unchanged anchor line (preserved verbatim):

```text
  - **SUPERSEDED BY:** the v3 plan revision 9, `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`, blob `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f`, which was **owner-authorized for its pre-live scope (Tasks 1–20)** — recorded in the v3 run ledger §§"Owner authorization" (lines 339–341) and discharged by commits `de9085b4` … `eaf1147`. Tasks 1–19 are `DONE`; Task-20 Steps A, D, F–J were executed. **CURRENT:** implementation of the v3 pre-live scope **WAS** authorized and **WAS** executed; the "NOT AUTHORIZED" phrase above is historical only. The live v3 signed probe remains `NOT_EXECUTED` and still requires its own separate authorization (plan Step P).
```

Exact added text (byte-identical to `docs/gates/gate0/COORDINATOR_STATE.md` lines 52–64):

```text
  - **QUALIFICATION (2026-09-20, independent reconciliation — `NB-12` state half).** The unqualified
    clause "Tasks 1–19 are `DONE`" above is **incomplete as written**. The v3 ledger's own per-task
    table (`docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md`, section
    `## Task ledger`, rows `:600–621`) records Task 15 `PARTIAL (fail-closed)` (`:616`), Task 18
    `PLANNED` (`:619`) and Task 20 `PLANNED` (`:621`) — so Tasks 15 and 18 were **not** `DONE` at the
    table's writing. The **same document's narrative supersedes that table**: `:40–54` records
    Task 15's blocker `B2-22` as **`CLOSED`** with the v3 walk "**PASS-capable** on the clean
    synthetic surface"; `:55` is the heading `## Task 18 — COMPLETE` (39/39 collected cases passed;
    full suite `1028 passed, 2 deselected, 0 failed`); `:77` is `## Task 20 — PARTIAL`. **Honest
    current reading:** Tasks 1–19 are complete per the narrative and Task 20 is `PARTIAL` (one Step-D
    adjudication required) — neither "Tasks 1–19 are `DONE`" read flat, nor Task 20 complete. The
    historical table rows are preserved, not rewritten, and the same qualifier is carried by the
    remediated design §15 `:1564`.
```

#### Insertion 4 — after original `:39` (new `:75–81`, 7 lines)

Unchanged anchor line (preserved verbatim):

```text
  - **WORDING NOTE (2026-09-19):** this bullet says "both" while enumerating **three** blockers (B1/B2/B3). Verified as a wording defect only; the three items are correctly listed. Not rewritten, per the reconciliation rule above.
```

Exact added text (byte-identical to `docs/gates/gate0/COORDINATOR_STATE.md` lines 75–81):

```text
  - **DISCLOSE-ONLY, `NOT_OBSERVED` (2026-09-20, independent reconciliation).** The remediated
    design's §13 row `E-12` (`:1348`) is titled "`kind: a-note` on S8's `both`→`three` wording".
    Measured by this lane: the token `a-note` occurs in **no** inspected revision of this file
    (`425d4b10`, `958fc4f6`, `44c33c4b`, `7be6105d`, `43c155e7`, `d38a1a3f` → `grep -c` = 0 in all
    six), so the label's origin is `NOT_OBSERVED` here as it is in `R1-authority-conformance.md`'s own
    register. No change is made for a `DISCLOSE_ONLY` item; the wording defect it names is already
    annotated at the `WORDING NOTE` above.
```

#### Insertion 5 — after original `:44` (new `:87–108`, 22 lines)

Unchanged anchor line (preserved verbatim):

```text
- **CURRENT reproducibility-recovery frontier (2026-09-19):** the 2026-09-15 pre-live generation is terminal at `GOAL_BLOCKED_TECHNICAL` / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`; its Step-M evidence package was **not** created and its staged Steps F–J artifacts are uncommitted and inadmissible. A candidate recovery design (`docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`) is `READY_FOR_OWNER_APPROVAL` and waits on decision-gating owner rulings OD-1…OD-4 and OD-8/OD-9 plus refinements OD-5…OD-7 (nine in total in the current revision). **No implementation, plan revision, live probe, or promotion is authorized by that design.** One targeted correction is disclosed there: the recorded baseline `c6e5d058…` is the `codesign`-extracted inventory of the signed bundle (reproduced 3/3 by the coordinator), not a renderer output — so the scope of the historical blocker token is mis-stated even though the underlying retention defect is genuine. `LIVE_V3_PROBE = NOT_EXECUTED`; `C12 = NOT_OBSERVED`; Stage B = `NEEDS_WORK`; maturity `M3_SYNTHETIC_READY`; no Gate promotion.
```

Exact added text (byte-identical to `docs/gates/gate0/COORDINATOR_STATE.md` lines 87–108):

```text
  - **CURRENT (2026-09-20, independent reconciliation) — recovery frontier and certification
    provenance.** The full, independently re-verified chronological chain is: **generation 1** on
    `958fc4f6…` returned `CERTIFIED_WITH_COMMENTS` / `NOT_CERTIFIED` / `NOT_CERTIFIED`; **generation
    2** on `44c33c4b…` returned **`NOT_CERTIFIED` ×3** — the design **did not pass** it; the
    generation-2 remediation produced `7be6105d…`, which was **never submitted to any certifier**; the
    owner-authorized **2026-09-20 final certification** of `7be6105d…` returned
    **`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`** (FC1/FC2/FC3 `NOT_CERTIFIED`, FC4
    `STATE_RECONCILIATION_NOT_ATTESTED`; blockers `MB-1`…`MB-7`, comments `NB-1`…`NB-15`); and **this
    remediation** (`43c155e7…` initial, amended at `fa172e07…` and `d38a1a3f…`) is itself
    **`NOT_CERTIFIED`**. **The design never "survived" a certification that returned
    `NOT_CERTIFIED`**, and the phrase `READY_FOR_OWNER_APPROVAL` above described a predecessor
    revision that is now superseded. **CURRENT design status:**
    `GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_REMEDIATION_READY_FOR_RECERTIFICATION` / **`NOT_CERTIFIED`**
    (design header `:45–46`, §15 `:1547–1550`); **owner approval pending**. **Outstanding:** an
    independent certification pass over the remediated revision has **not** occurred, and **all nine
    owner decisions `OD-1`…`OD-9` remain undecided** — none is taken, decided or pre-empted here. No
    implementation, plan revision, live probe or promotion is authorized by the design. The invariant
    parts of the bullet above remain correct and current: `LIVE_V3_PROBE = NOT_EXECUTED`;
    `C12 = NOT_OBSERVED`; Stage B = `NEEDS_WORK`; maturity `M3_SYNTHETIC_READY`; no Gate promotion.
  - **DISCLOSE-ONLY (status-token drift).** The token `READY_FOR_OWNER_APPROVAL` in the bullet above
    and the design's former token `GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_READY_FOR_OWNER_APPROVAL` both
    denoted the same now-superseded pending state. Moot; disclosed, not rewritten.
```

#### Insertion 6 — after original `:58` (new `:123–168`, 46 lines)

Unchanged anchor line (preserved verbatim):

```text
- **CURRENT controller head (2026-09-19):** local `controller/gate0/portfolio-v1` advanced beyond `425d4b10` during the reproducibility-recovery turn; the design snapshot anchor is `958fc4f6`; the sha256 of the remediated design revision is recorded in `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md`, which also records every lane/certifier base and head SHA. The authoritative current controller head is whatever `git rev-parse controller/gate0/portfolio-v1` reports at read time; this bullet deliberately does not freeze a moving SHA. `origin/main` is **unchanged** at `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`; canonical main was not written or merged.
```

Exact added text (byte-identical to `docs/gates/gate0/COORDINATOR_STATE.md` lines 123–168):

```text
  - **CORRECTION (2026-09-20, independent reconciliation) — the integrity-anchor claim above was
    false and its snapshot anchor named the wrong revision (`MB-1`).** The bullet above is preserved
    verbatim and **corrected here, not rewritten**.
    - **(a) The named location does not contain the value.** The clause "the sha256 of the remediated
      design revision is recorded in
      `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md`" is
      **false**. Measured at `7be6105d`: `git grep -n 6878197d 7be6105d` → no match (exit 1), and
      `git grep -n de0e1eba 7be6105d` → no match (exit 1). That ledger's **only** 64-hex string is the
      unrelated baseline digest `c6e5d058…` at its `:117`. The same ledger's `:203` declares
      `R1-BLOCKER-1` `FIXED`; that historical ledger is **not edited** — it is a preserved record of
      what was believed — and the claim is **superseded forward** by the remediation run ledger §10.
    - **(b) The snapshot anchor was the wrong revision.** `958fc4f6…` is **not** the artifact under
      review: `git rev-parse 958fc4f6:<design>` = `2755df75…`, **580** lines, whereas the certified
      revision at `7be6105d` is `de0e1eba…`, **932** lines (the intermediate freeze `44c33c4b` is
      `eb5b08da…`, 854 lines). `958fc4f6` was a generation-1 freeze, not the design snapshot.
    - **(c) Where the anchor actually lives — one authority per value.** The **authoritative,
      non-circular** anchor for the remediated design is
      `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md`
      **§10**, which records the design's **git blob**, the **sha256 of its bytes** and its **line
      count**. This lane's own measurement at base `d38a1a3f…`: design blob `1454b464…`, sha256
      `60a96dc0…`, **1593** lines — abbreviated here deliberately, see (e). **The full values must be
      read from that ledger §10; they are not asserted in full on this surface.** §10 also records the
      superseded intermediate anchor (`d77374e3…` / `51f436d9…` / 1564 lines, the `43c155e7` revision)
      as **anchor history**, so the change is followable. §10 explicitly does **not** carry the
      **introducing commit SHA** — it defers that to this run's `closeout.md`, because a commit cannot
      record its own SHA. Measured: that `closeout.md` **does not exist at this base**
      (`git cat-file -e d38a1a3f…:<that path>` fails; the parent commits it after this lane), so **no
      value is attributed to it here**. The introducing commit observed directly by this lane is
      `d38a1a3f…` itself — the newest commit touching the design path — whose tree carries the
      authoritative anchor blob.
    - **(d) The coverage clause is partly true.** "which also records every lane/certifier base and
      head SHA" is **true** for the generation-2 *certifier* heads and the `44c33c4b` freeze, and
      **false** for the generation-2 *remediation* head `7be6105d`. Both readings are recorded rather
      than one being chosen: `FC4` §3 adjudicated the clause `SUPPORTED` while `R-A` `S-3` calls it
      false.
    - **(e) Why no full digest is inlined here.** The full design sha256 is deliberately **not**
      written on this surface. The remediation ledger §10 states that `COORDINATOR_STATE.md` carries
      **no** digest and points at that ledger; inlining one would create a second, drift-prone anchor
      home — the **`MB-1` defect class** — and would falsify that clause. Abbreviated forms plus the
      named owning location are used instead, and the surface is re-verified digest-free after this
      edit (`grep -nEo '[0-9a-f]{64}'` → no match, exit 1).
    - **(f) Consequence.** The bullet's own hedge — "the authoritative current controller head is
      whatever `git rev-parse controller/gate0/portfolio-v1` reports at read time" — remains correct
      and is the safe part; its **anchor** and **anchor-location** claims were the defective parts and
      are corrected above. Owner approval must not treat this surface as an attested state: it is a
      candidate awaiting the independent certification pass named in the recovery-frontier bullet.
```

#### Insertion 7 — after original `:59` (new `:170–182`, 13 lines)

Unchanged anchor line (preserved verbatim):

```text
- **State-surface ownership note:** this file was annotated in the reproducibility-recovery turn by the Gate-0 coordinator that also authored the referenced recovery design. `STATE_MAINTENANCE_PROTOCOL.md` §2 reserves global current-state updates for an **independent** reconciliation agent. The annotation is history-preserving (no deletions; verified 41 pre-existing non-empty lines at `425d4b10`, 0 missing). An independent reconciliation pass remains recommended before the design's owner approval is treated as an attested state.
```

Exact added text (byte-identical to `docs/gates/gate0/COORDINATOR_STATE.md` lines 170–182):

```text
  - **State-surface ownership note (2026-09-20, design-remediation final revision) — second entry.**
    This reconciliation was performed by the exclusive-ownership `CANDIDATE_WRITE` lane
    `S2-state-reconciliation` on branch
    `agent/run-20260920-gate0-reproducibility-recovery-design-remediation/S2-state-reconciliation`,
    whose writable set was **exactly two paths** — this file and its own lane memo — and which is
    **not** the author of the referenced recovery design, as `STATE_MAINTENANCE_PROTOCOL.md` §2 and
    the remediated design §14.4 require. The parent **independently verified** the candidate; that
    verification is a review, **not** an independent certification. Honest limit: this surface
    therefore remains **`NOT_CERTIFIED`** as an attested state, because no independent certification
    pass over the remediated revision has occurred, and `OD-1` together with every other owner
    decision remains undecided. History preservation honored: **41** pre-existing non-empty lines at
    `425d4b10` and **59** at this lane's base `d38a1a3f`, **0 missing in either**; insertions only
    (0 deletions); and the surface remains free of any 64-hex digest.
```


### Integrity decision — the surface stays free of any 64-hex digest

The full design sha256 is **not** written on this surface. I followed the prior lane's accepted choice
deliberately, and independently verified the ground for it: the remediation ledger **§10 `:230`** states
that "`COORDINATOR_STATE.md` carries **no** digest; it points at this ledger" — inlining a digest would
falsify that clause and create a second, drift-prone anchor home, i.e. **the `MB-1` defect class,
self-inflicted**. The candidate therefore names the **owning location** (remediation ledger §10) and
gives the values only in **abbreviated** form (`1454b464…`, `60a96dc0…`, `1593` lines), with an explicit
statement that **the full values must be read from the ledger §10**. I did not deviate. Note that
40-hex *git commit/blob* abbreviations and full 40-hex commit SHAs are already the file's established
idiom (e.g. `c0b665d70b…` at `:120`, `e551bec3…` at `:122`); the constraint at issue is the design's
**64-hex sha256**, and no 64-hex appears.

---

## CONTRADICTING EVIDENCE (recorded, not smoothed over)

1. **The v3 ledger's task table directly contradicts a flat "Tasks 1–19 are `DONE`"**
   (`:616` Task 15 `PARTIAL (fail-closed)`, `:619` Task 18 `PLANNED`, `:621` Task 20 `PLANNED`). The
   narrative supersedes those rows and that is now disclosed inline — but the contradiction is real and
   is preserved, not erased.
2. **`COORDINATOR_STATE.md:46` still asserts a superseded Stage-B disposition token**
   (`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`) while its
   parenthetical invariant (no Stage-B `CERTIFIED_CANDIDATE_SHA`) is still true. This was **already**
   annotated at `:47` in the 2026-09-19 pass; I did **not** re-annotate it, and note the omission as
   deliberate rather than missed.
3. **The `run-20260919` recovery ledger `:203` still reads `R1-BLOCKER-1` `FIXED` byte-unchanged.** It
   is superseded **forward** (remediation ledger §10) and by this annotation, **not** by editing the
   historical ledger. A reader of that ledger alone will still see a false `FIXED`.
4. **The remediation ledger §11/§13 name the *rejected* prior lane.** At base, ledger `:256–259` (§11)
   says the state file "was edited **only** by the exclusive-ownership `S-state-reconciliation` lane",
   and §13 (`:265–267`) is an empty `<!-- filled by the closeout pass -->` placeholder; the lane
   registry `:59`/`:118` likewise names `S-state-reconciliation`. Since that lane's candidate was
   **rejected** for a superseded anchor and this lane is the respawn, the ledger's §11 as committed is
   **not an accurate record of the accepted candidate**. The ledger is main-agent-owned and **outside
   my write set**, so I did **not** edit it; I record the discrepancy here so the parent corrects §11/§13
   and the lane registry at closeout. (The parent's working-tree copy of the ledger is already modified
   and untracked in the canonical worktree, so this may be in progress there — `NOT_OBSERVED` from here.)
5. **The coverage clause at `:58` is partly true, not simply false.** "records every lane/certifier base
   and head SHA" holds for the generation-2 *certifier* heads and the `44c33c4b` freeze, and fails for
   the generation-2 *remediation* head `7be6105d`. `FC4` §3 adjudicated it `SUPPORTED`; `R-A` `S-3` calls
   it false. Both readings are recorded in the candidate rather than the convenient one.
6. **The design's literal `PASS` strings coexist with `NOT_CERTIFIED`.** Design §15 `:1572–1583` states
   no `PASS` is claimed for Gate 0, Stage B, the design or any generation. I found no contradiction, but
   the artifact whose certification returned `NOT_CERTIFIED`, so no `PASS` string anywhere may be read as
   a Gate-0 pass.

---

## WHERE THE PRIOR LANE'S DRAFT DID NOT SURVIVE MY OWN VERIFICATION

The prior lane's memo is **not part of my base's ancestry** (`git cat-file -e d38a1a3f:<its path>`
fails; it is committed only on the rejected lane's own branch at `9f17fd04`, whose merge-base with my
base is `43c155e7` — see E-10). I read it as a **checklist, not evidence**, and re-ran every check;
where its claims required correction, that is recorded below.

1. **Every design-anchor value it recorded was bound to the superseded revision.** Its candidate used
   `d77374e3…`/`51f436d9…`/1564 lines and treated `43c155e7` as the frozen remediation head. At my base
   the authoritative values are `1454b464…`/`60a96dc0…`/1593 lines, and the remediation amends at
   `fa172e07` (`d77ac4e5…`, 1580 lines) before `d38a1a3f`. **This is the sole rejection reason**, and it
   is corrected here from my own measurement.
2. **Its statement of the anchor's ownership was incomplete.** It recorded that §10 "does not contain
   the commit SHA and defers it to `closeout.md`" — which I confirm — but it also observed an
   **untracked** `closeout.md` in the canonical worktree and quoted values from it. I do **not**:
   `closeout.md` does not exist at my base, so I attribute **nothing** to it and keep the introducing
   commit SHA = `d38a1a3f…` as **directly observed from git**, explicitly flagged as not ledger-recorded.
3. **Its "design side of MB-2 is closed" framing needs the revision caveat.** That statement was made at
   `43c155e7`, i.e. *before* `fa172e07` removed the self-referential anchor claims (RD-7/E-33). At my
   base the design carries the additional RD-7 correction; the *chain* it states is the same but the
   artifact it describes is the amended one. I re-derived the chain from the **final** design bytes.
4. **Its `MB-1` (c) sub-item asserted one authoritative owner for "blob + sha256 + line count + commit
   SHA".** Ledger §10 `:212` shows the commit SHA is deliberately **excluded** from §10; the honest
   statement is two owners. Carried as such.
5. **Its `S-7` framing is reproduced but re-measured.** I verified the maturity **value** is constant
   across `425d4b10 → d38a1a3f` by direct `grep -m1 '^- Maturity:'` on each revision's blob (all six
   read `M3_SYNTHETIC_READY`), so only the **currency claim** is stale. Its conclusion stands; the
   measurement is mine.
6. **Its `a-note` `NOT_OBSERVED` finding reproduces exactly** (no match in any of six revisions), so I
   kept it — as a reproduced measurement, not a copied conclusion.
7. **Its history-preservation counts reproduce** (41/41 and 59/59, 0 missing) — I re-derived them from
   the base blobs and additionally checked occurrence counts (`shrunk_count=0`), which it did not.
8. **Its candidate is not in my base — and it *is* reachable, so I measured it rather than assuming.**
   The prior lane's work was committed on its own lane branch at
   `9f17fd043eba7a6ef6f0c764a4e1ff4c8345e498` (parent `43c155e7`, subject "docs(gate0): independently
   reconcile the coordinator state surface (MB-1, MB-2, NB-12)"), touching exactly its memo and
   `COORDINATOR_STATE.md`. Its state-surface blob is `c4abbb0d…`, **98 lines / 95 non-empty / 0
   64-hex**. It is **not an ancestor of my base** (`git merge-base --is-ancestor 9f17fd04 d38a1a3f`
   → false; merge-base = `43c155e7`), so it was never integrated. `COORDINATOR_STATE.md` at my base
   `d38a1a3f` is blob `7b1880e5`, the **pristine 62-line** file. My candidate is therefore a fresh,
   independent annotation of the same pristine base, which is why my insertion count differs from the
   prior lane's 36 (mine is 123 lines: this lane splits the anchor
   correction into (a)–(f) and keeps the OD statement exhaustive). See E-10 for the measured bytes.

## NOT_OBSERVED REGISTER

- **`closeout.md` for this run** — does not exist at my base (`git cat-file -e` fails). All values it is
  documented to own (the introducing commit SHA per ledger §10 `:212`) are `NOT_OBSERVED` here; none is
  asserted.
- **The tag `kind: a-note` and its origin** — `NOT_OBSERVED` on this surface (absent from all six
  inspected revisions and from the base file); it exists only in design §13 `E-12` and in `R1`'s memo.
- **Any independent certification of the remediated design revision** — `NOT_OBSERVED`; none exists, and
  this lane could neither create one nor be one.
- **Remote refs "at read time"** — `NOT_OBSERVED` via network: no `git fetch` or other network request
  was performed. All remote statements are read from local refs only.
- **Whether the parent commits `closeout.md`, and its content** — `NOT_OBSERVED` as durable evidence.
- **Content of the untracked `docs/gate0/runs/`** — `NOT_OBSERVED` (not enumerated);
  `git ls-tree -r --name-only d38a1a3f -- docs/gate0/runs` → 0 entries, and no v3 receipt exists at base.
- **`MB-3`…`MB-7` substance** — read only in the final-certification closeout and design §14.3;
  `NOT_OBSERVED` by independent measurement here. My verdicts do not depend on them.
- **The individual claims of the `R-A`…`R-D` lane memos** — `NOT_OBSERVED` beyond the specific rows cited.
- **`docs/project/01_CURRENT_STATE_AND_HANDOFF.md` currency** — `NOT_OBSERVED`; outside this lane's scope
  and write set.
- **Whether plan revision 9 was formally owner-*approved* as distinct from its pre-live scope being
  owner-*authorized*** — `NOT_OBSERVED`; the durable record I found is the scope authorization at v3
  ledger `:339–341`.
- **The rejected prior lane's candidate** — **OBSERVED**, not `NOT_OBSERVED`: it is reachable at
  `9f17fd04` (state blob `c4abbb0d…`, 98 lines), though it is not an ancestor of this lane's base. Its
  *acceptance* by the parent is `NOT_OBSERVED` (the parent rejected it); the rejection reason given to
  this lane is a superseded design anchor, which its committed bytes confirm.

## FINAL VERDICT

**`COMPLETE`.** The two state-surface defects the 2026-09-20 independent final certification returned as
`MB-1` and `MB-2` are corrected on the candidate state surface as **forward annotations**, together with
the `NB-12` state half, the `S-7` maturity-currency qualification, the `S-9` status-token drift
disclosure, and one reproduced `DISCLOSE_ONLY` `NOT_OBSERVED` item. Every anchor value is bound to the
**final** design revision and was measured by this lane at base `d38a1a3f` — design blob `1454b464…`,
sha256 `60a96dc0…`, 1593 lines, with the superseded intermediate (`d77374e3…`/`51f436d9…`/1564 lines)
recorded as history and the introducing-commit value correctly attributed to the ledger/closeout split.
The surface is kept **free of any 64-hex digest**, with the owning location named and the full values
deferred to the remediation ledger §10. **Nothing was deleted** — 123
insertions, 0 deletions; 41/41 (`425d4b10`) and 59/59 (`d38a1a3f`) pre-existing non-empty lines survive,
0 missing. **No owner decision was made and nothing was promoted**; no historical ledger, memo, design,
spec, plan, lane artifact or canonical-main file was edited. The candidate is itself **`NOT_CERTIFIED`**
and awaits the independent certification pass; the parent independently verified it, and that is
disclosed on the surface rather than implied.

**This lane's verdict: `STATE_RECONCILIATION_COMPLETE — MB-1 and MB-2 closed on the state surface
against the FINAL design revision, NB-12 qualified, history-preserving (0 missing lines, insertions
only), digest-free, 0 owner decisions taken.`**
