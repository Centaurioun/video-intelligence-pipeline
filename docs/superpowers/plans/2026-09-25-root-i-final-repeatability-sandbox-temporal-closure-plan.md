# Root I Final Repeatability / Sandbox / Temporal Closure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close Root I's final load-bearing software gaps by replacing same-record repeatability with independently produced repeat observations, binding production sandbox identity to canonical validated config plus host observation, and detecting cross-window/global presentation-order regressions with the frozen temporal vocabulary.

**Architecture:** Keep the immutable `REPORTED` run as predecessor authority. A repeat execution creates a distinct attempt observation through a mode-specific executor boundary; comparison consumes the predecessor baseline and the independently produced observation, never two reads of the same manifest. Production CLI has no synthetic success bypass: if no authorized repeat executor or configured sandbox binary is observable it fails closed. Temporal sampling computes one exact rational whole-sequence monotonicity fact and projects strict decreases through existing `NON_MONOTONE/FAILED` semantics.

**Tech Stack:** Python stdlib, dataclasses, pathlib, existing Gate-0 canonical JSON/digest helpers, pytest, existing Gate-0 schemas/verifier. No new dependency, provider, model, media, or network activity.

**Spec:** `docs/superpowers/specs/2026-09-25-root-i-repeatability-sandbox-temporal-final-closure-design.md` (blob `92302098a6dd2b7adce81fe7d278d1b0a89d1e40`)

## Global Constraints

- Authorized continuation must start from Root-I remote head `ca1666b21614589ef8d50a07418489490bf201b2`.
- Canonical main must remain `72c71b7474968fa2dc88ecf9145489226a4cc986`.
- No provider calls, model downloads, protected/archive media, signed/live Stage-B probe, Gate promotion, production deployment, or canonical-main mutation.
- Exact temporal authority remains source-native PTS/timebase evidence; never derive VFR edit/frame identity from seconds × nominal FPS.
- Evidence classes remain exactly `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` is not an assertion-level evidence class.
- Production sandbox identity authority is schema-validated Gate-0 config plus host observation of the configured binaries.
- `MEASURED EQUAL` requires distinct predecessor and repeat-attempt provenance; same-file/same-attempt self-comparison is prohibited.
- Global temporal strict decrease uses existing `NON_MONOTONE/FAILED`; no new status enum.
- Use TDD for every behavior change, systematic-debugging for unexpected failures, fresh non-author falsification before terminal claim, and verification-before-completion.
- One active writer at a time for any shared Root-I path, especially `src/gate0/cli.py`.

## File Structure

- Modify `src/gate0/repeat.py` — canonical repeat projection, immutable repeat-observation type, provenance-distinct comparison preconditions.
- Modify `src/gate0/stages/report.py` — sealed measured outcome must carry/validate predecessor and observation provenance identities.
- Modify `src/gate0/cli.py` — repeat-executor boundary, production fail-closed behavior, repeat attempt persistence, canonical config loading at preflight.
- Modify `src/gate0/config.py` only if a narrow helper is needed to expose already-validated sandbox data without duplicating schema validation.
- Modify `src/gate0/temporal.py` — exact global monotonicity helper and fail-closed projection.
- Modify `scripts/verify-gate0.py` only for checks that exercise the new repeat provenance/global monotonicity contracts.
- Modify `tests/gate0/integration/test_repeat_measured.py` — provenance-distinct repeat comparison and decision-boundary tests.
- Modify `tests/gate0/integration/test_cli_repeatability.py` — production CLI fail-closed without executor, injected synthetic executor behavior, idempotency and mutation attacks.
- Modify `tests/gate0/unit/test_sandbox_path_binding.py` and existing CLI preflight integration tests — canonical config boundary and no production synthetic bypass.
- Modify `tests/gate0/unit/test_temporal_status_contract.py` — cross-window/global strict-decrease cases.
- Add no new product dependency and avoid a new source module unless implementation evidence proves a focused module is necessary.

## Review Focus

