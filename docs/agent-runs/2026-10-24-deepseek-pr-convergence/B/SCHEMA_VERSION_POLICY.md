# VIP-FVS real-source schema version policy (proposed)

- Status: **PROPOSED** — not yet approved; this memo does not change any schema, source, or architecture document.
- Lane: `schema-conformance` (R3 risk R-05), worktree `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/vip-impl-b-source-gate3`
- Branch: `implementation/deepseek-pr-closure-20261024-source-gate3`, base `17edacbe64983ae284f09a8386377200bf538ec3`
- Date: 2026-10-24
- Scope: the three new VIP-FVS real-source schemas added by this PR:
  - `schemas/vip_fvs/source_snapshot.v1.json`
  - `schemas/vip_fvs/review_bundle.v3.json`
  - `schemas/vip_fvs/real_receipt.v2.json`
- Related implementation: `src/vip_fvs/source_snapshot.py`, `src/vip_fvs/review_bundle.py`, `src/vip_fvs/real_receipt.py`
- Conformance evidence: `tests/vip_fvs/unit/test_vip_fvs_schema_conformance.py`

## 1. Verified current state (facts only)

All three documents are Draft 2020-12 (`https://json-schema.org/draft/2020-12/schema`), root `type: object`,
`additionalProperties: false`, and each declares a distinct `$id` under
`https://video-intelligence-pipeline.invalid/schema/vip_fvs/`.

Version markers that exist today:

| Schema file | Version marker today |
| --- | --- |
| `schemas/vip_fvs/review_bundle.v3.json` | `record_type` const `vip_fvs.review_bundle`, `record_schema_version` const `vip_fvs.review_bundle.v3` |
| `schemas/vip_fvs/real_receipt.v2.json` | top-level `schema` const `vip_fvs.real_receipt.v2` |
| `schemas/vip_fvs/source_snapshot.v1.json` | **none** — no `schema`/`schema_version`/`record_schema_version` property and no `const` anywhere |

Enforcement today:

- Production modules validate **in code**, not from the JSON Schema files. No file under `src/` references
  the `schemas/vip_fvs/` path at all (verified by `grep -rn "schemas/vip_fvs" src/` → no matches), so the three
  schema documents are currently a **test-enforced contract**, not a runtime-loaded validation artifact.
- Existing tests load the schema files directly by repo-relative path, e.g.
  `tests/vip_fvs/unit/test_review_bundle.py:82`, `tests/vip_fvs/unit/test_real_receipt.py:82` and `:119`,
  `tests/vip_fvs/unit/test_source_snapshot_provenance_hardening.py:299`.
- This lane added the first dedicated conformance/negative suite:
  `tests/vip_fvs/unit/test_vip_fvs_schema_conformance.py` (Draft 2020-12 via `jsonschema` 4.26.0 when importable,
  plus a self-contained fallback subset validator for environments without it; no installs were performed).
- There is **no canonical registry entry and no registry closure check** for `schemas/vip_fvs/`.
  Registry precedent that does exist in this repository:
  - `schemas/gate0/registry.json` (`schema_version: "gate0.v1"`, `artifacts` plus `schemas` mapping), consumed by
    `scripts/verify-gate0.py:119-124`;
  - `schemas/gate1/registry.json`, enforced by `src/gate1/verify.py:164` `verify_schemas()` with
    `DEFAULT_SCHEMA_ROOT = .../schemas/gate1` (`src/gate1/verify.py:26`); that verifier requires the registry
    schema version, exact artifact closure, one unique schema file per artifact, and that the schema directory
    contains **only** `registry.json` + registered files (`src/gate1/verify.py:170-183`).
  `schemas/gate2/` and `schemas/vip_fvs/` currently have no `registry.json`.

## 2. Proposed version policy

### R1 — A version is a const string carried in every document

- Every versioned VIP-FVS real-source document carries its own version as a `const` string of the form
  `vip_fvs.<artifact>.<vN>` (`review_bundle` and `real_receipt` already follow this).
