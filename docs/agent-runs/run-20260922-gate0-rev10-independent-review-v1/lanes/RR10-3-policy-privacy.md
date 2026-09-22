# RR10-3 — Independent Policy / Privacy Review

**Lane:** `RR10-3`  
**Role:** `POLICY_CLOSURE_CANONICAL_ROLES_PRIVACY`  
**Mode:** adversarial review-only  
**Review subject:** `47f4456ef813c081f26297237a0801358b5da7fe`  
**Spec blob:** `da2ee29b7162bf6f4c9bd9ca9eac841374a3c6cb`  
**Successor ruling blob:** `92d16cfdcb3bf72eb701a51c09c7cbbc5104830b`  
**Frozen renderer blob:** `77451d264f37d0290175bedacfe7c090371760a8`  
**Governing C² rev-6 blob:** `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`  
**Frozen predecessor implementation-plan blob:** `827ad4e19f56812562dc93376a36f33204800a8d`

## 1. Review constraints and evidence state

This lane did not implement, remediate, edit a specification/ruling/plan, build, sign,
execute Generation B, execute live Stage B, call a provider/model, download a dependency/model,
or access protected/archive media.

The review independently resolved the frozen subject, exact specification blob, exact successor-ruling
blob, exact unchanged renderer blob and governing C² blob from repository objects. Runtime behavior was
not re-observed and no runtime evidence is claimed.

**Verdict: `BLOCKED`.**

One material blocker falsifies the claimed verifier-independence/value closure for dependency-root
permissions. Two narrower nonblocking observations are recorded so they cannot be lost during later
planning/implementation work.

## 2. Findings

### RR10-3-F01

- **finding_id:** `RR10-3-F01`
- **class:** `MATERIAL_BLOCKER`
- **challenged claim:** `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1` independently derives the
  complete expected entitlement policy from verifier-governed truth, and the canonical-role model closes
  dependency-root VALUE widening rather than merely canonicalizing producer-selected permissions.
- **exact evidence:**
  1. `TABLE-NODES` makes `S1 EFFECTIVE_RENDER_INPUT_SNAPSHOT` producer-owned.
  2. P7 derives expected policy from canonical roles **and the S1 dependency-list shape**.
  3. §10.3 states explicitly that dependency-list **cardinalities and order are read from frozen S1** and
     that “frozen S1 supplies the governed list shape”.
  4. §12.2 requires the two list fields to exist but permits each to have length zero and defines every
     supplied member only by the open indexed forms
     `dependency-roots/tool/<i>` and `dependency-roots/python/<i>`.
  5. Neither the Revision-10 specification nor the successor ruling defines an independent authoritative
     dependency inventory, an independently derived expected cardinality, a maximum cardinality, or another
     verifier-owned source that determines which indices should exist.
  6. The frozen renderer really does append both dependency lists and emit
     `sorted(set(x + "/" for x in read))`; therefore every additional valid indexed S1 member creates an
     additional read entitlement value.
  7. Tier-1 row 7 tests wrong dependency **index spelling**, but does not test unauthorized dependency-list
     cardinality/semantic membership; P25 likewise checks exact path role spelling, not independent
     population of the indexed role family.
- **adversarial construction:** use an otherwise lawful S1 containing the eight fixed canonical read
  roots and canonical output root, then supply, for example, 1,000
  `tool_dependency_roots` entries whose values are exactly
  `<GENERATION_ROOT>/dependency-roots/tool/0` through
  `.../tool/999`. Every element has the exact canonical value required for its S1 position. The current
  §10.3 algorithm reads that producer-supplied cardinality, constructs those same 1,000 entries as its own
  expected read policy, applies the renderer's `sorted(set(...))`, and P7 can pass when signed S8 contains
  exactly that widened set. P25 also has no string-level reason to reject it; P10 sees only permitted keys;
  P8 can correctly bind the same widened signed payload.
