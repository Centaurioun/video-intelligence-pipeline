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

## 7. Lane registry, preflight verification and dispositions

All four lanes were spawned in one wave from the frozen base `e241d4ee…` with `REVIEW_ONLY` write
authority limited to their own memo path, `deepseek-flash` / reasoning `high` declared, and no nested
delegation. **Two of the four lanes committed their memo to a WRONG run namespace and were rejected on
process grounds; both were respawned.** Full evidence below.

| Lane | Branch | Base | Head | Observed memo path | Verdict | Disposition |
|---|---|---|---|---|---|---|
| `RC1-authority-provenance-owner-decision` | `agent/<run>/RC1-authority-provenance-owner-decision` | `e241d4ee` | `79171eeb9b0f1ddda391d0119b1c291699340889` | **`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-certification/lanes/RC1-…md`** — WRONG namespace | `CERTIFIED` (as reported) | **REJECTED — write-scope violation.** Memo preserved in its lane commit; not integrated |
| `RC2-evidence-lifecycle-reproducibility` | `agent/<run>/RC2-evidence-lifecycle-reproducibility` | `e241d4ee` | `500201735c62925a71bb38602d0448ea61c7a74b` | `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/lanes/RC2-…md` | `NOT_CERTIFIED` | **INTEGRATED** (byte-identical: lane blob `36c63f81…` == canonical blob `36c63f81…`) |
| `RC3-security-adversarial-nonweakening` | `agent/<run>/RC3-security-adversarial-nonweakening` | `e241d4ee` | `9d46d73baf7b1088e37f929882db3b71e14556e9` | **`…-remediation-final-certification/lanes/RC3-…md`** — WRONG namespace | `NOT_CERTIFIED` (as reported) | **REJECTED — write-scope violation.** Memo preserved in its lane commit; not integrated |
| `RC4-state-review-completeness` | `agent/<run>/RC4-state-review-completeness` | `e241d4ee` | `f1d6b6d4589e02da8c69760aab74e13e3b973839` | `docs/agent-runs/<run>/lanes/RC4-…md` (correct `…remediation-final-recertification`) | `STATE_AND_REMEDIATION_NOT_CERTIFIED` | **INTEGRATED** (byte-identical: lane blob `d6a97209…` == canonical blob `d6a97209…`) |
| `RC1R-authority-provenance-owner-decision` | `agent/<run>/RC1R-authority-provenance-owner-decision` | `e241d4ee` | see §9 | correct namespace | see §9 | see §9 |
| `RC3R-security-adversarial-nonweakening` | `agent/<run>/RC3R-security-adversarial-nonweakening` | `e241d4ee` | see §9 | correct namespace | see §9 | see §9 |

### 7.1 Preflight verification performed by the parent (per lane)

For every lane the parent ran, in the lane worktree: `git rev-parse --abbrev-ref HEAD`;
`git rev-parse HEAD`; `git rev-parse HEAD^`; `git diff --name-only e241d4ee HEAD`; and
`git status --porcelain --untracked-files=all`.

| Lane | Branch correct | `HEAD^` == `e241d4ee` | Untracked outside pre-existing | Changed paths |
|---|---|---|---|---|
| RC1 | yes | yes | none | **exactly one path — but the wrong run namespace** |
| RC2 | yes | yes | none | exactly its own memo path in the assigned namespace |
| RC3 | yes | yes | none | **exactly one path — but the wrong run namespace** |
| RC4 | yes | yes | none | exactly its own memo path in the assigned namespace |

### 7.2 Write-scope violations (run-process defects, not design blockers)

The assigned run id is
`run-20260920-gate0-reproducibility-recovery-remediation-final-recertification`. Two lanes instead
created and wrote under
`run-20260920-gate0-reproducibility-recovery-remediation-final-certification` — a **different**
directory that exists at no commit at the frozen base and that collides with neither the failed
2026-09-20 final-certification run (`run-20260920-gate0-reproducibility-recovery-final-certification`)
nor this run. Both lanes therefore wrote outside their declared `allowed_write_paths`.

