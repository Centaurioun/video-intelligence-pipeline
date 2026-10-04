# G01 Candidate Evidence Contract Reconciliation

**Task:** `G01-CANDIDATE-EVIDENCE-CONTRACT-RECONCILIATION-DESIGN`
**Status:** `DESIGN_PROPOSAL_AWAITING_OWNER_APPROVAL`
**Design-only scope:** reconcile the evidence contract between completed G01 root candidates and `convergence-matrix.v1`. No implementation or future-root evidence is created here.

## Decision summary

Adopt Family A: a separately versioned, immutable **G01 Root Candidate Handoff v1** for each verified root closure. Keep the generic terminal receipt and Atlas contracts unchanged for this reconciliation. Keep `convergence-matrix.v1` unchanged. The G01 writer must consume six explicitly selected handoff refs, validate each record and its evidence, then copy the normalized values into the existing matrix fields.

The handoff is created only after exact candidate verification and controller disposition. It is a historical closure record, not an Atlas current-state view. Re-repair or a fresh closure after the prior record is no longer eligible creates a new generation ID and a new handoff that supersedes the prior one; neither record is rewritten.

This recommendation does not create handoffs or candidate placeholders for roots that do not yet have evidence.

## Contract gap and evidence basis

The approved G01 design requires `candidate_generation` to be a non-empty string sourced from the terminal receipt/Atlas handoff, never inferred from a branch. It also requires candidate commit/tree and base identity, changed paths, consumed/produced contract fingerprints, explicit stale-base status plus a compared integration-head SHA and evidence, exact feature-review evidence, Problem/delta refs and digests, and immutable evidence refs.

The generic terminal receipt names `CANDIDATE_GENERATION`, `CONTRACT_DELTAS`, `PROBLEMS`, and `DURABLE_HANDOFF`, but does not define a normalized generation-ID string or stale-base comparison/evidence contract. The Atlas stores `candidate_generation: null` before generation and has current node state rather than a complete immutable G01 closure record. Existing candidate-generation values elsewhere include objects. The current evidence inventory has only partial committed evidence for H3-B05; the other five root candidates do not exist. These facts make generation inference or matrix-time evidence creation unacceptable.

The approved schema already has the necessary normalized fields. Its candidate object requires a non-empty string `candidate_generation`, `base_sha`, `changed_paths`, consumed and produced contract fingerprints, `stale_base` with status/compared head/evidence ref, `compared_integration_head_sha`, immutable Problem/delta refs with SHA-256, non-empty evidence refs, feature-review ref/digest, owner, and allowed action. Thus the missing contract is the durable source and selection protocol, not the matrix shape.

## Family evaluation

### A. Dedicated immutable G01 Root Candidate Handoff — recommended

Each exact root closure gets one committed, versioned record after candidate verification and controller disposition. It contains the normalized fields, binds them to the verified commit/tree, and carries immutable refs/digests to the supporting terminal receipt/handoff, review, stale-base evidence, Problem/delta inventory, and contract snapshots. The G01 matrix normalizer reads this record as the source of truth.

This keeps G01-specific semantics at the G01 boundary, leaves root receipts historical, avoids mutable Atlas state as evidence, and supplies a stable record even if a branch or current node later changes. It also provides a clear place to record supersession without rewriting older evidence. Its costs are one narrow artifact format, one verifier/selection rule, and a closure commit per root. These costs directly correspond to the missing evidence fields.

### B. Extend the generic terminal receipt contract — reject for this gap

Making every terminal receipt carry G01-normalized generation, stale-base, compared-head, evidence refs, contract snapshots, and byte-bound Problem/delta refs would burden unrelated remaining-work tasks with fields they do not consume. Requiring them universally would cause broad compatibility and migration work; making them optional would leave ambiguity about when absence means “not applicable,” “not observed,” or “not yet produced.” It would also tempt edits to historical receipts, which are prohibited here.

A versioned optional extension could reduce direct compatibility breakage, but would still make a generic receipt the owner of G01-only semantics and would not solve exact six-root selection or supersession by itself. The generic receipt should retain its compact fields and may point through `DURABLE_HANDOFF` to the root-specific record. No receipt-template change is proposed.

