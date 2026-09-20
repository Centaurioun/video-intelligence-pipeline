# Run ledger — Gate-0 recovery **evidence-architecture reset review**

**Run id:** `run-20260920-gate0-recovery-evidence-architecture-reset`
**Owner:** Gate-0 coordinator (main agent), DeepSeek Harness, `deepseek-flash` / reasoning `high`.
**This ledger is main-agent-owned.** Lane memos are lane-owned; no lane edits this file
(`SUBAGENT_LANE_PROTOCOL.md` §3).

## 0. Purpose and authority boundary

This is **design research only**. It exists because the latest independent recertification returned
`GATE0_REPRODUCIBILITY_RECOVERY_REMEDIATION_FINAL_NOT_CERTIFIED` for frozen subject
`e241d4ee5018c93a2da1fb69274e842c5aed7ce0`, with five parent-verified material blockers
(`MC-1`…`MC-5`), and because successive remediation generations have produced new coupling defects
while closing prior ones. The turn does **not** patch the existing 1593-line design and does **not**
produce an implementation plan.

Permitted writes for this run:

- one NEW architecture-review document under `docs/audits/`;
- this NEW run ledger;
- lane memos under this run's `lanes/`;
- parent synthesis / closeout documentation.

**Explicitly not modified:** the existing recovery design, `COORDINATOR_STATE.md`, the C² spec, the
frozen revision-9 plan, runtime code, scripts, tests, schemas, the macOS implementation, canonical
`main`. No `OD-1`…`OD-9` decision is taken.

## 1. Start-of-turn synchronization (MAIN_AGENT_SYNC_PROTOCOL.md)

Command: `git fetch --prune origin` (exit 0).

| Ref | Observed SHA | Expected | Result |
|---|---|---|---|
| `origin/controller/gate0/portfolio-v1` | `8e3ba69b66905c05038dc3c2710bc42315898dfb` | `8e3ba69b66905c05038dc3c2710bc42315898dfb` | **MATCH** |
| `origin/main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | **MATCH** |
| local `HEAD` (`controller/gate0/portfolio-v1`) | `8e3ba69b66905c05038dc3c2710bc42315898dfb` | — | matches `origin/controller/...` |
| local `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | — | equals `origin/main` |

Pre-existing untracked state preserved and not staged: `.agents/`, `.stage-b-build/`,
`docs/gate0/runs/`, `macos/stage_b/.build/`.

**Frozen wave base (all six lanes):** `8e3ba69b66905c05038dc3c2710bc42315898dfb`.

## 2. Frozen substrate bindings (parent-measured, re-verified this turn)

| Artifact | Binding | Command |
|---|---|---|
| Recovery design (NOT_CERTIFIED, subject of the reset) | blob `1454b4649872905ef49d12191ddfaf6e96d0481d`; sha256 `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6`; 1593 lines | `git rev-parse HEAD:<path>`; `shasum -a 256 <path>`; `wc -l` |
| Governing C² specification | revision 6; file blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | `git rev-parse HEAD:<spec>` |
| Frozen v3 implementation plan | revision 9; blob `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | `git rev-parse HEAD:<plan>` |
| Canonical `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`, unmodified | `git rev-parse main origin/main` |

Parent re-measurements confirming the recertification's own findings (all reproduced read-only from
repository bytes at the frozen base):

- `baseline_predicate_binding` occurs **exactly once** in the design (line 475) — at its own
  definition, consumed by no step and no predicate. **CONFIRMED.**
- `a17_anchor_ref` occurs **exactly once** (line 474) — same. **CONFIRMED.**
- `GENERATION_IDENTITY_COLLISION` occurs **twice** (lines 422, 1010) and is defined nowhere.
  **CONFIRMED** (`MC-4`'s `N-12` example).
- No acyclicity/mutual-reference/exclusion carve-out text exists in the design:
  `grep -nE "acyclic|circular|mutual|except A17|other than A17|A17 is not|not in A14|A14 is not"` over
  the design returns only the header's unrelated "non-circular" anchor note (line 27) and unrelated
  `exclude` prose at lines 1172/1192/1354/1386/1443. **CONFIRMED — `MC-1` stands.**
- A14 (line 472) declares "its own digest is recorded in A17" while A17 (line 475) records the
  digests of A1, A2, A7, A14, A15, and C7b (lines 690–695) commits both in the single pre-build
  anchor commit `S`. **CONFIRMED — the A14↔A17 mutual digest edge is real.**
- Mechanical census at the frozen base: 58 heading lines, **no duplicate `##` headings**, **29**
  distinct failure-code tokens in the §8 table region (lines 988–1014), **34** artifact-table rows
  matching `A1..A17` across §5.3's tables.

