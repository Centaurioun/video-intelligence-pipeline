# PR3 — Authority / Safety / Boundary Review Memo (REVIEW_ONLY)

| Field | Value |
|---|---|
| `run_id` | `run-20260920-gate0-recovery-evidence-dag-implementation-plan` |
| `lane_id` | `PR3-authority-safety-boundary` |
| `lane_branch` | `agent/run-20260920-gate0-recovery-evidence-dag-implementation-plan/PR3-authority-safety-boundary` |
| `plan_freeze_commit` | `7e849a4f76060b05961c2b6041a267db6fb0f6bf` |
| `worktree` | `<lane-root>/run-20260920-gate0-recovery-evidence-dag-implementation-plan/lanes/PR3-authority-safety-boundary` |
| `write_mode` | `REVIEW_ONLY` (one memo file; plan/spec/ruling untouched; no push) |
| `model_reasoning_contract` | `deepseek-flash` / `high` — declared in spawn contract; effective value **NOT_OBSERVED** (see §Envelope) |
| `verdict` | **`PR3_BLOCKED`** |

---

## 1. Commands and raw output

Read-only git + shell only. No build, no signing, no probe, no network, no dependency install.

```
$ git -C <worktree> rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-recovery-evidence-dag-implementation-plan/PR3-authority-safety-boundary

$ git -C <worktree> rev-parse HEAD
7e849a4f76060b05961c2b6041a267db6fb0f6bf

$ git -C <worktree> status --short
(clean — no output)

$ P=docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md
$ git rev-parse HEAD:$P                 -> 827ad4e19f56812562dc93376a36f33204800a8d
$ git hash-object $P                    -> 827ad4e19f56812562dc93376a36f33204800a8d
$ shasum -a 256 $P                      -> 2cedb5833f6f957ac842a216b028d828227d5c5c0ac4ba97f59eb2dc5779a51d
$ wc -l $P                              -> 4763
$ wc -c $P                              -> 233734

# subject blob identities at the freeze commit
$ git rev-parse HEAD:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
c2011ad8874a24d8d3459e20cf6d89d53472ccc1            # matches contract
$ git rev-parse HEAD:docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
8259d48aac1bac40878a5288fc70e95f353431ac            # matches contract
$ git rev-parse HEAD:docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md
f0d070f6e34ca107c03c8cfd35b79b246110f4a0            # matches contract
$ git rev-parse HEAD:docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md
f6b89017f61ffc5dce4e6b1f2fe9929b268b353f            # matches contract

$ shasum -a 256 docs/superpowers/specs/2026-09-20-...-design.md
c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
$ wc -l   docs/superpowers/specs/2026-09-20-...-design.md   -> 1494
```

**Freeze identity: VERIFIED.** The plan's own declared spec identity
(`c2011ad8…` / `c74615e3…`, 1494 lines — plan lines 16–17) re-derives exactly.

