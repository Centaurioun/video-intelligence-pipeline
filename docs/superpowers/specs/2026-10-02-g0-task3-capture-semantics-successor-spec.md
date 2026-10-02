# Gate-0 Task-3 capture-semantics successor-spec amendment

**Date:** 2026-10-02

**Status:** WRITTEN_SPEC_REVIEW_PENDING — owner-approved architecture direction; this written amendment is not yet approved

**Approved direction:** `DESCRIPTOR_ANCHORED_CAPTURE + VERIFIER_OWNED_WRITE_FREE_LIFECYCLE`

**Implementation authority:** `IMPLEMENTATION_AUTHORIZED=NO`

**Problem:** `P-G0R-T9-PROJECTION-DATAFLOW` remains `OPEN` / load-bearing

**Downstream:** `TASK4_12_STATUS=PARKED`

## 1. Purpose, authority, and predecessor preservation

The owner decision supplied on 2026-10-02 authorizes preparation of this narrow Task-3 amendment. It resolves source-capture semantics following the owner-reported six-cycle feasibility spike. It does not authorize a fourth implementation candidate, product/test changes, dependent task execution, live Stage-B, build/sign execution, provider/model/cloud activity, protected/archive media, Gate promotion, or canonical-main integration.

The earlier projection/dataflow successor specification and implementation plan remain unchanged at planning head `1714f5830c64bc3ffbd5cf3b16f4fc4b3be47e2d`:

- `docs/superpowers/specs/2026-09-27-g0-v7-task9-projection-dataflow-successor-spec.md`, Git blob `d3d7a4611e375317e651049bceb345fe0d879744`;
- `docs/superpowers/plans/2026-09-27-g0-v7-task9-projection-dataflow-successor-implementation-plan.md`, Git blob `5770a349b2b052e201d9c49b78092cb41bb38d39`.

Their frozen predecessor spec/plan blobs remain `21e651503bff6dc2b369ad45923d16a3af8adf1c` / `aad90adfedd616eee25b8302ce4f937130462bd6`. This document adds a successor layer; it does not rewrite any predecessor, approval record, acceptance matrix, fixture vector, or historical result.

Accepted implementation Tasks 1 and 2 remain frozen at commits `0b6440ac02383f45cc437783e88576f559d8dfe9` and `0fcf55ce31a7e32f3d8b20cfd3db0b4114e2ac3e`. The latter is the observed accepted implementation head, not new execution authorization. The rejected Task-3 lane head `f020f9dae443ae62566cbec844de0d89b4ea9ee6` is failure evidence, not an accepted base or template. The untracked implementation ledger was read for historical context and was not adopted or edited by this stage.

The owner-reported six-cycle spike's independent report/path and runtime evidence were not located in the inspected task artifacts: `NOT_OBSERVED`. This amendment relies on the explicit owner ruling for its approved semantics and does not claim to have repeated or verified that spike.

On written-spec approval, only the earlier successor specification's source acquisition/provenance wording in §§2–5 and directly dependent §13 acceptance requirements are amended as mapped in §11 below. All unrelated clauses remain in force. Any conflict in these narrow capture clauses is resolved by this successor amendment after approval. Until then it remains a proposal for review.

## 2. Required guarantee and precise terminology

Task 3 MUST establish that accepted retained source bytes originate from the exact verifier-registered transient application of the same invocation, repository context, and generation, and constitute one justified coherent capture under the approved project lifecycle.

This guarantee combines verifier-anchored original-object provenance, a descriptor-anchored fixed acquisition graph, the participating pipeline's write-free lifecycle, and required acceptance validation. None of these components is interchangeable with another:

| Concept | Required meaning | What it does not establish alone |
|---|---|---|
| Exact application/invocation binding | Exact registered application instance, context instance, generation value, and private verifier registration/lifecycle identity | Filesystem-object origin or stable contents |
| Object identity | Required object anchored by trusted traversal, registration provenance, and retained descriptors | Byte equality or universal mutation history |
| Byte equality | Equality of explicitly compared byte sequences | Original-object provenance |
| Path identity | Required fixed namespace binding to a required object | Stable contents or common observation |
| Observation coherence | One fixed graph and immutable byte captures under the approved write-free acquisition lifecycle | Atomic filesystem snapshot or hostile-writer exclusion |

