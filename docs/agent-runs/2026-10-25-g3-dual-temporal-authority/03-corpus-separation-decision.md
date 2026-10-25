# Lane B — Gate-3 pilot / Gate-0 held-out corpus separation: decision memo

| Field | Value |
|---|---|
| Lane | `lane-b-corpus` (DeepSeek, LOW) |
| Worktree | `.worktrees/g3-dual-temporal` |
| Branch | `design/g3-dual-temporal-authority-20261025` |
| Base SHA | `4144733cc3de04e928bff0c862693474a0a04c11` |
| Write mode | one memo file only; no `src/`, `tests/`, `schemas/` edits |
| Governing requirement | Mission constraint verbatim: *"Determine the smallest mechanism needed to ensure the Gate-3 pilot does not contaminate held-out Gate-0 evaluation sources or judgments. Prefer reuse of existing source-revision digests and provenance identities. Do not introduce a new global database, permission framework or identity system. If an approved contract already defines an executable separation check, implement only that compatible piece using TDD. Otherwise produce a bounded interface/design proposal for approval."* |
| Outcome | **(b) — no approved contract defines an executable cross-gate separation check. Bounded interface/design proposal below. No code change is authorized by an existing approved contract.** |

---

## 1. Existing facts (verified, with citations)

### 1.1 The requirement is open and self-declares that no code exists

- `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:223` — `- [ ] **G3.2.1 — Pilot specification and corpus separation [P]**`; `:224` checkmarks only the pilot-design subitem; `:227-228`:
  > `- [ ] Separate Gate-3 pilot media/judgments from Gate-0 held-out label evidence.`
  > `A digest-set-disjointness convention is proposed in the pilot spec §4 but no registry/code exists.`
- `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:18` lists "pilot corpus-separation checks" as still-frontier work alongside "G3 dual-timeline authority design".

The WBS line is the load-bearing negative fact: the requirement is **OPEN** and the artifact is **PROPOSED only**.

### 1.2 The proposed convention lives in the pilot spec §4 and says so itself

`docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-pilot-input-spec.md:210-224` (§4 "Corpus separation rule"). Key quoted lines:

- `:212` — *"**Repo-authoritative requirement:** Gate-3 pilot media and human judgments must be disjoint from Gate-0 held-out label evidence."*
- `:214-215` — *"any Gate-3 pilot judgment touching a Gate-0 evaluation revision would invalidate Gate-0's held-out label version, and any Gate-0 label exposed to a Gate-3 model call would leak labels into a ranking."*
- `:217-218` — *"**No byte reuse.** A pilot source revision may not be any Gate-0 evaluation or development revision (match on `source_sha256`, not path). Transformed/partial copies and same-session siblings are treated as the same group, mirroring the Gate-0 grouping rule (`GATE_0_EXPERIMENT_CONTRACT.md:30`)."*
- `:219-220` — *"**No judgment reuse.** Gate-3 `ACCEPT`/`REJECT`/`MODIFY` decisions (`EDITORIAL_INFERENCE`) and technical-QC records are Gate-3 evidence; they may not be used as, or merged into, the Gate-0 event catalog or held-out label version…"*
- `:221-224` — *"**Marker/registry convention (PROPOSED, not implemented).** Because no corpus-registry code exists in this baseline (gap G-8), the pilot must declare, in the owner authorization `purpose` string and in a run-level registry record beside the pilot outputs: `corpus_id` … `corpus_role`: exactly `GATE3_PILOT` … `excluded_corpus_ids`: at least `gate0-eval`, `gate0-dev`, plus every later Gate-0 label version … `no_reuse_attestation_digest`: digest over the disjointness check output. Verify disjointness by digest-set intersection over `source_sha256` against the Gate-0 source manifest before any pilot run — never by filename."*
- `:225-226` — *"**Storage paths.** … Nothing is written into Gate-0 corpus, manifest, or artifact directories, and Gate-0 artifacts (`ranked_candidates.jsonl`, `metrics.json`, `gate_decision.md`) are never inputs to a pilot run."*
- `:227` — *"**Model exposure.** No Gate-0 evaluation query or label text may appear in a pilot query or prompt."*

