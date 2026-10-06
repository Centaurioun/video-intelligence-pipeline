# Independent Review: Processor Binding v3 Proposal and Terminal Receipt

**Task:** `B-AUX-B05-PROCESSOR-BINDING-DESIGN-REVIEW-20261006-G03`
**Worker mode:** `PEER_THREAD`
**Routing requested:** `gpt-6-luna` / `medium`
**Routing observed:** `NOT_OBSERVED` / `NOT_OBSERVED` (not exposed in this task)
**Disposition:** `NEEDS_CHANGES` — proposal design largely resolves PB-01a/b/c and PB-02, but receipt accuracy is gating and one unresolved-resampling rule is not machine-enforced.

## Scope and exact candidates

Read the G03 review packet from controller ref `bfdf9f514a2093cdad841d756653e4011ff44e1a` and the amended worker-mode policy at `7ccc298f9750df835f98e5bb5347343ccbb34dc8`. The isolated branch is `review/baux-processor-binding-design-20261006-g03`; base is `51eadb4f5dfb25f66394e09cba39832faa357b15` / tree `b7f52563458c4723f1edf22ac3f47176e1528d99`.

Independently verified with `git rev-parse`:

- Proposal subject: `472d27a44911773127559fe934d7784e857b5e2e` / tree `45cbfe00baf729820330cf53a97e3424bf8ccf72`.
- Terminal candidate tip: `6d37339082bed58369157c7fc7e105e6989c2e40` / tree `94b211509e4d329f733d53cd5746a34e4299c832`.
- `git merge-base` of base and proposal is the exact packet base.
- Proposal commit adds the v3 memo, schema, and owner checklist. The terminal commit updates the repair receipt; the cumulative candidate diff from base includes those three proposal artifacts and the repair receipt.

The exact v3 schema and repair receipt parse as JSON. JSON Schema meta-validation was not rerun (`jsonschema` was unavailable in the repair receipt and no implementation/test execution was authorized).

## Findings

### [P1] Repair receipt records `git diff --check` as PASS although the exact candidate fails it

Direct `git diff --check 51eadb4f5dfb25f66394e09cba39832faa357b15 472d27a44911773127559fe934d7784e857b5e2e` and the corresponding range to terminal tip `6d37339082bed58369157c7fc7e105e6989c2e40` both exit 2. Git reports trailing whitespace on memo lines 3–8 and checklist lines 3–5 (the Markdown hard-break spaces). The G02 terminal receipt at the exact tip reports `verification.git_diff_check: PASS`. This is a reproducible verification/receipt mismatch and must be corrected in a successor receipt or candidate before treating the recorded hygiene check as passing.

### [P1] Terminal repair receipt does not identify the exact final remote tip/tree

At terminal tip, the repair receipt's `push.remote_head_sha/tree` remain `3a84d583eaa66b5ed461042533e43e6341aeb3c9` / `f8f1b6b276ee7501288a0230f46a72032cf26bda`; its later `remote_head_confirmation` names `1239547a53fe7b819f3f484d81935c6403e0de2d`. Both are ancestors of the exact terminal receipt commit, not its tip. A live `git ls-remote origin refs/heads/planning/baux-processor-binding-design-repair-20261006-g02` returned `6d37339082bed58369157c7fc7e105e6989c2e40`, whose tree is `94b211509e4d329f733d53cd5746a34e4299c832`. Thus remote durability currently exists, but the terminal receipt leaves the final SHA/tree unrecorded and its structured push fields describe older states. Update/append terminal evidence so its final remote confirmation is explicit and unambiguous.

### [P2] Unresolved resampling is prose-blocked but remains schema-admissible

The v3 memo correctly says enabled resize is inadmissible until an owner/versioned authority closes the vocabulary. The schema fixes `resample_vocabulary_status` to `UNRESOLVED_BLOCKED_PENDING_OWNER_AUTHORITY`, but `image_contract.resample` still accepts any string or integer and the `do_resize=true` branch does not reject that state. A normal JSON Schema validator therefore accepts `do_resize: true` with an arbitrary resampling value. Make the blocked state executable in schema or explicitly specify a mandatory semantic validation rule that rejects enabled resize while the status is unresolved; do not invent vocabulary values.

## Design assessment

- **PB-01a — addressed, subject to the stated strict parser:** enabled rescaling now requires a number and disabled rescaling requires `NOT_APPLICABLE`. The memo correctly requires duplicate-key rejection and rejection of NaN/Infinity plus all non-finite numeric leaves before validation/canonicalization. JSON Schema alone does not supply those parser guarantees.
- **PB-01b — addressed structurally and fail-closed in the proposal:** present components require exact version, distribution/build identity, execution ID/reference, use state, artifacts, and explicit closure status. Complete closure requires nonempty artifacts; incomplete exact-version fallback requires an explicit reason. The memo distinguishes a locator string from authentication and keeps authentication, closure criteria, and fallback admissibility under future owner/versioned authority. These remain proposed controls, not approved authority.
- **PB-01c — addressed as a proposed semantic invariant:** `selected_component_id` deterministically selects one fixed inventory component; the memo requires that component to be PRESENT and requires exact name/version/revision/digest equality with the singular Manifest-v2 projection. It explicitly fails closed for null/unobserved Manifest revision or digest and forbids aggregation. Cross-record equality and selection validity are not enforced by JSON Schema alone and remain pending owner approval.
- **PB-02 — materially addressed, with the P2 gap above:** duplicate/tautological padding branches are removed; disabled padding requires explicit null, while enabled padding allows a positive multiple or explicit null. Resampling vocabulary is not invented and is declared unresolved. The schema should enforce the stated resize block.
- **PB-03 / G03 / G04 — appropriately provisional:** the memo labels subject-level placement and distinct projection checks as options pending review/adoption. G03's layered identity remains proposed; G04 approves its amended owner decision packet only and does not adopt identity semantics. The repair receipt's authority references likewise do not convert these proposals into approval.
- **T1 vs future identity — appropriately distinct:** the cited Gen3 anchor supports `T1 PROCESSOR_BINDING = STILL_VERIFIED`; it does not establish implementation closure or future candidate identity, which remains `INCOMPLETE`.
- **Boundaries:** the proposal explicitly grants no implementation/tests, digest computation/admission, T4/T5, model/provider/cloud/external evidence, or protected-media activity. No such action was taken in this review.

## Verification

- JSON parse: PASS for v3 proposal schema and exact terminal G02 receipt.
- SHA/tree checks: PASS for base, proposal subject, and terminal tip as listed above.
- Whitespace: FAIL for both base-to-subject and base-to-terminal `git diff --check`; see P1 finding.
- Receipt consistency: FAIL as a gating review requirement for the false whitespace PASS and absent final remote SHA/tree in the structured receipt.
- Live remote: `git ls-remote` currently matches the exact terminal tip/tree; this does not cure the stale/incomplete receipt fields.
- No tests run; this is a documentation/schema design review.

## Disposition

`NEEDS_CHANGES`. The v3 proposal substantively addresses the prior PB-01a/b/c findings and keeps PB-03 non-authoritative. The exact terminal repair receipt contains reproducible false/stale verification records, which are gating under this review packet; additionally, the unresolved-resize prohibition is not expressed as an executable schema constraint. This is review evidence only and adopts no identity or processor-binding authority.
