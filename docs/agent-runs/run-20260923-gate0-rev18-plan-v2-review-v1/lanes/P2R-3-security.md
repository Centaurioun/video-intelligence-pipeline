# P2R-3 Independent Security Review — Gate-0 Revision-18 Implementation Plan v2

Date: 2026-09-23

## Role and frozen subject

- Lane: `P2R-3`
- Role: `PLAN_V2_SECURITY_M1R_N4A_ADVERSARIAL`
- Review subject: `9062eb3309fd6286088731aa91dbf2fe05f639b8`
- Plan: `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v2.md`
- Plan blob: `e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2`
- Approved Revision-18 subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- Approved spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- Binding v1 convergence: `6628877f406dce17faf6c55bdf9069822b8a148e`
- Binding v1 convergence blob: `aa1c5c52086a1841dbbca49e5a4da36990091365`
- Moderator intake: `fbf094a990a3a32657805403dfcc28f8a981a05e`
- Moderator intake blob: `f2807d309ffb3b88ccba21fba362940e630da06f`

Review mode was strictly read-only except for this lane memo. No implementation, remediation, profile-freeze measurement, host scan, `otool`, `file`, Homebrew/pip activity, build/sign, Generation B, live Stage B, provider/model activity, dependency download, or protected-media operation was performed.

## Base verification