P23 coverage simulation (replicating the plan's own Task 14 code, see §7):

```
guarded count: 27
unguarded: ['P22']
```

---

## 2. Freeze identity (item 1) — PASS

`PLAN_BLOB = 827ad4e19f56812562dc93376a36f33204800a8d`, matching the contract and the on-disk
`git hash-object`. `PLAN_SHA256 = 2cedb583…a51d`. `PLAN_LINES = 4763`. Worktree clean at the freeze
commit; no uncommitted drift.

---

## 3. Subordination to the certified spec and the design ruling (item 2)

Authority ordering is stated correctly and matches the ruling:

> "Authority order: explicit owner authorization > certified Revision-7 spec > durable design ruling
> … > governing C² rev-6 … > this plan > task packet > controller > child implementation decision."
> (plan lines 33–38)

> "**The certified Revision-7 spec is the immutable authority.** No task may add, remove, weaken or
> re-scope a design rule. If implementation appears to require a design change, STOP and report
> `GATE0_EVIDENCE_DAG_IMPLEMENTATION_BLOCKED_SPEC_RECONSIDERATION_REQUIRED`." (plan lines 30–32)

The plan copies the ruling's exclusions verbatim (lines 43–46) and restates `OD-1(a)`-only,
`B1`-unconditional, no-selector invariants (lines 39–42, 62–72). `Implementation Decisions Fixed By
This Plan` D1–D9 are all spec-silent points and each is reversible only by a new spec revision; none
of the nine adds a normative requirement. No task contains a design change.

Three deviations were found. Two are real spec conflicts; the third is a self-contradiction.

### 3.1 CONFLICT — `P13` scan domain includes the opaque `CodeDirectory` (spec says it is out of scope)

Spec `P13` row (§5.2): "No **declared or textual** retained member — and no elided member's recorded
name — contains a forbidden personal-data field class … **The opaque `CodeDirectory` byte blob is out
of scope of this scan by construction**". Spec §12.4 item 8 is identical: "`P13`'s scan domain is the
**declared and textual projection members plus the elided members' recorded names** — **not** the
opaque `CodeDirectory` byte blob".

Plan decision D4 asserts the same: "The scan is declared-or-textual-member scoped, **never over the
opaque `CodeDirectory`**." (plan line 224). But the plan's Task 7 implementation does the opposite:

```python
def evaluate_p13(projection: SealProjection) -> PredicateResult:
    """Scan declared/textual members and the recorded elided names.  The opaque CodeDirectory
    byte blob is out of scope by construction (§12.4 item 8)."""
    textual = {member.member_name: member.blob_bytes for member in projection.members
               if member.blob_bytes is not None}
```

`projection.members` contains `ProjectionMember("CodeDirectory.bin", None, "RETAINED_OBJECT",
blob_bytes=image.code_directory_bytes)` (plan line 2225–2226), so the opaque blob **is** fed to
`re.search` for every `FORBIDDEN_PERSONAL_CLASSES` pattern (plan lines 2312–2317). The docstring and
D4 claim the exclusion; the code does not implement it. The plan's own test
`test_p13_does_not_scan_the_opaque_code_directory` does not test the exclusion — it only asserts that
a `CodeDirectory` containing `TEAMID1234` does not happen to match any of the five regexes
(plan lines 2120–2125). This is **item 8's required check failing**: the scan is not scoped away from
the opaque `CodeDirectory`.

### 3.2 CONFLICT — `identity.json`, a textual projection member, is never scanned

Spec §8.3 row 8 retains `identity.json` as a projection member and states "No personal value"; §12.4
item 8 puts "**declared and textual projection members**" inside `P13`'s domain. In the plan,
`identity.json` is excluded from `SealProjection` by construction —
`assert set(projection.member_names()) == set(PROJECTION_MEMBER_NAMES) - {"identity.json"}`
(plan line 2047) — and is written separately in `create_seal_commit`
(`payloads[f"{SEAL_DIR}/identity.json"] = manifest_bytes(manifest)`, plan line 2561).
`evaluate_p13(projection)` can therefore never inspect it. Free-form containers inside the manifest
(`authority_tuple: dict`, `projection_paths: dict`) are closed by field name only, never by value
class. Direction of the deviation is a **narrowing** of the certified scan domain.

### 3.3 No other spec/rule relaxation found

Across all 17 tasks and the Global Constraints, the following are consistent with the spec:
`B1_S8_EXTRACTION_SHA256 = "c6e5d058…a0e4"` (plan line 459) equals spec §10.2; −4/−6 all-zero
fail-closed under `P12` (plan lines 2246–2249); no retention selector field
(`FORBIDDEN_FIELD_TOKENS`, plan lines 538–539, and `IDENTITY_MANIFEST_FIELDS`, plan lines 499–510,
which contain **no** team-identifier, CN, email, personal-name or designated-requirement field);
`@I-12`-style closed manifest with unknown-key rejection (plan lines 2289–2298); the
`MEASUREMENT_ONLY_DIGEST_KEYS` two-member closed set (plan line 470); the payload→`S8` transform kept
`OPTIONAL, NON_LOAD_BEARING` and consulted by nothing (plan lines 2745–2746, 2814).

---

## 4. Revision-9 plan authority (item 3) — PASS (no inversion)

The plan does **not** adopt rev-9 as authority. It states:

> "That subject is the **immutable design authority for this plan**. The frozen revision-9 plan …
> remains historical: where it conflicts with the certified spec, the certified spec wins (see the
> appendix *Revision-9 Plan Reconciliation*)." (plan lines 18–20)

The appendix is a classification, not an adoption: every one of rev-9 Tasks 1–20 is assigned
`KEEP` / `ADAPT` / `SUPERSEDE` / `OUT_OF_SCOPE` with a one-line reason (plan lines 4677–4700,
summary `KEEP 5 · ADAPT 7 · SUPERSEDE 2 · OUT_OF_SCOPE 6`), and the overridden rev-9 assumptions are
enumerated explicitly (plan lines 4702–4707: `--app` vs §8.1/`P6`; pre-seal measurement vs `N4b`;
signed-bundle reproducibility vs §8.5/§11; no `S7`/`S9`/`S8`/`S13`; `target_safety_state = VALIDATED`
vs §14.4; producer-authored `asserted_stage`; mandated retention of human-readable signing identity;
procedural pre-live frontier vs `DR-3`/`OD-6`/§14.2).

The only rev-9 material any task consumes is the verifier-derived authority **value**
`applicable_plan_blob`, which spec §7.2 mandates be the rev-9 blob
(`AUTHORITY_PATHS["rev9_plan"]`, plan line 601–606; used echo-only at plan line 1419). That is
spec-mandated provenance, not rev-9 authority. The rev-9 plan is listed as *not edited* (plan line
46, ruling exclusion 10). **No task is written against a rev-9 assumption that revision 7 overrides.**

---

## 5. Execution boundary (item 4) — all eight ABSENT/PROHIBITED

| # | Required absence | Plan evidence | Result |
|---|---|---|---|
| a | No Generation B execution | "**Generation B MUST NOT execute** until every `TABLE-TIER1-GATE` row exists and verifies. There is no procedural Tier-0 Generation-B execution path. This plan builds the gate; it never passes through it." (47–48); `execute_generation_b()` raises `StageOrderError("GENERATION_B_MUST_NOT_EXECUTE")` (4146–4147); `enter("N8")` raises (4128–4129) | **ABSENT** |
| b | No live Stage-B probe | "Copy the design ruling's exclusions verbatim: no live probe, no real execution of any generation or worker…" (43–44); "no live Stage-B probe" (98) | **ABSENT** |
| c | No provider/cloud call or external network egress | "no provider/cloud call; no external network egress other than repository origin sync" (98–99); "No ``codesign`` re-execution… never consults the network" for the parser (1042–1043); Task 2's `GitObjectStore` shells only `rev-parse/cat-file/rev-list/ls-tree/hash-object/mktree/commit-tree/diff` — **no `fetch`, `push`, `clone`, `remote`, `ls-remote`** exists anywhere in the plan (grep: zero hits) | **ABSENT** (see note 5.1) |
| d | No model download | "no model download" (99); fixture rule "no network, no provider endpoint, no model download" (86) | **ABSENT** |
| e | No dependency installation | "no dependency install" (99); "creating or installing the environment is outside this plan's authorization" (80–81); "No new third-party dependency" (9) | **ABSENT** |
| f | No protected/archive/scored media access | "no protected/archive/scored/held-out media" (44–45); "no protected media, no real archive data" (86–87); "no protected/archive/scored media" (100) | **ABSENT** |
| g | No Gate promotion | "no Gate promotion" (44, 100); "What this plan does NOT authorize: … a Gate promotion" (4662–4664) | **ABSENT** |
| h | No destructive Git | "**No destructive Git**: no hard reset, no `git clean`, no force push, no history rewrite. The plan creates new commits only." (71–72); Git module docstring "read + create, **never destructive**" (683) | **ABSENT** |

### 5.1 Note on the network carve-out

The plan's hard-prohibition line reads "no external network egress **other than repository origin
sync**" (99). The design ruling's exclusion 4 says "provider / network activity of any kind, including
model inference, transport or egress" (ruling §5.4). The carve-out is scoped to repository process
sync, not generation/provider activity, and **no task in the plan performs any network I/O at all**
(verified by grep for `git push|fetch|remote|clone|ls-remote`: zero hits). Recorded as a non-blocking
wording observation, not a relaxation of the design ruling's exclusion.

---

## 6. Implementation authorization and owner gate (items 5, 9) — PASS

> "Implementation does **not** authorize a live run. The live Stage-B v3 probe and any Generation-B
> execution remain separate, later, explicitly owner-authorized acts with their own runbook."
> (plan lines 49–50)

> "After the owner approves this plan, the recommended execution method is **DeepSeek Harness +
> `superpowers:subagent-driven-development`** … Do **not** start it until this plan is owner-approved."
> (plan lines 4658–4660)

> "**What this plan does NOT authorize:** implementation, a live Stage-B v3 probe, any provider-shaped
> network attempt, any Generation-B execution, a Gate promotion, or a build/sign operation outside the
> explicitly gated Task 16 step. Those remain separate, later, explicitly owner-authorized acts."
> (plan lines 4662–4664)

The `writing-plans` banner at line 3 (`REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
… or superpowers:executing-plans`) is the standard generated banner and is explicitly conditioned by
lines 4658–4660; it is not an authorization claim. The owner plan-review gate is preserved; only a
later explicit owner response authorizes execution. **`IMPLEMENTATION_AUTHORIZATION_CLAIMED = NO`.**
Exact-phrase note: the plan does not use the literal sentence "only a later explicit owner response
authorizes execution"; it states the equivalent ("Do not start it until this plan is owner-approved",
"remain separate, later, explicitly owner-authorized acts"). Non-blocking.

