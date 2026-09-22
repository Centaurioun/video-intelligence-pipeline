# RR11-3 — Independent Dependency Inventory / Policy / Privacy Review

**Lane:** `RR11-3`  
**Role:** `DEPENDENCY_INVENTORY_POLICY_PRIVACY`  
**Mode:** adversarial review-only  
**Review subject:** `11f210a59175bc351aab766ba1a78a8035bdb72b`  
**Spec blob:** `5808c520de1dbdd7a8823381abe1ce98b1cb7752`  
**Successor ruling blob:** `699fa924bdd9a5a229b44e96e7c9d56aa5728958`  
**Frozen renderer blob:** `77451d264f37d0290175bedacfe7c090371760a8`  
**Frozen implementation-plan blob:** `827ad4e19f56812562dc93376a36f33204800a8d`

## 1. Scope, method, and evidence state

This lane reviewed only the frozen subject above. It did not implement or remediate anything, edit the
specification/ruling/plan, build or sign, execute Generation B or live Stage B, call a provider/model,
download a model/dependency, or access protected/archive media.

The review independently resolved the exact frozen specification, successor ruling, renderer, frozen
implementation plan, governing predecessor rulings and C² authority from repository objects. It also
inspected the existing `scripts/stage-b-discover-host.py` only as implementation context because
Revision 11 explicitly states that existing discovery behavior is **not** dependency-inventory authority.

**Verdict: `NEEDS_ARCHITECTURE_DECISION`.**

Revision 11 closes the direct RR10-3-F01 attack in which a producer could select S1 dependency-list
membership/cardinality/order. It also closes RR10-3-NB-01's plist type-strictness gap and preserves
RR10-3-NB-02's old B1-oriented implementation plan as stale non-executable lower-authority material.

However, the replacement `VERIFIER_DERIVED_DEPENDENCY_INVENTORY_V1` does not yet normatively define
the **dependency-discovery universe** that precedes canonicalization. The specification defines what to do
*after a dependency has been discovered*—canonical resolution, within-family de-duplication, UTF-8 bytewise
ordering, zero-based role assignment and lawful materialization—but does not define the exact starting
tool/runtime subjects or the deterministic traversal/closure rule that decides which dependencies are
discovered. Two conforming implementers can therefore derive different permission inventories from the
same nominal governed generation inputs without violating the text.

That is not a local implementation choice because changing that universe changes the read entitlement
membership/cardinality. It requires design/specification authority.

## 2. Finding

### RR11-3-AD-01

- **finding_id:** `RR11-3-AD-01`
- **class:** `NEEDS_ARCHITECTURE_DECISION`
- **challenged claim:** Revision 11 has a complete, closed,
  `VERIFIER_DERIVED_DEPENDENCY_INVENTORY_V1` contract under which dependency membership,
  cardinality and order are independently verifier-derived before S1 freeze, producer permission-set
  control is eliminated, and two conforming implementers derive the same inventory from the same governed
  subjects.
