# Gate-0 Task-4 post-Task-3 successor-spec amendment

**Date:** 2026-10-02
**Status:** written-spec review pending; owner rulings resolved; not implementation authority
**Implementation plan:** not authorized
**Implementation:** not authorized
**Problem:** `P-G0R-T9-PROJECTION-DATAFLOW=OPEN`
**Tasks 4–12:** parked

## 1. Purpose and authority

This narrow amendment defines the Task-4 boundary after acceptance of Task 3 and records the owner rulings that close the prior design questions. It does not rewrite the frozen predecessor, authorize implementation, or resume any parked task. It is limited to the Task-4 ownership/interface change forced by accepted Task-3 behavior and the owner-resolved coverage and same-flow boundaries below.

Authority is bound to these immutable Git objects:

| Artifact | Exact binding |
|---|---|
| Frozen predecessor successor spec | `docs/superpowers/specs/2026-09-27-g0-v7-task9-projection-dataflow-successor-spec.md`, blob `d3d7a4611e375317e651049bceb345fe0d879744` |
| Frozen predecessor implementation plan | `docs/superpowers/plans/2026-09-27-g0-v7-task9-projection-dataflow-successor-implementation-plan.md`, blob `5770a349b2b052e201d9c49b78092cb41bb38d39` |
| Accepted Task-3 successor spec | `docs/superpowers/specs/2026-10-02-g0-task3-capture-semantics-successor-spec.md`, spec commit `503add9cd5071e262ba05a1030c18d85c64f52cd`, blob `fe4024aba0c9428aa2e69d070ab1c906fae99fc9`, SHA-256 `3dccaf1118fbf382bc23802afda019aa0c66aa27d2cd3ff11452a84ecd489c73` |
| Accepted Task-3 successor plan | `docs/superpowers/plans/2026-10-02-g0-task3-capture-semantics-successor-implementation-plan.md`, plan commit `6413a17a605c320c2499266abf1ce15a9c127404`, blob `1c75dcc613ac23d7db1a0873cb8731a92f2a0db2` |
| Accepted Task-3 candidate | commit `a7075eb1bf8b7e7344f937e72d96cf573b3174a9`, tree `a27c26bb9ca3eab2f711418a5364fb93dfe75c01` |
| Task-3 final owner-acceptance evidence | commit `06b86219f8f5a73d158f83d8a4453425ac58a35c` |

The Task-3 acceptance record binds the candidate and says Tasks 4–12 remain parked. Acceptance of Task 3 is evidence for its frozen capability only; it is not approval of this text or authority to execute Task 4.

## 2. Why this amendment is required

The predecessor assigns Task 3 source capture and Task 4 a Mach-O/superblob/CodeDirectory parser returning `_ParsedSignedImageProjection` (`5770…:110–125`; `d3d…:139–148`). The accepted Task-3 implementation now parses those raw structures while capturing the three source inputs. It validates Mach-O load-command and signature extents, the five-entry superblob inventory and member headers/extents, alias/overlap cases, CodeDirectory layout and hashes, special-slot relationships, and produces the immutable projection-source members and `CodeDirectoryIdentity`.

Task 4 cannot run unchanged: a second parser would duplicate structural authority, while its approved input no longer contains the whole executable/superblob or Requirements/CMS preimages. Task 4 nevertheless remains a separate step because Task 5 consumes the private parsed value. Its role is a closed retained-value handoff. Accepted Task-3 structural checks are consumed as capture-time guarantees; Task 6 owns same-flow construction and later exact handoff binding.

## 3. Ownership boundary

### 3.1 Task 3 — accepted and frozen

Task 3 permanently owns the accepted source-capture behavior: exact registered transient-application provenance and verifier-owned capture lifecycle; the three physical inputs; one immutable executable acquisition; its supported 64-bit Mach-O and embedded-signature parsing; required inventory, header, bounds, alias/overlap, CodeDirectory and special-slot checks actually implemented; Info.plist and CodeResources relationships; Requirements/CMS digest computation without retaining their preimages; and immutable publication of the source values, `CodeDirectoryIdentity`, provenance references, and refusal/cleanup outcome.

