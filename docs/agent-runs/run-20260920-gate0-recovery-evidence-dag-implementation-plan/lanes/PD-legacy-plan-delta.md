# PD-legacy-plan-delta — Revision-9 Plan vs Revision-7 Evidence-DAG Spec Reconciliation Memo

**Lane id.** `PD-legacy-plan-delta`
**Run id.** `run-20260920-gate0-recovery-evidence-dag-implementation-plan`
**Lane branch.** `agent/run-20260920-gate0-recovery-evidence-dag-implementation-plan/PD-legacy-plan-delta`
**Worktree.** `<repo-root>/../video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-implementation-plan/lanes/PD-legacy-plan-delta`
**Write mode.** `REVIEW_ONLY` — exactly one file written (this memo). Neither subject edited, nothing else modified, no push, main checkout untouched.
**Base SHA.** `8a5e4fd91d85b19218687c425a6a579cacb72a9d` (lane HEAD at start and at memo commit).
**Model/reasoning contract.** `deepseek-flash` / reasoning `high`. No nested delegation performed.
**Reported to.** parent agent `session-7d35666e-50d5-4d4e-9943-9435168c703c`.

**Subjects (both read at the base; neither modified).**

| Subject | Path | Frozen identity |
|---|---|---|
| CERTIFIED revision-7 Evidence-DAG spec | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | subject commit `9c9d1f7e63b7015cf628aadfd493210a430c02f7`; blob `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`; sha256 `c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b`; 1494 lines |
| FROZEN revision-9 v3 implementation plan (HISTORICAL; must not be edited) | `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` | blob `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f`; sha256 `e7806754693141c58ef298010a66a70944952469b3a72d5632d886faa7991c5c`; 2311 lines |

Both blob ids were re-derived in this lane (`git rev-parse 9c9d1f7e…:<spec-path>` and `git hash-object <plan-path>`) and **match** the task-statement values exactly. All line references below are line numbers in the two files above.

**Verdict (one line).** `NOT_RECONCILED` — revision 9 is not an implementation of revision 7 and cannot be amended into one; a bounded subset of its tasks is transplantable as prerequisites, but its identity, measurement, target-safety, privacy and gate assumptions are all overridden.

---

## 1. What revision 9 is, and what its own governing spec is

Revision 9 is the frozen C² **v3 envelope** implementation plan (`stage-b-app-sandbox.v3` / `stage-b-worker.v3`). Its declared spec is **C² revision 6**, not the Evidence-DAG design (plan line 11: "**Spec:** revision 6, FINAL-OWNER-APPROVED, semantic blob `2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7`"). Revision 7 preserves C² rev-6 and the revision-9 plan byte-unchanged (spec §1 table lines 43–44; §2.2 lines 166–171), so the *governing contract* of rev-9's envelope survives; what does **not** survive is rev-9's **evidence identity and measurement model**, which revision 7 replaces wholesale.

Revision 9 declares no DAG, no seal, no Tier-1 gate and no verifier-derived authority: literal searches of the plan for `seal`, `Tier-0`, `Tier-1`, `OD-1`, `STANDING`, `supersession`, `generation_applicability`, `TARGET_SAFETY_NOT_VALIDATED` and `--app` all return **zero** hits. Its evidence model is a producer-written `docs/gate0/runs/<run_id>/run-evidence.json` plus a producer-supplied `app_digest` (Task 16 line 1683; Task 20 Steps E/L lines 1910, 1940).

---

## 2. Task-by-task classification (Task 1 … Task 20)

Class key: **KEEP** = still required essentially as-is; **ADAPT** = still required but its design/assumptions change; **SUPERSEDE** = replaced by a different revision-7 mechanism; **OUT_OF_SCOPE** = not part of the Evidence-DAG implementation as scoped (live-probe or Generation-B execution step).

