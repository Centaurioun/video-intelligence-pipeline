# LANE A — Evidence Graph / DAG Formalization

**Run:** `run-20260920-gate0-recovery-evidence-architecture-reset`
**Lane:** `LANE-A`
**Write mode:** `REVIEW_ONLY`

---

## 0. Isolation preflight (recorded verbatim, before any substantive read or write)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gear/LANE-A
branch=agent/run-20260920-gate0-recovery-evidence-architecture-reset/LANE-A
base_sha=8e3ba69b66905c05038dc3c2710bc42315898dfb
head_sha=8e3ba69b66905c05038dc3c2710bc42315898dfb
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-A-evidence-dag.md
```

Command and observed result:

```
$ cd /Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gear/LANE-A \
    && git rev-parse HEAD && git status --short --branch
8e3ba69b66905c05038dc3c2710bc42315898dfb
## agent/run-20260920-gate0-recovery-evidence-architecture-reset/LANE-A
```

`head_sha == base_sha`; branch is the lane branch, **not** `main`; working tree clean.
**Preflight PASS.** Proceeding.

Substrate verification (independent, not trusted from the task prompt):

```
$ wc -l <design>; git hash-object <design>; shasum -a 256 <design>
1593
1454b4649872905ef49d12191ddfaf6e96d0481d
60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6
$ git rev-parse origin/controller/gate0/portfolio-v1 ; git rev-parse origin/main
8e3ba69b66905c05038dc3c2710bc42315898dfb
e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
```

All four substrate values reproduce **exactly** as stated in the lane contract.

## 0.1 Identity / model / reasoning (AGENTS.md rule 21)

| Field | Declared in spawn contract | **VERIFIED EFFECTIVE** | How verified |
|---|---|---|---|
| Provider | — | `deepseek-official` | `agentProvider` in `/Users/yusuf/.dsh/sessions/--Users-yusuf-Repos-video-intelligence-pipeline-gate0--/267e5a6e-…/session.v3.jsonl.zstd` |
| Model | `deepseek-flash` | `deepseek-flash` | `agentModel` in the same record; also `record.rows.modelSelection.val.lastUsed.model` in `/Users/yusuf/.dsh/storages/session_projcache/sessions/session-0c120760-…json` |
| Reasoning | `high` | `high` | `agentReasoningEffort` in the same session record |

`high` is the required depth for architecture work. No degradation, no escalation needed.
**No `ESCALATION_REQUIRED`.**

## 0.2 Assigned scope

Model the recovery design's evidence graph mechanically: nodes = artifacts, records, commit objects,
digest literals, external/owner inputs; edges = digest reference, commit-parent, production
dependency, verification dependency, authority/binding. Deliver a current-graph inventory, cycle
analysis (independent MC-1 verification + search for unnamed cycles + acyclicity-carve-out search),
mutable-after-freeze edges, future-reference edges, self-reference edges, ambiguous-ownership
relations, a proposed acyclic replacement graph with an exhibited topological ordering, and a
structural-elimination mapping for MC-1…MC-5. **Design research only. No OD-1…OD-9 decision taken.**

## 0.3 Files inspected (all read-only)

| Path | What was taken from it |
|---|---|
| `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` (1593 lines) | The whole subject: §5.2 step table `:403–451`; §5.3 artifact rows `:457–475` and A1–A17 lifecycle table `:481–504`; §5.4 `:510–565`; §5.5 `:567–593`; §5.6 `:595–622`; §5.7.1–§5.7.4 `:644–790`; §5.7b `:792–853`; §5.7c `:855–871`; §6 `:887–953`; §7 `:957–977`; §8 `:981–1015`; §9 `:1018–1036`; §10 `:1039–1228`; §11 `:1229–1271`; §12 `:1274–1330`; §13 `:1331–1370`; §14 `:1373–1544`; §15 `:1545–1593` |
| `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/closeout.md` (293 lines) | MC-1…MC-5 definitions `:82–172`; NB-A…NB-G `:205–241`; prior-closure table `:257–258` |
| `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/R-B-evidence-procedure-reproducibility.md` (847 lines) | §5.5 §5.2↔§8 measurement `:197–216`; §9 counterweights; §10 corrected lifecycle `:427–531`; §11 A1–A17 lifecycle `:533–562` |
| `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/R-A-provenance-state-integrity.md` (806 lines) | MB-1/MB-2/MB-3 provenance and anchor ownership `:92–236`, `:413–486`, `:525–570` |
| `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/D-recovery-architecture.md` (817 lines) | Input classification table `:332–352`; pinning prohibitions `:354–370`; normalization analysis `:374–399` |
| `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/F-adversarial-security.md` (380 lines) | Attack-class table `:160–185` (esp. class 7 circular/self-certified, class 11 hash-hunting) |
| `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/lanes/FC2-reproducibility-evidence.md` | `N-12` at `:435–438` (MC-4 subject) |
| `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md` | §9 mechanical-check table `:181–200` (the recorded `PASS` rows) |
| `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/closeout.md` | §1 completeness claim; §9 verification table |

## 0.4 Commands run (with observed results)

| # | Command (abridged) | Observed result |
|---|---|---|
| C-1 | `git rev-parse HEAD; git status --short --branch` in the lane worktree | `8e3ba69b…`; clean, on the lane branch |
| C-2 | `wc -l`, `git hash-object`, `shasum -a 256` on the design | `1593` / `1454b464…` / `60a96dc0…` — matches contract |
| C-3 | `grep -n -i -E "acyclic\|topolog\|\bDAG\b\|cycle\|circular"` on the design | 12 hits, **none** an acyclicity/topological claim; see §2.4 |
| C-4 | Closeout's own carve-out search `grep -nE "exclud\|acyclic\|circular\|mutual\|other than A17\|except A17\|A17 is not\|not in A14\|A14 is not"` | 5 hits, all `exclud*` about **OD-8's grant scope**; `acyclic`/`mutual`/`A17 is not`/`not in A14` = **0 hits** |
| C-5 | Field-occurrence census over the design (`grep -c` per field) | `baseline_predicate_binding`=1, `a17_anchor_ref`=1, `b1_predicate_subject`=1, `b1_observed_digest`=1, `b1_evidence_ref`=1, `historical_value_retained`=1, `load_bearing`=1, `GENERATION_IDENTITY_COLLISION`=2, `step_d_clause_1_disposition`=2, `od_1_reading`=10 |
| C-6 | `sed -n '743p;472p;475p'` (anchored re-check row, A14 row, A17 row) | Reproduced the MC-1 closing edges byte-exactly; see §2.1 |
| C-7 | Python parse of §8 `:988–1015` extracting the **Bound step** column, regex `\bC\d+[a-c]?\b` | Three codes bound to >1 distinct capture step: `MANIFEST_INCOMPLETE→[C2,C4]`, `RENDER_INPUT_NOT_FROZEN→[C6,C7a,C7c]`, `SIGNING_ENTITLEMENTS_NOT_FROZEN→[C7a,C7c]`; plus `SIGNING_IDENTITY_DRIFT→"C9, A9"` (an artifact in a stage column) |
| C-8 | `grep -rn "N-12" docs/agent-runs/…-final-certification/` | Found at `FC2-reproducibility-evidence.md:435`; **no** occurrence in the remediation run dir (confirms MC-4) |
| C-9 | `sed -n '185,188p'` of the remediation ledger | Row `:188` records the step⇄code binding check as **PASS** "no code is bound to more than one canonical stage"; row `:185` records "No self-referential digest/anchor claim remains in the design" as **PASS** |
| C-10 | Digest-coverage census (which artifacts are named by some digest record) | `A11` is named by **no** digest record anywhere; `A14`/`A17` are named only by each other; see §5.3 |
| C-11 | Session-metadata extraction for model/reasoning | `agentProvider=deepseek-official`, `agentModel=deepseek-flash`, `agentReasoningEffort=high` |

Every factual claim below carries a path plus line number, or is explicitly marked
`EDITORIAL_INFERENCE` / `NOT_OBSERVED`.

---

## 1. Deliverable 1 — Current-graph inventory

### 1.1 Node inventory

Node kinds: **ART** = tracked artifact/record; **CMT** = commit object; **LIT** = digest literal;
**OWN** = external/owner input; **AMB** = ambient host state; **SURF** = non-evidence human surface.
Deliberately **excluded as nodes**: the ephemeral scratch-copy directory and all `$BUILD_ROOT`
products, because the design forbids any digest from naming them (design `:506–508`, `:773–776`).

| Node | Kind | Origin / evidence |
|---|---|---|
| A1 `host-discovery.json` | ART | `:459`; created C2/C3, home `S` (`:483`) |
| A2 renderer output plist | ART | `:460`; created C6, home `S` (`:484`) |
| A3 bundle entitlement extraction (stdout-only) | ART | `:461`; created C9, home `E` (`:485`) |
| A4 `run-config.json` + digest | ART | `:462`; created C8, home `S` (`:486`) |
| A5 `render-inputs.json` | ART | `:463`; created C5, home `S` (`:487`) |
| A6 `environment-provenance.json` | ART | `:464`; created C8, home `S` (`:488`) |
| A7 `tool-source-identity.json` | ART | `:465`; created C1, home `S` (`:489`) |
| A8 `execution-source-identity.json` | ART | `:466`; creating stage given as **C7b** (`:490`) |
| A9 `signing-identity.json` | ART | `:467`; created C8, home `S` (`:491`) |
| A10 v3-bound target-safety artifact + `target_safety_state` | ART | `:468`; created C9b, home `E` (`:492`) |
| A11 `reproducibility-attestation.json` | ART | `:469`; created C10, home `E` (`:493`) |
| A12 `generation.json` | ART | `:470`; C7b(open)/C11(finalize); home `S`+`E` (`:494`) |
| A13 app digest | ART | `:471`; C9 created / C11 finalized; home `E` (`:495`) |
| A14 `MANIFEST.sha256` | ART | `:472`; C4 draft / C7b committed; home `S` (`:496`) |
| A15 `entitlement-allowlist.json` | ART | `:473`; created C1, home `S` (`:497`) |
| A16 `baseline-identity.json` | ART | `:474`; C7b(pre-build)/C7c(result); home `S`+`E` (`:498`) |
| A17 `signer-input-anchors.json` | ART | `:475`; created C7b, home `S` (`:499`) |
| H pre-existing substantive head | CMT | `:710`, `:712` |
| S pre-build anchor commit | CMT | `:416`, `:690`, `:712` |
| E evidence-package commit | CMT | `:423`, `:717` |
| `c6e5d058…` baseline entitlement digest | LIT | `:110`, `:186`, `:808` |
| `3a2c93d0…` renderer-output digest | LIT | `:164`, `:198`, `:279` |
| `6de6d8dc…` full-form render digest | LIT | `:164`, `:395` |
| `6bcc75cc…` stderr-merged extraction digest | LIT | `:461` |
| `93dfdaa2…` build-script `-dvvv` file digest | LIT | `:461` |
| `f6b89017…` frozen plan rev-9 blob | LIT | `:86`, `:961`, `:1102` |
| `2869bae5…` C² spec rev-6 semantic blob | LIT | `:85` |
| `c0b665d7…` `CANONICAL_CONTRACTS.md` blob | LIT | `:87` |
| `9c3fea78…` remediation wave base | LIT | `:10`, `:81` |
| OD-1 reading (owner) | OWN | `:1041–1062`, `:828` |
| OD-3/M1–M2 grant | OWN | `:1076–1135` |
| OD-8 V1/V2 scope grant | OWN | `:1168–1195` |
| OD-9 signed-bundle retention | OWN | `:1197–1211` |
| OD-5/OD-6/OD-7 refinements | OWN | `:1148–1166` |
| Generation A run identity + baseline | OWN | `:340–346`, `:563`, `:1071` |
| Host state (Cellar versions, canonical worktree path) | AMB | `:758–766`, `:1234–1236` |
| "the run ledger" (ambiguous home) | SURF | `:416`, `:695`, `:730–735` |

**Node count: 17 ART + 3 CMT + 9 LIT + 6 OWN + 1 AMB + 1 SURF = 37.**

### 1.2 Edge list

Kind codes: **D** digest containment (`X`'s bytes include `digest(Y)`); **P** production/derivation;
**F** freeze containment (`X` is committed in the named commit); **C** commit-parent; **V** verification
dependency (step or predicate verifies `X` against `Y`); **B** authority/binding (a predicate branches on
a field of `Y`); **X** prose-implication only (no mechanical table states it).

Direction convention: **`SOURCE → TARGET` means TARGET depends on SOURCE; SOURCE must exist first.**

#### Group A — production and commit edges

| # | Edge | Kind | Evidence | Note |
|---|---|---|---|---|
| 1 | HOST_STATE → A1 | P | `:408` C2 "Run discovery **once**" | |
| 2 | A1 → A2 | P | `:412` C6 "Render from the **frozen** discovery bytes" | |
| 3 | SIGNED_BUNDLE → A3 | P | `:417` C9 "extract the bundle's entitlements with `codesign` as distinct evidence (A3)" | SIGNED_BUNDLE is produced by C9 from scratch copies |
| 4 | RUN_CONFIG_SRC → A4 | P | `:415` C8 "Record … the effective run configuration" | |
| 5 | CLI_ARG ∪ DISCOVERY → A5 | P | `:411` C5 "Resolve and record the output root **and which source supplied it**" | |
| 6 | HOST_STATE → A6 | P | `:415` C8 | |
| 7 | TOOL_SOURCES → A7 | P | `:407` C1 "Freeze … the tool-source identities (renderer, discovery, build-app blobs)" | |
| 8 | EXEC_SOURCE_CLOSURE → A8 | P | `:490` creating stage "C7b" | **Ambiguous owner — see §6.1** |
| 9 | SIGNING_OBSERVATION → A9 | P | `:415` C8 | |
| 10 | OFFLINE_REGEN → A10 | P | `:419` C9b | |
| 11 | §5.4 PROOF → A11 | P | `:421` C10; `:493` | |
| 12 | GENERATION_IDENTITY → A12(open) | P | `:494` "C7b (open)" | |
| 13 | A12(open) → A12(final) | P | `:494` "C11 (finalize)"; `:470` | **Write-after-freeze; §3** |
| 14 | SIGNED_BUNDLE → A13 | P | `:471` "created at C9 from the signed bundle" | |
| 15 | A13@C9 → A13@C11 | P | `:471` "finalized at C11" | **Write-after-freeze; §3** |
| 16 | CAPTURED_INPUTS → A14(draft) | P | `:410` C4; `:496` "C4 (draft)" | |
| 17 | §5.6 ALLOWLIST → A15 | P | `:407` C1; `:595–598` | |
| 18 | OD-1_RULING → A16 | P | `:474`; `:828` "the recorded `od_1_reading` in A16 governs" | **Producer-transcribed; §6.2** |
| 19 | A3 → A16(`b1_result`, `b1_observed_digest`) | P | `:474`, `:748` | |
| 20 | S → A16(`S`'s SHA in post-build portion) | P | `:474`, `:695` | |
| 21 | ANCHOR_SET → A17 | P | `:475`, `:692`, `:699` | |
| 22 | S → A12(`S`'s SHA in post-build portion) | P | `:470`, `:695` | |
| 23 | H → S | C | `:416` "one commit whose parent is the pre-existing substantive head"; `:712` | |
| 24 | S → E | C | `:423` "whose direct parent is the pre-build anchor commit `S`"; `:718` | Acyclic and correct |

#### Group B — digest-containment edges

| # | Edge | Kind | Evidence | Note |
|---|---|---|---|---|
| 25 | A17 → A14 | D | `:472` A14's entry list contains **A17** | **MC-1 closing edge (1 of 2)** |
| 26 | A14 → A17 | D | `:472` "its own digest is recorded in A17"; `:475` "the digests of A1, A2, A7, **A14**, A15" | **MC-1 closing edge (2 of 2)** |
| 27 | A1 → A14 | D | `:472` | |
| 28 | A2 → A14 | D | `:472` | |
| 29 | A4 → A14 | D | `:472` | |
| 30 | A5 → A14 | D | `:472` | |
| 31 | A6 → A14 | D | `:472` | |
| 32 | A7 → A14 | D | `:472` | |
| 33 | A8 → A14 | D | `:472` | |
| 34 | A9 → A14 | D | `:472` | |
| 35 | A12(open) → A14 | D | `:472` | **MC-2 class** |
| 36 | A15 → A14 | D | `:472` | |
| 37 | A16(pre-build) → A14 | D | `:472` | **MC-2 closing edge** |
| 38 | A1 → A17 | D | `:475` | |
| 39 | A2 → A17 | D | `:475` | |
| 40 | A7 → A17 | D | `:475` | |
| 41 | A15 → A17 | D | `:475` | |
| 42 | A3 → A11 | D | `:469` "`package_digests` over A3, A10, A12(final), A13 and A16" | |
| 43 | A10 → A11 | D | `:469` | |
| 44 | A12(final) → A11 | D | `:469` | **Future reference — §4.1** |
| 45 | A13(final) → A11 | D | `:469` | **Future reference — §4.2** |
| 46 | A16(result/delta) → A11 | D | `:469` | |
| 47 | `c6e5d058…` → A16 | D | `:474` (verbatim baseline digest field); `:808` | |
| 48 | A16 → A17 | X | `:474` field `a17_anchor_ref` | Reference, not a digest. **Consumed by nothing — §6.3** |

#### Group C — freeze containment

| # | Edge | Kind | Evidence |
|---|---|---|---|
| 49 | A1 → S | F | `:416`, `:691`, `:713` |
| 50 | A2 → S | F | `:416`, `:713` |
| 51 | A4 → S | F | `:416`, `:713` |
| 52 | A5 → S | F | `:416`, `:713` |
| 53 | A6 → S | F | `:416`, `:713` |
| 54 | A7 → S | F | `:416`, `:713` |
| 55 | A8 → S | F | `:416`, `:713` |
| 56 | A9 → S | F | `:416`, `:713` |
| 57 | A12(open) → S | F | `:416`, `:713` |
| 58 | A14 → S | F | `:416`, `:713` |
| 59 | A15 → S | F | `:416`, `:713` |
| 60 | A16(pre-build) → S | F | `:416`, `:713` |
| 61 | A17 → S | F | `:416`, `:713` |
| 62 | A3 → E | F | `:719` |
| 63 | A10 → E | F | `:719` |
| 64 | A11 → E | F | `:719` |
| 65 | A12(final) → E | F | `:719` |
| 66 | A13 → E | F | `:719` |
| 67 | A16(result/delta) → E | F | `:719` |

#### Group D — verification edges

| # | Edge | Kind | Evidence |
|---|---|---|---|
| 68 | C2 `BASELINE_INPUT_EXISTS` verifies A1's path novelty | V | `:408`, `:991` |
| 69 | C3 verifies A1's recorded digest | V | `:409` |
| 70 | C6 consumes A1 (§5.4 step 6 perturbs A1) | V | `:412`, `:535–554` |
| 71 | C7 verifies the render digest (A2) against the manifest | V | `:413` |
| 72 | C7a verifies `sha256(scratch discovery) == manifest[A1]` | V | `:414`, `:684` |
| 73 | C7a verifies `sha256(scratch entitlements) == manifest[A2]` | V | `:414`, `:685` |
| 74 | C7a verifies `bytes(scratch entitlements) == A2` | V | `:414`, `:686` |
| 75 | C7b re-reads every anchored digest **from the commit object `S`** | V | `:416`, `:693–694` |
| 76 | C7c verifies `sha256(worktree X) == sha256(git cat-file -p S:<X>)` for X ∈ {A1, A2, A7, A14, A15, A17} | V | `:420`, `:743` |
| 77 | C7c verifies `sha256(scratch entitlements) == manifest[A2]` | V | `:744` |
| 78 | C7c verifies `sha256(scratch discovery) == manifest[A1]` | V | `:745` |
| 79 | C7c verifies `parsed(A3) == parsed(A2)` | V | `:746` |
| 80 | C9 parses A3 against A15's declared allowlist | V | `:417`, `:485`, `:595–622` |
| 81 | C9 `SIGNING_IDENTITY_DRIFT` compares against A9 | V | `:417`, `:1005` |
| 82 | C10 §5.4 step 1 verifies `MANIFEST.sha256` (A14) — hence A1, A2, A4, A5, A6, A7, A8, A9, A12(open), A15, A16(pre-build), A17 | V | `:512–515` |
| 83 | C10 §5.4 step 2 verifies A7 against the frozen blobs | V | `:516` |
| 84 | C10 §5.4 steps 3–5 require `bytes(render N) == A2` | V | `:517–534` |
| 85 | C10 §5.4 step 6 non-vacuity controls over A1 | V | `:535–554` |
| 86 | C10 §5.4 step 7 re-validates the policy on the frozen bytes | V | `:555–556` |
| 87 | C10 §5.4 step 8 records A2 ≡ signed bytes and `parsed(A3) == parsed(A2)` | V | `:557–563` |
| 88 | C11 binds A3 to the signed app package | V | `:485` "C11 app-package binding" |
| 89 | C11 collision check on A12 | V | `:422`, `:494` |
| 90 | C12 package-binding invariants over A4, A5, A10, A11, A13, A16 | V | `:423`, `:486–487`, `:492–493`, `:495`, `:498` |
| 91 | C12 path-provenance audit over every digest recorded in A11, A12, A13, A14, A16, A17 | V | `:773–786` |
| 92 | §5.5 generation-separation check on A12's run id / directory | V | `:569–570` |
| 93 | C9a validates that every pinned/discovered root exists | V | `:418` |
| 94 | C9b derives `target_safety_state` (A10) | V | `:419` |
| 95 | §5.4 step 9 defers off-host reproduction | V | `:564–565` |

#### Group E — authority / binding edges

| # | Edge | Kind | Evidence | Note |
|---|---|---|---|---|
| 96 | A16.`od_1_reading` → C7c's B1 row (selects whether B1 is evaluated) | B | `:747`, `:828` | **MC-3 — producer-authored selector** |
| 97 | A16.`od_1_reading` + A16.`b1_result` → `BASELINE_ANCHOR_NOT_APPLIED` | B | `:748`, `:1001` | **MC-3** |
| 98 | A16.`owner_authorization_ref`/`superseded_value`/`replacement_value`/`owner_visible_delta` → V2 | B | `:835–837`, `:1014` | V2 unimplemented at Tier 0 (`:962`, `:1030`) |
| 99 | A12's generation identity → `GENERATION_IDENTITY_COLLISION` | B | `:422`, `:1010` | Code **never defined** (MC-4) |
| 100 | S24/S25 path → `GENERATION_NAMESPACE_REUSE` | B | `:570`, `:1010` | |
| 101 | `c6e5d058…` → B1's right-hand side | B | `:808` | |
| 102 | A17.`baseline_predicate_binding` → (declared OD-1 path read) | B | `:475` | **Consumed by nothing — §6.3** |
| 103 | A16.`load_bearing = true` | B | `:474` | **Consumed by nothing — §6.3** |
| 104 | A7 records that the substantive blobs are byte-unchanged from H | V | `:714` | |
| 105 | Generation identity → `GENERATION_IDENTITY_ALREADY_EXISTS` | B | `:407`, `:990` | |
| 106 | §5.6 allowlist → C9's reference set | B | `:595–598` | Declared but **not fireable at Tier 0** (`:1004`) |
| 107 | A2 → `SIGNING_ENTITLEMENTS_NOT_FROZEN` | B | `:997` | |
| 108 | A1 → `RENDER_INPUT_NOT_FROZEN` | B | `:995` | |
| 109 | A3 → `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` | B | `:1000` | |
| 110 | A17's anchor set → `FROZEN_EVIDENCE_MUTATED_BY_BUILD` | B | `:743`, `:999` | |

#### Group F — prose-implication edges with no mechanical table row

| # | Edge | Kind | Evidence | Note |
|---|---|---|---|---|
| 111 | OD-1_RULING ⇢ A16 | X | `:828` "The recorded `od_1_reading` in A16 **governs**" | The governing relation is asserted in prose; **no step writes the ruling into A16** |
| 112 | A11 ⇢ carries the C7c verification result | X | `:469`, `:493` | |
| 113 | S ⇢ "the run ledger" (S's SHA recorded there) | X | `:416`, `:695`, `:715` | Ledger identity ambiguous (`:730–735`); outside the `:773–776` audit |
| 114 | A7 ⇢ H (unchangedness recorded) | X | `:714` | |
| 115 | A16 ⇢ A17 (`a17_anchor_ref`) | X | `:474` | Duplicate of #48 |
| 116 | A2 ⇢ SIGNED_BUNDLE | X | `:558–563`, `:646–650` | Byte-identity asserted; enforced only via the scratch copy at C7a |

**Edge count: 116** (24 production/commit, 24 digest-containment, 19 freeze, 28 verification, 15 binding,
6 prose-implication; overlaps by design where an edge is both, e.g. #37).

---

## 2. Deliverable 2 — Cycle analysis

### 2.1 MC-1 verified independently from the design bytes (not from the closeout)

**Method.** I read the two rows myself and reproduced them byte-exactly (`sed -n '472p;475p'`; C-6).

`:472` (A14, `MANIFEST.sha256`) states, verbatim, that A14 is:

> "the **frozen-input manifest**: the digest of every artifact that exists at the pre-build freeze
> (A1, A2, A4, A5, A6, A7, A8, A9, A12(open), A15, A16(pre-build), **A17**), verifiable with
> `shasum -c`. … its own digest is recorded in A17."

`:475` (A17, `signer-input-anchors.json`) states, verbatim, that A17 holds:

> "the digests of **A1, A2, A7, A14, A15**, as read from the commit object `S`"

**Result.** Two edges close a 2-cycle:

* `A17 → A14` (edge #25): A14's bytes contain `sha256(A17)`.
* `A14 → A17` (edge #26): A17's bytes contain `sha256(A14)`.

Both artifacts are committed **in the same commit `S`** (`:416` "Commit the pre-build frozen inputs and
anchors — … A14, … A17"; `:713` the `S` block lists both). Therefore the cycle is not merely mutual — it
is **intra-tree**: one commit tree must simultaneously contain A14 = `f(sha256(A17))` and
A17 = `g(sha256(A14))`. Substituting gives A17 = `g(sha256(f(sha256(A17))))`, a hash fixed-point
equation with no constructive solution.

**Sharper form (worth stating explicitly):** because `sha256(A14)` is a function of A14's bytes and A14's
bytes are a function of `sha256(A17)` and A17's bytes are a function of `sha256(A14)`, **A14 is required
to encode a value that is a function of `sha256(A14)`.** This is the "self-digest" defect class the
design itself names at `:698–704` and `:1369` (E-33) — recurring on the pair that carries the MB-5
mechanism. **MC-1 independently CONFIRMED.**

C7b's own guard makes the failure mandatory, not merely possible: `:693–694` requires each anchor to read
back from `S` equal, and `:998` binds `PREBUILD_ANCHOR_NOT_FROZEN` to a **stop** — no build may run. So
C9 is unreachable on a correct run.

### 2.2 Additional cycles the closeout did NOT name

All five below are `MEASURED` from the design bytes. They are *path-granularity* cycles: the design's
defence is a byte-state split asserted at `:699–700` ("A12 and A16 have an `S`-committed portion and an
`E`-committed portion") which is **never operationalized** — there is no second path, no sub-object
split, and no field-set partition of A16 into its two portions anywhere in the document (§6.4).

| # | Cycle | Closing edges | Evidence |
|---|---|---|---|
| **CY-2** | `A12 → S → A12` (path identity of `generation.json`) | A12(final) contains `S`'s SHA (#22); `S` contains A12(open) (#57) | `:470`, `:695` vs `:713` |
| **CY-3** | `A16 → S → A16` (path identity of `baseline-identity.json`) | A16(post-build) contains `S`'s SHA (#20); `S` contains A16(pre-build) (#60) | `:474`, `:695` vs `:713` |
| **CY-4** | `A12 → A14 → S → A12` | A14 digests A12(open) (#35); A14 ∈ `S` (#58); S → A12 (#22) | `:472` vs `:713` |
| **CY-5** | `A16 → A14 → S → A16` | A14 digests A16(pre-build) (#37); A14 ∈ `S` (#58); S → A16 (#20) | `:472` vs `:713` |
| **CY-6** | **Chronological cycle.** A11's creating stage is C10 (#11) but A11's bytes must contain `sha256(A12(final))` and `sha256(A13(final))` (#44, #45), whose stages are C11. Execution order is `C7c → C10 → C11 → C12` (`:426–428`). Required order: A12/A13 before A11, i.e. **C11 before C10**. | #11 vs #44/#45 | `:426–428`, `:469`, `:471`, `:493–495` |

**CY-2/CY-3 are strictly worse than a modelling quibble.** Even if one insists A12/A16 are two
byte-objects, the design gives the verifier **no way to name or check the pre-build object**: C7c's
re-check set explicitly excludes both (`:692`, `:743`), and the only route to the pre-build bytes is
`git cat-file -p S:<path>` — which is exactly what the design does for A1, A2, A7, A14, A15, A17 and
declines to do for A12 and A16. So the two-state distinction is *asserted* but *unverifiable*.

**CY-6 means the design's stated execution order is not a topological order of its own dependency
graph.** This is not the same defect as MC-2 (which is about a *check* bound to a stage where it cannot
hold); CY-6 is about a *write* ordered before a value it consumes.

### 2.3 Cycles the design DOES avoid (affirmed)

* `E →C→ S` combined with `S/A12/A16 → E` is **not** a cycle at artifact level, because A12(final) and
  A16(result) live in `E`, and `E`'s dependency on `S` points backwards to a real ancestor. The
  two-commit lifecycle is a genuine improvement over the predecessor revision's single post-build
  commit and it is the reason `S`'s SHA in `E` is legal (`:698–701`).
* A17 does **not** digest itself (correctly stated at `:475`, `:702–704`).
* No artifact records the hash of the commit that contains it, at the *literal* level: `S`'s SHA is
  prohibited inside `S` (`:698–701`). **The prohibition is correct as stated; MC-1 and CY-2/CY-3 arise
  because the design enforces it textually rather than structurally.**

### 2.4 Acyclicity / exclusion carve-out search — result: **NONE EXISTS**

Two independent searches, both `MEASURED`:

```
$ grep -n -i -E "acyclic|topolog|\bDAG\b|cycle|circular" <design>
 27  Integrity anchor (non-circular; one authoritative owner). A document cannot record a hash of its
