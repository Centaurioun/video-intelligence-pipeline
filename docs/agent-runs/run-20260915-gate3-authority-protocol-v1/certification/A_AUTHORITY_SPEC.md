# Certifier A — Authority / Specification (sealed)

**Lane:** `cert3/A` · **Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-authority-v1-cert/A`
**Role:** fresh, independent, sealed certifier; not an implementation author.
**Frozen SHA (verified):** `d36765212ecb34e0aa7565998b47969a2253d67e`
**Epoch branch point:** `96b1ba41f52e34fd4c7b6bdafce895cb4703960a`
**Canonical contract blob (verified):** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
**Verdict:** `BLOCKERS` (4 independently reproduced)

Authority read in order: approved design spec (`b974582134f193bdd262edc4f80eadca5bf74d3e`) → approved
implementation plan (`c926195b19edea00171f1824299dbb9d4cbdde02`) → candidate source → candidate tests.

## 0. Sealing disclosure

I did not open any file under `docs/agent-runs/` and did not open any
`docs/gates/gate3/*FREEZE*.md`. Two commands incidentally surfaced such paths **as names only**
(no content was read): `git diff --name-status <base>..HEAD` printed the path of the modified
static checker, and `grep -rln gate3_static_checks` printed four `docs/gates/gate3/*.md` names.
Neither file was opened. The one consequence is recorded in §3 Q13.5 (I could not inspect the
static-check surface, so the §5.4.1 AST guard is reported unverified rather than failed).

## 1. Identity and scope verification

```
$ git rev-parse HEAD
d36765212ecb34e0aa7565998b47969a2253d67e

$ git status --short --branch
## cert3/A

$ git rev-parse HEAD:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b

$ git diff --stat 96b1ba41f52e34fd4c7b6bdafce895cb4703960a..HEAD -- src tests schemas scripts
 65 files changed, 5050 insertions(+), 259 deletions(-)

$ git diff --name-only 96b1ba41f52e34fd4c7b6bdafce895cb4703960a..HEAD | grep -v '^src/\|^tests/\|^schemas/\|^scripts/' | sed 's|/[^/]*$||' | sort | uniq -c
   1 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks
   1 docs/agent-runs/run-20260915-gate3-authority-protocol-v1
  18 docs/agent-runs/run-20260915-gate3-authority-protocol-v1/lanes
   1 docs/agent-runs/run-20260915-gate3-authority-protocol-v1/root/checks
```

Every non-code changed path is under `docs/agent-runs/`. **No artifact under `docs/gate3/` — and no
Gen-1/Gen-2 evidence, receipt or manifest — was modified** (relevant to §3 Q11).

Suite control (recorded **as a control only**, spec §29.3; a green surface is not architectural
evidence — spec §34.11):

```
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -t .
Ran 870 tests in 5.843s
OK (skipped=1, expected failures=2)
```

The candidate added 95 test modules / 870 `def test_` functions (from 73 modules at Gen-2).

## 2. Independent probes (all under `/tmp`, all run from the worktree with `PYTHONPATH=src`)

| Probe | File | Question |
| --- | --- | --- |
| P-A | `/tmp/probe_matched_resolver.py` | Q2 MATCHED origin resolution |
| P-B | `/tmp/probe_obs_coverage.py` | Q6 verifier evidence coverage |
| P-C | `/tmp/probe_carried_coverage.py` | Q7 per-evidence coverage / laundering |
| P-D | `/tmp/probe_historical.py` | Q11 historical fail-closed migration |
| P-E | `/tmp/probe_plan_pin.py` | Q8 pin evidence recomputation |
| P-F | `/tmp/probe_mapping.py` | Q3 mapping/FR-12 + Q14 digest branch |
| P-G | inline (see §3 Q5) | Q5 T8 both domains |
| P-H | inline (see §3 Q4) | Q4 evidence_digest properties |
| P-I | inline (see §3 Q10) | Q10 structural vs real export authority |

Verbatim key output is quoted at each finding below.

## 3. Obligation-by-obligation findings

### Q1 — MEASURED origin: resolution, subject binding, replay (spec §9.1, §6 O-1…O-4, R-4)

**Confirmed.** `is_binding_eligible` (`src/gate3/refinement.py:353-364`) composes
`is_structurally_eligible` with `_byte_authority_covers`, which re-measures the named bytes and
compares type-aware: `source_bytes_sha256` (`:300-301`), `stream_index` (`:302-306`), the retained
`pts_ticks` enumeration (`:308`), `media_timescale` (`:309-312`), `time_base` (`:313-317`), the
measured T8 requirement (`:318-337`), and the domain-correct tail end (`:338-350`). A digest naming
no bytes is refused (`_named_byte_source`/`_remeasure` path). Probe P-G/P-I output:

```
MEASURED honest binds: True
MEASURED with byte_authority cleared -> binds: False
MEASURED declared scalars correct / named bytes swapped -> binds: False
```

So caller scalar equality is **not** sufficient for MEASURED. **However** the per-record evidence
identity (O-5) is *not* required — see **BLOCKER 3**.

### Q2 — MATCHED origin: BOTH subject/source evidence AND an authoritative relation artifact? (spec §10.1/§10.2, R-9)

**Not realized — BLOCKER 1.** I constructed a MATCHED record with **no** byte authority of its own,
**no** C2 entry, **no** mapping artifact and **no** match artifact, whose declared subject origins
point at non-existent paths, and which carries **its own** origin-resolution table. Probe P-A:

```
attestation agreement: AGREE independent: True
matched_support_authority.admitted: True
may_consume_for_pass: True
QCReport.status: PASS
```

The record reaches a technical QC `PASS` (FR-14) — the exact `GEN2-BLK-1` authority class. See
BLOCKER 1.

### Q3 — Mapping origin: resolvable artifact AND recomputed FR-04/T10 status (spec §11.1, §11.2)

**Confirmed (as the candidate defines "resolvable").** `_mapping_proof`
(`src/gate3/relations.py:151-172`) still requires `validate_hop(_MappingEvidence(fields)) in
BINDING_STATUSES` **after** `mapping_is_attributable`, and the recomputation of T10 is genuinely
load-bearing (`src/gate3/mapping.py:184-202`, `_computed_status` reads
hop/method/params/validated_sample/residual and ignores the declared `exactness` token). Probe P-F:

```
bare scalar dict              -> ('NO_DETERMINATION', [])
evidence-projection digest    -> RELATIONS_RECORDED | attributable: True
residual=None (unverified)    -> NO_DETERMINATION
```

`GEN2-BLK-3`'s six-scalar dict is refused; an `unverified` mapping cannot authorize comparability;
the emitted relation carries the recomputed `evidence_digest`
(`relations.py:169` → `{"mapping_artifact_ref":…,"mapping_id":…,"evidence_digest":…}`). The §11.3
"used == verified" property holds by construction because the digest emitted is recomputed from the
same record at use time.

### Q4 — Evidence identity: projection, self-reference, status exclusion, order, type (spec §15.2–§15.6)

**Confirmed:** self-reference prevention, exclusion of recomputable status tokens, ordered-sequence
sensitivity and type-awareness all hold. Probe P-H:

```
self-reference: digest unchanged when evidence_digest added: True
status tokens excluded (T8 result/T7 vfr): True
order sensitivity (pts_ticks reordered changes digest): True
type-aware: True/1/1.0/'1' distinct: True
set-equal, different order -> same attestation digest: False
```

* Self-reference: `refinement_evidence_projection` (`authority.py:204-222`) never picks
  `evidence_digest`; `mapping_artifact_evidence_projection` (`:225-227`) never picks `digest`.
* Status exclusion: only the `C2_named_byte_binding` entry is projected (`:215-219`); the T7/T8
  summary entries are dropped. The projected C2 entry is the measured entry
  (`refinement.py:452-472`) and contains no derived status token.
* `refinement_id` semantics: unchanged. The preimage in `refine` is untouched by the candidate diff
  (the only changes to `refine` are `binding["origin"]` and the trailing `evidence_digest`
  assignment), and no existing `refinement_id` value changes.

**Deviation (non-load-bearing).** §15.3 requires sets to be sorted before serialization
(`subject_assertion_refs`, `named_inputs`, `parents`) "so that set-equal content yields one digest".
No projection sorts them, so set-equal content re-ordered yields a different digest. This is
*directionally fail-closed* (it can only cause false refusals, never a false admission), so I do not
raise it as a blocker. Also, `_MATCHED_EVIDENCE_FIELDS` (`authority.py:179-181`) omits the match
record's asserted interval(s) that §15.2 names, so two matches differing only in interval would
share an identity; the candidate's MATCHED shape does not define an interval field, so I record this
as an unexercised projection gap rather than a reproduced escape.

### Q5 — T8 in both domains: enforced for `source_pts` AND `source_frame`, presence-only (spec §14, R-6)

**Confirmed.** `is_structurally_eligible` now calls `_dts_evidence_ok` unconditionally
(`refinement.py:245-251`) — a presence-only predicate (`_dts_evidence_ok`, `:193-211`: when the
requirement is derived the entry must carry a non-empty, exact-integer `dts_ticks`; no enumeration
requirement for `source_pts`). The authoritative path re-derives the requirement from **measured**
bytes and requires declared DTS present and equal in **both** domains (`_byte_authority_covers`,
`:328-337`). Probe P-G over reorder bytes (`has_b_frames=1, pts_equals_dts=False`):

```
[source_pts] honest binds: True | dts_ticks present: True | retained_enumeration: True
[source_pts] dts_ticks DELETED -> binds: False
[source_pts] dts_evidence_required=False -> binds: False
[source_frame (0, 2)] honest binds: True | dts_ticks present: True
[source_frame (0, 2)] dts_ticks DELETED -> binds: False
[source_frame (0, 3)] dts_ticks DELETED -> binds: False
[source_pts] retained_enumeration cleared -> structurally eligible: True | binds: True
```

The last line confirms the ruling's distinction: frame enumeration was **not** imported into
`source_pts` (§14.2). `GEN2-BLK-2` is closed.

### Q6 — Verifier evidence coverage: do attestation observations NAME the evidence? (spec §12.1 G, §6 O-3, §13.2.3)

**Not realized — BLOCKER 2.** The consuming seam `may_consume_for_binding_origin`
(`src/gate3/qc.py:43-83`) only requires an observation bound to the subject whose
`observed_evidence_ref` **is a 64-character string** (`:70-74`); it never compares it to the
recomputed identity of the consumed item (`:78-83` returns the *recomputed* identity independently).
Probe P-B, on a record whose recomputed identity is `d29b2682…`:

```
observed_evidence_ref=honest-subject-ref -> QC status: PASS
  item recomputed identity   : d29b26822d0ec372d9460920848ccf033a691c7d7ea2b0425522b6b7143e8610
  observation evidence ref   : a1d589f6a31958fc7352973aaa2dd9c110f934dc6247acf1f4d3c74084859bcc
observed_evidence_ref=all-z-64 (not hex, matches nothing) -> QC status: PASS
  item recomputed identity   : d29b26822d0ec372d9460920848ccf033a691c7d7ea2b0425522b6b7143e8610
  observation evidence ref   : zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz
```

`observed_evidence_ref = "z"*64` is neither hex nor the item's identity, yet the report is
admissible: the subject-only observation of Gen-2 is still what is enforced. See BLOCKER 2.

### Q7 — QC / FR-14 enumeration: all load-bearing items admitted, no laundering via a shared subject key (spec §13.2 H)

**Partially confirmed, one clause not realized.** The loop (`src/gate3/qc.py:122-150`) is a closed
enumeration (missing record → `BLOCKED`), per-item protocol admission, a derived (never persisted)
`status`, and a `admitted_evidence` set that refuses a repeated **recomputed identity** (`:147-149`).
`support_records`/`source_content_digest` are still not persisted (`to_record`, `:151-156`).
**But** clause §13.2.3 ("coverage is per-subject *and per-evidence*; a shared subject key is not
shared coverage") is not enforced, because coverage is the presence of a subject-bound observation
(Q6). Probe P-C: two MATCHED items with **distinct** evidence identities
(`e96e7f53796e9200…` / `c41f82aa81b62786…`), one shared subject key, and exactly **one** attestation
observation:

```
observations in attestation: 1
identity(r1): e96e7f53796e9200
identity(r2): c41f82aa81b62786
two distinct evidences, ONE observation -> QC status: PASS
```

One observation is carried across two distinct evidences. Recorded under BLOCKER 2 (same clause
family; reachable today only in combination with BLOCKER 1, because two honest `MEASURED` records
cannot share a `refinement_id` with different evidence).

### Q8 — Plan evidence pinning: the pair, and revision-digest coverage (spec §16.2, §16.3/B53)

**Pair recorded and digested — confirmed; recomputation not implemented — BLOCKER 4.**
`EditPlanRevision.digest` now projects `(refinement_id, evidence_digest)` per pin
(`src/gate3/plan.py:160`), `pinned_evidence_digests` is emitted in `to_record` (`:166`), and
`__post_init__` (`:101-108`) rejects a missing or mismatched pair. `B53` is closed: the revision
digest changes when pinned evidence changes (candidate test
`test_gen3_plan_pinning.py::test_revision_digest_covers_pinned_evidence`).

**But** §16.2's second half — "On consumption, the consumer **recomputes** `evidence_digest` from
the pinned record and compares. A mismatch refuses, even when `refinement_id` matches" — is not
implemented: the check compares two caller-authored fields. Probe P-E:

```
recomputed evidence_digest: 15bb2ee90db7ad12d71b8437c8c520f06c59f82c0f256ff2a836d2dcb3531403
declared   evidence_digest: ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff
declared == recomputed      : False
plan constructed with a FORGED pinned evidence_digest: True
plan.pinned_evidence_digests: {'r': 'ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff'}
plan records the forged value in to_record: {'r': 'ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff'}
```

See BLOCKER 4.

### Q9 — Run per-module evidence: claimability from persisted attempt-bound records, not an aggregate (spec §17, §18, R-12)

**Confirmed.** The runner persists one attempt-bound collection at
`docs/gate3/evidence/module-execution-records.json` (`scripts/run-gate3-suite.sh`, Task 23) built by
`build_module_execution_records` (`src/gate3/runmanifest.py:196-202`), with a per-record
attempt-bound `record_digest` (`:167-173`) and a recomputable collection `evidence_digest`
(`:203`). `derive_module_totals` (`:205-212`) is the only aggregate source; the manifest's
`tool_runtime_observations` are populated *from* it by the runner, and
`module_execution_errors` (`:214-263`) refuses: absent/empty collection, absent attempt identity,
attempt mismatch, absent/mismatched collection digest, duplicate module, missing module, module not
in inventory, invalid outcome, per-record digest mismatch, and aggregate disagreement. Receipt side,
`suite_completeness_errors` (`src/gate3/receipt.py:118-150`) returns
`SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT` when the collection is absent and
`m3_would_be_claimable = blocked is None and not module_errs` (`receipt.py:341`). The manifest's own
inventory is independently recomputed (`manifest_inventory_errors`, `:225-247`).

*Observation (non-blocking):* when `expected_module_inventory` returns `None`, the caller passes
`()`, and `module_execution_errors` then flags **every** recorded module as
`MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY` rather than skipping only the inventory cross-check. That
is over-rejection, not an escape.

### Q10 — Structural vs real export authority (spec §20.3, R-14, N45–N48b)

**Confirmed.** `export_plan_structurally_valid` and `export_eligible` are separately named and
separately computed (`src/gate3/plan.py:112-155`); the latter is **not** hard-coded and is gated on
the named capability boundary `principal_authority_evidence` (`plan.py:154`,
`src/gate3/editorial.py:18-25`, which returns `None` at this maturity). Probe P-I:

```
bare human principal -> structural: True | export_eligible: False
evidence-backed      -> structural: True | export_eligible: True
real_authority_eligible still prefix-derived: True
to_record export_eligible: False | structural: True
```

A bare `principal_kind="human"` / `real-editor-01` / non-fixture prefix / merely `REAL`-scoped plan
cannot obtain `export_eligible`; the honest path stays reachable and falsifiable via the capability
hook (the candidate's `test_fx05_policy_decision_authority.py:232` asserts the same). The
capability boundary is an in-process attribute, which §20.4 accepts as the later-capability hook.

### Q11 — Historical fail-closed migration (spec §16.2, §24.1–§24.6, §25; plan Global Constraint 20; N18)

**Half realized — BLOCKER 3.** Readable/schema-valid: confirmed. No historical record mutated:
confirmed (§1). **But** historical records do **not** lose authority: a MEASURED refinement with
`evidence_digest` deleted is still `is_binding_eligible == True` and still drives technical QC
`PASS`. Probe P-D:

```
historical record has evidence_digest: False
is_binding_eligible(historical):      True
QCReport.status(historical record):   PASS
QCReport.status(honest record):       PASS
```

See BLOCKER 3.

### Q12 — T1–T11 and evidence-class preservation (spec §4.2, plan Global Constraint 4)

**Confirmed.** `src/gate3/ingress.py:13` defines exactly
`("MEASURED","MATCHED","VISUALLY_OBSERVED","AUDIO_OBSERVED","EDITORIAL_INFERENCE")`; `qc.py:92`
enforces the same five; `NOT_OBSERVED` appears only as a state/availability marker (e.g.
`receipt.NOT_OBSERVED`, attestation `NOT_OBSERVED`). No sixth class, no class rename, no `T1`–`T11`
text change (no `docs/architecture/**`, `docs/gates/gate3/**` path was modified — §1).

### Q13 — Architectural non-drift (spec §4, §5.4, §7.3, R-2/R-3/R-7)

Confirmed: no universal provenance record; no persisted `authoritative` flag (the `authoritative`
occurrences in `src/` are comments or the pre-existing byte-bound predicate); domain artifact types
remain distinct; no sixth evidence class; no capability/HMAC/key trust root introduced; no unbounded
provenance traversal (the only traversal helper carries a visited set and a depth-2 bound, and no
live authority path can construct a deeper chain); structural predicates remain structural
(`plan.py:11-12` explicitly does not import `is_structurally_eligible`; no authority path in `src/`
calls `is_structurally_eligible` directly — the only consumers reach `is_binding_eligible`).

Deviations I could confirm:

1. **No shared `admit()` entry point.** Spec §5.4(2) and §6 require "a single
   `admit(record, *, consumer, subject, domain)` entry point" with explicit consumer context. No
   `admit` symbol exists anywhere in `src/` or `scripts/` (`grep -rn "def admit\|admit(" src scripts`
   → empty). Admission remains per-seam, which is the structural cause of BLOCKER 1 (§5.4(2)'s stated
   failure mode: "a new call site cannot silently inherit a weaker rule").
2. **`resolve_origin` / `traverse_origins` are dead on every authority path.** They are referenced
   only by their own test modules (`grep -rn` over `src scripts` → definitions only). The bounded
   traversal and depth/cycle refusals (`N9`/`N10`) are therefore never exercised against a live
   origin chain, and O-1's typed-resolution model is only partially realized. This is not itself an
   escape (no unbounded chain exists), but it means the §7.3 obligation is certified only as an inert
   primitive.
3. **§5.4(1) AST guard: unverified, not failed.** No AST/structural guard exists in the readable
   `scripts/` surface. The Gate-3 static-check surface this epoch modified lives under the sealed
   `docs/agent-runs/` tree, so I could not inspect it. Recorded as a limitation.

### Q14 — §11.1 adjudication: the mapping `digest` field

**Facts I derived myself.**

* Spec §11.1: the artifact's **existing `digest` field**, "whose projection is defined by
  §15.2/§15.3 … **is** the mapping's `evidence_digest`. **One digest, not two**". §15.5: "An
  authority consumer recomputes it from the record it is about to consume … The declared digest must
  equal the recomputed digest." §15.6/N6: declared ≠ recomputed → `AUTHORITY_EVIDENCE_DIGEST_MISMATCH`.
* Frozen production code: `src/gate3/render_adapter.py:265-267` constructs
  `MappingArtifact(mapping_id="map_"+digest[:12], digest=digest, …)` where `digest` is
  `sha256(written)` — the **rendered-output byte digest** (`:254-255`).
* Candidate admission: `mapping_is_attributable` (`src/gate3/mapping.py:299-323`) accepts the
  declared `digest` **iff** it equals the recomputed evidence projection **or**
  `mapping_identity_address(mapping_id) = sha256(mapping_id)` (`_digest_names_the_artifact`,
  `:264-295`).

Probe P-F shows the second branch admits an artifact whose declared digest carries **no evidence
commitment**, and `protocol_fixtures.py:89` — the candidate's own "honest producer" helper for the
whole protocol test suite — sets `digest=hashlib.sha256(mapping_id.encode()).hexdigest()`:

```
evidence-projection digest    -> RELATIONS_RECORDED | attributable: True
sha256(mapping_id) digest     -> RELATIONS_RECORDED | attributable: True
   digest == recomputed evidence digest? False
   emitted relation evidence_digest: [{'relation': 'DUPLICATE', …, 'coordinate_space':
     {'mapping_artifact_ref': 'map-1', 'mapping_id': 'map-1',
      'evidence_digest': '7f569a95fdfd512bfad4482039f03260ab45915b69ed5aa2704a624ec1c95189'}}]
```

**Adjudication.** This is a **weakening of the §11.1 mapping-digest obligation**, not a clean
discharge of §11.1+§11.2+§11.3, but it is **not by itself load-bearing for FR-12 authority**:

* §11.2 is satisfied — `validate_hop` recomputation is retained and load-bearing (P-F: `unverified`
  → `NO_DETERMINATION`), and provenance never replaces T10.
* §11.3 is satisfied *in substance* — the relation emitted at `relations.py:169` carries the
  **recomputed** evidence digest, so no "verified ≠ used" substitution window exists even in
  principle; the declared digest is not read as authority anywhere (`grep` over `src/` shows the
  only readers are `mapping_is_attributable`/`_digest_names_the_artifact`).
* §11.1 is **not** satisfied for the identity-address form: for such an artifact the declared
  `digest` is not its `evidence_digest` ("one digest, not two" is broken), N6's forged-digest refusal
  does not fire, and the declared digest commits to nothing about the transform evidence. The
  candidate documents this residual itself in `_digest_names_the_artifact`'s docstring.
* The frozen producer incompatibility is real but inert today: `render_adapter.py`'s mapping digest
  satisfies **neither** accepted form, and I verified by grep that its mapping never reaches this
  consumer (`determine_relations` is called only from test modules; `test_fr15_full_chain.py` uses
  the render mapping via `may_support_binding`/`validate_hop`, not `_mapping_proof`).

**Residual.** If a future consumer uses `MappingArtifact.digest` as the mapping's evidence identity
— which is exactly what §11.1 prescribes and what the frozen producer's semantics imply — the
identity-address branch becomes a live substitution vector (same apparent ID, different transform
evidence, indistinguishable declared digest). I could not construct an authority escape **at this
SHA**, so I record it as a confirmed deviation with a stated residual rather than as a blocker.

## 4. Verdict: `BLOCKERS`

### BLOCKER 1 — MATCHED admission performs *caller-authored* origin resolution; a fabricated MATCHED record with no match/mapping artifact reaches technical QC `PASS`

* **Exact locations:** `src/gate3/evidence.py:155-158` (the resolver and admitted-mapping set are
  read **from the record under consumption**), `src/gate3/evidence.py:22-54`
  (`matched_support_authority`: subjects/subject_origins/origin are satisfied entirely from that
  same table), `src/gate3/evidence.py:9-20` (`_resolve` is a plain `.get` into the caller dict).
* **Spec/plan clauses violated:** spec §7.1 ("`resolved_digest` is computed **by the consumer during
  resolution**, never read from the record"); §10.1 ("an attributable `match_relation` origin … the
  Match/relation/mapping artifact", admitted under §11); §10.2 (the match artifact's minimal required
  content, including its provenance header `artifact_type`, `digest`, `parents`,
  `producer_attempt_id`, `retention`, `availability` — none of which is required or resolved here);
  §5.2/R-4 ("Caller-provided scalar equality is necessary and never sufficient… it must be
  *re-derived from a resolved origin*"); §5.4(2)/§6 (no explicit consumer-context `admit`); plan
  Task 8 Step 8 Reviewer B ("adversarial — try to satisfy the new requirements with **fabricated
  scalars**, a self-referential match ref, a mapping digest that was never admitted").
* **Minimal reproduction:**
  `PYTHONPATH=src python3 /tmp/probe_matched_resolver.py` (probe body in §2; builds one honest
  fixture + genuine attestation, then a MATCHED record whose `subject_origins` name
  `/nonexistent/a.mp4` and `/nonexistent/b.mp4` and which carries
  `_origin_resolver={("named_bytes","/nonexistent/a.mp4"):"1"*64, …}` and
  `_admitted_mapping_digests={"b"*64}`). Verbatim output:

  ```
  attestation agreement: AGREE independent: True
  matched_support_authority.admitted: True
  may_consume_for_pass: True
  QCReport.status: PASS
  ```

* **Why load-bearing:** this is the certified recurring class (`GEN2-BLK-1`) that the spec exists to
  close (§1.1, §10.1, R-9). Authority is again created from caller-authored record shape rather than
  attributable evidence origin; no match artifact, mapping artifact, producer attempt, parent binding
  or byte is resolved. The additional fields an attacker must write are all caller scalars, so the
  bar raised is cosmetic. Independently reproducible by me from the frozen SHA, on the real FR-14
  consumption surface.

### BLOCKER 2 — Verifier evidence coverage is presence-only: the observation need not name the evidence it covers

* **Exact location:** `src/gate3/qc.py:70-74` (accepts any observation with
  `isinstance(o["observed_evidence_ref"], str) and len(...) == 64`); `:78-83` computes the item's
  identity independently and never compares it to `observed_evidence_ref`. The producer side also
  prefers the *declared* value: `src/gate3/verify.py:19-27` (`_evidence_ref` returns
  `refinement.get("evidence_digest")` when present, without recomputing).
* **Spec/plan clauses violated:** spec §12.1 G ("for every support item consumed for an authority
  projection, the attestation must carry an observation that **names the evidence artifact or
  evidence identity the item contributes**, and records that the verifier re-derived or re-resolved
  it"); §6 O-3 (the verification must observe the record's **evidence**, not only its subject key);
  §13.2.3 ("coverage is per-subject **and per-evidence**"); §28 N30.
* **Minimal reproduction:** `PYTHONPATH=src python3 /tmp/probe_obs_coverage.py` — the attestation's
  `observed_evidence_ref` is replaced with `"z"*64`. Verbatim output:

  ```
  observed_evidence_ref=all-z-64 (not hex, matches nothing) -> QC status: PASS
    item recomputed identity   : d29b26822d0ec372d9460920848ccf033a691c7d7ea2b0425522b6b7143e8610
    observation evidence ref   : zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz
  ```

  Corroborating: `PYTHONPATH=src python3 /tmp/probe_carried_coverage.py` — two distinct evidences
  (`e96e7f53…`, `c41f82aa…`) sharing one subject key with **one** observation:

  ```
  observations in attestation: 1
  two distinct evidences, ONE observation -> QC status: PASS
  ```

* **Why load-bearing:** O-3 is the obligation §1.2 records as the missing property for
  `GEN2-BLK-1` ("that a verifier observed the **evidence** rather than only the subject"). As
  realized, the check cannot distinguish "the verifier re-derived this item's evidence" from "the
  verifier re-derived some honest subject and someone wrote 64 characters". It is the residual guard
  that would otherwise have caught BLOCKER 1, and it is independently reproducible on an otherwise
  honest chain.

### BLOCKER 3 — Historical records lacking `evidence_digest` retain full binding/QC authority (§24.2 migration not realized)

* **Exact locations:** `src/gate3/refinement.py:353-364` (`is_binding_eligible` delegates to
  `is_structurally_eligible` + `_byte_authority_covers`; neither consults `evidence_digest`);
  `src/gate3/qc.py:81-83` (`declared` absent → the equality check is skipped and the recomputed
  identity is returned, so absence is never a refusal); `src/gate3/authority.py:279-287`
  (`assert_evidence_digest` is the *only* place absence is a refusal, and no authority path calls it).
* **Spec/plan clauses violated:** spec §9.1 item 5 ("**O-5 Identity.** `evidence_digest` … must be
  **present** and must recompute"); §16.2 and §24.2 ("Historical records lacking `evidence_digest`
  become **non-authoritative for the new binding surfaces**"); §28 N18 ("Declared `evidence_digest`
  absent where required → `AUTHORITY_EVIDENCE_DIGEST_ABSENT`"); plan Global Constraint 20 and M-3
  ("A record that cannot compute an evidence digest emits **no** digest field … the record is then
  non-authoritative for the new binding surfaces").
* **Minimal reproduction:** `PYTHONPATH=src python3 /tmp/probe_historical.py` — one honest fixture,
  `evidence_digest` popped from a copy of the honest refinement. Verbatim output:

  ```
  historical record has evidence_digest: False
  is_binding_eligible(historical):      True
  QCReport.status(historical record):   PASS
  ```

* **Why load-bearing:** the migration rule is a normative constraint, not a nicety: it is what makes
  the evidence-identity obligation (O-5) non-optional for every record type. As realized, every
  MEASURED producer or forger can simply omit the field, so the identity obligation is enforceable
  only where a digest happens to be declared — the §24.2 guarantee ("readable, schema-valid, but
  cannot confer new authority") is exactly inverted. The candidate's own historical-compat test only
  exercises the `assert_evidence_digest` helper, never the binding/QC surface, so it passes while the
  obligation fails.

### BLOCKER 4 — The plan pin's evidence link is never recomputed

* **Exact location:** `src/gate3/plan.py:101-108` — `declared = pinned_evidence_digests.get(rid)` is
  compared only with `actual = ref.get("evidence_digest")`; no call to
  `authority.evidence_digest` / `assert_evidence_digest` exists on this path, and
  `is_binding_eligible` (called at `plan.py:73`) does not consult the field either.
* **Spec/plan clauses violated:** spec §16.2 ("On consumption, the consumer **recomputes**
  `evidence_digest` from the pinned record and compares. A mismatch refuses, even when
  `refinement_id` matches"); §15.5 ("An authority consumer recomputes it from the record it is about
  to consume … The declared digest must equal the recomputed digest"); §15.6; §28 N13–N15 (the
  candidate's fixtures recompute the digest themselves, so the controls pass without the consumer
  ever doing so).
* **Minimal reproduction:** `PYTHONPATH=src python3 /tmp/probe_plan_pin.py` — an honest binding
  refinement with `evidence_digest` overwritten to `"f"*64` and pinned as the same value. Verbatim
  output:

  ```
  recomputed evidence_digest: 15bb2ee90db7ad12d71b8437c8c520f06c59f82c0f256ff2a836d2dcb3531403
  declared   evidence_digest: ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff
  declared == recomputed      : False
  plan constructed with a FORGED pinned evidence_digest: True
  plan records the forged value in to_record: {'r': 'ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff'}
  ```

* **Why load-bearing:** §16 exists precisely because a structural id alone cannot distinguish
  same-ID/different-evidence (`ADJ-1`). The candidate records the pair and digests it, but the
  authority link of the pin is a pair of caller scalars: the "authority link" (`evidence_digest`) can
  be set to any 64-hex string, and the plan revision digest then covers that forgery rather than the
  evidence. Any consumer that trusts a pinned plan gets a same-ID/different-evidence substitution
  with a forged evidence identity.

## 5. Limitations

1. **Static-check surface sealed.** The §5.4(1) AST guard could not be inspected because the
   static-check surface modified by the frozen SHA lives under `docs/agent-runs/` (sealed by my
   instructions). I report it unverified, not failed; no authority path in `src/` directly calls a
   `*_structural*` predicate (verified by grep).
2. **`docs/gates/gate3/*FREEZE*` and lane memos unread**, by instruction. No prior adjudication
   influenced any finding above; every blocker was derived from the spec/plan text plus my own
   probes.
3. **No runtime evidence.** No `scripts/run-gate3-suite.sh` execution (avoiding the machine-global
   heavy lease per instructions), no `RT-01`–`RT-04`, no network/provider/model call, no protected
   media. Positive CLI/receipt paths were assessed by code reading plus the candidate's tests, not by
   running the shipped CLI end to end.
4. **FR-12 production reachability.** `determine_relations` has no production call site in
   `src/`/`scripts/` at this SHA, so my Q3/Q14 findings are exercised through the module API and the
   candidate's tests rather than a production consumer chain.

## 6. Closing ledger

| # | Obligation (spec) | Result |
| --- | --- | --- |
| Q1 | MEASURED resolution / subject binding / replay (spec §9.1, O-1…O-4) | **Confirmed** (byte re-measurement; caller scalars insufficient) — but O-5 presence fails → BLOCKER 3 |
| Q2 | MATCHED requires BOTH subject evidence AND a match artifact (spec §10, R-9) | **Not confirmed → BLOCKER 1** |
| Q3 | Mapping: resolvable artifact AND recomputed FR-04/T10; `validate_hop` load-bearing (spec §11.1–§11.2) | **Confirmed** (T10 retained and load-bearing; bare dict refused) |
| Q4 | `evidence_digest` projection: self-reference, status tokens, order, type (spec §15) | **Confirmed** except §15.3 set-sorting (non-load-bearing deviation) |
| Q4b | `refinement_id` semantics unchanged (spec §15.1, §16.2) | **Confirmed** (preimage untouched) |
| Q5 | T8 both domains, presence-only, no enumeration import into `source_pts` (spec §14) | **Confirmed** |
| Q6 | Attestation observations name the consumed evidence (spec §12.1, O-3) | **Not confirmed → BLOCKER 2** |
| Q7 | QC enumerates every load-bearing item, no laundering via shared subject key (spec §13.2) | **Partially confirmed** — enumeration/identity-uniqueness confirmed; per-evidence coverage fails (BLOCKER 2) |
| Q8 | Pin is `(refinement_id, evidence_digest)` and revision digest covers it; consumer recomputes (spec §16.2–§16.3) | **Pair/digest confirmed; recomputation not confirmed → BLOCKER 4** |
| Q9 | Receipt claimability derived from persisted attempt-bound module records (spec §17–§18) | **Confirmed** |
| Q10 | `export_plan_structurally_valid` vs `export_eligible`; not hard-coded; capability-gated (spec §20.3) | **Confirmed** |
| Q11 | Historical records readable but non-authoritative; no historical mutation (spec §24) | **Readability/no-mutation confirmed; non-authority NOT confirmed → BLOCKER 3** |
| Q12 | Five evidence classes exactly; `NOT_OBSERVED` a state marker (spec §4.2) | **Confirmed** |
| Q13 | Architectural non-drift (§4, §5.4, §7.3) | **Confirmed** for no-universal-record / no-stored-flag / distinct domain types / no sixth class / no new trust root / bounded traversal. **Deviations:** no single `admit()` entry point (§5.4(2), §6); `resolve_origin`/`traverse_origins` inert on authority paths (§7.3); §5.4(1) AST guard **unverified** (sealed surface) |
| Q14 | §11.1 mapping-digest adjudication | **Weakening of §11.1 confirmed** (identity-address form; N6 not enforced for it); §11.2 and §11.3 satisfied in substance; **no authority escape reproduced at this SHA** → recorded as a deviation with residual, not a blocker |

**Obligations confirmed: 9 of 14** (Q1 partial, Q3, Q4, Q5, Q7 partial, Q9, Q10, Q12, Q13 partial)
— **Not confirmed: 4 blockers** (Q2, Q6, Q8, Q11) — **1 adjudicated deviation** (Q14).

**Verdict: `BLOCKERS`.**
