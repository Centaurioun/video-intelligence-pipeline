# Run ledger — `run-20260920-gate0-reproducibility-recovery-remediation-final-recertification`

**Task:** ONE independent final recertification generation of the **remediated** Gate-0 Stage-B C² v3
reproducibility-recovery design, frozen at
`e241d4ee5018c93a2da1fb69274e842c5aed7ce0`.

**Owner authorization:** certification-only. Authorized: independent review, local evidence
verification, certification memos, certification ledger/closeout documentation. **Not** authorized:
remediation, design edits, implementation, implementation planning, live Stage-B execution,
provider/network activity, model download, dependency installation, entitlement/signing widening,
Gate promotion, protected/archive media. **If a blocker is found: record it and stop. Do not fix it.**

**Controller branch:** `controller/gate0/portfolio-v1`
**Controller worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
**Lane worktree root:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recert-20260920/lanes/`

## 1. Start-of-turn synchronization (`MAIN_AGENT_SYNC_PROTOCOL.md` §3)

| Item | Observed value | Disposition |
|---|---|---|
| Repository root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` | — |
| Current branch | `controller/gate0/portfolio-v1` | — |
| Local `HEAD` at turn start | `e241d4ee5018c93a2da1fb69274e842c5aed7ce0` | — |
| `origin/controller/gate0/portfolio-v1` after `git fetch --prune origin` (fetch exit 0) | `e241d4ee5018c93a2da1fb69274e842c5aed7ce0` | **MATCH** |
| Local `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | — |
| `origin/main` after fetch | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | **MATCH** |
| Pre-existing tracked dirty state | none (`git status --porcelain -uno` empty) | preserved |
| Pre-existing untracked state | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` | preserved, not modified |
| Sync disposition | controller == its remote; canonical `main` == `origin/main` | **SYNCED (start)** |

**No `FINAL_RECERTIFICATION_BLOCKED_BASE_MOVED` condition.** The controller branch had not moved
before this certification began.

**Frozen certification base (immutable object under review):**
`e241d4ee5018c93a2da1fb69274e842c5aed7ce0`. Every certifier lane starts from exactly this SHA.

## 2. Subject of certification (parent-verified at the frozen base)

| Item | Expected | Observed | Result |
|---|---|---|---|
| Design path | `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` | present | **PASS** |
| Design git blob | `1454b4649872905ef49d12191ddfaf6e96d0481d` | `1454b4649872905ef49d12191ddfaf6e96d0481d` | **PASS** |
| Design sha256 | `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` | `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` (worktree and `git show HEAD:`) | **PASS** |
| Design line count | 1593 (remediation ledger §10) | 1593 | **PASS** |
| Design size | — | 162597 bytes | recorded |
| Governing C² spec blob (rev 6) | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | **PASS** |
| Frozen v3 plan blob (rev 9) | `f6b89017f61ffc5dce4e6b1f2fe9929b268353f` | `f6b89017f61ffc5dce4e6b1f2fe9929b268353f` | **PASS** |
| `CANONICAL_CONTRACTS.md` blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | **PASS** |
| Canonical `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | **PASS** |

## 3. Executor model policy (this session)

Declared intent: parent/coordinator `deepseek-flash` / reasoning `high`; **every certifier lane**
`deepseek-flash` / reasoning `high` (certification is an explicitly `high` class under
`AGENTS.md` rule 21 and `SUBAGENT_LANE_PROTOCOL.md` §2). `deepseek-max` is **not** authorized and is
**not** used. Effective values are recorded in §7.

## 4. Lane registry (frozen wave base = `e241d4ee`)

Each lane is `REVIEW_ONLY`: it may write **only** its own memo path
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/lanes/<lane_id>.md`.
No lane may edit the recovery design, `COORDINATOR_STATE.md`, the spec, the plan, runtime code, tests,
schemas, or scripts.

