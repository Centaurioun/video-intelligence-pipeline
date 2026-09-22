# RR10-2 — Independent Measurement-Origin / Continuity Review

**Lane:** `RR10-2`  
**Role:** `MEASUREMENT_ORIGIN_CONTINUITY`  
**Review subject:** `47f4456ef813c081f26297237a0801358b5da7fe`  
**Review subject spec blob:** `da2ee29b7162bf6f4c9bd9ca9eac841374a3c6cb`  
**Branch:** `review/gate0-rev10-r2-measurement-origin-v1`  
**Verdict:** `BLOCKED`

This lane is static review only. It does not implement or remediate the candidate, mutate the specification,
ruling or plan, build/sign, execute Generation B, execute live Stage B, invoke any provider/model, or touch
protected media. No runtime evidence is claimed.

## 1. Frozen subject / authority verification

Independent repository resolution established:

- review subject commit:
  `47f4456ef813c081f26297237a0801358b5da7fe`;
- governed Revision-10 specification:
  `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`,
  blob `da2ee29b7162bf6f4c9bd9ca9eac841374a3c6cb`;
- current successor ruling:
  `docs/gates/gate0/rulings/2026-09-22-rev9-targeted-review-successor-design-ruling.md`,
  blob `92d16cfdcb3bf72eb701a51c09c7cbbc5104830b`;
- moderator direction:
  `review/gate0-rev8-moderator-convergence-v1@a7df39951f8e7dbbf444962e63210f89715c19b8`,
  `docs/agent-runs/run-20260922-gate0-rev9-targeted-review-v1/moderator-adjudication-and-successor-direction.md`,
  blob `ecef25c11ab0dd50fc2688626087b6588752ce9e`;
- failed Revision-9 RR9-2 evidence-semantics memo:
  head `caa0c26032ea1d6e554e5bb9dae40bf6a48ba196`,
  memo blob `6a10d524a4a5173b2ff87e6e71bc37cd21904876`;
- Revision-10 author verification:
  `docs/agent-runs/run-20260922-gate0-rev10-successor-v1/author-final-verification.md`,
  blob `ed54c9e291a92723dee11618a5209b8a8dd499c4`.

The review branch was created from the exact subject and independently re-read the governed spec at the
required blob before this memo was written. Before the memo commit, subject→branch comparison was
`identical` (ahead 0 / behind 0 / no changed paths).

## 2. Review question and standard

RR9-2-F01 was not a complaint that the intended law was unstated. Revision 9 already normatively prohibited
replacement sources. The blocker was that the claimed Tier-1 mechanism could not **mechanically
distinguish** actual N4a measurement-operation results from equal-value recomputation/replay/injection.

Revision 10 therefore succeeds only if the sentinel construction closes both halves of that problem:

1. the sentinel must be injected at the actual primitive measurement operation; and
2. the path from that operation's return values through capability construction to N4b serialization must
   be the same production dataflow whose provenance the test claims to establish.

A dynamic assertion that “sentinels reached N4b” proves only the path actually exercised by that test. It
does not by itself prove that production cannot take a different post-measurement path.

## 3. Findings

### RR10-2-F01 — Sentinel success is not mechanically bound to the exact production post-measurement dataflow

**Class:** `MATERIAL_BLOCKER`

**Challenged claim**

Revision 10 claims the Tier-1 sentinel oracle mechanically distinguishes direct
measurement-operation-result flow from same-value recomputation/replay/injection and thereby closes
`RR9-2-F01`.

**Exact specification / ruling evidence**

The successor ruling §3.1 requires exactly one production N4a measure-and-handoff boundary. It says that
the boundary receives each exact immutable handoff object, invokes the production measurement operation on
that object, binds the exact returned digest/octet pair into invocation-private continuity state without a
replaceable scalar-source helper, passes the same object onward, and constructs
`N4A_TO_N4B_SAME_INVOCATION_CONTINUITY` solely from those already-bound return pairs. It separately
requires a test-only internal measurement oracle whose sentinels reach N4b while content recomputation
differs.

Revision-10 specification §4.2 and §8.1 repeat that law. §8.1 additionally says:

- there is no intermediate scalar-source interface, recomputation helper or metadata channel capable of
  replacing either measurement-operation return pair;
- the oracle is substitutable only in Tier-1 tests;
- it preserves the exact handoff-object control path;
- it changes only the return values of the internal test measurement operation.

`TABLE-TIER1-GATE` row 5 has two parts:

- **PRODUCTION SHAPE:** “prove” that one N4a boundary constructs the capability directly from
  measurement-operation returns and that N4b has no scalar/recompute/metadata API;
- **TEST-ONLY ORACLE:** substitute the internal measurement operation with per-invocation non-content
  sentinels and require those sentinels to reach N4b; separately reject prior replay, forged capability,
  alternate scalar APIs and producer/build/runtime-adapter sourcing.

V-10 is a `DOCUMENT_CHECK`: it verifies that row 5 contains those obligations. It does not itself bind a
future test binary's oracle-exercised post-measurement control flow to the production-compiled flow.

**Adversarial construction**

A candidate implementation can satisfy the dynamic sentinel assertions while violating the intended
production provenance law:

1. N4a has one externally visible measure-and-handoff wrapper and hands the exact immutable S1/S2 objects
   onward, so the handoff-object assertions remain true.
2. In a production invocation the wrapper calls the real measurement primitive, receives the correct
   digest/octet pairs, then discards them and recomputes/copies equal content-derived values before
   capability construction.
3. In the Tier-1 build/path, the wrapper detects the test seam, oracle identity, compile-time test feature,
   injected measurer type, or another test-only discriminator and directly forwards the sentinel returns
   into the capability.
4. N4b still has no scalar API and no recomputation path. It consumes a fresh opaque capability once and
   serializes exactly the sentinels during the Tier-1 test.
5. Content recomputation in that test demonstrably differs from the sentinels, so the stated sentinel
   assertion passes.
6. Prior-invocation handle replay, external forgery, producer/build/runtime-adapter sourcing and N4b
   scalar-input tests can all still pass.
7. Production nevertheless serializes recomputed values rather than the actual first
   measurement-operation returns.

The same defect can be expressed without an explicit boolean “test mode”: a private intermediary can
observe/intercept oracle returns and repopulate a fresh capability during tests, while the production
instance of that intermediary sources recomputed equal values. The sentinel proves causal dependence on
the oracle in the exercised test path; it does not, absent an additional same-code-path obligation, prove
the absence of a different production scalar path.

This also answers the wrong-layer / dual-measurement attacks. A candidate can perform the required real
measurement and then designate a later helper as the test-substituted “measurement operation”, or can have
the oracle cover only the helper after the production recomputation point. The current prose identifies the
intended seam semantically, but row 5 does not mechanically identify one unique implementation seam and
prove that the production path from that seam's return to capability construction is the exact path under
test.

**Consequence**

The sentinel materially improves Revision 9: an implementation that uses the same post-measurement path
in test and production cannot silently discard the oracle return and recompute from content. But the
mechanical proof still has an unclosed equivalence assumption: that the oracle-exercised return→capability
dataflow is the production dataflow.

Therefore `RR9-2-F01` is **not yet mechanically closed**. Revision 10 still has a conforming-looking
false-PASS construction in which the test proves the test path and production uses a different
same-value source.

This is a specification/test-obligation defect, not evidence that P3a/P3b/P4 truth conditions were
weakened.

**Can current authority repair it?**

**YES.** AD-R9-01 already authorizes mechanical closure of this exact origin-sensitive continuity problem
and forbids needing a new retained witness/DAG node. The gap can be closed within current authority by
strengthening the same-path / seam-identity / Tier-1 proof obligation. No new DAG node, runtime nonce,
retained witness or cryptographic attestation is shown necessary by this review.

---

### RR10-2-F02 — Test-only oracle production unavailability is normative, but not yet mechanically closed across activation surfaces

**Class:** `MATERIAL_BLOCKER`

**Challenged claim**

The Revision-10 test seam is provably unavailable to Generation-B runtime configuration.

**Exact specification / ruling evidence**

The successor ruling says the oracle is test-only, “not selectable through Generation-B configuration”,
not a runtime policy and never generation evidence.

The specification says the oracle is:

- substitutable only in Tier-1 tests;
- not a runtime selector;
- not selectable by Generation-B configuration;
- not retained as an artifact field/node/nonce/witness.

Row 5's expected result requires that “oracle is unavailable to Generation-B configuration.”

However, unlike row 6's explicit retargeting check (“require no CLI or producer field”), row 5 contains no
mechanical activation-surface check that separately covers:

- command-line switches;
- environment variables;
- artifact fields;
- runtime-policy fields;
- producer-authored fields;
- build/runtime-adapter switches;
- production build feature flags or equivalent production-selectable hooks.