1. **Copied bytes without independent provenance:** two byte-identical files must not count as independent repeat attempts merely because paths differ; tests must pin distinct attempt/provenance identity.
2. **Idempotent rerun after sealed repeat:** an identical repeat request may return the sealed result but must not manufacture a second observation or silently compare predecessor to itself.
3. **Schema-valid but attacker-controlled config:** production preflight must still bind to the validated supplied config and observed configured binaries; invalid/unknown config must fail before persistence.
4. **Known PTS strict decrease mixed with missing PTS:** missing evidence must not erase an independently observable strict decrease for selections that would otherwise be claimed valid.
5. **Decode-order inversion with monotone presentation PTS:** must remain valid; global monotonicity is over presentation PTS only.

---

### Task 1: Pin the true-repeat RED contract

**Files:**
- Modify: `tests/gate0/integration/test_repeat_measured.py`
- Modify: `tests/gate0/integration/test_cli_repeatability.py`

**Interfaces:**
- Consumes: existing `repeat_identity_projection(record)`, `measure_repeat_comparison(...)`, CLI `repeat`.
- Produces: failing behavioral tests defining `RepeatObservation`, provenance-distinct comparison, production executor refusal and idempotent sealed-repeat semantics.

- [ ] **Step 1: Add a RED test proving same-record comparison cannot be measured equal**

Add a test shaped exactly around the current V3-002 reproduction:

```python
def test_same_persisted_record_cannot_be_both_sides_of_measured_repeat():
    record = _record()
    outcome = measure_repeat_comparison(
        mode="frozen-index",
        expected_record=record,
        observed_record=record,
        claimed_input_digest=frozen_input_digest("frozen-index", record),
    )
    assert outcome.state == COMPARISON_NOT_PERFORMED
    assert outcome.equal is None
    assert outcome.reason == "REPEAT_OBSERVATIONS_NOT_INDEPENDENT"
```

The existing API does not yet carry provenance, so this must fail before implementation rather than being weakened to fit current behavior.

- [ ] **Step 2: Add a RED mutation test for `ranked_candidates`**

Create two independently identified records/observations whose frozen-input digest is unchanged but whose `ranked_candidates` differs. Pin:

```python
assert outcome.state == DIFFERENT
assert outcome.equal is False
assert outcome.first_difference == "$.ranked_candidates[0].candidate_id"
```

Do not add `ranked_candidates` to `frozen_input_digest` merely to make this pass; repeat identity projection and frozen input serve different purposes.

- [ ] **Step 3: Add RED CLI tests for unavailable production executor**

Change the production CLI expectation so an ordinary `python -m gate0.cli repeat ...` invocation with no authorized mode executor returns exit 20 and emits:

```json
{
  "command": "repeat",
  "status": "COMPARISON_NOT_PERFORMED",
  "equal": null,
  "evidence_state": "NOT_OBSERVED",
  "reason": "REPEAT_EXECUTOR_UNAVAILABLE"
}
```

It must append no successful repeat comparison or SUCCEEDED repeat transition.

- [ ] **Step 4: Run the RED slice**

Run:

```bash
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python   -m pytest   tests/gate0/integration/test_repeat_measured.py   tests/gate0/integration/test_cli_repeatability.py   -q -p no:cacheprovider
```

Expected: new tests fail because same-record equality is still accepted and no executor boundary exists.

- [ ] **Step 5: Commit test-only RED evidence**

```bash
git add tests/gate0/integration/test_repeat_measured.py tests/gate0/integration/test_cli_repeatability.py
git commit -m "test(gate0): pin independent repeat observation contract"
```

Record the exact failing tests in Root-I durable continuation state.

---

### Task 2: Add immutable repeat-observation provenance and sealed independent comparison

**Files:**
- Modify: `src/gate0/repeat.py`
- Modify: `src/gate0/stages/report.py`
- Test: `tests/gate0/integration/test_repeat_measured.py`

**Interfaces:**
- Produces:
  - `RepeatObservation`
  - `build_repeat_observation(...)`
  - provenance-aware `measure_repeat_comparison(...)`
- Consumes: existing canonical digest/projection functions.

- [ ] **Step 1: Add the immutable observation type**

Implement in `src/gate0/repeat.py`:

