# Deferred portfolio intake receipt

**Integration branch:** `portfolio/integration/run-20260913-issue15-pilot1`
**Integration base:** `PILOT_BASE_SHA=57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`
**Integration candidate SHA:** `db0f357dd2fff05018543094bf9719ffeb7fed57` (immutable candidate reviewed by all three initial certifiers)

Intake verified:

- both candidate chains are reachable from the frozen base;
- Controller A and B write paths are disjoint and under their declared cones;
- all consumed shared contracts resolve to the frozen registry SHAs;
- no controller wrote canonical `main` or the other controller cone;
- no network/provider/model/archive/media/destructive operation appears in the
  lane records;
- deterministic order was Controller A (readiness cone), then Controller B
  (orchestration/verification cone);
- no semantic, schema, identity, policy, or stale-base conflict was observed.

This is a documentation-only synthetic integration candidate. It does not
promote Gate 0 or establish real runtime evidence.