| Task | What it builds (one line) | Class | One-line reason (spec §) |
|---|---|---|---|
| **1** | v3 discriminators + closed `EXECUTION_MODES` / `ASSERTED_STAGE_VOCABULARY`, `ENVIRONMENT_ALLOWLIST_V3`, v3 JSON schema, `make_v3_receipt` factory (plan 127–273). | **KEEP** | `execution_mode` is an explicitly retained producer-authored `S3` field and is bound by P24 envelope acceptance; no rev-7 rule changes the v3 vocabularies (§7.3, §7.4, §5.2 P24, §14.2 row 17). |
| **2** | `validate_stage_b_v3_receipt` — v3 envelope validator banning producer-authored derived fields and requiring C4 PID primitives (plan 277–438). | **KEEP** | Its `V3_FORBIDDEN_DERIVED_FIELDS` ban (incl. a producer `target_safety_state`) enforces rev-7's no-producer-authored-security-truth rule (§7.1, §7.4, I-8). |
| **3** | Mode-A `execution_mode` in Swift `RunnerConfig`, mode-sensitive `validate(fileManager:)`, census ingest + post-cleanup liveness (plan 442–649). | **ADAPT** | `execution_mode` stays (§7.3); but the build destination / caller-selected bundle channel is removed (§8.1) and the census/lifecycle is not a rev-7 node (§3.1), so the mode-sensitive path checks must never become an identity channel. |
| **4** | `macos_stage_b_source_identity.py` — mode-scoped executed-source manifest + digest, Git/interpreter/bytecode/safe-path identity (plan 652–772). | **KEEP** | This is the prerequisite for rev-7 node `S4` (`SOURCE_IDENTITY`): pre-build, bundle-independent tool/source and version identity (§3.1 line 204). |
| **5** | v3 worker — lazy Stage-A import, network-only isolation, required `asserted_stage`, `final_descendant_observation`, `spawn_log` seam, C4 primitives, typed filesystem ops (plan 775–1288). | **ADAPT** | Producer code is preserved by §2.2, but the worker receipt is not a rev-7 evidence surface and must not author the measurement subject; the seal must precede any post-build measurement or repeatability walk (§4.2 N4b, §9.3). |
| **6** | `--certification-surface {legacy,v3}` dispatcher with v1/v2 historical non-promoting wrappers (plan 1291–1364). | **KEEP** | Version-local vs current-eligibility separation is compatible with rev-7, which requires the rev-9 plan byte-unchanged and re-hashes it in V-21 (§1 line 44, §15 V-21); its "certification" may not substitute for the `N8` gate (§14.2). |
| **7** | v3 predicate `worker_integrity` — worker namespace/run-id/status/identity/asserted-stage echo + five network-row binding (plan 1371–1375). | **ADAPT** | The envelope-binding intent survives but must be re-expressed as a producer echo checked against **verifier-derived** values; rev-7 defines no worker-envelope node or predicate (§7.1, §7.2, §3.1, §5.2). |
| **8** | v3 predicate `c4_lineage` — derive the App-Sandbox boundary from primitive PIDs plus a retained OS record (plan 1377–1381). | **OUT_OF_SCOPE** | rev-7 defines no C4 node, predicate or failure code; the subject is a live-probe OS record, not Evidence-DAG content (§3.1, §5.2, §13.1). |
| **9** | v3 predicate `lifecycle` — outer lifecycle closure with a genuine orphan census bound to the worker PID (plan 1383–1387). | **OUT_OF_SCOPE** | No lifecycle node/predicate exists in rev-7 (§3.1, §5.2); rev-9 itself defers real census feasibility to the live run (plan line 2015). |
| **10** | v3 predicate `filesystem_c16` — typed `deny_root_read` operation with recomputed raw evidence (plan 1389–1393). | **OUT_OF_SCOPE** | No filesystem/C16 node or predicate exists in rev-7 (§3.1, §5.2); it is a runtime probe artifact. |
| **11** | v3 predicate `prohibited_actions` — eight declared boolean keys closed without performing any prohibition (plan 1395–1399). | **SUPERSEDE** | rev-7 replaces entitlement-widening control with B1/P7 plus the closed `PERMITTED`/`PROHIBITED_ENTITLEMENT_KEYS` allowlist P10 (§5.2, §9.7, §14.2 rows 7 and 9); the other seven action keys have no rev-7 counterpart. |
| **12** | v3 predicate `environment` — C5/C6/C7 closure by allowlist on the measured key set (plan 1401–1405). | **OUT_OF_SCOPE** | rev-7's input discipline is the closed `S1` render-input field set, not an environment-closure predicate (§12.2; §5.2 has no C5/C6/C7 row). |
| **13** | v3 predicate `stage_a` — allowlisted Stage-A provenance surface (plan 1407–1411). | **OUT_OF_SCOPE** | rev-7 records Generation A by reference in `S0` and never launders it (DR-8); no Stage-A provenance predicate exists (§3.1 S0, §2.2 DR-8, §5.2). |
| **14** | v3 predicate `source_identity` — bind every executed-source field and emit `verification_source_identity` (plan 1413–1417). | **ADAPT** | Source identity is retained, but rev-7 requires it **pre-build and bundle-independent**, pinned in `S7`, with **no post-build value in `S4`** (§3.1 line 204; P11, P18a). |
| **15** | v3 verdict — terminal sweep, lazy bands, `V3_PREDICATE_ORDER`, `INVALID_RECEIPT`/`NEEDS_WORK`/`PASS` (plan 1421–1639). | **ADAPT** | rev-7's precondition is the machine-evaluated `N8` gate, recorded by the verifier role as `tier1_gate_state` in `S11`; a version-local verdict must never be presented as the certification authority (§14.2 lines 1250–1253; §4.1 N8). |
| **16** | v3 assembler, controller, target-safety v3 binding, tracked `run-evidence.json` package (plan 1643–1701). | **SUPERSEDE** | The caller-supplied controller path and the producer `run-evidence` package are replaced by the `S7`/`S9`/`S13` additive chain (§8.1, §9.1, §9.6), and the target-safety v3 binding is removed and deferred (§14.4). |
| **17** | `compare_stage_b_v3_receipts` — v3 repeatability with explicit run-variant normalization (plan 1705–1756). | **ADAPT** | Reproducibility survives only as `bytes(re-render) == S2`, "necessary but strictly weaker" than B1 and never a B1 satisfier (§10.2, §11); signed-bundle digest comparison is unsatisfiable (§8.5). |
| **18** | Falsifier sensitivity audit suite — 25 governing-requirement falsifiers with sabotage checks (plan 1760–1806). | **ADAPT** | The sensitivity methodology is retained (rev-7 requires each check to produce its own expected result, §15; §14.2 requires named commands), but the 25 falsifiers are keyed to predicates rev-7 does not define and must be re-derived against P1–P25 / V-1–V-21. |
| **19** | Legacy regression — v1/v2 fixtures byte-preserved and never promoted (plan 1810–1874). | **KEEP** | It enforces exactly the authority-immutability rev-7 depends on (V-21; §1 lines 43–46) and DR-8's no-laundering rule. |
| **20** | Pre-live certification frontier — freeze substantive SHA, rebuild/re-sign, generate target safety, package once, certify, STOP for live authorization (plan 1878–1985). | **OUT_OF_SCOPE** | rev-7 authorizes no implementation, plan, live probe or generation execution (§1.2, §14.1) and replaces a procedural frontier with the 21-row machine gate ("There is no procedural Tier-0 Generation-B execution path", §2.2 DR-3/OD-6, §14.2); its `VALIDATED` requirement is the false prerequisite §14.4 forbids. |

**COUNTS = KEEP 5 / ADAPT 7 / SUPERSEDE 2 / OUT_OF_SCOPE 6 (20 total).**

---

## 3. Unsafe / obsolete revision-9 assumptions (with quotations and line numbers)

### 3.1 Producer-authored path identity and the `--app` selection channel

