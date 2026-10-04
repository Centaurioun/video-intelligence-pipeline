# H3-C02 Scoped Locator Contract Activation Plan

> **For agentic workers:** Use the repository's current execution protocol and `verification-before-completion`. This is an activation/reconciliation plan only; it does not itself authorize contract, registry, Atlas, Frozen Core, product, or prompt-index mutation. Separate explicit owner authorization is required before any execution of activation Milestones 0-5.

**Goal:** Activate the owner-approved immutable scoped contract `locator_source_observation_semantics_v1` for exactly H3-C02/C03/C04/C05, reconcile their Frozen Cores and Atlas bindings, and reach a mechanically verified state before any separately authorized product repair.

**Architecture:** Commit the exact approved contract specimen as a standalone source commit, verify its Git blob identity, and register it as a scoped `GIT_BLOB` contract while retaining the existing `canonical_contracts` pin. Then reconcile only the four approved H3 consumers, preserve C03's existing V3/indexer contract, recompute scheduler dispositions from the current controller, and prove registry/core/Atlas equality before an owner-authorized product-repair milestone.

**Tech Stack:** Git object and ancestry checks; JSON/Markdown Frozen Core and Atlas artifacts; repository workspace verifier and secret audit at the future authorized execution/push boundary.

**Spec:** Approved design `.orchestration/remaining-work/runs/H3-C02/locator-provenance-design-reconciliation-v2.md` at design branch `codex/h3-c02-contract-transition-impact-design-20261004`, HEAD `f9ef7fba324cd8d86d61bed1224db1d7d0253a0b`; approved semantics amendment commit `a676167720d670dcf1f8c3b6cd890ec0d65cf21f`; exact source specimen blob `8dcbaaff709457652c9bc46ccf627f3854ae4f66`.

## Global Constraints

- The only immediate activation consumers are H3-C02, H3-C03, H3-C04, and H3-C05.
- H3-E01, H3-E04, and H3-E05 are a separate impact boundary. They require separately authorized exact-head reconciliation before claiming conformance; do not add them to this activation set.
- Do not change the global `canonical_contracts` pin. Preserve `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` in the registry and in every unrelated consumer.
- Do not invalidate or rewrite historical verified nodes, historical receipts, or unrelated consumed contracts.
- The committed `docs/architecture/LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1.md` must be byte-identical to blob `8dcbaaff709457652c9bc46ccf627f3854ae4f66` before registry activation.
- Use controller head `940ac4ec3f2404b0b999688a3ce12c1724382d40` as the required current-state reconciliation input. Do not base readiness decisions on older design-analysis head `d888ddbed37eada58bfdf041295f02afdef4d9fd`.
- This plan grants no product-repair, test/code, provider, archive, production, Gate-promotion, canonical-main integration, or prompt-index authority. Product repair is a later milestone requiring explicit owner authorization after the equality gate.
- Shared-file mutation is serialized: one owner writes the contract source, then one owner writes registry/Atlas/core successors in the declared order. No concurrent writers overlap those files.

## Review Focus

- A scoped contract registration accidentally advances or replaces global `canonical_contracts`; assert its exact unchanged fingerprint in the registry and every unrelated node touched by reconciliation.
- Previously verified historical consumers are rewritten or invalidated; compare their consumed-contract arrays and Atlas entries before/after and require byte-for-byte preservation outside C02-C05.
- C03 successor drops or changes the existing `persistent_index_indexer` V3 binding (`8400a3fb52945a539995b041f72f1c1370f64d40`); require that ID/fingerprint and the V3 requirements remain intact, with the new scoped contract added independently.
- Contract ID, Frozen Core version, path, or hash collides with an existing/current artifact; enumerate all versions/IDs and reject any collision before writing.
- E01/E04/E05 silently enter the activation set or claim conformance; require their exact IDs in the separate-impact boundary and no edits to their cores/Atlas bindings in this plan.
- Core, Atlas, prompt index, and contract registry disagree on IDs, source fingerprint, paths, version, hash, or state; run the mechanically deterministic cross-artifact equality audit before declaring activation-ready.

---

## Baseline and current-controller reconciliation

The controller snapshot at `940ac4ec3f2404b0b999688a3ce12c1724382d40` records:

| Node | State at that exact head | Candidate generation at that head |
|---|---|---|
| H3-C02 | `VERIFY_READY` | candidate SHA `33cfc22825970c1839e118a6f5769b593587245c`, core `h3-c02-core-v1.0.1` |
| H3-C03 | `DIRTY_BY_CONTRACT_DELTA` | none |
| H3-C04 | `PLANNED` | none |
| H3-C05 | `PLANNED` | none |
| H3-E01 | `VERIFIED` | verified candidate SHA `fe8bb575866522939d93a535ff1dab132bd25c4f` |
| H3-E04 | `PLANNED` | none |
| H3-E05 | `PLANNED` | none |

