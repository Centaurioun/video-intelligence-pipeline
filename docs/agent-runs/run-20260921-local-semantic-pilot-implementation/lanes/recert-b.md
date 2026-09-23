# Recertification B — local semantic pilot

## Identity and scope

```text
run_id=run-20260921-local-semantic-pilot-implementation
lane_id=recert-b
branch=agent/run-20260921-local-semantic-pilot-implementation/recert-b
base_sha=4ee0d93dc49c033bfe357ec10380d6667471cfc9
head_sha_before_memo=4ee0d93dc49c033bfe357ec10380d6667471cfc9
effective_model_reasoning=VERIFIED EFFECTIVE gpt-5.6-luna/medium
write_mode=REVIEW_ONLY
allowed_write_path=docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/recert-b.md
```

Review-only recertification of local model/offline enforcement, exact
authorization, fake-runtime separation, generation identity, and the C1 VFR
module-health ruling. No model, media, provider, or network execution was
performed and no implementation path was modified.

## Checks

- `python3 -m compileall -q src experiments/persistent_local_index tests/vip_fvs tests/gate3/test_fvs_synthetic.py`: PASS (exit 0).
- `git diff --check`: PASS.
- A focused `pytest` invocation was attempted but this lane's interpreter has
  no `pytest` module (`No module named pytest`); no dependency was installed.
- A standard-library/static probe confirmed that VFR local success requires
  nonempty module execution, equal executed/pass totals, no derived failures,
  and every recorded outcome `PASS`; it also confirmed generation identity
  changes when the processor digest changes.

## Findings

### R1 — Local model/offline boundary: PASS

`experiments/persistent_local_index/local_model.py` validates canonical
absolute model roots, exact weights and processor digests, frozen revision,
supported device, and `offline_only=True` before opening a runtime. The
runtime seam receives `local_files_only=True` and the expected revision, then
revalidates weights, processor assets, and revision after opening. MPS
unavailability fails closed; there is no CPU fallback. The CLI real-mode path
constructs this boundary through `open_local_model`, and the SigLIP adapter
uses local-only Transformers loading with remote code disabled. This closes
the prior processor/revision identity concern in the actual CLI path.

### R2 — Exact authorization and fake fallback: PASS

Real mode requires the owner authorization artifact plus explicit model root,
identity, revision, and weights inputs. The coordinator validates source path
and bytes, model root/revision/weights, index root, and output root before
runtime construction. `build_local_semantic_runtime` rejects a fake checked
runtime in real mode. Retrieval treats explicit embedding callables and a
semantic-space identity as authoritative—even if a compatibility fake flag is
left enabled—and otherwise requires an explicit fake request; no remote or
synthetic fallback is silently selected.

### R3 — Generation identity: PASS

`SemanticSpace` identity includes model, revision, weights, processor and
image-preprocessing digests, preprocessing contract, dimension, dtype, and
normalization. Generation identity additionally binds schema and sampling
policy. The static probe confirmed a changed processor digest yields different
space and generation IDs. Persisted generation compatibility is checked before
query, preventing vector reuse across incompatible semantic generations.

### R4 — C1 VFR module-health ruling: PASS after remediation

The current coordinator records each load-bearing Gate-3 module's subprocess
outcome, derives totals from the persisted collection, and sets
`module_evidence_healthy` only when at least one module executed, all executed
modules passed, no derived failures exist, and every record is `PASS` without
an error. The VFR `local_temporal_pass` condition now requires that health
predicate in addition to verifier, QC, and manifest checks. The VFR local slice
may therefore pass as a bounded temporal measurement while the receipt keeps
Gate-3 M3 independently `NOT_CLAIMABLE`; it cannot pass merely because a
module failed. The former cert-c C1 blocker is resolved.

## Boundary notes

OS-level egress denial was not independently exercised in this review-only
lane and remains `NOT_OBSERVED`; structural local-only controls pass. The
receipt's existing non-claim language remains appropriate: no real model,
protected/archive media, provider inference, or production export was run.

## Verdict

**RECERT-B PASS** — no load-bearing blocker found in the assigned controls;
C1 VFR module-health remediation is present and correctly keeps M3
claimability separate. Environment-limited pytest reproduction is recorded as
an evidence limitation, not a code failure.

candidate_files_changed=NONE (memo only)
details_persisted=YES
