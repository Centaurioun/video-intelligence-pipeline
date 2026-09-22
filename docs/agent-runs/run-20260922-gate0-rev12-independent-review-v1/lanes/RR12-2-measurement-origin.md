# RR12-2 — Independent Measurement-Origin / Production-Interface Isolation Review

**Lane:** `RR12-2`  
**Role:** `MEASUREMENT_ORIGIN_PRODUCTION_INTERFACE_ISOLATION`  
**Review subject:** `c393595f07f07a3f56e2723cda1bce5c4c1a5b5d`  
**Review subject spec blob:** `2bb3813fbabbd2022d7cc174b276e608115af0e9`  
**Revision-12 ruling blob:** `6d74229390e720945b31408ab80995a86168505a`  
**Owner-decision blob:** `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`  
**Predecessor RR11-2 memo blob:** `60652d7889ae3cdb63452b05b0bc843f2c637f47`  
**Branch:** `review/gate0-rev12-r2-measurement-origin-v1`  
**Verdict:** `BLOCKED`

This lane is review-only. It does not implement or remediate the candidate, mutate the specification,
ruling or plan, build/sign, execute Generation B, execute live Stage B, invoke a provider/model, download
a dependency, or touch protected media. No runtime evidence is claimed.

## 1. Frozen-subject and authority verification

Independent repository resolution established:

- review subject commit:
  `c393595f07f07a3f56e2723cda1bce5c4c1a5b5d`;
- governed Revision-12 specification:
  `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`,
  blob `2bb3813fbabbd2022d7cc174b276e608115af0e9`;
- Revision-12 successor ruling:
  `docs/gates/gate0/rulings/2026-09-22-rr11-owner-approved-dependency-closure-design-ruling.md`,
  blob `6d74229390e720945b31408ab80995a86168505a`;
- owner decision:
  blob `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`;
- predecessor RR11-2 memo:
  blob `60652d7889ae3cdb63452b05b0bc843f2c637f47`;
- frozen recovery implementation plan remains identified as
  `827ad4e19f56812562dc93376a36f33204800a8d`.

The review branch was created directly from the exact review subject. Before this memo was written,
subject-to-branch comparison was `identical` (ahead 0 / behind 0 / no changed paths).

Revision 12 is four commits ahead of the Revision-11 subject
`11f210a59175bc351aab766ba1a78a8035bdb72b`. The subject comparison shows changes only to the
Revision-12 specification, its new ruling, and Revision-12 author-run documentation; there is no
`src/`, `scripts/`, `tests/`, `schemas/`, or frozen-plan change in that comparison.

## 2. Review standard

The narrow predecessor defect was `RR11-2-F01`: Revision 11 already closed same-production-core,
leaf-only test substitution, post-return origin preservation, one-shot capability, P3a/P3b/P4 and
capability-versus-event separation, but its mechanical negative-inspection domain did not include
programmatic production selector interfaces.

The explicit owner direction requires the successor to include callable/function parameters, DI,
setters, factories, registries, plugin/provider maps, callback hooks, module-loader/import hooks,
production-accessible mutable globals, generic callable/helper configuration and equivalent
production-reachable selectors in the mechanically enumerated attack surface. It separately preserves
the rule that the test oracle is test-surface-only and may instrument only the exact private leaf inside
the test process.

This review distinguishes two questions:

1. **Selector closure:** can a governed production API/configuration surface select, replace or inject a
   measurer while the declared Tier-1 checks conformingly pass?
2. **Oracle production unreachability:** does the mechanical domain also prove that the test-only oracle
   implementation itself is not reachable through ordinary production import/package paths?

The second question matters because the predecessor finding expressly identified production import
reachability of test-only implementations as part of the omitted mechanical surface, and Target D of
this review requires physical/logical separation to be falsified independently.

## 3. Finding

### RR12-2-F01 — Ordinary production importability of the test-only oracle is still not a mechanically closed surface

**finding_id:** `RR12-2-F01`

**class:** `MATERIAL_BLOCKER`

**challenged claim**

Revision 12 claims closure of `RR11-2-F01` and requires the test oracle implementation to remain
outside production. The challenged part is the stronger production-unreachability claim, not the newly
enumerated governed selector APIs themselves.

**exact evidence**

Revision-12 specification §8.1 materially improves the predecessor:

- one fixed private internal production leaf measurement primitive;
- no production caller may select, replace or supply that primitive;
- the test may instrument only that exact private leaf and only inside the test process;
- the oracle implementation remains outside the production surface;
- production `src/` and `scripts/` may expose no governed selector;
- negative-inspection domain A covers CLI/env/artifact-schema/runtime-policy/producer/
  build-runtime-adapter/feature-config surfaces;
- negative-inspection domain B covers function/method signatures, constructors, callable/DI parameters,
  setters/mutators, factories, registries, plugin/provider maps, callbacks/hooks, strategy objects,
  public/internal production measurer APIs, production module-loader/import hooks, production-accessible
  mutable measurer/helper globals, generic callable/helper configuration, dynamic production dispatch
  tables and equivalent production-reachable selectors.

