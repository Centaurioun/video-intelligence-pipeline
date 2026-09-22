# R8-R4 — Independent Privacy / Retention Adversarial Review

**Lane:** `R8-R4`  
**Role:** `PRIVACY_RETENTION_ADVERSARIAL`  
**Review subject:** `e70b46aa3607d8719f06eecb0828f53b066ace0d`  
**Required Revision-8 spec blob:** `db7436be7e538fb2d1dc401db900109567c45cd7`  
**Owned branch:** `review/gate0-rev8-r4-privacy-adversarial-v1`  
**Writable path:** this memo only.

## 1. Verification and scope

The review subject resolves exactly to `e70b46aa3607d8719f06eecb0828f53b066ace0d`. At that subject, the governed Revision-8 specification

`docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`

resolves exactly to blob `db7436be7e538fb2d1dc401db900109567c45cd7`.

The current narrow successor ruling is

`docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`

and preserves A′ plus the complete-signed-app retention prohibition while applying only `G0-N4A-OPTION-B-D1`.

This is review-only. No implementation, build/sign, live Stage B, provider/model call, runtime-policy decision, Gate promotion, full-app retention authorization, or canonical-main mutation is performed or implied.

## 2. Verdict

`LANE_VERDICT = NEEDS_ARCHITECTURE_DECISION`

Revision 8 resists many of the requested adversarial attacks, especially around N4a subject ownership, TOCTOU, producer-supplied digest/octet metadata, raw-discovery retention, primitive self-reference, cross-generation S9/S7 pairing, and the two new N4a commitments' intended Mode-A treatment.

However, three material defects remain. Two require architecture reconsideration under the lane's explicit trigger. The most severe is that the current N5/P6/S8 model has no lawful measurement source under its own retained-subject rules.

## 3. Material findings

### R8-R4-A1 — N5/P6 cannot lawfully create the required exact S8 from commit B alone

**Class:** `NEEDS_ARCHITECTURE_DECISION`  
**Severity:** material / blocking

Revision 8 simultaneously requires all of the following:

1. `P6` says the measurement subject is **commit B alone**, read from the object database; no caller or producer path may select another subject (§5.2).
2. The stage table says `N5` is verifier measurement **read-only over B's tree** and writes `S8` (§4.1).
3. `S8_VERIFIER_EXTRACTION_BYTES` are defined as the **exact bytes the verifier captures at N5 by operational `codesign -d --entitlements :-` extraction** (§8.4).
4. The exact `S8` bytes are **not a member of B**; they are retained only later in `S13` (§8.4, §9.6).
5. Commit B is a privacy-reduced projection. It does **not** retain the complete signed application; full signed-app retention is explicitly prohibited (§2.1, §8.3, §12.5 and the successor ruling).
6. The only specified payload-to-S8 reconstruction is expressly **OPTIONAL / EXTRA / NON_LOAD_BEARING** and is not frozen as an N8 requirement (§8.4).
7. Tier-1 row 21 nevertheless says that **from B's tree alone** the verifier re-measures the retained exact S8 bytes and their digest (§14.2), although those S8 bytes are not in B.

A conforming implementation therefore has no lawful source from which N5 can perform the required operational `codesign` extraction while also obeying `P6`'s “B alone” measurement-subject rule. The transient sealed destination contains the signed app but is not B and is explicitly not a durable evidence home. B does not contain a complete signed app on which `codesign` can operate. The reconstruction route is non-load-bearing.

This is not merely a later-audit wording defect. It breaks the provenance of the exact B1/S8 subject at its creation point: the spec requires an exact operational extraction but closes every admitted subject route that could produce it.

Closing this defect would require reconsidering at least one architecture-level choice: the N5 measurement subject, the normative S8 derivation model, or the retained signed-output boundary. Full-app retention is **not authorized** by this review and remains prohibited. Because changing those choices lies outside the narrow B+D1 amendment, this lane classifies the finding `NEEDS_ARCHITECTURE_DECISION`.

### R8-R4-A2 — exact S1 retention can preserve a concrete personal local path without a closed generation-evidence privacy rule

**Class:** `NEEDS_ARCHITECTURE_DECISION`  
**Severity:** material / privacy

Section 12.2 requires every path in `S1` to be resolved to an **absolute path**, and `S1` is retained byte-exact in `S7` and inherited into `S13`. On an ordinary workstation, one or more renderer-effective paths may include a concrete user-home or otherwise identifying local filesystem prefix.

The specification also says:

