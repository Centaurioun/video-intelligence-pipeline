# H3-B05 manifest v2: source-set and release-set semantics

**Run:** `H3-B05-PROTECTED-MODEL-RELEASE-MANIFEST-V2-DESIGN`
**Lane:** `C-source-release-pathset-semantics`
**Base:** `5da7bf0da2f456b5a42b36339cccb1b47db63f71`
**Disposition:** Design recommendation only. No protected source or release bytes were accessed or mutated.

## Decision

Represent the **source set** and **release set** as separate, closed path sets. The confirmed historical 224 source inventory has nine regular files: seven runtime inputs and two auxiliary evidence files. Default to a **nine-file release set** that preserves all nine files unchanged. Record the seven runtime-required files as a named subset, and classify `README.md` and `BIG_VISION_LICENSE.txt` as auxiliary evidence, not runtime dependencies.

This default keeps identity and license evidence alongside the exact model bytes, avoids silently discarding useful provenance, and makes the release an identity-preserving copy of the observed source set. A consumer that needs a minimal runtime directory may derive a seven-file runtime view only through an explicit, digest-bound transformation record; that derived view is not the default release and must not replace the evidence-bearing release.

## Alternatives considered

| Alternative | Set rule | Benefits | Costs / risks | Disposition |
|---|---|---|---|---|
| A. One set for source and release | All nine inventory paths are required in both sets; no distinction between runtime and auxiliary roles. | Simple closure check; preserves evidence. | Conflates runtime dependencies with provenance; cannot express a valid derived runtime-only view without changing the manifest's meaning. | Not recommended as the schema model. Its nine-file payload is retained as the default outcome, but roles and sets should still be distinct. |
| B. Separate source and release sets | Source inventory is nine files; release defaults to all nine. A named runtime subset has seven files. Any reduced release is an explicit transformation with evidence. | Separates what was observed from what is emitted; preserves evidence by default; supports reproducible minimal views without implicit loss. | Requires a transformation record when source and release differ. | **Recommended.** |
| C. Runtime-only release by default | Source inventory is nine files; release contains only seven runtime files. README and publisher license are omitted or kept out-of-band. | Smaller, focused runtime directory. | Drops local model-card/license context from the protected release; out-of-band evidence can be detached, stale, or mismatched unless separately bound. | Reject as default. Permit only as an explicitly requested, verified derivation. |

## Confirmed source inventory

The table reproduces the historical inventory metadata recorded in the model-selection dossier. These are **historical recorded** size/digest values, not fresh observations of current protected bytes. The source inventory must be freshly enumerated and each digest reverified when a later authorized operation actually has access to the source.

| Role | Exact relative path | Size (bytes) | SHA-256 |
|---|---|---:|---|
| Runtime | `model.safetensors` | 812672320 | `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8` |
| Runtime | `config.json` | 432 | `cd85b3d28829722820bcb89a2cfbb4160e55fd359249a3044da724166a8d9688` |
| Runtime | `preprocessor_config.json` | 368 | `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a` |
| Runtime | `tokenizer.json` | 2399357 | `c6e405cb7c670d56636a9402c81023a55bc6c3c53d89cf02b92f5c5005bfe920` |
| Runtime | `tokenizer_config.json` | 711 | `d6423dae508cc3a129d22ea443841c111832a1a73125b8f25ea8736951698bcb` |
| Runtime | `special_tokens_map.json` | 409 | `2b6a1ff67a27e0df9ac0c7d93250fc0d87431c7b366b3d5669217104f9088a26` |
| Runtime | `spiece.model` | 798330 | `1e5036bed065526c3c212dfbe288752391797c4bb1a284aa18c9a0b23fcaf8ec` |
| Auxiliary evidence | `README.md` | 4116 | `86c231c4a7bf0ee2435295413ad5c7cf567c9426f00b79711ce8eda884b7a8d3` |
| Auxiliary evidence | `BIG_VISION_LICENSE.txt` | 18673 | `43070e2d4e532684de521b885f385d0841030efa2b1a20bafb76133a5e1379c1` |