This amendment does not move those checks back into Task 4, widen Task-3 output, or authorize reopening Task 3. Task-3 behavior is an accepted capture-time observation. It is not described as an independent Task-4 reparse.

### 3.2 Task 4 — proposed residual boundary

Task 4 consumes the exact accepted `VerifiedSignedImageProjectionSource` and the exact `N4ABoundaryPrimitive` supplied by its caller. It validates exact input types and observable closed retained-source shape, preserves both supplied object identities, and produces the private `_ParsedSignedImageProjection` required by Task 5. Task 4 does not authenticate whether arbitrary arguments came from the same N4A invocation. The verifier-owned Task-6 N4A boundary owns that same-flow relationship across the exact application, source capture, primitive, Tasks 4–5, and complete handoff.

### 3.3 Tasks 5–8 — unchanged

Task 5 remains the owner of public `SignedImageProjection` construction, the seven byte-exact projected source members, the canonical `identity.json` schema and serialization, and `project_signed_image`. Task 6 retains the mandatory additive `n4b_handoff` field, atomic four-to-five-field result transition, single measured primitive, and exact handoff aliases; this amendment clarifies that Task 6 also owns the same-flow relationship already implicit in its N4A boundary orchestration. Task 7 retains explicit-handoff-only N4B sealing. Task 8 retains the exact additive B tree. No behavior is moved into Task 4.

## 4. Task-4 interface and parsed-value meaning

The interface remains exactly:

```python
def _parse_signed_image_projection_source(
    source: VerifiedSignedImageProjectionSource,
    measured_primitive: N4ABoundaryPrimitive,
) -> _ParsedSignedImageProjection: ...
```

The helper requires the exact approved input types. It does not construct, copy, normalize, substitute, or recompute the primitive; it preserves the exact supplied primitive object. Task 4 does not infer or authenticate same-flow origin from value equality and does not reject an arbitrary source/primitive pair solely because an independent association oracle is absent. Task 6 supplies the source and primitive from one verifier-owned N4A flow and binds the resulting complete handoff to that flow’s exact capability/lifecycle. Field-value equality alone is not a same-flow proof.

`_ParsedSignedImageProjection` is a private transport value, not a provenance authority. Its minimum semantic contents are exact aliases/references to:

| Value | Required relationship |
|---|---|
| `source` | `is source`; the original provenance-bearing Task-3 object |
| `measured_primitive` | `is measured_primitive`; the exact object supplied to Task 4, without an origin claim |
| `source_application`, `repository_context` | `is source.source_application` and `is source.repository_context`; no reconstructed references |
| generation | the exact `source.generation_identity` value; exact `str`, unchanged |
| Seven retained members | Each is the exact `bytes` object held by the corresponding source field (`is`): executable code region, Info.plist, CodeResources, superblob index, CodeDirectory, Entitlements, and DER-Entitlements |
| Requirements/CMS values | The exact lowercase SHA-256 string objects from the source (`is`); no preimage or recomputed digest |
| `special_slot_state` | The exact immutable tuple object from the source (`is`), with frozen −1…−7 order and −4/−6 structural-zero bytes |
| `code_directory_identity` | The exact source object (`is`); scalar values are unchanged and its digest tuples retain exact tuple/reference semantics, not copies or recomputations |

There are no parser-derived offsets, raw signature buffers, Requirements/CMS blobs, or duplicate equivalents in this value. Any direct member aliases exposed for Task 5 must preserve the `is` relationships above, including `parsed.measured_primitive is measured_primitive`. No field may imply that Task 4 independently re-observed discarded bytes or authenticated the primitive’s origin. The exact primitive remains available to Task 5 through the parsed handoff as already specified.

