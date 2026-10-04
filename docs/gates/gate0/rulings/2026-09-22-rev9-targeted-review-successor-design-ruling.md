# Gate-0 Revision-9 Targeted Review — Revision-10 Successor Design Ruling

**Status:** `DURABLE_SUCCESSOR_DESIGN_DECISION_RECORD` — specification/design authority only.

This record authorizes representation of the bounded successor architecture below in one Revision-10
specification candidate. It authorizes **no** implementation, implementation-plan modification or
execution, build/sign execution, Generation-B execution, live Stage-B execution, provider/model activity,
dependency/model download, protected/archive-media processing, runtime-policy decision or `ALLOW`, Gate
promotion, canonical-`main` integration, or destructive Git operation.

## 1. Decision-record identity and authority chain

| Field | Value |
|---|---|
| `decision_record_id` | `GATE0-REV9-TARGETED-REVIEW-SUCCESSOR-DESIGN-RULING-2026-09-22` |
| `record_class` | `SUCCESSOR_DESIGN_AUTHORITY_RECORD` |
| `decision_time` | `2026-09-22` |
| `governed_spec_path` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| certified semantic predecessor | Revision 7 at `9c9d1f7e63b7015cf628aadfd493210a430c02f7`, spec blob `c2011ad8874a24d8d3459e20cf6d89d53472ccc1` |
| failed Revision-8 predecessor | preserved historical review evidence; not certified and not rewritten |
| failed Revision-9 targeted-review subject | `44efd6276193590f21ad17620ed8e33111ee579a`, spec blob `b241a73a80a51ab2bc477dae0730e62beaf8c65f` |
| immediate design predecessor | `GATE0-REV8-REVIEW-CONVERGENCE-DESIGN-RULING-2026-09-22` |
| historical B+D1 predecessor | `GATE0-N4A-BOUNDARY-PRIMITIVE-DESIGN-RULING-2026-09-22` |
| root design predecessor | `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` |
| successor security token | `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1` |
| successor OD-1 reading | `OD_1_B_ONLY` |
| `cryptographic_owner_attestation_claimed` | `false` |

The 2026-09-20 root ruling remains governing except where this record explicitly supersedes it. The
2026-09-22 B+D1 ruling remains historical authority for the existing `S9` N4a primitive and the unchanged
`P3a`/`P3b`/`P4` truth conditions except where this record strengthens the mechanical continuity
proof. The Revision-8 review-convergence ruling remains governing for AD-R8-01..03 except where this record
explicitly supersedes or strengthens those points.

No predecessor record is edited or relabelled. This record deliberately contains no SHA, tree id, blob id,
or digest of itself; those identities are recorded only forward after the record exists.

## 2. Owner-delegated provenance and moderator convergence

The current convergence authority for this successor is:

- branch/head:
  `review/gate0-rev8-moderator-convergence-v1@a7df39951f8e7dbbf444962e63210f89715c19b8`;
- record:
  `docs/agent-runs/run-20260922-gate0-rev9-targeted-review-v1/moderator-adjudication-and-successor-direction.md`;
- blob:
  `ecef25c11ab0dd50fc2688626087b6588752ce9e`.

That record preserves the owner's earlier conversational delegation to the moderator to select the
necessary architecture-resolution path. The supported provenance claim is **owner-delegated architecture
resolution durably recorded in the repository plus repository-resolvable successor design authority**.
**No cryptographic owner attestation is claimed.**

The targeted-review findings are consumed as review evidence, not blindly adopted:

- RR9-1: `CLOSED_BY_REVIEW`;
- RR9-2-F01: valid `MATERIAL_BLOCKER`, requiring origin-sensitive mechanical proof;
- RR9-2-F02: nonblocking stale B1 section reference, removed by the successor baseline change;
- RR9-3-AD-01: valid architecture contradiction, resolved here by OD-1(b)-only;
- RR9-3-NB-01: nonblocking arm-(d) tuple ambiguity, clarified by this successor.

## 3. Successor decisions

### 3.1 AD-R9-01 — direct N4a measurement-result continuity

The retained primitive remains exactly the existing five-field
`N4A_BOUNDARY_PRIMITIVE_V1` object: one format discriminator plus the four measured digest/octet values.
No sixth primitive field, runtime nonce/witness, retained continuity token, or DAG node is introduced.

**Production law.** There is exactly one verifier-owned **N4a measure-and-handoff boundary**. Within one
N4a invocation it owns both governed immutable handoff objects — exact S1 for the renderer and exact S2 for
the signer. For each object the same boundary:

1. receives and holds that exact immutable handoff object;
2. invokes the production measurement operation on that exact object;
3. receives that operation's digest/octet return pair and binds that exact returned pair into the current
   invocation's private continuity state without any replaceable scalar-source helper; and
4. passes the same immutable object onward to the renderer or signer.

After both governed handoffs, that same boundary constructs the one opaque, verifier-private, single-use
`N4A_TO_N4B_SAME_INVOCATION_CONTINUITY` capability **solely from the two measurement-operation return
pairs already bound in that invocation**. No recomputation or alternate scalar channel may participate in
capability construction.

