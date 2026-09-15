# Run ledger — `run-20260915-gate0-stage-b-c2-v3-implementation`

## OWNER EXECUTION AMENDMENT — bounded C13/C15/C12 authorization

**Recorded verbatim in substance.** The owner ruled that the missing v3 `C13`,
`C15` and `C12` predicate bodies are an **implementation-plan decomposition
omission**, not a new architecture choice: the governing revision-6 C²
specification already freezes their semantics, evidence basis, independence,
ordering and fail-closed behaviour.

Consequently, and explicitly:

* **No revision 10 was created.** Revision 9 is unwritten and remains the single
  canonical plan.
* **C² architecture was not reopened.**
* The continuation baseline was `04efc34e2dbc5774cc1c4e3a661e192cbafa8c90`.
* Authorized: replacing the fail-closed pending stubs for `predicate_c13`,
  `predicate_c15`, `predicate_c12`, plus the **minimum verifier-side plumbing and
  test/fixture changes** needed to implement the already-approved revision-6
  semantics, under TDD.
* **No default v3 envelope expansion**: no new producer-authored top-level
  `target_literal` or `run_config_digest`. Verifier-side binding to the existing
  authoritative surfaces (hostname-row `intent_label`,
  `target_safety_validation_ref`, `os_evidence_ref`, process identity,
  attribution window, `denied_stage`) plus an **external tracked** run-config
  digest is what is authorized.
* C13 must not consume C12 or C15; C12 must not consume C13 or C15. Order stays
  `C13 → C15 → C12` with separate authority bases.

**How the amendment was discharged (commit `90501ce`):**

| Predicate | Implementation |
|---|---|
| **C13** | `predicate_c13_v3` reuses `derive_network_authorization_closure` + `_predicate_c13`. The closure's §7.1 item-7 `environment_sanitation_state` is **DERIVED** by the verifier from the measured primitives via `_v3_closure_receipt` (v3 structurally forbids the producer from authoring it), overwriting any producer value. Item 6 consumes only the admissible capture-level OS-denial primitive. |
| **C15** | `predicate_c15_v3` reuses `derive_target_safety_state` unchanged, bound to the hostname row's existing `intent_label` and to the external tracked run-config digest; satisfied only on `VALIDATED`, so `STALE`/`NOT_OBSERVED` fail closed. A producer string never grants truth. |
| **C12** | `predicate_c12_v3` reuses `derive_c12_eligibility` + `_predicate_c12`, deriving its **own** target-safety state rather than consuming C15's or C13's. |

**No producer envelope field was added.** The verifier-side additions are: the
derived sanitation projection, the `run_config_digest` verifier argument, and
keying the one retained OS-evidence set by both the probe-child PID (C4 boundary)
and the hostname probe key (C13/C12 capture component).

**Result:** the v3 walk is **PASS-capable** on the clean synthetic surface
(`TEST_the_clean_synthetic_surface_reaches_pass`), with a negative counterpart
(`test_a_withheld_capture_still_fails_closed_at_c13`) pinning fail-closed
behaviour and lazy-walk ordering. B2-22 is CLOSED.

| Area | Verified result |
|---|---|
| Full Python suite | **989 passed, 2 deselected, 0 failed** |
| v3 verdict nodes | 16 passed (clean→PASS, terminal sweep, structural invalidity, laziness) |

---

## Task 18 — COMPLETE

`tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py`: **25 governing
requirements / 25 function names / 39 collected cases — 39 passed**, exactly the
plan's R4-4 accounting. Full suite **1028 passed, 2 deselected, 0 failed**;
Swift **17 tests / 0 failures**.

Three findings from executing it rather than transcribing it:

* **f8** originally mutated `transmitted_bytes`, which the *terminal sweep*
  catches first (`TRANSMITTED_BYTES_SECURITY_FAILURE`). The row-*binding*
  requirement is only exercised by a NON-terminal field, so the node now mutates
  `attempted`. The two requirements are genuinely distinct and both are covered.
* **f4/f5** (identity maps absent / drifted) are caught by the sweep's pure
  `prohibited_contradiction` helper as `PROHIBITED_ACTION_CONTRADICTS_OBSERVED`,
  because `model_mutation` is declared `False` and the identity pair
  contradicts it. That is the **stronger** terminal outcome, and the nodes assert
  it explicitly rather than asserting an unreachable structural code.
* **`_terminal()` omitted `promoting`**, so terminal results had a different
  object shape from walk results. Fixed: terminal results are now shape-uniform
  (`status`, `verdict`, `promoting: False`, `failing_predicate`).

## Task 20 — PARTIAL, with one adjudication required

Executed under the owner's §7 authorization (PRE-LIVE only):

| Step | Result |
|---|---|
| A full suite green | **PASS** — 1028 passed, 0 failed |
| D local rebuild + re-sign | **PASS** — `scripts/stage-b-build-app.sh` with the approved identity |
| D signing identity | **MATCH** — `Apple Development: yiseri@gmail.com (67CW4SFWPM)` |
| D bundle identifier | **MATCH** — `org.centaurioun.video-intelligence-pipeline.gate0.stageb` |
| D `network.client` / `network.server` absent | **PASS** — zero occurrences in the signed entitlements |
| D rendered entitlement digest == baseline `c6e5d058…` | **FAIL — see below** |
| E app digest | `e175b8fb9e2319f3cadc18f6c98fac0658d97d59dd903abc44887bca9ab4fe9b` (sha256 over the sorted per-file digests of the signed bundle) |

### Task-20 Step D adjudication required — entitlement digest is not byte-stable

The rendered entitlement digest after the authorized rebuild is
`3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1`, versus the
plan's recorded baseline `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.

**It is not entitlement widening.** The rendered policy contains exactly
`com.apple.security.app-sandbox: true`, a read-only temporary-exception array,
and a read-write temporary-exception array for the run output root — no network
entitlement of any kind. The digest differs because the rendered plist embeds
**absolute environment-versioned path strings**:

```
/Users/yusuf/Repos/video-intelligence-pipeline-gate0/
/Users/yusuf/Repos/video-intelligence-pipeline-gate0/src/
/opt/homebrew/Cellar/mpg123/1.33.7/lib/
/opt/homebrew/Cellar/zstd/1.5.7_1/lib/
/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/output/
```

The Homebrew Cellar paths carry library **versions**; the baseline in the plan
was measured in an environment whose versions/paths differed.

The render is otherwise deterministic: re-rendering from the same discovery
input reproduces `3a2c93d0…` exactly (verified twice).

