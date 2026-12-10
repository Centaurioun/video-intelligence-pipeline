# R234 Source-Specific Operational Authority Packet

**Disposition:** `REAL_SOURCE_PREPARATION_AND_PILOT_EXECUTION_HELD`. This document is a request template and evidence record, not an authorization, permission grant, or release. R234 grants neither source preparation nor an actual pilot run.

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`\
**Task:** `VIP07-R234-OPERATIONAL-LOADER-AUTHORITY-AND-PILOT-EXECUTION-BOUNDARY`\
**Contract:** [R234 Operational Execution Boundary Contract](R234_OPERATIONAL_EXECUTION_BOUNDARY_CONTRACT.md)

## Current repository evidence

This packet uses repository records only. No local private evidence, runtime registry, or media was inspected to prepare it.

| Required evidence | Current state in inspected repository records |
|---|---|
| Exact assets and source/corpus IDs for this pilot | `NOT_OBSERVED`. No exact permission-cleared source allowlist, source locator set, immutable source revision/digest manifest, or source-specific workload manifest is established. |
| Rights, consent, provenance, custody, and lineage for each source and intended derivative operation | `NOT_OBSERVED`. No source-specific grant, consent, or reviewed rights/lineage evidence is established. |
| Source-native coverage and ordered workload windows | `NOT_OBSERVED` for real sources. No authorized real-source PTS/timebase inventory, ordered window list, coverage manifest, or workload estimate is established. Existing R223/R228 execution evidence is synthetic and does not establish real-source coverage or permission. |
| Query-to-source crosswalk and judgment/pool commitments | `NOT_OBSERVED` for an executable real-source workload. R227 records that query bytes/normalization, deterministic query-to-primary-source crosswalk, and ordered pool/judgment commitments were not established. |
| Disclosure, retention, deletion, reviewer access, and output destination | `NOT_OBSERVED` for this run. R227 describes conservative handling proposals, not an approved plan. |
| Current source-preparation authorization | `NOT_ISSUED`. |
| Current actual-pilot one-run release | `NOT_ISSUED`. |

R227 says no exact proposed permission-cleared source set is supported by the inspected records and explicitly cautions that this does not prove no eligible sources exist elsewhere. R228 likewise records that no permission-cleared real source set was observed. The 130 content digests noted in the earlier R166 inventory do not establish source eligibility, upstream lineage, grouping, or visual rights. No rights or source eligibility is inferred here.

## Stage 1 — source-preparation authorization request

**Status: `NOT_ISSUED`.** Complete and approve a separate source-specific authorization before touching any real source. The request must identify the assets sufficiently for the authorizing party to select them, without assuming that a source is eligible merely because it is available.

For every proposed asset, the request and its reviewed evidence should identify:

- Exact source locator and source/corpus ID, custodian or rights holder, and the immutable revision where already known.
- Rights, consent, provenance, custody, privacy, and lineage evidence covering the specifically requested local inspection, hashing, source-native sampling, and resulting derived data. Unknown fields remain `NOT_OBSERVED`; the request itself is not evidence that rights exist.
- Named operator, local host/storage boundary, start/end or expiry, access controls, retention/deletion rule, failure-evidence handling, and permitted disclosure recipients (if any).
- Exact allowed actions: local inspection needed for identity, cryptographic hashing, source-native probing/sampling, and workload estimation. Explicitly exclude unlisted assets, provider/network transfer, model loading or inference, indexing/admission, retrieval evaluation, publication, and any other unlisted use.
- The intended source-native sampling method and bounded preparation limits, to the extent they can be stated before preparation. Do not invent PTS, timebase, stream, frame, window, or coverage facts that are only observable after authorized preparation.

Only after that separate request is approved may its named local preparation occur. Record observed source identity/revision/digest, source-native stream and PTS/timebase facts, ordered windows, coverage, exclusions/lineage findings, and resource estimates as observed results. Freeze these into a workload manifest with provenance and a canonical digest. An approval for Stage 1 does not authorize model loading, inference, indexing, retrieval, or the Stage 2 pilot.

### Stage 1 request fields

| Field | Current value |
|---|---|
| Named assets/source IDs and locators | `NOT_OBSERVED` |
| Per-source rights/consent/provenance/lineage evidence references | `NOT_OBSERVED` |
| Named operator and local host/storage boundary | `NOT_OBSERVED` |
| Exact preparation actions and bounds | To be specified in a source-specific request; no approval issued |
| Retention, deletion, failure-evidence, and disclosure plan | `NOT_OBSERVED` |
| Workload manifest digest | `NOT_YET_CREATED` — it can only follow an approved Stage 1 preparation |
| Stage 1 authorization issuer, digest, status, and validity | `NOT_ISSUED` |

## Stage 2 — separate one-run actual-pilot release request

**Status: `NOT_ISSUED`.** Stage 2 is a separate release decision after a Stage 1 workload manifest has been produced and reviewed. A Stage 1 approval or manifest does not itself authorize actual model use or a pilot run.

The one-run release must independently bind and revalidate:

- The exact frozen Stage 1 manifest digest, source allowlist, source revisions/digests, and ordered source-native windows; no additions or substitutions.
- Source-specific rights, consent, lineage, permitted derivative operation, disclosure, retention, and host/access boundaries applicable to the actual run.
- One exact run/attempt and workload, command/configuration, reservation, evidence namespace, output destination, and permitted actions; explicitly prohibit reuse of the release for another run or use.
- The verified operational source commit/tree and operational source digests; accepted technical qualification identity; exact model, processor/tokenizer, runtime, profiles, and representation commitments required by the frozen R234 contract.
- Independently trusted issuer, release digest, current status/revocation result, validity interval, and the six signed resource ceilings. Each ceiling must be set for the frozen workload; prior synthetic measurements and provisional planning values are not operational limits.
- Stop conditions, partial-failure evidence handling, and permitted result disclosure. Any missing or mismatched field prevents release/use.

The release must authorize only the named bounded pilot operation on the frozen manifest. It must not confer ordinary or production admission, broader corpus access, export, training, external disclosure, Gate promotion, or future-run authority. Test-only issuers and synthetic fixtures cannot issue or satisfy this actual-run release.

### Stage 2 release fields

| Field | Current value |
|---|---|
| Frozen Stage 1 workload manifest digest | `NOT_YET_CREATED` |
| Exact run, attempt, command/configuration, reservation, and evidence namespace | `NOT_ISSUED` |
| Source-specific rights and run-operation permission | `NOT_OBSERVED` |
| Verified operational and technical/model/runtime identity commitments | No current R234 actual-run release; bind exact values at release review |
| Six workload-specific signed resource ceilings | `NOT_ESTABLISHED` |
| Trusted issuer/current status/revocation and validity | `NOT_ISSUED` |
| Stage 2 actual-pilot release digest | `NOT_ISSUED` |

## Boundary and evidence limits

R234 prepares this request protocol only. It does not approve either stage, establish any source right, inspect or prepare a source, create a real-source workload manifest, load a model, run inference, create an actual pilot index, or authorize actual pilot execution. Do not treat this packet, general delegation, historical synthetic qualification, a parsed binding, or repository presence of a source locator as permission or executable authority. Until separate applicable authorizations are independently issued and verified, source preparation and actual-pilot execution remain held.

## Repository records consulted

- `R234_OPERATIONAL_EXECUTION_BOUNDARY_CONTRACT.md` — frozen R234 scope, two-stage sequence, evidence boundary, and held actions.
- `R227_READINESS_RECEIPT.md` — repository-only readiness reconciliation, absent source/right/crosswalk evidence, and nonclaims.
- `R228_OPERATIONAL_AUTHORITY_PACKET.md` — prior checklist showing source allowlist, rights, workload, disclosure, ceilings, and production issuer/status prerequisites unestablished.
- `R233_QUALIFIED_RUNTIME_INTEGRATION_CONTRACT.md` — synthetic/model-free boundary and separation from operational permission.