V-10 checks that the generic “not Generation-B config” statement is present; it does not enumerate or
mechanically inspect those activation surfaces.

**Adversarial construction**

A candidate can keep the ordinary Generation-B artifact schema free of an oracle field and still expose,
for example, an environment variable or production build/runtime-adapter switch that selects the sentinel
measurer. Such an implementation violates the intended “TEST-ONLY” law, but the currently stated row-5
dynamic sentinel assertions do not themselves falsify the hidden activation channel.

The same issue exists for a CLI option that is not copied into S3, or a production feature switch that
changes the measurer implementation without adding a retained artifact field. The generic normative
prohibition is clear; the mechanical negative proof is not.

**Consequence**

`TEST_SEAM_PRODUCTION_ISOLATION_CLOSED` cannot be marked YES from this specification. Because oracle
reachability in Generation B would permit non-content sentinel values to enter the retained primitive, this
is load-bearing evidence integrity, not merely wording polish.

**Can current authority repair it?**

**YES.** This is still within AD-R9-01's test-only-seam scope. The review found no need for architecture
widening, a retained witness, a new node, a runtime nonce or cryptographic attestation.

---

### RR10-2-NB01 — One-shot lifecycle law is stronger than the explicit replay adversarial matrix

**Class:** `NONBLOCKING`

**Challenged claim**

All replay/one-shot capability failure modes are mechanically exercised by the Tier-1 row-5 adversarial
tests.

**Exact specification / ruling evidence**

§4.2/§8.1 call the capability ephemeral, opaque, verifier-private and single-use. §8.2 requires N4b to
accept only the fresh, unconsumed capability from the immediately preceding boundary and serialize its
values exactly once, with no cached/prior handle acceptance.

Row 5 explicitly tests:

- prior-invocation sentinel/handle replay;
- forged capability;
- alternate scalar API;
- producer/build/runtime-adapter sourcing.

It does **not** explicitly name:

- duplication/copying of a current-invocation capability followed by two consumption attempts;
- reuse of the same current-invocation capability after one successful N4b consumption;
- use of a stale duplicate after the original was consumed.

**Adversarial construction**

A copyable opaque handle implementation can reject prior-invocation handles and external forgeries while
still permitting two in-invocation copies of the same valid capability to be consumed independently if
single-use state is not mechanically shared/linearized.

**Consequence**

The normative lifetime rule is clear, and this omission does not create a new reason to reject
measurement-origin closure beyond F01/F02. It is nevertheless a gap between the stated single-use law and
the explicit row-5 replay test matrix.

**Can current authority repair it?**

**YES.** This is a bounded Tier-1 test-obligation clarification within the existing continuity authority.

## 4. Required adversarial questions — disposition

### A. Seam bypass

**Not closed mechanically.** The specification normatively requires one production boundary and says the
oracle preserves the handoff-object path, but the Tier-1 mechanism does not yet prove that the exact
production post-measurement dataflow is the path exercised under the oracle. F01 provides a test-only /
dual-path construction.

### B. Oracle placed at wrong layer

**Semantically identified, mechanically under-bound.** §8.1 identifies the intended seam as the internal
measurement operation invoked on the exact handoff object. A dual-measurement implementation can still
place the substitutable seam after an earlier discarded measurement/recomputation point unless the unique
implementation seam and same production core are mechanically bound. This is part of F01.

### C. Dual measurement

**False-PASS remains possible through test/production path divergence.** Real measurement can occur, be
discarded in production, and equal values can be recomputed, while the test-only branch forwards oracle
returns.

### D. Fresh wrapper laundering

A merely fresh handle is expressly rejected by §10.5 as proof of origin. The sentinel defeats ordinary
fresh-wrapper laundering **only when the same post-measurement path is exercised**. F01 shows how a
production/test split can preserve freshness while evading that proof.

### E. Sentinel re-read / interception

The sentinel can be intercepted and copied into another private component, then later placed in a new
capability, while the test still observes exact sentinel serialization. That demonstrates causal
sentinel dependence, not necessarily the required direct return→continuity-state→capability topology.
The normative no-intermediate-helper law exists; the dynamic oracle does not by itself prove it. This is
part of F01.

### F. Fake handoff

Rows 2 and 4 separately require exact renderer/signer handoff capability and row 5 says the oracle
preserves the exact handoff object. But the current table does not mechanically assert that the row-5
oracle test and the row-2/row-4 handoff tests execute the identical production boundary/core rather than
separate test-only plumbing. Therefore fake/test-only control-path substitution is not fully excluded
mechanically; this is another expression of F01.

