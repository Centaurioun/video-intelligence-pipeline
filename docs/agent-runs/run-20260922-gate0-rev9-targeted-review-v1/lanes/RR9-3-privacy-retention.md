# RR9-3 — Independent Privacy / Canonical Path / Retention Review

**Lane:** `RR9-3`  
**Role:** `PRIVACY_CANONICAL_PATH_RETENTION`  
**Review subject:** `44efd6276193590f21ad17620ed8e33111ee579a`  
**Required specification blob:** `b241a73a80a51ab2bc477dae0730e62beaf8c65f`  
**Required convergence-ruling blob:** `9570052f5b3af5a180f13bbdcd1dc246566e2c1d`  
**Branch:** `review/gate0-rev9-r3-privacy-retention-v1`  
**State:** `IN_PROGRESS_CHECKPOINT`

This is adversarial review evidence only. It authorizes no implementation, remediation, build/sign,
Generation B, live Stage B, provider/model activity, protected/archive-media processing, runtime policy,
Gate promotion, complete-app retention, destructive cleanup, or specification/plan/ruling edit.

## 1. Frozen-base verification

Independent repository reads establish:

- the branch was created from exactly `44efd6276193590f21ad17620ed8e33111ee579a`;
- the governed specification at that subject resolves to
  `b241a73a80a51ab2bc477dae0730e62beaf8c65f`;
- the convergence ruling resolves to
  `9570052f5b3af5a180f13bbdcd1dc246566e2c1d`;
- later commit `d350f984abcdbb3c63e2d8175bf00b4612430586` is a forward freeze record and is not substituted
  for the review subject;
- the remediation lineage is ahead of its failed-Revision-8 base with that base as merge base.

No runtime evidence is claimed by this lane.

## 2. Canonical-root adversarial analysis — checkpoint

The candidate freezes one path contract:
`VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1 = /private/tmp/vip-gate0/<generation_identity>/root`.

Checkpoint results:

1. **Producer alias pointing inside root:** not admissible. The normative text makes the layout
   verifier-selected/materialized and rejects producer/caller-selected aliases independently of where the
   alias resolves.
2. **In-root symlink resolving outside root:** rejected by P25 / Tier-1 row 18.
3. **Dependency root with a symlink component:** outside-root resolution is rejected. An in-root,
   verifier-controlled indirection is not by itself a privacy escape; mutable-path substitution must still
   be impossible under Tier-1 row 2.
4. **Canonical tree derived from user home:** exact S1 must contain only absolute descendants of the
   verifier root and must contain no concrete local username/home prefix; post-hoc redaction is forbidden.
5. **Canonical-looking S1 while renderer consumes original user-home path:** violates P3a and the
   verifier-owned exact handoff law; Tier-1 row 2 explicitly requires no re-discovery/substitution channel.
6. **Path resolves differently after S1 freeze:** a mutable-path substitution channel is expressly
   disallowed by Tier-1 row 2. The design therefore requires a verifier-controlled immutable-enough
   materialized layout; it does not permit a TOCTOU exception.
7. **Personal generation identity:** P2 derives generation identity only from repository/controller
   identities, governing blobs and ordinal; there is no personal input in the declared formula.
8. **Dependency available only outside root:** such an execution is ineligible unless the verifier can
   lawfully materialize a renderer-visible representation under the root. The representation rule does
   not itself authorize copying, downloading, protected-media use, or egress.
9. **Staging changes bytes:** the current renderer consumes resolved path values, not dependency-file
   contents, when producing the entitlement document. A staging copy cannot be treated as evidence that
   unrelated dependency bytes were preserved; conversely byte-copy fidelity is not silently part of S1's
   current renderer-input claim.
10. **Protected/archive media copied merely to satisfy root:** no such authorization or requirement exists.
    The ruling explicitly denies protected/archive-media execution, and the S1 root census is the renderer
    path/discovery surface, not an archive-ingest authorization.
11. **Producer-selected staging layout:** prohibited as a security-relevant selector; canonical layout is
    verifier selected.
12. **Scratch as durable evidence home:** P19 refuses scratch/untracked reference resolution and P20 Mode A
    expressly refuses ephemeral scratch/build/sealed destinations as retained homes.

