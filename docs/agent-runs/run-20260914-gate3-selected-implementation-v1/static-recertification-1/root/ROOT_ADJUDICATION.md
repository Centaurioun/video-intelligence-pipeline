# Gate-3 Selected-Candidate Static Re-Certification 1 — Root Adjudication

**Status:** `STATIC_RE_CERTIFICATION_BLOCKED`
**Epoch:** Root Epoch 1, static-certification continuation (fresh DeepSeek Harness instance)
**Date:** 2026-09-15 (UTC)
**Run ID:** `run-20260914-gate3-selected-implementation-v1`, sub-directory `static-recertification-1`
**Supersedes:** nothing. `certification-round-1/` is preserved byte-exact and is not overwritten.
**Maturity:** `M1_CONTRACTED` (unchanged; ceiling `M3_SYNTHETIC_READY`)

> **Non-claim.** This document is a *static* adjudication. It is not runtime certification, not a Gate
> promotion, and not production or real-media authority. `RT-01`–`RT-04` were **NOT executed**.
> No production code, test, schema or script was modified while producing it.

---

## 1. Certification topology — the SHA distinction, resolved

The prior controller's artifact set distinguishes a production-code state from a later,
documentation-only tip. That distinction was resolved from durable authority, not from the prior
controller's prose.

| Role | Exact value |
| --- | --- |
| **CERTIFICATION_SHA** (the one frozen tree all three certifiers started from) | `32eb36438149ed307f8044425005838bf0c2c1f3` |
| **PRODUCTION_CODE_SHA** | `32eb36438149ed307f8044425005838bf0c2c1f3` |
| Documentation / freeze tip at dispatch (reported `f7f809d`) | `f7f809ddf243f7fd1a0538848acd74b5b5bf3e8f` |
| Substrate base (Candidate A) | `b8af3378da7c9b84a07573f5c71ca03ae86f1087` |
| Static-check base | `f6b4df2638273bcf10140551573fd90b5110b0b9` |
| Canonical shared-contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (unchanged) |

**Why `32eb364` and not the docs tip.** The current, non-superseded freeze artifact
`docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN1_FREEZE_AND_RUNTIME_HANDOFF.md` states, in its
§1 identity table, `Frozen selected SHA = 32eb36438149ed307f8044425005838bf0c2c1f3`, and its §6
requires "a fresh three-lane A/B/C re-certification **from `32eb364`**". The earlier artifact
`SELECTED_CANDIDATE_STATIC_FREEZE_AND_RUNTIME_HANDOFF.md` carries an explicit `SUPERSEDED` banner at
its first line and names a different historical target (`0d5395…` / `5c6180d…`); it is preserved
historical evidence and is not authority for the current subject. No other durable artifact defines
a competing certification subject. One exact SHA therefore applies unambiguously, so the
certification was dispatched from `32eb364` with the supporting documentation made available
read-only by exact ref.

**Proof that the difference to the docs tip is documentation-only.**

```
$ git diff --name-only 32eb36438149ed307f8044425005838bf0c2c1f3 f7f809d
docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R9-receipt-attempt-binding.md
docs/agent-runs/run-20260914-gate3-selected-implementation-v1/ledger.md
docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN1_FREEZE_AND_RUNTIME_HANDOFF.md
docs/gates/gate3/SELECTED_CANDIDATE_STATIC_FREEZE_AND_RUNTIME_HANDOFF.md

$ git diff --name-only 32eb364..f7f809d -- . ':(exclude)docs/' | wc -l
0

$ for p in src tests schemas scripts; do git rev-parse 32eb364:$p; git rev-parse f7f809d:$p; done
src      c6f62a48cdd8bc47a6d43045d5c64b5c41ac2cb7   (identical both refs)
tests    9231ca23735fe2ce21c5fa3823b7a23914ec6121   (identical both refs)
schemas  664886d8468a84095711d360c3de99ac613e3c24   (identical both refs)
scripts  b6507318296b1010f1bae705cef9f32d5ff154c1   (identical both refs)
```

Zero non-documentation paths differ, and the `src`, `tests`, `schemas` and `scripts` subtree objects
are byte-identical between the two refs. No new production-code SHA was created to resolve naming.

At `32eb364` the certified surfaces hash to:

