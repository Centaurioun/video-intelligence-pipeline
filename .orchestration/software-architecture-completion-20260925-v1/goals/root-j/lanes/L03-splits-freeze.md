# L03 splits-freeze
BASE_SHA=187baad58939c7cfc961c31958d11f5dfd34f263
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=6
## FALSIFIED_HYPOTHESES

Attack surface: `src/gate1/splits.py`, `schemas/gate1/source_split.v1.json`,
`tests/gate1/unit/test_splits.py`, plus the split consumer `src/gate1/verify.py:_verify_split`.
Baseline at `BASE_SHA` (pristine export, see below):
`cd /tmp/l03-base && PYTHONPATH=/tmp/l03-base/src:/tmp/l03-base/experiments .venv-gate1/bin/python -m pytest
tests/gate1 -q` -> **269 passed**
(read-only lane; no in-repo source file touched except this memo).

**Provenance / methodology note.** The shared worktree is being mutated concurrently by other lanes
(`src/gate1/verify.py`, `tests/gate1/unit/test_framework_verifier.py`, `tests/gate1/integration/test_synthetic_roundtrip.py`
were dirty/`git status`-inconsistent while this lane ran), so every claim below was re-run against a pristine
export of the base commit: `git archive 187baad58939c7cfc961c31958d11f5dfd34f263 | tar -x -C /tmp/l03-base`
(verified byte-identical to `git show <BASE_SHA>:<path>` for `src/gate1/verify.py`, `src/gate1/splits.py`,
`tests/gate1/unit/test_splits.py`, `schemas/gate1/source_split.v1.json`), executed with
`PYTHONPATH=/tmp/l03-base/src`. **All `FILE=<path:line>` references below are relative to the BASE_SHA blobs**
(the concurrent edit, later committed, shifts `_verify_split` in the live worktree from line 179 to line 192).
The findings are therefore independent of any concurrent repair, and none of the concurrent edits addresses
D1/D2 (they add closed-shape checks for `frozen_population`/`unit_dispositions`).
The consolidated probe was additionally re-run at the worktree HEAD observed during this lane
(`64d7c9f8`, two commits after `BASE_SHA`, where `_verify_split` is unchanged and now sits at line 192):
**all 15 checks still reproduce**, so every confirmed defect below is live at that HEAD as well.
The concurrent commits also changed the `tests/gate1` collected count (269 at `BASE_SHA` -> 286 at `64d7c9f8`).

Consolidated reproducer for every claim below:
`PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/l03_adversarial_probe.py` (15 checks, all REPRODUCED),
or pinned to the base commit: `cd /tmp/l03-base && PYTHONPATH=/tmp/l03-base/src .venv-gate1/bin/python
/tmp/l03-base/l03_adversarial_probe.py`.
Supporting probes: `/tmp/l03_probe1_freeze.py`, `/tmp/l03_probe2_relations.py`, `/tmp/l03_probe3_artifact.py`,
`/tmp/l03_probe3b_artifact.py`, `/tmp/l03_probe4_forged.py`, `/tmp/l03_probe5b_efficacy.py`, `/tmp/l03_probe6_mut.py`.

The four historical Gate-1 Task-4 findings were re-attacked and are **actually fixed at the module level**;
two of them are only half-fixed at the artifact boundary (D1/D2).

- **H1 (historical: freeze oracle cannot observe membership changes) — FALSIFIED, fixed in-process.**
  With the split supplied, add / remove / reallocate / `revision_id` churn / duplicate occurrence all raise
  `FROZEN_SPLIT_CHANGED` (probe1 membership matrix). Residual is integration only (D1).
- **H2 (historical: `EXACT_BYTES` honored with `byte_identity=None` or two different digests) — FALSIFIED, fixed.**
  All variants now raise `CONTRADICTORY_SOURCE_EVIDENCE`: both endpoints `None`; one endpoint `None`;
  different digests; same digest + different `byte_count`; `EXACT_BYTES` with `evidence_class != MEASURED`
  raises `UNKNOWN_SOURCE_EVIDENCE` (probe2). The historical cross-split-honored-with-`None` case is closed.