So the *rule* is stated; the *mechanism is explicitly marked PROPOSED* and unbuilt. This is the decisive (a)-vs-(b) evidence: the spec is a **lane-authored input spec / proposal**, not an approved executable contract.

### 1.3 The Gate-0 contract fixes disjointness only *inside* Gate-0

`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`:
- `:25-27` — *"A separate 10–15 minute, source-disjoint development subset is permitted only for offline feasibility/configuration selection. It never contributes to the evaluation denominator."*
- `:28-30` — *"Source manifest records occurrence/revision/content identity, selected stream, locator, byte/hash/probe evidence, inclusion/exclusion reason, and local-only policy reference…"*
- `:31-32` — *"Group known exact-byte, transformed, partial-copy, and same-session relations before allocation. No known group crosses development and evaluation."*
- `:53-55` — *"A new positive or mistaken absent-query label invalidates the held-out label version; preserve the result as exploratory and use fresh held-out data for a pass claim."*

The disjointness clause at `:31-32` is scoped to the **Gate-0 evaluation↔development allocation**. Nothing in that contract names a Gate-3 pilot, a `corpus_id`, a cross-gate set intersection, or a refusal code. There is no executable predicate to reuse as-is.

### 1.4 No cross-gate separation code exists anywhere

- `grep -rn -iE "disjoint|held.?out|heldout" src/ --include=*.py` returns exactly four unrelated hits:
  - `src/gate0/feasibility/macos_stage_b_evidence_runtime.py:321-323` — `_require_disjoint(first: PurePath, second: PurePath)` raising `"census roots are not disjoint and non-nested"` (filesystem roots, not corpora);
  - `src/vip_fvs/real_preview_receipt.py:353` — a docstring phrase;
  - `src/gate3/verify.py:157-161` — `NOT_DISJOINT_FROM_PRODUCING_ENTRY_POINTS` (entry-point separation, not corpus).
- `grep` for a corpus registry/`corpus_id`: no module, schema, or dataclass. `schemas/vip_fvs/` contains only `human_decision.json`, `real_preview_receipt.v1.json`, `real_receipt.v1/v2.json`, `review_bundle.json`/`.v2`/`.v3`, `source_snapshot.v1.json` — there is **no** corpus/registry schema.
- `grep -rn "source_manifest_digest" src/gate0/` returns only `src/gate0/config.py:41` (a required config key) — nothing consumes it. The Gate-0 corpus digest is *recorded*, never *projected into a comparison set*.

### 1.5 The identity primitives that must be reused already exist and are tested

