# Receipt review lane

repository_root=/private/tmp/vip-stage-b-evidence-closure-reviews/receipt-review
worktree_path=/private/tmp/vip-stage-b-evidence-closure-reviews/receipt-review
branch=agent/run-20260913-macos-stage-b-evidence-closure/review-receipt-review
base_sha=0f55e661d9b14cb213237f69a7792120727ec276
head_sha=0f55e661d9b14cb213237f69a7792120727ec276
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-macos-stage-b-evidence-closure/lanes/review-receipt.md

## Identity

- Run/lane: `run-20260913-macos-stage-b-evidence-closure/review-receipt`
- Model/reasoning: `gpt-5.6-luna` / medium
- Review-only; no product files changed.

## Findings

### P1 — Controller crashes on every invocation before metadata loading

`scripts/stage-b-signed-controller.py:215-225` reads `if metadata:` and
iterates it before the local `metadata = {}` assignment at line 222 and before
the metadata files are loaded.  `metadata` is therefore an unbound local and
raises `UnboundLocalError` as soon as `main()` reaches signature observation.
The exception is not among the caught `OSError`, `ValueError`, or
`subprocess.SubprocessError`, so the controller emits a traceback instead of
its documented `BLOCKED:` result and cannot execute either repeat.  Move the
initialization/loading before comparison (or remove the early comparison), and
add a direct main-path test with a mocked signature/app.

### P1 — Lifecycle receipt can never satisfy the verifier

`scripts/verify-stage-b-sandbox.py:75-80` requires
`lifecycle.no_orphaned_children == True`, but Swift's
`ChildLifecycleRecord` (`macos/stage_b/Sources/StageBSandboxRunner/Lifecycle.swift:16-27`)
does not encode a `no_orphaned_children` field, and the runner writes that
record directly in `RunnerAttestation`.  The assembler only copies/camel-case
maps fields and does not add this field.  Consequently a real
`runner.json` produces a receipt rejected as `ORPHAN_CHILD_EVIDENCE_MISSING`,
even after successful `waitForCompletion`; closure is structurally impossible
until the runner records an explicit observation (or the contract/verifier is
reconciled with a documented, explicit mapping).

### P1 — Assembler manufactures child observation from boundary label

`src/gate0/feasibility/macos_stage_b_receipt.py:74-75` sets
`child_value["observed"] = True` whenever `boundary == "APP_SANDBOX"`.
This violates its fail-closed contract and the module's own statement that it
never supplies security-positive defaults: a caller can provide only a label
and receive an affirmative observation.  Require an explicit boolean from the
worker instead; do not infer it from `boundary`.

### P2 — Python receipt contract is materially weaker than the advertised schema

`src/gate0/feasibility/macos_stage_b_contract.py:42-75` checks only that
filesystem `allow` and `deny` keys exist; it does not validate that `allow` is
an observed success object or that `deny` is an OS-boundary denial object.
Likewise most required evidence sections (`bundle`, `signing`, runtime/model/
ffmpeg, lifecycle, repeatability, prohibited actions) may be empty mappings in
`validate_stage_b_receipt`.  The CLI verifier fills some gaps, but direct users
of the contract/assembler can obtain a `SUCCEEDED` receipt with empty positive
evidence.  Either make the Python contract the single strict authority or
explicitly document/validate the narrower assembly boundary and test each
required subsection.

### P2 — JSON schema permits arbitrary unknown fields and probe keys

`schemas/gate0/stage-b-app-sandbox-receipt.schema.json` sets top-level
`additionalProperties: true` and uses `patternProperties: {".*": ...}` for
network probes.  This is inconsistent with a schema-complete, fail-closed
receipt: unknown security/probe claims are accepted by JSON-schema consumers,
while the Python verifier happens to iterate only its five names.  If the
schema is normative, use explicit probe properties and reject unknown fields,
or record why extensibility is intentionally allowed and ensure all consumers
share that policy.

## Checks

- `python3 -m pytest -q ...` for the Stage-B contract/receipt/sandbox/repeatability
  tests could not run: this lane's Python environment has no `pytest` module
  (`No module named pytest`).
- Static inspection was performed at base SHA
  `0f55e661d9b14cb213237f69a7792120727ec276`.

## Verdict

`NEEDS_WORK`: the controller has an immediate unbound-local crash, and the
Swift-to-receipt lifecycle shape cannot satisfy the fail-closed verifier;
additional assembler and schema strictness gaps should be resolved before
accepting a signed two-repeat PASS.