`MUST`, `MUST NOT`, and `SHALL` are normative. A coherent capture here is justified by that combined contract; sequential reads are not asserted to occur simultaneously. Descriptor retention provides redirect resistance and object anchoring. It MUST NOT be described as filesystem immutability, universal mutation-history proof, or an atomic snapshot.

## 3. Threat model and failure boundary

The guarantee covers the verifier/capture implementation, cooperating Video Intelligence Pipeline processes, and accidental mutation by participating processes insofar as the approved lifecycle prevents it or required validation detects it.

The guarantee is not a security boundary against intentionally uncooperative same-user local processes or privileged/root adversaries. It does not claim universal detection of transient ABA replacement, same-content replacement restored before observation, in-place hostile mutation, events outside an approved observation mechanism, or undetectable kernel/filesystem/hardware corruption.

Observable I/O, availability, identity, lifecycle, and validation failures MUST nevertheless fail closed. A detected violation is not excused merely because the adversary is outside the guaranteed threat model. Required unavailable observations use `NOT_OBSERVED` and refuse; no empty/zero fallback or byte-equality substitution is permitted.

Vnode/kqueue observations, endpoint metadata, device/inode values, digests, or descriptors MUST NOT individually be called proof that no transient mutation occurred. No surveillance mechanism is required by this amendment. Any future notification mechanism is supplementary bounded evidence unless separately demonstrated and approved as load-bearing.

## 4. Verifier-owned lifecycle and two intervals

### 4.1 Entry into the registered state

The verifier is the sole owner of the transition from completed signed transient application to capture-eligible registered source. Before publishing eligibility, all participating build/sign/mutation work on required source objects MUST have completed; participating writers MUST relinquish writable mutation access. A registration record with a Python handle/path alone is insufficient filesystem provenance.

At this transition the verifier MUST establish trusted filesystem-object origin for the fixed required graph, bound to the exact application, invocation, context, generation, and verifier-private registration. Registration object observations and descriptor-session establishment MUST belong to this controlled write-free lifecycle. Capture MUST NOT retroactively treat the first objects found at capture time as registration-origin objects without a verifier anchor to the registered source.

The filesystem objects used to establish registration-origin provenance for the required application/source graph MUST retain continuous exact-object lifetime from the trusted registration binding point through Task-3 capture acceptance or refusal. The normative/default mechanism is retained descriptors for the registration-origin application, the required ancestor/shared directory graph, and all three required physical source objects. These provenance descriptors MUST remain retained throughout that interval; closing them and later reopening the source by pathname is not equivalent provenance.

After the original provenance object lifetime has been lost, `st_dev`, `st_ino`, byte equality, path equality, digest equality, or other numeric/content metadata MUST NOT alone reconstruct registration-origin exact-object identity. A later pathname open with matching metadata/content MUST NOT be treated as continuation of the original binding; capture MUST REFUSE on loss of required origin lifetime.

A later alternative mechanism MAY replace continuous descriptor lifetime only if it mechanically establishes an equivalent exact-object-origin guarantee and is separately owner-approved before implementation. No such alternative is authorized by this amendment. This clarification preserves §§5–7, the public interfaces, the write-free capture-consistency interval, and the continuing N5 lifecycle.

### 4.2 Capture-consistency interval

The acquisition interval begins when the completed signed transient application becomes the exact verifier-registered source eligible for capture. It ends only after `VerifiedSignedImageProjectionSource` is completely and successfully constructed, or capture has refused.

Throughout that interval participating components MUST NOT intentionally modify or replace required source files, rename required hierarchy members, replace required ancestor/descendant directories, retain or use writable access to mutate the application, or create a second project-authorized mutable source of truth for this capture.

Private verifier lifecycle coordination MUST prevent participating cleanup, retargeting, or registration invalidation from racing the active capture session. If source eligibility or lifecycle validity is lost before acceptance, capture refuses. The lifecycle contract MUST have explicit entry, acquisition, acceptance/refusal, and resource-release boundaries in a later approved implementation plan; it MUST NOT depend only on an undocumented assumption that other components probably do not write.