- **consequence:** expected policy is independent of **observed S8/S2/bundle metadata**, but it is not
  independent of a producer-selected permission-set dimension. The model closes spelling of each indexed
  dependency role while leaving population/cardinality producer-selectable. This defeats the stronger
  claim of complete verifier-derived VALUE closure and makes “closed canonical-role map” false for the
  indexed-role population. The defect also survives later audit because retained exact S1 reproduces the
  same producer-selected list shape.
- **repair-authority assessment:** this cannot be closed merely by faithfully implementing the current
  P7 text. The authority that determines dependency-list membership/cardinality must be defined above the
  implementation layer (or the architecture must explicitly accept producer-selected dependency
  cardinality and narrow the security claim). That is a successor design/specification authority matter.
  No remediation is performed by this lane.

### RR10-3-NB-01

- **finding_id:** `RR10-3-NB-01`
- **class:** `NONBLOCKING`
- **challenged claim:** Tier-1 row 7 is a complete adversarial demonstration of the specification's
  “exact semantic key/value closure”, including plist value types.
- **exact evidence:** the frozen renderer produces a plist Boolean `true` for
  `com.apple.security.app-sandbox` and arrays of strings for the two path entitlements. §10.3 writes those
  expected values explicitly and says `parsed(S8) == verifier_derived_expected_policy(S1)`, but neither
  §10.3 nor Tier-1 row 7 explicitly names type-strict plist equality or a wrong-type adversarial fixture.
  Row 7 enumerates missing/extra keys and path-value mutations but no Boolean↔integer or collection/type
  substitution.
- **adversarial construction:** an implementation can mechanically translate the prose equality into a
  host-language structural equality whose scalar equality is not type-strict (for example, an equality
  relation in which Boolean true compares equal to numeric one). Such a comparator would not model the
  frozen renderer's plist semantic type exactly even though the displayed value appears “equal”.
- **consequence:** the normative expected values strongly indicate the intended types, so this does not
  establish an architecture-level permission bypass by itself; however the current Tier-1 falsifier set
  does not force an implementation to prove type-strict comparison. This is an implementation-verification
  hazard, not the reason for the lane's BLOCKED verdict.
- **repair-authority assessment:** if “exact semantic value” is treated as already type-strict, this can be
  discharged at implementation-plan/Tier-1 test authority. If that reading is disputed, a higher-level
  clarification would be needed. No remediation is performed here.

### RR10-3-NB-02

- **finding_id:** `RR10-3-NB-02`
- **class:** `NONBLOCKING`
- **challenged claim:** historical B1 has not been accidentally left as a *live current* future-generation
  gate anywhere in the Revision-10 architecture.
- **exact evidence:** the current Revision-10 spec contains no
  `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`, no `BASELINE_ANCHOR_NOT_APPLIED`, and no
  `B1_S8_EXTRACTION_SHA256` live predicate/code. P7/P9/Tier-1 row 7/row 21/V-18 and the successor ruling
  all make the new policy closure current and B1 historical only. However the separately frozen
  predecessor implementation-plan blob `827ad4e...` still says `OD-1(a)`-only, “B1 is mandatory and
  unconditional”, defines B1 constants/tests, and assigns P7/P9 to B1.
- **adversarial construction:** treat the old frozen implementation plan as if it were still executable
  implementation authority after Revision 10 and implement its Task 9 literally.
- **consequence:** that would resurrect B1, but it is **not a live Revision-10 gate today** because the
  Revision-10 spec expressly identifies that plan as byte-unchanged and “not revised or approved by this
  turn”, and implementation remains unauthorized. The conflict is therefore a stale lower-authority
  artifact hazard, not a current Revision-10 predicate defect.
- **repair-authority assessment:** any later transition to implementation planning must consume the
  then-governing successor design rather than silently execute the frozen Revision-7-era plan. This lane
  does not edit the plan.

## 3. Target A — expected-policy independence

**Result: NOT CLOSED.**