| Lane | Question | Reasoning | Write mode | Branch | Base SHA |
|---|---|---|---|---|---|
| `RC1-authority-provenance-owner-decision` | Do MB-1, MB-2, MB-3, MB-6, MB-7 close — authority, provenance, integrity anchor, OD-1(a)/(b) and A16 semantics? | high | REVIEW_ONLY | `agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC1-authority-provenance-owner-decision` | `e241d4ee` |
| `RC2-evidence-lifecycle-reproducibility` | Do MB-4, MB-5 and the related RD findings close — is the normative capture→`S`→build→C7c→`E`→C12 lifecycle executable and non-launderable? | high | REVIEW_ONLY | `agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC2-evidence-lifecycle-reproducibility` | `e241d4ee` |
| `RC3-security-adversarial-nonweakening` | Can the remediated design be attacked — laundering, entitlement widening, OD-1(a)+OD-3/M1, caller-authored truth, V1/V2 overclaim? | high | REVIEW_ONLY | `agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC3-security-adversarial-nonweakening` | `e241d4ee` |
| `RC4-state-review-completeness` | Is the state surface reconciled, the remediation chronology correct, and is every MB/NB/O/RD item genuinely closed or genuinely non-material? | high | REVIEW_ONLY | `agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC4-state-review-completeness` | `e241d4ee` |

## 5. Allowed writes for this turn

The parent may write only, on `controller/gate0/portfolio-v1`:

- this run ledger;
- `lanes/RC1-*.md`, `lanes/RC2-*.md`, `lanes/RC3-*.md`, `lanes/RC4-*.md` (lane-owned, integrated
  byte-identically by the parent);
- a final recertification closeout.

**Not modified by this turn:** the design under review, `COORDINATOR_STATE.md`, the C² spec, the v3
plan, runtime code (`src/`, `scripts/`, `tests/`, `schemas/`, `macos/`), canonical `main`.

<!-- MAIN-AGENT SECTION: lane verification, parent independent verification, deterministic regression
     checks, final disposition and closeout are appended below as the run progresses. Child lanes must
     not edit this file. -->

## 6. PARENT INDEPENDENT VERIFICATION (owner instruction §7 + §8)

All checks below were run by the parent in the canonical controller worktree at the frozen base, except
where the frozen base is used explicitly as the git revision argument. No lane report was trusted for
any of them.

### 6.1 Frozen identity and unchanged surfaces