### C. Expand Atlas `candidate_generation` into the full identity contract — reject

Atlas is a mutable current scheduling/state document; its pre-generation values are intentionally null. Putting complete candidate evidence there couples G01 to mutable current-state materialization and encourages overwriting prior generations during repair. A history array plus current pointer could preserve history, but would turn a broad Atlas schema/state lifecycle into the evidence ledger and still require a rule for selecting and freezing the six exact records. It is broader than the evidence gap and unnecessarily changes Atlas semantics.

### D. Change matrix `candidate_generation` from string to object — reject

An object could carry the ID and handoff locator, but changing a field inside `convergence-matrix.v1` breaks the approved closed schema and consumer contract. A clean change requires a new schema/version and updates to writer, verifier, fixtures, and G02 binding. It does not itself bind stale-base comparison evidence, Problem/delta bytes, contract snapshots, or supersession. The current string can remain the exact explicit `generation_id`; the matrix's existing `evidence_refs` can bind the handoff bytes.

### E. Derive `generation_id` from candidate SHA — reject

Candidate SHA identifies commit content/history, not the explicit closure generation required by the contract. Re-verification, a changed review/disposition, or a same-tree reclosure can create distinct governed closure events for one SHA. Deriving the ID would silently infer identity from content and conflate those events. A candidate SHA remains a separate mandatory field and binding.

## Proposed Root Candidate Handoff v1 contract

The future artifact is a UTF-8 JSON object with a closed, versioned envelope: `schema_version: "g01-root-candidate-handoff.v1"`, `artifact_kind: "G01_ROOT_CANDIDATE_HANDOFF"`, and the fields below. This proposal does not create its schema or implementation.

### Identity and provenance

- `generation_id`: an explicit structured string `g01-root-generation/<TASK_ID>/<8-digit-ordinal>`, such as `g01-root-generation/H3-B05/00000001`. The ordinal is the next positive sequence number in that root's complete immutable closure history. The task ID makes values distinct across the six frozen roots. It is an identity, not a hash or alias for the branch, commit, tree, run name, or timestamp. The exact string is copied to matrix `candidate_generation`.
- `task_id`: exactly one member of the frozen G01 root set.
- `candidate_sha`, `tree_sha`, `base_sha`: full Git object IDs. The verifier resolves the commit, checks its tree, and binds the declared base to immutable candidate-generation evidence.
- `changed_paths`: sorted unique repository-relative paths recomputed from the declared base and candidate and compared exactly with the source handoff.
- `owner`: exact controller/root owner identity from the governed handoff.
- `allowed_mechanical_action`: the existing closed `NONE` or bounded-action vocabulary, copied from explicit disposition evidence; absence never implies permission.
- `created_by`, `created_at`, and `disposition_ref`: controller identity, recorded closure time, and immutable evidence for the decision to publish this closure. Time is descriptive; it never defines identity or ordering by itself.
- `prior_ledger_head_sha`: the exact immutable commit SHA containing the last accepted handoff for this root, or null only for a pinned initial snapshot proving the history is empty. For later records, this commit must be an ancestor of the exact candidate commit and of the new handoff-record commit.
- `prior_publication_checkpoint_ref`: immutable ref/digest for the parent controller's latest accepted publication checkpoint for this root, or a pinned empty-history checkpoint for the first generation. This checkpoint is stored in the controller's durable run-state history outside the root's mutable execution-branch ref.

### Generation-ID semantics and creation point

The authorized root controller/verifier assigns the next per-root ordinal only after it has verified the exact candidate SHA/tree, base and changed paths, contract snapshots, feature-review state, stale-base evidence, Problem/delta inventory, and terminal receipt/handoff, and after the root's controller disposition is recorded. It then writes the structured ID and commits the handoff as a new immutable repository artifact. This record commit does not change the candidate SHA/tree being described.