```python
@dataclass(frozen=True)
class RepeatObservation:
    attempt_id: str
    predecessor_run_id: str
    mode: str
    frozen_input_digest: str
    projection: Mapping[str, Any]
    projection_digest: str

    def __post_init__(self) -> None:
        if not self.attempt_id or not self.predecessor_run_id:
            raise ValueError("repeat observation identity is required")
        if self.mode not in {"frozen-index", "full-pipeline"}:
            raise ValueError("unknown repeat mode")
        if len(self.frozen_input_digest) != 64:
            raise ValueError("repeat frozen input digest must be sha256")
        expected = digest_bytes(canonical_bytes(repeat_projection(self.projection)))
        if self.projection_digest != expected:
            raise ValueError("repeat observation projection digest mismatch")
```

Use exact lowercase-hex validation consistent with the existing digest helpers, not length-only validation in the final implementation.

- [ ] **Step 2: Add a constructor that always re-derives projection identity**

```python
def build_repeat_observation(
    *,
    attempt_id: str,
    predecessor_run_id: str,
    mode: str,
    frozen_input_digest_value: str,
    produced_record: Mapping[str, Any],
) -> RepeatObservation:
    projected = repeat_identity_projection(produced_record)
    if not isinstance(projected, Mapping):
        raise ValueError("repeat observation projection unavailable")
    canonical = repeat_projection(projected)
    return RepeatObservation(
        attempt_id=attempt_id,
        predecessor_run_id=predecessor_run_id,
        mode=mode,
        frozen_input_digest=frozen_input_digest_value,
        projection=canonical,
        projection_digest=digest_bytes(canonical_bytes(canonical)),
    )
```

Do not accept caller-authored projection digests as authority.

- [ ] **Step 3: Extend measured evidence with provenance identities**

In `src/gate0/stages/report.py`, extend the existing sealed `MeasuredRepeatEvidence` with:

```python
expected_attempt_id: str
observed_attempt_id: str
expected_predecessor_run_id: str
observed_predecessor_run_id: str
```

The expected side may use a stable predecessor-baseline identity such as `predecessor:<run_id>`; the observed side must be the new repeat attempt ID.

Pin exact constraints:

```python
if expected_attempt_id == observed_attempt_id:
    return COMPARISON_NOT_PERFORMED / "REPEAT_OBSERVATIONS_NOT_INDEPENDENT"
if expected_predecessor_run_id != observed_predecessor_run_id:
    return DIFFERENT / "$.predecessor_run_id"
```

A mere copied file path is not provenance.

- [ ] **Step 4: Make `measure_repeat_comparison` consume distinct observations**

Preserve backward compatibility only for internal pure projection helpers; the production measured boundary must require two provenance-bearing sides.

Recommended signature:

```python
def measure_repeat_comparison(
    *,
    mode: str,
    expected_observation: RepeatObservation | None,
    observed_observation: RepeatObservation | None,
    claimed_input_digest: str | None = None,
) -> ReplayComparisonOutcome:
    ...
```

If temporary compatibility parameters are necessary during the task, keep them private/deprecated and ensure production CLI cannot use the old same-record route.

- [ ] **Step 5: GREEN the focused repeat tests**

Run the Task-1 slice. Expected: provenance tests pass; CLI executor tests may remain RED until Task 3.

- [ ] **Step 6: Add review-focus tests**

Add:
- byte-identical projections with distinct attempt IDs -> EQUAL;
- same attempt ID -> COMPARISON_NOT_PERFORMED;
- different predecessor IDs -> DIFFERENT/refusal;
- changed `ranked_candidates` -> DIFFERENT;
- changed timing/RSS/host only -> EQUAL;
- changed tool environment identity -> DIFFERENT.

- [ ] **Step 7: Commit**

```bash
git add src/gate0/repeat.py src/gate0/stages/report.py tests/gate0/integration/test_repeat_measured.py
git commit -m "feat(gate0): bind repeat comparison to independent observations"
```

---

### Task 3: Introduce the mode-specific repeat executor boundary and wire the CLI

**Files:**
- Modify: `src/gate0/cli.py`
- Modify: `src/gate0/repeat.py` if the executor protocol belongs beside observation types.
- Modify: `tests/gate0/integration/test_cli_repeatability.py`
- Modify: `scripts/verify-gate0.py` only if needed to inspect the new persisted shape.

**Interfaces:**
- Produces:
  - `RepeatExecutor` protocol or equivalent callable boundary;
  - keyword-only test injection into `_repeat`, never available through CLI args/config/env;
  - one sealed repeat attempt observation per mode.