- no personal field may appear in any tracked artifact of the generation (`P25`, §5.2);
- Tier-1 row 18 scans every tracked artifact for raw-discovery bytes, fingerprints and personal fields (§14.2);
- §12.6's forward local-path rule requires `<repo-root>` / `<user-home>` placeholders and prohibits a concrete local username/home prefix — but it scopes that mechanical local-user-path scan to **new or modified tracked documents of the remediation turn**, not to the future byte-exact `S1` generation artifact.

The result is a conforming-adversarial gap. An implementation can retain an exact absolute `S1` path containing a personal home prefix and argue that the explicit local-user-path prohibition applies only to authored tracked documents, while `P25` never closes the local-path class by schema or deterministic generation-artifact rule. Conversely, if every concrete home-rooted absolute path is treated as a forbidden “personal field,” the current exact-S1 requirement can become unsatisfiable on a normal user-home checkout.

This is not the disclosed historical `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`. It concerns **new governed Generation-B evidence** that Revision 8 itself requires to be retained.

Closing it while preserving “S1 is the exact renderer-consumed absolute-path object” may require changing the path representation, canonical execution root, renderer consumption model, or privacy-minimization boundary. That is outside the narrow B+D1 successor amendment and therefore triggers `NEEDS_ARCHITECTURE_DECISION`.

### R8-R4-M1 — P20's design-record-digest exemption violates the declared two-mode total partition

**Class:** material specification defect  
**Severity:** blocking unless superseded by architecture resolution

Section 9.5 declares a total two-mode retention partition over **every recorded evidence value** in `S8/S9/S11/S12/S10`:

- Mode A: `RETAINED_OBJECT`, resolving through P19 arm (a), (b), or (c);
- Mode B: `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`, limited to exactly the two keys in `MEASUREMENT_ONLY_DIGEST_KEYS`.

`P17` requires the resolved design-record blob digest to be recorded in both `S10` and `S11`, so that digest is plainly inside P20's stated domain.

Yet §9.5 ends with an **Exemption** saying both the authority-design-record reference **and the digest of the design record's bytes recorded by P17** are “outside this rule's pre-image-resolution requirement.” That creates a third treatment for a recorded digest: neither the ordinary Mode-A preimage-resolution obligation nor the closed Mode-B exception. It also contradicts Tier-1 row 16, whose expected result says every value outside `MEASUREMENT_ONLY_DIGEST_KEYS` resolves as a retained object.

The authority record may in fact be resolvable through an existing lawful arm, but the exemption lets an adversarial implementation/verifier skip the very resolution P20 says is total. This is a current normative defect, not merely historical audit residue.

No new P19 class or P20 mode is justified by this finding. The review does not remediate it.

## 4. Required adversarial attack matrix

| Attack | Result |
|---|---|
| Producer selects the path/bytes that get measured | **RESISTED** for N4a: verifier-constructed destination and exact immutable handoff object; no caller `--app`-style subject (§8.1). **A1 separately defeats N5/S8 subject availability.** |
| Verifier hashes one object, renderer/signer consumes another | **RESISTED by specification**: same immutable S1/S2 object must be measured then handed onward (§8.1); failure closes P3a/P4. |
| Mutable path / TOCTOU between measurement and consumption | **RESISTED by specification**: any uncontrolled substitution window fails closed (§8.1 and successor ruling §3.2). |
| Producer supplies digest/octet values via metadata | **RESISTED**: primitive values may not come from producer, build output, runtime-adapter return metadata, caller path, scratch metadata, ledger or predicate result (§8.1). |
| Runtime adapter, ledger, scratch, predicate result or build output becomes primitive evidence | **RESISTED for the N4a primitive** by explicit source exclusions. |
| Complete signed `.app` becomes required/authorized for tracked retention | **NOT AUTHORIZED**; full-app tracked retention remains prohibited. **A1 shows the current S8 model cannot be made coherent by silently depending on it.** |
| Scratch becomes hidden durable evidence home | **RESISTED by P20**: scratch/build-product/sealed destination is never an acceptable retained-evidence home (§9.5). |
| Raw host-discovery bytes retained | **RESISTED on tracked surfaces** by §12.3/P25/Tier-1 row 18. |
| Raw-discovery digest/fingerprint retained as substitute | **RESISTED on tracked surfaces**; diagnostic raw-discovery hash must remain local/untracked (§12.3). |
| CN/email/personal name/designated requirement/standalone team ID leaks | **RESISTED by declared schema/privacy rules**; structural team-id residual inside retained CodeDirectory is explicitly disclosed rather than falsely called absent (§12.4). |
| Concrete local personal filesystem path leaks into new tracked evidence | **NOT CLOSED — R8-R4-A2.** |
| Producer-selected P20 retention selector under an innocent name | **RESISTED in declared schema semantics**: P20 assignment is verifier-derived; V-18 is semantic, not token-only. |
| `MEASUREMENT_ONLY_DIGEST_KEYS` widened/externalized/producer-selectable | **RESISTED by current declaration**: exactly two verifier-derived members and not an artifact field (§9.5, V-18). |
| New renderer/signer N4a commitments placed into Mode B | **RESISTED**: both are expressly Mode A with exact S1/S2 preimages in parent S7 (§9.5 and successor ruling §3.6). |
| Implicit third P20 mode | **FAILED for P17 design-record digest — R8-R4-M1.** The N4a commitments themselves do not create a third mode. |
| Implicit fifth P19 reference class | **No new N4a class found**; P19 remains four classes. R8-R4-M1 is an exemption within P20, not a justified fifth class. |
| N4a digest claims retained preimage but exact S1/S2 is unreachable from correct S7 | **RESISTED structurally**: B's parent is S7; exact S1/S2 live in S7; S13 is additive. |
| S9 paired with S7 from another generation | **RESISTED by parent lineage** for the declared N4a audit: verifier resolves parent(B)=S7 and P3b reads S3 from that same S7; cross-generation evidence must fail closed. |
| S9 self-reference through B commit/tree/member identity | **RESISTED**: primitive values are all pre-B; B identities are forward-only in S10/ledger. |
| Later repository-only verification needs lawfully discarded material | **FAILED at S8 provenance/creation boundary — R8-R4-A1.** Once exact S8 exists in S13, hashing it is reproducible; the current rules do not lawfully explain how N5 creates that exact subject from B alone. |
| Mode B widened to ordinary reproducible values | **No widening found for N4a commitments**; however R8-R4-M1 creates an inconsistent exemption outside the declared total partition. |
| Privacy minimization weakened for operational convenience | **FAILED for local-path closure — R8-R4-A2.** No full-app-retention widening is accepted. |