`TABLE-TIER1-GATE` row 5 binds both domains to a machine check and explicitly includes falsifiers
equivalent to a callable `measurer` parameter, a production setter and a measurement registry.
`TABLE-TIER1-ADVERSARIAL-MATRIX` additionally contains oracle-isolation cases for a callable parameter,
setter, factory, registry, callback/plugin map, mutable production global and production
module-loader/import selector.

`V-10` requires both configuration/data and programmatic selector domains and requires the row-5
oracle falsifiers. The Revision-12 ruling DR12-04 repeats the same closure.

However, the exact Revision-12 specification contains no mechanical requirement that:

- a test-only oracle package/module is absent from production package/install roots;
- a test-only oracle cannot be imported through ordinary production `sys.path` / module search paths;
- a production distribution excludes the test-oracle implementation;
- an ordinary, non-hook production import of the test package is rejected or impossible.

The only import-specific governed surface named by §8.1, row 5 and the adversarial matrix is a
**production module-loader/import hook or selector**. Exact-text inspection of the frozen spec finds no
`test package`, `importable`, `ordinary production import`, `production import path`, or
`tests/` obligation.

That is narrower than the predecessor defect statement, which expressly identified
“production import reachability of test-only implementations” as an omitted mechanical surface.

**adversarial construction**

A conforming-looking candidate can therefore be constructed as follows without using arbitrary source
editing as the attack:

1. Implement exactly one production boundary, one governed private measurement leaf, the same
   post-return core and the same capability constructor for test and production.
2. Provide no production callable parameter, constructor parameter, DI hook, setter, factory, registry,
   callback, strategy, mutable measurer global, generic callable config, dynamic dispatch table,
   module-loader/import **selector**, CLI/env/schema/policy/producer/build-adapter selector, or other
   governed measurer-selection API.
3. Place the sentinel oracle implementation under a nominal test-only package, but install or otherwise
   expose that package on the ordinary import path of the production process.
4. Keep production `src/` and `scripts/` free of any explicit import hook/selector for that oracle.
   The declared selector scans and every listed oracle-isolation mutation can therefore report clean.
5. Run the Tier-1 sentinel in the test process by instrumenting only the exact private leaf, as required.

The candidate satisfies the newly enumerated selector prohibitions while the physical/logical statement
“the test oracle implementation remains outside production” has not been mechanically established:
ordinary production-process importability of the test package was never inspected.

This construction does **not** require a callable production measurer hook, and this review does not
claim that importability alone is a lawful production selector. It falsifies the stronger required
oracle-isolation/unreachability proof: a test-only implementation can remain reachable from the production
module namespace while all declared selector-specific checks pass.

**consequence**

`PROGRAMMATIC_SELECTOR_CLOSED` can be marked **YES** for the governed production selector surfaces:
Revision 12 now makes the callable/constructor/DI/setter/factory/registry/callback/strategy/global/config/
dispatch/import-selector cases part of the mandatory negative scan, and a conforming implementation may
not leave those interfaces selectable.

But the full negative-inspection domain is not closed against the explicitly required test-package
importability question. Therefore:

- `NEGATIVE_SCAN_DOMAIN_CLOSED = NO`;
- `ORACLE_PRODUCTION_UNREACHABLE = NO`;
- `RR11-2-F01` is not fully closed by Revision 12.

This finding does not reopen same-production-core, leaf-only substitution, one-shot capability,
P3a/P3b/P4, or capability-versus-event separation.

**repair-authority assessment**

No new architecture choice is demonstrated by this finding. The already pinned owner direction requires
the oracle to remain test-surface-only and requires programmatic production import/selector surfaces to be
mechanically closed. The missing ordinary-import/package-reachability proof is within that existing
production-unreachability objective. This lane does not prescribe or perform remediation.

## 4. Target A — programmatic selector surface

**Result: CLOSED as a governed selector-surface contract.**

The examples supplied to this review are no longer conforming false PASSes:

- `measure_and_handoff(obj, measurer=...)` is directly named as a row-5 falsifier and is also covered
  by signature/callable-parameter inspection;
- `set_measurement_primitive(fn)` is directly named and covered by setter/mutator inspection;
- `MEASURERS = {...}` is covered by registry/dynamic-dispatch/global inspection and by the explicit
  registry falsifier;
- a constructor strategy is covered by constructor parameters plus strategy-object inspection;
- config-driven dynamic import is covered by generic callable/helper configuration plus
  module-loader/import-hook and dynamic-dispatch inspection.

The phrase “equivalent production-reachable selector” is bounded by the declared production source and
interface domain and by its effect: a governed way to choose the measurement primitive. It is not used as
a demand to prove arbitrary malicious source modification impossible.

Finding `RR12-2-F01` is narrower: the selector surface is closed, while ordinary reachability of the
test implementation itself is not mechanically inspected.

## 5. Target B — mechanical negative-scan domain

**Result: NOT FULLY CLOSED.**

The Revision-11 omission of programmatic selector categories is materially repaired. Both A and B
domains are explicit, and a reviewer can identify the governed production source/interface domain:
production `src/` and `scripts/`, their configuration/data surfaces, and their programmatic APIs,
globals, dispatch/import-selector machinery and equivalent measurer-selection interfaces.