Re-reading an already accepted closure reuses its existing handoff and ID. A re-repair, reopened candidate, changed evidence/disposition, or fresh closure required after stale-base movement creates a new ordinal and a new handoff. The new record names the prior same-root handoff in `supersedes` with an immutable ref/digest and records that handoff's containing commit SHA as `prior_ledger_head_sha`, plus the controller's immutable `prior_publication_checkpoint_ref`. After the handoff record is committed, the parent controller writes a separate append-only publication checkpoint to its durable run-state history, recording the exact handoff commit SHA, generation ID, candidate SHA/tree, and resulting root-ledger head. This checkpoint is outside the root execution-branch ref and becomes the required input to the next allocation. Ordinal assignment is serialized by the root's authoritative closure ledger and uses the next number after the maximum in its complete pinned history. Before allocation, the publisher must prove its expected prior head from the latest parent checkpoint and prior immutable handoff or, for the first record, from a pinned empty-history checkpoint; require that prior head to be an ancestor of the exact candidate commit, and require the candidate commit to be the local root-branch tip being closed. Before publishing the new handoff record, fetch the designated remote root branch and require its tip to be an ancestor of the candidate commit; then publish the handoff commit as a non-force fast-forward descendant and fetch-verify the exact new tip when push authority exists for that assigned execution branch. If push authority is absent, do not claim remote durability; the independent controller checkpoint still pins the exact local Git commit. If the expected checkpoint is unavailable, disagrees with the supplied handoff, or the prior handoff is not in candidate ancestry, the branch is behind/diverged/replaced, or an authorized push is not fast-forward safe, fail closed and do not infer a shorter history or reset the ordinal. The idempotency key is the exact tuple `(task_id, candidate_sha, tree_sha, base_sha, disposition_ref, closure-evidence-set-digest)`: if the tuple already has an accepted record, return it; if a concurrent attempt differs in evidence or disposition, reject the competing publication until the controller resolves it as a new closure that explicitly supersedes the prior record. The `<TASK_ID>/<ordinal>` structure guarantees distinct IDs across all six frozen roots when task IDs and per-root sequences are validated. No ID is generated from branch names.

### Stale-base comparison

The closure record must name the **approved integration-target identity** and record its exact resolved commit in `compared_integration_head_sha`. Resolve that target from the G01-approved task/launch authority, not from an agent's branch choice. If that identity or exact head cannot be established from governed evidence, do not issue a handoff.

At closure, fetch/observe the named target, resolve its full commit SHA, verify the candidate base object, and compare by exact equality. `CURRENT` is permitted only when `base_sha == compared_integration_head_sha`; every other relation (behind, divergent, or ahead) is `STALE`. This deliberately conservative rule avoids treating ancestry alone as freshness. Record the comparison procedure, target identity/ref, resolved SHA, observation result, and exact evidence ref/digest. Re-resolve the target before publishing; if it moved during closure, discard that in-progress closure and repeat verification against the new exact head.

Each root handoff records the exact target commit observed at that root's closure; it is a historical comparison, not a promise that the target will never advance. The approved target identity must be the same across roots, while comparison-head SHAs may differ if the approved target advanced between closures. The G01 writer copies each status/head pair exactly and never recomputes freshness. A stale candidate may still be analyzed in the matrix as the approved design explicitly includes this status; `STALE` never licenses integration. A target movement after closure is handled at the consuming integration preflight, which must compare the candidate base with the then-current exact target head and stop if they differ. If a fresh closure is required, reverify/reclose and issue a superseding handoff. This preserves the stale-base check without making freshness an undocumented matrix-generation precondition.

### Immutable Problem/delta binding

`problems` and `deltas` are sorted unique arrays of stable IDs, each paired with a typed immutable locator and SHA-256 of the exact bytes. The verifier resolves each Git blob/repository artifact, recomputes the digest, and verifies the ID and root/generation scope inside the referenced content. Reusing an ID with changed bytes is a new immutable revision and must be represented by the new ref/digest; the old handoff remains unchanged. A mutable path or ID-only link is insufficient.

The handoff also includes a `problem_delta_inventory_ref` and digest: an immutable closure inventory that lists every applicable Problem and delta for this root generation. Explicit empty arrays are valid only when that inventory proves the complete set is empty. This avoids interpreting omitted/unscanned state as “none.” Matrix Problem/delta refs are copied from the selected handoff byte-for-byte.

### Contract snapshot binding

