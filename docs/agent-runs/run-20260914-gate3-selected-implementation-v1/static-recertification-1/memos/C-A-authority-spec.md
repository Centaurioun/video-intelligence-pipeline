# Lane RC1-A — Authority / Spec Compliance Static Certification Memo

| Field | Value |
| --- | --- |
| Run ID | `run-20260915-gate3-static-recert-v1` |
| Lane | `RC1-A` (authority / spec compliance) |
| Certifier identity | fresh sealed static certifier RC1-A |
| Branch | `recert1/A-authority-spec` |
| Base `CERTIFICATION_SHA` | `32eb36438149ed307f8044425005838bf0c2c1f3` |
| `PRODUCTION_CODE_SHA` | `32eb36438149ed307f8044425005838bf0c2c1f3` (identical) |
| Output root | `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/` |
| Memo commit | `fda3fcb6c33a0e1e77db22230b1fac4ca7ee2397` (lane branch tip, see §7) |

Topology verified before any work:

```
$ git rev-parse HEAD
32eb36438149ed307f8044425005838bf0c2c1f3
$ git status --porcelain
(empty)
$ git rev-parse HEAD:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b     # matches the frozen blob
```

Independence: no file under `.../run-20260914-gate3-selected-implementation-v1/certification-round-1/`
was read; no sibling lane worktree or memo was read; no subagent was used. The implementer self-reports
listed in the brief were available as context only and are not treated as evidence anywhere below.

---

## 1. Commands executed and observed results

All commands run from the lane worktree root with
`export TMPDIR=$PWD/.lane-tmp && mkdir -p "$TMPDIR"`.

**C-1 — full frozen Gate-3 static/synthetic suite (authoritative-runner-free path):**

```
$ PYTHONPATH=src /opt/homebrew/bin/python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
----------------------------------------------------------------------
Ran 486 tests in 2.513s

OK (skipped=1)
```

The single skip is `test_suite_budget.T.test_persisted_evidence_if_present` with reason
`authoritative runner not executed in this workspace`. That is the runner-permit skip and is correct for
this lane: `bash scripts/run-gate3-suite.sh` is forbidden to me. No test failed.

**C-2 — canonical contract blob (FR-10 acceptance clause):**

```
$ git rev-parse HEAD:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
```

Unchanged. Several modules additionally self-check this same git-blob digest at runtime
(`src/gate3/verify.py:8,13-17,154`).

**C-3 — evidence-class vocabulary (contract §3):**

```
$ grep -rn "CANONICAL_EVIDENCE_CLASSES" src/gate3/
src/gate3/ingress.py:13:CANONICAL_EVIDENCE_CLASSES=("MEASURED","MATCHED","VISUALLY_OBSERVED","AUDIO_OBSERVED","EDITORIAL_INFERENCE")
```

`src/gate3/qc.py:42` and `schemas/gate3/{ingress_candidate,qc_report}.json` carry the same five-token
set. `NOT_OBSERVED` appears only in `ASSERTION_STATUS` (`src/gate3/ingress.py:15`) and as an explicit
non-claim list field, never as an evidence class. **Contract §3 preserved.**

**C-4 — probe: `container.parse_iso_bmff_timing` on the `ctts_reorder_signed` fixture** (comment C-2):

```
$ /opt/homebrew/bin/python3 .../lane-A/probe_fr02_ctts_reorder.py
fixture sha256 : 1e2e5d47bd1588eae4b91bb8efba1629f52d07168ad99e1cdb0b818238c9d33a
  media_timescale = 1000
  nb_frames = 4
  pts_ticks = (0, 120, 40, 80)
  presentation_pts_ticks = (0, 40, 80, 120)
  dts_ticks = (0, 40, 80, 120)
  composition_offsets = (0, 80, -40, -40)
  has_b_frames = 1
  pts_equals_dts = False
  duration_ts = 160
  duration_consistency = MATCH
  presentation_origin_ticks = 0
  pts_ticks is monotonic (presentation order)? False
  pts_ticks == presentation_pts_ticks? False
```

**C-5 — probe: a reordered source cannot be refined at all** (comment C-2):