## 5. N4a retention trace

### Renderer handoff commitment

1. `N4a`: verifier owns the exact immutable `S1` object, measures SHA-256 and octet count, and hands that same object to the renderer.
2. `N4b`: the already-measured values are serialized into `S9.identity.json.n4a_boundary_primitive`; no re-measurement is permitted to fabricate the historical event.
3. `parent(B) = S7`: exact `S1` bytes are retained in the correct parent `S7`.
4. `S13` is additive over `S9`/parent `S7`, preserving those exact bytes.
5. Later repository audit recomputes SHA-256 + octet count from exact `S1` in **B's own parent S7** and compares with the retained N4a primitive.
6. Retention classification: **P20 Mode A / RETAINED_OBJECT**, not Mode B.

**Trace result:** retained exact preimage home and generation lineage are defined.

### Signer-entitlement handoff commitment

1. `N4a`: verifier owns the exact immutable `S2` object, measures SHA-256 and octet count, and hands that same object to the signer.
2. `N4b`: the values are serialized into the same closed primitive.
3. `parent(B) = S7`: exact `S2` bytes are retained in the correct `S7`.
4. `S13` preserves the lineage additively.
5. Later audit recomputes from exact `S2` in **B's own parent S7**.
6. Retention classification: **P20 Mode A / RETAINED_OBJECT**, not Mode B.

**Trace result:** retained exact preimage home and generation lineage are defined.

These traces do **not** cure R8-R4-A1, which concerns the separate exact `S8` operational extraction created after the B seal.

## 6. Privacy-history distinction

No finding is based merely on an old audit document containing a previously disclosed privacy residual.

Historical review/audit occurrences remain historical. R8-R4-A2 instead concerns the byte-exact `S1` path values that a **future governed generation** is required to retain. R8-R4-A1 concerns a future governed N5/S8 evidence subject. R8-R4-M1 concerns current normative P20 semantics.

## 7. Reconsideration trigger

R8-R4-A1 cannot be closed by pretending the complete signed application is retained; that widening is prohibited. It also cannot be closed by silently upgrading the optional payload-to-S8 transformation into a normative derivation without revisiting the selected measurement/provenance model.

R8-R4-A2 cannot be closed by weakening minimization or by simply declaring local absolute paths non-personal. If exact renderer-consumed paths and local-path privacy cannot both be satisfied under the present execution layout, the representation/execution boundary must be reconsidered.

Therefore the lane stops at `NEEDS_ARCHITECTURE_DECISION`. No remediation is attempted.

## 8. Lane handoff

- Base/spec verification: **YES**
- Material findings: `R8-R4-A1`, `R8-R4-A2`, `R8-R4-M1`
- Architecture-decision findings: `R8-R4-A1`, `R8-R4-A2`
- Nonblocking findings: **NONE**
- Complete signed-app retention authorized: **NO**
- Runtime evidence claimed: **NO**
- Implementation authorized: **NO**
- Live Stage B authorized: **NO**
