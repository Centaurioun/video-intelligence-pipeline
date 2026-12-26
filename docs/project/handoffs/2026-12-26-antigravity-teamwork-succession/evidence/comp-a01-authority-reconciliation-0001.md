# COMP-A01 — Personal-library authority applicability reconciliation

**Campaign:** VIP-AUTONOMOUS-PRODUCT-COMPLETION-01  
**Ruling:** VIP-COMPLETION-RUL-009  
**Mode:** read-only source/spec reconciliation; no runtime, operational library, model, provider, or app access.

## Exact evidence bases

- Canonical main: `3eed6239a395006409554325b6b256a6f59b1c26` / tree `4e1492ef1d7ee44b048013723706008e4e7f6776`.
- RC03: `24a2211ccfd5e75fc782b35914f704fd3ca90d47` / tree `3f1c7ba818cb37867ff4d153a2f0643fa822a26c`.

## Governing text

- Main `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md` §1 and its capability table put inventory, provenance, indexing, desktop visual library and independent MCP in product scope. §§7–8 describe browsing, playback, source immutability, and preservation of existing private-data/execution boundaries. This document is marked documentation-only and does not grant execution authority. It does not specify whether personal-root admission requires a Gate-0 DISCOVER grant.
- Main `PRODUCT.md` §§Platform, Users and purpose, Operating and evidence constraints, and Success call for a local desktop library and independently runnable MCP sharing a core. It does not define personal-root admission or a Gate-0 grant requirement.
- Main `docs/architecture/CANONICAL_CONTRACTS.md` §5 defines a narrowly scoped discovery authorization that may bind occurrence/locator and custody before bytes are readable and permits local read-only discovery, hashing, and technical probing. Its dispatch policy applies to governed derived artifacts/egress. The text is within the Gate-0 architecture contract; it does not state that RC03 personal-library admission is governed by that Gate-0 mechanism.
- Main `docs/implementation-spec-v1.1.md` §3, artifact table (around lines 63–76), requires `discovery_authorizations.jsonl` and says each discovery attempt/revision references authorization. This is the Gate-0 experiment specification. Applicability to the separately described personal-library operating surface is not stated.
- RC03 `src/vip_fvs/personal_library_inventory.py:37-65,127-134` defines `InventoryRoot` as an “explicit user-selected root capability”; creation canonicalizes a selected local path, records its selected filesystem identity, and `scan_inventory` requires this explicit object and rechecks the root identity before reading.

## Caller and control observations

- RC03 `src/vip_fvs/personal_delivery.py:30-54,60-105` constructs `DeliveryService` with `allowed`; `restore` checks an exact configured root when present and validates the persisted path/device/inode binding. `desktop` applies the configured-root restriction to operations, filters list results, and requires explicit create/relink paths.
- The desktop surface is constructed at `personal_delivery.py:898-900`; per-operation MCP views are constructed at `:956-960`. Both receive the same `allowed` value loaded from `config/runtime.json` at `:1033`.
- `allowed=None` means no single `allowed_root` path restriction is configured: those conditional equality checks are skipped. It does not establish unrestricted filesystem access: library operations still identify a registered library, restore validates its persisted root binding, root creation requires an explicit absolute directory, and inventory traversal checks stable filesystem identity. No external or Gate-0 grant is passed at these call sites.
- `library_create`/`library_relink` are the application admission paths (`personal_delivery.py:60-105`, delegating to `LibraryManagement` after scope checks). The lower-level inventory object is created from registered library paths (`:125,176,805`) and from preview/playback paths; no Gate-0 `VerifiedGrant` is constructed or passed in the inspected personal path.
- Removal/relink and revocation semantics are not declared in the product docs cited above. The code persists the selected root path/device/inode and treats failed identity restoration as unavailable (`personal_delivery.py:35-54`). This is a filesystem-binding check, not evidence of an authority revocation service. A replacement root must enter through explicit create/relink. Stale generation and source revision checks are implemented in personal publication/playback paths, but no governing spec ties these controls to Gate-0 revocation.

## RUL-009 questions and disposition

1. **Is personal root admission explicitly a distinct operating model?** The product docs establish a personal visual library as a product surface; RC03 code names an explicit user-selected root capability and has dedicated create/relink paths. No governing document located expressly declares the personal root a separate authority model from Gate-0 DISCOVER. `NOT_SPECIFIED`.
2. **Does a governing spec require Gate-0 DISCOVER for personal-library inventory?** The Gate-0 contract/spec require discovery authorization within Gate-0. The current product docs do not explicitly extend that grant to personal-library admission. Applicability is `NOT_SPECIFIED`; absence of a bridge is not, by itself, a demonstrated contract violation.
3. **Which caller owns admission?** RC03 desktop and MCP `DeliveryService` callers own application operations; `library_create`/`library_relink` admit a root, while `InventoryRoot` is the lower-level inventory capability. No shared authority caller/context was found.
4. **Meaning of `allowed=None`?** No configured single-root path scope. It is not proof that a Gate-0 grant is unnecessary or that authority is globally unrestricted.
5. **Removal/relink/revocation/stale bindings?** Filesystem binding mismatch/unavailable root is refused or marked offline; create/relink is explicit; generations and source revisions are checked during publication/playback. No personal-root revocation authority or lifecycle contract was found in cited governing docs. `NOT_SPECIFIED` beyond these code behaviors.
6. **Separate scopes or required bridge?** Existing code has separate mechanisms. The governing text does not settle whether they must be unified.

**Terminal disposition for this packet:** `NO_EXPLICIT_SPEC_REQUIREMENT_FOUND; PRESERVE_CURRENT_SCOPES; NO_BRIDGE_AUTHORIZED`. This is a bounded applicability finding, not a claim that the two authority systems are equivalent or that future reconciliation is unnecessary. No source changes or tests were made.

## Next required authority question

If the Owner intends Gate-0 DISCOVER grants to govern the personal-library surface, the Owner/Architect must state the operating-model applicability and supply/identify the live grant context and revocation semantics. If not, the governing product/architecture docs should eventually state that distinction and its root-removal/relink lifecycle. This memo does not amend those contracts.