- **H3 (historical: schema did not model relations, so `relations_digest` had no defined preimage) — FALSIFIED for
  modelling, CONFIRMED for enforcement.** `schemas/gate1/source_split.v1.json:45-73` is a closed relation object and
  its property set equals `_relation_projection` (`:77-92`). But nothing in the repository ever recomputes or
  even pattern-checks the digest (D1) — the preimage exists on paper and is unenforced in code.
- **H4 (historical: the plan's essential oracle "frozen membership unchanged" absent) — PARTIALLY FALSIFIED.**
  `validate_frozen_split_unchanged` (`:240-256`) and `frozen_split_digest` (`:137-139`) now exist and detect
  post-freeze membership/edge mutation **when called**, but they have **no production caller**
  (`grep -rn "frozen_split_digest\|validate_frozen_split_unchanged" src/ scripts/ experiments/` -> only the
  definitions in `splits.py`). The persisted artifact carries no membership digest at all. Residual = D1.
- **H5 (relations-only freeze comparison silently certifies) — FALSIFIED, fixed.** `split=None` raises
  `FROZEN_SPLIT_MEMBERSHIP_UNBOUND` (`:253-254`); malformed/uppercase/empty digests raise `FROZEN_SPLIT_CHANGED`.
- **H6 (empty / single-record / duplicate-id splits accepted) — FALSIFIED.** `INVALID_SPLIT_MEMBERSHIP` for
  empty records, one record, two records in one split, and repeated `occurrence_id` (probe1/probe2); identical at
  the artifact boundary (probe3b).
- **H7 (duplicate occurrence in both splits must be `SOURCE_SPLIT_OVERLAP`) — NOT A DEFECT as stated.**
  A typed duplicate id is rejected, but with `INVALID_SPLIT_MEMBERSHIP` ("occurrence membership must be unique"),
  not `SOURCE_SPLIT_OVERLAP`; `tests/gate1/unit/test_splits.py:216-217` pins that code. Both are closed typed
  rejections, so I do not count it. (The untyped variant of this bypass is D5.)
- **H8 (bare `MATCHED` crossing the split should be rejected) — NOT A DEFECT.** Approved plan line 143/246:
  "`MATCHED` relations create graph edges only when the preregistration names that exact relation class and its
  evidence/threshold rule." A bare `MATCHED` is deliberately not an edge; it *is* bound by the freeze digest
  (D1b-equivalent: adding it changes `frozen_split_digest`), so post-freeze discovery still invalidates.
- **H9 (`revision_id` shared by two occurrences with different bytes is contradictory) — NOT A DEFECT as validation.**
  `revision_id` is an opaque per-record label; byte identification is the record's own
  `(algorithm, digest, byte_count)` triple, and the module's own test at `:44-56` pins that IDs imply nothing about
  bytes. The residual freeze-projection weakness is D4.
- **H10 (schema is weaker than the code: `declaration.threshold`/`review_rule` may be `null`) — NOT A DEFECT.**
  The schema is a structural contract; `_is_declared_leakage` (`:150-161`) enforces the semantic preregistration
  constraints on top. No leak reachable through the divergence.
- **H11 (`relations_digest` equal to `SourceRelation.relations_digest(relations)` proven by the schema test) —
  FALSIFIED.** The schema test (`tests/gate1/unit/test_splits.py:184-197`) only compares property *names*; mutating
  `SourceRelation.relations_digest` to a constant leaves 16/16 split tests green (probe6). See TEST_EFFICACY T2.

## CONFIRMED_DEFECTS

### L03-D1 | SEVERITY=CRITICAL | FILE=src/gate1/verify.py:179-202
- **INVARIANT_AT_RISK** — The persisted frozen source split must be self-consistent and its frozen relation
  inventory/membership must be bound before a run is certified. `source_split.v1` declares
  `relations_digest` (`schemas/gate1/source_split.v1.json:7,19`) and the approved plan requires the verifier to
  "validate schema/version, canonical bytes, digests/refs, ... split" (implementation plan Task 10 Step 3).
  Today `_verify_split` only builds `SourceRecord`/`SourceRelation` objects and calls `validate_split`; it never
  recomputes `relations_digest`, never pattern-checks it, never compares membership to any frozen baseline, and
  never invokes the freeze oracle. `relations_digest` is write-only (produced at `src/gate1/control.py:188`) and
  has no consumer anywhere in `src/`, `scripts/`, or `experiments/`.
- **REPRODUCTION** — `PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/l03_adversarial_probe.py`
  (checks `D1a`, `D1b`, `D1c`); minimal form for D1b: take a verified synthetic run
  (`gate1.control.run_synthetic`, spec from `tests/gate1/integration/test_synthetic_roundtrip.py:17-34`), replace
  `source_split.json` `relations` with a new relation, keep the original `relations_digest`, re-seal the
  `source_split.json` entry in `artifact_manifest.json`, then `gate1.verify.verify_run(root)`.
- **OBSERVED** — `verify_run` returns a `VerifiedRun` for all three forged roots:
  `relations_digest="not-a-schema-valid-digest"` -> ACCEPTED; post-freeze `DISJOINT` relation added while the
  original digest is retained -> ACCEPTED; an extra `members` entry (`source-c`, DEVELOPMENT) added -> ACCEPTED.
  The same mutated state is rejected by the module contract when it is actually called:
  `validate_split(...)` -> `SOURCE_SPLIT_OVERLAP`, `validate_frozen_split_unchanged(prior, relations, mutated)` ->
  `FROZEN_SPLIT_CHANGED` (probe4).
- **EXPECTED** — A `source_split.json` whose `relations_digest` does not equal the shipped function over its own
  schema-modelled relations (or is not `^[0-9a-f]{64}$`), or whose membership differs from the frozen version, must
  fail closed with a typed `Gate1Error` (`FROZEN_SPLIT_CHANGED` / `UNSUPPORTED_SCHEMA_VERSION` / a relation-digest
  mismatch code).
- **SUGGESTED_BOUNDED_FIX** — In `_verify_split` (verify.py:179-202): (1) require `relations_digest` to match
  `^[0-9a-f]{64}$` and equal `SourceRelation.relations_digest(tuple(parsed_relations))` computed over the
  **declaration-preserving** projection, else `_fail("FROZEN_SPLIT_CHANGED", ...)`; (2) add a persisted membership
  binding (e.g. `members_digest`/`frozen_split_digest`) and call `validate_frozen_split_unchanged` against it,
  mirroring the existing `frozen_population.json` digest recomputation at verify.py:205-216. Keep the fix inside
  `src/gate1/**`; add a verifier regression that re-derives every digest after mutating the split.

### L03-D2 | SEVERITY=CRITICAL | FILE=src/gate1/verify.py:198
- **INVARIANT_AT_RISK** — A pre-registered relation that connects DEVELOPMENT and EVALUATION is a leakage
  constraint and must invalidate the split (plan line 31/143/246; `splits.py:233-237` implements exactly this for
  the in-memory model). At the artifact boundary the constraint is unreachable because `_verify_split` hard-codes
  `declaration=None` when reconstructing every persisted relation: the persisted preregistration is silently
  dropped, so a declared `MATCHED` edge is indistinguishable from a bare, deliberately non-constraining one.
- **REPRODUCTION** — `PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/l03_probe4_forged.py`, or check `D2`
  of `/tmp/l03_adversarial_probe.py`. Persist this schema-valid relation between the two split members, with a
  `relations_digest` recomputed by the shipped function so the artifact is fully self-consistent, plus one extra
  DEVELOPMENT member:
  `{"left":"source-a","right":"source-b","relation_class":"MATCHED","evidence_class":"MATCHED",
    "threshold":0.9,"review_rule":"dual-review","declaration":{"relation_class":"MATCHED",
    "evidence_class":"MATCHED","threshold":0.9,"review_rule":"dual-review"}}`
- **OBSERVED** — `verify_run(forged_root)` -> **ACCEPTED** (verified run; `relations_digest` matches the persisted
  inventory). Counterfactual on the identical records/relation with the declaration preserved:
  `validate_split(...)` -> `SOURCE_SPLIT_OVERLAP` ("preregistered MATCHED edge crosses split").
- **EXPECTED** — `SOURCE_SPLIT_OVERLAP` (or an equivalent typed relation/leakage rejection) at the artifact
  boundary; at minimum the persisted `declaration` must be parsed and honoured, not discarded.
- **SUGGESTED_BOUNDED_FIX** — In `_verify_split`, parse `raw["declaration"]` into `RelationDeclaration`
  (validating its closed shape against `#/$defs/relation.declaration`) instead of passing `None`, so
  `_is_declared_leakage` and the cross-split loop at `splits.py:233-237` see the preregistration. Add a verifier
  regression that persists a declared cross-boundary `MATCHED` relation and expects `SOURCE_SPLIT_OVERLAP`.

### L03-D3 | SEVERITY=IMPORTANT | FILE=src/gate1/splits.py:198-206
- **INVARIANT_AT_RISK** — Plan line 246: "Refuse unknown or conflicting evidence for a claim of disjointness."
  A `DISJOINT` relation carrying a preregistration whose class/evidence/threshold/review rule name a *leakage*
  class is directly self-contradictory evidence for a disjointness claim. `validate_split` short-circuits on
  `relation_class == "DISJOINT"` (`:198`) and never calls `_is_declared_leakage` (`:142-162`), which is the only
  place declaration/relation agreement is enforced. `EXACT_BYTES` short-circuits the same way (`:145-146`).
- **REPRODUCTION** — `PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/l03_adversarial_probe.py` (checks
  `D3`, `D3b`): `validate_split(FrozenSplit((DEV a, EVAL b)),
  (SourceRelation(a, b, "DISJOINT", "MEASURED", 0.9, "dual-review",
                   RelationDeclaration("MATCHED", "MATCHED", 0.9, "dual-review")),))`
  and the same document persisted and re-sealed in a run.
- **OBSERVED** — `NO-RAISE` for the module call; `verify_run` **ACCEPTED** for the persisted artifact. A malformed
  declaration on a `DISJOINT` relation (`threshold=None`, `review_rule=None`) is likewise accepted. The analogous
  mismatch on a `MATCHED` relation raises `INVALID_SOURCE_RELATION` (`:150-161`), so enforcement is asymmetric.
- **EXPECTED** — `CONTRADICTORY_SOURCE_EVIDENCE` (or `INVALID_SOURCE_RELATION`) whenever a relation's own
  preregistration names a different relation class/evidence/threshold/review rule, for **every** relation class.
- **SUGGESTED_BOUNDED_FIX** — Run the declaration/relation agreement check (`_is_declared_leakage`'s comparison
  block, or a small extracted `_validate_declaration_agreement(relation)`) for all relations before the
  class dispatch at `:198`, including `DISJOINT` and `EXACT_BYTES`; keep the class-specific edge/overlap logic
  unchanged. Add a `DISJOINT`+leakage-declaration regression test.

### L03-D4 | SEVERITY=IMPORTANT | FILE=src/gate1/splits.py:125-139
- **INVARIANT_AT_RISK** — The freeze oracle's own contract is "Reject any changed, added, removed, or reclassified
  membership or edge evidence" (`:245-250`) over the "complete frozen state" (`:126`). `frozen_split_state`
  projects a member as only `{occurrence_id, revision_id, split}` (`:128-131`), so a source record's
  `byte_identity`, `custody`, `canonicality`, and within-split `leakage_groups` are outside the digest. Lane
  mission item "SOURCE IDENTITY: ... same revision with different bytes ... identity is preserved and not
  collapsed" therefore fails: two distinct byte states of the same revision produce the **same** freeze digest.
  Impact is bounded to freeze-integrity (a leak-creating byte change still flips the cross-split
  `qualifying_edges` and is caught; changes that do not connect the splits are invisible).
- **REPRODUCTION** — `PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/l03_adversarial_probe.py` (check
  `D4`) or `/tmp/l03_probe1_freeze.py` ("EVIDENCE same revision_id, different bytes, post-freeze").
  Freeze `{a(DEVELOPMENT, rev=R, byte=None), b(EVALUATION, rev=R, byte=None)}`; re-digest `a` to
  `ByteIdentity("SHA-256","9"*64,7)` with `revision_id` unchanged; call `validate_frozen_split_unchanged`.
- **OBSERVED** — `NO-RAISE`; `frozen_split_digest(churned, ()) == frozen_split_digest(frozen, ())` -> `True`.
  The same holds for a byte-identity swap across the boundary whose edge multiset is unchanged, and for
  `custody`/`canonicality` churn. Changing the source record's `revision_id` *does* invalidate.
- **EXPECTED** — Any member-level evidence change (at minimum `byte_identity` and `leakage_groups`, and the
  independent `custody`/`canonicality` properties the module already validates) must change the frozen digest and
  raise `FROZEN_SPLIT_CHANGED`.
- **SUGGESTED_BOUNDED_FIX** — Extend the member projection in `frozen_split_state` to the full closed record
  (`occurrence_id`, `revision_id`, `split`, `byte_identity` triple or `None`, sorted `leakage_groups`, `custody`,
  `canonicality`) and keep `qualifying_edges` as the derived cross-boundary evidence. Add a regression asserting
  that same-revision byte churn invalidates the frozen version.

### L03-D5 | SEVERITY=MINOR | FILE=src/gate1/splits.py:17-35
- **INVARIANT_AT_RISK** — No source occurrence may appear in both splits (`SOURCE_SPLIT_OVERLAP`,
  `:221-231`), and duplicate membership must be rejected (`:169-172`). `SourceRecord.__post_init__` validates
  `split`, `custody`, `canonicality`, and duplicate leakage groups but **never validates the identity field types**,
  although `types.py` documents "validated opaque identifiers". Duplicate detection is keyed on the raw Python
  value, so a `str`/`int`/foreign-`OpaqueId` id and the corresponding `SourceOccurrenceId` become two distinct
  dictionary keys and the uniqueness check misses the collision.
- **REPRODUCTION** — `PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/l03_adversarial_probe.py` (check
  `D5`) or `/tmp/l03_probe2_relations.py` "type confusion" block:
  `validate_split(FrozenSplit((SourceRecord("a", rev, None, (), "DEVELOPMENT"),
                               SourceRecord(SourceOccurrenceId("a"), rev, None, (), "EVALUATION"))), ())`.
- **OBSERVED** — `NO-RAISE`: occurrence `a` is present in DEVELOPMENT and EVALUATION and the split is accepted.
  `SourceRecord(7, ...)` (int id) is likewise accepted, as is a `SourceRelation("a", SourceOccurrenceId("a"), ...)`
  against the mixed records. The mixed state's `frozen_split_digest` is byte-identical to the digest of the
  typed duplicate-membership state that `validate_split` rejects -> distinct membership states share one digest.
- **EXPECTED** — `INVALID_SOURCE_RECORD`/`INVALID_SPLIT_MEMBERSHIP` (typed) whenever `occurrence_id` is not a
  `SourceOccurrenceId` or `revision_id` is not a `SourceRevisionId`, so the duplicate/overlap checks cannot be
  bypassed by value/type mismatch.
- **SUGGESTED_BOUNDED_FIX** — In `SourceRecord.__post_init__`, require `isinstance(self.occurrence_id,
  SourceOccurrenceId)` and `isinstance(self.revision_id, SourceRevisionId)` (and `ByteIdentity`/`LeakageGroupId`
  for the other fields); same check for `SourceRelation.left/right`. Add a regression for the mixed-type id pair.
  (Not reachable from a persisted artifact today because `_verify_split` always constructs typed ids.)

### L03-D6 | SEVERITY=MINOR | FILE=src/gate1/verify.py:179-202 (schema: schemas/gate1/source_split.v1.json:22-73)
- **INVARIANT_AT_RISK** — The lane requirement "malformed/extra/unknown fields in split records and relations ->
  typed rejection". `source_split.v1.json` declares `additionalProperties: false` and a full `required` list for
  `member` and `relation`, but no Gate-1 runtime code performs JSON-Schema validation (`.venv-gate1` has no
  `jsonschema`; nothing in `src/` or `scripts/` validates these schemas, unlike the hand-rolled closed-schema
  validator for Gate-0 config at `src/gate0/config.py:54-90`). `_verify_split` uses `member[...]`,
  `raw[...]` and `.get(...)` defaults ad hoc, so closed-ness is neither enforced nor rejected in a typed way.
- **REPRODUCTION** — `PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/l03_adversarial_probe.py`
  (checks `D6a`, `D6b`, `D6c`) or `/tmp/l03_probe3b_artifact.py`.
- **OBSERVED** — (a) an undeclared member key `"undeclared_field": "x"` -> `verify_run` **ACCEPTED**;
  (b) removing the schema-required `revision_id` -> raw `KeyError: 'revision_id'` (not a `Gate1Error`);
  (c) `"leakage_groups": "g1"` (a string, schema requires an array) -> **ACCEPTED** (iterated per character);
  (d) missing `byte_identity`/`custody`/`canonicality` -> silently defaulted and **ACCEPTED**;
  (e) `relations` as an object/string, or a relation missing `evidence_class`, -> raw `TypeError`/`KeyError`.
  Only genuinely invalid *values* are typed (`INVALID_SOURCE_RECORD`, `INVALID_SPLIT_MEMBERSHIP`).
- **EXPECTED** — Every schema violation is rejected with a typed `Gate1Error` (`INVALID_SOURCE_RECORD` /
  `INVALID_SOURCE_RELATION` / `INVALID_SPLIT_MEMBERSHIP` / `INVALID_ARTIFACT_PAYLOAD`), and no malformed-shape
  input can escape as `KeyError`/`TypeError`.
- **SUGGESTED_BOUNDED_FIX** — Validate the persisted split document against the shipped
  `source_split.v1.json` before projection (a small closed-schema walker in the style of
  `src/gate0/config.py:_validate_schema`, or add `required`/`additionalProperties` checks inline in
  `_verify_split`), and wrap member/relation reads so shape errors surface as typed `Gate1Error`s.

## TEST_EFFICACY_FINDINGS

- **T1 (persists the historical vacuous-MATCHED flag) — duplicate test name shadows the only meaningful
  MATCHED test.** `tests/gate1/unit/test_splits.py` contains **17** `def test_` functions but pytest collects
  **16** items: `test_matched_without_preregistered_edge_does_not_merge_sources` is defined twice
  (`:65-74` and `:82-84`) and the second definition wins, so the first body is dead code. The dead body held the
  only before/after membership assertions (`:71-74`); the live body has **zero assertions** — it only calls
  `validate_split(..., (relation,))` and relies on not raising. Evidence: `pytest --collect-only -q` -> 16 items;
  `grep -c "^def test_"` -> 17; the live body passes unchanged with `validate_split` replaced by a no-op
  (probe5b). Fix: delete the duplicate, keep one test that asserts the frozen `source_ids` and `records` are
  unchanged (with a real pre-image, not a self-comparison).
- **T2 — the "schema-defined relations_digest preimage" test does not test the preimage.**
  `test_source_split_schema_exposes_the_relation_digest_preimage` (`:184-197`) compares only key *names* between
  the schema relation object and `_relation_projection`. Mutating `SourceRelation.relations_digest` to
  `lambda relations: "0"*64` leaves **16/16** split tests green (probe6), i.e. no test detects a broken digest
  preimage. Combined with D1 (no consumer), the digest is unverified end-to-end.
- **T3 — mutation profile of the suite.** With `splits.validate_split := no-op`, 6/16 tests still pass, including
  the live vacuous MATCHED test; with `splits.validate_frozen_split_unchanged := no-op`, 12/16 still pass while the
  five freeze-specific tests correctly fail (so the in-process oracle is genuinely pinned). With
  `_relation_projection` constant, 14/16 pass; with `_is_declared_leakage := lambda r: False`, 12/16 pass.
- **T4 — self-comparing / non-discriminating assertions.** `:72-73` (`frozen.source_ids == membership_before`,
  `frozen.records == records_before`) and `:116`, `:130`, `:231` compare `frozen.source_ids` to a
  `membership_before` bound to that same object immediately before; only the chained literal comparison carries
  information. The plan's verbatim oracle `assert split.source_ids == frozen_membership` cannot detect a
  duplicated member because `FrozenSplit.source_ids` is a `frozenset` (`:72-74`) — use `records`/a multiset.
- **T5 — zero verifier-level coverage for this surface.** `tests/gate1/unit/test_framework_verifier.py:210-226`
  exercises only cross-split equal bytes and `:360-367` only `schema_version` drift. Nothing in `tests/gate1`
  persists a `relations_digest`, a relation declaration, or a post-freeze membership change, so D1/D2/D3(b)/D6
  have no regression coverage; both defects were found only via forged closed runs.

## EVIDENCE

Command / probe / result (`.venv-gate1/bin/python`, no network, read-only on repo; items marked **[base]** were
re-run against the pristine `/tmp/l03-base` export of `BASE_SHA`, so they are immune to concurrent worktree edits):

1. **[base]** `cd /tmp/l03-base && PYTHONPATH=/tmp/l03-base/src:/tmp/l03-base/experiments <venv>/bin/python
   -m pytest tests/gate1 -q` -> `269 passed in 1.01s`. (The live worktree reports 270-286 collected items because
   concurrent lanes added uncommitted tests; the base-commit suite count is 269.)
2. `PYTHONPATH=src:experiments .venv-gate1/bin/python -m pytest tests/gate1/unit/test_splits.py -q` -> `16 passed`
   (17 `def test_` functions; see T1).
3. **[base]** `cd /tmp/l03-base && PYTHONPATH=/tmp/l03-base/src <venv>/bin/python
   /tmp/l03-base/l03_adversarial_probe.py` -> 15/15 REPRODUCED (identical output on `BASE_SHA` and in the live
   worktree):
   `D1a D1b D1c D2 D3 D3b D4 D5 D6a D6b D6c` (defects) and `F1 F2 F3 F4` (falsified hypotheses).
   Key lines:
   - `D1a schema-invalid relations_digest verifies`
   - `D1b post-freeze relation injected, frozen relations_digest retained, verifies`
   - `D1c membership extended after freeze (extra member) verifies`
   - `D2 cross-boundary preregistered MATCHED edge verifies as a valid split (verify=ACCEPTED, validate_split=SOURCE_SPLIT_OVERLAP)`
   - `D3 DISJOINT relation with MATCHED declaration accepted` / `D3b same contradiction verifies in the persisted artifact`
   - `D4 same revision_id with different bytes is certified frozen-unchanged (digest equal=True)`
   - `D5 same occurrence id in both splits accepted when one side is an untyped str (digest collides with duplicate-membership state=True)`
   - `D6a unknown member field accepted` / `D6b missing required member field raises a raw KeyError (observed=RAW_KeyError)` / `D6c leakage_groups given as a string is silently iterated per character`
4. `/tmp/l03_probe1_freeze.py` -> membership mutations all `FROZEN_SPLIT_CHANGED` (add DEV, add EVAL, remove,
   reallocate, revision churn, duplicate occurrence); new cross-boundary `EXACT_BYTES`/`LEAKAGE_GROUP` links and an
   added relation all `FROZEN_SPLIT_CHANGED`; `byte_churn` digest printed identical to `base`.
5. `/tmp/l03_probe2_relations.py` -> `EXACT_BYTES` endpoint-evidence matrix (all `CONTRADICTORY_SOURCE_EVIDENCE` /
   `UNKNOWN_SOURCE_EVIDENCE`); `DISJOINT`+declaration `NO-RAISE`; mixed-type ids `NO-RAISE` while
   `digest(raw,typed) == digest(typed,typed)`.
6. **[base]** `/tmp/l03_probe3_artifact.py` + `/tmp/l03_probe3b_artifact.py` -> artifact mutation matrix (19
   mutations); `VERIFIED-ACCEPTED` for stale/schema-invalid digests, injected relations, extra member, extra
   unknown member key, missing `byte_identity`, string `leakage_groups`, swapped revision ids; raw
   `KeyError`/`TypeError` for `relations` not being a list and for a relation missing `evidence_class`
   (the missing-`revision_id` KeyError is check `D6b` of the consolidated probe).
7. `/tmp/l03_probe4_forged.py` -> self-consistent forged split `[VERIFIED-ACCEPTED]`, with the counterfactuals
   `[SOURCE_SPLIT_OVERLAP] validate_split on the same state: preregistered MATCHED edge crosses split` and
   `[FROZEN_SPLIT_CHANGED] freeze oracle on mutated membership`.
8. `/tmp/l03_probe5b_efficacy.py` -> 16 collected items vs 17 defs; live MATCHED body has no assertions;
   `validate_split := no-op` -> 6/16 pass; `validate_frozen_split_unchanged := no-op` -> 12/16 pass.
9. `/tmp/l03_probe6_mut.py` -> `relations_digest -> constant: 16/16 pass`; `_relation_projection -> constant:
   14/16 pass`; `_is_declared_leakage -> False: 12/16 pass`.
10. Dead-code proof: `grep -rn "relations_digest\|frozen_split_digest\|validate_frozen_split_unchanged" src/
    scripts/ experiments/` -> producer write at `src/gate1/control.py:188`; definitions at `src/gate1/splits.py:63`,
    `:137`, `:240`; **no consumer**. `grep -rn jsonschema requirements/* src scripts tests --include=*.py` -> no
    Gate-1 JSON-Schema validator (only `src/gate0/config.py:54-90` hand-rolled closed-schema walker).
11. Scope: no file under `src/`, `schemas/`, `tests/`, `scripts/`, `config/`, or `docs/` was modified by this
    lane; the only in-repo write is this memo. All probe files live under `/tmp/` and `/tmp/l03-base/`.
12. Concurrent-writer observation (not this lane's work): while running, `git status` fluctuated between clean and
    dirty for `src/gate1/verify.py`, `tests/gate1/unit/test_framework_verifier.py`, and
    `tests/gate1/integration/test_synthetic_roundtrip.py`, and worktree hashes for the latter two diverged from
    `HEAD` faster than `git status` reported them. Those edits were then committed by another lane, moving the
    worktree HEAD `187baad5 -> 6afbbf24 -> 64d7c9f8`; at `64d7c9f8` `src/gate1/verify.py` carries the
    frozen-population/disposition closed-shape checks (`+100/-14` vs `BASE_SHA`) but `_verify_split`'s relation
    parsing (hard-coded `declaration=None`) and the absent `relations_digest` check are untouched, so D1-D6 all
    still reproduce there (re-ran the consolidated probe). The parent should treat the shared worktree as
    contended and re-verify any disposition against the base-export evidence above. `src/gate1/splits.py`,
    `tests/gate1/unit/test_splits.py`, and `schemas/gate1/source_split.v1.json` were byte-identical to `BASE_SHA`
    throughout this lane.