```
$ /opt/homebrew/bin/python3 .../lane-A/probe_fr02_reorder_refine.py
container pts_ticks (decode order): (0, 120, 40, 80)
container presentation_pts_ticks  : (0, 40, 80, 120)

--- PtsTable built from decode-order PTS (container pts_ticks): (0, 120, 40, 80)
    PtsTable REFUSED: ValueError presentation PTS must be non-decreasing

--- PtsTable built from sorted presentation PTS: (0, 40, 80, 120)
    blocked            : ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES
    is_binding_eligible: False
```

**C-6 — probe: FR-07 candidate identity (BLOCKER B-1):**

```
$ /opt/homebrew/bin/python3 .../lane-A/probe_fr07_candidate_identity.py
A honest selected SHA
   candidate_sha='1ef3d1c81d42cb9a1600b5b77bac6c758be12331'
   m3_would_be_claimable=True  m3_blocked_by=None
   identity errors=[]
B attacker SHA not named anywhere in the manifest
   candidate_sha='1111111111111111111111111111111111111111'
   m3_would_be_claimable=False  m3_blocked_by=CANDIDATE_IDENTITY_UNBOUND
   identity errors=['CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA']
C attacker SHA recorded as the manifest idempotency_key (input_revision_refs still honest)
   candidate_sha='1111111111111111111111111111111111111111'
   m3_would_be_claimable=True  m3_blocked_by=None
   identity errors=[]
```

Case A establishes the honest chain is genuinely admissible (so the predicate is reachable and not
merely always-false); case B establishes that an unnamed SHA is normally blocked; case C is the defect.

**C-7 — probes are reproducible** from the committed lane-A directory; see `lane-A/README.md`.

---

## 2. Findings

### B-1 — BLOCKER — FR-07 candidate identity can be satisfied by the run manifest's logical idempotency key

**File:** `src/gate3/receipt.py:149-151`

```python
declared=[manifest.get("idempotency_key"),manifest.get("attempt_id")]+list(manifest.get("input_revision_refs") or [])
if candidate_sha not in [d for d in declared if isinstance(d,str)]:
    cid_errors.append("CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA")
```

**Contract clause violated.** Contract §4 FR-07 (BLOCKER) *Required result*: "receipt consumes exact
persisted run manifest for exact selected candidate/attempt and derives completeness/success from
attributable evidence." *Acceptance*: "wrong SHA … missing/mismatched manifest … all block
claimability." Final reconciliation §7 FR-07 *Remedy*: "receipt consumes an exact persisted run manifest
for the selected candidate SHA and attempt … rejects `UNBOUND`, mismatched SHA/run".

**Defect.** The candidate-identity term admits three manifest fields, but only two of them are candidate
identity. `input_revision_refs` legitimately names the tested revision. `attempt_id` is the attempt
identity. **`idempotency_key` is neither** — `src/gate3/runmanifest.py:146-159` documents it as
"caller-supplied and stays stable across attempts of the same logical run", and the authoritative runner
sets it to a constant run label:

```
$ grep -n "idempotency_key" scripts/run-gate3-suite.sh
49:m=build_run_manifest(run_id='gate3-synthetic-implementation',idempotency_key='gate3-synthetic-implementation-suite',input_revision_refs=[candidate_revision],...)
```

Because an arbitrary caller string can occupy `idempotency_key`, an arbitrary `candidate_sha` can be
made to resolve. The receipt then reports a *different candidate SHA than the one the persisted evidence
attests*, with `m3_blocked_by=None` and an empty `evidence_errors` list.

**Reproduction.** C-6 case C. Minimal statement: with a manifest whose `input_revision_refs` is the true
selected SHA, setting `idempotency_key` to any string `X` and passing `candidate_sha=X` yields
`m3_would_be_claimable=True` while `container_source_sha256` and the attestation still describe the true
candidate. This is false attribution of the certificate to an untested §7-selected-branch SHA.

**Why the existing test surface does not catch it.** The binding receipt tests happen to author their
fixture manifest with `idempotency_key` *equal to* the selected candidate SHA
(`tests/gate3/test_fr07_receipt_claimability.py:182` and
`tests/gate3/test_fx_fr07_manifest_completeness.py:166,233,277`), i.e. they use the very overload the
defect depends on. The only test that mirrors the production runner's constant key
(`test_fx_fr07_manifest_completeness.py:328`) does not vary the claimed SHA. So the suite is green while
the false-GREEN path is live — this is the "authority predicate that only checks shape" class the
certification brief asks about, at the certificate's most load-bearing field.