- `SUBAGENT_LANE_PROTOCOL.md` §4.1: "Any unknown tracked or untracked path is a hard
  `PREFLIGHT_BLOCKED`/`REJECTED` condition; it must not be silently staged, deleted, or widened."
- Both lanes are recorded `REJECTED` (process), `COMPLETED_INACTIVE`, never reused.
- Their evidence is **preserved** (not deleted) and its identity is recorded here:

| Rejected lane | Head | Wrong memo path committed | Memo blob | Memo sha256 | Lines |
|---|---|---|---|---|---|
| RC1 | `79171eeb9b0f1ddda391d0119b1c291699340889` | `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-certification/lanes/RC1-authority-provenance-owner-decision.md` | `56f18841792a056303e95c933297232214c35c35` | `ef4aa8554bdec91ccb1a9566d24bac1c071588efc484334d2cbcb54e91224327` | 545 |
| RC3 | `9d46d73baf7b1088e37f929882db3b71e14556e9` | `…-remediation-final-certification/lanes/RC3-security-adversarial-nonweakening.md` | `a6389c2da96c1d518e986028b21c9e6e05b3d829` | `763cfc1c7036fc7a45a868046388c926ce15ae77370b52c9c58881634ed821dd` | 553 |

- The wrong-namespace directory **does not exist in the canonical controller worktree** and was never
  staged or committed there (`test -d` → absent; the empty file created by the parent's first
  integration attempt was immediately removed and is not in any commit). No spurious run namespace is
  introduced into the repository.
- Because the two verdicts could not be accepted as integrated lane memos, both scopes were respawned
  as fresh, path-corrected `high` lanes (`RC1R`, `RC3R`) from the same frozen base, each with an
  explicit write-scope gate. This is a lane respawn inside the authorized wave, **not** a new
  remediation generation.

### 7.3 Parent independent verification of the reported material blockers

Each blocker below was re-derived by the parent from the design text and, where applicable, from the
repository, **without** relying on the lane's report. Line numbers are the design's lines at the
frozen base (1593-line revision, blob `1454b464…`).

**RC2-BLK-1 — the A14 ↔ A17 digest cycle makes the pre-build anchor commit `S` uncreatable
(CONFIRMED, MATERIAL).**
- `:472` (A14): "the digest of every artifact that exists at the pre-build freeze (A1, A2, A4, A5, A6,
  A7, A8, A9, A12(open), A15, A16(pre-build), **A17**)" and "its own digest is recorded in A17".
- `:475` (A17): "the digests of **A1, A2, A7, A14, A15**, as read from the commit object `S`".
- `:416` / `:691–695` (C7b): A14 **and** A17 are among the artifacts committed together as the single
  pre-build anchor commit `S`; `:692` restates the anchored set and `:694–695` requires re-reading
  every anchor from `S` and failing `PREBUILD_ANCHOR_NOT_FROZEN` otherwise.
- Parent search for any acyclicity/exclusion text (`grep -nE "exclud|acyclic|circular|mutual|other
  than A17|except A17|A17 is not|not in A14|A14 is not"`) found **no** exclusion rule.
- Therefore A14's bytes depend on A17's final bytes and A17's bytes depend on A14's final bytes, with
  no fixed point available; `S` cannot be created; C7b's own guard makes C9 unreachable. This is the
  **MB-1 / RD-7 unsatisfiability class** recurring on the artifact pair that carries MB-5's entire
  delivered mechanism. **MB-5 is NOT closed.**
- The design's own "coverage audit" (`:501–504`) and §14.3's MB-5 row (`:1447`) both assert the
  artifact chain and anchor set are complete and non-circular; neither mentions the A14→A17 edge.

**RC2-BLK-2 — a pre-build manifest that is re-verified after A16 is rewritten (CONFIRMED, MATERIAL).**
- A14's list (`:472`) includes **A16(pre-build)** and **A12(open)**, and A14 is described as
  "verifiable with `shasum -c`".