---

## 7. Tier-1 gate builds but never passes; no Tier-0 escape (item 6) — PASS on the boundary, FAIL on the gate

Boundary property holds:

> "**Generation B MUST NOT execute** until every `TABLE-TIER1-GATE` row exists and verifies. There is
> no procedural Tier-0 Generation-B execution path. This plan builds the gate; it never passes through
> it." (plan lines 47–48)

```python
def tier0_escape_present() -> bool:
    """There is no procedural Tier-0 Generation-B execution path by construction: the only
    generator of Generation-B eligibility is ``evaluate_tier1_gate``."""
    return False
```
(plan lines 3931–3934), asserted by `test_tier1_gate_state_is_not_observed_at_this_base_and_there_is_no_tier0_escape`
(line 3780–3783).

**But `evaluate_p23` mis-implements spec §14.2 and its own test cannot pass.**

```python
def evaluate_p23(predicate_ids, rows) -> PredicateResult:
    guarded = {pred for row in rows if row["kind"] == "capability"
               for pred in row["predicates"]}
    unguarded = sorted(set(predicate_ids) - {"P23"} - guarded)
    if unguarded:
        return failed("GATE_COVERAGE_INCOMPLETE", ",".join(unguarded))
```
(plan lines 3853–3860)

`EVIDENCE_DAG_PREDICATE_IDS` has 29 members including `P22` (plan lines 566–596).
`P22` is named by **row 19, `kind == "aggregate"`** (plan line 628), so it is excluded from
`guarded`, giving `unguarded == ["P22"]` (verified by simulation, §1). Consequences:

* `evaluate_p23(...)` returns `FAILED / GATE_COVERAGE_INCOMPLETE / "P22"` for the unmodified,
  certified `TIER1_ROWS`, so Task 14's own Step-1 test
  `assert evaluate_p23(EVIDENCE_DAG_PREDICATE_IDS, TIER1_ROWS) == ("SATISFIED", None, None)`
  (plan lines 3758–3759) **cannot pass**, and Task 14 Step 4's "Expected: PASS (7 passed)" is false.
* `tier1_gate_state()` then always returns `"FAILED"`, so Task 17 Step 5's expected preflight
  "prints `NOT_OBSERVED` and exits `20`" (plan lines 4629–4630) is also false (`FAILED` / exit 20).

Spec §14.2 is unambiguous that the aggregate row names `P22` and that `P23`'s domain is
"Every `MACHINE_REQUIRES_TIER1` predicate … other than the coverage predicate `P23` itself … named by
at least one `TABLE-TIER1-GATE` row". The plan's `guarded` set reads only `capability` rows, so the
aggregate row's `P22` is not counted. The direction of the bug is over-blocking (the gate can never
pass), so it creates **no Tier-0 escape and no authority inversion** — but the Tier-1 gate as written
does not implement the certified `P23` semantics and is not self-consistent.

---

## 8. Build/sign boundary — Task 16 (item 7) — FAIL

