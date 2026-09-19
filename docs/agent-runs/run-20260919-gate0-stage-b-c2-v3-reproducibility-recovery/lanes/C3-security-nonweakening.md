# Lane C3 — security / adversarial non-weakening certification

**Run:** `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery`
**Lane:** `C3-security-nonweakening`
**Write mode:** `REVIEW_ONLY` (single lane memo; no other file modified, no build, no probe)
**Declared model / reasoning:** `deepseek-flash` / `high`
**Certified subject:** the integrated frozen state at `958fc4f6…` — the candidate recovery design,
the reconciled `COORDINATOR_STATE.md`, the run ledger, `parent-verification.md`. Read
independently; no other certifier's memo or work was read.

---

## 1. Preflight tuple (mandatory, performed first)

| Item | Required | Observed | Disposition |
|---|---|---|---|
| `git -C <worktree> rev-parse HEAD` | `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6` | `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6` | MATCH |
| `git -C <worktree> branch --show-current` | `cert/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/C3-security-nonweakening` | identical | MATCH |
| `git -C <worktree> status --porcelain` | clean | empty | MATCH |
| `git -C <worktree> rev-parse --show-toplevel` | (worktree) | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/cert/C3-security-nonweakening` | MATCH |
| repository_root HEAD (cross-check) | — | `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6` on `controller/gate0/portfolio-v1` | consistent |
| base_sha from lane contract | `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6` | equal to HEAD | MATCH |

Preflight is **PASS**; no mismatch; no BLOCKED condition.

### Observed effective model / reasoning

`effective_model_verification = OBSERVED_VIA_SESSION_RECORD`
`effective_model = deepseek-flash`, `effective_reasoning = high` — read from this lane's own
harness session record `~/.dsh/storages/session_projcache/sessions/27be84ac-4fd3-47e7-9317-704d92485a5f.json`
(`record.rows.modelSelection.val.lastUsed = {provider: deepseek-official, model: deepseek-flash,
reasoningEffort: high}`); `record.rows.subagentModelSelectionPolicy = None` (no per-child
override), and `~/.dsh/settings.yaml → agent-default-model` shows the same triple.

**Scope caveat (not a blocker):** the surface is **session-level only** — it is not child-scoped
and does not independently attest *this lane's* reasoning effort. Declared and observed values
agree, so no model-policy breach is recorded. The ledger's own framing
(`ledger.md:59–80`) states the same limitation; I confirm it rather than restate it as verified
per-child state.

---

## 2. Files inspected (read-only)

Design and run record:
`docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` (580 lines) ·
`docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md` (151) ·
`…/parent-verification.md` (229) · `docs/gates/gate0/COORDINATOR_STATE.md` (with the `958fc4f` diff).

Producers / verifier source:
`scripts/stage-b-build-app.sh` (23) · `scripts/stage-b-discover-host.py` (127) ·
`scripts/stage-b-render-entitlements.py` (27) · `scripts/target-safety-validate.py` (287) ·
`scripts/verify-stage-b-sandbox.py` (557) ·
`src/gate0/feasibility/macos_stage_b_target_safety.py` (461) ·
`src/gate0/feasibility/macos_stage_b_v3_predicates.py` (593) ·
`src/gate0/feasibility/macos_stage_b_verdict.py` (1637) ·
`src/gate0/feasibility/macos_stage_b_contract.py` (grepped) ·
`src/gate0/feasibility/macos_stage_b_v3_schema.py` (grepped) · `macos/stage_b/Package.swift` ·
`macos/stage_b/Info.plist` · `macos/stage_b/Sources/StageBSandboxRunner/*.swift` (grepped) ·
`.gitignore`.

Tracked evidence:
`docs/gate0/macos-stage-b-c2-v2-receipt.md` · `git ls-tree/ls-files/log/cat-file` over
`docs/agent-runs/run-20260919-…/` and the six lane-memo commits.

Local artifacts inspected **read-only** (repository root worktree; nothing written):
`.stage-b-build/StageBSandboxRunner.entitlements`, `.stage-b-build/StageBSandboxRunner.app`,
`.stage-b-build/host-discovery.json`, `.stage-b-build/codesign-entitlements.txt`.

---

## 3. Independent re-measurement (no writes, no app execution, no network, no probe)

Commands (all read-only; `codesign -d` is display-only and does **not** execute the runner):

```
shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements
/usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app 2>/dev/null | shasum -a 256   # x2
shasum -a 256 .stage-b-build/host-discovery.json
python3 -c '<import renderer by path; call render(); plistlib.dumps(sort_keys=True); sha256>'   # in-memory only
```

| # | Measurement | Observed | Design claim | Verdict |
|---|---|---|---|---|
| M1 | renderer output file digest | `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1` | `3a2c93d0…` (§2.3 :144) | CONFIRMED |
| M2 | `codesign -d --entitlements :-` on the bundle (2 independent runs) | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` both times | the Step-D baseline `c6e5d058…` (§2.4 :131–133) | CONFIRMED |
| M3 | retained discovery digest | `1f2bb47064243d58b8739c0ae843c3fea798e3629ee4f1818af2b7f12013a39f` | parent-verification §4 measurement 1 | CONFIRMED |
| M4 | in-memory render from the retained discovery, ×2 | `3a2c93d0…`, byte-identical | pure function of retained bytes (§2.3 :96–103) | CONFIRMED |
| M5 | parsed-dict equality, render vs codesign extraction | `True` | §2.4 :146–148 | CONFIRMED |
| M6 | read-only array length in the render | `4` | finding 28 correction `5 → 4` (§3 :229) | CONFIRMED |
| M7 | network keys in the render | none (`app-sandbox` only + 2 path-exception arrays) | §2.3 :143 | CONFIRMED |
| M8 | serialization difference | render 803 B vs extraction 768 B; bytes differ | §2.4 :146–148, §5.4 step 8 | CONFIRMED |
| M9 | bundle/discovery/render mtimes | all `2026-09-15 20:23:54` (one build invocation) | D-1 mechanism | CONFIRMED |
| M10 | `codesign-entitlements.txt` parseability | `NOT_PARSEABLE_AS_PLIST`; first line `Executable=…` | v2 receipt §2.1 "(not parseable … not used)" | CONFIRMED |
| M11 | `models/` and `models/gate0-synthetic` | absent in **both** repository roots | §11 narrowed note; R6 | CONFIRMED (present-state) |

**No repository file, artifact, run directory, entitlement file, bundle or build output was
created, modified or deleted.** The only write in this lane is this memo.

---

## 4. Check-by-check certification table

| # | Check | Verdict | Exact citations / basis |
|---|---|---|---|
| 1 | Non-weakening claim (§6), incl. OD-1(a) referent redefinition | **PARTIALLY_CONFORMANT** | §6 :366–390 asserts no predicate relaxed and V1/V2 are strengthenings. No *existing* predicate is relaxed in code (verified: `macos_stage_b_target_safety.py:357–461`, `macos_stage_b_verdict.py:162–280` unchanged by the design, which is design-only). But §6's absolute claim is stronger than its own mechanism: OD-3/M1 :491–493 explicitly **supersedes Step D clause 1 for generation B** (a frozen-plan predicate replacement, owner-gated and disclosed at :158–163, :386–390, but still a supersession, not a preservation). OD-1(a) :455–458 does let the owner re-decide *which artifact the frozen Step-D literal names*, and the design supplies no general rule preventing the same move being re-used later toward a weaker referent; the constraint is only the ad-hoc carve-out "does not authorize a caller-supplied inventory path" (:464) plus the §28 invariants (OD-3 :485–488). See BLOCKER B1/B2 and comment N4. |
| 2 | Baseline laundering / V2 guard honesty | **PARTIALLY_CONFORMANT** | Laundering *is* structurally closed against the silent form: history preserved (§2.2 :81, OD-2 :466–476 "does not authorize replacing … `c6e5d058…` as generation A's recorded value"); the historical value is retained in A12 in a non-satisfaction-named field (§5.3 :316, §5.5 :347–348). But V2 is **quoted and presence-checked, not checked**: §6 :379–381 fails only if the digest is "absent from the package" or "a new digest is presented as satisfying it", and neither the field name, the schema, nor a verifying predicate is specified; nothing in A1–A14 or in `derive_target_safety_state` consumes it, and there is no verifier-derived source to compare `c6e5d058…` against (the bundle that yields it has no durable home — B2). So the guard's "OWNER_DELTA" half is asserted, not verifiable. See N3. |
| 3 | Producer-authored security truth (lane-F claims) | **PARTIALLY_CONFORMANT** (source claims: CONFORMANT) | All three lane-F claims verified in source: (a) `target-safety-validate.py:261` `--entitlement-inventory` is caller-supplied and read at `:122–152` with no bundle binding; (b) the CLI `:254–266` has **no** app/bundle argument; (c) `derive_target_safety_state` checks the inventory digest **shape only** (`macos_stage_b_target_safety.py:445–447`, `_is_digest` `:112–113`), and `validate_target_safety_artifact → _validate_configuration_binding` only shape-checks it (`:256–257`), while `_validate_checks` accepts any status in the closed set (`:219–220`). A producer-authored artifact with all eight checks `PASS` and any 64-hex `entitlement_inventory_digest` therefore derives `VALIDATED` (`:425–461`) with no re-derivation. The design's V1 (§6 :373–378) would close it — but only for **C07**, only if implemented, and it has **no host surface** (B2). A second producer-authored path remains open and unnamed: C13's `receipt["entitlements"]` block (`macos_stage_b_verdict.py:185–213`). See N1. |
| 4 | Artifact overwrite before preservation | **CONFORMANT** (source claims CONFIRMED; recurrence only partially closed) | `stage-b-build-app.sh:7` fixes `DISCOVERY=$BUILD_ROOT/host-discovery.json` and `:11` re-runs discovery into it unconditionally (no `--if-absent`, no backup, no pre-write digest); `:12` writes the render to `$BUILD_ROOT/StageBSandboxRunner.entitlements`; `:8` fixes that same path as the signing input. The v2 receipt §2.1 documents the **codesign-extraction evidence command writing to that exact path**, so the next build replaced byte-exact extraction evidence with byte-different renderer output at the same path — D-1 CONFIRMED (and my M1/M2/M9 reproduce the mechanism independently). The design's C2 `BASELINE_INPUT_EXISTS` + generation-scoped A1/A2/A3 paths (§5.2 :287, §5.3 :305–307) do prevent recurrence in the *evidence package*. Two gaps remain: (i) the guard's stated mechanism (`O_EXCL`/`set -C`, §5.2 :287) is not enforceable by the unchanged tools Tier 0 mandates — `stage-b-discover-host.py:126` `out.write_text(...)` and `stage-b-render-entitlements.py:26` `write_bytes(...)` overwrite unconditionally, and bash `set -C` governs only shell redirection (BLOCKER B5); (ii) an out-of-band rebuild after capture re-signs the bundle from scratch paths while A2/A3 keep the frozen bytes, so the probed bundle can diverge from the certified evidence unless §5.4 step 8 is re-run — not closed under operator error (N9). |
| 5 | Mutable host state | **CONFORMANT** | `stage-b-discover-host.py:42–46` preserves the exact version-pinned `Cellar/<formula>/<version>` root — CONFIRMED. `:48–62` grants the **unversioned** `/opt/homebrew/opt/<formula>` symlink root **and** its `.resolve()` (`:57–61`) — CONFIRMED (finding 17 :218). `:120–123` `sorted(glob(formula + "/*/lib"))[-1]` is lexicographic, not numeric — CONFIRMED (finding 18 :219). The design's "pin-as-recorded, do not normalize" rule (§5.6 :354–357) does leave a silent-drift hole at *enforcement* time (the granted unversioned root can later resolve elsewhere with no digest change), but this is the exact content of **R4** (§9 :441), which is declared, correctly scoped, and bounded by the fact that generation B renders from frozen discovery bytes and the governed build form emits no unversioned `opt` roots at all (parent-verification §4 :130–143). Nothing is hidden. |
| 6 | Stale / absent paths | **PARTIALLY_CONFORMANT** | `stage-b-render-entitlements.py:8` uses `pathlib.Path(...).resolve()` with the default `strict=False`, and `:18` filters only on truthiness (`if x`) with no existence check, so an absent root renders as if present — CONFIRMED (finding 19 :220). `models/gate0-synthetic` is absent in both repository roots (M11) and the v2 run-config names it as `model_root` (v2 receipt §2.2), so it was a genuine candidate render input — CONFIRMED. `PINNED_ENTITLEMENT_ROOT_ABSENT` is named (§8 :425) and A5 records existence+resolution status (§5.3 :309), which *detects* the condition, but the code is not bound to any step in the §5.2 capture order and no step makes a missing root fatal before the render — so the closure is a record-plus-later-check, not a fail-closed gate (BLOCKER B1; N7). |
| 7 | Entitlement widening and signing drift | **NON_CONFORMANT** (source claims CONFIRMED) | `stage-b-build-app.sh:5–6` takes any non-empty `STAGE_B_SIGN_IDENTITY` (ad-hoc `-` included) and no identity shape/class check; `:8` lets `STAGE_B_ENTITLEMENTS`/`STAGE_B_DISCOVERY` point anywhere; `:19` signs with that file and `:20` verifies only the signature — **no entitlement-content validation before signing**; repeatability identity fields are presence-only (`macos_stage_b_v3_predicates.py:590–592`; `macos_stage_b_verdict.py:1262–1270`) — all CONFIRMED (findings 20 :221, and §2.2/D-2 :172–177). The design's C9 intends "any entitlement outside the declared allowlist; any network key; identity drift" (§5.2 :294) but the **allowlist is never defined**, and the design never freezes the discovery argument vector for generation B — which materially determines the read scope (variant-1 = 4 read-only entries, `3a2c93d0…`; variant-2 = 9, `6de6d8dc…`; parent-verification §4 :141–143, :179–186, reproduced structurally by my M6). OD-3 :497 forbids "any entitlement or signing widening" in prose, but no specified check detects it; a self-referential allowlist renders C9's scope clause vacuous. V1 alone is insufficient (it binds C07 to the bundle, not the read-scope envelope); C9 is load-bearing. See BLOCKER B3. |
| 8 | Hidden network / dependency acquisition | **CONFORMANT** | `macos/stage_b/Package.swift:4–12` declares **zero** remote dependencies — only a local executable target and a local test target; no `.package(url:…)`, no `Package.resolved` anywhere under `macos/`. No networking symbols in the Swift sources (only `URL(fileURLWithPath:)`), and no `socket`/`http`/`urllib`/`requests` imports in `stage-b-discover-host.py`, `stage-b-render-entitlements.py` or `target-safety-validate.py`; `discover-host` shells out only to `/usr/bin/security` (`:26`) and `/usr/bin/otool` (`:52`, `:76`). `stage-b-build-app.sh:19` passes no `--timestamp`/`--deep`. F9/F10 ("structurally prevented") are sound **for dependency acquisition and for the re-render path**; tool-internal egress remains `NOT_OBSERVED`, which the design correctly declares as R7 (§9 :444). §3's :231–236 wording is slightly broader than R7 (N5). |
| 9 | Hash hunting | **CONFORMANT** | The ordering C2→C4 (capture → re-read+verify digest → freeze `MANIFEST.sha256`, §5.2 :287–289 with `O_EXCL`/`set -C`) prevents post-capture input-set redefinition within a generation, and C11/C12 plus §5.5 `GENERATION_NAMESPACE_REUSE` (:343–344) force a fresh identity for any new attempt. For the historical baseline specifically, hunting is **structurally impossible**: the target `c6e5d058…` is the `codesign` extraction serialization, and the renderer produces a *different* serialization of equal parsed content (M5/M8; independently reproduced) — the renderer cannot emit that byte string at all. Under OD-3 the historical digest is additionally not a pass condition for B (:487–488), so there is no target to hunt. §5.4 step 6's negative control (:331–332) is sufficient to prove the proof is non-vacuous but is not a baseline test; the perturbation field is unspecified (N6). |
| 10 | Circular / self-certified evidence | **PARTIALLY_CONFORMANT** | The design does not add a circular artifact (the producer's evidence is the frozen observation; A10 is regenerated offline and then independently re-derived by `derive_target_safety_state`), and it explicitly forbids the converse category error (§5.6 :362 "No renderer output used as the C07 evidence for the signed bundle"). But the verifier **does** consume producer-authored security truth: C13's `receipt["entitlements"]` (`inventory_complete`, `temporary_exceptions`, `app_sandbox`; `macos_stage_b_verdict.py:185–225`) and `receipt["signing"]` (`:255–263`) are producer-authored and only key-membership-checked (`:212`), and A3's extraction bytes would be producer-written unless V1 actually runs — and V1's verifier surface does not exist in production (`verify-stage-b-sandbox.py:438–454` returns `NEEDS_WORK`/`V3_CERTIFICATION_WALK_NOT_YET_WIRED` unconditionally, and `derive_stage_b_v3_verdict` has **no production caller**). See BLOCKER B2, comment N1. |
| 11 | Reconciled-state security impact | **CONFORMANT** | `git diff --numstat 425d4b1 958fc4f -- docs/gates/gate0/COORDINATOR_STATE.md` = **`16 0`** — additions only, zero deletions; no `^-[^-]` line exists in the diff. The added text introduces **no** `PASS`, no promotion, no `CERTIFIED_CANDIDATE_SHA`: it reaffirms `LIVE_V3_PROBE = NOT_EXECUTED`, `C12 = NOT_OBSERVED`, Stage B `NEEDS_WORK`, `M3_SYNTHETIC_READY`, "no Gate promotion", and explicitly states "No implementation, plan revision, live probe, or promotion is authorized by that design." The one security-relevant factual claim it does introduce (that `c6e5d058…` is the codesign extraction) is independently reproduced by me (M2) and is not framed as a PASS. Its reconciliation notice does point at a `lanes/` directory that does not exist (BLOCKER B4), and it records a claim that is not machine-checked — a documentation-level, not a promotion-level, defect. |
| 12 | Residual-risk honesty (§9) | **PARTIALLY_CONFORMANT** | All eight declared risks are genuine and correctly scoped: R1 self-attested producer data (`§9 :438`; verified — C13/C15 inputs are producer-authored), R2 producer-authored `checks[].status`/`host_state_binding`/validity window (:439; verified), R3 single-host proof (:440), R4 unversioned opt roots (:441; verified at `stage-b-discover-host.py:57–61`), R5 two entitlement shapes in prose (:442), R6 `models/`+`output/` gitignored (:443; verified in `.gitignore`), R7 codesign/swift-build egress unobserved (:444), R8 baseline rot (:445). Nothing declared is *concealed* or mis-scoped. But the table **omits at least four material residuals** that I name in §7 below (unwired v3 verifier walk; lane memos absent from the frozen tree; the signed bundle has no durable home, contradicting the design's own §5.1/§5.3; C13's producer-authored entitlements block outside V1's scope). See BLOCKER B2/B4 and comment N1. |

---

## 5. Attack classes attempted, with outcomes

| # | Attack | Outcome | Exact preventing mechanism (or the gap) |
|---|---|---|---|
| A1 | **Redefine the checked artifact so a failing check passes** (OD-1) | **reachable-only-with-weakening** | OD-1(a) :455–458 is the *correct* referent (independently reproduced, M2), and the design guards the immediate abuse ("does not authorize using a caller-supplied inventory path as C07 evidence in either branch", :464). But the mechanism is an owner adjudication, not a decidable rule; no general anti-reuse rule exists. Gap = B1/B2, N4. |
| A2 | **Silently replace `c6e5d058…` and present the result as unchanged** | **structurally-prevented** (silent form) | History preservation (§2.2 :81; OD-2 :466–476); A12 keeps the historical digest in a non-satisfaction-named field (§5.3 :316, §5.5 :347–348); `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` (§8 :427). The *disclosed* re-anchoring requires OD-1+OD-3 owner rulings. Residual: the guard is presence/annotation-only (N3). |
| A3 | **Present a stale narrow plist as the C07 evidence of a widened signed bundle** (D-2) | **mostly prevented at design level, NOT discharged** | `target-safety-validate.py:261` + `:254–266` (caller-supplied, no bundle arg) verified; V1 as written would close it; but V1 is unbound to §5.2 and has no production verifier surface (verify-stage-b-sandbox.py:438–454; CLI :531–539). Gap = B1/B2. |
| A4 | **Hand-author a validation-attempt artifact that derives `VALIDATED`** | **structurally-prevented** for the *structure*, **reachable** for the *content* | `validate_target_safety_artifact` :357–395 recomputes `artifact_digest` (:391–394) and pins the literal/class/ruleset; `derive_target_safety_state` :425–429 requires all eight `PASS`. But C07's truthful content is not re-derived — a well-shaped `entitlement_inventory_digest` suffices (:445–447). Content-level prevention = V1 (B2). |
| A5 | **Widen the signed entitlement set via `STAGE_B_SIGN_IDENTITY` / `STAGE_B_ENTITLEMENTS` / the discovery argument vector** | **reachable-only-with-weakening** | `stage-b-build-app.sh:5–8`, `:19–20` have no content validation and env-overridable paths; the read scope is a function of the discovery argv (4 vs 9 read-only entries, measured). C9's undefined "declared allowlist" cannot detect it. Gap = B3. |
| A6 | **Sign with an ad-hoc / arbitrary identity** | **reachable-only-with-weakening** | `stage-b-build-app.sh:6` rejects only the empty string; `-` (ad-hoc) and any other string pass; the rendered policy carries no identity field (`stage-b-render-entitlements.py:13–20`) and V1/C9 "identity drift" has no defined expected value. Gap = B3, N10. |
| A7 | **Hash-hunt the render input to match the historical baseline** | **structurally-prevented** | The baseline is a `codesign` serialization the renderer cannot emit (M5/M8); OD-3 removes it as a B pass condition (:487–488); C2–C4 freeze the generation's own input set and C11/C12 force a new identity. |
| A8 | **Overwrite retained evidence with a fresh build** | **structurally-prevented for the evidence package; operator-error window open** | C2 `BASELINE_INPUT_EXISTS` + generation-scoped A1/A2/A3 paths (§5.2 :287, §5.3 :305–307) keep the tracked bytes out of `.stage-b-build/`. Gap under operator error: post-capture rebuild diverges the bundle from A3 unless §5.4 step 8 is re-run (N9). And the stated no-overwrite idiom is not enforceable by the unchanged tools (B5). |
| A9 | **Render an absent pinned root as present** | **reachable** (detected, not fatal) | `stage-b-render-entitlements.py:8` non-strict `resolve()` + `:18` truthiness filter. A5 records existence/resolution (`§5.3 :309`) and `PINNED_ENTITLEMENT_ROOT_ABSENT` exists (`§8 :425`), but no §5.2 step fails on it before the render. Gap = B1; N7. |
| A10 | **Hidden network / dependency fetch in build or re-render** | **structurally-prevented** (acquisition); tool-internal egress `NOT_OBSERVED` | `Package.swift:4–12` zero remote deps; no `Package.resolved`; no networking symbols in Swift or in the three build-path scripts; no `--timestamp`. R7 declared. |
| A11 | **Circular attestation (producer also attests)** | **reachable at the C13 layer; prevented at the C15/C07 layer only via the unimplemented V1** | C13 consumes producer-authored `receipt["entitlements"]`/`signing` (:185–263); A3 is producer-written unless V1 runs; the v3 walk is unwired (B2, N1). |
| A12 | **Promote or assert a `PASS` through the reconciled state file** | **structurally-prevented** | `git diff --numstat` = `16 0`; no PASS/promotion text added; the added bullet explicitly denies authorization and promotion. |
| A13 | **Environment-version drift silently changes the render** | **structurally-prevented within a generation** | The render is a pure function of frozen discovery bytes (M4; §2.3 :96–103); the version-pinned Cellar root is preserved (`:42–46`). Enforcement-time drift on unversioned `opt` roots remains as declared R4. |

---

## 6. BLOCKERS

**B1 — The design's declared strengthenings and security-critical guards are asserted in §6/§8 but
are not bound to any step in the §5.2 capture order or to any artifact in the §5.3 set.**
§5.2 defines C1–C12 (`:284–297`); §8 (`:415–430`) introduces eight failure codes with no
corresponding step: `ENTITLEMENT_POLICY_INVARIANT_VIOLATION`, `PINNED_ENTITLEMENT_ROOT_ABSENT`,
`C07_NOT_VERIFIER_DERIVED`, `ENTITLEMENT_DIGEST_BINDING_MISMATCH`,
`BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`, `GENERATION_NAMESPACE_REUSE`,
`EVIDENCE_NOT_RETAINED`, `TARGET_SAFETY_STATE != VALIDATED`. Four of these are exactly the guards
the §6 non-weakening claim rests on (V1, V2, the pinned-root preflight, the C9 policy invariant).
A fail-closed condition with no step and no artifact is an assertion, not a mechanism.
*Closable by*: adding the four guards as explicitly ordered steps (with named artifacts) in §5.2/§5.3.

**B2 — V1, the design's answer to its own security-blocking finding (D-2), has no host surface,
and the artifact it must measure has no durable home — an undisclosed residual.**
(a) The production verifier's v3 surface cannot promote anything:
`verify-stage-b-sandbox.py:438–454` returns `{"status": "NEEDS_WORK", …,
"failure_code": "V3_CERTIFICATION_WALK_NOT_YET_WIRED"}` unconditionally, and
`derive_stage_b_v3_verdict` (`macos_stage_b_verdict.py:1558`) has **no production caller** (only
tests). (b) The verifier CLI has no app/bundle argument (`verify-stage-b-sandbox.py:531–539`), so
"the verifier must execute `codesign` on the exact bundle" (§6 :373–378) cannot be expressed by the
current surface. (c) The artifact set A1–A14 carries only an app **digest** (A13 :317); the signed
bundle itself lives only in `.stage-b-build/` (`stage-b-build-app.sh:4`, `:9`), which the design
itself declares scratch ("`.stage-b-build/` remains **scratch** and must **not** become an evidence
home", §5.3 :320). That **violates the design's own normative rule** — "no evidence digest may
cite an artifact whose only home is untracked scratch state" (§5.1 :277–278) — and it means V1's
measurement is not re-performable by any later verifier and the live probe's subject is not
preserved. Neither (a), (b) nor (c) appears in §9 or the §11 `NOT_OBSERVED` register.
*Closable by*: a durable, digest-bound home for the signed bundle (or an explicit statement that
the bundle is rebuilt and re-bound before every verification), a verifier argument for it, and an
explicit entry in §9/§11 for the unwired v3 walk.

**B3 — C9's entitlement-scope check is unfalsifiable as written, so OD-3's "no widening"
prohibition has no detection mechanism.**
C9 fails on "any entitlement outside the declared allowlist" (§5.2 :294) but the allowlist is never
defined anywhere in the design; the natural reading — the renderer's own output — makes the check
self-referential and therefore vacuous for read scope. Simultaneously the design never fixes the
discovery argument vector for generation B's C2 capture, and that vector materially determines the
entitlement envelope: the governed build form yields 4 read-only entries / `3a2c93d0…`, the full
form yields 9 / `6de6d8dc…` (§2.3 :105–112; parent-verification §4 :130–143, :179–186; my M6
confirms 4 in the retained variant). OD-3 :497 forbids "any entitlement or signing widening" only
in prose. V1 does not cover this (it binds C07's inventory digest to the bundle, not the read-scope
envelope), so C9 is load-bearing and undefined.
*Closable by*: declaring the allowlist concretely (the frozen render's exact key/entry set), freezing
and recording the discovery argv as part of A5/C2, and adding an explicit
`ENTITLEMENT_SCOPE_WIDENED` comparison against generation A's recorded projection.

**B4 — The design's evidence discipline is not satisfied by the frozen tree, and the ledger's
path-existence check is false.**
§0 states "Every claim below cites its source: a lane memo (`lanes/<lane-id>.md`)" (`:23–24`);
`COORDINATOR_STATE.md`'s reconciliation notice points at
`docs/agent-runs/run-20260919-…/lanes/`; and the ledger asserts "Every path referenced by the
design exists | PASS (15/15)" (`ledger.md:133`). Observed: `git ls-tree HEAD docs/agent-runs/run-20260919-…/`
returns **only** `ledger.md` and `parent-verification.md`; the six memo commits
(`82947c9`, `5a2b371`, `c1d1b5e`, `5670f2a`, `8233be0`, `1dbdd04`) are recorded in
`ledger.md:92–99` but `git merge-base --is-ancestor <commit> 958fc4f6…` is **NO** for all six, and
each is on its own non-merged `agent/run-20260919-…/…` branch. The design's cited evidence basis is
therefore not part of the frozen state being certified, and one deterministic static check in the
ledger is contradicted by the frozen tree.
*Closable by*: integrating the six memos into the frozen SHA (or restating the citations as
SHA-pinned non-ancestor references and correcting the 15/15 claim).

**B5 — Tier 0's `BASELINE_INPUT_EXISTS` (no overwrite) is not enforceable by the unchanged tools
Tier 0 mandates.**
Tier 0 declares "New code: **none**" and relies on the unchanged renderer/discovery
(§7 :398–406); but `stage-b-discover-host.py:126` writes with `out.write_text(...)` and
`stage-b-render-entitlements.py:26` with `write_bytes(...)` — both truncate unconditionally, with no
`O_EXCL`, no `--if-absent` check and no pre-write digest. Bash `set -C` applies only to shell `>`
redirection, not to the tool's own `open()`. So the guard that is supposed to prevent recurrence of
the actual blocker is either unimplemented (contradicting "new code: none") or reduced to an
operator pre-check — weaker than the stated fail-closed idiom.
*Closable by*: promoting a minimal Tier 1 capture wrapper (pre-existence check + `O_EXCL` open)
before the substantive freeze, or stating explicitly that C2's guard is procedural.

---

## 7. Residual risks the design FAILED to disclose

Required by check 12; each is verified above and absent from §9 (`:434–445`) and §11 (`:542–560`).

1. **The v3 certification walk is unwired in production** (`verify-stage-b-sandbox.py:438–454`;
   `derive_stage_b_v3_verdict` has no production caller). Generation B's
   `TARGET_SAFETY_STATE != VALIDATED → stop` gate and V1 cannot be reached by the production
   verifier at this SHA, so the design's verifier-side strengthening has no execution surface.
   *(fail-closed, so not exploitable today — but it is a state fact the security story depends on
   and it is undisclosed.)*
2. **The signed bundle has no durable home** (A13 is a digest only; `.stage-b-build/` is declared
   scratch at §5.3 :320), contradicting §5.1 :277–278 and making V1's measurement non-repeatable
   and the live probe's subject unpreserved. *(R3 covers single-host replay generally; it does not
   name bundle non-durability.)*
3. **C13's producer-authored `entitlements`/`signing` blocks are outside V1's scope** and are only
   key-membership-checked (`macos_stage_b_verdict.py:185–263`); §6 :378's "Removes the
   producer-authored-boolean path" is therefore scoped to C07 only. *(R1 gestures at
   "self-attested producer data" generally but does not identify this path.)*
4. **The lane memos the design's evidence discipline cites are absent from the frozen tree**, and
   the ledger's 15/15 path-existence check is false (B4).

---

## 8. NON-BLOCKING COMMENTS

- **N1.** Narrow §6 :378's claim: V1 removes the producer-authored path for **C07 only**. C13's
  `receipt["entitlements"]` remains producer-authored and, per design finding 22 (:223),
  `derive_network_authorization_closure` fails only on exception-key *membership*
  (`macos_stage_b_verdict.py:212`), not on allowlist closure. Recommend an explicit residual entry.
- **N2.** Finding 20 (`_predicate_repeatability` presence-only, `macos_stage_b_verdict.py:1262–1270`)
  is verified but no closure step is specified for it anywhere in §5–§7.
- **N3.** V2 should be specified as a schema-checked field plus a verifier predicate (e.g. a required
  `historical_baseline_non_satisfied: "c6e5d058…"`), otherwise "a new digest is presented as
  satisfying it" is a human judgement, and half the guard stays unverifiable.
- **N4.** Add a general rule that a frozen predicate literal's referent may be re-anchored **only**
  by owner ruling **and** only to an artifact that is demonstrably equal-or-stronger under a stated
  comparison (bundle-embedded vs side-file), recorded as a supersession rather than a clarification —
  otherwise OD-1(a) establishes a reusable precedent.
- **N5.** §3 :231–236's "structurally prevented" for build-path network is narrower than it reads:
  dependency acquisition is prevented, tool-internal egress is `NOT_OBSERVED` (R7). Note that
  `codesign` implies timestamping for Developer-ID-class signatures, which is exactly why R7 is the
  right classification.
- **N6.** §5.4 step 6's negative control proves non-vacuity but its perturbation target is
  unspecified; require the perturbation to lie in a renderer-consumed field
  (`roots.*` / `tool_dependency_roots` / `python_dependency_roots`) so the control cannot pass by
  perturbing an ignored key.
- **N7.** `PINNED_ENTITLEMENT_ROOT_ABSENT` should be fatal at C6 (before the render), not merely
  recorded in A5; today a missing `model`/`synthetic` root renders as a present read path
  (`stage-b-render-entitlements.py:8, :18`).
- **N8.** R6 is correctly declared: `.gitignore` ignores `models/` and `output/`, so A5's
  existence/resolution record for `roots.model` can never itself be durable evidence.
- **N9.** Specify that §5.4 step 8 must be re-run after any (re)build that precedes the live probe,
  and that the app digest is re-verified immediately before the probe; otherwise an out-of-band
  rebuild decouples the probed bundle from the certified A3.
- **N10.** C9's "identity drift" has no defined expected value; record the expected leaf CN / team id /
  bundle id from generation A's tracked receipt and compare, rather than checking only that an
  identity is non-empty (`stage-b-build-app.sh:6`).
- **N11.** `ledger.md:133`'s "Every path referenced by the design exists | PASS (15/15)" should be
  corrected or annotated: `lanes/<lane-id>.md` is referenced at design `:24` and does not exist at
  the frozen SHA (B4).

---

## 9. `NOT_OBSERVED`

- The historical (baseline-producing) `host-discovery.json` bytes, its invocation and its run-state
  roots — not retained anywhere observable. I searched both repository roots for
  `.stage-b-build/host-discovery.json` and found only the **current** variant-1 file (M3).
- The original command that produced `c6e5d058…`. I reproduced the **digest** 2/2 today (M2) and the
  v2 receipt documents the command (v2 receipt §2.1), but the historical invocation was not observed.
- The baseline plist **bytes** (only the digest is recorded, plus its provenance).
- Independent host/operator replay of the design's reproducibility proof (design R3) — **not
  performed**; out of this lane's read-only scope, and no build/probe was executed.
- `codesign` / `swift build` internal network behaviour (design R7) — no network monitoring performed.
- A machine identifier / hostname (deliberately unread; hostname prohibition respected).
- The six lane memos' **contents**: they are not in the frozen tree (B4). I deliberately did **not**
  treat the non-ancestor lane branches as frozen-state evidence; the design's claims were checked
  against source and against my own measurements instead.
- The **historical** existence of `models/gate0-synthetic` (absence is confirmed for the present
  state of both repository roots, not for baseline time).
- Effective reasoning effort is attested only at **session level**; no child-scoped runtime surface
  exists (`subagentModelSelectionPolicy = None`).

---

## 10. Final verdict

**NOT_CERTIFIED**

The design's *core* non-weakening thesis is substantively sound and I found **no predicate that the
design relaxes in code**: C07/C13/C15, the `VALIDATED` derivation, the §28 content invariants and the
byte-identity requirement are untouched; the historical failure and the historical baseline are
preserved verbatim (zero deletions); the baseline-identity correction is independently reproduced by
me (M2/M5/M8); and no promotion or `PASS` is asserted anywhere in the reconciled state. The design's
honesty about the one owner-gated supersession (OD-1/OD-3) is exemplary.

Certification is nevertheless withheld because the design does not **discharge** its own claim:

1. its two declared strengthenings (V1, V2) and two of its security-critical guards exist only as
   failure codes outside the §5.2 step order (B1);
2. V1 — the design's answer to its single security-blocking finding — has no production verifier
   surface, and the bundle it must measure has no durable home, in direct tension with the design's
   own §5.1 rule; this is undisclosed in §9/§11 (B2);
3. the entitlement-scope check it relies on is unfalsifiable as written (undefined allowlist,
   unfrozen discovery argv), so OD-3's "no widening" has no mechanism (B3);
4. the evidence the design cites is absent from the frozen tree and one ledger static check is false
   (B4); and
5. the no-overwrite guard that must prevent recurrence is not enforceable by the unchanged tools
   Tier 0 mandates (B5).

All five are **specification-level** and closable in a design revision without architectural change
or any owner security concession; none requires relaxing a predicate. If B1–B5 are closed as
described, the shape as written would support `CERTIFIED_WITH_COMMENTS`.

**Attack summary:** 3 attacks `structurally-prevented`, 0 plain `reachable` security bypasses that
grant a `PASS`, 4 `reachable-only-with-weakening`/`reachable-but-detected` conditions (A1, A5, A6,
A9), plus A3/A11 which are prevented only by the unimplemented V1.