- `:498` (A16 lifecycle row) gives A16 the creating stages "C7b (pre-build portion), **C7c**
  (result/delta)" and the design's fail-closed rule at `:748` requires A16 to carry `b1_result`; §8
  `:1001` binds `BASELINE_ANCHOR_NOT_APPLIED` to "**C7c** (post-sign; record A16)".
- Execution order (`:426–428`) is `… C9b → C7c → C10 …`, and §5.4 step 1 (`:512`) — part of C10 —
  requires "Verify `MANIFEST.sha256`".
- Hence on a correct run A16's bytes differ from its A14 entry before C10, so the manifest check
  cannot pass at the stage that requires it: the **MB-4 class** (a check bound to a stage at which it
  cannot hold) reappears at C10. A12(open)→A12(final) at C11 (`:494`) is a second, latent instance of
  the same defect. The non-anchored A14 entries A4/A5/A6/A8/A9 lose their only check.

**RC3-B1 — the B1 bypass discriminator is producer-authored and bound by nothing (CONFIRMED,
MATERIAL).**
- `:828` keys the fail-closed rule on "the recorded `od_1_reading` in A16"; `:748` satisfies
  `BASELINE_ANCHOR_NOT_APPLIED` when the reading is `(b)` **and** A16 carries a complete supersession
  record.
- Parent measurement: `baseline_predicate_binding` occurs **once** in the design (`:475`, A17's
  definition) and `a17_anchor_ref` occurs **once** (`:474`, A16's definition); **neither has any
  consumer** at any step or predicate.
- `:1014` (V2) is explicitly "declared but not step-bound"; `:962` places V2's implementation in
  **Tier 1**; §6's Tier-0 protection statement (`:931–935`) enumerates C7a/C7c, C9's denylist and B1
  but does **not** disclose that V2 is unfireable; OD-6's owner-visible consequence list (`:1157–1161`,
  O-8) names only D-2 and the allowlist closure.
- Abuse path: record `od_1_reading = "b"` with a fabricated `owner_authorization_ref` and delta, sign
  the measured 8-entry form, satisfy C7c's supersession branch → B1 never evaluated, no code fires.
  By the design's own words (`:818–821`) B1 is the **only** baseline-relative anti-widening detector.
- The specific MB-6 reading ("OD-1(a) + OD-3/M1 read as authority to drop B1") **is** closed, so MB-6
  is **PARTIALLY** closed, not closed.

**RC3-B2 — A16 is committed in `S` but is not anchor-verified (CONFIRMED, MATERIAL as the laundering
mechanism for RC3-B1).**
- C7b's commit list (`:416`, `:691–692`) includes `A16(pre-build)`; the anchored set (`:692`) is
  "A1, A2, A7, A14, A15 — and A17 itself"; C7c's table (`:743`) checks exactly that set; §5.4 step 1
  (`:512–515`) likewise.
- No step compares A16's working-tree bytes to `git cat-file -p S:<A16>`. A post-build rewrite of
  A16's `od_1_reading`/disposition from `(a)` to `(b)` is therefore undetected, while `S` (the frozen
  substantive candidate) still records `(a)` — so RC3-B1's election is not merely available but
  unlaunderable-by-detection.
- §8 `:999`'s `FROZEN_EVIDENCE_MUTATED_BY_BUILD` row says the original overwrite defect "**and** the
  post-build-rewrite path, both caught"; that sentence is scoped to "an anchored artifact (A1, A2, A7,
  A14, A15 or A17)", so it is not literally false, but a reader reasonably reads it as covering the
  pre-build freeze — and the one load-bearing artifact committed in `S` that selects the baseline
  predicate is outside it.
- The parent had independently recorded this gap in §6.4 item 3 as an auditability observation before
  reading RC3; in combination with RC3-B1 it is material.