### 4.3 Existing verifier-control lifecycle through N5

Capture completion does not release the original application from verifier control. Its existing frozen lifecycle and subject identity remain in force through downstream N5 use. Successful capture does not grant permission to mutate, replace, rename, or retarget the N5 subject. Releasing capture-only read descriptors does not release the application lifecycle. Refusal cleanup likewise does not create mutation authority beyond the existing lifecycle.

This is a project lifecycle contract, not operating-system exclusion of arbitrary same-user writers. No advisory lock is claimed to provide such exclusion.

## 5. Fixed descriptor graph and registration anchoring

All path components and member names remain verifier constants derived from the exact registered application; no caller path, selector, member list, parser callback, provider, or strategy is introduced.

The graph is:

```text
verified repository root
  .stage-b-build
    exact registered generation
      StageBSandboxRunner.app
        Contents
          MacOS
            StageBSandboxRunner              [physical executable input]
          Info.plist                         [physical plist input]
          _CodeSignature
            CodeResources                    [physical resources input]
```

Trusted traversal MUST use no-follow directory-relative acquisition from the verified repository anchor. The root MUST be checked against the registered repository object, with every fixed descendant checked for required type and no prohibited symlink traversal. Required platform semantics must be available; absence of required no-follow/type-validation support refuses rather than silently weakening flags or falling back to pathname reads.

The verifier MUST establish and retain the provenance descriptor graph at the trusted registration binding point, anchoring the application, required ancestor/shared directory objects, and all three physical file objects. This includes the one `Contents` object shared by all three physical inputs. The graph MUST preserve continuous exact-object lifetime through capture acceptance or refusal as required by §4.1. All required directory and physical-input descriptors MUST be established and verified before consumption of retained source bytes begins. Metadata observation during graph establishment is not retained-byte consumption.

A provenance descriptor obtained at trusted registration binding MUST anchor the required registration-origin object continuously; later path re-resolution or numeric identity matching after loss of that lifetime cannot restore this provenance. The captured application and all required graph bindings MUST match the continuously retained private registration provenance. Namespace-check metadata is supplementary validation, not a source for reconstructing lost origin identity. Replacing a file or directory with a byte-identical object is not authorized by content equality. Any alternative remains subject to the separate approval requirement in §4.1.

After graph establishment, the byte-acquisition phase MUST read only the retained physical-input descriptors. It MUST NOT reopen or independently resolve `Contents` or another source path for each retained member. Required namespace validation in §7 may inspect bindings; those inspections do not provide replacement byte sources, select new objects, or rebuild the capture graph.

## 6. One executable object, one executable byte capture

There are exactly three physical inputs, not seven independent source reads:

| Physical input | Capture and derived members |
|---|---|
| `Contents/MacOS/StageBSandboxRunner` | One retained executable object; one immutable complete executable byte capture supplies code region, superblob index, CodeDirectory, Entitlements, DER-Entitlements, and the permitted Requirements/CMS digest computations |
| `Contents/Info.plist` | One retained object supplies exact immutable `info_plist_bytes` |
| `Contents/_CodeSignature/CodeResources` | One retained object supplies exact immutable `code_resources_bytes` |

The complete executable acquisition MAY use multiple descriptor reads to handle ordinary short reads; it MUST produce one immutable byte sequence, and all executable-derived retained members/digests MUST derive exclusively from that sequence. No executable reopening, per-member executable reread, pathname fallback, or second authoritative executable capture is permitted. Incomplete, empty, unreadable, malformed, or inconsistent required bytes refuse under the existing format rules.

The source's seven retained byte members remain exactly those in the earlier successor spec. `identity.json` remains generated later from the projection and exact measured primitive, not a fourth physical source input. Requirements and CMS preimage bytes are transient parser/digest input only; they MUST NOT enter the returned source, public projection, manifest, or durable S9 evidence. A complete executable buffer can contain those preimages during capture, but it MUST NOT be retained as a new public source field or durable artifact.