- Consumes: Task-2 `RepeatObservation` and measured comparison API.

- [ ] **Step 1: Define the executor boundary**

Use a narrow callable/protocol:

```python
class RepeatExecutor(Protocol):
    def __call__(
        self,
        *,
        mode: str,
        predecessor: Mapping[str, Any],
        run_dir: Path,
        config_path: Path,
        input_root: Path,
    ) -> Mapping[str, Any]:
        ...
```

The returned mapping is the independently produced repeat record whose canonical projection is compared to the predecessor baseline.

Do not let the executor return `equal`, comparison state, or a projection digest.

- [ ] **Step 2: Make `_repeat` accept a keyword-only executor seam**

Recommended boundary:

```python
def _repeat(argv: list[str], *, repeat_executor: RepeatExecutor | None = None) -> int:
    ...
```

`main()` must call `_repeat(values[1:])` without passing the seam.

No CLI flag, config key, or environment variable may activate it.

- [ ] **Step 3: Fail closed in production when no executor exists**

After predecessor/config/digest validation but before any success attempt is appended:

```python
if repeat_executor is None:
    print(json.dumps({
        "command": "repeat",
        "mode": args.mode,
        "run_id": args.run_id,
        "status": COMPARISON_NOT_PERFORMED,
        "equal": None,
        "evidence_state": "NOT_OBSERVED",
        "reason": "REPEAT_EXECUTOR_UNAVAILABLE",
    }, sort_keys=True))
    return 20
```

No comparison, attempt, or transition is persisted.

- [ ] **Step 4: Build distinct predecessor and observed observations**

Construct predecessor baseline observation with a reserved non-attempt identity such as:

```python
expected = build_repeat_observation(
    attempt_id=f"predecessor:{args.predecessor_run_id}",
    predecessor_run_id=args.predecessor_run_id,
    mode=args.mode,
    frozen_input_digest_value=digest,
    produced_record=manifest,
)
```

Create the real repeat `attempt_id` **before** executor invocation, invoke executor once, and construct:

```python
observed = build_repeat_observation(
    attempt_id=attempt.attempt_id,
    predecessor_run_id=args.predecessor_run_id,
    mode=args.mode,
    frozen_input_digest_value=digest,
    produced_record=produced_record,
)
```

Then call the sealed measured comparison.

- [ ] **Step 5: Persist observation provenance in the comparison record**

Extend `COMPARISON_RECORD_FIELDS` minimally with:

```python
"expected_observation_id",
"observed_observation_id",
"expected_projection_digest",
"observed_projection_digest",
```

Use the predecessor-baseline ID and repeat attempt ID. Update the relevant schema/validator only if `repeat_comparisons` is schema-governed there.

Do not persist the entire repeated artifact payload in the manifest if the existing manifest contract only needs evidence identities.

- [ ] **Step 6: Preserve mode-scoped idempotency**

Before invoking the executor, locate an existing sealed comparison whose key matches:

```
(predecessor_run_id, mode, frozen_input_digest, config_digest, tool_environment_digest)
```

If and only if that exact sealed comparison exists and its referenced attempt/projection identities remain internally valid, return it without invoking the executor or appending rows.

A stored `equal: true` alone is insufficient.

- [ ] **Step 7: Add a synthetic executor only in tests**

In `test_cli_repeatability.py`:

```python
def synthetic_executor(*, mode, predecessor, run_dir, config_path, input_root):
    produced = json.loads(json.dumps(predecessor))
    produced["runtime"] = {**produced.get("runtime", {}), "timing_ms": 999}
    return produced
```

Call `gate0.cli._repeat(argv, repeat_executor=synthetic_executor)` directly for software-path tests.

Add a mutation executor:

```python
def mutate_ranked_candidate(**kwargs):
    produced = synthetic_executor(**kwargs)
    produced["ranked_candidates"][0]["candidate_id"] = "tampered"
    return produced
```

Pin EQUAL for the honest independent execution and DIFFERENT for the mutation.

- [ ] **Step 8: Prove production cannot activate the seam**

Add:

```python
signature = inspect.signature(cli._repeat)
assert signature.parameters["repeat_executor"].kind is inspect.Parameter.KEYWORD_ONLY
assert signature.parameters["repeat_executor"].default is None
assert "repeat_executor" not in inspect.getsource(cli.main)
```