The source set is exactly these nine relative paths. Do not infer additional source paths from directory contents or upstream repository metadata. The historical source-tree record mentions `.gitattributes` and `pytorch_model.bin` as upstream paths excluded from the earlier acquired inventory; neither is in this nine-file source set. An unexpected path at a later source root is a closure failure, not permission to add or ignore it.

## Set and path invariants

1. Each manifest entry uses a normalized, root-relative POSIX path; reject absolute paths, empty components, `.`/`..`, backslashes, NULs, duplicate paths, and paths that resolve outside the declared source or release root.
2. Source and release sets are explicit arrays/maps of exact paths. Validate set equality against the declared expected set; do not accept prefix matching, globs, implicit directory recursion, or allowlist expansion.
3. Every listed object must be a regular file. Reject symlinks (including links that resolve inside the root), special files, and hardlinks. For hardlink detection, require each regular file's link count to equal one and fail closed if the platform cannot establish the invariant.
4. Resolve and pin the root itself before traversal; reject a root that is a symlink. Use descriptor-relative/no-follow inspection where available so a path cannot escape through a swapped parent component between validation and read.
5. Record exact byte size and SHA-256 for each source and release entry. Hash bytes actually read from the validated file handle; do not rely on names, upstream blob IDs, LFS pointer text, or a preexisting manifest digest as proof of current bytes.
6. The default identity-preserving release has the same nine paths, sizes, and SHA-256 values as the verified source inventory. A mismatch, missing file, extra file, unreadable file, or type/link violation fails the operation; do not repair, rewrite, canonicalize, or infer an entry.
7. Keep source and release roots distinct. The operation must not modify source bytes or metadata. Release creation is staged separately and becomes accepted only after its closed-set and per-file checks pass.

## Transformation evidence contract for any reduced or changed release

If an explicitly authorized release omits `README.md` and/or `BIG_VISION_LICENSE.txt`, or otherwise differs from the source set, record a transformation object alongside the resulting release manifest with at least:

- schema/version and transformation ID;
- exact source-manifest digest and source root identity (not a raw secret-bearing locator), plus source-set path/size/SHA-256 entries;
- exact release-set path/size/SHA-256 entries and release-manifest digest;
- transformation kind and deterministic rule/version (for example `COPY_SUBSET`); never just a prose statement that files were removed;
- for every omitted source path: path, source size and SHA-256, explicit reason, classification (`AUXILIARY_EVIDENCE`), and disposition/location or durable reference for its retained evidence copy;
- actor/tool identity, tool version, configuration digest, timestamp, run/attempt ID, and status;
- validation results proving source immutability and release closure/type/link/path invariants after the transformation.

The transformation is valid only when its source manifest matches the exact source inventory, its release list is closed and verified, and every source entry is accounted for as copied unchanged or explicitly omitted with evidence disposition. A missing reason, detached evidence, changed copied bytes, or unaccounted source path invalidates the derivation. The transformation record does not itself authorize acquisition, access, deletion, model loading, or execution.

## Evidence and unresolved items

- The nine sizes and hashes above come from the historical acquisition manifest referenced by `docs/agent-runs/run-20261005-h3-b05-model-selection-dossier/candidate-matrix.json` and `decision-dossier.md`; current local/protected byte presence was not established in this lane.
- `README.md` has a recorded local SHA-256, but the historical manifest says its upstream digest was not comparable from the Git blob OID. The later fresh admission must verify the exact authorized source bytes rather than treat this historical value as current truth.
- `BIG_VISION_LICENSE.txt` was recorded as official publisher license evidence and has a historical size/hash. Its retention is evidence preservation, not a conclusion that licensing is fully cleared; the dossier's license disposition remains conditional.
- The parent should align this recommendation with manifest v2's overall schema before implementation. This memo specifies path-set semantics only and makes no source/release mutation recommendation beyond the set design.
