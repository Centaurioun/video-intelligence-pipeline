# Independent Review — H3-D02 Query Modality Prebuild Audit

## Review round 1

**Lane:** `VERIFY-QUERY-MODALITY-ORACLES-20261004`
**Reviewed candidate:** `4842bf81081fad056c8ad11a6c9fd7c8e23d4a30`
**Review mode:** independent, read-only artifact review

### Strengths

- The audit separates prebuild-oracle readiness from H3-D02 implementation readiness and keeps both the H3-C05 HARD_BUILD dependency and the current Atlas core-version mismatch as launch gates.
- Envelope cases require opaque references and provenance, reject path/raw-byte identity shortcuts, and keep unsupported reference execution fail-closed before runtime, embed, index, query, provider, and network effects.
- Video interval hints are explicitly coarse and non-binding; the audit does not grant source-PTS/frame or edit authority.
- The fixture plan calls for literal inputs and expected results, independent of production serializers and constructors.

### Findings

#### Critical

None.

#### Important

1. **Capability examples did not satisfy the declared schema.** The schema required `declaration_ref`, `operation`, `space_id`, and `evidence_ref`; entries under `current_evidence_declarations` omitted required fields. They therefore could not be valid closed-schema declaration instances.
2. **NFC and legacy text compatibility were ambiguous.** The audit required NFC text but also suggested preserving non-NFC text on the legacy route without defining whether it bypassed typed normalization. Only ASCII text oracles were present, so the behavior was not pinned.

#### Minor

- Rational endpoint rules did not state that booleans are rejected even though Python treats booleans as integers.
- The identity examples lacked direct URI-only and digest-only rejection cases.

### Recommendations

- Mark current code observations as evidence findings rather than capability declaration instances, and keep the future declaration schema exact. Bind `space_id` only to a canonical space for executable support.
- Require typed TEXT envelopes to be already NFC and reject non-NFC input without rewriting. Preserve legacy string/list inputs through the existing pass-through route, outside typed NFC validation. Add composed/decomposed Unicode oracles.
- Add boolean/zero-denominator interval cases and URI-only/digest-only identity cases.
- Keep C05 candidate/disposition and the exact core fingerprint reconciliation as D02 launch gates.

### Declined to judge

- Completeness of the historical Gate-1 design interpretation was not independently rechecked in this review round.
- Source observations and H3-C05 absence were treated as audit claims for the referenced base, not independently re-established in this round.

### Assessment

The candidate was **not yet ready for disposition** until the important schema and text-normalization findings were corrected. The review did not assess or imply H3-D02 READY.

## Round 1 finding disposition

The candidate was revised after the review:

| Finding | Disposition in revised audit/oracles |
|---|---|
| Capability entries incomplete against declared schema | The entries are now explicitly named `current_evidence_declarations_not_schema_instances`, with a note that they are observations and not capability declaration objects. The future declaration schema remains closed and lists all required fields. `space_id` is canonical and non-empty for `EXECUTABLE`, and null only for `UNSUPPORTED` or `NOT_OBSERVED`. |
| NFC/legacy behavior ambiguous | Typed TEXT now requires NFC, rejects non-NFC input without rewriting, and rejects empty/whitespace-only input without trimming accepted text. Legacy string/list calls preserve their historical values and bypass typed NFC validation. Literal composed, decomposed, empty, whitespace, and trailing-space cases were added. |
| Boolean/rational and URI/digest identity coverage | Boolean numerator and zero denominator cases plus URI-only and digest-only reference cases were added. |

## Final review round

**Reviewed candidate:** `9095573c3090700859a8c7f445b545f2daa9a358..7787c61fe4882c5bd30dfbb3db8ca5dd05865121`
**Assessment:** Ready for disposition as a prebuild audit; not D02 implementation-ready.

The final reviewer confirmed that the round-1 schema and text findings were resolved. It verified the explicit closed capability descriptor schema and non-instance status for code observations; typed NFC rejection versus legacy pass-through; additional Unicode, URI/digest identity, boolean/zero-denominator cases; the side-effect firewall; non-binding interval authority; and the C05/core-version launch gates. No blocker was found.

The reviewer identified one minor precision gap: there was no literal attempted-promotion case for a coarse interval. The oracle now includes `coarse-interval-measured-promotion-refused`, which attempts to relabel a `semantic_seconds` hint as `source_pts`/`MEASURED` and expects `NON_BINDING_REFERENCE_INTERVAL_CANNOT_AUTHORIZE_MEASURED_REFINEMENT`, with no measured/edit artifact. The audit was amended to list this case. This final additive oracle case was not separately re-reviewed.

### Declined to judge

- Runtime behavior and fixture independence of a future D02 implementation; this candidate contains audit artifacts only.
- Current H3-C05 output and disposition beyond the audit-base observations.

The final review does not imply D02 `READY`.

## Parent verification and push preflight

- JSON parse of `envelope-oracles.json`: PASS.
- `git diff --check` for the task candidate: PASS.
- `scripts/verify-workspace.sh`: exit 1; it reported four unrelated baseline/environment conditions: execution branch is not `main`; reference-pack source/map integrity check failed in this isolated worktree; ignored prototype `.env.local` is absent from this isolated worktree; and the historical embedded source-authority check flags unchanged `src/vip_fvs/multi_source_index.py` and `src/vip_fvs/semantic_index.py` outside its allowlist. The task diff changes only this audit directory, so these conditions are not caused by the candidate artifacts.
- The verifier's high-confidence scan of tracked staged files reported no secret-pattern matches.
- No product tests were run; this candidate contains only prebuild audit/interface artifacts.

The final reviewer assessed the prebuild audit as ready for disposition after the round-1 corrections. One additive temporal-authority oracle was then added in response to the review's minor recommendation; that final additive case was not separately re-reviewed. Neither review round grants implementation authority or marks H3-D02 READY.
