# Lane i — real-source FVS receipt analysis

## Preflight (recorded before substantive review)

```text
repository_root=/Users/yusuf/.codex/worktrees/real-fvs-i-receipt-analysis/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-i-receipt-analysis/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/i-receipt-analysis
base_sha=b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
head_sha=b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-source-fvs-implementation/lanes/i-receipt-analysis.md
effective_model=gpt-5.6-luna
reasoning=medium
```

Preflight is valid: the assigned isolated worktree and branch are not
canonical `main`, and the observed starting SHA equals the supplied base. No
real media, provider, or model was opened or executed.

## Task and review boundary

Review the current receipt/QC/verifier primitives and specify a distinct
`vip_fvs.real_receipt` contract and test matrix for the authorized developer-
local real-source FVS run. This is analysis only; no implementation, schema,
fixture, or runtime change is proposed in this lane.

## Files and evidence inspected

- `src/vip_fvs/coordinator.py`: synthetic receipt is produced by the concrete
  synthetic service; the coordinator authorizes real mode before runtime
  construction but does not itself define a real-run receipt.
- `src/vip_fvs/pilot_authorization.py`: exact ten-field owner authorization,
  source/model/index/output path binding, and pre-use source/model digest checks.
- `src/vip_fvs/pilot_report.py`: synthetic-only report builder; deliberately
  rejects `synthetic=False`, so it must not be reused as a real receipt.
- `src/vip_fvs/source_adapter.py`: `SourceBinding` separates logical revision,
  source bytes digest, inventory digest, policy reference, and custody state.
- `src/gate3/receipt.py`: persisted Gate-3 receipt has verifier, measurement,
  resource, discriminating-VFR, run-manifest inventory, and module execution
  gates, but its contract is synthetic Gate-3/M1 and includes non-claims such
  as no real-media execution.
- `src/gate3/qc.py`, `src/gate3/verify.py`, `src/gate3/runmanifest.py` and
  `src/gate3/discriminating.py`: useful independent evidence primitives and
  digest/attempt-binding checks; their Gate-3 receipt semantics must remain
  separate from a real-source pilot receipt.
- `tests/vip_fvs/integration/test_vertical_slice.py` and
  `tests/vip_fvs/adversarial/test_receipt_qc_fail_closed.py`/
  `test_closure_blockers.py`: existing synthetic receipt readback, digest
  stability, tamper, QC, and persisted-evidence coverage.
- `docs/experiments/2026-09-21-local-semantic-real-pilot-report.md`,
  `docs/agent-runs/run-20260921-local-semantic-real-pilot/ledger.md`, and
  `normalized-results.json`: historical real-pilot evidence packet. It reports
  one authorized source/model, 59 rows, seven frozen queries, byte-identical
  repeat query results, seven measured source-native refinements, and
  structural local-only controls. It does not establish visual observation,
  exact boundaries, Gate-1 quality, archive generalization, or OS-level
  egress denial.

## Findings

### 1. A real receipt must be a separate namespace and schema

The existing `vip_fvs.receipt.v1` is an orchestration receipt for the
synthetic vertical slice and sets `scope=LOCAL_SYNTHETIC_ONLY`. The Gate-3
receipt explicitly says `no real-media execution` in `NON_CLAIMS`. Reusing or
silently widening either contract would make a synthetic claim appear to be
real evidence and would erase the distinction between a pilot observation and
a Gate-3 maturity receipt. Proposed new schema: `vip_fvs.real_receipt.v1`.

The real receipt should carry a fixed scope marker such as
`DEVELOPER_LOCAL_REAL_SOURCE_PILOT` and `synthetic: false`, while retaining
`export_eligible: false`, `gate_promotion_eligible: false`, and explicit
non-claims. The schema version must be checked on readback; unknown versions
must fail closed.

### 2. Receipt identity must bind the complete authorized run, not a report scalar

Required identity/provenance envelope:

```text
schema
receipt_id
run_id
attempt_id
source: {path_locator, revision_id, source_sha256_before,
         source_sha256_after, size_bytes, mtime_ns_observed,
         inventory_digest, custody_state}
authorization: {authorization_ref, authorization_digest, purpose,
                allowed_stages, policy_decision_ref}
model: {identity, model_root, revision, weights_sha256, processor_digest,
        semantic_space_id, device, runtime_identity}
config: {sampling_policy_digest, query_set_digest, rubric_digest}
artifact_digests: {index_manifest, query_results, refinement, report}
stage_status: {authorization, inventory, index, query, refinement, report}
coverage: {source_count, index_rows, query_count_configured,
           query_count_observed, refinement_count, ...}
NOT_OBSERVED: [...]
non_claims: [...]
```

The receipt must bind every artifact to the same `run_id`/`attempt_id`, exact
source digest, model contract, semantic space, config/rubric digests, and
authorization digest. It must preserve both pre- and post-processing source
hashes; equality is an observed invariant, not a replacement for source
identity. A path alone is only a locator. A digest alone is content identity,
not ownership/consent/authorization.

Do not put raw media, model weights, thumbnails, or full result payloads into
the receipt. Store immutable artifact references plus SHA-256 and byte counts.

### 3. Status and evidence class must remain orthogonal

The receipt should use namespaced stage statuses (`SUCCEEDED`, `PARTIAL`,
`FAILED`, `BLOCKED`) and an overall `PASS`/`FAIL`/`BLOCKED` disposition only
after all required artifact bindings validate. Retrieval rankings and anchor
labels are not technical evidence classes: a frozen anchor label is
`EDITORIAL_INFERENCE`; integer source PTS/timebase and digest equality are
`MEASURED`; model similarity/ranking is `MATCHED`. `NOT_OBSERVED` is reserved
for unavailable controls such as visual review or OS-level egress denial and
must never be converted to zero, `MISS`, or `PASS`.

The receipt should preserve per-query rows (query ID/text digest, result
artifact ref, label, label evidence class, denominator, and status), while
rejecting a summary count that cannot be recomputed from those rows. Seven
`STRONG` labels may be recorded as observed pilot evidence, but must not be
called a benchmark pass or Gate promotion.

### 4. Independent readback is essential

Receipt construction should be a pure persisted-artifact consumer. A separate
readback/verify function should:

1. parse the versioned receipt and reject unknown/malformed fields;
2. recompute every referenced artifact digest and require path containment in
   the authorized output root;
3. re-read authorization and compare its digest and exact source/model/index/
   output bindings;
4. require source SHA-before == source SHA-after == authorized digest;
5. check the run/attempt IDs, semantic-space/config/rubric digests, row and
   query counts, and all stage statuses;
6. reject summary metrics that disagree with per-query/per-refinement rows;
7. emit `PASS`, `FAIL`, or `BLOCKED` plus stable failure axes and
   `NOT_OBSERVED` rather than throwing away partial evidence.

This is analogous to `gate3.receipt.verify_verifier_report` and
`manifest_inventory_errors`, but must not require Gate-3's synthetic
discriminating VFR axis or Gate-3 module-suite inventory. Conversely, the
real receipt cannot trust `pilot_report.py` because that builder hardcodes
synthetic scope and rejects real mode.

## Proposed contract invariants

Acceptance (`status=PASS`) requires all of the following:

- authorization is valid and its digest/reference is present;
- exactly one authorized source revision is named; source is regular local
  file; before/after SHA-256 equal the authorization digest;
- model identity, revision, weights digest, processor/config digest, runtime
  identity, and semantic-space ID are present and match the authorized run;
- index/query/refinement/report artifacts are present, digest-recomputed, and
  rooted under the authorized output/index roots;
- all required stages completed; no artifact or query coverage gap is hidden;
- repeatability evidence is represented as an explicit comparison artifact,
  with byte-identical results asserted only when actually observed;
- source-native refinements carry integer PTS, timebase, stream identity,
  measured source digest, endpoint rule, and `nominal_fps_arithmetic=false`;
- summary counts and proceed signal recompute from frozen per-query records;
- receipt is export-ineligible and makes no Gate promotion claim.

`PARTIAL`/`BLOCKED` receipts should still be serializable and useful. They
must retain failures and absent evidence. Examples: no visual review,
provider/cloud behavior, OS-level egress denial, exact boundary accuracy,
archive generalization, and Gate-1 benchmark validity should remain
`NOT_OBSERVED` or explicit non-claims, not inferred from technical success.