Checkpoint conclusion: no canonical-root bypass has yet been demonstrated. The model appears implementable
in principle without requiring source mutation, provider activity, or protected/archive media. This is not
a claim that the Tier-1 implementation exists; the candidate itself classifies those capabilities as not
implemented.

## 3. P25 / privacy-surface adversarial analysis — checkpoint

The normative chain is internally aligned at checkpoint:

- S1 stores already-resolved absolute path values;
- unresolved relative, tilde-bearing, or variable-token values are inadmissible;
- JSON/text escaping does not create a lawful bypass because the contract is on renderer-effective,
  decoded/resolved path semantics, not merely on raw lexical spelling;
- alternate path spellings must resolve to the exact canonical descendant consumed by the renderer;
- P25 covers raw-discovery bytes, digest or fingerprint and personal fields in every tracked generation
  artifact, including the tracked run ledger;
- §12.3 separately prohibits copying a diagnostic raw-discovery hash into tracked evidence;
- `RAW_DISCOVERY_RETAINED` carries the same fail-closed semantics;
- Tier-1 row 18 requires adversarial S1 fixtures and failure before tracked generation evidence is
  committed for the S1 privacy violations.

The historical-residual carve-out is not treated as a Revision-9 failure by itself. Current remediation
files were checked for concrete local-home values; a literal discussion of the pattern `/Users/` in the
author verification is a test-pattern statement, not a concrete username/home disclosure.

## 4. P19 / P20 retention analysis — checkpoint

The candidate declares exactly four P19 classes:

1. `PATH_REFERENCE`
2. `FILE_BLOB_REFERENCE`
3. `COMMIT_OBJECT_REFERENCE`
4. `AUTHORITY_DESIGN_RECORD_REFERENCE`

It declares exactly two P20 modes:

1. `RETAINED_OBJECT`
2. `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`

Mode B's closed key set has exactly two members:

- `requirements_blob_sha256`
- `cms_signature_blob_sha256`

The mode-selection rule is verifier-derived and rejects artifact-carried retention selectors. An ordinary
digest cannot be laundered into Mode B because Mode B additionally requires lawful P12 elision and proven
absence of a retained pre-image. If a retained pre-image exists, Mode B is refused.

The current successor authority-record bytes and the P17 digest are normatively assigned to ordinary Mode
A via existing arm (d); S10/S11 duplication does not create a third mode because both occurrences resolve
the same retained authority pre-image independently.

### Open determinism question under continued review

Arm (d) names a six-element tuple
`(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, decision_record_id)`.
The specification directly source-binds the current authority path and `design_record_blob`, but
`commit_id` and `strict_ancestry` appear only in the tuple declaration and arm-(d) resolution text.
Repository-wide search found no separate definition of `strict_ancestry`.

This is not yet classified as a finding at checkpoint because the base-controller commit plus
path-derived blob may already make the exact authority bytes unique enough for P17 recomputation.
Final review will decide whether the missing explicit tuple-component derivation is merely redundant
notation or a deterministic-resolution defect.

## 5. Complete signed-app retention — checkpoint

No retention backdoor has been demonstrated.

- the complete signed application is an event-time, verifier-controlled transient subject;
- it is not commit B, not tracked evidence, and not S13 content;
- later B1 hashes retained exact S8 from S13 and does not require the complete application as an audit
  pre-image;
- scratch/sealed paths are explicitly invalid as retained-evidence homes;
- tracked complete-app retention remains expressly prohibited.

## 6. Authority / privacy interaction — checkpoint

The convergence ruling is design authority only. Its explicit non-authorization covers implementation,
plan execution, build/sign, Generation B, live Stage B, provider/model activity, dependency/model download,
protected/archive-media processing, runtime policy/`ALLOW`, Gate promotion, canonical-main integration,
and destructive cleanup. Privacy convenience therefore supplies no execution authority.

## 7. Checkpoint status

`CHECKPOINT_COMPLETE — FINAL CLASSIFICATION PENDING`

No specification, ruling, plan, implementation file, runtime artifact, provider/model surface, or media
surface was modified or executed by this lane.
