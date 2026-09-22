# RR13-2 — Independent Oracle Package / Import Isolation Review

**Lane:** `RR13-2`  
**Role:** `ORACLE_PACKAGE_IMPORT_ISOLATION`  
**Review subject:** `7360cfb98c619eb21850405c3da613906a595c0a`  
**Review subject spec blob:** `5c9749a591640bdbb7fe5966b1724621a25f883c`  
**Revision-13 ruling blob:** `96889dd8a309e5056dd8cdea7ebae9a867eae6f8`  
**Predecessor RR12-2 memo commit:** `213d7ef8032eb6098d651518d8efc894f4d0ab4e`  
**Predecessor RR12-2 memo blob:** `ee49e08862b8efdb565079fe8b7a45cea88afa6e`  
**Branch:** `review/gate0-rev13-r2-oracle-isolation-v1`  
**Verdict:** `PASS`

This lane is review-only. It does not implement or remediate the candidate, mutate the specification,
ruling or plan, build/sign, execute Generation B, execute live Stage B, invoke a provider/model, download
a dependency, or touch protected media. No runtime evidence is claimed.

## 1. Frozen-subject and authority verification

Independent repository resolution established:

- review subject commit:
  `7360cfb98c619eb21850405c3da613906a595c0a`;
- governed Revision-13 specification:
  `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`,
  blob `5c9749a591640bdbb7fe5966b1724621a25f883c`;
- Revision-13 ruling:
  `docs/gates/gate0/rulings/2026-09-22-rr12-a2r-seed-authority-remediation-design-ruling.md`,
  blob `96889dd8a309e5056dd8cdea7ebae9a867eae6f8`;
- predecessor RR12-2 memo:
  `docs/agent-runs/run-20260922-gate0-rev12-independent-review-v1/lanes/RR12-2-measurement-origin.md`,
  blob `ee49e08862b8efdb565079fe8b7a45cea88afa6e`.

The review branch was created from exactly the frozen subject. Before this memo was written,
subject-to-branch comparison was `identical` (ahead 0 / behind 0 / no changed paths).

Revision 13 is five commits ahead of the Revision-12 review subject
`c393595f07f07a3f56e2723cda1bce5c4c1a5b5d`. The comparison contains exactly three paths:

1. `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`;
2. `docs/gates/gate0/rulings/2026-09-22-rr12-a2r-seed-authority-remediation-design-ruling.md`;
3. `docs/agent-runs/run-20260922-gate0-rev13-remediation-v1/author-final-verification.md`.

No implementation, test, schema, script or frozen-plan path appears in that subject delta.

## 2. Review standard and predecessor defect

RR12-2 closed the programmatic selector subproblem but left `RR12-2-F01`: the specification did not
mechanically prove that a test-only oracle implementation was absent from ordinary production
package/import reachability.

The Revision-13 closure is accepted only if the governed Tier-1 contract itself, rather than prose-only
intent, requires mechanical checks over:

- production source/package/install/dependency/distribution surfaces;
- ordinary production `sys.path` and module-search closure;
- plain import failure in the governed production environment;
- production re-export/alias paths;
- the already-closed programmatic selector surfaces;
- the same production boundary/core and leaf-only test substitution;
- one-shot/replay/forgery properties;
- capability-versus-runtime-event separation.

The review does not require immunity against arbitrary malicious mutation of an otherwise governed
environment.

## 3. RR12-2-F01 closure result

**Result: CLOSED.**

Revision-13 §8.1 adds a third mandatory negative-inspection domain:

> physical/logical ordinary production package/import surface.

Normatively, the oracle must exist only in test-owned source/package roots and be absent from production
source roots, production package/install manifests, production dependency manifests/distributions,
ordinary production `sys.path`, production module-search closure, and production import-graph
re-export/alias surfaces. A plain ordinary import from the governed production environment must fail.

Crucially, this is not left as prose-only intent. §8.1 says Tier-1 **must mechanically inspect all three
domains** and must prove package/install exclusion, production-source exclusion, module-search
non-resolution, ordinary-import failure, no production re-export/alias, and test-path validity only while
ordinary production import remains impossible.

`TABLE-TIER1-GATE` row 5 repeats those requirements as its **Machine check**, including
`Negative-scan C`, and makes every selector/package/import/re-export mutation fail before B.
`V-10` separately requires row 5 to enumerate that package/import domain and mechanically require
package/install/source-root exclusion, `sys.path`/module-search non-resolution, ordinary import failure,
and no re-export/alias. The Revision-13 adversarial matrix contains 13 oracle-isolation cases, including
production package/source placement, ordinary module-search resolution, dependency/install-manifest
inclusion, production re-export/alias, ordinary import success, and the valid isolated control.

This closes the exact omission identified by RR12-2-F01.

## 4. Target A — production package exclusion

**Result: CLOSED.**

The required Tier-1 machine surface rejects the requested false-PASS constructions:

| Adversarial construction | Why it cannot conformingly pass Revision 13 |
|---|---|
| oracle source under a package included by the production wheel | violates production source/package/install/distribution exclusion; if importable, also violates module-search and ordinary-import failure |
| `tests` package accidentally shipped | the test oracle is then in the production distribution/install closure and cannot satisfy package/source exclusion |
| namespace package exposing the test oracle | ordinary production module search resolves the oracle, violating Negative-scan C |
| editable install exposing the repository test tree | the governed production `sys.path`/module-search closure reaches the test tree; ordinary import can resolve and must therefore fail the Tier-1 check |
| production extra/dependency pulling a test-oracle package | violates production dependency-manifest/distribution exclusion and, when installed, module-search/import non-resolution |
| generated package metadata including the oracle module | governed packaging/install/distribution metadata may not include the oracle implementation; metadata that does not correspond to reachable oracle implementation does not itself falsify implementation isolation |
| production zip/egg containing the oracle | it is a production distribution/install surface; if added to import search, it also violates ordinary module-search/import failure |

Revision 13 does not need to enumerate the literal words `wheel`, `egg`, or `editable` to cover
these forms: the machine obligation is defined over the governed production distribution/install and
actual module-search/import closure, not one packaging backend.

## 5. Target B — ordinary import reachability

**Result: CLOSED.**

The following governed-environment variants all violate the required machine property that production
`sys.path`/module search cannot resolve the oracle and that ordinary production import must fail:

- repository root added to production `sys.path`;
- parent namespace package exposing the oracle;
- a governed `.pth` entry;
- editable-install path injection;
- a site-packages copy;
- a zipimport path;
- a production-controlled `PYTHONPATH` equivalent.

The contract is correctly scoped to the governed production environment. It does not claim immunity
against arbitrary post-certification malicious user mutation.

## 6. Target C — re-export / alias

**Result: CLOSED.**

A direct production re-export such as

`from tests.oracle import SentinelOracle`

cannot satisfy Revision 13 because:

1. the underlying test oracle must first be resolvable from the production import closure, which is
   forbidden; and
2. production re-export/alias surfaces are independently forbidden and mechanically checked.

The same result holds for the requested lazy variants:

- package-level alias: directly within the no-re-export/alias obligation;
- `__getattr__` that imports the test oracle: the oracle must resolve in the governed production
  environment, violating module-search/import closure, and the production module becomes an alias surface;
- `importlib` wrapper/custom import path: a production module-loader/import hook or dynamic production
  dispatch surface is already prohibited by Negative-scan B; if it resolves the test oracle through normal
  search, Negative-scan C also fails.

A byte-for-byte or semantic oracle implementation copied into production source would not become a
permitted alias escape: §8.1 separately forbids the oracle implementation itself in production source.

## 7. Target D — selector regression

**Result: CLOSED.**

Revision 13 preserves the Revision-12 selector domains. Negative-scan B still explicitly covers:

- function/method signatures;
- constructor parameters;
- callable/dependency-injection parameters;
- setters/mutators;
- factories;
- registries;
- plugin/provider maps;
- callbacks/hooks;
- strategy objects;
- public/internal measurer APIs;
- module-loader/import hooks;
- mutable production measurer/helper globals;
- generic callable/helper configuration;
- dynamic dispatch;
- equivalent production-reachable selectors.

The adversarial matrix still includes callable `measurer`, setter, factory, registry, callback/plugin
map, mutable global and module-loader/import-selector mutations. CLI/environment/schema/runtime-policy/
producer/build-adapter/feature-config selectors remain separately covered by Negative-scan A.

No Revision-13 text re-opens a lawful programmatic measurer-selector route.

## 8. Target E — same production core / leaf-only substitution

**Result: CLOSED.**

Revision 13 preserves:

- one production boundary entry point;
- one governed S1/S2 measurement call site per handoff;
- one fixed private internal production measurement primitive;
- the same production post-return
  `measurement result => continuity state => capability` core in test and production;
- the same immutable handoff object;
- test instrumentation only of the exact private leaf, only inside the test process;
- no swap of the handoff object, production boundary, core or capability constructor;
- no post-return discriminator;
- no alternate scalar source;
- no recomputation, metadata interception or second constructor.

Row 5 requires split/recompute/helper mutations to fail and requires the same post-return code identity.
No downstream sentinel injection path is authorized.

## 9. Target F — one-shot capability

**Result: CLOSED.**

Revision 13 §8.2 requires N4b to accept only the fresh capability from the immediately preceding production
boundary. All references/copies share one consumption state and exactly one use may succeed. It explicitly
rejects:

- duplicate/current copy;
- second consumption after success;
- stale duplicate after original consumption.

Tier-1 row 5 additionally requires replay and forged capability rejection. Thus copied, second-use, stale,
replayed and forged capabilities cannot conformingly pass.

## 10. Target G — evidence semantics / P3a-P3b-P4