The fixed-root portion is genuinely independent of observed S2/S8/bundle values: exact S1 values must first
match fixed verifier-derived canonical role paths, and the expected policy is then rebuilt from those role
constants. The indexed dependency-root portion is different. S1 itself supplies the number/order of
dependency entries, and S1 is producer-owned. Exact per-index role spelling prevents arbitrary path strings
but does not prevent the producer from selecting how many canonical permissions exist.

This is a semantic circularity in permission-set shape, not a copy-from-S8 circularity.

The following attacks are otherwise handled correctly:

- missing fixed root: invalid under §10.3/§12.2;
- reordered dependency values: fails because each position must equal its exact indexed role;
- duplicate dependency string: cannot satisfy two different exact indexed-role values;
- zero-length dependency lists: explicitly lawful and faithfully modeled by the unchanged renderer;
- arbitrary in-root descendant, broader ancestor, personal path, outside-root path: rejected;
- `..`, trailing-slash variants, alternate spelling and symlink-resolved alternatives: cannot equal the
  exact canonical S1 role after the required canonicalization/materialization checks;
- `sorted(set(...))` does not hide a valid duplicate-input provenance distinction because a valid S1
  cannot contain the same canonical string in two distinct indexed positions.

The unresolved attack is **extra valid indices/cardinality**, including extremely large cardinalities.

## 4. Target B — closed canonical role map

**Result: path-string mapping closed; indexed-role population not closed. Overall target: NO.**

For every *already selected* fixed or indexed role, the relative path mapping is exact and unambiguous.
The fixed roles are disjoint siblings under the generation root. The write role is a separate sibling from
all read roles. Percent/escape/Unicode/trailing-slash tricks do not create alternate lawful values because
the admissible S1 strings are exact ASCII-derived canonical paths and the renderer's trailing slash is
added after canonicalization.

String-level aliases, arbitrary descendants, broad ancestors and symlink escapes are expressly rejected.

The review distinguishes this from filesystem-object identity. The entitlement renderer consumes path
strings, not inode identities; hard-link or mount identity is therefore not silently treated as a second
canonical path representation. Revision 10 also explicitly says canonical layout is a representation rule,
not authorization to ingest/copy protected material. Governing C² separately retains protected-media
authorization/configuration/path-set closure. This lane does not demand inode identity as part of P7
semantic equality. Any implementation that used filesystem aliasing to evade those separate authorization
controls would be outside the reviewed entitlement-policy model and would not become authorized by this
specification.

The blocker is narrower and direct: the producer can select additional **lawfully spelled indexed roles**.

## 5. Target C — renderer semantics

**Result: MATCH on the admissible-input domain.**

The frozen renderer blob was inspected directly. It:

- obtains the eight named fixed read roots;
- appends `tool_dependency_roots` then `python_dependency_roots`;
- omits falsy fixed entries and defaults missing dependency-list fields to empty;
- applies `Path(...).expanduser().resolve()`;
- adds a trailing slash to read values;
- emits `sorted(set(...))` for read-only values;
- emits one output-root value with a trailing slash;
- emits exactly three keys and serializes the plist with sorted dictionary keys.

Revision 10 deliberately narrows that renderer input domain: all eight fixed roots and both dependency-list
fields must be present even though the renderer itself would tolerate omission. That is a pre-validation
restriction, not a renderer-semantic mismatch.

The renderer's optional CLI `--output-root` override does not invalidate the design because P3a/P3b
require the effective renderer input to come from exact frozen S1 and its canonical `roots.output`; a
separately selected override cannot satisfy that truth condition.

Key ordering is irrelevant to P7's semantic comparison; byte ordering remains relevant to P14's
same-S1 re-render-to-S2 byte equality. The specification preserves that distinction.

## 6. Target D — P7 / P8 / P10 / P25 composition

The intended chain is structurally present:

`exact S1 → expected policy + deterministic S2 → exact signer S2 → embedded payload → exact S8 →
parsed observed policy → P7 exact policy comparison`.