**RC4-B1 — a reported final-certification lane comment has no disposition, while two surfaces claim
none is missing (CONFIRMED, MATERIAL).**
- `FC2-reproducibility-evidence.md:435–438` raises **N-12 (identity-code ambiguity)**: "§5.5 `:408–409`
  defines `GENERATION_NAMESPACE_REUSE`; §5.2 uses `GENERATION_IDENTITY_ALREADY_EXISTS` at C1 and
  `GENERATION_IDENTITY_COLLISION` at C11, which §8 `:640` then groups. Three codes, two concepts, and
  `GENERATION_IDENTITY_COLLISION` is never defined."
- Parent measurement: `grep -rn "N-12" docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/`
  → **no output**; `GENERATION_IDENTITY_COLLISION` occurs in the design only at `:422` (C11) and
  `:1010` (§8) and is defined nowhere, while `GENERATION_NAMESPACE_REUSE` is now defined at §5.5.
- This falsifies design §14.3 `:1482–1483` ("They are dispositioned here so that no reported finding is
  left without a disposition") and the remediation closeout §1 (`:21`) claim that every omitted comment
  "has a recorded disposition". The remediation's own completeness check (ledger §9 `:182`, closeout §9
  `:168`) is a literal-ID grep and cannot detect a never-numbered lane comment. Same defect class as
  MB-1/MB-2 (a formal record asserting completeness it does not have).

**RC4-B2 — `NB-3` is not genuinely closed, and a recorded deterministic check is a false `PASS`
(CONFIRMED, MATERIAL (narrow)).**
- §5.2 `:444–445` still states "Every failure code in the §8 table is bound to **exactly one** canonical
  stage above". Parent mechanical extraction of §8 (`:988–1014`) gives
  `MANIFEST_INCOMPLETE → C2, C4` (and the §5.2 table itself lists `MANIFEST_INCOMPLETE` at both C2 and
  C4 rows); `RENDER_INPUT_NOT_FROZEN → C6 + re-asserted C7a/C7c`;
  `SIGNING_ENTITLEMENTS_NOT_FROZEN → C7a + re-asserted C7c`; `SIGNING_IDENTITY_DRIFT → "C9, A9"` (A9 is
  an artifact, not a stage). The same sentence's carve-out calls
  `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` "not bound to a §5.2 step" although §8 binds it to
  **C7c**, and only the V1/V2 rows literally self-declare non-step-binding; §13 E-21 (`:1357`) repeats
  "every other code is bound to exactly one canonical stage".
- Remediation ledger §9 (`:188`) records this mechanical binding check as "**PASS** — … and no code is
  bound to more than one canonical stage". That `PASS` is contradicted by the design's own tables.
- Materiality is narrow: the authoritative §8 table is explicit and no predicate changes, but a
  verification record asserts a check passed that did not — the MB-1 "condition certified as closed
  that remains open" class.

### 7.4 What the parent independently CONFIRMED as sound

Reproduced by the parent (§6) and by at least one lane: the baseline/`codesign` identity pair and the
structural serialization proof; the 3-key allowlist, 4 read-only + 1 read-write, no network key; the
build-script and renderer claims that C7a/C7c/RD-1 rest on; the host shape behind §5.4 step 6; the v2
receipt provenance chain; the plan revision history; V1's absent host surface and the unimplemented
allowlist closure; the certification chronology; the non-circular integrity anchor; the frozen-surface
diffs; and all formal-state invariants. **No security predicate was relaxed by the remediation, and no
failed certification is described as passed or survived.**

## 8. Final lane verdicts