| Check | Command | Observed | Result |
|---|---|---|---|
| Controller frozen SHA | `git rev-parse HEAD` / `origin/controller/gate0/portfolio-v1` after `git fetch --prune origin` (exit 0) | both `e241d4ee5018c93a2da1fb69274e842c5aed7ce0` | **PASS** |
| Canonical `main` | `git rev-parse main origin/main` | both `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | **PASS** |
| Design blob | `git rev-parse e241d4ee:<design>` | `1454b4649872905ef49d12191ddfaf6e96d0481d` | **PASS** |
| Design sha256 | `shasum -a 256 <design>` and `git show e241d4ee:<design> \| shasum -a 256` | both `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` | **PASS** |
| Design line count | `wc -l <design>` | 1593 (162597 bytes) | **PASS** |
| Design bytes introduced at, and never amended after, one commit | `git log 9c3fea78..e241d4ee -- <design>`; blob per commit | `43c155e7`→`d77374e3` (1564), `fa172e07`→`d77ac4e5` (1580), `d38a1a3f`→`1454b464` (1593); `e241d4ee`→`1454b464` | **PASS** |
| Integrity anchor — ledger §10 content | remediated `ledger.md` §10 read in full | records blob `1454b464…`, sha256 `60a96dc0…`, 1593 lines, predecessor `de0e1eba…`/`6878197d…`/932, and anchor history `d77374e3…`/`51f436d9…`/1564 | **PASS** |
| Integrity anchor — introducing commit recorded in the closeout | `git log --diff-filter=A -- <remediation closeout>` | `73cb037fded2e16fb7294b5c440966fbd1ec23fd`, exactly the SHA the closeout and ledger §12 record | **PASS** |
| Integrity anchor — declared committing commit corrected | `git rev-parse d38a1a3f:<design>` vs the value carried by `e241d4ee` | identical → the design was not amended after `d38a1a3f` | **PASS** |
| Non-circularity | `git grep -n '60a96dc0\|1454b464' e241d4ee -- <design>` | no match — the design asserts **no** self-hash. Only 64-hex string in the design is the baseline `c6e5d058…` (4 lines) | **PASS** |
| No commit claims its own SHA | design §5.7.2 general rule; ledger §10 defers its own commit SHA to the closeout; closeout defers its own SHA to the ledger §12 | consistent, no self-referential anchor | **PASS** |
| Governing C² spec blob | `git rev-parse e241d4ee:<spec>` | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | **PASS** |
| Frozen v3 plan blob (rev 9) | `git rev-parse e241d4ee:<plan>` | `f6b89017f61ffc5dce4e6b1f2fe9929b268353f` | **PASS** |
| `CANONICAL_CONTRACTS.md` | `git rev-parse e241d4ee:<contracts>` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | **PASS** |
| Runtime / source / tests / schemas / scripts / macOS diff **empty** | `git diff --name-only 9c3fea78 e241d4ee -- src/ scripts/ tests/ schemas/ macos/` | empty | **PASS** |
| Spec / plan / contracts diff **empty** | `git diff --name-only 9c3fea78 e241d4ee -- docs/superpowers/specs/ docs/superpowers/plans/ docs/architecture/CANONICAL_CONTRACTS.md` | empty | **PASS** |
| Historical ledgers unchanged | `git diff --name-only 9c3fea78 e241d4ee -- docs/agent-runs/run-20260915-… docs/agent-runs/run-20260919-… docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/` | empty | **PASS** |
| Complete changed-path set of remediation generation 3 | `git diff --name-only 9c3fea78 e241d4ee` | exactly 10 paths: the design, the remediation `ledger.md`+`closeout.md`+6 lane memos, and `docs/gates/gate0/COORDINATOR_STATE.md` — **docs only** | **PASS** |

### 6.2 No live artifact, no promotion, no candidate

| Check | Command | Observed | Result |
|---|---|---|---|
| No v3 live-run receipt at any commit | `git log --all --diff-filter=A -- docs/gate0/macos-stage-b-c2-v3-receipt.md`; `git cat-file -e e241d4ee:<that path>` | never created; absent | **PASS** |
| No tracked `docs/gate0/runs/` | `git ls-tree -r --name-only e241d4ee -- docs/gate0/runs` | empty | **PASS** |
| Probe hard-disabled in code | `git grep -n live_v3_probe_executed e241d4ee -- src/ scripts/` | `scripts/stage-b-signed-controller.py:680: "live_v3_probe_executed": False` | **PASS** |
| No Stage-B `CERTIFIED_CANDIDATE_SHA` | repo-wide grep; the only 40-hex `CERTIFIED_CANDIDATE_SHA` value is `ce42cdc8…` inside the unrelated `run-20260912-issue13-residual` ledger (T00–T11 synthetic scope), not Stage B | does not exist for Stage B | **PASS** |
| No Gate promotion | spec §51 (`:1775–1787`): "No Stage-B `CERTIFIED_CANDIDATE_SHA` currently exists", Stage B `NEEDS_WORK`, `C12 = NOT_OBSERVED`, "no Gate promotion is implied or granted"; `COORDINATOR_STATE.md` maturity `M3_SYNTHETIC_READY`, no promotion | **PASS** |
| State surface digest-free | `grep -nEo '[0-9a-f]{64}' docs/gates/gate0/COORDINATOR_STATE.md` | no match (exit 1) | **PASS** |
| All nine owner decisions undecided | design OD-1…OD-9 headings present; grep for decision-taken language returns no match | all nine present and typed, none decided | **PASS** |
| All expected remediation evidence present | `ls` of the remediation run; `git ls-tree` of the three run lane dirs | remediation closeout + ledger + 6 memos (R-A…R-D, S, S2); final-certification closeout + ledger + FC1…FC4; run-20260919 ledger + parent-verification + **12** memos | **PASS** |

### 6.3 Independent re-measurement of the design's decisive factual claims

Measured locally by the parent (read-only, no network) on the still-present bundle and scratch files:

| Claim in the design | Parent measurement | Result |
|---|---|---|
| `codesign -d --entitlements :-` on the signed bundle, **stdout only** = the baseline literal | 768 bytes, `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` | **CONFIRMED** |
| renderer output `.stage-b-build/StageBSandboxRunner.entitlements` = `3a2c93d0…`, 803 bytes | 803 bytes, `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1` | **CONFIRMED** |
| NB-16: stderr-merged extraction = 994 bytes / `6bcc75cc…`; build script's `-dvvv … 2>&1` file = 1861 bytes | 994 bytes / `6bcc75cc2a0336a9ce3c4cd664d2f671249e8965eeda87b1c5e175d11d01dad7`; `codesign-entitlements.txt` = 1861 bytes | **CONFIRMED** |
| parsed(A3) == parsed(A2); raw bytes differ | `plistlib.loads` of both → `parsed_equal: True`; 803 ≠ 768 bytes | **CONFIRMED** |
| keys exactly the §5.6 three-key set; **4** read-only + **1** read-write; no network key | keys = {app-sandbox, …read-only, …read-write}; read-only = 4 (`worktree/`, `worktree/src/`, `mpg123 1.33.7/lib/`, `zstd 1.5.7_1/lib/`); read-write = 1 (`…/.stage-b-build/output/`); network keys = [] | **CONFIRMED** |
| Structural serialization proof (no `plistlib` output can equal the baseline) | codesign: single-line XML, `https://` DOCTYPE, no tabs; plistlib: multi-line, `http://` DOCTYPE, tab-indented | **CONFIRMED** |
| `stage-b-build-app.sh` behaviour the design's C7a/C7c and RD-1 rest on | `:2` `set -euo pipefail` (no `set -C`); `:3` `ROOT` from script dir; `:4` default `$ROOT/.stage-b-build`; `:7`/`:8` defaults; `:11`/`:12` use `${STAGE_B_OUTPUT_ROOT:-$BUILD_ROOT/output}`; `:19` signs `$ENTITLEMENTS`; `:21` `-dvvv … 2>&1`; no write under `docs/gate0/**` | **CONFIRMED** |
| Renderer effective/unread field split | `stage-b-render-entitlements.py:15–20`: 8 `roots.*` keys + `tool_dependency_roots` + `python_dependency_roots`, falsy filtered at `:18`; `:24` falls back to `roots.output`; `:26` `write_bytes` | **CONFIRMED** |
| Host shape backing the §5.4 step-6 controls (NB-4/E-22) | real `host-discovery.json`: `python_dependency_roots = []`, `tool_dependency_roots` = 2 entries, `roots.model = None`, `signing`/`tools`/`schema_version`/`status` present and unread by `render()` | **CONFIRMED** |
| v2-receipt provenance chain (OD-1(a) primary basis, MB-3) | `macos-stage-b-c2-v2-receipt.md:54–59` records exactly `/usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app > .stage-b-build/StageBSandboxRunner.entitlements 2>/dev/null`; `:75` `--entitlement-inventory` = that path; `:117` `entitlement_inventory_digest = c6e5d058…` | **CONFIRMED** — and the receipt's own command is **stdout-only**, exactly A3's specified byte stream |
| Plan baseline-row history (MB-3 corrected account) | blob `1dab3402` (rev 1): **0** occurrences of `c6e5d058`; `df03980d` (rev 2) and `67c0cbf1` (rev 3): **two** rows — the qualified *rendered* row and a separate *codesign-extraction* row annotated "(identical to the rendered policy)"; `ea4b660b` (rev 4) and revs 5–9: **one** unqualified row, no extraction row; rev 9 = `f6b89017` → row at `:40` | **CONFIRMED — the design's corrected §2.4/E-5 account is accurate** |
| plan `:11` is the Spec line, not plan authorization (NB-11); plan `:71` carries the dangling "(Task 3 step 7)" (D-4) | `:11` = "**Spec:** revision 6, FINAL-OWNER-APPROVED…"; `:40` = the baseline row; `:71` = "…**byte-identical** (Task 3 step 7)" | **CONFIRMED** |
| V1 has no host surface; allowlist closure unimplemented (R9/R12/NB-7) | `verify-stage-b-sandbox.py:438–454` is a hard `NEEDS_WORK` / `V3_CERTIFICATION_WALK_NOT_YET_WIRED` stub; verifier CLI args have **no** app/bundle argument; `derive_stage_b_v3_verdict` (def `macos_stage_b_verdict.py:1558`) has **no** production caller (tests only); `ENTITLEMENT_ALLOWLIST_VIOLATION` occurs **nowhere** in `src/` or `scripts/`; the implemented check is the **four-key denylist** (`DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS`) with membership-based failure | **CONFIRMED** |
| Certification chronology (header, §1, §12, §15) | run-20260919 ledger: gen-1 frozen `958fc4f6` → C1 `NOT_CERTIFIED`, C2 `CERTIFIED_WITH_COMMENTS`, C3 `NOT_CERTIFIED`; gen-2 frozen `44c33c4b` → R1/R2/R3 all `NOT_CERTIFIED`; gen-2 remediation → `7be6105d`, never certified (`:214–227`); final certification of `7be6105d` → `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`; recovery ledger `:203` declares `R1-BLOCKER-1` `FIXED` | **CONFIRMED — every SHA and verdict matches; no failed certification is described as passed or survived** |
| `PASS` accounting (RD-6) | 12 lines contain the literal `PASS`; every one falls in §15's three declared roles (negative statements, quotations of other artifacts' results, the accounting paragraph + its RD-6 row) | **CONFIRMED** |
| Every disposition row exists | one explicit disposition row for each of MB-1…MB-7, NB-1…NB-15, O-1…O-8, RD-1…RD-7 in the design | **CONFIRMED** |