Before return, all source byte fields MUST be immutable Python `bytes`; nested digest/state collections retain the frozen tuple shapes. A frozen dataclass containing mutable buffers is insufficient. After successful construction, modifying a source pathname or file cannot change retained source bytes. Downstream projection/parser operations consume those bytes and MUST NOT revisit the application filesystem for missing members or recomputation.

This amendment does not move Task-4 structural projection validation into Task 3. Task 3 retains its existing parsing/extraction and source-construction validity requirements; Task 4 retains its more complete validation responsibilities. Source construction MUST nevertheless refuse required invalid data encountered during its own extraction.

## 7. Required validation and acceptance boundary

Validation is supplementary fail-closed defense, not the primary coherence mechanism.

The minimum required observations are:

1. Registration-origin anchoring, continuous provenance descriptor lifetime, and exact invocation/context/generation/application eligibility before retained-byte acquisition.
2. Descriptor/type/object checks during registration graph establishment, followed by a complete graph/namespace binding check before retained-byte reading.
3. Descriptor lifetime/object and required namespace binding validation after acquisition/extraction and immediately before successful source construction/publication, with a final exact registration/lifecycle check; loss of required registration-origin lifetime refuses and cannot be repaired by reopening matching paths or metadata.

At each complete namespace check, validate every required parent-to-child edge from the repository anchor through the three physical inputs. Check the current fixed binding without following a prohibited symlink, compare it to the corresponding anchored registration-origin/session object, and confirm required type/availability. Checks against retained directories alone are insufficient if their own upstream binding has been lost: the full required chain must still bind to the registered source. The original repository anchor must remain valid as well.

Each complete check is a bounded sequential observation, not a simultaneous namespace snapshot. The write-free lifecycle provides the interval assumption. Object identity comparisons may use required filesystem metadata together with retained descriptors and verifier provenance; device/inode equality alone is not an interval-history proof. Metadata/content consistency checks may supplement object checks but never replace them.

If a required binding is missing, unavailable, symlinked where prohibited, invalid, or identifies a different required filesystem object at a required check, capture MUST REFUSE. A mismatch observed at such a check is a refusal; no retry-until-equal loop may launder it. A persistent replacement/mismatch therefore necessarily refuses if present at the acceptance check, even when contents are byte-identical.

A readable retained descriptor whose registered binding has been lost does not authorize success. A detached original, renamed original, or original underneath a replaced ancestor MUST be refused when its required binding is absent or mismatched at acceptance. Ordinary operating-system readability of an already-open object does not alter this acceptance rule.

If capture itself observes mutation, inconsistent metadata/bytes, changed eligibility, unavailable validation, or another required failure, it refuses. The specification does not promise detection of every transient event that begins and ends between observations. No endpoint stat/digest agreement may be presented as proof of common physical observation or mutation-free history.

## 8. Ownership, API compatibility, lock scope, and cleanup

The accepted Task-1 public dataclasses, field names/order/types, source API, generation/context types, and Task-2 capability claims remain unchanged:

```python
capture_signed_image_projection_source(
    application: N4ATransientApplication,
) -> VerifiedSignedImageProjectionSource
```

`source_application` is the exact registered instance; `repository_context` is the exact registered context instance; `generation_identity` has its frozen string meaning; `_capture_registration` remains private exact-instance provenance control, never scientific evidence. A copied or value-equal source/application cannot substitute for the registered one.

`macos_stage_b_evidence_boundary.py` remains the owner of application eligibility, private registration provenance, invocation/context/generation binding, and lifecycle entry/exit coordination. `macos_stage_b_evidence_projection.py` owns the private capture session, fixed graph acquisition/read/validation, byte extraction, and successful immutable source assembly. Their private seam passes verifier-controlled binding/session information only; it MUST NOT expose selectable sources or introduce a new public authority channel.

Private filesystem-origin/lifetime metadata MAY be added within that Task-3 seam without changing accepted public Task-1 structures or Task-2 capability tuple/claim semantics. It MUST NOT store projection bytes or another primitive in the capability registry. A concrete incompatibility with accepted contracts requires a separately documented owner decision before redesign.