`consumed_contracts` and `produced_contracts` are sorted unique `(contract_id, fingerprint)` arrays. A `contract_snapshot_refs` object points to immutable snapshots for launch-time consumed contracts and candidate-produced contracts, each with object locator/revision and SHA-256. The handoff's normalized arrays must equal the snapshots exactly. Consumed snapshots bind to the launch/terminal handoff inputs; produced snapshots bind to exact candidate-tree outputs. Empty sets are supported only by an explicit empty snapshot. Matrix normalization copies arrays without consulting the current Atlas or contract registry.

### Receipt, review, and supporting evidence

`terminal_receipt_refs` binds the original terminal receipt/handoff bytes by immutable locator, source identity/revision, and digest. The handoff records but never edits those sources. `feature_review` records the exact reviewed candidate SHA/tree/generation binding when a review exists, or the approved explicit pending/not-observed value when it does not, with an immutable ref/digest to the record supporting that state. The handoff never infers approval from absent review evidence; use only the status value expressly allowed by the approved G01 core/spec.

`stale_base` contains explicit status, `compared_integration_head_sha`, and immutable comparison evidence. `evidence_refs` is non-empty and includes the receipt/handoff, exact candidate identity evidence, feature-review record, stale-base evidence, Problem/delta inventory and individual records, and both contract snapshots. Every ref is resolvable and content digest checked. The handoff itself is a Git blob; the matrix evidence refs include its exact blob locator and SHA-256.

## Relation to Atlas and terminal receipt

The generic terminal receipt remains as-is. Its `CANDIDATE_GENERATION` remains a compact, task-local descriptive field; the root handoff's explicit structured ID is the normalized G01 generation identity. The receipt's `DURABLE_HANDOFF` may point to the new artifact after it exists, but historical receipts are not rewritten. Where a historical receipt predates the root handoff, the new handoff immutably references it.

Atlas remains the mutable scheduler/current-state view. Its `candidate_generation` may remain null before generation or use its existing representation for other tasks. G01 neither expands nor treats Atlas's mutable node value as the authoritative source of the selected root generation. Any Atlas pointer is only a discovery hint; it cannot override the exact handoff ref selected for a matrix attempt.

## Supersession and six-root selection

Handoffs are append-only. The authoritative closure history for each root is the append-only handoff ledger committed on that root's designated execution branch. The parent controller's publication checkpoints independently pin each accepted resulting ledger head; the next publisher must match the latest checkpoint before allocating an ordinal. The G01 selection input pins the exact ledger-head commit SHA, checkpoint ref/digest, and repository/artifact revision; the selector enumerates every handoff in that immutable tree for the root, validates the complete `supersedes` chain, `prior_ledger_head_sha` ancestry links, checkpoint-to-handoff bindings, and per-root ordinal sequence, and requires exactly one unsuperseded leaf. A mutable branch name is only a lookup hint and is never the history boundary. If the full ledger snapshot, its independent checkpoint, or expected prior-head continuity cannot be resolved or validated, selection fails closed. A successor includes `supersedes` refs for earlier same-root handoffs and explains why the former closure is no longer eligible. No prior bytes are rewritten or deleted. A failed candidate with no verified exact closure receives no successful handoff; a blocked attempt may be recorded in ordinary task evidence but cannot stand in for a root closure.

The G01 launch/writer input must explicitly name one immutable handoff ref/digest and the exact root-ledger-head commit SHA for each frozen root, in Frozen Core order: `H3-A07`, `H3-B05`, `H3-C05`, `H3-D05`, `H3-E05`, `H3-F03`. Do not glob directories or choose the latest file/branch/Atlas pointer. The selection-manifest commit is the G01 attempt's linearization point: it freezes the complete six ledger snapshots and selected leaf handoffs. The writer validates that immutable snapshot, writes the matrix from exactly those bytes, and records the manifest and all six handoff blobs in matrix `evidence_refs`; later ledger advancement creates a new history state and does not mutate this matrix attempt. The writer never refreshes status from mutable refs during matrix creation. Before any G02 integration, its preflight must re-resolve the approved target and each root's authoritative ledger head, verify the exact selected handoff and every supporting evidence digest against the pinned manifest/ledger bytes, and determine whether that selected handoff has since been superseded. If the target moved or the selected handoff is superseded, stop; never silently substitute a newer handoff. A new selection/matrix is needed for newer generations. The selector also verifies task identity, exact candidate/tree/base, unique generation IDs across the complete ledger histories for all six roots, common approved integration-target identity, exact stale-status calculation against each recorded head, review-state rules, and every evidence digest. Missing, extra, superseded, or ambiguous roots block matrix production; `STALE` is explicit matrix evidence and blocks integration rather than matrix analysis. The selection input itself is recorded as immutable G01 run evidence; all six selected handoff blobs are direct matrix `evidence_refs`.