**Rev-9 text (plan).** Task 20 Step E, line 1910: "`- [ ] **Step E — establish the app digest** (`sha256` of the signed bundle).`" The subject is the producer's own build output at a producer-chosen location. The controller that receives it is retained and modified: line 97 maps `S11` = `scripts/stage-b-signed-controller.py` ("v3 assembly, Mode-A plumbing, capture, run-evidence writer, repeatability. | Modify"), and Task 16 line 1645 modifies it. The resulting package records the producer-supplied value: line 1683 `write_run_evidence(tmp_path, run_id="r1", run_config=v3_run_config, app_digest="a" * 64, …)` and line 1691 lists `"app_digest"` among the recorded keys.

**Literal finding.** The plan contains **no** occurrence of `--app`; the unsafe channel is present *structurally* (a retained caller-path controller plus a producer-measured bundle digest), not as a literal token. Marked **PARTIALLY_OBSERVED**.

**Rev-7 text that overrides it.** §8.1 lines 528–531: "The build/sign step writes the signed bundle **directly into a destination the verifier constructs** … The destination is **never** supplied by a caller `--app`-style argument and **never** derived from a producer-authored `S3` value; that selection channel is **removed**." §5.2 P6 line 418: "The measurement subject is commit `B` alone, read from the object database; no caller-supplied argument and no producer-authored path selects it." §14.3 lines 1306–1307 measures the base as still unsafe: "the controller requires a caller-supplied bundle path (`scripts/stage-b-signed-controller.py:544`, `add_argument(\"--app\", required=True)`); the producer emits its bundle path and nothing captures it (`scripts/stage-b-build-app.sh:23`, `echo \"$APP\"`)". §3.1 line 206 names `S9` "**the one lawful measurement subject**".

**Consequence.** Executing rev-9 as written yields `SIGNED_BYTES_NOT_VERIFIER_DERIVED` (§13.1).

### 3.2 Pre-seal measurement — measuring the build output before the seal exists

**Rev-9 text.** Task 20 lines 1882–1883: "**Dependency-safe ordering (R5-7).** The evidence package must bind the target-safety artifact and `target_safety_state`, so generation and derivation MUST precede the single packaging commit." Step D line 1906: "rebuild and re-sign from that SHA"; Step E line 1910: "establish the app digest (`sha256` of the signed bundle)"; Step I line 1927: "generate the v3 target-safety artifact OFFLINE from exactly those bytes and the final app/source identities".

**Rev-7 text that overrides it.** §4.2 `N4b`, line 292: "**SEAL**: must complete before any launch, retry, entitlement extraction used as evidence, post-build verifier measurement, or repeatability walk". §4.1 `N4`, line 276: "Build/sign into the verifier-constructed sealed destination, then seal: sub-order `N4a ≺ N4b`". §9.3 line 772: "The execution order inside the result boundary is `measurement (S8) ≺ S11 ≺ S12 ≺ S10 ≺ S13`." §11 line 994: "Retained member vs commit object | **byte-exact**: re-read from `B`'s tree | reading the mutable destination".

**Consequence.** Every measurement rev-9 takes at Steps D/E/I precedes the seal and therefore has no lawful subject in rev-7; rev-9 would materialise build-output evidence whose identity home does not exist.

### 3.3 The old entitlement-reproducibility assumption (byte-identical signed bundle / re-sign reproducibility)

**Rev-9 text.** Line 71: "2. **No entitlement or signing-policy widening**; rendered entitlement policy **byte-identical** (Task 3 step 7)." Line 40: "Baseline rendered entitlement policy sha256 | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`". Task 20 Step D lines 1906–1908: "rebuild and re-sign from that SHA … require the rendered entitlement policy digest to equal the baseline `c6e5d058…` **byte-for-byte**; require `network.client` and `network.server` absent; require the designated-requirement form unchanged." Task 16 line 1654: `SIGNING = {"signature_status": "VALID", "identity": APPROVED_CN, "designated_requirement": DR_FORM}`; lines 1658–1659: `REPEATABILITY = {"app_digest": "a" * 64, "signature_identity": APPROVED_CN, "entitlements_digest": BASELINE_ENTITLEMENT_SHA}` — the repeatability subject is the whole signed-bundle digest. Coverage matrix line 1995: "§28 Swift/re-sign; entitlement invariant | 3, 20 | byte-equality + identity guards | baseline `c6e5d058…`".

**Rev-7 text that overrides it.** §8.5 lines 697–699: "Byte-reproducibility of a signed bundle is unsatisfiable by construction, because the CMS `SignedData` carries an authenticated `signingTime` attribute and there is no `SOURCE_DATE_EPOCH` equivalent for `codesign`." §8.5 lines 691–694: "The retained CodeDirectory digest is **stable against CMS signing-time variation when all CodeDirectory inputs remain identical**. It is **not** universally \"re-sign invariant\", and that phrase must not be used: a changed `Requirements` blob, entitlement set, code page, or other CodeDirectory input **may change** the digest." §8.5 lines 715–716: "The CMS blob digest is **not** signing-time stable — it changes on every re-sign — so it is retained as a retain-only seal-time measurement … and must never be used as a stable identity term." §10.2 lines 931–932: "Generation-local reproducibility (`bytes(re-render) == S2`) is **necessary but strictly weaker** than B1 and has no substitution relation to it." §11 line 995: "Generation-local reproducibility | `bytes(re-render) == S2` — necessary, strictly weaker than B1 | presenting it as a satisfier of B1". §10.5 lines 978–982 lists as sentences that "are all **false about this design** and must never be written": "the signature protects the bundle", "B1 may be parameterized by a generation-scoped ruling".

**Consequence.** rev-9's live repeatability expectation over `app_digest` is unsatisfiable; and any presentation of generation-local reproducibility as satisfying B1 is forbidden.

### 3.4 Absence of a retained `S9` seal in rev-9