**Not a shape-check nit.** `CANDIDATE_SHA_UNBOUND` and `RUN_MANIFEST_FILE_ABSENT` still fire correctly
(C-3 case B); the defect is narrower and worse — the *positive* identity term accepts a non-candidate
value.

**Remedy is not mine to apply** (remediation is outside lane authority). The bounded repair is to delete
`manifest.get("idempotency_key")` from the `declared` list at `receipt.py:149`, leaving attempt identity
plus `input_revision_refs` (and to re-author the tests that currently rely on the overload).

---

### B-2 — BLOCKER — FR-15's required full chain is not exercised through receipt consumption by any test

**Files:** `tests/gate3/test_fr15_full_chain.py:313-436` (esp. `429-436`);
`src/gate3/receipt.py:129-174`.

**Contract clause violated.** Contract §4 FR-15 (BLOCKER) *Required result*: "full chain executes source
refinement → decision → plan → placement → render → mapping → reverse mapping → verifier → technical QC
→ **receipt**." *Acceptance*: "honest synthetic chain satisfies T10 and remains synthetic."

**Defect.** `test_c1_full_task36_chain_fixture_to_receipt` builds the honest synthetic chain correctly
through refine → decision → plan → placement → render → mapping → reverse mapping → verifier → technical
QC (all of which pass and do satisfy T10), but then calls:

```python
receipt = build_receipt(
    candidate_sha=CANDIDATE_SHA,
    suite_command=SUITE_COMMAND,
    passed=1,
    subject_ref=refinement["refinement_id"],
)
self.assertFalse(receipt["m3_would_be_claimable"])
self.assertIsNotNone(receipt["m3_blocked_by"])
```

No `run_manifest_path`, `verifier_report_path`, `container_measurement_path`, `resource_evidence_path`
or `discriminating_report_path` is supplied. `build_receipt` then cannot reach the verifier
(`receipt.py:132`: `if isinstance(report,dict) and measured_sha and subject_ref else (None,...)`), so the
test only asserts a *blocked* receipt. The receipt step of the FR-15 chain is therefore terminal and
negative; the contract's "full chain … → receipt" is not demonstrated end-to-end anywhere in
`tests/gate3/`. The test inlines a comment acknowledging this ("The positive binding is
BLOCKED_ON(FR-07)") but the frozen contract still lists it as FR-15 acceptance.

**Reproduction.** Read `tests/gate3/test_fr15_full_chain.py:429-436`; `receipt["evidence_errors"]`
contains `VERIFIER_REPORT_PATH_MISSING` and `VERIFIER_REPORT_INVALID` and `m3_blocked_by` is
`NO_VERIFIER_REPORT`. The honest positive path *is* reachable (C-6 case A proves a fully bound receipt
returns `m3_would_be_claimable=True`), so this is a coverage/acceptance gap rather than an
implementation dead-end — but "honest synthetic chain satisfies T10" is asserted nowhere for the receipt
link.

**Severity rationale.** FR-15 is a BLOCKER item and this is precisely its acceptance clause. I record it
as BLOCKER for the contract-level claim. Note it is *not* independent of B-1 in effect: together they
mean the only end-to-end claimable receipt in the tree is built from a fixture that exploits B-1.

---

### C-1 — MINOR — `container.parse_iso_bmff_timing` designates decode-order PTS as the retained presentation enumeration (T2 / FR-02)

**File:** `src/gate3/container.py:128-137`

```python
presentation=sorted(pts)
reordered=tuple(pts)!=tuple(dts)
...
return {... "pts_ticks":tuple(pts),"presentation_pts_ticks":tuple(presentation), ...}
```

`pts_ticks` is the composition PTS **in decode order** (C-4: `(0,120,40,80)`), and the correctly sorted
retained presentation enumeration is emitted as a *second*, strictly unused field. No module in
`src/` or `scripts/` consumes `presentation_pts_ticks` (grep: only the definition and tests). But
`pts_ticks` is the field the whole binding chain treats as the retained presentation enumeration —
`refinement.py:86,90-94` compares the caller table against it, `_byte_authority_covers`
(`refinement.py:254`) requires exact tuple equality against it, and every test builds its `PtsTable`
from it.

**Observed consequences** (C-4, C-5), both fail-*safe* but not fail-*closed-with-attribution*:

1. A `PtsTable` built from the measurement of a reordered stream raises
   `ValueError: presentation PTS must be non-decreasing` in the **caller**, not a deterministic
   `blocked` record from the named-byte authority path. FR-02 asks for a deterministic blocker, and the
   contract explicitly permits this refusal shape — but the refusal here is incidental to a
   non-decreasing precondition, not an authority decision.
2. A caller that correctly sorts the enumeration is refused with
   `ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES`, because the sorted table no longer equals the decode-order
   `pts_ticks`. So no honest reordered source can be refined, and `presentation_pts_ticks` — the very
   value that would fix it — is discarded.

**Bounded-widening check.** No forged authority is possible: both paths refuse. So this is not a silent
*widening* of T2. It is a mislabeled enumeration inside the module that produces the FR-01
measurement artifact (`verified_measurement_artifact`, `container.py:141-184`) that is the sole permitted
persisted basis for binding — so it is a latent correctness defect in a load-bearing field, and it makes
the FR-02 "supported intra-only fixture binds correctly; reordered fixture either derives
presentation/DTS evidence correctly or returns a deterministic blocker" acceptance only half-met (the
"supported" half passes; the reorder half yields an incidental exception or a mislabeled-refusal).