- **exact evidence:**
  1. `TABLE-NODES` now correctly makes S1 verifier-owned, and N2/P25 correctly require verifier
     derivation before S1 freeze. The direct producer-authored S1 list-shape defect from RR10-3-F01 is
     therefore repaired at the S1 ownership/population layer.
  2. §12.2 names the dependency derivation inputs only as the “exact verifier-governed tool/runtime
     subjects already authorized/configured for the generation.” It does not identify the authoritative
     artifact/field/predicate that selects the exact tool subjects, nor the authoritative artifact/field/
     predicate that selects the exact Python/runtime subject.
  3. §12.2's declared “closed deterministic derivation contract” begins after a dependency is already
     “discovered”: resolve each discovered dependency to an event-time canonical source path, collapse
     duplicate source subjects by canonical path **within family**, order the remaining members by UTF-8
     bytewise ascending canonical source path, assign zero-based indices, materialize, and construct S1.
     The normative text never defines the preceding discovery relation itself.
  4. No governing Revision-11 predicate, Tier-1 row or V-check defines whether tool dependency discovery
     means direct Mach-O load commands only, recursive transitive closure, recursive scanning of an entire
     tool tree, how `@rpath`/`@loader_path`-style dependencies are resolved, which system libraries are
     excluded, how optional/dlopen dependencies are treated, when traversal stops, or what a discovery
     error means for eligibility.
  5. The family boundary is likewise not closed. De-duplication is specified only “within family,” while
     the rule that determines whether a discovered library belongs in `tool_dependency_roots`,
     `python_dependency_roots`, or both is not normative.
  6. Tier-1 row 18 starts from “fixed synthetic verifier-governed tool/runtime subjects” and tests
     extra/missing/reordered/duplicate/1,000-entry producer lists plus path/privacy attacks. It does not
     falsify a changed starting subject, a different traversal rule, a direct-only versus transitive
     implementation, an optional/dlopen policy difference, or a mutable alias resolving to a different
     event-time dependency set.
  7. V-18 forbids producer/runtime selectors for dependency membership/cardinality/order and requires
     verifier-produced S1, but it does not bind the exact upstream tool/runtime subjects or the dependency
     graph algorithm from which membership/cardinality are derived.
  8. The existing `scripts/stage-b-discover-host.py` demonstrates why this omission is material but
     cannot cure it: it combines direct `otool -L` inspection, recursive `.so`/`.dylib` tree scanning,
     Homebrew path resolution, a Python-runtime tree scan, and explicit host glob additions for `mpg123`
     and `zstd`; its tool subjects are supplied through CLI/configuration surfaces such as
     `--python`, `--ffmpeg`, and `--ffprobe`. Revision 11 expressly says existing discovery is
     implementation context, not authority.
  9. The successor ruling DR11-05 repeats the requirement for “exact verifier-governed tool/runtime
     subjects” under “one closed deterministic dependency-discovery/materialization contract,” but does
     not itself supply the missing subject-selection or graph-discovery semantics.
- **adversarial construction:**
  - **Same nominal subjects, different discovery closure.** Implementer A derives tool dependencies from
    the direct load-command closure of the exact FFmpeg/FFprobe executables and recursively follows only
    those resolved edges. Implementer B recursively scans the full versioned tool root for all dylibs and
    additionally includes optional/dlopen package roots observable on the host. Both then canonicalize,
    de-duplicate, UTF-8-sort, assign zero-based indices, lawfully materialize and freeze verifier-produced
    S1 exactly as §12.2 requires. The resulting inventories can have different membership/cardinality, and
    therefore different read entitlements.
  - **Python/runtime ambiguity.** One conforming implementation treats the exact Python executable's
    versioned runtime root as the discovery subject; another treats only the executable/direct load
    closure as the subject. The text does not choose between them, so both can produce different
    `python_dependency_roots` while satisfying the stated post-discovery rules.
  - **Mutable Homebrew alias.** If an “authorized/configured” subject is a mutable
    `/opt/homebrew/opt/<formula>` alias rather than an already-frozen resolved source identity, the same
    configured string may resolve to a different Cellar version at another event time. The spec requires
    event-time resolution but does not state whether the governing subject itself is the alias, the
    resolved versioned target, or another immutable identity.
  - **Upstream permission shaping.** Because the authoritative source of the tool/runtime subjects is not
    identified, the text does not independently exclude an implementation that takes a caller/producer-
    shaped configured tool path, then faithfully lets the verifier derive a larger dependency inventory
    from it. That does not falsify the list after derivation; it changes the universe from which the list
    is derived.
- **consequence:** RR10-3-F01 is closed only at the **producer-proposed dependency-list** layer. Permission
  membership/cardinality can still vary at the upstream subject/discovery-policy layer. The expected
  entitlement policy remains independent of S2/S8/bundle bytes and direct producer list proposals, but it
  is not yet independent of an under-specified dependency universe. Consequently
  `DEPENDENCY_INVENTORY_VERIFIER_DERIVED`, `DEPENDENCY_CARDINALITY_CLOSED`,
  `S1_PROVENANCE_CLOSED`, and `EXPECTED_POLICY_INDEPENDENT` cannot be certified YES.
- **repair-authority assessment:** **new design/specification authority is required.** The missing choice
  controls security-relevant entitlement membership, not merely code structure. A successor authority
  would have to bind, at minimum, the exact governing source of the tool subjects, the exact governing
  source of the Python/runtime subject, immutable/event-time subject-resolution semantics, the dependency
  graph traversal/closure rule (including transitive and optional/dlopen treatment), family assignment,
  and fail-closed behavior for unresolved/ambiguous discovery. This lane does not select or write those
  rules.

## 3. Target A/B — dependency inventory authority and producer permission-set control

**Direct RR10-3-F01 construction: CLOSED. Broader deterministic inventory closure: NOT CLOSED.**

