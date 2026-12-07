# P3 Execution Addendum — Principal Architect Ruling 109

**Status:** Binding execution corrections to the accepted P3 implementation plan
**Authority:** Principal Architect Ruling 109, task VIP07-WP-NT5-P3-EXECUTION-109A
**Applies to:** `docs/superpowers/plans/2026-12-07-vip-wp-nt5-p3-video-reference-consumption-implementation-plan.md`
**Frozen implementation base:** `68a3ce9e83acf92f0414b6e5f939663c43a7e224`
**Governing design:** `238767f0479340d0fd559b539374897fbf3c9b28`
**Plan:** `32d52c4db39f6b359dcce704949ed05c76ea38ba`

Preserve the accepted signed plan unchanged. This addendum records the five binding corrections from Ruling 109 and governs execution where the original plan is less specific or conflicts with these corrections. It does not reopen architecture or authorize engineering-branch integration.

## C1 — Canonical D103-P3 acceptance identifiers

Use the identifiers with the exact subjects frozen by the approved design:

| Identifier | Acceptance subject |
|---|---|
| D103-P3-01 | Startup-owned authority |
| D103-P3-02 | Ordered trust boundary |
| D103-P3-03 | Snapshot consistency |
| D103-P3-04 | Singleton encoding and processor-receipt commitments |
| D103-P3-05 | Representation-matched embedding validation |
| D103-P3-06 | Private deterministic exact scoring |
| D103-P3-07 | Separate query and candidate receipt semantics |
| D103-P3-08 | Candidate identity and native temporal attribution |
| D103-P3-09 | Dense-only reference provenance |
| D103-P3-10 | Text compatibility and provisional/admitted separation |

The matrix in the accepted plan is not a substitute for the canonical design obligations. Acceptance evidence must label and satisfy each obligation using this mapping.

## C2 — Immutable acceptance contract

P3-A owns `tests/vip_fvs/integration/test_video_reference_retrieval.py` and its persisted synthetic fixture. Before any P3-B or P3-C production source changes:

1. Freeze the acceptance assertions, independently committed fixture expectations, and exact test inventory in the assigned P3-A module.
2. Run the acceptance entrypoint on the unchanged implementation base and preserve the complete command, output, interpreter/environment identity, and exit status as genuine initial RED evidence. Environment/setup failures are not behavioral RED.
3. Create a signed immutable checkpoint for the frozen acceptance module and fixture. Record its exact commit, tree, blob identities, and inventory in durable execution evidence.
4. Never edit or weaken this frozen module, its fixture commitments, or inventory during implementation. Add later unit and supplemental qualification tests in their separately owned files. Any change to frozen acceptance criteria requires new explicit Architect adjudication.

P3-A must use independently frozen expectations for registry, startup profile/runtime, target generation/revision/space and admission commitments; it must not derive expected values from the service result under test.

## C3 — Exclusive ownership and safe overlap

| Owner | Exclusive paths and responsibility |
|---|---|
| P3-A acceptance owner | Frozen persisted fixture and `tests/vip_fvs/integration/test_video_reference_retrieval.py` |
| P3-B scoring owner | `src/vip_fvs/video_retrieval.py` and `tests/vip_fvs/unit/test_video_retrieval.py` |
| P3-C serving owner | `src/vip_fvs/video_serving.py` and `tests/vip_fvs/unit/test_video_serving.py` |
| P3-D qualification owner | New supplementary `tests/vip_fvs/integration/test_video_reference_qualification.py` and qualification evidence |
| Lead Controller | Branch integration, review reconciliation, certification, and publication sequencing |

P3-B and P3-C may start after the immutable P3-A interface/acceptance checkpoint exists and their separate interfaces are communicated. P3-C requests a needed scorer-interface change from P3-B; it must not edit `video_retrieval.py`. P3-C and P3-D must not edit the frozen P3-A module. No two writers share a path or branch.

## C4 — Composed persisted qualification

Scorer unit tests may construct snapshots for isolated arithmetic and tie cases. The composed acceptance and P3-D qualification must exercise the actual serving operation, authenticated persisted VIDEO_WINDOW read, actual P1 reference-consumption path, and actual private scorer.

Evidence must establish all of the following:

- exactly one authenticated admitted-snapshot read and exactly one P1 video-reference encoder call for a valid request;
- independently held startup, registry, admission, profile, target generation/revision/space, and processor-receipt expectations;
- complete query preflight receipt reconciliation separately from persisted candidate processor receipts;
- source immutability, captured-snapshot-only scoring, and no persisted-state reopen after capture;
- behavior under covered concurrent mutation and resource release on success and failure;
- valid empty retrieval through an admitted persistence state only if existing persistence APIs permit it. If they do not, document the limit; do not weaken admission to manufacture an empty success.

P3-D places supplemental cases in its owned qualification module and may reference, but never mutate, the frozen P3-A contract module.

## C5 — Candidate publication precedes separate engineering integration

P3-E creates and certifies a signed candidate, publishes it normally to the dedicated feature branch, and submits the candidate for independent qualification and Architect adjudication. Engineering-branch integration is a separate, later release and requires an explicit Architect integration release. After candidate certification, evidence-only commits must preserve the certified production and test blobs. No canonical-main integration is authorized.

## Execution release

Ruling 109 releases P3-A immediately. P3-B and P3-C are dependency-gated until the P3-A frozen acceptance contract/interface checkpoint is signed and available. P3-D depends on P3-B/C and uses its own exclusive supplementary module. P3-E follows C5. Qualification remains synthetic/model-free; real runtime/model/media/provider work, P4/P5-VIDEO, Gate promotion, and canonical-main mutation remain outside this authority.

## Six-cycle implementation review

1. **Requirement fidelity:** Preserve all D103-P3 obligations and C1's canonical names; do not let shorthand redefine acceptance.
2. **Identity and trust:** Keep P1, startup, registry, snapshot, profile, runtime and receipt commitments independently sourced and ordered before encoding.
3. **Persistence and concurrency:** Capture one authenticated immutable snapshot; test mutation boundaries and resource release without inventing locking guarantees.
4. **Scoring and compatibility:** Share only private score arithmetic and deterministic order; retain text-route validation and response compatibility.
5. **Evidence strength:** Freeze expectations before joins; distinguish genuine behavioral RED from setup failures; use actual composed persistence/P1 paths for acceptance.
6. **Release and scope:** Keep candidate publication, independent adjudication, and engineering integration as separate checkpoints; preserve all unrelated artifacts.