**Literal finding.** `seal` occurs **zero** times in the plan. Rev-9's only post-implementation commit is Task 20 Step M, lines 1942–1953: "commit that entire package ONCE as the evidence-package identity" (`git add docs/gate0/runs/ docs/gate0/macos-stage-b-c2-v3-receipt.md`), guarded by `test "$(git rev-parse "${PRELIVE_EVIDENCE_PACKAGE_SHA}^")" = "$SUBSTANTIVE_IMPLEMENTATION_CANDIDATE_SHA"`. It is a docs-only commit whose parent is the substantive candidate.

**Rev-7 text that overrides it.** §3.1 line 206 defines `S9` `SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL` (commit `B`) as "the privacy-reduced projection of the build output `N4a` produced; **the one lawful measurement subject**", owner **verifier**. §9.1 line 754: "`S7` is **one commit** whose parent is `S0`'s commit, adding **exactly** the four paths `{S1, S2, S3, S4}`." §9.6 lines 871–873: "`S13` is a pure-addition descendant with `parent(S9) = S7` and `parent(S13) = S9`. Mechanically, `git diff --diff-filter=MDRT --name-only S7 S13` is **empty**, and so are `S7..S9` and `S9..S13`". §3.2 lines 231–233 declares no conditional node; §8.3 lines 564–580 define the retained projection; §8.6 lines 705–713 define the two identity layers. §2.1 line 127 states "the sentence *\"the exact signed bundle is retained\"* is **false** and must never be written about this design."

**Consequence.** rev-9's `PRELIVE_EVIDENCE_PACKAGE_SHA` is not `S13` and there is no `S7` anchor, no `S9` seal, no `S8` extraction, no projection and no additive chain: `PREBUILD_ANCHOR_NOT_FROZEN`, `BUILD_OUTPUT_SEAL_NOT_FROZEN`, `EVIDENCE_PACKAGE_NOT_ADDITIVE` are all structurally unreachable in rev-9's model.

### 3.5 Owner-ruling / supersession / `STANDING` / `OD-1(b)`

**Literal finding — `NOT_OBSERVED`.** The plan contains **zero** occurrences of `OD-1`, `STANDING`, `supersession`, `owner-ruling`/`OWNER_RULING`, and `generation_applicability`. There is therefore no rev-9 text to quote on this axis: rev-9 never carried the `OD-1(b)` machinery, so it neither conflicts with nor protects against rev-7's prohibition.

**Rev-7 text that governs any successor plan.** §2.2 lines 147–160: "This revision deliberately carries **no** live `OD-1(b)` branch: 1. there is **no** generation-scoped owner-ruling artifact, **no** owner delta artifact, **no** ruling resolver, **no** branch selector, and **no** supersession machinery; 2. **no** producer-authored field can disable, weaken or re-target B1; 3. **no** field in any artifact of this design carries `od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`, `scope`, or a `STANDING` token". §2.2 DR-6 line 142: "`GENERATION_SCOPED_ONLY`. `STANDING` is not a member of any vocabulary, predicate or branch in this specification". §12.4 lines 1103–1113 is the structural proof; §15 V-18 line 1376 Class A is the field-scoped instrument.

**Consequence.** No rev-9 edit may re-admit these tokens. A successor plan must satisfy V-18 Class A. Two rev-9 fields sit adjacent to this rule and must be explicitly bounded: `execution_mode` (retained by P24) and `asserted_stage` (§3.7 below).

### 3.6 Tier-0 / procedural Generation-B execution assumption

**Rev-9 text.** Global Constraint 1, line 70: "**No pre-live live activity.** Pre-live authority covers code, unit/Swift/Python tests, **synthetic or mocked process-tree tests**, and (when implementation authority explicitly allows it) build/re-sign. It does **not** cover Stage-B network attempts, the dedicated hostname/resolver-shaped attempt, or any real signed worker run that would necessarily trigger those probes. **Pre-live certification must state that real App-Sandbox lifecycle/census feasibility is `NOT_OBSERVED`.**" Task 20 line 1878 is the procedural chain "freeze, build, generate target safety, package once, then STOP"; Step N lines 1964–1969 run `bash scripts/verify-workspace.sh` and "Dispatch independent read-only certifiers"; Step P lines 1977–1979 STOP for live authorization.

**Rev-7 text that overrides it.** §2.2 DR-3 / `OD-6`, line 139: "Generation B **must not** execute before the required Tier-1 machine enforcement exists and verifies. There is no procedural Tier-0 Generation-B execution path (§14.2)". §14.2 line 1250: "**`GENERATION B MUST NOT EXECUTE` until every row of `TABLE-TIER1-GATE` exists and verifies.** Every row is evaluated by a **named command with an expected result**; a producer-authored boolean, prose statement, or caller-supplied path satisfies no row." §14.2 lines 1296–1298: "This is **not** a no-code Tier-0 generation. It requires code, hence a new substantive candidate and its own certification, and it must land **before** any Generation-B freeze."

**Consequence.** rev-9's Task 20 Steps A–P are exactly the procedural path rev-7 removes; a human/agent certification wave plus `verify-workspace.sh` satisfies no `TABLE-TIER1-GATE` row.

### 3.7 `TARGET_SAFETY_NOT_VALIDATED` versus rev-7 §14.4 deferral

**Rev-9 text.** Task 20 Step J, lines 1929–1931: "**Step J — derive `target_safety_state` and require `VALIDATED`** … If it is not `VALIDATED`, STOP with `GOAL_BLOCKED_TECHNICAL`. Do **not** run the hostname attempt and do **not** weaken C15." Task 20 Step I line 1927 generates the artifact OFFLINE; Task 2 line 342 lists `target_safety_state` in `V3_FORBIDDEN_DERIVED_FIELDS` (so it must be a verifier-derived value, never a producer field); Task 15 line 1535 wires `"C15": lambda: predicate_c15(receipt, target_safety_artifact=target_safety_artifact)`.

