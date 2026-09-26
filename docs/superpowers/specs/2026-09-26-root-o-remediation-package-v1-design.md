# Root-O Remediation Package v1 Design

## Status

OWNER PRE-AUTHORIZED by explicit user direction on 2026-09-26:
- current Root-O remediation package v1 is approved;
- routine future bounded/reversible project steps should proceed without repeated approval prompts.

This does **not** override the project's hard separate-authorization boundaries for canonical-main mutation/merge, Gate promotion, provider/cloud/model activity, model or dependency installation/download, protected/archive media, production render/export, or destructive Git.

## Subject

Root-O cold closer subject:

`458960a855800ff915a7ab26f7f511f6dcfbf557`

Root-O evidence head:

`df100616ed292c4e0b546bbbb080ea26913749be`

Root-O terminal disposition:

`ROOT_O_BLOCKED_LOAD_BEARING_SOFTWARE_DEFECT`

Confirmed blockers to remediate:

- `PROB-ROOT-O-012` — real-source ffprobe combined-output compatibility;
- `PROB-ROOT-O-001` — Gate-2 workload evidence semantic enforcement;
- `PROB-ROOT-O-002` — durable historical source-presence projection.

## Remediation topology

The package is split into three authority domains and one convergence/re-certification stage.

### R1 — VIP-FVS real-source remediation

Root id:

`root-o-remediation-vipfvs-012`

Base:

`458960a855800ff915a7ab26f7f511f6dcfbf557`

Product write surface:

- `src/vip_fvs/real_source_service.py`

Test write surface:

- `tests/vip_fvs/unit/test_real_source_service.py`

No other VIP-FVS product path is initially authorized.

Design:

- introduce one internal frame-record projection used by the presentation-PTS readers;
- preserve the existing direct `frames` shape;
- additionally accept ffprobe's combined `packets_and_frames` shape by selecting only records with `type == "frame"`;
- packet records must never become frame endpoint authority;
- selected-stream filtering remains mandatory;
- exact integer PTS/timebase discipline remains unchanged;
- no semantic/model/provider timestamp becomes edit-boundary authority;
- no `real_source_probe.py` or `source_adapter.py` edit unless TDD falsifies this bounded design and a later authority update explicitly widens it.

The regression test must be hermetic and cover both accepted ffprobe JSON shapes, packet exclusion, selected-stream filtering, malformed merged records, and preservation of the legacy `frames` behavior.

A command-only generated-media check using the already-installed local ffprobe is required after GREEN, but it is not a new protected-media or provider authorization.

### R2 — Gate-2 workload evidence-boundary remediation

Root id:

`root-o-remediation-gate2-001`

Base:

`458960a855800ff915a7ab26f7f511f6dcfbf557`

Product write surface:

- `src/gate2/artifacts.py`
- `src/gate2/verify.py`
- `src/gate2/workload.py` only if needed to keep producer validation aligned with existing workload constants/derivation; unused authorization must remain unused.

Test write surface:

- `tests/gate2/unit/test_artifacts.py`
- `tests/gate2/unit/test_workload.py`
- `tests/gate2/integration/test_bundle_verifier.py`

The shipped `schemas/gate2/workload.json` is read-only in this remediation. The defect is enforcement, not the declared schema.

Design:

- producer boundary must refuse a semantically invalid workload before publishing governed bundle bytes;
- verifier boundary must independently re-derive/refuse workload semantics without importing producer validation logic;
- verifier must not trust manifest/member digests as proof that workload semantics are valid;
- enforce the shipped workload contract's value/type/cardinality/closed-vocabulary constraints relevant to the canonical document;
- validate/recompute the workload identity/digest relationship from the canonical document semantics rather than accepting any syntactically valid 64-hex string;
- bind workload fields that duplicate sealed preregistration declarations where the current architecture says those fields are the same frozen facts;
- keep verifier/producer independence;
- do not add `jsonschema` or any dependency;
- no schema weakening;
- `PROB-ROOT-O-007` is not part of this blocking repair and remains explicitly MATERIAL_NONBLOCKING unless the repair itself proves an inseparable invariant.

Adversarial tests must prove refusal of at least:
- empty `sources`;
- empty `generator`;
- empty/missing semantic dimension content while key set remains complete;
- undeclared scenario/scope values;
- forged `identity_digest`;
- forged `workload_digest`;
- malformed vector/query/source records that previously survived key-set validation;
- coordinated semantically-invalid but canonically re-digested workload bytes.

### R3 — durable SOURCE-AUTH presence remediation

This is an admin/governance correction, not product implementation.

No `scripts/verify-workspace.sh` edit is authorized.

The canonical historical source-presence base record remains at:

`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/source-presence-and-g-test-ownership-normalization-20260925-v1.json`

Because the current verifier derives historical source presence from the **base record itself**, not by applying amendment bodies to that record, the fix must append exact accepted post-baseline source-presence entries to a new version of that base record at the same repository path, while Git history preserves the previous blob.

The manifest's `authority_normalization_20260925.record_blob_sha` must be updated to the new blob. A separate additive amendment record must document why the base record advanced and cite the previous blob.

Exact newly admitted historical source presence:

Root-J:
- `src/gate1/schema_validator.py`

Root-L:
- `src/gate2/artifacts.py`
- `src/gate2/decision.py`
- `src/gate2/faults.py`
- `src/gate2/recovery.py`
- `src/gate2/verify.py`

Each source group must cite a positive historical write-domain preimage whose exact pointer/value authorizes the corresponding `src/gate1/**` or `src/gate2/**` domain, plus accepted/durable lineage evidence.

This is historical-presence authority only. It grants no current implementation write authority to Root O.

### R4 — remediation convergence candidate

After R1 and R2 independently pass review:

- create `root-o-remediation-convergence-v1` from exact subject `458960a8...`;
- history-preserving merge R1 then R2;
- no product edits in convergence unless a merge conflict occurs; any conflict is a STOP, not opportunistic reconciliation;
- consume R3 admin state as authority metadata only; admin commits are not merged into the product candidate;
- run environment-partitioned full certification plus Root-O blocker-specific reproductions;
- freeze one exact remediation candidate SHA;
- preserve R1/R2 product terminals and evidence heads separately.

### R5 — fresh Root-O re-certification

A **new/fresh** Root-O re-certification context reviews the remediation convergence candidate.

It must:
- independently verify R1/R2/R3 closure;
- rerun the original cold-closure falsification focus where load-bearing;
- rerun complete deterministic certification;
- verify SOURCE-AUTH under the re-certification identity;
- re-adjudicate all Root-O material/deferred findings without silently promoting them;
- emit `SOFTWARE_ARCHITECTURE_COMPLETE_FOR_CURRENT_CHARTER` only if no load-bearing blocker remains.

## Authority boundaries

Still prohibited throughout this package unless separately authorized by a later explicit user instruction:

- canonical-main mutation or merge;
- Gate promotion;
- provider/cloud/model calls;
- model/checkpoint downloads;
- dependency installation or system package mutation;
- protected/archive media;
- real archive execution;
- production render/export;
- Chapter-2 empirical benchmark/scale execution;
- destructive Git, rebase of accepted histories, or force push.

## Evidence discipline

All remediation evidence preserves:

- MEASURED
- MATCHED
- VISUALLY_OBSERVED
- AUDIO_OBSERVED
- EDITORIAL_INFERENCE

`NOT_OBSERVED` remains a state/availability marker, never an evidence class.

No software fix may upgrade semantic/provider timestamps to exact temporal authority.