Production N4b accepts only that opaque capability, consumes it exactly once, and serializes the values it
contains. Production N4b has no public or production scalar-input API, no S7 recomputation path, and no
producer/build/runtime-adapter value source.

**Tier-1 origin-sensitivity law.** A test-only measurement-oracle seam is required. In Tier-1 tests only,
the internal measurement operation returns per-invocation-unique, deliberately non-content-derived
sentinel digest/octet values while the same immutable handoff-object path is preserved. The test must show
that those exact sentinel values reach N4b serialization; recomputation from actual S1/S2 bytes therefore
produces different values and fails. Separate tests reject prior-invocation sentinel replay, forged
capabilities, alternate scalar APIs, and producer/build/runtime-adapter sourcing.

The oracle is **TEST-ONLY CAPABILITY EVIDENCE**. It is not selectable through Generation-B configuration,
is not a runtime policy, is never retained as generation evidence, adds no primitive field or node, and
does not alter P3a/P3b/P4 truth conditions.

### 3.2 AD-R9-02 — OD-1(b)-only; historical B1 superseded as a future pass condition

The historical reconsideration trigger
`FUTURE_OD1_B_REQUIRES_NEW_OWNER_RULING_AND_SPEC_REVISION` is exercised by this durable successor
ruling and the governed Revision-10 specification.

The successor supports **`OD_1_B_ONLY`**. This is fixed at design/specification authority. There is:

- no runtime `(a)/(b)` branch;
- no producer baseline selector;
- no policy field selecting historical B1 versus a replacement;
- no generation-specific authority choice;
- no fallback to OD-1(a);
- no reintroduction of historical `S5`/`S6` branch-selection machinery.

The historical B1 value remains truthful historical evidence:

`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.

Its historical role was the byte-exact SHA-256 of the preserved historical
`S8_VERIFIER_EXTRACTION_BYTES` extraction and, under the predecessor design, the unconditional
future-generation B1 pass condition. The historical measurement is not deleted, relabelled false, or
rewritten.

Its **future role is superseded**: no future Generation-B predicate may require every generation's exact
S8 bytes to hash to that one historical literal. The reason is structural: distinct verifier-derived
generation identities produce distinct generation-scoped canonical absolute paths; the unchanged renderer
serializes those absolute path values into the entitlement policy; exact signer and S8/payload binding
therefore make one cross-generation byte literal unsatisfiable for repeated lawful generations.

The owner-visible semantic delta is deliberate: anti-widening moves from one historical cross-generation
byte literal to independently verifier-derived, generation-specific **key-and-value closure**, while exact
S1, renderer, signer, signed-payload, S8-retention, and privacy bindings remain load-bearing.

### 3.3 AD-R9-03 — `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1`

The replacement security baseline is frozen under exactly:

`VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1`.

For each generation, the verifier independently derives the **expected semantic entitlement policy** from:

1. exact frozen S1;
2. the closed canonical-role mapping of §3.4 below; and
3. the frozen entitlement schema and unchanged renderer semantics.

The expected policy **must not** be sourced from S2, S8, the signed bundle, producer metadata, build
metadata, runtime-adapter metadata, or a caller-provided expected plist.

The observed policy is the parsed exact S8 captured from the lawful N5 transient signed-application
subject. P8 continues to bind that exact retained S8 to the embedded signed entitlement payload. The
policy-closure comparison requires exact equality of both the permitted **key set** and the complete
**value set**. A correct key set with broader, different, missing, extra, aliased, or otherwise widened
path values fails.

The replacement security model preserves all of these independent controls:

- P3a: renderer consumed exact frozen S1 and nothing else;
- P3b: exact canonical output role agrees with S3 declaration/provenance;
- P14/P15: deterministic renderer output and non-vacuity;
- P4: signer consumed exact S2;
- P8: exact S8 retention and semantic equality with the embedded signed payload;
- P10: exact key allowlist closure and prohibited network-key absence;
- P25: fail-closed privacy and raw-discovery/path leakage prohibition;
- S11: result/application record only, never primitive event evidence;
- P17 plus this ruling: repository-resolvable visibility of the historical-B1 supersession.

### 3.4 AD-R9-04 — generation-scoped canonical root with closed role mapping

`VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1` remains selected:

`/private/tmp/vip-gate0/<generation_identity>/root`.

The previous “arbitrary descendant” reading is superseded. The exact verifier-owned mapping is:

| S1 role | Canonical relative path beneath the generation root |
|---|---|
| `roots.worktree` | `roots/worktree` |
| `roots.worktree_src` | `roots/worktree-src` |
| `roots.python` | `roots/python` |
| `roots.python_runtime` | `roots/python-runtime` |
| `roots.model` | `roots/model` |
| `roots.synthetic` | `roots/synthetic` |
| `roots.ffmpeg` | `roots/ffmpeg` |
| `roots.ffprobe` | `roots/ffprobe` |
| `roots.output` | `roots/output` |
| `tool_dependency_roots[i]` | `dependency-roots/tool/<i>` |
| `python_dependency_roots[i]` | `dependency-roots/python/<i>` |

For dependency lists, `i` is the zero-based consumed-order index rendered as canonical base-10 with no
sign and no leading zero except the single digit `0`. No other descendant is a valid value for that
role. No wildcard-equivalent, broad ancestor, alternate alias, symlink escape, arbitrary in-root
descendant, outside-root value, or personal-home path is admissible.

The mapping is a representation rule, not an ingest authorization. If a required local dependency cannot
be lawfully represented at its role path under existing authority, the generation is ineligible; this
ruling does not authorize protected/archive-media copying, downloads, provider calls, or egress.

### 3.5 AD-R9-05 — P19 arm-(d) deterministic tuple semantics

P19 remains **four** reference classes and P20 remains **two** retention modes. No fifth class and no third
mode are introduced.

For `AUTHORITY_DESIGN_RECORD_REFERENCE`, the verifier derives the complete tuple before N1:

`(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, decision_record_id)`.

For the current successor:

- `repository_path` is this ruling's tracked path;
- `authority_ref` is the normative constant naming that path;
- `commit_id` is exactly the verifier-frozen `base_controller_commit` at the evaluation point;
- `blob_id` is exactly
  `git rev-parse <commit_id>:<repository_path>`;
- `strict_ancestry` is verifier-derived `true` **only if** the governing Gate-0 controller ref
  `controller/gate0/portfolio-v1` is resolved once at N1, that resolved commit equals `commit_id`,
  `git merge-base --is-ancestor <commit_id> <resolved-controller-commit>` exits 0, the equality is retained
  after that ancestry check, and the authority path/blob pair is read from that exact frozen commit rather
  than a reviewer/sibling/current-working tree or later ref; otherwise it is false and P19 fails;
- `decision_record_id` is parsed from the exact authority-record bytes at
  `commit_id:repository_path` and must equal the fixed id in §1.

Independent implementers therefore derive the same tuple from the same frozen evaluation commit and
repository path; no producer field selects any element. P17's digest remains ordinary P20 Mode-A
`RETAINED_OBJECT` evidence: the verifier hashes the exact bytes read at
`commit_id:repository_path`, while P19 simultaneously requires the repository blob identity to equal
`blob_id`.

## 4. C² / higher-authority compatibility

The governing C² revision-6 specification is preserved byte-unchanged at blob
`f0d070f6e34ca107c03c8cfd35b79b246110f4a0`.

C² does not define B1 and does not name the historical
`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` literal. Its §28 requires the
unchanged renderer and, where applicable, a byte-identical rendered entitlement policy while preserving
the signing-identity, bundle-identifier and designated-requirement form and forbidding network entitlement
widening.

This successor preserves that law **generation-locally**: exact frozen S1 is rendered by the unchanged
renderer; P14 requires a re-render from that same S1 to be byte-identical to S2; P4 binds the signer to
that exact S2; P8 binds observed signed S8 semantics to the embedded payload; and the new closure derives
the expected generation-specific policy independently from S1 and rejects any key/value widening.
Generation-specific canonical paths legitimately make policy bytes differ when S1 differs between
generations. C² contains no rule requiring a later generation to equal one historical S8 byte literal.

Therefore this ruling requires **no C² amendment**. It does not modify C².

## 5. Explicit supersession and preservation

This successor expressly supersedes only the following predecessor requirements and directly dependent
wording:

1. the 2026-09-20 root ruling DR-1/DR-2/DR-9 requirement that historical B1 be the unconditional future
   Generation-B pass condition and that the current specification be OD-1(a)-only;
2. the corresponding B1/OD-1(a) preservation clauses in the B+D1 and Revision-8 convergence rulings;
3. AD-R8-01 wording that makes later historical-B1 equality a future gate; exact S8 retention and the
   two-surface N5/S8 model remain preserved;
4. AD-R8-02's open “any descendant beneath the generation root” value freedom; the generation root itself
   remains preserved but its role mapping is now closed.

Everything else remains preserved unless mechanically dependent on one of those changes. In particular:
A′, the existing S9 primitive, P3a/P3b/P4 truth conditions, no complete-app retention, P19's four classes,
P20's two modes, runtime-policy separation, raw-discovery privacy, source immutability, Tier-1-before-
Generation-B, Generation A's sealed historical failure, and the distinction between capability evidence,
generation event evidence, and later retained audit remain governing.

Historical B1 evidence and all failed/certified review records remain immutable historical evidence.

## 6. Non-authorization and next boundary

This ruling is architecture/specification authority only. It does not approve a runtime policy and creates
no runtime `ALLOW`. It does not authorize implementation or implementation-plan revision, any target-Mac
build/sign operation, Generation B, live Stage B, provider/model activity, protected/archive media, Gate
promotion, canonical-main mutation, or destructive cleanup.

The Revision-10 specification candidate remains subject to independent review. This ruling does not
self-certify that candidate.