Also scan CLI args/config/env behavior so no string field can name a callable.

- [ ] **Step 9: Run focused GREEN**

```bash
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python   -m pytest tests/gate0/integration/test_repeat_measured.py                  tests/gate0/integration/test_cli_repeatability.py   -q -p no:cacheprovider
```

Expected: PASS.

- [ ] **Step 10: Commit**

```bash
git add src/gate0/cli.py src/gate0/repeat.py src/gate0/stages/report.py         tests/gate0/integration/test_repeat_measured.py         tests/gate0/integration/test_cli_repeatability.py scripts/verify-gate0.py
git commit -m "feat(gate0): execute repeat through independent observation boundary"
```

---

### Task 4: Close production sandbox config and absent-binary authority gaps

**Files:**
- Modify: `src/gate0/cli.py`
- Modify: `src/gate0/config.py` only if a helper is needed.
- Modify: `tests/gate0/unit/test_sandbox_path_binding.py`
- Modify: `tests/gate0/integration/test_cli_repeatability.py` or the existing preflight CLI test file.

**Interfaces:**
- Consumes: `gate0.config.load_config(path, lock_path=...)` returning `ConfigDigest`.
- Produces: production preflight uses only validated config and refuses unobservable configured binaries.

- [ ] **Step 1: Write RED tests for V2-002**

Create a config with:
- unknown `sandbox.hermetic_binary_probe`;
- invalid `sandbox.interpreter_version="synthetic"`;
- self-authored executable paths with otherwise self-consistent version/digest.

Drive production `python -m gate0.cli preflight`.

Expected for every schema-invalid config:

```
exit=20
status=BLOCKED_PREREQUISITE
reason=SANDBOX_CONFIG
no manifest["sandbox"]
no new sentinel ledger events
```

- [ ] **Step 2: Write RED tests for V2-003**

Use the shipped valid config on the current host where configured binary observation is unavailable. A synthetic-marker attestation must produce:

```
exit=20
reason=SANDBOX_CONFIGURED_BINARY_UNAVAILABLE
no persisted sandbox evidence
```

Do not skip the test merely because the binaries are absent; absence is the behavior under test.

- [ ] **Step 3: Replace raw `_load_json(config_path)` authority with canonical `load_config`**

In `_preflight_binding`:

```python
from gate0.config import ConfigError, load_config

try:
    loaded = load_config(config_path)
except ConfigError:
    return 20, {
        "command": "preflight",
        "status": "BLOCKED_PREREQUISITE",
        "reason": "SANDBOX_CONFIG",
    }

sandbox_config = dict(loaded.config["sandbox"])
```

If the repository requires an explicit dependency-lock path independent of cwd, resolve it from repository-relative authority rather than relying on process cwd.

- [ ] **Step 4: Remove production synthetic-marker acceptance**

In the launcher-attestation production decision path, a configured binary that is absent/unobservable must return `SANDBOX_CONFIGURED_BINARY_UNAVAILABLE` even if the attestation says `version="synthetic"`.

Keep any synthetic-marker utility behind an explicit test-only injected probe/helper that `cli.py` never passes.

- [ ] **Step 5: Rewrite the old CLI synthetic positive control**

The existing CLI test that creates a config with `*_version="synthetic"` must no longer expect production persistence.

Replace it with:
- production CLI refusal test; and
- direct helper test using the existing keyword-only `hermetic_binary_probe` seam to prove hermetic software behavior without weakening production.

- [ ] **Step 6: Add honest real-binary positive control**

Using temporary executable marker files is allowed only through a **schema-valid test config**. Because the canonical schema does not admit arbitrary `synthetic` version values, use values that satisfy the schema and a hermetic direct helper path, not production CLI, unless the temporary config itself is fully canonical-valid.

The production positive control should run only when its configured canonical binaries are actually observable; otherwise assert the named prerequisite refusal.

- [ ] **Step 7: Run focused tests**

