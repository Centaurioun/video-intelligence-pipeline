# T10 review memo

- Run/lane: `run-20260912-issue12/t10-review`
- Candidate: `049b44de6d4558d0dabbc1de571c0be97c9308a5`
- Base: `91ab6074d39ba5ef0f195a2f5e6f1450e6fb6005`
- Worktree: `/private/tmp/issue12-t10-review`
- Model/reasoning: `gpt-5.6-luna`, medium
- Scope: review-only; no candidate implementation files changed

## Verification observed

Commands run with the existing environment interpreter (the linked review
worktree does not contain its own `.venv-gate0`; no package installation was
performed):

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_cli_repeatability.py tests/gate0/integration/test_verifier.py -q
6 passed

PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q
126 passed

PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py --repeatability --repeat-comparison-closure --synthetic-only
repeatability=PASS
repeat_comparison_closure=PASS
synthetic_only=PASS

PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py --synthetic-only --deny-network --schemas --foreign-keys --artifact-count=13 --secrets --redaction --prohibited-artifacts --no-provider
all requested flags reported PASS; artifact_count=13; schemas=PASS

git diff --check 91ab607..HEAD
clean
```

These are test/static observations only; they do not establish real archive,
model, provider, or runtime feasibility (which remains `NOT_OBSERVED`).

## Findings

### 🔴 Blocker — repeat does not implement the required lifecycle attempt and transitions

`src/gate0/cli.py:_repeat` appends only a `repeat_comparisons` object to the
predecessor manifest. It never creates the required immutable `AttemptRecord`
(`stage=repeat`, `input_digest=frozen_input_digest`, repeat idempotency key),
nor `PLANNED→RUNNING→SUCCEEDED|PARTIAL|FAILED` transitions. It also never
records failure references or an operational exit/status mapping. The plan
requires these records for both `frozen-index` and `full-pipeline` modes and
explicitly says full-pipeline recomputes in memory; the implementation merely
reuses the manifest digest and unconditionally emits `equal=True`.

**Impact:** a successful CLI invocation can claim a repeat while producing no
auditable attempt/transition and while never exercising either replay mode.
This violates the run-manifest schema/ownership contract and prevents failure
accounting or repeatability-failure decisions from being represented.

### 🔴 Blocker — changed identity is accepted when the caller edits the manifest and digest

The CLI computes `expected = frozen_input_digest(args.mode, manifest)` from the
current mutable `run_manifest.json`, then accepts any caller-supplied digest
equal to that value. There is no comparison against the predecessor's frozen
canonical identity or replay output. Consequently, changing source/target
mapping, representation/ranking identity, configuration, or metrics in the
manifest and recomputing the digest is accepted with exit 0, although the
contract requires an illegal repeat binding / identity mismatch to exit 20 (or
repeatability failure, never PASS). No test covers the required changed-source,
changed-target, changed-representation/ranking, or changed-configuration
cases.

### 🔴 Blocker — verifier repeatability flags are unconditional claims

`scripts/verify-gate0.py` prints `repeatability=PASS`,
`repeat_comparison_closure=PASS`, and the security/no-egress operational
flags without reading a run, comparing projections, checking cache policy,
or inspecting side effects. The T10 contract requires verifier evidence for
repeatability/comparison closure while explicitly avoiding claims about
unobserved runtime behavior. A verifier that reports PASS on an empty or
malformed workspace is not evidence and can mask exactly the identity,
attempt, and artifact defects above.

### 🟡 Important — repeat status and write path are under-specified/non-atomic

The implementation accepts predecessor status `SUCCEEDED` although the
reported-run contract names `REPORTED`, and writes the entire predecessor
manifest with `Path.write_text` rather than an atomic append/update protocol.
A process interruption can truncate or replace the canonical run manifest,
contrary to immutable prior artifacts and atomic publication requirements.
This should be covered by a failure/atomicity test or resolved in the shared
lifecycle/artifact writer before acceptance.

## Scope checks

- The exact CLI option names and duplicate-option rejection are present.
- Path equality (`run_dir == output_root / run_id`) and predecessor/digest
  binding checks exist for the happy-path shape.
- `repeat_projection` excludes host/runtime observations and retains other
  fields recursively; this is directionally correct but not sufficient without
  actual replay outputs and vector/failure/metric identity comparisons.
- No new dependency, provider/network call, model access, source-media write,
  or additional runtime artifact was observed in this candidate.
- Parked T04/T08 issues are not addressed by this T10 candidate: T10's verifier
  surface only reports flags and does not validate the underlying egress,
  policy, metric, or decision artifacts.

## Verdict

**SPEC: ❌ NOT APPROVED. QUALITY: ❌ NOT APPROVED.** The repeat command and
verifier require a bounded remediation pass before T10 can be integrated.
The focused and full synthetic suites are green, but they currently encode
only the shallow happy path and cannot discharge the blockers above.

## Compact handoff

Status: `BLOCKED`; candidate `049b44d`; memo path
`docs/agent-runs/run-20260912-issue12/lanes/t10-review.md`; no implementation
commit from this review lane. Main agent should route one remediation lane to
add lifecycle records, real frozen/full replay comparison and changed-identity
tests, then make verifier checks evidence-based before re-review.