381  comparison of derived fields, and §27.4 governs mode-consistent lifecycle behaviour.
401  substance and makes the lifecycle executable.)
640  correction is a **two-commit lifecycle**: `S`, the pre-build anchor commit that **is** generation
1354 E-18 ... **MB-1** ...
1369 E-33 ... **parent review (RD-7)**
1443 MB-1 ...
1454 root cause (the late sole commit) ...
1456 (`MB-1/2/3` provenance/state · `MB-4/5` evidence lifecycle · `MB-6/7` authority semantics)
1457 confirmed as a primary assignment but not as a partition ...
1511 RD-7 ...
```

Not one of these is an acyclicity claim, a topological-order claim, or an exclusion carve-out for the
A-artifact graph. `:27` is about the **design document's own** integrity anchor, not about A14/A17.

```
$ grep -nE "exclud|acyclic|circular|mutual|other than A17|except A17|A17 is not|not in A14|A14 is not" <design>
 27  ... non-circular ...
1172 ... "does not authorize any change to the v3 walk" clause could otherwise be read to exclude ...
1192 ... might be read to exclude exactly that ...
1354, 1443  ... MB-1 / E-18 ...
```

The only `exclud*` hits concern **OD-8's grant scope**, not artifact references. `acyclic`, `mutual`,
`other than A17`, `except A17`, `A17 is not`, `not in A14`, `A14 is not` return **zero** hits.

**Conclusion.** The design contains **no** acyclicity proof, **no** topological order, and **no**
carve-out text. Its only structural defence is the local prohibition at `:698–704` on self-hash and
commit-self-hash, which does not reach a *transitive* mutual reference. The remediation ledger records
the corresponding check as **PASS** (`ledger.md:185`, quoted in §8.5) — see `MC-5`'s extension in §8.5.

---

## 3. Deliverable 3 — Mutable-after-freeze edges

"Frozen" means: named by a digest record that is itself committed in `S` (via A14 at `:472`, or A17 at
`:475`), and/or a member of `S` (`:416`, `:713`).

### 3.1 Artifacts whose bytes ARE written after the stage that froze them

| Artifact | Frozen by | Written again at | Protected? | Evidence |
|---|---|---|---|---|
| **A16** | A14's entry `A16(pre-build)` (#37); A16(pre-build) ∈ `S` (#60) | **C7c** — `b1_result`, `b1_observed_digest`, `b1_evidence_ref`, plus `S`'s SHA; committed in `E` | **NO.** A16 is in neither the anchored set (`:692`) nor C7c's re-check set (`:743`). Its only coverage is `shasum -c` on A14 at C10 — which is the check that then fails. | `:474`, `:498`, `:692`, `:743`, `:748`, `:1001` |
| **A12** | A14's entry `A12(open)` (#35) | **C11** — finalized `generation.json`; committed in `E` | **NO.** Same exclusion. Latent: the A14 re-verification happens at C10, *before* the C11 rewrite, so this instance does not fire at C10 — it leaves A14's A12 entry stale from C11 onward with no later check. | `:470`, `:494`, `:713`, `:743` |
| **A13** | Not in the pre-build set (no A14 entry) | Written at C9, **finalized at C11** | Two writes under one identity; C10's A11 digests the *pre-final* value | `:471`, `:495` |
| **A11** | Not in the pre-build set | Nominal creating stage **C10**, but its content requires `sha256(A12(final))` and `sha256(A13(final))` (C11). Its bytes therefore cannot be written at C10. | Contradiction | `:469`, `:493` |

### 3.2 Artifacts frozen but only manifest-protected (no direct commit-object re-check)

`A4, A5, A6, A8, A9` are members of `S` (#51–#53, #55–#56) and entries in A14 (#29–#31, #33–#34), but are **absent from
C7c's direct re-check set** `{A1, A2, A7, A14, A15} ∪ {A17}` (`:743`). Their only post-build protection
is §5.4 step 1's `MANIFEST.sha256` verification at C10 (`:512–515`).

That single protection is **destroyed by MC-2**: because A14 also lists `A16(pre-build)` and A16 is
rewritten at C7c, `shasum -c` on A14 cannot pass at C10 on a correct run. So on a correct run the
following artifacts have **no effective post-build immutability check at all**:
`A4, A5, A6, A8, A9` (and `A12(open)`, `A16(pre-build)`).

This matches the closeout's `:112` observation; it is reproduced here from the edge set rather than
assumed, and it is an **instance-level consequence of MC-2**, not a separate blocker.

### 3.3 The freeze mechanism itself is sound where it is used

Where the design *does* compare against the commit object (`:743`), immutability is by content
addressing and needs no new tooling (`:735`). The defects above are **coverage** defects — the mechanism
is right, the covered set is wrong — plus the two by-design rewrites.

---

## 4. Deliverable 4 — Future-reference edges (pre-build object depending on a post-build value)

| # | Edge | Nominal time of the consumer | Time of the producer | Evidence |
|---|---|---|---|---|
| F-1 | A11 (created **C10**) → digests `A12(final)` (**C11**) | C10 | C11 | `:469`, `:493`, `:494` |
| F-2 | A11 (created **C10**) → digests `A13` (**finalized C11**) | C10 | C11 | `:469`, `:471`, `:495` |
| F-3 | A14 (frozen in `S` at **C7b**) → digest entry `A16(pre-build)`, a byte-state that ceases to exist on disk at **C7c** | C7b | C7c (rewrite) | `:472`, `:474`, `:498` |
| F-4 | A14 (frozen in `S` at **C7b**) → digest entry `A12(open)`, a byte-state that ceases to exist on disk at **C11** | C7b | C11 (finalize) | `:472`, `:470`, `:494` |
| F-5 | §5.4 step 1 at **C10** verifies `A16(pre-build)` against the frozen manifest | C10 | C7c (rewrite) | `:512–515`, `:498` |

F-1 and F-2 are the **only strictly pre-build-ish** future references, and they are the ones the
closeout records as `NB-C` — they are *not* material blockers because A11 is a `E`-side artifact. I
disagree with downgrading F-1/F-2 to non-material: A11 is the design's **§5.4 proof record and the
carrier of the C7c verification result** (`:469`, `:493`), i.e. the artifact a certifier would read to
learn whether the build was clean. An artifact whose bytes are ordered at C10 while its content cannot
exist before C11 is a straightforward ordering contradiction, and `EDITORIAL_INFERENCE`: it is the same
defect class as CY-6, and CY-6 is a blocker-class ordering inconsistency. I record it as
**material-but-unnamed** and leave the disposition to the parent.

F-3/F-4/F-5 are the "frozen pre-build object references a value the run itself mutates" family, i.e.
the MC-2 root. **No pre-build object may depend on a post-build value** — the design violates this three
times.

Note the direction that is *legal* and correctly handled: post-build objects referencing pre-build values
(A16 → `S`, A12 → `S`, A3 → A2, A11 → A14) are fine, because `S` precedes `E`.

---

## 5. Deliverable 5 — Self-reference edges

### 5.1 Required-to-contain-own-digest

| # | Claim | Status |
|---|---|---|
| S-1 | **A14 is transitively required to contain a function of `sha256(A14)`** via A17 (edges #25/#26). | **VIOLATED — this is MC-1.** |
| S-2 | A17 required to contain a digest of itself. | **NOT PRESENT** (correctly fixed). `:475` "A17 records no digest of itself"; `:702–704`; `:1369`. |
| S-3 | Any artifact required to record `sha256` of the commit that contains it. | **NOT PRESENT at artifact level.** `S`'s SHA is prohibited inside `S` (`:698–701`). |
| S-4 | The design document required to assert its own digest. | **NOT PRESENT.** `:27–36` states the non-circular, externally-owned anchor; the design's blob/sha256/line-count live in the remediation ledger and the introducing commit SHA in the closeout. Independently confirmed: `:27–36` read in full. |
| S-5 | The closeout required to assert its own commit SHA. | **NOT PRESENT.** `closeout.md:23` explicitly declines and routes it to the ledger. |

### 5.2 Residual ambiguity in the commit diagram

`:715`, inside the `S` block of the ASCII commit graph, reads:

```
│       SHA recorded in A12, A16 and the run ledger
```

Rendered inside the `S` node, this line is misleading against `:698–701` (which forbids `S`'s SHA in any
`S`-committed portion of A12/A16). The `E`-side rewording in `:719` ("adds A3, A10, A11, A12(final), A13,
A16(result/delta)") makes the intent recoverable, and `:695–700` states the rule correctly. This is a
**documentation-level ambiguity**, not an unsatisfiability — but it is the same sentence that a reader
would use to reconstruct the lifecycle, so I record it. `EDITORIAL_INFERENCE`.

### 5.3 Digest-coverage census (a self-reference-adjacent gap the closeout did not name)

Which artifacts are named by some digest record?

```
named by A14 (:472):  A1 A2 A4 A5 A6 A7 A8 A9 A12(open) A15 A16(pre) A17
named by A17 (:475):  A1 A2 A7 A14 A15
named by A11 (:469):  A3 A10 A12(final) A13 A16
```

* **A11 is named by no digest record anywhere.** It is retained (inside `E`) and its contents are
  audited by `:773–776`, but **no record binds its bytes**. A reader verifying the package cannot check
  A11 against any declared value; only `E`'s content addressing stands behind it. `MEASURED` (C-10).
  Consequence: the artifact carrying the reproduction proof and the C7c result is the one artifact with
  no declared digest. This compounds `R12` (`:1033`, producer-authored self-attestation). I record it as
  a finding; disposition is the parent's.
* **A14 and A17 are named only by each other** — the circular closure of MC-1/CY-1.
* A17's own bytes are covered by C7c's direct comparison (`:743`) — good — but **only** after `S` exists;
  nothing names A17's digest outside the cycle.

---

## 6. Deliverable 6 — Ambiguous-ownership relations

### 6.1 Creating step stated but not performed by that step's action

| # | Relation | Problem | Evidence |
|---|---|---|---|
| AO-1 | **A8's creating step** | The lifecycle table gives A8's creating stage as **C7b** (`:490`), but C7b's action is "Commit the pre-build frozen inputs and anchors" (`:416`) — it commits, it does not create. C1 is the natural creator ("Freeze the generation identity, the tool-source identities…", `:407`), and R-B's parallel table assigns A8 to **C1** (`R-B:549`). Neither action text names A8's creation. | `:407`, `:416`, `:490`, `R-B:549` |
| AO-2 | **A4's creating step vs A6/A9** | A4, A6, A9 all share creating stage C8 (`:486`, `:488`, `:491`), but C8's action (`:415`) mentions only "environment provenance, the effective run configuration, the signing identity, and the generation identity" — the four map to A6, A4, A9, A12 loosely, and the mapping is left to the reader. | `:415`, `:486–491` |

### 6.2 Predicates with no enforcing step, and fields with no consumer

Census (`grep -c`, C-5). "Unconsumed" = occurs only at its own definition site.

| # | Node / field | Occurrences | Consumed by | Verdict |
|---|---|---|---|---|
| AO-3 | A17 `baseline_predicate_binding` | **1** (`:475`) | **nothing** | **Declared-but-unconsumed.** Worse: it is a **second, independent declaration of the OD-1 branch**, living in an **anchored** artifact, while the predicate at `:747` reads the *other* declaration (A16's `od_1_reading`). **No predicate requires the two to agree.** This is the A17 twin of MC-3 and the closeout does not name it. `MEASURED`. |
| AO-4 | A16 `a17_anchor_ref` | **1** (`:474`) | nothing | Declared-but-unconsumed |
| AO-5 | A16 `b1_predicate`, `b1_predicate_subject`, `b1_binding_stage` | 1 each (`:474`) | nothing | Declared-but-unconsumed. `b1_binding_stage = "C7c"` is a producer-authored claim about *where the predicate binds*; nothing validates it against §5.2. |
| AO-6 | A16 `b1_observed_digest`, `b1_evidence_ref` | 1 each (`:474`) | nothing | Declared-but-unconsumed. `b1_observed_digest` is precisely the field that would permit an **independent** check of B1's measured value; `:748` instead re-reads the live measurement, so the field is dead and the only B1 record is `b1_result` (a boolean). |
| AO-7 | A16 `step_d_clause_1_disposition` | 2 (`:474`) | nothing | The design calls this the "explicit discriminator" (`:1449`), but **no predicate reads it**; only `od_1_reading` is read (`:747`, `:828`, `:831`, `:835`). |
| AO-8 | A16 `historical_value_retained` | 1 (`:474`) | nothing | Declared-but-unconsumed |
| AO-9 | A16 `load_bearing = true` | 1 (`:474`, unhyphenated literal) | nothing | The *concept* "load-bearing" is used 22 times; the **field** is read by no predicate. |
| AO-10 | `GENERATION_IDENTITY_COLLISION` | 2 (`:422`, `:1010`) | — | **Never defined.** Bound to C11 and named in §8; no semantics anywhere. |
| AO-11 | **OD-1_RULING → A16** | — | no step writes it | **A predicate with no enforcing step** and a producer-authored selector. `:828` says the recorded reading *governs*; `:568–591` requires A16's reading to agree with "the disposition and result it carries" — i.e. the design requires A16 to agree **with itself**, not with the owner. This is MC-3 stated as a graph property. |
| AO-12 | **V2** | `:835–837`, `:1014`, `:962`, `:1030` | no step | Self-declared "not step-bound"; implementation assigned to Tier 1 (`:962`). |
| AO-13 | **V1** | `:1013`, `:1030` | no step | Self-declared not step-bound; "no host surface today". |
| AO-14 | **§5.6 allowlist closure** | `:595–622`, `:1004` | no implementation | Declared a security failure, explicitly "NOT fireable at Tier 0" (`:1004`). |
| AO-15 | **C9a's measurement** | `:418`, `:1006` | no artifact home | C9a validates root existence **after** A5 was written at C5 (`:487`), and no artifact records C9a's result. The §5.8 rule "No pinned-but-absent root rendered as if present" is therefore not bound to evidence. |

### 6.3 Nodes with no single creating/owning step or no consumer

| # | Node | Problem | Evidence |
|---|---|---|---|
| AO-16 | **A12** | Two surfaces disagree: `:494` lists a consumer ("C11 collision check") while `:502` states "the only artifact without a consumer is A12". | `:494` vs `:502` |
| AO-17 | **"the run ledger"** | Not in the artifact table, not in any commit, ambiguous between the generation run directory and `docs/agent-runs/<run_id>/ledger.md`; the design itself concedes the ambiguity. It is **outside** the `:773–776` retention audit, yet it is the one home for `S`'s SHA that a human reads. | `:416`, `:695`, `:715`, `:730–735` |
| AO-18 | **A16's pre-build/post-build field partition** | The design states A16 "has an `S`-committed portion and an `E`-committed portion" (`:699`) but **never enumerates which fields are in which portion**. Under OD-1(a) the candidate pre-build fields are `od_1_reading`, `step_d_clause_1_disposition`, the baseline digest, `b1_predicate`, `b1_predicate_subject`, `b1_binding_stage`; the candidate post-build fields are `b1_result`, `b1_observed_digest`, `b1_evidence_ref`. **The exact bytes that A14 digests as `A16(pre-build)` are therefore undefined.** This is the operational half of MC-2 and MC-3 and is not named by the closeout. | `:474`, `:699`, `:472` |
| AO-19 | **A11** | Created at C10 but content-ordered after C11 (§4 F-1/F-2); **also** named by no digest record (§5.3). Two independent ownership anomalies in one node. | `:469`, `:493` |
| AO-20 | **`E`'s own SHA** | The design does not state where `E`'s SHA is recorded. (The closeout handles its own analogue correctly at `closeout.md:23`.) | design `:423`, `:717–719` |
| AO-21 | **Unspecified "package binding"** | A4, A5, A10, A11, A13, A16 are each listed as consumed by "C12 package binding" (`:486–487`, `:492–493`, `:495`, `:498`), but the three `EVIDENCE_PACKAGE_*` codes (`:1012`) name none of them. | `:486–498` vs `:1012` |
| AO-22 | **A5's claimed C7a consumer** | A5's row claims it is consumed by "C7a argv/output-root echo" (`:487`), but C7a's acceptance table has exactly three conditions, none of which references A5. | `:487` vs `:680–686` |
| AO-23 | **A6 / A8 consumers** | A6 is "consumed by C10 interpreter/tool pin; C12" and A8 by "§5.5; C12" — but C10's action (`:421`) and §5.5's bullets (`:569–593`) name neither. | `:488`, `:490` |
| AO-24 | **A3's byte-stream specification** | A3 is defined by a *procedure* ("stdout only") rather than by a content type; the measurement shows three different digests for three plausible readings of the same command (`:461`). A3's identity is therefore owned by the procedure text, and no field in the package records which stream was taken. | `:461`, `:1000` |
| AO-25 | **A9 dual role** | §8 `:1005` gives `SIGNING_IDENTITY_DRIFT`'s bound step as "C9, **A9**" — an artifact id in a stage column. A9 is both a provenance record and the reference for a predicate; only the latter is a binding. | `:1005` |
| AO-26 | **`ENTITLEMENT_POLICY_INVARIANT_VIOLATION`** | Bound to C9 (`:1003`) but no surface defines the "policy invariant" distinct from the §5.6 allowlist. | `:1003` vs `:595–622` |
| AO-27 | **`C15` as a consumer** | Named as a consumer of A4 and A10 (`:486`, `:492`) but `C15` is a v3 ordered-walk predicate outside this design; the interface is unspecified. | `:486`, `:492` |

### 6.4 Structured summary

* **Predicates with no enforcing step:** AO-11 (`od_1_reading` → B1 branch), AO-12 (V2), AO-13 (V1),
  AO-14 (allowlist closure).
* **Declared-but-unconsumed fields:** AO-3 through AO-9 (seven fields, four entirely unique to one line).
* **Nodes with no single creating step:** AO-1 (A8). **No consumer:** AO-16 (A12). **No digest record:**
  AO-19 (A11). **Undefined bytes:** AO-18 (A16's partition). **Ambiguous home:** AO-17 (run ledger).

---

## 7. Deliverable 7 — Proposed acyclic replacement graph

**Hypothesis under test:**
`OWNER RULING → FROZEN PRE-BUILD INPUT SET → PRE-BUILD ANCHOR → BUILD/SIGN → POST-BUILD MEASUREMENTS → RESULT MANIFEST → EVIDENCE PACKAGE`.

Design constraints applied: minimize node count and challenge every node; no artifact in the frozen
pre-build set may be rewritten after the anchor; no pre-build object may depend on a post-build value;
no producer-authored field may select a security branch.

### 7.1 Structural principles (these are *shape* constraints, not new checks)

* **G-1 (One manifest).** Exactly one pre-build manifest node exists, and **no node digests it**. Its
  integrity comes from commit containment plus content addressing.
* **G-2 (Write-once pre-build).** Every pre-build node has exactly one write, before the anchor commit.
* **G-3 (No forward reference).** No node in the pre-build set has an in-edge from any post-build node.
* **G-4 (Owner-only selectors).** Every security-branch selector has in-edges from owner nodes only.
* **G-5 (Manifest last).** The result manifest is created after every measurement it records, and nothing
  it records depends on it.
* **G-6 (No self-hash).** No node digests itself or the commit that contains it.
* **G-7 (Codes are node properties).** Every failure code is attached to exactly one gate node.

### 7.2 Node list (23 nodes, down from 38)

**Stage 0 — OWNER RULING (sources; no digests)**

| Node | Replaces | Content |
|---|---|---|
| N1 `OD1_BRANCH` | OD-1 reading | The owner's A/B choice. **The only source of the security branch.** |
| N2 `OD1_BASELINE_LITERAL` | `c6e5d058…` | The historical baseline digest as an authority constant, not a producer measurement |
| N3 `OWNER_GRANTS` | OD-3, OD-5…OD-9 | Generation-B authorization, V1/V2 scope, bundle retention |
| N4 `FROZEN_AUTHORITY` | `f6b89017…`, `2869bae5…`, `c0b665d7…` | The frozen surfaces generation B must not change |

**Stage 1 — FROZEN PRE-BUILD INPUT SET (all committed in `S`; write-once)**

| Node | Replaces | Content |
|---|---|---|
| N5 `TOOL_SOURCE_IDENTITY` | A7 | Renderer / discovery / build-app blobs |
| N6 `ALLOWLIST` | A15 | §5.6 permitted/forbidden key sets |
| N7 `FROZEN_DISCOVERY` | A1 | The render input, verbatim |
| N8 `RENDER_INPUTS` | A5 | Effective input projection + recorded argv + output-root source |
| N9 `RENDERED_POLICY` | A2 | The renderer output, verbatim, on its own generation path |
| N10 `RUN_CONFIG` | A4 | Effective run-config bytes |
| N11 `SIGNING_IDENTITY` | A9 | Approved leaf CN / team / bundle id / DR form |
| N12 `OD1_BRANCH_DECLARATION` | A16 pre-build portion | **A transcription of N1**, not a producer election; cross-checked against N1 before the anchor |
| N13 `PRE_BUILD_MANIFEST` | **A14 ∪ A17** | The single `shasum -c` list over N5–N12 plus the tool-source digests. **Does not list itself.** |

**Stage 2 — PRE-BUILD ANCHOR**

| Node | Replaces | Content |
|---|---|---|
| N14 `S` | `S` | Commit object whose tree contains N5–N13. The anchor of record. Nothing inside it records its own SHA. |

**Stage 3 — BUILD / SIGN**

| Node | Replaces | Content |
|---|---|---|
| N15 `SIGNED_BUNDLE` | the signed app | Built from **scratch copies** of N7/N9, never from the tracked paths. Retained tracked iff N3/OD-9 says so. |

**Stage 4 — POST-BUILD MEASUREMENTS (each written once, after the build)**

| Node | Replaces | Content |
|---|---|---|
| N16 `SIGNED_ENTITLEMENT_EXTRACTION` | A3 | stdout-only `codesign -d --entitlements :-` on N15 |
| N17 `POST_BUILD_POLICY_RESULT` | A16 result **∪** parsed-equality **∪** allowlist | One node: B1 (`sha256(N16) ?= N2`, selected by N12), `parsed(N16) == parsed(N9)`, allowlist closure over N16 |
| N18 `TARGET_SAFETY` | A10 | The v3-bound target-safety artifact regenerated for this generation |
| N19 `DETERMINISTIC_RERENDER_PROOF` | the proof-record half of A11 | The §5.4 proof incl. non-vacuity controls, read against `S` |
| N20 `APP_DIGEST` | A13 | Sorted per-file digest over N15. **One write.** |

**Stage 5 — RESULT MANIFEST**

| Node | Replaces | Content |
|---|---|---|
| N21 `RESULT_MANIFEST` | A11 minus the proof, plus the post-build digest home | Created **last**; carries the analysis of N17, the proof record of N19, `package_digests` over N16, N17, N18, N19, N20 (and N15 iff retained), and a reference to N14. |

**Stage 6 — EVIDENCE PACKAGE**

| Node | Replaces | Content |
|---|---|---|
| N22 `E` | `E` | The single evidence-package commit; direct parent is N14 |
| N23 `RUN_LEDGER` | "the run ledger" | **Non-evidence, non-authoritative.** Records N14's and N22's SHAs for human traceability only. Not a digest authority, not in the retention audit. |

**Nodes deliberately removed — and why**

| Removed | Reason |
|---|---|
| **A17** | Merged into N13. Its sole function was to hold the pre-build anchor digests; keeping both A14 and A17 is what creates MC-1. |
| **A14** | Merged into N13 (same as above, one manifest either way). |
| **A12** `generation.json` | Declared **non-load-bearing** (`:470`, `:592`) and recorded as consumer-less (`:502`). Its identity function is served by the run-directory path (checked before the anchor) and by `E`'s parent pointer (observable, needs no artifact). Removing it deletes the A12(open)→A12(final) rewrite, the CY-2/CY-4 cycles, and the A14→A12 entry. |
| **A6** `environment-provenance.json` | Never enters the rendered bytes (`D:351` row 18: "RECORD ONLY … It never enters the rendered bytes"). Folded as a provenance section of N10/N13. *Reconsideration trigger:* any predicate that reads it. |
| **A8** `execution-source-identity.json` | "RE-DERIVABLE" from the frozen commit (`D:350` row 17). Re-derived at verification instead of stored. *Reconsideration trigger:* if determinism of the re-derivation cannot be demonstrated. |
| **A16** as a single node | Split into N12 (owner-sourced, pre-build, never rewritten) and N17 (post-build, written once). |
| scratch dir, `$BUILD_ROOT` products | Already non-nodes (`:506–508`, `:773–776`). |

### 7.3 Edge list (edge `X → Y` = `Y` depends on `X`; `X` must exist first)

| # | Edge | Kind |
|---|---|---|
| 1 | N1 → N3 | B (the grant is issued under a named branch) |
| 2 | N1 → N12 | P/B (the owner ruling is the source of the declaration; the pre-build check binds `N12.branch == N1.branch`) |
| 3 | N2 → N12 | P (the literal is recorded) |
| 4 | N4 → N5 | P (tool identity is measured against the frozen authority surfaces) |
| 5 | N3 → N14 | P (the grant authorizes the anchor commit) |
| 6 | N7 → N8 | P (the projection describes the frozen discovery) |
| 7 | N5 → N13 | D |
| 8 | N6 → N13 | D |
| 9 | N7 → N13 | D |
| 10 | N8 → N13 | D |
| 11 | N9 → N13 | D |
| 12 | N10 → N13 | D |
| 13 | N11 → N13 | D |
| 14 | N12 → N13 | D |
| 15 | N5 → N14 | F |
| 16 | N6 → N14 | F |
| 17 | N7 → N14 | F |
| 18 | N8 → N14 | F |
| 19 | N9 → N14 | F |
| 20 | N10 → N14 | F |
| 21 | N11 → N14 | F |
| 22 | N12 → N14 | F |
| 23 | N13 → N14 | F |
| 24 | N14 → N15 | P (§5.1 clause 1: no build before the anchor) |
| 25 | N7 → N15 | P (the scratch copy of the frozen discovery is the build input) |
| 26 | N9 → N15 | P (the scratch copy of the rendered policy is what is signed) |
| 27 | N10 → N15 | P (effective run config) |
| 28 | N11 → N15 | B (`SIGNING_IDENTITY_DRIFT`) |
| 29 | N5 → N15 | B (the unchanged build/sign tool) |
| 30 | N15 → N16 | P (extraction from the signed bundle) |
| 31 | N16 → N17 | P/V |
| 32 | N12 → N17 | B (**the only** branch selector; owner-sourced) |
| 33 | N6 → N17 | B (allowlist closure) |
| 34 | N9 → N17 | V (`parsed(N16) == parsed(N9)`) |
| 35 | N2 → N17 | B (B1's right-hand side) |
| 36 | N15 → N18 | P (target-safety regeneration for this generation) |
| 37 | N5 → N19 | V (tool-source identity) |
| 38 | N14 → N19 | V (the proof reads anchored values from `S`) |
| 39 | N7 → N19 | V (re-render from the frozen discovery) |
| 40 | N9 → N19 | V (byte-equality of renders #1–#3) |
| 41 | N15 → N20 | P (app digest) |
| 42 | N16 → N21 | D |
| 43 | N17 → N21 | D |
| 44 | N18 → N21 | D |
| 45 | N19 → N21 | D |
| 46 | N20 → N21 | D |
| 47 | N14 → N21 | X (a **reference** to `S`, not a digest; optional) |
| 48 | N16 → N22 | F |
| 49 | N17 → N22 | F |
| 50 | N18 → N22 | F |
| 51 | N19 → N22 | F |
| 52 | N20 → N22 | F |
| 53 | N21 → N22 | F |
| 54 | N15 → N22 | F (iff OD-9 retains the bundle) |
| 55 | N14 → N22 | C (**`E`'s direct parent is `S`**) |
| 56 | N14 → N23 | P (non-authoritative pointer) |
| 57 | N22 → N23 | P (non-authoritative pointer) |

**57 edges.** No edge targets N13 from a node that N13 depends on: N13's in-edges are exactly #7–#14,
all from stage-1 leaves. **No node lists its own digest, and no node lists the digest of its manifest.**

### 7.4 Topological ordering — proof of acyclicity by exhibition

Assign each node its position in the following linear order. **Claim: every edge `X → Y` has
`position(X) < position(Y)`.** Checking each edge against the order below:

```
 1. N1  OD1_BRANCH                     (edges in: none)
 2. N2  OD1_BASELINE_LITERAL           (none)
 3. N4  FROZEN_AUTHORITY               (none)
 4. N3  OWNER_GRANTS                   (#1: N1→N3, 1<4)
 5. N5  TOOL_SOURCE_IDENTITY           (#4: N4→N5, 3<5)
 6. N6  ALLOWLIST                      (none)
 7. N7  FROZEN_DISCOVERY               (none)
 8. N8  RENDER_INPUTS                  (#6: N7→N8, 7<8)
 9. N9  RENDERED_POLICY                (production from N7; N7 in stage 1)
10. N10 RUN_CONFIG                     (none)
11. N11 SIGNING_IDENTITY               (none)
12. N12 OD1_BRANCH_DECLARATION         (#2: N1→N12, 1<12 ; #3: N2→N12, 2<12)
13. N13 PRE_BUILD_MANIFEST             (#7–#14: sources at 5,6,7,8,9,10,11,12 all < 13)
14. N14 S   <-- PRE-BUILD GATE         (#5: N3→N14, 4<14 ; #15–#23: sources 5–13 all < 14)
15. N15 SIGNED_BUNDLE                  (#24–#29: N14,N7,N9,N10,N11,N5 all < 15)
16. N16 SIGNED_ENTITLEMENT_EXTRACTION  (#30: N15→N16, 15<16)
17. N17 POST_BUILD_POLICY_RESULT       (#31–#35: N16=16, N12=12, N6=6, N9=9, N2=2 all < 17)
18. N18 TARGET_SAFETY                  (#36: N15→N18, 15<18)
19. N19 DETERMINISTIC_RERENDER_PROOF   (#37–#40: N5=5, N14=14, N7=7, N9=9 all < 19)
20. N20 APP_DIGEST                     (#41: N15→N20, 15<20)
21. N21 RESULT_MANIFEST  <-- MANIFEST LAST  (#42–#47: N16=16,N17=17,N18=18,N19=19,N20=20,N14=14 all < 21)
22. N22 E   <-- PACKAGE GATE           (#48–#55: N16..N21 = 16..21, N15=15, N14=14 all < 22)
23. N23 RUN_LEDGER                     (#56: N14=14<23 ; #57: N22=22<23)
```

**No edge points backwards along this order.** Because the order is a valid topological ordering, the
graph is **acyclic by construction**. QED.

**Read as a chronological procedure**, the same order is executable:

```
OWNER RULING            (1–4)   owner issues OD-1 branch + literal; grants read
FROZEN PRE-BUILD INPUTS (5–13)  discovery captured once; render from it; identity frozen;
                                branch declaration transcribed from the owner and cross-checked;
                                single manifest written over all of the above
PRE-BUILD GATE          (14)    no build may run before this; S is created, tree = N5..N13
BUILD / SIGN            (15)    from scratch copies only
POST-BUILD MEASUREMENTS (16–20) extraction, policy result, target safety, re-render proof, app digest
RESULT MANIFEST         (21)    created last; digests only already-existing values
PACKAGE GATE            (22)    path-provenance audit; E created with S as direct parent
EVIDENCE PACKAGE        (23)    ledger pointer written, non-authoritatively
```

**Invariants restated as properties of this edge set** (each checkable by inspecting in-edges, i.e.
structurally, not by a new predicate):

1. **No artifact in the frozen pre-build set is rewritten after the anchor.** Every N5–N13 has exactly
   one writer stage and no in-edge from stage 3–6. (Violated in the current design by A16 and A12.)
2. **No pre-build object depends on a post-build value.** No N5–N13 has an in-edge from N15–N23.
   (Violated in the current design by A14's `A16(pre-build)`/`A12(open)` entries and by A11's ordering.)
3. **No producer-authored field selects a security branch.** N12's only in-edges are N1 (owner) and N2
   (authority constant). (Violated in the current design by A16's `od_1_reading`.)
4. **No self-hash and no commit-self-hash.** N13 is not a member of its own list; N14 is referenced by
   N21/N23 but records no SHA of itself; N12/N17 record no `S` SHA. (Holds in the current design *except*
   transitively via MC-1 and path-wise via CY-2/CY-3.)

### 7.5 Rejected graph shapes (preserved)

| # | Shape considered | Rejected because | Reconsideration trigger |
|---|---|---|---|
| RG-1 | Keep **both** A14 and A17, but drop A17 from A14's entry list (one-way edge A14→A17) | Leaves A17's own bytes with no digest record and no manifest membership; A17's integrity then rests solely on the commit — which is the *same* guarantee the one-node design obtains while spending one fewer node. | An authority surface mandates a separately named signer-input-anchors file. |
| RG-2 | Keep **both** A14 and A17, but exclude A14 from A17's list (one-way edge A17→A14) | Same as RG-1 with the roles swapped: A14 becomes the unrecorded node, and A14 is the larger, more load-bearing object. | Same as RG-1. |
| RG-3 | Keep A16 as **one** artifact and add A16 to C7c's re-check set | A16 must be rewritten at C7c to carry `b1_result`. A C7c re-check of A16 against `S` is therefore unsatisfiable — the identical defect class to MC-2. | None; the result must live in a node that is not in the pre-build set. |
| RG-4 | Bind the branch selector by a **check** (compare A16's reading to an owner ruling recorded in the run ledger) | The run ledger is a mutable, non-evidence surface in the same tree the anchor polices (the design's own reasoning, `:730–735`). Worth keeping only as a *secondary* cross-check; the primary binding must be the owner-sourced node frozen in `S`. | If the ledger becomes a content-addressed surface. |
| RG-5 | Delete the pre-build anchor commit and rely on a manifest digest recorded in the run ledger | This is the **withdrawn MB-5 mechanism** (`:730–735`, `E-14`). | None. |
| RG-6 | Merge the measurements and the result manifest into one node | Creates a self-digest: the manifest would have to record its own digest list. Hence N19/N21 separation in the proposal. | Never; this violates G-6. |
| RG-7 | Keep A12 `generation.json` with `S`'s SHA in its post-build portion | A pre-build object with a post-build portion is exactly the dual-lifecycle shape that produced MC-2; and `S`'s identity is already observable as `E`'s parent pointer, so no artifact needs to store it. | An authority surface requires a tracked `generation.json` carrying `retry_of`. Then: keep it **pre-build-only** and never record `S`'s SHA in it. |
| RG-8 | Keep A6 and A8 as separate stored pre-build artifacts | Unnecessary nodes: A6 never enters the rendered bytes (`D:351`), A8 is re-derivable from the frozen commit (`D:350`). | A predicate that actually reads either. |
| RG-9 | Split A16 into three nodes (declaration, predicate spec, result) | Over-fragmentation: the predicate spec is a constant already fixed by N1/N2 and by §5.6, and duplicating it as a node re-creates the "two declarations of the same thing" hazard that AO-3 identifies. | If a second, independently owned predicate must be sealed pre-build. |
| RG-10 | Model the pre-build set as a **single** artifact (a tarball of inputs) | Destroys per-artifact verifiability and the `shasum -c` surface the design legitimately wants; also makes the C7c per-artifact comparison impossible. | Never for Tier 0. |

---

## 8. Deliverable 8 — Structural-elimination mapping (MC-1…MC-5)

| Blocker | Structural or detected? | The graph property that does the work |
|---|---|---|
| **MC-1** — A14 ↔ A17 mutual digest cycle makes `S` unsatisfiable | **STRUCTURALLY ELIMINATED** | **G-1 (one manifest) + the absence of any in-edge to the manifest from a node the manifest depends on.** The proposal has exactly one pre-build manifest (N13) and **no node digests it** (#7–#14 are its only in-edges, all from stage-1 leaves). Its integrity is supplied by **commit containment** (#23: N13 ∈ `S`) plus content addressing, not by a digest recorded in a peer artifact. The cycle cannot be expressed in the new edge set because the required closing edge `N13 → (some node that N13 depends on)` does not exist and cannot be added without violating G-1. Concretely: A17 is merged into N13, so the pair whose mutual reference had no fixed point is reduced to a single node that is not a member of its own list. **Not a new check — a shape constraint on the edge set.** |
| **MC-2** — A14 freezes A16(pre-build); A16 rewritten at C7c; A14 re-verified at C10 | **STRUCTURALLY ELIMINATED** | **G-2 (write-once pre-build)** and the split of the dual-lifecycle artifact. A16's two lives become N12 (owner-sourced, pre-build, **written once**, frozen in `S`) and N17 (post-build, **written once**, not in the pre-build set). A12's two lives are removed entirely by deleting A12 as an evidence node (§7.2). Therefore **no manifest entry can designate a byte-state the run itself mutates**: every N5–N13 has exactly one writer stage and no in-edge from stage 3–6, so the `shasum -c` target set is stable across the whole run. The check at the pre-anchor and package gates reads the pre-build manifest **from `S`** (`git cat-file -p`), never from a mutable working-tree copy. The invariant is *"every artifact reachable from the pre-build set is immutable for the life of the generation"* — a property of the edge set, not a predicate. |
| **MC-3** — B1's `od_1_reading` is producer-authored and bound by nothing; A16 is outside the anchored and C7c re-check sets | **STRUCTURALLY ELIMINATED** (two independent moves) | (i) **G-4 (owner-only selectors).** The selector node is N12, whose only in-edges are #2 (from N1, the owner ruling) and #3 (from N2, the authority constant). No producer-authored node has an edge into N12, so a producer cannot elect the `(b)` branch. N12 is a transcription, cross-checked against N1 **before** the anchor — a pre-build gate, not a post-build discretion. (ii) The A17 duplicate declaration (`baseline_predicate_binding`, AO-3) disappears with A17's merge, and `a17_anchor_ref` (AO-4) disappears with it too; there is now **exactly one** declaration of the branch in the graph, with exactly one in-edge. Additionally the anchored-set gap closes by construction: N12 ∈ `S` (#22) and N17 carries the result, so the selector is anchored and the result is not — the reverse of the current design. |
| **MC-4** — reviewer finding N-12 undispositioned while two surfaces claim completeness | **NOT ELIMINATED STRUCTURALLY — DETECTABLE ONLY.** This is a bookkeeping-completeness defect in the remediation record (design `:1482–1483`; remediation `closeout.md` §1), not a property of the artifact graph. The graph change does not touch it and I do not claim otherwise. | **What would detect it structurally:** the design's own completeness check is a literal-ID grep (`ledger.md:182`, `grep -c "NB-<n>"`), which by construction cannot see a comment that was **never numbered** in the source. The applicable property is *set equality between the source document's finding set and the disposition table's finding set*, extracted **from the source**, not from the table being checked. That is a mechanical set-difference over the source file's own identifiers, not a new predicate on the artifact graph. **Detection, not elimination.** Disposition belongs to the parent; this lane takes no OD decision and wrote no remediation. |
| **MC-5** — the "exactly one canonical stage" assertion is false while the ledger records the check as `PASS` | **PARTIALLY STRUCTURAL.** The *claim* is a documentation defect and is not graph-eliminable. The underlying ambiguity is eliminable. | **G-7 (codes are node properties).** In the proposal, failure codes attach to **gate nodes** (14, 22) and to single-purpose measurement nodes (16–20), not to procedure steps, so "bound to exactly one canonical stage" becomes true **by construction**: a code that must fire at two moments is expressed as two distinctly named codes (e.g. `DISCOVERY_NOT_FROZEN_AT_BUILD` vs `DISCOVERY_DRIFTED_AFTER_ANCHOR`) rather than one code with a "re-asserted at" annotation. The false `PASS` is **detected, not eliminated**: the mechanical check must be re-run against the new table, and it must be a *relational* check (parse the binding column and count distinct gate nodes per code), because the `PASS` recorded at `ledger.md:188` was produced by a parser that the parent's independent re-parse falsifies (C-7: three codes have >1 stage). **Rejected alternative:** keep one code with a "primary stage + re-asserted at" annotation — that is precisely the wording that let MC-5 arise. |

### 8.1 Two additional false `PASS` rows found while verifying MC-5 (new, unnamed by the closeout)

The closeout records one false `PASS` (`ledger.md:188`). My check found **a second, and it is the one
that directly contradicts MC-1**:

* `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md:185` records
  **PASS** for *"No self-referential digest/anchor claim remains in the design"*, on the evidence of
  `grep -n "own bytes\|its own digest\|its own hash"` plus a manual read.
* MC-1 (verified independently in §2.1) establishes that **A14 is required to encode a function of its
  own digest** via A17. The `PASS` is therefore **false**, and it is false for a **structural reason that
  the chosen method cannot reach**: a literal-string grep finds *named* self-references and is blind to a
  **transitive mutual reference**. This is the same methodological defect as MC-4's literal-ID grep.

The remediation closeout's §9 table carries the same check as `PASS`. **Class: `MB-1` (a condition
recorded as closed that remains open).** `MEASURED` (C-5, C-6, C-9).

### 8.2 Methodological finding (generalizable)

Three of the five material blockers, and both additional false `PASS` rows, share one root: **the
remediation's verification method is string-literal grep over a document that it also authors, applied
to properties that are relational.** Cycles, unbound selectors, undispositioned unnumbered comments, and
self-digests-through-a-third-artifact are all *relations between* names, and no string-level search can
establish or refute them. The replacement graph's contribution is that its four required invariants
(§7.4) are decidable by **inspecting in-edges**, i.e. by a bounded structural read of the graph, rather
than by a document-level search. `EDITORIAL_INFERENCE`.

---

## 9. Unresolved blockers / `NOT_OBSERVED`

### 9.1 `NOT_OBSERVED` register (with reasons)

1. **Whether the design ever had an acyclicity carve-out in a prior revision.** `NOT_OBSERVED` — I
   verified absence in the frozen subject at `8e3ba69b` only; I did not read the predecessor revisions
   `958fc4f6`, `44c33c4b`, `7be6105d`. Reason: the lane's subject is the frozen base's bytes.
2. **Whether `S` can in fact be created despite MC-1.** `NOT_OBSERVED` as an *executed* measurement —
   no build/sign/commit was performed (prohibited). The conclusion that it cannot be created is derived
   from the bytes, not observed.
3. **The exact field partition of A16's `S`-committed versus `E`-committed portions.** `NOT_OBSERVED` —
   the partition is absent from the design (§6.3 AO-18). I did not infer it.
4. **Whether `E`'s SHA is recorded anywhere.** `NOT_OBSERVED` — the design states no home for it
   (§6.3 AO-20); the closeout handles its own analogue at `closeout.md:23` but that is a different object.
5. **Whether any predicate outside this design (e.g. `C15`) consumes A4, A6, A8, A10, A13 or A16.**
   `NOT_OBSERVED` — `C15` is a v3 ordered-walk predicate in the C² spec, which is outside this lane's
   read scope and which the design does not bind.
6. **Whether the `docs/gate0/runs/` generation directory exists.** `NOT_OBSERVED` — generation B was
   never executed; the design itself records `docs/gate0/runs/` as never tracked (`:122`, `:126`).
7. **The measured digests of A3/A2 in generation B.** `NOT_OBSERVED` — no build ran. The digests cited
   (`c6e5d058…`, `3a2c93d0…`, `6bcc75cc…`, `93dfdaa2…`) are the *current-bundle* measurements recorded
   in the design and the closeout, which I did not re-perform (a live probe is prohibited).
8. **Whether `baseline_predicate_binding` was intended to be consumed by §5.7.3's C7c.** `NOT_OBSERVED`
   — the design does not say. I report only that it is consumed by nothing as written.

### 9.2 Items this lane could not resolve by design (lane-boundary, not `NOT_OBSERVED`)

* **MC-4's disposition** requires editing the remediation record, which is outside
  `REVIEW_ONLY` and outside `allowed_write_paths`. Recorded, not repaired.
* **The `A11`-has-no-digest-record gap (§5.3)** and **CY-2…CY-6 (§2.2)** are new findings I surface for
  the parent. Deciding whether they are blockers is a parent/union decision, and I take no OD-1…OD-9
  position.
* **The `A11` ordering contradiction (F-1/F-2)** is where I explicitly diverge from the closeout's
  `NB-C` "non-blocking" framing. I record the disagreement and my reason (§4), and leave the disposition
  to the parent. `EDITORIAL_INFERENCE`.

### 9.3 Write-discipline compliance

Exactly one file was written and committed:
`docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-A-evidence-dag.md`.
No other file was created, no tracked file was modified, nothing was staged or committed beyond this
memo. No nested delegation. No build/sign script executed. No live probe. No network/provider activity,
model download, or dependency install. The recovery design, `docs/gates/gate0/COORDINATOR_STATE.md`, the
C² spec, the v3 implementation plan, `AGENTS.md`, all runtime code, and canonical `main` are untouched.
No OD decision was made. Nothing was pushed.

---

## 10. Final verdict

**One line:** The design's evidence graph is **not acyclic** — MC-1 is confirmed from the design bytes as
an intra-commit `A14 ↔ A17` digest cycle with no carve-out text anywhere in the document, and four
further cycles the closeout did not name (`A12→S→A12`, `A16→S→A16`, `A14→A12→S→A14`, `A14→A16→S→A14`)
plus one chronological cycle (`A11` at C10 consuming C11 values) are measurable from the same bytes; the
proposed 23-node replacement graph, whose topological ordering is exhibited in §7.4, **structurally
eliminates MC-1, MC-2 and MC-3** by construction (one manifest that nothing digests; a write-once
pre-build set; owner-only branch selectors) while **MC-4 and MC-5 are detectable but not structurally
eliminable** — and this lane additionally records two false `PASS` rows in the remediation ledger
(`:185` as well as the closeout-named `:188`) whose common cause is that string-literal grep cannot
decide a relational property.
