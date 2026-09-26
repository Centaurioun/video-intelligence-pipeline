# Epoch 5 Template — Gate-3 Protected / Production Work V1

**Activation:** DORMANT_CONDITIONAL / STRICT OWNER-AUTHORIZATION GATE

This template exists so the later workflow is explicit. Its presence is NOT authorization.

## Hard entry predicates

Require a NEW explicit current owner authorization naming:
- protected/archive media scope, if any;
- exact source set and immutability policy;
- exact editing/render/export scope;
- production vs non-production status;
- output destination/retention policy;
- human editorial decision authority;
- QC acceptance protocol;
- network/provider/model permissions if any;
- Gate-3 maturity/promotion scope, if any.

Without that explicit authorization:

`GATE3_PROTECTED_PRODUCTION_BLOCKED_AUTHORIZATION`

and perform no protected-media access.

## Mission

Execute only the owner-authorized Gate-3 validation/production scope.

Do not infer authority from earlier generated-media E2E success.

## Invariants

- source media immutable;
- exact edit boundaries use source-native PTS/timebase;
- semantic/model timestamps never become exact boundaries;
- human editorial decision remains explicit;
- render/export provenance is versioned;
- technical QC and editorial QC remain distinguishable;
- receipts bind actual bytes/streams;
- evidence class is not upgraded silently;
- production claim requires production-authorized evidence.

## Six cycles

1. owner authority/media scope;
2. temporal/editorial lineage;
3. render/export provenance;
4. technical/editorial QC;
5. receipt/immutability/security;
6. independent final production/Gate claim challenge.

## Terminal

Use the terminal vocabulary supplied by the NEW owner authorization.

Absent such vocabulary, do not invent PASS; report authorization block.