The residual closed-source validation is limited to retained-value type, shape, and cross-field consistency; it does not authenticate source provenance or reparse bytes. Before constructing the parsed value, Task 4 MUST require the exact approved source and primitive classes; exact `bytes` for each retained byte member; exact lowercase 64-character SHA-256 strings for the Requirements/CMS digests and identity digest fields; an exact 52-byte superblob-index member; an exact seven-element ordered `special_slot_state` tuple whose entries are exact two-element tuples `(exact int, exact 32-byte bytes)` for slots −1…−7; and the exact `CodeDirectoryIdentity` class. Its `code_limit` and `page_size` MUST each be exact positive `int` values (a `bool` is not accepted as an integer); `code_slot_sha256` MUST be an exact tuple of lowercase 64-character SHA-256 strings; and `special_slot_sha256` MUST be an exact seven-entry ordered tuple of exact two-element tuples `(exact int, exact lowercase SHA-256 string or None)`, with slot numbers exactly −1…−7 in that order, matching `special_slot_state`, and `None` only at −4/−6. The −4/−6 state bytes MUST be zero. The code-slot count MUST equal `ceil(code_limit / page_size)`, `code_limit` MUST equal the retained executable-code-region byte length, and the Requirements digest MUST equal the −2 identity digest and corresponding retained special-slot digest. For every bound special slot, the identity digest value MUST agree with the hex representation of the retained special-slot bytes; −4/−6 retain zero bytes and `None` digest values. Task 4 does not recompute hashes, inspect any blob header, parse the index, or derive offsets to perform these shape/consistency checks. These checks validate only relationships available directly in the immutable Task-3 output.

## 5. Prohibitions

Task 4 MUST NOT:

- open or reopen application, repository, executable, Info.plist, or CodeResources filesystem paths, or perform filesystem I/O to recover a source value;
- reread the executable or any other Task-3 physical input;
- add a second Mach-O, superblob, or CodeDirectory parser, parser callback, selector, path, or member list;
- reconstruct, retain, serialize, or expose Requirements/CMS preimages;
- duplicate Task-3 validation by parsing accepted structure a second time;
- weaken Task-3 provenance or use the parsed value as alternate provenance authority;
- create the public projection, `identity.json`, canonical serialization, or a complete projection; or
- implement Task-6 wiring, N4B sealing, or B-tree creation.

## 6. Historical Task-4 requirement disposition

Every historical Task-4 responsibility in the bound predecessor spec and plan has exactly one disposition below. Historical artifacts remain immutable.

| Historical Task-4 requirement | Single disposition | Amended meaning |
|---|---|---|
| Modify projection module, fixtures, and projection tests (`5770…:112–115`) | `TASK4_RESIDUAL_GUARANTEE` | Task 4 creates only the private parsed handoff and residual tests; implementation remains separately unauthorized. |
| Consume Task-3 verified source (`5770…:117–119`) | `TASK4_RESIDUAL_GUARANTEE` | Require exact `VerifiedSignedImageProjectionSource` type and preserve the supplied object. |
| Preserve and validate the N4A same-flow relationship | `TASK6_SAME_FLOW_GUARANTEE` | Task 6 orchestrates the exact application, one primitive, source capture, Tasks 4–5, and complete handoff binding. |
| Produce `_parse_signed_image_projection_source(source, measured_primitive) -> _ParsedSignedImageProjection` (`5770…:119`; `d3d…:142–148`) | `TASK4_RESIDUAL_GUARANTEE` | Keep the private helper and Task-5 seam; Task 4 preserves the exact primitive object without authenticating its origin. |
| Validate Mach-O, superblob, and CodeDirectory raw relationships (`5770…:119`) | `TASK3_ACCEPTED_GUARANTEE` | Accepted Task-3 capture parsing is the authoritative observation. Task 4 consumes its retained results and does not reparse. |
| Enforce neighboring offsets, declared bounds, inventory, and overlap (`d3d…:38–40`) | `TASK3_ACCEPTED_GUARANTEE` | Exact rule is §8: each end is at or before the next higher offset; final end is at or before declared total length. Gaps and trailing unused bytes are allowed. |
| Preserve exact source references and parsed immutable inputs for Task 5 (`5770…:123`) | `TASK4_RESIDUAL_GUARANTEE` | §4 requires exact source/member/tuple/digest/identity references; no copy or recomputation. |
| Keep public projection and canonical identity bytes out of Task 4 (`5770…:123`; `d3d…:148`) | `TASK5_UNCHANGED_RESPONSIBILITY` | Task 5 owns public projection and canonical serialization. |
| RED tests for malformed raw index, offsets, blob length/magic, CodeDirectory, zero slots, and digest mismatch (`5770…:121–124`) | `REGRESSION_ONLY` | Task-3-enforced malformed-input cases are regression/precondition coverage, not new Task-4 RED. |
| Repeat accepted raw-structure validation in a Task-4 parser | `SUPERSEDED_DUPLICATE` | A second raw parser would duplicate accepted Task-3 authority and is prohibited. |
| Task-5 dependency on the private parsed value (`5770…:134–140`) | `TASK5_UNCHANGED_RESPONSIBILITY` | Task 5 consumes the parsed value and exact primitive, then constructs the public projection and canonical identity JSON. |

