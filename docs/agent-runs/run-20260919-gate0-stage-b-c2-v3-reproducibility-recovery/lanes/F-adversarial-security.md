# Lane F — Adversarial / Security Review

**Run:** `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery`
**Lane:** `F-adversarial-security`
**Write mode:** `REVIEW_ONLY` — this memo is the only file written.
**Role:** red team. Adversarial evaluation of the proposed pre-live reproducibility recovery
(`HISTORICAL GENERATION stays FAILED/NON-REPRODUCIBLE` → `NEW GENERATION` captures inputs first,
renders, preserves bytes, binds hashes, proves deterministic re-render, then may become a future
pre-live candidate).

---

## 1. Preflight tuple

| Item | Observed value | Result |
|---|---|---|
| worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/lanes/F-adversarial-security` | — |
| `git rev-parse HEAD` | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` | **MATCH** = `base_sha` |
| `git branch --show-current` | `agent/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/F-adversarial-security` | **MATCH** |
| `git status --porcelain` | (empty) | **CLEAN** |

Preflight **PASSED**. No `BLOCKED` condition.

## 2. Observed effective model / reasoning

| Item | Value |
|---|---|
| `declared_model` | `deepseek-flash` |
| `declared_reasoning` | `high` |
| **`effective_model`** | **`deepseek-flash`** |
| **`effective_reasoning`** | **`high`** |
| `effective_model_verification` | **`OBSERVED_VIA_RUNTIME_SESSION_DESCRIPTOR`** |

Evidence (read-only, runtime surface):

- `~/.dsh/settings.yaml` → `agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}`
- session descriptor record in
  `~/.dsh/sessions/--Users-yusuf-Repos-video-intelligence-pipeline-gate0--/8742e03b-…/session.v3.jsonl.zstd`:
  `{"type":"subagent/descriptor", … "agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}`
  (`origin: subagent`, `delegationDepth: 1`, `parentSession: session-e0cc80c4-…`)

Effective model/reasoning **matches** the declared contract. No `ESCALATION_REQUIRED`.

## 3. Files inspected

Governance / contracts
- `AGENTS.md` (rules 6, 14, 17, 21, 24, 29, 39, 40)
- `docs/INDEX.md`
- `docs/architecture/CANONICAL_CONTRACTS.md` (all 168 lines: identity graph, evidence classes
  `:58-64`, `NOT_OBSERVED` `:66-69`, run/artifact/rebuildability `:149-168`)
- `docs/gates/gate0/COORDINATOR_STATE.md` (all 43 lines)

Run / plan / specification
- `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md`
  (lines 1–379 read in full; targeted search over all 948)
- `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`
  (`:34-55` measured baseline; `:56-82` repository reality + Global Constraints;
  `:83-111` file map; `:1878-1986` Task 20 Steps A–P + identity model; `:1987+` coverage matrix)
- `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`
  (`:171-221` §6 Rules D1–D6; `:223-258` §7 predicate kinds; `:260-294` §7.1 C13 derivation;
  `:537-628` §11 target safety incl. §11.5; `:1093-1141` §26/§27; `:1143-1159` §28;
  `:1161-1222` §29/§30; `:1339-1401` §35/§36; `:1403-1421` §37; `:1464-1481` §39;
  `:1520-1564` §41/§42; `:1641-1705` §46/§47)

Implementation (read-only)
- `scripts/stage-b-render-entitlements.py` (27 lines, all)
- `scripts/stage-b-discover-host.py` (127 lines, all)
- `scripts/stage-b-build-app.sh` (23 lines, all)
- `scripts/target-safety-validate.py` (all 287 lines)
- `scripts/verify-stage-b-sandbox.py` (`:304-375`, `:378-455`, `:457-534`)
- `scripts/stage-b-signed-controller.py` (`:130-199`, `:240`, `:480-490`, `:600-680`)
- `src/gate0/feasibility/macos_stage_b_target_safety.py` (all 461 lines)
- `src/gate0/feasibility/macos_stage_b_source_identity.py` (all 217 lines)
- `src/gate0/feasibility/macos_stage_b_verdict.py` (`:76-130`, `:160-250`, `:1240-1300`,
  `:1475-1560`, `:1558-1637`)
- `src/gate0/feasibility/macos_stage_b_v3_predicates.py` (`:576-594`)
- `macos/stage_b/Package.swift`; `macos/stage_b/Sources/**` (481 LOC, grepped for
  `network|entitlement|Authority|signature|app_digest` → **zero** matches)