Revision 11 successfully prevents the producer from presenting an extra valid dependency index, omitting
an index, reordering, duplicating, choosing list cardinality, or expanding S1 with 1,000 canonical
dependency roles after verifier derivation. S1 is verifier-owned, P25 requires exact equality to the
verifier-derived inventory, and Tier-1 row 18 explicitly falsifies those cases.

The remaining defect is one level earlier. Membership cannot be called independently verifier-derived in
a reproducible normative sense until the verifier is told exactly **what subjects and discovery graph**
produce that membership. Sorting and de-duplication make a discovered set deterministic; they do not make
the set's discovery deterministic.

Therefore:
- direct extra/missing/reorder/duplicate/1,000-entry producer list attack: **rejected**;
- producer-proposed list different from verifier inventory: **rejected**;
- changing the under-specified tool/runtime subject or discovery closure so the verifier derives more
  dependencies: **not normatively closed**;
- physically present but omitted dependency: outcome depends on the missing discovery rule, so **not
  normatively closed**.

## 4. Target C — S1 ownership and provenance

**Ownership text: consistent. Provenance closure: not complete because of RR11-3-AD-01.**

The Revision-11 edits are internally consistent on ownership:
- `TABLE-NODES`: S1 owner = verifier;
- N2: verifier derives and freezes S1;
- P3a: later binding remains to the exact frozen S1 handed to the renderer;
- P7: expected policy consumes exact verifier-produced S1;
- P25: producer list population is non-authoritative;
- S7 still anchors exact S1 bytes;
- Tier-1 row 18 tests population/path privacy;
- later audit reads exact S1 from parent S7.

No reviewed Revision-11 text was found that still treats S1 permission-set fields as producer-authored
truth. The unrelated ownership of S2/S3/S4/S7/S11/S12/S10/S13 is not silently changed by RD11-05.

The provenance claim is nevertheless not fully closed because an exact retained S1 records the canonical
materialized result, not the missing normative rule that determined the historical dependency universe.
S11 can retain an event-time P25 result, and later audit can honestly treat that as historical event
evidence, but that result cannot make an under-specified derivation contract deterministic.

## 5. Target D — type-strict policy equality

**CLOSED. RR10-3-NB-01 is resolved.**

P7 now normatively requires type-strict plist semantics:
- Boolean remains Boolean;
- Boolean `true` is not numeric `1`;
- arrays remain arrays;
- strings remain strings and compare exactly after governed path normalization;
- scalar/collection coercion is forbidden;
- exact key/value sets are required;
- renderer-defined array order is normative.

Tier-1 row 7 explicitly falsifies Boolean→numeric, array→scalar, string→non-string,
scalar/collection coercion and wrong array order. P25 separately rejects duplicate/reordered dependency
population before the renderer's `sorted(set(...))` could conceal it.

No type-strictness blocker remains in this lane.

## 6. Target E — frozen renderer match

**MATCH on Revision-11's narrowed admissible S1 domain.**

The frozen renderer blob `77451d264f37d0290175bedacfe7c090371760a8` was inspected directly. It:
- reads exactly the eight fixed read-root names;
- appends `tool_dependency_roots`, then `python_dependency_roots`;
- applies `Path(...).expanduser().resolve()`;
- appends a trailing slash to each read value;
- emits the read-only array as `sorted(set(...))`;
- resolves one effective output root and emits a one-element read-write array with trailing slash;
- emits plist Boolean `true` for `com.apple.security.app-sandbox`;
- emits exactly the three expected entitlement keys.

Revision 11 lawfully narrows admissible S1 more than the renderer itself: all fixed roles and both
dependency-list fields must exist, canonical role paths must already be materialized, aliases/symlinks are
rejected, and dependency order/population must match verifier derivation. Within that narrowed domain,
§10.3 predicts renderer semantics exactly. P14 still owns byte-exact same-S1 re-render equality; P7 uses
semantic type-strict equality.

RR11-3-AD-01 is upstream of the renderer: it concerns how the dependency population is discovered, not
how the frozen renderer serializes a lawful S1.

## 7. Target F — later audit honesty

**Retained-policy re-evaluation is honest; historical dependency discovery is not falsely re-observed.**

Exact verifier-produced S1 is pinned in S7 and exact S8 is retained in S13. A later audit therefore has
enough retained information to reconstruct §10.3's expected entitlement policy and re-run type-strict
P7/P8 against that historical generation.