## 7. Task-4 acceptance and TDD successor semantics

After a separate implementation plan is authorized, genuine Task-4 RED tests target the new private handoff behavior. No test has been added or run by this specification session.

Genuine future Task-4 RED candidates:

1. the helper/private parsed representation is absent or lacks the amended behavior;
2. an exact valid Task-3 source transforms to the private parsed value without filesystem access or raw-source reparsing;
3. a wrong source or primitive input type refuses;
4. `parsed.source is source` and exact source application/context references are retained;
5. `parsed.measured_primitive is measured_primitive`, including when an equal-but-distinct object is supplied—the helper must preserve the supplied object, not substitute another;
6. exact bytes, tuple objects, digest strings, and `CodeDirectoryIdentity` object/values required by Task 5 are carried without rereading, reparsing, copying, or recomputation;
7. a directly constructed exact-type source with malformed retained field types, tuple shape/order (including special-slot digest labels not exactly −1…−7 in order), digest format, code-slot count, code-limit/member-length relation, special-slot state, or Requirements digest relationship refuses;
8. any filesystem access during helper execution fails the test;
9. Mach-O, superblob, or CodeDirectory parser entry points are not called again;
10. Requirements/CMS preimages remain unavailable;
11. Task-3 structural facts, including the §8 neighboring-offset bound, are consumed as accepted capture preconditions and are not independently reparsed; and
12. Task 5 receives the exact amended private input shape without public projection or canonical serialization being constructed early.

Historical malformed raw-source tests already enforced by Task 3—including duplicate/malformed `LC_CODE_SIGNATURE`, signature bounds, superblob alias/overlap/out-of-range cases, unsupported CodeDirectory layouts/hash extents, and special-slot relationships—are `REGRESSION / PRECONDITION COVERAGE`, not Task-4 behavioral RED. Missing imports, collection errors, unavailable dependencies, or deliberate weakening of Task 3 are not behavioral RED.

Cross-invocation or mismatched source/primitive challenges remain end-to-end falsifiers at the Task-6/Task-9 acceptance surface, where the full N4A boundary/handoff context exists. They are not isolated Task-4 acceptance requirements. Task 6 must preserve and establish the same-flow association; Task 4 preserves the exact primitive object it receives.

## 8. Neighboring-offset and closed-coverage rule — CLOSED_WITHOUT_AUTHORITY_CHANGE