**Rev-7 text that overrides it.** §5.2 lines 448–452: "**Target safety is not a predicate of this revision.** `TARGET_SAFETY_NOT_VALIDATED` is **removed**: … a `VALIDATED` state cannot be reached from a seal-derived inventory that comes into existence during the same generation. Target safety remains governed by C² rev-6 §11.5 / `C15`, and §14.4 states the re-entry trigger." §14.4 lines 1333–1336: "The offline artifact therefore cannot bind a digest of an inventory that does not yet exist, and `derive_target_safety_state` … can never return `VALIDATED` in A′. Installing a predicate on that basis would have installed a **false prerequisite** that blocks Generation B forever while claiming to gate it." §14.4 lines 1338–1341: "Target safety remains governed by C² rev-6 §11.5 and `C15` … this specification asserts **no** target-safety result of its own and creates no predicate, node or failure code for it." §14.4 lines 1343–1346 state the re-entry trigger (new predicate, new failure code, explicit lawful inventory home). §13.1 lines 1214–1216 remove the code.

**Consequence.** rev-9 Step J reproduces precisely the false prerequisite rev-7 removes. Executing it today either deadlocks at `GOAL_BLOCKED_TECHNICAL` or, if forced, installs a gate that can never pass. Rev-7's replacement is the C² `target_safety_validation_ref` carried in `S3` and accepted by P24 (§5.2 P24 line 438; §14.4 lines 1338–1341).

### 3.8 `generation_applicability` and other producer-declared applicability fields

**Literal finding — `NOT_OBSERVED` for `generation_applicability`.** The plan never declares such a field (zero hits). Rev-7 forbids it by name: §2.2 line 154 and §15 V-18 line 1376 Class A.

**Adjacent producer-declared applicability fields that rev-9 *does* carry, and how rev-7 treats them.**

1. `execution_mode` (plan lines 151, 201, 209, 424) — **retained**: §7.3 line 509 includes `execution_mode` in `S3`'s producer-authored set, and P24 binds its acceptance (§5.2 line 438; §14.2 row 17).
2. `asserted_stage` (plan lines 153–154, 209, 216, 322–325, 426–427) — **no rev-7 home**. `S3`'s declared echo set is exhaustive (§7.3 lines 507–510) and does not include it; P24 binds only `execution_mode` and `target_safety_validation_ref`. Under §7.1 lines 481–486 "A producer cannot select a different policy by changing a generation id, a spec blob, a plan blob, a ruling reference, or a branch token", with I-6 forbidding any security branch. `asserted_stage` must therefore be re-homed as a descriptive probe label that selects nothing, or dropped.
3. `STAGE_A_ONLY_CONFIG_KEYS` / `STAGE_A_ALLOWED_WHEN_NOT_PERFORMED` (plan lines 210–214) — a producer-declared stage-applicability set with no rev-7 node; rev-7's equivalent discipline is the closed `S1` render-input set plus `P3a` (§12.2, §5.2 P3a).

### 3.9 Privacy: rev-9 mandates retention of forbidden personal signing values

**Rev-9 text (values redacted in this memo per spec §12.3/§12.6).** Line 42: "| Approved signing identity (Authority leaf CN) | `Apple Development: <redacted personal value> (<redacted team identifier>)` |". Line 52: `test "$CN" = "Apple Development: <redacted personal value> (<redacted team identifier>)" || { echo "SIGNING_IDENTITY_SUBSTITUTION"; exit 20; }`. Line 1650: `APPROVED_CN = "Apple Development: <redacted personal value> (<redacted team identifier>)"`. Line 1651–1652 defines `DR_FORM` as a designated-requirement expression containing `certificate leaf[subject.CN]`. Lines 1654 and 1658 require `identity: APPROVED_CN` / `signature_identity: APPROVED_CN` in the evidence fixtures. Line 2311 declares "**Security-relevant fixture content is therefore normative, not child-agent invention.**" Line 9 also embeds a concrete home-directory path (`<user-home>/Repos/video-intelligence-pipeline/.venv-gate0/bin/python`).

**Rev-7 text that overrides it.** §12.4 table: line 1054 "human-readable certificate common name | **NOT RETAINED** — in any artifact, in any generation, for any reason"; line 1055 "email address | **NOT RETAINED**"; line 1056 "personal name | **NOT RETAINED**"; line 1057 "designated-requirement expression | **NOT RETAINED** — only its CodeDirectory slot digest"; line 1059 "team identifier as a **declared, textual or convenience** field | **NOT RETAINED** — no standalone team-identifier field, and no declared or textual team-identifier value in any tracked artifact". §12.6 lines 1153–1155: "**Forward rule, binding from the remediation turn onward:** new and modified tracked documents use `<repo-root>` and `<user-home>` placeholders; no concrete local username, home-directory prefix, or personal signing value is transcribed into any new tracked document." §12.3 lines 1040–1041: "**no personal value is transcribed into this specification or into any remediation-lane memo**." §13.1 `SEAL_PROJECTION_PRIVACY_VIOLATION` line 1193; §5.2 P13 line 425; §2.2 DR-7 line 143.

**Correct nuance — do not overclaim.** Rev-7 does **not** require the team identifier to be absent from the retained projection: §12.4 lines 1061–1072 state the rule as **minimisation, not byte erasure** ("a team identifier inside it **cannot be erased** without destroying the identity the whole architecture rests on"), and §10.5 line 979 explicitly lists "no team identifier is retained anywhere" among the sentences that "are all **false about this design** and must never be written". The conflict is therefore the **standalone/textual** CN, email, personal name, designated-requirement expression and textual team-identifier field that rev-9 mandates.

**Correct disposition of the frozen plan itself.** Rev-9's existing occurrences are a `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` — "disclosed, scoped out of the guarantee, and **not** repaired by history rewriting" (§12.6 lines 1148–1151) — and rev-7 requires the plan blob to stay byte-unchanged (§1 line 44; §15 V-21 line 1379). The defect is **forward**: executing Tasks 16/20 today would create **new** tracked artifacts carrying those values. This memo therefore does not reproduce them.