This is the same defect class as Finding B1 (a fixed baseline recorded over an
environment-dependent value), and it is **not** repairable by me without either
editing the recorded baseline (which would weaken the plan's frozen check) or
altering the entitlement policy (forbidden).

Per the owner's §9 instruction not to weaken a frozen requirement, I **stopped
before generating the target-safety artifact and the pre-live evidence package**,
and I am **not** claiming `STAGE_B_C2_V3_PRELIVE_CANDIDATE_READY_FOR_EXTERNAL_CERTIFICATION`.

**Adjudication requested:** whether Step D's "byte-for-byte" is satisfied by
semantic entitlement-policy identity (identical key set and values modulo
environment-versioned path strings, with the network entitlements provably
absent), or whether literal byte-identity is required — in which case Step D
fails technically in this environment and the disposition is
`GOAL_BLOCKED_TECHNICAL`.

No live v3 hostname/resolver/network probe was executed at any point.

### Task-20 Steps F–J — COMPLETE (round 11)

Executed under `PYTHONDONTWRITEBYTECODE=1` (the governed run's own setting), with
`__pycache__` cleared first: an earlier attempt reported `pycache_present: True`
merely because *importing* the scope modules re-created the bytecode the check
then flags. Under the governed setting it is `False`.

| Step | Result |
|---|---|
| F execution-source identity | `sha256:b58a4164905439c06804d929a7edf239dad753070386139598d3f38d8e03be67`; scope `stage-b-gate0-network-only-closure.v1`; **12 modules, zero unexpected**; `git_dirty_in_scope: False`; `pycache_present: False` |
| G prospective run-config bytes | `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/run-config.json` (1367 bytes); contains every `COMMON_REQUIRED_CONFIG_KEYS` ∪ `STAGE_A_ONLY_CONFIG_KEYS` member |
| H run-config digest | `4be51d783cc795537de9981e18bf337528f6e971616dcf808854547fb1096076` (sha256 of the exact file bytes) |
| I v3 target-safety artifact (offline) | digest `3393a38645f341b670868783b6a20a2bd3f9e7abbdf1f40af3a2ebae0642359a` |
| J `target_safety_state` | **`VALIDATED`** |

Support change: `generate_target_safety_artifact` now accepts `run_config_digest`
/ `run_config_path` so the artifact binds the **tracked run-config artifact's own
file digest** (Step H) rather than a canonical digest of the in-memory mapping —
which is what C15 compares against. Digest fields are normalized to the artifact
module's bare 64-hex convention at that boundary. Full suite still 1028 passed.

### Task-20 Step D clause 1 — FINAL DETERMINATION: not reproducible in this environment

The clause "rendered entitlement policy digest == baseline `c6e5d058…`
byte-for-byte" **cannot be satisfied here**, and this is now proven rather than
inferred. Three renders from the recorded discovery inputs:

```
with current tool roots       3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
with tool roots emptied       4d0d7d97ba367a417f92383ba5e55290d4d039830276465c33220cd5c65205a7
plan baseline                 c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
```

The render is deterministic for a given discovery input (verified by repetition),
but the digest is a function of **environment-versioned inputs**:
`tool_dependency_roots` = `['/opt/homebrew/Cellar/mpg123/1.33.7/lib',
'/opt/homebrew/Cellar/zstd/1.5.7_1/lib']` — Homebrew Cellar paths carrying
library VERSIONS — plus the output root. The baseline was rendered in an
environment whose versions/paths differed, so no render performed here can
reproduce those bytes.

**The policy itself is unchanged and provably narrower-free of network access.**
The rendered entitlement set is exactly:

```
com.apple.security.app-sandbox                                        = true
com.apple.security.temporary-exception.files.absolute-path.read-only  = [worktree, src, 2 Homebrew lib dirs]
com.apple.security.temporary-exception.files.absolute-path.read-write = [run output root]
```

`network.client` and `network.server` occur **zero** times. The signed identity
is the approved leaf and the bundle identifier is unchanged.

This is the **third** instance of the B1 defect class (a fixed baseline recorded
over an environment-dependent value: wall clock, recorded digests, and now
Homebrew-versioned paths).

**I have not weakened the check, not edited the baseline, and not altered the
entitlement policy.** Consequently the Step-M evidence-package commit was NOT
created, and `STAGE_B_C2_V3_PRELIVE_CANDIDATE_READY_FOR_EXTERNAL_CERTIFICATION`
is NOT claimed.

**Adjudication requested (unchanged from round 10, now with proof):** whether
Step D clause 1 is satisfied by semantic entitlement-policy identity — identical
key set and categories, network entitlements provably absent, approved identity
and bundle unchanged — with the digest difference recorded as an
environment-versioned value; or whether literal byte-identity is required, in
which case the disposition is `GOAL_BLOCKED_TECHNICAL`.

### Round 12 addendum — what Step D clause 1 actually tests

A detail captured in the round-11 build log but under-weighted in the report:
**before the authorized rebuild, the working-tree entitlements file DID hash to
the baseline.** The captured pre-rebuild value was exactly
`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.

Therefore Step D clause 1 is **not** a check that the baseline is unreachable; it
is a **re-render-invariance** check: "a fresh render must reproduce the recorded
bytes". It fails because `stage-b-build-app.sh` re-runs
`stage-b-discover-host.py`, whose `tool_dependency_roots` are re-derived from the
live Homebrew installation, and re-runs the renderer over that fresh discovery.

So the accurate statement is:

* the recorded baseline was genuine and matched the repository's rendered policy;
* the authorized rebuild replaced that file with a render of the **current**
  environment, whose Homebrew Cellar paths differ from the ones captured when
  the baseline was produced; and
* consequently no render performed now can reproduce the baseline bytes.

This sharpens the adjudication: the question is whether a Step-D check whose
inputs are re-derived from a mutable host environment is intended to assert
*byte* invariance or *policy* invariance. It cannot assert both here.

**Nothing in the policy was widened.** `app-sandbox: true`; two temporary-exception
arrays; `network.client` / `network.server` absent; approved signing leaf;
unchanged bundle identifier. On approval I will re-freeze the environment-current
rendered digest as the pre-live evidence value, explicitly recording the delta
from the plan's baseline and its cause, and complete Step M.

---

## OWNER RULING — Step D requires literal BYTE INVARIANCE; one bounded reproduction attempt

The owner ruled that Step D is **literal byte invariance**, not category-, key-set-
or semantic-level policy invariance. The baseline
`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` must not be
replaced with the environment-current digest, and the drift is a **build-input
reproducibility problem**, not permission for the policy to drift. One bounded
`systematic-debugging` pass (Steps A–D) was authorized, with no live probe, no
provider/model/dependency activity, and no entitlement widening.

### Step A — exact delta

The baseline plist **is no longer on disk**: the authorized rebuild re-ran
`stage-b-discover-host.py` and `stage-b-render-entitlements.py`, overwriting
`.stage-b-build/StageBSandboxRunner.entitlements`. Its pre-rebuild SHA-256 was
captured in the round-11 build log as exactly the baseline, so the recorded
digest is corroborated rather than merely asserted. A value-level diff against
the baseline is therefore not possible; the current plist contains
`app-sandbox: true`, a read-only array, and a read-write array, with no network key.

### Step B — search for the original renderer inputs

Searched, in the ruling's order of preference:

1. **Retained original `host-discovery.json`** — the **only** copy on disk is the
   overwritten current one (mtime Sep 15 20:23). No historical copy exists in
   either repository root or any worktree.
2. **A digest-bound historical run/configuration artifact** — **FOUND**:
   `.stage-b-build/stage-b-v2-run-config.json` (mtime Sep 14 01:27), the v2 run
   configuration. This is the one independently-evidenced input artifact.
3. **Tracked evidence** — `docs/gate0/macos-stage-b-c2-v2-receipt.md` and
   `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json`
   record the baseline **digest** and the entitlements **path**, but neither
   carries the plist bytes nor the discovery inputs.
4. `.stage-b-build/output/` retains **no** run artifacts.

### Step C — baseline path validity against current reality

| Path (from the retained v2 run-config) | Status |
|---|---|
| `/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python` | EXISTS |
| `/Users/yusuf/Repos/video-intelligence-pipeline/models/gate0-synthetic` | **MISSING** |
| `/opt/homebrew/bin/ffmpeg` | EXISTS |
| `/opt/homebrew/bin/ffprobe` | EXISTS |
| `.stage-b-build/synthetic` | EXISTS |
| `.stage-b-build/output/task9-live` | EXISTS |
| `/opt/homebrew/Cellar/mpg123/1.33.7/lib` | EXISTS |
| `/opt/homebrew/Cellar/zstd/1.5.7_1/lib` | EXISTS |

### Step D — re-render with the UNCHANGED renderer

`scripts/stage-b-render-entitlements.py` was **not modified**. Rendering the
reconstruction derived from the retained v2 run-config, in four
evidence-based variants:

```
V1 v2-config roots + v2 output root   7b3bd56b1340ceff162e8535fa3c4d52c618c552b245b33b65f98251853628b0
V2 v2-config roots + current output   cadcd77ad9fc28afdf1ce5b4ff4d45e310b0d3d2cb851a072e1d796ea2fd2393
V3 no ffmpeg/ffprobe + v2 output      42edb78d4984ded96b0d124de3b21d43cefbd0c98be2260472621a4729317880
V4 v2 roots, no tool roots, v2 out    72592d6ba28d199e191b3d772d6843e199d3f46bdc19b7800a3fdea93cfea2d6
BASELINE (target)                     c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
```

**None reproduces the baseline.** The renderer is deterministic per input, so the
divergence is entirely in the input set — and the input set that originally
produced the baseline was **not retained**.

I stopped there rather than continuing to enumerate combinations, because the
ruling forbids synthesizing inputs to hit the expected hash, and further search
would be exactly that.

### DETERMINATION — ruling §5 Case B

**`GOAL_BLOCKED_TECHNICAL`** / **`BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`**

The baseline digest is recorded and was corroborated by the pre-rebuild file, but
there is **no independently supported input set** from which the unchanged
renderer can reproduce those bytes: the original discovery was overwritten, the
sole retained configuration artifact yields three distinct non-matching digests
across plausible variants, the baseline plist bytes are not retained anywhere, and
one path the baseline plausibly bound (`models/gate0-synthetic`) no longer exists.

Per the ruling this is **not** Case A (no assertion is made that byte-identical
policy conflicts with the current dependency closure, and no stale path was
counted as usable), and **not** Case C (the renderer is deterministic and
unchanged, so no renderer defect is alleged). It is Case B: inputs not
reproducible.

The baseline was **not** replaced. No environment-current digest was recorded as
satisfying Step D. The Step-M package remains uncreated.

Everything needed to finish is ready: Steps F–J are done and `target_safety_state`
is `VALIDATED`. On approval I will create the Step-M package commit as the direct
child of the frozen substantive candidate and stop at the pre-live candidate
boundary.

The staged artifacts live at
`docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/` and are deliberately
**uncommitted**, because the plan forbids any commit between the substantive
candidate and the evidence-package commit.


**Owner authorization:** pre-live implementation scope of the revision-9 Gate-0
Stage-B C² v3 implementation plan, Tasks 1–20. Live v3 signed Stage-B probe is
**NOT** authorized.

**Controller base SHA:** `7de380f5b113182cd9f5bbbc7c85b67b365937a0`
(`controller/gate0/portfolio-v1`, equal to `origin/controller/gate0/portfolio-v1` at start)

**Approved plan:** `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`
blob `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f`, revision 9.

## Authority verified at start of run

| Item | Verified value | Result |
|---|---|---|
| Controller HEAD | `7de380f5b113182cd9f5bbbc7c85b67b365937a0` | MATCH |
| `origin/controller/gate0/portfolio-v1` | `7de380f5b113182cd9f5bbbc7c85b67b365937a0` | MATCH |
| Plan blob at HEAD | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | MATCH |
| Python | 3.11.9 (`.venv-gate0`) | MATCH |
| pytest | 8.3.3 | MATCH |
| Swift | 6.3.3 (arm64-apple-macosx26.0) | MATCH |
| Xcode | 26.6 (17F113) | MATCH |

## FINDING B1 — pre-existing time-rot baseline failure (NOT caused by this run)

**Severity: load-bearing for Task 19 Step 4 / Task 20 Steps A and N.**

The plan's measured baseline (plan line 43) records **`794 passed, 2 deselected`**
at commit `9a76dcd443156fa663c80b4b412ac8f4fea02da1`.

The observed baseline at the controller head is:

```
25 failed, 769 passed, 2 deselected in 5.52s
```

`9a76dcd` **is** an ancestor of HEAD, and every intervening commit is a
plan-documentation-only commit (`docs(gate0): revise the v3 implementation
plan to revision N`). No executable code changed. Therefore the 25 failures are
**not** a code regression on the controller branch.

### Root cause (reproduced and proven, not hypothesised)

Fixture target-safety artifacts carry a hard-coded validity window:

* `tests/gate0/conftest.py:63-64` — `NOW = 2026-09-13T12:00:00+00:00`,
  `EXPIRES = 2026-09-14T12:00:00+00:00`
* `tests/gate0/unit/test_macos_stage_b_v2_attribution_binding.py:62-63` — same pair

Current UTC wall clock at the time of this run: **`2026-09-15`**.

`src/gate0/feasibility/macos_stage_b_target_safety.py:375-379` derives `STALE`
when `current > expires`. The three failing modules invoke
`scripts/verify-stage-b-sandbox.py` **without** `--now`, so the verifier uses the
real clock and C15 derives `TARGET_SAFETY_STATE:STALE`.

Minimal decisive experiment (same receipt, same capture, only the clock differs):

```
CLI without --now                       -> rc=20, verdict=NEEDS_WORK, failing=C15,
                                           detail=TARGET_SAFETY_STATE:STALE
CLI with --now 2026-09-13T12:00:00+00:00 -> rc=0,  verdict=PASS
```

Failure distribution: `test_macos_stage_b_v2_attribution_binding.py` (23),
`test_macos_stage_b_v2_verdict.py` (1),
`test_macos_stage_b_v2_cross_version.py` (1).

### Why this cannot be repaired inside frozen authority

The artifact's `validity.max_window_seconds` cap is `86400`, so a hard-coded
fixture window is guaranteed to rot within 24 h of its `created_at`. The three
files that carry the constant are historical v1/v2 **fixtures and tests**, which
Global Constraint 3 freezes ("v1/v2 evaluators, constants, `$id`s, fixtures
**and tests** are frozen; never delete a historical test or fixture") and which
the owner prompt §11 repeats ("Do not change: historical fixtures; historical
tests").

**Action taken:** not repaired. Recorded as a pre-existing baseline deviation.
The v3 fixture surface authored by this run is made **rot-immune** by deriving
its validity window from the fixture's own pinned `now` instead of the wall
clock, so no new v3 oracle inherits this defect.

**Disposition required from owner:** a narrow ruling either (a) authorising a
3-constant refresh of the frozen expiry values, or (b) accepting a documented
deviation so that Task 19/20's "0 failures" criterion is replaced by
"0 failures excluding the 25 known pre-existing time-rot nodes".

### B1 — OWNER RULING (received) and RESOLUTION

The owner ruled: **do not** refresh or rewrite the frozen v1/v2 expiry constants
or historical fixtures/tests, and **do not** waive the 25 failures as an accepted
certification deviation. The condition is a **test-harness deterministic-time
defect**, and a test-only/non-historical correction was authorised using the
verifier's already-supported explicit `--now` mechanism.

**Resolution — `tests/gate0/conftest.py` deterministic-time seam.** All 25
failing nodes invoke `scripts/verify-stage-b-sandbox.py` through
`subprocess.run` without `--now`. The seam is an autouse harness fixture that
supplies `--now 2026-09-13T12:00:00+00:00` (the fixtures' own pinned `NOW`) when,
and only when, a subprocess targets that exact script and the caller did not
already choose an instant. It is narrow by construction: non-verifier subprocess
calls — including the v1 driver and every worker/probe child — pass through
verbatim.

Owner requirements, each met and evidenced:

| Requirement | Evidence |
|---|---|
| frozen v1/v2 fixture/test bytes unchanged | `git diff --name-only` shows neither `test_macos_stage_b_v2_attribution_binding.py`, `test_macos_stage_b_v2_verdict.py`, `test_macos_stage_b_v2_cross_version.py`, `test_macos_stage_b_v2_target_safety.py`, nor any `tests/gate0/fixtures/stage-b-v2/` file |
| production evaluator semantics unchanged | no `src/`, `scripts/` or `schemas/` change in the seam commit; `verify_v2_receipt(now=None)` still means wall clock |
| wall clock still derives `STALE` | `test_wall_clock_evaluation_of_the_expired_artifact_is_stale` — real `subprocess.run`, rc 20, `C15` = `TARGET_SAFETY_STATE:STALE` |
| pinned replay derives the original PASS | `test_pinned_replay_restores_the_original_pass` — rc 0, `verdict == PASS` |
| both behaviours have regression evidence | `tests/gate0/unit/test_stage_b_historical_time_replay.py` (4 nodes, all passing) |
| conftest change is additive only | `git diff <base> -- tests/gate0/conftest.py \| grep -E "^-"` is empty |
| Task 19/20 keep a real zero-failure criterion | full suite is `815 passed, 2 deselected`, **0 failed** — "zero failures" is not redefined |

The anti-masking guard is deliberate: the STALE oracle fails if anyone ever
neuters the validity check instead of pinning the evaluation instant.

## FINDING B2 — defects inside the approved revision-9 plan text

Revision 9 is owner-approved and is being executed as the governing authority.
Three defects in its literal text were found during Tasks 1–2. Each is resolved
**against the plan's own oracle** (Task 18 Step 4: "Never weaken an oracle"),
never by weakening a test, and each is recorded here as a bounded correction.

### B2-1 — `test_v3_forbids_producer_c4_observed_and_boundary` targets a nonexistent path

Plan Task 2 Step 1 writes `r["child_inheritance"][key] = ...` at the **receipt**
top level. The v3 envelope carries C4 primitives only at
`worker_receipt.child_inheritance` (see the plan's own `make_v3_receipt`), so the
literal test raises `KeyError` — a test-setup error, which R9-9 states is **not**
valid RED. **Resolution:** the oracle now mutates
`r["worker_receipt"]["child_inheritance"]` and keeps the identical expected code
`FORBIDDEN_DERIVED_FIELD:child_inheritance:<key>`. Strengthening, not weakening.

### B2-2 — the Task-2 body omits the filesystem derived-field ban its own oracle requires

`test_v3_forbids_producer_filesystem_outcome` requires
`FORBIDDEN_DERIVED_FIELD:filesystem:outcome`. The plan's `_reject_derived_fields_v3`
*excludes* `outcome` when `where == "filesystem"`, and `_validate_v3_filesystem`
would instead raise `UNKNOWN_FIELD:filesystem:outcome`, which does not match the
oracle. **Resolution:** `_validate_v3_filesystem` now rejects
`V3_FORBIDDEN_FILESYSTEM_FIELDS = {"outcome", "closure_state"}` with the
`FORBIDDEN_DERIVED_FIELD:filesystem:<key>` code before the generic unknown-field
check. Additionally `C4_PID_FIELDS` now rejects non-positive PIDs and `bool`
(so `True` is never admitted as a PID), which R4-2 requires and the plan states
prose-only.

### B2-3 — `ALLOWED_ENVIRONMENT_KEYS_V2` does not exist in the repository

Plan Task 1 Step 3 presents the environment rule sets as additive to an existing
`ALLOWED_ENVIRONMENT_KEYS_V2`. That symbol existed nowhere in the tree (nor any
`ENVIRONMENT_ALLOWLIST*`). **Resolution:** the constant is introduced with the
plan's exact 15-key body; the v3 rule set is derived from it and the v2 constant
is left unmutated, so the `test_v3_rule_sets_do_not_mutate_the_v2_allowlist`
oracle holds as written.

### B2-4 — Task 3 and Task 4 are **not** path-disjoint from each other

Prompt §7 states Tasks 3 and 4 "may exploit disjoint Swift/source-identity
ownership where safe". The plan's own File map contradicts this: Task 3 owns
`macos/stage_b/Sources/StageBSandboxRunner/ChildLauncher.swift` (S16) and Task 4
also lists S16 as a modify target. Tasks 4 and 5 additionally share
`src/gate0/feasibility/macos_stage_b_worker.py` (S5). **Resolution:** Task 4 is
serialized behind Task 3 (Swift) and Task 5 (worker); Task 3 || Task 5 is the
only genuinely disjoint concurrency available on the early spine.

## Model-policy ruling (owner) — concurrency limitation, not a blocker

`AGENTS.md` rule 21 and `docs/architecture/SUBAGENT_LANE_PROTOCOL.md` §2 require
every delegated child to have a **verified effective** model of `gpt-5.6-luna`
with reasoning effort `medium`.

This session runs on the DeepSeek Harness. The supported runtime surface
(`~/.dsh/settings.yaml` → `agent-default-model`) resolves the effective child
model to **`deepseek-flash` with reasoning effort `high`**, and the harness's
`subagent` tool exposes **no** `provider` / `model` / `reasoning_effort`
override. There is therefore **no supported surface that positively verifies an
effective child model of `gpt-5.6-luna` / `medium`**, and no Luna Medium lane can
be established.

**Owner ruling:** prompt §7 does **not** override rule 21. Because Luna Medium is
unverifiable, **no child lanes are spawned** — not DeepSeek Flash, not any
unknown-model child. Implementation proceeds **in-root**, preserving every TDD,
verification and evidence requirement.

**Recorded consequence:** this is a **concurrency limitation**, not a blocker to
Tasks 3–20. It has one substantive effect on the owner prompt's orchestration
model that must be visible at certification:

* The prompt's `CONTROLLER → SCHEDULER → OWNERSHIP MANAGER → INTEGRATOR →
  VERIFIER` topology and its ~8–16 concurrent lanes **cannot be instantiated** in
  this session.
* Consequently **no writer task in this run can receive independent child
  review** as prompt §15 requires ("Every meaningful writer task receives fresh
  review before root integration"), and no independent certifier lanes can be
  spawned for prompt §20 / plan Task 20 Step N.
* Tasks integrated in-root are therefore **provisional** pending either a
  harness that can verify Luna Medium, or an owner-authorised alternative
  review/certification surface.

### B2-5 … B2-11 — further revision-9 defects found in Tasks 3–4

Each is resolved against the plan's own oracle or its stated intent, never by
weakening an oracle.

**B2-5 — Task 3's Swift test snippets are not discoverable.** The plan writes the
new oracles as file-scope free `func testX()`. XCTest discovers only methods on
an `XCTestCase` subclass, so the literal snippets would collect zero cases.
**Resolution:** every new oracle is a method inside `RunnerConfigTests` /
`LifecycleTests`; the bodies are the plan's, unchanged.

**B2-6 — Task 4's stated GREEN is unreachable before Task 5.** Task 4 Step 4
requires `7 passed`, but its own oracle
`test_network_only_worker_path_does_not_load_stage_a` asserts that importing the
worker does not load `macos_stage_a` — which is Task 5's change ("Delete the
module-level Stage-A import"). **Resolution:** the minimal lazy-import step was
applied as part of Task 4 (remove the module-level import, add
`_stage_a_runner()` and `MAIN_IMPORT_PROBE()`, point `run_worker` at the lazy
resolver). v2 `run_worker` behaviour is byte-identical; Task 5 completes the
mode-sensitivity around it.

**B2-7 — `SANDBOX_KNOWN_MODULES` omits S2.** The plan's Task-1 enumeration does
not list `gate0.feasibility.macos_stage_b_v3_schema`, although S2 is a governed
v3 source file. A clean network-only identity would therefore report it as an
`UNEXPECTED_MODULE`. **Resolution:** added to `SANDBOX_KNOWN_MODULES`.

**B2-8 — the real isolation blocker is the *package* import, not the worker's.**
The plan's "Repository reality" section blames only
`macos_stage_b_worker.py:28`. Measured, `src/gate0/feasibility/__init__.py` did
`from .macos_stage_a import compare_stage_a_receipts, run_stage_a`, so **any**
`gate0.feasibility.*` import dragged in the whole Stage-A closure
(`gate0.adapters.*`, `gate0.inventory`, `gate0.policy`). Removing only the
worker import cannot achieve network-only isolation. **Resolution:** the package
re-exports are now lazy via PEP 562 `__getattr__`; no consumer used the eager
form (verified by repository-wide search). Without this, Task 5's isolation goal
is unachievable.

**B2-9 — `gate0.contracts` is a PEP 420 namespace package.** It has no
`__init__.py` and therefore no `__file__`, so the plan's `compute_source_identity`
pseudocode (`raise SOURCE_MODULE_UNLOADED` when `__file__` is falsy) cannot
resolve a module the plan itself places in `SANDBOX_KNOWN_MODULES`.
**Resolution:** a namespace package is recorded by its package directory plus a
tree digest, never skipped and never fabricated as a file.

**B2-10 — existing worker oracles patch a symbol the plan removes.** Five sites
in `tests/gate0/unit/test_macos_stage_b_worker.py` monkeypatch
`worker.run_stage_a`. Task 5 Step 5 explicitly authorises "the single deliberate
update" of this file. **Resolution:** the five sites now patch
`worker._stage_a_runner`; no historical test was deleted and all 18 nodes pass.

**B2-11 — `ChildLauncherTests.swift` is absent from the plan's file map** yet
constructs a `RunnerConfig` payload, so the newly required `execution_mode` broke
it. **Resolution:** the key was added to its synthetic config; the test's
assertions are unchanged.

## Task ledger

| Task | State | Base SHA | Candidate SHA | Verification |
|---|---|---|---|---|
| 1 v3 vocabulary/schema/scaffolding | **DONE** | `7de380f5` | `de9085b4` | RED product-symbol ImportError; GREEN 8 passed; no v1/v2 constant deleted |
| 2 v3 receipt validator | **DONE** | `de9085b4` | `a8ab9bb` | RED ImportError; GREEN 9 passed; 61-test focused regression PASS |
| — B1 deterministic-time seam | **DONE** | `a8ab9bb` | `8634264` | 4 dual-behaviour proofs; full suite 0 failed |
| 3 Swift Mode A + census ingest | **DONE** | `8634264` | `fe3a646` | Swift RED compile-failure on planned-absent interfaces; Swift 17/0 (RunnerConfig 4→8, Lifecycle 3→7); parity 3 passed |
| 4 execution/verifier source identity | **DONE** | `fe3a646` | `05202c9` | RED module-absent; GREEN 7 passed; worker regression 18 passed |
| 5 worker v3 lazy Stage-A isolation | **DONE** | `05202c9` | `5766a5c` | RED module-absent for census, then behavioural; `--collect-only` = **29** (18 worker + 11 census); GREEN 29 passed; v2 regression 18 passed; full suite 0 failed |
| 6 certification dispatcher | **DONE** | `5766a5c` | `6be5c45` | RED argparse rc=2 (`--certification-surface` unrecognized); GREEN 4 passed; full suite 0 failed |
| 7–14 v3 predicates (single writer) | **ALL DONE** | `6be5c45` | — | S4; GREEN 11/11/14/10/19/8/15/12 |
| ↳ Task 7 worker integrity + five-row binding | **DONE** | `6be5c45` | `2a7bb77` | RED ImportError `predicate_worker_integrity`; GREEN 11 passed |
| ↳ Task 8 C4 lineage from primitives + OS evidence | **DONE** | `2a7bb77` | `81f85c9` | GREEN 11 passed; producer `observed`/`boundary` proven never consulted (RED not separately captured — see note) |
| ↳ Task 9 outer lifecycle closure | **DONE** | `2a7bb77` | `81f85c9` | RED ImportError `predicate_lifecycle`; GREEN 14 passed; full suite 0 failed |
| ↳ Task 10 typed filesystem / C16 | **DONE** | `81f85c9` | `42d64a9` | RED ImportError `predicate_filesystem_c16`; GREEN 10 passed |
| ↳ Task 11 prohibited-action closure | **DONE** | `81f85c9` | `42d64a9` | RED ImportError `predicate_prohibited_actions`; GREEN 19 passed; `io_spy` proves closure opens no file and creates no socket |
| ↳ Task 12 environment C5/C6/C7 | **DONE** | `42d64a9` | `eb20cda` | RED ImportError `predicate_environment`; GREEN 8 passed |
| ↳ Task 13 Stage-A provenance | **DONE** | `42d64a9` | `eb20cda` | RED ImportError `predicate_stage_a`; GREEN 15 passed (10 fabricated-observation keys) |
| ↳ Task 14 source identity + verifier identity | **DONE** | `42d64a9` | `eb20cda` | RED ImportError `build_verifier_identity`; GREEN 12 passed |
| 15 v3 verdict + terminal sweep | **PARTIAL (fail-closed)** | `eb20cda` | `7499fd4` | RED `ImportError: V3_PREDICATE_ORDER`; GREEN 15 passed; clean envelope returns NEEDS_WORK, never PASS — see B2-22 |
| 16 assembler/controller/target-safety/run-evidence | **DONE** | `7499fd4` | `e317bf9` | RED ImportError `assemble_stage_b_v3_receipt`; GREEN 3 passed; full suite 0 failed; no v2 target-safety regression |
| 17 v3 repeatability | **DONE** | `e317bf9` | `e9d4f78` | RED ImportError `compare_stage_b_v3_receipts`; GREEN 7 passed; full suite 0 failed |
| 18 falsifier sensitivity suite (25/39) | PLANNED | — | — | depends on 15 |
| 19 legacy freeze | **DONE** | `e9d4f78` | `215f06e` | GREEN 4 passed; mutation check proved the byte-preservation guard is live. Landed BEFORE Task 18 (which is blocked by B2-22); Task 19 has no dependency on the pending predicates |
| 20 pre-live freeze/build/evidence/certify | PLANNED | — | — | depends on 19; STOP at live boundary |

### Full-suite trajectory

| Point | Python | Swift |
|---|---|---|
| controller head `7de380f5` (pre-run) | `25 failed, 769 passed, 2 deselected` | 9 tests |
| after Task 1 `de9085b4` | `25 failed, 777 passed` | — |
| after Task 2 `a8ab9bb` | `25 failed, 786 passed` | — |
| after the B1 seam `8634264` | `815 passed, 0 failed` | — |
| after Task 3 `fe3a646` | `818 passed, 0 failed` | **17 tests, 0 failures** |
| after Task 4 `05202c9` | `825 passed, 0 failed` | 17 tests, 0 failures |
| after Task 5 `5766a5c` | **`854 passed, 0 failed`** | 17 tests, 0 failures |
| after Task 6 `6be5c45` | **`858 passed, 0 failed`** | 17 tests, 0 failures |
| after Task 7 `2a7bb77` | **`869 passed, 0 failed`** | 17 tests, 0 failures |
| after Tasks 8–9 `81f85c9` | **`894 passed, 0 failed`** | 17 tests, 0 failures |
| after Tasks 10–11 `42d64a9` | **`923 passed, 0 failed`** | 17 tests, 0 failures |
| after Tasks 12–14 `eb20cda` | **`958 passed, 0 failed`** | 17 tests, 0 failures |
| after Task 15 `7499fd4` | **`973 passed, 0 failed`** | 17 tests, 0 failures |
| after Task 16 `e317bf9` | **`976 passed, 0 failed`** | 17 tests, 0 failures |
| after Task 17 `e9d4f78` | **`983 passed, 0 failed`** | 17 tests, 0 failures |
| after Task 19 + B2-22 narrowing `215f06e` | **`987 passed, 0 failed`** | 17 tests, 0 failures |

Task 19/20's "0 failures" criterion is met by a genuine zero-failure suite.

### B2-22 NARROWED — C2_C3 and C8_C11 are envelope-agnostic and now wired

Re-reading the v2 engine showed the earlier B2-22 assessment was too pessimistic:

* `_predicate_c2_c3` reads **only** `receipt["entitlements"]` and checks
  `network_client`/`network_server` are `False`. The v3 envelope carries that
  object verbatim, so the v2 predicate applies unchanged.
* `_predicate_c8_c11` reads **only** the four generic rows'
  `connected` / `transmitted_bytes` / `os_permission_denied`. The real worker's
  `_v2_generic_row` emits all three, so it also applies unchanged.

`derive_stage_b_v3_verdict` therefore calls the v2 engine's `_predicate_c2_c3`
and `_predicate_c8_c11` **directly**, and the redundant fail-closed wrappers were
deleted. Both now report `SATISFIED` on a clean v3 envelope, and the walk blocks
at **C13** instead of C2_C3.

**The fail-closed set is now C13, C15, C12** (three predicates, not five). The
permanent guard oracle was updated accordingly. C13/C15/C12 remain genuinely
undefined for v3: they need an OS-evidence / target-safety / C12 linkage that no
task body specifies. The owner decision is therefore smaller than first
reported, but still needed for Tasks 18 and 20.

### B2-22 FINAL DETERMINATION (round 10) — plan-internal contradiction, proven

Three independent lines of evidence now establish that C13/C15/C12 are a
**contradiction inside the approved plan**, not an implementation oversight:

1. **S4's own scope says eight predicates.** Plan line 90: *"S4 |
   `src/gate0/feasibility/macos_stage_b_v3_predicates.py` | The eight v3
   predicates."* Tasks 7–14 create exactly eight. C13/C15/C12 are therefore
   excluded from the module the walk calls them from.
2. **The plan names them only at the call sites.** A whole-plan search finds
   `C13`/`C15`/`C12` at lines 1432 (the order tuple), 1534–1536 (the walk's
   lambdas) and 1543 (the ordered list). **No task body defines them.**
3. **They cannot be reused from the v2 engine.** Measured against a v3-shaped
   envelope with a conforming four-generic-row denial set:

   ```
   C13 closure : NOT_OBSERVED     (v3 rows carry no os_evidence_ref / attribution_window)
   C15 state   : NOT_OBSERVED     (v3 envelope carries no target_literal / run_config_digest)
   C12 eligible: False            (observed_stage NOT_OBSERVED)
   ```

   The C-group predicates are only reusable where they are envelope-agnostic;
   C2_C3 and C8_C11 are, C13/C15/C12 are not.

**Consequence:** the v3 walk **cannot reach PASS**, and Tasks 18 and 20 — which
the plan's ordering places after Task 15 — cannot be completed as written. This
condition has now persisted for **four consecutive goal rounds** (7, 8, 9, 10).

**Required owner decision (bounded):** authorise, or decline, the definition of
three v3 predicate bodies requiring these envelope additions:

* **C15** — a `target_literal` and a `run_config_digest` on the v3 envelope (or a
  supplied run-evidence binding), then `derive_target_safety_state(...)` with
  `receipt_schema_version = "stage-b-app-sandbox.v3"`, requiring `VALIDATED`.
* **C13** — a v3 network-authorization closure derived from the hostname row's
  denial plus the retained OS record already keyed by `probe_child_pid`
  (the evidence the Task-8 C4 predicate uses).
* **C12** — a v3 C12 eligibility derivation over that same closure and the
  target-safety state.

Until that ruling, the correct state is a fail-closed walk: no producer can
obtain a false v3 certification.

### B2-26 — `make_v3_receipt` rows omitted a primitive the real worker emits

The fixture's probe rows carried only
`probe_execution_id, process_identity, attempted, connected, transmitted_bytes,
denied_stage`. The real worker's rows additionally carry `os_permission_denied`,
`attempted_bytes` and `errno_observed` (via `_v2_generic_row`). Because
`_predicate_c8_c11` reads `os_permission_denied`, the fixture made that predicate
**unsatisfiable on an otherwise clean envelope** — it would have reported
`NOT_OBSERVED` forever and been misdiagnosed as a plan gap. The rows now mirror
the real worker's output.

### Methodology correction — stale bytecode invalidated a mutation check

The Task 19 mutation check first appeared to show the guard stuck failing after
restore. The source and fixtures were provably correct: a **stale
`__pycache__/*.pyc` compiled from the mutated source** was being reused, because
restoring the file with `cp` produced a timestamp Python accepted as current.
Clearing `tests/**/__pycache__` resolved it and the guard passed. Recorded
because mutation-check methodology that ignores bytecode caching can produce a
false "guard is broken" conclusion — and, worse, could mask a real one.

### B2-25 — the Task-17 source-identity oracle was vacuous

The plan's `test_source_identity_divergence_is_a_mismatch` writes
`git_commit_sha = "0" * 40`, but `make_v3_receipt` **already** records
`"git_commit_sha": "0" * 40`. The mutation is therefore a no-op and the node
passed even with a completely normalized projection — it exercised nothing.
**Resolution:** the oracle now diverges to `"1" * 40`, so the node genuinely
asserts that a source-identity difference is a repeatability mismatch.

### B2-24 — two Task-16 symbols exist in no task body or module

`generate_target_safety_artifact` and `write_run_evidence` are called by the
Task-16 oracle but defined by **no** task body, and neither existed anywhere in
the tree. S12 (`scripts/target-safety-validate.py`) is listed as a modify target
but the plan never says which module owns the generator. **Resolution:**
`generate_target_safety_artifact` is implemented in S9
(`macos_stage_b_target_safety.py`), next to the artifact validator it must
satisfy, and `write_run_evidence` in S11
(`scripts/stage-b-signed-controller.py`), the run-evidence producer. S12's CLI
remains available to wrap the generator; no claim is made that S12 was modified.

Note also that the v3 assembler deliberately does **not** carry over the v2
synthesis `lifecycle.setdefault("no_orphaned_children", True)`: deriving an
orphan conclusion is the verifier's job, and the oracle asserts the key is
absent.

### B2-22 — Task 15 composes nine predicates that no task body defines (LOAD-BEARING)

Task 15's `derive_stage_b_v3_verdict` references sixteen predicates, but Tasks
7–14 define only seven of them (`worker_integrity`, `source_identity`,
`c4_lineage`, `lifecycle`, `C5_C6_C7`, `C16`, `prohibited_actions`). No task body
in revision 9 defines a **v3** body for:

`schema_version`, `required_fields`, `worker_namespace`, `C2_C3`, `C8_C11`,
`C13`, `C15`, `C12`, `repeatability`.

The v2 engine does carry private `_predicate_c2_c3` / `_c8_c11` / `_c13` /
`_c15` / `_c12` helpers, but they evaluate **v2-shaped** fields (`model`,
`ffmpeg`, `runtime_identity`, `scope`, …) that a v3 envelope does not carry, so
delegating to them would report FAILED for every v3 receipt.

**Resolution taken (fail-closed, no fabrication):**

* `schema_version`, `required_fields`, `worker_namespace` are fully implemented —
  they are structural and unambiguous.
* `C2_C3`, `C8_C11`, `C13`, `C15`, `C12` are **FAIL-CLOSED** as
  `NOT_OBSERVED` / `V3_SCIENTIFIC_PREDICATE_PENDING:<name>`.
* `repeatability` requires the v3 repeatability identity surface (full two-receipt
  comparison is Task 17).
* Task 13's `predicate_stage_a` has **no slot in the governed 16-tuple**, so as
  written it would never execute in the v3 walk. It is evaluated as a documented
  **additional** structural member reported as `stage_a`.

**Consequence, stated plainly:** the v3 walk **cannot reach PASS**. A clean
envelope returns `NEEDS_WORK` at `C2_C3`. This is the safe direction — no
producer can obtain a false v3 certification — and it is pinned by a permanent
guard oracle,
`test_the_v3_walk_cannot_pass_while_a_scientific_predicate_is_pending`, which
also asserts the walk's laziness (no later predicate runs). **Tasks 18 and 20
cannot be completed until those five predicates are genuinely implemented**, and
that requires an owner decision on scope, because the bodies do not exist in the
approved plan.

### B2-23 — `full_v3_evidence` names a fixture that does not exist

The plan's Task-1 scaffolding gives
`full_v3_evidence(make_target_safety_artifact, ...)`. The repository's fixture is
named `target_safety_artifact` (it returns the `make_target_safety_artifact`
factory), so the literal scaffolding raises `fixture 'make_target_safety_artifact'
not found` and every Task-15 node errors at setup. **Resolution:** the fixture
dependency is `target_safety_artifact` and it is called to build the artifact.

### B2-21 — the executed-source aggregate digest was an underivable placeholder

`make_v3_receipt` recorded `execution_source_identity.source_digest =
"sha256:" + "0" * 64`. Task 14 requires the verifier to **recompute** the
aggregate digest, so no envelope could satisfy the check and the clean
source-identity oracle was unsatisfiable as scaffolded. This is the **third**
instance of the identical defect class (B2-19 attestation digest, B2-20 raw
evidence digest). **Resolution:** the fixture's digest is now produced by
`source_identity_digest(source)`, the same function the predicate uses.

**Pattern for certifiers:** every "recorded digest" the plan scaffolded with a
placeholder has so far been a defect. Any remaining such field should be assumed
defective until a recomputation oracle has actually been executed against it.

### Oracle correction during Task 14 (not a weakening)

The first Task-14 run produced `EXECUTION_SOURCE_IDENTITY_MISMATCH` for the
DIRTY, UNEXPECTED_MODULE and STALE_BYTECODE nodes, because each mutation changed
only the ``before`` map and the before/after drift check fired first. Those three
properties describe a *consistently recorded* envelope, so the oracle now applies
them to **both** maps via ``_set_both``. The distinct failure codes are still
asserted; no denial was removed and no expected code was relaxed.

### B2-20 — the C16 raw-evidence digest was an underivable constant

`make_v3_receipt` recorded `filesystem.operations[0].raw_evidence_digest =
"c" * 64`. Task 10 requires the verifier to **recompute** the digest from the
retained raw bytes, so no payload could satisfy the check and the clean C16
oracle was unsatisfiable as scaffolded — the same defect class as B2-19.
**Resolution:** the recorded digest is derived from the retained raw bytes the
worker's `_raw_evidence` would write, making the recomputation genuinely
testable including the mismatch denial.

### B2-19 — `attestation_digest` was an underivable constant

`make_v3_receipt` recorded `lifecycle.attestation_digest = "f" * 64`. Task 9
requires the verifier to **recompute** the attestation digest, so no attestation
fixture could ever satisfy that check and the clean-lifecycle oracle was
unsatisfiable as scaffolded. **Resolution:** the fixture's recorded digest is now
produced by `canonical_digest(ATTESTATION)` — the same canonical serialization
the predicate uses — so the binding is genuinely testable, including the forged
digest denial.

### Process deviation (recorded, not hidden)

**Task 8's RED was not captured before implementation.** The predicate name did
not exist, so collection would have raised a product-symbol `ImportError`, and
all 11 nodes pass — but I implemented and then ran the suite rather than
recording RED first, which is a departure from the TDD discipline the prompt
requires. It is recorded here rather than glossed. Explicit `--collect-only`
plus RED capture was re-established for Task 9 and is required for Tasks 10–20.

### B2-18 — `make_v3_receipt` aliased one row map into both envelopes

The plan's normative `make_v3_receipt` places the **same** `rows` dict object at
`receipt["network"]["probes"]` *and* `worker_receipt["network"]["probes"]`.
Mutating an outer row therefore also mutated the worker row, so outer↔worker
divergence — the exact condition the Task 7 predicate exists to detect — was
**unrepresentable**, and `test_worker_integrity_denials[NETWORK_ROW_BINDING_*]`
could never fail. **Resolution:** the worker envelope now receives
`copy.deepcopy(rows)`, matching reality (the worker writes its own receipt and
the outer envelope assembles independently). Equality for clean envelopes is
preserved, so every other consumer is unaffected.

### B2-17 — Task 6's literal pseudocode cannot emit its own required payload

Two defects in the Task-6 body:

1. It calls `verify_v3_receipt(...)`, which **no task body defines**. The ordered
   walk that decides PASS is Tasks 7–16, which the dependency graph places
   *after* Task 6. **Resolution:** `verify_v3_receipt` is defined at the
   dispatcher as a structural surface that **fails closed**
   (`NEEDS_WORK` / `promoting: False` / `V3_CERTIFICATION_WALK_NOT_YET_WIRED`)
   until Tasks 15–16 wire the real derivation. It can never manufacture a PASS.
2. Its V1 branch reads `local.get("status")` from a successful
   `verify_receipt(...)`. On the shipped v1 fixture that call actually raises
   `FILESYSTEM_DENIAL_NOT_OS_BOUNDARY`, so the literal pseudocode emits **no**
   JSON payload and the oracle fails on `json.loads`. **Resolution:** both
   historical wrappers are defensive — they always emit the `NON_PROMOTING`
   payload, recording `LOCAL_EVALUATION_FAILED:<code>` as the local outcome when
   the version-local evaluator rejects the envelope. The security-relevant
   property (a legacy receipt never promotes) holds unconditionally.

### B2-12 … B2-16 — Task 5 defects and harness corrections

**B2-12 — the plan's census fake references an attribute it never defines.**
`FakeProcListchildpids.__call__` consults `self.full_pids`, which `__init__`
never sets, so the literal fake raises `AttributeError` on every successful path.
The `always_full_pids` branch already returns early, so the reference was dead
leftover state. **Resolution:** removed; `fill_until_pids` and `always_full_pids`
remain deliberately distinct (R9-1 preserved).

**B2-13 — the v3 dedicated-attempt seam cannot reuse the v2 function name.** The
v2 `_run_dedicated_hostname_attempt` stamps a target-safety reference and derives
`denied_stage` from the child, whereas v3 must carry `asserted_stage` verbatim.
Overloading the name would silently change v2 behaviour. **Resolution:** a
distinct `_run_dedicated_hostname_attempt_v3` seam; v2 is untouched.

**B2-14 — the plan's `run_worker` shape contradicts its own v2 regression
requirement.** The body reads `cfg["execution_mode"]` unconditionally and emits
`WORKER_SCHEMA_VERSION_V3`, yet Task 5 Step 5 requires
`test_macos_stage_b_worker.py` to pass with only a single deliberate update and
Global Constraint 3 forbids rewriting historical v2 tests. **Resolution:**
`run_worker` dispatches on the presence of `execution_mode` — absent means a
historical v2 invocation taking `_run_worker_v2` byte-for-byte, present means v3.
All 18 historical v2 worker nodes pass unchanged.

**B2-15 — the source identity cannot run under the mandatory Popen trap.** The
real `compute_source_identity` shells out to `git`, and R9-4/R9-5's autouse trap
replaces `subprocess.Popen`, so every worker v3 node would abort. **Resolution:**
the worker harness doubles `compute_source_identity`; its real behaviour has its
own Task-4 oracles. The trap is kept exactly as the plan specifies.

**B2-16 — a plain `from … import` defeats the module-isolation oracle.**
`from gate0.feasibility import macos_stage_a` can be satisfied from the parent
package's cached attribute and then never re-registers the submodule in
`sys.modules`. This made `test_stage_a_mode_still_performs_stage_a` pass in
isolation and fail in the full suite. **Resolution:** the Stage-A double uses
`importlib.import_module`, which always consults and populates `sys.modules`.


## Workspace-verifier baseline (Task 20 Step N pre-validation)

`bash scripts/verify-workspace.sh` at `8634264` exits 1 with **exactly** the three
historical `FAIL` lines the plan records at line 44, and no others:

```
FAIL  local branch is not main
FAIL  reference-pack source/map integrity check failed
FAIL  prototype .env.local is absent or not ignored
PASS  high-confidence secret scan has no tracked-file matches
```

This confirms the plan's Task-20 Step N expectation ("exactly the three recorded
FAIL lines and no others, plus `PASS high-confidence secret scan`") is accurate
at the controller head, and that Tasks 1–2 plus the B1 seam introduced **no new**
workspace-verifier failure.

## Not-yet-executed (unchanged authority)

`LIVE_V3_PROBE = NOT_EXECUTED`; `C12 = NOT_OBSERVED`; real App-Sandbox
lifecycle/census feasibility = `NOT_OBSERVED`; Stage B = `NEEDS_WORK`;
Gate-0 maturity = `M3_SYNTHETIC_READY`; no gate promotion; no provider/cloud,
model, dependency, MPS/CUDA, protected-media or Issue #17 activity.

