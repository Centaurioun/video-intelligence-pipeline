# V3 audit lane — prepare/plan authority boundary

Run/lane: `run-20260921-real-source-fvs-compliance-remediation/v3-audit`
Base: `d7d5da59ba50d40b8a9b73a0492f06206c436720`
Disposition: `AUDIT_ONLY / V3_REMEDIATION_REQUIRED`

## Reproduced current defects

1. `src/vip_fvs/real_source_service.py:137-212` computes `_source_pts_interval()` from
   probe JSON and then publishes a compact dictionary. It does not import or call
   `vip_fvs.refinement_adapter.refine_retrieval_candidate`. The compact fields
   (`source_pts_interval`, probe digest, and probe artifact path) are not the Gate-3 C2
   record shape: they lack `start_ticks/end_ticks`, `source_content_digest`,
   `validation_results`, `byte_authority`, `produced_by_gate3_refinement_attempt`, and
   the Gate-3 `evidence_digest`.

2. `src/vip_fvs/real_plan.py:181-212` reads `bundle.payload["refinement"]` and invokes
   `_gate3_refinement.is_binding_eligible(ref)` on that compact summary. This must instead
   resolve the full record at `refinement.evidence_artifact_ref`, verify its canonical
   digest and identity agreement with the summary, and invoke the real predicate on the
   full record. `tests/vip_fvs/unit/test_real_plan.py:31-37` explicitly monkeypatches
   `gate3.refinement.is_binding_eligible` in `_binding_fixture`; that masks the current
   production failure. `load_real_plan()` (`real_plan.py:257-286`) reconstructs through
   `_construct_real_plan`, so it needs the same authoritative full-record resolution.

3. `_construct_real_plan()` (`real_plan.py:153-179`) temporarily assigns
   `_gate3_plan.is_binding_eligible = _gate3_refinement.is_binding_eligible` under a
   lock. This is a test-compatibility workaround, not a valid authority boundary. The
   bounded fix is to remove the assignment and make the Gate-3 plan module consume the
   authoritative predicate directly (or expose an explicit constructor seam), while
   passing the full measured C2 record.

4. `src/vip_fvs/cli.py:156-168` converts `--pilot-authorization` into two opaque policy
   reference strings. `prepare_real_source()` only checks non-None authorization
   (`real_source_service.py:139`) and creates policy/scope digests from the local policy
   string/source SHA. Existing `src/vip_fvs/pilot_authorization.py` is a useful starting
   fail-closed loader, but its schema binds source path/SHA, model root/revision/weights,
   index/output roots and stages only; it has no exact query digest, semantic-space
   identity, index generation/digest, explicit local-only/no-provider scope, or expiry/
   revocation. V3 must load a real authorization artifact and validate these fields before
   probe/retrieval/model work and again before publishing the bundle. A pathname/string
   alone must be rejected.

5. Existing source-native Gate-3 APIs are sufficient for Task 3. The exact call is:

   ```python
   from vip_fvs.refinement_adapter import refine_retrieval_candidate
   result = refine_retrieval_candidate(
       hit, source_path=probe.source_path,
       source_revision_id=probe.source_revision_id,
       requested_pts=(start, end),
       stream_index=probe.selected_stream_index,
       selected_stream_index=probe.selected_stream_index,
       attempt_id=request.attempt_id,
       tool_identity={"name": "gate3.refinement", "version": "pinned"},
   )
   ```

   It rehashes the named bytes before/after, parses ISO-BMFF timing through
   `gate3.container.parse_iso_bmff_timing`, calls `gate3.refinement.refine`, and computes
   binding using the real `gate3.refinement.is_binding_eligible`. Persist
   `result.measured_refinement` as canonical JSON under the run/output artifact root;
   use its Gate-3 `evidence_digest` and path as the compact summary's evidence pins.
   Reject if `result.binding_eligible` is false or source before/after digest differs.

6. Gate-3's binding predicate (`src/gate3/refinement.py:353+`) remeasures either
   `byte_authority.container_path` or a verified persisted measurement artifact. The
   adapter's named-byte path is the smallest suitable choice. Do not persist only the
   ffprobe JSON as an authority artifact: `verified_measurement_artifact()` requires
   canonical timing facts including `duration_ts`, `duration_consistency`, `pts_ticks`,
   timescale and a resolvable byte source.

7. Tail handling is already explicit in Gate-3: `refine()` refuses an unmeasured tail
   without `container_path` and, when supported, emits `TAIL_DERIVATION` plus exact
   `duration_ts` evidence; `is_binding_eligible()` rechecks those facts. Real prepare's
   `_source_pts_interval()` currently refuses no-following-PTS intervals, so the minimal
   V3 verifier policy is explicit tail unsupported. Any retained tail path must use the
   Gate-3 full record and `recompute_tail`, never a free `end > start` check.

## Recommended bounded implementation order

1. Add RED tests first: adapter invocation and full record persistence; generated fixture
   prepare → ACCEPT → plan without monkeypatch; artifact deletion/digest/identity mismatch;
   authorization scope mismatches; and arbitrary tail rejection.
2. Call the adapter after retrieval and source immutability checks. Persist canonical full
   refinement atomically; retain the existing compact ReviewBundle schema but point
   `evidence_artifact_ref`/`evidence_digest` to the full artifact.
3. Add a resolver in `real_plan.py` that reads canonical JSON, validates exact digest
   (`gate3.authority.evidence_digest` / the stored record digest as appropriate), compares
   source revision/SHA, stream, timebase, refinement ID and PTS interval, then calls the
   real Gate-3 predicate. Feed that full record to `EditPlanRevision` and pin its digest.
4. Remove the temporary Gate-3 predicate assignment; update plan/readback tests to use a
   generated byte-valid ISO-BMFF fixture rather than monkeypatching authority.
5. Extend or replace the CLI authorization loader with a closed canonical, digest-bound
   prepare authorization carrying source, query, model, semantic-space, index, allowed
   operations, local-only scope and validity/revocation. Validate before retrieval and at
   publication.

No real/archive media, provider/cloud requests, model downloads, or product code were
accessed or changed in this audit lane.