---

## 4. Retainable prerequisites vs dead weight

### 4.1 Retainable as prerequisites the Evidence-DAG work depends on

| Rev-9 element | Why rev-7 depends on it |
|---|---|
| Task 1 — v3 vocabulary/schema (`macos_stage_b_v3_schema.py`, v3 contract constants, v3 JSON schema, `make_v3_receipt`) | `execution_mode` and the closed envelope vocabulary are retained by `S3` and P24 (§7.3, §5.2 P24, §14.2 row 17). |
| Task 2 — v3 validator and the forbidden-derived-field ban | Enforces no-producer-authored-security-truth, the same direction as §7.1/§7.4/I-8, and forbids a producer `target_safety_state` consistent with §14.4. |
| Task 3 — the `execution_mode` half only | `P24`/`S3` producer-authored field (§7.3 line 509). The census half is not retainable. |
| Task 4 — `compute_source_identity` / `source_identity_digest` / `identity_problems` | The prerequisite for node `S4 SOURCE_IDENTITY` (§3.1 line 204), including the safe-path / `PYTHONSAFEPATH` hardening and governed-namespace policy. |
| Task 5 — lazy Stage-A import, mode plumbing, required `asserted_stage`, `spawn_log`/`_record_spawn_event` seam | Producer-side foundation that keeps the network-only path from touching Stage-A resources, required by the preserved C² rev-6 envelope (§2.2 lines 166–171); `asserted_stage` must be re-homed as a non-selecting label (§3.8). |
| Task 6 — `--certification-surface {legacy,v3}` separation | Keeps version-local evaluation distinct from current eligibility; compatible with the rev-9 plan being a frozen authority (§1 line 44, V-21). |
| Task 7 — worker-integrity / envelope-binding predicate | Directly reusable as a **producer-echo-vs-verifier-derived** check (§7.1, §7.2, P1/P2), once re-expressed. |
| Task 14 — source-identity binding (pre-build half) | Feeds `S4` and `P11`/`P18a` (§3.1 line 204; §5.2 P11, P18a). |
| Task 19 — legacy freeze regression | Enforces V-21 authority immutability and DR-8 no-laundering (§15 V-21; §2.2 DR-8). |

### 4.2 Dead weight under revision 7

- **Tasks 8, 9, 10, 12, 13** — C4 lineage, outer lifecycle, filesystem C16, environment C5/C6/C7, Stage-A provenance: rev-7 defines no corresponding node, predicate or failure code (§3.1, §5.2, §13.1); all are live-probe/Generation-B artifacts.
- **Task 11's action keys** — seven of the eight keys (`protected_media`, `mps_cuda`, `issue17`, `gate_promotion`, `model_mutation`, `network_extension`, `system_filtering`) have no rev-7 counterpart; the entitlement-widening key is superseded by B1/P7 + P10.
- **Task 15's verdict as certification authority** — retained only as a version-local result; the Generation-B precondition is the `N8` `tier1_gate_state` (§14.2 lines 1250–1253).
- **Task 16's controller `--app` path, target-safety v3 binding, and producer `run-evidence` package** — superseded by the `S7`/`S9`/`S13` chain and by §14.4's deferral.
- **Task 17's signed-bundle repeatability** — the whole-`app_digest` subject is unsatisfiable; only `bytes(re-render) == S2` survives (§8.5 lines 697–699; §10.2; §11).
- **Task 18's 25-falsifier catalogue as written** — keyed to predicates rev-7 does not define; the method survives, the catalogue must be re-derived.
- **Task 20 in its entirety** — freeze/rebuild/re-sign/target-safety/package/certify is a procedural Generation-B frontier (§1.2, §14.1, §14.2, §14.4).
- **Additional stale pointer (plan-internal, non-normative).** Global Constraint 2 (line 71) locates the byte-identical rendered-entitlement check at "Task 3 step 7", but Task 3 step 7 is its commit step (lines 647–648); the check is actually performed in Task 20 Step D. Noted for the successor plan's benefit; it is not a rev-7 conflict.

---

## 5. Would revision 9, unamended, produce a WRONG implementation of revision 7 if executed today?

**YES.** Executing rev-9 as frozen would produce a build-output-evidence implementation that revision 7 declares inadmissible. Exact conflicts:

| # | Conflict | Rev-9 | Rev-7 |
|---|---|---|---|
| **C1** | Measurement subject selected by the producer, not the verifier | Task 20 Step E line 1910 measures the producer's signed bundle; controller `S11` retained (lines 97, 1645); `app_digest` recorded (lines 1683, 1691) | `S9`/commit `B` is "the one lawful measurement subject" (§3.1 line 206); §8.1 lines 528–531 remove the caller `--app` channel; P6 line 418 requires no caller/producer path |
| **C2** | Pre-seal measurement | Task 20 Steps D/E/I (lines 1906, 1910, 1927) measure before any seal; Step J (line 1929) derives target safety before packaging | §4.2 `N4b` line 292 requires the seal to complete before any post-build measurement or repeatability walk; §9.3 line 772 fixes `S8 ≺ S11 ≺ S12 ≺ S10 ≺ S13` |
| **C3** | No `S7` anchor, no `S9` seal, no `S8` extraction, no `S13` additive package | zero `seal` occurrences; one docs-only `PRELIVE_EVIDENCE_PACKAGE_SHA` whose parent is the substantive candidate (lines 1942–1953) | §9.1 line 754 (`S7` = exactly `{S1,S2,S3,S4}`); §3.1 line 206 (`S9`); §9.6 lines 871–873 (`S13` additive child of `S9`); I-3/I-4, P18a–c, P21 |
| **C4** | Requires an unsatisfiable `target_safety_state = VALIDATED` | Task 20 Step J lines 1929–1931 | §14.4 lines 1333–1336 call it a "**false prerequisite**" that "can never return `VALIDATED` in A′"; §5.2 lines 448–452 and §13.1 lines 1214–1216 remove the code; §14.4 lines 1338–1341 defer to C² §11.5/`C15` |
| **C5** | Producer-authored path/echo may select policy | retained controller `--app` path; `asserted_stage` has no rev-7 home | §7.1 lines 481–486 and I-6 forbid a producer-selectable branch; §7.3 lines 507–510 fix `S3`'s field set; V-18 Class A (line 1376) |
| **C6** | Mandates retention of forbidden personal signing values in new tracked artifacts | lines 42, 52, 1650–1654, 1658, 2311 | §12.4 lines 1054–1057, 1059; §12.6 lines 1153–1155; §12.3 lines 1040–1041; P13/P25 (`SEAL_PROJECTION_PRIVACY_VIOLATION`, `RAW_DISCOVERY_RETAINED`) |
| **C7** | Treats a signed-bundle digest / re-sign path as a reproducibility identity | lines 40, 71, 1658–1659, 1906–1908, 1995 | §8.5 lines 691–699 (byte-reproducibility unsatisfiable; "re-sign invariant" phrase forbidden); §8.5 lines 715–716; §10.2 lines 931–932; §11 lines 995–996 |
| **C8** | Procedural pre-live certification frontier instead of a machine gate | Task 20 Steps A–P (lines 1878–1985) | §2.2 DR-3/`OD-6` line 139; §14.2 lines 1250, 1296–1298 |