- **Digest-bound source identity** — `src/vip_fvs/source_snapshot.py:26-52` `VerifiedSourceSnapshot` carries `sha256`, `byte_count`, `source_revision_id`, `manifest_sha256`, and a closed 11-key `as_evidence()` projection (`:38-52`). `src/vip_fvs/source_snapshot.py:55-90` `VerifiedSourceTemporalBinding` carries `source_revision_id` **and** `source_sha256` together with `snapshot_manifest_sha256` — i.e. content identity and provenance identity are already joined in one frozen record.
- **Closed set/provenance projection** — `src/vip_fvs/source_adapter.py:100-127` `MultiSourceManifest` is *"Closed, deterministic snapshot of inventory-backed source bindings"*: `entries: tuple[SourceManifestEntry, ...]` (each with `revision_id`, `content_id`, `source_sha256`, `inventory_digest`, `inventory_payload_digest`, `policy_decision_ref`) plus one `manifest_digest` (`:110-114`, lowercase-64-hex validated). This is precisely the "existing source-revision digest + provenance identity" the mission tells us to prefer. It is persisted canonically by `save_multi_source_manifest` (`src/vip_fvs/source_adapter.py:240-260`), which refuses a destination aliasing a source.
- **Gate-0 inventory enumerates the digest set** — `src/gate0/inventory.py:75-113` `build_inventory(...) -> InventoryPayload`; each `occurrence_revision` payload (`:105`) carries `revision_id`, `content_id`, `"digest_algorithm": "sha256"`, `"content_digest": digest_bytes(content)`, `relation_ids`, and `custody`. `InventoryPayload.source_records` (`:47`) is therefore a directly enumerable Gate-0 digest set. `inventory.inventory_digest` binds it (`:112`).
- **Layering already permits the reuse** — `src/vip_fvs/source_adapter.py:17-22` already imports `gate0.canonical_json`, `gate0.contracts.types`, `gate0.identity`, `gate0.inventory` (`InventoryPayload`, `ProbeEvidence`, `RevisionRef`, `SourceOccurrence`), `gate0.policy`, `gate0.stages.inventory`. No new dependency direction is created by a `vip_fvs` module consuming `InventoryPayload`/`MultiSourceManifest`.
- **The grouping algorithm already exists and is tested** — `src/gate0/split.py:10-26` `relation_components(revision_ids, edges)` (deterministic union-find over same-session/transformed/partial-copy relations); `:29-53` `freeze_relation_split(...)` raises `LEAKAGE_DETECTED: component crosses split` (`:42`) and emits `relation_component_id` + `leakage_status: "VALID"` rows; `:73-86` `validate_post_freeze_relations` returns `POST_FREEZE_CROSS_SPLIT_RELATION`. Executable coverage: `tests/gate0/unit/test_split_labels.py:5` (component disjointness), `:13` (`LEAKAGE_DETECTED`), `:44` (post-freeze invalidation). The transitive-grouping primitive must be **imported**, not re-implemented.
- **Existing refusal idiom** — `src/gate3/authority.py:34-46` (`AUTHORITY_*` codes + `Refusal`/`refuse`/`is_refusal` at `:58-75`); `src/vip_fvs/pilot_authorization.py:22-42` (`_FIELDS`/`_PREPARE_FIELDS` closed key sets) and its UPPER_SNAKE refusal strings (`:313-333`); `src/vip_fvs/pilot_report.py:12,47-51` (`NOT_OBSERVED` as a *status* with a mandatory null value, per AGENTS.md rule 6).
- **The pilot authorization already carries the candidate digest** — `src/vip_fvs/pilot_authorization.py:22-33` includes `source_sha256` and free-form `purpose`; `:65-105` `PilotAuthorization`; the content re-hash is deliberately **last** in `require_pilot_authorization` (`:189-238`, refusal at `:238`). `purpose` is the field the pilot spec §4.3 nominates for the corpus declaration.
- **Natural call sites exist and are single-sourced** — `src/vip_fvs/coordinator.py:93-108` `require_index_local_authorization(...)` (called at `:138` and `:603-611`), then `require_snapshot_lifecycle` (`:104`, `:614-615`), then `SourceSnapshotStore.capture` at `:151-156` / `:623-626`. Prepare path: `src/vip_fvs/cli.py:718-744` with capture at `:733`. Ordering the check immediately after authorization and before `capture` guarantees it runs **before any source-content read**.

### 1.6 What no document authorizes

`docs/architecture/CANONICAL_CONTRACTS.md:24-35` supplies only identity *primitives* — notably `:27` *"Source revision | opaque ID, occurrence ID, bytes/digest evidence, probe evidence | Immutable statement about a specifically read revision…"*, `:28` *"Content identity | digest algorithm, full digest, byte count | Establishes byte equality only; never ownership, consent, lineage, or preferred source."*, `:35` *"Judgment/benchmark | query, revision/interval, reviewer/rubric, corpus/label version"*. `docs/architecture/ASTRA_DECISION_REGISTER.md:17,18,39` (D04/D05/D26) are `REVERSIBLE`/`FROZEN_NOW` rules about identity meaning and reviewer count — **none** decides cross-gate corpus separation; `grep -i "held"` on that register matches only `:33` (`D20`, browser-held keys).

There is **no approved contract that defines an executable separation predicate**, and therefore no compatible slice that may be implemented under current authority.

---

## 2. Decision — (b)

**Decision: (b) bounded interface/design proposal for owner approval. No code change is authorized by an existing approved contract.**

Rationale, in order of weight:

1. The only document that states the rule states in the same section that the mechanism is *"PROPOSED, not implemented"* and that *"no corpus-registry code exists in this baseline (gap G-8)"* (`gate3-pilot-input-spec.md:221-222`). A lane-authored input spec is not an approved contract.
2. The WBS marks the item `[ ]` open with *"no registry/code exists"* (`WBS:227-228`). Implementing now would close an owner-visible open product item by agent fiat.
3. The Gate-0 contract's disjointness sentence (`GATE_0_EXPERIMENT_CONTRACT.md:31-32`) ranges over Gate-0's own eval/dev allocation; reusing it as a *cross-gate* predicate would silently widen an approved contract's scope — the exact failure mode `AGENTS.md` §"Any unrelated architecture change requires a separate explicit approval" forbids.
4. The nearest executable machinery (`src/gate0/split.py`) is typed on opaque `revision_id` sets, not on `source_sha256` digest sets, and has no Gate-3 corpus role. Treating it as "the approved executable check" would be a category error.
5. The mechanism is genuinely small and reuses only existing identity (`source_sha256`, `revision_id`, `relation_ids`, `manifest_digest`), so a proposal can be approved and built cheaply — but the choice of *fail-closed on a real pilot* is an owner risk decision, not an engineering one.

---

## 3. Exact minimal mechanism

### 3.1 New module (single file, no new service)

`src/vip_fvs/corpus_separation.py` — pure functions, no I/O except the optional sealed-artifact writer, no imports beyond `gate0.canonical_json`, `gate0.contracts.types.record_digest`, `gate0.split.relation_components`, and `vip_fvs.source_adapter.MultiSourceManifest`.

```python
SCHEMA_VERSION = "vip_fvs.corpus_separation.v1"
CORPUS_ROLE_GATE3_PILOT = "GATE3_PILOT"
REQUIRED_EXCLUDED_CORPUS_IDS = ("gate0-eval", "gate0-dev")
TRANSFORM_EQUIVALENCE_NOT_OBSERVED = "NOT_OBSERVED"

class CorpusSeparationError(ValueError):
    code: str  # one of the refusal codes in §3.2

@dataclass(frozen=True)
class Gate0CorpusDigestSet:
    """Materialized from an existing persisted Gate-0 provenance projection."""
    corpus_id: str
    manifest_digest: str                      # MultiSourceManifest.manifest_digest
    source_sha256: frozenset[str]             # entry.source_sha256, all entries
    revision_ids: frozenset[str]              # entry.revision_id
    relation_edges: tuple[tuple[str, str], ...]   # from inventory relation_ids
    held_out_label_versions: frozenset[str]   # gate0.labels label_version digests

def build_gate0_corpus_digest_set(
    *,
    corpus_id: str,
    manifest: MultiSourceManifest,
    relation_edges: Iterable[tuple[str, str]] = (),
    held_out_label_versions: Iterable[str] = (),
) -> Gate0CorpusDigestSet
    # raises CORPUS_SEPARATION_DECLARATION_INVALID on blank corpus_id /
    # non-lowercase-64-hex manifest_digest / non-frozenset-able input.

def require_corpus_separation(
    *,
    candidate_source_sha256: str,
    candidate_revision_id: str | None,
    candidate_relation_ids: Iterable[str] = (),
    gate0: Gate0CorpusDigestSet | None,
    declaration: Mapping[str, Any],
    required_real: bool = True,
) -> dict[str, Any]
    # returns the sealed attestation record (§3.3), or raises CorpusSeparationError.
```

`build_gate0_corpus_digest_set` performs **no new identity work**: it reads `MultiSourceManifest.entries[*].source_sha256` / `.revision_id` and the manifest's own `manifest_digest`. Grouping reuses `gate0.split.relation_components` (`src/gate0/split.py:10`) so "same-session / transformed / partial-copy siblings" stay one group, matching `GATE_0_EXPERIMENT_CONTRACT.md:31-32`.

### 3.2 Refusal codes (six, all fail-closed)

