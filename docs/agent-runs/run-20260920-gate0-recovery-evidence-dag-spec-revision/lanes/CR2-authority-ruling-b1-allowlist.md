# CR2 — authority / owner-ruling contract / no-ruling default / B1 / entitlement allowlist

**Lane:** `CR2-authority-ruling-b1-allowlist` · **Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision`
**Write mode:** `REVIEW_ONLY` — exactly one file written (this memo); no edit to spec/ledger/audits/contracts/plan/code/tests/schemas/scripts/`COORDINATOR_STATE.md`; no git write; no build/sign/probe/network/install; no nested delegation.
**Repo:** `video-intelligence-pipeline-gate0` (referred to below as `$REPO`) · **Branch:** `controller/gate0/portfolio-v1`

Frozen subject (all five values independently re-derived, §1 below): commit `01d479440fa303bfd9e663d732f36b369c65f00c`, path `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`, blob `1c0bc3e95ceee06935f35fae407ea01389ca9550`, sha256 `37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43`, lines `1099`. **No mismatch → no `CR2_BLOCKED_SUBJECT_MOVED`.**

All line cites below are lines of the frozen blob (`/tmp/frozen_spec.md`, extracted with `git cat-file blob`). No runtime `PASS` is claimed anywhere; every verdict is a document-level observation.

---

## 1. Model / reasoning verification — VERIFIED EFFECTIVE

Own DSH session descriptor (decompressed with `zstd -dc`; the second record is the descriptor):

```
{"type":"session","version":3,"id":"e1084780-…","cwd":"<workspace-root>/video-intelligence-pipeline-gate0",
 "parentSession":"session-83e63a82-…","origin":"subagent","delegationDepth":1}
{"type":"subagent/descriptor",…,"data":{"version":3,"mode":"continuable","provider":"spawn",
 "label":"CR2 authority ruling B1","agentProvider":"deepseek-official",
 "agentModel":"deepseek-flash","agentReasoningEffort":"high"}}
```

`~/.dsh/settings.yaml` → `agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}`.
**Effective = intended = required:** `deepseek-official` / `deepseek-flash` / `high`. `MODEL_VERIFICATION_BLOCKED` not applicable.

## 2. Exact commands and observed output

```text
$ git rev-parse --abbrev-ref HEAD                -> controller/gate0/portfolio-v1
$ git rev-parse HEAD                             -> 01d479440fa303bfd9e663d732f36b369c65f00c
$ git rev-parse 01d4794…:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
                                                 -> 1c0bc3e95ceee06935f35fae407ea01389ca9550
$ shasum -a 256 /tmp/frozen_spec.md              -> 37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43
$ wc -l /tmp/frozen_spec.md                      -> 1099   ($ wc -c -> 103775)
$ git rev-parse edfbd67…:<p>   for p ∈ {CANONICAL_CONTRACTS.md, 2026-09-13-…-c2-hostname-resolver-evidence-design.md,
  2026-09-14-…-c2-v3-implementation-plan.md, 2026-09-19-…-reproducibility-recovery-design.md}
  -> c0b665d70b311dd98b7ff9f4f564b2d5750ed17b ; f0d070f6e34ca107c03c8cfd35b79b246110f4a0 ;
     f6b89017f61ffc5dce4e6b1f2fe9929b268b353f ; 1454b4649872905ef49d12191ddfaf6e96d0481d   (all == §1)
$ git rev-parse main ; git rev-parse origin/main  -> e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b (both, == §1 L11)
$ git merge-base --is-ancestor edfbd67… HEAD      -> YES (git rev-list --count edfbd67..HEAD -> 1)
$ git cat-file blob 33278b3b… | shasum -a 256 | wc -l
  -> ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42 / 774   (== §1 L5–8)