### 6.4 Parent-observed residual observations (candidates for the non-blocking list)

Recorded here because the parent found them by direct reading; lane verdicts are reconciled in §8.

1. **§5.2's "binding invariant" prose is still inaccurate (residual of NB-3).** §5.2 states "Every
   failure code in the §8 table is bound to **exactly one** canonical stage above". Measured from the
   design's own tables: `MANIFEST_INCOMPLETE` is bound to **C2 and C4** in §8 (and appears in both
   §5.2 rows); `RENDER_INPUT_NOT_FROZEN` → C6 + re-asserted C7a/C7c; `SIGNING_ENTITLEMENTS_NOT_FROZEN`
   → C7a + re-asserted C7c; `SIGNING_IDENTITY_DRIFT` → "C9, A9" (A9 is an artifact, not a step). The
   carve-out also lists `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` as "not bound to a §5.2 step" while
   §8 binds it to **C7c**, and the V1/V2 rows are the only ones that literally self-declare
   non-step-binding. The authoritative §8 table itself is explicit and correct; no predicate changes.
   The remediation ledger §9's companion claim ("no code is bound to more than one canonical stage")
   is likewise contradicted by the design's own §8 row for `MANIFEST_INCOMPLETE`.
2. **§5.5 mode 2 still requires an owner-visible delta unconditionally.** §5.5 admits generation A's
   baseline digest in "a field explicitly named for non-satisfaction … which must additionally carry
   the owner-visible delta record", and makes "any occurrence without the delta record" inadmissible.
   Under **OD-1(a)** there is no supersession and therefore no delta, yet §5.3's A12 row requires that
   field unconditionally and does not require a delta. §5.3 and §5.5 therefore disagree about A12's
   content under OD-1(a). A12 is explicitly **non-load-bearing** and is consumed by no predicate, so
   the failure direction is conservative (suppressing an A12 record), not weakening.
3. **A16 is committed in `S` but is not in the C7c post-check set.** §5.7.2 commits A16(pre-build) in
   `S`; the anchored set is {A1, A2, A7, A14, A15, A17} and C7c's post-check set matches it exactly.
   `BASELINE_ANCHOR_NOT_APPLIED` consumes A16's *content* but never compares A16's pre-build portion
   against `S`. A post-build rewrite of A16's pre-build discriminator is therefore not detected by
   `FROZEN_EVIDENCE_MUTATED_BY_BUILD`. The design does **not** claim A16 is anchored, and the branch
   choice (`od_1_reading`) is producer-selectable pre-build in any case, so this is an auditability
   gap rather than a new weakening capability — recorded for the owner, not asserted as a blocker.
4. **Design header `:21` reads "in remediation"** in the generation-3 row while §15 states
   `…_REMEDIATION_READY_FOR_RECERTIFICATION`. The header row describes the generation as of the
   design's own (pre-closeout) commit, which is the only commit that can carry the authoritative
   anchor; the two are not contradictory in substance.

None of the four is a security-predicate weakening or an unexecutable lifecycle step on the evidence
measured. Their materiality is re-judged in §8 after the lane verdicts.