The existing non-reentrant `_REGISTRY_LOCK` remains a short in-memory registry lock. No filesystem traversal, open/read/stat/close, parser work, wait, external call, or long-lived capture occurs under it. Registration/lifecycle metadata is validated/published using short sections; filesystem work occurs outside. Publication rechecks exact live eligibility; a changed/ineligible record refuses. Any private lifecycle coordination is separate from capability claims and MUST NOT convert the registry lock into a capture or filesystem lock.

Each session owns and closes its descriptors exactly once on success or refusal, including partial graph establishment and exceptions. Required registration-origin provenance descriptors MUST NOT be released before successful source construction/acceptance or terminal refusal; resource cleanup MUST preserve the continuous lifetime required by §4.1. Session-only full-input buffers, descriptors, and private control state do not escape as new durable output. No successful source is published before all required checks; no partial source, B tree/commit, or synthetic fallback is created on capture refusal. Cleanup preserves original source objects and the continuing N5 lifecycle. Observable cleanup failure is recorded/refused rather than silently treated as successful capture.

## 9. Scientific evidence and unchanged durable schema

Runtime descriptors, device/inode metadata, session tokens, namespace observations, and any future vnode observations remain transient capture-control information. They MUST NOT be serialized into `identity.json` or added to its closed schema merely because they participate in safety.

The eight-member projection/S9 inventory, exact source mappings, special-slot rules, privacy elision, canonical JSON serialization, literal 2,110-byte fixture and SHA-256, measured primitive leaf, forward-only S10 identity, and original N5 subject rules remain unchanged. The existing evidence classes remain `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`. `NOT_OBSERVED` remains status. Filesystem safety observations are not upgraded to `MEASURED` scientific evidence.

## 10. Proposed acceptance requirements for later authorized work

These requirements guide the dependent plan revision after written-spec approval. They are not tests created/run now and do not authorize implementation.

| ID | Required deterministic proof or bounded falsifier |
|---|---|
| C01 | Exact registered application/invocation/context/generation with continuous registration-origin object lifetime accepted; copied, reconstructed, forged, stale, mismatched, ineligible, or lost-origin-lifetime inputs refuse |
| C02 | Required no-follow semantics cover root/fixed ancestry/shared directories/physical leaves; unsupported semantics and prohibited symlinks refuse |
| C03 | All required application/directory/physical-input provenance descriptors are established at trusted registration binding, verified before retained-byte reads, and continuously retained through acceptance/refusal; one shared `Contents` and one executable object are used |
| C04 | Registration-origin objects retain continuous descriptor-held lifetime through acceptance/refusal. Closing provenance descriptors and reopening by pathname with equal numeric/path/content metadata refuses as lost-origin provenance. Byte-identical app, ancestor, directory, or physical-file replacement before/during required source binding cannot substitute for original objects; observed binding loss/replacement refuses even if later metadata/content appears equal, without claiming universal transient-mutation detection |
| C05 | Deterministic replacement of `Contents` between member reads cannot produce an accepted mixed-tree source; anchored objects supply bytes and failed final namespace checks refuse |
| C06 | One immutable executable byte capture supplies every executable-derived retained member/digest; instrumentation rejects reopening/per-member rereads and downstream source-path fallback |
| C07 | Missing/unavailable/invalid/symlinked/replaced bindings at each required boundary refuse; readable detached originals, renamed originals, and originals under replaced ancestors refuse at acceptance |
| C08 | Every participating writer/cleanup route obeys write-free eligibility and capture lifetime; observed lifecycle loss or write attempt refuses/prevents acceptance; capture completion preserves N5 control |
| C09 | Ordinary short reads can complete one capture; failed/truncated/empty reads, extraction errors, and observed inconsistency refuse without successful source/partial durable output |
| C10 | Source bytes/tuples remain immutable after success; later filesystem edits do not alter retained values; no Requirements/CMS preimages or control metadata enter durable output |
| C11 | Registry lock instrumentation proves no filesystem I/O or long-lived capture under `_REGISTRY_LOCK`; accepted Task-1/2 types and capability claims retain their behavior |
| C12 | Partial acquisition, refusal, extraction/validation error, success, and cleanup failure exercise descriptor ownership/resource release; required origin lifetime remains continuous until acceptance or terminal refusal, without deleting or mutating source objects |
| C13 | Documentation and assertions distinguish endpoint detection from universal history; undetected ABA/hostile mutation is not fabricated as guaranteed detection |
| C14 | Unchanged manifest/canonical byte vector/evidence inventory/privacy/N5 contracts remain compatible; broad local/synthetic regression belongs to later authorized execution |