| Lane | Head | Memo blob | Verdict |
|---|---|---|---|
| `RC1R-authority-provenance-owner-decision` | `99661816de0cbd3bcbe7d01599912c7056ce9cc9` | `b2dff935dbc1629c418496d2660fb1327f04fe6b` | **`NOT_CERTIFIED`** |
| `RC2-evidence-lifecycle-reproducibility` | `500201735c62925a71bb38602d0448ea61c7a74b` | `36c63f8119c3a601b37352e0e2ff294b5ea683cc` | **`NOT_CERTIFIED`** |
| `RC3R-security-adversarial-nonweakening` | `447822d3b728630ba6379ac1882c40e96a74a169` | `cd9eb8d296f11bd6bb5e7b90e7be4dfc546fefbe` | **`NOT_CERTIFIED`** |
| `RC4-state-review-completeness` | `f1d6b6d4589e02da8c69760aab74e13e3b973839` | `d6a97209fc0a18bc25a93734a1208d867640ec34` | **`STATE_AND_REMEDIATION_NOT_CERTIFIED`** |
| `RC1` (rejected) | `79171eeb9b0f1ddda391d0119b1c291699340889` | `56f18841792a056303e95c933297232214c35c35` (wrong namespace) | `CERTIFIED` as reported — **REJECTED on process grounds** |
| `RC3` (rejected) | `9d46d73baf7b1088e37f929882db3b71e14556e9` | `a6389c2da96c1d518e986028b21c9e6e05b3d829` (wrong namespace) | `NOT_CERTIFIED` as reported — **REJECTED on process grounds** |

**Three independent lanes (RC1R, RC2, RC3R) converged on two coupled material defects, and the parent
reproduced both from the design text without relying on any of them.** RC4 independently found a third
material class (an undispositioned reported finding plus a false recorded `PASS`). No majority vote was
taken; each blocker was re-derived by the parent in §7.3.

### 8.1 Union of justified material blockers (parent-verified)

1. **MC-1 — the pre-build anchor commit `S` is uncreatable: A14 and A17 form a mutual digest cycle.**
   Design `:472` (A14 list includes A17; A14's own digest is in A17) and `:475` (A17 records A14's
   digest), with both committed together in `S` (`:416`, `:691–695`). No acyclicity or exclusion rule
   exists anywhere in the design (parent grep). Raised independently by RC1R (N-1) and RC2
   (RC2-BLK-1). **Class: MB-1/RD-7 unsatisfiability, recurring on MB-5's delivered mechanism.
   ⇒ MB-5 NOT CLOSED.**
2. **MC-2 — A14 is re-verified at C10 after A16 has been rewritten at C7c.**
   A14 (`:472`) lists A16(pre-build) and calls itself `shasum -c`-verifiable; A16 is rewritten at C7c
   (`:498`, `:748`, `:1001`) which precedes C10 (`:426–428`); §5.4 step 1 (`:512`) requires verifying
   the manifest. **Class: MB-4 (a check bound to a stage where it cannot hold), reintroduced.
   A12(open)→A12(final) at C11 is a latent second instance.** Raised by RC2 (RC2-BLK-2).
3. **MC-3 — B1's branch selector is producer-authored and bound by nothing, and its carrier A16 is not
   anchor-verified.** `od_1_reading` (`:474`, `:828`, `:748`) has no external binding;
   `baseline_predicate_binding` (`:475`) and `a17_anchor_ref` (`:474`) each occur exactly once and are
   consumed nowhere (parent-measured); V2 is "declared but not step-bound" (`:1014`) and Tier 1
   (`:962`); A16 is committed in `S` (`:416`, `:713`) but excluded from the anchored set (`:692`) and
   from C7c's re-check set (`:420`, `:743`, `:512–515`). Abuse: elect `od_1_reading = "b"` with a
   fabricated owner reference, or rewrite A16 from `(a)` to `(b)` between C7b and C7c — either way B1 is
   never evaluated, no code fires, and a widened generation B can be described as reproducible and
   non-widened. Raised independently by RC1R (N-2), RC3R (both blockers) and previously recorded by the
   parent as observations 3 in §6.4. **Class: MB-6 (the security outcome MB-6 exists to prevent is
   still reachable). ⇒ MB-6 PARTIALLY CLOSED, not closed.**