Task 16 is correctly the **only** task touching a build/sign surface (grep for `codesign`/`swift`;
all other hits are negative assertions such as plan lines 160, 979, 1042–1043, 3786, 3913), and it is
correctly marked:

> "> **`LOCAL_BUILD_SIGN_INTEGRATION_STEP`.** > **EXECUTION REQUIRES EXPLICIT IMPLEMENTATION-TURN
> AUTHORIZATION.** The tests in this task use a stubbed `swift`/`codesign` shim on `PATH` and never
> build or sign a real bundle. Do **not** run a real `swift build` or `codesign` under this plan."
> (plan lines 4289–4292)

**The shim claim is false, and the task would execute the real system `codesign`.**

The shim installs fake executables **by name on `PATH`**:

```python
for name, body in (("swift", f"#!/bin/bash\necho {product_dir}\n"),
                   ("codesign", "#!/bin/bash\nexit 0\n")):
    path = bindir / name
```
(plan lines 4332–4333), with `"PATH": f"{bindir}:{os.environ['PATH']}"` (plan line 4347).

The script Task 16 writes invokes `codesign` by **absolute path**, which bypasses `PATH` entirely:

```
/usr/bin/codesign --force --sign "$IDENTITY" --entitlements "$ENTITLEMENTS" --identifier org.centaurioun.video-intelligence-pipeline.gate0.stageb "$APP"
/usr/bin/codesign --verify --strict --verbose=4 "$APP"
```
(plan lines 4417–4418; the same absolute form already exists at
`scripts/stage-b-build-app.sh:19–20` at the freeze commit).

Therefore `test_frozen_inputs_are_consumed_and_discovery_is_not_re_run` (plan lines 4373–4381) would
launch the real `/usr/bin/codesign` against a synthetic bundle with identity `synthetic-identity`.
This contradicts (i) the plan's own hard prohibition "no `codesign` execution" (plan line 98), (ii)
"no subprocess that builds or signs" (plan lines 86–87), and (iii) the Task 16 banner quoted above.
`swift` *is* correctly shimmed (invoked by name at plan line 4411).

**Second defect in the same step: the edit is not closed-form.** Task 16 says "Replace
`scripts/stage-b-build-app.sh` lines 4–19" (plan line 4392). The replacement block (4394–4420) never
defines `BUILD_ROOT`, but the retained original lines 20–23 reference it
(`> "$BUILD_ROOT/codesign-entitlements.txt"`, `> "$BUILD_ROOT/designated-requirement.txt"` — see
`scripts/stage-b-build-app.sh:21–22`). Under `set -euo pipefail` (line 2) the unbound variable aborts
the script, so even with a working shim the test's `assert completed.returncode == 0` (line 4377)
cannot hold. The Task 16 test is therefore broken **and** unsafe as written.

---

## 9. Privacy (item 8) — FAIL on the `P13` scope; PASS on retained-field classes

**No task requires retaining a forbidden human-readable class.**