- The version may not be inferred from file name, directory, or the presence/absence of optional members alone.
  (Production currently infers v1/v2/v3 review-bundle payload shape in `src/vip_fvs/review_bundle.py:298` as a
  compatibility aid; the record envelope's `record_schema_version` remains the authoritative marker.)
- A schema with no version marker is not registrable. `source_snapshot.v1.json` is therefore blocked from the
  canonical registry until the next revision adds a marker; see R3.

### R2 — Within one schema version, only annotation-only edits are allowed

Because every one of these documents uses `additionalProperties: false`, adding a property is already a breaking
change for existing validators (a producer emitting the new property would fail old consumers). Therefore, within
an existing version file, only non-validation metadata changes are allowed:

- allowed: `title`, `description`, `examples`, `$comment`, formatting of the JSON itself;
- not allowed within a version: changes to `required`, `const`, `enum`, `type`, `pattern`, `minimum`, `minItems`,
  `oneOf`, `additionalProperties`, or **adding/removing any property entry**.

Any validation-affecting change is a breaking change and follows R3.

### R3 — Breaking change = new schema file + version bump + registry entry

1. Add a new file `schemas/vip_fvs/<artifact>.<vN+1>.json`; never rewrite the bytes of a shipped version file.
2. Bump the in-document `const` version string to the matching `<artifact>.<vN+1>` marker.
3. Update the emitting/validating production constants in the same change
   (`src/vip_fvs/review_bundle.py:22-25` for `review_bundle`, the `schema` string accepted by
   `src/vip_fvs/real_receipt.py:82` `RealReceipt.create`).
4. Add a canonical registry entry (R5) and a migration note (section 4).
5. Keep the prior version file in the tree as the still-readable contract for any in-flight receipts/bundles;
   remove it only after no producer/consumer emits it, and record the removal in the registry.
6. Update or extend the conformance suite so the new version has positive and negative tests, and keep the old
   version's tests until it is retired.

`source_snapshot.v1.json` is exactly the case this rule exists for: it has no version marker, so an explicit
`source_snapshot` version const requires `schemas/vip_fvs/source_snapshot.v2.json` (v1 cannot gain the field under
`additionalProperties: false`).

### R4 — Schema digest recorded for reproducibility

- Define the schema digest as `sha256` over the exact checked-in schema file bytes (no re-serialization).
- Record that digest next to the contract identity in receipts/evidence artifacts and in the registry, so a
  later reader can prove which schema text a document was produced against.
- The three documents do not currently have a schema-digest field, and adding one to a shipped version is a
  breaking change under R2/R3. Therefore, for the current versions, the digest belongs in the registry entry
  (R5) and in the surrounding evidence/manifest, not in the document body. Receipt/record digests
  (`src/vip_fvs/real_receipt.py` `record_digest`; `src/vip_fvs/review_bundle.py:303` `record_digest` and `:294`
  `dependency_digest`) continue to bind document content only; they are not schema digests.

### R5 — Canonical registry entry (proposed, not yet created)

Proposal, following the existing Gate-0/Gate-1 registry precedent: a
`schemas/vip_fvs/registry.json` with `schema_version`, the artifact closure, and a unique schema-file mapping per
artifact, enforced by a verifier with the same exact-closure properties as `src/gate1/verify.py:164`
(`verify_schemas`) and `scripts/verify-gate0.py:119-124`. This path is **proposed and does not exist today**;
the existing real registry files are only `schemas/gate0/registry.json` and `schemas/gate1/registry.json`.

Minimum fields the entry must carry for each of the three schemas:

- repo path (`schemas/vip_fvs/<file>`);
- in-document version const (or an explicit "no version marker" flag for `source_snapshot.v1.json`);
- schema digest (R4);
- status: current / superseded / retired;
- the production module that emits it.

## 3. Pending action for the canonical architecture registry owner

This lane is forbidden to edit `docs/architecture/`, so the following is a requested handoff, not a completed
change:

1. Decide and record **where** the VIP-FVS schema registry entry lives. Candidates grounded in existing repo
   structure: a new `schemas/vip_fvs/registry.json` following `schemas/gate1/registry.json`, and/or a named entry
   in the canonical architecture handoff (`docs/INDEX.md`, `docs/architecture/CANONICAL_CONTRACTS.md`,
   `docs/architecture/ASTRA_DECISION_REGISTER.md` — all three exist in this repository).
2. Register the three paths above with their version markers and digests.
3. Decide whether `source_snapshot.v1.json` remains unregistered until a versioned successor exists (recommended by
   R3) or is registered with an explicit "no version marker" status.
4. Add an exact-closure verifier for the chosen registry location analogous to `src/gate1/verify.py:164`, so a
   schema file cannot be added to `schemas/vip_fvs/` without a registry entry.
5. Record the residual gaps in section 5 as accepted risks or schedule schema follow-ups; this memo does not fix
   them.

## 4. Migration and compatibility notes

- `review_bundle` v1/v2/v3 coexist. Production accepts exactly the three markers
  (`src/vip_fvs/review_bundle.py:22-25`, `:314`) and rejects anything else with
  `unexpected ReviewBundle record type or schema version`. v3 adds `source.snapshot` + `source.source_locator` and
  a nested request identity; v2 payloads are rejected by the v3 schema and vice versa.
- `real_receipt` v1/v2 coexist. v2 adds `source.source_locator` + embedded `source.snapshot` and requires
  `verify_snapshot_evidence(source.snapshot)` plus locator/sha256/byte-count equality
  (`src/vip_fvs/real_receipt.py:82`); v1 documents are still accepted by `RealReceipt.create` and rejected by the
  v2 schema's `schema` const.
- Consumers must branch on the in-document const/`record_schema_version`, never on file name or on which optional
  members happen to be present.
- Producers of a retired version must be removed in the same change that removes the schema file; the registry
  removal is the audit record.
- Digests are canonical-JSON based (`json.dumps(..., ensure_ascii=False, sort_keys=True, separators=(",", ":"))`);
  any migration must preserve canonical encoding or old receipts stop loading
  (`src/vip_fvs/real_receipt.py:241` `load_real_receipt` rejects digest/canonical mismatch).

## 5. Residual schema gaps found by the conformance suite (not fixed here)

The suite pins these as `test_gap_*` tests so a future schema change is visible. None of them is fixed in this PR
because schemas are read-only for this lane.

1. **G1 — `source_revision_id` is not bound to snapshot evidence.** `review_bundle.v3` and `real_receipt.v2`
   accept `source.source_revision_id` disagreeing with the embedded snapshot's `source_revision_id`; production
   also accepts it (its snapshot-identity check covers locator/sha256/byte-count only).
2. **G2 — digest fields are format-only.** Valid-hex tampering (including swapping `snapshot_sha256` and
   `snapshot_manifest_sha256`) passes the schema; `verify_snapshot_evidence` (`src/vip_fvs/source_snapshot.py:608`)
   and the receipt/bundle loaders reject it.
3. **G3 — non-canonical timebase accepted by schema.** The v3 schema allows `timebase.num > 1`; production requires
   an equal canonical `1/den` pair (`src/vip_fvs/review_bundle.py` `_validate_request_identity`).
4. **G4 — no byte-count/limit cross-field constraint.** `real_receipt.v2` does not require
   `source.source_byte_count <= source.snapshot.max_source_bytes`.
5. **G5 — `source_snapshot.v1` has no version marker**, so it cannot be version-discriminated and cannot gain a
   marker without a new file (R3).
6. **G6 — `review_bundle.v3` has a stray root `record_schema_version` key** (unknown JSON Schema keyword, harmless
   noise) and an unreferenced `$defs.digest_map` definition.
7. **G7 — identifier bounds are inconsistent.** `review_bundle` ids are `minLength: 1, maxLength: 256`; receipt and
   snapshot ids have `minLength` only, so 300-character ids validate.
8. **G8 — cross-document linkage is production-only.** Locator, sha256, byte-count, and
   `request.source_locator == snapshot.snapshot_path` equality are enforced by production code, not declared in
   the schemas; a schema-only consumer would accept mismatches.

## 6. Conformance evidence for this policy

Command (exact):

```
cd /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/vip-impl-b-source-gate3 && \
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments \
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
tests/vip_fvs/unit/test_vip_fvs_schema_conformance.py -q -p no:cacheprovider
```

Observed result: `341 passed` (exit code 0). Environment: Python 3.14, pytest 8.3.3, `jsonschema` 4.26.0
importable, so Draft 2020-12 validation ran; the fallback subset validator was additionally exercised directly.
