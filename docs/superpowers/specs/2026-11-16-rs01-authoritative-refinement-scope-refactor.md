# RS-01 — Authoritative Refinement Scope Validation Extraction

**Decision date:** 2026-11-16  
**Owner scope:** Explicit consent to open an isolated, test-first RS-01 refactoring PR; not approval to merge or use real media/model.  
**Starting baseline:** `main@c72786ddf112576589e66219da7de4915b44e21b`  
**Status:** APPROVED_BOUNDARY_FOR_IMPLEMENTATION / REVIEW_REQUIRED

## Purpose and current behavior

`src/vip_fvs/real_source_service.py::prepare_real_source` is a CodeScene hotspot (observed 236 LOC, CC 94 in scan 8442316). After the Gate-3 adapter returns, the service currently validates binding eligibility, **exactly** `MEASURED` evidence class, source revision, selected stream, content digest, integer source-native start/end PTS, and exact measured timebase. Only then does it validate the artifact identifier, normalize the persisted record, validate its digest, recheck authorization and publish artifacts.

PR #285 already extracted source authorization and retrieval helpers; RS-01 must not replicate that work. This design addresses **only** the post-adapter authoritative evidence gate.

## Brainstormed options

1. **Rewrite the full 236-line service:** rejected. Scope too broad; risks source immutability, authorization ordering and evidence publication.
2. **Extract publication/file I/O:** deferred. I/O sequencing, digest checks and partial artifact failure paths are more sensitive; not needed for this packet.
3. **Extract the pure authoritative scope/timebase check** into one module-local helper: **selected**. The service's authority, retrieval, adaptation and publication order remain in their current positions.

## Proposed interface / exact semantic contract

`_verified_authoritative_refinement_scope(authoritative: Mapping[str, Any], probe: RealSourceProbeBinding, source_pts: Mapping[str, Any]) -> tuple[str, dict[str, int]]`

Runs **after** the existing `authoritative` nonempty / `binding_eligible` refusal and **before** artifact filename, evidence digest, normalization or any artifact write.

Return `(authoritative_evidence_class, tb)` where `authoritative_evidence_class` remains the exact built-in string `"MEASURED"` and `tb` is the normalized two-key `{"num": int, "den": int}` returned by `_measured_timebase` after exact equality against the measured probe rational timebase.

Refusal order and exact codes are preserved:

1. `AUTHORITATIVE_REFINEMENT_EVIDENCE_CLASS_MISMATCH` — built-in str exactly `MEASURED`.
2. `AUTHORITATIVE_REFINEMENT_SOURCE_SCOPE_MISMATCH` — built-in str exact source revision and built-in int exact stream index.
3. `AUTHORITATIVE_REFINEMENT_SOURCE_DIGEST_MISMATCH` — built-in str exact content digest.
4. `AUTHORITATIVE_REFINEMENT_INTERVAL_MISMATCH` — built-in int exact source-native PTS endpoints.
5. `AUTHORITATIVE_REFINEMENT_TIMEBASE_NOT_MEASURED` — delegated existing validator, including strict key/type and mapping defenses.
6. `AUTHORITATIVE_REFINEMENT_TIMEBASE_MISMATCH` — exact num/den tuple equality.

No use of nominal FPS or floating seconds. The resulting record's evidence digest is **never recomputed** or silently upgraded.

## Test design and review focus

- Focused, deterministic synthetic unit tests exercise a valid measured record and each refusal class, including `str` subclass / `bool` integer impostors, timebase extras and a missing measured timebase; assert ordering when two fields are bad.
- Existing end-to-end synthetic service tests continue to characterize the outcome/refusal/publish boundary, probe before retrieval, Gate-3 evidence, and mutation/authorization protections.
- Tests first; preserve RED test-only commit evidence if it can actually be executed in this environment. GitHub's existing smoke CI currently runs only one named `test_real_source_service.py` test, so broad green CI does **not** certify the new direct test itself. Require independent local full focused suite before integration.
- Verify exact-SHA GitHub Actions and CodeScene PR delta, no threshold change or suppression. If score improves but behavior changes, reject.

## Rejected or deferred alternatives

- Splitting snapshot ownership or reworking `real_plan.py` before its CodeScene Goal is reviewed.
- Modifying PR #215 (CLI/coordinator), PR #227 (Atlas/tests/registry) or historical code; their ideas are preserved as [backlog issue #287](https://github.com/Centaurioun/video-intelligence-pipeline/issues/287).
- Real/protected media/model loading, native inference, Gate promotion, public interface changes, canonical-main merge, destructive cleanup.

**Design conclusion:** one behavior-preserving helper extraction with the same execution/refusal order and synthetic characterization; if CI/CodeScene or direct tests contradict equivalence, leave the PR draft and fail closed.
