# Root M — parent dispositions (child completion is not acceptance)

Parent verifies each candidate's referenced commit/state, checks stale-base and ownership
conditions, then records an explicit disposition before integration.

| lane | branch | head SHA | disposition | integration |
|---|---|---|---|---|
| W1 render alias guard | `agent/root-m/W1-render-alias` | `ce015ac7` | ACCEPTED | cherry-picked as `9df03fae` on root-m |
| W2 editorial revision binding | `agent/root-m/W2-editorial-revision` | `a2864155` | ACCEPTED | cherry-picked as `bd5c1055` |
| W3 human-decision binding | `agent/root-m/W3-decision-binding` | `67c0fda1` | ACCEPTED | cherry-picked as `5f52c4d4` |
| W5 render admission | `agent/root-m/W5-render-admission` | `47bafb50` | ACCEPTED | cherry-picked as `36bc4f77` |
| W6 preview QC/verifier (attempt 1) | `agent/root-m/W6-preview-qc` | `fb9aa29e` | **REJECTED AS-IS** (see below) | NOT integrated; superseded by W6b |
| S1..S6 survey lanes | none (read-only) | base/rolling | ACCEPTED as evidence | reports committed in `7f2be3d6` |
| W4 harness render safety | `agent/root-m/W4-harness-render` | `a386d02f` | ACCEPTED | cherry-picked as `8d848973` |
| W6b verifier source-byte repair | `agent/root-m/W6b-preview-qc-repair` | `e88cbe81` | ACCEPTED (repair generation 2, root cause resolved) | cherry-picked as `1e01d0fa` |
| W8 Gate-3 QC/receipt negative controls | `agent/root-m/W8-gate3-regression` | `97ea8c2b` | ACCEPTED (test-only; 2 new findings recorded) | cherry-picked as `44d2f989` |
| W9 receipt lineage identity | `agent/root-m/W9-receipt-provenance` | `cba8d138` | ACCEPTED | cherry-picked as `c4b411c5` |
| F1 editorial authority falsification | `agent/root-m/F1-editorial-falsify` | `718b9d73` | ACCEPTED (40 locks; 8 findings routed) | cherry-picked as `ac8c451e` |
| A1 consistency audit | none (read-only) | `7f2be3d6` | ACCEPTED as evidence | committed in `60f793ab` |
| W7 harness exit gate | `agent/root-m/W7-exit-gate` | `9e44d514` | ACCEPTED (closes the reproduced M-F1 fail-open) | cherry-picked as `539c8d99` |
| W10 authority hardening | `agent/root-m/W10-authority-repair` | `32567dd1` | ACCEPTED (repairs F1-A1/A2/B4 + A1-19) | cherry-picked as `c27a34d4` |
| F3 preview receipt falsification | `agent/root-m/F3-receipt-falsify` | `470ff83d` | ACCEPTED (15 locks / 66 tests; 6 findings routed) | cherry-picked as `6c5511a4` |
| F2 render/exit-gate falsification | `agent/root-m/F2-render-falsify` | `f05a956a` | ACCEPTED (locks; 4 fail-open findings routed) | cherry-picked as `6d49b0da` |
| W12 admission repair | `agent/root-m/W12-admission-repair` | `8ab5b208` | ACCEPTED (repairs F2-F1..F2-F5; parent-authorized rewrite of 6 F2 params that pinned fail-open behaviour as OBSERVED) | cherry-picked as `f06159eb` + `929ed0d8` |

All child lanes are now TERMINAL_INACTIVE. A child completion was never treated as acceptance: every candidate's referenced commit was inspected, its changed-path set checked against its assigned exclusive write set, its base verified, and the full `tests/gate3 tests/vip_fvs` suite re-run by the parent inside the integrated tree before integration.

## W6 rejection rationale (recorded, not silently dropped)

Two independent reasons, both verified by the parent from the lane's own handoff:

1. **Unauthorized write.** W6 edited `src/vip_fvs/cli.py` (one-line deletion of the
   `strict_artifact_digests=True` kwarg) and an existing test file. `src/vip_fvs/cli.py` is
   EXPLICITLY READ-ONLY to Root M. The change was reverted by not integrating the candidate;
   no protected file was ever mutated on the execution branch.
2. **Unsatisfiable requirement (load-bearing).** W6 required the *pinned evidence artifact* to
   declare `source_bytes_sha256`. The pinned evidence carrier is the raw-ffprobe canonical
   payload produced by `src/vip_fvs/real_source_probe.py:194-202` and pinned by
   `src/vip_fvs/real_source_service.py:389+`. Raw ffprobe output cannot carry a source-bytes
   digest, and adding one would change `probe_digest`, which is pinned into refinements, plans
   and receipts (circular). Two end-to-end integration tests went red:
   `tests/vip_fvs/integration/test_real_preview_cli.py::test_public_preview_real_executes_full_generated_fixture_chain`
   and `::test_generated_prepare_to_preview_chain_has_no_authority_monkeypatch`
   (`{"error": "SOURCE_BYTES_IDENTITY_NOT_OBSERVED"}`).

**Parent repair ruling (generation 2 of the same root-cause family, within the 3-generation
bound):** a verifier must MEASURE, not trust a producer declaration. `verify_preview` already
receives `source_path` and already computes `_sha256(source)` for the collision check, so the
source-byte identity must be established by the verifier's own hashing of the named source
bytes and compared to the authorization's `source_sha256`. The producer declaration, when
present, stays an additional cross-check; its absence no longer skips the binding. No edit to
`real_source_probe.py` / `real_source_service.py` / `cli.py` is required, so the
previously-flagged unowned surface (`real_source_probe.py`, S5-F04) does not need to be
touched. Dispatched as lane **W6b**.

## W6 good parts retained (not re-derived)

- `TechnicalQC.evaluate` must treat `verification.measured_output_streams` as the ONLY
  authority; a caller value may only confirm it; disagreement BLOCKS with
  `OUTPUT_STREAM_MEASUREMENT_CONTRADICTION`.
- The evidence `source_bytes_sha256`, when present and wrong, keeps `SOURCE_DIGEST_MISMATCH`.

## Deferred / not integrated (recorded, deliberate)

- Removing the dead `strict_artifact_digests` parameter — would require editing the read-only
  `src/vip_fvs/cli.py` call site. Recorded as OPEN (interface hygiene, not a fail-open).
