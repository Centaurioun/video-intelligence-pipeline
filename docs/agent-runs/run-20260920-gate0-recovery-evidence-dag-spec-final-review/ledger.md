# Run ledger — `run-20260920-gate0-recovery-evidence-dag-spec-final-review`

**Ownership:** this ledger is main-agent-owned. Lane memos are lane-owned and appear under `lanes/`.
**Branch:** `controller/gate0/portfolio-v1`. **Canonical `main`:** `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` (unmodified).

---

## 1. Task envelope

**Requested outcome.** An **independent final review** of the remediated formal Gate-0 Recovery
Evidence-DAG design spec (the 774-line text). Four independent high lanes, union by evidence,
parent independent verification, and a terminal disposition. **Review only.** No remediation, no
implementation, no implementation plan, no live probe.

**Governing skills invoked:** `receiving-code-review`, `verification-before-completion`,
`dispatching-parallel-agents`. `systematic-debugging` was not required (no root-cause trace beyond
direct text/repo comparison). `brainstorming` was not used (review evidence did not prove an
architectural defect requiring redesign). `writing-plans` was **not** invoked.

**Allowed writes (this turn):** one new final-review ledger; four reviewer memos; one final-review
closeout. Nothing else.

**Explicitly not written:** the formal spec; the architecture-reset review; the historical recovery
design; `COORDINATOR_STATE.md`; the C² specification; the revision-9 plan; runtime code; scripts;
tests; schemas; macOS code; canonical `main`.

**Stopping rule applied.** One material blocker means the final spec review FAILS. The review FAILED;
no remediation was performed in this turn.

## 2. Start-of-turn synchronization gate (`MAIN_AGENT_SYNC_PROTOCOL.md` §3)

| Item | Observed |
|---|---|
| Repository root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` |
| Branch | `controller/gate0/portfolio-v1` |
| Local `HEAD` at start | `865bc9fd778ff554a3c7c16b0ec28027627f7dae` — **matches the frozen base** |
| `git fetch --prune origin` | executed; no error |
| `origin/controller/gate0/portfolio-v1` | `865bc9fd778ff554a3c7c16b0ec28027627f7dae` — **matches** |
| `origin/main` / local `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` — **matches expected canonical main** |
| Tracked dirty state | none |
| Pre-existing untracked state (preserved, not staged) | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` |
| Disposition | **start sync PASS — proceed** |

## 3. Subject identity (`SPEC` under review)

**First action, before any review.** Independently measured by the parent and re-verified by all four
lanes as their own first action, and re-verified again by the parent after all lane writes:

```
SPEC_PATH    docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
SPEC_BLOB    33278b3b60f2a918cf8143a41503a16d08d0e675   (git hash-object)  MATCH
SPEC_SHA256  ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42   MATCH
SPEC_LINES   774                                          MATCH
SPEC_BYTES   66828
SUBJECT_MOVED  NO
```

`FINAL_SPEC_REVIEW_BLOCKED_SUBJECT_MOVED` was **not** triggered: the subject bytes never differed.

## 4. Immutable authorities at the review base (parent-measured)

| Artifact | Blob | Spec's §1.1 claim | Match |
|---|---|---|---|
| `docs/architecture/CANONICAL_CONTRACTS.md` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | `c0b665d7…` | YES |
| C² spec rev 6 | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | `f0d070f6…` | YES |
| rev-9 plan | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | `f6b89017…` | YES |
| historical recovery design | `1454b4649872905ef49d12191ddfaf6e96d0481d`; sha256 `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6`; 1593 lines | same | YES |
| architecture-reset review | `767746b1ab2720448776fe60de99630089ce0133` | "byte-unchanged" | YES |
| `docs/gates/gate0/COORDINATOR_STATE.md` | `657b2e6cb469852c3f875a1656df1129efad8eee` | "byte-unchanged" | YES |

`V-21` therefore holds: §1.1's declared authority blobs are accurate today.

## 5. Lane register

Frozen subject for the wave (identical bytes for all four lanes):

```
SPEC_BLOB   33278b3b60f2a918cf8143a41503a16d08d0e675
SPEC_SHA256 ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42
SPEC_LINES  774
BASE_SHA    865bc9fd778ff554a3c7c16b0ec28027627f7dae
```