```bash
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python   -m pytest tests/gate0/unit/test_sandbox_path_binding.py                  tests/gate0/integration/test_cli_repeatability.py   -q -p no:cacheprovider
```

Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add src/gate0/cli.py src/gate0/config.py         tests/gate0/unit/test_sandbox_path_binding.py         tests/gate0/integration/test_cli_repeatability.py
git commit -m "fix(gate0): bind sandbox evidence to validated observable config"
```

Do not include `src/gate0/config.py` if it was not actually modified.

---

### Task 5: Detect whole-sequence presentation PTS regression across windows

**Files:**
- Modify: `src/gate0/temporal.py`
- Modify: `tests/gate0/unit/test_temporal_status_contract.py`
- Modify: `scripts/verify-gate0.py` only if the verifier has a temporal oracle requiring the new global case.

**Interfaces:**
- Produces: `presentation_sequence_is_non_monotone(sequence) -> bool` or equivalently narrow private helper.
- Consumes: existing exact `Rational` comparison semantics and frozen status names.

- [ ] **Step 1: Write RED cross-window inversion test**

Use a sequence whose known presentation PTS is globally:

```
0, 1, 2, 3, 4, 5, 6, 7, 3
```

with windows arranged so the final `3` lands in a later window and the existing per-target check cannot see both sides.

Assert:

```python
rows = sample_targets(...)
assert ("NON_MONOTONE", "FAILED") in status_pairs(rows)
assert not all(row.coverage_status == "SELECTED" for row in rows)
```

- [ ] **Step 2: Add review-focus RED/positive tests**

Pin:
- duplicate PTS without strict decrease -> not NON_MONOTONE;
- monotone VFR rational PTS -> valid;
- decode/DTS inversion with monotone PTS -> valid;
- missing PTS plus independently observable known strict decrease -> selected claims touched by the inversion may not remain VALID/SELECTED;
- mixed time base continues to map to `AMBIGUOUS/FAILED`, not a fabricated global comparison.

- [ ] **Step 3: Implement one exact whole-sequence helper**

Recommended private helper:

```python
def _presentation_sequence_non_monotone(sequence: Sequence[DecodedFrame]) -> bool:
    previous: Rational | None = None
    for frame in sequence:
        if frame.raw_pts_ticks is None:
            continue
        if frame.time_base_num <= 0 or frame.time_base_den <= 0:
            continue
        current = Rational(
            frame.raw_pts_ticks * frame.time_base_num,
            frame.time_base_den,
        )
        if previous is not None:
            if previous.numerator * current.denominator > current.numerator * previous.denominator:
                return True
        previous = current
    return False
```

Do not compare floats.

If mixed time bases require normalization under existing `DecodedFrame.normalized_pts` behavior, use the already-normalized exact rational values rather than reconstructing differently.

- [ ] **Step 4: Apply global fail-closed precedence without inventing a status**

Compute the global fact once before the window/target loops.

For a target that would otherwise become `VALID/SELECTED`, if the relevant observed sequence is globally non-monotone, emit:

```python
SampleTarget(..., pts_status="NON_MONOTONE", coverage_status="FAILED", ...)
```

Preserve stronger existing refusal states such as wrong stream / ambiguous mixed time base / missing evidence when they are the actual reason no selection can be established.

- [ ] **Step 5: Run temporal tests**

```bash
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python   -m pytest tests/gate0/unit/test_temporal_status_contract.py   -q -p no:cacheprovider
```

Expected: PASS, with no enum widening.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/temporal.py tests/gate0/unit/test_temporal_status_contract.py scripts/verify-gate0.py
git commit -m "fix(gate0): fail closed on global presentation PTS regression"
```

Do not add `scripts/verify-gate0.py` if unchanged.

---

### Task 6: Integrate decision/report semantics and eliminate stale same-record paths

**Files:**
- Modify: `src/gate0/stages/report.py`
- Modify: `src/gate0/cli.py`
- Modify: `tests/gate0/integration/test_repeat_measured.py`
- Modify: `tests/gate0/integration/test_cli_repeatability.py`

**Interfaces:**
- Consumes: Tasks 2–3 provenance-bearing measured outcomes.
- Produces: only a genuinely independent measured EQUAL may reach the measured decision PASS path.

- [ ] **Step 1: Search for obsolete same-record production routes**

Run:

```bash
grep -R "_persisted_replay_record\|expected_record=.*manifest\|observed_record=.*manifest\|equal.*True"   -n src/gate0 tests/gate0 | head -200
```