**Result: PRESERVED.**

The Revision-13 `P3a`, `P3b` and `P4` predicate rows are byte-identical to the Revision-12 subject.
They continue to distinguish pre-entry capability proof from generation/later retained-event verification.

The specification explicitly states that sentinel success is implementation-capability evidence only and
never evidence that N4a or Generation B occurred. §14.2 likewise states that pre-entry capability PASS is
never evidence that a future N4a event already occurred. The Revision-13 ruling states that synthetic/
Tier-1 tests do not prove Generation-B execution, N4a measurement, S9 event, N5 extraction/signer event,
live Stage-B PASS, or any new evidence class, and does not upgrade `NOT_OBSERVED`.

Therefore:

- `P3A_P3B_P4_PRESERVED = YES`;
- `CAPABILITY_EVENT_CONFLATION = NO`;
- no runtime evidence is claimed by this review.

## 11. Finding

### RR13-2-N01 — author verification reports 73 adversarial rows, while the frozen matrix contains 78

**finding_id:** `RR13-2-N01`

**class:** `NONBLOCKING_DOCUMENTATION_INCONSISTENCY`

**challenged claim**

The Revision-13 author-final-verification memo claims a fresh derived
`Tier-1 adversarial row count | 73`.

**exact evidence**

At the frozen subject, author-final-verification line 138 records `73`.

Independent row enumeration of `TABLE-TIER1-ADVERSARIAL-MATRIX` in the frozen specification counts
**78 data rows** (excluding the header and separator), distributed as:

- Seed authorization: 14
- Native slice: 5
- Edge universe: 9
- Mach-O graph: 8
- Context closure: 6
- TOCTOU: 3
- Domain: 5
- System: 1
- Optional seeds: 6
- Inventory: 8
- Oracle isolation: 13

The data rows occupy the frozen table from specification lines 1609 through 1686 inclusive.

**adversarial construction**

No runtime construction is required. A deterministic row-count parser over the table produces 78, not 73.

**consequence**

This falsifies one author-side bookkeeping/self-verification statement. It does **not** reopen
RR12-2-F01 or any reviewed continuity property:

- the specification does not declare a §3.3 adversarial-row-count echo on which Tier-1 validity depends;
- all 13 oracle-isolation rows are present;
- `V-10` checks the required oracle falsifiers and package/import mechanical obligations rather than the
  incorrect author-memo count.

Therefore this finding is nonblocking for this lane's mission.

**repair-authority assessment**

No architecture decision is required. Correcting historical author-run bookkeeping would be a documentation
remediation outside this review lane's write authority. This lane performs no remediation.

## 12. Adversarial conclusion

No conforming false-PASS was found for RR12-2-F01.

The key distinction from Revision 12 is that Revision 13 no longer relies on the sentence “oracle remains
outside production.” It binds that statement to a governed Tier-1 machine-check surface over production
package/install/dependency/distribution state, source roots, actual production module-search/import
reachability, and re-export/alias closure.

The named Python packaging/import mechanisms in the task are different mechanisms for entering those same
governed surfaces; none escapes the semantic machine obligation. A candidate implementation that tests only
one easy import form while leaving a governed `.pth`, editable, namespace, site-packages, zipimport, lazy
alias or equivalent production reachability path would fail the Revision-13 contract even if its shallow
test suite reported green.

## 13. Evidence-state honesty

This lane reviewed repository objects, immutable blobs, commit ancestry/diffs, specification/ruling text,
and their deterministic document-level obligations. It did not execute or observe:

- an implemented oracle;
- an implemented production continuity capability;
- build/sign;
- Generation B;
- N4a runtime measurement;
- N5 extraction/signer event;
- live Stage B;
- provider/model activity;
- dependency install/download;
- protected media.

No runtime `MEASURED` claim is made.

## 14. Terminal disposition

`LANE_VERDICT = PASS`

Material findings:

- `NONE`

Nonblocking findings:

- `RR13-2-N01`

Architecture-decision findings:

- `NONE`

Closure summary:

- `PRODUCTION_PACKAGE_EXCLUSION_CLOSED = YES`
- `ORDINARY_IMPORT_REACHABILITY_CLOSED = YES`
- `REEXPORT_ALIAS_CLOSED = YES`
- `PROGRAMMATIC_SELECTOR_CLOSED = YES`
- `SAME_PRODUCTION_CORE_CLOSED = YES`
- `LEAF_ONLY_SUBSTITUTION_CLOSED = YES`
- `ONE_SHOT_CAPABILITY_CLOSED = YES`
- `P3A_P3B_P4_PRESERVED = YES`
- `CAPABILITY_EVENT_CONFLATION = NO`
- `RUNTIME_EVIDENCE_CLAIMED = NO`

This memo does not self-embed its own commit/blob identity because that would create a self-reference.
Those values are emitted in the external terminal handoff after the commit is created and independently
re-read.