The spec and Tier-1 row 21 explicitly prohibit claiming that today's host re-observes the historical host
dependency discovery. Raw discovery bytes, paths, digests and fingerprints are intentionally not retained.

That later-audit rule is honest. It also means a later auditor cannot independently reconstruct the missing
historical discovery universe from today's host. The historical claim must stand on event-time verifier
provenance. RR11-3-AD-01 therefore must be resolved at the event-time normative contract level; later audit
cannot repair it by re-scanning the host.

## 8. Target G — privacy and source immutability

**CLOSED within the reviewed Revision-11 scope.**

No Revision-11 requirement authorizes protected/archive-media copying, source mutation, provider/model
activity, network egress, model/dependency download, or unrestricted Homebrew materialization. §12.2 says
that inability to lawfully materialize a required dependency makes the generation ineligible.

Raw host-discovery bytes, source paths, digests, fingerprints and personal fields remain prohibited from
tracked artifacts including the ledger. Any diagnostic raw hash remains local/untracked. Canonical
generation-root paths, not personal host paths, enter S1.

The complete signed application remains verifier-controlled transient state through N5 and is explicitly
prohibited from tracked retention.

The existing discovery script's Homebrew inspection behavior is not elevated to authorization by being
inspected in this review; Revision 11 itself labels it implementation context only.

## 9. Target H — historical B1 / stale old plan

**No live historical-B1 gate. RR10-3-NB-02 remains nonblocking and is adequately bounded.**

The Revision-11 spec:
- fixes `OD_1_B_ONLY` by design authority;
- has no S5/S6 runtime branch-selection nodes;
- says historical B1 is historical evidence only, not a future predicate;
- does not restore `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` or
  `BASELINE_ANCHOR_NOT_APPLIED` as current failure codes;
- makes P7/P9/N8/Tier-1/later-audit use verifier-derived policy closure rather than historical B1;
- requires V-21 to preserve the old plan blob while preventing it from becoming current authority.

The successor ruling says the same and explicitly identifies the frozen implementation plan blob
`827ad4e19f56812562dc93376a36f33204800a8d` as stale lower-authority material that is not approved or
executable.

The old plan still contains B1 constants, B1-oriented P7/P9 code/tasks, and historical failure-code names.
That is expected stale content and would be dangerous only if a future actor ignored the current
authority order and executed the old plan as current authority. Revision 11 does not silently rely on it
and does not make it executable.

## 10. Closure disposition of the three RR10-3 findings

| Prior finding | Revision-11 disposition |
|---|---|
| `RR10-3-F01` | **Direct producer-list-shape attack closed, but successor closure incomplete.** New architecture-decision finding `RR11-3-AD-01` captures the remaining upstream subject/discovery-universe ambiguity. |
| `RR10-3-NB-01` | **CLOSED.** Type-strict plist semantics are normative and Tier-1 wrong-type falsifiers are explicit. |
| `RR10-3-NB-02` | **CLOSED as a live-gate concern.** Old plan remains byte-unchanged historical/stale lower-authority material and is explicitly non-executable. |

## 11. Terminal assessment

- `BASE_VERIFIED=YES`
- `LANE_VERDICT=NEEDS_ARCHITECTURE_DECISION`
- `MATERIAL_FINDINGS=NONE`
- `NONBLOCKING_FINDINGS=NONE`
- `ARCHITECTURE_DECISION_FINDINGS=RR11-3-AD-01`
- `DEPENDENCY_INVENTORY_VERIFIER_DERIVED=NO`
- `DEPENDENCY_CARDINALITY_CLOSED=NO`
- `S1_PROVENANCE_CLOSED=NO`
- `EXPECTED_POLICY_INDEPENDENT=NO`
- `TYPE_STRICT_EQUALITY_CLOSED=YES`
- `RENDERER_SEMANTICS_MATCH=YES`
- `HISTORICAL_B1_LIVE_GATE=NO`
- `PRIVACY_MODEL_CLOSED=YES`
- `COMPLETE_APP_RETENTION_AUTHORIZED=NO`
- `RUNTIME_EVIDENCE_CLAIMED=NO`
- `SPEC_MUTATED=NO`
- `RULING_MUTATED=NO`
- `PLAN_MUTATED=NO`
- `IMPLEMENTATION_AUTHORIZED=NO`
- `LIVE_STAGE_B_EXECUTED=NO`