These values are a reproducible baseline only. Before any future mutation, reload the controller's then-current Atlas, prompt index, overlays, receipts, candidate refs, and in-flight worker records from a newly fetched exact controller head. Recompute each node as `DIRTY_BY_CONTRACT_DELTA`, `STALE_IN_FLIGHT`, `VERIFY_READY`, `READY`, `PLANNED`, `PARKED`, or its justified terminal state from live dependencies, candidate/core fingerprints, exact candidate heads, and receipts. Mark stale descendants non-integrable until reconciled. A new Frozen Core alone never makes a node READY. Record exact reasons and evidence for every final C02-C05 disposition; do not alter E01/E04/E05 here.

## Authorization boundary before activation execution

This prompt authorizes Option B design approval and creation/review/push of this plan and its owner-decision evidence only. It does not authorize execution of activation Milestones 0-5. Before any activation artifact mutation, obtain and record a separate owner authorization naming the exact current controller head, execution branch, source commit, and C02-C05-only write set. If that authorization is absent or its bound head is stale, stop before Milestone 0 mutation. After Milestones 0-5 pass, separately request authorization for Milestone 3 of the H3-C02 product-repair execution plan; that is a distinct product milestone and is not this activation plan's Frozen Core successor Milestone 3.

## Ordered execution milestones

### Milestone 0: Freeze the execution inputs and detect collisions

1. Fetch origin and record the exact current controller head separately from the approved design head. Confirm the approved design commit and amendment commit remain reachable and their expected paths/content are unchanged.
2. From the exact current controller head, export/read Atlas, contract registry, prompt index, all C02-C05 current/versioned Frozen Cores, overlays, receipts, and any in-flight records. Record their exact hashes and state.
3. Enumerate every registered contract ID and every C02/C03/C04/C05 core version/path in the current head and target execution branch. Check both files and prompt-index entries for duplicate IDs, duplicate version labels, path reuse, and hash/version inconsistency. Stop before mutation on any unresolved collision; select the first unused successor version for each node only after the inventory.
4. Confirm the proposed write set is limited to the normative source path, registry, the four successor core pairs and their prompt-index/Atlas bindings, and exact task decision/reconciliation evidence. Do not modify unrelated entries.

**Gate:** A durable collision inventory and exact baseline exist; current controller advancement from the approved design branch has been reconciled without silently merging canonical main or treating `940ac4e…` as an ancestor of `f9ef7fb…`.

### Milestone 1: Commit the exact scoped normative source

1. Write only `docs/architecture/LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1.md` from approved blob `8dcbaaff709457652c9bc46ccf627f3854ae4f66`.
2. Stage only that file and commit it as its own immutable source commit; record the commit SHA, path, and blob SHA.
3. Verify independently using both Git object resolution and a fresh worktree extraction:

```bash
git rev-parse <source-commit>:docs/architecture/LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1.md
git show <source-commit>:docs/architecture/LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1.md | git hash-object --stdin
```

Both results must equal `8dcbaaff709457652c9bc46ccf627f3854ae4f66`. Also compare the extracted bytes directly with the approved specimen object. Do not continue if any byte differs.

### Milestone 2: Add the scoped immutable registry entry

1. Add exactly one `locator_source_observation_semantics_v1` entry to `.orchestration/remaining-work/atlas/contract-registry.json` with `kind=GIT_BLOB`, `fingerprint=8dcbaaff709457652c9bc46ccf627f3854ae4f66`, and a source locator that names both the immutable source commit from Milestone 1 and the exact normative path.
2. Keep the existing `canonical_contracts` entry and fingerprint `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` byte-for-byte unchanged. Do not edit `docs/architecture/CANONICAL_CONTRACTS.md`, its registry pin, or any global canonical-contract manifest.
3. Re-run duplicate-ID and source-resolution checks. The new ID must resolve uniquely to the exact committed blob.

### Milestone 3: Create exactly four successor Frozen Cores