Independent repository reads resolved the exact v2 plan/spec/convergence/intake blobs above. The review branch was created from the exact frozen subject. The approved ruling blob resolves to `97c8c7e0ebddad715bf1002a44d71720965735d9`, with decision record id `GATE0-RR17-FINAL-SPECIFICATION-CLOSURE-DESIGN-RULING-2026-09-23`.

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED` and `GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE` remain the governing evidence state. No review observation upgrades either state.

## Verdict

`LANE_VERDICT = BLOCKED`

The v2 plan closes the direct M12 parser-selector defect, M13 exact serialization defect, N02 five-field primitive ambiguity, and the direct 8/54/43 Mach-O plan surface. It does **not** mechanically close all security obligations required by the approved Revision-18 design and this review contract.

Material findings: `P2R3-F01` through `P2R3-F06`.

No new owner architecture decision is required by these findings. Their repair authority is `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`; this memo does not prescribe or perform remediation.

## Target disposition

| Target | Disposition | Basis |
|---|---|---|
| M1R parser nonselectability | CLOSED | Production signature is bytes-only; fixed project parser call; RR18-2-N01 0/1/2/3 parser-call count is explicit. |
| Exact native serialization | CLOSED | Exact format-token/NUL/u64/u16/u32/raw-digest grammar; no newline/separator/normalization/host path; overflow/duplicate/order tests required. |
| Exact 32-hop law | **OPEN — F01** | Prose is exact, but executable assertions do not distinguish the load-bearing hop-limit-vs-cycle precedence at the ceiling. |
| Stable Census A/B | **OPEN — F02** | Task-3 test contract does not mechanically cover the complete preserved Rev18 stable-census law. |
| Mach-O 8/54/43 closed policy | CLOSED on direct Task-1/2 surface | Eight Header64 fields, 54 numeric rows, 43 accepted structural rows, FAT boundaries, exact arm64 subtype closure and malformed accepted-command cases are explicitly required; `make_thin_arm64` emits a valid 32-byte little-endian arm64 Header64 for its default fixture. The independent 316-row projection remains open under F06. |
| N4a oracle A/B/C isolation | **OPEN — F03** | Domains are copied into prose, but the tests are not specified concretely enough to mechanically inspect every domain. |
| Exact N4a five-field primitive | CLOSED | Exactly five retained dataclass fields; continuity state is transient/private. |
| Build adapter security | **OPEN — F04** | Verifier ownership is not established against forged exact-type objects, inherited shell environment, or pathname/symlink substitution. |
| Positive P6/N5 subject binding | **OPEN — F04** | Exact signature/path prohibition exists, but an exact-type forged `N4ATransientApplication` is not mechanically excluded by the specified tests/contracts. |
| P19/P20 | **OPEN — F05** | Four P19 classes and two P20 modes are retained, but the supposedly closed Mode-B digest set is exposed as a production context field. |
| 316-row executable mapping | **OPEN — F06** | Count/id mapping can pass without proving row-specific required behavior. |
| Capability/event honesty | CLOSED | Pre-entry capability separation, retained-event requirements, repository-only row 21, and NOT_OBSERVED/no-Generation-B claims remain explicit. |

## Material findings

### P2R3-F01 — exact 32-hop precedence is not mechanically distinguished

- **Class:** SECURITY / DETERMINISTIC-PRECEDENCE / M14-REOPENED
- **Exact v2 location:** §7.3; Task 3 `test_project_symlink_hop_boundary`, `test_repeated_pathname_before_ceiling_is_cycle`; §5.9 `chain_fs(hops, host_limit=None)`.
- **Governing Rev18 rule:** immediately before a symlink expansion, test `hops == 32`; if true return exact `CANONICALIZATION_FAILURE_HOP_LIMIT` without expansion; otherwise increment; only then apply the repeated-pathname rule. Attempted expansion 33 therefore returns HOP_LIMIT even if that pathname would also be a repetition.
- **Adversarial construction:** implement the repeated-pathname check before the increment/ceiling-sensitive ordering while retaining the same 31/32/33 expansion counts. The listed acyclic chain cases still pass, and a repetition well before the ceiling still returns `SYMLINK_CYCLE`. No specified assertion creates the competing condition “hops already 32 and current pathname is repeated” and proves HOP_LIMIT wins. Separately, `chain_fs(32)` is only a callable shape; its semantic construction is not pinned.
- **Consequence:** a fresh implementation can violate the exact Revision-18 operation order while satisfying the concrete RED assertions and GREEN command.
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

### P2R3-F02 — stable Census A/B is preserved narratively but underbound executably

- **Class:** SECURITY / M1R-STABLE-CENSUS / PRESERVED-SURFACE-REGRESSION
- **Exact v2 location:** §5.8 runtime signatures; Task 3 “Additional exact RED contracts” and “Minimal implementation”; §15 preserved closed surfaces.
- **Governing Rev18 rule:** exhaustive traversal of exactly both roots; lstat-equivalent classification before following links; recurse only into real directories; directory symlinks fail and are never traversed; file symlinks use target-owning scope; complete namespace rows include exact raw link-target bytes/resolver result/canonical target; Census B independently repeats the same laws and same classifier; Census A/B namespace sets must be exactly equal; Census-A first native bytes govern digest stability; ordinary NON_NATIVE content may mutate without a class transition; native/non-native transitions fail; raw census/traversal/path state is transient only; successful capture is explicitly not an atomic filesystem snapshot.
- **Adversarial construction:** use a follow-first traversal or traverse an in-root directory symlink; omit raw symlink-target bytes from namespace identity; compare only selected mutations instead of exact namespace-set equality; or retain namespace rows internally as an artifact. The Task-3 listed insertion/removal/rename/kind/retarget/native-digest cases do not mechanically assert all of these independent laws.
- **Consequence:** the implementation can pass the specified Task-3 test surface while weakening the stable-census security model or its privacy/evidence boundary.
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

### P2R3-F03 — complete N4a oracle A/B/C inspection is not made mechanical

- **Class:** SECURITY / ORACLE-ISOLATION / M15-REOPENED
- **Exact v2 location:** §8; Task 8; Task 16 FV8.
- **Governing Rev18 rule:** Tier-1 must mechanically inspect all three complete domains: A configuration/data; B programmatic production interfaces; C production package/import closure, including every named sub-surface and the explicit `measurer=`, setter and registry falsifiers.
- **Adversarial construction:** satisfy Task 8 with a hand-maintained test asserting a few function signatures plus the three named selector examples, while leaving an oracle reachable through a constructor/factory, plugin map, import hook, callable-bearing config, package manifest, ordinary module search, or re-export. Task 8 says “add exact negative-domain tests” but does not define the inspection inputs/algorithm/assertions for each sub-domain. FV8 only checks a short exact-signature map and placeholder markers; it does not mechanically enumerate A/B/C.
- **Consequence:** M15 can appear GREEN without proving ordinary-production oracle unreachability over all Rev18 domains.
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

### P2R3-F04 — verifier-owned build/N5 subjects are forgeable or retargetable under the plan contract

- **Class:** SECURITY / ORIGIN-BINDING / BUILD-ADAPTER / P6-N5
- **Exact v2 location:** §§5.6–5.7; Task 8; Task 10; Task 15.
- **Governing Rev18 rule:** N4a/N5 inputs are verifier-owned, generation-bound, same-invocation subjects; callers/producers cannot select or substitute the application, signer input, destination, measurement primitive, or N5 subject. Commit B is never the N5 codesign subject.
- **Adversarial construction:**
  1. Directly construct the public frozen dataclasses `VerifierOwnedSealedDestination(Path(...), Path(...), generation)` and `VerifierOwnedSigningIdentity(value)` with caller-chosen paths/identity. A frozen dataclass prevents mutation, not construction.
  2. Construct or clone an exact-type `N4ATransientApplication` with an attacker-selected `_subject_path`; the test helper contract only says `forged_application() -> object`, so rejection of a wrong type does not prove rejection of a forged exact type.
  3. Supply inherited `BASH_ENV` (or another ungoverned build-affecting inherited variable). The adapter begins from `dict(os.environ)` and removes only names beginning `GATE0_STAGE_B_` or `STAGE_B_`; then it invokes `/bin/bash script`. Non-interactive Bash can source `BASH_ENV` before the script body, creating a pre-script retargeting channel that satisfies the stated prefix scrub.
  4. Use symlink/path substitution at `scratch_root`, the private S2 path after re-read, or `application_path`. The plan requires exact paths/bytes but specifies no canonical/no-follow/ownership invariant or race-resistant binding for those path objects. Task 15 is a textual shell test and does not close substitution.
  5. Represent commit B or another path through a forged exact-type transient application rather than through the deliberately wrong-type `commit_b_reference` fixture.
- **Consequence:** verifier ownership rests materially on dataclass annotations/naming and incomplete environment/path assumptions. A fresh implementation can remain plan-conforming yet allow signer/destination/N5 subject retargeting.
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

### P2R3-F05 — P20’s closed Mode-B key set is exposed as a production selector

- **Class:** SECURITY / RETENTION / P20
- **Exact v2 location:** §5.4 `RetentionContext`, `assign_p20_retention`; Task 11.
- **Governing Rev18 rule:** P20 has exactly two modes; mode assignment is verifier-derived; `MEASUREMENT_ONLY_DIGEST_KEYS` is the sole authority for its exhaustive membership and has exactly `requirements_blob_sha256` and `cms_signature_blob_sha256`; no artifact field, caller argument, config, flag, label or narrative selects/proposes/exempts a mode. Slots -4/-6 are outside the evidence-value domain.
- **Adversarial construction:** construct `RetentionContext(..., measurement_only_digest_keys=frozenset({"attacker_digest"}))` and let `assign_p20_retention(value, context)` consult that field. The plan simultaneously says no caller argument selects the mode, but its exact production context interface carries the selector candidate. Task 11’s concrete selector test targets a fake `retention_mode` field on the value, not mutation of `context.measurement_only_digest_keys`.
- **Consequence:** a plan-conforming implementation may widen the closed Mode-B exception through caller-provided context while still exposing only the two enum modes.
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

### P2R3-F06 — 316-row equality does not prove row-specific behavioral execution

- **Class:** SECURITY / ADVERSARIAL-PROJECTION / M16-REOPENED
- **Exact v2 location:** §9; Task 13 `test_adversarial_projection_is_exactly_row_preserving`.
- **Governing Rev18 rule:** all 316 normative rows in `TABLE-TIER1-ADVERSARIAL-MATRIX` are Tier-1 falsifiers; the implementation-plan convergence requires a true `normative row -> unique executable pytest case/executor` mapping with concrete row-specific behavior, including every accepted Mach-O valid/malformed structural variant.
- **Adversarial construction:** create a dictionary containing all 316 exact row IDs/texts, but map every entry to one generic executor such as `generic(row)` that only checks that the parsed `required_outcome` string is non-empty or another invariant independent of the governed behavior. There is no catch-all and unknown text can fail lookup; all count/id/no-extra assertions pass; pytest still reports 316 parameter identities. The concrete Task-13 mapping test checks only lengths and ID sets. The prose says rows may not collapse, but no required mechanical assertion binds each parsed “Deterministic case / Required outcome” to a behavior-specific executor or proves distinct semantic execution.
- **Consequence:** `mapped_count == 316` and 316 pytest IDs can be achieved without executing the 316 normative falsifiers. This also prevents the matrix from serving as the final mechanical backstop for command-specific Mach-O adversarial variants.
- **Repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

## Closed security surfaces observed

### M1R classifier and RR18-2-N01

The exact production API is one `data: bytes` parameter; no parser/config/callback/registry/runtime override is authorized. Supported magic invokes the fixed project-owned parser. The four short-length cases explicitly assert `NON_NATIVE` and parser call count zero under fixed-call-site monkeypatch instrumentation.

### Exact native serialization

The v2 plan copies the Rev18 serialization exactly and requires member/scope/path overflow, duplicate-row and traversal-order invariance tests. No terminal newline, separator, normalization, host path or unspecified metadata is allowed.

### Direct Mach-O 8/54/43 surface

Task 1 requires literal eight Header64 fields, all 54 numeric-policy rows, exactly 43 accepted numeric values and exactly 43 structure rows. Task 2 requires FAT32/FAT64 boundary cases, all eight Header64 rows, all 54 numeric rows, every accepted structural row and every required malformed accepted-command variant, with exact ncmds/sizeofcmds consumption and closed arm64 subtype handling. The test-only `make_thin_arm64` packs `<IiiIIIII`, magic `0xFEEDFACF`, cputype `0x0100000C`, default cpusubtype 0, and `sizeofcmds=len(commands)`, producing the required 32-byte little-endian header.

### Exact five-field primitive

`N4ABoundaryPrimitive` has exactly `format`, renderer SHA/octet count and signer-entitlement SHA/octet count. Continuity/capability state is declared transient/private and not retained.

### Capability/event honesty

The plan preserves `NOT_OBSERVED`, prohibits synthetic fixtures from creating runtime authority, makes rows 2/4 capability-only pre-entry and requires retained S9 + parent S7 evidence for generation/later phases. Row 21 is repository-retained re-verification only and expressly forbids historical N5 re-observation, codesign re-execution against B and historical B1 as a current gate. No plan test claims Generation B occurred.

## Strict handoff state

```text
LANE=P2R-3
ROLE=PLAN_V2_SECURITY_M1R_N4A_ADVERSARIAL
PLAN_REVIEW_SUBJECT_SHA=9062eb3309fd6286088731aa91dbf2fe05f639b8
PLAN_BLOB=e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2
BRANCH=review/gate0-rev18-plan-v2-r3-security-v1
BASE_VERIFIED=YES
LANE_VERDICT=BLOCKED
MATERIAL_FINDINGS=P2R3-F01,P2R3-F02,P2R3-F03,P2R3-F04,P2R3-F05,P2R3-F06
NONBLOCKING_FINDINGS=NONE
ARCHITECTURE_DECISION_FINDINGS=NONE
M1R_CLASSIFIER_NONSELECTION_CLOSED=YES
RR18_2_N01_TEST_CLOSED=YES
NATIVE_SERIALIZATION_CLOSED=YES
PATH_32_HOP_CLOSED=NO
STABLE_CENSUS_CLOSED=NO
MACHO_8_54_43_CLOSED=YES
N4A_ORACLE_ABC_CLOSED=NO
N4A_FIVE_FIELD_PRIMITIVE_CLOSED=YES
BUILD_ADAPTER_SECURITY_CLOSED=NO
P6_N5_SUBJECT_BINDING_CLOSED=NO
P19_P20_CLOSED=NO
ADVERSARIAL_316_MAPPING_CLOSED=NO
CAPABILITY_EVENT_HONESTY_CLOSED=YES
MEMO_PATH=docs/agent-runs/run-20260923-gate0-rev18-plan-v2-review-v1/lanes/P2R-3-security.md
PLAN_MUTATED=NO
IMPLEMENTATION_CODE_MUTATED=NO
RUNTIME_ACTIVITY_EXECUTED=NO
```