| Code | Exact condition |
|---|---|
| `CORPUS_SEPARATION_ATTESTATION_REQUIRED` | `required_real=True` and `gate0 is None` (no Gate-0 digest set supplied for a REAL/prepare path). Prevents "no registry → silently pass". |
| `CORPUS_SEPARATION_DIGEST_COLLISION` | `candidate_source_sha256 in gate0.source_sha256` (exact-byte reuse of a Gate-0 evaluation or development revision). |
| `CORPUS_SEPARATION_GROUP_COLLISION` | bytes differ but the candidate's relation component intersects a Gate-0 component (same-session / transformed / partial copy). |
| `CORPUS_SEPARATION_DECLARATION_INVALID` | `declaration["corpus_role"] != "GATE3_PILOT"`, blank `corpus_id`, or `set(REQUIRED_EXCLUDED_CORPUS_IDS) - set(declaration["excluded_corpus_ids"])` non-empty. |
| `CORPUS_SEPARATION_LABEL_VERSION_UNBOUND` | a supplied `held_out_label_versions` entry is not covered by `declaration["excluded_label_versions"]` — judgment separation cannot be demonstrated, so it is refused rather than assumed. |
| `CORPUS_SEPARATION_ATTESTATION_DIGEST_MISMATCH` | on re-verification, re-hashing the canonical body minus `no_reuse_attestation_digest` does not reproduce the stored value (mirrors `PILOT_AUTHORIZATION_RECORD_DIGEST_MISMATCH`, `pilot_authorization.py:123-242`). |

Ordering (matches the established "non-content predicates first, content last" discipline of `require_pilot_authorization`, `pilot_authorization.py:222-238`): 1 → 4 → 5 → 2 → 3. `DIGEST_COLLISION` and `GROUP_COLLISION` are the only content-derived refusals.

### 3.3 Evidence artifact shape (a file, not a database)

One canonical-JSON file written beside the pilot outputs under the already-authorized `output_root`:

```
<output_root>/corpus-separation.json
```

Closed key set (`additionalProperties: false`):

```json
{
  "schema_version": "vip_fvs.corpus_separation.v1",
  "corpus_id": "gate3-pilot-<owner>-v1",
  "corpus_role": "GATE3_PILOT",
  "excluded_corpus_ids": ["gate0-eval", "gate0-dev"],
  "excluded_label_versions": ["<64-hex>"],
  "gate0_corpus_id": "gate0-eval+gate0-dev",
  "gate0_manifest_digest": "<64-hex>",
  "gate0_source_sha256_count": 0,
  "gate0_revision_count": 0,
  "candidate_source_sha256": "<64-hex>",
  "candidate_revision_id": "<opaque or null>",
  "digest_intersection": [],
  "group_intersection": [],
  "transform_equivalence": "NOT_OBSERVED",
  "transform_equivalence_not_observed_reason": "digest-set disjointness establishes byte inequality only; no transcode/content-equivalence observation is performed",
  "judgment_separation_basis": "declared_exclusion_only",
  "checked_at": "<ISO-8601 Z>",
  "no_reuse_attestation_digest": "<64-hex>"
}
```

`gate0_source_sha256_count`/`gate0_revision_count` are observation counts, not claims of coverage. `no_reuse_attestation_digest` = SHA-256 over canonical JSON of the body **minus** that key — the same self-digest convention as `SourceSnapshotStore._manifest_bytes` (`src/vip_fvs/source_snapshot.py:318-322`) and `record_digest` (`src/gate0/split.py:51`). This is the `no_reuse_attestation_digest` the pilot spec §4.3 (`:225-226`) already names — so the artifact is what the spec asked for, not a new concept.

### 3.4 Hook sites (exact)

1. `src/vip_fvs/coordinator.py:93-108` — inside `require_index_local_authorization`, as the statement immediately after `require_pilot_authorization(...)` (`:105-108`). Covers both `index_local_source` (`:138`) and the prepare/service path (`:603-611`), and runs **before** `SourceSnapshotStore.capture` at `:151-156` / `:623-626`.
2. `src/vip_fvs/cli.py:718-744` — immediately after `require_prepare_authorization(...)` (`:718`) and before `snapshot_store.capture(...)` (`:733`).
3. Record the resulting digest in the existing `source_identity` mapping of `build_pilot_report` (`src/vip_fvs/pilot_report.py:93`, `identity.source`) — no report schema change, because `source_identity` is already a free mapping.

No change to `_FIELDS` / `_PREPARE_FIELDS` (`src/vip_fvs/pilot_authorization.py:22-42`); the declaration rides in the existing free-form `purpose` field (`:25`) and in the sealed attestation, per pilot spec §4.3.