Owner ruling `CLOSED_COVERAGE_DECISION=PAIRWISE_NONOVERLAP_WITH_DECLARED_BOUNDS_NOT_GAP_FREE_TILING` interprets the predecessor sentence “Blob length is validated using each blob’s own header and neighboring offsets / declared superblob length” as a bounding rule. It does not narrow an explicit gap-free invariant; the predecessor contains no gap-free or tiling equality requirement.

For the frozen five-entry superblob:

1. Each blob has its own declared blob length.
2. Every indexed offset is valid and unique under the accepted exact inventory.
3. Sort the indexed blob ranges by offset. For each range except the last, `blob_offset + blob_length <= next_higher_blob_offset`.
4. For the last range, `blob_offset + blob_length <= declared_superblob_length`.
5. Every blob lies wholly inside the declared superblob extent.
6. Blob ranges do not overlap or alias.
7. Gaps and trailing unused bytes inside the declared total are permitted; the last blob need not end at `total_length`.

Accepted Task 3 establishes these predicates during its raw capture parse: exact inventory and unique offsets, declared total-length agreement, each blob header extent within the total, and pairwise nonoverlap. For non-empty ranges sorted by start, pairwise nonoverlap mechanically implies each current end is at or before the next start. The final-range bound follows from its per-blob end being within total length. Therefore this complete historical neighboring-offset guarantee is a `TASK3_ACCEPTED_GUARANTEE` consumed as a bound prerequisite by Task 4. Task 4 MUST NOT independently reproduce the raw observation, demand gap-free coverage, require `final_blob_end == total_length`, reopen the executable, or request discarded preimages.

## 9. Downstream effects and frozen ownership

- **Task 5 remains unchanged:** it consumes `_ParsedSignedImageProjection` and the exact primitive, owns `project_signed_image`, the complete public `SignedImageProjection`, all seven byte-exact projected members, canonical `identity.json`, and exact serialization.
- **Task 6 remains unchanged in behavior:** this amendment clarifies its existing same-flow ownership. Its verifier-owned N4A boundary obtains one measured primitive, uses the exact transient application, captures Task-3 source from that application, passes that source and primitive through Tasks 4–5, constructs the complete handoff, and binds it to the exact capability/lifecycle. End-to-end cross-invocation falsifiers remain in the later Task-6/Task-9 acceptance surface as appropriate. No registry side map or new Task-3 public field/token is authorized.
- **Task 7 remains unchanged:** explicit-handoff-only N4B sealing.
- **Task 8 remains unchanged:** exact additive B-tree production.

The only downstream wording effect is this explicit statement of the already-owned Task-6 same-flow association. No downstream implementation scope is widened.

## 10. Rejected alternatives and reconsideration triggers

This amendment rejects:

1. executing historical Task 4 unchanged with a second parser;
2. inventing gap-free superblob tiling from “neighboring offsets”;
3. reopening accepted Task 3 to retain raw Requirements/CMS preimages;
4. adding a Task-4 registry side map solely to authenticate source/primitive same-flow association;
5. adding primitive identity to the Task-3 public source solely for Task 4;
6. skipping Task 4 and silently changing Task 5’s input; and
7. moving Task-5 projection or serialization into Task 4.

Reconsideration triggers are limited to future evidence that the predecessor explicitly required gap-free tiling; a genuine downstream need for discarded raw structural bytes; Task 6 being unable to establish same-flow association using its authorized orchestration; Task 5 being unable to operate on the minimum parsed retained-value representation; or a frozen downstream interface mechanically conflicting with this boundary. A trigger requires new owner review and grants no automatic authority.

## 11. Review and approval gate

This corrected amendment requires fresh independent read-only written-spec review against the owner rulings. Record findings and dispositions in the accompanying `docs/agent-runs/run-20261002-g0-task4-successor-spec/` evidence directory without rewriting earlier lane evidence. After review, the owner must approve the exact final spec before the separate writing-plans stage may begin. This document does not authorize an implementation plan, product/test edits, Task-4 execution, Tasks 4–12 resumption, canonical-main integration, or Gate promotion.