$ grep -n "STANDING" /tmp/frozen_spec.md          -> 4 hits: L43, L85, L593, L1003
$ sed -n '315,340p' … | grep -c '^| \*\*P'        -> 26      # §14 V-8 (L991) expects 27
$ sed -n '814,850p' … | grep -c '^| `'            -> 33      # §14 V-9 (L992) expects 34
$ grep -c '^| V-[0-9]' /tmp/frozen_spec.md        -> 28  (== §3.2 L154)
$ git grep -c GENERATION_SCOPED_ONLY edfbd67…     -> no output, exit 1 (0 hits at the spec-writing base)
$ grep -rl GENERATION_SCOPED_ONLY docs/           -> 4 files at HEAD (spec itself is one)
$ grep -n "→" /tmp/frozen_spec.md                 -> 2 hits: L39, L196 (both ban statements)
$ grep -n "c6e5d058…a0e4" $REPO/**                 -> tests/gate0/conftest.py:141 ;
     tests/gate0/integration/test_macos_stage_b_v3_sandbox.py:32 (BASELINE_ENTITLEMENT_SHA)
$ grep -n "ENTITLEMENT_KEYS" -A14 src/gate0/feasibility/macos_stage_b_verdict.py
  -> DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS = (network.client, network.server,
     temporary-exception.network.client, temporary-exception.network.server)      [L80–85]
  -> PROHIBITED_NETWORK_ENTITLEMENT_KEYS = (network.client, network.server)       [L88–91]
$ grep -n "com.apple.security" scripts/stage-b-render-entitlements.py
  -> app-sandbox ; temporary-exception.files.absolute-path.read-only ;
     temporary-exception.files.absolute-path.read-write                            [L20, 3 keys, no other]
$ git rev-parse HEAD:src/gate0/feasibility/macos_stage_b_verdict.py   -> 87aabeed2de18091d4fa463e83d0d66b093dca02
$ git rev-parse HEAD:scripts/stage-b-render-entitlements.py           -> 77451d264f37d0290175bedacfe7c090371760a8
$ awk '/^#+ *7\.1/,/^#+ *7\.2/' /tmp/c2spec.md   -> items 3/4: "absence of prohibited outgoing and incoming
     network entitlements (C2, C3)" / "absence of any documented applicable network exception entitlement
     known to the approved platform contract"                                     [C² blob f0d070f6…]
$ sed -n '778p' /tmp/c2spec.md  -> N20 (documented network exception present ⇒ C13 security failure)
$ sed -n '1153,1155p' /tmp/c2spec.md -> §28: "byte-identical rendered entitlement policy, produced by the
     unchanged renderer … no outgoing or incoming network entitlement widening"
$ sed -n '922p' /tmp/c2spec.md   -> §19 MUST NOT CHANGE: entitlement rendering (stage-b-render-entitlements.py)
$ sed -n '102p' docs/gates/gate0/COORDINATOR_STATE.md -> all nine owner decisions OD-1…OD-9 remain undecided
$ git status --porcelain         -> only the four pre-existing untracked dirs recorded in ledger §1
```

---

## 3. Findings

`CLASS ∈ {MATERIAL_BLOCKER, NON_BLOCKING, POSITIVE_CONFIRMATION}`. VERDICT is a document-check result, never a runtime claim.

| ID | CHECK | OBSERVED | EXPECTED | VERDICT | CLASS |
|---|---|---|---|---|---|
| A1 | §1 blob identities for the four immutable authorities | `git rev-parse edfbd67:<path>` yields exactly the four §1 blobs (identical at `HEAD`) | §1 L28–31 | MATCH | POSITIVE_CONFIRMATION |
| A2 | §1 C² rev-6 status + plan rev-9 | C² blob header: "REVISION 6 … FINAL-APPROVED BY THE OWNER; GOVERNING SPECIFICATION"; plan L1 "Revision 9" | §1 L29–30 | MATCH | POSITIVE_CONFIRMATION |
| A3 | §1 L5–8 revision-1 record | blob `33278b3b…`, sha256 `ffdfd853…`, 774 lines — all three match | §1 L5–8 | MATCH | POSITIVE_CONFIRMATION |
| A4 | §1 row 5 (architecture authority, revision-1 failure record, LANE-F matrix, `COORDINATOR_STATE.md`) | files exist at both commits; §1 declares **no** blob for them | §1 L32 | MATCH (uncheckable-as-declared: no blob claimed) | POSITIVE_CONFIRMATION |
| A5 | canonical `main` and base ancestry | `main == origin/main == e551bec…`; `edfbd67` is an ancestor of `HEAD` (1 commit) | §1 L10–11 | MATCH | POSITIVE_CONFIRMATION |
| B1 | one ruling byte-unchanged in N ancestor commits | §9.3 items 1+3: one candidate; earliest introducing commit; unchanged descendants create no ambiguity | §9.3 L601–608 | CONFIRMED | POSITIVE_CONFIRMATION |
| B2 | two distinct `policy_decision_id`s, both admissible | §9.3 item 1 (two candidates) + item 7 (zero ⇒ `OWNER_RULING_ABSENT`, >1 ⇒ `OWNER_RULING_AMBIGUOUS`); §12.1 L817; §13.2 row 2 | L601–602, L618–619, L817, L889 | CONFIRMED | POSITIVE_CONFIRMATION |
| B3 | one id with divergent blobs | §9.3 item 4 ⇒ `OWNER_RULING_UNRESOLVABLE`; §12.1 L818 | L609–611, L818 | CONFIRMED | POSITIVE_CONFIRMATION |
| B4 | one id first appearing in incomparable commits | §9.3 item 2 ⇒ canonical commit not unique ⇒ `OWNER_RULING_UNRESOLVABLE`; fixture in §13.2 row 2 names it explicitly | L603–607, L818, L889 | CONFIRMED | POSITIVE_CONFIRMATION |
| B5 | later-deleted id | §9.3 item 5: introducing commit still resolvable; remains a candidate; classification unaffected | L612–613 | CONFIRMED | POSITIVE_CONFIRMATION |
| B6 | §12.1 condition text for `OWNER_RULING_UNRESOLVABLE` | lists "does not resolve, or … divergent blobs" — the incomparable-introduction construct of L603–607 is not in the §12.1 cell | one cell covering all resolvability failures | MATCH with wording gap | NON_BLOCKING |
| C1 | zero vs many ownership | `OWNER_RULING_ABSENT` = "zero **admissible** candidates" (L816, L637); `OWNER_RULING_AMBIGUOUS` = "**more than one**" (L817, L638); L619 identical. No zero-or-many definition anywhere | L619, L637–638, L816–817 | CONFIRMED | POSITIVE_CONFIRMATION |
| C2 | `resolution_state` totality over the four cases | 4 rows (L636–639) partition by (present count, admissible count); every arm resolves `OD1_RETAIN` + `b1_mandatory = true` except `RULING_RESOLVED` on `OD-1(b)` | L634–641 | CONFIRMED | POSITIVE_CONFIRMATION |
| C3 | `RULING_REJECTED` echo token | §9.4 L639 says the echo is "the failing code" — a §12.1 token, not a member of the closed set named at L634; §9.3 item 8 claims the echo is "a **tagged** value over the closed `resolution_state` vocabulary … for … the rejected-candidate case" | echo ∈ the closed `resolution_state` set | CONTRADICTION | NON_BLOCKING |
| C4 | §4.1 `N1` row vs §9.4 vs §6.2 `P2` | §4.1 L165 excludes only `OWNER_RULING_ABSENT` from `N1`'s failure column; §9.4 L631–632 supplies the reason (it is the designated default, not an abort) and L642 states "There is no abort arm"; §12.1 gives `OD1_RETAIN` for all 11 owner codes; `P2` L316 lists all seven codes + "lifecycle **continues**" | consistent | CONFIRMED (phrase "fails closed" must be read in the branch sense of L642) | POSITIVE_CONFIRMATION |
| C5 | `STANDING` absence | 4 occurrences only: L43 (delta table), L85 (`OPEN-B2` ruling), L593 (removal statement), L1003 (`V-20` scan target). Absent from §9.2 field table and closed vocabularies (L575–597), §9.4 (L634–639), §6.2 (L315–340), §12.1 (L816–848) | absent from every vocabulary/field/closed set | CONFIRMED — all four are explanatory-of-the-removal; L1003 is a removal-**enforcing** document check, not an admission | POSITIVE_CONFIRMATION |
| C6 | B1 normativity | constant `c6e5d058…a0e4` is "**normative authority**: no artifact field supplies, overrides or parameterizes the expected value" (L697–698); `baseline_value` appears only at L43 and L595 (delta/removal note), absent from §9.2 | L595–597, L696–701 | CONFIRMED | POSITIVE_CONFIRMATION |
| C7 | B1 evaluated on verifier-derived extraction; reproducibility weaker | B1 = `sha256(S8_VERIFIER_EXTRACTION_BYTES)` (L696, `P11` L325), `S8` derived at `N5` from the payload re-read from `B`'s tree (L433–439, §7.5); "generation-local reproducibility … **necessary but strictly weaker**" (L700) and §10 L725 forbids presenting it as a B1 satisfier | `P11`/§9.7/§10 agree | CONFIRMED | POSITIVE_CONFIRMATION |
| D1 | **`generation_applicability` has no consuming predicate** | §9.2 L581 declares consumer `P1`. `P1` (L315) names `policy_decision_id`, `supersedes`/`superseded_by`, `decision_time` and five classification words — **never `generation_applicability`**. `OWNER_RULING_INAPPLICABLE` (the applicability code per §9.3 item 6) is defined at L820 as spec/plan mismatch **or empty `authority`** only. The generation-admissibility filter exists only in prose: L816 "for this generation", L817 "may both admit this generation", L852–854 "a candidate whose applicability names another generation is simply not admissible". No predicate evaluates the field | `I-12` §5 L294 ("no unbound normative field") true as written | **GAP — `I-12` falsified** | **MATERIAL_BLOCKER** |
| D2 | `V-14` as the `I-12` instrument | L997: "every `Required = yes` field of §9.2 names a predicate that exists in §6.2" — a name-existence test. It cannot detect D1, which §16 L1083–1084 claims to have fixed ("a 'consumed by' cell could not be resolved by the check that named it") | instrument that resolves the named predicate against the field | WEAKER THAN CLAIMED | NON_BLOCKING |
| D3 | **residual election channel via `S3`** | The only operative applicability test compares the ruling's `applicable_spec`/`applicable_plan` against "this generation's **`S3`** blobs" (L820). `S3` is producer-owned and carries "the **declared** output root …; the **verifier-derived** generation identity echo; **applicable spec/plan blobs**; the **echoed** ruling reference" (L113). No §6.2 predicate binds `S3`'s declared spec/plan blob fields to verifier-derived values (`P7` binds only the write root/provenance token, L321; `P6` binds the identity **echo**, L320; `P22` only requires references to resolve, L525–531). `generation_applicability` is compared with nothing (D1) | producer-authored values must not elect a branch (`MC-3`/`RC-C`, L1032) | **GAP — channel survives** | **MATERIAL_BLOCKER** |
| D4 | `P6` input provenance | `generation_identity = H(base_controller_commit ‖ applicable_spec_blob ‖ applicable_plan_blob ‖ generation_ordinal)` (L320): none of the four inputs is traced to a §3.1 field or a digest home, and the `_blob` names differ from §9.2's `applicable_spec`/`applicable_plan` | inputs bound to declared homes | UNBOUND | NON_BLOCKING |
| E1 | entitlement allowlist vs governing authority | §9.6 `PERMITTED_ENTITLEMENT_KEYS` (L669–673) = exactly the three keys the unchanged renderer emits (`stage-b-render-entitlements.py:20`, blob `77451d26…`), which C² §19 L922 declares `MUST NOT CHANGE` and §28 L1153 requires byte-identical. §9.6 `PROHIBITED_ENTITLEMENT_KEYS` (L674–679) = exactly `DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS` (`macos_stage_b_verdict.py:80–85`, blob `87aabeed…`, 4 keys) ⊇ `PROHIBITED_NETWORK_ENTITLEMENT_KEYS` (`:88–91`, 2 keys). C² §7.1 items 3–4 + §15.3 `N20` (L778) support exactly the 4-key union | no missing/extra key | **MATCH — authoritative sets: permitted {app-sandbox, temporary-exception.files.absolute-path.read-only, …read-write}; prohibited {network.client, network.server, temporary-exception.network.client, temporary-exception.network.server}** | POSITIVE_CONFIRMATION |
| E2 | bundle-derived permit set | L664–666 "**not** inferred from the measured bundle"; L691–692 "The permit set must **never** be defined from `S2`, `S8`, or the measured bundle"; L682's "`MEASURED`" sentence is an observation, not a definition. No wording permits derivation | explicit prohibition present | CONFIRMED | POSITIVE_CONFIRMATION |
| E3 | `P13` strength | `P13` (L327) is one-way containment (extraction ⊆ permitted ∧ no prohibited key); L682's "parsed key set is **exactly** that set" is a `MEASURED` statement, not a predicate. Exact equality rests on B1's byte-exactness, which is not mandatory on the `OD-1(b)` resolved path (§9.4 L641) | declared control equals the claim | PARTIAL (containment only) | NON_BLOCKING |
| F1 | owner-ruling code reachability/branch | All 11 owner-ruling codes have a non-empty `Reachable because` cell, an evaluation stage and a §9.4-consistent branch: `ABSENT` L816, `AMBIGUOUS` L817, `UNRESOLVABLE` L818, `DIGEST_MISMATCH` L819, `INAPPLICABLE` L820, `NOT_EFFECTIVE` L821, `ALREADY_CONSUMED` L822, `BRANCH_CONFLICT` L823, `SUPERSEDED_AFTER_FREEZE` L824, `SUPERSESSION_INCOMPLETE` L825. Removed `NOT_PRIOR`/`SCOPE_MISMATCH` L850–854. No dead owner code | every code reachable, one branch each | CONFIRMED | POSITIVE_CONFIRMATION |
| F2 | code↔predicate closure | §12.1 = 33 rows, each named by ≥1 §6.2 predicate; each §6.2 predicate names ≥1 code (`V-10`/`V-11` hold; re-derived by inspection of L315–340 × L816–848) | zero orphans, zero gaps | CONFIRMED | POSITIVE_CONFIRMATION |
| F3 | `SCOPE_MISMATCH` removal argument | L852–854 justifies removal by "a candidate whose applicability names another generation is **simply not admissible**" — a filter that D1 shows is bound to no predicate | the removal premise must be an implemented filter | PREMISE UNBOUND | NON_BLOCKING (symptom of D1) |
| F4 | `DIGEST_MISMATCH` vs `BRANCH_CONFLICT` boundary | L819 = resolved bytes ≠ **recorded digest**; L823 = "the **echoed reference** or branch differs". A disagreeing recorded `blob_id` inside the echoed reference satisfies both descriptions; §9.3 item 6 assigns digest agreement to `DIGEST_MISMATCH`, `P3` assigns echo disagreement to `BRANCH_CONFLICT`; no rule separates them | disjoint conditions | AMBIGUOUS BOUNDARY | NON_BLOCKING |
| F5 | `NOT_EFFECTIVE` disjuncts | L821: `decision ≠ ALLOW` ∨ `expires_at` lapsed ∨ `revocation_ref` resolves. Because `decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}` (L592), the `EXPIRED`/`REVOKED` tokens and the other two disjuncts overlap; `revocation_ref` also overlaps `decision = REVOKED` | one semantic condition per code | REDUNDANT, not contradictory | NON_BLOCKING |
| G1 | record honesty — stale verification counts | §14 `V-8` (L991) expects **27** predicates; §6.2 has **26** (P1…P26), §3.2 L151 says 26, §16 L1080 says 26, ledger L177 measures 26/PASS. §14 `V-9` (L992) expects **34** codes; §12.1 has **33**, §3.2 L152 says 33, §16 L1081 says 33, ledger L178 measures 33/PASS. Ledger L117 records the ablation "counts 27→26 predicates, 34→33 codes" — §14 was not updated. `V-9`'s parenthetical "(one code contains digits)" is unsupported (no §12.1 code token contains a digit) | `V-8`⇒26, `V-9`⇒33; `V-23` L1006 "no §14 row's `Expected` names a result its `Method` cannot produce" | **MISMATCH — two self-falsifying `DOCUMENT_CHECK` rows, `V-23` violated by the document** | MATERIAL_BLOCKER |
| G2 | record honesty — `→` | 2 occurrences, L39 and L196, both the explicit ban/notation statements; zero normative uses (matches ledger L188) | zero normative | CONFIRMED | POSITIVE_CONFIRMATION |
| G3 | record honesty — §7.6 vs §11.4 | §7.6 L473–476 infers that "The retained projection therefore carries **no** … team identifier". §7.3 row 5 (L391) retains the `CodeDirectory` byte-exact; §7.4 Class I (L424) lists "the team identifier, both re-read from the retained `CodeDirectory`"; §11.4 L781–790 states the identifier **is** structurally present and that the contrary claim "is false and would be a `P-MB-16`-class overclaim" | one retention statement | **SELF-CONTRADICTION** (cross-scope: seal/privacy — CR3/CR4 primary) | MATERIAL_BLOCKER |
| G4 | record honesty — `§2` citation in ledger | ledger L55–56 and L122 cite "spec §2.3"; the spec's §2 (L61–97) has no subsections and contains no `2.3` token | existing anchor | STALE (ledger-side; the spec's own L95–97 "update this section by reference" is correct) | NON_BLOCKING |
| G5 | record honesty — `grep … GENERATION_SCOPED_ONLY .` claim | L93–94 asserts "returns no hits at this base". At `edfbd67` (the declared spec-writing base) it is 0 hits (git grep exit 1); at the freeze commit it is 4 hits, because the spec, the ledger and the lane memos are themselves in the tree | a claim not falsified by its own commit | SELF-FALSIFYING AT THE FREEZE COMMIT, true at the stated base | NON_BLOCKING |
| G6 | `P3` coherence relation | `P3` (L317) requires `od_1_reading`/`baseline_policy`/`supersession_permitted` to be "mutually coherent" and codes `OWNER_RULING_BRANCH_CONFLICT` on failure, but no table defines the admissible combinations; the `baseline_policy`→`b1_mandatory` mapping implied by §9.4 L641 is stated nowhere | a deterministic relation (the row is `MACHINE_REQUIRES_TIER1`, defined as "deterministic in form") | UNDEFINED RELATION | NON_BLOCKING |
| G7 | `P17` required-record set | L331/L825 test "a required record element", but no enumeration of the required `OD-1(b)` elements exists; §9.2 L589 is the only place the four names appear | closed element set | UNDEFINED SET | NON_BLOCKING |
| G8 | `§9.2` `decision_time` parenthetical | L579 says "`P1` (the instant against which validity is evaluated)"; `P1` uses `decision_time` only for ordering via `supersedes`/`superseded_by` (L315); validity is evaluated from `decision`/`expires_at` (L821) | parenthetical implemented | PARENTHETICAL OVERSTATED | NON_BLOCKING |
| G9 | tier-class honesty | §6.1 L306 "At this base the class has **no members**"; §14 `V-26` (L1009) is labelled `MACHINE_AVAILABLE_NOW`, and `V-22` (L1005) says "no row is `MACHINE_AVAILABLE_NOW` (`MEMBERS = ∅`)" with an ambiguous antecedent (§6.2 rows vs §14 rows) | one unambiguous scope | AMBIGUOUS (reconcilable: the ∅ claim is scoped to §6.2) | NON_BLOCKING |

---

## 4. Adjudications

### 4.1 Owner-ruling provenance — ledger §2 as the durable home: **ACCEPTABLE for this turn's design rulings, with a recorded material residual**

- The applied rulings are durably tracked at `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/ledger.md` §2 (L35–56, OD-1, OD-4, OD-6, OD-8, OD-9, OD-C1, `OPEN-B2`), and the frozen spec cites that ledger by path (L89–97). The state surface `docs/gates/gate0/COORDINATOR_STATE.md:102` still records **all nine** `OD-1`…`OD-9` as undecided — verified by direct read.
- **Acceptable as a design-ruling home:** the rulings are recorded with content, the spec states the reconciliation duty explicitly (L94–97), and the limitation is self-disclosed rather than laundered. Nothing in this run claims an owner *act*; §9.7 L703–708 restricts the claim to `EXTERNAL_TO_GENERATION` + `INDEPENDENTLY_RE_RESOLVABLE` and forbids `TAMPER_PROOF_OWNER_SIGNATURE`. The §9.1 rejected-homes list (L564–567) rejects "a run-ledger prose section" precisely because it is "producer-owned, no id, no digest, no machine-checkable selection" — which is exactly what ledger §2 is.
- **Material residual (not a blocker for a design draft, a blocker for any authorization derived from it):** the spec's own normative content depends on rulings (`OD-1(a)` selection at L79, `OD-9` scope at L83, `OPEN-B2 = GENERATION_SCOPED_ONLY` at L85) whose only home is a producer-owned ledger that the governing state surface contradicts. Until they are recorded in the state surface (or in the §9.1 authority path once it exists), the `OD-1(a)` branch, the supersession inadmissibility and the `GENERATION_SCOPED_ONLY` resolution are asserted, not governed. The ledger's cross-reference to "spec §2.3" (L55–56, L122) is stale — no such subsection exists (G4).

### 4.2 Line-budget exception — 1099 lines vs a 600–900 target, justified in ledger §6.1: **ACCEPTED**

- Measured: `wc -l` = 1099 (blob `1c0bc3e9…`); the exception is declared in the ledger §6.1 (L192–202) and honestly restated in the spec §16 (L1074–1088), which declines to assert a fixed number precisely so a later edit cannot falsify it.
- The cause is verifiably structural: 38 edge rows + 7 non-edge rows + 26 predicates + 33 codes + 23 `N8` rows + 28 verification rows, each independently counted and each named by a `P-MB` closure row (ledger §5). Compressing them into prose is the defect `P-MB-3` records. The overage therefore costs review capacity but does not weaken the contract, and §16's rule (L1090–1091) constrains further growth. No evidence supports a "narrative creep" cause.

---

## 5. `NOT_OBSERVED` register

| # | Not observed | Why it can matter |
|---|---|---|
| N-1 | Any runtime execution of `P1`–`P26`, `V-1`–`V-28`, `N8` or the resolver — **no runtime `PASS` is claimed** | §13.2 L886–910 marks every row `NO`/`PARTIAL`; §13.3 L919–932 records the missing capabilities |
| N-2 | Existence of the ruling authority path `docs/gates/gate0/rulings/` | §9.1 L559–560 states it does not exist at this base; the entire §9 contract is unrealized |
| N-3 | Any generated `S5`/`S6` ruling artifact, or any fixture exercising `generation_applicability` | D1/D3 are therefore static findings about the specified algorithm, not runtime failures — and they cannot be caught by any existing fixture |
| N-4 | The `OD-1(b)` supersession path as executed behavior (`P17` record set, `baseline_policy`→`b1_mandatory` mapping) | G6/G7 are gaps in the specified algorithm only |
| N-5 | Independent re-measurement of the §7.3/§7.5/§7.6 fixture figures (byte counts, `CodeDirectory` digests, the 768-byte slice) | this lane ran no fixture measurement; §7.5's `NON_LOAD_BEARING` disclosure (L445–452) is accepted as declarations of the CR3/CR4 lanes' subject |
| N-6 | Whether the four untracked dirs recorded in ledger §1 L28 contain prohibited material | outside this lane's read scope and not touched |
| N-7 | A `V-24` two-way set-difference run over the 227-row `F_source` | `V-24` is `DOCUMENT_CHECK over the ledger`; ledger §5 leaves all 18 `INDEPENDENT REVIEW RESULT` cells `PENDING` |
| N-8 | Any owner-act cryptographic attestation | §9.7 L703–708 states no such claim is made or admissible |

---

## 6. Verdict

**`CR2_BLOCKED`**

Blocking conditions, each re-derivable from the frozen blob:

1. **`generation_applicability` is an unbound normative field (`I-12` false).** §9.2 L581 declares `P1` as its consumer; `P1` (L315) never evaluates it, and `OWNER_RULING_INAPPLICABLE` (L820) is defined without it. The generation-admissibility filter appears only in §12.1's reachability prose (L816, L817) and the removal note (L852–854). `V-14` (L997) is a name-existence check and cannot detect this.
2. **The `MC-3`/`RC-C` producer election channel is not closed.** The only operative applicability test compares a ruling's `applicable_spec`/`applicable_plan` against **`S3`'s producer-authored declared blobs** (L820 with L113), no predicate binds those declared blobs to verifier-derived values, and `P6`'s verifier-derived identity (L320) is compared with nothing. A producer that authors `S3` can therefore select the admissibility baseline and elect a pre-`S0` ruling's branch.
3. **Two `DOCUMENT_CHECK` rows are self-falsifying and contradict the document's own counts.** `V-8` (L991) expects 27 predicates (actual 26; §3.2 L151, §16 L1080, ledger L177) and `V-9` (L992) expects 34 codes (actual 33; §3.2 L152, §16 L1081, ledger L178), violating `V-23` (L1006).
4. **Cross-scope material contradiction (reported for CR3/CR4 ownership).** §7.6 L476 claims the retained projection carries no team identifier; §7.3 row 5 (L391), §7.4 Class I (L424) and §11.4 (L781–790) state the identifier is structurally present in the retained `CodeDirectory`.

No remediation was applied. The single file written by this lane is this memo.