---

## 4. TDD test list

New file only: `tests/vip_fvs/unit/test_corpus_separation.py`. Every test is synthetic — no real media, no network, no provider call.

1. `test_digest_set_materializes_from_multi_source_manifest` — build from a synthetic `MultiSourceManifest` with 3 entries; assert `source_sha256`/`revision_ids` frozensets equal the entry values, `manifest_digest` is preserved, and rebuild is byte-deterministic.
2. `test_digest_set_groups_same_session_relations` — supply edges; assert `relation_components` output matches `gate0.split.relation_components` ordering (`src/gate0/split.py:10-26`) and that two revisions land in one component.
3. `test_byte_identical_pilot_source_is_refused` → `CORPUS_SEPARATION_DIGEST_COLLISION`, raised with the offending digest in the message.
4. `test_transformed_sibling_in_same_group_is_refused` — candidate digest differs, shares a relation component → `CORPUS_SEPARATION_GROUP_COLLISION`.
5. `test_disjoint_source_passes_and_emits_attestation` — returns a dict with all 18 keys, `no_reuse_attestation_digest` matching `[0-9a-f]{64}`, and `transform_equivalence == "NOT_OBSERVED"`.
6. `test_attestation_digest_is_deterministic_and_seals_body` — same inputs → identical digest; mutating `checked_at` changes the digest; re-verification against a tampered body raises `CORPUS_SEPARATION_ATTESTATION_DIGEST_MISMATCH`.
7. `test_missing_gate0_set_for_real_path_is_refused` → `CORPUS_SEPARATION_ATTESTATION_REQUIRED`; and `required_real=False` (synthetic path) returns an attestation with `judgment_separation_basis == "NOT_OBSERVED"` — synthetic runs are not blocked.
8. `test_declaration_requires_role_and_excluded_corpora` — parametrized over wrong role, blank id, and each missing member of `("gate0-eval", "gate0-dev")` → `CORPUS_SEPARATION_DECLARATION_INVALID`.
9. `test_unbound_held_out_label_version_is_refused` → `CORPUS_SEPARATION_LABEL_VERSION_UNBOUND`.
10. `test_separation_runs_before_source_snapshot_capture` — coordinator-level spy test: with a colliding digest, `SourceSnapshotStore.capture` is never entered (assert the store/capture seam not called) and no snapshot root is created; with a disjoint digest, capture proceeds.

RED-then-GREEN discipline: tests 1-9 are pure-function tests and must be written and observed failing before the module exists; test 10 needs the hook and is written after the pure core is GREEN.

---

## 5. Explicit non-goals

The proposal **does not** and must not introduce:

- a global corpus database, registry service, index, or SQL store — the artifact is one sealed JSON file beside the pilot outputs;
- a permission framework, ACL, RBAC, or identity system — every identity used (`source_sha256`, `revision_id`, `content_id`, `relation_ids`, `manifest_digest`) already exists in `source_adapter.py`/`source_snapshot.py`/`gate0.inventory`;
- a new authorization envelope field or a change to `_FIELDS`/`_PREPARE_FIELDS` (`pilot_authorization.py:22-42`), or a new `source_snapshot.v1.json`-class schema;
- any Gate-0 label, event-catalog, `split_manifest`, or held-out label-version mutation — Gate-0 artifacts remain read-only inputs, and `ranked_candidates.jsonl`/`metrics.json`/`gate_decision.md` are never pilot inputs (pilot spec `:225-226`);
- duplicate implementation of transitive grouping — `gate0.split.relation_components` is imported, not copied;
- content-similarity, perceptual-hash, transcode detection, or video comprehension — the check is set arithmetic over digests;
- deletion, rewriting, canonicalization, demotion, exclusion, or scheduler-skipping of any media (AGENTS.md rule 8) — refusal stops the pilot run, never the source;
- enforcement at model load, provider egress, render, or export; and nothing that would authorize a real pilot, real media, protected/archive access, or any gate promotion.

---

## 6. Residual risk / `NOT_OBSERVED`