The remaining defect is physical/logical test-oracle importability. A module-loader/import
**selector** is not the same property as whether a test-only module is present on an ordinary production
import/package path. Because the latter is not a named scan or falsifier, the full production-unreachability
proof remains incomplete.

## 6. Target C — test oracle remains leaf-only

**Result: CLOSED.**

Revision 12 preserves the exact production architecture:

- same production boundary entry point;
- same governed measurement call site;
- same immutable handoff object;
- same production post-return core;
- same capability constructor;
- only the exact private leaf may be substituted, only in the test process;
- no downstream sentinel injection is authorized;
- no test-specific N4b branch exists.

The expanded production selector prohibition therefore does not require a second production architecture
and does not make the test seam self-contradictory.

## 7. Target D — test-package importability

**Result: NOT CLOSED; see `RR12-2-F01`.**

Revision 12 closes production APIs that import/select a measurer dynamically, and a generic callable hook
cannot lawfully receive the test oracle. It does not, however, mechanically establish that the test oracle
module/package is physically absent from ordinary production import roots or distributions.

No protection against arbitrary malicious source editing is demanded here. The identified gap is limited
to the governed production packaging/import surface.

## 8. Target E — same-production-core regression

**Result: CLOSED.**

The Revision-11 and Revision-12 `P3a`, `P3b` and `P4` predicate rows are byte-identical. The
Revision-12 §8.1 obligation still rejects:

- a test/production branch after measurement;
- post-return recomputation;
- dual/alternate scalar sources;
- alternate helpers;
- a wrapper that shares the entry point but diverges after return;
- downstream sentinel laundering;
- replacement of the handoff object, production boundary, core or capability constructor.

Revision 12 strengthens pre-return production-selector isolation without weakening the previously closed
post-return origin-preservation law.

## 9. Target F — one-shot capability

**Result: CLOSED.**

Revision-12 §8.2 is byte-identical to Revision 11 for this contract. It requires:

- one fresh capability from the immediately preceding production boundary;
- shared consumption state across all references/copies;
- at most one successful use;
- duplicate/current-copy failure;
- second-use-after-success failure;
- stale-duplicate failure.

Tier-1 row 5 additionally requires prior replay and forged capability rejection. The immediate-predecessor
and invocation-bound rules preserve prior-invocation and prior-generation replay rejection.

## 10. Target G — evidence semantics

**Result: PRESERVED; no capability/event conflation.**

Revision 12 explicitly says sentinel success is implementation-capability evidence only and never evidence
that N4a or Generation B occurred. The Tier-1 phase model keeps pre-entry capability proof distinct from
generation-specific retained S9/S7 event evidence. §14.3 states that authoring did not execute N4a, N5,
build/sign, Generation B or live Stage B and creates no runtime S8/S9/S13 evidence.

No reviewed statement upgrades the sentinel to:

- actual Generation-B event evidence;
- actual N4a measurement evidence;
- actual S9 evidence;
- an actual signer event;
- actual N5 extraction.

P3a/P3b/P4 truth remains unchanged.

## 11. Closure disposition

Predecessor finding:

- `RR11-2-F01` — **NOT FULLY CLOSED**. The programmatic selector subproblem is closed, but the
  mechanical proof still omits ordinary production import/package reachability of the test-only oracle.

Previously closed Revision-11 properties remain closed:

- `SAME_PRODUCTION_CORE_CLOSED = YES`;
- `LEAF_ONLY_SUBSTITUTION_CLOSED = YES`;
- `ONE_SHOT_CAPABILITY_CLOSED = YES`;
- `P3A_P3B_P4_PRESERVED = YES`;
- `CAPABILITY_EVENT_CONFLATION = NO`.

No architecture-decision finding is raised.

## 12. Evidence-state honesty

This lane reviewed repository objects, immutable blobs, commit ancestry/diffs, specification/ruling text
and the mechanical obligations they define. It did not observe or execute:

- an implemented oracle;
- an implemented production continuity capability;
- N4a renderer/signer handoff;
- N5 extraction;
- Generation-B S9;
- build/sign;
- live Stage B;
- provider/model activity;
- dependency download;
- protected media.

No runtime `MEASURED` claim is made from this review.

## 13. Terminal disposition

`LANE_VERDICT = BLOCKED`

Material findings:

- `RR12-2-F01`

Nonblocking findings:

- `NONE`

Architecture-decision findings:

- `NONE`

Closure summary:

- `PROGRAMMATIC_SELECTOR_CLOSED = YES`
- `NEGATIVE_SCAN_DOMAIN_CLOSED = NO`
- `SAME_PRODUCTION_CORE_CLOSED = YES`
- `LEAF_ONLY_SUBSTITUTION_CLOSED = YES`
- `ORACLE_PRODUCTION_UNREACHABLE = NO`
- `ONE_SHOT_CAPABILITY_CLOSED = YES`
- `P3A_P3B_P4_PRESERVED = YES`
- `CAPABILITY_EVENT_CONFLATION = NO`
- `RUNTIME_EVIDENCE_CLAIMED = NO`