### G. Production seam availability

**Not closed.** The broad prohibition is present, but row 5 does not mechanically enumerate/deny CLI,
environment, artifact, policy, producer, build-feature and runtime-adapter activation channels. F02.

### H. Replay

- prior-generation/prior-invocation capability replay: **covered** by immediate-predecessor/freshness law
  plus explicit prior-invocation replay test;
- prior-invocation sentinel replay: **covered explicitly**;
- same-S1/S2 generation replay: the per-invocation-unique sentinel defeats same-content value replay in the
  tested path, and production capability law is invocation-bound;
- forged capability: **covered explicitly**;
- duplicated one-shot capability: **normatively forbidden, not explicitly adversarially tested**;
- stale capability after N4b consumption: **normatively forbidden, not explicitly adversarially tested**.

The final two items are NB01.

### I. Event-evidence confusion

**Closed.** Revision 10 repeatedly states that the oracle is capability evidence only, not generation event
evidence. §14.3 explicitly says the authoring turn did not execute N4a/N5/Generation B and that Tier-1
sentinel success can never substitute for a generation event. S11 remains a result/application record, not
primitive event evidence.

## 5. P3a / P3b / P4 preservation

**P3a preserved.** The truth condition remains that the renderer consumed exact frozen S1 and nothing
else. The contemporaneous N4a primitive is the retained event commitment; later repository recomputation
only re-evaluates that commitment against exact S1 and does not re-observe historical N4a.

**P3b preserved.** It remains dependent on the P3a-bound exact S1 and requires the effective write root to
equal the verifier-assigned canonical `roots.output` role and agree with S3 declaration/provenance from
the same S7.

**P4 preserved.** The signer must consume exact S2 byte-for-byte and the P3a renderer-input binding must
also hold. Final signed-output equality is explicitly insufficient.

Revision 10 also explicitly preserves the predecessor rule that later retained hash equality is not proof
of historical handoff, and that S11 predicate/result rows are never primitive event evidence.

Accordingly:

`P3A_P3B_P4_PRESERVED = YES`.

F01/F02 concern whether the new Tier-1 capability proof mechanically establishes the provenance of the
retained N4a primitive, not whether those predicate truth conditions were textually weakened.

## 6. Implementability / architecture classification

A realistic implementation can provide a test-only sentinel seam without exposing it to Generation-B
runtime configuration and without adding retained runtime evidence. Nothing observed requires:

- a new retained witness;
- cryptographic attestation;
- a new DAG node;
- a runtime nonce;
- a new primitive field;
- an additional architecture decision outside AD-R9-01.

The blockers are specification/test-obligation completeness defects: the same production dataflow must be
mechanically bound to the oracle test, and the test-only seam must be mechanically proven absent from
production activation surfaces. Therefore the correct classification is `BLOCKED`, **not**
`NEEDS_ARCHITECTURE_DECISION`.

## 7. Evidence-state honesty

This lane observed repository text, blobs, branch ancestry and static specification/ruling semantics only.
It did not observe:

- an implemented oracle;
- a production continuity capability;
- an N4a renderer/signer handoff;
- a Generation-B S9;
- an N5 `codesign` extraction;
- current-generation S8;
- build/sign;
- live Stage B;
- provider/model activity;
- protected media.

No runtime `MEASURED` claim is made from the sentinel design. The sentinel remains capability evidence
only.

## 8. Final disposition

`LANE_VERDICT = BLOCKED`

Material findings:

- `RR10-2-F01`
- `RR10-2-F02`

Nonblocking findings:

- `RR10-2-NB01`

Architecture-decision findings:

- `NONE`

Closure summary:

- `MEASUREMENT_ORIGIN_CLOSED = NO`
- `TEST_SEAM_PRODUCTION_ISOLATION_CLOSED = NO`
- `P3A_P3B_P4_PRESERVED = YES`
- `CAPABILITY_EVENT_CONFLATION = NO`
- `RUNTIME_EVIDENCE_CLAIMED = NO`

The central result is narrow: Revision 10's sentinel is the right kind of discriminating value, but the
specification still assumes rather than mechanically proves equivalence between the oracle-exercised
post-measurement path and the production post-measurement path. RR9-2-F01 therefore remains open at the
mechanical-proof layer.