## 3. Lane wave (one frozen base, six genuinely independent lanes)

All six lanes: `REVIEW_ONLY`, worktree outside the canonical checkout, branch
`agent/run-20260920-gate0-recovery-evidence-architecture-reset/LANE-<X>`, base
`8e3ba69b66905c05038dc3c2710bc42315898dfb`, declared executor model `deepseek-flash` at reasoning
`high` per `AGENTS.md` rule 21 (each lane is architecture, security/adversarial, evidence
reconciliation, or synthesis-grade work).

| Lane | Scope (distinct question) | Worktree | Memo path | Status |
|---|---|---|---|---|
| A | Evidence graph / DAG formalization; cycle, mutability, future-reference, self-reference, ownership analysis; acyclic replacement graph + topological order | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gear/LANE-A` | `lanes/LANE-A-evidence-dag.md` | dispatched |
| B | Owner authority / OD binding model; ruling artifact, timing, ownership, identity binding, verifier resolution; OD-1(a) forces B1; OD-1(b) explicit supersession | `.../LANE-B` | `lanes/LANE-B-owner-authority-binding.md` | dispatched |
| C | Reproducibility lifecycle: capture→freeze→build→sign→measure→package; input immutability vs output evidence vs package retention; chronological executability | `.../LANE-C` | `lanes/LANE-C-reproducibility-lifecycle.md` | dispatched |
| D | Security / adversarial: attack catalogue against the candidate DAG; minimum fail-closed predicate set; verifier-independence classification; non-weakening proof | `.../LANE-D` | `lanes/LANE-D-security-adversarial.md` | dispatched |
| E | Minimality / YAGNI: growth evidence; per-artifact and per-step challenge; failure-code simplification; smallest sufficient architecture | `.../LANE-E` | `lanes/LANE-E-minimality-yagni.md` | dispatched |
| F | Review-history / completeness matrix (MB/NB/O/RD/MC/all RC lane comments incl. `N-12`); orphan-finding register; defect-class taxonomy | `.../LANE-F` | `lanes/LANE-F-findings-matrix.md` | dispatched |

Each spawn contract named: exact base SHA, lane branch/worktree, unique write path, write mode, read
scope, the prohibition on nested delegation, and the terminal handoff envelope.

## 4. Lane dispositions

Recorded after parent verification of each memo/commit. A lane's own verdict is not acceptance
(`SUBAGENT_LANE_PROTOCOL.md` §7). All six lanes returned `STATUS: COMPLETE` with no blockers.

| Lane | Base | Head | Memo commit | Memo blob | Memo lines | Parent verification | Disposition |
|---|---|---|---|---|---|---|---|
| A | `8e3ba69` | `a0d8312cdf9a075508ccfa46cb6d76dd771dbbcf` | same | `8901818a…` | 929 | PASS | **INTEGRATED** |
| B | `8e3ba69` | `f9680d68de33e45ce6313bfc60063e167fab690d` | same | `d4fdcc59…` | 867 | PASS | **INTEGRATED** |
| C | `8e3ba69` | `4714f8e0b4f330fda06beeef7153d5b479d62e1f` | same | `dc8589fd…` | 695 | PASS | **INTEGRATED** |
| D | `8e3ba69` | `b44256515a6d13aad725e99db7e86029541cedd4` | same | `4bd0abbc…` | 1511 | PASS | **INTEGRATED** |
| E | `8e3ba69` | `223ba65ddd3f9f266f638d999eac75e0cbe893f8` | same | `72785591…` | 907 | PASS | **INTEGRATED** |
| F | `8e3ba69` | `8b3f018ef46e8e9f28cf886cca697da4a21e61a4` | same | `10ae0442…` | 1035 | PASS | **INTEGRATED** |

### 4.1 Parent acceptance checks performed (all six lanes)

1. `git -C <lane> rev-parse HEAD` equals the declared `HEAD_SHA` in the handoff envelope — **6/6 MATCH**.
2. `git -C <lane> rev-parse --abbrev-ref HEAD` is the assigned lane branch, never `main` — **6/6 PASS**.
3. `git merge-base --is-ancestor 8e3ba69 <head>` — **6/6 PASS** (base is an ancestor).
4. `git diff --name-only 8e3ba69...<head>` returns **exactly** the declared single memo path — **6/6
   PASS**, no unknown tracked path.
5. `git status --porcelain` in each lane worktree is **empty** — **6/6 PASS**, no untracked residue.
6. `git rev-list --count 8e3ba69..<head>` == `1` — **6/6 PASS**, one commit each.
7. Memo bytes identical to the lane commit: `git hash-object <worktree>/<memo>` ==
   `git rev-parse HEAD:<memo>` — **6/6 MATCH**.
8. Preflight tuple present in each memo with `head_sha == base_sha`, the correct `worktree_path`,
   `branch`, `write_mode=REVIEW_ONLY`, and the single `allowed_write_paths` — **6/6 PASS**.
9. Integrated copies in this worktree re-verified byte-identical to each lane blob after copying —
   **6/6 MATCH**.

### 4.2 Memo length deviations (disclosed, accepted)

Four lanes exceeded their memo length targets and disclosed it: B 867/700, D 1511/900, E 907/800,
F 1035/1200 (within target). Each stated that trimming would have deleted line-cited evidence or an
assigned deliverable. **Accepted** — every assigned deliverable was returned and the excess is
evidence, not narrative. No lane was rejected on process grounds.

### 4.3 Lane evidence integrated into the parent review

All six memos are preserved byte-identically under this run's `lanes/` directory and committed. Their
findings are unioned by evidence (not by vote) in
`docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md` §8, with the parent's own
pre-lane §3 root-cause classification kept separate so the union is auditable.

### 4.4 Lane-reported items the parent recorded rather than adopted

- **`LANE-F-N9` (spawn-contract correction).** This run's own lane-F contract asserted that `RD-1…RD-7`
  originate in the `run-20260919` lanes `R1`/`R2`/`R3`/`D`/`F`. Lane F measured that this is false
  (`grep -rn 'RD-' …/run-20260919-…/` → no output; `RD-*` is defined only by the remediation wave,
  `R-D:348–362`, design `:1503–1511`). **Accepted as a defect in the parent's own contract** and
  recorded forward in the review document; the contract is not retro-edited.
- **Effective model/reasoning.** Lane A reported `VERIFIED EFFECTIVE
  deepseek-official/deepseek-flash/high` from its session record; Lanes D and E reported it
  `NOT_OBSERVED` from inside their lanes. The parent had no supported runtime metadata surface to
  re-read all six, so the value is recorded as **declared `deepseek-flash`/`high` for all six** with the
  parent's independent confirmation `NOT_OBSERVED`. No lane returned `ESCALATION_REQUIRED`. No lane was
  rejected on this basis; the limitation is recorded in the review document §13.
- **`OD-C1` (privacy/retention).** Raised independently by Lane C §10 and Lane D. Parent-confirmed by
  measurement (the retained `host-discovery.json`'s `signing.common_name` contains a personal email; the
  design contains zero redaction/PII/minimisation provisions; `docs/gate0/runs/**` is not gitignored).
  Recorded as a **proposed** owner decision in the review document §8.5. **Not decided.**

### 4.5 Lane closure

No harness close/terminate operation is exposed for these children; each is recorded
`COMPLETED_INACTIVE`. Lane worktrees and local lane branches remain until their evidence is durable in
this run's directory and the disposition above is committed; then the worktrees are removed and the
branches deleted (evidence preserved). Children are not reused for new work.

## 5. Write-boundary attestation for this turn

| Surface | Status | Evidence |
|---|---|---|
| Existing recovery design | **UNCHANGED** | blob `1454b464…` / sha256 `60a96dc0…` at base and at head |
| `docs/gates/gate0/COORDINATOR_STATE.md` | **UNCHANGED** | not written |
| C² specification | **UNCHANGED** | blob `f0d070f6…` |
| Frozen revision-9 plan | **UNCHANGED** | blob `f6b89017…` |
| `AGENTS.md` | **UNCHANGED** | not written |
| Runtime code / scripts / tests / schemas / macOS | **UNCHANGED** | no lane wrote outside its memo path; `git diff --name-only <base> HEAD -- src scripts tests schemas macos` empty |
| Canonical `main` | **UNCHANGED** | `e551bec3…` |
| Pre-existing untracked state | **PRESERVED, not staged** | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` |

Authorized artifacts written this turn, and nothing else:

1. `docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md` (new review document)
2. `docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/ledger.md` (this ledger)
3. `docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-{A..F}-*.md`
   (six lane memos, byte-identical to their lane commits)

Non-activity: `LIVE_PROBE_EXECUTED=NO`; `NETWORK_PROVIDER_ACTIVITY=NO` (the only remote git activity was
the start-of-turn `git fetch --prune origin` and the end-of-turn fetch/compare/push of the controller
branch); `MODEL_DOWNLOAD=NO`; `DEPENDENCY_INSTALL=NO`; `PROTECTED_MEDIA_TOUCHED=NO`;
`OWNER_DECISIONS_TAKEN=NONE`; `IMPLEMENTATION_AUTHORIZED=NO`.

### 5.1 Parent measurements performed independently of lane reports

- Re-derived `MC-1`…`MC-5` from the design bytes (cycle text, single-occurrence counts for
  `baseline_predicate_binding`/`a17_anchor_ref`, `GENERATION_IDENTITY_COLLISION` occurrences,
  §8 stage bindings). See §2.
- Reconstructed the design growth curve across `958fc4f`, `44c33c4`, `7be6105`, `43c155e`, `fa172e0`,
  `d38a1a3` (lines, bytes, artifact rows, §8 code tokens). See review §3.1.
- Confirmed `commit.gpgsign=true` / `gpg.format=ssh` / **unconfigured** `gpg.ssh.allowedSignersFile` and
  that every recent commit reports `%G?` == `N`. See review §4.
- Confirmed the retained discovery's `signing.common_name` contains a personal email address, and that
  the design contains no redaction/PII/minimisation provision. See review §8.5.
- Confirmed by reading the tracked target-safety JSON that its `C07` evidence names the
  `.stage-b-build/StageBSandboxRunner.entitlements` path while recording digest `c6e5d058…`, and that the
  bytes at that path today hash to `3a2c93d0…` (`LD-6`). See review §8.4.
- Confirmed `derive_stage_b_v3_verdict` has test-only importers, `verify_v3_receipt` returns
  `V3_CERTIFICATION_WALK_NOT_YET_WIRED`, `ENTITLEMENT_ALLOWLIST_VIOLATION` occurs in no `.py`, and the
  verifier CLI has no app/bundle argument.
- Confirmed `docs/decisions/` contains only `ADR-0001` + `.gitkeep` and that
  `CANONICAL_CONTRACTS.md` §5 carries the `policy_decision` record shape.

## 6. End-of-turn synchronization

### 6.1 Pre-push state

| Ref | Value |
|---|---|
| Local `HEAD` before push | `495f4684f38edb757c75cb89d866a5b0d917df41` ("docs(gate0): evidence-architecture reset review for the recovery evidence model") |
| Its parent | `8e3ba69b66905c05038dc3c2710bc42315898dfb` (== `origin/controller/gate0/portfolio-v1` at the pre-push fetch) |
| `origin/main` at the pre-push fetch | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` (unchanged) |
| Fast-forward safety | `git merge-base --is-ancestor origin/controller/gate0/portfolio-v1 HEAD` → **true**; non-force push, no history rewrite |

Push: `git push origin controller/gate0/portfolio-v1` → `8e3ba69..495f468`, exit 0.
Post-push fetch: local `HEAD` == `origin/controller/gate0/portfolio-v1` ==
`495f4684f38edb757c75cb89d866a5b0d917df41`; `origin/main` still
`e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`. **`CONTROLLER_SYNCED=YES`.**

### 6.2 Pre-push checks run

- `bash scripts/verify-workspace.sh` → **exactly the three pre-existing, causally unrelated failures**
  (`local branch is not main`, `reference-pack source/map integrity check failed`, `prototype .env.local
  is absent or not ignored`) plus `PASS high-confidence secret scan has no tracked-file matches`. This
  matches the recorded baseline state of this surface and introduces no new failure.
- Manual high-confidence secret-pattern scan over every file written this turn → **no matches**.
- Personal-identifier scan over every file written this turn → **no unredacted personal identifier**;
  the review document records the privacy finding by *property* (with a reproducible read-only check
  command) rather than by *value*, so the review does not itself perform the disclosure it reports.
- Frozen-surface diff check: `git diff --name-only 8e3ba69<...>` over the existing recovery design,
  `COORDINATOR_STATE.md`, the C² spec, the revision-9 plan, `AGENTS.md`, and `src scripts tests schemas
  macos` → **all empty**.
- The four pre-existing untracked paths remain untracked and unstaged.

### 6.3 Closeout commit and final controller SHA

This §6 closeout text is carried by a **separate, single-file documentary commit** whose parent is
`495f468`, solely because a commit cannot record its own SHA. Per the `MB-1` discipline this run exists
to enforce, **no value is asserted here for that closeout commit**; the final controller head is
whatever `git rev-parse controller/gate0/portfolio-v1` reports at read time, and this ledger explicitly
declines to freeze a moving SHA. The substantive review document and all six lane memos are frozen at
`495f468` and are byte-unchanged after it (`git diff --name-only 495f468 HEAD` returns only this file).

**`END_SYNC_STATUS = SYNCED`** — `origin/controller/gate0/portfolio-v1` advanced non-force from
`8e3ba69` to `495f468` with the review document and all six lane memos; `origin/main` is unchanged at
`e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`; no artificial commit was created on `main`; no pre-existing
untracked state was added or deleted.