- `.gitignore`

Artifacts (read-only; both repository roots)
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/host-discovery.json` (current)
- `…/.stage-b-build/StageBSandboxRunner.entitlements` (current)
- `…/.stage-b-build/stage-b-v2-run-config.json`
- `…/.stage-b-build/designated-requirement.txt`
- `…/.stage-b-build/StageBSandboxRunner.app` (embedded-entitlement extraction, §5)
- `…/docs/gate0/macos-stage-b-c2-v2-receipt.md` (`:44-133`)
- `…/docs/gate0/target-safety/*.json`
- `…/docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/*` (uncommitted staging)
- `docs/gate0/runs/` (absent in this lane worktree)
- `models/` (absent in both roots; git-ignored at `.gitignore:24`)

No file outside this memo was created or modified. No live probe, no hostname attempt, no network
egress, no provider inference, no model download, no dependency install, no entitlement/signing
change, no MPS/CUDA, no protected media, no destructive git operation.

## 4. Decisive measurement first (it reframes the whole recovery question)

### 4.1 The recorded baseline is **not** a renderer output

| Artifact | SHA-256 |
|---|---|
| `/usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app` (stdout bytes) | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` |
| `.stage-b-build/StageBSandboxRunner.entitlements` (renderer output, current) | `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1` |
| Plan Task-20 Step-D baseline (plan `:40`) | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` |

`c6e5d058…` — the value the plan calls the **"Baseline rendered entitlement policy sha256"** and that
the owner ruled must be reproduced **byte-for-byte** — is exactly the digest of the **codesign
extraction of the signed bundle's embedded entitlements**, and I reproduced it **3/3 deterministically**
from the still-present bundle with the exact command documented in the v2 receipt. It is **not** a
renderer output.

Provenance is primary, not inferred: `docs/gate0/macos-stage-b-c2-v2-receipt.md:54-59` documents that
the evidence plist was created by

```sh
/usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app \
  > .stage-b-build/StageBSandboxRunner.entitlements 2>/dev/null
```

and `:75` shows that same path passed as `--entitlement-inventory`, with `:117` recording
`entitlement_inventory_digest = c6e5d058…`.

### 4.2 The two artifacts are byte-distinct and semantically identical

`plistlib` normalization of both yields the identical digest `3a2c93d0…`; the dicts are `==`; the
entitlement **content** is identical (5 read-only paths, 1 read-write path, no network key). The only
difference is serialization: `codesign` emits single-line XML with an `https://` DOCTYPE; `plistlib`
emits multi-line XML with `http://`.

### 4.3 Consequence for the stalled blocker

`stage-b-build-app.sh:12` writes the renderer output to the **same path** that the v2 evidence
extraction used. The rebuild therefore replaced a byte-exact codesign-extraction evidence artifact
with a byte-different, semantically-equal renderer artifact at the same path — a
**semantic-preserving, byte-changing overwrite** (attack class 12). The ledger's Step D then compared
the baseline against *renderer* output across four variants (ledger `:293-297`) — a **category error**
about which artifact Step D names.

Therefore the scope of `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE` is **mis-stated**: the
entitlement bytes *are* reproducible today, deterministically, without a new generation, without
replacing the baseline, and without weakening Step D. The unreproducible thing is only
`host-discovery.json` (the render *input*), which is a **different** defect and does not by itself
make the recorded entitlement baseline unreachable.

`OWNER_DECISION_REQUIRED` on one narrow, non-security question: **which artifact Step D's
byte-invariance names** — the renderer output file (unsatisfiable with the unchanged renderer at the
recorded baseline) or the codesign extraction of the signed bundle (satisfied today). This is an
*artifact-identity* adjudication, not a baseline replacement: §4.4 shows no predicate must be lowered
either way.

### 4.4 Artifact-identity correction does **not** weaken Step D

If Step D names the codesign extraction, the check becomes *stronger and more meaningful*: it is a
check on the entitlement policy **actually embedded in the signed bundle** rather than on a
side-file the build script can rewrite. A future re-render that changes entitlement *content* still
changes the extraction bytes and still fails. Nothing in this reading permits policy drift; it
removes a mislabeled intermediate from the evidence chain.

## 5. Attack-class table

Verdict vocabulary is exactly the three required states, abbreviated in the table as
**R** = **reachable**, **R(W)** = **reachable only with a specific weakening**,
**SP** = **structurally prevented**. "Mechanism" cites the exact file:line/rule that permits or
prevents.

| # | Attack class | Verdict | Exact mechanism (permits / prevents) |
|---|---|---|---|
| 1 | **Baseline laundering** — replace the old digest, present as if nothing happened | **reachable only with a specific weakening** (R(W)) | Permits: no automated check asserts the frozen baseline string. `scripts/verify-workspace.sh` does not compare plan blob `f6b89017…` (ledger `:347,:355`) or the v2 receipt digest. Laundering requires editing a frozen doc ⇒ owner-visible, git-detectable **weakening**. Prevents (documentary): plan `:40` records the baseline; plan `:1908` requires byte-for-byte equality; owner ruling ledger `:237-245` "the baseline must not be replaced"; spec §26 `:1106-1111`, §47.2 `:1694-1705`; plan `:1975` "One file must never silently change after its binding commit". |
| 2 | **Replacing the old hash / re-freezing environment-current value without an explicit delta record** | **reachable** (R) | Permits: plan Step L (`:1940`) enumerates the evidence-package contents and does **not** require the superseded historical entitlement digest or a delta field. A package can bind the new digest with the old one nowhere in it — silent supersession **by omission**. Already instantiated: the staged `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/target-safety-artifact.json` binds `entitlement_inventory_digest = 3a2c93d0…` while `c6e5d058…` appears nowhere in the package. The proposal's "re-freeze + record delta in prose" shape is exactly what ledger `:231-233` proposed and the owner rejected at `:237-245`. |
| 3 | **Mutable host state treated as immutable** | **reachable** (R) | Permits: `stage-b-discover-host.py:42-46` **deliberately preserves** the version-pinned Cellar formula root (`/opt/homebrew/Cellar/<f>/<version>`) as a durable read entitlement — realized on disk as `/opt/homebrew/Cellar/mpg123/1.33.7/lib/`, `…/zstd/1.5.7_1/lib/`. Stronger, **silent** variant: `:58-61` *also* grants the **unversioned** `/opt/homebrew/opt/<formula>` symlink, so after a `brew upgrade` the same bytes resolve a **different library with no digest change** and no delta. `:120-123` hardcodes a closed formula list and takes `sorted(glob(...))[-1]`, a lexicographic — not newest — version pick (`1.5.7_1` beats `1.5.10`). `:113` sets `python_runtime = parent.parent`, granting the whole venv root. Prevents: nothing. |
| 4 | **Stale / nonexistent paths treated as valid** | **reachable** (R) | Permits: `stage-b-render-entitlements.py:7-11` uses `Path(...).expanduser().resolve()` — **non-strict**, so a nonexistent path resolves to itself and is rendered into the entitlement array; `render()` (`:14-19`) never existence-checks any root. `stage-b-discover-host.py:125` assigns `roots.model` / `roots.synthetic` **raw and unchecked**. Realized: ledger Step C `:278` records `/Users/yusuf/Repos/video-intelligence-pipeline/models/gate0-synthetic` = **MISSING**, yet it remained a candidate render input (`:317`); `macos-stage-b-c2-v2-receipt.md:107-109` states `model_root`/`synthetic_media` "do not exist on this host". Compounding: `models/` is `.gitignore:24`-excluded ⇒ uncommittable, so a *tracked* package can never bind it. |
| 5 | **Entitlement widening while producing a "matching"/newly-frozen digest** | **reachable** (R) | (a) The renderer itself is narrow — `stage-b-render-entitlements.py:20` builds a **hardcoded** dict, so no network key is injectable *through it* ✓. But `stage-b-build-app.sh:8,19` signs whatever plist `$STAGE_B_ENTITLEMENTS` names with **no content validation**, and `scripts/target-safety-validate.py:122-152` C07 reads a **caller-supplied** path (`--entitlement-inventory`) whose only tests are `app-sandbox is True` and absence of 2 forbidden keys — the CLI has **no app/bundle argument at all** (`:254-266`). `derive_target_safety_state` checks the digest **shape only** (`macos_stage_b_target_safety.py:445-447`). A widened bundle + the old narrow plist as inventory ⇒ C07 PASS ⇒ `VALIDATED`. (b) Unknown network-shaped temporary exceptions are ignored: `macos_stage_b_verdict.py:80-85` closes the exception set to 4 keys and `:212-213` fails only on **membership**, so an exception outside that set is neither FAILED nor NOT_OBSERVED — contradicting §36 `:1398-1399` (allowlist closure). (c) Ad-hoc signing passes `stage-b-build-app.sh:6` (`[[ -n "$IDENTITY" ]]` only) and `codesign --verify --strict` (`:20`). (d) `host-discovery.json` is unsigned and operator-writable; `render()` `:14-19` promotes every path in `roots`/`*_dependency_roots` to a read entitlement, and `FORBIDDEN` (`:6`) is a **denylist** with a shallow `count("/")<=2` rule, admitting `/Users/<other>/Documents`, `/private`, `/Volumes`, `/Network`. |
| 6 | **Signing-identity drift** (different leaf, ad-hoc, identifier drift) | **reachable** (R) for repeatability/DR-form evidence; **reachable only with a specific weakening** (R(W)) for full leaf substitution on the C1 path | Permits: `macos_stage_b_verdict.py:1257-1270` and `v3_predicates.py:583-593` require the three repeatability identity fields to be **present and non-empty only** — no comparison to any recorded value, so an arbitrary `signature_identity`/`app_digest`/`entitlements_digest` string satisfies them. `stage-b-build-app.sh:22` writes the designated requirement but **nothing compares it** to a recorded form. `:6` admits `STAGE_B_SIGN_IDENTITY=-` (ad-hoc). Prevents: the approved CN/identifier literals and a fail-closed grep exist only as a **manual plan step** (plan `:46-54`) and as a plan requirement (plan `:1908`); `stage-b-signed-controller.py:170-173` rejects an attestation with no `Authority=` line, and `macos_stage_b_verdict.py:221-225` requires `app_sandbox` in both `entitlements` and `bundle` — but no code compares leaf/team/identifier against a baseline. |
| 7 | **Circular / self-certified evidence** | **reachable** (R) | Partly prevented: verifier derives `environment_sanitation_state` itself (`macos_stage_b_verdict.py:1498-1512`, overwriting any producer value); `artifact_digest` excludes its own field for idempotent recomputation (`macos_stage_b_target_safety.py:192-201`) and is recomputed (`:391-394`). Permits: the **8 check statuses are producer-authored** (`:290-291`) and merely counted by the verifier (`:425-429`); the artifact's own producer invokes its own validator (`target-safety-validate.py:249-250`); and the file that "proves" the signed bundle's entitlement inventory is written by the renderer inside the **same build session** (`stage-b-build-app.sh:12`) — never by the verifier reading the bundle. The bundle's signed entitlements are never the evidence for C07. |
| 8 | **Verifier consuming producer-authored security truth** | **reachable** (R) | Enumerated: (1) `checks[].status` incl. C07 — `macos_stage_b_target_safety.py:425-429`; (2) `host_state_binding.literal_present_in_hosts` / `resolver_state` / `hosts_digest` — only internal consistency checked (`:318-336`), `/etc/hosts` never re-read; (3) `configuration_binding.entitlement_inventory_digest` — presence-only (`:445-447`); (4) `run_config_digest` — compared to a **caller-supplied** value (`macos_stage_b_verdict.py:1491`, kwarg `:1561`), and the v3 CLI passes neither artifact nor digest (`verify-stage-b-sandbox.py:495` calls the stub `verify_v3_receipt`); (5) `validity.created_at/expires_at` — producer-authored instants, range test only (`:449-456`); (6) `target_literal` — compared to the producer-authored receipt `intent_label` (`:1486-1490`); (7) repeatability identity fields (`:1257-1270`); (8) **v3 has no declared-reference binding check** — v2 enforces `EVIDENCE_REFERENCE_BINDING_VIOLATION` (`verify-stage-b-sandbox.py:427-432`) while the v3 walk takes `target_safety_artifact` as a bare caller argument (`macos_stage_b_verdict.py:1614-1620`). Spec §11.5 `:610-619` prescribes exactly these artifact-inspection checks, so this is a **spec-level** predicate at risk, not merely an implementation bug: §11.5 does not require verifier-side re-measurement of the underlying observations. |
| 9 | **Hidden provider/network activity in build or re-render** | **structurally prevented** (SP; with one `NOT_OBSERVED` residual) | Prevents: `stage-b-render-entitlements.py:4` imports only `argparse, json, pathlib, plistlib` — pure. `stage-b-discover-host.py` executes only `/usr/bin/security` and `/usr/bin/otool` (`:26,:52,:76`) — local. `macos/stage_b/Package.swift:4-12` declares **zero** remote package dependencies, so `swift build` (`stage-b-build-app.sh:13`) resolves nothing over the network and no `Package.resolved` is needed or present. No `curl`/`git fetch`/`pip`/`brew` call exists anywhere in the 23-line build script. Residual `NOT_OBSERVED`: whether `codesign --verify`/`swift build` internally attempt revocation/toolchain endpoints (not monitored; monitoring is forbidden in this lane). |
| 10 | **Hidden dependency/model acquisition** | **structurally prevented** (SP; unguarded against change) | Prevents: no `.package(url:` in `macos/stage_b/Package.swift:4-12`; `stage-b-build-app.sh` contains only `mkdir`, `python3`, `swift build`, `cp`, `codesign` (`:10-22`); `discover-host.py` is observation-only by contract (`:3-5`) and runs no installer. Gap: nothing *asserts* the absence — a future `Package.swift` remote dependency or an added `pip`/`brew` line would be caught by no check. |
| 11 | **Retrospective reconstruction unsupported by evidence ("hash hunting")** | **reachable** (R) | Permits: the renderer is a pure function of an **unsigned, hand-editable** discovery JSON with many free fields (`stage-b-render-entitlements.py:14-19`), so unbounded candidate input sets can be enumerated and hashed; nothing records how many sets were tried, forbids selecting a set by its output digest, or requires the input set to be independently evidenced **before** rendering. Sole guard is the human ruling at ledger `:304-306` ("further search would be exactly that") — documentary, not code-enforced. |
| 12 | **Artifacts overwritten before preservation** (root cause of the blocker) | **reachable** (R) — already realized | Permits: `stage-b-build-app.sh:11` unconditionally re-runs `stage-b-discover-host.py --output "$DISCOVERY"` (`DISCOVERY` default `$BUILD_ROOT/host-discovery.json`, `:7`) — the single recorded render input, overwritten with no backup, no `--if-absent`, no pre-write digest, no `set -C`. `:12` overwrites `$BUILD_ROOT/StageBSandboxRunner.entitlements` — **the same path** the v2 receipt documents as the codesign-extraction evidence artifact (`macos-stage-b-c2-v2-receipt.md:54-59,:75`) — replacing codesign-serialized bytes with plistlib-serialized bytes (§4.3). `:21-22` overwrite `codesign-entitlements.txt` and `designated-requirement.txt`. `.stage-b-build/` is **untracked and not ignored** (`git check-ignore` exit 1; `.gitignore` has no entry), so the overwritten bytes are unrecoverable from git; `models/` (`.gitignore:24`) and `output/` (`.gitignore:30`) are ignored, so anything bound from those trees can never be tracked. Plan Steps L/M (`:1940-1957`) and the plan `:1975` rule protect **tracked** evidence only — exactly not `.stage-b-build/` scratch where the render inputs live. |
| 13 | **New generation mislabeled as the old generation** | **structurally prevented** (SP) at the envelope layer; **reachable** (R) at the path/namespace layer | Prevents: exact-string version equality and no retroactive promotion (spec §26 `:1106-1111`, §47.2 `:1694-1705`); five distinct identities (plan `:1983`); Step M's hard tests `EVIDENCE_PACKAGE_IS_THE_CANDIDATE`, `EVIDENCE_PACKAGE_PARENT_MISMATCH`, `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION` (plan `:1949-1956`); distinct closeout file rule (plan `:1975`). Permits: `run_id` uniqueness is unenforced — S24 is `docs/gate0/runs/<run_id>/` (plan `:1880,:1919`) and nothing prevents reusing `run-20260915-stage-b-c2-v3-prelive/`; S25 is a single fixed filename `docs/gate0/macos-stage-b-c2-v3-receipt.md` (plan `:1880`); and `.stage-b-build/host-discovery.json` / `StageBSandboxRunner.entitlements` are fixed paths shared across generations (`stage-b-build-app.sh:7-8`). |

**Tally:** reachable = 8 (2, 3, 4, 5, 7, 8, 11, 12, 13-path-layer); reachable-with-weakening = 2
(1, 6-C1); structurally prevented = 2 (9, 10) and 13-envelope-layer.

## 6. Recommended fail-closed safeguards

Each is stated as a comparison, its reference, and its fail condition.

**S1 — Verifier-derived entitlement inventory (closes 5, 7, 8.1, 8.3).**
Compare `codesign -d --entitlements :-` **executed by the verifier** on the exact app bundle whose
`app_digest` the receipt binds, against the artifact's `entitlement_inventory_digest` and against a
recorded expected inventory. **Fail** (`C07_NOT_VERIFIER_DERIVED` / `ENTITLEMENT_DIGEST_BINDING_MISMATCH`)
if the extraction digest differs, if the bundle digest differs, or if any caller-supplied
`--entitlement-inventory` path is used at all. Delete the caller-supplied inventory input from
`target-safety-validate.py` (or partition it as a non-granting producer *claim* that can never
produce `PASS`).

**S2 — Separate the renderer output path from the extraction evidence path (closes 12, 3-detection).**
`stage-b-build-app.sh` must write the render to a generation-scoped path and must **never** write to
the path that holds a codesign extraction. **Fail** (`EVIDENCE_PATH_COLLISION`) if the entitlements
output path is already occupied by a file whose producer identity is different, or if the path is
reused across generations.

**S3 — Write-once render inputs (closes 12, 11).**
`--output` targets must be created with `O_EXCL`/`set -C`, and the build script must fail closed
(`BASELINE_INPUT_EXISTS`) rather than overwrite an existing `host-discovery.json`. All render inputs
must be recorded in a tracked, digest-bound manifest **before** rendering, and the manifest must
record the input-set digest, the renderer blob, and the count of attempted variants.

**S4 — Byte-invariance against a codesign extraction (closes 1, 2, 3-detection, 12).**
Step D must compare the extraction digest of the frozen bundle against the recorded baseline
(`c6e5d058…`) and must **retain** the historical baseline as a still-checked value in the new
package. **Fail** (`BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`) if the historical digest is absent
from the package, or if the package presents a new digest as satisfying the baseline.

**S5 — Preserve `host-discovery.json` provenance (closes 4, 11).**
Every render root must be `resolve(strict=True)` **and** existence-checked, and each root must carry
a measured digest plus an `EXISTS`/`NOT_OBSERVED` status recorded in the manifest. **Fail**
(`STALE_RENDER_INPUT_ROOT`) if any root names a path that does not exist or whose digest is
unrecorded. `NOT_OBSERVED` must never be rendered as if present (AGENTS.md rule 13; spec §6 Rule D3).

**S6 — Forbid unversioned mutable roots (closes 3b).**
Reject any entitlement root that is a symlink or that is not version-pinned where the tree is
package-manager-managed. **Fail** (`MUTABLE_UNVERSIONED_ROOT`) on `/opt/homebrew/opt/**` and on any
path whose `.resolve()` differs from the literal. Where a version-pinned Cellar path is required,
record the pin as a generation input, not as a durable literal.

**S7 — Assert the signed bundle's actual entitlements pre- and post-sign (closes 5a, 5c).**
Immediately before and after `codesign`, extract and parse the entitlements **from the bundle**, and
**fail** (`ENTITLEMENT_WIDENING_DETECTED`) if any key outside a declared allowlist appears, if
`network.client`/`network.server`/their temporary-exception forms are truthy, if the signing identity
is not the approved leaf CN + team + identifier, or if the signature is ad-hoc. Replace the
`[[ -n "$IDENTITY" ]]` test with a positive match against the recorded approval.

**S8 — Allowlist closure for entitlements (closes 5b).**
Replace the 4-key network denylist (`macos_stage_b_verdict.py:80-85`) and the shallow denylist in
`stage-b-render-entitlements.py:6` with allowlist closure: any entitlement key or temporary-exception
key not in the declared permitted set is **NOT_OBSERVED/FAILED**, never ignored. Adopt the §36
`:1398-1399` discipline symmetrically for entitlements.

**S9 — Verifier-source the run-config digest and enforce reference binding (closes 8.4, 8.8).**
The verifier must read the tracked run-config itself (not accept `run_config_digest` as a caller
argument), and v3 must enforce the v2 `EVIDENCE_REFERENCE_BINDING_VIOLATION` rule: the
`target_safety_validation_ref` declared by the receipt must resolve to the artifact actually used.

**S10 — Repeatability identity must be compared, not merely present (closes 6).**
Extend `_predicate_repeatability` / `predicate_repeatability` to compare `app_digest`,
`signature_identity`, and `entitlements_digest` against the frozen candidate and the designated
requirement against the recorded form. **Fail** (`REPEATABILITY_IDENTITY_DRIFT`) on non-empty-but-
different values (today an arbitrary string satisfies it).

**S11 — Generation-scoped identity for paths and filenames (closes 13).**
Require the new generation to use a fresh `run_id` dir plus a generation-suffixed receipt filename,
and **fail** (`GENERATION_NAMESPACE_REUSE`) if any S24/S25 path already exists in git history with a
different generation's content.

**S12 — Quoted historical baseline + explicit delta (closes 1, 2).**
The new evidence package must embed the verbatim historical digest, the verbatim historical artifact
identity, and a signed owner-visible delta record. **Fail**
(`HISTORICAL_BASELINE_NOT_QUOTED`) if the historical digest is not present or the delta field is
absent/empty. Never rewrite the historical record (plan `:1975`).

## 7. Most dangerous recovery path, and the minimum guard

**Most dangerous path — "re-freeze the environment-current rendered digest as the new pre-live
entitlement value, recording the delta in prose".**

Why: it converts a *failed byte-invariance check* into a *passing one by changing the reference*
rather than by reproducing the artifact. It is the exact proposal already made at ledger `:231-233`
and already rejected at `:237-245`. It is dangerous because (i) it normalizes the
semantic-preserving/byte-changing overwrite that caused the original defect, (ii) the re-rendered
value comes from the same mutable, unsigned discovery input, and (iii) once the reference is allowed
to move, every future drift is similarly re-freezable, so byte-invariance stops being a check at all.
If the re-frozen value is taken from the **renderer file** rather than a codesign extraction — which
is what the currently staged artifact already does (`entitlement_inventory_digest = 3a2c93d0…`) —
the resulting "new" pre-live evidence again names a side-file that is not the signed bundle's
inventory, so the security claim (`C07`/`C13`: the signed app carries no network entitlement) would
rest on an artifact the build can rewrite at will.

**Minimum guard (single, closes it).** Byte-invariance for the entitlement artifact must be evaluated
**only** against `codesign -d --entitlements :-` **executed on the frozen signed bundle by the
verifier**, the historical baseline `c6e5d058…` must be **retained and still checked** (not replaced),
and the renderer output must be written to a **distinct generation-scoped path** with the historical
delta recorded as an additional generation-scoped binding. Fail closed on: extraction-digest
mismatch, missing historical digest, any caller-supplied inventory path, or any shared output path.
This is S1 + S4 + S2; S1 alone is insufficient (it still permits reference replacement), S4 alone is
insufficient (it still permits renderer-file substitution).

Runner-up capability gap (same class, distinct mechanism): there is **no verifier-side
re-measurement of the underlying observations** at all — `checks[].status`, the `/etc/hosts`
reading, and `entitlement_inventory_digest` are all producer-authored and only re-checked for
internal consistency. Any new generation that keeps this shape can produce `VALIDATED` from a
hand-written artifact.

## 8. Non-weakening verdict

**YES** — the proposed recovery shape *can* be implemented without weakening any security or evidence
predicate. Nothing in it requires relaxing `C07`/`C13`, `C15`, the `VALIDATED` derivation, the
byte-identity requirement, `Global Constraint 2` (plan `:71`), `Global Constraint 5` (plan `:74`),
spec §28 (`:1153`), §41 (`:1538-1542`) or the §42 rules. The two prerequisites above (S1, S4) are
**strengthenings**, not weakenings, and §4.4 shows the artifact-identity correction lowers nothing.

**Separately: `OWNER_DECISION_REQUIRED`** on one non-security *identity* question — which artifact
Step D's byte-invariance names (renderer output vs codesign extraction). The predicate **at risk** if
that decision is made the wrong way is:

**`C07_entitlement_inventory` and the `configuration_binding.entitlement_inventory_digest` binding**
(spec §7.1 item 2 `:266`; §41 `:1531`; §28 `:1153`; implemented at
`macos_stage_b_target_safety.py:445-447` / `target-safety-validate.py:122-152`).

If the decision permits a caller-supplied inventory path, or permits the renderer output to be the
C07 evidence, then `C07` becomes a producer-authored boolean and the Stage-B security claim is no
longer independently derived — a security-predicate weakening, not a mere labeling change.

## 9. Residual risks no guard in the proposal can close

1. **Self-attested producer data is not cryptographically attested** (spec §42 `:1544-1559`; accepted
   and disclosed). A producer with local write access to the receipt, the artifact, and the source
   tree can author mutually consistent falsehoods; S1–S12 raise cost but do not close this. Closing
   requires the signed runner to sign its attestation with an identity-bound key — which alters the
   very entitlement inventory C13 reads, hence the §42 `:1561-1564` reconsideration trigger and a new
   owner architecture decision. Note the current Swift runner (481 LOC) performs **zero**
   self-entitlement/signature inspection (`macos/stage_b/Sources/**`: no match for
   `network|entitlement|Authority|signature|app_digest`), so C1/C2/C3 truth is a post-hoc host
   observation of a bundle, not a runtime attestation.
2. **No offline re-measurement of OS observations.** `checks[].status`, `host_state_binding`, the
   validity window, and the literal are producer-authored. For a *historical* run no verification-time
   re-measurement is possible; for a *future* run, closing it requires live re-measurement at
   verification time (changes the offline-only property of the verifier) or cryptographic attestation
   (residual 1). This is the largest unclosable gap and it is spec-level (§11.5 `:610-619`).
3. **Unversioned mutable roots** (`/opt/homebrew/opt/**`) can silently resolve a different library
   with **no digest change**. Closing requires forbidding unversioned roots outright, or capturing the
   post-run `dyld`/`dlopen` closure, or a signed runtime measurement — none inside Gate 0's authorized
   scope.
4. **Git-ignored local inputs** (`models/` `.gitignore:24`, `output/` `.gitignore:30`) can never be
   tracked, so their bytes can never be durable evidence; model/synthetic identity is permanently
   `NOT_OBSERVED`-class evidence unless an owner un-ignores a governed subpath under an explicit
   policy decision.
5. **Single-host, single-actor generation provenance.** Every artifact in the chain was produced by
   one operator on one host in one session. Closing requires an independent host/operator replay of
   the generation from the recorded inputs and a byte comparison — an owner resourcing decision.
6. **`codesign`/`swift build` internal network behavior** (revocation, toolchain endpoints) is
   `NOT_OBSERVED`; observing it would require network monitoring, which this lane is forbidden to do.
7. **B1 baseline-rot family** (ledger `:361-379`: a fixed baseline recorded over an environment-
   dependent value — wall clock, recorded digests, Homebrew-versioned paths) is a separate defect
   class not closed by any entitlement guard; it recurs wherever a frozen baseline is recorded over
   non-frozen host state.

## 10. `NOT_OBSERVED` items

- `NOT_OBSERVED` — whether `codesign --verify` / `swift build` performed any network reachability
  (no monitoring performed; monitoring is prohibited in this lane).
- `NOT_OBSERVED` — whether any additional copy of the original pre-rebuild `host-discovery.json`
  exists outside the two repository roots searched (ledger `:257-263`). I searched the same two roots
  and the lane worktree; I did not scan the whole filesystem, and `.stage-b-build/` is untracked, so
  git history cannot help.
- `NOT_OBSERVED` — the original *command* that produced the plan's `c6e5d058…`. Its artifact
  identity is established by measurement (reproduced 3/3 from `codesign` extraction) and by the v2
  receipt's documented extraction command, but the original generation invocation was not observed.
- `NOT_OBSERVED` — the exact intended referent of "rendered entitlement policy digest" in plan
  `:40`/`:1908` versus §28 `:1153` and §41 `:1531`; the plan's wording and the v2 receipt's evidence
  provenance conflict. Owner adjudication pending.
- `NOT_OBSERVED` — recoverability of the overwritten `.stage-b-build/` bytes from any macOS
  snapshot/backup (not searched; out of lane scope and would require broader access).
- `NOT_OBSERVED` — Swift-side enforcement detail beyond the plan's S13–S16 rows: the plan text
  describes mode-sensitive validation and census additions but does **not** add self-entitlement
  attestation. The Swift sources I read are at the base SHA and predate those planned changes.
- Unchanged from `COORDINATOR_STATE.md:28`: `C12 = NOT_OBSERVED`; real App-Sandbox lifecycle/census
  feasibility `NOT_OBSERVED`; no Stage-B `CERTIFIED_CANDIDATE_SHA`; no Gate promotion.

## 11. Verdict (one line)

**The recovery shape needs no security or evidence weakening — but it is not safe as written: the
recorded entitlement baseline `c6e5d058…` is a `codesign` extraction of the signed bundle (reproduced
3/3, byte-exact, today), not a renderer output, so `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`
is mis-scoped while `C07_entitlement_inventory` remains a producer-authored boolean that no check
binds to the signed bundle — fix S1+S2+S4 (verifier-executed extraction, distinct output path,
retained historical baseline) and the new generation is implementable with strictly stronger
predicates; ship it without S1 and the Stage-B security claim is not independently derived.**