If a root is repaired or reclosed after selection, its new handoff supersedes the selected one. The old selection and any matrix attempt remain historical; they are not silently refreshed. A new G01 selection must name the new root handoff and rerun affected comparisons. The snapshot boundary also closes the publication race: the matrix is explicitly for the selection manifest's immutable six-root history cut; currentness for any later action is independently rechecked by G02. This makes same-ID state substitution impossible: a changed Problem/delta blob, review, contract snapshot, candidate SHA/tree, or handoff changes an immutable object/digest and fails the selected record's binding.

## Schema and compatibility conclusion

`convergence-matrix.v1` can remain unchanged. The writer copies `generation_id` as a non-empty string into `candidate_generation`; maps the handoff's candidate/base/tree/paths/contracts/review/stale-base/compared-head/problems/deltas/owner/action into existing fields; and adds the immutable handoff and support refs to `evidence_refs`. The record itself supplies governed evidence without forcing all normalized fields into the terminal receipt.

No schema, verifier, writer, tests, Frozen Core, terminal receipt template, Atlas, root task, or real matrix change is authorized by this proposal. If owner-approved, a separate implementation plan/task should define the new handoff schema, verifier and G01 selector against this proposal.

## Rejected alternatives and reconsideration triggers

Rejected alternatives are Families B–E above. Reconsider Family A only if concrete evidence shows that immutable Git handoff blobs cannot be retained/resolved in the governed execution branch; the approved integration target/head semantics are inconsistent or unavailable; the v1 evidence-ref model cannot bind a handoff and its underlying bytes; review or Problem/delta states cannot be captured immutably; or an owner-authorized broader workflow explicitly makes generation identity a shared contract across all task types. Any such issue must be recorded as a bounded contract Problem with the exact evidence; it does not authorize silently changing this proposal, the v1 schema, Atlas, or historical receipts.

## Independent review

The read-only reviewer is to challenge whether this design closes all listed gaps, preserves stale-base and same-ID state-substitution protections, and keeps the v1 schema and generic receipt boundary coherent. Review result and any required disposition are recorded in `review/independent-review.md` before presenting the proposal as complete.

## Final receipt

### TASK
`G01-CANDIDATE-EVIDENCE-CONTRACT-RECONCILIATION-DESIGN`

### STATUS
`DESIGN_PROPOSAL_AWAITING_OWNER_APPROVAL`

### BASE_HEAD
Design workspace base at start: `9095573c3090700859a8c7f445b545f2daa9a358`. Reviewed planning source: `planning/g01-convergence-matrix-v1-20261003` at `5e8f70bdd0b0742b17d6e43d3d61a805e90cf7ad`. Candidate contract source: `32e84943f0ae2d21417f418e6ac90d4e32534f5a`. Canonical main/origin main were equal at `0f5b2c22965870578a4f57bd5fdcf84569c07a89` at start.

### VERIFIED_CONTRACT_GAP
The matrix v1 candidate shape is more specific than the generic receipt/Atlas generation source contract; the latter has no normalized generation ID, stale-base comparison evidence contract, or frozen six-root closure selector.

### ALTERNATIVES
Compared dedicated immutable root handoff, generic receipt extension, Atlas expansion, matrix schema generation object, and candidate-SHA-derived ID.

### RECOMMENDED_DESIGN
Family A: per-root immutable G01 Root Candidate Handoff v1, plus explicit six-ref selection input at G01 launch. Keep generic receipt, Atlas, and matrix schema unchanged.