4. **MC-4 — a reported final-certification lane comment has no disposition, while two surfaces assert
   completeness.** `FC2 N-12` (`FC2-reproducibility-evidence.md:435–438`) is nowhere dispositioned
   (parent grep over the whole remediation run → no output); `GENERATION_IDENTITY_COLLISION` remains
   undefined. This falsifies design §14.3 `:1482–1483` and remediation closeout §1 `:21`. **Class:
   MB-1/MB-2 (a formal record asserting completeness it does not have).** Raised by RC4 (blocker 1).
5. **MC-5 — `NB-3` is not genuinely closed and a recorded deterministic check is a false `PASS`.**
   §5.2 `:444–445`'s "exactly one canonical stage" claim is contradicted by the design's own tables
   (`MANIFEST_INCOMPLETE → C2, C4`; the B1 carve-out mis-describes its own §8 binding), and remediation
   ledger §9 `:188` records that check as `PASS`. **Class: MB-1 (a condition certified as closed that
   remains open).** Raised by RC4 (blocker 2); independently found by the parent as §6.4 item 1.

### 8.2 Closure summary against the prior finding sets

| Set | Result |
|---|---|
| `MB-1` | **CLOSED** (the document-level integrity anchor is real, non-circular and correctly owned). MC-5 is a *different* false-`PASS` record, not a recurrence of MB-1's own defect. |
| `MB-2` | **CLOSED** (full truthful chronology; "survived" removed; final verdict reachable from the design). |
| `MB-3` | **CLOSED** (plan revision history and the v2-receipt primary basis verified row-by-row by the parent). |
| `MB-4` | **CLOSED for its two recorded defects** (the C7a `git status` row is genuinely deleted; `EVIDENCE_NOT_RETAINED` has one stage and one meaning at C12) — **but the same defect class is reintroduced at C10 by MC-2.** |
| `MB-5` | **NOT CLOSED** (MC-1: the anchor commit `S` cannot be created as specified). |
| `MB-6` | **PARTIALLY CLOSED** (all named textual contradictions fixed and verified; MC-3 defeats enforcement). |
| `MB-7` | **CLOSED** (two-moded §5.5; disjoint per-branch A16 field sets; A16 has a creating step and a consuming predicate). |
| `NB-1`…`NB-15` | 14 closed in the document; `NB-3` only partially (MC-5). |
| `O-1`…`O-8` | 7 closed; `O-1` and `O-4` retain residual imprecision (non-blocking). |
| `RD-1`…`RD-7` | `RD-1`, `RD-3`, `RD-5`, `RD-6` closed (RD-1 re-verified against `stage-b-build-app.sh:3,:4,:11–12`); `RD-2` partially closed (MC-2); `RD-4` closed in structure; `RD-7` partially closed (MC-1 is the residual edge). |
| **NEW** | MC-1, MC-2, MC-3, MC-4, MC-5 — all material. |

## 9. Final parent checks