## Distinct test coverage to add

The implementation lane should add a new `tests/vip_fvs/real_receipt/` (or
equivalent unit/integration/adversarial split) without weakening current
synthetic tests:

### Contract/unit

- valid minimal real receipt round-trips with schema/scope/status checks;
- missing/extra field, unknown schema, wrong type, malformed SHA, duplicate
  query ID, duplicate stage, and invalid evidence class fail closed;
- synthetic receipt or `synthetic=true` cannot enter real receipt verifier;
- `NOT_OBSERVED` rows have null observation values and are not counted as
  `MISS`, zero, failure, or a quality denominator;
- anchor labels recompute from frozen PTS/timebase and rubric, without nominal
  FPS arithmetic; counts/proceed signal reject mismatches;
- typed identity rejects path-only identity, content digest as revision ID,
  bool/float stream indices, and mismatched run/attempt/config/space IDs.

### Artifact/integration

- a fixture real-pilot artifact set builds a `PASS` receipt without opening
  media or models in the test process;
- independent subprocess readback succeeds after coordinator exit;
- tampering source, authorization, model digest, index/query/refinement/report
  artifact, or receipt reference yields a stable failure axis;
- relocating a referenced artifact outside authorized roots is rejected even
  when its digest is unchanged;
- missing query, partial query result, missing refinement, or failed stage
  yields `PARTIAL`/`BLOCKED`, never a passing summary;
- repeated query artifact comparison is byte-identical only when bytes really
  match; ranking-only equality must not be reported as byte identity.

### Adversarial/provenance

- source changes between pre/post hashing; symlink/path substitution;
- authorization digest or path changes after processing;
- forged aggregate `STRONG=7`, `query_count=7`, or `proceed_signal=PASS`
  without attributable per-query rows;
- forged `source_native` timestamps from semantic seconds or nominal FPS;
- visual/audio/editorial labels misclassified as `MEASURED`;
- fake `network_guard=PASS` when the only evidence is structural offline
  configuration; preserve `NOT_OBSERVED` for untested OS enforcement;
- artifact digest collision in a caller-supplied summary (recompute from
  named bytes, as current Gate-3 inventory does);
- receipt from another run/attempt or another authorization cannot be joined
  by matching source digest alone.

## Non-claims and boundaries

The receipt must state, at minimum: no Gate-1 benchmark/promotion; no exact
scene boundary or frame-accurate cut; no archive-wide quality/generalization;
no visual observation unless separately performed; no provider/cloud claim;
no OS-level egress-denial claim unless measured; no production export; no
ownership/consent inference from content digest. The previously observed pilot
may report `provider_network_activity=NO_OBSERVED` and
`network_guard=STRUCTURAL_LOCAL_ONLY`, but must not upgrade those to a measured
OS-level denial.

## Recommended disposition

`NEEDS_IMPLEMENTATION`: introduce a dedicated real receipt builder/verifier
and persisted artifact contract. Reuse low-level digest, source-binding,
source-native timing, and independent readback patterns from existing modules,
but keep the namespace, status semantics, non-claims, and test matrix distinct
from `vip_fvs.receipt.v1` and `gate3.receipt`.

## Checks run

```text
git status --short --branch                         # clean at preflight
git rev-parse HEAD                                  # b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
rg -n 'receipt|QC|verifier|real|pilot' src tests docs # targeted source/evidence inventory
```

No pytest, model load, media decode, network request, or provider call was
performed. No canonical source file was changed.

## Candidate files changed

Only this lane memo; no production or test files.

## Final verdict

`NEEDS_IMPLEMENTATION`: the existing receipt/QC/verifier primitives provide
good reusable fail-closed patterns, but no distinct real-source receipt
contract exists. A new `vip_fvs.real_receipt.v1` must bind authorization,
source/model/config identity, persisted artifact digests, per-query and
per-refinement coverage, repeatability, and explicit non-claims, with
independent readback and adversarial tests. Real media/provider/model execution
was not performed in this review.
