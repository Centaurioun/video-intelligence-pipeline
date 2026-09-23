# Task 4 implementation review

- Run: `run-20260921-real-source-fvs-integration-implementation`
- Lane: `review-task4`
- Reviewed commit: `a21d0db651d0afc6d9b2a971e24e3b74df6088e7`
- Base: `28d499048888c16175b9d373226c015431e98ecb`
- Effective executor: Codex `gpt-5.6-luna`, reasoning `medium`
- Scope: review-only; no product-source edits

## Summary

**Verdict: REJECT pending remediation.** The implementation has a sound narrow
decision/persistence boundary: the envelope is closed and canonical, the three
decision classes are mapped correctly, human/rationale/revision validation is
fail-closed, the pins and `EDITORIAL_INFERENCE` class are persisted, the
original bundle remains untouched and awaiting editorial decision, and no
`real_plan` import or plan construction is present. The focused tests could
not execute because this runtime has no `pytest` module; `py_compile` passes.

One blocker violates the explicit accepted-sub-interval contract, and one
non-blocking gap weakens supersession semantics.

## Findings

### 🔴 Blocker — accepted sub-interval is not bound to the reviewed refinement

`src/vip_fvs/human_decision.py:91-94` only checks that
`accepted_sub_interval_ref` is a non-empty string. `create_human_decision`
therefore accepts arbitrary values such as raw tick/semantic interval text or
a reference to a different refinement while still allowing `decision_class=
ACCEPT`. This violates the Task 4 contract: ACCEPT may refer only to the
already-reviewed binding refinement/interval; a new/different timing choice
must require `MODIFY` and a new ReviewBundle.

**Why:** A caller can create an apparently accepted decision that retargets
timing outside the bundle's reviewed refinement, undermining the review gate
and allowing later planning to consume an unreviewed interval.

**Suggestion:** Derive the one permitted reviewed interval reference from the
sealed bundle and accept only an exact match (or reject the optional field if
the bundle has no canonical interval-reference field). Reject raw interval
objects/ticks, semantic coordinates, and references to any other refinement;
add focused tests for reviewed-ref accepted, raw ticks, semantic interval,
and different-ref cases.

### 🟡 Suggestion — supersession is shape-checked but not enforced/resolved

`src/vip_fvs/human_decision.py:95-96` validates `supersedes` only as a
64-character lowercase digest. The constructor does not require it when a
changed decision is replacing an earlier decision, and readback never
resolves the referenced prior artifact or verifies that it belongs to the
same bundle/decision lineage. Consequently a changed rationale/class/principal
can be persisted as a new artifact without an explicit supersession link, and
an arbitrary unrelated digest is accepted when a link is supplied.

**Why:** The contract requires immutable changed decisions to explicitly
supersede the prior decision; a bare digest shape does not establish that
provenance.

**Suggestion:** Keep same-digest save idempotent and different-digest paths
immutable, but require/validate an explicit prior decision digest for a
replacement workflow (or provide a dedicated superseding-save API that loads
and checks the prior artifact's bundle and lineage). At minimum, document the
caller obligation and add readback tests that preserve the prior artifact and
round-trip `supersedes`.

## Contract checks that passed by inspection

- Exact `ACCEPT`/`REJECT`/`MODIFY` mapping; REJECT and MODIFY are planless.
- `principal_kind=human`, non-empty rationale, positive non-bool revision,
  digest-shaped bundle/refinement/source pins, and fixed
  `EDITORIAL_INFERENCE` class.
- Canonical five-field envelope, digest verification, closed payload, atomic
  write, same-digest idempotence, and different-digest refusal at one path.
- `load_human_decision(..., bundle_path=...)` re-resolves the sealed bundle,
  checks both bundle pins, and preserves `AWAITING_EDITORIAL_DECISION`.
- No `real_plan`, synthetic plan builder, or plan artifact import/call occurs
  in the reviewed module.

## Verification

- `PYTHONPATH=src:experiments:. /opt/homebrew/bin/python3 -m py_compile src/vip_fvs/human_decision.py` — PASS
- `PYTHONPATH=src:experiments:. /opt/homebrew/bin/python3 -m pytest tests/vip_fvs/unit/test_human_decision.py tests/vip_fvs/integration/test_editorial_resume.py` — BLOCKED by environment: `No module named pytest`
- Static scan for `real_plan`, `build_edit_plan`, and `editorial_plan` in the
  reviewed module — PASS (no matches)

## Handoff

Status: `REJECT_NEEDS_REMEDIATION`

The parent should address the 🔴 accepted-sub-interval binding before
integration. The 🟡 supersession item should be resolved or explicitly
bounded in the public API/tests. This memo is the sole review artifact for
this lane.
