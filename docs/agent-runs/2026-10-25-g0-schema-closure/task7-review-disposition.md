# Task-7 independent review — Lead disposition

- Reviewed head: `9fe623ccc799c3b9da59cb8fe64d503a65942879` (independent reviewer
  `closure-reviewer`, own worktree/branch `review/g0-schema-media-closure-20261025`
  @ `3bc2f20ce15116d30ecdf2cb100cc9966c068c89`).
- Reviewer memo: `task7-independent-review.md` (same directory).
- Verdict: **PASS-WITH-FINDINGS** — no blocker to the 13/13 payload-schema
  closure or to the synthetic `NOT_RUN` boundary; two MAJOR claim/contract items
  and four MINOR items.

This file records the Lead's per-finding disposition. It is not a second review
and does not upgrade or downgrade the reviewer's verdict.

| Finding | Severity | Disposition | Where |
|---|---|---|---|
| **F1** — the memo claimed Q1 ("closed representation-kind/registry semantics") was *applied*; it is only partially implemented: metadata arm still synthesizes `representation_id` (`src/gate0/execution.py:446`) with no `run_manifest.representations` record, and the cross-file check is tautological (`src/gate0/contracts/validator.py:292`). | MAJOR | **Claim withdrawn and corrected.** Q1 is recorded as *partially implemented* (explicit `arm_id`/`window_id` yes; representation-kind/registry no). Implementing the missing half changes frozen §9.2 semantics (representation_id is a required ranked-candidate column), so it is **deferred to the contract-owner/D8 decision**, not silently decided here. No new descriptor or representation-kind was invented. | memo §4.5 Q1; this file |
| **F2** — six §9.2-unlisted producer duplicate fields were *required* on `ranked_candidate`, freezing an unapproved contract delta. | MAJOR | **Fixed.** `schemas/gate0/ranked_candidates.json` `$defs/payload/required` is now the contract-mandated set + Owner-approved identity: `candidate_id, query_id, arm_id, representation_id, window_id, score_status, coverage_status, gold_accessed`. The duplicated coordinates (`revision_id, start, end, mapping_ref, origin, time_base, input_artifact_refs`, plus `score/rank/tie_key/interval_ref`) remain **optional** closed properties so current producer provenance still validates; requiring them is left to D8. Tests pin the split and prove optionality. | `tests/gate0/unit/test_schema_ranked_candidates.py::test_unapproved_duplicate_coordinates_are_optional_but_still_closed` |
| **F3** — permissive `metric_id` pattern admitted malformed/unknown dotted ids. | MINOR | **Narrowed.** Grammar is now `^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$` with `maxLength: 128`, local to `$defs/metric/properties/metric_id`. Unknown-but-well-formed names are still admitted by design (D7 authorizes a narrow grammar, not an enum closed over T08); `paired_lift.semantic_minus_metadata` and all 13 frozen ids still validate. | `schemas/gate0/metrics.json`; `tests/gate0/unit/test_schema_metrics_ids.py::test_dot_grammar_is_narrow_not_a_generic_passthrough` |
| **F4** — `record_type` was not bound to the `payload` `oneOf` branch. | MINOR | **Fixed.** `window_sample_manifest.json` now has an `allOf` if/then guard: `sample_target` ⇒ sample-target payload, `typed_interval` ⇒ typed-interval payload. The closure test helper skips `if`/`then`/`else` subtrees because they are partial applicator conditions, not closed payload shapes. | `schemas/gate0/window_sample_manifest.json`; `tests/gate0/unit/test_schema_window_samples.py::test_record_type_is_bound_to_its_payload_branch` |
| **F5** — absolute-path entry points resolved the leaf first, so a leaf symlink was followed (relative media locators were already protected); NUL locator raised a bare `ValueError`. | MINOR | **Fixed.** `read_path_bytes`/`snapshot_path` now resolve only the parent directory and open the leaf with `O_NOFOLLOW` (`_absolute_leaf_parts`); NUL bytes in absolute paths and relative locators are refused as `SourceGuardError`. Byte quota, hardlink, non-regular, mutation and digest checks are unchanged. | `src/gate0/media/source_guard.py`; `tests/gate0/media/test_source_integrity.py` |
| **F6** — memo "21-key" numeral wrong; Task-7 script returned 0 regardless of stage failure. | MINOR | **Fixed.** Memo corrects to the actual 18-key `required` set (no required change base→HEAD). The Task-7 script now records a `failures` list and exits non-zero when a stage fails or report rc ≠ 20; the committed evidence run has none. | memo §4.5 Q3; `task7_verify_generated_media.py` |