**Therefore:** rev-9 cannot be "amended"; the successor plan must be a new revision-7 implementation plan that transplants only §4.1's subset and re-specifies identity, measurement, target safety, privacy and gating from §7, §8, §9, §12, §14.

---

## 6. Rev-9's own declared gate concepts versus rev-7 `TABLE-TIER1-GATE` (§14.2)

**What rev-9 declares.** Rev-9 declares a **procedural** certification frontier and no machine gate. Its gate-shaped concepts are: `CURRENT_CERTIFICATION_VERSION` + `--certification-surface {legacy,v3}` (Task 6, lines 1339–1359); "pre-live certification frontier" (line 1878); five distinct Git identities including `PRELIVE_CERTIFIED_CANDIDATE_SHA` (line 1983); the workspace verifier's "exact historical set" of FAIL lines (lines 1964–1967); "Dispatch independent read-only certifiers" (line 1969); a bounded remediation policy of at most two generations (line 1985); and `lifecycle_runtime_feasibility = "NOT_OBSERVED"` (line 1698). Literal searches for `Tier-0`, `Tier-1` and `TIER1` return **zero** hits: rev-9 never uses the tier vocabulary, never declares a capability row, and never declares `tier1_gate_state`, `P22`, `P23`, `GENERATION_B_TIER1_GATE_UNMET` or `GATE_COVERAGE_INCOMPLETE`.

**What rev-7 requires that rev-9 never contemplated** (`TABLE-TIER1-GATE`, §14.2 — 21 rows; each row is "a **named command with an expected result**"; line 1250):

| Row | Rev-7 prerequisite | Status in rev-9 |
|---|---|---|
| 1 | Verifier-derived authority binding and echo coherence (`P1`) | **ABSENT** — no §7.2 authority tuple, no echo set, no `AUTHORITY_ECHO_MISMATCH` |
| 2 | Frozen effective-input passthrough (`P3a`, `P3b`) | **ABSENT** — no `S1` snapshot, no frozen render input, no `OUTPUT_ROOT_AMBIGUOUS` |
| 3 | Generation-identity derivation and separation (`P2`) | **ABSENT** — no `generation_identity` derivation, no `GENERATION_IDENTITY_COLLISION` |
| 4 | Sign-time byte binding vs `S2` (`P4`) | **PARTIAL** — Task 20 Step D checks the rendered policy digest against the baseline, but there are no frozen `S2` bytes and no signer-boundary comparison |
| 5 | Verifier-constructed `O_EXCL` destination + `S9` seal as commit `B` (`P5a`, `P5b`) | **ABSENT** — channel retained; no seal, no `O_EXCL`, no identity home |
| 6 | Verifier measurement from `S9`, no caller-supplied subject (`P6`) | **ABSENT and contradicted** — producer `app_digest` (C1) |
| 7 | Exact `S8` retention and B1 on the retained bytes (`P7`, `P8`) | **PARTIAL** — the B1 constant and an `entitlements_digest` exist, but no exact retained `S8` bytes; B1 is checked on a producer-reported digest |
| 8 | Baseline application record in `S11` (`P9`) | **ABSENT** |
| 9 | Entitlement key closure (`P10`) | **PARTIAL** — `V3_ENTITLEMENT_FIELDS` and "network.client/network.server absent" checks exist, but no closed `PERMITTED_ENTITLEMENT_KEYS`/`PROHIBITED_ENTITLEMENT_KEYS` set |
| 10 | Signing-identity derived-value check and `S4` placement (`P11`) | **ABSENT** — rev-9 asserts CN/DR **text** equality, which rev-7 forbids retaining |
| 11 | Canonical projection, elision-digest computation and privacy scan (`P12`, `P13`) | **ABSENT** — no projection exists at all |
| 12 | Reproducibility byte equality and non-vacuity (`P14`, `P15`) | **PARTIAL** — Task 17 compares receipts, not `bytes(re-render) == S2`; no effective/non-effective perturbation control |
| 13 | Result finalization order and design-record record (`P16`, `P17`) | **ABSENT** — no `S10`/`S11` ordering rule, no `decision_record_id` record |
| 14 | Anchor byte equality, immutability and digest recording (`P18a`, `P18b`, `P18c`) | **ABSENT** — no `S7` anchor |
| 15 | Reference resolution including commit-object identities (`P19`) | **ABSENT** — no reference classes, no arms; rev-9 records paths/strings |
| 16 | Package retention and additivity with two-mode retention assignment (`P20`, `P21`) | **ABSENT** — no `MEASUREMENT_ONLY_DIGEST_KEYS`, no retention modes, no per-hop diffs |
| 17 | Envelope-reference acceptance (`P24`) | **PARTIAL** — `execution_mode` exists; no `target_safety_validation_ref` in `S3` and no acceptance binding to the C² rev-6/rev-9 envelope checks |
| 18 | Raw-discovery prohibition over tracked artifacts including the ledger (`P25`) | **ABSENT** — no such predicate; rev-9 additionally mandates the forbidden personal-value class (C6) |
| 19 | Tier-1 gate conjunction (`P22`) | **ABSENT** |
| 20 | Gate-coverage closure (`P23`) | **ABSENT** |
| 21 | `S9` later-re-measurement from `B`'s tree with no `codesign` re-execution (§8.7) | **ABSENT** |