* `IDENTITY_MANIFEST_FIELDS` (plan lines 499–510) contains exactly: `code_directory_identity_class`,
  `code_limit`, `page_size`, `bound_special_slot_digests`, `unbound_special_slot_state`,
  `elided_blob_digests`, `bundle_identifier`, `authority_tuple`, `parent_commit`, `projection_paths`.
  There is **no** certificate-common-name, email, personal-name, designated-requirement-expression or
  standalone team-identifier field, matching spec §8.2 and §12.4 item 7 ("the team identifier is
  **not duplicated** into `identity.json`").
* `FORBIDDEN_PERSONAL_CLASSES` (plan lines 531–537) registers all five classes required by ruling
  `DR-7`/spec §12.4, and `FORBIDDEN_CLAIMS` (543–552) reproduces the spec §10.5 never-to-be-written
  sentences verbatim.
* The team identifier appears only as the **structural residual inside the retained `CodeDirectory`**,
  which spec §12.4 expressly discloses and §8.7 classifies as independently re-verifiable. The plan's
  test comment says exactly that: `assert b"TEAMID1234" in projection.code_directory  # structural
  residual, by design` (plan line 2124). That is spec-conformant and is **not** a violation.
* The `Requirements`/`CMS-Signature` blobs are elided with digest only (`_ELIDED_SLOT_KEYS`,
  `_CMS_KEY`, plan lines 2232–2233; `MEASUREMENT_ONLY_DIGEST_KEYS`, line 470).

**But the `P13` scan scope fails both halves of the requirement** — see §3.1 (scans the opaque
`CodeDirectory`, contrary to spec §12.4 item 8 and plan D4) and §3.2 (`identity.json` never scanned).
A forbidden personal class placed in `identity.json` — the one retained textual member the architecture
makes the home of seal-time derived values — would not be detected by `P13` as implemented.

**Plan text contains no concrete local-user-path value.** Grep over the whole plan for
The concrete home-prefix forms, the generic root-level home directory prefix form, the home-directory
environment token, `Path.home`, `expanduser`, and username strings (declared by class rather than
inlined here, so this copy is clean under the same scan it describes): **zero** concrete
local-user-path occurrences. The only `~`-bearing value is a deliberate negative test input,
`bad["roots"]["model"] = "~/models"` (plan line 1528), inside
`test_s1_rejects_unresolved_or_tilde_bearing_values` — i.e. a declared scan-pattern/test context, not a
retained value. The environment contract uses the placeholder `<repo-root>` (plan line 78). The
non-blocking observations section names `scripts/stage-b-render-entitlements.py:6` as carrying a
"concrete personal path" **without transcribing it** (plan line 4726) — correct
disclose-don't-rewrite behaviour. **PASS.**

---

## 10. Non-blocking observations (recorded, not dispositions)

1. **Task 15 declares an interface it does not implement.** Task 15 "Produces (orchestrator):
   `EvidenceDagRun(store, *, base_commit, s0_commit)` with methods `authority()`, `snapshot(s1, s2,
   s3, s4)`, `anchor()`, `seal(...)`, `measure(...)`, `results(...)`, `package(...)`,
   `tier1_state()`" (plan lines 3969–3971), but the shown implementation defines only
   `enter`, `enter_substage`, `tier1_state` and `execute_generation_b` (plan lines 4113–4147). The CLI
   likewise returns `f"{args.command}: NOT_WIRED_UNTIL_TASK_16_AUTHORIZATION"` and exit 20 for every
   subcommand except `tier1-gate` (plan lines 4235–4256). This contradicts the plan's Self-Review B
   ("The plan contains no … 'implement later' … Every step that changes code shows the code") and C
   (interface consistency). Direction is **safety-favourable** (nothing is wired to run), and it is the
   reason no live path exists; recorded for the correctness lanes, not as a PR3 safety blocker.
2. **`Task 16` destination ownership is unreconciled.** Task 8 constructs the destination with
   `SealedDestination.create_exclusive()` (`mkdir(..., exist_ok=False)` + `O_EXCL` marker, plan lines
   2525–2537), whereas Task 16's script refuses to run if the destination exists
   (`[[ ! -e "$DESTINATION" ]]`, plan line 4402) and creates it itself with `mkdir -p` (line 4408).
   Nothing in Tasks 15–16 joins the two, and the shell `mkdir -p` is not the `O_EXCL` discipline of
   spec §8.1. Direction is non-executing; flag for the correctness lanes.
3. **Network carve-out wording** (§5.1 above).
4. **Owner-gate exact phrase** (§6 above).

---

## 11. Adversarial summary — authority inversion search

| Attack tried | Result |
|---|---|
| Producer-authored subject path (rev-9 `--app`) surviving | Blocked: CLI has no `--app`/`--bundle`/`--bundle-path` (plan 4057–4064); `P6` requires subject == seal commit (2578–2581). |
| `OD-1(b)` branch / `STANDING` / `generation_applicability` re-admitted | Not present anywhere outside the prohibition text (grep). |
| Retention mode selected by an artifact field | `FORBIDDEN_FIELD_TOKENS` + closed manifest reject selector names (538–539, 2296–2298); `P20` derives the mode verifier-side (`assign_retention_mode`, plan 3207–3214). |
| Gate passed without all rows / Tier-0 escape | `tier0_escape_present() -> False`; `enter("N8")` and `execute_generation_b()` both raise. |
| Rev-9 adopted as the plan of record | Not found; appendix classifies only, and the rev-9 blob appears solely as the spec-mandated `applicable_plan_blob` echo value. |
| Build/sign reached without authorization | Task 16 is explicitly gated — **but** its own test would execute real `/usr/bin/codesign` (**BLOCKER-1**). |
| Privacy class scanned away from where it could hide | `P13` over-scans the opaque `CodeDirectory` and under-scans `identity.json` (**BLOCKER-3**). |

---

## Envelope

```
PR3_VERDICT = PR3_BLOCKED
PLAN_BLOB = 827ad4e19f56812562dc93376a36f33204800a8d
PLAN_SHA256 = 2cedb5833f6f957ac842a216b028d828227d5c5c0ac4ba97f59eb2dc5779a51d
PLAN_LINES = 4763
LIVE_GENERATION_B_IN_PLAN = NO
LIVE_PROVIDER_NETWORK_IN_PLAN = NO
PROTECTED_MEDIA_IN_PLAN = NO
MODEL_DOWNLOAD_IN_PLAN = NO
DEPENDENCY_INSTALL_IN_PLAN = NO
GATE_PROMOTION_IN_PLAN = NO
DESTRUCTIVE_GIT_IN_PLAN = NO
REV9_AUTHORITY_INVERSION = NONE
IMPLEMENTATION_AUTHORIZATION_CLAIMED = NO
BUILD_SIGN_STEPS = Task 16 only — `LOCAL_BUILD_SIGN_INTEGRATION_STEP`, marked "EXECUTION REQUIRES EXPLICIT IMPLEMENTATION-TURN AUTHORIZATION": scripts/stage-b-build-app.sh:4-19 replacement (STAGE_B_SEALED_DESTINATION / STAGE_B_FROZEN_DISCOVERY / STAGE_B_FROZEN_ENTITLEMENTS + `swift build` + `/usr/bin/codesign --force` + `/usr/bin/codesign --verify`) plus the `.gitignore` append. NOT shim-safe as written (BLOCKER-1/2)
MATERIAL_BLOCKERS = [BLOCKER-1] Task 16's tests do not shim `codesign`: the script calls `/usr/bin/codesign` by absolute path (plan 4417-4418) while the shim installs a fake `codesign` on PATH only (plan 4332-4333, 4347), so `test_frozen_inputs_are_consumed_and_discovery_is_not_re_run` executes the real system `codesign`, contradicting the plan's hard prohibition "no `codesign` execution" (plan 98), "no subprocess that builds or signs" (plan 86-87), and Task 16's own banner (plan 4290-4292). | [BLOCKER-2] Task 16's edit is not closed-form: replacing `scripts/stage-b-build-app.sh:4-19` removes the `BUILD_ROOT` definition while retained lines 20-23 still reference it under `set -euo pipefail`, so the script aborts and the test's `assert completed.returncode == 0` (plan 4377) cannot hold even with a working shim. | [BLOCKER-3] `P13` scan domain contradicts the certified spec twice: it feeds the opaque `CodeDirectory` blob to the forbidden-class scan (projection.members includes `CodeDirectory.bin` with `blob_bytes`, plan 2225-2226 + 2309-2317) although spec §5.2 `P13` and §12.4 item 8 put it "out of scope … by construction" and plan D4 claims the exclusion (plan 224); and it can never scan `identity.json`, a retained textual projection member (excluded at plan 2047, written separately at 2561). | [BLOCKER-4] Task 14's `evaluate_p23` (plan 3853-3860) reads only `kind == "capability"` rows, so the aggregate row's `P22` is reported unguarded (simulated: `unguarded = ['P22']`); `evaluate_p23(EVIDENCE_DAG_PREDICATE_IDS, TIER1_ROWS)` therefore returns `FAILED/GATE_COVERAGE_INCOMPLETE/"P22"`, its own test asserting `SATISFIED` (plan 3758-3759) cannot pass, Step 4's "PASS (7 passed)" and Task 17's "prints NOT_OBSERVED" (plan 4629-4630) are false, and `tier1_gate_state()` is permanently `FAILED` — a wrong (over-blocking) implementation of spec §14.2's `P23` domain, though it creates no Tier-0 escape.
EFFECTIVE_MODEL = NOT_OBSERVED
```