---

### C-2 — COMMENT — `producer_entry_point_id` is never populated by the producing path

**File:** `src/gate3/refinement.py:360-370` (record construction) /
`src/gate3/verify.py:44-52` (`_declares_same_producer`).

`_re_derive` records `producer_entry_point_id: refinement.get("producer_entry_point_id")`
(`verify.py:42`), but `refine()` never sets that key on the record it emits, so an honest C2 always
yields `None`. Same-path producer/verifier detection — FR-06 acceptance "same-path producer/verifier …
fail closed" — is therefore reachable only when a record is *hand-authored* to carry the verifier id, as
the test does explicitly (`tests/gate3/test_fr06_verifier_attestation.py:82`). The check itself is not
vacuous (it correctly detects the injected value) and the `VERIFIER_ID not in PRODUCING_IDS` clause and
the `producing_entry_point_ids` disjointness check (`verify.py:127-133`) still hold. Recording this as a
limitation of the frozen structural check, consistent with design §11's own disclosed limit that
`independent_of_producer` is a "Gate-3-local structural check, not a cryptographic guarantee".

### C-3 — COMMENT — gate-import guard resolves its scan root relative to the process CWD

**File:** `src/gate3/gate_guard.py:14-18`. `scan_gate_sources(root="src/gate3")` is relative, so from any
CWD other than the repo root it returns `GATE3_SOURCE_ROOT_MISSING` and
`verify.run_verification` reports `gate3_does_not_import_other_gates = FAIL` (fail-closed, good). The
guard also only inspects `ast.Import`/`ast.ImportFrom` (`gate_guard.py:8-12`), so `importlib`-mediated
or `__import__`-mediated imports of Gate-0/1/2 would not be caught. No such usage exists in
`src/gate3/**` today, and the design's own §3.1 rule ("must not depend directly on `src/gate0`
implementation modules") is satisfied by inspection.

---

## 3. What I affirmatively verified (no finding)

- **Contract §2 frozen invariants T1/T3/T4/T5/T7/T9/T11.** `temporal.py` preserves measured-span-primary
  T7 with a confirmatory declared rate and a recorded deviation
  (`temporal.py:24-38`), exact-rational T4/T11 primitives, half-open T1/T5 with a separate
  `last_frame_extent`, T3 at-or-after/strictly-after snapping, and T9 discontinuity refusal. Green under
  the full suite.