Classify every hit. Product code must not retain a route that uses the same manifest as both expected and observed.

- [ ] **Step 2: Delete or demote `_persisted_replay_record` if it exists only for self-comparison**

If persistence reading is still useful for validating a sealed repeat observation, rename/re-scope it accordingly. Do not preserve a misleading “fresh read means independent observation” comment.

- [ ] **Step 3: Pin the decision boundary**

Add:

```python
def test_same_record_or_unavailable_executor_cannot_reach_gate_pass():
    ...
    assert outcome.state == COMPARISON_NOT_PERFORMED
    assert decide_gate_measured(...) == NOT_RUN
```

And retain:

```python
assert decide_gate_measured(... independent_equal_outcome ...) == "PASS"
```

- [ ] **Step 4: Run all repeat/report tests**

Run all tests matching repeat/report under `tests/gate0`.

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/gate0/cli.py src/gate0/stages/report.py         tests/gate0/integration/test_repeat_measured.py         tests/gate0/integration/test_cli_repeatability.py
git commit -m "refactor(gate0): remove single-record repeat authority"
```

---

### Task 7: Fresh adversarial falsification by non-author lanes

**Files:**
- Create/update only Root-I durable evidence under:
  `.orchestration/software-architecture-completion-20260925-v1/goals/root-i/**`
- Tests may be added by a dedicated test writer only after a read-only lane proves a missing lock.

**Interfaces:**
- Consumes: complete product state from Tasks 1–6.
- Produces: independent attack evidence and any bounded repair requirements.

- [ ] **Step 1: Dispatch a fresh repeat-provenance falsifier**

It must attack:
- same manifest twice;
- copied identical bytes with fake different paths;
- same attempt ID;
- changed `ranked_candidates`;
- changed scores/order;
- changed tool/runtime identity;
- caller digest forgery;
- idempotent rerun;
- unavailable production executor.

It must not author product code.

- [ ] **Step 2: Dispatch a fresh sandbox falsifier**

It must reproduce V2-002/V2-003 and attack:
- unknown config keys;
- invalid enum values;
- self-authored executable;
- absent configured binaries;
- production synthetic marker;
- env/config attempt to activate hermetic probe;
- honest configured binary path when actually observable.

- [ ] **Step 3: Dispatch a fresh temporal falsifier**

It must attack:
- cross-window strict decrease;
- per-window strict decrease;
- duplicates;
- missing PTS;
- mixed timebase;
- monotone VFR;
- DTS-only inversion.

- [ ] **Step 4: Repair only confirmed load-bearing failures**

For each confirmed failure:
1. reproduce in the parent;
2. use systematic-debugging;
3. add RED regression;
4. apply smallest fix;
5. run focused GREEN;
6. rerun the independent attack.

Do not redesign an interface silently. If a new architecture choice is required, stop with `GOAL_BLOCKED_ARCHITECTURE_DECISION`.

- [ ] **Step 5: Commit bounded repairs separately**

One commit per causal defect family.

---

### Task 8: Root-I final verification and durable handoff

**Files:**
- Modify: `.orchestration/software-architecture-completion-20260925-v1/goals/root-i/handoff.json`
- Add/update final verification/falsification records under Root-I durable state.

**Interfaces:**
- Consumes: final product state.
- Produces: exact product SHA, durable handoff evidence, N-ready/no-blocker disposition.

- [ ] **Step 1: Run the complete Gate-0 suite twice**

```bash
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python   -m pytest tests/gate0 -q -p no:cacheprovider
```

Expected: all pass twice consecutively.

- [ ] **Step 2: Run the complete Gate-0 verifier battery**

Run every currently declared verifier flag, preserving the frozen exit matrix.

Expected: no new non-zero exit beyond an explicitly frozen semantic-closure negative fixture.

- [ ] **Step 3: Run targeted final locks**

At minimum:
- true repeat attempts;
- repeat mutation;
- no-executor production refusal;
- sandbox V2-002/V2-003;
- cross-window V2-004;
- evidence-class discipline;
- producer/schema coherence.

- [ ] **Step 4: Run workspace/scope/secret observation**

Record workspace verifier findings without claiming branch-mode/environment failures as product failures.

Confirm:
- no secret patterns;
- no out-of-scope product paths;
- no provider/model/protected-media activity;
- main unchanged.

- [ ] **Step 5: Verify machine-readable Root-I state**

Parse every Root-I `*.json` durable-state file with Python stdlib `json.load`.

- [ ] **Step 6: Record exact SHA semantics**

`PRODUCT_TERMINAL_SHA` is the last source/schema/test-changing commit.

Do not place a self-referential “final branch SHA” inside a commit and claim the value equals that same commit.

Record instead:

```json
{
  "PRODUCT_TERMINAL_SHA": "<product>",
  "DURABLE_HANDOFF_PARENT_SHA": "<commit immediately before final handoff commit>",
  "FINAL_REMOTE_ROOT_I_SHA": "EXTERNALLY_OBSERVED_AFTER_PUSH"
}
```

After push/fetch read-back, the terminal response reports the actual remote head externally.

- [ ] **Step 7: Update terminal success fields**

Require:

```
ROOT_I_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE

TRUE_REPEAT_ATTEMPT_SEPARATION=PASS
INDEPENDENT_REPEAT_PROJECTION_COMPARISON=PASS
SAME_RECORD_SELF_COMPARISON_CANNOT_MEASURE_EQUAL=PASS
REPEAT_IDENTITY_MUTATION_DETECTED=PASS

PRODUCTION_CONFIG_SCHEMA_BINDING=PASS
ABSENT_CONFIGURED_BINARY_FAIL_CLOSED=PASS
PRODUCTION_SYNTHETIC_BYPASS=REFUSED

GLOBAL_PRESENTATION_MONOTONICITY=PASS
FROZEN_TEMPORAL_STATUS_NAMESPACE=PRESERVED

GATE0_SUITE=PASS
GATE0_VERIFIER_FULL_BATTERY=PASS

PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
PROTECTED_MEDIA_ACTIVITY=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO
```

- [ ] **Step 8: Push non-force, fetch, and read back**

Confirm local Root-I HEAD == remote Root-I HEAD.

Separately confirm canonical main remains `72c71b7474968fa2dc88ecf9145489226a4cc986`.

- [ ] **Step 9: Terminal response**

Return:

```
STATUS=
PROGRAM_ID=software-architecture-completion-20260925-v1
ROOT_ID=root-i-gate0-runtime-software-closure

FINAL_CLOSURE_START_SHA=ca1666b21614589ef8d50a07418489490bf201b2
PRODUCT_TERMINAL_SHA=
FINAL_REMOTE_ROOT_I_SHA=
REMOTE_DURABILITY=

TRUE_REPEAT_ATTEMPT_SEPARATION=
INDEPENDENT_REPEAT_PROJECTION_COMPARISON=
SAME_RECORD_SELF_COMPARISON_CANNOT_MEASURE_EQUAL=
REPEAT_IDENTITY_MUTATION_DETECTED=

PRODUCTION_CONFIG_SCHEMA_BINDING=
ABSENT_CONFIGURED_BINARY_FAIL_CLOSED=
PRODUCTION_SYNTHETIC_BYPASS=

GLOBAL_PRESENTATION_MONOTONICITY=
FROZEN_TEMPORAL_STATUS_NAMESPACE=

TEST_SUMMARY=
GATE0_VERIFIER=
FRESH_FALSIFICATION_RESULT=

OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS=
REMAINING_N_O_RESIDUALS=

PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
PROTECTED_MEDIA_ACTIVITY=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO

HANDOFF_PATH=.orchestration/software-architecture-completion-20260925-v1/goals/root-i/handoff.json

NEXT_SAFE_ACTION=OWNER_COORDINATOR_REVIEW_FINAL_ROOT_I; DO_NOT_MERGE_MAIN
```

## Execution Order

Execute sequentially where product paths overlap:

```
Task 1 RED
  ↓
Task 2 repeat provenance
  ↓
Task 3 repeat executor/CLI
  ↓
Task 4 sandbox CLI boundary
  ↓
Task 5 temporal (may be developed in an isolated child only if it has an exclusive path lease)
  ↓
Task 6 convergence
  ↓
Task 7 fresh falsification
  ↓
Task 8 verification + handoff
```

No parallel writers may touch `src/gate0/cli.py`. Read-only falsification lanes may run in parallel after the integrated product state is frozen.