The later plan MUST distinguish the three physical inputs from the seven retained source members; specify registration/graph/read/acceptance/lifetime ordering and exclusive file ownership; name meaningful RED/GREEN behavior checks with imports/collection already working; preserve no-install/no-download and local/synthetic restrictions; and record historical chronological RED as `NOT_OBSERVED` where absent. No hostile-writer stress harness, privileged snapshot experiment, notification surveillance, or fourth candidate is authorized by this document.

## 11. Narrow supersession and dependency map

| Existing artifact/clause | Proposed effect on written approval | Preserved contract |
|---|---|---|
| Successor spec §2 source origin/coherence | Add §§2–4 of this amendment: scoped guarantee and write-free interval | Primitive identity/leaf and evidence classes |
| Successor spec §3 fixed source members | Clarify §§5–6: three physical inputs, one executable capture, anchored shared graph | Seven retained source members, eight S9 members, mappings and privacy |
| Successor spec §4 source provenance | Add registration-origin/session validation; immutable source construction | Public dataclasses and fields; no Task-1 redesign |
| Successor spec §5 capture API | Strengthen private acquisition/session semantics with §§5–8 | Exact public signature; no selectors |
| Successor spec §6 shared claims | No claim redesign; enforce existing short registry-lock scope | Accepted Task-2 tuple/lifecycle claim and legacy semantics |
| Successor spec §§7–9 | No independent redesign; consume the same immutable values | Seal/tree/schema/fixture/forward identity/original N5 subject |
| Successor spec §13 acceptance matrix | Add C01–C14 after approval | Existing relevant local/synthetic acceptance requirements |
| Frozen implementation plan Task 3 | Requires a separate successor-plan revision after written-spec approval | Tasks 1–2 accepted/frozen; old plan remains historical |
| Frozen implementation plan Tasks 4–12 | Remain parked; later plan may revise directly dependent source-consumption/verification wording only | No execution, independent redesign, or gate advancement |

The prior design's less precise source-read wording is historical context. It cannot override this amendment's explicit graph, origin, lifecycle, and bounded-validation semantics after approval. Application-root descriptor alone, independent member-path resolution, ordinary copy/clone as atomic snapshot, endpoint matching as common-observation proof, advisory locks as hostile-writer exclusion, and universal G6/G7 surveillance are rejected as primary provenance mechanisms. A privileged snapshot architecture is not required.

## 12. Written review gate and current disposition

The author performed a document self-review for scope, terminology, public-contract compatibility, lifecycle interval separation, physical-input/retained-member mapping, and preservation of the written-review gate. Deterministic verification results are recorded separately in the accompanying state artifact. This is specification preparation and self-review, not runtime validation, independent certification, or owner approval of the written text.

The next authorized owner-facing action is review of this actual written amendment. The repository brainstorming architectural gate states: "written-spec approval only permits invoking writing-plans." Only after that approval may the dependent successor implementation plan be written. That plan must then complete its own owner review/execution-selection gates. No previous design approval or planning document existence supplies implementation permission.

Current disposition:

```text
TASK3_STATUS=ARCHITECTURE_DIRECTION_APPROVED_WRITTEN_SPEC_REVIEW_PENDING
TASK4_12_STATUS=PARKED
IMPLEMENTATION_AUTHORIZED=NO
P-G0R-T9-PROJECTION-DATAFLOW=OPEN
```

The owner's incoming `TASK3_STATUS=ARCHITECTURE_DIRECTION_APPROVED_SPEC_AMENDMENT_PENDING` is preserved in the companion state as the input status. The status above records only that the written amendment now exists; it does not mark Task 3 implemented or the Problem resolved.