- **T1/FR-03 tail.** `refine()` marks the tail `DERIVED_NOT_OBSERVED`, records
  `tail_measurement_ref`, keeps `last_frame_extent=None`, and `_tail_evidence_ok`
  (`refinement.py:166-180`) requires a `duration_ts`-bearing `MATCH` derivation keyed to the measured
  digest before the tail record can bind.
- **FR-01.** `is_binding_eligible` (`refinement.py:268-279`) is the only predicate consumed for binding
  (`evidence.py:34-41`, `plan.py:12,51`); `is_structurally_eligible` is shape-only, documented as such,
  and referenced in `src/` **only** from the authoritative predicate's own precheck
  (`refinement.py:276`). Required-result clause "Caller-provided tables alone cannot create authority"
  is satisfied: `_byte_authority_covers` re-measures the named container (or a
  `verified_measurement_artifact`) and requires the declared digest, stream index, timescale and
  enumeration to match the bytes, and `BYTE_BOUND_SOURCE_AUTHORITY_REQUIRED` fires when no byte source
  is named.
- **FR-04/T10.** `_computed_status` (`mapping.py:120-133`) derives status from the transform plus a
  measured residual; `exact` additionally requires `_exact_eligible` (integral scale). A caller-declared
  zero residual on a piecewise/non-integral transform reaches `unverified`, never `exact`; a
  non-integral scale stays `quantized` only under a declared bound that actually admits the measured
  residual. `may_support_binding` excludes `reconstruction` artifacts and `unverified`.
- **FR-06.** `REQUIRED_ATTESTATION_FIELDS` (`verify.py:11`) covers the frozen §11 representation;
  `mandatory_checks_passed` cross-binds top-level and nested verifier identity, rejects a verifier that
  names a producer or appears among `producing_entry_point_ids`, re-derives observation outcomes from
  their own typed fields (`observation_identity_errors`), re-hashes named inputs
  (`evidence.py:7-17`), and self-checks the canonical-contract git-blob digest.
- **FR-11/FR-13.** `EditPlanRevision.__post_init__` deep-freezes via `_freeze`, validates plan scope,
  requires every pinned refinement to be `is_binding_eligible`, requires each pinned decision to be an
  `EditorialDecision` decided on its own pinned refinement and, for `SYNTHETIC_FIXTURE` scope, a
  synthetic-fixture principal. `export_eligible` requires `plan_scope=="REAL"` **and** a
  `policy_decision_ref` that *resolves* through `pinned_decisions` to a real-authority, non-fixture
  decision — structural scope alone grants nothing. `supersedes` must be a digest and must equal the
  supplied `prior_revision.digest`. `validate_placement_set` is called from `__post_init__`, making
  same-track no-overlap a construction invariant, and it also rejects same-track placements in
  non-comparable timeline domains. `prerevision.resolve_prerevision` requires the resolution to
  supersede the exact pre-revision record id.
- **FR-14.** `QCReport.status` (`qc.py:57-84`) replaces the old set-intersection with a per-item loop:
  every `supporting_evidence_refs` entry must resolve to a `support_records` entry that satisfies
  `may_consume_for_pass` **and** `_consumed_subject_identity_ok`, with the selected stream re-measured
  from the attestation's named bytes rather than believed from the attestation's own claim. An
  `editorial` scope returns `BLOCKED`; technical checks must be `MEASURED`.
- **Synthetic/real boundary.** `render_adapter.render_synthetic` admits only `ftyp`-bearing bytes and
  refuses `REAL`/`PRODUCTION` scoped placements and plans; the artifact is re-measured from the bytes it
  wrote; `production_eligible` is `False` and `verify_rendered_output` re-asserts it. `plan.export_
  eligible` is `False` for any non-`REAL` plan. No path makes synthetic or merely REAL-scoped structural
  records production-authorized.