### GENERATION_ID_SEMANTICS
Explicit structured string `g01-root-generation/<TASK_ID>/<8-digit-ordinal>`, assigned by the serialized root-ledger publisher after exact verification and disposition. The ordinal is the next sequence value in complete per-root history; each accepted resulting ledger head is pinned in a separate append-only parent-controller checkpoint, and every subsequent publication binds that checkpoint and prior ledger-head SHA. Missing/incomplete history, a missing/mismatched checkpoint, or a behind/diverged/replaced ledger ref blocks assignment; it never resets the sequence. Identical concurrent closure retries are idempotent; changed closure evidence creates a new ordinal and explicit superseding handoff. The task-ID component makes the six root namespaces disjoint. Never inferred from branch, SHA, tree, run label, or time.

### STALE_BASE_MODEL
Bind the approved integration-target identity and the exact head observed at that root's closure. `CURRENT` only on exact equality of `base_sha` and compared head; every other relation is `STALE`. G01 copies the historical status/head and can analyze a stale candidate; G02 must re-resolve the target and block integration if it has moved or the base differs from its current exact head.

### PROBLEM_DELTA_BINDING
Bind each stable ID to immutable locator plus SHA-256; validate ID/scope from exact bytes. A complete immutable inventory is required, including proof for empty sets. Updated bytes under the same ID require a new ref/digest and superseding closure.

### CONTRACT_SNAPSHOT_MODEL
Consumed and produced fingerprints are exact projections of immutable launch-input and candidate-output snapshots. Empty sets require explicit empty snapshots. No current Atlas/registry lookup during normalization.

### ROOT_REPAIR_SUPERSESSION
Append-only successor with a new per-root ordinal and exact `supersedes` ref/digest. The selector proves the complete supersession chain from the pinned root-ledger snapshot. Old receipts/handoffs/selection/matrix attempts remain immutable history; post-selection repair requires a new selection and matrix attempt.

### MATRIX_SELECTION_RULE
Explicitly pass exactly one immutable handoff ref/digest, parent-controller publication checkpoint ref/digest, and exact root-ledger-head SHA per six frozen roots. Validate complete histories, checkpoint-to-head and prior-head ancestry continuity, one unsuperseded leaf per root, task/root match, globally unique IDs across all six histories, common approved integration-target identity, review evidence, and all source digests. The selection-manifest commit is the matrix attempt's immutable snapshot boundary; G02 validates the exact selected handoff/supporting evidence against its pinned snapshot and current complete histories/checkpoints, then rechecks target freshness and supersession without replacing the selection. Never choose via branch, glob, or latest mutable Atlas value.

### SCHEMA_IMPACT
No v1 change: its candidate fields already encode normalized generation string and supporting evidence. The handoff blob and supporting snapshots are referenced in existing `evidence_refs`.

### TERMINAL_RECEIPT_IMPACT
No template or historical receipt edits. Existing `DURABLE_HANDOFF` can refer to the specific artifact when available; new handoff points back to exact historical receipt bytes.

### ATLAS_IMPACT
No schema/data change. Atlas stays a mutable state view and is not the selected evidence source.

### REJECTED_ALTERNATIVES
Families B, C, D, E as evaluated above; reconsider only under the concrete triggers above.

### RECONSIDERATION_TRIGGERS
Immutable Git refs cannot be resolved/retained; approved comparison target is unclear or unavailable; v1 evidence refs cannot bind exact bytes; evidence states cannot be captured immutably; or owner authorizes a cross-task generation identity contract.

### OWNER_DECISION_REQUIRED
Approve or reject Family A and its explicit per-root sequence generation semantics, conservative exact-equality stale-base rule, immutable Problem/delta inventory, and explicit six-handoff selector before any implementation planning.

### CODE_REVIEW
Read-only independent review concluded `APPROVE` after addressing prior findings through complete pinned histories, the per-root sequence ID model, and the external publication checkpoint. See `review/independent-review.md` for all review rounds and final disposition.

### PUSH_STATUS
`NOT_PUSHED`; this is design evidence in a dedicated run directory, not canonical-main integration or an authorized push.

### NEXT_ACTION
Owner review of this proposal. If approved, create a separate implementation authorization/plan; do not treat this design task as implementation authority.
