# R278 S07 Personal Local Attempt 001 Execution Receipt

**Disposition:** `ONE_LAUNCH_COMPLETED_BUILD_AND_QUERY_ENCODING; PUBLIC_RESULT_PROJECTION_FAILED`
**Release:** `R278-A04-S07-PERSONAL-LOCAL-ATTEMPT-001`
**Active Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION` continues. The single authorized launch is consumed; no retry is authorized.

## Candidate and consent

- Release candidate before this receipt: `1bd75d834cd54dc82d54eafe45acbd8c0fad9089`, tree `d377444353d57d57f76b4fbec397aca75ef0c6e2`, on `codex/vip07-r277-personal-local-readiness-20261212`.
- The Owner confirmed the actual CLI consent prompt for this one BUILD-plus-query attempt. Consent was bound to preview `6e8a36ba058e5c11165578b074cf59dd6ebd20dae58523f25e65f3f8909d6a17` and consumed for `attempt-001`.
- The frozen pre-call binding remained byte-for-byte unchanged at SHA-256 `17e55cb5e5340fc3955839315c294fab1d3ba2a3939082af51a0b3c3ccb39bb0`. Existing prepared-frame bytes were rehashed after execution and still matched the authorized manifest. The source video was not reopened; no new media was prepared.

## Execution and persisted evidence

The pinned module entrypoint performed exactly one physical constructor, three successful BUILD encoding attempts, one successful query encoding attempt, and four encoded inputs total. It persisted three windows and returned from the workflow with an in-memory search result. The completion record reports `SUCCEEDED`, the terminal record reports `SUCCEEDED`, and the terminal's completion digest matches the canonical completion record.

The local generation is sealed with complete coverage for the three approved source-native windows, stream 0 and timebase `1/30000`: `[139662,184662)`, `[301824,346824)`, and `[463986,508986)`. Read-only reconciliation found 24 persisted frame rows, three processor receipts, three finite 768-dimensional vectors normalized within `1e-6`, and a matching SQLite digest in the seal receipt. The completion, terminal, seal, index, and vector artifacts are preserved locally. Prepared frame bytes still match their pre-run commitments.

The sampled resource record reports 7.766 seconds, RSS `1,258,110,976` bytes, MPS driver memory `2,685,353,984` bytes, and temporary storage `119,755` bytes. Those point measurements are below the released ceilings; they do not establish continuous peak containment.

## Terminal failure and exact cause

After the workflow returned its in-memory search result, the CLI raised `VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER` while projecting that result into its public response. No ranked-hit JSON was emitted or durably captured, so the hit count, ordering, exact expected-candidate set, and playback-link evidence remain `NOT_OBSERVED`. Query encoding success is not a retrieval-accuracy result.

The failure is reproducible from the frozen source-revision representation without running inference: the current source revision value has the form `sha256:<digest>`, while `vip_fvs.public_projection.json_safe_value` applies `_TOKEN` to `source_revision_id` and `_TOKEN` excludes `:`. The Personal Local projection passes that source revision through while projecting each occurrence binding. The value therefore triggers the observed error before the CLI can serialize hits. The problem is in response projection; the index build, seal, and query encoding evidence remain separate successes.

The framework's persisted terminal disposition is `SUCCEEDED`, while the outer CLI exited `1` with the projection error. This receipt preserves both facts and classifies the full requested qualification as incomplete. Product-code changes are outside R278-A04, so no repair or second query was attempted.

## Namespace and retention reconciliation

R278-A04 specifies `ATTEMPT_NAMESPACE=attempts`, but the frozen, released startup record specifies `attempt-001`. The resulting output is nested under `output/attempt-001/attempt-001`, within the approved local output root and limited to this one attempt. The namespace discrepancy is recorded as a release-binding deviation; no files were moved or removed.

New output evidence is retained locally until `2026-12-26T19:00:12.894874Z` (2026-12-26 22:00:12.894874 Europe/Istanbul), 14 days from terminal completion. There is no automatic deletion. Existing R246/R250/R255 retention deadlines were not extended. All source locators, raw source/frame digests, media, vectors, and restricted run records remain outside Git.

The restricted result reconciliation, including private artifact hashes, is preserved outside Git with SHA-256 `5e6b60284f1c0b1dca0c93b2a46902451bc06e82c14dc60adb5a95a2c2febd8e`.

## Six-cycle result refinement

1. **Need:** exercise one real-source Personal Local BUILD-plus-query flow with provenance and native timing intact.
2. **Candidate:** the approved R246-S07 derivatives, three windows, frozen query, pinned runtime, and one attempt were used.
3. **Evidence:** constructor, encoding, sealed persistence, temporal binding, and sampled-resource evidence passed their recorded checks; ranked public result evidence did not materialize.
4. **Authority:** Owner consent and exact A04 execution release were present. One namespace field differed between release and frozen startup and is disclosed above.
5. **Controls:** output stayed local; one launch was consumed; no retries, model reload, source-video reread, cleanup, trust activation, production action, or Gate promotion occurred.
6. **Decision:** stop at the response-projection defect and namespace discrepancy. Preserve the sealed output and report `READY_FOR_R278_EXECUTION_ADJUDICATION`; further inference or product repair requires a new Architect directive.

```text
R278_A04_SINGLE_LAUNCH = CONSUMED
MODEL_CONSTRUCTOR_ENTRIES = 1
BUILD_ENCODING_SUCCESSES = 3
QUERY_ENCODING_SUCCESSES = 1
PERSISTED_WINDOWS = 3
LOCAL_SEAL_AND_COMPLETION = VERIFIED
CLI_RESPONSE_PROJECTION = FAILED
RANKED_HIT_SET_AND_PLAYBACK_LINKS = NOT_OBSERVED
OUTPUT_NAMESPACE_DEVIATION = DISCLOSED
RETRY / ADDITIONAL_INFERENCE = NOT_AUTHORIZED
PRODUCT_SOURCE_WRITES = NOT_AUTHORIZED
STRICT_AUTHORITY / TRUST / SERVING / PRODUCTION / GATE = UNCHANGED
```