1. Create C02, C03, C04, and C05 successor Core JSON/Markdown pairs, assigning each version only after the Milestone 0 collision scan. Never overwrite an existing frozen version.
2. C02 successor is derived from the exact current C02 Frozen Core and explicitly carries the approved locator-observation semantics and its unchanged pre-existing obligations.
3. C03 successor is derived from the existing `h3-c03-core-v1.0.1`. Preserve its existing `persistent_index_indexer` V3 contract reference and fingerprint `8400a3fb52945a539995b041f72f1c1370f64d40`, V3 indexer requirements, lifecycle requirements, write domain, and prohibited scope. Add the locator semantics as a separate consumed contract; do not replace or reinterpret V3.
4. C04 and C05 successors are derived from their exact then-current cores. Preserve every unrelated goal, dependency, consumed contract, write-domain path, test entrypoint, and prohibition.
5. In each successor, add exactly the new scoped contract ID/fingerprint as a consumed contract. Preserve every pre-existing consumed contract and its fingerprint, including `canonical_contracts` where present.
6. Compute and record the Markdown and JSON hashes; ensure the JSON metadata names the same task, version, Markdown path, and hash. Update only the corresponding C02-C05 prompt-index rows when required by the repository schema.

### Milestone 4: Bind exactly the four Atlas nodes and recompute dispositions

1. Update only H3-C02/C03/C04/C05 Atlas node core refs/hashes/versions and consumed-contract lists to match their successor cores exactly. Keep `canonical_contracts` at `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` and append the scoped ID at blob `8dcbaaff709457652c9bc46ccf627f3854ae4f66`.
2. Recompute candidate/work dispositions against the fresh current controller and Milestone 0 inventory. For each node, record whether its prior candidate is retained for verification, marked dirty, stale-in-flight, parked, or unavailable; no candidate passes across a changed contract fingerprint without explicit exact-head reconciliation.
3. Set READY/VERIFY_READY only if all dependency, ownership, authority, resource, core fingerprint, and candidate-evidence predicates are satisfied. Otherwise preserve the justified blocked/planned/dirty state with exact reasons.
4. Do not change H3-E01, H3-E04, or H3-E05 Atlas/core/index/overlay records. Add a separate-impact notice to the task evidence that these exact three nodes need a separately authorized exact-head reconciliation before they can claim conformance.
5. Leave all historical verified nodes and unrelated consumers byte-for-byte unchanged.

### Milestone 5: Mechanically verify registry/core/Atlas equality

Run a deterministic audit over the current committed artifacts and require all of the following:

- Registry contains exactly one scoped entry with the approved ID, `GIT_BLOB` kind, exact blob fingerprint, source commit, and normative path.
- Registry `canonical_contracts` remains exactly pinned to `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.
- Exactly four successor cores (C02-C05) consume the new contract, each with the same fingerprint; no other core is silently opted in.
- For each C02-C05, Atlas core ref/version/hash and consumed contracts equal its Frozen Core metadata exactly.
- C03 still consumes the original V3 `persistent_index_indexer` fingerprint and preserves its V3 text/requirements.
- All unrelated consumed contracts are preserved; historical verified nodes and unrelated artifacts are unchanged.
- Prompt-index rows (if the schema includes these cores) match the exact successor versions, paths, and hashes.
- E01/E04/E05 remain outside the activation set and carry no new conformance claim.
- Each node's final dirty/stale/READY/VERIFY_READY disposition has a cited exact head and evidence basis.

Persist the audit result and hash-bound node disposition evidence with the activation artifacts. A failing equality check blocks activation; fix only within the authorized exact write set, then rerun the complete audit.

### Milestone 6: Stop at the product-repair authorization boundary

After Milestones 0-5 pass, produce a compact receipt containing source commit/blob, registry fingerprint, the four core versions and hashes, controller head, exact per-node dispositions, equality audit result, and untouched E-boundary/historical-node attestations. Then request separate owner authorization for **Milestone 3 of the separately governed H3-C02 product-repair execution plan** on the now-verified scoped contract and exact four-node set. This is distinct from this activation plan's Milestone 3, which creates Frozen Core successors. Do not begin product code, tests, or broader H3 execution under this plan until that authorization is recorded.

## Shared-writer sequence

1. One contract-source writer commits the exact specimen and records its source commit.
2. One registry/Atlas/core writer waits for the immutable blob verification, then serially edits registry, C02 successor, C03 successor, C04 successor, C05 successor, prompt-index rows, and four Atlas nodes. No parallel writer edits these shared artifacts.
3. One independent read-only verifier audits exact hashes, equality, preserved contracts, C03 V3, historical nodes, and E boundary; any review memo uses a unique path and cannot edit candidate artifacts.
4. Product implementation remains unassigned and unauthorized until separate owner authorization after the equality gate.

## Push and completion boundary

The future authorized activation run must work on its assigned execution branch, fetch immediately before push, run the repository workspace verifier and secret audit required by current policy, stage only the approved activation artifacts, and use a fast-forward-safe non-force push. Fetch again and prove local execution HEAD equals its remote counterpart. Report canonical-main observation separately; never merge or advance canonical main as part of this task. This current planning task writes only this plan and its owner-decision evidence.
