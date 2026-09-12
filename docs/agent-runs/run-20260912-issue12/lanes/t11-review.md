# T11 synthetic acceptance review

- Run/lane: `run-20260912-issue12/t11-review`
- Candidate: `b106727b205ab88175a8dd802553f1723575c225`
- Base: `d6154ec`
- Worktree: `/private/tmp/issue12-t11-review`
- Model/reasoning: `gpt-5.6-luna`, medium
- Scope: review-only; no candidate implementation files changed

## Verification observed

The linked review worktree does not contain `.venv-gate0`. I reused the exact
existing environment interpreter from the canonical checkout, with no package
installation and no network access:

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_synthetic_acceptance.py -q
4 passed in 0.01s

PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q
134 passed in 0.48s

PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py --synthetic-only --deny-network --schemas --foreign-keys --artifact-count=13 --secrets --redaction --prohibited-artifacts --no-provider --repeatability --repeat-comparison-closure
repeatability=PASS
repeat_comparison_closure=PASS
synthetic_only=PASS
deny_network=PASS
secrets=PASS
redaction=PASS
prohibited_artifacts=PASS
no_provider=PASS
artifact_count=13
foreign_keys=PASS (structural gate)
schemas=PASS

git diff --check d6154ec..HEAD
clean
```

`bash scripts/verify-workspace.sh` exits 1 with three failures: the review
branch is not `main`, the reference-pack source/map integrity check fails, and
the preserved prototype `.env.local` check fails. These are workspace/base
environment checks, not introduced by the T11 diff; the T11 commit changes no
reference-pack or prototype files. The required T11 synthetic/verifier checks
above pass.

## Findings

### 🔴 Blocker — T11 test does not reject a second policy control file

The plan requires the complete acceptance test to “reject `policy.json` under
any run output root and reject any second policy control file.”
`tests/gate0/integration/test_synthetic_acceptance.py` only asserts that
`policy.json` is absent from the constant artifact tuple and scans three
hard-coded repository directories (`output`, `outputs`, and
`runtime_artifacts`) if they happen to exist. It does not exercise a temporary
run output root containing `policy.json`, and it does not inspect the control
configuration directory (or otherwise assert that no `config/gate0/policy.json`
control path exists). Therefore the test passes even if a second policy
control file is added outside those three directories, and the required
rejection behavior is not protected by the T11 acceptance oracle.

**Suggested remediation:** add a temporary output-root fixture containing a
`policy.json` and assert the closed-inventory validator/verifier rejects it;
also assert the canonical `config/gate0/default.json` is the only policy
control path (for example, scan the configured control directory and reject
any `policy.json` sibling). Keep `tests/gate0/fixtures/golden/policy.json`
explicitly test-only and outside runtime/control roots.

### 🟡 Suggestion — no-side-effect assertion is only a static directory scan

The T11 test does not snapshot a temporary output root or run a synthetic
stage/acceptance projection to prove that no extra files are created. Existing
stage tests cover some atomicity/source-preservation behavior, and the full
suite passes, but the T11 “complete no-side-effect synthetic acceptance” oracle
itself is only a repository scan. A temporary-root before/after snapshot would
make the acceptance evidence match the plan's stated no-side-effect gate.

## Strengths

- The catalog is exactly seven ordered entries and the test checks all six
  minimum v1.1 role classes, including non-unit time base and negative origin.
- The result inventory is sourced from the canonical validator and asserts the
  exact 13-file count while excluding `policy.json` and the canonical config.
- The receipt explicitly preserves `NOT_OBSERVED` for real archive/media,
  model/provider, cloud, host-enforcement, and later-gate claims.
- Focused and cumulative Gate-0 suites, the synthetic verifier projection,
  and `git diff --check` all pass; no production code or dependency changes
  are present in the T11 candidate.

## Verdict

**SPEC: ❌ NOT APPROVED. QUALITY: ❌ NOT APPROVED.** The focused tests and
verifier projection pass, but the missing second-policy-control rejection is a
load-bearing gap in the exact T11 acceptance contract. The branch should not
be accepted until the T11 oracle covers both policy-path cases and is rerun
with the full synthetic suite.

## Compact handoff

Status: `BLOCKED`; candidate `b106727b`; memo path
`docs/agent-runs/run-20260912-issue12/lanes/t11-review.md`; no implementation
commit from this review lane. Route one bounded remediation lane to extend
`test_synthetic_acceptance.py` with temporary output-root and second-control-
path rejection cases, then rerun the focused/full suites and scoped review.
