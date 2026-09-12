# T02 review lane

Preflight tuple: run=run-20260912-issue12; lane=t02-review; base=0c557d38723d953c6ef6091d1b141d18ab669d89; head=ba2946ca14fbab21c1d5d7e820d012fb6d99f885; model=gpt-5.6-luna; reasoning=medium; mode=review-only; allowed-write=this memo only.

## Review status

Complete.

## Scope and evidence

Reviewed the complete candidate diff with:

```text
git diff --find-renames --find-copies 0c557d38723d953c6ef6091d1b141d18ab669d89 ba2946ca14fbab21c1d5d7e820d012fb6d99f885 -- src/gate0/inventory.py src/gate0/policy.py src/gate0/stages/inventory.py src/gate0/stages/prepare.py tests/gate0/integration/test_inventory_policy.py tests/gate0/fixtures/golden/inventory.json
```

Focused command: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_inventory_policy.py -q` → `7 passed`.

Regression command: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` → `48 passed`.

Manual output inspection showed that `stages.inventory.inventory()` writes three files, but the source manifest is a `{records, revision_ids}` wrapper and no artifact envelopes are emitted. The discovery JSONL row contains the normal authorization fields plus the scalar policy FK (no embedded decision object), while the policy JSONL has the decision record.

## Findings

### 🔴 Blocker — resolved stream selection is not persisted in the T02 handoff

The plan requires T02 to resolve a non-null `RevisionRef.selected_stream_index` and `selection_source`, so T05 cannot infer or change the stream later. `build_inventory()` computes `(selected, selection_source)` (inventory.py:74-87) but stores it only in the extra, non-contract `InventoryPayload.selected_streams` field (inventory.py:38,93). The serialized source record contains `stream_refs` but neither the resolved selected index nor selection source, and this candidate defines no `RevisionRef` at all. Consequently, a downstream extractor cannot consume the immutable T02 selection; it must reselect or inspect an unbound list of streams. This violates the T02 card and the normative handoff at plan lines 278-281 and 399-406. Persist a typed `RevisionRef`/resolved selection in the canonical T02 payload/record before accepting this lane.

### 🔴 Important — publication is not atomic across the discovery artifact set and does not perform the claimed FK validation

`stages/inventory.py:19-28` writes policy, source, and authorization files one at a time with independent temporary replacement. A write/replace failure after the first file leaves a partial candidate output directory, contrary to the card's atomic-publication requirement. The comment says publication occurs after “all foreign-key checks,” but no cross-file validator is called; the stage only constructs records and then writes them. The v1.1.1 erratum requires the decision ID to exist exactly once, exact ordered scope, ALLOW/DISCOVER purpose, exact allowed artifact types, and both discovery envelopes to carry the same FK before publication. Add a pre-publication validation boundary and an atomic set commit/rollback so a failed candidate leaves no processing/discovery outputs.

### 🟡 Important — stage output is outside the closed typed stage contract

The plan defines `InventoryPayload{source_records, discovery_records, inventory_digest}` and the closed `StageResult` union. This candidate adds `policy_decision` and `selected_streams` to `InventoryPayload` and returns an ad-hoc mutable `InventoryResult` class from `stages/inventory.py:29-35`, rather than the shared typed stage result. These extra fields are not merely internal: the selected-stream data is the only place the resolved stream exists, yet it is not serialized. Integrate with the shared T01 types (or make a clearly typed extension only where the plan permits it), keeping policy serialization owned by `policy_decisions.jsonl` and the decision reference available to the later stages through the canonical record.

### 🟡 Suggestion — emitted files are not independently valid named artifacts

`source_manifest.json` is emitted as a wrapper containing all records and `revision_ids`, while the source schema's owning record is a single `occurrence_revision` envelope; no artifact envelope with `policy_decision_id` is emitted for either discovery artifact. This may be acceptable as an intermediate stage payload only if the canonical publisher later wraps/normalizes it, but the current `output_root` API presents these files as published artifacts and the card promises valid manifests. Add a test that runs the stage publication through the T01 schema/FK validator and either emit the exact contract now or explicitly keep this API non-publishing until the shared artifact publisher is integrated.

### 💭 Minor — tests do not cover the load-bearing publication and cardinality paths

The seven focused tests cover in-memory authorization, one revision, source bytes, and stream ambiguity. They do not exercise `output_root`, exact one-decision/many-authorization cardinality, missing/unknown/scope-mismatch FK, expired policy during publication, atomic cleanup on write failure, or source manifest/schema validation. The green result is therefore honest for the helper behaviors but not evidence for the full T02 card.

## Verdict

Spec compliance: **FAIL** (the unresolved selected stream is a downstream correctness dependency; publication/FK contract is incomplete).

Code quality: **NEEDS WORK** (small, readable helpers and good source immutability check, but ad-hoc stage result and non-atomic publisher undermine integration safety).

Overall: **BLOCKED / NEEDS WORK**. Do not integrate this candidate without addressing the two blockers and re-running focused contract tests.

NOT_OBSERVED: real media/ffprobe execution, archive-scale behavior, provider/model/cloud/network behavior, and the repository's requested T02-specific verifier flags (the current verifier exposes no `--inventory`/`--selected-stream` options).