**G-1 (load-bearing, cannot be closed by this mechanism).** If a Gate-3 pilot source is a **byte-different transcode/re-wrap of a Gate-0 held-out source**, then `source_sha256` differs and — unless the owner also supplies a relation edge — it lands in its own `relation_components` group. Digest-set disjointness then **passes while semantic/label reuse exists**. This is a genuine hole, not a tuning issue.

The proposal handles it by refusing to claim separation:

- `transform_equivalence` is a required artifact key with the fixed literal `"NOT_OBSERVED"`, with `transform_equivalence_not_observed_reason` stating that *"digest-set disjointness establishes byte inequality only"* (consistent with `CANONICAL_CONTRACTS.md:28`: content identity *"Establishes byte equality only"*).
- The owner supplies `transcode_equivalence_claims` (free-form declarations of pilot sources derived from a Gate-0 source) inside the pilot declaration; each claim is checked as a *group edge* and then refuses via `CORPUS_SEPARATION_GROUP_COLLISION`. **Absence of a claim is never read as absence of derivation** — a missing claim yields `NOT_OBSERVED`, not "separated".
- The same `NOT_OBSERVED` string is passed to `build_pilot_report(not_observed=...)` (`src/vip_fvs/pilot_report.py:93`, rendered under `"NOT_OBSERVED"` at `:110`), so the pilot report and the attestation agree, and `NOT_OBSERVED` stays an availability/status condition rather than an evidence class (AGENTS.md rule 6).
- Wording constraint for any later implementation: the artifact must never be described as proving "no contamination", only as proving *"no exact-byte or declared-group reuse, transcode equivalence NOT_OBSERVED"*.

**G-2.** Narrative/session reuse that is neither byte-equal nor owner-declared (same performance, different capture) is likewise `NOT_OBSERVED`. Digest arithmetic cannot see it.

**G-3.** `corpus_role: "GATE3_PILOT"` and `excluded_corpus_ids` are **self-asserted** by the owner declaration. With no new identity system allowed, there is no cryptographic proof that a pilot source is not also in a Gate-0 corpus the pipeline was not shown. The `gate0_source_sha256_count` field makes the *checked* extent explicit so the attestation cannot be over-read.

**G-4.** Judgment separation is enforced only by declaration exclusion (`judgment_separation_basis: "declared_exclusion_only"`). No code prevents a human grader from later merging pilot decisions into the Gate-0 event catalog; that stays a process/owner control.

---

## 7. Owner approval items

| # | Item | Recommendation |
|---|---|---|
| A-1 | Approve `src/vip_fvs/corpus_separation.py` + `tests/vip_fvs/unit/test_corpus_separation.py` under this design (no schema change; artifact under existing `output_root`). | Approve as scoped. |
| A-2 | Designate the authoritative Gate-0 digest-set source: `MultiSourceManifest` persisted by `save_multi_source_manifest` (`source_adapter.py:240`) vs `InventoryPayload` rebuilt via `build_inventory` (`gate0/inventory.py:75`). | Prefer the persisted `MultiSourceManifest` — it already seals `manifest_digest`. |
| A-3 | Fix the corpus id literals `gate0-eval`, `gate0-dev` and the "every later Gate-0 label version" binding source (held-out label-version digests). | Approve the two literals; label versions read as `excluded_label_versions`. |
| A-4 | Decide fail-closed posture: does a REAL Gate-3 pilot run **block** (`CORPUS_SEPARATION_ATTESTATION_REQUIRED`) when no Gate-0 digest set exists? | Recommend **yes** — otherwise the control is advisory and equals no control. |
| A-5 | Accept residual risk G-1 (transcode) as `NOT_OBSERVED`, or require owner `transcode_equivalence_claims` before any real pilot. | Recommend: require the declaration, accept `NOT_OBSERVED` for undeclared transcodes. |
| A-6 | Decide whether `corpus_id`/`corpus_role`/`no_reuse_attestation_digest` should ever join `_PREPARE_FIELDS` (`pilot_authorization.py:36-42`). | Recommend **no** for now — the sealed attestation carries them; avoids an envelope-schema change and a new erratum. |

**No code change is authorized by an existing approved contract.** Until A-1..A-4 are recorded, the correct status of G3.2.1's second subitem remains **OPEN / `NOT_OBSERVED`**, and the Gate-3 pilot remains blocked on corpus separation.