All four lanes were `REVIEW_ONLY`, dispatched in one wave at `deepseek-flash` / reasoning `high`,
each with exactly one memo path, none permitted to run any git write command, none permitted nested
delegation. **Effective model/reasoning was verified by the parent from DSH runtime metadata**
(`~/.dsh/settings.yaml` → `agent-default-model: provider deepseek-official, model deepseek-flash,
reasoningEffort high`; and each lane session record `"model":"deepseek-flash"`,
`"reasoningEffort":"high"`, `"provider":"deepseek-official"`). No lane returned
`MODEL_VERIFICATION_BLOCKED`; no lane required `ESCALATION_REQUIRED`.

| Lane | Scope | Memo path | Verdict | Memo commit | Blockers (lane) |
|---|---|---|---|---|---|
| FR1 | graph / ordinal / chronology | `lanes/FR1-graph-ordinal-chronology.md` | `FR1_BLOCKED` | `6042eab` | 5, all `LOCAL_SPEC_DEFECT` |
| FR2 | owner-ruling / authority / B1 | `lanes/FR2-owner-ruling-authority-b1.md` | `FR2_BLOCKED` | `4c99654` | 9 (2 classified `ARCHITECTURAL_DEFECT` by the lane) |
| FR3 | security / verifier-independence / execution gate | `lanes/FR3-security-verifier-independence.md` | `FR3_BLOCKED` | `271e372` | 5 (1 classified `ARCHITECTURAL_DEFECT` by the lane) |
| FR4 | privacy / completeness / record-honesty | `lanes/FR4-privacy-completeness-record-honesty.md` | `FR4_BLOCKED` | `f1b365e` | 5, all `LOCAL_SPEC_DEFECT` |

**Write-scope verification (parent).** `git status --porcelain` after the wave showed exactly one new
untracked path, `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-review/`, holding
exactly the four lane memos. No tracked file was modified; the spec's blob was re-verified unchanged
after every lane write. No lane ran a git write command. The parent committed the memos.

**Isolation deviation, recorded.** The repository's lane protocol prefers a dedicated git
worktree/branch per lane. This turn's contract required four lanes on the exact frozen base with a
unique memo path and no nested delegation; the lanes therefore shared the controller worktree and
were barred from all git write commands, with the parent as sole committer. This preserved the
write-scope and base-SHA guarantees (verified above) while removing the concurrent-commit race. The
deviation is process-only and does not weaken the evidence.

## 6. Parent independent verification (mechanical, by evidence — never by vote)

### 6.1 Declared counts (§3.4) — all verified by the parent counting the final bytes

| Quantity | Declared | Parent count | Match |
|---|---|---|---|
| Nodes `S0`…`S13` | 14 | 14 | YES |
| Stages `N0`…`N8` | 9 | 9 | YES |
| Sub-stages `N6a`–`N6c` | 3 | 3 | YES |
| Predicates `P1`…`P19` | 19 | 19 | YES |
| Failure codes | 31 | 31 | YES |
| Ordinal groups | 10 | 10 | YES |
| Invariants `I-1`…`I-11` | 11 | 11 | YES |
| Verification checks `V-1`…`V-23` | 23 | 23 | YES |

No placeholder text (`TBD`/`TODO`/`FIXME`/…) beyond V-20's self-referential row. No stale
`N7a`/`N7b`/`N7c`, "18 codes", "26 codes", "13 predicates" or "§6.9" strings remain.

### 6.2 Repo-fact checks used to adjudicate lane claims (parent-measured)

| Claim | Command | Observed |
|---|---|---|
| Renderer consumed set = `S1`'s declared set | `read scripts/stage-b-render-entitlements.py` | reads exactly the 8 `roots` keys, `tool_dependency_roots`, `python_dependency_roots`, and `--output-root or roots.output`; never reads `signing` — **`S1`'s field set is correct; `V-12`'s set claim holds** |
| Raw discovery carries a personal CN | `read scripts/stage-b-discover-host.py:25–32` | `signing.common_name` populated from `security find-identity` — confirms the privacy premise |
| `ENTITLEMENT_ALLOWLIST_VIOLATION` implemented | `grep -rn … --include=*.py .` | **no matches** — `P16`'s code does not exist |
| Verifier CLI has an app/bundle argument | `read scripts/verify-stage-b-sandbox.py:531–542` | **no** app/bundle argument — confirms §12.3 |
| v3 certification walk | `grep -n V3_CERTIFICATION_WALK_NOT_YET_WIRED` | `scripts/verify-stage-b-sandbox.py:453` stub — confirms §12.3 |
| `derive_stage_b_v3_verdict` production caller | `grep -rn … --include=*.py .` | only `tests/gate0/unit/…` — confirms §12.3 |
| Authority path exists | `ls docs/gates/gate0/rulings/` | **no such directory** — the candidate domain is empty today |
| `LANE-F` matrix size | `grep -c` + total row | `227 rows` (self-reconciled) — §14's "227-row matrix" claim is accurate |