| Check | Command | Observed | Result |
|---|---|---|---|
| Frozen controller SHA | `git rev-parse` (after final fetch) | see §10 | recorded |
| Frozen `main` SHA | `git rev-parse main origin/main` | both `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | **PASS (unchanged)** |
| **Design bytes did not move during the wave** | `git rev-parse <base>:<design>` and `git rev-parse HEAD:<design>` | `1454b464…` at both | **PASS** |
| Design sha256 / lines | `shasum -a 256`, `wc -l` | `60a96dc0…` / 1593 | **PASS** |
| Spec / plan / contracts unchanged | `git diff --name-only 9c3fea78 HEAD -- <paths>` | empty | **PASS** |
| Runtime / source / tests / schemas / scripts / macOS unchanged | `git diff --name-only 9c3fea78 HEAD -- src/ scripts/ tests/ schemas/ macos/` | empty | **PASS** |
| Historical ledgers unchanged | `git diff --name-only 9c3fea78 HEAD -- docs/agent-runs/run-20260915-… run-20260919-… run-20260920-gate0-reproducibility-recovery-final-certification/` | empty | **PASS** |
| No canonical-main modification | local `main` == `origin/main` == `e551bec…`; no commit of this turn touches `main` | **PASS** |
| Certifier memo paths exclusive | every accepted memo is at `docs/agent-runs/<this run>/lanes/<lane>.md`; each lane's `git diff --name-only <base> HEAD` returns exactly that one path | **PASS** |
| Lane memo bytes == lane commits | `git hash-object` vs `git rev-parse <lane-head>:<memo>` | 4/4 identical | **PASS** |
| No spurious run namespace committed | `test -d` on the wrong-namespace path in the canonical worktree; `git log --all --diff-filter=A -- <wrong path>` | absent; never committed | **PASS** |
| No live-run artifact | `git ls-files docs/gate0/runs` empty; v3 receipt absent at every commit; `live_v3_probe_executed: False` (`scripts/stage-b-signed-controller.py:680`) | **PASS** |
| No Gate promotion / no Stage-B `CERTIFIED_CANDIDATE_SHA` | spec §51; `COORDINATOR_STATE.md` | **PASS** |
| Pre-push workspace verifier | `bash scripts/verify-workspace.sh` | exactly the three historical `FAIL` lines + `PASS high-confidence secret scan`; no new failure | **PASS** |

**PARENT_INDEPENDENT_CHECK: FAIL** — MC-1 and MC-3 are parent-confirmed material defects in the
artifact under review; MC-4 and MC-5 are parent-confirmed false completeness/`PASS` claims in the
remediation record.

## 10. End-of-turn synchronization

| Item | Observed value |
|---|---|
| Start local SHA / `origin/controller/gate0/portfolio-v1` | `e241d4ee…` / `e241d4ee…` — MATCH; `SYNCED (start)` |
| Start local `main` / `origin/main` | `e551bec3…` / `e551bec3…` — MATCH |
| Pre-existing untracked state preserved | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` — untouched |
| Commits added on `controller/gate0/portfolio-v1` this turn | run ledger (run-open), parent verification, RC2+RC4 memos, lane registry/rejections/verification, RC1R memo, RC3R memo, closeout |
| Canonical `main` | `e551bec3…`, equal to `origin/main`, **unchanged** |
| Push | fast-forward, non-force, to `origin/controller/gate0/portfolio-v1` |
| Final sync state | recorded in §11 after the post-push fetch/compare |

## 11. End-sync record (recorded forward — a commit cannot record its own SHA)

| Item | Observed value |
|---|---|
| Closeout-bearing commit SHA | `7897d414fdea0a072b9ad00ac1428a4b885b3ca9` — the commit that introduced this run's `closeout.md`; identifiable by `git log -1 -- docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/closeout.md` |
| Push (non-force, fast-forward) | `e241d4e..7897d41  controller/gate0/portfolio-v1 -> controller/gate0/portfolio-v1`, exit 0 |
| Post-push equality | local `HEAD` == `origin/controller/gate0/portfolio-v1` == `7897d414fdea0a072b9ad00ac1428a4b885b3ca9` — verified by `git fetch --prune origin` (exit 0) + `git rev-parse` |
| Canonical `main` after all commits | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`, equal to `origin/main`, **unchanged** |
| Pre-push workspace verifier | `bash scripts/verify-workspace.sh` — exactly the three historical `FAIL` lines + `PASS high-confidence secret scan`; no new failure |
| Pushed-state verifier | `bash scripts/verify-workspace.sh --require-pushed` — same three historical `FAIL` lines + `PASS high-confidence secret scan`; no new failure |
| Design bytes at the pushed head | `git rev-parse <pushed head>:<design>` == `1454b4649872905ef49d12191ddfaf6e96d0481d`; sha256 `60a96dc0…`; 1593 lines — **the object under review did not move** |
| Final sync state | **`SYNCED`** (controller branch local == remote); canonical `main` local == remote, untouched |

The commit that introduces **this** §11 record is the run's final head; because a commit cannot name
its own SHA, it is reported in the coordinator's final response and is recoverable with
`git log -1 -- docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/ledger.md`.
No surface in this run asserts an anchor that its own named location does not contain.