```
src/gate3     0ce23c1ae5c83b11caf7afb7ded8e15ba2ac1756
tests/gate3   df5c642b11eec50138c7a6624e27ef818b087ded
schemas/gate3 3780de1b0a0c794ad206ec71eab4ffe9fbd94498
```

---

## 2. Root re-verification of the frozen subject (before and after evidence integration)

Executed by the root in dedicated clean worktrees (not in the certifier lanes, not in the selected
worktree whose pre-existing untracked state was preserved). Full command transcript and raw output:
`static-recertification-1/root/ROOT_VERIFICATION_EVIDENCE.md`.

| Command | Observed at `32eb364` | Observed at post-integration tip `eb3176f` |
| --- | --- | --- |
| `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | exit 0, `Ran 486 tests … OK`, 0 failures, 0 errors, 0 skips | exit 0, `Ran 486 tests … OK (skipped=1)` |
| `bash scripts/run-gate3-suite.sh` | exit 0, `modules_executed=65/65`, `failures=[]`, `candidate_revision=32eb364…` | exit 0, `failures=[]` |
| `python3 scripts/verify-gate3.py` | exit 0, `verdict PASS`, `mandatory_checks_passed true`, 4/4 PASS, `agreement AGREE` | exit 0, same |
| static checks (`placeholders,scope,blob,schemas,properties,inventory,suite,verify`) | `OVERALL: PASS`, `changed_paths=110` | `OVERALL: PASS`, `changed_paths=158`, `integrated paths checked: 158` |
| test inventory (independent enumeration) | 65 modules, 486 `def test_` methods | unchanged |
| canonical contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | unchanged |
| Candidate-B namespace | absent | absent |
| changed non-docs paths vs `32eb364` | — | **0** |

**Reproducibility note (recorded, not a defect).** The single conditional skip in
`tests/gate3/test_suite_budget.py` fires only when `docs/gate3/evidence/lease-evidence.json` is
absent from the working directory. `docs/gate3/**` is the authoritative runner's own output and is
deliberately untracked. A discovery run on a pristine frozen tree therefore reports one skip; after
the authoritative runner persists its lease evidence, the skip does not fire. The zero-skip figure at
`32eb364` was obtained with the runner executed first, and the ordering dependency is deterministic
and explained by the frozen code itself.

Static verification of the *subject* was therefore green. That is precisely why the findings in §4 are
certification blockers rather than already-caught regressions.

---

## 3. The three sealed certifiers

Three fresh, independent certifier subagents were dispatched simultaneously from exactly
`32eb36438149ed307f8044425005838bf0c2c1f3`, each in its own new lane worktree and branch, each with
its own question, each forbidden from reading the round-1 certifier memos, from reading each other,
and from delegating further. All three were additionally required to write only within the certified
authorized write scope and to keep their memos free of the frozen gate's single-occurrence unfinished-
work markers. All three lane tips are documentation-only: `git diff --name-only 32eb364..<tip> -- src
tests schemas scripts` is empty for every lane.

| Lane | Branch | Base | Memo commit | Lane tip | Verdict |
| --- | --- | --- | --- | --- | --- |
| RC1-A authority / spec | `recert1/A-authority-spec` | `32eb364…` | `fda3fcb6c33a0e1e77db22230b1fac4ca7ee2397` | `b065b5e43c9ccfb12f615f9683a1cf5fbe8c16c6` | `CERT_A_VERDICT: BLOCKERS` (2 blockers, 1 minor, 2 comments) |
| RC1-B adversarial false-green | `recert1/B-adversarial-falsegreen` | `32eb364…` | `0cfc6413efdcf37e2444e005fef658d6bc1d7763` | `aef820006d3ec9725b5b6ec711919eda72acc4ad` | `CERT_B_VERDICT: BLOCKERS` (12 reproduced exploits, 11 findings, 7 rejected attacks) |
| RC1-C integration / completeness | `recert1/C-integration-completeness` | `32eb364…` | `887452d5bb49eb4a6e1748cd29db256fe4ca5351` | `83684bad91fc3e40f52ae842f006ebd836f4b1e8` | `CERT_C_VERDICT: BLOCKERS` (1 blocker, 2 non-blocking integration defects, 1 minor) |

Memo paths (integrated on the selected branch at `eb3176f27eccf6dd593fea56d8a91e7160fa6b15`):

- `static-recertification-1/memos/C-A-authority-spec.md`
- `static-recertification-1/memos/C-B-adversarial-falsegreen.md`
- `static-recertification-1/memos/C-C-integration-completeness.md`

Supporting evidence: `static-recertification-1/lane-A/**`, `lane-B/**` (harness, 19 raw per-attack
records, roll-up, suite controls), `lane-C/**` (probes and raw runs). Each lane independently
confirmed its base with `git rev-parse HEAD` before working, and each ran the frozen suite as a
control: RC1-A `486 tests OK (skipped=1)`; RC1-B `486 OK (skipped=1)` plus a 292-test focused batch;
RC1-C `486 OK (skipped=1)` twice with byte-identical summaries and 65 loaded modules.

Staged independence was preserved: no certifier saw the round-1 memos, and no certifier saw a sibling
lane's memo before handing off. RC1-C disclosed one process incident — a repo-wide filename-listing
command printed one path under `certification-round-1/`; no file in that directory was opened or read
for content. This is recorded, not treated as a certification event.

---

## 4. Adjudicated blocker union

The root re-executed certifier evidence in its own worktrees rather than accepting it: RC1-C's
schema-chain probe was re-run verbatim, RC1-B's full 19-attack harness was re-executed (result:
`{"EXPLOIT": 12, "REJECTED": 7}`, exactly as reported), and RC1-A's identity-overload was reproduced
through the shipped `scripts/make-gate3-receipt.py` entry point. Every blocker below is therefore
root-confirmed. Union, deduplicated across lanes, ordered by authority impact.

### BLOCKER-1 — FR-01: the "verified persisted measurement artifact" branch is shape-only
`container.py:141-183` (`verified_measurement_artifact`) validates that `source_bytes_sha256` is a
non-empty string but never resolves it to any file, and carries no producer/attempt identity.
`refinement.py:66-77` and `:231-240` accept the resulting `facts` as a byte-authority source, so
`_byte_authority_covers` returns true. Contract FR-01 required result: binding-eligible C2
coordinates/digest/stream must derive from named bytes **or a verified persisted measurement
artifact**, and "caller-provided tables alone cannot create authority".
Root reproduction (RC1-B B-09): a hand-written artifact declaring digest `bbbb…` with
`files_hashing_to_declared_digest = []` is `artifact_verified_by_module = true` and yields
`record_binding_eligible = true`, `record_consumable_for_binding = true`.
Source: RC1-B F-08 / B-09. Root status: **CONFIRMED** (harness re-execution + code read).

### BLOCKER-2 — FR-02 / frozen T8: the authoritative predicate never re-derives the DTS requirement
`refinement.py:158-164` (`_dts_evidence_ok`) trusts the record's own `dts_evidence_required` flag, and
`_byte_authority_covers` (`refinement.py:259-260`) compares DTS ticks only when that self-declared flag
is true. Frozen invariant T8 ("DTS evidence with B-frames or PTS != DTS") is therefore not enforced at
the binding seam.
Root reproduction (RC1-B B-01): bytes measuring `has_b_frames=1`, `pts_equals_dts=False`; a record
declaring `has_b_frames=0, pts_equals_dts=true, dts_evidence_required=false, dts_ticks=[]` is
`binding_eligible=true` and consumable for binding. `plan.py:51` pins it.
Source: RC1-B F-01 / B-01. Root status: **CONFIRMED**.

### BLOCKER-3 — FR-02 / frozen T2: `source_frame` endpoints are never bounded to the retained enumeration
`refinement.py:153-155` applies endpoint-membership to the declared enumeration only for
`time_domain == "source_pts"`; the authoritative predicate therefore never checks that
`start_ticks`/`end_ticks` are valid retained presentation ordinals, although `refine()` itself enforces
this at `refinement.py:296-299`.
Root reproduction (RC1-B B-02): an honest binding-eligible `source_frame` record rewritten to
`end_ticks = 10**9` — and separately `start_ticks = -5` — remains `binding_eligible=true`.
Source: RC1-B F-02 / B-02. Root status: **CONFIRMED**.

### BLOCKER-4 — FR-06 / FR-14: technical QC can PASS over support not bound to the attestation's bytes
`evidence.py:55-56` (`may_consume_for_pass`) checks evidence class, method kind, replayability,
`attestation_covers`, agreement, independence and `_stream_binding_ok`, but never the record's own
byte authority and never its `source_content_digest` against the attestation digest. It does not call
`is_binding_eligible`/`may_consume_for_binding`. `qc.py:79-83` iterates support refs through that
predicate alone, and `qc.py:23-33` verifies only the observation's digest/stream. The coverage key is
not content-addressed: `refinement_id` is derived at `refinement.py:317,334` from
`attempt_id:source_revision_id:stream_index:start:end:time_domain`, so records bound to different byte
sources collide.
Root reproduction (RC1-B B-04): an honest attestation over `cfr_4s_shape` (`56ab06…`) plus a support
record bound to `revision_reencode` (`92f3cf…`) sharing the same `refinement_id` yields
`qc_status = PASS`. Root reproduction (RC1-B B-05): a record with byte authority stripped
(`binding_eligible=false`, `is_structurally_eligible=false`, `may_consume_for_binding=false`) is
`may_consume_for_pass=true` and reports `PASS`. Contract FR-14 acceptance: "one verified plus one
unverified support cannot PASS".
Source: RC1-B F-04 / B-04, B-05. Root status: **CONFIRMED**.

### BLOCKER-5 — FR-07: suite pass-count attribution is circular
`receipt.py:98-128` (`suite_completeness_errors`) requires `failures == []` and a truthy
`modules_executed`, then adopts the manifest's own `tests_passed` as the attribution source. It never
checks the runner's own invariant `tests_passed <= modules_executed`
(`run-gate3-suite.sh:49`), and it consults no independent execution record.
Root reproduction (RC1-B B-06): manifest `{modules_executed: 47, tests_passed: 1000000}` with
`passed=1000000` yields `m3_would_be_claimable=true`, `m3_blocked_by=null`, `evidence_errors=[]`. The
manifest is internally arithmetic-inconsistent with itself, so this is not merely a forgery-resistance
boundary. Contract FR-07 acceptance names "fake pass count" explicitly.
Source: RC1-B F-05 / B-06. Root status: **CONFIRMED**.

### BLOCKER-6 — FR-07 (with FR-08): the receipt never re-verifies the manifest's load-bearing digest inventory
`receipt.py:139-151` consumes only `idempotency_key`/`attempt_id`/`input_revision_refs`/`failures`/
`tool_runtime_observations`. `output_artifact_digests` is never read and
`runmanifest.reconcile_output_artifact_digests` (`runmanifest.py:70-98`) is never invoked, so the
attribution the manifest's inventory exists to provide is discarded at claim time.
Root reproduction (RC1-B B-07): a manifest whose `output_artifact_digests` contradict the on-disk
`src/gate3/refinement.py` digest is consumed with `m3_would_be_claimable=true`; claimability is also
retained with the inventory key absent entirely. Contract FR-07 acceptance names "tampered
strings/digests"; FR-08 acceptance requires that any load-bearing mutation changes or fails the
inventory.
Source: RC1-B F-06 / B-07. Root status: **CONFIRMED**.

### BLOCKER-7 — FR-07: candidate and attempt identity are not bound to the manifest's own identity fields
`receipt.py:149` builds the accepted candidate-identity set as
`[idempotency_key, attempt_id] + input_revision_refs`. `idempotency_key` is documented at
`runmanifest.py:146` as "a stable logical-run label" and the authoritative runner sets it to the
constant `gate3-synthetic-implementation-suite`; `attempt_id` is a per-execution unique identifier.
Neither is a candidate SHA. Separately, the manifest's `attempt_id` is never compared with
`expected_verifier_attempt_id`, which is checked only against the attestation and the B2 report.
Root reproduction A (RC1-A probe, re-run by the root through the shipped entry point): with the
authoritative runner's own manifest, `--candidate-sha gate3-synthetic-implementation-suite --passed 65`
yields `claimable=true, blocked_by=None, errors=[]`; so does `--candidate-sha <manifest attempt_id>`.
An arbitrary non-matching label is correctly blocked (`CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA`).
Root reproduction B (RC1-B B-08): manifest `attempt_id="a-different-run-attempt"` with
attestation/B2 attempt `rc1b-attempt` yields `attempt_identities_agree=false` and
`m3_would_be_claimable=true`.
Contract FR-07 required result: "receipt consumes exact persisted run manifest for **exact selected
candidate/attempt**".
Sources: RC1-A B-1; RC1-B F-07 / B-08. Root status: **CONFIRMED**.

### BLOCKER-8 — FR-03 and FR-10: the producer emits a refinement tail record the normative schema rejects
`schemas/gate3/refinement.json` declares `additionalProperties: false` and its `properties` set omits
`extent_state`, `last_frame_extent` and `tail_measurement_ref`, while `refinement.py:371-374` adds all
three to every stream-tail interval. The emitted record is therefore schema-invalid, and it flows
through the FR-11 plan chain and `to_record()`.
Root reproduction: RC1-C's `probe_schema_chain.py` re-executed verbatim in a root worktree returns
`TAIL schema errors: ["$: additional property 'extent_state' not admitted", "$: additional property
'last_frame_extent' not admitted", "$: additional property 'tail_measurement_ref' not admitted"]`,
while the non-tail and `source_frame` records validate cleanly.
This was a *recorded, deferred* residual (`R-07.b`: the fields are "not yet published in
`schemas/gate3/refinement.json`", "additive-optional schema work reserved to FR-10's TAIL phase"), and
the FR-10 TAIL phase never published them. Contract FR-10 required result: field sets "match frozen
authority including repaired record shapes"; contract §6: "FR-10 must reflect repaired record shapes
from FR-03/04/06/08/11/14". FR-03's affected paths explicitly include the refinement schema.
Source: RC1-C RC1C-01. Root status: **CONFIRMED**.

### BLOCKER-9 — FR-12 (and the contract §6 FR-04 → FR-12 ordering): an FR-04-unverified mapping licenses a Match
`relations.py:26-34` (`_mapping_proof`) accepts any mapping with `reconstruction is False`, a
non-`None` `residual`, a truthy `validated_sample` and a non-empty reference; it never consults
`computed_exactness`, `may_support_binding` or `validate_hop`. `relations.py:37-44` (`_licensing_proof`)
returns the first such mapping without checking that it relates the two compared coordinate spaces.
Root reproduction (RC1-B B-03, re-executed): two equal intervals in incomparable spaces yield
`NO_DETERMINATION` with no mapping, but adding a `MappingArtifact` whose `computed_exactness` is
`unverified` and whose `may_support_binding()` is false flips the result to `RELATIONS_RECORDED` with a
`DUPLICATE`; an unrelated-hop mapping also licenses a cross-stream `DUPLICATE`. A bare caller dict with
the same four truthy fields is accepted as well.
Corroborated independently by two sealed lanes: RC1-B F-03 / B-03 and RC1-C RC1C-03.
Root status: **CONFIRMED**.

### Substantiated non-blocking findings (recorded, not load-bearing on their own)

| ID | Severity | Finding | Source | Root check |
| --- | --- | --- | --- | --- |
| MAJOR-1 | MAJOR | FR-09: resource evidence `{}` or `{"resource_failure": null}` is admitted; the receipt's `NO_RESOURCE_EVIDENCE` gate only checks that the file parsed. `lease.py:49-77` skips unobserved fields by explicit design, so this is a documented boundary rather than a forgery. | RC1-B F-09 / B-10 | harness re-execution |
| MAJOR-2 | MAJOR | FR-02 / FR-10 type seam: `refinement.py:83-85,146-147` use `!=` with no int/bool guard, so `stream_index=true` and `stream_index=1.0` bind where the schemas require an integer. Type confusion only; no cross-stream authorization. | RC1-B F-10 / B-11 | harness re-execution |
| MAJOR-3 | MAJOR | FR-11: `plan.py:53-54` short-circuits on an empty list, so `source_revision_ids=[]` pins a refinement whose `source_revision_id` is unlisted; the non-empty mismatch raises `ValueError`. | RC1-B F-11 / B-12 | harness re-execution |
| MAJOR-4 | MAJOR | FR-10 / FR-15: A.6 types `placements` items as `string`; `plan.py` passes through whatever was pinned, so the real chain builds dict placements that A.6 rejects; `render_adapter.py:107-109` requires dict segments and therefore cannot consume the A.6-conformant string form. The FR-15 chain links them only by a literal id. | RC1-C RC1C-02 | probe re-execution (`PLAN(dict placements) schema errors: ["$.placements[0]: expected ['string'], got dict"]`) |
| DEMO-1 | demonstration | FR-15: `test_fr15_full_chain.py:429-436` calls `build_receipt` with no persisted evidence paths and asserts only that the receipt is **not** claimable, so the FR-15 chain's `→ receipt` link is never demonstrated positively. Root counter-observation, recorded honestly: a positively claimable receipt **is** reachable on an honest persisted chain through the shipped entry point (root reproduced) and through the library API (RC1-C reproduced independently), so this is a coverage/demonstration gap, not a code defect — but the FR-15 required result is not certified by the frozen test surface. | RC1-A B-2 | read + root counter-reproduction |
| MINOR-1 | MINOR | T2 latent: `container.py:128-137` returns decode-order composition PTS as `pts_ticks` and the sorted retained presentation enumeration in the unused `presentation_pts_ticks`, so reordered media refuse via an incidental caller-side ordering error or `ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES` rather than a deterministic FR-02 blocker. Fail-safe, but a latent mislabel in the module that emits the FR-01 measurement artifact, and it makes one FR-02 assertion unreachable. | RC1-A C-1 | code read |
| MINOR-2 | MINOR | FR-06 provenance: `refine()` never sets `producer_entry_point_id` (`refinement.py:360-370`), so same-path producer/verifier detection is reachable only from a hand-authored record. | RC1-A C-2 | code read |
| MINOR-3 | MINOR | `gate_guard.scan_gate_sources` resolves `src/gate3` relative to the working directory and inspects only simple import nodes. | RC1-A C-3 | code read |
| MINOR-4 | MINOR | `test_fr15_full_chain.py:456-484` expects a raise that is satisfied by the FR-01 binding gate rather than the REAL-scope synthetic-principal rule the test names; that rule is genuinely covered by `test_fx06_principal_authority.py`. | RC1-C RC1C-04 | probe + code read |

### Findings assessed and dismissed, or clarified

- **Nothing was dismissed as speculative.** All 12 RC1-B exploits reproduced under root re-execution;
  all four RC1-C findings reproduced or were corroborated; both RC1-A blockers were verified (B-1 by
  root reproduction through the shipped entry point, B-2 by reading the test and then recording the
  root's counter-observation). No finding was decided by vote, and no lane's majority was used.
- **MAJOR-1 / MAJOR-2 / MAJOR-3 / MAJOR-4 are not counted as independent blockers**, because the union
  already carries BLOCKER-1…BLOCKER-9. They are recorded so a future remediation epoch has the full
  picture.
- **DEMO-1 is downgraded** from RC1-A's BLOCKER to a demonstration gap on the strength of the root and
  RC1-C counter-reproductions. FR-15 nevertheless remains uncertified because of MAJOR-4.
- **BLOCKER-1 is admitted despite RC1-B's own note that it may be argued contract-sanctioned.** The
  contract's required result says "a **verified** persisted measurement artifact" and "caller-provided
  tables alone cannot create authority"; a hand-authored artifact that names a digest matching no bytes
  is exactly a caller-provided table creating authority, so the adversarial reading is the authority-
  consistent one.

---

## 5. FR-01–FR-15 board after fresh certification

The prior controller reported "FR-01–FR-15 = 14/15, with FR-07 remediated-but-un-re-certified". That
figure **cannot be sustained**. It rested on the absence of fresh certification, and fresh
certification has now substantiated live authority defects in FRs previously reported as remediated.
The round-1-named defects do appear closed; the FRs are nevertheless not met.

| FR | Severity | Fresh-certification finding | State |
| --- | --- | --- | --- |
| FR-01 | BLOCKER | BLOCKER-1 (artifact branch is shape-only) | **NOT_MET** |
| FR-02 | BLOCKER | BLOCKER-2 (T8 not re-derived), BLOCKER-3 (`source_frame` unbounded), MAJOR-2 | **NOT_MET** |
| FR-03 | MAJOR | BLOCKER-8 (tail record absent from its normative schema) | **NOT_MET** |
| FR-04 | BLOCKER | none — exactness is computed from transform eligibility plus measured residual; the forged-zero-residual attack was rejected | MET |
| FR-05 | MAJOR | none from any lane | MET |
| FR-06 | BLOCKER | BLOCKER-4 (subject identity can collide across byte sources; QC consumes unbound support) | **NOT_MET** |
| FR-07 | BLOCKER | BLOCKER-5, BLOCKER-6, BLOCKER-7 | **NOT_MET** |
| FR-08 | MAJOR | none against the producer — `runmanifest` recompute-verifies declared digests and persists atomically; the consumption gap is booked to FR-07 | MET |
| FR-09 | MAJOR | MAJOR-1 (empty resource evidence admitted) | **NOT_MET** (MAJOR) |
| FR-10 | MAJOR | BLOCKER-8 (tail fields unpublished), MAJOR-4 (`placements` type incoherence) | **NOT_MET** |
| FR-11 | MAJOR | MAJOR-3 (empty `source_revision_ids` admits an unlisted source) | **NOT_MET** (MAJOR) |
| FR-12 | MAJOR | BLOCKER-9 (FR-04-unverified mapping licenses a Match) | **NOT_MET** |
| FR-13 | MAJOR | none — no-overlap is enforced in `EditPlanRevision.__post_init__` | MET |
| FR-14 | MAJOR | BLOCKER-4 (technical PASS over unverified/unbound support) | **NOT_MET** |
| FR-15 | BLOCKER | MAJOR-4 (renderer cannot consume the A.6-conformant plan), DEMO-1 | **NOT_MET** |

**Final static closure count: FR-01–FR-15 = 4/15 MET** (FR-04, FR-05, FR-08, FR-13). Nine FRs carry a
BLOCKER-class finding and two carry MAJOR-class findings only.

**FR-07 final state: `NOT_MET`.** It was not promoted, and it is no longer merely
"remediated-but-un-re-certified": fresh certification substantiated three independent FR-07 blockers
against the claimability seam (BLOCKER-5, BLOCKER-6, BLOCKER-7, plus the candidate/attempt identity
overload reproduced through the shipped entry point).

---

## 6. Disposition

`STATIC_CERTIFICATION` is **FAILED/BLOCKED** for `32eb36438149ed307f8044425005838bf0c2c1f3`.

Per this continuation's mandate, the controller did **not** remediate. No production fix was written,
no schema or test was touched, and remediation generation 2 was **not** entered. The static
certification gate in the execution contract §10 is therefore not satisfied: the third condition
("three independent frozen-SHA certification surfaces acceptable") fails, and consequently the runtime
matrix `RT-01`–`RT-04` remains **unauthorized and unexecuted**. A further remediation decision belongs
to the controller/owner after this result.

The nine blockers are the exact union that a future remediation epoch must close. Three of them
(BLOCKER-1, BLOCKER-2, BLOCKER-3) are authority-widening at the binding predicate itself; BLOCKER-8 is
a producer/normative-schema incoherence with a recorded deferred origin; the remainder are claimability
and QC-consumption seams.

## 7. Non-authorizations and boundary respected

No protected/archive media, no real-media editing or export, no provider/cloud/model inference or
download, no target-Mac runtime measurement, no FFmpeg/ffprobe execution, no destructive Git operation,
no write to canonical `main`, no Gate promotion, no maturity change, no `T1`–`T11` redesign, and no
change to the five canonical evidence classes. `RT-01`–`RT-04` were **NOT executed**. Maturity remains
`M1_CONTRACTED`; ceiling `M3_SYNTHETIC_READY`. The pre-existing untracked `docs/gate3/**` runner output
in the selected worktree was preserved untouched.

## 8. Durable artifacts

- Root adjudication: this file.
- Root verification transcript: `static-recertification-1/root/ROOT_VERIFICATION_EVIDENCE.md`.
- Certifier memos and lane evidence: `static-recertification-1/memos/**`, `lane-A/**`, `lane-B/**`,
  `lane-C/**`.
- Durable outcome artifact: `docs/gates/gate3/SELECTED_CANDIDATE_STATIC_RECERTIFICATION_1_OUTCOME.md`.
- Ledger: `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/ledger.md` section 25.
- Historical round-1 evidence: preserved byte-exact at `certification-round-1/`, not overwritten.
