# Lane E — Authority / Spec / Plan Impact (REVIEW_ONLY)

**Run:** `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery`
**Lane:** `E-authority-spec-impact`
**Write mode:** `REVIEW_ONLY` — this memo is the only file written.
**Question answered:** the MINIMUM legitimate authority change so that Gate 0 can obtain a
NEW byte-reproducible pre-live generation while the historical failed generation stays
preserved as failed.

---

## 1. Preflight tuple (mandatory preflight, executed first)

| Item | Observed |
|---|---|
| `git rev-parse HEAD` | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` |
| `base_sha` (declared) | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` |
| HEAD == base_sha | **MATCH** |
| `git branch --show-current` | `agent/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/E-authority-spec-impact` |
| branch == declared branch | **MATCH** |
| `git status --porcelain` | **empty** (clean working tree at preflight) |
| `rev-parse --show-toplevel` | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/lanes/E-authority-spec-impact` |
| base commit subject | `docs: sync executor-aware agent policy` (2026-09-20) |
| Sibling lanes present (not read, not in base) | `A-authority-state`, `B-tracked-history-forensics`, `C-local-artifact-inventory`, `D-recovery-architecture`, `F-adversarial-security` |
| Parent run ledger `docs/agent-runs/run-20260919-.../ledger.md` | **NOT_OBSERVED** — does not exist at the frozen base or on any sibling lane branch inspected |

Preflight verdict: **PROCEED** (no STOP/BLOCKED condition).

## 2. Observed effective model / reasoning

| Item | Value |
|---|---|
| `declared_model` | `deepseek-flash` |
| `declared_reasoning` | `high` |
| Observed runtime surface | `DSH_HOME`, `DSH_SESSION_ID`, `DSH_SHELL`, `DSH_WEB_URL` only (`DSH_SESSION_ID=72e95c8e-9581-41b7-be54-9bca06341dfb`) |
| `effective_model_verification` | **`NOT_OBSERVED_VIA_RUNTIME_SURFACE`** — no `DSH_MODEL`/`DSH_REASONING` (or equivalent) variable is exposed; no model/reasoning metadata surface was available to this lane |
| Reasoning depth actually applied | `high` lane assignment honoured procedurally (authority layering, provenance, precedence and two-generation separation analysis; no self-escalation) |

## 3. Files inspected

Read (full or the cited authoritative sections) inside the lane worktree at `425d4b1`:

- `AGENTS.md` (rules 1–2, 6, 10, 13, 14, 21, 23–27, 36)
- `docs/INDEX.md` (lines 23–24, 58, 96–102)
- `docs/architecture/ASTRA_DECISION_REGISTER.md` (D05, D06, D19, D26, D28, D29)
- `docs/architecture/CANONICAL_CONTRACTS.md` (§1 identity/provenance, §2 evidence classes, §3 status, §5 policy, §6 run/artifact/rebuildability)
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` (authority, inputs, repeatability, failure/promotion, prohibited dependencies)
- `docs/implementation-spec-v1.1.md` (§2 identity/status, §6 metrics/repeatability/failure, §7 retention/security, §9.1–§9.3)
- `docs/implementation-spec-v1.1.1-erratum.md` (full)
- `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` (§0 revision history, §2, §3/§3.1, §4, §5.1–§5.3, §6 rules D1–D6, §7.1–§7.2, §11.1–§11.5, §12, §13, §16, §17, §21, §22, §23, §25–§28, §29, §30, §35, §36, §37, §38, §41, §42, §43, §44, §45–§52)
- `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` (revision history, Measured baseline values, Repository reality, Global Constraints 1–12, File/Interface Map S1–S25, Dependency Graph, Task 3 Steps 6–7, Task 16, Task 17 (head), Task 18, Task 19 (head), Task 20 Steps A–P, Identity model, Bounded remediation policy, Revision-6 Coverage Matrix)
- `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md` (owner execution amendment; Task 18/Task 20 partial tables; Step D adjudication; Steps F–J; Step D final determination; Round-12 addendum; OWNER RULING — literal byte invariance; Step A–D reproduction attempt; Case B determination; B1 owner ruling; B2 heading list incl. B2-1…B2-26; model-policy ruling; workspace-verifier baseline; not-yet-executed)
- `docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md` (Owner Rulings A/B/C; Package 1+ owner ruling section)
- `docs/gates/gate0/COORDINATOR_STATE.md` (full)
- `docs/project/STATE_MAINTENANCE_PROTOCOL.md` (§1, §2, §3, §5, §6)
- `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md` (header status, §5 Stage B bullet list; not read in full)
- `docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review-revision-2.md` (grep-level: producer-authored/boundary lines only)
- `scripts/stage-b-render-entitlements.py` (renderer input surface — no mode parameter)
- `tests/gate0/conftest.py`, `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py` (baseline-digest constant sites, grep + spot read)
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` (grep-level: Stage-B/C²/entitlement terms — zero matches)

Not inspected (out of lane scope / not required): full plan and spec bodies outside the cited
sections; sibling lane memos A–D, F; `src/**` implementation bodies; `.git` history beyond the
commits needed to date the metadata conflicts; the controller worktree
`/Users/yusuf/Repos/video-intelligence-pipeline-gate0` (the failed generation's staged,
deliberately-uncommitted artifacts may live there — see §11).

---

## 4. Authority inventory (precedence order) with exact blobs at the frozen base SHA

Blob IDs are `git hash-object` values of the file content at `425d4b100d83ff42bac66817c7dc30ea0bbda78c`.

| P | Authority layer | Exact file | Owner (who can change it) | Revision / identity | Blob @ base |
|---|---|---|---|---|---|
| **P0** | Explicit current owner authorization; **owner rulings recorded verbatim in run ledgers** | owner act, recorded in `docs/agent-runs/<run>/ledger.md` | Project owner (the user) | as recorded per ruling | carrier blobs: `21856e9f…` (20260915), `c83ed7d3…` (20260913) |
| **P1** | Repository guidance (operative on every agent) | `AGENTS.md` | Repository owner | rules as of base; rule 21 executor-policy sync at base | `6445b228ffc6e8ddd5ce133846890d0d66a2fc83` |
| **P1b** | Reading order / handoff index | `docs/INDEX.md` | Repository owner / main agent | — | `cae89c18df3cfe0ca1035b56cb39f12389aa043b` |
| **P2** | Architecture decision register | `docs/architecture/ASTRA_DECISION_REGISTER.md` | Architecture owner (owner-approved Astra package) | D01–D30 (D05/D06/D19/D26/D28/D29 relevant) | `de9f658355a37c07300575e7a4e2aa4c2ba4e2b7` |
| **P2b** | Shared canonical contracts (no unilateral change) | `docs/architecture/CANONICAL_CONTRACTS.md` | Shared-contract owner; `COORDINATOR_STATE` binds to this blob; C² §43 rules `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED` | conceptual schemas v1 | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| **P2c** | Gate-0 experiment contract | `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` | Owner approves corpus/policy before execution; signs promotion | — | `55a90e54580f116119103e4d8231f73dfc1d7f0d` |
| **P3** | Gate-0 implementation spec v1.1 (approved-for-planning handoff, AGENTS.md r2) | `docs/implementation-spec-v1.1.md` | Owner (status header says draft/review; AGENTS.md r2 makes it the current handoff) | v1.1 | `b7e886b4bfa7d70d898f7271240156b928bee3b9` |
| **P3b** | v1.1.1 erratum (narrow, authorized overlay) | `docs/implementation-spec-v1.1.1-erratum.md` | Explicit user authorization (AGENTS.md r14) | normative overlay | `eec0e1cdc5de679863652b2de19863367b80998b` |
| **P4** | **Governing C² specification** — Stage-B C² evidence semantics (the layer that actually freezes the requirements at issue) | `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` | Project owner only, via owner spec-review rulings and new numbered revisions (`APPROVE_WITH_REQUIRED_CHANGES` per revision) | **revision 6**, FINAL-OWNER-APPROVED; Part I = rev-4 record (preserved verbatim), Part II = rev-5 v3 envelope §25–§44, Part III = rev-6 §45–§52 | file `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` (post-approval metadata blob; **final-approved semantic blob `2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7`**, verified present as a blob in the object store) |
| **P4b** | Stage-B security property (authority for the boundary, unchanged by C²) | `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md` | approved design; C² §3.1: "Remains authority for the Stage-B security property, profiles, and prohibited mechanisms" | — | `928bbe0895d78e7f9b64f7bd8c1e764be71c279` |
| **P4c** | Package 1+ design input (owner-approved architecture direction) | `docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review-revision-2.md` | Owner (approved Package 1+) | revision 2 | `58f2650ff7a8f33f3746eedd473516b402ead3b9` |
| **P5** | v3 implementation plan (owner-approved; the layer that carries Task 20 and the recorded baseline) | `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` | Project owner (approval); controller executes | **revision 9**; one canonical plan, one authoritative body per task | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` — **identical to the blob the 20260915 ledger records as the owner-approved plan** |
| **P5b** | Prior C² implementation plan (historical — "DO NOT REWRITE") | `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md` | owner-approved at `0ed4ae84` | revision 2 | `45dd8ce3ce63c27927b100a76dcef060ba1ce60a` |
| **P6** | Gate-0 coordinator state (bounded coordination surface) | `docs/gates/gate0/COORDINATOR_STATE.md` | Gate-0 coordinator; explicitly "MAY NOT … ALTER SHARED CONTRACTS UNILATERALLY" | last updated at `7de380f` (2026-09-14) | `ebc24adec872408f6c325eff93ad6ab7770be698` |
| **P7** | Project state maintenance protocol (source-of-truth ordering + list) | `docs/project/STATE_MAINTENANCE_PROTOCOL.md` | Repository owner / independent reconciliation agent | §1 layer list | `9272730e89109fb2588b610b4b229b972de35b6c` |
| **P8** | Current mutable handoff/index (stale for this domain) | `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` | Independent reconciliation agent on canonical `main` | — | `f8f74070e909949bc2b210ecac704a65665211a3` |
| **P9** | Run ledgers + lane memos (execution evidence; main-agent-owned; owner rulings recorded verbatim) | `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md`; `docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md` | Main agent owns the ledger (AGENTS.md r24); owner rulings inside are P0 | — | `21856e9f75f73b8ae039010f95a25e182518c0b5`; `c83ed7d36756b64ed8e4b33b080a8a3066b9fa12` |
| **P10** | Preserved historical design authority (never rewritten) | `Video_Intelligence_Pipeline_Raporu_v1.0.md`, C² spec Part I, historical plans/memos/receipts, historical v1/v2 fixtures/tests | preserved; no one may rewrite | — | (not re-hashed; P4/P5 values above pin the governing ones) |

**Precedence rule applied** (`STATE_MAINTENANCE_PROTOCOL` §1 + `docs/INDEX.md` lines 23–24):
explicit current owner authorization > current governing contracts + verified Git state >
mutable handoff/index > charter > orchestration interpretation > uploaded bootstrap copies >
conversation memory. Inside "current governing contracts", the **specialized later-approved
specification controls the plan** for its scope: C² revision 6 governs Stage-B C² evidence
semantics; the v3 plan is an execution decomposition of it and may not choose different meaning
(C² §48: "This specification freezes the semantics above; a later plan may choose mechanics but
may not choose different meaning."). `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED` (C² §43) means
P2b is **not touched** by anything in this area.

---

## 5. Requirement provenance — exact authoritative sentence and its layer

Legend for "Frozen where": **SPEC** = frozen by C² revision 6; **PLAN** = exists only in
revision-9 plan text; **OWNER** = frozen by an owner ruling recorded in a run ledger;
**CONTRACT** = shared contract / implementation spec.

| # | Requirement | Exact authoritative sentence (verbatim) | Layer, file:line | Frozen where |
|---|---|---|---|---|
| **a** | Byte-for-byte entitlement invariance (content/policy) | "It is **not entitlement widening**, and the future implementation must preserve, byte-identically where applicable: … a **byte-identical rendered entitlement policy**, produced by the unchanged renderer, which takes no mode input; … **no outgoing or incoming network entitlement widening**." | **C² spec §28**, lines 1147–1155 (FINAL-OWNER-APPROVED) | **SPEC** |
| a′ | The *decisive* spec sentence for a new generation | "A **new executable/app digest is expected** and must create a **new** target-safety and repeatability binding rather than pretending the previous digest still governs. The previous digest's receipts and artifacts are preserved as historical." | **C² spec §28**, lines 1157–1159 | **SPEC** |
| a″ | Byte-identity restated as an execution constraint | "**No entitlement or signing-policy widening**; rendered entitlement policy **byte-identical** (Task 3 step 7)." | **v3 plan Global Constraint 2**, line 71 | **PLAN** (and its cited step is *dangling* — see §8 item 5) |
| a‴ | Byte-identity operationalised against a **recorded historical literal** | "Run the signing-identity discovery; require the rendered entitlement policy digest to equal the baseline `c6e5d058…` **byte-for-byte**; require `network.client` and `network.server` absent; require the designated-requirement form unchanged." | **v3 plan Task 20 Step D**, line 1908; baseline row plan line 40 | **PLAN ONLY** — the string `c6e5d058…` occurs **nowhere** in the C² spec |
| a⁗ | Owner interpretation of the plan clause | "The owner ruled that Step D is **literal byte invariance**, not category-, key-set- or semantic-level policy invariance. The baseline `c6e5d058…` must not be replaced with the environment-current digest, and the drift is a **build-input reproducibility problem**, not permission for the policy to drift." | **OWNER RULING**, 20260915 ledger lines 239–243 | **OWNER** (scope: the historical generation's Step D) |
| **b** | Target-safety `VALIDATED` before live | "`target_safety_state` must be **re-derived `VALIDATED` immediately before execution** (the validity window is bounded), and an expired, stale, or untracked-v2 binding must **never** be silently reused." | **C² spec §41**, lines 1540–1542 | **SPEC** |
| b′ | Offline regeneration, v3-bound; fail-closed | "A **v3-bound target-safety validation artifact must be regenerated offline** — the previous artifact is hard-locked to the v2 schema string and therefore cannot validate a v3 receipt; C15 fails closed against it." / "If no target can be validated: `C12 = NOT_OBSERVED`, and therefore the Stage-B certification disposition is `NEEDS_WORK`… No weakening is permitted to work around an unvalidated target." | **C² spec §41** lines 1538–1540; **§11.4** lines 598–600 | **SPEC** |
| b″ | Step-level gate | "derive `target_safety_state` and require `VALIDATED`. If it is not `VALIDATED`, STOP with `GOAL_BLOCKED_TECHNICAL`. Do **not** run the hostname attempt and do **not** weaken C15." | **v3 plan Task 20 Step J**, lines 1929–1931 | **PLAN** (implements SPEC) |
| **c** | Single evidence-package commit, direct-parent binding | Spec side: "a **tracked exact run-evidence directory/package**; the **tracked effective run configuration**; … the `execution_source_identity`; … the exact target-safety artifact/reference; the run-configuration digest." §42: "freeze the substantive run/evidence candidate in version control **before** certification; independent certification must verify the exact frozen revision and artifact digests; any evidence-reference mismatch fails closed." | **C² spec §41** lines 1525–1536; **§42** lines 1555–1557 | **SPEC** (durability + freeze-before-certification only) |
| c′ | Commit *topology* mechanics | "No repository commit may intervene between the substantive candidate and the evidence-package commit, so direct-parent binding holds." + Step M tests `EVIDENCE_PACKAGE_IS_THE_CANDIDATE`, `EVIDENCE_PACKAGE_PARENT_MISMATCH`, `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION` | **v3 plan** line 1882; **Task 20 Step M** lines 1942–1957 | **PLAN ONLY** (single-commit/direct-parent topology is not in the spec) |
| **d** | Pre-live certification must not include live execution | "**No pre-live live activity.** Pre-live authority covers code, unit/Swift/Python tests, **synthetic or mocked process-tree tests**, and (when implementation authority explicitly allows it) build/re-sign. It does **not** cover Stage-B network attempts, the dedicated hostname/resolver-shaped attempt, or any real signed worker run that would necessarily trigger those probes. **Pre-live certification must state that real App-Sandbox lifecycle/census feasibility is `NOT_OBSERVED`.**" | **v3 plan Global Constraint 1**, line 70 | **PLAN** (spec §25/§51 concur: "It does not authorize implementation, a live probe, …") |
| d′ | Live requires a fresh, named owner authorization | "The live run requires a **new** explicit owner authorization naming the certified candidate SHA, app digest, entitlement digest, source-identity digest, run-config digest, v3 target-safety artifact, the synthetic provider-neutral target, and the live command/evidence-capture scope. The earlier v2 Task-9 authorization does **not** extend to it." | **v3 plan Task 20 Step P**, line 1979 | **PLAN** |
| **e** | "No producer-authored security truth" | "**Rule D5.** A producer-declared value never grants security truth where verifier derivation is required. … A producer-written `VALIDATED` string is never technical security truth." Reinforced: "The producer may **not** self-authoritatively declare `target_safety_state = VALIDATED` as a security truth." / "The producer-authored `environment_sanitation_state = SATISFIED` is **removed as a security-granting input** in v3." | **C² spec §6 Rule D5**, lines 203–207; **§11.5** lines 604–605; **§36** line 1375 | **SPEC** |
| e′ | Plan-level restatement | "5. **No producer-authored security truth.**" | **v3 plan Global Constraint 5**, line 74 | **PLAN** (restates SPEC) |
| **f** | Run / generation identity | "The value is bound into, and must agree across: the exact run configuration; the runner attestation/config digest; the worker receipt; the v3 outer receipt; the repeatability identity; the tracked run-evidence package; and the target-safety `run_config_digest`." / "The following may legitimately vary between identical signed-app repetitions: **run identity**, timestamps, process identities, durations, and dynamically assigned listener ports." | **C² spec §27 rule 4** lines 1135–1137; **§16** lines 827–828 | **SPEC** |
| f′ | Attempt/run identity model | "Stage attempt | ID, idempotency key, immutable inputs/config, outcomes/errors | **Retries are new attempts.**" / "A run manifest names exact input revisions, … attempts, and output artifact digests. The logical idempotency key is separate from the attempt ID and content digests. **Failures and omissions are outputs, not absent rows.**" | **CANONICAL_CONTRACTS §1** (table row) and **§6** lines 151–155 | **CONTRACT** |
| f″ | New run on changed inputs; never mutate an earlier run | "changed input, policy, arm, query/gold version, threshold, or profile creates a new run and never mutates an earlier run." / "Failed attempts are sealed, new attempt IDs use `retry_of`, and every target has exactly one terminal disposition." | **impl-spec v1.1 §2** lines 44–46; **§6** | **CONTRACT / SPEC-v1.1** |
| f‴ | ADR | "A policy or identity failure invalidates a run; quality and resource failure remain valid negative evidence." / downstream: "**Preserve failures and require a new versioned run.**" | **ASTRA_DECISION_REGISTER D29** (FROZEN_NOW) | **ARCHITECTURE** |
| f⁗ | Five-identity model, "package once" | "Five distinct identities: `SUBSTANTIVE_IMPLEMENTATION_CANDIDATE_SHA`; `PRELIVE_EVIDENCE_PACKAGE_SHA` (single commit, direct child of the substantive candidate, docs/run-evidence paths only…); `PRELIVE_CERTIFIED_CANDIDATE_SHA`; `DOCUMENTATION_CLOSEOUT_SHA`; and the live-evidence candidate…" | **v3 plan** line 1983 | **PLAN ONLY** |

### 5.1 The decisive provenance split for this question

- **Frozen by the C² spec (cannot be touched without an owner spec revision):** the *content*
  invariant that the re-signed app's entitlement policy is unchanged and non-widening and is
  produced by a mode-independent renderer (§28); the expectation that a **new** app digest
  creates a **new** target-safety/repeatability binding with the previous digest preserved as
  historical (§28); offline regeneration of a v3-bound target-safety artifact and re-derivation
  of `VALIDATED` immediately before execution (§41); a tracked exact run-evidence
  package/config plus freeze-before-certification (§41/§42); verifier-derived, never
  producer-authored, security truth (§6/§11.5/§36); and per-run identity binding (§27 rule 4,
  §16).
- **Exists only in plan Task-20 text (changeable at the plan layer):** the equality of a *fresh*
  render's digest to the *recorded historical literal* `c6e5d058…` (Step D clause 1 + the plan's
  Measured-baseline row); the single-commit/direct-parent topology checks (Step M); the
  pre-live/live boundary wording (Global Constraint 1, Step P); and the five-identity model.
- **Not found in any authority layer:** any obligation to *retain the entitlement-render input
  set* (the host-discovery inputs). The spec requires the **entitlement-inventory digest**
  (§41) and the plan requires the **run-config** bytes/digest (Steps G/H) — but neither requires
  the *discovery inputs* that determine the rendered digest to be captured. That omission is the
  root authority gap behind the failure, and it is a **plan/evidence-layer gap, not a spec gap**.

---

## 6. Two-generation separation

### A. The historical failed generation (the 2026-09-15 pre-live generation)

**Identity:** the pre-live attempt recorded in
`docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md`; staged run id
`run-20260915-stage-b-c2-v3-prelive`; terminal disposition
`GOAL_BLOCKED_TECHNICAL` / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`.

| Question | Answer (with authority) |
|---|---|
| What authority does it still carry? | (1) The **recorded, corroborated baseline digest** `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` (plan line 40; corroborated as the pre-rebuild on-disk hash at ledger line 209). (2) The **owner ruling** that Step D is literal byte invariance and the baseline must not be replaced (ledger 239–243). (3) The **Case B determination**: "It is Case B: inputs not reproducible" (ledger 322–326) — no renderer defect alleged, no claim that byte-identical policy conflicts with the dependency closure. (4) The **completed Steps F–J values** (source identity `sha256:b58a4164…`; run-config digest `4be51d78…`; target-safety artifact digest `3393a386…`; `target_safety_state = VALIDATED`) — recorded in the ledger **as narrative evidence only**. (5) A **negative** authority: it authorizes no live probe, no PASS, no promotion, no baseline substitution, and no reuse of its artifacts. |
| What must never be rewritten? | The plan's Measured-baseline row and Task-20 text; the 20260915 ledger (including the adjudication, owner ruling, Steps A–D attempts and Case B determination); the pre-rebuild corroboration; the C² spec and all v1/v2 historical receipts/fixtures/tests. Authority: C² §13 ("No prior Stage-B run is retroactively `PASS`"), §26 ("No historical receipt is retroactively promoted, reinterpreted, rewritten, or upgraded"), §46 ("Do not silently modify the historical v2 algorithm"), §47.2 ("historical receipts remain **immutable**"), §17 R1/R2 ("preserved byte-for-byte"; "no v1 run document, receipt, or lane memo is rewritten"), plan Global Constraint 3 ("never delete a historical test or fixture"), and the owner Ruling B precedent ("The frozen historical implementation plan is **not** rewritten"). |
| Can it be "closed out" as failed **without altering it**? | **Yes — and the authority model already requires that shape.** (i) Plan Step O establishes the pattern: "One file must never silently change after its binding commit. The pre-live record committed in Step M is **never rewritten**; the closeout record is a **different file**." (ii) `CANONICAL_CONTRACTS` §1 ("Retries are new attempts") + §6 ("Failures and omissions are outputs, not absent rows") and impl-spec §6 ("Failed attempts are sealed, new attempt IDs use `retry_of`, and every target has exactly one terminal disposition") make a *sealed failed attempt* + *new attempt identity* the contract-correct mechanism. (iii) D29 requires failures be preserved and a new versioned run used. **Mechanically:** the failed generation never created its Step-M commit, so there is no `PRELIVE_EVIDENCE_PACKAGE_SHA` to preserve in a commit; the durable record is the ledger entry, and the closeout is a **new** terminal-disposition record that references it. |
| Durability gap (must be disclosed) | The failed generation's Steps F–J artifacts were **deliberately left uncommitted/unstaged** (ledger 333–336: "The staged artifacts live at `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/` and are deliberately **uncommitted**"). `docs/gate0/runs/` does not exist at the frozen base, so the digests in the ledger are **narrative, not digest-bound artifact evidence**. Whether those staged files still exist in the controller worktree is **NOT_OBSERVED** from this lane (out of read scope). This does not change the authority analysis but it does mean the failed generation's evidence cannot be *re-opened* as if it were a tracked package. |

### B. The new recovery generation

| Question | Answer (with authority) |
|---|---|
| What authority does it need to **exist**? | (1) A **generation identity** distinct from the failed one — already grounded in `CANONICAL_CONTRACTS` §1/§6, impl-spec §2/§6, ADR D29 and C² §16/§27 rule 4/§41; the plan's `<run_id>` parameter (S24: `docs/gate0/runs/<run_id>/`) is the existing mechanism. **No new authority layer is needed for identity.** (2) An **owner act** that (i) closes generation A as failed and (ii) authorizes generation B within the pre-live envelope. This is required because the owner ruling at P0 currently forbids the only move that would otherwise look sufficient (replacing the environment-current digest for the *same* generation) and because the owner is the only authority that can ratify a supersession of **owner-approved plan oracle text** (precedent: Ruling B / D4, and Ruling B's own words: D4 "stands as a disclosed and now owner-ratified supersession of the plan's Task-7/10A oracle *text*"). |
| Which layer must grant it? | **Plan layer (P5), by an owner act** — *not* the architecture layer, *not* the shared contracts, and (on the recommended reading) *not* the C² spec. The plan's Task-20 Step D clause 1 is the sole blocking assertion. Two admissible mechanisms: (M1) owner ruling that supersedes Step D clause 1 **for generation B only**, leaving the frozen plan file byte-unchanged; (M2) a **new plan generation** (revision 10) that rewrites Task 20 Step D and preserves revision 9 in Git history. M1 is strictly narrower. |
| What it must reproduce **and what it must not** | It must reproduce **its own** render bytes from **its own** retained, tracked, digest-bound discovery inputs (generation-local byte reproducibility), and it must assert the C² §28 content invariants unchanged (approved signing leaf, unchanged bundle identifier, unchanged designated-requirement form, mode-independent renderer, `network.client`/`network.server` absent, no widening). It must **not** be required to reproduce `c6e5d058…`, and it must **not** silently reuse any generation-A artifact. Authority for this shape: §28's "new app digest is expected → new binding; previous digest preserved as historical"; §41's "regenerated offline" + "expired, stale, or untracked-v2 binding must **never** be silently reused"; §42's freeze-before-certification; §41's tracked run-evidence package. |
| What it must carry into its Step-M package | The §41 list (tracked run-evidence directory/package; tracked effective run configuration; v3 top-level and worker schema versions; `execution_mode`; exact target literal; target-safety ruleset; entitlement-inventory digest; new signed app digest; `execution_source_identity`; historical Stage-A candidate identity; exact target-safety artifact/reference; run-configuration digest) **plus** the newly-retained discovery/render input set and its digest. |

**Critical boundary (do not blur):** the operator's own earlier proposal —
"I will re-freeze the environment-current rendered digest as the pre-live evidence value,
explicitly recording the delta from the plan's baseline and its cause, and complete Step M"
(ledger 231–233) — was **rejected** by the owner ruling (ledger 239–243). It is legitimate
**only** as a *new generation's own* frozen baseline, never as a substitution inside the failed
generation. The delta is therefore the **generation identity**, and it is exactly why the
minimum change is an owner decision and not an operator judgement.

---

## 7. Minimum-change classification

| Item | Classification | Layer it belongs to | Justification |
|---|---|---|---|
| **1. Creating a new evidence/build generation with fully retained inputs** | **ONLY A NEW EVIDENCE/BUILD GENERATION** | Execution / run-evidence (plan Task 20 + C² §41); identity already exists in `CANONICAL_CONTRACTS` §1/§6, impl-spec §2/§6, C² §16/§27.4/§41, plan S24 `<run_id>` | This is evidence generation, not authority. No architecture decision, no shared-contract change, no spec semantic change. It is *enabled* by an owner authorization act (a run/generation authorization is inherently an owner act) but requires no governing document to change. Caveat: it can only succeed **after** item 2 is resolved, because Step D clause 1 as written cannot pass in this environment. |
| **2. Changing Step D from re-derived inputs to explicitly frozen/captured inputs** | **NEW IMPLEMENTATION-PLAN GENERATION** (primary); narrower admissible form = **an owner ruling that supersedes Step D clause 1 for generation B only** | **Plan layer (P5)** — Task 20 Step D clause 1 + Measured-baseline row line 40 + Coverage-Matrix row line 1995 | This is the **only** item that genuinely requires a governing-document change, because Step D clause 1 is the sole assertion that pins a fresh render to the historical literal `c6e5d058…`, and that literal appears **nowhere in the C² spec**. Replacement oracle: *the generation's rendered entitlement policy must be byte-reproducible from the generation's own retained, tracked, digest-bound discovery/render input set (superseded referent), while the C² §28 policy/mode invariants are unchanged and the historical baseline is preserved as the failed generation's record and is not a pass condition for generation B.* M1 (owner ruling; plan file byte-unchanged) is the minimum; M2 (revision 10) is the document-level equivalent and preserves revision 9 in history. Not a spec change on the recommended reading (see §9 E-2). |
| **3. Recording environment provenance as evidence** | **NO CHANGE REQUIRED** | Evidence/run-evidence layer | Pure evidence generation, already inside the existing envelope: plan Step L's package list is a floor ("containing: …"), plan S24 is "Tracked pre-live evidence package", C² §41 requires the entitlement-inventory digest and run-configuration digest, and `CANONICAL_CONTRACTS` §6 requires the run manifest to name "tool/runtime observations". Recording the discovered roots (worktree, `src`, python, python-runtime, model, synthetic, ffmpeg/ffprobe), the `tool_dependency_roots` (Homebrew Cellar paths **with versions**), the `python_dependency_roots`, and the output root — each with existence/resolution status — adds evidence, not authority. It is also required in substance by C² §42 ("retain and digest-bind raw evidence wherever this Part specifies retention"). No owner decision is needed for this item; it must **not** be bundled into E-3. |
| **4. Introducing a generation-identity scheme distinguishing old from new** | **NO CHANGE REQUIRED** | Spec + shared-contract identity model; plan parameter | The authority already mandates distinct run/attempt identity and forbids mutating an earlier run: `CANONICAL_CONTRACTS` §1 ("Retries are new attempts") and §6 ("Failures and omissions are outputs, not absent rows"; idempotency key separate from attempt ID), impl-spec v1.1 §2 ("creates a new run and never mutates an earlier run") and §6 ("Failed attempts are sealed, new attempt IDs use `retry_of`"), ADR D29 ("Preserve failures and require a new versioned run"), C² §16 ("run identity" may legitimately vary) and §27 rule 4 (per-run binding). The plan's `<run_id>` directory parameter (S24) is the existing implementation hook. The only plan-layer nuance is that Task 20's five-identity model is written for *one* generation and says "package once"; that is a naming consequence of item 2's plan change, not a separate authority change. |
| **5. Any normalization of environment-versioned inputs** | **NO CHANGE REQUIRED — and NOT AUTHORIZED as a remedy** | Spec §36 (repeatability normalization), owner ruling (P0), spec §28 (no widening) | The only normalization the authority permits is C² §36's "**repeatability normalization limited to explicitly run-variant paths** — only the entries that legitimately differ between in-run repetitions may be normalized, and they must be named explicitly rather than by pattern" — i.e. *in-run repetition observation* normalization of environment key/values, not build-input rewriting. Normalizing the entitlement-render inputs (e.g. stripping Homebrew Cellar versions or canonicalizing roots) would either (i) change the rendered policy relative to the real environment — producing an entitlement inventory that no longer describes the signed app (C07) and risking a read grant that is broader or non-functional — or (ii) synthesize inputs to hit a recorded hash, which the owner ruling already forbids ("further search would be exactly that", ledger 304–306; "must not be replaced", 239–243). No authority change can make this legitimate. The correct lever is **input retention**, not normalization. |

**Which of these is not an authority change at all:** items **3** (environment provenance), **4**
(generation identity) and **5** (normalization — which is not an available authority lever at all)
are **not authority changes**. Item **1** is an evidence/build action enabled by an owner
authorization, not a change to any governing document. Only item **2** is a governing-document
change, and it is confined to the **plan** layer.

---

## 8. Stale-metadata hygiene

### 8.1 The rule applied

1. **Later owner act + verified Git state control older metadata.** `STATE_MAINTENANCE_PROTOCOL`
   §1: layers are ordered, and "When layers conflict, move upward in this list and verify
   repository evidence." `docs/INDEX.md` lines 23–24: "Current verified repository evidence and
   explicit user authorization always supersede a stale handoff summary."
2. **A status/metadata line is not a normative clause.** When an old *status row* ("awaiting
   owner approval") conflicts with a later *owner authorization recorded in a run ledger*, the
   owner act wins; the older document's normative clauses remain binding except where the later
   owner act supersedes them.
3. **A frozen approved artifact must not be edited to fix its own stale metadata.** If a
   document's blob is the approved identity (plan revision 9 = `f6b89017…`, C² §28 semantics =
   `2869bae5…`), editing it to correct a status row *destroys the approval evidence*. The stale
   wording is therefore **preserved by design** and must be read against the later ledger entry.
4. **Distinguish authority problems from documentation-hygiene problems.** A conflict is an
   **authority problem** only if the two statements cannot both be honoured in a way that changes
   what work is permitted. It is a **hygiene problem** if the governing artifact and the enabling
   authorization are consistent and only a self-description lags.

### 8.2 Concrete conflicts found

| # | Conflict | Evidence | Classification |
|---|---|---|---|
| 1 | v3 plan revision-history row 9 says "*(this revision)* \| **awaiting owner approval**" (plan line 28) while the 20260915 ledger records "**Approved plan:** … blob `f6b89017…`, revision 9" and "Owner authorization: pre-live implementation scope of the revision-9 … plan, Tasks 1–20" (ledger 346–347, 339–341). The plan blob at base **equals** the ledger's recorded approved blob. | plan line 28; ledger 339–347; `git hash-object` = `f6b89017…` | **Documentation hygiene.** The approved artifact is byte-identical to base; only its self-description is stale. Do **not** edit (editing changes the approved blob and would destroy the approval evidence). |
| 2 | `COORDINATOR_STATE.md` line 28 says `STAGE_B_C2_V3_IMPLEMENTATION_PLAN_REVISION_9_AWAITING_OWNER_APPROVAL` and "**Implementation is NOT AUTHORIZED** and the plan must not be executed"; line 17 says implementation remains NOT AUTHORIZED. The 20260915 ledger records the owner authorization and Tasks 1–20 were in fact executed (commits `de9085b` … `368796d`). `COORDINATOR_STATE.md` was last touched at `7de380f` (2026-09-14), i.e. **before** the 2026-09-15 authorization. | `COORDINATOR_STATE.md` 17, 28; `git log -- docs/gates/gate0/COORDINATOR_STATE.md` | **Documentation hygiene** (a stale current-state projection), but with a **coordination hazard**: it is the coordinator's own authority statement and could cause a fresh agent to halt. Fix belongs to a bookkeeping/closeout commit or the independent reconciliation agent — not to this REVIEW_ONLY lane. |
| 3 | C² spec Part I §2 says "This document is a **candidate specification submitted for owner review**… Until the owner accepts it, the Stage-B v1 contract remains the active contract" (lines 63–66) and §23 says "This specification is complete and awaits **owner review**" (lines 1012–1015), while the document header says "**FINAL-APPROVED BY THE OWNER; GOVERNING SPECIFICATION**" (line 4) and §45/§51 govern. | spec 63–66, 1012–1015 vs 4, 1613–1619, 1772–1784 | **Documentation hygiene by design.** Part I is declared an archived revision record ("Part I (revision-4 record) … is preserved" / "Part I above is the revision-4 record and is preserved verbatim", lines 1070–1073, 1608–1611); Part III is normative. Must not be edited. |
| 4 | `docs/implementation-spec-v1.1.md` header says "`GATE0_SPEC_DRAFT — REVIEW REQUIRED; IMPLEMENTATION NOT APPROVED`" and the erratum says "`READY FOR EXPLICIT USER EXECUTION APPROVAL`", while `AGENTS.md` r2 calls them "the current approved-for-planning Gate-0 implementation specification handoff" and r14 records that "The user has explicitly authorized a narrow Gate-0 Implementation Specification v1.1.1 erratum only", and `docs/gate0/implementation-receipt.md` exists. | impl-spec-v1.1:3; erratum:3; AGENTS.md r2/r14 | **Documentation hygiene.** AGENTS.md (later, and repository guidance) + the receipt record the authorization. Non-blocking here: neither v1.1 nor v1.1.1 contains the entitlement-render or Stage-B C² requirements at all. |
| 5 | **Newly found, not previously recorded:** v3 plan **Global Constraint 2** says "rendered entitlement policy **byte-identical** (**Task 3 step 7**)", but Task 3 Step 7 is the commit step ("Step 7: Commit — `git commit -m "feat(stage-b): add Mode-A execution_mode…"`"). The pointer is **dangling**, so the plan has **no operative byte-identity body** other than Task-20 Step D clause 1 and the Task-16/`conftest` *synthetic* test constant (`BASELINE_ENTITLEMENT_SHA`). The ledger's recorded plan-defect list B2-1…B2-26 does not include this item. | plan line 71; plan Task 3 Step 6 (line 647) and Step 7 (line 648, the commit step); ledger B2 heading list | **Documentation hygiene, but load-bearing in the authority analysis**: it confirms that the historical-literal byte check lives *only* in Task-20 Step D (a procedural step, not an executable oracle) and in *test fixtures* — not in production code. `grep -rn "c6e5d058"` over the tree finds only: plan lines 40, 1653, 1908, 1995; the 20260915 ledger; the 20260913 ledger (line 1030); the v2 receipt doc (`docs/gate0/macos-stage-b-c2-v2-receipt.md:117`); the tracked v2 target-safety artifact; `tests/gate0/conftest.py:141`; and `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py:32`. **No `src/` or `scripts/` code pins it.** |
| 6 | `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` contains **no** Stage-B / C² / v3 / entitlement state at all (grep for `stage-b`, `C²`, `hostname`, `entitlement` returns zero matches); it still describes the real Gate-0 Linux-host `BLOCKED_PREREQUISITE` frontier. | grep over `01_CURRENT_STATE_AND_HANDOFF.md` | **Documentation hygiene.** The Stage-B C² frontier was recorded in run ledgers rather than reconciled into the global handoff, contrary to `STATE_MAINTENANCE_PROTOCOL` §3's update triggers. Verified Git state and the ledger control (`docs/INDEX.md` 23–24). |
| 7 | `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md` header status is "`DESIGN SPEC FOR USER REVIEW`" while C² §3.1 states it "**Remains authority** for the Stage-B security property, profiles, and prohibited mechanisms". | native design lines 1–8; C² §3.1 lines 94–102 | **Documentation hygiene.** C² (later, owner-approved) fixes the status explicitly. Note also that this design contains **no** byte-identical entitlement-policy digest requirement (grep for `byte`/`entitlement` yields only "no outgoing/incoming network entitlements" and "code-signing/entitlement identity and reproducible attestation") — so it cannot be the source of the historical-literal check. |

**No conflict found that is an authority problem.** In every case the governing artifact and the
enabling authorization are mutually consistent; only self-descriptions lag. The practical rule for
the recovery run: **read the plan and spec through their later owner rulings and verified blobs,
never through their own status rows.**

---

## 9. Owner decision shape (exact, minimal, non-bundled)

Three decisions. Only the third changes what work is permitted. Each carries an explicit scope
boundary.

### E-1 — Close the historical generation as failed, with no retro-edit

- **Type:** Yes/No. **Recommend: YES.**
- **Question:** Do you rule that the 2026-09-15 pre-live generation is **terminal and closed as
  failed** at `GOAL_BLOCKED_TECHNICAL` / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`,
  recorded as a **sealed failed attempt** in a new terminal-disposition record?
- **Authorizes:** the recording of that terminal disposition in a distinct new record/commit; the
  use of a new generation identity for the recovery attempt; and treating the failed generation's
  uncommitted Steps F–J artifacts as **non-reusable**.
- **Does NOT authorize:** replacing, relaxing, re-freezing or retiring the baseline
  `c6e5d058…` **as that generation's recorded value**; editing the plan, the C² spec, the
  20260915 ledger, or any historical receipt/fixture/test; claiming the failed generation's
  Step-M package (it was never created); treating the failed generation's `VALIDATED`
  target-safety artifact (`3393a386…`) or app digest as governing; any live probe.

### E-2 — Interpret C² §28's "byte-identical rendered entitlement policy" (spec layer)

- **Type:** A/B. **Recommend: A.**
- **Question:** Which reading of C² §28 governs?
  - **A (recommended, no spec change):** §28's byte-identity is a **mode/unchanged-renderer
    invariance** property — the Mode-A re-sign must not alter the rendered policy — and is *not* a
    requirement to reproduce a specific historical rendered digest across differing host
    environments. Under this reading, §28's own next sentence controls: "A **new executable/app
    digest is expected** and must create a **new** target-safety and repeatability binding rather
    than pretending the previous digest still governs. The previous digest's receipts and
    artifacts are preserved as historical."
  - **B (larger change):** §28 requires reproduction of a specific historical rendered digest
    across environments. Under this reading a **NARROW SPECIFICATION AMENDMENT** — a new C²
    revision (revision 7) replacing §28's clause with a generation-local byte-reproducibility rule
    — is required, and it must be reconciled with §28's "new app digest is expected" sentence and
    with §36's explicit run-variant normalization allowance.
- **Authorizes (A):** nothing beyond confirming the existing spec text; no revision is created.
- **Authorizes (B):** a spec-only revision 7 of the C² document; Parts I–III preserved; the v3
  envelope, C13/C15/C12, target-safety semantics, v1/v2 freeze and shared contracts untouched.
- **Does NOT authorize (either branch):** any change to C15/`VALIDATED` derivation, the v3
  envelope or verdict walk, the v1/v2 freeze, or `CANONICAL_CONTRACTS`/`GATE_0_EXPERIMENT_CONTRACT`.

### E-3 — Authorize generation B and fix Step D's assertion for it (plan layer)

- **Type:** Yes/No on authorization, plus A/B on mechanism. **Recommend: YES / mechanism 1.**
- **Question:** Do you authorize a **new, distinctly identified pre-live generation B** under
  v3-plan Task 20's pre-live envelope, and rule that **for generation B only** Task-20 Step D
  clause 1 is satisfied by **generation-local byte reproducibility**, namely:
  1. the discovery/render **input set** is captured, tracked, and digest-bound **before** the
     render that is asserted (all discovered roots, `tool_dependency_roots` with Homebrew Cellar
     versions, `python_dependency_roots`, output root, each with existence/resolution status);
  2. the rendered entitlement policy is **byte-reproducible** from that retained input set
     (re-render invariance within generation B, verified by repetition);
  3. the C² §28 content invariants hold unchanged — approved signing leaf, unchanged bundle
     identifier, unchanged designated-requirement form, renderer takes no mode input,
     `network.client`/`network.server` absent, `app_sandbox: true`, no widening;
  4. the historical baseline `c6e5d058…` is **preserved** as generation A's record and is **not a
     pass condition** for generation B; the digest delta and its cause (Homebrew Cellar
     version-encoded paths, output root, absent model root) are recorded as environment
     provenance;
  5. generation B carries its own run-config bytes/digest, its own v3-bound target-safety artifact
     and `VALIDATED` derivation, its own app digest, its own source identity, and its own single
     evidence-package commit whose direct parent is its own frozen substantive candidate?
- **Mechanism choice:**
  - **M1 (recommended, narrowest):** an **owner ruling** that supersedes Task-20 Step D clause 1
    for generation B; the frozen plan file stays byte-identical at `f6b89017…`. Precedent:
    Owner Ruling B / D4 ("the frozen historical implementation plan is **not** rewritten").
  - **M2:** issue plan **revision 10** (a **NEW IMPLEMENTATION-PLAN GENERATION**) with the same
    replacement in Task 20 Step D, preserving revision 9 in Git history.
- **Authorizes:** the pre-live Steps A–M topology for generation B only; a new generation
  identity; input retention; environment-provenance evidence; a generation-local frozen
  entitlement baseline; a fresh substantive-candidate freeze and the single evidence-package
  commit bound to it.
- **Does NOT authorize:** the live v3 signed probe (still requires the separate Step-P
  authorization naming the certified candidate, app digest, entitlement digest, source-identity
  digest, run-config digest, target-safety artifact, target literal and live scope); any
  entitlement or signing widening; **normalization of the entitlement-render inputs**; reuse of
  generation A's baseline as a pass condition or of generation A's artifacts; any change to
  v3 predicates, C13/C15/C12, precedence, the terminal sweep, or shared contracts; Gate promotion;
  protected/archive media; provider/cloud/model/dependency activity.

**Why only these three, and why not fewer:** E-1 is needed because the failed generation cannot be
silently overwritten and its closeout must be an owner-recorded terminal disposition. E-2 is needed
because the *only* way a spec amendment becomes necessary is if the owner reads §28 as
cross-environment byte-identity; the owner is the sole authority for that reading, and the answer
determines whether the change set stays inside the plan layer (A) or reaches the spec layer (B).
E-3 is the single decision that actually unblocks work. **Environment provenance (§7 item 3),
generation identity (§7 item 4) and normalization (§7 item 5) are deliberately *not* owner
decisions — they are evidence, an existing parameter, and a prohibition respectively.**

---

## 10. Direct answer to the lane question

**The minimum legitimate authority change is a single owner ruling at the plan layer: close the
2026-09-15 pre-live generation as a sealed failed attempt (no file rewritten) and, for a new,
distinctly identified pre-live generation, supersede Task-20 Step D clause 1 so that
byte-reproducibility is asserted generation-locally from that generation's own retained,
tracked, digest-bound render inputs — with C² §28's content/mode invariants unchanged, the
historical baseline `c6e5d058…` preserved as generation A's record, and generation B carrying its
own run-config, app, source-identity, target-safety and evidence-package identities.**

No C² spec amendment is required *on the recommended §28 reading* (E-2 = A); if the owner adopts
reading B, one narrow spec revision is added. No architecture decision is reopened. No shared
contract changes (`SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED` maintained). No C13/C15/C12, v3
envelope, v1/v2 freeze, or target-safety semantic changes. No normalization of
environment-versioned inputs is required or permitted. Creating the new generation itself is
**not** an authority change — it is evidence generation under an existing identity model.

---

## 11. `NOT_OBSERVED` items

| Item | Status |
|---|---|
| `effective_model` / `effective_reasoning` as exposed by the runtime | `NOT_OBSERVED_VIA_RUNTIME_SURFACE` (only `DSH_HOME`, `DSH_SESSION_ID`, `DSH_SHELL`, `DSH_WEB_URL` are exposed) |
| Existence of generation A's staged, deliberately-uncommitted artifacts (`docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/run-config.json`, the v3 target-safety artifact digest `3393a386…`, the `.stage-b-build` discovery/render products) | `NOT_OBSERVED` — `docs/gate0/runs/` does not exist at the frozen base; the controller worktree `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` is outside this lane's read scope. Lane C owns that inventory. |
| The historical **value-level** diff of the baseline plist against the current render | `NOT_OBSERVED` — the baseline plist bytes are not retained anywhere (ledger 249–255, 312–317); only the digest is recorded and was corroborated by the pre-rebuild capture. |
| Whether the original render/discovery input set exists anywhere on the host | `NOT_OBSERVED` (ledger 259–271 records a bounded search that found none; that search is generation A's, not independently re-run by this lane — no live probe, no filesystem sweep outside the worktree was performed). |
| The current host's Homebrew Cellar versions / `tool_dependency_roots` | `NOT_OBSERVED` — this lane performed no host discovery (prohibited: no live probe, no build). |
| Any governing `docs/agent-runs/run-20260919-…/ledger.md` for this run | `NOT_OBSERVED` — not created at the frozen base or on the sibling lane branches inspected. |
| Content of sibling lanes A–D and F | `NOT_OBSERVED` (deliberately not read, to preserve lane independence) |
| `docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review-revision-2.md` read in full | Not read in full; only grep-level evidence used, and every Package-1+ claim above is sourced from C² spec §25/§28/§43/§0 revision-history row 5 instead |
| `C12` live observation, real App-Sandbox lifecycle/census feasibility, Stage-B `CERTIFIED_CANDIDATE_SHA`, Gate promotion | `NOT_OBSERVED` — unchanged by this lane; Stage B remains `NEEDS_WORK`; maturity `M3_SYNTHETIC_READY` |
| Any independent verification of the sibling/coordination state beyond verified Git objects at `425d4b1` | `NOT_OBSERVED` |

## 12. Evidence classes used

Every claim in this memo is `MEASURED` (git object IDs, file-line citations, environment
inspection, grep counts) or `EDITORIAL_INFERENCE` (the authority layering, precedence reading,
minimum-change classification and owner-decision shape — interpretations of measured text, not
runtime observations). No `MATCHED`, `VISUALLY_OBSERVED` or `AUDIO_OBSERVED` claim is made.
`NOT_OBSERVED` is used only as the availability/status condition defined in AGENTS.md rule 6, never
as an evidence class.

---

## 13. Verdict (one line)

**The minimum legitimate authority change is an owner ruling confined to the plan layer — sealing
the 2026-09-15 generation as failed without rewriting it and superseding Task-20 Step D clause 1
for a new, distinctly identified pre-live generation whose entitlement render is byte-reproducible
from its own retained, tracked inputs — with no C² spec amendment (on the recommended §28
mode-invariance reading), no architecture, contract or shared-contract change, and no
normalization of environment-versioned inputs required or permitted.**