- **Canonical contract blob** unchanged at `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (C-2), and
  `schemas/gate3/` carries the 12 expected records.
- **No test was silently reshaped into a tautology** in the FR/FX repair modules other than the
  coverage gap recorded as B-2. I checked every `if not X: return` early-exit in `tests/gate3/test_fr*.py`
  and `test_fx*.py` (four exist, all in `test_fr02_presentation_ordinal.py`): the first three gate on a
  *refusal* being deterministic, which is the contract's own allowed branch, and each is paired with a
  sibling test that asserts the refusal text is attributable. The fourth
  (`test_dts_evidence_requirement_is_enforced_not_merely_defined:309-325`) exits early because reordered
  media are unconditionally refused (C-5), so its final assertion is unreachable in the frozen tree —
  see C-1; its first three assertions (the predicate itself) do run and pass.

---

## 4. Verdict

**CERT_A_VERDICT: BLOCKERS**

Blocker count: **2** (B-1, B-2). Additionally 1 MINOR (C-1) and 2 COMMENTs (C-2, C-3).

The frozen tree fails contract §10 static-certification on FR-07 candidate identity: a receipt can be
made claimable while naming a candidate SHA that the persisted evidence does not attest. This is silent
authority weakening in the exact clause FR-07 was written to close, and it is not caught by the green
486-test suite.

---

## 5. Non-claims (explicit)

- **RT-01, RT-02, RT-03 and RT-04 were NOT executed.** No target-Mac runtime certification was performed.
  No wall-clock, disk, or concurrency ceiling was measured. No FFmpeg/ffprobe invocation was made.
- No real or protected media was read, edited, rendered or exported. All fixtures used were
  in-repo synthetic generation only; nothing was committed to `media/`.
- No provider, cloud, or model inference was performed; no model was downloaded or changed. No network
  egress occurred.
- `bash scripts/run-gate3-suite.sh` was **not** run (the root holds the single authoritative-runner
  permit). The 486-test result is a `unittest discover` run, not an authoritative runner receipt, and
  the one `test_suite_budget` skip reflects exactly that.
- No maturity or gate promotion is claimed or implied anywhere in this memo. Gate-3 remains
  `M1_CONTRACTED`; the ceiling `M3_SYNTHETIC_READY` is untouched.
- I did not verify cryptographic non-forgeability of any digest, and I did not attempt to re-derive the
  frozen `CERTIFICATION_SHA` from any upstream authority document — I certified the working tree whose
  HEAD I verified equals that SHA.
- I did not remediate anything. Nothing under `src/`, `tests/`, `schemas/`, `scripts/` or any other
  tracked path was modified by this lane. My own probes write only into a temporary directory.
- FR-05, FR-08, FR-09, FR-10, FR-12 and portions of FR-06/FR-11/FR-14 were reviewed for authority
  semantics but not exhaustively re-derived clause-by-clause; the sibling lanes hold those surfaces.

---

## 6. Reproducing this certification

```
cd /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-static-recert-v1/lanes/RC1-A-authority-spec
export TMPDIR=$PWD/.lane-tmp && mkdir -p "$TMPDIR"
export L=docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/lane-A

git rev-parse HEAD                                   # 32eb36438149ed307f8044425005838bf0c2c1f3
git status --porcelain                               # empty at start
git rev-parse HEAD:docs/architecture/CANONICAL_CONTRACTS.md

PYTHONPATH=src /opt/homebrew/bin/python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
/opt/homebrew/bin/python3 "$L/probe_fr02_ctts_reorder.py"
/opt/homebrew/bin/python3 "$L/probe_fr02_reorder_refine.py"
/opt/homebrew/bin/python3 "$L/probe_fr07_candidate_identity.py"
```

## 7. Handoff

- Lane: `RC1-A`; branch: `recert1/A-authority-spec`
- Base `CERTIFICATION_SHA`: `32eb36438149ed307f8044425005838bf0c2c1f3`
- Memo path: `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/memos/C-A-authority-spec.md`
- Lane-A evidence: `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/lane-A/{README.md,probe_fr02_ctts_reorder.py,probe_fr02_reorder_refine.py,probe_fr07_candidate_identity.py}`
- Lane tip commit SHA: `fda3fcb6c33a0e1e77db22230b1fac4ca7ee2397` is the commit that first carried this memo;
  the memo text itself records that same SHA as its header `Memo commit`, so the header is authoritative
  for the content commit and the true branch tip is reported by the final handoff message.
- Verdict: `CERT_A_VERDICT: BLOCKERS`; blocker count 2.
- No path under `docs/agent-runs/run-20260915-gate3-static-recert-v1/` exists in this lane's tip tree.