## Deferred decisions (not silently settled)

1. **Metadata-arm representation semantics (F1):** whether `representation_id` is
   conditional on arm/representation kind, or a metadata representation descriptor
   is declared — requires a §9.2 matrix amendment and contract-owner sign-off (D8).
2. **Cross-file representation referential integrity (F1):** the tautological
   check at `src/gate0/contracts/validator.py:292` should require every model-arm
   `representation_id` to resolve into `run_manifest.representations`. Deferred
   with (1) because enforcing it today would reject the metadata arm under the
   current matrix.
3. **Ranked-candidate duplicate coordinates (F2):** removing the re-emission
   (`src/gate0/execution.py`) is a producer change owned by D8, not required for
   payload closure.

## Non-claims

- No Gate-0 PASS: `gate_decision` stays `NOT_RUN`; generated media remains
  `GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS`; `experiment_result: NOT_OBSERVED`.
- No real/protected archive media, no provider/model request, no model download,
  no cloud egress, no main/immutable-backup modification, no merge.
- F1's deferred semantics are **known** gaps, not resolved ones; the closure is
  "the produced payloads validate against the closed schemas", not "every frozen
  semantic ambiguity is decided".

## D8 resolution addendum (2026-10-25)

Authority: adopted decision `D8-REPRESENTATION-IDENTITY`
(`D8-representation-identity-decision.md`), inventory `D8-field-inventory.md`,
and the contract text sync recorded in `D8-closure.md` (same directory). This
addendum is appended only; it does not rewrite the findings or dispositions
above, which remain the record for reviewed head `9fe623ccc…`.

- **F1 — resolved by decision; code follow-through pending integrator
  verification.** D8 adopts the conditional contract: `representation_id` is
  required iff the candidate's arm declares
  `representation_kind = embedding`, and is prohibited for `metadata_floor`; no
  synthetic metadata representation descriptor is created. The §9.2
  ranked_candidate row and footnote now state this (E9), and the arm identity is
  the optional closed `run_manifest.json` root `arms` registry (E19). The impl
  lane reports the producer and validator sides implemented; that claim is not
  re-verified here.
- **F1 cross-file referential integrity (deferred item 2) — resolved by decision,
  pending verification.** The tautological
  `if rep.get("representation_id") in ranked_ids or reps:` check is reported
  replaced by arm-registry resolution: an embedding candidate's
  `representation_id` must resolve to exactly one
  `run_manifest.representations` row with the same `window_id` and
  `representation_status = SUCCEEDED`, and a `metadata_floor` candidate must not
  carry one.
- **F2 duplicate-coordinate re-emission (deferred item 3) — carried by D8 and
  reported removed.** The duplicate coordinate properties and `interval_ref` are
  gone from `schemas/gate0/ranked_candidates.json`; the producer re-emission
  change is owned by D8 and reported done by the impl lane.

Carried / deferred items and their current disposition:

| Item | Disposition |
|---|---|
| Metadata-arm representation semantics | **resolved by D8** — conditional `representation_id`; no metadata descriptor. |
| Cross-file representation referential integrity | **resolved by D8** contract; code reported implemented; integrator verification outstanding. |
| Ranked-candidate duplicate coordinates | **resolved by D8** §D8-3; schema/producer change reported implemented; integrator verification outstanding. |
| `reason`/`precision` enum ambiguity | **closed in text** as free-descriptor `S` strings; no new enum namespace (E5, E10, E17). |
| Lowercase enum spellings in `CANONICAL_CONTRACTS.md` | **deferred** (E18); spec now declares uppercase snake case the serialized spelling and lowercase forms display aliases. |
| Registry/inventory staleness | **carried by D8 §D8-6**; registry synced with an inventory-equality test reported by the impl lane. |
| Deduplicated provenance coordinates in `run_manifest.windows`; relation record; `typed_interval` producer; `gold_events` union split | **not closed by D8** — open owner decisions D2/D3; see `D8-closure.md` §3. |

Pointer: contract dispositions, implemented follow-through, and open deltas are
in `D8-closure.md`; the binding decision is
`D8-representation-identity-decision.md`.