P8 separately requires exact S8 retention and parsed equality to the embedded signed entitlement payload.
P10 separately closes the entitlement key vocabulary and prohibited network keys. P25 separately rejects
raw-discovery/personal-path and noncanonical path values.

Adversarial outcomes:

- correct keys / arbitrary wrong path values: rejected by P7;
- correct keys / broader root: rejected by P7/P25;
- extra key: rejected by P7 and P10;
- missing key: rejected by P7;
- missing fixed path: rejected during S1 validation/P7/P25;
- observed S8 substitution: P6/P8 binding prevents using an alternate subject as lawful evidence;
- producer-expanded **canonical dependency-list cardinality**: can become expected truth and is the F01
  blocker.

P10 and P25 do not cure F01 because they validate key vocabulary and role-path spelling, respectively,
not independently authorized indexed-role membership.

## 7. Target E — historical B1 supersession

**Current live gate: NO.**

The historical literal

`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`

is retained as historical evidence. In Revision 10 it is not consumed by P7/P9/N8, a runtime selector,
the current failure vocabulary, Tier-1 policy-closure row, later-audit row, or V-18. The successor ruling
explicitly supersedes its universal future-generation role.

The stale predecessor implementation plan remains B1-oriented, as recorded in RR10-3-NB-02, but it is not
current execution authority and Revision 10 explicitly does not approve it.

## 8. Target F — privacy / source immutability

**Result: no independent privacy blocker found beyond F01's permission-set widening.**

The canonical generation root removes personal-home strings from future S1 policy values. P25 explicitly
covers raw-discovery bytes, raw-discovery digest/fingerprint, personal fields and the tracked ledger.
§12.3 forbids those raw-discovery classes in tracked artifacts. The successor ruling and specification do
not authorize protected/archive-media copying, source mutation, dependency/model download, network egress
or provider calls; inability to lawfully materialize a required dependency makes the generation
ineligible.

The complete signed application remains transient through N5 and is explicitly prohibited from tracked
retention.

No runtime policy `ALLOW` is created by the design record or S11 result.

## 9. Target G — later audit

**Result: mechanically sufficient retained surfaces, subject to F01's inherited semantics.**

Exact S1 is pinned in S7 and preserved additively into the evidence lineage; exact S8 is retained in S13.
§8.7 and Tier-1 row 21 instruct later audit to read exact S1 and exact S8, independently rebuild the §10.3
expected policy, and re-evaluate P7/P8. No `codesign` re-execution is required.

The later auditor is explicitly forbidden from claiming physical re-observation of historical N4a/N5.
It may only re-evaluate retained bindings.

All canonical-role/list-shape information needed by the *current* §10.3 algorithm survives because exact
S1 survives. That also means the F01 defect survives: later audit faithfully reconstructs the same
producer-selected list cardinality rather than independently proving which dependency roles were entitled
to exist.

## 10. Terminal assessment

- `BASE_VERIFIED=YES`
- `LANE_VERDICT=BLOCKED`
- `MATERIAL_FINDINGS=RR10-3-F01`
- `NONBLOCKING_FINDINGS=RR10-3-NB-01,RR10-3-NB-02`
- `ARCHITECTURE_DECISION_FINDINGS=NONE`
- `EXPECTED_POLICY_INDEPENDENT=NO`
- `CANONICAL_ROLE_MAP_CLOSED=NO`
- `RENDERER_SEMANTICS_MATCH=YES`
- `KEY_VALUE_CLOSURE_CLOSED=NO`
- `HISTORICAL_B1_LIVE_GATE=NO`
- `PRIVACY_MODEL_CLOSED=YES`
- `COMPLETE_APP_RETENTION_AUTHORIZED=NO`
- `RUNTIME_EVIDENCE_CLAIMED=NO`
- `SPEC_MUTATED=NO`
- `RULING_MUTATED=NO`
- `PLAN_MUTATED=NO`
- `IMPLEMENTATION_AUTHORIZED=NO`
- `LIVE_STAGE_B_EXECUTED=NO`