Also never contemplated by rev-9: the entire `TABLE-NODES` (`S0`…`S13`), `TABLE-STAGES` (`N0`…`N8`), `TABLE-EDGES`/`TABLE-NONEDGES`, `TABLE-PREDICATES` (`P1`…`P25`), `TABLE-CODES` (29 codes), `TABLE-VERIFICATION-CHECKS` (`V-1`…`V-21`), the `P17` design-record consumption record, and the `DR-1`…`DR-9` design decisions.

---

## 7. Envelope

```
PD_VERDICT = NOT_RECONCILED
COUNTS = KEEP 5 / ADAPT 7 / SUPERSEDE 2 / OUT_OF_SCOPE 6
REV9_EXECUTION_TODAY_IS_WRONG = YES
  C1 producer-selected measurement subject (Task 20 Step E line 1910; Task 16 lines 1683/1691) vs rev-7 §3.1 line 206 + §8.1 lines 528-531 + P6 line 418
  C2 pre-seal measurement (Task 20 Steps D/E/I/J lines 1906/1910/1927/1929) vs rev-7 §4.2 N4b line 292 + §9.3 line 772
  C3 no S7 anchor / S9 seal / S8 extraction / S13 additive package (zero 'seal' in plan; line 1942-1953) vs rev-7 §9.1 line 754, §3.1 line 206, §9.6 lines 871-873, I-3/I-4, P18a-c/P21
  C4 required target_safety_state = VALIDATED that rev-7 §14.4 lines 1333-1336 calls an unsatisfiable 'false prerequisite' (plan lines 1929-1931)
  C5 producer-authored path/echo may select policy (retained controller S11 lines 97/1645; asserted_stage has no S3 home) vs rev-7 §7.1 lines 481-486, §7.3 lines 507-510, I-6, V-18 Class A
  C6 mandated retention of forbidden personal signing values in new tracked artifacts (plan lines 42, 52, 1650-1654, 1658, 2311) vs rev-7 §12.4 lines 1054-1057/1059, §12.6 lines 1153-1155, §12.3 lines 1040-1041
  C7 signed-bundle digest treated as a reproducibility identity (plan lines 40, 71, 1658-1659, 1906-1908, 1995) vs rev-7 §8.5 lines 691-699/715-716, §10.2 lines 931-932, §11 lines 995-996
  C8 procedural pre-live frontier instead of a machine gate (Task 20 Steps A-P lines 1878-1985) vs rev-7 §2.2 DR-3/OD-6 line 139, §14.2 lines 1250/1296-1298
REV7_TIER1_REQUIREMENTS_ABSENT_FROM_REV9 = 21 rows of TABLE-TIER1-GATE (§14.2):
  ABSENT (16): rows 1 (P1), 2 (P3a/P3b), 3 (P2), 5 (P5a/P5b), 6 (P6), 8 (P9), 10 (P11), 11 (P12/P13),
               13 (P16/P17), 14 (P18a-c), 15 (P19), 16 (P20/P21), 18 (P25), 19 (P22), 20 (P23), 21 (§8.7 re-measurement)
  PARTIAL (5): rows 4 (P4), 7 (P7/P8), 9 (P10), 12 (P14/P15), 17 (P24)
  (PARTIAL rows still provide no machine check with a named command and expected result, so none satisfies its row)
EFFECTIVE_MODEL = deepseek-flash / reasoningEffort=high (provider deepseek-official) — observed
```

`EFFECTIVE_MODEL` is an **observable** value, read from this lane's own session descriptor at
`<user-home>/.dsh/storages/session_projcache/sessions/e8ef5d90-4dd4-4cf6-a02c-724813806bce.json`
→ `record.rows.modelSelection.val.lastUsed = {"provider":"deepseek-official","model":"deepseek-flash","reasoningEffort":"high"}`.
No self-escalation and no nested delegation were performed; the contract value (`deepseek-flash` / `high`) and the observed value agree.

---

## 8. Limitations and explicit non-claims

- **Read-only compliance.** No build, no signing, no probe, no network, no dependency install, no edit to either subject, no push. `git status --short` for this lane contains only this memo.
- `NOT_OBSERVED` markers: the literal tokens `--app`, `seal`, `Tier-0`, `Tier-1`, `OD-1`, `STANDING`, `supersession`, `generation_applicability`, `TARGET_SAFETY_NOT_VALIDATED` and `owner-ruling` do **not** occur in the revision-9 plan; findings about them are structurally derived from the retained artefacts (`S11` controller, Task 20 Steps D/E/I/J, Task 16 package) and from rev-7's own §14.3 base measurements, and are labelled as such.
- Line 1376 of the revision-7 spec (the `V-18` row) is longer than the reader's per-line display cap; its Class A/B semantics were read from the visible text. No count or claim in this memo depends on the truncated tail of that cell.
- This memo is **review-only**: it creates no plan task, authorises no implementation, and makes no `PASS` claim for Gate 0, Stage B, revision 7, revision 9 or any generation.
- No personal value, concrete local username, home-directory prefix, designated-requirement expression or textual team-identifier value from the revision-9 plan is transcribed into this memo, per rev-7 §12.3 lines 1040–1041 and §12.6 lines 1153–1155.