### 6.3 Historical-identifier checks

`MC-1`…`MC-5`, `N-12`, `RC-A`…`RC-E`, and `C-1`'s "13 nodes / 9 stages while enumerating `S0`…`S13` /
`N0`…`N9`" claim were each checked against
`docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md`. **All accurate**
(review §2.1–§2.5, §6, §7.1–§7.2, line 316, line 401). `OPEN-B2` was checked against
`…/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-B-owner-authority-binding.md:756`
— "May a ruling be `STANDING` … or must it be generation-scoped?", with LANE-B preferring
generation-scoped. `C²` spec §28 ("Swift / re-sign architecture wording") and §42 ("Tamper-evidence
limitation") exist and support the spec's citations.

### 6.4 Review-chain reading (honest disclosure)

Read in full by the parent: the 774-line spec; the prior spec-writing ledger
(`run-20260920-gate0-recovery-evidence-dag-spec/ledger.md`, 361 lines); the prior `R1`–`R4` blocker
sections; the architecture-reset review's §2, §6, §7, §8.5, and its adjudication table; LANE-B's
`OPEN-B1`…`OPEN-B7` table; LANE-D's `LD-6` finding; LANE-F's row reconciliation.
Read selectively (function headers/verdicts, not every line): `LANE-A`, `LANE-C`, `LANE-E`, and the
C² spec and rev-9 plan (targeted sections §28/§42). The four FR lanes read the full chain
independently; their memos carry the detailed quotes.

## 7. Adjudicated material-blocker union (parent)

Findings were unioned **by evidence**. Every blocker below was independently reproduced by the parent
from the frozen spec bytes, the repository, or both — not accepted from a lane report. `ARCH` =
`ARCHITECTURAL_DEFECT`; `LOCAL` = `LOCAL_SPEC_DEFECT`.

| # | Blocker | Lines (spec) | Raised by | Class |
|---|---|---|---|---|
| P-MB-1 | **`I-1` is unsatisfiable for `S1`/`S2`/`S3`.** `S1`,`S2`,`S3` all ordinal 2, same-ordinal edges are declared not representable, yet `S2` is rendered from `S1` ("render `S2` from `S1` **only**") and "consumes the output-root **value recorded in** `S3`"; §4.5 draws `S1 → S2 → S3` at `ord 2, 2, 2`. `V-4`/`V-5` cannot return the declared "zero violations"; "DAG by construction" is falsified. **`U-1` NOT_CLOSED** | 199, 206–209, 160, 195, 93, 237, 146, 204, 693–694 | FR1 B1, FR3 §1.10, FR4 B3 | LOCAL |
| P-MB-2 | **Second same-ordinal dependence `S6 → S5`.** `S6`'s `supersedes` must name the original ruling (`policy_decision_id` = `S5`'s identity), while `S5`,`S6` are both ordinal 1 | 199, 409, 456–457, 399 | FR1 B2 | LOCAL |
| P-MB-3 | **`V-4` is not mechanically evaluable and is incomplete as `I-1` enforcement.** 28 of 41 `Consumed by` entries name predicates/unnamed boundaries to which §4.3 assigns no ordinal; §4.3 assigns ordinals only to artifacts. It also cannot see the two edges that matter (`S2→S1`, `S6→S5`). A check that passes while `I-1` is falsified is the `MC-5` false-`PASS` class this spec disclaims | 693, 199–201, 206–209, 97, 91, 95, 457 | FR1 B3 | LOCAL |
| P-MB-4 | **`→` is used in two opposite senses.** §4.3 defines `X → Y` as "`X`'s bytes depend on `Y`", requiring `ord(Y) < ord(X)`; §4.4/§7.3/§4.5 then use `→` as creation order (`S11 → S12 → S10`, `S1 → S2 → S3`, `(S8,S9) → S11 → S12 → S10 → S13`), which is the reverse under the definition. `V-3`/`V-5` inherit the ambiguity | 200–201, 224, 237, 338, 692 | FR1 B4 | LOCAL |
| P-MB-5 | **`S7`'s commit SHA has no lawfully resolvable home.** `S10` is declared its only lawful in-graph home, but `P11`'s two arms (a path in `S13`'s tree, or an external `S5`/`S6`) and §7.4's "exactly two branches" (a path in `S13`, or a pre-existing tracked path) have **no commit-object arm**; `git ls-files`/`git hash-object` cannot be applied to a commit SHA. Compounding: `S7`'s own `Consumed by` cell and the `N6c` "may digest" cell omit the `S10` relation | 97, 107–109, 190, 192, 315–318, 288, 347–358 | FR1 B5 | LOCAL |
| P-MB-6 | **No candidate-identity/dedup rule and no multi-ruling precedence.** `P1` enumerates *every* ruling at the authority path in *any* commit strictly prior to `S0` and demands **exactly one**. A byte-unchanged ruling present in `n` ancestor commits is `n` candidates ⇒ permanent `OWNER_RULING_AMBIGUOUS` ⇒ forced B1; any successor ruling is a second candidate ⇒ `OD-1(b)` unreachable. No dedup key (blob / `policy_decision_id` / (path,commit)), no canonical-commit rule, no precedence rule exists. **`U-6` NOT_CLOSED** | 278, 421–425, 489–490, 432, 409 | FR2 B-1 | LOCAL (lane: ARCH) |
| P-MB-7 | **The "no valid ruling" default state has no representable lifecycle.** §3.1 makes only `S6` conditional ("Always-present node count = 13") and `S3` unconditionally echoes the ruling reference; `N1` is listed under "Fails closed on `OWNER_RULING_*`" and writes `S4`. Aborting `N1` makes `S7`/`N4`/`S8`/`P8` (B1's own predicate) impossible, contradicting `P2`/§9.4's continue-and-apply-B1 semantics | 93, 95, 112, 141, 156, 159, 279, 446–450, 278, 285 | FR2 B-2 | LOCAL (lane: ARCH) |
| P-MB-8 | **`STANDING` is simultaneously admitted and forbidden.** `P1`(ii) admits "an explicitly typed `STANDING`"; `OWNER_RULING_SCOPE_MISMATCH` refers to "an admitted `STANDING` ruling"; §9.2/§9.3 give it operative semantics; §9.8 says only generation-scoped rulings are admissible and `STANDING` fails `P1`. The fail-open direction of `OPEN-B2` survives in the normative text. **`U-11` NOT_CLOSED** | 278, 592, 402, 411, 416, 282, 504–511, 658 | FR2 B-3 | LOCAL |
| P-MB-9 | **Zero candidates maps to two codes, and two codes are dead.** `OWNER_RULING_ABSENT` and `OWNER_RULING_AMBIGUOUS` ("zero, or more than one") both own zero; §12.2 #2 and `V-15` disagree. `OWNER_RULING_NOT_PRIOR` and `OWNER_RULING_SCOPE_MISMATCH` cannot fire because `P1`'s filters (i)/(ii) exclude those artifacts before candidacy, and no unreachability justification exists (§11.1's note covers only `ANCHOR_DIGEST_NOT_RECORDED`). §11.1's "one per semantically distinct condition" is falsified | 583, 587, 590–592, 650, 704, 700, 619–621, 145 | FR2 B-4, FR4 B4 | LOCAL |
| P-MB-10 | **`P16`'s permitted entitlement-key constant is never declared.** `P16` cites "the same closed constant the specification declares for the permitted entitlement keys"; a full-document scan finds only references and no declaration. The only entitlement constant is B1's byte digest. `OD-1(b)`'s §9.4-item-4 "required, not optional" value-level anti-widening control is therefore uncomputable and `ENTITLEMENT_ALLOWLIST_VIOLATION` (absent from all Python) is unimplementable. **`U-10` NOT_CLOSED** | 293, 459–461, 606, 656, 285 | FR2 B-5, FR3 MB-1 | LOCAL |
| P-MB-11 | **`baseline_value` is owner-authored and unconsumed-in-substance.** §9.2 makes it required under `RETAIN_AND_APPLY` and names `P8` as its consumer, but `P8` compares against the literal constant; nothing binds the field to the constant, and `P14` constrains only `od_1_reading`/`baseline_policy`. Reading (i) = owner-parameterizable B1 on `OD-1(a)`; reading (ii) = `I-10`/§9.2 violation. **`U-15` residue** | 407, 285, 291, 262, 418 | FR3 MB-3, FR2 | LOCAL |
| P-MB-12 | **`MACHINE` vs `MACHINE (Tier-1)` labels are dishonest/inconsistent.** The legend defines `MACHINE` as enforceable "using tooling that exists today", yet `P1`–`P5`, `P14`, `P15`, `P17` (resolver family) and `P10`, `P18` (verifier measurement) are plain `MACHINE` while §12.2 #2/§12.3 measure that the resolver and app/bundle measurement do not exist. `P7` uses an undefined third label. `V-11` is unsatisfiable (`P17` has no code; `P19`'s is explicitly declined) | 269–274, 278–296, 284, 650, 667–669, 700, 619–621 | FR3 MB-4 | LOCAL |
| P-MB-13 | **`N8`/§12.2 is an incomplete, direction-blind gate.** Prerequisite #10 ("`OPEN-B2` decided by the owner") is not a machine check and is unnecessary coupling for an ordinary generation-scoped ruling (it either blocks Generation B indefinitely or is satisfied by a fail-open `OPEN-B2` decision that removes §9.8's protection). `P10` and `P18` have no prerequisite row (both fail open on the branch that removes B1 / on signing-identity substitution). `TARGET_SAFETY_NOT_VALIDATED` has no producer, node, or predicate. §12.2 requires a named command but nothing defines who evaluates `N8` or what records it | 658, 504–511, 278, 123–131, 287, 295, 609, 163, 617, 643–645 | FR3 MB-5 | LOCAL |
| P-MB-14 | **`P9` cannot bind `S8`/`S9` to the artifact produced by `N4`.** The 14 nodes contain **no identity-bearing home for the bundle `N4` produces**; §14.2 defers "the measured bundle's durable home, pending `OD-9`". `P9` derives the measurement target from producer-authored `S3`'s output root while its last sentence excludes "a producer-authored … path"; `S9`'s clause ("equals the verifier's own read of that same bundle") is self-referential; §7.2 re-reads only the anchored inputs, so the scratch bundle is swap-able between `N4` and `N5`; §12.2 #3's "deliberately mismatched bundle" presupposes an independent expected identity that does not exist. §9.7's unconditional "Only `P9` … plus `P11` … make `S8`/`S9` trustworthy" overclaims. **`U-12` NOT_CLOSED** | 286, 93, 746, 332–333, 651, 500–501 | FR3 MB-2 | **ARCH** |
| P-MB-15 | **§10.3 permits what it forbids (the ledger loophole).** Line 552 forbids "any digest, fingerprint, or copy of the raw discovery bytes … in any tracked artifact"; lines 553–554 then permit "the generation's ledger" to record one for diagnosis. Repository run ledgers are tracked artifacts (this repository commits them). Contradicts §10.2's "retained outside the repository … appears in no tracked artifact"; `V-13` is unsatisfiable. **`U-16` NOT_CLOSED** | 542–543, 552–554, 702 | FR4 B1 | LOCAL |
| P-MB-16 | **§10.4 retains a field class that can carry the prohibited personal value.** `S4` records "the designated-requirement form" (a requirement expression commonly embedding `certificate leaf[subject.CN] = "Apple Development: <personal name> (<TEAMID>)"`) and the team identifier, while the same subsection forbids any human-readable CN/email/personal name "for any reason" and `V-12`/§10.3 forbid a "team identifier". The historical leak this section exists to close was exactly a personal email inside the leaf CN. **`U-17` NOT_CLOSED** | 558, 569–575, 295, 701 | FR4 B2 | LOCAL |
| P-MB-17 | **Residual `I-10`/`V-10` violations and uncoded/undefined conditions.** Required fields whose declared consumer does not consume them: `generation_applicability` (duplicate of `scope`), `decision_time`, `baseline_value`, `supersedes`/`superseded_by`, `superseded_value`/`owner_visible_delta`; §9.2 cites `V-9` where the field-consumer check is `V-10`. `P17`'s failure condition has no §11.1 code (falsifying `V-11`'s "zero gaps"). `BASELINE_ANCHOR_NOT_APPLIED` is unbound and `TARGET_SAFETY_NOT_VALIDATED`'s "target-safety result" is defined nowhere. `S6`'s home/discrimination from `S5` is unspecified — if it shares the authority path, `P1` counts it as a candidate and `OD-1(b)` is structurally unreachable. `OWNER_RULING_SUPERSEDED_AFTER_FREEZE`'s detection domain is undefined because `P1` excludes post-`S0` commits. A producer-chosen generation identity (bound at `N2`) elects which ruling "admits this generation" at `N1` — a residual `MC-3` E-i channel. **`U-15` NOT_CLOSED** | 93, 399–413, 418–419, 294–296, 283, 287, 608–609, 112, 278 | FR2 B-6/B-7/B-8/B-9, FR4 B4, parent | LOCAL |
| P-MB-18 | **Verification-instrument and record-honesty overclaims.** `V-12` requires equality with the "measured" renderer read set but names no instrument (the set itself is independently correct); `V-14`/`V-15`/`V-16` are behavioural, not the "static, deterministic, read-only" checks §13 claims, and need a resolver/`S5` instance §12.3 says do not exist; §14's `RC-D` "mechanical structural closures" rest on unsatisfiable `V-11` and `V-7` fails for `S13`; §2.2 line 74 still assigns the three sub-stages to `N8` (which writes nothing) while §4.1/§4.2 place them at `N6`. The prior turn's deterministic re-verification records a **false `V-4` PASS** and its "stale identifier scan PASS" missed "`N8`'s three artifacts". **`U-3` NOT_CLOSED (residual)** | 685–686, 701, 693–705, 706, 74, 166, 696, 103, 262, prior ledger §7.2 | FR4 B5, FR1 U-3 | LOCAL |

**Blocker count: 18 parent-adjudicated groups** (lane-claimed blockers deduplicated; every group
independently reproduced). **1 is classified `ARCHITECTURAL_DEFECT` (P-MB-14); the other 17 are
`LOCAL_SPEC_DEFECT`.**

**On the lanes' architectural classifications.** FR2 classified P-MB-6 and P-MB-7 as
`ARCHITECTURAL_DEFECT`; FR1 recorded that P-MB-1 "escalates to `ARCHITECTURAL_DEFECT` only if the
same-ordinal independence rule is held fixed while the render chain is retained"; FR3 classified
P-MB-14 as `ARCHITECTURAL_DEFECT`. The parent adopts **P-MB-14** as architectural: closing it
requires an identity-bearing, retained home for the signed/built bundle that the 14-node model does
not contain and that the spec itself defers to `OD-9`/`R10` — i.e. either a new node/retained artifact
or an owner decision the spec does not take. P-MB-6 and P-MB-7 are classified `LOCAL` by the parent
because each is closable with a **resolution rule** (candidate identity/precedence) or a
**conditionality + default-state rule** (S5 optional; `N1` resolves to `OD-1(a)`) over data the model
already carries, with no new node, stage, or commit. P-MB-1 is classified `LOCAL` because the
ordinal-numbering scheme can be corrected (`ord(S1) < ord(S2)`, `ord(S3) < ord(S2)`) and `N2`
sub-staged without new nodes or stages; note it changes §3.4's ordinal-group count. The parent records
that these three classifications **would** become architectural if the owner declines the
corresponding rule additions, because the affected mechanisms (owner-ruling resolution; B1's default
path; the one-way ordinal proof) would then not function at all.

## 8. U-1 … U-19 closure (parent, re-derived from the FINAL bytes)

| U | Disposition | Basis (final text) |
|---|---|---|
| U-1 | **NOT_CLOSED** | the `S4`→`S2` cell was removed, but `S2`→`S3` (`:93`, `:195`) and `S2`→`S1` (`:160`) still join equal ordinals |
| U-2 | CONFIRMED_CLOSED | single-valued `S7`-SHA rule (`:97`, `:107–109`, `:192`, `:218`, `:315`) |
| U-3 | **NOT_CLOSED** | `N7a/b/c` gone, but `:74` still assigns the three sub-stages to `N8` (which writes nothing) |
| U-4 | CONFIRMED_CLOSED | §11.1 heading now says 31 codes (`:583`) |
| U-5 | CONFIRMED_CLOSED | `:193` names `S0`'s commit SHA |
| U-6 | **NOT_CLOSED** | echo + enumerate-all added, but no candidate identity/dedup or precedence rule (P-MB-6) |
| U-7 | CONFIRMED_CLOSED | `P14` present (`:291`, `:408`) |
| U-8 | CONFIRMED_CLOSED | `decision` required (`:404`); `P15` present (`:292`) |
| U-9 | CONFIRMED_CLOSED | consumption record in `S10` (`:100`); `P5` (`:282`); code (`:594`) |
| U-10 | **NOT_CLOSED** | `P16`'s permitted key set is still undeclared (P-MB-10) |
| U-11 | **NOT_CLOSED** | `STANDING` still admitted by `P1`(ii) while §9.8 forbids it (P-MB-8) |
| U-12 | **NOT_CLOSED** | `P9` does not bind `S8`/`S9` to the built/signed artifact (P-MB-14) |
| U-13 | CONFIRMED_CLOSED | §12.2 per-item table added (`:647–658`); #10 coupling is a new finding |
| U-14 | CONFIRMED_CLOSED | two-branch retention rule restored over `S8`…`S12` (`:352–358`) |
| U-15 | **NOT_CLOSED** | the `O-14`/`O-15` class recurs in newly required, unconsumed fields (P-MB-17) |
| U-16 | **NOT_CLOSED** | the `S1` field was deleted, but §10.3's ledger sentence reopens a tracked home (P-MB-15) |
| U-17 | **NOT_CLOSED** | derived opaque values added, but the designated-requirement form and team identifier remain (P-MB-16) |
| U-18 | CONFIRMED_CLOSED | one identity term + `GENERATION_IDENTITY_COLLISION` (`:289`, `:598`, `:739`) |
| U-19 | CONFIRMED_CLOSED | set-difference instrument present as `V-17` (`:706`); `V-9` is a count check; `roots.output` named (`:537`) |

**Result: 10 CONFIRMED_CLOSED / 9 NOT_CLOSED ⇒ `U1_TO_U19_CLOSURE = NOT_CONFIRMED`.**
The prior coordinator's statement that all 19 blockers were fixed is **falsified** for
`U-1`, `U-3`, `U-6`, `U-10`, `U-11`, `U-12`, `U-15`, `U-16`, `U-17`.

**Adjudicated lane disagreement.** FR1 marked `U-16` and `U-17` CONFIRMED_CLOSED (graph lane);
FR4 marked both NOT_CLOSED (privacy lane). The parent adopts FR4's reading: the generation's run
ledger is a tracked artifact, so §10.3's carve-out contradicts its own prohibition; and the
designated-requirement form can embed the CN while §10.4/V-12 forbid it. Neither disposition depends
on a vote.

## 9. Disposition

**`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_REVIEW_FAILED`.**

`FR1_BLOCKED` ∧ `FR2_BLOCKED` ∧ `FR3_BLOCKED` ∧ `FR4_BLOCKED`, and the parent independent check is
**FAIL** (18 material blocker groups reproduced, of which 1 is architectural). The only PASS condition
in the task — all four lanes `CERTIFIED` and parent check PASS — is not met.

- `SPEC_READY_FOR_WRITING_PLANS = NO`. `writing-plans` was not invoked and must not be invoked for
  this spec revision.
- **No remediation was performed.** No spec byte was changed.
- **An `ARCHITECTURAL_DEFECT` exists** (P-MB-14): the verifier-derived measurement cannot be bound to
  the signed/built artifact within the spec's 14-node model, because no node or retained home carries
  the built bundle's identity and the spec defers that home to `OD-9`/`R10`.

## 10. Write-boundary and non-activity attestation

| Surface | Status | Basis |
|---|---|---|
| Formal spec | **UNCHANGED** | blob `33278b3b…` before, during and after the wave |
| Architecture-reset review | **UNCHANGED** | blob `767746b1…` |
| Historical recovery design | **UNCHANGED** | blob `1454b464…` |
| C² specification rev 6 | **UNCHANGED** | blob `f0d070f6…` — `C2_SPEC_CHANGED = NO` |
| Revision-9 plan | **UNCHANGED** | blob `f6b89017…` — `REV9_PLAN_CHANGED = NO` |
| `COORDINATOR_STATE.md` | **UNCHANGED** | blob `657b2e6c…` |
| `CANONICAL_CONTRACTS.md` | **UNCHANGED** | blob `c0b665d7…` |
| Runtime code, scripts, tests, schemas, macOS code | **UNCHANGED by this turn** | `git diff --name-only 865bc9fd HEAD` touches only `docs/agent-runs/…`; `RUNTIME_CODE_CHANGED = NO` |
| Canonical `main` | **UNCHANGED** | local == `origin/main` == `e551bec3…`; `CANONICAL_MAIN_CHANGED = NO` |
| New files this turn | 4 lane memos + this ledger + the closeout | all under `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-review/` and one audit closeout |
| `LIVE_PROBE_EXECUTED` | **NO** | no build, sign, renderer, discovery, `codesign`, or probe was run |
| `NETWORK_PROVIDER_ACTIVITY` | **NO** | no provider/cloud inference; no hostname/provider-shaped attempt |
| `MODEL_DOWNLOAD` | **NO** | — |
| `DEPENDENCY_INSTALL` | **NO** | — |
| `PROTECTED_MEDIA_TOUCHED` | **NO** | — |
| `IMPLEMENTATION_AUTHORIZED` | **NO** | — |
| Owner decisions taken | **NONE** | `OD-1`…`OD-9`, `OPEN-B1`…`OPEN-B7` remain undecided |

## 11. End-of-turn synchronization

| Item | Observed |
|---|---|
| Commits created | `6042eab` (FR1 memo), `4c99654` (FR2), `271e372` (FR3), `f1b365e` (FR4), `447e680` (this ledger + closeout) — 5 paths, all authorized; nothing outside the write boundary |
| Pre-push fetch | executed; `origin/controller/gate0/portfolio-v1` was strictly behind `HEAD` (ahead 5 / behind 0); `git merge-base --is-ancestor` → `FAST_FORWARD_SAFE` |
| Push | `git push origin controller/gate0/portfolio-v1` — non-force; `865bc9f..447e680`; exit 0 |
| Post-push fetch/compare | local `HEAD` == `origin/controller/gate0/portfolio-v1` == `447e680884ed1bdb4f49af22e3505c5d4ac277e4` → **`CONTROLLER_SYNCED`** |
| Canonical `main` | local == `origin/main` == `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` → **`MAIN_UNCHANGED_AND_SYNCED`** |
| Pre-push verifier | `bash scripts/verify-workspace.sh` → secret scan `PASS`; 3 `FAIL`s (`local branch is not main`; `reference-pack source/map integrity check failed`; `prototype .env.local is absent or not ignored`), all pre-existing, documented baseline, causally unrelated to this turn |
| Pushed-state verifier | `bash scripts/verify-workspace.sh --require-pushed` → same 3 pre-existing `FAIL`s; secret scan `PASS`; `remote main exists and is the GitHub default branch` `PASS`; exit 1 from the baseline only |
| Pre-existing untracked state | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` preserved and **not** staged |
| Lane closure | FR1–FR4 each finished; all four memo paths verified and dispositioned `INTEGRATED`; no lane reused; nothing left running |
| `END_SYNC_STATUS` | **`SYNCED`** |

```
BASE_SHA                 865bc9fd778ff554a3c7c16b0ec28027627f7dae
CURRENT_MAIN_SHA         e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
SPEC_BLOB                33278b3b60f2a918cf8143a41503a16d08d0e675
SPEC_SHA256              ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42
SPEC_MODIFIED            NO
FR1_MEMO_COMMIT          6042eab
FR2_MEMO_COMMIT          4c99654
FR3_MEMO_COMMIT          271e372
FR4_MEMO_COMMIT          f1b365e
PRIMARY_DISPOSITION      GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_REVIEW_FAILED
SPEC_READY_FOR_WRITING_PLANS  NO
```
